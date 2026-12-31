"""Synchronous HTTPS transports with shared host and Alchemy account budgets."""
from collections import deque
from email.utils import parsedate_to_datetime
import gzip
import http.client
import json
import os
import random
import threading
import time
from urllib.parse import urlsplit, urlencode, urljoin
from .config import ALCHEMY_KEY_ENV, api_key_name, pack, setting


SITES = {'eth':'eth.blockscout.com','base':'base.blockscout.com','op':'optimism.blockscout.com',
         'pol':'polygon.blockscout.com','arb':'arbitrum.blockscout.com',
         'world':'worldchain-mainnet.explorer.alchemy.com','linea':'explorer.linea.build'}
UA = ('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')

ALCHEMY_DOMAIN = 'g.alchemy.com'
ALCHEMY_PREFIX = '/v2/'
ALCHEMY_ROUTE = '.' + ALCHEMY_DOMAIN + ALCHEMY_PREFIX
ALCHEMY = {'eth':'eth','arb':'arb','op':'opt','base':'base','pol':'polygon','bsc':'bnb',
           'avax':'avax','linea':'linea','world':'worldchain','zksync':'zksync'}
ALCHEMY_BUCKET = '__alchemy__'
ALCHEMY_CU = {'alchemy_getAssetTransfers':120, 'eth_getLogs':75,
              'alchemy_getTokenBalances':26, 'eth_call':26}


def _alchemy(host):
    return host == ALCHEMY_DOMAIN or host.endswith('.'+ALCHEMY_DOMAIN)


def _cups():
    return setting('ALCHEMY_CUPS',200,30,5000)


def _cost(body):
    if isinstance(body,list):
        return sum(_cost(call) for call in body) or 20
    return ALCHEMY_CU.get(body.get('method'),20) if isinstance(body,dict) else 20


def _limited(error):
    if not error:
        return False
    if isinstance(error,dict) and str(error.get('code'))=='429':
        return True
    message=str(error).lower()
    return 'throughput' in message or 'compute units' in message


def _retry_after(value,default):
    value=str(value or '').strip()
    try:
        seconds=int(value) if value.isdigit() else parsedate_to_datetime(value).timestamp()-time.time()
    except (TypeError,ValueError,OverflowError,OSError):
        seconds=default
    return min(600,max(1,seconds))


class _ResponseError(RuntimeError):
    """A local message safe to retain in logs. Never include a URL or response text."""


def redirect(source, location):
    # Never replay POST bodies or credentials to a new host.
    src=urlsplit(source)
    target=urljoin(source,location)
    dst=urlsplit(target)
    allowed=src.hostname==dst.hostname and src.port==dst.port
    aliases=[{'optimism.blockscout.com','explorer.optimism.io'}]
    if not allowed:
        allowed=dst.port in (None,443) and any({src.hostname,dst.hostname}<=group for group in aliases)
    if (not location or not allowed or dst.scheme!='https' or dst.username is not None or
        not src.path.startswith('/api/') or not dst.path.startswith('/api/') or
        any(k in src.query.lower() for k in ('key=', 'token=', 'secret='))):
        raise ValueError('unsafe redirect')
    return target


class Bucket:
    def __init__(self, rate, capacity=1, *, rolling=False):
        self.rate, self.capacity = rate, capacity
        self.tokens = capacity
        self.t = time.monotonic()
        self.lock = threading.Lock()
        self.window = deque() if rolling else None
        self.reserved = 0

    def take(self, cost=1):
        """Reserve once, including for a single call larger than capacity. Sleep unlocked."""
        with self.lock:
            t = time.monotonic()
            self.tokens = min(self.capacity, self.tokens + (t-self.t)*self.rate)
            self.t = t
            self.tokens -= cost
            delay = max(0, -self.tokens/self.rate)
            if self.window is not None:
                # Token refill alone could allow nearly two full bursts in one second.
                # Keep reservations in launch order, including those of sleeping workers.
                at=max(t+delay,self.window[-1][0] if self.window else t)
                while self.window and (self.window[0][0]+1<=at or self.reserved+cost>self.capacity):
                    previous,cu=self.window.popleft()
                    self.reserved-=cu
                    at=max(at,previous+1)
                self.window.append((at,cost))
                self.reserved+=cost
                delay=at-t
        if delay:
            time.sleep(delay)
        return delay


