from .proofs import *
from .matrix import scan
from .graph import *
from .enrich import token_meta
from ..bridges import parse_bridge
from ..config import EVM_ADDR
def fill_matrix():
    conn=db.connect(initialize=False)
    feeds(conn,'mid')
    conn.close()
    with ThreadPoolExecutor(7) as p:list(p.map(scan,CORE))
    for c in ('eth','base','bsc'):
        contract_check(c,tag='positions')

def old_tx():
    h=HTTP()
    rpc=RPC('eth',h)
    n=load('targets')['eth']['target']
    conn=db.connect(initialize=False)
    m=markets.Markets(conn)
    aa=sorted(set(load('relay-eth-addresses'))|set(load('graph-eth-data')['watch']))
    pr=profile(rpc,aa,n)
    targets=[a for a,(nonce,code) in pr.items() if not code and 0<nonce<=50]
    known={}
    partial=[]
    actual={}
    for a in targets:
        f=PARENT/'data/routes/txlist'/(a+'.json')
        rows=json.loads(f.read_text()) if f.exists() else []
        old={int(v['nonce']):v['hash'] for v in rows if v['from'].lower()==a and int(v['blockNumber'])<=n}
        old.update({v['nonce']:v['hash'] for z in load('recent-eth-data') for v in z.get('transactions',[]) if v['from']==a})
        if len(old)<pr[a][0]:
            try:
                x=h.request('https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api?module=account&action=txlist&address='+a+'&endblock='+str(n)+'&page=1&offset=100&sort=desc')
                if not isinstance(x['result'],list):raise ValueError('no list')
                old.update({int(v['nonce']):v['hash'] for v in x['result'] if v['from'].lower()==a and int(v['blockNumber'])<=n})
            except Exception as e:partial.append([a,str(e)])
        known[a]=old
    keys=sorted({x for k in known.values() for x in k.values()})
    print('history nonces',len(aa),len(targets),len(keys),flush=True)
    errors=[]
    results=[]
    bridges=[]
    for j in range(0,len(keys),8):
        part=keys[j:j+8]
        try:
            docs=rpc.batch([(f,[tx]) for tx in part for f in ('eth_getTransactionByHash','eth_getTransactionReceipt')])
            for txid,t,r in zip(part,docs[::2],docs[1::2]):
                a=t['from'].lower()
                if t['hash']!=txid or r['transactionHash']!=txid or t['blockHash']!=r['blockHash'] or integer(t['blockNumber'])>n:raise RuntimeError('tx mismatch')
                if known[a].get(integer(t['nonce']))!=txid:raise RuntimeError('nonce mismatch')
                ok=integer(r['status'])==1
                b=parse_bridge('eth',t,r,set(m.networks)) if ok and t.get('to') else None
                results.append(dict(tx=txid,n=integer(t['blockNumber']),nonce=integer(t['nonce']),src=a,dst=t['to'],selector=t['input'][:10],ok=ok,bridge=b))
                if b:bridges.append([txid,b])
        except Exception as e:errors.append([j,str(e)])
        save('nonce-eth-data',dict(profiles=pr,targets=targets,known=known,verified=results,bridges=bridges))
        save('nonce-eth',dict(**stats(h),gaps=partial,issues=errors,targets=len(targets),txs=len(keys),verified=len(results),bridges=len(bridges)))
    print('nonce',load('nonce-eth'),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(2) as p:
        jobs=[p.submit(f) for f in (fill_matrix,old_tx)]
        for f in jobs:f.result()
