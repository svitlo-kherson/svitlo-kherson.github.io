"""The «Світло» topic of the chat, after reading a week of it (27.12): підчерги written as people write them, one bot answer
per підчерга in 20 minutes (the next reports get ✍ and the count grows), no «має бути» lecture, a calm «що таке аварія».
Run: python scripts/test_chatreply.py"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402

bad = []
for t, want in (("5.2зникло світло", ["5.2"]), ("5_2 нет света", ["5.2"]), ("6 2 світла немає!!!", ["6.2"]), ("3:3 без світла", ["3.3"]),
                ("Підчерга 6.2нема світла", ["6.2"]), ("4,3 где свет?", ["4.3"]), ("ХБК не мае світла з 16.30", []),
                ("нема с 9.45, графік 5.2", ["5.2"]), ("о 6:30 вимкнули", []), ("Пр. 200лет 20 без света с 19.00", []), ("4.4 дали", [])):
    if bot.subs_in(t) != want:
        bad.append(("subs_in", t, bot.subs_in(t)))

sent = []
mid = [100]


def api(m, **k):
    sent.append((m, k))
    mid[0] += 1
    return {"message_id": mid[0]}


bot.api = api
bot.forward_to_admins = lambda *a, **k: None
LATER = f"{(time.gmtime().tm_hour + 6) % 24:02d}:00"      # the next outage is hours away at any time of the run (1.01: at 17:30 «18:00» meant «switched off a little early»)
bot.sched_now = lambda sb, now=None: ("on", LATER, "sched")
bot.count_off = lambda st, sb: 3
st = {"sb": {}, "reports": [], "grp": {}}
tp = {"light": 8}


def msg(uid, text, n):
    return {"chat": {"id": -1}, "from": {"id": uid}, "text": text, "message_id": n, "message_thread_id": 8}


bot.light_reply(st, msg(1, "4.3 немає світла", 1), tp)
first = [k for m, k in sent if m == "sendMessage"]
if len(first) != 1 or "має бути" in first[0]["text"] or "1549" not in first[0]["text"]:
    bad.append(("first answer", first))
sent.clear()
bot.light_reply(st, msg(2, "4.3світла немає", 2), tp)
kinds = [m for m, k in sent]
if "sendMessage" in kinds or "setMessageReaction" not in kinds or "editMessageText" not in kinds:
    bad.append(("second report in 20 min must be ✍ + edit, not a new answer", kinds))
sent.clear()
bot.light_reply(st, msg(3, "6.2 немає", 3), tp)                 # another підчерга — its own answer
if [m for m, k in sent].count("sendMessage") != 1:
    bad.append(("other підчерга", [m for m, k in sent]))
sent.clear()
st["lrb"]["4.3"]["t"] = time.time() - 1500                      # 25 minutes later — a fresh answer again
bot.light_reply(st, msg(4, "4.3 досі немає", 4), tp)
if [m for m, k in sent].count("sendMessage") != 1:
    bad.append(("after 20 min", [m for m, k in sent]))

# «світла нема» with nothing else: a gentle ask once, then only 👀
sent.clear()
bot.light_reply(st, msg(5, "Світла нема", 5), tp)
a = [k["text"] for m, k in sent if m == "sendMessage"]
if not a or "Не зміг" in a[0] or "підчергу" not in a[0]:
    bad.append(("gentle ask", a))
sent.clear()
st["grp"][bot.who(5)]["lr"] = 0
bot.light_reply(st, msg(5, "Світла досі нема", 6), tp)
if [m for m, k in sent] != ["setMessageReaction"]:
    bad.append(("second ask the same day must be 👀 only", [m for m, k in sent]))

# what an accident is — once in 3 hours
sent.clear()
if not bot.acc_faq(st, msg(6, "Подскажите, что означает авария?", 7), tp) or "Укренерго" not in sent[-1][1]["text"]:
    bad.append(("faq", sent[-1:]))
sent.clear()
if bot.acc_faq(st, msg(7, "Какая авария? Не выдумывайте", 8), tp) or sent:
    bad.append(("faq repeated within 3 hours",))

# 27.12 night: an official accident — no «ХМВА не оголошувала, схоже на аварію»; one short reply in 2 hours, then ✍
bot.AB_NOW = {"why": "official", "at": "20:31", "since": "20:56", "subs": []}
sent.clear()
st2 = {"sb": {}, "reports": [], "grp": {}}
bot.light_reply(st2, msg(41, "5.3 немає світла", 401), tp)
txt = [k.get("text", "") for m_, k in sent if m_ == "sendMessage"]
if not (txt and "в Херсоні" in txt[0] and "може не діяти" in txt[0] and "по всьому місту" not in txt[0]
        and "не оголошувала" not in txt[0] and st2.get("ab_lr_msg")):
    bad.append(("official accident reply", txt, st2.get("ab_lr_msg")))
# 02.01: the next full reply after half an hour, it explains ✍; at the end of the accident every one of them is marked
say2 = lambda uid, mid: (sent.clear(), bot.light_reply(st2, msg(uid, "6.2 немає світла", mid), tp), [m_ for m_, k in sent])[2]  # noqa: E731
if "✍ означає" not in txt[0] or "sendMessage" in say2(51, 411):
    bad.append(("✍ explained, then only ✍", sent))
st2["ab_lr"] -= 1801
if "sendMessage" not in say2(52, 412) or len(st2["ab_lr_msg"]) != 2:
    bad.append(("again after half an hour", sent))
was_ab, bot.AB_NOW, closed = bot.AB_NOW, {}, []
bot.ab_close_reply(st2, send=lambda m_, **k: closed.append(k["text"]))
bot.AB_NOW = was_ab
if len(closed) != 2 or "завершився" not in closed[0]:
    bad.append(("both replies marked", closed))
# when neighbours already report light is back, the reply mentions it honestly
sent.clear()
t_now = time.time()
st3 = {"sb": {}, "reports": [{"u": f"on{i}", "s": "4.3", "off": False, "t": t_now} for i in (1, 2)], "grp": {}}
bot.light_reply(st3, msg(43, "5.3 немає світла", 403), tp)
txt3 = [k.get("text", "") for m_, k in sent if m_ == "sendMessage"]
if not (txt3 and "4.3" in txt3[0] and "світло є" in txt3[0]):
    bad.append(("official accident reply with neighbours on", txt3))
sent.clear()
bot.light_reply(st2, msg(42, "1.2 нема світла", 402), tp)
if [m_ for m_, k in sent if m_ == "sendMessage"]:
    bad.append(("second report in the hour must get only ✍", sent))
# and no «5.3: схоже на аварію» posts in the topic
sent.clear()
bot.count_off = lambda st, sb: 9
bot.live_users = lambda st, sb, now=None, web=True: ({1, 2, 3}, set())
bot.ended_recently = lambda sub, now=None: ""
bot.near_off = lambda k, now: False
bot.sched_now = lambda sb, now=None: ("on", "06:00", "sched")
bot.topics = lambda: {"light": 8}
bot._chat = lambda: -1
bot.accidents({"sb": {}, "reports": []})
if [k for m_, k in sent if m_ == "sendMessage"]:
    bad.append(("no accident posts during an official accident", sent[:1]))
bot.AB_NOW = {}

print("\n".join(map(str, bad)) or "chat reply: all OK")
sys.exit(1 if bad else 0)
