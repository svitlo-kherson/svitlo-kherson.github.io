"""Find the підчерга for a written address, the same way the site does — but only when the answer is certain.

The bot uses it when a person writes an address («Ушакова 75»). If the file lists the house in more than one
підчерга, or the street is not found exactly, find() returns None and the bot sends a button that opens the
site with that address instead (the site shows the choice).
"""
import json
import re
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data.json"
_ALIAS = []

TYPEW = {'вул', 'вулиця', 'вулица', 'прогулок', 'провулку', 'переулку', 'пров-к', 'ул', 'улица', 'просп', 'проспект', 'пр', 'прт', 'пр-т', 'пров', 'провулок', 'переулок',
         'пер', 'бульв', 'бульвар', 'б-р', 'бр', 'пл', 'площа', 'площадь', 'узвиз', 'узвіз', 'туп', 'тупик', 'шосе', 'шоссе', 'шос',
         'мкр', 'микрорайон', 'мікрорайон', 'м', 'г', 'херсон', 'буд', 'будинок', 'дом', 'д', 'кв', 'квартира'}
CITY = re.compile(r"^(м\.?\s*)?херсон[,\s]+", re.I)
LAT = {'a': 'а', 'b': 'б', 'v': 'в', 'g': 'г', 'd': 'д', 'e': 'е', 'c': 'с'}
SPLIT = re.compile(r",\s*(?=(?:\d+-?)?(?![А-ЯІЇЄҐ]{2,}-)(?!(?:корп|буд|секц|під|кв|літ|гараж)[а-яіїєґ.]*)"
                   r"[А-ЯІЇЄҐа-яіїєґ’'][А-ЯІЇЄҐа-яіїєґ’'.\- ]{2,}?\s*\d)")
HOUSE = re.compile(r"(?:^|[\s,])(\d+)([^\s,;\-]*)(?:-(\d+)([а-яіїєґa-z]?)(?![а-яіїєґa-z])|-([а-яіїєґa-z])(?![а-яіїєґa-z]))?", re.I)


# the same few thousand words are compared again and again: remembering the answers makes the search and its tests about twice as fast
@lru_cache(maxsize=65536)
def norm(s):
    s = s.lower()
    s = re.sub(r"[’'`ʼ.ьъ]", "", s)
    s = re.sub(r"[ёэє]", "е", s)
    s = re.sub(r"[іїыйi]", "и", s)
    s = s.replace("ґ", "г")
    s = re.sub(r"[^a-zа-я0-9 ]", " ", s)
    s = re.sub(r"([a-zа-я])\1+", r"\1", s)
    s = re.sub(r"(\d)([a-zа-я])", r"\1 \2", s)
    s = re.sub(r"([a-zа-я])(\d)", r"\1 \2", s)
    return re.sub(r"\s+", " ", s).strip()


@lru_cache(maxsize=65536)
def ns_of(s):
    # «ГетьманаСагайдачного» → two words; a word in CAPITALS («СЛОВ’ЯНСЬКИЙ») is left whole
    return norm(re.sub(r"\S+", lambda m: re.sub(r"([а-яіїєґ’'])([А-ЯІЇЄҐ])", r"\1 \2", m.group(0))
                       if re.search(r"[а-яіїєґ].*[а-яіїєґ]", m.group(0)) else m.group(0), str(s)))


def sfx(x):
    x = "".join(LAT.get(c, c) for c in str(x or "").lower())
    return re.sub(r"[^а-яіїєґ]", "", x)


def house_score(h, n, want):
    """3 exact (22А = 22А; «14-28» names 14 and 28; «40-40А» is 40 and 40А), 1.5 same number other letter,
    1 inside a range, 0.5 only a lettered house when the plain number was asked — like the site."""
    best = 0
    want = sfx(want)
    for m in HOUSE.finditer(h):
        lo = int(m.group(1))
        tail = m.group(5) or m.group(2) or ""
        if not re.match(r"^[a-zа-яіїєґ]{0,2}([/:].*)?$", tail, re.I):
            continue
        if m.group(3):
            hi = int(m.group(3))
            if (n == lo and sfx(m.group(2)) == want) or (n == hi and sfx(m.group(4)) == want):
                best = max(best, 3)
            elif hi > lo and lo <= n <= hi:
                best = max(best, 1)
            elif n in (lo, hi):
                best = max(best, 1.5 if want else 0.5)
            continue
        if lo != n:
            continue
        got = sfx(re.sub(r"[/:].*$", "", tail))
        best = max(best, 3 if got == want else 1.5 if want else 0.5)
    return best


def rows(d=None):
    if d is None:
        d = json.loads(DATA.read_text(encoding="utf-8"))
    out = []
    for q in d.get("queues", []):
        for s in q.get("subs", []):
            for b in s.get("blocks", []):
                dist = b.get("d") or ""
                for it in b.get("items", []):
                    pm = re.match(r"^([^:\d]{3,40}):\s*(.*)$", it)
                    if pm:
                        dist, it = pm.group(1), pm.group(2)
                    m = re.match(r"^(.*?)\s+(\d.*)$", it)
                    street, houses = (m.group(1), m.group(2)) if m else (it, "")
                    street = re.sub(r"^\(([^()]+)\)$", r"\1", street)      # «(Гецька) 46»: the file lost the new name
                    parts = SPLIT.split(houses)
                    out.append({"q": q["q"], "sub": s["id"], "d": dist, "street": street, "houses": parts[0]})
                    for p in parts[1:]:
                        k = re.match(r"^(.*?\D)\s+(\d.*)$", p)
                        if k:
                            out.append({"q": q["q"], "sub": s["id"], "d": dist, "street": k.group(1), "houses": k.group(2)})
    for r in out:
        r["tk"] = ns_of(r["street"]).split(" ")
    return out


def aliases():
    """Renamed streets: the site keeps the list (new name ↔ old name) inside index.html. None if it cannot be read."""
    if _ALIAS:
        return _ALIAS[0]
    try:
        m = re.search(r"const ALIAS_RAW=(\[.*?\]\]);", (ROOT / "index.html").read_text(encoding="utf-8"), re.S)
        a = [(norm(x), norm(y)) for x, y in json.loads(m.group(1))]
    except Exception:  # noqa: BLE001
        a = None
    _ALIAS.append(a)
    return a


def alias_for(raw, al):
    words = [w for w in norm(raw).split(" ") if len(w) > 1]
    out = []
    if not words:
        return out

    def v(w):
        r = re.sub(r"[аеиоуяюь]+$", "", w)
        return r if len(r) >= 3 else w
    for a, b in al:
        for x, y in ((a, b), (b, a)):
            tk = x.split(" ")
            if all(any(t.startswith(w) or (len(w) >= 4 and t.startswith(v(w)) and len(t) <= len(v(w)) + 2) for t in tk) for w in words):
                if y not in out:
                    out.append(y)
    return out


def strict_hits(n, R, last=True):
    """last=False: no «last word only» fallback. Used when the typed name is itself in the file: «Вахтангова 5» must not
    pick up «ВазоваІ» (Івана Вазова) through the alias «Вахтангова → Георгія Вазіна» — like the site, only Вахтангова."""
    words = [w for w in n.split(" ") if len(w) > 1 or w.isdigit()]
    h = [r for r in R if all(any(t.startswith(w) for t in r["tk"]) for w in words)]
    if not h and len(words) == 2:          # «Льва Толстого» — the file writes the first name as an initial: «ТолстогоЛ»
        for i in (0, 1):
            name, first = words[1 - i], words[i]
            h = [r for r in R if len(name) >= 4 and any(t.startswith(name) for t in r["tk"]) and first[:1] in [t for t in r["tk"] if len(t) == 1]]
            if h:
                break
    if last and not h and len(words) > 1 and len(words[-1]) >= 5:
        h = [r for r in R if any(t.startswith(words[-1]) for t in r["tk"])]
    return h

def alias_name(raw, al=None):
    """The typed name is exactly a name from the renamed-streets list («Отаманська», «Латиських стрільців»): a real street,
    so it must never be «fixed» into a look-alike («Таманський», «Січових стрільців»)."""
    al = aliases() if al is None else al
    tw = [w for w in norm(raw).split(" ") if len(w) > 1 or w.isdigit()]
    if not tw or not al:
        return False

    def v(w):
        r = re.sub(r"[аеиоуяюь]+$", "", w)
        return r if len(r) >= 3 else w
    for a, b in al:
        for x in (a, b):
            tk = [w for w in x.split(" ") if len(w) > 1 or w.isdigit()]
            if len(tk) == len(tw) and all(any(t == w or (len(w) >= 4 and v(t) == v(w)) for t in tk) for w in tw):
                return True
    return False


_KNOWN = []


def known():
    """Real streets of Kherson that the file may not have (const KNOWN in index.html): [name, …]."""
    if not _KNOWN:
        try:
            m = re.search(r"const KNOWN=(\[.*?\]);", (ROOT / "index.html").read_text(encoding="utf-8"), re.S)
            _KNOWN.append(json.loads(m.group(1)))
        except Exception as e:  # noqa: BLE001
            print("addr: known", e)
            _KNOWN.append([])
    return _KNOWN[0]


def _nm_tk(s):
    return [w for w in ns_of(s).split(" ") if len(w) > 1 or w.isdigit()]


