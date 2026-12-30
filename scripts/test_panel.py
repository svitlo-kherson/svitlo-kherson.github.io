"""The owner's panel (admin_panel.py): /admin, /cherga, /plan with skipping, /post 18:00, /stop, /warn, /bans. Run: python scripts/test_panel.py"""
import datetime
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import admin_cmds  # noqa: E402
import admin_panel as ap  # noqa: E402
import bot  # noqa: E402
import fb  # noqa: E402
import lively  # noqa: E402
import masters  # noqa: E402
import rubric  # noqa: E402
import sunday  # noqa: E402

OWN, MOD, ANN, K = 999, 1, 5, bot.KYIV
sent, bad, fail, status = [], [], {}, {}
mid = [100]


def api(m, **k):
    sent.append((m, k))
    if m in fail:
        raise RuntimeError(fail[m])
    if m == "getChatAdministrators":
        return [{"user": {"id": OWN}, "status": "creator"}, {"user": {"id": MOD}, "status": "administrator", "can_restrict_members": True}]
    if m == "getChat":
        return {"permissions": {"can_send_messages": True}}
    if m == "getChatMember":
        return {"status": status.get(k["user_id"], "restricted")}
    mid[0] += 1
    return {"message_id": mid[0]}


tmp = Path(tempfile.mkdtemp())
bot.api, bot.admins, bot._chat, bot.channel_name = api, lambda: {OWN}, lambda: "@chat", lambda: "kanal"
bot.OWNER, bot.ALERT, bot.STATE, bot.MISS_LOG, bot.TOKEN = tmp / "o.json", tmp / "a.json", tmp / "bot.json", tmp / "miss.log", "123456789012:abc"
bot.topics = lambda: {"news": 18, "light": 8}
bot.vb = lambda *a, **k: False
sunday.weekend_text = lambda *a: ""
fb.mirror = lambda *a, **k: False


def ok(name, cond):
    if not cond:
        bad.append((name, [(m, {a: str(b)[:120] for a, b in k.items()}) for m, k in sent][-6:]))


def did(m, **want):
    return [k for x, k in sent if x == m and all(k.get(a) == b for a, b in want.items())]


def say(text, uid=OWN, **k):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid, "type": "private"}, "message_id": 5, "from": {"id": uid, "first_name": "В"}, "text": text, **k})


def tap(data, uid=OWN):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "data": data, "from": {"id": uid}, "message": {"message_id": 1, "chat": {"id": uid, "type": "private"}}})


def chat(text, uid=MOD):
    sent.clear()
    bot._admins.clear()
    bot.handle_group({"chat": {"id": -100, "type": "supergroup"}, "message_id": 80, "message_thread_id": 8, "from": {"id": uid, "first_name": "М"}, "text": text,
                      "reply_to_message": {"message_id": 70, "from": {"id": ANN, "first_name": "Ганна<b>"}, "text": "купіть"}}, st)


def text():
    return "\n".join(k.get("text", "") for m, k in sent if m in ("sendMessage", "editMessageText"))


def buttons():
    return [b["callback_data"] for m, k in sent if k.get("reply_markup") for r in k["reply_markup"].get("inline_keyboard", []) for b in r if "callback_data" in b]


def at(y, m, d, h=8, mi=0):
    return datetime.datetime(y, m, d, h, mi, tzinfo=K)


st = bot.CUR_ST = {"reports": [], "sb": {}, "grp": {}}

# ---- /admin: every button does something, nobody else can use them
say("/admin")
menu = buttons()
ok("menu", "ad:m:cherga" in menu and "ad:m:stop" in menu and all(len(b.encode()) <= 64 for b in menu))
for b in [b for b in menu if b not in ("ad:m:stop",)]:
    tap(b)
    ok("menu button " + b, did("sendMessage", chat_id=OWN) and "Не вдалося:" not in text())
for c in ("/admin", "/cherga", "/plan", "/stop", "/bans"):
    say(c, uid=77)
    ok("not for others " + c, "Панель" not in text() and "Зупинено" not in text() and "stop" not in st and "Пости на" not in text())
