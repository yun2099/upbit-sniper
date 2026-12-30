"""Outbound EVM bridge intents. Pure decoder, no I/O. Sources and limits in BRIDGES.md."""
from __future__ import annotations

import re

from .config import NA, ZERO, units

# Native source chain IDs, never protocol-specific IDs.
_SOURCE = {'eth': 1, 'op': 10, 'bsc': 56, 'pol': 137, 'arb': 42161, 'avax': 43114,
           'base': 8453, 'world': 480, 'linea': 59144, 'kaia': 8217}
_DEST = {
    1: ('Ethereum', 'ETH'), 10: ('Optimism', 'OPTIMISM'), 56: ('BNB Smart Chain', 'BNB'),
    137: ('Polygon', 'POL'), 42161: ('Arbitrum One', 'ARBITRUM'), 43114: ('Avalanche C-Chain', 'AVAX'),
    8453: ('Base', 'BASENET'), 480: ('World Chain', 'WLDCHAIN'), 59144: ('Linea', 'LINEANET'),
    8217: ('Kaia', 'KAIA'), 324: ('ZKsync Era', 'ZKSYNC'), 1750: ('Metal L2', 'METAL'),
    999: ('HyperEVM', 'HYPE'), 143: ('Monad', 'MON'), 9745: ('Plasma', 'XPL'),
    80094: ('Berachain', 'BERA'), 42220: ('Celo', 'CELO'), 1329: ('Sei', 'SEI'),
    167000: ('Taiko', 'TAIKONET'), 4326: ('MegaETH', 'MEGAETH'), 252: ('Frax', 'FRAX'),
    4663: ('Robinhood Chain', 'ROBINHOOD'), 5042: ('Arc', 'ARC'), 747474: ('Katana', 'KATANA'),
    'sol': ('Solana', 'SOL'), 'apt': ('Aptos', 'APT'), 'sui': ('Sui', 'SUI'),
    'tron': ('Tron', 'TRX'), 'near': ('NEAR Protocol', 'NEAR'), 'ton': ('The Open Network', 'GRAM'),
    'algo': ('Algorand', 'ALGO'), 'inj': ('Injective', 'INJ'), 'osmo': ('Osmosis Chain', 'OSMO'),
}
# Human labels for independently identified destinations outside the supplied Upbit
# registry. These are lookup aliases only, never reported as official net_type values.
_OTHER = {
    130: 'Unichain', 57073: 'Ink', 7777777: 'Zora', 1868: 'Soneium', 34443: 'Mode',
    60808: 'BOB', 42170: 'Arbitrum Nova', 534352: 'Scroll', 81457: 'Blast',
    5000: 'Mantle', 4217: 'Tempo', 1284: 'Moonbeam', 196: 'X Layer',
}
_LZ = {
    30101: 1, 30102: 56, 30106: 43114, 30108: 'apt', 30109: 137, 30110: 42161,
    30111: 10, 30125: 42220, 30150: 8217, 30165: 324, 30168: 'sol', 30181: 5000,
    30183: 59144, 30184: 8453, 30195: 7777777, 30214: 534352, 30243: 81457, 30280: 1329,
    30290: 167000, 30319: 480, 30320: 130, 30339: 57073, 30340: 1868, 30343: 'ton',
    30362: 80094, 30367: 999, 30375: 747474, 30378: 'sui', 30383: 9745,
    30390: 143, 30398: 4326, 30420: 'tron',
}
_WH = {
    1: 'sol', 2: 1, 4: 56, 5: 137, 6: 43114, 8: 'algo', 13: 8217, 14: 42220,
    15: 'near', 16: 1284, 19: 'inj', 20: 'osmo', 21: 'sui', 22: 'apt', 23: 42161, 24: 10,
    30: 8453, 37: 196, 38: 59144, 39: 80094, 40: 1329, 44: 130, 45: 480, 46: 57073,
    47: 999, 48: 143, 58: 9745, 64: 4326, 68: 4217, 71: 5042,
}
_AX = {'ethereum': 1, 'arbitrum': 42161, 'polygon': 137, 'avalanche': 43114, 'binance': 56,
       'optimism': 10, 'base': 8453, 'linea': 59144, 'celo': 42220, 'moonbeam': 1284,
       'scroll': 534352, 'mantle': 5000, 'blast': 81457, 'osmosis': 'osmo', 'injective': 'inj'}
_HYPER = {n: n for n in (*_SOURCE.values(), 130, 57073, 534352, 81457, 5000, 1868,
                        143, 80094, 9745, 42220)}
_HYPER[1399811149] = 'sol'

