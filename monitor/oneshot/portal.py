"""Indexed queries over watchlists. Reconcile hits with RPC before promoting."""
from .capture import *
from ..providers import Bucket
from ..verify import TRANSFER
from .scout import wallets
from ..config import EVM_ADDR
from collections import defaultdict
DS=dict(eth='ethereum-mainnet',bsc='binance-mainnet',arb='arbitrum-one',op='optimism-mainnet',pol='polygon-mainnet',base='base-mainnet',linea='linea-mainnet',avax='avalanche-mainnet',solana='solana-mainnet',tron='tron-mainnet')
HOST='portal.sqd.dev'
BASE='https://'+HOST+'/datasets/'
def stream(h,c,lo,hi,q):
    h.buckets.setdefault(HOST,Bucket(.75))
    while lo<=hi:
        rows=h.request(BASE+DS[c]+'/stream',dict(q,fromBlock=lo,toBlock=hi),ndjson=True,timeout=50,tries=2)
        if not rows or not isinstance(rows,list): raise RuntimeError('empty stream')
        last=rows[-1]['header'].get('number',rows[-1]['header'].get('slot'))
        if last<lo or last>hi:raise RuntimeError('unexpected height')
        yield from rows
        lo=last+1
def evm(aa,all_blocks=False):
    topics=['0x'+a[2:].zfill(64) for a in aa]
    return dict(type='evm',includeAllBlocks=all_blocks,
                fields={'block':dict(number=True,timestamp=True,hash=True,parentHash=True),
                    'transaction':dict(hash=True,**{'from':True},to=True,value=True,status=True,transactionIndex=True,nonce=True),
                    'log':dict(address=True,topics=True,data=True,logIndex=True,transactionHash=True)},
                transactions=[{'from':aa}],
                logs=[{'topic0':[TRANSFER],'topic1':topics},{'topic0':[TRANSFER],'topic2':topics}])
def address_list(conn,c):
    events,old,new,multi,rows=wallets(conn)
    return sorted(set(db.wallets(conn,c))|set(events+new+old)|{r[0] for r in conn.execute("select address from watched_tokens where chain=?",(c,))})
def collect(c,key,aa,lo,hi,full=False):
    h=HTTP()
    info=dict(lo=lo,hi=hi,addresses=len(aa))
    save(key+'-in',aa)
    try:
        rows=list(stream(h,c,lo,hi,evm(aa,full)))
        info.update(last=rows[-1]['header']['number'],count=len(rows),txs=sum(len(x.get('transactions',[])) for x in rows),logs=sum(len(x.get('logs',[])) for x in rows))
        if full:
            if len(rows)!=hi-lo+1 or any(v['header']['number']!=i for i,v in enumerate(rows,lo)): raise RuntimeError('header gap')
            if any(x['header']['hash']!=y['header']['parentHash'] for x,y in zip(rows,rows[1:])): raise RuntimeError('header fork')
        save(key+'-rows',rows)
    except Exception as e:
        info.update(error=str(e))
    info.update(stats(h))
    save(key,info)
    print(c,key,info,flush=True)
if __name__=='__main__':
    conn=db.connect(initialize=False)
    for c in sys.argv[1:]:
        ref=load('targets')[c]
        collect(c,'sqd-'+c,address_list(conn,c),ref['start'],ref['target'],True)
