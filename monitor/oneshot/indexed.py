"""Complement full RPC scans with paginated, address-filtered SQD streams."""
from .portal import *
from ..scanner import integer
from ..config import EVM_ADDR
from ..engine import FUNDS,DIRECT
from ..verify import TRANSFER
from .. import runner
def indexed(c,lo,hi,aa,key,headers):
    out=[]
    for i in range(0,len(aa),900):
        k=key+'-'+str(i//900)
        if not (R/(k+'-rows.json')).exists() or load(k+'-in')!=aa[i:i+900]:
            collect(c,k,aa[i:i+900],lo,hi,headers and i==0)
        if not (R/(k+'-rows.json')).exists():raise RuntimeError(k)
        rows=load(k+'-rows')
        if rows[-1]['header']['number']!=hi:raise RuntimeError('index lag')
        out.extend(rows)
    return out

def run_index(c):
    conn=db.connect(initialize=False)
    ref=load('targets')[c]
    lo,hi=ref['start'],ref['target']
    aa=address_list(conn,c)
    key='matched-'+c
    if (R/(key+'-in.json')).exists():aa=load(key+'-in')
    else:save(key+'-in',aa)
    rows=indexed(c,lo,hi,aa,key,True)
    headers={v['header']['number']:v['header'] for v in rows}
    if len(headers)!=hi-lo+1 or headers[hi]['hash']!=ref['hash']:raise RuntimeError('index head mismatch')
    for v in rows:
        if headers[v['header']['number']]!=v['header']:raise RuntimeError('fork')
    hits={v['header']['number'] for v in rows if v.get('transactions') or v.get('logs')}
    print('matched blocks',c,len(hits),flush=True)
    h=HTTP()
    rpc=RPC(c,h)
    if c=='arb':rpc.urls=rpc.urls[1:]+rpc.urls[:1]
    eng=Engine(conn,c,markets.Markets(conn))
    if not eng.m.ready: raise RuntimeError('feed')
    def cursor():return conn.execute('select cursor from chains where chain=?',(c,)).fetchone()[0]
    expanded=set(aa)
    extra=0
    checked=[]
    statskey='work-'+c
    prior=load(statskey) if (R/(statskey+'.json')).exists() else {}
    checked[:]=prior.get('replayed',[])
    h.requests=prior.get('requests',0)
    h.failures=prior.get('failures',0)
    h.errors=prior.get('errors',[])
    def update():
        save(statskey,dict(**stats(h),cursor=cursor(),hits=len(hits),replayed=checked,expand=extra,wallets=len(expanded)))
    try:
        while cursor()<hi:
            n=cursor()+1
            current=set(eng.w)|{a for a,t in eng.tokens}
            if current-expanded:
                new=sorted(current-expanded)
                extra+=1
                later=indexed(c,n,hi,new,'follow-'+c+'-'+str(n),False)
                for v in later:
                    j=v['header']['number']
                    if v['header']['hash']!=headers[j]['hash']:raise RuntimeError('follow fork')
                    if v.get('transactions') or v.get('logs'):hits.add(j)
                expanded.update(new)
            if n in hits:
                try:
                    scanner.evm_range(rpc,eng,n,n)
                except RuntimeError:
                    time.sleep(20)
                    if cursor()==n-1: scanner.evm_range(rpc,eng,n,n)
                checked.append(n)
                update()
            else:
                head=headers[n]
                prev=conn.execute('select hash from blocks where chain=? and n=?',(c,n-1)).fetchone()
                if not prev or prev[0]!=head['parentHash']:raise RuntimeError('prior header mismatch')
                eng.process([],n,head['timestamp'],head['hash'])
            if cursor()>n:eng=Engine(conn,c,eng.m)
        update()
        print('complete',c,cursor(),flush=True)
    finally:
        update()
        conn.close()
if __name__=='__main__':
    def wrapper(c):
        try:run_index(c)
        except Exception:traceback.print_exc()
    with ThreadPoolExecutor(3) as p:list(p.map(wrapper,sys.argv[1:]))
