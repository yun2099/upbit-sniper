"""Offline fixtures. No endpoint configuration, local state or real API keys."""
import os
import unittest
from unittest.mock import patch

from monitor import other
from monitor.chains import EVM, EXTRA_SEEDS, OTHER


class HTTP:
    def __init__(self, respond):
        self.respond = respond
        self.calls = []

    def request(self, url, body=None, **kw):
        self.calls.append((url, body))
        return self.respond(url, body)


def fixed(result):
    return HTTP(lambda url, body: result)


class Isolated(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)


class Registry(Isolated):
    def test_coverage(self):
        codes = [e["net"] for e in EVM.values()] + list(OTHER.values())
        self.assertEqual(len(codes), 118)
        self.assertEqual(len(set(codes)), 118)
        self.assertEqual(len({e["id"] for e in EVM.values()}), 49)
        self.assertTrue(all(e["urls"] and e["confirm"] >= 0 and e["interval"] > 0 for e in EVM.values()))
        groups = [set(other._REST), set(other._RPCS), set(other._SCANNERS), set(other._GRAPHQL), other.STATUS_ONLY]
        self.assertEqual(set.union(*groups), set(OTHER))
        self.assertEqual(sum(map(len, groups)), 69)
        self.assertFalse(set(EVM) & set(OTHER))
        for chain, role, address, label in EXTRA_SEEDS:
            self.assertIn(chain, set(EVM) | set(OTHER) | {"evm"})
            self.assertIn(role, {"hot", "gas", "cold", "bithumb_event", "bithumb_funder", "observe", "collector"})
            if chain=="evm":
                self.assertIn(role, {"bithumb_event", "bithumb_funder"})
            self.assertTrue(address and label)

    def test_height_units(self):
        for chain, response, count in (
            ("btc", "123", 123),
            ("ada", [{"block_height": 123}], 123),
            ("aptos", {"ledger_version": 10002, "block_height": "123"}, 123),
            ("dotassethub", {"result": {"number": "0x7b"}}, 123),
            ("neo", {"result": 124}, 123),
            ("sui", {"data": {"checkpoint": {"sequenceNumber": "123"}}}, 123),
            ("mina", {"data": {"bestChain": [{"protocolState": {"consensusState": {"blockHeight": "123"}}}]}}, 123),
            ("solana", {"result": 123}, 123),
            ("tron", {"block_header": {"raw_data": {"number": 123}}}, 123),
            ("xrp", {"result": {"ledger_index": 123, "validated": True}}, 123),
        ):
            with self.subTest(chain=chain):
                self.assertEqual(other.height(chain, fixed(response)), count)

    def test_quarkchain_only_shard_zero(self):
        def reply(url, body):
            return {"result": hex(100001) if body["method"] == "eth_chainId" else "0x7b"}
        self.assertEqual(other.height("qkc", HTTP(reply)), 123)
        with self.assertRaises(RuntimeError):
            other.height("qkc", fixed({"result": hex(100002)}))

    def test_unknown_is_never_zero(self):
        for chain, response in (
            ("xrp", {"result": {"ledger_index": 123, "validated": False}}),
            ("btc", False), ("btc", "0"), ("btc", "<html>blocked</html>"), ("luk", 123)
        ):
            with self.subTest(chain=chain), self.assertRaises(RuntimeError):
                other.height(chain, fixed(response))
        os.environ["LUK_RPC_URL"] = "https://sample.invalid/height"
        self.assertEqual(other.height("luk", fixed("123")), 123)
        with self.assertRaises(ValueError):
            other.scan("btc", fixed(123), 10, {"a"})

    def test_helius_precedence_fallback_and_redaction(self):
        key = "fake-key+value"
        os.environ["HELIUS_API_KEY"] = key

        def reply(url, body):
            if "helius" in url:
                raise RuntimeError("HTTP 429 " + url)
            return {"result": 123}
        client = HTTP(reply)
        self.assertEqual(other.height("solana", client), 123)
        self.assertIn("fake-key%2Bvalue", client.calls[0][0])
        self.assertNotIn("fake-key", client.calls[1][0])
        with self.assertRaises(RuntimeError) as error:
            other.height("solana", HTTP(lambda url, body: reply("helius" + url, body)))
        self.assertNotIn("fake-key", str(error.exception))
        self.assertIn("HTTP 429", str(error.exception))


