# -*- coding: utf-8 -*-
# אימות tvdatafeed: מחזיר גבוה של אתמול ושל שבוע-שעבר מ-TradingView?
import sys, warnings
sys.stdout.reconfigure(encoding='utf-8')
warnings.filterwarnings('ignore')
import logging; logging.disable(logging.WARNING)

from tvDatafeed import TvDatafeed, Interval

tv = TvDatafeed()  # בלי login — unauthorized_user_token

for sym, exch in [('AAPL', 'NASDAQ'), ('META', 'NASDAQ')]:
    print(f"\n===== {exch}:{sym} =====")

    d = tv.get_hist(symbol=sym, exchange=exch, interval=Interval.in_daily, n_bars=5)
    print("יומי (5 ברים אחרונים):")
    print(d[['open', 'high', 'low', 'close']].to_string())
    print(f"  → אתמול (הבר המלא האחרון) גבוה = {d['high'].iloc[-2]:.2f} | סגירה = {d['close'].iloc[-2]:.2f}")

    w = tv.get_hist(symbol=sym, exchange=exch, interval=Interval.in_weekly, n_bars=4)
    print("שבועי (4 ברים אחרונים):")
    print(w[['open', 'high', 'low', 'close']].to_string())
    print(f"  → שבוע-שעבר גבוה = {w['high'].iloc[-2]:.2f} | נמוך = {w['low'].iloc[-2]:.2f}")

    m = tv.get_hist(symbol=sym, exchange=exch, interval=Interval.in_monthly, n_bars=4)
    print(f"  → חודש-שעבר גבוה = {m['high'].iloc[-2]:.2f} | נמוך = {m['low'].iloc[-2]:.2f}")
