"""Re-read known and newly indexed ERC20 pairs, verifying exact base-token markets independently."""
from .capture import *
from ..verify import batch_balances,prove
from ..config import NA, EVM_ADDR
from .. import verify
from collections import Counter,defaultdict
from decimal import Decimal
from .recent import START
def history(c):
    pairs={}
    prior={}
    def grab(a,t,v):
        if EVM_ADDR.fullmatch(a) and EVM_ADDR.fullmatch(t):
            pairs[a.lower(),t.lower()]=v
    if c=='eth':
        for f in (PARENT/'data/routes/hold').glob('0x*.json'):
            for v in json.loads(f.read_text()):
                grab(f.stem,v['tokenAddress'],str(v['tokenQuantity']))
        prior=pairs.copy()
        for f in (PARENT/'data/routes/tokentx').glob('0x*.json'):
            for v in json.loads(f.read_text()):grab(f.stem,v['contractAddress'],None)
    f=R/('index-'+c+'.jsonl')
    if f.exists():
        for s in f.open():
            d=json.loads(s)
            if d['kind']=='tokens':
                for t in d['items']:
                    if t:grab(d['address'],t,None)
    f=R/('recent-'+c+'-data.json')
    if f.exists():
        watch=set(load('recent-'+c+'-addresses'))
        for d in json.loads(f.read_text()):
            for v in d.get('logs',[]):
                if len(v['topics'])!=3:continue
                for t in v['topics'][1:]:
                    a='0x'+t[-40:]
                    if a in watch:grab(a,v['address'],None)
    return sorted(pairs),prior

def baseline(c):
    old={}
    for f in (PARENT/'data/mc'/c).glob('*/*.json'):
        if f.stem=='input':continue
        d=json.loads(f.read_text())
        for a,t,v in d.get('results',[]):
            old[a.lower(),t.lower()]=v
    if c=='bsc':
        for x in json.loads((PARENT/'data/bsc/summary.json').read_text())['hits']:old[x['wallet'],x['contract']]=x['balance_raw']
    return old

def matrix(c):
    f=R/('matrix-'+c+'.jsonl')
    if not f.exists():return {}
    return {(a,t):v for l in f.open() for a,t,v in json.loads(l)['hits']}

def extra(c):
    h=HTTP()
    rpc=RPC(c,h)
    key='extra-'+c
    pairs,old=history(c)
    tgt=load('targets')[c]['target']
    overflow=[]
    def chunk(batch):
        try:
            vals=batch_balances(rpc,batch,tgt)
            return [(a,t,None if v is None else str(v),old.get((a,t))) for (a,t),v in zip(batch,vals)]
        except Exception as exc:
            if len(batch)>20 and 'cooldown' not in str(exc):
                i=len(batch)//2
                return chunk(batch[:i])+chunk(batch[i:])
            overflow.append(str(exc)[:160])
            return [(a,t,None,old.get((a,t))) for a,t in batch]
    results=[]
    for i in range(0,len(pairs),150):
        results.extend(chunk(pairs[i:i+150]))
        if i%3000==0:print(c,i,len(pairs),flush=True)
    save(key+'-data',results)
    info=dict(**stats(h),n=tgt,contracts=len(set(t for a,t in pairs)),addresses=len(set(a for a,t in pairs)),pairs=len(results),
              invalid=sum(v is None for a,t,v,v0 in results),changed=sum(v!=v0 and bool(v and v0) for a,t,v,v0 in results),
              nonzero=sum(v not in (None,'0') for a,t,v,v0 in results),issues=overflow[:5])
    save(key,info)
    print(info,flush=True)

def contract_check(c,aa=None,add=None,tag='proof'):
    h=HTTP()
    rpc=RPC(c,h)
    n=load('targets')[c]['target']
    conn=db.connect(initialize=False)
    m=markets.Markets(conn)
    if not m.ready:raise RuntimeError('시장 기준 확인 필요')
    key=tag+'-'+c
    tt=json.loads((PARENT/'data/mc'/c/'expanded/input.json').read_text())['tokens']
    raw=matrix(c)
    if aa is None:aa={(a,t):v for (a,t),v in raw.items() if v and not m.exclude(c,t,tt.get(t,'TEMP'))}
    if add:aa.update(add)
    info=[]
    seen={}
    dex={}
    for (a,t),v in aa.items():
        item=dict(chain=c,block=n,ts=load('targets')[c]['ts'],token=t,src='',dst=a,raw=str(v),snapshot=True,tx=NA,idx='balance-'+a+'-'+t,asset=NA,name=NA,amount=NA)
        try:
            seen[t]=prove(rpc,item,n,meta=seen.get(t))
            alpha=m.alpha.get((c,t))
            item['alpha']=('오프라인' if alpha.get('offline') else '등록') if alpha else '미등록'
            item['alpha_name']=alpha.get('name') if alpha else NA
            item['alpha_symbol']=alpha.get('symbol') if alpha else NA
            item['reason']=m.exclude(c,t,item['asset'],item['name'])
            if t not in dex:
                z=h.request('https://api.dexscreener.com/latest/dex/tokens/'+t)
                dex[t]=z.get('pairs') or []
            if item.get('verified'):
                item.update(markets.dex(c,t,dex[t],m.rate,item['amount']))
                m.check_identity(c,item)
                if alpha and alpha['symbol'].upper()!=item['asset'].upper():item['identity_diff']=alpha['symbol']
                if item.get('identity_diff') or item['reason']:
                    for k in ['price','krw','usd']:item.pop(k,None)
            if not item.get('verified'):item['reason']=item.get('invalid',NA)
        except Exception as exc:item['error']=str(exc)[:180]
        info.append(item)
    save(key+'-data',info)
    save(key+'-dex',dex)
    save(key,dict(**stats(h),n=n,rate=m.rate,pairs=len(info),contracts=len(seen)))
    print(c,Counter((i['asset'],i.get('reason'),i.get('identity_diff'),i.get('error')) for i in info),flush=True)
    conn.close()
if __name__=='__main__':
    with ThreadPoolExecutor(5) as p:
        fs=[p.submit(extra,c) for c in sys.argv[1:]]
        fs.extend(p.submit(contract_check,c) for c in ('eth','base','bsc'))
        for f in fs:f.result()
