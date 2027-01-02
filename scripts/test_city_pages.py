"""City pages (voda, transport, robota, vyplaty, telefony) and the vacancies of the recruiters' channel. Run: python scripts/test_city_pages.py"""
import datetime
import json
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import city_pages as c  # noqa: E402
import misto  # noqa: E402
import news  # noqa: E402
import seo_day  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
T, Y = "2026-12-30", "2026-12-29"
TR = {"bus": ["3", "4"], "trol": ["9"], "nb": 35, "nt": 7, "url": "https://t.me/x/1", "at": "08:30", "d": T}
JOB = {"org": "КП «Парки»", "title": "водій <b>", "pay": "20 000 грн", "id": 1, "url": "https://t.me/robotaKS/1", "d": T}
NJ = {"date": T, "city": [], "transport": TR, "jobs": [JOB, dict(JOB, id=2, src="rk", title="швачка")]}
P = c.build(NJ, T)
assert set(P) == {"voda", "transport", "robota", "vyplaty", "telefony", "oholoshennia", "retsepty", "taryfy", "teplo", "haz", "svitlo", "lift"}
import city_look  # noqa: E402
assert all((ROOT / f"img/skyline-{x}.svg").exists() for x in "ndx") and all(city_look.SKYLINE in t for t in P.values()), "node scripts/skyline.js"
XM = (ROOT / "index.html").read_text(encoding="utf-8")
for x in "ndx":      # the holiday header with the city Christmas tree
    assert f"skyline-{x}-ny.svg" in XM and (ROOT / f"img/skyline-{x}-ny.svg").exists() and (x == "x" or f"skyline-{x}-ny.svg" in city_look.CSS), x
sm, sw, save = seo_day.sitemap(datetime.date(2026, 12, 30)), (ROOT / "sw.js").read_text(encoding="utf-8"), (ROOT / "scripts/save.sh").read_text(encoding="utf-8")
for k, t in P.items():
    assert f"/{k}.html</loc>" in sm and k in re.search(r"\(privacy\|[^)]*\)", sw)[0] and f"{k}.html" in save and (ROOT / f"{k}.html").exists(), k
    ids = re.findall(r' id="([^"]+)"', t)
    assert len(ids) == len(set(ids)) and all(h in ids for h in re.findall(r'href="#([^"]+)"', t)), k
    assert t.count("<h1>") == 1 and 'href="./"' in t and len(re.search(r'name="description" content="([^"]+)"', t)[1]) <= 170, k
    assert not re.search(r"(?:вул|просп)\. |укритт|пункт\w* незламності", re.sub(r"<style>.*?</style>", "", t, flags=re.S), re.I), k      # no addresses, no gathering places

# the old postcard at the bottom: one for every page, a real picture, three places to look at, a guess with a source
OP = json.loads((ROOT / "old-places.json").read_text(encoding="utf-8"))
assert {x["k"] for x in OP} >= set(P) - {"teplo", "haz", "svitlo", "lift"} | {"misto"} and len({x["k"] for x in OP}) == len(OP) and len({x["f"] for x in OP}) == len(OP)
for f in ROOT.glob("*.html"):
    h = f.read_text(encoding="utf-8")
    assert 'content="notranslate"' in h, f.name
    assert 'id="bar"' in h or f.name in ("index.html", "404.html"), f.name
CITY = json.loads((ROOT / "scripts/rubrics.json").read_text(encoding="utf-8"))["city"]
for day in (datetime.date(2026, 12, 31), datetime.date(2028, 6, 1)):
    st, pages = misto.stories({"city": CITY}, day), misto.build(day)
    assert len(st) > 20 and len({x[0] for x in st}) == len(st) == len({x[2] for x in st}) + 0, [x[2] for x in st]
    for href, pic, *_ in st:
        pg, an = href.split("?")[0].split("#")[0], href.split("#")[1]
        assert (ROOT / pic).exists() and f'id="{an}"' in pages[pg != "misto.html"], href
