#!/usr/bin/env python3
"""voda.html, transport.html, robota.html, telefony.html, vyplaty.html, oholoshennia.html, retsepty.html, taryfy.html, teplo.html, haz.html, svitlo.html, lift.html — a page of its own for each city question people type into Google.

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
import city_look as look  # noqa: E402
import cold  # noqa: E402
import devices  # noqa: E402
import homehelp  # noqa: E402
import misto  # noqa: E402
import seo_day  # noqa: E402
import mova  # noqa: E402
import play  # noqa: E402
import phonefix  # noqa: E402
import recipes  # noqa: E402
import tariffs  # noqa: E402
import whathappened  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
KYIV = ZoneInfo("Europe/Kyiv")
E = html.escape
PAGES = look.PAGES
RK = "https://t.me/rekruterkherson"

CSS = misto.CSS + """
.lead b.big{display:block;font-size:24px;line-height:1.25;margin-bottom:6px}
.when{color:var(--mute);font-size:17px;margin-top:8px!important}
.tl{border-top:1px solid var(--line);text-decoration:none;color:inherit;white-space:normal!important}article>.tl:first-child{border-top:0}
.tl b,.tl small{display:block;line-height:1.3}.tl small{font-size:16px;color:var(--mute)}.tl strong{color:var(--link);white-space:nowrap}
.old{background:#ffd21f;color:#141519;border-radius:14px;padding:12px 16px;margin:12px 0}
"""
CSS_OF = {
    "voda": homehelp.CSS + """.btl{display:flex;flex-wrap:wrap;justify-content:center;align-items:flex-end;gap:5px;min-height:62px;margin:12px 0 4px}.btl svg{width:30px;height:58px}.btl .t{align-self:center;font-weight:700}
.stp{display:grid;grid-template-columns:54px 64px 54px;justify-content:center;align-items:center;gap:6px 14px;margin-top:12px;font-weight:600}.stp>span{grid-column:1/-1}.stp button{min-height:52px;border-radius:14px;border:2px solid var(--line);background:var(--bg);color:var(--link);font:inherit;font-size:28px;font-weight:700;line-height:1;cursor:pointer}.stp output{font-size:26px;font-weight:700}
.sum{font-size:21px;margin-top:10px!important}.sum b{font-size:30px;color:var(--link)}""",
    "transport": """.st2{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin:12px 0}.st2>div{padding:12px 6px;border-radius:14px;background:#ffffff24;line-height:1.25}.st2 b{display:block;font-size:36px;line-height:1.1}
.rs{display:flex;flex-wrap:wrap;justify-content:center;gap:10px;margin:10px 0 4px}.rs .r{width:calc(25% - 7.5px)}@media(min-width:620px){.rs .r{width:calc(12.5% - 8.8px)}}
.r{height:52px;padding:0;border:0;border-radius:13px;background:#2a76bd;color:#fff;font:inherit;font-size:24px;font-weight:700;cursor:pointer}.r.t{background:#1f8a5e}
.r[aria-pressed=true]{outline:4px solid #ffd21f;outline-offset:2px}.r.off{filter:grayscale(.85);opacity:.65}.warn{padding:8px 12px;border-radius:12px;border:2px solid #d9822b;margin:8px 0!important}
#mine{padding:12px 14px;border-radius:14px;border:2px solid var(--line);background:var(--card);margin:14px 0}#mine b{font-size:21px}#mine button{display:block;margin:6px auto 0;min-height:44px;background:none;border:0;color:var(--link);font:inherit;font-size:17px;text-decoration:underline;cursor:pointer}article h3{margin-top:16px}""",
    "robota": """.job{display:block;padding:14px;color:inherit;text-decoration:none}.job .top{display:flex;flex-direction:column;align-items:center;gap:8px}.big .job .ico{width:32px;height:32px;font-size:18px}.job b{overflow-wrap:anywhere;display:block;font-size:19px;line-height:1.3;text-wrap:balance}.job small{display:block;font-size:16px;line-height:1.3;color:var(--mute);margin-top:3px}article.j{padding:0}
.pay{display:flex;flex-direction:column;align-items:center;gap:2px;margin-top:12px;font-size:16px;color:var(--mute)}.pay>span{white-space:nowrap}.pay strong{font-size:23px;color:var(--ink);line-height:1.2}.bar{display:block;height:10px;margin-top:6px;border-radius:9px;background:var(--bg);overflow:hidden}.bar i{display:block;height:100%;border-radius:9px;background:linear-gradient(90deg,var(--c),var(--c2))}
.job em{display:flex;align-items:center;justify-content:center;min-height:44px;margin-top:12px;border:2px solid var(--line);border-radius:12px;background:var(--bg);font-style:normal;font-weight:700;color:var(--link);font-size:18px}.st3{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:8px;margin-top:10px}.st3>div{padding:10px 4px;border-radius:14px;background:#ffffff24;font-size:16px;line-height:1.25}.st3 b{display:block;font-size:24px}
.more{width:100%;min-height:54px}""",
    "telefony": """.sos{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:14px 0}.sos a{display:flex;flex-direction:column;align-items:center;gap:6px;padding:14px 8px;border-radius:18px;color:#fff;text-decoration:none;text-align:center;line-height:1.2;font-size:17px;white-space:normal!important}.sos .e{font-size:32px;line-height:1}.big .sos a{gap:0 6px;padding:12px 8px}.big .sos .e{font-size:26px}.sos .dim{opacity:.35}.sos a>span{text-wrap:balance}.sos b{display:block;font-size:30px;line-height:1}.sos small{font-size:15px;opacity:.95}
.s112{background:linear-gradient(135deg,#2c4fb8,#5c80e8)}.s101{background:linear-gradient(135deg,#a83a1c,#cf5a2c)}.s102{background:linear-gradient(135deg,#1d4f8f,#2f78c4)}.s103{background:linear-gradient(135deg,#a82f4c,#cc4c69)}.s1549{background:linear-gradient(135deg,#8a5a00,#a87410)}.s104{background:linear-gradient(135deg,#0d6d76,#1a8d95)}@media(min-width:620px){.sos{grid-template-columns:repeat(3,1fr)}}""" + whathappened.CSS,
    "vyplaty": """.chg .box{justify-content:space-between}.chg .box span,.chg .box small{text-wrap:balance}.chg .box b{font-size:24px;color:var(--link);white-space:nowrap}.chl ul{list-style:none;margin:6px 0 14px!important;padding:0}.chl ul+h3{margin-top:22px}.chl li{padding:3px 0;text-wrap:balance}""", "oholoshennia": """.note{position:relative;margin:22px 0 14px;padding-top:24px}.note::before{content:"";position:absolute;top:-9px;left:50%;width:20px;height:20px;margin-left:-10px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#fff 0 3px,var(--c2) 4px);box-shadow:0 3px 4px #0005}.stepn{counter-reset:n}.stepn .box::before{counter-increment:n;content:counter(n);display:grid;place-items:center;width:42px;height:42px;border-radius:50%;background:linear-gradient(135deg,var(--c2),var(--c));color:#fff;font-weight:700;font-size:21px}.stepn .box{font-size:16px;padding:12px 6px}""",
    "retsepty": recipes.CSS,
    "taryfy": tariffs.CSS + devices.CSS,
    "teplo": homehelp.CSS,
    "haz": homehelp.CSS,
    "svitlo": homehelp.CSS,
    "lift": homehelp.CSS,
}
JS_OF = {
    "voda": homehelp.JS + """(function(){var p=2,d=3,B='<svg viewBox="0 0 30 58"><path d="M11 9h8v5c5 2 8 5 8 10v28a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V24c0-5 3-8 8-10z" fill="#4aa3e8" fill-opacity=".55" stroke="#4aa3e8" stroke-width="2"/><path d="M4 28h22v23a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4z" fill="#2d8fe0"/><rect x="9" y="3" width="12" height="6" rx="2" fill="#1f6fb8"/></svg>',$=function(i){return document.getElementById(i)},w=function(n,a,b,c){var x=n%100,y=n%10;return x>10&&x<20?c:y==1?a:y>1&&y<5?b:c};
function r(){var l=p*d*3,n=Math.ceil(l/6);$('wp').textContent=p;$('wd').textContent=d;$('wl').textContent=l+' '+w(l,'літр','літри','літрів');$('wn').textContent=n+' '+w(n,'бутель','бутлі','бутлів')+' по 6 літрів';$('wb').innerHTML=B.repeat(Math.min(n,14))+(n>14?'<span class="t">і ще '+(n-14)+'</span>':'')}
$('calc').addEventListener('click',function(e){var b=e.target.closest('button');if(!b)return;var k=+b.dataset.n;if(b.dataset.k=='p')p=Math.max(1,Math.min(8,p+k));else d=Math.max(1,Math.min(7,d+k));r()});r()})();""",
    "transport": """(function(){var K='gpv-route',m=document.getElementById('mine'),D=m.dataset,bs=[].slice.call(document.querySelectorAll('.r')),F=function(){return D.back&&bs.some(function(b){return b.dataset.r==v&&b.classList.contains('off')})},nm=function(v){return(v[0]=='t'?'Тролейбус':'Автобус')+' №'+v.slice(1)},v='';
try{v=localStorage.getItem(K)||''}catch(e){}if(!/^[bt]\\d{1,3}[а-яіa-z]?$/i.test(v))v='';
function r(p){var on=bs.some(function(b){var t=b.dataset.r==v;b.setAttribute('aria-pressed',t);return t})||bs.some(function(b){return b.dataset.r==v}),h=document.createElement('b'),s=document.createElement('div');bs.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.r==v)});m.textContent='';
if(!v){h.textContent='Натисніть свій маршрут';s.textContent='Запам’ятаємо його й покажемо відповідь одразу.'}else{h.textContent='⭐ '+nm(v)+': '+(!on?'немає у списку':v[0]=='t'&&D.stop?'рух призупинено':F()?'ще не повідомляли, що їздить':'є у списку');
s.textContent=!on?'У повідомленні ХМВА за '+D.day+' його немає.':v[0]=='t'&&D.stop?'Повідомлення ХМВА о '+D.stop+'. Їдьте автобусом.':F()?'Повідомлення ХМВА о '+D.back+'.':'За повідомленням ХМВА на '+D.day+'.'}
m.append(h,s);if(v){var c=document.createElement('button');c.type='button';c.textContent='Забути маршрут';c.onclick=function(){v='';try{localStorage.removeItem(K)}catch(e){}r()};m.append(c)}
if(p){m.classList.remove('pop');void m.offsetWidth;m.classList.add('pop')}}
bs.forEach(function(b){b.onclick=function(){v=b.dataset.r;try{localStorage.setItem(K,v)}catch(e){}r(1)}});r()})();""",
    "robota": """(function(){var N=8,c='',s='d',all=0,L=document.getElementById('jobs'),A=[].slice.call(L.children),M=document.getElementById('more'),q=function(x){return[].slice.call(document.querySelectorAll(x))};
function r(){var n=0,X=A.slice().sort(function(a,b){return s=='p'?b.dataset.p-a.dataset.p||a.dataset.i-b.dataset.i:a.dataset.i-b.dataset.i});X.forEach(function(e){L.append(e);var ok=!c||e.dataset.c==c;e.hidden=!ok||(!all&&n>=N);if(ok)n++});M.hidden=all||n<=N;M.textContent='Показати ще '+(n-N);
q('[data-f]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.f==c)});q('[data-s]').forEach(function(b){b.setAttribute('aria-pressed',b.dataset.s==s)})}
q('[data-f]').forEach(function(b){b.onclick=function(){c=b.dataset.f;all=0;r()}});q('[data-s]').forEach(function(b){b.onclick=function(){s=b.dataset.s;all=0;r()}});M.onclick=function(){all=1;r()};var h=function(){var m=/^#k-(\\w+)$/.exec(location.hash),b=m&&document.querySelector('[data-f="'+m[1]+'"]');if(b){b.click();b.scrollIntoView({block:'center'})}};addEventListener('hashchange',h);r();h()})();""",
    "vyplaty": """(function(){var B=[].slice.call(document.querySelectorAll('[data-w]')),C=[].slice.call(document.querySelectorAll('.fold[data-for]')),G=[].slice.call(document.querySelectorAll('.gr0'));
function r(w){B.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.w==w)});C.forEach(function(e){e.hidden=!!w&&(' '+e.dataset.for+' ').indexOf(' '+w+' ')<0});G.forEach(function(g){g.hidden=!g.querySelector('.fold:not([hidden])')})}
B.forEach(function(b){b.onclick=function(){r(b.getAttribute('aria-pressed')=='true'?'':b.dataset.w)}});var h=function(){var m=/^#w-(\\w+)$/.exec(location.hash),b=m&&document.querySelector('[data-w="'+m[1]+'"]');r(b?m[1]:'');if(b)b.scrollIntoView({block:'center'})};addEventListener('hashchange',h);h()})();""",
    "telefony": """(function(){var f=document.getElementById('find'),D=[].slice.call(document.querySelectorAll('.fold')),n=document.getElementById('none'),z=function(t){return t.toLowerCase().replace(/[’'ʼ]/g,'').replace(/ё/g,'е')},
S={'газ':'104','полиц':'поліц','скорая':'швидка','пожар':'пожеж','больниц':'лікарн','врач':'лікар','свет':'обленерго','світло':'обленерго','вода':'водоканал','отоплен':'тепло','опален':'тепло','лифт':'ліфт','почта':'пошт','банк':'банки','интернет':'інтернет','поезд':'поїзд','пенси':'пенсі','субсиди':'субсиді','такси':'таксі','налог':'податк','паспорт':'паспорт'};
f.oninput=function(){var q=z(f.value.trim()),d=q.replace(/\\D/g,''),k=q.length>2?Object.keys(S).filter(function(x){return x.indexOf(q)==0||q.indexOf(x)==0}).map(function(x){return S[x]}):[],any=0,
H=function(t,a){return t.indexOf(q)>=0||(d.length>2&&a.getAttribute('href').replace(/\\D/g,'').indexOf(d)>=0)||k.some(function(x){return t.indexOf(x)>=0})},E=[].slice.call(document.querySelectorAll('.sos a')),
e=E.filter(function(a){return q&&H(z(a.textContent),a)});E.forEach(function(a){a.classList.toggle('dim',!!e.length&&e.indexOf(a)<0)});any=e.length;
D.forEach(function(s){var h=z(s.querySelector('summary').textContent),A=[].slice.call(s.querySelectorAll('.tl')),y=A.filter(function(a){return!q||H(z(a.textContent),a)});
if(!y.length&&(h.indexOf(q)>=0||k.some(function(x){return h.indexOf(x)>=0})))y=A;A.forEach(function(a){a.hidden=y.indexOf(a)<0});s.hidden=!y.length;s.open=!!q&&!!y.length;any+=y.length});n.hidden=!!any};
if(f.value)f.oninput()})();""" + whathappened.JS,
    "oholoshennia": """(function(){var B=[].slice.call(document.querySelectorAll('[data-k]')),G=[].slice.call(document.querySelectorAll('[data-g]')),k='';B.forEach(function(b){b.onclick=function(){k=k==b.dataset.k?'':b.dataset.k;B.forEach(function(x){x.setAttribute('aria-pressed',x.dataset.k==k)});G.forEach(function(g){g.hidden=!!k&&g.dataset.g!=k})}});var X=[].slice.call(document.querySelectorAll('[data-x]')),S=[].slice.call(document.querySelectorAll('.smp')),sh=function(k){X.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.x==k)});S.forEach(function(e){e.hidden=e.dataset.s!=k;e.classList.toggle('pop',!e.hidden)})};X.forEach(function(b){b.onclick=function(){sh(b.dataset.x)}});if(X.length)sh(X[0].dataset.x)})();""",
    "retsepty": recipes.JS,
    "taryfy": tariffs.js() + devices.js(tariffs.price()),
    "teplo": homehelp.JS,
    "haz": homehelp.JS,
    "svitlo": homehelp.JS,
    "lift": homehelp.JS,
}
# the only script: a page opened from memory says so, and a page left open is loaded again when the person comes back to it
JS = """(function(){var d=document.body.dataset.day,t=Date.now(),k=function(){return new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Kyiv'}).format(new Date())};
try{if(d&&d<k())document.getElementById('old').hidden=false}catch(e){}
document.addEventListener('visibilitychange',function(){if(!document.hidden&&Date.now()-t>6e5&&navigator.onLine)location.reload()})})();"""


def day(iso):
    return seo_day.day_words(datetime.date.fromisoformat(iso))


def tel(name, note, num, shown):
    return f'<a class="tl" href="tel:{E(num)}">{look.CALL}<span><b>{E(name)}</b><small>{E(note).replace('ID-', 'ID‑')}</small><strong>{E(shown)}</strong></span></a>'


def tiles(xs, cls="g2"):
    return f'<div class="{cls}">' + "".join(f'<div class="box"><span class="ico">{i}</span><span><b>{E(b)}</b>{" " if t else ""}<small>{E(t)}</small></span></div>' for i, b, t in xs) + "</div>"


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
                  ("Швидка", "екстрена", "103", "103"), ("Запах газу", "екстрена", "104", "104"),
                  ("Немає світла", "лінія «Струм»", "1549", "1549")]      # six, so that every row is full (01.01)
    out["power"] = [("Херсонобленерго", "аварія, немає світла не за графіком", "+380552480620", "(0552) 48-06-20"),
                    ("Херсонобленерго", "другий номер", "+380552480606", "(0552) 48-06-06")]
    out["power"] = [(a, b, *(phonefix.fix(x, True) for x in c)) for a, b, *c in out["power"]]
    return out


def rows(xs, *names):
    """The phones, or only those whose name begins with one of the given names."""
    return "".join(tel(*x) for x in xs if not names or x[0].startswith(names))


def post_text(p, n=600):
    import bot
    import news
    t = re.sub(r"\s+", " ", re.sub(r"#[^\W\d]\w*", " ", bot.city_text(p, n + 200)))
    t = re.sub(r"^[^\w«\"(]+", "", re.sub(r"^\W*UPD\s*:\s*", "", t, flags=re.I)).strip()
    t = re.sub(r"^До уваги,? (?:херсонців|пасажирів|мешканців)[^.!]{0,20}[!.]\s*|\s*(?:Стежте|Слід\w+) за (?:нашими )?(?:оновленнями|новинами)\.?$|\s*(?:Стежте|Слід\w+)(?: за[^.!?…]{0,20})?…$", "", t.strip(), flags=re.I)      # words that say nothing
    return news.cut(t, n), bool(news.DANGER.search(p.get("text") or ""))


def latest(nj, kind):
    ps = sorted((p for p in nj.get("city") or [] if p.get("kind") == kind and p.get("d")), key=lambda p: (p["d"], p.get("at") or ""))
    return ps[-1] if ps else None


def post_card(p, head):
    t, war = post_text(p)
    link = "" if war else f' · <a href="{E(p.get("url") or "")}" target="_blank" rel="noopener">у Telegram</a>'
    return f'<article class="lead bad"><span class="ico">⚠️</span><b class="big">{E(head)}</b><p>{E(t)}</p><p class="when">ХМВА, {day(p["d"])} {mova.ob("о " + E(p.get("at") or ""))}{link}</p></article>'


def voda(nj, today, ph):
    p = latest(nj, "water")
    if p:
        top = post_card(p, "Новина про воду")
    elif nj.get("date") == today:
        top = (f'<article class="lead"><span class="ico">💧</span><b class="big">Повідомлень про перебої немає</b><p>Станом на {day(today)} ХМВА не повідомляла про перебої з водою в Херсоні. '
               "Якщо води немає саме у вас, телефонуйте у водоканал.</p></article>")
    else:
        top = '<article class="lead"><b class="big">Немає води?</b><p>Телефонуйте у водоканал: там знають, що сталося і коли дадуть воду.</p></article>'
    heat = latest(nj, "heat")
    return top + homehelp.toc(("#shcho", "Що робити"), ("#nomery", "Телефони"), ("#pokaznyky", "Показники"), ("#zapas", "Скільки запасти"), ("#hra", "Тече труба"), ("taryfy.html", "Ціна")) + f"""
{homehelp.water(ph)}
<h2 id="nomery">Телефони водоканалу</h2><p>Натисніть на номер, і телефон сам його набере.</p>
<article>{rows(ph["city"], "Водоканал")}{"".join(tel(n, "показники й рахунки, щодня 8:00–17:00", t, v) for n, _, t, v in ph["pg1"] if n.startswith("Водоканал"))}</article>
{play.block("voda")}<h2 id="zapas">Скільки води запасти?</h2><p>3 літри питної води на людину на день.</p>
<article><div id="calc" data-js hidden><div class="stp"><span>Людей</span><button type="button" data-k="p" data-n="-1" aria-label="Менше людей">−</button><output id="wp">2</output><button type="button" data-k="p" data-n="1" aria-label="Більше людей">+</button></div>
<div class="stp"><span>Днів</span><button type="button" data-k="d" data-n="-1" aria-label="Менше днів">−</button><output id="wd">3</output><button type="button" data-k="d" data-n="1" aria-label="Більше днів">+</button></div>
<p class="sum" aria-live="polite">Потрібно <b id="wl">18 літрів</b><br><span id="wn">3 бутлі по 6 літрів</span></p><div class="btl" id="wb" aria-hidden="true"></div></div>
<noscript><p>На двох людей на три дні: 18 літрів, це 3 бутлі по 6 літрів.</p></noscript></article>
<h2 id="nema">Коли води немає</h2><p>Чотири прості речі.</p>
{tiles([("🚰", "Закрийте крани", "щоб не залити сусідів, коли воду дадуть"), ("🔌", "Вимкніть бойлер", "і пральну машину"), ("🟤", "Злийте першу воду", "вона буває каламутна"), ("♨️", "Кип’ятіть", "воду для пиття і їжі")], "g2 w4")}
<h2 id="pokaznyky">Показники лічильника</h2><p>Передавайте щомісяця, навіть якщо водою тимчасово не користуєтеся.</p>
<div class="g2 w4"><a class="box" href="https://water.kherson.ua/new_cabinet/" target="_blank" rel="noopener"><span class="ico">💻</span><b>Кабінет</b><small>на сайті водоканалу</small></a>
<a class="box" href="https://t.me/GKH_IN_UA_BOT" target="_blank" rel="noopener"><span class="ico">✈️</span><b>Бот</b><small>у Telegram</small></a>
<a class="box" href="tel:+380956400907"><span class="ico">📞</span><b>Телефон</b><small>подзвонити</small></a>
<a class="box" href="viber://chat?number=%2B380956400907"><span class="ico">💬</span><b>Viber</b><small>той самий номер</small></a></div>
""" + homehelp.sources(homehelp.WATER_SRC) + (("<h2>Опалення</h2><p>Остання офіційна новина.</p>" + post_card(heat, "Новина про тепло")) if heat else "")


def trol_stop(nj, today):
    """The time of today's last word about the trolleybuses, if it says that they stand; "" if they go or nothing was said."""
    ps = [p for p in nj.get("city") or [] if p.get("kind") == "transport" and p.get("d") == today and re.search(r"тролейбус|електротранспорт|🚎", p.get("text") or "", re.I)]
    if not ps:
        return ""
    p = max(reversed(ps), key=lambda p: p.get("at") or "")      # one minute: the last in the list is the newest (news.city_order)
    t = nj.get("transport") or {}
    if t.get("d") == today and (t.get("at") or "") > (p.get("at") or ""):
        return ""
    x = p["text"].lower()
    return (p.get("at") or "") if re.search(r"призупин|зупинен|не курсу", x) and not re.search(r"відновлено|відновив|відновили|частково|(?<!не )курсують", x) else ""


def trol_back(nj, today):
    """(time, routes) when today's last word about the trolleybuses says that only some routes go again; else ("", [])."""
    ps = [p for p in nj.get("city") or [] if p.get("kind") == "transport" and p.get("d") == today and re.search(r"тролейбус|електротранспорт|🚎", p.get("text") or "", re.I)]
    p, t = max(reversed(ps), key=lambda p: p.get("at") or "", default=None), nj.get("transport") or {}
    if not p or (t.get("d") == today and (t.get("at") or "") > (p.get("at") or "")) or not re.search(r"відновлено|відновив|відновили", p["text"], re.I):
        return "", []
    said = set(re.findall(r"\d{1,3}", re.sub(r"\d{1,2}:\d{2}|\d+\s*(?:одиниц|тролейбус|машин|вагон)\w*", " ", p["text"], flags=re.I)))      # «4 одиниці» is not route 4
    on = [x for x in t.get("trol") or [] if x in said]
    return (p.get("at") or "", on) if 0 < len(on) < len(t.get("trol") or []) else ("", [])


def transport(nj, today, ph):
    t, ups = nj.get("transport") or {}, [p for p in nj.get("city") or [] if p.get("kind") == "transport" and p.get("d") == today]
    ups = sorted((p for p in ups if t.get("d") != today or (p.get("at") or "") > (t.get("at") or "")), key=lambda p: p.get("at") or "")
    out = ""
    if ups:
        out += post_card(ups[-1], "Зміни в русі сьогодні" if len(ups) == 1 else "Остання зміна в русі")
    if t.get("d") and (t.get("bus") or t.get("trol")):
        now_ = t["d"] == today
        stop = trol_stop(nj, today) if now_ else ""
        back, on = trol_back(nj, today) if now_ else ("", [])
        no = lambda k, x: k == "t" and (stop or back and x not in on)  # noqa: E731
        nums = lambda xs, k: '<div class="rs">' + "".join(f'<button type="button" class="r {k}{" off" if no(k, x) else ""}" data-r="{k}{E(x)}" aria-label="{"Тролейбус" if k == "t" else "Автобус"} {E(x)}">{E(x)}</button>' for x in xs) + "</div>"  # noqa: E731
        head = f"Маршрути на {day(t['d'])}" if now_ else f"Маршрути за {day(t['d'])}"
        st = "".join(f"<div><b>{t[n]}</b>{w}</div>" for n, w in (("nb", mova.plural(t.get("nb") or 0, "автобус", "автобуси", "автобусів")), ("nt", mova.plural(t.get("nt") or 0, "тролейбус", "тролейбуси", "тролейбусів"))) if t.get(n))
        out += f'<article class="lead"><b class="big">{head}</b>' + ("" if now_ else "<p>Сьогоднішні з’являться тут, щойно їх оголосить ХМВА, зазвичай близько 8:30.</p>")
        out += (f'<div class="st2">{st}</div>' if st else "") + (f"<p>❗ {E(t['note'])}</p>" if t.get("note") else "")
        out += f'<p class="when">ХМВА, {day(t["d"])} {mova.ob("о " + E(t.get("at") or ""))} · <a href="{E(t.get("url") or "")}" target="_blank" rel="noopener">у Telegram</a></p></article>'
        out += f'<div id="mine" data-js data-day="{day(t["d"])}" data-stop="{E(stop)}" data-back="{E(back)}" aria-live="polite" hidden></div><article>'
        if t.get("bus"):
            out += "<h3>🚌 Автобуси</h3>" + nums(t["bus"], "b")
        if t.get("trol"):
            out += "<h3>🚎 Тролейбуси</h3>" + (f'<p class="warn">Рух призупинено, повідомлення ХМВА {mova.ob("о " + E(stop))}</p>' if stop else "") + nums(t["trol"], "t") + (f'<p class="when">{mova.ob("О " + E(back))} повідомили, що їздять {", ".join("№" + E(x) for x in on)}. Про інші ще не повідомляли.</p>' if back else "")
        out += "</article>"
    else:
        out += '<article class="lead"><b class="big">Маршрути з’являться зранку</b><p>ХМВА оголошує їх щодня, зазвичай близько 8:30.</p></article>'
    return out + f"""
<h2 id="taksi">Соціальне таксі</h2><p>Безкоштовно для літніх і маломобільних людей.</p>
<article>{rows(ph["pg2"], "Соціальне таксі")}</article>
<h2 id="vyizd">Виїхати з міста</h2><p>Поїзди й безкоштовна евакуація.</p>
<article>{rows(ph["pg3"], "Укрзалізниця")}{rows(ph["pg2"], "Евакуація")}</article>
{play.block("transport")}<article><h3>Коли рух змінюється</h3><p>Тролейбуси зупиняються, якщо немає струму в контактній мережі. Тоді їдьте автобусом. Зміни протягом дня з’являються на цій сторінці вгорі.</p></article>
"""


JOBS = {"tech": ("🔧", "Ремонт і техніка"), "drive": ("🚚", "Водії й машиністи"), "office": ("💼", "Офіс"), "med": ("🩺", "Медицина"), "make": ("🧵", "Виробництво"), "help": ("🛟", "Допомога людям"), "other": ("📋", "Інше")}
JOB_RE = [("drive", r"водій|машиніст|тракторист|кермувальник"), ("office", r"спеціаліст|інспектор|економіст|бухгалтер|юрист|юрисконсульт|адміністратор|експерт|касир|діловод|секретар|оператор|менеджер|начальник|архіваріус"),
          ("med", r"лікар|медичн|медсестр|фельдшер|санітар|фармац|акушер|лаборант"), ("help", r"рятувальник|психолог|соціальн\w* (?:робітник|працівник)|вихователь|вчитель|пожежн"),
          ("tech", r"електро|зварн|слюсар|монтер|монтаж|інженер|енергет|токар|механік|технік|столяр|сантехн|маляр|муляр|покрівельник"), ("make", r"швач|розкрій|технолог|продав|кухар|пекар|прибираль|двірник|озелен|вантажник|комірник|різнороб|сторож")]


def job_kind(title):
    return next((k for k, r in JOB_RE if re.search(r, title.lower().replace("e", "е"))), "other")


def pay_max(j):
    return max([int(x) for x in re.findall(r"\d{4,6}", re.sub(r"(?<=\d)[ \u00a0](?=\d{3})", "", j.get("pay") or ""))] or [0])


def robota(nj, today, ph):
    cap = lambda x: x[:1].upper() + x[1:]  # noqa: E731
    js = nj.get("jobs") or []

    top = max([pay_max(j) for j in js] or [0])

    def one(i, j):
        org = re.sub(r"^МКП «Виробниче управління водопровідно.*$", "Херсонський водоканал", j.get("org") or "")
        org = re.sub(r"^Комунальне підприємство\b", "КП", org)
        title = re.sub(r"(?<=\d)-(?=\d)", "\u2011", j.get("title") or "")
        title = re.sub(r"(?<=[а-яіїєґ]) ?- ?(?=[а-яіїєґ])", "-", title)   # «екскаватора - навантажувача»
        title = re.sub(r"^[Ee](?=[а-яіїєґ])", "е", title)
        c, m, new = job_kind(title), pay_max(j), " · нова сьогодні" if j["d"] == today else ""
        pay = re.sub(r"(?<!\d)(\d{2})(\d{3})(?!\d)", r"\1 \2", re.sub(r"\s*[-–]\s*", " – ", j.get("pay") or ""))
        money = f'<span class="pay"><strong>{E(pay)}</strong><span>{"нова сьогодні" if j["d"] == today else day(j["d"])}</span></span>' + (f'<span class="bar" aria-hidden="true"><i style="width:{round(100 * m / top)}%"></i></span>' if m and top else "") if pay else ""
        return (f'<article class="j" data-i="{i}" data-c="{c}" data-p="{m}"><a class="job" href="{E(j["url"])}" target="_blank" rel="noopener"><span class="top"><span class="ico">{JOBS[c][0]}</span>'
                f'<span><b>{E(cap(title))}</b><small>{E(org)}{"" if pay else " · " + day(j["d"]) + new}</small></span></span>{money}<em>Опис і контакти</em></a></article>')
    js = sorted(js, key=lambda j: j["d"], reverse=True)
    out = ""
    if js:
        ms, n = [m for m in map(pay_max, js) if m], sum(j["d"] == today for j in js)
        num = lambda x: f"{x:,}".replace(",", " ")  # noqa: E731
        box = [(len(js), mova.plural(len(js), "вакансія", "вакансії", "вакансій"))] + ([(n, mova.plural(n, "нова", "нові", "нових") + " сьогодні")] if n else []) + ([(num(max(ms)), "грн, найбільша")] if ms else [])
        have = [(k, sum(job_kind(j.get("title") or "") == k for j in js)) for k in JOBS]
        out = ('<article class="lead"><b class="big">Лише місто Херсон</b><p>Свіжі вакансії за два тижні.</p><div class="st3">' + "".join(f"<div><b>{a}</b>{b}</div>" for a, b in box) + "</div></article>"
               f'<h2>Що шукаєте?</h2><div class="chips" data-js hidden><button type="button" class="chip" data-f="" aria-pressed="true">Усі <small>{len(js)}</small></button>' +
               "".join(f'<button type="button" class="chip" data-f="{k}" aria-pressed="false">{JOBS[k][0]} {JOBS[k][1]} <small>{v}</small></button>' for k, v in have if v) + "</div>"
               '<div class="g2" data-js hidden><button type="button" class="chip" data-s="d" aria-pressed="true">Спершу нові</button><button type="button" class="chip" data-s="p" aria-pressed="false">Більша зарплата</button></div>'
               f'<div id="jobs">{"".join(one(i, j) for i, j in enumerate(js))}</div><button type="button" class="btn more" id="more" hidden></button>'
               f'<p class="when">Джерела: <a href="https://t.me/robotaKS" target="_blank" rel="noopener">канал Херсонської громади</a> і <a href="{RK}" target="_blank" rel="noopener">«Рекрутинг Херсон та область»</a><br>Умови уточнюйте в роботодавця.</p>')
    else:
        out += f'<article class="lead"><b class="big">Вакансії в Telegram</b><p><a href="https://t.me/robotaKS">Канал громади</a> · <a href="{RK}">Рекрутинг Херсон</a></p></article>'
    return out + play.block("robota") + f"""
<h2>Центр зайнятості</h2><p>Підбір роботи, навчання, допомога по безробіттю.</p>
<article>{rows(ph["pg1"], "Центр зайнятості")}<div class="row"><a href="https://www.dcz.gov.ua/job" target="_blank" rel="noopener">Єдиний портал вакансій</a></div></article>
<article><h3>Обережно, шахраї</h3><p>Справжній роботодавець не бере грошей за працевлаштування й не просить код із SMS або CVV картки.</p></article>
"""


def telefony(nj, today, ph):
    sec = [("Екстрені", "Працюють цілодобово.", "sos"), ("Світло", "Світла немає не за графіком? Можливо, сталася аварія.", "power"), ("Вода, тепло, газ, ліфт", "Аварійні служби міста.", "city"),
           ("Документи, пенсія, податки", "Держпослуги й районні адміністрації.", "pg1"), ("Лікарні й допомога", "Лікар, соціальне таксі, евакуація, юрист, психолог.", "pg2"),
           ("Пошта й поїзди", "Посилки, пенсія на пошті, квитки.", "pg3"), ("Банки", "Загубили картку або не проходить оплата.", "pg4"),
           ("Мобільний зв’язок", "Баланс, тариф, немає зв’язку.", "pg5"), ("Домашній інтернет", "Ремонт, тариф, немає зв’язку.", "pg6")]
    ic = {"power": "⚡", "city": "🛠️", "pg1": "📄", "pg2": "🏥", "pg3": "📦", "pg4": "💳", "pg5": "📱", "pg6": "🌐"}
    em = {"112": "🆘", "101": "🚒", "102": "🚓", "103": "🚑", "104": "🔥", "1549": "💡"}
    sos = "".join(f'<a class="s{E(t)}" href="tel:{E(t)}"><span class="e">{em[t]}</span><span><b>{E(v)}</b>{E(n)}{f" <small>· {E(x)}</small>" if t == "112" else ""}</span></a>' for n, x, t, v in ph["sos"])
    return (f'<h2 id="t1">Екстрені, цілодобово</h2><p>Натисніть, і телефон сам набере номер.</p><div class="sos">{sos}</div>' + whathappened.body(ph) + play.block("telefony") +
            '<h2>Кому подзвонити?</h2><p>Виберіть розділ або напишіть, що шукаєте.</p><div data-js hidden><input class="find" id="find" type="search" placeholder="🔎 Лікарня, газ, банк…" aria-label="Пошук телефону" autocomplete="off"></div>' +
            "".join(f'<details class="fold" id="t{i}"><summary><span class="ico">{ic[k]}</span><span>{E(h)}<small>{E(s)}</small></span></summary><div class="in">{rows(ph[k])}</div></details>' for i, (h, s, k) in enumerate(sec, 1) if k != "sos") +
            '<p class="none" id="none" hidden>Такого номера в нас немає. Спробуйте інше слово або зателефонуйте 112, якщо потрібна термінова допомога.</p>')


WHO = {"pens": ("👵", "Пенсія"), "kids": ("👶", "Діти"), "komun": ("🏠", "Комуналка"), "vpo": ("🧳", "Переїзд, ВПО"), "war": ("🧱", "Постраждали"), "doc": ("🪪", "Документи")}


def changes(n, today):
    """The block «Що змінилося»: big numbers that open the payment below, then what stayed and what is not decided yet."""
    if not n or n["until"] < today:
        return ""
    nb = lambda v: re.sub(r"(?<=\d) (?=\d{3}|₴)", "\u00a0", v)  # noqa: E731
    up = "".join(f'<a class="box" href="#{i}"><span>{E(t)}</span><b>{E(nb(v))}</b><small>{E(nb(w))}</small></a>' for t, v, w, i in n["up"])
    ul = lambda h, xs: f'<h3>{h}</h3><ul>' + "".join(f"<li>{E(nb(x))}</li>" for x in xs) + "</ul>"  # noqa: E731
    return (f'<section id="zminy"><h2>{E(n["h"])}</h2><p>{E(n["p"])}</p><div class="g2 chg">{up}</div>'
            f'<article class="chl">{ul("Без змін", n["same"])}{ul("Ще не вирішено", n["wait"])}<p class="when">Перевірено {day(n["checked"])} {n["checked"][:4]}</p></article></section>')


def vyplaty(nj, today, ph):
    d = json.loads((Path(__file__).parent / "city_aid.json").read_text(encoding="utf-8"))
    out, seen = "", set()
    for s in d["sections"]:
        body = ""
        for x in s["items"]:
            if x.get("until", "9999") < today:                 # a term that has passed is not shown any more
                continue
            nb = lambda v: re.sub(r"(?<=\d) (?=\d{3}|₴)", "\u00a0", v)  # noqa: E731  «50 000 ₴» stays on one line
            pts = "".join(f"<li>{E(nb(p))}</li>" for p in x["points"])
            calls = "".join(tel(*c) for c in x.get("tel", []))
            src = " · ".join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(n)}</a>' for n, u in x["src"])
            seen |= set(x.get("who", []))
            tag = f'<span class="tag{" no" if x.get("closed") else ""}">{E(nb(x["sum"]))}</span>' if x.get("sum") else ""
            body += (f'<details class="fold" id="{x["id"]}" data-for="{" ".join(x.get("who", []))}"><summary><span class="ico">{x.get("ic", "📄")}</span><span>{E(nb(x["t"]))}{tag}</span></summary><div class="in">' + (f"<p>{E(x['b'])}</p>" if x.get("b") else "") + f"<ul>{pts}</ul>{calls}"
                     f'<p class="when">Перевірено {day(x["checked"])} {x["checked"][:4]} · {src}</p></div></details>')
        if body:
            out += f'<section class="gr0"><h2 id="{s["id"]}">{E(s["h"])}</h2><p>{E(s["p"])}</p>{body}</section>'
    who = "".join(f'<button type="button" class="box" data-w="{k}" aria-pressed="false"><span class="ico">{i}</span><b>{n}</b></button>' for k, (i, n) in WHO.items() if k in seen)
    return (changes(d.get("news"), today) + f'<h2>Що вас стосується?</h2><p>Натисніть, і лишиться тільки потрібне.</p><div class="g3" data-js hidden>{who}</div>' + out +
            play.block("vyplaty") + '<article class="lead bad"><span class="ico">🛑</span><b class="big">Обережно, шахраї</b><p>Держава не просить переказати гроші, щоб отримати виплату. Нікому не кажіть код із SMS, CVV і PIN картки. '
            "Не заходьте в банк чи Дію за посиланням із повідомлення.</p></article>" +
            f'<h2>Не знаєте, куди звернутися?</h2><p>Порадять безкоштовно.</p><article>{rows(ph["pg1"], "Урядова", "Пенсійний", "ЦНАП")}{rows(ph["pg2"], "Правова")}</article>')


def oholoshennia(nj, today, ph):
    import notices
    f = ROOT / "notices.json"
    xs = [x for x in (json.loads(f.read_text(encoding="utf-8")).get("items") or [] if f.exists() else []) if x.get("k") in notices.KINDS]
    add = (f'<article class="lead"><span class="ico">📌</span><b class="big">Подати оголошення</b><p>Безкоштовно, через нашого бота в Telegram. Без адреси й телефону: люди відповідають через бота, їхні повідомлення бачите тільки ви.</p>'
           f'<p><a class="btn" href="{BOT}ogo" target="_blank" rel="noopener">Подати оголошення</a></p></article>')
    if not xs:
        return (add + "<h2>Оголошень поки немає</h2><p>Будьте першими. Натисніть, і побачите приклад.</p>" + samples(notices.KINDS) + HOW + play.block("oholoshennia") + RULES)
    ks = [(k, sum(x["k"] == k for x in xs)) for k in notices.KINDS]
    out = add + (f'<div class="g{sum(n > 0 for _, n in ks)}" data-js hidden>' + "".join(f'<button type="button" class="box" data-k="{k}" aria-pressed="false"><span class="ico">{notices.KINDS[k][0]}</span><b>{E(notices.KINDS[k][1])}</b><small>{n}</small></button>' for k, n in ks if n) + "</div>" if sum(n > 0 for _, n in ks) > 1 else "")
    for k, (ic, n) in notices.KINDS.items():
        mine = [x for x in xs if x["k"] == k]
        if mine:
            out += f'<section data-g="{k}"><h2>{ic} {E(n)}</h2><p>{len(mine)} на сайті.</p>' + "".join(
                f'<article class="note" id="o{int(x["id"])}"><p>{E(x["t"])}</p><p class="when">{day(x["d"])}</p>'
                f'<div class="row"><a href="{BOT}og_{int(x["id"])}" target="_blank" rel="noopener">Відповісти через бота</a></div></article>' for x in mine) + "</section>"
    return out + HOW + play.block("oholoshennia") + RULES


def retsepty(nj, today, ph):
    return recipes.body(json.loads((Path(__file__).parent / "links.json").read_text(encoding="utf-8"))["chat"])


def taryfy(nj, today, ph):
    import fuel
    t = tariffs.body(today)
    t = t.replace('</div>\n<p class="when">', fuel.card(today) + '</div>\n<p class="when">', 1)
    return t.replace('<h2 id="rah">', fuel.body(today) + '<h2 id="rah">', 1).replace('<h2>Подробиці</h2>', devices.body() + '<h2>Подробиці</h2>', 1)


def haz(nj, today, ph):
    return homehelp.gas(nj, today, ph)


def svitlo(nj, today, ph):
    return homehelp.light(ph)


def lift(nj, today, ph):
    return homehelp.lift(ph)


def teplo(nj, today, ph):
    heat = latest(nj, "heat")
    return (post_card(heat, "Новина про тепло") if heat else "") + cold.body(today, ph)


BOT = "https://t.me/svitlokherson_bot?start="
SAMPLE = {"sell": "Продам дитячий велосипед, колеса 20 дюймів. Стан добрий. 1500 ₴.", "give": "Віддам безкоштовно дві теплі ковдри, чисті.", "master": "Шукаю майстра: тече кран на кухні. Деталі куплю."}


def samples(kinds):
    """Shown while the board is empty: what a good notice looks like. It is called an example, so nobody takes it for a real one."""
    return ('<div class="g2 w4">' + "".join(f'<button type="button" class="box" data-x="{k}" aria-pressed="{"true" if k == "sell" else "false"}"><span class="ico">{i}</span><b>{E(n)}</b><small>{KIND_NOTE[k]}</small></button>' for k, (i, n) in kinds.items()) + f'<a class="box" href="{BOT}ogo" target="_blank" rel="noopener"><span class="ico">✍️</span><b>Написати своє</b><small>у нашому боті</small></a></div>' +
            "".join(f'<article class="note smp" data-s="{k}"><p class="when">Приклад, не справжнє оголошення</p><p>{E(SAMPLE[k])}</p><div class="row"><a href="{BOT}ogo" target="_blank" rel="noopener">Написати своє</a></div></article>' for k in kinds))


KIND_NOTE = {"sell": "речі, техніку, меблі", "give": "безкоштовно сусідам", "master": "ремонт, допомога"}
HOW = """
<h2>Як це працює</h2><p>Усе безкоштовно.</p>
<div class="g2 w4 stepn"><div class="box">Напишіть боту</div><div class="box">Ми перевіримо</div><div class="box">Сусіди побачать</div><div class="box">Відповіді бачите тільки ви</div></div>"""
RULES = """
<h2>Щоб усе було безпечно</h2><p>Кожне оголошення перевіряємо перед публікацією.</p>
""" + tiles([("💸", "Не платіть наперед", "незнайомим людям"), ("🔐", "Коди нікому", "код із SMS, CVV і PIN картки"), ("🏠", "Адресу не пишіть", "називайте лише тому, з ким домовилися"), ("🚩", "Щось не так?", "Натисніть «Відповісти через бота», там є «Поскаржитися»")], "g2 w4")

HEAD = {
    "svitlo": ("Немає світла в Херсоні: куди дзвонити, обірваний провід, напруга", "Світло: що робити",
               "Немає світла в будинку чи тільки у вас, скаче напруга, обірваний провід, як передати показники в Херсоні. Прості кроки й телефони.",
               "Немає світла, блимає, обірваний провід: кроки й телефони."),
    "lift": ("Застрягли в ліфті в Херсоні: що робити й куди дзвонити", "Ліфт",
             "Застрягли в ліфті в Херсоні, хтось кличе на допомогу або ліфт не працює: прості кроки й телефони.",
             "Застрягли або ліфт стоїть: що робити й куди дзвонити."),
    "haz": ("Газ у Херсоні: запах газу, немає газу, показники, телефони", "Газ у Херсоні",
            "Запах газу, немає газу, зламалася плита, як передати показники в Херсоні. Кроки й телефони Херсонгазу, аварійна 104. З офіційних джерел.",
            "Запах газу, немає газу, показники: що робити й куди дзвонити."),
    "teplo": ("Немає опалення в Херсоні: куди дзвонити, обігрівач, дрова", "Без опалення",
              "Холодно вдома в Херсоні: куди дзвонити, як отримати обігрівач і безкоштовні дрова, як грітися безпечно. З офіційних джерел.",
              "Куди дзвонити, коли вдома холодно, і як грітися безпечно."),
    "taryfy": ("Тарифи в Херсоні: світло, газ, вода, тепло, ціни на пальне", "Тарифи в Херсоні",
               "Скільки коштують світло, газ, вода й тепло в Херсоні для населення, калькулятор платіжки, середні ціни на бензин, дизель і автогаз. З датою й джерелом.",
               "Скільки коштують світло, газ, вода, тепло й пальне."),
    "retsepty": ("Рецепти: борщ, голубці, вареники, торти, соління, страви Херсона", "Рецепти наших бабусь",
                 "Домашні рецепти: херсонська юшка, квашені кавуни, борщі, голубці, пироги, торти, соління та страви без світла. З продуктами й кроками.",
                 "Перше, друге, пироги, торти, соління. По‑нашому, по‑херсонськи."),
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
                     "Безкоштовні оголошення Херсона: продам, віддам, шукаю майстра. Кожне перевіряємо перед публікацією, без адрес і телефонів у відкритому доступі.",
                     "Продам, віддам, шукаю майстра. Безкоштовно й після перевірки."),
    "telefony": ("Телефони Херсона: водоканал, обленерго, газ, лікарні, ЦНАП", "Корисні телефони Херсона",
                 "Телефони служб Херсона: аварійна світла, водоканал, тепло, газ, ліфти, лікарні, ЦНАП, пенсійний фонд, соціальне таксі, банки, інтернет.",
                 "Аварійні служби, лікарні, документи, пошта, банки."),
}


