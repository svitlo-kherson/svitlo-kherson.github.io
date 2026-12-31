#!/usr/bin/env python3
"""What the people of Kherson pay for light, gas, water and heat: tariffs.json and the page taryfy.html (31.12.2026, asked by the owner).

  python scripts/tariffs.py          # once a day: read the sources, write tariffs.json
  python scripts/tariffs.py force    # now, whatever `tried` says

A wrong price is worse than an old one, so a new number goes on the page only when
  - it was read on two different days, the same both times, and
  - it is between a half and 2.5 times the old one.
Until then the old price stays and the owner sees a line in the daily check (problems()). A source that does not open changes nothing:
the page shows the day of the last successful check. Prices are for households, VAT included.
"""
import datetime
import html
import json
import re
import sys
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "tariffs.json"
KYIV = ZoneInfo("Europe/Kyiv")
E = html.escape
VAT = 1.2
SILENT = 21      # days without a successful check before the owner is told

NAMES = {"light": "світло", "light_heat": "світло, електроопалення", "gas": "газ", "gas_dist": "доставка газу", "water": "вода", "sewer": "водовідведення",
         "heat": "тепло", "heat_m2": "тепло за м²", "heat_fee": "абонплата за тепло"}


# ---------- reading ----------
def text(page):
    page = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", page))).strip()


def num(s):
    return float(re.sub(r"\s", "", s).replace(",", "."))


def one(rx, t, k=1.0):
    """The number after the words of `rx`; nothing found is an error, never a guess."""
    m = re.search(rx, t, re.I)
    if not m:
        raise ValueError("not found: " + rx[:40])
    return round(num(m[1]) * k, 3)


N = r"(\d[\d ]*[.,]\d+)"


def r_light(t):
    t = t[t.index("Категорія споживачів"):][:1200]
    return {"light": one(r"колективні побутові споживачі " + N, t, .01), "light_heat": one(r"до 2000 кВт\S*\s*\(включно\)[^\d]*" + N, t, .01)}


def r_gas(t):
    # the yearly price stands alone in the row; two numbers would be «monthly, yearly»
    m = re.search(r"Нафтогаз України\W*" + N + r"(?: " + N + ")?", t)
    if not m:
        raise ValueError("not found: Нафтогаз")
    return {"gas": num(m[2] or m[1])}


def r_dist(t):
    # the newest decision is on top; the price is given without VAT
    return {"gas_dist": one(r"Для побутових споживачів:? " + N + r" грн \(без урахування ПДВ\)", t, VAT)}


def r_water(t):
    """Only the table in force: since 1.09.2026 it is empty there, and the archive below it proves nothing"""
    a = t.index('КП "ВУВКГ Херсона"')
    t = t[a:t.index("Архівні тарифи", a)]
    return {"water": one(r"водопостачання " + N, t), "sewer": one(r"водовідведення " + N, t)}


def r_heat(t):
    # one price for all the suppliers of the city: order of ХМВА № 1473р of 10.11.2026
    return {"heat": one(r"саме\W+" + N + r" грн/Гкал \(з ПДВ\)", t), "heat_m2": one(r"тариф\W+" + N + r" грн\.? за 1 кв\.? ?м", t), "heat_fee": one(r"обслуговування населення\W+" + N + " грн", t)}


MF = "https://index.minfin.com.ua/ua/tariff/"
SOURCES = [(MF + "electric/", r_light), (MF + "gas/", r_gas), ("https://gaz.kherson.ua/?page_id=814", r_dist), (MF + "water/herson/", r_water), ("https://teplogen.ks.ua/", r_heat)]
BY_HAND = ("water", "sewer")      # no page gives them reliably: the city's channel is watched instead (hint), and the owner is reminded on `recheck`


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; svitlo-kherson/1.0)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def merge(it, v, day):
    """One reading of one price. Returns what happened: same / wait / new / odd."""
    if abs(v - it["v"]) < 0.0051:
        it["checked"] = day
        it.pop("seen", None)
        return "same"
    s = it.get("seen") or {}
    if not it["v"] * .5 <= v <= it["v"] * 2.5:
        it["seen"] = {"v": v, "d": s["d"] if s.get("v") == v else day, "odd": 1}
        return "odd"
    if s.get("v") == v and s["d"] < day:
        it.update({"was": it["v"], "v": v, "from": s["d"], "checked": day})
        it.pop("seen", None)
        it.pop("until", None)      # the term belonged to the old price
        return "new"
    it["seen"] = {"v": v, "d": s["d"] if s.get("v") == v else day}
    return "wait"


