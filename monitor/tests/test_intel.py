"""Offline public fixtures. No third-party credentials, services or real wallet data."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from monitor import dashboard, db, intel, markets, reverse_sources
from monitor import intel_exchanges as ex, intel_governance as gov, intel_circulation as cir
from monitor.config import now, pack, ZERO
from monitor.intel_http import HTTP, Result, LIMITED, delay, domain, public_address
from monitor.intel_store import Store, priority, publish
from monitor.verify import word

SAFE='0x'+'3'*40
TOKEN='0x'+'1'*40
OTHER='0x'+'4'*40
DEST='0x'+'2'*40
TRANSFER='0xa9059cbb'+DEST[2:].zfill(64)+word(20000*10**6)
APPROVE='0x095ea7b3'+DEST[2:].zfill(64)+word(2**256-1)
HASH='0x'+'a'*64
PROJECT='TESTABC'


def multi(*calls):
    raw=''.join('00'+TOKEN[2:]+word(0)+word(len(call[2:])//2)+call[2:] for call in calls)
    return '0x8d80ff0a'+word(32)+word(len(raw)//2)+raw.ljust(64*((len(raw)+63)//64),'0')


def response(value):
    return Result(200,pack(value).encode(),'')


class MockHTTP:
    gh=''
    stop={}
    audit=()
    def __init__(self,*values):
        self.values=iter(values)
    def fetch(self,*a,**kw):
        return next(self.values)
    def stats(self):
        return HTTP().stats()


class Fixture(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        self.c=db.connect(self.root/'db')
        self.addCleanup(self.c.close)
        self.m=markets.Markets(self.c)
        self.m.ready=True
        self.m.markets={'BTC','ETH','LDO'}
        self.m.terms={}
        self.m.custom={}
        self.store=Store(self.c,intel.MODULES)

    def event(self):
        return self.c.execute('select * from intel_signals order by id desc limit 1').fetchone()


class Transport(unittest.TestCase):
    def test_https_only_no_private_targets(self):
        for u in ('https://127.0.0.1','http://some.project','https://demo@public.example',
                  'https://evil.xyz:443','https://test.local','https://[::1]'):
            self.assertFalse(domain(u))
        with patch('socket.getaddrinfo',return_value=[(2,1,0,'',('192.168.10.4',443))]):
            with self.assertRaises(ValueError):
                public_address('safe.example')
    def test_no_bypass_forbidden(self):
        http=HTTP()
        with patch.object(http,'_send',return_value=(403,b'not public',{})) as sender:
            for _ in range(2):
                r=http.fetch('test','https://foo.example/status')
                self.assertEqual(r.note,LIMITED)
                self.assertFalse(r.body)
            self.assertEqual(sender.call_count,1)
            self.assertEqual(http.stats()['forbidden'],1)
    def test_backoff_and_after(self):
        h=HTTP()
        with patch.object(h,'_send',side_effect=[(429,b'',{'retry-after':'8'}),(503,b'',{}),(200,b'[]',{})]),patch('time.sleep') as wait:
            self.assertEqual(h.fetch('test','https://foo.example').json(),[])
            self.assertGreater(wait.call_args_list[1].args[0],7)
            self.assertGreater(wait.call_args_list[2].args[0],3)
            self.assertEqual(h.stats()['throttled'],1)
        self.assertEqual(delay('bad',2),8)
    def test_long_limit_no_early_retry(self):
        h=HTTP()
        with patch.object(h,'_send',return_value=(429,b'',{'retry-after':'600'})) as sender:
            for _ in range(2):
                self.assertEqual(h.fetch('sample','https://foo.example').note,LIMITED)
            self.assertEqual(sender.call_count,1)
    def test_redirect_does_not_forward_token(self):
        h=HTTP()
        with patch.object(h,'_send',return_value=(302,b'',{'location':'https://other.example'})) as s:
            self.assertEqual(h.fetch('github','https://api.github.com/repos/a/b').code,302)
            self.assertEqual(s.call_count,1)
    def test_soft_challenge(self):
        h=HTTP()
        with patch.object(h,'_send',return_value=(200,b'<title>Just a moment...</title>',{})):
            self.assertEqual(h.fetch('test','https://a.example').note,LIMITED)
    def test_secret_not_persisted(self):
        with patch.dict('os.environ',{'GITHUB_TOKEN':'sensitive-fixture-value'}):
            c=db.connect(':memory:')
            self.addCleanup(c.close)
            st=Store(c,['governance'])
            st.event('snapshot','Snapshot','proposal',reason='sensitive-fixture-value',reference='https://x.example/?sensitive-fixture-value')
            st.snap('test','',{'bad':'sensitive-fixture-value'})
            self.assertNotIn('sensitive-fixture-value',''.join(c.iterdump()))


class Circulation(Fixture):
    def test_404_new_hash_and_soft_404(self):
        before=dict(code=404,supply=False,digest='')
        current=dict(code=200,supply=True,digest='a')
        self.assertFalse(cir.supply_diff(None,current))
        self.assertEqual(cir.supply_diff(before,current),'유통량 API 개통')
        self.assertFalse(cir.supply_diff(before,dict(current,supply=False)))
        self.assertEqual(cir.supply_diff(current,dict(current,digest='b')),'유통량 응답 변경')
        self.assertFalse(cir.supply_diff(current,current))
    def test_payload(self):
        for raw in (b'<html>200</html>',b'{"status":200}',b'{"error":"busy"}',b'{"success":true}',b'-2'):
            self.assertFalse(cir.supply_payload(raw))
        for raw in (b'{"data":{"circulatingSupply":"109.5"}}',b'102400',b'{"supply":50}'):
            self.assertTrue(cir.supply_payload(raw))
    def test_invalid_scan_preserves_previous(self):
        self.store.snap('circulation','abc',{'code':404},404,'404',True)
        self.store.finish(MockHTTP())
        b=Store(self.c,['circulation'])
        b.snap('circulation','abc',{},403,LIMITED)
        b.finish(MockHTTP())
        c=Store(self.c,['circulation'])
        self.assertEqual(c.previous('circulation','abc')[0],{'code':404})
    def test_ticker_collision(self):
        row={'names':['Unknown'],'contracts':[]}
        opts=[{'id':k,'name':k,'platforms':{'ethereum':a}} for k,a in [('a',TOKEN),('b',OTHER)]]
        cir.match(row,opts)
        self.assertNotIn('gecko',row)
        row['contracts']=[('eth',TOKEN)]
        cir.match(row,opts)
        self.assertEqual(row['gecko'],'a')
    def test_public_profile_without_price_noise(self):
        rows=[dict(symbol=PROJECT)]
        cir.profiles(self.store,MockHTTP(Result(404,b'','HTTP 404')),rows)
        self.store.finish(MockHTTP())
        for n in range(2):
            s=Store(self.c,['circulation'])
            page=f'<title>공식 ({PROJECT}) | 쟁글</title> 프로필 {n}'
            cir.profiles(s,MockHTTP(Result(200,page.encode(),'')),rows)
            s.finish(MockHTTP())
        self.assertEqual(self.event()['kind'],'프로필 신규')
        self.assertEqual(self.c.execute('select count(*) from intel_signals').fetchone()[0],1)
    def test_keyword_boundaries(self):
        for msg in ['docs/ko/README.md','whitepaper','circulating','업비트','Korean','DAXA']:
            self.assertTrue(cir.WORDS.search(msg))
        self.assertFalse(cir.WORDS.search('kotlin bugfix'))


class Governance(Fixture):
    def test_snapshot_excludes_listed_and_retains_state(self):
        x={'id':HASH,'title':'Korean exchange listing','created':now(),'body':'Upbit liquidity loan',
           'state':'active','space':{'id':'test.eth','symbol':PROJECT,'verified':True}}
        self.assertIsNone(gov.proposal(x,{PROJECT},{}))
        self.assertIsNone(gov.proposal(dict(x,title='tax',body=''),{'ETH'},{}))
        y=gov.proposal(x,{'ETH'},{'test.eth':PROJECT})
        self.assertEqual((y['grade'],y['status'],y['score']),('HIGH','active',25))
        self.assertTrue(y['reference'].endswith(HASH))
        self.assertEqual(gov.proposal(x,set(),{})['grade'],'INFO')
    def test_graphql_shape_and_window(self):
        x={'id':HASH,'title':'Korea','created':self.store.started,'state':'closed','space':{'id':'abc.eth','symbol':PROJECT,'verified':True}}
        gov.proposals(self.store,MockHTTP(response({'data':{'proposals':[x,dict(x,id='a'*64,created=2)]}})),self.m,{})
        self.assertEqual(self.event()['status'],'closed')
        self.assertEqual(self.store.stats['proposals']['examined'],1)
    def test_transfer_approve_and_multisend(self):
        self.assertEqual(gov.decode(TOKEN,TRANSFER)[0]['recipient'],DEST)
        self.assertEqual(gov.decode(TOKEN,APPROVE)[0]['kind'],'approve')
        self.assertEqual(gov.decode(TOKEN,TRANSFER,1),[])
        nested=gov.decode(OTHER,multi(TRANSFER,APPROVE),1)
        self.assertEqual([x['kind'] for x in nested],['transfer','approve'])
        self.assertEqual(nested[0]['raw'],str(20000*10**6))
        self.assertEqual(nested[0]['depth'],1)
        self.assertEqual(gov.decode(OTHER,multi(TRANSFER,APPROVE)[:-2]),[])
    def test_malformed_does_not_emit(self):
        for raw in ['0x','0x03ff',TRANSFER[:-1],TRANSFER+'ab','no',None,'0xa9059cbb'+'f'*128]:
            self.assertEqual(gov.decode(TOKEN,raw),[])
    def test_executed_nonce_and_cancelled_excluded(self):
        x=dict(safe=SAFE,safeTxHash=HASH,to=TOKEN,data=TRANSFER,nonce='13',isExecuted=False)
        rows=[x,x,dict(x,isExecuted=True),dict(x,nonce=9),dict(x,transactionHash='x')]
        self.assertEqual(len(gov.parse_queue(rows,SAFE,13)),1)
        self.assertFalse(gov.parse_queue(rows,SAFE,14))
    def test_large_uses_raw_units(self):
        self.assertEqual(gov.large(20000*10**18,18,10**27),(True,True))
        self.assertEqual(gov.large(20000*10**18+1,18,10**32),(False,False))
        self.assertEqual(gov.large(2**256-1,18,10**27),(False,False))
    def test_safe_pending_vs_approval_and_control(self):
        x=dict(safe=SAFE,safeTxHash=HASH,to=OTHER,data=multi(TRANSFER,APPROVE),operation=1,
               nonce=7,isExecuted=False,trusted=True,confirmations=[{}])
        h=MockHTTP(response(dict(address=SAFE,nonce='7')),response(dict(results=[x])),
                   response(dict(results=[dict(x,isExecuted=True)])))
        md={TOKEN:dict(asset=PROJECT,name='Project',decimals=6,supply_raw='1000000000000',balances={SAFE:'100000000000'})}
        with patch.object(gov,'evidence',return_value=(100,md)),patch.object(gov,'quote',return_value={'price':'1','liquidity':100000,'volume':10000}):
            out=gov.check_safe(self.store,h,self.m,dict(address=SAFE,chain='eth',symbol=PROJECT))
        self.assertEqual((out['pending'],out['decoded'],out['control']),(1,2,2))
        self.assertEqual([r[0] for r in self.c.execute('select grade from intel_signals order by id')],['HIGH','INFO'])
    def test_safe_idempotent(self):
        self.assertTrue(gov.add_safe(self.c,'eth',PROJECT,SAFE))
        self.assertFalse(gov.add_safe(self.c,'eth',PROJECT,SAFE))
        for c,a in [('xrp',SAFE),('eth',ZERO),('eth','bad')]:
            with self.assertRaises(ValueError):
                gov.add_safe(self.c,c,PROJECT,a)


class Exchanges(Fixture):
    def test_foreign_priority_has_independent_cutoff_and_exported_status(self):
        self.m.set_upbit_markets(['KRW-ETH','USDT-REZ','BTC-XAN'])
        candidates=[('REZ',TOKEN,81),('XAN',OTHER,79),(PROJECT,SAFE,55)]
        rows=[dict(symbol=s,chain='eth',token=t,name=s,base_score=n,venues=['alpha'],
                   status='미상장' if s==PROJECT else '외화 전용') for s,t,n in candidates]
        md={t:dict(asset=s,decimals=18,name=s,supply_raw='100000') for s,t,_ in candidates}
        with patch.dict('os.environ',INTEL_MIN_SCORE='',INTEL_KRW_MIN_SCORE=''), \
                patch.object(gov,'evidence',return_value=(42,md)),patch.object(gov,'quote',return_value={}):
            intel.finalize(self.store,None,self.m,rows)
            self.store.finish(MockHTTP())
            self.assertEqual([tuple(r) for r in self.c.execute(
                'SELECT symbol,priority,reason FROM intel_watchlist_rank ORDER BY rank')],
                [('REZ',1,'T3 원화 승격 우선 재검증'),('XAN',0,'점수 미달'),(PROJECT,1,'T3 우선 재검증')])
            publish(self.c,self.root)
            saved=json.loads((self.root/'intel_priority_tokens.json').read_text())
            self.assertEqual([(x['symbol'],x['status']) for x in saved],[('REZ','외화 전용'),(PROJECT,'미상장')])
            with patch.dict('os.environ',INTEL_KRW_MIN_SCORE='82'):
                self.assertEqual([x['symbol'] for x in priority(self.c)],[PROJECT])
            with patch.dict('os.environ',INTEL_MIN_SCORE='90',INTEL_KRW_MIN_SCORE='70'):
                self.assertEqual([x['symbol'] for x in priority(self.c)],['REZ'])

    def test_foreign_priority_requires_valid_contract_and_current_clear_market(self):
        self.m.set_upbit_markets(['KRW-ETH','USDT-REZ'])
        md=dict(asset='REZ',name='Renzo',decimals=18,supply_raw='1000')
        row=dict(symbol='REZ',chain='eth',token=TOKEN,name='Renzo',score=80,status='외화 전용',onchain=md)
        with patch.dict('os.environ',INTEL_KRW_MIN_SCORE='80'):
            self.assertFalse(intel.validate(row,self.m))
            for changes in (dict(token=ZERO),dict(token='invalid'),dict(score=79),dict(chain='solana'),
                            dict(onchain=dict(md,asset='XAN')),dict(onchain=dict(md,supply_raw='0')),
                            dict(status='미상장')):
                self.assertTrue(intel.validate(dict(row,**changes),self.m))
            self.m.terms['REZ']='출금 전용'
            self.assertEqual(intel.validate(row,self.m),'출금 전용')
            self.m.terms.clear()
            self.m.set_upbit_markets(['KRW-REZ','USDT-REZ'])
            self.assertTrue(intel.validate(row,self.m))

    def test_foreign_t4_refresh_replaces_old_cache_and_preserves_notices(self):
        with self.c:
            db.put(self.c,'feed:markets',[{'market':'KRW-REZ'}])
            db.put(self.c,'announced',{'APE':42})
        feed={'markets':[{'market':'KRW-BTC'},{'market':'KRW-ETH'},{'market':'USDT-REZ'},
                         {'market':'BTC-XAN','market_warning':'CAUTION'}],
              'wallet':[{'currency':'LDO','wallet_state':'withdraw_only'}],
              'networks':[{'currency':'ETH','net_type':'ETH','wallet_state':'working'}],
              'notice':{'data':{'notices':[{'id':2,'title':'신규 거래지원 (HUMA)'}]}}}
        class Local:
            def fetch(self,k,url):
                return response(feed[k])
        _,m,_=ex.collect(self.store,Local(),False,False)
        self.assertTrue(m.ready)
        self.assertEqual(m.foreign_only,{'REZ','XAN'})
        self.assertEqual(m.krw,{'ETH','BTC'})
        self.assertTrue({'LDO','APE','XAN','HUMA'}<=m.terms.keys())

    def test_foreign_t3_plan_requires_t4_match_even_for_manual_and_alpha(self):
        self.m.set_upbit_markets(['KRW-ETH','USDT-REZ'])
        item=dict(name='Renzo',symbol='REZ',status='외화 전용',intel_score=99)
        self.m.alpha={('eth',TOKEN):item}
        self.m.custom={'reverse':[dict(item,chain='eth',token=OTHER)]}
        row=dict(item,chain='eth',token=TOKEN,score=81)
        prices={TOKEN:dict(price='1',liquidity='10000',volume='1000',dex_symbol='REZ')}
        md={TOKEN:dict(name='Renzo',asset='REZ',supply_raw='100000',decimals=6)}
        with patch.dict('os.environ',INTEL_KRW_MIN_SCORE='80'), \
                patch.object(reverse_sources,'prices',return_value=prices), \
                patch.object(reverse_sources,'bounds',return_value={'hi':42}), \
                patch.object(reverse_sources,'token_meta',return_value=md):
            for rows in ([],[dict(row,score=79)],[dict(row,status='미상장')],[dict(row,symbol='XAN')]):
                self.assertEqual(list(reverse_sources.shortlist(self.m,rows)),[])
            selected,=reverse_sources.plan(None,self.m,{'eth':None},now(),24,2,[row])['tokens']
            self.assertEqual((selected['token'],selected['status'],selected['intel_score']),(TOKEN,'외화 전용',81))
            self.m.set_upbit_markets(['KRW-REZ','USDT-REZ'])
            self.assertEqual(list(reverse_sources.shortlist(self.m,[row])),[])

    def test_cutoff_is_inclusive_and_runtime_configurable(self):
        row=dict(status='미상장',chain='eth',token=TOKEN,symbol=PROJECT,name='Sample',
                 onchain=dict(asset=PROJECT,decimals=18,supply_raw='1000000'),score=55)
        with patch.dict('os.environ',INTEL_MIN_SCORE=''):
            self.assertEqual(intel.min_score(),55)
            self.assertFalse(intel.validate(row,self.m))
            self.assertEqual(intel.validate(dict(row,score=54),self.m),'점수 미달')
            self.assertFalse(intel.validate(dict(row,score=58),self.m))
        with patch.dict('os.environ',INTEL_MIN_SCORE='60'):
            self.assertEqual(intel.validate(dict(row,score=58),self.m),'점수 미달')
            self.assertFalse(intel.validate(dict(row,score=60),self.m))
        with patch.dict('os.environ',INTEL_MIN_SCORE='bad'):
            with self.assertRaises(ValueError):
                intel.min_score()

    def test_low_cutoff_preserves_network_market_and_proof_veto(self):
        row=dict(status='미상장',chain='eth',token=TOKEN,symbol=PROJECT,name='Sample',score=58)
        with patch.dict('os.environ',INTEL_MIN_SCORE='0'):
            self.assertTrue(intel.validate(row,self.m))
            row['onchain']=dict(asset=PROJECT,decimals=18,supply_raw='1000000')
            self.assertTrue(intel.validate(dict(row,chain='solana'),self.m))
            self.m.markets.add(PROJECT)
            self.assertTrue(intel.validate(row,self.m))

    def test_first_observation_not_listing(self):
        self.assertEqual(list(ex.changes('markets',None,{'KRW-ETH':'Ethereum'})),[])
    def test_network_and_status_diff(self):
        before={'AAA:ETH':'working','ETH:ETH':'paused'}
        after={'AAA:ETH':'paused','ETH:ETH':'working','BBB:OP':'working'}
        self.assertCountEqual([k for k,*_ in ex.changes('networks',before,after)],['상태 전환','상태 전환','신규 네트워크'])
        self.assertEqual(ex.nonkrw({'KRW-ETH':0,'BTC-ETH':0,'BTC-ZZZ':1,'USDT-ZZZ':2}),{'ZZZ':'BTC,USDT'})
    def test_domestic_listing_and_score(self):
        ex.record(self.store,'bithumb',{'KRW-'+PROJECT:'Project'},self.m.markets,{},1)
        self.assertEqual(self.event()['score'],12)
        feeds={'bithumb':{'KRW-'+PROJECT:'Project'},'coinone':{PROJECT:'KRW'},'futures':{PROJECT:1},
               'markets':{'BTC-LDO':'Lido'},'nonkrw':{'LDO':'BTC'},'binance':{'ETH':1}}
        rows=ex.rank(feeds,self.m,{})
        self.assertEqual(len(rows),2)
        intel.score_rows(self.store,rows)
        self.assertEqual((rows[0]['base_score'],rows[0]['score']),(52,64))
        self.assertEqual(rows[1]['status'],'외화 전용')
        self.m.ready=False
        self.assertFalse(ex.rank(feeds,self.m,{}))
    def test_t3_prioritized_but_market_veto(self):
        row=dict(symbol=PROJECT,chain='eth',token=TOKEN,score=90,name='Test')
        self.assertEqual(list(reverse_sources.shortlist(self.m,[row]))[0][2]['intel_score'],90)
        self.m.markets.add(PROJECT)
        self.assertFalse(list(reverse_sources.shortlist(self.m,[row])))
    def test_snapshot_and_dashboard(self):
        x=dict(symbol=PROJECT,chain='eth',token=TOKEN,base_score=66,venues=['bithumb'],name='Project',status='미상장',identity='계약 일치')
        md={TOKEN:dict(asset=PROJECT,decimals=6,name='Project',supply_raw='10000000000')}
        with patch.object(gov,'evidence',return_value=(42,md)),patch.object(gov,'quote',return_value={}):
            intel.finalize(self.store,None,self.m,[x])
        self.assertEqual(priority(self.c),[])
        self.store.event('snapshot','Snapshot','제안',PROJECT,status='active',reason='Korea',reference='https://snapshot.org/#/project.eth/proposal/'+HASH)
        self.store.snap('test','abc',{},403,LIMITED)
        self.store.finish(MockHTTP())
        publish(self.c,self.root)
        self.assertEqual(json.loads((self.root/'intel_priority_tokens.json').read_text())[0]['token'],TOKEN)
        page=dashboard._page(self.c,'intel_watchlist_rank',{'priority':'1','q':PROJECT,'track':'T4'})
        self.assertEqual(page['total'],1)
        d=dashboard.export(self.root/'db',self.root/'out')
        self.assertIn('T4 · 사전 인텔리전스',d.read_text())
        for f in dashboard.INTEL:
            self.assertTrue((d.parent/(f+'.csv')).exists())
        with (d.parent/'intel_signals.csv').open(encoding='utf-8-sig') as fh:
            self.assertIn(HASH,next(csv.DictReader(fh))['reference'])
        self.c.execute('update intel_watchlist_rank set ts=1')
        self.assertFalse(priority(self.c))

    def test_fee_networks_is_not_a_deposit_state(self):
        data=ex.fee_networks([{'currency':'AAA','networks':[{'net_name':'Ethereum'},{'net_name':'Base'}]}])
        self.assertEqual(data,{'AAA:Ethereum':'수수료표 등재','AAA:Base':'수수료표 등재'})
        diff=list(ex.changes('bithumb_networks',{'AAA:Base':'수수료표 등재'},data))
        self.assertEqual(diff[0][:2],('신규 네트워크','AAA'))

    def test_future_does_not_imply_spot(self):
        feed=ex.normalize('futures',{'symbols':[{'baseAsset':PROJECT,'status':'TRADING'}]})
        self.assertEqual(ex.rank({'futures':feed},self.m,{})[0]['score'],12)
        with self.assertRaises(ValueError):
            ex.normalize('bybit',{'result':{'nextPageCursor':'truncated'}})

    def test_same_symbol_other_safe_contract_no_bonus(self):
        self.store.event('safe','Safe','transfer',PROJECT,score=30,chain='eth',token=OTHER)
        x=dict(symbol=PROJECT,chain='eth',token=TOKEN,base_score=55)
        intel.score_rows(self.store,[x])
        self.assertEqual(x['score'],55)

    def test_priority_changes_order_only_after_positive_quote(self):
        self.m.alpha={('eth',OTHER):dict(name='Normal',symbol='NORMAL')}
        first=dict(symbol=PROJECT,chain='eth',token=TOKEN,score=80,name='Project')
        prices={TOKEN:dict(price='1',liquidity='1000',volume='10',dex_symbol=PROJECT),
                OTHER:dict(price='2',liquidity='100000',volume='100000',dex_symbol='NORMAL')}
        metadata={t:dict(asset=x,name=n,decimals=6,supply_raw='10') for t,x,n in
                  [(TOKEN,PROJECT,'Project'),(OTHER,'NORMAL','Normal')]}
        with patch.object(reverse_sources,'prices',return_value=prices),patch.object(reverse_sources,'bounds',return_value={'hi':42}),patch.object(reverse_sources,'token_meta',return_value=metadata):
            def plan():
                return reverse_sources.plan(None,self.m,{'eth':None},now(),24,1,[first])['tokens'][0]
            self.assertEqual(plan()['token'],TOKEN)
            prices[TOKEN]['volume']='0'
            self.assertEqual(plan()['token'],OTHER)

    def test_module_selection_and_no_daemon(self):
        with patch.object(ex,'collect',return_value=({},self.m,{})) as feeds,patch.object(gov,'proposals') as proposals,patch.object(gov,'safes') as safes,patch.object(cir,'watch') as watch,patch.object(intel,'publish'):
            proposals.side_effect=lambda store,*args:store.stats.update(proposals={'examined':0})
            self.assertEqual(intel.execute(self.c,('governance',)),0)
            proposals.assert_called_once()
            safes.assert_called_once()
            watch.assert_not_called()
            self.assertEqual(feeds.call_args.args[-2:],(False,False))

    def test_github_release_commit_and_document(self):
        stamp='2026-12-10T06:10:05Z'
        self.store.started=gov.timestamp(stamp)+24
        commits=[{'sha':'1'*40,'commit':{'message':'Korean docs','committer':{'date':stamp}}}]
        releases=[{'id':1,'published_at':stamp,'name':'whitepaper','tag_name':'v1.0'}]
        h=MockHTTP(response(commits),response(releases),response({'files':[{'filename':'ko/README.md'}]}))
        with patch.dict('os.environ',{'INTEL_GITHUB_LIMIT':'3'}):
            cir.github(self.store,h,[{'symbol':PROJECT,'repos':['example/project']}])
        self.assertEqual(self.store.stats['github']['hits'],3)
        self.assertEqual(len(self.store.boost),1)
