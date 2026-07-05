# -*- coding: utf-8 -*-
import brew, requests, sys, warnings, html
warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding='utf-8')

def get_changes(tickers):
    r = requests.post('https://scanner.tradingview.com/america/scan',
                      json={'symbols':{'tickers':tickers},'columns':['change']},
                      timeout=20, verify=False)
    data = r.json().get('data', [])
    return {d['s']: (d['d'][0] if d['d'] else None) for d in data}

COLS = ['rank','symbol','exchange','sector','industry','trending_score','watchlist_count','change_pct','target']

def run_once():
    recs = brew.fetch_stocktwits_bullish()
    tickers = [f"{r['exchange']}:{r['symbol']}" for r in recs]
    chg = get_changes(tickers)
    rows = []
    for r in recs:
        full = f"{r['exchange']}:{r['symbol']}"
        c = chg.get(full)
        tgt = 'CoffeeL' if (isinstance(c,(int,float)) and c>0) else ('CoffeeS' if isinstance(c,(int,float)) else 'SKIP')
        rows.append({'rank':r.get('rank'),'symbol':r.get('symbol'),'exchange':r.get('exchange'),
                     'sector':r.get('sector'),'industry':r.get('industry'),
                     'trending_score':round(r.get('trending_score',0),2),'watchlist_count':r.get('watchlist_count'),
                     'change_pct':(round(c,2) if isinstance(c,(int,float)) else None),'target':tgt})
    return rows

def table(rows, n):
    L=sum(1 for x in rows if x['target']=='CoffeeL'); S=sum(1 for x in rows if x['target']=='CoffeeS')
    th=''.join(f'<th>{c}</th>' for c in COLS)
    trs=''
    for x in rows:
        cls='L' if x['target']=='CoffeeL' else ('S' if x['target']=='CoffeeS' else '')
        tds=''.join(f'<td>{html.escape(str("" if x[c] is None else x[c]))}</td>' for c in COLS)
        trs+=f'<tr class="{cls}">{tds}</tr>'
    return f'<h3>הרצה {n} — {len(rows)} רשומות · {L} CoffeeL · {S} CoffeeS</h3><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table>'

runs=[run_once() for _ in range(3)]
# identity check
ident = (runs[0]==runs[1]==runs[2])
secs=''.join(table(runs[i], i+1) for i in range(3))
doc=f'''<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="UTF-8"><title>StockTwits 3 הרצות</title>
<style>body{{font-family:Arial;background:#fff;color:#1a4fbf;font-size:12px;padding:12px;}}
h3{{font-size:15px;margin:14px 0 4px;}} table{{border-collapse:collapse;font-size:11px;direction:ltr;margin-bottom:8px;}}
th,td{{border:1px solid #d8e2f4;padding:3px 6px;text-align:left;white-space:nowrap;}}
th{{background:#1a4fbf;color:#fff;}} .L{{background:#e7f7ec;}} .S{{background:#fdeaea;}}
.note{{background:#eef3fb;border-radius:8px;padding:8px 12px;direction:rtl;font-size:13px;}}</style></head><body>
<h2>🧪 StockTwits — 3 הרצות (נתון גולמי)</h2>
<div class="note">בדיקת זהות אוטומטית: שלוש ההרצות {"זהות לחלוטין ✔" if ident else "<b>שונות ✗</b>"}.</div>
{secs}</body></html>'''
open('C:/Users/nsyon/SCAN/st_3runs.html','w',encoding='utf-8').write(doc)
print("identical:", ident)
print("Saved: st_3runs.html")
