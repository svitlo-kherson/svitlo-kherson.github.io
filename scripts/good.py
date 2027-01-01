"""«Добрі новини»: good news about the people of Kherson that fills itself. NOT switched on: nothing calls this file until the owner says yes.
Sources: public pages of four Telegram channels (t.me/s/…). Only what has already happened: a win, an award, a premiere, a discovery, newborns.
When in doubt the news is left out. Never shown: the war, the power grid, politics, courts, money, anything that gathers people in Kherson,
a name of a child (a name stays only when the post itself says the person is an adult), a number of a school or a club.
`python scripts/good.py` prints what is found now."""
import datetime
import re

import columns
import news

CHANNELS = (("kherson_miskrada", "Міська адміністрація"), ("khersonskaODA", "Обласна адміністрація"),
            ("suspilnekherson", "Суспільне Херсон"), ("mostks", "МОСТ"))
SAME_DAYS = 14                                 # the same news in another channel comes at most this much later
# on top of columns.STOP, anywhere in the post
BAD = re.compile(r"помер|смерт|пам.ят[іь]|похорон|суд[уді]|суддів|кримінал|затрима|штраф|збитк|незаконн|хабар|корупц|критично важлив|депутат|президент\w* укра|"
                 r"нескорен|героїв|героям|полк\w* |росія|російськ|війн|воєнн|небезпечн\w* (?:ситуац|умов)|безпеков|хворі|аварі", re.I)
# the first sentence: a defeat, something still to come, a gathering in the city itself
NOT = re.compile(r"поступи|програ[лв]|поразк|суперник|над херсонськ|запрошу|вируши|планую|відбудеться|реєстрац|голосуванн|оголо[сш]|взя(?:ли|в|ла) участь|взяла участь|"
                 r"\bу Херсоні (?:\w+ )?(?:провели|відбу|відкри|зібра|влаштув|пройш)|засідан|нарад|зустріч|делегат|бюджет|гривень|\bгрн|закуп|придба|партнер", re.I)
DONE = re.compile(r"вибор(?:о[вл]|ю)|здобу[влт]|посі[вл]|перемог|переміг|перемож|стал[аио]\b|\bстав\b|отримал|отримає|лауреат|створил|винайш|встанови|тріумф|завоюва|призначили|народил|потрапила|серед переможців|переможець", re.I)
KIND = (("👶", re.compile(r"народил\w+ .*(?:хлопчик|дівчин|двійн|малюк)", re.I)),
        ("🎭", re.compile(r"театр|вистав|режисер|концерт|музе|філармон|музичн|вокал|танц|танець|хореограф|ансамбл|художн|мисте|пісн|фестивал|читан|книг", re.I)),
        ("🔬", re.compile(r"науков|університет|студент|олімпіад|хакатон|винах|стипенд|вчител|педагог|освітян|дитсадк|журналіст|премі", re.I)),
        ("🏅", re.compile(r"медал|чемпіон|турнір|змаган|кубк|кубок|хокей|футзал|футбол|регат|спортсмен|борець|борц|боксер|боротьб|карате|дзюдо|шах|кіокуш", re.I)))
ADULT = re.compile(r"режисер|директор|вчител|педагог|журналіст|актор|акторк|художни[кц]|студент|науков[еиц]|професор|тренер\w* (?:став|визна)|лікар", re.I)
NAMES = re.compile(r"(?:\s*[–—-]?\s*)\b(?!Кубо?к|Херсон|Украї|Палац|Центр|Європ|Ліг|Гран)[А-ЯІЇЄҐ][а-яіїєґ’'ʼ]+(?:-[А-ЯІЇЄҐ]?[а-яіїєґ’'ʼ]+)?\s+(?!Кубо?к|Херсон|Украї|Палац|Центр|Європ|Ліг|Гран)[А-ЯІЇЄҐ][а-яіїєґ’'ʼ]+(?:-[А-ЯІЇЄҐ][а-яіїєґ’'ʼ]+)?(?=\s|,|\.)")
KID = re.compile(r"^(?:Юн[аи]й?\s+)?(Учениц[яі]|Учень|Учні|Вихован(?:ка|ець|ці|ки)|Школяр(?:ка|і)?)\s.*?\s(?=(?:здобу|вибор|посі|перем|став|стал|отрим|привез|привіз|успішно\s+(?:вист|предст)|тріумф))", re.I)
WHO = {"я": "Юна херсонка", "ка": "Юна херсонка", "ь": "Юний херсонець", "ець": "Юний херсонець", "р": "Юний херсонець", "н": "Юний херсонець"}
MINOR = columns.MINOR


