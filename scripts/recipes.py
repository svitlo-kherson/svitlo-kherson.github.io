"""The cookbook retsepty.html (31.12.2026, the owner: «все что ели и готовили наши бабушки»). The words are in recipes.txt, its first lines say how to
write there; the photographs are img/food/<id>.jpg (500 px) and img/food/s/<id>.jpg (the small one of the row), with their authors in recipes_photos.json.
city_pages.py puts the page together. Without JavaScript everything opens and reads; search, sections, portions and «Що приготувати?» need it."""
import html
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
E = html.escape
ICON = {"kherson": "🍉", "persha": "🍲", "druha": "🍴", "zakusky": "🥗", "vypichka": "🥐", "solodke": "🍰", "solinnia": "🫙", "bez-svitla": "🔥", "bychky": "🐟"}
SHORT = {"persha": "Борщі й супи", "druha": "Другі страви", "zakusky": "Салати, закуски", "vypichka": "Пироги, хліб", "solodke": "Торти, солодке", "solinnia": "Соління", "bez-svitla": "Без світла"}
COVER = {"kherson": "perets-farsh", "persha": "borshch", "druha": "holubtsi", "zakusky": "vinehret", "vypichka": "pyrizhky", "solodke": "medivnyk", "solinnia": "ohirky", "bez-svitla": "kasha-termos"}      # the dish on the tile of a section

# «Стіл на свято»: ready menus of our own recipes (01.01.2027), the sweet and the drink at the end
MENUS = [("sviatvechir", "kutia", "Святвечір", "12 пісних страв, 24 грудня", "kutia borshch-hryby varenyky-kapusta varenyky horokhlianyky hrechka-hryby kapusta-tushkovana ryba-marynad oseledets vinehret kapusta-kvashena uzvar"),
         ("velykden", "paska", "Великдень", "Кошик і святковий сніданок", "paska kovbasa pidcherevyna yaitsia-farsh buriak-khrin kholodets kachka salat-kapusta makivnyk medivnyk"),
         ("masnytsia", "mlyntsi", "Масниця", "Тиждень млинців і сиру", "mlyntsi nalysnyky linyvi syrnyky varenyky-vyshni mandryky banosh vatrushky"),
         ("hosti", "napoleon", "День народження", "Гості прийшли, стіл накритий", "olivie shuba yaitsia-farsh kotleta-kyiv kachka piure ohirky biskvit-rulet napoleon kompot-svizhyi")]
MENU_TIP = {"sviatvechir": '<p class="tp"><b>Порада.</b> Щоб вареники були пісні, подавайте їх з олією й смаженою цибулею, без масла й сала.</p>'}


def load(text=None):
    """[{id, h, p, items: [{id, t, time, n, flags, sub, need: [(quantity, product)], steps, tip}]}]"""
    out = []
    for i, x in enumerate((text if text is not None else (ROOT / "scripts/recipes.txt").read_text(encoding="utf-8")).split("\n"), 1):
        x = x.strip()
        if not x or x.startswith("//"):
            continue
        f = [p.strip() for p in x.lstrip("#-! ").split("|")]
        if x.startswith("## "):
            out.append({"id": f[0], "h": f[1], "p": f[2], "items": []})
        elif x.startswith("# "):
            out[-1]["items"].append({"id": f[0], "t": f[1], "time": f[2], "n": f[3], "flags": f[4], "sub": f[5], "need": [], "steps": [], "tip": ""})
        elif x.startswith("- "):
            out[-1]["items"][-1]["need"].append((f[0], f[1]))
        elif x.startswith("! "):
            out[-1]["items"][-1]["tip"] = x[2:].strip()
        elif re.match(r"\d+\. ", x):
            out[-1]["items"][-1]["steps"].append(x.split(". ", 1)[1])
        else:
            raise ValueError(f"recipes.txt:{i}: {x[:60]}")
    return out


def photos():
    return json.loads((ROOT / "scripts/recipes_photos.json").read_text(encoding="utf-8"))


def of_day(d):
    """The recipe of the day: one with a photo, no preserves outside their season (June–October); no repeats until all have been shown."""
    ph = photos()
    xs = [r for s in load() if s["id"] != "solinnia" or 6 <= d.month <= 10 for r in s["items"] if r["id"] in ph and (ROOT / f"img/food/s/{r['id']}.jpg").exists()]
    random.Random(27).shuffle(xs)
    return xs[d.toordinal() % len(xs)]


