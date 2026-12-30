"""Supplement current feeds with title/ID evidence from the archive of trading notices."""
from .topup import *
import re

def trade_history():
    h=HTTP()
    h.buckets['api-manager.upbit.com']=Bucket(1.3)
    source=markets.FEEDS['notice'][0].replace('category=all','category=trade')
    rows={}
    try:
        page=1
        while True:
            doc=h.request(source.replace('page=1&',f'page={page}&'))['data']
            for r in doc['notices']:
                rows[r['id']]=dict(id=r['id'],title=r['title'],listed_at=r.get('listed_at'),category=r.get('category'))
            if page>=doc['total_pages']:break
            page+=1
        print('notices',len(rows),'expected',doc['total_count'],'pages',page,flush=True)
        save('trading-notices',dict(ts=now(),rows=list(rows.values()),pages=page,expected=doc['total_count']))
    finally:audit(h,'shared','trading-archive')

if __name__=='__main__':trade_history()

def delist_index():
    """Only use this as a conservative symbol-level veto after current listings and aliases."""
    notes=read('trading-notices')
    assert len(notes['rows'])==notes['expected']
    extra={2028:'EMC2',1423:'MCO',1278:'SERV',1144:'AMP RVR',982:'PAX',962:'POLY NXT',
           914:'BITB BSD CLOAK DYN KORE SYNX TX',265:'AGRS MAID 1ST',251:'FUN RISE',234:'MYST',218:'DGD MTL'}
    multiple={1860:8,1765:3,1557:17,1408:8,1352:7,1266:5,1163:17}
    out={}
    for r in notes['rows']:
        j=r['id'];title=r['title']
        if j==2022 or not re.search(r'거래\s*지원\s*종료',title):continue
        if j in multiple:
            symbols=set(re.findall(r'(?m)^\**\d+\)\s*[^\n(]*\(([A-Z0-9]{2,16})\)',read('notice-'+str(j))['body']))
            assert len(symbols)==multiple[j]
        elif j==2031:
            symbols=set(re.findall(r'\(([A-Z0-9]{2,16})\)',read('notice-2031')['body'].split('**[2021.07.03')[0]))
            assert len(symbols)==24
        elif j in extra:symbols=set(extra[j].split())
        else:
            symbols=set(re.findall(r'\(([A-Z0-9]{2,16})\)',title))
            symbols.update(re.findall(r'\b([A-Z0-9]{2,16})\([가-힣]',title))
            symbols-={'KST','KRW','BTC','USDT','ETH'}
        for sym in sorted(symbols):
            if sym not in out:out[sym]=j
    return out
