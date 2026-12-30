"""Before resuming, compare a short free archive response to already staged Transfers rows."""
import json
import sys
import zlib
from collections import Counter
from .. import db
from ..config import pack, kst
from ..reverse_sources import public, sqd, log_row, TRANSFER
from ..reverse_http import SlowHTTP

def main():
    q=db.connect(initialize=False)
    lo=q.execute("select min(lo) from reverse_pages where chain='bsc' and source='alchemy'").fetchone()[0]
    if not lo:
        return
    contracts=[]
    expected=set()
    for t,body in q.execute("select token,body from reverse_pages where chain='bsc' and lo=?",(lo,)):
        contracts.append(t)
        if body:
            expected.update((t,*r[:-1]) for r in json.loads(zlib.decompress(body)))
    http=SlowHTTP()
    http.key=''
    nodes=[('sqd','',1000),('publicnode','https://bsc-rpc.publicnode.com',500),
           ('tatum','https://bsc-mainnet.gateway.tatum.io',100),('1rpc','https://1rpc.io/bnb',50)]
    if 'range' in sys.argv:
        nodes=[('48club','https://rpc-bsc.48.club',750),
               ('nodies','https://binance-smart-chain-public.nodies.app',750),
               ('onfinality','https://bnb.api.onfinality.io/public',750),
               ('nodeflare','https://rpc.nodeflare.app/bnb/public',750),
               ('backrun','https://bsc.backrun.io',750),
               ('nodereal','https://binance.nodereal.io',750),
               ('1rpc','https://1rpc.io/bnb',50)]
    for label,url,size in nodes:
        before=Counter(http.stats)
        hi=lo+size-1
        try:
            if not url:
                hi,rows=sqd(http,'bsc',contracts,lo,hi)
            else:
                rpc=public('bsc',http)
                rpc.urls=[url]
                if rpc.http.request(url,rpc.body('eth_chainId',[]),tries=1).get('result')!='0x38':
                    raise ValueError('chain')
                rpc.good.add(url)
                result=rpc.call('eth_getLogs',[dict(address=contracts,topics=[TRANSFER],
                                                 fromBlock=hex(lo),toBlock=hex(hi))])
                rows=[r for x in result if (r:=log_row(x,contracts,lo,hi))]
            a={r for r in expected if lo<=r[1]<=hi}
            b={tuple(r[:-1]) for r in rows}
            print(kst(),label,lo,hi,len(a),len(b),len(a-b),len(b-a),pack(http.stats-before),flush=True)
            if len(a) and a==b:
                break
        except Exception as exc:
            print(kst(),label,type(exc).__name__,pack(http.stats-before),flush=True)
    http.close()
    print(pack(http.stats),flush=True)

if __name__=='__main__':
    main()
