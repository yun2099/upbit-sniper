"""Public height probes and finalized Solana, Tron and XRP Ledger transfers.

This module has no database or network side effects on import. Its caller only
advances a durable cursor after scan() returns successfully.
"""
import hashlib
import os
import re
from decimal import Decimal
from functools import lru_cache
from urllib.parse import quote

from .chains import OTHER
from .config import NA, fmt, units
from .verify import string as abi_string

# REST path readers use decimal fields unless the field explicitly starts with 0x.
_REST = {
    "a": ("eos.greymass.com/v1/chain/get_info", "head_block_num"),
    "ada": ("api.koios.rest/api/v1/tip", "0.block_height"),
    "algo": ("mainnet-api.algonode.cloud/v2/status", "last-round"),
    "aptos": ("api.mainnet.aptoslabs.com/v1", "block_height"),
    "ardr": ("ardor.jelurida.com/nxt?requestType=getBlockchainStatus", "numberOfBlocks"),
    "ark": ("api.ark.io/api/blockchain", "data.block.height"),
    "bch": ("api.blockchair.com/bitcoin-cash/stats", "data.best_block_height"),
    "bsv": ("api.bitails.io/network/info", "blocks"),
    "btc": ("blockstream.info/api/blocks/tip/height", ""),
    "cc": ("scan.sv-1.global.canton.network.sync.global/api/scan/v0/round-of-latest-data", "round"),
    "dgb": ("chainz.cryptoid.info/dgb/api.dws?q=getblockcount", ""),
    "doge": ("api.blockcypher.com/v1/doge/main", "height"),
    "egld": ("gateway.multiversx.com/network/status/4294967295", "data.status.erd_nonce"),
    "elf": ("aelf-public-node.aelf.io/api/blockChain/chainStatus", "BestChainHeight"),
    "evr": ("evr.cryptoscope.io/api/getblockcount", ""),
    "hbar": ("mainnet-public.mirrornode.hedera.com/api/v1/blocks?limit=1&order=desc", "blocks.0.number"),
    "icp": ("ledger-api.internetcomputer.org/transactions?limit=1", "blocks.0.block_height"),
    "iost": ("api.iost.io/getChainInfo", "head_block"),
    "kly": ("service.klayr.xyz/api/v3/blocks?limit=1", "data.0.height"),
    "qtum": ("qtum.info/api/info", "height"),
    "sc": ("api.siascan.com/consensus/tip", "height"),
    "stellar": ("horizon.stellar.org/ledgers?limit=1&order=desc", "_embedded.records.0.sequence"),
    "stx": ("api.hiro.so/extended/v2/blocks?limit=1", "results.0.height"),
    "ton": ("toncenter.com/api/v2/getMasterchainInfo", "result.last.seqno"),
    "val": ("chainz.cryptoid.info/val/api.dws?q=getblockcount", ""),
    "vet": ("mainnet.vechain.org/blocks/best", "number"),
    "waves": ("nodes.wavesnodes.com/blocks/height", "height"),
    "waxp": ("wax.greymass.com/v1/chain/get_info", "head_block_num"),
    "xec": ("api.blockchair.com/ecash/stats", "data.best_block_height"),
    "xtz": ("api.tzkt.io/v1/head", "level"),
    "xym": ("symbol-main-1.nemtus.com:3001/chain/info", "height"),
}
_COSMOS = {
    "akt": "akash", "allo": "allora", "atom": "cosmoshub", "baby": "babylon",
    "cropos": "cryptoorgchain", "fct2": "firmachain", "inj": "injective", "luna2": "terra2",
    "med": "panacea", "osmo": "osmosis", "pokt": "pocket", "tia": "celestia", "verona": "xion",
}
for _key, _prefix in {
    **{k: "rest.cosmos.directory/" + v for k, v in _COSMOS.items()},
    "hp": "api.hippo-protocol.com", "init": "rest.initia.xyz",
}.items():
    _REST[_key] = (_prefix + "/cosmos/base/tendermint/v1beta1/blocks/latest", "block.header.height")

