"""Assemble the 2026-12-30 T3/ATA acceptance run from local checkpoints only."""
from collections import Counter
import csv
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
from urllib.parse import quote, quote_plus
from zipfile import ZipFile, ZIP_DEFLATED

from .. import db
from ..providers import ALCHEMY_ROUTE
from ..config import ALCHEMY_KEY_ENV, ROOT, PARENT, NA, kst, load_env

RUN=ROOT/'runs'/'early_detection'
OUT=ROOT/'exports'
STEM=PARENT/'reports'/'upbit_early_detection_20261230'
TABLES=['alerts','bridges','chains','discovered_wallets','ignored','paths','wallets',
        'reverse_scan','reverse_watch','solana_ata']
CHAINS={'arb':'Arbitrum','base':'Base','eth':'Ethereum','bsc':'BSC','op':'Optimism','pol':'Polygon'}

def require(value,label):
    if not value:
        raise RuntimeError(label)

def read_only(file):
    conn=sqlite3.connect(file.resolve().as_uri()+'?mode=ro',uri=True)
    conn.row_factory=sqlite3.Row
    return conn

def patterns():
    load_env()
    secrets=set()
    for line in (ROOT/'.env').read_text(encoding='utf-8-sig').splitlines():
        k,sep,v=line.partition('=')
        k=k.strip()
        if not sep or k.startswith('#') or not re.search(r'KEY|TOKEN|HOOK|PASSWORD|SECRET|CHAT_ID|RPC_URL',k):
            continue
        for val in (v.strip().strip("\"'"),os.getenv(k,'')):
            if val:
                secrets.update([val,quote(val,safe=''),quote_plus(val),val.replace('/','\\/')])
    require(secrets and os.getenv(ALCHEMY_KEY_ENV),'검증용 설정 미확인')
    return {s.encode() for s in secrets}|{ALCHEMY_ROUTE.encode(),ALCHEMY_ROUTE.replace('/',r'\/').encode()}

def audit(files):
    forbidden=patterns()
    overlap=max(map(len,forbidden))
    def check(stream):
        last=b''
        while part:=stream.read(4*1024*1024):
            chunk=last+part
            require(not any(value in chunk for value in forbidden),'보안 검사 실패')
            last=chunk[-overlap:]
    for file in files:
        if file.suffix=='.zip':
            with ZipFile(file) as bundle:
                require(bundle.testzip() is None,'압축 파일 무결성 실패')
                for name in bundle.namelist():
                    with bundle.open(name) as stream:
                        check(stream)
        else:
            with file.open('rb') as stream:
                check(stream)
    return len(files)

def verify():
    checks=(ROOT/'runs'/'20261230'/'inputs.sha256').read_text().splitlines()
    require(len(checks)==4,'입력 목록 길이')
    for line in checks:
        digest,path=line.split(maxsplit=1)
        require(sha256((PARENT/path).read_bytes()).hexdigest()==digest,'입력 파일 변경')
    conn=read_only(ROOT/'state.db')
    before=read_only(RUN/'before.db')
    require(conn.execute('pragma quick_check').fetchone()[0]=='ok','SQLite 검사')
    def cursor(q):
        return dict(q.execute('select chain,cursor from chains'))
    require(cursor(before)==cursor(conn),'일반 커서 변경')
    require([tuple(x) for x in before.execute('select * from delivery')]==
            [tuple(x) for x in conn.execute('select * from delivery')],'발송 대기열 변경')
    require(conn.execute("select count(*) from reverse_runs").fetchone()[0]==1,'조사 개수 불일치')
    checks=(RUN/'tests.log').read_text()
    count=int(re.search(r'Ran (\d+) tests',checks)[1])
    require(checks.rstrip().endswith('OK') and count>=95,'테스트 통과 확인')
    ui=(RUN/'ui.log').read_text()
    require('PASS T3' in ui and 'PASS offline, mobile' in ui,'HTML 검사 실패')
    for tab in TABLES:
        data=json.loads((OUT/(tab+'.json')).read_text())
        with (OUT/(tab+'.csv')).open(encoding='utf-8-sig',newline='') as f:
            require(sum(1 for _ in csv.DictReader(f))==len(data),'CSV/JSON 행 수 차이')
    previous=before.execute("select count(*) from alerts where grade!='IGNORED'").fetchone()[0]
    before.close()
    return conn,count,previous