class HTTP:
    buckets = {}
    guard = threading.Lock()
    cooldown = {}

    def __init__(self):
        self.local = threading.local()
        self.requests = self.failures = self.waits = 0
        self.errors = []
        self.lock = threading.Lock()
        self.status_counts = {}

    def _pause(self,key,response,default):
        until=time.monotonic()+_retry_after(response.getheader('Retry-After',''),default)
        with self.guard:
            self.cooldown[key]=max(until,self.cooldown.get(key,0))

    def _check_pause(self,host,key):
        with self.guard:
            if max(self.cooldown.get(host,0),self.cooldown.get(key,0))>time.monotonic():
                raise RuntimeError(f'{host} cooldown')

    def request(self, url, body=None, *, tries=2, timeout=8, _seen=(), ndjson=False):
        p = urlsplit(url)
        if p.scheme != 'https' or not p.hostname or p.username is not None:
            raise ValueError('HTTPS URL 필요')
        host = p.netloc
        alchemy = _alchemy(p.hostname)
        key = ALCHEMY_BUCKET if alchemy else host
        cost = _cost(body) if alchemy else 1
        with self.guard:
            if key not in self.buckets:
                if alchemy:
                    rate=_cups()
                    self.buckets[key]=Bucket(rate,capacity=rate,rolling=True)
                else:
                    slow=any(s in host for s in ('routescan','blockscout','trongrid','.explorer.alchemy.com'))
                    slow=slow or host in SITES.values() or host=='explorer.optimism.io'
                    self.buckets[key]=Bucket(0.8 if slow else setting('HOST_RPS',4,1,50))
            bucket = self.buckets[key]
        conns = getattr(self.local,'pool',None)
        if conns is None:
            conns = self.local.pool = {}
        reason = 'unavailable'
        for attempt in range(tries):
            self._check_pause(host,key)
            waited = bucket.take(cost)
            # A different chain may have received a 429 while this worker slept.
            self._check_pause(host,key)
            with self.lock:
                self.requests += 1
                self.waits += int(waited>0)
            hard = False
            nxt = None
            try:
                conn = conns.get(host)
                if not conn:
                    conn = conns[host] = http.client.HTTPSConnection(host,timeout=timeout)
                elif conn.sock:
                    conn.sock.settimeout(timeout)
                conn.timeout = timeout
                payload = pack(body).encode() if body is not None else None
                conn.request('POST' if payload is not None else 'GET',
                             (p.path or '/')+('?' + p.query if p.query else ''), payload,
                             {'Accept':'application/json, application/x-ndjson' if ndjson else 'application/json','Content-Type':'application/json',
                              'Accept-Encoding':'gzip','User-Agent':UA,
                              'Accept-Language':('ko-KR,ko;q=0.9' if p.hostname.endswith('.upbit.com')
                                                 else 'en-US,en;q=0.9')})
                r = conn.getresponse()
                with self.lock:
                    self.status_counts[r.status] = self.status_counts.get(r.status,0)+1
                if r.status in (301,302,303,307,308) and body is None:
                    hard=True
                    nxt=redirect(url,r.getheader('Location',''))
                    if nxt in (*_seen,url) or len(_seen)>=4:
                        raise _ResponseError('redirect loop')
                    r.read()
                    break
                if not 200 <= r.status < 300:
                    hard = r.status in (400,401,403,404,405,410,413)
                    if alchemy and (r.status==429 or _limited(r.read(8192))):
                        self._pause(key,r,30)
                        hard=True
                    elif r.status in (403,429):
                        self._pause(host,r,600 if r.status==403 else 15)
                        hard=True
                    detail=' · challenge' if r.status==403 and r.getheader('cf-mitigated')=='challenge' else ''
                    raise _ResponseError('HTTP '+str(r.status)+detail)
                raw = r.read()
                if not raw:
                    return {}
                if r.getheader('Content-Encoding','').lower() == 'gzip':
                    raw = gzip.decompress(raw)
                try:
                    obj = [json.loads(line) for line in raw.splitlines() if line.strip()] if ndjson else json.loads(raw)
                except (ValueError, UnicodeDecodeError):
                    if raw.strip().isdigit():
                        return int(raw.strip())
                    if alchemy and _limited(raw):
                        self._pause(key,r,30)
                        hard=True
                        raise _ResponseError('RPC throughput limit')
                    raise _ResponseError('invalid JSON')
                if alchemy and any(isinstance(row,dict) and row.get('result') is None and _limited(row.get('error',row))
                                   for row in (obj if isinstance(obj,list) else [obj])):
                    self._pause(key,r,30)
                    hard=True
                    raise _ResponseError('RPC throughput limit')
                if isinstance(obj,dict) and obj.get('error'):
                    err = obj['error']
                    code = err.get('code') if isinstance(err,dict) else None
                    hard = code in (3,-32601,-32602,-32701) or 'revert' in str(err).lower()
                    raise _ResponseError('RPC '+(str(code) if isinstance(code,int) else 'error')
                                         + (' revert' if 'revert' in str(err).lower() else ''))
                return obj
            except Exception as exc:
                # Do not persist URLs, raw JSON, exception arguments or credentials.
                reason = str(exc) if isinstance(exc,_ResponseError) else type(exc).__name__
                with self.lock:
                    self.failures += 1
                    if len(self.errors)<12:
                        self.errors.append(f'{p.hostname} {reason}')
                nxt=None
                if host in conns:
                    conns.pop(host).close()
                if hard or attempt+1>=tries:
                    break
                time.sleep(min(6,0.5*2**attempt)+random.uniform(0,0.15))
        if nxt:
            return self.request(nxt,tries=tries,timeout=timeout,_seen=(*_seen,url))
        raise RuntimeError(f'{p.hostname} {reason}')


