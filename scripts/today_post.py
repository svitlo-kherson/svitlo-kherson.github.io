"""«Херсон сьогодні» — the morning post of the Telegram channel (and of the chat topic «Новини»): the city on one phone screen.

Light (only what ХМВА announced), water, transport, weather, one line about Kherson. bot.daily_board posts it after 07:00 and edits it quietly
when something changes, so a line that is not known yet (the routes come about 08:30) appears by itself.
Viber and Facebook keep the longer bot.board_text: they are not edited and have no bot to ask for one's own hours.
Official sources only; sentences about strikes are never repeated (news.DANGER). The owner saw the sample and said yes on 30.12.2026.
"""
import datetime
import html
import re

ON = True             # False → the old long post (bot.board_text) in Telegram too
DAYS = ["понеділок", "вівторок", "середа", "четвер", "п’ятниця", "субота", "неділя"]
CITY = {"power": ("💡", "Світло, новина"), "water": ("💧", "Вода"), "heat": ("🌡", "Тепло"), "gas": ("🔥", "Газ")}


def _min(hm):
    return int(hm[:2]) * 60 + int(hm[3:5])


def _and(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " і " + xs[-1]


def who(ids, all_subs):
    """«черги 3 і 6», «підчерги 2.2 і 5.1», «черга 5, підчерга 2.2»: a whole черга is named as one."""
    ids, whole, rest = set(ids), [], []
    for q in sorted({s.split(".")[0] for s in ids}):
        mine = sorted(s for s in ids if s.split(".")[0] == q)
        full = [s for s in all_subs if s.split(".")[0] == q]
        if full and set(full) <= ids:
            whole.append(q)
        else:
            rest += mine
    return ", ".join(([("черга " if len(whole) == 1 else "черги ") + _and(whole)] if whole else []) +
                     ([("підчерга " if len(rest) == 1 else "підчерги ") + _and(rest)] if rest else []))


def outages(posts, all_subs, nowm=None):
    """Lines of the announced outages. nowm — minutes since midnight: what is over is left out, what goes on now is «до 09:00»."""
    off, gone = {}, {}
    for p in posts:
        for it in p.get("items") or []:
            if it.get("subs") and it.get("from") and it.get("to"):
                (gone if p.get("cancel") else off).setdefault((it["from"], it["to"]), set()).update(it["subs"])
    rows = []
    for (a, b), ids in off.items():
        ids = ids - gone.get((a, b), set())
        end = _min(b) + (1440 if _min(b) <= _min(a) else 0)
        if not ids or nowm is not None and end <= nowm:
            continue
        b_ = "24:00" if b == "00:00" else b
        now_ = nowm is not None and _min(a) <= nowm
        rows.append((_min(a), f"🔌 {who(ids, all_subs)} — " + (f"до {b_}" if now_ else f"з {a} до {b_}")))
    for (a, b), ids in gone.items():
        end = _min(b) + (1440 if _min(b) <= _min(a) else 0)
        if nowm is None or end > nowm:
            rows.append((_min(a), f"✅ {who(ids, all_subs)} — скасовано ({a}–{'24:00' if b == '00:00' else b})"))
    return [t for _, t in sorted(rows)]


def light(nj, now, all_subs):
    head = "💡 <b>Світло.</b> "
    see = "Години для своєї адреси дивіться за кнопкою «Мій графік»."
    today = nj.get("date") == now.date().isoformat()
    rows = outages(nj.get("posts") or [], all_subs, now.hour * 60 + now.minute) if today else []
    if rows:
        out = [head + "Оголосила ХМВА:"] + rows + ["Решту годин для своєї адреси дивіться за кнопкою «Мій графік»."]
    elif today and any(p.get("items") for p in nj.get("posts") or []):
        out = [head + "Оголошені на зараз відключення вже закінчилися. " + see]
    else:
        out = [head + "Оголошень ХМВА на сьогодні поки немає. " + see]
    tm = outages((nj.get("next") or {}).get("posts") or [], all_subs) if today else []
    return "\n".join(out + (["📆 <b>На завтра:</b>"] + tm if tm else []))


def safe(text, n=150, power=False):
    """The start of an official post without the sentences about strikes; "" when nothing is left."""
    import bot
    import news
    t = " ".join(x.strip() for x in re.split(r"(?<=[.!?…])\s+|\n+", bot._clean(text or "", 2000)) if x.strip() and not news.DANGER.search(x))
    if power:
        import safety
        t = safety.official(t)                  # no damage, no repair terms
    return html.escape(news.cut(t, n)) if t else ""


def power_over(p, nj, now):
    """The same rule as pwOver on the site: ХМВА announced outages after this «перебої» post, and there is no accident bar."""
    import bot
    today = now.date()
    t = (p.get("d") or today.isoformat(), p.get("at") or "")
    over = (((getattr(bot, "CUR_ST", None) or {}).get("ab") or {}).get("nb_end") or ["", ""])      # over by the neighbours' words (bot.NB_END_ON)
    if not bot.AB_NOW and over[1] and t <= (over[1], over[0]):
        return True
    return not bot.AB_NOW and any(not o.get("cancel") and o.get("items") and o.get("at") and o.get("posted", f"{today:%d.%m}") == f"{today:%d.%m}"
                                  and (today.isoformat(), o["at"]) > t for o in nj.get("posts") or [])


def city(nj, now):
    """Water always has a line; light, heat and gas only when there is official news of the last day."""
    out = []
    if nj.get("date") != now.date().isoformat():
        return out
    for kind, (ic, name) in CITY.items():
        ps = sorted((p for p in nj.get("city") or [] if p.get("kind") == kind), key=lambda p: (p.get("d") or "", p.get("at") or ""))
        if kind == "power":
            ps = [p for p in ps if not power_over(p, nj, now)]
        if ps:
            p = ps[-1]
            when = ("учора " if (p.get("d") or "") < now.date().isoformat() else "") + (f"о {p['at']}" if p.get("at") else "")
            t = safe(p.get("text"), power=kind == "power")
            out.append(f"{ic} <b>{name}.</b> ХМВА{', ' + when.strip() if when.strip() else ''}: " +
                       (t or f"<a href=\"{html.escape(p.get('url') or '')}\">є повідомлення</a>"))
        elif kind == "water":
            out.append("💧 <b>Вода.</b> Повідомлень ХМВА про перебої немає.")
    return out


def transport(nj, now):
    today, t = now.date().isoformat(), nj.get("transport") or {}
    parts, since = [], ""
    if t.get("d") == today and (t.get("bus") or t.get("trol")):
        since = t.get("at") or ""
        parts += ["Автобуси: " + ", ".join(t["bus"]) + "."] if t.get("bus") else []
        parts += ["Тролейбуси: " + ", ".join(t["trol"]) + "."] if t.get("trol") else []
        if t.get("note"):
            parts.append("❗ " + html.escape(t["note"]))
    ups = [p for p in nj.get("city") or [] if p.get("kind") == "transport" and p.get("d") == today and (p.get("at") or "") > since]
    if ups:
        p = max(reversed(ups), key=lambda p: p.get("at") or "")
        u = safe(p.get("text"), 140)
        if u:
            parts.append(f"❗ О {p['at']}: {u}")
    if not parts:
        return "🚌 <b>Транспорт.</b> Маршрути з’являться тут, щойно їх оголосить ХМВА." if now.hour < 10 else ""
    return "🚌 <b>Транспорт.</b> " + " ".join(parts)


def weather(line, warn, now):
    """line — bot.weather_line, warn — today's warnings of the forecasters."""
    m = re.search(r"Погода: ([^\n]+)", line or "")
    dark = re.search(r"–(\d\d:\d\d)", (line or "").split("Світловий день", 1)[1]) if "Світловий день" in (line or "") else None
    parts = [m[1].rstrip(" .,") + "."] if m else []
    parts += ["⚠️ " + html.escape(w["text"].rstrip(".")) + "." for w in warn]
    if dark and now.hour * 60 + now.minute < _min(dark[1]):
        parts.append(f"Темніє о {dark[1]}.")
    return "🌤 <b>Погода.</b> " + " ".join(parts) if parts else ""


def about(day):
    """One line about Kherson; on Tuesday the whole story comes at noon (rubric.py), so another one that day would be too much."""
    import rubric
    xs = [x["k"] for x in rubric.DATA["city"] if x.get("k")]
    return "" if day.weekday() == 1 or not xs else f"🏛 <b>Наш Херсон.</b> {xs[day.toordinal() % len(xs)]}"


def text(now, st):
    import bot
    nj, day = bot._news(), now.date()
    warn = [w for w in bot.wx_live(now, nj) if w["day"] == day.isoformat()] if bot.WEATHER_ON else []
    head = f"☀️ <b>Херсон сьогодні — {DAYS[day.weekday()]}, {bot._day(day)}</b>"
    if bot.ab_line():                              # an accident is right under the title
        head += "\n" + bot.ab_line()
    blocks = [head, light(nj, now, bot.subs())] + city(nj, now) + [transport(nj, now), weather(bot.weather_line(st), warn, now), about(day)]
    return "\n\n".join(b for b in blocks if b)
