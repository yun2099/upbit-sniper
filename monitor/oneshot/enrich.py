from .graph import *
from .proofs import matrix,contract_check
from ..verify import aggregate, MC, string, uint, prove, token_meta
from ..config import ZERO
from ..scanner import parse_logs

def analyze(c):
    key='detail-'+c
    if not (R/('graph-'+c+'-data.json')).exists():return
    h=HTTP()
    conn=db.connect(initialize=False)
    m=markets.Markets(conn)
    if not m.ready:raise RuntimeError('reference')
    eng=Engine(conn,c,m)
    rpc=RPC(c,h)
    if c in ('arb','op'):rpc.urls=rpc.urls[1:]+rpc.urls[:1]
    g=load('graph-'+c+'-data')
    n=load('targets')[c]['target']
    tokens={l['token'] for l in g['logs']}
    if (R/('extra-'+c+'-data.json')).exists():tokens.update(t for a,t,v,o in load('extra-'+c+'-data') if v and v!='0' and (o is None or o!=v))
    tokens.update(t for a,t in matrix(c))
    meta=token_meta(rpc,sorted(tokens),n)
    for t,d in meta.items():
        d['exclude']=m.exclude(c,t,d['asset'],d['name'])
    save(key+'-meta',meta)
    candidates=[]
    for e in g['logs']:
        t=e['token']
        d=meta[t]
        if not d['exclude']:candidates.append(e)
    print(c,'watch tx',Counter(meta[e['token']]['asset'] for e in candidates),flush=True)
    verified=[]
    cache={}
    for e in candidates:
        t=e['token']
        block=e['n']
        try:
            if (t,block) not in cache:
                doc=rpc.call('eth_getLogs',[dict(address=t,fromBlock=hex(block),toBlock=hex(block),topics=[TRANSFER])])
                cache[t,block]=parse_logs(doc)
            hits,net=cache[t,block]
            if not any(all(e[k]==v[k] for k in ('src','dst','tx','idx','token','raw')) for v in hits):raise ValueError('log mismatch')
            prove(rpc,e,block,net)
            m.decorate(h,c,e)
        except Exception as exc:e.update(error=str(exc)[:160])
        verified.append(e)
    save(key+'-data',verified)
    save(key,dict(**stats(h),contracts=len(tokens),candidates=len(candidates)))
    conn.close()
if __name__=='__main__':
    with ThreadPoolExecutor(6) as p:
        list(p.map(analyze,sys.argv[1:] or CORE))
