"""Fill missing raw fields in Transfers API using only finalized transaction and block evidence."""
from .topup import *
def resolve(c,tx,a,t,src,n):
    h=HTTP()
    try:
        rpc=public(c,h)
        r,b=rpc.batch([('eth_getTransactionReceipt',[tx]),('eth_getBlockByNumber',[hex(n),False])])
        if r['blockHash']!=b['hash'] or integer(r['status'])!=1 or integer(b['number'])!=n or r['transactionHash']!=tx:raise ValueError()
        raw=next(int(l['raw'])for l in parse_logs(r['logs'])[0]if l['dst']==a and l['src']==src and l['token']==t)
        return raw,integer(b['timestamp'])
    finally:audit(h,c,'resolve-first')
