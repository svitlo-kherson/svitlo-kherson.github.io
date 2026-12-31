#!/usr/bin/env python3
"""voda.html, transport.html, robota.html, telefony.html, vyplaty.html, oholoshennia.html — a page of its own for each city question people type into Google.

Made from news.json (water, transport, vacancies), from the phone lists of index.html (one place to correct a number) and from
notices.json (what the owner has approved in the bot, see notices.py) and city_aid.json (payments and documents: official sources only, each with a link and the day it was checked). save.sh runs this before every
commit, so the pages change with the news and need no script to be read. Dates are always written out: a saved or found copy never passes for today's.

  python scripts/city_pages.py            # all pages; writes only what changed
"""
import datetime
import html
import json
import re
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import misto  # noqa: E402
import seo_day  # noqa: E402
import mova  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KYIV = ZoneInfo("Europe/Kyiv")
E = html.escape
PAGES = [("voda", "💧", "Вода"), ("transport", "🚌", "Транспорт"), ("robota", "💼", "Робота"), ("vyplaty", "📄", "Виплати"), ("telefony", "📞", "Телефони"), ("oholoshennia", "📌", "Оголошення")]
RK = "https://t.me/rekruterkherson"

CSS = misto.CSS + """
.lead{border:2px solid var(--line)}.lead.bad{border-color:#d9822b}.lead b.big{display:block;font-size:24px;line-height:1.25;margin-bottom:6px}
.when{color:var(--mute);font-size:17px;margin-top:8px!important}
.tl{display:block;padding:14px 0;border-top:1px solid var(--line);text-decoration:none;color:inherit;white-space:normal!important}article>.tl:first-child{border-top:0;padding-top:0}article>.tl:last-child{padding-bottom:0}
.tl b,.tl small{display:block;line-height:1.3}.tl small{font-size:16px;color:var(--mute)}
.tl strong{display:flex;align-items:center;justify-content:center;gap:8px;max-width:340px;min-height:48px;margin:8px auto 0;border:2px solid var(--line);border-radius:12px;background:var(--bg);color:var(--link);font-size:21px;white-space:nowrap}.tl strong::before{content:"📞";font-size:18px}
.ns{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin:8px 0 4px;padding:0;list-style:none}.ns li{padding:6px 14px;border-radius:10px;background:#141519;color:#ffd21f;font-size:22px;font-weight:800;line-height:1.3}
nav a[aria-current]{background:#ffd21f;color:#141519;border-color:#ffd21f}
article .ns+h3{margin-top:14px}article h3+p+p,article p+p{margin-top:8px}
.job{display:block;text-decoration:none;color:inherit}.job b{display:block;font-size:20px;line-height:1.3}.job span{display:block;font-size:17px;color:var(--mute)}.job strong{display:table;margin:8px auto;padding:3px 14px;border-radius:999px;background:#ffd21f;color:#141519}
.job em{display:flex;align-items:center;justify-content:center;min-height:46px;margin-top:8px;border:2px solid var(--line);border-radius:12px;background:var(--bg);font-style:normal;font-weight:700;color:var(--link)}
.old{background:#ffd21f;color:#141519;border-radius:14px;padding:12px 16px;margin:12px 0}
"""
# the only script: a page opened from memory says so, and a page left open is loaded again when the person comes back to it
JS = """(function(){var d=document.body.dataset.day,t=Date.now(),k=function(){return new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Kyiv'}).format(new Date())};
try{if(d&&d<k())document.getElementById('old').hidden=false}catch(e){}
document.addEventListener('visibilitychange',function(){if(!document.hidden&&Date.now()-t>6e5&&navigator.onLine)location.reload()})})();"""


def day(iso):
    return seo_day.day_words(datetime.date.fromisoformat(iso))


def tel(name, note, num, shown):
    return f'<a class="tl" href="tel:{E(num)}"><span><b>{E(name)}</b><small>{E(note)}</small></span><strong>{E(shown)}</strong></a>'


