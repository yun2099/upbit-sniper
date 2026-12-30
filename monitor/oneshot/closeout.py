from .enrich import *
from ..providers import Bucket
from ..scanner import parse_logs
from ..verify import prove
from .proofs import matrix
def seed_check():
    h=HTTP()
    data=[]
    m=markets.Markets(db.connect(initialize=False))
    for c in ('eth','bsc'):
        n=load('targets')[c]['target']
        rpc=RPC(c,h)
        if c=='bsc':
            rpc.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io']
            for u in rpc.urls:h.buckets.setdefault(u.split('/')[2],Bucket(.5))
        pairs={k:v for k,v in matrix(c).items()if k[0].startswith(('0x38c7cd','0x5bfa17'))}
        if c=='eth':pairs.update({(a,t):v for a,t,v,o in load('extra-eth-data') if a.startswith(('0x38c7cd','0x5bfa17')) and v and v!='0'})
        for (a,t),v in pairs.items():
            e=dict(snapshot=True,raw=v,token=t,src='',dst=a,chain=c,block=n,asset=NA,amount=NA)
            try:
                prove(rpc,e,n)
                d=h.request('https://api.dexscreener.com/latest/dex/tokens/'+t)
                e.update(reason=m.exclude(c,t,e['asset'],e['name']))
                if e['verified'] and not e['reason']:e.update(markets.dex(c,t,d.get('pairs') or [],m.rate,e['amount']))
                m.check_identity(c,e)
            except Exception as err:e['error']=str(err)[:150]
            data.append(e)
            save('seedproof-data',data)
            save('seedproof',stats(h))
def lastleg():
    h=HTTP()
    rpc=RPC('bsc',h)
    rpc.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io']
    for u in rpc.urls:h.buckets.setdefault(u.split('/')[2],Bucket(.38))
    a='0x7ecad83c191d09ee764cc6d7e1580a102445f6d0'
    lo,hi=142330013,142330693
    val={}
    try:
        def nonce(b):return integer(rpc.call('eth_getTransactionCount',[a,hex(b)]))
        base=nonce(lo);end=nonce(hi)
        val.update(before=base,after=end)
        if end>base:
            while hi-lo>1:
                j=(lo+hi)//2
                if nonce(j)>base:hi=j
                else:lo=j
            b=rpc.call('eth_getBlockByNumber',[hex(hi),True])
            tx=next(t for t in b['transactions'] if t['from'].lower()==a and integer(t['nonce'])==base)
            rc=rpc.call('eth_getTransactionReceipt',[tx['hash']])
            if rc['blockHash']!=b['hash'] or integer(rc['status'])!=1:raise RuntimeError('receipt')
            out=[dict(e,n=hi,bh=b['hash'],ts=integer(b['timestamp']))for e in parse_logs(rc['logs'])[0]if e['src']==a]
            md=load('check-bsc-meta')
            for e in out:
                if e['token'] not in md:md.update(token_meta(rpc,[e['token']],hi))
            save('tail-bsc-data',dict(events=out,meta=md))
            val.update(block=hi,hash=tx['hash'])
    except Exception as exc:val['error']=str(exc)[:140]
    save('lastleg-bsc',dict(**stats(h),**val))
    print('lastleg',val,flush=True)
def check(c):
    h=HTTP()
    v=load('targets')[c]
    info={}
    try:
        if c in EVM:
            rpc=RPC(c,h)
            if c in ('bsc','arb','op','pol'):rpc.urls=rpc.urls[1:]+rpc.urls[:1]
            b=rpc.call('eth_getBlockByNumber',[hex(v['target']),False])
            info.update(match=b['hash']==v['hash'],ts=integer(b['timestamp']))
            cur=integer(rpc.call('eth_blockNumber',[]))-EVM[c]['confirm']
        else:cur=other.height(c,h)
        info.update(now=cur,since=cur-v['target'])
    except Exception as e:info['error']=str(e)[:150]
    save('end-'+c,dict(**stats(h),**info))
if __name__=='__main__':
    with ThreadPoolExecutor(9) as p:
        jobs=[p.submit(f)for f in (lastleg,seed_check)]
        list(p.map(check,C))
        for j in jobs:j.result()
