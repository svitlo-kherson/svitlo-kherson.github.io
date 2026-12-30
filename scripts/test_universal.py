"""The schedule reader must cope with whatever Khersonoblenergo publishes next. The current schedule is written as Word (.docx),
LibreOffice (.ods, .odt), .csv (comma, «;», tab; UTF-8 and Windows-1251), a web page with a table, and spreadsheets laid out
differently (other titles, columns swapped, no titles at all, no черга column, the підчерга written inside the address cell).
Every one must give the same черги, підчерги and streets. The PDF must read the same when its own reader fails (it is then read
as a table). A file with no schedule in it must fail, so the site keeps the old schedule. Run: python scripts/test_universal.py"""
import io
import json
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpv_update  # noqa: E402
import spell  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
N = sum(len(b["items"]) for q in data["queues"] for s in q["subs"] for b in s["blocks"])
bad = []
OLD = spell.Resolver(data)                           # the current schedule: read once, compared with every variant


def rows(head=("Час", "№ черги", "№ підчерги", "Адреси"), title=True):
    if title:
        yield ["Графік відключень", "", "", ""]
    if head:
        yield list(head)
    for q in data["queues"]:
        t = ", ".join(f"{a}-{b}" for a, b in q["times"])
        first = True
        for s in q["subs"]:
            sfirst = True
            for bl in s["blocks"]:
                pre = bl["d"] + ": " if bl["d"] and bl["d"] != "Херсон" and ":" not in bl["items"][0] else ""
                yield [t if first else "", str(q["q"]) if first else "", s["id"] if sfirst else "", pre + "; ".join(bl["items"])]
                first = sfirst = False


def compare(parsed, label):
    if len(parsed["queues"]) != len(data["queues"]):
        bad.append(f"{label}: {len(parsed['queues'])} черг замість {len(data['queues'])}")
    a = {s["id"] for q in data["queues"] for s in q["subs"]}
    b = {s["id"] for q in parsed["queues"] for s in q["subs"]}
    if a != b:
        bad.append(f"{label}: підчерги {sorted(a ^ b)}")
    if [q["times"] for q in parsed["queues"]] != [[tuple(t) for t in q["times"]] for q in data["queues"]]:
        bad.append(f"{label}: години не ті")
    n = sum(len(b["items"]) for q in parsed["queues"] for s in q["subs"] for b in s["blocks"])
    if abs(n - N) > N * 0.01:
        bad.append(f"{label}: {n} адрес замість {N}")
    lost, k = spell.regress(parsed, data, old=OLD)
    if lost:
        bad.append(f"{label}: {len(lost)} з {k} вулиць не знаходяться: {lost[:6]}")


def run(label, blob):
    try:
        compare(gpv_update.parse(blob), label)
    except Exception as e:  # noqa: BLE001
        bad.append(f"{label}: {type(e).__name__} {str(e)[:120]}")


def docx(rs):
    body = "".join("<w:tr>" + "".join(
        "<w:tc>" + "".join(f"<w:p><w:r><w:t>{escape(line)}</w:t></w:r></w:p>" for line in (c.split("\n") or [""])) + "</w:tc>"
        for c in r) + "</w:tr>" for r in rs)
    xml = ('<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
           f"<w:body><w:p><w:r><w:t>Графік</w:t></w:r></w:p><w:tbl>{body}</w:tbl></w:body></w:document>")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


