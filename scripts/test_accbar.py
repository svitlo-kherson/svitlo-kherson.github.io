"""🔴 The automatic red bar: appears on an official accident post or on neighbours of 2+ підчерги, goes away by itself."""
import datetime, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
bot.TRUTH = False   # the rules before 30.12.2026, 21:49 (the switch stays); the new ones: test_truth.py
K = bot.KYIV
day = datetime.datetime(2026, 12, 27, tzinfo=K)
at = lambda h, m: day + datetime.timedelta(hours=h, minutes=m)
bot._queues = lambda: [{"q": q, "times": []} for q in range(1, 7)]
bot.ended_recently = lambda sub, now=None: ""
NJ = {"date": "2026-12-27", "posts": [], "city": []}
bot._news = lambda: NJ

def power(h, m, text, kind="power"):
    return {"d": "2026-12-27", "at": f"{h:02d}:{m:02d}", "kind": kind, "url": f"https://t.me/kherson_miskrada/{h}{m}", "text": text}

# official
NJ["city"] = [power(17, 56, "У Херсонській громаді фіксуються перебої з електропостачанням. Наразі фахівці з’ясовують причини.")]
assert bot.ab_official(at(18, 30)) == ("17:56", "https://t.me/kherson_miskrada/1756", "2026-12-27")
assert bot.ab_official(at(21, 30)) is None                          # older than 3 hours
NJ["city"].append(power(19, 10, "Електропостачання відновлено в повному обсязі."))
assert bot.ab_official(at(19, 20)) is None                          # a later «відновлено» post cancels it
NJ["city"] = [power(20, 31, "❗️Унаслідок російського обстрілу об’єкта критичної інфраструктури в сусідній області знеструмлено частину "
                     "Херсонського району, зокрема місто Херсон. Наразі встановлюємо масштаби пошкоджень. За попередніми оцінками, "
                     "відновлення електропостачання триватиме щонайменше до другої половини завтрашнього дня.")]
assert bot.ab_official(at(20, 40)) == ("20:31", "", "2026-12-27") # «відновлення … триватиме» is not «відновлено»; no link to it
NJ["city"] = [power(9, 0, "Тролейбуси не курсують через знеструмлення контактної мережі", "transport")]
assert bot.ab_official(at(9, 30)) is None                           # transport news is not an accident at homes
NJ["city"] = []
NJ["posts"] = [{"at": "12:05", "text": "Укренерго: у Херсонській області застосовуються графіки аварійних відключень (ГАВ)."}]
assert bot.ab_official(at(12, 30))
NJ["posts"] = [{"at": "12:05", "text": "Планується відключення черги 3 (підчерга 3.1) з 14:00 до 17:00"}]
assert bot.ab_official(at(12, 30)) is None                          # a planned announcement
NJ["posts"] = []
# damage to the grid (a post about a strike): counts, never linked
NJ["grid"] = [{"id": 10000123, "d": "2026-12-27", "at": "19:40"}]
assert bot.ab_official(at(19, 45)) == ("19:40", "", "2026-12-27")
NJ["grid"] = []
import news
assert news.grid_hit("Зафіксовано влучання в об’єкт критичної інфраструктури, внаслідок чого він зазнав серйозних пошкоджень. "
                     "Тривають відновлювальні роботи. За потреби звертайтеся до пунктів незламності.")
assert not news.grid_hit("Обговорили з партнерами захист критичної інфраструктури громади")
assert not news.grid_hit("Нагадуємо адреси пунктів незламності")

bot.AB_WAIT = 0                                                     # the wait has its own check below
# neighbours
def reps(sub, n, t, off=True):
    return [{"u": f"{sub}-{i}", "s": sub, "off": off, "t": int(t)} for i in range(n)]