# Static deployments pinned to the origin network. OP pairs are (bridge, portal).
_OP = {
    10: ('0x99c9fc46f92e8a1c0dec1b1747d010903e884be1', '0xbeb5fc579115071764c7423a4f12edde41f106ed'),
    8453: ('0x3154cf16ccdb4c6d922629664174b904d80f2c35', '0x49048044d57e1c92a77f79988d21fa8faf74e97e'),
    480: ('0x470458c91978d2d929704489ad730dc3e3001113', '0xd5ec14a83b7d95be1e2ac12523e2dee12cbeea6c'),
    57073: ('0x88ff1e5b602916615391f55854588efcbb7663f0', '0x5d66c1782664115999c47c9fa5cd031f495d3e4f'),
    130: ('0x81014f44b0a345033bb2b3b21c7a1a308b35feea', '0x0bd48f6b86a26d3a217d0fa6ffe2b491b956a7a2'),
    7777777: ('0x3e2ea9b92b7e48a52296fd261dc26fd995284631', '0x1a0ad011913a150f69f6a19df447a0cfd9551054'),
    1868: ('0xeb9bf100225c214efc3e7c651ebbadcf85177607', '0x88e529a6ccd302c948689cd5156c83d4614fae92'),
    34443: ('0x735adbbe72226bd52e818e7181953f42e3b0ff21', '0x8b34b14c7c7123459cf3076b8cb929be097d0c07'),
    252: ('0x34c0bd5877a5ee7099d0f5688d65f4bb9158bde2', '0x36cb65c1967a0fb0eee11569c51c2f2aa1ca6f6d'),
    1750: ('0x6d0f65d59b55b0fec5d2d15365154dcadc140bf3', '0x3f37abde2c6b5b2ed6f8045787df1ed1e3753956'),
    60808: ('0x3f6ce1b36e5120bbc59d0cfe8a5ac8b6464ac1f7', '0x8adee124447435fe03e3cd24df3f4cae32e65a3e'),
}
_MAILBOX = {
    'eth': '0xc005dc82818d67af737725bd4bf75435d065d239',
    'arb': '0x979ca5202784112f4738403dbec5d0f3b9daabb9',
    'op': '0xd4c1905bb1d26bc93dac913e13cacc278cdcc80d',
    'base': '0xea87ae93fa0019a82a727bfd3ebd1cfca8f64f1d',
    'bsc': '0x2971b9aec44be4eb673df1b88cdb57b96eefe8a4',
    'pol': '0x5d934f4e2f797775e53561bb72aca21ba36b96bb',
    'avax': '0xff06afcaabaddd1fb08371f9cca15d73d51febd6',
    'linea': '0x02d16bc51af6bfd153d67ca61754cf912e82c4d9',
    'world': '0x2f2afae1139ce54fefc03593fee8ab2adf4a85a7',
    'kaia': '0x3a867fcffec2b790970eebdc9023e75b0a172aa7',
}
_AXELAR = {
    'eth': '0x4f4495243837681061c4743b74b3eedf548d56a5',
    'avax': '0x5029c0eff6c34351a0cec334542cdb22c7928f78',
    'pol': '0x6f015f16de9fc8791b234ef68d486d2bf203fba8',
    'bsc': '0x304acf330bbe08d1e512eefaa92f6a57871fd895',
    'arb': '0xe432150cce91c13a887f7d836923d5597add8e31',
    'op': '0xe432150cce91c13a887f7d836923d5597add8e31',
    'linea': '0xe432150cce91c13a887f7d836923d5597add8e31',
    'base': '0xe432150cce91c13a887f7d836923d5597add8e31',
}
_WORM_CORE = {
    'eth': '0x98f3c9e6e3face36baad05fe09d375ef1464288b',
    'bsc': '0x98f3c9e6e3face36baad05fe09d375ef1464288b',
    'pol': '0x7a4b5a56256163f07b2c80a7ca55abe66c4ec4d7',
    'avax': '0x54a8e5f9c4cba08f9943965859f6c34eaf03e26c',
    'arb': '0xa5f208e072434bc67592e4c49c1b991ba79bca46',
    'op': '0xee91c335eab126df5fdb3797ea9d6ad93aec9722',
    'base': '0xbebdb6c8ddc678ffa9f8748f85c815c556dd8ac6',
    'world': '0xcbcee4e081464a15d8ad5f58bb493954421eb506',
}
_WORM = {
    'eth': '0x3ee18b2214aff97000d974cf647e7c347e8fa585',
    'bsc': '0xb6f6d86a8f9879a9c87f643768d9efc38c1da6e7',
    'pol': '0x5a58505a96d1dbf8df91cb21b54419fc36e93fde',
    'avax': '0x0e082f06ff657d94310cb8ce8b0d9a04541d8052',
    'arb': '0x0b2402144bb366a632d14b83f244d2e0e21bd39c',
    'op': '0x1d68124e65fafc907325e3edbf8c4d84499daa8b',
    'base': '0x8d2de8d2f73f1f4cab472ac9a881c9b123c79627',
    'world': '0xc309275443519adca74c9136b02a38ef96e3a1f6',
}
_SPOKE = {
    'eth': '0x5c7bcd6e7de5423a257d81b442095a1a6ced35c5',
    'op': '0x6f26bf09b1c792e3228e5467807a900a503c0281',
    'pol': '0x9295ee1d8c5b022be115a2ad3c30c72e34e7f096',
    'arb': '0xe35e9842fceaca96570b734083f4a58e8f7c5f2a',
    'avax': '0xfe9d541c92e4e90437c7152a00244886de37a658',
    'base': '0x09aea4b2242abc8bb4bb78d537a67a245a7bec64',
    'linea': '0x7e63a5f1a8f0b4d0934b2f2327daed3f6bb2ee75',
    'world': '0x09aea4b2242abc8bb4bb78d537a67a245a7bec64',
    'bsc': '0x4e8e101924ede233c13e2d8622dc8aed2872d505',
}
_TOKENS = {
    'eth': {'WETH': ('0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2', 18),
              'USDT': ('0xdac17f958d2ee523a2206206994597c13d831ec7', 6),
              'USDC': ('0xa0b86991c6218b36c1d19d4a2e9eb0ce3606eb48', 6)},
    'op': {'WETH': ('0x4200000000000000000000000000000000000006', 18),
             'USDC': ('0x0b2c639c533813f4aa9d7837caf62653d097ff85', 6),
             'USDT': ('0x94b008aa00579c1307b0ef2c499ad98a8ce58e58', 6)},
    'pol': {'WETH': ('0x7ceb23fd6bc0add59e62ac25578270cff1b9f619', 18),
              'USDC': ('0x3c499c542cef5e3811e1192ce70d8cc03d5c3359', 6),
              'USDT': ('0xc2132d05d31c914a87c6611c10748aeb04b58e8f', 6)},
    'arb': {'USDC': ('0xaf88d065e77c8cc2239327c5edb3a432268e5831', 6),
              'USDT': ('0xfd086bc7cd5c481dcc9c85ebe478a1c0b69fcbb9', 6),
              'WETH': ('0x82af49447d8a07e3bd95bd0d56f35241523fbab1', 18)},
    'avax': {'USDC': ('0xb97ef9ef8734c71904d8002f8b6bc66dd9c48a6e', 6),
               'USDT': ('0x9702230a8ea53601f5cd2dc00fdbc13d4df4a8c7', 6)},
    'base': {'USDC': ('0x833589fcd6edb6e08f4c7c32d4f71b54bda02913', 6),
               'USDT': ('0xfde4c96c8593536e31f229ea8f37b2ada2699bb2', 6),
               'WETH': ('0x4200000000000000000000000000000000000006', 18)},
    'linea': {'WETH': ('0xe5d7c2a44ffddf6b295a15c148167daaaf5cf34f', 18),
                'USDC': ('0x176211869ca2b568f2a7d4ee941e073a821ee1ff', 6),
                'USDT': ('0xa219439258ca9da29e9cc4ce5596924745e12b93', 6)},
    'world': {'USDC': ('0x79a02482a880bce3f13e09da970dc34db4cd24d1', 6),
                'WETH': ('0x4200000000000000000000000000000000000006', 18)},
    'bsc': {'WETH': ('0x2170ed0880ac9a755fd29b2688956bd959f933f8', 18)},
}
_STARGATE = {
    'eth': {'0x77b2043768d28e9c9ab44e1abfc95944bce57931': 'Native',
              '0xc026395860db2d07ee33e05fe50ed7bd583189c7': 'USDC',
              '0x933597a323eb81cae705c5bc29985172fd5a3973': 'USDT'},
    'bsc': {'0x962bd449e630b0d928f308ce63f1a21f02576057': 'USDC',
              '0x138eb30f73bc423c6455c53df6d89cb01d9ebc63': 'USDT'},
    'avax': {'0x5634c4a5fed09819e3c46d86a965dd9447d86e47': 'USDC',
               '0x12dc9256acc9895b076f6638d628382881e62cee': 'USDT'},
    'pol': {'0x9aa02d4fae7f58b8e8f34c66e756cc734dac7fe4': 'USDC',
              '0xd47b03ee6d86cf251ee7860fb2acf9f91b9fd4d7': 'USDT'},
    'arb': {'0xa45b5130f36cdca45667738e2a258ab09f4a5f7f': 'Native',
              '0xe8cdf27acd73a434d661c84887215f7598e7d0d3': 'USDC',
              '0xce8cca271ebc0533920c83d39f417ed6a0abb7d0': 'USDT'},
    'linea': {'0x81f6138153d473e8c5ecebd3dc8cd4903506b075': 'Native'},
    'base': {'0xdc181bd607330aeebef6ea62e03e5e1fb4b6f7c7': 'Native',
               '0x27a16dc786820b16e5c9028b75b99f6f604b5d26': 'USDC'},
    'op': {'0xe8cdf27acd73a434d661c84887215f7598e7d0d3': 'Native',
             '0xce8cca271ebc0533920c83d39f417ed6a0abb7d0': 'USDC',
             '0x19cfce47ed54a88614648dc3f19a5980097007dd': 'USDT'},
}

