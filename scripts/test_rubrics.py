"""Weekly rubrics: the right day and hour, once, never during emergency outages; texts fit Viber; numbers are the bot's own."""
import sys, datetime, io, pathlib, re
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot, rubrics, viber
from PIL import Image

K = bot.KYIV
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None        # a folder: save the pictures and texts to look at
sent, queued, plain_posts = [], [], []
bot.channel_name = lambda: "svitlokherson"
bot.vb_pic_queue = lambda st, png, text, day, now, prefix="", **k: queued.append((prefix, text)) or True
bot.to_channel = lambda t, **k: plain_posts.append(t)
send = lambda chat, png, caption="", **k: sent.append((k.get("name", ""), png, caption)) or {"message_id": len(sent)}
at = lambda d, h, m=5: datetime.datetime(2027, 1, d, h, m, tzinfo=K)      # 5.01.2027 is a Tuesday
JOBS = [{"org": f"КП «{i // 2}»", "title": t, "pay": p, "id": 900 + i, "d": "2027-01-04"} for i, (t, p) in enumerate([
    ("лікар-хірург", "до 40 000 грн."), ("eлектромонтер з ремонту та обслуговування електроустаткування електроцеху", "25 000 грн"),
    ("водій (вантажні автомобілі 5-7 т.)", "15642 -31284 грн"), ("машиніст екскаватора", "22 497 грн"), ("двірник", "за домовленістю")])]
bot._news = lambda: {"jobs": JOBS}
wx = lambda: {"time": ["2027-01-08", "2027-01-09", "2027-01-10", "2027-01-11"], "weather_code": [3, 2, 61, 3], "temperature_2m_max": [4, 6.4, 2, 1],
              "temperature_2m_min": [0, -1.2, -3, -2], "precipitation_probability_max": [10, 5, 70, 0], "wind_speed_10m_max": [10, 15, 45, 9]}
rubrics._forecast = wx
subs = [f"{q}.{s}" for q in range(1, 7) for s in range(1, 4)]
day = lambda i: (datetime.date(2027, 1, 8) - datetime.timedelta(days=i)).isoformat()
hist = {day(i): {x: (240 if i < 7 else 300) + 20 * int(x[0]) for x in subs} for i in range(14)}

# ---- when
st = {"hist": hist}
go = lambda now: bot.city_rubrics(st, now, send)
go(at(4, 12)); go(at(5, 11, 59)); go(at(5, 14)); assert not sent                 # Monday; before and after the slot
bot.AB_NOW = {"why": "official"}; go(at(5, 12)); assert not sent                 # emergency outages: nothing …
bot.AB_NOW = {}; st["vb_pic"] = {"f": "x"}; go(at(5, 12, 10)); assert not sent   # another picture waits: do not overwrite it
st.pop("vb_pic"); go(at(5, 12, 20)); assert len(sent) == 1 and "jobs" in sent[0][0]   # … then within the same slot
go(at(5, 12, 30)); assert len(sent) == 1                                         # once
st["auto_off"] = True; go(at(7, 12)); assert len(sent) == 1; st.pop("auto_off")
# ---- jobs
t = sent[0][2]
assert "15 642 – 31 284 грн" in t and "до 40 000 грн" in t and "двірник" not in t.lower() and "5-7" not in t
assert rubrics.jobs(st, at(5, 12), bot) is None                                  # already told: nothing new
# ---- the whole week and the next one
for d in (7, 8, 9, 10, 14, 15, 16, 17):
    go(at(d, 12))
names = [x[0].split("-")[1] for x in sent]
assert names[:5] == ["jobs", "tip", "weekend", "light", "sunday"], names
quiz = [x[2] for x in sent if "Вікторина" in x[2]]; assert len(quiz) == 1
ans = next(x[2] for x in sent if "Відповідь на вчорашню" in x[2])
letter = re.search(r"<b>([АБВ])\. (.+?)</b>", ans); assert f"{letter[1]}. {letter[2]}" in quiz[0]      # the letter is the same in both
week = next(x[2] for x in sent if "за тиждень" in x[2])
assert "черга 6: 42 год" in week and "черга 1: 30 год" in week and "на 7 год менше" in week, week
assert "Тепліше буде в суботу" in sent[2][2] and "парасольку" in sent[2][2] and "вітер" in sent[2][2]
assert sum(x[2].count(bot.JAR) for x in sent) == sum("за тиждень" in x[2] for x in sent)               # a donation only on Saturday
assert len(queued) == len(sent)
# ---- too little data; a quiet week is said once
assert rubrics.light({"hist": {day(0): hist[day(0)]}}, at(9, 11), bot) is None
q = {"hist": {day(i): {x: 0 for x in subs} for i in range(7)}}
calm = rubrics.light(q, at(9, 11), bot); assert "без планових" in calm[1] and rubrics.light(q, at(9, 11), bot) is None
# ---- no forecast: the answer of the quiz still comes
rubrics._forecast = lambda: 1 / 0
s2 = {"rub": {"ans": {"d": "2027-01-07", "q": "Q?", "a": "А. x", "why": "y"}}}
bot.city_rubrics(s2, at(8, 12), send); assert plain_posts and "Відповідь" in plain_posts[0]
assert rubrics.weekend({}, at(8, 12), bot) is None
# ---- every text and picture: fits Viber with the address, nothing cut
every, s3 = [(n, p, c) for n, p, c in sent] + [("calm-calm-", calm[0], calm[1])], {}
for f, items in (("street", rubrics.STREETS), ("phone", rubrics.NUMBERS)):
    every += [(f"x-{f}-{i}", *getattr(rubrics, f)(s3, at(10, 12), bot)) for i in range(len(items))]
odd, even = at(14, 12), at(7, 12)
if odd.isocalendar()[1] % 2 == 0: odd, even = even, odd
every += [(f"x-tip-{i}", *rubrics.tip(s3, odd, bot)) for i in range(len(rubrics.TIPS))]
every += [(f"x-quiz-{i}", *rubrics.tip(s3, even, bot)) for i in range(len(bot.QUIZ))]
for n, p, c in every:
    pl = viber.plain(c)
    assert len(pl) <= rubrics.LIMIT and not re.search(r"</?[bi]>", pl), (n, len(pl))
    assert Image.open(io.BytesIO(p)).size == (1080, 1080), n
# ---- numbers and streets are those the bot and the schedule know
known = re.sub(r"[^\d]", "", bot.PHONES + "".join(x[1] for x in bot.DOCS))
for what, num, _ in rubrics.NUMBERS:
    assert re.sub(r"\D", "", num) in known, what
site = (bot.ROOT / "index.html").read_text(encoding="utf-8")
for old, new, _ in rubrics.STREETS:
    if old.startswith("Парк"):
        continue
    o = old.replace("Площа ", "").replace("’", "'")
    assert f'["{o}", "' in site, old
    for part in new.split(" і "):
        assert part.lower() in site.lower(), new
if OUT:
    OUT.mkdir(parents=True, exist_ok=True)
    for n, p, c in every:
        (OUT / f"{n.strip('-')}.png".replace(".png.png", ".png")).write_bytes(p)
        (OUT / f"{n.strip('-')}.txt").write_text(viber.plain(c), encoding="utf-8")
print("ok rubrics:", len(every), "posts checked")
