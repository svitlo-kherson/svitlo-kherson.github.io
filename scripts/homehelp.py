"""«Вибери свій випадок, ось кроки й телефони» (01.01.2027, the owner: «может и для воды и газа сделаем»): the chooser shared by voda.html, haz.html, teplo.html, svitlo.html and lift.html,
and the facts about water, gas, light and the lift. The answers of the bot (helpme.py) take the steps from here too.

Never here: addresses of places where water is given out (told by phone), what was damaged and where.
Sources, read on CHECKED: gaz.kherson.ua (contacts, memo of 04.11.2026, readings 25.12.2026, no apps 26.11.2026), ХМВА (phones of the water company, water given out — by the contact centre)."""
import html

import play

CHECKED = "2027-01-01"
E = html.escape
GAS2 = ("Херсонгаз: аварійна", "другий номер, цілодобово, є Viber", "+380504949224", "050 494 92 24")
GASFIX = ("Херсонгаз: ремонт", "плита, котел, пн–пт 8:00–15:00", "+380503154583", "050 315 45 83")
GASBILL = ("Херсонгаз: показники й рахунок", "пн–пт 8:00–15:00", "+380504943037", "050 494 30 37")
GASCAB, GASVB = "http://gaz.ukrcom.kherson.ua:8080/abonent/", "viber://pa?chatURI=khersongaz"
GAS_SRC = [("Херсонгаз, телефони", "https://gaz.kherson.ua/?page_id=371"), ("Херсонгаз, безпека", "https://gaz.kherson.ua/?p=7464"), ("Херсонгаз, показники", "https://gaz.kherson.ua/?p=7545")]
WATER_SRC = [("ХМВА, телефони водоканалу", "https://t.me/kherson_miskrada/85740"), ("ХМВА, роздача води", "https://t.me/kherson_miskrada/82171")]

# the sign «this can be tapped» (01.01, the owner did not see that the tiles open): a filled circle with an arrow. Down: opens here; right: another page. The same one on the main page (.cs, .go2)
ARROW = "url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%23fff' stroke-width='3.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M6 9.500l6 6 6-6'/%3E%3C/svg%3E\")"
CSS = """.stp1{list-style:none;counter-reset:s;margin:10px 0 14px!important;padding:0;text-align:left}.fold .stp1{display:block}.stp1 li,.fold .stp1 li{counter-increment:s;position:relative;padding:7px 0 7px 46px;min-height:34px;line-height:1.35;background:none}.stp1 li::before{content:counter(s);position:absolute;left:0;top:5px;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(135deg,var(--c2),var(--c));color:#fff;font-weight:700;font-size:18px}
.case h3{font-size:22px;margin:0 0 4px;text-wrap:balance}.hot{border:2px solid #cf4a3c}.fold.case{border-color:color-mix(in srgb,var(--c2) 55%,var(--line))}.fold.case>summary{min-height:72px;cursor:pointer}.case .ico{width:46px;height:46px;font-size:25px}
.fold.case>summary::after,.fold.case[open]>summary::after{width:34px;height:34px;margin:0 6px;border:0;border-radius:50%;background:""" + ARROW + """ 50%/22px no-repeat,linear-gradient(135deg,var(--c2),var(--c));transform:none}.fold.case[open]>summary::after{transform:rotate(180deg)}
nav.toc{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px;margin:14px 0 4px}.toc b{grid-column:1/-1;text-align:center}nav.toc:not(.x) a:last-child:nth-child(odd){grid-column:auto}nav.toc:not(.x) a:last-child:nth-child(even){grid-column:1/-1}.toc a{display:flex;align-items:center;justify-content:center;text-align:center;min-height:46px;padding:4px 14px;border-radius:999px;border:2px solid color-mix(in srgb,var(--c2) 55%,var(--line));background:var(--card);color:var(--ink);font-size:17px;font-weight:700;text-decoration:none}
main h2[id]{scroll-margin-top:12px}"""