def odf(rs, kind):
    cells = "".join("<table:table-row>" + "".join(
        f"<table:table-cell><text:p>{escape(c)}</text:p></table:table-cell>" if c else
        '<table:table-cell table:number-columns-repeated="1"/>' for c in r) + "</table:table-row>" for r in rs)
    xml = ('<?xml version="1.0" encoding="UTF-8"?><office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
           'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">'
           f'<office:body><office:{kind}><table:table table:name="Аркуш1">{cells}</table:table></office:{kind}></office:body></office:document-content>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument." + kind)
        z.writestr("content.xml", xml)
    return buf.getvalue()


def csv_(rs, sep, enc):
    import csv
    s = io.StringIO()
    csv.writer(s, delimiter=sep).writerows(rs)
    return s.getvalue().encode(enc)


def html(rs):
    tr = "".join("<tr>" + "".join(f"<td>{escape(c)}</td>" for c in r) + "</tr>" for r in rs)
    return f"<!doctype html><html><body><h1>Графік</h1><table class='t'>{tr}</table><p>Херсонобленерго</p></body></html>".encode()


def xlsx(rs):
    import openpyxl
    wb = openpyxl.Workbook()
    for r in rs:
        wb.active.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


R = list(rows())
run("Word .docx", docx(R))
run("LibreOffice .ods", odf(R, "spreadsheet"))
run("LibreOffice .odt", odf(R, "text"))
run("csv «;» UTF-8", csv_(R, ";", "utf-8-sig"))
run("csv «,» Windows-1251", csv_(R, ",", "cp1251"))
run("txt з табуляцією", csv_(R, "\t", "utf-8"))
run("сторінка з таблицею", html(R))
try:
    run("xlsx: інші заголовки", xlsx(rows(("Години", "Група", "Підгрупа", "Перелік адрес"))))
    run("xlsx: колонки переставлені", xlsx([[r[3], r[2], r[0], r[1]] for r in rows()]))
    run("xlsx: без заголовків", xlsx(list(rows(head=None, title=False))))
    run("xlsx: без колонки черг", xlsx([[r[0], r[2], r[3]] for r in rows()]))
    run("xlsx: підчерга в клітинці з адресою", xlsx([[r[0], r[1], (r[2] + " " + r[3]).strip()] for r in rows(head=None)]))
except ImportError:
    print("(openpyxl not installed: xlsx variants skipped)")

# the PDF, if its own reader fails on a new drawing: read as a table, it must give exactly the same schedule
pdf = ROOT / "gev.pdf"
if pdf.exists():
    import gev_parse
    raw = pdf.read_bytes()
    own = gpv_update.parse(raw)
    keep = gev_parse.parse_pdf
    gev_parse.parse_pdf = lambda b: (_ for _ in ()).throw(ValueError("new drawing"))
    try:
        alt = gpv_update.parse(raw)
        flat = lambda p: sorted((s["id"], b["d"], it) for q in p["queues"] for s in q["subs"] for b in s["blocks"] for it in b["items"])  # noqa: E731
        if [(q["q"], q["times"]) for q in alt["queues"]] != [(q["q"], q["times"]) for q in own["queues"]]:
            bad.append("PDF без власного розбору: години або черги не ті")
        if flat(alt) != flat(own):
            bad.append(f"PDF як таблиця: {len(set(flat(own)) ^ set(flat(alt)))} розбіжностей")
    except Exception as e:  # noqa: BLE001
        bad.append(f"PDF як таблиця: {e}")
    finally:
        gev_parse.parse_pdf = keep

# no schedule in it → an error (the site keeps the old schedule), never an empty or half schedule
gpv_update.tell_owner_once = lambda *a, **k: None
half = list(rows())[: len(R) // 3]
for label, blob in (("порожній Word", docx([["Оголошення", "Шановні споживачі"]])), ("сторінка без таблиці", b"<html><p>404</p></html>"),
                    ("сміття", bytes(range(256)) * 20), ("третина графіка", csv_(half, ";", "utf-8")),
                    ("таблиця без годин", csv_([[r[1], r[2], r[3]] for r in rows(head=("", "Черга", "Підчерга", "Адреси"), title=False)], ";", "utf-8"))):
    try:
        p = gpv_update.parse(blob)
        gpv_update.check_whole(p)
        bad.append(f"{label}: прочиталося як графік ({len(p['queues'])} черг)")
    except Exception:  # noqa: BLE001
        pass

# streets must not silently go: a new file that lost many streets people search is refused, a few are only reported
drop = json.loads(json.dumps(data))
for q in drop["queues"]:
    for s in q["subs"]:
        for b in s["blocks"]:
            b["items"] = b["items"][::2]
lost, k = spell.regress(drop, data, old=OLD)
if len(lost) < max(10, k * 0.03):
    bad.append(f"пів файлу пропало, а захист не спрацював: {len(lost)} з {k}")

print("\n".join(bad) if bad else "universal: all OK")
sys.exit(1 if bad else 0)
