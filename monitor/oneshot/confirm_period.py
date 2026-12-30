"""Resolve late cutoff hashes, independent account indexes and final on-chain supply checks."""
from .period import *
from .alchemy_ledger import *
from ..verify import batch_balances
def solana(tag):
    capture.R=OUT
    complete.START=read('targets',BASE)['eth']['ts']-5
    save('targets',read('tips-'+tag))
    complete.sol()
    floor=read('tips-first')['solana']['start']
    rows=read('sol-full-data')
    save('sol-full-data',[r for r in rows if r['block']>=floor])
    d=read('sol-full')
    print('SOL',d['accounts'],d['signatures'],d['matched'],len(d['issues']),flush=True)
    with (OUT/'public-http.jsonl').open('a')as f:
        print(pack(dict(chain='solana',task='spl-'+tag,requests=d['requests'],failures=d['failures'],status=d.get('status',{}),err=d.get('errors',[]))),file=f)
def verify_end(tag):
    def one(c):
        h=HTTP()
        d=read('tips-'+tag)[c]
        try:
            if c in CORE:
                rpc=public(c,h)
                b=rpc.call('eth_getBlockByNumber',[hex(d['target']),False])
                head=integer(rpc.call('eth_blockNumber',[]))
                return dict(match=b['hash']==d['hash'],now=head,ts=now(),left=head-EVM[c]['confirm']-d['target'])
            head=other.height(c,h)
            return dict(now=head,ts=now(),left=head-d['target'])
        finally:audit(h,c,'hash-check-'+tag)
    with ThreadPoolExecutor(8)as p:
        result=dict(zip(C,p.map(one,C)))
    save('end-'+tag,result)
    print(tag,'hashes',sum(bool(x.get('match'))for x in result.values()),flush=True)
def reprice():
    h=HTTP()
    h.buckets.setdefault('api.dexscreener.com',Bucket(3.3))
    src=pick()
    prior=single_cache()
    for c in CHAINS:
        doc=read('dex-'+c)
        doc.update(prior[c])
        for t,x in doc.items():
            if x.get('price') and any(t==y for a,y in potential_cache[c]):src[c].add(('',t))
    with (OUT/'direct-dex.jsonl').open('a',buffering=1)as out:
        for c,ts in src.items():
            for t in sorted({t for a,t in ts}):
                try:
                    v=h.request('https://api.dexscreener.com/latest/dex/tokens/'+t)
                    pairs=v.get('pairs') or []
                    d=markets.dex(c,t,pairs,None,'1')
                    match=next((x for x in pairs if x.get('pairAddress')==d.get('pair') and x.get('chainId')==markets.DEX.get(c,c)),{})
                    quote=dict(ts=now(),symbol=markets.clean(match.get('baseToken',{}).get('symbol')),**{k:v for k,v in d.items() if k!='usd'})
                    print(pack([c,t,quote]),file=out)
                except Exception:pass
    audit(h,'shared','repricing')
    print('reprice',h.requests,h.failures,flush=True)
def fresh(c,tag):
    h=HTTP()
    rpc=public(c,h)
    if c=='base':rpc.urls=list(EVM[c]['urls'])
    for url in rpc.urls:h.buckets.setdefault(url.split('/')[2],Bucket(1.6))
    doc=read('verified-'+c)
    raw=positions[c]
    check_pairs={k for k,b in raw.items()if int(b or 0)>0}
    if c in CORE:
        for tx in read('flow-'+tag+'-'+c)['logs']:
            for w in (tx['src'],tx['dst']):
                if (w,tx['token'])in raw:check_pairs.add((w,tx['token']))
    pairs=sorted(check_pairs)
    vals={(a,t):[z,n]for a,t,z,n in doc['values']}
    bugs=[]
    try:
        n=read('tips-'+tag)[c]['target'] if c in CORE else integer(rpc.call('eth_blockNumber',[]))-EVM[c]['confirm']
        total=0
        for part in batches(c,pairs,rpc,n,False,bugs):
            for k,v in part.items():
                if v is not None:
                    vals[k]=[v,n]
                    total+=1
        high={t for a,t in focus_pairs.get(c,())}
        high.update(t for a,t in pairs if t not in doc['meta'])
        for part in batches(c,sorted(high),rpc,n,True,bugs):
            for t,v in part.items():
                if v['supply_raw']and v['decimals']!=None:
                    for k in ('asset','name'):v[k]=markets.clean(v[k])
                    doc['meta'][t]=dict(v,block=n)
        doc.update(values=[[a,t,v,b]for (a,t),(v,b) in vals.items()],block=n,asof=now(),rechecked=total)
        save('verified-'+c,doc)
        print(c,'fixed',n,total,len(pairs),'issues',len(bugs),flush=True)
    finally:audit(h,c,'close-balances-'+tag)
if __name__=='__main__':
    op=sys.argv[1]
    tag=sys.argv[2]
    if op=='sol':solana(tag)
    if op=='end':verify_end(tag)
    if op=='close':
        positions=inventory()
        focus_pairs=pick()
        potential_cache={c:potential(c) for c in CHAINS}
        with ThreadPoolExecutor(9)as pool:
            jobs=[pool.submit(fresh,c,tag)for c in CHAINS]
            jobs.extend([pool.submit(reprice),pool.submit(verify_end,tag)])
            for task in jobs:task.result()
        feeds('final')