def update(d, day, get=fetch):
    for url, read in SOURCES:
        try:
            got = read(text(get(url)))
        except Exception as e:  # noqa: BLE001
            print(f"tariffs: {url} skipped ({type(e).__name__}: {str(e)[:80]})")
            continue
        for k, v in got.items():
            print("tariffs:", k, v, merge(d["items"][k], v, day))
    d["tried"] = day
    return d


TALK = re.compile(r"тариф\w*[^.]{0,120}(?:вод[аиоуі]|тепл|опален|стоки)|(?:водопостачан|водовідведен|теплов)[^.]{0,120}тариф", re.I)


def hint(d, posts, now):
    """A post of ХМВА about the price of water or heat: the owner gets the link for three days. True when something changed."""
    import news
    for pid, when, t in posts:
        if TALK.search(t) and now - when < datetime.timedelta(days=2) and pid > (d.get("said") or {}).get("id", 0):
            d["said"] = {"id": pid, "d": now.date().isoformat(), "u": f"https://t.me/{news.CHANNEL}/{pid}"}
            return True
    return False


def problems(today, d=None):
    """Lines for the owner (watchdog.py)."""
    d = d or json.loads(OUT.read_text(encoding="utf-8"))
    out = []
    odd = [f"{NAMES[k]} {i['v']} → {i['seen']['v']}" for k, i in d["items"].items() if (i.get("seen") or {}).get("odd")]
    if odd:
        out.append("Тарифи: у джерелі незвична ціна, на сайті лишилася стара. Перевірте: " + ", ".join(odd))
    old = [NAMES[k] for k, i in d["items"].items() if (today - datetime.date.fromisoformat(i["checked"])).days > SILENT and k not in BY_HAND]
    if old:
        out.append(f"Тарифи не вдається перевірити понад {SILENT} днів: " + ", ".join(old) + ". На сайті стара дата перевірки")
    said = d.get("said")
    if said and (today - datetime.date.fromisoformat(said["d"])).days < 3:
        out.append(f"Тарифи: ХМВА написала про ціну на воду чи тепло, {said['u']}. Якщо ціна змінилася, треба оновити сторінку «Тарифи»")
    rc = d.get("recheck")
    if rc and 0 <= (today - datetime.date.fromisoformat(rc)).days < 3:
        out.append("Тарифи: час перевірити ціну на воду, автоматичного джерела для неї немає")
    return out


# ---------- the page ----------
MON = ["", "січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"]


def day(iso, year=True):
    y, m, d = iso.split("-")
    return f"{int(d)} {MON[int(m)]}" + (f" {y}" if year else "")


def f(v, n=2):
    s = f"{v:,.{n}f}".replace(",", "\u00a0").replace(".", ",")
    return s


SRC = {
    "light": [("Мінфін", "https://index.minfin.com.ua/ua/tariff/electric/")],
    "gas": [("Мінфін", "https://index.minfin.com.ua/ua/tariff/gas/"), ("Херсонгаз", "https://gaz.kherson.ua/?page_id=814")],
    "water": [("Мінфін", "https://index.minfin.com.ua/ua/tariff/water/herson/"), ("«Вгору»", "https://vgoru.org/novini/u-xersoni-u-2027-roci-tarifi-na-vodu-dlia-naselennia-ne-zminiatsia")],
    "heat": [("Херсонтеплогенерація", "https://teplogen.ks.ua/")],
}
CARD = {"light": ("⚡", "Світло", "за кіловат-годину"), "gas": ("🔥", "Газ", "за кубометр"), "water": ("💧", "Вода", "за кубометр разом зі стоками"), "heat": ("♨️", "Тепло", "за гігакалорію")}


