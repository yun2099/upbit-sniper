"""Respect the account throughput budget after the token inventory phase has drained."""
from .transfers import *
def run_batch():
    assert 'finished' in (OUT/'scan.log').read_text()
    cli=Client()
    cli.rate=Bucket(1.95)
    em=threading.Lock()
    done=Counter()
    blocked=Counter()
    prior=set()
    for r in hist_rows():
        if r['error']=='ok':prior.update((r['c'],r['a'],t)for t in r['asked'])
    jobs=[]
    for score,c,a,ts,hi in schedule():
        tt=sorted(t for t in ts if (c,a,t)not in prior)
        for g in chunks(tt,100):jobs.append((c,a,set(g),hi))
    print('scheduled',len(jobs),sum(len(t)for c,a,t,n in jobs),kst(),flush=True)
    with (OUT/'first-in.jsonl').open('a',buffering=1)as fd:
        def work(job):
            c,a,ts,hi=job
            if blocked[c]>=3 or blocked['all']:return
            row=history(cli,c,a,ts,hi)
            if row['status']==0 or row['error']=='rpc_429':
                row=history(cli,c,a,ts,hi)
            with em:
                if row['error']in('rpc_-32601','rpc_-32602'):blocked[c]+=1
                if row['status']in(401,402,403,429) or row['error']=='rpc_429':blocked['all']+=1
                print(pack(row),file=fd)
                done['jobs']+=1;done['requested']+=len(ts);done['found']+=len(row['values'])
                if done['jobs']%100==0 or row['error']!='ok':print(kst(),c,row['error'],done,flush=True)
        with ThreadPoolExecutor(3)as pool:list(pool.map(work,jobs))
    print(kst(),'completed',done,blocked,flush=True)
if __name__=='__main__':run_batch()
