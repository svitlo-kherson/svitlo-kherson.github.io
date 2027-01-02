"""cherha/: pages of the підчерги for search engines. Run: python scripts/test_cherha.py"""
import datetime
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cherha as c  # noqa: E402
import seo_day  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
H = [("00:00", "03:00"), ("21:00", "00:00")]
assert c.hours(H) == ["00:00–03:00", "21:00–24:00"] and c.hours([("23:00", "02:00")]) == ["00:00–02:00", "23:00–24:00"] and c.hours([]) == []
assert c.parts(H) == [(0, 180, False), (180, 1260, True), (1260, 1440, False)] and c.parts([]) == [(0, 1440, True)]
assert c.street("Сенявіна(Адмірала ) 26") == "Сенявіна (Адмірала) 26"
assert c.street("Вірьовчин5 1-41") == "Вірьовчин 5, буд. 1-41" and c.street("Київська/КуликаІ 69/26") == "Київська/Кулика І. 69/26" and c.street("Бурзи 1А-34, 35") == "Бурзи 1А-34, 35"

data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
P = c.build(data)
subs = {s["id"]: (q["times"], s) for q in data["queues"] for s in q["subs"]}
assert set(P) == {"index.html"} | {s.replace(".", "-") + ".html" for s in subs}
sm, sw = seo_day.sitemap(datetime.date(2027, 1, 3)), (ROOT / "sw.js").read_text(encoding="utf-8")
assert "cherha" in sw and "scripts/cherha.py" in (ROOT / "scripts/save.sh").read_text(encoding="utf-8")
for name, t in P.items():
    body = re.sub(r"<(style|script)\b.*?</\1>", "", t, flags=re.S)
    url = "https://svitlo-kherson.github.io/cherha/" + ("" if name == "index.html" else name)
    assert f"<loc>{url}</loc>" in sm and f'rel="canonical" href="{url}"' in t, name
    assert t.count("<h1>") == 1 and 'content="notranslate"' in t and 'id="bar"' in t, name
    assert len(re.search(r'name="description" content="([^"]+)"', t)[1]) <= 170, name
    assert not c.SKIP.search(body) and not re.search(r"сьогодні|зараз є|ворог", body, re.I), name      # true on any day
    assert "url(img/" not in t
    for h in re.findall(r'(?:href|src)="(\.\./[^"?#]*)', t):      # every relative link leads to a real file
        f = h[3:]
        assert f in ("", "cherha/") or (ROOT / f).exists() or f.removeprefix("cherha/") in P, (name, h)
    assert not re.search(r'(?:href|src)="(?!https?:|#|\.\./|tel:)', body), name
for s, (times, sub) in subs.items():      # nothing of the schedule is lost
    t = P[s.replace(".", "-") + ".html"]
    assert all(x in t for x in c.hours(times)) and f'href="../?q={s}"' in t, s
    assert t.count("<li>") == sum(not c.SKIP.search(i) for b in sub["blocks"] for i in b["items"]), s
assert "wait()?3:1" in P["index.html"] and "Точно невідомо" in P["index.html"] and ".q6 .unk{" in P["index.html"]      # 02.01: before the first announcement of the day, as on the first page
print("cherha: all OK")
