# upbit-sniper

업비트와 빗썸 관련 공개 지갑의 가스비 지급, 토큰 입출금, 브리지 호출과 토큰 계정 개설을 추적하는 멀티체인 관측 도구입니다. 확정 거래와 검증 근거를 로컬 SQLite에 저장합니다. 지갑 개인키나 거래소 계정 없이 실행할 수 있습니다.

| 탐지 경로 | 관측 내용 |
| --- | --- |
| **Track 1 · 이벤트 지갑** | 기존 이벤트 시드와 입금 풀에서 가스 지급 후 집금(Sweep)과 분할 입금을 찾습니다. 등록된 이벤트 지갑은 업비트 BTC·USDT 마켓에만 있는 원화 미상장 종목도 감시합니다. XRP Ledger에서는 `TrustSet`과 동일 `DestinationTag`의 입금을 추적합니다. |
| **Track 2 · 출금과 릴레이** | 핫월렛 출금부터 저활동 주소를 최대 6홉 추적합니다. 토큰 분산·집결과 KDA형 크로스체인 브리지 호출을 기록하고, `0.12 ETH` 오입금 반환 조건이 확인된 경로를 제외합니다. Solana에서는 SPL Token과 Token-2022의 ATA 생성 시 `feePayer` 서명과 렌트 부담자를 대조합니다. |
| **Track 3 · 역방향 검사** | 수동 실행한 저속 스캐너가 토큰 전송에서 소액 테스트와 정수 합계를 찾습니다. 검증을 통과한 수신자를 `reverse_watch`에 등록한 뒤 일반 스캔에서 업비트 가스비 지급 또는 같은 토큰의 집금이 확인되면 `CRITICAL`로 승격합니다. |
| **Track 4 · 사전 인텔리전스** | 거래소 교집합, 유통량 API, 쟁글·GitHub, Snapshot 제안과 Safe 서명 대기를 대조합니다. 검증된 계약의 T3 우선 편입 기준은 전 마켓 미상장 55점, 외화 전용 80점입니다. 외화 전용은 T3 본물량이 기본 10만 달러 이상이어야 합니다. |
| **BT · 빗썸 이벤트 지갑** | 빗썸 공식 마켓과 대조해 EVM 공통 B와 Base·BSC 전용 지갑의 1~5,000개 테스트, 30일 내 합산 10,000개 이상, 선행 테스트 없는 10,000개 이상 단발 입금을 감시합니다. 모든 EVM 체인에서 운영 지갑 교체와 최초 가스 지급을 관찰합니다. |

## 빠른 시작

macOS 또는 Linux 서버에서 Git과 Python **3.11 이상**을 사용하세요. 모니터는 Python 표준 라이브러리만 사용하며 프로세스 잠금에 `fcntl`이 필요합니다. Windows에서는 WSL로 실행할 수 있습니다.

```sh
git clone https://github.com/yun2099/upbit-sniper.git
cd upbit-sniper
python3 --version
umask 077
cp monitor/.env.example monitor/.env
python3 -m monitor --status
python3 -m monitor --once
```

설정 파일 복사는 처음 한 번만 하세요. 이후 명령은 저장소 루트에서 실행합니다. `--status`로 시드 등록과 로컬 DB를 먼저 확인할 수 있습니다. `--once`는 전체 등록 네트워크를 한 차례 조회하므로 시간이 걸릴 수 있습니다. 한 체인부터 점검하려면 `python3 -m monitor --once --chains eth`를 사용하세요.

## 운영 명령

### 실시간 감시

```sh
python3 -m monitor --daemon --chains eth,bsc,base,arb,op,pol,avax,world,linea,kaia,solana,xrp,tron
```

첫 실행은 체인별 확정 대기 구간을 제외한 최신 블록부터 시작합니다. 중지하려면 Ctrl+C를 누르세요. 재시작하면 저장된 커서 다음 블록부터 이어갑니다. 같은 DB에서 `--once`와 `--daemon`을 동시에 실행할 수 없습니다.

밀린 구간을 건너뛰고 최신 확정 블록부터 감시하려면 다음 명령을 실행하세요.

```sh
python3 -m monitor --daemon --from-latest
```

`--from-latest`는 `--once`와 `--daemon`에서만 사용할 수 있습니다. 시작할 때 체인별로 한 번 적용하며, 건너뛴 블록은 자동으로 다시 검사하지 않습니다. 모든 블록을 이어서 확인하려면 이 옵션을 생략하세요.

