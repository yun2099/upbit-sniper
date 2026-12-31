"""Read-only loopback console and single-transaction, self-contained exports."""

import base64
import csv
from contextlib import contextmanager
from datetime import datetime
import hashlib
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import shutil
import sqlite3
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlsplit

from .config import KST, NA, explorer
from . import intel_store

WEB = Path(__file__).with_name("web")
# Only project documented fields. Never expose raw provider, webhook or cache tables.
FIELDS = {
    "alerts": "id ts chain track grade kind token symbol name amount krw liquidity volume alpha wallet hop path tx link reason detail sent",
    "chains": "chain net name head cursor ts status requests failures error details",
    "wallets": "chain address role hop ts source path active",
    "paths": "id ts chain track hop src dst asset token amount tx link path kind block elapsed",
    "bridges": "id ts chain hop wallet name canonical destination supported recipient asset amount tx link path grade evidence",
}
FIELDS["ignored"] = FIELDS["alerts"]
REVERSE_COLUMNS = "run rank chain token symbol name track status logs tests pairs hits note ts alpha liquidity volume price detail"
REVERSE_SQL = """SELECT i.run,i.rank,i.chain,i.token,i.symbol,json_extract(i.info,'$.name') AS name,
    'T3' AS track,i.status,i.logs,i.tests,i.pairs,i.hits,i.note,r.started AS ts,
    json_extract(i.info,'$.alpha') AS alpha,json_extract(i.info,'$.liquidity') AS liquidity,
    json_extract(i.info,'$.volume') AS volume,json_extract(i.info,'$.price') AS price,i.info AS detail
    FROM reverse_items i JOIN reverse_runs r ON r.id=i.run
    WHERE i.run=(SELECT max(id) FROM reverse_runs)"""
FILTERS = {
    "reverse_scan": ["status","alpha"],
    "alerts": ["grade", "track", "kind", "hop", "alpha"],
    "chains": ["status"],
    "wallets": ["role", "hop", "active"],
    "paths": ["track", "hop", "kind"],
    "bridges": ["name", "destination", "supported", "hop", "grade"],
    "ignored": ["kind", "track", "hop", "alpha"],
}
ORDERS = {
    "reverse_scan": "rank",
    "chains": "CASE status WHEN 'error' THEN 0 WHEN 'partial' THEN 1 WHEN 'ok' THEN 2 "
              "WHEN 'height' THEN 3 WHEN 'pending' THEN 4 ELSE 5 END,chain",
    "wallets": "active DESC,ts DESC,chain,address,role",
}
# Legacy one-shot databases do not have T4 tables. Keep their export schema intact.
INTEL_EVENT = "id run ts track section source chain symbol grade kind score status reason reference wallet token amount recipient detail"
INTEL = {
    'intel_watchlist_rank': 'run ts rank track chain symbol name status venues base_score score token priority reason detail',
    'intel_signals': INTEL_EVENT, 'snapshot_proposals': INTEL_EVENT,
    'safe_pending': INTEL_EVENT, 'exchange_diff': INTEL_EVENT,
    'intel_coverage': 'run ts track chain source item code status previous',
}
INTEL_QUERY = {
    'intel_watchlist_rank': f'SELECT * FROM intel_watchlist_rank WHERE run=({intel_store.LATEST})',
    'intel_signals': "SELECT * FROM intel_signals WHERE run IN (SELECT id FROM intel_runs WHERE status='done')",
    'intel_coverage': """SELECT run,ts,'T4' AS track,'' AS chain,source,item,code,
           CASE WHEN code IN (401,402,403,407,429,451) THEN '접근 제한/미확인' ELSE status END AS status,
           datetime(previous,'unixepoch','+9 hours') AS previous FROM intel_snapshots
           WHERE run=(SELECT max(id) FROM intel_runs WHERE status='done')""",
}
for _tab,_section,_module in [('safe_pending','safe','governance'),('snapshot_proposals','snapshot','governance'),('exchange_diff','exchange','exchanges')]:
    INTEL_QUERY[_tab] = (f"SELECT * FROM intel_signals WHERE section='{_section}' AND run="
                         f"(SELECT max(id) FROM intel_runs WHERE status='done' AND instr(modules,'{_module}')>0)")
