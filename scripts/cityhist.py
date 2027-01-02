"""«Херсон рік за роком» with the game «Що було раніше?» and «Чому вулиця так зветься?» on «Наш Херсон» (01.01.2027, the owner: «расширим про Херсон»).
The words: years.txt and streets.txt, their first lines say how to write there. misto.py puts both into the page; they do not change by the day."""
import html
import json
import pathlib
import urllib.parse

import quiz

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
E = lambda t: html.escape(t).replace("0-х", "0\u2011х")      # noqa: E731  «1890-х» stays on one line
LIB = {"@M": "https://mycity.kherson.ua/street_kherson", "@L": "https://unalib.ks.ua/files/unalib/File/resources/KHERSON_HISTORY_in_new_street_names.pdf", "@E": "https://euromaidanpress.com/2015/06/23/awesome-ukraine-part-1-scientists-and-innovators/"}
CITY = json.loads((HERE / "rubrics.json").read_text(encoding="utf-8"))["city"]

FEW, FEWY = 6, 12      # streets of a group and years shown at once, the rest behind a button


def _rows(name, n):
    for i, x in enumerate((HERE / name).read_text(encoding="utf-8").splitlines(), 1):
        if x.strip() and not x.startswith("#"):
            f = [p.strip() for p in x.lstrip("= ").split("|")]
            if len(f) != (2 if x.startswith("=") else n):
                raise ValueError(f"{name}:{i}: {x[:60]}")
            yield x.startswith("="), f


def src(s):
    return LIB.get(s) or (CITY[int(s[1:])]["s"] if s.startswith("@") else s)


def _link(s, t):
    return f'<a href="{E(urllib.parse.quote(src(s), safe=":/()%"))}" target="_blank" rel="noopener">{t}</a>'


def _pic(p):
    """(file, credit) of a picture the page already has the rights to"""
    kind, n = p.split("/")
    if kind == "i":
        return f"img/i/{n}.svg", ""
    f = f"img/{kind}/{n}.jpg"
    old = next((x for x in json.loads((ROOT / "old-places.json").read_text(encoding="utf-8")) if kind == "old" and x["f"] == n), None)
    if old:
        u, a = old["page"], old["credit"]
    else:
        x = next(x for x in json.loads((HERE / "story_pics.json").read_text(encoding="utf-8")).values() if x["f"] == f)
        u, a = x["u"], x["a"]
    return f, f'<a href="{E(u)}" target="_blank" rel="noopener">{E(a)}</a>'


def years():
    return [{"y": int(f[0]), "t": f[1], "b": f[2], "p": f[3], "s": f[4]} for _, f in _rows("years.txt", 5)]


def streets():
    """[(heading, line, [(name, old name, why, source)])]"""
    out = []
    for head, f in _rows("streets.txt", 4):
        out.append((f[0], f[1], [])) if head else out[-1][2].append(tuple(f))
    return out


def years_html():
    Y, rows = years(), ""
    for x in Y:
        f, by = _pic(x["p"])
        rows += (f'<li><img src="{f}" alt="" width="96" height="{96 if f.endswith("svg") else round(96 / quiz.ratio(f))}" loading="lazy" decoding="async"{" class=i" if f.endswith("svg") else ""}><div><b class="yy">{x["y"]}</b><h3>{E(x["t"])}</h3><p>{E(x["b"])}</p>'
                 f'<small>{_link(x["s"], "Джерело")}{f" · {by}" if by else ""}</small></div></li>')
    game = json.dumps([[x["y"], x["t"]] for x in Y], ensure_ascii=False, separators=(",", ":"))
    return (f'<article class="lead yg" id="yg" data-js hidden><b class="big">Що було раніше?</b><p aria-live="polite">Виберіть подію, яка сталася першою.</p><div class="qa"></div><script type="application/json">{game}</script></article>'
            f'<ol class="yrs" data-n="{FEWY}">{rows}</ol><button type="button" class="btn ysm" data-js hidden>Показати всі роки</button>\n')


