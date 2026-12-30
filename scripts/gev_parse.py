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


def _stream(page):
    """The page's text line by line in the order it was drawn: cells whose texts run over each other stay readable."""
    out, cur = [], None
    for c in page.chars:
        if cur is None or abs(c["top"] - cur["top"]) > 0.5 or c["x0"] < cur["x1"] - 3 or c["x0"] > cur["x1"] + 12:
            if cur:
                out.append(cur)
            cur = {"top": c["top"], "bottom": c["bottom"], "x0": c["x0"], "x1": c["x1"], "t": c["text"]}
        else:
            cur["t"] += c["text"]
            cur["x1"] = c["x1"]
    if cur:
        out.append(cur)
    return [l for l in out if l["t"].strip()]


def _fit(lines, rects):
    """Split the address lines (drawn cell after cell) between the address cells: one run of lines per cell, each run standing in its
    cell — by its middle, its top or its bottom, the same way on the whole page. None when they do not fit."""
    n, m = len(lines), len(rects)
    if not m or n < m:
        return None
    mid = [(l["top"] + l["bottom"]) / 2 for l in lines]
    ok = [False] * n                                  # ok[i]: line i goes on right under line i-1 (the same cell)
    steps = sorted(b - a for a, b in zip(mid, mid[1:]) if 3 < b - a < 20)
    step = steps[len(steps) // 2] if steps else STEP
    for i in range(1, n):
        ok[i] = abs(mid[i] - mid[i - 1] - step) < 0.6
    best = None
    for way in ("mid", "top", "bottom"):
        def off(k, i, j):                             # how far the run of lines i..j-1 stands from cell k  # noqa: E306
            r = rects[k]
            if way == "mid":
                return abs((mid[i] + mid[j - 1]) / 2 - (r[1] + r[3]) / 2)
            return abs(lines[i]["top"] - r[1] - 1) if way == "top" else abs(r[3] - lines[j - 1]["bottom"] - 1)
        # a cell cut by the page's edge (the first, the last) may hold its text a little off
        cost = [{0: (0.0, None)}]                     # cost[k][j]: the first k cells hold the first j lines
        for k in range(m):
            nxt = {}
            for i, (c, _) in cost[-1].items():
                for j in range(i + 1, n + 1):
                    if j - i > 1 and not ok[j - 1]:
                        break
                    o = off(k, i, j)
                    if o < step * (2.5 if k in (0, m - 1) else 0.8) and (j not in nxt or c + o < nxt[j][0]):
                        nxt[j] = (c + o, i)
            cost.append(nxt)
        if n in cost[m] and (best is None or cost[m][n][0] < best[0]):
            cuts, j = [], n
            for k in range(m, 0, -1):
                i = cost[k][j][1]
                cuts.append((i, j))
                j = i
            best = (cost[m][n][0], cuts[::-1])
    return best and best[1]


def parse_geo(data: bytes):
    """The same table read by where things stand on the page, for a PDF drawn in a new way: several address cells in one підчерга,
    a черга cut by the end of a page, «5,1» for «5.1», texts running over their cells. Every черга takes the hours standing beside it.
    Anything unclear → ValueError (the site keeps the previous schedule)."""
    pdfplumber = _need("pdfplumber", "pdfplumber==0.11.4")
    hours, text, order = {}, {}, []
    with pdfplumber.open(io.BytesIO(data)) as pdf:
        for pn, page in enumerate(pdf.pages, 1):
            tables = page.find_tables()
            if not tables:
                continue
            cells = {tuple(round(v, 1) for v in c) for t in tables for r in t.rows for c in r.cells if c}
            width = {}
            for c in cells:
                width[c[0]] = max(width.get(c[0], 0), c[2] - c[0])
            xa = max(width, key=width.get)                                          # the addresses: the widest column
            lines = _stream(page)
            subs = [(float(l["top"] + l["bottom"]) / 2, re.sub(r"\s*[.,]\s*", ".", l["t"].strip()).rstrip("."), l["x0"]) for l in lines
                    if l["x0"] < xa - 2 and re.fullmatch(r"\s*[1-9]\s*[.,]\s*[1-9]\s*\.?\s*", l["t"])]
            if not subs:
                raise ValueError(f"page {pn}: no підчерги beside the addresses")
            xs = min(x for _, _, x in subs)
            label = [c for c in cells if c[2] <= xa + 2 and c[0] <= xs + 1 < c[2]]  # the cells the підчерга numbers stand in
            rects = sorted((c for c in cells if abs(c[0] - xa) < 1), key=lambda c: c[1])
            body = [l for l in lines if l["x0"] >= xa - 1]
            left = min((l["x0"] for l in body), default=xa)
            body = [l for l in body if l["x0"] < left + 6]                          # the first piece of every drawn line …
            full = {id(l): l["t"] for l in body}
            last = None
            for l in lines:                                                         # … with the pieces that go on to the right of it
                if id(l) in full:
                    last = l
                elif last and l["x0"] >= xa and abs(l["top"] - last["top"]) < 0.5:
                    full[id(last)] += l["t"]
            head = [r for r in rects if any(r[1] <= (l["top"] + l["bottom"]) / 2 <= r[3] and l["x0"] >= xa and
                                            re.fullmatch(r"\W*(?:перелік\s+)?адрес\w*\W*", l["t"], re.I) for l in lines)]
            rects = [r for r in rects if r not in head]
            body = [l for l in body if not (l["bottom"] < 0 or l["top"] > page.height)]
            runs = _fit([l for l in body if re.search(r"\w", full[id(l)]) and l["top"] >= (max(r[3] for r in head) - 1 if head else -99)], rects)
            if not runs:
                raise ValueError(f"page {pn}: the address lines do not fit the {len(rects)} cells")
            body = [l for l in body if re.search(r"\w", full[id(l)]) and l["top"] >= (max(r[3] for r in head) - 1 if head else -99)]
            rows = []                                                               # (top, bottom, підчерга) of every address cell
            for r, (i, j) in zip(rects, runs):
                my = (r[1] + r[3]) / 2
                box = next((c for c in label if c[1] - 1 <= my <= c[3] + 1), None)
                own = [s for y, s, _ in subs if box and box[1] - 1 <= y <= box[3] + 1]
                if len(set(own)) != 1:
                    raise ValueError(f"page {pn}: {len(set(own))} підчерг numbers beside one address cell")
                rows.append((r[1], r[3], own[0]))
                if own[0] not in text:
                    order.append(own[0])
                    text[own[0]] = []
                text[own[0]].append(_join([full[id(l)] for l in body[i:j]]))
            if {s for _, s, _ in subs} - {s for _, _, s in rows}:
                raise ValueError(f"page {pn}: a підчерга without addresses")
            for l in lines:
                tm = TIME.findall(l["t"])
                if l["x0"] < xs and tm:
                    y = (l["top"] + l["bottom"]) / 2
                    s = min(rows, key=lambda r: max(r[0] - y, y - r[1], 0))[2]        # a cut cell may be drawn above the page's edge
                    hours.setdefault(int(s[0]), []).extend((a.zfill(5), b.zfill(5)) for a, b in tm)
    queues = []
    for s in order:
        n = int(s[0])
        if not queues or queues[-1]["q"] != n:
            if any(q["q"] == n for q in queues):
                raise ValueError(f"черга {n} stands in two places")
            queues.append({"q": n, "times": list(dict.fromkeys(hours.get(n, []))), "star": False, "subs": []})
        queues[-1]["subs"].append({"id": s, "blocks": [b for t in text[s] for b in blocks(t)]})
    empty = [s["id"] for q in queues for s in q["subs"] if not s["blocks"]]
    total = sum(len(b["items"]) for q in queues for s in q["subs"] for b in s["blocks"])
    if len(queues) < 2 or empty or total < 300 or any(not q["times"] for q in queues):
        raise ValueError(f"suspicious result: {len(queues)} черг, empty {empty}, {total} addresses")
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
