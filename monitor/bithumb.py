"""Bithumb-only evidence. The Upbit reference list is never a veto for track BT."""
from decimal import Decimal as D, InvalidOperation
import re
from .chains import EVM
from .config import NA, ZERO, EVM_ADDR, fmt
from .markets import suspicious, WRAPPED

EVENT = 'bithumb_event'
FUNDER = 'bithumb_funder'
WATCH = 'bithumb_watch'
ROLES = {EVENT, FUNDER, WATCH}
WINDOW = 30 * 86400
TEST_MAX = 5_000
BULK_MIN = 10_000
PHISH = re.compile(r'claim|t\.me|https?|www\.|voucher|airdrop|reward|discord\.gg', re.I)


def reject(m, chain, e):
    """Require an actual block proof, including a positive change at the recipient."""
    e.pop('bithumb_btc_only',None)
    token, src, dst = e['token'], e['src'], e['dst']
    asset, name = e.get('asset') or '', e.get('name') or ''
    if (not EVM_ADDR.fullmatch(token) or token == ZERO or src in (dst, ZERO)
            or e.get('snapshot') or not e.get('verified') or e.get('invalid')):
        return '실제 전송 증거 미확인'
    if e.get('dust') or e.get('batch_size', 1) >= 10:
        return '다중 배포·더스트'
    if (suspicious(asset) or not name or name == NA or not name.isascii()
            or PHISH.search(asset+' '+name) or e.get('identity_diff')):
        return '사칭·피싱 또는 명칭 미확인'
    if (asset.upper() in WRAPPED or re.search(r'\b(wrapped|bridged|staked)\b', name, re.I)
            or chain+':'+token in getattr(m,'deny',{})):
        return '제외 계약 또는 래핑 자산'
    listed = getattr(m, 'bithumb', None)
    if not listed:
        return '빗썸 공식 마켓 미확인'
    if asset.upper() in getattr(m, 'bithumb_krw', listed):
        return '빗썸 기상장'
    try:
        dec = e['decimals']
        if type(dec) is not int or not 0 <= dec <= 77:
            return '소수점 미확인'
        raw, supply = int(e['raw']), int(e['supply_raw'])
        before, after = map(int, e['balances'][dst])
        if not (0 < raw <= supply and 0 <= before < after <= supply
                and after-before >= raw and D(e['amount']) == D(raw).scaleb(-dec)):
            return '잔액 변화와 전송 수량 불일치'
    except (KeyError, ValueError, InvalidOperation, TypeError, OverflowError):
        return '잔액·공급량 미확인'
    if asset.upper() in getattr(m, 'bithumb_btc_only', set()):
        e['bithumb_btc_only'] = True
    return ''


