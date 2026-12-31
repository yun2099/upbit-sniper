"""One-shot Token API adapter. Never serialize credentials, URLs, exceptions or page cursors."""
import http.client, json, os, re, threading, time, sys, csv, collections, sqlite3
from concurrent.futures import ThreadPoolExecutor
from ..config import ALCHEMY_KEY_ENV, ROOT, PARENT, EVM_ADDR, kst, pack, load_env, CORE, now, NA
from ..chains import EVM
from ..providers import ALCHEMY, RPC, Bucket
from .. import db
BASE=ROOT/'runs'/'20261230'
OUT=ROOT/'runs'/'20261230_alchemy'
CHAINS=('base','arb','op','pol','world','bsc','eth','linea','avax','zksync')
SEED='0x38c7cd27b15675489c5a9d369e6a40a748667946'

def save(name,obj):
    dst=OUT/(name+'.json')
    tmp=dst.with_suffix('.tmp')
    tmp.write_text(pack(obj))
    tmp.replace(dst)

def read(name,folder=OUT):
    return json.loads((folder/(name+'.json')).read_text())

class Client:
    def __init__(self):
        self.key=os.environ.pop(ALCHEMY_KEY_ENV,'')
        if not self.key:
            load_env()
            self.key=os.environ.pop(ALCHEMY_KEY_ENV,'')
        if not re.fullmatch(r'[a-zA-Z0-9_-]{6,256}',self.key):raise RuntimeError('configuration')
        self.conn=threading.local()
        self.rate=Bucket(13.2)
        self.hosts={c:Bucket(3.9) for c in CHAINS}
        self.pause=0
        self.lk=threading.Lock()
        self.f=(OUT/'token-http.jsonl').open('a',buffering=1)
    def call(self,c,method,params):
        host=ALCHEMY[c]+'-mainnet.g.alchemy.com'
        if not hasattr(self.conn,'pool'):self.conn.pool={}
        pool=self.conn.pool
        self.hosts[c].take()
        self.rate.take()
        while time.monotonic()<self.pause:time.sleep(.25)
        status=0
        err='ok'
        result=None
        try:
            if c not in pool:pool[c]=http.client.HTTPSConnection(host,timeout=14)
            conn=pool[c]
            conn.request('POST','/v2/'+self.key,pack(RPC.body(method,params)).encode(),{'Content-Type':'application/json'})
            resp=conn.getresponse()
            status=resp.status
            raw=resp.read()
            if status==429:self.pause=time.monotonic()+max(12,min(120,int(resp.getheader('Retry-After','15'))))
            if status!=200:err='http'
            else:
                obj=json.loads(raw)
                if obj.get('error'):
                    code=obj['error'].get('code')
                    err='rpc_'+(str(code) if type(code)==int else 'error')
                    if code==429:self.pause=time.monotonic()+15
                elif obj.get('result') is None or obj.get('id')!=1:err='format'
                else:result=obj['result']
        except Exception as exc:
            err=type(exc).__name__
            if c in pool:pool.pop(c).close()
        with self.lk:
            print(pack([now(),c,method,status,err]),file=self.f)
        return status,err,result
    def page(self,c,a,pg=None):
        params=[a,'erc20']+([{'pageKey':pg}] if pg else [])
        status,err,res=self.call(c,'alchemy_getTokenBalances',params)
        rows=[]
        if err!='ok':return status,err,[],None
        try:
            assert res['address'].lower()==a and isinstance(res['tokenBalances'],list)
            for e in res['tokenBalances']:
                t=e['contractAddress'].lower()
                if not EVM_ADDR.fullmatch(t):raise ValueError()
                v=e.get('tokenBalance')
                rows.append((t,None if e.get('error') or v is None else str(int(v,16))))
            nxt=res.get('pageKey')
            if nxt and not isinstance(nxt,str):raise ValueError()
            return status,'ok',rows,nxt
        except Exception:return status,'invalid_page',[],None

def probe():
    cli=Client()
    def test(c):
        st,er,chain=cli.call(c,'eth_chainId',[])
        valid=er=='ok' and int(chain,16)==EVM[c]['id']
        stat,err,rows,pg=cli.page(c,SEED)
        return dict(chain_id_ok=valid,chain_http=st,http=stat,token=err,entries=len(rows),more=bool(pg),kst=kst())
    with ThreadPoolExecutor(3) as pool:
        result=dict(zip(CHAINS,pool.map(test,CHAINS)))
    save('probe',result)
    for c,v in result.items():print(c,v,flush=True)

if __name__=='__main__' and sys.argv[-1]=='probe':probe()

