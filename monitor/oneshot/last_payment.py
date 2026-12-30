from .closeout import *
def resolve():
    h=HTTP()
    rpc=RPC('bsc',h)
    rpc.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io']
    for u in rpc.urls:h.buckets.setdefault(u.split('/')[2],Bucket(.24))
    a='0x7ecad83c191d09ee764cc6d7e1580a102445f6d0'
    lo,hi=142330013,142330693
    def call(m,p):
        for attempt in range(4):
            try:
                v=rpc.call(m,p)
                save('nonce-bsc',dict(**stats(h),lo=lo,hi=hi))
                return v
            except RuntimeError:
                if attempt==3:raise
                time.sleep(17)
    # Nonce 131 -> 132 was confirmed at the two endpoints in lastleg-bsc.json.
    while hi-lo>1:
        j=(lo+hi)//2
        nonce=integer(call('eth_getTransactionCount',[a,hex(j)]))
        if nonce>131:hi=j
        else:lo=j
        print(lo,hi,flush=True)
    b=call('eth_getBlockByNumber',[hex(hi),True])
    tx=next(t for t in b['transactions'] if t['from'].lower()==a and integer(t['nonce'])==131)
    rc=call('eth_getTransactionReceipt',[tx['hash']])
    if rc['blockHash']!=b['hash'] or integer(rc['status'])!=1:raise RuntimeError('receipt')
    out=[dict(e,n=hi,bh=b['hash'],ts=integer(b['timestamp']))for e in parse_logs(rc['logs'])[0]if e['src']==a]
    md=load('check-bsc-meta')
    for e in out:
        if e['token'] not in md:md.update(token_meta(rpc,[e['token']],hi))
    save('tail-bsc-data',dict(events=out,meta=md))
    save('nonce-bsc',dict(**stats(h),lo=lo,hi=hi))
    print(out)
if __name__=='__main__':resolve()