def phones():
    """{"sos": [(name, note, tel, shown)], "city": …, "pg1": … "pg6": …} read from index.html, so a number is corrected in one place."""
    page = (ROOT / "index.html").read_text(encoding="utf-8")
    row = re.compile(r"\['([^'\]]+)','([^']*)','(\+?\d{3,13})','([^']+)'")
    tile = re.compile(r"\['([^'\]]+)','(\+?\d{3,13})','([^']+)','([^']*)'")
    clean = lambda t: re.sub(r"(?:вул|просп|пр)\. [^.]*?, \d+[-\w]*[.,]?\s*", "", html.unescape(t).replace("’", "’")).strip()  # noqa: E731
    m = page.index("<h3>Міські служби</h3>")
    out = {"city": [(a, b, c, d) for a, b, c, d in row.findall(page[m:page.index("</div>`", m)])]}
    for i in range(1, 7):
        a = page.index(f'id="pg{i}"')
        b = page.index(f'id="pg{i + 1}"') if i < 6 else page.index("</section>", a)
        got, sq = row.findall(page[a:b]), tile.findall(page[a:b])          # rows and the square tiles of the banks keep the note in another place
        out[f"pg{i}"] = [(n, clean(x), t, v) for n, x, t, v in got] if len(got) > len(sq) else [(n, clean(x), t, v) for n, t, v, x in sq]
    out["sos"] = [("Єдиний номер", "якщо не знаєте, куди дзвонити", "112", "112"), ("Пожежна", "екстрена", "101", "101"), ("Поліція", "екстрена", "102", "102"),
                  ("Швидка", "екстрена", "103", "103"), ("Запах газу", "екстрена", "104", "104")]
    out["power"] = [("Херсонобленерго", "аварія, немає світла не за графіком", "+380552480620", "(0552) 48-06-20"),
                    ("Херсонобленерго", "другий номер", "+380552480606", "(0552) 48-06-06")]
    return out


def rows(xs, *names):
    """The phones, or only those whose name begins with one of the given names."""
    return "".join(tel(*x) for x in xs if not names or x[0].startswith(names))


def post_text(p, n=600):
    import bot
    import news
    t = re.sub(r"\s+", " ", re.sub(r"#[^\W\d]\w*", " ", bot.city_text(p, n + 200)))
    t = re.sub(r"^[^\w«\"(]+", "", re.sub(r"^\W*UPD\s*:\s*", "", t, flags=re.I)).strip()
    return news.cut(t, n), bool(news.DANGER.search(p.get("text") or ""))


def latest(nj, kind):
    ps = sorted((p for p in nj.get("city") or [] if p.get("kind") == kind and p.get("d")), key=lambda p: (p["d"], p.get("at") or ""))
    return ps[-1] if ps else None


def post_card(p, head):
    t, war = post_text(p)
    link = "" if war else f' · <a href="{E(p.get("url") or "")}" target="_blank" rel="noopener">у Telegram</a>'
    return f'<article class="lead bad"><b class="big">{E(head)}</b><p>{E(t)}</p><p class="when">ХМВА, {day(p["d"])} {mova.ob("о " + E(p.get("at") or ""))}{link}</p></article>'


