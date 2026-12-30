from .snapshot import *
from .compact import query
from ..verify import batch_balances,balance_data,uint
def finish(c):
    h=HTTP()
    rpc=RPC(c,h)
    if c in ('arb','op','pol','bsc','eth'):rpc.urls=rpc.urls[1:]+rpc.urls[:1]
    if c=='bsc':rpc.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io']+rpc.urls
    n=load('targets')[c]['target']
    p=R/f'matrix-{c}.jsonl'
    seen=set()
    if p.exists():
        for row in map(json.loads,p.open()):seen.update(row['wallets'])
        tt=row['tokens']
    else:tt=['0xd077a400968890eacc75cdc901f0356c943e4fdb']
    aa=sorted(({a for r in map(json.loads,(R/'matrix-eth.jsonl').open()) for a in r['wallets']}|set(load('totals')['uncovered']))-seen)
    chunksize=260
    try:
        for j in range(0,len(aa),chunksize):
            part=aa[j:j+chunksize]
            try:hits=query(rpc,part,tt,n)
            except Exception:
                pairs=[(a,t) for a in part for t in tt];hits=[]
                for k in range(0,len(pairs),80):
                    chunk=pairs[k:k+80]
                    try:vals=batch_balances(rpc,chunk,n)
                    except Exception:
                        vals=[]
                        for z in range(0,len(chunk),10):
                            vals.extend(map(uint,rpc.batch([('eth_call',[{'to':t,'data':'0x'+balance_data(a)},hex(n)]) for a,t in chunk[z:z+10]])))
                    hits.extend([a,t,str(v) if v else None]for (a,t),v in zip(chunk,vals) if v!=0)
            if len(hits)==len(part)*len(tt) and all(x[2] is None for x in hits):raise RuntimeError('unavailable contracts')
            with p.open('a') as f:print(pack(dict(block=n,kst=kst(),host=rpc.urls[0].split('/')[2].split('@')[-1],wallets=part,tokens=tt,hits=hits)),file=f)
            print(c,len(part),len(hits),flush=True)
            seen.update(part)
    finally:save('finalmatrix-'+c,dict(**stats(h),wallets=len(seen)))
if __name__=='__main__':
    with ThreadPoolExecutor(10) as p:list(p.map(finish,CORE))
