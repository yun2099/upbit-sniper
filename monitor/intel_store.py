"""Append-only observations. Only completed scans can supply a baseline or a T3 shortlist."""
import hashlib
import json
import os
import re
from urllib.parse import quote
from .config import ROOT, NA, EVM_ADDR, now, pack, kst, setting

SCHEMA = """
CREATE TABLE IF NOT EXISTS intel_runs(
 id INTEGER PRIMARY KEY,started INTEGER,finished INTEGER,modules TEXT,status TEXT,stats TEXT);
CREATE TABLE IF NOT EXISTS intel_audit(
 run INTEGER,ts INTEGER,source TEXT,host TEXT,code INTEGER,note TEXT);
CREATE TABLE IF NOT EXISTS intel_snapshots(
 run INTEGER,ts INTEGER,source TEXT,item TEXT,code INTEGER,status TEXT,valid INTEGER,
 digest TEXT,data TEXT,previous INTEGER,PRIMARY KEY(run,source,item));
CREATE INDEX IF NOT EXISTS intel_last ON intel_snapshots(source,item,valid,run DESC);
CREATE TABLE IF NOT EXISTS safe_watchlist(
 chain TEXT,address TEXT COLLATE NOCASE,symbol TEXT,source TEXT,ts INTEGER,
 PRIMARY KEY(chain,address));
CREATE TABLE IF NOT EXISTS intel_signals(
 id INTEGER PRIMARY KEY,run INTEGER,ts INTEGER,track TEXT,section TEXT,source TEXT,chain TEXT,
 symbol TEXT,grade TEXT,kind TEXT,score INTEGER,status TEXT,reason TEXT,reference TEXT,
 wallet TEXT,token TEXT,amount TEXT,recipient TEXT,detail TEXT);
CREATE INDEX IF NOT EXISTS intel_events ON intel_signals(section,run,ts);
CREATE TABLE IF NOT EXISTS intel_watchlist_rank(
 run INTEGER,ts INTEGER,rank INTEGER,track TEXT,chain TEXT,symbol TEXT,name TEXT,
 status TEXT,venues TEXT,base_score INTEGER,score INTEGER,token TEXT,priority INTEGER,
 reason TEXT,detail TEXT,PRIMARY KEY(run,rank));
"""
MIN_SCORE = 55
KRW_LABEL = '원화 승격 후보(외화 전용)'


def min_score():
    # CLI loads .env after importing this module.
    return setting('INTEL_MIN_SCORE', MIN_SCORE, 0)


def krw_min_score():
    return setting('INTEL_KRW_MIN_SCORE', 80, 0)


KEY = re.compile(r'(?:_KEY|_TOKEN|_SECRET|PASSWORD|WEBHOOK_URL|RPC_URL|CHAT_ID)$')
LINK = re.compile(r'https://(?:snapshot\.(?:org|box)/#/[^/?#]+/proposal/[a-zA-Z0-9_-]+|github\.com/[\w.-]+/[\w.-]+/(?:commit/[0-9a-f]{40}|releases(?:/tag/[\w.-]+)?)|xangle\.io/[\w./-]+)')


def forbidden():
    items = set()
    for k,v in os.environ.items():
        if KEY.search(k) and v:
            items.update([v,quote(v,safe='')])
    return items


def scrub(s, secrets):
    for x in secrets:
        if x in s:
            s = s.replace(x,'[비공개]')
    return s


def text(s, length=160):
    s = re.sub(r'(?i)(?:https?://|www\.)\S+|(?:bearer|token|secret|key)[ =:]+\S+','[생략]',str(s or ''))
    return ' '.join(re.sub(r'[\x00-\x1f\u202a-\u202e\u2066-\u2069]',' ',s).split())[:length]


class Store:
    def __init__(self,conn,modules):
        self.conn = conn
        self.started = now()
        self.secrets = forbidden()
        with conn:
            self.run = conn.execute("""INSERT INTO intel_runs(started,modules,status,stats)
                VALUES(?,?,'running','{}')""",(self.started,','.join(modules))).lastrowid
        self.boost = {}
        self.seen = set()
        self.stats = {}

    def safe(self,s):
        return scrub(s,self.secrets) if isinstance(s,str) else s

    def previous(self,source,item=''):
        row = self.conn.execute("""SELECT s.* FROM intel_snapshots s JOIN intel_runs r ON s.run=r.id
            WHERE r.status='done' AND s.source=? AND s.item=? AND valid=1 AND s.run<?
            ORDER BY s.run DESC LIMIT 1""",(source,item,self.run)).fetchone()
        return (json.loads(row['data']),row['ts']) if row else (None,None)

    def snap(self,source,item,data,code=200,status='',valid=None,previous=None):
        if valid is None:
            valid = not status and code==200
        body = self.safe(json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False))
        digest = hashlib.sha256(body.encode()).hexdigest()
        with self.conn:
            self.conn.execute("""INSERT INTO intel_snapshots VALUES(?,?,?,?,?,?,?,?,?,?)""",
               (self.run,now(),source,self.safe(item),code,self.safe(status or '확인'),int(valid),digest,body,previous))

    def event(self,section,source,kind,symbol='',*,chain='',grade='INFO',score=0,status='',reason='',
              reference='',wallet='',token='',amount='',recipient='',ts=None,detail=None,identity=''):
        if reference and not LINK.fullmatch(reference):
            reference = ''
        if identity:
            if identity in self.seen:
                return
            self.seen.add(identity)
        vals = (self.run,ts or now(),'T4',section,source,chain,symbol,grade,kind,score,
                status,reason,reference,wallet,token,amount,recipient,pack(detail or {}))
        with self.conn:
            self.conn.execute('INSERT INTO intel_signals VALUES(NULL,'+','.join(['?']*len(vals))+')',
                              tuple(map(self.safe,vals)))
        if symbol and score>0:
            key = (symbol,source,chain,token)
            self.boost[key] = max(score,self.boost.get(key,0))

    def finish(self,http,status='done'):
        self.stats.update(http.stats())
        with self.conn:
            self.conn.executemany('INSERT INTO intel_audit VALUES(?,?,?,?,?,?)',
                                  ((self.run,*map(self.safe,x)) for x in http.audit))
            self.conn.execute('UPDATE intel_runs SET finished=?,status=?,stats=? WHERE id=?',
                              (now(),status,self.safe(pack(self.stats)),self.run))


LATEST = """SELECT max(run) FROM intel_watchlist_rank JOIN intel_runs ON id=run
            WHERE intel_runs.status='done'"""


def priority(conn, fresh=True):
    # A tighter cutoff can veto existing rows. A lower one needs a new validation.
    rows = conn.execute(f"""SELECT run,ts,chain,token,symbol,name,score,status FROM intel_watchlist_rank
            WHERE run=({LATEST}) AND priority=1
              AND ((status='미상장' AND score>=?) OR (status='외화 전용' AND score>=?))
            ORDER BY rank""",(min_score(),krw_min_score()))
    return [dict(r,kst=kst(r['ts'])) for r in rows if EVM_ADDR.fullmatch(r['token'])
            and (not fresh or 0<=now()-r['ts']<=7*86400)]


def publish(conn,folder=ROOT/'exports'):
    folder.mkdir(exist_ok=True,parents=True)
    path = folder/'intel_priority_tokens.json'
    temp = folder/('.intel-priority-'+str(os.getpid())+'.tmp')
    temp.write_text(pack(priority(conn))+'\n',encoding='utf8')
    temp.replace(path)
