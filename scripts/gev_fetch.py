#!/usr/bin/env python3
"""Keep a fresh copy of Khersonoblenergo's emergency outage schedule (ГЕВ).

The page https://ksoe.com.ua/disconnection/ links a PDF
"Черги Графіку екстренних відключень з адресами.pdf". This script finds that
link on the page (falls back to the known address), downloads the file and,
only when it changed, stores:

  gev.pdf   the file itself
  gev.txt   its text (for parsing and for people to read)
  gev.json  {"url", "sha", "updated"}

Any network error leaves the old copy untouched and never fails the job.
"""
import datetime, hashlib, html, io, json, re, sys, urllib.parse, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
PAGE = "https://ksoe.com.ua/disconnection/"
FALLBACK = ("https://ksoe.com.ua/statics/web/files/"
            "Черги Графіку екстренних відключень з адресами.pdf")
UA = {"User-Agent": "Mozilla/5.0 (svitlo-kherson updater)"}


def get(url):
    url = urllib.parse.quote(url, safe=":/?&=%#")
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
        return r.read()


def find_link():
    try:
        page = get(PAGE).decode("utf-8", "replace")
    except Exception as e:  # noqa: BLE001
        print(f"gev: page not reachable ({e}), using the known address")
        return FALLBACK
    links = re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', page, re.S | re.I)
    for href, text in links:
        t = html.unescape(re.sub(r"<[^>]+>", " ", text)).lower()
        if "екстрен" in t or "екстрен" in urllib.parse.unquote(href).lower():
            return urllib.parse.urljoin(PAGE, html.unescape(href))
    return FALLBACK


def pdf_text(data):
    try:
        from pypdf import PdfReader
    except ImportError:
        return ""
    reader = PdfReader(io.BytesIO(data))
    return "\n\f\n".join((p.extract_text() or "") for p in reader.pages)


def main():
    url = find_link()
    try:
        data = get(url)
    except Exception as e:  # noqa: BLE001
        print(f"gev: download failed ({e})")
        return 0
    if not data.startswith(b"%PDF") and not data[:8].startswith(b"\xd0\xcf\x11\xe0"):
        print("gev: not a PDF/XLS, skipped")
        return 0
    sha = hashlib.sha256(data).hexdigest()[:16]
    meta_p = ROOT / "gev.json"
    try:
        old = json.loads(meta_p.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        old = {}
    if old.get("sha") == sha:
        print("gev: no change")
        return 0
    ext = "pdf" if data.startswith(b"%PDF") else "xls"
    (ROOT / f"gev.{ext}").write_bytes(data)
    if ext == "pdf":
        (ROOT / "gev.txt").write_text(pdf_text(data), encoding="utf-8")
    now = datetime.datetime.now(ZoneInfo("Europe/Kyiv")).strftime("%d.%m.%Y %H:%M")
    meta_p.write_text(json.dumps({"url": url, "sha": sha, "updated": now}, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    print(f"gev: updated ({len(data)} bytes, {url})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