def _names(data=None):
    """Every real street name — of the file, the renamed ones and the ones the file lacks: [(name, words, initials)]."""
    out = {}

    def add(n):
        t = _nm_tk(n)
        if t and len("".join(t)) >= 4:
            out.setdefault(" ".join(sorted(t)), (n, t, [x for x in ns_of(n).split(" ") if len(x) == 1 and not x.isdigit()]))
    for street in dict.fromkeys(r["street"] for r in rows(data)):
        if "/" in street or "усе село" in street:
            continue
        add(re.sub(r"\s*\([^)]*\)", "", street).strip())
        for b in re.findall(r"\(([^)]*)\)", street):
            add(b)
    try:
        m = re.search(r"const ALIAS_RAW=(\[.*?\]\]);", (ROOT / "index.html").read_text(encoding="utf-8"), re.S)
        for p in json.loads(m.group(1)):
            for n in p:
                add(n)
    except Exception as e:  # noqa: BLE001
        print("addr: names", e)
    for n in known():
        add(n)
    return list(out.values())


_NMS = {}


def nearest_name(street, data=None):
    """What was typed is compared with ALL real street names before any look-alike is taken: «Ігора Шпака» is «Ігоря Шпака» (not in the
    file), never «Ігоря Сікорського». → {"d": distance, "names": the equally near names, "unsure": two letters off in a short name} or
    None (nothing close). The same as nearestName on the site."""
    w = _nm_tk(street)
    if len(" ".join(w)) < 5:
        return None
    src = DATA.stat().st_mtime_ns if data is None else id(data)
    if _NMS.get("src") != src:
        _NMS.clear()
        _NMS.update(src=src, data=data, names=_names(data), memo={})       # data is kept, so its id() is not reused
    k = " ".join(w)
    if k in _NMS["memo"]:
        return _NMS["memo"][k]

    def wd(a, t):
        if a == t:
            return 0
        if re.search(r"\d", a + t) or len(a) < 4 or len(t) < 4:
            return 99
        d = lev(a, t)
        return d if d <= 1 or d == 2 and len(a) >= 7 and a[0] == t[0] else 99
    best, out = 99, []
    for n, t, _ in _NMS["names"]:
        if len(t) != len(w):
            continue
        left, total = list(t), 0
        for a in w:
            d, i = min((wd(a, x), i) for i, x in enumerate(left))
            total += d
            if total >= 99:
                break
            left.pop(i)
        if total < best:
            best, out = total, [n]
        elif total == best < 99:
            out.append(n)
    if best >= 99 and len(w) == 2:            # «Кості Хитагурова»: the file's «ХетагуроваК»
        for i in (0, 1):
            for n, t, ini in _NMS["names"]:
                if len(t) != 1 or w[1 - i][0] not in ini:
                    continue
                d = wd(w[i], t[0])
                if d == 2 and len(w[i]) < 10:         # «Ігоря Франчука» is not «ФранкаІ»
                    continue
                if d < best:
                    best, out = d, [n]
                elif d == best < 99 and n not in out:
                    out.append(n)

    def near2(t):                             # only vowels differ («покришиво»), or one letter and the ending («шокуненко»)
        a = w[0]
        return re.sub("[аеиоуюя]", "", a) == re.sub("[аеиоуюя]", "", t) or lev(re.sub("[аеиоуюя]+$", "", a), re.sub("[аеиоуюя]+$", "", t)) <= 1
    unsure = best >= 2 and len(w) == 1 and len(w[0]) <= 9 and not all(any(near2(t) for t in _nm_tk(n)) for n in out)
    r = {"d": best, "names": out, "unsure": unsure} if best < 99 else None
    _NMS["memo"][k] = r
    return r


def file_has(name, data=None):
    """The file has this street under this name or its other one."""
    R = rows(data)
    w = _nm_tk(name)
    return any(all(a in r["tk"] for a in w) for r in R) or any(strict_hits(a, city_rows(R), last=False) for a in alias_for(name, aliases() or []))


def real_name(street, data=None):
    """The typed street, when the file reaches nothing by it as it is → (the one real name nearest to it, does the file have it), else None."""
    R = rows(data)
    n = ns_of(street)
    if not _nm_tk(street) or strict_hits(n, R, last=False) or any(strict_hits(a, city_rows(R), last=False) for a in alias_for(street, aliases() or [])):
        return None
    fem = re.sub(r"([а-яіїєґ'’ʼ]{4,})(ій|ої|ою)(?![а-яіїєґ'’ʼ])", r"\1а", street, flags=re.I)     # «Партизанській» is «Партизанська»
    if fem != street and strict_hits(ns_of(fem), R, last=False):
        return None
    N = nearest_name(street, data)
    if not N:
        t = TITLES.sub(" ", street)            # «Генерала Шевчука» is read as «Шевчука»
        return real_name(t, data) if t != street else None
    if len(N["names"]) > 1 or N["unsure"]:
        return "", False                       # two streets equally near, or too far to be sure: the person chooses, the bot does not guess
    return N["names"][0], file_has(N["names"][0], data)


def gone_name(street, data=None):
    """The real street that was typed (maybe with a typo) and that the file does not have: «Привокзална» → «Привокзальна», else «»."""
    r = real_name(street, data)
    return re.sub(r"([а-яіїєґ])([А-ЯІЇЄҐ])$", r"\1", r[0]) if r and r[0] and not r[1] else ""


def alias_whole(words, hits, alts, al):
    """The same for the other names: «Новий», a street of the file, is not the beginning of «Віталія Новицького»."""
    if not any("/" not in r["street"] and all(w in r["tk"] for w in words) for r in hits):
        return alts
    return [b for b in alts if any(b in p and any(all(w in x.split(" ") for w in words) for x in p if x != b) for p in al)]


def similar(street, num="", data=None, limit=4):
    """Streets of the file that look like what was typed, best first, for the buttons «Можливо, ви мали на увазі» — the person chooses, the bot
    does not. With a house number: those that have this house, when any does. [] for a real street that the file lacks (it was typed right)."""
    w = [x for x in ns_of(street).split(" ") if len(x) > 1 and not x.isdigit() and x not in PREP_NS]
    if not w or max(map(len, w)) < 4 or gone_name(street, data) or alias_name(street) or gone_village(street, data):
        return []
    R = rows(data)
    main = max(w, key=len)

    def wd(a, t):
        d = min(lev(a, t), lev(a, t[:len(a)]) + 1 if len(t) > len(a) >= 5 else 9)
        return d if d <= (1 if len(a) < 6 else 2 if len(a) < 9 else 3) and (d <= 1 or a[0] == t[0]) else 9
    out = []
    N = nearest_name(street, data)
    if N and not any(file_has(n, data) for n in N["names"]):
        return []                              # «Воошилова» is nearest to «Ворошилова», which the file lacks: no «Войкова»
    for n, t, _ in _NMS.get("names", ()):
        if any(x.isdigit() for x in t) or min(wd(main, x) for x in t) >= 9:
            continue
        d = sum(min(3, *(wd(a, x) for x in t)) for a in w)
        own = [r for r in R if all(x in r["tk"] for x in t)]
        if own:
            out.append((d, n, own))
    out.sort(key=lambda x: (x[0], x[1]))
    out = [x for x in out if x[0] <= out[0][0] + 1]
    m = re.match(r"\d+", num or "")
    if m:
        out = [x for x in out if any(house_score(r["houses"], int(m.group(0)), "") > 0 for r in x[2])] or out
    by = {}
    for x in out:                              # «Шевченка» and «ШевченкаТГ» are one button
        by.setdefault(" ".join(sorted(t for t in _nm_tk(x[1]) if len(t) > 2)), pretty(x[1].strip()))
    return list(by.values())[:limit]


LAY = dict(zip("qwertyuiop[]asdfghjkl;'zxcvbnm,.`", "йцукенгшщзхїфівапролджєячсмитьбю'"))
TRL = (("shch", "щ"), ("sch", "щ"), ("zh", "ж"), ("kh", "х"), ("ts", "ц"), ("ch", "ч"), ("sh", "ш"), ("yu", "ю"), ("ju", "ю"), ("iu", "ю"), ("ya", "я"), ("ja", "я"),
       ("ia", "я"), ("ye", "є"), ("je", "є"), ("ie", "є"), ("yi", "ї"), ("yo", "йо"), *zip("abvwhgdezyijkcqlmnoprstuf", "абввггдезиійккклмнопрстуф"), ("x", "кс"), ("'", "ь"))


def from_keys(text, data=None):
    """«Perekopska 146» and «Gthtrjgcmrf 146» (the keyboard left in English) → «перекопська 146», like the site. Only when the result is
    surely a street — English words, links and commands stay as they are."""
    t = (text or "").strip()
    if not 4 <= len(t) <= 60 or re.search(r"[а-яіїєґ]{2}|[@/?!]|\w\.\w{2,}", t, re.I) or not re.search(r"[a-z]{4}", t, re.I):
        return text
    lay = " ".join(re.sub(r"[a-z\[\];',.`]", lambda m: LAY[m.group(0)], w) if not w[0].isdigit() else w for w in re.sub(r",(?=\s)", " ", t.lower()).split())
    lat = t.lower()
    for a, b in TRL:
        lat = lat.replace(a, b)
    R = rows(data)

    def sure(c, near):
        w = [x for x in ns_of(parse(c)[0]).split(" ") if len(x) > 1]
        if not w or len("".join(w)) < 4:
            return False
        if near:
            N = nearest_name(parse(c)[0], data)
            return bool(N and N["d"] <= 1 and len(N["names"]) == 1 and min(map(len, w)) >= 6)
        ok = lambda tk: all(any(x.startswith(a) and len(x) - len(a) <= 1 for x in tk) for a in w)  # noqa: E731
        return any(ok(r["tk"]) for r in R) or any(ok(x.split(" ")) for p in (aliases() or []) for x in p) or any(ok(ns_of(n).split(" ")) for n in known())
    for near in (False, True):
        for c in (lay, lat, from_ru(lat)):
            if sure(c, near):
                street, num = parse(c)
                N = nearest_name(street, data)     # «Перекопска» → «Перекопська», so the answer shows the proper name
                if N and len(N["names"]) == 1 and N["d"] <= 2:
                    street = pretty(N["names"][0].strip())
                elif not N:                        # a short name («Miru» → «Миру»): nearest_name looks from 5 letters
                    street = next((pretty(n.strip()) for n, t, _ in _names(data) if t == _nm_tk(street)), street)
                return f"{street[:1].upper()}{street[1:]} {num}".strip()
    return text