_RPCS = {
    "ckb": ("mainnet.ckb.dev", "get_tip_block_number", "result"),
    "dotassethub": ("polkadot-asset-hub-rpc.polkadot.io", "chain_getHeader", "result.number"),
    "enj": ("rpc.relay.blockchain.enjin.io", "chain_getHeader", "result.number"),
    "ethf": ("rpc.etherfair.org", "eth_blockNumber", "result"),
    "hive": ("api.hive.blog", "condenser_api.get_dynamic_global_properties", "result.head_block_number"),
    "iota": ("api.mainnet.iota.cafe", "iota_getLatestCheckpointSequenceNumber", "result"),
    "near": ("rpc.mainnet.near.org", "status", "result.sync_info.latest_block_height"),
    "neo": ("mainnet1.neo.coz.io:443", "getblockcount", "result"),
    "ont": ("dappnode1.ont.io:10336", "getblockcount", "result"),
    "polyx": ("mainnet-rpc.polymesh.network", "chain_getHeader", "result.number"),
    # One shard only. Its head must never be compared with the root chain's height.
    "qkc": ("mainnet-s0-ethapi.quarkchain.io", "eth_blockNumber", "result"),
    "steem": ("api.steemit.com", "condenser_api.get_dynamic_global_properties", "result.head_block_number"),
    "strk": ("starknet-rpc.publicnode.com", "starknet_blockNumber", "result"),
    "tao": ("entrypoint-finney.opentensor.ai:443", "chain_getHeader", "result.number"),
}

_GRAPHQL = {
    "sui": ("graphql.mainnet.sui.io/graphql", "{ checkpoint { sequenceNumber } }",
            "data.checkpoint.sequenceNumber"),
    "mina": ("api.minascan.io/node/mainnet/v1/graphql",
             "{ bestChain(maxLength: 1) { protocolState { consensusState { blockHeight } } } }",
             "data.bestChain.0.protocolState.consensusState.blockHeight"),
}

# Only official status is available by default for these networks.
STATUS_ONLY = frozenset({"luk", "lwp", "rvc", "icz"})
_SCANNERS = {
    "solana": ["https://api.mainnet-beta.solana.com", "https://solana-rpc.publicnode.com"],
    "tron": ["https://api.trongrid.io"],
    "xrp": ["https://s1.ripple.com:51234", "https://xrplcluster.com", "https://s2.ripple.com:51234"],
}
_TRANSFER = "ddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
_SYSTEM = "11111111111111111111111111111111"
_SPL = {"TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA", "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"}

# Names are hints for suppression only. Neither identity nor economic value is
# established by a symbol, and raw amounts always use the chain's decimals.
SOL_MINTS = {
    "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v": "USDC",
    "Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB": "USDT",
    "So11111111111111111111111111111111111111112": "WSOL",
    "J6pQQ3FAcJQeWPPGppWRb4nM8jU3wLyYbRrLh7feMfvd": "2Z",
    "MEW1gQWJ3nEXg2qgERiKu7FAFj79PHvQVREQUzScPP5": "MEW",
    "5MAYDfq5yxtudAhtfyuMBuHZjgAbaS9tbEyEQYAhDS5y": "ACS",
    "7JA5eZdCzztSfQbJvS8aVVxMFfd81Rs9VvwnocV1mKHu": "GEOD",
    "HZ1JovNiVvGrGNiiYvEozEVgZ58xaU3RKwX8eACQBCt3": "PYTH",
    "4k3Dyjzvzp8eMZWUXbBCjEvwSkkk59S5iCNLY3QrkX6R": "RAY",
    "rndrizKT3MK1iimdxRdWabcF7Zg7AR5T4nud4EkHBof": "RENDER",
    "6p6xgHyF7AeE6TZkSmFsko444wqoP15icUSqi2jfGiPN": "TRUMP",
}
TRON_TOKENS = {
    "TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t": "USDT",
    "TCFLL5dx5ZJdKnWuesXxi1VPwjLVmWZZy9": "JST",
    "TAFjULxiVgT4qWk6UZwjqwZXTSaGaqnVp4": "BTT",
    "TSSMHYeV2uE9qYH95DqyoCuNCzEL1NvU3S": "SUN",
    "TFczxzPhnThNSqr5by8tvxsdCFRRz6cPNq": "APENFT",
    "TLa2f6VPqDgRE67v1736s7bJ8Ray5wYjU7": "WIN",
}


def _body(method, args=()):
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": list(args)}


def _valid_num(x):
    if type(x) is int:
        return x
    if isinstance(x, str) and re.fullmatch(r"(0x[a-fA-F0-9]+|[0-9]+)", x):
        return int(x, 16 if x.startswith("0x") else 10)
    raise ValueError("잘못된 정수 응답")


def _extract(doc, path):
    for name in path.split(".") if path else ():
        doc = doc[int(name)] if name.isdigit() else doc[name]
    return _valid_num(doc)


def _urls(chain, defaults):
    custom = os.getenv(chain.upper() + "_RPC_URL", "")
    urls = [v.strip().rstrip("/") for v in custom.split(",") if v.strip()]
    key = os.getenv("HELIUS_API_KEY", "").strip()
    if chain == "solana" and key:
        urls.append("https://mainnet.helius-rpc.com/?api-key=" + quote(key, safe=""))
    return list(dict.fromkeys(urls + defaults))