def page(key, nj, today, ph, links):
    title, h1, desc, sub = HEAD[key]
    url = f"{misto.SITE}{key}.html"
    body = globals()[key](nj, today, ph)
    live = f' data-day="{today}"' if key in ("voda", "transport", "robota") else ""
    old = f'<p class="old" id="old" hidden>Це дані за {day(today)}. <a href="{key}.html" style="color:inherit">Оновити</a></p>' if live else ""
    return look.line(f"""<!DOCTYPE html>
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
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
{misto.THEME}
<style>
{CSS}{CSS_OF[key]}{play.CSS + play.CSS_OF.get(key, "") + (play.VOLT_CSS if key == "svitlo" else "") if key in play.TRY else ""}</style>
</head>
<body class="k-{key}{" full" if key == "retsepty" else " wide"}"{live}>
{look.top(key)}
<header><div>
<h1>{E(h1)}</h1><p>{E(sub)}</p></div>{look.SKYLINE}</header>
<main>
{old}
{look.intro(key, body)}
{look.nav(key)}
<section class="end"><h2>Новини міста щодня</h2><p>Зранку світло, вода, транспорт і погода одним повідомленням.</p>
<div class="btns"><a class="btn" href="{E(links['channel'])}">Telegram</a><a class="btn" href="{E(links['viber'])}">Viber</a><a class="btn" href="{E(links['facebook'])}">Facebook</a><a class="btn" href="misto.html">Історії</a></div>
<p>Помітили помилку? Напишіть у <a href="{E(links['chat'])}">чат сусідів</a>. Сайт безкоштовний і без реклами, його можна <a href="{misto.JAR}">підтримати</a> 💛</p>
{look.ABOUT}</section>
</main>
{look.live(key)}
{look.BAR}
<script>{look.BASE_JS}{JS_OF[key] if key != "transport" or 'id="mine"' in body else ""}{JS if live else ""}{";" + play.JS + (play.VOLT_JS if key == "svitlo" else "") if key in play.TRY else ""}</script>
</body>
</html>
""")


def build(nj=None, today=None):
    today = today or datetime.datetime.now(KYIV).date().isoformat()
    nj = json.loads((ROOT / "news.json").read_text(encoding="utf-8")) if nj is None else nj
    links, ph = json.loads((Path(__file__).parent / "links.json").read_text(encoding="utf-8")), phones()
    return {k: phonefix.fix(page(k, nj, today, ph, links), True) for k, _ in PAGES}


def main():
    for k, t in build().items():
        f = ROOT / f"{k}.html"
        if not f.exists() or f.read_text(encoding="utf-8") != t:
            f.write_text(t, encoding="utf-8", newline="\n")
            print("city page:", f.name)


if __name__ == "__main__":
    main()
