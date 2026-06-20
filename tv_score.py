# -*- coding: utf-8 -*-
"""
tv_score.py — מנוע ניקוד dayscan מבוסס TradingView (אמת, אפס hardcode).
זרימה: ensure_tv → קריאת CoffeeL/CoffeeS → סינון סחירות → ציון BULL
(טכני 3 טווחים + בונוס עקביות + אנליסטים 90:10) → TOP LONG/SHORT → HTML.

כל הנתונים חיים מ-scanner.tradingview.com. הציון BULL מחושב על ידי הסקריפט מהנתונים האמיתיים.
"""
import json, sys, requests, urllib3, urllib.request, websocket
import html as _html
import brew
urllib3.disable_warnings()
sys.stdout.reconfigure(encoding='utf-8')

# ── פרמטרים מאושרים ──
MIN_PRICE, MIN_VOL, MIN_ATRP = 10.0, 100_000, 2.0
W_TECH, W_ANALYST, CONSIST = 0.9, 0.1, 0.15
SCAN = 'https://scanner.tradingview.com/america/scan'
H = {'User-Agent': 'Mozilla/5.0'}
COLS = ['close', 'volume', 'ATR',
        'Recommend.All', 'Recommend.All|1W', 'Recommend.All|1M',
        'recommendation_mark',
        'price_52_week_high', 'price_52_week_low',
        'high|1M', 'low|1M', 'high|1W', 'low|1W']


def word(v):
    if v is None: return 'N/A'
    if v >= 0.5: return 'Strong Buy'
    if v >= 0.1: return 'Buy'
    if v > -0.1: return 'Neutral'
    if v > -0.5: return 'Sell'
    return 'Strong Sell'


def analyst_word(mark):
    """המלצת אנליסטים מ-recommendation_mark (1=Strong Buy … 5=Strong Sell)."""
    if not mark: return '—'
    if mark <= 1.5: return 'Strong Buy'
    if mark <= 2.5: return 'Buy'
    if mark <= 3.5: return 'Hold'
    if mark <= 4.5: return 'Sell'
    return 'Strong Sell'


def read_list_full(name):
    """קורא watchlist ומחזיר סמלים מלאים EXCHANGE:TICKER (בלי לקצץ בורסה)."""
    pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
    page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
    ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20, header={'Origin': 'http://localhost'})
    mid = [1]
    def run_js(code):
        m = mid[0]; mid[0] += 1
        ws.send(json.dumps({'id': m, 'method': 'Runtime.evaluate', 'params': {'expression': code, 'returnByValue': True, 'awaitPromise': True}}))
        for _ in range(120):
            r = json.loads(ws.recv())
            if r.get('id') == m:
                return r.get('result', {}).get('result', {}).get('value', '')
        return ''
    raw = run_js("(async function(){var L=(await (await fetch('/api/v1/symbols_list/custom/',{credentials:'include'})).json()).find(function(l){return l.name==='" + name + "';});return L?JSON.stringify(L.symbols||[]):'[]';})()")
    ws.close()
    return [s for s in json.loads(raw or '[]') if ':' in s]


def scan(tickers):
    out = {}
    for i in range(0, len(tickers), 200):
        body = {'symbols': {'tickers': tickers[i:i + 200]}, 'columns': COLS}
        r = requests.post(SCAN, headers=H, json=body, verify=False, timeout=25).json()
        for row in r.get('data', []):
            out[row['s']] = dict(zip(COLS, row['d']))
    return out


def passes(d):
    p, v, a = d.get('close'), d.get('volume'), d.get('ATR')
    return bool(p and v and a) and p > MIN_PRICE and v > MIN_VOL and (a / p * 100) > MIN_ATRP


def score(d):
    full = [d.get('Recommend.All'), d.get('Recommend.All|1W'), d.get('Recommend.All|1M')]
    present = [x for x in full if x is not None]
    if not present:
        return None
    tech = sum(present) / len(present)
    if all(x is not None for x in full):
        if all(x > 0 for x in full): tech += CONSIST
        elif all(x < 0 for x in full): tech -= CONSIST
    mark = d.get('recommendation_mark')
    analyst = (3.0 - mark) / 2.0 if mark else 0.0
    bull = W_TECH * tech + W_ANALYST * analyst
    # סקאלה ידידותית: −5 (Strong Sell בכל הטווחים) … +5 (Strong Buy בכל הטווחים)
    # מקסימום BULL תיאורטי = 0.9×1.15 + 0.1×1.0 = 1.135 → גורם 5/1.135
    bull5 = round(bull * (5.0 / 1.135), 2)
    return {'bull': round(bull, 3), 'bull5': bull5, 'tech': round(tech, 3),
            'analyst': round(analyst, 3), 'tf': full, 'mark': mark, 'price': d.get('close'),
            'w52_high': d.get('price_52_week_high'), 'w52_low': d.get('price_52_week_low'),
            'm_high': d.get('high|1M'), 'm_low': d.get('low|1M'),
            'w_high': d.get('high|1W'), 'w_low': d.get('low|1W')}


