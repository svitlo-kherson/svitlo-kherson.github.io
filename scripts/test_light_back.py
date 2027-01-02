"""02.01.2027: the light comes back number by number during an official accident: the red post says where; the bar goes by the neighbours' words (NB_END_ON)."""
import datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
at = lambda h, m: datetime.datetime(2027, 1, 2, h, m, tzinfo=bot.KYIV)
bot._queues = lambda: [{"q": q, "times": []} for q in range(1, 7)]
ALL = [f"{q}.{s}" for q in range(1, 7) for s in (1, 2, 3)]
POST = {"at": "13:44", "d": "2027-01-02", "kind": "power", "url": "u", "text": "У громаді спостерігаються перебої з електропостачанням."}
NJ = {"date": "2027-01-02", "city": [POST], "posts": []}
bot._news = lambda: NJ
bot.channel_name, bot.links, bot.topics, bot._chat = lambda: "c", lambda: {}, lambda: {}, lambda: ""
vb, told, real = [], [], bot.time.time
bot.vb = lambda text, st: vb.append(text) or True
bot.vb_red = lambda *a, **k: True
bot.tell_subs = lambda st, sub, text, joy=False: told.append(sub)
rep = lambda subs, n, h, m, off: [{"u": f"{s}-{i}", "s": s, "off": off, "t": int(at(h, m).timestamp()) + i} for s in subs for i in range(n)]
sent = []
def send(m, **k):
    sent.append((m, k.get("text") or k.get("caption") or ""))
    return {"message_id": 5}
def tick(st, h, m):
    now = at(h, m)
    bot.time.time = lambda: now.timestamp()
    try:
        a = bot.acc_bar(st, now); bot.ab_channel(st, now, send); bot.accidents(st, now)
    finally:
        bot.time.time = real
    return a
def run(on, until=(14, 26)):
    sent.clear(); told.clear(); vb.clear()
    st = {"reports": rep(ALL, 6, 13, 38, True), "web": []}
    assert tick(st, 13, 47)["why"] == "official"
    st["reports"] += rep(on, 4, 14, 0, False)
    assert "back" not in tick(st, 14, 5)                              # ten minutes must pass: 30.12 two «є» were followed by 26 «немає»
    return st, tick(st, 14, 11)
st, a = run(["1.1", "4.3", "5.2"])
assert a["back"] == ["1.1", "4.3", "5.2"] and len(a["dark"]) == 15, a
edit = [t for m, t in sent if m.startswith("editMessage")][-1]
assert "Сусіди пишуть" in edit and "світло вже є: <b>1.1, 4.3, 5.2</b>" in edit and "ще немає: <b>1.2," in edit and "48-06-20" in edit, edit
assert sorted(told) == ["1.1", "4.3", "5.2"] and not vb, told          # their subscribers, once
n = len(sent); tick(st, 14, 13)
assert len(sent) == n and len(told) == 3                              # the same words: no more edits
# almost the whole city
most = ALL[:15]
bot.NB_END_ON = False
st, a = run(most)
assert len(a["back"]) == 15 and tick(st, 14, 40)                      # off: the bar waits for the official word
bot.NB_END_ON = True
st, a = run(ALL[:11]); assert tick(st, 14, 40)                        # 11 of 18 are not enough
st, a = run(most); assert a is not None and tick(st, 14, 20)          # not yet 15 minutes
assert tick(st, 14, 27) is None
assert any(m == "deleteMessage" for m, _ in sent) and "майже з усіх черг" in sent[-1][1] and "Офіційного повідомлення про це ще немає" in sent[-1][1], sent[-2:]
assert tick(st, 14, 29) is None and tick(st, 15, 5) is None           # the same message does not bring it back
NJ["city"] = [POST, dict(POST, at="15:10")]
assert tick(st, 15, 12)["at"] == "15:10"                              # a new official one does
# 14:28 on the day itself: 2 and 5 in the hours of the schedule, nothing announced → they count too
NJ["city"], NJ["ann_d"] = [POST], "2027-01-01"
bot._queues = lambda: [{"q": q, "times": [["12:00", "15:00"]] if q in (2, 5) else []} for q in range(1, 7)]
assert bot.nb_end_need(at(14, 0)) == 12
st, a = run(most)
assert len(a["back"]) == 15 and "2.1" in a["back"] and "5.2" in told, a
tick(st, 14, 20)
assert tick(st, 14, 27) is None
# announced from 12 to 15 for 2 and 5: they say nothing about the accident, two thirds of the rest are enough
NJ["posts"] = [{"items": [{"subs": [f"{q}.{s}" for q in (2, 5) for s in (1, 2, 3)], "from": "12:00", "to": "15:00"}]}]
assert bot.nb_end_need(at(14, 0)) == 8
st, a = run(ALL)
assert len(a["back"]) == 12 and "2.1" not in a["back"], a
print("ok")
