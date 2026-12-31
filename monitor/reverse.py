"""Manual-only Track 3. No scheduler or network side effects at import time."""
from collections import Counter, defaultdict
from decimal import Decimal as D
import json
import os

from . import db, markets, signals
from .bridges import is_bridge
from .config import NA, ZERO, now, kst, pack, setting, units, fmt
from .engine import Engine, CEX, FUNDS
from .intel_store import KRW_LABEL, krw_min_score, priority
from .reverse_http import SlowHTTP, Paused, Unavailable
from .reverse_sources import DATASETS, public, plan, staged, acquire
from .scanner import integer, parse_logs
from .verify import TRANSFER, prove, uint

DAY=86400
TITLE='미귀속 상장/이벤트 의심'

def source_id(clusters,a):
    tag=clusters.get(a)
    return ('cluster',tag) if isinstance(tag,str) and tag.strip() else ('address',a)

def bulk_minimum(meta,minimum):
    """A resumed run may tighten but never relax the original foreign-only floor."""
    if meta.get('status')!='외화 전용':
        return minimum
    foreign=D(os.getenv('REVERSE_FOREIGN_MIN_USD') or '100000')
    if not foreign.is_finite() or foreign<=0:
        raise ValueError('REVERSE_FOREIGN_MIN_USD')
    return max(minimum,foreign,D(meta.get('min_usd','0')))

def find_pairs(logs,prior,meta,clusters,min_usd,blocked=()):
    """All comparisons are exact in token base units. Rows are [height, log, tx, from, to, raw, time]."""
    scale=10**meta['decimals']
    min_usd=bulk_minimum(meta,min_usd)
    price=D(meta['price'])
    small=defaultdict(dict)
    tests=[]
    matches=[]
    for old,rows in ((True,prior),(False,logs)):
        for r in rows:
            n,idx,tx,a,b,v,ts=r
            if a==b or ZERO in (a,b) or a in blocked or b in blocked:
                continue
            raw=int(v)
            if raw<=0 or raw>int(meta['supply_raw']):
                continue
            pair=source_id(clusters,a),b
            if scale<=raw<=scale*1000:
                small[pair][tx,idx]=r
                if not old:
                    tests.append(r)
            elif not old and pair in small and raw*price>=min_usd*scale:
                need=(-raw)%(10000*scale)
                if not scale<=need<=scale*1000:
                    continue
                for test in sorted(small[pair].values(),key=lambda x:(x[0],x[1]),reverse=True):
                    if (int(test[5])==need and test[2]!=tx and (test[0],test[1])<(n,idx)
                        and (not ts or not test[6] or ts-test[6]<=30*DAY)):
                        matches.append((test,r))
                        break
    return tests,matches

def receiver_ok(c,b,code,nonce,blocked):
    return code=='0x' and 0<=nonce<=5 and b not in blocked and not is_bridge(c,b)

def sender_reason(before,bulk,supply,decimals,price,official=False,safe=False):
    if official:
        return '등록 배포자·재단·MM'
    if safe:
        return '멀티시그 인터페이스 확인'
    if supply>0 and bulk*10000>=supply:
        return '공급량 0.01% 이상'
    if before*D(price)>=100000*10**decimals:
        return '전송 직전 계약별 보유액 10만 USD 이상'
    return ''

def multisig(rpc,a,n):
    ops=[('eth_call',[{'to':a,'data':x},hex(n)])for x in ('0xa0e67e2b','0xe75235b8')]
    try:
        owners,threshold=rpc.batch(ops,allow_error=True)
        buf=bytes.fromhex(owners[2:])
        size=int.from_bytes(buf[32:64],'big')
        return (int.from_bytes(buf[:32],'big')==32 and len(buf)>=64+32*size
                and 2<=uint(threshold)<=size)
    except (ValueError,RuntimeError,TypeError):
        return False

