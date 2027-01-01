"""The cookbook: every recipe is whole, the numbers can be multiplied, every photograph has its author, nothing dangerous. Run: python scripts/test_recipes.py"""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import city_pages  # noqa: E402
import recipes as r  # noqa: E402

S, PH, seen = r.load(), r.photos(), []
assert len(S) == 8 and all(s["items"] and s["id"] in r.ICON for s in S)
for s in S:
    for x in s["items"]:
        seen.append(x["id"])
        assert re.fullmatch(r"[a-z-]+", x["id"]) and x["t"] and x["time"] and x["n"] and x["sub"] and x["need"] and len(x["steps"]) >= 3, x["id"]
        assert all(re.match(r"\d+(,\d+)? \S", q) and n for q, n in x["need"]), x["id"]
assert len(seen) == len(set(seen)) and set(PH) <= set(seen), set(PH) - set(seen)
assert set(r.COVER) == {s["id"] for s in S} and set(r.COVER.values()) <= set(PH)      # every section tile has a photograph
for k, p in PH.items():
    assert (r.ROOT / f"img/food/{k}.jpg").exists() and (r.ROOT / f"img/food/s/{k}.jpg").exists(), k
    assert p["by"] and re.match(r"CC|суспільне", p["lic"]) and p["page"].startswith("https://commons.wikimedia.org/wiki/File:"), k
for k, p, t, x, ids in r.MENUS:
    assert p in PH and len(ids.split()) >= 8 and set(ids.split()) <= set(seen) and len(set(ids.split())) == len(ids.split()), (k, set(ids.split()) - set(seen))
assert len(r.MENUS[0][4].split()) == 12
T = (r.ROOT / "scripts/recipes.txt").read_text(encoding="utf-8")
assert not re.search(r"свічк|наловіть|зловіть|назбирайте|закрутіть м.ясо", T, re.I)
P = city_pages.build({}, "2026-12-31")["retsepty"]
assert P.count('class="fold rc"') == len(seen) and all(f'id="{k}"' in P for k in seen) and "МОЗ" in P and "tel:103" in P
assert not re.search(r'<span class="ico[^"]*">[^<]', P), "an emoji without a line icon: city_look.LINE"
try:
    r.load("## a | b | c\nщось")
    raise SystemExit("a broken line must be refused")
except ValueError:
    pass
print("recipes: OK", len(seen), "з них зі знімком", len(PH))
