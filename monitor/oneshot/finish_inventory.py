"""Close the bounded inventory plan, then use the available CU for archived transfers."""
from .alchemy import scan as scan_inventory
from .history_batch import run_batch
from .period import extra,recover
from .clear_net import clear
from .inventory_checks import *
from .alchemy import Client

def continue_coverage(tag):
    related=read('plan')
    extra(tag)
    scan_inventory('additional')
    rem=set()
    done={(r['c'],r['a'])for r in inventories()if r['complete']}
    for c,aa in read('additional').items():
        for a in related['pri'][c]+related['rest'][c]+aa:
            if (c,a)not in done:rem.add((c,a))
    if rem:
        print('retry coverage',len(rem),flush=True)
        save('retry-catalog',{c:sorted(a for k,a in rem if k==c) for c in CHAINS})
        scan_inventory('retry-catalog')
def archive(tag):
    cli=Client()
    cli.rate=Bucket(6.6)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda c:recover(c,tag,cli),CHAINS[:8]))
    cli.f.close()
    with ThreadPoolExecutor(4)as pool:list(pool.map(lambda c:clear(c,tag),CORE))
def go(tag):
    if tag=='last':
        while 'finished' not in (OUT/'scan.log').read_text():time.sleep(3)
        if 'additional' not in (OUT/'period-last.log').read_text():raise RuntimeError('graph not ready')
        (OUT/'hold-history').touch()
        time.sleep(9)
    continue_coverage(tag)
    with ThreadPoolExecutor(2)as pool:
        jobs=[pool.submit(check,'additional-'+tag),pool.submit(archive,tag)]
        for task in jobs:task.result()
    print(kst(),'inventory complete',len(inventories()),flush=True)
    run_batch()
if __name__=='__main__':go(sys.argv[1])
