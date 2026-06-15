import json, sys
sys.stdout.reconfigure(encoding='utf-8')

from brew import ensure_tv, read_list
if not ensure_tv():
    print("ERROR: אין תקשורת ל-TradingView — עוצר.")
    sys.exit(1)

# קריאה ישירה מה-watchlist ש-brew כותב (REST) — לא מ-screener DOM שביר.
# read_list מחזיר טיקרים נקיים (FR, לא NYSE:FR) — בדיוק מה ש-step2 צריך.
COFFEEL_SYMS = read_list('CoffeeL') or []
COFFEES_SYMS = read_list('CoffeeS') or []
print(f"CoffeeL watchlist (REST): {len(COFFEEL_SYMS)} symbols")
print(f"CoffeeS watchlist (REST): {len(COFFEES_SYMS)} symbols")

# הסרת מרקר ה-screener "R" (לא טיקר)
COFFEEL_SYMS = [s for s in COFFEEL_SYMS if s != 'R']
COFFEES_SYMS = [s for s in COFFEES_SYMS if s != 'R']

# fallback ל-CSV רק אם הרשימה ריקה (למשל TV מנותק / רשימה ריקה)
if not COFFEEL_SYMS:
    try:
        with open('C:/Users/nsyon/SCAN/LONG.CSV') as f:
            COFFEEL_SYMS = [l.strip() for l in f if l.strip()]
        print(f"CoffeeL FALLBACK from LONG.CSV: {len(COFFEEL_SYMS)} symbols")
    except: pass

if not COFFEES_SYMS:
    try:
        with open('C:/Users/nsyon/SCAN/SHORT.CSV') as f:
            COFFEES_SYMS = [l.strip() for l in f if l.strip()]
        print(f"CoffeeS FALLBACK from SHORT.CSV: {len(COFFEES_SYMS)} symbols")
    except: pass

print(f"\nLONG (CoffeeL): {len(COFFEEL_SYMS)} -> {COFFEEL_SYMS[:5]}...")
print(f"SHORT (CoffeeS): {len(COFFEES_SYMS)} -> {COFFEES_SYMS[:5]}...")

with open('C:/Users/nsyon/SCAN/_long_syms.json','w')  as f: json.dump(COFFEEL_SYMS, f)
with open('C:/Users/nsyon/SCAN/_short_syms.json','w') as f: json.dump(COFFEES_SYMS, f)
print("Saved to _long_syms.json / _short_syms.json")
