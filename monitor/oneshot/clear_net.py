"""Resolve partial watched-subset deltas with whole-contract logs at the matching block."""
from .recover_delta import *
def clear(c,tag):
    h=HTTP()
    rpc=public(c,h)
    if c in ('base','eth','arb'):rpc.urls=list(EVM[c]['urls'])
    for u in rpc.urls:h.buckets.setdefault(u.split('/')[2],Bucket(1.3))
    ev=read('evidence-'+c)
    issues=[]
    def key(x):return x['tx']+'-'+str(x['idx'])
    blocks=defaultdict(list)
    for x in read('flow-'+tag+'-'+c)['logs']:
        if ev.get(key(x),{}).get('state')=='partial':blocks[x['n']].append(x)
    total=0
    try:
        for ns in chunks(sorted(blocks),20):
            calls=[]
            for n in ns:
                tt=sorted({x['token']for x in blocks[n]})
                calls.append(('eth_getLogs',[dict(address=tt if len(tt)>1 else tt[0],topics=[TRANSFER],fromBlock=hex(n),toBlock=hex(n))]))
            results=getmany(rpc,calls,4,issues)
            for n,logs in zip(ns,results):
                if not logs or any(l['blockHash']!=blocks[n][0]['bh'] for l in logs):continue
                items,net=parse_logs(logs)
                ids={key(x)for x in items}
                for x in blocks[n]:
                    k=key(x)
                    if k not in ids:continue
                    r=ev[k];t=x['token']
                    real={a:[u,v,str(net[t,a])]for a,(u,v,_)in r['balances'].items()}
                    if any(NA in l for l in real.values()):continue
                    ok=any(int(z) for u,v,z in real.values()) and all(valid_delta(int(u),int(v),int(r['supply']),int(z))for u,v,z in real.values())
                    r.update(balances=real,state='ok' if ok else 'mismatch',scope='블록 전체 계약 로그')
                    total+=1
            save('evidence-'+c,ev)
        print(c,len(blocks),total,Counter(r['state']for r in ev.values()),h.errors[:1],flush=True)
    finally:audit(h,c,'full-net-'+tag)
if __name__=='__main__':
    with ThreadPoolExecutor(4)as p:list(p.map(lambda c:clear(c,sys.argv[1]),sys.argv[2:]or CORE))
