#!/usr/bin/env python3
"""cherha/: a page for every підчерга (4-2.html …) and the list of all of them (index.html), for people who google «Херсон підчерга 4.2».
Made from data.json by save.sh, every ~15 minutes, and written only when the schedule changed. 1.01.2027, the owner said yes.

Plain words only: the hours of the file, the streets of the file, a button to the main page, which knows the announcements and accidents.
No «today», no date and no «is there light now»: the page may be read from a search engine's memory days later. No totals of hours without light."""
import datetime
import html
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import city_look as look  # noqa: E402
import city_pages  # noqa: E402
import misto  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "cherha"
BORN = "2027-01-01"
E = html.escape
# the file names them too, but a list for search engines is no place for them
SKIP = re.compile(r"військов|гараж№", re.I)

CSS = city_pages.CSS + look.CSS + """
.k-svitlo .lead{background:linear-gradient(135deg,#6b4500,#8a5a00)}
.dayl{display:grid;gap:8px;margin:14px 0;padding:0;list-style:none}@media(min-width:620px){.dayl{grid-template-columns:repeat(2,minmax(0,1fr))}}
.dayl li{display:flex;align-items:center;justify-content:center;gap:12px;min-height:60px;padding:8px 12px;border-radius:16px;font-size:20px;line-height:1.25}.dayl b{font-size:23px;white-space:nowrap}
.dayl .n{background:#23272f;color:#fff}.dayl .y{background:#ffe08a;color:#141519}
.st{list-style:none;margin:12px 0;padding:0;display:flex;flex-wrap:wrap;justify-content:center;gap:6px}
.st li{padding:7px 12px;border-radius:12px;background:var(--box);border:1px solid var(--line);line-height:1.35;font-size:17px;overflow-wrap:anywhere}
.subs{grid-template-columns:repeat(3,minmax(0,1fr))!important}.subs a{display:grid;place-items:center;min-height:56px;padding:4px;border-radius:14px;border:2px solid var(--line);background:var(--card);color:var(--ink);font-size:22px;font-weight:700;text-decoration:none}.subs a:last-child{grid-column:auto!important}.subs a[aria-current]{background:#8a5a00;border-color:#8a5a00;color:#fff}
.subs{display:grid;gap:8px;margin:12px 0}.go{display:flex;justify-content:center;margin:14px 0}.go .btn{min-height:58px;padding:8px 22px;font-size:20px;justify-content:center;text-align:center;line-height:1.25}
@media(max-width:699px){header h1{font-size:25px!important;margin-top:0!important}header p{font-size:17px!important}header .skl{zoom:.62;margin:6px -27px 0}header .skl :is(.say,.hsay){display:none!important}main{padding-top:4px!important}#nowq{margin-top:8px!important}.q6{margin-top:8px!important}main>h2:first-child::before{display:none!important}}
.q6{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:12px 0}@media(min-width:800px){.q6{grid-template-columns:repeat(3,minmax(0,1fr))}}
.s18 a,.subs a:not([aria-current]){background:var(--box)!important}.q6 a{display:flex;flex-direction:column;align-items:center;padding:7px 4px 8px;border-radius:18px;border:2px solid var(--line);background:var(--card);color:var(--ink);text-decoration:none;text-align:center;line-height:1.3}
.q6 h3{margin:0;font-size:21px}.q6 em{display:block;font-style:normal;font-weight:800;font-size:18px;min-height:1.3em;white-space:nowrap}@media(max-width:340px){.q6 em{font-size:17px}}.q6 b{font-size:18px;white-space:nowrap}
.q6 small{font-size:16px;line-height:1.2;white-space:nowrap}.q6 .on{background:#ffe08a;border-color:#ffe08a;color:#141519}.q6 .may{background:#ffb66b;border-color:#ffb66b;color:#2b1400}.q6 .off{background:#a3261c;border-color:#a3261c;color:#fff}
#nowq{text-align:center;font-size:19px;font-weight:700;margin:14px 0 0}#nowq:empty{display:none}.same{text-align:center;margin:0 0 14px;color:var(--mute)}
.dayl .cur{outline:4px solid #2d8fe0;outline-offset:2px}.dayl .n.cur.sure{background:#a3261c}.dayl li{flex-wrap:wrap;gap:0 12px}@media(max-width:619px){.dayl{grid-template-columns:minmax(0,1fr)}}.dayl .cur::before{content:"Зараз";font-weight:800}
.s18{display:grid;grid-template-columns:repeat(6,minmax(0,1fr))!important;gap:6px;margin:12px 0}.s18 a{display:grid;place-items:center;min-height:50px;border-radius:12px;border:2px solid var(--line);background:var(--card);color:var(--ink);font-size:19px;font-weight:700;text-decoration:none}
"""


