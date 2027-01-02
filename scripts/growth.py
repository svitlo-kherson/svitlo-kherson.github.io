#!/usr/bin/env python3
"""«📈 Як ми ростемо» (30.12.2026, chosen by the owner): Sunday from 20:00, right after «Тиждень у цифрах», to the owner only.
How many people there are now and how many came in a week, which channel posts were read most, what people press on the site and in the bot.
Numbers only. Each source that does not answer is left out and named at the end.

  python scripts/growth.py     print the report (GitHub Actions, «📊 Статистика сайту»); sends nothing

/rist (02.01.2027, asked for by the owner): the visitors of the site day by day, at any moment — visitors()."""
import datetime
import html
import os
import re
import urllib.parse
import urllib.request

# last Sunday's numbers (27.12.2026, from bot.json of that evening): without them the first report would have nothing to compare with
SEED = {"channel": 108, "chat": 449, "sb": 671}
PEOPLE = [("channel", "📣 Канал"), ("chat", "💬 Чат сусідів"), ("sb", "🔔 Сповіщення в боті"), ("ct", "🏙️ Обрали теми міста"), ("vb", "📳 Viber-канал")]
# site events that tell nothing about what people want (the page's own work, failures, closed hints) or hold what a person typed
NOISE = re.compile(r"^(?:miss|fix|rep|q|day)/|стерли|close|аварійна-смуга|не-зараз|точність|нагору|не-вдалося|не-дозволили|вибрати-зі-списку|"
                   r"не-знайшли|запам-ятали|карта-поруч|лише-вулиця|показали-qr|для-під-їзду|розкладку")
NAMES = [(r"пошук-знайшли-адресу|пошук-черга|пошук-місто", "🔎 знайшли свій графік"), (r"gps", "📍 шукали за GPS"), (r"донат-v", "❤️ підтримка"),
         (r"fab-chat|чат-сусідів", "💬 відкрили чат"), (r"поділи", "📤 поділилися"), (r"калькулятор", "🧮 калькулятор"), (r"viber", "📳 Viber-канал"),
         (r"fb-", "📘 Facebook"), (r"посилка", "📦 посилка"), (r"бот", "🤖 перейшли в бот")]
REFS = [(r"google", "Google"), (r"telegram|exteragram|ayugram|nicegram|nagram", "Telegram"), (r"facebook", "Facebook"), (r"instagram", "Instagram"),
        (r"viber", "Viber"), (r"chatgpt|openai", "ChatGPT"), (r"bing", "Bing")]


def diff(now, was):
    return "" if was is None else f" ({now - was:+d})" if now != was else " (без змін)"


def audience(st):
    import bot
    import viber
    mem = st.get("members") or {}
    ct = st.get("ct") or {}
    cur = {"channel": mem.get("channel"), "chat": mem.get("chat"), "sb": len(st.get("sb") or {}), "ct": len(ct), "vb": viber.subscribers()}
    return {k: v for k, v in cur.items() if v}, {k: sum(k in e.get("t", []) for e in ct.values()) for k in bot.citymenu.TOPICS}


