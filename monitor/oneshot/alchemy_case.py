"""Build a period-scoped DB without moving a single live cursor."""
from .alchemy_ledger import *
from ..engine import row
from .followup_graph import gas_amount
from . import snapshot
from .. import runner
def audit_tables():
    a=defaultdict(Counter)
    for r in map(json.loads,(OUT/'public-http.jsonl').open()):
        z=a[r['chain'],'public',r['task']]
        z['requests']+=r['requests'];z['failures']+=r['failures']
        for j in ('403','429'):z[j]+=r['status'].get(j,0)
    for stamp,c,m,st,err in map(json.loads,(OUT/'token-http.jsonl').open()):
        z=a[c,'Alchemy',m]
        z['requests']+=1;z['failures']+=err!='ok' or st!=200
        z['403']+=st==403;z['429']+=st==429 or err=='rpc_429'
    data=[dict(chain=c,provider=p,task=task,requests=z['requests'],failures=z['failures'],http403=z['403'],http429=z['429'])for (c,p,task),z in sorted(a.items())]
    write('http_audit',data)
    def keys(group):
        return {k:sum(x[k]for x in group)for k in ('requests','failures','http403','http429')}
    keyed=keys([x for x in data if x['provider']=='Alchemy'])
    costs=Counter()
    for r in data:
        if r['provider']=='Alchemy':costs[r['task']]+=r['requests']
    return dict(total=keys(data),keyed=keyed,methods=costs,**{c:keys([x for x in data if x['chain']==c])for c in ('shared',*C,'zksync')})
def add(q,c,x,kind,track,hop,reason='',gap=None,path=None):
    src=x['src'];dst=x['dst'];token=x.get('token','')
    key=c+':'+x['tx']+':'+str(x['idx'])
    trail=path or src+' → '+dst
    tx=x['tx']
    common=dict(id=key,ts=x['ts'],chain=c,track=track,hop=hop,amount=x['amount'],tx=tx,link=explorer(c,tx),path=trail,kind=kind)
    row(q,'paths',dict(**common,src=src,dst=dst,asset=x['asset'],token=token,block=x.get('n',x.get('block')),elapsed=gap))
    if reason:
        detail={k:v for k,v in x.items()if k in ('block','n','proof','balances','raw','supply','name','nonce','code','status','batch')}
        row(q,'alerts',dict(**common,token=token or NA,grade='IGNORED',symbol=x['asset'],name=x.get('name',NA),krw=NA,liquidity=NA,volume=NA,alpha=x.get('alpha',NA),wallet=dst,reason=reason,detail=pack(detail),sent='local'))
