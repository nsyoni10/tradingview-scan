# -*- coding: utf-8 -*-
# wl_draw.py — draw(watchlist). מצייר רמות אובייקטיביות על גרפי הרשימה — בשיטת dayscan20:
#   שבועי / חודשי / 52 שבועות → TradingView scanner בקריאת HTTP אחת לכל הרשימה (כמו tv_score)
#   אתמול (גבוה/נמוך/סגירה)   → Yahoo daily HTTP (כמו tv_mark_charts_pivot)
# בלי tvdatafeed (websockets) — החיבורים הדלופים שלו הפילו את ה-DNS של התהליך.
import sys, time, json, ssl, urllib.request, datetime as dt, requests, urllib3
sys.stdout.reconfigure(encoding='utf-8')
urllib3.disable_warnings()

from brew import ensure_tv
from wl_common import read_watchlist_symbols, Chart

SCAN = 'https://scanner.tradingview.com/america/scan'
COLS = ['price_52_week_high', 'price_52_week_low', 'high|1M', 'low|1M', 'high|1W', 'low|1W']
COL_YELLOW, COL_GREEN, COL_ORANGE, COL_BLUE = '#FFD700', '#1D9E75', '#D88A30', '#185FA5'

_FIND_WIDGET = ("var w=window,g=null;for(var k in w){try{if(w[k]&&"
                "typeof w[k].activeChart==='function'){g=w[k];break;}}catch(e){}}")


def fetch_scanner_levels(symbols):
    """רמות שבועי/חודשי/52ש לכל הסמלים בקריאת HTTP אחת (batch עד 200) — כמו tv_score ב-dayscan20."""
    out = {}
    for i in range(0, len(symbols), 200):
        for attempt in range(3):
            try:
                r = requests.post(SCAN, headers={'User-Agent': 'Mozilla/5.0'},
                                  json={'symbols': {'tickers': symbols[i:i + 200]}, 'columns': COLS},
                                  verify=False, timeout=25).json()
                for row in r.get('data', []):
                    out[row['s']] = dict(zip(COLS, row['d']))
                break
            except Exception as e:
                print(f"  scanner batch: ERR {e}" + (" — מנסה שוב" if attempt < 2 else ""))
                time.sleep(2)
    return out


def fetch_prev_day(ticker):
    """גבוה/נמוך/סגירה של הבר היומי שהסתיים (אתמול) — Yahoo HTTP, כמו dayscan20."""
    for attempt in range(3):
        try:
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?interval=1d&range=15d"
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
            ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
            data = json.loads(urllib.request.urlopen(req, timeout=15, context=ctx).read())
            res = data['chart']['result'][0]
            ts = res['timestamp']
            q = res['indicators']['quote'][0]
            highs, lows, closes = q['high'], q['low'], q['close']
            # "אתמול": אם הבר האחרון הוא של היום (UTC) קח -2, אחרת -1
            last_date = dt.datetime.utcfromtimestamp(ts[-1]).date()
            idx = -2 if last_date == dt.datetime.utcnow().date() else -1
            while idx >= -len(closes) and (highs[idx] is None or lows[idx] is None or closes[idx] is None):
                idx -= 1
            return {'high': round(highs[idx], 2), 'low': round(lows[idx], 2), 'close': round(closes[idx], 2)}
        except Exception as e:
            print(f"  prev_day {ticker}: ERR {e}" + (" — מנסה שוב" if attempt < 2 else ""))
            time.sleep(2)
    return None