def _alchemy_batches(calls):
    limit=setting('ALCHEMY_BATCH_MAX',5)
    budget=_cups()
    group=[]
    total=0
    for call in calls:
        cost=_cost(call)
        if group and (len(group)>=limit or total+cost>budget):
            yield group
            group=[]
            total=0
        group.append(call)
        total+=cost
    if group:
        yield group


class RPC:
    """Fall back only to nodes that pass eth_chainId. Never log endpoint paths."""
    def __init__(self, c, http):
        from .chains import EVM
        self.c = c
        self.http = http
        self.spec = EVM[c]
        self.alchemy_primary = os.getenv('ALCHEMY_PRIMARY')=='1'
        key = os.getenv(ALCHEMY_KEY_ENV)
        custom = os.getenv(c.upper()+'_RPC_URL','')
        custom = [u.strip() for u in custom.split(',') if u.strip()]
        self.alchemy_url = f'https://{ALCHEMY[c]}-mainnet{ALCHEMY_ROUTE}{key}' if key and c in ALCHEMY else None
        managed = [self.alchemy_url] if self.alchemy_url else []
        public = list(self.spec['urls'])
        if self.alchemy_primary:
            urls = custom + managed + public
        else:
            # Stable ordering keeps World Chain's public endpoint ahead of the keyed one.
            urls = sorted(public + custom + managed,key=lambda u:_alchemy(urlsplit(u).hostname or ''))
        self.urls = list(dict.fromkeys(urls))
        self.good = set()

    @staticmethod
    def body(m,p,i=1):
        return dict(jsonrpc='2.0',id=i,method=m,params=p)

    def check(self, url):
        if url not in self.good:
            x = self.http.request(url,self.body('eth_chainId',[]))
            if int(x['result'],16) != self.spec['id']:
                raise RuntimeError('chainId mismatch')
            self.good.add(url)

    def _batch_at(self,url,calls,alchemy,allow_error):
        groups=_alchemy_batches(calls) if alchemy else (calls,)
        result=[]
        for group in groups:
            doc=self.http.request(url,group,timeout=12)
            if not isinstance(doc,list):
                raise RuntimeError('batch rejected')
            by={x['id']:x for x in doc if isinstance(x,dict) and 'id' in x}
            ids=[call['id'] for call in group]
            if len(doc)!=len(ids) or any(i not in by or (not allow_error and by[i].get('result') is None)
                                         for i in ids):
                raise RuntimeError('incomplete batch')
            values=[by[i].get('result') for i in ids]
            if all(x is None for x in values) and not all('revert' in str(x).lower() for x in doc):
                raise RuntimeError('batch failed')
            result.extend(values)
        return result

    def send(self, calls, batch=False, allow_error=False):
        errors = []
        for url in self.urls[:]:
            try:
                self.check(url)
                alchemy=_alchemy(urlsplit(url).hostname or '')
                if batch:
                    result=self._batch_at(url,calls,alchemy,allow_error)
                else:
                    doc = self.http.request(url,calls,timeout=12)
                    result = doc['result']
                    if result is None:
                        raise RuntimeError('empty RPC response')
                if not alchemy or self.alchemy_primary:
                    self.urls.remove(url)
                    self.urls.insert(0,url)
                return result
            except (ValueError,KeyError,TypeError,RuntimeError) as e:
                errors.append(str(e) if isinstance(e,RuntimeError) else 'response shape')
        raise RuntimeError(' / '.join(errors[:3]) or 'RPC unavailable')

    def call(self, method, params):
        return self.send(self.body(method,params))

    def batch(self, calls, allow_error=False):
        if not calls:
            return []
        if len(calls)==1 and not allow_error:
            return [self.call(*calls[0])]
        try:
            return self.send([self.body(m,p,i) for i,(m,p) in enumerate(calls)],True,allow_error)
        except RuntimeError:
            results = []
            for m,p in calls:
                try:
                    results.append(self.call(m,p))
                except RuntimeError as e:
                    if not allow_error or 'revert' not in str(e):
                        raise
                    results.append(None)
            return results

    def get_logs(self, a, b, topic):
        # Several public nodes reject a multi-block topic0 query but accept
        # individual block filters in a single JSON-RPC batch.
        if b>a and ('publicnode.com' in self.urls[0] or self.c=='bsc'):
            try:
                calls=[('eth_getLogs',[{'fromBlock':hex(n),'toBlock':hex(n),'topics':[topic]}])
                       for n in range(a,b+1)]
                parts=self.batch(calls)
                if all(isinstance(v,list) and len(v)<10000 for v in parts):
                    return [log for v in parts for log in v]
            except RuntimeError:
                pass
        payload = {'fromBlock':hex(a),'toBlock':hex(b),'topics':[topic]}
        try:
            out = self.call('eth_getLogs',[payload])
            if not isinstance(out,list) or len(out)>=10000:
                raise RuntimeError('incomplete log range')
            return out
        except RuntimeError:
            if a<b:
                mid=(a+b)//2
                return self.get_logs(a,mid,topic)+self.get_logs(mid+1,b,topic)
            try:
                receipts = self.call('eth_getBlockReceipts',[hex(a)])
                return [l for r in receipts for l in r['logs'] if (l.get('topics') or [''])[0]==topic]
            except RuntimeError:
                # Etherscan V2 includes BSC on eligible plans. Reject truncation.
                key = (os.getenv(api_key_name('bscscan')) if self.c=='bsc' else '') or os.getenv(api_key_name('etherscan'))
                if not key:
                    raise
                query = urlencode(dict(module='logs',action='getLogs',chainid=self.spec['id'],
                                  fromBlock=a,toBlock=b,topic0=topic,apikey=key,offset=1000,page=1))
                v = self.http.request('https://api.etherscan.io/v2/api?'+query)
                if not isinstance(v.get('result'),list) or len(v['result'])>=1000:
                    raise RuntimeError('incomplete explorer data')
                return v['result']


