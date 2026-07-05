# -*- coding: utf-8 -*-
import brew, requests, json, sys, warnings, html, os, urllib.request
warnings.filterwarnings("ignore"); sys.stdout.reconfigure(encoding='utf-8')

HE = {'rank':'דירוג','symbol':'סמל','exchange':'בורסה','exchange_long':'בורסה (מלא)','sector':'סקטור',
'industry':'ענף','trending_score':'ציון מגמה','watchlist_count':'עוקבים','change_pct':'שינוי %',
'target':'יעד','sentiment_score':'ציון סנטימנט','avg_sentiment':'סנטימנט ממוצע','articles':'מס׳ כתבות',
'name':'שם','country':'מדינה','type':'סוג','match_score':'ציון התאמה','title':'כותרת','side':'צד',
'symbol_display':'סמל תצוגה','industry_name':'שם ענף'}
def he(c): return HE.get(c, c)

def changes(tk):
    try:
        r=requests.post('https://scanner.tradingview.com/america/scan',
            json={'symbols':{'tickers':tk},'columns':['change']},timeout=20,verify=False)
        return {d['s']:(d['d'][0] if d['d'] else None) for d in r.json().get('data',[])}
    except Exception as e: return {}

def flatten(d,p=''):
    o={}
    for k,v in d.items():
        key=f"{p}{k}"
        if isinstance(v,dict): o.update(flatten(v,key+'.'))
        elif isinstance(v,list): o[key]=', '.join(map(str,v)) if v else ''
        else: o[key]=v
    return o

# ---------- 1) StockTwits ----------
def src_stocktwits():
    recs=brew.fetch_stocktwits_bullish()
    tk=[f"{r['exchange']}:{r['symbol']}" for r in recs]; ch=changes(tk)
    rows=[]
    for r in recs:
        f=flatten(r); full=f"{r['exchange']}:{r['symbol']}"; c=ch.get(full)
        f['change_pct']=round(c,2) if isinstance(c,(int,float)) else None
        f['target']='CoffeeL' if (isinstance(c,(int,float)) and c>0) else ('CoffeeS' if isinstance(c,(int,float)) else 'SKIP')
        rows.append(f)
    return rows

# ---------- 2) Marketaux ----------
def src_marketaux():
    TOKEN='7bmudbr2ip3IlScoTLAPlPOucVGRNfLwmEfKYVXv'; H={'User-Agent':'Mozilla/5.0'}
    bag={}
    for pg in range(1,11):
        url=('https://api.marketaux.com/v1/news/all?countries=us&filter_entities=true'
             '&language=en&limit=3&page=%d&api_token=%s'%(pg,TOKEN))
        try: data=requests.get(url,headers=H,verify=False,timeout=20).json().get('data',[])
        except Exception: continue
        if not data: break
        for art in data:
            for e in art.get('entities',[]):
                if e.get('type')!='equity' or e.get('country')!='us': continue
                sym=e.get('symbol'); sc=e.get('sentiment_score')
                if not sym or sc is None: continue
                b=bag.setdefault(sym,{'symbol':sym,'name':e.get('name'),'exchange':e.get('exchange'),
                    'exchange_long':e.get('exchange_long'),'country':e.get('country'),'type':e.get('type'),
                    'industry':e.get('industry'),'match_score':e.get('match_score'),'_scores':[]})
                b['_scores'].append(sc)
    rows=[]
    for s,b in bag.items():
        avg=sum(b['_scores'])/len(b['_scores'])
        b['avg_sentiment']=round(avg,3); b['articles']=len(b['_scores']); b.pop('_scores')
        b['side']='CoffeeL' if avg>0 else ('CoffeeS' if avg<0 else '—')
        rows.append(b)
    rows.sort(key=lambda x:-x['avg_sentiment'])
    return rows

# ---------- 3) BenzingaNews ----------
def src_benzinga():
    SRC=r'C:\Users\nsyon\SCAN\_bz_news.json'
    if not os.path.exists(SRC): return [{'note':'אין _bz_news.json'}]
    syms=json.load(open(SRC,encoding='utf-8'))
    q=brew.qualify_tickers(syms); ch=changes(q)
    rows=[]
    for raw,full in zip(syms,q):
        ex=full.split(':')[0] if ':' in full else ''
        c=ch.get(full)
        rows.append({'symbol':raw,'exchange':ex,
            'change_pct':round(c,2) if isinstance(c,(int,float)) else None,
            'target':'CoffeeL' if (isinstance(c,(int,float)) and c>0) else ('CoffeeS' if isinstance(c,(int,float)) else 'SKIP')})
    return rows

def build(rows,title):
    if not rows: return f'<h3>{title}</h3><p>אין נתונים</p>'
    cols=[]
    for r in rows:
        for k in r:
            if k not in cols: cols.append(k)
    th=''.join(f'<th>{html.escape(str(he(c)))}<br><span class=en>{html.escape(str(c))}</span></th>' for c in cols)
    trs=''
    for r in rows:
        tgt=r.get('target') or r.get('side') or ''
        cls='L' if tgt=='CoffeeL' else ('S' if tgt=='CoffeeS' else '')
        tds=''
        for c in cols:
            v=r.get(c,''); v='' if v is None else v; s=html.escape(str(v))
            if len(s)>60: s=s[:60]+'…'
            tds+=f'<td>{s}</td>'
        trs+=f'<tr class="{cls}">{tds}</tr>'
    return (f'<h3>{title} — {len(rows)} רשומות · {len(cols)} שדות</h3>'
            f'<div class=wrap><table><thead><tr>{th}</tr></thead><tbody>{trs}</tbody></table></div>')

st=src_stocktwits(); mx=src_marketaux(); bz=src_benzinga()
doc=f'''<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="UTF-8"><title>3 פונקציות brew — כל השדות</title>
<style>body{{font-family:Arial;background:#fff;color:#1a4fbf;font-size:12px;padding:12px}}
h2{{font-size:18px}} h3{{font-size:15px;margin:18px 0 4px;border-top:2px solid #1a4fbf;padding-top:8px}}
.wrap{{overflow:auto;max-height:30vh;border:1px solid #c5d4ee}}
table{{border-collapse:collapse;font-size:11px}}
th,td{{border:1px solid #d8e2f4;padding:3px 6px;text-align:right;white-space:nowrap}}
th{{background:#1a4fbf;color:#fff;position:sticky;top:0}} .en{{font-size:9px;opacity:.7;direction:ltr}}
.L{{background:#e7f7ec}} .S{{background:#fdeaea}} td{{direction:ltr;text-align:left}}</style></head><body>
<h2>🔬 שלוש פונקציות brew — כל השדות שכל אחת מחזירה</h2>
{build(bz,'1 · BenzingaNews')}
{build(mx,'2 · Marketaux')}
{build(st,'3 · StockTwits')}
</body></html>'''
open(r'C:\Users\nsyon\SCAN\brew_3functions.html','w',encoding='utf-8').write(doc)
print("BenzingaNews fields:", len(bz[0]) if bz else 0, "records:", len(bz))
print("Marketaux   fields:", len(mx[0]) if mx else 0, "records:", len(mx))
print("StockTwits  fields:", len(st[0]) if st else 0, "records:", len(st))
print("Saved: brew_3functions.html")
