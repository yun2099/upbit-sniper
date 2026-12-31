"""Snapshot keyword screen and Safe Transaction Service. Never request or relay signatures."""
from datetime import datetime
from decimal import Decimal
import json
import re

from . import signals, markets, verify
from .chains import EVM
from .config import ROOT, EVM_ADDR, ZERO, NA, kst, now, units, setting
from .intel_store import text
from .intel_exchanges import symbol
from .intel_http import UNKNOWN

SAFE = {'eth':'eth','base':'base','arb':'arb1','op':'oeth','pol':'matic','bsc':'bnb','avax':'avax'}
PATTERN = re.compile(r'\b(?:upbit|bithumb|korea(?:n)?|tier[ -]1|(?:cex|exchange) listings?|market makers?|'
                     r'liquidity loans?|exchange campaigns?|asia expansion)\b|업비트|빗썸|한국 진출|거래소 상장',re.I)
HASH = re.compile(r'0x[a-fA-F0-9]{64}')
QUERY = """query Intel($since:Int!,$until:Int!,$skip:Int!) {
  proposals(first:250, skip:$skip, where:{created_gte:$since,created_lte:$until},
    orderBy:"created",orderDirection:desc) {
    id created title body state space { id name symbol verified }
  }
}"""


def timestamp(value):
    try:
        d = datetime.fromisoformat(value.replace('Z','+00:00'))
        return int(d.timestamp()) if d.tzinfo else None
    except (ValueError,TypeError,AttributeError,OverflowError):
        return None


def proposal(row,listed,known):
    space = row.get('space') or {}
    project = str(space.get('id',''))
    pid = str(row.get('id',''))
    if not re.fullmatch(r'[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,127}',project) or not re.fullmatch(r'[\w-]{8,120}',pid):
        return None
    content = (row.get('title') or '')+' '+(row.get('body') or '')
    hits = sorted(set(x.lower() for x in PATTERN.findall(content)))
    if not hits:
        return None
    sym = known.get(project) or symbol(space.get('symbol'))
    if sym in listed:
        return None
    # A space's self-declared ticker is not sufficient evidence of issuer identity.
    identified = bool(listed and sym and (project in known or space.get('verified') is True))
    if sym in signals.past_markets() or sym in markets.WRAPPED or sym in {'PVC','UN1','TENEO'}:
        return None
    strong = any(h in ('upbit','업비트','bithumb','빗썸','cex listing','exchange listing','cex listings','exchange listings','거래소 상장') for h in hits)
    # Keep a small sanitized context to distinguish meeting locations and unrelated tiers.
    clues = [text(content[max(0,z.start()-55):z.end()+55],135) for z in list(PATTERN.finditer(content))[:4]]
    return dict(id=pid,space=project,symbol=sym or NA,ts=int(row['created']),title=text(row.get('title')),
                status=text(row.get('state')),keywords=hits,context=clues,verified=identified,
                grade=('HIGH' if strong else 'WATCH') if identified else 'INFO',
                score=(25 if strong else 10) if identified and project in known else 0,
                reference=f'https://snapshot.org/#/{project}/proposal/{pid}')


