"""Renamed streets from the city council's news (miskrada-ks.gov.ua), read once a day by bot.city_renames: the lines are parsed into
«old → new» (the new name put back from the accusative), a city street the file still has under its old name is taught to the search
by itself, a news item about the villages only gets the owner's «add» button, the first run only remembers the news that exist.
The texts below are lines of real news (02.04.2024, 11.01.2024, 26.04.2024). Run: python scripts/test_cityrenames.py"""
import datetime
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import addr  # noqa: E402
import bot  # noqa: E402

bad = []
K = bot.KYIV
tmp = Path(tempfile.mkdtemp())
bot.LEARNED = addr.LEARNED = tmp / "learned.json"
bot.LEARNED.write_text('{"aliases": {}}', encoding="utf-8")
sent = []
bot.api = lambda m, **k: sent.append((m, k)) or {"message_id": 1}
bot.admins = lambda: [1]

# 1. parsing
p = bot.parse_renames("<p>🔹вулиця Генерала Видригана перейменована на вулицю Широку;</p><p>🔹площа Івана Мозгового перейменована на площу Університетську;</p>"
                      "<p>🔹вулиця Герцена перейменована на вулицю Терентія Якушева;</p><p>🔹проїзд Добролюбова перейменований на проїзд Гната Хоткевича;</p>"
                      "<p>▫провулок Островського (Корабельний район) перейменований на Молочну балку;</p>"
                      "<p>▫вулиця Гагаріна (Зеленівка) перейменована на вулицю Михайла Грушевського;</p>")
want = [("вулиця", "Генерала Видригана", "Широка", ""), ("площа", "Івана Мозгового", "Університетська", ""),
        ("вулиця", "Герцена", "Терентія Якушева", ""), ("проїзд", "Добролюбова", "Гната Хоткевича", ""),
        ("провулок", "Островського", "Молочна балка", "Корабельний район"), ("вулиця", "Гагаріна", "Михайла Грушевського", "Зеленівка")]
if p != want:
    bad.append(("parse", p))

# 2. a city news item: learned by itself; an old name the file does not have is only listed
old_city = next(r["street"] for r in addr.city_rows(addr.rows()) if r["street"] == "Перекопська")
city_news = (f"<h1>У Херсоні перейменовано ряд топонімів</h1><p>🔹вулиця {old_city} перейменована на вулицю Тестову Нову;</p>"
             "<p>🔹вулиця Вигаданої Неіснуючої перейменована на вулицю Іншу;</p>")
village_news = ("<h1>Чергову низку перейменовано</h1><p>на території Антонівського старостинського округу перейменовано:</p>"
                "<p>🔹вулиця Перекопська перейменована на вулицю Сільську Нову;</p>")
search = '<a href="https://miskrada-ks.gov.ua/news/old-one/">old</a>'
pages = {}


def fetch(url):
    if "?s=" in url:
        return search
    return pages[url]


st = {}
now = datetime.datetime(2026, 12, 28, 10, 30, tzinfo=K)
bot.city_renames(st, now=now, fetch=fetch)                 # the first run: only remembers
if st.get("mr_seen") != ["https://miskrada-ks.gov.ua/news/old-one/"] or sent:
    bad.append(("first run", st, sent))
search = search + '<a href="https://miskrada-ks.gov.ua/news/new-city/">c</a><a href="https://miskrada-ks.gov.ua/news/new-villages/">v</a>'
pages["https://miskrada-ks.gov.ua/news/new-city/"] = city_news
pages["https://miskrada-ks.gov.ua/news/new-villages/"] = village_news
bot.city_renames(st, now=now, fetch=fetch)                 # the same day: not again
if sent:
    bad.append(("twice a day", sent))
bot.city_renames(st, now=now + datetime.timedelta(days=1), fetch=fetch)
learned = json.loads(bot.LEARNED.read_text(encoding="utf-8"))["aliases"]
if learned.get(bot.norm_key("Тестова Нова")) != old_city:
    bad.append(("city rename learned", learned))
