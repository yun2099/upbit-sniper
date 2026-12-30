"""Build a separate, time-scoped investigation DB. Never edit the live monitor for reporting."""
from .graph import *
from .proofs import matrix,baseline
from ..config import explorer,NA,fmt
from ..engine import row,neat
from decimal import Decimal as D
import re
REPORT=PARENT/'reports'/'upbit_oneshot_report_20261230'
LABELS=dict(eth='Ethereum',base='Base',bsc='BNB Smart Chain',arb='Arbitrum',op='Optimism',pol='Polygon',world='World Chain',linea='Linea',avax='Avalanche',kaia='Kaia',solana='Solana',tron='Tron',xrp='XRPL')
def audit():
    items=[]
    def record(key,c,d):
        items.append(dict(task=key,chain=c,requests=d['requests'],failures=d['failures'],kst=d.get('time',NA)))
    for c,d in load('targets').items():record('target',c,d)
    for p in sorted(R.glob('*.json')):
        if p.stat().st_size>450000 or p.stem in ('audit','totals','cache-sol'):continue
        doc=load(p.stem)
        if not isinstance(doc,dict) or not all(k in doc for k in ('requests','failures')):continue
        c=next((z for z in C if z in p.stem.split('-')),None)
        if not c:
            c={'lista':'bsc','sol-full':'solana','sol-archive':'solana','gap':'eth','trongrid':'tron'}.get(p.stem,'공통')
        record(p.stem,c,doc)
    with (R/'requests.csv').open('w',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=items[0].keys());w.writeheader();w.writerows(items)
    def agg(rows):return [sum(z[k] for z in rows)for k in ('requests','failures')]
    return dict(total=agg(items),**{c:agg([z for z in items if z['chain']==c])for c in (*C,'공통')})

def sweep(c):
    if c=='bsc':
        tx,logs=parse(load('bsc-final-data'))
        legs=[dict(x,amount=units(integer(x['value'])),kind='가스 지급',hop=1) for x in tx.values() if x['from'].startswith('0x0a93ca') and integer(x['value'])>0]
        ls=list(logs.values())
        meta=load('check-bsc-meta')
    else:
        g=load('graph-'+c+'-data')
        legs=g['legs'];ls=g['logs']
        meta=load('detail-'+c+'-meta')
        if c=='arb':
            for x in legs:
                if x['from'].startswith('0x0152') and x['amount']=='0.000001375':x['kind']='가스 지급'
    legs.sort(key=lambda x:x['ts'])
    ls.sort(key=lambda x:x['ts'])
    return legs,ls,meta

