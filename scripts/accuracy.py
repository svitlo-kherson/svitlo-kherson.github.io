"""«🎯 Чи збігається графік зі словами сусідів» (01.01.2027): every week, to the owner only — where the schedule and the announcements
of ХМВА said one thing and the neighbours another, and why.

note() runs with the bot's jobs: each new «є / немає» is put next to what the site and the bot were saying about that підчерга at that
minute. An hour later the hour is closed: 3+ people, two thirds of them of one mind — one check, kept as numbers only. Who wrote it is
needed only until then (st["cmp"] is encrypted, bot.PRIVATE). The report: Sunday from 20:00, after «Як ми ростемо»."""
import collections
import datetime
import html

MIN, SHARE = 3, 2 / 3        # so many people in the hour, and this part of them must agree
SKIP_IN, SKIP_OUT = 15, 20   # minutes after the beginning and after the end of an outage that are never a mistake (as in fact_track)
SKIP_BEFORE = 10             # …and before its beginning
CLOSE = 45 * 60              # the hour is closed this long after its end: ХМВА may still announce what has begun
KEEP = 8 * 86400

WHOLE_CITY = 3               # so many черги dark against our words in one hour: a big accident, not a mistake of the schedule
ROWS = 6                     # lines in one part of the report

# what the site says while the state lasts: no light / light / «точно невідомо»
SAYS = {"ann": "off", "sched": "off", "on": "on", "early": "on", "late": "on", "after": "on", "maybe": "?", "wait": "?"}


def state(st, sub, t):
    """(kind, the outage it is about) at the moment t, None for the minutes when light is only being switched."""
    import bot
    now = datetime.datetime.fromtimestamp(t, bot.KYIV)
    nm = now.hour * 60 + now.minute
    k = bot.sched_now(sub, now)
    if k[0] in ("ann", "sched"):
        if (nm - bot._mins(k[1])) % 1440 < SKIP_IN:
            return None
        return "wait" if k[0] == "sched" and bot.ann_wait(now) else k[0], f"{k[1]}–{k[2]}"
    if bot.ended_recently(sub, now, SKIP_OUT):
        return None
    why, at, _ = bot.why_dark(sub, now, st)
    if why == "early" and (bot._mins(at) - nm) % 1440 <= SKIP_BEFORE:
        return None
    return (why, at) if why in SAYS else (k[0], f"{k[1]}–{k[2]}" if k[0] == "maybe" else "")          # «official» is no state of the schedule: note() marks the hour itself


def covered(sub, t, now):
    """Was the moment t inside an outage ХМВА has announced by now?"""
    import bot
    k = bot.sched_now(sub, datetime.datetime.fromtimestamp(t, bot.KYIV))
    return k[0] == "ann" or any(a <= t < b for a, b in bot.windows_over(sub, now))