def evidence(rpc,c,t,r,meta):
    n,idx,tx,a,b,v,_=r
    receipt,head=rpc.batch([('eth_getTransactionReceipt',[tx]),('eth_getBlockByNumber',[hex(n),False])])
    if (receipt['blockHash']!=head['hash'] or integer(head['number'])!=n or integer(receipt['status'])!=1
        or receipt['transactionHash'].lower()!=tx):
        raise Unavailable('수신 거래 영수증 불일치')
    event=next((e for e in parse_logs(receipt['logs'])[0] if
                (e['token'],e['tx'],e['idx'],e['src'],e['dst'],e['raw'])==(t,tx,idx,a,b,v)),None)
    if event is None:
        raise Unavailable('실제 Transfer 미일치')
    # Use the entire contract's block, including same-block test/main and unrelated net changes.
    logs=rpc.call('eth_getLogs',[dict(address=t,topics=[TRANSFER],fromBlock=hex(n),toBlock=hex(n))])
    if any(l['blockHash']!=head['hash'] for l in logs):
        raise Unavailable('블록 로그 해시 불일치')
    parsed,net=parse_logs(logs)
    if not any(e['tx']==tx and e['idx']==idx for e in parsed):
        raise Unavailable('블록 로그 미확인')
    prove(rpc,event,n,net)
    if '응답 미확인' in event.get('invalid','') and any(NA in pair for pair in event.get('balances',{}).values()):
        raise Unavailable('과거 잔액 미확인')
    if not event.get('verified') or event['asset']!=meta['asset'] or event['decimals']!=meta['decimals']:
        return None
    if net[t,b]<=0 or net[t,a]>=0:
        return None
    event.update(ts=integer(head['timestamp']),block=n)
    if receipt.get('transactionIndex') is not None:
        event['tx_index']=integer(receipt['transactionIndex'])
    return event

def validate(rpc,m,meta,w,test,bulk,blocked,min_usd):
    c,t=meta['chain'],meta['token']
    n,_,_,a,b,raw,_=bulk
    foreign=meta.get('status')=='외화 전용'
    if foreign and (meta['asset'].upper() not in m.foreign_only or meta.get('intel_score',-1)<krw_min_score()):
        return None,'외화 전용 마켓 또는 우선 점수 변경'
    min_usd=bulk_minimum(meta,min_usd)
    if (any(x in blocked or is_bridge(c,x) for x in (a,b,test[3]))
            or signals.exclude(m,c,t,meta['asset'],meta['name'],allow_foreign=foreign)):
        return None,'거래소·라우터·제외 대상'
    heights=sorted({n,w['hi']})
    calls=[(method,[b,hex(h)])for h in heights for method in ('eth_getCode','eth_getTransactionCount')]
    profile=rpc.batch(calls)
    if not all(receiver_ok(c,b,code,integer(num),blocked) for code,num in zip(profile[::2],profile[1::2])):
        return None,'수신자 활동·계약'
    main=evidence(rpc,c,t,bulk,meta)
    tiny=evidence(rpc,c,t,test,meta)
    if not main or not tiny:
        return None,'블록 순변동 불일치'
    if (not w['since']<=main['ts']<=w['ts'] or not 0<=main['ts']-tiny['ts']<=30*DAY):
        return None,'시각 범위'
    official=a in m.custom.get('official',{}).get(c+':'+t,[])
    sender=sender_reason(int(main['balances'][a][0]),int(raw),int(main['supply_raw']),
                         main['decimals'],meta['price'],official)
    if not sender and multisig(rpc,a,n):
        sender='멀티시그 인터페이스 확인'
    if not sender:
        return None,'송신자 근거 부족'
    # Reprice at decision time by exact contract and reject a fresh identity or price mismatch.
    main.update(alpha=meta['alpha'])
    m.decorate(rpc.http,c,main,allow_foreign=foreign)
    if main.get('dex_error'):
        raise Unavailable('DEX 재검증 실패')
    if (main.get('identity_diff') or D(main.get('usd','0'))<min_usd
            or D(main.get('volume','0'))<=0 or D(main.get('liquidity','0'))<=0):
        return None,'시장성 재대조'
    total=fmt(D(tiny['amount'])+D(main['amount']))
    if foreign:
        main.update(status='외화 전용',watch_reason=KRW_LABEL,intel_score=meta['intel_score'],min_usd=fmt(min_usd))
    main.update(test=tiny['amount'],test_tx=tiny['tx'],test_sender=tiny['src'],test_ts=tiny['ts'],
                test_block=tiny['block'],test_balances=tiny['balances'],sum=total,sender_basis=sender,
                nonce=integer(profile[-1]),code=False,bulk=main['amount'],amount=total,
                bulk_usd=main['usd'],usd=fmt(D(total)*D(main['price'])),
                krw=format(D(total)*D(main['price'])*m.rate,'.2f') if m.rate else NA)
    return main,'검증 완료'

