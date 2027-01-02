"""misto.html — the page about the city: today's text, stories, words, home tips, riddles, games. Made from rubrics.json, the same texts as
the posts and on the same days (rubric.item). save.sh runs it, so the page gets a new text every day by itself; what is not yet due is not shown.
The newest SHOW texts of a kind are here, the older ones in misto-arkhiv.html; the main page gets a line «Сьогодні: …» (<!--DAY-->).

  python scripts/misto.py [2027-06-15]      after every change of rubrics.json or of the look
Plain HTML: opens on an old phone, readable without JavaScript, found by search engines. Every card has a link of its own to forward."""
import datetime
import html
import json
import pathlib
import re
import sys
import urllib.parse
from zoneinfo import ZoneInfo

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import city_look as look
import extra_pages  # noqa: E402
import cityhist  # noqa: E402
import quiz  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://svitlo-kherson.github.io/"
PAGE = SITE + "misto.html"
JAR = "https://send.monobank.ua/jar/57vSCo5spS"
E = html.escape
TIPS = '<article><h3>Коли немає світла</h3><p>Вода, павербанк, генератор, пункти незламності: сім коротких порад.</p><div class="row"><a href="./#tips">Відкрити поради</a></div></article>\n'

# the same look as on the main page: a theme chosen there, else the one it showed in the last 3 hours, else the phone's own;
# «Більший шрифт» switched on there (gpv-big) works here too (class «big»)
THEME = """<script>(function(){try{var g=function(k){return localStorage.getItem(k)||''},t=g('gpv-theme'),n=g('gpv-tnow').split(' ');
if(t!=='dark'&&t!=='light')t=Date.now()-n[1]<108e5?n[0]:'';if(t==='dark'||t==='light')document.documentElement.setAttribute('data-theme',t);
if(g('gpv-big')==='1')document.documentElement.classList.add('big')}catch(e){}
try{var x=new Intl.DateTimeFormat('en-US',{timeZone:'Europe/Kyiv',month:'numeric',day:'numeric'}).format(new Date()).split('/');if(x[0]==12||(x[0]==1&&x[1]<15))document.documentElement.classList.add('xmas')}catch(e){}})()</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Golos+Text:wght@400;600;700&display=swap" rel="stylesheet" media="print" onload="this.media='all'">"""
CSS = """:root{color-scheme:light dark;--bg:#fff;--ink:#141519;--mute:#4f535b;--line:#d9d8d2;--card:#f5f4ef;--link:#0b57a4}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#0c1018;--ink:#f0eee8;--mute:#b2b1aa;--line:#364154;--card:#1a212d;--link:#8ec5ff}}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark;--bg:#0c1018;--ink:#f0eee8;--mute:#b2b1aa;--line:#364154;--card:#1a212d;--link:#8ec5ff}
*{box-sizing:border-box}html{scroll-behavior:smooth}@media (prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
body{margin:0;background:var(--bg);color:var(--ink);font:19px/1.5 "Golos Text",system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;overflow-wrap:break-word}
header{background:#141519;color:#f6f4ec;padding:20px 16px 26px}header>div,main{max-width:860px;margin:0 auto}
a.back{color:#ffd21f;display:inline-block;padding:10px 0}
h1{font-size:clamp(30px,7vw,44px);line-height:1.15;margin:8px 0}header p{margin:0;max-width:34em}
main{padding:8px 16px 48px}
nav{display:flex;flex-wrap:wrap;gap:10px;margin:18px 0 4px}
nav a,.btn{display:inline-flex;align-items:center;min-height:48px;padding:8px 18px;border-radius:14px;font:inherit;font-weight:700;text-decoration:none;cursor:pointer}
nav a{background:var(--card);color:var(--ink);border:2px solid var(--line)}
main{max-width:892px}nav.city{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));margin-bottom:18px}nav.city a{justify-content:center;padding:8px 6px;white-space:nowrap}
@media(max-width:360px){nav.city a{font-size:16px;padding-inline:4px}}@media(min-width:620px){nav.city{grid-template-columns:repeat(3,minmax(0,1fr))}}nav:not(.city){margin-bottom:18px}
.btn{border:0;background:#ffd21f;color:#141519}
h2{font-size:28px;line-height:1.2;margin:40px 0 4px;scroll-margin-top:12px}h2+p{margin:0 0 14px;color:var(--mute)}
article{background:var(--card);border-radius:18px;padding:16px 18px;margin:12px 0;scroll-margin-top:12px}
article:target{outline:4px solid #ffd21f}
h3{font-size:22px;line-height:1.25;margin:0 0 6px}article p{margin:0}
.row{display:flex;flex-wrap:wrap;gap:4px 20px;margin-top:8px;font-size:17px}
.row a,.row button{color:var(--link);background:none;border:0;padding:10px 0;font:inherit;text-decoration:underline;cursor:pointer;min-height:44px}
details{margin-top:8px}summary{cursor:pointer;font-weight:700;color:var(--link);padding:10px 0;min-height:44px}
.end{margin-top:44px;padding-top:8px;border-top:2px solid var(--line)}.end .btns{display:flex;flex-wrap:wrap;gap:10px;margin:12px 0}
a{color:var(--link)}:focus-visible{outline:3px solid #ffd21f;outline-offset:3px}
/* the look of the main page: everything in the middle, bordered cards, points as even boxes, every action a button */
header,main{text-align:center}h1,h2,h3,p,li,.job b,.tl b,.tl small{text-wrap:balance}header p{margin-inline:auto}
.old{margin:14px 0 0!important}
a.back{padding:10px 18px;border:2px solid #ffd21f;border-radius:14px;text-decoration:none;font-weight:700;font-size:17px;line-height:1.3}
nav:not(.city){display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}nav:not(.city) a{justify-content:center;padding:8px;font-size:17px;line-height:1.25;background:none}
nav:not(.city) a:last-child:nth-child(odd){grid-column:1/-1}@media(min-width:620px){nav:not(.city){display:flex;justify-content:center}nav:not(.city) a{padding:8px 18px}}
h2{font-size:26px;margin-top:36px}h3{font-size:21px}article{border:2px solid var(--line);padding:16px 14px}
article>:first-child{margin-top:0!important}article>:last-child{margin-bottom:0!important}
article ul:not(.ns){list-style:none;margin:12px 0 0;padding:0;display:grid;grid-template-columns:minmax(0,1fr);gap:8px;overflow-wrap:anywhere}article ul:not(.ns) li{margin:0;padding:10px 12px;border-radius:12px;background:var(--bg);line-height:1.4}
.row{justify-content:center;gap:10px;margin-top:12px}.row a,.row button{display:inline-flex;align-items:center;padding:8px 16px;border:2px solid var(--line);border-radius:12px;background:var(--bg);font-weight:700;text-decoration:none}
.row [hidden]{display:none}details p{margin:0}.end .btns{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.btn{justify-content:center}.end .btn:last-child:nth-child(odd){grid-column:1/-1}
@media(min-width:620px){.end .btns{grid-template-columns:repeat(4,minmax(0,1fr))}}a[href^="tel:"]{white-space:nowrap}.when a{display:inline-block}h1{margin:16px 0 8px}
html.big body{zoom:1.22}@media(max-width:480px){html.big nav.city a{font-size:15px;padding-inline:2px}}@media(max-width:360px){html.big nav.city a{font-size:12.5px}}
article>ul+.tl{border-top:0;padding-top:16px}article .big+h3,article .big+p+h3{margin-top:14px}
/* свята (клас xmas: 1.12–14.01 за Києвом, далі зникає саме): гірлянда і сніг у шапці, як на головній */
.xmas header,.xmas .xh{position:relative;overflow:hidden;--fl:#ffffffc9}.xmas header{padding-top:34px}.xmas header>div{position:relative;z-index:1}
.xmas header::before,.xmas .xh::before{content:"";position:absolute;left:0;right:0;top:0;height:20px;background:url("data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 width=%22104%22 height=%2220%22 viewBox=%220 0 104 20%22%3E%3Cpath d=%22M0 1Q13 13 26 1Q39 13 52 1Q65 13 78 1Q91 13 104 1%22 fill=%22none%22 stroke=%22%237a8291%22 stroke-width=%221.3%22/%3E%3Ccircle cx=%2213%22 cy=%2212.5%22 r=%227%22 fill=%22%234aa8ff%22 opacity=%22.22%22/%3E%3Crect x=%2211.4%22 y=%226.6%22 width=%223.2%22 height=%223%22 fill=%22%2359616f%22/%3E%3Cellipse cx=%2213%22 cy=%2212.8%22 rx=%223.1%22 ry=%224.2%22 fill=%22%234aa8ff%22/%3E%3Ccircle cx=%2239%22 cy=%2212.5%22 r=%227%22 fill=%22%2335c98a%22 opacity=%22.22%22/%3E%3Crect x=%2237.4%22 y=%226.6%22 width=%223.2%22 height=%223%22 fill=%22%2359616f%22/%3E%3Cellipse cx=%2239%22 cy=%2212.8%22 rx=%223.1%22 ry=%224.2%22 fill=%22%2335c98a%22/%3E%3Ccircle cx=%2265%22 cy=%2212.5%22 r=%227%22 fill=%22%23ff7ab8%22 opacity=%22.22%22/%3E%3Crect x=%2263.4%22 y=%226.6%22 width=%223.2%22 height=%223%22 fill=%22%2359616f%22/%3E%3Cellipse cx=%2265%22 cy=%2212.8%22 rx=%223.1%22 ry=%224.2%22 fill=%22%23ff7ab8%22/%3E%3Ccircle cx=%2291%22 cy=%2212.5%22 r=%227%22 fill=%22%23a78bfa%22 opacity=%22.22%22/%3E%3Crect x=%2289.4%22 y=%226.6%22 width=%223.2%22 height=%223%22 fill=%22%2359616f%22/%3E%3Cellipse cx=%2291%22 cy=%2212.8%22 rx=%223.1%22 ry=%224.2%22 fill=%22%23a78bfa%22/%3E%3C/svg%3E") 50% 0/104px 20px repeat-x}
.xmas header::after,.xmas .xh::after{content:"";position:absolute;left:0;right:0;bottom:0;top:-270px;pointer-events:none;background-image:radial-gradient(circle at 64px 159px,var(--fl) 1.7px,#0000 2.5px),radial-gradient(circle at 188px 206px,var(--fl) 2.8px,#0000 3.6px),radial-gradient(circle at 43px 50px,var(--fl) 1.7px,#0000 2.5px),radial-gradient(circle at 9px 209px,var(--fl) 2.4px,#0000 3.2px),radial-gradient(circle at 208px 34px,var(--fl) 2px,#0000 2.8px),radial-gradient(circle at 137px 188px,var(--fl) 2.4px,#0000 3.2px),radial-gradient(circle at 203px 92px,var(--fl) 1.7px,#0000 2.5px),radial-gradient(circle at 71px 113px,var(--fl) 1.7px,#0000 2.5px),radial-gradient(circle at 216px 137px,var(--fl) 2.4px,#0000 3.2px),radial-gradient(circle at 133px 131px,var(--fl) 2px,#0000 2.8px),radial-gradient(circle at 67px 246px,var(--fl) 2.4px,#0000 3.2px);background-size:240px 270px;animation:xsn 17s linear infinite}
@keyframes xsn{to{transform:translate3d(0,270px,0)}}@media(prefers-reduced-motion:reduce){.xmas header::after,.xmas .xh::after{display:none}}""" + look.CSS


