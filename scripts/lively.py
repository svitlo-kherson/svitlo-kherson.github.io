"""The neighbours' chat talks (30.12.2026, points 8–10; the owner approved the texts). All of it is silent and rare:
- weekly_talk: Tuesday 18:00 — one kind question, Friday 18:00 — «Спасибі сусідові»; not during an accident, with /auto off or on holidays;
- «Порада тижня»: an admin answers a good tip in the chat with /porada → the author is asked → «Так» → the owner sees the post → only the
  owner's button puts it in the Telegram channel (the author agreed to the channel, so it is not copied to Viber or Facebook).
Tips wait in bot.json → "tip" (encrypted, see bot.PRIVATE): the text without phones, names and links, and the author's hash."""
import datetime
import html
import re
import time

ON = True
QUESTIONS = [
    "🍲 Який ваш найпростіший зимовий рецепт?",
    "🌱 Що росте у вас на підвіконні?",
    "📚 Яку книжку порадите сусідам?",
    "🧶 Що вмієте робити руками?",
    "🐾 Як звати вашого улюбленця і який у нього характер?",
]
THANKS = "💛 Хто вам допоміг цього тижня? Подякуйте сусідові тут — просто ім’я і за що. Без адрес і телефонів."
ASK = "Гарна порада! Можна показати її в каналі, без вашого імені?"
HEAD = "💡 <b>Порада тижня від сусідів</b>\n\n"
QUIET_DAYS = ("12-25", "12-31", "01-01")      # these days have their own posts
KEEP = 3 * 86400                              # an unanswered question to the author goes away


def weekly_talk(st, now=None):
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    drop_old(st, now.timestamp())
    chat, day = bot._chat(), now.date().isoformat()
    if not ON or not chat or st.get("auto_off") or bot.AB_NOW or now.weekday() not in (1, 4) or now.hour != 18:
        return
    tk = st.setdefault("tk", {})
    if tk.get("d") == day or day in bot.HOLIDAYS or day[5:] in QUIET_DAYS:
        return
    tk["d"] = day                             # before sending: never twice
    if now.weekday() == 4:
        text = THANKS
    else:
        text = QUESTIONS[tk.get("i", 0) % len(QUESTIONS)]
        tk["i"] = tk.get("i", 0) + 1
    bot.api("sendMessage", chat_id=chat, text=text, disable_notification=True)      # General
    bot.bump(st, "talk")


def drop_old(st, t):
    import bot
    for k, e in list((st.get("tip") or {}).items()):
        if t - e["at"] > (KEEP if e["s"] == "ask" else 14 * 86400):
            if e["s"] == "ask":
                bot.try_delete(e["c"], e["m"])
            st["tip"].pop(k)


def tell_owner(text, **k):
    import bot
    for a in bot.admins():
        try:
            bot.api("sendMessage", chat_id=a, text=text, **k)
        except Exception as e:  # noqa: BLE001
            print("bot: tip to the owner failed", str(e)[:80])


def porada(st, msg):
    """«/porada» in the chat. True — it was this command (the message is removed). Only from an admin, also an anonymous one."""
    import bot
    if not re.match(r"/porada(?:@\w+)?\s*$", (msg.get("text") or "").strip(), re.I):
        return False
    chat, uid = msg["chat"]["id"], (msg.get("from") or {}).get("id")
    if not ((msg.get("sender_chat") or {}).get("id") == chat or uid and bot.is_admin(chat, uid)):
        return False
    bot.try_delete(chat, msg["message_id"])
    src = msg.get("reply_to_message") or {}
    text = bot._excerpt(src.get("text") or src.get("caption") or "", 700)
    author = src.get("from") or {}
    why = ("Напишіть /porada у відповідь на повідомлення з порадою." if len(text) < 15 or src.get("forum_topic_created") else
           "Це повідомлення не від людини, спитати дозволу нема в кого." if not author.get("id") or author.get("is_bot") or src.get("sender_chat") else
           "У цьому повідомленні є те, чого у відкритих каналах не пишемо (безпека)." if bot.war_kind(src, bot.topics()) or bot.war_kind({"text": text}, bot.topics()) else
           "Про цю пораду вже питали." if any(e["src"] == src["message_id"] for e in (st.get("tip") or {}).values()) else "")
    if why:
        tell_owner("💡 /porada: " + why)
        return True
    k = str(src["message_id"])
    r = bot.api("sendMessage", chat_id=chat, text=ASK, disable_notification=True, reply_parameters={"message_id": src["message_id"]},
                **({"message_thread_id": src["message_thread_id"]} if src.get("is_topic_message") else {}),
                reply_markup={"inline_keyboard": [[{"text": "💛 Так", "callback_data": f"pr_y:{k}"}, {"text": "Ні", "callback_data": f"pr_n:{k}"}]]})
    st.setdefault("tip", {})[k] = {"t": text, "a": bot.who(author["id"]), "c": chat, "m": r["message_id"], "src": src["message_id"], "s": "ask", "at": int(time.time())}
    return True


