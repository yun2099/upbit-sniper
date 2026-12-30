"""Supplement initial checkpoint scan, retaining only hash-consistent evidence."""
from .recent import *
from ..config import units
from ..engine import relay_ok, FUNDS, CEX
from ..bridges import parse_bridge
from ..scanner import integer
from decimal import Decimal
from collections import Counter
def parse(rows,start=START):
    tx={}
    logs={}
    for v in rows:
        hdr=v['header']
        if hdr['timestamp']<start:continue
        hh=dict(n=hdr['number'],bh=hdr['hash'],ts=hdr['timestamp'])
        for r in v.get('transactions',[]):
            if r['status']==1 and r['to']:
                tx[r['hash']]=dict(r,**hh)
        for l in v.get('logs',[]):
            if len(l['topics'])!=3 or len(l['data'])!=66 or not integer(l['data']):continue
            a,b=['0x'+v[-40:] for v in l['topics'][1:]]
            logs[l['transactionHash'],l['logIndex']]=dict(src=a,dst=b,raw=str(integer(l['data'])),tx=l['transactionHash'],idx=l['logIndex'],token=l['address'],**hh)
    return tx,logs
def profile(rpc,aa,n):
    res={}
    for i in range(0,len(aa),12):
        chunk=aa[i:i+12]
        calls=[(m,[a,hex(n)]) for a in chunk for m in ('eth_getTransactionCount','eth_getCode')]
        values=rpc.batch(calls)
        for a,num,code in zip(chunk,values[::2],values[1::2]):
            res[a]=[integer(num),code!='0x']
    return res
def graph(c):
    conn=db.connect(initialize=False)
    key='graph-'+c
    src='recent-'+c
    if not (R/(src+'-data.json')).exists():return
    h=HTTP()
    rpc=RPC(c,h)
    if c in ('op','arb'):rpc.urls=rpc.urls[1:]+rpc.urls[:1]
    m=markets.Markets(conn)
    eng=Engine(conn,c,m)
    seed=set(a for a,r in eng.w.items() if r.keys()&FUNDS)
    gas=set(a for a in eng.w if 'gas' in eng.roles(a))
    active=set(a for a in eng.w if eng.roles(a)&{'relay','gas_receiver','event'})
    aa=set(load(src+'-addresses'))
    lo,hi=load(src)['lo'],load(src)['hi']
    rows=load(src+'-data')
    tx,logs=parse(rows)
    top=sorted([x for x in tx.values() if x['from'] in seed and integer(x['value'])>0],key=lambda x:(x['n'],x['transactionIndex']))
    prof={}
    legs=[]
    errors=[]
    calls={}
    bridges=[]
    watch={}
    def update():
        save(key,dict(**stats(h),lo=lo,hi=hi,accounts=len(aa),direct=len(top),profiles=len(prof),legs=len(legs),calls=len(calls),bridges=len(bridges),issues=errors))
        save(key+'-data',dict(prof=prof,legs=legs,logs=list(logs.values()),calls=calls,bridges=bridges,watch=watch))
    try:
        frontier=top
        for hop in range(1,7):
            if not frontier:break
            addrs=sorted({v['to'] for v in frontier if v['to'] not in prof})
            prof.update(profile(rpc,addrs,hi))
            targets=set()
            for v in frontier:
                a,b=v['from'],v['to']
                amt=units(integer(v['value']))
                count,code=prof[b]
                gasleg=a in gas and Decimal('0.00002')<=Decimal(amt)<=Decimal('0.001')
                excluded=b in seed|CEX or code or a==b
                reason='직접 계약·자체·기관' if excluded else '가스 지급' if gasleg else '활동 상한 초과' if count>50 else '핫월렛 출금' if hop==1 else '릴레이'
                l=dict(v,hop=hop,amount=amt,kind=reason,nonce=count,code=code)
                legs.append(l)
                if excluded or (count>50 and not gasleg):continue
                if b not in watch:watch[b]=l
                targets.add(b)
                active.add(b)
            addrs=sorted(targets-aa)
            if addrs:
                z=slice_history(c,addrs,lo,hi,'hop-'+c+'-'+str(hop),h)
                xt,xl=parse(z)
                tx.update(xt);logs.update(xl)
                aa.update(addrs)
            nxt=[]
            for a in targets:
                p=watch[a]
                if p['kind']=='가스 지급':continue
                later=[v for v in tx.values() if v['from']==a and (v['n'],v['transactionIndex'])>(p['n'],p['transactionIndex']) and v['ts']-p['ts']<=86400 and integer(v['value'])>0]
                if relay_ok(p['amount'],[units(integer(v['value'])) for v in later],hop):
                    nxt.extend(later)
            frontier=nxt
            update()
        keys=[x for x,t in tx.items() if t['from'] in active and t['from'] not in seed]
        for j in range(0,len(keys),8):
            part=keys[j:j+8]
            z=rpc.batch([(f,[txid]) for txid in part for f in ('eth_getTransactionByHash','eth_getTransactionReceipt')])
            for txid,t,r in zip(part,z[::2],z[1::2]):
                if t['hash']!=txid or r['transactionHash']!=txid or t['blockHash']!=tx[txid]['bh'] or t['blockHash']!=r['blockHash'] or integer(r['status'])!=1:raise RuntimeError('hash mismatch')
                b=parse_bridge(c,t,r,set(m.networks))
                calls[txid]=[t['from'].lower(),t['to'].lower(),t['input'][:10],tx[txid]['n'],tx[txid]['ts']]
                if b:bridges.append(dict(tx=txid,wallet=t['from'],**b))
        update()
    except Exception as exc:
        errors.append(str(exc)[:200]);traceback.print_exc()
        update()
    finally:
        print(c,load(key),flush=True)
        conn.close()
if __name__=='__main__':
    with ThreadPoolExecutor(4) as p:list(p.map(graph,sys.argv[1:] or ['eth','base','op','arb','pol','linea','avax','bsc']))