def voda(nj, today, ph):
    p = latest(nj, "water")
    if p:
        top = post_card(p, "Новина про воду")
    elif nj.get("date") == today:
        top = (f'<article class="lead"><b class="big">Повідомлень про перебої немає</b><p>Станом на {day(today)} ХМВА не повідомляла про перебої з водою в Херсоні. '
               "Якщо води немає саме у вас, телефонуйте у водоканал.</p></article>")
    else:
        top = '<article class="lead"><b class="big">Немає води?</b><p>Телефонуйте у водоканал: там знають, що сталося і коли дадуть воду.</p></article>'
    heat = latest(nj, "heat")
    return top + f"""
<h2>Куди дзвонити</h2><p>Натисніть на номер, і телефон сам його набере.</p>
<article>{rows(ph["city"], "Водоканал", "Тепло")}{"".join(tel(n, "показники й рахунки, щодня 8:00–17:00", t, v) for n, _, t, v in ph["pg1"] if n.startswith("Водоканал"))}</article>
<h2>Показники лічильника</h2><p>Передавайте щомісяця, навіть якщо водою тимчасово не користуєтеся.</p>
<article><ul><li>Кабінет: <a href="https://water.kherson.ua/new_cabinet/" target="_blank" rel="noopener">water.kherson.ua/new_cabinet</a></li>
<li>Бот у Telegram: <a href="https://t.me/GKH_IN_UA_BOT" target="_blank" rel="noopener">@GKH_IN_UA_BOT</a></li>
<li>Телефон або Viber: <a href="tel:+380956400907">095 640 09 07</a>, щодня 8:00–17:00</li></ul></article>
<h2>Коли води немає</h2><p>Кілька простих порад.</p>
<article><ul><li>Закрийте крани, щоб не залити сусідів, коли воду дадуть.</li><li>Вимкніть бойлер і пральну машину.</li>
<li>Коли вода піде, злийте першу, каламутну. Для пиття і їжі кип’ятіть.</li><li>Тримайте вдома запас: 3 літри питної води на людину на день.</li></ul></article>
""" + (("<h2>Опалення</h2><p>Остання офіційна новина.</p>" + post_card(heat, "Новина про тепло")) if heat else "")


def transport(nj, today, ph):
    t, ups = nj.get("transport") or {}, [p for p in nj.get("city") or [] if p.get("kind") == "transport" and p.get("d") == today]
    ups = sorted((p for p in ups if t.get("d") != today or (p.get("at") or "") > (t.get("at") or "")), key=lambda p: p.get("at") or "")
    out = ""
    if ups:
        out += post_card(ups[-1], "Зміни в русі сьогодні" if len(ups) == 1 else "Остання зміна в русі")
    if t.get("d") and (t.get("bus") or t.get("trol")):
        now_ = t["d"] == today
        nums = lambda xs: '<ul class="ns">' + "".join(f"<li>{E(x)}</li>" for x in xs) + "</ul>"  # noqa: E731
        head = f"Маршрути на {day(t['d'])}" if now_ else f"Маршрути за {day(t['d'])}"
        out += f'<article class="lead"><b class="big">{head}</b>' + ("" if now_ else "<p>Сьогоднішні з’являться тут, щойно їх оголосить ХМВА, зазвичай близько 8:30.</p>")
        if t.get("bus"):
            out += "<h3>Автобуси" + (f" · {t['nb']} на лінії" if t.get("nb") else "") + "</h3>" + nums(t["bus"])
        if t.get("trol"):
            out += "<h3>Тролейбуси" + (f" · {t['nt']} на лінії" if t.get("nt") else "") + "</h3>" + nums(t["trol"])
        if t.get("note"):
            out += f"<p>❗ {E(t['note'])}</p>"
        out += (f'<p class="when">ХМВА, {day(t["d"])} {mova.ob("о " + E(t.get("at") or ""))} · <a href="{E(t.get("url") or "")}" target="_blank" rel="noopener">у Telegram</a></p></article>')
    else:
        out += '<article class="lead"><b class="big">Маршрути з’являться зранку</b><p>ХМВА оголошує їх щодня, зазвичай близько 8:30.</p></article>'
    return out + f"""
<h2>Соціальне таксі</h2><p>Безплатно для літніх і маломобільних людей.</p>
<article>{rows(ph["pg2"], "Соціальне таксі")}</article>
<h2>Виїхати з міста</h2><p>Поїзди й безплатна евакуація.</p>
<article>{rows(ph["pg3"], "Укрзалізниця")}{rows(ph["pg2"], "Евакуація")}</article>
<article><h3>Коли рух змінюється</h3><p>Тролейбуси зупиняються, якщо немає струму в контактній мережі. Тоді їдьте автобусом. Зміни протягом дня з’являються на цій сторінці вгорі.</p></article>
"""