def body(today, d=None):
    d = d or json.loads(OUT.read_text(encoding="utf-8"))
    it = d["items"]
    v = {k: x["v"] for k, x in it.items()}
    big = {"light": v["light"], "gas": v["gas"], "water": v["water"] + v["sewer"], "heat": v["heat"]}
    part = {"light": ("light",), "gas": ("gas", "gas_dist"), "water": ("water", "sewer"), "heat": ("heat",)}
    chk = {k: min(it[x]["checked"] for x in p) for k, p in part.items()}
    month = int(today[5:7])
    season = month >= 10 or month <= 4

    def term(k):
        """«до 30 квітня», only while it lasts; after it, unless the price was confirmed later, we say so"""
        u = it[k].get("until")
        if u and u >= today:
            return f"до {day(u)}"
        return "термін ціни минув, чекаємо на нову" if u and it[k]["checked"] <= u else ""

    cards = "".join(
        f'<a class="box t-{k}" href="#{k}"><span class="ico">{i}</span><b>{n}</b><strong>{f(big[k])}\u00a0₴</strong><small>{u}</small></a>' for k, (i, n, u) in CARD.items())

    def fold(k, head, lines, note=""):
        i, n, _ = CARD[k]
        src = " · ".join(f'<a href="{E(u)}" target="_blank" rel="noopener">{E(t)}</a>' for t, u in SRC[k])
        rows = "".join(f'<li><span>{a}</span><b>{b}</b>{f"<small>{c}</small>" if c else ""}</li>' for a, b, c in lines)
        return (f'<details class="fold" id="{k}"><summary><span class="ico">{i}</span><span>{n}<small>{head}</small></span></summary><div class="in"><ul class="tr">{rows}</ul>{note}'
                f'<p class="when">Перевірено {day(chk[k])}<br>{src}</p></div></details>')

    r = lambda x, n=2: f(x, n) + "\u00a0₴"  # noqa: E731
    light = [("Звичайний лічильник", r(v["light"]), term("light")), ("Уночі, 23:00–7:00", r(v["light"] / 2), "якщо лічильник двозонний"),]
    if season:
        light.append(("Електроопалення", r(v["light_heat"]), "до 2 000 кВт·год на місяць, з жовтня по квітень. Спожили більше: усе за звичайною ціною"))
    out = f"""<div class="g2 tar">{cards}</div>
<p class="when">Світло, газ, вода й тепло: ціни для населення, з ПДВ. Натисніть на картку, щоб побачити подробиці.</p>
<h2 id="rah">Скільки вийде за місяць?</h2><p>Впишіть свої показники.</p>
<article class="calc" data-js hidden>
<label><span>Світло, кВт·год</span><input id="c1" inputmode="decimal" value="150" autocomplete="off"></label>
<label><span>Вода, кубів</span><input id="c2" inputmode="decimal" value="5" autocomplete="off"></label>
<label><span>Газ, кубів</span><input id="c3" inputmode="decimal" value="10" autocomplete="off"></label>
<label><span>Газ за рік, кубів</span><input id="c4" inputmode="decimal" value="120" autocomplete="off"></label>
<ul class="tr" id="cl"></ul>
<p class="sum" aria-live="polite">Разом <b id="cs"></b></p>
<p class="when">Приблизно, без тепла й абонплати. Газ за рік потрібен для доставки: її рахують за спожитим з 1 жовтня до 30 вересня.</p></article>
<noscript><article><p>150 кВт·год світла і 5 кубів води: {r(150 * v["light"] + 5 * (v["water"] + v["sewer"]))}</p></article></noscript>
<h2>Подробиці</h2><p>Що входить у ціну і звідки вона.</p>
"""
    out += fold("light", "звичайна, нічна, опалення", light)
    out += fold("gas", "сам газ і доставка", [("Газ від «Нафтогазу»", r(v["gas"]), " ".join(x for x in ("річний тариф «Фіксований»", term("gas")) if x)),
                                              ("Доставка, «Херсонгаз»", r(v["gas_dist"], 3), "за куб, окремим рядком у платіжці")],
                "<p>Доставку рахують так: газ за минулий рік ділять на 12 і множать на ціну доставки.</p>")
    out += fold("water", "вода і стоки окремо", [("Вода", r(v["water"]), ""), ("Стоки", r(v["sewer"]), ""), ("Разом", r(v["water"] + v["sewer"]), "за куб")])
    out += fold("heat", "за лічильником і без нього", [("З лічильником у будинку", r(v["heat"]), "за гігакалорію"), ("Без лічильника", r(v["heat_m2"]), "за м² на місяць, «Херсонтеплогенерація»"),
                                                       ("Абонплата", r(v["heat_fee"]), "на місяць, «Херсонтеплогенерація»")],
                '<p>Ціна за гігакалорію однакова для всього міста, її не змінювали з 2021 року. У новинах була й більша, 3\u00a0608,18\u00a0₴ без ПДВ: це розрахунок для підприємства, людям за розпорядженням ХМВА № 1473р рахують за старою.</p>' if today < "2027-10-01" and v["heat"] == 2002.16 else "")
    return out + ('<h2>Важко платити?</h2><p>Є допомога від держави.</p><div class="g2"><a class="box" href="vyplaty.html#w-komun"><span class="ico">🏠</span><b>Субсидія</b><small>хто має право, куди подати</small></a>'
                  '<a class="box" href="voda.html#pokaznyky"><span class="ico">🔢</span><b>Показники води</b><small>як передати</small></a></div>')