def draw_symbol(chart, symbol, sc):
    """מצייר את הרמות על הגרף של סמל אחד (EXCHANGE:TICKER). sc = רמות scanner שנמשכו מראש."""
    ticker = symbol.split(':')[1]
    sc = sc or {}
    pd = fetch_prev_day(ticker)                         # אתמול — Yahoo

    lines = []   # (price, label, color, style)  style: 0=solid 2=dashed
    if sc.get('price_52_week_high'): lines.append((sc['price_52_week_high'], f"52W High ${round(sc['price_52_week_high'],2)}", COL_BLUE, 0))
    if sc.get('price_52_week_low'):  lines.append((sc['price_52_week_low'],  f"52W Low ${round(sc['price_52_week_low'],2)}",  COL_BLUE, 0))
    if sc.get('high|1M'): lines.append((sc['high|1M'], f"Month High ${round(sc['high|1M'],2)}", COL_ORANGE, 0))
    if sc.get('low|1M'):  lines.append((sc['low|1M'],  f"Month Low ${round(sc['low|1M'],2)}",  COL_ORANGE, 0))
    if sc.get('high|1W'): lines.append((sc['high|1W'], f"Week High ${round(sc['high|1W'],2)}", COL_GREEN, 0))
    if sc.get('low|1W'):  lines.append((sc['low|1W'],  f"Week Low ${round(sc['low|1W'],2)}",  COL_GREEN, 0))
    if pd:
        lines.append((pd['high'],  f"Yest High ${pd['high']}",   COL_YELLOW, 2))
        lines.append((pd['low'],   f"Yest Low ${pd['low']}",     COL_YELLOW, 2))
        lines.append((pd['close'], f"Yest Close ${pd['close']}", COL_YELLOW, 2))

    if not lines:
        print(f"  {symbol}: אין רמות — מדלג")
        return

    chart.navigate(symbol)
    if not chart.wait_ready():
        print(f"  {symbol}: widget לא מוכן — מדלג")
        return

    shapes = ""
    for price, label, color, style in lines:
        shapes += (f"c.createShape({{price:{price}}},{{shape:'horizontal_line',text:'{label}',"
                   f"overrides:{{linecolor:'{color}',linewidth:2,linestyle:{style},showLabel:true,"
                   f"textcolor:'{color}',fontsize:28}}}});")
    res = chart.run_js("(function(){try{" + _FIND_WIDGET + "if(!g)return 'no_widget';"
                       "var c=g.activeChart();c.removeAllShapes();" + shapes + "return 'ok';}"
                       "catch(e){return 'err:'+e.message;}})()")
    print(f"  {symbol}: draw {res} ({len(lines)} lines)")

    time.sleep(3)
    chart.run_js("(function(){try{" + _FIND_WIDGET + "if(!g)return 'no_widget';"
                 "if(typeof g.saveChartToServer==='function'){g.saveChartToServer(null,null,{});return 'saved';}"
                 "return 'no_save';}catch(e){return 'err:'+e.message;}})()")
    time.sleep(2)


def draw(watchlist):
    """מצייר את הרמות על כל גרפי ה-watchlist. שם רשימה בלבד."""
    if not ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return
    symbols = read_watchlist_symbols(watchlist)
    print(f"watchlist '{watchlist}': {len(symbols)} מניות — {symbols}")
    if not symbols:
        print("הרשימה ריקה — אין מה לצייר.")
        return

    levels = fetch_scanner_levels(symbols)              # קריאה אחת לכל הרשימה
    print(f"scanner: רמות ל-{len(levels)}/{len(symbols)} סמלים")

    chart = Chart()
    try:
        for symbol in symbols:
            print(f"Processing {symbol}...")
            try:
                draw_symbol(chart, symbol, levels.get(symbol))
            except Exception as e:
                # קריסת סמל אחד (למשל timeout ב-CDP) לא מפילה את הריצה — מתחברים מחדש וממשיכים
                print(f"  {symbol}: ERR {e} — מתחבר מחדש וממשיך")
                try:
                    chart.close()
                except Exception:
                    pass
                chart = Chart()
    finally:
        chart.close()
    print(f"\nAll done — draw {watchlist}.")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("שימוש: python wl_draw.py <WATCHLIST_NAME>")
        sys.exit(2)
    draw(sys.argv[1])