def whole_rows(words, hits):
    """The whole name typed: «Новий 45» is only the lane Новий, never «Новицького», whose name begins the same way."""
    words = [w for w in words if not w.isdigit()]
    f = [r for r in hits if words and all(w in r["tk"] for w in words)]
    return f if len(f) < len(hits) and any("/" not in r["street"] for r in f) else list(hits)


def alias_exact(raw, al=None):
    """A renamed street typed by its full name («Латиських стрільців», «2-а Комарова»): both of its names, else None.
    Then only that street counts — never a look-alike by one word («Січових стрільців», «Забалківська (Комарова)»)."""
    al = aliases() if al is None else al
    tw = [w for w in norm(raw).split(" ") if len(w) > 1 or w.isdigit()]
    if len(tw) < 2 or not al:
        return None

    def v(w):
        r = re.sub(r"[аеиоуяюь]+$", "", w)
        return r if len(r) >= 3 else w
    names = []
    for a, b in al:
        for x, y in ((a, b), (b, a)):
            tk = [w for w in x.split(" ") if len(w) > 1 or w.isdigit()]
            if len(tk) == len(tw) and all(any(t == w or (len(w) >= 4 and v(t) == v(w)) for t in tk) for w in tw):
                names += [n for n in (x, y) if n not in names]
    for a, b in al if names else ():          # «Генерала Видригана» → «Широка» → the file's plain «Видригана»
        for x, y in ((a, b), (b, a)):
            if y in names and x not in names and set(x.split(" ")) < set(names[0].split(" ")) | set(tw):
                names.append(x)
    return names or None


def exact_rows(names, R):
    out = []
    for n in names:
        for r in strict_hits(n, R, last=False):
            if r not in out:
                out.append(r)
    return out



CITYD = re.compile(r"район|центр|житлоселищ|воєнк|забалк|таврійськ|сухарк|автовокзал|шуменськ|північн|корабел|суворов|острів|хбк|нафтогаван|бериславськ|херсон", re.I)


def city_rows(R):
    """Kherson's own rows: a city renaming («Ломоносова → Святомиколаївська») never leads to a village street of the same old name."""
    return [r for r in R if not r.get("d") or CITYD.search(r["d"])]


_VAL = []


def valiases():
    """Renamings in the villages of the hromada (the site keeps them in index.html): {village: [(old, new), …]}."""
    if not _VAL:
        try:
            m = re.search(r"const VALIAS_RAW=(\{.*?\]\]\});", (ROOT / "index.html").read_text(encoding="utf-8"), re.S)
            _VAL.append({v: [(o, n) for o, n in l] for v, l in json.loads(m.group(1)).items()})
        except Exception:  # noqa: BLE001
            _VAL.append({})
    return _VAL[0]


_NOVIL = []


def _novil():
    """{word: village} — villages of the hromada that the file may not have (const NOVIL in index.html), with their case endings («в Антонівці»)."""
    if not _NOVIL:
        out = {}
        try:
            m = re.search(r"const NOVIL=(\[\[.*?\]\]);", (ROOT / "index.html").read_text(encoding="utf-8"), re.S)
            for names in json.loads(m.group(1).replace("'", '"')):
                for n in names:
                    k = norm(n)
                    if k.endswith("ка"):
                        forms = [k, k[:-1] + "и", k[:-1] + "у", k[:-2] + "ци", k[:-1] + "е"]
                    elif k.endswith("ое"):
                        forms = [k, k[:-1] + "м", k[:-1] + "го"]
                    elif k.endswith("е"):
                        forms = [k, k[:-1] + "ому", k[:-1] + "ого"]
                    else:
                        forms = [k, k[:-1] + "ах"]
                    out.update({f: names[0] for f in forms})
        except Exception as e:  # noqa: BLE001
            print("addr: villages", e)
        _NOVIL.append(out)
    return _NOVIL[0]


def gone_village(text, data=None):
    """«Антонівка, Садова 5» → «Антонівка» when the file has no such village: its street must never get the підчерга of a city street with
    the same name (the same rule as villageGone on the site). «» otherwise; «Сонячне 5» alone may be a street with a wrong ending."""
    ws = [w for w in norm(text or "").split(" ") if len(w) > 1 and not w[0].isdigit()]
    names = _novil()
    hit = [w for w in ws if w in names]
    if not hit:
        return ""
    if re.search(r"\d", text) and not [w for w in ws if w not in names and w not in ("село", "селище", "вул", "вулиця", "вулица", "улица", "пров", "провулок")]:
        return ""
    forms = {w for w, v in names.items() if v == names[hit[0]]}
    if any(forms & (set(r["tk"]) | set(norm(r["d"] or "").split(" "))) for r in rows(data)):
        return ""
    return names[hit[0]]


def village_rename(d, street, vr):
    """«Михайла Дрознеса» typed in Степанівка → «Ломоносова», the name the file still uses (when the file has no street by the new name)."""
    words = [w for w in ns_of(street).split(" ") if len(w) > 1]
    if not words or [r for r in vr if all(any(t.startswith(w) for t in r["tk"]) for w in words)]:
        return street
    va = [o for o, n in valiases().get(re.sub(r"^с\.\s*", "", d), []) if all(any(t.startswith(w) for t in ns_of(n).split(" ")) for w in words)]
    return va[0] if len(va) == 1 else street


def d_parts(d):
    """A Kherson street name is one street in any block of the file: all city districts are one place; villages are their own."""
    t = str(d or "").strip()
    if not t or re.match(r"^(м\.?\s*)?херсон$", t, re.I):
        return []
    if CITYD.search(t):
        return ["місто"]
    return [x.strip().lower() for x in re.split(r"\s*,\s*", t) if x.strip()]


def d_groups(ds):
    """Districts written loosely in the file: «Центр» lies inside «Центр, Дніпровський район» — one district (like the site)."""
    ds = list(dict.fromkeys(ds))
    P = [d_parts(d) for d in ds]
    g = list(range(len(ds)))

    def f(i):
        while g[i] != i:
            i = g[i]
        return i
    for i in range(len(ds)):
        for j in range(i + 1, len(ds)):
            if not P[i] or not P[j] or all(x in P[j] for x in P[i]) or all(x in P[i] for x in P[j]):
                g[f(i)] = f(j)
    return {d: f(i) for i, d in enumerate(ds)}


def num_name(v):
    """A name with its own number, which is not a house: «40 лет Октября», «21 Січня», «Січня 9», «8 Марта 5» → (street, house), else None."""
    H = r"(?:[,\s]+(?:№\s*)?(\d+)\s*([а-яіїєa-z])?(?:\s*/\s*\d+)?)?$"
    m = re.match(r"^(\d+)\s*-?\s*(лет|років|рокив|летия|летие|річчя)\s+(жовтня|октября|срср|ссср|перемоги|победы)" + H, v, re.I)
    if m:
        w, years = m.group(3).lower(), m.group(2).lower() in ("лет", "років", "рокив")
        st = f"{m.group(1)} років Жовтня" if w[:2] in ("жо", "ок") else f"{m.group(1)}-річчя СРСР" if w[0] == "с" else f"{m.group(1)}{' років' if years else '-річчя'} Перемоги"
        return st, m.group(4) + (m.group(5) or "") if m.group(4) else ""
    m = re.match(r"^(49|295)\s*-?\s*(?:ї|ої|ой|й|а|я)?\s+((?:гвард|херсонс\S*\s+стр)[^\d]*?)" + H, v, re.I)
    if m:
        return f"{m.group(1)} {ru_name(m.group(2))}", m.group(3) + (m.group(4) or "") if m.group(3) else ""
    m = re.match(r"^(8|9|21)(?:\s*-?\s*(?:го|ого|є|е|а))?\s*(січня|января|березня|марта)" + H, v, re.I)
    d, n = (m.group(1), m.group(2)) if m else ("", "")
    if not m:
        m = re.match(r"^(січня|января|березня|марта)\s*(8|9|21)" + H, v, re.I)
        if not m:
            return None
        n, d = m.group(1), m.group(2)
    b = n[0].lower() in "бм"
    return (("Березня " if b else "Січня ") + d, m.group(3) + (m.group(4) or "") if m.group(3) else "") if b == (d == "8") else None