CSS_P = """/* малюнок історії: на всю ширину картки, підпис і автор під ним */
article:has(>.pic){border-top:2px solid var(--line)!important}article>.pic,article>.pic:first-child{margin:-16px -14px 12px!important}.pic img{display:block;width:min(100%,calc(420px*var(--r,1.5)));height:auto;aspect-ratio:var(--r,1.5);margin:0 auto;border-radius:16px 16px 0 0}.pic img.tall{position:relative;top:14px;margin-bottom:14px;border-radius:14px}.pic figcaption{padding:7px 14px 0;font-size:15px;line-height:1.35;color:var(--mute);text-wrap:balance}.pic a{color:inherit;display:inline-block}
"""
CSS_M = """nav.tabs:not(.city){display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}nav:is(.n2,.n4,.n8).tabs:not(.city){grid-template-columns:repeat(2,minmax(0,1fr))}nav.tabs:not(.city) a{flex-direction:column;gap:5px;padding:12px 4px;background:var(--card);border-radius:16px;min-height:96px}nav.tabs a[aria-current]{background:linear-gradient(135deg,var(--c),var(--c2));color:#fff}nav.tabs a[aria-current] small{color:#fff}
.tab article,#day-1{position:relative;padding-top:18px;border-top:5px solid var(--c2)}details[open] p{animation:up .3s ease-out}
"""
# one section at a time; a link to a card or a section opens the section it is in
TABS = """(function(){var T=[].slice.call(document.querySelectorAll('.tab')),L=[].slice.call(document.querySelectorAll('.tabs a')),
S=function(t){T.forEach(function(x){x.hidden=x!=t});L.forEach(function(a){if(a.hash=='#'+t.querySelector('h2').id)a.setAttribute('aria-current','true');else a.removeAttribute('aria-current')})},
G=function(go){var e=location.hash.length>1&&document.getElementById(location.hash.slice(1)),t=e&&e.closest('.tab');if(t){S(t);if(go)e.scrollIntoView()}else if(go!==2)S(T[0])};
if(T.length){L.forEach(function(a){a.addEventListener('click',function(ev){ev.preventDefault();history.replaceState(null,'',a.hash);S(document.getElementById(a.hash.slice(1)).closest('.tab'))})});G(1);addEventListener('hashchange',function(){G(2)})}})();"""
JS = """document.querySelectorAll('[data-sh]').forEach(function(b){b.onclick=function(){
 var a=document.getElementById(b.dataset.sh),u=location.origin+location.pathname+'#'+b.dataset.sh,h=a.querySelector('h3'),t=h?h.textContent:a.querySelector('p').textContent;
 if(navigator.share){navigator.share({title:t,text:t,url:u}).catch(function(){});return}
 var done=function(){var o=b.textContent;b.textContent='Посилання скопійовано';setTimeout(function(){b.textContent=o},2500)};
 if(navigator.clipboard)navigator.clipboard.writeText(t+' '+u).then(done,function(){prompt('Скопіюйте посилання:',u)});else prompt('Скопіюйте посилання:',u)}});
document.querySelectorAll('[data-sh]').forEach(function(b){b.hidden=false});
/* a link to a text that has since moved to the older ones */
if(/^#[a-z]+-\\d+$/.test(location.hash)&&!document.getElementById(location.hash.slice(1)))location.replace('misto-arkhiv.html'+location.hash)"""


