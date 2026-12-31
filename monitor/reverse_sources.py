"""Track 3 public feeds, frozen time windows and per-chain Transfer page acquisition."""
from collections import defaultdict
from datetime import datetime
from decimal import Decimal as D
import json
import re
import zlib

from . import markets, signals
from .chains import EVM
from .config import EVM_ADDR, NA, ZERO, pack
from .intel_store import krw_min_score
from .providers import RPC
from .reverse_http import Unavailable
from .scanner import integer
from .verify import TRANSFER, token_meta

DATASETS={'eth':'ethereum-mainnet','bsc':'binance-mainnet','base':'base-mainnet',
          'arb':'arbitrum-one','op':'optimism-mainnet','pol':'polygon-mainnet'}
HASH=re.compile(r'0x[0-9a-f]{64}')
# Keyless public mainnet endpoints. No custom URLs or account credentials are forwarded.
# Ranges are starting sizes, not claims about each provider's maximum.
BSC_LOGS=(
    ('nodeflare','https://rpc.nodeflare.app/bnb/public',750),
    ('nownodes','https://public-bsc.nownodes.io',750),
    ('fastnode','https://public-bsc-mainnet.fastnode.io',750),
    ('zan','https://api.zan.top/bsc-mainnet',750),
    ('pocket','https://bsc.api.pocket.network',750),
    ('sentio','https://bsc.rpc.sentio.xyz',750),
    ('backrun','https://bsc.backrun.io',750),
    ('blockrazor','https://bsc.blockrazor.xyz',750),
    ('1rpc','https://1rpc.io/bnb',50),
)

def public(c,http):
    rpc=RPC(c,http)
    # Only the explicit Transfers fallback may spend CUs.
    rpc.urls=list(EVM[c]['urls'])
    if c in ('arb','pol','base','op'):
        rpc.urls=rpc.urls[1:]+rpc.urls[:1]
    return rpc

def chunks(xs,n):
    for i in range(0,len(xs),n):
        yield xs[i:i+n]

def block(rpc,n):
    row=rpc.call('eth_getBlockByNumber',[hex(n),False])
    if integer(row['number'])!=n or not HASH.fullmatch(row['hash']):
        raise Unavailable('헤더 불일치')
    return integer(row['timestamp']),row['hash']

