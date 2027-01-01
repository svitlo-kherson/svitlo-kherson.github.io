"""«Вибери свій випадок, ось кроки й телефони» (01.01.2027, the owner: «может и для воды и газа сделаем»): the chooser shared by voda.html, haz.html and teplo.html,
and the facts about water and gas. The answers of the bot (helpme.py) take the steps from here too.

Never here: addresses of places where water is given out (told by phone), what was damaged and where.
Sources, read on CHECKED: gaz.kherson.ua (contacts, memo of 04.11.2026, readings 25.12.2026, no apps 26.11.2026), ХМВА (phones of the water company, water given out — by the contact centre)."""
import html

CHECKED = "2027-01-01"
E = html.escape
GAS2 = ("Херсонгаз: аварійна", "другий номер, цілодобово, є Viber", "+380504949224", "050 494 92 24")
GASFIX = ("Херсонгаз: ремонт", "плита, котел, пн–пт 8:00–15:00", "+380503154583", "050 315 45 83")
GASBILL = ("Херсонгаз: показники й рахунок", "пн–пт 8:00–15:00", "+380504943037", "050 494 30 37")
GASCAB, GASVB = "http://gaz.ukrcom.kherson.ua:8080/abonent/", "viber://pa?chatURI=khersongaz"
GAS_SRC = [("Херсонгаз, телефони", "https://gaz.kherson.ua/?page_id=371"), ("Херсонгаз, безпека", "https://gaz.kherson.ua/?p=7464"), ("Херсонгаз, показники", "https://gaz.kherson.ua/?p=7545")]
WATER_SRC = [("ХМВА, телефони водоканалу", "https://t.me/kherson_miskrada/85740"), ("ХМВА, роздача води", "https://t.me/kherson_miskrada/82171")]

CSS = """.stp1{list-style:none;counter-reset:s;margin:10px 0 14px!important;padding:0;text-align:left}.stp1 li{counter-increment:s;position:relative;padding:7px 0 7px 46px;min-height:34px;line-height:1.35}.stp1 li::before{content:counter(s);position:absolute;left:0;top:5px;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(135deg,var(--c2),var(--c));color:#fff;font-weight:700;font-size:18px}
.way h3{font-size:22px;margin:0 0 4px;text-wrap:balance}.hot{border:2px solid #cf4a3c}"""

# the chosen case is the only one shown; without the script all of them are; voda.html#teche opens its case at once
JS = """(function(){var B=[].slice.call(document.querySelectorAll('[data-v]')),C=[].slice.call(document.querySelectorAll('.way'));
function r(v){B.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.v==v)});C.forEach(function(e){e.hidden=e.id!=v})}
B.forEach(function(b){b.onclick=function(){r(b.getAttribute('aria-pressed')=='true'?'':b.dataset.v)}});
var h=function(){var v=location.hash.slice(1),b=B.filter(function(x){return x.dataset.v==v})[0];if(b){r(v);b.scrollIntoView({block:'center'})}else r('')};addEventListener('hashchange',h);h()})();"""


def steps(*xs):
    return '<ol class="stp1">' + "".join(f"<li>{x}</li>" for x in xs) + "</ol>"


def choose(ways):
    """ways: (id, icon, button, its small line, heading, html of the steps, html of the phones)."""
    pick = "".join(f'<button type="button" class="box" data-v="{k}" aria-pressed="false"><span class="ico">{i}</span><span><b>{E(b)}</b> <small>{E(s)}</small></span></button>' for k, i, b, s, *_ in ways)
    cards = "".join(f'<article class="way" id="{k}"><p class="when">{E(b)}{"," if s.startswith(("у сусідів", "немає")) else ""} {E(s)}</p><h3>{E(h)}</h3>{t}{p}</article>' for k, _, b, s, h, t, p in ways)
    return f'<h2>Що у вас?</h2><p>Натисніть, і побачите, що робити.</p>\n<div class="g2" data-js hidden>{pick}</div>\n{cards}'


