"""Serial, attempt-level pacing. No endpoint, credential, cursor or remote error is persisted."""
from collections import Counter
from datetime import timezone
from email.utils import parsedate_to_datetime
import gzip
import http.client
import json
import math
import os
import random
import re
import time
from urllib.parse import urlsplit

from .config import ALCHEMY_KEY_ENV, pack, setting
from .providers import ALCHEMY, ALCHEMY_DOMAIN, ALCHEMY_PREFIX, RPC, UA

class Paused(Exception):
    """Deliberately not RuntimeError: provider failover must not consume a budget stop."""

class Unavailable(RuntimeError):
    pass

def retry_seconds(value, step):
    try:
        value=str(value or '').strip()
        if value.isdigit():
            delay=int(value)
        else:
            parsed=parsedate_to_datetime(value)
            if parsed.tzinfo is None:
                parsed=parsed.replace(tzinfo=timezone.utc)
            delay=max(0,parsed.timestamp()-time.time())
    except (ValueError, TypeError, OverflowError):
        delay=0
    return max((5,15,45,90)[min(step,3)],delay)

class SlowHTTP:
    """A single worker owns one scheduler for *all* hosts, redirects disabled."""
    def __init__(self, cap=None, rps=None, sleep=time.sleep):
        self.cap=cap if cap is not None else setting('REVERSE_MAX_CU',100000,0,100000000)
        rate=float(rps if rps is not None else os.getenv('REVERSE_RPS') or '.8')
        if not math.isfinite(rate) or rate<=0:
            raise ValueError('REVERSE_RPS')
        self.interval=1/min(rate,.8)
        self.sleep=sleep
        self.stats=Counter()
        self.connections={}
        self.disabled=set()
        self.key=os.environ.get(ALCHEMY_KEY_ENV,'')
        self.hook=None
        self.backoff=0
        self.previous=Counter()

    def close(self):
        for connection in self.connections.values():
            connection.close()
        self.connections.clear()

    def _send(self,host,path,body,timeout):
        if host not in self.connections:
            self.connections[host]=http.client.HTTPSConnection(host,timeout=timeout)
        client=self.connections[host]
        client.timeout=timeout
        if client.sock:
            client.sock.settimeout(timeout)
        client.request('POST' if body is not None else 'GET',path,
                       pack(body).encode() if body is not None else None,
                       {'Content-Type':'application/json','Accept-Encoding':'gzip',
                        'User-Agent':UA,'Accept-Language':'ko-KR,ko;q=0.9'})
        response=client.getresponse()
        raw=response.read()
        if response.getheader('Content-Encoding')=='gzip':
            raw=gzip.decompress(raw)
        return response.status,response.getheader('Retry-After'),raw

    def _fetch(self,host,path,body,kind,timeout,ndjson,cost,tries):
        if host in self.disabled:
            raise Unavailable('호스트 중단')
        for attempt in range(tries):
            if self.stats['cu']>=self.cap or self.stats['cu']+cost>self.cap:
                raise Paused('CU 상한')
            if self.stats['requests']:
                self.sleep(self.interval+random.uniform(0,.25))
            self.stats.update({'requests':1,kind:1,'cu':cost})
            status=0
            hint=None
            try:
                status,hint,raw=self._send(host,path,body,timeout)
                if status==200:
                    result=([json.loads(line) for line in raw.splitlines() if line.strip()]
                            if ndjson else json.loads(raw))
                    errors=[x.get('error') for x in (result if isinstance(result,list) else [result])
                            if isinstance(x,dict) and x.get('error')]
                    if any(isinstance(e,dict) and e.get('code') in (429,529,-32005)
                           and (e['code']!=-32005 or 'rate' in str(e).lower()) for e in errors):
                        status=529 if any(isinstance(e,dict) and e.get('code')==529 for e in errors) else 429
                        self.stats['jsonrpc_'+str(status)]+=1
                    elif errors and not isinstance(result,list):
                        status='jsonrpc'
                    else:
                        self.backoff=0
                        return result
            except TimeoutError:
                status='timeout'
            except (OSError,http.client.HTTPException,ValueError,EOFError):
                status='transport'
            conn=self.connections.pop(host,None)
            if conn:
                conn.close()
            self.stats[str(status)]+=1
            self.stats[kind+'_'+str(status)]+=1
            self.stats['failures']+=1
            if self.hook:
                self.hook()
            if status in (401,402,403):
                self.disabled.add(host)
            if status not in (429,529,'timeout','transport',500,502,503,504):
                break
            delay=retry_seconds(hint,self.backoff)
            self.backoff+=1
            self.stats['backoffs']+=1
            print(f"대기 {delay:.0f}초 · {kind} {status} · 누적 {self.previous['cu']+self.stats['cu']:,} CU",flush=True)
            self.sleep(delay)
            if attempt+1==tries and status in (429,529):
                self.disabled.add(host)
        raise Unavailable('조회 실패 '+str(status))

    def request(self,url,body=None,*,timeout=20,ndjson=False,tries=5):
        p=urlsplit(url)
        if p.scheme!='https' or not p.hostname or p.username or p.query.lower().find('key=')>=0 or 'alchemy.com' in p.hostname:
            raise ValueError('공개 조회처만 허용')
        kind={'portal.sqd.dev':'sqd','api.dexscreener.com':'dex'}.get(p.hostname,'rpc' if body else 'feed')
        # Public log endpoints are optional. Back off and switch after a single rate rejection.
        if kind=='rpc' and isinstance(body,dict) and body.get('method')=='eth_getLogs':
            # Slow archive calls must not be retried in rapid succession or truncated.
            timeout=max(timeout,45)
            tries=2 if p.hostname=='rpc.nodeflare.app' else 1
        return self._fetch(p.netloc,p.path+('?'+p.query if p.query else ''),body,kind,timeout,ndjson,0,tries)

    def transfers(self,c,params):
        if not re.fullmatch(r'[a-zA-Z0-9_-]{6,256}',self.key):
            raise Unavailable('Transfers API 미설정')
        obj=self._fetch(ALCHEMY[c]+'-mainnet.'+ALCHEMY_DOMAIN,ALCHEMY_PREFIX+self.key,
                        RPC.body('alchemy_getAssetTransfers',[params]),'alchemy',35,False,120,5)
        if not isinstance(obj,dict) or obj.get('id')!=1 or not isinstance(obj.get('result'),dict):
            raise Unavailable('Transfers 응답 오류')
        return obj['result']
