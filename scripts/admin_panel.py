"""The owner's panel (30.12.2026, seven points approved by the owner). In private, the owner only:
  /admin — one menu with buttons, /cherga — letters without an answer and everything that waits for the owner's decision, /plan — the posts of the coming week with
  «Пропустити», /post 18:00 TEXT — a post at a given time, /stop and /start_all — all posts and mailings except those about the light,
  /rist — the visitors of the site day by day (growth.visitors),
  /note and /site — the announcement on the main page and the hidden sections of the site (sitectl.py),
  /bans — who is blocked or read-only, with «Повернути». In the chat, in reply: /warn — the third within 30 days = 24 hours read-only.
State in bot.json: stop (since when), skip ["2027-01-05|lively.weekly_talk"]; encrypted (bot.PRIVATE): pl — posts by the clock,
bans — {user id: who, till when, why}, warn — {person's code: [when]}."""
import datetime
import html
import re
import time

DAY = 86400
WARN_DAYS, WARN_MAX = 30, 3
LATE = 3600                     # a post by the clock that is later than this (the bot was down) is not posted without asking
AHEAD, POSTS_MAX = 31, 10
NOW = []                        # not empty while a post by the clock goes out: its text is not read as «time + text» again

# Every job that is not about the light: what /stop stops and «Пропустити» in /plan can skip.
CITY = {"weekly_extra", "city_rubric", "sunday_post", "pin_post", "weather_post", "weekly_channel", "market_digest", "newyear_post",
        "xmas_post", "holiday_post", "water_post", "ideas_hello", "new_topics_hello", "meet_hello", "daily_prompt", "chat_question", "weekly_personal",
        "monthly_thanks", "weekly_quiz", "jobs_digest", "remind_donate", "citymenu.daily", "citymenu.hello", "lively.weekly_talk", "lively.invite",
        "city_week.run", "city_week.chat_invite", "columns.run", "finds.run", "ask.run", "ads.run", "masters.invite"}
MENU = [[("📥 Черга", "cherga"), ("🗓 План на тиждень", "plan")], [("🩺 Чи все працює", "stan"), ("📈 Цифри тижня", "stats")],
        [("👥 Відвідувачі сайту по днях", "rist")],
        [("📌 Оголошення на сайті", "note"), ("🙈 Розділи сайту", "site")],
        [("⛔ Заблоковані", "bans"), ("📞 Змінити телефон", "telefon")], [("🔒 Чат", "chat"), ("🤔 Не зрозумів", "miss")], [("🗑 Видалити останній пост", "undo")],
        [("🔗 Посилання", "links"), ("🛠 Усі команди", "help")]]
RUN = {"chat_off": "/chat off", "chat_on": "/chat on"}


def _kb(*rows):
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in r] for r in rows]}


def _say(chat, text, *rows, **k):
    import bot
    return bot.api("sendMessage", chat_id=chat, text=text, **({"reply_markup": _kb(*rows)} if rows else {}), **k)


def _now(now=None):
    import bot
    return now or datetime.datetime.now(bot.KYIV)


# ---------- /stop, /start_all and the skipped posts ----------
def key(f):
    m = f.__module__.split(".")[-1]
    return f.__name__ if m in ("bot", "__main__") else f"{m}.{f.__name__}"


def run(st, f, now=None):
    """One regular job. A stopped or skipped one runs as with /auto off: it posts nothing, but still counts and tidies."""
    k = key(f)
    if k not in CITY or not (st.get("stop") or f"{_now(now).date().isoformat()}|{k}" in (st.get("skip") or [])):
        return f(st)
    if k == "remind_donate":                       # the only one that does not know /auto off
        return None
    was = st.get("auto_off")
    st["auto_off"] = True
    try:
        return f(st)
    finally:
        if was is None:
            st.pop("auto_off", None)
        else:
            st["auto_off"] = was


