"""The schedule and the announcements without anybody watching: every real file Khersonoblenergo published in December 2026 is read whole
(scripts/samples: 10.12 — several cells in one підчерга, «5,1»; 14.12 — texts drawn over each other, a черга cut by the end of a page),
the two PDF readers agree, a підчерга under a wrong черга is never used, a file that contradicts ХМВА's announcements waits aside,
a renamed file is found, and the owner hears when a source goes quiet. Run: python scripts/test_sources.py"""
import datetime
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gev_parse  # noqa: E402
import gpv_update as g  # noqa: E402
import news  # noqa: E402
import watchdog as w  # noqa: E402
from verify_pdf import site_cells  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
bad, told = [], []
real_tell = g.tell_owner_once
g.tell_owner_once = lambda data, text: told.append(text)
w.say = told.append


def check(name, cond, got=""):
    if not cond:
        bad.append(f"{name} {got}")


def refused(name, f):
    try:
        f()
        bad.append(name + ": прийнято")
    except (ValueError, SystemExit):
        pass


# 1) the real files
T = lambda *a: [tuple(x.split("-")) for x in a]  # noqa: E731
size = lambda p: (len(p["queues"]), sum(len(q["subs"]) for q in p["queues"]), sum(len(b["items"]) for q in p["queues"] for s in q["subs"] for b in s["blocks"]))  # noqa: E731
for name, want, q4 in (("2026-12-10", (5, 13, 884), T("00:00-03:00", "06:00-09:00", "12:00-15:00", "18:00-21:00")),
                       ("2026-12-14", (6, 19, 1118), T("01:00-04:00", "10:00-13:00", "19:00-22:00")),
                       ("2026-12-15", (6, 19, 1151), T("01:00-04:00", "10:00-13:00", "19:00-22:00"))):
    raw = (ROOT / "scripts" / "samples" / f"ksoe-{name}.pdf").read_bytes()
    try:
        p = g.parse(raw)
        check(name, size(p) == want, size(p))
        check(name + " години 4 черги", p["queues"][3]["times"] == q4, p["queues"][3]["times"])
    except Exception as e:  # noqa: BLE001
        bad.append(f"{name}: {e}")
pdf = ROOT / "gev.pdf"
if pdf.exists():
    raw = pdf.read_bytes()
    own, geo = gev_parse.parse_pdf(raw), gev_parse.parse_geo(raw)
    check("два способи читання PDF дають одне", site_cells(own) == site_cells(geo) and [q["times"] for q in own["queues"]] == [q["times"] for q in geo["queues"]])

# 2) impossible schedules are not used
q = lambda n, times, *subs: {"q": n, "times": times, "star": False, "subs": [{"id": s, "blocks": [{"d": "Херсон", "items": ["Садова 1"]}]} for s in subs]}  # noqa: E731
A, B = T("00:00-03:00", "12:00-15:00"), T("03:00-06:00", "15:00-18:00")
g.sane({"queues": [q(1, A, "1.1", "1.2"), q(2, T("21:00-00:00", "03:00-06:00"), "2.1")]})
g.sane({"queues": [q(1, T("22:00-01:00"), "1.1"), q(2, T("21:00-24:00"), "2.1")]})
refused("підчерга в чужій черзі", lambda: g.sane({"queues": [q(1, A, "1.1", "2.1")]}))
refused("черга двічі", lambda: g.sane({"queues": [q(1, A, "1.1"), q(1, B, "1.2")]}))
refused("години накладаються", lambda: g.sane({"queues": [q(1, T("00:00-03:00", "02:00-05:00"), "1.1")]}))
refused("18 годин поспіль", lambda: g.sane({"queues": [q(1, T("00:00-18:00"), "1.1")]}))

# 3) which file is in force: the announcements decide
tmp = Path(tempfile.mkdtemp())
OUT = tmp / "data.json"


def force(cur, src, new, pdf, items):
    OUT.write_text(json.dumps(dict(cur, source=src)), encoding="utf-8")
    (tmp / "news.json").write_text(json.dumps({"posts": [{"items": [{"subs": [s], "from": a, "to": b} for s, a, b in items]}]}), encoding="utf-8")
    return g.use_new(new, OUT, pdf, root=tmp)


