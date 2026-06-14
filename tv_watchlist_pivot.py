# -*- coding: utf-8 -*-
# tv_watchlist_pivot.py — reads from _top10_long.json / _top10_short.json
# Writes TOP10 to the DAYSCAN watchlist via REST (brew method) —
# no fragile UI switching, auto-launches TradingView if needed.
import json, sys
sys.stdout.reconfigure(encoding='utf-8')

from brew import ensure_tv, qualify_tickers, set_list

# ── Read symbols from JSON files ────────────────────────────────────────────
try:
    with open("C:/Users/nsyon/SCAN/_top10_long.json") as f:
        top_long = [s['symbol'] for s in json.load(f)]
except Exception:
    top_long = []

try:
    with open("C:/Users/nsyon/SCAN/_top10_short.json") as f:
        top_short = [s['symbol'] for s in json.load(f)]
except Exception:
    top_short = []

symbols = top_long + top_short
print(f"Top symbols ({len(symbols)}): {symbols}")

if not symbols:
    print("No symbols to add — exiting.")
    sys.exit(0)

# ── Ensure TradingView is up (auto-launch like brew) ────────────────────────
if not ensure_tv():
    print("ERROR: אין תקשורת ל-TradingView — עוצר.")
    sys.exit(1)

# ── Resolve EXCHANGE:TICKER for reliable storage ────────────────────────────
qsyms = qualify_tickers(symbols)
print(f"Qualified: {qsyms}")

# ── Write to DAYSCAN via REST (replace — holds the current run's picks) ──────
res = set_list('DAYSCAN', qsyms)
if res.get('err'):
    print(f"ERROR writing DAYSCAN: {res['err']}")
    sys.exit(1)
print(f"✅ DAYSCAN updated via REST — {len(res.get('stored', []))} symbols (status {res.get('status')})")
print(f"   stored: {res.get('stored', [])}")
