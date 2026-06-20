# -*- coding: utf-8 -*-
"""
brew.py — קונטיינר ☕ brew
מפעיל: python brew.py [clean|cleanL|cleanS|demoL|demoS]

  clean  — מנקה CoffeeL + CoffeeS
  cleanL — מנקה CoffeeL בלבד
  cleanS — מנקה CoffeeS בלבד
  demoL  — מוסיף gainers ל-CoffeeL
  demoS  — מוסיף losers  ל-CoffeeS

לוגיקת ניקוי:  מועתקת מ-cleandayscan.py
לוגיקת הוספה: מועתקת מ-tv_watchlist_pivot.py
"""
import json, websocket, urllib.request, time, sys, requests, warnings, subprocess
warnings.filterwarnings('ignore')
sys.stdout.reconfigure(encoding='utf-8')

from tv_switch_dayscan import connect_tv, switch_to_dayscan

# נתיב TradingView Desktop (מתוך דרישות המקדם של הסקיל)
TV_EXE = r'C:\Program Files\WindowsApps\TradingView.Desktop_3.2.0.7916_x64__n534cwy3pjxzj\TradingView.exe'


# ══════════════════════════════════════════════════════════════════════════════
# בדיקת/יצירת תקשורת ל-TradingView (CDP port 9222)
# ══════════════════════════════════════════════════════════════════════════════
def _tv_page_ready():
    """True אם יש page target של tradingview.com על CDP 9222."""
    try:
        pages = json.loads(urllib.request.urlopen('http://localhost:9222/json', timeout=3).read())
        return any('tradingview.com' in p.get('url', '') for p in pages)
    except Exception:
        return False


def ensure_tv():
    """בודק אם יש תקשורת ל-TradingView; אם אין — מפעיל אותו עם CDP וממתין."""
    if _tv_page_ready():
        print("✓ תקשורת ל-TradingView קיימת (CDP 9222)")
        return True
    print("אין תקשורת — מפעיל TradingView עם CDP...")
    try:
        subprocess.Popen([TV_EXE, '--remote-debugging-port=9222', '--remote-allow-origins=*'])
    except Exception as e:
        print(f"✗ נכשל בהפעלת TradingView: {e}")
        return False
    for i in range(20):
        time.sleep(2)
        if _tv_page_ready():
            time.sleep(4)  # שהיית בטחון שהדף ייטען לגמרי
            print(f"✓ TradingView עלה (~{i*2+6}s)")
            return True
    print("✗ TradingView לא עלה בזמן")
    return False

# ══════════════════════════════════════════════════════════════════════════════
# ניקוי ליסט — מועתק מ-cleandayscan.py, שינוי יחיד: שם הרשימה כפרמטר
# ══════════════════════════════════════════════════════════════════════════════
def clean_list(target):
    """מנקה ליסט דרך REST טהור (set_list עם []). מוודא תקשורת קודם. ללא החלפת-UI."""
    if not ensure_tv():
        print(f"ERROR: אין תקשורת ל-TradingView — לא ניתן לנקות את {target}.")
        return
    res = set_list(target, [])
    if res.get('err'):
        print(f"⚠️  {target}: {res['err']}")
    else:
        print(f"✅ רשימת {target} נוקתה דרך REST (status {res.get('status')})")


# ══════════════════════════════════════════════════════════════════════════════
# הוספת סמלים — מועתק מ-tv_watchlist_pivot.py, שינוי יחיד: שם הרשימה כפרמטר
# ══════════════════════════════════════════════════════════════════════════════
def add_to_list(target, symbols):
    print(f"Top symbols ({len(symbols)}): {symbols}")

    # ─── Connect (tv_watchlist_pivot.py שורות 22-25) ─────────────────────────
    pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
    page = next(p for p in pages if 'tradingview.com' in p.get('url',''))
    print("Connected to:", page['url'])
    ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20, header={'Origin': 'http://localhost'})

    mid = [1]

    def run_js(code, await_promise=False):
        m = mid[0]; mid[0] += 1
        ws.send(json.dumps({'id':m,'method':'Runtime.evaluate','params':{'expression':code,'returnByValue':True,'awaitPromise':await_promise}}))
        for _ in range(120):
            r = json.loads(ws.recv())
            if r.get('id') == m:
                return r.get('result',{}).get('result',{}).get('value','')
        return 'timeout'

    def send_cmd(method, params={}):
        m = mid[0]; mid[0] += 1
        ws.send(json.dumps({'id':m,'method':method,'params':params}))
        for _ in range(60):
            r = json.loads(ws.recv())
            if r.get('id') == m:
                return r

    def press_key(key, code, keycode):
        send_cmd("Input.dispatchKeyEvent", {"type":"keyDown","key":key,"code":code,"windowsVirtualKeyCode":keycode,"nativeVirtualKeyCode":keycode})
        time.sleep(0.05)
        send_cmd("Input.dispatchKeyEvent", {"type":"keyUp","key":key,"code":code,"windowsVirtualKeyCode":keycode})
        time.sleep(0.15)

    # ─── Open watchlist panel (tv_watchlist_pivot.py שורות 54-68) ────────────
    print("Opening watchlist panel...")
    r = run_js("""
new Promise(function(resolve){
  var btn = document.querySelector('[data-name="base-watchlist-widget-button"]')
         || document.querySelector('[aria-label*="Watchlist"]')
         || document.querySelector('[aria-label*="watchlist"]');
  if(!btn){ resolve('no watchlist panel button'); return; }
  var isActive = btn.getAttribute('aria-pressed')==='true'
              || btn.className.includes('Active')
              || btn.className.includes('active');
  if(!isActive){ btn.click(); }
  resolve(isActive ? 'already open' : 'opened');
})
""", await_promise=True)
    print("Panel:", r)
    time.sleep(1.0)

    # ─── Switch to target watchlist (tv_watchlist_pivot.py שורות 71-110) ─────
    print(f"Switching to {target} watchlist...")
    r = run_js("""
new Promise(function(resolve){
  var found = false;
  document.querySelectorAll('*').forEach(function(el){
    if(el.children.length===0 && el.textContent.trim()==='""" + target + """' && el.offsetParent!==null){
      found = true;
      el.click();
      if(el.parentElement) el.parentElement.click();
      if(el.parentElement && el.parentElement.parentElement) el.parentElement.parentElement.click();
    }
  });
  if(found){ resolve('switched'); return; }
  var wlBtn = document.querySelector('[data-name="watchlists-button"]')
           || document.querySelector('[class*="watchlistsButton"]');
  if(wlBtn){ wlBtn.click(); }
  setTimeout(function(){
    var found2 = false;
    document.querySelectorAll('*').forEach(function(el){
      if(el.children.length===0 && el.textContent.trim()==='""" + target + """' && el.offsetParent!==null){
        found2 = true;
        el.click();
        if(el.parentElement) el.parentElement.click();
        if(el.parentElement && el.parentElement.parentElement) el.parentElement.parentElement.click();
      }
    });
    resolve(found2 ? 'switched' : '""" + target + """ not found');
  }, 800);
})
""", await_promise=True)
    print("Switch:", r)
    time.sleep(0.8)

    current = run_js("(function(){ var el=document.querySelector(\"[class*='titleRow']\") || document.querySelector(\"[class*='watchlistTitle']\"); return el?el.textContent.trim():'?'; })()")
    print("Current watchlist:", current)

    if target not in str(current):
        print(f"ERROR: Could not switch to {target} watchlist!")
        ws.close()
        return

    # ─── Add symbols (tv_watchlist_pivot.py שורות 113-133) ───────────────────
    print(f"\nAdding {len(symbols)} symbols...")
    for i, sym in enumerate(symbols):
        print(f"  [{i+1}/{len(symbols)}] {sym}...", end=" ")
        r = run_js("""
(function(){
  var btn = document.querySelector('[data-name="add-symbol-button"]');
  if(btn){ btn.click(); return 'ok'; }
  return 'no_btn';
})()
""")
        if r != 'ok':
            print(f"ERROR ({r})")
            continue
        time.sleep(0.5)
        send_cmd("Input.insertText", {"text": sym})
        time.sleep(0.7)
        press_key("Enter", "Enter", 13)
        time.sleep(0.5)
        press_key("Escape", "Escape", 27)
        time.sleep(0.4)
        print("added")

    # ─── Verify (tv_watchlist_pivot.py שורות 136-144) ────────────────────────
    print("\nVerifying...")
    verify = run_js("""
(function(){
  var syms = [];
  document.querySelectorAll('[data-symbol-full]').forEach(function(el){ syms.push(el.getAttribute('data-symbol-full')); });
  return JSON.stringify(syms);
})()
""")
    print(f"{target} symbols:", verify)

    ws.close()
    print("Done.")


