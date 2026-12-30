"""Independent inventory proofs, contract-indexed market comparison, and coverage ledger."""
from .topup import *
from .alchemy import inventories
from ..verify import batch_balances, balance_data, uint
from ..config import fmt
from decimal import Decimal
from .graph import parse
from concurrent.futures import as_completed

def chunks(items,n):
    for j in range(0,len(items),n):yield items[j:j+n]
def coingecko():
    h=HTTP()
    try:
        rows=h.request('https://api.coingecko.com/api/v3/coins/list?include_platform=true',timeout=30)
        if not isinstance(rows,list) or len(rows)<500:raise ValueError()
        networks=dict(eth='ethereum',arb='arbitrum-one',op='optimistic-ethereum',base='base',bsc='binance-smart-chain',pol='polygon-pos',avax='avalanche',world='world-chain',linea='linea',zksync='zksync',kaia='kaia')
        out={c:{a.lower():[x['id'],x['symbol']] for x in rows if (a:=x.get('platforms',{}).get(k)) and EVM_ADDR.fullmatch(a)}for c,k in networks.items()}
        print('coin list',len(rows),{c:len(v)for c,v in out.items()},flush=True)
        save('coingecko',dict(ts=now(),count=len(rows),mapping=out))
    except Exception as e:print('coin list',type(e).__name__,h.errors[:1],flush=True)
    finally:audit(h,'shared','coingecko')
def batches(c,items,rpc,n,meta,problems):
    def get(part):
        try:
            if meta:
                x=token_meta(rpc,part,n)
                return x
            vals=batch_balances(rpc,part,n)
            return dict(zip(part,[str(y) if y!=None else None for y in vals]))
        except Exception as e:
            if len(part)>1 and len(problems)<7:
                j=len(part)//2
                return {**get(part[:j]),**get(part[j:])}
            problems.append([len(part),type(e).__name__])
            return {}
    items=list(items)
    for chunk in chunks(items,32 if meta else 240):
        if len(problems)>=7:break
        yield get(chunk)
def balances(c,inv,tag,transfers=(),recheck=False):
    h=HTTP()
    issues=[]
    key='verified-'+c
    meta={}
    data={}
    try:
        rpc=public(c,h)
        if exists(key) and not recheck:
            old=read(key)
            meta=old['meta']
            data={(a,t):[raw,b]for a,t,raw,b in old['values']}
        if c in ('world','kaia'):h.buckets.setdefault(rpc.urls[0].split('/')[2],Bucket(1.2))
        for u in rpc.urls:h.buckets.setdefault(u.split('/')[2],Bucket(2.2))
        n=integer(rpc.call('eth_blockNumber',[]))-EVM[c]['confirm'] if not exists('tips-'+tag) or c=='zksync' else read('tips-'+tag)[c]['target']
        valid=set(t for a,t in inv)|set(transfers)
        todo=sorted(t for t in valid if t not in meta or None in (meta[t]['supply_raw'],meta[t]['decimals']))
        pairs=sorted(k for k,v in inv.items() if k not in data or data[k][0] is None or (v and v!='0' and data[k][0]!=v))
        def store():
            save(key,dict(block=n,ts=now(),meta=meta,values=[[a,t,*v] for (a,t),v in data.items()],issues=issues))
        print('start',c,n,'tokens',len(todo),'pairs',len(pairs),flush=True)
        for i,r in enumerate(batches(c,todo,rpc,n,True,issues)):
            for t,d in r.items():
                d['block']=n
                for k in ('name','asset'):d[k]=markets.clean(d[k])
            meta.update(r)
            if i%20==0:store()
        store()
        for i,r in enumerate(batches(c,pairs,rpc,n,False,issues)):
            data.update({k:[v,n]for k,v in r.items()})
            if i%30==0:store()
        store()
        print('verified',c,len(meta),len(data),len(issues),sum(v[0] is None for v in data.values()),flush=True)
    except Exception as e:print('verification issue',c,type(e).__name__,h.errors[:2],flush=True)
    finally:audit(h,c,'balance-'+tag)
def prices(c,contracts,tag,refetch=False):
    h=HTTP()
    h.buckets.setdefault('api.dexscreener.com',Bucket(3.35))
    name='dex-'+c
    out=read(name) if exists(name) else {}
    todo=sorted(t for t in set(contracts) if refetch or t not in out or out[t].get('error'))
    def query(part):
        try:
            if len(part)==1:
                v=h.request('https://api.dexscreener.com/latest/dex/tokens/'+part[0])
                pairs=v.get('pairs') or []
            else:
                pairs=h.request('https://api.dexscreener.com/tokens/v1/'+markets.DEX.get(c,c)+'/'+','.join(part))
            if not isinstance(pairs,list):raise ValueError()
            if len(pairs)>=30 and len(part)>1:
                j=len(part)//2
                query(part[:j]);query(part[j:])
                return
            for t in part:
                d=markets.dex(c,t,pairs,None,'1')
                match=next((x for x in pairs if x.get('pairAddress')==d.get('pair') and x.get('chainId')==markets.DEX.get(c,c)),{})
                out[t]=dict(ts=now(),symbol=markets.clean(match.get('baseToken',{}).get('symbol')),**{k:v for k,v in d.items() if k!='usd'})
        except Exception as e:
            for t in part:out[t]=dict(ts=now(),error=type(e).__name__)
    try:
        for i,part in enumerate(chunks(todo,25)):
            query(part)
            if i%20==0:save(name,out)
        print('DEX',c,len(todo),'price',sum('price' in x for x in out.values()),'errors',sum('error' in x for x in out.values()),flush=True)
        save(name,out)
    finally:audit(h,c,'dex-'+tag)
def inventory():
    raw={c:{} for c in CHAINS+('kaia',)}
    for r in inventories():
        for t,b in r['rows']:
            raw[r['c']][r['a'],t]=b
    return raw
def check(tag,recheck=False):
    raw=inventory()
    extra={}
    for c in raw:
        extra[c]=set()
        for part in ('first','second','last','tail'):
            k=part+'-rows-'+c
            if exists(k):extra[c].update(l['token']for l in parse(read(k),0)[1].values())
    with ThreadPoolExecutor(10) as pool:
        jobs=[]
        if not exists('coingecko'):jobs.append(pool.submit(coingecko))
        for c in raw:
            if not raw[c] and not extra[c]:continue
            jobs.append(pool.submit(balances,c,raw[c],tag,extra[c],recheck))
            jobs.append(pool.submit(prices,c,sorted({t for a,t in raw[c]}|extra[c]),tag,recheck))
        for j in as_completed(jobs):j.result()
if __name__=='__main__':check(sys.argv[1],'--all' in sys.argv)
