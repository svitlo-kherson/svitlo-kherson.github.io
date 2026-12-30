"""The one look (brand.py): avatars, the greeting, the colours of the buttons — and that a refused colour never costs a message."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import brand  # noqa: E402

for k in ("channel", "bot", "chat"):
    assert brand.avatar(k, 512).size == (512, 512)
assert brand.hello().size == (1280, 720)

kb = bot.paint(bot.MENU)
st = {b["text"]: b.get("style") for row in kb["keyboard"] for b in row}
assert st["🔌 Немає світла"] == "danger" and st["🗓 Мій графік"] == "primary" and st["❤️ Підтримати"] == "success", st
assert st["🏙️ Місто"] is None and "style" not in str(bot.MENU), "the menu itself must stay as it was"
assert bot.paint(None) is None and bot.paint({"remove_keyboard": True}) == {"remove_keyboard": True}

sent = []
def refuse(req, again=False):  # noqa: E302
    sent.append(req.data)
    if b"danger" in req.data:
        raise RuntimeError("HTTP 400: Bad Request: can't parse reply keyboard markup JSON object")
    return {"ok": True, "result": {"message_id": 1}}
bot._tg_open = refuse  # noqa: E305
assert bot.api("sendMessage", chat_id=1, text="x", reply_markup=bot.MENU) == {"message_id": 1} and len(sent) == 2
assert not bot.PAINT_ON and bot.api("sendMessage", chat_id=1, text="x", reply_markup=bot.MENU) and len(sent) == 3
bot.PAINT_ON, sent[:] = True, []
def other(req, again=False):  # noqa: E302
    sent.append(1)
    raise RuntimeError("HTTP 403: Forbidden: bot was blocked by the user")
bot._tg_open = other  # noqa: E305
try:
    bot.api("sendMessage", chat_id=1, text="x", reply_markup=bot.MENU)
    raise SystemExit("must fail")
except RuntimeError:
    assert len(sent) == 1 and bot.PAINT_ON
# ---- the greeting: the picture with the text under it (Telegram takes 1024 signs), the text alone if the picture did not go
import re  # noqa: E402
assert len(re.sub(r"<[^>]+>", "", bot.WELCOME)) <= 1000
pics, texts = [], []
bot.send_photo = lambda chat, png, caption="", reply_markup=None, name="": pics.append((caption, reply_markup))
bot.api = lambda m, **p: texts.append((m, p["text"]))
bot.greet(5)
assert pics == [(bot.WELCOME, bot.MENU)] and not texts
def broken(*a, **k):  # noqa: E302
    raise RuntimeError("no")
bot.send_photo = broken  # noqa: E305
bot.greet(5)
assert texts == [("sendMessage", bot.WELCOME)]
print("brand: all OK")