class Solana(Isolated):
    def setUp(self):
        super().setUp()
        self.pid = "TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA"
        self.mint = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"

        def balance(i, amount):
            return {"accountIndex": i, "owner": ["Alice", "Bob"][i], "mint": self.mint,
                    "uiTokenAmount": {"amount": str(amount), "decimals": 6}}
        self.instr = {"programId": self.pid, "parsed": {"type": "transferChecked", "info": {
            "source": "ATA0", "destination": "ATA1", "authority": "delegate", "mint": self.mint,
            "tokenAmount": {"amount": "1000001", "decimals": 6}}}}
        native = {"programId": other._SYSTEM, "parsed": {"type": "transfer", "info": {
            "source": "sender", "destination": "Bob", "lamports": 20000}}}
        self.meta = {"err": None, "preTokenBalances": [balance(0, 2000001)],
                     "postTokenBalances": [balance(0, 1000000), balance(1, 1000001)],
                     "innerInstructions": [{"index": 0, "instructions": [self.instr]}]}
        tx = {"signatures": ["signature"], "message": {
            "accountKeys": [{"pubkey": "ATA0"}, {"pubkey": "ATA1"}, "Bob", "sender"],
            "instructions": [native]}}
        self.block = {"blockhash": "hash", "blockTime": 123, "transactions": [{"meta": self.meta, "transaction": tx}]}
        self.mint_data = {"decimals": 6, "supply": "10000001", "isInitialized": True}
        self.account = {"owner": self.pid, "data": {"parsed": {"type": "mint", "info": self.mint_data}}}
        self.info = {"context": {"slot": 99}, "value": [self.account]}

    def scan(self, target="Bob"):
        def reply(url, body):
            if body["method"] == "getBlock":
                self.assertEqual(body["params"][1]["commitment"], "finalized")
                return {"result": self.block}
            self.assertEqual(body["method"], "getMultipleAccounts")
            self.assertEqual(body["params"][1]["minContextSlot"], 99)
            return {"result": self.info}
        return other.scan("solana", HTTP(reply), 99, {target})

    def test_native_and_inner_token_owner(self):
        native, token = self.scan()
        self.assertEqual((native["idx"], native["amount"], native["token"]), (0, "0.00002", ""))
        self.assertEqual((token["idx"], token["src"], token["dst"]), (1, "Alice", "Bob"))
        self.assertEqual((token["asset"], token["token"], token["amount"]), ("USDC", self.mint, "1.000001"))
        self.assertTrue(token["verified"])
        self.assertEqual(token["supply"], "10.000001")
        self.assertEqual(self.scan("Alice"), [token])
        self.assertEqual(self.scan("delegate"), [])
        self.assertEqual(self.scan("bob"), [])

    def test_spoof_program_and_failed_transaction(self):
        self.instr["programId"] = "spoof"
        self.assertEqual(len(self.scan()), 1)
        self.meta["err"] = {"InstructionError": 1}
        self.assertEqual(self.scan(), [])

    def test_delta_supply_stale_and_missing_state(self):
        self.info["context"]["slot"] = 98
        self.assertFalse(self.scan()[1]["verified"])
        self.info["context"]["slot"] = 99
        self.mint_data["supply"] = "1"
        self.assertFalse(self.scan()[1]["verified"])
        self.mint_data["supply"] = "10000001"
        self.meta["postTokenBalances"][1]["uiTokenAmount"]["amount"] = "1"
        self.assertFalse(self.scan()[1]["verified"])
        self.info["value"] = [None]
        self.assertFalse(self.scan()[1]["verified"])

    def test_token_2022_new_mint(self):
        self.account["owner"] = self.instr["programId"] = "TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb"
        for b in self.meta["preTokenBalances"] + self.meta["postTokenBalances"]:
            b["mint"] = "other"
        self.instr["parsed"]["info"]["mint"] = "other"
        self.assertEqual(self.scan()[1]["asset"], other.NA)
        self.mint_data["extensions"] = [{"extension": "tokenMetadata", "state": {"mint": "other", "symbol": "ABC"}}]
        event = self.scan()[1]
        self.assertEqual(event["asset"], "ABC")
        self.assertTrue(event["verified"])

    def test_pruned_slot_needs_finalized_parent_link(self):
        parent = 98

        def reply(url, body):
            if body["method"] == "getBlocks":
                return {"result": [98, 100]}
            if body["params"][0] == 99:
                raise RuntimeError("RPC -32007")
            return {"result": {"parentSlot": parent}}
        self.assertEqual(other.scan("solana", HTTP(reply), 99, set()), [])
        parent = 99
        with self.assertRaises(RuntimeError):
            other.scan("solana", HTTP(reply), 99, set())
        with self.assertRaises(RuntimeError):
            other.scan("solana", fixed({"result": None}), 99, set())

    def test_programs_and_absent_accounts(self):
        value = {"owner": other._SYSTEM, "executable": False, "space": 0}
        client = HTTP(lambda url, b: {"result": [{"signature": "tx"}] if b["method"] == "getSignaturesForAddress"
                                     else {"value": value}})
        self.assertEqual(other.profile("solana", client, "Bob"), (1, False))
        self.assertEqual(client.calls[0][1]["params"][1]["limit"], 51)
        value["owner"] = "Stake"
        self.assertEqual(other.profile("solana", client, "Bob"), (1, True))
        value = None
        with self.assertRaises(RuntimeError):
            other.profile("solana", client, "Bob")


