"""Manual T4 orchestration. No scheduler, webhook, signer or order functionality."""
from collections import defaultdict

from . import signals
from . import intel_circulation as cir
from . import intel_exchanges as ex
from . import intel_governance as gov
from .config import NA, kst, setting, pack
from .intel_http import HTTP
from .intel_store import Store, min_score, publish, priority
from .reverse_sources import DATASETS

MODULES = ('circulation','governance','exchanges')


def score_rows(store,rows):
    for row in rows:
        # A Safe token may share its ticker with another project or another chain.
        bonus = {src:n for (s,src,c,t),n in store.boost.items() if s==row['symbol']
                 and (not t or (c,t)==(row.get('chain'),row.get('token')))}
        row['bonus'] = bonus
        row['score'] = row['base_score']+sum(bonus.values())
    rows.sort(key=lambda x:(-x['score'],-x['base_score'],x['symbol']))


def validate(row,m):
    if row['status']!='미상장':
        return 'BTC·USDT 기상장'
    if not row['token']:
        return '계약 미확인'
    if row['chain'] not in DATASETS:
        return 'T3 지원 범위 밖'
    if row.get('identity')=='식별 보류':
        return '동일 기호 · 식별 보류'
    md = row.get('onchain',{})
    if (md.get('asset','').upper()!=row['symbol'] or not isinstance(md.get('decimals'),int)
            or md['decimals']>77 or not int(md.get('supply_raw') or 0)):
        return '계약 정보 미확인 또는 불일치'
    why = signals.exclude(m,row['chain'],row['token'],row['symbol'],md.get('name',''))
    if why:
        return why
    if row.get('identity')=='단일 기호 · 재검증 필요' and cir.norm(md.get('name',''))!=cir.norm(row['name']):
        return '명칭 미확인'
    if row['score']<min_score():
        return '점수 미달'
    return ''


def finalize(store,http,m,rows):
    score_rows(store,rows)
    by_chain = defaultdict(list)
    for x in rows:
        if x['token'] and x['chain'] in ex.PLATFORMS.values():
            by_chain[x['chain']].append(x)
    blocks = {}
    for c,group in by_chain.items():
        try:
            block,md = gov.evidence(http,c,[x['token'] for x in group])
            blocks[c] = block
            for x in group:
                x.update(onchain=md[x['token']],block=block)
        except (KeyError,ValueError,TypeError,RuntimeError,ArithmeticError):
            blocks[c] = NA
    store.stats.update(blocks=blocks,contracts=sum(map(len,by_chain.values())),min_score=min_score())
    for i,x in enumerate(rows,1):
        reason = validate(x,m)
        if not reason:
            x['dex'] = gov.quote(http,x['chain'],x['token'])
        venues = ' · '.join(ex.NAMES[k] for k in x['venues'])
        with store.conn:
            values = (store.run,store.started,i,'T4',x['chain'],x['symbol'],x['name'],x['status'],
                      venues,x['base_score'],x['score'],x['token'],int(not reason),reason or 'T3 우선 재검증',pack(x))
            store.conn.execute('INSERT INTO intel_watchlist_rank VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                               tuple(map(store.safe,values)))
    store.stats.update(watch=len(rows),unlisted=sum(x['status']=='미상장' for x in rows),
                       priority=sum(not validate(x,m) for x in rows))


def execute(conn,modules=MODULES):
    http = HTTP()
    store = Store(conn,modules)
    print('T4',store.run,kst(store.started),'KST',','.join(modules),flush=True)
    try:
        full = 'exchanges' in modules
        watch = full or 'circulation' in modules
        feeds,m,names = ex.collect(store,http,full,watch)
        rows = ex.rank(feeds,m,names,setting('INTEL_WATCH_SIZE',120,100,150)) if watch else []
        print('T4 거래소 기준',len(m.markets),'종 · 관찰',len(rows),'종',flush=True)
        if rows:
            cir.catalog(store,http,rows)
        if 'circulation' in modules:
            cir.watch(store,http,rows)
            cir.xangle(store,http,rows)
            cir.profiles(store,http,rows)
            cir.github(store,http,rows)
        if 'governance' in modules:
            known = {x['space']:x['symbol'] for x in rows if x.get('space')}
            gov.proposals(store,http,m,known)
            print('T4 Snapshot',store.stats['proposals']['examined'],'건',flush=True)
            gov.safes(store,http,m)
        if rows:
            finalize(store,http,m,rows)
        store.finish(http)
    except (Exception,KeyboardInterrupt) as err:
        store.stats['error'] = type(err).__name__
        store.finish(http,'incomplete')
        raise
    publish(conn)
    print('T4 완료',pack(http.stats()),'· T3 우선 계약',len(priority(conn)),flush=True)
    return 0 if m.ready else 2