tap("ad:m:stop", uid=77)
ok("a stranger's tap", "stop" not in st)
st["posts"], st["own"] = [55], [{"m": 55, "k": "post", "p": False}]
tap("ad:m:undo")
ok("the menu asks before removing", not did("deleteMessage") and "ad:un:55" in buttons())
st.pop("posts"), st.pop("own")
ok("the commands of the menu exist", all(re.search(r"[|(]" + c + r"\b", Path(bot.__file__).read_text(encoding="utf-8")) for c, _ in admin_cmds.OWNER_MENU))

# ---- /stop
seen = []


def job(name, mod="bot"):
    def f(s):
        seen.append((name, bool(s.get("auto_off"))))
    f.__name__, f.__module__ = name, mod
    return f


say("/stop")
ok("stop", st.get("stop") and "auto_off" not in st and "ad:m:start_all" in buttons())
for n, m in (("weekly_extra", "__main__"), ("weekly_talk", "lively"), ("remind_soon", "bot"), ("accidents", "bot"), ("autopost", "bot"), ("remind_donate", "bot")):
    ap.run(st, job(n, m))
ok("city jobs are quiet, the light works", seen == [("weekly_extra", True), ("weekly_talk", True), ("remind_soon", False), ("accidents", False), ("autopost", False)])
ok("the flag does not stay", "auto_off" not in st)
say("/stan")
ok("stan shows it", "/start_all" in text())
say("/auto")
ok("auto shows it", "/stop" in text() and "увімкнені" in text())
sent.clear()
st["stop"] = int(at(2027, 1, 5, 9).timestamp())
ap.due(st, at(2027, 1, 6, 10)), ap.due(st, at(2027, 1, 6, 10, 4))
ok("a forgotten /stop: one reminder a day", len(did("sendMessage", chat_id=OWN)) == 1)
st["auto_off"] = True
say("/start_all")
ok("start_all", "stop" not in st and "auto_off" not in st)
src = Path(bot.__file__).read_text(encoding="utf-8")
jobs = re.findall(r"[\w.]+", " ".join(re.findall(r"run_jobs\(st, \((.*?)\)\)", src))) + ["remind_donate"]
real = {ap.key(eval("bot." + j)) for j in jobs}
ok("every stopped job is a real one: " + str(ap.CITY - real), ap.CITY <= real)
LIGHT = {"autopost", "daily_board", "accidents", "light_board", "remind_soon", "morning_digest", "gpv_changed", "evening_summary", "tomorrow_channel", "vb_ann", "big_acc_channel", "acc_followup", "early_back", "web_reports"}
ok("the light is never stopped", not LIGHT & ap.CITY and LIGHT <= real)

# ---- /plan: what it promises is what the jobs do (nine days, hour by hour, with the real jobs)
start = at(2026, 12, 31, 6)
st = bot.CUR_ST = {"reports": [], "sb": {}, "grp": {}, "msi": "x"}
plan = {(d, j) for i in range(0, 12, 6) for d, h, j, w in ap.week(st, start + datetime.timedelta(days=i), 6)}
CHECK = {"weekly_extra": bot.weekly_extra, "city_rubric": bot.city_rubric, "lively.weekly_talk": lively.weekly_talk, "newyear_post": bot.newyear_post, "holiday_post": bot.holiday_post}
bot.month_text = lambda *a: "місяць"
bot.send_photo = lambda chat, png, caption="", **k: bot.api("sendMessage", chat_id=chat, text=caption)   # the New Year post goes under a picture
came = set()
for i in range(12 * 24):
    now = start + datetime.timedelta(hours=i)
    for k, f in CHECK.items():
        sent.clear()
        f(st, now)
        if did("sendMessage"):
            came.add((now.date(), k))
ok(f"plan = life: {sorted(came ^ {x for x in plan if x[1] in CHECK})}", came and came == {x for x in plan if x[1] in CHECK})
st = bot.CUR_ST = {"reports": [], "sb": {}, "grp": {}, "msi": "x"}
now = at(2027, 1, 4, 8)
t, kb = ap.plan(st, now)
tue = "2027-01-05|lively.weekly_talk"
data = [r[0]["callback_data"] for r in kb["inline_keyboard"]]
ok("plan has the talk and short buttons", "ad:sk:" + tue in data and all(len(x.encode()) <= 64 for x in data) and len(t) < 4096)
ap._toggle(st, tue, now)
ok("skipped is marked", "пропустимо" in ap.plan(st, now)[0])
sent.clear()
ap.run(st, job("weekly_talk", "lively"), at(2027, 1, 5, 18)), ap.run(st, job("weekly_talk", "lively"), at(2027, 1, 12, 18))
ok("skipped on that day only", seen[-2:] == [("weekly_talk", True), ("weekly_talk", False)])
ap._toggle(st, tue, now)
ok("and back", "skip" not in st)
tap("ad:sk:2027-01-05|remind_soon")
ok("the light cannot be skipped", "skip" not in st)

