# 업비트 사전 인텔리전스 관측 보고서

**2026년 12월 31일 · 최종 조사 12:56:50~13:02:20 KST · 수동 실행 2번 회차**

**업비트를 직접 지목한 신규 상장 근거나 미상장 토큰의 대규모 Safe 출금 대기는 확인되지 않았다.** 가장 구체적인 해외 거래소 관련 정황은 Telcoin의 상위 거래소 2곳 상장 목표였다. 두 위원회가 같은 안건을 다뤘고, 특정 한국 거래소와의 연결은 미확인이다.

| 구분 | 실측 | 해석 |
| --- | --- | --- |
| 교집합 관찰 | 120종 | 업비트 전 마켓 미상장 67종, BTC·USDT 마켓 중 하나 이상에서만 거래되는 53종 |
| T3 우선 목록 | 22개 계약 | Ethereum 17, BSC 4, Arbitrum 1. 계약별 DEX 가격·유동성·24시간 거래량이 모두 양수인 건 17개 |
| Snapshot | HIGH 2건, WATCH 2건 | 키워드 분류다. HIGH 두 건은 동일 안건이고 WATCH 두 건은 문맥 검토 후 상장 근거에서 제외했다. |
| Safe | 8곳 응답, 미실행 2건 | 직접 또는 multiSend 내부에서 식별한 대규모 ERC-20 출금 제안 0건 |
| 거래소 변경 | 비교 가능한 자료에서 0건 | 첫 수집, 차단, 비공개 자료는 무변동 판정에서 제외했다. |

[검색 가능한 단독 HTML](upbit_intel_report_20261231.html) · [교집합 순위 CSV](../monitor/exports/intel_watchlist_rank.csv) · [T3 우선 목록](../monitor/exports/intel_priority_tokens.json) · [출처별 확인 범위](../monitor/exports/intel_coverage.csv)

## 1. 업비트 전 마켓 미상장 교집합 상위 20종

빗썸 22점, 코인원 18점, Binance 현물 14점, 선물 12점, OKX 10점, Bybit 10점, 활성 Alpha 8점으로 합산했다. 동점은 심볼순이다. 업비트 외화 전용 15점은 아래 순위에서 제외했다. 거래소 간 심볼 교집합은 동일 계약을 보장하지 않으며, 점수는 후속 조사 순서를 정하는 데만 사용한다.

| 순위 | 심볼 | 프로젝트 | 점수 | 거래소 | T3 처리 |
| --- | --- | --- | --- | --- | --- |
| 1 | ACH | Alchemy Pay | 86 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX · Bybit | 우선 · eth |
| 2 | ASTER | Aster | 86 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX · Bybit | Alpha 오프라인 |
| 3 | DYDX | dYdX | 86 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX · Bybit | EVM 계약 미확인 |
| 4 | KSM | Kusama | 86 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX · Bybit | EVM 계약 미확인 |
| 5 | PARTI | Particle Network | 86 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX · Bybit | Alpha 오프라인 |
| 6 | ROBO | Fabric Protocol | 86 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX · Bybit | 우선 · eth |
| 7 | S | Sonic | 86 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX · Bybit | EVM 계약 미확인 |
| 8 | UMA | UMA | 86 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX · Bybit | 우선 · eth |
| 9 | WOO | WOO | 86 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX · Bybit | 우선 · eth |
| 10 | GRASS | Grass | 80 | 빗썸 · 코인원 · Binance 선물 · OKX · Bybit · Alpha | EVM 계약 미확인 |
| 11 | MERL | Merlin Chain | 80 | 빗썸 · 코인원 · Binance 선물 · OKX · Bybit · Alpha | 우선 · bsc |
| 12 | BEL | Bella Protocol | 76 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · Bybit | 우선 · eth |
| 13 | CAKE | PancakeSwap | 76 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · Bybit | 우선 · eth |
| 14 | ILV | Illuvium | 76 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX | 우선 · eth |
| 15 | MANTA | Manta Network | 76 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · Bybit | EVM 계약 미확인 |
| 16 | PHA | Phala Network | 76 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX | EVM 계약 미확인 |
| 17 | SKL | SKALE | 76 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · OKX | 우선 · eth |
| 18 | SOLV | Solv Protocol | 76 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · Bybit | 우선 · eth · 시장 재확인 |
| 19 | TOWNS | Towns | 76 | 빗썸 · 코인원 · Binance 현물 · Binance 선물 · Bybit | 우선 · eth · 시장 재확인 |
| 20 | FLOKI | FLOKI | 74 | 빗썸 · 코인원 · Binance 현물 · OKX · Bybit | 우선 · eth |

