"""privacy.html and 404.html in the look of the city pages: the living Kherson in the header and at the bottom (31.12, the owner: «хочу красоту везде про Херсон»).
Run by misto.py. The text of the privacy page is in privacy.txt: change it there, with the date below."""
import pathlib
import re

import city_look as look

HERE = pathlib.Path(__file__).resolve().parent
CSS = """
.k-privacy{--c:#4a6a8a;--c2:#6b8fb3}.k-nema{--c:#b07a2a;--c2:#d39a44}
main>p{margin:14px 0}main>ul{list-style:none;margin:12px 0;padding:0;display:grid;gap:10px}main>ul li{margin:0;padding:14px;border-radius:18px;border:2px solid var(--line);background:var(--card)}
.k-nema{padding:0}.k-nema main{min-height:calc(100vh - 512px);min-height:calc(100dvh - 512px);display:grid;align-content:center;width:100%;padding:18px 16px 22px}.k-nema main p{margin:0 0 14px}.k-nema main .unof{margin:24px 0 0;font-size:17px}.k-nema main .btn{justify-self:center;min-height:58px;padding:8px 30px;font-size:21px}.k-nema main .m{margin:12px 0 0;font-size:17px;color:var(--mute)}
"""
JS_404 = """/* a wrong or old link: go to the main page, at once for an address, else in 7 seconds; a touch of the picture stops it; «/Ушакова-75» or «/Ушакова%2075» becomes a search for that address */
(function(){var p='';try{p=decodeURIComponent(location.pathname.replace(/^\\/+|\\/+$/g,''))}catch(e){}
 p=p.replace(/\\.(html?|php)$/i,'').replace(/[-_+]+/g,' ').trim();
 var q=/[A-Za-zА-Яа-яІіЇїЄєҐґ]{3,}.*\\d|^\\d\\.\\d$/.test(p)&&p.length<60?'?q='+encodeURIComponent(p):(location.search||'');
 var u='/'+q;document.getElementById('go').href=u;var t=setTimeout(function(){location.replace(u)},q?1500:7000);addEventListener('pointerdown',function(e){if(!e.target.closest('a')){clearTimeout(t);document.getElementById('auto').textContent='Роздивляйтеся спокійно. Графік відкриє жовта кнопка.'}})})();"""


def page(css, theme, cls, title, head, h1, lead, body, scene, js, bar=True):
    return look.line(f"""<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google" content="notranslate">
{head}
<title>{title}</title>
{theme}
<style>
{css}{CSS}</style>
</head>
<body class="{cls}">
{look.top()}
<header><div>
<h1>{h1}</h1><p>{lead}</p></div>{look.SKYLINE}</header>
<main>
{body}
{look.ABOUT}
</main>
{look.live(scene)}
{look.BAR if bar else ""}
<script>{look.BASE_JS}{js}</script>
</body>
</html>
""")


# section of privacy.txt → its icon and what it is about; the whole text is in the page, folded
PARTS = {"Сайт": ("💻", "адреси, пошук, місцезнаходження"), "Telegram-бот і чат": ("✈️", "сповіщення, повідомлення, оголошення"), "Facebook і Viber": ("📱", "сторінка й канал"),
         "Інші служби": ("🌐", "шрифт, погода, статистика, донати"), "Як видалити свої дані": ("🔐", "на сайті й у боті"), "Зміни й питання": ("📄", "куди написати")}
SHORT = [("🪪", "Без реєстрації", "імені й телефону не просимо"), ("🏠", "Ваша адреса", "збережена лише у вашому телефоні"), ("💸", "Не продаємо", "і не показуємо реклами"), ("🔐", "Можна стерти", "нижче написано як")]


def privacy(text):
    """The short answers first, then every section of privacy.txt folded under its name."""
    intro, *parts = re.split(r"<h2>(.*?)</h2>", text)
    tiles = "".join(f'<div class="box"><span class="ico">{i}</span><span><b>{b}</b> <small>{t}</small></span></div>' for i, b, t in SHORT)
    folds = "".join(f'<details class="fold"><summary><span class="ico">{PARTS[h][0]}</span><span>{h}<small>{PARTS[h][1]}</small></span></summary><div class="in">{b.strip()}</div></details>\n' for h, b in zip(parts[::2], parts[1::2]))
    return f'<h2>Коротко</h2><p>Головне за пів хвилини.</p>\n<div class="g2">{tiles}</div>\n<h2>Докладно</h2><p>Натисніть на розділ, і він відкриється.</p>\n{folds}{intro.strip()}'


def build(css, theme, site):
    icon = '<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">'
    return {
        "privacy.html": page(css, theme, "k-privacy", "Політика конфіденційності | Світло Херсон",
                             '<meta name="description" content="Які дані використовують сайт, Telegram-бот і сторінки «Світло Херсон» та як їх видалити.">\n'
                             f'<link rel="canonical" href="{site}privacy.html">\n{icon}',
                             "Політика конфіденційності", "«Світло Херсон». Оновлено 2&nbsp;січня 2027&nbsp;року.", privacy((HERE / "privacy.txt").read_text(encoding="utf-8").strip()), "kruchi", ""),
        # shown at any wrong address, so every path starts from the root
        "404.html": page(css, theme, "k-nema", "Сторінки немає — Світло Херсон", f'<base href="/">\n<meta name="robots" content="noindex">\n<link rel="canonical" href="{site}">\n{icon}',
                         "Такої сторінки немає", "Трохи заблукали? Буває.",
                         '<p>Графік за вашою адресою на головній сторінці.</p>\n<a id="go" class="btn" href="/">Відкрити графік</a>\n<p class="m" id="auto">Відкриється сама за кілька секунд.</p>', "pisky", "\n" + JS_404, bar=False)}
