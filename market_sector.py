"""
market_sector.py — ציון שוק וסקטור ל-checkup (16/12/2026), בשלוש פקודות:

1. probe  — מי בסקטור מה:
     python3 market_sector.py probe checkup_data/data_YYYY-MM-DD.json
   כותב checkup_data/ms_probe_N.pine (עד 20 טיקרים בכל אחד). רק מניות שהמטה שלהן בארה"ב
   (השדה "country" מה-batch = "United States"); כל השאר מקבלות ציון ניטרלי.
   כל קובץ: mcp-tv-run-pine-indicator עם symbol=AMEX:SPY, return_bars=1. כל plot = טיקר, הערך = מספר הסקטור.
   לשמור את כל ה-plots מכל הקבצים כ-{"<כותרת ה-plot>": ערך} ב-checkup_data/ms_probe.json.
2. group  — סקריפט לכל קבוצת סקטורים:
     python3 market_sector.py group checkup_data/data_YYYY-MM-DD.json checkup_data/ms_probe.json
   כותב checkup_data/ms_group_N.pine (עד 3 סקטורים בכל אחד).
   כל קובץ: mcp-tv-run-pine-indicator עם symbol=AMEX:SPY, return_bars=2. לקחת את הבר של bar_date
   (כשהשוק סגור — האחרון). לשמור את כל ה-plots מכל הקבצים כ-{"<כותרת>": ערך} ב-checkup_data/ms_group.json.
3. merge  — מכניס את התוצאות ל-JSON של checkup:
     python3 market_sector.py merge checkup_data/data_YYYY-MM-DD.json checkup_data/ms_group.json

הציון (0-100): שוק (SPY) 30 + תעודת הסקטור 30 + מובילות הסקטור 25 + המניה מול הסקטור ב-20 יום 15.
אזהרה (ms_against=1): תעודת הסקטור סוגרת מתחת ל-SMA50 ו-SMA50 נמוך מלפני 10 ימים. לא משנה ציון.
"""
import json
import os
import sys

