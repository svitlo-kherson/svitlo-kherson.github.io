"""01.01.2027: the chat and the private answers of the first day of the year, with an official accident post at 13:49.
Run: python scripts/test_jan1.py"""
import datetime
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot  # noqa: E402

K = bot.KYIV
at = lambda h, m=0: datetime.datetime(2027, 1, 1, h, m, tzinfo=K)
NJ = {"date": "2027-01-01", "ann_d": "2027-01-01", "city": [], "posts": [{"items": [{"subs": ["1.3", "4.3"], "from": "09:30", "to": "12:00"}]}]}
bot._news = lambda: NJ
W = {1: [("00:00", "03:00"), ("09:00", "12:00"), ("18:00", "21:00")], 2: [("03:00", "06:00"), ("12:00", "15:00"), ("21:00", "24:00")], 3: [("06:00", "09:00"), ("15:00", "18:00")]}
bot._queues = lambda: [{"q": q, "times": W[(q - 1) % 3 + 1]} for q in range(1, 7)]
bot.topics = lambda: {"light": 8, "general": 6}
bot._chat = lambda: -100
bot.is_admin = lambda chat, uid: False
bot.forward_to_admins = lambda *a, **k: True
bot.AB_NOW = {}
bot.TOKEN = bot.TOKEN or "1:t"
OFFICIAL = {"why": "official", "since": "13:51", "at": "13:49", "at_date": "2027-01-01", "subs": []}
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 100 + len(sent)}
real, RealDT = bot.time.time, datetime.datetime


class Clock(datetime.datetime):
    NOW = at(12)

    @classmethod
    def now(cls, tz=None):
        return cls.NOW


def clock(h, m):
    Clock.NOW = at(h, m)
    bot.time.time = Clock.NOW.timestamp
    bot.datetime.datetime = Clock


rep = lambda s, n, h, m, off=True: [{"u": f"{s}{off}{i}", "s": s, "off": off, "t": int(at(h, m).timestamp()) + i} for i in range(n)]
new = lambda *rows: {"reports": sum(rows, []), "web": [], "grp": {}, "sb": {}}


def chat(st, text, mid=50, reply=None):
    sent.clear()
    m = {"chat": {"id": -100}, "from": {"id": 5}, "text": text, "message_id": mid, "message_thread_id": 8, "date": int(Clock.NOW.timestamp())}
    bot.light_reply(st, {**m, **({"reply_to_message": reply} if reply else {})}, bot.topics())
    return " ".join(k.get("text") or "" for _, k in sent)