def tap(st, cb):
    """The author's «Так / Ні» in the chat and the owner's «Опублікувати / Ні» in private."""
    import bot
    act, _, k = (cb.get("data") or "")[3:].partition(":")
    e, uid = (st.get("tip") or {}).get(k), cb["from"]["id"]
    if act in ("y", "n"):
        if not e or e["s"] != "ask":
            bot.answer_cb(cb)
        elif bot.who(uid) != e["a"]:
            bot.answer_cb(cb, text="Це питання до автора поради 🙂")
        else:
            bot.answer_cb(cb, text="Дякуємо! 💛" if act == "y" else "Добре, не показуємо.")
            bot.try_delete(e["c"], e["m"])
            if act == "n":
                st["tip"].pop(k)
                return
            e["s"] = "owner"
            tell_owner("Автор погодився. Так вийде в каналі:\n\n" + HEAD + html.escape(e["t"]),
                       reply_markup={"inline_keyboard": [[{"text": "📣 Опублікувати", "callback_data": f"pr_p:{k}"}, {"text": "✖ Не треба", "callback_data": f"pr_x:{k}"}]]})
        return
    if uid not in bot.admins() or not e or e["s"] != "owner":
        bot.answer_cb(cb, text="Уже вирішено.")
        return
    name = bot.channel_name()
    if act == "p" and name:
        e["s"] = "sent"                       # before sending: a second tap never posts twice
        try:
            r = bot.api("sendMessage", chat_id="@" + name, text=HEAD + html.escape(e["t"]), disable_notification=True)
        except Exception as ex:  # noqa: BLE001
            e["s"] = "owner"
            bot.answer_cb(cb, text="Не вийшло, спробуйте ще раз.")
            print("bot: tip post failed", str(ex)[:80])
            return
        said = f"✅ Опубліковано: https://t.me/{name}/{r['message_id']}"
        bot.bump(st, "tips")
    else:
        said = "Добре, не публікуємо."
    st["tip"].pop(k)
    bot.answer_cb(cb)
    bot.api("sendMessage", chat_id=cb["message"]["chat"]["id"], text=said)


# ---------- one time, 30.12.2026: the bot's subscribers are invited to the channel because of «Херсон сьогодні» (the owner approved the text) ----------
INVITE_DAYS = {"2026-12-30": (11, 19), "2026-12-31": (11, 15)}      # hours; after that the rest is not invited
INVITE = ("☀️ Щоранку в нашому каналі — «Херсон сьогодні»: світло, вода, транспорт і погода в одному короткому повідомленні.\n"
          "Без звуку й без спаму. Ваші сповіщення в боті лишаються як є.")
SLICE = 15                                    # seconds in one go: between the goes the bot answers people


def invite(st, now=None):
    """Each subscriber who is not in the channel gets one silent message, ever. The mark is put before sending: at worst someone is missed."""
    import bot
    now = now or datetime.datetime.now(bot.KYIV)
    a, b = INVITE_DAYS.get(now.date().isoformat(), (0, 0))
    name = bot.channel_name()
    if not a <= now.hour < b or st.get("auto_off") or bot.AB_NOW or not name or st.get("oq"):
        return
    t0, n, c = time.time(), 0, st.setdefault("invc", {"sent": 0, "in": 0, "no": 0})
    for h, e in list((st.get("sb") or {}).items()):
        if e.get("inv"):
            continue
        if time.time() - t0 > SLICE:
            break
        uid = bot._dec(e.get("c", ""))
        if not uid:
            continue
        try:
            there = (bot.api("getChatMember", chat_id="@" + name, user_id=uid) or {}).get("status") in ("member", "administrator", "creator", "restricted")
        except Exception as ex:  # noqa: BLE001
            if not re.search(r"not found|PARTICIPANT_ID_INVALID", str(ex), re.I):
                print("bot: invite check failed", str(ex)[:80])
                if "429" in str(ex):
                    break
                continue                      # not known: asked again in the next go
            there = False
        e["inv"] = e["chi"] = 1               # chi: the short line of channel_invite is not needed either
        n += 1
        if there:
            c["in"] += 1
            continue
        try:
            bot.api("sendMessage", chat_id=uid, text=INVITE, disable_notification=True,
                    reply_markup={"inline_keyboard": [[{"text": "📣 Відкрити канал", "url": f"https://t.me/{name}"}]]})
            c["sent"] += 1
        except Exception as ex:  # noqa: BLE001
            if "429" in str(ex):
                e.pop("inv")                  # refused, not delivered
                break
            c["no"] += 1
            if re.search(r"403|blocked|deactivated", str(ex), re.I):
                st["sb"].pop(h, None)         # the person stopped the bot
            else:
                print("bot: invite failed", str(ex)[:80])
    if n:
        bot.STATE.write_text(bot.json.dumps(bot.seal(st), ensure_ascii=False) + "\n", encoding="utf-8")     # a crash must not invite twice
        print("bot: invite", c)