def flows(q,m,tag):
    gs=[];new=[];unpriced=[];legs={};proof=[];bridge=[];case_relay=[]
    base=read('plan')
    for c in CORE:
        stats=Counter()
        d=read('flow-'+tag+'-'+c)
        md=d['meta'];tx=d['tx']
        pool=set(d['pool'])
        act=d['active'];gas=[];nw=set(d['new'])
        evidence=read('evidence-'+c)if exists('evidence-'+c)else {}
        events=set(base['event'])
        for a,r in act.items():
            if r['role']!='기존 릴레이' or not q.execute("select 1 from wallets where chain=? and address=? and role='relay'",(c,a)).fetchone():
                db.add(q,c,'relay',a,'저활동 · '+r['role'],r['hop'],r['ts'],r['path'])
            if a in nw:
                new.append(dict(chain=c,address=a,kst=kst(r['ts']),role=r['role'],hop=r['hop'],path=r['path'],nonce=d['profiles'][a][0]))
            case_relay.append(dict(chain=c,address=a,hop=r['hop'],kst=kst(r['ts']),role=r['role'],nonce=d['profiles'][a][0],path=r['path'],calls=sum(tx[k]['from']==a for k in d['checked'])))
        refund=set()
        for t in sorted(d['native'],key=lambda x:x['ts']):
            a,b=t['from'],t['to']
            x=dict(src=a,dst=b,n=t['n'],ts=t['ts'],idx=-1,tx=t['hash'],asset=EVM[c]['native'],amount=t['amount'])
            pay=t['kind']=='가스 지급'
            why=''
            if pay:
                gas.append(t)
                db.add(q,c,'gas_receiver',b,'가스 지급 관측 · '+a,1,t['ts'],t['path'])
                if b in nw and b not in act and not any(z['address']==b and z['chain']==c for z in new):
                    new.append(dict(chain=c,address=b,kst=kst(t['ts']),role='가스 지급',hop=1,path=t['path'],nonce=d['profiles'].get(b,[NA])[0]))
            elif t['kind'] in ('직접 계약·자체·기관','활동 상한 초과','EOA 미확인'):why=t['kind']
            elif c=='eth'and D(t['amount'])==D('0.12'):
                stats['eth12']+=1
                back=[z for z in tx.values()if z['from']==b and z['to']=='0x03f54240e0722811b654921bbfb7142c99fc15d8' and 0<=z['ts']-t['ts']<=900 and D('.1')<=D(units(integer(z['value'])))<D('.12')]
                if back:
                    for l in d['logs']:
                        if l['src']==b and 0<=l['ts']-t['ts']<=900 and any(v['dst']==b and v['src']==l['dst'] and v['token']==l['token'] and l['raw']==v['raw'] and v['ts']<=t['ts']for v in d['logs']):
                            refund.add(b)
                    if b in refund:why='0.12 ETH · 원송신자 반환과 공통 회수 확인'
            add(q,c,x,t['kind'],'T1'if pay else 'T2',t['hop'],why,path=t['path'])
        used=set();seen=set()
        tests=defaultdict(list)
        multi=defaultdict(list)
        gset={t['to']for t in gas}
        rawlogs=d['logs']
        for l in rawlogs:
            a,b,t=l['src'],l['dst'],l['token']
            e=evidence.get(l['tx']+'-'+str(l['idx']),{})
            z=md.get(t,{})
            sym=z.get('asset',NA)
            state=e.get('state','unknown')
            stats[state]+=1
            cat,why=identify(m,c,t,z)
            if sym=='LISTA' and c=='bsc' and exists('lista-follow') and l['tx']==read('lista-follow')['observed']['tx']:
                why='입금 후 298초 만에 동일 수량 전량 이동 · 이전과 같은 송신자와 목적지 · 고활동 지갑'
            ok=state=='ok' and check_amount(z,l['raw'])
            if (a in pool and (l['tx'] not in tx or tx[l['tx']]['from']!=a)):
                stats['unrelated']+=1
                why='핫월렛과 실제 거래 발신자 불일치 · 직접 출금 근거 제외'
                cat='스팸 의심'
            elif a in refund or b in refund:
                why='0.12 ETH 반환 경로';cat='제외'
            elif not ok:
                why+=(' · 블록 전후 불일치' if state in ('invalid','mismatch')else ' · 전후 대조 미완료')
            amount=units(l['raw'],z['decimals']) if z.get('decimals')!=None and z['decimals']<=77 else NA
            x=dict(l,asset=sym,amount=amount,name=z.get('name',NA),alpha=alpha(m,c,t),proof=state,**{k:e[k]for k in ('balances','supply','batch')if k in e})
            role=act.get(a) or act.get(b) or {}
            track='T1' if a in events|gset or b in events|gset or (not role and a not in pool) else 'T2'
            hop=role.get('hop',1)
            if a in events or b in events:stats['seed']+=1
            kind='토큰 이동'
            gap=None
            payments=[(i,t0)for i,t0 in enumerate(gas) if i not in used and t0['to']==a and 0<=l['ts']-t0['ts']<=300 and l['tx'] in tx and tx[l['tx']]['from']==a and t0['hash']!=l['tx'] and l['tx']not in seen]
            if payments and cat not in ('스팸 의심','제외') and state not in ('invalid','mismatch'):
                i,t0=payments[0]
                used.add(i);seen.add(l['tx'])
                gap=l['ts']-t0['ts']
                stats['paired']+=1;stats['fast']+=10<=gap<=60;stats['verified']+=int(bool(ok))
                stats['supported']+=cat=='기지원'
                if cat=='보류' and ok:stats['unlisted_sweep']+=1
                kind='가스 후 집금 추정'
                gs.append(dict(chain=c,wallet=a,gas_tx=t0['hash'],gas_kst=kst(t0['ts']),gas=t0['amount'],sweep_tx=l['tx'],kst=kst(l['ts']),seconds=gap,asset=sym,token=t,amount=amount,recipient=b,category=cat,proof=state))
            if cat=='보류' and ok:
                unpriced.append(dict(chain=c,wallet=b,src=a,token=t,symbol=sym,amount=amount,tx=l['tx'],kst=kst(l['ts']),kind=kind,track=track,hop=hop))
                if b not in pool and b in set(base['universe'])|gset|set(act):
                    group=tests[a,b,t]
                    stats['neat']+=sum(neat(k,amount)for k in group)
                    group.append(amount)
                if a in act or b in act:multi[t].append(x)
            proof.append(dict(chain=c,block=l['n'],tx=l['tx'],idx=l['idx'],token=t,symbol=sym,src=a,dst=b,kst=kst(l['ts']),raw=l['raw'],amount=amount,category=cat,proof=state,scope=e.get('scope','블록 전체 계약 로그'),supply=e.get('supply',NA),balances=pack(e.get('balances',{}))))
            add(q,c,x,kind,track,hop,why,gap)
        for t,ls in multi.items():
            for a in act:
                sent={x['dst']for x in ls if x['src']==a}
                received={x['src']for x in ls if x['dst']==a}
                stats['fanout']+=len(sent)>1
                stats['fanin']+=len(received)>1
                stats['token_hop']+=int(bool(sent and received))
        for item in d['bridges']:
            src=item['src'];info=item['details']
            if src in refund:continue
            eng=Engine(q,c,m)
            eng.height=item['n']
            eng.bridge(dict(item,idx=-2,bridge=info))
            bridge.append(item)
        stats.update(dict(sent=len(gas),wallets=len(gset),direct=sum(x['hop']==1 for x in d['native']),hops=len(act),checked=len(d['checked']),calls=len(d['calls']),bridges=len(d['bridges']),issues=len(d['issues']),new=len(nw),refund=len(refund),top=len(pool),logs=len(rawlogs),added=sum(x['kind']=='릴레이' for x in d['native'])))
        legs[c]=dict(**stats,byhop=d['hops'])
    if tag=='tail' and exists('lista-follow') and exists('flow-window-eth'):
        from .case_extensions import extra_data
        for r in gs:r['scope']='공통 구간'
        extra_data(q,m,add,gs)
    write('gas_sweeps',gs)
    write('new_since_1758',new,['chain','address','kst','role','hop','path','nonce'])
    write('transfer_proofs',proof)
    write('unlisted_movements',unpriced,'chain wallet src token symbol amount tx kst kind track hop'.split())
    write('relay_checks',case_relay)
    save('flow-stats',dict(legs=legs,new=len({x['address'] for x in new}),unlisted=unpriced,bridges=bridge,assets=Counter(x['asset']for x in gs)))
    return legs
