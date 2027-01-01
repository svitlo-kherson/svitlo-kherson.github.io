"""«Херсон рік за роком» and «Чому вулиця так зветься?»: every line has a source and a picture with its author, nothing forbidden. Run: python scripts/test_cityhist.py"""
import datetime
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import cityhist as c  # noqa: E402
import city_look  # noqa: E402
import misto  # noqa: E402

Y, S = c.years(), c.streets()
assert [x["y"] for x in Y] == sorted({x["y"] for x in Y}) and len(Y) >= 14
for x in Y:
    f, by = c._pic(x["p"])
    assert (c.ROOT / f).exists() and (by or f.endswith("svg")) and c.src(x["s"]).startswith("https://") and len(x["t"]) < 48, x["y"]
names = [s[0] for g in S for s in g[2]]
assert len(names) == len(set(names)) >= 30 and all(g[2] for g in S)
for g in S:
    assert [s[0].replace("І", "И") for s in g[2]] and all(c.src(s[3]).startswith("https://") and s[2].endswith(".") and len(s[2]) < 130 for s in g[2])
T = "".join((c.HERE / f).read_text(encoding="utf-8").split("\n@L", 1)[-1] for f in ("years.txt", "streets.txt"))
T = "\n".join(x for x in T.splitlines() if not x.startswith("#"))
assert not re.search(r"свічк|ворог|окупан|вокзал|електростанц|аеропорт| порт|міст(?:ок|ки)?,|\bзараз тут", T, re.I)
for d in (datetime.date(2027, 1, 1), datetime.date(2027, 3, 3), datetime.date(2028, 6, 1)):
    p = misto.build(d)[0]
    assert all(f'href="#{i}"' in p and f'<h2 id="{i}">' in p for i, *_ in c.TABS) and p.count('class="st1"') == len(names) and p.count('class="yy"') == len(Y)
assert all(t[1].split(" ")[0] in city_look.LINE for t in c.TABS)
try:
    list(c._rows("years.txt", 4))
    raise SystemExit("a broken line must be refused")
except ValueError:
    pass
print("cityhist: OK", len(Y), "years,", len(names), "streets")
