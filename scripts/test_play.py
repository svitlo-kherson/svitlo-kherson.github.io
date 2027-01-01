"""The living pictures of the city pages (play.py): every question has one right answer, each picture is on its page, nothing forbidden in the words."""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import city_pages
import play

P = city_pages.build()
for k, (h, p, pic, qs) in play.TRY.items():
    assert k in P and P[k].count('id="hra"') == 1, k
    assert 3 <= len(qs) <= 4 and all(0 <= n < len(a) >= 2 and len(set(a)) == len(a) and y and x for _, a, n, y, x in qs), k
    assert len({n for _, _, n, _, _ in qs}) > 1, f"{k}: the right answer is always in the same place"
    s = pic()
    assert s.count("<svg") == s.count("</svg>") and not re.search("свічк", s + str(qs)), k
    if "class=\"msg\"" in s:
        assert s.count('class="msg"') == len(qs), k
    assert k not in ("lift", "haz", "teplo", "voda", "svitlo") or k in play.CSS_OF, k
ids = re.findall(r'Gradient id="(\w+)"', "".join(t[2]() for t in play.TRY.values()))
assert len(ids) == len(set(ids)), "two gradients with one name"
assert 'id="vr"' in P["svitlo"] and 'id="volt4"' in P["svitlo"]
idx = (city_pages.ROOT / "index.html").read_text(encoding="utf-8")
for k, _ in city_pages.PAGES:
    assert f'<a class="k-{k}" href="{k}.html"><i>' in idx, k
print("living pictures: all OK")
