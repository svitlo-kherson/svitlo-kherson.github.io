"""«🏙️ Місто» in the bot, the topics people choose, and the owner's «Як ми ростемо». Run: python scripts/test_citymenu.py"""
import datetime
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import citymenu  # noqa: E402
import growth  # noqa: E402

sent, bad = [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 500 + len(sent)}
bot.admins = lambda: {1}
bot.channel_name = lambda: "chan"
UID = 4242
D = datetime.datetime.now(bot.KYIV).date().isoformat()
NEWS = {"date": D, "city": [
    {"id": 1, "kind": "water", "d": D, "at": "09:10", "url": "https://t.me/x/1", "text": "На Острові тимчасово немає води. Відновлять о 15:00."},
    {"id": 2, "kind": "heat", "d": D, "at": "09:20", "url": "https://t.me/x/2", "text": "Через ворожий обстріл зупинено котельню. Без опалення частина будинків."},
    {"id": 3, "kind": "transport", "d": D, "at": "10:00", "url": "https://t.me/x/3", "text": "Відновлено рух тролейбусів."}],
    "transport": {"d": D, "at": "08:30", "bus": ["3", "4"], "trol": ["9"]},
    "jobs": [{"id": 12, "title": "водій <авто>", "org": "КП «Парки Херсона»", "pay": "20 000 грн", "url": "https://t.me/robotaKS/12", "d": D},
             {"id": 11, "title": "електромонтер", "org": "МКП «Виробниче управління водопровідно-каналізаційного господарства міста Херсона»", "pay": "", "url": "", "d": D}]}
bot._news = lambda: NEWS


def ok(what, cond):
    if not cond:
        bad.append((what, sent[-3:]))


pm = lambda text: {"chat": {"id": UID, "type": "private"}, "from": {"id": UID, "first_name": "Т"}, "text": text, "message_id": 1}  # noqa: E731
cb = lambda data: {"id": "q", "data": data, "from": {"id": UID}, "message": {"message_id": 77, "chat": {"id": UID, "type": "private"}}}  # noqa: E731


def say(text):
    sent.clear()
    bot.handle_private(st, pm(text))
    return sent[-1][1] if sent else {}


def press(data):
    sent.clear()
    bot.handle_callback(st, cb(data))
    return sent[-1][1]


buttons = lambda k: [b.get("callback_data") for r in k["reply_markup"]["inline_keyboard"] for b in r]  # noqa: E731
st = {"reports": []}
ok("the keyboard has the button", any(b["text"] == "🏙️ Місто" for r in bot.MENU["keyboard"] for b in r))
for t in ("🏙️ Місто", "місто", "/misto", "/start misto"):
    ok(t, "ci_ut" in buttons(say(t)) and len(sent) == 1)
ok("deep link to a page", "курсували" in str(say("/start misto_tr")) and "ci_v_tr" in buttons(sent[-1][1]))
for t in ("робота", "Вакансії?", "шукаю роботу"):
    ok(t, "Вакансії в Херсоні" in say(t)["text"])
ok("«не працює» is not about vacancies", "Вакансії" not in str(say("бот не працює")))

# every page opens in the same message and leads back; Telegram's limit
for p in citymenu.PAGES:
    k = press("ci_" + p)
    ok("page " + p, [m for m, _ in sent] == ["answerCallbackQuery", "editMessageText"] and len(k["text"]) < 4000 and (p == "home" or "ci_home" in buttons(k)))
u = press("ci_ut")["text"]
ok("water: news and phones", "немає води" in u and "066 040 01 32" in u and "t.me/x/1" in u)
ok("no strikes, and no link to such a post", "обстріл" not in u and "t.me/x/2" not in u and "Без опалення" in u)
j = press("ci_jobs")["text"]
ok("vacancies are escaped, the long name is short", "Водій &lt;авто&gt;" in j and "Херсонський водоканал" in j)
old, NEWS["city"], NEWS["date"] = NEWS["city"], [], "2020-01-01"
ok("old data: does not say that all is well", "перебої немає" not in press("ci_ut")["text"])
NEWS["city"], NEWS["date"] = old, D