FILTERS.update({k:['track','source','grade','status','kind','run'] for k,v in INTEL.items() if v==INTEL_EVENT})
FILTERS['intel_watchlist_rank']=['track','status','priority']
FILTERS['intel_coverage']=['track','source','code','status']
ORDERS.update(intel_watchlist_rank='rank',intel_coverage='source,item')

def _columns(tab):
    return INTEL.get(tab,FIELDS.get(tab,REVERSE_COLUMNS))


# Never link through a URL in an untrusted token name, error, or description.
_TX = re.compile(r"(?:0x[0-9A-Fa-f]{64}|[0-9A-Fa-f]{64}|[1-9A-HJ-NP-Za-km-z]{80,90})")
_URL = re.compile(r"(?i)\b(?:https?|wss?|sqlite|ftp)://[^\s<>\"']+")
_SECRET = re.compile(
    r"(?i)\b(?:[a-z0-9]+_)*(?:authorization|api[-_ ]?key|apikey|bearer|bot[-_ ]?token|chat[-_ ]?id|access[-_ ]?token|"
    r"token|secret|password|webhook(?:_url)?|rpc[-_ ]?url)\s*[=:]\s*(?:bearer\s+)?[^\s,;]+"
    r"|\bbearer\s+[^\s,;]+|(?:bot)?[0-9]{6,}:[\w-]{20,}|/(?:api/)?(?:webhooks|v[23])/[^\s,;]+")
_SENSITIVE_KEY = re.compile(
    r"(?i)secret|password|authorization|bearer|(?:api|private)[_-]?key|cookie|header|endpoint|"
    r"telegram|discord|webhook|chat[_-]?id|(?:rpc|bot|access)[_-]?(?:url|token)|credential|raw[_-]?response")
_BIDI = re.compile("[\u202a-\u202e\u2066-\u2069\x00]")
_FORMULA = re.compile(r"^[\s\x00-\x20\u200b-\u200f\ufeff]*[=+@\-＝＋－＠]")


def _json(value) -> str:
    # The same bytes can be used in JSON files and in an inert HTML data block.
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"))


def _clean(value):
    if isinstance(value, str):
        return _SECRET.sub("[비공개]", _URL.sub("[URL 숨김]", _BIDI.sub("", value)))
    if isinstance(value, dict):
        return {_clean(k): _clean(v) for k, v in value.items() if not _SENSITIVE_KEY.search(str(k))}
    if isinstance(value, list):
        return [_clean(v) for v in value]
    return value


def _kst(ts):
    if ts is None or ts == 0:
        return None
    return datetime.fromtimestamp(ts, tz=KST).strftime("%Y-%m-%d %H:%M:%S")


def _public(row) -> dict:
    item = {k: _clean(row[k]) for k in row.keys() if k not in ("link", "detail")}
    item["kst"] = _kst(row["ts"])
    if "reference" in row.keys():
        ref = row["reference"] or ""
        item["reference"] = ref if intel_store.LINK.fullmatch(ref) else ""
    if "link" in row.keys():
        tx = item["tx"] or ""
        url = explorer(item["chain"], tx) if _TX.fullmatch(tx) else NA
        item["link"] = url if url.startswith("https://") else None
    if "detail" in row.keys():
        try:
            item["detail"] = _clean(json.loads(row["detail"] or "{}"))
        except (ValueError, TypeError, RecursionError):
            item["detail"] = {}
    if "requests" in item:
        item["failure_pct"] = round(100 * (item["failures"] or 0) / item["requests"], 2) if item["requests"] else None
    return item


@contextmanager
def _read(path: Path):
    db = sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=3)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        yield db
    finally:
        db.close()