def minutes(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def clock(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def parts(times):
    """The whole day in order: [(start, end, light?)], minutes."""
    off = []
    for a, b in times:
        a, b = minutes(a), minutes(b)
        if b <= a:
            b += 1440
        off += [(a, b)] if b <= 1440 else [(a, 1440), (0, b - 1440)]
    out, at = [], 0
    for a, b in sorted(off):
        if a > at:
            out.append((at, a, True))
        if b > at:
            out.append((max(a, at), b, False))
            at = b
    return out + ([(at, 1440, True)] if at < 1440 else [])


def span(a, b):
    return f"{clock(a)}–{clock(b)}"


def hours(times):
    return [span(a, b) for a, b, lit in parts(times) if not lit]


def street(s):
    """«Ковальова(Смоленський) 2» as people write it; the village is in the heading already"""
    s = re.sub(r"(?<=[^\s(])\(", " (", s)
    s = re.sub(r"\s+\)", ")", re.sub(r"\(\s+", "(", s)).strip()
    s = re.sub(r"([а-яіїєґ’'])([А-ЯІЇЄҐ][а-яіїєґ’'])", r"\1 \2", s)      # «ГетьманаСагайдачного», «КуликаІ»: like pretty() of the site
    s = re.sub(r"([а-яіїєґ’'])([А-ЯІЇЄҐ]{1,2})(?=[\s()/,]|$)", lambda m: m[1] + " " + " ".join(x + "." for x in m[2]), s)
    return re.sub(r"([а-яіїєґ’'])(\d+)( |\))", r"\1 \2\3", re.sub(r"([а-яіїєґ’'])(\d+) (?=\d)", r"\1 \2, буд. ", s))


ABC = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя"


def abc(s):
    return [ABC.find(x) if x in ABC else -1 if x.isdigit() else -2 for x in s.lower()]


def rooted(t):
    """The shared pieces are written for the root of the site; these pages stand one folder lower."""
    t = re.sub(r'(href|src)="(?!https?:|#|tel:|/|\.\./)(?:\./)?([^"]*)"', r'\1="../\2"', t)
    return t.replace("url(img/", "url(../img/")


def page(url, title, h1, desc, sub, body):
    links = json.loads((ROOT / "scripts/links.json").read_text(encoding="utf-8"))
    return f"""<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google" content="notranslate">
<title>{E(title)} | Світло Херсон</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{misto.SITE}og.png"><meta property="og:locale" content="uk_UA">
""" + rooted(f"""<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
{misto.THEME}
<style>
{CSS}</style>
</head>
<body class="k-svitlo">
{look.top()}
<header><div>
<h1>{E(h1)}</h1><p>{E(sub)}</p></div>{look.SKYLINE}</header>
<main>
{body}
<h2>Ще корисне</h2>
{look.nav()}
<section class="end"><p>Помітили помилку? Напишіть у <a href="{E(links['chat'])}">чат сусідів</a>.</p>
{look.ABOUT}</section>
</main>
{look.live("svitlo")}
{look.BAR}
<script>{look.BASE_JS}</script>
</body>
</html>
""")


def chooser(subs, cur=""):
    return '<nav class="subs" aria-label="Підчерги">' + "".join(
        f'<a href="cherha/{s.replace(".", "-")}.html"' + (' aria-current="page"' if s == cur else "") + f">{s}</a>" for s in subs) + "</nav>"


NOTE = ("<article><h3>Час може змінитися</h3><p>Буває, що світло вимикають в інший час: через аварію чи за оголошенням міської адміністрації. "
        "Що зараз, показує головна сторінка.</p></article>")


# the list of the six: who has no light by the schedule this minute. Red «немає» only as on the main page: when ХМВА announced it, or when ХМВА
# announces nothing at all these days; in the schedule's hours without an announcement it is «Світло поки є». A day with an accident has no colours.
# A number of the phone's clock, never written into the page itself: a search engine keeps the page for days
NOW_JS = """(function(){var A=document.querySelectorAll('.q6 a'),D=document.querySelectorAll('.dayl li'),L=document.getElementById('nowq'),acc=0,N=null;
function day(){try{return new Intl.DateTimeFormat('sv-SE',{timeZone:'Europe/Kyiv'}).format(new Date())}catch(e){return ''}}
/* all the announced windows of today for this number, or null when only the schedule speaks */
function ann(id){if(!N)return null;var d=day(),a=[];if(N.date===d)(N.posts||[]).forEach(function(p){if(!p.cancel)(p.items||[]).forEach(function(i){if(i.subs&&i.from&&i.to)a.push(i)})});
if(!a.length){var g=(Date.parse(d)-Date.parse(N.ann_d||''))/864e5;return g>=1&&g<=7?[]:null}
return a.filter(function(i){return i.subs.some(function(s){s=String(s);return s===id||s===id.charAt(0)||id.length===1&&s.charAt(0)===id})})}
/* «Немає в 1.3»: only some numbers of the черга are announced */
function part(q,n){var a=ann(q);if(!a)return '';var s=[1,2,3].map(function(k){return q+'.'+k}),o=s.filter(function(x){return say(x,0,n)===2});return o.length&&o.length<3?'Немає в '+o.join(', '):''}
/* 2 no light, 1 may go off, 0 light */
function say(id,sch,n){var a=ann(id);if(!a)return sch?2:0;return a.some(function(i){var f=M(i.from),t=M(i.to);if(t<=f)t+=1440;return n>=f&&n<t})?2:sch?1:0}
function now(){var h=new Date().getHours(),m=new Date().getMinutes();try{var p=new Intl.DateTimeFormat('en-GB',{timeZone:'Europe/Kyiv',hour:'2-digit',minute:'2-digit',hourCycle:'h23'}).formatToParts(new Date());p.forEach(function(x){if(x.type==='hour')h=+x.value;if(x.type==='minute')m=+x.value})}catch(e){}return h*60+m}
function M(t){var a=t.split(':');return a[0]*60+ +a[1]}
function inn(t,n){var p=t.split('–');return n>=M(p[0])&&n<M(p[1])}
function draw(){var n=now();[].forEach.call(D,function(e){var c=!acc&&inn(e.dataset.t,n);e.classList.toggle('cur',c);e.classList.toggle('sure',c&&say(D[0].parentNode.dataset.s,1,n)===2)});if(L)L.textContent=acc?'⚡ Аварія в місті: графік зараз може не діяти':!A.length?'':'Зараз '+('0'+Math.floor(n/60)).slice(-2)+':'+('0'+n%60).slice(-2)+(N&&ann('0')?'. За оголошеннями:':'. За графіком:');
[].forEach.call(A,function(a){var off=!!a.dataset.t&&a.dataset.t.split(',').some(function(x){return inn(x,n)});var s=say(a.dataset.q,off,n);a.className=acc?'':['on','may','off'][s];a.querySelector('em').textContent=acc?'':['Світло є','Світло поки є',part(a.dataset.q,n)||'Світла немає'][s]})}
draw();setInterval(draw,30000);try{fetch('../reports.json?t='+Date.now(),{cache:'no-store'}).then(function(r){return r.json()}).then(function(r){var a=r.acc;acc=a&&a.why&&Date.now()<Date.parse(a.until||0)?1:0;draw()}).catch(function(){});fetch('../news.json?t='+Date.now(),{cache:'no-store'}).then(function(r){return r.json()}).then(function(r){N=r;draw()}).catch(function(){})}catch(e){}})()"""


def build(data):
    """{file name: text}"""
    out, subs = {}, [(s["id"], q["times"], s["blocks"]) for q in data["queues"] for s in q["subs"]]
    ids = [s for s, _, _ in subs]
    for sid, times, blocks in subs:
        areas = [b["d"] for b in blocks if b["items"]]
        hrs = hours(times)
        places = [re.sub(r"^с\. ", "", a) for a in areas]
        if any(not a.startswith("с. ") for a in areas) and "Херсон" not in places:
            places.insert(0, "Херсон")      # «Центр, Забалка» are parts of Kherson, «с. Чорнобаївка» is not
        where, town = ", ".join(places), places[0] if places else "Херсон"
        day = "".join(f'<li class="{"y" if lit else "n"}" data-t="{span(a, b)}"><b>{span(a, b)}</b> {"має бути світло" if lit else "без світла"}</li>' for a, b, lit in parts(times))
        lists = ""
        for b in blocks:
            village = re.sub(r"^с\. ", "", b["d"]) + ": "
            items = sorted((street(i.removeprefix(village)) for i in b["items"] if not SKIP.search(i)), key=abc)
            if items:
                lists += f"<h2>{E(b['d']) if b['d'] != 'Херсон' else 'Вулиці й будинки'}</h2>\n<ul class=\"st\">" + "".join(f"<li>{E(i)}</li>" for i in items) + "</ul>\n"
        out[sid.replace(".", "-") + ".html"] = page(
            f"{misto.SITE}cherha/{sid.replace('.', '-')}.html",
            f"Підчерга {sid} {town}: графік відключень світла, вулиці", f"Підчерга {sid}",
            f"Графік відключень світла, черга {sid[0]}, підчерга {sid}. {where}. {'Без світла ' + ', '.join(hrs) if hrs else 'Відключень немає'}. Список вулиць і будинків."[:170],
            f"Графік відключень світла. {where}",
            f"""<h2>Коли немає світла за графіком</h2><p>Однаково щодня</p>
<p id="nowq" aria-live="polite"></p>
<ul class="dayl" data-s="{sid}">{day}</ul>
<p class="go"><a class="btn" href="./?q={sid}">Що зараз у підчерзі {sid}?</a></p>
{NOTE}
{lists}<article><h3>Немає вашої вулиці?</h3><p>Напишіть адресу на головній, і сайт покаже вашу підчергу.</p><p class="go"><a class="btn" href="./">Знайти за адресою</a></p></article>
<h2>Інші підчерги</h2>
{chooser(ids, sid)}
<script>{NOW_JS}</script>""")
    cards = "".join(f'<a href="./?q={q["q"]}" data-q="{q["q"]}" data-t="{",".join(hours(q["times"]))}"><h3>Черга {q["q"]}</h3><em></em><small>Без світла:</small>'
                    + "".join(f"<b>{x}</b>" for x in hours(q["times"])) + "</a>\n" for q in data["queues"])
    # by rows: 1.1 2.1 … 6.1 under the houses of the main page; the order in the code stays 1.1, 1.2 …
    grid = "".join(f'<a href="cherha/{s.replace(".", "-")}.html" style="grid-column:{s[0]};grid-row:{s[2]}">{s}</a>' for s in ids)
    out["index.html"] = page(
        f"{misto.SITE}cherha/", "Черги відключень світла в Херсоні: години всіх підчерг", "Черги відключень світла",
        "Графік відключень світла в Херсоні за чергами: години для кожної черги й підчерги, список вулиць і будинків. Не знаєте свою підчергу? Знайдіть за адресою.",
        "Години для кожної черги в Херсоні",
        f"""<p id="nowq" aria-live="polite"></p>
<div class="q6">
{cards}</div>
<p class="same">Години однакові щодня</p>
<article><h3>Не знаєте свою чергу?</h3><p>Напишіть вулицю й будинок.</p><p class="go"><a class="btn" href="./">Знайти за адресою</a></p></article>
<h2>Вулиці</h2><p>Натисніть свій номер</p>
<div class="s18" role="navigation" aria-label="Підчерги">{grid}</div>
{NOTE}
<script>{NOW_JS}</script>""")
    return out


def urls(data=None):
    """For the sitemap: [(path, last change)]"""
    data = data or json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    try:
        mod = max(BORN, datetime.datetime.strptime(data["updated"][:10], "%d.%m.%Y").date().isoformat())
    except (KeyError, ValueError):
        mod = BORN
    return [("cherha/", mod)] + [(f"cherha/{s['id'].replace('.', '-')}.html", mod) for q in data["queues"] for s in q["subs"]]


def main():
    new = build(json.loads((ROOT / "data.json").read_text(encoding="utf-8")))
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob("*.html"):
        if f.name not in new:
            f.unlink()      # a підчерга that is not in the schedule any more
    for name, t in new.items():
        f = OUT / name
        if not f.exists() or f.read_text(encoding="utf-8") != t:
            f.write_text(t, encoding="utf-8", newline="\n")
            print("cherha:", name)


if __name__ == "__main__":
    main()
