#!/usr/bin/env python3
"""The quiz, the question of the day, «Скільки з’їдає прилад» and «Що сталося?» (01.01.2027)."""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import city_pages as c  # noqa: E402
import devices  # noqa: E402
import helpme  # noqa: E402
import misto  # noqa: E402
import quiz  # noqa: E402
import whathappened  # noqa: E402

ROOT = quiz.ROOT
Q = quiz.questions()
assert json.loads(quiz.OUT.read_text(encoding="utf-8")) == Q, "python scripts/quiz.py"
assert len({x["q"] for x in Q}) == len(Q) > 50 and sum(not x["d"] for x in Q) >= 20
assert len({x["ok"] for x in Q}) == 3, "the right answer must not always stand in one place"
for x in Q:
    assert len(x["a"]) == len(set(x["a"])) == 3 and 0 <= x["ok"] < 3 and x["f"] and (ROOT / x["p"]).exists(), x["q"]
    assert x["q"].endswith("?") and len(x["q"]) < 100 and "|" not in x["f"], x["q"]

# the question of the day: never about a story that is not out yet, never the picture of the row above, every day there is one
d0 = datetime.date(2027, 1, 1)
for n in range(0, 800, 7):
    d = d0 + datetime.timedelta(days=n)
    x = quiz.of_day(d, "img/story/4.jpg")
    assert x["d"] <= d.isoformat() and x["p"] != "img/story/4.jpg"
assert len({quiz.of_day(d0 + datetime.timedelta(days=n))["q"] for n in range(30)}) >= 20, "the same question too often"
i = (ROOT / "index.html").read_text(encoding="utf-8")
assert i.count('id="tdq"') == 1 and "closest('#tdq button')" in i

page, old = misto.build(datetime.date(2028, 6, 1))
assert 'id="viktoryna"' in page and 'id="rnd"' in page and page.count('class="hint"') and old.count('class="hint"')
assert "}\n(function" not in misto.build(d0)[0].split("misto-arkhiv.html'+location.hash)")[1][:5], "a semicolon before the script of the quiz"
# a hint never gives the answer away and is only for one word
assert "К _ _ _ _" in quiz.hint("кавун") and not quiz.hint("на карті") and not quiz.hint("8 кілограмів: половина — це 4")

P = c.build()
t = P["telefony"]
for k, _, _, tels in whathappened.CASES:
    a = re.search(rf'<article class="way" id="{k}">.*?</article>', t, re.S)[0]
    assert a.count('class="tl"') == len(tels), (k, "a number is missing in the lists of index.html")
    assert a.count("<li>") >= 3 and 'href="tel:' in a and k in helpme.CASES
assert "Сюди й у чати" not in t and 'href="#t7"' in t and re.search(r'id="t7"><summary>.*?Банки', t)

p = c.tariffs.price()
assert f"var P={p}," in P["taryfy"] and P["taryfy"].count("data-d=") == len(devices.D)
assert all(x[5] % x[6] == 0 and x[6] <= x[5] <= x[7] for x in devices.D)
k = {x[0]: x[4] * x[5] / x[8] for x in devices.D}
assert k["heater"] > k["boiler"] > k["fridge"] > k["old"] > k["led"]
assert "Приклад, не справжнє оголошення" in P["oholoshennia"] or "data-g=" in P["oholoshennia"]

pr = (ROOT / "privacy.html").read_text(encoding="utf-8")
src = (ROOT / "scripts/privacy.txt").read_text(encoding="utf-8")
assert all(x.strip() in pr for x in re.findall(r"<(?:li|p)>.*?</(?:li|p)>", src)) and pr.count('class="fold"') == src.count("<h2>")
print("quiz, devices, what happened: ok")

# 02.01, «Почему фото обрезанное»: the frame has the shape of the photo
from PIL import Image  # noqa: E402

for _x in quiz.questions():
    with Image.open(quiz.ROOT / _x["p"]) as _i:
        assert abs(_i.width / _i.height - _x["r"]) < .01, _x["p"]
print("quiz photos: whole")