# every case opens by itself without the script; with it only one is open at a time, and voda.html#teche opens its case at once
JS = """(function(){var C=[].slice.call(document.querySelectorAll('.case'));
C.forEach(function(e){e.addEventListener('toggle',function(){if(e.open)C.forEach(function(x){if(x!=e)x.open=false})})});
var h=function(){var v=location.hash.slice(1),e=C.filter(function(x){return x.id==v})[0];if(e){e.open=true;setTimeout(function(){e.scrollIntoView({block:'start'})},60)}};addEventListener('hashchange',h);h()})();"""


def steps(*xs):
    return '<ol class="stp1">' + "".join(f"<li>{x}</li>" for x in xs) + "</ol>"


def choose(ways):
    """ways: (id, icon, name, its small line, heading, html of the steps, html of the phones)."""
    return '<h2 id="shcho">Що у вас?</h2><p>Натисніть на своє: відкриються кроки й телефони.</p>\n' + "\n".join(
        f'<details class="fold case" id="{k}"><summary><span class="ico">{i}</span><span><b>{E(b)}</b><small>{E(s)}</small></span></summary><div class="in"><h3>{E(h)}</h3>{t}{p}</div></details>' for k, i, b, s, h, t, p in ways)


def toc(*xs):
    """What is on the page: (address, words)."""
    return '<nav class="toc" aria-label="Що є на сторінці"><b>Швидкий перехід:</b>' + "".join(f'<a href="{E(u)}">{E(t)}</a>' for u, t in xs) + "</nav>\n"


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
            (c.post_card(news, "Новина про газ") if news else "") + toc(("#shcho", "Що робити"), ("#pokaz", "Показники"), ("#bezpeka", "Безпека"), ("taryfy.html", "Ціна")) + ways + play.block("haz") + f"""
<h2 id="bezpeka">З газом безпечно</h2><p>Чотири прості речі.</p>
{c.tiles([("🪟", "Відчиніть кватирку", "коли горить газ"), ("🏠", "Не грійтеся плитою", "можна отруїтися"), ("🛏️", "Не лишайте без нагляду", "увімкнену плиту"), ("👶", "Не для малих дітей", "не давайте їм вмикати газ")], "g2 w4")}
<article class="lead bad"><span class="ico">⚠️</span><b class="big">Болить голова, нудить, паморочиться?</b><p>Це може бути чадний газ, він без запаху. Вимкніть прилад, відчиніть вікна, вийдіть надвір. Телефонуйте <a href="tel:103"><b>103</b></a> і <a href="tel:104"><b>104</b></a>.</p></article>
<article class="lead"><span class="ico">📱</span><b class="big">Застосунку в Херсонгазу немає</b><p>Про це повідомило саме підприємство. Не вводьте свої дані в чужих застосунках.</p></article>
<h2 id="inshe">Ще про газ</h2><p>Ціна й тепло вдома.</p>
<div class="g2"><a class="box" href="taryfy.html"><span class="ico">💵</span><b>Скільки коштує газ</b><small>і доставка</small></a><a class="box" href="teplo.html"><span class="ico">♨️</span><b>Холодно вдома</b><small>куди дзвонити</small></a></div>
""" + sources(GAS_SRC))


KSOE = "Херсонобленерго"
HOEK = [("ХОЕК: показники й рахунок", "кол-центр", "+380632716987", "063 271 69 87"), ("ХОЕК: показники й рахунок", "кол-центр, другий номер", "+380952852491", "095 285 24 91")]
HOEKCAB, HOEKBOT = "https://khoek.ks.ua/cabinet/loginpersonal", "https://t.me/OndoOnlineBot"
WIRE_SRC = ("Волиньобленерго, обірваний провід", "https://energy.volyn.ua/pro-tovarystvo/okhorona-pratsi/!files/lep-and-avto.pdf")
LIGHT_SRC = [("ДСНС, техніка й напруга", "https://www.kmu.gov.ua/news/rekomendaciyi-dsns-yak-vberegtisya-pid-chas-avarijnih-vidklyuchen-elektroenergiyi-ta-zberegti-majno"), WIRE_SRC, ("ХОЕК, показники", "https://t.me/khoek_ks_ua")]
LIFT_SRC = [("КМДА, пам’ятка про ліфт", "https://zn.ua/ukr/UKRAINE/zupinka-lifta-shcho-robiti-pri-zupintsi-kabini.html")]


