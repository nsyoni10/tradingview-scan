# -*- coding: utf-8 -*-
# wl_clean.py — clean(watchlist). מנקה ציורים מגרפי הרשימה ואז *מרוקן* את הרשימה (נשארת קיימת).
# שם רשימה בלבד. אותו מבנה כמו draw (לולאה בתוך הפונקציה, פעולה לכל סמל).
import sys, time
sys.stdout.reconfigure(encoding='utf-8')

from brew import ensure_tv, clean_list, refresh_ui
from wl_common import read_watchlist_symbols, Chart

_FIND_WIDGET = ("var w=window,g=null;for(var k in w){try{if(w[k]&&"
                "typeof w[k].activeChart==='function'){g=w[k];break;}}catch(e){}}")


def clean_symbol(chart, symbol):
    """מנקה את הציורים מהגרף של סמל אחד (EXCHANGE:TICKER). יחידה עצמאית — הזיכרון מוכל בתוכה."""
    chart.navigate(symbol)
    if not chart.wait_ready():
        print(f"  {symbol}: widget לא מוכן — מדלג")
        return
    res = chart.run_js("(function(){try{" + _FIND_WIDGET + "if(!g)return 'no_widget';"
                       "g.activeChart().removeAllShapes();return 'ok';}"
                       "catch(e){return 'err:'+e.message;}})()")
    time.sleep(1)
    chart.run_js("(function(){try{" + _FIND_WIDGET + "if(!g)return 'no_widget';"
                 "if(typeof g.saveChartToServer==='function'){g.saveChartToServer(null,null,{});return 'saved';}"
                 "return 'no_save';}catch(e){return 'err:'+e.message;}})()")
    print(f"  {symbol}: clean {res}")
    time.sleep(1)


def clean(watchlist):
    """מנקה ציורים מכל גרפי ה-watchlist ואז מרוקן את הרשימה (נשארת קיימת). שם רשימה בלבד."""
    if not ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return
    symbols = read_watchlist_symbols(watchlist)
    print(f"watchlist '{watchlist}': {len(symbols)} מניות — {symbols}")
    chart = Chart()
    try:
        for symbol in symbols:
            print(f"Processing {symbol}...")
            clean_symbol(chart, symbol)
    finally:
        chart.close()
    clean_list(watchlist)        # ריקון הרשימה דרך REST (replace []) — נשארת קיימת
    refresh_ui(watchlist)
    print(f"\nAll done — clean {watchlist} (ציורים נוקו + הרשימה רוקנה).")


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("שימוש: python wl_clean.py <WATCHLIST_NAME>")
        sys.exit(2)
    clean(sys.argv[1])
