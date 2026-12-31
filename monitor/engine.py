"""Block-level rules and promotion of manual T3 watches. No network I/O inside SQLite."""
from decimal import Decimal as D
import json
import os
from . import ata, bithumb, db, notify, signals
from .config import NA, ZERO, explorer, now, pack, fmt, setting
from .chains import EVM

DIRECT={'event','deposit','gas_receiver','observe','collector'}
FUNDS={'cold','main','hot','gas','cross_hot'}
FOREIGN_REASON='업비트 BTC/USDT 기상장 · KRW 미상장'
FOREIGN_IN='원화 미상장(외화 전용) 이벤트 입금'
FOREIGN_PAIR='원화 미상장(외화 전용) 테스트 + 본물량'
FOREIGN_SWEEP='원화 미상장(외화 전용) Sweep'
CEX=set("""
0x690c3eebf6ee237f00fc96f9766282f096c191cc 0x28c6c06298d514db089934071355e5743bf21d60
0xa9ac43f5b5e38155a288d1a01d2cbc4478e14573 0xf89d7b9c864f589bbf53a82105107622b35eaa40
0x17e5545b11b468072283cee1f066a059fb0dbf24 0x0d0707963952f2fba59dd06f2b425ace40b492fe
0xe3031c1bfaa7825813c562cbdcc69d96fcad2087 0x111111125421ca6dc452d289314280a0f8842a65
0x68b3465833fb72a70ecdf485e0e4c7bd8665fc45 0xe592427a0aece92de3edee1f18e0157c05861564
""".split())
TOPUP={'eth':10,'bsc':50,'pol':10000,'avax':100,'kaia':50000,'solana':1000,'tron':50000,'xrp':50000}


def neat(test,bulk,*,max_test=1000):
    a,b=D(test),D(bulk)
    return D(1)<=a<=max_test and b>a and a+b>=10000 and (a+b)%10000==0


def relay_ok(received, amounts, hops):
    return (hops<6 and 1<=len(amounts)<=2 and D(received)>0 and
            D('0.8')*D(received)<=sum(map(D,amounts))<=D(received))


def eligible(e):
    return (e.get('code') is False and e.get('nonce') is not None
            and 0<=e['nonce']<=setting('LOW_ACTIVITY',50) and not e.get('noisy'))


def row(conn,table,record):
    fields=','.join(record)
    sql=f"INSERT OR IGNORE INTO {table}({fields}) VALUES({','.join('?' for _ in record)})"
    return conn.execute(sql,tuple(record.values())).rowcount