now = at(18, 40)
st = {"reports": reps("2.2", 20, now.timestamp() - 300), "web": []}
assert bot.acc_bar(st, now) is None and bot.ab_line() == ""          # one підчерга is not enough
st["reports"] += reps("3.1", 16, now.timestamp() - 300)
a = bot.acc_bar(st, now)
assert a and a["why"] == "neighbours" and a["subs"] == ["2.2", "3.1"] and a["since"] == "18:40", a
line = bot.ab_line()
assert "аварійні відключення" in line and "сусідів" in line and "1549" in line and "2.2" in line, line
# the board shows it on top
bot.count_off = lambda st_, sb: 0
bot.back_early = lambda *x, **k: 0
board = bot.light_board_text(st, now)
assert board.split("\n")[2].startswith("🔴"), board
# an official post comes: the reason becomes official
NJ["city"] = [power(18, 45, "Через аварію значна частина міста без світла. Фахівці працюють.")]
a = bot.acc_bar(st, at(18, 50))
assert a["why"] == "official" and a["at"] == "18:45" and a["since"] == "18:40", a
assert a["at_date"] == "2026-12-27", a
assert "повідомленням від 27.12.2026 о 18:45" in bot.ab_line()
assert "повідомленням від 27.12.2026 о 18:45" in bot.ab_post_text(a)
# reports age out, no new signal → after AB_QUIET the bar goes
st["reports"] = []
NJ["city"] = []
assert bot.acc_bar(st, at(18, 55))                                   # still within the quiet minutes
assert bot.acc_bar(st, at(19, 1)) is None and bot.ab_line() == ""
# ХМВА: restored → gone at once, though neighbours' reports of the last hour are still there
st["reports"] = reps("2.2", 20, at(20, 30).timestamp()) + reps("3.1", 20, at(20, 30).timestamp())
assert bot.acc_bar(st, at(20, 32))
NJ["city"] = [power(20, 40, "Світло повернули, електропостачання відновлено.")]
assert bot.acc_bar(st, at(20, 42)) is None
NJ["city"] = []
# right after: no flicker back on from leftover reports for 30 minutes
st["reports"] = reps("2.2", 20, at(20, 50).timestamp()) + reps("3.1", 20, at(20, 50).timestamp())
assert bot.acc_bar(st, at(20, 52)) is None
assert bot.acc_bar(st, at(21, 15))                                   # 30 minutes later, still going on: back
# never longer than AB_MAX in one go
st2 = {"reports": [], "web": []}
NJ["city"] = []
for m in range(0, 5 * 60, 10):
    t_ = at(8, 0) + datetime.timedelta(minutes=m)
    st2["reports"] = reps("1.1", 20, t_.timestamp()) + reps("2.1", 20, t_.timestamp())
    r = bot.acc_bar(st2, t_)
    if m == 0:
        assert r
    if m == 4 * 60 + 10:
        assert r is None, m
# 30.12, 21:02: «немає» written while queues 1 and 4 were off by the schedule (18:00–21:00) is not an accident at 21:02
_q0 = bot._queues
bot._queues = lambda: [{"q": q, "times": [("18:00", "21:00")] if q in (1, 4) else []} for q in range(1, 7)]
_sn, bot.sched_now = bot.sched_now, lambda sub, now=None: ("on", "", "maybe")
_old = reps("4.3", 40, at(20, 45).timestamp()) + reps("4.2", 25, at(20, 58).timestamp()) + reps("1.1", 20, at(20, 47).timestamp())
assert bot.acc_bar({"reports": _old, "web": []}, at(21, 2)) is None
assert bot.acc_bar({"reports": _old, "web": []}, at(21, 41)) is None                     # still only the old ones
_new = [dict(x, t=int(at(21, 5).timestamp())) for x in _old]
assert bot.acc_bar({"reports": _new, "web": []}, at(21, 30)) is None                     # light may come back a little late
assert bot.acc_bar({"reports": _new, "web": []}, at(21, 45))["subs"] == ["4.3", "4.2", "1.1"]    # written after 21:00: real
assert bot.acc_bar({"reports": [x for x in _new if x["s"][0] == "4"], "web": []}, at(21, 45)) is None    # one черга is not the city
_mid = reps("2.2", 20, at(21, 0).timestamp()) + reps("3.1", 20, at(21, 0).timestamp())
assert bot.acc_bar({"reports": _mid, "web": []}, at(21, 2))                               # others are counted as before
# midnight: yesterday's «21:00–00:00» is not in today's news any more
_nt = reps("2.2", 20, at(23, 50).timestamp()) + reps("3.1", 20, at(23, 50).timestamp())
for m_ in (5, 45):
    assert bot.acc_bar({"reports": _nt, "web": []}, at(24, m_)) is None
