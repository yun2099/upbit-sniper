"""Re-query indivisible token addresses, including small pairs omitted by batched pricing."""
from .transfers import *
def singles(refresh=False):
    h=HTTP()
    h.buckets.setdefault('api.dexscreener.com',Bucket(3.1))
    plan=read('plan')
    primary=set(plan['event']+plan['new'])
    cg=read('coingecko')['mapping']
    todo=[]
    for c in CHAINS:
        if not exists('dex-'+c):continue
        info=read('verified-'+c)
        meta=info['meta']
        dex=read('dex-'+c)
        cand=potential(c)
        coins=defaultdict(list)
        for a,t in cand:coins[t].append(a)
        for t,aa in coins.items():
            sym=meta[t]['asset']
            score=300*(sym in ('LOCUS','STC','APR'))+100*bool(set(aa)&primary)+60*(t in cg[c])+35*('price' in dex.get(t,{}))+10*(len(aa)<=3)
            todo.append((score,c,t))
    prior=single_cache()
    q=[]
    for score,c,t in sorted(todo,reverse=True):
        if t in prior[c] and not refresh:continue
        if refresh and t in prior[c] and 'price' not in prior[c][t] and score<35:continue
        q.append((c,t))
    print(kst(),'single DEX',len(q),flush=True)
    counts=Counter()
    try:
        with (OUT/'direct-dex.jsonl').open('a',buffering=1)as f:
            for i,(c,t) in enumerate(q):
                if (OUT/'pause-dex').exists():break
                try:
                    r=h.request('https://api.dexscreener.com/latest/dex/tokens/'+t)
                    pairs=r.get('pairs') or []
                    d=markets.dex(c,t,pairs,None,'1')
                    match=next((x for x in pairs if x.get('pairAddress')==d.get('pair') and x.get('chainId')==markets.DEX.get(c,c)),{})
                    quote=dict(ts=now(),symbol=markets.clean(match.get('baseToken',{}).get('symbol')),**{k:v for k,v in d.items() if k!='usd'})
                    print(pack([c,t,quote]),file=f)
                    counts['price' if d.get('price') else 'empty']+=1
                except Exception:
                    counts['errors']+=1
                    if h.cooldown.get('api.dexscreener.com',0)>time.monotonic():time.sleep(18)
                if i%200==0:print(kst(),i,counts,flush=True)
    finally:
        audit(h,'shared','quote-single')
        print(kst(),counts,flush=True)
def single_cache():
    single=defaultdict(dict)
    p=OUT/'direct-dex.jsonl'
    if p.exists():
        with p.open()as f:
            for ln in f:
                if not ln.endswith('\n'):continue
                c,t,v=json.loads(ln)
                single[c][t]=v
    return single
if __name__=='__main__':singles('--refresh'in sys.argv)
