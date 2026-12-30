"""Resolve sender type from code and Safe interface. No attribution inferred from an EOA."""
from .quotes import *
from ..config import EVM_ADDR
from ..verify import string,uint
def historical():
    result=defaultdict(dict)
    for v in hist_rows():
        for t,e in v['values'].items():result[v['c']][v['a'],t]=e
    return result
def pick():
    p=read('plan')
    jobs=defaultdict(set)
    for c,a,t,*_ in read('ranking-review'):jobs[c].add((a,t))
    for c in CHAINS:
        d=read('verified-'+c)
        for a,t,v,n in d['values']:
            if not v or v=='0':continue
            if a in p['event'] or t in ('0xc64500dd7b0f1794807e67802f8abbf5f8ffb054','0x1375e2c9adfd7cc25e5bbce235cd126708ab8ce1'):jobs[c].add((a,t))
    return jobs
def label(rpc,a,n):
    if a==ZERO:return '민팅'
    try:
        code=rpc.call('eth_getCode',[a,hex(n)])
        block=n
    except Exception:
        code=rpc.call('eth_getCode',[a,'latest'])
        block=None
    if code=='0x':return '일반 EOA' if block else '일반 EOA 추정(현재 코드 없음)'
    if code.startswith('0xef0100'):return '위임 EOA'
    try:
        values=rpc.batch([('eth_call',[dict(to=a,data=d),'latest']) for d in ['0xa0e67e2b','0xe75235b8']],allow_error=True)
        owners=bytes.fromhex(values[0][2:])
        threshold=uint(values[1])
        if int.from_bytes(owners[:32],'big')==32 and threshold and 2<=threshold<=int.from_bytes(owners[32:64],'big'):
            return '멀티시그 추정(현재 임계값 '+str(threshold)+')'
    except Exception:pass
    return '스마트 계약'
def focus(c,pairs,hist):
    h=HTTP();rpc=public(c,h)
    k='focus-'+c
    result=read(k) if exists(k) else {}
    try:
        if c=='eth':rpc.urls=rpc.urls[1:]+rpc.urls[:1]
        old=read('targets',BASE).get(c,{})
        n=integer(rpc.call('eth_blockNumber',[]))-EVM[c]['confirm']
        for a,t in sorted(pairs,key=lambda x:(x not in hist,x)):
            key=a+':'+t
            e=result.get(key,{})
            if e.get('ok') and e.get('old') is not None and e.get('sender') and e.get('delta'):continue
            def tryone(name,m,p):
                try:e[name]=rpc.call(m,p)
                except Exception:pass
            if 'nonce' not in e:tryone('nonce','eth_getTransactionCount',[a,hex(n)])
            if 'code' not in e:
                try:e['code']=rpc.call('eth_getCode',[a,hex(n)])!='0x'
                except Exception:pass
            if 'old' not in e and 'target' in old:
                try:
                    raw=uint(rpc.call('eth_call',[dict(to=t,data='0x'+balance_data(a)),hex(old['target'])]))
                    if raw!=None:e['old']=str(raw)
                except Exception:pass
            if (a,t) in hist:
                b,ts,tx,src,raw=hist[a,t]
                try:
                    r=rpc.call('eth_getTransactionReceipt',[tx])
                    rows,net=parse_logs(r['logs'])
                    exact=next(l for l in rows if l['src']==src and l['dst']==a and l['token']==t and l['raw']==raw)
                    ok=integer(r['status'])==1 and r['transactionHash']==tx and integer(r['blockNumber'])==b
                    e.update(ok=ok,tx=tx,index=exact['idx'],batch=exact['batch_size'],origin=r['from'],src=src,ts=ts,block=b,raw=raw)
                except Exception:pass
                try:
                    arg=dict(to=t,data='0x'+balance_data(a))
                    r0,r1=rpc.batch([('eth_call',[arg,hex(z)]) for z in (b-1,b)])
                    if None not in (uint(r0),uint(r1)):
                        e['delta']=str(uint(r1)-uint(r0))
                        e['first_match']=int(e['delta'])==int(raw)
                except Exception:pass
                try:e['sender']=label(rpc,src,b)
                except Exception:pass
            e['asof']=n
            result[key]=e
            save(k,result)
        print(c,len(result),'receipt',sum(bool(x.get('ok'))for x in result.values()),'old',sum('old'in x for x in result.values()),flush=True)
    finally:audit(h,c,'identity')
def locus_pair():
    h=HTTP()
    cid='0xc64500dd7b0f1794807e67802f8abbf5f8ffb054'
    addr='0x7272daa57012cf14578b853a356d750aaaad04fc2a5cba0e8873bbfbe2c09028'
    try:
        r=h.request('https://api.dexscreener.com/latest/dex/pairs/ethereum/'+addr)
        d=markets.dex('eth',cid,r.get('pairs')or[],None,'1')
        save('locus-dex',dict(ts=now(),**d))
        print('LOCUS pair',d.get('price',NA),d.get('liquidity',NA),flush=True)
    finally:audit(h,'eth','locus-price')
def core():
    h=HTTP()
    rpc=public('eth',h)
    a='0x41fbba5cb38d22b2d80606406944cedd7c97f6f9'
    tx='0xb09989125787a43070a6d2f79146312f50eafa61509e5c845f9d5c985058513e'
    try:
        r,t=rpc.batch([('eth_getTransactionReceipt',[tx]),('eth_getTransactionByHash',[tx])])
        b=rpc.call('eth_getBlockByNumber',[r['blockNumber'],False])
        assert t['hash']==r['transactionHash']==tx and t['to']==a and t['blockHash']==b['hash']==r['blockHash'] and integer(r['status'])==1
        nonce=integer(rpc.call('eth_getTransactionCount',[a,'latest']))
        code=rpc.call('eth_getCode',[a,'latest'])!='0x'
        save('zen-route',dict(tx=tx,b=integer(b['number']),ts=integer(b['timestamp']),src=t['from'],dst=t['to'],amount=units(integer(t['value'])),nonce=nonce,code=code))
        print('zen-route',nonce,code,flush=True)
    finally:audit(h,'eth','zen-route')
if __name__=='__main__':
    if '--feeds'in sys.argv:feeds('mid')
    hist=historical()
    jobs=pick()
    with ThreadPoolExecutor(6)as pool:
        tasks=[pool.submit(focus,c,v,hist[c])for c,v in jobs.items()]
        tasks+=[pool.submit(f)for f in (core,locus_pair)]
        for v in tasks:
            try:v.result()
            except Exception as e:print(type(e).__name__,flush=True)