PICS = json.loads((ROOT / "scripts/story_pics.json").read_text(encoding="utf-8"))      # number of the story in rubrics.json «city» → its picture


def pic(kind, n):
    """The picture of a story with what it shows and whose it is (31.12, the owner: «тут хочу с картинками»). A story without one is a failed test."""
    p = PICS.get(str(n)) if kind == "city" else None
    return "" if not p else (f'<figure class="pic"><img src="{p["f"]}" alt="" width="720" height="480" loading="lazy" decoding="async"' + f' {quiz.frame(p["f"])}' +
                             f'><figcaption>{E(p["c"])} <a href="{E(p["u"])}" target="_blank" rel="noopener">{E(p["a"])}</a></figcaption></figure>')


def card(aid, x, img=""):
    ans = f"<details><summary>Показати відповідь</summary><p>{E(x['a'][:1].upper() + x['a'][1:])}</p></details>" if "a" in x else ""
    src = f'<a href="{E(urllib.parse.quote(x["s"], safe=":/()%"))}" target="_blank" rel="noopener">Джерело</a>' if x.get("s") else ""
    head = f"<h3>{E(x['t'])}</h3>" if x.get("t") else ""
    return (f'<article id="{aid}">{img}{head}<p>{E(x["b"])}</p>{quiz.hint(x["a"]) if "a" in x else ""}{ans}'
            f'<div class="row"><button type="button" data-sh="{aid}" hidden>Переслати</button>{src}</div></article>')


