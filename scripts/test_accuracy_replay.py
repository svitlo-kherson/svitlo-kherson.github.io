"""Replay of 26.12.2026 morning on the real schedule: queue 4 is off 09:00–12:00 by the schedule, ХМВА announced it only at 09:06.
Neighbours wrote «немає» from 08:55. Neither the chat («схоже на аварію») nor the channel (big accident) may call it an accident,
and the site/bot must not say «Світла немає не за графіком» for queue 4 after 09:00."""
import datetime, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
K = bot.KYIV
day = datetime.datetime(2026, 12, 26, tzinfo=K)
at = lambda h, m: day + datetime.timedelta(hours=h, minutes=m)
q4 = [["00:00", "03:00"], ["09:00", "12:00"], ["18:00", "21:00"]]
bot._queues = lambda: [{"q": q, "times": q4 if q == 4 else [["06:00", "09:00"], ["15:00", "18:00"]]} for q in range(1, 7)]
early = {"date": "2026-12-26", "posts": [{"at": "07:00", "items": [{"subs": ["3.1", "6.2"], "from": "06:00", "to": "09:00"}]}]}
late = {"date": "2026-12-26", "posts": early["posts"] + [{"at": "09:06", "items": [{"subs": ["1.1", "1.2", "1.3", "4.1", "4.2", "4.3"], "from": "09:00", "to": "12:00"}]}]}
bot.subs = lambda: [f"{q}.{n}" for q in range(1, 7) for n in (1, 2, 3)]
assert "4.3" in bot.subs()
bot.channel_name = lambda: "svitlokherson"
bot.bump = lambda st, k: None
sent = []
send = lambda m, **k: sent.append((m, k)) or {"message_id": 70}
bot.api = send
for news, t in ((early, at(8, 50)), (early, at(9, 5)), (late, at(9, 7)), (late, at(10, 40))):
    bot._news = lambda n=news: n
    rows = [{"u": f"u{i}", "s": s_, "off": True, "t": int((at(8, 55) + datetime.timedelta(minutes=i % 9)).timestamp())} for i in range(20) for s_ in ("4.3", "4.2")]
    st = {"reports": rows, "web": [], "acc": {}, "sb": {}}
    k = bot.sched_now("4.3", t)
    real_time = bot.time.time
    bot.time.time = lambda t=t: t.timestamp()
    try:
        bot.big_acc_channel(st, t, send)
        try:
            bot.accidents(st, t)
        except TypeError:
            bot.accidents(st)
    finally:
        bot.time.time = real_time
    posted = [x for x in sent if x[0] == "sendMessage" and ("не за графіком" in x[1].get("text", "") or "аварі" in x[1].get("text", "").lower())]
    assert not posted, (t.strftime("%H:%M"), k, posted[:1])
    if t.hour >= 9:
        assert k[0] in ("ann", "maybe"), (t, k)       # from 09:00 queue 4 is off by the schedule — never «on»
print("ok")