# a cancelled outage: what was written before the cancellation does not count
NJ["posts"] = [{"at": "14:00", "cancel": True, "items": [{"subs": ["2.2", "3.1"], "from": "13:00", "to": "16:00"}]}]
_cn = reps("2.2", 20, at(13, 50).timestamp()) + reps("3.1", 20, at(13, 50).timestamp())
assert bot.acc_bar({"reports": _cn, "web": []}, at(14, 5)) is None and bot.acc_bar({"reports": _cn, "web": []}, at(14, 45)) is None
NJ["posts"] = []
# ХМВА announces a few minutes after the light went: 10 minutes of waiting, no bar; no announcement → the bar
bot.AB_WAIT = 600
_go = {"reports": reps("2.2", 20, at(15, 0).timestamp()) + reps("3.1", 20, at(15, 0).timestamp()), "web": []}
assert bot.acc_bar(_go, at(15, 1)) is None and bot.acc_bar(_go, at(15, 9)) is None and bot.acc_bar(_go, at(15, 11))
bot.sched_now = lambda sub, now=None: ("ann", "15:00", "18:00")
assert bot.acc_bar(_go, at(15, 13)) is None                                              # announced after all: gone at once
bot.AB_WAIT = 0
bot._queues, bot.sched_now = _q0, _sn
# light due by the schedule only: an outage now is not an accident
bot.sched_now = lambda sub, now=None: ("sched", "18:00", "21:00")
fix = bot.big_fix_text([(s, 1, "") for s in ("5.2", "2.2", "5.1", "2.1")], now)
assert "2.1, 2.2, 5.1, 5.2" in fix, fix
st3 = {"reports": reps("2.2", 20, now.timestamp()) + reps("3.1", 20, now.timestamp()), "web": []}
assert bot.ab_neighbours(st3, now) == []
# the switch
bot.AB_ON = False
assert bot.acc_bar(st, at(20, 30)) is None
print("accbar ok")

# ---- the channel / Viber copy ----
calls, vbs = [], []
def send(m, **k):
    calls.append((m, k))
    return {"message_id": 500}
bot.channel_name = lambda: "svitlokherson"
bot.vb = lambda t, st=None: vbs.append(t) or True
bot.bump = lambda st, k: None
st = {}
bot.AB_NOW = {"why": "official", "at": "17:56", "since": "19:18", "subs": ["2.2"]}
bot.AB_POST_ON = True
bot.ab_channel(st, at(23, 0), send); assert not calls                        # not at night
bot.ab_channel(st, at(19, 20), send)
ms = [c[0] for c in calls]
assert ms == ["sendMessage", "pinChatMessage", "deleteMessage"] and calls[0][1]["disable_notification"], ms
assert calls[2][1]["message_id"] == 501 and "повідомленням о 17:56" in calls[0][1]["text"] and "1549" in calls[0][1]["text"]
assert len(vbs) == 1 and "зникне" not in vbs[0]
bot.ab_channel(st, at(19, 22), send); assert len(calls) == 3                 # nothing new
bot.AB_NOW = dict(bot.AB_NOW, at="19:30")
bot.ab_channel(st, at(19, 32), send); assert calls[-1][0] == "editMessageText" # the reason changed: a quiet edit
bot.AB_NOW = {}
calls.clear()
bot.ab_channel(st, at(20, 10), send)
assert [c[0] for c in calls] == ["unpinChatMessage", "deleteMessage"] and calls[1][1]["message_id"] == 500, calls
assert len(vbs) == 2 and vbs[1].startswith("✅"), vbs
assert not st["abp"].get("mid")
# the big-accident post already told Viber: no Viber copy
st = {"big": {"cur": {"t": int(at(19, 0).timestamp())}}}
bot.AB_POST_ON = True
bot.AB_NOW = {"why": "neighbours", "since": "19:18", "subs": ["2.2", "5.2"]}
vbs.clear()
bot.ab_channel(st, at(19, 20), send); assert not vbs
st2 = {"big": {"cur": {"t": int(at(17, 0).timestamp())}}}
bot.ab_channel(st2, at(19, 20), send); assert len(vbs) == 1   # 2+ hours after the big post: Viber gets it
vbs.clear()
bot.AB_NOW = {}
bot.ab_channel(st, at(20, 20), send); assert not vbs                         # and no «✅» there either
# the answer opens with the accident, not with «💡 За графіком світло є»
bot.AB_NOW = {"why": "official", "at": "20:31", "since": "20:56", "subs": []}
h = bot.ab_head("1.3", "💡 <b>За графіком світло є</b>\nНаступне можливе — о 00:00.")
assert h.startswith("⚡ <b>Зараз аварійні відключення") and "За графіком світло є — але графік зараз може не діяти" in h and h.count("48-06-20") == 1, h
assert bot.ab_head("1.3", "🔌 <b>Світла немає</b> до 21:00") == "🔌 <b>Світла немає</b> до 21:00"
bot.AB_NOW = {"why": "neighbours", "since": "20:56", "subs": ["6.2"]}
assert bot.ab_head("6.1", "💡 є").startswith("⚡") and bot.ab_head("1.3", "💡 є") == "💡 є"
bot.AB_NOW = {}
assert bot.ab_head("1.3", "💡 є") == "💡 є"
# no «о 00:00 вимкнуть світло» reminders while the city is dark
_sent = []
bot.api = lambda m, **k: _sent.append((m, k)) or {"message_id": 1}

