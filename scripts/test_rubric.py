"""City rubrics: at most one a day, only in their hours, never during an accident; two years are planned; texts are complete and safe;
Viber and Facebook get a picture; the page shows only what is already out."""
import gzip
import datetime, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot, misto, rubric, sunday, viber
sunday._forecast = lambda: 1 / 0                       # no network here; the weather is checked in test_sunday.py
K = bot.KYIV
posted = []
bot.to_channel = lambda t, **k: posted.append(t) or ""
mirrored = []
real_mirror, rubric.mirror = rubric.mirror, lambda st, kind, x, t, now: mirrored.append((kind, t))
bot.channel_name = lambda: "svitlokherson"
at = lambda y, m, d, h=12, mi=5: datetime.datetime(y, m, d, h, mi, tzinfo=K)
run = lambda st, now: (posted.clear(), bot.city_rubric(st, now), list(posted))[2]
# texts
D = rubric.DATA
assert all(x.get("s", "").startswith("https://") for x in D["city"]), "a city fact without a source"
for kind, items in D.items():
    assert len(items) >= 7 and len({x["b"] for x in items}) == len(items), "a text twice: " + kind
    for i, x in enumerate(items):
        t = rubric.text(kind, i) if kind != "howto" else bot.howto_text(i + 1)
        assert len(viber.plain(t)) < 740 and x["b"].strip() and not re.search(r"[ыэъё]", t), (kind, i)        # 768 is what Viber takes under a picture
        words = f"{x.get('t', '')}. {x['b']} {x.get('a', '')}"
        assert not bot.war_kind({"text": words}, bot.topics()) and not re.search("свічк", words), (kind, i, words)
# two years are planned: every free day has a text, nothing comes twice but the safety tips (once a year), each in its season
days = [rubric.START + datetime.timedelta(days=i) for i in range(rubric.DAYS2)]
for d in days:
    it, g = rubric.item(d), rubric.greeting(d)
    own = d.day == 1 or (d.month, d.day) in rubric.GREETING or rubric.memory_day(d)
    assert bool(it) == (d.weekday() in rubric.PLAN and not own and not g), d
    assert not it or rubric.fits(it[2], d), d
    assert not (g and rubric.memory_day(d))
seen = [v for v in rubric.CAL.values() if not v.startswith("safe")]
assert len(seen) == len(set(seen)) and rubric.make_calendar(rubric.CAL) == rubric.CAL
assert all(rubric.item(d + datetime.timedelta(days=rubric.DAYS2)) for d in days if d.weekday() == 3 and rubric.item(d) and not rubric.memory_day(d + datetime.timedelta(days=728))
           and not rubric.greeting(d + datetime.timedelta(days=728)) and (d + datetime.timedelta(days=728)).day != 1 and ((d + datetime.timedelta(days=728)).month, (d + datetime.timedelta(days=728)).day) not in rubric.GREETING)      # and it goes on after 2028
