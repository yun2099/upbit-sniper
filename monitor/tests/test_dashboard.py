"""Use throwaway SQLite files and local HTTP only. No provider credentials required."""
import base64
import csv
import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import threading
import unittest

from monitor import dashboard, db

TX = "0x" + "a" * 64
ADDRESS = "0x" + "1" * 40
HIDDEN = "synthetic-sensitive-value"
XSS = "</script><script>alert(1234)</script>"
PRECISE = "123456789123456789.000000000000000012"


class DashboardTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        root = Path(work.name)
        self.path = root / "state # 1.db"
        self.out = root / "exports"
        self.conn = db.connect(self.path)
        self.addCleanup(self.conn.close)
        with self.conn as conn:
            conn.execute("INSERT INTO chains VALUES(?,?,?,?,?,?,?,?,?,?,?)", (
                "eth", "ETH", "Ethereum", 200, 198, 100, "partial", 10, 2,
                f"ETHERSCAN_API_KEY={HIDDEN} https://example.invalid/v1/{HIDDEN}", "일부 블록"))
            conn.execute("INSERT INTO chains(chain,status,ts) VALUES('xyz','unsupported',0)")
            conn.execute("INSERT INTO paths(id,chain,track,hop,path,tx,ts) VALUES('p','eth','T2',3,?,?,100)",
                         (ADDRESS + " → " + ADDRESS, TX))
            conn.execute("INSERT INTO bridges(id,chain,name,supported,ts) VALUES('b','base','Test',0,100)")
            conn.execute("INSERT INTO alerts(id,chain,track,grade,symbol,ts) VALUES('i','eth','T1','IGNORED','XYZ',201)")
            conn.execute("""INSERT INTO alerts(id,chain,track,grade,symbol,ts,name,reason,amount,detail,tx,link)
                            VALUES('a','eth','T1','HIGH','LIT',100,?,?,?,?,?,?)""",
                         (XSS, "  =1+2", PRECISE, json.dumps({"name": "foo", "extra": [{"api_key": HIDDEN}]}),
                          TX, "javascript:alert(1)"))
            for i in range(205):
                db.add(conn, "evm", "deposit", f"0x{i:040x}", "CSV", ts=100)
            db.add(conn, "eth", "hot", ADDRESS, "기준", ts=101)
            db.progress(conn, "eth", "alpha", 20, 100, 0, "20개 완료")
            db.put(conn, "private", HIDDEN)

    def test_readonly_queries(self):
        with dashboard._read(self.path) as conn:
            with self.assertRaises(sqlite3.OperationalError):
                conn.execute("UPDATE chains SET head=0")
            summary = dashboard._summary(conn)
            self.assertEqual(summary["counts"]["alerts"], 1)
            self.assertEqual(summary["counts"]["ignored"], 1)
            self.assertEqual(summary["active_wallets"], 206)
            self.assertEqual(summary["hot_wallets"], 1)
            self.assertEqual(summary["jobs"][0]["cursor"], 20)
            self.assertNotIn(HIDDEN, str(summary))
            alerts = dashboard._page(conn, "alerts", {"grade": "HIGH", "q": "lit"})["items"]
            self.assertEqual(alerts[0]["kst"], "1970-01-01 09:01:40")
            self.assertEqual(alerts[0]["amount"], PRECISE)
            self.assertEqual(alerts[0]["link"], "https://etherscan.io/tx/" + TX)
            self.assertEqual(alerts[0]["detail"], {"name": "foo", "extra": [{}]})
            for q in ("%", "_", "' OR 1=1 --"):
                self.assertEqual(dashboard._page(conn, "alerts", {"q": q})["total"], 0)
            self.assertEqual(dashboard._page(conn, "bridges", {"supported": "0"})["total"], 1)
            self.assertEqual(dashboard._page(conn, "paths", {"hop": "3", "track": "T2"})["total"], 1)
            wallets = dashboard._page(conn, "wallets", {"role": "deposit", "limit": "999", "page": "99"})
            self.assertEqual((wallets["limit"], wallets["page"], wallets["pages"], len(wallets["items"])),
                             (200, 2, 2, 5))
            chains = dashboard._page(conn, "chains", {})["items"]
            self.assertEqual(chains[0]["failure_pct"], 20)
            self.assertIsNone(chains[1]["failure_pct"])
            self.assertNotIn(HIDDEN, str(chains))

    def test_snapshot_and_csv(self):
        index = dashboard.export(self.path, self.out)
        html = index.read_text(encoding="utf-8")
        self.assertNotIn(HIDDEN, html)
        self.assertNotIn(XSS, html)
        self.assertNotIn("javascript:alert(1)", html)
        self.assertIn("connect-src 'none'", html)
        for tag in ("style", "script"):
            content = html.split("<" + tag + ">")[1].split("</" + tag + ">")[0]
            sha = base64.b64encode(hashlib.sha256(content.encode()).digest()).decode()
            self.assertIn("sha256-" + sha, html)
        snapshot = json.loads(re.search(r'id="data">(.*?)</script>', html, re.S)[1])
        self.assertEqual(snapshot["alerts"][0]["name"], XSS)
        for tab in dashboard.FIELDS:
            rows = json.loads((self.out / f"{tab}.json").read_text(encoding="utf-8"))
            self.assertEqual(snapshot[tab], rows)
            with (self.out / f"{tab}.csv").open(encoding="utf-8-sig", newline="") as f:
                data = list(csv.DictReader(f))
                self.assertEqual(len(data), len(rows))
                if tab == "alerts":
                    self.assertEqual(data[0]["reason"], "'  =1+2")
                if tab == "wallets":
                    self.assertEqual(len(data), 206)
        for formula in ("=2", "+1", "-1", "@formula", " \t=3", "\ufeff=4", "\ntext", "＝2"):
            self.assertEqual(dashboard._csv_value(formula), "'" + formula)

    def test_server(self):
        with dashboard.make_server(self.path, 0) as server:
            self.assertEqual(server.server_address[0], "127.0.0.1")
            worker = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
            worker.start()

            def request(path="/", status=200, method="GET", **headers):
                client = HTTPConnection(*server.server_address, timeout=3)
                try:
                    client.request(method, path, headers=headers)
                    reply = client.getresponse()
                    self.assertEqual(reply.status, status)
                    self.assertIn("frame-ancestors 'none'", reply.getheader("Content-Security-Policy"))
                    self.assertIsNone(reply.getheader("Access-Control-Allow-Origin"))
                    return reply.read()
                finally:
                    client.close()

            try:
                self.assertIn("온체인 모니터", request().decode())
                self.assertEqual(request(method="HEAD"), b"")
                self.assertEqual(json.loads(request("/api/summary"))["counts"]["wallets"], 206)
                for tab in dashboard.FIELDS:
                    items = json.loads(request("/api/" + tab + "?limit=1"))["items"]
                    self.assertEqual(len(items), 1)
                    self.assertNotIn(HIDDEN, str(items))
                self.assertEqual(json.loads(request("/api/wallets?chain=eth&role=hot"))["total"], 1)
                with self.conn:
                    db.add(self.conn, "eth", "hot", "0x" + "3" * 40, "new")
                self.assertEqual(json.loads(request("/api/wallets?chain=eth&role=hot"))["total"], 2)
                request("/api/wallets?page=abc", 400)
                request("/api/paths?bad=1", 400)
                request("/api/chains?q=a&q=b", 400)
                request("/.env", 404)
                request("/api/../state.db", 404)
                request("/api/summary", 403, Host="external.invalid")
                request("/api/summary", 403, Origin="https://example.invalid")
                request("/api/summary", 403, **{"Sec-Fetch-Site": "cross-site"})
                request("/api/summary", 405, "POST")
            finally:
                server.shutdown()
                worker.join(timeout=2)