PARTS = [("istorii", "🏛 Херсон, який ми любимо", "Короткі історії про місто й край.", "city", "Історії"),
         ("slova", "📖 Слово тижня", "Гарні українські слова й вислови.", "word", "Слова"),
         ("dim", "🏠 Дім і гаманець", "Як не попастися шахраям, менше платити й полегшити собі побут.", "home", "Дім"),
         ("bezpeka", "🛟 Бережіть себе", "Прості поради про безпеку й здоров’я.", "safe", "Безпека"),
         ("zagadky", "🧩 Загадки", "Для дітей і дорослих. Спершу подумайте, потім відкрийте відповідь.", "riddle", "Загадки"),
         ("razom", "🎲 Разом, без екранів", "Ігри, для яких не потрібні ні світло, ні інтернет.", "family", "Ігри")]
FIRST = {"city": 12, "home": 10, "riddle": 12, "family": 8, "word": 0, "safe": 0}      # were on the page from the start (29.12.2026)
SHOW = 8


def out_by(today):
    """{kind: [numbers of the texts that are out by this day, the newest first]}; the last two years are enough, they hold every text."""
    import rubric
    last = {}
    for n in range(rubric.DAYS2):
        d = today - datetime.timedelta(days=n)
        it = rubric.item(d)
        if it:
            last.setdefault(it[:2], n)
    got = {k: [i for (kk, i), n in sorted(last.items(), key=lambda e: e[1]) if kk == k] for k in FIRST}
    site = {k: [i for i, x in enumerate(rubric.DATA[k]) if x.get("m") == "o"] for k in FIRST}      # only on the site, always out
    return {k: v + site[k] + [i for i in range(FIRST[k]) if i not in v] for k, v in got.items()}


