"""Bounded balanceOf matrix. A failed return is never interpreted as zero."""
from .capture import *
from .scout import wallets
from .compact import query
from ..verify import batch_balances
from ..config import ZERO
from ..providers import Bucket
from threading import Lock
from itertools import product

def inputs(conn,c,m):
    events,old,new,multi,rows=wallets(conn)
    prior=json.loads((PARENT/'data/bsc/dataset.json').read_text())['wallets']
    aa=list(dict.fromkeys(events+[r['수신 지갑'].lower() for r in rows if r['체인'].startswith('BNB')]+
                          multi+new+old+[r['수신 지갑'].lower() for r in rows]+prior))
    extras=sorted(f.stem.lower() for f in (PARENT/'data/routes/hold').glob('0x*.json'))
    for f in R.glob('graph-*-data.json'):
        extras+=list(json.loads(f.read_text())['watch'])
    aa=list(dict.fromkeys(aa+extras))
    tt=[t for (k,t),r in m.alpha.items() if k==c and not m.exclude(k,t,r['symbol'],r['name'])]
    mfile=PARENT/'data/mc'/c/'expanded/input.json'
    if mfile.exists():
        tt+=list(json.loads(mfile.read_text())['tokens'])
    if c=='eth':tt+=['0xc64500dd7b0f1794807e67802f8abbf5f8ffb054','0x1375e2c9adfd7cc25e5bbce235cd126708ab8ce1']
    if c=='kaia':tt+=[r['후속 전송 토큰 컨트랙트'].lower() for r in rows if r['체인']=='카이아']
    return aa,list(dict.fromkeys(t.lower() for t in tt))

def scan(c):
    conn=db.connect(initialize=False)
    m=markets.Markets(conn)
    aa,tt=inputs(conn,c,m)
    if not tt:
        print('no tokens',c,flush=True)
        return
    key='matrix-'+c
    f=R/(key+'.jsonl')
    n=load('targets')[c]['target']
    out=set()
    if f.exists():
        for l in f.open():
            row=json.loads(l)
            if set(row['tokens'])==set(tt):out.update(row['wallets'])
    aa=[a for a in aa if a not in out]
    if not aa:return
    urls=list(EVM[c]['urls'])
    if c=='bsc':urls=urls[1:]+urls[:1]
    if c in ('arb','op','base'):urls=urls[1:]+urls[:1]
    count=3 if c=='bsc' else 1
    h=HTTP()
    guard=Lock()
    rec=load(key) if (R/(key+'.json')).exists() else {}
    done=len(out)
    pending=aa[:]
    problems=[]
    controls=rec.get('controls',[])
    def update():
        d=stats(h)
        for k in ('requests','failures'):d[k]+=rec.get(k,0)
        save(key,dict(**d,controls=controls,contracts=len(tt),done=done,total=len(out)+len(aa),problems=problems[-4:]))
    def worker(j):
        nonlocal done
        rpc=RPC(c,h)
        rpc.urls=urls[j:]+urls[:j]
        for u in urls:
            h.buckets.setdefault(u.split('/')[2],Bucket(1.2))
        block=n
        size=max(1,min(480,dict(bsc=5050,eth=2350,base=1300,arb=1300).get(c,1700)//len(tt)))
        control=aa[:2]
        sample=tt[:3]+[ZERO]
        if c=='bsc':
            control=['0x38c7cd27b15675489c5a9d369e6a40a748667946','0x1da712b8140195ea524ce02ddb721aa6e38193bd']
            sample=['0x299ad4299da5b2b93fba4c96967b040c7f611099','0x405fbc9004d857903bfd6b3357792d71a50726b0',ZERO]
        for retry in range(2):
            try:
                pairs=list(product(control,sample))
                actual={(a,t):int(v) if v else None for a,t,v in query(rpc,control,sample,block)}
                expected=batch_balances(rpc,pairs,block)
                if expected!=[actual.get(k,0) for k in pairs] or (c=='bsc' and not any(expected)):raise ValueError('control check failed')
                controls.append([block,rpc.urls[0].split('/')[2].split('@')[-1],control,sample,expected])
                break
            except Exception as e:
                print(c,j,'control',str(e),flush=True)
                if retry:
                    with guard:update()
                    return
                block=int(rpc.call('eth_blockNumber',[]),16)-EVM[c]['confirm']
        bad=0
        while True:
            with guard:
                if not pending:break
                batch=pending[:size]
                del pending[:size]
            try:
                hits=query(rpc,batch,tt,block)
                recdata=pack(dict(block=block,kst=kst(),host=rpc.urls[0].split('/')[2].split('@')[-1],wallets=batch,tokens=tt,hits=hits))
                with guard:
                    with f.open('a') as w:print(recdata,file=w)
                    done+=len(batch)
                    if done%100<len(batch) or done<12:print(c,done,len(tt),block,len(hits),flush=True)
                    update()
                bad=0
            except Exception as e:
                bad+=1
                print(c,j,size,str(e)[:160],flush=True)
                with guard:
                    problems.append(str(e)[:180])
                    pending[:0]=batch
                    update()
                if bad>=5:break
                if bad%2==0:size=max(1,size//2)
                try:block=int(rpc.call('eth_blockNumber',[]),16)-EVM[c]['confirm']
                except RuntimeError:time.sleep(12)
                time.sleep(2)
    with ThreadPoolExecutor(count) as p:list(p.map(worker,range(count)))
    update()
    conn.close()
if __name__=='__main__':
    with ThreadPoolExecutor(9) as p:list(p.map(scan,sys.argv[1:] or CORE))
