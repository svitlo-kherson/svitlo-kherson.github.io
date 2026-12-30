#!/usr/bin/env python3
"""Download the Kherson outage schedule (ГПВ) from Khersonoblenergo and
rebuild data.json for the page.

Usage:
  python scripts/gpv_update.py                 # download from the site
  python scripts/gpv_update.py --file gpv.xls  # parse a local file instead

Writes data.json only when the schedule itself changed. Exits with an error
(and leaves the old data.json untouched) if the file can't be read or parsed,
so a broken download never wipes the page.
"""
import argparse, datetime, hashlib, json, re, sys, urllib.parse, urllib.request
from pathlib import Path

import xlrd

URL = "https://ksoe.com.ua/statics/web/files/gpv.xls"
OUT = Path(__file__).resolve().parent.parent / "data.json"

DISTRICT = re.compile(
    r"^Херсон\s+("
    r"(?:\d+\s+та\s+\d+\s+)?Таврійський"
    r"|Центр(?:,\s*Забалка)?(?:,\s*Дніпровський район)?"
    r"|Житлосел[еи]ще(?:,\s*Дніпровський район)?"
    r"|Дніпровський район(?:,\s*Склотара)?"
    r"|[А-ЯІЇЄ][а-яіїє’']+ий район"
    r"|район [А-ЯІЇЄ][а-яіїє’']+"
    r")[\s,]*"
)
SPLIT = re.compile(r";\s*|,\s+(?=[А-ЯІЇЄҐ][а-яіїєґ’'])")
# «00:00-03:00», «0:00 – 3:00», «з 00:00 до 03:00», «00.00-03.00» — any way the hours may be written
TIME = re.compile(r"(\d{1,2})[:.](\d\d)\s*(?:-|–|—|до|по)\s*(\d{1,2})[:.](\d\d)")
SUB = re.compile(r"(\d+)\s*[.,]\s*(\d+)")
LATIN = str.maketrans("aeiopcxyABEHIKMOPCTX", "аеіорсхуАВЕНІКМОРСТХ")   # Latin letters that look Cyrillic


def times_in(t):
    return [(f"{int(a):02d}:{b}", f"{int(c):02d}:{d}") for a, b, c, d in TIME.findall(t or "")]


def tidy(x):
    """One address item as people search it: Latin look-alike letters inside Ukrainian words made Cyrillic,
    «вул.»/«вулиця» dropped, spaces (also NBSP and line breaks) collapsed, the first letter capital."""
    x = re.sub(r"\S+", lambda m: m.group(0).translate(LATIN) if re.search(r"[а-яіїєґА-ЯІЇЄҐ]", m.group(0)) else m.group(0), x)
    x = re.sub(r"\s+", " ", x.replace("\u00a0", " ")).strip(" ,;")
    y = re.sub(r"^(?:вул\.?|вулиця|ул\.?|улица)\s+", "", x, flags=re.I)
    return y[:1].upper() + y[1:] if y != x and y[:1].islower() else y


def tidy_all(parsed):
    for q in parsed.get("queues", []):
        for sb in q.get("subs", []):
            for bl in sb.get("blocks", []):
                bl["items"] = [y for y in (tidy(x) for x in bl.get("items", [])) if y]
    return parsed


def pretty_district(raw):
    d = re.sub(r"\s+", " ", raw).strip(" ,")
    d = d.replace("Житлоселеще", "Житлоселище")
    d = re.sub(r"^(\d+) та (\d+) Таврійський", r"\1-й та \2-й Таврійський", d)
    return d[0].upper() + d[1:]


class XlsxSheet:
    """The three things parse() needs from an xlrd sheet, read from an .xlsx file."""
    def __init__(self, data):
        import io
        import openpyxl
        ws = openpyxl.load_workbook(io.BytesIO(data), data_only=True).worksheets[0]
        self.rows = [["" if v is None else v for v in r] for r in ws.iter_rows(values_only=True)]
        self.nrows = len(self.rows)
        self.ncols = max((len(r) for r in self.rows), default=0)

    def cell_value(self, r, c):
        row = self.rows[r]
        return row[c] if c < len(row) else ""


class RowsSheet:
    """Any table as rows of text cells, with the three things parse_sheet() needs."""
    def __init__(self, rows):
        self.rows = [[re.sub(r"[ \t]+", " ", "" if v is None else str(v)).strip() for v in r] for r in rows]
        self.nrows = len(self.rows)
        self.ncols = max((len(r) for r in self.rows), default=0)

    def cell_value(self, r, c):
        row = self.rows[r]
        return row[c] if c < len(row) else ""