# מספר סקטור → (מפתח, תעודת סקטור, 8 מובילות). מפתח = תעשייה לשלוש תעשיות מיוחדות, אחרת syminfo.sector
SECTORS = {}
_P = {
 "SEMI": ("NASDAQ:SMH", "NASDAQ:NVDA NYSE:TSM NASDAQ:AVGO NASDAQ:AMD NASDAQ:MU NASDAQ:LRCX NASDAQ:AMAT NASDAQ:QCOM"),
 "BIO":  ("AMEX:XBI", "NASDAQ:VRTX NASDAQ:REGN NASDAQ:ALNY NASDAQ:INSM NASDAQ:GILD NASDAQ:AMGN NASDAQ:ARGX NASDAQ:BIIB"),
 "REIT": ("AMEX:XLRE", "NYSE:PLD NYSE:AMT NASDAQ:EQIX NYSE:WELL NYSE:SPG NYSE:O NYSE:PSA NYSE:DLR"),
 "Electronic Technology": ("AMEX:XLK", "NASDAQ:NVDA NASDAQ:AAPL NASDAQ:AVGO NASDAQ:AMD NASDAQ:MU NASDAQ:CSCO NASDAQ:QCOM NYSE:ANET"),
 "Technology Services": ("AMEX:XLK", "NASDAQ:MSFT NYSE:ORCL NASDAQ:PLTR NYSE:CRM NYSE:NOW NASDAQ:ADBE NASDAQ:INTU NASDAQ:PANW"),
 "Health Technology": ("AMEX:XLV", "NYSE:LLY NYSE:JNJ NYSE:ABBV NYSE:MRK NYSE:ABT NYSE:TMO NASDAQ:ISRG NASDAQ:AMGN"),
 "Health Services": ("AMEX:XLV", "NYSE:UNH NYSE:CVS NYSE:CI NYSE:ELV NYSE:HCA NYSE:MCK NYSE:COR NYSE:HUM"),
 "Finance": ("AMEX:XLF", "NYSE:JPM NYSE:BRK.B NYSE:V NYSE:MA NYSE:BAC NYSE:WFC NYSE:GS NYSE:MS"),
 "Consumer Non-Durables": ("AMEX:XLP", "NYSE:PG NYSE:KO NASDAQ:PEP NYSE:PM NASDAQ:MDLZ NYSE:CL NYSE:MO NYSE:EL"),
 "Retail Trade": ("AMEX:XLY", "NASDAQ:AMZN NYSE:HD NYSE:LOW NYSE:TJX NASDAQ:ORLY NYSE:AZO NASDAQ:ROST NYSE:TGT"),
 "Consumer Durables": ("AMEX:XLY", "NASDAQ:TSLA NASDAQ:GM NYSE:F NYSE:DHI NYSE:LEN NYSE:PHM NYSE:DECK NYSE:GRMN"),
 "Consumer Services": ("AMEX:XLY", "NYSE:MCD NASDAQ:SBUX NASDAQ:BKNG NASDAQ:MAR NASDAQ:HLT NYSE:CMG NYSE:RCL NASDAQ:ABNB"),
 "Producer Manufacturing": ("AMEX:XLI", "NYSE:GE NYSE:CAT NYSE:ETN NASDAQ:HON NYSE:DE NYSE:PH NYSE:EMR NYSE:ITW"),
 "Industrial Services": ("AMEX:XLI", "NYSE:WM NYSE:RSG NYSE:PWR NYSE:EME NYSE:URI NYSE:ACM NYSE:MTZ NYSE:FIX"),
 "Transportation": ("AMEX:XLI", "NYSE:UNP NYSE:UPS NASDAQ:CSX NYSE:NSC NYSE:FDX NASDAQ:ODFL NYSE:DAL NYSE:UBER"),
 "Commercial Services": ("AMEX:XLI", "NASDAQ:CTAS NASDAQ:ADP NASDAQ:PAYX NASDAQ:CPRT NASDAQ:VRSK NYSE:EFX NYSE:OMC NYSE:BAH"),
 "Distribution Services": ("AMEX:XLI", "NYSE:GWW NASDAQ:FAST NYSE:SYY NYSE:CAH NYSE:WCC NASDAQ:POOL NYSE:MCK NYSE:COR"),
 "Energy Minerals": ("AMEX:XLE", "NYSE:XOM NYSE:CVX NYSE:COP NYSE:EOG NYSE:OXY NYSE:DVN NASDAQ:FANG NYSE:HAL"),
 "Industrial Services Energy": ("AMEX:XLE", ""),
 "Process Industries": ("AMEX:XLB", "NASDAQ:LIN NYSE:SHW NYSE:APD NYSE:ECL NYSE:DD NYSE:DOW NYSE:PPG NYSE:IFF"),
 "Non-Energy Minerals": ("AMEX:XLB", "NYSE:FCX NYSE:NEM NYSE:SCCO NYSE:NUE NASDAQ:STLD NYSE:VMC NYSE:MLM NYSE:AA"),
 "Utilities": ("AMEX:XLU", "NYSE:NEE NYSE:SO NYSE:DUK NASDAQ:CEG NYSE:VST NASDAQ:AEP NYSE:SRE NYSE:D"),
 "Communications": ("AMEX:XLC", "NASDAQ:META NASDAQ:GOOGL NASDAQ:NFLX NYSE:T NYSE:VZ NASDAQ:TMUS NYSE:DIS NASDAQ:CHTR"),
}
for _i, _k in enumerate(["SEMI", "BIO", "REIT", "Electronic Technology", "Technology Services", "Health Technology",
                         "Health Services", "Finance", "Consumer Non-Durables", "Retail Trade", "Consumer Durables",
                         "Consumer Services", "Producer Manufacturing", "Industrial Services", "Transportation",
                         "Commercial Services", "Distribution Services", "Energy Minerals", "Process Industries",
                         "Non-Energy Minerals", "Utilities", "Communications"], 1):
    SECTORS[_i] = (_k, _P[_k][0], _P[_k][1].split())

US = "United States"
PROBE_SIZE = 20
SECTORS_PER_SCRIPT = 3

SID = """sid() =>
    ind = syminfo.industry
    sec = syminfo.sector
    key = syminfo.country != "US" ? "NONE" : ind == "Semiconductors" ? "SEMI" : ind == "Biotechnology" ? "BIO" : ind == "Real Estate Investment Trusts" ? "REIT" : sec
    r = """ + " : ".join(f'key == "{k}" ? {i}' for i, (k, _, _) in SECTORS.items()) + """ : 0
    r
"""

