"""Two bounded follow-ups to the common scan, recorded separately in all views."""
from .alchemy_ledger import *
def extra_data(q,m,add,gs):
    follow=read('lista-follow')
    c,a,t=follow['c'],follow['a'],follow['t']
    token=follow['meta']
    dec=token['decimals']
    p=follow['price']
    assert p['symbol']==token['asset']=='LISTA' and identify(m,c,t,token)[0]=='보류'
    first=follow['first']
    start,end=follow['rows']
    assert (start['dst']==a==end['src'] and start['raw']==end['raw'] and start['ok'] and end['ok']
            and start['n']<=follow['end']<end['n'] and follow['positions'][str(follow['n'])]==follow['index']=='0')
    qty=units(start['raw'],dec)
    krw=format(D(qty)*D(p['price'])*m.rate,'.2f')
    frows=[]
    for x in follow['rows']:
        frows.append(dict(chain=c,asset=token['asset'],token=t,block=x['n'],kst=kst(x['ts']),tx=x['tx'],src=x['src'],dst=x['dst'],amount=qty,
              proof='영수증·양측 잔액 일치',decimals=dec,totalSupply_raw=token['supply_raw'],sender_type=follow['kind'] if x==start else follow['owner'],
              src_before=units(x['balances'][x['src']][0],dec),src_after=units(x['balances'][x['src']][1],dec),
              dst_before=units(x['balances'][x['dst']][0],dec),dst_after=units(x['balances'][x['dst']][1],dec),
              price_usd=p['price'],liquidity_usd=p['liquidity'],volume_24h_usd=p['volume'],price_time=kst(p['ts']),transit_krw=krw,
              wallet=a,first_in_kst=kst(first[1]),first_sender=first[3],first_tx=first[2],first_sender_type=follow['first_sender'],
              asof=kst(follow['ts']),final_block=follow['n'],final_quantity='0',reason='고활동 주소에서 이전과 같은 송신자·목적지로 전액 재이동 · 업비트 가스 지급 연결 미확인'))
    write('lista_followup',frows)
    receipt=dict(end,asset='LISTA',amount=qty,token=t,idx=-3,name=token['name'],proof='영수증·양측 잔액 일치',nonce=follow['nonce'],supply=token['supply_raw'])
    add(q,c,receipt,'상한 후 개별 추적 · LISTA 전량 이동','T1',1,frows[-1]['reason'],end['ts']-start['ts'],start['src']+' → '+a+' → '+end['dst'])
    v=read('flow-window-eth'); ev=read('evidence-eth')
    matched=set()
    extra=[]
    for l in sorted(v['logs'],key=lambda x:(x['ts'],x['idx'])):
        w=l['src'];gas=v['gas'][w];meta=v['md'][l['token']]
        gap=l['ts']-gas['ts']
        proof=ev[l['tx']+'-'+str(l['idx'])]
        category,reason=identify(m,'eth',l['token'],meta)
        assert 0<=gap<=300 and proof['state']=='ok' and check_amount(meta,l['raw']) and category=='기지원'
        amount=units(l['raw'],meta['decimals'])
        first_hit=w not in matched
        if first_hit:
            matched.add(w)
            gs.append(dict(chain='eth',wallet=w,gas_tx=gas['hash'],gas_kst=kst(gas['ts']),gas=gas['amount'],sweep_tx=l['tx'],kst=kst(l['ts']),seconds=gap,
                           asset=meta['asset'],token=l['token'],amount=amount,recipient=l['dst'],category=category,proof=proof['state'],scope='상한 직전 지급 추적'))
        extra.append(dict(wallet=w,gas_tx=gas['hash'],gas_kst=kst(gas['ts']),seconds=gap,token=l['token'],asset=meta['asset'],amount=amount,
                          kst=kst(l['ts']),tx=l['tx'],block=l['n'],dst=l['dst'],proof=proof['state'],category=category,linked=int(first_hit),balances=pack(proof['balances'])))
        add(q,'eth',dict(l,**proof,asset=meta['asset'],amount=amount,proof='ok'),'상한 후 지급 추적' if first_hit else '추가 전송 · 중복 연결 제외','T1',1,reason,gap)
    for w,gas in v['gas'].items():
        if w not in matched:extra.append(dict(wallet=w,gas_tx=gas['hash'],gas_kst=kst(gas['ts']),linked=0,proof='300초 내 후속 전송 미확인'))
    write('pending_gas_followup',extra)
    save('extensions',dict(lista=frows,gas=len(v['gas']),matched=len(matched),txs=len(v['logs']),end=v['end'],ts=v['ts'],krw=krw,assets=Counter(x['asset'] for x in extra if x['linked'])))
