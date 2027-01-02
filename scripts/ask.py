"""The weekly support post in Viber and Facebook: one picture, a few words and the link to the jar (the owner, 02.01.2027: «каждую неделю на много
лет вперёд», «чтобы работало без Клода»). Wednesday 18–20. If that day does not suit (an accident, a day of mourning, a greeting), the same post
goes out on Thursday, Friday or Saturday; no suitable day — no post that week. Sunday has its own words (bot.sunday_ask), Telegram too.

The pictures are ready in img/ask (drawn by ask_pics.js), the words are below: no dates, prices or news, so they do not grow old. The turn is
counted from the calendar, nothing has to be refilled: every sixth week a text of the season, in between eight common ones in turn.
Stop: ON = False, or /plan → «Пропустити» for one week, /stop for everything."""
import datetime

ON = True
START = datetime.date(2027, 1, 4)          # the week of 1 January had its own post (bot.support_post)
FROM, TILL = 18, 20
DAYS = (2, 3, 4, 5)
PIC = "img/ask/"

COMMON = [
    ("susid", "👋 Цей сайт робить ваш сусід, один Херсонець.\n\nУ вільний час, безкоштовно для всіх. Щодня сайт перевіряє графік і оголошення, щоб вам не шукати їх самим."),
    ("kava", "☕ Пригостіть сайт кавою!\n\nЯкщо цього тижня графік вам знадобився, подякуйте чашкою кави. Маленькою теж чудово."),
    ("chas", "⏰ Скільки часу вам зекономив графік?\n\nНе треба шукати по каналах і перепитувати в чатах: відкрили й побачили свої години. Якщо це зручно, підтримайте сайт."),
    ("krashche", "🔧 Допоможіть сайту ставати кращим.\n\nЙого робить один Херсонець у вільний час. Ваша підтримка дає змогу приділяти сайту більше часу."),
    ("razom", "🤝 Сайт тримається на вас.\n\nДякуємо кожному, хто вже підтримав, і кожному, хто підказує сусідам про світло. Хочете долучитися? Сума будь-яка."),
    ("ridni", "🏠 Рідні далеко, а їхній графік поруч.\n\nВідкрийте сайт, впишіть адресу батьків чи друзів, і видно, коли в них не буде світла. Якщо це вам допомагає, підтримайте сайт."),
    ("ranok", "🌅 Щоранку графік уже чекає на вас.\n\nПоки ви п’єте каву, сайт уже перевірив, що зі світлом сьогодні. Можна подякувати, скільки не шкода."),
    ("dribka", "🪙 Навіть 20 ₴ мають значення.\n\nОдин переказ маленький, а разом це справжня підтримка. Хай сайт і далі працює для всього міста."),
]
SEASON = {
    "zyma": "🧣 Тепла й світла вашій оселі!\n\nЦієї зими ми поруч: графік за вашою адресою завжди під рукою. Якщо він вам допомагає, підтримайте сайт.",
    "vesna": "🌷 Дні довшають, і на душі світліше.\n\nДякуємо, що ви з нами. Якщо сайт став вам у пригоді, подякуйте йому, скільки не шкода.",
    "lito": "🍉 Літо смачніше зі світлом!\n\nІ з холодильником, який працює. Знаєте свої години наперед? Тоді підтримайте сайт, який їх підказує.",
    "osin": "☂️ Осінь надворі, графік поруч.\n\nЩоб темрява не заставала зненацька, гляньте свої години заздалегідь. А якщо сайт допомагає, підтримайте його.",
}
END = "\n\n💛 Підтримати: {jar}\nКартка будь-якого банку, сума будь-яка.\n\nНемає змоги? Надішліть цей допис сусідові, це теж допомога."


def season(d):
    return ("zyma", "vesna", "lito", "osin")[d.month % 12 // 3]


def choose(d):
    """(picture, text) of the week of day d."""
    import bot
    n = (d - datetime.timedelta(days=d.weekday())).toordinal() // 7          # not the ISO number: it starts again every year
    if n % 6 == 5:
        name = season(d)
        text = SEASON[name]
    else:
        name, text = COMMON[(n - n // 6) % len(COMMON)]
    return name, text + END.format(jar=bot.JAR)


def suits(d):
    """Not on a day of mourning, a holiday or a day whose own post already asks."""
    import bot
    import rubric
    return d >= START and not (rubric.memory_day(d) or rubric.greeting(d) or d.isoformat() in bot.HOLIDAYS or (d.month, d.day) in rubric.GREETING)


def week(d):
    return d.strftime("%G-W%V")


def done(st, d):
    return st.get("ask_w") == week(d)


def day_of_week(d, now):
    """The day on which the post of d's week is expected (for /plan), None if there is none left."""
    mon = d - datetime.timedelta(days=d.weekday())
    for i in DAYS:
        x = mon + datetime.timedelta(days=i)
        if x < now.date() or x == now.date() and now.hour >= TILL:
            continue
        if suits(x):
            return x
    return None


def _dark(st, now):
    """Neighbours write that there is no light, not by the schedule: no money is asked then."""
    import bot
    try:
        return any(bot.sched_now(x, now)[0] in ("on", "maybe") and len(bot.off_since(st, x, now)) >= bot.ACC_MIN for x in bot.subs())
    except Exception as e:  # noqa: BLE001
        print("ask: reports not read", type(e).__name__)
        return False


def run(st, now=None, post=None):
    """Called every two minutes."""
    import bot
    import viber
    now = now or datetime.datetime.now(bot.KYIV)
    d = now.date()
    if not ON or d.weekday() not in DAYS or not FROM <= now.hour < TILL or done(st, d):
        return
    if f"{d.isoformat()}|ask.run" in (st.get("skip") or []):        # «Пропустити» in /plan: this week, not «tomorrow instead»
        st["ask_w"] = week(d)
        return
    if st.get("auto_off") or not suits(d) or st.get("vb_pic") or bot.ab_line() or _dark(st, now):
        return
    st["ask_w"] = week(d)                          # before sending: a failure must not repeat the post
    name, text = choose(d)
    u = bot.RAW + PIC + name
    if not (post or viber.post_picture)(st, u + ".jpeg", text, thumb=u + "-mini.jpeg", fb_url=u + "-fb.jpeg") and not post:
        bot.vb(text, st, mirror_fb=False)          # Facebook was tried by post_picture itself
