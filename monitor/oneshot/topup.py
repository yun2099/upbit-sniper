"""Catch up from a frozen snapshot. This module only uses unkeyed HTTP."""
import os,sys,collections,time,csv,json,sqlite3,threading,traceback,math
from .alchemy import BASE,OUT,CHAINS,save,read
from .. import db,providers,markets,other
from ..config import ALCHEMY_KEY_ENV, CORE,ROOT,PARENT,kst,pack,units,now,NA,EVM_ADDR,ZERO
from ..providers import Bucket,HTTP,RPC
from ..chains import EVM
from ..scanner import integer,parse_logs
from ..verify import TRANSFER
from ..engine import Engine
from concurrent.futures import ThreadPoolExecutor
from . import portal,accounts,complete,capture
from .graph import parse,profile
from .enrich import token_meta
from collections import Counter,defaultdict
os.environ.pop(ALCHEMY_KEY_ENV,None)
os.environ['HOST_RPS']='3'
C=CORE+('solana','xrp','tron')
INDEX=[c for c in CORE if c in portal.DS]
state=OUT/'state.db'
def audit(h,c,key,more=None):
    obj={'kst':kst(),'chain':c,'task':key,'requests':h.requests,'failures':h.failures,'status':h.status_counts,'err':h.errors}
    if more:obj.update(more)
    with (OUT/'public-http.jsonl').open('a') as f:print(pack(obj),file=f)
def public(c,h):
    rpc=RPC(c,h)
    rpc.urls=list(EVM[c]['urls'])
    if c in ('arb','op','base','pol','bsc'):rpc.urls=rpc.urls[1:]+rpc.urls[:1]
    if c=='bsc':rpc.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io']+rpc.urls
    return rpc
def exists(key):return (OUT/(key+'.json')).exists()
def connection():return db.connect(state,initialize=False)
def feeds(tag):
    if not state.exists():
        live=db.connect(initialize=False)
        dest=db.connect(state)
        live.backup(dest)
        live.close()
        dest.close()
    h=HTTP()
    q=connection()
    try:
        m,errors=markets.refresh(q,h,True)
        data={k:db.get(q,'feed:'+k) for k in markets.FEEDS}
        notices=data['notice'][:]
        for i in range(2,6):
            try: notices+=h.request(markets.FEEDS['notice'][0].replace('page=1&','page='+str(i)+'&'))['data']['notices']
            except Exception:break
        data['notice']=notices
        data.update(ts=now(),errors=errors)
        save('feeds-'+tag,data)
        print('markets',tag,len(m.markets),len(m.alpha),m.rate,len(notices),errors,flush=True)
    finally:
        q.close()
        audit(h,'shared','markets-'+tag)
def anchor(tag,prev):
    last=read('targets',BASE) if prev=='old' else read('tips-'+prev)
    def one(c):
        h=HTTP()
        row=dict(start=last[c]['target']+1)
        try:
            if c in EVM:
                rpc=public(c,h)
                n=integer(rpc.call('eth_blockNumber',[]))
                b=n-EVM[c]['confirm']
                head,orig=rpc.batch([('eth_getBlockByNumber',[hex(j),False]) for j in (b,row['start']-1)])
                if orig['hash']!=last[c]['hash'] or integer(head['number'])!=b:raise ValueError('fork')
                row.update(head=n,target=b,hash=head['hash'],ts=integer(head['timestamp']),prior=orig['hash'])
            else:
                n=other.height(c,h)
                row.update(head=n,target=n)
            row['time']=kst()
            print(tag,c,row['start'],row['target'],flush=True)
        finally:audit(h,c,'head-'+tag)
        return row
    with ThreadPoolExecutor(12) as pool:
        res=dict(zip(C,pool.map(one,C)))
    save('tips-'+tag,res)
def addresses(c):
    q=connection()
    v=set(db.wallets(q,c))
    v.update(r[0] for r in q.execute("select address from watched_tokens where chain=?",(c,)))
    q.close()
    plan=read('plan')
    return sorted(set(plan['universe'])|set(plan['relay'])|v)
def slice_query(h,c,aa,lo,hi,allb,keys=()):
    query=portal.evm(aa,allb)
    query['fields']['transaction']['input']=True
    if keys:query['transactions'].append({'to':list(keys)})
    rows=list(portal.stream(h,c,lo,hi,query))
    if rows[-1]['header']['number']!=hi:raise RuntimeError('lag')
    return rows