# ---- /post 18:00
def post(body, now, photo=None):
    sent.clear()
    return ap.timed(st, OWN, body, photo, now)


now = at(2026, 12, 31, 12)
for body, want in (("18:00 Ярмарок", (12, 31, 18)), ("9:00 Ярмарок", (1, 1, 9)), ("завтра 9:30 Ярмарок", (1, 1, 9)), ("5.01 12.00 Ярмарок", (1, 5, 12)), ("о 18:00 Ярмарок", (12, 31, 18))):
    st.pop("pl", None)
    ok("time " + body, post(body, now) and [(d.month, d.day, d.hour) for d in [datetime.datetime.fromtimestamp(e["at"], K) for e in st["pl"].values()]] == [want]
       and [e["t"] for e in st["pl"].values()] == ["Ярмарок"] and not did("sendMessage", chat_id="@kanal"))
st.pop("pl", None)
for body in ("Ярмарок о 18:00", "30.12 у місті ярмарок", "18:00-20:00 ярмарок", "12.01.2027 ярмарок", "25:00 ярмарок", "завтра ярмарок"):
    ok("no time " + body, not post(body, now) and "pl" not in st)
for body in ("18:00", "сьогодні 9:00 Ярмарок", "31.02 9:00 Ярмарок", "20.06 9:00 Ярмарок"):
    ok("refused, not posted: " + body, post(body, now) and "pl" not in st)
say("/post завтра 9:00 19:00 збір <у> бібліотеці")
n = next(iter(st["pl"]))
ok("nothing in the channel yet", not did("sendMessage", chat_id="@kanal") and {"ad:pn:" + n, "ad:px:" + n} <= set(buttons()))
when = datetime.datetime.fromtimestamp(st["pl"][n]["at"], K)
ok("in the plan", "ad:px:" + n in str(ap.plan(st, when - datetime.timedelta(hours=20))))
sent.clear()
ap.due(st, when - datetime.timedelta(minutes=1))
ok("not before its time", not sent)
ap.due(st, when + datetime.timedelta(minutes=2)), ap.due(st, when + datetime.timedelta(minutes=4))
ok("once, the text with a time inside is whole", [k["text"].startswith("19:00 збір &lt;у&gt; бібліотеці") for k in did("sendMessage", chat_id="@kanal")] == [True] and not st["pl"])
ok("undo knows it", st["own"][-1]["k"] == "post")
say("/post завтра 9:00 Ярмарок")
n = next(iter(st["pl"]))
sent.clear()
ap.due(st, datetime.datetime.fromtimestamp(st["pl"][n]["at"] + 7200, K))
ok("two hours late: asks", not did("sendMessage", chat_id="@kanal") and "ad:pn:" + n in buttons())
say("/cherga")
ok("and stands in the queue", "ad:pn:" + n in buttons())
tap("ad:pn:" + n), tap("ad:pn:" + n)
ok("a second tap does not post twice", not did("sendMessage", chat_id="@kanal") and not st["pl"])
say("/post завтра 9:00 прильот на Перекопській")
ok("a risky text asks first", "pl" not in st or not st["pl"])
tap([b for b in buttons() if b.startswith("ad:go")][0])
ok("then waits for its time", len(st["pl"]) == 1 and not did("sendMessage", chat_id="@kanal"))
st["stop"] = 1
sent.clear()
ap.due(st, datetime.datetime.fromtimestamp(next(iter(st["pl"].values()))["at"] + 60, K))
ok("while stopped: asks", not did("sendMessage", chat_id="@kanal") and any(b.startswith("ad:pn") for b in buttons()))
st.pop("stop"), st.pop("pl")

