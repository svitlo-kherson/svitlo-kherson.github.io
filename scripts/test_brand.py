"""The one look (brand.py): avatars, the greeting, the colours of the buttons — and that a refused colour never costs a message."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import re  # noqa: E402
import bot  # noqa: E402
import brand  # noqa: E402


def re_plain(t):
    return re.sub(r"<[^>]+>", "", t)


for k in ("channel", "bot", "chat"):
    assert brand.avatar(k, 512).size == (512, 512)
assert brand.hello().size == (1280, 720)
# ---- the holidays: 1 December – 14 January, both looks are drawn; the red accident picture never changes
import datetime  # noqa: E402
import card  # noqa: E402
D = datetime.date
assert [brand.festive(D(2026, 11, 30)), brand.festive(D(2026, 12, 1)), brand.festive(D(2027, 1, 14)), brand.festive(D(2027, 1, 15))] == [False, True, True, False]
real, seen = brand.festive, {}
for on in (False, True):
    brand.festive = lambda day=None, on=on: on
    seen[on] = [brand.avatar(k, 128).tobytes() for k in ("channel", "bot", "chat")] + [brand.hello().tobytes(), card.render_tomorrow()]
    seen["red", on] = card.render_alarm("city", datetime.datetime(2026, 12, 31, 13))
brand.festive = real
assert all(a != b for a, b in zip(seen[False], seen[True])) and seen["red", False] == seen["red", True]
# ---- the New Year post: the picture with the text under it, in the channel and the chat; refused — the text alone; no clear answer — not twice
K, was = bot.KYIV, (bot.channel_name, bot._chat, bot.vb, bot.vb_pic_queue)
bot.channel_name, bot._chat, bot.vb = (lambda: "kanal"), (lambda: "@chat"), (lambda *a, **k: True)
vbq, vbt = [], []
bot.vb, bot.vb_pic_queue = (lambda t, st=None, **k: vbt.append(t)), (lambda st, png, text, day, now, **k: vbq.append((png[:4], text, k)) or True)
def ny(photo, st=None):  # noqa: E302
    out = []
    bot.newyear_post({} if st is None else st, now=datetime.datetime(2026, 12, 31, 11, 5, tzinfo=K), send=lambda m, **k: out.append(k["chat_id"]) or {"message_id": 1}, photo=photo)
    return out
got = []  # noqa: E305
assert ny(lambda c, png, **k: got.append((c, k["caption"], png[:4])) or {"message_id": 1}) == []
assert [g[0] for g in got] == ["@kanal", "@chat"] and got[0][1] == bot.NY_TEXT and "цей чат" in got[1][1] and got[0][2] == b"\x89PNG"
assert len(re_plain(bot.NY_TEXT)) <= 1000
# Viber and Facebook: once, with a picture (768 signs is Viber's limit); another picture waits — the text alone
assert len(vbq) == 1 and not vbt and vbq[0][0] == b"\x89PNG" and vbq[0][2]["fb_png"] and len(re_plain(vbq[0][1])) <= 768
ny(lambda c, png, **k: {"message_id": 1}, {"vb_pic": {"f": "x"}}); assert len(vbq) == 1 and len(vbt) == 1
def no(e):  # noqa: E302
    def f(*a, **k):
        raise e
    return f
assert ny(no(RuntimeError("HTTP 400"))) == ["@kanal", "@chat"] and ny(no(TimeoutError())) == []  # noqa: E305
bot.channel_name, bot._chat, bot.vb, bot.vb_pic_queue = was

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
assert len(re_plain(bot.WELCOME)) <= 1000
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