# ══════════════════════════════════════════════════════════════════════════════
# ניקוי סמלים מושחתים — מסיר מהליסט כל סמל שאינו EXCHANGE:TICKER תקין
# (חתימת השחתה: שני ':' — כמו NYSE:GTN-NYSE:A שנוצר מטיקר מחלקה GTN-A)
# ══════════════════════════════════════════════════════════════════════════════
def set_list(name, symbols):
    """כותב את כל הרשימה לליסט בקריאת REST אחת (מבוסס set_list ב-dayscan_web_container.py).
    מחליף את לולאת ה-UI האיטית. מחזיר dict תוצאה."""
    pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
    page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
    ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20, header={'Origin': 'http://localhost'})
    mid = [1]
    def run_js(code, await_promise=False):
        m = mid[0]; mid[0] += 1
        ws.send(json.dumps({'id': m, 'method': 'Runtime.evaluate', 'params': {'expression': code, 'returnByValue': True, 'awaitPromise': await_promise}}))
        for _ in range(120):
            r = json.loads(ws.recv())
            if r.get('id') == m:
                return r.get('result', {}).get('result', {}).get('value', '')
        return 'timeout'
    raw = run_js("""
(async function(){
  var lists = await (await fetch('/api/v1/symbols_list/custom/',{credentials:'include'})).json();
  var L = lists.find(function(l){ return l.name === '""" + name + """'; });
  if(!L) return JSON.stringify({err:'not_found'});
  var body = """ + json.dumps(symbols) + """;
  var r = await fetch('/api/v1/symbols_list/custom/'+L.id+'/replace/?unsafe=true',{
    method:'POST', credentials:'include',
    headers:{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'},
    body: JSON.stringify(body)
  });
  var after = await (await fetch('/api/v1/symbols_list/custom/',{credentials:'include'})).json();
  var L2 = after.find(function(l){ return l.name === '""" + name + """'; });
  return JSON.stringify({status:r.status, stored:L2?L2.symbols:[]});
})()
""", await_promise=True)
    ws.close()
    try:
        return json.loads(raw) if raw and raw != 'timeout' else {'err': 'timeout'}
    except Exception:
        return {'err': 'parse'}


def refresh_ui(target=None):
    """מרענן את תצוגת TradingView (Page.navigate — בדיוק כמו ב-clean_list הישן) כדי שכתיבות REST
    יוצגו בחלון. אם target ניתן — עובר אליו כדי שהמשתמש יראה את הרשימה המעודכנת."""
    try:
        pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
        page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
        ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20, header={'Origin': 'http://localhost'})
    except Exception as e:
        print(f"  refresh_ui: לא ניתן להתחבר ({e})")
        return
    mid = [1]
    ws.send(json.dumps({"id": mid[0], "method": "Page.enable", "params": {}})); mid[0] += 1
    try:
        ws.recv()
    except Exception:
        pass
    m = mid[0]; mid[0] += 1
    ws.send(json.dumps({"id": m, "method": "Page.navigate", "params": {"url": "https://www.tradingview.com/chart/"}}))
    for _ in range(30):
        try:
            r = json.loads(ws.recv())
            if r.get('id') == m:
                break
        except Exception:
            break
    time.sleep(6)
    if target:
        try:
            switch_to_dayscan(ws, target=target)
        except Exception as e:
            print(f"  refresh_ui switch: {e}")
    ws.close()
    print(f"  ✅ תצוגת TradingView רועננה{' → ' + target if target else ''}")


