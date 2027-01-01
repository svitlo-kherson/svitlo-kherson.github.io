"""⚙️ Settings: one message, taps change it in place; reminder 15/30/60 minutes or none; «дали?» can be switched off;
and the chat gets one bot post a day (a poll one day, «Питання дня» the next).
Run: python scripts/test_settings.py"""
import datetime
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
bot.ASK_ON = True   # the owner switched questions off on 27.12; these tests check the code still works if turned on

K = bot.KYIV
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 300 + len(sent)}
bot.topics = lambda: {"light": 8, "talk": 16, "market": 10, "help": 12, "masters": 20, "pets": 14}
bot._chat = lambda: "@chat"
S = "6.3" if "6.3" in bot.subs() else bot.subs()[-1]
bad = []
UID = 4242
st = {"sb": {}, "reports": []}
bot.subscribe(st, UID, S)
e = st["sb"][bot.who(UID)]
pm = lambda text: {"chat": {"id": UID, "type": "private"}, "from": {"id": UID, "first_name": "Т"}, "text": text, "message_id": 1}  # noqa: E731
cb = lambda data, mid=77: {"id": "q", "data": data, "from": {"id": UID}, "message": {"message_id": mid, "chat": {"id": UID, "type": "private"}}}  # noqa: E731

# the panel: by command and by the word
for t in ("/nalashtuvannia", "налаштування", "⚙️ Налаштування"):
    sent.clear()
    bot.handle_private(st, pm(t))
    m = [k for mm, k in sent if mm == "sendMessage"]
    if len(m) != 1 or "Ваші сповіщення" not in m[0]["text"] or "за 30 хв" not in m[0]["text"]:
        bad.append(("panel", t, m[:1]))
bot.STATS_ON = True      # off since 01.01.2027 (test_stats_off.py): the code must still work if it is switched on
# taps edit the same message, no new messages
for data, check in (("st_ld15", lambda: e.get("ld") == 15), ("st_ld0", lambda: e.get("ld") == 0), ("st_ld60", lambda: e.get("ld") == 60),
                    ("st_snd", lambda: e.get("snd") is True), ("st_bk", lambda: e.get("bk") is False), ("st_mo", lambda: e.get("mo") is True),
                    ("st_wk", lambda: e.get("wk") is True)):
    sent.clear()
    bot.handle_callback(st, cb(data))
    if not check() or [m for m, k in sent] != ["answerCallbackQuery", "editMessageText"]:
        bad.append(("tap", data, [m for m, k in sent], e))
txt = [k for m, k in sent if m == "editMessageText"][0]["text"]
if "за 60 хв" not in txt or "Підсумок тижня в неділю: <b>✅ так" not in txt:
    bad.append(("panel text", txt))
# after subscribing there is a way in
sent.clear()
bot.handle_private(st, pm(f"/pidpys {S}"))
kb = [k for m, k in sent if m == "sendMessage"][0]["reply_markup"]
if not any(b.get("callback_data") == "st_open" for r in kb["inline_keyboard"] for b in r):
    bad.append(("no settings button after subscribing", kb))
# «відписатися» in any words opens the same panel; other words do not
for t in ("відписатися", "Стоп", "отписаться", "вимкнути сповіщення", "Не пишіть мені більше", "как отключить уведомления?"):
    sent.clear()
    bot.handle_private(st, pm(t))
    if "Ваші сповіщення" not in str(sent):
        bad.append(("unsubscribe", t, sent[:1]))
    sent.clear()
    bot.handle_private({"sb": {}, "reports": []}, pm(t))
    if "у вас вимкнені" not in str(sent):
        bad.append(("unsubscribe, not subscribed", t, sent[:1]))
if any(bot.UNSUB_RE.fullmatch(t) for t in ("вимкнули світло", "відключити світло", "стоп це аварія", "не пишуть", "3.1 відключили")):
    bad.append("unsubscribe: too wide")
# not subscribed: a hint, no panel
sent.clear()
bot.handle_private({"sb": {}, "reports": []}, {**pm("/nalashtuvannia"), "from": {"id": 1}, "chat": {"id": 1, "type": "private"}})
if "Ваші сповіщення" in str(sent):
    bad.append(("panel without subscription", sent))

# reminders follow the chosen lead
news = {"date": "2026-12-24", "posts": [{"at": "08:00", "items": [{"from": "12:00", "to": "15:00", "subs": [S]}]}]}
bot._news = lambda: news