def light(ph):
    import city_pages as c
    sos = c.rows(ph["power"]) + c.rows(ph["city"], "Лінія")
    osbb = "<p>Номер ОСББ чи керуючої компанії є на платіжці.</p>"
    ways = choose([
        ("budynok", "🏠", "Немає світла", "в усьому будинку", "Спершу гляньте графік",
         steps('<a href="./">Впишіть адресу на головній</a>: побачите, чи це за графіком і коли дадуть.', "Не за графіком? Спитайте сусідів, чи в них так само.", "Телефонуйте й назвіть адресу. Зайнято? Є лінія «Струм», 1549.", "Вийміть техніку з розеток, залиште одну лампу."), sos),
        ("sami", "🔧", "Немає світла", "тільки в мене", "Перевірте автомати біля лічильника",
         steps("Автомат це перемикач біля лічильника. Гляньте, чи якийсь не опустився.", "Опустився? Вийміть усе з розеток і сухою рукою підніміть його один раз.", "Знову вибило або пахне горілим? Більше не вмикайте, кличте електрика.", "Автомати на місці, а світла немає? У квартирі: ОСББ або керуюча компанія. У приватному будинку: Херсонобленерго."), osbb + sos),
        ("napruha", "💡", "Світло блимає", "або скаче напруга", "Вийміть техніку з розеток",
         steps("Вийміть із розеток холодильник, телевізор, комп’ютер і пральну машину. Залиште одну лампу.", "У сусідів так само? Телефонуйте в Херсонобленерго.", "Тільки у вас? Кличте електрика.", 'Іскрить або пахне горілим? Вимкніть автомат біля лічильника. Горить: <a href="tel:101"><b>101</b></a>.', "Світло стало рівним? Зачекайте пів години й вмикайте техніку по черзі."), sos),
        ("provid", "⚠️", "Обірваний провід", "лежить, висить або іскрить", "Не підходьте ближче ніж на 8 метрів",
         steps("Зупиніться. Нічого не торкайтеся, навіть палицею.", "Провід уже поруч? Відходьте дрібними кроками, не відриваючи ніг від землі й одну від одної.", "Попередьте людей, заберіть дітей і тварин.", "Телефонуйте й скажіть, де саме.", 'Когось ударило струмом? Не торкайтеся людини біля проводу. Телефонуйте <a href="tel:112"><b>112</b></a>.'), sos + c.rows(ph["sos"], "Єдиний")),
        ("pokaz", "🔢", "Показники", "й рахунок", "Передайте з 30 до 3 числа",
         steps("Запишіть цифри з лічильника до коми. Двозонний: день і ніч окремо.", f'Передайте їх у <a href="{HOEKCAB}" target="_blank" rel="noopener">кабінеті ХОЕК</a> або в <a href="{HOEKBOT}" target="_blank" rel="noopener">боті Telegram</a>.', "Рахунки веде ХОЕК (тепер «ONDO»), а не Херсонобленерго. Не згодні з боргом? Телефонуйте туди."), "".join(c.tel(*x) for x in HOEK))])
    return ('<article class="lead hot"><span class="ico">⚠️</span><b class="big">Бачите обірваний провід?</b><p>Не підходьте ближче ніж на 8 метрів: земля поруч теж б’є струмом. Відведіть дітей і тварин. Горить або є постраждалі: <a href="tel:112"><b>112</b></a>.</p></article>\n' +
            toc(("./", "Мій графік"), ("#shcho", "Що робити"), ("#pokaz", "Показники"), ("#volty", "Напруга"), ("#temno", "Без світла"), ("taryfy.html", "Ціна")) + ways + play.block("svitlo") + f"""
<h2 id="volty">Яка напруга нормальна?</h2><p>Потягніть повзунок. Удома її показує реле напруги або вольтметр.</p>
{play.VOLT}
<div id="volt4">{c.tiles([("💡", "207–253 вольти", "норма, вмикайте все"), ("⚠️", "190–207 вольтів", "світло й телефон можна, холодильник краще ні"), ("🛑", "Нижче 190", "вимкніть усе, що з мотором: він може згоріти"), ("🛑", "Вище 253", "вийміть із розеток електроніку")], "g2 w4")}</div>
<h2 id="temno">Коли світла немає</h2><p>Чотири прості речі.</p>
{c.tiles([("🔋", "Заряджайте", "телефон і павербанк, поки світло є"), ("🔦", "Ліхтарик", "тримайте під рукою"), ("🧊", "Холодильник", "відчиняйте рідше"), ("💧", "Вода", "наберіть про запас")], "g2 w4")}
<article class="lead bad"><span class="ico">⚠️</span><b class="big">Генератор тільки надворі</b><p>Далі 6 метрів від вікон і дверей. У кімнаті, на балконі чи в підвалі від нього можна отруїтися.</p></article>
<h2 id="inshe">Ще про світло</h2><p>Графік, ціна й рахунок.</p>
<div class="g2"><a class="box" href="./"><span class="ico">📅</span><b>Мій графік</b><small>за адресою</small></a><a class="box" href="taryfy.html"><span class="ico">💵</span><b>Скільки коштує</b><small>і калькулятор</small></a></div>
""" + sources(LIGHT_SRC))