def register(eng,e):
    """Called inside the same transaction that commits the token checkpoint."""
    c,a,t=eng.c,e['dst'],e['token']
    # The same log may have an earlier T1/T2 alert. Never join a watch to that other record.
    event=dict(e,idx='t3-'+str(e['idx']),log_index=e['idx'])
    key=eng.key(event)
    created=eng.db.execute("""INSERT OR IGNORE INTO reverse_watch
        VALUES(?,?,?,?,?,?,?,'watching',NULL)""",(c,a,t,e['ts'],e['block'],e['idx'],key)).rowcount
    if not created:
        return 0
    path=e['src']+' → '+a
    eng.height=e['block']
    foreign=e.get('status')=='외화 전용'
    title=KRW_LABEL if foreign else TITLE
    eng.add(a,'reverse_watch',0,e['ts'],'T3 · '+KRW_LABEL if foreign else 'T3 · 미귀속',path)
    eng.db.execute('INSERT OR IGNORE INTO watched_tokens VALUES(?,?,?,?,?,?)',(c,a,t,0,path,e['ts']))
    eng.tokens.setdefault((a,t),dict(hop=0,path=path,ts=e['ts']))
    eng.path(event,'T3',title,0,path)
    grade='HIGH' if e['alpha']=='등록' and signals.has_market(e) else 'WATCH'
    reason=f"{e['test']} + {e['bulk']} = {e['sum']} · {e['sender_basis']} · 업비트 연결 미확인"
    if foreign:
        reason=KRW_LABEL+' · '+reason
    eng.alert(event,'T3',grade,title,a,0,path,reason)
    return 1

def process_token(conn,run,meta,w,m,rpc,min_usd):
    c,t=meta['chain'],meta['token']
    data=sorted(staged(conn,run,c,t,w))
    sources={x[0]:x[1] for x in conn.execute(
        'SELECT source,sum(hi-lo+1) FROM reverse_pages WHERE run=? AND chain=? AND token=? GROUP BY source',
        (run,c,t))}
    prior=conn.execute("""SELECT block,idx,tx,src,dst,raw,ts FROM reverse_tests
        WHERE chain=? AND token=? AND ts>=?""",(c,t,w['since']-30*DAY))
    blocked=CEX|set(m.custom.get('excluded',[]))|{ZERO}
    if meta.get('pair'):
        blocked.add(meta['pair'].lower())
    blocked.update(a for a,roles in db.wallets(conn,c).items() if roles.keys()&FUNDS)
    tests,matched=find_pairs(data,prior,meta,m.custom.get('clusters',{}),min_usd,blocked)
    reasons=Counter()
    valid=[]
    for small,big in matched:
        event,why=validate(rpc,m,meta,w,small,big,blocked,min_usd)
        reasons[why]+=1
        if event:
            valid.append(event)
    with conn:
        # When a public log lacks a timestamp, use the page cutoff only for eviction.
        # Actual block times are always re-read for the final 30-day check.
        conn.executemany('INSERT OR IGNORE INTO reverse_tests VALUES(?,?,?,?,?,?,?,?,?)',
            ((c,t,a,b,raw,h,i,tx,ts or w['ts'])for h,i,tx,a,b,raw,ts in tests))
        eng=Engine(conn,c,m) if valid else None
        hits=sum(register(eng,e) for e in valid)
        proof=dict(meta,sources=sources,from_block=w['lo'],to_block=w['hi'])
        conn.execute("""UPDATE reverse_items SET status='done',logs=?,tests=?,pairs=?,hits=?,note=?,info=?
            WHERE run=? AND chain=? AND token=?""",
            (len(data),len(tests),len(matched),hits,pack(reasons),pack(proof),run,c,t))
        conn.execute('DELETE FROM reverse_pages WHERE run=? AND chain=? AND token=?',(run,c,t))
    return hits