# a picture in every story, those of the future too; free licence, author and page named; light files
assert set(misto.PICS) == {str(i) for i in range(len(CITY))}, "a story without a picture: scripts/story_pics.json"
for i, x in misto.PICS.items():
    assert (ROOT / x["f"]).stat().st_size < 130_000 or x["f"].startswith("img/old/"), x["f"]
    assert (ROOT / x["f"]).exists() and x["c"] and x["a"] and x["u"].startswith("https://commons.wikimedia.org/wiki/File:"), i
assert all(re.findall(r'<article id="city-\d+">(?!<figure class="pic">)', t) == [] and 'id="city-' in t for t in misto.build(datetime.date(2028, 6, 1)))
assert len(OP) % 2, "the button goes by eight, an even number of records would hide some"
for x in OP:
    assert (ROOT / f"img/old/{x['f']}.jpg").exists() and len(x["z"]) == 3 and 0 <= x["ok"] < len(x["a"]) == 3 and x["src"].startswith("https://") and x["page"].startswith("https://commons.wikimedia.org/"), x["k"]
    assert all(len(z["b"]) <= 11 and 0 <= z["x"] <= 100 and 0 <= z["y"] <= 100 and 1 < z["s"] <= 4 for z in x["z"]), x["k"]
assert not any('id="old-k"' in t for t in P.values()) and pages[0].count('id="old-k"') == 1, "the old postcard lives only in «Наш Херсон»"
assert all(t.index('<nav class="city"') > t.index("<h2") for t in P.values()), "the menu of pages stands below the content"