def parse(text):
    v = re.sub(r"(^|[\s,])\d{5}(?=[\s,]|$)", " ", text.strip())          # postcode «73000»
    v = re.sub(r"(^|[\s,])(україна|украина|херсонськ[а-яії]*\s+(?:обл[а-яії]*|р-н|район[а-яії]*)|херсонск[а-яи]*\s+(?:обл[а-яи]*|р-н|район[а-яи]*))\.?(?=[\s,]|$)",
               " ", v, flags=re.I)
    v = CITY.sub("", re.sub(r"^[\s,]+", "", v))
    v = re.sub(r"(^|[\s,])49\s*(?:-?\s*(?:ї|ої|ой|а))?\s*(?:хгд|гхд)(?![а-яіїєґ])", r"\1 49 Гвардійської Херсонської дивізії", v, flags=re.I).strip()   # 29.12: «49 ХГД 3»
    # «лет Херсона», «200 років Херсона», «рокив херсона» — people drop the «200» or write it in Russian
    v = re.sub(r"(?:^|(?<=[\s,]))(?:200\s*[-–]?\s*)?(?:лет|летия|летие|років|рокив|роки|річчя|річчя|риччя|рiччя)\s+херсон[а-яіїєa-z]*", "200-річчя Херсона", v, flags=re.I)
    v = re.sub(r"(^|[\s,])(?:200\s*)?р\.?\s*херсон[а-яіїє]*", r"\g<1>200-річчя Херсона", v, flags=re.I)
    v = re.sub(r"(^|[\s,])(?:\d+\s*(?:-?\s*[йи]\s*)?(?:км|километр\S*|кілометр\S*)|км)\.?(?:\s*\d+)?(?=[\s,]|$)", r"\1", v, flags=re.I)   # «Миколаївське шосе 5 км»: not house 5
    v = re.sub(r"(^|[\s,])(кв|квартира)\.?\s*\d+\S*", " ", v, flags=re.I)
    v = re.sub(r"(^|[\s,])(корпус|корп|секція|секц|під['’ʼ]?їзд|підїзд|поверх|пов)\.?\s*№?\s*\d+\S*", " ", v, flags=re.I)
    v = re.sub(r"(\d)\s*,?\s*к\.?\s*\d+(?=[\s,]|$)", r"\1", v, flags=re.I)            # «16 к2» — корпус 2 of house 16
    v = re.sub(r"(\d[а-яіїєa-z]?)\s+\d+\s*(?:-?[йи]\s*)?(?:корпус|корп)\S*", r"\1", v, flags=re.I)   # «49 3 корпус»
    v = re.sub(r"(^|[\s,])(вул|просп)(?=[а-яіїєґ]{4,})", r"\1", v, flags=re.I)     # «вулракетна» — «вул» glued to the name
    v = re.sub(r"(\d)\s*[-–]\s*([а-яіїєa-z])\s*$", r"\1\2", v, flags=re.I)
    v = re.sub(r"(\d)\s+([а-яіїєa-z])\s*$", r"\1\2", v, flags=re.I)       # «17 д» at the end is house 17Д
    v = re.sub(r"([а-яіїєґ]{4})(?:буд|будинок)\.?\s*(?=№?\s*\d)", r"\1 ", v, flags=re.I)        # «І.Куликабуд.100» — «буд» glued to the street
    v = re.sub(r"(^|[\s,])(д|б|буд|будинок|дом)\.?\s*(?=\d)", r"\1", v, flags=re.I)
    v = re.sub(r"([а-яіїєґ’'ʼ.])(\d+)\s*([а-яіїєa-z]?)\s*$", r"\1 \2\3", v, flags=re.I)
    v = " ".join(w for w in v.split() if w and w.lower().replace(".", "").replace(",", "") not in TYPEW).strip(", ")
    own = num_name(v)
    if own:
        return own
    num = ""
    m = re.match(r"^(.*?\S)[,\s]+(?:№\s*)?(\d+)\s*([а-яіїєa-z])?(?:\s*/\s*\d+)?$", v, re.I)
    if m and not re.search(r"[a-zа-яіїєґ]", m.group(1), re.I):
        m = None
    if m:
        v, num = m.group(1), m.group(2) + (m.group(3) or "")
    else:
        m = re.match(r"^(\d+)\s*([а-яіїєa-z])?[,\s]+(\D.*)$", v, re.I)
        if m:
            num, v = m.group(1) + (m.group(2) or ""), m.group(3)
    return ru_name(v.rstrip(", ")), num


def looks_like_address(text):
    t = (text or "").strip()
    return (3 <= len(t) <= 60 and not t.startswith("/") and "?" not in t
            and re.search(r"[А-ЯІЇЄҐа-яіїєґA-Za-z]{3,}", t) and re.search(r"\d", t)
            and not re.fullmatch(r"\s*(?:підчерга\s*)?\d\s*[.,]\s*\d\s*", t, re.I)
            and not re.search(r"\b[1-6]\s*[.,]\s*[1-9]\b", t)                              # «коли буде світло в 4.1»: a підчерга, not a house
            and not re.search(r"\b(?:коли|когда|чому|почему|чи|який|яка|яке|які|какой|какая|скільки|сколько|де|где|графік|график)\b", t, re.I))


ASK = re.compile(r"(?<![\w])(?:яка|який|яке|які|какая|какой|какие|підкажіть|подскажите|скажіть|скажите|будь[\s-]+ласка|пожалуйста|"
                 r"(?:у|в)\s+(?:мене|меня|нас)|моя|мій|наша|наш|номер|група|групп?а|групу|черга|черги|чергу|очередь|очереди|підчерга|підчерги|підчергу|"
                 r"подочередь|по\s+адресу|за\s+адресою|адреса|адрес)(?![\w])|\?+", re.I)


def ask_strip(text):
    """«Лавреньова 22 яка група?», «яка черга у Ушакова 75» → «Лавреньова 22», «Ушакова 75»: the question around an address taken away."""
    t = ASK.sub(" ", text or "")
    t = re.sub(r"(?<![\w])(?:у|в|на|по|для)\s*$", "", re.sub(r"^\s*(?:у|в|на|по|для)(?![\w])", "", t.strip()))
    return re.sub(r"\s+", " ", t).strip(" ,.-—:")


_depth = [0]
QWORD = re.compile(r"(?i)коли|чому|де|як|скільки|що|чи|когда|почему|где|как|сколько|что|навіщо|зачем")
LWORD = re.compile(r"(?i)св[іиi]\S{0,3}л[аоуі]?|св[еє]т\S{0,2}|світл\S*|електр\S*|электр\S*|нема\S*|нету|нет|дали|дадуть|вода|води|воды|газ\S*|тепл\S*|"
                   r"зник\S*|відключ\S*|выключ\S*|досі|досих|ще|уже|вже|було|була|був|темно")
FIRST_NAME = re.compile(r"(?i)(?:івана|ивана|петра|павла|георгія|георгия|юрія|юрия|володимира|владимира|миколи|николая|олександра|александра|"
                        r"сергія|сергея|андрія|андрея|василя|василия|михайла|михаила|тараса|степана|богдана|дмитра|дмитрия|григорія|григория|"
                        r"олексія|алексея|якова|федора|леоніда|леонида|бориса|віктора|виктора|анатолія|анатолия|ярослава|романа|ігоря|игоря|"
                        r"лесі|леси|марії|марии|валентини|валентины|героїв|героев|ольги|ганни|анни|катерини|екатерины|олени|елены|софії|софии|героя|академіка|академика)")


