# -*- coding: utf-8 -*-
# בדיקה: אילו עמודות TradingView scanner נותנות אתמול (close/high/low) ופרה-מרקט.
import sys, requests, urllib3
sys.stdout.reconfigure(encoding="utf-8")
urllib3.disable_warnings()

SCAN = 'https://scanner.tradingview.com/america/scan'
HDR = {'User-Agent': 'Mozilla/5.0'}

# עמודות מועמדות — אתמול ופרה-מרקט
cand = [
    # פרה-מרקט
    'premarket_high', 'premarket_low', 'premarket_open', 'premarket_close',
    'premarket_change', 'premarket_change_abs', 'premarket_volume',
    # אתמול / יומי קודם
    'high', 'low', 'close', 'open',
    'high|1D', 'low|1D', 'close|1D', 'open|1D',
    'price_52_week_high', 'price_52_week_low',
    'High.1M', 'Low.1M',
]

tickers = ['NASDAQ:AAPL', 'NASDAQ:META']
r = requests.post(SCAN, headers=HDR, json={'symbols': {'tickers': tickers}, 'columns': cand},
                  verify=False, timeout=25)
print("HTTP", r.status_code)
j = r.json()
if 'data' not in j:
    print("תגובה:", j)
    sys.exit(0)
for row in j['data']:
    print("\n", row['s'])
    for name, val in zip(cand, row['d']):
        print(f"    {name:24} = {val}")