def stop(st, chat):
    st.setdefault("stop", int(time.time()))
    st.pop("vb_city", None)                        # a city picture waiting for Viber and Facebook
    for k in ("oq", "held"):                       # city news already on the way to people
        for b in st.get(k) or []:
            b["to"] = [x for x in b["to"] if not str(x[0]).startswith("ct:")]
    _say(chat, "⏸ <b>Зупинено:</b> рубрики, погода, вітання, розсилки про місто, ваші пости за часом.\n\n"
               "💡 <b>Працює далі:</b> оголошення ХМВА, аварії, нагадування про світло, ранковий пост, графік на завтра.\n\n"
               "Те, що ви пишете самі (/post, /news, /alert), виходить як завжди.", [("▶️ Увімкнути все", "ad:m:start_all")])


def start_all(st, chat):
    st.pop("stop", None)
    st.pop("auto_off", None)
    _say(chat, "▶️ Усе увімкнено. Що вийде найближчим часом: /plan")


# ---------- /plan ----------
def week(st, now, days=7):
    """[(date, hour, job, what)] — what the jobs would post, by their own rules; what has already gone out is left out."""
    import ask
    import bot
    import citymenu
    import city_week
    import finds
    import lively
    import masters
    import rubric
    import sunday
    out, rub = [], dict(st.get("rub") or {})
    for i in range(days):
        d = now.date() + datetime.timedelta(days=i)
        iso, wd, hol = d.isoformat(), d.weekday(), d.isoformat() in bot.HOLIDAYS
        own = d.day == 1 or (d.month, d.day) in rubric.GREETING
        wx = st.get("wx2") or {}

        def add(h, till, job, what, done=False):
            if not done and (i or now.hour < till):
                out.append((d, h, job, what))
        if (d.month, d.day) == (12, 31):
            add(11, 17, "newyear_post", "🎄 Новорічне вітання: канал і чат", not bot.NY_ON or st.get(f"ny{d.year}"))
        if (d.month, d.day) == (12, 25):
            add(10, 16, "xmas_post", "🎄 Різдвяне вітання", not bot.XM_ON or st.get(f"xm{d.year}"))
        if hol:
            add(10, 17, "holiday_post", "🎉 Вітання: " + re.sub(r"<[^>]+>", "", bot.HOLIDAYS[iso].split("\n")[0]), not bot.HOL_ON or st.get("hol_d") == iso)
        what = [w for w in ("❓ Як дізнатися свою підчергу" if bot.HOWTO_ON and wd == 0 and wx.get("howto") != iso and not hol and not (rubric.ON and (rubric.week_dates(d) or rubric.greeting(d))) else "",) if w]
        if what:
            add(10, 11, "weekly_extra", what[0])
        if bot.STATS_ON and bot.MONTH_ON and d.day == 1 and wx.get("month") != iso:
            add(12, 13, "weekly_extra", "📊 Місяць у цифрах")
        if d.day == 1:
            add(11, 13, "monthly_thanks", "💛 Подяка в бот тим, хто повідомляв про світло")
        if rubric.ON and (st.get("rub") or {}).get("d") != iso:
            g, it = rubric.greeting(d) if d >= rubric.START and not hol else None, rubric.item(d)
            if g:
                add(10, rubric.TILL, "city_rubric", f"{rubric.NAMES['greet']}: {html.escape(g['t'])}")
            elif wd == 0 and not own and rubric.week_dates(d):
                add(10, rubric.TILL, "city_rubric", "🗓 Дати цього тижня")
            elif it:
                add(rubric.FROM, rubric.TILL, "city_rubric", rubric.NAMES[it[0]] + (f": {html.escape(it[2]['t'])}" if it[2].get("t") else ""))
        if lively.ON and wd == 1 and not hol and iso[5:] not in lively.QUIET_DAYS:
            tk = st.get("tk") or {}
            add(18, 19, "lively.weekly_talk", "💬 Питання в чаті: " + lively.QUESTIONS[tk.get("i", 0) % len(lively.QUESTIONS)], tk.get("d") == iso)
        if city_week.ON and wd == 5 and not hol:
            add(city_week.HOUR, city_week.HOUR + 1, "city_week.run", "🌇 Тиждень у Херсоні", (st.get("cw") or {}).get("d") == iso)
        if finds.ON and d >= finds.START and wd in finds.DAYS and not rubric.memory_day(d):
            add(finds.HOUR, finds.TILL, "finds.run", "🖼 Знахідка дня: тема в чаті", (st.get("fnd") or {}).get("d", "") >= iso)
        if ask.ON and d == ask.day_of_week(d, now) and not ask.done(st, d):
            add(ask.FROM, ask.TILL, "ask.run", "💛 Viber і Facebook: картинка з проханням про підтримку")
        if iso == city_week.CHAT_DAY:
            add(18, 21, "city_week.chat_invite", "📣 У чаті: запрошення в канал (18:30)", bool((st.get("cw") or {}).get("ci")))
        if wd == 6:
            if sunday.ON and not own and not hol and not (rubric.ON and rubric.greeting(d)):
                add(sunday.FROM, sunday.TILL, "sunday_post", "🖼 Недільна картинка", (st.get("sun") or {}).get("d") == iso)
            if bot.STATS_ON:
                add(18, 21, "weekly_personal", "📊 Тиждень у цифрах: у бот тим, хто просив")
            add(19, 22, "weekly_channel", "📣 Підсумок тижня в каналі", st.get("wc_w") == d.strftime("%G-W%V"))
            if not hol:
                add(19, 21, "remind_donate", "💛 Прохання про підтримку в чаті", now.timestamp() + i * DAY - st.get("don_t", 0) < 5 * DAY)
        if iso == citymenu.HELLO_DAY:
            add(*citymenu.HELLO_HOURS, "citymenu.hello", "🏙️ У бот усім: розповідь про «Місто»")
        if iso in lively.INVITE_DAYS:
            add(*lively.INVITE_DAYS[iso], "lively.invite", "☀️ У бот: запрошення в канал (кому ще не писали)")
        if masters.ON and not st.get("msi") and iso <= masters.INVITE_TILL:
            add(9, 21, "masters.invite", "🔧 У чаті: запрошення майстрам", any(x[2] == "masters.invite" for x in out))
    return out


