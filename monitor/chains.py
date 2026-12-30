"""Network registry. The Upbit net_type is not necessarily the currency or chain ID.

Only networks with a confirmed eth_chainId are assigned to the EVM adapter.
Endpoints, seed roles, data sources and independent coverage are in CHAINS.md.
"""

def _evm(cid, net, native, urls, explorer="", interval=30, confirm=3):
    return {
        "id": cid, "net": net, "native": native,
        "urls": ["https://" + u for u in urls.split()],
        "explorer": "https://" + explorer + "/tx/" if explorer else "",
        "interval": interval, "confirm": confirm,
    }


EVM = {
    "eth": _evm(1, "ETH", "ETH", "ethereum-rpc.publicnode.com eth.drpc.org", "etherscan.io", 12, 2),
    "bsc": _evm(56, "BNB", "BNB", "bsc-rpc.publicnode.com bsc-dataseed.binance.org "
                "bsc-dataseed1.defibit.io bsc-dataseed1.ninicoin.io", "bscscan.com", 3, 8),
    "arb": _evm(42161, "ARBITRUM", "ETH", "arbitrum-one-rpc.publicnode.com arb1.arbitrum.io/rpc "
                "arbitrum.drpc.org", "arbiscan.io", 3, 8),
    "base": _evm(8453, "BASENET", "ETH", "base-rpc.publicnode.com mainnet.base.org base.drpc.org",
                 "basescan.org", 5, 4),
    "op": _evm(10, "OPTIMISM", "ETH", "optimism-rpc.publicnode.com mainnet.optimism.io optimism.drpc.org",
               "optimistic.etherscan.io", 5, 4),
    "pol": _evm(137, "POL", "POL", "polygon-bor-rpc.publicnode.com polygon.drpc.org "
                "polygon.api.onfinality.io/public", "polygonscan.com", 5, 10),
    "world": _evm(480, "WLDCHAIN", "ETH", "worldchain-mainnet.g.alchemy.com/public worldchain.drpc.org",
                  "worldscan.org", 5, 4),
    "avax": _evm(43114, "AVAX", "AVAX", "api.avax.network/ext/bc/C/rpc avalanche-c-chain-rpc.publicnode.com",
                 "snowscan.xyz", 5, 3),
    "linea": _evm(59144, "LINEANET", "ETH", "rpc.linea.build linea-rpc.publicnode.com",
                  "lineascan.build", 10, 2),
    "kaia": _evm(8217, "KAIA", "KAIA", "public-en.node.kaia.io kaia.blockpi.network/v1/rpc/public",
                 "kaiascan.io", 4, 3),
    "0g": _evm(16661, "0G", "0G", "evmrpc.0g.ai"),
    "arc": _evm(5042, "ARC", "USDC", "rpc.mainnet.arc.io"),
    "astr": _evm(592, "ASTR", "ASTR", "evm.astar.network"),
    "bera": _evm(80094, "BERA", "BERA", "rpc.berachain.com", "berascan.com"),
    "bfc": _evm(3068, "BFC", "BFC", "public-01.mainnet.thebifrost.io/rpc"),
    "celo": _evm(42220, "CELO", "CELO", "forno.celo.org", "celoscan.io"),
    "chiliz": _evm(88888, "CHZ", "CHZ", "rpc.ankr.com/chiliz"),
    "cfx": _evm(1030, "CFX", "CFX", "evm.confluxrpc.com", "evm.confluxscan.io"),
    "ctc": _evm(102030, "CTC", "CTC", "mainnet3.creditcoin.network"),
    "data": _evm(1514, "DATA", "DATA", "mainnet.storyrpc.io"),
    "etc": _evm(61, "ETC", "ETC", "etc.etcdesktop.com", "etc.blockscout.com", 30, 20),
    "ethw": _evm(10001, "ETHW", "ETHW", "mainnet.ethereumpow.org", "", 30, 20),
    "fil": _evm(314, "FIL", "FIL", "api.node.glif.io/rpc/v1", "", 30, 5),
    "flare": _evm(14, "FLR", "FLR", "flare-api.flare.network/ext/C/rpc", "flare-explorer.flare.network"),
    "frax": _evm(252, "FRAX", "FRAX", "rpc.frax.com", "fraxscan.com"),
    "gensyn": _evm(685689, "GENSYN", "AI", "rpc-gensyn-mainnet.t.conduit.xyz"),
    "hyperevm": _evm(999, "HYPE", "HYPE", "rpc.hyperliquid.xyz/evm", "hyperevmscan.io"),
    "iotex": _evm(4689, "IOTX", "IOTX", "babel-api.mainnet.iotex.io"),
    "katana": _evm(747474, "KATANA", "ETH", "rpc.katana.network", "katanascan.com"),
    "kava": _evm(2222, "KAVA", "KAVA", "evm.kava.io"),
    "mega": _evm(4326, "MEGAETH", "ETH", "mainnet.megaeth.com/rpc"),
    "meta": _evm(11, "META", "META", "api.metadium.com/prod"),
    "metal": _evm(1750, "METAL", "ETH", "rpc.metall2.com"),
    "monad": _evm(143, "MON", "MON", "rpc.monad.xyz", "monadscan.com"),
    "peaq": _evm(3338, "PEAQ", "PEAQ", "peaq.api.onfinality.io/public"),
    "pros": _evm(1672, "PROS", "PROS", "rpc.pharos.xyz"),
    "plasma": _evm(9745, "XPL", "XPL", "rpc.plasma.to", "plasmascan.to"),
    "rei": _evm(47805, "REI", "REI", "rpc.rei.network"),
    "ritual": _evm(784, "RITUAL", "RITUAL", "rpc.ritualfoundation.org", "explorer.ritualfoundation.org"),
    "robinhood": _evm(4663, "ROBINHOOD", "ETH", "rpc.mainnet.chain.robinhood.com",
                      "robinhoodchain.blockscout.com"),
    "sei": _evm(1329, "SEI", "SEI", "evm-rpc.sei-apis.com"),
    "somi": _evm(5031, "SOMI", "SOMI", "api.infra.mainnet.somnia.network"),
    "sgb": _evm(19, "SGB", "SGB", "songbird-api.flare.network/ext/C/rpc", "songbird-explorer.flare.network"),
    "stable": _evm(988, "STABLENET", "USDT0", "rpc.stable.xyz"),
    "strax": _evm(105105, "STRAX", "STRAX", "rpc.stratisevm.com"),
    "taiko": _evm(167000, "TAIKONET", "ETH", "rpc.mainnet.taiko.xyz", "taikoscan.io"),
    "theta": _evm(361, "THETA", "TFUEL", "eth-rpc-api.thetatoken.org/rpc"),
    "vana": _evm(1480, "VANA", "VANA", "rpc.vana.org"),
    "zksync": _evm(324, "ZKSYNC", "ETH", "mainnet.era.zksync.io", "explorer.zksync.io"),
}

