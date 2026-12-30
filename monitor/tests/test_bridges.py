"""Offline fixtures with explicit selectors and encoded JSON-RPC log data."""
import unittest

from monitor.bridges import is_bridge, parse_bridge
from monitor.config import NA


S = '0x' + '11'*20
R = '0x' + '22'*20
T = '0x' + '33'*20
USDC = '0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48'
BASE = '0x3154Cf16ccdb4C6d922629664174b904d80F2C35'
INK = '0x88FF1e5b602916615391F55854588EFcBB7663f0'
SPOKE = '0x5c7BCd6E7De5423a257D81B442095A1a6ced35C5'
WORM = '0x3ee18B2214AFF97000D974cf647E7C347E8fa585'
RELAY = '0x4cd00e387622c35bddb9b4c962c136462338bc31'
AXELAR = '0x4F4495243837681061C4743b74B3eEdf548D56A5'
NETS = {'ETH', 'BASENET', 'ARBITRUM', 'WLDCHAIN', 'SOL', 'BNB', 'LINEANET', 'OPTIMISM', 'POL'}


def w(*args):
    return ''.join(format(int(n, 16) if isinstance(n, str) else n, '064x') for n in args)


def blob(payload):
    return w(len(payload)//2) + payload + ('0' * (-len(payload) % 64))


def log(contract, event, data, *topics):
    return {'address': contract, 'topics': ['0x'+event] + ['0x'+w(t) for t in topics], 'data': '0x'+data}


def call(to, data='', value=0, logs=(), nets=NETS, chain='eth', **receipt):
    tx = {'to': to, 'from': S, 'hash': '0x'+'aa'*32, 'value': hex(value), 'input': '0x'+data}
    return parse_bridge(chain, tx, {'status': '0x1', 'logs': list(logs), **receipt}, nets)


class BridgeTest(unittest.TestCase):
    def test_source_specific_address_and_selector(self):
        self.assertTrue(is_bridge('eth', BASE))
        self.assertFalse(is_bridge('base', BASE))
        self.assertFalse(is_bridge('unknown', BASE))
        self.assertFalse(is_bridge('eth', None))
        self.assertIsNone(call(T, '9a2ac6d5'+w(R, 200000, 96, 0), 42))
        self.assertIsNone(call(BASE, 'a9059cbb'+w(R, 10)))
        self.assertIsNone(call(BASE, '9a2ac6d5'+w(R, 200000, 96, 0), 42, status='0x0'))
        self.assertIsNone(call(BASE, value=1, transactionHash='0x'+'bb'*32))

    def test_native_and_upbit_net_types(self):
        data = '9a2ac6d5'+w(R, 200000, 96, 0)
        result = call(BASE, data, 10**17)
        self.assertTrue(result['canonical'])
        self.assertEqual((result['destination'], result['net_type'], result['supported']),
                         ('Base', 'BASENET', True))
        self.assertEqual((result['recipient'], result['amount'], result['asset']), (R, '0.1', 'native'))
        self.assertEqual(call(INK, data, 42)['destination'], 'Ink')
        self.assertFalse(call(INK, data, 42)['supported'])
        self.assertTrue(call(INK, data, 42, nets=NETS|{'INK'})['supported'])
        self.assertIsNone(call(INK, data, 42, nets=set())['supported'])
        self.assertEqual(call(BASE, value=42)['recipient'], S)
        self.assertEqual(call('0x4200000000000000000000000000000000000010',
                              '09fc8843'+w(1, 64, 0), 42, chain='world')['destination'], 'Ethereum')

    def test_op_erc20_receipt_corroboration(self):
        data = '838b2520'+w(USDC, T, R, 1234000, 200000, 192, 0)
        e = log(BASE, '7ff126db8024424bbfd9826e8ab82ff59136289ea440b04b39a0df1b03b9cabf',
                w(R, 1234000, 96, 0), USDC, T, S)
        result = call(BASE, data, logs=[e])
        self.assertEqual((result['recipient'], result['amount'], result['asset']), (R, '1.234', USDC))
        self.assertIn('ERC20BridgeInitiated', result['evidence'])
        self.assertIsNone(call(BASE, data, logs=[dict(e, data='0x'+w(T, 1234000, 96, 0))]))

    def test_other_canonical_routes(self):
        self.assertEqual(call('0x4Dbd4fc535Ac27206064B68FfCf827b0A60BAB3f',
                              '439370b1', 89)['net_type'], 'ARBITRUM')
        self.assertFalse(call('0xc4448b71118c9071Bcb9734A0EAc55D18A153949',
                              '439370b1', 89)['supported'])
        self.assertEqual(call('0xA0c68C638235ee32657e8f720a23ceC1bFc77C77',
                              '4faa8a26'+w(R), 42)['destination'], 'Polygon')
        self.assertEqual(call('0xd19d4B5d358258f05D7B411E21A1460D11B0876F',
                              '9f3ce55a'+w(R, 111, 96, 0), 123)['raw_amount'], '12')
        self.assertEqual(call('0x0bd48f6B86a26D3a217d0Fa6FfE2B491B956A7a2',
                              'e9e05c42'+w(R, 12, 100000, 0, 160, 0), 12)['destination'], 'Unichain')

    def test_across_v3_and_spoof(self):
        event = log(SPOKE, 'a123dc29aebf7d0c3322c8eeb5b999e859f39937950ed31056532713d0de396f',
                    w(USDC, T, 1_000_000, 990000, 1, 2, 3, R, 0, 320, 0), 130, 123, S)
        result = call(T, logs=[event])
        self.assertEqual((result['destination'], result['recipient'], result['amount']),
                         ('Unichain', R, '1'))
        self.assertFalse(result['canonical'])
        self.assertFalse(result['supported'])
        for fake in (dict(event, address=T), dict(event, removed=True),
                     dict(event, topics=event['topics'][:3]+['0x'+w(R)])):
            self.assertIsNone(call(T, logs=[fake]))
        data = 'ad5425c6'+w(S, R, T, T, 100, 90, 987654321, 0, 0, 0, 0, 384, 0)
        other = call(SPOKE, data)
        self.assertIsNone(other['supported'])
        self.assertEqual((other['amount'], other['raw_amount']), (NA, '100'))

    def test_wormhole_namespace_and_normalization(self):
        e = call(WORM, '0f5287b0'+w(USDC, 1234000, 1, R, 0, 42))
        self.assertEqual((e['destination'], e['amount']), ('Solana', '1.234'))
        self.assertEqual(e['recipient'], '0x'+w(R))
        data = '9981509f'+w(30, R, 0, 7)
        self.assertEqual(call(WORM, data, 10**18)['amount'], NA)
        payload = '01'+w(10**8, T)+'0002'+w(R)+'001e'+w(0)
        e = log('0x98f3c9e6E3fAce36bAAd05FE09d375Ef1464288B',
                '6eb224fb001ed210e379b335e35efe88672a8ce935d981a6896b27ffdf52a3b2',
                w(5, 7, 128, 15)+blob(payload), WORM)
        r = call(WORM, data, 10**18 + 5, [e])
        self.assertEqual((r['amount'], r['destination']), ('1', 'Base'))

    def test_stargate_local_units(self):
        data = 'cbef2aa9'+w(128, 0, 0, S)+w(30110, R, 2_000_000, 1_950_000, 224, 256, 288, 0, 0, 0)
        e = call('0xc026395860Db2d07ee33e05fE50ed7bD583189C7', data, 123)
        self.assertEqual((e['name'], e['destination'], e['amount'], e['asset']),
                         ('Stargate', 'Arbitrum One', '2', USDC))

    def test_debridge_creation(self):
        order = w(USDC, 10**6, 352, 990000, 8453, 416, S, 480, 544, 576, 608)
        order += blob(T[2:])+blob(R[2:])+blob(R[2:])+w(0, 0, 0)
        r = call('0xeF4fB24aD0916217251F553c0596F8Edc630EB66',
                 'fbe16ca7'+w(128, 768, 0, 800)+order+w(0, 0))
        self.assertEqual((r['recipient'], r['amount'], r['destination']), (R, '1', 'Base'))

    def test_relay_order_id_is_not_a_destination(self):
        e = log(RELAY, '49fed1d0b752ce30eee63c7a81133f3363b532fec5d4d7dd1ccfd005de4555e1',
                w(S, USDC, 10**6, 130))
        r = call(RELAY, 'e8017952'+w(S, USDC, 10**6, 130), logs=[e])
        self.assertIsNone(r['supported'])
        self.assertEqual((r['destination'], r['recipient'], r['amount']), (NA, NA, '1'))

    def test_layerzero_v2_checks_origin_and_messaging_app(self):
        endpoint = '0x1a44076050125825900e736c501f859c50fe728c'
        header = '01'+'00'*8+format(30101, '08x')+w(T)+format(30320, '08x')+w(R, 1)
        packet = blob(header)
        e = log(endpoint, '1ab700d4ced0c005b164c0f789fd09fcbb0156d4c2041b8a3bfbcd961cd1567f',
                w(96, 96+len(packet)//2, T)+packet+w(0))
        r = call(T, logs=[e])
        self.assertEqual((r['destination'], r['message_recipient'], r['recipient']),
                         ('Unichain', R, NA))
        self.assertIsNone(call(R, logs=[e]))
        self.assertIsNone(call(T, logs=[e], chain='bsc'))

    def test_direct_message_methods_exclude_gas_fees(self):
        mailbox = '0xc005dc82818d67AF737725bD4bf75435d065D239'
        endpoint = '0x1a44076050125825900e736c501f859c50fe728c'
        inputs = [(mailbox, 'fa31de01'+w(8453, R, 96, 0)),
                  (endpoint, '2637a450'+w(64, S, 30184, R, 160, 192, 0, 0, 0)),
                  (AXELAR, '1c92115f'+w(96, 160, 256)+blob('base'.encode().hex())
                   +blob(R.encode().hex())+w(0))]
        for to, data in inputs:
            with self.subTest(to=to):
                d = call(to, data, 10**15)
                self.assertEqual((d['net_type'], d['message_recipient']), ('BASENET', R))
                self.assertEqual((d['asset'], d['amount'], d['recipient']), (NA, NA, NA))
        # A LayerZero EID has no implicit fallback to the EVM chain-ID table.
        unknown = call(endpoint, '2637a450'+w(64, S, 8453, R, 160, 192, 0, 0, 0))
        self.assertIsNone(unknown['supported'])
        self.assertEqual(unknown['destination'], NA)

    def test_hyperlane_dispatch_topic_body_consistency(self):
        packet = '03'+'00'*4+'00000001'+w(T)+format(8453, '08x')+w(R)
        e = log('0xc005dc82818d67AF737725bD4bf75435d065D239',
                '769f711d20c679153d382254f59892613b58a97cc876b249134ac25c80f9c814',
                w(32)+blob(packet), T, 8453, R)
        r = call(T, logs=[e])
        self.assertEqual((r['name'], r['net_type'], r['message_recipient']), ('Hyperlane', 'BASENET', R))
        e['topics'][2] = '0x'+w(130)
        self.assertIsNone(call(T, logs=[e]))

    def test_axelar_string_chain_and_no_symbol_guess(self):
        data = w(128, 192, 288, 5678)
        data += ''.join(blob(t.encode().hex()) for t in ('binance', R, 'USDC'))
        r = call(AXELAR, '26ef699d'+data)
        self.assertEqual((r['net_type'], r['recipient'], r['raw_amount']), ('BNB', R, '5678'))
        self.assertEqual((r['asset'], r['amount']), (NA, NA))
        transfer = log(USDC, 'ddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef',
                       w(5678), S, AXELAR)
        matched = call(AXELAR, '26ef699d'+data, logs=[transfer])
        self.assertEqual((matched['asset'], matched['amount']), (USDC, '0.005678'))
        for fake in (dict(transfer, address=T), dict(transfer, data='0x'+w(5679)),
                     dict(transfer, transactionHash='0x'+'ff'*32)):
            self.assertEqual(call(AXELAR, '26ef699d'+data, logs=[fake])['asset'], NA)

    def test_malformed_payloads(self):
        for data in ('0', 'zz', '9a2ac6d5', '9a2ac6d5'+w(R, 42, 0, 0),
                     '9a2ac6d5'+w(R, 42, 96, 2**256-1), '9a2ac6d5'+w(2**160, 42, 96, 0)):
            self.assertIsNone(call(BASE, data, 12, [None, {}, {'address': BASE, 'topics': []}]))
        self.assertIsNone(parse_bridge('eth', {}, {}, NETS))
        self.assertIsNone(parse_bridge('eth', None, None, NETS))


if __name__ == '__main__':
    unittest.main()