last = lambda st: (st["reports"][-1]["s"], st["reports"][-1]["off"]) if st["reports"] else None
try:
    # an outage that began at 13:38 is not «switched off a little before 15:00»; one that began at 14:40 is
    clock(14, 30)
    assert bot.why_dark("3.2", st=new(rep("3.2", 4, 13, 40), rep("3.2", 2, 14, 20)))[0] != "early"
    assert bot.why_dark("3.2", st=new(rep("3.2", 4, 13, 40), rep("3.2", 2, 14, 10, False)))[0] == "early"      # light came back in between
    clock(14, 45)
    assert bot.why_dark("3.2", st=new(rep("3.2", 4, 14, 40)))[0] == "early"
    # short signs
    clock(14, 25)
    st = new(rep("3.3", 5, 13, 40))
    assert "записали, що світло є" in chat(st, "3.3+") and last(st) == ("3.3", False), sent
    st = new(rep("5.1", 5, 13, 40))
    assert "записали, що світло є" in chat(st, "5.1 +") and last(st) == ("5.1", False)
    st = new()
    chat(st, "1.3 тоже минус")
    assert last(st) == ("1.3", True)
    x = chat(new(), "Наша очередь 4/2")
    assert "4.2" in x and "Очеретов" not in x, x
    assert bot.subs_in(bot.light_norm("Перекопська 4/2")) == [] and bot.short_sub("Перекопська 4/2") == "Перекопська 4/2" and bot.short_sub("1/2 години") == "1/2 години"
    # «Ні» to «записали, що світло є»
    st = new()
    x = chat(st, "5.2 дали")
    bot_msg = {"message_id": 100 + len(sent), "from": {"id": 1, "is_bot": True}, "text": "💡 Підчерга 5.2: записали, що світло є."}
    chat(st, "Ні", 51, bot_msg)
    assert last(st) == ("5.2", True) and len(st["reports"]) == 1 and "5.2" in sent[-1][1].get("text", ""), (st["reports"], sent)
    chat(st, "Ні", 52, bot_msg)
    assert len(st["reports"]) == 1
    # the official accident is in every answer
    clock(14, 5)
    bot.AB_NOW = OFFICIAL
    st = new(rep("4.3", 6, 13, 40))
    st["sb"] = {bot.who(5): {"s": ["4.3"], "c": ""}}
    for t in ("немає світла", "де світло", "коли дадуть світло?", "скільки ще чекати?"):
        sent.clear()
        bot.handle_private(st, {"chat": {"id": 5, "type": "private"}, "from": {"id": 5, "first_name": "x"}, "text": t, "message_id": 1})
        x = " ".join(k.get("text") or "" for _, k in sent)
        assert "аварійні відключення" in x and "13:49" in x and "1549" in x and "нічого не оголошувала" not in x.split("Сьогодні")[0] and "мали дати" not in x, (t, x)
    # «5,2 коли відключать» asks when it goes off; the whole private answer does not open with «Зараз світло є» during an accident
    assert "можуть вимкнути до <b>15:00</b>" in chat(new(), "5.2 коли відключать")
    clock(16, 10)
    for t in ("5,2 коли відключать", "когда отключат 5.2?", "5.2 коли буде відключення"):
        x = chat(new(), t)
        assert "наступне можливе о <b>21:00</b>" in x and "аварійні відключення" in x and "Коли дадуть" not in x, (t, x)
    assert "Коли дадуть світло, поки не відомо" in chat(new(), "5.2 коли дадуть?")
    sent.clear()
    bot.handle_private(new(), {"chat": {"id": 5, "type": "private"}, "from": {"id": 5, "first_name": "x"}, "text": "5,2 коли відключать", "message_id": 1})
    x = " ".join(k.get("text") or "" for _, k in sent)
    assert "аварійні відключення" in x and "Зараз світло є" not in x and "21:00" in x, x
    bot.AB_NOW = {}
    x = chat(new(), "5.2 коли відключать")
    assert "21:00" in x and "аварійн" not in x.lower(), x
    bot.AB_NOW = OFFICIAL
    clock(14, 5)
    x = bot.after_report("4.3", True, st)[0]
    assert "аварійні відключення" in x and "мали дати" not in x, x
    assert "відключення не оголошували" not in bot.light_board_text(st)
    # 18:27, «1.2 отключили по графику»: in the hours of the schedule, not announced — «за графіком», never «аварія» (the owner's choice)
    clock(18, 35)
    bot.AB_NOW = {}
    priv = lambda st, t: (sent.clear(), bot.handle_private(st, {"chat": {"id": 5, "type": "private"}, "from": {"id": 5, "first_name": "x"}, "text": t, "message_id": 1}),
                          " ".join(k.get("text") or "" for _, k in sent))[2]
    dark = lambda: new(rep("1.2", 6, 18, 5))
    for x in (chat(dark(), "1.2 отключили по графику"), chat(dark(), "1.2 де світло?"), priv(dark(), "1.2 немає світла"), priv(dark(), "1.2 коли дадуть"), bot.after_report("1.2", True, dark())[0]):
        assert "вимкнули за графіком" in x and "21:00" in x and "1549" in x and "аварі" not in x.lower().replace("аварійна", ""), x
    early = new(rep("1.2", 6, 14, 10))             # dark since the afternoon: that is not the schedule
    assert "схоже на аварію" in chat(early, "1.2 немає") and "вимкнули за графіком" not in str(sent)
    st = new(rep("1.2", 6, 18, 31))
    st["sb"] = {bot.who(7): {"s": ["1.2"], "c": bot._enc(7)}}
    sent.clear()
    bot.mass_send = lambda s_, h_, c_, **k: sent.append(("mass", k))
    bot.accidents(st, Clock.NOW)
    x = " ".join(k.get("text") or "" for _, k in sent)
    assert x.count("вимкнули за графіком") == 2 and "аварі" not in x and not (st.get("fx") or {}).get("acc"), x
    # their own word is «немає», the site's «є» is retold; a story about yesterday gets no answer
    st = new()
    chat(st, "3.1 ще немає, а пишуть вже є")
    assert last(st) == ("3.1", True)
    assert not chat(new(rep("4.2", 5, 18, 5)), "вчора 4.2 з 18 по 21, вкл в 20.40")
    assert chat(new(), "вчора 4.2 не було, а сьогодні коли?")
finally:
    bot.time.time, bot.datetime.datetime = real, RealDT
print("jan1 ok")
