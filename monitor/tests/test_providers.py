"""Offline CU accounting, account-wide throttling and provider selection."""
from concurrent.futures import ThreadPoolExecutor
from email.utils import formatdate
import json
import os
from threading import Event
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlsplit

from monitor import providers as p, runner
from monitor.config import ALCHEMY_KEY_ENV


ETH='https://eth-mainnet.g.alchemy.com'
BASE='https://base-mainnet.g.alchemy.com'
ADDRESS='0x'+'a'*40


class Reply:
    def __init__(self,status=200,body=None,retry=''):
        self.status=status
        self.raw=json.dumps(body if body is not None else {'result':'ok'}).encode()
        self.retry=retry

    def read(self,limit=None):
        return self.raw[:limit]

    def getheader(self,name,default=''):
        return self.retry if name=='Retry-After' else default


class BudgetTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ,{},clear=True))
        self.enterContext(patch.object(p.HTTP,'buckets',{}))
        self.enterContext(patch.object(p.HTTP,'cooldown',{}))
        self.clock=self.enterContext(patch.object(p,'time'))
        self.clock.time.return_value=1000
        self.clock.monotonic.return_value=10
        self.clock.sleep.side_effect=self.advance
        self.conn=self.enterContext(patch.object(p.http.client,'HTTPSConnection')).return_value
        self.conn.sock=None
        self.conn.getresponse.return_value=Reply()

    def advance(self,seconds):
        self.clock.monotonic.return_value+=seconds

    def test_estimated_cu_for_single_and_batched_methods(self):
        methods=['alchemy_getAssetTransfers','eth_getLogs','eth_call','alchemy_getTokenBalances','eth_chainId']
        calls=[p.RPC.body(m,[]) for m in methods]
        self.assertEqual([p._cost(call) for call in calls],[120,75,26,26,20])
        self.assertEqual(p._cost(calls),267)
        with patch.object(p.Bucket,'take',return_value=0) as debit:
            p.HTTP().request(BASE,calls)
            debit.assert_called_once_with(267)

    def test_account_budget_is_shared_across_clients_and_chains(self):
        eth,base=p.HTTP(),p.HTTP()
        eth.request(ETH,p.RPC.body('alchemy_getAssetTransfers',[]))
        base.request(BASE,p.RPC.body('eth_getLogs',[]))
        self.assertEqual(set(p.HTTP.buckets),{'__alchemy__'})
        bucket=p.HTTP.buckets['__alchemy__']
        self.assertEqual((bucket.rate,bucket.tokens),(200,5))
        base.request(BASE,p.RPC.body('eth_call',[]))
        self.clock.sleep.assert_called_once_with(1)
        self.assertEqual(base.waits,1)

    def test_six_workers_reserve_against_one_rolling_second(self):
        # Freeze the clock to model a simultaneous burst. All 6 calls reserve
        # before any sleeper advances wall time.
        self.clock.sleep.side_effect=None
        with ThreadPoolExecutor(6) as pool:
            jobs=[pool.submit(p.HTTP().request,host,p.RPC.body('eth_getLogs',[]))
                  for host in (ETH,BASE)*3]
            for job in jobs:
                job.result(timeout=3)
        self.assertEqual(sorted(c.args[0] for c in self.clock.sleep.call_args_list),[1,1,2,2])
        self.assertEqual(self.conn.request.call_count,6)

    def test_retry_charged_again_but_unrelated_host_uses_rps(self):
        self.conn.getresponse.side_effect=[Reply(502),Reply(),Reply()]
        with patch.object(p.Bucket,'take',return_value=0) as debit:
            p.HTTP().request(ETH,p.RPC.body('eth_getLogs',[]))
            p.HTTP().request('https://notg.alchemy.com',p.RPC.body('eth_getLogs',[]))
        self.assertEqual([call.args[0] for call in debit.call_args_list],[75,75,1])
        self.assertEqual(p.HTTP.buckets['notg.alchemy.com'].rate,4)

    def test_low_rate_oversize_call_waits_without_deadlock(self):
        os.environ['ALCHEMY_CUPS']='30'
        http=p.HTTP()
        for _ in range(2):
            http.request(ETH,p.RPC.body('alchemy_getAssetTransfers',[]))
        self.assertEqual(http.requests,2)
        self.assertEqual([c.args[0] for c in self.clock.sleep.call_args_list],[3,4])

    def test_cups_range(self):
        for value in (29,5001):
            os.environ['ALCHEMY_CUPS']=str(value)
            with self.assertRaises(ValueError):
                p.HTTP().request(ETH,{})
        os.environ['ALCHEMY_CUPS']='5000'
        p.HTTP().request(BASE,{})
        self.assertEqual(p.HTTP.buckets['__alchemy__'].rate,5000)

    def test_account_429_stops_other_chain_but_not_public_node(self):
        self.conn.getresponse.side_effect=[Reply(429),Reply(),Reply()]
        eth,base=p.HTTP(),p.HTTP()
        with self.assertRaisesRegex(RuntimeError,'429'):
            eth.request(ETH,{})
        self.assertEqual(p.HTTP.cooldown,{'__alchemy__':40})
        with self.assertRaisesRegex(RuntimeError,'cooldown'):
            base.request(BASE,{})
        self.assertEqual((eth.requests,eth.failures,base.requests),(1,1,0))
        base.request('https://public.example',{})
        self.advance(30)
        base.request(BASE,{})
        self.assertEqual(self.conn.request.call_count,3)

    def test_retry_after_and_longest_active_pause(self):
        for value,expected in [('bad',30),('49',49),('5000',600),(formatdate(1090,usegmt=True),90)]:
            with self.subTest(value=value):
                p.HTTP.cooldown.clear()
                self.conn.getresponse.return_value=Reply(429,retry=value)
                with self.assertRaises(RuntimeError):
                    p.HTTP().request(BASE,{})
                self.assertEqual(p.HTTP.cooldown['__alchemy__'],10+expected)
                p.HTTP()._pause('__alchemy__',Reply(429,retry='2'),30)
                self.assertEqual(p.HTTP.cooldown['__alchemy__'],10+expected)

    def test_rpc_quota_errors_block_the_entire_batch_and_all_chains(self):
        for reply in (Reply(body={'error':{'code':429}}),Reply(body={'code':429,'message':'busy'}),
                      Reply(body={'error':{'message':'Throughput exceeded'}}),
                      Reply(body=[{'result':1},{'result':None,'error':{'message':'Exceeds compute units per second'}}]),
                      Reply(400,{'error':'COMPUTE UNITS exceeded'})):
            p.HTTP.cooldown.clear()
            self.conn.getresponse.return_value=reply
            http=p.HTTP()
            with self.assertRaises(RuntimeError):
                http.request(ETH,{})
            with self.assertRaisesRegex(RuntimeError,'cooldown'):
                p.HTTP().request(BASE,{})
            self.assertEqual((http.failures,http.requests),(1,1))

    def test_ordinary_revert_or_host_denial_does_not_pause_other_chains(self):
        self.conn.getresponse.side_effect=[Reply(body={'error':{'code':3,'message':'execution reverted'}}),
                                           Reply(403),Reply()]
        with self.assertRaisesRegex(RuntimeError,'revert'):
            p.HTTP().request(ETH,{})
        with self.assertRaisesRegex(RuntimeError,'403'):
            p.HTTP().request(ETH,{})
        self.assertNotIn('__alchemy__',p.HTTP.cooldown)
        self.assertEqual(p.HTTP().request(BASE,{}),{'result':'ok'})

    def test_waiting_worker_rechecks_pause_before_sending(self):
        # ETH spends 120 CU and is still in flight when Base reserves another 120.
        sent,release=Event(),Event()
        def reply():
            sent.set()
            if not release.wait(3):
                raise TimeoutError
            return Reply(429)
        self.conn.getresponse.side_effect=reply
        call=p.RPC.body('alchemy_getAssetTransfers',[])
        with ThreadPoolExecutor(1) as pool:
            first=pool.submit(p.HTTP().request,ETH,call)
            self.assertTrue(sent.wait(3))
            def during_wait(seconds):
                release.set()
                with self.assertRaisesRegex(RuntimeError,'429'):
                    first.result(timeout=3)
                self.advance(seconds)
            self.clock.sleep.side_effect=during_wait
            with self.assertRaisesRegex(RuntimeError,'cooldown'):
                p.HTTP().request(BASE,call)
        self.assertEqual(self.conn.request.call_count,1)

    def test_mid_batch_limit_discards_partial_results_before_public_fallback(self):
        os.environ.update(ALCHEMY_PRIMARY='1',ALCHEMY_BATCH_MAX='2')
        rpc=p.RPC('eth',p.HTTP())
        rpc.urls=[ETH,'https://public.example']
        chain=Reply(body={'result':'0x1'})
        self.conn.getresponse.side_effect=[
            chain,Reply(body=[{'id':i,'result':'partial'} for i in range(2)]),Reply(429),
            chain,Reply(body=[{'id':i,'result':i} for i in (2,0,1)])]
        self.assertEqual(rpc.batch([('eth_call',[])]*3),[0,1,2])
        self.assertEqual(rpc.urls[0],'https://public.example')
        self.assertEqual(p.HTTP.cooldown,{'__alchemy__':40})
        with self.assertRaisesRegex(RuntimeError,'cooldown'):
            p.HTTP().request(BASE,{})

    def test_errors_never_echo_transport_or_provider_detail(self):
        self.conn.getresponse.side_effect=[RuntimeError('private-marker'),Reply(body={'error':{
            'code':-32000,'message':'private-marker throughput'}})]
        client=p.HTTP()
        for _ in range(2):
            with self.assertRaises(RuntimeError) as failure:
                client.request(ETH,{},tries=1)
            self.assertNotIn('private-marker',str(failure.exception))
            self.assertNotIn('private-marker',str(client.errors))


