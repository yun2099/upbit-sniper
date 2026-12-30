from .enrich import *
from ..config import fmt
from .. import providers
def final_prices():
    conn=db.connect(initialize=False)
    m=feeds(conn,'final')
    if not m.ready or not m.rate:raise RuntimeError('missing reference')
    h=HTTP()
    h.buckets.setdefault('api.dexscreener.com',Bucket(2))
    prices={}
    shortlist=[]
    for c in ('eth','avax'):
        md=load('detail-'+c+'-meta')
        aa=db.wallets(conn,c)
        for a,t,v,old in load('extra-'+c+'-data'):
            if a not in aa or v in (None,'0') or v==old or t not in md or md[t]['exclude']:continue
            item=dict(**md[t],chain=c,dst=a,token=t,raw=v,block=load('targets')[c]['target'],snapshot=True,amount=NA)
            d=item['decimals']
            item['verified']=bool(d is not None and d<=77 and item['supply_raw'] and 0<int(v)<=int(item['supply_raw']))
            if d is not None and d<=77:item['amount']=units(v,d)
            if item['verified']:item['supply']=units(item['supply_raw'],d)
            shortlist.append(item)
    for c in CORE:
        contracts=sorted(set(x['token'] for x in shortlist if x['chain']==c))
        if not contracts:continue
        for i in range(0,len(contracts),16):
            part=contracts[i:i+16]
            for t in part:prices[t]=[]
            try:
                v=h.request('https://api.dexscreener.com/tokens/v1/'+markets.DEX[c]+'/'+','.join(part))
                if not isinstance(v,list):raise RuntimeError('dex shape')
                for p in v:
                    key=p['baseToken']['address'].lower()
                    if key in part and p['chainId']==markets.DEX[c]:prices[key].append(p)
            except Exception as exc:print(c,'dex',exc)
    positions=[]
    for c in ('eth','bsc','base'):
        for x in load('positions-'+c+'-data'):
            t=x['token']
            if t not in {z['token'] for z in positions}:
                try:prices[t]=h.request('https://api.dexscreener.com/latest/dex/tokens/'+t).get('pairs') or []
                except RuntimeError:prices[t]=[]
            positions.append(x)
    for x in shortlist+positions:
        c=x['chain'];t=x['token']
        for k in ['krw','usd','price','volume','liquidity','pair','dex_ts']:x.pop(k,None)
        if not x['verified']:continue
        x.update(markets.dex(c,t,prices[t],m.rate,x['amount']))
        m.check_identity(c,x)
        if x.get('identity_diff') or x.get('reason'):
            for k in ['price','usd','krw']:x.pop(k,None)
    save('market-hints',shortlist)
    save('market-data',positions)
    save('market-dex',prices)
    save('market',dict(**stats(h),rate=m.rate,tokens=len(prices),hints=len(shortlist)))
    print('hints',len(shortlist),Counter(v['asset'] for v in shortlist if v.get('krw') and Decimal(v['krw'])>1))
    print('prices',[(v['asset'],v.get('krw'))for v in positions if v.get('krw') and Decimal(v['krw'])>1])
if __name__=='__main__':final_prices()
