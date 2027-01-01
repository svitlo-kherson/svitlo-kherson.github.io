"""The city portal (01.01.2027): the menu on every page, a photo of Kherson of its own in the header of every section, two columns on a computer. Run: python scripts/test_portal.py"""
import pathlib
import re
import sys
import xml.dom.minidom

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import city_look as look  # noqa: E402
import icons  # noqa: E402
import photos  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
T = {str(f.relative_to(ROOT)): f.read_text(encoding="utf-8") for f in [*ROOT.glob("*.html"), *(ROOT / "cherha").glob("*.html")]}
MAIN = T.pop("index.html")

# the photos: one place on one page, never twice; small; the author and the licence under each
from PIL import Image  # noqa: E402
assert len({v[3] for v in photos.P.values()}) == len(photos.P) and {f.stem for f in (ROOT / "img/f").glob("*")} == set(photos.P)
for k in photos.P:
    f = ROOT / f"img/f/{k}.webp"
    assert Image.open(f).size == (960, 480) and f.stat().st_size < 110_000, f.name
for name, t in T.items():
    k = "cherha" if name.startswith("cherha") else name[:-5]
    if k in photos.P:
        assert t.count('<header class="ph">') == 1 and re.findall(r"img/f/(\w+)\.webp", t) == [k] and "commons.wikimedia.org/wiki/File:" in t and 'class="skl"' not in t, name
assert {k for k, _ in look.PAGES} | {"kalendar", "misto", "cherha"} <= set(photos.P), "a new page needs its own photo: scripts/photos.py"
assert "img/f/" not in MAIN      # the main page speaks about the light and stays light

# the coloured things of the menu: fresh, and the same in the menu, at the bottom of the main page and of the inner pages
for k in icons.O:
    f = icons.OUT / (k + ".svg")
    assert f.read_text(encoding="utf-8") == icons.draw(k), f"run scripts/icons.py: {k}"
    xml.dom.minidom.parseString(icons.draw(k))
for name, t in [*T.items(), ("index.html", MAIN)]:
    assert set(re.findall(r"img/i/(\w+)\.svg", t)) == set(icons.O) - {"porady"}, name
# the city in the header is made smaller as a whole on a small screen, never cut (the owner, 1.01)
assert not re.search(r"\.top \.skl\{height", MAIN)

# every tile of «Місто» has its thing
rows = re.findall(r"\['(\w+)','[^']+',", MAIN[MAIN.index(" const ROWS=["):MAIN.index(" const MI={")])
assert len(rows) >= 15 and set(rows) | {"porady"} <= set(icons.O), rows
assert MAIN.count('id="mstt"') == 1 and MAIN.index('id="fw"') < MAIN.index('id="strip"') < MAIN.index('id="mistow"')      # the address search first, then weather and prices

# the menu: on every page, works without JavaScript, all the sections, the way home
for name, t in T.items():
    bar = t[t.index('<div class="tm"'):t.index("<header")]
    assert 'class="back"' in bar and t.count('class="back"') == 1 and "<details" in bar, name
    assert all(f'{k}.html"' in bar for k, _ in look.MENU), name
    assert bar[bar.index('class="tmp"'):].count("<a ") == 16, name      # full rows: 2 x 8 on a phone, 4 x 4 on a computer
assert '<div class="tm"' in MAIN and "tmm" in MAIN
# «tm» is also the hours of an outage on the main page: the rules of the bar must name the bar
assert not re.search(r"(?<!\w)\.tm\{position", MAIN) and "div.tm{position:sticky" in MAIN

# the main page: 15 tiles at the bottom (rows of three), the menu adds «Пальне»; the font and theme buttons stand in the bar
foot = MAIN[MAIN.index('<nav class="allp"'):]
assert foot[:foot.index("</div>")].count("<a ") == 15 and "k-palne" in MAIN
assert MAIN.index('id="tm"') < MAIN.index('id="fsz"') < MAIN.index('class="tmm"') < MAIN.index("<header")
# the first card of the section stands right under the header
for k, _ in look.PAGES:
    assert re.search(r'class="intro"><article class="lead', T[k + ".html"]), k
print("portal: ok")
