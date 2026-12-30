# Upbit Sniper — On-Chain Investigation Agent Guide

이 파일은 `/Users/su/Desktop/upbit_sniper` 작업 폴더에서 온체인 분석·추적을 수행하는 AI 에이전트의 **단일 최상위 운영 지침서**다.

---

## 1. 최상위 분석 임무 및 핵심 탐지 전략 (2-트랙)

1. **목표**: 업비트(Upbit) 지원 전 체인에서 **트랙 1(가스비 송금원 → 이벤트 지갑 직격)**과 **트랙 2(출금 핫월렛 풀 → 릴레이 다중 홉 + KDA형 브리지 실험)**를 동시에 추적해 신규 거래지원(상장) 준비와 관련된 자금 이동을 포착한다.
2. **시드 우선 역분석 (`STEP 0` — 실측 완료 시드 활용)**:
   - 같은 폴더의 `Upbit-Event-Wallets-20261230.csv`에 확인된 실제 공지 총량 일치 이벤트 지갑 2곳을 기준 시드로 사용한다:
     - `0x5bfa17cdc3d298f5d10c05a17b22c96b2c342220` (Ethereum `LIT`: `10 + 79,990 = 80,000` 입금 → 가스 송금원 `0x7b2d2540...`에서 `0.000055 ETH` 수신 후 60초 뒤 집금)
     - `0x38c7cd27b15675489c5a9d369e6a40a748667946` (Base `OPG`: `100 + 1,199,900 = 1,200,000` 입금 → 2주 뒤 공지, Base `AXIS` `4,706,000` → `0x26ef8a59...`에서 `0.00003325 ETH` 수신 후 38초 뒤 집금, Ethereum `NOM` → `0x7b2d2540...`에서 `0.000055 ETH` 수신 후 60초 뒤 집금)
   - 사용자가 추가 이벤트 지갑 시드를 제공하면 최우선 역분석해 탐지 기준에 반영한다.
3. **트랙 1 — 이벤트 지갑 직격 (가스비 송금원 + 입금 주소 풀)**:
   - 실제 이벤트 지갑은 업비트 가스비 송금원(`0x7b2d...`, `0x26ef...`, `0x0a93...` 등)이 초소액 가스비(`0.00003~0.0001`)를 보내 10~60초 내 집금하는 업비트 입금 주소 구조와 동일하게 동작한다.
   - 따라서 **기존 상장 코인(USDT/USDC 등) Sweep만 제외**하고, **미상장 토큰이 입금·보유되거나 Sweep되는 순간** 및 **소액 테스트 + 본물량 = 깔끔한 정수 총량(`10 + 79,990`, `100 + 1,199,900` 등)** 패턴을 최우선 경보로 포착한다.
   - 기존 이벤트 지갑 2곳과 `Upbit-Gas-Wallets-20261230.csv`(3,020개 고유 주소)는 재사용 가능성이 있으므로 지속 교차 감시한다(원본 CSV 2개는 절대 수정 금지).
4. **트랙 2 — 출금 핫월렛 풀 → 릴레이 가지치기(최대 6홉) + KDA형 브리지 실험**:
   - **트래블룰 역발상 필터**: 업비트 출금 핫월렛(이더리움 39개 동시 분배 풀 `data/eth_pool.json` 및 체인별 핫월렛)에서 직접 타 거래소·브리지·DEX 라우터로 간 출금과 **`0.12 ETH` 오입금 반환 패턴**(고정 `0.12 ETH` 지급 → 토큰 원송신자 복귀 → 잔여 ETH가 `0x03f54240e0722811b654921bbfb7142c99fc15d8` 등 공통 주소로 회수)은 제외한다.
   - **릴레이(Pass-through) 가지치기 (최대 6홉)**: DeFi·NFT 잡음이 많은 일반 개인 지갑은 1홉에서 중단하고, 받은 네이티브 코인의 80~100%를 짧은 시간 내 다음 신규 지갑 1~2곳으로 넘기는 **신규 릴레이 지갑**은 **최대 6홉**까지 추적한다.
   - **3종 종착지 동시 포착 (1~6홉 전체)**: ① 미상장 토큰 수령·과거 Transfer 로그 복원, ② 미상장 토큰 다중 홉 이동·분할(Fan-out)·집결(Fan-in), ③ 1~6홉 신규 EOA의 공식/제3자 브리지 호출 시 **브리지명·목적지 체인(업비트 미지원 체인 여부)·목적지 주소** 기록(KDA 사례).
