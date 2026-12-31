"""Bounded parallel polling, independent chain checkpoints and background rotations."""
import concurrent.futures as cf
from collections import Counter
import os
import signal
import threading
import time
from . import db, markets, notify, other
from .chains import EVM, OTHER
from .config import CORE, now, kst, setting
from .engine import Engine
from .guards import index_controls,review_baselines
from .inventory import alpha_step, holdings_step
from .providers import HTTP, RPC, alchemy_inventory
from .scanner import evm_range, other_range

NATIVE=('solana','tron','xrp')
INDEX=('eth','avax','linea','op','arb','base','pol','world')
NET={**{c:s['net'] for c,s in EVM.items()},**OTHER}


def _bsc_index():
    return bool(os.getenv('BSCSCAN_API_KEY') or os.getenv('ETHERSCAN_API_KEY') or alchemy_inventory('bsc'))


def register(conn,m):
    known=set(NET.values())
    names=dict(m.networks)
    with conn:
        for c,net in NET.items():
            conn.execute("""INSERT INTO chains(chain,net,name,status,ts) VALUES(?,?,?,'pending',?)
                ON CONFLICT(chain) DO UPDATE SET name=excluded.name,net=excluded.net""",
                (c,net,names.get(net,net),now()))
        for net in names.keys()-known:
            conn.execute("""INSERT OR REPLACE INTO chains(chain,net,name,status,ts,details)
                VALUES(?,?,?,'unsupported',?,'신규 네트워크 · 어댑터 미등록')""",
                ('upbit_'+net.lower(),net,names[net],now()))


def reason(exc):
    if type(exc) is RuntimeError:
        return str(exc)[:210]
    if os.getenv('MONITOR_DEBUG')=='1':
        import traceback
        traceback.print_exc()
    return type(exc).__name__


def show_result(conn,c,http,head,status,err,details):
    # Later polls replace the live status, but must not hide the last intentional gap.
    gap=db.get(conn,'restart_gap:'+c)
    if gap:
        details=' · '.join(filter(None,(details,gap)))
    with conn:
        conn.execute("""UPDATE chains SET ts=?,head=coalesce(?,head),status=?,
              requests=requests+?,failures=failures+?,error=?,details=? WHERE chain=?""",
              (now(),head,status,http.requests,http.failures,err,details,c))
    cursor=conn.execute('SELECT cursor FROM chains WHERE chain=?',(c,)).fetchone()[0]
    return (c,status,head,cursor,http.requests,http.failures,http.waits,err,details)