def sources(src, checked=CHECKED):
    import city_pages as c
    return f'<p class="when">Перевірено {c.day(checked)} {checked[:4]} · ' + "&nbsp;· ".join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(n)}</a>' for n, u in src) + "</p>"


def centre(ph, note):
    import city_pages as c
    return c.tel("Контакт-центр", note, *next(x[2:] for x in ph["city"] if x[0] == "Херсонська ОВА"))


def water(ph):
    import city_pages as c
    sos = c.rows(ph["city"], "Водоканал").replace("аварія, немає води", "аварійна, цілодобово")
    osbb = "<p>Номер ОСББ чи керуючої компанії є на платіжці.</p>"
    return choose([
        ("budynok", "🚱", "Немає води", "в усьому будинку", "Телефонуйте у водоканал",
         steps("Спитайте сусідів, чи в них так само.", "Телефонуйте й назвіть адресу. Спитайте, коли дадуть воду.", "Закрийте крани, щоб не залити сусідів.", "Потрібна питна вода? Де її роздають безкоштовно, скажуть у контакт-центрі."), sos + centre(ph, "де набрати питної води")),
        ("sami", "🔧", "Немає води", "тільки в мене", "Перевірте свій кран на стояку",
         steps("Перевірте, чи відкритий кран на трубі у квартирі.", "Відкритий, а води немає? Скажіть в ОСББ або керуючій компанії.", "Приватний будинок? Телефонуйте у водоканал."), osbb + sos),
        ("teche", "💧", "Тече труба", "або затопило", "Спершу перекрийте воду",
         steps("Перекрийте кран на трубі у квартирі. Не виходить? Кран на стояку, він зазвичай у підвалі.", "Вода біля розеток? Вимкніть світло на лічильнику, але не торкайтеся його мокрими руками.", "У під’їзді чи підвалі: телефонуйте в ОСББ або керуючу компанію.", "На вулиці: телефонуйте у водоканал.", "Сфотографуйте, що залито: знадобиться для акта."), osbb + sos),
        ("kanal", "🟤", "Каналізація", "забилася", "Не лийте воду",
         steps("Не користуйтеся водою й туалетом, скажіть сусідам.", "Забилося у квартирі чи під’їзді: телефонуйте в ОСББ або керуючу компанію.", "На вулиці або в приватному будинку: телефонуйте у водоканал."), osbb + sos)])


