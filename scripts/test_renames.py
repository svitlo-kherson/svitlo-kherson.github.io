"""Renamed streets from the official lists (miskrada-ks.gov.ua): every renamed street the file has must be found by its new
and its old name; a city renaming must never lead to a village street of the same old name, and a village renaming holds
only in its own village. Run: python scripts/test_renames.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402

bad = []
for q, want in (("Георгія Вазіна 5", "4.2"), ("Вахтангова 5", "4.2"),                       # the lane's official new name (was «Вазова» here)
                ("Святомиколаївська 20", "3.2"), ("Ломоносова 20", None),                 # the city's street and Степанівка's — two places
                ("Святомиколаївська 5", None),                                            # no house 5 in the city: never Степанівка's «Ломоносова 5»
                ("Михайла Дрознеса 5", "2.3"), ("Степанівка Михайла Дрознеса 5", "2.3"),  # Степанівка: Ломоносова → Михайла Дрознеса
                ("Степанівка Скіфська 3", "2.3"), ("Скіфська 5", None),                   # «Скіфська» alone is the city's (not in the file)
                ("Молочна балка 5", None), ("Августа Вірлича 6", None),                   # lanes the file does not tell apart from streets
                ("Бородіна 5", None), ("Шпака 5", None), ("Привокзальна 5", None), ("Дорофєєва 5", None),    # not in the file under any name (29.12)
                ("Молочна 5", None), ("Шпака 5", None), ("Ігоря Шпака 5", None),          # renamed in 2019, not in the file; never «Ігоря Сікорського»
                ("Отаманська 10", None), ("Латиських стрільців 10", None),
                ("Романа Набєгова 5", "3.2"), ("Валентини Крицак 5", "3.1"), ("Феофана Василевського 5", "4.2")):
    r = addr.find_any(q, sentence=True)
    got = r and r.get("sub")
    if want is None and r and q not in ("Ломоносова 20",) or want and got != want:
        bad.append((q, want, r))
# a village written in Russian or with a typo is still the village
for q, want in (("Степановка Поштова 1", "2.3"), ("Степанивка Шкільна 5", "2.3"), ("Чернобаевка Визволення 5", "2.3"),
                ("Зимовник Теплична 5", "4.2"), ("Джона Говарда 1", "2.3")):
    r = addr.find_any(q, sentence=True)
    if not r or r.get("sub") != want:
        bad.append((q, want, r))
for q, d in (("Степановка", "Степанівка"), ("Зеленовка", "Зеленівка"), ("Чернобаевка", "Чорнобаївка")):
    v = addr.village(q)
    if not v or v[0].replace("с. ", "") != d:
        bad.append(("село", q, v and v[0]))
r = addr.find_any("Ломоносова 20", sentence=True)
if r and r.get("village"):
    bad.append(("Ломоносова 20 — є і в місті, і в Степанівці: не можна відповідати одним селом", r))
print("\n".join(map(str, bad)) if bad else "renames: all OK")
sys.exit(1 if bad else 0)
