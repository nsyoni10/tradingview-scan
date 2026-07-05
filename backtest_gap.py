# -*- coding: utf-8 -*-
"""
Backtest — תזמון כניסה לגאפ-אפ.
סטאפ: פתיחה ≥3% מעל סגירת אתמול  וגם  פתיחה מעל גבוה-אתמול.
A = כניסה בפתיחה 09:30. B = כניסה ב-10:00/10:30/11:00 רק אם המחיר עדיין מעל גבוה-אתמול.
יציאה: סוף יום (סגירה) + סגירת יום למחרת. נתונים: Yahoo 5-דקות, 60 יום.
"""
import warnings, sys, html, math
warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding='utf-8')
import requests
import pandas as pd, numpy as np
H = {'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}

def fetch_chart(sym, interval, rng):
    url = (f'https://query1.finance.yahoo.com/v8/finance/chart/{sym}'
           f'?interval={interval}&range={rng}&includePrePost=false')
    try:
        j = requests.get(url, headers=H, verify=False, timeout=25).json()
        r = j['chart']['result'][0]
        ts = r['timestamp']; q = r['indicators']['quote'][0]
        tz = r['meta'].get('exchangeTimezoneName', 'America/New_York')
        df = pd.DataFrame({'Open':q['open'],'High':q['high'],'Low':q['low'],
                           'Close':q['close'],'Volume':q['volume']},
                          index=pd.to_datetime(ts, unit='s', utc=True).tz_convert(tz))
        return df.dropna(how='any')
    except Exception:
        return None

GAP = 0.03           # סף גאפ
DEC_TIMES = ['10:00','10:30','11:00']   # נקודות החלטה ל-B (ET)
MIN_PRICE = 5.0
MIN_VOL = 1_000_000

# בדיקה מהירה — יוניברס מצומצם לאימות הצינור
UNIV = "NVDA TSLA AMD META AAPL MSFT AMZN NFLX MU PLTR".split()

print(f"יוניברס: {len(UNIV)} טיקרים | מוריד יומי + 5-דקות מ-Yahoo chart API...")
daily_map, m5_map = {}, {}
for i, tkr in enumerate(UNIV):
    dd = fetch_chart(tkr, '1d', '120d')
    ii = fetch_chart(tkr, '5m', '60d')
    if dd is not None and len(dd): daily_map[tkr] = dd
    if ii is not None and len(ii): m5_map[tkr] = ii
    if (i+1) % 20 == 0: print(f"  ...{i+1}/{len(UNIV)}")
print(f"הורדו: {len(daily_map)} יומי | {len(m5_map)} 5-דקות")

def get(dmap, tkr):
    return dmap.get(tkr)

events = []   # כל אירוע גאפ
liquid_ok = 0
for tkr in UNIV:
    dd = get(daily_map, tkr)
    ii = get(m5_map, tkr)
    if dd is None or ii is None: continue
    # liquidity
    if float(dd['Close'].iloc[-1]) < MIN_PRICE: continue
    if float(dd['Volume'].tail(30).mean()) < MIN_VOL: continue
    liquid_ok += 1
    # intraday → ET, dict by date
    idx = ii.index
    if idx.tz is None: idx = idx.tz_localize('UTC')
    ii = ii.copy(); ii.index = idx.tz_convert('America/New_York')
    valid_dates = set(ii.index.normalize().date)
    # price at decision time helper
    def price_at(date, hhmm):
        h, m = map(int, hhmm.split(':'))
        day = ii[ii.index.date == date]
        if day.empty: return None
        sel = day[(day.index.hour == h) & (day.index.minute == m)]
        if sel.empty:
            # נסה את הבר הקרוב ביותר אחרי הזמן (עד 15 דק')
            after = day[(day.index.hour*60+day.index.minute) >= h*60+m]
            if after.empty: return None
            sel = after.iloc[[0]]
            if (sel.index.hour[0]*60+sel.index.minute[0]) - (h*60+m) > 15: return None
        return float(sel['Open'].iloc[0])
    # daily loop
    dates = list(dd.index)
    for k in range(1, len(dates)):
        D = dates[k].date()
        if D not in valid_dates: continue          # רק בחלון 60 יום של 5-דקות
        prev_close = float(dd['Close'].iloc[k-1]); prev_high = float(dd['High'].iloc[k-1])
        op = float(dd['Open'].iloc[k]); cl = float(dd['Close'].iloc[k])
        if not (prev_close>0 and op>0): continue
        gap = op/prev_close - 1
        if gap < GAP: continue
        if not (op > prev_high): continue          # מעל גבוה-אתמול
        nxt = float(dd['Close'].iloc[k+1]) if k+1 < len(dates) else np.nan
        ev = {'tkr':tkr,'date':str(D),'gap':round(gap*100,2),'open':op,
              'eod':cl,'next':nxt,'prev_high':prev_high,
              'A_eod':round((cl/op-1)*100,2),
              'A_next':round((nxt/op-1)*100,2) if not math.isnan(nxt) else None}
        for T in DEC_TIMES:
            p = price_at(D, T)
            held = (p is not None) and (p > prev_high)
            ev[f'B_{T}_held'] = held
            ev[f'B_{T}_eod'] = round((cl/p-1)*100,2) if held else None
            ev[f'B_{T}_next'] = round((nxt/p-1)*100,2) if (held and not math.isnan(nxt)) else None
        events.append(ev)

print(f"מניות שעברו סחירות: {liquid_ok} | אירועי גאפ: {len(events)}")

def stats(vals):
    v = [x for x in vals if x is not None and not (isinstance(x,float) and math.isnan(x))]
    if not v: return None
    a = np.array(v, float)
    return {'n':len(a),'win':round((a>0).mean()*100,1),'avg':round(a.mean(),2),
            'med':round(float(np.median(a)),2),'best':round(a.max(),2),'worst':round(a.min(),2),
            'sum':round(a.sum(),2)}

def row(label, s):
    if not s: return f"<tr><td>{label}</td><td colspan=7>—</td></tr>"
    cl = 'pos' if s['avg']>0 else 'neg'
    return (f"<tr><td>{label}</td><td>{s['n']}</td><td>{s['win']}%</td>"
            f"<td class={cl}>{s['avg']:+}%</td><td>{s['med']:+}%</td>"
            f"<td class=pos>{s['best']:+}%</td><td class=neg>{s['worst']:+}%</td><td>{s['sum']:+}%</td></tr>")

def section(hz):
    A = stats([e[f'A_{hz}'] for e in events])
    rows = row('A — כניסה מיידית 09:30', A)
    for T in DEC_TIMES:
        B = stats([e[f'B_{T}_{hz}'] for e in events])
        rows += row(f'B — המתנה עד {T}', B)
    return f"""<h3>אופק יציאה: {'סוף יום' if hz=='eod' else 'סגירת יום למחרת'}</h3>
    <table><thead><tr><th>אסטרטגיה</th><th>טריידים</th><th>% מנצחים</th><th>תשואה ממוצעת</th>
    <th>חציון</th><th>הכי טוב</th><th>הכי גרוע</th><th>סך תשואה</th></tr></thead><tbody>{rows}</tbody></table>"""

# ניתוח פספוס: A נכנס, B דילג (לא החזיק עד T)
def miss(hz):
    out = ""
    for T in DEC_TIMES:
        skipped = [e for e in events if not e[f'B_{T}_held']]
        s = stats([e[f'A_{hz}'] for e in skipped])
        if not s:
            out += f"<tr><td>{T}</td><td>0</td><td colspan=4>אין דילוגים</td></tr>"; continue
        verdict = "ההמתנה הצילה ✅" if s['avg']<0 else "ההמתנה עלתה ❌"
        cl = 'pos' if s['avg']<0 else 'neg'
        out += (f"<tr><td>{T}</td><td>{s['n']}</td><td>{s['win']}%</td>"
                f"<td>{s['avg']:+}%</td><td>{s['sum']:+}%</td><td class={cl}>{verdict}</td></tr>")
    return f"""<h3>ניתוח פספוס — מה A עשה על הטריידים ש-B דילג ({'סוף יום' if hz=='eod' else 'יום למחרת'})</h3>
    <table><thead><tr><th>זמן B</th><th>דילוגים</th><th>% מנצחים (אילו נכנסו מיידית)</th>
    <th>תשואת A ממוצעת על הדילוגים</th><th>סך</th><th>פסיקה</th></tr></thead><tbody>{out}</tbody></table>"""

# פירוט אירועים
det = ""
for e in sorted(events, key=lambda x:-x['gap'])[:60]:
    det += (f"<tr><td>{e['tkr']}</td><td>{e['date']}</td><td>{e['gap']:+}%</td>"
            f"<td>{e['A_eod']:+}%</td><td>{'✔' if e['B_11:00_held'] else '�—'}</td>"
            f"<td>{(str(e['B_11:00_eod'])+'%') if e['B_11:00_eod'] is not None else '—'}</td></tr>")

doc = f"""<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="UTF-8">
<title>Backtest — תזמון כניסה לגאפ</title><style>
body{{font-family:Arial;background:#fff;color:#1a4fbf;font-size:13px;padding:14px;max-width:1000px;margin:0 auto}}
h2{{font-size:19px}} h3{{font-size:15px;margin:18px 0 6px;border-top:2px solid #1a4fbf;padding-top:8px}}
table{{border-collapse:collapse;width:100%;font-size:12px;margin-bottom:6px}}
th,td{{border:1px solid #c5d4ee;padding:5px 8px;text-align:center}}
th{{background:#1a4fbf;color:#fff}} .pos{{color:#0a7a28;font-weight:bold}} .neg{{color:#b00;font-weight:bold}}
.note{{background:#eef3fb;border-radius:8px;padding:10px 14px;font-size:13px;margin:8px 0}}</style></head><body>
<h2>🧪 Backtest — מתי להיכנס לגאפ-אפ?</h2>
<div class="note">סטאפ: פתיחה ≥<b>{int(GAP*100)}%</b> מעל סגירת אתמול <b>וגם</b> מעל גבוה-אתמול ·
יוניברס: Nasdaq-100 ({liquid_ok} עברו סחירות) · <b>{len(events)} אירועי גאפ</b> ·
נתונים: Yahoo 5-דקות, 60 יום · ללא סטופ/עמלות (פיילוט).</div>
{section('eod')}
{section('next')}
{miss('eod')}
{miss('next')}
<h3>פירוט (60 הגאפים הגדולים) — A_eod ועמודת "B החזיק עד 11:00"</h3>
<table><thead><tr><th>סמל</th><th>תאריך</th><th>גאפ</th><th>תשואת A סוף-יום</th><th>B@11:00 החזיק?</th><th>תשואת B@11:00</th></tr></thead><tbody>{det}</tbody></table>
</body></html>"""
open(r'C:\Users\nsyon\SCAN\gap_backtest.html','w',encoding='utf-8').write(doc)
print("Saved: gap_backtest.html")

# Console summary
for hz in ['eod','next']:
    print(f"\n=== אופק {hz} ===")
    print("A מיידי:", stats([e[f'A_{hz}'] for e in events]))
    for T in DEC_TIMES:
        print(f"B {T}:", stats([e[f'B_{T}_{hz}'] for e in events]))
