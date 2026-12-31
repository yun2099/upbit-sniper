"""A bounded finalized-signature audit. Does not advance the Solana block cursor."""
from collections import Counter
from decimal import Decimal as D
import time
from . import ata, db, markets, other, signals
from .config import NA, kst, now, pack
from .engine import Engine
from .providers import Bucket, HTTP

def check(conn,limit=20):
    http=HTTP()
    urls=other._SCANNERS['solana']
    for url in urls:
        http.buckets.setdefault(url.split('/')[2],Bucket(1.25))
    m,failures=markets.refresh(conn,http,True)
    if failures or not m.ready or not m.alpha_ok:
        print('기준 자료 오류 · 판정 중단')
        return 2
    eng=Engine(conn,'solana',m)
    seeds=[a for a in eng.w if eng.roles(a)&ata.HOT]
    if not seeds:
        raise ValueError('시드 없음')
    cfg={'commitment':'finalized'}
    # Retain zero counts so the dashboard can distinguish older, unaudited snapshots.
    stats=Counter(direct=0,sponsored=0)
    rows=[]
    issues=[]
    docs={}
    events=[]
    pending={}
    turn=0
    def fetch(method,params):
        nonlocal turn
        for attempt in range(3):
            for _ in urls:
                url=urls[turn%len(urls)]
                turn+=1
                try:
                    return other._rpc(http,url,method,params,timeout=20),url
                except (RuntimeError,KeyError,TypeError):
                    continue
            if attempt<2:
                time.sleep((16,45)[attempt])
        raise RuntimeError('공개 Solana 응답 미확인')
    start=now()
    tip,_=fetch('getSlot',[cfg])
    def signatures(address,count):
        result,_=fetch('getSignaturesForAddress',[address,dict(cfg,limit=count)])
        return [r for r in result if r['slot']<=tip and r.get('confirmationStatus','finalized')=='finalized']
    def submit(owner,history):
        good=[r for r in history if not r.get('err')]
        for r in good:
            pending[r['signature']]=r['slot']
        rows.append(dict(address=owner,signatures=len(history),successful=len(good),
                         start=min((x['blockTime'] for x in history if x.get('blockTime')),default=None),
                         end=max((x['blockTime'] for x in history if x.get('blockTime')),default=None)))
    for owner in seeds:
        try:
            submit(owner,signatures(owner,limit))
        except RuntimeError:
            issues.append(['서명',owner])
    print('Solana 시드',len(seeds),'고유 성공 서명',len(pending),'Alpha',sum(c=='solana'for c,t in m.alpha),flush=True)
    def collect(watched):
        for tx,slot in sorted(pending.items(),key=lambda kv:kv[1]):
            if tx in docs:
                continue
            try:
                doc,url=fetch('getTransaction',[tx,dict(cfg,encoding='jsonParsed',maxSupportedTransactionVersion=1)])
                if doc['transaction']['signatures'][0]!=tx or doc['slot']!=slot or doc['meta']['err'] is not None:
                    raise ValueError('서명 대조 실패')
                es=other.solana_events(http,url,slot,watched,dict(blockTime=doc['blockTime'],transactions=[doc]))
                docs[tx]=slot
                events.extend((slot,e) for e in es)
                if len(docs)%10==0:
                    print('확정 거래',len(docs),'/',len(pending),'· 429',http.status_counts.get(429,0),flush=True)
            except (TypeError,KeyError,ValueError,RuntimeError,IndexError):
                issues.append(['거래',tx])
    watched=set(seeds)|{a for a in eng.w if 'sol_funded'in eng.roles(a)}
    collect(watched)
    recipients={}
    for slot,e in events:
        if (e['src'] in seeds and not e.get('token') and e['dst'] not in seeds
                and e.get('fresh') is True and D('.002')<=D(e['amount'])<=D('.5')):
            try:
                history=signatures(e['dst'],6)
                if len(history)>5 or not any(r['signature']==e['tx'] for r in history):
                    continue
                info,_=fetch('getAccountInfo',[e['dst'],dict(cfg,encoding='base64',dataSlice=dict(offset=0,length=0))])
                account=info['value']
                if (not account or account['owner']!=other._SYSTEM or account.get('space') or account['executable']):
                    continue
                e.update(nonce=len(history),code=False)
                recipients[e['dst']]=e
                submit(e['dst'],history)
            except (KeyError,TypeError,RuntimeError):
                issues.append(['수신자',e['dst']])
    collect(watched|set(recipients))
    for slot,e in sorted(events,key=lambda x:x[0]):
        if e.get('ata'):
            ata.enrich(http,m,e)
            if e['owner'] in recipients:
                e['activity']=recipients[e['owner']]['nonce']
            eng.process([e],slot,e['ts'],checkpoint=False)
            stats[e['ata_status']]+=1
            if e['ata_status']=='third_party' and e['created']:
                stats['third_party_new']+=1
                if not signals.exclude(m,'solana',e['mint'],e['asset'],e['name']):
                    stats['third_party_unlisted']+=1
        elif not e.get('token') and 'nonce' in e:
            eng.height=slot
            with conn:
                ata.funded(eng,e)
        elif e.get('token') and (e['src'] in recipients or e['dst'] in recipients or
                                'sol_funded' in eng.roles(e['src'])|eng.roles(e['dst'])):
            eng.height=slot
            ata.enrich(http,m,e)
            with conn:
                if ata.movement(eng,e):
                    stats['funded_later']+=1
    summary=dict(start=start,end=now(),slot=tip,limit=limit,seeds=len(seeds),addresses=rows,recipients=len(recipients),
                 transactions=len(docs),selected=len(pending),counts=stats,issues=issues,requests=http.requests,
                 failed=http.failures,http_status=http.status_counts,alpha=sum(c=='solana'for c,t in m.alpha),
                 mint_events=[e for _,e in events if e.get('ata')],rate=str(m.rate or NA))
    with conn:
        db.put(conn,'ata_check',summary)
        db.progress(conn,'solana','Solana ATA',len(docs),len(pending),len(issues),
                    f"시드 {len(seeds)} · 제3자 신규 {stats['third_party_new']} · 본인 서명 미상장 {stats['direct']}"
                    f" · 대납 서명 미상장 {stats['sponsored']}")
    print(kst(),'성공 거래',len(docs),'미확인',len(issues),'ATA',pack(stats),'HTTP',http.requests,http.status_counts,flush=True)
    return 2 if issues else 0