F = """f() =>
    s20 = ta.sma(close, 20)
    s50 = ta.sma(close, 50)
    a = ta.atr(14)
    r = ta.rsi(close, 14)
    roc63 = (close / close[63] - 1) * 100
    roc20 = (close / close[20] - 1) * 100
    upv = math.sum(close > close[1] ? volume : 0, 10)
    dnv = math.sum(close < close[1] ? volume : 0, 10)
    ud = dnv > 0 ? upv / dnv : 2.0
    ext = (close - s20) / a
    body = math.abs(close - open)
    upW = high - math.max(open, close)
    loW = math.min(open, close) - low
    nearHi = high >= ta.highest(high, 20) * 0.98
    shoot = upW >= 2 * body and loW <= body and nearHi
    hang = loW >= 2 * body and upW <= body * 0.5 and nearHi
    bEng = close < open and close[1] > open[1] and open >= close[1] and close <= open[1] and nearHi
    revNow = shoot or hang or bEng
    rev3 = revNow or revNow[1] or revNow[2]
    vma = ta.sma(volume, 50)
    gapUp = open - close[1] > 1.5 * a[1] and volume > 2 * vma
    gapLow = ta.valuewhen(gapUp, low, 0)
    gapRecent = ta.barssince(gapUp) <= 5
    faded = gapRecent and close < gapLow
    [close, s20, s50, s50 > s50[10] ? 1.0 : 0.0, r, roc63, roc20, ud, ext, rev3 ? 1.0 : 0.0, faded ? 1.0 : 0.0, gapRecent ? 1.0 : 0.0]

trendPts(c, s20, s50, s50up, ud) =>
    p = 0.0
    p += c > s50 and s50up == 1.0 ? 10 : c > s50 ? 5 : 0
    p += c > s20 ? 5 : 0
    p += s20 > s50 ? 5 : 0
    p += ud >= 1.2 ? 10 : ud >= 1.0 ? 5 : 0
    p

leaderPts(c, s20, s50, r, ext, rev, faded) =>
    p = 0.0
    p += c > s50 and c > s20 ? 4 : c > s50 ? 2 : 0
    p += ext <= 2 and r < 75 ? 4.33 : ext <= 3 and r < 80 ? 2 : 0
    p -= rev == 1.0 ? 3 : 0
    p -= faded == 1.0 ? 2 : 0
    math.max(p, 0)
"""

HELPERS = """// trend points, against-long flag (close < SMA50 and SMA50 lower than 10 days ago), 20-day return
ev() =>
    [c, s20, s50, up, r, q, w, ud, x, v, fd, g] = f()
    [trendPts(c, s20, s50, up, ud), c < s50 and up == 0.0 ? 1.0 : 0.0, w]

// leader points and 63-day return
lp() =>
    [c, s20, s50, up, r, q, w, ud, x, v, fd, g] = f()
    [leaderPts(c, s20, s50, r, x, v, fd), q]
"""


def us_tickers(data):
    """מניות שהמטה שלהן בארה"ב. בלי שדה country — נבדקות (Pine בודק גם את מדינת המסחר)."""
    return [s for s, d in data["tickers"].items() if d.get("country", US) == US]


def cmd_probe(data_path):
    data = json.load(open(data_path, encoding="utf-8"))
    syms = us_tickers(data)
    out_dir = os.path.dirname(data_path) or "."
    n = 0
    for i in range(0, len(syms), PROBE_SIZE):
        n += 1
        lines = ["//@version=6", 'indicator("checkup sector probe")', SID]
        lines += [f'plot(request.security("{s}", "D", sid()), "{s}")' for s in syms[i:i + PROBE_SIZE]]
        open(f"{out_dir}/ms_probe_{n}.pine", "w").write("\n".join(lines) + "\n")
    print(f"{len(syms)} מניות עם מטה בארה\"ב, {len(data['tickers']) - len(syms)} ניטרליות. קבצים: ms_probe_1..{n}.pine")


