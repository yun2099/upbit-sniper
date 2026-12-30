"""Produce separate, searchable contract and wallet ledgers, including all unresolved positions."""
from .identity import *
from .followup_graph import seq
from .. import dashboard
from ..config import KST,explorer
from datetime import datetime
from decimal import Decimal as D
from pathlib import Path
from ..engine import neat
import zipfile,shutil
REPORT=PARENT/'reports'/'upbit_oneshot_report_20261230_alchemy'
EX=OUT/'publish'
NAMES=dict(eth='Ethereum',base='Base',arb='Arbitrum',op='Optimism',pol='Polygon',world='World Chain',bsc='BSC',linea='Linea',avax='Avalanche',kaia='Kaia',zksync='ZKsync',solana='Solana',xrp='XRPL',tron='Tron')
LOC='0xc64500dd7b0f1794807e67802f8abbf5f8ffb054'
STC='0x1375e2c9adfd7cc25e5bbce235cd126708ab8ce1'
APR='0x299ad4299da5b2b93fba4c96967b040c7f611099'
WATCH={LOC:{'0xb40d57d73bdbf2cca0cf19dca4b16d98eb022366'},STC:{'0x57d19bd6e1cc4775b8cb767a803d066cd4dd0e46','0xc62db99581b21199795d53d3ba1ba49b14b7873d'}}
AXIS='0x5be75e3b0aff5d1a042a5363ae36acb1d6d755ea'
AXFAKE={'0x3de908ee35d26c455df3560aee26a967e8d6d716','0x8b8db8317bc4e1ab4a8e087b0f4a3dfca7abbeb1'}
UN1='0xd9ea015c60e1b4f1ddf44726b5051bd86e49389d'
DENIED={'PVC','TENEO','UN1'}
def write(name,rows,fields=None):
    EX.mkdir(parents=True,exist_ok=True)
    names=fields or list(rows[0])
    with (EX/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(names)
        for obj in rows:w.writerow([dashboard._csv_value(dashboard._clean(obj.get(k,NA))) for k in names])
def files(tag):
    return read('feeds-'+tag)
def reference(tag):
    data=files(tag)
    if data['errors']:raise ValueError('reference unavailable')
    # Bind the explicitly time-stamped feed to this offline case only.
    q=db.connect(':memory:')
    with q:
        for k in markets.FEEDS:db.put(q,'feed:'+k,data[k])
        known={}
        for notice in data['notice']:
            parts=re.split('신규 거래지원|거래지원 종료|거래지원 개시|에어드[롭랍]',notice['title'])
            if len(parts)>1:
                for sym in re.findall(r'\(([A-Z0-9]{2,16})\)',parts[0]):known[sym]=notice['id']
        db.put(q,'announced',known)
    m=markets.Markets(q)
    from .notice_review import delist_index
    m.past=delist_index()
    q.close()
    return m
def quotes(c,single):
    allq=read('dex-'+c) if exists('dex-'+c) else {}
    for t,v in single[c].items():
        if t not in allq or v['ts']>=allq[t]['ts']:allq[t]=v
    if c=='eth' and exists('locus-dex'):
        z=read('locus-dex')
        if z.get('price') and z['ts']>=allq.get(LOC,{}).get('ts',0):allq[LOC]=z
    return allq
def norm(s):return re.sub(r'[^a-z0-9]','',s.lower())
def alpha(m,c,t):
    item=m.alpha.get((c,t))
    return ('오프라인' if item.get('offline')else '등록') if item else '미등록'
def identify(m,c,t,d):
    sym=d.get('asset',NA);name=d.get('name',NA)
    if c=='eth' and sym.upper() in ('USDC','USDT') and t not in {'0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48','0xdac17f958d2ee523a2206206994597c13d831ec7'}:
        return '스팸 의심','Ethereum 대조 계약과 주소가 다른 스테이블코인 동명 토큰'
    if c=='base' and t=='0x5ab3d4c385b400f3abb49e80de2faf6a88a7b691' and sym=='FLOCK' and sym in m.markets:
        return '기지원','업비트 FLOCK · FLock.io 명칭 및 Base 계약 일치'
    if c=='base' and t=='0x182fa643e5f29d5eca75e7b9cf9336a3fe4620b2' and sym=='O' and 'O' in m.markets:
        return '기지원','업비트 O · o1.exchange 명칭 및 Base 계약 일치'
    if t in AXFAKE:return '스팸 의심','동명 AXIS · 정식 대조 계약과 다름 · 시드 대상 대량 발송, 첫 로그 잔액 변화 0'
    if sym.upper() in DENIED or t==UN1 or c+':'+t in m.deny:return '제외','기존 잔액·공급량 불일치 또는 사칭·구형 계약 대조군'
    if t=='0x65d7f05b838f235dd8f6c5d28b9e64f2c35a1bed' or sym.upper()=='TIKTOK':return '스팸 의심','거액 표시·유동성 극소·매도 가능성 및 발행처 미확인'
    if c=='eth' and t=='0x309b21aa01204206ef1ffb6e45abc90e60ae2afb':return '스팸 의심','시드 첫 로그 501건 동시 발송 · 실제 수신 잔액 변화 0'
    if t=='0xd077a400968890eacc75cdc901f0356c943e4fdb' and c=='kaia':return '기지원','Kaia 공식 USDT'
    if sym==NA:return '검증 미완료','기호 미확인'
    why=classify(d)
    if why:return '스팸 의심',why
    if sym.upper()==EVM[c]['native']:return '스팸 의심','네이티브 화폐와 같은 기호를 쓰는 토큰'
    if sym=='ZEN' and c=='base' and t=='0xf43eb8de897fbc7f2502483b2bef7bb9ea179229':return '제외','Horizen · 업비트 공지 1266에서 ZEN/BTC 거래지원 종료 확인 · 기존 고활동 주소'
    if c=='bsc' and t=='0x1ba42e5193dfa8b03d15dd1b86a3113bbbef8eeb':return '제외','Binance-Peg Zcash · 래핑 자산 · ZEC 거래지원 종료 이력 995'
    if c=='eth' and t=='0x662b67d00a13faf93254714dd601f5ed49ef2f51':return '제외','Orbit Bridge 사고 관련 프로젝트 · 이 계약의 직접 피해 여부 미확인'
    if t=='0x202655af326de310491cb54f120e02ee0da92b55' and c=='pol':return '보류','기존 보유 · 동일 주소 LOCUS 경로만으로 소유 관계 미확인'
    if t==APR:return '제외','Alpha와 온체인 명칭 불일치 · aPriori / Capricorn'
    why=m.exclude(c,t,sym,name)
    if why:
        if '거래지원 기호' in why:return '기지원','마켓 기호와 중복 · 해당 계약의 거래소 지원은 별도 확인 필요'
        if '기지원' in why or 'Superform' in why:return '기지원',why
        return '제외',why
    if sym.upper() in ('DAI','USDT0','USDT.E','USDC.E','AXLUSDC','USDCET','USDCE','USDTE','WETH9','BTC.B','BTCB','BSC-USD','USDⓈ','WBNB','USDS','BUSD-T','USDB','USDC+','FDUSD','USDD') or name.lower().startswith(('binance-peg','wormhole','stargate bridged','aave ')):
        return '제외','스테이블·래핑·브리지 또는 예치성 비교군'
    if sym.upper() in getattr(m,'past',{}):
        return '제외','과거 거래지원 종료 공지 '+str(m.past[sym.upper()])+'의 기호와 중복 · 동일 계약 여부 미확인'
    item=m.alpha.get((c,t))
    if item and item.get('name') and name!=NA and norm(item['name'])!=norm(name):return '제외','Alpha와 온체인 명칭 불일치'
    if item and item.get('offline'):return '제외','Alpha 오프라인'
    if sym.upper() in ('NOMU','NIULAI','LUMIA') and c=='bsc':return '보류','관찰 시작 전 잔액 · 신규 집금 또는 정수 합산 근거 없음'
    return '보류','보유 확인 · 귀속 및 이벤트성 입금 근거 미확인'
def check_amount(m,b):
    dec=m.get('decimals')
    return b is not None and dec is not None and 0<=dec<=77 and m.get('supply_raw') and 0<int(b)<=int(m['supply_raw'])
def first_known(c,a,t,hist,focus,senders):
    f=focus.get(a+':'+t,{})
    if (a,t) not in hist:return (NA,)*5
    n,stamp,tx,src,raw=hist[a,t]
    if f.get('tx')!=tx:f={}
    kind=f.get('sender') or ('민팅' if src==ZERO else '토큰 계약 자체' if src==t else senders.get(src,[None,NA])[1])
    if f.get('batch',0)>=100:kind='대량 발송 · '+kind
    proof='영수증·잔액 일치' if f.get('first_match') and f.get('ok') else '잔액 변동 불일치' if f.get('first_match')==False else '영수증 일치' if f.get('ok') else '색인'
    if f.get('net_match'):proof='영수증·블록 전체 순변동 일치'
    elif f.get('first_match')==False and int(f.get('delta') or 0):proof='블록 내 추가 변동 · 건별 귀속 미확인'
    return kst(stamp),src,kind,tx,proof
def cover():
    plan=read('plan')
    records={(v['c'],v['a']):v for v in inventories()}
    source=set(plan['universe'])
    high={c:set(p)for c,p in plan['pri'].items()}
    extra=read('additional') if exists('additional') else {c:[]for c in CHAINS}
    counts={}; rows=[]
    for c in CHAINS:
        group=high[c]|set(plan['rest'][c])|set(extra[c])
        good={a for k,a in records if k==c and records[k,a]['complete']}
        for a in sorted(group|source|good):
            r=records.get((c,a),{})
            rows.append(dict(chain=c,wallet=a,priority='1' if a in high[c] else '1-추가' if a in extra[c]else '2'if a in group else '미선정',
                             universe=int(a in source),status='완료' if a in good else '조회 실패'if r else '미조사',
                             kst=kst(r['ts'])if r else NA,pages=r.get('pages',0),entries=len(r.get('rows',[])),
                             positive=sum(int(b or 0)>0 for t,b in r.get('rows',[])),error=r.get('error',NA)))
        counts[c]=dict(done=len(good),core=len(good&source),remaining=len(source-good),plan=len(group),unmet=len(group-good),
                       pri=len(high[c]),pri_ok=len(good&high[c]),rest=len(plan['rest'][c]),rest_ok=len(good.intersection(plan['rest'][c])),
                       native=len(plan['sources'][c]),native_ok=len(good.intersection(plan['sources'][c])),new=len(set(extra[c])-high[c]-set(plan['rest'][c])),
                       pages=sum(records[c,a]['pages']for a in good),begin=min(records[c,a]['ts']for a in good),end=max(records[c,a]['ts']for a in good))
    write('alchemy_coverage',rows)
    return counts,records
def ledgers(m):
    EX.mkdir(parents=True,exist_ok=True)
    plan=read('plan')
    cg=read('coingecko')['mapping']
    hist=historical()
    contract_rows=[];seedrows=[];watchrows=[];focusrows=[];late=[]
    stats,records=cover()
    singles=single_cache()
    output=(EX/'alchemy_balances.csv').open('w',encoding='utf-8-sig',newline='')
    w=csv.writer(output)
    header='chain wallet token symbol raw_index raw_rpc block decimals totalSupply_raw amount category outside status alpha gecko price_usd krw liquidity_usd volume_24h_usd first_in_kst sender sender_type first_tx first_proof reason control_a control_b control_block'.split()
    w.writerow(header)
    for c in CHAINS:
        v=read('verified-'+c)
        md=v['meta'];dex=quotes(c,singles)
        ctr=read('controls-'+c) if exists('controls-'+c) else dict(controls={},senders={})
        prior=set(plan['known'].get(c,[]))
        cust=read('focus-'+c)if exists('focus-'+c)else {}
        pair={(a,t):(b,n)for a,t,b,n in v['values']}
        inventory=defaultdict(dict)
        total=Counter()
        for (k,a),r in records.items():
            if k!=c or not r['complete']:continue
            for t,b in r['rows']:inventory[t][a]=b
        categories=Counter()
        for t,aa in inventory.items():
            d=md.get(t,{})
            sym=d.get('asset',NA)
            s=alpha(m,c,t)
            dec=d.get('decimals')
            supply=d.get('supply_raw')
            metaok=dec is not None and dec<=77 and supply!=None
            cat,why=identify(m,c,t,d)
            cn,ca,cb=ctr['controls'].get(t,(None,None,None))
            fixed=ca and ca==cb and int(ca)>0
            if fixed:
                cat='스팸 의심'
                why='무관한 두 대조 주소에도 동일한 양수 잔액 반환 · 입금 근거 제외'
            g='등록' if t in cg[c] else ('목록 없음' if cg[c] else NA)
            x=dex.get(t,{})
            outside='범위 밖' if t not in prior else '기존 계약'
            price=x.get('price',NA)
            if cat not in ('보류','WATCH') or (x.get('symbol',NA)!=NA and sym.lower()!=x['symbol'].lower()):
                price=NA
            holders=[];positive=[];evidence=[];addrset=set();verified=0
            for a,b in aa.items():
                z,n=pair.get((a,t),(None,None))
                pos=int(b or 0)>0
                valid=check_amount(d,z)
                status='미확인' if z is None or b is None else '일치' if z==b else '시점 차이·불일치'
                total['pairs']+=1
                total['rpc']+=z!=None
                if not pos and not int(z or 0):
                    total['zero']+=z=='0'
                    if z=='0'and b=='0':continue
                if pos:
                    addrset.add(a)
                    total['positive']+=1
                    total['positive_missing']+=z is None
                    total['positive_rechecked']+=int(z is not None and n==v['block'])
                    total['fixed_pairs']+=int(bool(fixed and z==ca))
                    total['matched']+=int(bool(valid and z==b))
                    total['bad']+=not valid
                    total['different']+=int(z!=b and z!=None)
                    total['hist']+=(a,t)in hist[c]
                if valid and pos and z==b:verified+=1
                cat1,why1=cat,why
                if not valid or not pos or z!=b:
                    cat1='검증 미완료'
                    why1='잔액 또는 공급량 검증 미완료' if not valid else '시점 차이 또는 색인 수량 불일치'
                    if b=='0' and valid:
                        total['late']+=1
                        if cat=='기지원':
                            cat1=cat
                            total['late_supported']+=1
                            why1='목록 조회 후 양수 · '+why
                        if c=='bsc' and t=='0xfceb31a79f71ac9cbdcf853519c1b12d379edc46' and a==read('lista-follow')['a']:
                            cat1='경유'
                            why1='목록 조회 후 입금 · 상한 후 동일 수량 재이동 · 19:56:50 잔액 0'
                elif c=='eth' and a in WATCH.get(t,set()):
                    cat1='WATCH';why1='기존 관찰 경로의 잔액 재검증'
                q=units(z,dec)if valid else NA
                first,src,sender,tx,proof=first_known(c,a,t,hist[c],cust,ctr['senders'])
                if first!=NA and pos:evidence.append((first,src,sender,tx,proof))
                if cat1=='보류' and proof=='잔액 변동 불일치':
                    cat1='스팸 의심';why1='최초 Transfer 로그·수신 잔액 변화 불일치'
                if cat1 in ('보류','WATCH') and pos:
                    total['unlisted']+=1
                    total['unlisted_in']+=first!=NA
                    total['unlisted_sender']+=sender!=NA
                    total['unlisted_priced']+=price!=NA
                val=price if valid and cat1 in ('보류','WATCH') else NA
                krw=format(D(q)*D(val)*m.rate,'.2f')if val!=NA and m.rate else NA
                row=[c,a,t,sym,b if b!=None else NA,z if z!=None else NA,n or NA,dec if dec!=None else NA,supply or NA,q,cat1,outside,status,s,g,val,krw,x.get('liquidity',NA),x.get('volume',NA),first,src,sender,tx,proof,why1,ca if ca!=None else NA,cb if cb!=None else NA,cn or NA]
                w.writerow([dashboard._csv_value(z)for z in row])
                rr=dict(zip(header,row))
                if b=='0' and valid:late.append(rr)
                if pos and a in plan['event']:seedrows.append(rr)
                if cat1=='WATCH':watchrows.append(rr)
                if pos and (a+':'+t in cust or a in plan['event']):
                    f=cust.get(a+':'+t,{})
                    focusrows.append(dict(**rr,prior_raw=f.get('old',NA),nonce=integer(f['nonce']) if f.get('nonce')!=None else NA,first_raw=f.get('raw',NA),first_delta=f.get('delta',NA),batch_size=f.get('batch',NA)))
                if pos:
                    positive.append(cat1)
                    holders.append(a)
            if not holders:continue
            if 'WATCH'in positive:
                cat='WATCH';why='기존 보류 경로 포함 · 전체 주소 잔액은 합산하지 않음'
            elif all(x=='검증 미완료' for x in positive):
                cat='검증 미완료';why='잔액 대조 또는 공급량 검증 미완료'
            elif '스팸 의심'in positive and not '보류'in positive and cat=='보류':
                cat='스팸 의심';why='로그·잔액 대조 불일치'
            total['tokens']+=1
            total['controls']+=int(ca!=None and cb!=None)
            total['fixed']+=int(bool(fixed))
            total['verified_contracts']+=verified>0
            total['priced_contracts']+=x.get('price') is not None
            total['quoted']+=bool(x and 'error' not in x)
            total['meta']+=metaok
            total['outside']+=t not in prior
            total['out_verified']+=t not in prior and verified>0
            total['unregistered']+=t not in prior and t not in cg[c] and s=='미등록'
            total['outside_core']+=t not in prior and bool(addrset.intersection(plan['universe']))
            if t not in prior:categories[cat]+=1
            first,src,sender,tx,proof=min(evidence)if evidence else (NA,)*5
            contract_rows.append(dict(chain=c,symbol=sym,token=t,name=d.get('name',NA),category=cat,reason=why,outside=outside,holders=len(holders),verified=verified,alpha=s,gecko=g,
                decimals=dec if dec!=None else NA,supply=units(supply,dec) if metaok else NA,price=price if cat in ('WATCH','보류')else NA,
                liquidity=x.get('liquidity',NA),volume=x.get('volume',NA),dex_time=kst(x['ts'])if x.get('ts') else NA,
                first_in=first,sender=src,sender_type=sender,tx=tx,addresses='\n'.join(sorted(holders))))
        stats[c].update(total)
        stats[c].update(categories=categories,all_tokens=len(inventory))
    output.close()
    contract_rows.sort(key=lambda d:({'WATCH':0,'보류':1,'검증 미완료':2}.get(d['category'],3),-int(d['price']!=NA),d['chain'],d['symbol'],d['token']))
    write('alchemy_contracts',contract_rows)
    write('event_seeds',seedrows)
    write('focus_proofs',focusrows)
    write('late_balances',late,header)
    save('inventory-totals',stats)
    save('contract-table',contract_rows)
    save('focus-table',focusrows)
    save('watch-rows',watchrows)
    print('inventory',len(contract_rows),'events',len(seedrows),'watch',len(watchrows),flush=True)
    return stats,contract_rows,watchrows
if __name__=='__main__':ledgers(reference(sys.argv[1]))