def _first(text):
    one = next((x for x in re.split(r"\n+", text) if len(x.strip()) > 25), "")
    one = re.split(r"(?<=[а-яіїєґ»\"”\d)][.!?…])\s+(?=[А-ЯІЇЄҐ«])", one)[0]
    return re.sub(r"^[^\w«\"“]+", "", one).strip()


def _unname(one):
    """Names go, except in the titles («Зірка Святого Миколая») and after «імені»."""
    return "".join(x if k % 2 else NAMES.sub("", x) for k, x in enumerate(re.split(r"([«“\"][^»”\"]*[»”\"]|імені\s+[А-ЯІЇЄҐ]\S+\s+[А-ЯІЇЄҐ]\S+)", one)))


def line(text):
    """(icon, one sentence) or None."""
    import bot
    if columns.STOP.search(text) or BAD.search(text) or bot.war_kind({"text": text}, bot.topics()):
        return None
    one = _first(text)
    # newborns: the hospital is never named
    b = re.search(r"^\W*(Протягом \w+|За \w+|У \w+)\s[^\n]*?народил\w+\s+([^\n.!]+)", text)
    if b and re.search(r"хлопчик|дівчат|дівчин", b[2]):
        return "👶", f"{b[1]} у Херсоні народилися {b[2]}."
    if NOT.search(one) or not DONE.search(one) or one.endswith(("?", ":")) or "http" in one or not re.search("херсон", text[:400], re.I):
        return None
    ic = next((i for i, rx in KIND if rx.search(one)), None)
    if not ic:
        return None
    m = KID.match(one)
    if m and not ADULT.search(one[:m.end()]):
        w = m[1].lower()
        many = w[-1] in "іи"
        one = ("Юні херсонці" if many else next(v for k, v in WHO.items() if w.endswith(k))) + " " + one[m.end():]
    elif not ADULT.search(one):
        one = _unname(one)
    one = re.sub(r"\s*№\s*\d+", "", re.sub(r"[\u2600-\u27bf\ufe0f\U0001f000-\U0001faff]", "", one))
    one = re.sub(r"\s+([,.])", r"\1", re.sub(r"\s{2,}", " ", one)).strip()
    if MINOR.search(one) and _unname(one) != one or columns.SCHOOL.search(one) or not 35 <= len(one) <= 230 or not re.search("херсон", one, re.I):
        return None
    return ic, one if one[-1] in ".!…" else one + "."


STEM = lambda s: {w[:5] for w in re.findall(r"[а-яіїєґ’']{5,}", s.lower())} - {"херсо", "украї", "здобу", "перем", "місце", "юна", "юний", "змага", "турні", "міжна", "чемпі", "відкр"}  # noqa: E731


def same(a, b):
    """Two posts about one event: a common person within a few days, or nearly the same words."""
    days = abs((a["when"] - b["when"]).total_seconds()) / 86400
    if days > SAME_DAYS:
        return False
    team = lambda e: set(re.findall(r"[«“\"]([^»”\"]+)[»”\"]", e["t"]))  # noqa: E731
    if days <= 2 and a["i"] == b["i"] and team(a) & team(b):
        return True
    x, y = STEM(a["t"]), STEM(b["t"])
    near = len(x & y) / max(1, min(len(x), len(y)))
    return near >= .6 and len(x & y) >= 3 or days <= 4 and bool(a["p"] & b["p"]) and a["i"] == b["i"]


def people(text):
    return {m.strip(" –—-") for m in NAMES.findall(text)}


def choose(posts):
    """[(channel, id, when, text)] → the news, the newest first, every event once (the first channel that wrote about it)."""
    out = []
    for ch, i, when, text in sorted(posts, key=lambda p: p[2]):
        got = line(text)
        e = got and {"u": f"{ch}/{i}", "s": dict(CHANNELS)[ch], "i": got[0], "t": got[1], "when": when, "p": people(text)}
        if e and not any(same(e, x) for x in out):
            out.append(e)
    return out[::-1]