def alchemy_inventory(c):
    return os.getenv('ALCHEMY_INVENTORY')=='1' and c in ALCHEMY and bool(os.getenv(ALCHEMY_KEY_ENV))


def token_page(http,c,address,page):
    """Inventory hint only. All nonzero amounts must be re-read by RPC."""
    from .chains import EVM
    cid = EVM[c]['id']
    key = (os.getenv(api_key_name('bscscan')) if c=='bsc' else '') or os.getenv(api_key_name('etherscan'))
    use_alchemy=alchemy_inventory(c)
    if page.get('provider')=='alchemy' and not use_alchemy:
        # Resume this address on a public indexer, never pass on an Alchemy cursor.
        page={}
    if use_alchemy and page.get('provider','alchemy')=='alchemy':
        try:
            rpc=RPC(c,http)
            payload=[address,'erc20']
            if page.get('pageKey'):
                payload.append({'pageKey':page['pageKey']})
            url=rpc.alchemy_url
            rpc.check(url)
            v=http.request(url,rpc.body('alchemy_getTokenBalances',payload))['result']
            return [x['contractAddress'] for x in v['tokenBalances'] if x.get('tokenBalance') and int(x['tokenBalance'],16)],(
                {'provider':'alchemy','pageKey':v['pageKey']} if v.get('pageKey') else {})
        except (RuntimeError,ValueError,TypeError,KeyError):
            if page.get('pageKey'):
                raise
    if (c in SITES or c=='avax') and not (page.get('provider')=='etherscan' and key):
        try:
            return _public_token_page(http,c,cid,address,page)
        except (RuntimeError,KeyError):
            if not key or page.get('provider') in ('block','route'):
                raise
    if key:
        q = urlencode(dict(module='account',action='addresstokenbalance',chainid=cid,address=address,
                           page=page.get('page',1),offset=100,apikey=key))
        v = http.request('https://api.etherscan.io/v2/api?'+q)
        if isinstance(v.get('result'),list):
            return [z['TokenAddress'] for z in v['result']],(
                {'page':page.get('page',1)+1,'provider':'etherscan'} if len(v['result'])>=100 else {})
    raise RuntimeError('보유 목록 미지원 또는 권한 없음')