def _cell_lines(t):
    """A cell's lines joined: a word broken with «-» at the end of a line is glued back."""
    s = ""
    for p in (t or "").replace("\r", "").split("\n"):
        p = p.strip()
        s = s + p if (not s or s.endswith("-") and not s.endswith(" -")) else s + " " + p
    return s


def _xml_rows(xml, row_tag, cell_tag, para_tag):
    """Rows of a table in Word (.docx) or LibreOffice (.ods/.odt) XML; paragraphs inside a cell become lines."""
    import xml.etree.ElementTree as ET
    root = ET.fromstring(xml)
    local = lambda e: e.tag.rsplit("}", 1)[-1]                                  # noqa: E731
    out = []
    for tr in (e for e in root.iter() if local(e) == row_tag):
        row = []
        for tc in (e for e in tr if local(e) == cell_tag):
            rep = 1
            for k, v in tc.attrib.items():                                     # .ods: «the same cell N times»
                if k.endswith("number-columns-repeated"):
                    rep = min(int(v), 20)
            paras = [p for p in tc.iter() if local(p) == para_tag] or [tc]
            row += ["\n".join("".join(x.text or "" for x in p.iter() if local(x) in ("t", "p", "span", "s") or x is p) for p in paras)] * rep
        if any(c.strip() for c in row):
            out.append(row)
    return out


