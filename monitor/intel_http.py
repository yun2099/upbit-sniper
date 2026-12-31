"""Bounded, read-only public requests. No cookies, proxy credentials or raw HTTP logs."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
import http.client
import ipaddress
import json
import os
import re
import socket
import ssl
import threading
import time
from urllib.parse import urljoin, urlsplit
from .config import now, pack

LIMITED = '접근 제한/미확인'
UNKNOWN = '응답 미확인'
DOMAIN = re.compile(r'(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}')


def domain(url):
    try:
        p = urlsplit(url)
        h = p.hostname or ''
        if (p.scheme != 'https' or p.netloc.lower() != h or not DOMAIN.fullmatch(h)
                or h.endswith(('.local','.internal','.localhost','.test','.invalid','.onion','.home.arpa'))):
            return ''
        return h
    except (TypeError, ValueError):
        return ''


def public_address(host):
    # Resolve once, validate every answer and connect to the selected numeric IP with original SNI.
    choices = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    for entry in choices:
        ip = ipaddress.ip_address(entry[4][0])
        if not ip.is_global or ip.is_multicast or getattr(ip, 'ipv4_mapped', None):
            raise ValueError('non-public address')
    return min(choices, key=lambda e: e[0] != socket.AF_INET)[4][0]


def delay(value, attempt):
    wait = 2 ** (attempt + 1)
    if value:
        try:
            secs = int(value) if value.isdigit() else parsedate_to_datetime(value).timestamp() - time.time()
            wait = max(wait, secs)
        except (ValueError, TypeError, OverflowError):
            pass
    return wait


@dataclass
class Result:
    code: int = 0
    body: bytes = b''
    note: str = UNKNOWN

    def json(self):
        if self.code == 200 and not self.note:
            try:
                return json.loads(self.body)
            except (ValueError, RecursionError):
                pass
        return None


class HTTP:
    def __init__(self):
        self.rps = float(os.getenv('INTEL_RPS') or '1')
        if not .05 <= self.rps <= 3:
            raise ValueError('INTEL_RPS')
        self.locks = defaultdict(threading.Lock)
        self.next = defaultdict(float)
        self.stop = {}
        self.audit = []
        self.guard = threading.Lock()
        self.context = ssl.create_default_context()
        self.gh = os.getenv('GITHUB_TOKEN','').strip()

    def _send(self, host, path, data, size):
        addr = public_address(host)
        headers = {'User-Agent':'UpbitSniper/1.0 (read-only public data)', 'Accept-Encoding':'identity'}
        if host == 'api.github.com' and path.startswith(('/repos/','/repositories/')) and self.gh:
            headers['Authorization'] = 'Bearer ' + self.gh
        if data is not None:
            headers['Content-Type'] = 'application/json'
        conn = http.client.HTTPSConnection(host, timeout=10, context=self.context)
        try:
            with socket.create_connection((addr,443), timeout=9) as sock:
                conn.sock = self.context.wrap_socket(sock,server_hostname=host)
                conn.request('POST' if data is not None else 'GET', path,
                             None if data is None else pack(data).encode(), headers)
                r = conn.getresponse()
                body = r.read(size+1) if r.status == 200 else b''
                return r.status, body, dict((k.lower(),v) for k,v in r.getheaders())
        finally:
            conn.close()

    def fetch(self, source, url, data=None, *, size=12_000_000, project=False):
        host = domain(url)
        if not host:
            return Result(note='비공개 또는 잘못된 도메인')
        if data is not None and project:
            raise ValueError('GET only')
        gap = max(1/self.rps, {'api.github.com':1 if self.gh else 2.2,
                               'api.coingecko.com':15, 'hub.snapshot.org':1.1}.get(host,0))
        with self.guard:
            lock = self.locks[host]
        with lock:
            if host in self.stop:
                return Result(note=self.stop[host])
            for attempt in range(3):
                time.sleep(max(0,self.next[host] - time.monotonic()))
                self.next[host] = time.monotonic()+gap
                parts = urlsplit(url)
                path = (parts.path or '/') + ('?'+parts.query if parts.query else '')
                try:
                    code, body, headers = self._send(host,path,data,size)
                except (OSError, http.client.HTTPException, ValueError, OverflowError) as e:
                    note = 'DNS 미확인' if isinstance(e,socket.gaierror) else '연결 미확인'
                    if isinstance(e,ValueError):
                        note = '공개 주소 미확인'
                    self.audit.append((now(), source, host, 0, note))
                    if not project and isinstance(e,(socket.gaierror,TimeoutError)) and attempt<1:
                        self.next[host] = time.monotonic()+2
                        continue
                    return Result(note=note)
                note = '' if code == 200 else 'HTTP '+str(code)
                if code in (401,402,403,407,429,451) or headers.get('cf-mitigated') == 'challenge' or (
                        code == 200 and re.search(rb'<title[^>]*>\s*(?:Just a moment|Access denied|Attention Required|Checking your browser)',body[:5000],re.I)):
                    note = LIMITED
                elif code == 200 and (not body or len(body)>size):
                    note = '빈 응답 또는 크기 초과'
                self.audit.append((now(),source,host,code,note))
                if headers.get('x-ratelimit-remaining') == '0' and host == 'api.github.com':
                    self.stop[host] = '공개 API 할당량 소진/미확인'
                if note == LIMITED and code != 429:
                    # Payment-required may apply to one asset. Never retry that resource.
                    if code!=402:
                        self.stop[host] = LIMITED
                    return Result(code,note=LIMITED)
                if code in (301,302,307,308) and data is None:
                    dest = urljoin(url,headers.get('location',''))
                    new = domain(dest)
                    q = urlsplit(dest).query
                    if (new == host and dest != url and attempt<2 and
                        (not q or (host=='api.github.com' and q==parts.query)) and
                        not (urlsplit(dest).path=='/' and parts.path!='/')):
                        url = dest
                        continue
                    return Result(code,note='리다이렉트 미확인')
                if code in (429,500,502,503,504):
                    wait = delay(headers.get('retry-after'),attempt)
                    if wait>30 or (code==429 and attempt==2):
                        self.stop[host] = LIMITED if code == 429 else '재시도 대기/미확인'
                    elif attempt<2:
                        self.next[host] = max(self.next[host],time.monotonic()+wait)
                        continue
                return Result(code,body if not note else b'',note)
        return Result()

    def stats(self):
        counts = Counter(x[3] for x in self.audit)
        return dict(requests=len(self.audit), success=counts[200], no_response=counts[0], forbidden=counts[403],
                    throttled=counts[429], restricted=sum(x[4]==LIMITED for x in self.audit))
