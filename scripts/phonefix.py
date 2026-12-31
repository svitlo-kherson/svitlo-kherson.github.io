"""«📞 /telefon» (31.12.2026): the owner corrects a phone number from the phone, on the site and in the bot at once.

phones.json: {"fix": [{"o": old, "n": new, "at": day}]}, ten digits each («0660400132»). The number stays as it was in the scripts; fix()
puts the new one into every ready text: Telegram — bot.tel_fix, Viber and Facebook — viber.plain, the picture — card.py, the city pages —
city_pages.build. index.html itself is corrected by save.sh (python scripts/phonefix.py), again after every merge that brings the old number back.
Nothing changes before the owner's button; the button after it puts the old number back. Short numbers (101, 104, 1549) are not changed here."""
import datetime
import html
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "phones.json"
WAIT, SHOW = 15 * 60, 8
MOBILE = {"039", "050", "063", "066", "067", "068", "073", "075", "077", "089"} | {f"09{i}" for i in range(1, 10)}
SEP = "(?:[ \u00a0()\u2011-]|&nbsp;|\\\\u2011){0,2}"          # the last one: an escape in the scripts of index.html
NUM = re.compile(r"(?<![\d+])(?:\+?38)?[ (]{0,2}0(?:" + SEP + r"\d){9}(?!\d)")
_CACHE = [None, []]


# ---------- the numbers ----------
def fixes():
    try:
        t = FILE.stat().st_mtime_ns
        if _CACHE[0] != t:
            _CACHE[:] = [t, json.loads(FILE.read_text(encoding="utf-8")).get("fix", [])]
    except FileNotFoundError:
        _CACHE[:] = [None, []]
    except Exception as e:  # noqa: BLE001
        print("phones.json not read", str(e)[:80])
    return _CACHE[1]


def digits(t):
    """«+38 (066) 040-01-32» → «0660400132»; anything else → ""."""
    d = re.sub(r"\D", "", t or "")
    d = d[2:] if len(d) == 12 and d.startswith("380") else d
    return d if len(d) == 10 and d[0] == "0" else ""


def _code(d):
    """Is there such an area or mobile code (0 900 — paid lines — is not one for us)."""
    return bool(d) and (d[:3] in MOBILE or d.startswith("0800") or d[1] in "3456")


def pretty(d):
    if d.startswith("0800"):
        return f"0 800 {d[4:7]} {d[7:]}"
    return f"{d[:3]} {d[3:6]} {d[6:8]} {d[8:]}" if d[:3] in MOBILE else f"({d[:4]}) {d[4:6]}-{d[6:8]}-{d[8:]}"


def _forms(a3, a4, a800, c10):
    """The ways a number is written on the site: not any ten digits with spaces between, the drawings (SVG) are full of those."""
    return re.compile(r"(?<![\d+.])(?:(\+?38)?(?:" + c10 + "|" + a800 + "|" + a3 + "|" + a4 + r"))(?![\d.]*\d)")


def _rx(d):
    s = SEP
    return _forms(r"\(?" + d[:3] + s + d[3:6] + s + d[6:8] + s + d[8:], r"\(?" + d[:4] + s + d[4:6] + s + d[6:8] + s + d[8:],
                  "0 ?800" + s + s.join(d[4:]) if d.startswith("0800") else "(?!)", d)


WRITTEN = _forms(r"\(?0\d\d\)? \d{3}[ -]\d\d[ -]\d\d", r"\(0\d{3}\) ?\d\d[-\u2011]\d\d[-\u2011]\d\d", r"0 ?800(?: ?\d){6}", r"0\d{9}")


def fix(t, page=False):
    """The text with the new numbers. A message that already has the new number is left alone: it may be about the change itself."""
    for e in fixes():
        if not t or not page and _rx(e["n"]).search(t):
            continue

        def new(m, n=e["n"]):
            if m[0].lstrip("+").isdigit():         # «tel:+380660400132»
                return (m[1] or "") + n
            return pretty(n).replace("-", next((x for x in ("\\u2011", "\u2011") if x in m[0]), "-"))
        t = _rx(e["o"]).sub(new, t)
    return t


def change(o, n, day=None):
    """old → new; a chain (A→B, then B→C) is kept straight, putting the old one back removes the pair."""
    out = [dict(e, n=n) if e["n"] == o else e for e in fixes() if e["o"] != o]
    out = [e for e in out if e["o"] not in (e["n"], n)] + [{"o": o, "n": n, "at": day or datetime.date.today().isoformat()}]
    FILE.write_text(json.dumps({"fix": out}, ensure_ascii=False) + "\n", encoding="utf-8")
    _CACHE[0] = None


def pages():
    """index.html on the disk: the only page written by hand that has phone numbers."""
    f = ROOT / "index.html"
    was = f.read_text(encoding="utf-8")
    now = fix(was, True)
    if now != was:
        f.write_text(now, encoding="utf-8", newline="\n")
        print("phones: index.html corrected")


# ---------- where a number stands ----------
def book():
    """[(name, note, digits)] from the lists of the site, as people see them now, each number once under each name."""
    import city_pages
    out = []
    for rows in city_pages.phones().values():
        for name, note, tel, _ in rows:
            d = digits(fix(tel, True))
            if d and (name, d) not in [(a, c) for a, _, c in out]:
                out.append((html.unescape(name), html.unescape(note), d))
    return out


def everywhere():
    """All numbers of the site and the bot, with the changes made."""
    t = "\n".join(f.read_text(encoding="utf-8") for f in [ROOT / "index.html", *sorted((ROOT / "scripts").glob("*.json")),
                                                           *(f for f in sorted((ROOT / "scripts").glob("*.py")) if not f.name.startswith("test_") and f.name not in ("phonefix.py", "masters.py", "ads.py"))])
    return {d for m in WRITTEN.finditer(fix(t, True)) if _code(d := digits(m[0]))}