def plan(st, now=None):
    """→ (text, buttons)."""
    import rubric
    now, skip, rows = _now(now), st.get("skip") or [], []
    items = [(d, f"{h}:00", f"ad:sk:{d.isoformat()}|{j}", what, f"{d.isoformat()}|{j}" in skip) for d, h, j, what in week(st, now)]
    for n, e in (st.get("pl") or {}).items():
        at = datetime.datetime.fromtimestamp(e["at"], now.tzinfo)
        items.append((at.date(), f"{at:%H:%M}", f"ad:px:{n}", "⏰ Ваш пост: " + _short(e, 60), False))
    items.sort(key=lambda x: (x[0], int(x[1].split(":")[0]), x[1]))
    text, last = "🗓 <b>Пости на тиждень</b>" + ("\n\n⏸ Зараз усе зупинено, нічого з цього не вийде. Увімкнути: /start_all" if st.get("stop") or st.get("auto_off") else ""), None
    seen = set()
    for d, t, data, what, off in items:
        if d != last:
            text += f"\n\n<b>{rubric.DAYS[d.weekday()].capitalize()}, {d.day} {rubric.MONTHS[d.month - 1]}</b>"
            last = d
        text += f"\n{t} " + (f"<s>{what}</s> — пропустимо" if off else what)
        if data not in seen:                       # one job may have two lines on one day
            seen.add(data)
            mine = data.startswith("ad:px")
            rows.append([(("↩️ Повернути" if off else "✖ Скасувати" if mine else "⏭ Пропустити") + f": {d.day}.{d.month:02} {t} " + html.unescape(re.sub(r"<[^>]+>", "", what))[:28], data)])
    text += ("\n\n<b>Щодня:</b> 7:00 «Херсон сьогодні», 19:00 оголошення сусідів (коли їх від трьох), 20:00 графік на завтра, 21:00 підсумок у чаті."
             "\n\n<i>Під час аварії рубрики чекають або не виходять. Новини міста, старі фото й розповіді людей виходять лише після вашої кнопки: /cherga</i>")
    return text, _kb(*rows)


