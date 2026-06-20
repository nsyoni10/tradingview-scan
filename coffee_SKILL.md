---
name: coffee
description: "☕ Coffee — סריקת בוקר יומית. מביא מדדי שוק (S&P, QQQ, VIX, נפט, זהב, אגח 10Y), חוזים עתידיים (ES, NQ, YM, RTY), ומציג טבלאות TOP LONG/SHORT עם הציון האובייקטיבי (±5) מ-tv_score. הפעל כאשר המשתמש כותב: coffee, קופי, סקירת בוקר."
---

# ☕ Coffee — סריקת בוקר

## עיקרון
**הכל אובייקטיבי — אפס hardcode, אפס morning-note מומצא.** מדדי שוק/חוזים מ-Yahoo (טרי);
מניות מ-`_top10` של tv_score (TradingView). כל מספר נמשך מ-API.

## דרישה מקדימה
שהרצה עדכנית של **dayscan20** (tv_score) קיימת — היא מייצרת `_top10_long/short.json`.
אם הם ישנים, coffee יציג מניות ישנות. הרץ dayscan20 קודם לתמונה עדכנית.

## הרץ:
```
python C:\Users\nsyon\SCAN\build_coffee.py
```
## פתח בדפדפן:
```
start C:\Users\nsyon\SCAN\coffee_pivot.html
```

## הסקריפט מייצר קובץ אחד עם:
- 6 מדדים: S&P, QQQ, VIX, נפט, זהב, אגח 10Y (טרי מ-Yahoo)
- 4 חוזים עתידיים: ES, NQ, YM, RTY
- **TOP LONG** — מ-`_top10_long.json`: טיקר, ציון אובייקטיבי ±5, מחיר, המלצת אנליסטים (Strong Buy…Strong Sell), ו-6 רמות (52W/חודשי/שבועי גבוה/נמוך)
- **TOP SHORT** — מ-`_top10_short.json`: אותם שדות
- רוחב: max-width 930px, טבלאות עם גלילה אופקית.

## תלויות:
- `_top10_long.json` / `_top10_short.json` — מ-dayscan20 (tv_score).

## הוצא משימוש
- ה-morning-note המומצא (חדשות hardcoded) הוסר — היה לא אובייקטיבי.
- כבר לא קורא מ-`_trading_analysis_*.json` או `dayscan_pivot_notes.html` (הפייפליין הישן).
- גיבוי הגרסה הקודמת: `build_coffee.py.bak_before_objective`.
