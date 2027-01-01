#!/usr/bin/env python3
"""official.py: amounts, numbers, headlines; two readings before a change; nothing lost when Telegram does not answer."""
import datetime
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import official as o  # noqa: E402

# ---------- reading ----------
ART = '<h1 class="x">Допомога</h1><div class="editor-content"><p>Виплата становить {} гривень на місяць для кожної родини, яка подала заяву вчасно.</p><a class="btn btn-print">друк</a>Читайте: 19 400 грн</div>'
assert o.sums(o.article(ART.format("11&nbsp;512"))) == [11512], "the amounts of other news are not read"
assert o.sums("100 тисяч гривень, 100 000 грн, 100 тис. грн, 5 млрд грн, 20 гривень, 2 878 ₴, у 2027 році") == [2878, 100000]
T = "лінія 0-800-505-201, +38 (099) 25-35-491, (044) 363-22-50; 15-48, 16-77"
assert all(o.has(n, T) for n in ("0800505201", "+380992535491", "+380443632250", "1548", "1677")) and not o.has("1545", T) and not o.has("0800505202", T)
assert not o.has("1545", "0 800 501 545") and not o.has("0800505201", "00800505201")
n = o.ours()
assert "0800503753" in n and "112" not in n and "3700" not in n

good = ("Уряд продовжив виплати допомоги на проживання для ВПО", "Індексація пенсій з 1 березня 2027 року", "У 2027 році розмір сукупного доходу сім’ї, який дає право на пільгу з оплати жит...",
        "Уряд запровадив зимову доплату 1 000 гривень")
bad = ("Фінансування пенсійних, страхових виплат та житлових субсидій і пільг на Херсонщині", "Пенсійний фонд України профінансував кошти на зимову підтримку за грудень", "На Буковині відкрили «Сімейну домівку»",
       "Статистичні дані щодо кількості сформованих", "Вчасне проходження фізичної ідентифікації – запорука отримання виплат у на...")
assert all(map(o.matters, good)) and not any(map(o.matters, bad)), [x for x in good if not o.matters(x)] + [x for x in bad if o.matters(x)]
assert o.said("Водоканал.\nУвага, змінився номер телефону диспетчерської: 066 111 22 33") and o.said("Запроваджено новий короткий номер гарячої лінії Уповноваженого\n1678")
assert not o.said("Змінити номер телефону для автентифікації в ЕСОЗ 2026") and not o.said("Тривала видача нового номеру газети «Новий день» 12-14") and not o.said("Телефон для довідок: 063 230 21 72")

PFU = '<a href="https://www.pfu.gov.ua/ks/1-menu/">Зразок форми письмового звернення</a>' + '<a href="https://www.pfu.gov.ua/ks/{}-x/"><div>{}</div> <div>31 Грудня 2026</div></a>'
assert o.headlines(PFU.format(7, good[0])) == [("https://www.pfu.gov.ua/ks/7-x/", good[0])]
assert o.headlines('<a href="/press-center/news/abc">Уряд змінив розмір допомоги</a>')[0][0] == "https://www.msp.gov.ua/press-center/news/abc"

# ---------- days ----------
WEB = {"sum": "2 000", "ukc": "0-800-505-201, 15-45", "head": "Семінар для працівників фонду", "id": 7, "post": "Просто новина міста", "pid": 5, "dead": False}


def get(u, w=WEB):
    if u == w["dead"]:
        raise OSError("down")
    if "t.me" in u:
        return (f'<div class="tgme_widget_message_wrap"><div class="tgme_widget_message" data-post="kherson_miskrada/{w["pid"]}"></div><div class="tgme_widget_message_text">{w["post"]}</div>'
                '<time datetime="2027-01-04T10:00:00+00:00"></time></div>')
    if u == o.UKC:
        return "<body>" + w["ukc"] + "</body>"
    if u in o.LISTS:
        return PFU.format(w["id"], w["head"])
    return ART.format(w["sum"])


d = {}
run = lambda day, **w: o.update(d, day, lambda u: get(u, WEB | w))  # noqa: E731
assert run("2027-01-01") == [] and run("2027-01-02") == [], "the first reading only remembers"
assert len(d["pages"]) == len(o.jobs())
one = next(u for u in o.cited() if "pfu" in u)
assert run("2027-01-03", sum="3 000") == [] and run("2027-01-03", sum="3 000") == [], "twice in one day is one reading"
x = run("2027-01-04", sum="3 000")
assert len(x) == len(o.cited()) and "Зникло: 2\u00a0000\u00a0₴" in x[0] and "З’явилося: 3\u00a0000" in x[0]
assert run("2027-01-05", sum="2 000") == [] and run("2027-01-06", sum="3 000") == [] and run("2027-01-07", sum="3 000") == [], "a slip of one day"
w = dict(sum="3 000", ukc="15-45")
assert run("2027-01-08", **w) == []
x = run("2027-01-09", **w); assert len(x) == 1 and "0800505201" in x[0] and "1545" not in x[0], x
assert run("2027-01-10", **w) == []
x = run("2027-01-10", **w, head=good[0], id=8); assert len(x) == 1 and good[0] in x[0], x       # the lists are read at one address each, the headline comes once
assert run("2027-01-11", **w, head=good[0], id=8) == []
x = run("2027-01-10", **w, post="Змінився номер телефону водоканалу: 066 111 22 33", pid=9); assert sum("зміну номера" in i for i in x) == len(o.CHANNELS) and len(x) == len(o.CHANNELS), x
# a page that does not open: silence for three weeks, then one line, and again silence
assert run("2027-01-12", **w, dead=one) == [] and run("2027-01-31", **w, dead=one) == []
x = run("2027-02-05", **w, dead=one); assert len(x) == 1 and one in x[0], x
assert run("2027-02-06", **w, dead=one) == [] and run("2027-02-07", **w) == [] and not d["mute"]
# a page that never opened at all is told too
d0 = d; d = {}
assert run("2027-01-01", dead=one) == [] and one not in d["pages"] and len(run("2027-01-25", dead=one)) == 1 and run("2027-01-26", dead=one) == []
d = d0
# a new quarter: water and the city's list, once
x = run("2027-04-01", **w); assert len(x) == 2 and "воду" in x[0] and o.CITY_LIST in x[1]
assert run("2027-04-02", **w) == []

# ---------- the message ----------
with tempfile.TemporaryDirectory() as tmp:
    o.OUT = pathlib.Path(tmp) / "official.json"
    o.OUT.write_text(json.dumps({"quarter": "2026-4"}), encoding="utf-8")
    at = lambda day, h: datetime.datetime(2027, 1, day, h, tzinfo=o.KYIV)  # noqa: E731
    sent, no = [], lambda t: False
    o.main([], at(1, 7), get, sent.append); assert "tried" not in o.OUT.read_text(encoding="utf-8"), "not at night"
    o.main([], at(1, 10), get, no); assert len(json.loads(o.OUT.read_text(encoding="utf-8"))["todo"]) == 2, "not delivered, kept"
    yes = lambda t: sent.append(t) or True  # noqa: E731
    o.main([], at(1, 13), get, yes); o.main([], at(1, 14), get, yes); o.main([], at(2, 10), get, yes)
    assert len(sent) == 1 and "воду" in sent[0] and not json.loads(o.OUT.read_text(encoding="utf-8"))["todo"]
    assert all(len(o.message(["x" * 300] * k)) < 4000 for k in (1, 12, 30))
print("official: ok")
