---
name: watchlist
description: "watchlist — כלי גנרי לרשימות מעקב ב-TradingView, מקבל שם רשימה כפרמטר. שתי פונקציות בלבד: clean [name] — מנקה ציורים מכל גרפי הרשימה ואז *מרוקן* את הרשימה (נשארת קיימת). draw [name] — מצייר על כל גרפי הרשימה רמות אובייקטיביות מ-TradingView. הפעל כאשר המשתמש כותב: watchlist clean [name] / watchlist draw [name]."
---

## עיקרון מנחה
**גנרי, שם רשימה בלבד — לעולם לא טיקר.** שתי הפונקציות מקבלות שם watchlist, קוראות את הסמלים המלאים (`EXCHANGE:TICKER`) מהרשימה החיה, ומריצות פעולה לכל סמל. **כל הנתונים מ-TradingView — אפס Yahoo** (הבורסה נקראת ישירות מהרשימה, לא נפתרת דרך Yahoo).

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
2. לכל סמל ברשימה `[name]` — `draw_symbol`: משיכת רמות → ניווט לגרף → `removeAllShapes` → ציור 9 הקווים → שמירה.

**9 הרמות (כיתוב fontsize 28):**

| קבוצה | קווים | צבע | מקור |
|---|---|---|---|
| אתמול | גבוה / נמוך / סגירה | צהוב (מקווקו) | tvdatafeed — יומי, הבר שהסתיים |
| שבוע-שעבר | גבוה / נמוך | ירוק | tvdatafeed — שבועי, השבוע שהסתיים |
| חודש-שעבר | גבוה / נמוך | כתום | tvdatafeed — חודשי, החודש שהסתיים |
| 52 שבועות | גבוה / נמוך | כחול | TradingView scanner |

> הערה: מיועד לרוץ **לפני פתיחת המסחר** (שעון US Eastern) — כך אתמול/שבוע-שעבר/חודש-שעבר הם התקופות שהסתיימו.

---

## דוגמאות הפעלה
- `watchlist draw preMarketGaps` → מצייר את הרמות על כל מניות הרשימה.
- `watchlist clean preMarketGaps` → מנקה ציורים ומרוקן את הרשימה (נשארת קיימת).

## קבצים
| קובץ | תפקיד |
|---|---|
| `wl_clean.py` | `clean(watchlist)` + `clean_symbol(chart, symbol)` |
| `wl_draw.py` | `draw(watchlist)` + `draw_symbol(chart, symbol)` + `fetch_52week(symbol)` |
| `wl_common.py` | `read_watchlist_symbols(watchlist)` (סמל מלא, בלי Yahoo) + `Chart` (חיבור CDP: navigate/run_js/wait_ready) |
| `tv_hist.py` | `prev_levels(ticker, exchange)` — רמות תקופה-קודמת מ-tvdatafeed |

## תלויות
`wl_*.py` תלויים ב-`brew.py` (`ensure_tv`, `clean_list`, `refresh_ui`) וב-`tvDatafeed` (pip) — חייבים להישאר ב-`C:\Users\nsyon\SCAN`.
