"""«Скільки з’їдає прилад» on taryfy.html (01.01.2027): tap a device, set how long it works, see hryvnias for a day and a month.
The energy is typical, not exact: a heater of 2 kW, 10 litres of water from 15 to 60° ≈ 0.5 kWh, a litre of boiling water ≈ 0.1 kWh. The page says so.
The price is the ordinary one from tariffs.json, so it changes by itself."""
import html

E = html.escape
# key, icon, name, note, kWh for one unit, units for a day by default, step, max, days the units are for, caption
D = [("heater", "♨️", "Обігрівач", "2 кіловати", 2, 5, 1, 24, 1, "Годин на день"),
     ("boiler", "💧", "Бойлер", "гаряча вода", .05, 50, 10, 300, 1, "Літрів гарячої води на день"),
     ("kettle", "🫖", "Чайник", "окріп", .1, 3, 1, 20, 1, "Літрів окропу на день"),
     ("wash", "🧺", "Пралка", "тепла вода", 1, 3, 1, 14, 7, "Прань на тиждень"),
     ("fridge", "🧊", "Холодильник", "працює завжди", 1, 1, 1, 3, 1, "Скільки холодильників"),
     ("tv", "📺", "Телевізор", "100 ватів", .1, 4, 1, 24, 1, "Годин на день"),
     ("old", "🔆", "Стара лампа", "75 ватів", .075, 6, 1, 24, 1, "Годин на день"),
     ("led", "💡", "LED-лампа", "10 ватів", .01, 6, 1, 24, 1, "Годин на день")]


def body():
    b = "".join(f'<button type="button" class="box" data-d="{i}" aria-pressed="false"><span class="ico">{x[1]}</span><b>{E(x[2])}</b><small>{E(x[3])}</small></button>' for i, x in enumerate(D))
    return f"""<section id="prylady" data-js hidden><h2>Скільки з’їдає прилад?</h2><p>Виберіть прилад і скільки він працює.</p>
<div class="g2 w4 dv">{b}</div>
<article class="dvr"><p id="dq"></p><div class="stp"><button type="button" data-n="-1" aria-label="Менше">−</button><output id="dn"></output><button type="button" data-n="1" aria-label="Більше">+</button></div>
<ul class="tr"><li><span>На день</span><b id="dd"></b></li><li><span>На місяць</span><b id="dm"></b></li></ul><p class="dcmp" id="dc" aria-live="polite"></p>
<p class="when">Приблизно, за звичайною ціною. Потужність свого приладу шукайте на його наклейці.</p></article></section>
"""


CSS = """.dv .box{gap:5px}.dv [aria-pressed=true] .ico{background:#ffffff33}.dvr p{margin:0;font-weight:600}.dvr .stp{display:grid;grid-template-columns:60px 84px 60px;justify-content:center;align-items:center;gap:14px;margin:10px 0 14px}.dvr .stp button{min-height:56px;border-radius:14px;border:2px solid var(--line);background:var(--bg);color:var(--link);font:inherit;font-size:30px;font-weight:700;line-height:1;cursor:pointer}.dvr output{font-size:32px;font-weight:700}
.dvr .tr{grid-template-columns:repeat(2,minmax(0,1fr))}.dvr .tr b{white-space:nowrap;font-size:25px!important}.big .dvr .tr b{font-size:19px!important}.dvr .dcmp{margin-top:14px;text-wrap:balance}.dvr .when{font-weight:400}
"""


def js(price):
    import json
    return """(function(){var P=%s,D=%s,i=0,n=0,$=function(x){return document.getElementById(x)},B=[].slice.call(document.querySelectorAll('[data-d]')),
g=function(x){return x.toFixed(x<100?2:0).replace('.',',').replace(/\\B(?=(\\d{3})+(,|$))/g,'\\u00a0')+'\\u00a0₴'},w=function(n,a,b,c){var x=n%%100,y=n%%10;return n+' '+(x>10&&x<20?c:y==1?a:y>1&&y<5?b:c)};
function r(){var d=D[i],k=d[1]*n/d[5],m=k*30,h=m/.01,t;B.forEach(function(b,j){b.setAttribute('aria-pressed',j==i)});$('dq').textContent=d[6];$('dn').textContent=n;$('dd').textContent=g(k*P);$('dm').textContent=g(m*P);
if(d[0]=='led')t='Стара лампа на 75 ватів за той самий час з’їла б '+g(m*7.5*P)+' на місяць.';else if(d[0]=='old')t='LED-лампа за той самий час коштувала б '+g(m/7.5*P)+' на місяць.';
else{var y=h/8760;t='На ці гроші LED-лампа світила б без перерви '+(y>=1.5?w(Math.round(y),'рік','роки','років'):w(Math.max(1,Math.round(h/24)),'день','дні','днів'))+'.'}$('dc').textContent=t}
B.forEach(function(b,j){b.onclick=function(){i=j;n=D[i][2];r();document.querySelector('.dvr').scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}});document.querySelectorAll('.dvr .stp button').forEach(function(b){b.onclick=function(){var d=D[i];n=Math.max(d[3],Math.min(d[4],n+b.dataset.n*d[3]));r()}});n=D[0][2];r()})();""" % (
        json.dumps(price), json.dumps([[x[0], x[4], x[5], x[6], x[7], x[8], x[9]] for x in D], ensure_ascii=False))
