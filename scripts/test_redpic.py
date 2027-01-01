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
assert not vbs and not st2.get("vb_pic") and calls[-2] == ("deleteMessage", {"chat_id": "@svitlokherson", "message_id": 500}) and calls[-1][0] == "sendMessage"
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
bot.RED_ON = True

# 01.01.2027: an official accident message → ONE red post with its text, no plain copy before it
t0 = datetime.datetime(2027, 1, 1, 13, 51, tzinfo=bot.KYIV)
P = {"id": 10009039, "url": "https://t.me/yaroslavshanko/9039", "at": "13:49", "d": "2027-01-01", "kind": "power",
     "text": "💡 У громаді фіксуються перебої з електропостачанням через перевантаження електромережі.\n\nЗа потреби ви можете скористатися "
             "пунктами незламності. Адресу найближчого можна дізнатися за номером єдиного контакт-центру: 0800 101 102."}
BUS = {"id": 2, "url": "https://t.me/yaroslavshanko/9040", "at": "13:50", "d": "2027-01-01", "kind": "transport", "text": "Тролейбуси дочасно припиняють роботу."}
import json
def news_is(*city):
    nj = {"date": "2027-01-01", "posts": [], "city": list(city), "grid": []}
    (bot.ROOT / "news.json").write_text(json.dumps(nj, ensure_ascii=False), encoding="utf-8")
    bot._news = lambda: nj
news_is(P, BUS)
plain = []
bot.to_channel = lambda t, **k: plain.append(t) or ""
bot.notify_subs = lambda st, fresh, now: len(fresh)
bot.citymenu.fresh = lambda st, city, now: None
bot.topics = lambda: {"news": 18}
bot.links = lambda: {"chat": "https://t.me/thechat", "channel": "https://t.me/svitlokherson"}
def run(st, now):
    bot.acc_bar(st, now)
    bot.autopost(st, now)
    bot.ab_channel(st, now, send, photo)
calls.clear(); pics.clear(); vbs.clear()
st = {"auto": [], "reports": [], "web": []}
run(st, t0)
assert len(plain) == 1 and "Тролейбуси" in plain[0] and "перебої" not in plain[0], plain
assert len(pics) == 1 and "перевантаження електромережі" in pics[0][2] and 'yaroslavshanko/9039">джерело' in pics[0][2], pics[0][2]
assert st["vb_pic"]["red"] == "city" and "перевантаження електромережі" in st["vb_pic"]["t"] and not vbs
assert len(viber.plain(st["vb_pic"]["t"])) <= 768 and len(viber.plain(pics[0][2])) <= 900       # else Viber would drop the picture
assert calls[-1][0] == "forwardMessage" and calls[-1][1]["message_thread_id"] == 18
# the longest text and link still fit
long_ = {"id": 1, "at": "13:49", "d": "2027-01-01", "text": bot.city_text(dict(P, text="Без світла частина міста, працюють фахівці. " * 30), 300)}
a_ = dict(bot.AB_NOW, url="https://t.me/kherson_miskrada/123456")
assert len(viber.plain(bot.ab_viber_text(a_, long_))) <= 768, len(viber.plain(bot.ab_viber_text(a_, long_)))
assert len(viber.plain(bot.ab_post_text(a_, long_))) <= 900
# nothing twice; then a further official message: Telegram is edited, Viber/Facebook get one more red post
st.pop("vb_pic"); n = len(calls)
run(st, t0 + datetime.timedelta(minutes=2))
assert len(plain) == 1 and len(calls) == n and not st.get("vb_pic") and not vbs
news_is(P, BUS, dict(P, id=3, at="14:10", text="Перебої з електропостачанням у громаді тривають."))
run(st, t0 + datetime.timedelta(minutes=21))
assert len(plain) == 1 and len(pics) == 1 and calls[-1][0] == "editMessageCaption" and "тривають" in calls[-1][1]["caption"]
assert "тривають" in st["vb_pic"]["t"] and st["vb_pic"]["red"] == "city"
# the end: the post and its copy in the chat go away
calls.clear()
bot.AB_NOW = {}
bot.ab_channel(st, t0 + datetime.timedelta(minutes=30), send, photo)
assert [k.get("chat_id") for m, k in calls if m == "deleteMessage"] == ["@svitlokherson", "@thechat"], calls
bot.TRUTH = True                                # the rules that are live
# … and the channel is told, without a sound, the same words as Viber; once
ends = lambda: [k for m, k in calls if m == "sendMessage"]
assert len(ends()) == 1 and ends()[0]["disable_notification"] and ends()[0]["text"][0] in "ℹ✅", calls
bot.ab_channel(st, t0 + datetime.timedelta(minutes=32), send, photo); assert len(ends()) == 1
UP = {"why": "official", "at": "13:49", "at_date": "2027-01-01", "since": "13:51", "subs": []}
def begun(now):
    bot.AB_NOW = dict(UP)
    s_ = {}
    bot.ab_channel(s_, now, send, photo)
    s_.pop("vb_pic", None)                      # Viber got it
    calls.clear(); vbs.clear()
    return s_
s_ = begun(t0); bot.AB_NOW = {}; bot.AB_BACK[0] = 1
bot.ab_channel(s_, t0 + datetime.timedelta(hours=1), send, photo)
assert len(ends()) == 1 and len(vbs) == 1 and ends()[0]["text"].startswith("✅") and vbs[0].startswith("✅")
bot.AB_BACK[0] = 0
s_ = begun(t0); bot.AB_NOW = {}                 # no «відновлено»: nobody says that it is over
bot.ab_channel(s_, t0 + datetime.timedelta(hours=3), send, photo)
assert len(ends()) == 1 and ends()[0]["text"].startswith("ℹ️") and ends()[0]["text"] == vbs[0]
s_ = begun(t0); bot.AB_NOW = {}                 # at night: silence, then at 7:00
bot.ab_channel(s_, t0.replace(hour=23), send, photo); assert not ends() and not vbs
bot.ab_channel(s_, t0.replace(day=2, hour=7, minute=1), send, photo); assert len(ends()) == 1 and len(vbs) == 1
bot.ab_channel(s_, t0.replace(day=2, hour=7, minute=3), send, photo); assert len(ends()) == 1 and len(vbs) == 1
s_ = begun(t0); s_["auto_off"] = 1              # /auto off while the accident goes on: the post goes away, nobody says «over»
bot.ab_channel(s_, t0 + datetime.timedelta(hours=1), send, photo); assert not ends() and not vbs
s_ = begun(t0); bot.AB_NOW["since"] = "15:00"   # the next accident at once: a new red post, no «over»
bot.ab_channel(s_, t0.replace(hour=15), send, photo); assert not ends() and not vbs and s_["abp"]["since"] == "15:00"
bot.AB_NOW = {}
# no red post possible (the day's limit is spent; 22:30) → the plain text, nothing is lost
for kw, when, at_ in (({"abp": {"d": "2027-01-01", "n": 3}}, t0, "13:49"), ({}, t0.replace(hour=22, minute=30), "22:20")):
    plain.clear()
    news_is(dict(P, at=at_))
    run({"auto": [], "reports": [], "web": [], **kw}, when)
    assert len(plain) == 1 and "перебої" in plain[0], (kw, plain)
# «відновлено» is not an accident: a plain post, as before
plain.clear(); pics.clear()
news_is(dict(P, text="Електропостачання в Херсоні відновлено."))
run({"auto": [], "reports": [], "web": []}, t0)
assert len(plain) == 1 and not pics
print("red picture ok")
