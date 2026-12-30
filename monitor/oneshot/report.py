"""KST narrative, links and auditable counts tied to a single exported snapshot."""
from .snapshot import *
from .. import dashboard
import shutil
import zipfile

def render():
    d=load('totals')
    exports=ROOT/'exports'
    meta=json.loads((exports/'summary.json').read_text())
    assert [meta['requests'],meta['failures']]==d['audit']['total']
    assert not d['uncovered']
    assert meta['grades']==d['counts']
    html=REPORT.with_suffix('.html')
    shutil.copy2(exports/'index.html',html)
    for a,b in [('linked','gas_sweeps'),('new_wallets','new_since_1636'),('requests','http_audit')]:
        shutil.copy2(R/(a+'.csv'),exports/(b+'.csv'))
    def file(name):return '../monitor/exports/'+name+'.csv'
    def link(c,tx,label='거래'):
        return f'[{label}]({explorer(c,tx)})'
    def table(headers,rows):
        rows=list(rows)
        return '\n'.join('| '+' | '.join(map(str,r))+' |' for r in [headers,['---']*len(headers)]+rows)
    def vals(f):return list(csv.DictReader((exports/(f+'.csv')).open(encoding='utf-8-sig')))
    alerts=vals('alerts')
    gas=vals('gas_sweeps')
    assert len({r['gas_tx'] for r in gas})==len({r['sweep_tx'] for r in gas})==len(gas)
    old=load('market-data')
    rate=load('market')['rate']
    loc=next(x for x in old if x['dst'].startswith('0xb40d57') and x['asset']=='LOCUS')
    stc=next(x for x in old if x['dst'].startswith('0x57d19') and x['asset']=='STC')
    apr=next(x for x in old if x['asset']=='APR')
    ltx=next(x for x in load('lista-data')if x['dst'].startswith('0x41fb'))
    after=next(x for x in load('lista-data')if x['src'].startswith('0x41fb') and x['ts']>ltx['ts'])
    _,bsc_logs=parse(load('bsc-final-data'))
    aeon=next(x for x in bsc_logs.values()if x['token'].startswith('0x277add'))
    un=load('detail-op-data')[0]
    up=load('detail-base-data')[1]
    rlusd=next(x for x in load('events-xrp') if x['asset']=='RLUSD')
    xr=load('account-xrp')
    gas_count=d['gasTotal']
    fees=table(['체인','지급','수신처','지원 자산 이동','10~60초','주요 기호와 건수'],
          ([LABELS[c],v['sent'],v['unique'],v['sweeps'],v['fast'],', '.join(f'{s} {num}' for s,num in Counter(v['assets']).most_common(3)) or '해당 없음'] for c,v in d['gas'].items()))
    native=table(['체인','연속 블록 또는 계정 조회 구간','기준 높이','커서 잔여','후속 증가¹','요청 / 실패','확인 방식'],(
         [LABELS[c],f"{v['start']:,}~{v['end']:,}",f"{v['end']:,}",f"{v['left']:,}",f"{load('end-'+c)['since']:,}",f"{v['requests']:,} / {v['failures']:,}",v['mode']] for c,v in d['chains'].items()))
    matrix_table=table(['체인','고유 지갑','계약','응답 쌍','양수','반환 미확인'],(
         [LABELS[c],f"{v['wallets']:,}",v['tokens'],f"{v['pairs']:,}",v['positive'],v['bad']] for c,v in d['matrix'].items()))
    xlines=table(['운영 추정 지갑','발행자와 통화','한도','잔액'],([a,'rMxCKb… · RLUSD',f"{int(v[0]['limit']):,}",v[0]['balance']]for a,v in xr['lines'].items()))
    nr=load('nonce-eth-data')
    proof=nr['verified']+load('gap-data')
    assert len(proof)==len(set((x['src'],x['nonce'])for x in proof))==sum(nr['profiles'][a][0]for a in nr['targets'])
    assert not any(x['bridge']for x in proof)
    selectors=Counter(x['selector'] for x in proof)
    ds=load('final-data')
    blockdata=load('targets')
    recent=table(['체인','보강 인덱스 구간','처음 블록 KST','주소 수'],(
         [LABELS[c],f"{x['lo']:,}~{x['hi']:,}",kst(x['first'])[11:],x['addresses']] for c in DS if c in CORE for x in [load('recent-'+c)]))
    xrp=vals('paths')
    xrp=[x for x in xrp if x['chain']=='xrp' and x['kind'] in ('Payment','태그 정수 합산')]
    new=vals('new_since_1636')
    assert len(new)==len(set(v['address'] for v in new))==33
    bsc_rows=[v for v in gas if v['chain']=='bsc']
    row=next(v for v in new if v['role']=='relay' and v['chain']=='eth')
    fiat=lambda x:f"{D(str(x)):,.2f}"
    report=f"""# 업비트 지갑 1회 온체인 추적 조사

**2026년 12월 30일 KST** · 블록 상한 확보 17:58:23~17:58:24 · 최종 가격 대조 18:19:29~18:19:42 · 내보내기 {meta['kst'][11:]}

[검색·필터 HTML]({html.name})　[경보]({file('alerts')})　[신규 33곳]({file('new_since_1636')})　[지급·집금 513쌍]({file('gas_sweeps')})　[이전 16:36 보고서](upbit_event_wallet_report_20261230.md)

## 결론

| CRITICAL | HIGH | WATCH | 신규 보류 | 확인된 미상장 집금 | 신규 브리지 경로 |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 2 | 0 | 0 | 0 |

**미상장 이벤트 물량으로 새로 분류할 근거가 충분한 사례는 없었다.** WATCH 2종은 16:36 조사의 LOCUS와 STC다. 두 계약 모두 관찰 구간의 대상 주소 수량이 유지됐다. 지급·집금 추정 513쌍은 전부 기존 지원 자산이었다. 보유·이동 사실에서 거래소 귀속, 상장 일정이나 이벤트 목적까지 확인할 수는 없다. [업비트 사전 확인 안내](https://support.upbit.com/hc/ko/articles/900006771163)

**범위의 한계**　10개 EVM 체인과 XRPL은 고정 상한까지 처리했다. Solana와 Tron은 확정 계정 이력을 조회했다. Base·Arbitrum·Optimism·Polygon·World Chain에서 Blockscout의 전체 보유 목록은 HTTP 403으로 **미확인**이다. 지정 계약 밖의 과거 보유와 미관측 경로가 남아 있다. 17:58 이후 블록은 이번 판정에서 제외했다.

## 1. 16:36:18 조사와 비교

| 항목 | 이전 조사 | 이번 실측과 판정 |
|---|---|---|
| 관찰 범위 | EVM 3,859곳, 후속 저활동 주소 92곳 | 이전 주소와 신규 {len(new)}곳을 합친 3,892곳. Ethereum 23, Kaia 5, Arbitrum 4, Base 1 추가. 소유권은 미확인 |
| 이벤트 시드 | 이전 보고서는 시드 입력 전 | LIT와 OPG 사례 2곳을 명시적으로 교차 검사. 둘 다 원본 3,020곳 안에 포함 |
| BSC | 직전 모니터 드라이런 4,320 / 1,244,240쌍 | 같은 기준 1,244,240 / 1,244,240쌍. 505계약 전체는 3,892곳에서 1,965,460쌍. 기존 별도 16:36 조사와 드라이런의 범위가 다름 |
| 신규 입금 | 과거 BSC 기준표에 해당 양수 잔액 없음 | {link('bsc',aeon['tx'],'17:57:34 AEON 입금')} 51,136.77500969개. 같은 수량의 잔액 확인. 기존 지원 자산 |
| ETH 잔액 변화 | 과거 보유 및 전송 이력 | 추가 검사 23,565쌍에서 과거 보유 목록 수량과 달랐던 유효 응답 444쌍. 신규 입금 건수로 해석할 수 없음 |
| 인덱스·비ETH | 탐색기 403과 일부 로그 공백 | 5곳에서 403 재현. 공개 RPC와 SQD로 확인 구간을 보완. 검증 원장, SPL 소유 계정, TronGrid를 별도 대조 |

신규 지갑은 이전 3,859곳과 기존 시드를 뺀 이번 관측 주소다. 예를 들어 [{row['address']}]({explorer(row['chain'],row['tx'])})는 {row['kst'][11:]}에 저활동 대상으로 확인했다. [전체 감시·발굴 이력]({file('discovered_wallets')})에는 이전 감시 주소와 중복 역할도 포함된다. 신규 수는 [차집합 파일]({file('new_since_1636')})에서 고유 주소로 계산했다.

## 2. Track 1 · 이벤트 지갑, 가스 지급과 집금

- **0x5bfa17cdc3d298f5d10c05a17b22c96b2c342220**　10개 체인 지정 계약에서 양수 잔액 0쌍. ETH 보유 목록도 비어 있었다. 과거 LIT 10 + 79,990 패턴의 신규 반복은 미확인.
- **0x38c7cd27b15675489c5a9d369e6a40a748667946**　지정 계약에서 ETH FORT 2.33333, BSC APR 9.53 및 HAEDAL을 확인했다. APR의 [계약](https://bscscan.com/token/{apr['token']})은 온체인 aPriori, Alpha Capricorn으로 이름이 다르다. 기존 9.53개 유지, 단가·원화 **미확인**. ETH의 SLOP 5개, BICO 100개와 비표준 기호 잔액도 이전 수량과 같았다. 과거 OPG 100 + 1,199,900의 신규 반복은 미확인.
- **정수 패턴**　동일 송신자·수신자·계약의 서로 다른 입금에서 테스트 1~1,000개, 본물량이 더 크고 합이 10,000의 양의 배수인 조합을 살폈다. 신규 미상장 정수 쌍은 확인되지 않았다. 주소가 다른 발신 주체의 동일성은 미확인이다.

{fees}

가스 지급 **513건**, 고유 수신처 **151곳**, 연결된 전송 **513건**이다. 동일 체인·수신처에서 300초 이내의 미사용 전송을 지급 순서대로 하나씩 대응했다. 양쪽 해시는 각각 513개다. 7~9초 13건, 10~60초 {gas_count['fast']}건, 61~96초 156건이다. 반복 지급과 같은 블록 안에서의 정확한 비용 귀속은 미확인이다. 표의 0은 확인 범위에서 해당 조건이 없었다는 뜻이다.

| 주요 대조 | 온체인 근거 | 판정 |
|---|---|---|
| BSC BANK | {link('bsc',bsc_rows[0]['sweep_tx'],'309,660개')} · 22초, {link('bsc',bsc_rows[1]['sweep_tx'],'139,837.0677개')} · 18초. 두 건 모두 0.000065 BNB 지급 | 같은 0xab785927… 수신처로 집금. 기존 지원 |
| Base Superform | {link('base',up['tx'],'UP 전송')} 포함 3회. 25,076.447049943864043784 + 55,784 + 23,836개, 첫 두 건은 0xc2093cff…로 집결 | [업비트 UP2](https://datalab.upbit.com/assets/UP2/summary)와 [토큰 명칭](https://static.upbit.com/whitepaper/ko/UP2.pdf) 대조. 기지원 |
| Arbitrum·Kaia | 0.000001375 ETH 이후 MLK 5건, 0.0017875 KAIA 이후 USDT 8건 | Kaia의 USD₮는 [공식 계약 주소](https://docs.kaia.io/build/tutorials/ga-tutorial/ga-integration/)를 대조해 기지원 처리 |
| Optimism UN1 | {link('op',un['tx'],'1,000개 로그')} · decimals 18, 공급량 {un['supply']}개, 발신·수신 잔액 모두 전후 0 | 가짜 로그 유형으로 제외. 원화 미적용 |
| ETH 잡음 | ERC20 / Token 수량 변화 6쌍은 잔액·총공급량 대조 불통과. 유사 문자·PVC·TENEO와 대출 예치·부채 토큰 별도 제외 | 유사 문자만으로 정상 토큰과 동일시하지 않음 |

### XRPL · TrustSet과 Destination Tag

검증 원장 **109,334,992~109,336,642**({kst(xr['first'])[11:]}~{kst(xr['last'])[11:]})의 8계정을 교차 조회했다. 성공 Payment {len(xrp)}건 중 태그가 있는 거래는 {sum(bool(x['destination_tag'])for x in xrp)}건이다. 16:36:18 이후는 186건 중 태그 180건이다. 운영 추정 3곳에서 신규 미상장 TrustSet 0건, 동일 수신지·발행자·통화·태그 정수 쌍 0건이다. 태그 없음과 숫자 0은 구분했다. [TrustSet](https://xrpl.org/docs/references/protocol/transactions/types/trustset) · [Payment](https://xrpl.org/docs/references/protocol/transactions/types/payment)

{xlines}

발행자는 `{rlusd['issuer']}`다. 이 값은 기준 시점의 기존 트러스트라인이며, 한도는 입금액에 포함하지 않았다. {link('xrp',rlusd['tx'],'17:09:51 RLUSD 79.81274392185575개')}는 태그 963538의 **비교용 주소** rGDreB…로 들어왔다. 업비트 운영 지갑으로 귀속시키지 않았다. [기존 이벤트 공지](https://upbit.com/service_center/notice?id=6929)도 대조했다.
"""
    repeated=Counter((r['chain'],r['wallet'],r['gas_kst'])for r in gas)
    assert all(x['verified']for x in load('lista-data'))
    low=set(nr['targets'])
    amt=matrix('eth')
    zero=low-{a for (a,t),v in amt.items() if v}
    assert len(zero)==91
    sol=load('sol-full-data')
    tron=next(v for v in load('trongrid-data')if v.get('transaction_id'))
    counter=Counter(x['hop'] for x in vals('paths') if x['track']=='T2')
    newp=next(x for x in load('graph-eth-data')['legs'] if x['hop']==2)
    aa,ff=d['audit']['total']
    q,g=d['audit']['공통']
    obs=load('end-eth')['time']
    watch={e['symbol']:e for e in alerts}
    listaprice=fiat(D(ltx['usd'])*D(rate))
    report+=f"""
## 3. Track 2 · 출금, 릴레이와 브리지

| 영역 | 확인된 경로와 판정 |
|---|---|
| Ethereum 출금 | 동시 분배 후보 파일 42곳 중 활동 기준 37곳과 기존 보조 2곳을 합쳐 메인 제외 39곳을 추적했다. 나머지 5곳은 비교용이다. 16:36 이후 원천 주소의 가스 외 송금 14건 중 저활동 1홉 5건, 고활동 7건, 직접 계약 등 2건이다. |
| 2~6홉 | 80~100%를 1~2곳에 전달한 경우 다음 주소를 확인했다. {link('eth',newp['hash'],'2홉 사례')} 등 3건은 계약·기관 또는 재방문 조건으로 중단했다. 신규 3~6홉 유효 연쇄는 미확인이다. 과거 경로 재확인과 구분한다. |
| 잔액 0·활동 주소 | ETH 237곳의 nonce와 코드를 확인했다. EOA 조건과 nonce 1~50을 만족한 99곳 중 91곳은 ETH 지정 157종에서 양수 응답이 없었다. 다른 계약까지 잔액이 0인지는 미확인이다. |
| 발신 이력·브리지 | 99곳의 nonce 총합 {len(proof)}건과 서로 다른 발신자·nonce 조합 {len(proof)}건을 원거래 및 영수증으로 대조했다. 빈 입력 {selectors['0x']}건, ERC-20 transfer 선택자 {selectors['0xa9059cbb']}건이다. [판별 규칙](../monitor/BRIDGES.md)으로 확인한 신규 브리지 호출은 0건이다. 브리지명·목적지 체인·업비트 미지원 여부·목적지 주소는 미확인이다. |
| 비ETH | Base·Arbitrum·Optimism·Linea의 추가 발신 검증은 각각 {load('graph-base')['calls']}·{load('graph-arb')['calls']}·{load('graph-op')['calls']}·{load('graph-linea')['calls']}건이다. BSC의 별도 대조 영수증은 {load('check-bsc')['verified']}건이다. Polygon 5,000 POL 직접 계약 등과 Avalanche 247 AVAX 고활동 수신지는 추적을 중단했다. |
| BSC LISTA | {link('bsc',ltx['tx'],'16:53:37 입금')} 8,182.35540465개 → {link('bsc',after['tx'],'17:00:08 동일량 출금')}. 발신 nonce 24,606인 0x41fbba5c…에서 0x52854a35…로 이동했다. 최종 0개. 같은 수신처에 앞서 10,045.41565611개도 이동했다. 운영 추정 가스 송금원 연결 미확인으로 제외했다. |
| Solana | 운영 추정 5곳과 SPL 계정 602곳의 [확정 서명](https://solana.com/docs/rpc/http/getsignaturesforaddress)을 대조했다. {link('solana',sol[0]['tx'],'2Z 9,400,000개 수신')}과 150,322.43·53,236.27·159,059.71611007개 출금의 토큰 잔액 변화를 검증했다. 기존 지원 자산이다. |
| Tron | [확정 계정 이력](https://developers.tron.network/reference/get-transaction-info-by-account-address)에서 위임 684건, 회수 714건, {link('tron',tron['transaction_id'],'JST 1,900,000개 출금')} 1건. 같은 해시의 계약 실행과 TRC-20 전송을 중복 집계하지 않았다. |
| 반환 패턴 | 0.12 ETH 지급 뒤 원송신자 복귀와 0x03f54240… 회수 여부를 분리했다. 이번 구간 신규 일치 0건. 이전 7건은 과거 대조 자료로 유지했다. |

### WATCH 2종의 계약별 근거

| 계약과 비교 범위 | 수량·변동 | 계약 단위와 공급량 | 최대 유동성 매칭 풀 기준 |
|---|---|---|---|
| [LOCUS](https://etherscan.io/token/{loc['token']}) · 0xb40d57d7… | 7,766,484.278379555977313302개 · 변화 0 | 18자리 · 7,000,000,000개 | 단가 $0.00607 · 유동성 $346.06 · 24시간 거래량 $0.09 · **{fiat(loc['krw'])}원** |
| [STC](https://etherscan.io/token/{stc['token']}) · 0x57d19bd6… 및 0xc62db995… | 5,005 + 5,005 = 10,010개 · 변화 0 | 18자리 · {stc['supply']}개 | 단가·유동성·24시간 거래량·원화 모두 **미확인** |

- LOCUS `{loc['token']}`은 [1,000개와 본물량을 포함한 입금](https://etherscan.io/tx/{watch['LOCUS']['tx']}) 3건을 재검증했다. 1,000 + 7,399,176 + 366,308.278379555977313302개다. 별도 0x57f32438…에 남은 600만 개는 가스 유입 전부터 존재해 합산하지 않았다. [동일 계약 DEX](https://dexscreener.com/ethereum/{loc['pair']}) 가격 기준 이전 63,453,885.18원 대비 47,142.56원 감소는 평가 시점의 차이다. 유동성이 작아 보유 전량의 실제 매도 가능 금액은 미확인이다.
- STC `{stc['token']}`는 0x96873852…에서 0x57d19bd6…를 거쳐 0xc62db995…로 이동한 [5개](https://etherscan.io/tx/{load('exact-eth-data')[0]['tx']})와 [5,000개](https://etherscan.io/tx/0x3fe29aabf0b333e7a10d6fb9f8cc617c1bc3297d8fffb15de3fb57a2008de437)를 확인했다. 경유량 5,005개와 별도 주소 24개를 총량에 더하지 않았다. [동일 계약 조회](https://api.dexscreener.com/latest/dex/tokens/{stc['token']})에서 평가할 풀을 확인하지 못했다.
- LISTA `{ltx['token']}`는 18자리, 총공급 10억 개다. [동일 계약 풀](https://dexscreener.com/bsc/{ltx['pair']}) 단가 $0.0794, 유동성 $84,029.26, 24시간 거래량 $22,630.01이다. 18:18:47 조회 자료와 동일 환율을 적용하면 경유량은 {listaprice}원, 최종 잔액은 0원이다. BSC AKE 5개, DONKEY 10개, WHY·Cheems 잔량과 Base CYPR·AIXBT는 종전 소액 또는 분배 표본이라 제외했다.

## 4. 검증 기준과 남은 범위

{native}

¹ 17:58에 저장한 조회 상한과 18:26:23~25에 다시 읽은 동일 기준 높이의 차이다. 이번 결과에는 후속 블록을 합치지 않았다. EVM 상한은 당시 머리 블록에서 체인별 설정값을 뺀 높이다. 순서대로 ETH 2, BSC 8, Base 4, Arbitrum 8, Optimism 4, Polygon 10, World 4, Linea 2, Avalanche 3, Kaia 3블록을 보류했고 재조회한 기준 해시 10개가 모두 일치했다. 합의 프로토콜의 finalized 태그를 일괄 적용한 값은 아니다.

EVM 23,745개 높이와 검증 원장 374개의 연속 구간을 처리했다. BSC·Base·Arbitrum·Optimism은 [공개 SQD](https://portal.sqd.dev/datasets)로 주소·주제 필터와 헤더 연결을 대조하고 관련 블록을 RPC로 재검증했다. Solana와 Tron은 계정 기준으로 상한까지 조회했다. 이 두 체인의 잔여 수치는 전 블록 커서를 인위적으로 전진시키지 않아 남은 값이다.

### 16:36 비교 구간 보강

{recent}

표의 구간은 연속 커서와 중복되며 두 수를 합산하지 않았다. BSC 보강 중 142,327,157~142,335,356에서 1,587개 주소의 분할 요청이 529로 실패했다. 해당 기간 미조사 부분이 남아 있다. 주요 송금원은 응답했고 마지막 미연결 수신처의 발신 nonce가 131→132로 늘어난 블록을 찾아 영수증을 대조했다. World Chain은 5개 주소의 39,640,028~39,642,728 토큰 로그를 추가 조회했다. Kaia와 World의 이전 시각부터 연속 커서 시작까지 모든 네이티브 이동은 미확인이다.

### 실제 balanceOf 응답

{matrix_table}

- **지정 계약 합계**　3,892개 고유 주소 × 체인·계약 733개 = **{d['pairs']:,}쌍**, 양수 {sum(v['positive']for v in d['matrix'].values()):,}쌍, 반환 미확인 0쌍. BSC는 원본 129개 BNB 행과 복수 체인 주소를 먼저 검사한 뒤 전체로 확장했다. Multicall3 양수·0·실패 대조군과 표준 ABI 결과를 대조했다. 공개 노드에 따라 과거 상태가 실패한 요청은 대체 노드에서 검증했다.
- **추가 검사**　ETH와 Avalanche는 Routescan 각 330곳을 페이지 끝까지 확인했다. ETH 과거·현재 목록과 이력의 합집합 2,238곳, 2,344개 계약, 23,565쌍에서 양수 19,200, 0 잔액 1,348, 비표준·반환 미확인 3,017쌍이다. 지정 계약과 중복되므로 더하지 않았다.
- **403 원인**　표준 브라우저 UA, HTTPS 리다이렉트, 호스트당 초당 0.8회와 오류 대기를 적용했다. Optimism은 explorer.optimism.io까지 301을 따랐다. 5곳 모두 응답 헤더에 `cf-mitigated=challenge`가 남았다. [공식 안내](https://docs.blockscout.com/rate-limits)와 [키 요건](https://docs.blockscout.com/devs/blockscout-api-responses-and-routes)에 따라 인증식 API 경로를 추가했다. 이번 검사는 공개 무키 조회만 사용했다. Linea의 홈페이지 이동은 API 응답에서 제외했다.
- **요청 감사**　수집기에 기록된 HTTP 시도 **{aa:,}건**, 실패 **{ff:,}건**. 공통·다중 체인 {q:,} / {g:,}건 포함. 재시도·다른 제공자에서 성공한 선행 오류가 포함된다. 저장 직전 중단된 호출과 배치 내부 개별 오류는 정확한 건수 미확인이다. [작업별 감사 원장]({file('http_audit')})에서 분리했다.
- **시장 기준**　[업비트 마켓](https://api.upbit.com/v1/market/all?isDetails=true) {len(ds['markets'])}개·389개 기호, [지갑](https://ccx.upbit.com/api/v1/status/wallet) {len(ds['wallet'])}개, [네트워크](https://ccx.upbit.com/api/v1/status/network/wallet) {len(ds['networks'])}개 조합·118개 네트워크, [공지](https://upbit.com/service_center/notice) 최근 100건, [Alpha](https://www.binance.com/bapi/defi/v1/public/wallet-direct/buw/wallet/cex/alpha/all/token/list) {len(ds['alpha'])}개 항목을 대조했다. [KRW-USDT](https://api.upbit.com/v1/ticker?markets=KRW-USDT) {fiat(rate)}원으로 1 USDT ≈ 1 USD를 적용했다. Alpha 오프라인 상태, 명칭 충돌, 구형·래핑 계약을 구분했다.
- **확인 한계**　유동성 없는 자산, 공식 지급·거래소 귀속, 공급량 변화 원인, 계약 교체·사고의 전체 이력은 미확인이다. 미등록 라우터·내부 호출·과거 폐쇄된 SPL 계정, 비ETH 주소의 전 생애 거래, 업비트 미지원 체인의 최종 수령은 포괄하지 못했다. 일부 저활동 주소의 장기 인덱스 조회가 실패해 ETH는 nonce와 직접 조회로 보완했다. 브리지 경로 0건은 이 조사에서 검증된 범위에 한한다.

## 자료와 재현

[경보]({file('alerts')}) · [발굴 지갑]({file('discovered_wallets')}) · [이동 경로·태그]({file('paths')}) · [브리지]({file('bridges')}) · [제외 사유]({file('ignored')}) · [체인별 상태]({file('chains')})

선행 테스트 64개와 추가 검증을 포함한 최종 테스트 67개가 통과했다. [기준 블록과 해시](../monitor/runs/20261230/targets.json), [입력 체크섬](../monitor/runs/20261230/inputs.sha256), [검증 로그](../monitor/runs/20261230/tests-final.log)를 보존했다. 조사 시점 스냅샷은 프로젝트 루트에서 `python3 -m monitor --export --snapshot 20261230`으로 다시 내보낼 수 있다. HTML 검색과 필터는 인터넷 없이 동작한다.
"""
    REPORT.with_suffix('.md').write_text(report)
    names=['alerts','discovered_wallets','paths','bridges','ignored','chains','gas_sweeps','new_since_1636','http_audit']
    with zipfile.ZipFile(REPORT.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED) as z:
        for f in (REPORT.with_suffix('.md'),html):z.write(f,'reports/'+f.name)
        for k in names:z.write(exports/(k+'.csv'),'monitor/exports/'+k+'.csv')
        for k in ('targets.json','inputs.sha256','tests-final.log','tests.log','totals.json'):
            z.write(R/k,'monitor/runs/20261230/'+k)
        for p in [PARENT/'reports/upbit_event_wallet_report_20261230.md',ROOT/'BRIDGES.md']:
            z.write(p,str(p.relative_to(PARENT)))
if __name__=='__main__':render()
