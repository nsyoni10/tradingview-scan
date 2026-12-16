# -*- coding: utf-8 -*-
"""tv_green.py — קריאה וכתיבה לרשימת הדגל הירוקה (colored list, green) ב-TradingView Desktop.

עובד כמו brew.py / cleandayscan.py: חיבור CDP לפורט 9222 של TradingView Desktop,
והרצת fetch מתוך הדף המחובר (עם העוגיות של המשתמש). אין כאן מפתחות או סיסמאות.

נקודות קצה: לרשימות צבע אין מזהה בשם כמו ברשימות רגילות, לכן מנסים כמה נתיבים
לפי הסדר ובודקים אחרי כל כתיבה שהרשימה באמת השתנתה. הנתיבים לא נבדקו מהענן.
"""
import json, os, sys, time, subprocess, urllib.request
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

COLOR = 'green'
def _find_tv_exe():
    """TV_EXE מהסביבה אם הוגדר; אחרת הגרסה המותקנת האחרונה ב-WindowsApps (הנתיב כולל מספר גרסה ומשתנה בעדכון)."""
    env = os.environ.get('TV_EXE')
    if env:
        return env
    try:  # התיקייה WindowsApps חסומה לרשימת קבצים, לכן שואלים את Windows איפה מותקנת החבילה
        out = subprocess.run(['powershell', '-NoProfile', '-Command',
                              "(Get-AppxPackage -Name TradingView.Desktop | Select-Object -First 1).InstallLocation"],
                             capture_output=True, text=True, timeout=30).stdout.strip()
        exe = os.path.join(out, 'TradingView.exe') if out else ''
        if exe and os.path.exists(exe):
            return exe
    except Exception:
        pass
    return r'C:\Program Files\WindowsApps\TradingView.Desktop_3.2.0.7916_x64__n534cwy3pjxzj\TradingView.exe'


TV_EXE = _find_tv_exe()
HERE = os.path.dirname(os.path.abspath(__file__))
BACKUP_DIR = os.path.join(HERE, 'backups', 'green')

HEADERS_JS = "{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'}"


# ─── חיבור ל-TradingView Desktop ────────────────────────────────────────────
def _pages():
    return json.loads(urllib.request.urlopen('http://localhost:9222/json', timeout=3).read())


def _tv_page():
    try:
        return next((p for p in _pages() if 'tradingview.com' in p.get('url', '')), None)
    except Exception:
        return None


def ensure_tv(wait=40):
    """אם TradingView Desktop לא פתוח עם פורט 9222, פותח אותו ומחכה לדף."""
    if _tv_page():
        return True
    if os.path.exists(TV_EXE):
        print('פותח את TradingView Desktop עם פורט 9222...')
        subprocess.Popen([TV_EXE, '--remote-debugging-port=9222', '--remote-allow-origins=*'])
        for _ in range(wait):
            time.sleep(1)
            if _tv_page():
                time.sleep(5)
                return True
    return False


class TV:
    def __init__(self):
        import websocket
        if not ensure_tv():
            raise RuntimeError('TradingView Desktop לא פתוח עם פורט 9222')
        page = _tv_page()
        self.ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=30,
                                              header={'Origin': 'http://localhost'})
        self.mid = 0

    def js(self, code, timeout=30):
        self.mid += 1
        m = self.mid
        self.ws.send(json.dumps({'id': m, 'method': 'Runtime.evaluate', 'params': {
            'expression': code, 'returnByValue': True, 'awaitPromise': True}}))
        self.ws.settimeout(timeout)
        while True:
            r = json.loads(self.ws.recv())
            if r.get('id') == m:
                v = r.get('result', {}).get('result', {}).get('value', '')
                try:
                    return json.loads(v) if isinstance(v, str) and v[:1] in '[{' else v
                except Exception:
                    return v

    def fetch(self, path, method='GET', body=None):
        """fetch מתוך הדף. מחזיר {'status':..,'json':..|None,'text':..}."""
        b = 'undefined' if body is None else 'JSON.stringify(%s)' % json.dumps(body)
        code = """(async function(){
  try{
    var r = await fetch(%s,{method:%s,credentials:'include',headers:%s,body:%s});
    var t = await r.text(); var j=null; try{ j=JSON.parse(t);}catch(e){}
    return JSON.stringify({status:r.status, json:j, text:t.slice(0,300)});
  }catch(e){ return JSON.stringify({status:0, json:null, text:'err:'+e.message}); }
})()""" % (json.dumps(path), json.dumps(method), HEADERS_JS, b)
        return self.js(code)

    def refresh(self):
        """מרענן את החלון כדי שהשינוי ייראה ברשימות (כמו refresh_ui ב-brew.py)."""
        try:
            self.js("location.reload(); 'ok'", timeout=5)
        except Exception:
            pass

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


# ─── איתור הרשימה הירוקה ─────────────────────────────────────────────────────
def _is_green(L):
    return isinstance(L, dict) and (L.get('color') == COLOR) and (L.get('type') in (None, 'colored', 'color'))


