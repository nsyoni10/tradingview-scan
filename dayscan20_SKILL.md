---
name: dayscan20
description: "DayScan20 — סריקה יומית. קורא CoffeeL/CoffeeS, מנקד אובייקטיבי דרך TradingView (דירוג טכני 3 טווחים + אנליסטים), מסנן סחירות, בוחר TOP 10 LONG/SHORT, מוסיף ל-DAYSCAN ומצייר 9 רמות אובייקטיביות. הפעל כאשר המשתמש כותב: dayscan20."
---

## עיקרון מנחה
**הכל אובייקטיבי — אפס hardcode, אפס המצאה, אפס מחקר web.** כל ציון ורמה נמשכים מ-API
(TradingView scanner + Yahoo). אותו קלט → אותו פלט, ניתן לאמת.

## Step 0 — TradingView (הפעלה אוטומטית)
כל הסקריפטים מפעילים את TradingView Desktop לבד עם CDP (port 9222) דרך `ensure_tv` אם אינו רץ.
לאימות בלבד: `Invoke-RestMethod http://localhost:9222/json | Where-Object { $_.url -like "*tradingview*" }`

## דרישה מקדימה — אכלוס CoffeeL/CoffeeS
לפני dayscan20, הרשימות צריכות מועמדים — דרך `brew` (ראה [[brew-new-sources-wip]]):
- CoffeeL (לונג): `brew Marketaux`, `brew StockTwits`, `brew Gainers`, `brew day_gainers`.
- CoffeeS (שורט): `brew Losers`, `brew day_losers`.
אם צד ריק → אין מועמדים לאותו צד (tv_score יבחר 0). לאיזון: לאכלס את שני הצדדים.

## Step 1 — ניקוד ובחירה (tv_score.py)
Run: `python C:\Users\nsyon\SCAN\tv_score.py`

הסקריפט עושה הכל בעצמו:
1. **קורא** את CoffeeL (לונג) ו-CoffeeS (שורט) דרך REST (סמלים מלאים EXCHANGE:TICKER).
2. **סינון סחירות** (שני הצדדים): מחיר > $10 · מחזור > 100K · ATR > 2%.
3. **ניקוד אובייקטיבי** לכל טיקר (טווח −5..+5):
   - טכני = ממוצע `Recommend.All` של 3 טווחים (יומי/שבועי/חודשי) + בונוס עקביות ±0.15
     (אם כל 3 הטווחים מסכימים בכיוון).
   - אנליסט = `(3 − recommendation_mark) / 2`  →  Strong Buy=+1 … Strong Sell=−1.
   - `BULL = 0.9 × טכני + 0.1 × אנליסט`, ואז מוצג בסקאלת ±5.
4. **בחירה**: LONG = BULL הכי גבוה (רק אם > 0) · SHORT = BULL הכי נמוך (רק אם < 0).
   שער איכות: כיוון בלבד — אין מילוי בכוח (רשימה יכולה לצאת קצרה מ-10).
5. **כותב** `_top10_long.json` / `_top10_short.json` — לכל מניה:
   `symbol, bull5, price` + 6 רמות אובייקטיביות מ-TradingView:
   `w52_high, w52_low, m_high, m_low, w_high, w_low`.
6. **כותב** `tv_score.html` (טבלת TOP LONG/SHORT).

קבועים: תקופת אינדיקטור ברירת מחדל = 14.

## Step 2 — הוספה ל-DAYSCAN (tv_watchlist_pivot.py)
Run: `python C:\Users\nsyon\SCAN\tv_watchlist_pivot.py`
קורא `_top10_long/short.json`, מוסיף את הסמלים ל-watchlist DAYSCAN (REST set_list + ensure_tv).

## Step 3 — ציור 9 קווים אובייקטיביים (tv_mark_charts_pivot.py)
Run: `python C:\Users\nsyon\SCAN\tv_mark_charts_pivot.py`
קורא `_top10_long/short.json`. מצייר לכל גרף **9 קווים בלבד** (כיתוב fontsize 28):

| קבוצה | קווים | צבע | מקור |
|---|---|---|---|
| 52 שבועות | גבוה / נמוך | כחול | TradingView |
| חודשי | גבוה / נמוך | כתום | TradingView |
| שבועי | גבוה / נמוך | ירוק | TradingView |
| אתמול | גבוה / נמוך / סגירה | צהוב מקווקו | Yahoo |

אין יותר תמיכות/התנגדויות/כניסות מומצאות — הוסרו.

## Output files
- `_top10_long.json` / `_top10_short.json` — TOP 10 + ציון + 6 רמות
- `tv_score.html` — טבלת ציונים

## תלויות
- `tv_score.py`, `tv_mark_charts_pivot.py`, `tv_watchlist_pivot.py` תלויים ב-`brew.py`
  (ensure_tv, qualify_tickers, set_list) — חייב להישאר ב-`C:\Users\nsyon\SCAN`.

## הוצא משימוש (אורכב ל-.bak — אל תשתמש)
- `_score_select.py` — הציון הביתי הישן (RSI הפוך, פילוסופיה לא קוהרנטית). הוחלף ב-tv_score.
- `step4_levels.py` — רמות hardcoded ממחקר web (מומצאות חלקית). הוחלף ברמות TradingView.
- `step1_screeners.py`, `_run_ta_long/short.py` — שלבי הפייפליין הישן; tv_score עושה הכל לבד.
