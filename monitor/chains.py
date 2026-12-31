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
    ("evm", "bithumb_event", "0x46e21fa3a6b5d2ec25dd756d445891e3ef9fbb51", "빗썸 B · ES 및 분할 입금 대조 · 체인별 귀속 검증 필요"),
    ("evm", "bithumb_funder", "0x4c18e3a2e35ad4f324ecd34c88074271d0643edf", "빗썸 B 최초 가스 공급원 · Ethereum·Base·BSC 지급 확인"),
    ("eth", "bithumb_funder", "0xef317e433b0836f294866d43f67d6871b609b351", "빗썸 B 대형 ETH 공급원"),
    # 2026-12-31 · reports/new_seeds_added_20261231.csv (KST, proof links)
    ("base", "bithumb_event", "0xfe1b5c710c7bd388065b1219fa7565b28693d75c", "빗썸 B3/AVNT/SAPIEN 분할 입금 및 전액 집금 · 0xa41a9b7cd310c7bfb7b49545c7515767a95bf433ecb55c9f97ecd615770bc138"),
    ("bsc", "bithumb_event", "0x700e61dd3aa4fa1e6a7ed9769bb25373c0f4da52", "빗썸 PARTI/XTER/CYS 분할 입금 및 전액 집금 · 0xe11ebb5f256933e12d4b2ca5d33300d214520ea49af5b79804b3e39b68862272"),
    ("eth", "collector", "0x96ec6b5f71588a0e05b06b69f07705b9e56f9585", "업비트 TURBO · 집금 목적지 · 0x183993a8529e1e39d171e322664ed037d98184adf62301257dfdab7bd7645ed7"),
    ("solana", "hot", "7egE1cj5NwWhakQgCNcLheQ6GvWGqGYswET3Er3vgUcs", "업비트 USDGO · 집금 소유 주소 · 44NMfKn1SqQAaChnRk4P6kxFywYmdA4urZ26d1oCV99ZA1bYqXo6TePaLXz3PAyEiuMAFccLRmVie4m2817EahhV"),
    ("solana", "hot", "9AEoEkC7jw7iHEUZWePG8zLBg8ViVmsYG7GDBpnvfZ4w", "업비트 USDGO · 집금 소유 주소 · 474LDvEx2AH36RmguPHJ2tBSZDQcvyojQz155r3C5TBXBnTn7smw9t4F9uovgmAVqLcpHz6h2Frxvrp5t9JQ1UCr"),
    ("solana", "gas", "2Jw5hGHsfU7B62mcD4KnASKGD1WJHQufR1LAM17QqHHV", "업비트 SOL · 공동 서명 수수료 지급원 · 4CbcA5cEPQACDd5MdF6QgerkRLXRvvvLicR7pzv9dMMgWhuj6oxuMGiQAG1Fogm2DXwDeSgq5eJb7ryJfxhbzZyQ"),
    ("solana", "gas", "8Ls1xgw2gDJC2EenQTzNMHMEZZEQmbaKkpLGuKyj2U6W", "업비트 SOL · 공동 서명 수수료 지급원 · 466MFGVG6eB9caDBxWngRrgAwEnhJfgutuGFXVAMBREEGQzFbfkqeonhngUhP48xA54APDL8c5odyoWuJz7ZDCEj"),
    ("solana", "observe", "C4KZpdSQKnqD9F935jLrpyQfyNTocusCaxM5gEDSYeAe", "업비트 USDGO + POPCAT · 입금 중계 소유 주소 · 44NMfKn1SqQAaChnRk4P6kxFywYmdA4urZ26d1oCV99ZA1bYqXo6TePaLXz3PAyEiuMAFccLRmVie4m2817EahhV"),
    ("solana", "hot", "2Y6deWqV1WVa1EjXDa9RP5SKZmN1QmNjoSdoFXvyeZgq", "업비트 POPCAT · 첫 집금 · 4oEWW3yuuPkkuTWaUN5KFGVAQKknd7UfxUFanY4QFrSX7TUqPbYBxhrFCQDhFtVsLjDXUUBQ3o1y7Q1q6CVpX2so"),
    ("solana", "hot", "GJPKX2RNKTvGcyZtZktuweXwbarwNM4e1S4TDFKrdf2m", "업비트 POPCAT · 소액 후속 수신 · 2pGL1ETUsBrFiSLtcaaXE3qB6uF92wGBzcLqDPcYvUDgA9xE6UttUbdAyVhHsMzk7LtNo6iH1PqUQYCv7kZ7Juuj"),
    ("solana", "gas", "FHDSimVB8HjBZabAZSt83kRreog7eYFWwampGws9cZhD", "업비트 USDGO 및 POPCAT 집금 수수료 · 기존 시드 공동 서명 · T2HbPWpq1LcfWQp9v5jg8FqTZaQxdJRw1MbVwW4PqTKJxRN6MMyXduT82GGm32SpUHD3xNJmE8ERqKJHkNidFmA"),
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
