"""«Херсон сьогодні»: real data of 29.12.2026, every state of the day, no strikes, one post a day in Telegram, the old text in Viber."""
import datetime, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot, rubric, today_post as tp
K = bot.KYIV
at = lambda h, m=0, d=29: datetime.datetime(2026, 12, d, h, m, tzinfo=K)
ALL = [f"{q}.{i}" for q in range(1, 7) for i in (1, 2, 3)]
Q = lambda *qs: [f"{q}.{i}" for q in qs for i in (1, 2, 3)]
P = lambda subs, a, b, **k: dict({"items": [{"subs": subs, "from": a, "to": b}], "cancel": False}, **k)
NJ = {"date": "2026-12-29", "posts": [P(Q(3, 6), "06:00", "09:00"), P(Q(1, 4), "09:00", "12:00")], "city": [], "next": {"date": "2026-12-30", "posts": []},
      "transport": {"bus": ["3", "4"], "trol": ["9", "11"], "at": "08:30", "d": "2026-12-29"},
      "weather": [{"day": "2026-12-29", "text": "Вночі та вранці туман, видимість 200–500 м", "level": 1, "kinds": ["fog"], "am": True, "id": 1}]}
bot._news = lambda: NJ
bot.subs = lambda: ALL
bot.weather_line = lambda st: "🌡 Погода: +2…+4°, хмарно\n🌅 Світловий день: 07:33–16:09"
bot.AB_NOW = {}
t = tp.text(at(8, 43), {})
assert t.startswith("☀️ <b>Херсон сьогодні — вівторок, 29 грудня</b>\n\n💡 <b>Світло.</b> Оголосила ХМВА:\n🔌 черги 3 і 6 — до 09:00\n🔌 черги 1 і 4 — з 09:00 до 12:00\n"), t
assert "Повідомлень ХМВА про перебої немає" in t and "Автобуси: 3, 4. Тролейбуси: 9, 11." in t, t
assert "+2…+4°, хмарно. ⚠️ Вночі та вранці туман, видимість 200–500 м. Темніє о 16:09." in t, t
assert "Наш Херсон" not in t                                        # Tuesday: the whole story comes at noon
assert "до 12:00" in tp.text(at(10), {}) and "черги 3" not in tp.text(at(10), {})
late = tp.text(at(17), {})
assert "вже закінчилися" in late and "туман" not in late and "Темніє" not in late, late
# names of черги
assert tp.who(["2.2", "5.1", "5.2", "5.3"], ALL) == "черга 5, підчерга 2.2" and tp.who(["2.2", "5.1"], ALL) == "підчерги 2.2 і 5.1"
# cancelled; over midnight; tomorrow
assert tp.outages([P(Q(1), "09:00", "12:00"), P(Q(1), "09:00", "12:00", cancel=True)], ALL, 480) == ["✅ черга 1 — скасовано (09:00–12:00)"]
assert tp.outages([P(Q(2), "21:00", "00:00")], ALL, 22 * 60) == ["🔌 черга 2 — до 24:00"]
NJ["next"]["posts"] = [P(Q(3), "06:00", "09:00")]
assert "📆 <b>На завтра:</b>\n🔌 черга 3 — з 06:00 до 09:00" in tp.text(at(20), {})
NJ["next"]["posts"] = []
# water news; a strike is not repeated, neither is a text made only of it
NJ["city"] = [{"kind": "water", "d": "2026-12-29", "at": "10:05", "url": "https://t.me/x/1", "text": "Внаслідок ворожого обстрілу пошкоджено водогін. Води не буде до 18:00."}]
t = tp.text(at(11), {})
assert "ХМВА, о 10:05: Води не буде до 18:00." in t and "обстріл" not in t and "перебої немає" not in t, t
NJ["city"][0]["text"] = "Через обстріл без води частина міста."
t = tp.text(at(11), {}); assert "обстріл" not in t and "є повідомлення</a>" in t, t
# transport: a change after the morning list, nothing yet in the morning, no line later
NJ["city"] = [{"kind": "transport", "d": "2026-12-29", "at": "15:01", "text": "Відновлено рух тролейбусів."}]
assert "❗ О 15:01: Відновлено рух тролейбусів." in tp.text(at(16), {})
NJ["city"], NJ["transport"] = [], None
assert "Маршрути з’являться" in tp.text(at(7, 1), {}) and "Транспорт" not in tp.text(at(11), {})
NJ["posts"] = []
assert "поки немає" in tp.text(at(7, 1), {})
NJ["date"] = "2026-12-28"
assert "Вода" not in tp.text(at(7, 1), {})                           # old news: no claims about today
NJ["date"] = "2026-12-29"
# an accident is the second line
bot.AB_NOW = {"why": "official", "at": "20:31", "since": "20:56", "subs": []}
assert tp.text(at(7, 1), {}).split("\n")[1].startswith("🔴")
bot.AB_NOW = {}
# the lines about the city
for x in [x for x in rubric.DATA["city"] if x.get("k")]:
    assert 40 < len(x["k"]) < 130 and not re.search(r"[ыэъё]", x["k"]), x["k"]
assert "Наш Херсон" in tp.text(at(8, 0, 30), {})
# posting: after 07:00, once, quiet; the same text is not edited; Viber gets the old one; a failure falls back to it
sent, vb = [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 7}
bot.channel_name = lambda: "svitlokherson"
bot.topics = lambda: {"news": 18}
bot._chat = lambda: -100
bot.board_text = lambda now, st=None: "СТАРИЙ"
bot.vb_today_pic = lambda st, now, board="": vb.append(board)
import viber
viber.announcements = lambda *a, **k: None
st = {}
bot.daily_board(st, at(6, 59)); assert not sent
bot.daily_board(st, at(7, 1)); assert [m for m, _ in sent] == ["sendMessage"] * 2 and all("Херсон сьогодні" in k["text"] and k["disable_notification"] for _, k in sent)
assert len(vb) == 1 and vb[0].startswith("СТАРИЙ")
bot.daily_board(st, at(7, 3)); assert len(sent) == 2
NJ["transport"] = {"bus": ["3"], "d": "2026-12-29", "at": "08:30"}
bot.daily_board(st, at(8, 32)); assert [m for m, _ in sent[2:]] == ["editMessageText"] * 2 and len(vb) == 1
tp.text = lambda *a: 1 / 0
assert bot.today_text(at(9), {}) == "СТАРИЙ"
print("today post: all OK")

# 30.12: «перебої… 17:08» goes away once ХМВА announces outages later and the accident bar is down
pw = {"kind": "power", "d": "2026-12-30", "at": "17:08", "text": "У громаді спостерігаються перебої з електропостачанням."}
o = lambda at_, **k: P(["2.1"], "21:00", "00:00", at=at_, posted="30.12", **k)
has = lambda *posts: "громаді" in " ".join(tp.city({"date": "2026-12-30", "city": [pw], "posts": list(posts)}, at(20, 55, 30)))
bot.AB_NOW = {}
assert has() and has(o("14:22")) and has(o("20:48", cancel=True)) and not has(o("14:22"), o("20:48"))
assert has(dict(o("20:48"), posted="29.12"))
bot.AB_NOW = {"why": "official"}
assert has(o("20:48"))
bot.AB_NOW = {}
print("ok power over")
