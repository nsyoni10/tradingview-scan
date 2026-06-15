# -*- coding: utf-8 -*-
# step4_levels.py — DayScan20 שלב 4 (אפשרות א: us-stock-analysis / web search)
# מקבל את רמות ה-us-analysis ל-TOP 10 LONG+SHORT, ממזג ל-_top10 בשביל הציור,
# ומייצר dayscan_pivot_table2.html + dayscan_pivot_notes.html.
import json, sys
from datetime import datetime
sys.stdout.reconfigure(encoding='utf-8')

DATE = "2026-06-16"

# רמות מ-20 סוכני us-stock-analysis (חיפוש רשת, מקורות 15-16.06.2026)
LEVELS = [
 # ── LONG ──
 {"symbol":"WULF","price":28.11,"w52_high":28.40,"w52_low":3.40,"r_upper":28.40,"r_near":29.90,"s_near":26.74,"s_strong":24.20,"s_main":20.95,"entry_long_agg":28.11,"entry_long_con":26.74,"short_opp":29.90,"short_target":26.74,"note":"StockAnalysis 06-15: px 28.11 near 52W-hi 28.40; 52W 3.40-28.40; sup 26.74/24.20/20.95"},
 {"symbol":"HIMS","price":29.45,"w52_high":70.43,"w52_low":13.74,"r_upper":70.43,"r_near":31.50,"s_near":27.43,"s_strong":25.03,"s_main":14.64,"entry_long_agg":29.40,"entry_long_con":27.60,"short_opp":31.50,"short_target":27.43,"note":"StockAnalysis/Investtech 06-15: px 29.45, 52W 13.74-70.43; res 29.15/31.5, sup 27.43/25.03/14.64"},
 {"symbol":"BTQ","price":5.41,"w52_high":16.00,"w52_low":2.09,"r_upper":16.00,"r_near":5.87,"s_near":4.40,"s_strong":4.16,"s_main":2.09,"entry_long_agg":5.41,"entry_long_con":4.45,"short_opp":5.85,"short_target":4.45,"note":"StockAnalysis/Barchart 06-15: BTQ Technologies $5.41 (+30%), 52W 2.09-16.00, day 4.40-5.87"},
 {"symbol":"HQ","price":17.25,"w52_high":17.54,"w52_low":8.29,"r_upper":17.54,"r_near":16.70,"s_near":15.53,"s_strong":13.50,"s_main":9.75,"entry_long_agg":17.10,"entry_long_con":15.60,"short_opp":17.50,"short_target":15.55,"note":"Horizon Quantum (HQ); StockAnalysis 06-15 17.25, breakout to new 52W high 17.54; base 9.75-12.65"},
 {"symbol":"WDC","price":649.38,"w52_high":658.80,"w52_low":56.26,"r_upper":658.80,"r_near":655.00,"s_near":628.74,"s_strong":612.00,"s_main":56.26,"entry_long_agg":649.38,"entry_long_con":629.00,"short_opp":655.00,"short_target":629.00,"note":"Western Digital; StockAnalysis/Barchart 06-15: ~649-650, 52W 56.26-658.80; near ATH (JPM/MS $650 tgt)"},
 {"symbol":"MRVL","price":309.60,"w52_high":324.20,"w52_low":61.44,"r_upper":324.20,"r_near":315.00,"s_near":300.00,"s_strong":279.70,"s_main":61.44,"entry_long_agg":309.60,"entry_long_con":300.00,"short_opp":315.00,"short_target":300.00,"note":"Marvell; StockAnalysis/Google 06-15: $309.6 (+10.7% AI hype), prev close 279.70; 52W 61.44-324.20"},
 {"symbol":"TEM","price":51.64,"w52_high":104.32,"w52_low":41.73,"r_upper":64.76,"r_near":54.26,"s_near":49.78,"s_strong":44.82,"s_main":41.73,"entry_long_agg":51.50,"entry_long_con":49.80,"short_opp":54.10,"short_target":49.90,"note":"Tempus AI; StockAnalysis 06-15: px 51.64, 52W 41.73-104.32; res 54.26/200DMA 64.76, sup 47-49.78/44.82"},
 {"symbol":"MARA","price":14.78,"w52_high":23.45,"w52_low":6.66,"r_upper":22.50,"r_near":15.80,"s_near":14.00,"s_strong":12.50,"s_main":6.66,"entry_long_agg":14.70,"entry_long_con":14.05,"short_opp":15.75,"short_target":14.10,"note":"MARA Holdings; StockAnalysis/CNN 06-15: px 14.78, 52W 6.66-23.45; levels from range structure"},
 {"symbol":"KLAR","price":17.40,"w52_high":57.20,"w52_low":12.06,"r_upper":24.00,"r_near":19.00,"s_near":16.00,"s_strong":14.50,"s_main":12.06,"entry_long_agg":17.40,"entry_long_con":16.10,"short_opp":18.90,"short_target":16.20,"note":"Klarna; StockAnalysis 06-15: px 17.40, 52W 12.06-57.20; post-decline bounce structure"},
 {"symbol":"MDT","price":80.24,"w52_high":106.33,"w52_low":73.31,"r_upper":106.33,"r_near":82.35,"s_near":78.59,"s_strong":77.91,"s_main":73.31,"entry_long_agg":80.24,"entry_long_con":78.59,"short_opp":82.35,"short_target":78.59,"note":"Medtronic; StockAnalysis/Barchart/Yahoo 06-16: px 80.24, 52W 73.31-106.33; pivots R3 82.35, S2 78.59"},
 # ── SHORT ──
 {"symbol":"FISV","price":47.93,"w52_high":177.36,"w52_low":47.86,"r_upper":177.36,"r_near":53.78,"s_near":47.86,"s_strong":45.00,"s_main":40.00,"entry_long_agg":47.93,"entry_long_con":47.86,"short_opp":53.78,"short_target":45.00,"note":"Fiserv; StockAnalysis 06-15: px 47.93 (-10.9%), NEW 52W low 47.86; downtrend, 52W high 177.36"},
 {"symbol":"VNDA","price":5.71,"w52_high":9.94,"w52_low":4.14,"r_upper":9.50,"r_near":6.14,"s_near":5.30,"s_strong":4.80,"s_main":4.14,"entry_long_agg":5.70,"entry_long_con":5.30,"short_opp":6.10,"short_target":5.30,"note":"Vanda Pharma; StockAnalysis/Yahoo 06-15: px 5.71, 52W 4.14-9.94; levels from range structure"},
 {"symbol":"TTD","price":18.93,"w52_high":91.45,"w52_low":18.31,"r_upper":89.76,"r_near":19.43,"s_near":18.31,"s_strong":17.50,"s_main":18.31,"entry_long_agg":18.95,"entry_long_con":18.40,"short_opp":19.43,"short_target":18.31,"note":"The Trade Desk; StockAnalysis 06-15: px 18.93 at 52W low 18.31; 52W high 91.45; below 200DMA"},
 {"symbol":"BABA","price":112.34,"w52_high":192.67,"w52_low":103.71,"r_upper":185.00,"r_near":120.00,"s_near":108.00,"s_strong":103.71,"s_main":103.71,"entry_long_agg":112.00,"entry_long_con":108.00,"short_opp":119.50,"short_target":108.00,"note":"Alibaba; StockAnalysis/Yahoo 06-15: px 112.34, 52W 103.71-192.67; resist ~120, support 108/103.71"},
 {"symbol":"VG","price":11.83,"w52_high":19.50,"w52_low":5.72,"r_upper":18.50,"r_near":12.74,"s_near":11.46,"s_strong":10.50,"s_main":6.20,"entry_long_agg":11.83,"entry_long_con":11.46,"short_opp":12.74,"short_target":11.46,"note":"Venture Global; StockAnalysis 06-15: px 11.83, 52W 5.72-19.50; near R 12.74 / vol support 11.46"},
 {"symbol":"FOXA","price":55.03,"w52_high":76.39,"w52_low":53.03,"r_upper":76.39,"r_near":57.50,"s_near":54.00,"s_strong":53.03,"s_main":53.03,"entry_long_agg":55.03,"entry_long_con":54.00,"short_opp":57.50,"short_target":54.00,"note":"Fox Corp; Barchart/StockAnalysis 06-16: px 55.03 just above 52W low 53.03; 52W high 76.39"},
 {"symbol":"CRM","price":164.70,"w52_high":276.80,"w52_low":161.40,"r_upper":270.00,"r_near":172.00,"s_near":161.40,"s_strong":155.00,"s_main":150.00,"entry_long_agg":164.50,"entry_long_con":161.80,"short_opp":171.50,"short_target":161.80,"note":"Salesforce; StockAnalysis/Investing 06-16: px 164.70 at 52W low 161.40; 52W high 276.80; thin support"},
 {"symbol":"NOK","price":14.78,"w52_high":17.45,"w52_low":4.00,"r_upper":17.45,"r_near":15.50,"s_near":14.10,"s_strong":13.00,"s_main":4.00,"entry_long_agg":14.78,"entry_long_con":14.10,"short_opp":15.50,"short_target":14.10,"note":"Nokia; StockAnalysis 06-15: px 14.78, 52W 4.00-17.45; res 15.50/17.45, sup 14.10/13.00"},
 {"symbol":"TLT","price":85.71,"w52_high":92.19,"w52_low":82.77,"r_upper":92.19,"r_near":87.50,"s_near":84.00,"s_strong":82.77,"s_main":82.77,"entry_long_agg":85.71,"entry_long_con":84.10,"short_opp":87.40,"short_target":84.20,"note":"TLT ETF; StockAnalysis 06-16: px 85.71, 52W 82.77-92.19; $84 key support, 92.19 upper resist"},
 {"symbol":"ROKU","price":142.15,"w52_high":148.88,"w52_low":77.64,"r_upper":148.88,"r_near":148.50,"s_near":136.00,"s_strong":126.00,"s_main":116.56,"entry_long_agg":142.00,"entry_long_con":136.50,"short_opp":148.00,"short_target":136.50,"note":"Roku; StockAnalysis 06-16: px 142.15, 52W 77.64-148.88; res 148/155, sup 135-137/126/116.5"},
]

