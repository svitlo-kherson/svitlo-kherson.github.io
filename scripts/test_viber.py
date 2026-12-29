"""The Viber channel mirror: plain text, «from» = the super admin, nothing before ON / without a token, announcements once each."""
import datetime, io, json, os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import viber
calls = []
class R(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False
def opener(req, timeout=0):
    body = json.loads(req.data)
    calls.append((req.full_url.rsplit("/", 1)[-1], body))
    if req.full_url.endswith("get_account_info"):
        return R(json.dumps({"status": 0, "members": [{"id": "A", "role": "admin"}, {"id": "S", "role": "superadmin"}]}).encode())
    return R(json.dumps({"status": 0}).encode())
assert viber.plain('<b>⚠️ Світло</b> &amp; <a href="https://x.ua/">сайт</a>\n<i>ok</i>') == "⚠️ Світло & сайт: https://x.ua/\nok"
assert viber.plain('<a href="https://x.ua/">https://x.ua/</a>') == "https://x.ua/"
st = {}
fb_calls = []
viber._fb = lambda st, text, picture=None, png=None: fb_calls.append((text, picture, png)) or True
os.environ.pop("VIBER_TOKEN", None)
assert viber.post(st, "x", opener=opener) is False and not calls          # no Viber token, but the independent Facebook mirror is attempted
assert len(fb_calls) == 1 and fb_calls[-1][0].startswith("x")
os.environ["VIBER_TOKEN"] = "tok"
viber.ON = False
assert viber.post(st, "x", opener=opener) is False and not calls          # Viber not switched on; Facebook still gets the post
assert len(fb_calls) == 2
viber.ON = True
assert viber.post(st, "<b>Привіт</b>", opener=opener) is True
assert len(fb_calls) == 3
m, b = calls[-1]
assert m == "post" and b["from"] == "S" and b["type"] == "text" and b["text"].startswith("Привіт") and viber.SITE in b["text"] and b["auth_token"] == "tok"
n = len(calls); viber.post(st, "ще", opener=opener)
assert [c[0] for c in calls[n:]] == ["post"]                                # the sender id is kept
assert "vb_from" not in st and '"S"' not in json.dumps(st)                  # … in memory only: bot.json is public
assert len(fb_calls) == 4
assert viber.post(st, "fallback", mirror_fb=False, opener=opener) is True and len(fb_calls) == 4  # picture fallback avoids a duplicate
def refused(req, timeout=0):
    return R(b'{"status":3}')
assert viber.post(st, "Viber unavailable", opener=refused) is False and len(fb_calls) == 5
os.environ.pop("VIBER_TOKEN", None)
assert viber.post_picture(st, "wide.jpeg", "card") is False and fb_calls[-1][1] == "wide.jpeg"  # Facebook picture works without Viber
os.environ["VIBER_TOKEN"] = "tok"
# announcements: the first call of the day remembers, a new one is posted once
now = datetime.datetime(2026, 12, 26, 9, 10)
news = {"date": "2026-12-26", "posts": [{"at": "07:00", "items": [{"subs": ["3.1", "6.2"], "from": "06:00", "to": "09:00"}]}]}
assert viber.announcements(st, news, now, opener=opener) == 0
news["posts"].append({"id": 8875, "at": "09:06", "items": [{"subs": ["1.1", "1.3", "4.1", "4.2", "4.3"], "from": "09:00", "to": "12:00"}]})
calls.clear()
assert viber.announcements(st, news, now.replace(minute=8), opener=opener) == 0 and not calls   # fresh: settles a few minutes
assert viber.announcements(st, news, now.replace(minute=13), opener=opener) == 1
t = calls[-1][1]["text"]
assert t.startswith("📢 ХМВА оголосила на сьогодні (о 09:06):\n\n🔌 З 09:00 до 12:00 — без світла:\nчерга 1 (підчерги 1.1, 1.3)\nчерга 4 (підчерги 4.1, 4.2, 4.3)"), t
assert viber.announcements(st, news, now.replace(minute=14), opener=opener) == 0               # once
# ХМВА edits the same post (27.12: 1.2 added) -> a short correction, not the whole announcement again
news["posts"][-1]["items"][0]["subs"] = ["1.1", "1.2", "1.3", "4.1", "4.2", "4.3"]
calls.clear()
assert viber.announcements(st, news, now.replace(minute=20), opener=opener) == 1
t = calls[-1][1]["text"]
assert t.startswith("✏️ ХМВА уточнила оголошення (09:06):") and "додано підчергу 1.2 — з 09:00 до 12:00" in t and "4.1" not in t, t
assert viber.announcements(st, news, now.replace(minute=25), opener=opener) == 0
news["posts"].append({"at": "22:30", "items": [{"subs": ["2.1"], "from": "23:00", "to": "24:00"}]})
assert viber.announcements(st, news, now.replace(hour=22, minute=40), opener=opener) == 0   # not at night
print("ok")
# 29.12: a correction of an outage that is already over is remembered but not posted; one that runs till midnight is
for frm, to, hour, want in (("12:00", "15:00", 21, 0), ("12:00", "15:00", 14, 1), ("21:00", "00:00", 21, 1)):
    for old, new in ((["2.2"], ["2.1", "2.2"]), (["2.1", "2.2"], ["2.2"])):
        mk = lambda s: {"date": now.date().isoformat(), "posts": [{"id": 9, "at": "11:43", "items": [{"subs": s, "from": frm, "to": to}]}]}
        st9 = {}
        viber.announcements(st9, mk(old), now.replace(hour=12), opener=opener)
        assert viber.announcements(st9, mk(new), now.replace(hour=hour, minute=1), opener=opener) == want, (frm, to, hour, new)
        assert viber.announcements(st9, mk(new), now.replace(hour=hour, minute=3), opener=opener) == 0

# an id saved before 29.12 is dropped from bot.json at the next load
import tempfile, bot as _b
_old, _b.STATE = _b.STATE, pathlib.Path(tempfile.mkdtemp()) / "bot.json"
_b.STATE.write_text('{"vb_from": "S", "vb": {"n": 1}}', encoding="utf-8")
_s = _b.load(); assert "vb_from" not in _s and _s["vb"] == {"n": 1}
_b.STATE = _old

# bot.vb_ann: the first day (no morning post in Viber yet) posts today's board once, by day only
import bot
pics = []
bot.vb_today_pic = lambda st, now, board="": pics.append(board)   # the picture itself: test_vbpic.py; never write into the repo from a test
bot._news = lambda: {"date": "2026-12-26", "posts": []}
bot.board_text = lambda now, st: "💡 <b>Світло в Херсоні — 26 грудня</b>\n\n<i>Оновлено о 14:12 · пост оновлюється сам</i>\n🔔 x"
posted = []
viber.post = lambda st, t, **k: posted.append(t) or True
st = {"board": {"d": "2026-12-26"}}
bot.vb_ann(st, datetime.datetime(2026, 12, 26, 14, 15, tzinfo=bot.KYIV))
# one morning picture post (its fallback text is the board without Telegram-only lines), no separate text post
assert not posted and len(pics) == 1 and "Світло в Херсоні" in pics[0] and "оновлюється сам" not in pics[0], (posted, pics)
bot.vb_ann(st, datetime.datetime(2026, 12, 26, 14, 20, tzinfo=bot.KYIV)); assert len(pics) == 1
st2 = {"board": {"d": "2026-12-26"}}
bot.vb_ann(st2, datetime.datetime(2026, 12, 26, 22, 15, tzinfo=bot.KYIV)); assert len(pics) == 1      # not at night
print("ok2")