def channel_posts(name, now, fetch=None):
    """[(views, first words, link, hours old)] of the channel's posts of the last 7 days, from its public page."""
    def get(before):
        req = urllib.request.Request(f"https://t.me/s/{name}" + (f"?before={before}" if before else ""), headers={"User-Agent": "Mozilla/5.0 (svitlo-kherson)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    out, before = {}, None
    for _ in range(6):
        ids, old = [], False
        for b in re.split(r'(?=<div class="tgme_widget_message_wrap)', (fetch or get)(before))[1:]:
            i, d = re.search(r'data-post="[^"/]+/(\d+)"', b), re.search(r'<time[^>]+datetime="([^"]+)"', b)
            if not i or not d:
                continue
            ids.append(int(i[1]))
            age = (now - datetime.datetime.fromisoformat(d[1])).total_seconds() / 3600
            v = re.search(r'message_views">([\d.]+)([KM]?)', b)
            if age > 7 * 24:
                old = True
            elif v:
                t = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', b, re.S)
                t = " ".join(html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>", " ", t[1]))).split()) if t else "фото"
                t = t if len(t) <= 60 else t[:60].rsplit(" ", 1)[0] + "…"
                out[int(i[1])] = (round(float(v[1]) * {"": 1, "K": 1000, "M": 10 ** 6}[v[2]]), t, f"https://t.me/{name}/{i[1]}", age)
        if old or not ids or min(ids) == before:
            break
        before = min(ids)
    return list(out.values())


def site(now, fetch):
    """The last 7 full days and the 7 before them. fetch(kind, query) → GoatCounter's answer.
    GoatCounter's «total» counts button taps too: visits are total − total_events."""
    day = lambda n: (now.date() - datetime.timedelta(days=n)).isoformat()  # noqa: E731
    q = lambda a, b, **k: urllib.parse.urlencode({"start": day(a), "end": day(b), **k})  # noqa: E731
    visits = []
    for a, b in ((7, 0), (14, 7)):
        t = fetch("stats/total", q(a, b))
        visits.append(t["total"] - t.get("total_events", 0))
    taps, pages, refs = {}, {}, {}
    for h in fetch("stats/hits", q(7, 0, limit=100)).get("hits") or []:
        p, n = str(h.get("path", "")), h.get("count", 0)
        if NOISE.search(p):
            continue
        if h.get("event"):
            k = next((nm for rx, nm in NAMES if re.search(rx, p)), re.sub(r"^(?:event|click)-", "", p).replace("-", " "))
            taps[k] = taps.get(k, 0) + n
        elif p.split("?")[0] not in ("/", "/index.html"):
            k = p.split("?")[0].strip("/")
            pages[k] = pages.get(k, 0) + n
    for x in fetch("stats/toprefs", q(7, 0, limit=30)).get("stats") or []:
        k = next((nm for rx, nm in REFS if re.search(rx, str(x.get("name") or ""), re.I)), None)
        if k:
            refs[k] = refs.get(k, 0) + x.get("count", 0)
    top = lambda d, n: sorted(d.items(), key=lambda x: -x[1])[:n]  # noqa: E731
    return visits, top(taps, 7), top(pages, 5), top(refs, 4)


def report(st, now, fetch=None, page=None):
    """→ (text, the numbers to compare with next Sunday)."""
    import bot
    tok, miss = os.environ.get("GOATCOUNTER_TOKEN", "").strip(), []
    num = lambda n: f"{n:,}".replace(",", " ")  # noqa: E731
    cur, by = audience(st)
    was = (st.get("gr") or {}).get("n") or SEED
    text = "📈 <b>Як ми ростемо</b>\n\n<b>Людей зараз</b> (за тиждень)\n" + "\n".join(f"{lab}: <b>{cur[k]}</b>{diff(cur[k], was.get(k))}" for k, lab in PEOPLE if k in cur)
    if any(by.values()):
        text += "\n   " + " · ".join(f"{bot.citymenu.TOPICS[k][0]} {n}" for k, n in by.items() if n)
    try:
        ps = channel_posts(bot.channel_name(), now, page)
        full = [p[0] for p in ps if p[3] >= 24]                      # a post of today has not been seen by everyone yet
        if ps:
            text += f"\n\n<b>Що читають у каналі</b>\nПостів за тиждень: <b>{len(ps)}</b>" + (f", у середньому <b>{round(sum(full) / len(full))}</b> переглядів" if full else "")
            text += "".join(f'\n{n}. <a href="{u}">{html.escape(t)}</a> — <b>{v}</b>' for n, (v, t, u, _) in enumerate(sorted(ps, reverse=True)[:3], 1))
    except Exception as e:  # noqa: BLE001
        print("growth: channel", type(e).__name__, str(e)[:80])
        miss.append("канал")
    try:
        if not (tok or fetch):
            raise ValueError("no token")
        (v, v0), taps, pages, refs = site(now, fetch or (lambda kind, q: bot.gc_get(q, tok, kind)))
        text += f"\n\n<b>Сайт</b> (7 повних днів)\nВідвідувань: <b>{num(v)}</b>" + (f", тижнем раніше {num(v0)}" if v0 else "")
        for lab, rows in (("Натискають", taps), ("Сторінки", pages), ("Звідки приходять", refs)):
            if rows:
                text += f"\n{lab}: " + " · ".join(f"{html.escape(k)} <b>{num(n)}</b>" for k, n in rows)
    except Exception as e:  # noqa: BLE001
        print("growth: site", type(e).__name__, str(e).replace(tok or "\0", "***")[:80])
        miss.append("сайт")
    c = bot.week_counters(st, now, False)
    rows = [(lab, c.get("ci_" + k, 0)) for k, lab in (("home", "меню"), ("ut", "вода й тепло"), ("tr", "транспорт"), ("jobs", "робота"), ("tel", "телефони"), ("top", "мої теми"))]
    if any(n for _, n in rows):
        text += "\n\n<b>«Місто» в боті</b>, відкривали: " + " · ".join(f"{lab} <b>{n}</b>" for lab, n in rows if n)
        sent = sum(c.get("cs_" + k, 0) for k in bot.citymenu.TOPICS)
        text += f"\nНадіслано за темами: <b>{sent}</b>" if sent else ""
    if bot.masters.live(st) or c.get("ms"):
        text += f"\n\n<b>Майстри</b>: у списку <b>{len(bot.masters.live(st))}</b>, номерів узяли за тиждень <b>{c.get('ms_p', 0)}</b>"
    if c.get("hp"):
        top = sorted(((n, k[3:]) for k, n in c.items() if k.startswith("hp_") and k[3:] in bot.helpme.CASES), reverse=True)[:5]
        text += f"\n\n<b>«Куди звернутися?»</b>, підказали: <b>{c['hp']}</b>" + (". Найчастіше: " + " · ".join(f"{bot.helpme.CASES[k]['b']} {n}" for n, k in top) if top else "")
    if miss:
        text += f"\n\n<i>Цього разу не вдалося прочитати: {', '.join(miss)}.</i>"
    return text, cur


GC_HOME = 134233361                      # GoatCounter's id of the path «/»: never changes, so the incomplete list of paths is not asked (bot.GC_REP)


def by_day(now, fetch, days=30):
    """{date: [people by the hour, Kyiv]} of the main page; GoatCounter counts one person once per visit (8 hours), not every opening.
    A day it says nothing about is a day without people."""
    q = urllib.parse.urlencode({"start": (now.date() - datetime.timedelta(days=days)).isoformat(), "end": (now.date() + datetime.timedelta(days=1)).isoformat(),
                                "limit": 10, "include_paths": GC_HOME})
    h = next((x for x in fetch("stats/hits", q).get("hits") or [] if x.get("path") == "/"), None)
    if not h:
        raise ValueError("no main page in the answer")
    got = {s["day"]: s.get("hourly") or [] for s in h.get("stats") or []}
    return {d: got.get(d.isoformat(), []) for d in (now.date() - datetime.timedelta(days=n) for n in range(days + 1))}


UNIQ_FROM = datetime.date(2027, 1, 3)       # the first full day of the site's own mark «first time today» (index.html, gcDay)


def uniq(now, fetch, days=14):
    """{date: different people}, only the days counted in full and today. The marks are «day/<weekday, 0 = Sunday>/<0-9>»: ten paths a day."""
    first = max(UNIQ_FROM, now.date() - datetime.timedelta(days=days))
    if now.date() < first:
        return {}
    q = urllib.parse.urlencode({"start": first.isoformat(), "end": (now.date() + datetime.timedelta(days=1)).isoformat(), "limit": 100, "path_by_name": "true",
                                "include_paths": ",".join(f"day/{w}/{n}" for w in range(7) for n in range(10))})
    out = {first + datetime.timedelta(days=n): 0 for n in range((now.date() - first).days + 1)}
    for h in fetch("stats/hits", q).get("hits") or []:
        for s in h.get("stats") or []:
            d = datetime.date.fromisoformat(s["day"])
            if d in out and str(h.get("path")).startswith(f"day/{d.isoweekday() % 7}/"):
                out[d] += sum(s.get("hourly") or [])
    return out if any(out.values()) else {}      # nothing at all: the marks did not come, not «nobody»


def visitors(st, now, fetch=None):
    """The answer to /rist: today against yesterday at the same hour, the last 7 days, this week against the one before, people in the channel, chat and bot."""
    import bot
    import rubric
    tok = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
    num = lambda n: f"{n:,}".replace(",", "\u00a0")  # noqa: E731
    pct = lambda a, b: "" if not b else " (стільки ж)" if round(100 * (a - b) / b) == 0 else f" ({100 * (a - b) / b:+.0f}%)"  # noqa: E731
    text = "👥 <b>Відвідувачі сайту</b>"
    try:
        if not (tok or fetch):
            raise ValueError("no token")
        ask = fetch or (lambda kind, q: bot.gc_get(q, tok, kind))
        d, u = by_day(now, ask), {}
        try:
            u = uniq(now, ask)
        except Exception as e:  # noqa: BLE001
            print("growth: different people", type(e).__name__, str(e).replace(tok or "\0", "***")[:80])
        both = lambda x: (f"<b>{num(u[x])}</b> людей, {num(sum(d[x]))} заходів" if x in u else f"<b>{num(sum(d[x]))}</b>" + (" заходів" if u else ""))  # noqa: E731
        day = lambda n: d[now.date() - datetime.timedelta(days=n)]  # noqa: E731
        text += f"\n\nСьогодні до {now:%H:%M}: {both(now.date())}"
        if now.hour:                               # only whole hours can be compared
            a, b = sum(day(0)[:now.hour]), sum(day(1)[:now.hour])
            text += f"\n{'Заходів до' if u else 'До'} {now.hour}:00 сьогодні {num(a)}, учора {num(b)}{pct(a, b)}"
        text += "\n\n<b>Останні 7 днів</b>"
        for n in range(1, 8):
            x = now.date() - datetime.timedelta(days=n)
            text += f"\n{('пн', 'вт', 'ср', 'чт', 'пт', 'сб', 'нд')[x.weekday()]} {x:%d.%m}: {both(x)}"
        w, w0 = (sum(sum(day(n)) for n in r) for r in (range(1, 8), range(8, 15)))
        full = [u.get(now.date() - datetime.timedelta(days=n)) for n in range(1, 15)]
        if None not in full[:7]:
            text += f"\n\nРізних людей за день у середньому: <b>{num(round(sum(full[:7]) / 7))}</b>"
            if None not in full:
                text += f"\nТижнем раніше: {num(round(sum(full[7:]) / 7))}{pct(sum(full[:7]), sum(full[7:]))}"
        text += f"\n\n{'Заходів у' if u else 'У'} середньому за день: <b>{num(round(w / 7))}</b>\nТижнем раніше: {num(round(w0 / 7))}{pct(w, w0)}"
        top = max((x for x in d if x != now.date()), key=lambda x: sum(d[x]))
        text += f"\nНайкращий день за місяць: {top.day} {rubric.MONTHS[top.month - 1]}, {num(sum(d[top]))}"
        note = ("\n\n<i>Люди — різні за добу, кожен один раз. Заходи — хто повернувся через 8 годин і пізніше, рахується ще раз. Усе про головну сторінку.</i>" if u else
                "\n\n<i>Рахуємо заходи на головну сторінку: хто повернувся через 8 годин і пізніше, рахується ще раз."
                + (" Різних людей за добу видно з 3 січня.</i>" if now.date() <= UNIQ_FROM else " Скільки було різних людей, лічильник зараз не сказав.</i>"))
    except Exception as e:  # noqa: BLE001
        print("growth: visitors", type(e).__name__, str(e).replace(tok or "\0", "***")[:80])
        text += "\n\n⚠️ Лічильник сайту зараз не відповідає. Спробуйте за кілька хвилин: /rist"
        note = ""
    try:
        cur, was = audience(st)[0], (st.get("gr") or {}).get("n") or SEED
        text += "\n\n<b>Підписники</b> (зміна від неділі)\n" + "\n".join(f"{lab}: <b>{num(cur[k])}</b>{diff(cur[k], was.get(k))}" for k, lab in PEOPLE if k in cur)
    except Exception as e:  # noqa: BLE001
        print("growth: audience", type(e).__name__, str(e)[:80])
    return text + note


def weekly(st, now=None):
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    w = now.strftime("%G-W%V")
    if now.weekday() != 6 or now.hour < 20 or (st.get("gr") or {}).get("w") == w or not bot.admins():
        return
    text, cur = report(st, now)
    st["gr"] = {"w": w, "n": cur}
    for a in bot.admins():
        try:
            bot.api("sendMessage", chat_id=a, text=text, disable_notification=True)
        except Exception as e:  # noqa: BLE001
            print("bot: growth report failed", str(e)[:80])


if __name__ == "__main__":
    import json
    import bot as _bot
    _st, _now = json.loads(_bot.STATE.read_text(encoding="utf-8")), datetime.datetime.now(_bot.KYIV)
    print(report(_st, _now)[0])
    print("\n" + visitors(_st, _now))
    _q = urllib.parse.urlencode({"start": _now.date().isoformat(), "end": (_now.date() + datetime.timedelta(days=1)).isoformat(), "limit": 100, "path_by_name": "true",
                                 "include_paths": ",".join(["/"] + [f"day/{_now.isoweekday() % 7}/{n}" for n in range(10)])})
    print("\nсьогодні: шлях → відвідувачів:", {h["path"]: h["count"] for h in _bot.gc_get(_q, os.environ.get("GOATCOUNTER_TOKEN", "").strip()).get("hits") or []})