_TOKENS['bsc'].update(USDC=('0x8ac76a51cc950d9822d68b83fe1ad97b32cd580d', 18),
                      USDT=('0x55d398326f99059ff775485246999027b3197955', 18))
_REGISTER = {
    ('eth', '0x4dbd4fc535ac27206064b68ffcf827b0a60bab3f'): ('Arbitrum Inbox', 42161),
    ('eth', '0xc4448b71118c9071bcb9734a0eac55d18a153949'): ('Arbitrum Inbox', 42170),
    ('eth', '0x72ce9c846789fdb6fc1f34ac4ad25dd9ef7031ef'): ('Arbitrum Gateway', 42161),
    ('eth', '0xc840838bc438d73c16c2f8b22d2ce3669963cd48'): ('Arbitrum Gateway', 42170),
    ('arb', '0x5288c571fd7ad117bea99bf60fe0846c4e84f933'): ('Arbitrum Gateway', 1),
    ('eth', '0xa0c68c638235ee32657e8f720a23cec1bfc77c77'): ('Polygon PoS', 137),
    ('eth', '0xd19d4b5d358258f05d7b411e21a1460d11b0876f'): ('Linea Message Service', 59144),
    ('linea', '0x508ca82df566dcd1b0de8296e70a96332cd644ec'): ('Linea Message Service', 1),
    ('eth', '0x051f1d88f0af5763fb888ec4378b4d8b29ea3319'): ('Linea Token Bridge', 59144),
    ('linea', '0x353012dc4a9a6cf55c941badc267f82004a8ceb9'): ('Linea Token Bridge', 1),
}
for _cid, (_std, _portal) in _OP.items():
    _REGISTER['eth', _std] = ('OP Standard Bridge', _cid)
    _REGISTER['eth', _portal] = ('OptimismPortal', _cid)
