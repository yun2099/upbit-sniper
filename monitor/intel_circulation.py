"""Match public project metadata before polling supply routes, disclosures or repositories."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from hashlib import sha256
import json
import re
from urllib.parse import quote
from .config import EVM_ADDR, ZERO, NA, kst, setting
from .intel_exchanges import PLATFORMS, Page, symbol
from .intel_governance import timestamp
from .intel_http import UNKNOWN, domain
from .intel_store import text

GECKO = 'https://api.coingecko.com/api/v3/coins/'
REPO = re.compile(r'https://github\.com/([a-zA-Z0-9_-]+/[a-zA-Z0-9_.-]+)/?')
WORDS = re.compile(r'(?<![a-z0-9])(?:ko(?:[-_]kr)?|kr|korea[n]?|white[ -]?paper|circulat(?:ion|ing)|upbit|daxa)(?![a-z0-9])|업비트|한국어|백서|유통량|닥사',re.I)
ROUTES = ('circulation.','/circulation','/api/circulating-supply','/api/supply')


def norm(value):
    return re.sub(r'[^a-z0-9]','',value.lower())


def match(row,options):
    alpha = set(map(tuple,row['contracts']))
    candidates = []
    for coin in options:
        if not re.fullmatch('[a-z0-9._-]+',coin.get('id','')):
            continue
        pairs = {(PLATFORMS[p],a.lower()) for p,a in (coin.get('platforms') or {}).items()
                 if p in PLATFORMS and EVM_ADDR.fullmatch(a or '') and a.lower()!=ZERO}
        if alpha and any(c==ch and t!=token for c,t in pairs for ch,token in alpha if (c,t) not in alpha):
            continue
        name = norm(coin.get('name') or '')
        same = name and name in [norm(x) for x in row['names']]
        quality = 3 if pairs & alpha else 2 if same else 1 if len(options)==1 and not row['names'] else 0
        if quality:
            candidates.append((quality,coin,pairs))
    if not candidates:
        row['identity'] = 'Alpha 계약' if len(alpha)==1 and not options else '식별 보류'
        return
    top = max(v[0] for v in candidates)
    best = [v for v in candidates if v[0]==top]
    if len(best)!=1:
        row['identity'] = '식별 보류'
        return
    _,coin,pairs = best[0]
    row.update(gecko=coin['id'],name=text(coin['name']),identity={1:'단일 기호 · 재검증 필요',2:'이름 일치',3:'계약 일치'}[top])
    choices = (pairs & alpha) or alpha or pairs
    if choices:
        order = list(PLATFORMS.values())
        c,t = min(choices,key=lambda x:(order.index(x[0]) if x[0] in order else 100,x))
        row.update(chain=c,token=t)


def catalog(store,http,rows):
    r = http.fetch('coingecko.list',GECKO+'list?include_platform=true')
    v = r.json()
    by_symbol = defaultdict(list)
    if isinstance(v,list):
        for item in v:
            if isinstance(item,dict):
                by_symbol[symbol(item.get('symbol'))].append(item)
    for row in rows:
        match(row,by_symbol[row['symbol']])
    store.snap('coingecko.list','',{x['symbol']:x.get('gecko') for x in rows},r.code,
               '' if by_symbol else r.note or UNKNOWN)


def website(url):
    if isinstance(url,str) and url.startswith('http://'):
        url = 'https://'+url[7:]
    h = domain(url) if isinstance(url,str) else ''
    if h.removeprefix('www.') in ('github.com','x.com','t.me','twitter.com','discord.gg','medium.com','linktr.ee',
                                 'docs.google.com','t.co','facebook.com','notion.site','coinmarketcap.com'):
        return ''
    return h


def metadata(http,row):
    coin = row['gecko']
    r = http.fetch('coingecko.detail',GECKO+coin+
                   '?localization=false&tickers=false&market_data=false&community_data=false&developer_data=false')
    data = r.json()
    if not isinstance(data,dict) or data.get('id')!=coin or symbol(data.get('symbol'))!=row['symbol']:
        return r.code,r.note or UNKNOWN,{}
    links = data.get('links') or {}
    host = next((website(u) for u in links.get('homepage') or [] if website(u)), '')
    repos = []
    for u in (links.get('repos_url') or {}).get('github') or []:
        found = REPO.fullmatch(u or '')
        if found and '..' not in found[1]:
            repos.append(found[1].removesuffix('.git'))
    snapshot = re.search(r'^https://snapshot\.(?:org|box)/(?:#/|/#/|@/)?([\w.-]+)',links.get('snapshot_url') or '')
    return r.code,'',dict(host=host,repos=sorted(set(repos)),space=snapshot[1] if snapshot else '')


def supply_payload(raw):
    """A soft 404, landing page or generic success envelope is not a supply endpoint."""
    try:
        value = json.loads(raw)
    except (ValueError,RecursionError):
        return False
    def numeric(n):
        return not isinstance(n,bool) and bool(re.fullmatch(r'\d{1,80}(?:\.\d+)?(?:[Ee][+-]?\d+)?',str(n)))
    def valid(v,level=0):
        if level>4:
            return False
        if numeric(v):
            return True
        if isinstance(v,dict):
            return any((norm(k) in ('circulation','circulatingsupply','supply','totalsupply','circulatingsupplyamount') and numeric(x))
                       or (k in ('result','data') and valid(x,level+1)) for k,x in v.items())
        return False
    return valid(value)


def supply_diff(old,current):
    if old is not None and current['code']==200 and current['supply']:
        if old['code']==404:
            return '유통량 API 개통'
        if old['code']==200 and not old['supply']:
            return '유통량 응답 확인'
        if old['code']==200 and old['digest']!=current['digest']:
            return '유통량 응답 변경'
    if old and old['code']==200 and old['supply'] and current['code']==404:
        return '유통량 API 중단'
    return ''


def routes(http,h):
    out = []
    for path in ROUTES:
        url = 'https://'+('circulation.'+h.removeprefix('www.') if path.endswith('.') else h+path)
        r = http.fetch('circulation',url,project=True,size=1_500_000)
        parsed = not r.note and supply_payload(r.body)
        item = dict(code=r.code,supply=bool(parsed),digest=sha256(r.body).hexdigest() if r.body else '')
        note = '404' if r.code==404 else r.note or ('유통량 확인' if parsed else '유통량 형식 미확인')
        out.append((path,item,note))
    return out


def bulk_links(store,http,rows):
    # Independent, public metadata only. No mirroring of restricted HTTP responses.
    r = http.fetch('defillama','https://api.llama.fi/protocols',size=20_000_000)
    protocols = r.json()
    llama = defaultdict(set)
    for x in protocols if isinstance(protocols,list) else []:
        if x.get('gecko_id') and website(x.get('url')):
            llama[(x['gecko_id'],symbol(x.get('symbol')))].add(website(x['url']))
    store.snap('defillama','',{'projects':len(llama)},r.code,'' if llama else r.note or UNKNOWN)
    r = http.fetch('coinpaprika.list','https://api.coinpaprika.com/v1/coins')
    coins = r.json()
    paprika = defaultdict(list)
    for x in coins if isinstance(coins,list) else []:
        if x.get('is_active') and x.get('rank') and re.fullmatch(r'[a-z0-9._-]+',x.get('id','')):
            paprika[symbol(x.get('symbol'))].append((norm(x['name']),x['id']))
    store.snap('coinpaprika.list','',{'symbols':len(paprika)},r.code,'' if paprika else r.note or UNKNOWN)
    for row in rows:
        s = row['symbol']
        names = {norm(x) for x in row['names']+[row['name']] if x and x!=NA}
        hits = {cid for name,cid in paprika.get(s,[]) if name and name in names}
        if len(hits)==1:
            row['paprika'] = hits.pop()
        hosts = llama.get((row.get('gecko'),s),set())
        if len(hosts)==1:
            row['llama'] = next(iter(hosts))


def paprika_links(http,row):
    r = http.fetch('coinpaprika.detail','https://api.coinpaprika.com/v1/coins/'+row['paprika'])
    v = r.json()
    if not isinstance(v,dict) or v.get('id')!=row['paprika'] or symbol(v.get('symbol'))!=row['symbol']:
        return r.code,r.note or UNKNOWN,{}
    links = v.get('links') or {}
    host = next((website(u) for u in links.get('website') or [] if website(u)), '')
    repos = []
    for u in links.get('source_code') or []:
        hit = REPO.fullmatch(u or '')
        if hit and '..' not in hit[1]:
            repos.append(hit[1].removesuffix('.git'))
    return r.code,'',dict(host=host,repos=sorted(set(repos)),provider='CoinPaprika')


def watch(store,http,rows):
    def save(row,output):
        for path,item,note in output:
            s = row['symbol']
            key = s+'|'+row['host']+'|'+path
            old,stamp = store.previous('circulation',key)
            valid = item['code']==404 or bool(item['digest'])
            store.snap('circulation',key,item,item['code'],note,valid,stamp)
            kind = supply_diff(old,item) if valid else ''
            if kind:
                new = kind=='유통량 API 개통'
                store.event('circulation','circulation',kind,s,grade='WATCH' if new else 'INFO',
                            score=15 if new else 0,reason=row['host']+' · '+path,
                            status=row['status'],detail={'이전':old,'현재':item,'기준 KST':kst(stamp)})
    # Only network tasks run on workers. SQLite writes stay on the CLI thread.
    bulk_links(store,http,rows)
    futures = {}
    left = setting('INTEL_GECKO_LIMIT',10,1,150)
    with ThreadPoolExecutor(max_workers=4) as pool:
        for i,row in enumerate(rows,1):
            data,ts = store.previous('metadata',row['symbol'])
            code,note = 200,''
            if not (data and data.get('host') and data.get('gecko')==row.get('gecko')
                    and store.started-data.get('captured',ts)<7*86400):
                code,note,data = 0,'동일 프로젝트 미확인',{}
                if row.get('paprika'):
                    code,note,data = paprika_links(http,row)
                if not data.get('host') and row.get('llama'):
                    data.update(host=row['llama'],provider='DeFiLlama')
                    code,note = 200,''
                if not data.get('host') and row.get('gecko') and left:
                    code,note,data = metadata(http,row)
                    data['provider']='CoinGecko'
                    left-=1
                elif not data.get('host') and not left and row.get('gecko') and code in (0,200):
                    note = '메타데이터 예산/미확인'
                data['gecko'] = row.get('gecko')
                data['captured'] = store.started
            elif ts:
                data.setdefault('captured',ts)
            row.update(data)
            store.snap('metadata',row['symbol'],data,code,note or ('' if data.get('host') else '도메인 미확인'),
                       previous=ts if ts and store.started-ts<7*86400 else None)
            if row.get('host'):
                futures[pool.submit(routes,http,row['host'])] = row
            if i%10==0:
                print('T4 공개 메타데이터',i,'/',len(rows),flush=True)
            for task in list(futures):
                if task.done():
                    save(futures.pop(task),task.result())
        for task in as_completed(futures):
            save(futures[task],task.result())


def xangle(store,http,rows):
    pages = [('profile','/assets/project-list'),('disclosure','/announcement/list')]
    for kind,path in pages:
        r = http.fetch('xangle','https://xangle.io'+path)
        links = {}
        if not r.note:
            page = Page(r.body)
            for href,title in page.links:
                href = href.removeprefix('https://xangle.io')
                if not re.fullmatch(r'/(?:assets/(?:project|detail)|project|announcement/(?:detail|view)|disclosure)/[\w./-]+',href):
                    continue
                links[href] = text(title)
        old,stamp = store.previous('xangle',kind)
        matches = {}
        for row in rows:
            s = row['symbol']
            for href,title in links.items():
                if (re.search(r'(?<![\w])'+re.escape(s)+r'(?![\w])',title) or
                        (len(row['name'])>=4 and row['name'].casefold() in title.casefold())):
                    key = s+'|'+href
                    matches[key] = title
                    if old is not None and old.get(key)!=title:
                        store.event('circulation','Xangle','프로필 변경' if kind=='profile' else '공시 변경',
                                    s,grade='WATCH',score=10,status=row['status'],reason=title,
                                    reference='https://xangle.io'+href)
        store.snap('xangle',kind,matches,r.code,'' if links else r.note or '공개 항목 미확인',bool(links),stamp)


def github(store,http,rows):
    since = store.started-14*86400
    date = datetime.fromtimestamp(since,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    budget = setting('INTEL_GITHUB_LIMIT',240 if http.gh else 48,1,1000)
    repos = {}
    for row in rows:
        for repo in row.get('repos',[]):
            repos.setdefault(repo,row['symbol'])
    stats = dict(repos=len(repos),attempted=0,commits=0,releases=0,files=0,hits=0,requests=0,limited=0)
    def get(repo,sub):
        if stats['requests']>=budget or 'api.github.com' in http.stop:
            return None,'할당량 보류/미확인',0
        stats['requests'] += 1
        r = http.fetch('github','https://api.github.com/repos/'+repo+'/'+sub)
        v = r.json()
        return v,r.note or (UNKNOWN if v is None else ''),r.code
    # Rotate the first repo across runs so a keyless budget cannot starve the tail forever.
    pool = list(repos)
    start = (store.run-1)*max(1,budget//3)%max(1,len(pool))
    for repo in pool[start:]+pool[:start]:
        s = repos[repo]
        if stats['requests']>=budget or 'api.github.com' in http.stop:
            store.snap('github',repo,{},0,'할당량 보류/미확인')
            continue
        stats['attempted'] += 1
        old,stamp = store.previous('github',repo)
        hits = {}
        def signal(key,kind,word,ts,ref):
            hits[key] = word
            if not old or key not in old:
                stats['hits'] += 1
                store.event('circulation','GitHub',kind,s,ts=ts,grade='WATCH',score=8,
                            reason=repo+' · '+word,reference='https://github.com/'+repo+'/'+ref,
                            identity=repo+':'+key)
        commits,note,code = get(repo,'commits?since='+quote(date)+'&per_page=100')
        if not isinstance(commits,list):
            store.snap('github',repo,{},code,note or UNKNOWN)
            continue
        releases,rnote,_ = get(repo,'releases?per_page=50')
        for x in releases if isinstance(releases,list) else []:
            ts = timestamp(x.get('published_at'))
            if not ts or not since<=ts<=store.started or x.get('draft'):
                continue
            stats['releases'] += 1
            tag = str(x.get('tag_name') or '')
            word = WORDS.search(' '.join([tag,x.get('name') or '',x.get('body') or '']))
            if word:
                ref = 'releases/tag/'+tag if re.fullmatch(r'[\w.-]+',tag) else 'releases'
                signal('rel-'+str(x['id']),'관련 릴리스',word[0],ts,ref)
        for i,x in enumerate(commits):
            sha = str(x.get('sha') or '')
            t = x.get('commit',{})
            ts = timestamp((t.get('committer') or {}).get('date'))
            if not ts or not since<=ts<=store.started or not re.fullmatch('[a-f0-9]{40}',sha):
                continue
            stats['commits'] += 1
            word = WORDS.search(t.get('message') or '')
            if word:
                signal(sha,'관련 커밋',word[0],ts,'commit/'+sha)
            if i>=2 and not word:
                stats['limited'] += 1
                continue
            detail,err,_ = get(repo,'commits/'+sha)
            if err or not isinstance(detail,dict):
                stats['limited'] += 1
                continue
            for entry in detail.get('files',[]):
                stats['files'] += 1
                path = text(entry.get('filename'))
                if WORDS.search(path) and entry.get('status')!='removed':
                    signal('doc-'+sha,'관련 문서',path,ts,'commit/'+sha)
                    break
        store.snap('github',repo,hits,code,rnote or ('커밋 페이지 상한' if len(commits)==100 else ''),True,stamp)
    store.stats['github'] = stats


def profiles(store,http,rows):
    """Xangle public per-symbol pages have stable titles even when the index is client-rendered."""
    counts = defaultdict(int)
    for row in rows:
        s = row['symbol']
        url = 'https://xangle.io/assets/'+quote(s,safe='')
        r = http.fetch('xangle.profile',url,size=3_000_000)
        page = Page(r.body)
        title = re.search(r'<title[^>]*>([^<]{1,160})<',r.body.decode('utf8','replace'),re.I)
        confirmed = bool(title and '('+s+')' in title[1].upper() and '프로필' in page.plain)
        links = {text(label):website(href) for href,label in page.links if website(href) and label in
                 ('기술문서','소스코드','공식 블로그','백서','공식 웹사이트')}
        news = {href:text(label) for href,label in page.links if
                re.fullmatch(r'/(?:disclosure|announcement|insight)/(?:detail/)?[\w.-]+',href)}
        data = dict(present=confirmed,title=text(title[1]) if confirmed else '',links=links,news=news)
        old,stamp = store.previous('xangle.profile',s)
        note = '공개 프로필' if confirmed else '404' if r.code==404 else r.note or '프로필 미확인'
        counts[note]+=1
        store.snap('xangle.profile',s,data,r.code,note,confirmed or r.code==404,stamp)
        if confirmed and old is not None and old!=data:
            kind = '프로필 신규' if not old['present'] else '공시·소식 변경' if news!=old.get('news') else '프로필 변경'
            store.event('circulation','Xangle',kind,s,grade='WATCH',score=10,status=row.get('status',''),
                        reason=data['title'],reference=url,detail={'기준 KST':kst(stamp),'공개 소식':news})
    store.stats['xangle_profiles'] = dict(counts)