def _try(chain, defaults, op):
    failures = []
    for url in _urls(chain, defaults):
        try:
            return op(url)
        except (RuntimeError, TypeError, ValueError, KeyError, IndexError, AttributeError) as exc:
            # Never copy custom endpoint paths, query strings or server replies into the audit log.
            tag = re.search(r"(?:HTTP |RPC )-?\d+|cooldown|timeout", str(exc))
            failures.append(tag[0] if tag else type(exc).__name__)
    raise RuntimeError(f"{chain} 조회 실패 ({', '.join(failures) or '공개 조회처 미확인'})")


def _rpc(http, url, method, args, timeout=12):
    doc = http.request(url, _body(method, args), timeout=timeout)
    response = doc["result"]
    if response is None or (isinstance(response, dict) and response.get("error")):
        raise RuntimeError("RPC 결과 없음")
    return response


def _xrp(http, url, method, **params):
    return _rpc(http, url, method, [dict(api_version=2, **params)])


def _height(chain, http, url):
    if chain == "solana":
        h = _rpc(http, url, "getSlot", [{"commitment": "finalized"}])
    elif chain == "tron":
        doc = http.request(url + "/walletsolidity/getnowblock", {})
        h = doc["block_header"]["raw_data"]["number"]
    elif chain == "xrp":
        doc = _xrp(http, url, "ledger", ledger_index="validated", transactions=False)
        if not doc.get("validated"):
            raise RuntimeError("미확정 원장")
        h = doc["ledger_index"]
    elif chain in _GRAPHQL:
        _, query, path = _GRAPHQL[chain]
        h = _extract(http.request(url, {"query": query}), path)
    elif chain in _RPCS:
        _, method, path = _RPCS[chain]
        if chain == "qkc" and _valid_num(_rpc(http, url, "eth_chainId", [])) != 100001:
            raise RuntimeError("QKC 샤드 불일치")
        h = _extract(http.request(url, _body(method)), path)
    else:
        path = _REST[chain][1] if chain in _REST else ""
        h = _extract(http.request(url), path)
    n = _valid_num(h) - int(chain in {"neo", "ont", "ardr"})
    if n <= 0:
        raise RuntimeError("높이 미확인")
    return n


def height(chain, http):
    """Return an independent head in the network's own units, never a local estimate."""
    if chain not in OTHER:
        raise ValueError("미등록 체인")
    if chain in _SCANNERS:
        urls = _SCANNERS[chain]
    elif chain in _GRAPHQL:
        urls = ["https://" + _GRAPHQL[chain][0]]
    elif chain in _REST or chain in _RPCS:
        urls = ["https://" + (_REST.get(chain) or _RPCS[chain])[0]]
    else:
        urls = []
    if chain == "btc":
        urls.append("https://mempool.space/api/blocks/tip/height")
    if chain == "bsv":
        urls.append("https://api.whatsonchain.com/v1/bsv/main/chain/info")
    return _try(chain, urls, lambda url: _height(chain, http, url))


def _event(ts, tx, idx, src, dst, amount, asset, token="", **extra):
    if not (ts and tx and src and dst) or not amount or Decimal(amount) <= 0:
        raise ValueError("불완전한 전송")
    return dict(ts=int(ts), tx=tx, idx=idx, src=src, dst=dst, amount=amount, asset=asset,
                token=token, **extra)


def _solana_block(http, url, block):
    cfg = {"encoding": "jsonParsed", "commitment": "finalized", "transactionDetails": "full",
           "maxSupportedTransactionVersion": 1, "rewards": False}
    try:
        obj = _rpc(http, url, "getBlock", [block, cfg], timeout=30)
    except RuntimeError as exc:
        # A missing result also occurs for pruned history. A skipped slot can only
        # be consumed if two surrounding finalized blocks link across the gap.
        if not any(s in str(exc) for s in ("-32007", "-32009", "결과 없음")):
            raise
        recent = _rpc(http, url, "getBlocks", [max(block-16, 0), block+16, {"commitment": "finalized"}])
        later = [n for n in recent if n > block]
        if block in recent or not later:
            raise
        cfg["transactionDetails"] = "none"
        after = _rpc(http, url, "getBlock", [min(later), cfg])
        if 0 <= int(after["parentSlot"]) < block:
            return None
        raise
    if not obj.get("blockhash") or not isinstance(obj["transactions"], list) or obj.get("blockTime") is None:
        raise RuntimeError("불완전한 Solana 블록")
    return obj


