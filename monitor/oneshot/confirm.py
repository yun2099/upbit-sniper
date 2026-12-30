"""Final checks of exact contracts, inconclusive transfers, and refund controls."""
from .enrich import *
from ..config import EVM_ADDR
from ..verify import balance_data
from decimal import Decimal
def transfer(c,rpc,token,n,txid,only=None):
    r=rpc.call('eth_getTransactionReceipt',[txid])
    if r['transactionHash']!=txid or integer(r['status'])!=1 or n!=integer(r['blockNumber']):raise RuntimeError('incomplete receipt')
    logset=rpc.call('eth_getLogs',[dict(address=token,topics=[TRANSFER],fromBlock=hex(n),toBlock=hex(n))])
    rows,net=parse_logs(logset)
    out=[]
    for e in rows:
        if e['tx']!=txid or (only and only not in [e['src'],e['dst']]):continue
        e.update(block=n)
        prove(rpc,e,n,net)
        out.append(e)
    return out
def lista():
    h=HTTP()
    c='bsc'
    rpc=RPC(c,h)
    rpc.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io','https://bsc-rpc.publicnode.com']
    final=load('targets')[c]['target']
    m=markets.Markets(db.connect(initialize=False))
    out=[]
    cache={}
    for ev in parse(load('bsc-final-data'))[1].values():
        t=ev['token']
        if not t.startswith(('0xfceb','0x277add','0x3aee','0xd451','0x48ed')):continue
        item=ev.copy()
        try:
            if t not in cache:
                cache[t]=h.request('https://api.dexscreener.com/latest/dex/tokens/'+t)
            rec=transfer(c,rpc,t,ev['n'],ev['tx'],ev['dst'])
            if not rec:raise RuntimeError('no log')
            item.update(next(r for r in rec if r['idx']==ev['idx']))
            if item.get('verified'):
                if not m.exclude(c,t,item['asset'],item['name']):
                    item.update(markets.dex(c,t,cache[t].get('pairs') or [],m.rate,item['amount']))
                item['alpha']='등록' if (c,t) in m.alpha else '미등록'
            for a in (ev['src'],ev['dst']):
                after=uint(rpc.call('eth_call',[dict(to=t,data='0x'+balance_data(a)),hex(final)]))
                item.setdefault('current',{})[a]=str(after) if after is not None else NA
        except Exception as e:item.update(error=str(e)[:200])
        out.append(item)
        save('exact-bsc-data',out)
        save('exact-bsc',stats(h))
        print(item.get('asset'),item.get('amount'),item.get('verified'),item.get('error'),flush=True)
    save('exact-bsc-dex',cache)
def stc():
    h=HTTP()
    rpc=RPC('eth',h)
    rows=list(csv.DictReader((PARENT/'reports/multihop_transfer_paths.csv').open(encoding='utf-8-sig')))
    seen={r['tx'] for r in load('historic-proof-data')}
    out=[]
    for x in rows:
        if x['자산']!='STC' or x['거래 해시'] in seen:continue
        seen.add(x['거래 해시'])
        try:
            for item in transfer('eth',rpc,x['컨트랙트'],int(x['블록']),x['거래 해시'],x['수신자']):
                item.update(ts=int(datetime.strptime(x['시각 KST'],'%Y-%m-%d %H:%M:%S').replace(tzinfo=KST).timestamp()))
                out.append(item)
        except Exception as e:print('stc',str(e)[:100],flush=True)
    save('exact-eth-data',out)
    save('exact-eth',stats(h))
def holdings():
    conn=db.connect(initialize=False)
    h=HTTP()
    m=markets.Markets(conn)
    out=[]
    prices={}
    for c in ('eth','avax'):
        d=load('extra-'+c+'-data')
        meta=load('detail-'+c+'-meta')
        focus=set(db.wallets(conn,c))
        rpc=RPC(c,h)
        n=load('targets')[c]['target']
        potential=[(a,t,v) for a,t,v,old in d if a in focus and v not in ('0',None) and (not old or v!=old) and t in meta and not meta[t]['exclude']]
        print(c,'positive candidates',len(potential),len(set(t for a,t,v in potential)),flush=True)
        for a,t,v in potential:
            item=dict(chain=c,src='',dst=a,raw=v,token=t,amount=NA,asset=NA,name=NA,snapshot=True,block=n)
            try:
                prove(rpc,item,n)
                if t not in prices:prices[t]=h.request('https://api.dexscreener.com/latest/dex/tokens/'+t)
                if item.get('verified'):
                    item.update(markets.dex(c,t,prices[t].get('pairs') or [],m.rate,item['amount']))
                    m.check_identity(c,item)
            except Exception as e:item.update(error=str(e)[:130])
            out.append(item)
            save('hints-data',out)
            save('hints',stats(h))
    save('hints-dex',prices)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as p:
        fs=[p.submit(f)for f in (lista,stc,holdings)]
        for f in fs:f.result()
