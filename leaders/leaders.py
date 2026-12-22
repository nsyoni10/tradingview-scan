# -*- coding: utf-8 -*-
"""leaders.py — קורא את הסקרינר Test Funnel בטריידינגוויו, מחשב לכל מניה יעד, סטופ ויחס רווח/סיכון
כמו Checkup (נתונים מ-Yahoo, בלי מכסת טריידינגוויו), ומוסיף לרשימת הדגל הירוקה רק מה שיצא 2 ל-1 ומעלה.

רץ במחשב של המשתמש, עם TradingView Desktop פתוח (פורט 9222).
רק מוסיף לרשימה הירוקה ומדלג על מה שכבר שם. לעולם לא מוחק ולא מנקה (הניקוי הוא CleanGreen).

שימוש:
  python leaders.py probe            קריאה בלבד: הרשימה הירוקה + המניות שהסקרינר מציג
  python leaders.py run --dry-run    הכל חוץ מהכתיבה: מדפיס מה היה מתווסף
  python leaders.py run              מוסיף לרשימה הירוקה
"""
import json, os, sys, time, urllib.request
from datetime import datetime, timedelta, timezone

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
OUT_DIR = os.path.join(HERE, 'leaders_out')

# ─── הגדרות ──────────────────────────────────────────────────────────────────
SCREENER_TITLE = 'Test Funnel'   # שם הסקרינר בטריידינגוויו, בדיוק כמו שהוא שמור
MIN_RR = 2.0                     # כלל של המשתמש (22/12/2026): "2 ל-1 זה מצוין"
STOP_MIN_ATR = 1.0               # כמו Checkup: הסטופ הוא הרמה הראשונה שלפחות ATR אחד מתחת למחיר
PAGE_WAIT = 40                   # שניות מקסימום לטעינת דף הסקרינר


