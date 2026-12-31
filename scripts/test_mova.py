"""Ukrainian: «об 11:00» everywhere, and the wrong turns of speech corrected on 31.12.2026 do not come back into the texts people see."""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import bot  # noqa: E402
import mova  # noqa: E402
import viber  # noqa: E402

bad = []
for a, b in (("Увімкнуть о <b>11:00</b>", "Увімкнуть об <b>11:00</b>"), ("О 11:15: зміни", "Об 11:15: зміни"), ("(о 11:00)", "(об 11:00)"),
             ("о 12:00, о 1:11, о 21:11", "о 12:00, о 1:11, о 21:11"), ("з 9:00 до 11:00", "з 9:00 до 11:00"), ("світло 11:00", "світло 11:00")):
    for f in (mova.ob, bot.tel_fix):
        if f(a) != b:
            bad.append((f.__name__, a, f(a)))
if viber.plain("⏰ О <b>11:00</b> вимкнуть") != "⏰ Об 11:00 вимкнуть":
    bad.append(("viber", viber.plain("⏰ О <b>11:00</b> вимкнуть")))

ROOT = pathlib.Path(__file__).resolve().parent.parent
WRONG = re.compile(r"(?<![|(:])безплатн(?!\\w|о\|)|наступаючим|слідкуйте|приймати участь|на протязі|слідуюч|давайте знайомитися|[Оо]плата за світло|значить уже|"
                   r"не запаліть|якщо його не відкривати|\bВас святами", re.I)
for f in [*ROOT.glob("*.html"), *(ROOT / "scripts").glob("*.py"), ROOT / "scripts" / "rubrics.json"]:
    if f.name.startswith("test_"):
        continue
    for n, line in enumerate(f.read_text(encoding="utf-8").split("\n"), 1):
        m = WRONG.search(line)
        if m and not (m.group() == "вас святами"):
            bad.append((f.name, n, m.group()))
page = (ROOT / "index.html").read_text(encoding="utf-8")
if re.search(r"(?<![\w'’])[оО] (?:<b>)?\$\{(?:esc|fmt)\(", page):
    bad.append(("index.html", "час без ob()"))
print("mova:", "OK" if not bad else bad)
sys.exit(1 if bad else 0)