def robota(nj, today, ph):
    cap = lambda x: x[:1].upper() + x[1:]  # noqa: E731
    js = nj.get("jobs") or []

    def one(j):
        org = re.sub(r"^МКП «Виробниче управління водопровідно.*$", "Херсонський водоканал", j.get("org") or "")
        title = re.sub(r"(?<=\d)-(?=\d)", "\u2011", j.get("title") or "")
        title = re.sub(r"(?<=[а-яіїєґ]) ?- ?(?=[а-яіїєґ])", "-", title)   # «екскаватора - навантажувача»
        title = re.sub(r"^[Ee](?=[а-яіїєґ])", "е", title)
        return (f'<article><a class="job" href="{E(j["url"])}" target="_blank" rel="noopener"><b>{E(cap(title))}</b><span>{E(org)}</span>' +
                (f"<strong>{E(re.sub(r'(?<!\d)(\d{2})(\d{3})(?!\d)', r'\1 \2', re.sub(r'\s*[-–]\s*', ' – ', j['pay'])))}</strong>" if j.get("pay") else "") + f'<span>{day(j["d"])} <em>Опис і як подати резюме</em></span></a></article>')
    a, b = [j for j in js if j.get("src") != "rk"], [j for j in js if j.get("src") == "rk"]
    out = f'<article class="lead"><b class="big">Вакансій: {len(js)}</b><p>Лише місто Херсон, за останні два тижні. Натисніть на вакансію, щоб побачити опис і контакти.</p></article>' if js else ""
    if a:
        out += '<h2>Від громади</h2><p>Комунальні підприємства й установи. Джерело: <a href="https://t.me/robotaKS" target="_blank" rel="noopener">канал Херсонської громади</a>.</p>' + "".join(map(one, a))
    if b:
        out += f'<h2>Інші вакансії</h2><p>Джерело: канал <a href="{RK}" target="_blank" rel="noopener">«Рекрутинг Херсон та область»</a>. Умови уточнюйте в роботодавця.</p>' + "".join(map(one, b))
    if not js:
        out += f'<article class="lead"><b class="big">Вакансії в Telegram</b><p><a href="https://t.me/robotaKS">Канал громади</a> · <a href="{RK}">Рекрутинг Херсон</a></p></article>'
    return out + f"""
<h2>Центр зайнятості</h2><p>Підбір роботи, навчання, допомога по безробіттю.</p>
<article>{rows(ph["pg1"], "Центр зайнятості")}<div class="row"><a href="https://www.dcz.gov.ua/job" target="_blank" rel="noopener">Єдиний портал вакансій</a></div></article>
<article><h3>Обережно, шахраї</h3><p>Справжній роботодавець не бере грошей за працевлаштування й не просить код із SMS або CVV картки.</p></article>
"""


def telefony(nj, today, ph):
    sec = [("Екстрені", "Працюють цілодобово.", "sos"), ("Світло", "Світла немає не за графіком? Можливо, сталася аварія.", "power"), ("Вода, тепло, газ, ліфт", "Аварійні служби міста.", "city"),
           ("Документи, пенсія, податки", "Держпослуги й районні адміністрації.", "pg1"), ("Лікарні й допомога", "Лікар, соціальне таксі, евакуація, юрист, психолог.", "pg2"),
           ("Пошта й поїзди", "Посилки, пенсія на пошті, квитки.", "pg3"), ("Банки", "Загубили картку або не проходить оплата.", "pg4"),
           ("Мобільний зв’язок", "Баланс, тариф, немає зв’язку.", "pg5"), ("Домашній інтернет", "Ремонт, тариф, немає зв’язку.", "pg6")]
    nav = "".join(f'<a href="#t{i}">{E(h)}</a>' for i, (h, _, _) in enumerate(sec, 1))
    return ("<p>Натисніть на номер, і телефон сам його набере.</p>" + f'<nav aria-label="Розділи телефонів">{nav}</nav>' +
            "".join(f'<h2 id="t{i}">{E(h)}</h2><p>{E(s)}</p><article>{rows(ph[k])}</article>' for i, (h, s, k) in enumerate(sec, 1)))


