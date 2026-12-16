# -*- coding: utf-8 -*-
"""leaders.py — סריקת פרה־מרקט למניות מובילות בתחילת מהלך, והוספה לרשימת הדגל הירוקה.

רץ במחשב של המשתמש, ב-15:00 שעון ישראל (08:00 ET), עם TradingView Desktop פתוח (פורט 9222).
רק מוסיף לרשימה הירוקה ומדלג על מה שכבר שם. לעולם לא מוחק.

שימוש:
  python leaders.py probe            קריאה בלבד: מוצא את הרשימה הירוקה ומראה כמה מניות יש בה
  python leaders.py run --dry-run    סורק ומדפיס מה היה מתווסף, בלי לכתוב
  python leaders.py run              סורק ומוסיף לרשימה הירוקה
  python leaders.py test FILE.json   מריץ את לוגיקת הסינון על נתונים שמורים (בלי TradingView)

דגלים: --top 20  --shift 0|1 (0 = פרה־מרקט, 1 = כשהשוק פתוח; ברירת מחדל: אוטומטי)
"""
import json, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(HERE, 'leaders_out')

# ─── ספים (החלטות משתמש מ-2026-12-16; כולם ניתנים לכיוון חוץ מ-$10) ────────
MIN_PRICE = 10.0             # כלל של המשתמש: מעל $10, כדי שגם המוסדיים יהיו בסיפור
MIN_DOLLAR_VOL = 20_000_000  # מחזור דולרי ממוצע 30 יום
TOP_DECILE = 0.10            # עשירון עליון ב-1M או ב-3M
NEAR_HIGH = 0.85             # עד 15% מתחת לשיא 52 שבועות
RVOL_MIN = 1.5               # באחד משלושת הימים האחרונים
PM_PCT_MIN = 0.70            # נפח פרה־מרקט יחסי באחוזון 70 ומעלה
TOP_N = 20

SPY = 'AMEX:SPY'
# מפתח = תעשייה לשלוש תעשיות מיוחדות, אחרת סקטור TradingView (כמו ב-Checkup)
SECTOR_ETF = {
    'SEMI': 'NASDAQ:SMH', 'BIO': 'AMEX:XBI', 'REIT': 'AMEX:XLRE',
    'Electronic Technology': 'AMEX:XLK', 'Technology Services': 'AMEX:XLK',
    'Health Technology': 'AMEX:XLV', 'Health Services': 'AMEX:XLV',
    'Finance': 'AMEX:XLF', 'Consumer Non-Durables': 'AMEX:XLP',
    'Retail Trade': 'AMEX:XLY', 'Consumer Durables': 'AMEX:XLY', 'Consumer Services': 'AMEX:XLY',
    'Producer Manufacturing': 'AMEX:XLI', 'Industrial Services': 'AMEX:XLI', 'Transportation': 'AMEX:XLI',
    'Commercial Services': 'AMEX:XLI', 'Distribution Services': 'AMEX:XLI',
    'Energy Minerals': 'AMEX:XLE', 'Process Industries': 'AMEX:XLB', 'Non-Energy Minerals': 'AMEX:XLB',
    'Utilities': 'AMEX:XLU', 'Communications': 'AMEX:XLC',
}
SPECIAL_IND = {'Semiconductors': 'SEMI', 'Biotechnology': 'BIO', 'Real Estate Investment Trusts': 'REIT'}


def sector_etf(sector, industry):
    key = SPECIAL_IND.get(industry or '', sector or '')
    return SECTOR_ETF.get(key)


