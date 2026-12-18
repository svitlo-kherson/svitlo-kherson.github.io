#!/usr/bin/env python3
"""Read Khersonoblenergo's schedule when it is published as a PDF table
(«Графік екстрених відключень … Херсонського енерговузла»): черги, hours, підчерги and their addresses.

The PDF is an exported spreadsheet: every address cell is drawn line by line, the text of a long cell runs
over its borders, and cells follow each other in the file in table order. A cell is a run of lines with
the same left edge and an even line step; a break in that step starts the next cell. The number of cells
must equal the number of підчерги, otherwise nothing is used (the site keeps the previous schedule).

  python scripts/gev_parse.py file.pdf        # prints a short summary
"""
import io, re, sys

TIME = re.compile(r"(\d{1,2}:\d\d)\s*-\s*(\d{1,2}:\d\d)")
STEP = 5.4875           # line step of the address cells (font 4.9 pt)


def _lines(page):
    out, cur = [], None
    for c in page.chars:
        if cur is None or abs(c["top"] - cur["top"]) > 0.5 or c["x0"] < cur["x1"] - 50:
            if cur:
                out.append(cur)
            cur = {"top": c["top"], "x0": c["x0"], "x1": c["x1"], "t": c["text"], "size": c["size"]}
        else:
            cur["t"] += c["text"]
            cur["x1"] = c["x1"]
    if cur:
        out.append(cur)
    return out


def _cells(page, x_addr):
    lines = [l for l in _lines(page) if abs(l["x0"] - x_addr) < 3]
    if not lines:
        return []
    step = STEP
    tops = sorted({round(l["top"], 2) for l in lines})
    diffs = sorted(b - a for a, b in zip(tops, tops[1:]) if 4 < b - a < 8)
    if diffs:
        step = diffs[len(diffs) // 2]
    cells, start, k = [], None, 0
    for l in lines:
        if start is not None:
            n = round((l["top"] - start) / step)
            if n == k + 1 and abs(l["top"] - (start + n * step)) < 0.2:
                cells[-1].append(l["t"])
                k = n
                continue
        cells.append([l["t"]])
        start, k = l["top"], 0
    return [_join(c) for c in cells]


def _join(parts):
    s = ""
    for p in parts:
        p = p.strip()
        s = s + p if (s.endswith("-") or not s) else s + " " + p
    return re.sub(r"\s+", " ", s).strip()


def _need(mod, pkg):
    """Import a module; if this machine does not have it yet, install it once (the updater must not stop for that)."""
    import importlib, subprocess
    try:
        return importlib.import_module(mod)
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", pkg], check=False)
        return importlib.import_module(mod)


def parse_pdf(data: bytes):
    pdfplumber = _need("pdfplumber", "pdfplumber==0.11.4")
    PdfReader = _need("pypdf", "pypdf==5.1.0").PdfReader
    text = "\n".join((pg.extract_text() or "") for pg in PdfReader(io.BytesIO(data)).pages)
    # 1) черги and підчерги, in table order (a черга may be repeated at the top of the next page)
    labels = [l.strip() for l in text.split("\n") if re.fullmatch(r"\s*\d(?:\.\d)?\s*", l)]
    order = []
    for x in labels:
        if x not in order:
            order.append(x)
    qnums = [int(x) for x in order if
