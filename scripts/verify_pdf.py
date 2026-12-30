"""Independent check: the official PDF read a second way (pdfplumber tables) against data.json the site shows.

For every підчерга it compares the words and house numbers of its cell in the PDF with those on the site.
Run by hand from GitHub (workflow «Звірка з файлом Херсонобленерго»); it only reads.
"""
import collections
import io
import json
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URL = "https://ksoe.com.ua/statics/web/files/grafik_ekstrennih_vidkljuchen.pdf"


def words(t):
    t = t.lower().replace("’", "'").replace("ʼ", "'")
    return collections.Counter(w for w in re.findall(r"[а-яіїєґ']{3,}", t))


def nums(t):
    return collections.Counter(re.findall(r"\d+", t))


def table_cells(raw):
    """The PDF read as a table: {"1.1": text of its cell, …}."""
    import pdfplumber
    pdf = pdfplumber.open(io.BytesIO(raw))
    cells = collections.defaultdict(str)
    cur = None
    nrows = 0
    for page in pdf.pages:
        for table in page.extract_tables():
            for row in table:
                nrows += 1
                row = [c or "" for c in row]
                lab = next((re.sub(r"\s*[.,]\s*", ".", c.strip()) for c in row if re.fullmatch(r"\s*\d\s*[.,]\s*\d\s*", c or "")), None)
                if lab:
                    cur = lab
                text = max(row, key=len)
                if cur and not re.fullmatch(r"\s*\d\s*[.,]\s*\d\s*", text):
                    cells[cur] += "\n" + text
    return cells, nrows


def site_cells(d):
    site = {}
    for q in d["queues"]:
        for s in q["subs"]:
            site[s["id"]] = "\n".join(b.get("d", "") + "\n" + "\n".join(b.get("items", [])) for b in s["blocks"])
    return site


def lost(raw, d):
    """House numbers of the PDF that the parsed schedule lost (or added), per підчерга.
    None when the PDF cannot be read as a table (then there is nothing to compare with)."""
    try:
        cells, _ = table_cells(raw)
    except Exception as e:  # noqa: BLE001
        print("verify: no table reader", e)
        return None
    site = site_cells(d)
    if len(cells) < max(1, int(len(site) * 0.8)):
        print("verify: the PDF is not a table of підчерги this time —", len(cells), "cells")
        return None
    out = {}
    for sub in sorted(set(cells) | set(site)):
        np_, ns = nums(cells.get(sub, "")), nums(site.get(sub, ""))
        a, b = sum((np_ - ns).values()), sum((ns - np_).values())
        if a > 2 or b > 2:
            out[sub] = (a, b)
    return out


def main():
    req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0 (svitlo-kherson check)"})
    raw = urllib.request.urlopen(req, timeout=60).read()
    print("PDF bytes", len(raw))
    cells, nrows = table_cells(raw)
    print("table rows", nrows, "| підчерги in PDF:", ", ".join(sorted(cells)))
    d = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    site = {}
    for q in d["queues"]:
        for s in q["subs"]:
            site[s["id"]] = "\n".join(b.get("d", "") + "\n" + "\n".join(b.get("items", [])) for b in s["blocks"])
    print("підчерги on the site:", ", ".join(sorted(site)))
    bad = 0
    for sub in sorted(set(cells) | set(site)):
        p, s = cells.get(sub, ""), site.get(sub, "")
        wp, ws, np_, ns = words(p), words(s), nums(p), nums(s)
        w_only_pdf = wp - ws
        n_only_pdf, n_only_site = np_ - ns, ns - np_
        lost_w = sum(w_only_pdf.values())
        lost_n = sum(n_only_pdf.values())
        extra_n = sum(n_only_site.values())
        ok = lost_w <= 2 and lost_n <= 2 and extra_n <= 2
        bad += not ok
        print(f"{'OK ' if ok else 'BAD'} {sub}: words pdf {sum(wp.values())} / site {sum(ws.values())}, "
              f"numbers pdf {sum(np_.values())} / site {sum(ns.values())}; "
              f"missing on site: words {lost_w}, numbers {lost_n}; extra on site: numbers {extra_n}")
        if not ok:
            print("     words only in PDF:", dict(w_only_pdf.most_common(12)))
            print("     numbers only in PDF:", dict(n_only_pdf.most_common(15)))
            print("     numbers only on site:", dict(n_only_site.most_common(15)))
    print("RESULT:", "усе збігається" if not bad else f"розбіжності в {bad} підчергах")
    return 0


if __name__ == "__main__":
    sys.exit(main())