def lift(ph):
    import city_pages as c
    sos = c.rows(ph["city"], "Херсонліфт") + c.rows(ph["sos"], "Єдиний")
    ways = choose([
        ("kabina", "🛗", "Я в кабіні", "ліфт зупинився", "Кличте допомогу й чекайте",
         steps("Натисніть кнопку виклику в кабіні.", "Не відповідають? Телефонуйте в Херсонліфт: адреса, під’їзд, скільки вас.", "Не додзвонилися? Телефонуйте <a href=\"tel:112\"><b>112</b></a>.", "Немає зв’язку? Стукайте й кличте, щоб подзвонили сусіди.", "Не відчиняйте дверей, не стрибайте, не вилазьте самі.", "Жарко? Розстебніться й сядьте, витягніть ноги."), sos),
        ("inshyi", "🤝", "Хтось застряг", "чую стук або крик", "Подзвоніть замість людини",
         steps("Крикніть, що ви чуєте. Спитайте, скільки там людей і чи всім добре.", "Телефонуйте в Херсонліфт: адреса, під’їзд, поверх.", "Не додзвонилися? Телефонуйте <a href=\"tel:112\"><b>112</b></a>.", "Не відчиняйте дверей і не витягуйте людину: це небезпечно для життя.", "Будьте поруч і розмовляйте, поки їдуть."), sos),
        ("stoit", "🔧", "Ліфт не працює", "у кабіні нікого", "Спершу перевірте світло",
         steps("Гляньте, чи є світло в під’їзді. Немає? Ліфт запрацює, коли його дадуть.", "Світло є? Скажіть в ОСББ або керуючій компанії.", "Можна подзвонити й у Херсонліфт: назвіть адресу й під’їзд."), "<p>Номер ОСББ чи керуючої компанії є на платіжці.</p>" + c.rows(ph["city"], "Херсонліфт"))])
    return ('<article class="lead hot"><span class="ico">🛗</span><b class="big">Застрягли в ліфті?</b><p>Лишайтеся в кабіні. Не відчиняйте дверей силою. Комусь погано: <a href="tel:103"><b>103</b></a>.</p></article>\n' +
            toc(("#shcho", "Що робити"), ("#hra", "Спробувати"), ("#pered", "Щоб не застрягти"), ("./", "Графік світла")) + ways + play.block("lift") + f"""
<h2 id="pered">Щоб не застрягти</h2><p>Чотири прості речі.</p>
{c.tiles([("📅", "Гляньте графік", "за пів години до відключення йдіть сходами"), ("📱", "Телефон із собою", "заряджений"), ("👶", "Дитина", "сама хай не їде, коли вимикають світло"), ("⚠️", "Тривога", "спускайтеся сходами")], "g2 w4")}
<h2 id="inshe">Ще корисне</h2><p>Світло й телефони.</p>
<div class="g2"><a class="box" href="./"><span class="ico">📅</span><b>Мій графік</b><small>за адресою</small></a><a class="box" href="svitlo.html"><span class="ico">🔌</span><b>Немає світла</b><small>що робити</small></a></div>
""" + sources(LIFT_SRC))