def _toggle(st, k, now=None):
    now = _now(now)
    s = [x for x in st.get("skip") or [] if x[:10] >= now.date().isoformat()]
    s = [x for x in s if x != k] if k in s else s + [k]
    st["skip"] = s
    if not s:
        st.pop("skip")


# ---------- /post 18:00 TEXT ----------
WHEN = re.compile(r"(?:(завтра|сьогодні|сегодня|\d{1,2}\.\d{1,2})\s+)?(?:об?\s+|в\s+|у\s+)?(\d{1,2})[:.](\d{2})(?!\d|\.\d)(?:\s+(.*))?$", re.S | re.I)


def _short(e, n):
    t = " ".join((e["t"] or "").split())
    return ("📷 " if e["p"] else "") + "«" + html.escape(t[:n] + ("…" if len(t) > n else "")) + "»"


def timed(st, chat, body, photo, now=None):
    """→ True: the post has a time, it waits (or the time was wrong and the owner is told). A post with no time — False."""
    m = None if NOW else WHEN.match(body)
    if not m or int(m[2]) > 23 or int(m[3]) > 59:
        return False
    now, day, text = _now(now), (m[1] or "").lower(), (m[4] or "").strip()
    if not text and not photo:
        _say(chat, "Напишіть так: /post 18:00 ТЕКСТ, /post завтра 9:00 ТЕКСТ або /post 5.01 12:00 ТЕКСТ")
        return True
    at = now.replace(hour=int(m[2]), minute=int(m[3]), second=0, microsecond=0)
    try:
        if day == "завтра":
            at += datetime.timedelta(days=1)
        elif day[:1].isdigit():
            d, mo = map(int, day.split("."))
            at = at.replace(day=1).replace(month=mo).replace(day=d)
            at = at.replace(year=at.year + 1) if at.date() < now.date() else at
        elif not day and at <= now:
            at += datetime.timedelta(days=1)
    except ValueError:
        _say(chat, "Такої дати немає. Нічого не опубліковано.")
        return True
    q = st.get("pl") or {}
    why = ("Цей час уже минув." if at <= now else f"Можна не далі ніж на {AHEAD} день." if at - now > datetime.timedelta(days=AHEAD) else
           f"Уже чекають {POSTS_MAX} постів: /plan" if len(q) >= POSTS_MAX else "")
    if why:
        _say(chat, why + " Нічого не опубліковано.")
        return True
    n = str(max([int(k) for k in q] + [int(time.time())]) + 1)
    e = q[n] = {"t": text, "p": photo, "at": int(at.timestamp()), "by": chat}
    st["pl"] = q
    days = (at.date() - now.date()).days
    _say(chat, f"⏰ Вийде {'сьогодні' if not days else 'завтра' if days == 1 else f'{at:%d.%m}'} о {at:%H:%M}. Ще не опубліковано.\n\n{_short(e, 600)}\n\nУсі пости: /plan", _post_row(n))
    return True


def _post_row(n):
    return [("📣 Опублікувати зараз", f"ad:pn:{n}"), ("✖ Скасувати", f"ad:px:{n}")]


