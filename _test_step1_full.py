# -*- coding: utf-8 -*-
# מבחן מלא לשלב 1: להוציא את כל הטיקרים עם מחיר/גאפ/נפח פרה-מרקט, לסנן ולמיין — בקוד.
import sys, requests, urllib3
sys.stdout.reconfigure(encoding="utf-8")
urllib3.disable_warnings()

H = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
url = 'https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds=day_gainers&count=100'
quotes = requests.get(url, headers=H, verify=False, timeout=15).json()['finance']['result'][0]['quotes']
print("סה\"כ quotes שחזרו:", len(quotes))

# אילו שדות רלוונטיים קיימים בכלל?
q0 = quotes[0]
relevant = [k for k in q0.keys() if any(w in k.lower() for w in ('price','percent','change','volume','pre','regular'))]
print("\nשדות רלוונטיים ב-quote הראשון (", q0.get('symbol'), "):")
for k in sorted(relevant):
    print("   ", k, "=", q0.get(k))

# בניית הפלט לפי מה שהשלב דורש: gap%, price, premarket volume
print("\n================ ניסיון לבנות את פלט שלב 1 ================")
rows = []
for q in quotes:
    sym = q.get('symbol')
    price = q.get('regularMarketPrice')
    gap = q.get('regularMarketChangePercent')
    vol = q.get('regularMarketVolume')
    pre_price = q.get('preMarketPrice')
    pre_gap = q.get('preMarketChangePercent')
    rows.append((sym, price, gap, vol, pre_price, pre_gap))

print("דוגמה 5 שורות גולמיות (sym, price, regGap%, regVol, preMktPrice, preMktGap%):")
for r in rows[:5]:
    print("   ", r)

# סינון לפי הכללים: gap>5, price>3, premarket_volume>50000
# הערה: אם אין preMarketVolume — זו בדיוק השאלה. נבדוק אם השדה קיים בכלל.
has_pre_vol = 'preMarketVolume' in q0 or any('preMarketVolume' in q for q in quotes)
print("\nהאם קיים שדה 'preMarketVolume' באיזשהו quote?:", has_pre_vol)
