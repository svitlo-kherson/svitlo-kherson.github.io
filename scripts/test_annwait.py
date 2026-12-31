#!/usr/bin/env python3
"""After midnight, before the first announcement of the day: «немає» only by an announcement, the schedule says «may» (chosen by the owner 31.12.2026)."""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import news  # noqa: E402

K = bot.KYIV
now = datetime.datetime(2027, 1, 1, 0, 30, tzinfo=K)
Q = [{"q": 1, "times": [["00:00", "03:00"], ["09:00", "12:00"]], "subs": [{"id": "1.1"}]},
     {"q": 2, "times": [["03:00", "06:00"], ["21:00", "00:00"]], "subs": [{"id": "2.1"}]}]
bot._queues = lambda: Q
bot.neighbours_off, bot.neighbours_back = lambda s: (0, "", ""), lambda s: 0
post = {"at": "20:26", "items": [{"subs": ["2.1"], "from": "21:00", "to": "00:00"}]}
nj = {}
bot._news = lambda: nj

nj = bot._of_today({"date": "2026-12-31", "posts": [post]}, now.date())            # the file is still yesterday's
assert not nj["posts"] and bot.ann_wait(now), nj
for nj in ({"date": "2027-01-01", "posts": [], "ann_d": "2026-12-31"}, nj):
    assert bot.sched_now("1.1", now)[0] == "sched"                                  # a «немає» in these hours is no accident
    t = bot.status_text("1.1", now)
    assert "точно невідомо" in t and "Зараз світла немає" not in t and "найімовірніше" not in t, t
    assert "може не бути до 03:00" in bot.sched_line("1.1", now)
    assert "Зараз світло є" in bot.status_text("2.1", now)
bot.ann_ended = lambda sub, t: []                                                    # 2.1 by the schedule until 24:00, but not announced yesterday
assert bot.ended_recently("2.1", now) == "" and bot.ended_recently("1.1", now.replace(hour=3, minute=10)) == "03:00"
bot.ann_ended = lambda sub, t: [(t - 7200, now.replace(minute=0).timestamp())]
assert bot.ended_recently("2.1", now) == "24:00"
nj = {"date": "2027-01-01", "ann_d": "2027-01-01", "posts": [{"at": "00:20", "items": [{"subs": ["1.1"], "from": "00:00", "to": "03:00"}]}]}
assert not bot.ann_wait(now)
nj = {"date": "2027-01-01", "ann_d": "2026-12-20", "posts": []}                     # nobody announces any more: the schedule is all we have
assert not bot.ann_wait(now) and "Зараз світла немає" in bot.status_text("1.1", now)
nj = {"date": "2027-01-01", "posts": []}
assert not bot.ann_wait(now)
assert news.ann_last({"date": "2026-12-31", "posts": [post]}) == "2026-12-31" and news.ann_last(None) == "" and news.ann_last({"date": "x", "posts": [], "ann_d": "2026-12-30"}) == "2026-12-30"
# «Хто зараз без світла»: the schedule alone never says «без світла»
nj = {"date": "2027-01-01", "ann_d": "2026-12-31", "posts": []}
z = bot.now_text(now)
assert "Зараз без світла" not in z and "може не бути: <b>1 черга</b> до 03:00" in z and "не оголошувала" in z, z
nj = {"date": "2027-01-01", "posts": [{"at": "00:20", "items": [{"subs": ["1.1"], "from": "00:00", "to": "03:00"}]}]}
assert "Зараз без світла" in bot.now_text(now)
print("annwait: all OK")