# the living picture at the bottom: a scene and words for every page, and city-live.js is built from the present sources
LIVE = (ROOT / "city-live.js").read_text(encoding="utf-8")
assert (ROOT / "scripts/live_scenes.js").read_text(encoding="utf-8") in LIVE, "node scripts/live.js"
assert all(f"LS.{k} = " in LIVE and f"LSAY.{k} = " in LIVE for k in [*P, "misto"]) and all(f'data-s="{k}"' in t and "city-live.js" in t for k, t in P.items())
# the living Kherson above and below on every page, each its own scene (31.12, the owner)
_S = {f.name: re.findall(r'id="fsc" data-s="(\w+)"', f.read_text(encoding="utf-8")) for f in ROOT.glob("*.html") if f.name != "index.html"}
assert all(len(s) == 1 for s in _S.values()) and len({s[0] for s in _S.values()}) == len(_S), _S
assert all(f"LS.{s[0]} = " in LIVE and f"LSAY.{s[0]} = " in LIVE for s in _S.values()) and all('class="skl"' in (ROOT / f).read_text(encoding="utf-8") for f in _S)
assert all(re.search(rf"^    {re.search(r'<body class="k-(\w+)', (ROOT / f).read_text(encoding='utf-8'))[1]}: \(N, C", LIVE, re.M) for f in _S), "a passer-by of its own: CAST in live_head.js"
_i = (ROOT / "index.html").read_text(encoding="utf-8")
assert all(_i[_i.index(a):_i.index("\n", _i.index(a))] in LIVE for a in ("const NWT=[", "const fsRak=", "const fsBus=", "const FSC=[")), "node scripts/live.js"

# water: «немає» only when the news of today is there; no strikes; an old day is named
assert "Повідомлень про перебої немає" in P["voda"] and "Повідомлень про перебої немає" not in c.build(dict(NJ, date=Y), T)["voda"]
w = {"id": 5, "url": "https://t.me/x/5", "at": "10:05", "d": T, "kind": "water", "text": "Внаслідок обстрілу пошкоджено насосну. Без води Таврійський мікрорайон."}
t = c.build(dict(NJ, city=[w]), T)["voda"]
assert "Без води Таврійський" in t and "обстріл" not in t and "https://t.me/x/5" not in t and "без світла" not in t, t
# transport: yesterday's routes never pass for today's; the newest change is on top
assert "Маршрути на 30 грудня" in P["transport"]
t = c.build(dict(NJ, transport=dict(TR, d=Y)), T)["transport"]
assert "Маршрути за 29 грудня" in t and "Маршрути на" not in t
u = [{"id": i, "url": "https://t.me/x/7", "at": at, "d": T, "kind": "transport", "text": tx} for i, at, tx in ((7, "09:09", "Рух призупинено."), (8, "09:37", "UPD: 🚎Відновлено рух №9."))]
t = c.build(dict(NJ, city=u), T)["transport"]; assert "<p>Відновлено рух №9.</p>" in t and "призупинено" not in re.sub(r"<script>.*?</script>", "", t, flags=re.S)
# the picture and the tiles say no more than the news: a trolleybus that stands is grey
tr = lambda *x: c.build(dict(NJ, city=[dict(u[0], at=a, text=b) for a, b in x]), T)["transport"]  # noqa: E731
STAND = "Тимчасово призупинено рух електротранспорту. Про відновлення роботи тролейбусів повідомимо додатково."
assert 'class="r t off"' in tr(("09:56", STAND)) and "Рух призупинено, повідомлення ХМВА" in tr(("09:56", STAND))
for x in (tr(("09:56", STAND), ("11:00", "Рух тролейбусів відновлено.")), tr(("08:00", STAND)), tr(("09:00", "Автобус №3 їде в об’їзд.")), P["transport"]):
    assert 'class="r t off"' not in x
# «Відновлено на 9-му та 12-му»: the others stay grey, «4 одиниці» is not route 4
b = c.build(dict(NJ, transport=dict(TR, trol=["4", "9", "11", "12"]), city=[dict(u[0], at="13:33", text="Відновлено рух тролейбусів на 9-му та 12-му маршрутах. В роботі 4 одиниці.")]), T)["transport"]
assert re.findall(r'class="r t( off)?" data-r="t(\d+)"', b) == [(" off", "4"), ("", "9"), (" off", "11"), ("", "12")] and "їздять №9 і №12" in b
# two posts of one minute (31.12, 13:33): «UPD: відновлено» is the last word, not the repost «призупинено» from the other channel
two = [dict(u[0], id=87043, at="13:33", text="UPD: 🚎 Відновлено рух тролейбусів на 9-му та 12-му маршрутах."), dict(u[0], id=10009025, at="13:33", text=STAND + " Стежте за…")]
for xs in (two, two[::-1]):
    b = c.build(dict(NJ, transport=dict(TR, trol=["4", "9", "11", "12"]), city=sorted(xs, key=news.city_order)), T)["transport"]
    assert "їздять №9 і №12" in b and "<p>Відновлено рух тролейбусів" in b and "<p>Тимчасово призупинено" not in b and "Рух призупинено, повідомлення" not in b
# 2.01.2027: «призупинено на 11-му маршруті» made all three grey; only the named one stands, and with its return all go
L3, S11 = dict(TR, trol=["9", "11", "12"], at="08:00"), "🚎 До уваги херсонців!\n\nНаразі тимчасово призупинено рух електротранспорту на 11-му маршруті.\n\nПлануйте свої пересування містом."
t3 = lambda *x: c.build(dict(NJ, transport=L3, city=[dict(u[0], at=a, text=b) for a, b in x]), T)["transport"]  # noqa: E731
grey = lambda p: re.findall(r'class="r t off" data-r="t(\d+)"', p)  # noqa: E731
b = t3(("12:52", S11)); assert grey(b) == ["11"] and "№11 не їздить, повідомлення ХМВА" in b and "Рух призупинено, повідомлення" not in b
assert grey(t3(("12:52", S11), ("14:00", "UPD: Відновлено рух на 11-му маршруті. 🚎"))) == []
assert "Стежте" not in tr(("09:56", STAND + " Стежте за…"))
kinds = {"водій автотранспортних засобів": "drive", "eлектромонтер": "tech", "лікар ветеринарної медицини": "med", "інспектор відділу лікувально-профілактичної допомоги": "office", "швачка": "make", "рятувальник": "help", "астроном": "other"}
assert {k: c.job_kind(k) for k in kinds} == kinds and [c.pay_max({"pay": x}) for x in ("28 000 – 32 000 грн", "15642 -31284 грн", "", "22 000 грн + надбавки")] == [32000, 31284, 0, 22000]
assert "з’являться зранку" in c.build(dict(NJ, transport=None), T)["transport"]
assert "водій <b>" not in P["robota"] and "Швачка" in P["robota"] and "Рекрутинг" in P["robota"] and "Вакансії в Telegram" in c.build(dict(NJ, jobs=[]), T)["robota"]
# phones come from index.html
ph = c.phones(); assert [len(ph[f"pg{i}"]) for i in range(1, 7)] == [13, 15, 3, 10, 3, 7] and len(ph["city"]) == 6, {k: len(v) for k, v in ph.items()}
assert all(re.sub(r"\D", "", v)[-6:] == re.sub(r"\D", "", n)[-6:] for k in ph for _, _, n, v in ph[k])
idx = (ROOT / "index.html").read_text(encoding="utf-8"); assert all(x[2] in idx for k in ("sos", "power") for x in ph[k])
for k in ("voda", "transport", "robota", "vyplaty", "telefony", "oholoshennia", "retsepty", "taryfy", "teplo", "haz", "svitlo", "lift"):
    assert f"'{k}" in idx or f'"{k}.html' in idx or f"{k}.html#" in idx, k
# payments: official sources only, a date of the check, old terms disappear
aid = json.loads((ROOT / "scripts/city_aid.json").read_text(encoding="utf-8"))
OFF = re.compile(r"https://(?:[\w-]+\.)*(?:gov\.ua)/")
for s in aid["sections"]:
    for x in s["items"]:
        assert x["ic"] and x["who"] and set(x["who"]) <= set(c.WHO), x["id"]
        assert x["src"] and all(OFF.match(u) for _, u in x["src"]) and datetime.date.fromisoformat(x["checked"]), x["id"]
        assert x["t"] not in ("",) and (x["t"] in P["vyplaty"].replace("\u00a0", " ")), x["id"]
assert "Зимова доплата" not in c.build(NJ, "2027-03-05")["vyplaty"]
# «Що змінилося»: every tile opens a payment that exists; the block goes away after its term
assert {x[3] for x in aid["news"]["up"]} <= {x["id"] for s in aid["sections"] for x in s["items"]}
assert 'id="zminy"' in c.build(NJ, "2027-01-01")["vyplaty"] and 'id="zminy"' not in c.build(NJ, "2027-04-01")["vyplaty"]

# the recruiters' channel: only Kherson itself, no villages, no Odesa, no defence work, no names of private people
V = "📍 Локація: {}\n\n🏢 У {} потрібен:\n\n🗄 Посада/ професія: {}\n\n💳 З/ пл {}\n\n📋 Вимоги: досвід."
j = lambda loc="Херсон", org='КОМУНАЛЬНЕ ПІДПРИЄМСТВО "ПАРКИ ХЕРСОНА"', t="швачка.", pay="21000.00 грн": news.rk_job(V.format(loc, org, t, pay))  # noqa: E731
assert j() == {"org": "КП «Парки Херсона»", "title": "швачка", "pay": "21 000 грн"}, j()
assert j("Херсон, Таврійський мкр.") and j("м. Херсон") and not any(j(x) for x in ("Одеса", "Чорнобаївка", "Херсонська область", "Білозерка", "Миколаїв, Херсон"))
assert j(org="ВІЙСЬКОВУ ЧАСТИНУ 2161") is None and j(t="інспектор прикордонної служби") is None and j(t="головний спеціаліст відділу оборонної та мобілізаційної роботи") is None
assert j(org='ХЕРСОНСЬКУ МІСЬКУ ВІЙСЬКОВУ АДМІНІСТРАЦІЮ')["org"] == "Херсонська міська військова адміністрація"
assert news.rk_org('🏢 ФІЗИЧНІЙ ОСОБІ - ПІДПРИЄМЦЮ ШЕВЧЕНКО ОЛЕНА ІВАНІВНА (швейний цех) потрібен:') == "ФОП, швейний цех"
assert j(pay="32000 - 28000 грн")["pay"] == "28 000 – 32 000 грн" and j(pay="за домовленістю")["pay"] == ""
VK = "МКП «Виробниче управління водопровідно-каналізаційного господарства міста Херсона»"
assert news.same_job({"org": "Херсонський водоканал", "title": "електрогазозварник"}, {"org": VK, "title": "електрогазозварник міських очисних споруд"})
assert not news.same_job({"org": "Херсонський водоканал", "title": "інженер-енергетик"}, {"org": VK, "title": "електрогазозварник"})
assert not news.same_job({"org": "ТОВ «Юніон»", "title": "швачка"}, {"org": VK, "title": "швачка"})
# found earlier stay when the channel does not answer; older than two weeks go
now = datetime.datetime(2026, 12, 30, 12, tzinfo=news.KYIV)


def boom(url):
    raise OSError("no net")


news.fetch = boom
o = [dict(JOB, id=9, src="rk", title="швачка"), dict(JOB, id=8, src="rk", title="пекар", d="2026-12-01"), JOB]
assert [x["id"] for x in news.rk_jobs(now, [JOB], o)] == [9]
# the tiles of «Місто» on the main page lead to places that exist
for u, h in re.findall(r"['\"](voda|transport|robota|vyplaty|oholoshennia|retsepty|taryfy|teplo|haz|svitlo|lift)\.html#([\w-]+)", idx):
    b = {"k": f'data-f="{h[2:]}"', "w": f'data-w="{h[2:]}"', "s": f'id="{h}"'}.get(h[0]) if h[1] == "-" else f'id="{h}"'
    assert b in P[u] or (h[:2] == "k-" and h[2:] in c.JOBS), (u, h)
# heating: after the season the page does not promise heaters; every number is one from the lists or the official one for firewood; nothing about the heat plant
import cold  # noqa: E402
W, S = c.build(NJ, "2027-01-02")["teplo"], c.build(NJ, "2027-05-02")["teplo"]
assert "обігрівача ви ще не отримували" in W and "обігрівача ви ще не отримували" not in S and "чи видають обігрівачі зараз" in S
know = {x[2] for xs in ph.values() for x in xs} | {cold.WOOD[2], "103", "104"}
assert set(re.findall(r'href="tel:([^"]+)"', W)) <= know and len(re.findall(r'class="fold case" id=', W)) == 4 and not re.search(r"ТЕЦ|авіаудар|пошкодж", W)
# water and gas: four cases each, numbers known, the smell of gas above everything else
import homehelp as hh  # noqa: E402
know |= {x[2] for x in (hh.GAS2, hh.GASFIX, hh.GASBILL, *hh.HOEK)} | {"101", "112"}
for k, n in (("voda", 4), ("haz", 4), ("svitlo", 5), ("lift", 3)):
    assert set(re.findall(r'href="tel:([^"]+)"', P[k])) <= know and len(re.findall(r'class="fold case" id=', P[k])) == n, k
for k in ("voda", "haz", "teplo", "svitlo", "lift"):      # the list of contents leads to places that exist, and the main page has the big button to the whole page
    assert all(f'id="{u}"' in P[k] for u in re.findall(r'<a href="#([\w-]+)"', P[k])) and f"go2('{k}.html','Усе про" in idx, k
assert P["svitlo"].index("Бачите обірваний провід?") < P["svitlo"].index("Що у вас?")
assert P["haz"].index("Чуєте запах газу?") < P["haz"].index("Що у вас?")
print("city pages: all OK")
