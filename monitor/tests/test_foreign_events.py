"""Replay supplied event wallet quantities with synthetic ERC-20/RPC/DEX evidence."""
import json
import os
import unittest
from unittest.mock import Mock, patch

from monitor import db, markets, scanner, signals, verify
from monitor.engine import Engine


EVENT = '0x38c7cd27b15675489c5a9d369e6a40a748667946'
SOURCE, OTHER, HOT, GAS, REZ, XAN = (f'0x{n:040x}' for n in range(101,107))
DAY = 86400
LABEL = '업비트 BTC/USDT 기상장 · KRW 미상장'
SINGLE = '원화 미상장(외화 전용) 이벤트 입금'
SPLIT = '원화 미상장(외화 전용) 테스트 + 본물량'


class ForeignEvents(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ,{},clear=True))
        self.enterContext(patch.object(markets,'labels',return_value={}))
        self.conn = db.connect(':memory:')
        self.addCleanup(self.conn.close)
        with self.conn as con:
            db.seed(con,'evm','event',EVENT,'fixture')
            db.seed(con,'eth','gas',GAS,'fixture')
            db.seed(con,'eth','hot',HOT,'fixture')
            db.put(con,'feed:markets',[dict(market=m) for m in
                ('USDT-REZ','BTC-XAN','KRW-ETH','KRW-USDT','BTC-LIT','KRW-LIT','KRW-AMP2')])
            db.put(con,'feed:wallet',[dict(currency='USDT')])
            db.put(con,'feed:networks',[dict(net_type='ETH',network_name='Ethereum')])
            db.put(con,'feed:tick',[dict(market='KRW-USDT',trade_price=1400)])
        self.m = markets.Markets(self.conn)
        self.eng = Engine(self.conn,'eth',self.m)
        self.height = 0

    def step(self,e):
        self.height += 1
        self.eng.process([e],self.height,e['ts'])
        return self.conn.execute('SELECT * FROM alerts WHERE id=?',(self.eng.key(e),)).fetchone()

    def send(self,amount,**fields):
        e = dict(src=SOURCE,dst=EVENT,asset='REZ',token=REZ,amount=str(amount),verified=True,
                 tx=f'0x{self.height+1:064x}',idx=0,ts=1000+self.height)
        e.update(fields)
        return self.step(e)

    def replay(self,symbol,contract,amount,prev,ts,dst=EVENT):
        def word(n):
            return '0x'+verify.word(n)
        def text32(s):
            return '0x'+s.encode().hex().ljust(64,'0')
        n = self.height+1
        tx = word(n)
        raw = amount*10**18
        before = prev*10**18
        supply = 10**27
        block = dict(number=hex(n),timestamp=hex(ts),transactions=[
            {'hash':tx,'from':SOURCE,'to':contract,'value':'0x0','input':'0xa9059cbb'}])
        log = dict(address=contract,transactionHash=tx,logIndex='0x0',data=word(raw),
                   topics=[verify.TRANSFER,word(int(SOURCE,16)),word(int(dst,16))])
        rpc = Mock()
        rpc.batch.return_value = [text32(symbol),text32('Fixture'),word(18),word(supply),
                                  word(supply-before),word(supply-before-raw),word(before),word(before+raw)]
        rpc.http.request.return_value = {'pairs':[
            dict(chainId='ethereum',baseToken={'address':contract},priceUsd='0.001',
                 liquidity={'usd':25000},volume={'h24':8000})]}
        e, = scanner.evm_events(rpc,self.eng,block,[log])
        self.assertTrue(e['verified'])
        self.assertEqual(e['amount'],str(amount))
        self.assertEqual(rpc.http.request.call_count,int(dst==EVENT))
        return self.step(e)

    def test_rez_and_xan_from_block_to_alert_after_restart(self):
        for symbol,contract,test,bulk,total,delay in (
                ('REZ',REZ,800,38104246,'38105046',2*DAY),
                ('XAN',XAN,100,19999900,'20000000',60)):
            with self.subTest(symbol=symbol):
                ts = 1000+self.height*2*DAY
                first = self.replay(symbol,contract,test,0,ts)
                self.eng = Engine(self.conn,'eth',self.m)
                second = self.replay(symbol,contract,bulk,test,ts+delay)
                self.assertEqual((first['grade'],first['kind']),('HIGH',SINGLE))
                self.assertEqual((second['grade'],second['kind']),('CRITICAL',SPLIT))
                for row in (first,second):
                    self.assertEqual((row['track'],row['wallet'],row['liquidity']),('T1',EVENT,'25000'))
                    self.assertIn(LABEL,row['reason'])
                detail = json.loads(second['detail'])
                self.assertEqual((detail['sum'],detail['test_tx']),(total,first['tx']))

    def test_customer_deposit_gas_receiver_and_relay_do_not_get_exception(self):
        for i,role in enumerate(('deposit','gas_receiver','relay')):
            with self.subTest(role=role):
                wallet = f'0x{200+i:040x}'
                self.eng.add(wallet,role,1,100,'fixture',wallet)
                first = self.replay('REZ',REZ,800,0,1000+10*i,wallet)
                second = self.replay('REZ',REZ,38104246,800,1001+10*i,wallet)
                self.assertEqual([first['grade'],second['grade']],['IGNORED']*2)
        self.assertEqual(self.conn.execute('SELECT count(*) FROM watched_tokens').fetchone()[0],0)

    def test_new_krw_market_blocks_followup_and_dual_listed_assets_stay_excluded(self):
        self.assertEqual(self.m.foreign_only,{'REZ','XAN'})
        self.assertEqual(self.m.krw,{'ETH','USDT','LIT','AMP2'})
        self.send(800)
        feed = db.get(self.conn,'feed:markets')
        db.put(self.conn,'feed:markets',feed+[dict(market='KRW-REZ')])
        self.eng = Engine(self.conn,'eth',markets.Markets(self.conn))
        for i,symbol in enumerate(('ETH','USDT','LIT','REZ')):
            with self.subTest(symbol=symbol):
                token = REZ if symbol=='REZ' else f'0x{300+i:040x}'
                hit = self.send(38104246,asset=symbol,token=token,usd='100000')
                self.assertEqual(hit['grade'],'IGNORED')

    def test_foreign_quote_does_not_bypass_warning_or_notice(self):
        db.put(self.conn,'feed:markets',[
            dict(market='KRW-ETH'),dict(market='USDT-rez',market_warning='CAUTION'),
            dict(market='BTC-XAN',market_event={'warning':True}),dict(market='BTC-ALT')])
        db.put(self.conn,'announced',{'ALT':123})
        self.eng = Engine(self.conn,'eth',markets.Markets(self.conn))
        self.assertEqual(self.eng.m.foreign_only,{'REZ','XAN','ALT'})
        for symbol,token in (('REZ',REZ),('XAN',XAN),('ALT',OTHER)):
            with self.subTest(symbol=symbol):
                self.assertEqual(self.send(800,token=token,asset=symbol)['grade'],'IGNORED')

    def test_opt_in_retains_alias_terms_denylist_and_spam_exclusions(self):
        self.assertTrue(signals.exclude(self.m,'eth',REZ,'REZ'))
        self.assertFalse(signals.exclude(self.m,'eth',REZ,'REZ',allow_foreign=True))
        alias = '0xff20817765cb7f73d4bde2e66e067e58d11095c2'
        self.m.terms['XAN'] = '출금 전용'
        self.m.deny['eth:'+OTHER] = '구형 계약'
        for contract,symbol,name in ((alias,'AMP',''),(XAN,'XAN',''),(OTHER,'REZ',''),
                                     (REZ,'WETH',''),(REZ,'REZ','Wrapped REZ'),
                                     (REZ,'REZ','Claim rewards'),(REZ,'RЕZ','')):
            with self.subTest(contract=contract,symbol=symbol,name=name):
                self.assertTrue(self.m.exclude('eth',contract,symbol,name,allow_foreign=True))
                self.assertTrue(signals.exclude(self.m,'eth',contract,symbol,name,allow_foreign=True))

    def test_same_cluster_and_thirty_day_boundary(self):
        self.m.custom['clusters'] = {SOURCE:'project',OTHER:'project'}
        self.send(5000,ts=1000)
        second = self.send(10001,src=OTHER,ts=1000+30*DAY,usd='10000')
        self.assertEqual((second['grade'],second['kind']),('CRITICAL',SPLIT))

    def test_unused_test_expires_after_thirty_days(self):
        self.send(800,ts=1000)
        late = self.send(38104246,ts=1001+30*DAY,usd='10000')
        self.assertEqual((late['grade'],late['kind']),('HIGH',SINGLE))

    def test_same_transaction_logs_do_not_pair(self):
        transfer = dict(src=SOURCE,dst=EVENT,asset='REZ',token=REZ,verified=True,ts=1000,tx='0x'+64*'a')
        logs = [dict(transfer,idx=0,amount='800'),dict(transfer,idx=1,amount='38104246',usd='10000')]
        self.eng.process(logs,1,1000)
        rows = self.conn.execute('SELECT grade,kind FROM alerts ORDER BY rowid')
        self.assertEqual([tuple(row) for row in rows],[('HIGH',SINGLE)]*2)

    def test_matched_test_cannot_promote_a_second_bulk_after_restart(self):
        self.send(800)
        first = self.send(38104246,usd='10000')
        self.assertEqual((first['grade'],first['kind']),('CRITICAL',SPLIT))
        self.eng = Engine(self.conn,'eth',self.m)
        second = self.send(38104246,usd='10000')
        self.assertEqual((second['grade'],second['kind']),('HIGH',SINGLE))
        self.assertNotIn('test_tx',json.loads(second['detail']))

    def test_mismatched_sender_or_contract_cannot_pair(self):
        self.send(800)
        for changes in (dict(src=OTHER),dict(token=XAN)):
            second = self.send(38104246,usd='100000',**changes)
            self.assertEqual((second['grade'],second['kind']),('HIGH',SINGLE))

    def test_neat_pair_without_market_proof_is_high(self):
        self.send(10)
        hit = self.send(9990,usd='미확인',liquidity='미확인',volume='미확인')
        self.assertEqual((hit['grade'],hit['kind']),('HIGH',SPLIT))
        self.assertIn(LABEL,hit['reason'])

    def test_market_evidence_and_usd_threshold_are_independent(self):
        hit = self.send(6000,usd='10000')
        self.assertEqual((hit['grade'],hit['kind']),('HIGH',SINGLE))
        self.send(1)
        hit = self.send(10000,liquidity='10000',volume='1000')
        self.assertEqual((hit['grade'],hit['kind']),('CRITICAL',SPLIT))

    def test_verified_gas_sweep_is_high_only_for_event_wallet(self):
        for i,wallet in enumerate((EVENT,OTHER)):
            self.send('0.000055',src=GAS,dst=wallet,asset='ETH',token='',code=False,nonce=0,ts=1000+100*i)
            sweep = self.send(38105046,src=wallet,dst=HOT,ts=1060+100*i)
            if wallet==EVENT:
                self.assertEqual((sweep['grade'],sweep['kind']),('HIGH','원화 미상장(외화 전용) Sweep'))
                self.assertIn(LABEL,sweep['reason'])
            else:
                self.assertEqual(sweep['grade'],'IGNORED')

    def test_foreign_alias_tracks_actual_quote_and_still_respects_terms(self):
        token='0xff20817765cb7f73d4bde2e66e067e58d11095c2'
        self.m.set_upbit_markets(['KRW-ETH','BTC-AMP2'])
        self.assertTrue(self.m.exclude('eth',token,'AMP'))
        # AMP is in the past-market veto list. Isolate quote matching only
        # after checking that this veto still wins over an aliased ticker.
        self.assertEqual(self.send(100,token=token,asset='AMP')['grade'],'IGNORED')
        self.enterContext(patch.object(signals,'past_markets',return_value={}))
        hit=self.send(100,token=token,asset='AMP')
        self.assertEqual((hit['grade'],hit['kind']),('HIGH',SINGLE))
        self.m.terms['AMP2']='출금 전용'
        self.assertEqual(self.send(19900,token=token,asset='AMP')['grade'],'IGNORED')

    def test_sweep_requires_evidence_and_does_not_follow_new_customer_wallets(self):
        self.assertEqual(self.send(20000,src=EVENT,dst=OTHER)['grade'],'IGNORED')
        hit=self.send(20000,src=EVENT,dst=OTHER,balances={EVENT:['20000','0']})
        self.assertEqual((hit['grade'],hit['wallet']),('HIGH',EVENT))
        self.assertFalse(self.eng.tokens)

    def test_pending_sweep_rechecks_krw_market_before_release(self):
        self.send('0.12',src=HOT,dst=EVENT,asset='ETH',token='',code=False,nonce=1,ts=1000)
        self.assertIsNone(self.send(20000,src=EVENT,dst=HOT,ts=1010))
        self.assertEqual(self.conn.execute('SELECT count(*) FROM pending').fetchone()[0],1)
        self.m.set_upbit_markets(['KRW-REZ','USDT-REZ'])
        self.eng.process([],self.height+1,2000)
        self.assertEqual(self.conn.execute('SELECT count(*) FROM pending').fetchone()[0],0)
        self.assertFalse(self.conn.execute("SELECT 1 FROM alerts WHERE grade='HIGH'").fetchone())

    def test_fake_transfer_and_dust_cannot_trigger_or_seed_a_pair(self):
        for flags in (dict(verified=False),dict(dust=True)):
            self.assertEqual(self.send(800,**flags)['grade'],'IGNORED')
        hit = self.send(38104246,usd='10000')
        self.assertEqual((hit['grade'],hit['kind']),('HIGH',SINGLE))
