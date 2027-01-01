"""31.12: what the bot said wrongly on the last evening of the year. «ХМВА відключення не оголошувала» about підчерги whose announced outage
had ended without light, «аварія» 13 minutes before an announced outage, «нових повідомлень майже немає» while «є» was coming in, a corrected підчерга.
Run: python scripts/test_late31.py"""
import datetime
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot  # noqa: E402

K = bot.KYIV
D = "2026-12-31"
at = lambda h, m=0: datetime.datetime(2026, 12, 31, h, m, tzinfo=K)
NJ = {"date": D, "city": [], "posts": [
    {"items": [{"subs": ["3.1", "3.2", "3.3", "6.1", "6.2", "6.3"], "from": "15:00", "to": "18:00"}]},
    {"items": [{"subs": ["1.1", "1.2", "1.3", "4.1", "4.2", "4.3"], "from": "18:00", "to": "21:00"}]}]}
bot._news = lambda: NJ
W = {1: [("18:00", "21:00")], 2: [("21:00", "00:00")], 3: [("15:00", "18:00")]}
bot._queues = lambda: [{"q": q, "times": W[(q - 1) % 3 + 1]} for q in range(1, 7)]
bot.channel_name = lambda: "c"
bot.topics = lambda: {"light": 8, "general": 6}
bot._chat = lambda: -100
bot.AB_NOW = {}
bot.TOKEN = bot.TOKEN or "1:t"
sent, told = [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 100 + len(sent)}
bot.red_send = lambda s_, name, kind, txt, now, **k: (s_("sendMessage", text=txt)["message_id"], False)
bot.tell_subs = lambda st, sub, text, joy=False: told.append(text)
bot.is_admin = lambda chat, uid: False
rep = lambda s, n, h, m, off=True, who="": [{"u": f"{who or s}{off}{i}", "s": s, "off": off, "t": int(at(h, m).timestamp()) + i} for i in range(n)]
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


texts = lambda: [k.get("text") or k.get("caption") or "" for _, k in sent]
new = lambda *rows: {"reports": sum(rows, []), "web": [], "grp": {}, "sb": {}}


def chat(st, text, uid=5, mid=50):
    sent.clear()
    bot.light_reply(st, {"chat": {"id": -100}, "from": {"id": uid}, "text": text, "message_id": mid, "message_thread_id": 8, "date": int(Clock.NOW.timestamp())}, bot.topics())
    return " ".join(texts())


