from .graph import *
from .enrich import token_meta
from ..providers import scout_page,SITES,UA
from .proofs import history,contract_check
from ..config import NA
from ..verify import batch_balances
from collections import Counter
def bsc():
    h=HTTP()
    aa=load('recent-bsc-addresses')
    n=load('targets')['bsc']['target']
    combined=[]
    issues=[]
    for idx in range(0,len(aa),650):
        part=aa[idx:idx+650]
        for attempt in range(3):
            try:
                rows=slice_history('bsc',part,n-12600,n,'arch-bsc-'+str(idx),h)
                combined.extend(rows)
                break
            except Exception as e:
                if attempt==2:issues.append([idx,str(e)])
                else:time.sleep(4*(attempt+1))
        print('bsc',idx,h.requests,h.failures,flush=True)
        save('archive-bsc',dict(**stats(h),issues=issues))
    if not issues:
        save('recent-bsc-data',combined)
        d=load('recent-bsc')
        d.update(lo=n-12600,hi=n,first=combined[0]['header']['timestamp'],last=combined[-1]['header']['timestamp'],addresses=len(aa))
        save('recent-bsc',d)
        graph('bsc')
def historical():
    h=HTTP()
    conn=db.connect(initialize=False)
    targets=load('targets')
    hi=targets['eth']['target']
    aa=load('relay-eth-addresses')
    key='past-eth'
    pieces=[]
    gaps=[]
    for lo in range(hi-280000,hi+1,20000):
        end=min(lo+19999,hi)
        try:
            rows=slice_history('eth',aa,lo,end,'hist-'+str(lo),h)
            pieces.extend(rows)
        except Exception as e:gaps.append([lo,end,str(e)])
        save(key,dict(**stats(h),lo=hi-280000,hi=hi,gaps=gaps))
        print('past',lo,len(pieces),len(gaps),flush=True)
    save(key+'-data',pieces)
def sol():
    h=HTTP()
    aa=sorted(db.wallets(db.connect(initialize=False),'solana',False))
    d=load('targets')['solana']
    q=dict(type='solana',fields={'block':{'slot':True,'timestamp':True},'transaction':{'signatures':True},
           'tokenBalance':{'preOwner':True,'postOwner':True,'preMint':True,'postMint':True,'transactionIndex':True}},
           tokenBalances=[{'preOwner':aa,'transaction':True},{'postOwner':aa,'transaction':True}])
    try:
        rows=list(stream(h,'solana',d['start'],d['target'],q))
        save('sol-archive-data',rows)
        print('SOL',len(rows),sum(len(r.get('transactions',[])) for r in rows))
    except Exception as e:print('sol',str(e))
    save('sol-archive',stats(h))
def address_scan(c):
    h=HTTP()
    conn=db.connect(initialize=False)
    hi=load('targets')[c]['target']
    seeds=[a for a,r in db.wallets(conn,c).items() if 'event' in r or 'gas_receiver' in r or 'relay' in r]
    if c in ('base','op','arb','pol'):
        seeds=list(dict.fromkeys(seeds+list(load('graph-'+c+'-data')['watch'])))
    data=[]
    errors=[]
    if c=='world':
        rpc=RPC(c,h)
        lo=hi-2700
        for start in range(lo,hi+1,90):
            end=min(hi,start+89)
            topics=['0x'+a[2:].zfill(64) for a in seeds]
            try:
                for rule in [[TRANSFER,topics],[TRANSFER,None,topics]]:
                    logs=rpc.call('eth_getLogs',[{'fromBlock':hex(start),'toBlock':hex(end),'topics':rule}])
                    data.extend(dict(header=dict(number=integer(l['blockNumber']),hash=l['blockHash'],timestamp=0),logs=[l]) for l in logs)
            except Exception as exc:
                errors.append([start,str(exc)])
                if len(errors)>=3:break
    else:
        lo=hi-{'arb':400000,'base':440000,'pol':52000,'op':45000}[c]
        try:data=slice_history(c,seeds,lo,hi,'active-'+c,h)
        except Exception as exc:errors.append([lo,str(exc)])
    tx,logs=parse(data,0)
    pairs=sorted({(a,l['token']) for l in logs.values() for a in (l['src'],l['dst']) if a in seeds})
    balances=[]
    rpc=RPC(c,h)
    if c in ('arb','op'):rpc.urls=rpc.urls[1:]+rpc.urls[:1]
    try:
        for j in range(0,len(pairs),100):
            part=pairs[j:j+100]
            vals=batch_balances(rpc,part,hi)
            balances.extend([a,t,str(v) if v!=None else None] for (a,t),v in zip(part,vals))
        md=token_meta(rpc,sorted({t for a,t in pairs}),hi)
        save('active-'+c+'-meta',md)
    except Exception as e:errors.append(['meta',str(e)])
    if c=='world':save('active-world-data',data)
    save('active-'+c+'-balances',balances)
    doc=dict(**stats(h),lo=lo,hi=hi,addresses=len(seeds),issues=errors,txs=len(tx),logs=len(logs),pairs=len(pairs),nonzero=sum(v not in ('0',None) for a,t,v in balances))
    save('active-'+c,doc)
    print('active',c,doc,flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(4) as p:
        jobs=[p.submit(f) for f in (bsc,historical,sol)]
        jobs+=[p.submit(address_scan,c) for c in ('world','base','arb','pol','op')]
        for f in jobs:f.result()