def _solana_mints(http, url, mints, block):
    """Read mint state independently. Failure never promotes a transfer to verified."""
    mint_info = {}
    keys = sorted(mints)
    for start in range(0, len(keys), 100):
        chunk = keys[start:start+100]
        try:
            opts = {"encoding": "jsonParsed", "commitment": "finalized", "minContextSlot": block}
            reply = _rpc(http, url, "getMultipleAccounts", [chunk, opts])
            if int(reply["context"]["slot"]) < block or len(reply["value"]) != len(chunk):
                continue
            for mint, account in zip(chunk, reply["value"]):
                if not account or account["owner"] not in _SPL:
                    continue
                parsed = account["data"]["parsed"]
                info = parsed["info"]
                if parsed["type"] != "mint" or not info["isInitialized"]:
                    continue
                sym = next((e["state"].get("symbol") for e in info.get("extensions", [])
                            if e["extension"] == "tokenMetadata" and e["state"].get("mint") == mint), None)
                mint_info[mint] = (account["owner"], _valid_num(info["decimals"]), _valid_num(info["supply"]), sym)
        except (RuntimeError, TypeError, ValueError, KeyError, AttributeError):
            continue
    return mint_info


def _solana(http, url, block, addresses):
    return solana_events(http, url, block, addresses, _solana_block(http, url, block))


_ATA = 'ATokenGPvbdGVxr1b2hvZbsiqW5xWH25efTNsLJA8knL'


def _new_token_accounts(record, ordered, addresses, pre, post, ts):
    """Match ATA CPI, actual rent funding and SPL initialization by account, once per tx."""
    tx=record['transaction']
    msg=tx['message']
    keys=msg['accountKeys']
    if not keys or not tx.get('signatures'):
        return []
    first=keys[0]
    payer=first['pubkey'] if isinstance(first,dict) else first
    signer=(first.get('signer') is True if isinstance(first,dict)
            else (msg.get('header') or {}).get('numRequiredSignatures',0)>0)
    signer=bool(signer and tx['signatures'][0] and tx['signatures'][0]!='1'*64)
    records={}
    funding={}
    creators={}
    for idx,inst in enumerate(ordered):
        parsed=inst.get('parsed')
        if not isinstance(parsed,dict):
            continue
        kind=parsed.get('type')
        info=parsed.get('info') or {}
        pid=inst.get('programId')
        if pid==_SYSTEM:
            target=info.get('newAccount') if kind in ('createAccount','createAccountWithSeed') else None
            if target and info.get('source'):
                creators.setdefault(target,set()).add(info['source'])
            if kind in ('transfer','transferWithSeed') and int(info.get('lamports',0))>0:
                target=info.get('destination')
            if target and info.get('source'):
                funding.setdefault(target,set()).add(info['source'])
            continue
        ata=pid==_ATA and kind in ('create','createIdempotent')
        init=pid in _SPL and kind in ('initializeAccount','initializeAccount2','initializeAccount3')
        if not (ata or init):
            continue
        account=info.get('account') or info.get('associatedAccount')
        owner=info.get('wallet') if ata else info.get('owner')
        mint=info.get('mint')
        if not account or not mint or not owner:
            continue
        row=records.setdefault(account,dict(idx=idx,owner=owner,mint=mint,ata=False,init=False,program=None,
                                             conflict=False,instructions=[],payers=set()))
        row['instructions'].append(kind)
        if (owner,mint)!=(row['owner'],row['mint']):
            row['conflict']=True
        if ata:
            row['ata']=True
            if info.get('source'):
                row['payers'].add(info['source'])
            program=info.get('tokenProgram') or info.get('tokenProgramId')
        else:
            row['init']=True
            program=pid
        if program:
            if row['program'] and row['program']!=program:
                row['conflict']=True
            row['program']=program
    result=[]
    for account,r in records.items():
        owner,mint=r['owner'],r['mint']
        if owner not in addresses and payer not in addresses:
            continue
        sources=r['payers']|funding.get(account,set())
        # An owner top-up must not obscure the actual creator. Keep every
        # transfer source for the separate third-party funding veto.
        rent_sources=r['payers']|creators.get(account,set()) or sources
        source=next(iter(rent_sources)) if len(rent_sources)==1 else NA
        after=post.get(account)
        present=bool(after and after[:2]==(owner,mint))
        # Successful idempotent on an existing account is NOT evidence of a new slot.
        created=present and account not in pre and not r['conflict']
        if r['instructions']==['createIdempotent'] and account not in funding:
            balances=record['meta'].get('preBalances') or []
            positions=[k['pubkey'] if isinstance(k,dict) else k for k in keys]
            i=positions.index(account) if account in positions else len(balances)
            created=created and i<len(balances) and balances[i]==0
        raw=after[3] if present else 0
        result.append(dict(ts=ts,tx=tx['signatures'][0],idx=r['idx'],src=source,dst=owner,
            asset=SOL_MINTS.get(mint,NA),token=mint,amount=NA,raw=str(raw),ata=True,
            account=account,owner=owner,mint=mint,feePayer=payer,fee_signer=signer,source=source,
            sources=sorted(sources),instructions=r['instructions'],associated=r['ata'],
            created=created,existing=account in pre,conflict=r['conflict'],program=r['program'],
            balance_decimals=after[2] if present else None,verified=False))
    return result