assert rubric.memory_day(datetime.date(2027, 11, 27)) and rubric.memory_day(datetime.date(2028, 11, 25)) and not rubric.greeting(datetime.date(2028, 5, 18))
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
assert "Бережіть себе" in run(st, at(2027, 1, 6))[0]
assert mirrored[-1][0] == "safe" and mirrored[-1][1] == posted[0]                     # the same words in Viber and Facebook
assert "Дім і гаманець" in run(st, at(2027, 1, 7))[0] and "загадка" in run(st, at(2027, 1, 8))[0] and "Вихідні" in run(st, at(2027, 1, 9))[0]
assert not run(st, at(2027, 1, 10)) and not run(st, at(2027, 1, 11, 10))              # Sunday; a Monday without dates
assert "Слово тижня" in run(st, at(2027, 1, 12))[0] and D["city"][1]["t"] in run(st, at(2027, 1, 19))[0]     # the next one
assert "День Соборності" in run(st, at(2027, 1, 18, 10))[0]                           # a Monday with dates …
bot.HOWTO_ON = True; posted.clear(); bot.weekly_extra({}, at(2027, 1, 18, 10)); assert not posted    # … instead of «how to»
bot.weekly_extra({}, at(2027, 1, 11, 10)); assert len(posted) == 1
# hours, days with their own post, /auto off, an accident (and later the same day when it is over)
assert not run({}, at(2027, 1, 5, 11, 59)) and not run({}, at(2027, 1, 5, 18, 0))
assert not run({}, at(2026, 12, 31)) and not run({}, at(2027, 1, 1)) and not run({}, at(2027, 4, 1))
# a greeting: from 10, only Viber and Facebook, instead of the rubric; a day of memory: nothing
mirrored.clear(); st = {}
assert not run(st, at(2027, 6, 18, 10)) and mirrored[0][0] == "greet" and "Херсоне" in mirrored[0][1] and not run(st, at(2027, 6, 18)) and len(mirrored) == 1
mirrored.clear(); assert not run({}, at(2027, 2, 24)) and not run({}, at(2028, 5, 18)) and not mirrored
mirrored.clear(); assert not run({}, at(2027, 2, 14)) and not mirrored                 # bot.HOLIDAYS has its own words that day
# the picture: queued once; when another one waits — the text alone
q, texts = [], []
bot.vb_pic_queue = lambda st, png, text, day, now, prefix="", fb_png=None: q.append((png[:4], text, prefix)) or True
bot.vb = lambda t, st=None: texts.append(t) or True
real_mirror({}, "riddle", D["riddle"][0], rubric.text("riddle", 0), at(2027, 1, 8))
assert q == [(b"\x89PNG", viber.plain(rubric.text("riddle", 0)), "rub-riddle")] and not texts
real_mirror({"vb_pic": {"f": 1}}, "city", D["city"][0], "текст", at(2027, 1, 8)); assert len(q) == 1 and texts == ["текст"]
assert not run({"auto_off": 1}, at(2027, 1, 5))
bot.AB_NOW = {"why": "official"}; st = {}; assert not run(st, at(2027, 1, 5)); bot.AB_NOW = {}; assert run(st, at(2027, 1, 5, 16))
# Viber shows no spoiler, so the answer must not be there
t = viber.plain(rubric.text("riddle", 0)); assert "кавун" not in t and "misto.html#zagadky" in t, t
# the page
root = pathlib.Path(__file__).parent.parent
early, old0 = misto.build(datetime.date(2027, 1, 12))
page, old = misto.build(datetime.date(2028, 10, 10))
assert "Слово тижня" in early and "Сьогодні, 12 січня" in early and D["city"][1]["t"] in early + old0 and D["city"][57]["t"] in early and D["city"][20]["t"] not in early + old0      # not ahead of time
assert all(x["t"] in page + old for i, x in enumerate(D["city"][:40])) and len(page) < 115_000 and len(gzip.compress(page.encode())) < 36_000 and "misto-arkhiv.html#zagadky" in page
assert 'id="sohodni"' not in misto.build(datetime.date(2027, 2, 24))[0]
assert all((root / f).exists() for f in ("misto.html", "misto-arkhiv.html")) and "<!--DAY-->" in (root / "index.html").read_text(encoding="utf-8")
assert "Відгадаєте" not in misto.day_line(datetime.date(2027, 1, 5)) and "загадка" in misto.day_line(datetime.date(2027, 1, 8)).lower()
# «o» — only on the site: out at once, never in the calendar or in a post
only = [(k, i) for k in misto.FIRST for i, x in enumerate(D[k]) if x.get("m") == "o"]
assert len(only) >= 80 and not {f"{k}:{i}" for k, i in only} & set(rubric.CAL.values()) and all(f'id="{k}-{i + 1}"' in early + old0 for k, i in only)
ids = re.findall(r' id="([^"]+)"', page); assert len(ids) == len(set(ids)) and all(h in ids for h in re.findall(r'href="#([^"]+)"', page))
assert "misto" in (pathlib.Path(__file__).parent.parent / "sw.js").read_text(encoding="utf-8")   # not saved over the offline main page
print("rubrics: all OK")