bot._dec = lambda c: 777
bot.month_ask = lambda e, now, ask=True: ("", [])
bot.channel_invite = lambda st, e, uid, now: ("", [])
bot._news = lambda: {"date": "2026-12-27", "posts": [{"at": "17:00", "items": [{"subs": ["1.1"], "from": "18:00", "to": "21:00"}]}]}
_st = {"sb": {"h1": {"s": ["1.1"], "c": "x", "ld": 30}}}
bot.AB_NOW = {"why": "official", "at": "16:00", "since": "16:10", "subs": []}
bot.remind_soon(_st, at(17, 35)); assert not [m for m, k in _sent if m == "sendMessage"], _sent
bot.AB_NOW = {}
_st = {"sb": {"h1": {"s": ["1.1"], "c": "x", "ld": 30}}}
bot.remind_soon(_st, at(17, 35)); assert [m for m, k in _sent if m == "sendMessage"], "the reminder must still work without an accident"
# a long accident: «відновлення триватиме щонайменше до другої половини завтрашнього дня» holds the bar overnight
NJ["city"] = [power(20, 31, "Знеструмлено частину Херсонського району, зокрема місто Херсон. За попередніми оцінками, "
                     "відновлення електропостачання триватиме щонайменше до другої половини завтрашнього дня.")]
NJ["grid"] = []
bot._news = lambda: NJ
bot.AB_ON = True
_st = {"reports": [], "web": []}
held = bot.acc_bar(_st, at(20, 40))
assert held["why"] == "official" and held["at_date"] == "2026-12-27", held
assert bot.acc_bar(_st, at(23, 50))                                  # past 3 hours: still on
NJ["city"] = []                                                      # the post scrolled out of news.json
_d = lambda h, m: at(h, m) + datetime.timedelta(days=1)
for hh in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9):
    held = bot.acc_bar(_st, _d(hh, 0))
    assert held and held["at_date"] == "2026-12-27", hh              # all night long, date stays with the source post
NJ["city"] = [{"d": "2026-12-28", "at": "10:00", "kind": "power", "url": "", "text": "Електропостачання в Херсоні відновлено."}]
assert bot.acc_bar(_st, _d(10, 5)) is None                           # «відновлено» — gone
# hold expires after 18h (not 24h), and drops early when 3+ підчерги report light is back
NJ["city"] = [power(20, 31, "Знеструмлено частину Херсонського району. Відновлення триватиме щонайменше до завтрашнього дня.")]
_st = {"reports": [], "web": []}
assert bot.acc_bar(_st, at(20, 40))["why"] == "official"
NJ["city"] = []
assert bot.acc_bar(_st, _d(14, 0))["why"] == "official"              # 17.5h: still holding
assert bot.acc_bar(_st, _d(14, 40)) is None                          # 18h+: expired without fresh signals
NJ["city"] = [power(20, 31, "Знеструмлено частину Херсонського району. Відновлення триватиме щонайменше до завтрашнього дня.")]
_st = {"reports": [], "web": []}
assert bot.acc_bar(_st, at(20, 40))["why"] == "official"
NJ["city"] = []
t_on = int(_d(10, 0).timestamp())
_st["reports"] = [{"u": f"on{s}{i}", "s": s, "off": False, "t": t_on} for s in ("4.3", "6.2", "6.3") for i in (1, 2)]
assert bot.acc_bar(_st, _d(10, 5)) is None                           # 3+ підчерги back: hold dropped early
# if 2+ підчерги still have mass outages while 3+ are back, switch to «neighbours» instead of old official post
bot.sched_now = lambda sub, now=None: ("on", "12:00", "sched")
NJ["city"] = [power(20, 31, "Знеструмлено частину Херсонського району. Відновлення триватиме щонайменше до завтрашнього дня.")]
_st = {"reports": [], "web": []}
assert bot.acc_bar(_st, at(20, 40))["why"] == "official"
NJ["city"] = []
_st["reports"] = ([{"u": f"on{s}{i}", "s": s, "off": False, "t": t_on} for s in ("4.3", "6.2", "6.3") for i in (1, 2)]
                  + [{"u": f"off{s}{i}", "s": s, "off": True, "t": t_on} for s in ("2.2", "5.2") for i in range(bot.BIG_MIN)])