def scan_chain(path,c,m,initial,batch,aux=True,from_latest=False):
    conn=db.connect(path,initialize=False)
    http=HTTP()
    head=None
    details=''
    status='ok'
    err=''
    try:
        if c in other.STATUS_ONLY and not os.getenv(c.upper()+'_RPC_URL'):
            result=show_result(conn,c,http,None,'unsupported','','공식 상태만 · 독립 공개 조회처 미확인')
            conn.close()
            return result
        rpc=RPC(c,http) if c in EVM else None
        head=int(rpc.call('eth_blockNumber',[]),16) if rpc else other.height(c,http)
        if not head:
            raise RuntimeError('높이 미확인')
        if not rpc and c not in NATIVE:
            result=show_result(conn,c,http,head,'height','','QuarkChain 샤드 0 높이만' if c=='qkc' else '독립 높이만 조회 · 거래 어댑터 미제공')
            conn.close()
            return result
        confirm=setting(c.upper()+'_CONFIRM',EVM[c]['confirm'] if rpc else 0,0,512)
        tip=head-confirm
        old=conn.execute('SELECT cursor FROM chains WHERE chain=?',(c,)).fetchone()[0]
        if old is None:
            start=db.get(conn,'start:'+c)
            if start is None:
                start=max(1,tip-initial+1)
                with conn:
                    db.put(conn,'start:'+c,start)
        else:
            start=old+1
        if not m.ready:
            raise RuntimeError('업비트 기준 목록 미확인 · 체크포인트 유지')
        if tip<start-1:
            raise RuntimeError('RPC 높이가 체크포인트보다 낮음')
        eng=Engine(conn,c,m)
        latest=max(1,tip-initial+1)
        if from_latest and latest>start:
            gap=f'재시작 미조사 {start}~{latest-1} ({latest-start}블록) · {kst()} KST'
            # Commit the gap and the predecessor together. The normal block
            # writer still requires every subsequent block to be consecutive.
            with conn:
                changed=conn.execute('UPDATE chains SET cursor=?,details=? WHERE chain=? AND cursor IS ?',
                                     (latest-1,gap,c,old))
                if not changed.rowcount:
                    raise RuntimeError('재시작 중 체크포인트 변경 · 이동 중단')
                db.put(conn,'restart_gap:'+c,gap)
            start=latest
        end=min(tip,start+batch-1)
        if start<=end:
            if rpc:
                evm_range(rpc,eng,start,end)
            else:
                other_range(http,eng,start,end)
        details=(f'{start}~{end} · ' if end>=start else '새 블록 없음 · ')+f'확정 대기 {confirm} · 잔여 {tip-end}'
        if eng.c in EVM and any('cross_hot' in roles for roles in eng.w.values()):
            details+=' · 타 체인 동일 주소 대조'
        if aux and (c in INDEX+('bsc',) or (rpc and (os.getenv('ETHERSCAN_API_KEY') or alchemy_inventory(c)))):
            try:
                review_baselines(rpc,eng,tip)
                if c=='bsc':
                    alpha_step(rpc,eng,tip)
                    if _bsc_index():
                        holdings_step(rpc,eng,tip)
                else:
                    holdings_step(rpc,eng,tip)
            except Exception as exc:
                status,err='partial','추가 잔액 검사 '+reason(exc)
        if end<tip:
            status='partial'
    except Exception as exc:
        status,err='error',reason(exc)
    try:
        return show_result(conn,c,http,head,status,err,details)
    finally:
        conn.close()


def inventory_worker(path,c,m):
    conn=db.connect(path,initialize=False)
    http=HTTP()
    error=''
    try:
        r=conn.execute('SELECT cursor,head FROM chains WHERE chain=?',(c,)).fetchone()
        if not r or r['cursor'] is None or not m.ready:
            return
        rpc=RPC(c,http)
        eng=Engine(conn,c,m)
        h=r['cursor']
        if c=='bsc':
            alpha_step(rpc,eng,h)
            if _bsc_index() and not db.get(conn,'bsc_index',ttl=30):
                holdings_step(rpc,eng,h)
                with conn:
                    db.put(conn,'bsc_index',True)
        else:
            holdings_step(rpc,eng,h)
    except Exception as exc:
        error=reason(exc)
    finally:
        with conn:
            conn.execute("""UPDATE chains SET requests=requests+?,failures=failures+? WHERE chain=?""",
                         (http.requests,http.failures,c))
            if error:
                conn.execute("""UPDATE chains SET status=CASE WHEN status='ok' THEN 'partial' ELSE status END,
                   error=? WHERE chain=?""",('잔액 검사 '+error,c))
        conn.close()
    return error


def refresh(conn,force=False):
    h=HTTP()
    m,errors=markets.refresh(conn,h,force)
    register(conn,m)
    with conn:
        db.progress(conn,'upbit','reference',len(markets.FEEDS)-len(errors),len(markets.FEEDS),len(errors),
                    ' / '.join(errors) or f'마켓 기호 {len(m.markets)} · 네트워크 {len(m.networks)}')
    if force or errors:
        print(kst(),'기준 목록',len(m.markets),len(m.networks),'호출',h.requests,'오류',errors,flush=True)
    return m


def log_result(r):
    c,status,head,cursor,requests,errors,waits,err,details=r
    print(f'{c:14} {status:12} head={head} cursor={cursor} http={requests} fail={errors} wait={waits} {details} {err}',flush=True)


