"""After midnight, when news.json is still yesterday's: yesterday's hours are not shown as today's, and «завтра» becomes today. Run: python scripts/test_midnight.py"""
import datetime
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

post = lambda s, a, b: [{"id": 1, "at": "20:00", "posted": "30.12", "items": [{"subs": [s], "from": a, "to": b}]}]  # noqa: E731
now = datetime.datetime.now(bot.KYIV)
day = lambda n: (now.date() + datetime.timedelta(days=n)).isoformat()  # noqa: E731
bot.ROOT = Path(tempfile.mkdtemp())
bot._queues = lambda: []


def put(d):
    old = {"date": day(d), "posts": post("1.1", "00:00", "23:59"), "next": {"date": day(d + 1), "posts": post("2.1", "00:00", "23:59")}, "city": [{"kind": "water"}]}
    (bot.ROOT / "news.json").write_text(json.dumps(old), encoding="utf-8")


put(0)
assert bot.announced("1.1") and bot.announced("2.1", "next") and not bot.announced("2.1")
put(-1)                                       # written before midnight
assert not bot.announced("1.1") and bot.announced("2.1") and not bot.announced("2.1", "next") and bot.ann_day(now)
assert "1.1" not in bot.now_text(now) and "2.1" in bot.now_text(now) and bot._news()["city"]
put(-3)                                       # an old file: no hours at all
assert not bot.announced("1.1") and not bot.announced("2.1") and not bot.ann_day(now)
print("midnight: all OK")