class Tron(Isolated):
    def setUp(self):
        super().setUp()
        self.contract = "0xa614f803b6fd780986a42c78ec9c7f77e6ded13c"
        self.src, self.dst = "11" * 20, "22" * 20
        self.address = other._tron_address(self.src)
        self.log = {"transactionHash": "0xtx", "blockNumber": "0x63", "blockHash": "0xhash",
                    "address": self.contract, "topics": ["0x" + other._TRANSFER,
                    "0x" + self.src.zfill(64), "0x" + self.dst.zfill(64)],
                    "data": "0x" + format(1500000, "064x"), "logIndex": "0x7"}
        self.contract_tx = {"txID": "tx", "raw_data": {"contract": [{"type": "TriggerSmartContract"}]}}
        value = {"owner_address": "41" + self.src, "to_address": "41" + self.dst, "amount": 1000}
        action = {"type": "TransferContract", "parameter": {"value": value}}
        self.native = {"txID": "gas", "ret": [{"contractRet": "SUCCESS"}],
                       "raw_data": {"contract": [action]}}
        self.body = {"block_header": {"raw_data": {"timestamp": 1000000, "number": 99}},
                     "blockID": "hash", "transactions": [self.native, self.contract_tx]}
        self.credited = 1500000

    def reply(self, url, body):
        if url.endswith("getblockbynum"):
            return self.body
        if body["method"] == "eth_getLogs":
            return {"result": [self.log]}
        call, tag = body["params"]
        selector = call["data"]
        if selector.startswith("0x70a08231"):
            if selector.endswith(self.src):
                n = 1500000 if tag == "0x62" else 0
            else:
                n = 0 if tag == "0x62" else self.credited
        else:
            n = {"0x313ce567": 6, "0x18160ddd": 100000000}[selector]
        return {"result": "0x" + format(n, "064x")}

    def scan(self):
        return other.scan("tron", HTTP(self.reply), 99, {self.address})

    def test_latest_only_is_not_verification(self):
        native, token = self.scan()
        self.assertEqual((native["amount"], native["asset"], native["ts"]), ("0.001", "TRX", 1000))
        self.assertEqual((token["token"], token["asset"]), ("TR7NHqjeKQxGTCi8q8ZY4pL8otSzgjLj6t", "USDT"))
        self.assertEqual((token["amount"], token["supply"], token["latest_recipient_raw"]), ("1.5", "100", "1500000"))
        self.assertFalse(token["verified"])

    def test_archive_delta_required(self):
        os.environ["TRON_ARCHIVE_RPC_URL"] = "https://archive.invalid"
        self.assertTrue(self.scan()[1]["verified"])
        self.credited -= 1
        self.assertFalse(self.scan()[1]["verified"])

    def test_failed_native_and_wrong_receipt(self):
        self.native["ret"][0]["contractRet"] = "REVERT"
        self.assertEqual(len(self.scan()), 1)
        self.log["blockHash"] = "0xother"
        with self.assertRaises(RuntimeError):
            self.scan()
        self.log["removed"] = True
        self.assertEqual(self.scan(), [])

    def test_profile_dedupe_and_pagination(self):
        page = {"success": True, "data": [{"transaction_id": "tx"}, {"transaction_id": "next"}]}

        def reply(url, body):
            if body:
                return {"address": self.address}
            return page if "/trc20" in url else {"success": True, "data": [{"txID": "tx"}]}
        self.assertEqual(other.profile("tron", HTTP(reply), self.address), (2, False))
        page["meta"] = {"fingerprint": "next"}
        self.assertEqual(other.profile("tron", HTTP(reply), self.address), (51, False))


class XRP(Isolated):
    def setUp(self):
        super().setUp()
        self.meta = {"TransactionResult": "tesSUCCESS", "TransactionIndex": 5, "delivered_amount": "1000001"}
        tx = {"TransactionType": "Payment", "Account": "rA", "Destination": "rB", "DeliverMax": "9999999999"}
        self.doc = {"result": {"validated": True, "ledger": {"close_time": 2, "ledger_index": 99,
                          "transactions": [{"hash": "tx", "tx_json": tx, "meta": self.meta}]}}}

    def test_partial_payment_uses_delivered_amount(self):
        e, = other.scan("xrp", fixed(self.doc), 99, {"rB"})
        self.assertEqual((e["amount"], e["ts"], e["token"]), ("1.000001", 946684802, ""))
        self.meta["delivered_amount"] = "unavailable"
        with self.assertRaises(RuntimeError):
            other.scan("xrp", fixed(self.doc), 99, {"rB"})

    def test_issued_currency_is_bound_to_issuer(self):
        code = "524C555344".ljust(40, "0")
        self.meta["delivered_amount"] = {"currency": code, "issuer": "issuer", "value": "1.25E2"}
        e, = other.scan("xrp", fixed(self.doc), 99, {"rA"})
        self.assertEqual((e["amount"], e["asset"], e["token"]), ("125", "RLUSD", "issuer:" + code))
        self.assertFalse(e["verified"])
        self.doc["result"]["validated"] = False
        with self.assertRaises(RuntimeError):
            other.scan("xrp", fixed(self.doc), 99, {"rA"})

    def test_profile_amm(self):
        def reply(url, body):
            if body["method"] == "account_info":
                return {"result": {"validated": True, "account_data": {"Account": "rA", "AMMID": "pool"}}}
            return {"result": {"account": "rA", "transactions": [{}, {}]}}
        self.assertEqual(other.profile("xrp", HTTP(reply), "rA"), (2, True))


if __name__ == "__main__":
    unittest.main()