def _public_token_page(http,c,cid,address,page):
    if c in ('eth','avax') and page.get('provider','')!='block':
        url = f'https://api.routescan.io/v2/network/mainnet/evm/{cid}/address/{address}/erc20-holdings?limit=100'
        try:
            v = http.request(url+('&'+urlencode({'next':page['next']}) if page.get('next') else ''))
            nxt = (v.get('link') or {}).get('nextToken')
            return [x['tokenAddress'] for x in v['items']],({'provider':'route','next':nxt} if nxt else {})
        except (RuntimeError,KeyError):
            if c in ('avax','linea'):
                raise
    v=scout_page(http,c,address,'tokens',page.get('args'))
    nxt=v.get('next_page_params')
    return [x['token'].get('address_hash') or x['token']['address'] for x in v['items']],(
            {'provider':'block','args':nxt} if nxt else {})


def scout_page(http,c,address,kind,cursor=None):
    from .config import EVM_ADDR
    if kind not in ('tokens','token-transfers','transactions') or not EVM_ADDR.fullmatch(address):
        raise ValueError('invalid blockscout request')
    args={'type':'ERC-20'} if kind!='transactions' else {}
    args.update(cursor or {})
    from .chains import EVM
    key=os.getenv('BLOCKSCOUT_API_KEY')
    root='https://'+SITES[c]
    if key:
        root='https://api.blockscout.com/'+str(EVM[c]['id'])
        args['apikey']=key
    path=f'{root}/api/v2/addresses/{address}/{kind}'
    v=http.request(path+('?'+urlencode(args,doseq=True) if args else ''))
    if not isinstance(v,dict) or not isinstance(v.get('items'),list):
        raise RuntimeError('Blockscout 목록 응답 미확인')
    return v


def scout_history(http,c,address,kind='token-transfers',since=0):
    cursor=None
    seen=set()
    while True:
        doc=scout_page(http,c,address,kind,cursor)
        for item in doc['items']:
            num=item.get('block_number')
            if num is not None and int(num)<since:
                return
            yield item
        cursor=doc.get('next_page_params')
        if not cursor:
            return
        if pack(cursor) in seen:
            raise RuntimeError('Blockscout 반복 페이지')
        seen.add(pack(cursor))
