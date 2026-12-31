"""Read confirmed blocks; resolve complete evidence before committing the next cursor."""
from collections import Counter, defaultdict
from decimal import Decimal
from . import ata, bithumb, db, other
from .chains import EVM
from .config import CORE, EVM_ADDR, NA, ZERO, now, setting, units
from .engine import DIRECT,FUNDS,Engine
from .verify import TRANSFER, prove, uint


def integer(value):
    return int(value,16) if isinstance(value,str) and value.startswith('0x') else int(value)


def parse_logs(logs):
    out=[]
    net=Counter()
    sent=Counter()
    seen=set()
    for x in logs:
        topics=x.get('topics') or []
        if (len(topics)!=3 or topics[0]!=TRANSFER or len(x.get('data',''))!=66 or
            x.get('removed') or not all(len(t)==66 for t in topics)):
            continue
        raw=integer(x['data'])
        if raw<=0:
            continue
        t=x['address'].lower()
        a,b=('0x'+v[-40:].lower() for v in topics[1:])
        tx=x['transactionHash'].lower()
        idx=integer(x.get('logIndex') if x.get('logIndex')!='0x' else 0)
        if (tx,idx) in seen:
            continue
        seen.add((tx,idx))
        net[t,b]+=raw
        net[t,a]-=raw
        sent[t,tx,a]+=1
        out.append(dict(tx=tx,idx=idx,src=a,dst=b,raw=str(raw),token=t,amount=NA))
    for e in out:
        e['batch_size']=sent[e['token'],e['tx'],e['src']]
    return out,net


def prior_sender(rpc,address,token,raw,b):
    """For a new 0.12 receiver only. Require a real historical log for the reverse leg."""
    try:
        doc=rpc.http.request('https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api?'
                f'module=account&action=tokentx&address={address}&contractaddress={token}&'
                f'endblock={b-1}&sort=desc&page=1&offset=100')
        for v in doc['result']:
            if (v['to'].lower()!=address or v['contractAddress'].lower()!=token or
                    v['value']!=raw or int(v['blockNumber'])>=b):
                continue
            r=rpc.call('eth_getTransactionReceipt',[v['hash']])
            if integer(r['status'])!=1:
                continue
            return next((l['src'] for l in parse_logs(r['logs'])[0]
                         if l['token']==token and l['dst']==address and l['raw']==raw),None)
    except (KeyError,ValueError,TypeError,RuntimeError):
        return None


def bridge_amount(rpc,c,d,n):
    if d.get('asset')=='native' and d.get('amount',NA)!=NA:
        d['asset']=EVM[c]['native']
    if d.get('raw_amount',NA)==NA or d.get('amount',NA)!=NA:
        return
    asset=d.get('asset','')
    if asset.lower() in ('native',ZERO,'0x'+'e'*40):
        d.update(asset=EVM[c]['native'],amount=units(d['raw_amount']))
    elif EVM_ADDR.fullmatch(asset):
        try:
            dec=uint(rpc.call('eth_call',[{'to':asset,'data':'0x313ce567'},hex(n)]))
            if dec is not None and dec<=77:
                d['amount']=units(d['raw_amount'],dec)
        except (RuntimeError,ValueError):
            pass


