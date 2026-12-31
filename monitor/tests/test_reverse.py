"""No endpoints or user files are needed for a complete replay of a two-deposit path."""
from decimal import Decimal as D
import os
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch,Mock
import zlib

from monitor import dashboard,db,markets,reverse,reverse_sources as sources
from monitor.engine import Engine
from monitor.config import pack
from monitor.reverse_http import SlowHTTP,Paused,Unavailable
from monitor.verify import TRANSFER,balance_data

def addr(n):
    return f'0x{n:040x}'
def word(n):
    return f'0x{n:064x}'
def text(s):
    return '0x'+s.encode().hex().ljust(64,'0')

A,B,T,G,H,J=map(addr,range(12341,12347))
def item(symbol='LIT'):
    return dict(asset=symbol,name=symbol,chain='eth',token=T,decimals=6,supply_raw='100000000000000',
                liquidity='1000000',volume='40000',alpha='등록',price='1')
W={'since':1000,'ts':2000,'lo':10,'hi':12,'hash':word(12)}

class Node:
    def __init__(self,pair=(10,79990),symbol='LIT',nonce=0,code='0x',fake=False):
        self.nonce,self.code,self.fake=nonce,code,fake
        self.amounts=[x*10**6 for x in pair]
        self.sym=symbol
        self.http=Mock()
        self.http.request.return_value={'pairs':[dict(chainId='ethereum',pairAddress=J,
            baseToken={'address':T,'symbol':symbol},priceUsd='1',liquidity={'usd':200000},volume={'h24':300000})]}
    def logs(self,n):
        return [dict(blockNumber=hex(n),transactionHash=word(n),blockHash=word(100+n),
            topics=[TRANSFER,word(int(A,16)),word(int(B,16))],logIndex='0x0',address=T,data=word(self.amounts[n-10]))]
    def call(self,method,params):
        if method=='eth_getLogs':return self.logs(int(params[0]['fromBlock'],16))
        if method=='eth_getCode':return self.code
        if method=='eth_getTransactionCount':return hex(self.nonce)
        if method=='eth_getTransactionReceipt':
            n=int(params[0],16)
            return dict(status='0x1',transactionHash=word(n),blockHash=word(100+n),logs=self.logs(n))
        if method=='eth_getBlockByNumber':
            n=int(params[0],16)
            return dict(timestamp=hex(n*100),number=hex(n),hash=word(n+100))
        if method=='eth_call':
            data=params[0]['data'][2:]
            balance=sum(self.amounts[:int(params[1],16)-9])
            return {'95d89b41':text(self.sym),'06fdde03':text(self.sym),'313ce567':word(6),
                    '18160ddd':word(10**14),balance_data(B):word(0 if self.fake else balance),
                    balance_data(A):word(5*10**12-balance)}[data]
        raise AssertionError(method)
    def batch(self,ops,**kw):return [self.call(*op)for op in ops]

