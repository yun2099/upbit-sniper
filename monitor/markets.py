"""Refresh public reference data, reject lookalike markets and price only the exact base pair."""
from decimal import Decimal
import os
import re
import unicodedata
from urllib.parse import quote
from . import db
from .config import NA, EVM_ADDR, now, fmt, labels

FEEDS = {
    'bithumb':('https://api.bithumb.com/v1/market/all?isDetails=true',300),
    'markets':('https://api.upbit.com/v1/market/all?isDetails=true',180),
    'wallet':('https://ccx.upbit.com/api/v1/status/wallet',300),
    'networks':('https://ccx.upbit.com/api/v1/status/network/wallet',600),
    'tick':('https://api.upbit.com/v1/ticker?markets=KRW-USDT',60),
    'alpha':('https://www.binance.com/bapi/defi/v1/public/wallet-direct/buw/wallet/cex/alpha/all/token/list',900),
    'notice':('https://api-manager.upbit.com/api/v1/announcements?os=web&page=1&per_page=20&category=all',180),
}
WRAPPED = set('WETH WBNB WBTC BTCB STETH WSTETH RETH WEETH CBETH WETH.E USDC.E USDT.E WLD.E WAVAX.E WMATIC WPOL WAVAX USDBC SENA WKAIA WTRX WSOL BUSD WBTCE'.split())
DENY = {
    'eth:0xa3ee21c306a700e682abcdfe9baa6a08f3820419':'CTC 구형 계약',
    'eth:0x514b9e5467b9eb811519e316263c9099eae546ca':'PVC 잔액 및 공급량 불일치',
    'eth:0x4cface192390327c517c047c9651054206ed2ff4':'TENEO 수신 로그와 잔액 불일치'
}
DEX = {'eth':'ethereum','arb':'arbitrum','op':'optimism','pol':'polygon','avax':'avalanche',
       'world':'worldchain','kaia':'kaia','linea':'linea','base':'base','bsc':'bsc',
       'solana':'solana','tron':'tron','bera':'berachain','zksync':'zksync','sei':'seiv2'}
ALIASES = {
    ('eth','0x4d7078ddd6ccfed2f85db5b7d3ff16828d378d48'):'AI',
    ('eth','0xff20817765cb7f73d4bde2e66e067e58d11095c2'):'AMP2',
    ('eth','0x8b7dde054be9d180c1be7fae0874697374a49832'):'PROS',
    ('eth','0xa37eded373c5cdf88644db7c6b89f222e756afb2'):'DATA',
    ('eth','0xb131f4a55907b10d1f0a50d8ab8fa09ec342cd74'):'MEME2',
    ('eth','0x825459139c897d769339f295e962396c4f9e4a4d'):'GAME2',
    ('eth','0x68749665ff8d2d112fa859aa293f07a622782f38'):'XAUT',
    ('base','0x5b2193fdc451c1f847be09ca9d13a4bf60f8c86b'):'UP2',
    ('kaia','0xd077a400968890eacc75cdc901f0356c943e4fdb'):'USDT',
}


def refresh(conn, http, force=False):
    errors = []
    for key, (url,ttl) in FEEDS.items():
        if (not force or key=='bithumb') and db.get(conn,'feed:'+key,ttl=ttl):
            continue
        try:
            v = http.request(url)
            if key=='alpha':
                v = v['data']
            if key=='notice':
                v = v['data']['notices']
            required = {'bithumb':'market','markets':'market','wallet':'currency','tick':'trade_price',
                        'networks':'net_type','alpha':'chainId','notice':'title'}[key]
            if not isinstance(v,list) or not v or any(required not in x for x in v):
                raise ValueError('empty feed')
            if key=='bithumb' and not all(isinstance(x['market'],str) and
                    re.fullmatch(r'[A-Za-z0-9]+-[A-Za-z0-9._+]+',x['market']) for x in v):
                raise ValueError('invalid Bithumb market')
            with conn:
                db.put(conn,'feed:'+key,v)
                if key=='notice':
                    known = db.get(conn,'announced',{})
                    for row in v:
                        m = re.split(r'신규 거래지원|거래\s*지원\s*종료|거래지원 개시|에어드[롭랍]',row['title'])
                        if len(m)>1:
                            for sym in re.findall(r'\(([A-Z0-9]{2,16})\)',row['title'] if '에어드' in row['title'] else m[0]):
                                known[sym]=row['id']
                    db.put(conn,'announced',known)
        except (RuntimeError,ValueError,KeyError,TypeError) as e:
            errors.append(key+' '+(str(e) if isinstance(e,RuntimeError) else 'invalid response'))
    return Markets(conn), errors


def suspicious(s):
    return (not s or s==NA or not s.isascii() or
            not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._+-]{0,23}',s)
            or bool(re.search(r'\.(com|org|net|app|io|xyz|finance|link|vip|win|cc|me|site|top)$',s,re.I)))


def clean(s):
    return ''.join(ch for ch in str(s or '') if not unicodedata.category(ch).startswith('C'))[:96] or NA


def upbit_terms(markets, wallets, announced):
    """A quote-market exception never overrides exchange warnings or notices."""
    terms = {r['currency'].upper():r.get('message') or '출금 전용' for r in wallets
             if r.get('wallet_state')=='withdraw_only' or
             re.search(r'거래지원 종료|유의종목|에어드[롭랍]',r.get('message') or '')}
    for row in markets:
        if (row.get('market_warning')=='CAUTION' or (row.get('market_event') or {}).get('warning') is True):
            terms[row['market'].split('-',1)[-1].upper()]='업비트 유의종목'
    terms.update({s.upper():'거래지원 공지 '+str(i) for s,i in announced.items()})
    return terms