def street_only(text, data=None):
    """«Вишнева» with no house number: the rows of that street (exact name or its other name), else []."""
    t = (text or "").strip()
    if gone_village(t, data):
        return []
    own = num_name(parse(t)[0])
    if own and not parse(t)[1]:            # «21 Січня», «40 лет Октября»: the number is the name's own
        w = [x for x in ns_of(own[0]).split(" ") if len(x) > 1 or x.isdigit()]
        return [r for r in rows(data) if all(x in r["tk"] for x in w)]
    named = re.sub(r"(?<!\S)\d+\s*-\s*[а-яіїєґ’']+|(?<!\S)\d+(?=[а-яіїєґ])", "", t, flags=re.I)   # «200-річчя Херсона», «28-ї армії», «40років Жовтня»
    if not (3 <= len(t) <= 40) or re.search(r"\d", named) or len(t.split()) > 4 or t.startswith("/") or "?" in t:
        return []
    al = aliases()
    R = rows(data)

    def lookup(q):
        street, _ = parse(q)
        ex = alias_exact(street, al)
        if ex:
            return exact_rows(ex, city_rows(R))
        words = [w for w in ns_of(street).split(" ") if len(w) > 1]
        if not words or len("".join(words)) < 4:
            return []
        hits = [r for r in R if all(any(t_.startswith(w) for t_ in r["tk"]) for w in words)]
        for alt in alias_for(street, al or []):
            for r in strict_hits(alt, city_rows(R), last=False):
                if r not in hits:
                    hits.append(r)
        if not hits and len(words) == 2:      # «Івана Вазова»: the file writes the first name as an initial («ВазоваІ»)
            for i in (0, 1):
                name, first = words[1 - i], words[i]
                hh = [r for r in R if any(t_.startswith(name) for t_ in r["tk"]) and first[:1] in [t_ for t_ in r["tk"] if len(t_) == 1]]
                if hh:
                    return hh
        if not hits and any(w.endswith("ко") and len(w) >= 6 for w in words):   # «Шовкуненко»: the file has the genitive «Шовкуненка»
            return lookup(" ".join(w[:-1] + "а" if w.endswith("ко") and len(w) >= 6 else w for w in words))
        return hits

    hits = lookup(t)
    if not hits and re.search(r"[а-яё]", t, re.I) and RU_HINT.search(t):
        alt = from_ru(t)
        if alt and alt != t.lower():
            hits = lookup(alt)
    if not hits and not village(t, data):
        rn = real_name(parse(t)[0], data)
        if rn and rn[0]:
            return lookup(rn[0]) if rn[1] else []
    if not hits and not village(t, data):   # «Валентини Крицак Армії»: one word too many — drop one, all the rest must lead to one street
        ws = [w for w in re.findall(r"[А-Яа-яІіЇїЄєҐґ'’ʼ0-9]+", t) if w.lower() not in PREP_NS]
        if 3 <= len(ws) <= 4:
            found = {}
            for i in range(len(ws)):
                part = " ".join(ws[:i] + ws[i + 1:])
                if len(part) >= 5:
                    for r in lookup(part):
                        found.setdefault(re.sub(r"\s*\(.*?\)", "", r["street"]).split("/")[0].strip(), []).append(r)
            if len(found) == 1:
                hits = list({id(r): r for r in next(iter(found.values()))}.values())
    if not hits:                          # a typo or a Russian ending («гвардейской дивизии»): the one closest street, like find_loose
        try:
            st0, _ = parse(t)
            ru = from_ru(st0)
            words = [w for w in ns_of(ru or st0).split(" ") if len(w) > 1 and w not in PREP_NS]
            if RU_HINT.search(t) and words and len("".join(words)) >= 6:   # only a Russian spelling, not any typo
                for r in R:
                    r.setdefault("ns", " ".join(r["tk"]))
                canon = best_name(words, loose_rows(words, R))
                if canon:
                    hits = lookup(canon)
        except Exception:  # noqa: BLE001
            pass
    if not hits and TITLES.search(t):     # «академіка Тарле»: the file has just «Тарле»
        hits = lookup(TITLES.sub(" ", t))
    if not hits and _depth[0] < 2:        # «миру свила», «бучми девятиетажка» (a story after the street), «георгия вазова» (a first name)
        ws = [w for w in re.findall(r"[А-Яа-яІіЇїЄєҐґ'’ʼ0-9-]+", t) if w.lower() not in PREP_NS]
        # a question («коли», «чому», «де»…) is not an address; the words about light, water and gas are not a street
        if 2 <= len(ws) <= 4 and not any(QWORD.fullmatch(w) for w in ws):
            ws2 = [w for w in ws if not LWORD.fullmatch(w)]
            parts = [" ".join(ws2[:k]) for k in range(len(ws2), 0, -1)] if len(ws2) < len(ws) else []
            parts += [" ".join(ws[:k]) for k in range(len(ws) - 1, 0, -1)]
            if FIRST_NAME.fullmatch(ws[0]):
                parts.append(" ".join(ws[1:]))
            _depth[0] += 1
            try:
                for part in dict.fromkeys(parts):
                    if len(part.replace(" ", "")) < 4 or not TITLES.sub(" ", part).strip() or LWORD.fullmatch(part):
                        continue
                    hh = street_only(part, data)
                    w = max(ns_of(part).split(" "), key=len)
                    # every row found carries that word nearly whole («чорноморска» ~ «чорноморська», but «центр» is not «центральна»)
                    if hh and len(w) >= 4 and all(any(t_.startswith(w[:-1]) and len(t_) - len(w) <= 2 for t_ in r["tk"]) for r in hh):
                        hits = hh
                        break
            finally:
                _depth[0] -= 1
    if not hits:                          # any typo in a street that exists, when it can only be one street
        try:
            hits = typo_rows(parse(t)[0], data)
        except Exception:  # noqa: BLE001
            hits = []
    return hits


RUW = {"улица": "", "ул": "", "переулок": "провулок", "пер": "провулок", "площадь": "площа", "шоссе": "шосе", "суворова": "суворова"}
_RU = []


def ru_table():
    """Russian street names → the file's Ukrainian ones: const RU_RAW in index.html, one list for the site and the bot."""
    if not _RU:
        t = {"adj": {}, "word": {}, "phrase": {}}
        try:
            m = re.search(r"^const RU_RAW=(\{.*\});$", (ROOT / "index.html").read_text(encoding="utf-8"), re.M)
            raw = json.loads(m.group(1))
            t = {"adj": dict(x.split("=") for x in raw["adj"].split()), "word": dict(x.split("=") for x in raw["word"].split()), "phrase": raw["phrase"]}
        except Exception as e:  # noqa: BLE001
            print("addr: ru", e)
        _RU.append(t)
    return _RU[0]


def ru_word(w, many=False):
    """One word, the same as ruWord on the site: «Полевая» → «польова», «Северной» → «північна»; not Russian → as it was."""
    T, k = ru_table(), norm(w)
    if k in T["word"]:
        return w if T["word"][k] == w.lower() else T["word"][k]
    if len(k) < 4:
        return w
    m = re.match(r"^(.+?)(ая|яя|ои|ую|юю|еи|ое|ее|и|е|а)$", k)
    a = m and T["adj"].get(m.group(1))
    if a:
        u, e = a.replace("!", ""), m.group(2)
        if e == "ои" and a == u:
            if w.lower().endswith("ої"):
                return w
            if many:                       # «Украинской армии»: the genitive
                return u + "ої"
        so = u == "літн"
        r = u + (("ій" if so else "ий") if e == "и" or e == "ои" and a != u else ("є" if so else "е") if e in ("ое", "ее", "е") else "я" if so else "а")
        return w if norm(r) == k else r
    if len(w) < 5:
        return w
    for a_, b_ in ((r"([сц])кая$", r"\1ька"), (r"([а-яіїєґ])ая$", r"\1а"), ("яя$", "я"), (r"([сц])кое$", r"\1ьке"), (r"([сц])кой$", r"\1ької"), (r"([сц])ка$", r"\1ька"),
                   (r"([сц])кий$", r"\1ький"), ("ый$", "ий")):
        w = re.sub(a_, b_, w, flags=re.I)
    return w


def ru_name(s):
    """The typed street name, read as Russian when it is Russian; «Польовій» is «Польова», not the lane «Польовий»."""
    if not re.search("[а-яё]", s, re.I):
        return s
    p = ru_table()["phrase"].get(norm(s))
    if p:
        return p

    many = sum(len(w) > 2 and not re.search(r"\d", w) for w in s.split()) > 1

    def one(w):
        r = ru_word(w, many)
        if r != w or not re.search("[а-яіїєґ]{3}ій$", w, re.I):
            return r
        f = w[:-2] + "а"
        return f if norm(f) in _tokens() else w
    o = "".join(one(w) for w in re.split(r"(\s+)", s))
    return s if o == s else o[:1].upper() + o[1:]


_TOK = {}


def _tokens():
    """All the words of the file's street names."""
    k = DATA.stat().st_mtime_ns
    if _TOK.get("k") != k:
        _TOK.update(k=k, v={t for r in rows() for t in r["tk"]})
    return _TOK["v"]


RU_HINT = re.compile(r"ая\b|ой\b|ое\b|ский\b|ское\b|ый\b|ы|э|ё|улица|ул\.|независим|победы|мира\b|строител|переулок|площадь|шоссе|никола|нефтяник", re.I)


def from_ru(v):
    """A Russian spelling → the Ukrainian one the file uses (the same rules as the site): «Николаевское шоссе» → «миколаївське шосе»."""
    out = []
    for w in re.split(r"(\s+)", v.lower().replace("ё", "е")):
        k = re.sub(r"[,.]+$", "", w)
        if k in RUW:
            out.append(RUW[k])
            continue
        u = ru_word(k, len(v.split()) > 1)
        if u != k:
            out.append(u)
            continue
        w = re.sub(r"^никола", "микола", w)
        for a_, b_ in (("ское$", "ське"), ("ский$", "ський"), ("аевськ|аевск", "аївськ"), ("аев$", "аїв"), ("ый$", "ий"), ("ская$", "ська"), ("цкая$", "цька"),
                       ("ской$", "ської"), ("([а-я])ая$", r"\1а")):
            w = re.sub(a_, b_, w)
        out.append(w.replace("ы", "и").replace("э", "е"))
    return re.sub(r"\s+", " ", "".join(out)).strip()


_FIXES = []


def fixes():
    """Corrections from residents, kept in the site (const FIXES): the same house → another підчерга while the file still says «file»."""
    if not _FIXES:
        try:
            m = re.search(r"const FIXES=(\[.*?\]);", (ROOT / "index.html").read_text(encoding="utf-8"), re.S)
            js = m.group(1) if m else "[]"
            js = re.sub(r"([{,])\s*(\w+)\s*:", r'\1"\2":', js).replace("'", '"')
            _FIXES.append(json.loads(js))
        except Exception as e:  # noqa: BLE001
            print("addr: fixes", e)
            _FIXES.append([])
    return _FIXES[0]


