# -*- coding: utf-8 -*-
import brew, json, requests, sys, warnings, html
warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding='utf-8')

def get_changes(tickers):
    r = requests.post('https://scanner.tradingview.com/america/scan',
                      json={'symbols':{'tickers':tickers},'columns':['change']},
                      timeout=20, verify=False)
    data = r.json().get('data', [])
    return {d['s']: (d['d'][0] if d['d'] else None) for d in data}

def flatten(d, prefix=''):
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + '.'))
        elif isinstance(v, list):
            out[key] = ', '.join(map(str, v)) if v else ''
        else:
            out[key] = v
    return out

recs = brew.fetch_stocktwits_bullish()
tickers = [f"{r['exchange']}:{r['symbol']}" for r in recs]
chg = get_changes(tickers)

flat = []
allcols = []
for r in recs:
    f = flatten(r)
    full = f"{r['exchange']}:{r['symbol']}"
    c = chg.get(full)
    f['_change_pct'] = (round(c,2) if isinstance(c,(int,float)) else None)
    f['_target'] = 'CoffeeL' if (isinstance(c,(int,float)) and c>0) else ('CoffeeS' if isinstance(c,(int,float)) else 'SKIP')
    flat.append(f)
    for k in f:
        if k not in allcols: allcols.append(k)

# move identifiers + result fields to front
front = ['rank','symbol','exchange','_change_pct','_target']
cols = [c for c in front if c in allcols] + [c for c in allcols if c not in front]

print(f"TOTAL FIELDS PER RECORD: {len(allcols)}")
print(f"RECORDS: {len(flat)}")

# Build wide HTML
th = ''.join(f'<th>{html.escape(str(c))}</th>' for c in cols)
trs = ''
for f in flat:
    tgt = f.get('_target','')
    cls = 'L' if tgt=='CoffeeL' else ('S' if tgt=='CoffeeS' else '')
    tds = ''
    for c in cols:
        v = f.get(c, '')
        v = '' if v is None else v
        s = html.escape(str(v))
        if len(s) > 80: s = s[:80] + '…'
        tds += f'<td>{s}</td>'
    trs += f'<tr class="{cls}">{tds}</tr>\n'

doc = f'''<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="UTF-8">
<title>StockTwits — כל השדות</title><style>
body{{font-family:Arial;background:#fff;color:#1a4fbf;font-size:12px;padding:10px;}}
h2{{font-size:17px;}} .wrap{{overflow:auto;max-height:80vh;border:1px solid #c5d4ee;}}
table{{border-collapse:collapse;font-size:11px;direction:ltr;}}
th,td{{border:1px solid #d8e2f4;padding:3px 6px;white-space:nowrap;text-align:left;}}
th{{background:#1a4fbf;color:#fff;position:sticky;top:0;}}
td:first-child,th:first-child,td:nth-child(2),th:nth-child(2){{position:sticky;background:#eef3fb;}}
td:first-child,th:first-child{{left:0;}} td:nth-child(2),th:nth-child(2){{left:42px;}}
th:first-child,th:nth-child(2){{background:#1a4fbf;}}
.L{{background:#e7f7ec;}} .S{{background:#fdeaea;}}
.note{{background:#eef3fb;border-radius:8px;padding:8px 12px;margin:8px 0;direction:rtl;font-size:13px;}}
</style></head><body>
<h2>🧪 StockTwits — כל השדות שהוחזרו</h2>
<div class="note"><b>3 ההרצות יצאו זהות בייט-בבייט</b> — לכן טבלה אחת מייצגת את שלושתן.<br>
<b>{len(allcols)} שדות</b> לכל רשומה · <b>{len(flat)} רשומות</b> · ירוק=CoffeeL, אדום=CoffeeS. גלילה אופקית לכל השדות.</div>
<div class="wrap"><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>
</body></html>'''

with open('C:/Users/nsyon/SCAN/st_fields.html','w',encoding='utf-8') as fp:
    fp.write(doc)
print("ALL COLUMNS:")
print(cols)
print("Saved: st_fields.html")