def sanitize_list(name):
    """מסיר מהליסט סמלים מושחתים דרך REST. מחזיר רשימת הסמלים שהוסרו."""
    pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
    page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
    ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20, header={'Origin': 'http://localhost'})
    mid = [1]
    def run_js(code, await_promise=False):
        m = mid[0]; mid[0] += 1
        ws.send(json.dumps({'id': m, 'method': 'Runtime.evaluate', 'params': {'expression': code, 'returnByValue': True, 'awaitPromise': await_promise}}))
        for _ in range(120):
            r = json.loads(ws.recv())
            if r.get('id') == m:
                return r.get('result', {}).get('result', {}).get('value', '')
        return 'timeout'
    raw = run_js("""
(async function(){
  var lists = await (await fetch('/api/v1/symbols_list/custom/',{credentials:'include'})).json();
  var L = lists.find(function(l){ return l.name === '""" + name + """'; });
  if(!L) return JSON.stringify({err:'not_found'});
  var keep=[], drop=[];
  (L.symbols||[]).forEach(function(s){
    var parts = String(s).split(':');
    if(parts.length===2 && /^[A-Za-z0-9.\\-]+$/.test(parts[1])) keep.push(s);
    else drop.push(s);
  });
  if(drop.length===0) return JSON.stringify({dropped:[]});
  var r = await fetch('/api/v1/symbols_list/custom/'+L.id+'/replace/?unsafe=true',{
    method:'POST', credentials:'include',
    headers:{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'},
    body: JSON.stringify(keep)
  });
  return JSON.stringify({dropped:drop, status:r.status});
})()
""", await_promise=True)
    ws.close()
    try:
        res = json.loads(raw) if raw and raw != 'timeout' else {}
    except Exception:
        res = {}
    dropped = res.get('dropped', [])
    if res.get('err'):
        print(f"  sanitize {name}: {res['err']}")
    elif dropped:
        print(f"  sanitize {name}: הוסרו {len(dropped)} סמלים מושחתים → {dropped}")
    else:
        print(f"  sanitize {name}: נקי, אין מה להסיר")
    return dropped


# ══════════════════════════════════════════════════════════════════════════════
# משיכת נתונים מ-Yahoo
# ══════════════════════════════════════════════════════════════════════════════
def fetch_stocktwits_bullish(count=25):
    """מושך trending מ-StockTwits ומחזיר רק רשומות עם exchange NASDAQ/NYSE.
    שדה sentiment כבר לא קיים ב-endpoint הזה (trending) — לכן מסננים לפי בורסה.
    מחזיר רשימת dicts (symbol/exchange/symbol_display/sector/rank ...)."""
    H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    url = 'https://api.stocktwits.com/api/2/trending/symbols.json'
    r = requests.get(url, headers=H, verify=False, timeout=15)
    symbols = r.json().get('symbols', [])
    keep = [s for s in symbols if s.get('exchange') in ('NASDAQ', 'NYSE')]
    return keep[:count]


def write_stocktwits_html(recs, path='StockTwits.html'):
    """שומר StockTwits.html — טבלת symbol_display / sector / rank של הרשומות."""
    import html as _html
    rows = "".join(
        "<tr><td>{}</td><td>{}</td><td>{}</td></tr>".format(
            _html.escape(str(r.get('symbol_display', ''))),
            _html.escape(str(r.get('sector', ''))),
            _html.escape(str(r.get('rank', ''))),
        ) for r in recs
    )
    doc = (
        '<!DOCTYPE html>\n'
        '<html lang="he" dir="rtl"><head><meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>StockTwits</title>\n'
        '<style>\n'
        ' html,body{margin:0;padding:0;background:#fff;}\n'
        ' body{font-family:Arial,sans-serif;color:#1a4fbf;font-size:13px;padding:6px 10px;}\n'
        ' .box{max-width:25%;min-width:240px;}\n'
        ' table{border-collapse:collapse;width:100%;margin-top:4px;}\n'
        ' th,td{border:1px solid #c5d2f0;padding:3px 6px;text-align:right;}\n'
        ' th{background:#1a4fbf;color:#fff;}\n'
        ' tr:nth-child(even) td{background:#eef3fb;}\n'
        '</style></head>\n'
        '<body><div class="box">\n'
        '<p><b>StockTwits — NASDAQ/NYSE (' + str(len(recs)) + ')</b></p>\n'
        '<table><tr><th>symbol_display</th><th>sector</th><th>rank</th></tr>'
        + rows + '</table>\n'
        '</div></body></html>'
    )
    with open(path, 'w', encoding='utf-8') as f:
        f.write(doc)


def fetch_yahoo(scr_id, count=25):
    H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    url = f'https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={scr_id}&count={count}'
    r = requests.get(url, headers=H, verify=False, timeout=15)
    quotes = r.json()['finance']['result'][0]['quotes']
    return [q['symbol'] for q in quotes]


# מיפוי קוד בורסה של Yahoo → קידומת TradingView (לבניית סמל מלא לכתיבת REST)
_EXMAP = {'NYQ': 'NYSE', 'NYE': 'NYSE', 'PCX': 'AMEX', 'ASE': 'AMEX', 'AMX': 'AMEX',
          'NMS': 'NASDAQ', 'NCM': 'NASDAQ', 'NGM': 'NASDAQ', 'NAS': 'NASDAQ', 'BTS': 'BATS'}


def fetch_yahoo_q(scr_id, count=25):
    """כמו fetch_yahoo אבל מחזיר סמלים מלאים 'EXCHANGE:TICKER' (לכתיבת REST דרך set_list).
    משתמש בשדה exchange של Yahoo. אם לא ממופה — מחזיר טיקר גולמי (sanitize/UI יטפלו)."""
    H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    url = f'https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={scr_id}&count={count}'
    r = requests.get(url, headers=H, verify=False, timeout=15)
    quotes = r.json()['finance']['result'][0]['quotes']
    out = []
    for q in quotes:
        sym = q['symbol']
        ex = _EXMAP.get(q.get('exchange', ''))
        out.append(f'{ex}:{sym}' if ex else sym)
    return out


def qualify_tickers(bare):
    """פותר רשימת טיקרים גולמיים ל-'EXCHANGE:TICKER' דרך Yahoo v8 chart meta.exchangeName.
    לטיקרים בלי exchange (Benzinga). אם לא ניתן לפתור — משאיר גולמי."""
    H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    out = []
    for s in bare:
        ex = None
        try:
            u = f'https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&range=1d'
            meta = requests.get(u, headers=H, verify=False, timeout=10).json()['chart']['result'][0]['meta']
            ex = _EXMAP.get(meta.get('exchangeName', ''))
        except Exception:
            ex = None
        out.append(f'{ex}:{s}' if ex else s)
    return out


