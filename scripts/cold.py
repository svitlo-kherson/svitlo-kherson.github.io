"""«Без опалення» (01.01.2027): what to do and whom to call when it is cold at home. The page teplo.html (city_pages.py) and the answer of the bot (helpme.py, case «teplo»)
take the facts from here, so there is one place to correct.

Official sources only, each with a link; CHECKED is the day they were read. After UNTIL (the end of the heating season) the page no longer says that heaters are being given out.
Never here: addresses of any places, where people gather, what happened to the heat plant and why."""
import datetime
import html

CHECKED, UNTIL = "2027-01-01", "2027-04-15"
TG = "https://t.me/kherson_miskrada/"
WOOD = ("Дрова: консультація", "як заповнити й куди надіслати заявку", "+380668751745", "066 875 17 45")
FORM = "https://drive.google.com/drive/folders/1j3oqtTr7mB7FhtXsj-jD73h-2RVSeVtM?usp=sharing"
SRC = [("ХМВА, обігрівачі", TG + "86255"), ("ХМВА, дрова", TG + "86501"), ("ХМВА, переохолодження", TG + "86320"), ("ХМВА, газові обігрівачі", TG + "86048"),
       ("МОЗ, чадний газ", "https://moz.gov.ua/uk/tihij-vbivcja-jak-uberegtisja-vid-otruennja-chadnim-gazom"), ("Червоний Хрест, тепло вдома", "https://redcross.org.ua/wp-content/uploads/2026/06/3_тепло_вдома.pdf")]
BOT_DO = ["<b>Холодно тільки у вас?</b> Може бути повітря в батареї: скажіть в ОСББ або керуючій компанії.",
          "<b>Батареї гріли й охололи в усьому будинку?</b> Телефонуйте в аварійну службу тепла.",
          "<b>Опалення в будинку цієї зими немає?</b> Тим, хто ще не отримував обігрівача, його видають через районну адміністрацію (раду) або голову ОСББ. Спитати можна в контакт-центрі.",
          "<b>Топите піччю й немає дров?</b> Подайте заявку на безкоштовні, по них є окремий номер.",
          "<b>Людина змерзла, сонна, говорить нечітко?</b> Одразу <b>103</b>.",
          "Не грійтеся газовою плитою: можна отруїтися чадним газом."]


def season(today):
    return today <= UNTIL


def bot_do(today=None):
    today = today or datetime.date.today().isoformat()
    return BOT_DO if season(today) else [p if "обігрівача" not in p else "<b>Потрібен обігрівач?</b> Чи видають їх зараз, скажуть у райадміністрації або контакт-центрі." for p in BOT_DO]


CSS = """.stp1{list-style:none;counter-reset:s;margin:10px 0 14px!important;padding:0;text-align:left}.stp1 li{counter-increment:s;position:relative;padding:7px 0 7px 46px;min-height:34px;line-height:1.35}.stp1 li::before{content:counter(s);position:absolute;left:0;top:5px;width:34px;height:34px;border-radius:50%;display:grid;place-items:center;background:linear-gradient(135deg,var(--c2),var(--c));color:#fff;font-weight:700;font-size:18px}
.way h3{font-size:22px;margin:0 0 4px;text-wrap:balance}.hot{border:2px solid #cf4a3c}"""

JS = """(function(){var B=[].slice.call(document.querySelectorAll('[data-v]')),C=[].slice.call(document.querySelectorAll('.way'));
function r(v){B.forEach(function(b){b.setAttribute('aria-pressed',b.dataset.v==v)});C.forEach(function(e){e.hidden=e.id!=v})}
B.forEach(function(b){b.onclick=function(){r(b.getAttribute('aria-pressed')=='true'?'':b.dataset.v)}});
var h=function(){var v=location.hash.slice(1),b=B.filter(function(x){return x.dataset.v==v})[0];if(b){r(v);b.scrollIntoView({block:'center'})}else r('')};addEventListener('hashchange',h);h()})();"""