def note(st, now=None):
    """Called every two minutes."""
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    ts = now.timestamp()
    c = st.setdefault("cmp", {})
    c.setdefault("from", int(ts))
    for src, rows in (("b", st.get("reports") or []), ("w", bot.web_rows(st))):        # the taps of the site come later than their time
        seen = c.get(src, c["from"])
        for r in sorted(rows, key=lambda x: x["t"]):
            if r["t"] <= seen:
                continue
            c[src] = max(c.get(src, 0), r["t"])
            s = state(st, r["s"], r["t"])
            if s:
                h = int(r["t"]) // 3600 * 3600
                p = c.setdefault("p", {}).setdefault(f"{h}|{r['s']}|{SAYS[s[0]]}", {})
                p[r["u"]] = [int(bool(r["off"])), int(r["t"]), *s]          # the last word of the person in this hour
    if bot.AB_NOW.get("why") == "official":
        c["a"] = sorted({x for x in c.get("a") or [] if x > ts - KEEP} | {int(ts) // 3600 * 3600})
    for key in [k for k in c.get("p") or {} if int(k.split("|")[0]) + 3600 + CLOSE <= ts]:
        h, sub, says = key.split("|")
        p = list(c["p"].pop(key).values())
        off = sum(x[0] for x in p)
        on = len(p) - off
        if len(p) < MIN:
            continue
        kind, win = collections.Counter((x[2], x[3]) for x in p if x[0] == (off > on)).most_common(1)[0][0]
        if off > on and says != "off" and covered(sub, sum(x[1] for x in p) // len(p), ts):
            kind = "told"                                                 # ХМВА announced it after it had begun
        c.setdefault("c", []).append([int(h), sub, kind, win, off, on])
    c["c"] = [x for x in c.get("c") or [] if x[0] > ts - KEEP]


def verdict(off, on):
    return "off" if off >= SHARE * (off + on) else "on" if on >= SHARE * (off + on) else ""


def gather(c, since):
    """Everything the report says: {"ok": outages confirmed, "acc": hours of big accidents, "dark"/"light": mistakes, "unk": [dark, light]}.
    A mistake is [подчерга, first hour, last hour, people at most, kind, outage]: hours in a row are one mistake."""
    import bot
    cases = sorted(x for x in c.get("c") or [] if x[0] >= since)
    against = {}
    for h, sub, kind, _, off, on in cases:
        if kind in ("on", "after") and verdict(off, on) == "off":
            against.setdefault(h, set()).add(sub.split(".")[0])
    acc = {h for h in c.get("a") or [] if h >= since} | {h for h, q in against.items() if len(q) >= WHOLE_CITY}
    good, out, unk, last = set(), {"dark": [], "light": []}, {"off": set(), "on": set()}, {}
    for h, sub, kind, win, off, on in cases:
        v, says = verdict(off, on), SAYS.get(kind, "on")                  # «told»: the site said «є» until the announcement came
        if h in acc or not v:
            continue
        day = datetime.datetime.fromtimestamp(h, bot.KYIV).date()
        if says == "?":
            unk[v].add((day, sub, win))
        elif says == v:
            if v == "off":
                good.add((day, sub, win))
            last.pop(sub, None)
        else:
            k = "dark" if v == "off" else "light"
            e = last.get(sub)
            if e and e[0] == k and h - e[1][2] <= 2 * 3600 and (k == "dark" or e[1][5] == win):
                e[1][2], e[1][3] = h, max(e[1][3], off)
            else:
                e = (k, [sub, h, h, max(off, on), kind, win])
                out[k].append(e[1])
                last[sub] = e
    return {"n": len(cases), "ok": len(good), "acc": sorted(acc), "unk": [len(unk["off"]), len(unk["on"])], **out}


def _people(n):
    return f"{n} " + ("людина" if n % 10 == 1 and n % 100 != 11 else "людини" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "людей")


def report(st, now=None):
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    at = lambda t: datetime.datetime.fromtimestamp(t, bot.KYIV)  # noqa: E731
    c = st.get("cmp") or {}
    since = max(int(now.timestamp()) - 7 * 86400, c.get("from", int(now.timestamp())))
    g = gather(c, since)
    text = ("🎯 <b>Чи збігався графік зі словами сусідів</b>\n"
            f"<i>{at(since):%d.%m}–{now:%d.%m}. Рахуємо лише години, коли про підчергу писали щонайменше троє.</i>")
    if not g["n"]:
        return text + "\n\nЗамало відповідей, порівнювати нема чого."
    groups = [("🔌 <b>Сайт казав «є», а світла не було</b>", [x for x in g["dark"] if x[4] == "on"]),
              ("⏳ <b>Мали дати світло, а не дали</b>", [x for x in g["dark"] if x[4] in ("late", "after")]),
              ("⏰ <b>Вимкнули раніше, ніж мали</b>", [x for x in g["dark"] if x[4] == "early"]),
              ("📢 <b>ХМВА оголосила вже після вимкнення</b>", [x for x in g["dark"] if x[4] == "told"]),
              ("💡 <b>Сайт казав «немає», а світло було</b>", g["light"])]
    text += f"\n\n✅ Відключень, які сусіди підтвердили: <b>{g['ok']}</b>\n❌ Розбіжностей: <b>{len(g['dark']) + len(g['light'])}</b>"
    for head, rows in groups:
        if not rows:
            continue
        text += f"\n\n{head}: {len(rows)}"
        for sub, a, b, n, kind, win in sorted(sorted(rows, key=lambda x: -x[3])[:ROWS], key=lambda x: x[1]):
            plan = {"late": f", мали дати о {win}", "after": f", мали дати о {win}", "early": f", мали вимкнути о {win}"}.get(
                kind, f", мало не бути {win.replace('–00:00', '–24:00')}" if kind in ("ann", "sched") else "")
            text += f"\n• {at(a):%d.%m} <b>{sub}</b>, {at(a):%H}–{(at(b).hour + 1):02d} год{html.escape(plan)} ({_people(n)})"
        text += f"\n…і ще {len(rows) - ROWS}" if len(rows) > ROWS else ""
    if any(g["unk"]):
        text += ("\n\n❔ <b>Сайт казав «точно невідомо»</b> (є в графіку, ХМВА не оголосила): "
                 f"світла не було — {g['unk'][0]}, світло було — {g['unk'][1]}")
    if g["acc"]:
        days = {}
        for h in g["acc"]:
            days.setdefault(f"{at(h):%d.%m}", []).append(h)
        text += "\n\n⚡ <b>Великі аварії</b>, не рахували: " + ", ".join(f"{d} ({len(v)} год)" for d, v in days.items())
    bad = {(f"{at(h):%d.%m}") for h in g["acc"]}
    done = [x for x in (st.get("fx") or {}).get("done", []) if at(since).date().isoformat() <= x[0] and f"{x[0][8:]}.{x[0][5:7]}" not in bad]
    if len(done) >= 5:
        late = [x[3] for x in done if x[2] == "late"]
        mins = [m for m in late if m]
        text += (f"\n\n⏱ <b>Світло після відключення</b>: вчасно або раніше {len(done) - len(late)} з {len(done)}" +
                 (f", із запізненням {len(late)}" + (f", зазвичай на {sorted(mins)[len(mins) // 2]} хв" if mins else "") if late else ""))
    days = {}
    for sub, a, *_ in [x for x in g["dark"] if x[4] == "on"] + g["light"]:        # a late or an early switch is not another schedule
        days.setdefault(sub, set()).add(at(a).date())
    often = sorted(((len(d), s) for s, d in days.items() if len(d) >= 3), reverse=True)
    if often:
        text += "\n\n👉 <b>Варто перевірити графік</b>: " + ", ".join(f"{s} розходиться {n} {'дні' if n < 5 else 'днів'} з 7" for n, s in often) + ". Можливо, там вимикають за іншим графіком."
    else:
        text += "\n\n👉 Жодна підчерга не розходиться з графіком постійно."
    return text + "\n\n<i>Люди частіше пишуть, коли світла немає, тож це не відсоток точності, а список місць, де ми помилилися.</i>"


def weekly(st, now=None):
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    w, c = now.strftime("%G-W%V"), st.setdefault("cmp", {})
    if now.weekday() != 6 or now.hour < 20 or c.get("sent") == w or not bot.admins():
        return
    text = report(st, now)
    c["sent"] = w
    for a in bot.admins():
        try:
            bot.api("sendMessage", chat_id=a, text=text, disable_notification=True)
        except Exception as e:  # noqa: BLE001
            print("bot: accuracy report failed", str(e)[:80])
