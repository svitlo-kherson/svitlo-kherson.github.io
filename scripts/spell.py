"""How people write streets — kept for all time — and whether every spelling still finds a street in a schedule file.

queries.json: {"q": {"spelling (normalized words of a street, no house numbers)": {"to": "street as the file had it", "n": 0, 1 or 2 (two or more),
                                                                               "src": "people" | "file" | "alias"}}}
No people, no house numbers, no sentences: only the words of a street name.

Used by:
  * bot.py — every address the bot found adds the street words a person typed (note_found);
  * gpv_update.py — before a NEW schedule file replaces the old one, every spelling that finds a street today must still find one
    in the new file; if many stop working the new file was read badly and the old schedule stays (the owner is told);
  * site_check.py — the site must find what the bot finds (the same spellings, searched on the page).

Run:  python scripts/spell.py            → checks the current data.json, prints what is not found
      python scripts/spell.py --seed     → adds the file's street names and the renamed-street names (src file/alias)
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "queries.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402

ABOUT = ("How people wrote streets (all time) and the street each spelling found. Only words of street names: no house numbers, "
         "no names, no sentences, no dates; n is 0, 1 or 2 (two or more). Before a new schedule file is used, every spelling here must still find a street in it.")
WORD = re.compile(r"[А-Яа-яІіЇїЄєҐґA-Za-z'’ʼ\-]{2,}")
NOISE = {"було", "был", "было", "хв", "хвл", "мин", "минут", "це", "що", "шо", "дали",
         "вимкнули", "включили", "увімкнули", "повернули", "выключили", "підчерга", "черга", "графік", "график"}


def key_of(phrase):
    """The street words of what was typed, normalized: «на Перекопській 146, кв 5» → «перекопській»."""
    raw = " ".join(w for w in WORD.findall(phrase or "") if w.lower() not in addr.STOPW and w.lower() not in NOISE)
    ws = [w for w in addr.ns_of(raw).split(" ") if len(w) > 1 and w not in addr.PREP_NS and not re.fullmatch(r"кв|пид'?изд|буд", w)][:4]
    k = " ".join(ws)
    return k if 3 <= len(k) <= 50 else ""


def load():
    try:
        d = json.loads(FILE.read_text(encoding="utf-8"))
        return d if isinstance(d.get("q"), dict) else {"q": {}}
    except Exception:  # noqa: BLE001
        return {"q": {}}


def save(d):
    d["about"] = ABOUT
    q = d["q"]
    for e in q.values():
        e.pop("d", None)
        e["n"] = min(2, e.get("n", 0))
    if len(q) > 5000:                                   # people's spellings first, then the most used
        keep = sorted(q, key=lambda k: (q[k].get("src") == "people", q[k].get("n", 0)), reverse=True)[:5000]
        d["q"] = {k: q[k] for k in sorted(keep)}
    else:
        d["q"] = {k: q[k] for k in sorted(q)}
    FILE.write_text(json.dumps(d, ensure_ascii=False, indent=0, sort_keys=False) + "\n", encoding="utf-8")


def add(found, src="people", times=None):
    """found: {spelling: street}, times: {spelling: how many times} (1 if not given). Merged into queries.json (counts and the last day)."""
    if not found:
        return
    d = load()
    for raw_k, street in found.items():
        k = key_of(raw_k) if raw_k else ""
        if not k or len(k.split(" ")) > 3:
            continue
        e = d["q"].setdefault(k, {"to": street, "n": 0, "src": src})
        e["to"] = street or e.get("to", "")
        typed = re.sub(r"\s+", " ", " ".join(WORD.findall(raw_k))).strip()[:40]
        if typed and src == "people":
            e["t"] = typed                               # as people wrote it (no numbers): the site is checked with this
        e["n"] = min(2, e.get("n", 0) + ((times or {}).get(raw_k, 1) if src == "people" else 0))     # the file is public: no count of who looks for what
        if src == "people":
            e["src"] = "people"
    save(d)


class Resolver:
    """Street-level search over one schedule file, the same steps as the bot: exact words, renamed streets, Russian spelling,
    a village name, learned spellings, then a clear typo (one closest street)."""

    def __init__(self, data=None):
        self.data = data
        self.R = addr.rows(data)
        self.al = addr.aliases() or []
        self.learned = addr.learned()
        self.villages = {addr.ns_of(re.sub(r"^с\.\s*", "", r["d"])) for r in self.R if r["d"] and not addr.CITYD.search(r["d"])}
        self.raw = {k: v.get("t") for k, v in load()["q"].items() if v.get("t")}     # what people actually typed («Строителей»)
        self._known = {}

    def finds(self, key):
        """Does the spelling find any street? Remembered: the tests compare many new files with the same old one."""
        if key not in self._known:
            self._known[key] = bool(self.streets(key))
        return self._known[key]

    def _lookup(self, q):
        street, _ = addr.parse(q)
        words = [w for w in addr.ns_of(street).split(" ") if len(w) > 1]
        if not words or len("".join(words)) < 3:
            return set()
        hits = {r["street"] for r in self.R if all(any(t.startswith(w) for t in r["tk"]) for w in words)}
        for alt in addr.alias_for(street, self.al):
            hits |= {r["street"] for r in addr.strict_hits(alt, addr.city_rows(self.R), last=False)}
        return hits

    def streets(self, key):
        hits = self._lookup(key)
        if not hits and addr.RU_HINT.search(key):
            hits = self._lookup(addr.from_ru(key))
        if not hits and self.raw.get(key) and addr.RU_HINT.search(self.raw[key]):
            hits = self._lookup(addr.from_ru(self.raw[key]))      # the key lost «й» («строителеи»); the Russian word as typed has it
        if not hits and self.learned.get(key):
            hits = self._lookup(self.learned[key])
        if not hits:                                   # the bot's own street-only reading («или кулика» → «КуликаІ»: first name as an initial)
            try:
                hits = {h["street"] for h in addr.street_only(key, self.data)} or \
                    ({h["street"] for h in addr.street_only(self.raw[key], self.data)} if self.raw.get(key) else set())
            except Exception:  # noqa: BLE001
                hits = set()
        if not hits:                                   # «чорнобаивка закопна»: a village, then its street
            try:
                v = addr.village(key, self.data)
                if v and v[1].strip():
                    words = [w for w in addr.ns_of(addr.parse(v[1])[0] or v[1]).split(" ") if len(w) > 1]
                    hits = {r["street"] for r in v[2] if words and all(any(t.startswith(w) for t in r["tk"]) for w in words)}
            except Exception:  # noqa: BLE001
                hits = set()
        if not hits:
            nk = addr.ns_of(key)
            if any(v == nk or (len(nk) >= 5 and v.startswith(nk)) for v in self.villages):
                return {"(село) " + key}
            near = addr.nearest_streets(addr.parse(key)[0] or key, self.data, limit=2)    # «берисласке шос»: without «шос»
            if near and near[0][0] <= max(1, len(key) // 6) and (len(near) == 1 or near[1][0] > near[0][0]):
                hits = {near[0][1]}
        return hits


def regress(new_data, old_data=None, keys=None, old=None):
    """The spellings that find a street with the old file but find nothing with the new one. → (lost keys, number checked).
    old: a ready Resolver of the old file, when many new files are compared with it."""
    d = load()
    keys = keys or list(d["q"])
    old, new = old or Resolver(old_data), Resolver(new_data)
    lost, n = [], 0
    for k in keys:
        if not old.finds(k):
            continue                    # did not work before either: misses.json and the owner deal with it
        n += 1
        if not new.streets(k):
            lost.append(k)
    return lost, n


def renames(new_data, old_data):
    """Streets the new file writes under another name: the same houses, district and підчерга, but a name the old file did not have.
    → {old name: new name}, only where it is clear (every row of the old street points to the same one new name)."""
    clean = lambda n: re.sub(r"\s*\(.*?\)", "", n).strip()  # noqa: E731
    old_r, new_r = addr.rows(old_data), addr.rows(new_data)
    old_n, new_n = {clean(r["street"]) for r in old_r}, {clean(r["street"]) for r in new_r}
    by_sig = {}
    for r in new_r:
        if clean(r["street"]) not in old_n and r["houses"]:
            by_sig.setdefault((r["sub"], r["d"], r["houses"]), set()).add(clean(r["street"]))
    out, bad = {}, set()
    for r in old_r:
        o = clean(r["street"])
        if o in new_n or "/" in o or not r["houses"]:
            continue
        c = by_sig.get((r["sub"], r["d"], r["houses"]))
        if not c:
            continue
        if len(c) != 1 or out.get(o, next(iter(c))) != next(iter(c)):
            bad.add(o)
            continue
        out[o] = next(iter(c))
    return {o: n for o, n in out.items() if o not in bad}


def learn_renames(new_data, old_data, keys=None):
    """Teach the renamed streets: every spelling people used for the old name now finds the new one (learned.json — the bot and
    the site both read it). → {old name: new name} that were taught."""
    rn = renames(new_data, old_data)
    if not rn:
        return {}
    old = Resolver(old_data)
    keys = keys or list(load()["q"])
    try:
        d = json.loads(addr.LEARNED.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        d = {}
    al = d.setdefault("aliases", {})
    taught = {}
    for k in keys:
        hit = old.streets(k)
        if hit and all(re.sub(r"\s*\(.*?\)", "", h).strip() in rn for h in hit):
            new = {rn[re.sub(r"\s*\(.*?\)", "", h).strip()] for h in hit}
            if len(new) == 1:
                al[k] = new.pop()
                taught.update({re.sub(r"\s*\(.*?\)", "", h).strip(): al[k] for h in hit})
    for o, n in rn.items():                     # the old name itself, as people type it
        al[addr.ns_of(o)] = n
    d["about"] = "Spellings that the bot learned from people: what was typed (normalized) -> the street as the file has it. No people, no houses."
    addr.LEARNED.write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return rn


def seed(data=None):
    """The file's own street names and the renamed streets' names: they must keep working with the next file too."""
    d = load()
    R = Resolver(data)
    names = {re.sub(r"\s*\(.*?\)", "", r["street"]).strip(" -.,") for r in R.R}
    for nm in names:
        k = key_of(nm) if "/" not in nm else ""
        if k and k not in d["q"] and R.streets(k):
            d["q"][k] = {"to": nm, "t": nm, "n": 0, "src": "file"}
    for a, b in addr.aliases() or []:
        for x in (a, b):
            k = key_of(x)
            hit = R.streets(k) if k else set()
            if hit and k not in d["q"]:
                d["q"][k] = {"to": sorted(hit)[0], "n": 0, "src": "alias"}
    save(d)
    return len(d["q"])


if __name__ == "__main__":
    if "--seed" in sys.argv:
        print("spellings:", seed())
    d = load()
    r = Resolver()
    bad = [k for k in d["q"] if not r.streets(k)]
    ppl = [k for k in bad if d["q"][k].get("src") == "people"]
    print(f"spellings: {len(d['q'])}, not found now: {len(bad)} (of them typed by people: {len(ppl)})")
    for k in (ppl + bad)[:40]:
        print("  ✗", k, "·", d["q"][k].get("src"), d["q"][k].get("to", ""))
