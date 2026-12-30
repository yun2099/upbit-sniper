"""Rebuild the deduplicated full path from the initial cutoff through the latest segment."""
from .recover_delta import *
from .followup_graph import analyze
def worker(c,tag):
    analyze(c,tag)
    if not exists('flow-'+tag+'-'+c):return
    if c in ('eth','base'):
        recover(c,tag)
    else:
        net_check(c,tag)
        if c in ('arb','bsc'):recover(c,tag)
def extra(tag):
    p=read('plan')
    new=set()
    for c in CORE:
        d=read('flow-'+tag+'-'+c)
        new.update(d['new'])
        new.update(d['active'])
    aa={c:sorted(new-set(p['pri'][c])-set(p['rest'][c])) for c in CHAINS}
    save('additional',aa)
    print(kst(),'additional',len(new),sum(map(len,aa.values())),flush=True)
if __name__=='__main__':
    tag=sys.argv[1]
    if len(sys.argv)>2 and sys.argv[2]=='catch':collect(tag,sys.argv[3])
    with ThreadPoolExecutor(8)as p:
        jobs=[p.submit(worker,c,tag)for c in CORE]
        for j in jobs:
            try:j.result()
            except Exception as e:print(type(e).__name__,traceback.extract_tb(e.__traceback__)[-1].lineno,flush=True)
    extra(tag)
