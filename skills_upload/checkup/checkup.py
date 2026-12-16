"""
checkup.py — סקיל checkup: דוח לונג יומי לרשימה הירוקה (רשימת הדגל הירוקה) מטריידינגוויו.

ציון כניסה ללונג בתחילת מהלך אחרי תיקון: כיוון (DI/ADX), מרובוזו, ווליום, CCI, SMA150, ושוק וסקטור.
שוק וסקטור (16/12/2026): לכל טיקר שדות ms_* מ-market_sector.py (ms_total 0-100, ms_etf, ms_against וכו').
בלי ms_total (מניה זרה / אין תעודת סקטור אמריקאית) = ציון ניטרלי. ms_against=1 = אזהרה בלבד, הציון לא משתנה.
הפלט הוא xlsx שמועלה ל-Google Drive ומומר ל-Google Sheet בשם "Summary of <date>".

קלט JSON כמו ב-ticker_report.py, ובנוסף לכל טיקר: "SMA150", "RVOL", "CCI", "CCI1", "ADX1" (ערכי אתמול),
בולינגר: "SMA20", "BBU" (יומי) ו-"SMA20W", "BBUW" (שבועי) — בלעדיהם הסטטוס נופל לחוק ה-ATR הישן,
ו-"bars": 12 נרות יומיים אחרונים [o,h,l,c,v] מהישן לחדש — מהם נגזרים prev/last, RVOL (יום אחרון מול 10 שלפניו) ומרובוזו.
שימוש:  python3 checkup.py checkup_data/data_YYYY-MM-DD.json out.xlsx
"""
import csv
import json
import sys

from openpyxl import Workbook
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from ticker_report import candle, levels, trend

RVOL_MIN = 1.2
MARU_BODY = 0.85      # מרובוזו: גוף ≥ 85% מטווח הנר
MARU_MIN_ATR = 0.5    # ...וגוף ≥ 0.5 ATR (נר עם עוצמה, לא נר קטנטן)
MARU_DAYS = 3         # מחפשים מרובוזו ב-3 ימי המסחר האחרונים
OK, BAD = "✅", "❌"

# ── תוכנית מסחר: כללי הכסף של המשתמש (16/11/2026) ─────────────────────
ACCOUNT = 6800            # גודל התיק ב-$
RISK_PCT = 0.01           # סיכון לטרייד: 1% מהתיק
MAX_TRADES = 5            # הכסף צריך להספיק ל-5-6 טריידים ביום → תקרת פוזיציה = תיק / 5
MIN_RR = 3.0              # יחס רווח לסיכון מינימלי
MIN_ROOM_ATR = 1.0        # הרמה הראשונה מעל המחיר חייבת להיות לפחות ATR אחד מעליו
STOP_MIN_ATR = 1.0        # הסטופ: הרמה הראשונה שנמצאת לפחות ATR אחד מתחת למחיר
YES, NO = "כן", "לא"

# ── שוק וסקטור (16/12/2026) ─────────────────────────────────────────
MS_NEUTRAL = 10           # בלי תעודת סקטור אמריקאית (מניה זרה) — ניטרלי, חצי מ-20
MS_HEADERS = ["שוק וסקטור (0-100)", "תעודת סקטור", "אזהרת סקטור"]


def ms_points(d):
    """ממיר את ציון השוק והסקטור (0-100) לנקודות בציון הכניסה (0-20)."""
    t = d.get("ms_total")
    if t is None:
        return MS_NEUTRAL
    return 20 if t >= 70 else 12 if t >= 50 else 5 if t >= 35 else 0


def ms_warning(d):
    """אזהרה בלבד כשתעודת הסקטור במגמת ירידה (סגירה מתחת ל-SMA50 ו-SMA50 יורד מלפני 10 ימים). לא משנה ציון."""
    if d.get("ms_against") == 1 and d.get("ms_etf"):
        return f"⚠ תעודת הסקטור {d['ms_etf']} במגמת ירידה, נגד לונג"
    return ""