LEVEL_KEYS = ["w52_high","w52_low","r_upper","r_near","s_near","s_strong","s_main",
              "entry_long_agg","entry_long_con","short_opp","short_target","note"]
by_sym = {d["symbol"]: d for d in LEVELS}

# save raw
with open("_us_levels.json","w",encoding="utf-8") as f:
    json.dump(LEVELS, f, indent=2)
print("Saved _us_levels.json (%d tickers)" % len(LEVELS))

# ── merge levels into _top10_long / _top10_short (this is the glue for the chart drawer) ──
def merge(path):
    data = json.load(open(path))
    merged = 0
    for t in data:
        lv = by_sym.get(t["symbol"])
        if lv:
            for k in LEVEL_KEYS:
                t[k] = lv[k]
            merged += 1
    json.dump(data, open(path,"w"), indent=2)
    print(f"  {path}: merged levels into {merged}/{len(data)}")
    return data

print("Merging levels into _top10 files:")
top_long  = merge("_top10_long.json")
top_short = merge("_top10_short.json")

# ── Table 2 HTML ──
def fmt(v):
    if v is None: return "—"
    if isinstance(v,(int,float)):
        return f"{v:.7f}" if abs(v) < 0.01 else f"{v:.2f}"
    return str(v)

COLS = [("symbol","Symbol"),("price","Price"),("w52_high","52W H"),("w52_low","52W L"),
        ("r_upper","Res Upper"),("r_near","Res Near"),("s_near","Sup Near"),
        ("s_strong","Sup Strong"),("s_main","Sup Main"),("entry_long_agg","Entry Agg"),
        ("entry_long_con","Entry Cons"),("short_opp","Short Opp"),("short_target","Short Tgt")]
