"""Exercise both tracks with real SQL transactions and deterministic RPC fixtures."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from monitor import db, engine, markets, verify


def address(n):
    return f"0x{n:040x}"


HOT, GAS, EVENT, RECOVERY, SOURCE, TOKEN = map(address, range(1, 7))


def word(n):
    return f"0x{n:064x}"


def text32(s):
    return "0x" + s.encode().hex().ljust(64, "0")


class EngineTest(unittest.TestCase):
    def setUp(self):
        # No credentials, local labels, clock-dependent upstream data or network access.
        for p in (patch.dict(os.environ, {}, clear=True), patch.object(markets, "labels", return_value={})):
            p.start()
            self.addCleanup(p.stop)
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.db"
        self.conn = db.connect(self.path)
        self.addCleanup(lambda: self.conn.close())
        with self.conn as conn:
            for role, a in (("hot", HOT), ("gas", GAS), ("event", EVENT), ("recovery", RECOVERY)):
                db.add(conn, "evm" if role == "event" else "eth", role, a, "fixture")
            db.put(conn, "feed:markets", [{"market": "KRW-" + s} for s in ["USDT", "WLD", "USDC"]])
            db.put(conn, "feed:wallet", [{"currency": "USDT"}])
            db.put(conn, "feed:networks", [{"net_type": "ETH", "network_name": "Ethereum"}])
            db.put(conn, "feed:alpha", [{"chainId": "1", "contractAddress": TOKEN}])
            db.put(conn, "feed:tick", [{"market": "KRW-USDT", "trade_price": 1400}])
        self.market = markets.Markets(self.conn)
        self.rules = engine.Engine(self.conn, "eth", self.market)
        self.height = self.tx = 0

    def native(self, src, dst, amount, ts, **fields):
        self.tx += 1
        return dict(dict(src=src, dst=dst, amount=str(amount), ts=ts, tx=word(self.tx),
                         idx=0, asset="ETH", nonce=0, code=False), **fields)

    def token(self, src, dst, amount, ts, symbol="LIT", **fields):
        e = self.native(src, dst, amount, ts, token=TOKEN, verified=True, asset=symbol)
        e.update(fields)
        return e

    def step(self, *events, ts=None):
        self.height += 1
        self.rules.process(events, self.height, ts if ts is not None else events[-1]["ts"],
                           block_hash=word(self.height))

    def alert(self, e):
        return self.conn.execute("SELECT * FROM alerts WHERE id=?", (self.rules.key(e),)).fetchone()

    def count(self, table):
        return self.conn.execute("SELECT count(*) FROM " + table).fetchone()[0]

    def restart(self):
        self.conn.close()
        self.conn = db.connect(self.path)
        self.market = markets.Markets(self.conn)
        self.rules = engine.Engine(self.conn, "eth", self.market)

    def test_lit_alpha_and_opg_dex_integer_pairs(self):
        for i, (symbol, test, bulk, total, grade) in enumerate([
            ("LIT", 10, 79990, "80000", "CRITICAL"),
            ("OPG", 100, 1199900, "1200000", "CRITICAL"),
            ("THIN", 100, 1199900, "1200000", "WATCH"),
        ]):
            with self.subTest(symbol=symbol):
                chain = ("eth", "base", "bsc")[i]
                self.rules = engine.Engine(self.conn, chain, self.market)
                token = TOKEN if i == 0 else address(20 + i)
                t = 1000 + 100 * i
                a = self.token(SOURCE, EVENT, test, t, symbol, token=token)
                b = self.token(SOURCE, EVENT, bulk, t + 1, symbol, token=token)
                http = Mock()
                def pair(contract):
                    return {"chainId": markets.DEX[chain], "baseToken": {"address": contract}, "priceUsd": "0.5",
                            "liquidity": {"usd": 11000}, "volume": {"h24": 2000}}
                # The same ticker under another contract never supplies a usable price.
                http.request.return_value = {"pairs": [pair(token if i == 1 else address(999))]}
                for e in [a, b]:
                    self.market.decorate(http, chain, e)
                    self.step(e)
                hit = self.alert(b)
                self.assertEqual(hit["chain"], chain)
                self.assertEqual(hit["alpha"], "등록" if i == 0 else "미등록")
                self.assertEqual(hit["grade"], grade)
                self.assertEqual(hit["track"], "T1")
                self.assertEqual(json.loads(hit["detail"])["sum"], total)
                self.assertEqual(json.loads(hit["detail"])["test_tx"], a["tx"])
                if i != 1:
                    self.assertNotIn("krw", b)
                else:
                    self.assertEqual(hit["krw"], "839930000.00")

    def test_pair_rejects_unrelated_sender_then_allows_declared_cluster(self):
        other = address(31)
        first = self.token(SOURCE, EVENT, "10", 100)
        second = self.token(other, EVENT, "79990", 200, alpha="등록")
        self.step(first, second)
        self.assertNotIn("sum", second)
        self.market.custom["clusters"] = {SOURCE: "declared", other: "declared"}
        third = self.token(other, EVENT, "79990", 300, alpha="등록")
        self.step(third)
        self.assertEqual(self.alert(third)["grade"], "CRITICAL")
        self.assertEqual(third["sum"], "80000")
        self.assertFalse(engine.neat(10, "79990.0000000000000001"))

    def test_gas_sweep_boundaries_and_existing_markets(self):
        for i, (symbol, seconds, grade) in enumerate([
            ("ALT", 10, "CRITICAL"), ("ALT", 300, "CRITICAL"),
            ("ALT", 9, "WATCH"), ("ALT", 301, "WATCH"),
            ("USDT", 40, "IGNORED"), ("USDC", 50, "IGNORED"), ("WLD", 60, "IGNORED"),
        ]):
            with self.subTest(symbol=symbol, seconds=seconds):
                wallet, ts = address(i + 40), 1000 + 400 * i
                gas = self.native(GAS, wallet, "0.000055", ts)
                sweep = self.token(wallet, HOT, 50000, ts + seconds, symbol)
                self.step(gas)
                self.step(sweep)
                hit = self.alert(sweep)
                self.assertEqual((hit["track"], hit["grade"]), ("T1", grade))
                if grade == "CRITICAL":
                    self.assertIn(f"{seconds}초", hit["reason"])

    def test_refund_requires_exact_recipient_amount_and_recovery(self):
        for i, (amount, to, residual, matched) in enumerate([
            ("250", SOURCE, ".119", True),
            ("249", SOURCE, ".119", False),
            ("250", address(88), ".119", False),
            ("250", SOURCE, ".005", False),
        ]):
            with self.subTest(amount=amount, to=to, residual=residual):
                wallet, t = address(50 + i), 2000 * (i + 1)
                db.add(self.conn, "eth", "deposit", wallet, "fixture")
                self.rules = engine.Engine(self.conn, "eth", self.market)
                inc = self.token(SOURCE, wallet, "250", t)
                funding = self.native(HOT, wallet, ".12", t + 10)
                returned = self.token(wallet, to, amount, t + 70)
                recovery = self.native(wallet, RECOVERY, residual, t + 90)
                self.step(inc, funding, returned)
                self.assertIsNone(self.alert(returned))
                self.assertEqual(self.count("pending"), 1)
                self.step(recovery)
                self.restart()
                self.step(ts=t + 1000)
                self.assertEqual(self.count("pending"), 0)
                if matched:
                    self.assertEqual(self.alert(recovery)["grade"], "IGNORED")
                    self.assertEqual(self.alert(inc)["grade"], "IGNORED")
                    self.assertIsNone(self.alert(returned))
                    self.assertNotIn("relay", self.rules.roles(wallet))
                else:
                    self.assertIsNone(self.alert(recovery))
                    self.assertNotEqual(self.alert(returned)["grade"], "IGNORED")

    def test_transfer_proof_and_symbol_spoof(self):
        for i, (symbol, after, supply, valid, grade) in enumerate([
            ("LIT", 20, 1000, True, "WATCH"),
            ("PVC", 0, 1000, False, "IGNORED"),
            ("TENEO", 20, 1, False, "IGNORED"),
            ("ЕТĤ", 20, 1000, True, "IGNORED"),
            ("Е·ΤН·", 20, 1000, True, "IGNORED"),
        ]):
            with self.subTest(symbol=symbol):
                t = address(i + 60)
                e = self.token(SOURCE, EVENT, "20", 100 + i, symbol, token=t, raw=20)
                fake = Mock()
                fake.batch.return_value = [text32(symbol), text32("fixture"), word(0), word(supply),
                                           word(20), word(0), word(0), word(after)]
                verify.prove(fake, e, 300, {(t, SOURCE): -20, (t, EVENT): 20})
                self.assertEqual(e["verified"], valid)
                ops = fake.batch.call_args.args[0]
                self.assertEqual([call[1][1] for call in ops[-4:]], [hex(299), hex(300)] * 2)
                self.assertTrue(all(call[1][0]["to"] == t for call in ops))
                self.step(e)
                self.assertEqual(self.alert(e)["grade"], grade)

    def test_relay_depth_six_and_restart_after_days(self):
        nodes = [HOT] + [address(n) for n in range(70, 77)]
        for i in range(1, 8):
            if i == 4:
                self.restart()
            self.step(self.native(nodes[i-1], nodes[i], 101 - i, i * 86400))
        self.assertEqual(self.count("paths"), 6)
        self.assertEqual(self.rules.w[nodes[6]]["relay"]["hop"], 6)
        self.assertNotIn("relay", self.rules.roles(nodes[7]))
        terminal = self.token(SOURCE, nodes[6], 500, 8 * 86400)
        self.step(terminal)
        self.assertEqual((self.alert(terminal)["track"], self.alert(terminal)["hop"]), ("T2", 6))
        self.assertIn(nodes[1], self.alert(terminal)["path"])

    def test_two_destination_split_and_first_hop_pruning(self):
        for i, flags in enumerate([dict(nonce=200), dict(noisy=True), dict(code=True),
                                   dict(nonce=None), dict(router=True)]):
            event = self.native(HOT, address(81+i), 10, i+100, **flags)
            self.step(event)
            self.assertNotIn("relay", self.rules.roles(event["dst"]))
            self.assertEqual(self.alert(event)["grade"], "IGNORED")
        r, x, y = map(address, (90, 91, 92))
        self.step(self.native(HOT, r, "10", 200))
        self.step(self.native(r, x, "3", 201))
        self.assertNotIn("relay", self.rules.roles(x))
        self.step(self.native(r, y, "5", 202))
        for a in (x, y):
            self.assertEqual(self.rules.w[a]["relay"]["hop"], 2)
        self.assertFalse(engine.relay_ok("10", ["3", "4.9999"], 1))
        self.assertFalse(engine.relay_ok("10", ["4", "6.01"], 1))
        self.assertFalse(engine.relay_ok("10", ["3", "3", "3"], 1))

    def test_restart_replay_and_checkpoint_gap(self):
        # Queue locally but never flush. No live provider or notification call.
        x = self.token(SOURCE, EVENT, 10, 100)
        with patch("monitor.notify.channels", return_value=("telegram",)):
            self.step(x)
            self.restart()
            self.rules.process([x], 1, 100)
            self.rules.process([x], 2, 101)
            with self.assertRaises(ValueError):
                self.rules.process([], 4, 103)
        for table in ("alerts", "paths", "delivery"):
            self.assertEqual(self.count(table), 1)
        self.assertEqual(self.conn.execute("SELECT cursor FROM chains WHERE chain='eth'").fetchone()[0], 2)
        self.assertEqual(self.count("blocks"), 2)

    def test_rollback_then_restart_reprocesses_entire_block(self):
        gas = self.native(GAS, EVENT, ".000055", 100)
        sweep = self.token(EVENT, HOT, 1000, 150)
        with patch("monitor.notify.queue", side_effect=RuntimeError("interrupted")):
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                self.rules.process([gas, sweep], 1, 150)
        for table in ("alerts", "paths", "delivery", "chains", "blocks"):
            self.assertEqual(self.count(table), 0)
        self.restart()
        self.step(gas, sweep)
        self.assertEqual(self.alert(sweep)["grade"], "CRITICAL")
        self.assertEqual(self.count("paths"), 2)

    def test_transfer_split_and_collection_follow_tokens_after_restart(self):
        a, b, c, d = map(address, range(110, 114))
        self.step(self.native(HOT, a, "1.5", 100))
        self.step(self.token(SOURCE, a, 1000, 200))
        self.restart()
        tx1 = self.token(a, b, 400, 300)
        tx2 = self.token(a, c, 600, 310)
        self.step(tx1, tx2)
        self.assertEqual(json.loads(self.alert(tx2)["detail"])["fanout"], 2)
        self.restart()
        tx3 = self.token(b, d, 400, 400)
        tx4 = self.token(c, d, 600, 450)
        self.step(tx3, tx4)
        self.assertEqual(json.loads(self.alert(tx4)["detail"])["fanin"], 2)
        self.assertEqual((self.alert(tx4)["track"], self.alert(tx4)["hop"]), ("T2", 3))
        self.assertIn((d, TOKEN), self.rules.tokens)

    def test_no_net_change_or_missing_decimals_cannot_prove_a_transfer(self):
        for i, missing_decimals in enumerate((False, True)):
            token = address(120 + i)
            e = self.token(SOURCE, EVENT, "미확인", 100+i, raw=20, token=token)
            fake = Mock()
            fake.batch.return_value = [text32("LIT"), text32("fixture"),
                                       None if missing_decimals else word(0), word(1000),
                                       word(20), word(20), word(0), word(0)]
            verify.prove(fake, e, 300, {(token, SOURCE): 0, (token, EVENT): 0})
            self.assertFalse(e["verified"])
            self.step(e)
            self.assertEqual(self.alert(e)["grade"], "IGNORED")
        self.assertEqual(self.count("paths"), 0)

    def test_bridge_routes_only_after_relay_and_keeps_unknown_support(self):
        r, bridge = address(100), address(101)
        self.step(self.native(HOT, r, 10, 200))
        for i, (src, canonical, supported, grade) in enumerate([
            (HOT, True, False, None), (r, True, False, "CRITICAL"),
            (r, False, False, "HIGH"), (r, True, True, "WATCH"),
            (r, False, None, "WATCH"),
        ]):
            with self.subTest(canonical=canonical, supported=supported, src=src):
                d = dict(canonical=canonical, supported=supported, asset="ETH", amount="0.5",
                         name="Fixture", destination="Other", recipient=EVENT, evidence="fixture")
                e = self.native(src, bridge, ".5", 201+i, bridge=d)
                self.step(e)
                if grade is None:
                    self.assertIsNone(self.alert(e))
                    continue
                hit = self.alert(e)
                self.assertEqual((hit["track"], hit["grade"]), ("T2", grade))
                self.assertIn(EVENT, hit["path"])
                record = self.conn.execute("SELECT * FROM bridges WHERE tx=?", (e["tx"],)).fetchone()
                self.assertEqual((record["recipient"], record["supported"]), (EVENT, supported))
        self.assertEqual(self.count("bridges"), 4)

    def test_sixth_native_relay_cannot_create_a_seventh_token_hop(self):
        # No previous token path. The native relay depth is the only available bound.
        nodes = [HOT] + [address(i) for i in range(130, 137)]
        for i in range(1, 7):
            self.step(self.native(nodes[i - 1], nodes[i], 10, 100 + i))
        self.restart()
        self.assertEqual(self.rules.w[nodes[6]]["relay"]["hop"], 6)
        self.assertNotIn((nodes[6], TOKEN), self.rules.tokens)
        invalid = self.token(nodes[6], nodes[7], 100, 150)
        self.step(invalid)
        self.assertIsNone(self.alert(invalid))
        self.assertEqual(self.count("paths"), 6)
        self.assertNotIn((nodes[7], TOKEN), self.rules.tokens)
        self.assertEqual(self.count("watched_tokens"), 0)
        valid = self.token(SOURCE, nodes[6], 100, 180)
        self.step(valid)
        self.assertEqual(self.alert(valid)["hop"], 6)

    def test_dust_wins_over_gas_sweep_without_silencing_a_real_sweep(self):
        gas = self.native(GAS, EVENT, ".000055", 100)
        dust = self.token(EVENT, HOT, ".0001", 140, dust=True, alpha="등록")
        genuine = self.token(EVENT, HOT, 400, 160, token=address(140))
        with patch("monitor.notify.channels", return_value=("telegram",)):
            self.step(gas, dust)
            self.assertEqual(self.alert(dust)["grade"], "IGNORED")
            self.assertEqual(self.count("delivery"), 0)
            self.step(genuine)
            self.assertEqual(self.alert(genuine)["grade"], "CRITICAL")
            self.assertEqual(self.count("delivery"), 1)

    def test_refund_removes_pending_outbox_entries_and_preserves_sent_history(self):
        incoming = self.token(SOURCE, EVENT, 100, 100, alpha="등록", usd="5000")
        funding = self.native(HOT, EVENT, ".12", 110)
        returned = self.token(EVENT, SOURCE, 100, 160)
        recovery = self.native(EVENT, RECOVERY, ".115", 190)
        with patch("monitor.notify.channels", return_value=("telegram", "discord")):
            self.step(incoming)
            self.assertEqual(self.count("delivery"), 2)
            # This records a historical send in the fixture only. No notification is sent.
            with self.conn:
                self.conn.execute("UPDATE delivery SET status='sent' WHERE channel='telegram'")
            self.step(funding, returned)
            self.assertEqual(self.count("pending"), 1)
            self.restart()
            self.step(recovery)
        self.assertEqual(self.alert(incoming)["grade"], "IGNORED")
        self.assertEqual(self.count("pending"), 0)
        self.assertIsNone(self.alert(returned))
        rows = self.conn.execute("SELECT channel,status FROM delivery").fetchall()
        self.assertEqual([tuple(row) for row in rows], [("telegram", "sent")])

    def test_rollback_restores_in_memory_graph_without_engine_restart(self):
        saved, temporary = address(150), address(151)
        self.step(self.native(HOT, saved, 10, 100), self.token(SOURCE, saved, 200, 110))
        funding = self.native(HOT, temporary, 10, 120)
        transfer = self.token(SOURCE, temporary, 100, 130)
        with patch("monitor.notify.queue", side_effect=RuntimeError("interrupted")):
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                self.rules.process([funding, transfer], 2, 130)
        self.assertNotIn("relay", self.rules.roles(temporary))
        self.assertNotIn((temporary, TOKEN), self.rules.tokens)
        self.assertIn("relay", self.rules.roles(saved))
        self.assertIn((saved, TOKEN), self.rules.tokens)
        self.assertEqual(self.count("watched_tokens"), 1)
        self.step(funding, transfer)
        self.assertIn((temporary, TOKEN), self.rules.tokens)
        self.assertEqual(self.count("watched_tokens"), 2)

    def test_third_split_prunes_only_children_of_the_invalid_relay(self):
        r, x, y, independent = map(address, range(160, 164))
        self.step(self.native(HOT, independent, 3, 95), self.native(HOT, r, 10, 100))
        self.step(self.native(r, x, 8, 120), self.native(r, y, ".5", 130))
        for child in (x, y):
            self.assertEqual(self.rules.w[child]["relay"]["hop"], 2)
        self.step(self.token(SOURCE, x, 100, 135))
        self.assertIn((x, TOKEN), self.rules.tokens)
        self.step(self.native(r, independent, ".5", 140))
        for child in (r, x, y):
            self.assertNotIn("relay", self.rules.roles(child))
        self.assertNotIn((x, TOKEN), self.rules.tokens)
        self.restart()
        self.assertEqual(self.rules.w[independent]["relay"]["hop"], 1)
        self.assertFalse(any("relay" in self.rules.roles(a) for a in (r, x, y)))
        self.assertEqual(self.count("watched_tokens"), 0)
