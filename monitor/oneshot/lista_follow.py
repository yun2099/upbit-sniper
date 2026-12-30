"""Keep the common cutoff immutable while checking a late BSC position independently."""
from .alchemy_ledger import *
from .transfers import history
from .alchemy import Client
def inspect(tag):
    c='bsc'
    t='0xfceb31a79f71ac9cbdcf853519c1b12d379edc46'
    a='0x41fbba5cb38d22b2d80606406944cedd7c97f6f9'
    observed=next(z for z in read('flow-'+tag+'-bsc')['logs']if z['token']==t and z['dst']==a)
    s=observed['src']
    old=read('targets',BASE)[c]['target']
    h=HTTP()
    rpc=public(c,h)
    end=read('tips-'+tag)[c]['target']
    client=Client()
    client.rate=Bucket(2.5)
    def method(m,p):
        st,err,v=client.call(c,m,p)
        if err!='ok':raise RuntimeError('unavailable')
        return v
    def balance(w,n):
        v=uint(method('eth_call',[{'to':t,'data':'0x'+balance_data(w)},hex(n)]))
        if v is None:raise ValueError()
        return str(v)
    try:
        n=integer(rpc.call('eth_blockNumber',[]))-EVM[c]['confirm']
        block=rpc.call('eth_getBlockByNumber',[hex(n),False])
        out=dict(c=c,a=a,t=t,s=s,n=n,ts=integer(block['timestamp']),blockhash=block['hash'],observed=observed,
                 nonce=integer(rpc.call('eth_getTransactionCount',[a,hex(n)])),kind=label(rpc,s,observed['n']),owner=label(rpc,a,n),
                 start=old,end=end,asof=now())
        out['positions']={str(b):balance(a,b) for b in (old,end,n)}
        d=history(client,c,a,{t},n)
        if t in d['values']:
            with (OUT/'first-in.jsonl').open('a')as f:print(pack(d),file=f)
            out['first']=d['values'][t]
            out['first_sender']=label(rpc,out['first'][3],out['first'][0])
        out['meta']=token_meta(rpc,[t],n)[t]
        vals=method('alchemy_getTokenBalances',[a,[t]])
        out['index']=str(integer(vals['tokenBalances'][0]['tokenBalance']))
        cols=[]
        for by in ('fromAddress','toAddress'):
            q=dict(fromBlock=hex(old+1),toBlock=hex(n),category=['erc20'],contractAddresses=[t],withMetadata=True,excludeZeroValue=True,order='asc',maxCount='0x3e8')
            q[by]=a
            v=method('alchemy_getAssetTransfers',[q])
            assert 'pageKey' not in v
            cols.extend(v['transfers'])
        rows=[]
        for event in sorted(cols,key=lambda x:integer(x['blockNum'])):
            b=integer(event['blockNum']);tx=event['hash']
            r,header=rpc.batch([('eth_getTransactionReceipt',[tx]),('eth_getBlockByNumber',[hex(b),False])])
            assert integer(r['status'])==1 and r['blockHash']==header['hash'] and r['transactionHash']==tx
            src,dst=event['from'].lower(),event['to'].lower()
            row=next(l for l in parse_logs(r['logs'])[0]if l['token']==t and l['src']==src and l['dst']==dst)
            v=int(row['raw'])
            rest={w:[balance(w,j) for j in (b-1,b)]for w in (src,dst)}
            ok=int(rest[src][0])-int(rest[src][1])==int(rest[dst][1])-int(rest[dst][0])==v
            rows.append(dict(src=src,dst=dst,raw=str(v),tx=tx,n=b,ts=integer(header['timestamp']),ok=ok,balances=rest,initiator=r['from']))
        out['rows']=rows
        prices=h.request('https://api.dexscreener.com/latest/dex/tokens/'+t)
        pairs=prices.get('pairs')or[]
        d=markets.dex(c,t,pairs,None,'1')
        sym=next((x['baseToken']['symbol']for x in pairs if x.get('chainId')=='bsc' and x.get('pairAddress')==d.get('pair')),NA)
        out['price']=dict(ts=now(),symbol=markets.clean(sym),**{k:v for k,v in d.items()if k!='usd'})
        with (OUT/'direct-dex.jsonl').open('a')as f:print(pack([c,t,out['price']]),file=f)
        save('lista-follow',out)
        print('BSC follow',n,out['nonce'],out['positions'],len(rows),sum(r['ok']for r in rows),flush=True)
    finally:client.f.close();audit(h,'bsc','lista-follow')
if __name__=='__main__':inspect(sys.argv[1])
