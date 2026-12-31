"""29.12: while a reminder went to ~300 people (0.75 s each) nobody was answered for minutes. The messages now wait in st["oq"] and go in
portions: a person who writes meanwhile is answered within seconds, everybody gets exactly one message, the rest survives a restart.
The clock is simulated, so the test is quick. Run: python scripts/test_queue.py"""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad = []
real_time = bot.time


class Clock:
    now = datetime.datetime(2026, 12, 29, 17, 30, 5, tzinfo=bot.KYIV).timestamp()

    def time(self):
        return self.now

    def sleep(self, s):
        self.now += max(0, s)

    def __getattr__(self, k):
        return getattr(real_time, k)


clock = bot.time = Clock()
start = clock.now


class DT(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls.fromtimestamp(clock.now, tz)


class DTM:
    datetime = DT

    def __getattr__(self, k):
        return getattr(datetime, k)


bot.datetime = DTM()
bot.TOKEN = "t"
N = 300
sb = {f"h{i}": {"c": bot._enc(1000 + i), "s": ["1.1"], "ld": 30, "mof": 1} for i in range(N)}
st = {"offset": 0, "reports": [], "sb": sb}
got, answered, blocked = {}, [], {1007}
writes = [start + 20, start + 75, start + 115]            # when a person writes to the bot


def api(m, **k):
    if m == "getMe":
        return {"username": "t"}
    if m == "getUpdates":
        due = [i for i, t in enumerate(writes) if i + 1 >= k["offset"] and t <= clock.now]
        if not due:
            nxt = min([t for i, t in enumerate(writes) if i + 1 >= k["offset"]] or [1e18])
            clock.now = min(clock.now + max(k["timeout"], 0.2), max(nxt, clock.now + 0.2))
        return [{"update_id": i + 1, "message": {"chat": {"id": 5, "type": "private"}, "text": str(i)}} for i in due]
    clock.now += 0.75
    if k.get("chat_id") in blocked:
        raise RuntimeError("HTTP 403: Forbidden: bot was blocked by the user")
    if m == "sendMessage":
        got.setdefault(k["chat_id"], []).append((clock.now, k["text"]))
    return {"message_id": 1}


saved = []
bot.api = api
bot.load = lambda: st
bot.write_out = lambda s, me: saved.append(json.loads(json.dumps(s)))
bot.handle_private = lambda s, msg: answered.append((int(msg["text"]), clock.now))
bot.ab_affects = lambda sub: False
bot.month_ask = lambda e, now, **k: ("", [])
bot.channel_invite = lambda s, e, uid, now: ("", [])
bot._news = lambda: {"date": "2026-12-29", "posts": [{"at": "15:00", "items": [{"subs": ["1.1"], "from": "18:00", "to": "21:00"}]}]}
for f in ("remind_donate", "set_meta", "members", "acc_bar", "autopost", "daily_board", "accidents", "fact_track", "light_board", "topic_boards",
          "new_topics_hello", "meet_hello", "tmp_cleanup", "evening_summary", "gpv_changed", "daily_prompt", "chat_question", "morning_digest",
          "hist_record", "weekly_personal", "monthly_thanks", "weekly_quiz", "jobs_digest", "greet_new", "prune_city", "web_reports", "acc_followup",
          "big_acc_channel", "vb_ann", "weekly_extra", "city_rubric", "sunday_post", "pin_post", "weather_post", "vb_pic", "early_back", "weekly_owner", "weekly_channel", "tomorrow_channel",
          "market_digest", "newyear_post", "xmas_post", "water_post", "ideas_hello", "site_lessons", "triage_misses", "city_renames", "ab_channel",
          "remind_back", "chat_back_ask", "back_notify"):
    fn = (lambda name: (lambda *a, **k: None))(f)
    fn.__name__ = f
    setattr(bot, f, fn)

bot.city_week.run = bot.lively.weekly_talk = bot.lively.invite = bot.citymenu.hello = bot.columns.run = bot.finds.run = bot.masters.invite = lambda *a, **k: None      # they look at the real clock and send their own messages (test_lively.py)
bot.wait(120)
if clock.now - start > 135:
    bad.append(("the cycle must not run much over its 120 s", clock.now - start))
if not 100 < len(got) < N:
    bad.append(("after one cycle: many are sent, not all", len(got)))
if not saved[-1].get("oq"):
    bad.append("the rest of the queue must be saved for the next cycle")
size = len(json.dumps(saved[-1]["oq"], ensure_ascii=False)) if saved[-1].get("oq") else 0
if size > 40000:
    bad.append(("equal texts are kept once", size))
st = json.loads(json.dumps(saved[-1]))                      # the next cycle starts from the file
bot.wait(120)
bot.wait(120)
lat = [round(t - writes[i], 1) for i, t in answered]
if len(lat) != 3 or max(lat) > bot.SEND_SLICE + 3:
    bad.append(("a person waits for an answer too long", lat))
if len(got) != N - 1 or any(len(v) != 1 for v in got.values()):
    bad.append(("everyone exactly once", len(got), [k for k, v in got.items() if len(v) != 1][:5]))
if "h7" in st["sb"] or "oq" in st:
    bad.append("a person who blocked the bot is removed; the queue is empty at the end")

# too late is never sent; an unsubscribed person gets nothing; without wait() a message goes at once
bot.QUEUE_ON, got2 = True, len(got)
s = {"sb": {"a": {}}}
bot.mass_send(s, "a", bot._enc(1), clock.now + 60, text="old")
bot.mass_send(s, "gone", bot._enc(2), text="x")
clock.now += 180
if bot.flush_out(s) or len(got) != got2 or "oq" in s:
    bad.append(("expired / unsubscribed", s))
bot.QUEUE_ON = False
bot.mass_send(s, "a", bot._enc(3), text="now")
if 3 not in got or "oq" in s:
    bad.append("direct send")
if "oq" not in bot.PRIVATE:
    bad.append("the queue names recipients: it must be sealed in bot.json")

print("\n".join(map(str, bad)) or f"queue: all OK (answers after {lat} s, 299 messages, saved rest {size} bytes)")
sys.exit(1 if bad else 0)
