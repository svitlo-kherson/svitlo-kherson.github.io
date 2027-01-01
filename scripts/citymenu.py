"""«🏙️ Місто» in the bot (30.12.2026, chosen by the owner): water, transport, vacancies, phones by button — the same data as on the site —
and topics: a person picks what the bot writes to them about. Nobody gets such a message unless they switched the topic on themselves.

Buttons «ci_…»: ci_home, ci_ut, ci_tr, ci_jobs, ci_tel, ci_top — redraw the same message; ci_v_KEY / ci_t_KEY — switch a topic (from its page /
from the list); ci_n_home, ci_n_top — the same as a new message (under a message that must stay); ci_x_KEY — «не писати про це».
Topics: bot.json → "ct": {the person's hash: {"c": encrypted chat id, "t": [topics]}} (encrypted, see bot.PRIVATE)."""
import datetime
import html
import re
import time

TOPICS = {"ut": ("💧", "Вода, тепло, газ", "перебої та відновлення"),
          "tr": ("🚌", "Транспорт", "маршрути щоранку і зміни вдень"),
          "jobs": ("💼", "Робота", "нові вакансії в Херсоні, раз на день")}
KINDS = {"water": "ut", "heat": "ut", "gas": "ut", "transport": "tr"}
SHORT_ORG = re.compile(r"^МКП «Виробниче управління водопровідно.*$")
B = lambda text, data: {"text": text, "callback_data": data}  # noqa: E731
BACK = [B("‹ Місто", "ci_home")]


def topics_of(st, h):
    return ((st.get("ct") or {}).get(h) or {}).get("t") or []


def switch(st, uid, key, on=None):
    """Turn a topic on or off (on=None: the other way round). → is it on now."""
    import bot
    h, d = bot.who(uid), st.setdefault("ct", {})
    mine = [t for t in topics_of(st, h) if t != key]
    on = key not in topics_of(st, h) if on is None else on
    if on:
        mine.append(key)
    if mine:
        d[h] = {"c": (d.get(h) or {}).get("c") or bot._enc(uid), "t": mine}
    else:
        d.pop(h, None)
    if not d:
        st.pop("ct", None)
    return on


def _today(nj):
    import bot
    return nj.get("date") == datetime.datetime.now(bot.KYIV).date().isoformat()


def _news_row(p):
    """One official post: when, what, the link. The link is left out when the post also tells about a strike."""
    import bot
    import news
    ic, lab = bot.KIND[p["kind"]]
    link = "" if news.DANGER.search(p.get("text", "")) or not p.get("url") else f' · <a href="{html.escape(p["url"])}">джерело</a>'
    day = "" if p.get("d") == datetime.datetime.now(bot.KYIV).date().isoformat() else "учора "
    return f"{ic} <b>{lab}</b>, {day}о {p.get('at', '')}{link}\n{bot.city_text(p)}"


def home(st, h):
    import bot
    return ("🏙️ <b>Місто</b>\n\nЩо вас цікавить? Натисніть 👇" + bot.ads.line(st, "bot"),
            {"inline_keyboard": [[B("🙋 Куди звернутися?", "hp_home"), B("🔧 Майстри", "ms:home")], [B("💧 Вода, тепло, газ", "ci_ut"), B("🚌 Транспорт", "ci_tr")],
                                 [B("🌡 Без опалення", "hp_c_teplo"), B("🩺 Лікарі й аптеки", "hp_g_health")],
                                 [B("💼 Робота", "ci_jobs"), B("📞 Телефони", "ci_tel")],
                                 [{"text": "📌 Оголошення сусідів", "url": bot.SITE + "oholoshennia.html"}],
                                 [{"text": "💵 Тарифи й ціни на пальне", "url": bot.SITE + "taryfy.html"}],
                                 [{"text": "🍲 Рецепти", "url": bot.SITE + "retsepty.html"}, {"text": "📅 Календар порад", "url": bot.SITE + "kalendar.html"}],
                                 [B("🔔 Писати мені про місто", "ci_top")],
                                 [{"text": "🏛 Історії, загадки, поради", "url": bot.SITE + "misto.html"}]]})


def _page(st, h, key, text):
    on = key in topics_of(st, h)
    return text, {"inline_keyboard": [[B("🔕 Більше не писати про це", f"ci_v_{key}") if on else B("🔔 Писати мені про це", f"ci_v_{key}")], BACK]}


