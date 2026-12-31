"""Durable alert/graph store. One connection per worker, WAL, short block transactions."""
import csv
import hashlib
import json
import re
import sqlite3
from pathlib import Path
from .intel_store import SCHEMA as INTEL_SCHEMA
from .config import ROOT, PARENT, EVM_ADDR, now, canon, pack

# The public distribution does not include the per-address transaction archives.
# Use the observed roles only for the exact 2026-12-30 pool (37 hot, 5 observation only).
POOL_DIGEST = 'ef80f4e2b5bb827a2c8cb43b1a4d4df9b66c2f3f7ff37310f394c1a941bb1547'
POOL_OBSERVE = frozenset({
    '0x44894aeee56c2dd589c1d5c8cb04b87576967f97',
    '0xb3e8c75912438c2282e0afa51b41bff8e835bc88',
    '0x3554e6d529179a3dfb59fc0a21cf67b1cb2df8d0',
    '0xde0e4baa56149d7d0fb0cc94e2c82a0fc3387d6c',
    '0x55e909162d7f19bb68b2bbfbe0ae22beb7601f19',
})

SCHEMA = """
CREATE TABLE IF NOT EXISTS chains(
 chain TEXT PRIMARY KEY,net TEXT,name TEXT,head INTEGER,cursor INTEGER,ts INTEGER,status TEXT,
 requests INTEGER DEFAULT 0,failures INTEGER DEFAULT 0,error TEXT DEFAULT '',details TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS wallets(
 chain TEXT,address TEXT,role TEXT,hop INTEGER,ts INTEGER,source TEXT,path TEXT,active INTEGER,
 PRIMARY KEY(chain,address,role));
CREATE INDEX IF NOT EXISTS by_role ON wallets(chain,role,active);
CREATE TABLE IF NOT EXISTS paths(
 id TEXT PRIMARY KEY,ts INTEGER,chain TEXT,track TEXT,hop INTEGER,src TEXT,dst TEXT,asset TEXT,
 token TEXT,amount TEXT,tx TEXT,link TEXT,path TEXT,kind TEXT,block INTEGER,elapsed INTEGER);
CREATE INDEX IF NOT EXISTS incoming ON paths(chain,dst,token,ts DESC);
CREATE INDEX IF NOT EXISTS outgoing ON paths(chain,src,token,ts DESC);
CREATE TABLE IF NOT EXISTS alerts(
 id TEXT PRIMARY KEY,ts INTEGER,chain TEXT,track TEXT,grade TEXT,kind TEXT,token TEXT,
 symbol TEXT,name TEXT,amount TEXT,krw TEXT,liquidity TEXT,volume TEXT,alpha TEXT,
 wallet TEXT,hop INTEGER,path TEXT,tx TEXT,link TEXT,reason TEXT,detail TEXT,sent TEXT);
CREATE INDEX IF NOT EXISTS alerts_recent ON alerts(ts DESC,grade);
CREATE TABLE IF NOT EXISTS bridges(
 id TEXT PRIMARY KEY,ts INTEGER,chain TEXT,hop INTEGER,wallet TEXT,name TEXT,canonical INTEGER,
 destination TEXT,supported INTEGER,recipient TEXT,asset TEXT,amount TEXT,tx TEXT,link TEXT,
 path TEXT,grade TEXT,evidence TEXT);
CREATE TABLE IF NOT EXISTS bithumb_tests(
 chain TEXT,address TEXT,token TEXT,sender TEXT,ts INTEGER,tx TEXT,test TEXT,bulk TEXT,
 PRIMARY KEY(chain,address,token,sender));
CREATE TABLE IF NOT EXISTS bithumb_funding(
 chain TEXT,src TEXT,dst TEXT,ts INTEGER,tx TEXT,PRIMARY KEY(chain,src,dst));
CREATE TABLE IF NOT EXISTS cache(k TEXT PRIMARY KEY,ts INTEGER,v TEXT);
CREATE TABLE IF NOT EXISTS blocks(chain TEXT,n INTEGER,hash TEXT,ts INTEGER,PRIMARY KEY(chain,n));
CREATE TABLE IF NOT EXISTS balances(chain TEXT,address TEXT,token TEXT,raw TEXT,block INTEGER,
 PRIMARY KEY(chain,address,token));
CREATE TABLE IF NOT EXISTS delivery(id TEXT,channel TEXT,status TEXT,tries INTEGER DEFAULT 0,
 due INTEGER,PRIMARY KEY(id,channel));
CREATE TABLE IF NOT EXISTS pending(id TEXT PRIMARY KEY,chain TEXT,ts INTEGER,due INTEGER,data TEXT);
CREATE TABLE IF NOT EXISTS jobs(chain TEXT,task TEXT,ts INTEGER,cursor INTEGER,total INTEGER,
 errors INTEGER,info TEXT,PRIMARY KEY(chain,task));
CREATE TABLE IF NOT EXISTS watched_tokens(chain TEXT,address TEXT,token TEXT,hop INTEGER,
 path TEXT,ts INTEGER,PRIMARY KEY(chain,address,token));
CREATE TABLE IF NOT EXISTS xrpl(
 id TEXT PRIMARY KEY,ts INTEGER,block INTEGER,tx TEXT,kind TEXT,src TEXT,dst TEXT,
 tag INTEGER,issuer TEXT,currency TEXT,symbol TEXT,amount TEXT,change TEXT,paired_tx TEXT,total TEXT);
CREATE INDEX IF NOT EXISTS matching_tag ON xrpl(dst,issuer,currency,tag,ts);
CREATE TABLE IF NOT EXISTS seeds(chain TEXT,role TEXT,address TEXT,PRIMARY KEY(chain,role,address));
CREATE TABLE IF NOT EXISTS reverse_runs(
 id INTEGER PRIMARY KEY,started INTEGER NOT NULL,updated INTEGER NOT NULL,status TEXT NOT NULL,
 hours INTEGER,cap INTEGER,min_usd TEXT,stats TEXT,plan TEXT);
CREATE TABLE IF NOT EXISTS reverse_items(
 run INTEGER,chain TEXT,token TEXT,symbol TEXT,rank INTEGER,info TEXT,
 status TEXT DEFAULT 'queued',logs INTEGER,tests INTEGER,pairs INTEGER,hits INTEGER,note TEXT,
 PRIMARY KEY(run,chain,token));
CREATE TABLE IF NOT EXISTS reverse_pages(
 run INTEGER,chain TEXT,token TEXT,lo INTEGER,hi INTEGER,source TEXT,body BLOB,
 PRIMARY KEY(run,chain,token,lo));
CREATE TABLE IF NOT EXISTS reverse_tests(
 chain TEXT,token TEXT,src TEXT,dst TEXT,raw TEXT,block INTEGER,idx INTEGER,tx TEXT,ts INTEGER,
 PRIMARY KEY(chain,token,tx,idx)) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS reverse_recent ON reverse_tests(chain,token,ts);
CREATE TABLE IF NOT EXISTS reverse_watch(
 chain TEXT,address TEXT,token TEXT,ts INTEGER,block INTEGER,idx INTEGER,alert TEXT,
 status TEXT,critical TEXT,PRIMARY KEY(chain,address,token));
CREATE TABLE IF NOT EXISTS sol_funds(
 address TEXT PRIMARY KEY,src TEXT,ts INTEGER,slot INTEGER,tx TEXT,amount TEXT,activity INTEGER);
CREATE TABLE IF NOT EXISTS sol_ata(
 account TEXT,tx TEXT,slot INTEGER,ts INTEGER,owner TEXT,mint TEXT,payer TEXT,source TEXT,
 status TEXT,event TEXT,PRIMARY KEY(account,tx));
CREATE INDEX IF NOT EXISTS sol_pending ON sol_ata(owner,mint,status);
"""