CSS = """.tar .box{color:#fff;border:0;gap:4px;padding:16px 6px;background:linear-gradient(135deg,var(--a) 40%,var(--b))}.tar .box small{color:#fff;text-wrap:balance}.tar .box strong{font-size:27px;line-height:1.2;white-space:nowrap}.tar .ico{background:#ffffff2e!important}
.t-light{--a:#3a5cc7;--b:#5577de}.t-gas{--a:#96491a;--b:#b0602a}.t-water{--a:#1f6fbd;--b:#2a7fcd}.t-heat{--a:#8a3f86;--b:#a4559f}.tar .t-fuel{--a:#48566f;--b:#64748f;grid-column:1/-1}@media(min-width:700px){.tar{grid-template-columns:repeat(4,minmax(0,1fr))}}
.tr{list-style:none;margin:12px 0 0!important;padding:0;display:grid;gap:8px}.tr li{padding:10px 12px;border-radius:12px;background:var(--bg);text-align:center;line-height:1.35}.tr li span,.tr li b,.tr li small{display:block;text-wrap:balance}.tr li b{font-size:23px;color:var(--link)}.tr li small{font-size:16px;color:var(--mute)}
.fold>.in>.tr+p{margin-top:14px}.calc{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}.calc[hidden]{display:none}.calc>:not(label){grid-column:1/-1;margin:0!important}.calc label span{display:block;font-weight:600;font-size:17px;line-height:1.25;min-height:1.3em}.calc input{box-sizing:border-box;width:100%;min-height:54px;margin-top:6px;border-radius:14px;border:2px solid var(--line);background:var(--bg);color:var(--ink);font:inherit;font-size:22px;font-weight:700;text-align:center}
.tr.fu{grid-template-columns:repeat(2,minmax(0,1fr));margin-top:0!important}.tr.fu b{white-space:nowrap}.big .tr.fu li{padding:10px 4px}.big .tr.fu b{font-size:19px}.calc .tr{grid-template-columns:repeat(2,minmax(0,1fr))}.calc .sum{font-size:21px}.calc .sum b{display:block;font-size:34px;line-height:1.2;color:var(--link)}.big .tar .box strong{font-size:21px}.big .calc label span{font-size:14.5px}.big .calc .tr li b{font-size:18px}
"""


def js(d=None):
    v = {k: x["v"] for k, x in (d or json.loads(OUT.read_text(encoding="utf-8")))["items"].items()}
    p = [v["light"], round(v["water"] + v["sewer"], 3), v["gas"], round(v["gas_dist"] / 12, 6)]
    return """(function(){var P=%s,N=['Світло','Вода й стоки','Газ','Доставка газу'],K='gpv-tar',$=function(i){return document.getElementById(i)},I=[1,2,3,4].map(function(i){return $('c'+i)});
function g(x){return x.toFixed(2).replace('.',',').replace(/\\B(?=(\\d{3})+,)/g,'\\u00a0')+'\\u00a0₴'}
function r(){var s=0,h='';I.forEach(function(e,i){var n=parseFloat(e.value.replace(/\\s/g,'').replace(',','.')),m=n>0&&n<1e6?n*P[i]:0;s+=m;h+='<li><span>'+N[i]+'</span><b>'+g(m)+'</b></li>'});$('cl').innerHTML=h;$('cs').textContent=g(s)}
try{var o=JSON.parse(localStorage.getItem(K)||'null');if(o&&o.length==4)I.forEach(function(e,i){e.value=String(o[i]).slice(0,9)})}catch(e){}
I.forEach(function(e){e.addEventListener('input',function(){r();try{localStorage.setItem(K,JSON.stringify(I.map(function(x){return x.value})))}catch(x){}});e.addEventListener('focus',function(){e.select()})});r();
function o2(){var d=document.getElementById(location.hash.slice(1));if(d&&d.tagName=='DETAILS')d.open=true}addEventListener('hashchange',o2);o2();
document.querySelectorAll('.tar a').forEach(function(a){a.addEventListener('click',function(){var d=document.getElementById(a.hash.slice(1));if(d)d.open=true})})})();""" % json.dumps(p)


def main():
    d = json.loads(OUT.read_text(encoding="utf-8"))
    today = datetime.datetime.now(KYIV).date().isoformat()
    try:
        import news
        told = hint(d, news.posts(news.fetch()), datetime.datetime.now(KYIV))
    except Exception as e:  # noqa: BLE001
        told = print("tariffs: channel skipped", type(e).__name__)
    if d.get("tried") != today or "force" in sys.argv:
        update(d, today)
    elif not told:
        return 0
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