def build(side_syms, data, side):
    rows = []
    for s in side_syms:
        d = data.get(s)
        if not d or not passes(d):
            continue
        sc = score(d)
        if not sc:
            continue
        if side == 'long' and sc['bull'] > 0:
            rows.append((s, sc))
        elif side == 'short' and sc['bull'] < 0:
            rows.append((s, sc))
    rows.sort(key=lambda x: x[1]['bull'], reverse=(side == 'long'))
    return rows


def main():
    if not brew.ensure_tv():
        print("ERROR: אין תקשורת ל-TradingView — עוצר.")
        return
    ql = read_list_full('CoffeeL')
    qs = read_list_full('CoffeeS')
    print(f"CoffeeL: {len(ql)} | CoffeeS: {len(qs)}")
    data = scan(list(dict.fromkeys(ql + qs)))
    longs = build(ql, data, 'long')
    shorts = build(qs, data, 'short')
    print(f"\nעברו סינון+שער → LONG: {len(longs)} | SHORT: {len(shorts)}\n")
    print("TOP LONG:")
    for s, sc in longs[:10]:
        print(f"  {s.split(':')[-1]:6s} SCORE={sc['bull5']:+.2f}  TF={[word(x) for x in sc['tf']]}")
    print("\nTOP SHORT:")
    for s, sc in shorts[:10]:
        print(f"  {s.split(':')[-1]:6s} SCORE={sc['bull5']:+.2f}  TF={[word(x) for x in sc['tf']]}")

    # ── כתיבת _top10 לצייר/watchlist: symbol + ציון + 6 רמות אובייקטיביות ──
    def to_top10(rows):
        out = []
        for s, sc in rows[:10]:
            out.append({'symbol': s.split(':')[-1], 'bull5': sc['bull5'], 'price': sc['price'],
                        'analyst': analyst_word(sc['mark']),
                        'w52_high': sc['w52_high'], 'w52_low': sc['w52_low'],
                        'm_high': sc['m_high'], 'm_low': sc['m_low'],
                        'w_high': sc['w_high'], 'w_low': sc['w_low']})
        return out
    with open('_top10_long.json', 'w') as f:
        json.dump(to_top10(longs), f, indent=2)
    with open('_top10_short.json', 'w') as f:
        json.dump(to_top10(shorts), f, indent=2)
    print(f"\n✅ נכתבו _top10_long.json ({len(longs[:10])}) / _top10_short.json ({len(shorts[:10])})")

    def html_rows(rows):
        out = ""
        for s, sc in rows[:10]:
            tfw = " / ".join(word(x) for x in sc['tf'])
            out += (f"<tr><td><b>{s.split(':')[-1]}</b></td><td>${sc['price']:.2f}</td>"
                    f"<td><b>{sc['bull5']:+.2f}</b></td><td style='font-size:11px'>{tfw}</td>"
                    f"<td>{word(sc['analyst']) if sc['mark'] else '—'}</td></tr>")
        return out
    doc = ('<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="UTF-8">'
           '<title>tv_score</title><style>'
           'body{font-family:Arial;color:#1a4fbf;font-size:13px;padding:6px 10px;background:#fff}'
           '.box{max-width:25%;min-width:240px}h3{margin:10px 0 2px}'
           'table{border-collapse:collapse;width:100%;font-size:12px;margin-top:4px}'
           'th,td{border:1px solid #c5d2f0;padding:3px 6px;text-align:right}'
           'th{background:#1a4fbf;color:#fff}</style></head><body><div class="box">'
           '<p><b>tv_score — ציון ±5 (אמת מ-TradingView, טכני:אנליסט 90:10)</b></p>'
           f'<p style="font-size:11px">סינון: מחיר&gt;$10 · מחזור&gt;100K · ATR&gt;2% · LONG {len(longs)} · SHORT {len(shorts)}</p>'
           '<h3>🟢 TOP LONG</h3><table><tr><th>סמל</th><th>מחיר</th><th>ציון ±5</th><th>טכני 3 טווחים</th><th>אנליסט</th></tr>'
           + html_rows(longs) + '</table>'
           '<h3>🔴 TOP SHORT</h3><table><tr><th>סמל</th><th>מחיר</th><th>ציון ±5</th><th>טכני 3 טווחים</th><th>אנליסט</th></tr>'
           + html_rows(shorts) + '</table></div></body></html>')
    with open('tv_score.html', 'w', encoding='utf-8') as f:
        f.write(doc)
    print("\n✅ נשמר tv_score.html")


if __name__ == '__main__':
    main()
