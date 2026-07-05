# -*- coding: utf-8 -*-
# pmg_yesthigh.py — שלב 3 של preMarketGaps (סקריפט מוגדר, לא אלתור).
# קורא _pmg_top10.json (חייב להכיל symbol + price), שולף לכל טיקר את הגבוה
# של אתמול מ-Yahoo, מסמן above_yest_high = price > yest_high, וכותב חזרה.
#
# שימוש: python pmg_yesthigh.py
import json, urllib.request, ssl, sys
import datetime as _dt
sys.stdout.reconfigure(encoding='utf-8')

PATH = "C:/Users/nsyon/SCAN/_pmg_top10.json"


def yest_high(sym):
    """הגבוה של הבר היומי המלא האחרון (אתמול). מדלג על בר היום אם רץ תוך-יומי."""
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}?interval=1d&range=15d"
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
        d = json.loads(urllib.request.urlopen(req, timeout=15, context=ctx).read())
        res = d['chart']['result'][0]
        ts = res['timestamp']; highs = res['indicators']['quote'][0]['high']
        last = _dt.datetime.utcfromtimestamp(ts[-1]).date()
        idx = -2 if last == _dt.datetime.utcnow().date() else -1
        while idx >= -len(highs) and highs[idx] is None:
            idx -= 1
        return round(highs[idx], 2)
    except Exception as e:
        print(f"  yest_high {sym}: ERR {e}")
        return None


def main():
    with open(PATH) as f:
        rows = json.load(f)

    print(f"{'TICKER':8s} {'PRICE':>9s} {'YEST_HIGH':>10s}  ABOVE")
    for r in rows:
        sym = r['symbol']; price = r['price']
        yh = yest_high(sym)
        above = bool(yh is not None and price > yh)
        r['yest_high'] = yh
        r['above_yest_high'] = above
        print(f"{sym:8s} {price:>9.2f} {('' if yh is None else f'{yh:.2f}'):>10s}  {above}")

    with open(PATH, 'w') as f:
        json.dump(rows, f, indent=2)

    interesting = [r['symbol'] for r in rows if r['above_yest_high']]
    print(f"\n✅ נכתב {PATH}")
    print(f"   מעניינים (מעל גבוה אתמול): {interesting if interesting else 'אין'}")


if __name__ == '__main__':
    main()
