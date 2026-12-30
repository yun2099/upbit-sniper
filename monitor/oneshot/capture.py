"""Freeze per-chain cutoffs. Each worker resumes only from committed state."""
from concurrent.futures import ThreadPoolExecutor,ProcessPoolExecutor
import json,os,sys,time,csv,sqlite3,traceback
from .. import runner,db,other,markets,scanner
from ..providers import RPC, HTTP
from ..chains import EVM
from ..config import CORE,ROOT,PARENT,kst,now,pack,KST
from ..engine import Engine
from datetime import datetime
R=ROOT/'runs'/'20261230'
C=CORE+runner.NATIVE

def save(key,d):
    p=R/(key+'.json')
    tmp=p.with_suffix('.tmp')
    tmp.write_text(pack(d))
    tmp.replace(p)

def load(key):
    return json.loads((R/(key+'.json')).read_text())

def stats(h):
    return dict(requests=h.requests,failures=h.failures,errors=h.errors,time=kst())

def feeds(conn,key):
    h=HTTP()
    m,errors=markets.refresh(conn,h,True)
    runner.register(conn,m)
    with conn:
        db.progress(conn,'upbit','reference',6-len(errors),6,len(errors),' / '.join(errors) or f'마켓 기호 {len(m.markets)} · 네트워크 {len(m.networks)}')
    doc={k:db.get(conn,'feed:'+k) for k in markets.FEEDS}
    save(key+'-data',doc)
    save(key,dict(**stats(h),failed=errors,rate=m.rate,net=len(m.networks),symbols=len(m.markets),alpha=len(m.alpha)))
    print(key,load(key),flush=True)
    return m

def tip(c):
    conn=db.connect(initialize=False)
    start=conn.execute('select cursor from chains where chain=?',(c,)).fetchone()[0]+1
    h=HTTP()
    data=dict(start=start)
    try:
        if c in EVM:
            rpc=RPC(c,h)
            head=int(rpc.call('eth_blockNumber',[]),16)
            n=head-EVM[c]['confirm']
            data.update(head=head,target=n)
            block=rpc.call('eth_getBlockByNumber',[hex(n),False])
            data.update(hash=block['hash'],ts=int(block['timestamp'],16))
        else:
            head=other.height(c,h)
            data.update(head=head,target=head)
    except Exception as e:
        data.update(error=str(e))
    data.update(stats(h))
    print(c,data,flush=True)
    conn.close()
    return data

def capture():
    conn=db.connect()
    if not (R/'before.db').exists():
        bk=sqlite3.connect(R/'before.db')
        conn.backup(bk)
        bk.close()
    db.bootstrap(conn)
    with conn:
        db.seed(conn,'arb','gas','0x0152df97176cc7a7a9636d5dae2ad922f2c7dd53','주 핫월렛 · 소액 지급도 대조')
        for x in csv.DictReader((PARENT/'reports/discovered_event_gas_wallets.csv').open(encoding='utf-8-sig')):
            if x['체인']=='Ethereum' and x['홉'].isdigit():
                db.add(conn,'eth','relay',x['지갑'],'16:36 재검증 · '+x['경로 ID'],int(x['홉']),
                    int(datetime.strptime(x['가스 KST'],'%Y-%m-%d %H:%M:%S').replace(tzinfo=KST).timestamp()),
                    x['가스 출처']+' → '+x['지갑'])
    with ThreadPoolExecutor(13) as p:
        tasks={c:p.submit(tip,c) for c in C}
        m=feeds(conn,'initial')
        save('targets',{c:f.result() for c,f in tasks.items()})
    conn.close()
    if not m.ready: raise RuntimeError('업비트 기준 목록 미확인')

def run(c):
    conn=db.connect(initialize=False)
    target=load('targets')[c]
    if 'target' not in target: return
    tip=target['target']
    h=HTTP()
    m=markets.Markets(conn)
    if not m.ready: raise RuntimeError('기준 목록 확인 필요')
    rpc=RPC(c,h) if c in EVM else None
    key='block-'+c
    a=load(key) if (R/(key+'.json')).exists() else dict(requests=0,failures=0)
    os.environ['BLOCK_BATCH']=str(dict(eth=5,bsc=6,base=10,arb=24,op=14,pol=12).get(c,18))
    errs=[]
    def cursor():
        return conn.execute('select cursor from chains where chain=?',(c,)).fetchone()[0]
    def update():
        v=stats(h)
        for k in ('requests','failures'): v[k]+=a[k]
        save(key,dict(**v,cursor=cursor(),remaining=tip-cursor(),exceptions=errs[-5:]))
    eng=Engine(conn,c,m)
    bad=0
    while cursor()<tip and bad<6:
        start=cursor()+1
        end=min(tip,start+(4 if not rpc else int(os.environ['BLOCK_BATCH']))-1)
        try:
            if rpc: scanner.evm_range(rpc,eng,start,end)
            else: scanner.other_range(h,eng,start,end)
            bad=0
        except Exception as exc:
            conn.rollback()
            errs.append([start,str(exc)[:300]])
            print(c,errs[-1],flush=True)
            if bad==0: traceback.print_exc(limit=3)
            bad=bad+1 if start==cursor()+1 else 0
            if bad>=2: os.environ['BLOCK_BATCH']=str(max(1,int(os.environ['BLOCK_BATCH'])//2))
            eng=Engine(conn,c,m)
            time.sleep(2*bad)
        update()
    update()
    details=f"{target['start']}~{cursor()} · 기준 {tip} · 잔여 {tip-cursor()}"
    runner.log_result(runner.show_result(conn,c,h,target['head'],'ok' if cursor()==tip else 'partial','' if cursor()==tip else str(errs[-1]),details))
    conn.close()

if __name__=='__main__':
    if not (R/'targets.json').exists(): capture()
    chains=sys.argv[1:] or CORE+('xrp',)
    with ProcessPoolExecutor(len(chains)) as p: list(p.map(run,chains))