class Markets:
    def set_upbit_markets(self, pairs):
        pairs = [pair.upper() for pair in pairs]
        self.markets = {p.split('-',1)[-1] for p in pairs}
        self.krw = {p[4:] for p in pairs if p.startswith('KRW-')}
        self.foreign_only = self.markets - self.krw

    def __init__(self, conn):
        from .chains import EVM
        def feed(k):
            return db.get(conn,'feed:'+k,[],ttl=max(FEEDS[k][1]*4,900))
        bt = [r['market'].upper() for r in db.get(conn,'feed:bithumb',[],ttl=300)]
        self.bithumb = {p.split('-',1)[-1] for p in bt}
        self.bithumb_krw = {p[4:] for p in bt if p.startswith('KRW-')}
        self.bithumb_btc_only = self.bithumb - self.bithumb_krw
        upbit = feed('markets')
        self.set_upbit_markets(r['market'] for r in upbit)
        rows = feed('wallet')
        self.networks = {r['net_type']:r['network_name'] for r in feed('networks')}
        self.ready = bool(self.markets and rows and self.networks)
        self.terms = upbit_terms(upbit,rows,db.get(conn,'announced',{}))
        self.rate = next((Decimal(str(v['trade_price'])) for v in feed('tick') if v['market']=='KRW-USDT'),None)
        self.custom = labels()
        self.deny = dict(DENY, **self.custom.get('denied_tokens',{}))
        self.alpha = {}
        self.alpha_ok = bool(feed('alpha'))
        ids = {str(d['id']):c for c,d in EVM.items()}
        for r in feed('alpha'):
            c = ids.get(str(r['chainId']))
            if str(r['chainId'])=='CT_195':
                c='tron'
            if str(r['chainId'])=='CT_501' or str(r.get('chainName')).lower()=='solana':
                c = 'solana'
            a = r.get('contractAddress') or ''
            if c and (c in ('solana','tron') or EVM_ADDR.fullmatch(a)):
                self.alpha[(c,a if c in ('solana','tron') else a.lower())] = r

    def is_foreign(self,c,token,symbol):
        return symbol.upper() in self.foreign_only or ALIASES.get((c,token)) in self.foreign_only

    def exclude(self, c, token, symbol, name='', *, allow_foreign=False):
        k = c+':'+token
        s = symbol.upper()
        listed = self.krw if allow_foreign else self.markets
        alias = ALIASES.get((c,token))
        if k in self.deny:
            return self.deny[k]
        if c=='kaia' and alias=='USDT' and alias in listed:
            return 'Kaia USDT 공식 계약 · 기지원'
        if suspicious(symbol):
            return '사칭·비표준 심볼 또는 메타데이터 미확인'
        if c=='base' and alias=='UP2' and alias in listed:
            return '업비트 거래지원 · Base Superform(UP2)'
        if s in listed or alias in listed:
            return '업비트 거래지원 기호'
        if s in self.terms:
            return self.terms[s]
        if alias in self.terms:
            return self.terms[alias]
        if s in WRAPPED or re.search(r'\b(wrapped|bridged|staked)\b',name,re.I):
            return '래핑·브리지·스테이킹 자산'
        if re.search(r'https?://|www\.|\b(claim|visit)\b',name,re.I):
            return '홍보·외부 유도 문자열'
        return ''

    def check_identity(self,c,e):
        a=self.alpha.get((c,e['token']))
        if not a:
            return
        name=a.get('name')
        def norm(s):
            return re.sub(r'[^a-z0-9]','',s.lower())
        if name and e.get('name') not in (None,NA) and norm(name)!=norm(e['name']):
            e['identity_diff']=clean(name)
            for k in ('krw','usd','price'):
                e.pop(k,None)

    def decorate(self, http, c, e, *, allow_foreign=False):
        token = e['token']
        a = self.alpha.get((c,token))
        e['alpha'] = ('오프라인' if a.get('offline') else '등록') if a else ('미등록' if self.alpha_ok else NA)
        if not self.ready or not e.get('verified') or self.exclude(
                c,token,e['asset'],e.get('name',''),allow_foreign=allow_foreign):
            return
        try:
            v = http.request('https://api.dexscreener.com/latest/dex/tokens/'+quote(token,safe=''))
            e.update(dex(c,token,v.get('pairs') or [],self.rate,e['amount']))
        except (RuntimeError,ValueError,KeyError,TypeError,ArithmeticError):
            e['dex_error']=True
        self.check_identity(c,e)


def dex(c,token,pairs,rate,amount):
    def canon(s):
        return s.lower() if EVM_ADDR.fullmatch(s) else s
    def dec(v):
        n = Decimal(str(v))
        if not n.is_finite() or n<0 or n>Decimal('1e100'):
            raise ValueError('invalid price')
        return n
    matched = [p for p in pairs if p.get('chainId')==DEX.get(c,c) and
               canon(p.get('baseToken',{}).get('address',''))==canon(token) and
               (p.get('liquidity') or {}).get('usd') is not None]
    if not matched:
        return {}
    p = max(matched,key=lambda p:dec(p['liquidity']['usd']))
    liq = dec(p['liquidity']['usd'])
    v = dict(liquidity=fmt(liq),pair=p.get('pairAddress',NA),dex_ts=now())
    if (p.get('volume') or {}).get('h24') is not None:
        v['volume']=fmt(dec(p['volume']['h24']))
    if p.get('priceUsd') is not None and liq>0:
        price = dec(p['priceUsd'])
        v['usd'] = fmt(dec(amount)*price)
        v['price'] = fmt(price)
        if rate:
            v['krw']=format(dec(amount)*price*rate,'.2f')
    return v
