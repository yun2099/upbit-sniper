"""Check ETH gas payments near the period boundary with a full observation window."""
from .alchemy_case import *
from .recover_delta import recover
from .clear_net import clear
from .alchemy import Client
from .followup_graph import validate_receipts

def follow(tag):
    c='eth'
    d=read('flow-'+tag+'-'+c)
    bound=read('tips-'+tag)[c]
    with (EX/'gas_sweeps.csv').open(encoding='utf-8-sig') as fp:
        used={x['gas_tx'] for x in csv.DictReader(fp)}
    gas={v['to']:v for v in d['native']if v['kind']=='가스 지급' and v['hash']not in used}
    h=HTTP()
    rpc=public(c,h)
    try:
        hi=integer(rpc.call('eth_blockNumber',[]))-EVM[c]['confirm']
        nb=rpc.call('eth_getBlockByNumber',[hex(hi),False])
        assert integer(nb['timestamp'])>=max(r['ts']for r in gas.values())+300
        rows=slice_query(h,c,list(gas),bound['target']+1,hi,True)
        assert rows[0]['header']['parentHash']==bound['hash'] and rows[-1]['header']['hash']==nb['hash']
        assert all(x['header']['hash']==y['header']['parentHash'] for x,y in zip(rows,rows[1:]))
        tx,logs=parse(rows,0)
        issues=[]
        ok=validate_receipts(rpc,tx,issues)
        if issues:raise RuntimeError('receipt')
        selected=[]
        for l in logs.values():
            a=l['src']
            if a not in gas or l['tx']not in ok or ok[l['tx']]['from']!=a or l['ts']-gas[a]['ts']>300:continue
            assert any(z['idx']==l['idx']and z['src']==a and z['token']==l['token']and z['raw']==l['raw'] for z in parse_logs(ok[l['tx']]['logs'])[0])
            selected.append(l)
        md=token_meta(rpc,sorted(set(x['token']for x in selected)),hi)
        save('flow-window-eth',dict(logs=selected,gas=gas,md=md,end=hi,ts=integer(nb['timestamp']),start=bound['target']+1,hash=nb['hash']))
    finally:audit(h,c,'window-close')
    cli=Client()
    cli.rate=Bucket(3)
    try:recover(c,'window',cli)
    finally:cli.f.close()
    clear(c,'window')
    print('ETH extension',len(gas),len(selected),len({x['src']for x in selected}),flush=True)
if __name__=='__main__':follow(sys.argv[1])
