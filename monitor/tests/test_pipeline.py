"""Integration across the provider/engine boundary, without network I/O."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from monitor import db, inventory, markets, notify, providers, scanner, verify
from monitor.engine import Engine
from monitor.config import NA

def addr(n):
    return '0x'+format(n,'040x')

def word(n):
    return '0x'+format(n,'064x')

def symbol(x):
    return '0x'+x.encode().hex().ljust(64,'0')

GAS, USER, HOT, TOKEN, SOURCE = map(addr,(10,11,12,13,14))


class Pipeline(unittest.TestCase):
    def setUp(self):
        for p in (patch.dict(os.environ,{},clear=True),patch('monitor.markets.labels',return_value={})):
            p.start()
            self.addCleanup(p.stop)
        self.conn=db.connect(':memory:')
        self.addCleanup(self.conn.close)
        with self.conn as c:
            db.add(c,'eth','gas',GAS,'test')
            db.add(c,'eth','hot',HOT,'test')
            db.put(c,'feed:wallet',[{'currency':'BTC','message':None},{'currency':'ABC','message':'에어드랍 코인'}])
            db.put(c,'feed:networks',[{'net_type':'ETH','network_name':'Ethereum'}])
            db.put(c,'feed:markets',[{'market':'KRW-ETH'}])
            db.put(c,'feed:alpha',[{'chainId':'56','contractAddress':TOKEN,'symbol':'DEF','name':'other'}])
        self.m=markets.Markets(self.conn)
        self.eng=Engine(self.conn,'eth',self.m)

    def test_actual_rpc_shapes_gas_then_token(self):
        h=Mock()
        h.http.request.return_value={'pairs':[]}
        tx={'from':GAS,'to':USER,'hash':word(1),'input':'0x','value':hex(55*10**12)}
        block={'number':'0x20','hash':word(32),'timestamp':hex(1000),'transactions':[tx]}
        h.batch.side_effect=[[dict(blockHash=word(32),transactionHash=tx['hash'],status='0x1',logs=[])],['0x0','0x']]
        first=scanner.evm_events(h,self.eng,block,[])
        self.eng.process(first,32,1000)
        tx={'from':USER,'to':TOKEN,'hash':word(2),'input':'0xa9059cbb','value':'0x0'}
        log={'topics':[verify.TRANSFER,word(11),word(12)],'data':word(40000),
             'address':TOKEN,'logIndex':hex(2),'transactionHash':word(2)}
        block.update(number=hex(33),timestamp=hex(1060),transactions=[tx],hash=word(33))
        h.batch.side_effect=[[dict(blockHash=word(33),transactionHash=word(2),status='0x1',logs=[log])],
                             ['0xff','0x'],[symbol('DEF'),symbol('New'),word(0),word(400000),
                                           word(40000),word(0),word(20),word(40020)]]
        events=scanner.evm_events(h,self.eng,block,[log])
        self.eng.process(events,33,1060)
        alert=self.conn.execute('SELECT * FROM alerts').fetchone()
        self.assertEqual((alert['grade'],alert['amount'],alert['token']),('CRITICAL','40000',TOKEN))
        self.assertIn('60초',alert['reason'])

    def test_invalid_parent_does_not_advance(self):
        self.eng.process([],30,0,word(30))
        h=Mock()
        h.batch.return_value=[dict(number=hex(31),transactions=[],parentHash=word(29))]
        h.get_logs.return_value=[]
        with self.assertRaisesRegex(RuntimeError,'부모'):
            scanner.evm_range(h,self.eng,31,31)
        self.assertEqual(self.conn.execute('SELECT cursor FROM chains').fetchone()[0],30)

    def test_atomic_outbox_and_no_repeat(self):
        with patch.dict(os.environ,{'TELEGRAM_BOT_TOKEN':'mock','TELEGRAM_CHAT_ID':'7',
                                    'DISCORD_WEBHOOK_URL':'https://discord.com/api/webhooks/0/fake'}):
            evt=dict(src=SOURCE,dst=USER,tx=word(55),ts=900,idx=1,asset='DEF',amount='50',
                     token=TOKEN,verified=True)
            db.add(self.conn,'eth','event',USER,'test')
            Engine(self.conn,'eth',self.m).process([evt],1,900)
            h=Mock()
            h.request.return_value={'ok':True}
            notify.flush(self.conn,h)
            notify.flush(self.conn,h)
            self.assertEqual(h.request.call_count,2)
            self.assertEqual(self.conn.execute("SELECT count(*) FROM delivery WHERE status='sent'").fetchone()[0],2)
            self.assertIn('KST',h.request.call_args_list[0].args[1]['text'])
            self.assertEqual(h.request.call_args_list[1].args[1]['allowed_mentions'],{'parse':[]})

    def test_mismatch_and_withdraw_only(self):
        e=dict(token=TOKEN,asset='DEF',name='Alpha old',krw='15',price='2',usd='2')
        self.m.check_identity('bsc',e)
        self.assertNotIn('krw',e)
        self.assertIn('identity_diff',e)
        self.assertTrue(self.m.exclude('eth',TOKEN,'ABC'))
        self.assertTrue(self.m.exclude('eth',TOKEN,'WETH'))
        self.assertFalse(markets.dex('eth',TOKEN,[dict(chainId='base',baseToken={'address':TOKEN},
                                                         liquidity={'usd':'27'})],None,'10'))

    def test_control_balances(self):
        self.eng.add(USER,'event',0,100,'test',USER)
        with self.conn as c:
            db.put(c,'group:eth:'+TOKEN+':50',[addr(n) for n in range(40,48)])
        rpc=Mock()
        rpc.batch.return_value=[symbol('DEF'),symbol('token'),word(1),word(500000),word(50)]
        rpc.http.request.return_value={'pairs':[]}
        with patch('monitor.guards.batch_balances',return_value=[50]*8):
            inventory.apply(rpc,self.eng,104,[(USER,TOKEN)],[50],'index')
        self.assertEqual(self.conn.execute('SELECT grade FROM alerts').fetchone()[0],'IGNORED')

    def test_multicall_and_cursor_resume(self):
        # ABI (bool,bytes)[] at offset 32, with 2 dynamic tuples.
        data='0x'+''.join(verify.word(i) for i in [32,2,64,192,1,64,32,17,0,64,0])
        self.assertEqual(verify.unpack(data,2),[17,None])
        with self.assertRaises(ValueError):
            verify.unpack(data[:180],2)
        for i in range(5):
            db.add(self.conn,'evm','event',addr(i+10),'test')
        rpc=Mock()
        with patch.dict(os.environ,{'MC_SIZE':'2'}),patch('monitor.inventory.batch_balances') as reader:
            reader.side_effect=lambda r,pairs,n:[0]*len(pairs)
            for n in [100,101,102]:
                inventory.alpha_step(rpc,Engine(self.conn,'bsc',self.m),n,1)
            pairs=[pair for call in reader.call_args_list for pair in call.args[1]]
            self.assertEqual(len(set(pairs)),5)
            self.assertIsNone(db.get(self.conn,'alpha_pass'))
            self.assertEqual(tuple(self.conn.execute('SELECT cursor,total,errors FROM jobs').fetchone()),(5,5,0))

    def test_bucket_and_failover(self):
        h=Mock()
        h.request.side_effect=[RuntimeError('down'),{'result':'0x1'},{'result':'0x44'}]
        rpc=providers.RPC('eth',h)
        rpc.urls=['https://first.example','https://second.example']
        self.assertEqual(rpc.call('eth_blockNumber',[]),'0x44')
        self.assertEqual(rpc.urls[0],'https://second.example')
        with patch('monitor.providers.time.monotonic',return_value=1),patch('monitor.providers.time.sleep') as sl:
            b=providers.Bucket(4)
            b.take()
            b.take()
            sl.assert_called_once_with(.25)

    def test_live_seed_shape_readonly(self):
        self.assertEqual(db.bootstrap(self.conn),{'deposit':3020,'event':2,'pool':42})
        self.assertEqual(self.conn.execute("SELECT count(*) FROM wallets WHERE role='pool_watch'").fetchone()[0],5)