def generate():
    conn,tests,previous=verify()
    run=conn.execute('select * from reverse_runs where id=1').fetchone()
    plan=json.loads(run['plan'])
    vals=Counter(json.loads(run['stats']))
    sample=db.get(conn,'ata_check')
    a=Counter(sample['counts'])
    tokens=conn.execute('select * from reverse_items where run=1 order by rank').fetchall()
    require(run['status']=='done' and len(tokens)==100 and all(x['status']=='done' for x in tokens),
            '진행 중인 구간 있음')
    require(not conn.execute("select 1 from reverse_pages where run=1").fetchone(),'남은 스테이징 구간')
    export=json.loads((OUT/'reverse_scan.json').read_text())
    require(len(export)==len(tokens) and all(x['status']=='done' for x in export),'최신 파일 내보내기 필요')
    require(vals['cu']==vals['alchemy']*120<=100000,'CU 집계')
    require(vals['requests']==sum(vals[k] for k in ('rpc','sqd','alchemy','feed','dex')),'조회 수 집계')
    for x in tokens:
        win=plan['windows'][x['chain']]
        require(sum(json.loads(x['info'])['sources'].values())==win['hi']-win['lo']+1,'검사 구간 공백')
    notes=Counter()
    for x in tokens:
        notes.update(json.loads(x['note']))
    def total(field,rows=tokens):
        return sum(x[field] for x in rows)
    signals=conn.execute("select * from alerts where track='T3' and grade!='IGNORED'").fetchall()
    candidates=[x for x in signals if x['grade']!='CRITICAL']
    require(total('hits')==len(candidates),'후보 집계')
    overlap=Counter()
    for filename in ['overlap.log','overlap_range.log']:
        overlap.update(json.loads((RUN/filename).read_text().splitlines()[-1]))
    require('792 792 0 0' in (RUN/'overlap.log').read_text() and
            '5358 5358 0 0' in (RUN/'overlap_range.log').read_text(),'공급자 간 교차 확인')
    combined=vals+overlap+Counter(requests=2,sqd=2,failures=2)+Counter({'529':2})
    levels=Counter(x['grade'] for x in signals)
    reject=plan['rejected']
    lines=[]
    add=lines.append
    add('# 업비트 선행 탐지 검증 결과')
    add(f"\n**2026년 12월 30일 · KST**　역방향 기준 {kst(run['started'])}　|　완료 {kst(run['updated'])}\n")
    add('## 핵심 결과\n')
    add(f"- **T3 신규 후보 {total('hits'):,}건**. 계약 {len(tokens)}개에서 양수 전송 로그 {total('logs'):,}건을 검사했다. "
        f"1~1,000개 테스트 수량에 해당한 전송은 {total('tests'):,}건, 정수 합계와 본물량 시세 기준을 만족한 조합은 {total('pairs'):,}건이다. "
        f"신규 등록과 승격을 합한 경보는 WATCH {levels['WATCH']}건, HIGH {levels['HIGH']}건, CRITICAL {levels['CRITICAL']}건이다.")
    add(f"- **Solana 시드 {sample['seeds']}곳, 확정 거래 {sample['transactions']}건**. 제3자 신규 강제 개설 {a['third_party_new']}건, "
        f"운영 주소 직접 서명 신규 미상장 민트 계정 {a['direct']}건, 소액 SOL 수신 후 계정 개설과 토큰 이동 {a['funded']+a['funded_later']}건이다.")
    add(f"- 대시보드의 기존 유효 경보 {previous}건은 이번 신규 판정에서 뺐다. 주소와의 거래 연결만으로 소유권이나 상장 계획을 확정할 수 없다.\n")
    add('## T3 · 기준 시점 직전 24시간\n')
    add(f"{kst(run['started']-run['hours']*3600)}부터 {kst(run['started'])}까지의 거래를 조회했다. Binance Alpha와 수동 목록에서 상장·거래 종료·공식 배포·래핑·오프라인 등 제외 기준을 적용해 {plan['considered']}개를 남겼다. "
        f"가격·유동성·24시간 거래량의 양수 조건 미충족 {reject.get('no_quote',0)}개, 기호·공급량 등 계약 대조 탈락 {reject.get('contract',0)}개, "
        f"Alpha와 온체인 명칭 충돌 {reject.get('identity',0)}개를 제외했다. {plan['eligible']}개 중 유동성 × 24시간 거래량 상위 {len(tokens)}개를 선정했다.\n")
    add('| 체인 | 기준 블록 구간 | 검사 계약 | 양수 전송 | 소액 전송 | 정수 쌍 | 등록 |')
    add('|---|---|---:|---:|---:|---:|---:|')
    for c,name in CHAINS.items():
        jobs=[x for x in tokens if x['chain']==c]
        w=plan['windows'].get(c)
        area=f"{w['lo']:,}~{w['hi']:,}" if w else '선정 계약 없음'
        add('| '+name+' | '+area+' | '+str(len(jobs))+' | '+' | '.join(f'{total(k,jobs):,}' for k in ('logs','tests','pairs','hits'))+' |')
    add(f"| **합계** | | **{len(tokens)}** | **{total('logs'):,}** | **{total('tests'):,}** | **{total('pairs'):,}** | **{total('hits'):,}** |")
    add('\n각 계약의 연속 블록 구간을 확인했다. Ethereum은 '+kst(plan['windows']['eth']['ts'])+'에 생성된 블록까지 조회했다. '
        'Optimism과 Polygon은 선정 계약이 없어 전송 이력을 조회하지 않았다. 시간창 밖 30일 캐시는 첫 실행이므로 비어 있었다. '
        '수량이 작은 전송에는 일반 거래가 섞여 있다. 같은 송신자 또는 등록 배포 그룹과 같은 수신자, 서로 다른 거래, 선행 순서, 본물량 3만 달러 이상, 합계 1만의 양의 배수를 모두 요구했다.\n')
    add('### 정수 조합 판정\n')
    if notes:
        add(' · '.join(f'{k} {v}건' for k,v in notes.items())+'\n')
    if not candidates:
        add('신규 감시 등록은 0건이다. '+('정수 조합이 없어 영수증·블록 전후 잔액·신규 EOA·배포자 검증 단계에 들어간 주소도 0곳이다.' if not total('pairs') else '모든 조합이 후속 검증에서 제외됐다.'))
    else:
        add('| 등급 | 체인·기호 | 계약 | 수신자 | 테스트 + 본물량 | 근거 |')
        add('|---|---|---|---|---|---|')
        for x in candidates:
            e=json.loads(x['detail'])
            add(f"| {x['grade']} | {x['chain']} {x['symbol']} | {x['token']} | {x['wallet']} | {e['test']} + {e['bulk']} | {e['sender_basis']} |")
            add(f"\n{kst(e['test_ts'])} 테스트 {e['test_tx']} · {kst(e['ts'])} 본물량 {e['tx']} · 총액 {x['krw']}원\n")
    add('\n## Solana · 수수료 지불자 및 렌트 출처\n')
    add(f"{kst(sample['start'])}부터 {kst(sample['end'])}까지 확정 슬롯 {sample['slot']:,}을 기준으로 점검했다. "
        f"각 주소의 최근 최대 {sample['limit']}개 확정 서명 중 성공한 거래를 중복 제거했다. 미확인 {len(sample['issues'])}건, "
        f"신규 소액 SOL 수신자 {sample['recipients']}곳, Alpha Solana 대조 {sample['alpha']}종, KRW-USDT {float(sample['rate']):,g}원이다.\n")
    add('| 운영 시드 | 응답 서명 | 성공 | 표본의 첫 거래 | 마지막 거래 |')
    add('|---|---:|---:|---|---|')
    for item in sample['addresses']:
        add(f"| {item['address']} | {item['signatures']} | {item['successful']} | {kst(item['start']) if item['start'] else NA} | {kst(item['end']) if item['end'] else NA} |")
    for e in sample['mint_events']:
        if e.get('existing'):
            add(f"\n**기존 {e['asset']} 계정 재요청 1건**을 IGNORED로 분리했다. {kst(e['ts'])}에 [거래 내역](https://solscan.io/tx/{e['tx']})에서 "
                f"소유자는 `{e['owner']}`, 수수료 지불자와 렌트 출처로 지정된 주소는 `{e['feePayer']}`였다. "
                f"`{e['account']}`가 실행 전 토큰 잔액 목록에 이미 있었다. 제3자의 `createIdempotent` 요청이지만 신규 스팸 개설로 세지 않았다.\n")
    add('표본은 주소별로 조회된 최근 이력에 한정된다. 신규 ATA가 없었으므로 두 양성 시나리오와 제3자 강제 생성 차단은 모의 확정 거래에서 검증했다. 실측만으로 스팸 차단율을 산출할 수 없다.\n')
    add('## 재현 테스트에서 확인한 동작\n')
    add('| 검증 사례 | 확인 결과 |')
    add('|---|---|')
    add('| LIT 10 + 79,990 및 OPG 100 + 1,199,900 | 각각 80,000개와 1,200,000개를 정수 조합으로 탐지 |')
    add('| 수신자와 블록 잔액 | nonce 6 이상·컨트랙트·가짜 전송 제외 |')
    add('| 후속 가스비 및 집금 | 시간 순서에 맞는 지급이나 본인 발신 동일 토큰 집금 시 CRITICAL로 1회 승격 |')
    add('| 제한 응답과 재개 | Retry-After 및 단계별 대기, 한도 초과 직전 저장, 완료 계약 생략 |')
    add('| 직접 서명 및 제3자 개설 | SPL Token과 Token-2022 직접 서명 탐지, 제3자 부담 및 동반 입금 중복 경보 차단 |')
    add('| 소액 SOL 수령 | 본인 서명과 같은 토큰 계정의 수령·후속 이동이 확인되면 HIGH |\n')
    add('## 조회 감사\n')
    add('| 집계 | 요청 | SQD | 공개 EVM RPC | Alchemy | 실패 응답·오류 | 429 | 403 | 529 | 추정 Alchemy CU |')
    add('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for title,s in [('T3 본 검사와 재개 누적',vals),('공급자 표본 대조',overlap),('SQD 사전 점검',Counter(requests=2,sqd=2,failures=2)+Counter({'529':2})),('T3 및 부대 점검 합계',combined)]:
        add('| '+title+' | '+' | '.join(f'{s[k]:,}' for k in ('requests','sqd','rpc','alchemy','failures','429','403','529','cu'))+' |')
    statuses=sample['http_status']
    add(f"| Solana 별도 점검 | {sample['requests']} | 0 | 0 | 0 | {sample['failed']} | {statuses.get('429',0)} | {statuses.get('403',0)} | {statuses.get('529',0)} | 0 |")
    add(f"\n- T3 본 검사에는 기준 목록 {vals['feed']}회, DEX {vals['dex']}회도 포함했다. 실패에는 재시도 전 응답과 RPC 오류가 포함된다. 429는 HTTP 및 RPC 제한 분류 합계다. "
        f"Alchemy는 [Transfers API 요청당 120 CU](https://www.alchemy.com/docs/data/transfers-api/transfers-endpoints/alchemy-get-asset-transfers)로 계산했다. 실제 청구 내역은 미확인이다.")
    add('- BSC에서 Alchemy와 공개 RPC를 같은 구간에서 대조했다. Tatum 100블록 792건, NodeFlare와 NOWNodes 각각 750블록 5,358건 모두 거래 해시·로그 순번·계약·송수신자·원시 수량이 일치했다. 구간이 겹치므로 표본 전송을 본 검사 수량에 더하지 않았다. 스캐너 내부 NOWNodes 대조 요청은 본 검사에 포함했다.')
    bsc={json.dumps(json.loads(x['info'])['sources'],sort_keys=True) for x in tokens if x['chain']=='bsc'}
    require(len(bsc)==1,'BSC 계약별 적용 범위 불일치')
    areas=Counter(json.loads(bsc.pop()))
    require(sum(v for k,v in vals.items() if k.startswith('blocks_'))==areas['rpc'],'공개 RPC 블록 대조')
    add(f"- BSC 계약당 {sum(areas.values()):,}블록 중 SQD {areas['sqd']:,}블록, 공개 RPC {areas['rpc']:,}블록, Alchemy {areas['alchemy']:,}블록을 사용했다. SQD가 529를 반환한 구간은 대체 경로로 조회했다. "
        f"Alchemy에서 분류된 429는 {vals['alchemy_429']}건, 403은 {vals['alchemy_403']}건이다.")
    add('- 단일 직렬 워커로 요청 간 1.25~1.50초를 두고 제한 응답 시 대기했다. 조사 번호와 기준 블록을 유지하고 완료된 계약과 연속 구간을 재사용했다. 시세는 조회 시점의 스냅샷이다. 동명 종료 기호, 미지원 DEX, 명칭 불일치, 선정 순위 밖 계약은 후보에서 누락될 수 있다.')
    add(f"- 단위·통합 테스트 **{tests}개 통과**. 기존 75개와 신규 {tests-75}개를 포함한다. 오프라인 HTML의 T3·Solana ATA 필터, 검색, 상세 보기와 모바일 폭을 검증했다. "
        "일반 블록 커서와 전송 대기열은 변경되지 않았다. 원본 네 파일의 SHA-256이 일치했고 DB·로그·산출물에서 설정된 비밀값과 키 포함 Alchemy 경로는 검출되지 않았다.\n")
    add('## 파일 안내\n')
    add('동봉한 HTML은 단독으로 열 수 있다. 계약별 원시 집계는 reverse_scan, 누적 감시와 승격은 reverse_watch, 계정 개설 판정은 solana_ata의 CSV 또는 JSON에서 확인할 수 있다. 표의 모든 시각은 KST다.')
    conn.close()
    return '\n'.join(lines)+'\n'

def main():
    os.umask(0o077)
    files=[p for p in (list(ROOT.glob('state.db*'))+list(ROOT.glob('*.log'))+
           list(OUT.glob('*'))+list(RUN.rglob('*'))) if p.is_file()]
    audit(files)
    text=generate()
    dest=STEM.with_suffix('.md')
    html=STEM.with_suffix('.html')
    bundle=STEM.with_suffix('.zip')
    dest.write_text(text,encoding='utf-8')
    html.write_bytes((OUT/'index.html').read_bytes())
    audit([dest,html])
    with ZipFile(bundle,'w',ZIP_DEFLATED,compresslevel=6) as zipfile:
        zipfile.write(dest,dest.name)
        zipfile.write(html,html.name)
        for tab in TABLES:
            for suffix in ['.csv','.json']:
                item=OUT/(tab+suffix)
                zipfile.write(item,'exports/'+item.name)
        zipfile.write(OUT/'summary.json','exports/summary.json')
    count=audit([*files,dest,html,bundle])
    print('검증 완료 · 보안 검사 파일',count,'개 · 원본 4개 동일 · SQLite OK · CSV/JSON 일치')

if __name__=='__main__':
    main()
