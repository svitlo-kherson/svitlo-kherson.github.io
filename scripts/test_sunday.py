"""The Sunday post and the pieces for Friday and Sunday evening: the right hour, once, in turn, never during an accident;
texts fit Viber; the numbers are the bot's own; modules that «import bot» get the running bot."""
import datetime, io, pathlib, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot, rubric, sunday, viber
from PIL import Image

K, HERE = bot.KYIV, pathlib.Path(__file__).parent
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None        # a folder: save the pictures and texts to look at
sent, queued, posted = [], [], []
bot.channel_name = lambda: "svitlokherson"
bot.vb_pic_queue = lambda st, png, text, day, now, prefix="", **k: queued.append((prefix, text)) or True
bot.to_channel = lambda t, **k: posted.append(t) or ""
send = lambda chat, png, caption="", **k: sent.append((k.get("name", ""), png, caption)) or {"message_id": len(sent)}
at = lambda d, h=12, m=5, mo=1: datetime.datetime(2027, mo, d, h, m, tzinfo=K)        # 3.01.2027 is a Sunday
JOBS = [{"org": f"КП «{i // 2}»", "title": t, "pay": p, "id": 900 + i, "d": "2027-01-02"} for i, (t, p) in enumerate([
    ("лікар-хірург", "до 40 000 грн."), ("електромонтер з ремонту та обслуговування електроустаткування електроцеху", "25 000 грн"),
    ("водій (вантажні автомобілі 5-7 т.)", "15642 -31284 грн"), ("машиніст екскаватора", "22 497 грн"), ("двірник", "за домовленістю")])]
bot._news = lambda: {"jobs": JOBS}
st = {}
go = lambda now, s=st: bot.sunday_post(s, now, send)

# ---- when
go(at(2)); go(at(3, 11, 59)); go(at(3, 14)); assert not sent                      # Saturday; before and after the hours
bot.AB_NOW = {"why": "official"}; go(at(3)); assert not sent                      # an accident: nothing …
bot.AB_NOW = {}; st["vb_pic"] = {"f": "x"}; go(at(3)); assert not sent            # another picture waits: do not overwrite it
st.pop("vb_pic"); go(at(3, 13)); go(at(3, 13, 10)); assert len(sent) == 1         # … then the same day, once
go(at(10), {"auto_off": 1}); go(at(1, mo=8), {}); assert len(sent) == 1           # /auto off; the 1st of a month (a Sunday)
hol = [d for d in bot.HOLIDAYS if datetime.date.fromisoformat(d).weekday() == 6]
assert "2027-02-14" in hol and "2027-05-02" in hol                                # a holiday post on a Sunday: ours is silent, its turn is kept
for d in hol:
    s = {"sun": {"n": 1}}; go(datetime.datetime.fromisoformat(d + "T12:05").replace(tzinfo=K), s); assert len(sent) == 1 and s == {"sun": {"n": 1}}, d
# ---- in turn; no new vacancies → the next kind
for d in (10, 17, 24, 31):
    go(at(d))
kinds = [x[0].split("-")[1] for x in sent]; assert kinds == ["jobs", "street", "phone", "street", "phone"], kinds
assert len(queued) == len(sent) and not any(bot.JAR in x[2] for x in sent) and "rub" not in st
t = sent[0][2]
assert "15 642 – 31 284 грн" in t and "до 40 000 грн" in t and "двірник" not in t.lower() and "5-7" not in t
# ---- Friday: the weather under the riddle; without a forecast the riddle alone
sunday._forecast = lambda: {"time": ["2027-01-08", "2027-01-09", "2027-01-10", "2027-01-11"], "weather_code": [3, 2, 61, 3], "temperature_2m_max": [4, 6.4, 2, 1],
                            "temperature_2m_min": [0, -1.2, -3, -2], "precipitation_probability_max": [10, 5, 70, 0], "wind_speed_10m_max": [10, 15, 45, 9]}