def _html_rows(text):
    import html as _h
    out = []
    for tr in re.findall(r"<tr\b.*?</tr>", text, re.S | re.I):
        cells = re.findall(r"<t[dh]\b[^>]*>(.*?)</t[dh]>", tr, re.S | re.I)
        cells = [_h.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>|</p>", "\n", c, flags=re.I))) for c in cells]
        if any(c.strip() for c in cells):
            out.append(cells)
    return out


def _text(data):
    for enc in ("utf-8-sig", "cp1251"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            pass
    return data.decode("utf-8", "replace")


def table_rows(data: bytes):
    """Whatever Khersonoblenergo publishes — .xls, .xlsx, .docx, .ods/.odt, .csv/.txt, a web page with a table, a PDF table —
    as rows of text cells. None when no table can be found in it."""
    import io
    import zipfile
    if data[:4] == b"%PDF":
        import pdfplumber
        rows = []
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages:
                for t in page.extract_tables():
                    rows += [[_cell_lines(c) for c in r] for r in t]
        w = max((len(r) for r in rows), default=0)
        return [[""] * (w - len(r)) + r for r in rows] or None   # a table continued on the next page lacks its first columns
    if data[:2] == b"PK":
        z = zipfile.ZipFile(io.BytesIO(data))
        names = set(z.namelist())
        if "word/document.xml" in names:
            return _xml_rows(z.read("word/document.xml"), "tr", "tc", "p")
        if "content.xml" in names:
            return _xml_rows(z.read("content.xml"), "table-row", "table-cell", "p")
        if any(n.startswith("xl/") for n in names):
            sh = XlsxSheet(data)
            return [[sh.cell_value(r, c) for c in range(sh.ncols)] for r in range(sh.nrows)]
        return None
    if data[:8].startswith(b"\xd0\xcf\x11\xe0"):
        sh = xlrd.open_workbook(file_contents=data).sheet_by_index(0)
        return [[sh.cell_value(r, c) for c in range(sh.ncols)] for r in range(sh.nrows)]
    t = _text(data)
    if re.search(r"<t[dr]\b", t, re.I):
        return _html_rows(t)
    import csv
    lines = [x for x in t.splitlines() if x.strip()]
    if not lines:
        return None
    try:
        dialect = csv.Sniffer().sniff("\n".join(lines[:20]), delimiters=";\t,|")
    except csv.Error:
        return None
    return list(csv.reader(io.StringIO(t), dialect))


def loose_rows(rows):
    """A table whose columns cannot be found by their titles: every row is read by what its cells look like —
    hours, a черга number, a підчерга «2.1», and the addresses (the longest text) — and set into the usual four columns."""
    out = [["Час", "Черга", "Підчерга", "Адреси"]]
    cur_q = None
    for r in rows:
        cells = [_cell_lines(str(c)).strip() for c in r if str(c or "").strip()]
        if not cells:
            continue
        addr = max(cells, key=lambda c: len(re.findall(r"[а-яіїєґА-ЯІЇЄҐ]", c)))
        if len(re.findall(r"[а-яіїєґА-ЯІЇЄҐ]", addr)) < 6:
            addr = ""
        t = q = sb = ""
        for c in cells:
            if c is addr:
                continue
            if times_in(c):
                t = c
            elif re.fullmatch(r"\D{0,12}?\d{1,2}\s*[.,]\s*\d{1,2}\.?\D{0,3}", c) and not re.fullmatch(r"\d+[.,]0+", c):
                sb = c
            elif re.fullmatch(r"\D{0,8}?\d{1,2}(?:[.,]0+)?\D{0,8}", c):
                q = c
        m = re.match(r"\s*(?:підчерга\s*)?([1-9][.,][1-9])\.?\s+(.*)", addr, re.S | re.I)
        if m and not sb:                                    # «1.1 м.Херсон …» in one cell
            sb, addr = m.group(1), m.group(2)
        if sb and not q:                                    # «2.1» without its черга: the черга is its first number
            n = SUB.search(sb).group(1)
            if n != cur_q:
                q = n
        if q:
            cur_q = re.search(r"\d+", q).group(0)
        if addr and re.match(r"^(орієнтовн|час|адрес|№)", addr, re.I):
            continue
        out.append([t, q, sb, addr])
    return out


def tell_owner_once(data, text):
    """One message to the owner per file: the check runs every 15 minutes, a broken file must not become 40 messages a day."""
    mark = Path(__file__).resolve().parent.parent / ".pdfcheck"
    sig = hashlib.sha1(data).hexdigest()[:16]
    seen = mark.read_text().split() if mark.exists() else []
    if sig in seen:
        return
    mark.write_text("\n".join((seen + [sig])[-20:]))        # several files may be tried in one check
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import watchdog
        watchdog.say(text)
    except Exception as e:  # noqa: BLE001
        print("gpv: could not tell the owner", e)


def parse(data: bytes):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if data[:4] == b"%PDF":                     # the schedule published as a PDF table
        return parse_pdf(data)
    rows = table_rows(data)
    if not rows:
        raise ValueError("no table found in the file")
    return sane(parse_any(rows))


def parse_pdf(data):
    """Three readers, from the most exact to the most tolerant: by the order of drawing (gev_parse.parse_pdf), by the places on the
    page (parse_geo), as a plain table. The result is used only if a second, differently made reading of the same file agrees with it."""
    import gev_parse
    parsed, by, errs = None, "", []
    for name, read in (("own", gev_parse.parse_pdf), ("by places", gev_parse.parse_geo), ("as a table", lambda d: parse_any(table_rows(d) or []))):
        try:
            p = sane(read(data))
            check_whole(p)
            parsed, by = p, name
            break
        except Exception as e:  # noqa: BLE001      # the PDF drawn differently: the next reader
            print(f"gpv: PDF reader «{name}» failed —", e)
            errs.append(e)
    if parsed is None:                          # a new file in a new format: the site keeps the old schedule, the owner is told at once
        if schedule_like(data):
            tell_owner_once(data, "⚠️ Херсонобленерго виклало новий файл графіка, але його не вдалося розібрати "
                                  f"({str(errs[0])[:150]}). Сайт і бот показують попередній графік. Треба виправити scripts/gev_parse.py.")
        raise ValueError("PDF read incompletely: could not parse the new file — " + str(errs[0])[:80])
    # read the same PDF a second way (as a table): if house numbers went missing, keep the old schedule and say so
    try:
        from verify_pdf import lost
        bad = lost(data, parsed)
    except Exception as e:  # noqa: BLE001
        print("gpv: cross-check skipped", e)
        bad = None
    if bad and by == "own" and same_by_places(data, parsed):    # long texts drawn over the neighbouring cells confuse only the plain table
        print("gpv: the plain table is unclear in", ", ".join(bad), "— the reading by places agrees with ours")
        bad = None
    if bad:
        msg = "; ".join(f"{k}: загублено {a}, зайвих {b}" for k, (a, b) in bad.items())
        tell_owner_once(data, "⚠️ Новий файл графіка розібрався не повністю — сайт лишив попередній графік. " + msg)
        raise ValueError("PDF read incompletely: " + msg)
    return tidy_all(parsed)


def schedule_like(data, sure=False):
    """Is this PDF a schedule at all (a page may also link «графік прийому громадян»)? A scan without any text may be one;
    sure=True: only a file with the підчерга numbers in it."""
    try:
        from pypdf import PdfReader
        import io
        t = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(data)).pages)
    except Exception:  # noqa: BLE001
        return not sure
    if len(set(re.findall(r"(?m)^\s*(?:підчерга\s*)?([1-9]\s*[.,]\s*[1-9])\s*\.?\s*$", t, re.I))) >= 4:
        return True
    return not sure and (len(t.strip()) < 50 or bool(re.search(r"підчерг|черг\w*\s+графік", t, re.I)))


