"""Regression test: the bot's answer about a підчерга is «answer first, details folded».  Run:  python scripts/test_answers.py
For every підчерга at several times of the day: the answer is short, says clearly if there is light, the folded block is balanced and
the whole message is far from Telegram's limit."""
import datetime
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bot  # noqa: E402
bot.neighbours_off = lambda sub: (0, "", "")      # these checks are about the schedule; live neighbours' reports must not change them
bot.neighbours_back = lambda sub: 0


def main():
    bad, real = [], bot.ann_wait
    for wait in (real, lambda now=None: False):      # as it is now, and as on a day with announcements
        bot.ann_wait = wait
        bad += run()
    for b in bad[:12]:
        print("✗", b)
    print("answers:", "all OK" if not bad else f"{len(bad)} problem(s)")
    sys.exit(1 if bad else 0)


def run():
    bad = []
    today = datetime.datetime.now(bot.KYIV).replace(second=0, microsecond=0)
    for sub in bot.subs():
        for hh in (2, 7, 10, 13, 17, 21, 23):
            now = today.replace(hour=hh, minute=15)
            head, details = bot.status_parts(sub, now)
            text = f"{head}\n\n📍 <b>X 1</b> — підчерга <b>{sub}</b>\n\n<blockquote expandable>{details}</blockquote>"
            unsure = bot.ann_wait(now) and "точно невідомо" in head and "За графіком" in head      # nothing announced yet: test_annwait.py
            if not unsure and not re.search(r"Зараз світл|Світло, найімовірніше", head):
                bad.append(f"{sub} {hh}:15 — the answer does not say if there is light: {head[:60]!r}")
            if len(head) > 260 or head.count("\n") > 3:
                bad.append(f"{sub} {hh}:15 — the answer is too long ({len(head)} characters)")
            if len(text) > 3500:
                bad.append(f"{sub} {hh}:15 — message too long ({len(text)})")
            for tag in ("b", "i", "blockquote"):
                if len(re.findall(rf"<{tag}[ >]", text)) != len(re.findall(rf"</{tag}>", text)):
                    bad.append(f"{sub} {hh}:15 — unbalanced <{tag}>")
    return bad


if __name__ == "__main__":
    main()