def connect(path=ROOT/'state.db', *, initialize=True):
    db = sqlite3.connect(str(path), timeout=30)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA busy_timeout=30000')
    if initialize:
        db.execute('PRAGMA journal_mode=WAL')
        db.executescript(SCHEMA + INTEL_SCHEMA)
    return db


def get(db, key, default=None, ttl=None):
    v = db.execute('SELECT * FROM cache WHERE k=?', (key,)).fetchone()
    return json.loads(v['v']) if v and (ttl is None or now()-v['ts'] <= ttl) else default


def put(db, key, data):
    db.execute('INSERT OR REPLACE INTO cache VALUES (?,?,?)', (key, now(), pack(data)))


def add(db, chain, role, addr, source, hop=0, ts=None, path=None, active=True):
    addr = canon(addr)
    return db.execute('INSERT OR IGNORE INTO wallets VALUES(?,?,?,?,?,?,?,?)',
                      (chain,addr,role,hop,ts or now(),source,path or addr,int(active))).rowcount


def seed(db, chain, role, addr, source):
    db.execute('INSERT OR IGNORE INTO seeds VALUES(?,?,?)', (chain,role,canon(addr)))
    add(db,chain,role,addr,source)


def bootstrap(db):
    from .chains import EXTRA_SEEDS
    # The two CSV files have unrelated schemas. No filename glob.
    if not get(db,'initial_seeds'):
        with db:
            with (PARENT/'Upbit-Gas-Wallets-20261230.csv').open(encoding='utf-8-sig',newline='') as f:
                deposits = {x['수신 지갑'].lower() for x in csv.DictReader(f)}
            with (PARENT/'Upbit-Event-Wallets-20261230.csv').open(encoding='utf-8-sig',newline='') as f:
                events = {x['지갑 주소'].lower() for x in csv.DictReader(f)
                          if x['분류'].startswith('공지 총량 일치') and x['대상'] in ('LIT','OPG')}
            with (PARENT/'Upbit-Event-Wallets-20261230.csv').open(encoding='utf-8-sig',newline='') as f:
                for x in csv.DictReader(f):
                    if x['네트워크']=='XRP Ledger' and x['분류']!='운영 추정':
                        seed(db,'xrp','observe',x['지갑 주소'],'XRP 수량 비교용 · 귀속 미확인')
            if not events or not deposits or not all(EVM_ADDR.fullmatch(a) for a in events|deposits):
                raise ValueError('원본 CSV 주소 또는 형식 확인 필요')
            for a in sorted(deposits):
                seed(db,'evm','deposit',a,'가스 수신 CSV')
            for a in sorted(events):
                seed(db,'evm','event',a,'공지 총량 일치 · 용도 미확정')
            text = (PARENT/'AGENTS.md').read_text()
            table = re.findall(r'^\| \*\*([^*]+)\*\* \| ([^|]+) \| `(0x[0-9a-fA-F]{40})`', text, re.M)
            net = {'Ethereum':'eth','BNB Smart Chain':'bsc','Arbitrum One':'arb','Base':'base',
                   'Polygon':'pol','Avalanche C-Chain':'avax','World Chain':'world','Linea':'linea'}
            if len(table)<15:
                raise ValueError('AGENTS.md 시드 표를 확인하세요')
            for label, kind, a in table:
                chains = ('eth','base','arb','op','linea') if 'Multi-chain' in label else [net.get(label)]
                for c in filter(None,chains):
                    for word, role in [('콜드','cold'),('분배','main'),('핫','hot'),('가스','gas')]:
                        if word in kind:
                            seed(db,c,role,a,'AGENTS.md · '+kind)
            pool_bytes = (PARENT/'data/eth_pool.json').read_bytes()
            pool = json.loads(pool_bytes)
            known_pool = hashlib.sha256(pool_bytes).hexdigest()==POOL_DIGEST
            for a in pool:
                if not EVM_ADDR.fullmatch(a):
                    raise ValueError('eth_pool 주소 형식 오류')
                f = PARENT/'data/routes/txlist'/(a+'.json')
                if not f.is_file():
                    role='hot' if known_pool and a.lower() not in POOL_OBSERVE else 'pool_watch'
                    origin='2026-12-30 출금처 분류 · 공개 시드' if known_pool else '출금처 자료 미확인'
                    seed(db,'eth',role,a,origin)
                    continue
                history = json.loads(f.read_text())
                dst = {v['to'] for v in history if v['from'].lower()==a.lower()
                       and int(v['value'])>0 and v.get('isError')!='1'}
                role = 'hot' if len(dst)>=10 else 'pool_watch'
                seed(db,'eth',role,a,f'동시 분배 후보 · 관측 출금처 {len(dst)}곳')
            put(db,'initial_seeds',{'deposit':len(deposits),'event':len(events),'pool':len(pool)})
    with db:
        for c,role,a,source in EXTRA_SEEDS:
            if c=='evm' and role=='bithumb_funder':
                # Move only the former built-in seed. Keep user labels, history
                # and the chain-specific first-payment records intact.
                moved=db.execute("""UPDATE OR IGNORE wallets SET chain='evm',source=?
                    WHERE chain='eth' AND address=? AND role=? AND source=?""",
                    (source,a,role,'빗썸 B 최초 가스 공급원 · 2025-03-21'))
                if moved.rowcount:
                    db.execute("""UPDATE OR IGNORE seeds SET chain='evm'
                        WHERE chain='eth' AND address=? AND role=?""",(a,role))
            seed(db,c,role,a,source)
        from .chains import EVM
        for c in EVM:
            if not db.execute("SELECT 1 FROM wallets WHERE chain=? AND role IN ('hot','gas','cold')",(c,)).fetchone():
                for r in db.execute("SELECT address FROM wallets WHERE chain='eth' AND role IN ('cold','hot')"):
                    seed(db,c,'cross_hot',r['address'],'이더리움 동일 주소 대조 · 이 체인 귀속 미확인')
        seed(db,'eth','recovery','0x03f54240e0722811b654921bbfb7142c99fc15d8','0.12 ETH 회수 대조군')
    return get(db,'initial_seeds')


def wallets(db,c,evm=True):
    active = {}
    for r in db.execute('SELECT * FROM wallets WHERE chain IN (?,?) AND active=1',
                        (c,'evm' if evm else c)):
        active.setdefault(r['address'],{})[r['role']] = dict(r)
    return active


def progress(db,c,task,cursor,total,errors,info):
    db.execute('INSERT OR REPLACE INTO jobs VALUES(?,?,?,?,?,?,?)',
               (c,task,now(),cursor,total,errors,info))
