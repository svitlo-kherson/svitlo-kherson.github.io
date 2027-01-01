"""«Календар господаря»: a leaf for every day, no tip too often, each in its season, the page's script says the same as Python. Run: python scripts/test_kalendar.py"""
import datetime
import json
import pathlib
import re
import subprocess
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import kalendar as k  # noqa: E402

t, d = k.texts(), k.data()
for s in "hmp":
    p = d["d"][s]
    assert len(p) == 366 and set(p) == set(range(len(t[s]))), (s, "a tip never shown", set(range(len(t[s]))) - set(p))
    for i, n in enumerate(p):
        ms = t[s][n][1]
        assert not ms or k.days()[i].month in ms, (s, i, t[s][n])
        assert n not in [p[(i + j) % 366] for j in range(1, k.GAP)], (s, i, t[s][n][0])
    assert len({x for x, _ in t[s]}) == len(t[s]), "the same tip twice"
assert set(t["g"]) == {f"{m}.{h}" for m in range(1, 13) for h in (1, 2)}
words = [x for s in "hmp" for x, _ in t[s]] + [x for v in t["g"].values() for x in v] + [" ".join((c[0], c[4])) for c in t["c"]]
for x in words:
    assert not re.search(r"[A-Za-z]", x.replace("F1", "")), x
    assert not re.search(r"свічк|безплатн|приймати участь|слідкуйте|\d{3} ?\d\d ?\d\d", x, re.I) and x[-1] in ".?!" and len(x) < 190 or len(x) < 60, x
# the sun of Kherson (timeanddate-like values within two minutes) and the known moons
assert k.sun(datetime.date(2027, 6, 21))[0].startswith("5:0") or k.sun(datetime.date(2027, 6, 21))[0].startswith("4:5"), k.sun(datetime.date(2027, 6, 21))
assert k.moon(datetime.date(2027, 1, 22))[1] == "Повний місяць" and k.moon(datetime.date(2027, 1, 7))[1] == "Новий місяць", [k.moon(datetime.date(2027, 1, i)) for i in (7, 8, 22, 23)]
# the same leaf in the page's script: sun, moon and the pictures of the moon
src = k.JS
part = src[src.index("function sun"):src.index("function fill")]
ds = [datetime.date(2027, 1, 1) + datetime.timedelta(days=5 * i) for i in range(150)]
js = "const Z='Europe/Kyiv',R=Math.PI/180,DAY=864e5,hm=" + re.search(r"hm=(function.*?);\n", src).group(1) + ";" + part + f"console.log(JSON.stringify({json.dumps([x.isoformat() for x in ds])}.map(x=>{{const t=Date.parse(x+'T12:00Z');return[sun(t),moon(t),mp(moon(t)[0])]}})))"
try:
    out = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True).stdout)
    for x, (s, m, svg) in zip(ds, out):
        assert (list(k.sun(x)), list(k.moon(x)), k.moon_svg(m[0])) == (s, m, svg), (x, s, k.sun(x), m, k.moon(x))
except FileNotFoundError:
    print("no node: the script is not compared")
links = json.loads((k.ROOT / "scripts" / "links.json").read_text(encoding="utf-8"))
p = k.page(datetime.date(2027, 3, 21), d, links)
assert 'class="leaf su"' in p and "березень 2027" in p and p.count('class="crop"') == len(t["c"]) and "notranslate" in p and k.look.BAR in p
for x in ("vd", "vm", "vy", "v2", "vg"):
    assert f'id="{x}"' in p, x
assert 'href="#vichnyi"' in p and 'id="vichnyi"' in p
for i in range(1, 13):
    assert (k.ROOT / "img" / "kal" / f"{i}.jpg").exists(), i
assert "<!--STORY-->" in (k.ROOT / "index.html").read_text(encoding="utf-8") and "kalendar" in (k.ROOT / "sw.js").read_text(encoding="utf-8")
print("kalendar: OK,", len(words), "порад")
