# -*- coding: utf-8 -*-
# wl_paint.py — paint <watchlist_name>. לוגיקת הציור בלבד.
# קורא את הסמלים מה-watchlist החי (read_list(name)) ומצייר על כל גרף 5 קבוצות רמות:
#   אתמול   גבוה/נמוך — צהוב  (Yahoo daily)
#   פרה-מרקט גבוה/נמוך — לבן   (Yahoo includePrePost — מדולג אם אין)
#   שבועי   גבוה/נמוך — ירוק  (TradingView scanner)
#   52 שבועות גבוה/נמוך — סגול  (TradingView scanner)
#   חודשי   גבוה/נמוך — שחור  (TradingView scanner)
#
# שימוש: python wl_paint.py <WATCHLIST_NAME>
import json, websocket, urllib.request, time, sys, ssl
import datetime as _dt
import requests, urllib3
sys.stdout.reconfigure(encoding='utf-8')
urllib3.disable_warnings()

from brew import ensure_tv, qualify_tickers, read_list

if len(sys.argv) < 2:
    print("שימוש: python wl_paint.py <WATCHLIST_NAME>")
    sys.exit(2)
WL = sys.argv[1]

SCAN = 'https://scanner.tradingview.com/america/scan'
HDR = {'User-Agent': 'Mozilla/5.0'}
COLS = ['price_52_week_high', 'price_52_week_low', 'high|1M', 'low|1M', 'high|1W', 'low|1W']

COL_YELLOW = '#FFD700'
COL_WHITE  = '#FFFFFF'
COL_GREEN  = '#1D9E75'
COL_PURPLE = '#8E44AD'
COL_BLACK  = '#000000'


def _yahoo_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
    return json.loads(urllib.request.urlopen(req, timeout=15, context=ctx).read())


def fetch_prev_day(sym):
    """גבוה/נמוך של הבר היומי המלא האחרון (אתמול). מדלג על בר היום אם רץ תוך-יומי."""
    try:
        data = _yahoo_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&range=15d")
        res = data['chart']['result'][0]
        ts = res['timestamp']; q = res['indicators']['quote'][0]
        highs, lows = q['high'], q['low']
        last_date = _dt.datetime.utcfromtimestamp(ts[-1]).date()
        idx = -2 if last_date == _dt.datetime.utcnow().date() else -1
        while idx >= -len(highs) and (highs[idx] is None or lows[idx] is None):
            idx -= 1
        return {'high': round(highs[idx], 2), 'low': round(lows[idx], 2)}
    except Exception as e:
        print(f"  prev_day {sym}: ERR {e}")
        return None


def fetch_premarket(sym):
    """גבוה/נמוך של מושב הפרה-מרקט של היום (Yahoo includePrePost). None אם אין נתוני טרום-מסחר."""
    try:
        data = _yahoo_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1m&range=1d&includePrePost=true")
        res = data['chart']['result'][0]
        meta = res.get('meta', {})
        reg = meta.get('currentTradingPeriod', {}).get('regular', {})
        reg_start = reg.get('start')
        ts = res.get('timestamp')
        q = res['indicators']['quote'][0]
        highs, lows = q.get('high'), q.get('low')
        if not (reg_start and ts and highs and lows):
            return None
        pre_h, pre_l = [], []
        for t, h, l in zip(ts, highs, lows):
            if h is None or l is None:
                continue
            if t < reg_start:          # לפני פתיחת המסחר הרגיל = פרה-מרקט
                pre_h.append(h); pre_l.append(l)
        if not pre_h:
            return None
        return {'high': round(max(pre_h), 2), 'low': round(min(pre_l), 2)}
    except Exception as e:
        print(f"  premarket {sym}: ERR {e}")
        return None


def fetch_tv_levels(symbols):
    """שבועי/חודשי/52ש מ-TradingView scanner. מחזיר {ticker: {COLS}}."""
    out = {}
    q = qualify_tickers(symbols)
    try:
        r = requests.post(SCAN, headers=HDR, json={'symbols': {'tickers': q}, 'columns': COLS},
                          verify=False, timeout=25).json()
        for row in r.get('data', []):
            out[row['s'].split(':')[-1]] = dict(zip(COLS, row['d']))
    except Exception as e:
        print(f"  tv_levels: ERR {e}")
    return out


# ── ודא TradingView + קריאת הסמלים מה-watchlist החי ──
if not ensure_tv():
    print("ERROR: אין תקשורת ל-TradingView — עוצר.")
    sys.exit(1)

symbols = read_list(WL)
if symbols is None:
    print(f"ERROR: רשימת '{WL}' לא נמצאה ב-TradingView — עוצר.")
    sys.exit(1)
print(f"watchlist '{WL}': {len(symbols)} מניות — {symbols}")
if not symbols:
    print("הרשימה ריקה — אין מה לצייר.")
    sys.exit(0)

tv_levels = fetch_tv_levels(symbols)

pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=15, header={"Origin": "http://localhost"})

msg_id = [1]

