from .enrich import *
from .compact import query
from .proofs import baseline
from ..config import NA
def arb():
    c='arb'
    h=HTTP()
    rpc=RPC(c,h)
    rpc.urls=rpc.urls[1:]+rpc.urls[:1]
    n=load('targets')[c]['target']
    rows=list(map(json.loads,(R/'matrix-arb.jsonl').open()))
    jobs=[x for x in rows if x['block']!=n]
    try:
        for row in jobs:
            hits=query(rpc,row['wallets'],row['tokens'],n)
            save('recheck-arb-data',dict(origin=row,block=n,hits=hits))
            row.update(block=n,host=rpc.urls[0].split('/')[2].split('@')[-1],kst=kst(),hits=hits)
        f=R/'matrix-arb.tmp'
        f.write_text(''.join(pack(x)+'\n' for x in rows))
        f.replace(R/'matrix-arb.jsonl')
    finally:save('recheck-arb',stats(h))

def bsc():
    h=HTTP()
    aa=load('recent-bsc-addresses')
    n=load('targets')['bsc']['target']
    out=[]
    issues=[]
    for i in range(0,len(aa),650):
        k='arch-bsc-'+str(i)+'-data'
        if (R/(k+'.json')).exists():
            out.extend(load(k));continue
        part=aa[i:i+650]
        for start,end in [(n-12600,n-8501),(n-8500,n-4401),(n-4400,n)]:
            try:
                r=slice_history('bsc',part,start,end,'repair-bsc-'+str(i)+'-'+str(start),h)
                out.extend(r)
            except Exception as e:issues.append([i,start,end,str(e)])
            print('bsc',i,start,len(issues),flush=True)
            save('repair-bsc',dict(**stats(h),issues=issues))
    save('recent-bsc-data',out)
    info=load('recent-bsc')
    info.update(lo=n-12600,hi=n,first=out[0]['header']['timestamp'],last=out[-1]['header']['timestamp'],addresses=len(aa),gaps=issues)
    save('recent-bsc',info)
    graph('bsc')
    analyze('bsc')
def replay():
    conn=db.connect(initialize=False)
    m=markets.Markets(conn)
    key='audit-roles'
    h=HTTP()
    addr={}
    for c in CORE:
        rows=[r[0] for r in conn.execute("select distinct address from wallets where chain=? and role in ('gas_receiver','relay')",(c,))]
        if (R/f'graph-{c}-data.json').exists():rows+=list(load('graph-'+c+'-data')['watch'])
        aa=sorted(set(rows))
        if not aa:continue
        rpc=RPC(c,h)
        if c in ('arb','op'):rpc.urls=rpc.urls[1:]+rpc.urls[:1]
        try:
            pr=profile(rpc,aa,load('targets')[c]['target'])
            addr[c]=pr
        except Exception as e:addr[c]=dict(error=str(e)[:140])
        save(key+'-data',addr)
        save(key,stats(h))
def newhit():
    c='bsc'
    old=baseline(c)
    h=HTTP()
    rpc=RPC(c,h)
    n=load('targets')[c]['target']
    extra={(a,t):v for (a,t),v in matrix('bsc').items() if v and old.get((a,t))!=v}
    contract_check(c,aa=extra,tag='change')
    for (a,t),v in extra.items():
        try:
            d=rpc.call('eth_getLogs',[dict(address=t,fromBlock=hex(n-22000),toBlock=hex(n),topics=[TRANSFER,None,'0x'+a[2:].zfill(64)])])
            save('new-'+a,d)
        except Exception as e:print('logs',e)
    save('newhit-bsc',stats(h))
if __name__=='__main__':
    with ThreadPoolExecutor(4) as p:
        jobs=[p.submit(f) for f in (arb,newhit,replay,bsc)]
        for f in jobs:f.result()