def today_item(today):
    """(kind, number or None, text) for the top of the page: the holiday, the text of the day, or None."""
    import rubric
    g = rubric.greeting(today) if today >= rubric.START else None
    return ("greet", None, g) if g else rubric.item(today)


def day_words(d):
    import rubric
    return f"{d.day} {rubric.MONTHS[d.month - 1]}"


def today_block(today):
    it = today_item(today)
    if not it:
        return ""
    kind, i, x = it
    what = {p[3]: p[1] for p in PARTS}.get(kind, "")
    body = card("day-1", x, pic(kind, i))
    return f'<h2 id="sohodni">Сьогодні, {day_words(today)}</h2><p>{E(what) or "💛 Свято"}</p>\n{body}\n'


def day_line(today):
    """The line on the main page: one tap to today's text."""
    it = today_item(today)
    if not it:
        return ""
    kind, _, x = it
    t = {"riddle": "загадка: відгадаєте?", "greet": x.get("t"), "word": "слово тижня: " + x.get("t", "").lower()}.get(kind) or x["t"]
    return f'<a class="dayl" href="misto.html#sohodni" data-gc="city-day"><small>Цікаве сьогодні</small><b>{E(t[:1].upper() + t[1:])}</b></a>'


def stories(d, today):
    """Cards for «Історія дня»: (link, picture, title, text). Stories that are already out (nothing ahead of time) and the old photos of «Херсон, яким він був», taking turns"""
    out, city = out_by(today)["city"], d["city"]
    a = [(("misto.html" if n in out[:SHOW] else "misto-arkhiv.html") + f"#city-{n + 1}", PICS[str(n)]["f"], city[n]["t"], re.split(r"(?<=[.!?]) (?=[А-ЯІЇЄҐ«])", city[n]["b"])[0]) for n in reversed(out)]
    b = [(f"misto.html?foto={x['f']}#old-k", f"img/old/{x['f']}.jpg", x["t"], x["q"]) for x in json.loads((ROOT / "old-places.json").read_text(encoding="utf-8")) if f"img/old/{x['f']}.jpg" not in {e[1] for e in a}]
    step = max(1, len(b) // max(1, len(a)))
    return [c for i in range(max(len(a), -(-len(b) // step))) for c in a[i:i + 1] + b[i * step:(i + 1) * step]]


def today_card(d, today):
    """«Сьогодні» on the main page (01.01, the owner): the story, the tip and the recipe of the day in one low card, a new set every day by itself"""
    import kalendar
    import recipes
    all_ = stories(d, today)
    href, img, title, text = all_[today.toordinal() % len(all_)]
    y = next((f' style="object-position:50% {p["y"]}%"' for p in PICS.values() if p["f"] == img and "y" in p), "")
    ph = lambda src, st="": f'<img src="{src}" alt="" width="72" height="72" loading="lazy" decoding="async"{st}>'  # noqa: E731
    row = lambda u, gc, pic_, k, t, x: f'<a href="{u}" data-gc="{gc}">{pic_}<span><small>{E(k)}</small><b>{E(t)}</b>{f"<i>{E(x)}</i>" if x else ""}</span></a>'  # noqa: E731
    out = row(href, "story-day", ph(img, y), "Історія дня", title, text)
    try:
        r = recipes.of_day(today)
        out += row(f"retsepty.html#{r['id']}", "recipe-day", ph(f"img/food/s/{r['id']}.jpg"), "Рецепт дня", r["t"], r["sub"])
    except Exception as e:  # noqa: BLE001  one row less, the card stays
        print("today card: no recipe", repr(e)[:80])
    try:
        k, t = kalendar.tip_today(today)
        out += row("kalendar.html", "kalendar", f'<span class="tdd"><small>{kalendar.MON[today.month - 1][:3]}</small><b>{today.day}</b></span>', k, "", t)
    except Exception as e:  # noqa: BLE001
        print("today card: no tip", repr(e)[:80])
    try:
        out += quiz.day_row(today, img)
    except Exception as e:  # noqa: BLE001
        print("today card: no question", repr(e)[:80])
    return f'<div class="tdy"><h2>Сьогодні</h2>{out}</div>'


def archive(d, today):
    """All the older texts, light: no buttons."""
    out = out_by(today)
    rows = []
    for i, h, _, k, _ in PARTS:
        old = out[k][SHOW:]
        if old:
            rows.append(f'<h2 id="{i}">{h}</h2>\n' + "\n".join(
                f'<article id="{k}-{n + 1}">{pic(k, n)}' + (f"<h3>{E(d[k][n]['t'])}</h3>" if d[k][n].get("t") else "") + f"<p>{E(d[k][n]['b'])}</p>" + (quiz.hint(d[k][n]["a"]) if "a" in d[k][n] else "") +
                (f"<details><summary>Показати відповідь</summary><p>{E(d[k][n]['a'][:1].upper() + d[k][n]['a'][1:])}</p></details>" if "a" in d[k][n] else "") + "</article>" for n in old))
    desc = "Усі історії про Херсон, слова, поради, загадки й ігри, які вже виходили."
    return look.line(f"""<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google" content="notranslate">
<title>Історії та загадки Херсона, поради для дому | Світло Херсон</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{SITE}misto-arkhiv.html">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
{THEME}
<style>
{CSS}{CSS_P}{quiz.CSS}</style>
</head>
<body class="k-arkhiv full">
{look.top('misto')}
<header><div>
<h1>Історії та загадки Херсона</h1><p>{E(desc)}</p></div>{look.SKYLINE}</header>
<main>
<nav aria-label="Розділи"><a href="misto.html">Нові історії</a>{"".join(f'<a href="#{i}">{E(n)}</a>' for i, _, _, k, n in PARTS if out[k][SHOW:])}</nav>
{chr(10).join(rows)}
{look.ABOUT}
</main>
{look.live("arkhiv")}
{look.BAR}
<script>{look.BASE_JS}
document.querySelectorAll('.hint').forEach(function(b){{b.onclick=function(){{b.textContent=b.dataset.h;b.disabled=true}}}})</script>
</body>
</html>
""")


def page(d, links, today):
    out = out_by(today)
    parts = [p for p in PARTS if out[p[3]]]
    nav = "".join(f'<a class="box" href="#{i}"><span class="ico">{h.split(" ")[0]}</span><b>{E(n)}</b><small>{len(out[k])}</small></a>' for i, h, _, k, n in parts)
    tab = lambda i, h, n, c: f'<a class="box" href="#{i}"><span class="ico">{h.split(" ")[0]}</span><b>{E(n)}</b><small>{c}</small></a>'  # noqa: E731
    first, rest = nav.split("</a>", 1)
    nav = first + "</a>" + "".join(tab(i, h, n, c()) for i, h, _, n, _, c in cityhist.TABS) + rest      # right after the stories
    extra = "".join(f'<section class="tab ch"><h2 id="{i}">{h}</h2><p>{E(p)}</p>\n{f()}</section>\n' for i, h, p, _, f, _ in cityhist.TABS)
    more = lambda i, k: f'<p class="old"><a class="btn" href="misto-arkhiv.html#{i}">Показати старіші</a></p>\n' if len(out[k]) > SHOW else ""  # noqa: E731
    rnd = f'<p data-js hidden><button type="button" class="btn" id="rnd" data-n="{[n + 1 for n in out["city"]]}">Випадкова історія</button></p>\n'
    body = today_block(today) + look.intro("misto", quiz.block()) + f'\n<h2>Що почитати?</h2><p>Виберіть розділ.</p><nav class="tabs n{len(parts) + len(cityhist.TABS)}" aria-label="Розділи">{nav}</nav>\n' + "\n".join(f'<section class="tab"><h2 id="{i}">{h}</h2><p>{E(p)}</p>\n' + (TIPS if i == "dim" else rnd if i == "istorii" else "") +
                                          "\n".join(card(f"{k}-{n + 1}", d[k][n], pic(k, n)) for n in out[k][:SHOW]) + "\n" + more(i, k) + "</section>" for i, h, p, k, _ in parts) + "\n" + extra
    desc = "Історії Херсона, загадки для дітей і дорослих, ігри без світла та поради, як не попастися шахраям. Безкоштовно, без реклами."
    return look.line(f"""<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google" content="notranslate">
<title>Херсон: історії міста, загадки, поради | Світло Херсон</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{PAGE}">
<meta property="og:title" content="Херсон: історії міста, загадки й поради"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{PAGE}"><meta property="og:image" content="{SITE}og.png"><meta property="og:locale" content="uk_UA">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
{THEME}
<style>
{CSS}{CSS_M}{CSS_P}{quiz.CSS}{cityhist.CSS}</style>
</head>
<body class="k-misto full">
{look.top('misto')}
<header><div>
<h1>Наш Херсон</h1><p>Історії міста, загадки, ігри й поради для дому. Читайте разом із дітьми та батьками.</p></div>{look.SKYLINE}</header>
<main>
{body}
{look.old_kherson("misto", links['chat'])}
{look.nav("misto")}
<section class="end"><h2>Щодня — щось нове</h2><p>Підпишіться там, де вам зручно.</p>
<div class="btns"><a class="btn" href="{E(links['viber'])}">Viber</a><a class="btn" href="{E(links['channel'])}">Telegram</a><a class="btn" href="{E(links['facebook'])}">Facebook</a><a class="btn" href="{E(links['chat'])}">Чат сусідів</a></div>
<p>Знаєте цікаву історію про Херсон або помітили помилку? Напишіть у <a href="{E(links['chat'])}">чат сусідів</a>.</p>
<p>Сайт безкоштовний і без реклами. Якщо він вам корисний, його можна <a href="{JAR}">підтримати</a> 💛</p>
{look.ABOUT}</section>
</main>
{look.live("misto")}
{look.BAR}
<script>
{look.BASE_JS}
{look.OLD_JS}
{TABS}
{JS}
{quiz.JS}
{cityhist.JS}
</script>
</body>
</html>
""")


def build(today):
    here = pathlib.Path(__file__).parent
    d = json.loads((here / "rubrics.json").read_text(encoding="utf-8"))
    return page(d, json.loads((here / "links.json").read_text(encoding="utf-8")), today), archive(d, today)


def main(today=None):
    today = today or datetime.datetime.now(ZoneInfo("Europe/Kyiv")).date()
    new = dict(zip(("misto.html", "misto-arkhiv.html"), build(today)))
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    new["index.html"] = re.sub(r"<!--DAY-->.*?<!--/DAY-->", lambda m: f"<!--DAY-->{day_line(today)}<!--/DAY-->", index, count=1, flags=re.S)
    d = json.loads((pathlib.Path(__file__).parent / "rubrics.json").read_text(encoding="utf-8"))
    new["index.html"] = re.sub(r"<!--STORY-->.*?<!--/STORY-->", lambda m: f"<!--STORY-->{today_card(d, today).replace('<img src=', '<img data-src=')}<!--/STORY-->", new["index.html"], count=1, flags=re.S)
    new.update(extra_pages.build(CSS, THEME, SITE))
    for f, t in new.items():
        p = ROOT / f
        if not p.exists() or p.read_text(encoding="utf-8") != t:
            p.write_text(t, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None)
