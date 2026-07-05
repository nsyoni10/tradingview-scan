---
name: watchlist
description: "watchlist — כלי גנרי לרשימות מעקב ב-TradingView, מקבל שם רשימה כפרמטר. שתי פונקציות בלבד: clean [name] — מנקה ציורים מכל גרפי הרשימה ואז *מרוקן* את הרשימה (נשארת קיימת). draw [name] — מצייר על כל גרפי הרשימה רמות אובייקטיביות. הפעל כאשר המשתמש כותב: watchlist clean [name] / watchlist draw [name]."
---

## עיקרון מנחה
**גנרי, שם רשימה בלבד — לעולם לא טיקר.** שתי הפונקציות מקבלות שם watchlist, קוראות את הסמלים המלאים (`EXCHANGE:TICKER`) מהרשימה החיה, ומריצות פעולה לכל סמל. הבורסה נקראת ישירות מהרשימה (לא נפתרת דרך Yahoo).

**מקורות הרמות (שיטת dayscan20, מ-2026-07-02):** שבועי/חודשי/52ש → TradingView scanner בקריאת HTTP **אחת** לכל הרשימה. אתמול → Yahoo daily HTTP. **בלי tvdatafeed** — הספרייה דולפת websocket בכל קריאה (אין לה `close()`), עשרות חיבורים דלופים מפילים את ה-DNS של התהליך באמצע הריצה (`getaddrinfo failed`).

**מבנה עקבי:** לכל פונקציה — לולאה בתוך הפונקציה, ופעולה נפרדת לכל סמל (`draw_symbol` / `clean_symbol`) כדי שהזיכרון של כל סמל יהיה מוכל.

## תלות מקדימה — TradingView Desktop
הסקריפטים מפעילים את TradingView Desktop לבד עם CDP (port 9222) דרך `brew.ensure_tv` אם אינו רץ.

---

## פונקציה `clean [name]`
Run: `python C:\Users\nsyon\SCAN\wl_clean.py [WATCHLIST_NAME]`  (= `clean(watchlist)`)

1. `ensure_tv` — מוודא תקשורת ל-TradingView.
2. לכל סמל ברשימה `[name]` — `clean_symbol`: ניווט לגרף → `removeAllShapes` → שמירה.
3. `clean_list [name]` — מרוקן את הרשימה (REST `replace` עם `[]`, נשארת קיימת) + `refresh_ui`.

## פונקציה `draw [name]`
Run: `python C:\Users\nsyon\SCAN\wl_draw.py [WATCHLIST_NAME]`  (= `draw(watchlist)`)

1. `ensure_tv` — מוודא תקשורת ל-TradingView.
2. `fetch_scanner_levels` — רמות שבועי/חודשי/52ש ל**כל** הסמלים בקריאת scanner אחת (batch עד 200, retry ×3).
3. לכל סמל ברשימה — `draw_symbol`: אתמול מ-Yahoo (retry ×3) → ניווט לגרף → `removeAllShapes` → ציור 9 הקווים → שמירה.
4. עמידות: קריסת סמל בודד (למשל timeout ב-CDP) → חיבור CDP מחודש וממשיכים לסמל הבא — לא מפילים את הריצה.

**9 הרמות (כיתוב fontsize 28):**

| קבוצה | קווים | צבע | מקור |
|---|---|---|---|
| אתמול | גבוה / נמוך / סגירה | צהוב (מקווקו) | Yahoo daily — הבר שהסתיים |
| שבועי | גבוה / נמוך | ירוק | TradingView scanner — `high\|1W` / `low\|1W` |
| חודשי | גבוה / נמוך | כתום | TradingView scanner — `high\|1M` / `low\|1M` |
| 52 שבועות | גבוה / נמוך | כחול | TradingView scanner — `price_52_week_high/low` |

> הערה: מיועד לרוץ **לפני פתיחת המסחר** (שעון US Eastern) — כך "אתמול" הוא הבר היומי שהסתיים, והברים השבועי/חודשי של ה-scanner משקפים את התקופה עד אתמול. אותם מקורות ואותן עמודות כמו `tv_score` ב-dayscan20.

---

## דוגמאות הפעלה
- `watchlist draw preMarketGaps` → מצייר את הרמות על כל מניות הרשימה.
- `watchlist clean preMarketGaps` → מנקה ציורים ומרוקן את הרשימה (נשארת קיימת).

## קבצים
| קובץ | תפקיד |
|---|---|
| `wl_clean.py` | `clean(watchlist)` + `clean_symbol(chart, symbol)` |
| `wl_draw.py` | `draw(watchlist)` + `draw_symbol(chart, symbol, sc)` + `fetch_scanner_levels(symbols)` + `fetch_prev_day(ticker)` |
| `wl_common.py` | `read_watchlist_symbols(watchlist)` (סמל מלא) + `Chart` (חיבור CDP: navigate/run_js/wait_ready) |
| `tv_hist.py` | **לא בשימוש** ע"י wl_draw מ-2026-07-02 (הוחלף ב-scanner+Yahoo). תוקן לסגור websocket אחרי כל קריאה (`_hist`) למקרה שסקריפט אחר ישתמש בו |

## תלויות
`wl_*.py` תלויים ב-`brew.py` (`ensure_tv`, `clean_list`, `refresh_ui`) — חייבים להישאר ב-`C:\Users\nsyon\SCAN`. `tvDatafeed` (pip) אינו נדרש עוד ל-draw.
