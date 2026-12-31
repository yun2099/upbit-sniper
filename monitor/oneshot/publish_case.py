"""Validate read-only inputs, snapshot references and secret hygiene before publishing."""
from .alchemy_report import *
from ..providers import ALCHEMY_ROUTE
from ..config import ALCHEMY_KEY_ENV, load_env
from urllib.parse import quote
import hashlib
def validate_inputs():
    for line in (BASE/'inputs.sha256').read_text().splitlines():
        sig,path=line.split(None,1)
        assert hashlib.sha256((PARENT/path).read_bytes()).hexdigest()==sig
def verify_secret(files):
    load_env()
    key=os.environ.pop(ALCHEMY_KEY_ENV,'')
    if not key:raise RuntimeError('configuration required')
    needles={key.encode(),quote(key,safe='').encode(),ALCHEMY_ROUTE.encode()}
    for f in files:
        if not f.is_file() or f.suffix in ('.zip','.pyc'):continue
        with f.open('rb')as fh:
            tail=b''
            while block:=fh.read(1<<20):
                data=tail+block
                if any(x in data for x in needles):raise ValueError('credential safety check')
                tail=data[-512:]
def audit_assets():
    validate_inputs()
    stats=read('totals')
    assert all(read('end-'+stats['tag'])[c]['match']for c in CORE)
    assert all(not read('flow-'+stats['tag']+'-'+c)['issues'] for c in CORE)
    assert all(v['core']==3892 for c,v in stats['coverage'].items() if c in CHAINS[:8])
    assert stats['sum']['unmet']==0
    for c in CORE:
        for z in seq(stats['tag']):
            assert exists(z+'-rows-'+c)
            if c in INDEX:assert not read(z+'-rows-'+c+'-gaps')
    q=db.connect(OUT/'snapshot.db',initialize=False)
    assert q.execute('pragma quick_check').fetchone()[0]=='ok'
    q.close()
    for k in ['alerts','chains','ignored','bridges','paths','discovered_wallets']:
        with (EX/(k+'.csv')).open(encoding='utf-8-sig')as f:
            assert sum(1 for row in csv.DictReader(f))==len(json.loads((EX/(k+'.json')).read_text()))
    with (EX/'gas_sweeps.csv').open(encoding='utf-8-sig')as f:
        gas=list(csv.DictReader(f))
        assert len({x['gas_tx']for x in gas})==len(gas)==len({x['sweep_tx']for x in gas})
        assert len(gas)==stats['agg']['paired']+read('extensions')['matched']
        assert all(x['proof']=='ok' and x['category']=='기지원' for x in gas)
    assert stats['sum']['unlisted_in']==stats['sum']['unlisted_sender']==stats['sum']['unlisted']
    assert stats['sum']['positive_missing']==0
    assert stats['sum']['positive_rechecked']==stats['sum']['positive']
    assert all(not d.get('errors') for d in [read('feeds-final')])
    assert not read('sol-full')['issues']
    assert stats['audit']['methods']['alchemy_getTokenBalances']==11+sum(v['pages'] for v in stats['coverage'].values())
    assert all(status==200 and err=='ok' for ts,c,m,status,err in map(json.loads,(OUT/'token-http.jsonl').open()) if m=='alchemy_getTokenBalances')
    with (EX/'event_seeds.csv').open(encoding='utf-8-sig')as f:
        seed=list(csv.DictReader(f))
        assert all(r['first_in_kst']!=NA for r in seed)
    with (EX/'http_audit.csv').open(encoding='utf-8-sig')as f:assert sum(int(x['requests'])for x in csv.DictReader(f))==stats['audit']['total']['requests']
    verify_secret(OUT.rglob('*'))
    print('Input checksums, case integrity, matrix, CSV and secret checks passed',flush=True)
def publish():
    (OUT/'report.md').write_text(report())
    audit_assets()
    exports=ROOT/'exports'
    dest=OUT/'previous_exports'
    if not dest.exists():shutil.copytree(exports,dest)
    for f in EX.iterdir():
        if not f.is_file():continue
        x=exports/(f.name+'.new')
        shutil.copyfile(f,x)
        x.replace(exports/f.name)
    shutil.copyfile(OUT/'report.md',REPORT.with_suffix('.md'))
    shutil.copyfile(EX/'index.html',REPORT.with_suffix('.html'))
    with zipfile.ZipFile(REPORT.with_suffix('.zip'),'w',zipfile.ZIP_DEFLATED,compresslevel=6)as z:
        for t in ('md','html'):
            f=REPORT.with_suffix('.'+t)
            z.write(f,'reports/'+f.name)
        for f in sorted(EX.glob('*.csv')):z.write(f,'monitor/exports/'+f.name)
        for t in ['probe','totals','inventory-totals','native-stats','flow-stats','extensions','lista-follow','end-'+read('totals')['tag']]:
            f=OUT/(t+'.json');z.write(f,'audit/'+f.name)
        for f in [BASE/'inputs.sha256',OUT/'tests-final.log',OUT/'ui-final.log']:
            if f.exists():z.write(f,'audit/'+f.name)
    with zipfile.ZipFile(REPORT.with_suffix('.zip'))as z:assert z.testzip()==None
    assert REPORT.with_suffix('.html').read_bytes()==(exports/'index.html').read_bytes()
    print('Published',REPORT.name,flush=True)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='prepare':
        summarize(sys.argv[2],sys.argv[3])
        (OUT/'report.md').write_text(report())
    if mode=='publish':publish()
    if mode=='security':
        validate_inputs()
        verify_secret(OUT.rglob('*'))
        print('Protected files intact and no key or keyed endpoints in investigation data')
