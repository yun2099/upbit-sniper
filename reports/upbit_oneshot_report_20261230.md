# 업비트 지갑 1회 온체인 추적 조사

**2026년 12월 30일 KST** · 블록 상한 확보 17:58:23~17:58:24 · 최종 가격 대조 18:19:29~18:19:42 · 내보내기 18:32:40

[검색·필터 HTML](upbit_oneshot_report_20261230.html)　[경보](../monitor/exports/alerts.csv)　[신규 33곳](../monitor/exports/new_since_1636.csv)　[지급·집금 513쌍](../monitor/exports/gas_sweeps.csv)　[이전 16:36 보고서](upbit_event_wallet_report_20261230.md)

## 결론

| CRITICAL | HIGH | WATCH | 신규 보류 | 확인된 미상장 집금 | 신규 브리지 경로 |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 2 | 0 | 0 | 0 |

**미상장 이벤트 물량으로 새로 분류할 근거가 충분한 사례는 없었다.** WATCH 2종은 16:36 조사의 LOCUS와 STC다. 두 계약 모두 관찰 구간의 대상 주소 수량이 유지됐다. 지급·집금 추정 513쌍은 전부 기존 지원 자산이었다. 보유·이동 사실에서 거래소 귀속, 상장 일정이나 이벤트 목적까지 확인할 수는 없다. [업비트 사전 확인 안내](https://support.upbit.com/hc/ko/articles/900006771163)

**범위의 한계**　10개 EVM 체인과 XRPL은 고정 상한까지 처리했다. Solana와 Tron은 확정 계정 이력을 조회했다. Base·Arbitrum·Optimism·Polygon·World Chain에서 Blockscout의 전체 보유 목록은 HTTP 403으로 **미확인**이다. 지정 계약 밖의 과거 보유와 미관측 경로가 남아 있다. 17:58 이후 블록은 이번 판정에서 제외했다.

## 1. 16:36:18 조사와 비교

| 항목 | 이전 조사 | 이번 실측과 판정 |
|---|---|---|
| 관찰 범위 | EVM 3,859곳, 후속 저활동 주소 92곳 | 이전 주소와 신규 33곳을 합친 3,892곳. Ethereum 23, Kaia 5, Arbitrum 4, Base 1 추가. 소유권은 미확인 |
| 이벤트 시드 | 이전 보고서는 시드 입력 전 | LIT와 OPG 사례 2곳을 명시적으로 교차 검사. 둘 다 원본 3,020곳 안에 포함 |
| BSC | 직전 모니터 드라이런 4,320 / 1,244,240쌍 | 같은 기준 1,244,240 / 1,244,240쌍. 505계약 전체는 3,892곳에서 1,965,460쌍. 기존 별도 16:36 조사와 드라이런의 범위가 다름 |
| 신규 입금 | 과거 BSC 기준표에 해당 양수 잔액 없음 | [17:57:34 AEON 입금](https://bscscan.com/tx/0xc70477773d0784ba00bf10eb9713b281a77d9ec791f297e4b52df8fc99d9ef7a) 51,136.77500969개. 같은 수량의 잔액 확인. 기존 지원 자산 |
| ETH 잔액 변화 | 과거 보유 및 전송 이력 | 추가 검사 23,565쌍에서 과거 보유 목록 수량과 달랐던 유효 응답 444쌍. 신규 입금 건수로 해석할 수 없음 |
| 인덱스·비ETH | 탐색기 403과 일부 로그 공백 | 5곳에서 403 재현. 공개 RPC와 SQD로 확인 구간을 보완. 검증 원장, SPL 소유 계정, TronGrid를 별도 대조 |

신규 지갑은 이전 3,859곳과 기존 시드를 뺀 이번 관측 주소다. 예를 들어 [0x0d7623f5af33bde55f4eed6091991ec9813033a4](https://etherscan.io/tx/0x06224760ef1fe97d0651e453c8bedf6048c4bd6762c3208d92d5a6646ff6009e)는 17:57:23에 저활동 대상으로 확인했다. [전체 감시·발굴 이력](../monitor/exports/discovered_wallets.csv)에는 이전 감시 주소와 중복 역할도 포함된다. 신규 수는 [차집합 파일](../monitor/exports/new_since_1636.csv)에서 고유 주소로 계산했다.

## 2. Track 1 · 이벤트 지갑, 가스 지급과 집금

- **0x5bfa17cdc3d298f5d10c05a17b22c96b2c342220**　10개 체인 지정 계약에서 양수 잔액 0쌍. ETH 보유 목록도 비어 있었다. 과거 LIT 10 + 79,990 패턴의 신규 반복은 미확인.
- **0x38c7cd27b15675489c5a9d369e6a40a748667946**　지정 계약에서 ETH FORT 2.33333, BSC APR 9.53 및 HAEDAL을 확인했다. APR의 [계약](https://bscscan.com/token/0x299ad4299da5b2b93fba4c96967b040c7f611099)은 온체인 aPriori, Alpha Capricorn으로 이름이 다르다. 기존 9.53개 유지, 단가·원화 **미확인**. ETH의 SLOP 5개, BICO 100개와 비표준 기호 잔액도 이전 수량과 같았다. 과거 OPG 100 + 1,199,900의 신규 반복은 미확인.
- **정수 패턴**　동일 송신자·수신자·계약의 서로 다른 입금에서 테스트 1~1,000개, 본물량이 더 크고 합이 10,000의 양의 배수인 조합을 살폈다. 신규 미상장 정수 쌍은 확인되지 않았다. 주소가 다른 발신 주체의 동일성은 미확인이다.

| 체인 | 지급 | 수신처 | 지원 자산 이동 | 10~60초 | 주요 기호와 건수 |
| --- | --- | --- | --- | --- | --- |
| Ethereum | 349 | 126 | 349 | 193 | RED 92, ARKM 48, SUPER 35 |
| BNB Smart Chain | 2 | 2 | 2 | 2 | BANK 2 |
| Base | 120 | 37 | 120 | 109 | EDGE 44, O 17, ICNT 12 |
| Arbitrum | 5 | 5 | 5 | 3 | MLK 5 |
| Optimism | 24 | 16 | 24 | 24 | WCT 24 |
| Polygon | 0 | 0 | 0 | 0 | 해당 없음 |
| World Chain | 4 | 3 | 4 | 4 | WLD 4 |
| Linea | 1 | 1 | 1 | 1 | LINEA 1 |
| Avalanche | 0 | 0 | 0 | 0 | 해당 없음 |
| Kaia | 8 | 8 | 8 | 8 | USD₮ 8 |

가스 지급 **513건**, 고유 수신처 **151곳**, 연결된 전송 **513건**이다. 동일 체인·수신처에서 300초 이내의 미사용 전송을 지급 순서대로 하나씩 대응했다. 양쪽 해시는 각각 513개다. 7~9초 13건, 10~60초 344건, 61~96초 156건이다. 반복 지급과 같은 블록 안에서의 정확한 비용 귀속은 미확인이다. 표의 0은 확인 범위에서 해당 조건이 없었다는 뜻이다.

| 주요 대조 | 온체인 근거 | 판정 |
|---|---|---|
| BSC BANK | [309,660개](https://bscscan.com/tx/0x8e5e886024adbda0b21a2eee7f5cb50bb53bd71ebc3aa8c1b6609b75e2e934ec) · 22초, [139,837.0677개](https://bscscan.com/tx/0xf3abb3ebbae99db1f8b4ee5f9b49f90427849ecd2ee239126e0df14b15022150) · 18초. 두 건 모두 0.000065 BNB 지급 | 같은 0xab785927… 수신처로 집금. 기존 지원 |
| Base Superform | [UP 전송](https://basescan.org/tx/0x842816e8b974ec6da8fb477e49abcd9f31168ef2d83dd4b38d01b4f02eda8007) 포함 3회. 25,076.447049943864043784 + 55,784 + 23,836개, 첫 두 건은 0xc2093cff…로 집결 | [업비트 UP2](https://datalab.upbit.com/assets/UP2/summary)와 [토큰 명칭](https://static.upbit.com/whitepaper/ko/UP2.pdf) 대조. 기지원 |
| Arbitrum·Kaia | 0.000001375 ETH 이후 MLK 5건, 0.0017875 KAIA 이후 USDT 8건 | Kaia의 USD₮는 [공식 계약 주소](https://docs.kaia.io/build/tutorials/ga-tutorial/ga-integration/)를 대조해 기지원 처리 |
| Optimism UN1 | [1,000개 로그](https://optimistic.etherscan.io/tx/0x20731cc106f95233239494c6482a8402bab3c04698a7554900847c489a806966) · decimals 18, 공급량 0.0000000000001개, 발신·수신 잔액 모두 전후 0 | 가짜 로그 유형으로 제외. 원화 미적용 |
| ETH 잡음 | ERC20 / Token 수량 변화 6쌍은 잔액·총공급량 대조 불통과. 유사 문자·PVC·TENEO와 대출 예치·부채 토큰 별도 제외 | 유사 문자만으로 정상 토큰과 동일시하지 않음 |

### XRPL · TrustSet과 Destination Tag

검증 원장 **109,334,992~109,336,642**(16:12:00~17:58:20)의 8계정을 교차 조회했다. 성공 Payment 253건 중 태그가 있는 거래는 245건이다. 16:36:18 이후는 186건 중 태그 180건이다. 운영 추정 3곳에서 신규 미상장 TrustSet 0건, 동일 수신지·발행자·통화·태그 정수 쌍 0건이다. 태그 없음과 숫자 0은 구분했다. [TrustSet](https://xrpl.org/docs/references/protocol/transactions/types/trustset) · [Payment](https://xrpl.org/docs/references/protocol/transactions/types/payment)

| 운영 추정 지갑 | 발행자와 통화 | 한도 | 잔액 |
| --- | --- | --- | --- |
| rPoCnZVpwXHyX2UWXduSosLXqBZJy8Ds32 | rMxCKb… · RLUSD | 500,000,000 | 159564.7400881341 |
| rYmTPYVPLv4EbhTN4Uw8nfvjyShLGESMV | rMxCKb… · RLUSD | 500,000,000 | 27.839779 |
| rsZHstk4kkEaNgGvVEDQ47fUanUF5LoEmU | rMxCKb… · RLUSD | 500,000,000 | 1273272.663835117 |

발행자는 `rMxCKbEDwqr76QuheSUMdEGf4B9xJ8m5De`다. 이 값은 기준 시점의 기존 트러스트라인이며, 한도는 입금액에 포함하지 않았다. [17:09:51 RLUSD 79.81274392185575개](https://xrpscan.com/tx/DD8F0F999113025A075C8BAFB7A79F4E4075BA075F52EA71788B260B5BE307A7)는 태그 963538의 **비교용 주소** rGDreB…로 들어왔다. 업비트 운영 지갑으로 귀속시키지 않았다. [기존 이벤트 공지](https://upbit.com/service_center/notice?id=6929)도 대조했다.

## 3. Track 2 · 출금, 릴레이와 브리지

| 영역 | 확인된 경로와 판정 |
|---|---|
| Ethereum 출금 | 동시 분배 후보 파일 42곳 중 활동 기준 37곳과 기존 보조 2곳을 합쳐 메인 제외 39곳을 추적했다. 나머지 5곳은 비교용이다. 16:36 이후 원천 주소의 가스 외 송금 14건 중 저활동 1홉 5건, 고활동 7건, 직접 계약 등 2건이다. |
| 2~6홉 | 80~100%를 1~2곳에 전달한 경우 다음 주소를 확인했다. [2홉 사례](https://etherscan.io/tx/0x88ee63c086c35569dee18d2f7f713acc097c36002c48374f8111e8a8e2bcfb04) 등 3건은 계약·기관 또는 재방문 조건으로 중단했다. 신규 3~6홉 유효 연쇄는 미확인이다. 과거 경로 재확인과 구분한다. |
| 잔액 0·활동 주소 | ETH 237곳의 nonce와 코드를 확인했다. EOA 조건과 nonce 1~50을 만족한 99곳 중 91곳은 ETH 지정 157종에서 양수 응답이 없었다. 다른 계약까지 잔액이 0인지는 미확인이다. |
| 발신 이력·브리지 | 99곳의 nonce 총합 813건과 서로 다른 발신자·nonce 조합 813건을 원거래 및 영수증으로 대조했다. 빈 입력 277건, ERC-20 transfer 선택자 536건이다. [판별 규칙](../monitor/BRIDGES.md)으로 확인한 신규 브리지 호출은 0건이다. 브리지명·목적지 체인·업비트 미지원 여부·목적지 주소는 미확인이다. |
| 비ETH | Base·Arbitrum·Optimism·Linea의 추가 발신 검증은 각각 120·3·24·1건이다. BSC의 별도 대조 영수증은 12건이다. Polygon 5,000 POL 직접 계약 등과 Avalanche 247 AVAX 고활동 수신지는 추적을 중단했다. |
| BSC LISTA | [16:53:37 입금](https://bscscan.com/tx/0xcca052d92a1695dac346914e3802fbabb8ca2f50e51201edbfd9c9f422a58bf6) 8,182.35540465개 → [17:00:08 동일량 출금](https://bscscan.com/tx/0xb8e4be05976a9cb28b94387d028cf0461380e5301122d6dd741421e30ac56297). 발신 nonce 24,606인 0x41fbba5c…에서 0x52854a35…로 이동했다. 최종 0개. 같은 수신처에 앞서 10,045.41565611개도 이동했다. 운영 추정 가스 송금원 연결 미확인으로 제외했다. |
| Solana | 운영 추정 5곳과 SPL 계정 602곳의 [확정 서명](https://solana.com/docs/rpc/http/getsignaturesforaddress)을 대조했다. [2Z 9,400,000개 수신](https://solscan.io/tx/ByzBQHyPCX6kYcCt4te235aPUPoxhQP5xoQ1A21fqFvhhKwbbFN37RpNfsAVSH3Bmv6d3VMH1zPLoTtPuvjCPii)과 150,322.43·53,236.27·159,059.71611007개 출금의 토큰 잔액 변화를 검증했다. 기존 지원 자산이다. |
| Tron | [확정 계정 이력](https://developers.tron.network/reference/get-transaction-info-by-account-address)에서 위임 684건, 회수 714건, [JST 1,900,000개 출금](https://tronscan.org/#/transaction/4686e14e24fda181cbc810833dfedf15a726b6481620e5231da30672379a5684) 1건. 같은 해시의 계약 실행과 TRC-20 전송을 중복 집계하지 않았다. |
| 반환 패턴 | 0.12 ETH 지급 뒤 원송신자 복귀와 0x03f54240… 회수 여부를 분리했다. 이번 구간 신규 일치 0건. 이전 7건은 과거 대조 자료로 유지했다. |

### WATCH 2종의 계약별 근거

| 계약과 비교 범위 | 수량·변동 | 계약 단위와 공급량 | 최대 유동성 매칭 풀 기준 |
|---|---|---|---|
| [LOCUS](https://etherscan.io/token/0xc64500dd7b0f1794807e67802f8abbf5f8ffb054) · 0xb40d57d7… | 7,766,484.278379555977313302개 · 변화 0 | 18자리 · 7,000,000,000개 | 단가 $0.00607 · 유동성 $346.06 · 24시간 거래량 $0.09 · **63,406,742.62원** |
| [STC](https://etherscan.io/token/0x1375e2c9adfd7cc25e5bbce235cd126708ab8ce1) · 0x57d19bd6… 및 0xc62db995… | 5,005 + 5,005 = 10,010개 · 변화 0 | 18자리 · 170976549.613212810692020729개 | 단가·유동성·24시간 거래량·원화 모두 **미확인** |

- LOCUS `0xc64500dd7b0f1794807e67802f8abbf5f8ffb054`은 [1,000개와 본물량을 포함한 입금](https://etherscan.io/tx/0x148c82c5da82c8bbd468fc2882d63503764f7567dccc5c3211a68409e0084e4c) 3건을 재검증했다. 1,000 + 7,399,176 + 366,308.278379555977313302개다. 별도 0x57f32438…에 남은 600만 개는 가스 유입 전부터 존재해 합산하지 않았다. [동일 계약 DEX](https://dexscreener.com/ethereum/0x7272daa57012cf14578b853a356d750aaaad04fc2a5cba0e8873bbfbe2c09028) 가격 기준 이전 63,453,885.18원 대비 47,142.56원 감소는 평가 시점의 차이다. 유동성이 작아 보유 전량의 실제 매도 가능 금액은 미확인이다.
- STC `0x1375e2c9adfd7cc25e5bbce235cd126708ab8ce1`는 0x96873852…에서 0x57d19bd6…를 거쳐 0xc62db995…로 이동한 [5개](https://etherscan.io/tx/0x1ef589008adba2aaad3b0445ea1ae6c14f0ef2112efdea6479c537f454f7c119)와 [5,000개](https://etherscan.io/tx/0x3fe29aabf0b333e7a10d6fb9f8cc617c1bc3297d8fffb15de3fb57a2008de437)를 확인했다. 경유량 5,005개와 별도 주소 24개를 총량에 더하지 않았다. [동일 계약 조회](https://api.dexscreener.com/latest/dex/tokens/0x1375e2c9adfd7cc25e5bbce235cd126708ab8ce1)에서 평가할 풀을 확인하지 못했다.
- LISTA `0xfceb31a79f71ac9cbdcf853519c1b12d379edc46`는 18자리, 총공급 10억 개다. [동일 계약 풀](https://dexscreener.com/bsc/0xf45df4a277a6dd0f2f1653742e03d4e77695e3bc2adc68cbe4753fe9d6d6b801) 단가 $0.0794, 유동성 $84,029.26, 24시간 거래량 $22,630.01이다. 18:18:47 조회 자료와 동일 환율을 적용하면 경유량은 873,818.28원, 최종 잔액은 0원이다. BSC AKE 5개, DONKEY 10개, WHY·Cheems 잔량과 Base CYPR·AIXBT는 종전 소액 또는 분배 표본이라 제외했다.

## 4. 검증 기준과 남은 범위

| 체인 | 연속 블록 또는 계정 조회 구간 | 기준 높이 | 커서 잔여 | 후속 증가¹ | 요청 / 실패 | 확인 방식 |
| --- | --- | --- | --- | --- | --- | --- |
| Ethereum | 26,742,023~26,742,068 | 26,742,068 | 0 | 140 | 3,271 / 229 | 블록 RPC |
| BNB Smart Chain | 142,336,007~142,339,757 | 142,339,757 | 0 | 3,733 | 778 / 134 | RPC 및 주소 필터·헤더 대조 |
| Base | 77,145,176~77,153,635 | 77,153,635 | 0 | 8,402 | 1,831 / 18 | RPC 및 주소 필터·헤더 대조 |
| Arbitrum | 537,997,411~538,003,706 | 538,003,706 | 0 | 6,130 | 974 / 58 | RPC 및 주소 필터·헤더 대조 |
| Optimism | 161,510,461~161,511,159 | 161,511,159 | 0 | 840 | 651 / 73 | RPC 및 주소 필터·헤더 대조 |
| Polygon | 99,942,761~99,943,701 | 99,943,701 | 0 | 1,120 | 469 / 42 | 블록 RPC |
| World Chain | 39,642,066~39,642,728 | 39,642,728 | 0 | 840 | 199 / 6 | 블록 RPC |
| Linea | 33,036,535~33,036,561 | 33,036,561 | 0 | 172 | 53 / 7 | 블록 RPC |
| Avalanche | 104,437,820~104,439,153 | 104,439,153 | 0 | 1,584 | 527 / 1 | 블록 RPC |
| Kaia | 236,410,234~236,411,761 | 236,411,761 | 0 | 1,681 | 229 / 0 | 블록 RPC |
| Solana | 487,728,035~487,735,999 | 487,735,999 | 7,965 | 7,806 | 681 / 17 | 확정 서명 · 지갑 5 + SPL 602 |
| Tron | 89,314,756~89,315,300 | 89,315,300 | 545 | 561 | 16 / 0 | TronGrid 확정 계정 1 |
| XRPL | 109,336,269~109,336,642 | 109,336,642 | 0 | 435 | 435 / 0 | 검증 원장 및 8계정 |

¹ 17:58에 저장한 조회 상한과 18:26:23~25에 다시 읽은 동일 기준 높이의 차이다. 이번 결과에는 후속 블록을 합치지 않았다. EVM 상한은 당시 머리 블록에서 체인별 설정값을 뺀 높이다. 순서대로 ETH 2, BSC 8, Base 4, Arbitrum 8, Optimism 4, Polygon 10, World 4, Linea 2, Avalanche 3, Kaia 3블록을 보류했고 재조회한 기준 해시 10개가 모두 일치했다. 합의 프로토콜의 finalized 태그를 일괄 적용한 값은 아니다.

EVM 23,745개 높이와 검증 원장 374개의 연속 구간을 처리했다. BSC·Base·Arbitrum·Optimism은 [공개 SQD](https://portal.sqd.dev/datasets)로 주소·주제 필터와 헤더 연결을 대조하고 관련 블록을 RPC로 재검증했다. Solana와 Tron은 계정 기준으로 상한까지 조회했다. 이 두 체인의 잔여 수치는 전 블록 커서를 인위적으로 전진시키지 않아 남은 값이다.

### 16:36 비교 구간 보강

| 체인 | 보강 인덱스 구간 | 처음 블록 KST | 주소 수 |
| --- | --- | --- | --- |
| Ethereum | 26,741,618~26,742,068 | 16:26:47 | 3584 |
| BNB Smart Chain | 142,327,157~142,339,757 | 16:23:45 | 3537 |
| Arbitrum | 537,981,006~538,003,706 | 16:18:33 | 3539 |
| Optimism | 161,508,459~161,511,159 | 16:28:15 | 3538 |
| Polygon | 99,939,801~99,943,701 | 16:20:37 | 3537 |
| Base | 77,125,935~77,153,635 | 16:26:02 | 3538 |
| Linea | 33,035,911~33,036,561 | 15:54:36 | 3538 |
| Avalanche | 104,430,953~104,439,153 | 15:26:29 | 3538 |

표의 구간은 연속 커서와 중복되며 두 수를 합산하지 않았다. BSC 보강 중 142,327,157~142,335,356에서 1,587개 주소의 분할 요청이 529로 실패했다. 해당 기간 미조사 부분이 남아 있다. 주요 송금원은 응답했고 마지막 미연결 수신처의 발신 nonce가 131→132로 늘어난 블록을 찾아 영수증을 대조했다. World Chain은 5개 주소의 39,640,028~39,642,728 토큰 로그를 추가 조회했다. Kaia와 World의 이전 시각부터 연속 커서 시작까지 모든 네이티브 이동은 미확인이다.

### 실제 balanceOf 응답

| 체인 | 고유 지갑 | 계약 | 응답 쌍 | 양수 | 반환 미확인 |
| --- | --- | --- | --- | --- | --- |
| Ethereum | 3,892 | 157 | 611,044 | 762 | 0 |
| BNB Smart Chain | 3,892 | 505 | 1,965,460 | 16 | 0 |
| Base | 3,892 | 51 | 198,492 | 109 | 0 |
| Arbitrum | 3,892 | 8 | 31,136 | 109 | 0 |
| Optimism | 3,892 | 5 | 19,460 | 18 | 0 |
| Polygon | 3,892 | 2 | 7,784 | 4 | 0 |
| World Chain | 3,892 | 1 | 3,892 | 4 | 0 |
| Linea | 3,892 | 1 | 3,892 | 1 | 0 |
| Avalanche | 3,892 | 2 | 7,784 | 2 | 0 |
| Kaia | 3,892 | 1 | 3,892 | 4 | 0 |

- **지정 계약 합계**　3,892개 고유 주소 × 체인·계약 733개 = **2,852,836쌍**, 양수 1,029쌍, 반환 미확인 0쌍. BSC는 원본 129개 BNB 행과 복수 체인 주소를 먼저 검사한 뒤 전체로 확장했다. Multicall3 양수·0·실패 대조군과 표준 ABI 결과를 대조했다. 공개 노드에 따라 과거 상태가 실패한 요청은 대체 노드에서 검증했다.
- **추가 검사**　ETH와 Avalanche는 Routescan 각 330곳을 페이지 끝까지 확인했다. ETH 과거·현재 목록과 이력의 합집합 2,238곳, 2,344개 계약, 23,565쌍에서 양수 19,200, 0 잔액 1,348, 비표준·반환 미확인 3,017쌍이다. 지정 계약과 중복되므로 더하지 않았다.
- **403 원인**　표준 브라우저 UA, HTTPS 리다이렉트, 호스트당 초당 0.8회와 오류 대기를 적용했다. Optimism은 explorer.optimism.io까지 301을 따랐다. 5곳 모두 응답 헤더에 `cf-mitigated=challenge`가 남았다. [공식 안내](https://docs.blockscout.com/rate-limits)와 [키 요건](https://docs.blockscout.com/devs/blockscout-api-responses-and-routes)에 따라 인증식 API 경로를 추가했다. 이번 검사는 공개 무키 조회만 사용했다. Linea의 홈페이지 이동은 API 응답에서 제외했다.
- **요청 감사**　수집기에 기록된 HTTP 시도 **10,631건**, 실패 **647건**. 공통·다중 체인 517 / 62건 포함. 재시도·다른 제공자에서 성공한 선행 오류가 포함된다. 저장 직전 중단된 호출과 배치 내부 개별 오류는 정확한 건수 미확인이다. [작업별 감사 원장](../monitor/exports/http_audit.csv)에서 분리했다.
- **시장 기준**　[업비트 마켓](https://api.upbit.com/v1/market/all?isDetails=true) 946개·389개 기호, [지갑](https://ccx.upbit.com/api/v1/status/wallet) 423개, [네트워크](https://ccx.upbit.com/api/v1/status/network/wallet) 436개 조합·118개 네트워크, [공지](https://upbit.com/service_center/notice) 최근 100건, [Alpha](https://www.binance.com/bapi/defi/v1/public/wallet-direct/buw/wallet/cex/alpha/all/token/list) 690개 항목을 대조했다. [KRW-USDT](https://api.upbit.com/v1/ticker?markets=KRW-USDT) 1,345.00원으로 1 USDT ≈ 1 USD를 적용했다. Alpha 오프라인 상태, 명칭 충돌, 구형·래핑 계약을 구분했다.
- **확인 한계**　유동성 없는 자산, 공식 지급·거래소 귀속, 공급량 변화 원인, 계약 교체·사고의 전체 이력은 미확인이다. 미등록 라우터·내부 호출·과거 폐쇄된 SPL 계정, 비ETH 주소의 전 생애 거래, 업비트 미지원 체인의 최종 수령은 포괄하지 못했다. 일부 저활동 주소의 장기 인덱스 조회가 실패해 ETH는 nonce와 직접 조회로 보완했다. 브리지 경로 0건은 이 조사에서 검증된 범위에 한한다.

## 자료와 재현

[경보](../monitor/exports/alerts.csv) · [발굴 지갑](../monitor/exports/discovered_wallets.csv) · [이동 경로·태그](../monitor/exports/paths.csv) · [브리지](../monitor/exports/bridges.csv) · [제외 사유](../monitor/exports/ignored.csv) · [체인별 상태](../monitor/exports/chains.csv)

선행 테스트 64개와 추가 검증을 포함한 최종 테스트 67개가 통과했다. [기준 블록과 해시](../monitor/runs/20261230/targets.json), [입력 체크섬](../monitor/runs/20261230/inputs.sha256), [검증 로그](../monitor/runs/20261230/tests-final.log)를 보존했다. 조사 시점 스냅샷은 프로젝트 루트에서 `python3 -m monitor --export --snapshot 20261230`으로 다시 내보낼 수 있다. HTML 검색과 필터는 인터넷 없이 동작한다.
