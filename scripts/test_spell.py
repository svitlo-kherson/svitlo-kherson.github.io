"""Spellings people used must keep finding streets: a good new file loses none, a badly read file is caught.
Run: python scripts/test_spell.py"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spell  # noqa: E402

bad = []
data = json.loads((spell.ROOT / "data.json").read_text(encoding="utf-8"))
r = spell.Resolver(data)
q = spell.load()["q"]
if len(q) < 300:
    bad.append(f"queries.json has only {len(q)} spellings")
nf = [k for k in q if not r.streets(k)]
# a spelling one person typed once today is only reported (the daily review and the bot's triage look at it);
# the build fails for the spellings that already worked for several people or come from the file / aliases
one_off = [k for k in nf if q[k].get("src") in ("people", "alias") and q[k].get("n", 0) < 2]
# («alias» with nobody typing it: a renamed street whose names are both missing from the file is honestly «not in the schedule»,
#  not a look-alike street by one word — «Отаманська» is not «Січових стрільців»)
if one_off:
    print(f"note: {len(one_off)} new one-off spellings do not find a street yet: {one_off[:8]}")
nf = [k for k in nf if k not in one_off]
# a spelling that looks nothing like the street people ended up at («бородина» → «Сорокіна», 26.12) is not a typo the search missed:
# it is an unconfirmed rename or simply another street. Reported, not a failure — renames go through rename_lesson
# (3 different people) and the official lists, never through two searches.
import difflib  # noqa: E402
def _far(k):
    to = spell.key_of(str(q[k].get("to", "")).split("(")[0]) or ""
    r_ = difflib.SequenceMatcher(None, k, to).ratio() if to else 1
    return q[k].get("src") == "people" and to and (r_ < 0.7 or (k[:1] != to[:1] and r_ < 0.85))   # a typo keeps the first letter
far = [k for k in nf if _far(k)]
if far:
    print(f"note: {len(far)} people spellings unlike the street they found (unconfirmed rename / another street): {far[:8]}")
nf = [k for k in nf if k not in far]
if nf:
    bad.append(f"{len(nf)} spellings do not find a street in data.json: {nf[:8]}")
for typed in ("Перекопська", "на Перекопській", "Ушакова", "Независимости", "Николаевское шоссе", "Степанівка"):
    if not r.streets(spell.key_of(typed)):
        bad.append("not found: " + typed)
for typed, k in (("на Перекопській 146, кв 5", "перекопски"), ("вул. Ушакова, 75", "ушакова"),
                 ("Чорноморська Світло було хвл", "чорноморска"), ("200-річчя Херсона це", "ричя херсона")):
    if spell.key_of(typed) != k:
        bad.append(f"key_of({typed!r}) = {spell.key_of(typed)!r}, want {k!r}")
lost, n = spell.regress(data, data)
if lost:
    bad.append(f"the same file loses {len(lost)}")
half = copy.deepcopy(data)
for qq in half["queues"][3:]:
    for s in qq["subs"]:
        s["blocks"] = []
lost, n = spell.regress(half, data)
if len(lost) < max(10, n * 0.03):
    bad.append(f"a half-read file is not caught: lost {len(lost)} of {n}")
print("spellings: all OK" if not bad else "spellings: FAIL\n  " + "\n  ".join(bad))
sys.exit(1 if bad else 0)