_sw = bot.acc_bar(_st, _d(10, 5))
assert _sw and _sw["why"] == "neighbours" and set(_sw["subs"]) >= {"2.2", "5.2"}, _sw
bot.sched_now = lambda sub, now=None: ("sched", "18:00", "21:00")
NJ["city"] = []
# when official accident mode ends, the stale chat reply is edited to say so
_edits = []
_st_lr = {"ab_lr_msg": {"chat": -1, "mid": 77, "t": int(_d(10, 0).timestamp()), "txt": "⚡ Зараз аварійні відключення", "kb": {"inline_keyboard": []}}}
bot.AB_NOW = {"why": "official", "at": "20:31", "since": "20:56", "subs": []}
bot.ab_close_reply(_st_lr, _d(10, 5), lambda m, **k: _edits.append((m, k)))
assert not _edits and "ab_lr_msg" in _st_lr                          # still official — leave untouched
bot.AB_NOW = {}
bot.ab_close_reply(_st_lr, _d(10, 10), lambda m, **k: _edits.append((m, k)))
assert _edits and _edits[0][0] == "editMessageText" and "завершився" in _edits[0][1]["text"] and "ab_lr_msg" not in _st_lr, _edits
# the accident ends at night: Viber/Facebook get «✅» at 7:00
calls.clear(); vbs.clear()
_st = {}
bot.AB_POST_ON = True
bot.AB_NOW = {"why": "official", "at": "20:31", "since": "20:56", "subs": []}
bot.ab_channel(_st, at(21, 0), send)
assert len(vbs) == 1
bot.AB_NOW = {}
bot.ab_channel(_st, at(23, 30), send); assert len(vbs) == 1 and _st["abp"].get("vb_end") == "23:30"
bot.ab_channel(_st, at(23, 30) + datetime.timedelta(hours=8), send)
assert len(vbs) == 2 and vbs[1].startswith("✅ Аварійні відключення закінчилися вночі (о 23:30)") and not _st["abp"].get("vb_end"), vbs
# the morning post opens with the accident line
bot.wx_line = lambda now, nj: ""
bot.AB_NOW = {"why": "official", "at": "20:31", "since": "20:56", "subs": []}
_b = bot.board_text(at(7, 1), {})
assert _b.split("\n")[1].startswith("🔴"), _b[:200]
bot.AB_NOW = {}
assert not bot.board_text(at(7, 1), {}).split("\n")[1].startswith("🔴")
assert all(len(b["text"]) <= (16 if len(row) > 1 else 32) for row in bot.board_kb()["inline_keyboard"] for b in row), bot.board_kb()   # buttons fit on a phone
# an official accident: no «4.3: світла немає не за графіком» post in the channel; one made meanwhile is deleted
_sent = []
bot.AB_NOW = {"why": "official", "at": "20:31", "since": "20:56", "subs": []}
_stb = {"big": {"d": at(8, 0).date().isoformat(), "n": 1, "cur": {"mid": 88, "t": int(at(8, 7).timestamp()), "items": [["4.3", 17, ""]]}}}
bot.big_acc_channel(_stb, at(8, 10), lambda m, **k: _sent.append((m, k)) or {"message_id": 1})
assert _sent == [("deleteMessage", {"chat_id": "@svitlokherson", "message_id": 88})] and _stb["big"]["cur"]["gone"], _sent
bot.big_acc_channel(_stb, at(8, 12), lambda m, **k: _sent.append((m, k)) or {"message_id": 1}); assert len(_sent) == 1
bot.AB_NOW = {}
# owner forwards: short; a handled «немає світла» is not sent at all during an official accident
_sent = []
bot.api = lambda m, **k: _sent.append((m, k)) or {"message_id": 5}
bot.admins = lambda: {111}
_msg = {"chat": {"id": 222, "type": "private"}, "from": {"id": 222, "first_name": "Людмила"}, "text": "В центрі світла немає", "message_id": 1}
bot.AB_NOW = {"why": "official", "at": "20:31", "since": "20:56", "subs": []}
assert bot.forward_to_admins(_msg, {"sb": {}}, "записав «немає світла» в 4.3 · не за графіком") is False and not _sent
assert bot.forward_to_admins(dict(_msg, text="Як записатися до лікаря?"), {"sb": {}}, "передав адміністратору, запропонував вибрати підчергу")
_t = _sent[-1][1]["text"]
assert _t.startswith("✉️ <b>Людмила</b>: «Як записатися до лікаря?»") and "За годину" not in _t and _t.count("\n") <= 4, _t
bot.AB_NOW = {}
print("accbar channel ok")