def evm_events(rpc,eng,block,logs):
    from .bridges import parse_bridge,is_bridge
    eng.sync_reverse()
    c=eng.c
    n,ts=integer(block['number']),integer(block['timestamp'])
    rows,net=parse_logs(logs)
    txs={x['hash'].lower():x for x in block['transactions']}
    watched=set(eng.w)
    active={a for a,roles in eng.w.items() if set(roles)&(DIRECT|{'relay',bithumb.EVENT,bithumb.WATCH})}
    token_only=set(eng.tokens)
    parts=defaultdict(list)
    # Discover potential recipients in transaction order, including same-block hops.
    possible=set(watched)|{a for a,t in token_only}
    for key,x in txs.items():
        a=(x.get('from') or '').lower()
        b=(x.get('to') or '').lower()
        if a in possible and EVM_ADDR.fullmatch(b) and integer(x['value'])>0:
            possible.add(b)
    for e in rows:
        parts[e['tx']].append(e)
        if e['tx'] not in txs:
            raise RuntimeError('log/block transaction mismatch')
    ordered=[]
    need_receipts=[]
    profile=set()
    candidates=set(active)|{a for a in possible if a not in watched and a not in {v[0] for v in token_only}}
    bridge_watch={v[0] for v in token_only}
    # A top-up earlier in the same block changes the denominator for BT.
    bt_events={a for a,roles in eng.w.items() if bithumb.EVENT in roles}
    senders={a for x in txs.values() if (a:=(x.get('from') or '').lower()) in bt_events
             and integer(x['value'])}
    for tx_index,(tx,x) in enumerate(txs.items()):
        a=(x.get('from') or '').lower()
        b=(x.get('to') or '').lower()
        val=integer(x['value'])
        simple=x.get('input','0x') in ('','0x','0x0')
        if a in senders or (b in senders and val) or (a in possible and b and (val or (not simple and (a in candidates or a in bridge_watch)))):
            need_receipts.append(tx)
            if val and a in possible:
                profile.add(b)
            ordered.append(dict(ts=ts,tx=tx,idx=-1,tx_index=tx_index,src=a,dst=b,asset=EVM[c]['native'],
                                token='',amount=units(val),native=True,simple=simple))
        for e in sorted(parts[tx],key=lambda e:e['idx']):
            src,dst,t=e['src'],e['dst'],e['token']
            out=src in candidates or (src,t) in token_only
            if not out and dst not in candidates and (dst,t) not in token_only:
                continue
            if out and dst not in candidates and dst!=ZERO:
                token_only.add((dst,t))
                profile.add(dst)
            ordered.append(dict(e,ts=ts,tx_from=a))
    receipts={}
    for j in range(0,len(need_receipts),12):
        keys=need_receipts[j:j+12]
        docs=rpc.batch([('eth_getTransactionReceipt',[h]) for h in keys])
        for tx,r in zip(keys,docs):
            if r['blockHash'].lower()!=block['hash'].lower() or r['transactionHash'].lower()!=tx:
                raise RuntimeError('receipt/block mismatch')
            receipts[tx]=r
    prof={}
    accounts=sorted(a for a in profile if a not in eng.blocked and EVM_ADDR.fullmatch(a))
    for j in range(0,len(accounts),8):
        chunk=accounts[j:j+8]
        data=rpc.batch([(k,[a,hex(n)]) for a in chunk for k in ('eth_getTransactionCount','eth_getCode')])
        for a,nonce,code in zip(chunk,data[::2],data[1::2]):
            prof[a]=dict(nonce=integer(nonce),code=code!='0x')
    result=[]
    meta={}
    refunds=set()
    native_balances={a:integer(rpc.call('eth_getBalance',[a,hex(n-1)])) for a in senders}
    for e in ordered:
        a,b,tx=e['src'],e['dst'],e['tx']
        e.update(prof.get(b,{}))
        e['router']=is_bridge(c,b)
        if e.get('native'):
            r=receipts[tx]
            success=integer(r['status'])==1
            if a in native_balances:
                e['native_before']=units(native_balances[a])
                price=r.get('effectiveGasPrice') or txs[tx].get('gasPrice') or 0
                native_balances[a]-=integer(r.get('gasUsed',0))*integer(price)
                # OP-style receipts charge a separate L1 data fee.
                native_balances[a]-=integer(r.get('l1Fee') or 0)
                if success:
                    native_balances[a]-=integer(txs[tx]['value'])
            if not success:
                continue
            if b in native_balances:
                native_balances[b]+=integer(txs[tx]['value'])
            if a not in possible or not b:
                continue
            if not e['simple'] or e['router']:
                bridge=parse_bridge(c,txs[tx],r,set(eng.m.networks))
                if bridge:
                    bridge_amount(rpc,c,bridge,n)
                    if not eng.m.ready:
                        bridge['supported']=None
                    if eng.roles(a)&FUNDS:
                        e['router']=True
                    else:
                        result.append(dict(e,bridge=bridge))
                        continue
                elif a in candidates or a in bridge_watch:
                    sent=any(z['src']==a for z in parts[tx])
                    received=any(z['dst']==a for z in parts[tx])
                    nft=any(len(l.get('topics',[]))==4 and l['topics'][0]==TRANSFER for l in r['logs'])
                    approval=txs[tx].get('input','')[:10].lower()=='0x095ea7b3'
                    if nft or (sent and received) or (not sent and not approval and not received):
                        result.append(dict(e,prune=True))
            if Decimal(e['amount'])>0:
                if c=='eth' and Decimal(e['amount'])==Decimal('.12'):
                    refunds.add(b)
                result.append(e)
            continue
        token=e['token']
        meta[token]=prove(rpc,e,n,net,meta.get(token))
        if e.get('verified') and e.get('batch_size',0)>=50 and Decimal(e['amount'])<=1:
            e['dust']=True
        if c=='eth' and e.get('verified'):
            gas=eng.recent(a,'','핫월렛 출금',ts-900)
            if a in refunds or (gas and Decimal(gas['amount'])==Decimal('.12')):
                e['origin']=prior_sender(rpc,a,token,e['raw'],n)
        eng.m.decorate(rpc.http,c,e,allow_foreign='event' in (eng.roles(a)|eng.roles(b)))
        if eng.roles(b) & {bithumb.EVENT,bithumb.WATCH} and e.get('verified'):
            eng.m.check_identity(c,e)
        result.append(e)
    return result