# ─── זמן ניו יורק (כללי שעון קיץ בארה"ב) ────────────────────────────────────
def _nth_sunday(y, m, n):
    d = datetime(y, m, 1)
    d += timedelta(days=(6 - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def now_et():
    u = datetime.now(timezone.utc).replace(tzinfo=None)
    y = u.year
    dst_start = _nth_sunday(y, 3, 2) + timedelta(hours=7)
    dst_end = _nth_sunday(y, 11, 1) + timedelta(hours=6)
    return u + timedelta(hours=-4 if dst_start <= u < dst_end else -5)


# ─── שלב 1: קריאת הסקרינר (כמו dayscan step1_screeners: screener-storage API ואז DOM) ─
STORAGE_JS = """(async function(){
  try{
    var BASE = 'https://screener-storage.tradingview.com/screener-storage/api/v2/screens';
    var r = await fetch(BASE+'/?screener_key=stock&version=9&limit=100', {credentials:'include'});
    var list = await r.json();
    var s = list.find(function(x){return x.title===%s;});
    return JSON.stringify({id: s ? s.id : null, titles: list.map(function(x){return x.title;})});
  }catch(e){ return JSON.stringify({id:null, err:e.message}); }
})()"""

# אותו בורר כמו ב-step1_screeners, ובנוסף: הבורסה מתוך קישור /symbols/BORSA-TICKER/ בשורה, וה-"N total" של הסקרינר
READ_DOM_JS = r"""(function(){
  var syms=[], seen={}, ex={};
  var ok=function(t){ return /^[A-Z][A-Z0-9.]{0,6}$/.test(t); };
  var sel='[class*="tickerCell"] [class*="ticker"],[class*="symbol-"],[data-field-key="name"] a';
  document.querySelectorAll(sel).forEach(function(el){
    var t=el.textContent.trim();
    if(t && ok(t) && !seen[t]){seen[t]=1;syms.push(t);}
  });
  if(syms.length===0){
    document.querySelectorAll('[class*="apply-overflow-tooltip"]').forEach(function(el){
      var t=el.textContent.trim();
      if(t && ok(t) && !seen[t]){seen[t]=1;syms.push(t);}
    });
  }
  document.querySelectorAll('a[href*="/symbols/"]').forEach(function(a){
    var m=(a.getAttribute('href')||'').match(/\/symbols\/([A-Z]+)-([A-Z0-9.]+)\/?/);
    if(m && seen[m[2]] && !ex[m[2]]) ex[m[2]]=m[1];
  });
  var tm=(document.body.innerText||'').match(/([\d,]+)\s+total/i);
  return JSON.stringify({syms:syms, ex:ex, total: tm ? parseInt(tm[1].replace(/,/g,''),10) : null, url: location.href});
})()"""

# גלילה בטבלה כשהיא טוענת שורות רק כשגוללים (כשמספר המניות קטן מה-total)
SCROLL_JS = """(function(){
  var best=null;
  document.querySelectorAll('*').forEach(function(el){
    if(el.scrollHeight>el.clientHeight+50 && el.clientHeight>200 && el.querySelector('[class*="ticker"],a[href*="/symbols/"]')){
      if(!best || el.scrollHeight>best.scrollHeight) best=el;
    }
  });
  if(!best) return 'none';
  best.scrollTop = best.scrollTop + best.clientHeight*0.8;
  return 'ok';
})()"""


def read_screener(tv):
    """מחזיר (symbols עם בורסה, info). עוצר עם שגיאה אם משהו לא תואם."""
    r = tv.js(STORAGE_JS % json.dumps(SCREENER_TITLE), timeout=30)
    if not isinstance(r, dict) or not r.get('id'):
        titles = r.get('titles') if isinstance(r, dict) else None
        raise RuntimeError('לא נמצא סקרינר בשם "%s". הסקרינרים השמורים: %s%s' % (
            SCREENER_TITLE, ', '.join(titles or []) or '(לא נקראו)',
            (' | שגיאה: ' + r['err']) if isinstance(r, dict) and r.get('err') else ''))
    sid = r['id']
    url = 'https://www.tradingview.com/screener/%s/' % sid
    tv.js('location.href = %s; "ok"' % json.dumps(url), timeout=10)

    got, ex, total = [], {}, None
    t0 = time.time()
    while time.time() - t0 < PAGE_WAIT:
        time.sleep(2)
        try:
            d = tv.js(READ_DOM_JS, timeout=10)
        except Exception:
            continue
        if isinstance(d, dict) and d.get('syms') and d.get('total') is not None and '/screener/' in d.get('url', ''):
            got, ex, total = d['syms'], d.get('ex') or {}, d['total']
            break
    if total is None:
        raise RuntimeError('דף הסקרינר %s לא נטען או שלא נמצא בו "N total" אחרי %d שניות.' % (url, PAGE_WAIT))

    # אם הטבלה מציגה רק חלק מהשורות: גוללים ואוספים עד שמגיעים ל-total
    tries = 0
    while len(got) < total and tries < 40:
        tries += 1
        if tv.js(SCROLL_JS, timeout=10) != 'ok':
            break
        time.sleep(1.5)
        d = tv.js(READ_DOM_JS, timeout=10)
        if not isinstance(d, dict):
            continue
        new = [s for s in d.get('syms', []) if s not in got]
        got += new
        ex.update(d.get('ex') or {})

    if len(got) != total:
        raise RuntimeError('חולצו %d מניות אבל הסקרינר מציג %d total. עצרתי בלי לכתוב.' % (len(got), total))
    return got, ex, {'id': sid, 'url': url, 'total': total}


# ─── בורסה לכל טיקר (הרשימה הירוקה צריכה BORSA:TICKER) ───────────────────────
SCAN_URL = 'https://scanner.tradingview.com/america/scan'


def scan(payload, tv):
    """כמו ב-Leaders הקודם: fetch מתוך TradingView Desktop, ואם לא עבד, ישירות מפייתון."""
    code = """(async function(){
  try{ var r = await fetch(%s,{method:'POST',credentials:'include',headers:{'Content-Type':'text/plain'},body:%s});
       return JSON.stringify({status:r.status, j: await r.json()}); }catch(e){ return JSON.stringify({status:0,err:e.message}); }
})()""" % (json.dumps(SCAN_URL), json.dumps(json.dumps(payload)))
    r = tv.js(code, timeout=60)
    if isinstance(r, dict) and r.get('status') == 200:
        return r['j']
    req = urllib.request.Request(SCAN_URL, data=json.dumps(payload).encode(), method='POST',
                                 headers={'Content-Type': 'text/plain', 'Origin': 'https://www.tradingview.com',
                                          'User-Agent': 'Mozilla/5.0'})
    return json.loads(urllib.request.urlopen(req, timeout=60).read())


def full_symbols(tickers, ex, tv):
    """מחזיר ({ticker: 'BORSA:TICKER'}, [לא נמצאו]). קודם מהקישור בשורת הסקרינר, ואם אין — מהסקרינר של TradingView."""
    out = {t: '%s:%s' % (ex[t], t) for t in tickers if ex.get(t)}
    miss = [t for t in tickers if t not in out]
    if miss:
        j = scan({'filter': [{'left': 'name', 'operation': 'in_range', 'right': miss},
                             {'left': 'is_primary', 'operation': 'equal', 'right': True},
                             {'left': 'exchange', 'operation': 'in_range', 'right': ['NYSE', 'NASDAQ', 'AMEX']}],
                  'markets': ['america'], 'symbols': {'query': {'types': []}, 'tickers': []},
                  'columns': ['name'], 'range': [0, 1000]}, tv)
        for it in j.get('data', []):
            t = it['s'].split(':')[1]
            if t in miss and t not in out:
                out[t] = it['s']
    return out, [t for t in tickers if t not in out]


# ─── שלב 2: יעד, סטופ ויחס — בדיוק כמו trade_plan ב-checkup.py, עם נתוני yahoo_data.py ─
def plan(d):
    """d = הפלט של yahoo_data.indicators. יעד = הרמה הרחוקה ביותר מעל המחיר, סטופ = הרמה הראשונה
    שלפחות ATR אחד מתחת למחיר. רמות: Pivot חודשי (P, R1, R2, S1, S2), שיא/שפל חודש ו-3 חודשים, EMA20/50."""
    c, a = d['bars'][-1][3], d['ATR']
    lv = [d[k] for k in ('PP', 'R1', 'R2', 'S1', 'S2', 'H1M', 'L1M', 'H3M', 'L3M', 'EMA20', 'EMA50')]
    above = sorted(x for x in lv if x > c)
    below = sorted((x for x in lv if x <= c - STOP_MIN_ATR * a), reverse=True)
    p = {'close': c, 'atr': a, 'target': None, 'stop': None, 'rr': None, 'near_res': None, 'room_atr': None, 'why': ''}
    if not above or not below:
        p['why'] = 'אין רמה ליעד' if not above else 'אין רמה לסטופ'
        return p
    near, target, stop = above[0], above[-1], below[0]
    p.update(target=target, stop=stop, rr=(target - c) / (c - stop), near_res=near, room_atr=(near - c) / a)
    return p


def compute(full, upto):
    """מחשב לכל מניה. מחזיר רשימת שורות."""
    import yahoo_data as yd

    def one(s):
        try:
            d, w = yd.daily_weekly(s, upto)
            p = plan(yd.indicators(d, w))
            p['bar_date'] = str(d.index[-1])
            return s, p, None
        except Exception as e:
            return s, None, repr(e)

    rows = []
    for s, p, err in yd.groups(one, list(full)):
        r = {'symbol': s}
        if p is None:
            r.update(result='שגיאה', reason='אין נתוני Yahoo: ' + err)
        else:
            r.update(p)
            if p['rr'] is None:
                r.update(result='נפסלה', reason=p['why'])
            elif p['rr'] < MIN_RR:
                r.update(result='נפסלה', reason='יחס %.2f מתחת ל-%.0f' % (p['rr'], MIN_RR))
            else:
                r.update(result='עוברת', reason='יחס %.2f' % p['rr'])
        rows.append(r)
    rows.sort(key=lambda r: -(r.get('rr') or -999))
    return rows


# ─── הדפסה ושמירה ────────────────────────────────────────────────────────────
def report(rows, title):
    print('\n' + title)
    f = lambda v: '%.2f' % v if isinstance(v, (int, float)) else '-'
    print('%-16s %9s %9s %9s %6s %9s  %s' % ('מניה', 'סגירה', 'יעד', 'סטופ', 'יחס', 'התנג׳ קרובה', 'תוצאה'))
    for r in rows:
        print('%-16s %9s %9s %9s %6s %9s  %s — %s' % (r['symbol'], f(r.get('close')), f(r.get('target')), f(r.get('stop')),
                                                    f(r.get('rr')), f(r.get('near_res')), r['result'], r['reason']))


def save(rows, info, tag):
    import csv
    os.makedirs(OUT_DIR, exist_ok=True)
    base = os.path.join(OUT_DIR, 'leaders_%s_%s' % (datetime.now().strftime('%Y-%m-%d_%H%M'), tag))
    with open(base + '.json', 'w', encoding='utf-8') as fh:
        json.dump({'screener': info, 'min_rr': MIN_RR, 'rows': rows}, fh, ensure_ascii=False, indent=1)
    cols = ['symbol', 'result', 'reason', 'close', 'target', 'stop', 'rr', 'near_res', 'room_atr', 'atr', 'bar_date']
    with open(base + '.csv', 'w', encoding='utf-8-sig', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    return base + '.csv'


# ─── פקודות ──────────────────────────────────────────────────────────────────
def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd not in ('probe', 'run'):
        print(__doc__)
        return 2
    dry = '--dry-run' in sys.argv

    from tv_green import TV, read_green, symbols_of, append_green
    tv = TV()
    home = None
    try:
        home = tv.js('location.href', timeout=10)
        L, src = read_green(tv)
        existing = symbols_of(L)
        print('הרשימה הירוקה: %d מניות.' % len(existing))

        tickers, ex, info = read_screener(tv)
        print('הסקרינר %s: %d מניות (total %d, תואם): %s' % (SCREENER_TITLE, len(tickers), info['total'], ', '.join(tickers) or '(ריק)'))
        if cmd == 'probe':
            return 0
        if not tickers:
            print('הסקרינר ריק היום. לא נכתב כלום.')
            return 0

        full, miss = full_symbols(tickers, ex, tv)
        if miss:
            print('⚠️ לא נמצאה בורסה ל-%d מניות, הן לא ייבדקו: %s' % (len(miss), ', '.join(miss)))

        t = now_et()
        rows = compute(list(full.values()), t.date())
        errs = [r for r in rows if r['result'] == 'שגיאה']
        if full and len(errs) == len(full):
            print('❌ אין נתוני Yahoo לאף מניה. עצרתי. לא נכתב כלום לרשימה הירוקה.')
            print('   ' + errs[0]['reason'])
            return 1
        passed = [r['symbol'] for r in rows if r['result'] == 'עוברת']
        add = [s for s in passed if s not in set(existing)]
        report(rows, 'Leaders — %s ET | עברו %d:1 ומעלה: %d | כבר בירוקה: %d | %s' % (
            t.strftime('%Y-%m-%d %H:%M'), MIN_RR, len(passed), len(passed) - len(add),
            'dry-run, לא נכתב כלום' if dry else 'להוספה: %d' % len(add)))
        print('נשמר: ' + save(rows, info, 'dry' if dry else 'run'))
        if errs:
            print('⚠️ %d מניות בלי נתוני Yahoo לא נבדקו: %s' % (len(errs), ', '.join(r['symbol'] for r in errs)))
        if dry or not add:
            if not add:
                print('אין מניות חדשות להוספה.')
            return 0

        r = append_green(tv, add)
        if r.get('error'):
            print('❌ ' + r['error'])
            return 1
        print('✅ נוספו %d מניות לרשימה הירוקה (היו %d, דולגו %d שכבר שם): %s. גיבוי: %s'
              % (len(r['added']), r['before'], len(r['skipped']), ', '.join(r['added']), r.get('backup')))
        if not r.get('verified'):
            print('⚠️ לא כל המניות נמצאו ברשימה בקריאה החוזרת.')
        return 0
    finally:
        # חוזרים לדף שהיה פתוח (בדרך כלל הגרף), וזה גם מרענן את הרשימות
        try:
            if isinstance(home, str) and home.startswith('http'):
                tv.js('location.href = %s; "ok"' % json.dumps(home), timeout=10)
        except Exception:
            pass
        tv.close()


if __name__ == '__main__':
    sys.exit(main())
