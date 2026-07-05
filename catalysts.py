# -*- coding: utf-8 -*-
"""
catalysts.py — תשתית לטבלת קטליסטים. "לקחת, לא לכתוב מחדש".
מקור מכירות/קניות בעלים: openinsider.com (טבלת HTML מוכנה, פרסור pandas).
שדרוגי אנליסט: TODO — yfinance ticker.upgrades_downgrades (צריך עקיפת SSL) או מקור requests אחר.
"""
import warnings; warnings.filterwarnings('ignore')
import io, requests, pandas as pd

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
OI = 'http://openinsider.com/'

# מפות URL של openinsider (מסכים מובנים, מתעדכנים יומית מ-SEC)
OI_PAGES = {
    'sales':      'latest-insider-sales',         # מכירות בעלים
    'purchases':  'latest-insider-purchases',     # קניות בעלים
    'cluster_buy':'latest-cluster-buys',          # קניות-אשכול (כמה מנהלים)
}

KEEP = ['Filing Date','Trade Date','Ticker','Company Name','Insider Name',
        'Title','Trade Type','Price','Qty','Owned','ΔOwn','Value']

def fetch_openinsider(kind='sales'):
    """מושך טבלת openinsider לפי סוג ומחזיר DataFrame נקי."""
    url = OI + OI_PAGES[kind]
    r = requests.get(url, headers=H, timeout=25, verify=False)
    tables = pd.read_html(io.StringIO(r.text))           # pandas 3.0 → StringIO
    t = max(tables, key=lambda x: x.shape[0] * x.shape[1])
    t.columns = [str(c).replace('\xa0', ' ').strip() for c in t.columns]
    cols = [c for c in KEEP if c in t.columns]
    out = t[cols].copy()
    out.insert(0, 'Catalyst', {'sales':'מכירת בעלים','purchases':'קניית בעלים',
                               'cluster_buy':'קניית-אשכול'}[kind])
    return out.dropna(subset=['Ticker'])

def analyst_changes(tickers):
    """TODO שדרוגי/הורדות אנליסט. yfinance נחסם ב-SSL אצלנו —
    ייושם בנפרד (chart-API/מקור requests). placeholder לעת עתה."""
    return pd.DataFrame(columns=['Catalyst','Ticker','Firm','From','To','Action','Date'])

if __name__ == '__main__':
    import sys; sys.stdout.reconfigure(encoding='utf-8')
    frames = []
    for k in ['sales','purchases','cluster_buy']:
        try:
            df = fetch_openinsider(k)
            print(f'{k}: {len(df)} שורות')
            frames.append(df)
        except Exception as e:
            print(f'{k}: ERROR {e!r}')
    allc = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    allc.to_csv(r'C:\Users\nsyon\SCAN\catalysts.csv', index=False, encoding='utf-8-sig')
    print(f'\nסה"כ {len(allc)} קטליסטים → catalysts.csv')
    print(allc.head(8).to_string())