if any("сільськ" in k for k in learned):
    bad.append(("a village news item learned without the owner", learned))
msgs = [k for m, k in sent if m == "sendMessage"]
if len(msgs) != 2 or "Вигаданої Неіснуючої" not in msgs[0]["text"] or not any(b["callback_data"].startswith("ra:") for r in msgs[1]["reply_markup"]["inline_keyboard"] for b in r):
    bad.append(("owner messages", [m["text"][:120] for m in msgs]))
r = addr.find_any("Тестова Нова 146", sentence=True)
if not r or r.get("street") is None:
    bad.append(("search by the new name", r))
# the owner's «add» button
cb_ = next(b["callback_data"] for r in msgs[1]["reply_markup"]["inline_keyboard"] for b in r if b["callback_data"].startswith("ra:"))
bot.handle_callback(st, {"id": "q", "data": cb_, "from": {"id": 1}, "message": {"message_id": 1, "chat": {"id": 1, "type": "private"}}})
learned = json.loads(bot.LEARNED.read_text(encoding="utf-8"))["aliases"]
if learned.get(bot.norm_key("Сільська Нова")) != old_city:
    bad.append(("owner add", learned))
# 3. the site is down: nothing changes, it tries again tomorrow
st2 = {"mr_seen": []}
bot.city_renames(st2, now=now, fetch=lambda u: (_ for _ in ()).throw(OSError("down")))
if st2.get("mr_seen") != []:
    bad.append(("site down", st2))
if st2.get("mr_bad") != now.date().isoformat() or "down" not in st2.get("mr_e", ""):
    bad.append(("site down is remembered", st2))
n_ = []
bot.city_renames(st2, now=now + datetime.timedelta(minutes=20), fetch=lambda u: n_.append(u) or "")
if n_:
    bad.append(("tried again within the hour", n_))
bot.city_renames(st2, now=now + datetime.timedelta(minutes=70), fetch=lambda u: n_.append(u) or "")
if not n_ or "mr_bad" in st2 or st2.get("mr_ok") != now.date().isoformat():
    bad.append(("tried again an hour later", st2))
# 4. the city site refuses GitHub's servers (403): the same news is read from the council's Telegram channel
def tg_page(posts_):
    return "".join(f'<div class="tgme_widget_message_wrap"><div data-post="kherson_miskrada/{pid}"></div>'
                   f'<div class="tgme_widget_message_text js-message_text">{txt}</div><time datetime="2026-12-29T09:00:00+00:00"></time></div>'
                   for pid, txt in posts_)
tg_posts = [(500, "Про перейменування. Вулиця Стара Тестова перейменована на вулицю Нову Тестову.")]
def fetch_tg(url):
    if "miskrada-ks.gov.ua" in url:
        raise OSError("HTTP Error 403: Forbidden")
    return tg_page(tg_posts)
st3 = {}
bot.city_renames(st3, now=now, fetch=fetch_tg)                 # first run: remembers the channel's posts
if st3.get("mr_seen") != ["https://t.me/kherson_miskrada/500"] or "mr_bad" in st3 or st3.get("mr_ok") != now.date().isoformat():
    bad.append(("telegram fallback, first run", st3))
tg_posts.append((501, f"<b>Перейменування</b><br>вулиця {old_city} перейменована на вулицю Телеграмну Нову;"))
sent.clear()
bot.city_renames(st3, now=now + datetime.timedelta(days=1), fetch=fetch_tg)
learned = json.loads(bot.LEARNED.read_text(encoding="utf-8"))["aliases"]
if learned.get(bot.norm_key("Телеграмна Нова")) != old_city:
    bad.append(("telegram fallback learned", learned, [k["text"][:80] for m, k in sent if m == "sendMessage"]))
print("\n".join(map(str, bad)) if bad else "city renames: all OK")
sys.exit(1 if bad else 0)