COLOR = {"w52_high":"#89b4fa","w52_low":"#89b4fa","r_upper":"#89b4fa","r_near":"#a6e3a1",
         "s_near":"#f38ba8","s_strong":"#f38ba8","s_main":"#f38ba8","entry_long_agg":"#a6e3a1",
         "entry_long_con":"#a6e3a1","short_opp":"#fab387","short_target":"#fab387"}

def rows(syms):
    out = ""
    for sym in syms:
        d = by_sym.get(sym, {})
        cells = ""
        for key,_ in COLS:
            if key == "symbol":
                cells += f"<td><b>{sym}</b></td>"
            else:
                c = COLOR.get(key,"#cdd6f4")
                cells += f"<td style='color:{c}'>{fmt(d.get(key))}</td>"
        out += f"<tr>{cells}</tr>"
    return out

long_syms  = [t["symbol"] for t in top_long]
short_syms = [t["symbol"] for t in top_short]
thead = "".join(f"<th>{h}</th>" for _,h in COLS)

table2 = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<title>DayScan20 — Table 2 (TOP 10) {DATE}</title><style>
body{{background:#0f0f17;color:#cdd6f4;padding:20px;font-family:'Segoe UI',sans-serif}}
h1{{color:#cba6f7;margin-bottom:2px}} h2{{color:#89b4fa;margin:18px 0 4px}}
.sub{{color:#a6adc8;font-size:13px;margin-bottom:8px}}
table{{border-collapse:collapse;width:100%;font-size:12px;white-space:nowrap}}
th{{background:#1e1e2e;color:#cdd6f4;padding:6px 8px;text-align:right;position:sticky;top:0;border-bottom:1px solid #313244}}
td{{padding:5px 8px;border-bottom:1px solid #21262d;text-align:right}}
tbody tr:hover td{{background:#1e1e2e}}
.legend{{font-size:12px;color:#a6adc8;margin:6px 0 14px}}
</style></head><body>
<h1>🎯 DayScan20 — TOP 10 Levels (Table 2)</h1>
<div class="sub">{DATE} &nbsp;|&nbsp; מקור: us-stock-analysis (web search) &nbsp;|&nbsp; 10 LONG · 10 SHORT</div>
<p class="legend"><span style="color:#89b4fa">■</span> כחול = התנגדות/52W &nbsp;
<span style="color:#f38ba8">■</span> אדום = תמיכה &nbsp;
<span style="color:#a6e3a1">■</span> ירוק = כניסה/יעד &nbsp;
<span style="color:#fab387">■</span> כתום = רמות שורט</p>
<h2>🟢 TOP 10 LONG — CoffeeL</h2>
<table><thead><tr>{thead}</tr></thead><tbody>{rows(long_syms)}</tbody></table>
<h2>🔴 TOP 10 SHORT — CoffeeS</h2>
<table><thead><tr>{thead}</tr></thead><tbody>{rows(short_syms)}</tbody></table>
</body></html>"""
with open("dayscan_pivot_table2.html","w",encoding="utf-8") as f:
    f.write(table2)
print("Saved dayscan_pivot_table2.html")

# ── Notes HTML (TAG) ──
def note_rows(syms, side):
    out = ""
    for sym in syms:
        d = by_sym.get(sym, {})
        out += f"""<tr><td><b>{sym}</b></td><td>{side}</td><td>${fmt(d.get('price'))}</td>
<td style="text-align:right;white-space:normal">{d.get('note','—')}</td></tr>"""
    return out

notes = f"""<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8">
<meta name="dayscan_tag" content="dayscan_pivot_run">
<title>תוצאת הרצה — {DATE}</title><style>
body{{background:#0f0f17;color:#cdd6f4;padding:20px;font-family:'Segoe UI',Arial,sans-serif;font-size:13px}}
h1{{color:#cba6f7}} table{{border-collapse:collapse;width:100%;font-size:12px}}
th{{background:#1e1e2e;color:#cdd6f4;padding:6px 8px;text-align:right;border-bottom:1px solid #313244}}
td{{padding:6px 8px;border-bottom:1px solid #21262d;text-align:right;vertical-align:top}}
</style></head><body>
<h1>תוצאת הרצה — {DATE}</h1>
<p style="color:#a6adc8">TAG: dayscan_pivot_run &nbsp;|&nbsp; us-stock-analysis raw notes</p>
<table><thead><tr><th>Symbol</th><th>Side</th><th>Price</th><th>Note (מקור + רמות)</th></tr></thead>
<tbody>{note_rows(long_syms,'LONG')}{note_rows(short_syms,'SHORT')}</tbody></table>
</body></html>"""
with open("dayscan_pivot_notes.html","w",encoding="utf-8") as f:
    f.write(notes)
print("Saved dayscan_pivot_notes.html")
print("Done.")
