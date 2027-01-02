"""The picture over a city news post in Viber and Facebook: its words never say more than the official text, and the post goes out once."""
import datetime
import io
import json
import os
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from PIL import Image  # noqa: E402

import bot  # noqa: E402
import card  # noqa: E402
import city_card as c  # noqa: E402
import viber  # noqa: E402

T = lambda t: c.headline("transport", t)  # noqa: E731
CALM = "\n\nПлануйте свої пересування містом з огляду на цю інформацію. Про відновлення роботи тролейбусів повідомимо додатково."
SOME, ALL = "Зміни в роботі тролейбусів", "Тролейбуси тимчасово не ходять"
# real posts of December 2026 – January 2027
for text, want in (
        ("🚎 До уваги херсонців!\n\nНаразі тимчасово призупинено рух електротранспорту на 11-му маршруті.", "Тролейбус №11 тимчасово не ходить"),
        ("🚎 Зміни в роботі електротранспорту!\n\nРух тролейбусів на маршрутах №4 і №11 тимчасово призупинено.\n\nПрацюють 9-й та 12-й маршрути.", "Тролейбуси №4 і №11 тимчасово не ходять"),
        ("Наразі рух тролейбусів здійснюється за маршрутами N9 та N12.\n\n4-й та 11-й маршрути тимчасово не працюють.", "Тролейбуси №4 і №11 тимчасово не ходять"),
        ("Наразі рух тролейбусів здійснюється за трьома маршрутами - 9, 11 (зі збільшеним інтервалом) та 12.\n\nНа 4-му маршруті рух електротранспорту тимчасово призупинено.", "Тролейбус №4 тимчасово не ходить"),
        ("Наразі в місті тимчасово призупинено рух електротранспорту через знеструмлення контактної мережі.", ALL),
        ("Тролейбуси дочасно припиняють роботу через знеструмлення контактної мережі.", "Тролейбуси сьогодні закінчують раніше"),
        ("UPD: 🚎 Відновлено рух тролейбусів на 9-му та 12-му маршрутах.\n\nУ роботі - чотири одиниці електротранспорту.", "Тролейбуси №9 і №12 знову ходять"),
        ("🚎 Відновив роботу 9-й тролейбусний маршрут.\n\nВ роботі - дві одиниці електротранспорту.", "Тролейбус №9 знову ходить"),
        ("Увага - зміни в роботі електротранспорту!\n\nВідновлено рух на 11-му маршруті. Наразі працюють шість тролейбусів:\n\n🚎9 - 2\n🚎11 - 1", "Тролейбус №11 знову ходить"),
        ("Увага - зміни в роботі електротранспорту!\n\nНаразі в місті працюють чотири тролейбуси:\n\n🚎9 - 2\n🚎12 - 2.", SOME),
        # not certain: only the topic
        ("Призупинено рух тролейбусів на одному з маршрутів.", SOME),
        ("Призупинено рух тролейбусів, крім 11-го маршруту.", SOME),
        ("Завтра рух тролейбусів буде призупинено.", SOME),
        ("Відновлено рух тролейбусів. На 11-му маршруті рух призупинено.", SOME),
        ("Призупинено рух 3 тролейбусів.", SOME),
        ("Рух тролейбусів не припинено.", SOME),
        ("Призупинено рух тролейбусів та автобусів.", "Зміни в роботі транспорту"),
        ("Дякуємо водіям електротранспорту.", "Новина про транспорт")):
    assert T(text + CALM)[0] == want, (text, T(text + CALM))
for kind, text, want in (
        ("water", "Через аварію частина міста без водопостачання.", "Перебої з водою"),
        ("water", "Водопостачання відновлено.", "Воду повернули"),
        ("water", "Про відновлення водопостачання повідомимо додатково. Наразі водопостачання призупинено.", "Перебої з водою"),
        ("water", "Водопостачання відновлено частково.", "Новина про воду"),
        ("water", "Завтра водопостачання буде відсутнє.", "Новина про воду"),
        ("gas", "Мешканці трьох багатоповерхівок залишилися без газопостачання.", "Перебої з газом"),
        ("heat", "Теплопостачання відновлено.", "Опалення повернули"),
        ("power", "У громаді фіксуються перебої з електропостачанням.", "Перебої зі світлом")):
    assert c.headline(kind, text)[0] == want, (text, c.headline(kind, text))
