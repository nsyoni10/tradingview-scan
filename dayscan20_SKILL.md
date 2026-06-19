---
name: dayscan20
description: "DayScan20 — סריקה יומית מלאה (לשעבר dayscan_pivot). קורא סקרינרים CoffeeL/CoffeeS, מריץ trading-analysis על כל הטיקרים, בוחר TOP 10 LONG/SHORT, מריץ us-stock-analysis על העשירייה, מוסיף ל-DAYSCAN ומצייר רמות על הגרפים. הפעל כאשר המשתמש כותב: dayscan20."
---

## Step 0 — TradingView (הפעלה אוטומטית)

כל הסקריפטים מפעילים את TradingView Desktop לבד עם CDP (port 9222) דרך `ensure_tv` אם הוא לא רץ — אין צורך ב-taskkill/Start-Process ידני.
לאימות בלבד: Invoke-RestMethod http://localhost:9222/json | Where-Object { $_.url -like "*tradingview*" }
הערה: שלב 1 קורא את ה-watchlist של CoffeeL/CoffeeS דרך `brew.read_list` (REST) — אין צורך בטאב Screener פתוח. `LONG.CSV`/`SHORT.CSV` הם fallback אחרון בלבד (אם הרשימה ריקה / TV מנותק).

## Step 1 — Read tickers from TradingView Screeners

Run: C:\Users\nsyon\SCAN\step1_screeners.py

Result (via brew.read_list — REST watchlist):
  LONG_SYMBOLS  ← CoffeeL watchlist → _long_syms.json
  SHORT_SYMBOLS ← CoffeeS watchlist → _short_syms.json

Remove "R" from both lists (not a ticker — screener marker).

## Step 2 — Run trading-analysis on all tickers → Table 1

Run: C:\Users\nsyon\SCAN\_run_ta_long.py   → _trading_analysis_long.json
Run: C:\Users\nsyon\SCAN\_run_ta_short.py  → _trading_analysis_short.json

(שני הסקריפטים מיישמים את trading-analysis: מביאים Yahoo, מחשבים 9 שדות + macd/signal,
 וקוראים את הטיקרים מ-_long_syms.json / _short_syms.json — לא רשימה קשיחה.)

Each ticker returns 9 fields:
  symbol, price, change_pct, rsi, vol, rec, sentiment, sma20, sma50

Save results to: _trading_analysis_long.json / _trading_analysis_short.json

Generate: C:\Users\nsyon\SCAN\dayscan_pivot_table1.html
  — One row per ticker, all 9 fields + Score column

## Step 3 — Score and select TOP 10

Calculate score for each ticker:
  RSI < 30  → +2
  RSI < 45  → +1
  RSI > 70  → -2
  RSI > 60  → -1
  MACD > Signal → +1
  MACD < Signal → -1
  Price > SMA20 > SMA50 → +2
  Price < SMA20 < SMA50 → -2

TOP 10 LONG selection:
  1. First: Rec = STRONG BUY, sorted by highest score
  2. Then: remaining, sorted by highest score
  Fill up to 10

TOP 10 SHORT selection:
  1. First: Rec = STRONG SELL, sorted by lowest score
  2. Then: remaining, sorted by lowest score
  Fill up to 10

Run: C:\Users\nsyon\SCAN\_score_select.py
  — מיישם את הניקוד והבחירה למעלה; גם מייצר dayscan_pivot_table1.html
  — Save: _top10_long.json / _top10_short.json
⚠️ אל תשתמש ב-step3_score.py — שבור (KeyError: 'macd_signal' במקום 'signal'). הוסט ל-.broken_bak.

## Step 4 — Run us-stock-analysis on TOP 10 → Table 2 + Chart drawings

Run skill: us-stock-analysis(TOP 10 LONG tickers)
Run skill: us-stock-analysis(TOP 10 SHORT tickers)

### 4a — Search and collect data

For each ticker, search web for: 52W high/low, support, resistance, key levels

### 4b — Extract fields to Table 2

Extract from results:
  52W high, 52W low
  Resistance upper, Resistance near
  Support near, Support strong, Support main
  Entry long aggressive, Entry long conservative
  Short opportunity, Short target

Generate: C:\Users\nsyon\SCAN\dayscan_pivot_table2.html
  — One row per ticker, all fields above

### 4c — Save notes as HTML

Save raw results to: C:\Users\nsyon\SCAN\dayscan_pivot_notes.html
  Title: "תוצאת הרצה — [DATE]"
  TAG: "dayscan_pivot_run" in meta tag
  One row per ticker: Symbol + raw text from search

### 4d — Run script + merge levels into _top10 (חובה לציור!)

Run: C:\Users\nsyon\SCAN\step4_levels.py
  — מכניס את רמות us-stock-analysis ל-20 הטיקרים (price + 11 רמות + note)
  — מייצר: dayscan_pivot_table2.html, dayscan_pivot_notes.html, _us_levels.json
  — **ממזג 11 מפתחות רמות לתוך _top10_long/short.json** — חובה, אחרת
    tv_mark_charts_pivot.py מקבל no levels ומצייר 0 קווים. המפתחות:
    s_near, s_strong, s_main, r_near, r_upper, w52_high, w52_low,
    entry_long_agg, entry_long_con, short_opp, short_target
⚠️ אל תשתמש ב-step4_tables.py — שבור (hardcode מיושן + אין מיזוג ל-_top10). הוסט ל-.broken_bak.

## Step 5 — Add to DAYSCAN watchlist + Draw on charts

Add TOP 10 LONG + TOP 10 SHORT to DAYSCAN watchlist:
  Run: C:\Users\nsyon\SCAN\tv_watchlist_pivot.py
  Reads from: _top10_long.json / _top10_short.json
  (REST set_list + ensure_tv — ללא לחיצות UI שבירות)

Draw colored lines on charts:
  Run: C:\Users\nsyon\SCAN\tv_mark_charts_pivot.py
  Reads from: _top10_long.json / _top10_short.json
  Red = Support, Green = Entry/Target, Blue = Resistance/52W,
  Yellow(dashed) = גבוה/נמוך של אתמול (מ-Yahoo, הבר היומי המלא האחרון; סגירה הושמטה — חופפת לכניסה)
  13 קווים לגרף (11 רמות + Yest High/Low); כיתוב בגודל fontsize 28 (~פי 2)

## Output files

- dayscan_pivot_table1.html — All tickers with trading-analysis data + score
- dayscan_pivot_table2.html — TOP 10 with us-stock-analysis data
- dayscan_pivot_notes.html — Raw skill output per ticker with TAG
- _trading_analysis_long.json
- _trading_analysis_short.json
- _top10_long.json
- _top10_short.json

## תלויות
- כל הסקריפטים תלויים ב-brew.py (ensure_tv, set_list, qualify_tickers) — חייב להישאר ב-C:\Users\nsyon\SCAN
- הסקריפטים משתמשים בקבצי ה-_pivot (tv_watchlist_pivot.py, tv_mark_charts_pivot.py) — נפרדים מקבצי dayscan/rundayscan הרגילים (tv_watchlist.py, tv_mark_charts.py). אל תמחק את הקבצים הרגילים — הם שייכים לסקיל dayscan.
