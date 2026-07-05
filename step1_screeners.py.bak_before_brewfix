import requests, json, websocket, sys, time, threading
sys.stdout.reconfigure(encoding='utf-8')

from brew import ensure_tv
if not ensure_tv():
    print("ERROR: אין תקשורת ל-TradingView — עוצר.")
    sys.exit(1)

pages = requests.get('http://localhost:9222/json').json()
screener_pages = [p for p in pages if 'tradingview.com/screener' in p.get('url','')]
chart_pages    = [p for p in pages if 'tradingview.com/chart'    in p.get('url','')]

def eval_js(ws, js, timeout=15):
    ws.send(json.dumps({'id':1,'method':'Runtime.evaluate',
                        'params':{'expression':js,'returnByValue':True,'awaitPromise':True}}))
    ws.settimeout(timeout)
    try:
        while True:
            msg = json.loads(ws.recv())
            if msg.get('id')==1 and 'result' in msg:
                return msg.get('result',{}).get('result',{}).get('value')
    except: return None

READ_DOM_JS = """
(function() {
    var syms=[], seen={};
    var sel='[class*="tickerCell"] [class*="ticker"],[class*="symbol-"],[data-field-key="name"] a';
    document.querySelectorAll(sel).forEach(function(el){
        var t=el.textContent.trim();
        if(t && /^[A-Z]{1,5}$/.test(t) && !seen[t]){seen[t]=1;syms.push(t);}
    });
    if(syms.length===0){
        document.querySelectorAll('[class*="apply-overflow-tooltip"]').forEach(function(el){
            var t=el.textContent.trim();
            if(t && /^[A-Z]{1,5}$/.test(t) && !seen[t]){seen[t]=1;syms.push(t);}
        });
    }
    return JSON.stringify({count:syms.length,syms:syms});
})()
"""

COFFEEL_SYMS = []
COFFEES_SYMS = []

screener_page = screener_pages[0] if screener_pages else None
if screener_page:
    ws = websocket.create_connection(screener_page['webSocketDebuggerUrl'])
    
    js_api = """
(async function() {
    var BASE = 'https://screener-storage.tradingview.com/screener-storage/api/v2/screens';
    var r = await fetch(BASE+'/?screener_key=stock&version=9&limit=100', {credentials:'include'});
    var list = await r.json();
    var coffeeL = list.find(function(s){return s.title==='CoffeeL';});
    var coffeeS = list.find(function(s){return s.title==='CoffeeS';});
    return JSON.stringify({
        coffeeL_id: coffeeL ? coffeeL.id : null,
        coffeeS_id: coffeeS ? coffeeS.id : null,
        all_titles: list.map(function(s){return s.title;})
    });
})()
"""
    r = eval_js(ws, js_api, 15)
    ws.close()
    
    if r:
        ids = json.loads(r)
        COFFEEL_ID = ids.get('coffeeL_id') or 'OfYmLUqI'
        COFFEES_ID = ids.get('coffeeS_id') or 'oBqGK3SJ'
        print(f"CoffeeL ID: {COFFEEL_ID}, CoffeeS ID: {COFFEES_ID}")
        
        ws2 = websocket.create_connection(screener_page['webSocketDebuggerUrl'])
        
        for sid, name in [(COFFEEL_ID,'CoffeeL'), (COFFEES_ID,'CoffeeS')]:
            ws2.send(json.dumps({'id':99,'method':'Page.navigate',
                                 'params':{'url':f'https://www.tradingview.com/screener/{sid}/'}}))
            time.sleep(10)
            raw = eval_js(ws2, READ_DOM_JS, 10)
            syms = json.loads(raw).get('syms',[]) if raw else []
            print(f"{name}: {len(syms)} symbols")
            if name == 'CoffeeL': COFFEEL_SYMS = syms
            else: COFFEES_SYMS = syms
        
        ws2.close()

if not COFFEEL_SYMS:
    try:
        with open('C:/Users/nsyon/SCAN/LONG.CSV') as f:
            COFFEEL_SYMS = [l.strip() for l in f if l.strip()]
        print(f"CoffeeL FALLBACK from LONG.CSV: {len(COFFEEL_SYMS)} symbols")
    except: pass

if not COFFEES_SYMS:
    try:
        with open('C:/Users/nsyon/SCAN/SHORT.CSV') as f:
            COFFEES_SYMS = [l.strip() for l in f if l.strip()]
        print(f"CoffeeS FALLBACK from SHORT.CSV: {len(COFFEES_SYMS)} symbols")
    except: pass

print(f"\nLONG (CoffeeL): {len(COFFEEL_SYMS)} -> {COFFEEL_SYMS[:5]}...")
print(f"SHORT (CoffeeS): {len(COFFEES_SYMS)} -> {COFFEES_SYMS[:5]}...")

with open('C:/Users/nsyon/SCAN/_long_syms.json','w')  as f: json.dump(COFFEEL_SYMS, f)
with open('C:/Users/nsyon/SCAN/_short_syms.json','w') as f: json.dump(COFFEES_SYMS, f)
print("Saved to _long_syms.json / _short_syms.json")