def _selection(tab, params):
    table = "alerts" if tab == "ignored" else tab
    if tab in INTEL:
        table="("+INTEL_QUERY[tab]+")"
    if tab=="reverse_scan":
        table="("+REVERSE_SQL+")"
    clauses, args = [], []
    if table == "alerts":
        clauses.append("grade='IGNORED'" if tab == "ignored" else "grade<>'IGNORED'")
    for field in ["chain", *FILTERS[tab]]:
        if params.get(field):
            clauses.append(f"CAST({field} AS TEXT)=?")
            args.append(params[field])
    q = params.get("q", "").strip()
    if q:
        # Keep % and _ literal. Do not allow probing secrets through raw error URLs.
        searchable = [k for k in _columns(tab).split() if k not in {"link", "detail", "error", "ts"}]
        tests = [f"instr(lower({k}),lower(?))>0" for k in searchable]
        tests.append("instr(datetime(ts,'unixepoch','+9 hours'),?)>0")
        clauses.append("(" + " OR ".join(tests) + ")")
        args.extend([q] * len(tests))
    where = " WHERE " + " AND ".join(clauses) if clauses else ""
    return f" FROM {table}" + where, args


def _summary(db):
    counts, choices, networks = {}, {}, set()
    tabs=list(FIELDS)
    intel = None
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='intel_runs'").fetchone():
        intel = db.execute("SELECT * FROM intel_runs WHERE status='done' ORDER BY id DESC LIMIT 1").fetchone()
        if intel:
            tabs.extend(INTEL)
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='reverse_items'").fetchone():
        if db.execute("SELECT 1 FROM reverse_items LIMIT 1").fetchone():
            tabs.append('reverse_scan')
    for tab in tabs:
        query, _ = _selection(tab, {})
        counts[tab] = db.execute("SELECT count(*)" + query).fetchone()[0]
        choices[tab] = {}
        for field in ["chain", *FILTERS[tab]]:
            values = db.execute(f"SELECT DISTINCT {field}" + query + f" ORDER BY {field}")
            opts = [str(_clean(r[0])) for r in values if r[0] is not None and r[0] != ""]
            if field=="track" and tab not in INTEL:
                opts.extend(x for x in ('T3','BT') if x not in opts)
            if field=="kind" and tab not in INTEL and "Solana ATA" not in opts:
                opts.append("Solana ATA")
            choices[tab][field] = opts
            if field == "chain":
                networks.update(opts)
    grades = dict(db.execute("SELECT grade,count(*) FROM alerts GROUP BY grade"))
    statuses = dict(db.execute("SELECT status,count(*) FROM chains GROUP BY status"))
    calls = db.execute("SELECT sum(requests),sum(failures),max(ts) FROM chains").fetchone()
    wallets = db.execute("SELECT COUNT(DISTINCT address),COUNT(DISTINCT CASE WHEN role='hot' THEN address END) "
                         "FROM wallets WHERE active=1").fetchone()
    jobs = [_public(row) for row in db.execute(
        "SELECT chain,task,ts,cursor,total,errors,info FROM jobs ORDER BY chain,task")]
    case = None
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='oneshot_summary'").fetchone():
        case = _clean(json.loads(db.execute('SELECT data FROM oneshot_summary').fetchone()[0]))
        calls = (calls[0]+case['shared'][0], calls[1]+case['shared'][1], calls[2])
    early=[]
    if intel:
        meta=json.loads(intel['stats'])
        early.append(['T4 · 사전 인텔리전스',
                      f"{_kst(intel['finished'])} KST · {intel['modules']} · 교집합 {counts['intel_watchlist_rank']}종 · "
                      f"T3 우선 {len(intel_store.priority(db))}개 · 요청 {meta['requests']}회 · 403 {meta['forbidden']}회 · 429 {meta['throttled']}회"])
        if 'safes' in meta:
            n=sum(x.get('pending') is not None for x in meta['safes'])
            early.append(['제안과 서명 대기',
                          f"Snapshot {meta['proposals']['examined']:,}건 조회 · 키워드 {meta['proposals']['matched']}건 · "
                          f"Safe {n}/{len(meta['safes'])}곳 응답 · 미실행 {sum(x.get('pending') or 0 for x in meta['safes'])}건"])
    if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='reverse_runs'").fetchone():
        run=db.execute("SELECT * FROM reverse_runs ORDER BY id DESC LIMIT 1").fetchone()
        if run:
            done,logs,hits=db.execute("""SELECT count(*),sum(logs),sum(hits) FROM reverse_items
                WHERE run=? AND status='done'""",(run['id'],)).fetchone()
            counts_http=json.loads(run['stats'])
            total=db.execute("SELECT count(*) FROM reverse_items WHERE run=?",(run['id'],)).fetchone()[0]
            phase={'done':'완료','running':'진행 중','paused':'일시 정지'}.get(run['status'],NA)
            early.append(['T3 · 역방향 정수 입금',
                f"{_kst(run['started'])} 기준 {run['hours']}시간 · {phase} {done}/{total or run['cap']}개 계약 · "
                f"전송 {logs or 0:,}건 · 신규 등록 {hits or 0}건 · {counts_http.get('cu',0):,} CU"])
            early.append(['T3 · 요청 현황',
                f"SQD {counts_http.get('sqd',0):,}회 · 공개 RPC {counts_http.get('rpc',0):,}회 · "
                f"Alchemy {counts_http.get('alchemy',0):,}회 · 429 응답 {counts_http.get('429',0)}건 · "
                f"403 응답 {counts_http.get('403',0)}건 · 529 응답 {counts_http.get('529',0)}건"])
        check=db.execute("SELECT v FROM cache WHERE k='ata_check'").fetchone()
        if check:
            info=json.loads(check[0])
            a=info['counts']
            sponsored=f"{a['sponsored']}건" if 'sponsored' in a else '미집계'
            early.append(['Solana ATA',
                          f"{_kst(info['end'])} 기준 {info['seeds']}개 시드 · 확정 거래 {info['transactions']}건 · "
                          f"제3자 신규 {a.get('third_party_new',0)}건 · 본인 서명 미상장 {a.get('direct',0)}건 · "
                          f"대납 서명 미상장 {sponsored} · 기존 계정 {a.get('existing',0)}건"])
    return {
        "early":early,
        "case": case, "jobs": jobs, "kst": datetime.now(KST).strftime("%Y-%m-%d %H:%M:%S"),
        "counts": counts, "grades": _clean(grades), "statuses": _clean(statuses),
        "chains": sorted(networks), "filters": choices, "requests": calls[0] or 0,
        "failures": calls[1] or 0, "last_scan_kst": _kst(calls[2]),
        "active_wallets": wallets[0], "hot_wallets": wallets[1],
    }


