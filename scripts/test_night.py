"""Night quiet: nothing new appears in the chat or the channel between late evening and morning, except answers to people
and real-time reports. The pinned summaries are only edited; greetings, schedule-change and city-news posts wait for the morning.
Run: python scripts/test_night.py"""
import datetime
import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

K = bot.KYIV
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 900 + len(sent)}
bot.topics = lambda: {"util": 30, "warm": 32, "light": 8, "general": 6, "talk": 16}
bot._chat = lambda: "@chat"
bot.links = lambda: {"channel": "https://t.me/svitlo_test", "chat": "https://t.me/chat"}
bad = []
tmp = Path(tempfile.mkdtemp())
(tmp / "scripts").mkdir()
bot.ROOT = tmp
posts = lambda: [m for m, k in sent if m in ("sendMessage", "sendPhoto", "sendPoll", "pinChatMessage")]  # noqa: E731

# greeting: joined at 23:30 → no hello at night, one hello at 8
st = {"greet": ["Оля"], "greet_t": 0}
sent.clear()
bot.greet_new(st, datetime.datetime(2026, 12, 23, 23, 30, tzinfo=K).timestamp())
bot.greet_new(st, datetime.datetime(2026, 12, 24, 3, 0, tzinfo=K).timestamp())
if posts():
    bad.append(("greet at night", posts()))
st["greet"].append("Іван")
bot.greet_new(st, datetime.datetime(2026, 12, 24, 8, 5, tzinfo=K).timestamp())
t = [k["text"] for m, k in sent if m == "sendMessage"]
if len(t) != 1 or "Оля" not in t[0] or "Іван" not in t[0]:
    bad.append(("greet in the morning", t))

# a new schedule file at night: the channel post waits for 7
q = lambda times: {"sha": json.dumps(times), "queues": [{"q": 1, "times": times, "subs": [{"id": "1.1"}]}]}  # noqa: E731
(tmp / "data.json").write_text(json.dumps(q([["06:00", "09:00"]])), encoding="utf-8")
st = {}
bot.gpv_changed(st, datetime.datetime(2026, 12, 23, 12, 0, tzinfo=K))          # first run: remember
(tmp / "data.json").write_text(json.dumps(q([["09:00", "12:00"]])), encoding="utf-8")
sent.clear()
bot.gpv_changed(st, datetime.datetime(2026, 12, 24, 1, 10, tzinfo=K))
if posts():
    bad.append(("schedule change posted at night", posts()))
bot.gpv_changed(st, datetime.datetime(2026, 12, 24, 7, 2, tzinfo=K))
if [m for m in posts() if m == "sendMessage"] != ["sendMessage"]:
    bad.append(("schedule change in the morning", posts()))

# city news (no water) published by ХМВА at 01:00: posted at 7, not at 1
news = {"date": "2026-12-24", "posts": [], "city": [{"id": "c1", "kind": "water", "d": "2026-12-24", "at": "01:00",
                                                     "text": "Через аварію немає води на Корабельному.", "url": "https://t.me/x/1"}]}
(tmp / "news.json").write_text(json.dumps(news, ensure_ascii=False), encoding="utf-8")
st = {"auto": [], "auto_sig": []}
sent.clear()
bot.autopost(st, datetime.datetime(2026, 12, 24, 1, 5, tzinfo=K))
if posts():
    bad.append(("city news at night", posts()))
bot.autopost(st, datetime.datetime(2026, 12, 24, 7, 1, tzinfo=K))
if [m for m in posts() if m == "sendMessage"] != ["sendMessage"]:
    bad.append(("city news in the morning", posts()))
bot.autopost(st, datetime.datetime(2026, 12, 24, 7, 3, tzinfo=K))
if len([m for m in posts() if m == "sendMessage"]) != 1:
    bad.append(("city news twice", posts()))

# daytime news still goes at once
news["city"].append({"id": "c2", "kind": "gas", "d": "2026-12-24", "at": "14:00", "text": "Відновили газ.", "url": "https://t.me/x/2"})
(tmp / "news.json").write_text(json.dumps(news, ensure_ascii=False), encoding="utf-8")
sent.clear()
bot.autopost(st, datetime.datetime(2026, 12, 24, 14, 3, tzinfo=K))
if [m for m in posts() if m == "sendMessage"] != ["sendMessage"]:
    bad.append(("city news by day", posts()))

shutil.rmtree(tmp, ignore_errors=True)
print("night: all OK" if not bad else "night: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