SITE = "https://svitlo-kherson.github.io/"
BOT = {      # the steps of the bot's answers
    "napruha": ["Вийміть із розеток холодильник, телевізор, комп’ютер і пральну машину. Залиште одну лампу.", "<b>У сусідів так само?</b> Телефонуйте в Херсонобленерго.", "<b>Тільки у вас?</b> Кличте електрика.", "<b>Іскрить або пахне горілим?</b> Вимкніть автомат біля лічильника. Горить: <b>101</b>.", "Світло стало рівним? Зачекайте пів години й вмикайте техніку по черзі."],
    "providi": ["Не підходьте ближче ніж на <b>8 метрів</b> і нічого не торкайтеся: земля поруч теж може бути під напругою.", "Провід уже поруч? Відходьте дрібними кроками, не відриваючи ніг від землі.", "Попередьте інших, заберіть дітей і тварин.", "Телефонуйте в Херсонобленерго й скажіть, де саме.", "Горить або є постраждалі: <b>101</b>, <b>103</b> або <b>112</b>."],
    "lift": ["<b>Застрягли?</b> Натисніть кнопку виклику в кабіні або телефонуйте в Херсонліфт: адреса, під’їзд, скільки вас.", "Не відчиняйте дверей, не стрибайте, не вилазьте самі.", "Комусь погано: <b>103</b>. Не можете додзвонитися: <b>112</b>.", "<b>Хтось інший застряг?</b> Подзвоніть замість нього й розмовляйте, поки їдуть.", "<b>Ліфт просто стоїть?</b> Гляньте, чи є світло в під’їзді. Є: скажіть в ОСББ або повідомте Херсонліфт."],
    "voda": ["<b>Немає в усьому будинку?</b> Телефонуйте у водоканал, аварійна цілодобова.", "<b>Немає тільки у вас?</b> Перевірте свій кран на стояку, далі ОСББ або керуюча компанія.",
             "<b>Потрібна питна вода?</b> Де її роздають безкоштовно, скажуть у контакт-центрі <b>0 800 101 102</b>.", "Закрийте крани, щоб не залити сусідів, коли воду дадуть.", "Перша вода буде каламутна: злийте її. Для пиття кип’ятіть."],
    "haz": ["Закрийте крани на плиті, котлі й колонці.", "<b>Немає в усьому будинку?</b> Телефонуйте <b>104</b> або в Херсонгаз, цілодобово.", "<b>Немає тільки у вас?</b> Перевірте кран перед плитою. Відкритий, а газу немає: закрийте й телефонуйте. Самі нічого не розкручуйте.",
            "Газ з’явився? Провітріть кухню і лише тоді запалюйте.", "<b>Чуєте запах?</b> Не вмикайте світла, усі надвір, звідти <b>104</b>."],
    "hazpokaz": ["Передавайте показники з <b>1 до 5 числа</b> кожного місяця.", f'В інтернеті: <a href="{GASCAB}">кабінет Херсонгазу</a>, можна без реєстрації.', "У Viber: бот Херсонгазу, посилання є на нашій сторінці.", "Питання про рахунок? Телефонуйте після 7 числа: до того беруть лише показники.",
                 "Застосунку для телефону в Херсонгазу немає: не вводьте свої дані в чужих."]}


def more(x):
    return (x[0], x[1], x[3])
