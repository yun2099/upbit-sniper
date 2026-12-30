from .tails import *
from ..providers import Bucket
def run():
    h=HTTP()
    rpc=RPC('bsc',h)
    rpc.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io']
    for u in rpc.urls:h.buckets.setdefault(u.split('/')[2],Bucket(.5))
    k='finalbsc-bsc'
    f=R/'matrix-bsc.jsonl'
    line=next(iter(map(json.loads,f.open())))
    aa=sorted({a for row in map(json.loads,(R/'matrix-eth.jsonl').open())for a in row['wallets']}-{a for row in map(json.loads,f.open()) for a in row['wallets']})
    if aa:
        try:
            v=query(rpc,aa,line['tokens'],line['block'])
            with f.open('a') as w:print(pack(dict(block=line['block'],kst=kst(),host=rpc.urls[0].split('/')[2].split('@')[-1],wallets=aa,tokens=line['tokens'],hits=v)),file=w)
            print('BSC added',len(aa),v)
        except Exception as e:print(e)
    save(k,stats(h))
    a='0x7ecad83c191d09ee764cc6d7e1580a102445f6d0'
    n=142330013
    try:
        r=slice_history('bsc',[a],n,n+680,'single-bsc',h)
        tx,logs=parse(r)
        print('SQD',len(tx),len(logs))
        data=[x for x in logs.values() if x['src']==a]
    except Exception as exc:
        print('SQD',exc)
        data=[]
    if not data:
        try:
            for j in range(n,n+200,45):
                v=rpc.call('eth_getLogs',[dict(fromBlock=hex(j),toBlock=hex(j+44),topics=[TRANSFER,'0x'+a[2:].zfill(64)])])
                if not v:continue
                for x in v:
                    e=parse_logs([x])[0][0]
                    height=integer(x['blockNumber'])
                    block=rpc.call('eth_getBlockByNumber',[hex(height),False])
                    data.append(dict(e,n=height,ts=integer(block['timestamp']),bh=block['hash']))
                break
        except Exception as e:print('logs',e)
    if data:
        meta=load('check-bsc-meta')
        fresh={v['token'] for v in data}-set(meta)
        if fresh:
            try:meta.update(token_meta(rpc,sorted(fresh),line['block']))
            except Exception:pass
        print(data,flush=True)
        save('tail-bsc-data',dict(events=data,meta=meta))
    save(k,stats(h))
if __name__=='__main__':run()