def natives(q,m,tag):
    xr=Engine(q,'xrp',m)
    events=[]
    tr=[]
    for part in seq(tag):
        events+=read(part+'-events-xrp')
        tr+=read(part+'-events-tron')
    for e in sorted(events,key=lambda x:(x['block'],x['idx'])):
        xr.height=e['block']
        xr.xrpl(e)
    for e in tr:add(q,'tron',e,'확정 계정 이동','T2',1,m.exclude('tron',e['token'],e['asset'])or'귀속 미확인')
    sol=read('sol-full-data') if exists('sol-full-data')else []
    for x in sol:add(q,'solana',x,'SPL 이동','T2',1,m.exclude('solana',x['token'],x['asset']) or '귀속·진위 미확인')
    x=dict(ledger=len(events),tags=sum(e.get('destination_tag')is not None for e in events),trust=sum(e['xrpl']=='TrustSet'for e in events),
           pairs=sum('test_tx'in e for e in events),links=len(tr),sol=len(sol),payment=sum(e['xrpl']=='Payment'for e in events))
    save('native-stats',x)
    return x
def trial(tag,ref):
    q=db.connect(':memory:')
    before=db.connect(BASE/'snapshot.db',initialize=False)
    before.backup(q);before.close()
    m=reference(ref)
    with q:
        for k in ('paths','alerts','bridges','jobs','oneshot_summary','delivery','pending'):
            q.execute('delete from '+k)
        flow=flows(q,m,tag)
        native=natives(q,m,tag)
    print('trial',sum(v['sent']for v in flow.values()),sum(v.get('paired',0)for v in flow.values()),len(read('flow-stats')['unlisted']),native,flush=True)
    return q,m,flow,native