def body(today, ph):
    import city_pages as c
    E = html.escape
    steps = lambda *xs: '<ol class="stp1">' + "".join(f"<li>{x}</li>" for x in xs) + "</ol>"  # noqa: E731
    now = season(today)
    ways = [
        ("obihriv", "🏠", "Опалення немає всю зиму", "в усьому будинку", "Попросіть обігрівач",
         steps("Зателефонуйте в райадміністрацію свого району або скажіть голові ОСББ." if now else "Спитайте в райадміністрації свого району, чи видають обігрівачі зараз.",
               "Скажіть, що в будинку немає централізованого опалення і що обігрівача ви ще не отримували." if now else "Скажіть, що в будинку немає централізованого опалення.",
               "Не додзвонилися? Телефонуйте в контакт-центр."),
         c.rows(ph["pg1"], "Центральна", "Дніпровська", "Корабельна").replace("соцзахист, довідки", "спитайте про обігрівач") + c.tel("Контакт-центр", "безкоштовно", *next(x[2:] for x in ph["city"] if x[0] == "Херсонська ОВА"))),
        ("avariia", "♨️", "Батареї гріли й охололи", "в усьому будинку", "Телефонуйте в аварійну службу",
         steps("Спитайте сусідів, чи в них так само.", "Телефонуйте й назвіть адресу будинку.", "Спитайте, коли обіцяють тепло."), c.rows(ph["city"], "Тепло")),
        ("sami", "🔧", "Холодно тільки в мене", "у сусідів тепло", "Скажіть тим, хто обслуговує будинок",
         steps("Перевірте, чи відкритий кран на батареї.", "Може бути повітря в батареї. Скажіть в ОСББ або керуючій компанії.", "Самі батарею не розкручуйте: там гаряча вода під тиском."), "<p>Номер ОСББ чи керуючої компанії є на платіжці.</p>"),
        ("drova", "🔥", "Топлю піччю", "немає дров", "Попросіть безкоштовні дрова",
         "<p>Насамперед їх дають людям з інвалідністю І–ІІ групи, багатодітним, самотнім після 60 років, переселенцям і родинам військових, які топлять піччю або твердопаливним котлом.</p>" +
         steps(f'Заповніть <a href="{FORM}" target="_blank" rel="noopener">бланк заявки</a>.', 'Надішліть на <a href="mailto:dmhosp@kherson-rada.gov.ua">dmhosp@kherson-rada.gov.ua</a>.', "Заявки розглядають щотижня, дрова привозять додому: 4 кубометри на родину.", "Немає інтернету? Телефонуйте, підкажуть."), c.tel(*WOOD)),
    ]
    pick = "".join(f'<button type="button" class="box" data-v="{k}" aria-pressed="false"><span class="ico">{i}</span><span><b>{E(b)}</b> <small>{E(s)}</small></span></button>' for k, i, b, s, *_ in ways)
    cards = "".join(f'<article class="way" id="{k}"><p class="when">{E(b)}, {E(s)}</p><h3>{E(h)}</h3>{t}{p}</article>' for k, _, b, s, h, t, p in ways)
    d = datetime.date.fromisoformat(CHECKED)
    return f"""<h2>Що у вас?</h2><p>Натисніть, і побачите, що робити.</p>
<div class="g2" data-js hidden>{pick}</div>
{cards}
<article class="lead hot"><span class="ico">🚑</span><b class="big">Людина дуже змерзла?</b><p>Вона тремтить, сонна, говорить нечітко або плутається? Телефонуйте <a href="tel:103"><b>103</b></a>.</p><p>Поки їдуть: зніміть мокрий одяг, укрийте ковдрою, дайте теплий чай, якщо людина може ковтати. Алкоголь не гріє.</p></article>
<h2 id="bezpeka">Грійтеся безпечно</h2><p>Чадний газ не має ні запаху, ні кольору.</p>
{c.tiles([("🔥", "Не газовою плитою", "і не духовкою: це отруєння"), ("🌬️", "Провітрюйте", "якщо обігрівач газовий"), ("🔌", "Не в один подовжувач", "обігрівач, чайник і плитку разом"), ("🧣", "Не сушіть на ньому", "одяг загориться"), ("🛏️", "Не лишайте без нагляду", "коли йдете з дому"), ("🔋", "Генератор надворі", "далі 6 метрів від вікон")], "g2")}
<article class="lead bad"><span class="ico">⚠️</span><b class="big">Болить голова, нудить, паморочиться?</b><p>Це може бути чадний газ. Вимкніть прилад, відчиніть вікна, вийдіть надвір. Телефонуйте <a href="tel:103"><b>103</b></a> і <a href="tel:104"><b>104</b></a>.</p></article>
<h2 id="teplo-vdoma">Як утримати тепло</h2><p>Це допомагає і без світла.</p>
{c.tiles([("🏠", "Одна кімната", "живіть у ній усі разом"), ("🪟", "Щілини", "закрийте ковдрою біля вікон і дверей"), ("🧥", "Кілька шарів", "одягу, шапка й сухі шкарпетки"), ("🫙", "Пляшка з теплом", "гаряча вода, загорніть у рушник")], "g2 w4")}
<h2 id="hroshi">Гроші на тепло</h2><p>Що можна отримати зараз.</p>
<div class="g2"><a class="box" href="vyplaty.html#w-komun"><span class="ico">🏠</span><b>Субсидія</b><small>на комунальні послуги</small></a><a class="box" href="vyplaty.html#w-pens"><span class="ico">👵</span><b>Пенсіонерам</b><small>зимова доплата</small></a></div>
<h2 id="inshe">Удома зовсім холодно</h2><p>Де погрітися поруч, скажуть у контакт-центрі. Виїхати на зиму можна безкоштовно.</p>
<article>{c.tel("Контакт-центр", "де погрітися, яка є допомога", *next(x[2:] for x in ph["city"] if x[0] == "Херсонська ОВА"))}{c.rows(ph["pg2"], "Евакуація")}</article>
<p class="when">Перевірено {c.day(CHECKED)} {d.year} · {"&nbsp;· ".join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(n)}</a>' for n, u in SRC)}</p>
"""
