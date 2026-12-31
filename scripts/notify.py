#!/usr/bin/env python3
"""Telegram channel posts for the outage schedule.

Needs two repository secrets (Settings -> Secrets and variables -> Actions):
  TELEGRAM_TOKEN  - bot token from @BotFather
  TELEGRAM_CHAT   - the channel, e.g. @svitlo_kherson (the bot must be its admin)
Without them every command quietly does nothing.

  notify.py next [max]       print seconds to sleep until the next reminder (<= max)
  notify.py remind           post "in 30 minutes: off for queue N" when it's time
  notify.py changed OLD.json post the new schedule if the hours changed

No subscriber data is stored anywhere: people simply join the public channel.
tg.json only remembers which reminders were already posted.
"""
import datetime, json, os, sys, urllib.parse, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

import mova

ROOT = Path(__file__).resolve().parent.parent
DATA, STATE = ROOT / "data.json", ROOT / "tg.json"
KYIV = ZoneInfo("Europe/Kyiv")
SITE = "https://svitlo-kherson.github.io/"
LEAD = 30  # minutes before the change


def now():
    return datetime.datetime.now(KYIV)


def queues(path=DATA):
    return json.loads(Path(path).read_text(encoding="utf-8"))["queues"]


def m(t):
    h, mi = map(int, t.split(":"))
    return h * 60 + mi


def events(day):
    """{datetime: {"off": [q...], "on": [q...]}} for one calendar day (Kyiv)."""
    out = {}
    base = datetime.datetime.combine(day, datetime.time(), KYIV)
    for q in queues():
        for a, b in q["times"]:
            for kind, t in (("off", m(a)), ("on", m(b) % 1440)):
                at = base + datetime.timedelta(minutes=t)
                out.setdefault(at, {"off": [], "on": []})[kind].append(q["q"])
    return out


def upcoming():
    n = now()
    ev = {}
    for d in (n.date(), n.date() + datetime.timedelta(days=1)):
        ev.update(events(d))
    return sorted((t, e) for t, e in ev.items() if t > n and e["off"])


def creds():
    tok, chat = os.environ.get("TELEGRAM_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT", "").strip()
    return (tok, chat) if tok and chat else (None, None)


def send(text, silent=False):
    tok, chat = creds()
    if not tok:
        return False
    body = urllib.parse.urlencode({"chat_id": chat, "text": text, "parse_mode": "HTML",
                                   "disable_web_page_preview": "true",
                                   "disable_notification": "true" if silent else "false"}).encode()
    try:
        with urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", body, timeout=30) as r:
            ok = json.load(r).get("ok")
    except Exception as e:  # noqa: BLE001
        print("telegram: failed", getattr(e, "code", ""), str(e)[:200].replace(tok, "***"))
        return False
    print("telegram: sent" if ok else "telegram: not ok")
    return bool(ok)


def qlist(qs):
    qs = sorted(set(qs))
    return ", ".join(str(q) for q in qs) + (" черга" if len(qs) == 1 else " черги")


def hhmm(t):
    return "опівночі (00:00)" if (t.hour, t.minute) == (0, 0) else mova.ob(f"о {t:%H:%M}")


def state():
    try:
        return json.loads(STATE.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"sent": []}


def cmd_next(cap):
    if not creds()[0]:
        return print(cap)
    n = now()
    for t, _ in upcoming():
        w = (t - datetime.timedelta(minutes=LEAD) - n).total_seconds()
        if w > 20:
            return print(int(min(cap, w)))
    print(cap)


def cmd_remind():
    return  # the bot reminds each subscriber personally (remind_soon); a channel post every 30 min would be too pushy
    if not creds()[0]:
        return
    n, st = now(), state()
    for t, e in upcoming():
        left = (t - n).total_seconds() / 60
        if left > LEAD + 1:
            break
        key = t.strftime("%Y-%m-%d %H:%M")
        if key in st["sent"]:
            continue
        mins = max(1, round(left))
        lines = [f"⏰ <b>Через {mins} хв, {hhmm(t)}</b>",
                 f"🔴 Вимкнуть світло: <b>{qlist(e['off'])}</b>"]
        if e["on"]:
            lines.append(f"🟢 Увімкнуть: {qlist(e['on'])}")
        lines.append(f"\nСвою чергу дізнайтеся за адресою: {SITE}")
        night = n.hour >= 22 or n.hour < 7
        if send("\n".join(lines), silent=night):
            st["sent"] = (st["sent"] + [key])[-60:]
            STATE.write_text(json.dumps(st, ensure_ascii=False) + "\n", encoding="utf-8")


def cmd_changed(old_path):
    return  # the bot posts one calm note to the channel by day (gpv_changed)
    if not creds()[0]:
        return
    try:
        old = {q["q"]: q["times"] for q in queues(old_path)}
    except Exception:  # noqa: BLE001
        old = None
    new = queues()
    if old is not None and old == {q["q"]: q["times"] for q in new}:
        print("telegram: hours unchanged, nothing to post")
        return
    b24 = lambda b: "24:00" if b == "00:00" else b  # noqa: E731
    lines = ["📢 <b>Херсонобленерго змінило графік</b>", ""]
    for q in new:
        lines.append(f"<b>{q['q']} черга:</b> " + ", ".join(f"{a}–{b24(b)}" for a, b in q["times"]))
    lines.append(f"\nПеревірити свою адресу: {SITE}")
    send("\n".join(lines))


if __name__ == "__main__":
    a = sys.argv[1:] or ["next"]
    try:
        if a[0] == "next":
            cmd_next(int(a[1]) if len(a) > 1 else 900)
        elif a[0] == "remind":
            cmd_remind()
        elif a[0] == "changed":
            cmd_changed(a[1])
    except Exception as e:  # noqa: BLE001
        print("notify:", e)
        if a[0] == "next":
            print(a[1] if len(a) > 1 else 900)
    sys.exit(0)