def evm_range(rpc,eng,start,end):
    """Chunking limits RAM and lets slow networks resume from the last good block."""
    prev=eng.db.execute('SELECT hash FROM blocks WHERE chain=? AND n=?',(eng.c,start-1)).fetchone()
    prev=prev[0] if prev else None
    chunk=1 if eng.c=='etc' else setting('BLOCK_BATCH',8,1,32)
    for lo in range(start,end+1,chunk):
        hi=min(end,lo+chunk-1)
        blocks=rpc.batch([('eth_getBlockByNumber',[hex(i),True]) for i in range(lo,hi+1)])
        logs=defaultdict(list)
        for x in rpc.get_logs(lo,hi,TRANSFER):
            if x.get('removed') or not lo<=integer(x['blockNumber'])<=hi:
                raise RuntimeError('removed or unexpected log')
            logs[integer(x['blockNumber'])].append(x)
        for n,block in zip(range(lo,hi+1),blocks):
            if not block or integer(block['number'])!=n or not isinstance(block['transactions'],list):
                raise RuntimeError('incomplete block')
            if prev and block['parentHash'].lower()!=prev.lower():
                raise RuntimeError('블록 부모 해시 불일치 · 재구성 확인 필요')
            if any(l.get('blockHash',block['hash']).lower()!=block['hash'].lower() for l in logs[n]):
                raise RuntimeError('Transfer blockHash mismatch')
            events=evm_events(rpc,eng,block,logs[n])
            eng.process(events,n,integer(block['timestamp']),block['hash'])
            prev=block['hash']


def other_range(http,eng,start,end):
    c=eng.c
    for n in range(start,end+1):
        events=other.scan(c,http,n,set(eng.w)|{a for a,t in eng.tokens})
        for e in events:
            if c=='solana' and e.get('ata'):
                ata.enrich(http,eng.m,e)
                if not eng.roles(e['owner'])&ata.HOT and e['feePayer']==e['owner']:
                    try:
                        count,program=other.profile(c,http,e['owner'])
                        e['activity']=count if not program else 51
                    except RuntimeError:
                        e['activity']=51
                continue
            if e.get('xrpl')=='TrustSet':
                continue
            if e['src'] in eng.w or (e['src'],e.get('token','')) in eng.tokens:
                if e['dst'] not in eng.blocked and (not e.get('token') or
                        (e.get('verified') and not eng.m.exclude(c,e['token'],e['asset']))):
                    try:
                        e['nonce'],e['code']=other.profile(c,http,e['dst'])
                    except RuntimeError:
                        e.update(nonce=None,code=None,profile_error=True)
            if e.get('token'):
                item=eng.m.alpha.get((c,e['token']))
                if item and e['asset'] in ('SPL','TRC20',NA):
                    e.update(asset=item['symbol'],name=item.get('name',NA))
                eng.m.decorate(http,c,e,allow_foreign='event' in (eng.roles(e['src'])|eng.roles(e['dst'])))
        eng.process(events,n,max((e['ts'] for e in events),default=now()))
