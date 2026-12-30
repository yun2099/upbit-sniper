"""Public ERC-20 inventory plus payment and call history. Dedupe and retain cursors."""
from .capture import *
from ..providers import scout_page,token_page
from ..config import EVM_ADDR
from collections import Counter
L2=('base','arb','op','pol','world')
def wallets(conn):
    rows=list(csv.DictReader((PARENT/'Upbit-Gas-Wallets-20261230.csv').open(encoding='utf-8-sig')))
    events=[r[0] for r in conn.execute("select address from wallets where role='event'")]
    old=[r['지갑'].lower() for r in csv.DictReader((PARENT/'reports/discovered_event_gas_wallets.csv').open(encoding='utf-8-sig'))]
    new=[r[0] for r in conn.execute("select distinct address from wallets where role in ('gas_receiver','relay') and active and source not like '16:36%' order by ts desc") if EVM_ADDR.fullmatch(r[0])]
    multi=[r['수신 지갑'].lower() for r in rows if int(r['확인 체인 수'])>1]
    return events,old,new,multi,rows

def one(c,limit):
    conn=db.connect(initialize=False)
    events,old,new,multi,rows=wallets(conn)
    core=[r[0] for r in conn.execute("select distinct address from wallets where chain=? and role in ('gas','hot','main','cold')",(c,))]
    native={'arb':'Arbitrum','base':'Base','op':'Optimism','pol':'Polygon','world':'World','eth':'Ethereum','linea':'Linea','avax':'Avalanche'}
    same=[v['수신 지갑'].lower() for v in rows if native[c].lower() in v['체인'].lower()]
    src=list(dict.fromkeys(events+core+new+old+same+multi+[v['수신 지갑'].lower() for v in rows]))
    key='index-'+c
    h=HTTP()
    out=R/(key+'.jsonl')
    done=set()
    if out.exists():
        for l in out.open():
            d=json.loads(l)
            if d['complete']:done.add((d['address'],d['kind']))
    oldstats=load(key) if (R/(key+'.json')).exists() else {}
    def update():
        d=stats(h)
        for k in ('requests','failures'): d[k]+=oldstats.get(k,0)
        save(key,d)
    minimum=load('targets')[c]['start']
    for i,addr in enumerate(src[:limit]):
        kinds=['tokens']
        if c in L2 and (addr in events+core+new+old or i<10):
            kinds+=['transactions','token-transfers']
        for kind in kinds:
            if (addr,kind) in done:continue
            page={}
            items=[]
            complete=False
            error=''
            try:
                while True:
                    if c in ('eth','avax','linea'):
                        part,page=token_page(h,c,addr,page)
                        items+=part
                    else:
                        v=scout_page(h,c,addr,kind,page)
                        page=v.get('next_page_params')
                        part=v['items']
                        if kind=='tokens':
                            items+=[r['token'].get('address_hash') or r['token']['address'] for r in part]
                        else:
                            items.extend({k:r.get(k) for k in ('block_number','timestamp','hash','transaction_hash','method','raw_input','value','total','status')}|
                                         {k:(r.get(k) or {}).get('hash') for k in ('from','to')}|
                                         {'token':(r.get('token') or {}).get('address_hash')} for r in part)
                            if part and part[-1].get('block_number',0)<minimum:page=None
                    if not page:
                        complete=True
                        break
                    if len(items)>=500:
                        error='page cap'
                        break
            except Exception as exc:
                error=str(exc)[:120]
            with out.open('a') as f:
                print(pack(dict(address=addr,kind=kind,complete=complete,items=items,error=error,at=kst())),file=f)
            update()
            if i<4 or error:print(c,i,kind,len(items),error,flush=True)
            if 'cooldown' in error or '403' in error or (error and h.failures>=6):return
    conn.close()
if __name__=='__main__':
    chains=sys.argv[2:] or L2+('eth','avax','linea')
    with ThreadPoolExecutor(len(chains)) as p:
        list(p.map(lambda c:one(c,int(sys.argv[1])),chains))
