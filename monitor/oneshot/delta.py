"""Compare receipts and complete Transfer deltas, preserving failures as unknown."""
from .followup_graph import *
from ..verify import aggregate,MC,unpack,valid_delta

def getmany(rpc,calls,limit,problems):
    def batch(xs):
        try:
            if len(xs)==1:return [rpc.call(*xs[0])]
            doc=rpc.send([rpc.body(m,p,i) for i,(m,p) in enumerate(xs)],True,True)
            return doc
        except Exception as e:
            if len(xs)>1 and len(problems)<6:
                j=len(xs)//2
                return batch(xs[:j])+batch(xs[j:])
            problems.append([len(xs),type(e).__name__])
            return [None]*len(xs)
    for chunk in chunks(calls,limit):
        if len(problems)>=12:yield from [None]*len(chunk)
        else:yield from batch(chunk)

def net_check(c,tag):
    file='evidence-'+c
    d=read('flow-'+tag+'-'+c)
    h=HTTP()
    issues=[]
    rpc=public(c,h)
    saved=read(file) if exists(file) else {}
    try:
        for u in rpc.urls:h.buckets.setdefault(u.split('/')[2],Bucket(1.65))
        def key(x):return x['tx']+'-'+str(x['idx'])
        perblock=defaultdict(list)
        for l in d['logs']:
            if saved.get(key(l),{}).get('state') in ('ok','mismatch','invalid'):continue
            perblock[l['n']].append(l)
        for group in chunks(sorted(perblock),48):
            calls=[]
            pools={}
            for n in group:
                items=perblock[n]
                tt=sorted({l['token']for l in items})
                calls.append(('eth_getLogs',[dict(fromBlock=hex(n),toBlock=hex(n),address=tt if len(tt)>1 else tt[0],topics=[TRANSFER])]))
                pairs=sorted({(a,x['token'])for x in items for a in (x['src'],x['dst'])if a!=ZERO})
                pools[n]=pairs
                for q in (n-1,n):
                    args=[(t,balance_data(a))for a,t in pairs]
                    if q==n:args+=[(t,'18160ddd')for t in tt]
                    calls.append(('eth_call',[dict(to=MC,data=aggregate(args)),hex(q)]))
            docs=list(getmany(rpc,calls,9,issues))
            for n,logs,prev,nxt in zip(group,docs[::3],docs[1::3],docs[2::3]):
                pairs=pools[n]
                items=perblock[n]
                tt=sorted({x['token'] for x in items})
                try:
                    if logs is None or any(x['blockHash']!=items[0]['bh'] for x in logs):raise ValueError()
                    rows,net=parse_logs(logs)
                    seen={(x['tx'],x['idx'],x['src'],x['dst'],x['token'],x['raw']):x for x in rows}
                    before=dict(zip(pairs,unpack(prev,len(pairs))))
                    aft=unpack(nxt,len(pairs)+len(tt))
                    after=dict(zip(pairs,aft))
                    supply=dict(zip(tt,aft[len(pairs):]))
                except Exception as e:
                    for x in items:saved[key(x)]=dict(state='unknown')
                    continue
                for x in items:
                    t=x['token']
                    exact=seen.get(tuple(x[u]for u in ('tx','idx','src','dst','token','raw')))
                    a0=[a for a in (x['src'],x['dst'])if a!=ZERO]
                    state='ok'
                    balances={a:[str(z) if z!=None else NA for z in (before[a,t],after[a,t],net[t,a])]for a in a0}
                    if not exact:state='missing'
                    elif supply[t]==None or any(None in (before[a,t],after[a,t]) for a in a0):state='unknown'
                    elif not supply[t] or int(x['raw'])>supply[t] or not any(net[t,a] for a in a0):state='invalid'
                    elif any(not valid_delta(before[a,t],after[a,t],supply[t],net[t,a])for a in a0):state='mismatch'
                    saved[key(x)]=dict(state=state,balances=balances,supply=str(supply[t])if supply[t]!=None else NA,batch=exact['batch_size'] if exact else None)
            save(file,saved)
        save(file,saved)
        print(c,tag,len(perblock),Counter(x['state']for x in saved.values()),'issues',len(issues),h.errors[:1],flush=True)
    except Exception as e:print(c,type(e).__name__,traceback.extract_tb(e.__traceback__)[-1].lineno,flush=True)
    finally:audit(h,c,'net-'+tag,dict(issues=issues))
if __name__=='__main__':
    with ThreadPoolExecutor(6) as pool:list(pool.map(lambda c:net_check(c,sys.argv[1]),sys.argv[2:]or CORE))