def streets_html():
    out = ('<div class="stf" data-js hidden><input type="search" id="stq" placeholder="Назва вулиці, нова чи стара" aria-label="Пошук вулиці" autocomplete="off"></div>'
           '<p class="none" id="stn" hidden>Про цю вулицю ще не написали. Знаєте її історію? Розкажіть у чаті сусідів.</p>')
    for h, p, L in streets():
        out += f'<div class="stg"><h3>{E(h)}</h3><p>{E(p)}</p><div class="stl">' + "".join(
            f'<div class="st1"><b>{E(n)}</b>{f"<small>колись {E(o)}</small>" if o else ""}<p>{E(w)}</p></div>' for n, o, w, s in L) + f'</div><button type="button" class="btn stm" data-js hidden>Показати всі ({len(L)})</button></div>'
    names = {"unalib.ks.ua": "довідник обласної бібліотеки", "suspilne.media": "Суспільне Херсон", "www.ukrinform.ua": "Укрінформ", "uk.wikipedia.org": "Вікіпедія", "www.encyclopediaofukraine.com": "Енциклопедія України", "mycity.kherson.ua": "Моє місто", "kavun.city": "Кавун.City", "krai.lib.kherson.ua": "Краєзнавство Таврії", "most.ks.ua": "Мост", "grivna.ua": "Гривна", "pivdenukraine.com.ua": "Український південь", "en.wikipedia.org": "Вікіпедія (англійською)", "osvita.ua": "Освіта.ua", "euromaidanpress.com": "Euromaidan Press"}
    seen = {}
    for s in [s for g in streets() for *_, s in g[2]]:
        seen.setdefault(urllib.parse.urlparse(src(s)).netloc, s)      # one link a site is enough for people; the exact one of every line is in streets.txt
    return out + f'<p class="sts">Звідки знаємо: {", ".join(_link(s, names[h]) for h, s in seen.items())}.</p>\n'


TABS = [("roky", "📅 Херсон рік за роком", "Від заснування до наших днів.", "Роки", years_html, lambda: len(years())),
        ("vulytsi", "📌 Чому вулиця так зветься?", "Історія за табличкою на вашому будинку.", "Вулиці", streets_html, lambda: sum(len(x[2]) for x in streets()))]

