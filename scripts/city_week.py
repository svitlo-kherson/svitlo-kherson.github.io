"""«Тиждень у Херсоні»: Saturday 18:00, one short silent post in the Telegram channel about the city, not about the light.
The Sunday posts have the rest: sunday.py names vacancies with the pay, bot.weekly_channel counts outages — nothing of that is repeated here.
Numbers and routes only, no words of people and no news about damage or stopped transport.
`python scripts/city_week.py` prints the post from the current state."""
import datetime
import html

ON = True                                     # the owner saw the sample and said yes on 30.12.2026
HOUR = 18


def collect(st, now, nj):
    """Remember the routes of each day and the new vacancies: news.json itself keeps only the last day."""
    since = (now.date() - datetime.timedelta(days=6)).isoformat()
    s = st.setdefault("cw", {})
    s.setdefault("since", now.date().isoformat())       # neighbours' messages and ads are counted from this day on
    t = nj.get("transport") or {}
    if t.get("d") and (t.get("bus") or t.get("trol")):
        s.setdefault("rt", {})[t["d"]] = [t.get("bus") or [], t.get("trol") or []]
    for j in nj.get("jobs") or []:
        if j.get("id") and j.get("d"):
            s.setdefault("jobs", {})[j.get("src", "") + str(j["id"])] = j["d"]        # each source numbers its posts itself
    s["rt"] = {d: v for d, v in s.get("rt", {}).items() if d >= since}
    s["jobs"] = {i: d for i, d in s.get("jobs", {}).items() if d >= since}


def usual(days, i):
    """Routes that ran on at least half of the known days."""
    got = [v[i] for v in days if v[i]]
    names = {x for v in got for x in v}
    return sorted((x for x in names if sum(x in v for v in got) * 2 >= len(got)), key=lambda x: (len(x), x))


def weather(fetch=None):
    """Monday to Friday of the next week in one line; "" without a forecast."""
    import bot
    import sunday
    try:
        d = (fetch or forecast)()
        rows = [(d["temperature_2m_min"][i], d["temperature_2m_max"][i], d["precipitation_probability_max"][i] or 0, d["weather_code"][i], datetime.date.fromisoformat(x))
                for i, x in enumerate(d["time"]) if i >= 2 and datetime.date.fromisoformat(x).weekday() < 5][:5]
        if len(rows) < 5:
            return ""
        sign = lambda x: f"+{round(x)}" if round(x) > 0 else str(round(x)).replace("-", "−")  # noqa: E731
        wet = [f"у {('понеділок', 'вівторок', 'середу', 'четвер', 'п’ятницю')[r[4].weekday()]}" for r in rows if r[2] >= 60]
        snow = any(r[2] >= 60 and "сніг" in bot.WMO.get(r[3], "") for r in rows)
        tail = "" if not wet else f", {'опади, місцями сніг,' if snow else 'дощ'} " + ("майже щодня" if len(wet) > 3 else ", ".join(wet[:-1]) + (" і " if wet[:-1] else "") + wet[-1])
        return f"🌤 <b>Погода на будні:</b> від {sign(min(r[0] for r in rows))}° до {sign(max(r[1] for r in rows))}°{tail}."
    except Exception as e:  # noqa: BLE001
        print("city week: no forecast", type(e).__name__)
        return ""


def forecast():
    import json
    import urllib.request
    u = ("https://api.open-meteo.com/v1/forecast?latitude=46.6354&longitude=32.6169&timezone=Europe%2FKyiv&forecast_days=8"
         "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max")
    with urllib.request.urlopen(u, timeout=10) as r:
        return json.loads(r.read().decode())["daily"]