def vyplaty(nj, today, ph):
    d = json.loads((Path(__file__).parent / "city_aid.json").read_text(encoding="utf-8"))
    out, nav = "", ""
    for s in d["sections"]:
        body = ""
        for x in s["items"]:
            if x.get("until", "9999") < today:                 # a term that has passed is not shown any more
                continue
            pts = "".join(f"<li>{E(p)}</li>" for p in x["points"])
            calls = "".join(tel(*c) for c in x.get("tel", []))
            src = " · ".join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(n)}</a>' for n, u in x["src"])
            body += (f'<article id="{x["id"]}"><h3>{E(x["t"])}</h3>' + (f"<p>{E(x['b'])}</p>" if x.get("b") else "") + f"<ul>{pts}</ul>{calls}"
                     f'<p class="when">Перевірено {day(x["checked"])} {x["checked"][:4]} · {src}</p></article>')
        if body:
            nav += f'<a href="#{s["id"]}">{E(s["n"])}</a>'
            out += f'<h2 id="{s["id"]}">{E(s["h"])}</h2><p>{E(s["p"])}</p>{body}'
    return (f'<nav aria-label="Розділи">{nav}</nav><article><h3>Обережно, шахраї</h3><p>Держава не просить переказати гроші, щоб отримати виплату. Нікому не кажіть код із SMS, CVV і PIN картки. '
            "Не заходьте в банк чи Дію за посиланням із повідомлення.</p></article>" + out +
            f'<h2>Не знаєте, куди звернутися?</h2><p>Порадять безплатно.</p><article>{rows(ph["pg1"], "Урядова", "Пенсійний", "ЦНАП")}{rows(ph["pg2"], "Правова")}</article>')


def oholoshennia(nj, today, ph):
    import notices
    f = ROOT / "notices.json"
    xs = [x for x in (json.loads(f.read_text(encoding="utf-8")).get("items") or [] if f.exists() else []) if x.get("k") in notices.KINDS]
    add = (f'<article class="lead"><b class="big">Подати оголошення</b><p>Безплатно, через нашого бота в Telegram. Без адреси й телефону: люди відповідають через бота, їхні повідомлення бачите тільки ви.</p>'
           f'<p><a class="btn" href="{BOT}ogo" target="_blank" rel="noopener">Подати оголошення</a></p></article>')
    if not xs:
        return (add + "<h2>Оголошень поки немає</h2><p>Будьте першими: продайте, віддайте або знайдіть майстра.</p>" + RULES)
    out = add
    for k, (ic, n) in notices.KINDS.items():
        mine = [x for x in xs if x["k"] == k]
        if mine:
            out += f'<h2>{ic} {E(n)}</h2><p>{len(mine)} на сайті.</p>' + "".join(
                f'<article id="o{int(x["id"])}"><p>{E(x["t"])}</p><p class="when">{day(x["d"])}</p>'
                f'<div class="row"><a href="{BOT}og_{int(x["id"])}" target="_blank" rel="noopener">Відповісти через бота</a></div></article>' for x in mine)
    return out + RULES


BOT = "https://t.me/svitlokherson_bot?start="
RULES = """
<h2>Щоб усе було безпечно</h2><p>Кожне оголошення перевіряємо перед публікацією.</p>
<article><ul><li>Не платіть наперед незнайомим людям.</li><li>Нікому не кажіть код із SMS, CVV і PIN картки.</li><li>Адресу називайте лише людині, з якою домовилися.</li>
<li>Щось не так? Натисніть «Відповісти через бота», там є кнопка «Поскаржитися».</li></ul></article>
"""

