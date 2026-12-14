#!/usr/bin/env python3
"""Read-only: which schedule files Khersonoblenergo links right now (to find a renamed/moved file)."""
import html, re, urllib.parse, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (svitlo-kherson probe)"}
PAGES = ["https://ksoe.com.ua/disconnection/schedule/", "https://ksoe.com.ua/disconnection/"]


def get(u):
    with urllib.request.urlopen(urllib.request.Request(urllib.parse.quote(u, safe=":/?&=%#"), headers=UA), timeout=40) as r:
        return r.status, r.headers.get("Last-Modified"), r.headers.get("Content-Length"), r.read()


for p in PAGES:
    try:
        st, lm, ln, body = get(p)
        t = body.decode("utf-8", "replace")
        print(f"\n== {p} {st}")
        txt_all = re.sub(r"\s+", " ", html.unescape(re.sub(r"<(script|style)[^>]*>.*?</\1>|<[^>]+>", " ", t, flags=re.S)))
        i = txt_all.find("Графік")
        print("  TEXT:", txt_all[max(0, i - 200):i + 1500])
        for src in re.findall(r'(?:src|data-src|href)="([^"]+\.(?:xlsx?|pdf|png|jpg|json)[^"]*)"', t, re.I)[:30]:
            print("  ASSET", urllib.parse.urljoin(p, html.unescape(src)))
        for href, txt in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', t, re.S | re.I):
            h = html.unescape(href)
            if re.search(r"\.(xlsx?|pdf|csv)(\?|$)|statics/web/files|gpv|grafik|черг|графік|schedule", h + txt, re.I):
                print("  ", urllib.parse.urljoin(p, h), "|", re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", txt))).strip()[:100])
    except Exception as e:  # noqa: BLE001
        print(p, "ERR", e)
for u in ["https://ksoe.com.ua/statics/web/files/gpv.xls", "https://ksoe.com.ua/statics/web/files/gpv.xlsx",
          "https://ksoe.com.ua/statics/web/files/GPV.xls", "https://ksoe.com.ua/statics/web/files/gpv.pdf",
          "https://ksoe.com.ua/statics/web/files/grafik_ekstrennih_vidkljuchen.pdf"]:
    try:
        st, lm, ln, body = get(u)
        print("FILE", u, st, lm, ln, body[:8])
    except Exception as e:  # noqa: BLE001
        print("FILE", u, "ERR", e)
