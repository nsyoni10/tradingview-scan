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

def flatten(d, prefix=''):
    out={}
    for k,v in d.items():
        key=f"{prefix}{k}"
        if isinstance(v,dict): out.update(flatten(v,key+'.'))
        elif isinstance(v,list): out[key]=', '.join(map(str,v)) if v else ''
        else: out[key]=v
    return out

def run_once():
    recs=brew.fetch_stocktwits_bullish()
    tickers=[f"{r['exchange']}:{r['symbol']}" for r in recs]
    chg=get_changes(tickers)
    flat=[]; cols=[]
    for r in recs:
        f=flatten(r); full=f"{r['exchange']}:{r['symbol']}"; c=chg.get(full)
        f['_change_pct']=(round(c,2) if isinstance(c,(int,float)) else None)
        f['_target']='CoffeeL' if (isinstance(c,(int,float)) and c>0) else ('CoffeeS' if isinstance(c,(int,float)) else 'SKIP')
        flat.append(f)
        for k in f:
            if k not in cols: cols.append(k)
    front=['rank','symbol','exchange','_change_pct','_target']
    cols=[c for c in front if c in cols]+[c for c in cols if c not in front]
    return flat, cols

def table(flat, cols, n):
    L=sum(1 for x in flat if x.get('_target')=='CoffeeL'); S=sum(1 for x in flat if x.get('_target')=='CoffeeS')
    th=''.join(f'<th>{html.escape(str(c))}</th>' for c in cols)
    trs=''
    for x in flat:
        cls='L' if x.get('_target')=='CoffeeL' else ('S' if x.get('_target')=='CoffeeS' else '')
        tds=''
        for c in cols:
            v=x.get(c,''); v='' if v is None else v; s=html.escape(str(v))
            if len(s)>70: s=s[:70]+'…'
            tds+=f'<td>{s}</td>'
        trs+=f'<tr class="{cls}">{tds}</tr>'
    return (f'<h3>הרצה {n} — {len(flat)} רשומות · {len(cols)} שדות · {L} CoffeeL · {S} CoffeeS</h3>'
            f'<div class="wrap"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')

runs=[run_once() for _ in range(3)]
ident=(runs[0][0]==runs[1][0]==runs[2][0])
secs=''.join(table(runs[i][0],runs[i][1],i+1) for i in range(3))
doc=f'''<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="UTF-8"><title>StockTwits 3 הרצות — כל השדות</title>
<style>body{{font-family:Arial;background:#fff;color:#1a4fbf;font-size:12px;padding:12px;}}
h2{{font-size:17px;}} h3{{font-size:14px;margin:16px 0 4px;}}
.wrap{{overflow:auto;max-height:32vh;border:1px solid #c5d4ee;}}
table{{border-collapse:collapse;font-size:11px;direction:ltr;}}
th,td{{border:1px solid #d8e2f4;padding:3px 6px;text-align:left;white-space:nowrap;}}
th{{background:#1a4fbf;color:#fff;position:sticky;top:0;}}
.L{{background:#e7f7ec;}} .S{{background:#fdeaea;}}
.note{{background:#eef3fb;border-radius:8px;padding:8px 12px;direction:rtl;font-size:13px;}}</style></head><body>
<h2>🧪 StockTwits — 3 הרצות · כל {len(runs[0][1])} השדות</h2>
<div class="note">בדיקת זהות אוטומטית: שלוש ההרצות {"זהות לחלוטין ✔" if ident else "<b>שונות ✗</b>"}. גלילה אופקית = כל השדות, גלילה אנכית בכל בלוק = 25 הרשומות.</div>
{secs}</body></html>'''
open('C:/Users/nsyon/SCAN/st_3runs_full.html','w',encoding='utf-8').write(doc)
print("identical:", ident, "| fields:", len(runs[0][1]), "| records:", len(runs[0][0]))
print("Saved: st_3runs_full.html")