# ══════════════════════════════════════════════════════════════════════════════
# קריאת סמלים מליסט לפי שם
# ══════════════════════════════════════════════════════════════════════════════
def read_list(src):
    """מחזיר רשימת טיקרים מליסט TV לפי שם, או None אם לא נמצא"""
    pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
    page = next(p for p in pages if 'tradingview.com' in p.get('url',''))
    ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20, header={'Origin': 'http://localhost'})
    mid = [1]
    def run_js(code, await_promise=False):
        m = mid[0]; mid[0] += 1
        ws.send(json.dumps({'id':m,'method':'Runtime.evaluate','params':{'expression':code,'returnByValue':True,'awaitPromise':await_promise}}))
        for _ in range(120):
            r = json.loads(ws.recv())
            if r.get('id') == m:
                return r.get('result',{}).get('result',{}).get('value','')
        return 'timeout'
    raw = run_js("""
(async function(){
  var lists = await (await fetch('/api/v1/symbols_list/custom/',{credentials:'include'})).json();
  var L = lists.find(function(l){ return l.name === '""" + src + """'; });
  if(!L) return '__not_found__';
  return JSON.stringify(L.symbols || []);
})()
""", await_promise=True)
    ws.close()
    if not raw or raw == '__not_found__':
        return None
    syms = json.loads(raw)
    return [s.split(':')[-1] for s in syms]


def split_by_change(watchlist):
    """כללית: קוראת את הסמלים של watchlist, מביאה Chg יומי מ-TradingView scanner (מ-Python,
    כי קריאה מהדף חסומה ב-CORS), ומפצלת: Chg>0 → CoffeeL, אחרת → CoffeeS (union+dedup).
    הקריאה/כתיבה לרשימות נעשות דרך CDP (same-origin). משמשת גם StockTwits וגם Benzinga."""
    pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
    page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
    ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20, header={'Origin': 'http://localhost'})
    mid = [1]
    def run_js(code, await_promise=False):
        m = mid[0]; mid[0] += 1
        ws.send(json.dumps({'id': m, 'method': 'Runtime.evaluate', 'params': {'expression': code, 'returnByValue': True, 'awaitPromise': await_promise}}))
        for _ in range(120):
            r = json.loads(ws.recv())
            if r.get('id') == m:
                return r.get('result', {}).get('result', {}).get('value', '')
        return 'timeout'

    # 1) קריאת הסמלים המלאים של הרשימה (CDP, same-origin)
    raw = run_js("""
(async function(){
  var lists = await (await fetch('/api/v1/symbols_list/custom/',{credentials:'include'})).json();
  var L = lists.find(function(l){ return l.name === '""" + watchlist + """'; });
  if(!L) return '__nf__';
  return JSON.stringify(L.symbols || []);
})()
""", await_promise=True)
    if raw == '__nf__' or not raw or raw == 'timeout':
        ws.close()
        print(f"  split_by_change ERROR: הרשימה '{watchlist}' לא נמצאה")
        return {'err': 'wl_not_found'}
    syms = json.loads(raw)
    if not syms:
        ws.close()
        print(f"  split_by_change: '{watchlist}' ריקה")
        return {'long': 0, 'short': 0}

    # 2) משיכת Chg מ-TradingView scanner — מ-Python (requests), בלי CORS
    H = {'User-Agent': 'Mozilla/5.0', 'Content-Type': 'application/json'}
    try:
        r = requests.post('https://scanner.tradingview.com/america/scan', headers=H,
                          json={'symbols': {'tickers': syms}, 'columns': ['change']},
                          verify=False, timeout=15)
        data = r.json().get('data', [])
    except Exception as e:
        ws.close()
        print(f"  split_by_change ERROR: scanner {e!r}")
        return {'err': 'scanner'}
    chg = {row['s']: (row['d'][0] if row.get('d') else None) for row in data}

    # 3) פיצול לפי הסימן
    longs, shorts, skipped = [], [], []
    for s in syms:
        c = chg.get(s)
        if c is None:
            skipped.append(s)
        elif c > 0:
            longs.append(s)
        else:
            shorts.append(s)

    # 4) כתיבה לרשימות CoffeeL/CoffeeS (CDP, union+dedup)
    def append_into(name, add):
        if not add:
            return {'status': 'skip', 'total': 0}
        raw2 = run_js("""
(async function(){
  var lists = await (await fetch('/api/v1/symbols_list/custom/',{credentials:'include'})).json();
  var T = lists.find(function(l){ return l.name === '""" + name + """'; });
  if(!T) return JSON.stringify({err:'""" + name + """_not_found'});
  var add = """ + json.dumps(add) + """;
  var set = {}; (T.symbols||[]).forEach(function(x){set[x]=1;});
  add.forEach(function(x){ set[x]=1; });
  var merged = Object.keys(set);
  var r = await fetch('/api/v1/symbols_list/custom/'+T.id+'/replace/?unsafe=true',{
    method:'POST', credentials:'include',
    headers:{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'},
    body: JSON.stringify(merged)
  });
  return JSON.stringify({status:r.status, total:merged.length});
})()
""", await_promise=True)
        try:
            return json.loads(raw2)
        except Exception:
            return {'err': 'parse', 'raw': raw2}

    rl = append_into('CoffeeL', longs)
    rs = append_into('CoffeeS', shorts)
    ws.close()

    print(f"  פיצול לפי Chg: {len(longs)} → CoffeeL | {len(shorts)} → CoffeeS | דילגתי {len(skipped)}")
    print(f"    LONG:  {longs}")
    print(f"    SHORT: {shorts}")
    if skipped:
        print(f"    SKIP:  {skipped}")
    return {'long': len(longs), 'short': len(shorts), 'skipped': len(skipped),
            'longs': longs, 'shorts': shorts, 'coffeeL': rl, 'coffeeS': rs}


# ══════════════════════════════════════════════════════════════════════════════
# פונקציות ציבוריות
# ══════════════════════════════════════════════════════════════════════════════
def clean():
    cleanL()
    cleanS()
    refresh_ui('CoffeeL')