def gas(nj, today, ph):
    import city_pages as c
    news, h104 = c.latest(nj, "gas"), c.rows(ph["sos"], "Запах газу").replace("Запах газу", "Газова служба").replace("екстрена", "безкоштовно, цілодобово")
    sos = h104 + c.rows(ph["city"], "Херсонгаз").replace("аварія газу, цілодобово", "аварійна, цілодобово, є Viber") + c.tel(*GAS2)
    ways = choose([
        ("budynok", "🏠", "Немає газу", "в усьому будинку", "Закрийте крани й телефонуйте",
         steps("Закрийте крани на плиті, котлі й колонці.", "Спитайте сусідів, чи в них так само.", "Телефонуйте й назвіть адресу. Спитайте, коли дадуть газ.", "Газ з’явився? Провітріть кухню і лише тоді запалюйте."), sos),
        ("sami", "🔥", "Немає газу", "тільки в мене", "Перевірте кран і телефонуйте",
         steps("Перевірте, чи відкритий кран на трубі перед плитою.", "Відкритий, а газу немає? Закрийте його й телефонуйте.", "Самі нічого не розкручуйте."), sos),
        ("plyta", "🔧", "Плита чи котел", "погано працює", "Викличте майстра",
         steps("Вимкніть прилад і закрийте кран перед ним.", "Телефонуйте в Херсонгаз і домовтеся про ремонт.", "Самі не ремонтуйте й не міняйте: це заборонено й небезпечно."), c.tel(*GASFIX)),
        ("pokaz", "🔢", "Показники", "й рахунок", "Передайте з 1 до 5 числа",
         steps("Запишіть цифри з лічильника 1 числа.", f'Передайте їх у <a href="{GASCAB}" target="_blank" rel="noopener">кабінеті</a> (можна без реєстрації), у <a href="{GASVB}">боті Viber</a> або телефоном.', "Питання про рахунок? Телефонуйте після 7 числа: до того беруть лише показники.", "Ходити нікуди не треба: особистого прийому немає."), c.tel(*GASBILL))])
    return (f'<article class="lead hot"><span class="ico">👃</span><b class="big">Чуєте запах газу?</b><p>Закрийте кран. Відчиніть вікна. Не вмикайте й не вимикайте світло, не запалюйте вогню. Виведіть усіх надвір і звідти телефонуйте <a href="tel:104"><b>104</b></a>.</p></article>\n' +
            (c.post_card(news, "Новина про газ") if news else "") + ways + f"""
<h2 id="bezpeka">З газом безпечно</h2><p>Чотири прості речі.</p>
{c.tiles([("🪟", "Відчиніть кватирку", "коли горить газ"), ("🏠", "Не грійтеся плитою", "можна отруїтися"), ("🛏️", "Не лишайте без нагляду", "увімкнену плиту"), ("👶", "Не для малих дітей", "не давайте їм вмикати газ")], "g2 w4")}
<article class="lead bad"><span class="ico">⚠️</span><b class="big">Болить голова, нудить, паморочиться?</b><p>Це може бути чадний газ, він без запаху. Вимкніть прилад, відчиніть вікна, вийдіть надвір. Телефонуйте <a href="tel:103"><b>103</b></a> і <a href="tel:104"><b>104</b></a>.</p></article>
<article class="lead"><span class="ico">📱</span><b class="big">Застосунку в Херсонгазу немає</b><p>Про це повідомило саме підприємство. Не вводьте свої дані в чужих застосунках.</p></article>
<h2 id="inshe">Ще про газ</h2><p>Ціна й тепло вдома.</p>
<div class="g2"><a class="box" href="taryfy.html"><span class="ico">💵</span><b>Скільки коштує газ</b><small>і доставка</small></a><a class="box" href="teplo.html"><span class="ico">♨️</span><b>Холодно вдома</b><small>куди дзвонити</small></a></div>
""" + sources(GAS_SRC))


SITE = "https://svitlo-kherson.github.io/"
BOT = {      # the steps of the bot's answers
    "voda": ["<b>Немає в усьому будинку?</b> Телефонуйте у водоканал, аварійна цілодобова.", "<b>Немає тільки у вас?</b> Перевірте свій кран на стояку, далі ОСББ або керуюча компанія.",
             "<b>Потрібна питна вода?</b> Де її роздають безкоштовно, скажуть у контакт-центрі <b>0 800 101 102</b>.", "Закрийте крани, щоб не залити сусідів, коли воду дадуть.", "Перша вода буде каламутна: злийте її. Для пиття кип’ятіть."],
    "haz": ["Закрийте крани на плиті, котлі й колонці.", "<b>Немає в усьому будинку?</b> Телефонуйте <b>104</b> або в Херсонгаз, цілодобово.", "<b>Немає тільки у вас?</b> Перевірте кран перед плитою. Відкритий, а газу немає: закрийте й телефонуйте. Самі нічого не розкручуйте.",
            "Газ з’явився? Провітріть кухню і лише тоді запалюйте.", "<b>Чуєте запах?</b> Не вмикайте світла, усі надвір, звідти <b>104</b>."],
    "hazpokaz": ["Передавайте показники з <b>1 до 5 числа</b> кожного місяця.", f'В інтернеті: <a href="{GASCAB}">кабінет Херсонгазу</a>, можна без реєстрації.', "У Viber: бот Херсонгазу, посилання є на нашій сторінці.", "Питання про рахунок? Телефонуйте після 7 числа: до того беруть лише показники.",
                 "Застосунку для телефону в Херсонгазу немає: не вводьте свої дані в чужих."]}


def more(x):
    return (x[0], x[1], x[3])
