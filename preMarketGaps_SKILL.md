---
name: preMarketGaps
description: "preMarketGaps (פערי טרום-מסחר) — סורק גאפרים. scan: WebFetch ל-Yahoo gainers → סינון (gap>5, price>3, vol>50k) → כל מה שעובר (בלי תקרה) ממוין לפי gap% → קטליסט Benzinga לכל אחד → JSON + HTML בעברית מלאה + watchlist preMarketGaps + ציור רמות בכל גרף (דרך הסקיל watchlist). clean: מנקה את הרשימה והציורים כמו cleanDayscan. הפעל כאשר המשתמש כותב: preMarketGaps, scan, clean."
---

## הפעלה (dispatch) — חובה, קרא קודם
לסקיל **שתי פונקציות בלבד**: `scan` ו-`clean`. הפעלה לפי מה שהמשתמש כותב:

| המשתמש כותב | הרץ |
|---|---|
| `premarketgaps scan` | **`scan`** בלבד |
| `premarketgaps clean` | **`clean`** בלבד |
| `premarketgaps` (בלי ארגומנט) | **קודם `clean`, ואז `scan`** (ניקוי מלא ואז סריקה מהתחלה) |

## עיקרון מנחה
**אפס המצאה.** כל נתון נמשך ממקור חי: Yahoo gainers + Benzinga (קטליסט) + Yahoo daily/premarket + TradingView scanner (רמות שבועי/חודשי/52ש). קטליסטים מילה-במילה מ-Benzinga, לא פרשנות.

## רקע ולמה — פילוסופיית המסחר
זו **שיטת עבודה לבחירת מניות**: לוקחים את אלה שאנחנו **מאמינים בהן** — שהראו **כוח ויושר** ושהן **לא מלכודת** — בדרכן ממחיר מוסכם למחיר חדש.

**3 שלבים שמניה כזו עוברת:**
- **א — ידיעה:** חדשות על המניה/החברה שיכולות להזיז אותה (= הקטליסט, שלב 2).
- **ב — תנועה בפרה-מרקט:** המניה זזה במסחר המוקדם (= הגאפ, שלב 1).
- **ג — כוח ויושר:** המניה מוכיחה ביקוש אמיתי ושהתנועה כנה — לא דחיפה של מוסדיים שקנו, פרקו, והיא ירדה. **אלה המניות שאנחנו בוחרים ומאמינים בהן.**

**אנחנו בוחרים רק את מניות שלב ג'.** ב-**10:00 בניו-יורק = 17:00 בישראל** (חצי שעה אחרי הפתיחה), עוברים על הרשימה ומשאירים רק מניות שעדיין:
- **מעל הגבוה היומי של אתמול** (קו צהוב), או
- **מעל הגבוה של הפרה-מרקט** (קו לבן).

מניה שעדיין מעל הרמות האלה ב-17:00 הוכיחה כוח ויושר — ביקוש אמיתי שספג את ההיצע, מגמה אמיתית וטובה. מי שהיה מלכודת מוסדית (distribution) כבר נפל מתחת לרמות עד 17:00. הקווים שאנחנו מציירים הם ה-**benchmark** שמולו נמדד שלב ג'. רמות שבועי/חודשי/52ש נותנות את התמונה הגדולה (פריצה מעל 52ש = "שמיים כחולים", מגמה חזקה במיוחד).

**זרימת העבודה המתוכננת:**
1. **הרצה מוקדמת (~15:00 בישראל / 8:00 ET):** `preMarketGaps` סורק, מסמן, ומצייר את הקווים על כל המועמדים.
2. **סקרינר אחרי 17:00 (10:00 ET):** עובר על ה-watchlist, **מסיר אוטומטית** את מי שלא בשלב ג' (לא מעל הגבוה של אתמול/פרה-מרקט). מה שנשאר = רק הפריצות האמיתיות.
   - דורש בעתיד פונקציה ב-`watchlist` שמסירה **סמלים בודדים** (לא ריקון מלא).

## תלות מקדימה — TradingView Desktop
כל סקריפטי ה-Python מפעילים את TradingView Desktop לבד עם CDP (port 9222) דרך `brew.ensure_tv` אם אינו רץ.

---

## פונקציה `scan`