def execute(conn,hours=None,limit=None,resume=False,http=None):
    h=http or SlowHTTP()
    prior=Counter()
    if resume:
        row=conn.execute('SELECT * FROM reverse_runs ORDER BY id DESC LIMIT 1').fetchone()
        if row is None:
            raise ValueError('이어받을 조사 없음')
        if row['status']=='done':
            print('최근 역방향 조사 완료 · 중복 실행 생략')
            return 0
        if (hours is not None and hours!=row['hours']) or (limit is not None and limit!=row['cap']):
            raise ValueError('이전 시간창·개수와 다름')
        run,started,hours,limit=row['id'],row['started'],row['hours'],row['cap']
        info=json.loads(row['plan']) if row['plan'] else None
        prior.update(json.loads(row['stats']))
        # Early checkpoints counted JSON-RPC errors in the public request bucket as well.
        prior['rpc']=prior['requests']-sum(prior[k] for k in ('feed','dex','sqd','alchemy'))
        minimum=D(row['min_usd'])
    else:
        hours=hours or 24
        limit=limit or setting('REVERSE_MAX_TOKENS',100,1,2000)
        minimum=D(os.getenv('MIN_REVERSE_USD') or '30000')
        if not minimum.is_finite() or minimum<=0:
            raise ValueError('MIN_REVERSE_USD')
        started=now()
        info=None
        with conn:
            run=conn.execute("""INSERT INTO reverse_runs(started,updated,status,hours,cap,min_usd,stats)
                VALUES(?,?,'running',?,?,?,'{}')""",(started,started,hours,limit,str(minimum))).lastrowid
            conn.execute('DELETE FROM reverse_tests WHERE ts<?',(started-(30*24+hours)*3600,))
    def save(status='running'):
        counts=prior+h.stats
        with conn:
            conn.execute('UPDATE reverse_runs SET updated=?,status=?,stats=? WHERE id=?',
                         (now(),status,pack(counts),run))
            done=conn.execute("SELECT count(*) FROM reverse_items WHERE run=? AND status='done'",(run,)).fetchone()[0]
            db.progress(conn,'evm','T3',done,len(info['tokens']) if info else limit,counts['failures'],
                        f"{status} · 429 {counts['429']} · {counts['cu']:,} CU")
    h.hook=save
    h.previous=prior.copy()
    try:
        print(f'T3 #{run} · {kst(started)} KST · {hours}시간 · 상한 {limit}개 / {h.cap:,} CU',flush=True)
        m,errors=markets.refresh(conn,h,True)
        if errors or not m.ready or not m.alpha_ok or not m.rate:
            raise Unavailable('기준 목록 미확인')
        rpcs={c:public(c,h) for c in DATASETS}
        if info is None:
            info=plan(h,m,rpcs,started,hours,limit,priority(conn))
            if not info['tokens']:
                raise Unavailable('검증된 시장이 없음')
            for item in info['tokens']:
                item['min_usd']=fmt(bulk_minimum(item,minimum))
            with conn:
                conn.execute('UPDATE reverse_runs SET plan=? WHERE id=?',(pack(info),run))
                conn.executemany('INSERT INTO reverse_items(run,chain,token,symbol,rank,info) VALUES(?,?,?,?,?,?)',
                    [(run,x['chain'],x['token'],x['asset'],i,pack(x)) for i,x in enumerate(info['tokens'],1)])
        save()
        todo=defaultdict(list)
        for item in conn.execute("SELECT info FROM reverse_items WHERE run=? AND status!='done' ORDER BY rank",(run,)):
            job=json.loads(item['info'])
            todo[job['chain']].append(job)
        total=len(info['tokens'])
        done=total-sum(map(len,todo.values()))
        # Finish smaller networks before a long BSC backfill, without changing the selection rank.
        for c,jobs in sorted(todo.items(),key=lambda group:len(group[1])):
            w=info['windows'][c]
            acquire(conn,run,c,[x['token'] for x in jobs],w,h,rpcs[c])
            if now()-started>900:
                m,errors=markets.refresh(conn,h)
                if errors or not m.ready or not m.alpha_ok or not m.rate:
                    raise Unavailable('검증 시점 시장 기준 미확인')
            for item in jobs:
                hits=process_token(conn,run,item,w,m,rpcs[c],minimum)
                done+=1
                save()
                print(f"[{done} / {total}] {c} {item['asset']} · 429 {h.stats['429']+prior['429']}건 · 누적 추정 {h.stats['cu']+prior['cu']:,} CU · 등록 {hits}",flush=True)
        save('done')
        print('완료',pack(prior+h.stats),flush=True)
        return 0
    except (KeyboardInterrupt,Paused,RuntimeError,ValueError,KeyError,TypeError,IndexError,ArithmeticError) as ex:
        save('paused')
        reason='사용자 중단' if isinstance(ex,KeyboardInterrupt) else str(ex) if isinstance(ex,(Paused,Unavailable)) else type(ex).__name__
        print('저장 후 정지 ·',reason,'· --reverse-scan --resume',pack(prior+h.stats),flush=True)
        return 130 if isinstance(ex,KeyboardInterrupt) else 2
    finally:
        h.close()