def one(r, sec, ph):
    p = ph.get(r["id"])
    pic = f'<img class="th" src="img/food/s/{r["id"]}.jpg" alt="" width="64" height="64" loading="lazy">' if p else f'<span class="ico th">{ICON.get(r["id"], ICON[sec])}</span>'
    big = f'<img class="big-p" src="img/food/{r["id"]}.jpg" alt="{E(r["t"])}" width="{p["w"]}" height="{p["h"]}" loading="lazy">' if p else ""
    credit = f'<p class="src">{f"На фото {E(p['note'])}. " if p.get("note") else ""}Фото: <a href="{E(p["page"])}" target="_blank" rel="noopener">{E(p["by"])}, {E(p["lic"])}</a>, обрізано</p>' if p else ""
    need = "".join(f'<li>{E(n)}, {b}</li>' if q.endswith("шт.") else f"<li>{b} {E(n)}</li>" for q, n in r["need"] for b in [f'<b data-q="{E(q)}">{E(q)}</b>'])      # «буряки, 2 шт.», but «700 г свинини»
    return (f'<details class="fold rc" id="{r["id"]}" data-s="{sec}"{" data-b" if "b" in r["flags"] else ""}><summary>{pic}<span>{E(r["t"])}<small>{E(r["sub"])}</small></span></summary><div class="in">{big}'
            f'<p class="mt"><span>⏱ {E(r["time"])}</span><span>{E(r["n"])}</span></p>'
            f'<h3>Продукти</h3><div class="g2 w4 pr" data-js hidden><button type="button" class="chip" data-m="0.5" aria-pressed="false">Половина</button><button type="button" class="chip" data-m="1" aria-pressed="true">Як у рецепті</button><button type="button" class="chip" data-m="2" aria-pressed="false">Удвічі</button><button type="button" class="chip" data-m="3" aria-pressed="false">Утричі</button></div>'
            f'<ul class="nd">{need}</ul><h3>Як готувати</h3><ol class="st">{"".join(f"<li>{E(s)}</li>" for s in r["steps"])}</ol>'
            + (f'<p class="tp"><b>Порада.</b> {E(r["tip"])}</p>' if r["tip"] else "") +
            f'<button type="button" class="btn sh" data-js hidden>Надіслати рідним</button>{credit}</div></details>')


def body(chat):
    secs, ph = load(), photos()
    n = sum(len(s["items"]) for s in secs)
    tiles = "".join(f'<a class="box" href="#s-{s["id"]}" data-c="{s["id"]}"><img src="img/food/{COVER[s["id"]]}.jpg" alt="" width="500" height="340"><b>{E(SHORT.get(s["id"], s["h"]))}</b><small>{len(s["items"])} {_pl(len(s["items"]))}</small></a>' for s in secs)
    name = {r["id"]: r["t"] for s in secs for r in s["items"]}
    menus = "".join(f'<details class="fold mn" id="stil-{k}"><summary><img class="th" src="img/food/s/{p}.jpg" alt="" width="64" height="64" loading="lazy"><span>{E(t)}<small>{E(x)}</small></span></summary><div class="in"><div class="ml">'
                    + "".join(f'<a href="#{i}"><img src="img/food/s/{i}.jpg" alt="" width="48" height="48" loading="lazy">{E(name[i])}</a>' for i in ids.split()) + f'</div>{MENU_TIP.get(k, "")}</div></details>' for k, p, t, x, ids in MENUS)
    return (f'<article class="lead"><b class="big">{n} {_pl(n)}</b><p>Те, що варили й пекли наші бабусі: від борщу до торта.</p><p data-js hidden><button type="button" class="btn" id="rnd">Що приготувати сьогодні?</button></p></article>'
            f'<h2>Стіл на свято</h2><div class="mns">{menus}</div><h2>Оберіть розділ</h2><div class="g2 w4 cv">{tiles}</div><div data-js hidden><input class="find" id="find" type="search" placeholder="Борщ, яблука, курка…" aria-label="Пошук страви або продукту" autocomplete="off"></div>'
            '<p class="none" id="none" hidden>Такого рецепта поки немає. Спробуйте інше слово.</p>' +
            "".join(f'<section class="gr0"><h2 id="s-{s["id"]}">{E(s["h"])}</h2><p>{E(s["p"])}</p>{"".join(one(r, s["id"], ph) for r in s["items"])}</section>' for s in secs) +
            '<article class="lead bad"><span class="ico">⚠️</span><b class="big">Домашні банки</b><p>М’ясо, рибу й гриби вдома не закручуйте: у банці може з’явитися ботулізм, а на смак і запах його не чути. Здуту банку викидайте, не куштуючи. '
            'Двоїться в очах, сухо в роті, важко ковтати після домашніх консервів? Одразу телефонуйте <a href="tel:103">103</a>.</p><p class="when"><a href="https://moz.gov.ua/uk/profilaktika-botulizmu-" target="_blank" rel="noopener">Поради МОЗ</a></p></article>'
            f'<article><h3>А як готували у вас?</h3><p>Надішліть бабусин рецепт у <a href="{E(chat)}">чат сусідів</a>.</p></article>')