def plan():
    from .scout import wallets
    q=db.connect(initialize=False)
    events,old,_,multi,rows=wallets(q)
    new=[r['address'] for r in csv.DictReader((BASE/'new_wallets.csv').open(encoding='utf-8-sig'))]
    native={'베이스':'base','아비트럼':'arb','옵티미즘':'op','폴리곤':'pol','월드체인':'world','리네아':'linea','아발란체 C체인':'avax','BNB 스마트 체인':'bsc','이더리움':'eth'}
    sources={c:sorted({r['수신 지갑'].lower() for r in rows if native.get(r['체인'])==c}) for c in CHAINS}
    assert len(new)==33 and len(events)==2 and len(set().union(*map(set,sources.values())))==3020
    relay={r[0] for r in q.execute("select address from wallets where role in ('relay','gas_receiver')")} | set(old)
    profiles=read('nonce-eth-data',BASE)['profiles']
    relay.update(a for a,(n,ct) in profiles.items() if n<=50 and not ct)
    for f in BASE.glob('graph-*-data.json'):
        d=json.loads(f.read_text())
        relay.update(d['watch'])
        relay.update(a for a,(n,ct) in d['prof'].items() if n<=50 and not ct)
    universe=set()
    active=set()
    known={}
    for c in CORE:
        for r in map(json.loads,(BASE/f'matrix-{c}.jsonl').open()):
            universe.update(r['wallets'])
            active.update(a for a,t,v in r['hits'] if v and int(v))
            known[c]=r['tokens']
    assert len(universe)==3892
    hot={c:sorted({r[0] for r in q.execute("select address from wallets where chain=? and role in ('gas','hot','main','cold','pool_watch')",(c,))}) for c in CHAINS}
    q.close()
    pri={c:list(dict.fromkeys(events+new+sorted(relay)+sorted(set(multi))+([] if c=='eth' else sources[c])+hot[c])) for c in CHAINS}
    rest={c:sorted(universe-set(pri[c]),key=lambda a:(a not in active,a not in sources[c],a not in set().union(*map(set,sources.values())),a)) if c in CHAINS[:8] else [] for c in CHAINS}
    assert all(EVM_ADDR.fullmatch(a) for v in pri.values() for a in v)
    result=dict(universe=sorted(universe),sources=sources,active=sorted(active),known=known,event=events,new=new,relay=sorted(relay),multi=sorted(set(multi)),hot=hot,pri=pri,rest=rest)
    save('plan',result)
    print('common',len(relay),len(set(multi)),len(active))
    for c in CHAINS:print(c,len(sources[c]),len(pri[c]),len(rest[c]))
    return result

def inventories():
    return [json.loads(line) for line in (OUT/'balances.jsonl').open() if line.endswith('\n') and line.strip()] if (OUT/'balances.jsonl').exists() else []

def scan(extra=None):
    plan0=read('plan')
    ok=read('probe')
    assert all(x['chain_id_ok'] and x['http']==200 and x['token']=='ok' for x in ok.values())
    cli=Client()
    done={(v['c'],v['a']) for v in inventories() if v['complete']}
    lk=threading.Lock()
    f=(OUT/'balances.jsonl').open('a',buffering=1)
    stop=threading.Event()
    def do(item):
        c,a,p=item
        if stop.is_set():return
        seen=set()
        rows=[]
        cur=None
        pages=0
        complete=False
        er=''
        while True:
            for rep in range(3):
                st,er,vals,nxt=cli.page(c,a,cur)
                if er=='ok':break
                if st in (401,402,403) or er in ('rpc_-32601','rpc_-32602'):
                    stop.set()
                    break
                time.sleep(2**rep)
            if er!='ok':break
            rows+=vals
            pages+=1
            if not nxt:
                complete=True
                break
            if nxt in seen or pages>=100:
                er='pagination'
                break
            seen.add(nxt)
            cur=nxt
        with lk:
            print(pack(dict(c=c,a=a,p=p,ts=now(),pages=pages,complete=complete,error=er,rows=rows)),file=f)
            if complete:done.add((c,a))
            if len(done)%500==0 or not complete:print(kst(),len(done),c,er,flush=True)
    groups=[('pri',plan0['pri']),('rest',plan0['rest'])] if not extra else [('update',read(extra))]
    for p,group in groups:
        todo={c:collections.deque((c,a,p) for a in group[c] if (c,a) not in done) for c in CHAINS}
        order=[]
        while any(todo.values()):
            for c,q in todo.items():
                if q:order.append(q.popleft())
        print(kst(),p,len(order),flush=True)
        with ThreadPoolExecutor(10) as pool:
            for _ in pool.map(do,order):
                if stop.is_set():break
        if stop.is_set():break
    print(kst(),'finished',len(done),flush=True)
    f.close()
    cli.f.close()

if __name__=='__main__':
    if sys.argv[-1]=='plan':plan()
    if sys.argv[1]=='scan':scan(sys.argv[2] if len(sys.argv)>2 else None)