def _rows(db, tab, query, args, limit=None, offset=0):
    columns = ",".join(_columns(tab).split())
    if tab=="paths":
        columns += ",(SELECT tag FROM xrpl WHERE xrpl.id=paths.id) AS destination_tag"
        columns += ",(SELECT issuer FROM xrpl WHERE xrpl.id=paths.id) AS issuer"
        columns += ",(SELECT total FROM xrpl WHERE xrpl.id=paths.id) AS paired_total"
    sql = f"SELECT {columns}" + query + " ORDER BY " + ORDERS.get(tab, "ts DESC,id DESC")
    if limit:
        sql += " LIMIT ? OFFSET ?"
        args = [*args, limit, offset]
    for row in db.execute(sql, args):
        yield _public(row)


def _page(db, tab, params):
    if not set(params).issubset({"q", "page", "limit", "chain", *FILTERS[tab]}):
        raise ValueError("unknown filter")
    limit = min(200, max(1, int(params.get("limit", "25"))))
    page = max(1, int(params.get("page", "1")))
    query, args = _selection(tab, params)
    total = db.execute("SELECT count(*)" + query, args).fetchone()[0]
    pages = max(1, (total + limit - 1) // limit)
    page = min(page, pages)
    rows = list(_rows(db, tab, query, args, limit, (page - 1) * limit))
    return dict(items=rows, total=total, page=page, limit=limit, pages=pages)


def _layout(live):
    html = (WEB / "index.html").read_text(encoding="utf-8")
    css = (WEB / "style.css").read_text(encoding="utf-8")
    js = (WEB / "app.js").read_text(encoding="utf-8")

    def digest(text):
        return base64.b64encode(hashlib.sha256(text.encode()).digest()).decode()

    connect = "'self'" if live else "'none'"
    policy = (f"default-src 'none'; style-src 'sha256-{digest(css)}'; script-src 'sha256-{digest(js)}'; "
              f"connect-src {connect}; base-uri 'none'; form-action 'none'; object-src 'none'")
    html = html.replace("@@CSP@@", policy).replace("@@STYLE@@", css).replace("@@APP@@", js)
    head, tail = html.split("@@DATA@@")
    return head, tail, policy


def _csv_value(value):
    if isinstance(value, (list, dict)):
        return _json(value)
    if isinstance(value, str) and (_FORMULA.match(value) or value.startswith(("\t", "\n", "\r"))):
        return "'" + value
    return value


def _early_tables(db, stage):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='reverse_runs'").fetchone():
        return
    sqls={
        'reverse_scan':REVERSE_SQL+" ORDER BY rank",
        'reverse_watch':"""SELECT w.*,a.symbol,a.amount,a.grade AS initial_grade,a.tx,'T3' AS track,
             a.kind,a.reason,a.detail FROM reverse_watch w JOIN alerts a ON w.alert=a.id ORDER BY w.ts DESC""",
        'solana_ata':"""SELECT account,tx,slot,ts,owner,mint,payer AS feePayer,source,status,
             'Solana ATA' AS kind,'T2' AS track,event AS detail FROM sol_ata ORDER BY slot DESC"""
    }
    for filename,sql in sqls.items():
        cur=db.execute(sql)
        keys=[c[0] for c in cur.description]+['kst']
        rows=[_public(row) for row in cur]
        (stage/(filename+'.json')).write_text(_json(rows),encoding='utf-8')
        with (stage/(filename+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.writer(f)
            writer.writerow(keys)
            for row in rows:
                writer.writerow([_csv_value(row.get(k,NA)) for k in keys])


def export(db_path: Path, out_dir: Path) -> Path:
    """Stream the entire snapshot under one SQLite read transaction, including empty tables."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    head, tail, _ = _layout(False)
    with TemporaryDirectory(dir=out) as staging:
        stage = Path(staging)
        with _read(db_path) as db:
            summary=_summary(db)
            _early_tables(db,stage)
            extra=['reverse_scan'] if 'reverse_scan' in summary['counts'] else []
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='contract_inventory'").fetchone():
                extra.append("inventory")
                choices={k:set() for k in ("chain","category","outside","alpha","gecko")}
                count=0
                with (stage/"inventory.json").open("w",encoding="utf-8") as f:
                    f.write("[")
                    for (data,) in db.execute("SELECT data FROM contract_inventory ORDER BY rowid"):
                        obj=_clean(json.loads(data))
                        for k in choices:
                            choices[k].add(obj[k])
                        f.write(("," if count else "")+_json(obj))
                        count+=1
                    f.write("]")
                summary["counts"]["inventory"]=count
                summary["filters"]["inventory"]={k:sorted(v) for k,v in choices.items()}
            (stage / "summary.json").write_text(_json(summary), encoding="utf-8")
            intel_tabs=[tab for tab in INTEL if tab in summary['counts']]
            extra.extend(intel_tabs)
            if intel_tabs:
                intel_store.publish(db,stage)
            for filename in (*FIELDS, *intel_tabs, 'discovered_wallets'):
                tab='wallets' if filename=='discovered_wallets' else filename
                query,args=_selection(tab,{})
                if filename=='discovered_wallets':
                    query+=" WHERE role IN ('gas_receiver','relay','reverse_watch','sol_funded','bithumb_watch') OR (role='hot' AND source LIKE '운영 추정 · 대규모 충전%')"
                keys = [*_columns(tab).split(), "kst"]
                if tab == "paths":
                    keys.extend(["destination_tag","issuer","paired_total"])
                if tab == "chains":
                    keys.append("failure_pct")
                if filename=="discovered_wallets":
                    keys.extend(["seed_status","asset","amount","tx","link"])
                    initial={r[0] for r in db.execute("SELECT DISTINCT address FROM seeds")}
                with (stage / (filename + ".csv")).open("w", encoding="utf-8-sig", newline="") as c, \
                        (stage / (filename + ".json")).open("w", encoding="utf-8") as j:
                    writer = csv.writer(c)
                    writer.writerow(keys)
                    j.write("[")
                    for i, item in enumerate(_rows(db, tab, query, args)):
                        if filename=="discovered_wallets":
                            item["seed_status"]="기존 시드" if item["address"] in initial else "이전 보고서" if item["source"].startswith("16:36") else "신규 관측"
                            leg=db.execute("""SELECT asset,amount,tx FROM paths WHERE chain=? AND dst=?
                                AND ts=? AND token='' ORDER BY rowid LIMIT 1""",
                                (item['chain'],item['address'],item['ts'])).fetchone()
                            asset,amount,tx=leg if leg else (NA,NA,NA)
                            item.update(asset=_clean(asset),amount=_clean(amount),tx=_clean(tx),
                                        link=explorer(item['chain'],tx) if _TX.fullmatch(tx) else NA)
                        writer.writerow([_csv_value(item[k]) for k in keys])
                        if i:
                            j.write(",")
                        j.write(_json(item))
                    j.write("]")
        with (stage / "index.html").open("wb") as html:
            html.write(head.encode() + b"{")
            for i, name in enumerate(["summary", *FIELDS, *extra]):
                html.write((("," if i else "") + _json(name) + ":").encode())
                with (stage / (name + ".json")).open("rb") as src:
                    shutil.copyfileobj(src, html)
            html.write(b"}" + tail.encode())
        for file in sorted(stage.iterdir(), key=lambda f: f.name == "index.html"):
            file.replace(out / file.name)
    return out / "index.html"


def make_server(db_path: Path, port: int) -> ThreadingHTTPServer:
    """Open a read-only browser surface. Deliberately no filesystem or POST route."""
    head, tail, policy = _layout(True)
    page = (head + "null" + tail).encode()
    path = Path(db_path).resolve()

    class Handler(BaseHTTPRequestHandler):
        server_version = "LocalMonitor"
        sys_version = ""
        timeout = 12

        def log_message(self, *args):
            pass  # queries may contain wallet identifiers

        def reply(self, body, status=200, mime="application/json"):
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.send_header("Content-Security-Policy", policy + "; frame-ancestors 'none'")
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

        def send_error(self, code, message=None, explain=None):
            self.reply(_json({"error": HTTPStatus(code).phrase}).encode(), code)

        def do_GET(self):
            port = self.server.server_port
            hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
            if port == 80:
                hosts.update(["127.0.0.1", "localhost"])
            host = self.headers.get("Host", "").lower()
            origin = self.headers.get("Origin")
            if (host not in hosts or len(self.headers.get_all("Host", [])) != 1
                    or origin and origin != "http://" + host
                    or self.headers.get("Sec-Fetch-Site", "none") not in ("none", "same-origin")):
                return self.send_error(403)
            try:
                parts = urlsplit(self.path)
                if parts.scheme or parts.netloc:
                    return self.send_error(400)
                if parts.path in ("/", "/index.html"):
                    return self.reply(page, mime="text/html")
                if parts.path not in ("/api/summary", "/api/reverse_scan", *("/api/" + name for name in (*FIELDS,*INTEL))):
                    return self.send_error(404)
                tab = parts.path.split("/")[-1]
                values = parse_qs(parts.query, max_num_fields=16)
                if any(len(v) != 1 or len(v[0]) > 256 for v in values.values()):
                    return self.send_error(400)
                params = {k: v[0] for k, v in values.items()}
                with _read(path) as db:
                    result = _summary(db) if tab == "summary" else _page(db, tab, params)
                return self.reply(_json(result).encode())
            except (ValueError, OverflowError):
                self.send_error(400)
            except (sqlite3.Error, OSError):
                self.send_error(503)

        do_HEAD = do_GET

        def do_POST(self):
            self.send_error(405)

        do_DELETE = do_PUT = do_PATCH = do_POST

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def serve(db_path: Path, port: int):
    with make_server(db_path, port) as server:
        print(f"로컬 대시보드 http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
