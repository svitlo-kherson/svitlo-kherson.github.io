"""Українська мова: «об 11:00», а не «о 11:00» (об одинадцятій). Час у тексти підставляє програма, тому правимо готовий текст
в одному місці: Telegram — bot.tel_fix, Viber і Facebook — viber.plain, картинки — card.py, сторінки — city_pages.py; на сайті — ob() в index.html."""
import re

_OB = re.compile(r"(?<![\w'’])([оО])(?=[ \u00a0](?:<b>)?11:\d\d)")


def ob(t):
    return _OB.sub(r"\1б", t or "")
