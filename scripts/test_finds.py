"""«Знахідка дня»: which photos pass, the sky, the block on the site, the post in its topic. Run: python scripts/test_finds.py"""
import datetime
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import finds as f  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
D = datetime.date


# ---------- the filter ----------
def photo(title="Дикий кабан у зимовому лісі.jpg", site="61-255-5031", lat=48.93, lon=25.87, lic="CC BY-SA 4.0", desc="{{uk|1=Дикий кабан у зимовому лісі. «Дача Галілея»}}", w=3000, h=2000, date="2016-02-02"):
    return {"title": "File:" + title, "coordinates": [{"lat": lat, "lon": lon}] if lat else [],
            "imageinfo": [{"width": w, "height": h, "mime": "image/jpeg", "extmetadata": {"LicenseShortName": {"value": lic}, "Artist": {"value": '<a href="//x">Byrdyak</a>'}}}],
            "revisions": [{"slots": {"main": {"content": f"{{{{Information\n|description={desc}{{{{UkrainianNaturalHeritageSite|{site}}}}}\n|date={date} 10:00:00\n"}}}]}


x, why = f.item(photo())
assert x == {"f": "Дикий_кабан_у_зимовому_лісі.jpg", "t": "Дикий кабан у зимовому лісі", "r": "Тернопільська область", "a": "Byrdyak", "l": "CC BY-SA 4.0", "m": 2}, (x, why)
for k in ({"site": "01-207-5012"}, {"site": "65-101-5001"}, {"site": "23-215-5001"}, {"site": "48-251-5002"}, {"site": "63-101-5001"}, {"lat": 46.6, "lon": 32.6}, {"lat": 44.8, "lon": 34.9}, {"lat": None},      # the front, the south, no place
          {"lic": "CC BY-NC 4.0"}, {"lic": "Fair use"}, {"w": 900, "h": 700}, {"w": 5000, "h": 1500}, {"w": 2000, "h": 3000}, {"title": "Дикий кабан у лісі.jpg", "date": "невідомо"},
          {"title": "DSC 1234.jpg", "desc": ""}, {"title": "Кабан.jpg", "desc": "{{uk|1=Чортківський район, кв. 29-74}}"}, {"title": "Лісовая тропа и волки.jpg", "desc": "{{ru|1=Лес}}"},
          {"desc": "{{uk|1=Вигляд лісу згори, знімок з квадрокоптера}}"}, {"desc": "{{uk|1=Старий бункер у зимовому лісі}}"}, {"desc": "{{uk|1=Залізничний міст через річку}}"}, {"desc": "{{uk|1=Братська могила у лісі}}"}):
    assert f.item(photo(**k))[0] is None, k
assert f.item(photo(title="Повзик звичайний 23.04.2023.jpg", desc="{{uk|1=Чистилівський заказник, Тернопільський район}}"))[0]["t"] == "Повзик звичайний"

assert f.item(photo(date="невідомо"))[0]["m"] == f.item(photo(date="2016-07-02"))[0]["m"] == 1      # «у зимовому лісі» is surer than the date
assert f.item(photo(title="Рододендронний світанок на горі.jpg"))[0] and f.item(photo(title="Вид з дрона на ліс.jpg"))[0] is None

# ---------- the photos that are already in the list ----------
d = f.load()
items = d["items"]
assert len(items) >= 740 and len({x["f"] for x in items}) == len(items)
for x in items:
    assert set(x) == {"f", "t", "r", "a", "l", "m"} and x["r"] in f.REGION.values() and f.LICENCE.fullmatch(x["l"]) and 1 <= x["m"] <= 12 and x["a"], x
    assert not f.BAD.search(x["t"] + " " + x["f"].replace("_", " ")) and not bot.war_kind({"text": x["t"]}, bot.topics()), x
    assert len(f.text(x, D(2027, 6, 22))) < 1000 and f.licence(x["l"]).startswith("https://creativecommons.org/licenses/by")

# ---------- the sky ----------
assert "Сьогодні новий місяць." in f.sky(D(2027, 1, 7)) and "Повний місяць буде 22 січня." in f.sky(D(2027, 1, 11))
assert f.day_minutes(D(2027, 6, 21)) in range(948, 954) and f.day_minutes(D(2026, 12, 21)) in range(512, 517)
for i in range(800):
    s = f.sky(D(2027, 1, 11) + datetime.timedelta(days=i))
    assert s.startswith("День триває ") and "None" not in s and len(s) < 160, s