def proposals(store,http,m,known):
    start = store.started-setting('INTEL_DAYS',30,14,30)*86400
    old,stamp = store.previous('snapshot')
    seen,found,states = set(),[],{}
    excluded = 0
    note = '페이지 상한/미확인'
    for page in range(40):
        res = http.fetch('snapshot','https://hub.snapshot.org/graphql',
                         {'query':QUERY,'variables':{'since':start,'until':store.started,'skip':page*250}})
        v = res.json() or {}
        rows = (v.get('data') or {}).get('proposals') if isinstance(v,dict) else None
        if not isinstance(rows,list) or v.get('errors'):
            note = res.note or 'GraphQL 응답 미확인'
            break
        before = len(seen)
        for row in rows:
            if not isinstance(row,dict) or not isinstance(row.get('id'),str) or row.get('id') in seen or not start<=int(row.get('created') or 0)<=store.started:
                continue
            seen.add(row['id'])
            rec = proposal(row,m.markets,known)
            states[row['id']] = text(row.get('state'))
            if not rec:
                if PATTERN.search((row.get('title') or '')+' '+(row.get('body') or '')):
                    excluded += 1
                continue
            found.append(rec)
            previous = old and old['states'].get(rec['id'])==rec['status']
            store.event('snapshot','Snapshot','거버넌스 제안',rec['symbol'],ts=rec['ts'],grade=rec['grade'],
                        score=rec['score'],status=rec['status'],reference=rec['reference'],
                        reason=f"{rec['space']} · {rec['title']} · {', '.join(rec['keywords'])}",
                        detail={'프로젝트':rec['space'],'키워드':rec['keywords'],'문맥':rec['context'],'이전 동일':bool(previous),
                                '신원':'공식 메타데이터' if rec['space'] in known else '검증 공간 기호' if rec['verified'] else NA})
        if len(rows)<250:
            note = ''
            break
        if before==len(seen):
            break
    store.snap('snapshot','',dict(states=states,hits=found),res.code,note,not note,stamp)
    store.stats['proposals'] = dict(start=start,examined=len(seen),matched=len(found),excluded=excluded,note=note)


def add_safe(conn,chain,sym,address,source='직접 등록'):
    if chain not in SAFE or not symbol(sym) or not EVM_ADDR.fullmatch(address) or address.lower()==ZERO:
        raise ValueError('Safe 형식')
    with conn:
        return conn.execute('INSERT OR IGNORE INTO safe_watchlist VALUES(?,?,?,?,?)',
                            (chain,address,symbol(sym),text(source),now())).rowcount


