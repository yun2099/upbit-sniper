"""Resumable wallet × token rotation. Baseline never impersonates a new Transfer."""
from .guards import dust_controls
from . import db
from .config import EVM_ADDR, NA, now, pack, setting
from .engine import DIRECT
from .providers import token_page
from .verify import batch_balances, prove


def watchlist(engine):
    def rank(a):
        roles=engine.roles(a)
        return (0 if 'event' in roles else 1 if roles & {'gas_receiver','relay'} else 2,a)
    return sorted((a for a in engine.w if engine.roles(a)&(DIRECT|{'relay'})),key=rank)


def apply(rpc,eng,n,pairs,values,task):
    """RPC baseline is sparse. Never infer zero when an index or subcall fails."""
    if len(pairs)!=len(values):
        raise RuntimeError('잔액 응답 수 불일치')
    if pairs and all(x is None for x in values):
        raise RuntimeError('모든 하위 호출 실패')
    checks=[]
    updates=[]
    blocked=0
    for (a,t),raw in zip(pairs,values):
        if raw is None:
            blocked+=1
            continue
        last=eng.db.execute('SELECT * FROM balances WHERE chain=? AND address=? AND token=?',
                            (eng.c,a,t)).fetchone()
        if not raw and not last:
            continue
        if last and (last['block']>=n or int(last['raw'])==raw):
            continue
        updates.append((eng.c,a,t,str(raw),n))
        if not raw or (last and raw<=int(last['raw'])):
            continue
        # A block log already generated a precise alert for the same position.
        if eng.db.execute("""SELECT 1 FROM paths WHERE chain=? AND token=? AND dst=?
                              AND block>=? AND kind!='잔액 관측'""",
                          (eng.c,t,a,last['block'] if last else 0)).fetchone():
            continue
        e=dict(ts=now(),tx=NA,idx=f'{task}-{a}-{t}-{n}',src='',dst=a,token=t,
               snapshot=True,raw=str(raw),old_raw=last['raw'] if last else NA,amount=NA)
        prove(rpc,e,n)
        eng.m.decorate(rpc.http,eng.c,e)
        dust_controls(rpc,eng,e,n)
        e['reviewed']=True
        checks.append(e)
    if checks:
        eng.process(checks,n,now(),checkpoint=False)
    with eng.db:
        eng.db.executemany('INSERT OR REPLACE INTO balances VALUES(?,?,?,?,?)',updates)
    return blocked


def alpha_step(rpc,eng,n,budget=None):
    """Pin the address and token vectors for a pass so edits cannot shift a live cursor."""
    conn=eng.db
    task='alpha'
    state=db.get(conn,'alpha_pass')
    if not state:
        addrs=watchlist(eng)
        tokens=sorted(t for (c,t),item in eng.m.alpha.items() if c=='bsc' and
                      not eng.m.exclude(c,t,item.get('symbol',''),item.get('name','')))
        if not tokens or not addrs:
            raise RuntimeError('Alpha 검사 목록 미확인')
        state=dict(addresses=addrs,tokens=tokens,pos=0,failed=0,start=now())
        with conn:
            db.put(conn,'alpha_pass',state)
    addrs,tokens=state['addresses'],state['tokens']
    size=len(tokens)
    total=len(addrs)*size
    step=setting('MC_SIZE',180,1,500)
    for _ in range(budget if budget is not None else setting('MC_BATCHES',4,1,20000)):
        pos=state['pos']
        pairs=[(addrs[i//size],tokens[i%size]) for i in range(pos,min(total,pos+step))]
        results=batch_balances(rpc,pairs,n)
        state['failed']+=apply(rpc,eng,n,pairs,results,task)
        state['pos']+=len(pairs)
        with conn:
            db.progress(conn,'bsc',task,state['pos'],total,state['failed'],
                        f"Alpha {size}종 × {len(addrs)}곳 · #{n} · 실패는 0에서 제외")
            db.put(conn,'alpha_pass',state if state['pos']<total else None)
        if state['pos']==total:
            break


def holdings_step(rpc,eng,n):
    c=eng.c
    conn=eng.db
    key='inventory:'+c
    state=db.get(conn,key) or dict(addresses=watchlist(eng),pos=0,page={},failed=0)
    if not state['addresses']:
        return
    size=len(state['addresses'])
    addr=state['addresses'][state['pos']]
    try:
        tokens,page=token_page(rpc.http,c,addr,state['page'])
        tokens={t.lower() for t in tokens if t and EVM_ADDR.fullmatch(t)}
        # Refresh already-known positions even when removed from an indexer's positive list.
        tokens.update(x[0] for x in conn.execute(
            "SELECT token FROM balances WHERE chain=? AND address=? AND raw!='0'",(c,addr)))
        pairs=[(addr,t) for t in sorted(tokens)]
        for i in range(0,len(pairs),100):
            chunk=pairs[i:i+100]
            state['failed']+=apply(rpc,eng,n,chunk,batch_balances(rpc,chunk,n),'index')
        state['page']=page
        if not page:
            state['pos']+=1
        info=f'보유 목록 대조 #{n} · 최근 {len(tokens)}종'
    except (ValueError,RuntimeError,TypeError,KeyError) as exc:
        state['failed']+=1
        info='보유 목록 미확인 · '+(str(exc)[:100] if isinstance(exc,RuntimeError) else type(exc).__name__)
        try:
            info+=' · RPC 대체 '+partial_inventory(rpc,eng,n,addr)
        except (RuntimeError,TypeError,KeyError,ValueError):
            info+=' · RPC 보유 목록 대체 미완료'
        # Never infer zero for unknown tokens. Retry full inventory on next rotation.
        state['pos']+=1
        state['page']={}
        with conn:
            db.put(conn,key+':failed:'+addr,info)
        raise
    finally:
        if 'info' in locals():
            with conn:
                db.progress(conn,c,'index',state['pos'],size,state['failed'],info)
                db.put(conn,key,state if state['pos']<size else None)


def partial_inventory(rpc,eng,n,addr):
    """Only for failed indexers: probe Alpha, earlier observations and a recent topic window."""
    from .verify import TRANSFER
    c=eng.c
    hints={t for (chain,t),item in eng.m.alpha.items() if chain==c}
    hints.update(eng.m.custom.get('probe',{}).get(c,[]))
    hints.update(r[0] for r in eng.db.execute('SELECT token FROM balances WHERE chain=? AND address=?',(c,addr)))
    hints.update(r[0] for r in eng.db.execute("""SELECT DISTINCT token FROM paths WHERE chain=?
                       AND token!='' AND (src=? OR dst=?)""",(c,addr,addr)))
    address_topic='0x'+addr[2:].zfill(64)
    scanned=0
    for width in (128,8):
        try:
            v=rpc.call('eth_getLogs',[dict(fromBlock=hex(max(1,n-width+1)),toBlock=hex(n),
                          topics=[TRANSFER,None,address_topic])])
            if isinstance(v,list):
                hints.update(x['address'].lower() for x in v if len(x['topics'])==3)
                scanned=width
                break
        except RuntimeError:
            continue
    pairs=[(addr,t) for t in sorted(hints) if EVM_ADDR.fullmatch(t)]
    failed=0
    for i in range(0,len(pairs),100):
        part=pairs[i:i+100]
        failed+=apply(rpc,eng,n,part,batch_balances(rpc,part,n),'fallback')
    return f'최근 로그 {scanned}블록 · 후보 계약 {len(pairs)}종 · 하위 실패 {failed}'