if __name__=='__main__':trial(sys.argv[1],sys.argv[2])

def summarize(tag,ref):
    q,m,flows0,native=trial(tag,ref)
    coverage,contracts,watch=ledgers(m)
    prior=db.connect(BASE/'snapshot.db',initialize=False)
    stop=read('tips-'+tag); start=read('tips-first')
    audit=audit_tables()
    agg=Counter()
    for d in flows0.values():agg.update({k:v for k,v in d.items() if isinstance(v,int)})
    confirmed=set()
    with q:
        existing={r[0]for r in q.execute('select distinct address from wallets where active=1')}
        for addr in {x['a'] for x in inventories()if x['complete']}-existing:
            db.add(q,'evm','observe',addr,'Alchemy 교차 대조 · 소유 미확인')
        for t,wallets in WATCH.items():
            obs=[v for v in watch if v['token']==t]
            if {x['wallet']for x in obs}!=wallets:continue
            old=dict(prior.execute("select * from alerts where token=? and grade='WATCH'",(t,)).fetchone())
            qty=sum(D(x['amount']) for x in obs);sym=obs[0]['symbol']
            v=obs[0]
            price=v['price_usd']
            amount=fmt(qty)
            unchanged=D(old['amount'])==qty
            old.update(ts=stop['eth']['ts'],amount=amount,kind='잔액 재검증',krw=format(qty*D(price)*m.rate,'.2f')if price!=NA else NA,
                       liquidity=v['liquidity_usd'],volume=v['volume_24h_usd'],alpha=v['alpha'],
                       reason=('직전 수량 유지' if unchanged else '직전 수량과 차이')+' · '+('본물량 경로 외 주소 제외' if t==LOC else '두 지갑만 집계, 경유량 중복 제외')+' · 귀속 미확인',
                       detail=pack({'대조 지갑':obs,'17:58 수량':prior.execute("select amount from alerts where token=? and grade='WATCH'",(t,)).fetchone()[0],'가격 시각':next(z['dex_time']for z in contracts if z['token']==t)}))
            row(q,'alerts',old)
            confirmed.add(sym)
        q.execute('create table contract_inventory(data text not null)')
        q.executemany('insert into contract_inventory values(?)',[(pack(d),) for d in contracts])
        for d in contracts:
            if d['category']=='WATCH':continue
            first=d['addresses'].split('\n')[0]
            t=d['token'];c=d['chain']
            row(q,'alerts',dict(id=c+':hold:'+t,ts=coverage[c]['end'],chain=c,track='T1',hop=0,
                wallet=first,token=t,symbol=d['symbol'],name=d['name'],amount=NA,krw=NA,liquidity=d['liquidity'],
                volume=d['volume'],alpha=d['alpha'],tx=NA,link=NA,path=first,grade='IGNORED',
                kind='보유 계약 · '+d['category'],reason=d['reason'],sent='local',
                detail=pack(dict(보유지갑수=d['holders'],대표주소=first,계약구분=d['outside'],잔액일치=d['verified']))))
        issued=kst()
        done=dict(audit=audit,active=len(set(x['a'] for x in inventories() if x['complete'])),flow=flows0,agg=dict(agg),native=native,coverage=coverage,heads=stop,starts=start,
                  stamp=issued,ref=ref,tag=tag,markets=len(m.markets),rates=str(m.rate),networks=len(m.networks),alpha=len(m.alpha),
                  grades=dict(q.execute('select grade,count(*) from alerts group by grade')),watch=sorted(confirmed))
        done['sum']={k:sum(v.get(k,0)for v in coverage.values())for k in ('done','plan','unmet','pri','pri_ok','rest','rest_ok','pairs','rpc','positive','matched','bad','different','tokens','outside','fixed','fixed_pairs','quoted','hist','unlisted','unlisted_in','unlisted_sender','unregistered','controls','meta','verified_contracts','all_tokens')}
        sums=done['sum']
        for key in ('positive_missing','positive_rechecked','unlisted_priced','outside_core','out_verified','late','late_supported'):
            sums[key]=sum(v.get(key,0) for v in coverage.values())
        from .notice_review import delist_index
        termination=delist_index()
        write('notice_checks',[dict(symbol=sym,notice_id=idx,url='https://upbit.com/service_center/notice?id='+str(idx),
                                    rule='지원 종료·일부 마켓 종료 기호 중복 대조용. 계약 동일성은 별도 검증') for sym,idx in sorted(termination.items())])
        blocks={}
        for c in (*C,'zksync'):
            d=coverage.get(c)
            info=audit[c]
            if d:
                db.progress(q,c,'전체 잔액',d['done'],d['plan'],d['unmet'],f"양수 계약 {d.get('tokens',0):,}개 · 기존 지정 밖 {d.get('outside',0):,}개")
            if c=='zksync':
                last=read('verified-zksync')['block']
                q.execute("insert or replace into chains(chain,net,name) values('zksync','ZKSYNC','ZKsync')")
                status='partial';lo=None;hi=None;head=last;method='보유 목록·잔액 대조만 수행'
            else:
                lo=start[c]['start'];hi=stop[c]['target'];head=stop[c]['head']
                status='ok';method='주소 필터·연속 헤더' if c in INDEX else '블록·로그'if c in CORE else '확정 계정 이력'
                if c in CORE and flows0[c]['issues']:status='partial'
                if c in ('solana','tron'):status='partial'
                if c=='solana' and not exists('sol-full'):method='서명 조회 대기'
                if c=='xrp':method='검증 원장 8계정'
            details=method+(f' · {lo}~{hi}'if lo else '')+(f" · 보유목록 {d['done']:,}주소" if d else '')
            blocks[c]=dict(start=lo,end=hi,head=head,method=method,status=status)
            q.execute("update chains set head=?,cursor=?,ts=?,requests=?,failures=?,status=?,details=?,error='' where chain=?",
                      (head,hi if c in CORE or c=='xrp' else None,now(),info['requests'],info['failures'],status,details,c))
        done['blocks']=blocks
        case=dict(date='2026.12.30 · Alchemy',title='업비트 지갑 추적 · Alchemy 보완 조사',
                  label='17:58 이후의 신규 이동과 계약별 보유 목록을 대조했습니다. 보유 사실만으로 지갑의 소유자와 상장 여부를 알 수 없습니다.',
                  cutoff=stop['eth']['time']+' KST 기준',shared=[audit['shared'][k]for k in ('requests','failures')],
                  notes=[['전체 목록 대조',f"{sums['done']:,}개 체인·주소에서 양수 잔액 계약 {sums['tokens']:,}개를 확인했습니다. 이 중 {sums['outside']:,}개는 기존 733개 밖입니다."],
                         ['T1 · 가스 지급',f"지급 {agg['sent']:,}건 중 {agg['paired']:,}건을 5분 내 전송과 연결했습니다. 검증된 미상장 집금 {agg['unlisted_sweep']:,}건입니다."],
                         ['T2 · 저활동 지갑',f"호출 {agg['checked']:,}건의 영수증을 대조했습니다. 신규 브리지 {agg['bridges']}건입니다. 보유 계약의 보류 분류는 경보 집계에서 제외합니다."]])
        if tag=='tail' and exists('extensions'):
            overlay=read('extensions')
            case['notes'][1][1]=f"지급 {agg['sent']:,}건 중 공통 구간 {agg['paired']:,}건과 추가 확인 {overlay['matched']:,}건이 기지원 전송이었습니다. 미상장 집금은 {agg['unlisted_sweep']:,}건입니다."
            case['notes'].append(['LISTA 개별 추적','19:48:13 입금된 13,173.56061829개가 19:53:11 전량 이동했습니다. 이전과 같은 목적지이며, 19:56:50 잔액은 0개입니다.'])
        q.execute('insert into oneshot_summary values(?)',(pack(case),))
        save('totals',done)
    prior.close()
    dest=sqlite3.connect(OUT/'snapshot.db')
    q.backup(dest);dest.close();q.close()
    dashboard.export(OUT/'snapshot.db',EX)
    print('snapshot',done['grades'],len(contracts),done['sum']['done'],flush=True)
    return done
