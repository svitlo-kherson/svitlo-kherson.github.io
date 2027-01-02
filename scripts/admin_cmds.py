"""Admin commands added 30.12.2026.
In the neighbours' chat, in reply to a message, by a chat admin who has that right (also an anonymous one):
  /del — remove it, /mute [hours | 7d] — read-only (24 h by default), /unmute, /ban. The command itself disappears, nothing is written
  in the chat; the owner gets a note with an «undo» button.
In private, the owner only: /stan (is everything working), /edit (correct the last own post), /undo, /chat off [hours] | on.
hold(): a photo or a text with something we never publish is not posted at once — the owner confirms it with a button.
What waits for that button is in bot.json → "apend" (encrypted, see bot.PRIVATE)."""
import datetime
import html
import json
import re
import time

import admin_panel

NAME = "svitlokherson_bot"
RIGHT = {"del": "can_delete_messages", "mute": "can_restrict_members", "unmute": "can_restrict_members", "warn": "can_restrict_members", "ban": "can_restrict_members"}
CHAT_MENU = [("del", "🗑 Прибрати повідомлення (у відповідь на нього)"), ("warn", "⚠️ Попередження: після третього доба мовчання"), ("mute", "🔇 Лише читання: /mute, /mute 3, /mute 7d"),
             ("unmute", "🔊 Знову дозволити писати"), ("ban", "⛔ Заблокувати в чаті"), ("porada", "💡 Порада тижня: спитати автора")]
OWNER_MENU = [("admin", "🛠 Панель з кнопками"), ("cherga", "📥 Листи без відповіді й рішення"), ("plan", "🗓 Пости на тиждень"),
              ("stop", "⏸ Зупинити всі пости, крім світла"), ("start_all", "▶️ Увімкнути все"), ("bans", "⛔ Заблоковані й ті, хто мовчить"),
              ("telefon", "📞 Змінити телефон на сайті й у боті"),
              ("news", "📢 Новина на сайт і в канал"), ("alert", "🔴 Термінове: смуга на сайті + канал"), ("post", "✍️ Пост тільки в канал (можна /post 18:00 …)"),
              ("edit", "✏️ Виправити свій останній пост"), ("undo", "🗑 Видалити останній пост"), ("poll", "📊 Опитування в каналі"),
              ("stan", "🩺 Чи все працює"), ("rist", "👥 Відвідувачі сайту по днях"), ("stats", "📈 Підписники і цифри тижня"), ("chat", "🔒 Закрити чат на час (off / on)"),
              ("miss", "🤔 Що бот не зрозумів"), ("auto", "🤖 Автопости (on/off)"), ("links", "🔗 Усі посилання"), ("help", "🛠 Усі команди")]
WHY = {"war": "про прильоти, вибухи чи дрони", "mil": "про військових чи техніку", "damage": "про пошкодження чи постраждалих",
       "gather": "про місце, де збираються люди", "tck": "про ТЦК чи блокпости", "geo": "координати або посилання на мапу"}
PERMS = ("can_send_messages", "can_send_audios", "can_send_documents", "can_send_photos", "can_send_videos", "can_send_video_notes",
         "can_send_voice_notes", "can_send_polls", "can_send_other_messages", "can_add_web_page_previews", "can_react_to_messages",
         "can_change_info", "can_invite_users", "can_pin_messages", "can_manage_topics")
KEEP_OPEN = ("can_invite_users", "can_react_to_messages")      # not touched while the chat is closed
WAIT = 3600                                                    # a post that waits for the button longer than this is forgotten


def _btn(*row):
    return {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row]]}


def _err(e):
    return html.escape(str(e))[:160]


# ---------- the neighbours' chat ----------
def _may(chat, msg, right):
    """The sender is a chat admin with this right. An anonymous admin is accepted when every anonymous admin of the chat has it."""
    import bot
    anon = (msg.get("sender_chat") or {}).get("id") == chat
    uid = (msg.get("from") or {}).get("id")
    if not anon and not (uid and bot.is_admin(chat, uid)):
        return False
    try:
        ads = bot.api("getChatAdministrators", chat_id=chat)
    except Exception as e:  # noqa: BLE001
        print("bot: admin rights not read", str(e)[:80])
        return False
    mine = [a for a in ads if (a.get("is_anonymous") if anon else a["user"]["id"] == uid)]
    return bool(mine) and all(a.get("status") == "creator" or a.get(right) for a in mine)


