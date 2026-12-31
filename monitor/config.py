"""Local, read-only configuration. No code or shell evaluation in .env."""
import os
import re
import time
import json
from datetime import datetime, timezone, timedelta
from decimal import Decimal, DefaultContext, getcontext
from pathlib import Path

DefaultContext.prec = getcontext().prec = 100
ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent
NA = '미확인'
KST = timezone(timedelta(hours=9))
ZERO = '0x' + '0' * 40
EVM_ADDR = re.compile(r'0x[0-9a-fA-F]{40}')
CORE = ('eth', 'bsc', 'base', 'arb', 'op', 'pol', 'world', 'linea', 'avax', 'kaia')


def api_key_name(provider):
    """Environment variable name for an API provider, independent of its value."""
    return f'{provider.upper()}_API_KEY'


ALCHEMY_KEY_ENV = api_key_name('alchemy')


def load_env():
    f = ROOT / '.env'
    if not f.exists():
        return
    for ln in f.read_text(encoding='utf-8-sig').splitlines():
        key, sep, value = ln.partition('=')
        key, value = key.strip(), value.strip()
        if sep and re.fullmatch(r'[A-Z][A-Z0-9_]*', key):
            if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            os.environ.setdefault(key, value)


def setting(key, default, lo=1, hi=100000):
    v = int(os.getenv(key) or default)
    if not lo <= v <= hi:
        raise ValueError(f'{key} 범위 {lo}~{hi}')
    return v


def now():
    return int(time.time())


def kst(ts=None):
    return datetime.fromtimestamp(ts if ts is not None else now(), KST).strftime('%Y-%m-%d %H:%M:%S')


def units(n, decimals=18):
    return fmt(Decimal(n).scaleb(-int(decimals)))


def fmt(v):
    s = format(v, 'f')
    return s.rstrip('0').rstrip('.') if '.' in s else s


def pack(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'), default=str, allow_nan=False)


def canon(s):
    return s.lower() if EVM_ADDR.fullmatch(s) else s


def labels():
    f = ROOT / 'labels.json'
    return json.loads(f.read_text()) if f.exists() else {}


def explorer(chain, tx):
    from .chains import EVM
    base = {'solana':'https://solscan.io/tx/', 'tron':'https://tronscan.org/#/transaction/',
            'xrp':'https://xrpscan.com/tx/'}.get(chain, EVM.get(chain, {}).get('explorer'))
    return base + tx if base and tx and tx != NA else NA
