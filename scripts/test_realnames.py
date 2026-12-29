"""A real street never gets the підчерга of a look-alike: the typed name is compared with all real names (the file, renamed streets, streets
the file lacks) before any similar one is taken. A street counts as absent only while the current file really lacks it."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402

R = addr.rows()
bad = []


def main():
    # real streets the file lacks, right and with a typo: no підчерга, and the bot names the street
    for name, typed in (("Ігоря Шпака", ("Ігоря Шпака", "Ігора Шпака", "Ігорь Шпака")), ("Привокзальна", ("Привокзална",)), ("Дорофєєва", ("дорофева",)),
                        ("40-річчя Перемоги", ("40-річчя Перемоги", "40-річчя Перемога")), ("Героїв Херсона", ("Героїв Херсона", "Геоїв Херсона")),
                        ("Марії Фортус", ("Марїі Фортус",)), ("Гетьманський", ("гетмански",))):
        if addr.file_has(name):
            continue
        for t in typed:
            if addr.find_any(f"{t} 5", sentence=True) or addr.options(f"{t} 5") or addr.street_only(t):
                bad.append(f"«{t} 5» → {addr.find_any(f'{t} 5', sentence=True)}")
            if addr.gone_name(t) != name:
                bad.append(f"«{t}»: gone_name {addr.gone_name(t)!r}")
    # the whole name of a street that lacks this house: not a street whose name begins the same way («Новий 45» — «Новицького»)
    for name in ("Новий", "Нафтовий"):
        own = [r for r in R if addr.norm(name) in r["tk"]]
        for n in range(1, 150):
            if own and not any(addr.house_score(r["houses"], n, "") for r in own) and (addr.find_any(f"{name} {n}") or addr.options(f"{name} {n}")):
                bad.append(f"«{name} {n}» → {addr.find_any(f'{name} {n}') or addr.options(f'{name} {n}')}")
    # a typo in a street written at a corner too («Шевченка/Видригана»): Видригана, not Шевченка
    a, b = addr.find_any("Видригана 78"), addr.find_any("Генерала Виригана 78")
    if a and (b or {}).get("sub") != a["sub"]:
        bad.append(f"«Генерала Виригана 78» → {b}, Видригана 78 → {a}")
    for q in ("Андрія Шевчука 5", "Генерала Шевчука 5", "Шевчука 5"):      # not Шевченка
        if not any(re.search("Шевчук", r["street"]) for r in R) and addr.find_any(q):
            bad.append(f"«{q}» → {addr.find_any(q)}")
    # kilometres are not a house; «200 рХерсону» is 200-річчя Херсона
    if addr.parse("Миколаївське шосе 5 км")[1]:
        bad.append("5 км is read as house 5")
    for q in ("200 рХерсону 5", "років Херсону 5"):
        if addr.parse(q) != ("200-річчя Херсона", "5"):
            bad.append(f"«{q}» → {addr.parse(q)}")
    for x in bad:
        print("✗", x)
    print("real names:", "all OK" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
