"""Finalized SPL openings funded by the signing owner or a registered operating seed."""
from decimal import Decimal as D
import json
from urllib.parse import quote

from . import markets, signals
from .config import NA, pack
from .other import SOL_MINTS

KIND='Solana ATA'
HOT={'hot','main','gas','cold'}

def enrich(http,m,e):
    """Mint identity and price lookup. Missing metadata never becomes an unlisted ticker."""
    mint=e.get('mint') or e['token']
    alpha=m.alpha.get(('solana',mint))
    e['alpha']=('오프라인' if alpha.get('offline') else '등록') if alpha else ('미등록' if m.alpha_ok else NA)
    symbols=[v for v in (SOL_MINTS.get(mint),e['asset'],(alpha or {}).get('symbol'))
             if v and v not in (NA,'SPL')]
    if alpha:
        e['name']=markets.clean(alpha.get('name'))
    try:
        pairs=http.request('https://api.dexscreener.com/tokens/v1/solana/'+quote(mint,safe=''))
        matches=[x for x in pairs if x.get('chainId')=='solana' and x.get('baseToken',{}).get('address')==mint]
        q=markets.dex('solana',mint,matches,m.rate,e['amount'] if e['verified'] else '1')
        base=next((x['baseToken']for x in matches if x.get('pairAddress')==q.get('pair')),None)
        if base:
            symbols.append(markets.clean(base.get('symbol')))
            e.setdefault('name',markets.clean(base.get('name')))
        if not e['verified']:
            q.pop('krw',None)
            q.pop('usd',None)
        e.update(q)
    except (RuntimeError,TypeError,KeyError,ValueError,ArithmeticError,AttributeError):
        e['dex_error']=True
    e['asset']=markets.clean(symbols[0]) if symbols else NA
    if any(x.upper()!=e['asset'].upper() for x in symbols if x!=NA):
        e['identity_diff']=True
        for key in ('price','usd','krw'):
            e.pop(key,None)
    for field in ('supply','decimals','price','volume','liquidity','krw','name'):
        e.setdefault(field,NA)

def funded(eng,e):
    if (eng.c!='solana' or not eng.roles(e['src'])&HOT or e['dst'] in eng.blocked
        or eng.roles(e['dst'])&HOT or e['dst']==e['src'] or e.get('code') is not False
        or e.get('nonce') is None or not 1<=e['nonce']<=5 or e.get('fresh') is not True
        or not D('.002')<=D(e['amount'])<=D('.5')):
        return
    eng.db.execute('INSERT OR IGNORE INTO sol_funds VALUES(?,?,?,?,?,?,?)',
                   (e['dst'],e['src'],e['ts'],eng.height,e['tx'],e['amount'],e['nonce']))
    eng.add(e['dst'],'sol_funded',1,e['ts'],'운영 지갑 소액 SOL 수신',e['src']+' → '+e['dst'])

def decide(eng,e):
    owner=e['owner']
    payer=e['feePayer']
    payer_seed=bool(eng.roles(payer)&HOT)
    sponsored=payer!=owner and payer_seed
    direct=bool(eng.roles(owner)&HOT)
    recipients=None
    path=owner+' → '+e['account']
    if sponsored:
        path=payer+' → '+path
    elif not direct:
        recipients=eng.db.execute('SELECT * FROM sol_funds WHERE address=? AND slot<=? AND ts<=?',
                                  (owner,eng.height,e['ts'])).fetchone()
        if recipients:
            path=recipients['src']+' → '+path
            e['funding']=dict(recipients)
    def outcome(status,grade,reason):
        return status,grade,reason,path,0 if direct else 1
    if e.get('existing'):
        return outcome('existing','IGNORED','기존 토큰 계정 · 중복 생성 요청')
    if ((payer!=owner and not payer_seed) or any(a not in (owner,payer) for a in e.get('sources',[]))
        or e.get('source') not in (payer,NA,None)):
        return outcome('third_party','IGNORED','제3자 강제 생성 스팸/더스팅 ATA · 비용 부담자 불일치')
    if e.get('fee_signer') is not True or e.get('source')!=payer or e.get('created') is not True:
        return outcome('unknown','IGNORED','서명·렌트 부담자 또는 신규 상태 미확인')
    if e.get('verified') is not True or e.get('identity_diff'):
        return outcome('unknown','IGNORED','민트·공급량·기호 검증 미완료')
    why=signals.exclude(eng.m,'solana',e['mint'],e['asset'],e.get('name',''))
    if why:
        return outcome('excluded','IGNORED',why)
    if direct or sponsored:
        grade='CRITICAL' if direct and e.get('alpha')=='등록' and signals.has_market(e) else 'HIGH'
        if sponsored:
            reason='등록 운영 시드 대납 서명 및 렌트 부담 · 신규 미상장 민트 계정'
            return outcome('sponsored',grade,reason if direct else reason+'(소유자 미등록)')
        return outcome('direct',grade,'운영 지갑 직접 서명 및 렌트 부담 · 신규 미상장 민트 계정')
    if not recipients or recipients['activity']>5 or e.get('activity',0)>5:
        return outcome('unlinked','IGNORED','운영 지갑의 소액 SOL 선행 지급·저활동 미확인')
    if int(e['raw'])>0:
        return outcome('funded','HIGH','소액 SOL 선행 지급 · 본인 서명 및 신규 계정 토큰 수령')
    return outcome('waiting','IGNORED','소액 SOL 선행 지급 · 후속 토큰 이동 확인 대기')

def record(eng,e):
    status,grade,reason,path,hop=decide(eng,e)
    e['ata_status']=status
    e['account_type']='ATA' if e['associated'] else 'SPL 계정 초기화 · 표준 ATA 여부 미확인'
    with_id=eng.db.execute('INSERT OR IGNORE INTO sol_ata VALUES(?,?,?,?,?,?,?,?,?,?)',
        (e['account'],e['tx'],eng.height,e['ts'],e['owner'],e['mint'],e['feePayer'],e['source'],status,pack(e)))
    if not with_id.rowcount:
        return
    eng.path(e,'T2',KIND,hop,path)
    eng.alert(e,'T2',grade,KIND,e['owner'],hop,path,reason)

def movement(eng,e):
    """Only an actual, verified movement of this mint at this exact token account qualifies."""
    if not e.get('verified') or e.get('snapshot'):
        return False
    for side in ('src','dst'):
        account=e.get(side+'_account')
        if not account:
            continue
        r=eng.db.execute("""SELECT * FROM sol_ata WHERE status='waiting' AND owner=? AND account=?
            AND mint=? AND slot<=? AND ts<=? ORDER BY slot DESC LIMIT 1""",
            (e[side],account,e['token'],eng.height,e['ts'])).fetchone()
        if not r:
            continue
        original=json.loads(r['event'])
        if (e.get('identity_diff') or e['asset'] not in (NA,'SPL',original['asset']) or
            signals.exclude(eng.m,'solana',e['token'],original['asset'],original['name'])):
            continue
        # Keep the opening quote as historical evidence only. Never price a later transfer with it.
        item=dict(e,asset=original['asset'],name=original['name'],alpha=e.get('alpha',NA),opening=original)
        path=original['funding']['src']+' → '+r['owner']+' → '+account
        eng.db.execute("UPDATE sol_ata SET status='funded' WHERE account=? AND tx=?",(account,r['tx']))
        eng.path(item,'T2',KIND,1,path,r)
        eng.alert(item,'T2','HIGH',KIND,r['owner'],1,path,'소액 SOL 지급 · 본인 서명 ATA의 후속 토큰 이동 검증')
        return True
    return False