def village(text, data=None):
    """«Степанівка», «Селянська Степанівка», «с. Степанівка, Шкільна 5» → (the village as the file names it, the rest of
    the text, its rows); None when no village is named. The same rule as the site: a word of 5+ letters equal to the
    village's name, or its beginning (6+) unless that beginning is also a street's word («Зелений 1» is a street)."""
    R = rows(data)
    stk = {t for r in R for t in r["tk"]}
    words = re.split(r"[\s,]+", (text or "").strip())
    tw = [ns_of(w) for w in words]
    hit = []
    for v, l in valiases().items():
        vd = next((r["d"] for r in R if r["d"] and not CITYD.search(r["d"]) and re.sub(r"^с\.\s*", "", r["d"]) == v), None)
        for o, n in l:
            nt = ns_of(n).split(" ")
            city = any(all(any(t.startswith(w) for t in r["tk"]) for w in nt) for r in city_rows(R)) or \
                any(all(any(t.startswith(w) for t in x.split(" ")) for w in nt) for p in (aliases() or []) for x in p)
            if vd and len(nt) >= 2 and all(w in tw for w in nt) and not city and ns_of(v) not in tw:
                hit.append((vd, o, nt))
    if len(hit) == 1:                     # «Михайла Дрознеса 5» → Степанівка, «Ломоносова 5» (the file's name)
        vd, o, nt = hit[0]
        rest = " ".join([o] + [w for w, t in zip(words, tw) if t not in nt]).strip(" ,.")
        return vd, rest, [r for r in R if r["d"] == vd]
    for d in sorted({r["d"] for r in R if r["d"] and not CITYD.search(r["d"])}, key=len, reverse=True):
        vt = ns_of(re.sub(r"^с\.\s*", "", d)).split(" ")
        for i, w in enumerate(words):
            nw = ns_of(w)
            if len(nw) >= 5 and any(t == nw or (len(nw) >= 6 and t.startswith(nw) and nw not in stk)
                                    or (len(nw) >= 7 and nw not in stk and lev(nw, t) <= (2 if len(t) >= 9 else 1)) for t in vt):   # «Степановка», «Чернобаевка»
                rest = " ".join(x for j, x in enumerate(words) if j != i and not re.fullmatch(r"(?:с|село|вул|вулиця)\.?", x, re.I)).strip(" ,.")
                return d, rest, [r for r in R if r["d"] == d]
    return None


# ---- looser reading of what people type: cases, typos, an address inside a sentence (the same steps as the site's core()) ----
@lru_cache(maxsize=65536)
def lev(a, b):
    """Typo distance; two swapped letters count as one mistake."""
    if abs(len(a) - len(b)) > 2:
        return 9
    pp, p = None, list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        c = [i]
        for j in range(1, len(b) + 1):
            v = min(p[j] + 1, c[j - 1] + 1, p[j - 1] + (a[i - 1] != b[j - 1]))
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                v = min(v, pp[j - 2] + 1)
            c.append(v)
        pp, p = p, c
    return p[len(b)]


def stem(w):
    return w[:-2] if len(w) >= 6 else w[:-1] if len(w) >= 5 else w


def loose_rows(words, R):
    """The rows of the street that the typed words reach: a case ending («Перекопській»), a missing vowel ending, the last word,
    then typos — in the order the site tries them. Empty when nothing is close."""
    def by(f):
        return [r for r in R if f(r["tk"])]

    def sw(w):
        return lambda tk: any(t.startswith(w) for t in tk)

    def close(h, ws, extra):
        return [r for r in h if all(any(t.startswith(w) and len(t) <= len(w) + extra for t in r["tk"]) for w in ws)]
    cand = []
    st = [stem(w) for w in words]
    h = by(lambda tk: all(sw(w)(tk) for w in st))
    if h:
        c = close(h, st, 3)
        if c:
            return c
        cand = h
    vs = [(lambda r_: r_ if len(r_) >= 3 else w)(re.sub(r"[аеиоуяюь]+$", "", w)) for w in words]
    h = by(lambda tk: all(sw(w)(tk) for w in vs))
    if h:
        c = close(h, vs, 1)
        if c:
            return c
        cand = cand or h
    if len(words) > 1 and len(words[-1]) >= 4 and not words[-1].startswith("балк"):
        w = words[-1]
        h = by(sw(w)) or by(sw(stem(w)))
        if h:
            c = close(h, [w], 2)
            if c:
                return c
            cand = cand or h
    if cand:
        return cand
    ws = [w for w in words if len(w) >= 4]
    if not ws:
        return []

    def fz(tks):
        for w in ws:
            th = 2 if len(w) >= 7 else 1
            # two mistakes only when the first letter is right: «бородина» is not «Сорокіна» (27.12)
            if not any(((lambda d: d <= 1 or d <= th and t[0] == w[0])(lev(w, t)) or (len(t) > len(w) and lev(w, t[:len(w)]) <= 1)) if len(w) > 4
                       else (t[0] == w[0] and lev(w, t) <= 1) for t in tks):
                return False
        return True
    ok = {r["ns"] for r in R if fz(r["tk"])}
    return [r for r in R if r["ns"] in ok]


PREP_NS = {"на", "по", "биля", "коло", "за", "при", "вид", "до", "из", "зи", "про", "над", "под", "миж", "через", "вулици", "вулицю", "вулицею",
           "проспекту", "провулку", "бульвару", "площи"}


def best_name(words, hits, fem=False):
    """ONE street name out of the rows that the typed words reach: simple names («Виноградна»), not the crossings
    («Перекопська/Матроська»), the closest to what was typed. Two equally close different streets → None (a person must choose)."""
    names = {}
    for r in hits:
        nm = re.sub(r"\s*\(.*?\)", "", r["street"]).strip(" -.,")          # «Піонерська (Купецька)» is the street Піонерська
        names.setdefault(ns_of(nm), (ns_of(nm).split(" "), nm))
    if not names:
        return None
    simple = {k: v for k, v in names.items() if len([t for t in v[0] if len(t) > 1]) == len(words) and "/" not in v[1]}   # «ШовкуненкаО»: the initial О is not a word
    pool = simple or names

    def dist(tk):
        d = sum(min(min(lev(w, t), lev(w, t[:len(w)])) for t in tk) for w in words)
        return d + (2 if fem and tk[-1].endswith("и") else 0)     # «на Партизанській»: feminine, not «Партизанський провулок»
    ranked = sorted((dist(v[0]), v[1]) for v in pool.values())
    same = lambda nm: sorted(ns_of(nm).split(" "))  # noqa: E731
    if len(ranked) > 1 and ranked[0][0] == ranked[1][0] and same(ranked[0][1]) != same(ranked[1][1]):      # «Гордієнка Костя» and «Костя Гордієнка» are one street
        return None
    return ranked[0][1]


LEARNED = ROOT / "learned.json"          # spellings that the bot has learned from people (see bot.py: learn_from_fix, triage_misses)


def apply_learned(text):
    """«вищнева 4» → «Вишнева 4»: a spelling that people taught the bot, put in before any search (also when the street is in two places,
    so the person sees both instead of «не знайшов»). Text unchanged otherwise."""
    try:
        street, num = parse(text or "")
        words = [w for w in ns_of(street or text or "").split(" ") if len(w) > 1 and w not in PREP_NS and not w.isdigit()]
        canon = learned().get(" ".join(words)) if words else None
        if canon and not alias_name(street or text):
            return f"{canon} {num}".strip() if num else canon
    except Exception:  # noqa: BLE001
        pass
    return text


def learned():
    try:
        return json.loads(LEARNED.read_text(encoding="utf-8")).get("aliases", {})
    except Exception:  # noqa: BLE001
        return {}



TITLES = re.compile(r"(?i)(?<![а-яіїєґё])(?:академ[іи]ка|академика|профессора|професора|генерала|адмирала|адмірала|маршала|"
                    r"композитора|письменника|писателя|поэта|поета|художника|лікаря|врача|інженера|инженера|імені|имени)(?![а-яіїєґё])")


def typo_rows(street, data=None):
    """A typo in a street that exists («гвардійської диіізії», «мозолевс кого», «поркишева»): the rows of the one street it can only
    be, else []. Every typed word must either be found as it is or be at most 1 (long words: 2) letters away from a word of the same
    street; words split by a space are tried glued together. Several different streets → [] (the person chooses on the site)."""
    words = [w for w in ns_of(street).split(" ") if len(w) > 1 and w not in PREP_NS and not w.isdigit()]
    if not words or len("".join(words)) < 6 or alias_name(street):
        return []
    rn = real_name(street, data)
    if rn:
        w = _nm_tk(rn[0])
        return [r for r in rows(data) if all(a in r["tk"] for a in w)] if rn[1] else []
    R = rows(data)
    base = lambda r: re.sub(r"\s*\(.*?\)", "", r["street"]).split("/")[0].strip()  # noqa: E731
    if len(words) >= 2:                                    # «мозолевс кого» → «мозолевского»
        j = "".join(words)
        hh = [r for r in R if any(t.startswith(j) for t in r["tk"])]
        if hh and len({base(r) for r in hh}) == 1:
            return hh

    def close(w, t):
        if t.startswith(w):
            return True
        if len(w) < 5 or len(t) < 4:
            return False
        lim = 1 if len(w) < 7 else 2
        d = min(lev(w, t), lev(w, t[:len(w)]))
        return d <= 1 or d <= lim and t[0] == w[0]

    hits = [r for r in R if all(any(close(w, t) for t in r["tk"]) for w in words)]
    if not any(all(any(t.startswith(w) for t in r["tk"]) for w in words) for r in hits) and hits:
        names = {base(r) for r in hits}
        if len(names) == 1:
            return hits
        plain = [r for r in hits if "/" not in r["street"]]     # «шовкуненко»: ШовкуненкаО, not the corner «Левітана/Шовкуненка»
        if plain and len({base(r) for r in plain}) == 1:
            return plain
        # 28.12: «береславске» is closer to «Бериславське» than to «Бериславський» — one clearly nearest name wins
        dist = {}
        for r in plain or hits:
            tk = ns_of(base(r)).split(" ")
            dist.setdefault(base(r), sum(min(lev(w, t) for t in tk) for w in words))
        best = sorted(dist.items(), key=lambda kv: kv[1])
        if len(best) >= 2 and best[0][1] < best[1][1]:
            return [r for r in (plain or hits) if base(r) == best[0][0]]
    return []