def same_by_places(data, parsed):
    """The PDF read by the places on the page gives the same hours and the same house numbers in every підчерга, and no digit
    drawn in the address column is missing from the result."""
    import collections
    import io
    import gev_parse
    import pdfplumber
    from verify_pdf import nums, site_cells
    try:
        geo = gev_parse.parse_geo(data)
        if [(q["q"], q["times"]) for q in geo["queues"]] != [(q["q"], q["times"]) for q in parsed["queues"]]:
            return False
        a, b = site_cells(geo), site_cells(parsed)
        if set(a) != set(b) or any(nums(a[k]) != nums(b[k]) for k in a):
            return False
        drawn = collections.Counter()
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            for page in pdf.pages:
                xs = [c for t in page.find_tables() for r in t.rows for c in r.cells if c]
                if xs:
                    left = max(xs, key=lambda c: c[2] - c[0])[0]
                    drawn.update(c["text"] for c in page.chars if c["x0"] >= left and c["text"].isdigit() and 0 <= c["top"] <= page.height)
        got = collections.Counter(ch for t in b.values() for ch in t if ch.isdigit())
        return sum((drawn - got).values()) <= 4
    except Exception as e:  # noqa: BLE001
        print("gpv: the reading by places did not work", e)
        return False


def sane(parsed):
    """What must hold in any schedule, however it was read. A підчерга filed under a wrong черга would show people wrong hours — that is
    worse than an old schedule, so such a result is not used at all."""
    seen = set()
    mins = lambda t: int(t[:2]) * 60 + int(t[3:])  # noqa: E731
    for q in parsed["queues"]:
        if q["q"] in seen:
            raise ValueError(f"черга {q['q']} twice")
        seen.add(q["q"])
        for s in q["subs"]:
            if s["id"] in seen or "." in s["id"] and int(s["id"].split(".")[0]) != q["q"]:
                raise ValueError(f"підчерга {s['id']} is out of place (черга {q['q']})")
            seen.add(s["id"])
        busy = set()
        for a, b in q["times"]:
            a, b = mins(a), mins(b)
            b = b if b > a else b + 1440
            span = {m % 1440 for m in range(a, b, 5)}
            if a >= 1440 or b - a > 720 or busy & span:
                raise ValueError(f"impossible hours of черга {q['q']}: {q['times']}")
            busy |= span
    return parsed


def check_whole(parsed):
    """A schedule read in a new way is used only if it looks whole: every черга has hours and підчерги with addresses."""
    qs = parsed.get("queues") or []
    empty = [s["id"] for q in qs for s in q["subs"] if not s["blocks"]]
    total = sum(len(b["items"]) for q in qs for s in q["subs"] for b in s["blocks"])
    if len(qs) < 2 or empty or total < 300 or any(not q["times"] for q in qs):
        raise ValueError(f"suspicious result: {len(qs)} черг, empty {empty}, {total} addresses")


def parse_any(rows):
    """The table read by its column titles; if that fails, read row by row by what the cells look like."""
    size = lambda p: sum(len(b["items"]) for q in p["queues"] for s in q["subs"] for b in s["blocks"])  # noqa: E731
    try:
        best = parse_sheet(RowsSheet(rows))
    except Exception as e:  # noqa: BLE001
        best, err = None, e
    try:                                       # the same table read row by row: whichever keeps more addresses wins
        other = parse_sheet(RowsSheet(loose_rows(rows)))
        check_whole(other)
        if best is None or size(other) > size(best) * 1.02:
            best = other
    except Exception:  # noqa: BLE001
        pass
    if best is None:
        raise err
    return best