# ---- /cherga
say("/cherga")
ok("empty", "Нічого не чекає" in text())
t0 = int(time.time())
st.update(adv={"ads": {"1": {"k": "sell", "t": "велосипед", "a": "h", "c": "x", "s": "owner", "at": t0 - 50}, "2": {"k": "sell", "t": "шафа", "a": "h", "c": "x", "s": "on", "at": 1, "d": "2026-12-30"}}},
          ms={"m": {"3": {"k": next(iter(masters.KINDS)), "n": "Сергій", "t": "крани", "p": "050", "a": "h", "c": "x", "s": "owner", "at": t0 - 40}}, "r": {"4": {"m": "3", "a": "z", "v": 1, "t": "добре", "s": "owner", "at": t0 - 30}}},
          tip={"7": {"t": "термос", "a": "h", "s": "owner", "at": t0 - 20}, "8": {"t": "х", "a": "h", "s": "ask", "at": t0}},
          col={"it": {"5": {"k": "man", "s": "owner", "a": "h", "c": "x", "t": "розповідь", "at": t0 - 10}, "6": {"k": "old", "s": "owner", "p": "https://x/y.jpg", "t": "фото", "at": t0 - 9}}},
          apend={"9": {"t": "/post чернетка", "p": None, "at": t0}})
say("/cherga")
got = [b for b in buttons()]
ok("all of it, the oldest first", [x for x in got if x in ("og:y:1", "ms:y:3", "ms:ry:4", "pr_p:7", "cl:y:5", "cl:y:6", "ad:go:9")] == ["og:y:1", "ms:y:3", "ms:ry:4", "pr_p:7", "cl:y:5", "cl:y:6", "ad:go:9"] and ": 7" in text() and "шафа" not in text())
say("/admin")
ok("the menu counts them", "Черга (7)" in str(sent))

# ---- /warn and /bans
for i in (1, 2):
    chat("/warn реклама")
    k = did("sendMessage", chat_id=-100)
    ok(f"warning {i}", len(k) == 1 and f"попередження {i} з 3" in k[0]["text"] and "реклама" in k[0]["text"] and "<b>" not in k[0]["text"] and k[0]["message_thread_id"] == 8 and not did("restrictChatMember"))
tap(f"ad:uw:{ANN}")
chat("/warn")
ok("one was taken back", "попередження 2 з 3" in text())
fail["restrictChatMember"] = "no rights"
chat("/warn")
ok("Telegram refused: said to the owner, nothing in the chat", not did("sendMessage", chat_id=-100) and "не вдалося" in text() and not st.get("bans"))
fail.clear()
chat("/warn прильот на Перекопській")
ok("the third: 24 hours, a risky reason is left out", 86000 < did("restrictChatMember")[-1]["until_date"] - time.time() < 86800 and "прильот" not in text() and "третє" in text() and not st["warn"])
chat("/warn", uid=33)
ok("not for everybody", not did("restrictChatMember") and "попередження" not in text())
st["warn"] = {bot.who(ANN): [int(time.time()) - 40 * 86400] * 2}
chat("/warn")
ok("old ones do not count", "попередження 1 з 3" in text())
say("/bans")
ok("in the list", "Ганна" in text() and "<b>Ганна" not in text() and f"ad:um:{ANN}" in buttons())
tap(f"ad:um:{ANN}")
ok("given back", did("restrictChatMember") and not st["bans"])
chat("/ban")
say("/bans")
ok("a ban", f"ad:ub:{ANN}" in buttons())
status[ANN] = "member"
say("/bans")
ok("given back by hand in Telegram: not in the list", "нікого" in text() and not st["bans"])
status.clear()
bot.handle_group({"chat": {"id": -100, "type": "supergroup"}, "message_id": 81, "message_thread_id": 8, "from": {"id": 44, "first_name": "Хам"}, "text": "бот хуйня, адміни блядь"}, st)
ok("the bot's own punishments are there too", st["bans"].get("44", {}).get("n") == "Хам")
ok("no names in the public file", "Хам" not in bot.json.dumps(bot.seal(st), ensure_ascii=False) and not {"pl", "bans", "warn"} & set(bot.seal(st)))

print("\n".join(map(str, bad)) if bad else "admin panel: all OK")
sys.exit(1 if bad else 0)
