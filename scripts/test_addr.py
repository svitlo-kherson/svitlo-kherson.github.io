"""Regression test: how the bot reads what people type as an address.  Run:  python scripts/test_addr.py
The addresses are taken from the CURRENT schedule file (so the test does not go stale when the schedule changes) and are
«spoiled» the way people spoil them: a letter lost or swapped, a case ending, a dash before the number, a whole sentence.
Rules: never a WRONG підчерга; enough of them found; ordinary phrases with numbers are never taken for an address."""
import collections
import pathlib
import random
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import addr  # noqa: E402

NEG = ["у нас 3 години нема світла", "нас 12 осіб без світла", "з 10:00 до 12:00 немає світла 2 рази", "зателефонуйте 0552 480620", "ціна 250 грн",
       "о 15 годині дали світло", "з 9 до 12", "5 квартира", "4 поверх", "дякую 100 разів", "в 2 рази більше", "сьогодні 19 грудня", "2026 рік",
       "світло 2 хвилини було", "хто в 5 під'їзді", "нема світла вже 2 доби", "тест 5", "як справи 3", "ми живемо на 9 поверсі", "потрібно 20 хвилин"]
ADJ = re.compile(r"(ськ|цьк|зьк|льн|рн|нн|вн|тн|дн)а$")


def spoil(kind, nm, h):
    w = nm.split()
    x = max(range(len(w)), key=lambda i: len(w[i]))
    if kind in ("drop", "swap"):
        s = w[x]
        if len(s) < 6:
            return None
        k = random.randrange(2, len(s) - 2)
        w[x] = s[:k] + s[k + 1:] if kind == "drop" else s[:k] + s[k + 1] + s[k] + s[k + 2:]
        return f"{' '.join(w)} {h}"
    if kind == "case":
        i = 0 if ADJ.search(w[0]) else (len(w) - 1 if ADJ.search(w[-1]) else None)
        if i is None:
            return None
        w[i] = w[i][:-1] + "ій"
        return f"на {' '.join(w)} {h}"
    if kind == "dash":
        return f"{nm}-{h}"
    return f"Добрий день, у нас немає світла, {nm} {h}, коли дадуть?"                 # sentence


