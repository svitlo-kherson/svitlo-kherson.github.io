#!/usr/bin/env python3
"""Telegram bot «Світло Херсон»: people tell which підчерга has no light; the bot also keeps the chat clean.

Needs the repository secret TELEGRAM_TOKEN (bot token from @BotFather). Without it it only sleeps.

  bot.py wait SECONDS   answer people for SECONDS (long polling), then write reports.json and exit

How reports work
  * On the site the button «Повідомити, що немає світла» opens t.me/<bot>?start=off_3_2.
    The bot records it and thanks the person. In the bot people can also pick their підчерга by buttons.
  * One person counts once per підчерга per 30 minutes; at most 6 reports per person per hour (spam).
  * reports.json has only counts per підчерга for the last 30 minutes — no names, no ids.
  * bot.json keeps the last 3 hours of reports with a one-way hash instead of the Telegram id.

Chat moderation (when the bot is an admin of the group with «Delete messages»)
  * messages with links, @mentions of other channels, forwards from channels, or typical spam words
    from people who are not admins are deleted; «joined / left» service messages are deleted too.
"""
import datetime, hashlib, json, os, re, sys, time, urllib.parse, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
STATE, OUT, DATA = ROOT / "bot.json", ROOT / "reports.json", ROOT / "data.json"
KYIV = ZoneInfo("Europe/Kyiv")
SITE = "https://svitlo-kherson.github.io/"
TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
WINDOW = 30 * 60          # a report counts for 30 minutes
KEEP = 3 * 3600           # reports are forgotten after 3 hours
PER_HOUR = 6              # max reports from one person per hour
SPAM = re.compile(r"https?://|www\.|t\.me/|@\w{4,}|крипт|crypto|bitcoin|usdt|заробіт\w* від|заработ\w* от|інвест|инвест|казино|casino|ставк|18\+|інтим|интим|знайомств|знакомств", re.I)
OK_LINKS = re.compile(r"svitlo-kherson\.github\.io", re.I)


def api(method, **params):
    data = urllib.parse.urlencode({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)
                                   for k, v in params.items()}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{method}", data=data)
    with urllib.request.urlopen(req, timeout=70) as r:
        res = json.loads(r.read().decode())
    if not res.get("ok"):
        raise RuntimeError(res)
    return res["result"]


def subs():
    try:
        d = json.loads(DATA.read_text(encoding="utf-8"))
        return [s["id"] for q in d["queues"] for s in q["subs"]] or [str(q["q"]) for q in d["queues"]]
    except Exception:  # noqa: BLE001
        return []


def who(uid):
    return hashlib.sha256(f"{TOKEN[-12:]}:{uid}".encode()).hexdigest()[:16]


def load():
    try:
        st = json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        st = {}
    st.setdefault("offset", 0)
    st.setdefault("reports", [])
    return st


def sub_keyboard(prefix):
    ids = subs()
    rows, row = [], []
    for s in ids:
        row.append({"text": s, "callback_data": f"{prefix}_{s}"})
        if len(row) == 4:
            rows.append(row); row = []
    if row:
        rows.append(row)
    return {"inline_keyboard": rows}


def after_report(sub, off):
    head = (f"Дякуємо! Записали: у підчерзі {sub} немає світла."
            if off else f"Дякуємо! Записали: у підчерзі {sub} світло є.")
    tail = ("\n\nКоли кілька людей з однієї підчерги повідомляють одне й те саме, сайт показує це всім сусідам."
            f"\n{SITE}")
    btn = ([{"text": "💡 Світло вже є", "callback_data": f"on_{sub}"}] if off
           else [{"text": "🕯 Знову немає", "callback_data": f"off_{sub}"}])
    return head + tail, {"inline_keyboard": [btn, [{"text": "Інша підчерга", "callback_data": "pick"}]]}


def add_report(st, uid, sub, off):
    now = time.time()
    h = who(uid)
    mine = [r for r in st["reports"] if r["u"] == h]
    if sum(1 for r in mine if now - r["t"] < 3600) >= PER_HOUR:
        return False
    st["reports"] = [r for r in st["reports"] if not (r["u"] == h and r["s"] == sub and now - r["t"] < WINDOW)]
    st["reports"].append({"u": h, "s": sub, "off": bool(off), "t": int(now)})
    return True


def handle_private(st, msg):
    chat = msg["chat"]["id"]
    text = (msg.get("text") or "").strip()
    m = re.match(r"/start\s+(off|on)_(\d)(?:_(\d))?$", text)
    if m:
        sub = m.group(2) + (f".{m.group(3)}" if m.group(3) else "")
        if sub not in subs():
            api("sendMessage", chat_id=chat, text="Не знайшли таку підчергу. Оберіть свою:", reply_markup=sub_keyboard("off"))
            return
        if not add_report(st, msg["from"]["id"], sub, m.group(1) == "off"):
            api("sendMessage", chat_id=chat, text="Ви вже повідомили кілька разів за останню годину — дякуємо, цього досить 🙏")
            return
        t, kb = after_report(sub, m.group(1) == "off")
        api("sendMessage", chat_id=chat, text=t, reply_markup=kb)
        return
    if text.startswith("/site"):
        api("sendMessage", chat_id=chat, text="Сайт «Світло Херсон» — графік за вашою адресою: " + SITE)
        return
    api("sendMessage", chat_id=chat,
        text="Вітаємо! Це бот сайту «Світло Херсон».\n\nЯкщо у вас немає світла не за графіком — оберіть свою підчергу. "
             "Коли кілька сусідів повідомлять одне й те саме, сайт покаже це всім.\n\nСвою підчергу можна дізнатися на сайті: " + SITE,
        reply_markup=sub_keyboard("off"))