old = {"queues": [q(1, A, "1.1", "1.2"), q(2, B, "2.1", "2.2")]}
new = {"queues": [q(1, B, "1.1", "1.2"), q(2, A, "2.1", "2.2")]}
more = {"queues": [q(1, B, "1.1", "1.2"), q(2, A, "2.1", "2.2", "2.3")]}
by_old = [("1.1", "00:30", "03:00"), ("1.2", "12:00", "15:00"), ("2.1", "03:00", "06:00"), ("2.2", "15:10", "17:00")] * 2
by_new = [("2.1", "00:30", "03:00"), ("2.2", "12:00", "15:00"), ("1.1", "03:00", "06:00"), ("1.2", "15:10", "17:00")] * 2
P, X = "https://k/f.pdf", "https://k/gpv.xls"
for name, args, want in (("новий PDF, оголошень немає", (old, P, new, True, []), True),
                         ("новий PDF, оголошення за старим", (old, P, new, True, by_old), False),
                         ("новий PDF, оголошення за новим", (old, P, new, True, by_new), True),
                         ("Excel поруч із чинним PDF, оголошень немає", (old, P, new, False, []), False),
                         ("Excel, оголошення за чинним PDF", (old, P, new, False, by_old), False),
                         ("Excel, оголошення за ним", (old, P, new, False, by_new), True),
                         ("той самий графік у Excel", (old, P, json.loads(json.dumps(old)), False, []), True),
                         ("PDF з підчергою, якої в Excel немає", (old, X, more, True, [("2.3", "00:00", "03:00")]), True)):
    got = force(*args)
    check(name, got == want, got)
check("нічний час", g.fits({"queues": [q(5, T("22:00-01:00"), "5.1")]}, [("5.1", "22:00", "01:00"), ("5.1", "00:10", "01:00"), ("5.1", "01:00", "02:00")]) == 2)

# 4) the file renamed on the page, among other files; one broken file does not stop the search
page = """<a href='/files/tarif.xlsx'>Тарифи</a> <a class="b" href="/files/%D0%93%D1%80%D0%B0%D1%84%D1%96%D0%BA%202027.pdf">Завантажити</a>
<a href="/files/zvit.pdf">Звіт</a> <a href="/files/123.pdf?v=2"><b>Черги</b> екстрених відключень</a>"""
got = g.page_links("https://ksoe.com.ua/disconnection/", page)
check("файли на сторінці", [x.rsplit("/", 1)[1][:9] for x in got] == ["tarif.xls", "%D0%93%D1", "123.pdf?v"], got)
cur_pdf = (ROOT / "scripts" / "samples" / "ksoe-2026-12-15.pdf").read_bytes()
files = {"https://k/a.xlsx": b"PK\x03\x04 broken", "https://k/b.pdf": cur_pdf}
g.candidates, g.fetch = lambda: iter(files), lambda u: (files[u], None)
check("зламаний чужий файл", g.download()[2] == "https://k/b.pdf")
files = {"https://k/a.xlsx": b"PK\x03\x04 broken"}
g.candidates = lambda: iter(files)
refused("нема графіка", g.download)

# 5) the owner is told once per file, also about two files in turn
g.__file__ = str(tmp / "scripts" / "gpv_update.py")
told.clear()
for d in (b"1", b"2", b"1", b"2"):
    real_tell(d, "x")
check("один раз на файл", len(told) == 2, len(told))

# 6) the sources go quiet
now = datetime.datetime(2027, 1, 2, 12, tzinfo=w.KYIV)
post = lambda i, when, text: (f'<div class="tgme_widget_message_wrap"><div data-post="kherson_miskrada/{i}"><div class="tgme_widget_message_text">{text}</div>'  # noqa: E731
                              f'<time datetime="{when.isoformat()}"></time>')
ago = lambda h: now - datetime.timedelta(hours=h)  # noqa: E731
OKT = "Сьогодні, 02.01, планується відключення електроенергії черги 1 (підчерга 1.3). Орієнтовний час відключення: з 09:40 до 11:00."
NEW = "Увага! Сьогодні 02.01 без світла будуть підчерги 1.3, 1.2 — 09:40/11:00"
for name, html, want in (("усе гаразд", post(1, ago(2), OKT), 0), ("порожня сторінка", "<html></html>", 1), ("мовчить два дні", post(1, ago(50), OKT), 1),
                         ("оголошення новими словами", post(1, ago(2), NEW), 1),
                         ("скасування", post(1, ago(2), "Відключення підчерги 1.3 з 09:40 до 11:00 скасовано"), 0)):
    got = w.channel_problems(now, fetch=lambda u, h=html: h)
    check(name, len(got) == want, got)


def down(u):
    raise OSError("timed out")


check("канал не відкривається", len(w.channel_problems(now, fetch=down)) == 1)
check("звичайне оголошення читається", len(news.parse(OKT)) == 1)
w.ROOT = tmp
(tmp / "bot.json").write_text('{"fb": {"bad": 3, "err": "190"}, "vb": {"bad": 1}}')
check("Facebook відмовляє", len(w.network_problems()) == 1 and "Facebook" in w.network_problems()[0])
for items, want in ((by_old, 0), (by_new, 1), (by_new[:3], 0)):
    force(old, P, new, True, items)
    check("таблиця проти оголошень", len(w.schedule_problems()) == want, items[:2])

for b in bad:
    print("✗", b)
print("sources:", "all OK" if not bad else f"{len(bad)} failed")
sys.exit(1 if bad else 0)
