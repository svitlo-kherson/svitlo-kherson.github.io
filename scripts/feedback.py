"""«👍 Допомогло / 👎 Не те» under the bot's private answers (30.12.2026, chosen by the owner): which answers do not help.

Only a number per topic is kept (st["wk"], a new count every week, bot.json is public): not what the person wrote, not who pressed.
Nothing under the answers about danger, violence, health troubles and death: nobody is asked to rate those, and nothing about them is counted.
Buttons: fb_y_TOPIC, fb_n_TOPIC; fb_ok — the «thank you» that replaces them. The totals go to the owner in «Тиждень у цифрах»."""
import re

NAMES = {"addr": "Адреса й графік", "when_on": "Коли дадуть світло", "schedule": "Графік", "imp": "Що зі світлом у підчерзі", "city": "Світло в місті",
         "transport": "Транспорт", "water": "Вода", "heat": "Опалення", "gas": "Газ", "wx": "Погода", "fuel": "Пальне", "tar": "Тарифи", "rec": "Рецепти", "kal": "Календар", "rate": "Курс", "busy": "Не додзвонитися", "market": "Оренда, куплю"}
SILENT = {"smert", "poraneni", "invalidnist"}
_done = []                                             # (chat, message) of the last taps, in memory only: a double tap counts once


def name(topic):
    """The topic in words, None — there is no such topic (the data of a button can be made up)."""
    import helpme
    if topic in NAMES:
        return NAMES[topic]
    c = helpme.CASES.get(topic[3:]) if topic.startswith("hp_") else None
    if not c or c.get("hot") or topic[3:] in SILENT:
        return None
    return re.sub(r"^\W+", "", c["b"] or c.get("t") or "")


def add(topic, kb=None):
    """The keyboard of an answer with the two buttons at the end (a new object)."""
    rows = [list(r) for r in (kb or {}).get("inline_keyboard", [])]
    if name(topic):
        rows.append([{"text": "👍 Допомогло", "callback_data": f"fb_y_{topic}"}, {"text": "👎 Не те", "callback_data": f"fb_n_{topic}"}])
    return {"inline_keyboard": rows}


def tap(st, cb):
    import bot
    bot.answer_cb(cb)
    msg = cb["message"]
    chat, mid = msg["chat"]["id"], msg["message_id"]
    m = re.fullmatch(r"fb_([yn])_([\w-]+)", cb.get("data") or "")
    if not m or not name(m[2]) or (chat, mid, m[2]) in _done:
        return
    _done.append((chat, mid, m[2]))
    del _done[:-500]
    bot.bump(st, f"f{m[1]}_{m[2]}")
    rows = [r for r in (msg.get("reply_markup") or {}).get("inline_keyboard", []) if not any(str(b.get("callback_data", "")).startswith("fb_") for b in r)]
    try:
        bot.api("editMessageReplyMarkup", chat_id=chat, message_id=mid,
                reply_markup={"inline_keyboard": rows + [[{"text": "💛 Дякуємо!" if m[1] == "y" else "🙏 Дякуємо, врахуємо", "callback_data": "fb_ok"}]]})
    except Exception as e:  # noqa: BLE001
        print("bot: feedback buttons", str(e)[:80])
    if m[1] == "n":
        bot.api("sendMessage", chat_id=chat, disable_notification=True,
                text="Спробуйте написати інакше, кількома словами: <i>немає води</i>, <i>Перекопська 146</i>. Або оберіть тему: /kudy")


def week(c):
    """The part of «Тиждень у цифрах»: the totals and the answers that missed most often. c — the counters of the week."""
    got = {}
    for k, n in c.items():
        if k[:3] in ("fy_", "fn_") and isinstance(n, int) and name(k[3:]):
            got.setdefault(k[3:], [0, 0])[k[1] == "n"] += n
    if not got:
        return ""
    bad = sorted(((t, y, n) for t, (y, n) in got.items() if n), key=lambda x: (-x[2], x[1]))[:5]
    return (f"\n\n👍 Відповідь допомогла: <b>{sum(y for y, _ in got.values())}</b> · 👎 не те: <b>{sum(n for _, n in got.values())}</b>" +
            ("\nНайчастіше «не те»: " + "; ".join(f"{name(t)} — {n} з {y + n}" for t, y, n in bad) if bad else ""))
