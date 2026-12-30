"""Resume historical transaction verification in small RPC batches."""
from .fill import *
from threading import Lock
def resume():
    key='nonce-eth'
    info=load(key)
    doc=load(key+'-data')
    known=doc['known']
    results=doc['verified']
    bridges=doc['bridges']
    keys=sorted({x for k in known.values() for x in k.values()}-{v['tx'] for v in results})
    m=markets.Markets(db.connect(initialize=False))
    h=HTTP()
    lock=Lock()
    errs=[]
    n=load('targets')['eth']['target']
    def worker(j):
        rpc=RPC('eth',h)
        if j:rpc.urls=rpc.urls[1:]+rpc.urls[:1]
        for i in range(4*j,len(keys),8):
            part=keys[i:i+4]
            rows=[]
            try:
                docs=rpc.batch([(f,[tx]) for tx in part for f in ('eth_getTransactionByHash','eth_getTransactionReceipt')])
                for txid,t,r in zip(part,docs[::2],docs[1::2]):
                    a=t['from'].lower()
                    if t['hash']!=txid or r['transactionHash']!=txid or t['blockHash']!=r['blockHash'] or integer(t['blockNumber'])>n:raise RuntimeError('tx mismatch')
                    if known[a].get(str(integer(t['nonce'])))!=txid:raise RuntimeError('nonce mismatch')
                    ok=integer(r['status'])==1
                    b=parse_bridge('eth',t,r,set(m.networks)) if ok and t.get('to') else None
                    rows.append(dict(tx=txid,n=integer(t['blockNumber']),nonce=integer(t['nonce']),src=a,dst=t['to'],selector=t['input'][:10],ok=ok,bridge=b))
            except Exception as e:
                errs.append([i,str(e)[:120]])
                print(i,errs[-1],flush=True)
                time.sleep(8)
            with lock:
                for row in rows:
                    results.append(row)
                    if row['bridge']:bridges.append([row['tx'],row['bridge']])
                stats1=stats(h)
                for field in ('requests','failures'):stats1[field]+=info[field]
                save(key+'-data',doc)
                save(key,dict(**stats1,gaps=info['gaps'],issues=errs,targets=len(doc['targets']),txs=info['txs'],verified=len(results),bridges=len(bridges)))
                if len(results)%40==0:print(len(results),len(bridges),flush=True)
    with ThreadPoolExecutor(2) as p:list(p.map(worker,range(2)))
    print(load(key),flush=True)
if __name__=='__main__':resume()
