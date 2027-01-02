"""City rubrics: at most one short «interesting» post a day in the channels, about the city and home, not about the light.

Readers are children, adults and pensioners: simple words, one thought, nothing to be afraid of. The same texts make the page misto.html
(scripts/misto.py), so a post has a place to live, to be found in search and to be forwarded.

  Monday    10:00  dates of the week, only when there are any (then bot.weekly_extra does not post its «how to»)
  Tuesday   12:00  a fact about Kherson, every second week a Ukrainian word
  Wednesday 12:00  a safety and health tip for the season
  Thursday  12:00  home and money: scams, kitchen, saving electricity
  Friday    12:00  a riddle; the answer is a spoiler in Telegram and on the page for Viber/Facebook;
                   under it the weather for the weekend (sunday.weekend_text)
  Saturday  12:00  something to do together at home without electricity
  Sunday           nothing here: sunday.py at 12:00, bot.weekly_channel in the evening
  holidays  10:00  a greeting instead of that day's rubric («greet»), only in Viber and Facebook

What goes out on which day is written down for two years in calendar.json (4.01.2027 – 31.12.2028, 104 whole weeks): the site shows the same text
on the same day. After that the two years start again by themselves. New texts go to the END of a list in rubrics.json, then
  python scripts/rubric.py      fills the empty days, and drops nothing that is planned already.
Viber and Facebook get the text with a picture (picture()), Telegram the text alone.

Never while there is an accident (bot.AB_NOW), with /auto off, on the 1st of a month (the month in numbers) or on a day of memory.
A post that found no quiet minute till 18:00 stays on the site only.
Nothing about the war here (the owner, 02.01.2027: «Не надо, чтобы про войну было»), test_no_war.py watches it.
Facts are checked: every city text in rubrics.json has its source («s»); do not add one without a source.
«m» of a text is its season: w s u a — winter, spring, summer, autumn; o — only on the site, there from the start, never in the calendar (02.01.2027); p, x, n, m — before Easter, before Christmas, New Year, before Mother's Day.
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
CALENDAR = pathlib.Path(__file__).parent / "calendar.json"
START, DAYS2 = datetime.date(2027, 1, 4), 728          # Monday; 104 weeks
PLAN = {1: "city", 2: "safe", 3: "home", 4: "riddle", 5: "family"}
NAMES = {"city": "🏛 Херсон, який ми любимо", "word": "📖 Слово тижня", "safe": "🛟 Бережіть себе", "home": "🏠 Дім і гаманець",
         "riddle": "🧩 П’ятнична загадка", "family": "🎲 Вихідні разом, без екранів", "greet": "🎉 Вітання (Viber, Facebook)"}
MEMORY = {(1, 27), (1, 29), (2, 20), (2, 24), (4, 26), (5, 8), (5, 18), (6, 6), (6, 22), (8, 29), (9, 29)}      # and memory_day(): no riddles, no games
FROM, TILL = 12, 18
GREETING = {(1, 1), (12, 25), (12, 31)}        # these days have a post of their own
SHARE = "📤 Сподобалося? Перешліть рідним і сусідам."

FIXED = {(1, 22): "День Соборності України", (3, 8): "Міжнародний жіночий день", (5, 9): "День Європи", (6, 1): "День захисту дітей", (6, 18): "день народження Херсона (1778)", (6, 28): "День Конституції України",
         (7, 15): "День Української Державності", (8, 23): "День Державного Прапора", (8, 24): "День Незалежності України",
         (9, 1): "День знань", (12, 6): "День святого Миколая"}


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


def nth(year, month, weekday, n):
    d = datetime.date(year, month, 1)
    return d + datetime.timedelta(days=(weekday - d.weekday()) % 7 + 7 * (n - 1))


def memory_day(d):
    """Days of mourning: also the third Sunday of May (repressions) and the fourth Saturday of November (Holodomor)."""
    return (d.month, d.day) in MEMORY or d == nth(d.year, 5, 6, 3) or d == nth(d.year, 11, 5, 4)


def greeting(d):
    """The greeting of the day («greet» in rubrics.json) or None. bot.HOLIDAYS has its own text for some days: it goes first."""
    if memory_day(d):
        return None
    for x in DATA["greet"]:
        rule = x["r"]
        if rule.startswith("easter"):
            day = easter(d.year) + datetime.timedelta(days=int(rule[6:]))
        elif rule[:3] in ("sun", "thu"):
            day = nth(d.year, int(rule[5:]), {"thu": 3, "sun": 6}[rule[:3]], int(rule[3]))
        else:
            day = datetime.date(d.year, int(rule[:2]), int(rule[3:]))
        if day == d:
            return x
    return None


def fits(x, d):
    """Is this text for this day of the year?"""
    m, e, mum = x.get("m"), (easter(d.year) - d).days, (nth(d.year, 5, 6, 2) - d).days
    return {None: True, "o": False, "w": d.month in (12, 1, 2), "s": d.month in (3, 4, 5), "u": d.month in (6, 7, 8), "a": d.month in (9, 10, 11),
            "p": 0 <= e <= 25, "m": 0 <= mum <= 16, "x": d.month == 12 and d.day <= 24, "n": (d.month, d.day) >= (12, 26) or (d.month == 1 and d.day <= 20)}[m]


def make_calendar(old=None):
    """{day: "kind:number"} for START … +728 days. A text is used once in the two years; when a kind runs out, the oldest comes again."""
    cal = dict(old or {})
    used = {}
    for iso, v in cal.items():
        used.setdefault(v, []).append(iso)
    for n in range(DAYS2):
        d = START + datetime.timedelta(days=n)
        iso, kind = d.isoformat(), PLAN.get(d.weekday())
        if not kind or iso in cal or d.day == 1 or (d.month, d.day) in GREETING or memory_day(d) or greeting(d):
            continue
        if kind == "city" and (n // 7) % 2:
            kind = "word"
        xs = [(i, x) for i, x in enumerate(DATA[kind]) if fits(x, d)]
        year2 = lambda x, i: x.get("m") and i % 2 != (n >= 364)                   # texts of one season: half this year, half the next  # noqa: E731
        rank = lambda i, x: (len(used.get(f"{kind}:{i}", [])), max(used.get(f"{kind}:{i}", [""])), bool(year2(x, i)),    # noqa: E731
                             not x.get("m") if (n // 7) % 3 else bool(x.get("m")), i)
        i = min(xs, key=lambda ix: rank(*ix))[0]
        cal[iso] = f"{kind}:{i}"
        used.setdefault(cal[iso], []).append(iso)
    return dict(sorted(cal.items()))


CAL = json.loads(CALENDAR.read_text(encoding="utf-8")) if CALENDAR.exists() else {}


def item(d):
    """(kind, number, text) planned for the day, or None. After the two years the same day of the week and season 104 weeks earlier."""
    if d < START or memory_day(d) or (d.month, d.day) in GREETING or d.day == 1 or greeting(d):
        return None
    src = START + datetime.timedelta(days=(d - START).days % DAYS2)
    v = CAL.get(src.isoformat())
    if v and not fits(DATA[v.split(":")[0]][int(v.split(":")[1])], d):      # after two years: Easter is on another day
        v = None
    if not v:                                              # … or that day was a holiday two years ago
        kind = PLAN.get(d.weekday())
        if not kind:
            return None
        ok = [i for i, x in enumerate(DATA[kind]) if not x.get("m")]
        v = f"{kind}:{ok[(d - START).days // 7 % len(ok)]}"
    kind, i = v.split(":")
    return kind, int(i), DATA[kind][int(i)]


def text(kind, i, x=None):
    """The post: Telegram HTML. The riddle's answer is a spoiler; viber.plain turns it into a link to the page."""
    x = x or DATA[kind][i % len(DATA[kind])]
    t, b = x.get("t", ""), x["b"]
    if kind == "city":
        return f"🏛 <b>Херсон, який ми любимо</b>\n\n<b>{t}</b>\n{b}\n\n{SHARE}\n📖 Усі історії про місто: {PAGE}"
    if kind == "word":
        return f"📖 <b>Слово тижня: {t[:1].lower() + t[1:]}</b>\n\n{b}"
    if kind == "safe":
        return f"🛟 <b>Бережіть себе</b>\n\n<b>{t}</b>\n{b}\n\n📤 Перешліть тому, про кого зараз подумали."
    if kind == "home":
        return f"🏠 <b>Дім і гаманець</b>\n\n<b>{t}</b>\n{b}" + ("", "\n\n📤 Перешліть батькам, бабусям і дідусям — їм це може знадобитися.")[i % 2]
    if kind == "riddle":
        return f"🧩 <b>П’ятнична загадка</b>\n\n{b}\n\nВідповідь: <tg-spoiler>{x['a']}</tg-spoiler>\n\n📤 Загадайте її дітям або друзям."
    if kind == "greet":
        return f"💛 <b>{t}</b>\n\n{b}"
    return f"🎲 <b>Вихідні разом, без екранів</b>\n\n<b>{t}</b>\n{b}\n\n📖 Ще ідеї: {PAGE}"


