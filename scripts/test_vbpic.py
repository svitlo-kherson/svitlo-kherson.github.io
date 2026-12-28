"""Evening «Завтра» picture for Viber: queued into img/vb, posted when GitHub serves it, text alone if it never comes."""
import datetime, sys, pathlib, tempfile, os
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot, viber
K = bot.KYIV
tmp = pathlib.Path(tempfile.mkdtemp())
bot.ROOT = tmp
os.environ["VIBER_TOKEN"] = "x"
viber.ON = True
pics, texts = [], []
viber.post_picture = lambda st, url, t, **k: pics.append((url, t, k.get("thumb"))) or True
bot.vb = lambda t, st=None, **k: texts.append(t) or True
now = datetime.datetime(2026, 12, 26, 20, 3, tzinfo=K)
st = {}
(tmp / "img/vb").mkdir(parents=True)
(tmp / "img/vb/zavtra-2026-12-26.png").write_bytes(b"old")
import io
from PIL import Image
_b = io.BytesIO(); Image.new("RGB", (1280, 1040), "#ffd23f").save(_b, "PNG"); PNG = _b.getvalue()
bot.vb_pic_queue(st, PNG, "🌙 Завтра…", datetime.date(2026, 12, 27), now)
assert sorted(p.name for p in (tmp / "img/vb").iterdir()) == ["zavtra-2026-12-27-mini.jpeg", "zavtra-2026-12-27.jpeg"]   # old removed; JPEG only (Viber)
assert (tmp / "img/vb/zavtra-2026-12-27.jpeg").read_bytes()[:2] == b"\xff\xd8" and len((tmp / "img/vb/zavtra-2026-12-27-mini.jpeg").read_bytes()) <= 100_000
bot.vb_pic(st, now, online=lambda u: False); assert not pics and not texts and st.get("vb_pic")   # not online yet: wait
bot.vb_pic(st, now + datetime.timedelta(minutes=4), online=lambda u: True)
assert pics == [(bot.RAW + "img/vb/zavtra-2026-12-27.jpeg", "🌙 Завтра…", bot.RAW + "img/vb/zavtra-2026-12-27-mini.jpeg")] and "vb_pic" not in st
bot.vb_pic_queue(st, PNG, "🌙 Завтра2", datetime.date(2026, 12, 28), now)
bot.vb_pic(st, now + datetime.timedelta(minutes=31), online=lambda u: False)
assert texts == ["🌙 Завтра2"] and "vb_pic" not in st                                 # never came online: the text alone
# Viber limit: a long text is refused by post_picture → the text alone
import importlib; importlib.reload(viber)
viber.ON = True
assert viber.post_picture({}, "u.jpeg", "я" * 800) is False
assert viber.post_picture({}, "u.png", "ok") is False          # never a PNG: Viber shows it empty
print("ok")
# morning picture: no text fallback (the text was already posted at 07:00)
viber.post_picture = lambda st, url, t, **k: pics.append((url, t, k.get("thumb"))) or True
texts.clear(); pics.clear()
st = {}
bot.vb_pic_queue(st, PNG, "🖼 сьогодні", datetime.date(2026, 12, 27), now, prefix="sogodni", fallback=False)
bot.vb_pic(st, now + datetime.timedelta(minutes=31), online=lambda u: False)
assert not texts and "vb_pic" not in st
bot.vb_pic_queue(st, PNG, "🖼 сьогодні", datetime.date(2026, 12, 27), now, prefix="sogodni", fallback=False)
bot.vb_pic(st, now, online=lambda u: True)
assert pics and pics[-1][0].endswith("img/vb/sogodni-2026-12-27.jpeg")
print("ok morning")

# Facebook-only configuration can queue the same wide card without Viber being enabled.
os.environ.pop("VIBER_TOKEN", None)
os.environ["FB_PAGE_ID"], os.environ["FB_PAGE_TOKEN"] = "123", "token"
st = {}
bot.vb_pic_queue(st, PNG, "🌙 Facebook only", datetime.date(2026, 12, 29), now, fb_png=PNG)
assert st["vb_pic"].get("fbf", "").endswith("-fb.jpeg")
assert (tmp / st["vb_pic"]["fbf"]).is_file()
print("ok Facebook-only queue")

# Viber cuts the sides of a wide picture: its cards are tall (27.12)
import card as _card, datetime as _dt, io as _io
from PIL import Image as _Im
for _d, _n in ((_dt.date(2026, 12, 28), {}), (_dt.date(2026, 12, 27), {"next": {"date": "2026-12-27", "posts": [{"at": "09:26", "items": [{"subs": ["1.1", "1.2", "1.3"], "from": "09:00", "to": "12:00"}]}]}})):
    _im = _Im.open(_io.BytesIO(_card.render_tomorrow_tall(_d, None, _n, title="Сьогодні")))
    assert _im.width == 900 and _im.height >= 1.4 * _im.width, _im.size
print("ok tall")