def utilities(st, h):
    import bot
    nj = bot._news()
    rows = [_news_row(p) for p in (nj.get("city") or []) if KINDS.get(p.get("kind")) == "ut"][-3:][::-1]
    text = "💧 <b>Вода, тепло, газ</b>\n\n" + ("\n\n".join(rows) if rows else
                                               "Сьогодні офіційних повідомлень про перебої немає." if _today(nj) else "Свіжих повідомлень ще не отримав.")
    return _page(st, h, "ut", text + "\n\n<b>Немає води, тепла чи газу? Телефонуйте:</b>\n💧 Водоканал: 066 040 01 32\n🌡 Тепло: 067 174 88 42\n"
                                     "🔥 Херсонгаз, аварія: 050 396 75 10\n💨 Запах газу: <b>104</b>")


def transport(st, h):
    import bot
    return _page(st, h, "tr", bot.transport_text())


def _job(j):
    title = re.sub(r"\s+", " ", j.get("title", "")).strip()
    title = html.escape(title[:1].upper() + title[1:])
    org = html.escape(SHORT_ORG.sub("Херсонський водоканал", j.get("org", "")))
    url = html.escape(j.get("url", ""))
    return "• " + (f'<a href="{url}">{title}</a>' if url else f"<b>{title}</b>") + "\n   " + " · ".join(x for x in (html.escape(j.get("pay", "")), org) if x)


def _jobs_text(js):
    """The newest eight; the rest are on the site's page."""
    import bot
    js = sorted(js, key=lambda j: j.get("d", ""), reverse=True)
    return "\n".join(map(_job, js[:8])) + (f"\n\nПоказав 8 з {len(js)}." if len(js) > 8 else "") + f'\n\nНатисніть на назву — там опис і як подати резюме.\n<a href="{bot.SITE}robota.html">Усі вакансії на сайті</a>'


def jobs(st, h):
    import bot
    j = bot._news().get("jobs") or []
    return _page(st, h, "jobs", "💼 <b>Вакансії в Херсоні</b>\n\n" + (_jobs_text(j) if j else "Свіжих вакансій зараз немає."))


def phones(st, h):
    import bot
    return bot.PHONES, {"inline_keyboard": [[{"text": "☎️ Усі телефони на сайті", "url": bot.SITE + "telefony.html"}], BACK]}


def topics(st, h):
    mine = topics_of(st, h)
    return ("🔔 <b>Про що вам писати?</b>\nНатисніть на тему, щоб увімкнути. Ще раз — щоб вимкнути.\n\n" +
            "\n".join(f"{ic} <b>{n}</b> — {what}: {'✅ пишу' if k in mine else '❌ не пишу'}" for k, (ic, n, what) in TOPICS.items()) +
            "\n\nЛише офіційні повідомлення. Без звуку, вночі не пишу.",
            {"inline_keyboard": [[B(("✅ " if k in mine else "") + f"{ic} {n}", f"ci_t_{k}")] for k, (ic, n, _) in TOPICS.items()] + [BACK]})


PAGES = {"home": home, "ut": utilities, "tr": transport, "jobs": jobs, "tel": phones, "top": topics}


def show(st, uid, chat, page="home"):
    """A page as a new message."""
    import bot
    bot.bump(st, "ci_" + page)
    text, kb = PAGES[page](st, bot.who(uid))
    bot.api("sendMessage", chat_id=chat, text=text, reply_markup=kb)


def tap(st, cb):
    import bot
    uid, chat, mid = cb["from"]["id"], cb["message"]["chat"]["id"], cb["message"]["message_id"]
    m = re.fullmatch(r"ci_(?:(n|v|t|x)_)?(\w+)", cb["data"])
    act, key = m.groups() if m else (None, "")
    if act in ("v", "t", "x") and key in TOPICS:
        on = switch(st, uid, key, False if act == "x" else None)
        ic, name, _ = TOPICS[key]
        bot.answer_cb(cb, text=f"{ic} {name}: " + ("писатиму ✅" if on else "більше не писатиму"))
        if act == "x":
            bot.api("sendMessage", chat_id=chat, text=f"🔕 Про «{name}» більше не писатиму.", reply_markup={"inline_keyboard": [[B("🔔 Мої теми", "ci_top")]]})
            return
        bot.redraw(chat, mid, *PAGES[key if act == "v" else "top"](st, bot.who(uid)))
        return
    bot.answer_cb(cb)
    if key not in PAGES or act not in (None, "n"):
        return
    if act == "n":
        show(st, uid, chat, key)
        return
    bot.bump(st, "ci_" + key)
    bot.redraw(chat, mid, *PAGES[key](st, bot.who(uid)))


