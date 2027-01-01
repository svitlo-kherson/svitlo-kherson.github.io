"""ХМВА announcement in Viber as a tall picture (27.12), also when the outage starts in a few minutes (1.01.2027); the picture
waits at most 8 minutes, 4 when the outage is near. Run: python scripts/test_vbannpic.py"""
import datetime, io, json, os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import viber  # noqa: E402
import bot  # noqa: E402

bad, calls, pics = [], [], []


class R(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


def opener(req, timeout=0):
    calls.append((req.full_url.rsplit("/", 1)[-1], json.loads(req.data)))
    if req.full_url.endswith("get_account_info"):
        return R(json.dumps({"status": 0, "members": [{"id": "S", "role": "superadmin"}]}).encode())
    return R(json.dumps({"status": 0}).encode())


os.environ["VIBER_TOKEN"] = "tok"
viber.ON = True
viber._fb = lambda *a, **k: None
pic = lambda text, tall, wide: pics.append((text, tall[:8], wide[:8])) or True
st = {}
now = datetime.datetime(2026, 12, 27, 17, 0)
news = {"date": "2026-12-27", "posts": [{"at": "07:00", "items": [{"subs": ["3.1"], "from": "06:00", "to": "09:00"}]}]}
viber.announcements(st, news, now, opener=opener, pic=pic)
news["posts"].append({"id": 9001, "at": "17:16", "items": [{"subs": ["1.1", "1.2", "1.3", "4.1", "4.2", "4.3"], "from": "18:00", "to": "21:00"}]})
calls.clear()
n = viber.announcements(st, news, now.replace(minute=23), opener=opener, pic=pic)
if n != 1 or len(pics) != 1 or [c for c in calls if c[0] == "post"] or pics[0][1] != b"\x89PNG\r\n\x1a\n" or "18:00 до 21:00" not in pics[0][0]:
    bad.append(("37 min ahead → picture", n, len(pics), calls))
# 20:54 for 21:00 (1.01.2027 it went without a picture) → the picture too, with a short wait
pics.clear(); calls.clear()
news["posts"].append({"id": 9002, "at": "20:41", "items": [{"subs": ["2.1"], "from": "21:00", "to": "24:00"}]})
n = viber.announcements(st, news, now.replace(hour=20, minute=54), opener=opener, pic=lambda *a: st.update(vb_pic={"late": 480}) or pic(*a))
if n != 1 or len(pics) != 1 or [c for c in calls if c[0] == "post"] or st["vb_pic"]["late"] != 240:
    bad.append(("6 min ahead → picture", n, pics, calls, st.get("vb_pic")))
# another picture on its way → wait for it, then a picture, not the text
pics.clear(); calls.clear()
news["posts"].append({"id": 9003, "at": "20:50", "items": [{"subs": ["5.1"], "from": "21:00", "to": "24:00"}]})
n = viber.announcements(st, news, now.replace(hour=20, minute=57), opener=opener, pic=pic)
st.pop("vb_pic")
m = viber.announcements(st, news, now.replace(hour=20, minute=59), opener=opener, pic=pic)
if (n, m, len(pics)) != (0, 1, 1) or [c for c in calls if c[0] == "post"]:
    bad.append(("waits for the other picture", n, m, pics, calls))
# right before 22:00 a picture could miss the last minute: the text at once
pics.clear(); calls.clear()
news["posts"].append({"id": 9004, "at": "21:46", "items": [{"subs": ["6.1"], "from": "22:00", "to": "24:00"}]})
n = viber.announcements(st, news, now.replace(hour=21, minute=53), opener=opener, pic=pic)
if n != 1 or pics or not [c for c in calls if c[0] == "post"]:
    bad.append(("21:53 → text", n, pics, calls))
# bot side: queued with an 8-minute limit, not when another picture waits
bot.vb_pic_queue = lambda st_, png, text, day, now_, prefix="", fb_png=None, **k: st_.update(vb_pic={"f": "x.jpeg", "t": text, "since": int(now_.timestamp())}) or True
s2 = {}
if not bot.vb_ann_pic(s2, "t", b"p", b"w", now) or s2["vb_pic"].get("late") != 480:
    bad.append(("queued with late=480", s2))
if bot.vb_ann_pic(s2, "t2", b"p", b"w", now):
    bad.append("a second picture must not replace the waiting one")
print("\n".join(map(str, bad)) or "viber announce picture: all OK")
sys.exit(1 if bad else 0)
