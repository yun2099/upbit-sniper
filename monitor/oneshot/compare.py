from .quotes import *
def rank():
    cache=single_cache()
    cg=read('coingecko')['mapping']
    p=read('plan')
    total=[]
    for c in CHAINS:
        v=read('verified-'+c)
        meta=v['meta']
        dex=read('dex-'+c)
        dex.update(cache[c])
        cand=set(potential(c))
        arr=[]
        for a,t,b,n in v['values']:
            if (a,t) not in cand or not dex.get(t,{}).get('price') or meta[t]['decimals'] is None:continue
            x=dex[t]
            value=Decimal(units(b,meta[t]['decimals']))*Decimal(x['price'])
            if value>10:
                arr.append((int(value),meta[t]['asset'][:12],a[:10],t[:10],int(Decimal(x['liquidity'])),t in cg[c],a in p['relay']))
                total.append([c,a,t,b,n,str(value),meta[t]['asset']])
        if arr:print(c,len(arr),sorted(arr,reverse=True)[:12])
    save('ranking-review',total)
if __name__=='__main__':rank()