def cleanL():
    clean_list('CoffeeL')

def cleanS():
    clean_list('CoffeeS')

def demoL():
    syms = fetch_yahoo('day_gainers')
    add_to_list('CoffeeL', syms)

def demoS():
    syms = fetch_yahoo('day_losers')
    add_to_list('CoffeeS', syms)

def stocktwits():
    LIST = 'StockTwits'
    if not ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return
    print(f"\n══ שלב 3: משיכת trending NASDAQ/NYSE מ-StockTwits ══")
    recs = fetch_stocktwits_bullish()
    syms = [f"{r['exchange']}:{r['symbol']}" for r in recs]
    print(f"נמשכו {len(syms)} טיקרים: {syms}")
    if not syms:
        print("אין טיקרים מ-StockTwits — עוצר.")
        return
    write_stocktwits_html(recs)
    print("  ✅ נשמר StockTwits.html")
    print(f"\n══ הכנסה ל-{LIST} (REST set_list — מהיר ואמין) ══")
    res = set_list(LIST, syms)
    print(f"  נכתבו {len(res.get('stored', []))} סמלים | status {res.get('status')} | err {res.get('err')}")
    print(f"\n══ ניקוי סמלים מושחתים מ-{LIST} ══")
    sanitize_list(LIST)
    print(f"\n══ שלב 4: פיצול לפי Chg — {LIST} → CoffeeL / CoffeeS ══")
    split_by_change(LIST)
    sanitize_list('CoffeeL')
    sanitize_list('CoffeeS')
    refresh_ui('CoffeeL')
    print("\n✅ brew StockTwits הושלם.")


def marketaux():
    """brew Marketaux — חדשות Marketaux (סנטימנט) → רשימת Marketaux → פיצול לפי סנטימנט:
    sentiment_score חיובי → CoffeeL, שלילי → CoffeeS.
    פונקציה עצמאית: קוראת לפונקציות קיימות (ensure_tv/qualify_tickers/set_list/sanitize_list/
    refresh_ui) אך אינה משנה אף אחת מהן. דורשת watchlist בשם 'Marketaux' קיים ב-TradingView."""
    TOKEN = '7bmudbr2ip3IlScoTLAPlPOucVGRNfLwmEfKYVXv'
    LIST = 'Marketaux'
    PAGES = 10  # 10 קריאות API (tier חינמי = 100/יום)
    H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

    if not ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return

    # ── שלב 1: משיכת חדשות + מיצוע sentiment_score לכל מניית US ──
    print(f"\n══ משיכת חדשות מ-Marketaux ({PAGES} עמודים) ══")
    scores = {}
    for pg in range(1, PAGES + 1):
        url = ('https://api.marketaux.com/v1/news/all?countries=us&filter_entities=true'
               '&language=en&limit=3&page=%d&api_token=%s' % (pg, TOKEN))
        try:
            data = requests.get(url, headers=H, verify=False, timeout=20).json().get('data', [])
        except Exception as e:
            print(f"  עמוד {pg}: שגיאה {e!r}")
            continue
        if not data:
            break
        for art in data:
            for e in art.get('entities', []):
                if e.get('type') != 'equity' or e.get('country') != 'us':
                    continue
                sc = e.get('sentiment_score')
                sym = e.get('symbol')
                if sc is None or not sym:
                    continue
                scores.setdefault(sym, []).append(sc)
    if not scores:
        print("אין נתונים מ-Marketaux — עוצר.")
        return
    avg = {s: sum(v) / len(v) for s, v in scores.items()}
    longs = sorted([s for s, v in avg.items() if v > 0], key=lambda s: -avg[s])
    shorts = sorted([s for s, v in avg.items() if v < 0], key=lambda s: avg[s])
    print(f"  נמצאו {len(avg)} מניות | {len(longs)} חיובי→L | {len(shorts)} שלילי→S")

    # ── שלב 2: פתרון בורסה (bare → EXCHANGE:TICKER) ──
    qlong = qualify_tickers(longs)
    qshort = qualify_tickers(shorts)

    # ── שלב 3: כתיבת כל המניות לרשימת Marketaux (רשומה) ──
    res = set_list(LIST, qlong + qshort)
    print(f"  רשימת {LIST}: נכתבו {len(res.get('stored', []))} | status {res.get('status')} | err {res.get('err')}")

    # ── שלב 4: כתיבת Marketaux.html (רשומה ויזואלית) ──
    import html as _html
    rows = "".join(
        "<tr><td>{}</td><td>{}</td><td>{:+.3f}</td></tr>".format(
            _html.escape(s), 'L' if avg[s] > 0 else ('S' if avg[s] < 0 else '—'), avg[s]
        ) for s in sorted(avg, key=lambda s: -avg[s]))
    doc = ('<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="UTF-8">'
           '<title>Marketaux</title><style>'
           'body{font-family:Arial;color:#1a4fbf;font-size:13px;padding:6px 10px;background:#fff}'
           '.box{max-width:25%;min-width:240px}table{border-collapse:collapse;width:100%}'
           'th,td{border:1px solid #c5d2f0;padding:3px 6px;text-align:right}'
           'th{background:#1a4fbf;color:#fff}tr:nth-child(even) td{background:#eef3fb}'
           '</style></head><body><div class="box">'
           '<p><b>Marketaux — סנטימנט (' + str(len(avg)) + ')</b></p>'
           '<table><tr><th>symbol</th><th>side</th><th>sentiment</th></tr>' + rows +
           '</table></div></body></html>')
    with open('Marketaux.html', 'w', encoding='utf-8') as f:
        f.write(doc)
    print("  ✅ נשמר Marketaux.html")

    # ── שלב 5: פיצול לפי סנטימנט → CoffeeL / CoffeeS (REST union, inline) ──
    def append_into(name, add):
        if not add:
            return {'status': 'skip', 'total': 0}
        pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
        page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
        ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20, header={'Origin': 'http://localhost'})
        mid = [1]
        def run_js(code, await_promise=False):
            m = mid[0]; mid[0] += 1
            ws.send(json.dumps({'id': m, 'method': 'Runtime.evaluate', 'params': {'expression': code, 'returnByValue': True, 'awaitPromise': await_promise}}))
            for _ in range(120):
                r = json.loads(ws.recv())
                if r.get('id') == m:
                    return r.get('result', {}).get('result', {}).get('value', '')
            return 'timeout'
        raw = run_js("""
(async function(){
  var lists = await (await fetch('/api/v1/symbols_list/custom/',{credentials:'include'})).json();
  var T = lists.find(function(l){ return l.name === '""" + name + """'; });
  if(!T) return JSON.stringify({err:'""" + name + """_not_found'});
  var add = """ + json.dumps(add) + """;
  var set = {}; (T.symbols||[]).forEach(function(x){set[x]=1;});
  add.forEach(function(x){ set[x]=1; });
  var merged = Object.keys(set);
  var r = await fetch('/api/v1/symbols_list/custom/'+T.id+'/replace/?unsafe=true',{
    method:'POST', credentials:'include',
    headers:{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'},
    body: JSON.stringify(merged)
  });
  return JSON.stringify({status:r.status, total:merged.length});
})()
""", await_promise=True)
        ws.close()
        try:
            return json.loads(raw)
        except Exception:
            return {'err': 'parse', 'raw': raw}

    print(f"\n══ פיצול לפי סנטימנט → CoffeeL / CoffeeS ══")
    rl = append_into('CoffeeL', qlong)
    rs = append_into('CoffeeS', qshort)
    print(f"  CoffeeL: {rl} | CoffeeS: {rs}")
    sanitize_list('CoffeeL')
    sanitize_list('CoffeeS')
    refresh_ui('CoffeeL')
    print("\n✅ brew Marketaux הושלם.")


