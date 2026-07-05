# -*- coding: utf-8 -*-
# בדיקת tvdatafeed על רשימת YG — מראה את הברים עם תאריכים, בלי מסקנות.
import sys, warnings
sys.stdout.reconfigure(encoding='utf-8')
warnings.filterwarnings('ignore')
import logging; logging.disable(logging.WARNING)
import datetime as dt

from brew import ensure_tv, read_list, qualify_tickers
from tvDatafeed import TvDatafeed, Interval

ensure_tv()
bare = read_list('YG')
qual = qualify_tickers(bare)   # EXCHANGE:TICKER
print("היום:", dt.datetime.now().strftime('%Y-%m-%d %A'))
print("YG:", qual)

tv = TvDatafeed()

for q in qual:
    exch, sym = q.split(':') if ':' in q else ('NASDAQ', q)
    print(f"\n===================== {exch}:{sym} =====================")
    for label, iv, n in [('יומי', Interval.in_daily, 4), ('שבועי', Interval.in_weekly, 4), ('חודשי', Interval.in_monthly, 4)]:
        try:
            df = tv.get_hist(symbol=sym, exchange=exch, interval=iv, n_bars=n)
            print(f"--- {label} ---")
            print(df[['open', 'high', 'low', 'close']].to_string())
        except Exception as e:
            print(f"--- {label} --- שגיאה: {e}")
