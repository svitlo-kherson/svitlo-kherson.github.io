"""The red picture on accident posts: Telegram (sent, edited, deleted), Viber/Facebook (queued, dropped), and the text when it fails."""
import datetime, io, sys, pathlib, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from PIL import Image
import bot, card
bot.TRUTH = False   # the rules before 30.12.2026, 21:49 (the switch stays); the new ones: test_truth.py
now = datetime.datetime(2026, 12, 30, 17, 5, tzinfo=bot.KYIV)
later = lambda m: now + datetime.timedelta(minutes=m)
ALL = [f"{q}.{k}" for q in range(1, 7) for k in (1, 2, 3)]
for a, size in ((("city", now), (1200, 675)), (("city", now, (), True), (900, 1323)), (("subs", now, ALL, True), (900, 1323)), (("subs", now, ["4.3"]), (1200, 675))):
    im = Image.open(io.BytesIO(card.render_alarm(*a)))
    assert im.size == size and im.getpixel((5, 5)) == (0xc6, 0x28, 0x28), (a, im.size)

calls, pics, vbs = [], [], []
def send(m, **k):
    calls.append((m, k)); return {"message_id": 900}
def photo(chat, png, caption="", reply_markup=None):
    pics.append((chat, png, caption, reply_markup)); return {"message_id": 500}
def broken(*a, **k):
    raise RuntimeError("Bad Request")
bot.channel_name = lambda: "svitlokherson"
bot.vb = lambda t, st=None, **k: vbs.append(t) or True
bot.bump = lambda st, k: None
import viber
viber.token = lambda: "x"
viber.ON = True
bot.ROOT = pathlib.Path(tempfile.mkdtemp())

# the city post: picture, pinned; the reason changes → the caption is edited; the end → deleted
OFF = {"why": "official", "at": "17:01", "since": "17:03", "subs": []}
bot.AB_NOW = dict(OFF)
st = {}
bot.ab_channel(st, now, send, photo)
assert len(pics) == 1 and pics[0][0] == "@svitlokherson" and "аварійні відключення" in pics[0][2] and st["abp"]["pic"] is True
assert [c[0] for c in calls] == ["pinChatMessage", "deleteMessage"] and calls[0][1]["message_id"] == 500, calls
assert not vbs and st["vb_pic"]["red"] == "city" and st["vb_pic"]["late"] == 480 and "зникне" not in st["vb_pic"]["t"]
assert (bot.ROOT / st["vb_pic"]["f"]).exists() and (bot.ROOT / st["vb_pic"]["fbf"]).exists()
bot.AB_NOW["at"] = "17:20"
bot.ab_channel(st, later(2), send, photo)
assert calls[-1][0] == "editMessageCaption" and "17:20" in calls[-1][1]["caption"] and calls[-1][1]["parse_mode"] == "HTML", calls[-1]
# it ends before Viber got the picture: neither the picture nor «✅»
st2 = __import__("copy").deepcopy(st)
bot.AB_NOW = {}
bot.ab_channel(st2, later(4), send, photo)
assert not vbs and not st2.get("vb_pic") and calls[-1] == ("deleteMessage", {"chat_id": "@svitlokherson", "message_id": 500})
assert "pic" not in st2["abp"]
# … and after Viber got it: «✅»
st.pop("vb_pic")
bot.ab_channel(st, later(60), send, photo)
assert len(vbs) == 1 and vbs[0].startswith("✅")
# a post made as text before this change is still edited as text
bot.AB_NOW = dict(OFF)
st = {"abp": {"d": "2026-12-30", "n": 1, "mid": 104, "since": "17:03", "txt": "old"}}
bot.ab_channel(st, now, send, photo)
assert calls[-1][0] == "editMessageText" and calls[-1][1]["message_id"] == 104
# … and painted red in place, once; then its caption is edited; a failure is tried twice, the text post stays
st = {"abp": {"d": "2026-12-30", "n": 1, "mid": 104, "since": "17:03", "txt": "old"}}
red = []
repaint = lambda chat, mid, png, caption="": red.append((chat, mid, caption))
n = len(calls)
bot.ab_channel(st, now, send, photo, repaint)
bot.ab_channel(st, later(2), send, photo, repaint)
assert len(red) == 1 and red[0][:2] == ("@svitlokherson", 104) and "17:01" in red[0][2] and st["abp"]["pic"] is True and len(calls) == n
bot.AB_NOW["at"] = "17:30"
bot.ab_channel(st, later(30), send, photo, repaint); assert calls[-1][0] == "editMessageCaption" and len(red) == 1
bot.AB_NOW = dict(OFF)
st = {"abp": {"d": "2026-12-30", "n": 1, "mid": 104, "since": "17:03", "txt": "old"}}
for k in range(4):
    bot.ab_channel(st, later(2 * k), send, photo, broken)
