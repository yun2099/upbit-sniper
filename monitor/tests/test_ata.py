"""Synthetic successful, failed and idempotent finalized jsonParsed transactions."""
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from monitor import ata, ata_check, dashboard, db, markets, other
from monitor.engine import Engine

HOT='SeedOwner'
GAS='OperatingGas'
NEW='LowActivity'
OTHER='AnotherPayer'
MINT='SyntheticMint'
ACCOUNT='NewTokenAccount'
TOKEN='TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA'
TOKEN22='TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb'

def instruction(pid,kind,**info):
    return dict(programId=pid,parsed=dict(type=kind,info=info))

def opening(owner=HOT,payer=None,source=None,pid=TOKEN,kind='create',signer=True,raw='0',
            init='initializeAccount3',existing=False,with_init=True,tx='signature',inner=False):
    payer=payer or owner
    source=source or payer
    created=instruction(other._ATA,kind,wallet=owner,account=ACCOUNT,mint=MINT,source=source,tokenProgram=pid)
    system=instruction(other._SYSTEM,'createAccount',source=source,newAccount=ACCOUNT,lamports=2039280)
    initialize=instruction(pid,init,account=ACCOUNT,mint=MINT,owner=owner)
    out=[created]
    children=[system,initialize]if with_init else []
    if inner:
        out=[dict(programId='Parent')]
        children.insert(0,created)
    if not kind:
        out=[system,initialize]
        children=[]
    keys=[dict(pubkey=payer,signer=signer),dict(pubkey=ACCOUNT,signer=False)]
    if owner!=payer:keys.append(dict(pubkey=owner,signer=False))
    msg=dict(accountKeys=keys,instructions=out)
    balances=[dict(accountIndex=1,owner=owner,mint=MINT,uiTokenAmount=dict(decimals=6,amount=raw))]
    meta=dict(err=None,preTokenBalances=balances if existing else [],postTokenBalances=balances,
              preBalances=[5000000,2039280 if existing else 0],innerInstructions=[dict(index=0,instructions=children)])
    return dict(blockTime=123,transactions=[dict(transaction=dict(message=msg,signatures=[tx]),meta=meta)])

class Client:
    def __init__(self,pid=TOKEN,price=True):
        self.pid=pid
        self.price=price
    def request(self,url,body=None,**kwargs):
        if body:
            assert body['method']=='getMultipleAccounts'
            info=dict(decimals=6,supply='500000000000',isInitialized=True)
            mint=dict(owner=self.pid,data=dict(parsed=dict(type='mint',info=info)))
            return dict(result=dict(context=dict(slot=45),value=[mint]))
        return [dict(chainId='solana',pairAddress='pool',baseToken=dict(address=MINT,symbol='SPOT',name='Spot'),
            liquidity=dict(usd=250000),volume=dict(h24=52000),priceUsd='4')]if self.price else []

