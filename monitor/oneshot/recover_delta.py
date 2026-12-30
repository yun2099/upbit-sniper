"""Recover missed archival calls against watched net changes with an independent snapshot proof."""
from .delta import *
def recover(c,tag,keyed=None):
    h=HTTP()
    rpc=public(c,h)
    if c=='base':rpc.urls=list(EVM[c]['urls'])
    if c=='eth':rpc.urls=rpc.urls[1:]+rpc.urls[:1]
    if c=='arb':rpc.urls=list(EVM[c]['urls'])
    if c=='bsc':rpc.urls=EVM[c]['urls'][:1]+rpc.urls
    for u in rpc.urls:h.buckets.setdefault(u.split('/')[2],Bucket(1.15))
    rows=read('flow-'+tag+'-'+c)['logs']
    proof=read('evidence-'+c) if exists('evidence-'+c) else {}
    misses=defaultdict(list)
    net=Counter()
    def key(x):return x['tx']+'-'+str(x['idx'])
    for x in rows:
        n=x['n']
        if proof.get(key(x),{}).get('state') in (None,'unknown','missing'):misses[n].append(x)
        net[n,x['src'],x['token']]-=int(x['raw'])
        net[n,x['dst'],x['token']]+=int(x['raw'])
    issues=[]
    fixed=0
    try:
        for group in chunks(sorted(misses),18):
            meta=[]
            for n in group:
                ts=sorted({x['token']for x in misses[n]})
                pairs=sorted({(a,x['token'])for x in misses[n]for a in (x['src'],x['dst']) if a!=ZERO})
                meta.append((n,ts,pairs))
            batch=[('eth_call',[{'to':MC,'data':aggregate([(t,balance_data(a))for a,t in pairs]+([(t,'18160ddd')for t in ts]if b==n else []))},hex(b)]) for n,ts,pairs in meta for b in (n-1,n)]
            if keyed:
                vals=[keyed.call(c,m,p)[2] for m,p in batch]
            else:vals=list(getmany(rpc,batch,8,issues))
            for (n,ts,pairs),u,v in zip(meta,vals[::2],vals[1::2]):
                if not u or not v:continue
                try:
                    before=dict(zip(pairs,unpack(u,len(pairs))))
                    aft=unpack(v,len(pairs)+len(ts))
                    after=dict(zip(pairs,aft))
                    supply=dict(zip(ts,aft[len(pairs):]))
                except Exception:continue
                for x in misses[n]:
                    t=x['token']
                    aa=[a for a in (x['src'],x['dst'])if a!=ZERO]
                    if supply[t] is None or any(None in (before[a,t],after[a,t]) for a in aa):continue
                    if 0<int(x['raw'])<=supply[t] and all(valid_delta(before[a,t],after[a,t],supply[t],net[n,a,t])for a in aa) and any(net[n,a,t]for a in aa):
                        code='ok'
                    elif int(x['raw'])>supply[t] or all(before[a,t]==after[a,t]==0 for a in aa):code='invalid'
                    else:code='partial'
                    proof[key(x)]=dict(state=code,balances={a:list(map(str,(before[a,t],after[a,t],net[n,a,t])))for a in aa},supply=str(supply[t]),scope='관찰 주소 순변화')
                    fixed+=1
            save('evidence-'+c,proof)
            if not keyed and len(issues)>12:break
        print(c,'recovered',fixed,'total',Counter(x['state']for x in proof.values()),h.errors[:1],flush=True)
    finally:audit(h,c,'repair-'+tag)
if __name__=='__main__':
    tag=sys.argv[1]
    if sys.argv[2]=='archive':
        cli=Client()
        cli.rate=Bucket(7.0)
        with ThreadPoolExecutor(4) as pool:list(pool.map(lambda c:recover(c,tag,cli),sys.argv[3:] or CHAINS[:8]))
    else:
        with ThreadPoolExecutor(5) as pool:list(pool.map(lambda c:recover(c,tag),sys.argv[2:]))
