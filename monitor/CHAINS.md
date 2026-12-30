# 네트워크별 범위와 검증 기준

[업비트 네트워크별 지갑 상태](https://ccx.upbit.com/api/v1/status/network/wallet)에서 확인한 2026년 12월 30일의 고유 `net_type` 118개를 [chains.py](chains.py)에 등록했다. 이 숫자에는 점검·출금 전용·사업 종료 항목도 포함된다. 네트워크 등록, 외부 높이 조회, 거래 스캔, 토큰 검증은 별도 단계다. 실제 실행 결과는 체인별 상태와 마지막 처리 블록으로 확인한다.

| 기본 기능 | 개수 | 대상과 해석 |
|---|---:|---|
| EVM 거래 스캔 | 49 | `eth_chainId`를 대조한 다음 블록 및 Transfer 로그를 조회한다. EVM 호환 영역으로 한정된다. |
| 별도 거래 스캔 | 3 | Solana, Tron, XRP Ledger. 지원하는 거래 형식과 검증 조건은 아래와 같다. |
| 외부 높이 조회 | 62 | 각 네트워크의 노드·탐색기에서 진행 상태를 조회한다. 감시 지갑의 거래 여부는 미확인이다. |
| 공식 상태 조회 | 4 | LUK, LWP, RVC, ICZ. 기본 외부 높이 조회처가 없다. |

운영 중 목록에 추가된 네트워크의 어댑터가 없으면 `unsupported`로 보인다. 수집 장애도 거래 0건으로 해석할 수 없다. 한 번 성공한 무료 조회처도 과거 데이터 보관 기간, 대역폭 제한 및 차단 정책에 따라 다음 요청에 실패할 수 있다. 특히 Solana 전체 블록은 용량이 크므로 실제 처리 속도와 확정 슬롯의 차이를 확인한다.

## 네트워크 이름과 시드

- EVM 키, 체인 ID, 업비트 코드, 노드 순서와 탐색기 접두사는 [EVM](chains.py)에 있다. 예를 들어 `bsc`는 56·BNB, `base`는 8453·BASENET, `world`는 480·WLDCHAIN이다. 같은 주소를 다른 EVM 네트워크에서도 대조할 때는 운영 주체의 동일성을 별도로 확인해야 한다.
- 추가 가스 지급원은 Optimism의 WCT·WLD 집금 8건과 Kaia의 USDT 집금 180건에서 역추적한 추정 주소 각 1개다. [Solscan](https://solscan.io/leaderboard/account) 및 [2Z 민트](https://solscan.io/token/J6pQQ3FAcJQeWPPGppWRb4nM8jU3wLyYbRrLh7feMfvd)의 라벨·토큰 소유자 표본 5개, [Tronscan 운영 라벨](https://tronscan.org/address/TASUAUKXCqvwYjesEWv22pFjRsCeF4NKot/transactions) 1개, 이벤트 CSV의 RLUSD 운영 추정 주소 3개를 포함한다. `EXTRA_SEEDS`의 각 출처는 조사 단서이며 소유권은 미확인이다.
- 높이의 단위는 네트워크별로 다르다. SOL은 슬롯, XRP·XLM은 원장 번호, SUI·IOTA는 체크포인트, TON 계열 GRAM은 마스터체인 seqno, ALGO·CC는 라운드다. DOT은 Asset Hub, CRO는 Cronos POS를 조회한다. [QuarkChain](https://mainnet.quarkchain.io/1)은 체인 ID 100001인 샤드 0만 조회한다. 루트 블록과 다른 샤드 진행 상태는 알 수 없다.
- [other.py](other.py)에 공개 REST, JSON-RPC, GraphQL 주소와 응답 필드가 있다. `<체인 키 대문자>_RPC_URL`로 같은 형식의 HTTPS 조회처를 우선 지정할 수 있다. 여러 주소는 쉼표로 구분한다. 공식 상태 전용 4개는 외부 높이를 단일 양의 정수로 반환하는 GET 주소를 연결할 수 있다.

## 독립 전송 스캐너

**Solana**는 [확정 블록](https://solana.com/docs/rpc/http/getblock)의 성공한 System Program 송금과 SPL Token·Token-2022 전송을 내부 호출까지 파싱한다. 토큰 계정의 실제 소유자로 연결한다. 송수신 양쪽의 트랜잭션 전후 수량 변화가 정확히 일치하고, [민트 계정](https://solana.com/docs/rpc/http/getmultipleaccounts)의 프로그램·소수점·공급량이 맞아야 검증이 통과한다. 공급량은 거래 슬롯 이후의 확정 조회 시점 값이다. 수수료·복수 전송 때문에 증감이 어긋나면 검증을 보류한다. 응답이 비어 있을 때는 [인접 슬롯](https://solana.com/docs/rpc/http/getblocks)과 다음 확정 블록 부모를 대조해 실제 건너뛴 슬롯만 통과시킨다. `HELIUS_API_KEY`가 있으면 명시적 사용자 URL 다음, 기본 무료 노드 전에 사용한다.

**Tron**은 Solidity 노드의 성공한 TRX 송금과 `eth_getLogs`의 TRC-20 Transfer를 거래 ID, 블록 번호, 블록 해시로 교차 확인한다. 기본 [eth_call](https://developers.tron.network/reference/eth_call)은 최신 상태만 확인하므로 수량·공급량을 읽어도 과거 잔액 증감은 검증 보류한다. `TRON_RPC_URL`은 TronGrid 호환 루트 주소다. `TRON_JSONRPC_URL`로 로그 노드를, `TRON_ARCHIVE_RPC_URL`로 과거 블록 번호를 지원하는 노드를 지정할 수 있다. 과거 상태 조회 시에는 양쪽의 블록 전후 순변동과 공급량을 대조한다. 개별 로그와 순변동이 다른 복수 거래는 보수적으로 보류한다.

**XRP Ledger**는 [검증된 원장](https://xrpl.org/docs/references/http-websocket-apis/public-api-methods/ledger-methods/ledger)에서 성공한 Payment의 실제 수령액만 기록한다. [부분 지급](https://xrpl.org/docs/concepts/payment-types/partial-payments)에서는 요청 금액이 다를 수 있어 `delivered_amount`가 필요하다. 발행 자산은 발행자와 통화 코드를 결합하고 MPT는 원시 단위로 표시한다. 발행 자산과 MPT의 공급량·양쪽 증감에 대한 독립 검증을 제공하지 않는다.

[USDC](https://developers.circle.com/stablecoins/usdc-contract-addresses) 및 [USDT](https://tether.to/en/supported-protocols/) 등 알려진 주소를 대소문자까지 대조해 기호를 보완한다. 이름만 같은 토큰에는 이 정보를 적용하지 않는다. 프로그램에서 해석되지 않는 명령, 내부 계정 상태만 바꾸는 이동, 별도 브리지 메시지는 이 세 스캐너의 전송 범위에 포함되지 않는다.

## 저활동 판단과 검증

[Solana 서명 목록](https://solana.com/docs/rpc/http/getsignaturesforaddress)과 [계정 정보](https://solana.com/docs/rpc/http/getaccountinfo), TronGrid [일반 전송](https://developers.tron.network/reference/get-transaction-info-by-account-address) 및 [TRC-20 전송](https://developers.tron.network/reference/get-trc20-transaction-info-by-account-address), XRP `account_tx` 및 `account_info`를 사용한다. 51건에서 조회를 끊고, 추가 페이지가 있으면 저활동 후보에서 제외한다. 보관 범위 밖 활동 및 Solana의 토큰 계정에만 남은 활동 등은 빠질 수 있다. 실행 가능한 프로그램·비표준 시스템 계정·컨트랙트·AMM 계정은 제외하고, 계정이 확인되지 않으면 활동량을 미상으로 처리한다.

오프라인 검증은 프로젝트 루트에서 `python3 -B -m unittest monitor.tests.test_other -v`로 실행한다. 실제 공개 노드와 별도 대조한 표본은 Solana 슬롯 487694148의 2Z 58,401.50854개와 Tron 블록 89292634의 JST 1,800,000개다. 두 번째 표본은 공개 노드의 과거 잔액 제한에 따라 보류됐다. 과거 예시는 신규 경보에서 제외한다.