def nearest_streets(phrase, data=None, limit=3):
    """The street names of the file that are closest to what was typed — [(distance, name)], best first. Only simple names with as many
    words as were typed (no crossings «A/B»). Used by the bot to fix typos of streets that exist."""
    words = [w for w in ns_of(phrase).split(" ") if len(w) > 1 and w not in PREP_NS]
    if not words:
        return []
    seen = {}
    for r in rows(data):
        nm = re.sub(r"\s*\(.*?\)", "", r["street"]).strip(" -.,")
        k = ns_of(nm)
        if "/" in nm or k in seen or len(k.split(" ")) != len(words):
            continue
        tk = k.split(" ")
        seen[k] = (sum(min(min(lev(w, t), lev(w, t[:len(w)])) for t in tk) for w in words), nm)
    return sorted(seen.values())[:limit]


def find_loose(text, data=None):
    """Like find(), but the street may have a case ending, a typo, a dash before the number. The street must be ONE street:
    two candidates → None (the site shows a list of them). Result carries 'fuzzy' (the name as the file has it)."""
    text = re.sub(r"(?<=[А-Яа-яІіЇїЄєҐґ'’ʼ])-(?=\d)", " ", text or "")
    street, num = parse(text)
    if not num or len(norm(street)) < 3 or gone_village(text, data):
        return None
    words = [w for w in ns_of(street).split(" ") if len(w) > 1 and w not in PREP_NS]
    if not words or alias_name(street) or num_name(street):
        return None                                            # a renamed street by its real name: not a typo of another one
    canon = learned().get(" ".join(words))                     # a spelling that people have taught the bot
    if canon:
        r = find(f"{canon} {num}", data)
        if r:
            return dict(r, street=canon, fuzzy=street.strip(), learned=True)
    vil = village(text, data)
    if vil:                                # «Чорнобаївка, Шкільна 5»: a typo is looked for in that village only, never in the city
        d, rest, R = vil
        street, num = parse(rest)
        words = [w for w in ns_of(street).split(" ") if len(w) > 1 and w not in PREP_NS]
        if not num or not words:
            return None
        for r in R:
            r.setdefault("ns", " ".join(r["tk"]))
        canon = best_name(words, loose_rows(words, R))
        r = canon and find(f"{d}, {canon} {num}", data)
        return dict(r, street=canon, fuzzy=street.strip()) if r and r.get("village") == d else None
    if real_name(street, data):
        return None                                            # find() has already read it by its nearest real name
    R = rows(data)
    for r in R:
        r.setdefault("ns", " ".join(r["tk"]))
    hits = loose_rows(words, R)
    raw = [w.lower() for w in re.findall(r"[А-Яа-яІіЇїЄєҐґ'’ʼ]+", street)]
    canon = best_name(words, hits, fem=any(w.endswith(("ій", "ої", "ою", "ую")) and len(w) >= 6 for w in raw))
    if not canon and len(words) == 2 and len(words[1]) <= 5:      # «мозолевс кого»: a space typed inside the word
        one = [words[0] + words[1]]
        canon = best_name(one, loose_rows(one, R))
    if not canon:
        return None
    r = find(f"{canon} {num}", data)
    return dict(r, street=canon, fuzzy=street.strip()) if r else None


STOPW = set("""добрий день вечір вечора ранку ночі доброго доброї здрастуйте привіт дякую дякуємо прошу будь ласка скажіть підкажіть допоможіть
хоть хоч лише только всего черга чергу черги очередь очереди
коли чому чи нас мене нам нема немає нету світла світло світлом електрики електрика струму струм вже вже ще досі знову сьогодні завтра
будинок будинку будинки дім дома домі мешкаю живу живемо проживаю адреса адресою адресі по на за біля коло район районі місто місті
години годину годин хвилин хвилини дні днів доби добу раз рази разів тому більше менше всього тільки доброго
добрый день вечер утра добрая здравствуйте привет спасибо прошу пожалуйста скажите подскажите помогите когда почему нас меня нет света свет
электричества дом дома живу живем улица ул проспект переулок вул просп пров""".split())
UNIT_AFTER = re.compile(r"^(год|хв|мин|дн|дні|доб|раз|рок|рік|тис|грн|шт|осіб|люд|діт|кв|кімн|поверх|пов\b|мін|час|ден|дня|дней|лет|год)", re.I)


TIMEPREP = {"після", "пiсля", "после", "від", "вiд", "от", "до", "о", "об", "з", "із", "с", "со", "близько", "около", "приблизно", "десь", "вже", "уже",
            "годин", "година", "години", "час", "часа", "часов",
            "в", "во"}                             # 29.12: «должны были дать в 12» became «Білі Акації 12»


def sentence_candidates(text):
    """The (street words, house) pairs that look like an address inside a sentence — whether or not the street exists."""
    out = []
    toks = list(re.finditer(r"[А-Яа-яІіЇїЄєҐґA-Za-z][А-Яа-яІіЇїЄєҐґA-Za-z'’ʼ.\-]*|\d+(?:[:.]\d+)?[а-яіїєґ]?", text or ""))
    for i, t in enumerate(toks):
        m = re.fullmatch(r"(\d{1,3})([а-яіїєґ]?)", t.group(0), re.I)
        if not m:
            continue
        after = toks[i + 1].group(0) if i + 1 < len(toks) else ""
        if re.search(r"\d\s*/\s*$", text[max(0, t.start() - 6):t.start()]):
            continue                                    # «30/1»: the 1 is the corner street's number, not this house
        if UNIT_AFTER.match(after) or re.match(r"\s*[:]\d", text[t.end():t.end() + 3]) or re.match(r"\d", text[t.end():t.end() + 1]):
            continue
        if re.match(r"\s*-\s*(?:ї|ої|ой|ий|й|у|ю|го|ти|ці|ої)\b", text[t.end():t.end() + 5], re.I):
            continue                                    # «після 18-ї години», «з 6-ти»: an hour, not a house
        prev = toks[i - 1].group(0).lower() if i else ""
        if prev in TIMEPREP:
            continue                                    # «після 18», «до 21», «близько 17»: a time
        run = []
        for j in range(i - 1, max(-1, i - 6), -1):                       # the words stuck to the number, up to a comma or a stop word
            x = toks[j]
            if run and "," in text[x.end():toks[j + 1].start()]:
                break
            w = x.group(0).lower().strip(".")
            if w in STOPW or len(w) < 3 or re.fullmatch(r"\d+.*", w):
                if run:
                    break
                continue
            run.append(x.group(0))
            if len(run) == 3:
                break
        if run:
            out.append((list(reversed(run)), m.group(1) + m.group(2)))
    return out


def find_in_sentence(text, data=None):
    """An address inside a sentence: «добрий день, у нас немає світла, Перекопська 146, коли дадуть?» → the result of find()
    for «Перекопська 146». Looks at the words just before a house number; not at «3 години», «2 рази», «о 15:00»."""
    if gone_village(text, data):           # the candidate below would lose the village («Антонівка, Садова 5» → «Садова 5»)
        return None
    for run, house in sentence_candidates(text):
        stop = next((j for j in range(len(run)) if len(run) - j >= 2 and (alias_name(" ".join(run[j:])) or gone_name(" ".join(run[j:]), data))), None)
        for k in range(len(run) if stop is None else stop + 1):   # the longest tail of the run that makes an address
            if stop is not None and k == stop and (gone_name(" ".join(run[k:]), data)
                                                    or not exact_rows(alias_exact(" ".join(run[k:])) or [], city_rows(rows(data)))):
                break                                   # «Латиських стрільців» is not in the file — not «Січових стрільців»
            cand = " ".join(run[k:])
            for fn in (find, find_loose):
                try:
                    r = fn(f"{cand} {house}", data)
                except Exception:  # noqa: BLE001
                    r = None
                if r:
                    return dict(r, inside=True)
    return None


def both_names(text, data=None):
    """«Разіна Мазепи 5»: the old and the new name typed together — each alone leads to the same підчерга → that one."""
    try:
        street, num = parse(text)
    except Exception:  # noqa: BLE001
        return None
    words = [w for w in re.findall(r"[А-Яа-яІіЇїЄєҐґ'’ʼ]+", street or "") if len(w) >= 4 and w.lower() not in PREP_NS]
    if len(words) != 2 or not num or any(FIRST_NAME.fullmatch(w) or TITLES.fullmatch(w) for w in words) or gone_name(street, data):
        return None                       # «Андрія Шевчука» is a name and a surname, not two names of one street
    a, b = (find(f"{w} {num}", data) or find_loose(f"{w} {num}", data) for w in words)
    if a and b and a.get("sub") == b.get("sub") and not a.get("village") and not b.get("village"):
        return dict(a, fuzzy=street.strip())
    return None


def find_any(text, data=None, sentence=False):
    """The one way to read an address that a person typed: exactly, then with a case ending / a typo / a dash,
    then (sentence=True) inside a sentence. → find()'s result (+ 'fuzzy' when the street was guessed from a typo/case) or None."""
    t = (text or "").strip()
    if looks_like_address(t):
        r = find(t, data) or find_loose(t, data) or both_names(t, data)
        if r and gender_ok(t, r.get("street", "")):
            return r
        if r:
            return None
    return find_in_sentence(t, data) if sentence and len(t) <= 300 else None


