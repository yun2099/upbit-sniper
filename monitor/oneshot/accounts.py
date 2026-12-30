"""Read confirmed, paginated public accounts separately from full block cursors."""
from .capture import *
from ..config import units,NA
from urllib.parse import urlencode
from collections import defaultdict
from .. import providers
def call(h,c,method,params):
    return other._try(c,other._SCANNERS[c],lambda url:other._rpc(h,url,method,params))

def xr(h,eng,d,events):
    addresses=set(eng.w)
    hi=d['target']
    lo=hi-1650
    d.update(history_start=lo,lines={},records={},matched={})
    def request(method,**params):
        return other._try('xrp',other._SCANNERS['xrp'],lambda url:other._xrp(h,url,method,**params))
    seen=set()
    for a in sorted(addresses):
        options=dict(account=a,ledger_index_min=lo,ledger_index_max=hi,forward=True,limit=200)
        cnt=0
        while True:
            r=request('account_tx',**options)
            if r['account']!=a or not r.get('validated') or r['ledger_index_min']>lo or r['ledger_index_max']<hi:raise RuntimeError('unvalidated')
            for v in r['transactions']:
                cnt+=1
                if not v.get('validated') or v['hash'] in seen:continue
                seen.add(v['hash'])
                data=v.get('tx_json') or v['tx']
                e=other.xrp_event(v,int(data['date'])+946684800,addresses)
                if e:events.append(dict(e,block=v['ledger_index']))
            if not r.get('marker'):break
            options['marker']=r['marker']
        d['records'][a]=cnt
        if 'hot' not in eng.roles(a):continue
        opts=dict(account=a,ledger_index=hi,limit=400)
        lines=[]
        while True:
            l=request('account_lines',**opts)
            if not l.get('validated') or l['ledger_index']!=hi:raise RuntimeError('account_lines unvalidated')
            lines.extend(l['lines'])
            if not l.get('marker'):break
            opts['marker']=l['marker']
        d['lines'][a]=lines
    d['matched']=len(seen)
    d['first']=int(request('ledger',ledger_index=lo,transactions=False)['ledger']['close_time'])+946684800
    d['last']=int(request('ledger',ledger_index=hi,transactions=False)['ledger']['close_time'])+946684800

