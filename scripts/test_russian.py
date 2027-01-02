"""Every street of the file by its Russian name («Полевая» — Польова, «Детский» — Дитячий) gives the same підчерга as the Ukrainian one, never another
street's. The pairs are in ru_streets.txt, the dictionary is RU_RAW in index.html (the site checks the same pairs in site_check.py)."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402


def pairs():
    """[(Ukrainian name, Russian name, a house of that street, is the street in the file)]"""
    out = []
    R = addr.rows()
    for line in (Path(__file__).resolve().parent / "ru_streets.txt").read_text(encoding="utf-8").splitlines():
        if "=" not in line or line.startswith("#"):
            continue
        ua, ru = line.split("=")
        k, own = addr.ns_of(ua), []
        for r in R:
            names = [re.sub(r"\(.*?\)", "", p) for p in r["street"].split("/")] + re.findall(r"\(([^)]*)\)", r["street"])
            if k in {addr.ns_of(n) for n in names}:
                own.append(r)
        h = next((m.group(0) for r in own if (m := re.search(r"\d+[А-ЯІЇЄа-яіїє]?", r["houses"]))), "5")
        out.append((re.sub(r"(?<=[а-яіїєґ])(\d+)$", r" \1", addr.pretty(ua)), ru, h, bool(own)))
    return out


def main():
    addr_rows = addr.rows()
    addr.rows = lambda data=None, _r=addr.rows: addr_rows if data is None else _r(data)
    bad = []

    def ans(q):
        r = addr.find_any(q)
        return r["sub"] if r else sorted({o[2] for o in addr.options(q)})
    P = pairs()
    for ua, ru, h, own in P:
        a, b = ans(f"{ua}, {h}"), ans(f"{ru}, {h}")
        if a != b:
            bad.append(f"«{ru}, {h}» → {b}, а «{ua}, {h}» → {a}")
        if own and addr.street_only(ua) and not addr.street_only(ru):       # the nightly message asks the owner about such names
            bad.append(f"«{ru}» без будинку не знаходиться")
    # the same word written otherwise, and words that only look Russian
    for q, want in (("Полевая 3, 15", ("Польова 3", "15")), ("на Северной 5", ("На північна", "5")), ("Польовій 15", ("Польова", "15")), ("Полевой 15", ("Польовий", "15")),
                    ("Української Армії 1", ("Української Армії", "1")), ("Украинской Армии 1", ("Української армії", "1")), ("40 лет Октября", ("40 років Жовтня", "")),
                    ("21 Січня", ("Січня 21", "")), ("9 Января 14", ("Січня 9", "14")), ("8 Марта 5", ("Березня 8", "5")), ("Перекопська 146", ("Перекопська", "146")), ("І.Куликабуд.100", ("І.Кулика", "100"))):
        if addr.parse(q) != want:
            bad.append(f"«{q}» читається як {addr.parse(q)}")
    # a village was named: only its own streets
    for v in sorted({r["d"] for r in addr_rows if r["d"] and not addr.CITYD.search(r["d"])}):
        for s in ("Шкільна 5", "Школьная 5", "Садова 5", "Вишнева 5", "Миру 5", "Польова 5"):
            r = addr.find_any(f"{v}, {s}")
            if r and r.get("village") != v and r["street"] != v:
                bad.append(f"«{v}, {s}» → {r['street']} {r['sub']}")
    print("\n".join(bad) or f"Російські назви: {len(P)} — та сама підчерга, що й за українською")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