def cmd_group(data_path, probe_path):
    data = json.load(open(data_path, encoding="utf-8"))
    probe = json.load(open(probe_path, encoding="utf-8"))
    by_sec = {}
    for s in us_tickers(data):
        idx = int(probe.get(s) or 0)
        data["tickers"][s]["ms_idx"] = idx
        if idx in SECTORS:
            by_sec.setdefault(idx, []).append(s)
    json.dump(data, open(data_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    out_dir = os.path.dirname(data_path) or "."
    secs = sorted(by_sec)
    n = 0
    for i in range(0, len(secs), SECTORS_PER_SCRIPT):
        n += 1
        L = ["//@version=6", 'indicator("checkup market sector")', F, HELPERS,
             '[mT, mA, mR] = request.security("AMEX:SPY", "D", ev())', 'plot(mT, "MKT")']
        for idx in secs[i:i + SECTORS_PER_SCRIPT]:
            _, etf, pool = SECTORS[idx]
            v = f"s{idx}"
            L.append(f'[{v}T, {v}A, {v}R] = request.security("{etf}", "D", ev())')
            for j, p in enumerate(pool, 1):
                L.append(f'[{v}p{j}, {v}q{j}] = request.security("{p}", "D", lp())')
            L += [f"{v}pts = array.from({', '.join(f'{v}p{j}' for j in range(1, len(pool) + 1))})",
                  f"{v}idx = array.sort_indices(array.from({', '.join(f'nz({v}q{j}, -999)' for j in range(1, len(pool) + 1))}), order.descending)",
                  f'plot({v}T * 20.0 / 30.0 + ({v}R - mR > 0 ? 10 : {v}R - mR > -2 ? 5 : 0), "SEC|{idx}")',
                  f'plot(math.min(array.get({v}pts, array.get({v}idx, 0)) + array.get({v}pts, array.get({v}idx, 1)) + array.get({v}pts, array.get({v}idx, 2)), 25), "LEAD|{idx}")',
                  f'plot({v}A, "AGAINST|{idx}")',
                  f'plot({v}R - mR, "RS|{idx}")']
            for s in by_sec[idx]:
                L.append(f'plot(request.security("{s}", "D", (close / close[20] - 1) * 100) - {v}R, "STK|{s}")')
        open(f"{out_dir}/ms_group_{n}.pine", "w").write("\n".join(L) + "\n")
    print(f"{len(secs)} סקטורים, קבצים: ms_group_1..{n}.pine")
    for idx in secs:
        print(f"  {idx:2} {SECTORS[idx][0]:24} {SECTORS[idx][1]:11} {' '.join(by_sec[idx])}")


def cmd_merge(data_path, group_path):
    data = json.load(open(data_path, encoding="utf-8"))
    g = json.load(open(group_path, encoding="utf-8"))
    mkt = g.get("MKT")
    for s, d in data["tickers"].items():
        idx, rs_stk = d.get("ms_idx", 0), g.get(f"STK|{s}")
        d.update(ms_total=None, ms_etf=None, ms_sector=None, ms_against=0)
        if d.get("country", US) != US or idx not in SECTORS or rs_stk is None or mkt is None:
            continue
        sec, lead = g.get(f"SEC|{idx}"), g.get(f"LEAD|{idx}")
        if sec is None or lead is None:
            continue
        stk = 15 if rs_stk > 3 else 10 if rs_stk > 0 else 5 if rs_stk > -3 else 0
        d.update(ms_total=round(mkt + sec + lead + stk, 1), ms_etf=SECTORS[idx][1].split(":")[1],
                 ms_sector=SECTORS[idx][0], ms_against=int(g.get(f"AGAINST|{idx}") or 0),
                 ms_market_pts=mkt, ms_sector_pts=sec, ms_leaders_pts=lead, ms_stock_pts=stk,
                 ms_sec_vs_spy20=g.get(f"RS|{idx}"), ms_stk_vs_sec20=rs_stk)
    json.dump(data, open(data_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for s, d in data["tickers"].items():
        t = d["ms_total"]
        print(f"{s:14} {'ניטרלי' if t is None else f'{t:5.1f}'} {d['ms_etf'] or ''} {'⚠ נגד לונג' if d['ms_against'] else ''}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["probe"] and len(a) == 2:
        cmd_probe(a[1])
    elif a[:1] == ["group"] and len(a) == 3:
        cmd_group(a[1], a[2])
    elif a[:1] == ["merge"] and len(a) == 3:
        cmd_merge(a[1], a[2])
    else:
        sys.exit(__doc__)