# ---------- the messages themselves ----------
def _send(st, key, text, now, hold=0):
    """One text to everyone who chose this topic. → how many."""
    import bot
    n = 0
    for h, e in list((st.get("ct") or {}).items()):
        if key not in e.get("t", []):
            continue
        try:
            bot.mass_send(st, "ct:" + h, e.get("c", ""), hold=hold, now=now, disable_notification=True, text=text,
                          reply_markup={"inline_keyboard": [[B("🏙️ Місто", "ci_n_home"), B("🔕 Не писати про це", f"ci_x_{key}")]]})
            n += 1
        except Exception as ex:  # noqa: BLE001
            if bot.stopped(ex):
                bot.forget(st, h)
            else:
                print("bot: topic message failed", str(ex)[:80])
    if n:
        bot.bump(st, "cs_" + key, n)
    return n


def fresh(st, city, now):
    """Called by bot.autopost with the city news it has just taken (each comes once, at night they wait for 7:00)."""
    for key in ("ut", "tr"):
        rows = [_news_row(p) for kind, _, p, _ in city if KINDS.get(kind) == key]
        if rows:            # with «не писати вночі» news about water may wait for the morning, a transport change is old by then
            _send(st, key, "\n\n".join(rows), now, hold=now.timestamp() + 10 * 3600 if key == "ut" else 0)


def daily(st, now=None):
    """Once a day: the routes when ХМВА announced them (7–11), new vacancies (10–18)."""
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    if st.get("auto_off") or not st.get("ct"):
        return
    nj, day, cd = bot._news(), now.date().isoformat(), st.setdefault("cd", {})
    t = nj.get("transport") or {}
    if t.get("d") == day and 7 <= now.hour < 11 and cd.get("tr") != day:
        cd["tr"] = day                         # before sending: never twice
        _send(st, "tr", bot.transport_text(now), now)
    js, seen = [j for j in nj.get("jobs") or [] if j.get("id")], cd.get("jid")
    seen = cd["jid"] = seen if isinstance(seen, dict) else {}
    top = {}                                   # every channel numbers its posts itself: the largest number seen is kept for each
    for j in js:
        k = j.get("src") or "ks"
        top[k] = max(top.get(k, 0), j["id"])
    for k, n in top.items():
        seen.setdefault(k, n)                  # a channel met for the first time: only what appears from now on is new
    new = [j for j in js if j["id"] > seen[j.get("src") or "ks"]]
    if new and 10 <= now.hour < 18 and cd.get("jobs") != day:
        cd["jobs"] = day
        seen.update({k: max(n, seen[k]) for k, n in top.items()})
        _send(st, "jobs", "💼 <b>Нові вакансії в Херсоні</b>\n\n" + _jobs_text(new), now)


# ---------- one time, 4.01.2027: the bot's subscribers are told about «Місто» (the owner approved the text and the day) ----------
HELLO_DAY, HELLO_HOURS, SLICE = "2027-01-04", (12, 17), 15
HELLO = ("🏙️ У боті з’явилася кнопка «Місто»: вода, транспорт, робота й телефони служб.\n"
         "Хочете, щоб бот сам писав вам про це? Натисніть «🔔 Писати мені про місто» й оберіть теми. Без звуку, вимкнути можна одним дотиком.")


def hello(st, now=None):
    """One silent message per subscriber, ever; in portions, so the bot answers people in between. The mark is put before sending."""
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    if now.date().isoformat() != HELLO_DAY or not HELLO_HOURS[0] <= now.hour < HELLO_HOURS[1] or st.get("auto_off") or bot.AB_NOW or st.get("oq"):
        return
    t0, n, c = time.time(), 0, st.setdefault("chc", {"sent": 0, "no": 0})
    for h, e in list((st.get("sb") or {}).items()):
        if e.get("ch") or topics_of(st, h):          # those who already chose topics know about it
            continue
        if time.time() - t0 > SLICE:
            break
        uid = bot._dec(e.get("c", ""))
        if not uid:
            continue
        e["ch"] = 1
        n += 1
        try:
            bot.api("sendMessage", chat_id=uid, text=HELLO, disable_notification=True,
                    reply_markup={"inline_keyboard": [[B("🔔 Писати мені про місто", "ci_n_top")], [B("🏙️ Місто", "ci_n_home")]]})
            c["sent"] += 1
        except Exception as ex:  # noqa: BLE001
            if "429" in str(ex):
                e.pop("ch")                          # refused, not delivered: again in the next portion
                break
            c["no"] += 1
            if bot.stopped(ex):
                bot.forget(st, h)
            else:
                print("bot: hello failed", str(ex)[:80])
    if n:
        bot.STATE.write_text(bot.json.dumps(bot.seal(st), ensure_ascii=False) + "\n", encoding="utf-8")     # a crash must not write twice
        print("bot: city hello", c)
