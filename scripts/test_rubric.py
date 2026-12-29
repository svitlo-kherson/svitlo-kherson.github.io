"""City rubrics: at most one a day, only in their hours, never during an accident; texts are complete; misto.html is fresh."""
import datetime, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot, misto, rubric, sunday, viber
sunday._forecast = lambda: 1 / 0                       # no network here; the weather is checked in test_sunday.py
K = bot.KYIV
posted = []
bot.to_channel = lambda t, **k: posted.append(t) or ""
bot.channel_name = lambda: "svitlokherson"
at = lambda y, m, d, h=12, mi=5: datetime.datetime(y, m, d, h, mi, tzinfo=K)
run = lambda st, now: (posted.clear(), bot.city_rubric(st, now), list(posted))[2]
# texts
D = rubric.DATA
assert all(x.get("s", "").startswith("https://") for x in D["city"]), "a city fact without a source"
for kind, items in D.items():
    assert len(items) >= 8
    for i, x in enumerate(items):
        t = rubric.text(kind, i)
        assert len(t) < 1000 and x["b"].strip() and not re.search(r"[ыэъё]", t), (kind, i)
# easter and dates
assert [rubric.easter(y) for y in (2025, 2026, 2027, 2028)] == [datetime.date(2025, 4, 20), datetime.date(2026, 4, 12), datetime.date(2027, 5, 2), datetime.date(2028, 4, 16)]
assert "18 червня, п’ятниця — день народження Херсона" in rubric.dates_text(datetime.date(2027, 6, 14)) and "20 червня, неділя — Трійця" in rubric.dates_text(datetime.date(2027, 6, 14))
# the switch
rubric.ON = False
assert not run({}, at(2027, 1, 5))
rubric.ON = True
# a week: one a day, each in its place
st = {}
assert "Херсон, який ми любимо" in run(st, at(2027, 1, 5))[0] and not run(st, at(2027, 1, 5, 12, 7))
assert not run(st, at(2027, 1, 6))                                                    # Wednesday: the safety tip
assert "Дім і гаманець" in run(st, at(2027, 1, 7))[0] and "загадка" in run(st, at(2027, 1, 8))[0] and "Вихідні" in run(st, at(2027, 1, 9))[0]
assert not run(st, at(2027, 1, 10)) and not run(st, at(2027, 1, 11, 10))              # Sunday; a Monday without dates
a = D["city"][1]["t"]; assert a in run(st, at(2027, 1, 12))[0]                        # the next one
assert "День Соборності" in run(st, at(2027, 1, 18, 10))[0]                           # a Monday with dates …
bot.HOWTO_ON = True; posted.clear(); bot.weekly_extra({}, at(2027, 1, 18, 10)); assert not posted    # … instead of «how to»
bot.weekly_extra({}, at(2027, 1, 11, 10)); assert len(posted) == 1
# hours, days with their own post, /auto off, an accident (and later the same day when it is over)
assert not run({}, at(2027, 1, 5, 11, 59)) and not run({}, at(2027, 1, 5, 18, 0))
assert not run({}, at(2026, 12, 31)) and not run({}, at(2027, 1, 1)) and not run({}, at(2027, 4, 1))
assert not run({"auto_off": 1}, at(2027, 1, 5))
bot.AB_NOW = {"why": "official"}; st = {}; assert not run(st, at(2027, 1, 5)); bot.AB_NOW = {}; assert run(st, at(2027, 1, 5, 16))
# Viber shows no spoiler, so the answer must not be there
t = viber.plain(rubric.text("riddle", 0)); assert "кавун" not in t and "misto.html#zagadky" in t, t
# the page
page = (pathlib.Path(__file__).parent.parent / "misto.html").read_text(encoding="utf-8")
assert page == misto.build(), "run: python scripts/misto.py"
ids = re.findall(r' id="([^"]+)"', page); assert len(ids) == len(set(ids)) and all(h in ids for h in re.findall(r'href="#([^"]+)"', page))
assert "misto" in (pathlib.Path(__file__).parent.parent / "sw.js").read_text(encoding="utf-8")   # not saved over the offline main page
print("rubrics: all OK")