def handle_callback(st, cb):
    data = cb.get("data") or ""
    chat = cb["message"]["chat"]["id"]
    api("answerCallbackQuery", callback_query_id=cb["id"])
    if data == "pick":
        api("sendMessage", chat_id=chat, text="Оберіть підчергу, де немає світла:", reply_markup=sub_keyboard("off"))
        return
    m = re.match(r"(off|on)_([\d.]+)$", data)
    if not m or m.group(2) not in subs():
        return
    if not add_report(st, cb["from"]["id"], m.group(2), m.group(1) == "off"):
        api("sendMessage", chat_id=chat, text="Ви вже повідомили кілька разів за останню годину — дякуємо, цього досить 🙏")
        return
    t, kb = after_report(m.group(2), m.group(1) == "off")
    api("sendMessage", chat_id=chat, text=t, reply_markup=kb)


_admins = {}


def is_admin(chat, uid):
    got = _admins.get(chat)
    if not got or time.time() - got[0] > 600:
        try:
            got = (time.time(), {a["user"]["id"] for a in api("getChatAdministrators", chat_id=chat)})
        except Exception:  # noqa: BLE001
            got = (time.time(), set())
        _admins[chat] = got
    return uid in got[1]


def handle_group(msg):
    chat = msg["chat"]["id"]
    if msg.get("new_chat_members") or msg.get("left_chat_member"):
        try_delete(chat, msg["message_id"])
        return
    uid = (msg.get("from") or {}).get("id")
    if not uid or is_admin(chat, uid) or (msg.get("sender_chat") or {}).get("id") == chat:
        return
    text = (msg.get("text") or msg.get("caption") or "")
    ents = msg.get("entities") or msg.get("caption_entities") or []
    has_link = any(e.get("type") in ("url", "text_link", "mention") for e in ents)
    forwarded = bool(msg.get("forward_from_chat") or (msg.get("forward_origin") or {}).get("type") == "channel")
    if forwarded or ((has_link or SPAM.search(text)) and not OK_LINKS.search(text)):
        try_delete(chat, msg["message_id"])


def try_delete(chat, mid):
    try:
        api("deleteMessage", chat_id=chat, message_id=mid)
    except Exception:  # noqa: BLE001
        pass


def write_out(st, me):
    now = time.time()
    st["reports"] = [r for r in st["reports"] if now - r["t"] < KEEP]
    by = {}
    for r in st["reports"]:
        if now - r["t"] >= WINDOW:
            continue
        s = by.setdefault(r["s"], {"off": set(), "on": set(), "last": 0})
        s["off" if r["off"] else "on"].add(r["u"])
        s["last"] = max(s["last"], r["t"])
    out = {"bot": me, "window": WINDOW // 60, "subs": {
        k: {"off": len(v["off"]), "on": len(v["on"]),
            "last": datetime.datetime.fromtimestamp(v["last"], KYIV).strftime("%H:%M")}
        for k, v in sorted(by.items())}}
    old = None
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        pass
    if old != out:
        OUT.write_text(json.dumps(out, ensure_ascii=False) + "\n", encoding="utf-8")
    STATE.write_text(json.dumps(st, ensure_ascii=False) + "\n", encoding="utf-8")


def wait(seconds):
    end = time.time() + seconds
    if not TOKEN:
        time.sleep(max(0, seconds))
        return
    st = load()
    try:
        me = api("getMe").get("username", "")
    except Exception as e:  # noqa: BLE001
        print("bot: getMe failed", e)
        write_out(st, "")          # the site hides the «повідомити» button while the bot is down
        time.sleep(max(0, end - time.time()))
        return
    while True:
        left = int(end - time.time())
        if left <= 1:
            break
        try:
            ups = api("getUpdates", offset=st["offset"], timeout=min(50, left),
                      allowed_updates=["message", "callback_query"])
        except Exception as e:  # noqa: BLE001
            print("bot:", e)
            time.sleep(min(10, max(0, end - time.time())))
            continue
        for u in ups:
            st["offset"] = u["update_id"] + 1
            try:
                if "callback_query" in u:
                    handle_callback(st, u["callback_query"])
                elif "message" in u:
                    msg = u["message"]
                    if msg["chat"]["type"] == "private":
                        handle_private(st, msg)
                    elif msg["chat"]["type"] in ("group", "supergroup"):
                        handle_group(msg)
            except Exception as e:  # noqa: BLE001
                print("bot: update failed", e)
        if ups:
            write_out(st, me)
    write_out(st, me)


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "wait":
        wait(int(sys.argv[2]))
    else:
        print(__doc__)
