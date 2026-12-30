from .delta import *
def test(c):
    h=HTTP()
    rpc=public(c,h)
    doc=read('flow-first-'+c)
    xs=doc['logs']
    if not xs:return
    x=xs[len(xs)//2]
    n=x['n']
    addr=x['token']
    aa=x['dst']
    calls=[('eth_getLogs',[dict(address=addr,fromBlock=hex(n),toBlock=hex(n),topics=[TRANSFER])]),('eth_call',[dict(to=MC,data=aggregate([(addr,balance_data(aa))])),hex(n)])]
    for u in rpc.urls[:]:
        rpc.urls=[u]
        z=[]
        for m,p in calls:
            try:
                r=rpc.call(m,p)
                z.append(len(r))
            except Exception as e:z.append(h.errors[-1] if h.errors else type(e).__name__)
        print(c,u.split('/')[2],z,flush=True)
    audit(h,c,'rpc-test')
with ThreadPoolExecutor(6)as pool:list(pool.map(test,sys.argv[1:]))
