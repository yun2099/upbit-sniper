from unittest import TestCase
from unittest.mock import Mock, patch
from monitor import db, other, providers, markets
from monitor.engine import Engine

class TrustTests(TestCase):
    def setUp(self):
        self.con=db.connect(':memory:')
        self.addCleanup(self.con.close)
        with self.con as c:
            db.add(c,'xrp','hot','rWallet','test')
            db.put(c,'feed:networks',[{'net_type':'XRP','network_name':'XRP'}])
            db.put(c,'feed:markets',[{'market':'KRW-XRP'}])
            db.put(c,'feed:wallet',[{'currency':'XRP'}])
        self.engine=Engine(self.con,'xrp',markets.Markets(self.con))
        self.i=0

    def write(self,val,tag=None,issuer='rIssuer',typ='Payment',cur='USD',nodes=None):
        self.i+=1
        q={'issuer':issuer,'value':str(val),'currency':cur}
        tx={'TransactionType':typ,'LimitAmount':q,'Account':'rWallet' if typ=='TrustSet' else 'rSender',
            'Destination':'rWallet'}
        if tag is not None:
            tx['DestinationTag']=tag
        meta={'TransactionIndex':1,'TransactionResult':'tesSUCCESS','delivered_amount':q,
              'AffectedNodes':nodes or []}
        e=other.xrp_event(dict(tx_json=tx,meta=meta,hash=str(self.i)),self.i,{'rWallet'})
        self.engine.process([e],self.i,self.i)

    @patch('monitor.notify.channels', return_value=())
    def test_trustset(self,m):
        fields=dict(HighLimit=dict(issuer='rWallet',value='50000',currency='USD'),LowLimit=dict(issuer='rIssuer'))
        self.write(50000,typ='TrustSet',nodes=[{'CreatedNode':{'LedgerEntryType':'RippleState','NewFields':fields}}])
        self.write(100,typ='TrustSet')
        self.write(0,typ='TrustSet')
        self.write(100,typ='TrustSet',nodes=[{'ModifiedNode':{'LedgerEntryType':'RippleState','FinalFields':fields}}])
        self.assertEqual([r[0]for r in self.con.execute('select grade from alerts order by ts')],
                         ['CRITICAL','HIGH','IGNORED','IGNORED'])

    @patch('monitor.notify.channels', return_value=())
    def test_tags(self,m):
        self.write(10,0)
        self.write(79990,1)
        self.write(79990,0,'rOther')
        self.write(79990,0,cur='JPY')
        self.write(10)
        self.write(79990)
        self.assertEqual(self.con.execute('select count(*) from alerts').fetchone()[0],0)
        self.engine=Engine(self.con,'xrp',markets.Markets(self.con))
        self.write(79990,0)
        self.assertEqual(tuple(self.con.execute('select tag,total,paired_tx from xrpl where total not null').fetchone()),
                         (0,'80000','1'))

    def test_redirects(self):
        url='https://base.blockscout.com/api/v2/a'
        self.assertEqual(providers.redirect(url,'/api/v2/b'),url[:-1]+'b')
        for dest in ('http://base.blockscout.com/api/v2/b','https://other.example/api/v2/b','/admin'):
            with self.assertRaises(ValueError):
                providers.redirect(url,dest)
        with self.assertRaises(ValueError):
            providers.redirect(url+'?apikey=test','/api/v2/b')

    def test_api_redirect_and_next(self):
        url='https://base.blockscout.com/api/v2/a'
        q=Mock(status=302);q.getheader.return_value='/api/v2/b'
        v=Mock(status=200);v.read.return_value=b'{"items":[]}'
        with patch('http.client.HTTPSConnection') as h, patch.object(providers.Bucket,'take',return_value=0):
            h.return_value.getresponse.side_effect=[q,v]
            self.assertEqual(providers.HTTP().request(url),{'items':[]})
        h=Mock()
        h.request.side_effect=[{'items':[{'block_number':3}],'next_page_params':{'index':10}},
                               {'items':[{'block_number':1}]}]
        self.assertEqual(len(list(providers.scout_history(h,'base','0x'+'a'*40,since=2))),1)

    def test_hosted_endpoint_and_redirect(self):
        http=Mock()
        http.request.return_value={'items':[]}
        with patch.dict('os.environ',BLOCKSCOUT_API_KEY='testkey'):
            providers.scout_page(http,'arb','0x'+'b'*40,'tokens')
        url=http.request.call_args.args[0]
        self.assertTrue(url.startswith('https://api.blockscout.com/42161/api/v2/addresses/'))
        self.assertIn('apikey=testkey',url)
        with self.assertRaises(ValueError):providers.redirect(url,'/api/v2/test')
        self.assertEqual(providers.redirect('https://optimism.blockscout.com/api/v2/block',
                         'https://explorer.optimism.io/api/v2/block'),'https://explorer.optimism.io/api/v2/block')

    def test_chain_specific_aliases(self):
        market=self.engine.m
        market.markets.update(['UP2','USDT'])
        up='0x5b2193fdc451c1f847be09ca9d13a4bf60f8c86b'
        self.assertTrue(market.exclude('base',up,'UP'))
        self.assertFalse(market.exclude('eth',up,'UP'))
        self.assertIn('USDT',market.exclude('kaia','0xd077a400968890eacc75cdc901f0356c943e4fdb','USD₮'))
        self.assertIn('사칭',market.exclude('kaia','0x'+'0'*40,'USD₮'))

    def test_tag_csv_export(self):
        import tempfile,csv
        from pathlib import Path
        from monitor import dashboard
        import sqlite3
        self.write(10,0)
        self.write(79990,0)
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder)
            tmp=sqlite3.connect(p/'state.db')
            self.con.backup(tmp)
            tmp.close()
            dashboard.export(p/'state.db',p/'out')
            with (p/'out/paths.csv').open(encoding='utf-8-sig') as f:
                rows=list(csv.DictReader(f))
            self.assertEqual(rows[0]['destination_tag'],'0')
            self.assertEqual(rows[0]['paired_total'],'80000')
            self.assertEqual(rows[0]['issuer'],'rIssuer')
