# -*- coding: utf-8 -*-
# step4_levels.py — DayScan20 שלב 4 (אפשרות א: us-stock-analysis / web search)
# מקבל את רמות ה-us-analysis ל-TOP 10 LONG+SHORT, ממזג ל-_top10 בשביל הציור,
# ומייצר dayscan_pivot_table2.html + dayscan_pivot_notes.html.
import json, sys
from datetime import datetime
sys.stdout.reconfigure(encoding='utf-8')

DATE = "2026-06-15"

# רמות מ-20 סוכני us-stock-analysis (חיפוש רשת, מקורות ~12-15.06.2026)
LEVELS = [
 # ── LONG ──
 {"symbol":"FR","price":63.57,"w52_high":64.66,"w52_low":47.36,"r_upper":64.66,"r_near":64.66,"s_near":61.80,"s_strong":57.96,"s_main":47.36,"entry_long_agg":63.50,"entry_long_con":61.90,"short_opp":64.50,"short_target":61.90,"note":"StockAnalysis/CNBC 06-12: px 63.57, 52W 47.36-64.66, 50DMA 61.80, 200DMA 57.96; near 52W high"},
 {"symbol":"NVRI","price":21.35,"w52_high":21.71,"w52_low":7.70,"r_upper":21.71,"r_near":21.42,"s_near":20.06,"s_strong":19.47,"s_main":18.70,"entry_long_agg":21.10,"entry_long_con":20.10,"short_opp":21.40,"short_target":20.10,"note":"StockAnalysis/MEXC 06-12: px 21.35 near 52W-hi 21.71; vol resist 21.22-21.42, support 20.06, pivot 19.47"},
 {"symbol":"SAN","price":12.87,"w52_high":13.24,"w52_low":7.83,"r_upper":13.24,"r_near":13.24,"s_near":12.49,"s_strong":11.57,"s_main":9.80,"entry_long_agg":12.87,"entry_long_con":12.50,"short_opp":13.20,"short_target":12.50,"note":"stockanalysis.com 06-12 close 12.87; 52W 7.83-13.24; vol support 11.57/res 12.49; strong supp ~9.80"},
 {"symbol":"UDR","price":39.40,"w52_high":41.96,"w52_low":32.94,"r_upper":41.60,"r_near":40.90,"s_near":38.40,"s_strong":36.41,"s_main":33.00,"entry_long_agg":39.40,"entry_long_con":38.40,"short_opp":40.90,"short_target":38.40,"note":"StockAnalysis/Yahoo/Barchart 06-12: px 39.40, 52W 32.94-41.96; recent swing low 36.41; avg tgt 40.93"},
 {"symbol":"AM","price":21.67,"w52_high":23.83,"w52_low":16.77,"r_upper":23.83,"r_near":21.92,"s_near":21.36,"s_strong":21.04,"s_main":16.77,"entry_long_agg":21.67,"entry_long_con":21.40,"short_opp":21.92,"short_target":21.36,"note":"Barchart 06-12: px 21.67, 52W 16.77-23.83; R 21.92/22.16, S 21.36/21.04/20.80"},
 {"symbol":"LTH","price":34.31,"w52_high":35.33,"w52_low":24.14,"r_upper":35.33,"r_near":34.99,"s_near":32.55,"s_strong":30.50,"s_main":28.50,"entry_long_agg":34.10,"entry_long_con":32.75,"short_opp":34.99,"short_target":32.55,"note":"StockAnalysis 06-12: px 34.31, 52W 24.14-35.33; near 52W high; supports ~32.5/28.5"},
 {"symbol":"NSC","price":313.91,"w52_high":326.00,"w52_low":247.85,"r_upper":326.00,"r_near":316.00,"s_near":309.88,"s_strong":307.46,"s_main":247.85,"entry_long_agg":313.91,"entry_long_con":310.00,"short_opp":316.00,"short_target":309.88,"note":"StockAnalysis/Barchart 06-12: px 313.91, 52W 247.85-326.00; support zone 307.46-309.88, res near 326"},
 {"symbol":"MOD","price":274.50,"w52_high":323.25,"w52_low":86.43,"r_upper":323.25,"r_near":284.85,"s_near":260.05,"s_strong":243.67,"s_main":86.43,"entry_long_agg":274.50,"entry_long_con":260.05,"short_opp":284.85,"short_target":260.05,"note":"movingaverages/stockanalysis pivots: R3 284.85, pivot 260.05, S2 243.67; 52W 86.43-323.25"},
 {"symbol":"BRX","price":32.58,"w52_high":32.80,"w52_low":24.66,"r_upper":32.80,"r_near":33.00,"s_near":31.00,"s_strong":30.29,"s_main":25.00,"entry_long_agg":32.45,"entry_long_con":31.10,"short_opp":33.00,"short_target":31.00,"note":"stockanalysis/barchart 06-15: px 32.58 near 52W-hi 32.80; RSI 73.7 overbought; MAs 20d 30.79/50d 30.29/200d 28.11"},
 {"symbol":"PSO","price":15.41,"w52_high":15.64,"w52_low":12.02,"r_upper":15.64,"r_near":15.50,"s_near":15.24,"s_strong":15.07,"s_main":12.02,"entry_long_agg":15.41,"entry_long_con":15.24,"short_opp":15.50,"short_target":15.24,"note":"Barchart/StockAnalysis 06-15: px 15.41, 52W 12.02-15.64; R 15.50/15.64, S 15.24/15.07; near 52W high"},
 # ── SHORT ──
 {"symbol":"B","price":40.20,"w52_high":54.69,"w52_low":20.35,"r_upper":53.00,"r_near":43.56,"s_near":39.36,"s_strong":37.40,"s_main":20.35,"entry_long_agg":40.00,"entry_long_con":39.40,"short_opp":43.40,"short_target":39.50,"note":"StockAnalysis/Barchart 06-15: px 40.20, 52W 20.35-54.69; res 43.56/45.99/53.00, sup 39.36/37.40"},
 {"symbol":"TLK","price":15.86,"w52_high":23.52,"w52_low":13.65,"r_upper":23.00,"r_near":17.20,"s_near":13.65,"s_strong":13.00,"s_main":12.50,"entry_long_agg":15.86,"entry_long_con":13.90,"short_opp":17.20,"short_target":14.00,"note":"stockanalysis/CNBC 06-12: px ~15.86, 52W 13.65-23.52; near 52W low, 50/200DMA ~17-19.5 overhead"},
 {"symbol":"KRMN","price":47.83,"w52_high":118.38,"w52_low":43.49,"r_upper":67.52,"r_near":52.34,"s_near":46.16,"s_strong":43.49,"s_main":43.49,"entry_long_agg":47.80,"entry_long_con":46.16,"short_opp":52.34,"short_target":43.49,"note":"StockAnalysis/WalletInvestor 06-12: px 47.83, 52W 43.49-118.38; pivots R1 52.34, S2 46.16; res 53.65/67.52"},
 {"symbol":"CAE","price":25.30,"w52_high":34.24,"w52_low":22.76,"r_upper":34.24,"r_near":26.15,"s_near":23.71,"s_strong":22.76,"s_main":22.76,"entry_long_agg":25.30,"entry_long_con":23.71,"short_opp":26.15,"short_target":23.71,"note":"StockAnalysis/TradingView 06-12: px 25.30, 52W H 34.24 (ATH Jan16), L 22.76; pivot R 26.15, S 23.71"},
 {"symbol":"BAM","price":47.13,"w52_high":64.10,"w52_low":42.20,"r_upper":61.50,"r_near":48.00,"s_near":45.50,"s_strong":43.50,"s_main":42.20,"entry_long_agg":47.00,"entry_long_con":45.50,"short_opp":48.00,"short_target":45.50,"note":"StockAnalysis/Investing 06-15: px 47.13, 50DMA 47.77, 200DMA 50.06, Strong Sell, below all MAs, near 52W low 42.20"},
 {"symbol":"SE","price":82.94,"w52_high":199.30,"w52_low":77.05,"r_upper":199.30,"r_near":85.66,"s_near":80.00,"s_strong":78.00,"s_main":77.05,"entry_long_agg":82.94,"entry_long_con":80.00,"short_opp":85.66,"short_target":80.00,"note":"StockAnalysis close 82.94 06-12; 52W 77.05-199.30; pivots R1~85.66 S~78-80 base near 52W low"},
 {"symbol":"EA","price":203.27,"w52_high":204.89,"w52_low":146.97,"r_upper":204.89,"r_near":204.40,"s_near":196.83,"s_strong":190.75,"s_main":146.97,"entry_long_agg":203.27,"entry_long_con":197.00,"short_opp":204.40,"short_target":196.83,"note":"StockAnalysis/ChartMill 06-13: 52W 146.97-204.89; resist 204.00-204.80, support 196.83-202.48, 52W avg 190.75"},
 {"symbol":"AMCR","price":40.60,"w52_high":50.94,"w52_low":36.25,"r_upper":50.00,"r_near":42.50,"s_near":39.50,"s_strong":38.00,"s_main":36.25,"entry_long_agg":40.30,"entry_long_con":39.50,"short_opp":42.50,"short_target":39.50,"note":"stockanalysis/investing 06-15: px 40.60, 52W 36.25-50.94; reverse-split/Berry merger explains ~$40 vs old ~$10"},
 {"symbol":"FMS","price":23.02,"w52_high":29.07,"w52_low":20.02,"r_upper":29.07,"r_near":24.71,"s_near":22.03,"s_strong":21.00,"s_main":20.02,"entry_long_agg":23.00,"entry_long_con":22.10,"short_opp":24.60,"short_target":22.10,"note":"StockAnalysis 06-12 close 23.02; 52W 20.02-29.07; YTD high 24.71 resist; accum-vol support ~22.03"},
 {"symbol":"BJ","price":91.04,"w52_high":115.43,"w52_low":83.65,"r_upper":115.43,"r_near":97.08,"s_near":86.22,"s_strong":82.46,"s_main":83.65,"entry_long_agg":91.04,"entry_long_con":86.22,"short_opp":97.08,"short_target":86.22,"note":"stockanalysis/stockinvest 06-12: px 91.04, 52W 83.65-115.43; res 97.08/98.41/102.18, sup 86.22/82.46; below 200DMA"},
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
