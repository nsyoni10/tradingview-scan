# -*- coding: utf-8 -*-
# pmg_watchlist.py — קורא _pmg_top10.json ומוסיף את כל הסמלים ל-watchlist preMarketGaps
# (REST דרך brew — set_list, ensure_tv, qualify_tickers). אותו דפוס כמו tv_watchlist_pivot.py.
import json, sys
sys.stdout.reconfigure(encoding='utf-8')

from brew import ensure_tv, qualify_tickers, set_list, sanitize_list, refresh_ui

WL = 'preMarketGaps'

try:
    with open("C:/Users/nsyon/SCAN/_pmg_top10.json") as f:
        symbols = [s['symbol'] for s in json.load(f)]
except Exception as e:
    print(f"ERROR reading _pmg_top10.json: {e}")
    sys.exit(1)

print(f"Symbols ({len(symbols)}): {symbols}")
if not symbols:
    print("No symbols to add — exiting.")
    sys.exit(0)

if not ensure_tv():
    print("ERROR: אין תקשורת ל-TradingView — עוצר.")
    sys.exit(1)

qsyms = qualify_tickers(symbols)
print(f"Qualified: {qsyms}")

res = set_list(WL, qsyms)
if res.get('err'):
    print(f"ERROR writing {WL}: {res['err']}")
    sys.exit(1)
print(f"✅ {WL} updated via REST — {len(res.get('stored', []))} symbols (status {res.get('status')})")
print(f"   stored: {res.get('stored', [])}")

# כמו brew (day_gainers וכו'): sanitize + refresh — אחרת הפאנל לא מתעדכן
sanitize_list(WL)
refresh_ui(WL)
