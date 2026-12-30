"""Historical inbound transfers from a contract and recipient-filtered public index."""
from .inventory_checks import *
import re

def classify(x):
    s=(x.get('asset') or '').strip()
    name=x.get('name') or ''
    if s==NA:return NA
    if (not s.isascii() or not name.isascii() and re.search(r'[\u200b-\u200f\u202e\u0430-\u044f\U0001f300-\U0001ffff]',name)):
        return '유니코드·사칭 의심'
    if re.search(r'https?[:/]|www\.|\.(?:com|net|io|win|cfd|xyz|app|rest|club|org|finance|vip|top|click|fun|info|shop|website|site|link|me|live|mom|co|cc|us|space|ink|lol|icu|pro|one|biz|digital|best|today|vip|ai|sbs|art|online|world|wtf|trade|cash|gift|pics|run|market|money|tech|exchange|vip|lat|pw|dev|claim|eth|ru|rocks|bid|quest|bond|work|zone|claim|cloud|team|plus|sh|im|xyz|network|ws|review|fi)\b|\b(?:airdrop|redeem|voucher|visit|claim|bonus|reward|winner|coupon|giveaway|free mint|prize|check site)\b',s+' '+name,re.I):
        return '홍보·에어드롭 유도'
    if markets.suspicious(s):return '비표준 기호'
    return ''

def potential(c):
    if not exists('verified-'+c):return []
    d=read('verified-'+c)
    md=d['meta']
    feeds=read('feeds-first')
    symbols={x['market'].split('-')[-1] for x in feeds['markets']}
    hot=set(read('plan')['hot'].get(c,[]))
    return [(a,t) for a,t,v,n in d['values'] if v and int(v) and t in md and md[t]['asset'].upper() not in symbols|markets.WRAPPED and not classify(md[t]) and a not in hot]
def request(c,h,addresses,tokens,lo,hi):
    args=portal.evm(addresses)
    args.pop('transactions')
    args['logs']=[{'topic0':[TRANSFER],'address':tokens,'topic2':['0x'+a[2:].zfill(64) for a in addresses]}]
    return portal.stream(h,c,lo,hi,args)
def test(c):
    keys=potential(c)
    if not keys:return
    aa=sorted({a for a,t in keys})[:100]
    tt=sorted({t for a,t in keys})[:150]
    h=HTTP()
    hi=read('tips-first')[c]['target']
    lo=1
    key='trial-'+c
    v=[]
    try:
        args=portal.evm(aa)
        args.pop('transactions')
        args['logs']=[{'topic0':[TRANSFER],'address':tt,'topic2':['0x'+a[2:].zfill(64) for a in aa]}]
        v=h.request(portal.BASE+portal.DS[c]+'/stream',dict(args,fromBlock=lo,toBlock=hi),ndjson=True,timeout=60,tries=1)
        print(kst(),c,'trial',len(aa),len(tt),len(v),v[-1]['header']['number'],hi,flush=True)
        save(key,dict(query=args,rows=v))
    except Exception as e:print(c,type(e).__name__,h.errors,flush=True)
    finally:audit(h,c,key)
if __name__=='__main__' and sys.argv[1]=='test':
    for c in sys.argv[2:]:test(c)

def sample(c):
    h=HTTP()
    aa=sorted({a for a,t in potential(c)})[:250]
    tt=sorted({t for a,t in potential(c)})[:550]
    hi=read('tips-first')[c]['target']
    for step in (70000,900000,4000000):
        start=time.monotonic()
        try:
            doc=portal.evm(aa)
            doc.pop('transactions')
            doc['logs']=[{'topic0':[TRANSFER],'address':tt,'topic2':['0x'+a[2:].zfill(64) for a in aa]}]
            rows=h.request(portal.BASE+portal.DS[c]+'/stream',dict(doc,fromBlock=hi-step,toBlock=hi),ndjson=True,timeout=45,tries=1)
            print(c,step,len(rows),rows[-1]['header']['number']-(hi-step),round(time.monotonic()-start,1),flush=True)
        except Exception as e:print(c,step,h.errors[-1:],flush=True)
        time.sleep(1.5)
    audit(h,c,'range-test')
if __name__=='__main__' and sys.argv[1]=='sample':
    for c in sys.argv[2:]:sample(c)