def parse_sheet(sh):
    cell = lambda r, c: str(sh.cell_value(r, c)).strip() if c < sh.ncols else ""

    # find the header row ("Час" | "№ черги" | ... | "Адреси") to locate columns
    is_addr = lambda v: "адрес" in v.lower() or "вулиц" in v.lower() or "населен" in v.lower()  # noqa: E731
    hdr = next((r for r in range(min(sh.nrows, 15))
                if any(is_addr(cell(r, c)) for c in range(sh.ncols))), None)
    if hdr is None:
        raise ValueError("header row with 'Адреси' not found")
    c_addr = next(c for c in range(sh.ncols) if is_addr(cell(hdr, c)))
    # columns by their titles (a new file may add a column in front or swap them); the old ГПВ layout is the fallback
    low = [cell(hdr, c).lower() for c in range(sh.ncols)]
    pick = lambda f, d: next((c for c, v in enumerate(low) if f(v)), d)  # noqa: E731
    c_sub = pick(lambda v: "підчерг" in v or "підгруп" in v, 2)
    c_q = pick(lambda v: ("черг" in v or "груп" in v) and "підчерг" not in v and "підгруп" not in v, 1)
    c_time = pick(lambda v: "час" in v or "годин" in v or "період" in v, 0)
    if len({c_time, c_q, c_sub, c_addr}) < 4:
        c_time, c_q, c_sub = 0, 1, 2

    queues, notes, q, sub = [], [], None, None
    for r in range(hdr + 1, sh.nrows):
        t, qn, sn, txt = cell(r, c_time), cell(r, c_q), cell(r, c_sub), cell(r, c_addr)
        if not (t or qn or sn or txt):
            continue
        if re.match(r"^(ПОВІДОМЛЯЄМО|Детальну|Примітка)", txt) or sn == "(*)":
            notes.append(re.sub(r"\s+", " ", txt))
            continue
        if qn:
            mq = re.fullmatch(r"\D*?(\d{1,2})(?:[.,]0+)?\D*", qn)        # «1», «1.0», «Черга 1», «1 черга»
            if not mq or SUB.search(qn) and not re.fullmatch(r"\d+[.,]0+", qn.strip()):
                continue
            n = int(mq.group(1))
            times = times_in(t)
            if not times:
                raise ValueError(f"row {r+1}: queue {qn} has no times")
            q = {"q": n, "times": times, "star": "(*)" in t, "subs": []}
            queues.append(q)
            sub = None
        if q is None:
            continue
        ms = SUB.search(sn) if sn else None                              # «1.1», «1,1», «1.1.», «Підчерга 1.1»
        if ms:
            sub = {"id": f"{int(ms.group(1))}.{int(ms.group(2))}", "blocks": []}
            q["subs"].append(sub)
        if not txt:
            continue
        if sub is None:
            sub = {"id": f"{q['q']}", "blocks": []}
            q["subs"].append(sub)
        if (re.match(r"\s*(?:м\.\s?)?Херсон\b", txt) or re.search(r"(?:^|[\s;])с\.\s?[А-ЯІЇЄ][а-яіїє’']+", txt)):
            from gev_parse import blocks as _pdf_blocks   # «м.Херсон …; с.Чорнобаївка …»: written like the PDF — read like it
            sub["blocks"] += _pdf_blocks(re.sub(r"\s+", " ", txt))
            continue
        m = DISTRICT.match(txt)
        if m:
            label, body = pretty_district(m.group(1)), txt[m.end():]
        else:
            label, body = "Херсон", re.sub(r"^Херсон[\s,]*", "", txt)
        items = [re.sub(r"\s+", " ", x).strip(" ,;") for x in SPLIT.split(body)]
        items = [x for x in items if x]
        if items:
            sub["blocks"].append({"d": label, "items": items})

    if len(queues) < 2 or not all(qq["subs"] for qq in queues):
        raise ValueError(f"parsed only {len(queues)} queues — format changed?")
    return tidy_all({"queues": queues, "note": notes})


