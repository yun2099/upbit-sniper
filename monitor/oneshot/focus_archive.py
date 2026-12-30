"""Cross-check unresolved pre-deposit balances and concurrent same-block transfers."""
from .identity import *
def deltas():
    client=Client()
    client.rate=Bucket(3)
    counts=Counter()
    for c in CHAINS:
        key='focus-'+c
        if not exists(key):continue
        prior=read('targets',BASE).get(c,{}).get('target')
        data=read(key)
        h=HTTP()
        rpc=public(c,h)
        try:
            for k,r in data.items():
                a,t=k.split(':')
                if not r.get('ok'):continue
                n=r['block']
                def raw(block):
                    v=client.call(c,'eth_call',[dict(to=t,data='0x'+balance_data(a)),hex(block)])[2]
                    return uint(v)if v else None
                if r.get('old')is None and prior:
                    v=raw(prior)
                    if v is not None:r['old']=str(v);counts['prior']+=1
                if r.get('first_match')is None:
                    before,after=raw(n-1),raw(n)
                    if before!=None and after!=None:
                        r['delta']=str(after-before)
                        r['first_match']=int(r['raw'])==after-before
                        counts['delta']+=1
                if r.get('first_match')==False and int(r['delta'])!=0:
                    try:
                        result=rpc.call('eth_getLogs',[dict(address=t,topics=[TRANSFER],fromBlock=hex(n),toBlock=hex(n))])
                        logs,net=parse_logs(result)
                        if any(l['tx']==r['tx'] and l['idx']==r['index']for l in logs) and net[t,a]==int(r['delta']):
                            r['net_match']=True
                            r['logged_net']=str(net[t,a])
                            counts['net']+=1
                    except Exception:pass
            save(key,data)
        finally:audit(h,c,'first-net')
    client.f.close()
    print('focus archive',counts,flush=True)
if __name__=='__main__':deltas()
