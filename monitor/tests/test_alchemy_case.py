"""No network or real credentials in these tests."""
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch, Mock
from monitor.config import ALCHEMY_KEY_ENV
from monitor.oneshot import alchemy
from monitor.oneshot.alchemy_ledger import AXFAKE, identify, check_amount
from monitor.oneshot.followup_graph import gas_amount
from monitor.oneshot.transfers import history

A='0x'+'ab'*20
T='0x'+'cd'*20
def fake():
    return alchemy.Client.__new__(alchemy.Client)

class AlchemyChecks(unittest.TestCase):
    def test_zero_balance_and_error_are_distinct(self):
        cli=fake()
        cli.call=Mock(return_value=(200,'ok',dict(address=A,tokenBalances=[
          dict(contractAddress=T,tokenBalance='0x0'),dict(contractAddress=A,error='unknown')],pageKey='next')))
        self.assertEqual(cli.page('eth',A),(200,'ok',[(T,'0'),(A,None)],'next'))
        cli.page('eth',A,'next')
        self.assertEqual(cli.call.call_args.args[-1][-1],{'pageKey':'next'})

    def test_reject_address_mismatch(self):
        cli=fake()
        cli.call=Mock(return_value=(200,'ok',dict(address=T,tokenBalances=[])))
        self.assertEqual(cli.page('eth',A)[1],'invalid_page')

    def test_http_error_redaction(self):
        with tempfile.TemporaryDirectory()as td, patch.object(alchemy,'OUT',Path(td)), patch.dict(os.environ,{ALCHEMY_KEY_ENV:'mock_credential_only'}):
            client=alchemy.Client()
            with patch.object(alchemy.http.client,'HTTPSConnection')as conn:
                conn.return_value.request.side_effect=RuntimeError(client.key)
                reply=client.call('base','eth_chainId',[])
            client.f.close()
            audit=(Path(td)/'token-http.jsonl').read_text()
            self.assertNotIn(client.key,repr(reply)+audit)
            self.assertNotIn('https',audit)
            self.assertEqual(json.loads(audit)[-1],'RuntimeError')

    def test_earliest_inbound(self):
        cli=fake()
        def transfer(b):
            return dict(rawContract=dict(address=T,value='0x01'),blockNum=hex(b),hash='0x'+'ba'*32,to=A,metadata=dict(blockTimestamp='2026-10-01T00:00:00Z'),**{'from':T})
        cli.call=Mock(return_value=(200,'ok',dict(transfers=[transfer(3),transfer(8)])))
        v=history(cli,'eth',A,{T},12)
        self.assertEqual(v['values'][T][0],3)
        self.assertNotIn('pageKey',v)

    def test_reject_nonmonotonic_history(self):
        cli=fake()
        def event(n):
            return dict(rawContract=dict(address=T,value='0x01'),blockNum=hex(n),hash='0x'+'ba'*32,to=A,metadata=dict(blockTimestamp='2026-10-01T00:00:00Z'),**{'from':T})
        cli.call=Mock(return_value=(200,'ok',dict(transfers=[event(8),event(3)])))
        self.assertNotEqual(history(cli,'eth',A,{T},12)['error'],'ok')

    def test_erc20_validation(self):
        self.assertTrue(check_amount(dict(decimals=0,supply_raw='1'),'1'))
        self.assertFalse(check_amount(dict(decimals=18,supply_raw='1'),'2'))
        self.assertFalse(check_amount(dict(decimals=None,supply_raw='1'),'1'))

    def test_same_symbol_not_identity(self):
        m=SimpleNamespace(markets={'O'},deny={})
        self.assertEqual(identify(m,'base','0x182fa643e5f29d5eca75e7b9cf9336a3fe4620b2',dict(asset='O',name='o1.exchange'))[0],'기지원')
        for t in AXFAKE:self.assertEqual(identify(m,'base',t,dict(asset='AXIS'))[0],'스팸 의심')

    def test_chain_gas(self):
        self.assertTrue(gas_amount('kaia','0.0017875'))
        self.assertFalse(gas_amount('eth','0.12'))
        self.assertTrue(gas_amount('arb','0.000001375'))
