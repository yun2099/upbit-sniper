"""Prune native and ERC20 branches independently and retain evidence for the one-shot."""
from .precedent import *
from ..bridges import parse_bridge,is_bridge
from ..engine import FUNDS,CEX,relay_ok,neat
from ..scanner import bridge_amount,prior_sender
from ..verify import prove
from .alchemy import SEED
from decimal import Decimal as D

def seq(tag):
    allparts=['first','second','last','tail']
    return allparts[:allparts.index(tag)+1]
def pos(t):
    return (t['n'],integer(t.get('transactionIndex',0)))
def gas_amount(c,v):
    return (D('0.000001' if c=='arb' else '0.00002')<=D(v)<=D('.001') or (c=='kaia' and D(v)==D('.0017875')))
def validate_receipts(rpc,txs,issues):
    good={}
    for group in chunks(list(txs),12):
        try:
            rc=rpc.batch([('eth_getTransactionReceipt',[k])for k in group])
            for k,r in zip(group,rc):
                if r['blockHash']!=txs[k]['bh'] or r['transactionHash']!=k:raise ValueError()
                if integer(r['status'])==1:good[k]=r
        except Exception as e:issues.append(['receipt',type(e).__name__,group])
    return good
def analyze(c,tag):
    h=HTTP()
    q=connection()
    m=markets.Markets(q)
    issues=[]
    try:
        roles=db.wallets(q,c)
        pool=set(x[0] for x in q.execute("select address from wallets where chain=? and role in ('hot','pool_watch','main','cold','gas')",(c,)))
        gas=set(x[0] for x in q.execute("select address from wallets where chain=? and role='gas'",(c,)))
        event={a for a,v in roles.items() if 'event' in v}
        old={a:v['relay'] for a,v in roles.items() if 'relay' in v}
        if (BASE/('graph-'+c+'-data.json')).exists():
            for a,v in read('graph-'+c+'-data',BASE)['watch'].items():
                if v['nonce']<=50 and not v['code']:
                    old.setdefault(a,dict(hop=v['hop'],ts=v['ts'],path=v['from']+' → '+a,amount=v['amount'],kind=v['kind']))
        if c=='eth':
            for a in read('nonce-eth-data',BASE)['targets']:
                old.setdefault(a,dict(hop=1,ts=read('targets',BASE)['eth']['ts'],path=a))
        for a,d in old.items():
            inc=q.execute("select * from paths where chain=? and dst=? and token='' and kind in ('핫월렛 출금','릴레이') order by ts desc limit 1",(c,a)).fetchone()
            if inc:old[a]=dict(d,amount=inc['amount'],ts=inc['ts'])
        seen=set(read('plan')['universe'])|pool
        tx,logs={},{}
        lo=read('tips-first')[c]['start']
        hi=read('tips-'+tag)[c]['target']
        rpc=public(c,h)
        for part in seq(tag):
            k=part+'-rows-'+c
            raw=read(k)
            xt,xl=parse(raw,0)
            if c in ('world','kaia'):
                found=validate_receipts(rpc,xt,issues)
                xt={k:v for k,v in xt.items() if k in found}
            tx.update(xt)
            logs.update(xl)
        pro={}
        active={}
        incoming={}
        watch={}
        edges=[]
        gas_legs=[]
        extra=set()
        indexed=set.intersection(*(set(read(part+'-rows-'+c+'-addresses')) for part in seq(tag)))
        def extend(aa):
            addresses=sorted(set(aa)-indexed)
            if not addresses:return
            if c in INDEX:
                for group in chunks(addresses,600):
                    for attempt in range(3):
                        try:
                            rows=slice_query(h,c,group,lo,hi,False)
                            xt,xl=parse(rows,0)
                            tx.update(xt)
                            logs.update(xl)
                            indexed.update(group)
                            extra.update(group)
                            break
                        except Exception as e:
                            if attempt==2:issues.append(['extend',type(e).__name__,group])
                            else:time.sleep(3)
            else:
                for part in seq(tag):
                    b=read('tips-'+part)[c]
                    for j in range(b['start'],b['target']+1,20):
                        raw=read(part+'-rows-'+c+'-'+str(j))
                        for row in raw:
                            row['transactions']=[x for x in row['transactions'] if x['from'] in addresses]
                            row['logs']=[x for x in row['logs'] if any('0x'+s[-40:] in addresses for s in x['topics'][1:3])]
                        xt,xl=parse(raw,0)
                        ok=validate_receipts(rpc,xt,issues)
                        tx.update({k:t for k,t in xt.items()if k in ok})
                        logs.update(xl)
                indexed.update(addresses)
        def check(addrs):
            for batch in chunks(sorted(set(addrs)-pro.keys()),12):
                try:pro.update(profile(rpc,batch,hi))
                except Exception as e:
                    try:
                        for a in batch:
                            pro.update(profile(rpc,[a],hi))
                    except Exception:issues.append(['profile',type(e).__name__,batch])
        def low(a):return a in pro and not pro[a][1] and pro[a][0]<=50 and a not in pool|CEX|{ZERO}
        def mark(a,hop,ts,path,role):
            if a not in active or (hop,ts)<(active[a]['hop'],active[a]['ts']):active[a]=dict(hop=hop,ts=ts,path=path,role=role)
        check(old)
        if (BASE/('graph-'+c+'-data.json')).exists():
            for a,v in read('graph-'+c+'-data',BASE)['watch'].items():
                if v['nonce']<=50 and not v['code']:
                    old.setdefault(a,dict(hop=v['hop'],ts=v['ts'],path=v['from']+' → '+a,amount=v['amount'],kind=v['kind']))
        if c=='eth':
            for a in read('nonce-eth-data',BASE)['targets']:
                old.setdefault(a,dict(hop=1,ts=read('targets',BASE)['eth']['ts'],path=a))
        for a,d in old.items():
            if low(a) and 1<=d['hop']<=6:mark(a,d['hop'],d['ts'],d['path'],'기존 릴레이')
        allnative=[x for x in tx.values()if x['from'] in pool and integer(x['value'])>0]
        toplogs=[x for x in logs.values()if x['src'] in pool and x['dst']!=ZERO and x['tx'] in tx and tx[x['tx']]['from']==x['src']]
        check([x['to']for x in allnative]+[x['dst']for x in toplogs])
        for t in sorted(allnative,key=pos):
            a,b=t['from'],t['to']
            qty=units(integer(t['value']))
            gasleg=a in gas and gas_amount(c,qty)
            why='직접 계약·자체·기관' if b in pool|CEX or is_bridge(c,b) or pro.get(b,[0,None])[1] else 'EOA 미확인' if b not in pro else '가스 지급' if gasleg else '핫월렛 출금' if low(b) else '활동 상한 초과'
            path=a+' → '+b
            leg=dict(t,kind=why,hop=1,amount=qty,path=path)
            edges.append(leg)
            if why=='가스 지급':gas_legs.append(leg)
            if why in ('가스 지급','핫월렛 출금'):
                watch[b]=leg
                if low(b):mark(b,1,t['ts'],path,why)
        for l in sorted(toplogs,key=lambda x:x['ts']):
            b=l['dst']
            if low(b):mark(b,1,l['ts'],l['src']+' → '+b,'토큰 출금 수신')
        extend(set(watch)|set(active))
        hops=Counter()
        for hop in range(1,7):
            stage={a:d for a,d in active.items() if d['hop']==hop}
            hops[hop]=len(stage)
            if not stage or hop==6:continue
            relay=[]
            for a,d in stage.items():
                prev=watch.get(a,old.get(a,{}))
                if not prev.get('amount') or prev.get('kind')=='가스 지급':continue
                later=[x for x in tx.values()if x['from']==a and integer(x['value'])>0 and 0<=x['ts']-prev['ts']<=86400 and (not prev.get('n') or pos(x)>pos(prev))]
                if relay_ok(prev['amount'],[units(integer(x['value']))for x in later],hop):
                    relay.extend(later)
            check([t['to'] for t in relay])
            for t in relay:
                a,b=t['from'],t['to']
                path=stage[a]['path']
                if b in path.split(' → ') or not low(b):continue
                trail=path+' → '+b
                leg=dict(t,kind='릴레이',amount=units(integer(t['value'])),hop=hop+1,path=trail)
                edges.append(leg)
                watch[b]=leg
                mark(b,hop+1,t['ts'],trail,'릴레이')
            # Discover token pass-through only for a contract actually received by this branch.
            ins=defaultdict(list)
            for l in logs.values():
                if l['dst'] in stage and (l['src'] not in pool or (l['tx'] in tx and tx[l['tx']]['from']==l['src'])) and l['ts']>=stage[l['dst']]['ts']:ins[l['dst'],l['token']].append(l)
            candidates=[]
            for l in logs.values():
                a,t=l['src'],l['token']
                if l['tx'] not in tx or tx[l['tx']]['from']!=a or (a,t) not in ins or not any(x['ts']<=l['ts'] for x in ins[a,t]):continue
                if l['dst'] in (ZERO,a) or l['dst'] in pool|CEX:continue
                candidates.append(l)
            check([l['dst'] for l in candidates])
            for l in candidates:
                if low(l['dst']) and l['dst'] not in stage[l['src']]['path'].split(' → '):
                    mark(l['dst'],hop+1,l['ts'],stage[l['src']]['path']+' → '+l['dst'],'토큰 재이동')
            extend(active)
        calls={txid:t for txid,t in tx.items() if t['from'] in active and t['ts']>=active[t['from']]['ts']}
        receipts=validate_receipts(rpc,calls,issues)
        bridges=[]
        for k,r in receipts.items():
            v=calls[k]
            b=parse_bridge(c,v,r,set(m.networks) or {r['net_type']for r in read('feeds-first')['networks']})
            if b:
                bridge_amount(rpc,c,b,v['n'])
                bridges.append(dict(tx=k,src=v['from'],dst=v['to'],ts=v['ts'],n=v['n'],details=b))
        for x in logs.values():x['idx']=integer(x['idx'])
        ls=sorted(logs.values(),key=lambda x:(x['n'],x['idx']))
        ts=sorted({l['token']for l in ls})
        md={}
        for g in chunks(ts,20):
            try:md.update(token_meta(rpc,g,hi))
            except Exception as e:issues.append(['metadata',type(e).__name__,g])
        for v in md.values():
            for fld in ('asset','name'):v[fld]=markets.clean(v[fld])
        out=dict(start=lo,tip=hi,gas=sorted(gas),pool=sorted(pool),profiles=pro,active=active,native=edges,
            new=sorted((set(watch)|set(active))-seen),extra=sorted(extra),hops=hops,calls=list(calls),checked=list(receipts),bridges=bridges,
            tx=tx,logs=ls,meta=md,issues=issues)
        save('flow-'+tag+'-'+c,out)
        print(c,'top',len(allnative),len(toplogs),'gas',len(gas_legs),'activity',hops,'logs',len(ls),'bridges',len(bridges),'new',len(out['new']),'issues',len(issues),flush=True)
    except Exception as e:
        print(c,'error',type(e).__name__,[(v.name,v.lineno) for v in traceback.extract_tb(e.__traceback__)[-4:]],flush=True)
    finally:
        q.close()
        audit(h,c,'graph-'+tag)
if __name__=='__main__':
    tag=sys.argv[1]
    with ThreadPoolExecutor(7) as pool:list(pool.map(lambda c:analyze(c,tag),sys.argv[2:] or CORE))
