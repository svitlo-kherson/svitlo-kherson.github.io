"""The city portal (01.01.2027): the menu on every page, a drawn cover by day and by night for every section, two columns on a computer. Run: python scripts/test_portal.py"""
import pathlib
import re
import sys
import xml.dom.minidom

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import city_look as look  # noqa: E402
import covers  # noqa: E402
import icons  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
T = {str(f.relative_to(ROOT)): f.read_text(encoding="utf-8") for f in [*ROOT.glob("*.html"), *(ROOT / "cherha").glob("*.html")]}
MAIN = T.pop("index.html")

# the covers: fresh, correct SVG, both for the day and the night, small
for k in covers.KEYS:
    for night in (0, 1):
        f = covers.OUT / (k + "-n" * night + ".svg")
        t = f.read_text(encoding="utf-8")
        assert t == covers.draw(k, night), f"run scripts/covers.py: {f.name}"
        ids = re.findall(r'id="([^"]+)"', xml.dom.minidom.parseString(t).toxml())
        assert len(ids) == len(set(ids)) and set(re.findall(r"url\(#([^)]+)\)", t)) <= set(ids), f.name
        assert len(t) < 40000, (f.name, len(t))

# the coloured things of the menu: fresh, and the same in the menu, at the bottom of the main page and of the inner pages
for k in icons.O:
    f = icons.OUT / (k + ".svg")
    assert f.read_text(encoding="utf-8") == icons.draw(k), f"run scripts/icons.py: {k}"
    xml.dom.minidom.parseString(icons.draw(k))
for name, t in [*T.items(), ("index.html", MAIN)]:
    assert set(re.findall(r"img/i/(\w+)\.svg", t)) == set(icons.O) - {"porady"}, name
# the city in the header is made smaller as a whole on a small screen, never cut (the owner, 1.01)
assert not re.search(r"\.top \.skl\{height", MAIN)

# every tile of «Місто» has its cover
rows = re.findall(r"\['(\w+)','[^']+',", MAIN[MAIN.index(" const ROWS=["):MAIN.index(" const MI={")])
assert len(rows) >= 15 and set(rows) | {"porady"} <= set(covers.KEYS), rows
assert MAIN.count('id="mstt"') == 1 and MAIN.index('id="fw"') < MAIN.index('id="strip"') < MAIN.index('id="mistow"')      # the address search first, then weather and prices

# the menu: on every page, works without JavaScript, all the sections, the way home
for name, t in T.items():
    bar = t[t.index('<div class="tm"'):t.index("<header>")]
    assert 'class="back"' in bar and t.count('class="back"') == 1 and "<details" in bar, name
    assert all(f'{k}.html"' in bar for k, _ in look.MENU), name
    assert bar[bar.index('class="tmp"'):].count("<a ") == 16, name      # full rows: 2 x 8 on a phone, 4 x 4 on a computer
assert '<div class="tm"' in MAIN and "tmm" in MAIN
# «tm» is also the hours of an outage on the main page: the rules of the bar must name the bar
assert not re.search(r"(?<!\w)\.tm\{position", MAIN) and "div.tm{position:sticky" in MAIN

# the main page: 16 tiles at the bottom (even rows), the menu adds «Пальне»; the font and theme buttons stand in the bar
foot = MAIN[MAIN.index('<nav class="allp"'):]
assert foot[:foot.index("</div>")].count("<a ") == 16 and "k-palne" in MAIN
assert "f.className='k-palne'" not in MAIN      # the menu copies this list; «Пальне» stood there twice (01.01)
assert MAIN.index('id="tm"') < MAIN.index('id="fsz"') < MAIN.index('class="tmm"') < MAIN.index("<header")
# the cover at the top of the section, and no second big card of the same name
for k, _ in look.PAGES:
    t = T[k + ".html"]
    assert t.count('class="cov"') == 1 and f"img/p/{k}.svg" in t and f"img/p/{k}-n.svg" in t, k
    assert re.search(r'class="intro"><div class="cov"[^>]*></div><article class="lead', t), k
assert "img/p/misto.svg" in T["misto.html"]
print("portal: ok")
