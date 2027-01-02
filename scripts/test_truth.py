"""«Only what we know» (TRUTH, 30.12.2026): a red alarm only by an official post, neighbours' words are named so and stay out of Viber/Facebook,
«світло дали» only when it is confirmed."""
import datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
assert bot.TRUTH
K = bot.KYIV
at = lambda h, m=0: datetime.datetime(2026, 12, 30, h, m, tzinfo=K)
NJ = {"date": "2026-12-30", "posts": [], "city": []}
bot._news = lambda: NJ
bot._queues = lambda: [{"q": q, "times": []} for q in range(1, 7)]
bot.channel_name = lambda: "c"
bot.topics = lambda: {"light": 1}
bot._chat = lambda: -100
sent, vb, told = [], [], []
send = lambda m, **k: sent.append((m, k.get("text") or k.get("caption") or "")) or {"message_id": 7}
bot.api = send
bot.vb = lambda t, *a, **k: vb.append(t) or True
bot.vb_red = lambda st, kind, t, *a: vb.append(t) or True
bot.red_send = lambda s_, name, kind, txt, now, **k: (s_("sendMessage", text=txt)["message_id"], False)
bot.tell_subs = lambda st, sub, text, joy=False: told.append(text)
bot.bump = lambda *a, **k: None
rep = lambda s, n, h, m, off=True, who="": [{"u": f"{who or s}{off}{i}", "s": s, "off": off, "t": int(at(h, m).timestamp()) + i} for i in range(n)]
real_time = bot.time.time
def tick(st, h, m):
    now = at(h, m)
    bot.time.time = lambda: now.timestamp()
    try:
        a = bot.acc_bar(st, now)
        bot.ab_channel(st, now, send); bot.big_acc_channel(st, now, send); bot.accidents(st, now)
    finally:
        bot.time.time = real_time
    return a

# five підчерги of three черги without light, no official post: no red bar, an honest post in Telegram, nothing in Viber
st = {"reports": sum((rep(s, 20, 17, 0) for s in ("4.3", "2.1", "5.2", "2.2", "5.1")), []), "web": []}
for m in (2, 6, 14, 18):
    assert tick(st, 17, m) is None and not bot.ab_line()
chan = [t for m_, t in sent if "Сусіди пишуть, що немає світла" in t]
assert chan and "Офіційного повідомлення про аварію поки немає" in chan[0], sent
assert not any("аварійні відключення" in t.lower() for _, t in sent) and not vb, (sent, vb)
q = {"reports": rep("4.1", 20, 12, 0), "web": []}
tick(q, 12, 5); q["reports"] = []; tick(q, 13, 30)
assert "майже немає" in sent[-1][1] and "повернули" not in sent[-1][1] and not vb, sent[-1]        # it only went quiet
# the official post → red everywhere at once
NJ["city"] = [{"d": "2026-12-30", "at": "17:18", "kind": "power", "url": "u", "text": "У громаді спостерігаються перебої з електропостачанням."}]
assert tick(st, 17, 20)["why"] == "official" and any("Зараз аварійні відключення" in t for _, t in sent) and len(vb) == 1
# three hours later: never as «за повідомленнями сусідів», and Viber does not hear «світло дають за графіком»
st["reports"] += sum((rep(s, 20, 20, 0) for s in ("4.3", "2.1", "5.2")), [])
sent.clear()
a = tick(st, 20, 20)                 # 02.01.2027, the owner: people still write «немає» → the bar stays, as the official one (test_still_dark.py)
assert a and a["why"] == "official" and a["at"] == "17:18" and len(vb) == 1, (a, vb)
st["reports"] = []                   # …and once they stop, it goes
assert tick(st, 20, 24) is None and any(m_ == "deleteMessage" for m_, _ in sent)
assert len(vb) == 2 and "нових офіційних повідомлень" in vb[1] and "за графіком" not in vb[1], vb
# «відновлено» → the usual «✅»
bot.AB_BACK[0] = 1
assert bot.ab_end_text({}).startswith("✅")
bot.AB_BACK[0] = 0

# «світло дали»: two «є» against twenty «немає» are not enough; five confirmed for ten minutes are
now = at(19)
base = rep("4.3", 20, 18, 20)
sure = lambda rows, h, m: bot.back_sure({"reports": base + rows, "web": []}, "4.3", at(h, m))
assert not sure(rep("4.3", 2, 18, 40, False, "a"), 19, 0)
ok = rep("4.3", 7, 18, 40, False, "a")
assert not sure(ok, 18, 45) and sure(ok, 18, 52)
assert not sure(ok + rep("4.3", 4, 18, 48, True, "z"), 18, 52)             # others still write «немає»
# the time in «світло дали» is when neighbours wrote it, not when it was confirmed; the day's summary has the same
bot.TOKEN = bot.TOKEN or "1:t"
NJ["city"] = []
sent.clear()
back = {"reports": base + ok, "web": [], "acc": {"4.3": {"t": int(at(18, 20).timestamp()), "at": "18:20", "n": 4, "mid": 5}}, "day": {"d": "2026-12-30"}}
bot.sched_now = lambda sub, now=None: ("on", "23:00", "sched")
tick(back, 18, 53)
assert back["acc"]["4.3"]["end"] == "18:40" and any("світло дали." in x for x in told), (back["acc"], told)
sent.clear()
bot.evening_summary(back, at(21, 5))
assert "недовго (кілька сусідів)" in sent[-1][1], sent[-1]
# «схоже на аварію»: old «немає» alone are not enough, fresh ones are
f = lambda rows, h, m: bot.off_fresh({"reports": rows, "web": []}, "4.3", at(h, m))
assert f(base, 18, 30) and not f(base, 18, 50) and not f(base + rep("4.3", 1, 18, 25, False, "a"), 18, 30)
print("truth ok")