def token(eng, e):
    a,b,t = e['src'],e['dst'],e['token']
    ra,rb = eng.roles(a),eng.roles(b)
    if not (ra|rb) & {EVENT,WATCH}:
        return
    path = a+' → '+b
    if not rb & {EVENT,WATCH}:
        if e.get('verified') and not e.get('snapshot') and not suspicious(e.get('asset')) and not e.get('dust'):
            eng.path(e,'BT','빗썸 지갑 출금 대조',1,path)
        return
    reason = reject(eng.m, eng.c, e)
    if reason:
        eng.skip(e,'빗썸 입금 제외',reason,'BT',1,path)
        return
    amt, ts = D(e['amount']), e['ts']
    e = dict(e,upbit_listed=(e['asset'].upper() in eng.m.markets if eng.m.ready else NA))
    market = '빗썸 BTC 기상장 · KRW 미상장' if e.get('bithumb_btc_only') else '빗썸 미상장'
    if not eng.path(e,'BT','빗썸 검증 입금',1,path):
        return
    if EVENT not in rb:
        eng.alert(e,'BT','WATCH','빗썸 교체 후보 지갑 입금',b,1,path,f'{market} · 교체 후보 · 운영 미확정')
        return
    cluster = eng.labels.get('clusters',{}).get(a)
    source = 'group:'+cluster if isinstance(cluster,str) and cluster.strip() else 'addr:'+a
    key = (eng.c,b,t,source)
    pending = eng.db.execute("""SELECT * FROM bithumb_tests
        WHERE chain=? AND address=? AND token=? AND sender=? AND ts BETWEEN ? AND ?""",
        (*key,ts-WINDOW,ts)).fetchone()
    if pending:
        if pending['tx'] == e['tx']:
            return
        test = D(pending['test'])
        bulk = D(pending['bulk'])+amt
        # BT accepts any sum over the threshold, including neat multiples.
        if test+bulk >= BULK_MIN:
            eng.db.execute('DELETE FROM bithumb_tests WHERE chain=? AND address=? AND token=? AND sender=?',key)
            eng.alert(e,'BT','CRITICAL','빗썸 테스트 + 본물량',b,1,path,
                      f"{market} · {fmt(test)} + {fmt(bulk)} = {fmt(test+bulk)} · 동일 송신처 30일 이내",
                      dict(e,block=eng.height,test_tx=pending['tx'],test_ts=pending['ts'],
                           test=fmt(test),bulk=fmt(bulk),total=fmt(test+bulk)))
        else:
            eng.db.execute('UPDATE bithumb_tests SET bulk=? WHERE chain=? AND address=? AND token=? AND sender=?',
                           (fmt(bulk),*key))
        return
    if 1 <= amt <= TEST_MAX:
        eng.db.execute('INSERT OR REPLACE INTO bithumb_tests VALUES(?,?,?,?,?,?,?,?)',
                       (*key,ts,e['tx'],fmt(amt),'0'))
        eng.alert(e,'BT','HIGH','빗썸 단독 테스트 의심',b,1,path,
                  f'{market} · 블록 전후 잔액·공급량 검증 · 단독 입금')
    elif amt >= BULK_MIN:
        eng.alert(e,'BT','HIGH','빗썸 단발 대량 입금 의심',b,1,path,
                  f'{market} · 블록 전후 잔액·공급량 검증 · 동일 송신처의 30일 내 선행 테스트 없음')


def native_limits(chain):
    """Inclusive first-funding range and minimum pre-rotation balance."""
    if chain == 'eth':
        return D('.05'), D(1), D('.01')
    if chain == 'bsc':
        return D('.005'), D(2), D('.005')
    if EVM[chain]['native'] == 'ETH':
        return D('.001'), D(1), D('.0005')
    return D('.01'), D(50), D('.01')


def native(eng,e):
    a,b = e['src'],e['dst']
    roles = eng.roles(a)
    if eng.c not in EVM or not roles & {EVENT,FUNDER} or e.get('snapshot'):
        return
    from .engine import eligible, FUNDS
    if (a==b or b in eng.blocked or not EVM_ADDR.fullmatch(b) or e.get('router')
            or not e.get('simple',True) or not eligible(e)
            or eng.roles(b) & (FUNDS | {EVENT,FUNDER,'recovery','collector'})):
        return
    try:
        amount = D(str(e['amount']))
        if EVENT in roles:
            before = D(str(e.get('native_before')))
    except (InvalidOperation, KeyError):
        return
    if not amount.is_finite() or amount<=0:
        return
    low,high,floor = native_limits(eng.c)
    asset = EVM[eng.c]['native']
    if EVENT in roles:
        if not before.is_finite() or before < floor or not before >= amount >= before*D('.8'):
            return
        grade, kind = 'HIGH','빗썸 이벤트 지갑 교체 의심'
        reason = f'송금 직전 {fmt(before)} {asset} 중 {fmt(amount)} {asset} 이동 · 저활동 EOA'
    else:
        # Register the first observed positive payment, including out-of-range ones.
        if not eng.db.execute('INSERT OR IGNORE INTO bithumb_funding VALUES(?,?,?,?,?)',
                             (eng.c,a,b,e['ts'],e['tx'])).rowcount:
            return
        if not low <= amount <= high:
            return
        grade,kind = 'WATCH','빗썸 신규 운영 지갑 가스 공급'
        reason = f'관측 구간 내 해당 공급원의 첫 송금 {fmt(amount)} {asset} · 저활동 EOA · 과거 전체 이력 미확인'
    path = a+' → '+b
    eng.add(b,WATCH,1,e['ts'],kind,path)
    eng.path(e,'BT',kind,1,path)
    eng.alert(e,'BT',grade,kind,b,1,path,reason)