def _hours(arg):
    m = re.fullmatch(r"(\d{1,3})\s*([a-zа-яіїєґ]*)", arg.strip().lower())
    if not m:
        return 24
    n = int(m[1]) * (24 if m[2][:1] in ("d", "д") else 1)
    return max(1, min(n, 30 * 24))


def _span(h):
    return f"{h // 24} дн." if h >= 48 and h % 24 == 0 else f"{h} год"


def group(st, msg):
    """→ True when it was an admin's command (the message with it is removed). From anybody else it is an ordinary message."""
    import bot
    import lively
    m = re.match(r"/(del|mute|unmute|ban|warn)(?:@(\w+))?(?:\s+(.*))?$", (msg.get("text") or "").strip(), re.I | re.S)
    if not m or m[2] and m[2].lower() != NAME:
        return False
    cmd, chat = m[1].lower(), msg["chat"]["id"]
    if not _may(chat, msg, RIGHT[cmd]):
        return False
    bot.try_delete(chat, msg["message_id"])
    src = msg.get("reply_to_message") or {}
    # in a topic a message that answers nothing «replies» to the topic itself: deleting that would delete the whole topic
    if not src or src.get("forum_topic_created") or src.get("message_id") == msg.get("message_thread_id"):
        lively.tell_owner(f"/{cmd}: натисніть «Відповісти» на повідомленні людини й надішліть команду.", disable_notification=True)
        return True
    u = src.get("from") or {}
    name = html.escape(re.sub(r"[<>&@]", "", (u.get("first_name") or "").strip())[:30] or "людина")
    said = html.escape((src.get("text") or src.get("caption") or "").strip()[:300])
    quote = f"\n\n«{said}»" if said else ""
    if cmd == "del":
        try:
            bot.api("deleteMessage", chat_id=chat, message_id=src["message_id"])
            lively.tell_owner(f"🗑 Прибрано повідомлення в чаті ({name}).{quote}", disable_notification=True)
        except Exception as e:  # noqa: BLE001
            lively.tell_owner(f"⚠️ /del не вдалося: {_err(e)}")
        return True
    uid = u.get("id")
    if not uid or u.get("is_bot") or src.get("sender_chat") or uid in bot.admins() or bot.is_admin(chat, uid):
        lively.tell_owner(f"/{cmd}: це адмін, бот або канал — не чіпаю.", disable_notification=True)
        return True
    try:
        if cmd == "warn":
            admin_panel.warn(st, chat, msg, src, name, m[3] or "")
        elif cmd == "unmute":
            unmute(chat, uid)
            admin_panel.forgive(st, uid)
            lively.tell_owner(f"🔊 {name} знову може писати в чаті.", disable_notification=True)
        elif cmd == "mute":
            h = _hours(m[3] or "")
            if not bot.mute(chat, uid, h * 3600):
                raise RuntimeError("Telegram не дозволив")
            admin_panel.note(st, uid, "mute", time.time() + h * 3600, u.get("first_name"), "/mute")
            lively.tell_owner(f"🔇 {name}: лише читання, {_span(h)}.{quote}", disable_notification=True, reply_markup=_btn(("🔊 Дозволити писати", f"ad:um:{uid}")))
        else:
            bot.api("banChatMember", chat_id=chat, user_id=uid)
            bot.try_delete(chat, src["message_id"])
            admin_panel.note(st, uid, "ban", 0, u.get("first_name"), "/ban")
            lively.tell_owner(f"⛔ {name} — заблоковано в чаті.{quote}", disable_notification=True, reply_markup=_btn(("↩️ Розблокувати", f"ad:ub:{uid}")))
    except Exception as e:  # noqa: BLE001
        lively.tell_owner(f"⚠️ /{cmd} не вдалося: {_err(e)}")
    return True


