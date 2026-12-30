from .final_matrix import *
from .enrich import token_meta
from ..scanner import parse_logs
def tail(c):
    h=HTTP()
    rpc=RPC(c,h)
    if c=='arb':rpc.urls=rpc.urls[1:]+rpc.urls[:1]
    if c=='bsc':rpc.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io']+rpc.urls
    n=load('targets')[c]['target']
    lo,a={'arb':(537997455,'0x761015597681f6d5f0673e1f2168cc08395a6a40'),
          'kaia':(236411704,'0xc9c58284239270541ce79e7d0a4d4f1d569e9dbd'),
          'bsc':(142330013,'0x7ecad83c191d09ee764cc6d7e1580a102445f6d0')}[c]
    hi=min(lo+dict(kaia=300,bsc=720,arb=1300)[c],n)
    logs=[]
    issues=[]
    try:
        def query_logs(start,end):
            return rpc.call('eth_getLogs',[dict(fromBlock=hex(start),toBlock=hex(end),topics=[TRANSFER,'0x'+a[2:].zfill(64)])])
        try:logs=query_logs(lo,hi)
        except Exception:
            for j in range(lo,hi+1,90):logs.extend(query_logs(j,min(hi,j+89)))
        out=[]
        for x in logs:
            if len(x['topics'])!=3:continue
            e=parse_logs([x])[0][0]
            height=integer(x['blockNumber'])
            r=rpc.call('eth_getTransactionReceipt',[e['tx']])
            if integer(r['status'])!=1 or r['blockHash']!=x['blockHash']:raise ValueError('receipt mismatch')
            v=rpc.call('eth_getBlockByNumber',[hex(height),False])
            e.update(n=height,ts=integer(v['timestamp']),bh=v['hash'])
            out.append(e)
        md=token_meta(rpc,sorted({e['token'] for e in out}),n)
        save('tail-'+c+'-data',dict(events=out,meta=md))
        print(c,out,md,flush=True)
    except Exception as exc:issues.append(str(exc)[:180]);print(c,issues,flush=True)
    save('tail-'+c,dict(**stats(h),lo=lo,hi=hi,issues=issues,count=len(logs)))
if __name__=='__main__':
    for p in R.glob('finalmatrix-*.json'):
        if not (R/p.name.replace('finalmatrix','topup1')).exists():p.rename(R/p.name.replace('finalmatrix','topup1'))
    with ThreadPoolExecutor(10) as p:
        jobs=[p.submit(finish,c)for c in CORE]
        jobs.extend(p.submit(tail,c)for c in ('bsc','arb','kaia'))
        for f in jobs:f.result()