class AccountTest(unittest.TestCase):
    def setUp(self):
        env=patch.dict(os.environ,{},clear=True)
        env.start();self.addCleanup(env.stop)
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.path=self.root/'test.sqlite'
        self.conn=db.connect(self.path);self.addCleanup(self.conn.close)
        with self.conn as q:
            db.add(q,'solana','hot',HOT,'test')
            db.add(q,'solana','gas',GAS,'test')
            db.put(q,'feed:markets',[{'market':'KRW-USDT'}])
            db.put(q,'feed:wallet',[{'currency':'USDT'}])
            db.put(q,'feed:networks',[dict(net_type='SOL',network_name='Solana')])
            db.put(q,'feed:tick',[dict(market='KRW-USDT',trade_price=1350)])
            db.put(q,'feed:alpha',[dict(chainId='CT_501',contractAddress=MINT,symbol='SPOT',name='Spot')])
        with patch.object(markets,'labels',return_value={}):self.m=markets.Markets(self.conn)
        self.eng=Engine(self.conn,'solana',self.m)
    def decode(self,doc,client):
        events=other.solana_events(client,'https://example.invalid',10,{HOT,NEW},doc)
        for e in events:
            if e.get('ata'):ata.enrich(client,self.m,e)
        return events
    def run_event(self,client=None,**kw):
        events=self.decode(opening(**kw),client or Client(kw.get('pid',TOKEN)))
        self.assertEqual(len(events),1)
        self.eng.process(events,10,123,checkpoint=False)
        return events[0]
    def grades(self):
        return [r[0] for r in self.conn.execute("select grade from alerts where kind='Solana ATA' order by rowid")]
    def funding(self,qty='0.002',activity=2):
        self.eng.process([dict(tx='funding',idx=0,ts=110,src=HOT,dst=NEW,asset='SOL',token='',amount=qty,
                         fresh=True,code=False,nonce=activity)],8,110,checkpoint=False)
    def test_third_party_or_mixed_source_never_alerts(self):
        for i,opts in enumerate([dict(payer=OTHER),dict(source=OTHER),dict(payer=OTHER,source=HOT)]):
            event=self.run_event(tx=str(i),**opts)
            self.assertEqual(event['ata_status'],'third_party')
        self.assertEqual(self.grades(),['IGNORED']*3)
    def test_sponsored_operating_owner(self):
        for i,price in enumerate((True,False)):
            e=self.run_event(Client(price=price),payer=GAS,tx=str(i))
            self.assertEqual(e['ata_status'],'sponsored')
        self.assertEqual(self.grades(),['CRITICAL','HIGH'])
        row=self.conn.execute('SELECT wallet,hop,path,reason FROM alerts LIMIT 1').fetchone()
        self.assertEqual(tuple(row),(HOT,0,f'{GAS} → {HOT} → {ACCOUNT}',
                                    '등록 운영 시드 대납 서명 및 렌트 부담 · 신규 미상장 민트 계정'))

    def test_sponsored_unwatched_owner_by_payer_alone(self):
        for i,kind in enumerate(('create','createIdempotent',None)):
            doc=opening(owner=NEW,payer=GAS,kind=kind,pid=TOKEN22,tx=str(i),inner=bool(kind))
            client=Client(TOKEN22)
            self.assertEqual(other.solana_events(client,'',10,{HOT},doc),[])
            e,=other.solana_events(client,'',10,{GAS},doc)
            ata.enrich(client,self.m,e)
            self.eng.process([e],10,123,checkpoint=False)
            self.assertEqual(e['ata_status'],'sponsored')
        self.assertEqual(self.grades(),['HIGH']*3)
        for row in self.conn.execute('SELECT wallet,hop,path,reason FROM alerts'):
            self.assertEqual(tuple(row)[:3],(NEW,1,f'{GAS} → {NEW} → {ACCOUNT}'))
            self.assertTrue(row['reason'].endswith('(소유자 미등록)'))
        self.assertFalse(self.eng.roles(NEW)&ata.HOT)

    def test_sponsored_requires_signature_new_account_and_verified_unlisted_mint(self):
        e=self.run_event(payer=GAS,signer=False,tx='unsigned')
        self.assertEqual(e['ata_status'],'unknown')
        for override in (dict(fee_signer=1),dict(fee_signer=True,created=False),
                         dict(fee_signer=True,verified=False),dict(fee_signer=True,identity_diff=True)):
            self.assertEqual(ata.decide(self.eng,dict(e,**override))[:2],('unknown','IGNORED'))
        self.run_event(payer=GAS,existing=True,tx='existing')
        self.m.markets.add('SPOT')
        self.assertEqual(self.run_event(payer=GAS,tx='listed')['ata_status'],'excluded')
        self.assertEqual(self.grades(),['IGNORED']*3)

    def test_sponsored_source_must_be_payer_and_no_external_cpi(self):
        self.assertEqual(self.run_event(payer=GAS,source=HOT,tx='wrong')['ata_status'],'third_party')
        for source,status in ((OTHER,'third_party'),(HOT,'sponsored')):
            doc=opening(payer=GAS,tx=source)
            nested=doc['transactions'][0]['meta']['innerInstructions'][0]['instructions']
            nested.append(instruction(other._SYSTEM,'transfer',source=source,destination=ACCOUNT,lamports=1000))
            events=self.decode(doc,Client())
            self.eng.process(events,10,123,checkpoint=False)
            self.assertEqual(events[0]['ata_status'],status)
            self.assertEqual(set(events[0]['sources']),{source,GAS})
        self.assertEqual(self.grades(),['IGNORED','IGNORED','CRITICAL'])

    def test_unregistered_payer_cannot_sponsor_even_with_watched_role(self):
        self.eng.add(OTHER,'observe',1,100,'test',OTHER)
        self.assertEqual(self.run_event(payer=OTHER)['ata_status'],'third_party')
        self.assertEqual(self.grades(),['IGNORED'])

    def test_signature_audit_counts_sponsored_separately(self):
        class AuditClient(Client):
            requests=failures=0
            buckets={}
            status_counts={}
            def request(self,url,body=None,**kwargs):
                method=body and body['method']
                if method=='getSlot':
                    return dict(result=10)
                if method=='getSignaturesForAddress':
                    return dict(result=[dict(signature=body['params'][0],slot=10,blockTime=123)])
                if method=='getTransaction':
                    payer=body['params'][0]
                    doc=opening(payer=payer,owner=NEW if payer==GAS else HOT,tx=payer)
                    return dict(result=dict(doc['transactions'][0],slot=10,blockTime=123))
                return super().request(url,body,**kwargs)
        with patch.object(ata_check,'HTTP',AuditClient), patch.object(markets,'refresh',return_value=(self.m,[])), \
                patch('builtins.print'):
            self.assertEqual(ata_check.check(self.conn),0)
        info=self.conn.execute("SELECT info FROM jobs WHERE task='Solana ATA'").fetchone()[0]
        self.assertIn('본인 서명 미상장 1',info)
        self.assertIn('대납 서명 미상장 1',info)
        summary=dict(dashboard._summary(self.conn)['early'])['Solana ATA']
        self.assertIn('본인 서명 미상장 1건',summary)
        self.assertIn('대납 서명 미상장 1건',summary)

    def test_legacy_audit_is_distinct_from_zero_sponsored_openings(self):
        sample=dict(end=123,seeds=2,transactions=3,counts={})
        for counts,expected in (({},'미집계'),({'sponsored':0},'0건')):
            db.put(self.conn,'ata_check',dict(sample,counts=counts))
            summary=dict(dashboard._summary(self.conn)['early'])['Solana ATA']
            self.assertIn('대납 서명 미상장 '+expected,summary)

    def test_direct_spl_and_token_2022(self):
        for i,pid in enumerate([TOKEN,TOKEN22]):
            e=self.run_event(pid=pid,kind='createIdempotent',tx='test'+str(i),inner=bool(i),raw='1230000')
            self.assertEqual(e['amount'],'1.23')
            self.assertEqual(e['krw'],'6642.00')
            self.assertEqual(e['supply'],'500000')
            self.assertEqual(e['ata_status'],'direct')
        self.assertEqual(self.grades(),['CRITICAL']*2)
    def test_direct_without_quote(self):
        e=self.run_event(Client(price=False))
        self.assertEqual(self.grades(),['HIGH'])
        self.assertEqual(e['krw'],'미확인')
        self.assertEqual(e['volume'],'미확인')
    def test_initialize_variants_and_rent(self):
        for i,name in enumerate(['initializeAccount','initializeAccount2','initializeAccount3']):
            e=self.run_event(tx=str(i),kind=None,init=name)
            self.assertFalse(e['associated'])
            self.assertEqual(e['source'],HOT)
        self.assertEqual(self.grades(),['CRITICAL']*3)
    def test_failed_unsigned_or_existing(self):
        d=opening()
        d['transactions'][0]['meta']['err']='reverted'
        self.assertEqual(self.decode(d,Client()),[])
        self.run_event(tx='unsigned',signer=False)
        self.run_event(tx='existing',kind='createIdempotent',existing=True,with_init=False)
        self.run_event(tx='mismatch',pid=TOKEN22,client=Client(TOKEN))
        self.assertEqual(self.grades(),['IGNORED']*3)
    def test_newly_funded(self):
        self.funding()
        self.assertIn('sol_funded',self.eng.roles(NEW))
        self.run_event(owner=NEW,raw='400')
        self.assertEqual(self.grades(),['HIGH'])
    def test_high_activity_and_too_large(self):
        self.funding('0.01',6)
        self.funding('0.500000001',2)
        self.run_event(owner=NEW,raw='100')
        self.assertEqual(self.grades(),['IGNORED'])
    def test_later_exact_ata_movement(self):
        self.funding('0.5')
        e=self.run_event(owner=NEW,raw='0')
        self.assertEqual(e['ata_status'],'waiting')
        self.eng=Engine(self.conn,'solana',self.m)
        for j,account in [(1,'DifferentAccount'),(2,ACCOUNT)]:
            self.eng.process([dict(ts=123+j,idx=0,tx='move'+str(j),src=OTHER,dst=NEW,token=MINT,
                    amount='25',asset='SPOT',verified=True,dst_account=account)],10+j,123+j,checkpoint=False)
            self.assertEqual(len(self.grades()),j)
        self.assertEqual(self.grades()[-1],'HIGH')
        self.assertEqual(self.conn.execute("select krw from alerts where grade='HIGH'").fetchone()[0],'미확인')
    def test_identity_and_listing(self):
        self.m.markets.add('SPOT')
        self.run_event()
        self.assertEqual(self.grades(),['IGNORED'])
    def test_conflicting_cpi_funding(self):
        d=opening()
        nested=d['transactions'][0]['meta']['innerInstructions'][0]['instructions']
        nested.insert(0,instruction(other._SYSTEM,'transfer',source=OTHER,destination=ACCOUNT,lamports=1000))
        events=self.decode(d,Client())
        self.eng.process(events,10,123,checkpoint=False)
        self.assertEqual(events[0]['ata_status'],'third_party')
        self.assertEqual(self.grades(),['IGNORED'])
    def test_no_source_or_unknown_start(self):
        d=opening(with_init=False)
        del d['transactions'][0]['transaction']['message']['instructions'][0]['parsed']['info']['source']
        events=self.decode(d,Client())
        self.eng.process(events,10,123,checkpoint=False)
        self.assertEqual(events[0]['ata_status'],'unknown')
        self.eng.process([dict(tx='fund',idx=1,ts=150,src=HOT,dst=NEW,asset='SOL',token='',
                               amount='0.1',code=False,nonce=1)],11,150,checkpoint=False)
        self.assertNotIn('sol_funded',self.eng.roles(NEW))

    def test_spam_ata_and_inner_credit_cannot_alert_via_relay(self):
        self.funding()
        events=self.decode(opening(owner=NEW,payer=OTHER,raw='12300000000'),Client())
        events.append(dict(tx='signature',idx=5,ts=123,asset='SPOT',token=MINT,amount='12300',
                           verified=True,src=OTHER,dst=NEW,dst_account=ACCOUNT,usd='49200',alpha='등록'))
        self.eng.process(events,10,123,checkpoint=False)
        self.assertEqual(events[0]['ata_status'],'third_party')
        self.assertFalse(self.conn.execute("select 1 from alerts where grade!='IGNORED'").fetchone())
    def test_dashboard_ata_and_track3(self):
        self.run_event()
        out=self.root/'exports'
        page=dashboard.export(self.path,out)
        self.assertIn('T3 · 역방향',page.read_text())
        for key in ['solana_ata','reverse_scan','reverse_watch']:
            self.assertTrue((out/(key+'.csv')).exists())
        self.assertEqual(json.loads((out/'solana_ata.json').read_text())[0]['feePayer'],HOT)
        with dashboard._read(self.path)as conn:
            self.assertIn('T3',dashboard._summary(conn)['filters']['alerts']['track'])
            v=dashboard._page(conn,'alerts',{'kind':'Solana ATA'})
            self.assertEqual(v['total'],1)