def build():
    conn=db.connect(':memory:')
    live=db.connect(initialize=False);live.backup(conn);live.close()
    targets=load('targets')
    auditdata=audit()
    m=markets.Markets(conn)
    if not m.ready:raise RuntimeError('시장 기준 만료')
    data=dict(audit=auditdata,targets=targets,chains={},gas={},matrix={},timestamp=kst(),rate=str(m.rate))
    with conn:
        conn.execute('CREATE TABLE oneshot_summary(data TEXT)')
        conn.execute('delete from jobs')
        conn.execute('delete from chains where chain not in ('+','.join('?' for _ in C)+')',C)
        conn.execute("delete from wallets where chain not in (select chain from chains) and chain!='evm'")
        conn.execute("delete from paths where ts<? or kind='잔액 관측'",(START,))
        conn.execute("delete from alerts where ts<? or kind='잔액 관측'",(START,))
        conn.execute('delete from xrpl')
        conn.execute("delete from paths where chain='xrp'")
        conn.execute("delete from wallets where role='mirror'")
        conn.execute("update alerts set reason='Kaia USDT 공식 계약 · 기지원' where chain='kaia' and token='0xd077a400968890eacc75cdc901f0356c943e4fdb'")
        for c in C:
            r=targets[c]
            tip=r['target']
            cp=conn.execute('select cursor from chains where chain=?',(c,)).fetchone()[0]
            if c in CORE:
                bb=conn.execute('select hash from blocks where chain=? and n=?',(c,tip)).fetchone()
                if cp!=tip or not bb or bb[0].lower()!=r['hash'].lower():raise RuntimeError('tip mismatch '+c)
            method='블록 RPC'
            if c in ('base','arb','op','bsc'):method='RPC 및 주소 필터·헤더 대조'
            if c=='xrp':method='검증 원장 및 8계정'
            if c=='solana':method='확정 서명 · 지갑 5 + SPL 602'
            if c=='tron':method='TronGrid 확정 계정 1'
            left=tip-cp
            details=f"{method} · {r['start']}~{tip} · 전 블록 커서 잔여 {left}"
            if c in ('solana','tron'):details+=' · 계정별 조회 완료'
            count,fail=auditdata[c]
            data['chains'][c]=dict(start=r['start'],end=tip,left=left,mode=method,requests=count,failures=fail)
            conn.execute('update chains set status=?,ts=?,head=?,requests=?,failures=?,error=?,details=? where chain=?',
                         ('ok' if not left else 'partial',now(),r['head'],count,fail,'',details,c))
        db.progress(conn,'upbit','reference',6,6,0,'ETH·BSC 등 13개 체인 · 시세와 공지 대조')
    engines={c:Engine(conn,c,m) for c in C}
    def add(c,x,kind,track='T1',hop=1,why=None,elapsed=None,writepath=True):
        e=engines[c]
        n=x.get('n',x.get('block'));e.height=n
        a=x.get('src','');b=x.get('dst','')
        path=x.get('path') or a+' → '+b
        if writepath:
            e.path(x,track,kind,hop,path,{'ts':x['ts']-elapsed} if elapsed!=None else None)
        if why:
            e.alert(x,track,'IGNORED',kind,b,hop,path,why)
    with conn:
        eg=engines['xrp']
        for x in sorted(load('events-xrp'),key=lambda y:(y['block'],y['idx'])):
            eg.height=x['block']
            eg.xrpl(x)
        for x in load('sol-full-data'):add('solana',x,'SPL 이동','T2',1,'업비트 지원 2Z')
        tr=load('trongrid-data')
        txs={x['txID']:x for x in tr if x.get('txID')}
        for x in tr:
            if not x.get('transaction_id'):continue
            v=x['token_info'];tx=x['transaction_id']
            add('tron',dict(src=x['from'],dst=x['to'],token=v['address'],amount=units(x['value'],v['decimals']),asset=v['symbol'],ts=x['block_timestamp']//1000,
                tx=tx,block=txs[tx]['blockNumber'],idx=1000000),'TRC20 이동','T2',1,'업비트 지원 JST · 계약 호출과 같은 거래')
        for c in CORE:
            if c in ('world','kaia'):
                conn.execute("UPDATE paths SET kind='가스 지급',track='T1' WHERE chain='kaia' and kind='핫월렛 출금' and amount='0.0017875'")
                if c=='kaia':
                    for r in conn.execute("select detail from alerts where chain='kaia' and symbol='KAIA'").fetchall():
                        native=json.loads(r['detail'])
                        if native['amount']=='0.0017875' and native.get('code') is False:
                            add(c,native,'가스 지급')
                            conn.execute('delete from alerts where id=?',(engines[c].key(native),))
                legs=[dict(r,**{'from':r['src'],'to':r['dst']})for r in conn.execute("select * from paths where chain=? and kind='가스 지급'",(c,))]
                ls=[json.loads(r[0]) for r in conn.execute("select detail from alerts where chain=? and token like '0x%'",(c,))]
                meta={x['token']:x for x in ls}
            else:legs,ls,meta=sweep(c)
            if (R/('tail-'+c+'-data.json')).exists():
                extra=load('tail-'+c+'-data')
                meta.update(extra['meta'])
                used={(x['tx'],x['idx'])for x in ls}
                ls.extend(e for e in extra['events'] if (e['tx'],e['idx'])not in used)
            gas=[x for x in legs if x['kind']=='가스 지급']
            gsrc={x['to'] for x in gas}
            for x in legs:
                if 'hash' not in x:continue
                tag=x['kind']=='가스 지급';a,b=x['from'],x['to']
                ev=dict(src=a,dst=b,asset=EVM[c]['native'],amount=x['amount'],tx=x['hash'],ts=x['ts'],idx=-1,block=x['n'],token='')
                why=x['kind'] if x['kind'] in ('직접 계약·자체·기관','활동 상한 초과') else None
                add(c,ev,x['kind'],'T1' if tag else 'T2',x['hop'],why)
                if tag:
                    conn.execute("update paths set track='T1',kind='가스 지급' where id=?",(engines[c].key(ev),))
                    db.add(conn,c,'gas_receiver',b,'가스 지급 · '+a,1,x['ts'],a+' → '+b)
                elif not why:
                    db.add(conn,c,'relay',b,'저활동 발신 대상 · 소유 미확인',x['hop'],x['ts'],a+' → '+b)
            if c=='kaia':
                for x in gas:db.add(conn,c,'gas_receiver',x['to'],'Kaia 가스 지급',1,x['ts'],x['path'])
            valid=Counter(); matched=set();details=[];qty=0;adj=0
            tests=defaultdict(list)
            for x in sorted(ls,key=lambda v:v['ts']):
                t=x['token'];md=meta.get(t,{})
                sym=md.get('asset',NA);dec=md.get('decimals')
                amt=units(x['raw'],dec) if dec is not None and dec<=77 else NA
                y=dict(x,asset=sym,name=md.get('name',NA),amount=amt,alpha=('등록' if (c,t) in m.alpha else '미등록'))
                z=[(i,v) for i,v in enumerate(gas) if i not in matched and v['to']==x['src'] and 0<=x['ts']-v['ts']<=300]
                why=m.exclude(c,t,sym,y['name'])
                if t=='0xd9ea015c60e1b4f1ddf44726b5051bd86e49389d':why='UN1 · 전송량이 총공급량 초과, 양쪽 잔액 0 유지'
                if t=='0xfceb31a79f71ac9cbdcf853519c1b12d379edc46':why='고활동 비교 주소 · 0x0a93 가스 연결 없음 · 잔액 0'
                if z and (why in ('업비트 거래지원 기호','업비트 거래지원 · Base Superform(UP2)','Kaia USDT 공식 계약 · 기지원')):
                    i,v=min(z,key=lambda pair:(pair[1]['ts'],pair[1].get('transactionIndex',0)))
                    gap=x['ts']-v['ts'];matched.add(i);valid[sym]+=1
                    adj+=10<=gap<=60
                    details.append([x['tx'],sym,amt,gap,x['src'],x['dst'],v.get('hash',v.get('tx'))])
                    add(c,y,'거래지원 자산 집금','T1',1,why,gap)
                elif c not in ('world','kaia'):
                    if why.startswith('사칭') or amt==NA:
                        add(c,y,'비표준 로그','T1',1,why or '수량 미확인',writepath=False)
                    else:
                        add(c,y,'토큰 이동','T1' if x['src'] in gsrc or x['dst'] in gsrc else 'T2',1,why or '귀속·진위 미확인')
                if amt!=NA and x['dst'] in engines[c].w and not why:
                    key=x['src'],x['dst'],t
                    qty+=sum(neat(a,amt) for a in tests[key])
                    tests[key].append(amt)
            data['gas'][c]=dict(sent=len(gas),unique=len(gsrc),sweeps=len(matched),fast=adj,assets=valid,patterns=qty,logs=len(ls))
            save('sweep-'+c,details)
        for c in ['arb','kaia']:
            conn.execute("delete from alerts where id in (select id from paths where chain=? and kind='가스 지급') and kind='저활동 기준 미충족'",(c,))
        for r in load('historic-proof-data')+load('exact-eth-data'):
            if not r.get('verified'):continue
            add('eth',r,'과거 전송 재검증','T2',4 if r['dst'].startswith('0xc62db9') else 3)
        for x in load('lista-data'):
            x.update(alpha='미등록',block=x['n'],krw=fmt((D(x['usd'])*m.rate).quantize(D('0.01'))))
            conn.execute('UPDATE alerts SET krw=?,liquidity=?,volume=?,detail=? WHERE id=?',
                         (x['krw'],x['liquidity'],x['volume'],pack(x),engines['bsc'].key(x)))
        for x in load('change-bsc-data'):
            hits=[v for v in parse(load('bsc-final-data'))[1].values() if v['token']==x['token'] and v['dst']==x['dst']]
            for h in hits:
                conn.execute('update alerts set reason=?,detail=? where id=?',('AEON · 거래지원 자산 · 새 양수 잔액과 입금 일치',pack(dict(x,transfer=h)),engines['bsc'].key(h)))
        for c in ('base','op'):
            for x in load('detail-'+c+'-data'):
                conn.execute('UPDATE alerts SET detail=? WHERE id=?',(pack(x),engines[c].key(x)))
        for x in load('seedproof-data'):
            if x['chain']!='eth':continue
            x.update(ts=targets['eth']['ts'],idx='event-'+x['token'],tx=NA,alpha='등록' if ('eth',x['token']) in m.alpha else '미등록')
            engines['eth'].alert(x,'T1','IGNORED','이벤트 주소 보유 대조',x['dst'],1,x['dst'],x.get('reason') or '기존 수량 유지 · 신규 입금과 동일 계약 시장 미확인',x)
        for x in load('market-data')+load('changed-eth-data'):
            if x['asset'] in ('LOCUS','STC'):continue
            reason=x.get('reason') or '기존 잔액·소액 분배 · 새 이벤트 근거 미확인'
            if x.get('identity_diff'):reason='Alpha '+x['identity_diff']+'와 온체인 '+x['name']+' 불일치 · 가격 미적용'
            if x['asset'].startswith(('aEth','variableDebt')):reason='대출 예치·부채 파생 자산'
            engines[x['chain']].alert(x,'T1','IGNORED','잔액 대조',x['dst'],1,x['dst'],reason)
        for x in load('market-hints'):
            reason='재측정한 운영 주소 또는 기존 주소 잔액 · 신규 가스·이벤트 전송 연결 미확인'
            if not x['verified']:reason='잔액·발행량 또는 소수점 불일치'
            e=dict(x,idx='hint-'+x['dst']+'-'+x['token'],ts=targets[x['chain']]['ts'],tx=NA,src='')
            for k in ('price','krw','usd'):e.pop(k,None)
            engines[x['chain']].alert(e,'T1','IGNORED','색인 대조',e['dst'],1,e['dst'],reason)
        positions=load('market-data')
        candidates=list(csv.DictReader((PARENT/'reports/unlisted_token_candidates.csv').open(encoding='utf-8-sig')))
        for r in candidates:
            hits=[e for e in positions if e['asset']==r['심볼'] and e['dst'].startswith(('0xb40d57d','0x57d19bd','0xc62db99'))]
            x=next(e for e in hits if e['dst']==r['지갑'])
            qty=fmt(sum(D(v['amount']) for v in hits))
            assert D(qty)==D(r['현재 수량'].replace(',',''))
            x.update(idx='current-'+x['token'],amount=qty,tx=r['핵심 Tx'].split('/')[-1],positions=[(e['dst'],e['amount'])for e in hits],
                     evidence='이전 입금 해시 · 금액은 현재 잔액 합계',block=targets['eth']['target'])
            if x['asset']=='STC':
                path=r['토큰 경로'];why='두 지갑 각 5,005개 유지 · 합계에 경유량 포함 · 동일 계약 DEX 평가 미확인'
                x.pop('raw',None);x.pop('balances',None)
            else:
                path=r['경로'];why='기존 세 차례 입금 잔액 유지 · DEX 유동성 부족 · 이벤트 귀속 미확인'
            engines['eth'].alert(x,'T2','WATCH','기존 보류 재검증',x['dst'],3,path,why,x)
        for v in load('nonce-eth-data')['verified']+load('gap-data'):
            if v['bridge']:raise RuntimeError('bridge requires assessment')
        data['counts']=dict(conn.execute("select grade,count(*) from alerts group by grade"))
        data['paths']=conn.execute('select count(*) from paths').fetchone()[0]
        data['roles']=list(map(list,conn.execute("select role,count(distinct address) from wallets where role in ('relay','gas_receiver') group by role")))
        old={p.stem for p in (PARENT/'data/routes/hold').glob('0x*.json')}
        seeds={r[0] for r in conn.execute('select address from seeds')}
        prior={v['지갑'] for v in csv.DictReader((PARENT/'reports/discovered_event_gas_wallets.csv').open(encoding='utf-8-sig'))}
        active={v[0] for v in conn.execute("select distinct address from wallets where role in ('relay','gas_receiver') and address like '0x%'")}
        data['new']=sorted(active-old-seeds-prior)
        data['active']=len(active)
        data['introduced']=len(active-prior-seeds)
        for a in active & old:
            conn.execute("update wallets set source='16:36 대조군 · '||source where address=? and role in ('relay','gas_receiver') and source not like '16:36%'",(a,))
        wallets=set()
        for c in CORE:
            seen=set();cnt=bad=positive=0
            for d in map(json.loads,(R/('matrix-'+c+'.jsonl')).open()):
                assert targets[c]['target']==d['block'] and not seen.intersection(d['wallets'])
                seen.update(d['wallets'])
                cnt+=len(d['wallets'])*len(d['tokens'])
                bad+=sum(v is None for a,t,v in d['hits'])
                positive+=sum(v is not None for a,t,v in d['hits'])
            if wallets:assert wallets==seen,(c,len(wallets),len(seen))
            wallets=seen
            data['matrix'][c]=dict(wallets=len(seen),tokens=len(d['tokens']),pairs=cnt,bad=bad,positive=positive)
            db.progress(conn,c,'alpha' if c=='bsc' else '지정 계약',cnt-bad,cnt,bad,f"{len(seen):,}개 지갑 × {len(d['tokens'])}계약 · 양수 {positive:,}쌍")
        data['uncovered']=sorted(active-wallets)
        data['pairs']=sum(d['pairs']for d in data['matrix'].values())
        data['contracts']=sum(d['tokens']for d in data['matrix'].values())
        data['gasTotal']={k:sum(x[k] for x in data['gas'].values()) for k in ('sent','sweeps','fast','patterns')}
        for c in ('eth','avax'):
            count=sum(json.loads(l)['complete'] for l in (R/f'index-{c}.jsonl').open())
            db.progress(conn,c,'index',count,330,330-count,'Routescan · 주소별 전체 응답 페이지')
        for c in ('base','op','arb','pol','world'):
            db.progress(conn,c,'Blockscout',0,1,1,'HTTP 403 · 잔액 전 종목 미확인, 지정 계약과 구간 내 Transfer를 대조함')
        total=data['gasTotal']
        case=dict(date='2026.12.30',label='현재 보류 2종은 이전 조사와 동일합니다. 경보는 상장 예측이나 지갑 귀속의 증거가 아닙니다.',cutoff='기준 블록 확보 17:58:23–24 KST',shared=auditdata['공통'],
          notes=[['T1 · 가스 지급과 집금',f"가스 지급 {total['sent']:,}건 중 지원 자산 이동 {total['sweeps']:,}건을 5분 안에 연결했습니다. 검증한 미상장 집금은 0건입니다."],
                 ['T2 · 저활동 주소','기존 LOCUS와 STC의 잔액이 유지됐습니다. 신규 브리지 목적지를 확인한 경로는 없습니다.'],
                 ['조사 범위',f"지정 계약 {data['pairs']:,}쌍을 대조했습니다. 5개 탐색기의 전 종목 목록은 403으로 미확인입니다. Solana와 Tron은 확정 계정 이력을 조회했습니다."]])
        conn.execute('insert into oneshot_summary values(?)',(pack(case),))
    save('totals',data)
    with (R/'linked.csv').open('w',encoding='utf-8-sig',newline='') as fd:
        w=csv.writer(fd);w.writerow(['chain','asset','amount','elapsed_seconds','wallet','recipient','gas_kst','sweep_kst','gas_tx','sweep_tx'])
        for c in CORE:
            for tx,sym,amt,gap,a,b,gas_tx in load('sweep-'+c):
                r=conn.execute("select ts from paths where chain=? and tx=? and src=? and dst=?",(c,tx,a,b)).fetchone()
                if r is None:raise RuntimeError(('no sweep',c,tx))
                gas=conn.execute("select tx from paths where chain=? and ts=? and dst=? and kind='가스 지급' and tx=?",(c,r[0]-gap,a,gas_tx)).fetchone()
                if gas is None:raise RuntimeError(('no gas',c,tx))
                w.writerow([c,sym,amt,gap,a,b,kst(r[0]-gap),kst(r[0]),gas[0],tx])
    with (R/'new_wallets.csv').open('w',encoding='utf-8-sig',newline='') as fd:
        w=csv.writer(fd);w.writerow(['address','chain','kst','role','source','tx'])
        for a in data['new']:
            x=conn.execute("select * from wallets where address=? and role in ('relay','gas_receiver') order by ts limit 1",(a,)).fetchone()
            leg=conn.execute("select tx from paths where dst=? and chain=? and ts=? order by rowid limit 1",(a,x['chain'],x['ts'])).fetchone()
            w.writerow([a,x['chain'],kst(x['ts']),x['role'],x['source'],leg[0] if leg else NA])

    dst=sqlite3.connect(R/'snapshot.db')
    conn.backup(dst);dst.close();conn.close()
    print(data['counts'],data['gasTotal'],data['paths'],len(data['new']),data['pairs'],len(data['uncovered']),auditdata['total'])
if __name__=='__main__':build()
