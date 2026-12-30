"""Independent negative controls for balanceOf; classify first-log senders by code, with Safe probe."""
from .identity import *
from .delta import getmany
CONTROL=['0x7e68fe4afdb79884ac459ae212ed6dcddb614e5b','0xecef0337b7cf700f60e6a4221429873aa20d9a4e']
def controls(c,hist,tag):
    h=HTTP()
    rpc=public(c,h)
    errors=[]
    k='controls-'+c
    cc=read(k) if exists(k) else dict(controls={},senders={})
    for u in rpc.urls:h.buckets.setdefault(u.split('/')[2],Bucket(1.7))
    try:
        n=integer(rpc.call('eth_blockNumber',[]))-EVM[c]['confirm']
        md=read('verified-'+c)
        tt={t for a,t,b,j in md['values']if int(b or 0)>0}
        contracts=sorted(t for t in tt if t not in cc['controls'] or None in cc['controls'][t][1:])
        for i,g in enumerate(chunks(contracts,100)):
            pairs=[(a,t)for t in g for a in CONTROL]
            try:
                values=batch_balances(rpc,pairs,n)
                for t,x,y in zip(g,values[::2],values[1::2]):
                    cc['controls'][t]=[n,str(x)if x!=None else None,str(y)if y!=None else None]
            except Exception as e:errors.append(['control',len(g),type(e).__name__])
            if len(errors)>6:break
            if i%20==0:save(k,cc)
        save(k,cc)
        addrs=sorted(set(x[3]for x in hist.values())-set(cc['senders'])-{ZERO})
        for i,g in enumerate(chunks(addrs,50)):
            calls=[('eth_getCode',[a,hex(n)])for a in g]
            code=getmany(rpc,calls,10,errors)
            contracts=[]
            for a,bytecode in zip(g,code):
                if bytecode is None:continue
                kind='일반 EOA 추정(조회 블록)' if bytecode=='0x' else '위임 EOA' if bytecode.startswith('0xef0100') else '스마트 계약'
                cc['senders'][a]=[n,kind]
                if kind=='스마트 계약' and a not in tt:contracts.append(a)
            if contracts:
                # Detect proxies reporting a Safe-compatible threshold, never infer beneficial ownership.
                for a in contracts:
                    if len(errors)>10:break
                    if a not in {v[3]for (w,t),v in hist.items() if t in read_cg.get(c,{})}:continue
                    try:cc['senders'][a]=[n,label(rpc,a,n)]
                    except Exception:pass
            save(k,cc)
        print(c,'controls',len(cc['controls']),'both',sum(x and x==y and int(x)>0 or 0 for n,x,y in cc['controls'].values()),'senders',len(cc['senders']),len(errors),flush=True)
    finally:audit(h,c,'controls-'+tag)
if __name__=='__main__':
    read_cg=read('coingecko')['mapping']
    hist=historical()
    with ThreadPoolExecutor(5)as pool:
        jobs=[pool.submit(controls,c,hist[c],sys.argv[1])for c in CHAINS]
        for j in jobs:
            try:j.result()
            except Exception as e:print(type(e).__name__,flush=True)
