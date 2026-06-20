import json, sys, requests, warnings
from datetime import datetime
warnings.filterwarnings("ignore")
sys.stdout.reconfigure(encoding='utf-8')

# Coffee — סריקת בוקר. אובייקטיבי: מדדי שוק/חוזים מ-Yahoo, מניות מ-tv_score (_top10).
# אפס hardcode, אפס morning-note מומצא. כל מספר נמשך מ-API.

now = datetime.now().strftime("%Y-%m-%d %H:%M")
H = {"User-Agent": "Mozilla/5.0"}

def fetch(sym):
    try:
        u = "https://query1.finance.yahoo.com/v8/finance/chart/"+sym+"?interval=1d&range=5d"
        m = requests.get(u, headers=H, verify=False, timeout=15).json()["chart"]["result"][0]["meta"]
        p = m.get("regularMarketPrice") or m.get("previousClose", 0)
        c = m.get("chartPreviousClose") or m.get("regularMarketPreviousClose") or m.get("previousClose", p)
        if not p or p == 0: return {"p": 0, "chg": 0, "ok": False}
        chg = round((p - c) / c * 100, 2) if c and c != 0 else 0
        return {"p": round(p, 2), "chg": chg, "ok": True}
    except:
        return {"p": 0, "chg": 0, "ok": False}

def pct_color(v, inv=False):
    if inv: return "#ff4444" if v >= 0 else "#00cc66"
    return "#00cc66" if v >= 0 else "#ff4444"

def ic(v, inv=False):
    if inv: return "✅" if v < 18 else ("⚠️" if v < 25 else "❌")
    return "✅" if v >= 0.3 else ("⚠️" if v >= -0.3 else "❌")

# ── מדדי שוק (טרי, מ-Yahoo) ──
print("מביא נתוני שוק...")
sp = fetch("^GSPC"); qq = fetch("QQQ"); vx = fetch("^VIX"); ol = fetch("CL=F")
gold = fetch("GC=F"); bond = fetch("^TNX")
es = fetch("ES=F"); nq = fetch("NQ=F"); ym = fetch("YM=F"); rty = fetch("RTY=F")
print(f"S&P:{sp['p']} | QQQ:{qq['p']} | VIX:{vx['p']} | נפט:{ol['p']} | זהב:{gold['p']} | אגח:{bond['p']}%")
print(f"ES:{es['p']}({es['chg']:+.2f}%) | NQ:{nq['p']}({nq['chg']:+.2f}%) | YM:{ym['p']}({ym['chg']:+.2f}%) | RTY:{rty['p']}({rty['chg']:+.2f}%)")

# ── מניות: מ-tv_score האובייקטיבי (_top10), לא מ-_trading_analysis הישן ──
def load(path):
    try:
        with open(path) as f: return json.load(f)
    except: return []
long_data = load('C:/Users/nsyon/SCAN/_top10_long.json')
short_data = load('C:/Users/nsyon/SCAN/_top10_short.json')

field_he = {'symbol': 'טיקר', 'bull5': 'ציון', 'price': 'מחיר', 'analyst': 'אנליסטים',
            'w52_high': '52ש גבוה', 'w52_low': '52ש נמוך',
            'm_high': 'חודשי גבוה', 'm_low': 'חודשי נמוך',
            'w_high': 'שבועי גבוה', 'w_low': 'שבועי נמוך'}
COLS = ['symbol', 'bull5', 'price', 'analyst', 'w52_high', 'w52_low', 'm_high', 'm_low', 'w_high', 'w_low']

def score_color(s):
    if s is None: return '#888'
    if s >= 3: return '#00ff88'
    if s >= 1: return '#00cc66'
    if s > -1: return '#ffcc00'
    if s > -3: return '#ff6666'
    return '#ff4444'

def build_table(data, title, color):
    if not data:
        return f'<div class="C"><div class="ST">{title}</div><div style="color:#666">אין נתונים</div></div>'
    headers = ''.join(f'<th>{field_he.get(f, f)}</th>' for f in COLS)
    rows = ''
    for r in data:
        cells = ''
        for f in COLS:
            val = r.get(f, '')
            if f == 'symbol':
                cells += f'<td dir="ltr" style="font-weight:bold;color:{color}">{val}</td>'
            elif f == 'bull5':
                sv = f'{val:+.2f}' if isinstance(val, (int, float)) else val
                cells += f'<td dir="ltr" style="font-weight:bold;color:{score_color(val)};text-align:center">{sv}</td>'
            elif f == 'price':
                cells += f'<td dir="ltr">${val}</td>'
            elif f == 'analyst':
                ac = {'Strong Buy': '#00ff88', 'Buy': '#00cc66', 'Hold': '#ffcc00',
                      'Sell': '#ff6666', 'Strong Sell': '#ff4444'}.get(val, '#888')
                cells += f'<td dir="ltr" style="color:{ac};font-weight:bold;text-align:center">{val}</td>'
            else:
                v = f'${val}' if isinstance(val, (int, float)) else val
                cells += f'<td dir="ltr">{v}</td>'
        rows += f'<tr>{cells}</tr>\n'
    return f'''
    <div class="C">
      <div class="ST">{title}</div>
      <div class="table-wrap">
        <table><thead><tr>{headers}</tr></thead><tbody>{rows}</tbody></table>
      </div>
    </div>'''