def day_gainers():
    """brew day_gainers — סקיל-איסוף LONG מ-Yahoo day_gainers.
    1) מוודא תקשורת ל-TV (מפעיל אם צריך)
    2) מנקה את dw_skill_gainers
    3) מושך day_gainers מ-Yahoo ומכניס ל-dw_skill_gainers (שיטת dayscan_pivot)
    4) מעתיק dw_skill_gainers → CoffeeL (copy2L)
    """
    LIST = 'dw_skill_gainers'

    # ─── שלב 1 — תקשורת ────────────────────────────────────────────────────────
    if not ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return

    # שלב הניקוי הוסר — set_list עושה REST replace שדורס את כל הרשימה ממילא

    # ─── שלב 3 — משיכת day_gainers + הכנסה ──────────────────────────────────────
    print(f"\n══ שלב 3: משיכת day_gainers מ-Yahoo ══")
    syms = fetch_yahoo_q('day_gainers')
    print(f"נמשכו {len(syms)} טיקרים: {syms}")
    if not syms:
        print("אין טיקרים מ-Yahoo — עוצר.")
        return
    print(f"\n══ הכנסה ל-{LIST} (REST set_list — מהיר ואמין) ══")
    res = set_list(LIST, syms)
    print(f"  נכתבו {len(res.get('stored', []))} סמלים | status {res.get('status')} | err {res.get('err')}")
    print(f"\n══ ניקוי סמלים מושחתים מ-{LIST} ══")
    sanitize_list(LIST)

    # ─── שלב 4 — copy2L → CoffeeL ──────────────────────────────────────────────
    print(f"\n══ שלב 4: copy2L — {LIST} → CoffeeL ══")
    copy2L(LIST)
    sanitize_list('CoffeeL')
    refresh_ui('CoffeeL')
    print("\n✅ brew day_gainers הושלם.")


def small_cap_gainers():
    """brew small_cap_gainers — סקיל-איסוף LONG מ-Yahoo small_cap_gainers.
    1) מוודא תקשורת ל-TV
    2) מנקה את dw_skill_smallcap
    3) מושך small_cap_gainers מ-Yahoo ומכניס ל-dw_skill_smallcap (שיטת dayscan_pivot)
    4) מעתיק dw_skill_smallcap → CoffeeL (copy2L)
    """
    LIST = 'dw_skill_smallcap'

    if not ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return

    # שלב הניקוי הוסר — set_list עושה REST replace שדורס את כל הרשימה ממילא

    print(f"\n══ שלב 3: משיכת small_cap_gainers מ-Yahoo ══")
    syms = fetch_yahoo_q('small_cap_gainers')
    print(f"נמשכו {len(syms)} טיקרים: {syms}")
    if not syms:
        print("אין טיקרים מ-Yahoo — עוצר.")
        return
    print(f"\n══ הכנסה ל-{LIST} (REST set_list — מהיר ואמין) ══")
    res = set_list(LIST, syms)
    print(f"  נכתבו {len(res.get('stored', []))} סמלים | status {res.get('status')} | err {res.get('err')}")
    print(f"\n══ ניקוי סמלים מושחתים מ-{LIST} ══")
    sanitize_list(LIST)

    print(f"\n══ שלב 4: copy2L — {LIST} → CoffeeL ══")
    copy2L(LIST)
    sanitize_list('CoffeeL')
    refresh_ui('CoffeeL')
    print("\n✅ brew small_cap_gainers הושלם.")


def bz_gainers():
    """brew Gainers — Benzinga Gainers → dw_skill_bz_gainers → CoffeeL (LONG).
    מקור: WebFetch על https://www.benzinga.com/movers (שיטת הפרויקט — 'Benzinga is the working source').
    WebFetch הוא כלי צד-עוזר ולא נגיש מפייתון, לכן העוזר ממלא את הטיקרים מראש ל-_bz_gainers.json,
    והפונקציה הזו קוראת משם ומבצעת: ניקוי → הוספה (שיטת dayscan_pivot) → sanitize → copy2L.
    """
    import os
    LIST = 'dw_skill_bz_gainers'
    SRC_FILE = r'C:\Users\nsyon\SCAN\_bz_gainers.json'

    if not ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return

    if not os.path.exists(SRC_FILE):
        print(f"ERROR: אין {SRC_FILE} — העוזר צריך למשוך מ-Benzinga (WebFetch) ולכתוב טיקרים לקובץ.")
        return
    try:
        syms = json.load(open(SRC_FILE, encoding='utf-8'))
    except Exception as e:
        print(f"ERROR קריאת {SRC_FILE}: {e}")
        return
    if not syms:
        print("הקובץ ריק — אין טיקרים.")
        return
    print(f"נקראו {len(syms)} טיקרים מ-Benzinga: {syms}")

    # שלב הניקוי הוסר — set_list עושה REST replace שדורס את כל הרשימה ממילא

    print(f"\n══ שלב 3: פתרון exchange + הכנסה ל-{LIST} (REST set_list) ══")
    qsyms = qualify_tickers(syms)
    print(f"  סמלים מלאים: {qsyms}")
    res = set_list(LIST, qsyms)
    print(f"  נכתבו {len(res.get('stored', []))} סמלים | status {res.get('status')} | err {res.get('err')}")
    sanitize_list(LIST)

    print(f"\n══ שלב 4: copy2L — {LIST} → CoffeeL ══")
    copy2L(LIST)
    sanitize_list('CoffeeL')
    refresh_ui('CoffeeL')
    print("\n✅ brew Gainers (Benzinga) הושלם.")


