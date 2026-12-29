"""Whatever format Khersonoblenergo publishes, the schedule must come out the same: the current schedule is written as .xlsx and as
.xls (the old ГПВ layout: Час | № черги | № підчерги | Адреси) and read back by gpv_update.parse(); every street spelling people used
must still find its street (spell.regress). The PDF itself is read by the same parse(). Run: python scripts/test_formats.py"""
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gpv_update  # noqa: E402
import spell  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
bad = []
OLD = spell.Resolver(data)                           # the current schedule: read once, compared with every variant


def rows():
    yield ["Графік погодинних відключень", "", "", ""]
    yield ["Час", "№ черги", "№ підчерги", "Адреси"]
    for q in data["queues"]:
        t = ", ".join(f"{a}-{b}" for a, b in q["times"])
        first = True
        for s in q["subs"]:
            sfirst = True
            for bl in s["blocks"]:
                pre = bl["d"] + ": " if bl["d"] and bl["d"] != "Херсон" and ":" not in bl["items"][0] else ""
                txt = pre + "; ".join(bl["items"])
                yield [t if first else "", str(q["q"]) if first else "", s["id"] if sfirst else "", txt]
                first = sfirst = False


def compare(parsed, label):
    if len(parsed["queues"]) != len(data["queues"]):
        bad.append(f"{label}: {len(parsed['queues'])} черг замість {len(data['queues'])}")
    lost, n = spell.regress(parsed, data, old=OLD)
    if lost:
        bad.append(f"{label}: {len(lost)} з {n} вулиць не знаходяться: {lost[:8]}")
    a = {s["id"] for q in data["queues"] for s in q["subs"]}
    b = {s["id"] for q in parsed["queues"] for s in q["subs"]}
    if a != b:
        bad.append(f"{label}: підчерги {sorted(a ^ b)}")


try:
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in rows():
        ws.append(r)
    buf = io.BytesIO()
    wb.save(buf)
    compare(gpv_update.parse(buf.getvalue()), "xlsx")
except ImportError:
    print("(openpyxl not installed: xlsx skipped)")
try:
    import xlwt
    wb = xlwt.Workbook()
    ws = wb.add_sheet("ГПВ")
    for i, r in enumerate(rows()):
        for j, v in enumerate(r):
            ws.write(i, j, v)
    buf = io.BytesIO()
    wb.save(buf)
    compare(gpv_update.parse(buf.getvalue()), "xls")
except ImportError:
    print("(xlwt not installed: xls skipped)")
try:
    import openpyxl
    # a new layout: an extra «№» column in front, and the address column before the times
    wb = openpyxl.Workbook()
    ws = wb.active
    for i, r in enumerate(rows()):
        t, qn, sn, a = r
        ws.append([str(i) if i > 1 else ("№ з/п" if i == 1 else ""), qn, sn, a, t] if i else ["", r[0], "", "", ""])
    ws.cell(2, 2).value, ws.cell(2, 3).value, ws.cell(2, 4).value, ws.cell(2, 5).value = "№ черги", "№ підчерги", "Адреси", "Час відключення"
    buf = io.BytesIO()
    wb.save(buf)
    compare(gpv_update.parse(buf.getvalue()), "xlsx з іншим порядком колонок")
except ImportError:
    pass
pdf = ROOT / "gev.pdf"
if pdf.exists() and str(data.get("source", "")).lower().endswith(".pdf"):
    compare(gpv_update.parse(pdf.read_bytes()), "pdf")
print("formats: all OK" if not bad else "formats: FAIL\n  " + "\n  ".join(bad))
sys.exit(1 if bad else 0)