def unmute(chat, uid):
    """The person gets the chat's ordinary permissions back."""
    import bot
    p = (bot.CUR_ST.get("chat_off") or {}).get("p") or bot.api("getChat", chat_id=chat).get("permissions") or {}
    bot.api("restrictChatMember", chat_id=chat, user_id=uid, use_independent_chat_permissions=True, permissions={k: bool(p.get(k)) for k in PERMS if k in p})


# ---------- posts: a second look, correcting, removing ----------
def hold(st, chat, text, photo):
    """→ True: not posted, the owner is asked first. Photos — always (one sent by mistake went straight to the channel before 30.12)."""
    import bot
    m = re.match(r"/(post|news|alert|poll|edit)(?:@\w+)?\s*(.*)$", text, re.S)
    if not m or not m[2].strip() and not photo or m[2].strip().lower() in ("off", "стоп", "прибрати", "0"):
        return False
    kind = bot.war_kind({"text": m[2]}, bot.topics())
    if not kind and not photo:
        return False
    q = {k: v for k, v in (st.get("apend") or {}).items() if time.time() - v["at"] < WAIT}
    n = str(max([int(k) for k in q] + [int(time.time())]) + 1)
    q[n] = {"t": text, "p": photo, "at": int(time.time())}
    st["apend"] = q
    t, kb = held_card(n, q[n])
    bot.api("sendMessage", chat_id=chat, text=t, reply_markup=kb)
    return True


def held_card(n, e):
    import bot
    body = re.sub(r"^/\w+(?:@\w+)?\s*", "", e["t"], flags=re.S).strip()
    kind = bot.war_kind({"text": body}, bot.topics())
    why = [f"⚠️ У тексті є те, чого ми не публікуємо: {WHY.get(kind, 'небезпечне')}."] if kind else []
    why += ["📷 Перевірте, що на фото не видно вулиць, будинків, пошкоджень, військових чи техніки."] if e["p"] else []
    return ("✋ <b>Ще не опубліковано.</b>\n\n" + "\n".join(why) + (f"\n\n«{html.escape(e['t'][:700])}»" if body else ""),
            _btn(("📣 Опублікувати", f"ad:go:{n}"), ("✖ Не треба", f"ad:no:{n}")))


def remember(st, cmd, mids, photo, fb0=None):
    """The owner's own posts (numbers only): what /edit corrects and /undo removes at once. fb0 — the last Facebook post before this one."""
    last = (st.get("fb") or {}).get("last")
    for mid in mids:
        st["own"] = ((st.get("own") or []) + [{"m": mid, "k": cmd, "p": bool(photo), **({"f": last[0]} if last and last != fb0 else {})}])[-20:]


def _copies(st, mid):
    import bot
    return [x for x in (st.get("cfw") or []) + bot.CHAT_FW if x[0] == mid and x[2]]


def _drop_copies(st, mid):
    import bot
    got = _copies(st, mid)
    for _, c, m in got:
        bot.try_delete(c, m)
    st["cfw"] = [x for x in st.get("cfw") or [] if x[0] != mid]
    bot.CHAT_FW[:] = [x for x in bot.CHAT_FW if x[0] != mid]
    return bool(got)