assert st["abp"]["tries"] == 2 and not st["abp"].get("pic") and calls[-1][0] == "editMessageText"
# the request itself: the picture is attached and named in «media»
reqs = []
real = bot._tg_open
bot._tg_open = lambda rq: reqs.append(rq) or {"ok": True, "result": {}}
bot.edit_photo("@x", 104, b"PNGDATA", "<b>a</b>")
bot._tg_open = real
assert reqs[0].full_url.endswith("/editMessageMedia") and b"attach://pic" in reqs[0].data and b'name="pic"' in reqs[0].data and b"PNGDATA" in reqs[0].data
# the picture is refused → the text; another picture waits for Viber → the text there, the waiting one stays
calls.clear(); vbs.clear()
st = {"vb_pic": {"f": "img/vb/ann.jpeg", "t": "x"}}
bot.ab_channel(st, now, send, broken)
assert calls[0][0] == "sendMessage" and st["abp"]["mid"] == 900 and st["abp"]["pic"] is False
assert len(vbs) == 1 and st["vb_pic"]["f"] == "img/vb/ann.jpeg"
# late in the evening Viber gets the text (vb_pic posts nothing after 22:00)
vbs.clear()
bot.ab_channel({}, now.replace(hour=21, minute=50), send, photo); assert len(vbs) == 1

# neighbours: «Світла немає не за графіком»
bot.AB_NOW = {}
bot._news = lambda: {"date": "2026-12-30", "posts": []}
bot._queues = lambda: [{"q": q, "times": []} for q in range(1, 7)]
bot.ended_recently = lambda sub, now=None: ""
bot.sched_now = lambda sub, now=None: ("on", "", "ann")
rep = lambda sub, n, t, off=True: [{"u": f"{sub}-{off}-{i}", "s": sub, "off": off, "t": int(t.timestamp())} for i in range(n)]
calls.clear(); vbs.clear(); pics.clear()
st = {"reports": rep("4.3", 20, now), "web": []}
bot.big_acc_channel(st, now, send, photo)
assert len(pics) == 1 and "4.3" in pics[0][2] and pics[0][3]["inline_keyboard"] and st["big"]["cur"]["pic"] is True and st["vb_pic"]["red"] == "subs"
st["reports"] += rep("5.2", 20, later(4))
bot.big_acc_channel(st, later(5), send, photo)
assert calls[-1][0] == "editMessageCaption" and "5.2" in calls[-1][1]["caption"]
st.pop("vb_pic")
st["reports"] = rep("4.3", 3, later(30), False) + rep("5.2", 3, later(30), False)
bot.big_acc_channel(st, later(30), send, photo)
assert "повернули" in calls[-1][1]["caption"] and len(vbs) == 1 and vbs[0].startswith("✅")
# all 18 підчерги: whatever goes under a picture fits even with «✅» added
items = [(s, 199, "") for s in ALL]
pics.clear(); calls.clear()
mid, pic = bot.red_send(send, "x", "subs", bot.big_text(items), now, photo=photo)
import re, html
assert not pic or len(html.unescape(re.sub(r"<[^>]+>", "", bot.tel_fix(bot.big_text(items, "18:00"))))) <= 1024
bot.RED_ON = False
assert bot.red_send(send, "x", "city", "t", now, photo=photo) == (900, False)
print("red picture ok")
