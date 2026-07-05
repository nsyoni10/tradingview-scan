# -*- coding: utf-8 -*-
# wl_fill.py — fill <watchlist_name> <sym1> <sym2> ... — לוגיקת האכלוס בלבד.
# מכניס את הסמלים לרשימה החיה ב-TradingView דרך brew (set_list + sanitize + refresh).
# שימוש: python wl_fill.py <WATCHLIST_NAME> <SYM1> <SYM2> ...
import sys
sys.stdout.reconfigure(encoding='utf-8')

from brew import ensure_tv, qualify_tickers, set_list, sanitize_list, refresh_ui

if len(sys.argv) < 3:
    print("שימוש: python wl_fill.py <WATCHLIST_NAME> <SYM1> <SYM2> ...")
    sys.exit(2)
WL = sys.argv[1]
symbols = sys.argv[2:]
print(f"fill '{WL}' — {len(symbols)} סמלים: {symbols}")

if not ensure_tv():
    print("ERROR: אין תקשורת ל-TradingView — עוצר.")
    sys.exit(1)

qsyms = qualify_tickers(symbols)
print(f"Qualified: {qsyms}")

res = set_list(WL, qsyms)
if res.get('err'):
    print(f"ERROR writing {WL}: {res['err']}")
    sys.exit(1)
print(f"✅ {WL} — {len(res.get('stored', []))} סמלים נכתבו (status {res.get('status')})")

# כמו brew: sanitize + refresh — אחרת הפאנל לא מתעדכן
sanitize_list(WL)
refresh_ui(WL)
