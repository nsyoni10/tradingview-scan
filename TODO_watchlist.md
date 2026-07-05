# משימות פתוחות — אינטגרציית watchlist (29.06.2026)

מטרה: שכל הסקילים יעבדו דרך הסקיל הגנרי `watchlist` (clean/draw), בלי לוגיקה משוכפלת.
**אסור לגעת ב-`brew.py`** — הגרסה שלו סופית (קריאה בלבד).

## 1. cleandayscan → דרך watchlist clean
- `cleandayscan.py` מרוקן את DAYSCAN + מנקה ציורים, עם 'DAYSCAN' קשיח.
- לשנות שיקרא `python wl_clean.py DAYSCAN` (= `watchlist clean DAYSCAN`).
- לעדכן `cleandayscan_SKILL.md`. גיבוי לפני. לאמת על המסך שהרשימה מתרוקנת.

## 2. brew / create-if-missing — בקובץ חדש (לא ב-brew!)
- חסם: `pmg_watchlist.py` משתמש ב-`brew.set_list`, שרק מחליף רשימה קיימת ולא יוצר.
- אחרי מחיקת רשימה → אכלוס נכשל (`not_found`) → גם הציור נחסם.
- לבנות helper **בקובץ חדש** (למשל `wl_create.py`) שיוצר רשימה (POST ל-`/api/v1/symbols_list/custom/`) אם חסרה, ואז מאכלס. לחבר ל-`pmg_watchlist.py`.
- לאמת: למחוק רשימת בדיקה זמנית → לוודא שהאכלוס יוצר וממלא אותה מחדש.

## 3. dayscan20 → דרך watchlist draw
- dayscan20 מצייר דרך `tv_mark_charts_pivot.py`.
- לבדוק מעבר ל-`python wl_draw.py DAYSCAN` (= `watchlist draw DAYSCAN`).
- ⚠ הגדרות הרמות/צבעים שונות: dayscan20 = 9 קווים (כולל סגירת אתמול); watchlist/preMarketGaps = 10 (כולל פרה-מרקט). ליישב לפני המעבר.
- לעדכן `dayscan20_SKILL.md`. גיבוי לפני. לאמת שהקווים מופיעים בגרפים.
