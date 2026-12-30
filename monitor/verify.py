"""Integer-only EVM proofs at a specific block. An indexer or symbol never proves a movement."""
from .config import EVM_ADDR, NA, ZERO, units
from .markets import clean

TRANSFER = '0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef'
MC = '0xca11bde05977b3631167028862be2a173976ca11'


def word(n):
    return f'{n:064x}'


def aggregate(calls):
    pos = 32*len(calls)
    offsets,entries = [],[]
    for token, data in calls:
        if not EVM_ADDR.fullmatch(token):
            raise ValueError('invalid contract')
        offsets.append(word(pos))
        n = len(data)//2
        entry = token[2:].zfill(64)+word(1)+word(96)+word(n)+data.ljust(64*((n+31)//32),'0')
        pos += len(entry)//2
        entries.append(entry)
    return '0x82ad56cb'+word(32)+word(len(calls))+''.join(offsets+entries)


def unpack(raw,n):
    buf = bytes.fromhex(raw[2:])
    def integer(pos):
        if pos<0 or pos+32>len(buf):
            raise ValueError('truncated ABI')
        return int.from_bytes(buf[pos:pos+32],'big')
    base = integer(0)
    if integer(base)!=n:
        raise ValueError('Multicall3 count mismatch')
    base+=32
    out=[]
    for i in range(n):
        obj=base+integer(base+32*i)
        data=obj+integer(obj+32)
        out.append(integer(data+32) if integer(obj)==1 and integer(data)==32 else None)
    return out


def balance_data(a):
    return '70a08231'+a[2:].zfill(64)


def batch_balances(rpc,pairs,block):
    data=aggregate([(t,balance_data(a)) for a,t in pairs])
    result=rpc.call('eth_call',[{'to':MC,'data':data},hex(block)])
    return unpack(result,len(pairs))


def string(raw):
    if not raw or raw=='0x':
        return NA
    try:
        b=bytes.fromhex(raw[2:])
        if len(b)==32:
            return b.rstrip(b'\0').decode()
        pos=int.from_bytes(b[:32],'big')
        n=int.from_bytes(b[pos:pos+32],'big')
        if not 0<n<=384 or pos+32+n>len(b):
            return NA
        return b[pos+32:pos+32+n].decode()
    except (UnicodeError,ValueError):
        return NA


def uint(raw):
    return int(raw,16) if raw and raw.startswith('0x') and len(raw)==66 else None


def valid_delta(before,after,supply,net):
    if None in (before,after,supply) or not supply or before<0 or not 0<=after<=supply:
        return False
    return after-before==net


def prove(rpc,e,block,net=None,meta=None):
    """Verify the full block net movement, including same-block pass-throughs.

    For a snapshot proof there is no artificial Transfer, only the measured balance.
    """
    t=e['token']
    snapshot=e.get('snapshot',False)
    accounts=[a for a in dict.fromkeys([e['src'],e['dst']]) if a and a!=ZERO]
    if not accounts or not EVM_ADDR.fullmatch(t):
        raise ValueError('invalid token proof')
    ops=[]
    def read(data,b):
        ops.append(('eth_call',[{'to':t,'data':'0x'+data},hex(b)]))
    if meta is None:
        for d in ['95d89b41','06fdde03','313ce567','18160ddd']:
            read(d,block)
    for a in accounts:
        if not snapshot:
            read(balance_data(a),block-1)
        read(balance_data(a),block)
    vals=iter(rpc.batch(ops,allow_error=True))
    if meta is None:
        sym,name=string(next(vals)),string(next(vals))
        dec,supply=uint(next(vals)),uint(next(vals))
        meta=dict(asset=sym,name=clean(name),decimals=dec,supply_raw=str(supply) if supply is not None else None)
    e.update(meta)
    e['verified']=False
    dec=meta['decimals']
    if dec is None or dec>77 or meta['supply_raw'] is None:
        e['invalid']='decimals 또는 totalSupply 미확인'
        return meta
    supply=int(meta['supply_raw'])
    e['supply']=units(supply,dec)
    e['amount']=units(e['raw'],dec)
    changes={}
    for a in accounts:
        before=uint(next(vals)) if not snapshot else None
        after=uint(next(vals))
        changes[a]=[str(x) if x is not None else NA for x in (before,after)]
        if snapshot:
            good=after is not None and after==int(e['raw']) and 0<after<=supply
        else:
            good=valid_delta(before,after,supply,net.get((t,a),0))
        if not good:
            e['invalid']='Transfer와 블록 전후 잔액·총공급량 불일치 또는 응답 미확인'
    if not snapshot and not any(net.get((t,a),0) for a in accounts):
        e['invalid']='양쪽 순변화 0 · 실제 이동 미확인'
    if not 0<int(e['raw'])<=supply and e['dst']!=ZERO:
        e['invalid']='전송량과 공급량 불일치'
    e['balances']=changes
    e['verified']=not e.get('invalid')
    return meta


def token_meta(rpc,contracts,n):
    data={}
    for i in range(0,len(contracts),35):
        ts=contracts[i:i+35]
        calls=[(t,k) for t in ts for k in ['95d89b41','06fdde03','313ce567','18160ddd']]
        try:
            raw=rpc.call('eth_call',[{'to':MC,'data':aggregate(calls)},hex(n)])
            buf=bytes.fromhex(raw[2:])
            def val(k):
                if k<0 or k+32>len(buf):raise ValueError('ABI')
                return int.from_bytes(buf[k:k+32],'big')
            base=val(0)+32
            if val(base-32)!=len(calls):raise ValueError('call count')
            values=[]
            for j in range(len(calls)):
                start=base+val(base+32*j)
                pos=start+val(start+32)
                length=val(pos)
                if pos+32+length>len(buf):raise ValueError('invalid length')
                values.append('0x'+buf[pos+32:pos+32+length].hex() if val(start) else None)
        except (KeyError,IndexError,RuntimeError,TypeError,ValueError,OverflowError):
            values=[]
            for j in range(0,len(calls),10):values.extend(rpc.batch([('eth_call',[{'to':t,'data':'0x'+d},hex(n)]) for t,d in calls[j:j+10]],allow_error=True))
        for t,s,name,d,supply in zip(ts,values[::4],values[1::4],values[2::4],values[3::4]):
            data[t]=dict(asset=string(s),name=string(name),decimals=uint(d),supply_raw=str(uint(supply)) if uint(supply)!=None else None)
    return data