# ---------- two years on the site (the owner: «минимум на 2 года»): nothing twice, the season is right on most days ----------
with tempfile.TemporaryDirectory() as tmp:
    f.FILE, f.PIC, f.INDEX, f.BOT = (Path(tmp) / n for n in ("finds.json", "find.jpg", "index.html", "bot.json"))
    f.save({"items": items})
    f.INDEX.write_text("a<!--FIND--><!--/FIND-->b", encoding="utf-8")
    f.BOT.write_text("{}", encoding="utf-8")
    jpg, asked = b"\xff\xd8" + b"0" * 9000, []
    fetch = lambda u: asked.append(u) or jpg  # noqa: E731
    f.collect = lambda *a, **k: 0
    f.print = lambda *a: None
    f.site(D(2027, 1, 10), fetch)
    assert not asked and f.INDEX.read_text(encoding="utf-8") == "a<!--FIND--><!--/FIND-->b"      # nothing before the day the owner chose
    f.site(D(2027, 1, 11), fetch)
    page = f.INDEX.read_text(encoding="utf-8")
    now = f.load()["day"]
    assert page.startswith("a<!--FIND--><div") and "img/find.jpg?2027-01-11" in page and "creativecommons.org" in page and "commons.wikimedia.org/wiki/File:" in page and f.PIC.exists() and len(asked) == 1
    f.site(D(2027, 1, 11), fetch)
    assert len(asked) == 1 and f.load()["day"] == now                       # once a day
    f.BOT.write_text(json.dumps({"fnd": {"no": [now["f"]]}}), encoding="utf-8")
    f.site(D(2027, 1, 11), fetch)
    assert f.load()["day"]["f"] != now["f"]                                 # the owner removed it: another one, and it never comes back

    def broken(u):
        raise OSError("429")
    page = f.INDEX.read_text(encoding="utf-8")
    f.site(D(2027, 1, 12), broken)
    f.site(D(2027, 1, 12), lambda u: b"<html>" * 2000)
    assert f.INDEX.read_text(encoding="utf-8") == page and f.load()["day"]["d"] == "2027-01-11"      # no network: yesterday's stays, the next run tries again
    seen, soon, other, far = {}, 0, 0, 0
    f.save(dict(f.load(), used={}))
    for i in range(1, 731):
        day = D(2027, 1, 11) + datetime.timedelta(days=i)
        f.site(day, fetch)
        g = f.load()["day"]
        m = next(x["m"] for x in items if x["f"] == g["f"])
        assert g["d"] == day.isoformat() and g["f"] != now["f"], g
        away = min((m - day.month) % 12, (day.month - m) % 12)
        other, far = other + (away > 1), max(far, away)
        soon += g["f"] in seen
        seen[g["f"]] = i
    assert not soon, soon
    assert other < 110, (other, far)
    print("різних фото за два роки:", len(seen), "не за сезоном:", other, far)

    # ---------- the post in the chat ----------
    sent, pics = [], []
    bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 9, "message_thread_id": 777}
    bot.send_photo = lambda chat, png, cap, **k: pics.append((chat, cap, k)) or {"message_id": 55}
    bot.admins, bot.AB_NOW, bot.answer_cb = lambda: {1}, False, lambda *a, **k: None
    at = lambda y, m, dd, h=15: datetime.datetime(y, m, dd, h, 5, tzinfo=bot.KYIV)  # noqa: E731
    st = {}
    f.site(D(2027, 1, 11), fetch)
    for t in (at(2026, 12, 30), at(2027, 1, 8), at(2027, 1, 11, 14), at(2027, 1, 11, 18), at(2027, 1, 12)):
        f.run(st, t)
    f.run({"auto_off": True}, at(2027, 1, 11))
    bot.AB_NOW = True
    f.run(st, at(2027, 1, 11))
    bot.AB_NOW = False
    assert not sent and not pics
    f.run(st, at(2027, 1, 11))
    f.run(st, at(2027, 1, 11, 16))
    assert [m for m, _ in sent] == ["createForumTopic", "sendMessage"] and len(pics) == 1 and pics[0][2]["thread"] == 777 and "Фото:" in pics[0][1]
    f.run(st, at(2027, 1, 13))
    assert len(pics) == 1                                                   # the site has no new photo yet
    f.site(D(2027, 1, 13), fetch)
    f.run(st, at(2027, 1, 13))
    assert len(pics) == 2 and [m for m, _ in sent].count("createForumTopic") == 1
    cb = {"id": "q", "from": {"id": 2}, "data": "fd:55", "message": {"chat": {"id": 1}, "message_id": 6}}
    sent.clear()
    bot.handle_callback(st, cb)
    assert not sent                                                         # only the owner
    bot.handle_callback(st, dict(cb, **{"from": {"id": 1}}))
    assert sent[0][0] == "deleteMessage" and st["fnd"]["no"] == [f.load()["day"]["f"]]

    def gone(*a, **k):
        raise RuntimeError("Bad Request: message thread not found")
    bot.send_photo = gone
    f.site(D(2027, 1, 15), fetch)
    f.run(st, at(2027, 1, 15))
    assert "tid" not in st["fnd"] and st["fnd"]["d"] == "2027-01-15"        # deleted by hand: a new topic next time

assert "<!--FIND-->" in (ROOT / "index.html").read_text(encoding="utf-8") and "fnd" not in bot.PRIVATE      # the site's script reads "fnd" without the key
assert "scripts/finds.py" in (ROOT / "scripts" / "save.sh").read_text(encoding="utf-8")
print("Знахідка дня: усе гаразд")
