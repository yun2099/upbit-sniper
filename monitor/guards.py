"""Find identical airdrop-sized balances, and require fresh confirmations before exclusion."""
from collections import defaultdict
from decimal import Decimal
import json
from . import db
from .config import PARENT, EVM_ADDR, NA, pack
from .verify import batch_balances


def index_controls(conn):
    if db.get(conn,'control_index'):
        return
    # Prior public lists select controls only. Never trust them as real-time balances.
    groups=defaultdict(list)
    for f in (PARENT/'data/routes/hold').glob('0x*.json'):
        if not EVM_ADDR.fullmatch(f.stem):
            continue
        try:
            for x in json.loads(f.read_text()):
                t=x['tokenAddress'].lower()
                q=str(int(x['tokenQuantity']))
                if EVM_ADDR.fullmatch(t) and q!='0':
                    groups[t,q].append(f.stem.lower())
        except (ValueError,KeyError,TypeError):
            continue
    with conn:
        for (t,q),aa in groups.items():
            if len(set(aa))>=5:
                db.put(conn,'group:eth:'+t+':'+q,sorted(set(aa))[:12])
        db.put(conn,'control_index',True)


def dust_controls(rpc,eng,e,n):
    if not e.get('verified') or not e.get('snapshot') or e.get('alpha')=='등록':
        return
    if Decimal(e['amount'])>10 or e.get('liquidity') not in (None,'0',NA):
        return
    t=e['token']
    key=f"group:{eng.c}:{t}:{e['raw']}"
    hints=set(db.get(eng.db,key,[]))
    hints.update(r[0] for r in eng.db.execute('''SELECT address FROM balances WHERE chain=?
                    AND token=? AND raw=? LIMIT 10''',(eng.c,t,e['raw'])))
    hints.discard(e['dst'])
    if len(hints)<4:
        return
    pairs=[(a,t) for a in sorted(hints)[:8]]
    values=batch_balances(rpc,pairs,n)
    e['controls']=[a for (a,_),raw in zip(pairs,values) if str(raw)==e['raw']]
    if len(e['controls'])>=4:
        e['dust']=True
        e['control_block']=n


def review_baselines(rpc,eng,n):
    """Recheck old snapshot alerts after tightening a rule. Never synthesize a notification."""
    for r in eng.db.execute("""SELECT * FROM alerts WHERE chain=? AND kind='잔액 관측'
                               AND grade='WATCH' ORDER BY ts DESC LIMIT 25""",(eng.c,)).fetchall():
        e=json.loads(r['detail'])
        if not e.get('snapshot') or e.get('reviewed'):
            continue
        eng.m.check_identity(eng.c,e)
        dust_controls(rpc,eng,e,n)
        e['reviewed']=True
        grade,kind,reason=eng.rank(e,False,'잔액 관측')
        with eng.db:
            eng.db.execute("""UPDATE alerts SET grade=?,reason=?,krw=?,detail=? WHERE id=?""",
                           (grade,reason,e.get('krw',NA),pack(e),r['id']))