def tron(h,eng,d,events):
    lo,hi=d['start'],d['target']
    url=other._SCANNERS['tron'][0]
    def ts(n):
        block=h.request(url+'/walletsolidity/getblockbynum',{'num':n},timeout=30)
        head=block['block_header']['raw_data']
        if head['number']!=n:raise RuntimeError('block mismatch')
        return head['timestamp']
    first,last=ts(lo),ts(hi)
    d.update(first=first//1000,last=last//1000,rows={},calls=[])
    for a in sorted(eng.w):
        for typ in ('','/trc20'):
            rows=[]
            params=dict(only_confirmed='true',limit=200,min_timestamp=first,max_timestamp=last,order_by='block_timestamp,asc')
            while True:
                v=h.request(url+'/v1/accounts/'+a+'/transactions'+typ+'?'+urlencode(params))
                if not v.get('success') or not isinstance(v['data'],list):raise RuntimeError('account query')
                rows+=v['data']
                fp=v.get('meta',{}).get('fingerprint')
                if not fp:break
                if fp==params.get('fingerprint'):raise RuntimeError('fingerprint repeated')
                params.update(fingerprint=fp)
            d['rows'][a+typ]=len(rows)
            save('tron-raw-'+a+('trc' if typ else 'trx'),rows)
            for i,row in enumerate(rows):
                if typ:
                    t=row['token_info']
                    if row['type']!='Transfer' or int(row['value'])<=0:continue
                    events.append(dict(other._event(row['block_timestamp']//1000,row['transaction_id'],1000000+i,row['from'],row['to'],units(row['value'],t['decimals']),t['symbol'],t['address'],verified=False,raw=row['value'],invalid='TRC20 계정 색인 · 과거 잔액 대조 미확인'),block=None))
                else:
                    for k,action in enumerate(row['raw_data']['contract']):
                        if row['ret'][k].get('contractRet')!='SUCCESS':continue
                        args=action['parameter']['value']
                        if action['type']!='TransferContract':
                            if args.get('contract_address'):d['calls'].append([row['txID'],other._tron_address(args['contract_address'])])
                            continue
                        if not args['amount']:continue
                        x,y=map(other._tron_address,[args['owner_address'],args['to_address']])
                        events.append(dict(other._event(row['block_timestamp']//1000,row['txID'],k,x,y,units(args['amount'],6),'TRX'),block=row['blockNumber']))

def sol(h,eng,d,events):
    c='solana'
    aa=set(eng.w)
    lo,hi=d['start'],d['target']
    def get(name,args):
        for i in range(4):
            try:return call(h,c,name,args)
            except RuntimeError:
                if i==3:raise
                time.sleep(10)
    d.update(first=get('getBlockTime',[lo]),last=get('getBlockTime',[hi]),accounts={},sigs={},failed=[],programs={})
    sigs={}
    def one(a):
        cfg=dict(commitment='finalized',limit=1000)
        count=0
        while True:
            rows=get('getSignaturesForAddress',[a,cfg])
            for v in rows:
                if lo<=v['slot']<=hi and v['err'] is None:
                    sigs[v['signature']]=v['slot']
                    count+=1
            if len(rows)<1000 or rows[-1]['slot']<lo:break
            cfg.update(before=rows[-1]['signature'])
        d['sigs'][a]=count
    for a in sorted(aa):one(a)
    print('SOL signatures',len(sigs),flush=True)
    ata=set()
    for a in sorted(aa):
        for pid in sorted(other._SPL):
            try:
                vals=get('getTokenAccountsByOwner',[a,{'programId':pid},{'commitment':'finalized','encoding':'jsonParsed'}])['value']
                d['accounts'][a+':'+pid]=len(vals)
                for item in vals:
                    info=item['account']['data']['parsed']['info']
                    if info['mint'] in other.SOL_MINTS or (c,info['mint']) in eng.m.alpha:ata.add(item['pubkey'])
            except Exception as exc:d['failed'].append([a,str(exc)])
    d['atas']=len(ata)
    for a in sorted(ata):
        try:one(a)
        except Exception as exc:d['failed'].append([a,str(exc)])
    d['matched']=len(sigs)
    print('SOL all signatures',len(sigs),len(ata),flush=True)
    for sig,n in sorted(sigs.items(),key=lambda item:item[1]):
        try:
            tx=get('getTransaction',[sig,{'commitment':'finalized','encoding':'jsonParsed','maxSupportedTransactionVersion':1}])
            if tx['slot']!=n or sig!=tx['transaction']['signatures'][0]:raise RuntimeError('tx mismatch')
            for ins in tx['transaction']['message']['instructions']:
                pid=ins.get('programId')
                d['programs'][pid]=d['programs'].get(pid,0)+1
            arr=other._try(c,other._SCANNERS[c],lambda url:other.solana_events(h,url,n,aa,dict(blockTime=tx['blockTime'],transactions=[tx])))
            events.extend(dict(e,block=n) for e in arr)
        except Exception as exc:d['failed'].append([sig,str(exc)])
        if len(events)%10==0:save('cache-sol',dict(meta=d,events=events,**stats(h)))
def run(c):
    conn=db.connect(initialize=False)
    h=HTTP()
    h.buckets.setdefault('api.mainnet-beta.solana.com',providers.Bucket(2))
    h.buckets.setdefault('solana-rpc.publicnode.com',providers.Bucket(2))
    eng=Engine(conn,c,markets.Markets(conn))
    d=load('targets')[c]
    events=[]
    try:
        {'xrp':xr,'solana':sol,'tron':tron}[c](h,eng,d,events)
        d['complete']=True
    except Exception as exc:
        d['error']=str(exc)
        traceback.print_exc()
    finally:
        d['count']=len(events)
        d.update(stats(h))
        save('account-'+c,d)
        save('events-'+c,events)
        print(c,d['count'],d.get('rows'),d.get('error'),stats(h),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(3) as p:list(p.map(run,sys.argv[1:] or runner.NATIVE))
