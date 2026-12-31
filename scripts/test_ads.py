"""Paid advertising: switched off nobody sees anything; switched on — only what the owner put, marked «Реклама», not during an accident,
and no text promises «без реклами» any more. Run: python scripts/test_ads.py"""
import datetime
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ads  # noqa: E402
import bot  # noqa: E402
import citymenu  # noqa: E402
import viber  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
sent, vb = [], []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
bot.admins = lambda: {1}
bot.channel_name = lambda: "chan"
bot.redraw = lambda chat, mid, text, kb: sent.append(("redraw", {"chat_id": chat, "text": text, "reply_markup": kb}))
viber.post = lambda st, text, **k: vb.append(text) or True
ads.OUT = Path(tempfile.mkdtemp()) / "ads.json"
to = lambda c: [k["text"] for m, k in sent if m == "sendMessage" and k["chat_id"] == c]  # noqa: E731
at = lambda s: datetime.datetime.fromisoformat(s).replace(tzinfo=bot.KYIV)  # noqa: E731
GOOD = "Ремонт техніки\nПральні машини й холодильники, майстер приїде додому\n050 000 00 00"
st = {}


def say(uid, text):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid}, "from": {"id": uid}, "text": text, "message_id": 5})


def press(uid, data):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "from": {"id": uid}, "data": data, "message": {"chat": {"id": uid}, "message_id": 6}})


# what is in the repository now depends on the switch only
page = (ROOT / "index.html").read_text(encoding="utf-8")
assert ("ads_site.js" in page) == ads.ON
if not ads.ON:
    assert not (ROOT / "ads.json").exists()

# texts: what is taken and what is not
for t in (GOOD, "Доставка води\nПитна вода додому, Таврійський і Центр. Доставка щодня\nhttps://example.com/voda", "Курси англійської\nОнлайн, для дітей і дорослих\n+38 (050) 000-00-00"):
    assert ads.parse(t)[0], (t, ads.parse(t)[1])
for t in ("Ремонт", "Ремонт\nтекст без контакту\nпишіть нам", "Ремонт\nТекст\nhttp://example.com", "Ремонт\nТекст\njavascript:alert(1)", "Кредит онлайн\nГроші за 5 хвилин\nhttps://example.com",
          "Казино\nБонус\nhttps://example.com", "Магазин\nПриходьте в суботу\n0500000000", "Магазин\nвул. Перекопська 146\n0500000000", "Магазин\nПродаж генераторів, Перекопська 146\n0500000000",
          "Магазин\nТекст, дзвоніть 050 111 22 33\n0500000000", "Свічки\n🕯 Затишок\n0500000000", "Вікна\nВставимо скло після обстрілу, рознесло будинок\n0500000000", "Назва\n" + "довго " * 40 + "\n0500000000"):
    assert ads.parse(t)[0] is None, t
assert ads._href("050 000 00 00") == "tel:+380500000000" and ads._href("+38 (050) 000-00-00") == "tel:+380500000000"


def make(places=("am", "bot", "post"), text=GOOD):
    """An ad put by the owner through the bot; «site» is ticked from the start."""
    press(1, "rk:new"); say(1, text)
    i = str(st["rk"]["n"])
    for p in places:
        press(1, f"rk:p:{i}:{p}")
    press(1, f"rk:d:{i}:14"); press(1, f"rk:see:{i}"); press(1, f"rk:ok:{i}")
    return i


# another person gets nothing of it
say(5, "/reklama"); assert "rk" not in st and not any("Реклама" in x for x in to(5))
press(5, "rk:new"); assert "rk" not in st

# switched off: the owner can try everything, people see nothing
ads.ON = False
menu = citymenu.home(st, "h")[0]
say(1, "/reklama"); assert "вимкнено" in to(1)[0]
i = make(); assert "вимкнено" in to(1)[0] and st["rk"]["ads"][i]["s"] == "on"
e = st["rk"]["ads"][i]; d0 = datetime.date.fromisoformat(e["d0"]); assert set(e["p"]) == set(ads.PLACES) and (datetime.date.fromisoformat(e["d1"]) - d0).days == 13
e.update(d0="2027-02-01", d1="2027-02-14")              # Monday; the 14th is a holiday post
sent.clear()
ads.OUT.write_text("{}"); ads.run(st, at("2027-02-01T13:00"))
assert not ads.OUT.exists() and not sent and not vb and citymenu.home(st, "h")[0] == menu and ads.line(st, "am", at("2027-02-01T08:00")) == ""

