from .graph import *
from ..bridges import parse_bridge
def main():
    h=HTTP()
    n=load('targets')['eth']['target']
    v=load('nonce-eth-data')
    networks=set(markets.Markets(db.connect(initialize=False)).networks)
    missing={a:set(range(v['profiles'][a][0]))-set(map(int,l)) for a,l in v['known'].items()}
    missing={a:ns for a,ns in missing.items() if ns}
    found=[]
    pending=[]
    for a,ns in missing.items():
        hashes={}
        for page in range(1,6):
            try:
                doc=h.request('https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api?module=account&action=txlist&address='+a+'&endblock='+str(n)+'&page='+str(page)+'&offset=100&sort=asc')
                rows=doc['result']
                hashes.update({int(x['nonce']):x['hash'] for x in rows if x['from'].lower()==a and int(x['nonce']) in ns})
                if len(rows)<100 or len(hashes)==len(ns):break
            except Exception:break
        print('gaps',a,len(ns),len(hashes),flush=True)
        rpc=RPC('eth',h)
        cache={}
        for nonce in sorted(ns):
            try:
                txid=hashes.get(nonce)
                if not txid:
                    lo,hi=0,n
                    while hi-lo>1:
                        j=(lo+hi)//2
                        if j not in cache:cache[j]=integer(rpc.call('eth_getTransactionCount',[a,hex(j)]))
                        if cache[j]>nonce:hi=j
                        else:lo=j
                    block=rpc.call('eth_getBlockByNumber',[hex(hi),True])
                    txid=next(t['hash'] for t in block['transactions'] if t['from'].lower()==a and integer(t['nonce'])==nonce)
                t,r=rpc.batch([('eth_getTransactionByHash',[txid]),('eth_getTransactionReceipt',[txid])])
                if t['hash']!=txid or t['from'].lower()!=a or integer(t['nonce'])!=nonce or r['transactionHash']!=txid or t['blockHash']!=r['blockHash'] or integer(t['blockNumber'])>n:raise RuntimeError('tx mismatch')
                ok=integer(r['status'])==1
                b=parse_bridge('eth',t,r,networks) if ok and t.get('to') else None
                found.append(dict(tx=txid,n=integer(t['blockNumber']),nonce=nonce,src=a,dst=t['to'],selector=t['input'][:10],ok=ok,bridge=b))
            except Exception as exc:pending.append([a,nonce,type(exc).__name__])
            save('gap-data',found)
            save('gap',dict(**stats(h),issues=pending,found=len(found)))
    print(load('gap'),flush=True)
if __name__=='__main__':main()
