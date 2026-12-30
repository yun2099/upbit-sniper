from .repair import *
from .enrich import analyze
from .. import markets
from ..verify import prove,batch_balances
from ..scanner import parse_logs
def bsc_extra():
    h=HTTP()
    lo,hi=load('recent-bsc')['lo'],load('recent-bsc')['hi']
    aa=load('recent-bsc-addresses')
    seen=[]
    remaining=[]
    for i in (1300,1950,3250):
        try:
            docs=slice_history('bsc',aa[i:i+650],lo,hi-4401,'missing-'+str(i),h)
            seen.extend(docs)
        except Exception as e:remaining.append([i,str(e)])
    save('recovered-bsc',dict(**stats(h),remaining=remaining))
    allrows=load('recent-bsc-data')+seen
    save('bsc-final-data',allrows)
    x,l=parse(allrows)
    print('historical',len(x),len(l),remaining,flush=True)
def direct_bsc():
    c='bsc'
    n=load('targets')[c]['target']
    h=HTTP()
    rpc=RPC(c,h)
    rpc.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io','https://bsc-rpc.publicnode.com']
    tx,logs=parse(load('recent-bsc-data'))
    seq=[]
    tkns=sorted({v['token'] for v in logs.values()})
    try:
        for t in tkns:
            seq.append((t,token_meta(rpc,[t],n)[t]))
        print('metadata',[(t,v['asset']) for t,v in seq],flush=True)
    except Exception as e:print('meta error',e,flush=True)
    save('check-bsc-meta',dict(seq))
    rpc.urls+=EVM['bsc']['urls'][1:]
    doc=[]
    for k in sorted(set(tx)|{l['tx'] for l in logs.values()}):
        try:
            t=rpc.call('eth_getTransactionByHash',[k])
            r=rpc.call('eth_getTransactionReceipt',[k])
            if t['hash']!=k or t['blockHash']!=r['blockHash'] or integer(r['status'])!=1:raise RuntimeError('invalid receipt')
            doc.append([t['hash'],t['from'],t.get('to'),t['nonce'],t['value'],integer(t['blockNumber']),parse_logs(r['logs'])[0]])
        except Exception as e:print('tx error',e,flush=True)
    save('check-bsc-data',doc)
    save('check-bsc',dict(**stats(h),verified=len(doc)))
def proof_known():
    h=HTTP()
    n=load('targets')['eth']['target']
    rpc=RPC('eth',h)
    data=[]
    rows=list(csv.DictReader((PARENT/'reports/unlisted_token_candidates.csv').open(encoding='utf-8-sig')))
    for x in rows:
        for k in ['핵심 Tx','선행 입금 Tx','후속 이동 Tx','추가 지급 Tx']:
            import re
            for txid in re.findall('0x[a-fA-F0-9]{64}',x[k]):
                try:
                    r=rpc.call('eth_getTransactionReceipt',[txid])
                    b=integer(r['blockNumber'])
                    t=x['컨트랙트']
                    d=rpc.call('eth_getLogs',[dict(address=t,fromBlock=hex(b),toBlock=hex(b),topics=[TRANSFER])])
                    ev,net=parse_logs(d)
                    for e in ev:
                        if e['tx']!=txid or integer(r['status'])!=1:continue
                        e.update(block=b,ts=integer(rpc.call('eth_getBlockByNumber',[hex(b),False])['timestamp']))
                        try:prove(rpc,e,b,net)
                        except Exception as exc:e.update(error=str(exc))
                        data.append(e)
                except Exception as exc:print(k,str(exc)[:120],flush=True)
    save('historic-proof-data',data)
    save('historic-proof',stats(h))

def refresh_eth():
    c='eth'
    n=load('targets')[c]['target']
    old={(a,t) for a,t,v,o in load('extra-eth-data')}
    pairs=sorted({(r['address'],t.lower())for r in map(json.loads,(R/'index-eth.jsonl').open()) for t in r['items'] if t and EVM_ADDR.fullmatch(t)}-old)
    h=HTTP()
    rpc=RPC(c,h)
    vals=[]
    for j in range(0,len(pairs),100):
        part=pairs[j:j+100]
        vs=batch_balances(rpc,part,n)
        vals.extend((a,t,str(v) if v is not None else None,None)for (a,t),v in zip(part,vs))
    md=token_meta(rpc,sorted(set(t for a,t in pairs)),n)
    save('additional-eth-data',vals)
    save('additional-eth-meta',md)
    save('additional-eth',dict(**stats(h),pairs=len(pairs)))
if __name__=='__main__':
    with ThreadPoolExecutor(4) as p:
        jobs=[p.submit(f) for f in (bsc_extra,direct_bsc,proof_known,refresh_eth)]
        for f in jobs:f.result()