def once(path,conn,chains,initial,batch,from_latest=False):
    index_controls(conn)
    m=refresh(conn,True)
    results=[]
    with cf.ThreadPoolExecutor(setting('WORKERS',6,1,16)) as pool:
        jobs=[pool.submit(scan_chain,path,c,m,initial,batch,from_latest=from_latest) for c in chains]
        for job in cf.as_completed(jobs):
            r=job.result()
            results.append(r)
            log_result(r)
            notify.flush(conn)
    print(kst(),'체인',dict(Counter(r[1] for r in results)),
          'HTTP',sum(r[4] for r in results),'실패',sum(r[5] for r in results),
          '속도 제한 대기',sum(r[6] for r in results),flush=True)
    print('경보 누계',dict(conn.execute('SELECT grade,count(*) FROM alerts GROUP BY grade')),
          '발굴 지갑',conn.execute("SELECT count(*) FROM wallets WHERE role IN ('relay','gas_receiver') AND active=1").fetchone()[0])
    for r in conn.execute('SELECT * FROM jobs ORDER BY chain,task'):
        print(r['chain'],r['task'],f"{r['cursor']}/{r['total']}",'미확인',r['errors'],r['info'])
    return int(not m.ready or not any(r[1] not in ('error','unsupported') for r in results))


def daemon(path,conn,chains,initial,batch,from_latest=False):
    stop=threading.Event()
    for sig in (signal.SIGTERM,signal.SIGINT):
        signal.signal(sig,lambda *_:stop.set())
    index_controls(conn)
    m=refresh(conn,True)
    due={c:0 for c in chains}
    # Remember reference readiness at submission, even if a refresh finishes
    # before the job. Consume the option once per chain on its first usable head.
    pending_latest=dict.fromkeys(chains,False) if from_latest else {}
    aux={c:0 for c in chains if c in INDEX+('bsc',) or alchemy_inventory(c)}
    running={}
    update=time.monotonic()+60
    def refresh_thread():
        db2=db.connect(path,initialize=False)
        try:
            return refresh(db2)
        finally:
            db2.close()
    # Dedicated queues prevent a slow explorer or height-only provider from starving hot chains.
    with cf.ThreadPoolExecutor(setting('WORKERS',6,1,16)) as high, cf.ThreadPoolExecutor(4) as low, \
            cf.ThreadPoolExecutor(3) as bg:
        while not stop.is_set():
            t=time.monotonic()
            for key,f in list(running.items()):
                if not f.done():
                    continue
                del running[key]
                try:
                    r=f.result()
                    if key=='reference':
                        m=r
                    elif key.startswith('inventory/'):
                        c=key.split('/')[1]
                        aux[c]=t+(120 if r else (2 if c=='bsc' else 15))
                    else:
                        if pending_latest.get(key) and r[2]:
                            del pending_latest[key]
                        log_result(r)
                        target=EVM.get(key,{}).get('interval',{'solana':1,'xrp':4,'tron':3}.get(key,300))
                        if r[1]=='error':
                            due[key]=t+max(15,target)
                        elif r[3] is not None and r[2]-r[3]>EVM.get(key,{}).get('confirm',0)+1:
                            due[key]=t+.15
                        else:
                            due[key]=min(t+target,max(t+.2,due[key]+target))
                except Exception as exc:
                    print(kst(),key,reason(exc),flush=True)
            if t>=update and 'reference' not in running:
                running['reference']=bg.submit(refresh_thread)
                update=t+60
            for c in chains:
                if due[c]<=t and c not in running:
                    p=high if c in CORE+NATIVE else low
                    if c in pending_latest:
                        pending_latest[c]=m.ready
                    running[c]=p.submit(scan_chain,path,c,m,initial,batch,aux=False,
                                        from_latest=pending_latest.get(c,False))
                    due[c]=t
                if c in aux and aux[c]<=t and 'inventory/'+c not in running:
                    running['inventory/'+c]=bg.submit(inventory_worker,path,c,m)
                    aux[c]=t+30
            notify.flush(conn)
            stop.wait(.5)
        for f in running.values():
            f.cancel()
    return 0
