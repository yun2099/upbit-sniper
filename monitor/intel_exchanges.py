"""Venue-specific public feeds. Markets, supported networks and asset status are distinct."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from html.parser import HTMLParser
import json
import re

from . import db, markets, signals
from .chains import EVM
from .config import EVM_ADDR, ZERO, NA, kst, now
from .intel_http import UNKNOWN
from .intel_store import text

WEIGHTS = {'bithumb':22,'coinone':18,'binance':14,'futures':12,'okx':10,'bybit':10,'alpha':8,'nonkrw':15}
NAMES = dict(bithumb='빗썸',coinone='코인원',binance='Binance 현물',futures='Binance 선물',
             okx='OKX',bybit='Bybit',alpha='Alpha',nonkrw='Upbit 외화')
FEEDS = {k:markets.FEEDS[k][0] for k in ('markets','networks','wallet','notice','alpha')}
FEEDS.update({
    'bithumb':'https://api.bithumb.com/v1/market/all?isDetails=false',
    'bithumb_wallet':'https://api.bithumb.com/public/assetsstatus/ALL',
    'coinone':'https://api.coinone.co.kr/public/v2/markets/KRW',
    'coinone_wallet':'https://api.coinone.co.kr/public/v2/currencies',
    'binance':'https://api.binance.com/api/v3/exchangeInfo?permissions=SPOT&showPermissionSets=false',
    'futures':'https://fapi.binance.com/fapi/v1/exchangeInfo',
    'okx':'https://www.okx.com/api/v5/public/instruments?instType=SPOT',
    'bybit':'https://api.bybit.com/v5/market/instruments-info?category=spot',
})
PAGES = {
    'Coinone VASP':'https://support.coinone.co.kr/support/solutions/articles/31000167814',
    'Bithumb VASP':'https://support.bithumb.com/hc/ko/articles/52814710561945',
    'VerifyVASP':'https://www.verifyvasp.com/en/alliance/',
    'Upbit VASP':'https://support.upbit.com/hc/ko/articles/5048002559897',
    'Bithumb 안내':'https://www.bithumb.com/react/info/fee/inout',
    'Coinone 안내':'https://coinone.co.kr/support/fee',
    'Binance 안내':'https://www.binance.com/en/fee/cryptoFee',
    'OKX 안내':'https://www.okx.com/status',
    'Bybit 안내':'https://www.bybit.com/en/announcement-info/deposit-withdraw',
}
CHAINS = {str(d['id']):c for c,d in EVM.items()}
SYMBOL = re.compile(r'[A-Z0-9][A-Z0-9._+-]{0,23}')
PLATFORMS = {'ethereum':'eth','binance-smart-chain':'bsc','base':'base','arbitrum-one':'arb',
             'optimistic-ethereum':'op','polygon-pos':'pol','avalanche':'avax','linea':'linea',
             'world-chain':'world','zksync':'zksync','klay-token':'kaia'}


def symbol(value):
    s = str(value or '').strip()
    return s.upper() if s.isascii() and SYMBOL.fullmatch(s.upper()) else ''


def normalize(source,v):
    if source in ('markets','bithumb'):
        return {x['market']:text(x.get('english_name')) for x in v if '-' in x['market']}
    if source in ('wallet','networks'):
        return {x['currency']+(':'+x['net_type'] if source=='networks' else ''):x['wallet_state'] for x in v}
    if source=='notice':
        return {str(x['id']):text(x['title']) for x in v['data']['notices']}
    if source=='alpha':
        return {x['symbol']+':'+str(x['chainId'])+':'+x['contractAddress']:text(x.get('name'))
                for x in v['data'] if x.get('contractAddress') and x.get('symbol')
                and not any(x.get(a) for a in ('offline','fullyDelisted','offsell'))}
    if source=='coinone':
        return {x['target_currency']:'KRW' for x in v['markets'] if str(x.get('trade_status',1))=='1'}
    if source in ('coinone_wallet','bithumb_wallet'):
        if source=='coinone_wallet':
            return {x['symbol']:str(x['deposit_status'])+'/'+str(x['withdraw_status']) for x in v['currencies']}
        return {s:str(x['deposit_status'])+'/'+str(x['withdrawal_status']) for s,x in v['data'].items()}
    if source in ('binance','futures'):
        return {x['baseAsset']:'active' for x in v['symbols'] if x['status']=='TRADING'
                and x.get('isSpotTradingAllowed',True) and x.get('underlyingType','COIN') not in ('STOCK','COMMODITY')}
    if source=='okx':
        return {x['baseCcy']:'active' for x in v['data'] if x['state']=='live'}
    if source=='bybit':
        if v['result'].get('nextPageCursor'):
            raise ValueError('truncated')
        return {x['baseCoin']:'active' for x in v['result']['list'] if x['status']=='Trading'}
    raise ValueError('unknown venue')


def bases(rows):
    return {symbol(x.split('-',1)[1]) for x in rows if '-' in x} - {''}


def nonkrw(rows):
    return {s:','.join(q for q in ('BTC','USDT') if q+'-'+s in rows)
            for s in bases(rows) if 'KRW-'+s not in rows and ('BTC-'+s in rows or 'USDT-'+s in rows)}


def changes(source,before,after):
    if before is None:
        return
    prior_symbols = bases(before) if source in ('markets','bithumb') else set()
    for key in sorted(before.keys() | after.keys()):
        a,b = before.get(key),after.get(key)
        if a==b:
            continue
        sym = key.split(':',1)[0]
        if source in ('markets','bithumb'):
            sym = sym.split('-',1)[-1]
        if b is None:
            kind = '목록 이탈'
        elif a is not None:
            kind = '상태 전환' if source.endswith('wallet') or source=='networks' else '정보 변경'
        elif source=='networks' or source.endswith('_networks'):
            kind = '신규 네트워크'
        elif source=='alpha':
            kind = 'Alpha 계약·체인 추가'
        elif source=='nonkrw':
            kind = '외화 전용 편입'
        elif source.endswith('wallet'):
            kind = '지갑 등록'
        elif source in ('markets','bithumb') and sym in prior_symbols:
            kind = '거래쌍 추가'
        else:
            kind = '신규 심볼'
        yield kind,symbol(sym),key,a,b


def record(store,source,data,listed,old=None,stamp=None):
    if old is None:
        old,stamp = store.previous(source)
    store.snap(source,'',data,previous=stamp)
    for kind,s,key,a,b in changes(source,old,data):
        status = ('기상장' if s in listed else '미상장') if listed and s else NA
        boost = 12 if status=='미상장' and kind=='신규 심볼' and source in ('coinone','bithumb') else 0
        store.event('exchange',source,kind,s,grade='WATCH' if boost else 'INFO',status=status,score=boost,
                    reason=f'{key} · {a if a is not None else "없음"} → {b if b is not None else "없음"}',
                    detail={'기준 KST':kst(stamp) if stamp else NA,'항목':key,'이전':a,'현재':b})


def cache_baseline(conn,k):
    row = conn.execute('SELECT ts,v FROM cache WHERE k=?',('feed:'+k,)).fetchone()
    if row and k in ('markets','wallet','networks','alpha'):
        try:
            v = json.loads(row['v'])
            data = normalize(k,{'data':v} if k=='alpha' else v)
            if data:
                return data,row['ts']
        except (TypeError,KeyError,ValueError,AttributeError):
            pass
    return None,None


class Page(HTMLParser):
    def __init__(self,body):
        super().__init__()
        self.hidden = 0
        self.words, self.links, self.rows = [], [], []
        self.href = None
        self.linktext = []
        self.cells = None
        self.feed(body.decode('utf8','replace'))
        self.plain = ' '.join(self.words)
    def handle_starttag(self,tag,attrs):
        if tag in ('script','style','noscript','svg'):
            self.hidden += 1
        if self.hidden:
            return
        if tag=='a':
            self.href = dict(attrs).get('href')
            self.linktext = []
        if tag=='tr':
            self.cells = []
        if tag=='td' and self.cells is not None:
            self.cells.append([])
        if tag=='img' and dict(attrs).get('alt'):
            self.handle_data(dict(attrs)['alt'])
    def handle_data(self,data):
        value = ' '.join(data.split())
        if value and not self.hidden:
            self.words.append(value)
            if self.href:
                self.linktext.append(value)
            if self.cells:
                self.cells[-1].append(value)
    def handle_endtag(self,tag):
        if tag in ('script','style','noscript','svg'):
            self.hidden = max(0,self.hidden-1)
        if tag=='a' and self.href:
            self.links.append((self.href,' '.join(self.linktext)))
            self.href = None
        if tag=='tr' and self.cells:
            self.rows.append([' '.join(c) for c in self.cells])
            self.cells = None


def networks(page):
    result = {}
    for row in page.rows:
        if len(row)<2:
            continue
        s = symbol((row[0].split() or [''])[0])
        net = row[1]
        if s and s not in ('CURRENCY','COIN','TOKEN','ASSET') and re.fullmatch(r'[a-zA-Z][A-Za-z0-9 .()_-]{1,45}',net) and not re.search(
                'normal|limited|suspend|withdraw|deposit|available|enabled|disabled|service',net,re.I):
            result[s+':'+net] = text(' / '.join(row[2:4])) or '지원'
    return result


def page_snapshot(store,source,response,listed):
    if response.note:
        store.snap(source,'',{},response.code,response.note)
        return
    page = Page(response.body)
    ver = source.endswith('VASP')
    data = networks(page) if not ver else {}
    if data:
        record(store,source.split()[0].lower()+'_networks',data,listed)
    body = page.plain
    if len(body)<80 or (ver and not re.search('VASP|트래블룰',body,re.I)) or (
            not ver and not data and not re.search('deposit|withdrawal|입출금|출금|입금',body,re.I)):
        store.snap(source,'',{},200,'본문 미확인')
        return
    digest = sha256(body.encode()).hexdigest()
    old,stamp = store.previous(source)
    scope = ('공개 안내 · 회원 명단 미확인' if ver and 'upbit' not in body.lower() else
             '가시 안내문' if ver else '공개 안내 · 네트워크 미확인' if not data else '공개 네트워크')
    store.snap(source,'',dict(hash=digest,length=len(body),networks=len(data)),200,scope,True,stamp)
    if old and digest!=old['hash']:
        store.event('exchange',source,'안내문 해시 변경',reason=scope+' · 실제 지원 변경 미확인',
                    detail={'이전':old['hash'],'현재':digest})


def collect(store,http,full,watch):
    # Governance-only still refreshes the mandatory Upbit exclusion set.
    sources = {k:u for k,u in FEEDS.items() if full or k in ('markets','networks','wallet','notice')
               or (watch and not k.endswith('_wallet'))}
    raw,feeds = {},{}
    def fetch(k):
        return http.fetch(k,sources[k])
    with ThreadPoolExecutor(max_workers=4) as pool:
        for k,r in zip(sources,pool.map(fetch,sources)):
            v = r.json()
            try:
                flat = normalize(k,v)
                if not flat:
                    raise ValueError('empty')
                if k=='markets' and not {'KRW-BTC','KRW-ETH'}<=flat.keys():
                    raise ValueError('incomplete')
                raw[k],feeds[k] = v,flat
            except (KeyError,TypeError,IndexError,AttributeError,ValueError):
                store.snap(k,'',{},r.code,r.note or UNKNOWN)
    listed = bases(feeds.get('markets',{}))
    if listed:
        feeds['nonkrw'] = nonkrw(feeds['markets'])
    for k,flat in feeds.items():
        if full and k!='notice':
            old,stamp = store.previous(k)
            if old is None:
                old,stamp = cache_baseline(store.conn,'markets' if k=='nonkrw' else k)
                if old is not None:
                    if k=='nonkrw':
                        old = nonkrw(old)
                    store.stats.setdefault('cache',{})[k] = kst(stamp)
            if old and len(old)>40 and len(flat)<len(old)*.65:
                store.snap(k,'',flat,200,'급감 · 비교 보류')
                continue
            record(store,k,flat,listed,old,stamp)
        else:
            store.snap('reference.'+k,'',flat)
    if full:
        public_networks(store,http,listed)
        with ThreadPoolExecutor(max_workers=3) as pool:
            for k,r in zip(PAGES,pool.map(lambda k:http.fetch(k,PAGES[k]),PAGES)):
                page_snapshot(store,k,r,listed)
    # Isolate T4 metadata from the live scanner's TTL, API credentials and delivery queue.
    m = markets.Markets(store.conn)
    m.markets = listed
    m.ready = bool(listed and feeds.get('wallet') and feeds.get('networks'))
    m.terms = {x['currency']:'지원 종료·에어드롭' for x in raw.get('wallet',[]) if
               x.get('wallet_state')=='withdraw_only' or re.search('거래지원 종료|에어드[롭랍]',x.get('message') or '')}
    m.terms.update(db.get(store.conn,'announced',{}))
    for title in feeds.get('notice',{}).values():
        if re.search('신규 거래지원|거래지원 종료|에어드[롭랍]',title):
            for s in re.findall(r'\(([A-Z0-9]{2,16})\)',title):
                m.terms[s]='공지'
    m.alpha = {}
    for x in raw.get('alpha',{}).get('data',[]):
        c = CHAINS.get(str(x['chainId']))
        t = (x.get('contractAddress') or '').lower()
        if c and EVM_ADDR.fullmatch(t):
            m.alpha[c,t]=x
    names = {x['symbol']:text(x.get('name')) for x in raw.get('coinone_wallet',{}).get('currencies',[])}
    store.stats['venues'] = {k:len(v) for k,v in feeds.items()}
    return feeds,m,names


def rank(feeds,m,names,cap=120):
    if not m.ready:
        return []
    options = defaultdict(set)
    known = defaultdict(set)
    alpha = defaultdict(set)
    for k in WEIGHTS:
        for key,value in feeds.get(k,{}).items():
            s = symbol(key.split('-',1)[-1] if k=='bithumb' else key.split(':',1)[0])
            if not s:
                continue
            options[s].add(k)
            if k=='alpha':
                _,cid,addr = key.split(':',2)
                if cid in CHAINS and EVM_ADDR.fullmatch(addr) and addr.lower()!=ZERO:
                    alpha[s].add((CHAINS[cid],addr.lower()))
            if k in ('bithumb','alpha') and value:
                known[s].add(value)
            if k=='coinone' and names.get(s):
                known[s].add(names[s])
    for key,value in feeds.get('markets',{}).items():
        known[key.split('-',1)[-1]].add(value)
    items = []
    for s,venues in options.items():
        foreign = 'nonkrw' in venues
        if s in m.markets and not foreign:
            continue
        if not foreign and (signals.exclude(m,'','',s,' '.join(sorted(known[s]))) or
                            re.search(r'^(?:[0-9]{3,}|USD[0-9A-Z]*$)|(?:BULL|BEAR|UP3|DOWN3)$',s)):
            continue
        score = sum(WEIGHTS[x] for x in venues)
        c,t = next(iter(alpha[s])) if len(alpha[s])==1 else ('','')
        if c and not foreign and signals.exclude(m,c,t,s):
            continue
        items.append(dict(symbol=s,names=sorted(known[s]),name=sorted(known[s])[0] if known[s] else NA,
                          venues=[x for x in WEIGHTS if x in venues],base_score=score,score=score,
                          status='외화 전용' if foreign else '미상장',chain=c,token=t,
                          contracts=sorted(alpha[s]),foreign=feeds.get('nonkrw',{}).get(s,'')))
    items.sort(key=lambda x:(-x['base_score'],-len(x['venues']),x['symbol']))
    # Keep a dedicated subpool for BTC/USDT-only assets even if their intersection is small.
    external = [x for x in items if x['status']=='외화 전용'][:min(25,cap//4)]
    selected = external+[x for x in items if x not in external][:cap-len(external)]
    return sorted(selected,key=lambda x:(-x['base_score'],x['symbol']))

ANNOUNCEMENTS = {
    'bybit':'https://api.bybit.com/v5/announcements/index?locale=en-US&limit=50',
    'okx':'https://www.okx.com/api/v5/support/announcements',
    'bithumb':'https://api.bithumb.com/v1/notices',
    'binance':'https://www.binance.com/en/support/announcement/list/157',
}
NETWORK_NEWS = re.compile(r'network|deposit|withdraw|integration|mainnet|네트워크|메인넷|입출금|입금|출금|트래블룰',re.I)


def fee_networks(data):
    return {symbol(x['currency'])+':'+text(n['net_name']):'수수료표 등재'
            for x in data for n in x['networks'] if n.get('net_name') and symbol(x['currency'])}


def public_networks(store,http,listed):
    k = 'bithumb_networks'
    r = http.fetch(k,'https://api.bithumb.com/v2/fee/inout/ALL')
    try:
        rows = fee_networks(r.json())
        if not rows:
            raise ValueError('empty')
        record(store,k,rows,listed)
    except (KeyError,TypeError,ValueError,AttributeError):
        store.snap(k,'',{},r.code,r.note or UNKNOWN)
    for k,url in ANNOUNCEMENTS.items():
        source = k+'.notices'
        r = http.fetch(source,url)
        try:
            doc = r.json()
            if k=='binance':
                titles = [label for path,label in Page(r.body).links if '/announcement/detail/' in path]
            else:
                if k=='bybit':
                    data = doc['result']['list']
                elif k=='okx':
                    data = doc['data'][0]['details']
                else:
                    data = doc if isinstance(doc,list) else doc['data']
                titles = [v['title'] for v in data]
            if not titles:
                raise ValueError('empty')
        except (TypeError,AttributeError,ValueError,IndexError,KeyError):
            store.snap(source,'',{},r.code,r.note or UNKNOWN)
            continue
        news = sorted({text(t,240) for t in titles if NETWORK_NEWS.search(t)})
        old,stamp = store.previous(source)
        store.snap(source,'',dict(total=len(titles),news=news),previous=stamp)
        if old is not None:
            for title in sorted(set(news)-set(old.get('news',[]))):
                store.event('exchange',source,'네트워크 공지 추가',reason=title,status='개통 미확인')