def benzinga_news():
    """brew BenzingaNews — חדשות Benzinga → BenzingaNews → פיצול לפי Chg → CoffeeL/CoffeeS.
    מקור: WebFetch על https://www.benzinga.com/news (כלי צד-עוזר, לא נגיש מפייתון),
    לכן העוזר ממלא טיקרים מראש ל-_bz_news.json. הפונקציה קוראת → פתרון exchange →
    set_list → sanitize → split_by_change (חיובי→CoffeeL, שלילי→CoffeeS)."""
    import os
    LIST = 'BenzingaNews'
    SRC_FILE = r'C:\Users\nsyon\SCAN\_bz_news.json'

    if not ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return

    if not os.path.exists(SRC_FILE):
        print(f"ERROR: אין {SRC_FILE} — העוזר צריך למשוך חדשות מ-Benzinga (WebFetch) ולכתוב טיקרים לקובץ.")
        return
    try:
        syms = json.load(open(SRC_FILE, encoding='utf-8'))
    except Exception as e:
        print(f"ERROR קריאת {SRC_FILE}: {e}")
        return
    if not syms:
        print("הקובץ ריק — אין טיקרים.")
        return
    print(f"נקראו {len(syms)} טיקרים מ-Benzinga News: {syms}")

    print(f"\n══ שלב 3: פתרון exchange + הכנסה ל-{LIST} (REST set_list) ══")
    qsyms = qualify_tickers(syms)
    print(f"  סמלים מלאים: {qsyms}")
    res = set_list(LIST, qsyms)
    print(f"  נכתבו {len(res.get('stored', []))} סמלים | status {res.get('status')} | err {res.get('err')}")
    sanitize_list(LIST)

    print(f"\n══ שלב 4: פיצול לפי Chg — {LIST} → CoffeeL / CoffeeS ══")
    split_by_change(LIST)
    sanitize_list('CoffeeL')
    sanitize_list('CoffeeS')
    refresh_ui('CoffeeL')
    print("\n✅ brew BenzingaNews הושלם.")


def bz_losers():
    """brew Losers — Benzinga Losers → dw_skill_bz_losers → CoffeeS (SHORT).
    מקור: WebFetch על https://www.benzinga.com/movers (צד יורדות). הטיקרים מסופקים מראש
    ל-_bz_losers.json (WebFetch הוא כלי צד-עוזר). זרימה: פתרון exchange → set_list → sanitize → copy2S.
    """
    import os
    LIST = 'dw_skill_bz_losers'
    SRC_FILE = r'C:\Users\nsyon\SCAN\_bz_losers.json'

    if not ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return
    if not os.path.exists(SRC_FILE):
        print(f"ERROR: אין {SRC_FILE} — העוזר צריך למשוך מ-Benzinga (WebFetch) ולכתוב טיקרים לקובץ.")
        return
    try:
        syms = json.load(open(SRC_FILE, encoding='utf-8'))
    except Exception as e:
        print(f"ERROR קריאת {SRC_FILE}: {e}")
        return
    if not syms:
        print("הקובץ ריק — אין טיקרים.")
        return
    print(f"נקראו {len(syms)} טיקרים מ-Benzinga: {syms}")

    print(f"\n══ שלב 3: פתרון exchange + הכנסה ל-{LIST} (REST set_list) ══")
    qsyms = qualify_tickers(syms)
    print(f"  סמלים מלאים: {qsyms}")
    res = set_list(LIST, qsyms)
    print(f"  נכתבו {len(res.get('stored', []))} סמלים | status {res.get('status')} | err {res.get('err')}")
    sanitize_list(LIST)

    print(f"\n══ שלב 4: copy2S — {LIST} → CoffeeS ══")
    copy2S(LIST)
    sanitize_list('CoffeeS')
    refresh_ui('CoffeeS')
    print("\n✅ brew Losers (Benzinga) הושלם.")


def day_losers():
    """brew day_losers — סקיל-איסוף SHORT מ-Yahoo day_losers.
    ensure_tv → ניקוי dw_skill_losers → משיכה+הכנסה → sanitize → copy2S → CoffeeS.
    """
    LIST = 'dw_skill_losers'
    if not ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return
    # שלב הניקוי הוסר — set_list עושה REST replace שדורס את כל הרשימה ממילא
    print(f"\n══ שלב 3: משיכת day_losers מ-Yahoo ══")
    syms = fetch_yahoo_q('day_losers')
    print(f"נמשכו {len(syms)} טיקרים: {syms}")
    if not syms:
        print("אין טיקרים מ-Yahoo — עוצר.")
        return
    print(f"\n══ הכנסה ל-{LIST} (REST set_list — מהיר ואמין) ══")
    res = set_list(LIST, syms)
    print(f"  נכתבו {len(res.get('stored', []))} סמלים | status {res.get('status')} | err {res.get('err')}")
    print(f"\n══ ניקוי סמלים מושחתים מ-{LIST} ══")
    sanitize_list(LIST)
    print(f"\n══ שלב 4: copy2S — {LIST} → CoffeeS ══")
    copy2S(LIST)
    sanitize_list('CoffeeS')
    refresh_ui('CoffeeS')
    print("\n✅ brew day_losers הושלם.")