def _pl(n):
    return "рецепт" if n % 10 == 1 and n % 100 != 11 else "рецепти" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "рецептів"


CSS = """.cv .box,.big .g2.cv .box{padding:0 0 10px;gap:4px;overflow:hidden}.cv img{display:block;width:100%;height:auto;aspect-ratio:3/2;object-fit:cover;margin-bottom:5px}.cv b,.cv small{padding:0 6px}
.rc>summary{gap:10px;padding:8px 0}.rc{padding:0 10px}.th,.ico.th{flex:none;width:64px;height:64px;border-radius:14px;object-fit:cover;display:grid}.ico.th .ic{width:32px;height:32px}.rc>summary::after,.rc[open]>summary::after{margin-left:20px;margin-right:18px}
.big-p{display:block;width:100%;max-width:560px;height:auto;max-height:420px;object-fit:cover;margin:0 auto;border-radius:14px}.mt{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin:12px 0 0!important}.mt span{padding:5px 14px;border-radius:12px;background:var(--bg);font-size:17px;font-weight:600}
.rc h3{margin:16px 0 0}.rc .pr{grid-template-columns:repeat(3,minmax(0,1fr))!important}.pr .chip{padding:4px;font-size:16px;border-radius:14px}.rc .nd{gap:0;margin-top:8px}.rc .nd li{padding:7px 4px;background:none;border-radius:0;border-bottom:1px solid var(--line)}.nd li:last-child{border-bottom:0}.nd b{white-space:nowrap}
.st{list-style:none;counter-reset:s;margin:20px 0 0;padding:0;display:grid;gap:22px}.rc .st li{position:relative;counter-increment:s;padding:20px 12px 12px;text-wrap:pretty}.st li::before{content:counter(s);position:absolute;left:50%;top:-15px;width:30px;height:30px;margin-left:-15px;border-radius:50%;background:var(--c);color:#fff;font-weight:700;font-size:17px;line-height:30px}
.rc .in>.tp{margin:14px 0 0;padding:10px 12px;border-radius:12px;border:2px solid var(--c2)}.rc .sh{width:100%;margin-top:12px}.rc .in>.src{font-size:15px;color:var(--mute);margin:10px 0 0}.box[aria-current]{background:linear-gradient(135deg,var(--c),var(--c2));border-color:transparent;color:#fff}.box[aria-current] small{color:#fff}
.mns{display:grid;gap:10px;align-items:start}.mn{padding:0 10px;margin:0!important}.mn>summary{gap:10px;padding:8px 0}.ml{display:grid;gap:8px}.ml a{display:flex;align-items:center;gap:12px;min-height:56px;padding:4px 10px;border-radius:14px;background:var(--bg);color:var(--ink);font-weight:700;text-align:left;text-decoration:none}.ml img{flex:none;width:48px;height:48px;border-radius:10px;object-fit:cover}
@media(min-width:800px){.mns{grid-template-columns:repeat(2,minmax(0,1fr))}.mns:has([open]){grid-template-columns:minmax(0,1fr)}.ml{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:480px){.big .th,.big .ico.th{width:52px;height:52px}.big .pr .chip{font-size:13.5px}.big .rc>summary::after,.big .rc[open]>summary::after{margin-left:8px;margin-right:8px}}"""