# topics: nobody is written to before choosing
at = lambda h, m=0: datetime.datetime.now(bot.KYIV).replace(hour=h, minute=m, second=0)  # noqa: E731
fresh = [(p["kind"], None, p, None) for p in NEWS["city"]]
bot.subscribe(st, UID, bot.subs()[0])
sent.clear()
citymenu.fresh(st, fresh, at(12))
citymenu.daily(st, at(9))
citymenu.daily(st, at(11))
ok("not chosen: nothing is sent", not sent and "cd" not in st)
k = press("ci_v_ut")
ok("on from the page", "ci_v_ut" in buttons(k) and "Більше не писати" in str(k["reply_markup"]) and st["ct"][bot.who(UID)]["t"] == ["ut"])
ok("on from the list", "Транспорт</b> — маршрути щоранку і зміни вдень: ✅" in press("ci_t_tr")["text"])
sent.clear()
citymenu.fresh(st, fresh, at(12))
ok("one message per topic, silent, one tap to stop", len(sent) == 2 and all(k["chat_id"] == UID and k["disable_notification"] for _, k in sent) and
   "ci_x_ut" in buttons(sent[0][1]) and "води" in sent[0][1]["text"] and "тролейбус" not in sent[0][1]["text"] and "тролейбус" in sent[1][1]["text"])
sent.clear()
for h, m in ((6, 0), (9, 0), (9, 30), (12, 0)):
    citymenu.daily(st, at(h, m))
ok("the routes once a morning, no vacancies", len(sent) == 1 and "курсу" in sent[0][1]["text"])
press("ci_t_jobs")
sent.clear()
citymenu.daily(st, at(12))
ok("vacancies already seen are not news", not sent)
NEWS["jobs"].insert(0, {"id": 13, "title": "лікар", "org": "Лікарня", "pay": "", "url": "", "d": D})
citymenu.daily(st, at(9))
ok("vacancies not before 10", not sent)
citymenu.daily(st, at(12))
citymenu.daily(st, at(13))
ok("a new vacancy once", len(sent) == 1 and "Лікар" in sent[0][1]["text"] and "Водій" not in sent[0][1]["text"])
# the second channel has its own, larger numbers
tomorrow = at(12) + datetime.timedelta(days=1)
sent.clear()
NEWS["jobs"] += [{"id": 15000 + i, "title": f"посада {i}", "org": "Х", "pay": "", "url": "", "d": D, "src": "rk"} for i in range(16)]
citymenu.daily(st, tomorrow)
ok("a new channel: its old vacancies are not news", not sent)
NEWS["jobs"].insert(0, {"id": 14, "title": "слюсар", "org": "Х", "pay": "", "url": "", "d": D})
NEWS["jobs"].append({"id": 15020, "title": "швачка", "org": "Х", "pay": "", "url": "", "d": D, "src": "rk"})
citymenu.daily(st, tomorrow)
citymenu.daily(st, tomorrow + datetime.timedelta(days=1))
ok("both channels are followed", len(sent) == 1 and "Слюсар" in sent[0][1]["text"] and "Швачка" in sent[0][1]["text"] and "Посада" not in sent[0][1]["text"])
ok("a long list: eight and a link", "Показав 8 з 21" in press("ci_jobs")["text"] and "robota.html" in sent[-1][1]["text"])
sent.clear()
citymenu.daily(dict(st, auto_off=1, cd={}), at(9))
ok("/auto off", not sent)

# without a підчерга the queue still delivers; «не писати вночі»; stopped the bot
solo = {"reports": []}
citymenu.switch(solo, 77, "ut", True)
bot.QUEUE_ON = True
sent.clear()
citymenu.fresh(solo, fresh, at(12))
bot.flush_out(solo)
ok("from the queue, no subscription to a підчерга needed", len(sent) == 1 and sent[0][1]["chat_id"] == 77)
sent.clear()
citymenu.fresh(solo, fresh, at(12))
citymenu.switch(solo, 77, "ut", False)
bot.flush_out(solo)
ok("switched off meanwhile: not sent", not sent and "ct" not in solo)
st["sb"][bot.who(UID)]["nq"] = True
citymenu.fresh(st, fresh, at(22, 30))
ok("«не писати вночі»: water waits for the morning, transport is dropped", not st.get("oq") and [b["to"][0][0] for b in st["held"]] == ["ct:" + bot.who(UID)])
st.pop("held")


def blocked(m, **k):
    raise RuntimeError("Forbidden: bot was blocked by the user")


good, bot.api = bot.api, blocked
citymenu.fresh(st, fresh, at(12))
bot.flush_out(st)
ok("stopped the bot: forgotten everywhere", not st.get("ct") and not st.get("sb"))
bot.api, bot.QUEUE_ON = good, False
citymenu.switch(st, UID, "tr", True)
ok("/vidpys switches the topics off too", "вимкнено" in say("/vidpys")["text"] and not st.get("ct"))
citymenu.switch(st, UID, "tr", True)
press("ci_x_tr")
ok("«не писати про це»", not st.get("ct") and [m for m, _ in sent] == ["answerCallbackQuery", "sendMessage"])
citymenu.switch(st, UID, "jobs", True)
ok("the choice is encrypted in bot.json", "ct" not in bot.seal(st) and bot.unseal(bot.seal(st))["ct"] == st["ct"])