5. **BNB 체인 및 전 체인 교차 검사**: BNB 스마트 체인은 공개 RPC Multicall3로 바이낸스 알파(Binance Alpha) 최신 전체 토큰을 대조하고, Blockscout·Routescan 지원 체인은 CoinGecko 미등록 토큰까지 포함한 전체 ERC-20 잔액을 확인한다.

---

## 2. 검증된 업비트 온체인 시드 인프라 (2026-12-30 확인)

탐색 시작 시 아래 시드를 기반으로 최신 트랜잭션 기준 신규 분배 핫월렛과 가스비 송금원을 추가 발굴한다.

| 체인 | 역할 | 주소 | 비고 |
| --- | --- | --- | --- |
| **Ethereum / Multi-chain** | 업비트 콜드월렛 (Upbit 41) | `0x0e58e8993100f1cbe45376c410f97f4893d9bfcd` | ETH/Base/Arbitrum 대규모 자금 공급원 |
| **Ethereum** | 메인 핫 분배 지갑 | `0x01cd9d18cec41fc784a62efa9ffa8542ae2c28e9` | 콜드에서 수천 ETH 수령 후 출금 핫월렛 풀로 분배 |
| **Ethereum** | 운영/보조 핫월렛 | `0x30165a7722b5d624668f7b18572e5cc33ef34a0c` | 활성 출금 지갑 |
| **Ethereum** | 보조 핫월렛 | `0xc49863cebca06d28d71f69a3ad25e11848a72e80` | 콜드에서 직접 ETH 수령 |
| **Ethereum** | 가스비 송금원 (활성) | `0x7b2d254053c29042e0800a7f431f0c63820bd315` | 입금 집금용 소액 ETH 지급 |
| **Ethereum** | 가스비 송금원 (과거) | `0x3e0a91dc5848e17765e3167249a2cb018cbb60ee` | 기존 CSV 1,823건 출처 |
| **BNB Smart Chain** | 핫/가스비 송금원 | `0x0a93ca707603cea3f11370fda9d7709ae7e40795` | 활성 BSC 가스·운영 지갑 |
| **Arbitrum One** | 메인 핫월렛 | `0x0152df97176cc7a7a9636d5dae2ad922f2c7dd53` | 콜드에서 1,200 ETH 수령, 활성 |
| **Arbitrum One** | 신규 핫/가스 지갑 | `0x0a8c2a38b515e1f967b3e1a52e5ce6d1e535cef1` | 콜드에서 110 ETH 수령, 저트랜잭션 신규 지갑 |
| **Base** | 메인 핫/가스 지갑 | `0x26ef8a59e5e7a66f1bb0c4e48c7af89ce2f527f4` | 콜드에서 1,200 ETH 수령, 활성 |
| **Polygon** | 메인 핫/가스 지갑 | `0x1d53bbd193525697fe057bf64d36b0cf81b28d61` | 대규모 POL 보유 및 출금·가스 겸용 |
| **Avalanche C-Chain** | 콜드월렛 | `0xefdc8fc1145ea88e3f5698ee7b7b432f083b4246` | 대규모 AVAX 보유, 핫월렛 자금 공급 |
| **Avalanche C-Chain** | 메인 핫/가스 지갑 | `0x1f7af147d750d74655fd0233b9f15365b8c3a975` | 활성 AVAX 출금·가스 지갑 |
| **World Chain** | 가스/핫 지갑 | `0xa5f5f28960a3684587a62581a3ee42868e5f6427` | 활성 WLD 집금·가스 지갑 |
| **Linea** | 가스/핫 지갑 | `0xc5fc83afb4630b6c98ea397c2bfb7c09eb931691` | 활성 LINEA 집금·가스 지갑 |

