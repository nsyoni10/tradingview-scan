# -*- coding: utf-8 -*-
# בדיקה: להוציא ברים יומיים מ-TradingView דרך widget.activeChart().exportData()
# מטרה: לראות את הפורמט האמיתי, ולוודא שאפשר לחשב גבוה של אתמול / שבוע-שעבר.
import json, websocket, urllib.request, time, sys
sys.stdout.reconfigure(encoding='utf-8')
from brew import ensure_tv

if not ensure_tv():
    print("אין תקשורת TV"); sys.exit(1)

pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=15, header={"Origin": "http://localhost"})
mid = [1]

def run_js(code, await_promise=False):
    m = mid[0]; mid[0] += 1
    ws.send(json.dumps({"id": m, "method": "Runtime.evaluate",
                        "params": {"expression": code, "returnByValue": True, "awaitPromise": await_promise}}))
    for _ in range(120):
        r = json.loads(ws.recv())
        if r.get('id') == m:
            return r.get('result', {}).get('result', {}).get('value', '')
    return 'timeout'

def navigate(url):
    m = mid[0]; mid[0] += 1
    ws.send(json.dumps({"id": m, "method": "Page.navigate", "params": {"url": url}}))
    for _ in range(30):
        r = json.loads(ws.recv())
        if r.get('id') == m:
            return True

ws.send(json.dumps({"id": 999, "method": "Page.enable", "params": {}})); ws.recv()

print("Navigate AAPL...")
navigate("https://www.tradingview.com/chart/?symbol=NASDAQ:AAPL")
time.sleep(9)

# ודא widget מוכן
for _ in range(15):
    if run_js("(function(){var w=window;for(var k in w){try{if(w[k]&&typeof w[k].activeChart==='function')return 'ready';}catch(e){}}return 'no';})()") == 'ready':
        break
    time.sleep(1)

# קבע רזולוציה יומית ואז exportData — מחזיר ברים יומיים אמיתיים מ-TradingView
res = run_js("""
(async function(){
  try{
    var w=window,widget=null;
    for(var k in w){try{if(w[k]&&typeof w[k].activeChart==='function'){widget=w[k];break;}}catch(e){}}
    if(!widget) return 'no_widget';
    var chart=widget.activeChart();
    chart.setResolution('1D');
    await new Promise(r=>setTimeout(r,2500));
    var d=await chart.exportData({includeTime:true, includedStudies:[]});
    // החזר סכמה + 8 הברים האחרונים
    var rows=d.data.slice(-8);
    return JSON.stringify({schema:d.schema, last8:rows});
  }catch(e){ return 'err:'+e.message; }
})()
""", await_promise=True)

ws.close()
print("\n=== תוצאה ===")
print(res[:2000] if isinstance(res, str) else res)