def solana_events(http, url, block, addresses, obj):
    if obj is None:
        return []
    result, tokens, created = [], [], []
    addresses=set(addresses)
    ts = obj["blockTime"]
    for record in obj["transactions"]:
        meta, transaction = record["meta"], record["transaction"]
        if meta is None:
            raise RuntimeError("Solana 거래 메타데이터 누락")
        if meta["err"] is not None:
            continue
        tx = transaction["signatures"][0]
        msg = transaction["message"]
        keys = [k["pubkey"] if isinstance(k, dict) else k for k in msg["accountKeys"]]
        pre, post = {}, {}
        for side, values in (("preTokenBalances", pre), ("postTokenBalances", post)):
            for b in meta.get(side) or []:
                if not b.get("owner"):
                    continue
                a = b["uiTokenAmount"]
                values[keys[b["accountIndex"]]] = (b["owner"], b["mint"], _valid_num(a["decimals"]),
                                                   _valid_num(a["amount"]))
        if not addresses.intersection(keys) and not any(b[0] in addresses for b in (*pre.values(), *post.values())):
            continue
        inner = {i["index"]: i["instructions"] for i in meta.get("innerInstructions") or []}
        ordered = [instr for j, outer in enumerate(msg["instructions"]) for instr in (outer, *inner.get(j, []))]
        start=len(result)
        for instr in ordered:
            parsed=instr.get('parsed') or {}
            if not isinstance(parsed,dict) or instr.get('programId')!=_SYSTEM or parsed.get('type')!='transfer':
                continue
            info=parsed.get('info') or {}
            if (info.get('source') in addresses and info.get('destination')
                    and 2000000<=int(info.get('lamports',0))<=500000000):
                addresses.add(info['destination'])
        accounts=_new_token_accounts(record,ordered,addresses,pre,post,ts)
        result.extend(accounts)
        created.extend(accounts)
        for idx, instr in enumerate(ordered):
            parsed = instr.get("parsed")
            if not isinstance(parsed, dict) or parsed.get("type") not in (
                    "transfer", "transferChecked", "transferCheckedWithFee", "transferWithSeed"):
                continue
            pid, info = instr.get("programId"), parsed["info"]
            a, b = info.get("source"), info.get("destination")
            if not a or not b or a == b:
                continue
            if pid == _SYSTEM:
                if (a in addresses or b in addresses) and int(info["lamports"]) > 0:
                    native=_event(ts, tx, idx, a, b, units(info["lamports"], 9), "SOL")
                    before=meta.get('preBalances') or []
                    if b in keys and keys.index(b)<len(before):
                        native['fresh']=before[keys.index(b)]==0
                    result.append(native)
                continue
            if pid not in _SPL:
                continue
            # Use token-account owners, never a delegate or the ATA as an owner.
            src, dst = pre.get(a) or post.get(a), post.get(b) or pre.get(b)
            if not src or not dst or src[1:3] != dst[1:3] or src[0] == dst[0]:
                continue
            if src[0] not in addresses and dst[0] not in addresses:
                continue
            mint, d = src[1:3]
            q = info.get("tokenAmount") or {}
            raw = _valid_num(q.get("amount", info.get("amount")))
            if not raw or q.get("decimals", d) != d or info.get("mint", mint) != mint:
                continue
            # A fee, additional CPI, or unrelated net change is retained for
            # observation but cannot serve as independent quantity evidence.
            before_dst = pre[b][3] if b in pre else 0
            after_src = post[a][3] if a in post else 0
            consistent = (a in pre and b in post and src[3] - after_src == raw
                          and dst[3] - before_dst == raw
                          and (a not in post or post[a][:3] == src[:3])
                          and (b not in pre or pre[b][:3] == dst[:3]))
            evt = _event(ts, tx, idx, src[0], dst[0], units(raw, d), SOL_MINTS.get(mint, NA), mint,
                         decimals=d, verified=False, raw=str(raw),src_account=a,dst_account=b)
            tokens.append((evt, raw, pid, consistent, max(src[3], dst[3])))
            result.append(evt)
        result[start:]=sorted(result[start:],key=lambda e:e['idx'])
    metadata = _solana_mints(http, url, {e["token"] for e, *_ in tokens}|{e['token']for e in created}, block)
    for evt in created:
        m=metadata.get(evt['mint'])
        if not m or m[0] not in _SPL or evt['program'] not in (None,m[0]):
            continue
        evt.update(program=m[0],decimals=m[1],supply=units(m[2],m[1]),supply_raw=str(m[2]))
        if isinstance(m[3],str) and m[3].strip():
            evt['asset']=m[3][:96]
        if evt['balance_decimals']==m[1] and int(evt['raw'])<=m[2]:
            evt.update(verified=True,amount=units(evt['raw'],m[1]))
    for evt, raw, pid, valid, biggest in tokens:
        m = metadata.get(evt["token"])
        if m and m[0] == pid and m[1] == evt["decimals"]:
            evt["supply"] = units(m[2], m[1])
            evt["verified"] = bool(valid and 0 < raw <= biggest <= m[2])
            if evt["asset"] == NA and isinstance(m[3], str) and m[3].strip():
                evt["asset"] = m[3][:96]
    return result


_BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


@lru_cache(maxsize=8192)
def _tron_address(value):
    """TRON 20-byte ABI / 21-byte RPC hex -> Base58Check."""
    h = value.removeprefix("0x").lower()
    if len(h) == 64 and h[:24] == "0" * 24:
        h = h[24:]
    if len(h) == 40:
        h = "41" + h
    if len(h) != 42 or not h.startswith("41"):
        raise ValueError("TRON 주소 형식 오류")
    raw = bytes.fromhex(h)
    checksum = hashlib.sha256(hashlib.sha256(raw).digest()).digest()[:4]
    number = int.from_bytes(raw + checksum, "big")
    out = ""
    while number:
        number, digit = divmod(number, 58)
        out = _BASE58[digit] + out
    return out


def _tron_call(http, rpc, ct, selector, height):
    data = _rpc(http, rpc, "eth_call", [{"to": ct, "data": "0x" + selector},
                                       hex(height) if height is not None else "latest"])
    if not re.fullmatch("0x[0-9a-fA-F]{64}", data):
        raise ValueError("TRC-20 호출 반환값 오류")
    return int(data, 16)


def _tron(http, url, block, addresses):
    body = http.request(url + "/walletsolidity/getblockbynum", {"num": block}, timeout=25)
    header = body["block_header"]["raw_data"]
    if header["number"] != block or not body.get("blockID"):
        raise RuntimeError("TRON 블록 불일치")
    ts, events = header["timestamp"] // 1000, []
    transactions = {t["txID"]: t for t in body.get("transactions", [])}
    for tx, t in transactions.items():
        for idx, action in enumerate(t["raw_data"]["contract"]):
            if action["type"] != "TransferContract":
                continue
            if t["ret"][idx]["contractRet"] != "SUCCESS":
                continue
            val = action["parameter"]["value"]
            src, dst = _tron_address(val["owner_address"]), _tron_address(val["to_address"])
            if src != dst and (src in addresses or dst in addresses) and int(val["amount"]) > 0:
                events.append(_event(ts, tx, idx, src, dst, units(val["amount"], 6), "TRX"))
    rpc = os.getenv("TRON_JSONRPC_URL") or url + "/jsonrpc"
    archive = os.getenv("TRON_ARCHIVE_RPC_URL")
    logs = _rpc(http, rpc, "eth_getLogs", [{"fromBlock": hex(block), "toBlock": hex(block),
                                          "topics": ["0x" + _TRANSFER]}], timeout=20)
    if not isinstance(logs, list) or len(logs) >= 10000:
        raise RuntimeError("TRON 로그 범위 미확인")
    token_info = {}
    for log in logs:
        topics = log["topics"]
        if len(topics) != 3 or topics[0].lower() != "0x" + _TRANSFER or log.get("removed"):
            continue
        if not re.fullmatch("0x[0-9a-fA-F]{64}", log["data"]):
            continue
        if not all(re.fullmatch("0x0{24}[a-fA-F0-9]{40}", s) for s in topics[1:]):
            continue
        tx = log["transactionHash"].removeprefix("0x")
        if (_valid_num(log["blockNumber"]) != block or tx not in transactions
                or log["blockHash"].removeprefix("0x").lower() != body["blockID"].lower()):
            raise RuntimeError("TRON 영수증 블록 불일치")
        src, dst = (_tron_address(s) for s in topics[1:])
        amount = int(log["data"], 16)
        if (src not in addresses and dst not in addresses) or src == dst or not amount:
            continue
        ct = log["address"]
        if ct not in token_info:
            # The public node may not expose historical eth_call. Keep the log
            # and its raw units but never treat a latest-only balance as a delta.
            d = supply = None
            symbol = TRON_TOKENS.get(_tron_address(ct), NA)
            provider, at = (archive, block) if archive else (rpc, None)
            try:
                d = _tron_call(http, provider, ct, "313ce567", at)
                if d > 255:
                    d = None
                supply = _tron_call(http, provider, ct, "18160ddd", at)
                if symbol == NA:
                    symbol = abi_string(_rpc(http, rpc, "eth_call", [{"to": ct, "data": "0x95d89b41"}, "latest"]))
            except (ValueError, RuntimeError, KeyError, TypeError):
                pass
            token_info[ct] = d, supply, symbol
        d, supply, symbol = token_info[ct]
        event = _event(ts, tx, 1_000_000 + _valid_num(log["logIndex"]), src, dst,
                       units(amount, d) if d is not None else str(amount),
                       symbol if d is not None else NA, _tron_address(ct), verified=False, raw=str(amount))
        if d is None:
            event["invalid"] = "TRC-20 소수점 미확인. 수량은 원시 정수."
        if d is not None:
            event["decimals"] = d
            if supply is not None:
                event["supply"] = units(supply, d)
                if archive and 0 < amount <= supply:
                    try:
                        ok = []
                        for topic, delta in ((topics[1], -amount), (topics[2], amount)):
                            query = "70a08231" + topic[2:]
                            before = _tron_call(http, archive, ct, query, block - 1)
                            after = _tron_call(http, archive, ct, query, block)
                            ok.append(after - before == delta and after <= supply)
                        event["verified"] = all(ok)
                    except (ValueError, RuntimeError, KeyError, TypeError):
                        pass
                elif not archive:
                    event["invalid"] = "공개 노드는 최신 상태만 제공. 이 블록 양쪽 잔액 변동 미확인."
                    try:
                        query = "70a08231" + topics[2][2:]
                        event["latest_recipient_raw"] = str(_tron_call(http, rpc, ct, query, None))
                    except (ValueError, RuntimeError, KeyError, TypeError):
                        pass
        events.append(event)
    order = {tx: index for index, tx in enumerate(transactions)}
    return sorted(events, key=lambda e: (order[e["tx"]], e["idx"]))