def run_js(code):
    mid = msg_id[0]; msg_id[0] += 1
    ws.send(json.dumps({"id": mid, "method": "Runtime.evaluate",
                        "params": {"expression": code, "returnByValue": True, "awaitPromise": True}}))
    for _ in range(60):
        r = json.loads(ws.recv())
        if r.get('id') == mid:
            return r.get('result', {}).get('result', {}).get('value', '')
    return 'timeout'

def navigate(url):
    mid = msg_id[0]; msg_id[0] += 1
    ws.send(json.dumps({"id": mid, "method": "Page.navigate", "params": {"url": url}}))
    for _ in range(30):
        r = json.loads(ws.recv())
        if r.get('id') == mid:
            return True
    return False

def wait_for_widget(max_wait=20):
    for _ in range(max_wait):
        r = run_js("""
(function(){
  var w = window;
  for(var k in w){ try{ if(w[k] && typeof w[k].activeChart==='function') return 'ready'; }catch(e){} }
  return 'not_ready';
})()
""")
        if r == 'ready':
            return True
        time.sleep(1)
    return False

ws.send(json.dumps({"id": 999, "method": "Page.enable", "params": {}}))
ws.recv()

for sym in symbols:
    print(f"Processing {sym}...")
    navigate(f"https://www.tradingview.com/chart/?symbol={sym}")
    time.sleep(8)
    if not wait_for_widget(max_wait=15):
        print(f"  SKIP: widget not ready for {sym}")
        continue
    time.sleep(2)

    lines = []
    lv = tv_levels.get(sym, {})

    # 52 שבועות — סגול
    if lv.get('price_52_week_high'):
        lines.append({'price': lv['price_52_week_high'], 'label': f"52W High ${round(lv['price_52_week_high'],2)}", 'color': COL_PURPLE})
    if lv.get('price_52_week_low'):
        lines.append({'price': lv['price_52_week_low'], 'label': f"52W Low ${round(lv['price_52_week_low'],2)}", 'color': COL_PURPLE})

    # חודשי — שחור
    if lv.get('high|1M'):
        lines.append({'price': lv['high|1M'], 'label': f"Month High ${round(lv['high|1M'],2)}", 'color': COL_BLACK})
    if lv.get('low|1M'):
        lines.append({'price': lv['low|1M'], 'label': f"Month Low ${round(lv['low|1M'],2)}", 'color': COL_BLACK})

    # שבועי — ירוק
    if lv.get('high|1W'):
        lines.append({'price': lv['high|1W'], 'label': f"Week High ${round(lv['high|1W'],2)}", 'color': COL_GREEN})
    if lv.get('low|1W'):
        lines.append({'price': lv['low|1W'], 'label': f"Week Low ${round(lv['low|1W'],2)}", 'color': COL_GREEN})

    # אתמול — צהוב מקווקו
    pd = fetch_prev_day(sym)
    if pd:
        lines.append({'price': pd['high'], 'label': f"Yest High ${pd['high']}", 'color': COL_YELLOW, 'dash': True})
        lines.append({'price': pd['low'],  'label': f"Yest Low ${pd['low']}",  'color': COL_YELLOW, 'dash': True})

    # פרה-מרקט — לבן (מדולג אם אין)
    pm = fetch_premarket(sym)
    if pm:
        lines.append({'price': pm['high'], 'label': f"PM High ${pm['high']}", 'color': COL_WHITE})
        lines.append({'price': pm['low'],  'label': f"PM Low ${pm['low']}",  'color': COL_WHITE})
    else:
        print(f"  {sym}: אין נתוני פרה-מרקט — מדלג על קווי הלבן")

    if not lines:
        print(f"  SKIP: no levels for {sym}")
        continue

    js_lines = ""
    for line in lines:
        style = 2 if line.get('dash') else 0   # 2=dashed, 0=solid
        js_lines += f"""
    chart.createShape({{price:{line['price']}}}, {{shape:'horizontal_line', text:'{line['label']}', overrides:{{linecolor:'{line['color']}',linewidth:2,linestyle:{style},showLabel:true,textcolor:'{line['color']}',fontsize:28}}}});"""

    result = run_js(f"""
(function(){{
  try {{
    var w = window, widget = null;
    for (var k in w) {{ try {{ if (w[k] && typeof w[k].activeChart === 'function') {{ widget = w[k]; break; }} }} catch(e) {{}} }}
    if (!widget) return 'no_widget';
    var chart = widget.activeChart();
    chart.removeAllShapes();
    {js_lines}
    return 'ok';
  }} catch(e) {{ return 'err:'+e.message; }}
}})()
""")
    print(f"  draw : {result} ({len(lines)} lines)")

    time.sleep(3)
    save = run_js("""
(function(){
  try {
    var w = window, widget = null;
    for (var k in w) { try { if (w[k] && typeof w[k].activeChart === 'function') { widget = w[k]; break; } } catch(e) {} }
    if (!widget) return 'no_widget';
    if (typeof widget.saveChartToServer === 'function') { widget.saveChartToServer(null, null, {}); return 'saved'; }
    if (typeof widget.save === 'function') { widget.save(function(){}); return 'saved'; }
    return 'no_save_fn';
  } catch(e) { return 'err:'+e.message; }
})()
""")
    print(f"  save : {save}")
    time.sleep(2)

ws.close()
print(f"\nAll done — paint {WL}.")
