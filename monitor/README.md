# 업비트·빗썸 온체인 모니터

업비트와 빗썸 관련 주소의 가스 지급, 미상장 토큰 이동과 브리지 호출을 감시하는 읽기 전용 Python 패키지다. 개인키, 출금 권한, 업비트 계정이 필요 없다. 주소의 소유권, 이벤트 목적, 신규 거래지원 여부는 온체인만으로 확정할 수 없다.

**처음 사용할 때** 프로젝트 루트에서 첫 터미널에 데몬을, 두 번째 터미널에 대시보드를 실행한다. 대시보드만 열면 저장된 결과가 보인다. [드라이런 결과](VALIDATION.md), [체인별 범위](CHAINS.md), [브리지 주소와 ABI 근거](BRIDGES.md)에서 현재 제한을 먼저 확인할 수 있다.

T1은 이벤트·가스 지갑의 입금과 집금, T2는 출금 후 최대 6홉 이동·브리지·Solana ATA를 추적한다. BT는 빗썸 이벤트 지갑을 별도 판정한다. T3 역방향 검사와 T4 사전 인텔리전스 수집은 수동 실행한다.

## 설치와 실행

macOS 또는 Linux의 Python 3.11 이상에서 표준 라이브러리만 사용한다. 프로세스 중복 실행 방지에는 macOS·Linux의 `fcntl`을 사용한다. 별도 패키지 설치나 유료 키 없이 시작할 수 있다.

```sh
cd /path/to/upbit-sniper
python3 --version
python3 -m monitor --once
python3 -m monitor --status
python3 -m monitor --daemon
```

실행 중인 스캐너는 Ctrl+C 또는 SIGTERM으로 종료한다. 현재 처리 중인 블록과 HTTP 요청이 끝날 때까지 기다린다. 같은 DB에서 데몬과 단발 스캔을 동시에 실행하면 두 번째 스캐너가 거절된다. 조회와 내보내기는 함께 실행해도 된다.

```sh
cd /path/to/upbit-sniper
python3 -m monitor --dashboard --port 8080
```