def _xrp_payments(http, url, block, addresses):
    response = _xrp(http, url, "ledger", ledger_index=block, transactions=True, expand=True)
    ledger = response["ledger"]
    if (not response.get("validated") or _valid_num(ledger["ledger_index"]) != block
            or not isinstance(ledger["transactions"], list)):
        raise RuntimeError("XRP 미확정 또는 다른 원장")
    ts = int(ledger["close_time"]) + 946684800  # Ripple epoch -> Unix seconds
    events = []
    for record in ledger["transactions"]:
        e=xrp_event(record,ts,addresses)
        if e:
            events.append(e)
    return sorted(events, key=lambda e:e["idx"])


def _currency(code):
    if re.fullmatch("[a-fA-F0-9]{40}",code):
        raw=bytes.fromhex(code).rstrip(b"\0")
        if raw.isascii() and raw.isalnum():
            return raw.decode("ascii")
    return code


def _trust_change(meta,a,limit):
    # An existing line can also change flags, quality, or reduce its limit.
    for item in meta.get('AffectedNodes',[]):
        for kind,entry in item.items():
            if entry.get('LedgerEntryType')!='RippleState':
                continue
            fields=entry.get('NewFields') or entry.get('FinalFields') or {}
            for side,other in [('HighLimit','LowLimit'),('LowLimit','HighLimit')]:
                f=fields.get(side,{})
                if (f.get('issuer')!=a or f.get('currency')!=limit['currency']
                        or fields.get(other,{}).get('issuer')!=limit['issuer']):
                    continue
                if kind=='DeletedNode' or Decimal(f['value'])<=0:
                    return 'closed'
                if kind=='CreatedNode':
                    return 'new'
                prev=entry.get('PreviousFields',{}).get(side,f)
                old,new=Decimal(prev['value']),Decimal(f['value'])
                return 'new' if old==0 else 'increase' if new>old else 'decrease' if new<old else 'unchanged'
    return 'unknown'


