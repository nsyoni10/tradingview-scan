# -*- coding: utf-8 -*-
"""
ORB "Stocks in Play" (QuantConnect / Zarattini-Aziz) — בדיקה על 3 טיקרים.
נתונים: TradingView דרך tvdatafeed (5-דקות + יומי). זמנים בשעון ישראל (16:30 = פתיחת 09:30 ET).
כללים (כמו שהוא):
  טווח-פתיחה = בר 16:30 (5 דק'). כיוון: close>open → לונג, אחרת שורט.
  כניסה: פריצת high/low של טווח-הפתיחה (stop-market).
  סטופ: long = OR.high − k×ATR14 ; short = OR.low + k×ATR14.
  יציאה: סגירת הסשן (אין יעד רווח). מודדים % ו-R.
"""
import warnings, datetime as dt, sys, html, time
warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding='utf-8')
import logging; logging.getLogger('tvDatafeed').setLevel(logging.CRITICAL)
from tvDatafeed import TvDatafeed, Interval
import pandas as pd, numpy as np

TICKERS = [('NVDA','NASDAQ'), ('TSLA','NASDAQ'), ('AMD','NASDAQ')]
K_LIST = [0.1, 0.25, 0.5]      # מרחק סטופ במונחי ATR — בודקים כמה ערכים (לא מנחשים אחד)
OR_TIME = dt.time(16,30)       # פתיחת 09:30 ET בשעון ישראל
SESS_END = dt.time(22,55)

def get_hist_retry(sym, exch, interval, n_bars, tries=5):
    for i in range(tries):
        try:
            tvx = TvDatafeed()
            df = tvx.get_hist(sym, exch, interval=interval, n_bars=n_bars)
            if df is not None and len(df) > 0:
                return df
        except Exception:
            pass
        time.sleep(4)
    return None

def atr14(daily):
    h,l,c = daily['high'], daily['low'], daily['close']
    pc = c.shift(1)
    tr = pd.concat([h-l, (h-pc).abs(), (l-pc).abs()], axis=1).max(axis=1)
    return tr.rolling(14).mean()

def run_ticker(sym, exch):
    m5 = get_hist_retry(sym, exch, Interval.in_5_minute, 5000)
    dl = get_hist_retry(sym, exch, Interval.in_daily, 80)
    if m5 is None or dl is None: return []
    dl = dl.copy(); dl['ATR'] = atr14(dl)
    atr_by_date = {idx.date(): row['ATR'] for idx, row in dl.iterrows()}
    m5 = m5.copy(); m5['date'] = m5.index.date; m5['time'] = m5.index.time
    trades = []
    for d, day in m5.groupby('date'):
        day = day.sort_index()
        sess = day[(day['time'] >= OR_TIME) & (day['time'] <= SESS_END)]
        if len(sess) < 10: continue
        orbar = sess[sess['time'] == OR_TIME]
        if orbar.empty: continue
        o = orbar.iloc[0]
        # ATR מהיום הקודם (לא לוקח את היום עצמו)
        prevs = [dd for dd in atr_by_date if dd < d]
        if not prevs: continue
        atr = atr_by_date[max(prevs)]
        if not (atr and atr>0): continue
        long = o['close'] > o['open']
        short = o['close'] < o['open']
        if not (long or short): continue
        after = sess[sess['time'] > OR_TIME]
        if after.empty: continue
        eod_close = sess.iloc[-1]['close']
        for k in K_LIST:
            if long:
                lvl = o['high']; stop = o['high'] - k*atr
                trig = after[after['high'] >= lvl]
                if trig.empty: continue
                entry = lvl; ipos = trig.index[0]
                post = sess.loc[ipos:]
                hit = post[post['low'] <= stop]
                exitp = stop if not hit.empty else eod_close
                ret = (exitp/entry - 1)*100
            else:
                lvl = o['low']; stop = o['low'] + k*atr
                trig = after[after['low'] <= lvl]
                if trig.empty: continue
                entry = lvl; ipos = trig.index[0]
                post = sess.loc[ipos:]
                hit = post[post['high'] >= stop]
                exitp = stop if not hit.empty else eod_close
                ret = (entry/exitp - 1)*100
            risk = abs(entry-stop)
            R = ((exitp-entry) if long else (entry-exitp))/risk if risk>0 else 0
            trades.append({'sym':sym,'date':str(d),'dir':'L' if long else 'S','k':k,
                           'ret':round(ret,2),'R':round(R,2),'stopped':not hit.empty})
    return trades