JS = """(function(){var $=function(i){return document.getElementById(i)},A=[].slice.call(document.querySelectorAll('.rc')),G=[].slice.call(document.querySelectorAll('.gr0')),T=[].slice.call(document.querySelectorAll('[data-c]')),f=$('find'),c='',
z=function(t){return t.toLowerCase().replace(/[’'ʼ]/g,'').replace(/ё/g,'е')},S={'суп':'суп','пирог':'пиріг','рыб':'риб','мяс':'мяс','куриц':'кур','яблок':'яблук','капуст':'капуст','огур':'огірк','помидор':'помідор','блин':'млин','селедк':'оселед','селёдк':'оселед','печенье':'печив','яйц':'яйц','творог':'сир','сырник':'сирник','арбуз':'кавун','баклажан':'баклажан','хлеб':'хліб','варень':'варення','картош':'картопл','перец':'перц','печен':'печін','вареник':'вареник','холодец':'холодець','винегрет':'вінегрет','оливье':'олів','фасоль':'квасол','тыкв':'гарбуз','мёд':'мед','орех':'горіх','свекл':'буряк','морков':'моркв','лук':'цибул','гриб':'гриб','клубник':'полуниц','вишн':'вишн','слив':'слив','запеканк':'запіканк','кабачк':'кабачк','голубц':'голубц','сметан':'сметан','фарш':'фарш','сало':'сал','икра':'ікра','квас':'квас'},X=A.map(function(e){return z(e.querySelector('summary').textContent+' '+e.querySelector('.nd').textContent)});
function r(){var q=z(f.value.trim()),k=q.length>2?Object.keys(S).filter(function(x){return q.indexOf(z(x))==0}).map(function(x){return S[x]}):[],n=0;
A.forEach(function(e,i){var ok=(c||q)&&(!c||e.dataset.s==c||(c=='bez-svitla'&&'b'in e.dataset))&&(!q||X[i].indexOf(q)>=0||k.some(function(x){return X[i].indexOf(x)>=0}));ok=!!ok;e.hidden=!ok;n+=ok});
G.forEach(function(g){g.hidden=!g.querySelector('.rc:not([hidden])')});$('none').hidden=!!n||!(c||q);T.forEach(function(t){t.dataset.c==c?t.setAttribute('aria-current','true'):t.removeAttribute('aria-current')})}
T.forEach(function(t){t.onclick=function(e){e.preventDefault();c=c==t.dataset.c?'':t.dataset.c;f.value='';r();if(c)f.scrollIntoView({behavior:'smooth'})}});f.oninput=function(){c='';r()};
function show(e){c=e.dataset.s;f.value='';r();A.forEach(function(x){x.open=x==e});e.scrollIntoView({behavior:'smooth'})}
$('rnd').onclick=function(){var L=A.filter(function(e){return!e.open&&e.dataset.s!='solinnia'}),e=L[Math.floor(Math.random()*L.length)];if(e)show(e)};
var W=['банка банки банок','пучок пучки пучків пучка','головка головки головок','зубчик зубчики зубчиків зубчика','дрібка дрібки дрібок','скибка скибки скибок'].map(function(x){return x.split(' ')});
function num(v,m){var n=0;v=v.replace(/\\d+(,\\d+)?/,function(d){var x=parseFloat(d.replace(',','.'))*m,g=x>=50?5:x>=10?1:.25;n=Math.max(g,Math.round(x/g)*g);return String(n).replace('.',',')});
return v.replace(/[а-яіїє]+$/,function(w){var f=W.filter(function(x){return x.indexOf(w)>=0})[0],a=n%10,b=n%100;return!f?w:n%1?f[3]||f[1]:a==1&&b!=11?f[0]:a>1&&a<5&&(b<10||b>20)?f[1]:f[2]})}
document.addEventListener('click',function(e){var b=e.target.closest('[data-m]'),s=e.target.closest('.sh'),d=e.target.closest('.rc');if(b){[].forEach.call(d.querySelectorAll('[data-m]'),function(x){x.setAttribute('aria-pressed',x==b)});[].forEach.call(d.querySelectorAll('[data-q]'),function(x){x.textContent=num(x.dataset.q,+b.dataset.m)})}
if(s){var u=location.origin+location.pathname+'#'+d.id,t=d.querySelector('summary span:not(.ico)').firstChild.data;if(navigator.share)navigator.share({title:t,text:t,url:u}).catch(function(){});else if(navigator.clipboard)navigator.clipboard.writeText(u).then(function(){s.textContent='Посилання скопійовано'},function(){prompt('Скопіюйте посилання:',u)});else prompt('Скопіюйте посилання:',u)}});
var h=function(){var m=/^#s-([\\w-]+)$/.exec(location.hash);if(m&&T.some(function(t){return t.dataset.c==m[1]})){c=m[1];f.value='';r();$('s-'+c).scrollIntoView();return}m=location.hash.slice(1);m=m&&A.filter(function(e){return e.id==m})[0];if(m)show(m)};r();addEventListener('hashchange',h);h()})();"""
