import json
import unittest
from decimal import Decimal
from unittest.mock import Mock, patch
from monitor import bithumb as bt, db, markets
from monitor.chains import EVM, EXTRA_SEEDS
from monitor.engine import Engine
from monitor.scanner import evm_events

B = '0x46e21fa3a6b5d2ec25dd756d445891e3ef9fbb51'
F = '0x4c18e3a2e35ad4f324ecd34c88074271d0643edf'
ETH_ONLY = '0xef317e433b0836f294866d43f67d6871b609b351'
EVENTS = {'base':'0xfe1b5c710c7bd388065b1219fa7565b28693d75c',
          'bsc':'0x700e61dd3aa4fa1e6a7ed9769bb25373c0f4da52'}
A, C, T = ('0x'+v*40 for v in 'abc')


class Bithumb(unittest.TestCase):
    def setUp(self):
        self.con = db.connect(':memory:')
        self.addCleanup(self.con.close)
        for c,r,a,s in EXTRA_SEEDS:
            if r in bt.ROLES:
                db.seed(self.con,c,r,a,s)
        db.put(self.con,'feed:bithumb',[dict(market=s) for s in
               ('KRW-ACU','KRW-DOS','KRW-STRN','KRW-USDT','KRW-DGAI','KRW-DIA','BTC-ACU','BTC-BTONLY')])
        self.m = markets.Markets(self.con)
        self.m.custom = {}
        self.m.ready = True
        self.m.markets = {'ES'}
        self.eng = Engine(self.con,'eth',self.m)
        self.i = 0

    def credit(self,n=1,sym='ES',**kw):
        self.i += 1
        raw = str(n*10**6)
        return dict(dict(tx=str(self.i),idx=0,ts=1000+self.i,src=A,dst=B,token=T,asset=sym,
                    name='Test Token',verified=True,decimals=6,raw=raw,supply_raw=str(10**15),
                    balances={B:['0',raw]},amount=str(n)),**kw)

    def send(self,e):
        self.eng.process([e],self.i+1,e['ts'],checkpoint=False)
        return [tuple(r) for r in self.con.execute("SELECT grade,kind FROM alerts WHERE track='BT' AND grade!='IGNORED' ORDER BY ts")]

    def native(self,src=B,amount='.572',dst=C,**kw):
        return self.send(self.credit(src=src,dst=dst,token='',asset=EVM[self.eng.c]['native'],amount=amount,
                                     native=True,**dict(dict(simple=True,native_before='.573',nonce=0,code=False),**kw)))

    def test_es_upbit_market_is_independent(self):
        self.assertEqual(self.send(self.credit()),[('HIGH','빗썸 단독 테스트 의심')])
        self.assertEqual(self.con.execute('SELECT count(*) FROM alerts').fetchone()[0],1)

    def test_newt_replay_and_restart(self):
        e = self.credit(100,'NEWT')
        self.send(e)
        self.eng = Engine(self.con,'eth',self.m)
        self.send(e)
        bulk = self.credit(299900,'NEWT')
        self.assertEqual(self.send(bulk),[('HIGH','빗썸 단독 테스트 의심'),('CRITICAL','빗썸 테스트 + 본물량')])
        self.assertEqual(len(self.send(bulk)),2)

    def test_partial_cluster(self):
        self.eng.labels['clusters'] = {A:'project',C:'project'}
        self.send(self.credit(10))
        self.assertEqual(len(self.send(self.credit(2000,src=C))),1)
        self.assertEqual(self.send(self.credit(7990,src=C))[-1][0],'CRITICAL')

    def test_wrong_sender_expired_and_other_chain(self):
        self.send(self.credit())
        self.send(self.credit(99999,src=C))
        self.eng = Engine(self.con,'hyperevm',self.m)
        self.assertIn(bt.EVENT,self.eng.roles(B))
        self.send(self.credit(99999))
        self.eng = Engine(self.con,'eth',self.m)
        alerts = self.send(self.credit(99999,ts=1002+bt.WINDOW))
        self.assertEqual(alerts,[('HIGH','빗썸 단독 테스트 의심')]+[('HIGH','빗썸 단발 대량 입금 의심')]*3)

    def test_generation_change(self):
        db.seed(self.con,'eth',bt.EVENT,A,'prior')
        self.eng = Engine(self.con,'eth',self.m)
        self.assertEqual(self.native(A),[('HIGH','빗썸 이벤트 지갑 교체 의심')])
        self.assertEqual(self.eng.roles(C),{bt.WATCH})

    def test_funder_only_first(self):
        self.assertEqual(self.native(F,'.1'),[('WATCH','빗썸 신규 운영 지갑 가스 공급')])
        self.assertEqual(len(self.native(F,'.2')),1)
        self.assertEqual(self.eng.roles(C),{bt.WATCH})

    def test_funder_earlier_small_payment(self):
        self.assertFalse(self.native(F,'.001'))
        self.assertFalse(self.native(F,'.1'))

    def test_ineligible_wallet(self):
        for opts in [dict(code=True),dict(nonce=900),dict(nonce=None),dict(native_before=None),
                     dict(native_before='1'),dict(simple=False)]:
            self.assertFalse(self.native(**opts))
        self.eng.blocked.add(C)
        self.assertFalse(self.native())
        self.assertFalse(self.native(F,'.1'))

    def test_listed(self):
        for sym in ('ACU','DOS','STRN','USDT'):
            self.assertFalse(self.send(self.credit(sym=sym)))

    def test_btc_only_event_split_is_marked_at_both_grades(self):
        self.m.markets.add('BTONLY')
        test=self.credit(100,'btonly')
        self.send(test)
        self.assertIs(test['bithumb_btc_only'],True)
        alerts=self.send(self.credit(19999900,'BTONLY'))
        self.assertEqual([g for g,k in alerts],['HIGH','CRITICAL'])
        for reason,detail in self.con.execute("SELECT reason,detail FROM alerts WHERE track='BT'"):
            self.assertIn('빗썸 BTC 기상장 · KRW 미상장',reason)
            data=json.loads(detail)
            self.assertIs(data['bithumb_btc_only'],True)
            self.assertIs(data['upbit_listed'],True)

    def test_btc_only_bulk_and_replacement_candidate(self):
        self.eng.add(C,bt.WATCH,1,500,'test',C)
        self.send(self.credit(10000,'BTONLY'))
        alerts=self.send(self.credit(10,'BTONLY',dst=C,balances={C:[0,10*10**6]}))
        self.assertEqual([g for g,k in alerts],['HIGH','WATCH'])
        for reason, in self.con.execute("SELECT reason FROM alerts WHERE track='BT'"):
            self.assertIn('빗썸 BTC 기상장 · KRW 미상장',reason)

    def test_krw_listing_wins_over_btc_market(self):
        self.assertEqual(self.m.bithumb_btc_only,{'BTONLY'})
        for sym in ('DGAI','DIA','ACU'):
            self.assertFalse(self.send(self.credit(10000,sym)))
        rows=self.con.execute("SELECT grade,reason FROM alerts WHERE track='BT'")
        self.assertEqual([tuple(r) for r in rows],[('IGNORED','빗썸 기상장')]*3)

    def test_btc_only_does_not_relax_block_proof_or_spam_veto(self):
        for opts in (dict(balances={B:[0,0]}),dict(identity_diff=True),dict(dust=True),dict(name='Claim')):
            self.assertFalse(self.send(self.credit(100,'BTONLY',**opts)))
        self.assertEqual(self.con.execute('SELECT count(*) FROM bithumb_tests').fetchone()[0],0)

    def test_zero_and_cloned_log(self):
        for sym in ('ALPHA','ODYSSEY','TENDIE'):
            self.assertFalse(self.send(self.credit(sym=sym,balances={B:[0,0]})))
        self.assertFalse(self.send(self.credit(sym='DRYRUN',balances={B:[1000000,1000000]})))
        for opts in [dict(raw='0'),dict(verified=False),dict(supply_raw=None),dict(decimals=None),
                     dict(batch_size=10),dict(dust=True),dict(snapshot=True),dict(identity_diff='Unrelated')]:
            self.assertFalse(self.send(self.credit(**opts)))

    def test_fake_usd_and_phishing(self):
        self.eng = Engine(self.con,'pol',self.m)
        for sym in ('UЅDС','UЅDT'):
            self.assertFalse(self.send(self.credit(sym=sym,src=B,dst=A)))
            self.assertFalse(self.send(self.credit(sym=sym)))
        for n in ('Claim','t.me/x','HTTPS://x','voucher','AirDrop','Rewards'):
            self.assertFalse(self.send(self.credit(name=n)))

    def test_cached_and_expired(self):
        http = Mock()
        with patch.object(markets,'Markets',wraps=markets.Markets):
            http.request.return_value = []
            markets.refresh(self.con,http,force=True)
            self.assertNotIn(markets.FEEDS['bithumb'][0],[a.args[0] for a in http.request.call_args_list])
            self.con.execute('UPDATE cache SET ts=ts-301')
            http.request.return_value = [{'market':'broken'}]
            self.eng.m,errors = markets.refresh(self.con,http)
            self.assertTrue(errors)
            self.assertFalse(self.send(self.credit()))

    def test_scanner_prebalance(self):
        rpc = Mock()
        rpc.call.return_value = hex(10**18)
        rpc.batch.side_effect = [[dict(status='0x1',blockHash='0xbe',transactionHash='0xcd',logs=[])],['0x1','0x']]
        tx = {'hash':'0xcd','from':B,'to':C,'value':hex(8*10**17)}
        block = dict(number='0x10',hash='0xbe',timestamp='0x123',transactions=[tx])
        events = evm_events(rpc,self.eng,block,[])
        self.assertEqual(self.send(events[0])[-1][0],'HIGH')
        rpc.call.assert_called_once_with('eth_getBalance',[B,'0xf'])


    def test_same_block_credit_changes_rotation_ratio(self):
        rpc = Mock()
        rpc.call.return_value = hex(10**18)
        tx = [{'hash':'0x01','from':A,'to':B,'value':hex(10**18)},
              {'hash':'0x02','from':B,'to':C,'value':hex(10**18)}]
        rpc.batch.side_effect = [[dict(status='0x1',blockHash='0xbe',transactionHash=x['hash'],logs=[]) for x in tx],
                                 ['0x1','0x']]
        block = dict(number='0x10',hash='0xbe',timestamp='0x123',transactions=tx)
        events = evm_events(rpc,self.eng,block,[])
        self.assertEqual(len(events),1)
        self.assertEqual(events[0]['native_before'],'2')
        self.assertFalse(self.send(events[0]))

    def test_scoped_seeds_and_checkpoint_preservation(self):
        self.con.execute("INSERT INTO chains(chain,cursor,head) VALUES('eth',1234,1239)")
        db.bootstrap(self.con)
        db.bootstrap(self.con)
        self.assertEqual(self.con.execute("SELECT cursor FROM chains WHERE chain='eth'").fetchone()[0],1234)
        roles = {c:{a for a,w in db.wallets(self.con,c).items() if bt.EVENT in w} for c in ('eth','base','bsc')}
        self.assertEqual(roles['eth'],{B})
        self.assertEqual(roles['base'],{B,'0xfe1b5c710c7bd388065b1219fa7565b28693d75c'})
        self.assertEqual(roles['bsc'],{B,'0x700e61dd3aa4fa1e6a7ed9769bb25373c0f4da52'})
        for chain in EVM:
            funders={a for a,w in db.wallets(self.con,chain).items() if bt.FUNDER in w}
            self.assertEqual(funders,{F,ETH_ONLY} if chain=='eth' else {F})

    def test_exact_time_and_amount_bounds(self):
        a = self.credit(1000)
        self.send(a)
        r = self.send(self.credit(9001,ts=a['ts']+bt.WINDOW))
        self.assertEqual([g for g,k in r],['HIGH','CRITICAL'])
        self.assertFalse(self.eng.recent(B,T))

    def test_bootstrap_upgrades_only_original_funder(self):
        con=db.connect(':memory:')
        self.addCleanup(con.close)
        db.seed(con,'eth',bt.FUNDER,F,'빗썸 B 최초 가스 공급원 · 2025-03-21')
        db.seed(con,'eth',bt.FUNDER,A,'사용자 추가')
        con.execute("INSERT INTO chains(chain,head,cursor) VALUES('base',121,120)")
        con.execute("INSERT INTO bithumb_funding VALUES('eth',?,?,1,'old')",(F,C))
        db.bootstrap(con)
        db.bootstrap(con)
        for table in ('seeds','wallets'):
            r=con.execute('SELECT chain FROM '+table+' WHERE address=? AND role=?',(F,bt.FUNDER))
            self.assertEqual([x[0]for x in r],['evm'])
        self.assertNotIn(bt.FUNDER,db.wallets(con,'base').get(A,{}))
        self.assertIn(bt.FUNDER,db.wallets(con,'eth')[A])
        self.assertEqual(con.execute('SELECT cursor FROM chains').fetchone()[0],120)
        self.assertEqual(con.execute('SELECT tx FROM bithumb_funding').fetchone()[0],'old')

    def test_base_bsc_first_funding_independent(self):
        for index,(chain,amount) in enumerate([('base','.001'),('bsc','.005')],1):
            self.eng=Engine(self.con,chain,self.m)
            self.assertEqual(self.native(F,amount),[('WATCH','빗썸 신규 운영 지갑 가스 공급')]*index)
            self.assertEqual(self.eng.roles(C),{bt.WATCH})
            self.assertEqual(len(self.native(F,'.1')),index)
            self.assertEqual(len(self.native(ETH_ONLY,'.1',dst=A)),index)

    def test_funding_ranges_are_inclusive(self):
        for chain,lo,hi in [('eth','.05','1'),('base','.001','1'),('arb','.001','1'),
                            ('bsc','.005','2'),('pol','.01','50'),('hyperevm','.01','50')]:
            self.eng=Engine(self.con,chain,self.m)
            eps=Decimal('1e-18')
            for j,amt in enumerate([Decimal(lo)-eps,lo,hi,Decimal(hi)+eps]):
                with self.subTest(chain=chain,amount=amt):
                    dst='0x'+format(100+j,'040x')
                    self.native(F,str(amt),dst)
                    self.assertEqual(bt.WATCH in self.eng.roles(dst),j in (1,2))

    def test_scanner_base_bsc_rotation_from_local_event_wallet(self):
        for chain in EVENTS:
            self.eng=Engine(self.con,chain,self.m)
            rpc=Mock()
            rpc.call.return_value=hex(10**16)
            rpc.batch.side_effect=[[dict(status='0x1',blockHash='0xaa',transactionHash='0xab',logs=[])],
                                   ['0x0','0x']]
            tx={'hash':'0xab','from':EVENTS[chain],'to':C,'value':hex(8*10**15)}
            block=dict(number='0x20',hash='0xaa',timestamp='0x102',transactions=[tx])
            event,=evm_events(rpc,self.eng,block,[])
            self.assertEqual(event['native_before'],'0.01')
            self.assertEqual(self.send(event)[-1],('HIGH','빗썸 이벤트 지갑 교체 의심'))
            self.assertEqual(self.eng.roles(C),{bt.WATCH})
            reason=self.con.execute('SELECT reason FROM alerts WHERE chain=?',(chain,)).fetchone()[0]
            self.assertIn(EVM[chain]['native'],reason)
            rpc.call.assert_called_once_with('eth_getBalance',[EVENTS[chain],'0x1f'])

    def test_rotation_minimum_and_exact_ratio_for_every_evm(self):
        for chain,spec in EVM.items():
            with self.subTest(chain=chain):
                self.eng=Engine(self.con,chain,self.m)
                floor=Decimal('.005' if chain=='bsc' else '.0005'
                              if spec['native']=='ETH' and chain!='eth' else '.01')
                minimum=floor*Decimal('.8')
                dust=str(floor-Decimal('1e-18'))
                self.native(B,dust,native_before=dust)
                self.native(B,str(minimum-Decimal('1e-18')),native_before=str(floor))
                self.native(B,str(floor+Decimal('1e-18')),native_before=str(floor))
                self.assertNotIn(bt.WATCH,self.eng.roles(C))
                self.native(B,str(minimum),native_before=str(floor))
                self.assertIn(bt.WATCH,self.eng.roles(C))

    def test_l2_same_block_fee_changes_prebalance(self):
        self.eng=Engine(self.con,'base',self.m)
        rpc=Mock()
        rpc.call.return_value=hex(10**16)
        txs=[{'from':B,'to':A,'hash':'0x01','value':'0x0'},
             {'from':B,'to':C,'hash':'0x02','value':hex(72*10**14)}]
        rpc.batch.side_effect=[[dict(status='0x0',blockHash='0xaa',transactionHash='0x01',
                                     gasUsed=hex(50000),effectiveGasPrice=hex(10**10),l1Fee=hex(5*10**14)),
                                dict(status='0x1',blockHash='0xaa',transactionHash='0x02')],['0x0','0x']]
        block=dict(number='0x20',hash='0xaa',timestamp='0x102',transactions=txs)
        event,=evm_events(rpc,self.eng,block,[])
        self.assertEqual(event['native_before'],'0.009')
        self.assertEqual(self.send(event)[0][0],'HIGH')

    def test_xter_split_with_1008_test(self):
        self.eng=Engine(self.con,'bsc',self.m)
        dst=EVENTS['bsc']
        test=self.credit(1008,'XTER',dst=dst,balances={dst:[0,1008*10**6]})
        self.assertEqual(self.send(test),[('HIGH','빗썸 단독 테스트 의심')])
        bulk=self.credit(3998992,'XTER',dst=dst,balances={dst:[1008*10**6,4000000*10**6]})
        self.assertEqual(self.send(bulk),[('HIGH','빗썸 단독 테스트 의심'),('CRITICAL','빗썸 테스트 + 본물량')])
        detail=self.con.execute("SELECT detail FROM alerts WHERE grade='CRITICAL'").fetchone()[0]
        self.assertEqual(json.loads(detail)['total'],'4000000')
        self.assertEqual(self.con.execute('SELECT count(*) FROM bithumb_tests').fetchone()[0],0)

    def test_single_large_credit_is_not_a_test(self):
        e=self.credit(50000)
        self.assertEqual(self.send(e),[('HIGH','빗썸 단발 대량 입금 의심')])
        self.assertEqual(len(self.send(e)),1)
        self.assertEqual(self.con.execute('SELECT count(*) FROM bithumb_tests').fetchone()[0],0)
        self.assertEqual(self.send(self.credit(1))[-1],('HIGH','빗썸 단독 테스트 의심'))

    def test_5000_10000_and_gap(self):
        self.assertFalse(self.send(self.credit(5001)))
        self.assertFalse(self.send(self.credit(9999)))
        self.assertEqual(self.send(self.credit(10000))[-1],('HIGH','빗썸 단발 대량 입금 의심'))
        self.assertEqual(self.send(self.credit(5000))[-1],('HIGH','빗썸 단독 테스트 의심'))
        self.assertEqual(self.send(self.credit(5000))[-1],('CRITICAL','빗썸 테스트 + 본물량'))

    def test_bulk_rejects_spam_and_listed(self):
        for opts in [dict(balances={B:[0,0]}),dict(balances={B:[50000*10**6]*2}),dict(dust=True),
                     dict(sym='ACU'),dict(sym='UЅDT'),dict(verified=False),dict(supply_raw='1'),
                     dict(name='Claim reward'),dict(batch_size=10)]:
            self.assertFalse(self.send(self.credit(50000,**opts)))
        self.assertEqual(self.con.execute('SELECT count(*) FROM bithumb_tests').fetchone()[0],0)

    def test_rejected_bulk_does_not_consume_test(self):
        self.send(self.credit(1008))
        self.assertEqual(len(self.send(self.credit(50000,dust=True))),1)
        self.assertEqual(self.send(self.credit(50000))[-1][0],'CRITICAL')