# switched on
ads.ON = True
assert not ads.line(st, "am", at("2027-02-01T08:00")); e.pop("try")      # what was put for a trial does not come out by itself
run = lambda s: (sent.clear(), vb.clear(), ads.run(st, at(s)), len(to("@chan")))[-1]  # noqa: E731
mon = at("2027-02-01T08:00")
assert "<i>Реклама</i>" in ads.line(st, "am", mon) and "Реклама · " in ads.line(st, "bot", mon, plain=True) and "050 000 00 00" in ads.line(st, "am", mon)
assert ads.line(st, "am", at("2027-02-03T08:00"), plain=True) == "" and ads.line(st, "am", at("2027-02-03T08:00"))        # Wednesday: Viber asks for support
assert run("2027-02-01T09:00") == 0 and ads.OUT.exists()
x = json.loads(ads.OUT.read_text(encoding="utf-8"))["items"][0]; assert x["u"] == "tel:+380500000000" and x["to"] == "2027-02-14" and set(x) == {"id", "n", "t", "u", "c", "to"}
assert run("2027-02-01T13:00") == 1 and vb and to("@chan")[0].startswith("<i>Реклама</i>") and vb[0].startswith("<i>Реклама</i>")
assert run("2027-02-01T13:02") == 0 and run("2027-02-02T13:00") == 0 and run("2027-02-08T13:00") == 1 and run("2027-02-09T13:00") == 0
bot.AB_NOW = {"since": 1}; run("2027-02-10T13:00"); assert not ads.OUT.exists() and ads.line(st, "am", at("2027-02-10T08:00")) == ""; bot.AB_NOW = {}
run("2027-02-14T13:00"); assert not ads.OUT.exists()
press(1, "rk:stop"); assert ads.line(st, "am", at("2027-02-11T08:00")) == ""; press(1, "rk:go"); assert ads.line(st, "am", at("2027-02-11T08:00"))
run("2027-02-15T13:00"); assert not ads.OUT.exists() and "закінчилася" in to(1)[0]; run("2027-02-15T13:02"); assert not to(1)
# three in one place, the fourth is refused; they take turns; two posts a week for all
st.clear(); ids = [make() for _ in range(3)]
press(1, "rk:new"); say(1, GOOD); n4 = str(st["rk"]["n"]); press(1, f"rk:ok:{n4}"); assert "Уже 3" in to(1)[0] and st["rk"]["ads"][n4]["s"] == "draft"
for k, j in enumerate(ids):
    st["rk"]["ads"][j].update(d0="2027-02-01", d1="2027-02-28", n=f"Назва{k}")
assert len({re.search(r"Назва\d", ads.line(st, "am", at(f"2027-02-0{d}T08:00")))[0] for d in (1, 2, 3)}) == 3
assert sum(run(f"2027-02-0{d}T13:00") for d in range(1, 8)) == 2
press(1, f"rk:del:{ids[0]}"); assert ids[0] not in st["rk"]["ads"]
assert "rk" not in bot.seal(st) and bot.unseal(json.loads(json.dumps(bot.seal(st))))["rk"] == st["rk"]

# the switch itself, on a copy: it still fits the files of today
if "ads_site.js" not in page:
    tmp = Path(tempfile.mkdtemp())
    (tmp / "scripts").mkdir()
    for f in ads.TEXT_FILES + ("scripts/ads.py",):
        shutil.copy(ROOT / f, tmp / f)
    ads.switch(tmp)
    now_ = {f: (tmp / f).read_text(encoding="utf-8") for f in ads.TEXT_FILES + ("scripts/ads.py",)}
    assert now_["index.html"].count("ads_site.js") == 1 and "\nON = True\n" in now_["scripts/ads.py"]
    for f, t in now_.items():
        if f.endswith(".py"):
            compile(t, f, "exec")
print("ok")
