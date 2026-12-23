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


FILES = re.compile(r"\.(pdf|xlsx?|csv|docx?|od[st])(\?|$)", re.I)
SCHEDULE = re.compile(r"графік|черг|відключ|gpv|grafik|vidkl|cherg", re.I)


def schedule_links():
    """Every schedule-like file linked on the outages page (to notice a new one)."""
    try:
        page = get(PAGE).decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return None
    out = set()
    for href, text in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', page, re.S | re.I):
        u = urllib.parse.urljoin(PAGE, html.unescape(href))
        t = html.unescape(re.sub(r"<[^>]+>", " ", text))
        if FILES.search(u) and SCHEDULE.search(urllib.parse.unquote(u) + " " + t):
            out.add(u)
    return sorted(out)


def tell_owner(text):
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import watchdog
        watchdog.say(text)
    except Exception as e:  # noqa: BLE001
        print("gev: could not tell the owner", e)


def main():
    links = schedule_links()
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
    ext = "pdf" if data.startswith(b"%PDF") else "xls"
    changed = old.get("sha") != sha
    if changed:
        (ROOT / f"gev.{ext}").write_bytes(data)
        if ext == "pdf":
            (ROOT / "gev.txt").write_text(pdf_text(data), encoding="utf-8")
    meta = {"url": url, "sha": sha,
            "updated": old.get("updated") if not changed else
            datetime.datetime.now(ZoneInfo("Europe/Kyiv")).strftime("%d.%m.%Y %H:%M")}
    meta.update(compare())
    if links is not None:
        meta["links"] = links
        new_links = [u for u in links if u not in (old.get("links") or [])]
        if old.get("links") is not None and new_links:
            tell_owner("📄 На ksoe.com.ua/disconnection з’явився новий файл графіка:\n" + "\n".join(urllib.parse.unquote(u) for u in new_links) +
                       "\n\nЯкщо це Excel із чергами — сайт підхопить його сам. Якщо PDF — подивіться, чи він замінює основний графік.")
    elif old.get("links") is not None:
        meta["links"] = old["links"]
    if meta == old:
        print("gev: no change")
        return 0
    meta_p.write_text(json.dumps(meta, ensure_ascii=False) + "\n", encoding="utf-8")
    print("gev:", "updated" if changed else "re-checked", meta)
    return 0


def compare():
    """Does the PDF hold the same addresses and hours as gpv.xls (data.json)?"""
    try:
        text = re.sub(r"\s+", "", (ROOT / "gev.txt").read_text(encoding="utf-8"))
        d = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    if not text:
        return {}
    items = [it for q in d["queues"] for s in q["subs"] for b in s["blocks"] for it in b["items"]]
    missing = sum(1 for it in items if re.sub(r"\s+", "", it) not in text)
    hours = all(f"{a}-{b}" in text for q in d["queues"] for a, b in q["times"])
    return {"match": missing == 0 and hours, "missing": missing, "items": len(items)}


if __name__ == "__main__":
    sys.exit(main())