def _publish(st, chat, n):
    import bot
    e = (st.get("pl") or {}).pop(n, None)          # taken out and written down before posting: never twice
    if not e:
        _say(chat, "Цей пост уже вийшов або скасований.")
        return
    bot.STATE.write_text(bot.json.dumps(bot.seal(st), ensure_ascii=False) + "\n", encoding="utf-8")
    NOW.append(1)
    try:
        bot.run_admin(st, chat, "/post " + e["t"], e["p"], ok=True)
    except Exception as ex:  # noqa: BLE001
        _say(chat, f"⚠️ Пост за часом не вийшов: {html.escape(str(ex))[:160]}\n\n{_short(e, 600)}")
    finally:
        NOW.clear()


def due(st, now=None):
    """The regular job: the posts whose time has come. While stopped, or much too late, the owner is asked instead."""
    import lively
    now = _now(now)
    t = now.timestamp()
    for n, e in list((st.get("pl") or {}).items()):
        if e["at"] > t or e.get("ask"):
            if e.get("ask") and t - e["at"] > 3 * DAY:
                st["pl"].pop(n)
            continue
        if st.get("stop") or t - e["at"] > LATE:
            e["ask"] = 1
            _say(e["by"], ("⏸ Настав час вашого поста, але діє /stop." if st.get("stop") else "⏰ Пост не вийшов вчасно: бот не працював.") + f" Опублікувати?\n\n{_short(e, 600)}", _post_row(n))
        else:
            _publish(st, e["by"], n)
    d = now.date().isoformat()
    if st.get("stop") and t - st["stop"] > DAY and now.hour == 10 and st.get("stop_d") != d:
        st["stop_d"] = d                           # a forgotten /stop would silence the channel for good
        lively.tell_owner("⏸ Нагадую: пости й розсилки зупинені командою /stop.", disable_notification=True, reply_markup=_kb([("▶️ Увімкнути все", "ad:m:start_all")]))


# ---------- /cherga ----------
def waiting(st):
    """[(when, send)] — what waits for the owner, the oldest first; send(chat) shows it again with its own buttons."""
    import admin_cmds
    import columns
    import letters
    import lively
    import masters
    import notices
    out = letters.waiting(st)                      # people's letters, until they are answered or closed

    def card(at, make, *a):
        out.append((at, lambda chat: _say2(chat, *make(*a))))
    for i, e in ((st.get("adv") or {}).get("ads") or {}).items():
        if e["s"] == "owner":
            card(e["at"], notices.owner_card, i, e)
    ms = st.get("ms") or {}
    for i, e in (ms.get("m") or {}).items():
        if e["s"] == "owner":
            card(e["at"], masters.owner_card, i, e)
    for x, r in (ms.get("r") or {}).items():
        if r["s"] == "owner" and r["m"] in ms.get("m", {}):
            card(r["at"], masters.review_card, x, r, ms["m"][r["m"]])
    for k, e in (st.get("tip") or {}).items():
        if e["s"] == "owner":
            card(e["at"], lively.owner_card, k, e)
    for i, e in ((st.get("col") or {}).get("it") or {}).items():
        if e["s"] == "owner":
            out.append((e["at"], lambda chat, i=i, e=e: columns._show(chat, i, e, columns.OFFER)))
    for n, e in (st.get("apend") or {}).items():
        if time.time() - e["at"] < admin_cmds.WAIT:
            card(e["at"], admin_cmds.held_card, n, e)
    for n, e in (st.get("pl") or {}).items():
        if e.get("ask"):
            card(e["at"], lambda n, e: ("⏰ Пост за часом не вийшов. Опублікувати?\n\n" + _short(e, 600), _kb(_post_row(n))), n, e)
    return sorted(out, key=lambda x: x[0])


def _say2(chat, text, kb):
    import bot
    bot.api("sendMessage", chat_id=chat, text=text, reply_markup=kb, disable_notification=True)