def stats(rs):
    if not rs: return None
    a=np.array([t['ret'] for t in rs]); R=np.array([t['R'] for t in rs])
    return {'n':len(a),'win':round((a>0).mean()*100,1),'avg':round(a.mean(),2),
            'sumR':round(R.sum(),2),'avgR':round(R.mean(),2),
            'best':round(a.max(),2),'worst':round(a.min(),2),'stopped':round(np.mean([t['stopped'] for t in rs])*100,0)}

all_tr=[]
for sym,exch in TICKERS:
    print(f"מושך {sym}...")
    t = run_ticker(sym,exch); all_tr += t
    print(f"  {sym}: {len([x for x in t if x['k']==K_LIST[0]])} ימי-מסחר עם כניסה")

print(f"\nסה\"כ טריידים (לכל k): {len([t for t in all_tr if t['k']==K_LIST[0]])}")
rows=""
for k in K_LIST:
    for sym,_ in TICKERS:
        s=stats([t for t in all_tr if t['k']==k and t['sym']==sym])
        if s: rows+=f"<tr><td>{k}×ATR</td><td>{sym}</td><td>{s['n']}</td><td>{s['win']}%</td><td class='{'p' if s['avg']>0 else 'n'}'>{s['avg']:+}%</td><td>{s['avgR']:+}</td><td class='{'p' if s['sumR']>0 else 'n'}'>{s['sumR']:+}</td><td>{s['best']:+}%</td><td>{s['worst']:+}%</td><td>{s['stopped']:.0f}%</td></tr>"
    s=stats([t for t in all_tr if t['k']==k])
    if s: rows+=f"<tr style='background:#dde8fb;font-weight:bold'><td>{k}×ATR</td><td>הכל</td><td>{s['n']}</td><td>{s['win']}%</td><td class='{'p' if s['avg']>0 else 'n'}'>{s['avg']:+}%</td><td>{s['avgR']:+}</td><td class='{'p' if s['sumR']>0 else 'n'}'>{s['sumR']:+}</td><td>{s['best']:+}%</td><td>{s['worst']:+}%</td><td>{s['stopped']:.0f}%</td></tr>"

doc=f"""<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="UTF-8"><title>ORB — 3 טיקרים</title><style>
body{{font-family:Arial;background:#fff;color:#1a4fbf;font-size:13px;padding:14px;max-width:900px;margin:0 auto}}
h2{{font-size:18px}} table{{border-collapse:collapse;width:100%;font-size:12px}}
th,td{{border:1px solid #c5d4ee;padding:5px 7px;text-align:center}} th{{background:#1a4fbf;color:#fff}}
.p{{color:#0a7a28;font-weight:bold}} .n{{color:#b00;font-weight:bold}}
.note{{background:#eef3fb;border-radius:8px;padding:10px 14px;margin:8px 0;font-size:13px}}</style></head><body>
<h2>🧪 ORB "Stocks in Play" (QuantConnect) — בדיקה על 3 טיקרים</h2>
<div class="note">כללים: טווח-פתיחה = בר 09:30 (5 דק'); כניסה בפריצת high/low; סטופ = k×ATR14; יציאה בסגירה.
נתונים: <b>TradingView (tvdatafeed)</b>, 5-דקות, ~64 יום · NVDA/TSLA/AMD ·
בלי סינון "stocks in play" (3 טיקרים קבועים) · ללא עמלות.</div>
<table><thead><tr><th>סטופ</th><th>טיקר</th><th>טריידים</th><th>% מנצחים</th><th>תשואה ממוצעת</th><th>R ממוצע</th><th>סך R</th><th>הכי טוב</th><th>הכי גרוע</th><th>% נעצרו</th></tr></thead><tbody>{rows}</tbody></table>
<div class="note">R = רווח/סיכון. "% נעצרו" = כמה הגיעו לסטופ לפני הסגירה. סטופ צמוד (0.1×ATR) נעצר הרבה; רחב יותר נותן לטרייד מקום.</div>
</body></html>"""
open(r'C:\Users\nsyon\SCAN\orb_test.html','w',encoding='utf-8').write(doc)
print("Saved: orb_test.html")
for k in K_LIST:
    s=stats([t for t in all_tr if t['k']==k])
    print(f"k={k}: ", s)