BOX = {"city": "#cfe4ff", "word": "#e4dcff", "safe": "#ffe2c4", "home": "#d3f0dc", "riddle": "#ffdcec", "family": "#fff0b3", "greet": "#ffd23f"}
TOP = {"city": "Херсон, який ми любимо", "word": "Слово тижня", "safe": "Бережіть себе", "home": "Дім і гаманець", "riddle": "П’ятнична загадка",
       "family": "Вихідні разом", "greet": "Світло Херсон"}


def picture(kind, x, h=1080):
    """The card for Facebook (square) and Viber (tall, h = sunday.viber_h()): the title in a coloured box, the words under it. A riddle never shows its answer."""
    import card
    import sunday
    img, d = sunday._base(TOP[kind], h)
    tall = h > 1080
    title, body = x.get("t") or "Відгадаєте?", x["b"]
    f, ls, s = sunday._fit(d, title, 860, 3 if tall else 2, 104 if tall else 92, 44)
    box = round(s * 1.2 * len(ls)) + 90
    d.rounded_rectangle((60, 170, 1020, 170 + box), 36, fill=BOX[kind])
    y = 170 + box / 2 - s * 1.2 * (len(ls) - 1) / 2
    for line in ls:
        d.text((540, y), line, font=f, fill=card.INK, anchor="mm")
        y += s * 1.2
    top, room = 170 + box, h - 100 - (170 + box) - 60
    size = (88 if tall else 72) if len(body) < 110 else 76 if tall else 60
    while True:
        f = card._font(size, kind == "riddle")
        ls = sunday._wrap(d, body, f, 940)
        if len(ls) * size * 1.36 <= room or size <= 28:
            break
        size -= 2
    y = top + 30 + (room - len(ls) * size * 1.36) / 2 + size * .68
    for line in ls:
        d.text((540, y), line, font=f, fill=card.INK, anchor="mm")
        y += size * 1.36
    return sunday._png(img)