---

## 3. 무료 공개 API 및 RPC 엔드포인트 (추후 `.env` 유료 키 우선 교체 가능)

- **업비트 공식 API**:
  - 상장 마켓: `https://api.upbit.com/v1/market/all?isDetails=true`
  - 입출금·상폐·에어드롭 상태: `https://ccx.upbit.com/api/v1/status/wallet`
  - 실시간 KRW 시세: `https://api.upbit.com/v1/ticker?markets=KRW-USDT,...`
- **시장 대조 API**:
  - Binance Alpha 전체 목록: `https://www.binance.com/bapi/defi/v1/public/wallet-direct/buw/wallet/cex/alpha/all/token/list`
  - DexScreener: `https://api.dexscreener.com/latest/dex/tokens/{contract_address}`
- **무료 탐색기 REST API**:
  - Blockscout v2: `eth.blockscout.com`, `base.blockscout.com`, `arbitrum.blockscout.com`, `optimism.blockscout.com`, `polygon.blockscout.com`, `worldchain-mainnet.explorer.alchemy.com` (`/api/v2`)
  - Avalanche Routescan: `https://api.routescan.io/v2/network/mainnet/evm/43114/etherscan/api`
- **무료 공개 RPC (Multicall3 `0xcA11bde05977b3631167028862bE2a173976CA11`)**:
  - BSC: `bsc-rpc.publicnode.com`, `bsc-dataseed.binance.org`, `bsc-dataseed1.defibit.io`, `bsc-dataseed1.ninicoin.io`
  - 기타 EVM/Solana: `ethereum-rpc.publicnode.com`, `arbitrum-one-rpc.publicnode.com`, `base-rpc.publicnode.com`, `optimism-rpc.publicnode.com`, `polygon-bor-rpc.publicnode.com`, `avalanche-c-chain-rpc.publicnode.com`, `linea-rpc.publicnode.com`, `api.mainnet-beta.solana.com`

---

## 4. 제외·검증·산출물 원칙 (필수 준수)

1. **제외 대상**: 업비트 상장/상폐/공식 에어드롭 코인, 단순 래핑·브리지 자산, 해킹·무한발행·구형 마이그레이션 컨트랙트, 사칭·유니코드 변형(`ЕТĤ` 등)·가짜 Transfer 로그(`PVC`/`TENEO`형)·스팸·더스팅 토큰, `0.12 ETH` 오입금 반환 대조군. (이벤트 물량 의심 미확정 건은 별도 보류 목록 표시)
2. **구형/해킹 토큰 시세 오적용 금지**: 브리지 해킹·컨트랙트 교체 이전 구형 토큰(예: Fusionist ACE 구형 사례)에 신형 시세를 곱하지 않으며, 공격자 직접 연결 증거 없이 해커로 단정하지 않는다.
3. **실측 및 추정 금지**: `balanceOf`, `decimals`, `totalSupply`, DEX 유동성·거래량을 직접 검증하고 미확인 값은 `미확인`으로 표기한다. 단순 보유만으로 상장을 단정하지 않는다.
4. **표준화 및 감사 메타데이터**: 모든 시각은 **KST(UTC+9)**로 통일하고, 보고서에는 조회 시각, 체인별 기준 블록, 추적 핫월렛 수, 검사 지갑·컨트랙트 수, 실패 건수 및 미조사 범위를 반드시 명시한다.
5. **파일 정리**: 실행 시 생성 파일은 `scripts/`, `data/`, `reports/`에 분리 저장하고, 최종 산출물은 한국어 요약 보고서·검색/필터 가능한 HTML 리포트·후속 모니터링용 CSV로 제공한다.