# one time, 4 January: subscribers hear about «Місто»
import tempfile  # noqa: E402
bot.STATE = Path(tempfile.mkdtemp()) / "bot.json"
hs = {"reports": []}
for u in (21, 22, 23):
    bot.subscribe(hs, u, bot.subs()[0])
citymenu.switch(hs, 23, "ut", True)
jan = lambda d, h: datetime.datetime(2027, 1, d, h, 5, tzinfo=bot.KYIV)  # noqa: E731
sent.clear()
for d, h in ((3, 13), (4, 11), (4, 17), (5, 13)):
    citymenu.hello(hs, jan(d, h))
bot.AB_NOW["why"] = "neigh"
citymenu.hello(hs, jan(4, 13))
bot.AB_NOW.clear()
ok("only on 4 January in the day, not in an accident", not sent)
citymenu.hello(hs, jan(4, 13))
citymenu.hello(bot.unseal(json.loads(bot.STATE.read_text(encoding="utf-8"))), jan(4, 14))
ok("once each, silent, not to those who chose topics", sorted(k["chat_id"] for _, k in sent) == [21, 22] and all(k["disable_notification"] for _, k in sent) and hs["chc"]["sent"] == 2)

# «Як ми ростемо»
sun = datetime.datetime(2027, 1, 3, 20, 10, tzinfo=bot.KYIV)
post = lambda i, d, v, t: f'<div class="tgme_widget_message_wrap"><div data-post="chan/{i}"><div class="tgme_widget_message_text js" dir="auto">{t}</div><span class="tgme_widget_message_views">{v}</span><time datetime="{d}T10:00:00+00:00"></time>'  # noqa: E731
pages = {None: post(9, "2027-01-02", "1.2K", "<b>Світло</b><br/>сьогодні &amp; завтра") + post(10, "2027-01-03", "50", "новий"), 9: post(5, "2026-12-30", "200", "старіший") + post(4, "2026-12-20", "999", "торік")}


def gc(kind, q):
    if kind == "stats/total":
        return {"total": 1500, "total_events": 500} if "start=2026-12-27" in q else {"total": 900, "total_events": 100}
    if kind == "stats/toprefs":
        return {"stats": [{"name": "", "count": 900}, {"name": "Google", "count": 30}, {"name": "web.telegram.org", "count": 5}, {"name": "Telegram Messenger", "count": 6}]}
    return {"hits": [{"path": "/", "count": 1000}, {"path": "/misto.html", "count": 40}, {"path": "event-fab-chat", "event": True, "count": 7},
                     {"path": "click-чат-сусідів-з-відповіді", "event": True, "count": 3}, {"path": "miss/Перекопська 146", "event": True, "count": 9},
                     {"path": "event-стерли-адресу", "event": True, "count": 99}]}


g = {"members": {"channel": 140, "chat": 449}, "sb": {"a": {}}, "ct": {"a": {"t": ["ut", "tr"]}}, "wk": {"w": sun.strftime("%G-W%V"), "ci_home": 12, "cs_ut": 4}}
text, cur = growth.report(g, sun, gc, lambda b: pages[b])
for want in ("Канал: <b>140</b> (+32)", "Чат сусідів: <b>449</b> (без змін)", "💧 1 · 🚌 1", "Постів за тиждень: <b>3</b>, у середньому <b>700</b>", 'chan/9">Світло сьогодні &amp; завтра</a> — <b>1200</b>',
             "Відвідувань: <b>1 000</b>, тижнем раніше 800", "💬 відкрили чат <b>10</b>", "misto.html <b>40</b>", "Google <b>30</b> · Telegram <b>11</b>", "меню <b>12</b>", "за темами: <b>4</b>"):
    ok("report: " + want, want in text or bad.append(text))
ok("no addresses, no noise", "Перекопська" not in text and "стерли" not in text)
real = growth.report
growth.report = lambda st_, now: real(st_, now, lambda *a: 1 / 0, lambda b: 1 / 0)
sent.clear()
growth.weekly(g, sun.replace(hour=19))
growth.weekly(g, sun - datetime.timedelta(days=1))
ok("only on Sunday from 20:00", not sent)
growth.weekly(g, sun)
growth.weekly(g, sun)
ok("once, to the owner; what did not answer is named", len(sent) == 1 and sent[0][1]["chat_id"] == 1 and "не вдалося прочитати: канал, сайт" in sent[0][1]["text"])
ok("the next one compares with this Sunday", g["gr"]["n"]["channel"] == 140 and "(+5)" in real(dict(g, members={"channel": 145}), sun, gc, lambda b: pages[b])[0])

for b in bad:
    print("✗", b)
print("test_citymenu:", "ok" if not bad else f"{len(bad)} problems")
sys.exit(1 if bad else 0)
