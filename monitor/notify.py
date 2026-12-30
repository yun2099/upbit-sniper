"""Durable channel outbox. No network send without explicit credentials."""
import json
import os
from .config import kst, now, NA
from .providers import HTTP


def channels():
    if os.getenv('TELEGRAM_BOT_TOKEN') and os.getenv('TELEGRAM_CHAT_ID'):
        yield 'telegram'
    if os.getenv('DISCORD_WEBHOOK_URL'):
        yield 'discord'


def queue(conn,key,grade):
    if grade=='IGNORED' or grade not in os.getenv('ALERT_GRADES','CRITICAL,HIGH,WATCH').upper().split(','):
        return
    for name in channels():
        conn.execute("INSERT OR IGNORE INTO delivery VALUES(?,?,'pending',0,?)",(key,name,now()))


def text(row):
    r=dict(row)
    d=json.loads(r['detail'])
    dst=''
    if d.get('destination'):
        dst=f"\n{d.get('name',NA)} → {d['destination']} · {d.get('recipient',NA)}"
    return (f"[{r['grade']}] {r['chain']} · {r['track']} · {r['kind']}\n"
            f"{kst(r['ts'])} KST\n{r['name']} ({r['symbol']}) {r['amount']} · 명목 KRW {r['krw']}\n"
            f"DEX 유동성 USD {r['liquidity']} · 24h USD {r['volume']} · Alpha {r['alpha']}\n"
            f"계약 {r['token']}\n{r['hop']}홉 {r['path']}{dst}\n{r['reason']}\n{r['link']}")


def flush(conn,http=None):
    http=http or HTTP()
    for channel in channels():
        items=conn.execute("""SELECT a.*,d.tries FROM delivery d JOIN alerts a ON d.id=a.id
            WHERE d.channel=? AND d.status='pending' AND d.due<=? AND a.grade!='IGNORED'
            ORDER BY CASE a.grade WHEN 'CRITICAL' THEN 1 WHEN 'HIGH' THEN 2 ELSE 3 END,a.ts LIMIT 30""",
            (channel,now())).fetchall()
        for a in items:
            with conn:
                n=conn.execute("""UPDATE delivery SET due=?,tries=tries+1 WHERE id=? AND channel=?
                    AND status='pending' AND due<=?""",(now()+max(60,min(3600,10*2**min(a['tries'],9))),
                    a['id'],channel,now())).rowcount
            if not n:
                continue
            try:
                body=text(a)
                if channel=='telegram':
                    result=http.request('https://api.telegram.org/bot'+os.environ['TELEGRAM_BOT_TOKEN']+'/sendMessage',
                                        {'chat_id':os.environ['TELEGRAM_CHAT_ID'],'text':body[:4000],
                                         'link_preview_options':{'is_disabled':True}},tries=1)
                    if not result.get('ok'):
                        raise RuntimeError('telegram failed')
                else:
                    http.request(os.environ['DISCORD_WEBHOOK_URL'],
                                 {'content':body[:1950],'allowed_mentions':{'parse':[]}},tries=1)
            except (RuntimeError,ValueError,KeyError):
                continue
            with conn:
                conn.execute("UPDATE delivery SET status='sent' WHERE id=? AND channel=?",(a['id'],channel))
                conn.execute("""UPDATE alerts SET sent=CASE WHEN sent='local' THEN ? ELSE sent||','||? END
                             WHERE id=?""",(channel,channel,a['id']))