print("ok words")

# the shape: Viber's frame, Facebook wide; the longest words fit
now = datetime.datetime(2027, 1, 2, 12, 55, tzinfo=bot.KYIV)
LONG = ("transport", "Тролейбуси №4, №9, №11, №12 і №14 тимчасово не ходять", "stop")
for its in ([LONG], [LONG, ("water", "Перебої з водою", "stop"), ("gas", "Газ повернули", "ok"), ("heat", "Новина про опалення", "")]):
    a, b = (Image.open(io.BytesIO(c.render(its, now, tall=x))) for x in (True, False))
    assert abs(a.height / a.width - card.VB) < .01 and b.size == (1200, 675)
print("ok shape")

# the whole way: one post in Telegram, one in Viber and Facebook; a waiting accident picture is not touched
bot.ROOT = pathlib.Path(tempfile.mkdtemp())
bot.STATE = bot.ROOT / "bot.json"
os.environ.update(VIBER_TOKEN="x", FB_PAGE_ID="1", FB_PAGE_TOKEN="t")
tg, pics, texts = [], [], []
bot.channel_name = lambda: "x"
bot.to_channel = lambda t, **k: tg.append((t, k.get("mirror", True))) or ""
bot.vb = lambda t, st=None, **k: texts.append(t) or True
bot.notify_subs = lambda *a, **k: 0
bot.citymenu.fresh = lambda *a, **k: None
bot.ab_takes = lambda *a: False
real = viber.post_picture
viber.post_picture = lambda st, url, t, **k: pics.append((url, t, k.get("fb_url"))) or True


def run(city, at=now):
    (bot.ROOT / "news.json").write_text(json.dumps({"date": "2027-01-02", "city": city}, ensure_ascii=False))
    st = {"auto": [], "vb_pic": {"red": "city"}}
    tg.clear(), pics.clear(), texts.clear()
    bot.autopost(st, at)
    return st


P = {"id": 1, "kind": "transport", "d": "2027-01-02", "at": "12:52", "url": "https://t.me/yaroslavshanko/9062",
     "text": "🚎 До уваги херсонців!\n\nНаразі тимчасово призупинено рух електротранспорту на 11-му маршруті."}
st = run([P])
assert len(tg) == 1 and tg[0][1] is False and len(st["vb_city"]) == 1 and not texts
bot.vb_city_pic(st, now, online=lambda u: False)
assert len(st["vb_city"]) == 1 and not pics
bot.vb_city_pic(st, now, online=lambda u: True)
assert "vb_city" not in st and st["vb_pic"] == {"red": "city"} and len(pics) == 1 and not texts
assert pics[0][0].endswith("img/vb/misto-1255-2027-01-02.jpeg") and pics[0][2].endswith("-fb.jpeg") and "11-му маршруті" in pics[0][1] and "9062" in pics[0][1]
st = run([P])
bot.vb_city_pic(st, now + datetime.timedelta(minutes=9), online=lambda u: False)
assert len(texts) == 1 and not pics and "vb_city" not in st                              # never came online: the text alone
# late in the evening — the text at once; two pictures wait together; long news fit under the picture, the links stay
st = run([dict(P, at="21:50")], now.replace(hour=21, minute=55))
assert tg[0][1] is True and "vb_city" not in st
W = [dict(P, id=i, kind=k, url=f"https://t.me/kherson_miskrada/{9000 + i}", text=f"{k} " + "Водопостачання в місті призупинено на час ремонту. " * 9) for i, k in enumerate(("transport", "water", "gas", "heat"))]
st = run(W)
q = st["vb_city"][0]
assert len(q["t"]) <= 768 and q["t"].count("https://t.me/") == 4 and len(q["ft"]) > 768, (len(q["t"]), q["t"])
# a broken picture never loses the post
bot.vb_pic_queue = lambda *a, **k: 1 / 0
st = run([P])
assert tg[0][1] is True and "vb_city" not in st
print("ok post")
