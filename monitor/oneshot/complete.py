from .enrich import *
from .accounts import call
from .. import providers
from .proofs import contract_check
from urllib.parse import urlencode
def sol():
    c='solana'
    h=HTTP()
    urls=other._SCANNERS[c]
    for url in urls:h.buckets.setdefault(url.split('/')[2],providers.Bucket(1.7))
    owners=db.wallets(db.connect(initialize=False),c,False)
    ata={}
    n=load('targets')[c]['target']
    cfg=dict(encoding='jsonParsed',commitment='finalized')
    state={}
    problems=[]
    for a in owners:
        for pid in other._SPL:
            try:
                doc=call(h,c,'getTokenAccountsByOwner',[a,{'programId':pid},cfg])
                for v in doc['value']:ata[v['pubkey']]=v['account']['data']['parsed']['info']['mint']
            except Exception as e:problems.append([a,str(e)])
    save('sol-token-accounts',ata)
    aa=list(owners)+sorted(ata)
    sigs={}
    def check(j):
        src=urls[j:]+urls[:j]
        for a in aa[j::2]:
            opt={'commitment':'finalized','limit':100}
            while True:
                try:
                    vs=other._try(c,src,lambda u:other._rpc(h,u,'getSignaturesForAddress',[a,opt]))
                    for x in vs:
                        if x.get('blockTime',0) and x['blockTime']>=START and not x['err'] and x['slot']<=n:sigs[x['signature']]=x
                    if len(vs)<100 or (vs[-1].get('blockTime') or 0)<START:break
                    opt['before']=vs[-1]['signature']
                except Exception as e:
                    if all(h.cooldown.get(u.split('/')[2],0)>time.monotonic() for u in src):
                        time.sleep(16);continue
                    problems.append([a,str(e)])
                    break
            state[a]=1
            if len(state)%60==0:print('SOL',len(state),len(sigs),len(problems),flush=True)
    with ThreadPoolExecutor(2) as p:list(p.map(check,range(2)))
    events=[]
    for sig,x in sorted(sigs.items(),key=lambda kv:kv[1]['slot']):
        try:
            tx=call(h,c,'getTransaction',[sig,dict(cfg,maxSupportedTransactionVersion=1)])
            if tx['slot']!=x['slot'] or tx['transaction']['signatures'][0]!=sig:raise RuntimeError('slot mismatch')
            es=other._try(c,urls,lambda url:other.solana_events(h,url,x['slot'],set(owners),dict(blockTime=tx['blockTime'],transactions=[tx])))
            events.extend(dict(e,block=x['slot']) for e in es)
        except Exception as e:problems.append([sig,str(e)])
    save('sol-full-data',events)
    save('sol-full',dict(**stats(h),status=h.status_counts,high=n,issues=problems,accounts=len(aa),signatures=len(sigs),matched=len(events)))
def tron():
    h=HTTP()
    addr=next(iter(db.wallets(db.connect(initialize=False),'tron',False)))
    t=load('account-tron')
    out=[]
    for suffix in ('','/trc20'):
        param=dict(limit=200,only_confirmed='true',min_timestamp=START*1000,max_timestamp=t['last']*1000,order_by='block_timestamp,asc')
        while True:
            v=h.request('https://api.trongrid.io/v1/accounts/'+addr+'/transactions'+suffix+'?'+urlencode(param))
            if not v['success']:raise RuntimeError('tron')
            out.extend(v['data'])
            nextpage=v.get('meta',{}).get('fingerprint')
            if not nextpage:break
            param['fingerprint']=nextpage
    save('trongrid-data',out)
    save('trongrid',dict(**stats(h),counts=Counter((x.get('raw_data') or {'contract':[dict(type='TRC20')]})['contract'][0]['type'] for x in out)))
def aux():
    h=HTTP()
    rpc=RPC('bsc',h)
    rpc.urls=['https://bsc.drpc.org','https://bsc-mainnet.public.blastapi.io']+rpc.urls
    n=load('targets')['bsc']['target']
    tx,logs=parse(load('bsc-final-data'))
    aa=sorted({t['to'] for t in tx.values() if t['from'].startswith('0x0a93ca')})
    out={}
    for a in aa:
        try:
            out[a]=[integer(rpc.call('eth_getTransactionCount',[a,hex(n)])),rpc.call('eth_getCode',[a,hex(n)])!='0x']
        except Exception as e:print(str(e),flush=True)
    save('bsc-profiles',dict(**stats(h),profiles=out))
    m=markets.Markets(db.connect(initialize=False))
    pairs={(a,t):v for a,t,v,old in load('extra-eth-data') if v and v!='0' and old and v!=old}
    meta=load('detail-eth-meta')
    plus={(a,t):v for (a,t),v in pairs.items() if not meta[t]['exclude']}
    contract_check('eth',aa=plus,tag='changed')
    h=HTTP()
    x=load('initial-data')
    notices=x['notice'][:]
    for i in range(2,6):
        try:
            z=h.request(markets.FEEDS['notice'][0].replace('page=1&','page='+str(i)+'&'))
            notices.extend(z['data']['notices'])
        except Exception:break
    save('notices-data',notices)
    save('notices',dict(**stats(h),count=len(notices)))
if __name__=='__main__':
    with ThreadPoolExecutor(3) as p:
        jobs=[p.submit(f) for f in (sol,tron,aux)]
        for f in jobs:f.result()
