# -*- coding: utf-8 -*-
import warnings; warnings.filterwarnings('ignore')
import requests, pandas as pd, sys
sys.stdout.reconfigure(encoding='utf-8')
H={'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
r=requests.get('http://openinsider.com/latest-insider-sales', headers=H, timeout=25, verify=False)
tables=pd.read_html(r.text)
t=max(tables, key=lambda x: x.shape[0]*x.shape[1])
t.columns=[str(c).replace('\xa0',' ').strip() for c in t.columns]
out=[]
out.append('num tables: %d' % len(tables))
out.append('ROWS: %d' % len(t))
out.append('COLS: %s' % list(t.columns))
keep=[c for c in ['Ticker','Insider Name','Title','Trade Type','Price','Qty','Value'] if c in t.columns]
out.append(t[keep].head(6).to_string())
open(r'C:\Users\nsyon\SCAN\_oi_out.txt','w',encoding='utf-8').write('\n'.join(out))
print('done')
