"""A new schedule file written differently must still be read whole, and every street people searched must still be found.
The current schedule is written as .xlsx in many ways Khersonoblenergo might use (other headers, «Черга 1», «1.1.», hours with a
long dash or «з … до …», Latin look-alike letters, «вул.», odd spaces); and with two streets renamed — the old names must lead to
the new ones (learned.json). Run: python scripts/test_newfile.py"""
import io
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import gpv_update  # noqa: E402
import spell  # noqa: E402

try:
    import openpyxl
except ImportError:
    print("(openpyxl not installed: skipped)")
    sys.exit(0)

ROOT = Path(__file__).resolve().parent.parent
data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
bad = []
tmp = Path(tempfile.mkdtemp())
addr.LEARNED = tmp / "learned.json"                  # never touch the real learned.json
addr.LEARNED.write_text('{"aliases": {}}', encoding="utf-8")
OLD = spell.Resolver(data)                           # the current schedule: read once, compared with every variant


def rows(H=("Час", "№ черги", "№ підчерги", "Адреси"), tf=lambda a, b: f"{a}-{b}", qf=str, sf=lambda s: s, itf=lambda x: x,
         sep="; ", pref=lambda d: d + ": "):
    yield ["Графік погодинних відключень", "", "", ""]
    yield list(H)
    for q in data["queues"]:
        t = ", ".join(tf(a, b) for a, b in q["times"])
        first = True
        for s in q["subs"]:
            sfirst = True
            for bl in s["blocks"]:
                pre = pref(bl["d"]) if bl["d"] and bl["d"] != "Херсон" and ":" not in bl["items"][0] else ""
                yield [t if first else "", qf(q["q"]) if first else "", sf(s["id"]) if sfirst else "", pre + sep.join(itf(x) for x in bl["items"])]
                first = sfirst = False


def xlsx(rs):
    wb = openpyxl.Workbook()
    ws = wb.active
    for r in rs:
        ws.append(r)
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


def check(label, rs):
    try:
        p = gpv_update.parse(xlsx(rs))
    except Exception as e:  # noqa: BLE001
        bad.append(f"{label}: не розібрано — {e}")
        return None
    lost, n = spell.regress(p, data, old=OLD)
    subs = lambda d: {s["id"] for q in d["queues"] for s in q["subs"]}  # noqa: E731
    hours = lambda d: [[list(x) for x in q["times"]] for q in d["queues"]]  # noqa: E731
    if lost:
        bad.append(f"{label}: {len(lost)} з {n} вулиць не знаходяться: {lost[:6]}")
    if subs(p) != subs(data):
        bad.append(f"{label}: підчерги {sorted(subs(p) ^ subs(data))[:6]}")
    if hours(p) != hours(data):
        bad.append(f"{label}: години не ті")
    return p


LAT = str.maketrans("аеіорс", "aeiopc")
check("як зараз", rows())
check("апострофи ’", rows(itf=lambda x: x.replace("'", "’")))
check("латинські літери в словах", rows(itf=lambda x: x[:3] + x[3:6].translate(LAT) + x[6:]))
check("«вул.» і мала літера", rows(itf=lambda x: "вул. " + x[0].lower() + x[1:]))
check("пробіли, NBSP, переноси", rows(itf=lambda x: x.replace(" ", "  ").replace(" ", "\u00a0", 1), sep=";\n"))
check("район у дужках", rows(pref=lambda d: f"Херсон ({d}): "))
check("інші заголовки", rows(H=("Години відключення", "Група", "Підгрупа", "Перелік адрес")))
check("час «0:00 – 3:00»", rows(tf=lambda a, b: re.sub(r"^0(\d)", r"\1", a) + " – " + re.sub(r"^0(\d)", r"\1", b)))
check("час «з 00:00 до 03:00»", rows(tf=lambda a, b: f"з {a} до {b}"))
check("час «00.00-03.00»", rows(tf=lambda a, b: f"{a.replace(':', '.')}-{b.replace(':', '.')}"))
check("«Черга 1»", rows(qf=lambda n: f"Черга {n}"))
check("«1 черга»", rows(qf=lambda n: f"{n} черга"))
check("«1.1.»", rows(sf=lambda s: s + "."))
check("«Підчерга 1.1»", rows(sf=lambda s: "Підчерга " + s))
check("«1,1»", rows(sf=lambda s: s.replace(".", ",")))

# two streets renamed in the new file: the old names (and how people typed them) must lead to the new ones
ren = lambda x: re.sub(r"^Перекопська(?=\s+\d)", "Райдужна Перша", x)  # noqa: E731
p = gpv_update.parse(xlsx(rows(itf=ren)))
rn = spell.learn_renames(p, data)
if rn != {"Перекопська": "Райдужна Перша"}:
    bad.append(f"перейменування не розпізнано: {rn}")
dp = tmp / "data.json"
dp.write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
addr.DATA = dp
for q, want in (("Перекопська 146", "5.1"), ("Перекопська 160", "6.2"), ("Райдужна Перша 160", "6.2")):
    r = addr.find_any(q, sentence=True)
    if (r or {}).get("sub") != want:
        bad.append(f"після перейменування «{q}» → {(r or {}).get('sub')}, а має бути {want}")

for b in bad:
    print("✗", b)
print("new file:", "all OK" if not bad else f"{len(bad)} problem(s)")
sys.exit(1 if bad else 0)
