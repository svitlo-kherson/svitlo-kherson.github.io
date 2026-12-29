"""City rubrics: at most one short «interesting» post a day in the channels, about the city and home, not about the light.

Readers are children, adults and pensioners: simple words, one thought, nothing to be afraid of. The same texts make the page misto.html
(scripts/misto.py), so a post has a place to live, to be found in search and to be forwarded.

  Monday    10:00  dates of the week, only when there are any (then bot.weekly_extra does not post «how to find your підчерга»)
  Tuesday   12:00  the city: a fact about Kherson
  Wednesday        nothing here: bot.weekly_extra has its safety tip
  Thursday  12:00  home and money: scams, saving electricity
  Friday    12:00  a riddle; the answer is a spoiler in Telegram and on the page for Viber/Facebook;
                   under it the weather for the weekend (sunday.weekend_text)
  Saturday  12:00  something to do together at home without electricity
  Sunday           nothing here: sunday.py at 12:00, bot.weekly_channel in the evening

Never while there is an accident (bot.AB_NOW), with /auto off, on the 1st of a month (the month in numbers) or on a day with a greeting.
A post that found no quiet minute till 18:00 is not lost: the same text goes out next week.
Facts are checked: every city text in rubrics.json has its source («s»); do not add one without a source.
"""
import datetime
import json
import pathlib

ON = True             # the owner saw the texts and said yes on 29.12.2026
SITE = "https://svitlo-kherson.github.io/"
PAGE = SITE + "misto.html"
DATA = json.loads((pathlib.Path(__file__).parent / "rubrics.json").read_text(encoding="utf-8"))
MONTHS = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"]
DAYS = ["понеділок", "вівторок", "середа", "четвер", "п’ятниця", "субота", "неділя"]
PLAN = {1: "city", 3: "home", 4: "riddle", 5: "family"}
FROM, TILL = 12, 18
GREETING = {(1, 1), (12, 25), (12, 31)}        # these days have a post of their own
SHARE = "📤 Сподобалося? Перешліть рідним і сусідам."

FIXED = {(1, 22): "День Соборності України", (3, 8): "Міжнародний жіночий день", (5, 8): "День пам’яті та перемоги над нацизмом",
         (5, 9): "День Європи", (6, 1): "День захисту дітей", (6, 18): "день народження Херсона (1778)", (6, 28): "День Конституції України",
         (7, 15): "День Української Державності", (8, 23): "День Державного Прапора", (8, 24): "День Незалежності України",
         (9, 1): "День знань", (10, 1): "День захисників і захисниць України", (11, 11): "День визволення Херсона (2022)",
         (12, 6): "День святого Миколая"}


def easter(year):
    """Orthodox Easter by the Gregorian calendar (Meeus; 13 days between the calendars till 2099)."""
    a, b, c = year % 4, year % 7, year % 19
    d = (19 * c + 15) % 30
    e = (2 * a + 4 * b - d + 34) % 7
    m, day = divmod(d + e + 114, 31)
    return datetime.date(year, m, day + 1) + datetime.timedelta(days=13)


def week_dates(day):
    """[(date, name)] of the seven days from this one."""
    out = []
    for i in range(7):
        d = day + datetime.timedelta(days=i)
        if (d.month, d.day) in FIXED:
            out.append((d, FIXED[(d.month, d.day)]))
        if d == easter(d.year):
            out.append((d, "Великдень"))
        if d == easter(d.year) + datetime.timedelta(days=49):
            out.append((d, "Трійця"))
    return out


def dates_text(day):
    rows = [f"• {d.day} {MONTHS[d.month - 1]}, {DAYS[d.weekday()]} — {name}" for d, name in week_dates(day)]
    return "🗓 <b>Дати цього тижня</b>\n\n" + "\n".join(rows) + "\n\nГарного тижня вам і вашим рідним!" if rows else ""


def text(kind, i):
    """The post: Telegram HTML. The riddle's answer is a spoiler; viber.plain turns it into a link to the page."""
    x = DATA[kind][i % len(DATA[kind])]
    if kind == "city":
        return f"🏛 <b>Херсон, який ми любимо</b>\n\n<b>{x['t']}</b>\n{x['b']}\n\n{SHARE}\n📖 Усі історії про місто: {PAGE}"
    if kind == "home":
        return f"🏠 <b>Дім і гаманець</b>\n\n<b>{x['t']}</b>\n{x['b']}\n\n📤 Перешліть батькам, бабусям і дідусям — їм це може знадобитися."
    if kind == "riddle":
        return f"🧩 <b>П’ятнична загадка</b>\n\n{x['b']}\n\nВідповідь: <tg-spoiler>{x['a']}</tg-spoiler>\n\n📤 Загадайте її дітям або друзям."
    return f"🎲 <b>Вихідні разом, без екранів</b>\n\n<b>{x['t']}</b>\n{x['b']}\n\n📖 Ще ідеї: {PAGE}"


def city_rubric(st, now=None):
    """Called every couple of minutes from the main loop; posts at most once a day."""
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    if not ON or st.get("auto_off") or not bot.channel_name() or bot.AB_NOW.get("why"):
        return
    day, w = now.date(), st.setdefault("rub", {})
    if w.get("d") == day.isoformat() or day.day == 1 or (day.month, day.day) in GREETING:
        return
    if day.weekday() == 0:
        t = dates_text(day) if 10 <= now.hour < TILL else ""
        kind = None
    else:
        kind = PLAN.get(day.weekday())
        t = text(kind, w.get(kind, 0)) if kind and FROM <= now.hour < TILL else ""
    if not t:
        return
    w["d"] = day.isoformat()                    # first: a failure must not repeat the post every two minutes
    if kind == "riddle":
        import sunday
        t += sunday.weekend_text()              # "" when there is no forecast
    if kind:
        w[kind] = w.get(kind, 0) + 1
    bot.to_channel(t, silent=True)
    st["posts"] = (st.get("posts", []) + bot.POSTS)[-20:]
    bot.POSTS.clear()
