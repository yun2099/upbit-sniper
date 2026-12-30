"""Look up deposits in ascending order, keeping only first incoming evidence per contract."""
from .precedent import *
from .alchemy import Client
from datetime import datetime
import math

def history(cli,c,a,ts,hi):
    # No symbol or untrusted free text from upstream, and no cursor persistence.
    params=dict(fromBlock='0x0',toBlock=hex(hi),toAddress=a,category=['erc20'],excludeZeroValue=True,withMetadata=True,order='asc',maxCount='0x3e8')
    if len(ts)<=100:params['contractAddresses']=sorted(ts)
    result={}
    pages=0
    err=''
    last=0
    while True:
        code,err,v=cli.call(c,'alchemy_getAssetTransfers',[params])
        if err!='ok':break
        try:
            for z in v['transfers']:
                t=z['rawContract']['address'].lower()
                b=integer(z['blockNum'])
                src=z['from'].lower()
                tx=z['hash'].lower()
                raw=z['rawContract'].get('value')
                if not (b>=last and b<=hi and z['to'].lower()==a and EVM_ADDR.fullmatch(t) and EVM_ADDR.fullmatch(src) and re.fullmatch('0x[0-9a-f]{64}',tx)):raise ValueError()
                last=b
                if t in result:continue
                stamp=(z.get('metadata') or {}).get('blockTimestamp')
                if raw is None or not stamp:
                    from .history_resolve import resolve
                    raw,tm=resolve(c,tx,a,t,src,b)
                else:
                    raw=integer(raw)
                    tm=int(datetime.fromisoformat(stamp.replace('Z','+00:00')).timestamp())
                if not raw:continue
                result[t]=[b,tm,tx,src,str(raw)]
            pages+=1
            if not v.get('pageKey') or ts<=set(result):break
            if pages>=15:err='cap';break
            params['pageKey']=v['pageKey']
        except Exception as exc:
            err='invalid_'+type(exc).__name__
            break
    if err.startswith('invalid_'):result={}
    return dict(c=c,a=a,ts=now(),target=hi,pages=pages,status=code,error=err,values=result,asked=sorted(ts))

def hist_rows():
    p=OUT/'first-in.jsonl'
    return [json.loads(x)for x in p.open() if x.endswith('\n')]if p.exists() else []
def schedule():
    plan=read('plan')
    priority=set(plan['new']+plan['event'])
    low=set(plan['relay'])
    cg=read('coingecko')['mapping']
    listed={x['market'].split('-')[-1] for x in read('feeds-mid')['markets']}
    found=defaultdict(dict)
    for row in hist_rows():found[row['c'],row['a']].update(row['values'])
    order=[]
    rank=read('ranking-review') if exists('ranking-review') else []
    for c in CHAINS:
        if not exists('verified-'+c) or not exists('dex-'+c):continue
        d=read('verified-'+c)
        md=d['meta']
        ex=read('dex-'+c)
        hi=d['block']
        keys=set(potential(c))
        ctr=read('controls-'+c)['controls'] if exists('controls-'+c) else {}
        fixed={t for t,(n,a,b)in ctr.items()if a and a==b and int(a)}
        keys={k for k in keys if k[1]not in fixed}
        for a,t,v,n in d['values']:
            if a in plan['hot'][c] and t in md and v and int(v) and t not in fixed and not classify(md[t]) and md[t]['asset'].upper() not in listed|markets.WRAPPED:keys.add((a,t))
        rel=defaultdict(set)
        importance=defaultdict(float)
        count=Counter(t for a,t in keys)
        for a,t,v,n in d['values']:
            if (a,t) not in keys and not (a in plan['event'] and v and int(v)) or t in found[c,a] or t not in md:continue
            dec=md[t]['decimals']
            supply=md[t]['supply_raw']
            if dec is None or dec>77 or not supply or int(v)>int(supply):continue
            dex=ex.get(t,{})
            val=float(Decimal(units(v,dec))*Decimal(dex.get('price','0')))
            score=(150 if a in priority else 0)+(80 if a in low else 0)+(60 if t in cg[c] else 0)+(20 if count[t]<4 else 0)+min(110,math.log10(1+val)*25)
            if md[t]['asset'].upper() in ('LOCUS','STC'):score+=450
            if a in plan['hot'][c]:score-=50
            if a in plan['new']:score+=90
            if val>20 or md[t]['asset'].upper() in ('CRETA','ZEN','TIKTOK'):score+=450
            if any(x[0]==c and x[1]==a and x[2]==t for x in rank):score+=700
            if a in plan['event']:score+=3000
            importance[a]=max(importance[a],score)
            rel[a].add(t)
        for a,ts in rel.items():
            order.append((importance[a]+min(17,len(ts)),c,a,ts,hi))
    return sorted(order,reverse=True)
def run(limit,interval):
    cli=Client()
    cli.rate=Bucket(1/interval)
    jobs=schedule()
    failed=Counter()
    processed=set()
    for row in hist_rows():
        if row['error']=='ok':processed.update((row['c'],row['a'],t)for t in row.get('asked',[]))
        if row['error'] in ('rpc_-32601','rpc_-32600'):failed[row['c']]+=1
    print(kst(),'scheduled',len(jobs),flush=True)
    with (OUT/'first-in.jsonl').open('a',buffering=1)as out:
        n=0
        for score,c,a,ts,hi in jobs:
            if (OUT/'hold-history').exists():break
            if failed[c]>=2:continue
            todo={t for t in ts if (c,a,t) not in processed}
            if not todo:continue
            if len(todo)>100:
                priority={r[2] for r in read('ranking-review') if r[0]==c and r[1]==a}
                todo=set(sorted(todo,key=lambda t:(t not in priority,t))[:100])
            row=history(cli,c,a,todo,hi)
            if row['status']==0:row=history(cli,c,a,todo,hi)
            if row['error']!='ok':failed[c]+=1
            print(pack(row),file=out)
            if n<8 or n%10==0 or row['error']!='ok':print(kst(),n,c,row['status'],row['error'],row['pages'],len(row['values']),len(todo),flush=True)
            n+=1
            if row['status'] in (401,402,403,429) or row['error']=='rpc_429' or n>=limit:break
if __name__=='__main__':run(int(sys.argv[1]),float(sys.argv[2]))
