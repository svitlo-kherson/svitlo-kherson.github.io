"""The stories, years, streets, riddles, games, quiz, old photos, calendar and the posts of two years never speak about the war
(the owner, 02.01.2027: «Ненадо чтобы про войну было… и чтобы нигде небыло на сайте»). What people need for a practical matter
(payments, useful phones, the reason of an outage, the line about addresses) is not here. Run: python scripts/test_no_war.py"""
import json
import pathlib
import re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
WAR = re.compile(r"\bвійн|\bвоєн|\bвоюва|військов(?!ий форштад|ого форштад|ому)|\bокуп(?!н)|визвол|звільнен|звільнили (?:міст|Херсон)|обстріл|\bворо[гж](?!к|и[тл])|\bросі[йяєї]|загину(?!ть бджоли)|\bвбит|розстріл"
                 r"|перемог|\bоборон|захисник|захисниц|нескорен|\bзбройн|\bснаряд|\bдрон|\bракет|вибух|\bзсу\b|\bармі|солдат|\bполонен|\bполоні?\b|гармат|\bтанк|нацизм|фашис|каховськ\w+ гес|підірв|зруйнова|\bміни\b|\b2022\b", re.I)
bad = []


def walk(name, o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k not in ("s", "src", "page", "u"):
                walk(f"{name}.{k}", v)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(f"{name}[{i}]", v)
    elif isinstance(o, str) and not o.startswith("http") and WAR.search(o):
        bad.append((name, WAR.search(o)[0], o[:90]))


for f in (HERE / "rubrics.json", HERE / "story_pics.json", HERE / "old_kherson.json", ROOT / "old-places.json", ROOT / "quiz.json", ROOT / "kalendar.json"):
    walk(f.name, json.loads(f.read_text(encoding="utf-8")))
for f in ("years.txt", "streets.txt", "quiz.txt", "kalendar.txt", "recipes.txt"):
    for i, x in enumerate((HERE / f).read_text(encoding="utf-8").splitlines(), 1):
        if not x.startswith("#"):
            walk(f"{f}:{i}", re.sub(r"https?://\S+", "", x))
import rubric  # noqa: E402

walk("rubric.FIXED", list(rubric.FIXED.values()))
assert not bad, bad
assert all(WAR.search(t) for t in ("Після визволення Херсона", "українські військові", "окупанти вивезли", "через війну")) and not WAR.search("обережно, купуйте окуляри й танцюйте")
print("no war: OK")
