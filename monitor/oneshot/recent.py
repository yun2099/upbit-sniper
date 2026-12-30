"""Additional history spanning the previous report cutoff. Retain raw logs for comparison."""
from .portal import *
from .scout import wallets
from ..config import NA
from datetime import datetime
from .. import verify
START=int(datetime(2026,12,30,16,36,18,tzinfo=KST).timestamp())
def slice_history(c,aa,lo,hi,key,h,logs=True):
    rows=[]
    for j in range(0,len(aa),880):
        part=aa[j:j+880]
        q=evm(part)
        if not logs:q.pop('logs')
        blocks=stream(h,c,lo,hi,q)
        for v in blocks:
            if v.get('logs') or v.get('transactions') or v['header']['number'] in (lo,hi):
                rows.append(v)
    save(key+'-data',rows)
    return rows
def recent(c):
    key='recent-'+c
    h=HTTP()
    conn=db.connect(initialize=False)
    if (R/(key+'-data.json')).exists():return
    events,old,new,multi,rows=wallets(conn)
    ref=load('targets')[c]
    aa=sorted(set(address_list(conn,c))|set(json.loads((PARENT/'data/bsc/dataset.json').read_text())['wallets']))
    hi=ref['target']
    lo=hi-dict(eth=450,bsc=12600,base=27700,arb=22700,op=2700,pol=3900,avax=8200,linea=650)[c]
    save(key+'-addresses',aa)
    try:
        v=slice_history(c,aa,lo,hi,key,h)
        t=dict(lo=lo,hi=hi,first=v[0]['header']['timestamp'],last=v[-1]['header']['timestamp'],addresses=len(aa),
               logs=sum(len(r.get('logs',[])) for r in v),txs=sum(len(r.get('transactions',[])) for r in v))
    except Exception as e:t=dict(error=str(e))
    t.update(stats(h))
    save(key,t)
    print(c,t,flush=True)
    conn.close()

def world():
    h=HTTP()
    rpc=RPC('world',h)
    a='0x38c7cd27b15675489c5a9d369e6a40a748667946'
    for m,params in [('alchemy_getTokenBalances',[a,'erc20']),('alchemy_getAssetTransfers',[dict(fromAddress=a,category=['erc20','external'],maxCount='0x64')])]:
        try:print('world',m,str(rpc.call(m,params))[:140])
        except Exception as e:print(m,e)
    save('world-test',stats(h))
def relay():
    conn=db.connect(initialize=False)
    events,old,new,multi,rows=wallets(conn)
    aa=sorted(set(old+new+events))
    h=HTTP()
    hi=load('targets')['eth']['target']
    key='relay-eth'
    save(key+'-addresses',aa)
    try:
        v=slice_history('eth',aa,hi-280000,hi,key,h)
        t=dict(lo=hi-280000,hi=hi,first=v[0]['header']['timestamp'],last=v[-1]['header']['timestamp'],addresses=len(aa),
            logs=sum(len(r.get('logs',[])) for r in v),txs=sum(len(r.get('transactions',[])) for r in v))
    except Exception as e:t=dict(error=str(e))
    t.update(stats(h))
    save(key,t)
    print(key,t,flush=True)
if __name__=='__main__':
    world()
    with ThreadPoolExecutor(2) as p:
        j=p.submit(relay)
        for c in ['eth','bsc','base','op','arb','pol','linea','avax']:recent(c)
        j.result()