HEAD = {
    "voda": ("Вода в Херсоні сьогодні: перебої, телефони водоканалу", "Вода в Херсоні",
             "Чи є перебої з водою в Херсоні сьогодні, телефони Херсонводоканалу, аварійна, як передати показники лічильника. Лише офіційні повідомлення.",
             "Чи є перебої, куди дзвонити, як передати показники."),
    "transport": ("Транспорт Херсона сьогодні: маршрути автобусів і тролейбусів", "Транспорт Херсона",
                  "Які автобуси й тролейбуси курсують у Херсоні сьогодні, номери маршрутів, зміни в русі, соціальне таксі. За повідомленнями ХМВА.",
                  "Які маршрути працюють і що змінилося."),
    "robota": ("Робота в Херсоні: свіжі вакансії із зарплатами", "Робота в Херсоні",
               "Вакансії в місті Херсон із зарплатами: комунальні підприємства, лікарні, магазини, приватні роботодавці. Оновлюється щодня.",
               "Свіжі вакансії міста із зарплатами й контактами."),
    "vyplaty": ("Виплати й документи в Херсоні: субсидія, ВПО, житло, пенсія", "Виплати й документи",
                "Які виплати можна отримати в Херсоні, хто має право, куди подати заяву, телефони. Субсидія, ВПО, єВідновлення, поранені, пенсія. Офіційні джерела.",
                "Хто має право, куди подати заяву, куди дзвонити. Лише з офіційних джерел."),
    "oholoshennia": ("Оголошення Херсона: продам, віддам, шукаю майстра", "Оголошення сусідів",
                     "Безплатні оголошення Херсона: продам, віддам, шукаю майстра. Кожне перевіряємо перед публікацією, без адрес і телефонів у відкритому доступі.",
                     "Продам, віддам, шукаю майстра. Безплатно й після перевірки."),
    "telefony": ("Телефони Херсона: водоканал, обленерго, газ, лікарні, ЦНАП", "Корисні телефони Херсона",
                 "Телефони служб Херсона: аварійна світла, водоканал, тепло, газ, ліфти, лікарні, ЦНАП, пенсійний фонд, соціальне таксі, банки, інтернет.",
                 "Аварійні служби, лікарні, документи, пошта, банки."),
}


def page(key, nj, today, ph, links):
    title, h1, desc, sub = HEAD[key]
    url = f"{misto.SITE}{key}.html"
    nav = "".join(f'<a href="{k}.html"' + (' aria-current="page"' if k == key else "") + f">{i} {n}</a>" for k, i, n in PAGES)
    live = f' data-day="{today}"' if key in ("voda", "transport", "robota") else ""
    old = f'<p class="old" id="old" hidden>Це дані за {day(today)}. <a href="{key}.html" style="color:inherit">Оновити</a></p>' if live else ""
    return f"""<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)} | Світло Херсон</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{misto.SITE}og.png"><meta property="og:locale" content="uk_UA">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
{misto.THEME}
<style>
{CSS}</style>
</head>
<body{live}>
<header><div><a class="back" href="./">← Чи є світло за вашою адресою</a>
<h1>{E(h1)}</h1><p>{E(sub)}</p></div></header>
<main>
<nav class="city" aria-label="Місто">{nav}</nav>
{old}
{globals()[key](nj, today, ph)}
<section class="end"><h2>Новини міста щодня</h2><p>Зранку світло, вода, транспорт і погода одним повідомленням.</p>
<div class="btns"><a class="btn" href="{E(links['channel'])}">Telegram</a><a class="btn" href="{E(links['viber'])}">Viber</a><a class="btn" href="misto.html">Історії Херсона</a></div>
<p>Помітили помилку? Напишіть у <a href="{E(links['chat'])}">чат сусідів</a>. Сайт неофіційний, безкоштовний і без реклами, його можна <a href="{misto.JAR}">підтримати</a> 💛</p></section>
</main>
{"<script>" + JS + "</script>" if live else ""}
</body>
</html>
"""


def build(nj=None, today=None):
    today = today or datetime.datetime.now(KYIV).date().isoformat()
    nj = json.loads((ROOT / "news.json").read_text(encoding="utf-8")) if nj is None else nj
    links, ph = json.loads((Path(__file__).parent / "links.json").read_text(encoding="utf-8")), phones()
    return {k: page(k, nj, today, ph, links) for k, _, _ in PAGES}


def main():
    for k, t in build().items():
        f = ROOT / f"{k}.html"
        if not f.exists() or f.read_text(encoding="utf-8") != t:
            f.write_text(t, encoding="utf-8", newline="\n")
            print("city page:", f.name)


if __name__ == "__main__":
    main()