def decode(to,data,operation=0,depth=0):
    """Strict transfer/approve and packed multiSend(bytes). Discard malformed batches atomically."""
    if (depth>3 or not EVM_ADDR.fullmatch(to or '') or not isinstance(data,str) or
            len(data)>2_000_000 or not re.fullmatch(r'0x(?:[0-9a-fA-F]{2})*',data)):
        return []
    raw = bytes.fromhex(data[2:])
    method = {'a9059cbb':'transfer','095ea7b3':'approve'}.get(raw[:4].hex())
    if method:
        if len(raw)!=68 or operation!=0 or any(raw[4:16]):
            return []
        return [dict(kind=method,token=to.lower(),recipient='0x'+raw[16:36].hex(),
                     raw=str(int.from_bytes(raw[36:],'big')),depth=depth)]
    if raw[:4].hex()!='8d80ff0a' or len(raw)<68 or int.from_bytes(raw[4:36],'big')!=32:
        return []
    length = int.from_bytes(raw[36:68],'big')
    if len(raw)!=68+32*((length+31)//32) or any(raw[68+length:]):
        return []
    buf = raw[68:68+length]
    pos,count,found = 0,0,[]
    while pos<len(buf):
        if pos+85>len(buf) or buf[pos] not in (0,1) or count>=512:
            return []
        dest = '0x'+buf[pos+1:pos+21].hex()
        end = pos+85+int.from_bytes(buf[pos+53:pos+85],'big')
        if end>len(buf):
            return []
        found.extend(decode(dest,'0x'+buf[pos+85:end].hex(),buf[pos],depth+1))
        pos,count = end,count+1
    return found


def large(raw,decimals,supply,usd=None):
    if not 0<=decimals<=77 or not 0<raw<=supply:
        return False,False
    rounded = raw%(10000*10**decimals)==0
    return rounded, bool(rounded or raw*10000>=supply or (usd and Decimal(usd)>=30000))


class PublicRPC:
    """Only the public, fixed RPC host in the chain registry. Read methods only."""
    def __init__(self,c,http):
        self.c,self.http = c,http
        self.url = EVM[c]['urls'][0]

    def batch(self,ops,allow_error=False):
        calls = [dict(jsonrpc='2.0',id=i,method=method,params=params) for i,(method,params) in enumerate(ops)]
        if any(x['method'] not in ('eth_call','eth_chainId','eth_blockNumber') for x in calls):
            raise ValueError('read only')
        r = self.http.fetch('rpc.'+self.c,self.url,calls if len(ops)>1 else calls[0])
        v = r.json()
        if not isinstance(v,list):
            v=[v]
        data = {x.get('id'):x.get('result') for x in v if isinstance(x,dict)}
        out = [data.get(i) for i in range(len(ops))]
        if not allow_error and None in out:
            raise RuntimeError('RPC')
        return out

    def call(self,method,params):
        return self.batch([(method,params)])[0]


def evidence(http,c,tokens,balances=()):
    rpc = PublicRPC(c,http)
    chain,tip = rpc.batch([('eth_chainId',[]),('eth_blockNumber',[])])
    if int(chain,16)!=EVM[c]['id']:
        raise ValueError('chain')
    block = int(tip,16)-EVM[c]['confirm']
    meta = verify.token_meta(rpc,sorted(set(tokens)),block)
    if balances:
        values = verify.batch_balances(rpc,balances,block)
        for pair,v in zip(balances,values):
            a,t = pair
            meta[t].setdefault('balances',{})[a] = str(v) if v is not None else NA
    return block,meta


def quote(http,c,t):
    r = http.fetch('dex','https://api.dexscreener.com/tokens/v1/'+markets.DEX.get(c,c)+'/'+t)
    pairs = r.json()
    if not isinstance(pairs,list):
        return {}
    try:
        return markets.dex(c,t,pairs,None,'1')
    except (KeyError,TypeError,ValueError,ArithmeticError):
        return {}


def number(x):
    # /safes/ uses decimal strings, /multisig-transactions/ can use integers.
    return int(x) if re.fullmatch('[0-9]{1,78}',str(x)) else None


def parse_queue(rows,address,nonce):
    txs = {}
    for x in rows:
        if (x.get('isExecuted') is not False or x.get('executionDate') or x.get('transactionHash')
                or (x.get('safe') or '').lower()!=address.lower() or number(x.get('nonce')) is None
                or number(x['nonce'])<nonce or not HASH.fullmatch(x.get('safeTxHash') or '')):
            continue
        txs[x['safeTxHash']] = dict(nonce=number(x['nonce']),hash=x['safeTxHash'],ts=timestamp(x.get('submissionDate')),
              trusted=x.get('trusted') is True,confirmations=len(x.get('confirmations') or []),
              required=x.get('confirmationsRequired'),selector=(x.get('data') or '')[:10],
              calls=decode(x.get('to'),x.get('data'),x.get('operation',0)))
    return list(txs.values())


def check_safe(store,http,m,row):
    c,a,project = row['chain'],row['address'],row['symbol']
    base = f'https://api.safe.global/tx-service/{SAFE[c]}/api/v1/safes/{a}/'
    key = c+':'+a
    res = http.fetch('safe.info',base)
    info = res.json() or {}
    nonce = number(info.get('nonce')) if isinstance(info,dict) else None
    summary = dict(chain=c,address=a,symbol=project,nonce=nonce,pending=None,decoded=0,control=None)
    if nonce is None or (info.get('address') or '').lower()!=a.lower():
        summary['note'] = res.note or UNKNOWN
        store.snap('safe',key,summary,res.code,summary['note'])
        return summary
    queue = []
    note = '페이지 상한/미확인'
    for offset in range(0,400,20):
        r = http.fetch('safe.queue',base+'multisig-transactions/?executed=false&nonce__gte='+
                       str(nonce)+'&ordering=nonce&limit=20&offset='+str(offset))
        body = r.json() or {}
        if not isinstance(body,dict) or not isinstance(body.get('results'),list):
            note = r.note or UNKNOWN
            break
        queue.extend(body['results'])
        if not body.get('next'):
            note = ''
            break
    txs = parse_queue(queue,a,nonce)
    summary.update(pending=len(txs) if not note or txs else None,decoded=sum(len(x['calls']) for x in txs),note=note)
    if not note:
        # Positive control is never included in the pending feed, scores or priority list.
        control = http.fetch('safe.control',base+'multisig-transactions/?executed=true&limit=10')
        v = control.json() or {}
        if isinstance(v,dict) and isinstance(v.get('results'),list):
            controls = [x for x in v['results'] if x.get('isExecuted') is True and
                        (x.get('safe') or '').lower()==a.lower()]
            calls = [d for x in controls for d in decode(x.get('to'),x.get('data'),x.get('operation',0))]
            summary.update(control=len(calls),samples=len(controls),
                           nested=sum(x['depth']>0 for x in calls),transfers=sum(x['kind']=='transfer' for x in calls))
    tokens = {d['token'] for x in txs for d in x['calls']}
    block,meta = None,{}
    if tokens:
        try:
            block,meta = evidence(http,c,tokens,[(a,t) for t in tokens])
        except (KeyError,ValueError,RuntimeError,TypeError,ArithmeticError):
            pass
    prices = {}
    old,stamp = store.previous('safe',key)
    for x in txs:
        for d in x['calls'] or [{}]:
            t = d.get('token','')
            md = meta.get(t,{})
            s = symbol(md.get('asset')) or NA
            grade,score,amount = 'INFO',0,NA
            why = '지원 외 호출 · 출금 미확인'
            kind = ('multiSend / ' if d.get('depth') else '')+d.get('kind','기타 호출')
            if d:
                why = '승인 · 출금 아님' if d['kind']=='approve' else '계약·발신 잔액 미확인'
                dec = md.get('decimals')
                balance = md.get('balances',{}).get(a,NA)
                if isinstance(dec,int) and dec<=77:
                    amount = units(d['raw'],dec)
                    if d['kind']=='transfer':
                        why = signals.exclude(m,c,t,s,md.get('name',''))
                        if not why and (not x['trusted'] or not x['confirmations']):
                            why = '신뢰 서명 미확인'
                        if not why and (balance==NA or not md['supply_raw'] or
                                        not 0<int(d['raw'])<=int(balance)<=int(md['supply_raw'])):
                            why = '잔액 부족 또는 총공급량 미확인'
                        if not why:
                            if t not in prices:
                                prices[t] = quote(http,c,t)
                            usd = Decimal(amount)*Decimal(prices[t].get('price','0'))
                            rounded,large_value = large(int(d['raw']),dec,int(md['supply_raw']),usd)
                            why = '1만 배수 출금 제안' if rounded else '대규모 출금 제안' if large_value else '소규모 제안'
                            if large_value:
                                grade,score = ('HIGH',30) if rounded and signals.has_market(prices[t]) else ('WATCH',15)
            state = '기존 대기' if old and any(y['hash']==x['hash'] for y in old.get('queue',[])) else '첫 관측'
            store.event('safe','Safe',kind,s,chain=c,ts=x['ts'],grade=grade,score=score,wallet=a,
                        token=t,amount=amount,recipient=d.get('recipient',''),status=state,reason=why,
                        detail={'프로젝트':project,'nonce':x['nonce'],'Safe 해시':x['hash'],'서명':x['confirmations'],
                                '정족수':x['required'],'호출':x['selector'],'블록':block,'계약':md,'DEX':prices.get(t,{}),
                                '원시 수량':d.get('raw')})
    store.snap('safe',key,dict(summary,queue=txs),r.code,note,not note,stamp)
    return summary


def safes(store,http,m):
    for item in json.loads((ROOT/'safe_watchlist.example.json').read_text()):
        add_safe(store.conn,item['chain'],item['symbol'],item['address'],item['source'])
    rows = store.conn.execute('SELECT * FROM safe_watchlist ORDER BY rowid').fetchall()
    store.stats['safes'] = [check_safe(store,http,m,row) for row in rows]