def announced(root):
    """What ХМВА announced for today and tomorrow (news.json): [(підчерга, from, to)]."""
    try:
        nj = json.loads((root / "news.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return []
    return [(s_, it["from"], it["to"]) for p in nj.get("posts", []) + (nj.get("next") or {}).get("posts", []) if not p.get("cancel")
            for it in p.get("items") or [] for s_ in it.get("subs") or [] if "." in s_]


def fits(parsed, said):
    """How many announced outages lie inside the hours this schedule gives to that підчерга. In 21–30.12.2026 all of them did
    (except six on one day), and with a schedule out of use only about half: a good judge of which file is in force."""
    mins = lambda t: int(t[:2]) * 60 + int(t[3:])  # noqa: E731
    win = {}
    for q in parsed.get("queues", []):
        w = []
        for a, b in q.get("times", []):
            a, b = mins(a), mins(b)
            w.append((a, b if b > a else b + 1440))
        win.update({x["id"]: w for x in q.get("subs", [])})
    n = 0
    for s_, a, b in said:
        a, b = mins(a), mins(b)
        b = b if b > a else b + 1440
        n += any(x + d <= a and b <= y + d for x, y in win.get(s_, []) for d in (-1440, 0, 1440))
    return n


def is_pdf(src):
    return str(src or "").lower().endswith(".pdf")


def use_new(parsed, out, pdf, root=None):
    """Is the file that came the schedule in force? ХМВА's announcements decide: a table they clearly contradict, while the one in use
    fits them, waits aside (next.json) and is judged again at every check. A file of the other kind (Excel ↔ PDF: Khersonoblenergo has
    kept two different tables at once) is used only when the announcements speak for it, or the owner said so (mode.json)."""
    root = root or Path(__file__).resolve().parent.parent
    try:
        if pdf and json.loads((root / "mode.json").read_text(encoding="utf-8")).get("mode") == "pdf":
            return True
    except Exception:  # noqa: BLE001
        pass
    try:
        cur = json.loads(out.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return True
    ids = lambda d: {x["id"] for q in d.get("queues", []) for x in q.get("subs", [])}  # noqa: E731
    hours = lambda d: [(q["q"], [list(t) for t in q["times"]]) for q in d.get("queues", [])]  # noqa: E731
    have, new, said = ids(cur), ids(parsed), announced(root)
    if have == new and hours(cur) == hours(parsed):
        return True                              # the same numbers and hours: at most the lists of addresses were corrected
    n, old_ok, new_ok = len(said), fits(cur, said), fits(parsed, said)
    print(f"gpv: announcements inside the hours — schedule in use {old_ok}/{n}, the new file {new_ok}/{n}")
    if is_pdf(cur.get("source")) == pdf:
        return not (n >= 6 and (old_ok - new_ok) / n > 0.3)
    hint = ({s_ for s_, _, _ in said} - have) & new
    if not hint and not (n >= 4 and new_ok >= old_ok and new_ok / n > 0.5):
        return False
    print("gpv: ХМВА announces by the other table", sorted(hint), "— switching to it")
    try:                                         # the owner hears about it first, in Telegram
        import watchdog
        watchdog.say("🔄 Оголошення ХМВА йдуть уже за іншим файлом Херсонобленерго" + (" (підчерги " + ", ".join(sorted(hint)) + ")" if hint else "") +
                     f". Сайт і бот переходять на нього ({len(parsed['queues'])} черг). Збережені адреси на сайті перерахуються самі, "
                     "підписникам бот напише тихо.")
    except Exception as e:  # noqa: BLE001
        print("gpv: could not tell the owner", e)
    return True


TABLE = re.compile(r"\.(?:xlsx?|docx|od[st]|csv)$", re.I)
# the schedule as a PDF: by its file name (Latin or Ukrainian) or by the words of the link
NAMED = re.compile(r"grafik|gpv|gev|ekstren|vidkl|cherg|графік|черг|екстрен|відключ|гпв|гев", re.I)


def page_links(page, t):
    """The files of a page that may be the schedule: tables first, then PDFs named like it."""
    import html as _h
    tables, pdfs = [], []
    for href, text in re.findall(r"""<a\b[^>]*?href=["']([^"']+)["'][^>]*>(.*?)</a>""", t, re.S | re.I):
        u = urllib.parse.urljoin(page, _h.unescape(href).strip())
        path = urllib.parse.unquote(urllib.parse.urlsplit(u).path)
        if TABLE.search(path):
            tables.append(u)
        elif path.lower().endswith(".pdf") and NAMED.search(path.rsplit("/", 1)[-1] + " " + _h.unescape(re.sub(r"<[^>]+>", " ", text))):
            pdfs.append(u)
    return tables + pdfs


def candidates():
    """The usual address first; if Khersonoblenergo renamed or moved the file, find it on their pages."""
    yield URL
    seen = {URL}
    for page in ("https://ksoe.com.ua/disconnection/", "https://ksoe.com.ua/disconnection/schedule/"):
        try:
            req = urllib.request.Request(page, headers={"User-Agent": "Mozilla/5.0 (gpv-grafik updater)"})
            t = urllib.request.urlopen(req, timeout=40).read().decode("utf-8", "replace")
        except Exception:  # noqa: BLE001
            continue
        for u in page_links(page, t)[:8]:
            if u not in seen:
                seen.add(u)
                yield u
    u = "https://ksoe.com.ua/statics/web/files/grafik_ekstrennih_vidkljuchen.pdf"
    if u not in seen:
        yield u


def fetch(u):
    """(the file, Last-Modified) or None when it is not a file with a table."""
    req = urllib.request.Request(urllib.parse.quote(u, safe=":/?&=%#"), headers={"User-Agent": "Mozilla/5.0 (gpv-grafik updater)"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = resp.read()
    ok = data[:8].startswith(b"\xd0\xcf\x11\xe0") or data[:2] == b"PK" or data[:4] == b"%PDF" or \
        u.lower().endswith(".csv") and re.search("черг|підчерг".encode(), data[:20000])
    return (data, resp.headers.get("Last-Modified")) if ok else None


def download():
    """The files one after another until one of them is read as a schedule: another table on the page (a form, a price list) or a broken
    file does not stop the search. → (data, Last-Modified, address, parsed, what went wrong with a file that looked like the schedule)."""
    err = trouble = None
    for u in candidates():
        try:
            got = fetch(u)
        except Exception as e:  # noqa: BLE001
            err = e
            continue
        if not got:
            continue
        try:
            parsed = parse(got[0])
        except Exception as e:  # noqa: BLE001
            print("gpv: not read as a schedule:", u, "—", e)
            err = e
            if got[0][:4] != b"%PDF" and re.search(r"gpv|gev|grafik|графік|черг", urllib.parse.unquote(u), re.I):
                tell_owner_once(got[0], f"⚠️ Херсонобленерго виклало файл графіка, який не вдалося розібрати ({urllib.parse.unquote(u)}: {str(e)[:120]}). "
                                        "Якщо є інший файл графіка, сайт бере його; якщо ні — показує попередній графік.")
                trouble = trouble or f"file read incompletely: {str(e)[:120]}"
            elif got[0][:4] == b"%PDF" and schedule_like(got[0], sure=True):
                trouble = trouble or str(e)
            continue
        if u != URL:
            print("gpv: schedule taken from", u)
        return (*got, u, parsed, trouble)
    raise SystemExit(trouble or f"Файл графіка недоступний: {err}")


def spell_check(data, parsed, out):
    """Every street spelling people used (queries.json) that finds a street with the schedule in use must find one in the new file
    too. Many lost → the new file was read badly: keep the old schedule and tell the owner. A few lost → only tell (streets can go)."""
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import spell
        prev = json.loads(out.read_text(encoding="utf-8")) if out.exists() else None
        if not prev or not prev.get("queues"):
            return
        lost, n = spell.regress(parsed, prev)
        rn = spell.learn_renames(parsed, prev) if lost else {}
        if rn:                                   # streets renamed in the file: old spellings now lead to the new names
            lost, n = spell.regress(parsed, prev)
            tell_owner_once(data, "ℹ️ У новому файлі графіка перейменовано вулиці: " +
                            "; ".join(f"{o} → {nn}" for o, nn in list(rn.items())[:10]) +
                            ". Сайт і бот уже знаходять їх і за старими назвами — нічого робити не треба.")
    except Exception as e:  # noqa: BLE001
        print("gpv: spelling check skipped", e)
        return
    if not lost:
        print(f"gpv: spelling check ok ({n} spellings)")
        return
    names = ", ".join(lost[:15]) + ("…" if len(lost) > 15 else "")
    if len(lost) >= max(10, n * 0.03):
        tell_owner_once(data, f"⚠️ Новий файл графіка: {len(lost)} з {n} вулиць, які шукають люди, у ньому не знаходяться ({names}). "
                              "Схоже, файл розібрано не повністю — сайт і бот лишили попередній графік. Треба перевірити scripts/gev_parse.py.")
        raise ValueError(f"new file read incompletely: {len(lost)} of {n} street spellings lost")
    tell_owner_once(data, f"ℹ️ У новому файлі графіка не знайшлися вулиці: {names}. Можливо, Херсонобленерго їх прибрало або перейменувало — "
                          "робити нічого не треба: якщо люди почнуть писати нову назву, бот вивчить її сам і покаже вам з кнопкою «Скасувати».")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()

    last_mod, src, trouble = None, URL, None
    if a.file:
        data = Path(a.file).read_bytes()
        if data[:4] == b"%PDF":
            src = "https://ksoe.com.ua/statics/web/files/grafik_ekstrennih_vidkljuchen.pdf"
        parsed = parse(data)
    else:
        data, last_mod, src, parsed, trouble = download()

    out = Path(a.out)
    try:
        same = json.loads(out.read_text(encoding="utf-8")).get("sha") == hashlib.sha256(
            json.dumps(parsed, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
    except Exception:  # noqa: BLE001
        same = False
    if same and trouble:                         # the schedule in use is still there, but beside it lies a new file nobody could read
        raise ValueError(trouble)
    nxt = out.parent / "next.json"
    if not same and not a.file and not use_new(parsed, out, data[:4] == b"%PDF"):
        # keep the new table aside: the page shows «in the new file your підчерга is …» next to the one in use
        core_n = hashlib.sha256(json.dumps(parsed, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
        try:
            old_n = json.loads(nxt.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            old_n = {}
        if old_n.get("sha") != core_n:
            kyiv = datetime.timezone(datetime.timedelta(hours=2))
            nxt.write_text(json.dumps(dict(parsed, sha=core_n, source=src, updated=old_n.get("updated") if old_n.get("sha") == core_n else
                                           datetime.datetime.now(kyiv).strftime("%d.%m.%Y %H:%M")), ensure_ascii=False), encoding="utf-8")
            print("next.json: the new table saved aside")
            tell_owner_once(data, "ℹ️ Херсонобленерго виклало новий файл графіка, але оголошення ХМВА поки йдуть за попереднім. Сайт і бот "
                                  "лишають чинний графік, а новий показують поруч. Щойно оголошення підуть за новим, сайт перейде на нього сам.")
        print("no change: the new table is not used yet (ХМВА still announces by the current numbers)")
        return
    if not same:
        spell_check(data, parsed, out)
    if nxt.exists():
        nxt.write_text('{"none":true}\n', encoding="utf-8")  # keep HTTP 200 so the site gets no 404
    core = json.dumps(parsed, ensure_ascii=False, sort_keys=True)
    sha = hashlib.sha256(core.encode()).hexdigest()[:16]

    if out.exists():
        try:
            if json.loads(out.read_text(encoding="utf-8")).get("sha") == sha:
                print("no change")
                return
        except json.JSONDecodeError:
            pass

    kyiv = datetime.timezone(datetime.timedelta(hours=2))  # display only
    fsha = hashlib.sha256(data).hexdigest()[:16]     # the file itself: the same file read better is not «Херсонобленерго оновило»
    try:
        prev = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    except Exception:  # noqa: BLE001
        prev = {}
    parsed.update({
        "sha": sha,
        "fsha": fsha,
        "updated": prev.get("updated") if prev.get("fsha") == fsha and prev.get("updated") else
                   datetime.datetime.now(kyiv).strftime("%d.%m.%Y %H:%M"),
        "source": src,
        "source_modified": last_mod,
    })
    out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(parsed, ensure_ascii=False)
    out.write_text(text, encoding="utf-8")
    # keep the schedule built into the page in step, so it shows instantly even on a slow connection
    page = out.parent / "index.html"
    if page.exists():
        html = page.read_text(encoding="utf-8")
        new, n = re.subn(r"/\*EMB\*/.*?/\*EMB\*/", lambda m: "/*EMB*/" + text.replace("</", "<\\/") + "/*EMB*/", html, count=1, flags=re.S)
        if n == 1:
            page.write_text(new, encoding="utf-8")
    print(f"updated: {len(parsed['queues'])} queues, sha {sha}")


FAIL_MARK = Path(__file__).resolve().parent.parent / ".gpv_fail"   # read by save.sh: this check did not get the file

if __name__ == "__main__":
    FAIL_MARK.unlink(missing_ok=True)
    try:
        main()
    except (Exception, SystemExit) as e:  # keep the old data.json, make the run fail visibly
        if isinstance(e, SystemExit) and e.code in (0, None):
            raise
        print(f"ERROR: {e}", file=sys.stderr)
        if "--file" not in sys.argv:
            FAIL_MARK.write_text(str(e)[:200], encoding="utf-8")
        sys.exit(1)
