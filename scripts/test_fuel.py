"""Fuel prices: only the region's average, an odd jump waits, an old price goes away. Run: python scripts/test_fuel.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fuel  # noqa: E402

P = ("<caption>Середні ціни на пальне на&nbsp;%s<br><span>(Херсонська обл.)</span></caption><tr><td>Бензин А-95 преміум</td><td>78,40</td><td>0.00</td></tr><tr><td>Бензин А-95</td><td>%s</td></tr>"
     "<tr><td>Бензин А-92</td><td>70,90</td></tr><tr><td>Дизельне паливо</td><td>87,22</td></tr><tr><td>Газ авто&shy;мобільний</td><td>55,70</td></tr></table>За інформацією: А-95 AMIC 72,90")
get = lambda d, v: lambda u: P % (d, v)  # noqa: E731
a = fuel.update({}, "2026-12-31", get("30.12.2026", "74,52"))
assert a == {"d": "2026-12-30", "v": {"a95": 74.52, "a92": 70.9, "dp": 87.22, "gas": 55.7}, "tried": "2026-12-31"}, a


def boom(u):
    raise OSError("no net")


assert fuel.update(a, "2027-01-01", boom) == {**a, "tried": "2027-01-01"}
assert fuel.update(a, "2027-01-01", lambda u: "<p>інша сторінка</p>")["v"] == a["v"]
b = fuel.update(a, "2027-01-02", get("02.01.2027", "174,52"))
assert b["v"]["a95"] == 74.52 and b["wait"]["v"]["a95"] == 174.52
assert fuel.update(b, "2027-01-02", get("02.01.2027", "174,52"))["v"]["a95"] == 74.52                 # the same day proves nothing
assert fuel.update(b, "2027-01-03", get("03.01.2027", "175,00"))["v"]["a95"] == 175.0
assert fuel.update(a, "2027-01-02", get("02.01.2027", "75,10"))["v"]["a95"] == 75.1
h = fuel.body("2027-01-02", a)
assert "74,52" in h and "30 грудня 2026" in h and "AMIC" not in h and "72,90" not in h
assert fuel.body("2027-01-20", a) == "" and fuel.body("2027-01-01", {}) == ""
print("fuel: all OK")
assert fuel.card("2026-12-31", {"d": "2026-12-30", "v": {"a95": 74.52}}).count("74,52") == 1 and fuel.card("2027-02-01", {"d": "2026-12-30", "v": {"a95": 74.52}}) == "" == fuel.card("2027-02-01", {})
assert "'palne','Пальне',fuel" in (Path(__file__).resolve().parents[1] / "index.html").read_text(encoding="utf-8")      # the owner looked for it on the main page