for _ch in ('op', 'base', 'world'):
    _REGISTER[_ch, '0x4200000000000000000000000000000000000010'] = ('OP Standard Bridge', 1)
for _name, _group in [('Hyperlane', _MAILBOX), ('Axelar', _AXELAR),
                      ('Wormhole', _WORM), ('Across', _SPOKE)]:
    for _ch, _addr in _group.items():
        _REGISTER[_ch, _addr] = (_name, None)
for _ch in _SOURCE:
    _endpoint = ('0x6f475642a6e85809b1c36fa62763669b1b48dd5b' if _ch == 'world'
                 else '0x1a44076050125825900e736c501f859c50fe728c')
    _REGISTER[_ch, _endpoint] = ('LayerZero', None)
    if _ch not in ('kaia', 'world'):
        _REGISTER[_ch, '0xef4fb24ad0916217251f553c0596f8edc630eb66'] = ('deBridge', None)
    if _ch != 'kaia':
        _dep = ('0x59916da825d2d2ec1bf878d71c88826f6633ecca' if _ch == 'linea'
                else '0x4cd00e387622c35bddb9b4c962c136462338bc31')
        _REGISTER[_ch, _dep] = ('Relay', None)
    for _pool in _STARGATE.get(_ch, {}):
        _REGISTER[_ch, _pool] = ('Stargate', None)

# Solidity Keccak-256 selectors (first 4 bytes) and full topic0 hashes.
_ABI = {
    '6eb224fb001ed210e379b335e35efe88672a8ce935d981a6896b27ffdf52a3b2': 'LogMessagePublished',
    '09fc8843': 'bridgeETH',
    'b1a1a882': 'depositETH',
    'e11013dd': 'bridgeETHTo',
    '9a2ac6d5': 'depositETHTo',
    '87087623': 'bridgeERC20',
    '58a997f6': 'depositERC20',
    '540abf73': 'bridgeERC20To',
    '838b2520': 'depositERC20To',
    '32b7006d': 'withdraw',
    'a3a79548': 'withdrawTo',
    'e9e05c42': 'depositTransaction',
    '439370b1': 'depositEth',
    '679b6ded': 'createRetryableTicket',
    'd2ce7d65': 'outboundTransfer',
    '7b3a3c8b': 'outboundTransfer',
    '4fb1a07b': 'outboundTransferCustomRefund',
    'e3dec8fb': 'depositFor',
    '4faa8a26': 'depositEtherFor',
    '522ea81a': 'bridgeToken',
    'dfa96efb': 'bridgeTokenWithPermit',
    '9f3ce55a': 'sendMessage',
    '2637a450': 'send',
    'fa31de01': 'dispatch',
    '48aee8d4': 'dispatch',
    '10b83dc0': 'dispatch',
    '1c92115f': 'callContract',
    'b5417084': 'callContractWithToken',
    '0f5287b0': 'transferTokens',
    'c5a5ebda': 'transferTokensWithPayload',
    '9981509f': 'wrapAndTransferETH',
    'bee9cdfc': 'wrapAndTransferETHWithPayload',
    'cbef2aa9': 'sendToken',
    'c7c7f5b3': 'send',
    'fbe16ca7': 'createOrder',
    'b9303701': 'createSaltedOrder',
    '26ef699d': 'sendToken',
    '49290c1c': 'depositNative',
    'e8017952': 'depositErc20',
    '5a1ee3ac': 'depositErc20',
    '7b939232': 'depositV3',
    'ad5425c6': 'deposit',
    '2849b43074093a05396b6f2a937dee8565b15a48a7b3d4bffb732a5017380af5': 'ETHBridgeInitiated',
    '7ff126db8024424bbfd9826e8ab82ff59136289ea440b04b39a0df1b03b9cabf': 'ERC20BridgeInitiated',
    '30ae6cc78c27e651745bf2ad08a11de83910ac1e347a52f7ac898c0fbef94dae': 'ContractCall',
    '7e50569d26be643bda7757722291ec66b1be66d8283474ae3fab5a98f878a7a2': 'ContractCallWithToken',
    '1ab700d4ced0c005b164c0f789fd09fcbb0156d4c2041b8a3bfbcd961cd1567f': 'PacketSent',
    '769f711d20c679153d382254f59892613b58a97cc876b249134ac25c80f9c814': 'Dispatch',
    'a123dc29aebf7d0c3322c8eeb5b999e859f39937950ed31056532713d0de396f': 'V3FundsDeposited',
    '32ed1a409ef04c7b0227189c3a103dc5ac10e775a15b785dcc510201f7c25ad3': 'FundsDeposited',
    '8032066556caf3967d8fec4ad22a2d9e1e9576556b2903a0fcd5b1fd201e3477': 'RelayNativeDeposit',
    '49fed1d0b752ce30eee63c7a81133f3363b532fec5d4d7dd1ccfd005de4555e1': 'RelayErc20Deposit',
    '651d93f66c4329630e8d0f62488eff599e3be484da587335e8dc0fcf46062726': 'TokenSent',
}