# ── חוזים עתידיים ──
FUTURES = [
    ("ES=F", es, "S&P 500 עתידי", "כיוון כללי — פתיחת שוק"),
    ("NQ=F", nq, 'נאסד"ק עתידי', "כיוון מניות הטכנולוגיה"),
    ("YM=F", ym, "דאו ג'ונס עתידי", "שוק מסורתי — בנקים ותעשייה"),
    ("RTY=F", rty, "ראסל 2000 עתידי", "מד סיכון — מניות קטנות"),
]
fut_rows = ""
for sym_, d_, name_, desc_ in FUTURES:
    clr = pct_color(d_["chg"])
    p_s = f"${d_['p']:,}" if d_["ok"] else "N/A"
    c_s = f"{d_['chg']:+.2f}%" if d_["ok"] else "N/A"
    fut_rows += f"<tr><td style='font-weight:bold;color:#aaaaff;font-size:16px'>{sym_}</td><td>{name_}</td><td style='font-weight:bold'>{p_s}</td><td style='font-weight:bold;color:{clr}'>{c_s}</td><td style='font-size:12px;color:#888'>{desc_}</td></tr>"

html = f'''<!DOCTYPE html>
<html lang="he" dir="rtl">
<head>
<meta charset="UTF-8">
<title>☕ Coffee — {now}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:Segoe UI,Arial,sans-serif;background:#0d0d1a;color:#e0e0e0;padding:16px;direction:rtl;max-width:930px;margin:0 auto}}
.C{{background:#12122a;border-radius:14px;padding:20px 24px;margin-bottom:20px}}
.ST{{font-size:16px;color:#8888cc;font-weight:bold;margin-bottom:14px;border-bottom:1px solid #333;padding-bottom:6px}}
.metrics{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}}
.metric{{background:#1a1a2e;border-radius:10px;padding:14px;text-align:center}}
.mp{{font-size:26px;font-weight:bold;margin-bottom:4px}}
.mc{{font-size:16px;font-weight:bold;margin-bottom:4px}}
.ml{{font-size:14px;color:#e0e0e0;margin-top:2px;font-weight:bold}}
.table-wrap{{overflow-x:auto;max-width:100%}}
table{{width:100%;border-collapse:collapse}}
th{{background:#1e1e3a;color:#8888cc;padding:8px 12px;text-align:right;font-size:12px;border-bottom:1px solid #333;white-space:nowrap}}
td{{padding:8px 12px;border-bottom:1px solid #1a1a2a;font-size:13px;text-align:right;white-space:nowrap}}
tr:hover td{{background:#1a1a2a}}
p{{color:#ccc;font-size:13px;line-height:1.8;margin-bottom:8px}}
</style>
</head>
<body>

<div class="C">
  <div style="font-size:30px;font-weight:bold;color:#aaaaff">☕ Coffee — סריקת בוקר</div>
  <div style="font-size:13px;color:#555;margin-top:6px">{now} | אובייקטיבי: TradingView (tv_score) · Yahoo Finance</div>
</div>

<div class="C">
  <div class="ST">📊 מדדים מרכזיים</div>
  <div class="metrics">
    <div class="metric"><div class="mp">${sp['p']:,}</div><div class="mc" style="color:{pct_color(sp['chg'])}">{sp['chg']:+.2f}%</div><div class="ml">מדד S&P 500 {ic(sp['chg'])}</div></div>
    <div class="metric"><div class="mp">${qq['p']:,}</div><div class="mc" style="color:{pct_color(qq['chg'])}">{qq['chg']:+.2f}%</div><div class="ml">נאסד"ק QQQ {ic(qq['chg'])}</div></div>
    <div class="metric"><div class="mp">{vx['p']}</div><div class="mc" style="color:{pct_color(vx['chg'], inv=True)}">{vx['chg']:+.2f}%</div><div class="ml">VIX — מדד פחד {ic(vx['p'], inv=True)}</div></div>
    <div class="metric"><div class="mp">${ol['p']:,}</div><div class="mc" style="color:{pct_color(ol['chg'])}">{ol['chg']:+.2f}%</div><div class="ml">🛢️ נפט גולמי</div></div>
    <div class="metric"><div class="mp">${gold['p']:,}</div><div class="mc" style="color:{pct_color(gold['chg'])}">{gold['chg']:+.2f}%</div><div class="ml">🥇 זהב</div></div>
    <div class="metric"><div class="mp">{bond['p']}%</div><div class="mc" style="color:{pct_color(bond['chg'], inv=True)}">{bond['chg']:+.2f}%</div><div class="ml">📊 אגח 10Y</div></div>
  </div>
</div>

<div class="C">
  <div class="ST">⚡ חוזים עתידיים</div>
  <table>
    <thead><tr><th>טיקר</th><th>שם</th><th>מחיר</th><th>שינוי</th><th>למה חשוב</th></tr></thead>
    <tbody>{fut_rows}</tbody>
  </table>
</div>

{build_table(long_data, '🟢 לונג — TOP (ציון אובייקטיבי ±5)', '#00cc66')}
{build_table(short_data, '🔴 שורט — TOP (ציון אובייקטיבי ±5)', '#ff4444')}

<div style="text-align:center;color:#333;font-size:11px;margin-top:10px">
  ☕ Coffee | {now} | tv_score (TradingView) · Yahoo Finance
</div>
</body>
</html>'''

with open('C:/Users/nsyon/SCAN/coffee_pivot.html', 'w', encoding='utf-8') as f:
    f.write(html)

print(f"LONG: {len(long_data)} | SHORT: {len(short_data)} (מ-tv_score)")
print(f"Saved: coffee_pivot.html")