def _copy_append(src, dst):
    """העתקה אמינה דרך REST: dst := dst ∪ src (שומר קיים, מוסיף חדשים, dedup).
    לא תלוי בלולאת UI/החלפת watchlist (שנכשלת על ליסט ריק). מחזיר dict תוצאה."""
    pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
    page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
    ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20, header={'Origin': 'http://localhost'})
    mid = [1]
    def run_js(code, await_promise=False):
        m = mid[0]; mid[0] += 1
        ws.send(json.dumps({'id': m, 'method': 'Runtime.evaluate', 'params': {'expression': code, 'returnByValue': True, 'awaitPromise': await_promise}}))
        for _ in range(120):
            r = json.loads(ws.recv())
            if r.get('id') == m:
                return r.get('result', {}).get('result', {}).get('value', '')
        return 'timeout'
    raw = run_js("""
(async function(){
  var lists = await (await fetch('/api/v1/symbols_list/custom/',{credentials:'include'})).json();
  var S = lists.find(function(l){ return l.name === '""" + src + """'; });
  var D = lists.find(function(l){ return l.name === '""" + dst + """'; });
  if(!S) return JSON.stringify({err:'src_not_found'});
  if(!D) return JSON.stringify({err:'dst_not_found'});
  var out = (D.symbols||[]).slice(); var seen={}; out.forEach(function(s){ seen[s]=1; });
  var added=[];
  (S.symbols||[]).forEach(function(s){ if(!seen[s]){ seen[s]=1; out.push(s); added.push(s); } });
  var r = await fetch('/api/v1/symbols_list/custom/'+D.id+'/replace/?unsafe=true',{
    method:'POST', credentials:'include',
    headers:{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'},
    body: JSON.stringify(out)
  });
  return JSON.stringify({added:added.length, total:out.length, status:r.status});
})()
""", await_promise=True)
    ws.close()
    try:
        res = json.loads(raw) if raw and raw != 'timeout' else {'err': 'timeout'}
    except Exception:
        res = {'err': 'parse'}
    return res


def copy2L(src):
    """מעתיק את src → CoffeeL דרך REST (מוסיף לקיים, dedup)."""
    res = _copy_append(src, 'CoffeeL')
    if res.get('err'):
        print(f"copy2L ERROR: {res['err']}")
    else:
        print(f"copy2L — נוספו {res['added']} מ-{src} → CoffeeL (סה\"כ {res['total']})")

def copy2S(src):
    """מעתיק את src → CoffeeS דרך REST (מוסיף לקיים, dedup)."""
    res = _copy_append(src, 'CoffeeS')
    if res.get('err'):
        print(f"copy2S ERROR: {res['err']}")
    else:
        print(f"copy2S — נוספו {res['added']} מ-{src} → CoffeeS (סה\"כ {res['total']})")


# ══════════════════════════════════════════════════════════════════════════════
# CLI
# ══════════════════════════════════════════════════════════════════════════════
def help():
    rows = [
        ('clean',            'מנקה CoffeeL + CoffeeS'),
        ('day_gainers',      'Yahoo day_gainers  →  dw_skill_gainers  →  CoffeeL'),
        ('StockTwits',       'StockTwits NASDAQ/NYSE → StockTwits → פיצול Chg → CoffeeL/CoffeeS'),
        ('Marketaux',        'Marketaux news (סנטימנט) → Marketaux → פיצול סנטימנט → CoffeeL/CoffeeS'),
        ('day_losers',       'Yahoo day_losers   →  dw_skill_losers   →  CoffeeS'),
        ('small_cap_gainers','Yahoo small_cap_gainers  →  dw_skill_smallcap  →  CoffeeL'),
        ('Gainers',          'Benzinga gainers  →  dw_skill_bz_gainers  →  CoffeeL'),
        ('Losers',           'Benzinga losers   →  dw_skill_bz_losers   →  CoffeeS'),
        ('BenzingaNews',     'Benzinga news → BenzingaNews → פיצול Chg → CoffeeL/CoffeeS'),
    ]
    import os, html as _html
    body = "".join(
        f"<tr><td><code>{_html.escape(p)}</code></td><td>{_html.escape(d)}</td></tr>"
        for p, d in rows)
    doc = (
        '<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>brew — פקודות</title><style>'
        'html,body{margin:0;padding:0;background:#fff}'
        'body{font-family:Arial,sans-serif;color:#1a4fbf;font-size:13px;padding:6px 10px}'
        '.box{max-width:25%;min-width:240px}'
        'table{border-collapse:collapse;width:100%;margin-top:4px}'
        'th,td{border:1px solid #c5d2f0;padding:3px 6px;text-align:right}'
        'th{background:#1a4fbf;color:#fff}'
        'tr:nth-child(even) td{background:#eef3fb}'
        'code{direction:ltr;background:#eef3fb;padding:1px 3px;border-radius:3px}'
        '</style></head><body><div class="box">'
        '<p><b>brew — פקודות זמינות</b></p>'
        '<table><tr><th>פקודה</th><th>מה עושה</th></tr>'
        + body + '</table></div></body></html>')
    path = r'C:\Users\nsyon\SCAN\brew_help.html'
    with open(path, 'w', encoding='utf-8') as f:
        f.write(doc)
    print(f"✅ נכתב {path} — נפתח בדפדפן")
    try:
        os.startfile(path)
    except Exception as e:
        print(f"  (פתח ידנית — לא נפתח אוטומטית: {e})")


_FUNCS = {'clean': clean, 'cleanL': cleanL, 'cleanS': cleanS, 'demoL': demoL, 'demoS': demoS,
          'day_gainers': day_gainers,
          'StockTwits': stocktwits,
          'Marketaux': marketaux,
          'small_cap_gainers': small_cap_gainers,
          'Gainers': bz_gainers,
          'day_losers': day_losers,
          'Losers': bz_losers,
          'BenzingaNews': benzinga_news,
          'copy2L': lambda: copy2L(sys.argv[2] if len(sys.argv) > 2 else ''),
          'copy2S': lambda: copy2S(sys.argv[2] if len(sys.argv) > 2 else ''),
          'help': help}

if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else None
    if cmd in _FUNCS:
        _FUNCS[cmd]()
    else:
        print("שימוש: python brew.py [clean|cleanL|cleanS|demoL|demoS|day_gainers|small_cap_gainers|Gainers|day_losers|Losers|copy2L <src>|copy2S <src>]")