def is_bridge(chain: str, address: str) -> bool:
    """Address filter only. An outbound action still needs a recognized ABI."""
    return (isinstance(chain, str) and isinstance(address, str)
            and (chain, address.lower()) in _REGISTER)


def _check(ok):
    if not ok:
        raise ValueError("Invalid bridge payload")


def _bytes(value, size=None):
    _check(isinstance(value, str) and len(value) <= 2_097_154 and value.startswith('0x'))
    if size is not None:
        _check(len(value) == 2 + size * 2)
    raw = bytes.fromhex(value[2:])
    _check(2 * len(raw) + 2 == len(value))
    return raw


def _num(value):
    if isinstance(value, str):
        _check(re.fullmatch(r'0x[0-9a-fA-F]{1,64}|[0-9]{1,78}', value))
        value = int(value, 16 if value.startswith('0x') else 10)
    _check(type(value) is int and 0 <= value < 2**256)
    return value


def _addr(b):
    if len(b) == 32:
        _check(not any(b[:12]))
        b = b[12:]
    _check(len(b) == 20)
    return '0x' + b.hex()


def _receiver(b, dst):
    _check(len(b) in (20, 32))
    if isinstance(dst, int) and (dst in _DEST or dst in _OTHER):
        return _addr(b)
    return '0x' + b.hex()


def _uint(b):
    return int.from_bytes(b, 'big')


