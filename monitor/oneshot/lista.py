from .enrich import *
from ..providers import Bucket
from ..verify import balance_data
def main():
    h=HTTP()
    c='bsc'
    n=load('targets')[c]['target']
    tx,logs=parse(load('bsc-final-data'))
    m=markets.Markets(db.connect(initialize=False))
    rpc=RPC(c,h)
    rpc.urls=['https://bsc-dataseed.binance.org','https://bsc-dataseed1.defibit.io','https://bsc-dataseed1.ninicoin.io','https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io']
    for u in rpc.urls:h.buckets.setdefault(u.split('/')[2],Bucket(.75))
    rows=[]
    tok='0xfceb31a79f71ac9cbdcf853519c1b12d379edc46'
    addr='0x41fbba5cb38d22b2d80606406944cedd7c97f6f9'
    meta=load('check-bsc-meta')[tok]
    prices=h.request('https://api.dexscreener.com/latest/dex/tokens/'+tok)
    save('lista-dex',prices)
    state={'n':n}
    def read(a,height):
        data=rpc.call('eth_call',[dict(to=tok,data='0x'+balance_data(a)),hex(height)])
        raw=uint(data)
        if raw is None:raise ValueError('non-standard')
        return str(raw)
    try:
        state['balance']=read(addr,n)
    except Exception:
        try:
            state['n']=int(rpc.call('eth_blockNumber',[]),16)-8
            state['balance']=read(addr,state['n'])
        except Exception as e:state['error']=str(e)[:160]
    hist=RPC(c,h)
    hist.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io','https://bsc-dataseed.binance.org']
    for e in sorted(logs.values(),key=lambda e:e['ts']):
        if e['token']!=tok:continue
        e.update(**meta,amount=units(e['raw'],meta['decimals']),supply=units(meta['supply_raw'],meta['decimals']))
        e.update(markets.dex(c,tok,prices.get('pairs') or [],m.rate,e['amount']))
        e['verified']=False
        try:
            bs=[]
            for a in [e['src'],e['dst']]:
                before=read(a,e['n']-1)
                after=read(a,e['n'])
                bs.append((before,after))
            e['balances']=bs
            e['verified']=int(bs[0][0])-int(bs[0][1])==int(e['raw'])==int(bs[1][1])-int(bs[1][0])
        except Exception as exc:e['error']=str(exc)[:160]
        rows.append(e)
        save('lista-data',rows)
        save('lista',dict(**stats(h),**state))
        print(e['amount'],e['verified'],e.get('price'),state,flush=True)
if __name__=='__main__':main()