def rem_at(hh, mm, ld):
    s2 = {"sb": {}, "reports": []}
    bot.subscribe(s2, UID, S)
    s2["sb"][bot.who(UID)]["ld"] = ld
    out = []
    for t in range(9 * 60, 12 * 60):
        sent.clear()
        bot.remind_soon(s2, datetime.datetime(2026, 12, 24, t // 60, t % 60, tzinfo=K))
        if any(m == "sendMessage" for m, k in sent):
            out.append(f"{t // 60:02d}:{t % 60:02d}")
    return out


for ld, want in ((30, ["11:30"]), (15, ["11:45"]), (60, ["11:00"]), (0, [])):
    got = rem_at(0, 0, ld)
    if got != want:
        bad.append(("lead", ld, got))
# announcement only 40 minutes before: 60-min people get no second message, 30-min people do
news["posts"][0]["at"] = "11:20"
if rem_at(0, 0, 60) != [] or rem_at(0, 0, 30) != ["11:30"]:
    bad.append(("lead vs late announcement", rem_at(0, 0, 60), rem_at(0, 0, 30)))
news["posts"][0]["at"] = "08:00"
# «дали?» switched off
s3 = {"sb": {}, "reports": []}
bot.subscribe(s3, UID, S)
s3["sb"][bot.who(UID)]["bk"] = False
sent.clear()
bot.remind_back(s3, datetime.datetime(2026, 12, 24, 15, 2, tzinfo=K))
if any(m == "sendMessage" for m, k in sent):
    bad.append(("remind_back despite «не питати»", sent))

# the chat: one bot post a day, by turns
posts = []
for d in range(1, 15):
    day = datetime.date(2027, 1, d)
    s4 = {}
    n = 0
    for hh in (17, 18, 19, 20):
        sent.clear()
        now = datetime.datetime(day.year, day.month, day.day, hh, 10, tzinfo=K)
        bot.daily_prompt(s4, now)
        bot.chat_question(s4, now)
        n += sum(1 for m, k in sent if m in ("sendMessage", "sendPoll"))
    posts.append(n)
if max(posts) > 1 or sum(posts) < 10:
    bad.append(("chat posts per day", posts))
# the weekly summary is opt-in: the settings must not say «так» while the button says «Увімкнути»
import bot as _b
_v = _b.settings_view({"s": ["1.1"]})
_t = _v[0] if isinstance(_v, tuple) else str(_v)
if "Підсумок тижня в неділю: <b>✅" in _t:
    bad.append(("weekly shown as on by default", _t[-200:]))

# 01.01: one підчерга out of two can be taken away, by a button and in words
def two(*ss):
    s5 = {"sb": {}, "reports": []}
    for x_ in ss:
        bot.subscribe(s5, UID, x_)
    return s5


def words(s5, text):
    sent.clear()
    bot.handle_private(s5, {"chat": {"id": UID, "type": "private"}, "from": {"id": UID, "first_name": "x"}, "text": text, "message_id": 1})
    return " ".join(k.get("text") or "" for _, k in sent), str([k.get("reply_markup") for _, k in sent])


def tap(s5, data):
    sent.clear()
    bot.handle_callback(s5, {"id": "q", "from": {"id": UID}, "data": data, "message": {"chat": {"id": UID, "type": "private"}, "message_id": 7}})
    return " ".join(k.get("text") or "" for _, k in sent), str([k.get("reply_markup") for _, k in sent])


ME = bot.who(UID)
have = lambda s5: (s5["sb"].get(ME) or {}).get("s")  # noqa: E731
for t_ in ("А як видалити з боту чергу  ? В мене там 6.2 і 5.2 , треба видалити 5.2", "прибрати 5.2", "Видали 5,2", "відписатися від 5.2", "удалить очередь 5.2", "приберіть, будь ласка, підчергу 5.2"):
    s5 = two("6.2", "5.2")
    a_, b_ = words(s5, t_)
    if have(s5) != ["6.2"] or "Прибрав 5.2" not in a_ or "6.2" not in a_ or "sub_5.2" not in b_:
        bad.append(("take one away in words", t_, have(s5), a_))
s5 = two("6.2", "5.2")
if "st_rm_5.2" not in words(s5, "Як видалити чергу?")[1] or have(s5) != ["6.2", "5.2"]:
    bad.append(("no number: the buttons", sent))
if "'st_rm'" not in str(bot.settings_view(s5["sb"][ME], s5, ME)[1]) or "'st_rm'" in str(bot.settings_view({"s": ["1.1"]})[1]):
    bad.append(("the button is there for two, not for one",))
bot.set_name(s5, ME, "5.2", 0)
if "st_rm_5.2" not in tap(s5, "st_rm")[1]:
    bad.append(("which one", sent))
a_, b_ = tap(s5, "st_rm_5.2")
if have(s5) != ["6.2"] or "6.2" not in a_ or "5.2" in a_.replace("5.2 прибрано", "") or s5.get("nm"):
    bad.append(("taken away by the button", have(s5), a_, s5.get("nm")))
tap(s5, "st_rm_6.2")
if have(s5) != ["6.2"]:
    bad.append(("an old button never takes the last one",))
for t_ in ("5.2 прибрали світло", "видалити 5.3", "світло забрали 5.2", "прибрати воду з підвалу"):
    s5 = two("6.2", "5.2")
    words(s5, t_)
    if have(s5) != ["6.2", "5.2"]:
        bad.append(("not a wish to take away", t_, have(s5)))

print("settings: all OK" if not bad else "settings: FAIL\n  " + "\n  ".join(map(str, bad)))
sys.exit(1 if bad else 0)