def read(days=3, fetch=news.fetch, pages=12):
    since, out = datetime.datetime.now(news.KYIV) - datetime.timedelta(days=days), []
    for ch, _ in CHANNELS:
        before = ""
        for _ in range(pages):
            try:
                page = news.posts(fetch(f"https://t.me/s/{ch}{before}"))
            except Exception as e:  # noqa: BLE001
                print("good: no", ch, str(e)[:80])
                break
            out += [(ch, i, w, t) for i, w, t in page if w >= since]
            if not page or page[0][1] < since:
                break
            before = f"?before={page[0][0]}"
    return out


# ---------- how it looks: two lines on the main page, all of them on dobri.html ----------
MONTHS = "січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня".split()
WHAT = {"👶": "Малюки", "🎭": "Культура", "🔬": "Люди й наука", "🏅": "Спорт"}
COLOR = {"👶": "#ad3a71", "🎭": "#6b4a9e", "🔬": "#1f6fbd", "🏅": "#1a7a52"}
FRESH = 21                                     # older news is not shown on the main page; nothing fresh: no block at all
CSS = """
.gdn{margin:18px 0 0}.gdn h2{text-align:center;margin:0 0 10px}.gd{display:grid;gap:10px;list-style:none;margin:0;padding:0}
.gd li{display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center;margin:0;padding:14px;border-radius:18px;border:2px solid var(--edge,var(--line));background:var(--box,var(--card))}
.gd i{width:50px;height:50px;border-radius:50%;display:grid;place-items:center;font-style:normal;font-size:26px;background:color-mix(in srgb,var(--g) 18%,transparent)}
.gd small{display:block;font-size:15px;font-weight:700;color:color-mix(in srgb,var(--g) 72%,var(--ink,currentColor));margin:0 0 3px}.gd b{display:block;font-weight:600;font-size:18px;line-height:1.4}
.gd a.src{display:inline-block;padding:8px 0 0;font-size:15px}.gdm{display:flex;justify-content:center;align-items:center;min-height:54px;margin:10px auto 0;padding:6px 24px;border-radius:16px;border:2px solid var(--edge,var(--line));font-weight:700;font-size:18px;text-decoration:none;color:inherit}
@media(min-width:900px){.gd{grid-template-columns:1fr 1fr}}
"""


def _li(e, src=False):
    import html
    d = e["when"]
    link = f'<a class="src" href="https://t.me/{e["u"]}" target="_blank" rel="noopener">Джерело: {html.escape(e["s"])}</a>' if src else ""
    return (f'<li style="--g:{COLOR[e["i"]]}"><i aria-hidden="true">{e["i"]}</i><span><small>{WHAT[e["i"]]}, {d.day} {MONTHS[d.month - 1]}</small>'
            f'<b>{html.escape(e["t"])}</b>{link}</span></li>')


def front(rows, now):
    """Two newest of different kinds, so that it is not all sport."""
    rows = [e for e in rows if (now - e["when"]).days <= FRESH]
    two = rows[:1] + [e for e in rows if e["i"] != rows[0]["i"]][:1]
    if len(two) < 2:
        return ""
    return (f'<div class="gdn"><h2>Добрі новини Херсона</h2><ul class="gd">{"".join(_li(e) for e in two)}</ul>'
            '<a class="gdm" href="dobri.html" data-gc="good">Усі добрі новини</a></div>')


def page(rows, site="https://svitlo-kherson.github.io/"):
    import city_look as look
    import extra_pages
    import misto
    head = ('<meta name="description" content="Добрі новини про херсонців: перемоги, нагороди, театр, наука, спорт.">\n'
            f'<link rel="canonical" href="{site}dobri.html">\n<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">')
    return extra_pages.page(misto.CSS + CSS, misto.THEME, "k-misto", "Добрі новини Херсона | Світло Херсон", head,
                            "Добрі новини", "Чим херсонці можуть пишатися",
                            f'<ul class="gd">{"".join(_li(e, True) for e in rows)}</ul>\n{look.HOME}', "kruchi", "")


if __name__ == "__main__":
    for e in choose(read()):
        print(e["when"].strftime("%d.%m"), e["i"], e["t"], "t.me/" + e["u"])
