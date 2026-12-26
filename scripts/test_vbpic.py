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
viber.post_picture = lambda st, url, t, **k: pics.append((url, t)) or True
bot.vb = lambda t, st=None: texts.append(t) or True
now = datetime.datetime(2026, 12, 26, 20, 3, tzinfo=K)
st = {}
(tmp / "img/vb").mkdir(parents=True)
(tmp / "img/vb/zavtra-2026-12-26.png").write_bytes(b"old")
bot.vb_pic_queue(st, b"PNG", "🌙 Завтра…", datetime.date(2026, 12, 27), now)
assert [p.name for p in (tmp / "img/vb").iterdir()] == ["zavtra-2026-12-27.png"]      # the old one is removed
bot.vb_pic(st, now, online=lambda u: False); assert not pics and not texts and st.get("vb_pic")   # not online yet: wait
bot.vb_pic(st, now + datetime.timedelta(minutes=4), online=lambda u: True)
assert pics == [(bot.RAW + "img/vb/zavtra-2026-12-27.png", "🌙 Завтра…")] and "vb_pic" not in st
bot.vb_pic_queue(st, b"PNG", "🌙 Завтра2", datetime.date(2026, 12, 28), now)
bot.vb_pic(st, now + datetime.timedelta(minutes=31), online=lambda u: False)
assert texts == ["🌙 Завтра2"] and "vb_pic" not in st                                 # never came online: the text alone
# Viber limit: a long text is refused by post_picture → the text alone
import importlib; importlib.reload(viber)
viber.ON = True
assert viber.post_picture({}, "u.png", "я" * 800) is False
print("ok")
# morning picture: no text fallback (the text was already posted at 07:00)
viber.post_picture = lambda st, url, t, **k: pics.append((url, t)) or True
texts.clear(); pics.clear()
st = {}
bot.vb_pic_queue(st, b"PNG", "🖼 сьогодні", datetime.date(2026, 12, 27), now, prefix="sogodni", fallback=False)
bot.vb_pic(st, now + datetime.timedelta(minutes=31), online=lambda u: False)
assert not texts and "vb_pic" not in st
bot.vb_pic_queue(st, b"PNG", "🖼 сьогодні", datetime.date(2026, 12, 27), now, prefix="sogodni", fallback=False)
bot.vb_pic(st, now, online=lambda u: True)
assert pics and pics[-1][0].endswith("img/vb/sogodni-2026-12-27.png")
print("ok morning")