class Engine:
    def __init__(self,conn,c,markets):
        self.db=conn
        self.c=c
        self.m=markets
        self.labels=markets.custom
        self.blocked=CEX|set(self.labels.get('excluded',[]))|{ZERO}
        self.w=db.wallets(conn,c,c in EVM)
        self.tokens={(r['address'],r['token']):dict(r) for r in
                     conn.execute('SELECT * FROM watched_tokens WHERE chain=?',(c,))}
        for a,v in self.w.items():
            if 'mirror' in v and not {'relay','gas_receiver'} & v.keys():
                if v['mirror']['source'].split()[0]!=c:
                    v['observe']=v['mirror']
        self.height=0

    def roles(self,addr):
        return set(self.w.get(addr,{}))

    def add(self,addr,role,hop,ts,origin,path):
        if db.add(self.db,self.c,role,addr,origin,hop,ts,path):
            self.w.setdefault(addr,{})[role]=dict(hop=hop,ts=ts,path=path)
            if role in ('gas_receiver','relay') and self.c in EVM:
                db.add(self.db,'evm','mirror',addr,self.c+' 신규 수신 · 타 체인 대조',ts=ts)

    def recent(self,a,token='',kind=None,since=0):
        sql="SELECT * FROM paths WHERE track!='BT' AND chain=? AND dst=? AND token=? AND ts>=?"
        args=[self.c,a,token,since]
        if kind:
            sql+=' AND kind=?'
            args.append(kind)
        return self.db.execute(sql+' ORDER BY ts DESC,rowid DESC LIMIT 1',args).fetchone()

    def key(self,e):
        return f"{self.c}:{e['tx']}:{e['idx']}"

    def path(self,e,track,kind,hop,path,prior=None):
        elapsed=e['ts']-prior['ts'] if prior and prior['ts']<=e['ts'] else None
        return row(self.db,'paths',dict(id=('BT:' if track=='BT' else '')+self.key(e),ts=e['ts'],chain=self.c,track=track,
                   hop=hop,src=e['src'],dst=e['dst'],asset=e['asset'],token=e.get('token',''),
                   amount=e['amount'],tx=e['tx'],link=explorer(self.c,e['tx']),path=path,kind=kind,
                   block=self.height,elapsed=elapsed))

    def alert(self,e,track,grade,kind,wallet,hop,path,reason,detail=None):
        key=('BT:' if track=='BT' else '')+self.key(e)
        if track not in ('T3','BT') and ('cross_hot' in self.roles(path.split(' → ')[0]) or 'mirror' in self.roles(wallet) and 'observe' in self.roles(wallet)) and grade in ('HIGH','CRITICAL'):
            grade='WATCH'
            reason+=' · 다른 체인의 동일 주소로 귀속 미확인'
        data=dict(id=key,ts=e['ts'],chain=self.c,track=track,grade=grade,kind=kind,
                  token=e.get('token') or NA,symbol=e['asset'],name=e.get('name',NA),
                  amount=e['amount'],krw=e.get('krw',NA),liquidity=e.get('liquidity',NA),
                  volume=e.get('volume',NA),alpha=e.get('alpha',NA),wallet=wallet,hop=hop,
                  path=path,tx=e['tx'],link=explorer(self.c,e['tx']),reason=reason,
                  detail=pack(detail or dict(e,block=self.height)),sent='local')
        if row(self.db,'alerts',data):
            notify.queue(self.db,key,grade)

    def skip(self,e,title,reason,track='T2',hop=1,path=None):
        self.alert(e,track,'IGNORED',title,e['dst'],hop,path or (e['src']+' → '+e['dst']),reason)

    def prune(self,addr):
        self.db.execute("UPDATE wallets SET active=0 WHERE chain=? AND address=? AND role='relay'",
                        (self.c,addr))
        self.w.get(addr,{}).pop('relay',None)
        self.db.execute("""DELETE FROM watched_tokens WHERE chain=? AND address=? AND NOT EXISTS
            (SELECT 1 FROM reverse_watch r WHERE r.chain=watched_tokens.chain AND r.address=watched_tokens.address
             AND r.token=watched_tokens.token AND r.status='watching')""",(self.c,addr))
        self.tokens={k:v for k,v in self.tokens.items() if k[0]!=addr or 'reverse_watch' in self.roles(addr)}

    def sync_reverse(self):
        """A manual scan can register a watch while a daemon batch is already in progress."""
        for r in self.db.execute("""SELECT w.address,w.token,w.ts,a.path FROM reverse_watch w
                JOIN alerts a ON w.alert=a.id WHERE w.chain=? AND w.status='watching'""",(self.c,)):
            addr=r['address']
            record=dict(hop=0,ts=r['ts'],path=r['path'])
            self.w.setdefault(addr,{}).setdefault('reverse_watch',record)
            self.tokens.setdefault((addr,r['token']),record)

    def promote(self,e,addr,gas=False):
        if self.c not in EVM or 'reverse_watch' not in self.roles(addr) or self.height<=0:
            return
        from .intel_store import KRW_LABEL
        for r in self.db.execute("""SELECT w.*,a.symbol,a.name,a.amount,a.alpha,a.path,a.tx,a.detail
                FROM reverse_watch w JOIN alerts a ON w.alert=a.id
                WHERE w.chain=? AND w.address=? AND w.status='watching'""",(self.c,addr)).fetchall():
            original=json.loads(r['detail'] or '{}')
            foreign=original.get('status')=='외화 전용'
            if foreign and r['symbol'].upper() not in self.m.foreign_only:
                continue
            later=self.height>r['block']
            if self.height==r['block']:
                if gas:
                    index=original.get('tx_index')
                    later=index is not None and e.get('tx_index',-1)>index
                else:
                    later=e['idx']>r['idx'] and e['tx']!=r['tx']
            if (not later or e['ts']<r['ts']
                    or (not gas and r['token']!=e['token'])
                    or signals.exclude(self.m,self.c,r['token'],r['symbol'],r['name'],allow_foreign=foreign)):
                continue
            reason='가스비 유입' if gas else '집금 지갑으로 검증된 Sweep'
            trail=r['path']+' · '+e['src']+' → '+e['dst']
            event=dict(e,idx=f"t3-{e['idx']}-{r['token']}",asset=r['symbol'],name=r['name'],
                       token=r['token'],alpha=r['alpha'],amount=r['amount'] if gas else e['amount'])
            key=self.key(event)
            if not self.db.execute("""UPDATE reverse_watch SET status='critical',critical=?
                    WHERE chain=? AND address=? AND token=? AND status='watching'""",
                    (key,self.c,addr,r['token'])).rowcount:
                continue
            title='역방향 선행 포착 → 업비트 귀속 확정'
            if foreign:
                title=KRW_LABEL+' · '+title
                reason=KRW_LABEL+' · '+reason
            self.path(event,'T3',title,1,trail,r)
            self.alert(event,'T3','CRITICAL',title,addr,1,trail,reason+' · 등록 주소 기준, 거래지원 여부 미확정',
                       dict(original=r['tx'],test_alert=r['alert'],block=self.height,trigger=e,
                            status=original.get('status','미상장')))

    def native(self,e):
        bithumb.native(self,e)
        a,b=e['src'],e['dst']
        src=self.roles(a)
        parent=self.w.get(a,{}).get('relay')
        direct=bool(src&FUNDS)
        if not direct and not parent:
            return
        amount=D(e['amount'])
        if amount<=0:
            return
        hop=1 if direct else parent['hop']+1
        if hop>6:
            return
        path=(a if direct else parent['path'])+' → '+b
        if not direct and 'recovery' in self.roles(b):
            self.path(e,'T2','잔여 회수',hop,path,parent)
            self.refund(a,e)
            return
        if b in self.blocked or e.get('router') or e.get('code') or a==b:
            return self.skip(e,'직접 출금 제외','거래소·계약·브리지·라우터 또는 자체 이동','T2',hop,path)
        if direct:
            if self.c=='solana':
                ata.funded(self,e)
            floor=D('.000001') if self.c=='arb' else D('.00002')
            micro=floor<=amount<=D('.001') or (self.c=='kaia' and amount==D('.0017875'))
            if micro and src&{'hot','gas','main'} and e.get('simple',True) and e.get('code') is False:
                self.promote(e,b,gas=True)
            if 'cold' in src or 'main' in src:
                threshold=D(os.getenv(self.c.upper()+'_TOPUP') or TOPUP.get(self.c,10))
                if amount>=threshold and e.get('code') is False:
                    self.path(e,'T2','대규모 충전',1,path)
                    self.add(b,'hot',0,e['ts'],'운영 추정 · 대규모 충전 '+a,b)
                    return
            if self.roles(b)&FUNDS:
                return
            gas='gas' in src and micro
            if gas and e.get('code') is False:
                self.path(e,'T1','가스 지급',1,path)
                self.add(b,'gas_receiver',1,e['ts'],'가스 송금원 '+a,path)
            elif not eligible(e):
                self.skip(e,'저활동 기준 미충족','고활동·혼합 거래 또는 EOA 미확인')
                return
            else:
                self.path(e,'T2','핫월렛 출금',1,path)
            if eligible(e):
                self.add(b,'relay',1,e['ts'],'저활동 EOA · 소유 미확인',path)
            return
        if not eligible(e) or b in parent['path'].split(' → ') or self.roles(b)&FUNDS:
            return self.skip(e,'릴레이 중단','고활동·재방문 또는 저활동 여부 미확인','T2',hop,path)
        root=self.recent(a)
        if not root or root['ts']>e['ts']:
            return
        if not self.path(e,'T2','분할 대기',hop,path,root):
            return
        moves=self.db.execute("""SELECT * FROM paths WHERE chain=? AND src=? AND token='' AND ts>=?
                       AND kind IN ('분할 대기','릴레이') ORDER BY ts,rowid LIMIT 3""",
                       (self.c,a,root['ts'])).fetchall()
        if relay_ok(root['amount'],[x['amount'] for x in moves],hop-1):
            for x in moves:
                self.add(x['dst'],'relay',hop,x['ts'],'네이티브 릴레이 '+a,x['path'])
                self.db.execute("UPDATE paths SET kind='릴레이' WHERE id=?",(x['id'],))
        elif len(moves)>=2 or amount>D(root['amount']):
            for x in moves:
                child=self.w.get(x['dst'],{}).get('relay')
                if child and child['path']==x['path']:
                    self.prune(x['dst'])
            self.prune(a)

    def refund(self,a,e):
        if self.c!='eth':
            return
        start=self.recent(a,'','핫월렛 출금',e['ts']-900)
        if not start or D(start['amount'])!=D('.12') or not D('.1')<=D(e['amount'])<D('.12'):
            return
        moves=self.db.execute("""SELECT * FROM paths WHERE chain=? AND src=? AND token!=''
            AND ts BETWEEN ? AND ?""",(self.c,a,start['ts'],e['ts'])).fetchall()
        for out in moves:
            inc=self.db.execute("""SELECT * FROM paths WHERE chain=? AND dst=? AND token=?
                  AND ts<=? AND amount=? ORDER BY ts DESC LIMIT 1""",
                  (self.c,a,out['token'],start['ts'],out['amount'])).fetchone()
            original=inc['src'] if inc else db.get(self.db,'origin:'+out['id'])
            if not original or original!=out['dst']:
                continue
            reason='0.12 ETH 수신 뒤 같은 수량이 원송신자에게 복귀하고 잔여 ETH가 공통 회수처로 이동'
            self.db.execute('DELETE FROM pending WHERE id=?',(out['id'],))
            self.db.execute("""UPDATE alerts SET grade='IGNORED', reason=? WHERE id IN (?,?)""",
                            (reason,out['id'],inc['id'] if inc else ''))
            self.db.execute("DELETE FROM delivery WHERE status='pending' AND id IN (?,?)",
                            (out['id'],inc['id'] if inc else ''))
            self.skip(e,'오입금 반환',reason,'T2',out['hop'],out['path'])
            self.prune(a)
            return

    def xrpl(self,e):
        a,b,t=e['src'],e['dst'],e['token']
        tag=e.get('destination_tag')
        trust=e['xrpl']=='TrustSet'
        ident=self.key(e)
        registered=bool(self.roles(a)&(FUNDS|{'event'}))
        receiver=bool(self.roles(b)&(FUNDS|{'event','deposit'}))
        pair=None
        if not trust and receiver and tag is not None:
            candidates=self.db.execute("""SELECT * FROM xrpl WHERE dst=? AND tag=? AND issuer=?
                  AND currency=? AND kind='Payment' AND ts BETWEEN ? AND ? AND tx!=?
                  ORDER BY ts DESC,rowid DESC""",
                  (b,tag,e['issuer'],e['currency'],e['ts']-setting('PAIR_DAYS',30)*86400,e['ts'],e['tx']))
            for prev in candidates:
                if neat(prev['amount'],e['amount']):
                    pair=prev
                    e.update(test_tx=prev['tx'],test=prev['amount'],test_sender=prev['src'],
                             sum=fmt(D(prev['amount'])+D(e['amount'])))
                    break
        if not row(self.db,'xrpl',dict(id=ident,ts=e['ts'],block=self.height,tx=e['tx'],kind=e['xrpl'],
                   src=a,dst=b,tag=tag,issuer=e['issuer'],currency=e['currency'],symbol=e['asset'],
                   amount=e['amount'],change=e['change'],paired_tx=e.get('test_tx'),total=e.get('sum'))):
            return
        tag_text=str(tag) if tag is not None else '없음'
        trail=a+' → '+b+(' · 한도 설정' if trust else ' · 태그 '+tag_text)
        kind='TrustSet' if trust else '태그 정수 합산' if pair else 'Payment'
        self.path(e,'T1',kind,1,trail,pair)
        why=self.m.exclude('xrp',t,e['asset']) if self.m.ready else '마켓 상태 미확인'
        if trust:
            if not registered or e['change'] in ('closed','decrease','unchanged'):
                why='감시 운영 주체가 아니거나 신규 한도 설정이 아님'
            grade='IGNORED' if why else ('CRITICAL' if e['change']=='new' else 'HIGH')
            why=why or '발행자별 수신 한도 설정 · 실제 입금 수량 아님 · '+e['change']
            self.alert(e,'T1',grade,kind,a,1,trail,why)
        elif pair:
            if not e['issuer'] or not receiver:
                why=why or '네이티브 또는 발행자 미확인'
            self.alert(e,'T1','IGNORED' if why else 'WATCH',kind,b,1,trail,
                       why or f"동일 태그 {tag_text} · {e['test']} + {e['amount']} = {e['sum']} · 귀속 미확인")
        elif not t and registered:
            self.native(e)

    def bridge(self,e):
        a=e['src']
        r=self.w.get(a,{}).get('relay')
        if not r:
            r=next((v for (addr,t),v in self.tokens.items() if addr==a),None)
        if not r or self.roles(a)&FUNDS:
            return
        d=e['bridge']
        grade=('CRITICAL' if d['canonical'] else 'HIGH') if d['supported'] is False else 'WATCH'
        if not self.m.ready or 'cross_hot' in self.roles(r['path'].split(' → ')[0]):
            grade='WATCH'
        path=r['path']+' → '+d['name']+' → '+d['destination']+' '+d['recipient']
        row(self.db,'bridges',dict(id=self.key(e),ts=e['ts'],chain=self.c,hop=r['hop'],wallet=a,
            name=d['name'],canonical=int(d['canonical']),destination=d['destination'],supported=d['supported'],
            recipient=d['recipient'],asset=d['asset'],amount=d['amount'],tx=e['tx'],
            link=explorer(self.c,e['tx']),path=path,grade=grade,evidence=d['evidence']))
        event=dict(e,name=d['name'],asset=d['asset'],amount=d['amount'])
        self.path(event,'T2','브리지 호출',r['hop'],path,r)
        support={True:'입출금 목록 포함',False:'입출금 목록 미포함',None:NA}[d['supported']]
        self.alert(event,'T2',grade,'브리지 호출',a,r['hop'],path,
                   d['destination']+' · '+support+' · 목적지 최종 수령 미확인',d)

    def _foreign_test(self,e,bulk):
        """Only a verified T1 event deposit may be used, once, as the test leg."""
        clusters=self.labels.get('clusters',{})
        group=clusters.get(e['src'])
        rows=self.db.execute("""SELECT p.src,p.amount,p.ts,p.tx,p.kind FROM paths p
            JOIN alerts a ON a.id=p.id AND a.grade!='IGNORED'
            WHERE p.chain=? AND p.dst=? AND p.token=? AND p.asset=? COLLATE NOCASE
            AND p.track='T1' AND p.kind IN (?,?) AND p.ts BETWEEN ? AND ?
            ORDER BY p.ts DESC,p.rowid DESC""",
            (self.c,e['dst'],e['token'],e['asset'],FOREIGN_IN,FOREIGN_PAIR,e['ts']-30*86400,e['ts']))
        for prev in rows:
            if prev['src']!=e['src'] and not (isinstance(group,str) and group.strip()
                                              and group==clusters.get(prev['src'])):
                continue
            if prev['kind']==FOREIGN_PAIR:
                break
            test=D(prev['amount'])
            if prev['tx']!=e['tx'] and 1<=test<=5000 and bulk>test and (
                    bulk>=10000 or neat(test,bulk,max_test=5000)):
                return prev

    def _foreign_event(self,e,incoming,sweep,gas):
        a,b=e['src'],e['dst']
        path=a+' → '+b
        wallet=b if incoming else a
        kind=FOREIGN_IN if incoming else FOREIGN_SWEEP
        if (e.get('snapshot') or e.get('dust') or e.get('identity_diff') or e.get('invalid')
                or not a or a==ZERO):
            return self.skip(e,kind,FOREIGN_REASON+' · 더스트 또는 실입금·신원 근거 부족','T1',1,path)
        qty=D(e['amount'])
        usd=D(e['usd']) if e.get('usd') not in (None,'',NA) else D(0)
        test=self._foreign_test(e,qty) if incoming and qty>5000 else None
        grade='HIGH'
        if test:
            kind=FOREIGN_PAIR
            e.update(test=test['amount'],test_tx=test['tx'],sum=fmt(D(test['amount'])+qty))
            evidence=f"{e['test']} + {e['amount']} = {e['sum']} · 동일 송신자 또는 지정 클러스터"
            if signals.has_market(e) or usd>=10000:
                grade='CRITICAL'
            else:
                evidence+=' · 시장성 또는 본물량 가치 기준 미확인'
        elif not (1<=qty<=5000 or qty>=10000 or usd>=10000):
            return self.skip(e,kind,FOREIGN_REASON+' · 수량·금액 기준 미달','T1',1,path)
        elif incoming:
            evidence='소액 테스트 의심' if qty<=5000 and usd<10000 else '단발 대량 입금'
        elif sweep:
            evidence=f"가스 수신 {e['ts']-gas['ts']}초 뒤 이벤트 지갑 출금"
        elif self.roles(b)&{'hot','main','cold','collector'} or b in self.labels.get('collectors',{}).get(self.c,[]):
            evidence='등록 집금처로 이벤트 지갑 출금'
        elif e.get('balances',{}).get(a,[None,None])[1]=='0':
            evidence='이벤트 지갑 전량 출금 · 집금처 미확인'
        else:
            return self.skip(e,kind,FOREIGN_REASON+' · 집금 근거 미확인','T1',1,path)
        if not self.path(e,'T1',kind,1,path,test or (gas if sweep else None)):
            return
        # Keep the exception local to the event wallet. Do not follow the token
        # into normal customer addresses or register them as watched_tokens.
        self._token_alert(e,'T1',grade,kind,wallet,1,path,FOREIGN_REASON+' · '+evidence,outgoing=not incoming)

    def token(self,e):
        if self.c in EVM:
            bithumb.token(self,e)
        if self.c=='solana' and ata.movement(self,e):
            return
        a,b,t=e['src'],e['dst'],e['token']
        ra,rb=self.roles(a),self.roles(b)
        if ('reverse_watch' in ra and e.get('verified') and not e.get('snapshot')
                and e.get('tx_from')==a and a!=b and b not in self.blocked and not e.get('router')
                and (rb&{'hot','main','cold','collector'} or b in self.labels.get('collectors',{}).get(self.c,[]))):
            self.promote(e,a)
        previous=self.tokens.get((a,t))
        sender=self.w.get(a,{}).get('relay')
        receiver=self.w.get(b,{}).get('relay')
        gas=self.recent(a,'','가스 지급',e['ts']-300) if ra&DIRECT else None
        sweep=gas is not None and 10<=e['ts']-gas['ts']<=300
        inbound=bool(rb&DIRECT or receiver or (b,t) in self.tokens)
        outgoing=bool(ra&DIRECT or sender or previous)
        if not (inbound or outgoing):
            if self.c not in EVM and (ra|rb)&FUNDS:
                self.path(e,'T2','운영 주소 대조 · 직접 전송',1,a+' → '+b)
                if not e.get('verified') or self.m.exclude(self.c,t,e['asset'],e.get('name','')):
                    self.skip(e,'운영 주소 직접 전송','기지원 기호 또는 잔액·공급량 검증 미완료')
            return
        track='T1' if (ra|rb)&DIRECT else 'T2'
        holder=a if outgoing else b
        parent=previous or sender or receiver or (gas if sweep else None)
        if (previous or sender) and (previous or sender)['hop']>=6 and not inbound and not sweep:
            return
        prior=self.recent(a,t) if outgoing else self.recent(b,t)
        if outgoing:
            base=(previous or sender or gas)
            hop=(base['hop'] if base else 0)+1
            path=(base['path'] if base else a)+' → '+b
        else:
            hop=receiver['hop'] if receiver else 1
            path=(receiver['path']+' · ' if receiver else '')+a+' → '+b
        if e.get('snapshot'):
            path=receiver['path'] if receiver else b
        hop=min(6,hop)
        event='event' in (ra|rb)
        foreign=event and self.m.is_foreign(self.c,t,e['asset'])
        if foreign:
            reason=signals.exclude(self.m,self.c,t,e['asset'],e.get('name',''),allow_foreign=True)
        else:
            reason=self.m.exclude(self.c,t,e['asset'],e.get('name',''),allow_foreign=event)
        db.put(self.db,f'proof:{self.c}:{t}',{k:e.get(k,NA) for k in
            ('asset','name','decimals','supply','verified','ts','invalid','pair','price','liquidity','volume')})
        if not e.get('verified'):
            reason=e.get('invalid','실제 잔액 변동·공급량 미확인')
        elif not self.m.ready:
            reason='시장 기준 목록 만료 · 판정 보류'
        elif a==b or b==ZERO or (outgoing and not sweep and (b in self.blocked or e.get('router'))):
            reason='자체 이동·소각·일반 거래처'
        if reason:
            if foreign:
                reason=FOREIGN_REASON+' · '+reason
            return self.skip(e,'토큰 제외',reason,track,hop,path)
        if foreign:
            return self._foreign_event(e,'event' in rb,sweep,gas)
        if not e.get('snapshot') and a and a!=ZERO and inbound and prior and not outgoing:
            # Only an earlier, verified transfer from the same origin or declared cluster qualifies.
            cluster=self.labels.get('clusters',{})
            tests=self.db.execute("""SELECT src,amount,ts,tx FROM paths WHERE chain=? AND token=?
                AND dst=? AND ts>=? AND ts<=? AND kind NOT IN ('잔액 관측','Solana ATA')
                AND track!='T3' ORDER BY ts DESC""",
                (self.c,t,b,e['ts']-setting('PAIR_DAYS',30)*86400,e['ts']))
            for prev in tests:
                if ((a==prev['src'] or (a in cluster and cluster[a]==cluster.get(prev['src'])))
                        and neat(prev['amount'],e['amount']) and prev['tx']!=e['tx']):
                    e['test']=prev['amount']
                    e['sum']=fmt(D(prev['amount'])+D(e['amount']))
                    e['test_tx']=prev['tx']
                    break
        kind='잔액 관측' if e.get('snapshot') else ('미상장 Sweep' if sweep else '토큰 이동' if outgoing else '신규 입금')
        if not self.path(e,track,kind,hop,path,gas if sweep else (prior or parent)):
            return
        if not e.get('snapshot') and b!=ZERO and not sweep and not rb&FUNDS and not e.get('dust'):
            if inbound or (eligible(e) and not e.get('router')):
                if not previous or b not in previous['path'].split(' → '):
                    self.db.execute('INSERT OR IGNORE INTO watched_tokens VALUES(?,?,?,?,?,?)',
                                    (self.c,b,t,hop,path,e['ts']))
                    self.tokens.setdefault((b,t),dict(hop=hop,path=path,ts=e['ts']))
        for col,group,k in [('src',a,'fanout'),('dst',b,'fanin')]:
            if not group or group==ZERO or e.get('snapshot'):
                continue
            opposite='dst' if col=='src' else 'src'
            n=self.db.execute(f"""SELECT COUNT(DISTINCT {opposite}) FROM paths WHERE chain=? AND token=?
                    AND {col}=? AND ts>=? AND kind!='잔액 관측'""",(self.c,t,group,e['ts']-86400)).fetchone()[0]
            if n>1:
                e[k]=n
        grade,kind,reason=self.rank(e,sweep,kind)
        if sweep:
            reason+=f" · 가스 수신 {e['ts']-gas['ts']}초 뒤"
        self._token_alert(e,track,grade,kind,holder,hop,path,reason,outgoing=outgoing)

    def _token_alert(self,e,*fields,outgoing):
        if e.get('origin'):
            db.put(self.db,'origin:'+self.key(e),e['origin'])
        data=[e,*fields]
        start=self.recent(e['src'],'','핫월렛 출금',e['ts']-900) if outgoing and self.c=='eth' else None
        if start and D(start['amount'])==D('.12'):
            self.db.execute('INSERT OR IGNORE INTO pending VALUES(?,?,?,?,?)',
                            (self.key(e),self.c,e['ts'],start['ts']+900,pack(data)))
        else:
            self.alert(*data)

    def rank(self,e,sweep,kind):
        if e.get('dust'):
            return 'IGNORED',kind,'소량 대량 배포 또는 대조 지갑 4곳 이상에서 같은 미세 잔액 확인'
        if e.get('identity_diff'):
            return 'WATCH',kind,'Alpha 명칭 '+e['identity_diff']+'과 온체인 명칭 불일치 · 평가 보류'
        if e.get('snapshot') and e.get('old_raw')==NA:
            return 'WATCH',kind,'초기 잔액 기준점 · 신규 입금 시점 미확인'
        if sweep:
            return 'CRITICAL',kind,'기준 가스 지급 후 실제 미상장 토큰 출금'
        liquid=(D(e.get('liquidity') or 0)>=D(os.getenv('MIN_LIQUIDITY_USD') or '10000') and
                D(e.get('volume') or 0)>=D(os.getenv('MIN_VOLUME_USD') or '1000'))
        listed=e.get('alpha')=='등록'
        trust=e['src'] in self.labels.get('official',{}).get(self.c+':'+e['token'],[])
        if e.get('sum'):
            return ('CRITICAL' if listed or liquid else 'WATCH','테스트 + 본물량',
                    f"{e['test']} + {e['amount']} = {e['sum']} · 동일 송신자 또는 지정 클러스터")
        if trust:
            return 'HIGH',kind,'등록된 재단·멀티시그 주소에서 직접 입금'
        if e.get('fanout') or e.get('fanin'):
            kind='토큰 분산·집결'
        if (liquid or listed) and D(e.get('usd',0))>=D(os.getenv('MIN_VALUE_USD') or '1000'):
            return 'HIGH',kind,'계약별 시장성과 금액 기준 충족'
        if (e.get('dust') or ('usd' in e and 0<D(e['usd'])<D('0.01') and
                            D(e['amount'])<1 and not e.get('test'))):
            return 'IGNORED',kind,'광범위 배포 또는 극소액 더스팅'
        return 'WATCH',kind,'잔액 검증 완료 · 시장성 또는 귀속 근거 부족'

    def process(self,events,block,ts,block_hash='',*,checkpoint=True):
        """Stage alerts, graph mutations, outbox and checkpoint in the same transaction."""
        try:
            self._commit(events,block,ts,block_hash,checkpoint)
        except BaseException:
            self.__init__(self.db,self.c,self.m)
            raise

    def _commit(self,events,block,ts,block_hash,checkpoint):
        self.height=block
        with self.db:
            if checkpoint:
                cursor=self.db.execute('SELECT cursor FROM chains WHERE chain=?',(self.c,)).fetchone()
                if cursor and cursor[0] is not None:
                    if block<=cursor[0]:
                        return
                    if block!=cursor[0]+1:
                        raise ValueError('비연속 체크포인트')
            # An opening and an accompanying credit describe one signal. A spammer's
            # CPI credit must not create a second, ordinary inbound alert via T2.
            openings=set()
            for e in events:
                if self.c=='solana' and e.get('ata'):
                    ata.record(self,e)
                    if not e.get('existing'):
                        openings.add((e['tx'],e['mint'],e['account']))
                elif self.c=='xrp' and e.get('xrpl'):
                    self.xrpl(e)
                elif e.get('bridge'):
                    self.bridge(e)
                elif e.get('prune'):
                    self.prune(e['src'])
                elif e.get('token'):
                    if openings and (e['tx'],e['token'],e.get('dst_account')) in openings:
                        continue
                    self.token(e)
                else:
                    self.native(e)
            if checkpoint:
                for p in self.db.execute('SELECT * FROM pending WHERE chain=? AND due<=?',(self.c,ts)).fetchall():
                    data=json.loads(p['data'])
                    e=data[0]
                    if not self.m.ready:
                        continue
                    if data[3]==FOREIGN_SWEEP:
                        allowed=('event' in self.roles(e['src']) and self.m.is_foreign(self.c,e['token'],e['asset'])
                                 and not signals.exclude(self.m,self.c,e['token'],e['asset'],e.get('name',''),allow_foreign=True))
                    else:
                        allowed=not self.m.exclude(self.c,e['token'],e['asset'],e.get('name',''))
                    if allowed:
                        self.alert(*data)
                    self.db.execute('DELETE FROM pending WHERE id=?',(p['id'],))
                self.db.execute('INSERT OR REPLACE INTO blocks VALUES(?,?,?,?)',(self.c,block,block_hash,ts))
                self.db.execute('DELETE FROM blocks WHERE chain=? AND n<?',(self.c,block-256))
                self.db.execute("""INSERT INTO chains(chain,cursor,ts) VALUES(?,?,?)
                    ON CONFLICT(chain) DO UPDATE SET cursor=excluded.cursor,ts=excluded.ts""",
                    (self.c,block,now()))
