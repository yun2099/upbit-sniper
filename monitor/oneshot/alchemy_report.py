"""Offline Korean evidence report and portable bundle for the Alchemy supplement."""
from .alchemy_case import *
import html
def short(a):return a[:10]+'…'+a[-5:] if a and a.startswith('0x')else a
def comma(v):
    if v==NA or v is None:return NA
    f=str(v).split('.')
    return f'{int(f[0]):,}'+('.'+f[1] if len(f)>1 else '')
def marketlinks():
    return '[마켓](https://api.upbit.com/v1/market/all?isDetails=true) · [지갑](https://ccx.upbit.com/api/v1/status/wallet) · [네트워크](https://ccx.upbit.com/api/v1/status/network/wallet) · [공지](https://upbit.com/service_center/notice) · [환율](https://api.upbit.com/v1/ticker?markets=KRW-USDT) · [Alpha](https://www.binance.com/bapi/defi/v1/public/wallet-direct/buw/wallet/cex/alpha/all/token/list) · [CoinGecko](https://api.coingecko.com/api/v3/coins/list?include_platform=true)'
def report():
    d=read('totals')
    tag=d['tag'];a=d['agg'];s=d['sum'];v=d['coverage'];b=d['blocks'];p=d['grades'];f=d['flow'];xr=d['native'];clock=d['heads']['eth']['time'];h=d['audit'];k=h['keyed'];z=h['total']
    marks=files(d['ref']);plan=read('plan')
    data=read('flow-stats');x=read('focus-table');ct=read('contract-table')
    sol=read('sol-full')if exists('sol-full')else {}
    sol_events=read('sol-full-data')if exists('sol-full-data')else []
    end=read('end-'+tag)if exists('end-'+tag)else {}
    audit=read('probe')
    l2=CHAINS[:5]
    ext=read('extensions')
    li=read('lista-follow')
    entry,exitrow=ext['lista']
    post=ext['matched']
    paid=a['paired']+post
    limit=read('verified-zksync')['block']
    md=[]
    def line(text=''):md.append(text)
    def table(cols,items):
        line('| '+' | '.join(cols)+' |')
        line('|'+'|'.join(['---']*len(cols))+'|')
        for item in items:line('| '+' | '.join(str(y).replace('|','／').replace('\n',' ') for y in item)+' |')
        line()
    def rowfor(c,t,w=None):return next((y for y in x if y['chain']==c and y['token']==t and (not w or y['wallet']==w)),{})
    def txref(y,title):
        if y.get('first_tx',NA)==NA:return title
        return '['+title+']('+explorer(y['chain'],y['first_tx'])+')'
    def plus(c,key):return v[c].get(key,0)
    def five(key):return sum(plus(c,key)for c in l2)
    def pct(n,total):return f'{100*n/total:.1f}%' if total else NA
    def pools(c):return f"{f[c]['top']:,}" if c in CORE else {'solana':'5','tron':'1','xrp':'3 + 비교 5','zksync':'—'}[c]
    names={'eth':'이더리움','base':'Base','op':'Optimism','arb':'Arbitrum','pol':'Polygon'}
    close=read('watch-rows')
    time_from=min(r['begin'] for r in v.values())
    time_to=max(r['end'] for r in v.values())
    line('# 업비트 온체인 추적 · Alchemy 보완 조사')
    line()
    line(f"**2026년 12월 30일 · KST**　17:58 조사 다음 블록부터 {clock[11:]} 무렵 확보한 체인별 상한까지 · 마켓 대조 {kst(marks['ts'])[11:]} · 내보내기 {d['stamp'][11:]}")
    line()
    line('[검색형 HTML]('+REPORT.name+'.html)　[이전 조사](upbit_oneshot_report_20261230.md)　[계약별 판정](../monitor/exports/alchemy_contracts.csv)　[주소별 증거](../monitor/exports/alchemy_balances.csv)　[전체 ZIP]('+REPORT.name+'.zip)')
    line()
    line('## 결론')
    line()
    table(['CRITICAL','HIGH','WATCH','신규 WATCH','미상장 집금 확인','신규 브리지 확인'],[[p.get('CRITICAL',0),p.get('HIGH',0),p.get('WATCH',0),max(0,p.get('WATCH',0)-len(d['watch'])),a.get('unlisted_sweep',0),a.get('bridges',0)]])
    if not (p.get('HIGH')or p.get('CRITICAL')or data['bridges']) and {z['tx']for z in data['unlisted']}=={entry['tx']}:
        line('**확인한 구간에서 새로 거래지원 준비 물량으로 분류할 근거는 없었다.** LOCUS와 STC의 기존 관찰 수량은 유지됐다. 과거 보유분 가운데 ZEN은 거래지원 종료 이력으로 제외했고 CRETA는 귀속이 불분명해 보류했다. 검증을 통과한 미상장 자산 입금은 BSC의 고활동 주소에서 확인한 LISTA 한 건이었다. 같은 수량이 4분 58초 뒤 이전과 같은 목적지로 이동했다. 업비트 이벤트 지갑이나 가스 지급과의 연결은 미확인이다.')
    line()
    line(f"- **전체 목록**　10개 메인넷에서 {d['active']:,}개 고유 주소, {s['done']:,}개 체인·주소 조합을 확인했다. 양수 잔액 계약 {s['tokens']:,}개 중 {s['outside']:,}개가 이전 지정 범위 밖이었다. 그중 {s['unregistered']:,}개는 CoinGecko와 Alpha의 이번 목록 양쪽에서 찾지 못했다. 미등록은 프로젝트의 신규성이나 자산의 진위를 보장하지 않는다.")
    line(f"- **403 공백**　Base·Arbitrum·Optimism·Polygon·World Chain 각각에서 기존 {min(v[c]['core']for c in l2):,}곳을 전수 확인했다. 이 5개 체인의 전체 대상 {five('done'):,}개 체인·주소에서 양수 잔액 계약 {five('tokens'):,}개가 나왔고, {five('outside'):,}개는 기존 733개 밖이었다. 이 중 {five('outside_core'):,}개는 기존 3,892곳에서 확인했고 {five('outside')-five('outside_core'):,}개는 추가 주소에서만 확인했다. 같은 계약 주소라도 체인이 다르면 별도로 센다.")
    line(f"- **오탐 통제**　10개 네트워크에서 {s['fixed']:,}개 계약이 대조 주소 두 곳에도 같은 양수 값을 반환했다. 관찰 주소와도 수량이 같은 {s['fixed_pairs']:,}쌍을 실제 입금 근거에서 제외했다. 계약의 반환값만으로 실소유나 매도 가능성을 인정하지 않았다.")
    line(f"- **갱신 범위**　10개 EVM 체인에서 {sum(b[c]['end']-b[c]['start']+1 for c in CORE):,}개 블록을 연결했다. 새로 관찰한 가스 수신·저활동 주소는 중복 제거 후 {data['new']:,}곳이다. 거래소 소유권은 미확인이다. [신규 주소 원장](../monitor/exports/new_since_1758.csv)")
    line()
    line('### 새 입금과 후속 출금 · BSC LISTA')
    line()
    table(['단계','시각 KST','블록','경로 또는 관찰 대상','수량'],[
        ['이전 잔액','17:58 조사',li['start'],short(li['a']),'0'],
        ['[입금]('+explorer('bsc',entry['tx'])+')',entry['kst'][11:],entry['block'],short(entry['src'])+' → '+short(entry['dst']),comma(entry['amount'])],
        ['공통 상한 잔액',kst(d['heads']['bsc']['ts'])[11:],li['end'],short(li['a']),comma(entry['amount'])],
        ['[전량 출금]('+explorer('bsc',exitrow['tx'])+')',exitrow['kst'][11:],exitrow['block'],short(exitrow['src'])+' → '+short(exitrow['dst']),comma(exitrow['amount'])],
        ['추가 대조',kst(li['ts'])[11:],li['n'],short(li['a']),'0']])
    line(f"두 거래의 영수증과 송수신 잔액 증감을 확인했다. 직전 조사에서 같은 경로로 8,182.35540465개가 오갔다. 이번 중간 주소의 BSC nonce는 {li['nonce']:,}다. 최초 양수 전송은 [{entry['first_in_kst']}]({explorer('bsc',entry['first_tx'])})로 이번과 같은 송신자다. 첫 송신자는 {entry['first_sender_type']}로 분류했다. 재단·거래소 귀속은 미확인이다. [거래별 양측 잔액](../monitor/exports/lista_followup.csv)")
    line()
    line(f"계약 `{li['t']}`은 소수 {li['meta']['decimals']}자리, 총공급량 {comma(units(li['meta']['supply_raw'],li['meta']['decimals']))}개다. {entry['price_time'][11:]} [동일 계약 풀](https://dexscreener.com/bsc/{li['price']['pair']})에서 단가 ${entry['price_usd']}, 유동성 ${comma(entry['liquidity_usd'])}, 24시간 거래량 ${comma(entry['volume_24h_usd'])}였다. 경유량은 약 {comma(ext['krw'])}원, 추가 대조 잔액은 0원이다. 입금과 출금은 한 번만 계산했다.")
    line()
    line('## 1. 17:58 공개 RPC 조사와 Alchemy 보유 목록 비교')
    line()
    line('기존에는 개별 계약을 지정해 잔액을 확인했다. 이번에는 주소 단위로 ERC-20 목록을 끝 페이지까지 요청했다. 아래 신규는 이전 지정 계약 집합에 없었던 양수 보유 계약 수이다. 발행일이나 상장 시점을 의미하지 않는다.')
    line()
    table(['체인','17:58 전체 목록','기존 3,892곳 중 완료','추가 포함 완료','양수 계약','신규','신규 중 수량 일치¹','미등록²','보류³','스팸 의심','검증 미완료'],[
        [NAMES[c],'403 미확인' if c in l2 else '지정·일부 조회'if c!='zksync'else '범위 밖',comma(v[c]['core']),comma(v[c]['done']),comma(plus(c,'tokens')),comma(plus(c,'outside')),comma(plus(c,'out_verified')),comma(plus(c,'unregistered')),comma(v[c]['categories'].get('보류',0)),comma(v[c]['categories'].get('스팸 의심',0)),comma(v[c]['categories'].get('검증 미완료',0))]for c in CHAINS])
    cases=Counter(y['category'] for y in ct if y['chain'] in l2 and y['outside']=='범위 밖')
    line(f"5개 체인에서 새로 포착한 계약을 분류하면 보류 {cases['보류']:,}개, 스팸 의심 {cases['스팸 의심']:,}개, 기지원 또는 기호 중복 {cases['기지원']:,}개, 기타 제외 {cases['제외']:,}개, 검증 미완료 {cases['검증 미완료']:,}개다. 보류는 계약의 안전성이나 거래지원 가능성을 뜻하지 않는다.")
    line()
    line('¹ 해당 계약의 주소 한 곳 이상에서 Token API 수량과 RPC 잔액이 일치하고 decimals·totalSupply 범위 검사를 통과했다. 대조 주소 검사 및 입금 증거 확인은 별도이다. ² 신규 중 CoinGecko 플랫폼 목록과 Binance Alpha 양쪽에서 해당 계약을 찾지 못한 수이다. ³ 보류는 귀속·목적을 확인할 수 없는 조사 원장 분류다. WATCH는 별도 경로 증거가 있는 경보다. 기지원·래핑·식별 충돌 등 다른 제외 범주는 표에서 생략했다.')
    line()
    table(['우선순위','계획','완료','미완료','기준'],[
        ['1순위',comma(s['pri']),comma(s['pri_ok']),s['pri']-s['pri_ok'],f"시드 2 · 신규 33 · 저활동 및 가스 수신 등 {len(plan['relay'])} · 멀티체인 {len(plan['multi'])} · 체인별 CSV와 운영 주소 중복 제거"],
        ['2순위',comma(s['rest']),comma(s['rest_ok']),s['rest']-s['rest_ok'],'요청 7개 체인과 Linea · 기존 잔액 및 활동 확인 주소 우선'],
        ['추가 발굴',comma(s['plan']-s['pri']-s['rest']),comma(s['done']-s['pri_ok']-s['rest_ok']),s['unmet']-(s['pri']-s['pri_ok'])-(s['rest']-s['rest_ok']),'추적 중 추가 확인된 주소·체인 조합']])
    line(f"완료 주소는 전체 고유 {d['active']:,}곳, 체인·주소 {s['done']:,}쌍이다. Avalanche는 기존 주소 중 {v['avax']['remaining']:,}곳, ZKsync는 {v['zksync']['remaining']:,}곳을 제외했다. 두 체인은 우선순위 주소로 한정했다. 가스 CSV 원천 수신 지갑은 {', '.join(NAMES[c]+' '+str(v[c]['native_ok'])+'/'+str(v[c]['native']) for c in CHAINS if c!='zksync')}이다. [개별 조회·미조사 내역](../monitor/exports/alchemy_coverage.csv)")
    line()
    line(f"목록 조회 때 0이었으나 RPC 재측정에서 양수였던 {s['late']}쌍은 위의 양수 목록에 더하지 않았다. 이 중 {s['late_supported']}쌍은 기지원 자산 또는 기호 중복이며, 나머지 한 쌍은 LISTA다. [시차 발생 주소와 계약](../monitor/exports/late_balances.csv)")
    line()
    line('## 2. Track 1 · 이벤트 지갑, 가스비와 입금')
    line()
    line('### 이벤트 시드 두 곳')
    line()
    seed=[y for y in x if y['wallet']in plan['event']]
    line(f"`0x5bfa17…`에서 양수 ERC-20 {sum(y['wallet'].startswith('0x5bfa17') for y in seed)}건, `0x38c7cd…`에서 {sum(y['wallet'].startswith('0x38c7cd') for y in seed)}건을 확인했다. 양수 {len(seed)}건 중 {sum(y['prior_raw']==y['raw_rpc'] for y in seed)}건은 17:58 기준 블록과 수량이 같았다. 이번 구간에 두 주소에 걸린 Transfer는 {a.get('seed',0)}건이다. [{len(seed)}개 보유분의 첫 수신 원장](../monitor/exports/event_seeds.csv)")
    line()
    items=[]
    for y in seed:
        if y['symbol']not in ('AXIS','NOMU','NiuLai','LUMIA','APR','SLOP','MAME','HAEDAL'):continue
        why=y['reason']
        if y['token']in AXFAKE:why='다른 계약 · 첫 로그 잔액 변화 0 · 동일 대조값'
        if y['symbol']=='MAME':why='에어드롭 청구 유도 문구 · 스팸 의심'
        if y['symbol']=='SLOP':why='501개 발송 로그 · 잔액 변화 0'
        if y['symbol']=='HAEDAL':why='기존 지원 자산 · 이름이 같은 다른 계약과 분리'
        items.append([NAMES[y['chain']]+' '+y['symbol'],short(y['token']),comma(y['amount']),txref(y,y['first_in_kst']),y['sender_type'],why])
    table(['자산','계약','보유 수량','최초 양수 로그 KST','송신자 성격','판정'],items)
    line(f"Base AXIS의 Alpha·CoinGecko 대조 계약 [`{short(AXIS)}`](https://basescan.org/token/{AXIS})은 해당 시드에서 0개다. 동명 두 계약은 각각 1,000건의 동일 발신 전송 로그를 냈고 첫 수신 블록에서 시드 잔액이 늘지 않았다. BSC의 NiuLai·LUMIA·HAEDAL은 11월 2일 같은 `0x4aab900a…`에서 들어왔다. 동일 주소 사용만으로 재단·업비트 귀속은 확인할 수 없다.")
    line()
    line('### 기존 733개 밖의 주요 보유분')
    line()
    items=[]
    for y in sorted(x,key=lambda r:(r['symbol'],r['wallet'])):
        if y['symbol']not in ('ZEN','CRETA','TIKTOK','NOMU','LUMIA','NiuLai','Cake','DODO','ODYS','PPT','WOZX','UBT') or y['outside']!='범위 밖':continue
        items.append([NAMES[y['chain']]+' '+y['symbol'],y['category'],short(y['wallet']),short(y['token']),comma(y['amount'])if len(y['amount'])<30 else '원장 참조',txref(y,y['first_in_kst']),y['sender_type'],y['price_usd'],f"{comma(y['liquidity_usd'])} / {comma(y['volume_24h_usd'])}",comma(y['krw'])])
    table(['자산','구분','주소','계약','수량','최초 수신 로그 KST','송신자 성격','단가 $','유동성 / 24h $','환산 원'],items)
    zen=read('zen-route')
    line(f"- **ZEN**　[ETH 출금 연결](https://etherscan.io/tx/{zen['tx']})은 {kst(zen['ts'])}의 {zen['amount']} ETH다. 최초 ZEN 수신이 앞선다. ETH nonce {zen['nonce']:,}인 고활동 주소로 신규 패스스루 근거가 없다. 17:58과 동일한 잔액이다. ZEN/BTC의 과거 거래지원 종료를 확인해 현재 평가와 후보에서 제외했다. [업비트 1266번 공지](https://upbit.com/service_center/notice?id=1266)")
    line('- **CRETA**　과거 LOCUS 경로의 주소가 Polygon에서도 관찰됐다. 두 주소의 과거 보유분으로, 이번 구간의 업비트 가스 수신·집금 연결은 확인되지 않았다. 유동성이 낮아 표시 가격으로 전량을 매도할 수 있는지는 미확인이다.')
    line('- **ODYS·UBT·PPT·WOZX**　모두 17:58에 이미 존재하던 수량이다. ODYS는 Arbitrum에서 9월에 처음 수신했다. PPT와 WOZX는 같은 주소가 11월 27일 같은 계약에서 84초 간격으로 받았다. UBT는 최초 거래가 포함된 블록의 다른 이동까지 합산해야 순증가량이 맞는다. 이들 보유분이 업비트 물량이라는 증거는 미확인이다.')
    line('- **TIKTOK·SHIBG**　STC 상류 관찰 주소에서 ETH·BSC 동명 계약의 거액 표시가 확인됐다. 얕은 풀, 비정상적으로 큰 공급량과 발행처 미확인을 고려해 시세 적용을 보류했다. PVC·TENEO·UN1 대조군과 명칭 충돌도 경보에서 제외했다.')
    line()
    line('- **지원 종료·위험 이력**　KMD·SALT는 지원 종료 이력과 기호가 겹친다. BSC ZEC는 래핑 토큰이다. ORC는 관련 브리지 사고 이력으로 제외했다. 개별 지갑이나 계약이 사고에 관여했다는 근거는 없다. [KMD](https://upbit.com/service_center/notice?id=2031) · [SALT](https://upbit.com/service_center/notice?id=738) · [ZEC](https://bscscan.com/token/0x1ba42e5193dfa8b03d15dd1b86a3113bbbef8eeb) · [Orbit Chain 공식 입장](https://medium.com/orbit-chain/official-statement-regarding-orbit-bridge-exploit-551928f3dc52)')
    line()
    line('### 가스 지급과 후속 전송')
    line()
    table(['체인','지급','수신 주소','연결','10~60초','잔액 검증','지원 자산','미상장 집금','정수 합산'],[[NAMES[c]]+[f[c].get(t,0)for t in 'sent wallets paired fast verified supported unlisted_sweep neat'.split()]for c in CORE])
    line(f"같은 지갑에서 지급 이후 300초 안에 실제 발신한 토큰 전송을 시간순으로 한 번씩 연결했다. {a['sent']:,}건 중 {a['paired']:,}건이 공통 상한 안에 연결됐다. 나머지 {ext['gas']}건은 대상 주소만 ETH {ext['end']:,} 블록({kst(ext['ts'])[11:]})까지 연장해 {post}건을 추가 확인했다. 최초 전송 기준 USDT 4건, SUPER 12건이다. COW와 ESP 추가 전송은 중복 집계하지 않았다. **최종 {paid}건은 모두 기지원 자산이고, {a['sent']-paid}건은 300초 내 후속 전송 미확인이다.** 연결되지 않은 1건은 18:22:11 지급분으로 수신 주소는 `0x5a72c82b…`다. [상한 직전 지급 상세](../monitor/exports/pending_gas_followup.csv) 시간상 근접성은 수수료 사용이나 지갑 귀속을 입증하지 않는다. 정수 패턴은 같은 계약·송신자·수신자에서 선행 1~1,000개와 후속 본물량의 합이 10,000의 양의 배수인 경우를 검사했다. [지급·집금 대조](../monitor/exports/gas_sweeps.csv)")
    line()
    line(f"**XRPL**　운영 추정 3곳과 비교 5곳에서 검증 원장 Payment {xr['payment']:,}건, 태그 있음 {xr['tags']:,}건, TrustSet {xr['trust']}건, 동일 수신 주소·태그·발행자·통화의 정수 패턴 {xr['pairs']}건이다. 태그 0과 태그 누락을 구분했다.")
    line()
    line('## 3. Track 2 · 출금 풀과 릴레이, 브리지')
    line()
    table(['네트워크','핫·가스·운영 주소','직접 ETH 등 전송','저활동 1→6홉','발신 거래 검증','릴레이 연결','브리지'],[
        [NAMES[c],pools(c),f[c]['direct'],' / '.join(str(f[c]['byhop'].get(str(j),0))for j in range(1,7)),str(f[c]['checked'])+'/'+str(f[c]['calls']),f[c]['added'],f[c]['bridges']] for c in CORE])
    line(f"ETH 출금 풀 39곳과 운영 주소를 추적했다. 홉 분포에는 이전 릴레이의 재검사도 포함한다. 코드가 없는 nonce 0~50의 신규·저활동 주소에서 수신량의 80~100%를 24시간 안에 1~2곳으로 넘길 때만 다음 네이티브 홉을 확장했다. 미상장 계약의 재이동 {a.get('token_hop',0)}건, 분할 {a.get('fanout',0)}건, 집결 {a.get('fanin',0)}건, 신규 브리지 판독 {a.get('bridges',0)}건이다. 0.12 ETH 직접 이동 {a.get('eth12',0)}건, 원송신자 반환·공통 회수까지 확인해 제외한 주소 {a.get('refund',0)}곳이다.")
    line()
    line(f"저활동 지갑은 잔액이 0이어도 발신 기록이 있으면 호출 및 영수증을 대조했다. 풀에서 직접 타 기관·계약으로 보낸 출금은 릴레이 후보에서 제외했다. [저활동 주소](../monitor/exports/relay_checks.csv) · [전송 검증](../monitor/exports/transfer_proofs.csv) · [브리지](../monitor/exports/bridges.csv). 등록된 브리지의 입력·로그 판독 범위에서 목적지 체인 및 수신 주소가 확인된 경로만 집계했다. 미등록 라우터와 내부 호출, 목적지의 실제 최종 수령은 미확인이다.")
    line()
    line('### 기존 WATCH 두 경로')
    line()
    alertrows=list(csv.DictReader((EX/'alerts.csv').open(encoding='utf-8-sig')))
    table(['자산','대상 경로','수량','17:58 대비','단가 $','유동성 / 24h $','원화 가치'],[
        [r['symbol'],short(r['wallet']) if r['token']==LOC else '0x57d19bd6… / 0xc62db995…',comma(r['amount']),'변화 없음' if '유지'in r['reason'] else '변동 확인 필요',next((item['price_usd']for item in close if item['token']==r['token']),NA),comma(r['liquidity'])+' / '+comma(r['volume']),comma(r['krw'])]for r in alertrows if r['grade']=='WATCH'])
    line('LOCUS는 0xb40d57d7… 경로만, STC는 5,005개씩 두 주소만 합산했다. 다른 상류 주소와 같은 토큰의 과거 경유량은 합치지 않았다. 두 계약의 현재 가격·유동성·거래량은 같은 계약에 대한 유효한 응답을 얻지 못해 미확인으로 두었다. 이전 시세는 이월하지 않았다. [첫 입금·송신자·잔액 상세 검증](../monitor/exports/focus_proofs.csv)')
    line()
    line('## 4. 조회 범위와 감사 기록')
    line()
    table(['체인','시작','상한','당시 최신','확인 대기','재확인 시 추가¹','상한 재대조','HTTP 시도 / 실패','조회 방식'],[
        [NAMES[c],str(r['start'] or '—'),str(r['end']or'—'),str(r['head'])if c!='zksync'else str(limit+EVM[c]['confirm']),str(r['head']-r['end']) if r['end'] else '—',end.get(c,{}).get('left','—'),
         ('일치'if end.get(c,{}).get('match')else NA)if c in CORE else '계정' if c!='zksync' else '목록',f"{h[c]['requests']:,} / {h[c]['failures']:,}",r['method']]for c,r in b.items()])
    line(f"¹ 19:57:10~12 재확인 시점에 공통 상한 뒤로 새로 쌓인 추적 가능 블록·슬롯·원장 수다. 거래 추적 상한은 각 EVM의 당시 최신 블록에서 monitor의 체인별 확인 깊이를 뺀 값이다. 17:58 기준 다음 블록에서 시작했으며, 구간별 첫 부모·연속 헤더·상한 해시를 대조했다. 10개 EVM에서 공통 상한까지 미연결 블록은 0개다. {sum(bool(end.get(c,{}).get('match')) for c in CORE)}개 상한 해시를 다시 확인했다. 이후 블록은 BSC LISTA와 미연결 ETH 가스 지급의 개별 추적에만 반영했다. ZKsync는 Token API와 {limit:,} 블록 보유분 대조로 한정했다.")
    line()
    line(f"Solana는 5개 소유자와 SPL 계정을 합쳐 {sol.get('accounts',NA)}곳에서 확정 서명 {sol.get('signatures',NA)}건, 기지원 기호 2Z 이동 {len(sol_events)}건, 예외 {len(sol.get('issues',[]))}건이다. Tron은 운영 주소 1곳의 확정 일반·TRC20 전송 {xr['links']}건이다. 두 체인은 계정 색인을 썼으므로 전체 블록 처리로 집계하지 않았다. 과거 폐쇄된 SPL 계정과 계정 색인 밖의 이동은 미확인이다.")
    line()
    line('### API와 시장성 검증')
    line()
    line(f"- **연동**　{sum(t['http']==200 and t['chain_http']==200 and t['token']=='ok' and t['chain_id_ok']for t in audit.values())}/10개 메인넷에서 체인 ID와 Token API HTTP 200을 확인했다. 호스트별 제한은 초당 3.9회로 두고 전체 요청 속도도 제한했다. 보유 목록은 {kst(time_from)}~{kst(time_to)}에 순차로 수집했다. [Token API 사양](https://www.alchemy.com/docs/data/token-api/token-api-endpoints/alchemy-get-token-balances) · [계정 처리량](https://www.alchemy.com/docs/reference/throughput)")
    line(f"- **요청**　전체 {z['requests']:,}회, 실패 {z['failures']:,}회, HTTP 403 {z['http403']:,}회, 429 {z['http429']:,}회다. 이 중 Alchemy는 {k['requests']:,}회, 실패 {k['failures']:,}회, 403 {k['http403']:,}회, 429 {k['http429']:,}회다. Alchemy 목록 요청은 모두 HTTP 200이었고 실패 5회는 과거 전송 요청 도중의 연결 종료였다. 공통 요청 {h['shared']['requests']:,}회와 재시도 전 실패도 포함했다. 한 HTTP 배치 안의 개별 RPC 오류는 별도 응답 검증에 반영했다. [요청 감사 CSV](../monitor/exports/http_audit.csv)")
    cu=h['methods'].get('alchemy_getTokenBalances',0)*20+h['methods'].get('alchemy_getAssetTransfers',0)*120+h['methods'].get('eth_call',0)*26
    line(f"- **쿼터**　목록 {h['methods'].get('alchemy_getTokenBalances',0):,}회(전수 {sum(x['pages'] for x in v.values()):,}페이지·시범 10회·LISTA 재조회 1회), 과거 전송 {h['methods'].get('alchemy_getAssetTransfers',0):,}회, eth_call {h['methods'].get('eth_call',0):,}회, 체인 ID {h['methods'].get('eth_chainId',0):,}회에 각각 20·120·26·0 CU를 적용하면 약 {cu:,} CU다. 실패한 시도도 포함했다. 실제 청구·월 잔여량은 미확인이다. [공식 CU 표](https://www.alchemy.com/docs/reference/compute-unit-costs)")
    line(f"- **잔액**　목록의 주소·계약 {s['pairs']:,}쌍 중 양수 {s['positive']:,}쌍, RPC 수량·공급량 검증 일치 {s['matched']:,}쌍이다. 양수 중 기준 블록 재측정 {s['positive_rechecked']:,}쌍, 수량 차이 {s['different']:,}쌍, RPC 잔액 미확인 {s['positive_missing']:,}쌍이다. 전체 목록 중 RPC 미확인 {s['pairs']-s['rpc']:,}쌍은 모두 색인상 0으로 반환된 항목이었다. 잔액이 확실히 0이라는 의미는 아니다. 양수 계약 {s['tokens']:,}개 중 메타데이터 검증 {s['meta']:,}개, DexScreener 요청 정상 {s['quoted']:,}개다. 양수 중 수량·공급량을 함께 검증하지 못한 {s['positive']-s['matched']:,}쌍은 후보에서 제외했다. 미응답을 0으로 바꾸지 않았다. Token API 색인 누락, 비표준 계약, 조회 시점 사이의 일시 입출금은 남을 수 있다.")
    line(f"- **최초 입금**　보류·WATCH {s['unlisted']:,}쌍 가운데 {s['unlisted_in']:,}쌍에서 최초 양수 전송 로그, {s['unlisted_sender']:,}쌍에서 주소 유형을 확보했다. 최초 로그 미확인 {s['unlisted']-s['unlisted_in']:,}쌍, 송신 유형 미확인 {s['unlisted']-s['unlisted_sender']:,}쌍이다. [Transfers API](https://www.alchemy.com/docs/data/transfers-api/transfers-endpoints/alchemy-get-asset-transfers)를 블록 0부터 오름차순으로 조회했다. 첫 로그 시각은 실제 수령과 다를 수 있어 주요 경로는 영수증과 수신 전후 잔액을 별도 표시했다. 코드·Safe 인터페이스는 유형 추정이며 재단 귀속 증거는 아니다.")
    line(f"- **오탐**　확인 구간에 양측 순변동 불일치 {a.get('mismatch',0):,}건, 공급량 초과·변화 부재 {a.get('invalid',0):,}건, 미확인·부분 검증 {sum(a.get(t,0)for t in ('partial','unknown','missing')):,}건을 구분했다. [Circle](https://developers.circle.com/stablecoins/usdc-contract-addresses)·[Tether](https://tether.to/en/supported-protocols/)의 Ethereum 계약과 다른 동명 로그를 제외했다. 동명 계약은 별도 확인이 필요하다. 기호가 중복된 항목은 신규 후보에서 보수적으로 제외했으며 개별 거래소의 계약 채택 여부는 미확인이다.")
    line(f"- **기준 자료**　마켓 {len(marks['markets']):,}개·기호 {d['markets']}개, 지갑 {len(marks['wallet'])}개, 네트워크 조합 {len(marks['networks'])}개, 최근 공지 {len(marks['notice'])}건과 별도로 거래 공지 {len(read('trading-notices')['rows'])}건의 제목 및 일괄 종료 8건의 본문을 확인했다. [종료 이력 기호 대조표](../monitor/exports/notice_checks.csv)에는 일부 마켓의 종료도 포함했다. Alpha {len(marks['alpha'])}건, CoinGecko {read('coingecko')['count']:,}건을 대조했다. {marketlinks()}")
    line(f"- **가격**　동일 체인·동일 기초 토큰 계약의 [DexScreener](https://docs.dexscreener.com/api/reference) 응답 중 유동성이 큰 풀을 택했다. 보류·WATCH 중 계약과 단가가 일치해 원화 환산이 가능한 건은 {s['unlisted_priced']:,}쌍이며 나머지 {s['unlisted']-s['unlisted_priced']:,}쌍은 미확인이다. 1 USDT ≈ 1 USD로 두고 KRW-USDT {comma(d['rates'])}원을 적용했다. 계약·명칭 충돌, 구형·상폐·공식 지급·래핑·사칭 대조군은 평가에서 배제했다. 모든 프로젝트의 사고·이전·발행자 이력을 포괄하지 못했다. 유동성이 작은 풀의 표시 가치는 실제 회수 가능 금액과 다르다.")
    line()
    line('### 열람과 재현')
    line()
    line('[경보](../monitor/exports/alerts.csv) · [발굴 지갑](../monitor/exports/discovered_wallets.csv) · [경로·태그](../monitor/exports/paths.csv) · [브리지](../monitor/exports/bridges.csv) · [보류·제외 근거](../monitor/exports/ignored.csv) · [체인](../monitor/exports/chains.csv)')
    line()
    line('검증한 입력은 원본 CSV 두 건, AGENTS.md, data/eth_pool.json이며 보존용 SHA-256 기록과 일치했다. 작업 중 키가 포함된 URL은 저장하지 않았다. 보유 계약 및 주소별 CSV에는 제3자가 만든 토큰 이름이 원문으로 포함될 수 있다. 토큰명에 표시된 청구 링크는 신뢰하지 말아야 한다.')
    line()
    line('HTML은 단독 파일로 검색할 수 있다. 보유 계약 탭의 첫 수신은 확인한 보유자 중 가장 이른 로그다. 지갑별 최초 시각과 수량은 별도 CSV에 있다. 블록과 잔액은 조사 전용 DB에 저장했으며 운영 DB의 블록 커서를 임의로 전진시키지 않았다. 기본 HTML과 여섯 CSV를 다시 내보내려면 프로젝트 루트에서 `python3 -m monitor --export --snapshot 20261230_alchemy`를 실행한다.')
    return '\n'.join(md)+'\n'
