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

TIME = re.compile(r"(\d{1,2}:\d\d)\s*(?:-|–|—)\s*(\d{1,2}:\d\d)")      # «00:00-03:00», also with a long dash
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
    qnums = [int(x) for x in order if "." not in x]
    subs = [x for x in order if "." in x]
    # 2) hours: groups of consecutive time lines, one group per черга (a group repeated across a page break counts once)
    groups, cur = [], []
    for l in text.split("\n"):
        tm = TIME.findall(l)
        if tm and re.fullmatch(r"[\d:\-–—\s]+", l.strip()):
            cur += tm
        elif cur:
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    # an address line can start with a time-looking line? no — addresses always have letters, so groups are clean
    dedup = []
    for g in groups:
        # a черга repeated at the top of the next page may carry only part of its hours (a cut-off cell):
        # a group that is the same as, or the beginning of, the previous one is that repeat, not a new черга
        if dedup and g == dedup[-1][:len(g)]:
            continue
        dedup.append(g)
    if len(dedup) != len(qnums):
        raise ValueError(f"hours for {len(dedup)} черг, but {len(qnums)} черг in the table")
    # 3) address cells
    cells = []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for pg in pdf.pages:
            tbs = pg.find_tables()
            if not tbs:
                continue
            x_addr = tbs[0].rows[-1].cells[-1][0] if tbs[0].rows and tbs[0].rows[-1].cells[-1] else 80.9
            cells += _cells(pg, x_addr + 0.7)
    if len(cells) != len(subs):
        raise ValueError(f"{len(cells)} address cells for {len(subs)} підчерг — layout changed?")
    queues = []
    for qn, tm in zip(qnums, dedup):
        queues.append({"q": qn, "times": [(a.zfill(5), b.zfill(5)) for a, b in tm], "star": False, "subs": []})
    byq = {q["q"]: q for q in queues}
    for sid, txt in zip(subs, cells):
        q = byq.get(int(sid.split(".")[0]))
        if q is None:
            raise ValueError(f"підчерга {sid} without черга")
        q["subs"].append({"id": sid, "blocks": blocks(txt)})
    if not all(q["subs"] for q in queues):
        raise ValueError("a черга without підчерг")
    # sanity: every підчерга has addresses, every черга has hours, and the whole city is there
    empty = [s["id"] for q in queues for s in q["subs"] if not s["blocks"]]
    total = sum(len(b["items"]) for q in queues for s in q["subs"] for b in s["blocks"])
    if empty or total < 300 or any(not q["times"] for q in queues):
        raise ValueError(f"suspicious result: empty {empty}, {total} addresses")
    return {"queues": queues, "note": []}


# a cell can hold several parts of the city (and nearby villages), each with its own label
PART = re.compile(r"(?:(?<=^)|(?<=[\s;]))(м\.\s?Херсон,?|Херсон(?=\s+(?:\d|Центр|Північн|Таврійськ|Житлосел|Шуменськ|Дніпровськ|район|Корабел|Острів|Забалк|Сухарк))|с\.\s?[А-ЯІЇЄ][а-яіїє’']+)")
DIST = re.compile(r"^\s*(?:,\s*)?("
                  r"(?:\d+(?:\s+та\s+\d+)?\s+)?Таврійський"
                  r"|Центр(?:,\s*(?:Забалка|Дніпровський район|Житлосел[еи]ще|Воєнка))*"
                  r"|Житлосел[еи]ще(?:,\s*Дніпровський район)?"
                  r"|Дніпровський район(?:,\s*Склотара)?"
                  r"|район автовокзалу(?:,\s*Сухарка)?"
                  r"|Північний(?:\s+район)?"
                  r"|[А-ЯІЇЄ][а-яіїє’']+ий район"
                  r"|район [А-ЯІЇЄ][а-яіїє’']+"
                  r")[\s,]*")
# «;» or «, Name» start a new street; so does «86-86А Стрітенська(…) 1А» — the file sometimes lost the «;» between two streets
SPLIT = re.compile(r";\s*|,\s+(?=[А-ЯІЇЄҐ][а-яіїєґ’'])"
                   r"|(?:(?<=\d)|(?<=\d[А-ЯІЇЄA-Zа-яіїєa-z]))\s+(?=[А-ЯІЇЄҐ][а-яіїєґ’']{2,}[^\d;,]*\s\d)")


def _pretty(d):
    d = re.sub(r"\s+", " ", d).strip(" ,").replace("Житлоселеще", "Житлоселище")
    d = re.sub(r"^(\d+) та (\d+) Таврійський", r"\1-й та \2-й Таврійський", d)
    d = re.sub(r"^(\d+) Таврійський", r"\1-й Таврійський", d)
    d = re.sub(r"^Північний$", "Північний район", d)
    d = re.sub(r"^район автовокзалу", "Район Автовокзалу", d)
    return d[0].upper() + d[1:] if d else "Херсон"


def blocks(txt):
    out = []
    marks = list(PART.finditer(txt))
    if not marks or marks[0].start() > 0:
        marks = [None] + marks
    for i, m in enumerate(marks):
        a = m.end() if m else 0
        b = marks[i + 1].start() if i + 1 < len(marks) else len(txt)
        body = txt[a:b].strip(" ;,")
        village = None
        if m and m.group(1).startswith("с."):
            village = m.group(1)[2:].strip()
            label = "с. " + village
            if not body:                # «с.Зеленівка» with no streets after it: the whole village is in this підчерга
                out.append({"d": label, "items": [f"{village}: {village} (усе село)"]})
                continue
        if not body:
            continue
        if not village:                 # a village keeps its own label («с. Чорнобаївка»), never «Херсон»
            dm = DIST.match(body)
            if dm:
                label, body = _pretty(dm.group(1)), body[dm.end():]
            else:
                label = "Херсон"
        items = [re.sub(r"\s+", " ", x).strip(" ,;") for x in SPLIT.split(body)]
        items = [x for x in items if x and re.search(r"[А-ЯІЇЄа-яіїє]", x)]
        if village:                     # keep village streets apart from the city's streets with the same name
            items = [f"{village}: {x}" for x in items]
        if items:
            out.append({"d": label, "items": items})
    return out


if __name__ == "__main__":
    d = parse_pdf(open(sys.argv[1], "rb").read())
    for q in d["queues"]:
        print(q["q"], q["times"], [(s["id"], sum(len(b["items"]) for b in s["blocks"]), [b["d"] for b in s["blocks"]]) for s in q["subs"]])