빗썸 교체 감시는 선택한 EVM 체인에서 작동합니다. 전체 기본 범위를 사용하려면 `--chains` 옵션을 생략하세요. [체인별 가스 지급액과 교체 기준](monitor/README.md#bt--빗썸-이벤트-지갑)을 확인할 수 있습니다.

업비트 Solana에는 USDGO·POPCAT 집금처 4곳, 공동 서명 수수료 지급원 3곳, 관찰용 중계자 1곳을 추가했습니다. [시드별 근거 거래](reports/new_seeds_added_20261231.csv)와 [온체인 조사 보고서](reports/upbit_bithumb_action_report_20261231.md)는 조사 당시의 기록입니다. HTML, DB, 실행 중 생성되는 내보내기 파일은 로컬에만 보관합니다.

Solana ATA 검사에서는 본인 서명(`direct`)과 등록 운영 시드가 서명하고 렌트를 부담한 대납(`sponsored`)을 구분합니다. 대납 거래는 새 소유자가 시드 목록에 없어도 감지합니다. 외부 주소가 비용을 부담하거나 기상장 민트로 확인되면 경보에서 제외합니다.

### 수동 사전 인텔리전스

```sh
python3 -m monitor --intel-scan
python3 -m monitor --export
```

[상세 설명](monitor/README.md)에서 모듈 선택, Safe 등록과 점수 기준을 확인하세요. 공개 API 접근이 제한되면 미확인 항목으로 남습니다.

### 수동 역방향 검사와 Solana 표본 검사

```sh
python3 -m monitor --reverse-scan --hours 24
python3 -m monitor --reverse-scan --resume
python3 -m monitor --ata-check --signatures 20
```

첫 줄은 새 조사를 시작합니다. 중단된 조사를 이어갈 때는 두 번째 줄만 사용하세요. 기본 상한은 100개 계약이며 `--hours 48 --max-tokens 100`처럼 바꿀 수 있습니다. 데몬은 역방향 과거 조회를 자동으로 실행하지 않습니다. 마지막 명령은 Solana 운영 지갑별 최근 확정 서명을 최대 20개씩 점검하며 일반 블록 커서를 변경하지 않습니다.

### 대시보드와 내보내기

```sh
python3 -m monitor --dashboard --port 8080
```

같은 컴퓨터에서 [로컬 대시보드](http://127.0.0.1:8080/)를 엽니다. VPS에서는 개인 컴퓨터에서 `ssh -N -L 8080:127.0.0.1:8080 사용자명@서버주소`로 연결한 뒤 같은 주소를 여세요. 대시보드만 실행하면 저장된 결과를 보여 줍니다.

다른 터미널에서 다음 명령을 실행하면 `monitor/exports/`에 단독 열람 가능한 `index.html`과 CSV·JSON이 생성됩니다.

```sh
python3 -m monitor --export
```

## 설정과 데이터

- **공개망 기본 모드**에서는 공개 RPC와 SQD, 업비트 공개 데이터, Binance Alpha, DexScreener를 사용합니다. 제공자별 속도 제한과 과거 데이터 지원 범위가 다릅니다. 체인 상태와 미처리 블록을 함께 확인하세요.
- **Alchemy 무료 티어**에서는 [기본 설정](monitor/.env.example#L6)을 권장합니다. `ALCHEMY_PRIMARY=0`이면 공개 RPC부터 조회합니다. 같은 프로세스의 체인과 워커가 초당 추정 200 CU(`ALCHEMY_CUPS=200`)를 공유하며 배치당 최대 5건씩 보냅니다. 보유 목록용 Token API는 `ALCHEMY_INVENTORY=1`로 켤 수 있습니다.
- **선택 연결**은 `monitor/.env`에 한 줄씩 `이름=값` 형식으로 입력합니다. Telegram에는 `TELEGRAM_BOT_TOKEN`과 `TELEGRAM_CHAT_ID`가 함께 필요하고 Discord에는 `DISCORD_WEBHOOK_URL`을 사용합니다. 알림을 설정하면 경보 내용이 해당 외부 채널로 전달됩니다.
- **수동 검사 한도**는 `REVERSE_RPS` 0.8, `REVERSE_MAX_TOKENS` 100, `REVERSE_MAX_CU` 100,000, `MIN_REVERSE_USD` 30,000이 기본값입니다. CU는 추정치입니다. 재개 시 이번 프로세스의 사용 한도와 조사 누적 사용량을 구별하세요.
- **시드**는 루트의 두 CSV, `AGENTS.md`, `data/eth_pool.json`을 사용합니다. 원래 경로와 파일명을 유지하세요. 2026년 12월 30일 기준 가스 수신 주소 3,020곳과 이벤트 시드 2곳을 불러오며, Ethereum 메인 분배 지갑을 제외한 핫월렛 39곳을 감시합니다.
- **로컬 전용 파일**에는 `monitor/.env`, `monitor/labels.json`, `monitor/state.db`, 실행 로그와 내보내기 결과가 포함됩니다. 키·개인 설정·DB를 저장소에 올리지 마세요. 과거 보고서가 참조하는 대용량 조사 원장과 일부 첨부 파일은 공개본에서 제외했습니다.

## 검증과 상세 문서

```sh
python3 -B -m unittest discover -s monitor/tests -v
```

[운영 매뉴얼](monitor/README.md) · [체인별 범위](monitor/CHAINS.md) · [브리지 판정 근거](monitor/BRIDGES.md) · [조사 지침과 시드](AGENTS.md) · [선행 탐지 검증 보고서](reports/upbit_early_detection_20261230.md)

**유의 사항**　이 프로그램은 읽기 전용 온체인 관측 도구입니다. 주소의 귀속과 거래 목적에는 불확실성이 있습니다. 경보 등급은 조사 우선순위를 나타냅니다. 거래지원이나 상장을 확정하지 않으며 투자 조언을 제공하지 않습니다.
