# -*- coding: utf-8 -*-
# בדיקה: האם אפשר לחלץ קטליסט/כותרות מ-Benzinga בקוד פייתון טהור.
import sys, urllib.request, ssl, re, json
sys.stdout.reconfigure(encoding="utf-8")

url = "https://www.benzinga.com/quote/META"
headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"}
ctx = ssl.create_default_context(); ctx.check_hostname=False; ctx.verify_mode=ssl.CERT_NONE
req = urllib.request.Request(url, headers=headers)
html = urllib.request.urlopen(req, timeout=20, context=ctx).read().decode("utf-8","ignore")

print("אורך HTML:", len(html))

# 1) האם יש __NEXT_DATA__ (Next.js) — בלוק JSON נקי עם הנתונים?
m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', html, re.S)
print("\n__NEXT_DATA__ קיים:", bool(m))

# 2) האם יש בלוק application/ld+json (חדשות מובנות)?
lds = re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', html, re.S)
print("application/ld+json בלוקים:", len(lds))
for i, b in enumerate(lds[:5]):
    try:
        d = json.loads(b)
        t = d.get("@type") if isinstance(d, dict) else "list"
        print(f"  ld+json[{i}] @type={t}")
    except Exception as e:
        print(f"  ld+json[{i}] פרסור נכשל: {e}")

# 3) חיפוש כותרות חדשות אמיתיות בטקסט (עוגני <a> עם /news/)
news_links = re.findall(r'<a[^>]+href="[^"]*/news/[^"]*"[^>]*>(.*?)</a>', html, re.S)
news_links = [re.sub(r'<[^>]+>','',x).strip() for x in news_links]
news_links = [x for x in news_links if len(x) > 25]
print("\nקישורי /news/ עם טקסט משמעותי:", len(news_links))
for x in news_links[:6]:
    print("  •", x[:90])

# 4) האם ה-__NEXT_DATA__ מכיל כותרות?
if m:
    nd = m.group(1)
    print("\nאורך __NEXT_DATA__:", len(nd))
    titles = re.findall(r'"(?:title|headline)":\s*"([^"]{20,120})"', nd)
    print("כותרות שנמצאו ב-__NEXT_DATA__:", len(titles))
    for x in titles[:6]:
        print("  •", x[:90])
