"""CLI. All paths are anchored to the package, including when launched by launchd."""
import argparse
import os
import re
from contextlib import closing
from . import db, runner
from .chains import EVM
from .config import load_env, setting, EVM_ADDR, ROOT, CORE, canon


def resolve(s):
    short=s.lower()
    if short in runner.NET or short=='evm':
        return short
    matches=[c for c,n in runner.NET.items() if n==s.upper() or n.lower()==short]
    if matches:
        return matches[0]
    raise ValueError('등록되지 않은 체인 '+s)


def main():
    os.umask(0o077)
    load_env()
    p=argparse.ArgumentParser(description='업비트 공개 온체인 모니터')
    modes=p.add_mutually_exclusive_group(required=True)
    for name in ('once','daemon','dashboard','export','status','reverse-scan','ata-check','intel-scan'):
        modes.add_argument('--'+name,action='store_true')
    modes.add_argument('--add-safe',nargs=3,metavar=('CHAIN','SYMBOL','ADDRESS'))
    p.add_argument('--modules',help='--intel-scan 전용. circulation,governance,exchanges')
    p.add_argument('--hours',type=int,help='역방향 조회 시간창, 기본 24시간')
    p.add_argument('--max-tokens',type=int)
    p.add_argument('--resume',action='store_true')
    p.add_argument('--signatures',type=int,help='--ata-check 지갑별 최근 확정 서명 수')
    modes.add_argument('--add-seed',nargs=3,metavar=('CHAIN','ROLE','ADDRESS'))
    p.add_argument('--snapshot',help='1회 조사 결과 YYYYMMDD 또는 YYYYMMDD_alchemy · --export 전용')
    p.add_argument('--port',type=int,default=8080)
    p.add_argument('--chains',help='쉼표 구분. 예: eth,base,bsc,solana')
    p.add_argument('--from-latest',action='store_true',
                   help='--once/--daemon 시작 시 최신 확정 블록 기준으로 --initial-blocks 범위 이전의 미처리 구간을 건너뜀')
    p.add_argument('--initial-blocks',type=int,default=setting('INITIAL_BLOCKS',1))
    p.add_argument('--max-blocks',type=int,default=setting('MAX_BLOCKS',32,1,4096))
    args=p.parse_args()
    if args.from_latest and not (args.once or args.daemon):
        p.error('--from-latest는 --once 또는 --daemon 전용')
    if args.modules is not None and not args.intel_scan:
        p.error('--modules는 --intel-scan 전용')
    if args.intel_scan:
        from .intel import MODULES
        modules=tuple(dict.fromkeys(x.strip() for x in args.modules.split(','))) if args.modules is not None else MODULES
        if not set(modules)<=set(MODULES):
            p.error('--modules 목록 확인 필요')
    if not args.reverse_scan and (args.hours is not None or args.max_tokens is not None or args.resume):
        p.error('--hours, --max-tokens, --resume은 --reverse-scan 전용')
    if args.signatures is not None and (not args.ata_check or not 1<=args.signatures<=1000):
        p.error('--signatures는 --ata-check 전용, 1~1000')
    if ((args.hours is not None and not 1<=args.hours<=720)
        or (args.max_tokens is not None and not 1<=args.max_tokens<=2000)):
        p.error('조회 시간 1~720, 토큰 1~2000')
    if args.initial_blocks<1 or not 1<=args.max_blocks<=4096 or not 1<=args.port<=65535:
        p.error('블록 수 또는 포트 범위 확인 필요')
    if args.snapshot:
        if not args.export or not re.fullmatch(r'[0-9]{8}(?:_alchemy)?',args.snapshot):
            p.error('--snapshot은 --export와 YYYYMMDD 또는 YYYYMMDD_alchemy 형식으로 사용')
        from . import dashboard
        path=ROOT/'runs'/args.snapshot/'snapshot.db'
        print(dashboard.export(path,ROOT/'exports'))
        return 0
    path=ROOT/'state.db'
    with closing(db.connect(path)) as conn:
        seeds=db.bootstrap(conn)
        print('시드',seeds,'ETH 메인 제외 핫월렛',conn.execute("""SELECT COUNT(*) FROM wallets
               WHERE chain='eth' AND role='hot' AND address NOT IN
               (SELECT address FROM wallets WHERE chain='eth' AND role='main')""").fetchone()[0],flush=True)
        if args.add_safe:
            from .intel_governance import add_safe
            chain,symbol,address=args.add_safe
            try:
                added=add_safe(conn,resolve(chain),symbol,address)
            except ValueError:
                p.error('지원 체인, 심볼 또는 Safe 주소 형식 확인 필요')
            print('Safe 등록' if added else '이미 감시 중인 Safe')
            return 0
        if args.reverse_scan or args.ata_check or args.intel_scan:
            import fcntl
            mode='reverse' if args.reverse_scan else 'intel' if args.intel_scan else 'ata'
            with (ROOT/(mode+'.lock')).open('a') as lock:
                try:
                    fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
                except BlockingIOError:
                    p.error('동일한 수동 조사가 실행 중입니다.')
                try:
                    if args.intel_scan:
                        from .intel import execute
                        return execute(conn,modules)
                    if args.reverse_scan:
                        from .reverse import execute
                        return execute(conn,args.hours,args.max_tokens,args.resume)
                    from .ata_check import check
                    return check(conn,args.signatures or 20)
                except Exception as exc:
                    print('수동 조사 실패 ·',type(exc).__name__,flush=True)
                    return 2
        if args.add_seed:
            chain,role,a=args.add_seed
            try:
                c=resolve(chain)
            except ValueError as exc:
                p.error(str(exc))
            if role not in ('event','deposit','hot','main','cold','gas','recovery','observe','collector','bithumb_event','bithumb_funder'):
                p.error('role = event, deposit, hot, main, cold, gas, recovery, observe, collector, bithumb_event, bithumb_funder')
            if role.startswith('bithumb_') and c not in EVM and c!='evm':
                p.error('빗썸 역할은 EVM 체인 전용')
            if c in EVM or c=='evm':
                if not EVM_ADDR.fullmatch(a):
                    p.error('EVM 주소 형식 확인 필요')
            elif not re.fullmatch(r'[a-zA-Z0-9:._-]{10,150}',a):
                p.error('주소 형식 확인 필요')
            if conn.execute('SELECT 1 FROM seeds WHERE role=? AND address=? AND chain IN (?,?)',
                            (role,canon(a),c,'evm' if c in EVM else c)).fetchone():
                print('이미 감시 중인 시드',c,role,canon(a))
                return 0
            with conn:
                db.seed(conn,c,role,a,'사용자 추가')
            print('시드 등록',c,role,canon(a))
            return 0
        if args.dashboard or args.export:
            from . import dashboard
            if args.export:
                print(dashboard.export(path,ROOT/'exports'))
            else:
                dashboard.serve(path,args.port)
            return 0
        if args.status:
            for table in ['chains','wallets','paths','alerts','bridges','pending','delivery']:
                print(table,conn.execute('SELECT COUNT(*) FROM '+table).fetchone()[0])
            for r in conn.execute('SELECT * FROM chains ORDER BY chain'):
                print(r['chain'],r['status'],r['head'],r['cursor'],r['error'])
            return 0
        try:
            chains=list(dict.fromkeys(resolve(c.strip()) for c in args.chains.split(','))) if args.chains else list(
                dict.fromkeys(CORE+runner.NATIVE+tuple(runner.NET)))
        except ValueError as exc:
            p.error(str(exc))
        if 'evm' in chains:
            p.error('evm은 공통 시드용입니다. 개별 체인을 선택하세요.')
        import fcntl
        with (ROOT/'scanner.lock').open('a') as lock:
            try:
                fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:
                p.error('동일한 DB로 스캐너가 이미 실행 중입니다.')
            return (runner.once if args.once else runner.daemon)(
                path,conn,chains,args.initial_blocks,args.max_blocks,from_latest=args.from_latest)


if __name__=='__main__':
    raise SystemExit(main())
