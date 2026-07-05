# -*- coding: utf-8 -*-
import brew, json, requests, sys, warnings
warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding='utf-8')

def get_changes(tickers):
    try:
        r = requests.post('https://scanner.tradingview.com/america/scan',
                          json={'symbols': {'tickers': tickers}, 'columns': ['change']},
                          timeout=20, verify=False)
        data = r.json().get('data', [])
        return {d['s']: (d['d'][0] if d['d'] else None) for d in data}
    except Exception as e:
        return {'_error': repr(e)}

for run in (1, 2, 3):
    recs = brew.fetch_stocktwits_bullish()
    tickers = [f"{r['exchange']}:{r['symbol']}" for r in recs]
    chg = get_changes(tickers)
    if '_error' in chg:
        print(f"=====RUN {run} SCANNER ERROR: {chg['_error']}=====")
        continue
    L=S=K=0; rows=[]
    for r in recs:
        full = f"{r['exchange']}:{r['symbol']}"
        c = chg.get(full)
        if isinstance(c,(int,float)): tgt = 'CoffeeL' if c>0 else 'CoffeeS'
        else: tgt = 'SKIP'
        if tgt=='CoffeeL':L+=1
        elif tgt=='CoffeeS':S+=1
        else:K+=1
        rows.append({'rank':r.get('rank'),'symbol':r.get('symbol'),'exchange':r.get('exchange'),
                     'sector':r.get('sector'),'trending_score':round(r.get('trending_score',0),2),
                     'watchlist_count':r.get('watchlist_count'),
                     'change_pct':(round(c,2) if isinstance(c,(int,float)) else None),'target':tgt})
    print(f"=====RUN {run} count={len(rows)} L={L} S={S} SKIP={K}=====")
    print(json.dumps(rows, ensure_ascii=False))