def undo(st, chat, mid=None, ask=False):
    """/undo: the last post of the bot in the channel with its copy in the chat (and on Facebook, for the owner's posts).
    The owner's own post goes at once; an automatic one is shown first."""
    import bot
    import fb
    name, ids = bot.channel_name(), st.get("posts") or []
    if not name or not ids or mid and mid not in ids:
        bot.api("sendMessage", chat_id=chat, text="Немає що видаляти: такого поста бот уже не пам’ятає.")
        return
    own = {e["m"]: e for e in st.get("own") or []}
    if not mid:
        mid = ids[-1]
        if mid not in own or ask:
            bot.api("sendMessage", chat_id=chat, text=f"Останній пост у каналі — {'ваш' if mid in own else 'автоматичний'}: https://t.me/{name}/{mid}\nВидалити його?",
                    reply_markup=_btn(("🗑 Видалити", f"ad:un:{mid}"), ("✖ Лишити", "ad:no:0")))
            return
    try:
        bot.api("deleteMessage", chat_id="@" + name, message_id=mid)
    except Exception as e:  # noqa: BLE001
        if "can't be deleted" in str(e).lower():     # Telegram lets a bot delete only messages of the last 48 hours
            bot.api("sendMessage", chat_id=chat, text=f"⚠️ Посту понад 48 годин — Telegram не дає боту його видалити. Видаліть самі: https://t.me/{name}/{mid} → утримуйте пост → «Видалити».")
            return
        if not bot.gone_msg(e):                      # a network failure: the post stays in the list, /undo works again
            bot.api("sendMessage", chat_id=chat, text=f"⚠️ Не вдалося видалити, спробуйте ще раз: {_err(e)}")
            return
    st["posts"] = [m for m in ids if m != mid]
    e = own.get(mid) or {}
    where = ["з каналу"] + (["з чату"] if _drop_copies(st, mid) else [])
    if e.get("f") and fb.delete(e["f"]):
        where.append("з Facebook")
    st["own"] = [x for x in st.get("own") or [] if x["m"] != mid]
    if st.get("alert_posts"):
        st["alert_posts"] = [a for a in st["alert_posts"] if a["ch"] != mid]
    left = {"news": "\n🌐 На сайті новина лишилась: /news off", "alert": "\n🔴 Смуга на сайті лишилась: /alert off"}.get(e.get("k"), "")
    vb = "\n📳 У Viber (якщо пост туди пішов) видаліть вручну: Viber не дає цього боту." if e.get("k") != "poll" else ""
    bot.api("sendMessage", chat_id=chat, text=f"🗑 Видалено {' і '.join(where)}.{left}{vb}")


def edit(st, chat, text):
    """/edit NEW TEXT — the owner's last /post or /news: the channel, the copy in the chat, the news on the site."""
    import bot
    body = re.sub(r"^/edit(?:@\w+)?\s*", "", text, flags=re.S).strip()
    name = bot.channel_name()
    e = next((x for x in reversed(st.get("own") or []) if x["k"] in ("post", "news")), None)
    if not body or not e or not name:
        bot.api("sendMessage", chat_id=chat, text="Напишіть так: /edit НОВИЙ ТЕКСТ — заміню текст вашого останнього /post або /news." if e or not name else
                "Немає що виправляти: ваших постів бот ще не пам’ятає.")
        return
    if e["k"] == "news":
        body = body[:600]
    t = ("📢 " if e["k"] == "news" else "") + html.escape(body)
    try:
        if e["p"]:
            bot.api("editMessageCaption", chat_id="@" + name, message_id=e["m"], caption=t[:1024], parse_mode="HTML", reply_markup=bot.channel_kb())
        else:
            bot.api("editMessageText", chat_id="@" + name, message_id=e["m"], text=t, reply_markup=bot.channel_kb())
    except Exception as ex:  # noqa: BLE001
        if "not modified" not in str(ex):
            bot.api("sendMessage", chat_id=chat, text=f"⚠️ Не вдалося виправити: {_err(ex)}")
            return
    old = _copies(st, e["m"])
    if old:                                          # a forwarded copy cannot be edited: a new one instead
        try:
            fw = bot.api("forwardMessage", chat_id=old[0][1], from_chat_id="@" + name, message_id=e["m"], disable_notification=True,
                         **({"message_thread_id": bot.topics()["news"]} if bot.topics().get("news") else {}))
            _drop_copies(st, e["m"])
            bot.CHAT_FW.append([e["m"], old[0][1], fw["message_id"]])
        except Exception as ex:  # noqa: BLE001
            print("bot: edited copy failed", str(ex)[:80])
    site = ""
    if e["k"] == "news":
        try:
            items = json.loads(bot.OWNER.read_text(encoding="utf-8")).get("items", [])
            if items:
                items[-1]["text"] = body
                bot.OWNER.write_text(json.dumps({"items": items}, ensure_ascii=False) + "\n", encoding="utf-8")
                site = " і на сайті (1–3 хв)"
        except Exception as ex:  # noqa: BLE001
            print("bot: edited news failed", str(ex)[:80])
    bot.api("sendMessage", chat_id=chat, text=f"✏️ Виправлено в каналі{site}: https://t.me/{name}/{e['m']}\nУ Viber і Facebook лишився старий текст.")