def cherga(st, chat, most=8):
    q = waiting(st)
    if not q:
        _say(chat, "✅ Нічого не чекає: ні листів без відповіді, ні рішень.")
        return
    _say(chat, f"📥 <b>Чекає на вас: {len(q)}</b>" + (f"\nПоказую {most} найдавніших, решта — після них: /cherga" if len(q) > most else ""))
    for _, send in q[:most]:
        try:
            send(chat)
        except Exception as e:  # noqa: BLE001
            _say(chat, f"⚠️ Одне не вдалося показати: {html.escape(str(e))[:120]}")


# ---------- /warn and /bans ----------
def note(st, uid, kind, till=0, name="", why=""):
    """Who the bot has blocked («ban») or made read-only («mute»): Telegram gives a bot no such list."""
    b = st.setdefault("bans", {})
    old = b.pop(str(uid), {})
    b[str(uid)] = {"k": kind, "u": int(till), "n": (re.sub(r"[<>&@]", "", name or "").strip()[:30] or old.get("n") or "людина"), "w": why or old.get("w", ""), "at": int(time.time())}
    st["bans"] = dict(list(b.items())[-200:])


def forgive(st, uid):
    (st.get("bans") or {}).pop(str(uid), None)


def warn(st, chat, msg, src, name, reason):
    """One warning in the chat. name is ready for HTML."""
    import bot
    import lively
    uid, now = src["from"]["id"], int(time.time())
    h, w = bot.who(uid), {k: [t for t in v if now - t < WARN_DAYS * DAY] for k, v in (st.get("warn") or {}).items()}
    w = {k: v for k, v in w.items() if v}
    n = len(w.get(h, [])) + 1
    reason = " ".join(reason.split())[:120]
    if reason and bot.war_kind({"text": reason}, bot.topics()):
        reason = ""
    r = f" Причина: {html.escape(reason)}." if reason else ""
    if n >= WARN_MAX:
        if not bot.mute(chat, uid, DAY):
            raise RuntimeError("Telegram не дозволив")
        w.pop(h, None)
        note(st, uid, "mute", now + DAY, src["from"].get("first_name"), "третє попередження")
        text = f"🔇 {name}: третє попередження.{r} Добу лише читання."
    else:
        w[h] = w.get(h, []) + [now]
        text = f"⚠️ {name}, попередження {n} з {WARN_MAX}.{r} Після третього — добу лише читання."
    st["warn"] = w
    p = {"message_thread_id": msg["message_thread_id"]} if msg.get("message_thread_id") else {}
    try:
        mid = bot.api("sendMessage", chat_id=chat, text=text, disable_notification=True, reply_parameters={"message_id": src["message_id"], "allow_sending_without_reply": True}, **p)["message_id"]
        st.setdefault("tmp_del", []).append([chat, mid, now + 6 * 3600])      # the chat does not keep it for ever
    finally:
        lively.tell_owner(text, disable_notification=True, reply_markup=_kb([("🔊 Дозволити писати", f"ad:um:{uid}") if n >= WARN_MAX else ("↩️ Зняти попередження", f"ad:uw:{uid}")]))


def bans(st, chat):
    import bot
    now, rows, lines = time.time(), [], []
    b = {k: v for k, v in (st.get("bans") or {}).items() if v["k"] == "ban" or v["u"] > now}
    for uid, e in list(b.items())[::-1][:20]:
        try:                                       # an admin may have let the person back by hand
            if bot.api("getChatMember", chat_id=bot._chat(), user_id=int(uid)).get("status") not in ("kicked", "restricted"):
                b.pop(uid)
                continue
        except Exception as ex:  # noqa: BLE001
            print("bot: ban not checked", str(ex)[:80])
        till = "заблоковано" if e["k"] == "ban" else f"мовчить до {datetime.datetime.fromtimestamp(e['u'], bot.KYIV):%d.%m %H:%M}"
        lines.append(f"{'⛔' if e['k'] == 'ban' else '🔇'} {e['n']} — {till}" + (f" ({html.escape(e['w'])})" if e["w"] else ""))
        rows.append([(f"↩️ Повернути: {e['n']}", f"ad:{'ub' if e['k'] == 'ban' else 'um'}:{uid}")])
    st["bans"] = b
    _say(chat, ("<b>Заблоковані й ті, хто мовчить</b>\n\n" + "\n".join(lines) if lines else "✅ Зараз нікого не заблоковано й усі можуть писати.") +
         "\n\n<i>Тут ті, кого обмежив бот від 30.12. Раніших дивіться в Telegram: чат → Керувати → Видалені користувачі.</i>", *rows)