### Step 1 — Yahoo gainers (WebFetch — מבוצע ע"י Claude)
WebFetch `https://finance.yahoo.com/markets/stocks/gainers/` — חילוץ לכל שורה: ticker, price, gap %, volume.

**סינון:** `gap_pct > 5` · `price > 3` · `premarket_volume > 50000`.
**מיון:** **כל** מה שעובר את הסינון, ממוין לפי gap% יורד — **בלי תקרה** (כמה שיותר; בפועל כל שורות ה-gainers שעוברות).

### Step 2 — קטליסט Benzinga (WebFetch — מבוצע ע"י Claude)
לכל **אחת מהמניות** (כל מי שעבר את הסינון): WebFetch `https://www.benzinga.com/quote/{TICKER}` עם הפרומפט המדויק:
> "What recent news or catalyst is driving {TICKER} stock today? Return a one-sentence summary, then up to 2 recent headlines verbatim. Just the data — no commentary."

כשל בטיקר יחיד → `catalyst=null`, `headlines=[]` (לא עוצר את הסריקה). אין קטליסט ספציפי לחברה → `null`/`[]` (לא להמציא).

### Step 3 — כתיבת פלטים (מבוצע ע"י Claude)
- Claude כותב `_pmg_top10.json` עם `symbol`, `price`, `gap_pct`, `premarket_volume` לכל הסמלים (כולם, בלי תקרה) — נקרא ע"י `pmg_watchlist` וה-HTML.
- `preMarketGaps_YYYY-MM-DD.json` — סכמת הפרומפט המקורי (כל המניות):
  ```
  {"scanned_at":"", "gappers":[
    {"rank":1,"symbol":"AAPL","price":175.20,"gap_pct":7.5,
     "premarket_volume":1200000,"catalyst":"...","headlines":["...","..."]}
  ]}
  ```
- `preMarketGaps.html` — טבלת **כל** המניות **בעברית מלאה**: קטליסט **וגם הכותרות מתורגמים לעברית**. שמות מותגים/טיקרים נשארים באנגלית בתוך משפט עברי.
- שורת סיכום: `Premarket Gappers: N names. Top: TICKER1 (X%) — catalyst1, TICKER2 (Y%) — catalyst2, TICKER3 (Z%) — catalyst3`

### Step 4 — הוספה ל-watchlist
Run: `python C:\Users\nsyon\SCAN\pmg_watchlist.py`
קורא `_pmg_top10.json`, מוסיף את כל הסמלים ל-watchlist `preMarketGaps`. משתמש ב-`set_list` + `sanitize_list` + `refresh_ui` (כמו brew) — ה-`refresh_ui` חיוני כדי שהפאנל יציג את הסמלים.

### Step 5 — ציור הרמות (דרך הסקיל `watchlist`)
קריאה לסקיל `watchlist` עם `preMarketGaps` כפרמטר: **`watchlist draw preMarketGaps`**.
פרטי הרמות (קבוצות, צבעים, מקורות) מוגדרים בסקיל `watchlist` בלבד — לא משוכפלים כאן.

---

## פונקציה `clean`
Run: `python C:\Users\nsyon\SCAN\pmg_clean.py`
עובד כמו `cleanDayscan` אבל על רשימת `preMarketGaps`: `removeAllShapes` בכל גרף + ריקון הרשימה דרך REST (`replace` עם `[]`) + שמירה.

---

## קבצים
| קובץ | תפקיד |
|---|---|
| `pmg_watchlist.py` | Step 4 — הוספה ל-watchlist preMarketGaps (set_list + sanitize + refresh) |
| `wl_draw.py` (סקיל `watchlist`) | Step 5 — ציור הרמות (`watchlist draw preMarketGaps`) |
| `pmg_clean.py` | ניקוי רשימה + ציורים |
| `preMarketGaps_[date].json`, `_pmg_top10.json`, `preMarketGaps.html` | פלטים |

> הערה: `pmg_draw.py` הוחלף ב-`wl_draw.py` (הסקיל `watchlist`). הקובץ נשאר על הדיסק אך אינו בשימוש ע"י הסקיל.

## תלויות
`pmg_*.py` תלויים ב-`brew.py` (`ensure_tv`, `qualify_tickers`, `set_list`, `read_list`, `sanitize_list`, `refresh_ui`) ו-`tv_switch_dayscan.py` — חייבים להישאר ב-`C:\Users\nsyon\SCAN`.
