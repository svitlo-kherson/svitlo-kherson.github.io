"""The post to pin: 30.12 from 14:00, once, each network its own text, one failing does not stop the other."""
import datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot, fb, json, pin_post, viber
links = json.loads((pathlib.Path(__file__).parent / "links.json").read_text(encoding="utf-8"))
assert all(links[k] in pin_post.FACEBOOK for k in ("viber", "channel", "chat")) and bot.JAR in pin_post.VIBER and bot.JAR in pin_post.FACEBOOK
out = []
viber.post = lambda st, t, **k: out.append(("v", t, k)) or True
fb.mirror = lambda st, t, *a, **k: out.append(("f", t, k)) or True
at = lambda h, m=0, d=30: datetime.datetime(2026, 12, d, h, m, tzinfo=bot.KYIV)
bot.AB_NOW = {}
st = {}
for t in (at(0, 5), at(13, 59), at(19), at(14, 0, 29), at(14, 0, 31)):
    bot.pin_post(st, t); assert not out, t
bot.pin_post({"auto_off": 1}, at(14)); assert not out
bot.AB_NOW = {"why": "official"}; bot.pin_post(st, at(14)); assert not out and "pin30" not in st
bot.AB_NOW = {}; bot.pin_post(st, at(15, 20))
assert [x[0] for x in out] == ["v", "f"] and out[0][1] == pin_post.VIBER and out[0][2] == {"mirror_fb": False} and out[1][1] == pin_post.FACEBOOK
assert st["pin30"] == {"viber": True, "fb": True}
bot.pin_post(st, at(15, 22)); assert len(out) == 2
def bad(*a, **k): raise OSError
viber.post = bad; st = {}; bot.pin_post(st, at(14)); assert st["pin30"] == {"viber": False, "fb": True} and len(out) == 3
print("pin post: all OK")
