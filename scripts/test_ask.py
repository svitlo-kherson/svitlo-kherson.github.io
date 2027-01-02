"""ask.py: the weekly support post of Viber and Facebook, run day by day till 2040. No network."""
import datetime
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_panel, ask, bot, rubric, viber  # noqa: E401,E402

K, D = bot.KYIV, datetime.timedelta(days=1)
at = lambda d, h=18, m=1: datetime.datetime(d.year, d.month, d.day, h, m, tzinfo=K)  # noqa: E731
real = (bot.ab_line, ask._dark, ask.ON)
assert ask.ON
bot.ab_line, ask._dark = (lambda *a, **k: ""), (lambda s, now: False)
got = []
post = lambda st, url, text, **k: got.append((url, text, k)) or True  # noqa: E731

# every text and picture is whole
for name, text in [*ask.COMMON, *ask.SEASON.items()]:
    t = text + ask.END.format(jar=bot.JAR)
    assert len(viber.plain(t)) + len(viber.FOOT) <= 760 and t.count(bot.JAR) == 1 and "🕯" not in t, name
    for suf, top in (("", 1_000_000), ("-mini", 100_000), ("-fb", 1_000_000)):
        f = bot.ROOT / (ask.PIC + name + suf + ".jpeg")
        assert f.exists() and f.stat().st_size < top, f
# day by day for many years: once a week, never on a day of mourning or a holiday, no picture twice in four weeks
st, d, log = {}, datetime.date(2027, 1, 4), []
while d.year < 2041:
    for h in (17, 18, 19, 20):
        n = len(got)
        ask.run(st, at(d, h), post)
        if len(got) > n:
            assert h == 18 and not rubric.memory_day(d) and d.isoformat() not in bot.HOLIDAYS, d
            log.append((d, got[-1][0].rsplit("/", 1)[1][:-5]))
    d += D
weeks = (datetime.date(2040, 12, 31) - datetime.date(2027, 1, 4)).days // 7 + 1
assert len({ask.week(x) for x, _ in log}) == len(log) and len(log) >= weeks - 1, (len(log), weeks)
for i, (x, n) in enumerate(log):
    assert n not in [b for _, b in log[max(0, i - 4):i]], (x, n)
    assert n not in ask.SEASON or n == ask.season(x)
assert {n for _, n in log} == {n for n, _ in ask.COMMON} | set(ask.SEASON)
assert not any(x == datetime.date(2027, 2, 24) for x, _ in log) and any(x == datetime.date(2027, 2, 25) for x, _ in log)
# an accident, neighbours without light, /auto off, another picture on its way: it waits for the next day; the plan shows it
st, w = {}, datetime.date(2027, 1, 6)
bot.ab_line = lambda *a, **k: "🔴"
got.clear(); ask.run(st, at(w), post); assert not got and not st
bot.ab_line = lambda *a, **k: ""
ask._dark = lambda s, now: True
ask.run(st, at(w), post); assert not got
ask._dark = lambda s, now: False
for busy in ({"auto_off": 1}, {"vb_pic": {"f": "x"}}):
    ask.run(busy, at(w), post); assert not got
assert [x[0] for x in admin_panel.week({}, at(w, 12)) if x[2] == "ask.run"] == [w]
s = {"skip": [f"{w}|ask.run"]}
assert "ask.run" in admin_panel.CITY and not ask.suits(datetime.date(2027, 1, 2))
ask.run(s, at(w), post); ask.run(s, at(w + D), post); assert s["ask_w"] and not got
ask.run(st, at(w + D), post); ask.run(st, at(w + D, 19), post); ask.run(st, at(w + 2 * D), post)
assert len(got) == 1 and got[0][2]["thumb"].endswith("-mini.jpeg") and got[0][2]["fb_url"].endswith("-fb.jpeg")
# Viber refused the picture: the text alone, Facebook not twice
sent, keep = [], (viber.post_picture, bot.vb)
viber.post_picture, bot.vb = (lambda *a, **k: False), (lambda t, s=None, mirror_fb=True: sent.append(mirror_fb))
ask.run({}, at(w)); assert sent == [False]
viber.post_picture, bot.vb = keep
assert bot.vb_ask(at(w)) == ""
bot.ab_line, ask._dark, ask.ON = real
assert ask._dark({}, at(w)) in (True, False)
print("ask: all OK", [f"{x:%d.%m} {n}" for x, n in log[:8]])