try:
    # 14:47, the outage is announced from 15:00: switched off early, not an accident
    clock(14, 47)
    for t in (chat(new(rep("6.2", 2, 14, 45)), "6.2 відключили на 15 хвилин раніше ніж за графіком"), chat(new(rep("6.2", 7, 14, 45)), "Почему выключают раньше графика? 6.2"),
              bot.after_report("6.2", True, new())[0]):
        assert "15:00" in t and "раніше" in t and "аварі" not in t, t
    assert "не оголошували" not in bot.light_board_text(new(rep("6.2", 7, 14, 45)))
    # 21:08: eight minutes after the end — late, not an accident, in every answer
    clock(21, 8)
    st = new(rep("4.3", 11, 21, 2))
    for t in (chat(st, "4.3 где свет??"), chat(new(rep("4.3", 3, 21, 2)), "4.3 світла немає"), bot.after_report("4.3", True, st)[0]):
        assert "21:00" in t and "15–40" in t and "аварію" not in t and "аварійне" not in t, t
    b = bot.light_board_text(st)
    assert "⏳" in b and "не оголошували" not in b and "світло мали дати о 21:00, але багато сусідів" in b, b
    # 21:45: still nothing — «не повернули після 21:00», never «ХМВА не оголошувала»
    clock(21, 45)
    st = new(rep("1.3", 9, 21, 30), rep("4.3", 20, 21, 30))
    assert "мали дати о <b>21:00</b>" in chat(st, "1.3 немає"), texts()
    sent.clear()
    bot.accidents(st)
    x = texts()[-1]
    assert "Світло не повернули після 21:00: 1.3, 4.3" in x and "не оголошувала" not in x and "аварію" not in x, texts()
    # light came back, then went off again: that is an accident
    clock(22, 10)
    assert bot.why_dark("1.3", st=new(rep("1.3", 3, 21, 20, False)))[0] == "" and bot.why_dark("1.3", st=new())[0] == "after"
    # nothing announced at all: as before
    clock(14, 0)
    st = new(rep("2.1", 9, 13, 50))
    assert "аварійне" in chat(st, "2.1 немає"), texts()
    sent.clear()
    bot.accidents(st)
    assert "2.1: схоже на аварію" in texts()[0], texts()
    assert "не повернули після 18:00: 3.1</b>" in bot.many_text(["2.1", "3.1"], {"3.1": "18:00"}) and "Схоже на аварію: 2.1<" in bot.many_text(["2.1", "3.1"], {"3.1": "18:00"})
    # the day's summary
    clock(21, 0)
    sent.clear()
    bot.evening_summary({"reports": [], "day": {"d": D, "acc": [["3.1", "18:40", "18:44", 28, "18:00"], ["2.1", "13:50", "14:20", 9]]},
                         "acc": {"3.2": {"mid": 1, "at": "18:40", "n": 17, "af": "18:00"}}})
    x = texts()[0]
    assert "3.1</b> — мали дати о 18:00, дали близько 18:30 (багато" in x and "3.2</b> — мали дати о 18:00, досі немає" in x and "2.1</b> — з 14:00 до 14:30" in x, x
    # the channel: «є» just began → wait; ten minutes later → «світло повернули» with the true time
    clock(18, 41)
    st = new(rep("6.2", 20, 18, 5))
    bot.big_acc_channel(st)
    assert st["big"]["cur"]["mid"], sent
    st["reports"] += rep("6.2", 12, 18, 42, False, "6.2True")
    st["reports"] = [r for r in st["reports"] if r["t"] > at(18, 40).timestamp() or int(r["u"][7:]) > 11]
    clock(18, 44)
    sent.clear()
    bot.big_acc_channel(st)
    assert not st["big"]["cur"].get("closed") and not any("майже немає" in x for x in texts()), texts()
    clock(18, 54)
    bot.big_acc_channel(st)
    assert "18:42 — сусіди пишуть, що світло повернули" in texts()[-1], texts()
    # «5.3 вимкнули» corrected to «5.2»: the report and the answer follow
    clock(14, 0)
    st = new()
    chat(st, "5.3 вимкнули. Таке...")
    sent.clear()
    bot.handle_edit({"chat": {"id": -100}, "from": {"id": 5}, "text": "5.2 вимкнули. Таке...", "message_id": 50, "message_thread_id": 8, "date": int(at(14).timestamp())}, st)
    assert [r["s"] for r in st["reports"]] == ["5.2"] and "Підчерга 5.2" in texts()[-1] and sent[0][0] == "deleteMessage", (st["reports"], sent)
    sent.clear()
    bot.handle_edit({"chat": {"id": -100}, "from": {"id": 5}, "text": "5.2 вимкнули!", "message_id": 50, "message_thread_id": 8, "date": int(at(14).timestamp())}, st)
    assert not sent, sent
    # the private «Де світло» eight minutes after the end; «підчерга» is not a street
    clock(21, 8)
    for rows in ([], rep("4.3", 5, 21, 2)):
        sent.clear()
        bot.impatient_answer(new(rows), 7, 7, "4.3 де світло")
        x = texts()[-1]
        assert "закінчилося о <b>21:00</b>" in x and "зараз має бути" not in x and "аварію" not in x, x
    st = new()
    for t in ("Підчерга", "підчерги", "подочередь", "Перекопськаа"):
        bot.note_miss(st, 1, t)
    assert list(st["missn"]) == ["перекопськаа"], st["missn"]
finally:
    bot.time.time, bot.datetime.datetime = real, RealDT
print("late31 ok")
