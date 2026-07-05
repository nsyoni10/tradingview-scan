# -*- coding: utf-8 -*-
# wl_common.py — קוד משותף לפונקציות ה-watchlist (clean, draw).
#   read_watchlist_symbols(watchlist) — קורא את הסמלים המלאים (EXCHANGE:TICKER) מהרשימה.
#   Chart — חיבור CDP לגרף הפעיל ב-TradingView (navigate / run_js / wait_ready).
import sys, json, time, urllib.request, websocket


def read_watchlist_symbols(watchlist):
    """קורא מ-TradingView את הסמלים המלאים (EXCHANGE:TICKER) של ה-watchlist הנתון.
    הבורסה מגיעה ישירות מ-TradingView (בלי Yahoo). עוצר אם ה-watchlist לא קיים."""
    pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
    page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
    ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=20,
                                     header={'Origin': 'http://localhost'})
    ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate', 'params': {
        'expression': "(async function(){var L=(await (await fetch('/api/v1/symbols_list/custom/',"
                      "{credentials:'include'})).json()).find(function(l){return l.name==='"
                      + watchlist + "';});return L?JSON.stringify(L.symbols||[]):'__not_found__';})()",
        'returnByValue': True, 'awaitPromise': True}}))
    raw = ''
    for _ in range(120):
        r = json.loads(ws.recv())
        if r.get('id') == 1:
            raw = r.get('result', {}).get('result', {}).get('value', '')
            break
    ws.close()
    if not raw or raw == '__not_found__':
        print(f"ERROR: רשימת '{watchlist}' לא נמצאה — עוצר.")
        sys.exit(1)
    return [s for s in json.loads(raw) if ':' in s]


class Chart:
    """חיבור CDP לגרף הפעיל ב-TradingView. משמש גם את clean וגם את draw."""

    def __init__(self):
        pages = json.loads(urllib.request.urlopen('http://localhost:9222/json').read())
        page = next(p for p in pages if 'tradingview.com' in p.get('url', ''))
        self._ws = websocket.create_connection(page['webSocketDebuggerUrl'], timeout=15,
                                               header={'Origin': 'http://localhost'})
        self._id = 100
        self._ws.send(json.dumps({'id': 99, 'method': 'Page.enable', 'params': {}}))
        self._ws.recv()

    def run_js(self, code):
        """מריץ JS בעמוד ומחזיר את הערך."""
        self._id += 1
        mid = self._id
        self._ws.send(json.dumps({'id': mid, 'method': 'Runtime.evaluate',
                                  'params': {'expression': code, 'returnByValue': True, 'awaitPromise': True}}))
        for _ in range(60):
            r = json.loads(self._ws.recv())
            if r.get('id') == mid:
                return r.get('result', {}).get('result', {}).get('value', '')
        return 'timeout'

    def navigate(self, symbol):
        """מנווט את הגרף לסמל (EXCHANGE:TICKER) וממתין לטעינה."""
        self._id += 1
        mid = self._id
        self._ws.send(json.dumps({'id': mid, 'method': 'Page.navigate',
                                  'params': {'url': f'https://www.tradingview.com/chart/?symbol={symbol}'}}))
        for _ in range(30):
            r = json.loads(self._ws.recv())
            if r.get('id') == mid:
                break
        time.sleep(8)

    def wait_ready(self, max_wait=15):
        """ממתין שה-widget של הגרף יהיה מוכן."""
        for _ in range(max_wait):
            if self.run_js("(function(){var w=window;for(var k in w){try{if(w[k]&&"
                           "typeof w[k].activeChart==='function')return 'ready';}catch(e){}}return 'no';})()") == 'ready':
                return True
            time.sleep(1)
        return False

    def close(self):
        self._ws.close()
