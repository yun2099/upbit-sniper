# 빗썸 이벤트 지갑 검증과 업비트 3종 상장 전후 추적

## 핵심 판단

2026-12-31 · 모든 시각 KST(UTC+9) · 공지 기준 2026-12-31 13:27:48 · [업비트 공지 #6957](https://upbit.com/service_center/notice?id=6957). Ethereum은 2026-12-31 16:42:11, Solana는 2026-12-31 16:43:05까지 대조했다.

**빗썸 이벤트 지갑 2곳이 편입 기준을 통과했다.** Base와 BSC에서 각각 세 종목이 동일 주소로 두 번에 걸쳐 들어왔고, 각 합계가 그대로 별도 집금처로 나갔다. 이벤트 주소와 집금처 모두 B의 첫 가스 공급원과 연결된다. ‘확정 후보’는 이 조사에서 정한 운영상 분류이며 거래소의 소유 확인은 미확인이다.

**업비트 공지 전에 세 종목의 상장 준비를 직접 입증한 거래는 찾지 못했다.** USDGO의 10 + 59,990 발행은 업비트 연결이 미확인이다. 공지 후에는 USDGO와 POPCAT이 같은 운영 수수료 지급원을 썼고, 각각 0.01개씩 같은 상대로 보낸 뒤 돌려받았다. TURBO 24건은 가스 지급 48~84초 뒤 모였다.

상시 감시 시드 **14곳**을 추가했다. 빗썸 5곳과 업비트 9곳이다. T4 우선 편입 기준을 55점으로 바꾸면 공지 전 저장본에서 22개가 28개로 늘지만 TURBO의 T3 사전 조건 일치는 0건이다.

[거래 3,094행](postmortem_20261231_txs.csv) · [빗썸 후보·범위 21행](bithumb_multichain_candidates_20261231.csv) · [시드 14행](new_seeds_added_20261231.csv) · [오프라인 검색](upbit_bithumb_action_report_20261231.html)

## 1  빗썸 B와 교체 감시

B는 0x46e21fa3a6b5d2ec25dd756d445891e3ef9fbb51이다. 공통 EVM 시드로 두고, Ethereum 공급원 두 곳과 함께 BT 트랙에 등록했다. Ethereum #26,748,781에서 잔액은 0.273845448178613196 ETH였다. 과거 양수 유입 364건의 ERC-20 기록과 119건의 외부 ETH 송금을 조사했다. HyperEVM #55,352,300의 네이티브 잔액은 0 HYPE였다. KNTQ 과거 전송은 이번에 재검증하지 않았다.

| 시각 | 증거 | 수량 | 거래 |
| --- | --- | --- | --- |
| 2025-03-21 15:44:11 | 최초 공급원 0x4c18e3a2…43edf | 0.1 ETH | [0x59ef45ec…c3f9b](https://etherscan.io/tx/0x59ef45ec15a63dbb725ee6a7081a9419a13d35cb92de18958c1dc18954cc3f9b) |
| 2025-03-25 18:05:59 | 이전 지갑 추정 0xf41407a0…04416 | 0.5719932533313 ETH | [0x7b6ce050…635e2](https://etherscan.io/tx/0x7b6ce050f636712dfbf7b8616310b8383dcbd96adc0ab4494769cb0380d635e2) |
| 2025-05-09 07:04:35 | 0xf06f96fc…6ad55 → B | 1 ES | [0xa4fed7b8…29bde](https://etherscan.io/tx/0xa4fed7b826182cc0f0ed3fa5805f8b45a7ab491aa3ddca772e946d8be1129bde) |
| 2025-06-24 19:29:59 | 0x00680ce5…9c341 → B | 100 NEWT | [0x75578d38…b0fff](https://etherscan.io/tx/0x75578d381f245f31eace860a1f98c9f27e55be900d95288d577bc19b150b0fff) |
| 2025-06-24 22:35:23 | 0x00680ce5…9c341 → B | 299900 NEWT | [0x29e3034b…c7560](https://etherscan.io/tx/0x29e3034b9c9d59a1e5d940db5178cfb7ed30cda5c8f32215b271a56ecf2c7560) |
| 2025-07-16 12:53:35 | 대형 공급원 0xef317e43…9b351 | 0.005 ETH | [0x40602d7a…7553f](https://etherscan.io/tx/0x40602d7ad84cb3a2d385224168164b8d9855249415870ef25285c1a7f047553f) |
| 2025-07-16 17:26:35 | 대형 공급원 0xef317e43…9b351 | 1349.995 ETH | [0x5f698c93…50cdf](https://etherscan.io/tx/0x5f698c939a1a5f574faebeb9ab90991b6d6c9cfa7824e99de37a28d18c050cdf) |
| 2025-10-18 19:07:35 | 대형 공급원 0xef317e43…9b351 | 0.11 ETH | [0x1a7f2ccf…f6d2d](https://etherscan.io/tx/0x1a7f2ccfa41beed4bf9897821c0d3f250eccb3201ae9c3892be43d8e5b4f6d2d) |
| 2025-10-18 19:18:35 | 대형 공급원 0xef317e43…9b351 | 1128.98 ETH | [0x9ede0b2c…8d041](https://etherscan.io/tx/0x9ede0b2c358bf6426f13f46e68add1d51a5f36174ba95054f1760688d9e8d041) |
| 2025-10-19 19:00:35 | 대형 공급원 0xef317e43…9b351 | 173.802 ETH | [0x9b4497e3…bfe49](https://etherscan.io/tx/0x9b4497e30b64211d72c790ce66a7748ca72e52ff8e17a418bb8f962e02abfe49) |

이전 지갑 추정 주소의 전후 잔액은 0.572016820110134249 → 0.000004904315546249 ETH다. 대형 지급 합계는 7월 1,350 ETH, 10월 1,302.892 ETH다. 지급 거래는 개별 행으로 구분했다.

빗썸 [공식 마켓 목록](https://api.bithumb.com/v1/market/all?isDetails=true) 2026-12-31 16:29:26 기준 505쌍을 확인했다. ES·NEWT 3건 모두 영수증과 블록 전후 양측 잔액, 소수점, 총공급량을 대조했다. 미상장 가정 재생에서 ES 1개는 HIGH, NEWT는 100개 HIGH 후 299,900개가 합쳐져 CRITICAL이었다. 현재 목록 기준 NEWT는 기상장으로 제외된다. 과거 해당 시점의 전체 마켓 목록은 미확인이다.

| 경보 | 조건 | 처리 |
| --- | --- | --- |
| HIGH | 빗썸 미상장 1~1,000개 실제 증가 | 단독 테스트 의심 |
| CRITICAL | 30일 이내 같은 계약·송신처 또는 지정 클러스터의 후속 입금 | 정수 패턴 또는 합계 10,000개 이상 |
| HIGH | 직전 ETH 잔액의 80% 이상을 저활동 EOA로 송금 | 교체 의심, bithumb_watch 등록 |
| WATCH | 공급원에서 대상별 첫 관측 송금이 0.05~1 ETH | 신규 운영 지갑 가스 공급, 과거 전체 최초 여부 미확인 |

빗썸 목록은 300초간 캐시하며 만료 후 갱신 실패 시 토큰 경보를 보류한다. 업비트 상장 여부는 참고용이다. 교체 비율은 이전 블록 잔액과 같은 블록의 직접 송금·수수료를 반영했다. 내부 호출 잔액 변화는 미확인이다. 전용 테스트 16개에서 ACU·DOS·STRN·USDT, ALPHA·ODYSSEY·TENDIE의 0 잔액, DRYRUN 보유량 복제, 다중 배포, 피싱, 유니코드 사칭, 비적격 수신처와 재처리를 확인했다.

## 2  빗썸 체인별 이벤트 지갑

공급원 0x4c18e3a2e35ad4f324ecd34c88074271d0643edf의 2025년 말까지의 지급에서 수신처를 탐색했다. 이벤트별 공지일 전 7일부터 후 7일까지 양 끝 날짜를 포함했고 후속 전액 집금은 기간 밖까지 연장했다. 송수신자와 계약이 같은 두 입금, 정확한 원금 출금, 가스 연결과 여러 송신처에서 수취한 집금처를 대조했다.

**BASE · 확정 후보** 0xfe1b5c710c7bd388065b1219fa7565b28693d75c · [0x487b5cb0…f46ec](https://basescan.org/tx/0x487b5cb0ecb911df291d218cdc73e91b664a61c80e60f9706f53419528cf46ec)에서 첫 가스 지급 확인.

| 종목 | 테스트 KST | 본입금 KST | 합산 수량 | 전액 집금 KST | 집금처 · 송신처 수 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| [AVNT](https://feed.bithumb.com/notice/1649882) | 2025-09-15 13:37:03 | 2025-09-15 13:49:23 | 100 + 365,900 = 366,000 | 2025-09-29 17:39:59 | 0x1d0d523f…3d7a8 · 115 | [0xcf3cc0c7…b790b](https://basescan.org/tx/0xcf3cc0c708f93f139c92eb0ffdbb42d0f8b650a14e5ec8c6db55d12e618b790b) |
| [B3](https://feed.bithumb.com/notice/1648656) | 2025-05-28 13:54:45 | 2025-05-28 16:21:15 | 100 + 77,759,900 = 77,760,000 | 2025-06-25 17:39:31 | 0xbb026480…90299 · 119 | [0xa41a9b7c…bc138](https://basescan.org/tx/0xa41a9b7cd310c7bfb7b49545c7515767a95bf433ecb55c9f97ecd615770bc138) |
| [SAPIEN](https://feed.bithumb.com/notice/1651022) | 2025-12-06 01:04:23 | 2025-12-11 00:20:09 | 5 + 1,363,614 = 1,363,619 | 2025-12-19 16:47:19 | 0xff15cc6c…29ecf · 111 | [0x59ed66dd…2241d](https://basescan.org/tx/0x59ed66ddbf6b55fe183d6c99394499af92fa1cb6d544c8971a50cf076692241d) |

**BSC · 확정 후보** 0x700e61dd3aa4fa1e6a7ed9769bb25373c0f4da52 · [0x98748fe2…6b7cf](https://bscscan.com/tx/0x98748fe2964a72185f8067495eb93dd75afca349402ea0546e2afb3af6a6b7cf)에서 첫 가스 지급 확인.

| 종목 | 테스트 KST | 본입금 KST | 합산 수량 | 전액 집금 KST | 집금처 · 송신처 수 | 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| [PARTI](https://feed.bithumb.com/notice/1648386) | 2025-05-08 16:50:07 | 2025-05-08 17:36:20 | 100 + 1,299,900 = 1,300,000 | 2025-06-25 17:59:43 | 0x6ae7eb8c…6406c · 92 | [0xe11ebb5f…62272](https://bscscan.com/tx/0xe11ebb5f256933e12d4b2ca5d33300d214520ea49af5b79804b3e39b68862272) |
| [XTER](https://feed.bithumb.com/notice/1648688) | 2025-05-29 13:55:30 | 2025-05-29 14:19:26 | 1,008 + 3,998,992 = 4,000,000 | 2025-06-25 18:03:56 | 0x0fb83f57…e2fd8 · 75 | [0x5c2ec623…dc3eb](https://bscscan.com/tx/0x5c2ec623cb8b71e291ff19831561f341eeb255c564901eb354462e8a839dc3eb) |
| [CYS](https://feed.bithumb.com/notice/1652265) | 2026-03-12 15:39:24 | 2026-03-12 16:40:21 | 10 + 599,990 = 600,000 | 2026-03-23 14:43:30 | 0xa509c4a0…58d47 · 78 | [0xe4bbdb18…7cfb7](https://bscscan.com/tx/0xe4bbdb1853f3bfe0d3d83c016a67941d4988001ce0ae8e2662a562bbdf17cfb7) |

6종의 입금 12건·출금 6건 모두 영수증, 블록 전후 잔액 및 공급량이 일치했다. 이벤트 지갑 2곳과 종목별 집금처 6곳의 가스 지급도 송신·수신·원시 수량과 성공 영수증을 재검증했다. 송신처 수는 각 집금처의 해당 계약 초기 양수 수신 1,000건 기준이다. 계약별 유동성, 거래량, 송신처와 양쪽 공급 거래 해시는 빗썸 CSV에 있다.

B3 합계는 [빗썸 공지 보상 77,760,000개](https://feed.bithumb.com/notice/1648656)와 같다. [AVNT](https://feed.bithumb.com/notice/1649883), [SAPIEN](https://feed.bithumb.com/notice/1651022), [PARTI](https://feed.bithumb.com/notice/1648393), [XTER](https://feed.bithumb.com/notice/1648692)의 단일 행사 보상과 지갑 총액은 서로 다르며 차액 용도는 미확인이다. BSC의 지정 4종 중 PARTI만 이 경로를 확인해 같은 지갑의 공식 BSC 상장 종목 [XTER](https://feed.bithumb.com/notice/1648688)·[CYS](https://feed.bithumb.com/notice/1652265)까지 교차 검증했다. XTER의 최초 1,008개는 BT 1,000개 상한 밖이다.

**관찰 후보 1곳** · 0x3f89d3edc4a8a44ba2c9e9d795d6e1ed5606f52c에서 PARTI 30 + 9,999,970개를 확인했다. [0xdc0971c5…7f969](https://bscscan.com/tx/0xdc0971c5a590439928d7425226069b5a687430613255435be275e1e4cf57f969) · [0x13f5591e…21e46](https://bscscan.com/tx/0x13f5591eb77a2c7b90c25d225e25013fa164ac1b5cbeaf48c68f338916b21e46). 대상 4종 중 PARTI만 수신했고 유입 15건과 출금 36건에서 공급원 및 관련 집금처 연결이 없어 편입하지 않았다.

먼저 B, 두 공급원, 0x03599a2429871e6be1b154fb9c24691f9d301865 및 [핫월렛 라벨](https://basescan.org/address/0x17e5545b11b468072283cee1f066a059fb0dbf24) 0x17e5545b11b468072283cee1f066a059fb0dbf24, Ethereum NEWT 수취처의 Base·BSC 4종씩을 양방향 조회했다. 이 여섯 주소의 해당 계약 전송은 0건이었다. 동일한 EVM 주소를 다른 체인에서 운영한다는 가정은 두지 않았다.

| 체인 | B · 최초 공급원 · 대형 공급원 · F4 · 핫월렛 nonce | 최초 공급원 지급 | 확장 수신처 | 수신 페이지 상한 도달 |
| --- | --- | --- | --- | --- |
| BASE | 0 / 94 / 29695 / 0 / 0 | 94 | 42 | 5 |
| BSC | 0 / 116 / 72492 / 0 / 0 | 116 | 47 | 2 |

대형 공급원은 체인별 외부 입·출금 각각 첫 2,000건만 살폈다. 최초 공급원은 체인별 전체 외부 지급에서 해당 시기 수신처를 확장하고 대표 계약 수신을 주소별 1,000건까지 조회했다. 별도로 9개 공지일의 자정 전후 각 3,000건씩 54,000건을 검사했다. Base에서 첫 블록 역산이 실제 날짜와 달라 해당 표본은 폐기하고 과거 시각에 맞춰 재조회했다. 날짜별 15일 전체 전송 전수성은 미확인이다.

공식 공지 기준 [SHELL](https://feed.bithumb.com/notice/1647199)은 Ethereum, [BMT](https://feed.bithumb.com/notice/1647528)는 Solana, [STABLE](https://feed.bithumb.com/notice/1651109)은 자체 메인넷이다. 요청된 BSC 대응 계약은 비교에만 썼다. [CUDIS](https://feed.bithumb.com/notice/1650111)는 공지의 Solana 기준을 적용했다.

| 체인 | 종목 · 기준일 | 실측 범위 | 판정 근거 |
| --- | --- | --- | --- |
| BASE | BRETT · 2025-06-13 | 자정 전후 6,000건 · 2025-06-12 22:25:53 ~ 2025-06-13 01:25:55 · 정수 0쌍 | 공급원 연결 수신처는 있으나 해당 구간의 분할 입금과 집금 쌍 미확인 |
| BSC | SHELL · 2025-02-28 | 자정 전후 6,000건 · 2025-02-27 22:59:31 ~ 2025-02-28 02:01:28 · 정수 0쌍 | 빗썸 지원망과 BSC 불일치 · 해당 계약 표본만 조회, 귀속 제외 |
| BSC | SHELL · 2025-06-27 | 자정 전후 6,000건 · 2025-06-23 10:49:46 ~ 2025-07-03 01:07:14 · 정수 0쌍 | 빗썸 지원망과 BSC 불일치 · 해당 계약 표본만 조회, 귀속 제외 |
| BSC | BMT · 2025-03-18 | 자정 전후 6,000건 · 2025-03-17 21:56:29 ~ 2025-03-18 06:37:17 · 정수 0쌍 | 빗썸 지원망과 BSC 불일치 · 해당 계약 표본만 조회, 귀속 제외 |
| BSC | STABLE · 2025-12-11 | 자정 전후 6,000건 · 2025-12-10 23:46:14 ~ 2025-12-11 00:10:13 · 정수 0쌍 | 빗썸 지원망과 BSC 불일치 · 해당 계약 표본만 조회, 귀속 제외 |
| SOL | SONIC · 2025-01-10 | 311695529 ~ 314539072 중 5슬롯 · 성공 7,108건 · 양수 변화 0 | 라벨 4곳의 표준 ATA 서명 없음 · SQD 과부하 · 비표준 계정과 나머지 기간 미확인 |
| SOL | GRASS · 2025-04-25 | 334407652 ~ 337251195 중 5슬롯 · 성공 7,710건 · 양수 변화 1 | 라벨 4곳의 표준 ATA 서명 없음 · SQD 과부하 · 비표준 계정과 나머지 기간 미확인 |
| SOL | HUMA · 2025-07-01 | 349011609 ~ 351855152 중 5슬롯 · 성공 6,842건 · 양수 변화 0 | 라벨 4곳의 표준 ATA 서명 없음 · SQD 과부하 · 비표준 계정과 나머지 기간 미확인 |
| SOL | CUDIS · 2025-09-26 | 367987333 ~ 370830876 중 5슬롯 · 성공 5,701건 · 양수 변화 0 | 라벨 4곳의 표준 ATA 서명 없음 · SQD 과부하 · 비표준 계정과 나머지 기간 미확인 |
| SOL | SKR · 2026-01-22 | 393789806 ~ 396633349 중 5슬롯 · 성공 5,248건 · 양수 변화 1 | 라벨 4곳의 표준 ATA 서명 없음 · SQD 과부하 · 비표준 계정과 나머지 기간 미확인 |
| SUI | DEEP · 2025-01-08 | 96577980 ~ 101725217 중 5개 시점 · 250건 · 양수 변화 0 | 공식 GraphQL 잔액 변화 표본 · 빗썸 집금처와 나머지 시점 미확인 |
| SUI | WAL · 2025-03-27 | 124540176 ~ 129687411 중 5개 시점 · 250건 · 양수 변화 0 | 공식 GraphQL 잔액 변화 표본 · 빗썸 집금처와 나머지 시점 미확인 |
| SUI | BLUE · 2025-05-22 | 145418722 ~ 150565963 중 5개 시점 · 250건 · 양수 변화 2 | 공식 GraphQL 잔액 변화 표본 · 빗썸 집금처와 나머지 시점 미확인 |
| SUI | BLUE · 2025-09-30 | 192874205 ~ 198021443 중 5개 시점 · 250건 · 양수 변화 0 | 공식 GraphQL 잔액 변화 표본 · 빗썸 집금처와 나머지 시점 미확인 |

Solana는 [EqfdXQTL9r…6oRhx](https://solscan.io/account/EqfdXQTL9r8yzjgeTx3nceJBxH3gAMBjiQrUzsf6oRhx), [BKenVF6yfi…oGwwR](https://solscan.io/account/BKenVF6yfi2SLpz78JXWm5tv45GFt2VkvnGtQsQoGwwR), [ANUBao2a6x…hkJxf](https://solscan.io/account/ANUBao2a6xATKoNdFrnDADkjVYpcmLVcPp978RwhkJxf), [Fi3kigPLsF…aFMxS](https://solscan.io/account/Fi3kigPLsFtSvq7N1KBtz51C8Gc8XyMFWhYjbRkaFMxS) 라벨 4곳의 SPL·Token-2022 현재 계정과 5개 민트의 표준 ATA 20개 서명을 확인했다. 해당 ATA 이력은 0건이다. 날짜별 5개 슬롯 총 25개에서 성공 거래 32,609건을 대조했다. SQD는 GRASS·CUDIS 일부 구간만 응답했다. Sui는 [공식 GraphQL](https://www.docs.sui.io/develop/accessing-data/graphql/query-with-graphql)로 메타데이터와 공지일별 5개 시점의 거래 50건씩 총 1,000건을 대조했다. 거래당 잔액 변화 최대 10개 표본이며, 두 체인 모두 집금처 귀속은 미확인이다.

## 3  업비트 3종의 공지 전 72시간과 입금 개시

조사 시작은 2026-12-28 13:27:48이다. 이전 72시간 조사의 거래 원문과 인덱스를 재사용한 뒤, 14시대 자료에 후속 전송과 보조 검증을 추가했다. 같은 거래의 여러 전송은 별도 행이다. 사후 식별한 지갑을 당시 감시 실적에 넣지 않았다.

| KST | T0 대비 | 대상 | 관측 내용 | 근거 |
| --- | --- | --- | --- | --- |
| 2026-12-29 22:43:21 | T-38:44:27 | USDGO | 8개 발행, 업비트 연결 미확인 | [4AGirJqGHH…zKCQ7](https://solscan.io/tx/4AGirJqGHHTLcjexsytDz5BBa9Z4ttwUGS7ktkxhQbitqPkyCcJq7fiuqgmNhJDAM5T7DF2up6FBFbB8YP4zKCQ7) |
| 2026-12-30 03:57:54 | T-33:29:54 | USDGO | 10개 발행 | [3wChDEMx9h…yewXP](https://solscan.io/tx/3wChDEMx9hf1vWWZUJ8WFQURjyCMLxH5qymNouD9cGAmrXjFyX5C8zcvzf7Eeizw4PrLxu6k1HCo6NsXXJRyewXP) |
| 2026-12-30 05:49:49 | T-31:37:59 | USDGO | 59,990개 발행, 합계 60,000 | [35uEQk7tCM…7RBU1](https://solscan.io/tx/35uEQk7tCMby1eszUA2nefrMyRbjLsCP3MLVhP6UzmzWV4ToxHtZJ8KAa83u5eMeUvLoUGPwMYVcivsEw987RBU1) |
| 2026-12-30 11:34:44 | T-25:53:04 | SOL | 후속 왕복 상대가 2Jw5h…에 82 SOL 송금 | [HFUj5WEpQS…S46T5](https://solscan.io/tx/HFUj5WEpQSda18bCBgXWYkQcAPwRWkqnqRZu7MBTXV8RoZb96dwbNWf1Hd2MyT9rUKhCQuvtaZPKB3QREES46T5) |
| 2026-12-31 12:56:50 | T-00:30:58 | T4 | POPCAT 50위 70점 · TURBO 82위 58점 | 저장 회차 2 |
| 2026-12-31 13:27:48 | T+00:00:00 | 3종 | 업비트 거래지원 공지 | [#6957](https://upbit.com/service_center/notice?id=6957) |
| 2026-12-31 13:42:59 | T+00:15:11 | ETH | 기존 풀에서 집금처에 0.299809708108266 ETH 지급 | [0xb9c8ddc1…ed08a](https://etherscan.io/tx/0xb9c8ddc1bde2939a6e7326e186dcddc92f9dac394a1086eeddc7d9a5202ed08a) |
| 2026-12-31 13:44:58 | T+00:17:10 | CDN | 로고 3종의 현재 버전 수정 시각 | HTTP |
| 2026-12-31 13:46:53 | T+00:19:05 | USDGO | C4KZpdSQKn…SYeAe ATA 생성 및 8.989999개 수신 | [3rE987u2qG…SThnS](https://solscan.io/tx/3rE987u2qGxVJMcFtZcGaA4jLPcrNspxTHdspWTEbwGTnuLFtPks4nngLjPwcRwEDyG7dobbDmDq6YaiKRDSThnS) |
| 2026-12-31 13:54:43 | T+00:26:55 | USDGO | 7egE1cj5Nw…vgUcs ATA 생성 및 8.989999개 수신 | [44NMfKn1Sq…EahhV](https://solscan.io/tx/44NMfKn1SqQAaChnRk4P6kxFywYmdA4urZ26d1oCV99ZA1bYqXo6TePaLXz3PAyEiuMAFccLRmVie4m2817EahhV) |
| 2026-12-31 13:58:51 | T+00:31:03 | USDGO | 9AEoEkC7jw…vfZ4w ATA 생성 및 154,810.001998개 수신 | [474LDvEx2A…Q1UCr](https://solscan.io/tx/474LDvEx2AH36RmguPHJ2tBSZDQcvyojQz155r3C5TBXBnTn7smw9t4F9uovgmAVqLcpHz6h2Frxvrp5t9JQ1UCr) |
| 2026-12-31 14:05:11 | T+00:37:23 | TURBO | 가스 지급 48초 뒤 첫 집금 19,576.922개 | [0x183993a8…45ed7](https://etherscan.io/tx/0x183993a8529e1e39d171e322664ed037d98184adf62301257dfdab7bd7645ed7) |
| 2026-12-31 14:14:59 | T+00:47:11 | POPCAT | C4KZpdSQKn…SYeAe ATA 생성 및 315.94871개 수신 | [5MoBJWqCdq…vpvLX](https://solscan.io/tx/5MoBJWqCdqZ4E2kUXEZUx1LiJkVoJ3ZqKhaw8en9bJCrjZV489BMGEPTkRM2mWebTKUJf6DHPBR7d2n7hwqvpvLX) |
| 2026-12-31 14:17:46 | T+00:49:58 | USDGO | 같은 중계 계정에 5개 입금 | [2U9ZAGWeMX…Yp8Um](https://solscan.io/tx/2U9ZAGWeMXf531Eytp7HZJhxpu7fmsMPRfxDaXs5xpMVyZb2tpkKf9ebnaAMm3EWGUD9o9AqEkMGh68drNXYp8Um) |
| 2026-12-31 14:17:47 | T+00:49:59 | POPCAT | 2Y6deWqV1W…yeZgq ATA 생성 및 637.83871개 수신 | [4oEWW3yuuP…pX2so](https://solscan.io/tx/4oEWW3yuuPkkuTWaUN5KFGVAQKknd7UfxUFanY4QFrSX7TUqPbYBxhrFCQDhFtVsLjDXUUBQ3o1y7Q1q6CVpX2so) |
| 2026-12-31 14:18:21 | T+00:50:33 | POPCAT | GJPKX2RNKT…rdf2m ATA 생성 및 1개 수신 | [2pGL1ETUsB…7Juuj](https://solscan.io/tx/2pGL1ETUsBrFiSLtcaaXE3qB6uF92wGBzcLqDPcYvUDgA9xE6UttUbdAyVhHsMzk7LtNo6iH1PqUQYCv7kZ7Juuj) |
| 2026-12-31 14:18:45 | T+00:50:57 | USDGO | 99,995개 추가 입금 | [2r4eRqPRaS…up9jd](https://solscan.io/tx/2r4eRqPRaScVyn6vvi2LvQ86xWMmBYSYbZhmVS9bfo6SfoCPWEcrBXj36FPL3YdDkdUuQ9oLHan9BL2nQ2cup9jd) |
| 2026-12-31 14:41:03 | T+01:13:15 | USDGO | 왕복 상대에게 0.01개 | [3Kgq4buycx…REhtu](https://solscan.io/tx/3Kgq4buycxGR9UZRCrsUHsLW1dzDofq25s2C4SNxzpw4o3A3UVtaGseqAqJJNpTf5oQpvaEwSqL5dgKr364REhtu) |
| 2026-12-31 14:41:31 | T+01:13:43 | POPCAT | 같은 상대에게 0.01개 | [G5814ZY1ni…VQtRP](https://solscan.io/tx/G5814ZY1niQpoNEWRZoZ9pPb4BGggijJXMA4rr7vYs4LF2HWwRxquAhe6zqKhmbiE82GJ7KRPNhMkYnDiFVQtRP) |
| 2026-12-31 14:48:55 | T+01:21:07 | POPCAT | 원 집금처로 0.01개 복귀 | [35KD84u1xm…bL9LY](https://solscan.io/tx/35KD84u1xmAzfbLaaqoe2wg6NE1LNi5mANSgBkT7xBo1RsQpyfTB3kxrkiTro2bMcYgGJ9uVQ77dfDjnkVLbL9LY) |
| 2026-12-31 14:49:12 | T+01:21:24 | USDGO | 원 집금처로 0.01개 복귀 | [3kzBDFjZr9…W2v7V](https://solscan.io/tx/3kzBDFjZr9m2SBAeJLa22HzaPdmBwRUKsMYvPtxwqMycmpMSgtL2YQ3ovFz6Gd5ma5tBNSheEQo16xYSHyeW2v7V) |
| 2026-12-31 14:49:23 | T+01:21:35 | USDGO | 7egE1cj5Nw…vgUcs ATA 생성 및 0.000199개 수신 | [2eice7iUQm…qbH7S](https://solscan.io/tx/2eice7iUQma69jezj5cPxqCxuUw6sg4dbokEpPjwJ8egjhWziqy4XDpR1M8UV74QXq1HMRd6RYsNMHVhsxBqbH7S) |
| 2026-12-31 15:00:00 | T+01:32:12 | USDGO | KRW·BTC·USDT 거래지원 예정 시각 | 공지 기준 |
| 2026-12-31 15:07:07 | T+01:39:19 | USDGO | 두 번째 공동 지급원과 집금처가 함께 서명한 출금 | [T2HbPWpq1L…idFmA](https://solscan.io/tx/T2HbPWpq1LcfWQp9v5jg8FqTZaQxdJRw1MbVwW4PqTKJxRN6MMyXduT82GGm32SpUHD3xNJmE8ERqKJHkNidFmA) |
| 2026-12-31 16:00:00 | T+02:32:12 | POPCAT·TURBO | POPCAT BTC·USDT, TURBO USDT 거래지원 예정 시각 | 공지 기준 |

| 집금처 기준 | 유입 건 | 유입 수량 | 출금 건 | 출금 수량 | 잔액 |
| --- | --- | --- | --- | --- | --- |
| USDGO | 164 | 5,829,418.688777 | 36 | 2,281,370.127871 | 3,548,048.560906 |
| POPCAT | 49 | 5,332,525.338659914 | 2 | 607.84871 | 5,331,917.489949914 |
| TURBO | 24 | 165,241,450.014087924664910349 | 9 | 86,864,350.257770867998380989 | 78,377,099.75631705666652936 |

같은 자산의 두 집금 계정 사이 이동은 상계했다. 세 자산 모두 원시 단위로 각 집금계정의 순이동과 잔액이 일치했다. 유입 건에는 제3자의 임의 전송도 들어간다. 거래소의 공식 보유 총량이나 매수 규모를 뜻하지 않는다.

## Solana  |  지급원과 렌트 대조

| 자산 | 계약 또는 Mint | 표준 · 소수점 | 발행 권한 |
| --- | --- | --- | --- |
| USDGO | 72puLt71H93Z9CzHuBRTwFpL4TG3WZUhnoCC7p8gxigu | Token-2022 · 6 | 55c46an9jumh3PwXQZVs45FEf4xZn68zom6Cz84fQWfa |
| POPCAT | 7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr | SPL Token · 9 | 없음 |
| TURBO | 0xa35923162c49cf95e6bf26623385eb431ad920d3 | ERC-20 · 18 | 해당 없음 |

USDGO는 [Anchorage 메타데이터](https://static.anchorage-production.com/stablecoins/USDGO/metadata.json)와 Token-2022의 tokenMetadata·transferFeeConfig·permanentDelegate 확장을 확인했다. Mint 권한 주소와 실제 발행 수수료 지급원은 다르다. 공지 전 발행 8, 10, 59,990개와 별도 1개 이동을 확인했다. 발행사·트레저리에서 업비트로 이어지는 최초 유동성 경로나 공지 전 0.01·1·10·100개 직접 테스트는 미확인이다.

공지 전 기존 Solana 운영 주소 5곳의 대상 민트 직접 이동은 관측 0건이다. 이들의 표준 ATA 10곳은 최종 스냅샷에서도 미생성이며 공지 뒤 확정 서명은 0건이다. 이전 자료에서 2Jw5h…는 기존 지갑에서 총 58,000 SOL을 받았다. 두 USDGO 집금 소유자에게 0.009895 SOL씩 지급한 시점은 11월 26일로 72시간 창 밖이다. 구간 내 외부 소액 SOL과 유사 주소는 귀속 근거에서 제외했다.

| KST · T0 대비 | 종목 | 소유자 | 실제 feePayer | 렌트 부담자 | lamports | 서명 근거 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-31 13:46:53 · T+00:19:05 | USDGO | C4KZpdSQKn…SYeAe | A77HErqtfN…Z4RiR | A77HErqtfN…Z4RiR | 821425 | [외부·귀속 미확인](https://solscan.io/tx/3rE987u2qGxVJMcFtZcGaA4jLPcrNspxTHdspWTEbwGTnuLFtPks4nngLjPwcRwEDyG7dobbDmDq6YaiKRDSThnS) |
| 2026-12-31 13:54:43 · T+00:26:55 | USDGO | 7egE1cj5Nw…vgUcs | 8Ls1xgw2gD…j2U6W | 8Ls1xgw2gD…j2U6W | 821425 | [공동 서명 지급원](https://solscan.io/tx/44NMfKn1SqQAaChnRk4P6kxFywYmdA4urZ26d1oCV99ZA1bYqXo6TePaLXz3PAyEiuMAFccLRmVie4m2817EahhV) |
| 2026-12-31 13:58:51 · T+00:31:03 | USDGO | 9AEoEkC7jw…vfZ4w | 8Ls1xgw2gD…j2U6W | 8Ls1xgw2gD…j2U6W | 821425 | [공동 서명 지급원](https://solscan.io/tx/474LDvEx2AH36RmguPHJ2tBSZDQcvyojQz155r3C5TBXBnTn7smw9t4F9uovgmAVqLcpHz6h2Frxvrp5t9JQ1UCr) |
| 2026-12-31 14:14:59 · T+00:47:11 | POPCAT | C4KZpdSQKn…SYeAe | AC5RDfQFmD…WjtW2 | AC5RDfQFmD…WjtW2 | 754475 | [외부·귀속 미확인](https://solscan.io/tx/5MoBJWqCdqZ4E2kUXEZUx1LiJkVoJ3ZqKhaw8en9bJCrjZV489BMGEPTkRM2mWebTKUJf6DHPBR7d2n7hwqvpvLX) |
| 2026-12-31 14:17:47 · T+00:49:59 | POPCAT | 2Y6deWqV1W…yeZgq | 8Ls1xgw2gD…j2U6W | 8Ls1xgw2gD…j2U6W | 754475 | [공동 서명 지급원](https://solscan.io/tx/4oEWW3yuuPkkuTWaUN5KFGVAQKknd7UfxUFanY4QFrSX7TUqPbYBxhrFCQDhFtVsLjDXUUBQ3o1y7Q1q6CVpX2so) |
| 2026-12-31 14:18:21 · T+00:50:33 | POPCAT | GJPKX2RNKT…rdf2m | 8Ls1xgw2gD…j2U6W | 8Ls1xgw2gD…j2U6W | 754475 | [공동 서명 지급원](https://solscan.io/tx/2pGL1ETUsBrFiSLtcaaXE3qB6uF92wGBzcLqDPcYvUDgA9xE6UttUbdAyVhHsMzk7LtNo6iH1PqUQYCv7kZ7Juuj) |
| 2026-12-31 14:41:03 · T+01:13:15 | USDGO | Gn99HFFkQM…dx5G8 | 8Ls1xgw2gD…j2U6W | 8Ls1xgw2gD…j2U6W | 821425 | [공동 서명 지급원](https://solscan.io/tx/3Kgq4buycxGR9UZRCrsUHsLW1dzDofq25s2C4SNxzpw4o3A3UVtaGseqAqJJNpTf5oQpvaEwSqL5dgKr364REhtu) |
| 2026-12-31 14:41:31 · T+01:13:43 | POPCAT | Gn99HFFkQM…dx5G8 | 8Ls1xgw2gD…j2U6W | 8Ls1xgw2gD…j2U6W | 754475 | [공동 서명 지급원](https://solscan.io/tx/G5814ZY1niQpoNEWRZoZ9pPb4BGggijJXMA4rr7vYs4LF2HWwRxquAhe6zqKhmbiE82GJ7KRPNhMkYnDiFVQtRP) |
| 2026-12-31 14:49:23 · T+01:21:35 | USDGO | 7egE1cj5Nw…vgUcs | Gn99S8dAzr…iv4G8 | 미확인…미확인 | 미확인 | [외부·귀속 미확인](https://solscan.io/tx/2eice7iUQma69jezj5cPxqCxuUw6sg4dbokEpPjwJ8egjhWziqy4XDpR1M8UV74QXq1HMRd6RYsNMHVhsxBqbH7S) |

위 생성 명령은 ATA create와 initializeAccount3이다. 집금처의 신규 ATA 비용은 8Ls1x…가 지불했다. 외부 입금자가 부담한 C4KZp…의 계정 개설과 구분했다. 소유자 직접 서명이 없는 계정의 생성을 자동 경보로 올리는 규칙은 추가하지 않았다. 수수료 대납만으로 운영 소유권을 확정할 수 없다.

**기관 발행 자산과 밈코인 비교** · 유일한 KRW 대상 USDGO에서는 발행과 공급 이동이 먼저 보였지만 거래소 직접 연결은 공지 후였다. POPCAT은 외부 315.94871 + 321.89개가 637.83871개로 모인 뒤 1개가 별도 계정으로 이동했다. 두 자산이 같은 중계자와 8Ls1x…, FHDSim…을 공유했다. Ethereum의 TURBO에서는 기존 입금 주소에 지급된 가스와 전액 집금이 반복됐다. 이 세 표본만으로 마켓별 정책 차이를 일반화할 수 없다.

**0.01 왕복의 해석** · Gn99HFFkQM9r3GNgNZb5SRdCoN9hVysVYQAnpJcdx5G8는 공지 전 82 SOL을 2Jw5h…에 보냈고, 공지 후 USDGO는 489초, POPCAT은 444초 만에 반환했다. 나갈 때 수수료·렌트는 8Ls1x…가, 복귀 시 수수료는 상대가 부담했다. 거래소 내부 시험인지 이용자의 출금·재입금인지는 미확인이다. 비슷한 주소의 0.000199 USDGO는 합산하지 않았다.

FHDSim…은 기존 시드와 공지 전 7회 공동 서명했고 갱신 구간을 포함하면 9회다. 신규 집금처의 후속 출금 34건도 공동 서명했다. 집금 계정과 연계된 세 지급원만 추가했다. 다른 종목의 지급원 8곳은 대상 종목과의 직접 연결이 미확인이다.

## Ethereum  |  TURBO의 가스 지급과 집금

CSV 입금 3,020곳, 이벤트 2곳, 기존 39개 출금 풀과 콜드·메인·가스 등을 포함한 고유 3,068곳을 대조했다. 공지 전 1,105건의 직접 접점은 0건이었다. 공지 후 0x96ec6b5f71588a0e05b06b69f07705b9e56f9585로 모인 24건 모두 0x7b2d254053c29042e0800a7f431f0c63820bd315에서 가스를 받은 뒤였다. 14시대 집금 6건에서 18건 늘었다.

| 가스 후 지연 | 48초 | 60초 | 72초 | 84초 |
| --- | --- | --- | --- | --- |
| 건수 | 1 | 7 | 11 | 5 |

10~60초 기준이면 8건, 90초까지 보면 24건이다. ERC-20 집금과 같은 주소로 보낸 선행 가스를 최대 600초 내에서 연결했다. 개별 지급 해시와 지연은 거래 CSV에 있다. 이번에는 가스 규칙의 시간 설정을 바꾸지 않았다.

잔액은 기존 3,068곳을 포함한 3,074곳에서 조회했다. 최종 양수는 집금처와 기존 주소 0x073778f1f9960b697a79fcd9e0069ca8165d4dc2의 21,622.643개였다. 추가 접점 38건은 31개 블록의 전체 계약 로그, 영수증, 양쪽 블록 전후 잔액·공급량을 대조해 모두 일치했다. 한 블록에 여러 건이 있는 경우 계약별 순변화로 비교했다.

## 오프체인 배포와 사전 감시 점수

| 공식 자료 | 조회 KST | HTTP | Last-Modified KST | T0 대비 | ETag | Content-Length |
| --- | --- | --- | --- | --- | --- | --- |
| [markets](https://api.upbit.com/v1/market/all?isDetails=true) | 2026-12-31 16:42:23 | 200 | 미확인 | 미확인 | W/"06f3520a7c57ca61063a3b0f058edcb05" | 미확인 |
| [wallet](https://ccx.upbit.com/api/v1/status/wallet) | 2026-12-31 16:42:23 | 200 | 미확인 | 미확인 | 미확인 | 미확인 |
| [USDGO](https://static.upbit.com/logos/USDGO.png) | 2026-12-31 16:42:24 | 200 | 2026-12-31 13:44:58 | T+00:17:10 | "0c74ac13223e0b676e4b2a3c1f149793" | 15037 |
| [POPCAT](https://static.upbit.com/logos/POPCAT.png) | 2026-12-31 16:42:25 | 200 | 2026-12-31 13:44:58 | T+00:17:10 | "a82ebd4771cac182cfdaf8e4da7b5384" | 85373 |
| [TURBO](https://static.upbit.com/logos/TURBO.png) | 2026-12-31 16:42:25 | 200 | 2026-12-31 13:44:58 | T+00:17:10 | "389a599d3f4e91d2bf04cac6073a3814" | 472811 |

마켓 6쌍과 지갑 3종의 working 상태를 확인했다. 마켓·지갑 최초 반영 시각은 미확인이다. 세 로고의 수정은 공지보다 **17분 10초 늦었다**. 현재 버전의 헤더로 최초 공개 시각을 소급할 수 없다. 이 결과로 공지 전 CDN 신호를 확인할 수 없었다.

| 계약 대조 | DEX 단가 USD | 유동성 USD | 24시간 거래량 USD | 1개당 환산 KRW |
| --- | --- | --- | --- | --- |
| USDGO | 미확인 | 미확인 | 미확인 | 미확인 |
| POPCAT | 0.02652 | 2108223.15 | 3756908.63 | 35.56 |
| TURBO | 0.0004966 | 48058.38 | 16879.47 | 0.67 |

DexScreener에서 같은 체인·계약의 기준 자산 풀만 비교했다. 환산은 [업비트 KRW-USDT](https://api.upbit.com/v1/ticker?markets=KRW-USDT) 2026-12-31 16:42:24의 1,341.0원이다. USDGO에 임의로 1달러를 적용하지 않았다.

T4 저장 회차 2(2026-12-31 12:56:50, T-00:30:58)의 순위 120개를 다시 판정했다. 기존 60점 22개를 재현했고 55점에서 AVL, BB, C98, CELR, TURBO, XAI가 추가됐다. INTEL_MIN_SCORE로 조절하며 상장 기호, 미확인 계약, Alpha 오프라인 및 미지원 체인은 계속 제외한다. 저장 회차는 보존해 기존 내보내기에는 22개가 남는다. 다음 수동 T4 검증부터 새 기준으로 저장한다.

| 공지 전 TURBO T3 재현 | Transfer | 고유 거래 | 소액 | 같은 송수신 조합 | 1만 배수 | 룰 통과 |
| --- | --- | --- | --- | --- | --- | --- |
| 측정값 | 1105 | 875 | 55 | 24 | 0 | 0 |

실측 가격이 있는 원래 표본과 당시 스캐너를 사용했다. 추가 편입은 검사 기회를 늘렸지만 T3 조기 탐지는 0건이다. POPCAT은 70점이어도 Solana여서 EVM 역방향 검사 범위 밖이다.

## 신규 시드 14곳과 근거

| 거래소 | 범위 | 역할 | 주소 | 편입 근거 | 대표 거래 |
| --- | --- | --- | --- | --- | --- |
| 빗썸 | evm | bithumb_event | 0x46e21fa3a6b5d2ec25dd756d445891e3ef9fbb51 | B · 1 ES 및 NEWT 분할 입금 | [0xa4fed7b8…29bde](https://etherscan.org/tx/0xa4fed7b826182cc0f0ed3fa5805f8b45a7ab491aa3ddca772e946d8be1129bde) |
| 빗썸 | eth | bithumb_funder | 0x4c18e3a2e35ad4f324ecd34c88074271d0643edf | B 최초 가스 0.1 ETH | [0x59ef45ec…c3f9b](https://etherscan.org/tx/0x59ef45ec15a63dbb725ee6a7081a9419a13d35cb92de18958c1dc18954cc3f9b) |
| 빗썸 | eth | bithumb_funder | 0xef317e433b0836f294866d43f67d6871b609b351 | B 대량 ETH 지급 | [0x5f698c93…50cdf](https://etherscan.org/tx/0x5f698c939a1a5f574faebeb9ab90991b6d6c9cfa7824e99de37a28d18c050cdf) |
| 빗썸 | base | bithumb_event | 0xfe1b5c710c7bd388065b1219fa7565b28693d75c | B3/AVNT/SAPIEN 분할 입금 및 전액 집금 | [0xa41a9b7c…bc138](https://basescan.org/tx/0xa41a9b7cd310c7bfb7b49545c7515767a95bf433ecb55c9f97ecd615770bc138) |
| 빗썸 | bsc | bithumb_event | 0x700e61dd3aa4fa1e6a7ed9769bb25373c0f4da52 | PARTI/XTER/CYS 분할 입금 및 전액 집금 | [0xe11ebb5f…62272](https://bscscan.com/tx/0xe11ebb5f256933e12d4b2ca5d33300d214520ea49af5b79804b3e39b68862272) |
| 업비트 | eth | collector | 0x96ec6b5f71588a0e05b06b69f07705b9e56f9585 | TURBO · 집금 목적지 | [0x183993a8…45ed7](https://etherscan.org/tx/0x183993a8529e1e39d171e322664ed037d98184adf62301257dfdab7bd7645ed7) |
| 업비트 | solana | hot | 7egE1cj5NwWhakQgCNcLheQ6GvWGqGYswET3Er3vgUcs | USDGO · 집금 소유 주소 | [44NMfKn1Sq…EahhV](https://solscan.io/tx/44NMfKn1SqQAaChnRk4P6kxFywYmdA4urZ26d1oCV99ZA1bYqXo6TePaLXz3PAyEiuMAFccLRmVie4m2817EahhV) |
| 업비트 | solana | hot | 9AEoEkC7jw7iHEUZWePG8zLBg8ViVmsYG7GDBpnvfZ4w | USDGO · 집금 소유 주소 | [474LDvEx2A…Q1UCr](https://solscan.io/tx/474LDvEx2AH36RmguPHJ2tBSZDQcvyojQz155r3C5TBXBnTn7smw9t4F9uovgmAVqLcpHz6h2Frxvrp5t9JQ1UCr) |
| 업비트 | solana | gas | 2Jw5hGHsfU7B62mcD4KnASKGD1WJHQufR1LAM17QqHHV | SOL · 공동 서명 수수료 지급원 | [4CbcA5cEPQ…bzZyQ](https://solscan.io/tx/4CbcA5cEPQACDd5MdF6QgerkRLXRvvvLicR7pzv9dMMgWhuj6oxuMGiQAG1Fogm2DXwDeSgq5eJb7ryJfxhbzZyQ) |
| 업비트 | solana | gas | 8Ls1xgw2gDJC2EenQTzNMHMEZZEQmbaKkpLGuKyj2U6W | SOL · 공동 서명 수수료 지급원 | [466MFGVG6e…ZDCEj](https://solscan.io/tx/466MFGVG6eB9caDBxWngRrgAwEnhJfgutuGFXVAMBREEGQzFbfkqeonhngUhP48xA54APDL8c5odyoWuJz7ZDCEj) |
| 업비트 | solana | observe | C4KZpdSQKnqD9F935jLrpyQfyNTocusCaxM5gEDSYeAe | USDGO + POPCAT · 입금 중계 소유 주소 | [44NMfKn1Sq…EahhV](https://solscan.io/tx/44NMfKn1SqQAaChnRk4P6kxFywYmdA4urZ26d1oCV99ZA1bYqXo6TePaLXz3PAyEiuMAFccLRmVie4m2817EahhV) |
| 업비트 | solana | hot | 2Y6deWqV1WVa1EjXDa9RP5SKZmN1QmNjoSdoFXvyeZgq | POPCAT · 첫 집금 | [4oEWW3yuuP…pX2so](https://solscan.io/tx/4oEWW3yuuPkkuTWaUN5KFGVAQKknd7UfxUFanY4QFrSX7TUqPbYBxhrFCQDhFtVsLjDXUUBQ3o1y7Q1q6CVpX2so) |
| 업비트 | solana | hot | GJPKX2RNKTvGcyZtZktuweXwbarwNM4e1S4TDFKrdf2m | POPCAT · 소액 후속 수신 | [2pGL1ETUsB…7Juuj](https://solscan.io/tx/2pGL1ETUsBrFiSLtcaaXE3qB6uF92wGBzcLqDPcYvUDgA9xE6UttUbdAyVhHsMzk7LtNo6iH1PqUQYCv7kZ7Juuj) |
| 업비트 | solana | gas | FHDSimVB8HjBZabAZSt83kRreog7eYFWwampGws9cZhD | USDGO 및 POPCAT 집금 수수료 · 기존 시드 공동 서명 | [T2HbPWpq1L…idFmA](https://solscan.io/tx/T2HbPWpq1LcfWQp9v5jg8FqTZaQxdJRw1MbVwW4PqTKJxRN6MMyXduT82GGm32SpUHD3xNJmE8ERqKJHkNidFmA) |

ETH 집금은 collector, Solana의 공통 중계자는 observe로 분리했다. 기존 ETH 출금 풀 39개를 유지하고 신규 시드는 bootstrap으로 반영했다. 상시 데몬 시작과 외부 알림 전송은 수행하지 않았다.

## 감사 기록 · 범위와 한계

작업 전 고정 2026-12-31 16:27:16. 이번 실측 HTTP 2026-12-31 16:29:26 ~ 2026-12-31 16:51:10. 시점이 다른 체인 상단을 하나의 확정 시점으로 간주하지 않았다. 정적 자료는 [이전 조사](upbit_postmortem_20261231_usdgo_popcat_turbo.md)와 분리했다.

| 체인 | 기준 블록·슬롯 | KST | 범위 |
| --- | --- | --- | --- |
| Ethereum | 26748843 | 2026-12-31 16:42:11 | TURBO #26726435부터 총 2,434행, 추가 #26748211부터 543행 |
| Ethereum 확정 | 26748760 | 2026-12-31 16:25:11 | 이후는 잠정 · B 유입 조회 상단 #26748781 |
| Solana | 488114534 | 2026-12-31 16:43:05 | #486862980 이후 계정·서명 기반 · 공지 경계 #488060245 |
| Base | 77560354 | 2026-12-31 16:34:06 | 시드별 인덱스·기간 표본 |
| BSC | 142520428 | 2026-12-31 16:34:24 | 시드별 인덱스·기간 표본 |
| HyperEVM | 55352300 | 2026-12-31 16:29:28 | 네이티브 잔액만 |
| Sui | 361863328 | 2026-12-31 16:37:22 | 체크포인트·계약·표본 |

추가 Solana 조회에서 표준 ATA, 기존 시드와 민트 권한 등 22개 항목의 성공 서명 257개를 중복 제거해 대조했다. 신규 본문 145건과 별도 소유자·왕복 경로 본문 49건을 확인했다. 별도 지급원 2개의 모든 활동은 본문 전수 검증 범위 밖이다. 전 체인 내부 이체, 비표준 계정과 제3자 주소 전체 귀속은 미확인이다.

| HTTP · RPC | 시도 | 성공 | 실패 | 403 | 429 | 529 |
| --- | --- | --- | --- | --- | --- | --- |
| 전체 | 1286 | 1271 | 15 | 0 | 0 | 8 |
| JSON-RPC 포함분 | 1180 | 1179 | 1 | 0 | 0 | 0 |
| alchemy | 880 | 880 | 0 | 0 | 0 | 0 |
| api.bithumb.com | 1 | 1 | 0 | 0 | 0 | 0 |
| api.coingecko.com | 5 | 5 | 0 | 0 | 0 | 0 |
| api.dexscreener.com | 11 | 11 | 0 | 0 | 0 | 0 |
| api.mainnet-beta.solana.com | 297 | 297 | 0 | 0 | 0 | 0 |
| api.upbit.com | 2 | 2 | 0 | 0 | 0 | 0 |
| ccx.upbit.com | 1 | 1 | 0 | 0 | 0 | 0 |
| coins.llama.fi | 32 | 27 | 5 | 0 | 0 | 0 |
| fullnode.mainnet.sui.io | 1 | 0 | 1 | 0 | 0 | 0 |
| graphql.mainnet.sui.io | 40 | 40 | 0 | 0 | 0 | 0 |
| portal.sqd.dev | 10 | 2 | 8 | 0 | 0 | 8 |
| rpc.hyperliquid.xyz | 2 | 2 | 0 | 0 | 0 | 0 |
| static.upbit.com | 3 | 3 | 0 | 0 | 0 | 0 |
| sui-mainnet.mystenlabs.com | 1 | 0 | 1 | 0 | 0 | 0 |

[Alchemy CU 표](https://www.alchemy.com/docs/reference/compute-unit-costs) 기준 추정 **44,448 / 50,000 CU**. 전송 인덱스 120, eth_call 26, 로그 60, 나머지 20으로 요청 전 예약했다. 별도 선행 조사(29,442 CU)는 이번 사용량에서 제외했다. 검색과 로컬 테스트는 HTTP 집계에서 제외했다. 차단 시 같은 공급자 호출을 중단하도록 설정했다.

현재 집계의 실패는 SQD 529 8회, Solana 블록 시각 보조 API 500 5회, Sui 구형 메서드 오류와 TLS 실패 각 1회다. Solana 시각은 공식 슬롯 시각, Sui는 공식 GraphQL로 보완했다. 이전 조사에서 403·429가 각각 6회 발생한 자료는 기존 한계를 유지했다. 수집 누락을 거래 0건으로 해석하지 않았다.

기존 140개와 신규 18개를 합친 테스트 158개 통과. 내보내기 성공, CSV·JSON 16쌍과 시드 14곳 일치. 체인 118개의 head·cursor가 작업 전과 동일하다. 조사 캐시·텍스트 로그·변경 코드·산출물·갱신한 내보내기에서 실제 비밀값 및 키 포함 URL 검출 0건이다.

로컬 재검증은 python3 -B scripts/action_20261231_forensics.py build 명령으로 수행할 수 있다. 원본 캐시와 당시 커서가 필요하다. 스크립트는 운영 데이터를 읽기 전용으로 열며, 기존 조사 시점과 다른 커서로 덮어쓰지 않는다.

| 보호 원본 | 전후 SHA-256 | 검증 |
| --- | --- | --- |
| AGENTS.md | e8b7550024de4e46ea13cde6c11b5637fc4027db1e5b75a52b9cdd5ffeaeb112 | 일치 |
| Upbit-Event-Wallets-20261230.csv | ebe98ff1b31e9b4ad5d1573f6878ed6e7fdd2f491236b56635ff06e3dfc256e5 | 일치 |
| Upbit-Gas-Wallets-20261230.csv | 06c73b4a84c3238f90632241f139a8f06c038b9bcb0bf393bd490c6bceaf4b85 | 일치 |
| data/eth_pool.json | ef80f4e2b5bb827a2c8cb43b1a4d4df9b66c2f3f7ff37310f394c1a941bb1547 | 일치 |

주소 라벨은 조사 가설이다. 소유권, 상장 결정 시각, 행사별 자금 배분은 공식 확인이 필요하다. 이 자료는 공개 기록을 읽어 분석한 결과이며 투자 조언이나 상장 예측이 아니다.