# ---------- entry points ----------
def menu(st, chat):
    n = len(waiting(st))
    rows = [[(t + (f" ({n})" if c == "cherga" and n else ""), f"ad:m:{c}") for t, c in r] for r in MENU]
    on = not (st.get("stop") or st.get("auto_off"))
    rows.append([("⏸ Зупинити всі пости", "ad:m:stop") if on else ("▶️ Увімкнути всі пости", "ad:m:start_all")])
    _say(chat, "🛠 <b>Панель власника</b>\n\n" + ("" if on else "⏸ Пости й розсилки зараз зупинені.\n") +
         "✍️ Пост у канал: /post ТЕКСТ\n⏰ За часом: /post 18:00 ТЕКСТ\n📢 Ще й на сайт: /news ТЕКСТ\n🔴 Термінове: /alert ТЕКСТ", *rows)


def private(st, chat, cmd, arg=""):
    """→ True when it was one of these commands."""
    if cmd == "telefon":
        import phonefix
        phonefix.command(st, chat, arg)
    elif cmd == "note":
        import sitectl
        sitectl.show(st, chat, arg)
    elif cmd == "site":
        import sitectl
        sitectl.command(st, chat)
    elif cmd == "plan":
        text, kb = plan(st)
        import bot
        bot.api("sendMessage", chat_id=chat, text=text, reply_markup=kb)
    elif cmd == "rist":
        import growth
        _say(chat, growth.visitors(st, _now()))
    elif cmd == "warn":
        _say(chat, "/warn пишіть у чаті, у відповідь на повідомлення людини. Можна з причиною: /warn реклама")
    elif cmd in ("admin", "cherga", "stop", "start_all", "bans"):
        {"admin": menu, "cherga": cherga, "stop": stop, "start_all": start_all, "bans": bans}[cmd](st, chat)
    else:
        return False
    return True


def tap(st, cb, act, k):
    """The rest of the owner's buttons «ad:…» (admin_cmds.tap has checked that it is the owner)."""
    import admin_cmds
    import bot
    chat, mid = cb["message"]["chat"]["id"], cb["message"]["message_id"]
    if act == "m":
        if k == "undo":
            admin_cmds.undo(st, chat, ask=True)    # in a menu a finger slips: always asks
        elif k in RUN or k in ("start_all", "stop") or any(k == c for r in MENU for _, c in r):
            bot.run_admin(st, chat, RUN.get(k, "/" + k))
    elif act == "sk":
        if k.split("|")[-1] in CITY and k[:10] >= _now().date().isoformat():
            _toggle(st, k)
        bot.redraw(chat, mid, *plan(st))
    elif act in ("ph", "pg", "pb"):
        import phonefix
        phonefix.tap(st, chat, act, k)
    elif act in ("nt", "sh"):
        import sitectl
        sitectl.tap(st, cb, act, k)
    elif act == "pn":
        _publish(st, chat, k)
    elif act == "px":
        _say(chat, "✖ Пост скасовано." if (st.get("pl") or {}).pop(k, None) else "Цей пост уже вийшов або скасований.")
    elif act == "uw":
        w = st.get("warn") or {}
        h = bot.who(int(k))
        if w.get(h):
            w[h].pop()
            _say(chat, "↩️ Попередження знято.")
        else:
            _say(chat, "Попередження вже немає.")