bot.city_rubric({}, at(8)); friday = posted.pop()
assert "загадка" in friday and "<b>Субота</b>: -1…+6°" in friday and "Тепліше буде в суботу" in friday and "парасольку" in friday and "вітер" in friday
sunday._forecast = lambda: 1 / 0
bot.city_rubric({}, at(8)); t = posted.pop(); assert "загадка" in t and "Погода" not in t
# ---- Sunday evening: hours without light
subs = [f"{q}.{s}" for q in range(1, 7) for s in range(1, 4)]
day = lambda i: (datetime.date(2027, 1, 9) - datetime.timedelta(days=i)).isoformat()
hist = {day(i): {x: (240 if i < 7 else 300) + 20 * int(x[0]) for x in subs} for i in range(14)}
bot.week_counters = lambda *a: {"ans": 50, "rep": 10}
bot.week_facts_text = lambda *a: ""
bot.STATS_ON = True      # off since 01.01.2027 (test_stats_off.py): the code must still work if it is switched on
bot.weekly_channel({"hist": hist}, at(10, 19)); evening = posted.pop()
assert "Черга <b>6</b>: 42 год" in evening and "Черга <b>1</b>: 30 год" in evening and "на 7 год менше" in evening, evening
assert sunday.light_text({"hist": {day(0): hist[day(0)]}}, at(10, 19)) == ""                          # too few days
q = {"hist": {day(i): {x: 0 for x in subs} for i in range(7)}}
assert "без планових" in sunday.light_text(q, at(10, 19)) and sunday.light_text(q, at(10, 19)) == ""  # a quiet week is said once
# ---- every text and picture: fits Viber with the address
every, s3 = list(sent), {}
for f, items in (("street", sunday.STREETS), ("phone", sunday.NUMBERS)):
    every += [(f"x-{f}-{i}", *getattr(sunday, f)(s3, at(10), bot)) for i in range(len(items))]
for n, p, c in every:
    pl = viber.plain(c)
    assert len(pl) <= sunday.LIMIT and not re.search(r"</?[bi]>", pl), (n, len(pl))
    assert Image.open(io.BytesIO(p(1080) if callable(p) else p)).size == (1080, 1080), n
# ---- numbers and streets are those the bot and the site know
known = re.sub(r"[^\d]", "", bot.PHONES + "".join(x[1] for x in bot.DOCS))
for what, num, _ in sunday.NUMBERS:
    assert re.sub(r"\D", "", num) in known, what
site = (bot.ROOT / "index.html").read_text(encoding="utf-8")
for old, new, _ in sunday.STREETS:
    if old.startswith("Парк"):
        continue
    o = old.replace("Площа ", "").replace("’", "'")
    assert f'["{o}", "' in site, old
    assert all(part.lower() in site.lower() for part in new.split(" і ")), new
# ---- bot.py runs as a script: «import bot» elsewhere must give the same module (with its AB_NOW), not a second copy
code = ("import runpy, sys; sys.path.insert(0, sys.argv[1]); p = sys.argv[1] + '/bot.py'; sys.argv = [p]; keep = sys.modules['__main__']\n"
        "g = runpy.run_path(p, run_name='__main__')\nassert 'bot' in sys.modules, 'no alias'")
r = subprocess.run([sys.executable, "-c", code, str(HERE)], capture_output=True, text=True, encoding="utf-8", timeout=60)
assert r.returncode == 0, r.stderr[-400:]
if OUT:
    OUT.mkdir(parents=True, exist_ok=True)
    for n, p, c in every:
        (OUT / (n.replace(".png", "") + ".png")).write_bytes(p)
    (OUT / "texts.txt").write_text("\n\n=====\n".join(viber.plain(c) for c in [friday, evening] + [x[2] for x in every]), encoding="utf-8")
print("ok sunday:", len(every), "posts checked")
