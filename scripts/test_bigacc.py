"""«Світло не повернули після 18:00» (reports.json «after») and the silent channel post about a big accident."""
import datetime, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
bot.TRUTH = False   # the rules before 30.12.2026, 21:49 (the switch stays); the new ones: test_truth.py
K = bot.KYIV
day = datetime.datetime(2026, 12, 25, tzinfo=K)
at = lambda h, m: day + datetime.timedelta(hours=h, minutes=m)
bot._news = lambda: {"date": "2026-12-25", "posts": [{"items": [{"subs": ["6.1", "6.2", "6.3"], "from": "15:00", "to": "18:00"}]}]}
bot._queues = lambda: [{"q": q, "times": []} for q in range(1, 7)]
# after_end
assert bot.after_end("6.2", at(18, 30).timestamp()) == "18:00"
assert bot.after_end("6.2", at(17, 30).timestamp()) == ""          # still in the outage
assert bot.after_end("6.2", at(21, 30).timestamp()) == ""          # more than 3 h ago
assert bot.after_end("5.1", at(18, 30).timestamp()) == ""          # not announced for 5.1

posts = []
def send(m, **k):
    posts.append((m, k))
    return {"message_id": 77}
bot.channel_name = lambda: "svitlokherson"
bot.ended_recently = lambda sub, now=None: ""
bot.bump = lambda st, k: None
def rep(sub, n_bot, n_web, t, off=True):
    r = [{"u": f"{sub}b{i}", "s": sub, "off": off, "t": int(t)} for i in range(n_bot)]
    return r, [{"s": sub, "off": off, "t": int(t), "n": n_web}] if n_web else []
now = at(18, 50)
r1, w1 = rep("6.2", 10, 8, now.timestamp() - 600)
r2, w2 = rep("6.3", 9, 8, now.timestamp() - 600)
st = {"reports": r1 + r2, "web": w1[:1] + [dict(w1[0], t=w1[0]["t"] - 600)] + w2 + [dict(w2[0], t=w2[0]["t"] - 600)]}
bot.BIG_ON = False
bot.big_acc_channel(st, now, send); assert not posts                 # off until the owner says yes
bot.BIG_ON = True
bot.big_acc_channel(st, now.replace(hour=22), send); assert not posts   # not at night
bot.big_acc_channel(st, now, send)
assert len(posts) == 1 and posts[0][0] == "sendMessage" and posts[0][1]["disable_notification"], posts
txt = posts[0][1]["text"]
assert "не повернули після 18:00" in txt and "6.2" in txt and "6.3" in txt and "48-06-20" in txt, txt
bot.big_acc_channel(st, now, send); assert len(posts) == 1           # the same accident: no second post
# 5.1 joins later (an accident, not after an outage) → the same post is edited
r3, w3 = rep("5.1", 12, 8, now.timestamp())
st["reports"] += r3; st["web"] += w3 + [dict(w3[0], t=w3[0]["t"] - 600)]
bot.big_acc_channel(st, now + datetime.timedelta(minutes=5), send)
assert posts[-1][0] == "editMessageText" and "Світла немає не за графіком: 5.1" in posts[-1][1]["text"], posts[-1]
# light back everywhere → «✅ … повернули»
later = now + datetime.timedelta(minutes=30)
st["reports"] = [{"u": f"x{s_}{i}", "s": s_, "off": False, "t": int(later.timestamp())} for s_ in ("6.2", "6.3", "5.1") for i in range(3)]
st["web"] = []
bot.big_acc_channel(st, later, send)
assert posts[-1][0] == "editMessageText" and "повернули" in posts[-1][1]["text"], posts[-1]
n = len(posts); bot.big_acc_channel(st, later, send); assert len(posts) == n   # closed: nothing more
# only site taps, few from the bot → no post
st = {"reports": rep("4.1", 2, 0, now.timestamp())[0], "web": [{"s": "4.1", "off": True, "t": int(now.timestamp()) - 60 * i, "n": 8} for i in (0, 10, 20)]}
bot.big_acc_channel(st, now, send); assert len(posts) == n
print("ok")
# 26.12: «maybe» (the schedule says an outage, ХМВА has not announced yet) and «just before an outage» are not accidents
posts.clear()
st = {"reports": rep("4.3", 10, 0, now.timestamp())[0], "web": [{"s": "4.3", "off": True, "t": int(now.timestamp()) - 60 * i, "n": 8} for i in (0, 10)]}
real_sched = bot.sched_now
bot.sched_now = lambda sub, now=None: ("maybe", "09:00", "12:00")
bot.big_acc_channel(st, now, send); assert not posts
bot.sched_now = lambda sub, now=None: ("on", f"{(now.hour + (1 if now.minute >= 30 else 0)) % 24:02d}:{(now.minute + 30) % 60:02d}", "ann")
bot.big_acc_channel(st, now, send); assert not posts                   # the outage starts in 30 minutes (no false alarm)
# cooldown: a subqueue closed <60 min ago must not trigger a duplicate post for itself
bot.sched_now = lambda sub, now=None: ("on", "", "ann")
st_cd = {"reports": rep("4.3", 10, 0, now.timestamp())[0], "web": [{"s": "4.3", "off": True, "t": int(now.timestamp()) - 60, "n": 8}],
         "big": {"d": now.date().isoformat(), "n": 1, "last_closed": {"4.3": int(now.timestamp()) - 20 * 60}}}
bot.big_acc_channel(st_cd, now, send); assert not posts
# an open post whose підчерги turn out to be in an announced outage → one correction (only once the owner switched it on)
bot.sched_now = lambda sub, now=None: ("on", "", "ann")
bot.big_acc_channel(st, now, send); assert posts and posts[-1][0] == "sendMessage"
bot.sched_now = lambda sub, now=None: ("ann", "09:00", "12:00")
n = len(posts)
bot.BIG_FIX_ON = False
bot.big_acc_channel(st, now, send); assert len(posts) == n
bot.BIG_FIX_ON = True
bot.big_acc_channel(st, now, send)
assert posts[-1][0] == "editMessageText" and "це за графіком, а не аварія" in posts[-1][1]["text"] and "09:00 до 12:00" in posts[-1][1]["text"], posts[-1]
n = len(posts); bot.big_acc_channel(st, now, send); assert len(posts) == n
bot.sched_now = real_sched
print("ok2")