CSS = """.yrs{list-style:none;margin:16px 0 0;padding:0;display:grid;gap:12px}.yrs li{position:relative;display:grid;grid-template-columns:96px minmax(0,1fr);gap:14px;align-items:center;margin:0;padding:12px;border-radius:18px;border:2px solid color-mix(in srgb,var(--c2) var(--edge),var(--line));background:var(--box);text-align:left}
.yrs img{width:96px;height:auto;border-radius:12px;background:var(--line)}.yrs img.i{height:96px;object-fit:contain;padding:12px;box-sizing:border-box;background:#fff;border:1px solid var(--line)}.yy{display:inline-block;margin-bottom:5px;padding:1px 12px;border-radius:12px;background:linear-gradient(135deg,var(--c),var(--c2));color:#fff;font-size:21px}
.yrs h3{margin:0;font-size:20px;line-height:1.25;text-wrap:balance}.yrs p{margin:4px 0;line-height:1.4;text-wrap:pretty}.yrs small{font-size:15px;color:var(--mute)}.yrs small a{color:inherit;line-height:1.9}
.ch>.yg{grid-column:1/-1;width:100%;box-sizing:border-box}.yg .qa{margin-top:12px}.yg .qa b{display:block;font-size:24px}.yg .btn{margin:12px auto 0}
.stf input{width:100%;box-sizing:border-box;min-height:56px;margin:12px 0 0;padding:8px 16px;border-radius:16px;border:2px solid var(--c2);background:var(--box);color:var(--ink);font:inherit;font-size:19px;text-align:center}
.stg h3{margin:22px 0 0}.stg>p{margin:4px 0 12px}.stl{display:grid;gap:10px}.st1{padding:14px;border-radius:18px;border:2px solid color-mix(in srgb,var(--c2) var(--edge),var(--line));background:var(--box)}.st1[hidden],.stg[hidden],.stm[hidden],.yrs li[hidden],.ysm[hidden]{display:none}.ch>.ysm{grid-column:1/-1;justify-self:center}.stm,.ysm{margin:12px auto 0}.sts{margin-top:20px;font-size:16px;color:var(--mute)}.sts a{color:inherit}.st1 b{display:block;font-size:21px;line-height:1.25}.st1 small{display:block;color:var(--mute);font-size:16px}.st1 p{margin:6px 0 0;text-wrap:balance}
@media(min-width:760px){.yrs,.stl{grid-template-columns:repeat(2,minmax(0,1fr))}.st1:last-child:nth-child(odd){grid-column:1/-1}.stf input{max-width:560px;display:block;margin-inline:auto}}
"""
JS = """;(function(){var g=document.getElementById('yg'),D=JSON.parse(g.querySelector('script').textContent),p=g.querySelector('p'),q=g.querySelector('.qa'),last='';
function ask(){var i,j;do{i=Math.floor(Math.random()*D.length);j=Math.floor(Math.random()*D.length)}while(i==j||D[i][0]==D[j][0]||last==Math.min(i,j)+'-'+Math.max(i,j));last=Math.min(i,j)+'-'+Math.max(i,j);p.textContent='Виберіть подію, яка сталася першою.';q.textContent='';var b=g.querySelector('.btn');if(b)b.remove();
[i,j].forEach(function(k,n){var e=document.createElement('button');e.type='button';e.textContent=D[k][1];e.onclick=function(){var ok=D[k][0]<D[n?i:j][0];[].forEach.call(q.children,function(c,m){var z=D[m?j:i],y=document.createElement('b');y.textContent=z[0];c.prepend(y);c.disabled=true;c.className=z[0]==Math.min(D[i][0],D[j][0])?'ok':c==e?'no':'x'});
p.textContent=ok?'Правильно!':'Не вгадали, але тепер знатимете.';var h=document.createElement('button');h.type='button';h.className='btn';h.textContent='Ще раз';h.onclick=ask;g.append(h)};q.append(e)})}ask();
var yl=document.querySelector('.yrs'),yb=document.querySelector('.ysm'),yn=+yl.dataset.n;function yf(a){[].forEach.call(yl.children,function(e,i){e.hidden=!a&&i>=yn});yb.hidden=a||yl.children.length<=yn}yb.onclick=function(){yf(true)};yf(false);
var s=document.getElementById('stq'),z=function(t){return t.toLowerCase().replace(/[’'ʼ]/g,'')},A=[].slice.call(document.querySelectorAll('.st1')),X=A.map(function(e){return z(e.querySelector('b').textContent+' '+((e.querySelector('small')||{}).textContent||'').replace('колись ',''))});
var G=[].slice.call(document.querySelectorAll('.stg'));function few(){G.forEach(function(g){var b=g.querySelector('.stm');[].forEach.call(g.querySelectorAll('.st1'),function(e,i){e.hidden=i>=6&&!g.dataset.a});b.hidden=!!g.dataset.a;g.hidden=false})}G.forEach(function(g){g.querySelector('.stm').onclick=function(){g.dataset.a=1;few()}});few();
s.oninput=function(){var v=z(s.value).replace(/(^|\\s)(вул(иця|\\.)?|пров(улок|\\.)?|просп(ект|\\.)?)(?=\\s|$)/g,' ').trim(),n=0;if(!v){few();document.getElementById('stn').hidden=true;return}A.forEach(function(e,i){e.hidden=X[i].indexOf(v)<0;n+=!e.hidden});document.querySelectorAll('.stg').forEach(function(d){d.querySelector('.stm').hidden=true;d.hidden=!d.querySelector('.st1:not([hidden])')});document.getElementById('stn').hidden=!!n}})();"""
