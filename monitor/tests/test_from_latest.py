"""Exercise the real checkpoint writer against isolated SQLite databases and fixed heads."""
from concurrent.futures import Future
from contextlib import redirect_stderr
import io
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from monitor import __main__ as cli, db, runner


class LatestTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {'ETH_CONFIRM':'2'}, clear=True))
        self.root=Path(self.enterContext(TemporaryDirectory()))
        self.path=self.root/'state.db'
        self.conn=db.connect(self.path)
        self.addCleanup(self.conn.close)
        self.m=SimpleNamespace(ready=True,custom={},networks={})
        with self.conn:
            self.conn.executemany('INSERT INTO chains(chain,cursor) VALUES(?,?)',
                                  [('eth',10),('solana',20),('xrp',30)])
        self.scans=[]

    def state(self,chain='eth'):
        return self.conn.execute('SELECT cursor,details FROM chains WHERE chain=?',(chain,)).fetchone()

    def blocks(self,client,eng,start,end):
        before=eng.db.execute('SELECT cursor FROM chains WHERE chain=?',(eng.c,)).fetchone()[0]
        self.scans.append((eng.c,start,end,before))
        for n in range(start,end+1):
            eng.process([],n,1000+n)

    def scan(self,head=100,initial=3,batch=4,**kwargs):
        with patch.object(runner,'RPC') as rpc, patch.object(runner,'evm_range',self.blocks):
            rpc.return_value.call.return_value=hex(head)
            return runner.scan_chain(self.path,'eth',self.m,initial,batch,aux=False,**kwargs)

    def test_default_continues_without_skipping(self):
        self.assertEqual(self.scan()[1],'partial')
        self.assertEqual(self.scans,[('eth',11,14,10)])
        self.assertEqual(self.state()['cursor'],14)
        self.assertNotIn('미조사',self.state()['details'])

    def test_jump_uses_confirmed_tip_and_records_exact_gap(self):
        self.assertEqual(self.scan(from_latest=True,batch=2)[1],'partial')
        self.assertEqual(self.scans,[('eth',96,97,95)])
        self.assertIn('재시작 미조사 11~95 (85블록)',self.state()['details'])
        self.assertEqual(self.state('solana')['cursor'],20)
        self.assertEqual(self.scan()[1],'ok')
        self.assertEqual(self.scans[-1],('eth',98,98,97))
        self.assertEqual(self.state()['cursor'],98)
        self.assertIn('11~95',self.state()['details'])
        self.assertEqual([r[0] for r in self.conn.execute('SELECT n FROM blocks ORDER BY n')],[96,97,98])

    def test_never_rewinds_or_rescans_an_up_to_date_chain(self):
        self.assertEqual(self.scan(head=14,initial=20,from_latest=True)[1],'ok')
        self.assertEqual(self.scan(head=14,from_latest=True)[1],'ok')
        self.assertEqual(self.scans,[('eth',11,12,10)])
        self.assertEqual(self.state()['cursor'],12)
        self.assertNotIn('미조사',self.state()['details'])

    def test_stale_node_or_unready_markets_cannot_jump(self):
        self.assertEqual(self.scan(head=11,from_latest=True)[1],'error')
        self.m.ready=False
        self.assertEqual(self.scan(from_latest=True)[1],'error')
        self.assertEqual(self.state()['cursor'],10)
        self.assertFalse(self.scans)
        self.assertIsNone(db.get(self.conn,'restart_gap:eth'))

    def test_cold_start_preserves_failed_initial_range_unless_opted_in(self):
        with self.conn:
            self.conn.execute("UPDATE chains SET cursor=NULL WHERE chain='eth'")
            db.put(self.conn,'start:eth',7)
        self.assertEqual(self.scan(from_latest=True)[1],'ok')
        self.assertEqual(self.scans,[('eth',96,98,95)])
        self.assertIn('7~95',self.state()['details'])

    def test_error_after_jump_retries_the_unprocessed_block(self):
        with patch.object(self,'blocks',side_effect=RuntimeError('incomplete block')):
            self.assertEqual(self.scan(from_latest=True)[1],'error')
        self.assertEqual(self.state()['cursor'],95)
        self.assertIn('11~95',self.state()['details'])
        self.assertEqual(self.scan(head=110)[1],'partial')
        self.assertEqual(self.scans,[('eth',96,99,95)])

    def command(self,*args):
        with patch.object(cli,'ROOT',self.root), patch.object(cli,'load_env'), patch.object(cli.os,'umask'), \
             patch.object(db,'bootstrap'), patch.object(sys,'argv',['monitor',*args]), patch('builtins.print'):
            return cli.main()

    def test_cli_rejects_other_modes_before_opening_database(self):
        for mode in ('--status','--dashboard','--export','--reverse-scan','--ata-check','--intel-scan',
                     '--add-safe eth SYMBOL address','--add-seed solana hot address'):
            with self.subTest(mode=mode), patch.object(db,'connect') as connect, redirect_stderr(io.StringIO()) as err:
                with self.assertRaises(SystemExit) as ex:
                    self.command(*mode.split(),'--from-latest')
                self.assertEqual(ex.exception.code,2)
                self.assertIn('--from-latest는',err.getvalue())
                connect.assert_not_called()

    def test_cli_defaults_and_flag_forwarding(self):
        for mode in ('once','daemon'):
            for flag in ([],['--from-latest']):
                with self.subTest(mode=mode,flag=flag), patch.object(runner,mode,return_value=0) as run:
                    self.assertEqual(self.command('--'+mode,'--chains','solana',*flag),0)
                    self.assertIs(run.call_args.kwargs['from_latest'],bool(flag))

    def test_once_limits_jump_to_selected_chain(self):
        with patch.object(runner,'index_controls'), patch.object(runner,'refresh',return_value=self.m), \
             patch.object(runner.notify,'flush'), patch.object(runner.other,'height',return_value=99), \
             patch.object(runner,'other_range',self.blocks):
            self.assertEqual(self.command('--once','--from-latest','--chains','solana'),0)
        self.assertEqual(self.scans,[('solana',99,99,98)])
        self.assertEqual(self.state('xrp')['cursor'],30)

    def test_daemon_jumps_once_per_chain_even_when_heads_keep_moving(self):
        # Three deterministic polls. XRP misses its first RPC response.
        def submit(fn,*args,**kwargs):
            job=Future()
            job.set_result(fn(*args,**kwargs))
            return job
        with patch.object(runner,'index_controls'), patch.object(runner,'refresh',return_value=self.m), \
             patch.object(runner.notify,'flush'), patch.object(runner,'threading') as threads, \
             patch.object(runner,'signal'), patch.object(runner,'time') as clock, \
             patch.object(runner.cf,'ThreadPoolExecutor') as pool, patch.object(runner,'other_range',self.blocks), \
             patch.object(runner.other,'height',side_effect=[100,RuntimeError('no head'),105,207,110,210]):
            pool.return_value.__enter__.return_value.submit.side_effect=submit
            threads.Event.return_value.is_set.side_effect=[False]*5+[True]
            clock.monotonic.side_effect=[0,0,1,17,18,34]
            self.assertEqual(self.command('--daemon','--from-latest','--chains','solana,xrp',
                                          '--initial-blocks','2','--max-blocks','1'),0)
        self.assertEqual(self.scans,[('solana',99,99,98),('solana',100,100,99),('xrp',206,206,205),
                                     ('solana',101,101,100),('xrp',207,207,206)])