def text(st, now, fetch=None):
    """The post, or "" when there is too little to say."""
    import bot
    import rubric
    c, s, tp = bot.week_counters(st, now, False), st.get("cw") or {}, bot.topics()
    n = lambda k, one, few, many: f"<b>{k}</b> " + (one if k % 10 == 1 and k % 100 != 11 else few if k % 10 in (2, 3, 4) and k % 100 not in (12, 13, 14) else many)  # noqa: E731
    if s.get("since", "9") > (now.date() - datetime.timedelta(days=now.weekday())).isoformat():
        c = {}                                # counted for a part of the week only: no numbers that are too small
    rows = []
    days = list((s.get("rt") or {}).values())
    if len(days) >= 3:
        bus, trol = usual(days, 0), usual(days, 1)
        rows.append("🚌 <b>Транспорт.</b> Найчастіше їздили" + (f" автобуси {', '.join('№' + x for x in bus)}" if bus else "") +
                    (" і" if bus and trol else "") + (f" тролейбуси {', '.join('№' + x for x in trol)}" if trol else "") + ". Маршрути на день — щоранку в «Херсон сьогодні».")
    if len(s.get("jobs") or {}) >= 3:
        rows.append(f"💼 <b>Робота.</b> {n(len(s['jobs']), 'нова вакансія', 'нові вакансії', 'нових вакансій')} у Херсоні: {bot.SITE}robota.html")
    if c.get("ads", 0) >= 3:
        rows.append(f"🛒 <b>Сусіди продають, міняють і віддають:</b> {n(c['ads'], 'оголошення', 'оголошення', 'оголошень')} — <a href=\"{html.escape(bot.chat_topic('market'))}\">подивитися</a>")
    if c.get("petn", 0) and tp.get("pets"):
        rows.append(f"🐾 <b>Тварини.</b> Гляньте, раптом ви когось бачили: <a href=\"{html.escape(bot.chat_topic('pets'))}\">загубилися і знайшлися</a>")
    if c.get("msg", 0) >= 50:
        rows.append(f"💬 <b>Чат сусідів.</b> {n(c['msg'], 'повідомлення', 'повідомлення', 'повідомлень')} за тиждень. Дякуємо, що підказуєте одне одному 💛")
    own = len(rows)
    w = weather(fetch)
    if w:
        rows.append(w)
    dates = [f"{d.day} {rubric.MONTHS[d.month - 1]} — {name}" for d, name in rubric.week_dates(now.date() + datetime.timedelta(days=1))]
    if dates:
        rows.append("🗓 <b>Попереду:</b> " + "; ".join(dates) + ".")
    return "🌇 <b>Тиждень у Херсоні</b>\n\n" + "\n\n".join(rows) + "\n\nТихого вечора вам і вашим рідним!" if own and len(rows) >= 2 else ""


def run(st, now=None):
    """Called every two minutes: collects all week, posts once on Saturday evening."""
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    collect(st, now, bot._news())
    day, name = now.date().isoformat(), bot.channel_name()
    s = st["cw"]
    if not ON or now.weekday() != 5 or now.hour != HOUR or s.get("d") == day or st.get("auto_off") or bot.AB_NOW or not name or day in bot.HOLIDAYS:
        return
    t = text(st, now)
    s["d"] = day                              # before sending: never twice
    if t:
        m = bot.api("sendMessage", chat_id="@" + name, text=t, disable_notification=True, reply_markup={"inline_keyboard": [[bot.share_button()]]})
        s["mid"] = (m or {}).get("message_id") if isinstance(m, dict) else None


# ---------- one time, 2.01.2027 18:30: the neighbours' chat is told about the channel (the owner approved the text and the time on 31.12) ----------
CHAT_DAY, CHAT_FROM, CHAT_TILL = "2027-01-02", (18, 30), 21
CHAT_TEXT = ("🏙️ <b>Сьогодні в каналі вийшов перший «Тиждень у Херсоні»</b>\n\n"
             "Коротко про місто: транспорт, нові вакансії й погода на наступні дні. Щосуботи о 18:00.\n\n"
             "📷 А з 10 січня там з’являтимуться світлини старого Херсона, яким понад сто років.\n\n"
             "У чаті цих дописів немає. Приходять без звуку.")


def chat_invite(st, now=None):
    """Only when the weekly post really went out: the button opens it."""
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    s, day, chat, name = st.get("cw") or {}, now.date().isoformat(), bot._chat(), bot.channel_name()
    if day != CHAT_DAY or (now.hour, now.minute) < CHAT_FROM or now.hour >= CHAT_TILL or s.get("ci") or s.get("d") != day or not s.get("mid") \
            or st.get("auto_off") or bot.AB_NOW or not chat or not name:
        return
    s["ci"] = day                             # before sending: never twice
    bot.api("sendMessage", chat_id=chat, text=CHAT_TEXT, disable_notification=True,
            reply_markup={"inline_keyboard": [[{"text": "📣 Подивитися в каналі", "url": f"https://t.me/{name}/{s['mid']}"}]]})


if __name__ == "__main__":
    import json
    import pathlib
    import bot
    print(text(json.loads((pathlib.Path(__file__).parent.parent / "bot.json").read_text(encoding="utf-8")), datetime.datetime.now(bot.KYIV)))
