"""Optional read-only check of the four historical inbound transfers in the supplied CSV."""
import csv
from . import db, markets, providers
from .verify import TRANSFER, batch_balances, uint
from .config import units, PARENT


def main():
    h=providers.HTTP()
    con=db.connect(':memory:')
    db.bootstrap(con)
    m,errors=markets.refresh(con,h,True)
    print('references',m.ready,len(m.networks),len(m.markets),len(m.alpha),m.rate,errors)
    with (PARENT/'Upbit-Event-Wallets-20261230.csv').open(encoding='utf-8-sig') as f:
        entries=[r for r in csv.DictReader(f) if r['대상'] in ('LIT','OPG')]
    for r in entries:
        c='eth' if r['대상']=='LIT' else 'base'
        rpc=providers.RPC(c,h)
        docs=rpc.batch([('eth_getTransactionReceipt',[r['근거 거래 '+str(i)].split('/')[-1]]) for i in (1,2)])
        logs=[l for doc in docs for l in doc['logs'] if len(l['topics'])==3 and
              l['topics'][0]==TRANSFER and l['topics'][2].endswith(r['지갑 주소'].lower()[2:])]
        assert len(logs)==2 and all(doc['status']=='0x1' for doc in docs)
        assert len({(l['address'],l['topics'][1]) for l in logs})==1
        token=logs[0]['address']
        dec=uint(rpc.call('eth_call',[{'to':token,'data':'0x313ce567'},'latest']))
        values=[units(int(l['data'],16),dec) for l in logs]
        print(c,r['대상'],token,values,[(int(l['blockNumber'],16),int(l['logIndex'],16)) for l in logs])
        assert values=={'LIT':['10','79990'],'OPG':['100','1199900']}[r['대상']]
    rpc=providers.RPC('bsc',h)
    block=int(rpc.call('eth_blockNumber',[]),16)-8
    tokens=[t for (c,t),x in m.alpha.items() if c=='bsc' and not m.exclude(c,t,x['symbol'])]
    print('bsc',len(tokens),block)
    print('balances',len(batch_balances(rpc,[(entries[0]['지갑 주소'],t) for t in tokens[:160]],block)),
          h.requests,h.waits,h.failures)


if __name__=='__main__':
    main()