# ─── זמן ניו יורק בלי תלות בחבילות (כללי שעון קיץ בארה"ב) ─────────────────
def _nth_sunday(y, m, n):
    d = datetime(y, m, 1)
    d += timedelta(days=(6 - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def now_et():
    u = datetime.now(timezone.utc).replace(tzinfo=None)
    y = u.year
    dst_start = _nth_sunday(y, 3, 2) + timedelta(hours=7)   # 02:00 EST = 07:00 UTC
    dst_end = _nth_sunday(y, 11, 1) + timedelta(hours=6)    # 02:00 EDT = 06:00 UTC
    return u + timedelta(hours=-4 if dst_start <= u < dst_end else -5)


def auto_shift():
    t = now_et()
    if t.weekday() < 5 and (9, 30) <= (t.hour, t.minute) < (16, 0):
        return 1
    return 0


# ─── לוגיקת הסינון (פונקציות טהורות) ────────────────────────────────────────
def _rank_pct(values):
    """אחוזון לכל ערך (0..1), גבוה = טוב. None מקבל 0."""
    idx = sorted((v, i) for i, v in enumerate(values) if v is not None)
    n = len(idx)
    out = [0.0] * len(values)
    for r, (v, i) in enumerate(idx):
        out[i] = (r + 1) / n if n else 0.0
    return out


def _threshold(values, frac):
    v = sorted((x for x in values if x is not None), reverse=True)
    if not v:
        return float('inf')
    k = max(1, int(round(len(v) * frac)))
    return v[k - 1]


def select(rows, etf, top=TOP_N, existing=(), t1=None, t3=None, rvol_days=3):
    """rows: dict עם symbol, close, SMA50, SMA150, price_52_week_high, Perf.1M, Perf.3M,
    rv1..rv3, premarket_change, premarket_volume, average_volume_10d_calc, sector, industry.
    etf: {symbol: {'Perf.1M':..,'Perf.3M':..}}. מחזיר (picks, stats)."""
    p1 = [r.get('Perf.1M') for r in rows]
    p3 = [r.get('Perf.3M') for r in rows]
    t1 = _threshold(p1, TOP_DECILE) if t1 is None else t1
    t3 = _threshold(p3, TOP_DECILE) if t3 is None else t3
    pmr = []
    for r in rows:
        av = r.get('average_volume_10d_calc') or 0
        pmr.append((r.get('premarket_volume') or 0) / av if av else None)
    pc1, pc3, pcpm = _rank_pct(p1), _rank_pct(p3), _rank_pct(pmr)
    spy = etf.get(SPY, {})
    stats = {'universe': len(rows), 'T1': round(t1, 2), 'T3': round(t3, 2), 'fail': {}}
    out = []

    def fail(why):
        stats['fail'][why] = stats['fail'].get(why, 0) + 1

    for i, r in enumerate(rows):
        c = r.get('close')
        a1, a3 = r.get('Perf.1M'), r.get('Perf.3M')
        if c is None or c < MIN_PRICE:
            fail('מחיר'); continue
        if not ((a3 is not None and a3 >= t3) or (a1 is not None and a1 >= t1)):
            fail('לא בעשירון העליון'); continue
        if a1 is None or a3 is None or a1 <= spy.get('Perf.1M', -1e9) or a3 <= spy.get('Perf.3M', -1e9):
            fail('לא מנצחת את SPY'); continue
        e = sector_etf(r.get('sector'), r.get('industry'))
        flag = ''
        if e and e in etf:
            if a1 <= etf[e]['Perf.1M'] or a3 <= etf[e]['Perf.3M']:
                fail('לא מנצחת את תעודת הסקטור'); continue
        else:
            flag = 'ללא תעודת סקטור'
        s50, s150, hi = r.get('SMA50'), r.get('SMA150'), r.get('price_52_week_high')
        if not (s50 and s150 and hi and c > s50 and c > s150 and c >= NEAR_HIGH * hi):
            fail('מגמה'); continue
        rv = [r.get('rv%d' % k) for k in range(1, rvol_days + 1)]
        rvmax = max([x for x in rv if x is not None] or [0])
        if rvmax < RVOL_MIN:
            fail('RVOL'); continue
        if not (r.get('premarket_change') or 0) > 0:
            fail('פער פרה־מרקט לא חיובי'); continue
        if pcpm[i] < PM_PCT_MIN:
            fail('נפח פרה־מרקט נמוך'); continue
        score = 0.4 * pc3[i] + 0.4 * pc1[i] + 0.2 * pcpm[i]
        out.append({'symbol': r['symbol'], 'score': round(100 * score, 1), 'close': c,
                    'perf1m': round(a1, 1), 'perf3m': round(a3, 1), 'rvol': round(rvmax, 2),
                    'pm_change': round(r.get('premarket_change') or 0, 2),
                    'pm_ratio': round(pmr[i] or 0, 4), 'etf': e, 'flag': flag})
    out.sort(key=lambda x: -x['score'])
    have = set(existing)
    stats['passed'] = len(out)
    stats['already_in_green'] = [x['symbol'] for x in out if x['symbol'] in have]
    picks = [x for x in out if x['symbol'] not in have][:top]
    return picks, stats


# ─── שליפת נתונים מהסקרינר של TradingView ───────────────────────────────────
SCAN_URL = 'https://scanner.tradingview.com/america/scan'


def _cols(s):
    o = lambda f, k=0: f if s + k == 0 else '%s[%d]' % (f, s + k)
    return ['name', o('close'), o('SMA50'), o('SMA150'), 'price_52_week_high', o('Perf.1M'), o('Perf.3M'),
            o('relative_volume_10d_calc'), o('relative_volume_10d_calc', 1), o('relative_volume_10d_calc', 2),
            'premarket_change', 'premarket_volume', 'average_volume_10d_calc', 'sector', 'industry']


KEYS = ['name', 'close', 'SMA50', 'SMA150', 'price_52_week_high', 'Perf.1M', 'Perf.3M', 'rv1', 'rv2', 'rv3',
        'premarket_change', 'premarket_volume', 'average_volume_10d_calc', 'sector', 'industry']


def universe_payload(shift):
    c = 'close' if shift == 0 else 'close[%d]' % shift
    return {
        'filter': [
            {'left': 'type', 'operation': 'equal', 'right': 'stock'},
            {'left': 'is_primary', 'operation': 'equal', 'right': True},
            {'left': 'exchange', 'operation': 'in_range', 'right': ['NYSE', 'NASDAQ', 'AMEX']},
            {'left': 'country', 'operation': 'equal', 'right': 'United States'},
            {'left': c, 'operation': 'egreater', 'right': MIN_PRICE},
            {'left': 'AvgValue.Traded_30d', 'operation': 'egreater', 'right': MIN_DOLLAR_VOL},
        ],
        'markets': ['america'], 'symbols': {'query': {'types': []}, 'tickers': []},
        'columns': _cols(shift), 'sort': {'sortBy': 'AvgValue.Traded_30d', 'sortOrder': 'desc'},
        'range': [0, 4000],
    }


def etf_payload(shift):
    o = lambda f: f if shift == 0 else '%s[%d]' % (f, shift)
    tick = [SPY] + sorted(set(SECTOR_ETF.values()))
    return {'symbols': {'tickers': tick, 'query': {'types': []}}, 'columns': [o('Perf.1M'), o('Perf.3M')]}


def scan(payload, tv=None):
    """קודם מתוך TradingView Desktop (מחובר, נתונים בזמן אמת), ואם לא עבד, ישירות מפייתון."""
    if tv is not None:
        code = """(async function(){
  try{ var r = await fetch(%s,{method:'POST',credentials:'include',headers:{'Content-Type':'text/plain'},body:%s});
       return JSON.stringify({status:r.status, j: await r.json()}); }catch(e){ return JSON.stringify({status:0,err:e.message}); }
})()""" % (json.dumps(SCAN_URL), json.dumps(json.dumps(payload)))
        r = tv.js(code, timeout=60)
        if isinstance(r, dict) and r.get('status') == 200:
            return r['j'], 'tv'
        print('  סקרינר דרך TradingView לא עבד (%s), מנסה ישירות...' % (r.get('status') if isinstance(r, dict) else r))
    req = urllib.request.Request(SCAN_URL, data=json.dumps(payload).encode(), method='POST',
                                 headers={'Content-Type': 'text/plain', 'Origin': 'https://www.tradingview.com',
                                          'User-Agent': 'Mozilla/5.0'})
    return json.loads(urllib.request.urlopen(req, timeout=60).read()), 'direct'


def fetch_data(shift, tv=None):
    u, how = scan(universe_payload(shift), tv)
    rows = []
    for it in u.get('data', []):
        d = dict(zip(KEYS, it['d']))
        d['symbol'] = it['s']
        rows.append(d)
    e, _ = scan(etf_payload(shift), tv)
    etf = {it['s']: {'Perf.1M': it['d'][0], 'Perf.3M': it['d'][1]} for it in e.get('data', [])
           if it['d'][0] is not None and it['d'][1] is not None}
    return rows, etf, how


# ─── הדפסה ושמירה ────────────────────────────────────────────────────────────
def report(picks, stats, title):
    print('\n' + title)
    print('יקום: %d | סף 1M: %s%% | סף 3M: %s%% | עברו הכל: %d | כבר בירוקה: %d'
          % (stats['universe'], stats['T1'], stats['T3'], stats['passed'], len(stats['already_in_green'])))
    if stats['fail']:
        print('נפסלו: ' + ', '.join('%s %d' % kv for kv in sorted(stats['fail'].items(), key=lambda x: -x[1])))
    print('%-4s %-14s %6s %8s %7s %7s %6s %7s  %s' % ('#', 'מניה', 'ציון', 'מחיר', '1M%', '3M%', 'RVOL', 'פער%', 'הערה'))
    for k, p in enumerate(picks, 1):
        print('%-4d %-14s %6.1f %8.2f %7.1f %7.1f %6.2f %7.2f  %s' % (
            k, p['symbol'], p['score'], p['close'], p['perf1m'], p['perf3m'], p['rvol'], p['pm_change'],
            p['flag'] or (p['etf'] or '')))
    if not picks:
        print('אין מניות חדשות להוספה היום.')


def save(picks, stats, tag):
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, 'leaders_%s_%s.json' % (datetime.now().strftime('%Y-%m-%d_%H%M'), tag))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'picks': picks, 'stats': stats}, f, ensure_ascii=False, indent=1)
    return path


