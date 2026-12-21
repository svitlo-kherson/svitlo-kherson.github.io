"""How people write streets — kept for all time — and whether every spelling still finds a street in a schedule file.

queries.json: {"q": {"spelling (normalized words of a street, no house numbers)": {"to": "street as the file had it", "n": times, "d": "last day",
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
import datetime
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "queries.json"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402

ABOUT = ("How people wrote streets (all time) and the street each spelling found. Only words of street names: no house numbers, "
         "no names, no sentences. Before a new schedule file is used, every spelling here must still find a street in it.")
WORD = re.compile(r"[А-Яа-яІіЇїЄєҐґA-Za-z'’ʼ\-]{2,}")


def key_of(phrase):
    """The street words of what was typed, normalized: «на Перекопській 146, кв 5» → «перекопській»."""
    raw = " ".join(w for w in WORD.findall(phrase or "") if w.lower() not in addr.STOPW)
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
    if len(q) > 5000:                                   # people's spellings first, then the most used
        keep = sorted(q, key=lambda k: (q[k].get("src") == "people", q[k].get("n", 0), q[k].get("d", "")), reverse=True)[:5000]
        d["q"] = {k: q[k] for k in sorted(keep)}
    else:
        d["q"] = {k: q[k] for k in sorted(q)}
    FILE.write_text(json.dumps(d, ensure_ascii=False, indent=0, sort_keys=False) + "\n", encoding="utf-8")


def add(found, src="people"):
    """found: {spelling: street}. Merged into queries.json (counts and the last day)."""
    if not found:
        return
    d = load()
    today = datetime.date.today().isoformat()
    for raw_k, street in found.items():
        k = key_of(raw_k) if raw_k else ""
        if not k or len(k.split(" ")) > 3:
            continue
        e = d["q"].setdefault(k, {"to": street, "n": 0, "d": today, "src": src})
        e["to"], e["d"] = street or e.get("to", ""), today
        typed = re.sub(r"\s+", " ", " ".join(WORD.findall(raw_k))).strip()[:40]
        if typed and src == "people":
            e["t"] = typed                               # as people wrote it (no numbers): the site is checked with this
        e["n"] = e.get("n", 0) + (1 if src == "people" else 0)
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

    def _lookup(self, q):
        street, _ = addr.parse(q)
        words = [w for w in addr.ns_of(street).split(" ") if len(w) > 1]
        if not words or len("".join(words)) < 3:
            return set()
        hits = {r["street"] for r in self.R if all(any(t.startswith(w) for t in r["tk"]) for w in words)}
        for alt in addr.alias_for(street, self.al):
            hits |= {r["street"] for r in addr.strict_hits(alt, self.R)}
        return hits

    def streets(self, key):
        hits = self._lookup(key)
        if not hits and addr.RU_HINT.search(key):
            hits = self._lookup(addr.from_ru(key))
        if not hits and self.learned.get(key):
            hits = self._lookup(self.learned[key])
        if not hits:
            nk = addr.ns_of(key)
            if any(v == nk or (len(nk) >= 5 and v.startswith(nk)) for v in self.villages):
                return {"(село) " + key}
            near = addr.nearest_streets(addr.parse(key)[0] or key, self.data, limit=2)    # «берисласке шос»: without «шос»
            if near and near[0][0] <= max(1, len(key) // 6) and (len(near) == 1 or near[1][0] > near[0][0]):
                hits = {near[0][1]}
        return hits


def regress(new_data, old_data=None, keys=None):
    """The spellings that find a street with the old file but find nothing with the new one. → (lost keys, number checked)."""
    d = load()
    keys = keys or list(d["q"])
    old, new = Resolver(old_data), Resolver(new_data)
    lost, n = [], 0
    for k in keys:
        if not old.streets(k):
            continue                    # did not work before either: misses.json and the owner deal with it
        n += 1
        if not new.streets(k):
            lost.append(k)
    return lost, n


def seed(data=None):
    """The file's own street names and the renamed streets' names: they must keep working with the next file too."""
    d = load()
    today = datetime.date.today().isoformat()
    R = Resolver(data)
    names = {re.sub(r"\s*\(.*?\)", "", r["street"]).strip(" -.,") for r in R.R}
    for nm in names:
        k = key_of(nm) if "/" not in nm else ""
        if k and k not in d["q"] and R.streets(k):
            d["q"][k] = {"to": nm, "t": nm, "n": 0, "d": today, "src": "file"}
    for a, b in addr.aliases() or []:
        for x in (a, b):
            k = key_of(x)
            hit = R.streets(k) if k else set()
            if hit and k not in d["q"]:
                d["q"][k] = {"to": sorted(hit)[0], "n": 0, "d": today, "src": "alias"}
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
