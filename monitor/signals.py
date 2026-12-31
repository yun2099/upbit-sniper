"""Shared exclusions for the two early signals. Never infer identity from a ticker alone."""
import json
import os
import re
from decimal import Decimal
from functools import lru_cache
from .config import ROOT, NA
from .markets import suspicious

@lru_cache(maxsize=1)
def past_markets():
    # Conservative symbol veto, including closed individual markets. Values are notice IDs.
    return json.loads((ROOT/'closed_markets.json').read_text(encoding='utf-8'))

def exclude(m, c, token, symbol, name='', *, allow_foreign=False):
    if not m.ready:
        return '시장 기준 미확인'
    if suspicious(symbol):
        return '기호 미확인 또는 사칭'
    item=m.alpha.get((c,token))
    if item and item.get('offline'):
        return 'Alpha 오프라인'
    if item and (item.get('symbol') or '').upper()!=symbol.upper():
        return '동일 계약의 Alpha 기호 불일치'
    why=m.exclude(c,token,symbol,name,allow_foreign=allow_foreign)
    if why:
        return why
    symbol=symbol.upper()
    if symbol in past_markets():
        return '종료 공지 기호 중복 · '+str(past_markets()[symbol])
    if (symbol in {'UN1','PVC','TENEO','USDT0','BUSD','DAI','USDC.E','ZBTC','MSOL','JITOSOL','JUPSOL'}
            or re.search(r'\b(?:peg|airdrop|voucher|reward|wrapped|bridged|staked|liquid staking)\b',name or '',re.I)):
        return '스팸·래핑·공식 배포 대조군'
    return ''

def has_market(e):
    def enough(k,env,minimum):
        return e.get(k) not in ('', None, NA) and Decimal(e[k])>=Decimal(os.getenv(env) or minimum)
    return enough('liquidity','MIN_LIQUIDITY_USD','10000') and enough('volume','MIN_VOLUME_USD','1000')