PLAN_HEADERS = ["אפשר לסחור", "יעד", "סטופ", "יחס רווח/סיכון", "מניות", "פוזיציה $", "סיכון $", "רווח ביעד $"]


def trade_plan(d, st):
    """יעד, סטופ וגודל פוזיציה לפי כללי הכסף. ok=True רק כשאפשר לסחור.
    רמות: Pivot חודשי (P, R1, R2, S1, S2), שיא/שפל חודש ו-3 חודשים, EMA20/50 — בלי גבוה/נמוך של הנרות האחרונים."""
    c, a = d["last"][3], d["ATR"]
    lv = [d[k] for k in ("PP", "R1", "R2", "S1", "S2", "H1M", "L1M", "H3M", "L3M", "EMA20", "EMA50")]
    above = sorted(x for x in lv if x > c)
    below = sorted((x for x in lv if x <= c - STOP_MIN_ATR * a), reverse=True)
    p = dict(ok=False, why="", target=None, stop=None, rr=None, shares=None, pos=None, risk=None, profit=None)
    if not above or not below:
        p["why"] = "אין רמה ליעד" if not above else "אין רמה לסטופ"
        return p
    near, target, stop = above[0], above[-1], below[0]
    risk_ps = c - stop
    rr = (target - c) / risk_ps
    shares = int(min(ACCOUNT * RISK_PCT // risk_ps, ACCOUNT / MAX_TRADES // c))
    p.update(target=target, stop=stop, rr=rr, shares=shares, pos=shares * c,
             risk=shares * risk_ps, profit=shares * (target - c))
    room = (near - c) / a
    if st > 1:
        p["why"] = "הסטטוס לא מאפשר לונג"
    elif room < MIN_ROOM_ATR:
        p["why"] = f"התנגדות קרובה מדי ({room:.2f} ATR)"
    elif rr < MIN_RR:
        p["why"] = f"יחס נמוך ({rr:.1f})"
    elif shares < 1:
        p["why"] = "מניה אחת יקרה מתקרת הפוזיציה"
    else:
        p["ok"] = True
    return p


# ── ווליום: יום אחרון מול ממוצע 10 הימים שלפניו (בלי היום עצמו) ────────
def rvol(d):
    bars = d.get("bars")
    if bars and len(bars) >= 11:
        prior = [b[4] for b in bars[-11:-1]]
        return bars[-1][4] / (sum(prior) / len(prior))
    return d["RVOL"]


# ── מרובוזו ירוק ב-N הימים האחרונים ─────────────────────────────────────
def marubozu(d):
    bars = d.get("bars") or [d["prev"] + [0], d["last"] + [0]]
    for ago, (o, h, l, c, _) in enumerate(reversed(bars[-MARU_DAYS:])):
        rng = h - l
        if rng > 0 and c > o and (c - o) / rng >= MARU_BODY and (c - o) >= MARU_MIN_ATR * d["ATR"]:
            return ago
    return None


# ── ציון כניסה ללונג 0-100 (תחילת מהלך אחרי תיקון, דגש על כיוון) ─────────
def score(d, cd, res, rv, maru):
    pts = {}
    c, o = d["last"][3], d["last"][0]
    adx, dip, dim = d["ADX"], d["DIp"], d["DIm"]

    # כיוון (25): +DI מעל -DI, ADX סביב 20 ומעלה, ADX עולה — נספר רק כשהכיוון ללונג
    if dip > dim:
        pts["כיוון"] = 12 + (9 if adx >= 20 else 4 if adx >= 18 else 0) + (4 if adx > d.get("ADX1", adx) else 0)
    else:
        pts["כיוון"] = 0

    # נר עם עוצמה (20): מרובוזו ירוק ב-3 הימים האחרונים + דפוס הנר האחרון
    pts["נר"] = (12 if maru == 0 else 8 if maru is not None else 0) + cd["pts"] * 0.32

    # ווליום (15): רק על נר ירוק — ווליום גבוה על נר אדום הוא מכירה
    if c > o:
        pts["ווליום"] = 15 if rv >= 1.5 else 10 if rv >= RVOL_MIN else 4 if rv >= 1.0 else 0
    else:
        pts["ווליום"] = 0

    # CCI (10): יציאה מתיקון — חוצה למעלה את -100 או את 0, או עולה מתחת ל-100
    cci, cci1 = d["CCI"], d.get("CCI1", d["CCI"])
    if cci > cci1 and ((cci1 < -100 <= cci) or (cci1 < 0 <= cci)):
        pts["CCI"] = 10
    elif cci > cci1 and cci < 100:
        pts["CCI"] = 7
    elif cci > cci1 and cci < 200:
        pts["CCI"] = 3
    else:
        pts["CCI"] = 0

    # מעל SMA150 (10)
    pts["SMA150"] = 10 if c > d["SMA150"] else 0

    # שוק וסקטור (20): מתוך ציון 0-100 של market_sector.pine. "לא מתוח" (5) הוסר — המתיחה כבר בסטטוס
    pts["שוק וסקטור"] = ms_points(d)

    room = (res[0][0] - c) / d["ATR"] if res else 3
    return round(sum(pts.values())), room


# ── סטטוס: בולינגר יומי ושבועי + כיוון + ווליום ──────────────────────
STATUS = ["✅ יש מקום", "🔵 כמעט שם", "👁 מעקב", "🔴 מתוחה בשבועי", "⛔ לא לסחור"]
STATUS_FILL = ["C6EFCE", "BDD7EE", "FFEB9C", "FFC7CE", "D9D9D9"]
BB_MAX = 2.0                    # מעל +2σ (מחוץ לרצועה העליונה) = מתוחה
STRETCH_ATR_FALLBACK = 2.0      # לנתונים ישנים בלי בולינגר: מרחק מ-EMA20 ב-ATR
MIN_AVG_VOL = 500_000           # מתחת לממוצע 10 ימים כזה — מניה לא סחירה, לא לסחור


def bb_pos(close, mid, upper):
    """מיקום ברצועת בולינגר ביחידות σ: 0 = על SMA20, +2 = על הרצועה העליונה."""
    if mid is None or upper is None or upper <= mid:
        return None
    return (close - mid) / ((upper - mid) / 2)


def status(d):
    """מחזיר (אינדקס ב-STATUS, בולינגר יומי σ, בולינגר שבועי σ, סיבה)."""
    c = d["last"][3]
    bd = bb_pos(c, d.get("SMA20"), d.get("BBU"))
    bw = bb_pos(c, d.get("SMA20W"), d.get("BBUW"))
    daily_stretched = bd > BB_MAX if bd is not None else (c - d["EMA20"]) / d["ATR"] > STRETCH_ATR_FALLBACK
    weekly_stretched = bw is not None and bw > BB_MAX
    adx, adx1, up = d["ADX"], d.get("ADX1", d["ADX"]), d["DIp"] > d["DIm"]

    if d["vol10"] < MIN_AVG_VOL:
        return 4, bd, bw, f"ווליום נמוך: {d['vol10']:,.0f} מניות ביום בממוצע (מינימום {MIN_AVG_VOL:,})"
    if d["ATR"] / c < 0.005:
        return 4, bd, bw, "מחיר קפוא"
    if not up and adx >= 20:
        return 4, bd, bw, "מגמת ירידה (-DI מעל +DI, ADX ≥ 20)"
    if not up or (adx < 20 and adx <= adx1):
        return 4, bd, bw, "אין עדיין כיוון ללונג"
    if weekly_stretched:
        return 3, bd, bw, "מתוחה בשבועי (מעל הרצועה העליונה השבועית)"
    if daily_stretched:
        return 2, bd, bw, "מתוחה ביומי, טובה בשבועי — להשאיר ברשימה ולבדוק שוב מחר"
    if adx >= 20:
        return 0, bd, bw, "טובה בשבועי וביומי, +DI מעל -DI, ADX ≥ 20"
    return 1, bd, bw, "טובה בשבועי וביומי, +DI מעל -DI, ADX מתחת ל-20 ועולה"


NEWS_RED, NEWS_YELLOW = "⚠", "ℹ"


def news_cell(d):
    """עמודת החדשות: news_level = red / yellow / none, news = טקסט קצר. בלי news_level = לא נבדק."""
    lvl = d.get("news_level")
    if lvl is None:
        return ""
    txt = d.get("news", "").strip()
    if lvl == "red":
        return f"{NEWS_RED} {txt}"
    if lvl == "yellow":
        return f"{NEWS_YELLOW} {txt}"
    return "—"


WEEKLY = "★ שבועי"


def sr_cells(d, c, sup, res):
    """3 רמות מתחת לסגירה ו-3 מעליה — Pivot Points Standard של טריידינגוויו (Traditional, חודשי).
    רמה שגם רמה שבועית יושבת עליה מסומנת ★ ונצבעת. בלי השדות — הרמות הישנות."""
    def cell(x):
        t = f"{x['name']} {x['p']:.2f} ({(x['p'] / c - 1) * 100:+.1f}%)"
        return t + (f" {WEEKLY} ({x['wname']})" if x.get("weekly") else "")
    if d.get("sr_sup") and "name" in d["sr_sup"][0]:
        s3 = [cell(x) for x in d["sr_sup"]]
        r3 = [cell(x) for x in d.get("sr_res", [])]
    else:
        s3 = [f"{x[0]:.2f}" for x in sup[:3]]
        r3 = [f"{x[0]:.2f}" for x in res[:3]]
    pad = lambda l: (l + ["אין"] * 3)[:3]
    return pad(s3) + pad(r3)


def corr_cells(d, c):
    """תיקון: משיא 3 החודשים (תחילת התיקון) לשפל שאחריו. מתחת ל-50% = דיסקאונט."""
    if d.get("corr_mid") is None:
        return [""] * 4
    return [
        "דיסקאונט" if d["zone"] == "discount" else "פרמיום",
        d["corr_mid"], f"{d['corr_hi']:.2f} ({d['corr_hi_date'][8:10]}/{d['corr_hi_date'][5:7]})",
        f"{d['corr_lo']:.2f} ({d['corr_lo_date'][8:10]}/{d['corr_lo_date'][5:7]})",
    ]


def build(data, out):
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.sheet_view.rightToLeft = True

    headers = [
        "טיקר", "סטטוס", "בולינגר יומי (σ)", "בולינגר שבועי (σ)", "ציון כניסה", "חדשות",
        *MS_HEADERS,
        "תמיכה 1", "תמיכה 2", "תמיכה 3", "התנגדות 1", "התנגדות 2", "התנגדות 3",
        "אזור", "קו 50%", "תחילת התיקון", "שפל התיקון",
        "מעל SMA150", "RVOL ≥ 1.2", "כיוון", "סגירה", "שינוי %",
        "SMA150", "RVOL", "ATR", "ATR %", "ADX", "+DI", "-DI", "CCI", "EMA20", "EMA50",
        "צבע נר", "מרובוזו (3 ימים)", "דפוס נר",
        "נפח ממוצע 10י", "הערות",
        "התנגדות קרובה", "מקור התנגדות קרובה", "תמיכה קרובה", "מקור תמיכה קרובה",
        *PLAN_HEADERS,
    ]
    ws.append(headers)

    rows = []
    for sym, d in data["tickers"].items():
        if d.get("bars"):
            d["prev"], d["last"] = d["bars"][-2][:4], d["bars"][-1][:4]
        d["RVOL"] = rvol(d)
        maru = marubozu(d)
        st, bd, bw, st_why = status(d)
        tr = trend(d)
        cd = candle(d, tr)
        res, sup = levels(d)
        sc, room = score(d, cd, res, d["RVOL"], maru)
        c, pc = d["last"][3], d["prev"][3]
        above = c > d["SMA150"]
        rvol_ok = d["RVOL"] >= RVOL_MIN

        notes = []
        if d["ATR"] / c < 0.005:
            notes.append("תנודתיות כמעט אפסית — מחיר 'קפוא'. לא לסחור טכנית")
            sc = 0
        if d["DIm"] > d["DIp"]:
            notes.append("-DI מעל +DI — הכיוון עדיין לא ללונג")
        if d["RVOL"] >= RVOL_MIN and d["last"][3] < d["last"][0]:
            notes.append("ווליום גבוה על נר אדום — מכירה")
        if d.get("ms_total") is None:
            notes.append(f"אין תעודת סקטור אמריקאית — שוק וסקטור ניטרלי ({MS_NEUTRAL} נק')")

        rows.append([
            sym.split(":")[1], STATUS[st], bd, bw, sc, news_cell(d),
            d.get("ms_total"), d.get("ms_etf") or "אין (ניטרלי)", ms_warning(d),
            *sr_cells(d, c, sup, res), *corr_cells(d, c),
            OK if above else BAD, OK if rvol_ok else BAD,
            ("▲ +DI" if d["DIp"] > d["DIm"] else "▼ -DI") + f" | ADX {d['ADX']:.0f}" + (" עולה" if d["ADX"] > d.get("ADX1", d["ADX"]) else " יורד"),
            c, (c / pc - 1) * 100, d["SMA150"], d["RVOL"],
            d["ATR"], d["ATR"] / c * 100, d["ADX"], d["DIp"], d["DIm"], d["CCI"],
            d["EMA20"], d["EMA50"], cd["color"],
            "—" if maru is None else ("היום" if maru == 0 else f"לפני {maru} ימים" if maru > 1 else "אתמול"),
            cd["tags"],
            d["vol10"], "; ".join([f"סטטוס: {st_why}"] + notes),
        ])
        # התנגדות / תמיכה קרובה: הרמה הצמודה הישנה (כולל גבוה/נמוך של 2 הנרות האחרונים) — לא יעד
        rows[-1] += [res[0][0] if res else None, res[0][1] if res else "", sup[0][0] if sup else None, sup[0][1] if sup else ""]
        tp = trade_plan(d, st)
        rows[-1] += [YES if tp["ok"] else f"{NO} — {tp['why']}", tp["target"], tp["stop"], tp["rr"],
                     tp["shares"], tp["pos"], tp["risk"], tp["profit"]]

    # קודם מה שאפשר לסחור בו (לפי ציון), אחר כך כל השאר לפי סטטוס וציון
    T = headers.index("אפשר לסחור")
    rows.sort(key=lambda r: (r[T] != YES, 0 if r[T] == YES else STATUS.index(r[1]), -r[4]))
    for r in rows:
        ws.append(r)

    # עיצוב
    hdr_fill = PatternFill("solid", fgColor="1F3864")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = hdr_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = "F2"
    H = {h: i for i, h in enumerate(headers)}

    fmt = {h: "+0.00;-0.00" for h in ("בולינגר יומי (σ)", "בולינגר שבועי (σ)", "שינוי %")}
    fmt.update({h: "0.00" for h in ("סגירה", "SMA150", "RVOL", "ATR", "EMA20", "EMA50", "קו 50%", "יעד", "סטופ", "התנגדות קרובה", "תמיכה קרובה")})
    fmt.update({h: "0.0" for h in ("ATR %", "ADX", "+DI", "-DI", )})
    fmt.update({"CCI": "0", "שוק וסקטור (0-100)": "0", "נפח ממוצע 10י": "#,##0", "יחס רווח/סיכון": "0.0", "מניות": "0",
                "פוזיציה $": "#,##0", "סיכון $": "#,##0", "רווח ביעד $": "#,##0"})
    fmt = {H[h] + 1: f for h, f in fmt.items()}
    green, red = PatternFill("solid", fgColor="C6EFCE"), PatternFill("solid", fgColor="FFC7CE")
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if cell.column in fmt:
                cell.number_format = fmt[cell.column]
        st_fill = PatternFill("solid", fgColor=STATUS_FILL[STATUS.index(row[H["סטטוס"]].value)])
        for h in ("טיקר", "סטטוס", "בולינגר יומי (σ)", "בולינגר שבועי (σ)"):
            row[H[h]].fill = st_fill
        row[H["טיקר"]].font = Font(bold=True)
        row[H["סטטוס"]].font = Font(bold=True)
        row[H["ציון כניסה"]].font = Font(bold=True, size=12)
        for h in ("מעל SMA150", "RVOL ≥ 1.2"):
            row[H[h]].fill = green if row[H[h]].value == OK else red
        row[H["כיוון"]].fill = green if "▲" in row[H["כיוון"]].value else red
        row[H["מרובוזו (3 ימים)"]].fill = green if row[H["מרובוזו (3 ימים)"]].value != "—" else PatternFill()
        v = row[H["צבע נר"]].value
        row[H["צבע נר"]].fill = green if v == "ירוק" else red if v == "אדום" else PatternFill()
        nv = row[H["חדשות"]].value or ""
        if nv.startswith(NEWS_RED):
            row[H["חדשות"]].fill = red
        elif nv.startswith(NEWS_YELLOW):
            row[H["חדשות"]].fill = PatternFill("solid", fgColor="FFEB9C")
        z = row[H["אזור"]].value
        row[H["אזור"]].fill = green if z == "דיסקאונט" else red if z == "פרמיום" else PatternFill()
        wk_fill = PatternFill("solid", fgColor="BDD7EE")
        for h in ("תמיכה 1", "תמיכה 2", "תמיכה 3", "התנגדות 1", "התנגדות 2", "התנגדות 3"):
            if WEEKLY in str(row[H[h]].value):
                row[H[h]].fill = wk_fill
                row[H[h]].font = Font(bold=True)
        can = row[H["אפשר לסחור"]].value == YES
        for h in PLAN_HEADERS:
            row[H[h]].fill = green if can else PatternFill("solid", fgColor="D9D9D9")
        row[H["אפשר לסחור"]].font = Font(bold=True)
        if row[H["אזהרת סקטור"]].value:
            row[H["אזהרת סקטור"]].fill = red
            row[H["אזהרת סקטור"]].font = Font(bold=True)
        for h in ("דפוס נר", "חדשות", "אזהרת סקטור", "הערות"):
            row[H[h]].alignment = Alignment(horizontal="right", vertical="center", wrap_text=True)

    last = ws.max_row
    ws.conditional_formatting.add(
        f"{get_column_letter(H['ציון כניסה'] + 1)}2:{get_column_letter(H['ציון כניסה'] + 1)}{last}",
        ColorScaleRule(start_type="num", start_value=0, start_color="F8696B",
                       mid_type="num", mid_value=50, mid_color="FFEB84",
                       end_type="num", end_value=100, end_color="63BE7B"))

    widths = {"טיקר": 8, "סטטוס": 16, "בולינגר יומי (σ)": 11, "בולינגר שבועי (σ)": 11, "ציון כניסה": 9,
              "חדשות": 45, "שוק וסקטור (0-100)": 10, "תעודת סקטור": 12, "אזהרת סקטור": 30, **{h: 22 for h in ("תמיכה 1", "תמיכה 2", "תמיכה 3", "התנגדות 1", "התנגדות 2", "התנגדות 3")}, "תחילת התיקון": 15, "שפל התיקון": 15, "כיוון": 16, "מרובוזו (3 ימים)": 12, "דפוס נר": 30, "הערות": 50, "אפשר לסחור": 30, "מקור התנגדות קרובה": 22, "מקור תמיכה קרובה": 22}
    widths = {H[h] + 1: w for h, w in widths.items()}
    for i in range(1, len(headers) + 1):
        ws.column_dimensions[get_column_letter(i)].width = widths.get(i, 10)

    # גיליון הסבר
    ex = wb.create_sheet("הסבר")
    ex.sheet_view.rightToLeft = True
    lines = [
        ("מקור", f"רשימת המעקב '{data.get('watchlist', 'הרשימה הירוקה')}', נתונים מ-{'Yahoo Finance (אינדיקטורים מחושבים)' if data.get('source') == 'yahoo' else 'טריידינגוויו'}, גרף יומי. נר אחרון: {data.get('bar_date', data['date'])}"),
        ("סטטוס", "✅ יש מקום: טובה בשבועי וביומי (בתוך רצועת בולינגר), +DI מעל -DI, ADX ≥ 20 | "
                   "🔵 כמעט שם: כמו ✅ אבל ADX מתחת ל-20 ועולה | "
                   "👁 מעקב: טובה בשבועי, מתוחה ביומי — להשאיר ברשימה הירוקה ולבדוק שוב מחר עד שתבשיל | "
                   "🔴 מתוחה בשבועי: מעל הרצועה העליונה השבועית | "
                   "⛔ לא לסחור: ווליום ממוצע מתחת ל-500,000 מניות ביום, מחיר קפוא, מגמת ירידה, או אין כיוון ללונג"),
        ("בולינגר (σ)", "מיקום המחיר ברצועת בולינגר (SMA20, ±2 סטיות תקן) ביומי ובשבועי: 0 = על הממוצע, "
                        "+2 = על הרצועה העליונה, מעל +2 = מתוחה"),
        ("ציון כניסה", "כיוון 25, נר 20, ווליום 15, CCI 10, מעל SMA150 10, שוק וסקטור 20. סה\"כ 100"),
        ("שוק וסקטור (0-100)", "ציון נפרד מ-market_sector.pine: שוק (SPY) 30, תעודת הסקטור 30 (מגמה 20 + ביצוע מול SPY ב-20 יום 10), "
                               "המניות המובילות בסקטור 25 (3 החזקות מתוך 8 לפי תשואת 63 יום: מגמה, מקום לעלות, מינוס על נר היפוך ליד השיא או גאפ חדשות שנסגר), "
                               "המניה מול הסקטור ב-20 יום 15. בציון הכניסה: 70+ = 20 נק', 50-69 = 12, 35-49 = 5, מתחת ל-35 = 0. "
                               f"בלי תעודת סקטור אמריקאית (מניה זרה) = {MS_NEUTRAL} נק' ניטרלי"),
        ("אזהרת סקטור", "⚠ כשתעודת הסקטור במגמת ירידה: סגירה יומית מתחת ל-SMA50 ו-SMA50 נמוך מלפני 10 ימים. אזהרה בלבד, הציון לא משתנה"),
        ("מעל SMA150", "סגירה מעל הממוצע הנע הפשוט של 150 ימים = ✅"),
        ("RVOL ≥ 1.2", "ווליום יום המסחר האחרון שנסגר חלקי ממוצע 10 הימים שלפניו (בלי היום עצמו), מחושב מהנרות. "
                       "1.2 ומעלה = ✅. בלי פרה/אפטר-מרקט"),
        ("כיוון", "+DI מול -DI, ערך ADX(14), והאם ADX עלה מאתמול. ADX סביב 20 ומעלה עם +DI למעלה = כיוון לונג"),
        ("CCI", "CCI(20) יומי. מחפשים יציאה מתיקון: CCI עולה, חוצה למעלה את -100 או את 0"),
        ("מרובוזו", "נר ירוק עם גוף ≥ 85% מהטווח וגוף ≥ 0.5 ATR, באחד מ-3 ימי המסחר האחרונים"),
        ("פטיש / איש תלוי", "צל תחתון ≥ 2× גוף, צל עליון ≤ 30% מהטווח. במגמה עולה = איש תלוי, אחרת = פטיש"),
        ("נר 2/3", "נר ירוק שגופו ≥ 2/3 מטווח הנר, אחרי נר אדום"),
        ("תמיכה/התנגדות 1-3", "בדיוק האינדיקטור Pivot Points Standard של טריידינגוויו בהגדרות ברירת המחדל: Type = Traditional, "
                              "Pivots Timeframe = Auto (בגרף יומי = חודשי). הרמות של החודש הנוכחי מחושבות מהשיא, השפל והסגירה של החודש הקודם: "
                              "P = (H+L+C)/3, R1 = 2P−L, S1 = 2P−H, R2 = P+(H−L), S2 = P−(H−L), R3 = 2P+(H−2L), S3 = 2P−(2H−L), "
                              "R4 = 3P+(H−3L), S4 = 3P−(3H−L), R5 = 4P+(H−4L), S5 = 4P−(4H−L). "
                              "בגיליון: 3 הרמות הקרובות מתחת לסגירה ו-3 מעליה, לפי הסדר. "
                              "★ שבועי (רקע כחול) = אותו אינדיקטור עם Pivots Timeframe = 1W נותן רמה במרחק עד 0.25 ATR (בסוגריים: איזו רמה שבועית)"),
        ("תיקון ודיסקאונט", "תחילת התיקון = השיא הגבוה ב-3 החודשים האחרונים. שפל התיקון = הנמוך ביותר מאז. "
                            "קו 50% = אמצע הטווח. סגירה מתחת לקו = דיסקאונט (ירוק), מעליו = פרמיום (אדום). "
                            "זה קירוב אוטומטי: אם התיקון האמיתי התחיל לפני יותר מ-3 חודשים, צריך לבדוק בגרף"),
        ("התנגדות / תמיכה קרובה", "הרמה הצמודה ביותר למחיר מכל המקורות (כולל גבוה/נמוך של 2 הנרות האחרונים, EMA20/50, Pivot חודשי). "
                                    "זו לא רמת יעד — רק מה שיושב קרוב למחיר"),
        ("תוכנית מסחר", f"תיק ${ACCOUNT:,}, סיכון {RISK_PCT:.0%} לטרייד (${ACCOUNT * RISK_PCT:.0f}), פוזיציה עד ${ACCOUNT / MAX_TRADES:,.0f}. "
                        "יעד = הרמה הרחוקה ביותר מעל המחיר מתוך: Pivot חודשי (P, R1, R2), שיא חודש, שיא 3 חודשים, EMA20/50. "
                        f"סטופ = הרמה הראשונה מאותן רמות שנמצאת לפחות {STOP_MIN_ATR:g} ATR מתחת למחיר. "
                        f"'אפשר לסחור' = סטטוס ✅/🔵, הרמה הראשונה מעל המחיר רחוקה לפחות {MIN_ROOM_ATR:g} ATR, יחס רווח/סיכון {MIN_RR:g} ומעלה. "
                        "מניות = הקטן מבין: סיכון חלקי מרחק הסטופ, ותקרת הפוזיציה חלקי המחיר. "
                        "המחיר הוא סגירת הנר האחרון — הכניסה בפועל תהיה שונה"),
        ("שים לב", "הציון הוא כלי מיון, לא המלצת השקעה"),
    ]
    for k, v in lines:
        ex.append([k, v])
    ex.column_dimensions["A"].width = 18
    ex.column_dimensions["B"].width = 110
    for row in ex.iter_rows():
        row[0].font = Font(bold=True)
        row[1].alignment = Alignment(wrap_text=True, horizontal="right")

    wb.save(out)
    write_csv(headers, rows, out.rsplit(".", 1)[0] + ".csv")
    return rows


def write_csv(headers, rows, path):
    """CSV להעלאה ל-Google Drive (מומר אוטומטית ל-Google Sheet)."""
    def fmt(v):
        if isinstance(v, float):
            return round(v, 2)
        return "" if v is None else v

    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        for r in rows:
            w.writerow([fmt(v) for v in r])


if __name__ == "__main__":
    src, dst = sys.argv[1], sys.argv[2]
    with open(src, encoding="utf-8") as f:
        rows = build(json.load(f), dst)
    for r in rows:
        f = lambda v: "  —  " if v is None else f"{v:+5.2f}"
        print(f"{r[0]:6} {r[1]:16} יומי {f(r[2])} שבועי {f(r[3])} ציון {r[4]:3} | {r[-13]}")