class Nodes:
    """Record only hostnames and call IDs. Deliberately return batches in reverse order."""
    def __init__(self):
        self.down=False
        self.hosts=[]
        self.groups=[]

    def request(self,url,body,**kwargs):
        host=urlsplit(url).hostname
        self.hosts.append(host)
        if self.down and not host.endswith('.g.alchemy.com'):
            raise RuntimeError('unavailable')
        if isinstance(body,list):
            self.groups.append((host,[c['id'] for c in body]))
            return [dict(id=c['id'],result=c['id']) for c in reversed(body)]
        return {'result':'0x1' if body['method']=='eth_chainId' else '0x80'}


class RoutingTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ,{ALCHEMY_KEY_ENV:'fixture'},clear=True))
        self.nodes=Nodes()

    def test_fallback_never_displaces_public_rpc_after_recovery(self):
        for primary in ('0','true'):
            os.environ['ALCHEMY_PRIMARY']=primary
            rpc=p.RPC('eth',self.nodes)
            self.assertEqual(rpc.urls[:-1],rpc.spec['urls'])
            self.nodes.down=True
            self.assertEqual(rpc.call('eth_blockNumber',[]),'0x80')
            self.assertEqual(self.nodes.hosts[-1],urlsplit(ETH).hostname)
            self.assertEqual(rpc.urls[0],rpc.spec['urls'][0])
            self.nodes.down=False
            rpc.call('eth_blockNumber',[])
            self.assertEqual(self.nodes.hosts[-1],urlsplit(rpc.spec['urls'][0]).hostname)

    def test_explicit_primary_and_custom_alchemy_endpoint(self):
        os.environ['ETH_RPC_URL']=ETH
        rpc=p.RPC('eth',self.nodes)
        self.assertEqual(rpc.urls[0],rpc.spec['urls'][0])
        os.environ['ALCHEMY_PRIMARY']='1'
        rpc=p.RPC('eth',self.nodes)
        rpc.call('eth_blockNumber',[])
        self.assertEqual(self.nodes.hosts,[urlsplit(ETH).hostname]*2)

    def test_world_public_route_precedes_managed_route_on_same_host(self):
        rpc=p.RPC('world',self.nodes)
        self.assertTrue(all(url in rpc.urls[:-1] for url in rpc.spec['urls']))
        self.assertTrue(rpc.urls[-1]==rpc.alchemy_url)
        self.assertFalse(p._alchemy(urlsplit(rpc.urls[0]).hostname))

    def test_split_batches_preserve_allowed_reverts_and_detect_missing_ids(self):
        os.environ.update(ALCHEMY_PRIMARY='1',ALCHEMY_BATCH_MAX='2')
        http=Mock()
        rpc=p.RPC('eth',http)
        calls=[p.RPC.body('eth_call',[],i) for i in range(3)]
        http.request.side_effect=[
            [{'id':1,'result':8},{'id':0,'result':7}],
            [{'id':2,'error':{'message':'execution reverted'}}],
            [{'id':0,'result':7},{'id':0,'result':7}]]
        self.assertEqual(rpc._batch_at(ETH,calls,True,True),[7,8,None])
        with self.assertRaisesRegex(RuntimeError,'incomplete batch'):
            rpc._batch_at(ETH,calls,True,True)

    def test_public_batch_intact_and_fallback_split_preserves_order(self):
        calls=[('eth_call',[]) for _ in range(12)]
        rpc=p.RPC('eth',self.nodes)
        self.assertEqual(rpc.batch(calls),list(range(12)))
        self.assertEqual([len(ids) for _,ids in self.nodes.groups],[12])
        self.nodes.down=True
        self.nodes.groups.clear()
        self.assertEqual(rpc.batch(calls),list(range(12)))
        self.assertEqual([len(ids) for _,ids in self.nodes.groups],[5,5,2])
        self.assertTrue(all(host==urlsplit(ETH).hostname for host,_ in self.nodes.groups))

    def test_batch_respects_both_configured_limit_and_cu_sum(self):
        os.environ.update(ALCHEMY_PRIMARY='1',ALCHEMY_BATCH_MAX='3')
        rpc=p.RPC('eth',self.nodes)
        rpc.batch([('eth_call',[])]*7)
        self.assertEqual([len(ids) for _,ids in self.nodes.groups],[3,3,1])
        self.nodes.groups.clear()
        rpc.batch([('eth_getLogs',[])]*5)
        self.assertEqual([len(ids) for _,ids in self.nodes.groups],[2,2,1])

    def test_inventory_default_off_even_with_stale_page_and_primary_enabled(self):
        os.environ['ALCHEMY_PRIMARY']='1'
        client=Mock()
        client.request.side_effect=[{'items':[{'tokenAddress':ADDRESS}]},{'items':[]}]
        self.assertEqual(p.token_page(client,'eth',ADDRESS,{}),([ADDRESS],{}))
        os.environ['ALCHEMY_INVENTORY']='0'
        self.assertEqual(p.token_page(client,'base',ADDRESS,{'provider':'alchemy','pageKey':'old'}),([],{}))
        self.assertEqual([urlsplit(c.args[0]).hostname for c in client.request.call_args_list],
                         ['api.routescan.io','base.blockscout.com'])
        self.assertNotIn('old',client.request.call_args.args[0])
        self.assertFalse(runner._bsc_index())
        with self.assertRaises(RuntimeError):
            p.token_page(client,'bsc',ADDRESS,{})
        self.assertEqual(client.request.call_count,2)

    def test_inventory_opt_in_continues_keyset_pagination(self):
        os.environ['ALCHEMY_INVENTORY']='1'
        self.assertTrue(runner._bsc_index())
        self.assertTrue(p.alchemy_inventory('zksync'))
        client=Mock()
        client.request.side_effect=[{'result':'0x1'},{'result':{'tokenBalances':[
            {'contractAddress':ADDRESS,'tokenBalance':'0x1'}],'pageKey':'next'}},
            {'result':'0x1'},{'result':{'tokenBalances':[]}}]
        tokens,page=p.token_page(client,'eth',ADDRESS,{})
        self.assertEqual((tokens,page),([ADDRESS],{'provider':'alchemy','pageKey':'next'}))
        self.assertEqual(p.token_page(client,'eth',ADDRESS,page),([],{}))
        self.assertEqual([c.args[1]['method'] for c in client.request.call_args_list],
                         ['eth_chainId','alchemy_getTokenBalances']*2)
        self.assertEqual(client.request.call_args.args[1]['params'][-1],{'pageKey':'next'})

    def test_public_inventory_failure_does_not_enable_token_api(self):
        client=Mock()
        client.request.side_effect=RuntimeError('unavailable')
        with self.assertRaises(RuntimeError):
            p.token_page(client,'eth',ADDRESS,{})
        self.assertEqual([urlsplit(c.args[0]).hostname for c in client.request.call_args_list],
                         ['api.routescan.io','eth.blockscout.com'])
