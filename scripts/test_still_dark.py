"""02.01.2027, the owner's choice: the red bar of an official post stays after 3 hours while neighbours still write «немає»; it never starts from them."""
import datetime, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot
at = lambda h, m: datetime.datetime(2027, 1, 2, h, m, tzinfo=bot.KYIV)
bot._news = lambda: {"date": "2027-01-02", "posts": []}
bot._queues = lambda: [{"q": q, "times": []} for q in range(1, 7)]
POST = {"at": "13:44", "d": "2027-01-02", "kind": "power", "url": "u", "text": "У громаді спостерігаються перебої з електропостачанням. Фахівці зʼясовують причини."}
BACK = {"at": "17:20", "d": "2027-01-02", "kind": "power", "url": "v", "text": "Електропостачання відновлено."}
nj = lambda *p: {"date": "2027-01-02", "city": list(p), "posts": []}
def reps(now, off=(), on=(), n=3):
    t = int(now.timestamp()) - 900
    return [{"u": f"{s}{k}{i}", "s": s, "off": k, "t": t} for k, xs in ((True, off), (False, on)) for s in xs for i in range(n)]
def bar(st, now, *p, **k):
    st["reports"], st["web"] = reps(now, **k), []
    return bot.acc_bar(st, now, nj(*p))
DARK = ("1.1", "4.2", "6.3")
def start():
    st = {}
    assert bar(st, at(13, 50), POST)["why"] == "official"
    return st
st = start()
a = bar(st, at(16, 50), POST, off=DARK)                              # 3 h 06 min later, still dark
assert a and a["why"] == "official" and a["at"] == "13:44" and a["url"] == "u" and a["at_date"] == "2027-01-02", a
assert bar(st, at(17, 10), off=DARK)["at"] == "13:44"               # the post has scrolled out of news.json
assert bar(st, at(17, 22), POST, BACK, off=DARK) is None            # «відновлено»: at once
assert bar(st, at(17, 40), POST, BACK, off=DARK) is None
assert bar(start(), at(16, 50), POST) is None                        # nobody writes: it goes as before
assert bar(start(), at(16, 50), POST, off=("4.1", "4.2", "4.3")) is None     # one черга is not the city
assert bar(start(), at(16, 50), POST, off=DARK, on=("1.2", "2.1", "5.1")) is None    # the light is coming back
assert bar(start(), at(16, 50), POST, off=DARK, n=1) is None         # one person each
assert bar({}, at(16, 50), off=DARK, n=30) is None                   # no official post: never from the neighbours
print("ok")