def find_green(tv):
    """מחזיר (list_dict, source) או (None, report)."""
    report = []
    for path in ('/api/v1/symbols_list/colored/', '/api/v1/symbols_list/all/'):
        r = tv.fetch(path)
        report.append('%s -> %s' % (path, r.get('status')))
        data = r.get('json')
        if r.get('status') == 200 and isinstance(data, list):
            for L in data:
                if _is_green(L):
                    return L, path
    r = tv.fetch('/api/v1/symbols_list/colored/%s/' % COLOR)
    report.append('/api/v1/symbols_list/colored/%s/ -> %s' % (COLOR, r.get('status')))
    if r.get('status') == 200 and isinstance(r.get('json'), dict) and 'symbols' in r['json']:
        return r['json'], '/api/v1/symbols_list/colored/%s/' % COLOR
    return None, report


def symbols_of(L):
    """סמלים בלבד, בלי כותרות מקטע (###)."""
    return [s for s in (L.get('symbols') or []) if isinstance(s, str) and not s.startswith('###')]


def read_green(tv):
    L, src = find_green(tv)
    if L is None:
        raise RuntimeError('לא נמצאה הרשימה הירוקה. ניסיתי: ' + '; '.join(src))
    return L, src


# ─── גיבוי ───────────────────────────────────────────────────────────────────
def backup(L, tag):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    path = os.path.join(BACKUP_DIR, '%s_%s.json' % (datetime.now().strftime('%Y-%m-%d_%H%M%S'), tag))
    with open(path, 'w', encoding='utf-8') as f:
        json.dump({'symbols': L.get('symbols') or [], 'saved': datetime.now().isoformat()}, f, ensure_ascii=False, indent=1)
    return path


def last_backup():
    if not os.path.isdir(BACKUP_DIR):
        return None
    files = sorted(f for f in os.listdir(BACKUP_DIR) if f.endswith('.json'))
    return os.path.join(BACKUP_DIR, files[-1]) if files else None


# ─── כתיבה ───────────────────────────────────────────────────────────────────
def _paths(L, action):
    lid = L.get('id')
    out = ['/api/v1/symbols_list/colored/%s/%s/?unsafe=true' % (COLOR, action)]
    if lid is not None:
        out.append('/api/v1/symbols_list/custom/%s/%s/?unsafe=true' % (lid, action))
        out.append('/api/v1/symbols_list/%s/%s/?unsafe=true' % (lid, action))
    return out


def append_green(tv, new_symbols):
    """מוסיף לסוף הרשימה הירוקה. לא מוחק ולא מחליף. מדלג על מה שכבר קיים.
    מחזיר dict עם added / skipped / path / verified."""
    L, _ = read_green(tv)
    before = symbols_of(L)
    have = set(before)
    add = []
    for s in new_symbols:
        if s not in have and s not in add:
            add.append(s)
    res = {'before': len(before), 'skipped': [s for s in new_symbols if s in have], 'added': [], 'path': None, 'verified': False}
    if not add:
        res['verified'] = True
        return res
    res['backup'] = backup(L, 'before_leaders')
    tried = []
    for path in _paths(L, 'append'):
        r = tv.fetch(path, 'POST', add)
        tried.append('%s -> %s' % (path.split('?')[0], r.get('status')))
        if r.get('status') != 200:
            continue
        L2, _ = read_green(tv)
        after = symbols_of(L2)
        lost = [s for s in before if s not in after]
        if lost:
            res['error'] = 'אזהרה: אחרי הכתיבה חסרות %d מניות שהיו לפני. הגיבוי: %s' % (len(lost), res['backup'])
            res['path'] = path
            return res
        got = [s for s in add if s in after]
        if got:
            res.update(added=got, path=path, verified=(len(got) == len(add)), after=len(after))
            return res
    res['error'] = 'אף נתיב הוספה לא עבד: ' + '; '.join(tried)
    return res


def clear_green(tv):
    """מרוקן את כל הרשימה הירוקה (replace עם רשימה ריקה). שומר גיבוי לפני."""
    L, _ = read_green(tv)
    before = symbols_of(L)
    res = {'before': len(before), 'path': None, 'verified': False}
    if not before:
        res['verified'] = True
        return res
    res['backup'] = backup(L, 'before_clean')
    tried = []
    for path in _paths(L, 'replace'):
        r = tv.fetch(path, 'POST', [])
        tried.append('%s -> %s' % (path.split('?')[0], r.get('status')))
        if r.get('status') != 200:
            continue
        L2, _ = read_green(tv)
        if not symbols_of(L2):
            res.update(path=path, verified=True)
            return res
    res['error'] = 'הניקוי לא עבד: ' + '; '.join(tried)
    return res


def restore_green(tv, path=None):
    """מחזיר לרשימה הירוקה את מה שהיה בגיבוי האחרון (הוספה בלבד, בלי למחוק)."""
    path = path or last_backup()
    if not path:
        raise RuntimeError('אין גיבוי')
    with open(path, encoding='utf-8') as f:
        syms = [s for s in json.load(f).get('symbols', []) if isinstance(s, str) and not s.startswith('###')]
    r = append_green(tv, syms)
    r['from'] = path
    return r