# ---------- is everything working ----------
def _ago(sec):
    m = int(sec // 60)
    return f"{m} хв тому" if m < 90 else f"{m // 60} год тому" if m < 2880 else f"{m // 1440} дн. тому"


def stan(st, now=None):
    import bot
    import watchdog
    now = now or datetime.datetime.now(bot.KYIV)
    t = now.timestamp()
    bad = watchdog.data_problems(now)
    rows = []
    try:
        chk = datetime.datetime.strptime(json.loads((bot.ROOT / "checked.json").read_text())["checked"], "%Y-%m-%d %H:%M").replace(tzinfo=bot.KYIV)
        rows.append(f"📅 Графік перевірено: {_ago(t - chk.timestamp())}")
    except Exception:  # noqa: BLE001
        pass                                         # already among the problems
    for ch, what, rights in (("@" + bot.channel_name() if bot.channel_name() else "", "каналі", ("can_post_messages", "can_edit_messages", "can_delete_messages")),
                             (bot._chat(), "чаті", ("can_delete_messages", "can_restrict_members", "can_pin_messages", "can_manage_topics"))):
        if not ch:
            continue
        try:
            me = bot.api("getChatMember", chat_id=ch, user_id=int(bot.TOKEN.split(":")[0]))
            miss = [r for r in rights if not me.get(r)]
            (bad.append(f"У {what} боту бракує прав: {', '.join(miss)}") if miss else rows.append(f"🤖 Права бота в {what}: усі"))
        except Exception as e:  # noqa: BLE001
            bad.append(f"Не перевірив права в {what}: {str(e)[:80]}")
    for k, lab in (("vb", "📳 Viber"), ("fb", "📘 Facebook")):
        if (st.get(k) or {}).get("t"):
            rows.append(f"{lab}: останній пост {_ago(t - st[k]['t'])}")
    if st.get("inl_err"):
        bad.append("Пошук у чатах через @бота: " + str(st["inl_err"])[:80])
    if st.get("oq"):
        rows.append(f"📨 У черзі на надсилання: {len(st['oq'])}")
    rows.append("🤖 Автопости: " + ("⏸ вимкнені (/auto on)" if st.get("auto_off") else "⏸ зупинені, крім світла (/start_all)" if st.get("stop") else "увімкнені"))
    try:
        a = json.loads(bot.ALERT.read_text(encoding="utf-8"))
        if a.get("text") and datetime.datetime.fromisoformat(a["until"]) > now:
            rows.append(f"🔴 На сайті ваша смуга до {a['until'][11:16]} (/alert off)")
    except Exception:  # noqa: BLE001
        pass
    if st.get("chat_off"):
        rows.append(f"🔒 Чат закрито до {datetime.datetime.fromtimestamp(st['chat_off']['until'], bot.KYIV):%H:%M} (/chat on)")
    return ("⚠️ <b>Є проблеми</b>\n" + "\n".join("• " + html.escape(x) for x in bad) if bad else "✅ <b>Усе працює</b>") + "\n\n" + "\n".join(rows)


# ---------- the chat closed for a while (a spam raid, nobody to watch it) ----------
def chat_switch(st, chat, arg):
    import bot
    cid, off = bot._chat(), st.get("chat_off")
    m = re.fullmatch(r"(?:off|стоп|закрити)(?:\s+(\d{1,2}))?", arg)
    if not cid or not m and arg not in ("on", "відкрити"):
        bot.api("sendMessage", chat_id=chat, text=("🔒 Чат зараз закрито. Відкрити: /chat on" if off else "🔓 Чат відкритий.") +
                "\n\n/chat off — писати зможуть лише адміни, 2 години\n/chat off 8 — на 8 годин (до 12), потім відкриється сам\n/chat on — відкрити зараз",
                reply_markup=_btn(("🔓 Відкрити", "ad:m:chat_on") if off else ("🔒 Закрити на 2 години", "ad:m:chat_off")))
        return
    try:
        if not m:
            if off:
                _open(st, cid)
            bot.api("sendMessage", chat_id=chat, text="🔓 Чат відкрито, усі можуть писати.")
            return
        h = max(1, min(int(m[1] or 2), 12))
        p = off["p"] if off else {k: v for k, v in (bot.api("getChat", chat_id=cid).get("permissions") or {}).items() if k in PERMS}
        if not p.get("can_send_messages"):
            bot.api("sendMessage", chat_id=chat, text="Чат уже закрито в самому Telegram (Дозволи) — не чіпаю.")
            return
        until = time.time() + h * 3600
        bot.api("setChatPermissions", chat_id=cid, use_independent_chat_permissions=True, permissions={k: bool(v) and k in KEEP_OPEN for k, v in p.items()})
        st["chat_off"] = {"until": int(until), "p": p}
        bot.api("sendMessage", chat_id=chat, text=f"🔒 Чат закрито до {datetime.datetime.fromtimestamp(until, bot.KYIV):%H:%M}: пишуть лише адміни. Відкриється сам, раніше — /chat on")
    except Exception as e:  # noqa: BLE001
        bot.api("sendMessage", chat_id=chat, text=f"⚠️ Не вдалося: {_err(e)}")


def _open(st, cid):
    import bot
    bot.api("setChatPermissions", chat_id=cid, use_independent_chat_permissions=True, permissions=st["chat_off"]["p"])
    st.pop("chat_off", None)


def chat_reopen(st, now=None):
    """The regular job: the time is up. A failure is tried again in two minutes."""
    import bot
    import lively
    if (st.get("chat_off") or {}).get("until", 9e12) <= (now or time.time()):
        _open(st, bot._chat())
        lively.tell_owner("🔓 Час вийшов — чат знову відкритий.", disable_notification=True)


# ---------- entry points ----------
def private(st, chat, cmd, text):
    """→ True when it was one of the new commands."""
    import bot
    if cmd == "stan":
        bot.api("sendMessage", chat_id=chat, text=stan(st))
    elif cmd == "edit":
        edit(st, chat, text)
    elif cmd == "undo":
        undo(st, chat)
    elif cmd == "chat":
        chat_switch(st, chat, re.sub(r"^/chat(?:@\w+)?\s*", "", text).strip().lower())
    else:
        return admin_panel.private(st, chat, cmd, re.sub(r"^/\w+(?:@\w+)?\s*", "", text).strip())
    return True


def tap(st, cb):
    """The owner's buttons «ad:…»."""
    import bot
    bot.answer_cb(cb)
    if cb["from"]["id"] not in bot.admins():
        return
    _, act, k = cb["data"].split(":", 2)
    chat = cb["message"]["chat"]["id"]
    say = lambda t: bot.api("sendMessage", chat_id=chat, text=t)  # noqa: E731
    try:
        if act == "go":
            e = (st.get("apend") or {}).pop(k, None)               # taken out before posting: a second tap never posts twice
            if not e or time.time() - e["at"] > WAIT:
                say("Цей пост уже не чекає. Надішліть його ще раз.")
            else:
                bot.run_admin(st, chat, e["t"], e["p"], ok=True)
        elif act == "no":
            (st.get("apend") or {}).pop(k, None)
            say("Добре, нічого не змінюю.")
        elif act == "un":
            undo(st, chat, int(k))
        elif act == "um":
            unmute(bot._chat(), int(k))
            admin_panel.forgive(st, k)
            say("🔊 Знову може писати.")
        elif act == "ub":
            bot.api("unbanChatMember", chat_id=bot._chat(), user_id=int(k), only_if_banned=True)
            admin_panel.forgive(st, k)
            say("↩️ Розблоковано: людина може знову зайти в чат.")
        else:
            admin_panel.tap(st, cb, act, k)
    except Exception as e:  # noqa: BLE001
        say(f"⚠️ Не вдалося: {_err(e)}")


def menus():
    """The «/» lists: the owner's in private, the moderators' in the chat. Ordinary people do not see them."""
    import bot
    for scope, cmds in [({"type": "chat", "chat_id": a}, OWNER_MENU + bot.COMMANDS) for a in bot.admins()] + \
                       ([({"type": "chat_administrators", "chat_id": bot._chat()}, CHAT_MENU)] if bot._chat() else []):
        try:
            bot.api("setMyCommands", scope=scope, commands=[{"command": c, "description": d} for c, d in cmds])
        except Exception as e:  # noqa: BLE001
            print("bot: admin menu failed", str(e)[:80])