class Reverse(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{},clear=True)
        env.start();self.addCleanup(env.stop)
        self.conn=db.connect(':memory:')
        self.addCleanup(self.conn.close)
        with self.conn as q:
            for role,a in [('hot',H),('gas',G)]:db.add(q,'eth',role,a,'test')
            db.put(q,'feed:markets',[{'market':'KRW-ETH'}])
            db.put(q,'feed:wallet',[{'currency':'ETH'}])
            db.put(q,'feed:networks',[dict(net_type='ETH',network_name='Ethereum')])
            db.put(q,'feed:tick',[dict(market='KRW-USDT',trade_price=1400)])
            db.put(q,'feed:alpha',[dict(chainId=1,contractAddress=T,symbol='LIT',name='LIT')])
        with patch.object(markets,'labels',return_value={}):self.m=markets.Markets(self.conn)

    def pair(self,pair=(10,79990),symbol='LIT',**kw):
        self.m.alpha['eth',T].update(symbol=symbol,name=symbol)
        node=Node(pair,symbol,**kw)
        logs=[[n,0,word(n),A,B,str(node.amounts[n-10]),n*100] for n in (10,11)]
        tests,pairs=reverse.find_pairs(logs,[],item(symbol),{},D(30000))
        self.assertEqual((len(tests),len(pairs)),(1,1))
        return reverse.validate(node,self.m,item(symbol),W,*pairs[0],set(),D(30000))[0]

    def test_lit_and_opg(self):
        for p,s,total in [((10,79990),'LIT','80000'),((100,1199900),'OPG','1200000')]:
            e=self.pair(p,s)
            self.assertEqual(e['amount'],total)
            self.assertEqual(e['krw'],str(int(total)*1400)+'.00')
            self.assertTrue(e['verified'])

    def foreign_pair(self,pair=(10,109990)):
        self.m.set_upbit_markets(['KRW-ETH','USDT-REZ'])
        self.m.alpha['eth',T].update(symbol='REZ',name='REZ')
        node=Node(pair,'REZ')
        meta=dict(item('REZ'),status='외화 전용',intel_score=81)
        logs=[[n,0,word(n),A,B,str(node.amounts[n-10]),n*100] for n in (10,11)]
        return node,meta,logs

    def test_foreign_floor_uses_bulk_alone_and_respects_stricter_run_floor(self):
        _,meta,logs=self.foreign_pair((10,99990))
        self.assertFalse(reverse.find_pairs(logs,[],meta,{},D(30000))[1])
        self.assertTrue(reverse.find_pairs(logs,[],item(),{},D(30000))[1])
        with patch.dict(os.environ,REVERSE_FOREIGN_MIN_USD='99990'):
            self.assertTrue(reverse.find_pairs(logs,[],meta,{},D(30000))[1])
            self.assertFalse(reverse.find_pairs(logs,[],meta,{},D(100000))[1])
            frozen=dict(meta,min_usd='100000')
            self.assertFalse(reverse.find_pairs(logs,[],frozen,{},D(30000))[1])
        with patch.dict(os.environ,REVERSE_FOREIGN_MIN_USD='0'):
            with self.assertRaises(ValueError):
                reverse.find_pairs(logs,[],meta,{},D(30000))

    def test_foreign_rechecks_final_price_and_market_before_alert(self):
        node,meta,logs=self.foreign_pair()
        self.assertTrue(reverse.find_pairs(logs,[],meta,{},D(30000))[1])
        node.http.request.return_value['pairs'][0]['priceUsd']='0.90'
        self.assertIsNone(reverse.validate(node,self.m,meta,W,*logs,set(),D(30000))[0])
        node.http.request.return_value['pairs'][0]['priceUsd']='1'
        with patch.dict(os.environ,INTEL_KRW_MIN_SCORE='82'):
            self.assertIsNone(reverse.validate(node,self.m,meta,W,*logs,set(),D(30000))[0])
        self.m.set_upbit_markets(['KRW-REZ','USDT-REZ'])
        self.assertIsNone(reverse.validate(node,self.m,meta,W,*logs,set(),D(30000))[0])

    def foreign_watch(self):
        node,meta,logs=self.foreign_pair()
        event,_=reverse.validate(node,self.m,meta,W,*logs,set(),D(30000))
        self.assertEqual((event['bulk_usd'],event['min_usd']),('109990','100000'))
        with self.conn:
            reverse.register(Engine(self.conn,'eth',self.m),event)
        record=self.conn.execute("SELECT * FROM alerts WHERE track='T3'").fetchone()
        self.assertEqual(json.loads(record['detail'])['status'],'외화 전용')
        self.assertIn('원화 승격 후보(외화 전용)',record['reason'])
        self.assertIn('원화 승격 후보(외화 전용)',self.conn.execute(
            "SELECT source FROM wallets WHERE role='reverse_watch'").fetchone()[0])
        return Engine(self.conn,'eth',self.m)

    def test_foreign_watch_promotes_on_verified_gas(self):
        eng=self.foreign_watch()
        eng.process([dict(src=G,dst=B,asset='ETH',idx=-1,ts=1200,tx=word(12),token='',
                          nonce=1,code=False,amount='0.000055')],12,1200,checkpoint=False)
        self.assertEqual(self.grades(),['HIGH','CRITICAL'])
        reason=self.conn.execute("SELECT reason FROM alerts WHERE grade='CRITICAL' AND track='T3'").fetchone()[0]
        self.assertIn('원화 승격 후보(외화 전용)',reason)

    def test_foreign_watch_export_labels_market_separately_from_watch_status(self):
        self.foreign_watch()
        with TemporaryDirectory() as folder:
            dashboard._early_tables(self.conn,Path(folder))
            row,=json.loads((Path(folder)/'reverse_watch.json').read_text())
            self.assertEqual(row['status'],'watching')
            self.assertEqual(row['kind'],'원화 승격 후보(외화 전용)')
            self.assertIn('원화 승격 후보(외화 전용)',row['reason'])
            self.assertEqual(row['detail']['status'],'외화 전용')

    def test_krw_listing_blocks_foreign_watch_promotion(self):
        eng=self.foreign_watch()
        self.m.set_upbit_markets(['KRW-REZ','USDT-REZ'])
        eng.process([dict(src=G,dst=B,asset='ETH',idx=-1,ts=1200,tx=word(12),token='',
                          nonce=1,code=False,amount='0.000055')],12,1200,checkpoint=False)
        self.assertEqual(self.grades(),['HIGH'])

    def test_activity_contract_and_forgery(self):
        for kw in (dict(nonce=6),dict(code='0xaf'),dict(fake=True)):
            self.assertIsNone(self.pair(**kw))
        self.assertTrue(self.pair(nonce=5))

    def test_rounding_cluster_and_time(self):
        d=item()
        test=[2,0,word(2),J,B,'10000000',800]
        bulk=[11,0,word(11),A,B,'79990000000',1100]
        clusters={A:'team',J:'team'}
        def matches(v,src=clusters,min_usd=30000):
            return reverse.find_pairs([v],[test],d,src,D(min_usd))[1]
        self.assertTrue(matches(bulk))
        self.assertFalse(matches(bulk,{}))
        self.assertFalse(matches(bulk,min_usd=80000))
        self.assertFalse(matches(bulk[:5]+['79989999999',1100]))
        self.assertFalse(matches(bulk[:-1]+[800+30*86400+1]))
        self.assertFalse(matches(bulk[:2]+[word(2)]+bulk[3:]))
        self.assertEqual(reverse.sender_reason(200000,1000,10**12,6,'1'),'')

    def watched(self):
        e=self.pair()
        eng=Engine(self.conn,'eth',self.m)
        with self.conn:
            self.assertEqual(reverse.register(eng,e),1)
            self.assertEqual(reverse.register(eng,e),0)
        self.assertEqual(self.grades(),['HIGH'])
        return Engine(self.conn,'eth',self.m)
    def grades(self):
        return [x[0]for x in self.conn.execute("select grade from alerts where track='T3' order by ts")]
    def test_gas_promotion_once(self):
        eng=self.watched()
        for j,src,amt in [(12,H,'0.12'),(13,G,'0.000055'),(14,G,'0.000055')]:
            eng.process([dict(src=src,dst=B,asset='ETH',idx=-1,ts=j*100,tx=word(j),token='',
                              nonce=1,code=False,amount=amt)],j,j*100,checkpoint=False)
            if j==12:self.assertEqual(self.grades(),['HIGH'])
        self.assertEqual(self.grades(),['HIGH','CRITICAL'])
        self.assertEqual(self.conn.execute('select status from reverse_watch').fetchone()[0],'critical')
    def test_same_token_sender_sweep(self):
        eng=self.watched()
        for j,who in [(12,A),(13,B)]:
            eng.process([dict(src=B,dst=H,asset='LIT',idx=3,ts=j*100,tx=word(j),token=T,
                        tx_from=who,verified=True,amount='80000')],j,j*100,checkpoint=False)
            if j==12:self.assertEqual(self.grades(),['HIGH'])
        self.assertEqual(self.grades(),['HIGH','CRITICAL'])
    def test_live_engine_sees_new_manual_watch_and_orders_same_block_gas(self):
        from monitor import scanner
        live=Engine(self.conn,'eth',self.m)
        e=self.pair()
        e['tx_index']=1
        with self.conn:
            reverse.register(Engine(self.conn,'eth',self.m),e)
        gas=dict(to=B,value=hex(55000000000000),input='0x',**{'from':G})
        txs=[dict(gas,hash=word(100)),{'from':A,'to':T,'hash':word(11),'value':'0x0'},dict(gas,hash=word(101))]
        rpc=Mock()
        rpc.batch.side_effect=[[dict(blockHash=word(111),transactionHash=word(i),status='0x1',logs=[])
                                for i in (100,101)],['0x1','0x']]
        block=dict(number='0xb',hash=word(111),timestamp=hex(1100),transactions=txs)
        es=scanner.evm_events(rpc,live,block,[])
        self.assertIn((B,T),live.tokens)
        live.process(es[:1],11,1100,checkpoint=False)
        self.assertEqual(self.grades(),['HIGH'])
        live.process(es[1:],11,1100,checkpoint=False)
        self.assertEqual(self.grades(),['HIGH','CRITICAL'])
    def test_resume(self):
        info=dict(tokens=[item(),dict(item(),token=J)],windows={'eth':W})
        calls=[]
        def acquire(conn,run,c,tokens,w,http,rpc):
            calls.append(tokens)
            with conn:
                for t in tokens:
                    conn.execute("insert or ignore into reverse_pages values(?,?,?,?,?,?,?)",
                                 (run,c,t,w['lo'],w['hi'],'sqd',b''))
        original=reverse.process_token
        def stop(conn,run,r,*args):
            if r['token']==J:raise KeyboardInterrupt()
            return original(conn,run,r,*args)
        with patch.object(markets,'refresh',return_value=(self.m,[])),patch.object(reverse,'plan',return_value=info),\
             patch.object(reverse,'acquire',side_effect=acquire):
            with patch.object(reverse,'process_token',side_effect=stop):
                self.assertEqual(reverse.execute(self.conn),130)
            self.assertEqual(reverse.execute(self.conn,resume=True),0)
            self.assertEqual(reverse.execute(self.conn,resume=True),0)
        self.assertEqual(calls,[[T,J],[J]])
        self.assertEqual(self.conn.execute("select count(*) from reverse_items where status='done'").fetchone()[0],2)
    def test_backoff_throttle_and_cap(self):
        waits=[]
        h=SlowHTTP(cap=600,rps=5,sleep=waits.append)
        h.key='synthetic'
        h._send=Mock(side_effect=[(429,None,b''),(529,None,b''),TimeoutError(),(429,None,b''),
                                  (200,None,b'{"id":1,"result":{}}')])
        h.transfers('eth',{})
        self.assertEqual(waits[::2],[5,15,45,90])
        self.assertTrue(all(1.25<=x<=1.5 for x in waits[1::2]))
        self.assertEqual(h.stats['429'],2)
        with self.assertRaises(Paused):h.transfers('eth',{})
        self.assertEqual(h.stats['cu'],600)
        self.assertEqual(h._send.call_count,5)
    def test_retry_after_and_403(self):
        waits=[]
        h=SlowHTTP(sleep=waits.append)
        h._send=Mock(side_effect=[(429,'120',b''),(403,None,b'')])
        for _ in range(2):
            with self.assertRaises(Unavailable):h.request('https://example.invalid/test')
        self.assertEqual(waits[0],120)
        self.assertEqual(h._send.call_count,2)
    def test_sources_skip_offline_and_wrapped(self):
        self.m.alpha.update({('eth',J):dict(symbol='AAA',offline=True),('eth',H):dict(symbol='WETH')})
        self.m.custom['reverse']=[dict(chain='eth',token=G,symbol='TEST')]
        self.assertEqual({t for c,t,r in sources.shortlist(self.m)},{T,G})
    def test_page_resume_and_empty_terminal(self):
        with self.conn:
            self.conn.execute("insert into reverse_pages values(?,?,?,?,?,?,?)",(1,'eth',T,10,10,'sqd',b''))
        with patch.object(sources,'block',return_value=(100,word(12))),patch.object(sources,'sqd',return_value=(12,[]))as f:
            sources.acquire(self.conn,1,'eth',[T],W,SlowHTTP(),Node())
        self.assertEqual(f.call_args.args[3],11)
        self.assertEqual(list(sources.staged(self.conn,1,'eth',T,W)),[])

    def test_prior_sqlite_and_fresh_log_same_wallet(self):
        prior=self.conn.execute('SELECT 2,0,?,?,?,?,800',(word(2),J,B,'10000000'))
        extra=[3,0,word(3),J,B,'9000000',900]
        bulk=[11,0,word(11),A,B,'79990000000',1100]
        _,pairs=reverse.find_pairs([extra,bulk],prior,item(),{A:'team',J:'team'},D(30000))
        self.assertEqual(pairs[0][0][2],word(2))

    def test_independent_prior_alert_key(self):
        e=self.pair()
        eng=Engine(self.conn,'eth',self.m)
        with self.conn:
            eng.skip(e,'앞선 트랙','보류')
            reverse.register(eng,e)
        row=self.conn.execute('select a.track,a.grade,w.idx from reverse_watch w join alerts a on a.id=w.alert').fetchone()
        self.assertEqual(tuple(row),('T3','HIGH',0))

    def test_transfer_pagination_raw_integer(self):
        h=Mock()
        v=dict(blockNum='0xa',uniqueId=word(4)+':log:0x3',rawContract=dict(address=T,value=hex(2**90+1)),
               hash=word(4),metadata=dict(blockTimestamp='2026-12-30T00:00:00.000Z'),to=B,**{'from':A})
        h.transfers.side_effect=[dict(transfers=[v],pageKey='next'),dict(transfers=[])]
        rows=sources.transfers(h,'eth',[T],10,11)
        self.assertEqual(rows[0][1:7],(10,3,word(4),A,B,str(2**90+1)))
        self.assertEqual(h.transfers.call_count,2)

    def test_rpc_errors_not_counted_twice(self):
        h=SlowHTTP(sleep=lambda _:None)
        h._send=Mock(return_value=(200,None,b'{"error":{"code":-32601}}'))
        with self.assertRaises(Unavailable):
            h.request('https://example.invalid/rpc',{'method':'eth_getLogs'})
        self.assertEqual((h.stats['rpc'],h.stats['requests'],h.stats['rpc_jsonrpc']),(1,1,1))

    def test_mixed_source_checkpoint_and_registration(self):
        node=Node()
        data=[[n,0,word(n),A,B,str(node.amounts[n-10]),n*100] for n in (10,11)]
        with self.conn:
            self.conn.execute('insert into reverse_items(run,chain,token) values(?,?,?)',(1,'eth',T))
            for lo,hi,rows,source in [(10,10,data[:1],'sqd'),(11,12,data[1:],'rpc')]:
                self.conn.execute('insert into reverse_pages values(?,?,?,?,?,?,?)',
                    (1,'eth',T,lo,hi,source,zlib.compress(pack(rows).encode())))
        self.assertEqual(reverse.process_token(self.conn,1,item(),W,self.m,node,D(30000)),1)
        record=self.conn.execute('select * from reverse_items').fetchone()
        self.assertEqual(json.loads(record['info'])['sources'],dict(sqd=1,rpc=2))
        self.assertEqual((record['status'],record['logs'],record['hits']),('done',2,1))
        self.assertEqual(self.conn.execute('select count(*) from reverse_pages').fetchone()[0],0)

    def test_archive_must_match_original_unrounded_amount(self):
        values=[10,0,word(10),A,B,str(10**28+1),1234]
        with self.conn:
            self.conn.execute('insert into reverse_pages values(?,?,?,?,?,?,?)',
                (1,'bsc',T,10,10,'alchemy',zlib.compress(pack([values]).encode())))
        h=SlowHTTP(sleep=lambda _:None)
        h.request=Mock(return_value={'result':'0x38'})
        correct=(T,*values[:-1],None)
        wrong=correct[:-2]+(str(10**28),None)
        with patch.object(sources,'rpc_logs',side_effect=[[wrong],[correct]]):
            name,node,width=next(sources.archives(self.conn,1,[T],h))
        self.assertEqual(name,sources.BSC_LOGS[1][0])
        self.assertEqual(h.stats['disabled_'+sources.BSC_LOGS[0][0]],1)

    def test_no_silent_gap_or_repeated_page(self):
        with self.conn:
            self.conn.execute("insert into reverse_pages values(?,?,?,?,?,?,?)",(1,'eth',T,11,12,'sqd',b''))
        with self.assertRaises(Unavailable):
            list(sources.staged(self.conn,1,'eth',T,W))
        h=Mock()
        h.transfers.return_value=dict(transfers=[],pageKey='repeated')
        with self.assertRaises(Unavailable):
            sources.transfers(h,'eth',[T],10,11)

    def test_failure_never_copies_url_or_reply_into_checkpoint(self):
        from contextlib import redirect_stdout
        from io import StringIO
        h=SlowHTTP(sleep=lambda _:None)
        h.key='synthetic_secret_marker'
        foreign={'error':{'code':-32602,'message':'https://example.invalid/'+h.key}}
        h._send=Mock(return_value=(200,None,pack(foreign).encode()))
        def failure(*args):
            h.transfers('eth',{})
        capture=StringIO()
        with redirect_stdout(capture),patch.object(markets,'refresh',side_effect=failure):
            self.assertEqual(reverse.execute(self.conn,http=h),2)
        text=capture.getvalue()+' '.join(self.conn.iterdump())
        self.assertNotIn(h.key,text)
        self.assertNotIn('example.invalid',text)
        self.assertEqual(self.conn.execute('select status from reverse_runs').fetchone()[0],'paused')
        self.assertEqual(h.stats['cu'],120)

    def test_cu_pause_before_billing_and_later_resume(self):
        meta=item()
        info=dict(tokens=[meta],windows={'eth':W})
        h=SlowHTTP(cap=119,sleep=lambda _:None)
        h.key='synthetic'
        h._send=Mock()
        def stage(conn,run,c,tokens,w,http,rpc):
            http.transfers('eth',{})
            with conn:
                conn.execute('insert into reverse_pages values(?,?,?,?,?,?,?)',
                             (run,c,T,w['lo'],w['hi'],'alchemy',b''))
        with patch.object(markets,'refresh',return_value=(self.m,[])),patch.object(reverse,'plan',return_value=info),\
             patch.object(reverse,'acquire',side_effect=stage):
            self.assertEqual(reverse.execute(self.conn,http=h),2)
            h._send.assert_not_called()
            self.assertEqual(self.conn.execute('select status from reverse_items').fetchone()[0],'queued')
            second=SlowHTTP(cap=120,sleep=lambda _:None)
            second.key='synthetic'
            second._send=Mock(return_value=(200,None,b'{"id":1,"result":{}}'))
            self.assertEqual(reverse.execute(self.conn,resume=True,http=second),0)
        record=self.conn.execute('select * from reverse_runs').fetchone()
        self.assertEqual((record['status'],json.loads(record['stats'])['cu']),('done',120))