OTHER = {
    "solana": "SOL", "tron": "TRX", "xrp": "XRP", "sui": "SUI", "aptos": "APT",
    "dotassethub": "DOT", "cropos": "CRO", "stellar": "XLM", "ton": "GRAM",
    **{k.lower(): k for k in """
        A ADA AKT ALGO ALLO ARDR ARK ATOM BABY BCH BSV BTC CC CKB DGB DOGE EGLD ELF ENJ ETHF
        EVR FCT2 HBAR HIVE HP ICP ICZ INIT INJ IOST IOTA KLY LUK LUNA2 LWP MED MINA NEAR NEO
        ONT OSMO POKT POLYX QKC QTUM RVC SC STEEM STRK STX TAO TIA VAL VERONA VET WAVES WAXP
        XEC XTZ XYM
    """.split()},
}

# Labels establish monitoring scope only. Do not treat them as proof of ownership.
EXTRA_SEEDS = [
    ("op", "gas", "0x9aa7339636fc99b3f4bf657fc60232df3c7e1ef0", "WCT·WLD 공통 집금 8건에서 역추적한 추정 송금원"),
    ("kaia", "gas", "0xbadfc1fb53760a67633227fb3248ab1f8b1e3ec6", "USDT 공통 집금 180건에서 역추적한 추정 송금원"),
    ("tron", "hot", "TASUAUKXCqvwYjesEWv22pFjRsCeF4NKot", "Tronscan 운영 라벨 표본"),
    ("solana", "hot", "7mhcgF1DVsj5iv4CxZDgp51H6MBBwqamsH1KnqXhSRc5", "Solscan 라벨 표본"),
    ("solana", "hot", "3TfW6c781P6H63o4csMQ8tXyMUanCJNzcDwZZuBJkdNp", "Solscan 2Z 토큰 권한자 표본"),
    ("solana", "hot", "9CquxxpHZakMyttrqwKPTNwRqRoJ4xNPm2ZsVwAAKYPk", "Solscan 라벨 표본"),
    ("solana", "hot", "8N2ssXZGJbvVLszanERuCJpLZd2nuADgpZwLkDDxwNnS", "Solscan 라벨 표본"),
    ("solana", "hot", "555oNTKdRECgyLn8fBvySoN6hXMCszFq1Y4oea9p3ZFB", "Solscan 라벨 표본"),
    ("xrp", "hot", "rYmTPYVPLv4EbhTN4Uw8nfvjyShLGESMV", "이벤트 CSV의 RLUSD 운영 추정 주소"),
    ("xrp", "hot", "rsZHstk4kkEaNgGvVEDQ47fUanUF5LoEmU", "이벤트 CSV의 RLUSD 운영 추정 주소"),
    ("xrp", "hot", "rPoCnZVpwXHyX2UWXduSosLXqBZJy8Ds32", "이벤트 CSV의 RLUSD 운영 추정 주소"),
]