class _Words:
    """Strict ABI head checks. Dynamic offsets are relative to the current tuple."""
    def __init__(self, raw):
        _check(len(raw) % 32 == 0)
        self.raw = raw

    def word(self, index):
        word = self.raw[index*32:index*32+32]
        _check(len(word) == 32)
        return word

    def number(self, index, bits=256):
        n = _uint(self.word(index))
        _check(n < 1 << bits)
        return n

    def address(self, index):
        return _addr(self.word(index))

    def offset(self, i, head):
        start = self.number(i)
        _check(start % 32 == 0 and head*32 <= start <= len(self.raw)-32)
        return start

    def blob(self, i, head):
        start = self.offset(i, head)
        length = _uint(self.raw[start:start+32])
        end = start + 32 + length
        _check((end + 31)//32*32 <= len(self.raw))
        return self.raw[start+32:end]

    def text(self, i, head):
        value = self.blob(i, head)
        _check(0 < len(value) <= 140)
        s = value.decode('ascii')
        _check(re.fullmatch(r'[A-Za-z0-9_:.\-]+', s))
        return s


def _support(dst, supported):
    label, net = _DEST.get(dst, (_OTHER.get(dst, NA), NA))
    if label == NA or not supported:
        return label, net, None
    codes = {v.upper() for v in supported if isinstance(v, str) and v}
    if net != NA:
        return label, net, net in codes if codes else None
    aliases = {label.upper(), label.upper().replace(' ', '')}
    return label, net, bool(codes & aliases) if codes else None


def _result(chain, router, name, canonical, dst, supported, detail, recipient=NA,
            asset=NA, amount=None, message_recipient=NA, symbol=NA):
    label, net, active = _support(dst, supported)
    _check(dst != _SOURCE[chain])
    decimals = 18 if asset == 'native' else next(
        (d for a, d in _TOKENS.get(chain, {}).values() if a == asset), None)
    quantity = NA
    if amount is not None:
        _check(0 <= amount < 2**256)
        if decimals is not None:
            quantity = units(amount, decimals)
    if symbol != NA:
        detail += f' · symbol={symbol}'
    if message_recipient != NA:
        detail += f' · 수신 앱 {message_recipient} · 최종 수취인 미확인'
    if quantity == NA and amount is not None:
        detail += f' · raw={amount}'
    return dict(name=name, canonical=canonical, destination=label, net_type=net,
                supported=active, recipient=recipient, message_recipient=message_recipient,
                asset=asset, amount=quantity, raw_amount=NA if amount is None else str(amount),
                router=router, source_symbol=symbol, evidence=f'{router} · {detail}')


def _direct(chain, tx, target, sender, value, supported):
    name, fixed = _REGISTER[chain, target]
    data = _bytes(tx.get('input', tx.get('data')))
    sig = data[:4].hex()
    method = _ABI.get(sig)
    if data:
        _check(len(data) >= 4 and method)
    args = _Words(data[4:])
    n, a, b = args.number, args.address, args.blob

    def report(recipient, asset, amount, dst=fixed, note='', symbol=NA):
        return _result(chain, target, name, fixed is not None, dst, supported,
                       f"calldata {method or 'receive'} 0x{sig} {note}".strip(),
                       recipient, asset, amount, symbol=symbol)

    def message(dst, app, note, amount=None, symbol=NA):
        return _result(chain, target, name, False, dst, supported,
                       f'calldata {method} 0x{sig} · {note}',
                       amount=amount, message_recipient=app, symbol=symbol)

    if name in ('OP Standard Bridge', 'OptimismPortal') and not data and value:
        return report(sender, 'native', value)
    if name == 'OP Standard Bridge' and method:
        if method.startswith('deposit') and fixed == 1:
            return None
        if method in ('bridgeETH', 'depositETH', 'bridgeETHTo', 'depositETHTo'):
            i = int(method.endswith('To'))
            n(i, 32)
            b(i+1, i+2)
            return report(a(0) if i else sender, 'native', value)
        if method in ('bridgeERC20', 'depositERC20', 'bridgeERC20To', 'depositERC20To'):
            i = int(method.endswith('To'))
            a(1)
            n(3+i, 32)
            b(4+i, 5+i)
            return report(a(2) if i else sender, a(0), n(2+i))
        if fixed == 1 and method in ('withdraw', 'withdrawTo'):
            i = int(method.endswith('To'))
            n(2+i, 32)
            b(3+i, 4+i)
            token = 'native' if a(0) == '0xdeaddeaddeaddeaddeaddeaddeaddeaddead0000' else a(0)
            return report(a(1) if i else sender, token, n(1+i))
    if name == 'OptimismPortal' and method == 'depositTransaction':
        n(2, 64)
        b(4, 5)
        # Portal mints msg.value to the L2 sender. _value is the L2 call value.
        return report(NA if n(3, 1) else a(0), 'native', value, note=f'L2 callValue={n(1)}')
    if name == 'Arbitrum Inbox':
        if method == 'depositEth' and value:
            return report(sender, 'native', value)
        if method == 'createRetryableTicket':
            b(7, 8)
            _check(n(1) <= value)
            return report(a(0), 'native', n(1))
    if name == 'Arbitrum Gateway' and method in ('outboundTransfer', 'outboundTransferCustomRefund'):
        i = int(method.endswith('CustomRefund'))
        last = 3 if sig == '7b3a3c8b' else 5+i
        b(last, last+1)
        # Router parameter on L2 is the L1 token, not the source contract.
        return report(a(1+i), NA if chain == 'arb' else a(0), n(2+i))
    if name == 'Polygon PoS':
        if method == 'depositEtherFor':
            return report(a(0), 'native', value)
        if method == 'depositFor':
            payload = b(2, 3)
            return report(a(0), a(1), _uint(payload) if len(payload) == 32 else None,
                          note='depositData 원시값 · NFT 여부 확인 필요')
    if name == 'Linea Message Service' and method == 'sendMessage':
        b(2, 3)
        return report(a(0), 'native', value-n(1))
    if name == 'Linea Token Bridge' and method in ('bridgeToken', 'bridgeTokenWithPermit'):
        if method == 'bridgeTokenWithPermit':
            b(3, 4)
        return report(a(2), a(0), n(1))
    if name == 'LayerZero' and sig == '2637a450':
        a(1)
        params = _Words(args.raw[args.offset(0, 2):])
        eid = params.number(0, 32)
        params.blob(2, 5)
        params.blob(3, 5)
        params.number(4, 1)
        dst = _LZ.get(eid)
        return message(dst, _receiver(params.word(1), dst), f'EID={eid}')
    if name == 'Hyperlane' and method == 'dispatch':
        head = {'fa31de01': 3, '48aee8d4': 4, '10b83dc0': 5}[sig]
        b(2, head)
        if head > 3:
            b(3, head)
        if head == 5:
            a(4)
        domain = n(0, 32)
        dst = _HYPER.get(domain)
        return message(dst, _receiver(args.word(1), dst), f'domain={domain}')
    if name == 'Wormhole' and method in ('transferTokens', 'transferTokensWithPayload',
                                        'wrapAndTransferETH', 'wrapAndTransferETHWithPayload'):
        i = 2 if method.startswith('transfer') else 0
        if method.endswith('WithPayload'):
            n(i+2, 32)
            b(i+3, i+4)
        else:
            n(i+3, 32)
        domain = n(i, 16)
        dst = _WH.get(domain)
        # The Wormhole core message fee is not the native bridged amount.
        return report(_receiver(args.word(i+1), dst), a(0) if i else 'native',
                      n(1) if i else None, dst, f'Wormhole chain={domain}')
    if name == 'Stargate' and sig in ('cbef2aa9', 'c7c7f5b3'):
        a(3)
        params = _Words(args.raw[args.offset(0, 4):])
        for i in (4, 5, 6):
            params.blob(i, 7)
        eid = params.number(0, 32)
        dst = _LZ.get(eid)
        kind = _STARGATE[chain][target]
        asset = 'native' if kind == 'Native' else _TOKENS[chain][kind][0]
        _check(asset != 'native' or value >= params.number(2))
        return report(_receiver(params.word(1), dst), asset, params.number(2), dst,
                      f'EID={eid} · amountLD')
    if name == 'deBridge' and method in ('createOrder', 'createSaltedOrder'):
        head = 4 if method == 'createOrder' else 6
        for i in ((1, 3) if head == 4 else (2, 4, 5)):
            b(i, head)
        order = _Words(args.raw[args.offset(0, head):])
        for i in (2, 7, 8, 9, 10):
            order.blob(i, 11)
        cid = order.number(4)
        dst = 'sol' if cid == 7565164 else cid
        token = order.address(0)
        return report(_receiver(order.blob(5, 11), dst), 'native' if token == ZERO else token,
                      order.number(1), dst, f'takeChainId={cid} · giveAmount')
    if name == 'Across' and method in ('depositV3', 'deposit'):
        b(11, 12)
        _check(a(0) == sender)
        cid = n(6)
        dst = {34268394551451: 'sol', 728126428: 'tron'}.get(cid, cid)
        asset = 'native' if value and value == n(4) else a(2)
        return report(_receiver(args.word(1), dst), asset, n(4), dst, f'chainId={cid}')
    if name == 'Axelar' and sig == '26ef699d':
        destination = args.text(0, 4)
        return report(args.text(1, 4), NA, n(3), _AX.get(destination.lower()),
                      f'Axelar={destination}', symbol=args.text(2, 4))
    if name == 'Axelar' and method in ('callContract', 'callContractWithToken'):
        head = 3 if method == 'callContract' else 5
        b(2, head)
        destination = args.text(0, head)
        return message(_AX.get(destination.lower()), args.text(1, head), 'Axelar=' + destination,
                       n(4) if head == 5 else None, args.text(3, head) if head == 5 else NA)
    if name == 'Relay' and method in ('depositNative', 'depositErc20'):
        _check(a(0) in (sender, ZERO))
        native = method == 'depositNative'
        i = 1 if native else (3 if sig == 'e8017952' else 2)
        return report(NA, 'native' if native else a(1), value if native else (n(2) if i == 3 else None),
                      note='deposit ID=0x' + args.word(i).hex())
    return None


def _worm_publish(chain, log, target, direct, supported, value):
    """Resolve WETH dust and message fee from the official token bridge VAA."""
    topics = log['topics']
    _check(len(topics) == 2 and _addr(_bytes(topics[1], 32)) == target)
    _check(_ABI.get(_bytes(topics[0], 32).hex()) == 'LogMessagePublished')
    payload = _Words(_bytes(log['data'])).blob(2, 4)
    _check(len(payload) >= 133 and payload[0] in (1, 3))
    domain = _uint(payload[99:101])
    dst = _WH.get(domain)
    normalized = _uint(payload[1:33])
    asset = direct['asset']
    amount = _num(direct['raw_amount']) if asset != 'native' else normalized * 10**10
    if asset == 'native':
        _check(_WH.get(_uint(payload[65:67])) == _SOURCE[chain] and amount <= value)
    return _result(chain, target, 'Wormhole', False, dst, supported,
                   f'log LogMessagePublished · Wormhole chain={domain} · normalized={normalized}',
                   _receiver(payload[67:99], dst), asset, amount)


def _event(chain, log, sender, target, value, supported):
    if log.get('removed', False) or not is_bridge(chain, log.get('address')):
        return None
    router = log['address'].lower()
    name, fixed = _REGISTER[chain, router]
    topics = log['topics']
    _check(isinstance(topics, list) and 1 <= len(topics) <= 4)
    t = [_bytes(topic, 32) for topic in topics]
    event = _ABI.get(t[0].hex())
    if event is None:
        return None
    args = _Words(_bytes(log['data']))
    n, a, b = args.number, args.address, args.blob

    def report(dst, recipient=NA, asset=NA, amount=None, note='', message=NA, symbol=NA):
        return _result(chain, router, name, fixed is not None, dst, supported,
                       f'log {event} {note}'.strip(), recipient, asset, amount, message, symbol)

    if name == 'OP Standard Bridge':
        if event == 'ETHBridgeInitiated' and len(t) == 3 and _addr(t[1]) == sender:
            b(1, 2)
            _check(value == n(0))
            return report(fixed, _addr(t[2]), 'native', n(0))
        if event == 'ERC20BridgeInitiated' and len(t) == 4 and _addr(t[3]) == sender:
            b(2, 3)
            return report(fixed, a(0), _addr(t[1]), n(1))
    if name == 'Across' and event in ('FundsDeposited', 'V3FundsDeposited'):
        _check(len(t) == 4 and _addr(t[3]) == sender)
        b(9, 10)
        cid = _uint(t[1])
        dst = {34268394551451: 'sol', 728126428: 'tron'}.get(cid, cid)
        token = 'native' if router == target and value and value == n(2) else a(0)
        return report(dst, _receiver(args.word(7), dst), token, n(2), f'chainId={cid}')
    if name == 'Relay' and len(t) == 1 and event in ('RelayNativeDeposit', 'RelayErc20Deposit'):
        _check(a(0) == sender)
        i = int(event == 'RelayErc20Deposit')
        if i == 0 and target == router:
            _check(value == n(1))
        return report(None, NA, a(1) if i else 'native', n(1+i),
                      'deposit ID=0x' + args.word(2+i).hex())
    if name == 'LayerZero' and event == 'PacketSent' and len(t) == 1:
        packet = b(0, 3)
        b(1, 3)
        a(2)
        _check(len(packet) >= 113 and packet[0] == 1)
        _check(_LZ.get(_uint(packet[9:13])) == _SOURCE[chain])
        _check(_addr(packet[13:45]) == (sender if target == router else target))
        eid = _uint(packet[45:49])
        dst = _LZ.get(eid)
        return report(dst, note=f'EID={eid}', message=_receiver(packet[49:81], dst))
    if name == 'Hyperlane' and event == 'Dispatch' and len(t) == 4:
        message = b(0, 1)
        _check(len(message) >= 77 and message[0] == 3)
        _check(_HYPER.get(_uint(message[5:9])) == _SOURCE[chain])
        _check(_addr(t[1]) == (sender if target == router else target))
        domain = _uint(t[2])
        _check(t[1] == message[9:41] and domain == _uint(message[41:45]) and t[3] == message[45:77])
        dst = _HYPER.get(domain)
        return report(dst, note=f'domain={domain}', message=_receiver(t[3], dst))
    if name == 'Axelar' and event in ('TokenSent', 'ContractCall', 'ContractCallWithToken'):
        _check(_addr(t[1]) == (sender if target == router else target))
        head = {'TokenSent': 4, 'ContractCall': 3, 'ContractCallWithToken': 5}[event]
        dest = args.text(0, head)
        recipient = args.text(1, head)
        note = 'Axelar=' + dest
        dst = _AX.get(dest.lower())
        if event == 'TokenSent':
            _check(len(t) == 2)
            return report(dst, recipient, NA, n(3), note, symbol=args.text(2, 4))
        _check(len(t) == 3)
        b(2, head)
        if event == 'ContractCallWithToken':
            return report(dst, amount=n(4), note=note, symbol=args.text(3, head), message=recipient)
        return report(dst, note=note, message=recipient)
    return None


_BAD = (ValueError, TypeError, KeyError, IndexError, AttributeError, OverflowError)


def _axelar_token(chain, result, sender, logs):
    """Enrich a direct gateway call only with a matching known-contract transfer."""
    amount = result['raw_amount']
    if amount == NA:
        return
    tokens = {addr: (symbol, dec) for symbol, (addr, dec) in _TOKENS.get(chain, {}).items()}
    matches = set()
    for log in logs:
        try:
            token = log['address'].lower()
            if token not in tokens or log.get('removed'):
                continue
            symbol, dec = tokens[token]
            topics = log['topics']
            if len(topics) != 3 or topics[0].lower() != (
                    '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'):
                continue
            if (symbol != result['source_symbol']
                    or _addr(_bytes(topics[1], 32)) != sender
                    or _addr(_bytes(topics[2], 32)) != result['router']
                    or _uint(_bytes(log['data'], 32)) != int(amount)):
                continue
            matches.add((token, dec))
        except _BAD:
            continue
    if len(matches) == 1:
        token, decimals = matches.pop()
        result.update(asset=token, amount=units(amount, decimals))
        result['evidence'] += ' · 원천 ERC-20 Transfer 일치'


def parse_bridge(chain: str, tx: dict, receipt: dict, supported: set[str]) -> dict | None:
    """Decode one successful outbound intent. Unknown destinations keep supported=None.

    A specific transfer takes priority over a messaging protocol transporting it.
    Never attribute gas, relay IDs or a remote application to the end beneficiary.
    """
    try:
        _check(chain in _SOURCE and _num(receipt['status']) == 1)
        _check(isinstance(supported, (set, frozenset)) or supported is None)
        sender = _addr(_bytes(tx['from'], 20))
        target = _addr(_bytes(tx['to'], 20))
        _check(sender != ZERO and target != ZERO)
        value = _num(tx.get('value', 0))
        if tx.get('chainId') is not None:
            _check(_num(tx['chainId']) == _SOURCE[chain])
        if receipt.get('from'):
            _check(sender == receipt['from'].lower())
        if receipt.get('to'):
            _check(target == receipt['to'].lower())
        for k, other in [('hash', 'transactionHash'), ('blockHash', 'blockHash')]:
            if tx.get(k) and receipt.get(other):
                _check(tx[k].lower() == receipt[other].lower())
        logs = receipt.get('logs', [])
        _check(isinstance(logs, list))
    except _BAD:
        return None

    direct = None
    if is_bridge(chain, target):
        try:
            direct = _direct(chain, tx, target, sender, value, supported)
        except _BAD:
            pass
    candidates = []
    axelar_logs = []
    for log in logs:
        try:
            for key in ('transactionHash', 'blockHash'):
                expected = receipt.get(key) or tx.get('hash' if key == 'transactionHash' else key)
                if log.get(key) and expected:
                    _check(expected.lower() == log[key].lower())
            if direct and direct['name'] == 'Axelar':
                axelar_logs.append(log)
            if (direct and direct['name'] == 'Wormhole' and not log.get('removed')
                    and log.get('address', '').lower() == _WORM_CORE.get(chain)):
                event = _worm_publish(chain, log, target, direct, supported, value)
            else:
                event = _event(chain, log, sender, target, value, supported)
            if event:
                candidates.append(event)
        except _BAD:
            continue
    if direct:
        for event in candidates:
            if event['router'] != target:
                continue
            if any(direct[k] != NA and event[k] != NA and direct[k] != event[k]
                   for k in ('destination', 'recipient', 'message_recipient', 'asset', 'raw_amount',
                             'source_symbol')):
                return None
            event['evidence'] += ' · calldata 일치'
            if axelar_logs:
                _axelar_token(chain, event, sender, axelar_logs)
            return event
        if axelar_logs:
            _axelar_token(chain, direct, sender, axelar_logs)
        return direct
    if candidates:
        candidates.sort(key=lambda x: (x['message_recipient'] != NA, x['router'] != target))
        best = candidates[0]
        if len(candidates) > 1:
            best['evidence'] += f' · 관련 로그 {len(candidates)}건 중 대표 1건'
        return best
    return None