def indexed(c,tag):
    k=tag+'-rows-'+c
    if exists(k):return
    d=read('tips-'+tag)[c]
    lo,hi=d['start'],d['target']
    h=HTTP()
    plan=read('plan')
    extra=plan['hot'][c]+plan['event']
    aa=list(dict.fromkeys(extra+plan['pri'][c]+addresses(c)))
    keys=set(extra)
    rows=[]
    issues=[]
    def part(p,q,ad,first,retry=0):
        try:
            res=slice_query(h,c,ad,p,q,first,keys if first else ())
            if first:
                if len(res)!=q-p+1 or any(e['header']['number']!=j for j,e in enumerate(res,p)):raise ValueError('height mismatch')
                if any(x['header']['hash']!=y['header']['parentHash'] for x,y in zip(res,res[1:])):raise ValueError('parent mismatch')
            return res
        except Exception as e:
            if retry==0:
                time.sleep(3)
                return part(p,q,ad,first,1)
            if retry<4 and q-p>1000:
                mid=(q+p)//2
                return part(p,mid,ad,first,retry+1)+part(mid+1,q,ad,first,retry+1)
            issues.append([p,q,ad,type(e).__name__])
            return []
    try:
        for j in range(0,len(aa),800):
            sub=k+'-'+str(j)
            if exists(sub):
                rows.extend(read(sub));continue
            before=len(issues)
            chunk=part(lo,hi,aa[j:j+800],not j)
            if before==len(issues):save(sub,chunk)
            rows+=chunk
        headers={x['header']['number']:x['header'] for x in rows}
        assert len(headers)==hi-lo+1 and headers[lo]['parentHash']==d['prior'] and headers[hi]['hash']==d['hash']
        assert all(x['header']==headers[x['header']['number']] for x in rows)
        assert all(headers[i]['hash']==headers[i+1]['parentHash'] for i in range(lo,hi))
        save(k+'-gaps',issues)
        if not issues:
            save(k+'-addresses',aa)
            save(k,[x for x in rows if x.get('transactions') or x.get('logs')])
        print(tag,c,'indexed',len(aa),len(headers),'gaps',len(issues),'logs',sum(len(x.get('logs',[])) for x in rows),flush=True)
    finally:audit(h,c,'index-'+tag)
def full(c,tag):
    k=tag+'-rows-'+c
    if exists(k):return
    d=read('tips-'+tag)[c]
    lo,hi=d['start'],d['target']
    h=HTTP()
    rpc=public(c,h)
    prev=d['prior']
    out=[]
    try:
        for start in range(lo,hi+1,20):
            end=min(hi,start+19)
            sub=k+'-'+str(start)
            if exists(sub):
                rows=read(sub)
            else:
                for attempt in range(4):
                    try:
                        docs=rpc.batch([('eth_getBlockByNumber',[hex(i),True])for i in range(start,end+1)])
                        logs=defaultdict(list)
                        for l in rpc.get_logs(start,end,TRANSFER):
                            assert not l.get('removed')
                            logs[integer(l['blockNumber'])].append(l)
                        rows=[]
                        for n,b in enumerate(docs,start):
                            assert integer(b['number'])==n and all(x['blockHash']==b['hash'] for x in logs[n])
                            txs=[]
                            for t in b['transactions']:
                                if not t.get('to'):continue
                                x={f:t[f] for f in ('hash','to','from','nonce','value','transactionIndex','input')}
                                x.update(status=1,needsReceipt=True)
                                txs.append(x)
                            rows.append(dict(header=dict(number=n,timestamp=integer(b['timestamp']),hash=b['hash'],parentHash=b['parentHash']),transactions=txs,logs=logs[n]))
                        save(sub,rows)
                        break
                    except Exception:
                        if attempt==3:raise
                        time.sleep(6*(attempt+1))
            for x in rows:
                assert x['header']['parentHash']==prev
                prev=x['header']['hash']
            out.extend(rows)
            if (start-lo)%600==0:print(tag,c,start,hi,flush=True)
        assert prev==d['hash'] and len(out)==hi-lo+1
        aa=set(addresses(c))
        for _ in range(6):
            aa.update({x['to']for v in out for x in v['transactions'] if x['from'] in aa and integer(x['value'])>0 and x['input'] in ('','0x')})
        for v in out:
            v['transactions']=[t for t in v['transactions'] if t['from'] in aa or t['to'] in aa]
            v['logs']=[l for l in v['logs'] if any('0x'+x[-40:] in aa for x in l['topics'][1:3])]
        save(k+'-addresses',sorted(aa))
        save(k,[x for x in out if x['transactions'] or x['logs']])
        print(tag,c,'full',len(out),flush=True)
    finally:audit(h,c,'blocks-'+tag)
def non_evm(c,tag):
    # Redirect helper saves away from the earlier snapshot.
    capture.R=OUT
    h=HTTP()
    q=connection()
    d=read('tips-'+tag)[c]
    events=[]
    try:
        eng=Engine(q,c,markets.Markets(q))
        if c=='xrp':
            accounts.xr(h,eng,d,events)
            if d['history_start']>d['start']:raise ValueError('range')
            events=[e for e in events if e['block']>=d['start']]
        if c=='tron':
            accounts.tron(h,eng,d,events)
            for src in OUT.glob('tron-raw-*.json'):
                (OUT/(tag+'-'+src.name)).write_bytes(src.read_bytes())
        d['complete']=True
        save(tag+'-events-'+c,events)
        save(tag+'-account-'+c,d)
        print(tag,c,len(events),flush=True)
    finally:
        audit(h,c,'native-'+tag)
        q.close()
def run_chain(c,tag):
    try:
        if c in INDEX:indexed(c,tag)
        elif c in CORE:full(c,tag)
        elif c!='solana':non_evm(c,tag)
    except Exception as e:
        print('interrupted',c,type(e).__name__,traceback.extract_tb(e.__traceback__)[-1].lineno,flush=True)
def collect(tag,prev):
    if not exists('tips-'+tag):anchor(tag,prev)
    with ThreadPoolExecutor(9) as pool:
        list(pool.map(lambda c:run_chain(c,tag),['world','kaia','xrp','tron','eth','bsc','base','arb','op','pol','avax','linea']))
if __name__=='__main__':
    mode,tag=sys.argv[1:3]
    if mode=='catch':
        feeds(tag)
        collect(tag,sys.argv[3])
    if mode=='redo':
        for c in sys.argv[3:]:run_chain(c,tag)
    if mode=='feeds':feeds(tag)