# ---------- the command ----------
def _say(chat, text, *rows, **k):
    import bot
    kb = {"reply_markup": {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in r] for r in rows]}} if rows else {}
    return bot.api("sendMessage", chat_id=chat, text=text, **kb, **k)


HOW = ("📞 <b>Змінити телефон на сайті й у боті</b>\n\nНапишіть назву служби або сам номер:\n/telefon водоканал\n/telefon 066 040 01 32\n\n"
       "Або одразу старий і новий:\n/telefon 066 040 01 32 на 066 040 01 33\n\nПерш ніж змінити, покажу, що було й що стане.")


def command(st, chat, arg):
    st.pop("phw", None)
    nums = [digits(m[0]) for m in NUM.finditer(arg)]
    if len(nums) == 2:
        return preview(st, chat, *nums)
    if len(nums) == 1:
        return ask(st, chat, nums[0])
    if not arg:
        return _say(chat, HOW)
    if re.fullmatch(r"[\d\s()+-]+", arg):
        return _say(chat, "Короткі номери (101, 104, 1549) цією командою не міняю." if len(re.sub(r"\D", "", arg)) < 6 else "Не схоже на номер. Напишіть 10 цифр, наприклад 066 040 01 32.")
    w = arg.lower().replace("'", "’")
    got = [x for x in book() if w in (x[0] + " " + x[1]).lower().replace("'", "’")] or [x for x in book() if len(w) > 4 and w[:-2] in (x[0] + " " + x[1]).lower()]
    if not got:
        return _say(chat, f"Не знайшов «{html.escape(arg[:60])}» серед телефонів сайту. Спробуйте інше слово або сам номер.")
    _say(chat, "📞 <b>Який номер змінити?</b>" + (f"\n\nПоказую {SHOW} з {len(got)}, уточніть слово." if len(got) > SHOW else ""),
         *[[(f"✏️ {name[:28]}: {pretty(d)}", f"ad:ph:{d}")] for name, _, d in got[:SHOW]])


def _names(d):
    return ", ".join(dict.fromkeys(html.escape(a) for a, _, c in book() if c == d)) or "у текстах бота"


def ask(st, chat, o):
    if o not in everywhere():
        return _say(chat, "Такого номера немає ні на сайті, ні в боті. Перевірте цифри. Нічого не змінено.")
    st["phw"] = {"o": o, "t": int(time.time())}
    _say(chat, f"✏️ <b>{_names(o)}</b>\nЗараз: {pretty(o)}\n\nНапишіть новий номер.", [("✖ Скасувати", "ad:pg:0")])


def private(st, msg):
    """The next message after «Напишіть новий номер». Anything that is not a number ends the waiting and is read as usual."""
    w, text = st.get("phw"), (msg.get("text") or "").strip()
    if not w:
        return False
    if time.time() - w["t"] > WAIT or not re.fullmatch(r"[\d\s\u00a0()+\u2011–-]{5,}", text):
        st.pop("phw")
        return False
    n = digits(text)
    if not n:
        _say(msg["chat"]["id"], "У номері має бути 10 цифр, наприклад 066 040 01 32. Напишіть ще раз.")
        return True
    st.pop("phw")
    preview(st, msg["chat"]["id"], w["o"], n)
    return True


def wrong(o, n):
    """Why the new number cannot be right, or ""."""
    if n == o:
        return "Новий номер такий самий, як старий."
    if o not in everywhere():
        return "Старого номера немає ні на сайті, ні в боті. Перевірте цифри."
    if not _code(n):
        return f"Номерів на {n[:3]} в Україні немає. Перевірте цифри."
    if n in everywhere():
        return f"Новий номер уже стоїть на сайті чи в боті: {_names(n)}. Перевірте цифри."
    return ""


def preview(st, chat, o, n):
    why = wrong(o, n)
    if why:
        return _say(chat, f"⚠️ {why} Нічого не змінено.")
    st["pho"] = {"o": o, "n": n, "t": int(time.time())}
    _say(chat, f"📞 <b>{_names(o)}</b>\n\nБуло: {pretty(o)}\nСтане: <b>{pretty(n)}</b>\n\nЩе не змінено. Перевірте кожну цифру: натисніть на новий номер і подзвоніть.",
         [("✅ Змінити", f"ad:pg:{n}"), ("✖ Скасувати", "ad:pg:0")])


def tap(st, chat, act, k):
    if act == "ph":
        return ask(st, chat, digits(k))
    if act == "pb":
        o, n = k.split(",")
        why = wrong(o, n)
        if why:
            return _say(chat, f"⚠️ {why} Нічого не змінено.")
        change(o, n)
        return _say(chat, f"↩️ Повернуто старий номер: {pretty(n)}. На сайті — за кілька хвилин.")
    e = st.pop("pho", None)
    st.pop("phw", None)
    if k == "0":
        return _say(chat, "Добре, нічого не змінюю.")
    if not e or e["n"] != k or time.time() - e["t"] > WAIT:
        return _say(chat, "Ця заміна вже не чекає. Почніть ще раз: /telefon")
    names, why = _names(e["o"]), wrong(e["o"], e["n"])
    if why:
        return _say(chat, f"⚠️ {why} Нічого не змінено.")
    change(e["o"], e["n"])
    _say(chat, f"✅ <b>{names}</b>: тепер {pretty(k)}\n\nУ боті вже новий, на сайті — за кілька хвилин. У старих постах і закріплених повідомленнях номер лишився старий.",
         [("↩️ Повернути старий номер", f"ad:pb:{e['n']},{e['o']}")])


if __name__ == "__main__":
    pages()