[로컬 대시보드](http://127.0.0.1:8080/)는 10초마다 새로 읽는다. 체인, 등급, 홉, 트랙 및 키워드 필터로 탐색하고 행을 열어 검증값과 이동 경로를 확인한다. 외부 주소에 서버를 바인딩하지 않는다. 이미 같은 포트에서 서버가 실행 중이면 해당 탭을 열면 된다.

### 단발 실행과 범위 제한

```sh
python3 -m monitor --once --chains eth,base,bsc,arb,op,solana --max-blocks 32
python3 -m monitor --export
python3 -B -m unittest discover -s monitor/tests -v
python3 -m monitor.check_seeds
```

- 기본 `--once`는 등록된 118개 네트워크를 한 차례 처리한다. 처음에는 체인별 확정 대기 블록을 뺀 최신 한 블록부터 시작한다. 첫 실행에서 `--initial-blocks 100`을 주면 최근 확정 블록 100개를 대상으로 한다. 처리량 상한 기본값은 한 차례에 체인당 32블록이다. 완료하지 못한 구간은 다음 실행에서 이어간다.
- **배포본에는 로컬 체크포인트가 포함되지 않는다.** 기본 재시작은 저장된 커서 다음 블록부터 진행한다. `--initial-blocks`만 지정하면 기존 커서를 유지한다. 새 시드는 등록 이후 처리하는 블록에 반영된다.
- `--daemon`은 [체인 설정](chains.py)의 주기와 확정 대기 수를 사용한다. 뒤처진 체인은 대기 시간을 줄인다. 무료 노드의 응답 속도가 블록 생성보다 느리면 실시간 도달을 보장할 수 없다. 특히 Solana·Base·Arbitrum·BSC는 대시보드의 높이, 커서, 잔여 블록을 확인한다. 필요하면 해당 체인 전용 RPC를 지정한다.
- 크론은 `cd /path/to/upbit-sniper && /절대경로/python3 -m monitor --once` 형식으로 설정한다. 종료값 0은 실행이 가능했다는 뜻이다. 일부 실패는 체인별 상태를 확인한다. 기준 목록이 준비되지 않거나 선택한 전 체인이 실패하면 1을 반환한다.
- `monitor.check_seeds`는 메모리에서 원본 LIT·OPG 4개 거래 영수증의 송신자·계약·수량과 BSC Multicall3 연결을 재검증한다. 별도 실네트워크 요청이며 운영 경보를 만들지 않는다.

### 최신 확정 블록에서 재시작

밀린 블록의 조사보다 실시간 감시가 우선이면 아래 명령 중 하나를 선택한다.

```sh
python3 -m monitor --daemon --from-latest
python3 -m monitor --once --chains eth,solana --from-latest --initial-blocks 10
```

`--from-latest`는 `--daemon`과 `--once` 전용이다. 선택한 체인마다 시작 시 한 번, 최근 확정 블록 `--initial-blocks`개(기본 1개) 범위로 커서를 앞당긴다. 범위 안까지 처리했으면 커서를 되감지 않는다. 이후 데몬은 새 블록을 순서대로 처리한다.

**건너뛴 구간은 자동으로 복구되지 않는다.** 마지막 미조사 범위와 시각은 `chains.details`에 남는다. 예를 들어 기존 커서가 10이고 최신 확정 블록이 98이면 `--initial-blocks 3 --from-latest`는 11~95를 미조사로 기록하고 96부터 검사한다. 중단 중의 거래도 빠짐없이 확인하려면 `--from-latest`를 생략한다.

### T1 · KRW 미상장 이벤트 물량

업비트 BTC·USDT 마켓에만 있는 종목은 등록된 `event` 지갑이 관여한 전송에서만 별도로 판정한다. 일반 입금·가스 수신·릴레이 지갑에서는 계속 제외한다. 원화 기상장, 유의종목, 지원 종료·출금 전용·공지 대상, 래핑·사칭·차단 계약도 제외한다.

- **HIGH** — 1~5,000개 테스트 또는 10,000개 이상이나 10,000달러 이상인 단발 입금을 감지한다. 같은 수량·금액 기준을 충족하는 출금은 가스 지급 후 10~300초 이내 이동, 등록 집금처 전송 또는 잔액 전량 출금 근거가 있어야 Sweep으로 표시한다.
- **분할 입금** — 동일 체인·계약·이벤트 지갑에 같은 송신처나 지정 그룹이 30일 안에 별도 거래로 더 큰 물량을 보냈는지 확인한다. 합계가 10,000의 배수이거나 본물량이 10,000개 이상이면 묶는다. 유동성과 24시간 거래량이 모두 기준을 충족하거나 본물량이 10,000달러 이상이면 **CRITICAL**, 시장 근거가 부족하면 **HIGH**다.
- REZ의 800 + 38,104,246개와 XAN의 100 + 19,999,900개를 모두 감지한다. 경보에는 `업비트 BTC/USDT 기상장 · KRW 미상장`을 표시한다. 이 판단은 T4 점수와 독립적이며 원화 거래지원 결정은 미확인이다.

### T4 · 사전 인텔리전스

프로젝트 루트에서 필요할 때 실행한다. 데몬과 알림 큐에는 연결되지 않는다. 첫 번째와 두 번째 명령은 같은 모듈 구성을 사용한다. 세 번째는 거버넌스만 확인한다.

```sh
python3 -m monitor --intel-scan
python3 -m monitor --intel-scan --modules circulation,governance,exchanges
python3 -m monitor --intel-scan --modules governance
python3 -m monitor --add-safe eth LDO 0x87D93d9B2C672bf9c9642d853a8682546a5012B5
python3 -m monitor --export
```

`--add-safe <chain> <symbol> <address>`는 재단이 공개한 주소를 로컬 DB에 등록한다. 체인은 `eth,base,arb,op,pol,bsc,avax` 중 하나다. 공식 문서의 대소문자를 그대로 사용한다. 같은 체인·주소는 한 번만 등록한다. 거버넌스 실행 시 [Lido 위원회](https://docs.lido.fi/multisigs/committees/)와 [Balancer 재무 지갑](https://docs.balancer.fi/concepts/governance/multisig.html)의 [예시 8곳](safe_watchlist.example.json)을 불러온다. 소속 심볼은 Safe 구분용이다. 그 지갑에서 호출한 계약의 기호는 별도로 검증한다.

| 선택 모듈 | 수집과 판정 |
| --- | --- |
| `exchanges` | 업비트 마켓·지갑·네트워크·외화 전용 종목, 빗썸, 코인원, Binance 현물·선물·Alpha, OKX, Bybit를 비교한다. 빗썸 네트워크별 수수료표, 공개 공지와 VerifyVASP·거래소 안내문도 기록한다. 수수료표, 공지, 입출금 상태를 구별한다. |
| `circulation` | 거래소 기준 목록을 갱신하고 CoinGecko의 계약·이름, CoinPaprika와 DeFiLlama의 공개 메타데이터로 프로젝트를 찾는다. `circulation.<도메인>`, `/circulation`, `/api/circulating-supply`, `/api/supply`를 비교한다. 404 뒤 유통량 형식의 200 응답이 와야 개통으로 분류한다. 일반 HTML은 제외한다. 쟁글 프로필의 제목과 문서 링크, 공개 공시 링크도 비교한다. |
| `governance` | 현재 업비트 제외 목록을 갱신한다. [Snapshot](https://hub.snapshot.org/graphql) 제안 최대 10,000개와 [Safe](https://docs.safe.global/core-api/transaction-service-overview)의 미실행 제안 최대 400개씩을 검사한다. 이미 사용한 nonce는 제외한다. 최대 10건씩의 과거 실행 표본은 디코더 검증에만 쓴다. |

`monitor/.env`에서 선택 설정을 바꿀 수 있다. 새 설정을 적용하려면 수동 명령을 다시 실행한다.

| 이름 | 기본값 | 적용 |
| --- | ---: | --- |
| `INTEL_RPS` | 1 | 호스트별 초당 0.05~3회. 개별 서비스의 더 느린 속도가 우선한다. |
| `INTEL_DAYS` | 30 | Snapshot 작성일 기준 14~30일 |
| `INTEL_WATCH_SIZE` | 120 | 후보 풀 100~150종. 대상이 부족하면 확인된 종목만 수록한다. |
| `INTEL_MIN_SCORE` | 55 | 업비트 전 마켓 미상장 종목의 T3 우선 편입 하한이다. |
| `INTEL_KRW_MIN_SCORE` | 80 | 업비트 외화 전용 종목의 T3 원화 승격 우선 재검증 하한이다. |
| `INTEL_GECKO_LIMIT` | 10 | 한 회차에 상세 정보가 추가로 필요한 코인 수 상한. 홈페이지 메타데이터는 최대 7일 재사용한다. |
| `GITHUB_TOKEN` | 미설정 | 선택 사항이다. 공개 저장소 읽기 전용으로 제한하고 로컬 환경에만 저장한다. GitHub 공식 REST 호스트에만 인증 헤더로 보낸다. |
| `INTEL_GITHUB_LIMIT` | 48 또는 240 | 무키 48회, 키 설정 시 240회까지. 14일 내 기본 브랜치 커밋 최대 100건, 릴리스 최대 50건, 최신 2개와 관련 커밋의 변경 경로를 확인한다. |

- 첫 유효 관측은 기준선으로 저장한다. 기존 업비트·Alpha 캐시가 있으면 수집 시각을 표시하고 첫 비교에 사용한다. 차단, 비정상 응답, 잘린 목록이 직전 유효 기준을 대체하지 않도록 한다. 403이나 봇 차단은 우회하지 않는다. 429와 일시적인 서버 오류에 지수 백오프를 적용하고 긴 `Retry-After`가 오면 해당 호스트를 이번 조사에서 중단한다. 요청 본문이나 인증 헤더를 감사 로그에 쓰지 않는다.
- 교집합 기본점은 빗썸 22, 코인원 18, Binance 현물 14, 선물 12, OKX 10, Bybit 10, 활성 Alpha 8, 업비트 외화 전용 15다. 종목별로 같은 출처의 가산점은 가장 큰 값만 더한다. 국내 신규 거래지원 12, 유통량 개통 15, 쟁글 변경 10, GitHub 8, 프로젝트가 연결된 Snapshot 10~25, 계약이 일치하는 Safe 15~30이다. 동명 종목이 있을 수 있어 순위는 조사 순서로 해석한다.
- Safe의 `transfer`와 `approve`를 분리하고 `multiSend` 안의 호출을 재귀 해석한다. 잔액·총공급량·기호·서명을 확인한 이체에서 10,000 배수, 공급량 0.01% 이상 또는 3만 달러 이상을 선별한다. 실제 실행이나 목적지는 추가 확인이 필요하다. Snapshot의 `HIGH`와 `WATCH`는 키워드 분류다. 원문에 나온 국가명, 보상 등급, 위원회 투표 단위가 거래지원과 무관할 수 있다.
- 각 점수 하한을 충족하고 T3 지원 체인의 계약·기호·소수점·총공급량과 제외 기준을 통과한 종목을 우선 목록에 올린다. `intel_priority_tokens.json`의 `status`는 `미상장`과 `외화 전용`을 구분한다. 점수 하한을 낮추면 다음 `--intel-scan`에서 재검증한 뒤 적용하고, 높이면 기존 목록을 읽을 때도 적용한다. 새 `--reverse-scan`은 최근 7일 안의 DB 목록을 사용한다. T4 점수만으로 경보가 발생하지 않는다.
- `state.db`의 `intel_runs`, `intel_snapshots`, `intel_audit`, `intel_signals`, `intel_watchlist_rank`, `safe_watchlist`에 회차별로 저장한다. `--intel-scan`은 `exports/intel_priority_tokens.json`을 갱신한다. `--export`는 `exports/index.html`과 `intel_signals.csv`, `intel_watchlist_rank.csv`, `safe_pending.csv`, `exchange_diff.csv`, `snapshot_proposals.csv`, `intel_coverage.csv`를 생성한다. 대시보드 주소에 `#t4`를 붙여 순위로 바로 이동할 수 있다. 관측 기록 탭은 누적 이력이고 개별 탭은 해당 모듈의 최근 완료 회차다.

### T3 · 가스비 지급 전 정수 입금 찾기

역방향 검사는 **수동 전용**이다. `--daemon`과 `--once`는 T3의 과거 로그를 요청하지 않는다. 두 명령은 이미 등록한 주소의 후속 가스 지급과 집금만 감시한다.

```sh
python3 -m monitor --reverse-scan
python3 -m monitor --reverse-scan --hours 48 --max-tokens 100
python3 -m monitor --reverse-scan --resume
python3 -m monitor --export
```

첫 두 줄은 각각 새 조사를 시작하는 예시다. 기본 시간창은 최근 24시간이다. 중단할 때는 Ctrl+C를 한 번 누른다. 종료값 130은 사용자 중단, 2는 제한·조회 실패 등을 나타낸다. 이어받을 때는 세 번째 줄만 실행한다. 마지막 조사 시각과 선정한 계약, 기준 블록 해시, 금액 기준을 재사용한다. 완료된 토큰은 건너뛰고 처리 중이던 토큰은 마지막 연속 블록 구간에서 이어간다. 계획 확정 전 중단되면 같은 기준 시각으로 선별부터 다시 진행한다. 이미 완료된 조사의 `--resume`은 추가 요청을 보내지 않는다.

| `monitor/.env` 설정 | 기본값 | 동작 |
| --- | ---: | --- |
| `REVERSE_RPS` | 0.8 | 전체 호스트를 한 직렬 워커로 조회한다. 두 요청 사이에 기본 1.25초와 0~0.25초 지터를 더한다. 더 작은 값으로 속도를 낮출 수 있다. |
| `REVERSE_MAX_TOKENS` | 100 | 선정 계약 수 상한이다. `--max-tokens`로 이번 값만 변경한다. |
| `REVERSE_MAX_CU` | 100000 | 프로세스 1회당 Alchemy 추정 상한이다. 실패와 재시도도 차감하며 다음 요청이 한도를 넘으면 저장 후 멈춘다. 재개하면 회차별 한도는 새로 적용되고 화면의 합계는 누적된다. |
| `MIN_REVERSE_USD` | 30000 | 본물량 한 건의 최소 달러 가치다. 테스트 수량은 합산하지 않는다. |
| `REVERSE_FOREIGN_MIN_USD` | 100000 | T4에서 선별된 외화 전용 계약은 이 값과 일반 하한 중 큰 값을 적용한다. 재개할 때도 기존 하한 아래로 낮추지 않는다. |

외화 전용은 T4 우선 목록과 체인·계약·기호가 일치할 때만 허용한다. 검사 시작 시와 최종 가격 대조 시 본물량 하한을 확인한다. T3의 정수 합계 조건은 그대로 유지하며, 경보와 감시 기록에 `원화 승격 후보(외화 전용)`을 표시한다. 원화 마켓이 생기면 이후 가스 수신·집금에 따른 승격을 차단한다.

1. Ethereum, BSC, Base, Arbitrum, Optimism, Polygon의 Binance Alpha, T4 우선 계약과 `labels.json`의 `reverse` 목록을 합친다. 수동 항목은 `chain`, `token`, `symbol`과 선택 항목 `name`을 둔 객체다. 체인은 `eth/bsc/base/arb/op/pol`, 계약·지갑은 소문자 0x 주소를 사용한다. `clusters`는 송신 주소별 배포 그룹명, `official`은 `체인:계약`별 공식 송신자 배열, `collectors`는 체인별 추가 집금 주소 배열이다. 확인한 주소만 넣는다.
2. 업비트 마켓, 지갑과 네트워크 상태, 최근 공지 및 누적 공지, 거래 종료 기호 목록, 오프라인·래핑·차단 계약을 대조한다. 과거 일부 마켓 종료나 동명 기호도 보수적으로 제외한다. 온체인 기호·이름과 계약별 DEX 정보를 대조해 가격·유동성·24시간 거래량이 양수인 계약을 T4 점수, 유동성 × 거래량 순으로 선정한다. 수동 추가도 같은 조건을 거친다.
3. SQD Portal부터 조회하고 장애 시 공개 RPC의 `eth_getLogs` 또는 [Alchemy Transfers API](https://www.alchemy.com/docs/data/transfers-api/transfers-endpoints/alchemy-get-asset-transfers)를 사용한다. Alchemy는 요청당 120 CU로 추정한다. 429·529·시간 초과 시 5, 15, 45, 90초 순으로 대기하며 더 긴 Retry-After를 우선한다. 영구 차단 호스트는 해당 회차에서 제외한다. 로그에 키, 전체 요청 주소, 원문 오류를 남기지 않는다.
4. 수신자와 송신자 또는 배포 그룹이 같은 두 거래에서 1~1,000개 테스트 후 본물량과의 합이 정확히 10,000의 양의 배수인지 최소 단위 정수로 검사한다. 이전 실행에서 수집한 테스트도 30일 이내면 합산한다. 첫 실행에서는 시간창 밖 과거 이력이 비어 있다. 테스트·본물량의 영수증과 전후 블록 잔액 순변동, 공급량, 수신 EOA의 코드와 nonce 5 이하, 등록 배포자·멀티시그·송신 전 10만 달러 이상 보유·공급량 0.01% 이상 전송 중 한 가지를 요구한다.
5. `reverse_watch`에 저장하고 WATCH 또는 HIGH로 표시한다. 이후 일반 스캔에서 등록된 가스 송금원·핫월렛의 초소액 송금 또는 본인 발신이 확인된 동일 토큰의 업비트 집금이 관측되면 한 번만 CRITICAL로 승격한다. 이는 등록 주소와의 온체인 연결을 의미한다. 실소유자나 거래지원 결정은 별도 확인이 필요하다.

### Solana ATA · 수수료와 렌트 부담자 대조

기존 Solana 운영 시드 5곳에 USDGO·POPCAT 집금처 4곳(`hot`), 공동 서명 수수료 지급원 3곳(`gas`), 중계자 1곳(`observe`)을 추가했다. [주소와 근거 거래](../reports/new_seeds_added_20261231.csv)를 참고한다. Ethereum의 신규 집금처는 `collector`로 등록해 기존 출금 풀 39곳을 유지한다.

일반 Solana 확정 블록 검사에 자동 적용된다. 시드별 최근 확정 서명을 별도로 점검하려면 다음 명령을 사용한다. 이 표본 점검은 일반 블록 커서를 이동하지 않는다.

```sh
python3 -m monitor --ata-check --signatures 20
python3 -m monitor --export
```

- 소유자 또는 수수료 지급원이 감시 대상이면 외부 명령과 CPI의 ATA 생성, SPL Token·Token-2022의 계정 초기화를 거래와 토큰 계정별로 합친다. [첫 서명자](https://solana.com/docs/core/transactions/transaction-structure), [계정 생성 비용 부담자](https://solana.com/docs/tokens/basics/create-token-account), 소유자와 생성 전후 상태를 대조한다. SPL 초기화만 있는 경우 표준 ATA 여부도 따로 표시한다.
- **본인 서명(`direct`)과 대납 서명(`sponsored`)**을 구분해 집계한다. 운영 시드(`hot`, `main`, `gas`, `cold`)가 직접 서명하고 렌트를 부담하면 다른 소유자에게 개설한 신규 계정도 검사한다. 대납 경로는 지급원 → 소유자 → 토큰 계정 순으로 기록한다.
- 검증된 미상장 민트의 소유자가 운영 시드이면 두 방식 모두 HIGH다. Alpha 등록과 유동성 1만 달러, 24시간 거래량 1천 달러 이상을 함께 확인하면 CRITICAL이다. 운영 시드가 미등록 소유자에게 대납하면 1홉 HIGH로 기록한다. 이 소유자를 운영 시드로 자동 등록하지 않는다.
- 외부 제3자의 대납이나 자금 혼입, 서명·신규 생성·민트 검증 실패, 기상장 민트, 기존 계정 재요청은 IGNORED로 남긴다. 운영 지갑에서 0.002~0.5 SOL을 받은 저활동 계정이 직접 서명한 경우에는 해당 민트 계정의 수령·이동이 확인돼야 HIGH다. 잔액이 0이면 후속 이동을 기다린다.
- 확정 민트 상태의 프로그램·소수 자릿수·공급량을 확인하고 동일 Solana 민트의 DEX 가격과 업비트 KRW-USDT를 사용한다. 명칭 충돌 또는 가격 미확인 시 원화 가치는 미확인이다. 서명·비용 대조만으로 모든 스팸의 의도를 판별할 수는 없다.
- `monitor/exports/index.html`에서 트랙 **T2**, 유형 **Solana ATA**를 선택할 수 있다. **T3 검사** 탭에서는 경보가 없는 계약도 심볼·주소·이름으로 검색하고 상태와 Alpha 여부로 필터링할 수 있다. 제외 탭은 신규 계정과 중복 요청을 구분한다. `reverse_scan`은 최신 조사 계약과 검사 건수, `reverse_watch`는 누적 등록과 승격 상태, `solana_ata`는 계정별 생성 근거를 담는다. 세 파일 모두 CSV와 JSON을 제공한다.

### 감시 주소 추가

```sh
python3 -m monitor --add-seed eth event 0x5bfa17cdc3d298f5d10c05a17b22c96b2c342220
```

위 명령은 기존 시드를 사용한 중복 없는 예시다. 형식은 `--add-seed 체인 역할 주소`다. 체인은 `eth`, `arb`, `base`, `bsc`, `op`, `pol`, `avax`, `linea`, `world`, `kaia`, `solana`, `tron`, `xrp` 등의 내부 키 또는 공식 코드다. `evm`은 EVM 공통 풀이다. EVM은 소문자로 통일하고 비EVM은 대소문자를 보존한다. 역할은 `event`, `deposit`, `observe`, `gas`, `hot`, `cold`, `main`, `recovery`, `collector` 중에서 고른다. EVM에서는 `bithumb_event`, `bithumb_funder`도 지정할 수 있다. 자동 발굴한 가스 수신·릴레이 주소는 다른 EVM에서도 대조하며 타 체인 동일 주소만으로는 귀속을 확정하지 않는다.

## 설정과 알림

```sh
cp -n monitor/.env.example monitor/.env
chmod 600 monitor/.env
```

값을 수정하고 스캐너를 재시작한다. 같은 이름의 프로세스 환경변수가 파일보다 우선한다. 셸 표현식은 실행하지 않는다. 빈 값은 무료 기본 모드다. 키, DB, 로그, 내보내기 파일을 공개 저장소에 올리지 않는다.

| 설정 | 용도 |
|---|---|
| `ETH_RPC_URL`, `BSC_RPC_URL` 등 | 체인 키를 대문자로 써서 지정한다. 쉼표로 HTTPS 주소를 나열할 수 있다. EVM에서는 체인 ID부터 대조한다. |
| [Alchemy 키 설정](.env.example#L6) | 기본값 `ALCHEMY_PRIMARY=0`은 공개 RPC를 먼저 시도한다. Alchemy가 한 번 성공해도 다음 조회는 공개 RPC부터 시작한다. `1`이면 별도 지정한 RPC와 Alchemy를 공개 RPC보다 우선한다. |
| `ALCHEMY_CUPS=200` | 한 프로세스의 모든 체인과 워커가 공유하는 초당 추정 CU 한도다. 30~5000 사이의 정수로 조절한다. |
| `ALCHEMY_BATCH_MAX=5` | Alchemy로 보낼 배치의 최대 호출 수다. 추정 CU 합계가 한도를 넘으면 더 작게 나눈다. |
| `ALCHEMY_INVENTORY=0` | 보유 목록은 Routescan·Blockscout 등으로 확인한다. `1`로 설정하고 키를 등록하면 지원 체인에서 [Alchemy Token API](https://www.alchemy.com/docs/reference/alchemy-gettokenbalances)를 사용한다. 일반 RPC의 예비 경로 설정과 독립적이다. |
| `ETHERSCAN_API_KEY`, `BSCSCAN_API_KEY` | [Etherscan V2 보유 목록](https://docs.etherscan.io/api-reference/endpoint/addresstokenbalance)과 [로그 대체 조회](https://docs.etherscan.io/api-reference/endpoint/getlogs-topics)에 사용한다. BSC는 BSCSCAN 변수의 V2 호환 키를 우선한다. 체인별 요금제와 키 권한에 따라 제한된다. |
| `HELIUS_API_KEY`, `TRON_ARCHIVE_RPC_URL` | Solana 전용 RPC와 Tron 과거 블록을 지원하는 JSON-RPC를 지정한다. |
| `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | 둘 다 지정하면 [텔레그램 봇](https://core.telegram.org/bots/api#sendmessage)이 새 경보를 발송한다. 수신자가 봇 대화를 시작하거나 채널 쓰기 권한을 부여해야 한다. |
| `DISCORD_WEBHOOK_URL` | 본인 채널의 [Discord 웹훅](https://docs.discord.com/developers/resources/webhook#execute-webhook)을 입력한다. 멘션은 끈다. |
| `ALERT_GRADES` | 기본 `CRITICAL,HIGH,WATCH`. 상위만 받으려면 `CRITICAL,HIGH`로 설정한다. IGNORED는 전송하지 않는다. |
| `HOST_RPS`, `WORKERS` | 일반 호스트별 요청률 기본 4, 우선 체인 동시 작업 기본 6. Blockscout·Routescan·TronGrid는 0.8회/초로 보수적으로 제한한다. Alchemy RPC에는 공용 CU 한도를 적용한다. |
| `MC_SIZE`, `MC_BATCHES` | BSC의 한 호출당 조합 180개, 한 주기 4묶음. `--once` 한 차례는 기본 최대 720쌍이다. 데몬은 검사 위치를 이어간다. |
| `INITIAL_BLOCKS`, `MAX_BLOCKS`, `BLOCK_BATCH` | 기본 1, 32, 8. ETC는 요청 크기 제한 때문에 한 블록씩 전송한다. `ETH_CONFIRM` 등으로 체인별 대기 수를 변경할 수 있다. |

`--once`와 `--daemon`은 Alchemy 요청당 `alchemy_getAssetTransfers` 120 CU, `eth_getLogs` 75 CU, `alchemy_getTokenBalances`와 `eth_call` 각각 26 CU, 기타 메서드 20 CU로 계산한다. 한 번의 호출 비용이 설정치보다 크면 대기 후 단독 전송한다. 429나 처리량 초과 오류가 오면 모든 체인의 Alchemy 호출을 일시 중지한다. 기본 대기 시간은 30초이며 `Retry-After`가 있으면 최대 600초까지 반영한다.

이 한도는 모니터 내부의 추정치다. 다른 서버나 프로세스에서 같은 계정을 쓰면 그만큼 `ALCHEMY_CUPS`를 낮춰 여유를 둔다. 수동 `--reverse-scan`은 별도 한도를 쓴다. 기존 `.env`에 새 설정이 없어도 기본값을 적용한다.

알림 키가 없으면 로컬 DB와 CSV·HTML로만 확인한다. 경보 ID와 채널별 발송 성공 상태를 저장하며, 실패한 전송은 다음 주기에 지수 백오프로 재시도한다. 이미 처리한 과거 경보를 새 채널에 소급 발송하지 않는다. 외부 서버가 메시지를 받은 직후 응답이 유실되거나 DB 기록 전 프로세스가 종료되면 재전송될 수 있다.

## 감지와 검증

1. 원본 가스 CSV의 3,206행을 3,020개 주소로 통합한다. 이벤트 CSV에서 공지 총량 일치 LIT·OPG 두 곳을 우선 등록한다. 두 곳은 입금 풀과 중복된다. 주소의 실제 용도는 미확인이다. `data/eth_pool.json`은 42개이며 기존 일반 거래에서 양수 출금처가 10곳 이상인 37개와 지침의 보조 핫월렛 2개를 합쳐 39개를 감시한다. 메인 분배처는 별도다. 단일 출금처 5개는 `pool_watch`에 남긴다. 과거 거래 원장이 없는 배포 환경에서는 2026년 12월 30일 원본 풀의 SHA-256이 일치할 때만 같은 분류를 복원한다. 교체된 풀에서 출금 이력을 확인할 수 없는 주소는 관찰 대상으로만 등록한다.
2. 가스 송금원의 0.00002~0.001 네이티브 지급과 10~300초 이내 미상장 토큰 이동을 연결한다. 가스 전후 블록을 매번 검색하므로 이후 잔액이 0인 이동도 기록할 수 있다. 동일 송신자 또는 명시한 클러스터가 30일 내 1~1,000개 시험 입금 뒤 더 큰 물량을 보내 총합이 1만의 양의 배수이면 서명 패턴에 해당한다. `PAIR_DAYS`로 기간을 바꾼다.
3. 콜드·메인 지갑의 대규모 충전은 운영 추정으로 기록한다. 기본 ETH 기준은 10개이며 `ETH_TOPUP` 등으로 조절한다. 코드·거래소·라우터·혼합 거래를 걸러내고 낮은 발신 횟수의 EOA를 추적한다. `LOW_ACTIVITY` 기본은 50이다. 주소 생성일과 누적 수신 건수는 발신 nonce로 확인할 수 없다. 네이티브 수령액의 80~100%를 1~2곳으로 전달하는 경로는 일자에 관계없이 6홉까지 저장한다. 토큰은 계약별로 분산·집결을 추적한다.
4. 0.12 ETH 이후 900초 동안의 토큰 발신은 보류한다. 같은 수량이 직전 원송신자로 돌아가고 잔여 ETH가 등록한 회수 주소로 이동하면 제외한다. 원송신자나 간접 반환 경로를 확인할 수 없으면 자동 확정하지 않는다. [브리지 범위](BRIDGES.md)에 있는 성공한 브리지 호출은 목적지와 수신자를 별도 기록한다.
5. [업비트 마켓](https://docs.upbit.com/kr/reference/list-trading-pairs)·지갑 상태·네트워크 상태·최근 공지·KRW-USDT·Alpha 목록을 주기적으로 갱신한다. 핵심 기준이 만료되면 블록 진행을 멈춘다. 상장 기호, 거래지원 종료, 공식 에어드롭 표기, 파생 자산, 사칭 문자와 확인된 위험 계약을 차단한다. 모든 과거 공지 및 새 해킹·이전 이력을 자동으로 식별할 수는 없다.
6. [EVM RPC](https://ethereum.org/developers/docs/apis/json-rpc/)에서 Transfer의 블록 직전과 직후 잔액, 소수점과 총공급량을 확인한다. 한 블록 내 순변화를 비교하므로 순변화가 양쪽 모두 0이면 판정을 보류한다. 보유 목록은 힌트이며 양수 응답을 직접 재확인한다. 첫 잔액은 입금 시각 미확인으로 표시한다. [DexScreener](https://docs.dexscreener.com/api/reference)의 동일 체인·동일 기초 계약 풀 중 최대 유동성 풀로 비교한다. USD와 USDT를 1대1로 둔 명목 원화 금액이며 매도 가능액은 미확인이다. Alpha와 체인 명칭이 서로 다르면 원화 평가를 보류한다.

| 등급 | 판정 기준 |
|---|---|
| CRITICAL | 검증된 미상장 Sweep, 활성 Alpha 또는 충분한 시장성을 동반한 정수 패턴, 지원 목록 밖의 목적지로 공식 브리지 호출 |
| HIGH | 유의미한 규모와 시장성을 갖춘 미상장 전송·경유, 등록된 재단·멀티시그 직접 입금, 미지원 목적지로 제3자 브리지 호출 |
| WATCH | 작은 금액, 최초 잔액, 낮은 유동성, 명칭 충돌, 체인·수취인·귀속 불확실 등 관찰 대상 |
| IGNORED | 상장·종료·파생·사칭·더스팅, 잔액 검증 실패, 직접 거래소 출금과 확인된 오입금 반환 등 |

시장성 기본값은 유동성 10,000 USD 이상과 24시간 거래량 1,000 USD 이상이다. 유의미한 금액 기준은 1,000 USD다. 각각 `MIN_LIQUIDITY_USD`, `MIN_VOLUME_USD`, `MIN_VALUE_USD`로 조절한다. 해당 수치는 탐색용 설정이다.

필요하면 `monitor/labels.example.json`을 `monitor/labels.json`으로 복사한다. `excluded`는 제외할 주소 배열, `clusters`는 송신 주소를 클러스터명에 연결하는 객체다. `official`은 `체인키:계약주소`별 확인한 공식 송신 주소 배열, `denied_tokens`는 같은 키에 대한 차단 사유, `probe`는 체인별 추가 대조 계약 배열이다. EVM 주소는 소문자로 기록하고 공식 근거가 있는 경우에만 추가한다.

## 저장과 감사

- `monitor/state.db`는 SQLite WAL을 사용한다. 블록 해시, 경로, 판정, 발송 대기열과 커서를 함께 커밋한다. 처리 실패는 이전 커서에서 재시도한다. 부모 해시 불일치는 진행을 멈추므로 다른 RPC와 대조해야 한다. 확정 대기 이후의 깊은 재구성까지 자동 복구하지 않는다.
- `--export`는 한 읽기 트랜잭션으로 `monitor/exports/index.html`과 `alerts`, `wallets`, `discovered_wallets`, `paths`, `bridges`, `ignored`, `chains`의 CSV 및 JSON, `summary.json`을 생성한다. CSV는 UTF-8 BOM 형식이다. `ts`는 Unix 초, `kst`는 한국 시간이다. `discovered_wallets`에서 `seed_status`로 기존 시드와 신규 관측을 구분한다. 역할이 다르면 같은 주소가 여러 행에 나온다.
- 대시보드의 `/api/summary`, `/api/chains`, `/api/wallets`, `/api/alerts`, `/api/paths`, `/api/bridges`, `/api/ignored`는 읽기 전용이다. 목록에는 `q`, `chain`, `page`, `limit`과 표별 필터를 사용할 수 있다.
- `ok`는 해당 주기 정상 처리, `partial`은 잔여 블록 또는 부가 조회 제한, `height`는 외부 높이만 확인, `error`는 실패, `unsupported`는 독립 조회처 미지원이다. API 호출 실패 수에는 재시도와 대체 성공 전 실패도 포함된다.
- [Multicall3](https://github.com/mds1/multicall3)로 BSC 계약과 주소를 순환 검사한다. 각 회차 시작 때 대상 목록을 고정하고 다음 회차에 새 항목을 반영한다. 사용 불가·오프라인 표기의 계약은 활성 등록으로 가점하지 않는다. 인덱서가 거절한 체인은 최근 Transfer와 Alpha·지정 계약으로 대체하며 전체 보유 목록과 같지 않다. 무료 RPC의 과거 상태, 내부 네이티브 전송, 비표준 토큰 및 브리지 수신 완료는 누락될 수 있다.

## macOS 백그라운드 실행

현재 터미널을 닫은 후에도 유지하려면 스캐너가 중지된 상태에서 아래 명령을 실행한다. 화면 잠금과 달리 Mac이 잠자기 상태이면 폴링도 멈춘다. 재부팅 후에는 다시 실행해야 한다.

```sh
cd /path/to/upbit-sniper
umask 077
nohup python3 -u -m monitor --daemon >> monitor/daemon.log 2>&1 < /dev/null &
echo $! > monitor/daemon.pid
tail -f monitor/daemon.log
```

중지하기 전 PID가 같은 스캐너인지 확인한다. 필요하면 로그를 주기적으로 보관한다.

```sh
ps -p "$(cat monitor/daemon.pid)" -o pid,command
kill -TERM "$(cat monitor/daemon.pid)"
```

## BT · 빗썸 이벤트 지갑

`python3 -m monitor --daemon --chains eth,base,bsc,arb,op,pol,hyperevm`으로 원하는 체인을 지정한다. 일회성 조회는 `--once`로 실행한다. EVM 공통 B(`0x46e21fa3…`)와 Base(`0xfe1b5c71…`)·BSC(`0x700e61dd…`) 전용 지갑을 감시한다. 공급원 `0x4c18e3a2…`는 모든 EVM에서, `0xef317e43…`는 Ethereum에서만 감시한다. 공급 이력과 교체 후보는 체인별로 분리한다.

### 토큰 입금

빗썸 [공식 마켓](https://api.bithumb.com/v1/market/all?isDetails=true) 캐시는 300초간 사용한다. 유효한 목록이 없으면 토큰 경보를 보류하고 업비트 상장 여부는 참고용으로 기록한다. 블록 전후 수신 잔액 증가, 소수점, 공급량을 검증한다. BTC 전용 종목에는 `빗썸 BTC 기상장 · KRW 미상장`을 표시한다. 빗썸 원화 기상장 심볼, 다중 더스트 배포, 사칭, 피싱, 단순 잔액 스냅샷은 제외한다.

- **HIGH** — 선행 테스트가 없을 때 1~5,000개는 테스트 입금, 10,000개 이상은 단발 대량 입금으로 구분한다. 그 사이의 수량은 경로만 기록한다.
- **CRITICAL** — 같은 체인·계약·수신처에 같은 송신처 또는 지정 `clusters` 그룹이 30일 안에 다른 거래로 추가 입금해 합계가 10,000개 이상에 도달한 경우다. XTER 형태의 1,008개와 3,998,992개는 미상장 가정에서 이 순서로 승격된다.

### 네이티브 송금

| 체인 | 최초 공급 WATCH 범위 | 교체 HIGH 직전 잔액 하한 |
| --- | --- | --- |
| Ethereum | 0.05~1 ETH | 0.01 ETH |
| ETH를 사용하는 L2 (Base·Arbitrum·Optimism·Linea·World Chain·ZKsync 등) | 0.001~1 ETH | 0.0005 ETH |
| BSC | 0.005~2 BNB | 0.005 BNB |
| 기타 EVM | 0.01~50 네이티브 | 0.01 네이티브 |

금액 경계는 모두 포함한다. 공급원별·수신자별 첫 관측 양수 송금이 범위 안이면 WATCH다. 이벤트 지갑이 잔액 하한을 충족하고 직전 잔액의 80% 이상을 보내면 HIGH다. 두 규칙 모두 거래소·계약·라우터를 제외하고 저활동 EOA로 직접 보낸 경우에 적용한다. 수신자는 `bithumb_watch`로 등록하며 운영 지갑 귀속은 추가 검증한다.

직전 잔액은 이전 블록 잔액에 같은 블록의 선행 직접 입출금과 송신 수수료를 반영한다. 내부 호출에 의한 잔액 변화는 미확인이다. 최초 송금은 모니터가 관측한 기간 기준이다.
