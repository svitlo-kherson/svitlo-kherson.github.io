"""Real photos of Kherson in the headers of the city pages (01.01.2027, the owner: «Да, ставь»): one page, one place, never twice.
All from Wikimedia Commons, before the great war, free licences; the files: img/f/<key>.webp, 960 x 480.
Not here: destruction, soldiers, bridges, cranes, the railway, the TV tower, views from the air, faces close up, children.
A new page = a new place: the file, a line in P (words under the photo, author, licence or "" for public domain, file on Commons)"""
import html
import urllib.parse

P = {
    "svitlo": ("Вечір на пішохідній вулиці, 2019", "GinElliot", "CC BY-SA 4.0", "Улица Суворова - центральная пешеходная улица города.jpg"),
    "voda": ("Фонтан у Денисівському парку, 2020", "Vi Ko", "CC BY-SA 4.0", "Фонтан. Парк Денисівський.jpg"),
    "haz": ("Кафе «Ностальжи», 2008", "7777777kz", "CC BY 3.0", "Kherson, Cafe \"Nostalgia\". Херсон, Кафе \"Ностальжи\" - panoramio - 7777777kz (1).jpg"),
    "teplo": ("Зима на херсонській вулиці, 2010", "Olaffpomona", "", "Kherson winter16022010(009).jpg"),
    "lift": ("Вечір на Таврійському, 2012", "Askad.skynet Иванюк Андрей", "CC BY-SA 3.0", "Kherson Tavric1.jpg"),
    "transport": ("Херсонський тролейбус, 2011", "Dmytro Lomonosov", "", "ЮМЗ-Т2 (480).jpg"),
    "robota": ("Пам’ятник першим корабелам, 2009", "Olaffpomona", "", "Kherson-23102009(039).jpg"),
    "vyplaty": ("Художній музей, колишня міська дума, 2017", "ЯдвигаВереск", "CC BY-SA 4.0", "2017 Херсон (130) Соборна вулиця 34.jpg"),
    "telefony": ("Арка Шевченківського парку, 2021", "Mitte27", "CC BY-SA 4.0", "Херсон, 2021 год, 08.jpg"),
    "taryfy": ("Кінотеатр «Ювілейний», 2012", "Will D", "CC BY-SA 3.0", "Juv cinema kherson.jpg"),
    "oholoshennia": ("Центральний ринок, 2019", "Mitte27", "CC BY-SA 4.0", "Херсон, 2019, 12.jpg"),
    "retsepty": ("Херсонські кавуни й дині", "Olaffpomona", "", "Kherson wm.jpg"),
    "kalendar": ("Осінь у Гідропарку, 2009", "Alx R", "CC BY 3.0", "Ukraine, Kherson, Hydropark, funny old fisherwomen - panoramio.jpg"),
    "misto": ("Херсонський яхт-клуб, 2016", "Mapico", "CC BY 4.0", "Херсонський яхт-клуб.jpg"),
    "cherha": ("Театр імені Миколи Куліша, 2015", "Альона Мовчан", "", "ХОАМДТ ім. М. Куліша.jpg"),
}


def header(key, h1, sub):
    """The header of a page: the photo, under it (beside on a computer) the name of the page and whose photo it is. h1 and sub are ready HTML"""
    cap, who, lic, name = P[key]
    e = html.escape
    url = "https://commons.wikimedia.org/wiki/File:" + urllib.parse.quote(name.replace(" ", "_"))
    return (f'<header class="ph"><img src="img/f/{key}.webp" alt="{e(cap)}" width="960" height="480" fetchpriority="high"><div>\n'
            f'<h1>{h1}</h1><p>{sub}</p><small><b>{e(cap)}</b> <a href="{e(url)}" rel="noopener">Фото: {e(who)}, {lic or "суспільне надбання"}</a></small></div></header>')


CSS = """
/* 01.01: справжній Херсон у шапці, свій на кожній сторінці (scripts/photos.py): на фото нічого не лежить, слова під ним */
header.ph{display:flex;flex-direction:column;padding:0;background:#173a68;color:#fff}:root[data-theme=dark] header.ph{background:#101b31}@media (prefers-color-scheme:dark){:root:not([data-theme=light]) header.ph{background:#101b31}}
header.ph>img{display:block;width:100%;height:clamp(170px,50vw,300px);object-fit:cover}header.ph>div{width:100%;max-width:none;box-sizing:border-box;padding:12px 16px 14px;margin:0}header.ph h1{margin:0 0 4px;color:#fff}header.ph p{color:#e6ecf6;text-wrap:balance}
header.ph small{display:block;margin:8px 0 0;font-size:14px;line-height:1.35;color:#b9c8e0}header.ph small b{display:block;font-weight:600;color:#ffe7a8}header.ph small a{color:inherit;text-decoration:none}
.xmas header.ph{padding-top:0}.xmas header.ph::after{display:none}
@media(min-width:900px){header.ph{display:grid;grid-template-columns:55fr 45fr;align-items:center}header.ph>img{height:330px}header.ph>div{padding:24px}}
"""
