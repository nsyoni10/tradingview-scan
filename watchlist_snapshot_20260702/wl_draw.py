# -*- coding: utf-8 -*-
# wl_draw.py — draw(watchlist). מצייר רמות אובייקטיביות מ-TradingView על גרפי הרשימה.
#   אתמול / שבוע-שעבר / חודש-שעבר → tvdatafeed (הבר שהסתיים)
#   52 שבועות                      → scanner של TradingView
# שם רשימה בלבד. הבורסה נקראת ישירות מהרשימה (בלי Yahoo).
import sys, time, requests, urllib3
sys.stdout.reconfigure(encoding='utf-8')
urllib3.disable_warnings()

from brew import ensure_tv
from wl_common import read_watchlist_symbols, Chart
import tv_hist

SCAN = 'https://scanner.tradingview.com/america/scan'
COL_YELLOW, COL_GREEN, COL_ORANGE, COL_BLUE = '#FFD700', '#1D9E75', '#D88A30', '#185FA5'

_FIND_WIDGET = ("var w=window,g=null;for(var k in w){try{if(w[k]&&"
                "typeof w[k].activeChart==='function'){g=w[k];break;}}catch(e){}}")


def fetch_52week(symbol):
    """גבוה/נמוך 52 שבועות מ-TradingView scanner עבור סמל בודד (EXCHANGE:TICKER)."""
    try:
        r = requests.post(SCAN, headers={'User-Agent': 'Mozilla/5.0'},
                          json={'symbols': {'tickers': [symbol]},
                                'columns': ['price_52_week_high', 'price_52_week_low']},
                          verify=False, timeout=25).json()
        data = r.get('data', [])
        if data:
            hi, lo = data[0]['d']
            return {'high': hi, 'low': lo}
    except Exception as e:
        print(f"  fetch_52week {symbol}: ERR {e}")
    return {}


def draw_symbol(chart, symbol):
    """מצייר את הרמות על הגרף של סמל אחד (EXCHANGE:TICKER). יחידה עצמאית — הזיכרון מוכל בתוכה."""
    exchange, ticker = symbol.split(':')
    prev = tv_hist.prev_levels(ticker, exchange)       # אתמול / שבוע-שעבר / חודש-שעבר
    w52 = fetch_52week(symbol)                          # 52 שבועות

    lines = []   # (price, label, color, style)  style: 0=solid 2=dashed
    if w52.get('high'): lines.append((w52['high'], f"52W High ${round(w52['high'],2)}", COL_BLUE, 0))
    if w52.get('low'):  lines.append((w52['low'],  f"52W Low ${round(w52['low'],2)}",  COL_BLUE, 0))
    if prev.get('m_high'): lines.append((prev['m_high'], f"Prev Month High ${round(prev['m_high'],2)}", COL_ORANGE, 0))
    if prev.get('m_low'):  lines.append((prev['m_low'],  f"Prev Month Low ${round(prev['m_low'],2)}",  COL_ORANGE, 0))
    if prev.get('w_high'): lines.append((prev['w_high'], f"Prev Week High ${round(prev['w_high'],2)}", COL_GREEN, 0))
    if prev.get('w_low'):  lines.append((prev['w_low'],  f"Prev Week Low ${round(prev['w_low'],2)}",  COL_GREEN, 0))
    if prev.get('y_high'):  lines.append((prev['y_high'],  f"Yest High ${round(prev['y_high'],2)}",   COL_YELLOW, 2))
    if prev.get('y_low'):   lines.append((prev['y_low'],   f"Yest Low ${round(prev['y_low'],2)}",    COL_YELLOW, 2))
    if prev.get('y_close'): lines.append((prev['y_close'], f"Yest Close ${round(prev['y_close'],2)}", COL_YELLOW, 2))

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
    chart = Chart()
    try:
        for symbol in symbols:
            print(f"Processing {symbol}...")
            draw_symbol(chart, symbol)
    finally:
        chart.close()
    print(f"\nAll done — draw {watchlist}.")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("שימוש: python wl_draw.py <WATCHLIST_NAME>")
        sys.exit(2)
    draw(sys.argv[1])
