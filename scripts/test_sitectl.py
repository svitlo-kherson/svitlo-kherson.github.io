"""«📌 Оголошення на сайті» and «🙈 Розділи сайту» of /admin (sitectl.py). Run: python scripts/test_sitectl.py"""
import datetime
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import sitectl as s  # noqa: E402

OWN, ANN, ROOT = 999, 5, s.FILE.parent
sent, bad = [], []
bot.api = lambda m, **k: (sent.append((m, k)), {"message_id": 100 + len(sent)})[1]
bot.admins = lambda: {OWN}
bot.topics = lambda: {}
bot.TOKEN = "123456789012:abc"
bot.greet = lambda chat, *a, **k: bot.api("sendMessage", chat_id=chat, text="hello")
s.FILE = Path(tempfile.mkdtemp()) / "site.json"
st = {"reports": [], "sb": {}}


def ok(name, cond):
    if not cond:
        bad.append(f"{name}: {[(m, str(k)[:300]) for m, k in sent][-3:]}")


def say(text, uid=OWN):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid, "type": "private"}, "message_id": 5, "from": {"id": uid, "first_name": "В"}, "text": text})


def press(data, uid=OWN):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "from": {"id": uid}, "data": data, "message": {"chat": {"id": uid, "type": "private"}, "message_id": 6}})


text = lambda: " ".join(k.get("text") or "" for _, k in sent)  # noqa: E731
btn = lambda: [b["callback_data"] for _, k in sent for r in (k.get("reply_markup") or {}).get("inline_keyboard", []) for b in r]  # noqa: E731

# ---- the announcement
say("/admin")
ok("both buttons are in the panel", {"ad:m:note", "ad:m:site"} <= set(btn()))
press("ad:m:note")
ok("asks for the text", "Напишіть текст" in text() and not s.FILE.exists())
say("Завтра <сайт> може\n\n\n\nпрацювати повільно")
ok("preview, nothing published", "Так буде" in text() and "&lt;сайт&gt; може\n\nпрацювати" in text() and not s.note() and {"ad:nt:1", "ad:nt:0", "ad:nt:no"} <= set(btn()))
ok("the draft is not in the open bot.json", "повільно" not in json.dumps(bot.seal(st), ensure_ascii=False))
press("ad:nt:3", ANN)
ok("only the owner", not s.note())
press("ad:nt:3")
n = s.note()
left = datetime.datetime.fromisoformat(n["until"]) - datetime.datetime.now(bot.KYIV) if n else datetime.timedelta()
ok("published for three days", n and n["t"] == "Завтра <сайт> може\n\nпрацювати повільно" and 2.9 < left.total_seconds() / 86400 < 3.1 and "Опубліковано" in text())
ok("no channel, no chat", all(k.get("chat_id", OWN) == OWN for _, k in sent))
press("ad:nt:3")
ok("a second tap does nothing", "не чекає" in text() and s.note() == n)
press("ad:m:note")
ok("shows what is on the site", "Зараз на головній" in text() and {"ad:nt:new", "ad:nt:off"} <= set(btn()))
press("ad:nt:new")
say("/plan")
ok("a command ends the waiting", "sn" not in st and "Пости на тиждень" in text())
press("ad:nt:new")
say("📞 Телефони")
ok("a menu button ends the waiting", "sn" not in st and "Так буде" not in text())
press("ad:nt:new")
say("а" * 301)
ok("too long: asked again", "301" in text() and st["sn"].get("w"))
say("Був прильот по вулиці")
ok("a warning about what we do not publish", "не публікуємо" in text())
press("ad:nt:no")
press("ad:nt:0")
ok("cancelled stays cancelled", s.note() == n)
say("/note Без строку")
press("ad:nt:0")
ok("until taken away", s.note()["t"] == "Без строку" and s.note()["until"] is None)
press("ad:nt:off")
ok("taken away", s.note() is None and "знято" in text())
press("ad:nt:new")
st["sn"]["w"] -= s.WAIT + 1
say("Ушакова 50")
ok("waits for half an hour", "Так буде" not in text() and "sn" not in st)
s.write({"note": {"t": "x", "at": "", "until": "2026-01-01T10:00+02:00"}, "hide": []})
ok("its time is over", s.note() is None)
say("/note чуже", ANN)
ok("people cannot", "Так буде" not in text())

# ---- the sections
press("ad:m:site")
ok("all keys have buttons", {f"ad:sh:{k}" for k in s.NAMES} <= set(btn()) and "видно все" in text())
press("ad:sh:retsepty")
press("ad:sh:quiz")
ok("hidden, the same message is redrawn", s.read()["hide"] == ["retsepty", "quiz"] and "Сховано: Рецепти, Питання дня" in text() and "ad:sh:all" in btn() and sent[-1][0].startswith("edit"))
press("ad:sh:retsepty", ANN)
press("ad:sh:svitlo")
ok("not by others, the light cannot be hidden", s.read()["hide"] == ["retsepty", "quiz"])
press("ad:sh:retsepty")
ok("back", s.read()["hide"] == ["quiz"])
say("/note Ще одне")
press("ad:nt:1")
ok("the announcement keeps the sections", s.read()["hide"] == ["quiz"] and s.note())
press("ad:sh:all")
ok("all back, the announcement stays", s.read()["hide"] == [] and s.note())

# ---- the site knows the same keys and every page reads them; the file is saved
js = (ROOT / "site.js").read_text(encoding="utf-8")
ok("keys in site.js", all(f"'{k}'" in js for k in s.NAMES) and re.search(r"PAGES=\[([^]]*)\]", js)[1].replace("'", "").split(",") == [k for k, _ in s.PARTS[1][1]])
ok("every page loads site.js", not [f.name for f in [*ROOT.glob("*.html"), *ROOT.glob("cherha/*.html")] if "site.js" not in f.read_text(encoding="utf-8")])
ok("saved", (ROOT / "scripts" / "save.sh").read_text(encoding="utf-8").count("site.json") >= 3)

print("\n".join(bad) if bad else "sitectl: all OK")
sys.exit(bool(bad))