def find(text, data=None):
    """→ {'sub', 'street', 'num'} when the address leads to exactly one підчерга, else None."""
    if gone_village(text, data):
        return None
    v = village(text, data)
    if v:                                  # a village named: look only in it, never at a same-named street elsewhere
        d, rest, vr = v
        whole = [r for r in vr if "(усе село)" in r["street"]]
        if whole and len({r["sub"] for r in vr}) == 1:
            return {"sub": whole[0]["sub"], "street": d, "num": ""}
        street, num = parse(rest)
        street = village_rename(d, street, vr)
        n = int(re.match(r"\d+", num).group(0)) if num else 0
        words = [w for w in ns_of(street).split(" ") if len(w) > 1]
        hits = [r for r in vr if words and all(any(t.startswith(w) for t in r["tk"]) for w in words)]
        if not hits or not n:
            return None
        want = re.sub(r"^\d+", "", num)
        ok = [r for r in hits if house_score(r["houses"], n, want) in (3, 1)]
        return {"sub": ok[0]["sub"], "street": ok[0]["street"], "num": num, "village": d} if ok and len({r["sub"] for r in ok}) == 1 else None
    r = _find(text, data)
    if r:
        k = ns_of(r.get("street") or "")
        for f in fixes():
            fs = ns_of(f.get("s", ""))
            if f.get("file") == r["sub"] and str(r.get("num", "")).upper() == str(f.get("n", "")).upper() and k and (k == fs or k.startswith(fs + " ")):
                r = {**r, "sub": f["sub"], "fix": f}
                break
    return r


def _find(text, data=None):
    r = find0(text, data)
    if r is None and re.search(r"[а-яё]", text or "", re.I) and RU_HINT.search(text or ""):
        alt = from_ru(text)
        if alt and alt != (text or "").lower():
            r = find0(alt, data)
            if r and r.get("street"):
                r["street"] = r["street"][:1].upper() + r["street"][1:]
    if r is None and TITLES.search(text or ""):     # «академіка Тарле 5»: the file has just «Тарле»
        r = find0(TITLES.sub(" ", text), data)
        if r and r.get("street"):
            r["street"] = r["street"].strip()[:1].upper() + r["street"].strip()[1:]
    if r is None:                          # a typo: the nearest of all real names («Ігора Шпака» is not «Ігоря Сікорського»)
        street, num = parse(text or "")
        rn = real_name(street, data) if num else None
        if rn:
            r = find0(f"{rn[0]} {num}", data) if rn[1] else None
            return dict(r, street=pretty(rn[0]), fuzzy=street.strip()) if r else None
    if r is None:                          # a typo in a street that exists: ask again by the file's own name
        try:
            street, num = parse(text)
            if num:
                hh = typo_rows(street, data)
                if hh:
                    nm = re.sub(r"\s*\(.*?\)", "", hh[0]["street"]).split("/")[0].strip()
                    r = find0(f"{nm} {num}", data)
                    if r:
                        r = dict(r, street=pretty(nm) if callable(globals().get("pretty")) else nm, fuzzy=street.strip())
        except Exception:  # noqa: BLE001
            r = None
    return r


def find0(text, data=None):
    street, num = parse(text)
    n = int(re.match(r"\d+", num).group(0)) if num else 0
    if not n or len(norm(street)) < 3:
        return None
    words = [w for w in ns_of(street).split(" ") if len(w) > 1 or w.isdigit()]
    if not words:
        return None
    al = aliases()
    if al is None:
        return None
    R = rows(data)
    ex = alias_exact(street, al)
    hits = exact_rows(ex, city_rows(R)) if ex else [r for r in R if all(any(t.startswith(w) for t in r["tk"]) for w in words)]
    if ex and not hits:
        return None
    if not hits and len(words) == 2:      # «Іллі Кулика 100»: the file writes the first name as an initial («КуликаІ»)
        for i in (0, 1):
            name, first = words[1 - i], words[i]
            ini = {first[:1], "і" if first[:1] == "и" else first[:1]}
            hh = [r for r in R if len(name) >= 4 and any(t.startswith(name) for t in r["tk"]) and ini & {t for t in r["tk"] if len(t) == 1}]
            if hh:
                hits = hh
                break
    hits = whole_rows(words, hits)
    for alt in alias_whole(words, hits, alias_for(street, al), al):     # the renamed street too: the file may list it only under the old (or only the new) name
        for r in strict_hits(alt, city_rows(R), last=False):
            if r not in hits:
                hits.append(r)
    if not hits:
        return None                       # not an exact name or alias: the site's looser search decides
    want = re.sub(r"^\d+", "", num)
    sc = [(r, house_score(r["houses"], n, want)) for r in hits]
    sc = [x for x in sc if x[1] > 0]
    if not sc:
        return None
    proper = [x for x in sc if x[1] in (3, 1)]
    if not proper:
        return None                       # only «47А» for 47: let the site look under the street's other names
    G = d_groups([r["d"] for r, _ in proper])
    top = {}
    for r, v in proper:
        top[G[r["d"]]] = max(top.get(G[r["d"]], 0), v)
    ok = [r for r, v in proper if v == top[G[r["d"]]]]
    if len({r["sub"] for r in ok}) != 1:
        return None
    sub = ok[0]["sub"]
    # the same house is also written (by a range) in another підчерга of the city: the answer stands, but the person is told
    also = sorted({r["sub"] for r, v in proper if r["sub"] != sub and CITYD.search(r["d"] or "")})
    return {"sub": sub, "street": street, "num": num, **({"also": also} if also else {})}


MASC = re.compile(r"(?:ий|ій|ой)$")
FEM = re.compile(r"(?:а|я)$")


def gender_ok(typed, street):
    """«Запорізький 13» is a lane (провулок), not «Запорізька» street: when the person wrote a masculine word and the found street has
    the same word only in the feminine, while the file also has a masculine street of that stem, the answer is not trusted (None)."""
    words = [w.lower() for w in re.findall(r"[А-Яа-яІіЇїЄєҐґ'’ʼ]{5,}", typed or "")]
    found = [w.lower() for w in re.findall(r"[А-Яа-яІіЇїЄєҐґ'’ʼ]{5,}", re.sub(r"\(.*?\)", "", street or ""))]
    for w in words:
        if not MASC.search(w):
            continue
        stem_ = w[:-2]
        same = [f for f in found if f.startswith(stem_[:max(4, len(stem_) - 1)])]
        if same and all(FEM.search(f) for f in same):
            masc = {r["street"] for r in rows() if re.search(r"(?i)(?<![а-яіїєґ])" + re.escape(stem_[:max(4, len(stem_) - 1)]) + r"[а-яіїєґ']*(?:ий|ій)", r["street"])}
            if masc:
                return False
    return True


def options(text, data=None):
    """When find() can not decide: the (street as in the file, district, підчерга) where this house is written, if there are 2–4 of them.
    «Ушакова 30» may be in two підчерги by the file — the person sees both and picks the one whose hours match. [] when nothing or too many."""
    try:
        street, num = parse(text)
        n = int(re.match(r"\d+", num).group(0)) if num else 0
        if not n or len(norm(street)) < 3 or gone_village(text, data):
            return []
        words = [w for w in ns_of(street).split(" ") if len(w) > 1 or w.isdigit()]
        R = rows(data)
        hits = whole_rows(words, [r for r in R if words and all(any(t.startswith(w) for t in r["tk"]) for w in words)])
        for alt in alias_whole(words, hits, alias_for(street, aliases() or []), aliases() or []):
            for r in strict_hits(alt, city_rows(R), last=False):
                if r not in hits:
                    hits.append(r)
        if not hits and len(words) == 2:      # «Івана Вазова»: the file writes the first name as an initial («ВазоваІ»)
            for i in (0, 1):
                name, first = words[1 - i], words[i]
                hh = [r for r in R if any(t.startswith(name) for t in r["tk"]) and first[:1] in [t for t in r["tk"] if len(t) == 1]]
                if hh:
                    hits = hh
                    break
        rn = real_name(street, data) if not hits else None
        if rn:                                  # «Генерала Виригана 78» → «Генерала Видригана 78»
            return options(f"{rn[0]} {num}", data) if rn[1] else []
        if not hits and len(words) == 1 and len(words[0]) >= 5:    # a typo («Ушаква»): one clearly closest street
            near = nearest_streets(words[0])
            if near and near[0][0] <= max(1, len(words[0]) // 5) and (len(near) == 1 or near[1][0] - near[0][0] >= 2):
                return options(near[0][1] + " " + num, data)
        if not hits and data is None:          # a Russian or old spelling («молодежная 3»): the street lookup knows it — ask again by the file's name
            so = street_only(street)
            common = set.intersection(*[set(r["tk"]) for r in so]) if so else set()
            if len(common) == 1 and next(iter(common)) != " ".join(words):
                return options(next(iter(common)) + " " + num, data)
        want = re.sub(r"^\d+", "", num)
        ok = [r for r in hits if house_score(r["houses"], n, want) in (3, 1)]
        out = list(dict.fromkeys((re.sub(r"\s*\(.*?\)", "", r["street"]).strip(), r["d"] or "", r["sub"]) for r in ok))
        return out if 1 <= len({x[2] for x in out}) <= 4 and len(out) <= 6 else []
    except Exception:  # noqa: BLE001
        return []


def pretty(name):
    """«ВазоваІ» → «Вазова І.», «ШевченкаТГ» → «Шевченка Т.Г.» (the file glues the initials to the name)."""
    return re.sub(r"([а-яіїєґ'’])([А-ЯІЇЄҐ]{1,2})(?=$|[\s(,])", lambda m: m.group(1) + " " + ".".join(m.group(2)) + ".", name or "")