def bounds(rpc,stamp,hours):
    tip=integer(rpc.call('eth_blockNumber',[]))-EVM[rpc.c]['confirm']
    latest,tiphash=block(rpc,tip)
    # Estimate by the chain's current cadence, then check the actual boundary.
    distance={'bsc':.45,'eth':12,'arb':.25,'op':2,'base':.2,'pol':1.5}[rpc.c]
    def at_or_before(target,top,ts):
        if ts<=target:
            return top
        right,t1=top,ts
        lo=max(1,top-int((ts-target)/distance)-5)
        t0,_=block(rpc,lo)
        while t0>target and lo>1:
            lo=max(1,top-2*(top-lo))
            t0,_=block(rpc,lo)
        if t0>target:
            return 0
        while lo+1<right:
            p=lo+max(1,min(right-lo-1,(target-t0)*(right-lo)//(t1-t0)))
            t,_=block(rpc,p)
            if t<=target:
                lo,t0=p,t
            else:
                right,t1=p,t
        return lo
    hi=at_or_before(stamp,tip,latest)
    t,hh=block(rpc,hi) if hi!=tip else (latest,tiphash)
    lo=at_or_before(stamp-hours*3600-1,hi,t)+1
    if not 0<lo<=hi or stamp-t>900:
        raise Unavailable('기준 블록 지연')
    return dict(lo=lo,hi=hi,ts=t,hash=hh,since=stamp-hours*3600)

def shortlist(m,priority=()):
    wanted={k:dict(v,manual=False) for k,v in m.alpha.items() if k[0] in DATASETS}
    for r in m.custom.get('reverse',[]):
        c=r['chain']
        t=r['token'].lower()
        if c not in DATASETS or not EVM_ADDR.fullmatch(t):
            raise ValueError('수동 관찰 계약 형식')
        item=wanted.setdefault((c,t),dict(r))
        item['manual']=True
    # Only a matching T4 contract may admit a listed BTC/USDT symbol. Ignore
    # status/score fields supplied by Alpha or the local manual watch list.
    for item in wanted.values():
        item.update(status='미상장',intel_score=0)
    for row in priority:
        c,t=row['chain'],row['token'].lower()
        if c not in DATASETS or not EVM_ADDR.fullmatch(t):
            continue
        status=row.get('status','미상장')
        if status=='외화 전용':
            if row['score']<krw_min_score() or row['symbol'].upper() not in m.foreign_only:
                continue
        elif status!='미상장':
            continue
        item=wanted.setdefault((c,t),dict(row,manual=False))
        if row['symbol'].upper()==item.get('symbol','').upper():
            item.update(intel_score=row['score'],status=status)
    for (c,t),r in wanted.items():
        sym=r.get('symbol','')
        if t!=ZERO and not signals.exclude(m,c,t,sym,r.get('name') or '',allow_foreign=r['status']=='외화 전용'):
            yield c,t,r

def prices(http,c,tokens):
    # The v1 multi-token endpoint may truncate the pair list. Query unmatched addresses separately.
    out={}
    def part(tt):
        pairs=http.request('https://api.dexscreener.com/tokens/v1/'+markets.DEX[c]+'/'+','.join(tt))
        if not isinstance(pairs,list):
            raise Unavailable('DEX 응답 형식')
        missing=[]
        for t in tt:
            q=markets.dex(c,t,pairs,None,'1')
            if not q:
                missing.append(t)
                continue
            base=next(p['baseToken'] for p in pairs if p.get('pairAddress')==q['pair']
                      and p.get('chainId')==markets.DEX[c] and p['baseToken']['address'].lower()==t)
            q['dex_symbol']=markets.clean(base['symbol'])
            out[t]=q
        if missing and len(pairs)>=30 and len(tt)>1:
            for g in chunks(missing,max(1,len(tt)//2)):
                part(g)
    for tt in chunks(tokens,25):
        part(tt)
    return out

def plan(http,m,rpcs,started,hours,limit,priority=()):
    groups=defaultdict(dict)
    for c,t,r in shortlist(m,priority):
        groups[c][t]=r
    available=[]
    windows={}
    rejected=defaultdict(int)
    for c in sorted(groups):
        candidates=groups[c]
        quotes=prices(http,c,sorted(candidates))
        priced={t:q for t,q in quotes.items() if all(D(q.get(k,'0'))>0 for k in ('price','liquidity','volume'))}
        rejected['no_quote']+=len(candidates)-len(priced)
        if not priced:
            continue
        rpc=rpcs[c]
        w=windows[c]=bounds(rpc,started,hours)
        md=token_meta(rpc,sorted(priced),w['hi'])
        for t,q in priced.items():
            data=md[t]
            r=candidates[t]
            symbol=data['asset']
            if (not symbol or symbol.upper()!=r['symbol'].upper() or symbol.upper()!=q['dex_symbol'].upper()
                    or data['decimals'] is None or data['decimals']>77 or not int(data['supply_raw'] or 0)
                    or signals.exclude(m,c,t,symbol,data['name'],allow_foreign=r['status']=='외화 전용')):
                rejected['contract']+=1
                continue
            item=dict(data,chain=c,token=t,manual=r['manual'],intel_score=r['intel_score'],
                      status=r['status'],alpha='등록' if (c,t) in m.alpha else '미등록',**q)
            m.check_identity(c,item)
            if item.get('identity_diff'):
                rejected['identity']+=1
                continue
            item['name']=markets.clean(item['name'])
            available.append(item)
        print('선별',c,len(candidates),'개 · DEX 양수',len(priced),'개',flush=True)
    # Priority applies only after the same market, contract and identity gates.
    available.sort(key=lambda x:(-x['intel_score'],-D(x['liquidity'])*D(x['volume']),not x['manual'],x['chain'],x['token']))
    return dict(windows=windows,eligible=len(available),considered=sum(map(len,groups.values())),
                rejected=dict(rejected),tokens=available[:limit])

def log_row(x,contracts,lo,hi,stamp=None,n=None):
    topics=x['topics']
    if len(topics)!=3 or len(x['data'])!=66:
        return None
    token=x['address'].lower()
    tx=x['transactionHash'].lower()
    n=integer(x['blockNumber']) if n is None else n
    if (x.get('removed') or token not in contracts or not lo<=n<=hi or topics[0]!=TRANSFER
            or not all(HASH.fullmatch(v) for v in topics) or not HASH.fullmatch(tx)):
        raise Unavailable('로그 범위 불일치')
    raw=integer(x['data'])
    if not raw:
        return None
    return (token,n,integer(x['logIndex']),tx,'0x'+topics[1][-40:],'0x'+topics[2][-40:],str(raw),stamp)

def sqd(http,c,tt,lo,hi):
    payload=dict(type='evm',fromBlock=lo,toBlock=hi,
        fields={'block':{'number':True,'timestamp':True,'hash':True},
                'log':{k:True for k in ('address','topics','data','logIndex','transactionHash')}},
        logs=[{'topic0':[TRANSFER],'address':tt}])
    doc=http.request('https://portal.sqd.dev/datasets/'+DATASETS[c]+'/stream',payload,
                     timeout=35,ndjson=True,tries=2)
    if not doc:
        raise Unavailable('SQD 빈 페이지')
    contracts=set(tt)
    result=[]
    last=lo-1
    for b in doc:
        n=b['header']['number']
        if not last<n<=hi:
            raise Unavailable('SQD 페이지 순서')
        last=n
        for x in b.get('logs',[]):
            row=log_row(x,contracts,lo,hi,b['header']['timestamp'],n)
            if row:
                result.append(row)
    return last,result

def transfers(http,c,tt,lo,hi):
    args=dict(fromBlock=hex(lo),toBlock=hex(hi),contractAddresses=tt,category=['erc20'],
              maxCount='0x3e8',order='asc',withMetadata=True,excludeZeroValue=True)
    result=[]
    seen=set()
    while True:
        doc=http.transfers(c,args)
        for x in doc['transfers']:
            src,dst=(x['from'] or ZERO).lower(),(x['to'] or ZERO).lower()
            t=x['rawContract']['address'].lower()
            b=integer(x['blockNum'])
            tx=x['hash'].lower()
            idx=integer(x['uniqueId'].rsplit(':',1)[1])
            raw=integer(x['rawContract']['value'])
            if (t not in tt or not lo<=b<=hi or not HASH.fullmatch(tx) or idx<0
                    or not EVM_ADDR.fullmatch(src) or not EVM_ADDR.fullmatch(dst)):
                raise Unavailable('Transfers 범위 불일치')
            ts=int(datetime.fromisoformat(x['metadata']['blockTimestamp'].replace('Z','+00:00')).timestamp())
            if raw>0:
                result.append((t,b,idx,tx,src,dst,str(raw),ts))
        page=doc.get('pageKey')
        if not page:
            return result
        if page in seen:
            raise Unavailable('Transfers 페이지 반복')
        seen.add(page)
        args['pageKey']=page

def rpc_logs(rpc,tt,lo,hi):
    result=rpc.call('eth_getLogs',[dict(address=tt,topics=[TRANSFER],fromBlock=hex(lo),toBlock=hex(hi))])
    if not isinstance(result,list) or len(result)>=10000:
        raise Unavailable('공개 RPC 페이지 한도')
    contracts=set(tt)
    rows=[r for x in result if (r:=log_row(x,contracts,lo,hi))]
    if len({(r[1],r[2]) for r in rows})!=len(rows):
        raise Unavailable('중복 로그 순번')
    return rows

def reference(conn,run,tt):
    """Sample completed pages before trusting another public archive. Never persist a URL."""
    first=conn.execute("""SELECT lo,hi FROM reverse_pages WHERE run=? AND chain='bsc'
                          AND source='alchemy' AND token=? ORDER BY lo LIMIT 1""",(run,tt[0])).fetchone()
    if not first:
        return None
    lo,hi=first
    remaining=set(tt)
    expected=set()
    rows=conn.execute("""SELECT token,body FROM reverse_pages WHERE run=? AND chain='bsc' AND
                         source='alchemy' AND lo=? AND hi=?""",(run,lo,hi))
    for t,body in rows:
        if t in remaining:
            remaining.remove(t)
            if body:
                expected.update((t,*r[:-1]) for r in json.loads(zlib.decompress(body)))
    return None if remaining else (lo,hi,expected)

def archives(conn,run,tt,http):
    sample=reference(conn,run,tt)
    for name,url,width in BSC_LOGS:
        disabled='disabled_'+name
        if http.previous[disabled] or http.stats[disabled]:
            continue
        node=public('bsc',http)
        node.urls=[url]
        try:
            check=http.request(url,node.body('eth_chainId',[]),tries=1)
            if integer(check['result'])!=56:
                raise Unavailable('네트워크 불일치')
            node.good.add(url)
            if sample:
                start,stop,expected=sample
                stop=min(stop,start+width-1)
                old={r for r in expected if r[1]<=stop}
                new={r[:-1] for r in rpc_logs(node,tt,start,stop)}
                if old!=new:
                    raise Unavailable('대조 불일치')
                print('BSC 표본 일치',name,len(new),'건',flush=True)
            yield name,node,width
        except (RuntimeError,ValueError,TypeError,KeyError,IndexError):
            pass
        http.stats[disabled]=1
        print('BSC 조회처 중지',name,flush=True)

def acquire(conn,run,c,tokens,window,http,rpc):
    """Stage contiguous pages atomically, including zero-hit tokens. No remote pagination keys on disk."""
    groups=defaultdict(list)
    for t in tokens:
        last=conn.execute('SELECT max(hi) FROM reverse_pages WHERE run=? AND chain=? AND token=?',
                          (run,c,t)).fetchone()[0]
        groups[(last+1) if last else window['lo']].append(t)
    hi=window['hi']
    if block(rpc,hi)[1]!=window['hash']:
        raise Unavailable('기준 해시 불일치')
    for lo,tt in groups.items():
        width={'eth':4000,'bsc':750,'base':5000,'arb':5000,'pol':3000,'op':5000}[c]
        page=0
        # A resumed investigation already exhausted these fallbacks. Do not hammer them again.
        use_sqd='portal.sqd.dev' not in http.disabled
        use_logs=c=='bsc' or not http.key
        log_rpc=rpc if c!='bsc' else None
        ceiling=width
        if c=='bsc':
            providers=archives(conn,run,tt,http)
        page_width=1200 if c=='bsc' else 30000
        if lo<=hi:
            print(f'수집 {c} · 계약 {len(tt)}개 · {lo:,}~{hi:,}',flush=True)
        while lo<=hi:
            stop=min(hi,lo+width-1)
            rows=None
            if use_sqd:
                try:
                    end,rows=sqd(http,c,tt,lo,min(hi,lo+11999))
                    method='sqd'
                except (RuntimeError,ValueError,TypeError,IndexError,KeyError):
                    use_sqd=False
            if rows is None and use_logs:
                if c=='bsc' and log_rpc is None:
                    choice=next(providers,None)
                    if choice is None:
                        use_logs=False
                        continue
                    origin,log_rpc,ceiling=choice
                    width=ceiling
                    stop=min(hi,lo+width-1)
                try:
                    rows=rpc_logs(log_rpc,tt,lo,stop)
                    method,end='rpc',stop
                except (RuntimeError,ValueError,TypeError,KeyError):
                    if c=='bsc':
                        host=log_rpc.urls[0].split('/')[2]
                        if host not in http.disabled and width>100:
                            width//=2
                        else:
                            log_rpc=None
                        continue
                    if width>1500:
                        width//=2
                        continue
                    use_logs=False
            if rows is None:
                # A failed/expired key replays this small window only. Never mix partial sources.
                end=min(hi,lo+page_width-1)
                rows=transfers(http,c,tt,lo,end)
                method='alchemy'
                if len(rows)<500:
                    page_width=min(60000,page_width*2)
                elif len(rows)>10000:
                    page_width=max(500,page_width//2)
            elif method=='rpc' and c=='bsc' and len(rows)<3000:
                width=min(ceiling,width*2)
            by=defaultdict(list)
            for t,*fields in rows:
                by[t].append(fields)
            with conn:
                conn.executemany('INSERT INTO reverse_pages VALUES(?,?,?,?,?,?,?)',
                   [(run,c,t,lo,end,method,zlib.compress(pack(by[t]).encode(),1) if t in by else b'') for t in tt])
            page+=1
            if http.hook:
                if c=='bsc' and method=='rpc':
                    http.stats['blocks_'+origin]+=end-lo+1
                http.hook()
            if page==1 or page%10==0 or end==hi:
                counts=http.previous+http.stats
                print(f"구간 {c} {end:,}/{hi:,} · {method} · 429 {counts['429']} · {counts['cu']:,} CU",flush=True)
            lo=end+1
        if c=='bsc' and log_rpc is not None and log_rpc.urls[0] not in rpc.urls:
            rpc.urls.insert(0,log_rpc.urls[0])

def staged(conn,run,c,t,w):
    lo=w['lo']
    for row in conn.execute('SELECT * FROM reverse_pages WHERE run=? AND chain=? AND token=? ORDER BY lo',
                            (run,c,t)):
        if lo!=row['lo']:
            raise Unavailable('저장된 페이지 불연속')
        lo=row['hi']+1
        if row['body']:
            yield from json.loads(zlib.decompress(row['body']))
    if lo!=w['hi']+1:
        raise Unavailable('미완료 페이지')