T3는 상위 20종 밖도 포함한다. 전체 120종에서 미상장·60점 이상·지원 체인·기호·소수점·총공급량 및 제외 조건을 통과한 계약 22개를 저장했다. SOLV, TOWNS, NFT, MAV의 해당 계약에서는 DEX 시장 정보가 미확인이고 BASED는 24시간 거래량이 미확인이다. 다음 신규 역방향 검사에서 시장·신원 조건을 다시 확인한 뒤 순위를 적용한다. 재개 모드는 이전 계획을 유지한다.

이 조사에서는 T3 과거 전송 스캔과 T1·T2 가스비 추적을 새로 돌리지 않았다. 우선 목록은 실제 입금이나 재단 보유 사실을 뜻하지 않는다.

## 2. Snapshot 제안 원문 검토

2026-12-01 12:56:50부터 2026-12-31 12:56:50까지 [Snapshot 공개 GraphQL](https://hub.snapshot.org/graphql)에서 245건을 조회했다. 키워드 일치 5건 중 제외 기준에 걸린 1건을 빼고 4건을 기록했다. 아래 기호는 투표 공간에 설정된 기호다. 특히 TCNFT와 PCNFT를 TEL 토큰 계약으로 자동 연결하지 않았다.

| 작성 시각 KST | 원문 | 자동 등급 | 상태 | 검토 결과 |
| --- | --- | --- | --- | --- |
| 2026-12-25 07:26:55 | [HBOT](https://snapshot.org/#/hbot.eth/proposal/0xee13e0f5a63742d4970c4bfecb3ff5dec81da312ae07b6f08357f10c6fcf2b9d) | WATCH | closed | Hummingbot. 국제 등록 대상 국가 중 한국을 언급했다. 한국 거래소 관련 근거에서 제외했다. |
| 2026-12-24 11:26:57 | [TCNFT](https://snapshot.org/#/telcointreasurycouncil.eth/proposal/0x5cddb5d0cf1f6a22ff0da283f8b9776f48a29ad69a0a4fb96eb12f46f4d76b48) | HIGH | closed | Telcoin 재무위원회. 자금 조달안에 거래소 상장 예산과 시장조성 관련 문구가 있다. |
| 2026-12-19 09:51:26 | [PCNFT](https://snapshot.org/#/telcoinplatformcouncil.eth/proposal/0x31a671300bea9fbed34b7689e577b70de8b6130d6f7f8a96822d4461b1aa952a) | HIGH | closed | Telcoin 플랫폼위원회. 같은 안건에 상위 거래소 2곳 신규 상장 목표가 있다. |
| 2026-12-18 07:34:56 | [GHST](https://snapshot.org/#/aavegotchi-dao.eth/proposal/0x0ea0450bf7d5a9ed3a8b16de6a11847325ad6e4c9d2f1ea82a3a1d14958b16f3) | WATCH | active | Aavegotchi. Tier 1은 운영팀 보상 선택지다. 거래소 등급과 무관하다. |

전체 관측 이력은 [intel_signals.csv](../monitor/exports/intel_signals.csv)에 남겼다. 같은 제안을 두 번 세지 않으려면 조사 번호 2로 필터링하거나 [최종 제안 표](../monitor/exports/snapshot_proposals.csv)를 사용한다.

## 3. Safe 실행 전 서명 대기 큐

[Lido](https://docs.lido.fi/multisigs/committees/)와 [Balancer](https://docs.balancer.fi/concepts/governance/multisig.html)가 공개한 주소를 [Safe 공식 서비스](https://docs.safe.global/core-api/how-to-use-api-keys)에서 확인했다. 현재 nonce 이상의 미실행 건만 남겼다. 같은 nonce에서 경쟁 중인 제안이나 이미 서명을 채운 미집행 거래도 있을 수 있다.

| 체인 | 조직 · 용도 | 주소 | 현재 nonce | 대기 | 실행 표본 | 해석한 호출 |
| --- | --- | --- | --- | --- | --- | --- |
| eth | Lido · Liquidity Observation Lab | `0x87D93d9B2C672bf9c9642d853a8682546a5012B5` | 833 | 1 | 10 | 6 |
| eth | Lido · TRP | `0x834560F580764Bc2e0B16925F8bF229bb00cB759` | 152 | 0 | 10 | 4 |
| eth | Lido · LOL distribution | `0xFc832dA3D688352C0aB1A32136c7fABbB16d66E6` | 14 | 0 | 10 | 2 |
| eth | Lido · Aave incentives | `0xC18F11735C6a1941431cCC5BcF13AF0a052A5022` | 2 | 1 | 2 | 0 |
| eth | Balancer · Treasury | `0x0EFcCBb9E2C09Ea29551879bd9Da32362b32fc89` | 102 | 0 | 10 | 3 |
| eth | Balancer · Protocol fees | `0x7c68c42De679ffB0f16216154C996C354cF1161B` | 314 | 0 | 10 | 72 |
| base | Lido · Aave incentives | `0x4f793e5d1d71dbbcEE34E39A5aD3c6bA5b11e935` | 6 | 0 | 6 | 0 |
| arb | Lido · LOL distribution | `0x5A9d695c518e95CD6Ea101f2f25fC2AE18486A61` | 11 | 0 | 10 | 8 |

- Lido LOL의 nonce 833 제안은 2026-12-30 00:41:30에 제출됐다. 서명 1/5, 호출 식별자 `0x9a4ee59c`다.
- Lido Aave 인센티브 지갑의 nonce 2 제안은 2025-06-03 20:49:49에 제출됐다. 서명 3/3, 호출 식별자 `0xe318b52b`다. 장기 미실행 건으로 분리했다.
- 두 건 모두 직접 해석할 수 있는 transfer, approve 또는 multiSend에 해당하지 않았다. 내부에서 일어날 자산 이동, 목적지와 수량은 미확인이다. [대기 큐 CSV](../monitor/exports/safe_pending.csv)에 Safe 거래 해시와 서명 수를 담았다.
- 과거 실행 거래 68건으로 디코더를 별도 검증했다. 해석한 95개 호출 중 transfer 72개, approve 23개였다. 이 중 multiSend 내부 호출은 88개다. 대기 건과 중복 합산하지 않았다. Optimism·Polygon·BSC·Avalanche의 Safe 조회 코드는 제공하되 이번 시드 범위에는 포함되지 않았다.

## 4. 유통량·쟁글·GitHub·거래소 변화

**유통량**　공식 홈페이지가 연결된 94종의 네 경로씩 총 376개를 확인했다. 26종은 메타데이터 불일치·호출 예산·도메인 미확인으로 제외했다. 404 응답 134개, HTTP 200이지만 유통량 형태가 아닌 응답 54개, 확인되지 않은 리다이렉트 59개, DNS·연결·공개 주소 미확인 101개, 제한 또는 제한에 따른 호출 보류 28개였다. 이전 유효 응답과 비교 가능한 경로는 6개였다. 개통으로 확인한 404→200 전환과 유효 유통량 해시 변경은 각각 0건이다. 나머지 경로의 변동은 미확인이다.

**쟁글**　[공개 종목 목록](https://xangle.io/assets/project-list)과 [공지 목록](https://xangle.io/announcement/list)의 정적 응답에서 개별 프로젝트 목록을 확인할 수 없었다. 별도 공개 종목 페이지 120개 중 기호가 일치하는 프로필 111개를 첫 기준선으로 저장했다. 9개 프로필과 전체 공시 변경은 미확인이다. 프로필의 시세 변동은 제외했다.

**GitHub**　공개 메타데이터로 식별한 저장소 19곳 중 14곳에서 REST 응답을 확인했다. 301 응답 2곳과 404 응답 3곳은 미확인이다. 최근 14일 기준 기본 브랜치 커밋 0건, 릴리스 2건을 검사해 한국어·백서·유통량 관련 일치를 찾지 못했다. 변경 파일을 직접 검사할 최근 커밋은 없었다. 공식 저장소 식별이 안 된 프로젝트와 다른 브랜치는 미조사다.

**거래소**　업비트 946개 거래쌍, 389종, 지갑 423개, 자산·네트워크 436쌍을 확인했다. 네트워크 코드는 118개, BTC·USDT 전용 종목은 80종이었다. 전일 22:49:58~22:50:17 DB 캐시와 예비 실행, 최종 실행 사이에 시장·지갑 상태·네트워크·외화 전용 목록·활성 Alpha에서 비교 조건에 해당하는 변경은 없었다. [거래소 변경 CSV](../monitor/exports/exchange_diff.csv)는 열 머리글만 있다.

| 출처 | 실측한 범위 | 비교 한계 |
| --- | --- | --- |
| 빗썸 | 505개 거래쌍, 492종, 입출금 상태 525종. [수수료표](https://api.bithumb.com/v2/fee/inout/ALL) 538쌍, 네트워크 131개 | 수수료표는 첫 기준선이다. 공지 API는 리다이렉트로 미확인이다. |
| 코인원 | 원화 마켓 335종, [입출금 상태](https://api.coinone.co.kr/public/v2/currencies) 600종 | 자산별 지원 체인 전수 목록 미확인 |
| Binance | 현물 542종, 선물 기초자산 770종, 활성 Alpha 359종·361개 체인별 계약 | Alpha의 계약 체인과 거래소 지원 입출금망은 별개다. 수수료 안내는 HTTP 202로 본문 미확인이다. |
| OKX | 현물 505종, 공개 공지 20건 중 네트워크 키워드 1건 | 공지 제목만으로 개통을 확정하지 않았다. 전체 지원망 미확인 |
| Bybit | 현물 377종, 공개 공지 50건 중 키워드 8건 | 예비 DNS 오류 후 첫 유효 기준선이다. 입출금 페이지가 홈으로 이동해 전체 지원망 미확인 |

[VerifyVASP](https://www.verifyvasp.com/en/alliance/) 공개 안내의 본문 해시는 비교했으나 회원 명단 전수는 미확인이다. [업비트 VASP 안내](https://support.upbit.com/hc/ko/articles/5048002559897)에서 본문 변경은 관측되지 않았다. [코인원 안내](https://support.coinone.co.kr/support/solutions/articles/31000167814)는 첫 기준선이다. 빗썸 고객센터 안내는 사전 확인에서 403을 받아 접근 제한/미확인으로 남겼다. 인증이 필요한 지갑 API와 비공개 목록은 조사하지 않았다.

## 5. 측정 범위와 감사

| 구간 | 요청 시도 | HTTP 200 | 403 | 429 |
| --- | ---: | ---: | ---: | ---: |
| 예비 실행 12:54:18~12:55:10 | 83 | 64 | 0 | 1 |
| 수정 후 본 실행 12:56:50~13:02:15 | 589 | 250 | 9 | 3 |
| 종목별 공개 프로필·코인원 VASP 보충 | 122 | 121 | 0 | 0 |
| 수수료표·네트워크 공지 보충 | 4 | 3 | 0 | 0 |
| **최종 회차 합계** | **715** | **374** | **9** | **3** |

- 최종 회차의 시도 715회 중 실제 HTTP 응답은 614회다. 200 외에는 202 1회, 3xx 73회, 402 17회, 403 9회, 404 137회, 429 3회다. HTTP 응답 전 종료한 101회는 DNS 91회, 연결 7회, 공개 주소 검사 3회다. 200은 본문 유효성을 보장하지 않는다. 404는 개통 비교에 활용할 수 있다.
- 402는 CoinPaprika의 개별 유료 범위다. 403·429는 유통량 경로에서 발생했다. 접근 제한/미확인으로 처리했고 인증·프록시 우회를 하지 않았다. 구현 단계의 개별 형식 점검 요청은 회차 통계에서 제외했다. 사전 확인 때 업비트 고객센터와 빗썸 고객센터에서 각 403을 관측했다. 업비트 표준 공개 안내는 최종 조회에서 200이었다.
- 예비 실행에서 Safe 정보의 문자열 nonce를 처리하지 못했다. 문자열과 정수를 모두 지원하도록 수정한 뒤 8곳을 재검증했다. 최종 수치는 실측 2번 회차에 종목별 프로필과 입출금 자료를 추가한 결과다. 두 회차는 수분 간격이므로 장기 추세의 근거로 쓰기 어렵다.
- 공개 RPC 기준 블록은 Ethereum 26,747,745, BSC 142,492,097, Arbitrum 538,249,008, Base 77,496,686이다. 81개 계약의 기호·이름·소수점·총공급량을 조회했다. 업비트 핫월렛 출금 추적은 0곳, 별도 프로젝트 Safe는 8곳이다. 실행 전 제안을 실제 잔액 변동으로 간주하지 않았다.
- [Safe 서비스 문서](https://docs.safe.global/core-api/transaction-service-overview)와 [공개 시드](../monitor/safe_watchlist.example.json), [점수·CLI·제한 설명](../monitor/README.md)을 함께 확인할 수 있다. 외부 링크에는 공개 주소와 제안 ID만 사용했다.

## 6. 무결성과 회귀 검증

기존 108개와 신규 32개를 합친 **140개 테스트가 모두 통과**했다. 별도의 임시 DB에서 합성 응답으로 두 회차를 재현해 유통량 개통 1건, 입출금 상태 전환 2건, T3 우선 목록 반영까지 검증했다. 합성 자료는 위 실측 집계에서 제외했다. 로컬 대시보드의 T4 API 6종, 단독 HTML의 검색·필터·원문 링크와 모바일 너비, 기존 T3·Solana 탭을 확인했다. 로컬 환경의 실제 시크릿과 URL 인코딩 값, 주요 키 패턴의 검출 결과는 **0건**이다. 소스, DB와 부속 파일, HTML·CSV·JSON 내보내기 및 이 보고서를 검사했다.

원본 네 파일의 SHA-256을 전일 보관한 기준값과 대조했다.

| 원본 | SHA-256 | 검증 |
| --- | --- | --- |
| `AGENTS.md` | `e8b7550024de4e46ea13cde6c11b5637fc4027db1e5b75a52b9cdd5ffeaeb112` | 일치 |
| `Upbit-Event-Wallets-20261230.csv` | `ebe98ff1b31e9b4ad5d1573f6878ed6e7fdd2f491236b56635ff06e3dfc256e5` | 일치 |
| `Upbit-Gas-Wallets-20261230.csv` | `06c73b4a84c3238f90632241f139a8f06c038b9bcb0bf393bd490c6bceaf4b85` | 일치 |
| `data/eth_pool.json` | `ef80f4e2b5bb827a2c8cb43b1a4d4df9b66c2f3f7ff37310f394c1a941bb1547` | 일치 |

이 보고서는 공개 자료를 읽어 후속 확인 대상을 선별한 기록이다. 거래지원 결정, 지갑의 최종 소유권 또는 투자 수익을 보장하지 않는다.