def mirror(st, kind, x, t, now):
    """Viber and Facebook: the picture with the text under it; if another picture is on its way or this one fails — the text alone."""
    import bot
    import sunday
    import viber
    try:
        if not st.get("vb_pic") and bot.vb_pic_queue(st, picture(kind, x, sunday.viber_h()), viber.plain(t), now.date(), now, prefix="rub-" + kind,
                                                     fb_png=picture(kind, x)):
            return
    except Exception as e:  # noqa: BLE001
        print("bot: rubric picture failed", type(e).__name__)
        st.pop("vb_pic", None)
    bot.vb(t, st)


def city_rubric(st, now=None):
    """Called every couple of minutes from the main loop; posts at most once a day."""
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    if not ON or st.get("auto_off") or not bot.channel_name() or bot.AB_NOW.get("why"):
        return
    day, w = now.date(), st.setdefault("rub", {})
    if w.get("d") == day.isoformat():
        return
    g = greeting(day) if day >= START and day.isoformat() not in bot.HOLIDAYS else None
    if g:
        if 10 <= now.hour < TILL:
            w["d"] = day.isoformat()
            mirror(st, "greet", g, text("greet", 0, g), now)
        return
    if day.weekday() == 0 and not (day.day == 1 or (day.month, day.day) in GREETING):
        t = dates_text(day) if 10 <= now.hour < TILL else ""
        if t:
            w["d"] = day.isoformat()
            bot.to_channel(t, silent=True)
            keep(st)
        return
    it = item(day)
    if not it or not FROM <= now.hour < TILL:
        return
    w["d"] = day.isoformat()                    # first: a failure must not repeat the post every two minutes
    kind, i, x = it
    t = text(kind, i)
    if kind == "riddle":
        import sunday
        t += sunday.weekend_text()              # "" when there is no forecast
    bot.to_channel(t, silent=True, mirror=False)
    keep(st)
    mirror(st, kind, x, t, now)


def keep(st):
    import bot
    st["posts"] = (st.get("posts", []) + bot.POSTS)[-20:]
    bot.POSTS.clear()


if __name__ == "__main__":
    CALENDAR.write_text(json.dumps(make_calendar(CAL), ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