def xrp_event(record,ts,addresses):
    """A validated ledger or account_tx row. The caller checks the validated flag."""
    tx=record.get("tx_json") or record.get("tx") or record
    typ=tx.get('TransactionType')
    if typ not in ('TrustSet','Payment'):
        return None
    a=tx['Account']
    b=tx.get('Destination') if typ=='Payment' else tx['LimitAmount']['issuer']
    if a==b or (a not in addresses and (typ!='Payment' or b not in addresses)):
        return None
    meta=record.get('meta') or record['metaData']
    if meta['TransactionResult']!='tesSUCCESS':
        return None
    txid=record.get('hash') or tx['hash']
    tag=tx.get('DestinationTag')
    if tag is not None and (type(tag)!=int or not 0<=tag<2**32):
        raise ValueError('DestinationTag outside uint32')
    actual=tx['LimitAmount'] if typ=='TrustSet' else meta.get('delivered_amount')
    if actual is None or actual=='unavailable':
        raise RuntimeError('XRP 실제 지급액 미확인')
    issuer=change=''
    if isinstance(actual,str):
        amount,asset,token,currency=units(_valid_num(actual),6),'XRP','','XRP'
    elif 'issuer' in actual:
        currency=actual['currency']
        if re.fullmatch('[0-9A-Fa-f]{40}',currency):
            currency=currency.upper()
        issuer=actual['issuer']
        asset=_currency(currency)
        token=issuer+':'+currency
        val=Decimal(actual['value'])
        if not val.is_finite() or val<0 or (not val and typ=='Payment'):
            raise ValueError('invalid XRP amount')
        amount=fmt(val)
        if typ=='TrustSet':
            change='closed' if val==0 else _trust_change(meta,a,actual)
    else:
        token,asset=actual['mpt_issuance_id'],'MPT_RAW'
        currency,amount=token,str(_valid_num(actual['value']))
    return dict(ts=int(ts),tx=txid,idx=int(meta['TransactionIndex']),src=a,dst=b,token=token,
                amount=amount,asset=asset,verified=False,xrpl=typ,issuer=issuer,currency=currency,
                destination_tag=tag,change=change)


def scan(chain, http, block: int, addresses: set[str]) -> list[dict]:
    """Return outgoing and incoming events touching an exact, case-sensitive address."""
    readers = {"solana": _solana, "tron": _tron, "xrp": _xrp_payments}
    if chain not in readers or type(block) is not int or block < 1:
        raise ValueError("전송 조회 체인·블록 확인 필요")
    return _try(chain, _SCANNERS[chain], lambda url: readers[chain](http, url, block, addresses))


def _profile(chain, http, url, address):
    if chain == "solana":
        cfg = {"commitment": "finalized", "limit": 51}
        rows = _rpc(http, url, "getSignaturesForAddress", [address, cfg])
        account = _rpc(http, url, "getAccountInfo", [address, {"encoding": "base64", "commitment": "finalized",
                                                              "dataSlice": {"offset": 0, "length": 0}}])["value"]
        if not isinstance(rows, list) or account is None:
            raise RuntimeError("Solana 계정 미확인")
        return len(rows), bool(account["executable"] or account["owner"] != _SYSTEM or account.get("space", 0))
    if chain == "tron":
        if not re.fullmatch("T[1-9A-HJ-NP-Za-km-z]{33}", address):
            raise ValueError("TRON 주소 형식 확인 필요")
        account = http.request(url + "/walletsolidity/getaccount", {"address": address, "visible": True})
        if account.get("address") != address:
            raise RuntimeError("TRON 계정 미확인")
        base = url + "/v1/accounts/" + address + "/transactions"
        tx_ids = set()
        for extra in ("", "/trc20"):
            page = http.request(base + extra + "?only_confirmed=true&limit=51")
            if not page.get("success") or not isinstance(page["data"], list):
                raise RuntimeError("TRON 활동 미확인")
            tx_ids.update(row["transaction_id" if extra else "txID"] for row in page["data"])
            if page.get("meta", {}).get("fingerprint") or len(tx_ids) >= 51:
                return 51, bool(account.get("code") or account.get("type") not in (None, 0, "Normal"))
        return min(51, len(tx_ids)), bool(account.get("code") or account.get("type") not in (None, 0, "Normal"))
    doc = _xrp(http, url, "account_tx", account=address, ledger_index_min=-1, ledger_index_max=-1,
               limit=51, forward=False)
    if doc.get("account") != address or not isinstance(doc.get("transactions"), list):
        raise RuntimeError("XRP 계정 이력 미확인")
    info = _xrp(http, url, "account_info", account=address, ledger_index="validated")
    data = info["account_data"]
    if not info.get("validated") or data.get("Account") != address:
        raise RuntimeError("XRP 계정 미확인")
    return (51 if doc.get("marker") else len(doc["transactions"])), bool(data.get("AMMID"))


def profile(chain, http, address) -> tuple[int, bool]:
    """Activity capped at 51 and an exclusion flag for contract/program-like accounts."""
    if chain not in _SCANNERS:
        raise ValueError("미지원 계정 유형")
    return _try(chain, _SCANNERS[chain], lambda url: _profile(chain, http, url, address))
