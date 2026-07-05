# -*- coding: utf-8 -*-
# בדיקה יסודית: האם שלב 1 (Yahoo gainers) ושלב 2 (Benzinga) יכולים להיות קוד פייתון טהור.
import sys
sys.stdout.reconfigure(encoding="utf-8")
import warnings; warnings.filterwarnings("ignore")

print("================ בדיקה 1: Yahoo gainers מפייתון ================")
try:
    import brew
    syms = brew.fetch_yahoo("day_gainers")
    print("brew.fetch_yahoo('day_gainers') החזיר:", type(syms).__name__, "| כמות:", len(syms) if hasattr(syms,"__len__") else "?")
    print("דוגמה:", syms[:20] if hasattr(syms,"__getitem__") else syms)
except Exception as e:
    print("שגיאה:", type(e).__name__, str(e)[:300])

print()
print("================ בדיקה 2: Benzinga מפייתון ================")
import urllib.request, ssl, re
url = "https://www.benzinga.com/quote/META"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36",
           "Accept": "text/html,application/xhtml+xml"}
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
try:
    req = urllib.request.Request(url, headers=headers)
    r = urllib.request.urlopen(req, timeout=20, context=ctx)
    html = r.read().decode("utf-8","ignore")
    print("STATUS:", r.status, "| אורך HTML:", len(html))
    t = re.search(r"<title>(.*?)</title>", html, re.S)
    print("title:", (t.group(1).strip()[:80] if t else "none"))
    print("מופעים 'headline':", html.lower().count("headline"), "| 'news':", html.lower().count("news"), "| 'benzinga':", html.lower().count("benzinga"))
    # האם יש בכלל טקסט חדשותי קריא, או שזה עמוד JS ריק?
    body_txt = re.sub(r"<[^>]+>"," ", html)
    body_txt = re.sub(r"\s+"," ", body_txt)
    print("אורך טקסט אחרי הסרת תגיות:", len(body_txt))
    print("קטע:", body_txt[:200])
except urllib.error.HTTPError as e:
    print("HTTPError:", e.code, e.reason)
except Exception as e:
    print("שגיאה:", type(e).__name__, str(e)[:300])
