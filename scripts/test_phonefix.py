"""«📞 /telefon» (phonefix.py): the owner changes a phone number on the site and in the bot. Run: python scripts/test_phonefix.py"""
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bot  # noqa: E402
import card  # noqa: E402,F401
import city_pages  # noqa: E402
import phonefix as p  # noqa: E402
import viber  # noqa: E402

OWN, ANN = 999, 5
sent, bad = [], []
bot.api = lambda m, **k: (sent.append((m, k)), {"message_id": 100 + len(sent)})[1]
bot.admins = lambda: {OWN}
bot.greet = lambda chat, *a, **k: bot.api("sendMessage", chat_id=chat, text="hello")
tmp = Path(tempfile.mkdtemp())
for f in ("index.html", "news.json", "notices.json"):
    if (p.ROOT / f).exists():
        shutil.copy(p.ROOT / f, tmp / f)
shutil.copytree(p.ROOT / "scripts", tmp / "scripts", ignore=shutil.ignore_patterns("__pycache__", "test_*"))
p.ROOT = city_pages.ROOT = tmp
p.FILE = tmp / "phones.json"
st = {"reports": [], "sb": {}}


def ok(name, cond):
    if not cond:
        bad.append(f"{name}: {[(m, str(k)[:300]) for m, k in sent][-3:]}")


def say(text, uid=OWN):
    sent.clear()
    bot.handle_private(st, {"chat": {"id": uid, "type": "private"}, "message_id": 5, "from": {"id": uid, "first_name": "В"}, "text": text})


def press(data, uid=OWN):
    sent.clear()
    bot.handle_callback(st, {"id": "q", "from": {"id": uid}, "data": data, "message": {"chat": {"id": uid, "type": "private"}, "message_id": 6}})


text = lambda: " ".join(k.get("text") or "" for _, k in sent)  # noqa: E731
btn = lambda: [b["callback_data"] for _, k in sent for r in (k.get("reply_markup") or {}).get("inline_keyboard", []) for b in r]  # noqa: E731
page = lambda: (tmp / "index.html").read_text(encoding="utf-8")  # noqa: E731

# ---- the numbers themselves: taken from the site, so that a real change does not break the test
name, _, OLD = next(x for x in p.book() if x[0] == "Водоканал" or "одоканал" in x[0])
free = [d for d in (f"06604001{i}" for i in range(50, 99)) if d not in p.everywhere()]
A, C = free[0], free[1]
S = p.pretty(A)
for t, d in (("+38 (066) 040-01-32", "0660400132"), ("0800 210 160", "0800210160"), ("(0552) 48\u201106\u201120", "0552480620"), ("104", ""), ("80660400132", "")):
    ok("digits " + t, p.digits(t) == d)
ok("pretty", [p.pretty(x) for x in ("0660400132", "0800210160", "0552480620")] == ["066 040 01 32", "0 800 210 160", "(0552) 48-06-20"])
ok("all numbers of the lists are found", {x[2] for x in p.book()} <= p.everywhere())
was = page()
p.pages()
ok("no changes: the page is not touched", page() == was and p.fix("066 040 01 32") == "066 040 01 32")

# ---- by the name
say("/telefon")
ok("how to", "/telefon водоканал" in text())
say("/telefon водоканал")
ok("found by name", f"ad:ph:{OLD}" in btn())
press(f"ad:ph:{OLD}")
ok("asks for the new number", "Напишіть новий номер" in text() and not p.fixes())
say("066 040 01")
ok("too short", "10 цифр" in text() and st.get("phw"))
say(S.replace(" ", "-"))
ok("shows what was and what will be", p.pretty(OLD) in text() and f"Стане: <b>{S}" in text() and "Ще не змінено" in text() and not p.fixes())
press(f"ad:pg:{A}", ANN)
ok("only the owner", not p.fixes() and st.get("pho"))
press("ad:pg:0")
ok("cancelled", "нічого не змінюю" in text() and not p.fixes())
press(f"ad:pg:{A}")
ok("an old button changes nothing", "вже не чекає" in text() and not p.fixes())

# ---- changed
say(f"/telefon {p.pretty(OLD)} на {S}")
press(f"ad:pg:{A}")
back = (btn() or ["?"])[-1]
ok("changed", f"тепер {S}" in text() and p.fixes()[0]["n"] == A and len(back.encode()) <= 64)
ok("in the bot", bot.tel_fix(f"Водоканал: {p.pretty(OLD)}") == "Водоканал: +38" + A)
ok("in Viber and Facebook", S in viber.plain(f"<b>Водоканал</b>: {p.pretty(OLD)}"))
ok("a text about the change itself stays", p.fix(f"Замість {p.pretty(OLD)} тепер {S}").startswith("Замість " + p.pretty(OLD)))
n = len(p._rx(OLD).findall(page()))
p.pages()
ok("on the site, both the link and the text", n and not p._rx(OLD).search(page()) and page().count("+38" + A) and page().count(S) and len(p._rx(A).findall(page())) == n)
ok("nothing else on the page changed", re.sub(r"\d", "", page()).replace("+", "") == re.sub(r"\d", "", was).replace("+", ""))
html = city_pages.build(json.loads((tmp / "news.json").read_text(encoding="utf-8")))
ok("on the city pages", "+38" + A in html["voda"] and not any(p._rx(OLD).search(t) for t in html.values()))
ok("the list knows the new one", A in {x[2] for x in p.book()} and OLD not in p.everywhere())

# ---- again, and back
p.change(A, C)
ok("a chain is straight", {(e["o"], e["n"]) for e in p.fixes()} == {(OLD, C), (A, C)} and p.fix(p.pretty(OLD)) == p.pretty(C))
p.pages()
p.change(C, A)
p.pages()
press(back)
p.pages()
ok("put back", "Повернуто" in text() and page() == was and p.fix(p.pretty(OLD)) == p.pretty(OLD) and all(e["n"] == OLD for e in p.fixes()))
press(back)
ok("put back twice", "Нічого не змінено" in text())

# ---- mistakes
other = next(d for _, _, d in p.book() if d != OLD)
for t, why in ((f"{OLD} {OLD}", "такий самий"), (f"0661112233 {A}", "немає ні на сайті"), (f"{OLD} 0210400199", "в Україні немає"), (f"{OLD} {other}", "уже стоїть"),
               ("101", "Короткі"), ("066 040", "Не схоже"), ("0661112233", "Такого номера немає"), ("абракадабра", "Не знайшов")):
    say("/telefon " + t)
    ok("mistake: " + t, why in text() and not st.get("pho") and not st.get("phw"))
say(f"/telefon {OLD}")
say("/plan")
ok("a command ends the waiting", "Пости на тиждень" in text() and not st.get("phw"))
say(f"/telefon {OLD} {A}", ANN)
ok("nobody else has the command", "Стане" not in text() and not st.get("pho"))
ok("the emergency number, written with an escape in the script", "48\\u2011" not in p.pretty(A) and (p.change("0552480620", "0552480621") or p.fix("(0552) 48\\u201106\\u201120", True) == "(0552) 48\\u201106\\u201121"))
p.pages()
ok("no place of the emergency number is missed on the page", not re.search(r"48[^0-9a-zA-Z]{1,3}06[^0-9a-zA-Z]{1,3}20(?!\d)", page()))
shutil.rmtree(tmp)

print("\n".join(bad) if bad else "phonefix: all OK")
sys.exit(bool(bad))