# ─── פקודות ──────────────────────────────────────────────────────────────────
def _arg(name, default):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    top = int(_arg('--top', TOP_N))

    if cmd == 'test':
        d = json.load(open(sys.argv[2], encoding='utf-8'))
        picks, stats = select(d['rows'], d['etf'], top=top, t1=d.get('T1'), t3=d.get('T3'), rvol_days=2)
        stats['universe'] = d.get('universe_count', stats['universe'])
        report(picks, stats, 'Leaders — בדיקה על נתונים שמורים (%s). שום דבר לא נכתב.' % d.get('asof', ''))
        print('נשמר: ' + save(picks, stats, 'test'))
        return 0

    from tv_green import TV, read_green, symbols_of, append_green
    tv = TV()
    try:
        L, src = read_green(tv)
        existing = symbols_of(L)
        if cmd == 'probe':
            print('הרשימה הירוקה נמצאה (%s): %d מניות. מזהה: %s, סוג: %s' % (src, len(existing), L.get('id'), L.get('type')))
            print(', '.join(s.split(':')[-1] for s in existing) or '(ריקה)')
            return 0
        if cmd != 'run':
            print(__doc__)
            return 2
        dry = '--dry-run' in sys.argv
        sh = _arg('--shift', None)
        shift = auto_shift() if sh is None else int(sh)
        t = now_et()
        print('Leaders — %s ET, shift=%d (%s)' % (t.strftime('%Y-%m-%d %H:%M'), shift, 'פרה־מרקט' if shift == 0 else 'שוק פתוח'))
        rows, etf, how = fetch_data(shift, tv)
        if not rows:
            print('❌ הסקרינר לא החזיר מניות')
            return 1
        picks, stats = select(rows, etf, top=top, existing=existing, rvol_days=3 if shift == 0 else 2)
        stats['source'] = how
        report(picks, stats, 'Leaders — %d מניות %s' % (len(picks), 'היו מתווספות (dry-run, לא נכתב כלום)' if dry else 'להוספה לרשימה הירוקה'))
        print('נשמר: ' + save(picks, stats, 'dry' if dry else 'run'))
        if dry or not picks:
            return 0
        r = append_green(tv, [p['symbol'] for p in picks])
        if r.get('error'):
            print('❌ ' + r['error'])
            return 1
        tv.refresh()
        print('✅ נוספו %d מניות לרשימה הירוקה (היו %d, דולגו %d שכבר שם). גיבוי: %s'
              % (len(r['added']), r['before'], len(r['skipped']), r.get('backup')))
        return 0
    finally:
        tv.close()


if __name__ == '__main__':
    sys.exit(main())