def main():
    random.seed(5)
    R = addr.rows(None)
    base = []
    for r in R:
        nm = re.sub(r"\s*\(.*?\)", "", r["street"]).strip()
        if not re.fullmatch(r"[А-ЯІЇЄҐа-яіїєґ' ʼ’.\-]+", nm) or len(nm) < 7 or "/" in nm or re.search(r"[а-яі][А-ЯІ]", nm):
            continue
        for t in re.split(r"\s*,\s*", r["houses"] or ""):
            m = re.fullmatch(r"(\d{1,3})", t.strip())
            if m:
                f = addr.find(f"{nm} {m.group(1)}")
                if f:
                    base.append((nm, m.group(1), f["sub"]))
                    break
    base = list(dict.fromkeys(base))
    random.shuffle(base)
    base = base[:50]
    need = {"drop": 0.80, "swap": 0.80, "case": 0.60, "dash": 0.95, "sentence": 0.95}
    bad = []
    for kind, share in need.items():
        c = collections.Counter()
        for nm, h, sub in base:
            q = spoil(kind, nm, h)
            if not q:
                continue
            r = addr.find_any(q, sentence=True)
            c["ok" if r and r["sub"] == sub else "WRONG" if r else "none"] += 1
        n = sum(c.values())
        if c["WRONG"]:
            bad.append(f"{kind}: {c['WRONG']} WRONG підчерга(s) out of {n}")
        if n and c["ok"] / n < share:
            bad.append(f"{kind}: found only {c['ok']} of {n} (need {share:.0%})")
    fp = [t for t in NEG if addr.find_any(t, sentence=True)]
    for typo, right in (("Залізнчина 4", "Залізнична 4"), ("на Перекопській 146", "Перекопська 146"), ("Перекопской 146", "Перекопська 146"),
                        ("Кутузва 2", "Кутузова 2"), ("вул. Перекопська, 146", "Перекопська 146")):
        a, b = addr.find_any(typo, sentence=True), addr.find_any(right, sentence=True)
        if b and (a or {}).get("sub") != b.get("sub"):
            bad.append(f"«{typo}» → {(a or {}).get('sub')}, but «{right}» → {b.get('sub')}")
    # two streets with one surname: Івана Вазова («ВазоваІ» in the file) and Георгія Вазін (provulok, old name Вахтангова — miskrada-ks.gov.ua 27.04.2024).
    # The old name, typed as the file writes it, must lead only to its own street — never to «ВазоваІ» through the alias.
    for old, new in (("Вахтангова", "Георгія Вазіна"),):
        so = {r["street"] for r in addr.street_only(old)}
        sn = {r["street"] for r in addr.street_only(new)}
        if so and so != sn:
            bad.append(f"«{old}» → {sorted(so)}, but «{new}» → {sorted(sn)}")
        for r in addr.street_only(old):
            for t in re.split(r"\s*,\s*", r["houses"] or ""):
                m = re.fullmatch(r"(\d{1,3})", t.strip()) or re.fullmatch(r"(\d{1,3})-\d+", t.strip())
                if not m:
                    continue
                a, b = addr.find_any(f"{old} {m.group(1)}"), addr.find_any(f"{new} {m.group(1)}")
                if b and (a or {}).get("sub") != b.get("sub"):
                    bad.append(f"«{old} {m.group(1)}» → {(a or {}).get('sub')}, but «{new} {m.group(1)}» → {b.get('sub')}")
                if {x[0] for x in addr.options(f"{old} {m.group(1)}")} - so:
                    bad.append(f"«{old} {m.group(1)}»: options {addr.options(f'{old} {m.group(1)}')} name another street")
    # «Івана Вазова» without a number: the file writes the first name as an initial
    iv = {r["street"] for r in R if r["street"] == "ВазоваІ"}
    if iv and {r["street"] for r in addr.street_only("Івана Вазова")} != iv:
        bad.append(f"«Івана Вазова» → {sorted({r['street'] for r in addr.street_only('Івана Вазова')})}, not «ВазоваІ»")
    # a surname typed as people say it («Шовкуненко»), the file has the genitive («ШовкуненкаО», «Левітана/Шовкуненка»)
    if any("Шовкуненка" in r["street"] for r in R):
        for q in ("шовкуненко 50", "Шовкуненко 60", "вулиця шовкуненко 45"):
            r = addr.find_any(q)
            if not r or not r.get("street", "").startswith("Шовкуненка"):
                bad.append(f"«{q}» → {r}, not Шовкуненка")
        for q in ("разіна мазепи 5",):                              # the old and the new name typed together
            if any("Разін" in r["street"] for r in R) and (addr.find_any(q) or {}).get("sub") != (addr.find_any("Мазепи 5") or {}).get("sub"):
                bad.append(f"«{q}» → {addr.find_any(q)}")
        for q in ("Іллі Кулика 100", "или кулика 100"):          # the first name typed in full, the file has «КуликаІ»
            if any(r["street"] == "КуликаІ" for r in R) and (addr.find_any(q) or {}).get("sub") != (addr.find_any("кулика 100") or {}).get("sub"):
                bad.append(f"«{q}» → {addr.find_any(q)}")
        if not any(r["street"].startswith("Шовкуненка") for r in addr.street_only("шовкуненко")):
            bad.append("«шовкуненко» without a number: no Шовкуненка")
        # 28.12: a typo between two similar names — the clearly nearest wins (people wrote «береславске»)
        if any(r["street"] == "Бериславське" for r in R) and {r["street"] for r in addr.street_only("береславске")} != {"Бериславське"}:
            bad.append(f"«береславске» → {sorted({r['street'] for r in addr.street_only('береславске')})}, not Бериславське")
        if addr.find_any("бородина 5", sentence=True):
            bad.append(f"«бородина 5» → {addr.find_any('бородина 5', sentence=True)} (no such street)")
    if fp:
        bad.append(f"taken for an address: {fp}")
    for b in bad:
        print("✗", b)
    print("addresses:", "all OK" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
