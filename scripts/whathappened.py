"""«Що сталося?» on telefony.html (01.01.2027): one tap on the trouble, and there is what to do and one big button to call.
The steps are those of the bot (helpme.CASES), so a correction there corrects the page too; the numbers come from the lists of index.html."""
import html
import re

import helpme

E = html.escape
# case of helpme, icon, name on the button, the numbers in the order to call: (list of phones(), beginning of the name)
CASES = [("pohano", "🚑", "Людині погано", [("sos", "Швидка")]),
         ("zapah", "🔥", "Запах газу", [("sos", "Запах газу")]),
         ("voda", "💧", "Немає води", [("city", "Водоканал")]),
         ("truba", "🛠️", "Затопило", [("city", "Водоканал"), ("city", "Тепло")]),
         ("lift", "🛗", "Ліфт", [("city", "Херсонліфт")]),
         ("providi", "🔌", "Обірвало провід", [("power", "Херсонобленерго"), ("sos", "Пожежна")]),
         ("predmet", "⚠️", "Підозрілий предмет", [("sos", "Пожежна"), ("sos", "Єдиний")]),
         ("shahrai", "💳", "Шахраї, картка", [("sos", "Поліція")])]

# the page with all about it
MORE = {"zapah": ("haz.html", "Усе про газ"), "voda": ("voda.html", "Усе про воду"), "truba": ("voda.html", "Усе про воду"), "lift": ("lift.html", "Усе про ліфт"), "providi": ("svitlo.html", "Усе про світло")}


def steps(k):
    num = {"101": "101", "102": "102", "103": "103", "104": "104", "112": "112"}
    return "".join("<li>" + re.sub(r"<b>(\d{3})</b>", lambda m: f'<a href="tel:{m[1]}"><b>{m[1]}</b></a>' if m[1] in num else m[0], x) + "</li>" for x in helpme.CASES[k]["do"] if "Сюди й у чати" not in x)


def body(ph):
    import city_pages as c
    pick, cards = "", ""
    for k, i, name, tels in CASES:
        pick += f'<button type="button" class="box" data-v="{k}" aria-pressed="false"><span class="ico">{i}</span><b>{E(name)}</b></button>'
        rows = "".join(c.tel(*x) for lst, n in tels for x in [y for y in ph[lst] if y[0].startswith(n)][:1])
        extra = '<div class="row"><a href="#t7">Телефони банків</a></div>' if k == "shahrai" else f'<a class="all" href="{MORE[k][0]}">{MORE[k][1]}</a>' if k in MORE else ""
        cards += f'<article class="way" id="{k}"><h3>{E(name)}</h3><ol class="stp1">{steps(k)}</ol>{rows}{extra}</article>'
    return (f'<section data-js hidden><h2 id="shcho">Що сталося?</h2><p>Натисніть, і побачите, що робити.</p><div class="g2 wh">{pick}</div><div aria-live="polite">{cards}</div></section>')


CSS = """.wh .box{min-height:112px}.stp1{list-style:none;counter-reset:s;margin:10px 0 14px!important;padding:0;text-align:left}.stp1 li{counter-increment:s;position:relative;padding:7px 0 7px 46px;min-height:34px;line-height:1.35;text-wrap:wrap}.stp1 li::before{content:counter(s);position:absolute;left:0;top:5px;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(135deg,var(--c2),var(--c));color:#fff;font-weight:700;font-size:18px}
.way .all{position:relative;display:flex;align-items:center;justify-content:center;min-height:60px;margin-top:12px;padding:8px 52px;border-radius:14px;background:linear-gradient(135deg,var(--c),var(--c2));color:#fff;font-size:20px;font-weight:700;text-decoration:none}.way .all::after{content:"";position:absolute;right:11px;width:32px;height:32px;border-radius:50%;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23fff' stroke-width='3.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M9.500 6l6 6-6 6'/%3E%3C/svg%3E") 50%/21px no-repeat,#ffffff38}
.way{scroll-margin-top:12px}.way h3{font-size:22px;margin:0 0 4px}@media(min-width:620px){.wh{grid-template-columns:repeat(4,minmax(0,1fr))}}
"""
JS = """(function(){var B=[].slice.call(document.querySelectorAll('.wh [data-v]')),C=[].slice.call(document.querySelectorAll('.way'));
function r(v,go){B.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.v==v)});C.forEach(function(e){e.hidden=e.id!=v;if(!e.hidden&&go){e.classList.remove('pop');void e.offsetWidth;e.classList.add('pop');e.scrollIntoView({block:'nearest',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}})}
B.forEach(function(b){b.onclick=function(){r(b.getAttribute('aria-pressed')=='true'?'':b.dataset.v,1)}});var h=function(){var v=location.hash.slice(1);r(B.some(function(b){return b.dataset.v==v})?v:'',1)};addEventListener('hashchange',h);h()})();"""
