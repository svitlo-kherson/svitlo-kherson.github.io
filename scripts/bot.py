#!/usr/bin/env python3
"""Telegram bot «Світло Херсон»: people tell which підчерга has no light; the bot also keeps the chat clean.

Needs the repository secret TELEGRAM_TOKEN (bot token from @BotFather). Without it it only sleeps.

  bot.py wait SECONDS   answer people for SECONDS (long polling), then write reports.json and exit

How reports work
  * On the site the button «Повідомити, що немає світла» opens t.me/<bot>?start=off_3_2.
    The bot records it and thanks the person. In the bot people can also pick their підчерга by buttons.
  * One person counts once per підчерга per 30 minutes; at most 6 reports per person per hour (spam).
  * reports.json has only counts per підчерга for the last 30 minutes — no names, no ids.
  * bot.json keeps the last 3 hours of reports with a one-way hash instead of the Telegram id.

Chat moderation (when the bot is an admin of the group with «Delete messages»)
  * messages with links, @mentions of other channels, forwards from channels, or typical spam words
    from people who are not admins are deleted; «joined / left» service messages are deleted too.
"""
import base64, concurrent.futures, datetime, hashlib, hmac, html, http.client, io, json, os, re, sys, tempfile, threading, time, urllib.error, urllib.parse, urllib.request, zlib
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adminids  # noqa: E402
import admin_cmds  # noqa: E402
import chat_setup  # noqa: E402
import admin_panel  # noqa: E402
import city_week  # noqa: E402
import citymenu  # noqa: E402
import feedback  # noqa: E402
import helpme  # noqa: E402
import masters  # noqa: E402
import growth  # noqa: E402
import accuracy  # noqa: E402
import lively  # noqa: E402
import letters  # noqa: E402
import ads  # noqa: E402
import ask  # noqa: E402
import notices  # noqa: E402
import columns  # noqa: E402
import finds  # noqa: E402
import safety  # noqa: E402
import mova  # noqa: E402
import phonefix  # noqa: E402
import sitectl  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
STATE, OUT, DATA = ROOT / "bot.json", ROOT / "reports.json", ROOT / "data.json"
ALERT, OWNER, ADMINS_F = ROOT / "alert.json", ROOT / "owner.json", ROOT / "scripts" / "admins.txt"
LINKS = ROOT / "scripts" / "links.json"
KYIV = ZoneInfo("Europe/Kyiv")
SITE = "https://svitlo-kherson.github.io/"
BOT_NAME = "svitlokherson_bot"
TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip()
WINDOW = 60 * 60          # a report counts for 60 minutes
KEEP = 3 * 3600           # reports are forgotten after 3 hours
PER_HOUR = 6              # max reports from one person per hour
# 30.12: whole words only. «доставка», «свет заработал», «заробітна плата», «скрипт», «в директора» used to be deleted as ads (test_antispam.py)
SPAM = re.compile(r"https?://|www\.|t\.me/|telegram\.me/|@\w{4,}|\b[\w-]+\.(?:com|ru|net|org|ua|info|xyz|site|online|shop|top|io|me|link|click)\b"
                  r"|\bкрипт(?:а|у|и|ы|ою|ой|о(?!н)\w*)\b|crypto|bitcoin|\bbtc\b|usdt|binance"
                  r"|\bзаробіт(?:ок|ку|ки|ком|ків)\b|\bзаработ(?:ок|ка|ки|ку|ком|ков)\b|\bзаробляй\w*|\bзарабатывай\w*|(?:можна|можно|хоче\w*|хочу|легко|як|как)\s+(?:заробити|заработать)"
                  r"|дохід від|доход от|пасивн\w* дох|пассивн\w* дох|\b(?:інвестуй|інвестув|инвестиру)\w*|\b[іи]нвестиц\w*.{0,40}(?:дохід|доход|прибут|прибыл|%)"
                  r"|казино|casino|\bслот(?:и|ы|ів|ов)?\b.{0,20}(?:онлайн|бонус|виграш|выигр)|[іи]гров\w+ автомат"
                  r"|\bставк\w*\s+(?:на\s+(?:спорт|футбол|матч|бокс)|онлайн)|\bставк\w*.{0,20}(?:виграш|выигр|бонус)|букмекер"
                  r"|(?<!вік )(?<!возраст )(?<!\d)18\+(?!\s*(?:кг|рок|лет|м\b))|\b[іи]нтим|(?:для|сайт|чат|бот)\s+(?:знайомств|знакомств)|\b(?:знайомства|знакомства)\b|ескорт|эскорт"
                  r"|\bзакладк(?!\w*\s+(?:в|у)\s+(?:браузер|телефон))|наркот|вейп опт"
                  r"|робота на дому|работа на дому|віддалена робота|удаленн\w* работ"
                  r"|легкі гроші|легкие деньги|без вкладень|без вложений|розіграш iphone|розыгрыш iphone|кредит\w* без|\bзайм\w{0,3}\s+без", re.I)
# «write to me in private»: our own rule for ads says so, so it is spam only outside the ad topics and not in an answer to a neighbour
SPAM_PM = re.compile(r"пиши\w* в (?:лс|особист|личк)|\bв лс\b|\bв личку\b|\bв директ\b", re.I)
OK_LINKS = re.compile(r"(?:https?://)?(?:www\.)?svitlo-kherson\.github\.io(?:/[^\s]*)?|(?:https?://)?t\.me/(?:svitlokherson(?:_bot)?|svitlo_kherson_chat)(?![\w])(?:[/?][^\s]*)?"
                      r"|@(?:svitlokherson(?:_bot)?|svitlo_kherson_chat)(?!\w)", re.I)      # ours: cut out of the text, the rest is checked as usual


def tel_fix(t):
    return _tel_fix(phonefix.fix(t))                   # the numbers the owner changed with /telefon


def _tel_fix(t):
    """«(0552) 48-06-20», «066 040 01 32», «0 800 101 102» → +380552480620 …: Telegram makes only this form tappable."""
    t = re.sub(r"\((0\d{3})\)\s?(\d{2})-(\d{2})-(\d{2})", r"+38\1\2\3\4", t)
    t = re.sub(r"(?<![\d+])(0[3-9]\d)\s(\d{3})\s(\d{2})\s(\d{2})(?!\d)", r"+38\1\2\3\4", t)
    t = re.sub(r"(?<![\d+])0\s?800\s(\d{3})\s(\d{3})(?!\d)", r"+380800\1\2", t)
    return mova.ob(t)                                  # «об 11:00», not «о 11:00»


_TG = threading.local()       # one kept-open connection to Telegram per thread


def _tg_request(req):
    """One request over the kept-open connection (30.12: a new TLS connection for every call cost ~0.75 s, so in a rush — an outage,
    dozens of taps a minute — people waited for minutes). A connection that Telegram closed meanwhile is reopened once."""
    head = {k: v for k, v in req.header_items()}
    head.setdefault("Content-type", "application/x-www-form-urlencoded")
    for fresh in (False, True):
        conn = None if fresh else getattr(_TG, "conn", None)
        reused = conn is not None
        if not reused:
            conn = http.client.HTTPSConnection(req.host, timeout=70)
        _TG.conn = None                      # kept again only after a complete answer
        t0 = time.monotonic()
        try:
            conn.request("POST", req.selector, body=req.data, headers=head)
            r = conn.getresponse()
            body = r.read()
        except TimeoutError:
            conn.close()
            raise                            # Telegram may have got it: the caller decides, no silent second send
        except (http.client.HTTPException, OSError) as e:
            conn.close()
            if reused and time.monotonic() - t0 < 2:       # closed while idle; a line lost in the middle of a long wait goes to the caller
                continue
            raise e if isinstance(e, OSError) else ConnectionError(str(e) or type(e).__name__) from None
        if r.will_close:
            conn.close()
        else:
            _TG.conn = conn
        if r.status >= 400:
            raise urllib.error.HTTPError(req.full_url.split("/bot")[0], r.status, r.reason, r.headers, io.BytesIO(body))
        return json.loads(body.decode())


def _tg_open(req, again=False):
    """Send one request to Telegram. On an HTTP error keep Telegram's own reason («message is not modified»,
    «query is too old», «bot was blocked»…): the callers look for these words, and a bare «HTTP Error 400: Bad Request» hides them."""
    try:
        try:
            return _tg_request(req)
        except urllib.error.HTTPError:
            raise
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError) as e0:   # a dropped connection: one more try, so a person still gets the answer
            if "getUpdates" in req.full_url:
                raise
            print("bot: telegram connection dropped, once more —", str(e0)[:60])
            for i, wait in enumerate((2, 6)):          # Telegram's line from GitHub drops now and then: two more tries, then give up
                time.sleep(wait)
                try:
                    return _tg_request(req)
                except urllib.error.HTTPError:
                    raise
                except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
                    if i:
                        raise
    except urllib.error.HTTPError as e:
        try:
            j = json.loads(e.read().decode())
            desc, pause = j.get("description", ""), int((j.get("parameters") or {}).get("retry_after") or 0)
        except Exception:  # noqa: BLE001
            desc, pause = "", 0
        if e.code == 429 and 0 < pause <= 10 and not again:         # «Too Many Requests: retry after 3»: wait as asked, once
            time.sleep(pause)
            return _tg_open(req, True)
        raise RuntimeError(f"HTTP {e.code}: {desc or e.reason}") from None


# The colours of the buttons (30.12.2026, one look for the bot and the channel): Telegram has three, and only the main buttons get one,
# so that the red one is seen at once. Off → all the buttons are as before.
PAINT_ON = True
PAINT = (("Немає світла", "danger"), ("Мій графік", "primary"), ("Підтримати", "success"))


def paint(kb):
    """A copy of the keyboard with the colours; what is sent into other places is never changed."""
    if not PAINT_ON or not isinstance(kb, dict):
        return kb
    out = dict(kb)
    for part in ("keyboard", "inline_keyboard"):
        if isinstance(kb.get(part), list):
            out[part] = [[dict(b, style=c) if isinstance(b, dict) and "style" not in b and
                          (c := next((c for w, c in PAINT if re.sub(r"^\W+", "", b.get("text", "")) == w), None)) else b for b in row] for row in kb[part]]
    return out


def _tg_painted(build, kb):
    """Send with the colours; if Telegram refuses them, once more without: a colour must never cost a message."""
    global PAINT_ON
    p = paint(kb)
    try:
        return _tg_open(build(p))
    except RuntimeError as e:
        if p == kb or not re.search(r"style|button|markup|keyboard", str(e), re.I) or "not modified" in str(e):
            raise
        print("bot: colours refused", str(e)[:80])
        PAINT_ON = False
        return _tg_open(build(kb))


def api(method, **params):
    for k in ("text", "caption"):
        if isinstance(params.get(k), str):
            params[k] = tel_fix(params[k])
    if method in ("sendMessage", "editMessageText") and "parse_mode" not in params:
        params["parse_mode"] = "HTML"
        params.setdefault("link_preview_options", {"is_disabled": True})

    def build(kb):
        ps = dict(params, reply_markup=kb) if "reply_markup" in params else params
        return urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/{method}", data=urllib.parse.urlencode(
            {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v) for k, v in ps.items()}).encode())
    res = _tg_painted(build, params.get("reply_markup"))
    if not res.get("ok"):
        raise RuntimeError(res)
    return res["result"]


def subs():
    try:
        d = json.loads(DATA.read_text(encoding="utf-8"))
        return [s["id"] for q in d["queues"] for s in q["subs"]] or [str(q["q"]) for q in d["queues"]]
    except Exception:  # noqa: BLE001
        return []


def who(uid):
    return hashlib.sha256(f"{TOKEN[-12:]}:{uid}".encode()).hexdigest()[:16]


def who_in(uid, salt):
    """A different code for the same person in each place (a house's votes): nobody can link a house to the person's other records."""
    return hashlib.sha256(f"{TOKEN[-12:]}:{salt}:{uid}".encode()).hexdigest()[:12]


CUR_ST = {}


# The records that put a person's code (or the moment they wrote) next to a street or a house. bot.json is public and the same code stands
# in the subscriptions, so these are saved only as one encrypted block, st["prv"]; in memory they are ordinary fields and are used as before.
PRIVATE = ("missn", "lastmiss", "learn", "ren", "ut", "hv", "hsp", "nf", "oq", "found", "nm", "held", "unkq", "tip", "apend", "pl", "bans", "warn", "ct", "adv", "cs", "csw", "col", "ms", "rk", "mvl", "lt", "sn", "cmp", "lrm", "reports", "ask", "askn", "gpend", "mk", "web", "acc", "day", "cv")


def _prv_stream(raw, nonce):
    k = hashlib.sha256(("streets:" + TOKEN).encode()).digest()
    ks = b"".join(hashlib.sha256(k + nonce + i.to_bytes(4, "big")).digest() for i in range(len(raw) // 32 + 1))
    return bytes(x ^ y for x, y in zip(raw, ks))


def _prv_nonce(raw):
    """Made from the content: the same records give the same text, so bot.json does not change (and is not committed) for nothing."""
    return hmac.new(("streets-n:" + TOKEN).encode(), raw, hashlib.sha256).digest()[:16]


def seal(st):
    """What is written to bot.json: a copy of st where the PRIVATE records are one encrypted block. st itself is not changed."""
    out = {k: v for k, v in st.items() if k not in PRIVATE and k != "prv"}
    prv = {k: st[k] for k in PRIVATE if k in st}
    if prv:
        raw = zlib.compress(json.dumps(prv, ensure_ascii=False).encode(), 9)
        nonce = _prv_nonce(raw)
        out["prv"] = base64.b64encode(nonce + _prv_stream(raw, nonce)).decode()
    return out


def unseal(st):
    """The opposite of seal(). A file from before the encryption has these records in the clear: they are read as they are."""
    t = st.pop("prv", None)
    if t:
        try:
            b = base64.b64decode(t)
            raw = _prv_stream(b[16:], b[:16])
            if not hmac.compare_digest(_prv_nonce(raw), b[:16]):
                raise ValueError("another bot token?")
            st.update(json.loads(zlib.decompress(raw)))
        except Exception as e:  # noqa: BLE001
            print("bot: the private records were not read, starting them anew:", type(e).__name__, e)
    return st


def load():
    global CUR_ST
    try:
        st = unseal(json.loads(STATE.read_text(encoding="utf-8")))
    except Exception:  # noqa: BLE001
        st = {}
    st.setdefault("offset", 0)
    st.setdefault("reports", [])
    if any(k[:1].isdigit() for k in st.get("fw") or {}):         # till 31.12 the keys held the administrator's id: this file is public
        st["fw"] = {fw_key(*k.split(":", 1)) if k[:1].isdigit() else k: v for k, v in st["fw"].items()}
    st.pop("vb_from", None)          # the Viber channel owner's id was kept here till 29.12: this file is public
    CUR_ST = st
    return st


def vb(html_text, st=None, mirror_fb=True):
    """Send to Viber and, by default, try the independent Facebook mirror too."""
    try:
        import viber
        return viber.post(st if st is not None else CUR_ST, html_text, mirror_fb=mirror_fb)
    except Exception as e:  # noqa: BLE001
        print("bot: viber mirror failed", type(e).__name__)
        return False


def vb_tomorrow_text(day, data, nj):
    """«Завтра» for Viber as text (no picture there): one line per черга or group of підчерги."""
    import card
    rows, ann = card.tomorrow_rows(data, nj, day)
    hm = lambda iv: ", ".join(f"{card._hm(a)}–{card._hm(b)}" for a, b in iv)
    lines = []
    for lab, off, mb in card.tomorrow_groups(rows, ann):
        parts = ([f"⬛ немає світла {hm(off)}"] if off else []) + ([f"🟧 можливо {hm(mb)}"] if mb else [])
        lines.append(f"{lab}: " + ("; ".join(parts) if parts else "світло є"))
    head = (f"🌙 Завтра, {day.day} {card.MONTHS[day.month - 1]} — " +
            ("ХМВА вже оголосила відключення." if ann else "коли може не бути світла за графіком. ХМВА ще не оголошувала відключень на завтра."))
    return head + "\n\n" + "\n".join(lines) + "\n\n⬛ — світла не буде, 🟧 — можливо за графіком."


def vb_ask(now=None):
    """The support line of the morning post in Viber and Facebook: on Wednesdays only (Sunday evening has its own), not every day."""
    now = now or datetime.datetime.now(KYIV)
    if ask.ON:                                     # the weekly post with a picture asks instead (ask.py)
        return ""
    return f"💛 Сайт і боти безкоштовні й без реклами — працюють завдяки вашій підтримці: {JAR}" if now.weekday() == 2 else ""


def vb_board_text(html_text, now=None):
    """The morning post for Viber: the Telegram board without its Telegram-only lines (it is not edited there)."""
    import viber
    t = viber.plain(html_text)
    t = re.split(r"\n[^\n]*Оновлено о \d\d:\d\d", t)[0].rstrip()
    return (t + "\n\n📢 Нові оголошення ХМВА — окремими повідомленнями тут."
            "\n🔔 Повідомлення лише для своєї підчерги — у Telegram-боті @svitlokherson_bot"
            + ("\n\n" + vb_ask(now)).rstrip())


# dangerous-weather warnings of the regional hydrometeorological centre (news.json "weather", made by news.py from t.me/kherson_pogoda):
# one line in the morning board (Telegram) and the morning picture (Viber/Facebook); a post of its own only for the dangerous kinds
WEATHER_ON = True     # approved by the owner 26.12
WX_SEVERE = {"ice", "snow", "frost", "storm", "heat"}
WX_EMO = {"ice": "🧊", "snow": "❄️", "frost": "🥶", "storm": "⛈️", "heat": "🔥", "fog": "🌫️", "wind": "💨", "rain": "🌧️"}   # \ufe0f: colour on Windows
WX_TIP = {"ice": "🚶 Взуття з рифленою підошвою, дрібні кроки, тримайтеся поручнів. Літнім людям краще без потреби не виходити.\n🚗 Водіям — менша швидкість і більша дистанція.",
          "snow": "🚶 Обережно на тротуарах і сходах, виходьте заздалегідь.\n🚗 Водіям — менша швидкість і більша дистанція.",
          "frost": "🧣 Одягайтеся шарами, провідайте літніх сусідів. Не обігрівайте житло газовою плитою чи генератором у приміщенні.",
          "storm": "⚡ Не стійте під деревами й біля рекламних щитів, заздалегідь зарядіть телефон і павербанк.",
          "heat": "💧 Пийте воду, уникайте сонця з 11 до 17 години, не паліть багаття.",
          "fog": "🚶 Вдягніть щось світле або світловідбивне, переходьте дорогу лише на переходах.\n🚗 Водіям — ближнє світло й менша швидкість.",
          "wind": "🌳 Обходьте дерева, дроти й рекламні щити, приберіть речі з балкона.",
          "rain": "☔ Обходьте калюжі біля дротів і ям, взуття — що не промокає."}
WX_LEVEL = {1: "І рівень небезпечності (жовтий)", 2: "ІІ рівень небезпечності (помаранчевий)", 3: "ІІІ рівень небезпечності (червоний)"}


def wx_live(now, nj=None):
    """Warnings still worth telling: today's (a night/morning one only till 13:00) and, from 12:00, tomorrow's."""
    nj = nj if nj is not None else _news()
    today, tm = now.date().isoformat(), (now.date() + datetime.timedelta(days=1)).isoformat()
    return [w for w in nj.get("weather") or [] if w.get("text") and
            (w.get("day") == today and not (w.get("am") and now.hour >= 13) or w.get("day") == tm and now.hour >= 12)]


def _lowfirst(t):
    return t[:1].lower() + t[1:] if len(t) > 1 and not t[1:2].isupper() else t


def wx_line(now, nj=None):
    """Today's warning as one line for the morning board, or ""."""
    if not WEATHER_ON:
        return ""
    for w in wx_live(now, nj):
        if w["day"] == now.date().isoformat():
            return f"{WX_EMO.get((w.get('kinds') or [''])[0], '⚠️')} <b>Синоптики попереджають:</b> {html.escape(_lowfirst(w['text']))}."
    return ""


def wx_text(w, now):
    d = datetime.date.fromisoformat(w["day"])
    when = ("сьогодні" if d == now.date() else "завтра") + f", {_day(d)}"
    ks = w.get("kinds") or []
    tips = [WX_TIP[k] for k in ks if k in WX_TIP][:2]
    return (f"{WX_EMO.get(ks[0] if ks else '', '⚠️')} <b>Синоптики попереджають: {when}</b>\n{html.escape(w['text'])}.\n"
            f"⚠️ {WX_LEVEL.get(w.get('level', 1), WX_LEVEL[1])}." + ("\n\n" + "\n".join(tips) if tips else "") +
            "\n\n<i>Джерело: Херсонський обласний центр з гідрометеорології</i>")


def weather_post(st, now=None):
    """A dangerous warning (ice, snow, frost, storm, heat, or level II–III) gets one quiet post in the channels (Telegram, Viber,
    Facebook) by day: once per warning and per day+kind, at most one such post a day. Fog/wind/rain of level I — only the morning line."""
    now = now or datetime.datetime.now(KYIV)
    if not WEATHER_ON or st.get("auto_off") or not channel_name() or not 7 <= now.hour < 21:
        return
    w8 = st.setdefault("wxp", {})
    if w8.get("d") == now.date().isoformat():
        return
    for w in wx_live(now):
        ks = set(w.get("kinds") or [])
        key = w["day"] + ":" + ",".join(sorted(ks & WX_SEVERE) or ["lvl"])
        if w.get("id") in w8.get("ids", []) or key in w8.get("keys", []) or not (ks & WX_SEVERE or w.get("level", 1) >= 2):
            continue
        w8["d"] = now.date().isoformat()
        w8["ids"] = (w8.get("ids", []) + [w.get("id")])[-30:]
        w8["keys"] = (w8.get("keys", []) + [key])[-30:]
        to_channel(wx_text(w, now), silent=True)
        return


HOWTO_ON = True       # weekly «how to find your підчерга» (approved by the owner 26.12)
STATS_ON = False      # our own totals of the past: hours without light (week, month), «світло давали вчасно N з M», accidents per week. Off since 01.01.2027,
                      # the owner's word: a wrong sum brings complaints. Announcements, the schedule and neighbours' reports of now are not touched
MONTH_ON = True       # the month in numbers (needs STATS_ON too)
MONTHS_NOM = ["січень", "лютий", "березень", "квітень", "травень", "червень", "липень", "серпень", "вересень", "жовтень", "листопад", "грудень"]
HOWTO = ("❓ <b>Як дізнатися свою підчергу за 10 секунд</b>\n\n"
         "1️⃣ Відкрийте сайт svitlo-kherson.github.io\n"
         "2️⃣ Напишіть вулицю й номер будинку (можна стару назву) — або натисніть «📍 Знайти мою адресу»\n"
         "3️⃣ Натисніть «⭐ Запам’ятати адресу» — наступного разу графік відкриється сам\n\n"
         "🔔 Щоб бот сам попереджав про відключення саме у вашій підчерзі — Telegram-бот @svitlokherson_bot, безкоштовно.")


WEEK_OFF = "🗓 Підсумок тижня більше не надсилаємо."


def howto_text(i):
    """The Monday post: how to find your підчерга, then in turn one more thing the site or the bot can do («howto» in rubrics.json)."""
    import rubric
    xs = rubric.DATA["howto"]
    i %= len(xs) + 1
    return HOWTO if not i else f"❓ <b>{xs[i - 1]['t']}</b>\n\n{xs[i - 1]['b']}"


def pin_post(st, now=None):
    """The post to pin in Viber and on Facebook: 30.12.2026, once (pin_post.py)."""
    import pin_post as pp
    pp.pin_post(st, now)


def city_rubric(st, now=None):
    """One «interesting» post a day about the city and home (rubric.py; off until the owner says yes)."""
    import rubric
    rubric.city_rubric(st, now)


def sunday_post(st, now=None, send=None):
    """Sunday 12:00: vacancies, a renamed street or a phone number worth keeping, in turn (sunday.py)."""
    if (now or datetime.datetime.now(KYIV)).date().isoformat() in HOLIDAYS:      # the day has a holiday post of its own
        return
    import sunday
    sunday.run(st, now, send)


def _light_week(st, now):
    if not STATS_ON:
        return ""
    try:
        import sunday
        return sunday.light_text(st, now)
    except Exception as e:  # noqa: BLE001
        print("bot: light of the week failed", type(e).__name__)
        return ""


def _week_has_dates(now):
    import rubric
    return rubric.ON and bool(rubric.week_dates(now.date()) or rubric.greeting(now.date()))      # a greeting is that day's post too


def weekly_extra(st, now=None):
    """Monday ~10:00 «how to find your підчерга» or another use of the site, the 1st of a month ~12:00 the month
    in numbers — in the Telegram channel (silent) and the Viber channel. Each once; nothing while auto_off."""
    now = now or datetime.datetime.now(KYIV)
    if st.get("auto_off") or not channel_name():
        return
    w = st.setdefault("wx2", {})
    day = now.date().isoformat()
    if HOWTO_ON and now.weekday() == 0 and 10 <= now.hour < 11 and w.get("howto") != day and not _week_has_dates(now) and day not in HOLIDAYS:
        w["howto"] = day
        i = w.get("howto_i", 0)
        w["howto_i"] = i + 1
        to_channel(howto_text(i), silent=True)
    if STATS_ON and MONTH_ON and now.day == 1 and 12 <= now.hour < 13 and w.get("month") != day:
        w["month"] = day
        t = month_text(st, now)
        if t:
            to_channel(t, silent=True)


def month_text(st, now):
    """«Грудень у цифрах»: hours without light by ХМВА's announcements, per черга, average per day (st["hist"])."""
    last = now.replace(day=1) - datetime.timedelta(days=1)
    pre = last.strftime("%Y-%m-")
    days = {d: v for d, v in (st.get("hist") or {}).items() if d.startswith(pre)}
    if len(days) < 5:
        return ""
    per_q = {}
    for v in days.values():
        for sub, m in v.items():
            per_q.setdefault(sub.split(".")[0], []).append(m)
    rows = [f"черга {q}: {sum(ms) / len(ms) / 60:.1f} год на день".replace(".", ",") for q, ms in sorted(per_q.items())]
    worst = max(days.items(), key=lambda kv: sum(kv[1].values()))
    return (f"📊 <b>{MONTHS_NOM[last.month - 1].capitalize()} у цифрах</b> (за оголошеннями ХМВА, {len(days)} днів)\n\n"
            "Скільки в середньому не було світла:\n" + "\n".join(rows) +
            f"\n\nНайважчий день — {int(worst[0][8:])}.{worst[0][5:7]}." +
            ("" if (now.month, now.day) == (1, 1) else          # the New Year posts have just asked
             f"\n\nСайт і боти безкоштовні й без реклами — працюють завдяки вашій підтримці: <a href=\"{JAR}\">підтримати</a> 💛"))


def vb_ann(st, now=None):
    """Each new ХМВА announcement of today → a short Viber post (the morning post there cannot be edited)."""
    now = now or datetime.datetime.now(KYIV)
    try:
        import viber
        v = st.get("vb") or {}
        if not ((viber.ON and viber.token()) or viber.facebook_enabled()) or st.get("auto_off"):
            return
        today = now.date().isoformat()
        if v.get("ann_d") != today:
            # no morning post in Viber today yet (the first day, or it failed at 07:00): post today's board now, by day only
            if 7 <= now.hour < 21 and (st.get("board") or {}).get("d") == today and v.get("catch_d") != today:
                st.setdefault("vb", {})["catch_d"] = today
                vb_today_pic(st, now, vb_board_text(board_text(now, st), now))
                viber.announcements(st, _news(), now)          # remembers what the post already has
            return
        viber.announcements(st, _news(), now, pic=lambda text, tall, wide: vb_ann_pic(st, text, tall, wide, now))
        viber.headsup(st, _news(), now)
    except Exception as e:  # noqa: BLE001
        print("bot: viber announcements failed", type(e).__name__)


def vb_ann_pic(st, text, tall, wide, now):
    """A ХМВА announcement → Viber as a tall picture with the text under it (Facebook gets the wide one). Only when no other picture
    is waiting; if it is not online in 8 minutes, the text goes alone (an announcement must not be late)."""
    if st.get("vb_pic"):
        return False
    if not vb_pic_queue(st, tall, text, now.date(), now, prefix="ann-" + now.strftime("%H%M"), fb_png=wide):
        return False
    st["vb_pic"]["late"] = 480
    return True


def sub_keyboard(prefix):
    """Buttons grouped by черга: one row per черга, «1.1 1.2 1.3»; plus «open the schedule» inside Telegram."""
    ids = subs()
    groups = {}
    for s_ in ids:
        groups.setdefault(s_.split(".")[0], []).append(s_)
    ic = {"off": "🔌", "on": "💡", "g": "🗓", "sub": "🔔", "subm": "🌅"}.get(prefix, "")
    rows = [[{"text": f"{ic} {x}", "callback_data": f"{prefix}_{x}"} for x in g] for g in groups.values()]
    rows.append([{"text": "🗓 Дізнатися свою підчергу", "web_app": {"url": SITE}}])
    return {"inline_keyboard": rows}


# ---------- schedule answers: /grafik, /zaraz, /zavtra, /novyny, /telefony ----------
def _mins(t):
    h, m = t.split(":")
    return int(h) * 60 + int(m)


def _iv(a, b):
    x, y = _mins(a), _mins(b)
    return (x, y if y > x else y + 1440)


def _in(now_m, a, b):
    x, y = _iv(a, b)
    return x <= now_m < y or x <= now_m + 1440 < y



def _news():
    try:
        nj = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    return _of_today(nj, datetime.datetime.now(KYIV).date())


def _of_today(nj, today):
    """news.json written before midnight (the channels did not open since): what was «завтра» is today, and yesterday's hours are nobody's."""
    if not nj.get("date") or nj["date"] >= today.isoformat():
        return nj
    nx = nj.get("next") or {}
    if not nj.get("ann_d") and any(p.get("items") and not p.get("cancel") for p in nj.get("posts") or []):
        nj = dict(nj, ann_d=nj["date"])
    if nx.get("date") == today.isoformat():
        return dict(nj, date=today.isoformat(), posts=nx.get("posts") or [], next={})
    return dict(nj, posts=[], next={})


def _queues():
    try:
        return json.loads(DATA.read_text(encoding="utf-8")).get("queues", [])
    except Exception:  # noqa: BLE001
        return []


def announced(sub, key="posts"):
    """ХМВА announcements for this підчерга (today or, with key="next", tomorrow): [(from, to)]."""
    nj = _news()
    lst = nj.get("posts", []) if key == "posts" else (nj.get("next") or {}).get("posts", [])
    out = []
    for p in lst:
        if p.get("cancel"):
            continue
        for it in p.get("items") or []:
            if (sub in (it.get("subs") or []) or sub.split(".")[0] in (it.get("subs") or [])) and it.get("from") and it.get("to"):
                out.append((it["from"], it["to"]))
    return list(dict.fromkeys(out))


ANN_H = {}      # {"2026-12-30": [[["2.1", …], "21:00", "00:00"], …]} — the announced outages of yesterday and today (saved in st["annh"])


def ann_remember(st):
    """After midnight news.json knows nothing of yesterday's «21:00–00:00», and «немає» written during it became an accident at 00:01 (31.12)."""
    for d, v in (st.get("annh") or {}).items():
        ANN_H.setdefault(d, v)
    nj = _news()
    if nj.get("date"):
        w = [[it["subs"], it["from"], it["to"]] for p in nj.get("posts") or [] if not p.get("cancel")
             for it in p.get("items") or [] if it.get("subs") and it.get("from") and it.get("to")]
        if w or nj["date"] in ANN_H:
            ANN_H[nj["date"]] = w
    for d in sorted(ANN_H)[:-2]:
        ANN_H.pop(d)
    st["annh"] = dict(ANN_H)


def windows_over(sub, now, sched=False):
    """The outages of yesterday and today that are already over: [(start_ts, end_ts)]. sched — the hours of the schedule too."""
    out, q = [], sub.split(".")[0]
    today = datetime.datetime.fromtimestamp(now, KYIV).replace(hour=0, minute=0, second=0, microsecond=0)
    times = next((x.get("times") for x in _queues() if str(x.get("q")) == q), None) or [] if sched else []
    for day in (today, today - datetime.timedelta(days=1)):
        d = day.date().isoformat()
        wins = announced(sub) if _news().get("date") == d else [(a, b) for ss, a, b in ANN_H.get(d) or [] if sub in ss or q in ss]
        for a, b in list(wins) + [tuple(x) for x in times]:
            x, y = _iv(a, b)
            if now >= day.timestamp() + y * 60:
                out.append((day.timestamp() + x * 60, day.timestamp() + y * 60))
    return out


def ann_ended(sub, now=None):
    """The announced outages of this підчерга (yesterday's too) that are already over: [(start_ts - 20 min, end_ts)]."""
    try:
        return [(a - 20 * 60, b) for a, b in windows_over(sub, now or time.time())]
    except Exception:  # noqa: BLE001
        return []


def after_end(sub, now=None, within=3 * 3600):
    """«18:00» — the end of today's announced outage of this підчерга that ended last, if less than `within` ago and the
    підчерга is not in another announced outage now: «немає» after it means light was not given back (not a new accident)."""
    now = now or time.time()
    try:
        if sched_now(sub, datetime.datetime.fromtimestamp(now, KYIV))[0] == "ann":
            return ""
        ends = [b_ for _, b_ in ann_ended(sub, now) if now - b_ < within]
    except Exception:  # noqa: BLE001
        return ""
    return datetime.datetime.fromtimestamp(max(ends), KYIV).strftime("%H:%M").replace("00:00", "24:00") if ends else ""


def why_dark(sub, now=None, st=None):
    """«Немає» while sched_now says «on» / «maybe»: is it really unexplained? ('early', «15:00», by) — switched off a little before the next
    outage (31.12, 14:47: 6.2, announced from 15:00, was called an accident); ('late', «21:00», "") — the outage has just ended;
    ('after', «21:00», "") — it ended up to 3 hours ago and light was not given back; ("", "", "") — nothing explains it;
    ('official', "", "") — ХМВА itself wrote about the accident (01.01: the buttons and private answers did not mention it).
    st — the reports: two neighbours who wrote «є» after the end mean light did come back, and this is something new."""
    now = now or datetime.datetime.now(KYIV)
    k = sched_now(sub, now)
    if k[0] not in ("on", "maybe"):
        return "", "", ""
    if AB_NOW.get("why") == "official":
        return "official", "", ""
    late = ended_recently(sub, now)
    if late:
        return "late", late, ""
    if k[0] == "on" and near_off(k, now) and not (st and dark_before(st, sub, k[1], now)):
        return "early", k[1], k[2]
    af = after_end(sub, now.timestamp())
    if af and st is not None:
        t = now.timestamp()
        end = max((b for _, b in ann_ended(sub, t)), default=t)
        if len({r["u"] for r in st.get("reports") or [] if r["s"] == sub and not r["off"] and end <= r["t"] <= t}) >= 2:
            af = ""
    return ("after", af, "") if af else ("", "", "")


def dark_before(st, sub, start, now):
    """Two neighbours were without light more than 35 minutes before the outage at `start`, and light did not come back since: it is not
    «switched off a little early» (01.01, 14:30: 3.2 dark since 13:38 was «вимкнули раніше: мали о 15:00»)."""
    t, ends = now.timestamp(), [b for _, b in windows_over(sub, now.timestamp(), sched=True)]
    left = (_mins(start) - now.hour * 60 - now.minute) % 1440
    cut = t + (left - 1440 if left > 720 else left) * 60 - 35 * 60         # `start` may have passed already
    rows = [r for r in (st.get("reports") or []) + web_rows(st) if r["s"] == sub and max(ends, default=0) <= r["t"] <= t]
    on = {}
    for r in rows:
        if not r["off"]:
            on[r["u"]] = max(on.get(r["u"], 0), r["t"])
    back = sorted(on.values())[-2] if len(on) >= 2 else 0
    return len({r["u"] for r in rows if r["off"] and back < r["t"] < cut}) >= 2


def cap(t):
    return t[:1].upper() + t[1:]


def may_off(st, sub, k):
    """No light in the hours of the schedule, and ХМВА announced nothing: most likely the schedule, not an accident (the owner's choice 01.01.2027,
    «1.2 отключили по графику» was answered with «схоже на аварію»). Dark since long before those hours — then it is not the schedule."""
    if not by_plan(st, sub, k):
        return ("світла не було ще до годин за графіком, і ХМВА нічого не оголошувала — схоже на аварію.\n"
                "📞 Аварійна: <b>1549</b> або <b>(0552) 48-06-20</b>.")
    return (f"схоже, вимкнули за графіком, до <b>{k[2]}</b>. ХМВА цього відключення не оголошувала.\n"
            f"Не дадуть о <b>{k[2]}</b> — телефонуйте <b>1549</b> або <b>(0552) 48-06-20</b>.")


def by_plan(st, sub, k):
    return k[0] == "maybe" and not (st and dark_before(st, sub, k[1], datetime.datetime.now(KYIV)))


def why_text(w):
    """The same reason in words, for the answers in the chat and in private («» when there is none)."""
    if w[0] == "official":                # the words of the chat's answer
        return f"зараз <b>аварійні відключення в Херсоні</b>, графік може не діяти (офіційне повідомлення {ab_when(AB_NOW)}). Коли дадуть світло, поки не відомо.\n📞 Аварійна: <b>1549</b> або <b>(0552) 48-06-20</b>."
    return {"early": f"{'ХМВА оголосила відключення' if w[2] == 'ann' else 'за графіком відключення можливе'} з <b>{w[1]}</b> — схоже, вимкнули трохи раніше.",
            "late": f"відключення закінчилося о <b>{w[1]}</b>. Часто вмикають із затримкою 15–40 хвилин. Не буде й за годину — "
                    "залиште заявку: <b>1549</b> або <b>(0552) 48-06-20</b>.",
            "after": f"світло мали дати о <b>{w[1]}</b>, але його досі не повернули.\n"
                     "📞 Залиште заявку: <b>1549</b> або <b>(0552) 48-06-20</b> — що більше заявок, то швидше бачать масштаб."}.get(w[0], "")


def ann_day(now=None):
    """ХМВА is announcing outages today — then they, not the bare schedule, say who is really without light."""
    now = now or datetime.datetime.now(KYIV)
    nj = _news()
    return nj.get("date") == now.date().isoformat() and any(
        it.get("subs") for p in nj.get("posts", []) if not p.get("cancel") for it in p.get("items") or [])


def ann_wait(now=None):
    """ХМВА announces every day, but nothing for today yet (after midnight): the schedule says only that light MAY be off now.
    31.12, 00:30: «немає до 03:00» about 1.3, 4.2 and 4.3, while the neighbours wrote «є». sched_now still says «sched»: a «немає»
    in these hours is no accident; only the words change. A week without announcements — the schedule is all we have again."""
    now = now or datetime.datetime.now(KYIV)
    if ann_day(now):
        return False
    try:
        return 1 <= (now.date() - datetime.date.fromisoformat(_news().get("ann_d") or "")).days <= 7
    except ValueError:
        return False


def sched_now(sub, now=None):
    """('ann', from, to) — ХМВА announced an outage now; ('sched', from, to) — the schedule has no light now;
    ('on', next_off) — by the schedule and the announcements there should be light."""
    now = now or datetime.datetime.now(KYIV)
    nm = now.hour * 60 + now.minute
    q = next((x for x in _queues() if str(x.get("q")) == sub.split(".")[0]), None)
    times = [tuple(t) for t in (q or {}).get("times") or []]
    ann = announced(sub)
    cur = next(((a, b) for a, b in ann if _in(nm, a, b)), None)
    if cur:
        return ("ann",) + cur
    cur = next(((a, b) for a, b in times if _in(nm, a, b)), None)
    nxt_a = sorted(((_iv(a, b)[0] - nm) % 1440, a) for a, b in ann if _iv(a, b)[0] > nm)
    aday = ann_day(now)
    if cur and not aday:
        return ("sched", cur[0], "24:00" if cur[1] == "00:00" else cur[1])
    if nxt_a:
        return ("on", nxt_a[0][1], "ann")
    if cur:
        # on a day ХМВА announces outages, an unannounced window of the schedule is only possible, not certain
        return ("maybe", cur[0], "24:00" if cur[1] == "00:00" else cur[1])
    nxt = sorted(((_iv(a, b)[0] - nm) % 1440, a) for a, b in times) if times else []
    return ("on", nxt[0][1] if nxt else "", "maybe" if aday or ann_wait(now) else "sched")


GRACE = 40   # minutes: after an outage light usually comes back with some delay — not an accident yet


def ended_recently(sub, now=None, mins=GRACE):
    """«16:00» when an outage of this підчерга (announced, or by the schedule on a day without announcements) ended
    less than `mins` minutes ago — light is often switched back on a little late."""
    now = now or datetime.datetime.now(KYIV)
    nm = now.hour * 60 + now.minute
    q = next((x for x in _queues() if str(x.get("q")) == sub.split(".")[0]), None)
    wins = list(announced(sub)) + ([] if ann_day(now) else [tuple(t) for t in (q or {}).get("times") or []])
    if ann_wait(now):       # 01.01, 00:33: «відключення закінчилося о 24:00» about 2.3, which ХМВА had left out in the evening; ann_ended below knows
        wins = [w for w in wins if _iv(*w)[1] % 1440]
    for a, b in wins:
        end = _iv(a, b)[1] % 1440
        if 0 <= (nm - end) % 1440 < mins:
            return "24:00" if b == "00:00" else b
    ends = [b for _, b in ann_ended(sub, now.timestamp()) if 0 <= now.timestamp() - b < mins * 60]      # yesterday's «21:00–00:00»
    return f"{datetime.datetime.fromtimestamp(max(ends), KYIV):%H:%M}".replace("00:00", "24:00") if ends else ""


def sched_line(sub, now=None):
    k = sched_now(sub, now)
    if k[0] == "ann":
        return f"ХМВА оголосила відключення {sub} з {k[1]} до {k[2]}"
    if k[0] == "sched" and ann_wait(now):
        return f"у {sub} за графіком світла може не бути до {k[2]}, але ХМВА на сьогодні ще нічого не оголошувала"
    if k[0] == "sched":
        return f"у {sub} зараз відключення за графіком — до {k[2]}"
    if k[0] == "maybe":
        return f"у {sub} світло поки є: ХМВА не оголошувала (за графіком можуть вимкнути до {k[2]})"
    return f"у {sub} зараз <b>має бути світло</b>" + ((f" (ХМВА оголосила відключення о {k[1]})" if k[2] == "ann" else f" (наступне можливе за графіком — о {k[1]})") if k[1] else "")


def _left(m):
    """45 → «через 45 хв», 80 → «через 1 год 20 хв»."""
    m = int(m) % 1440
    h, mm = divmod(m, 60)
    return "через " + (f"{h} год" if h else "") + (" " if h and mm else "") + (f"{mm} хв" if mm or not h else "")



def _windows(times, ann, maybe):
    """The outage windows of the day: [(from, to, kind)]. Announced ones are certain; on a day of announcements the schedule
    windows that ХМВА did not announce are only «possible» (and the ones an announcement already covers are dropped);
    on a day without announcements the schedule is what we have."""
    wins = [(a, b, "ann") for a, b in ann]
    for a, b in times:
        x, y = _iv(a, b)
        if maybe and any(x < _iv(c, d)[1] and _iv(c, d)[0] < y for c, d in ann):
            continue                                  # an announcement already covers this window
        wins.append((a, b, "maybe" if maybe else "sched"))
    return sorted(wins, key=lambda w: _iv(w[0], w[1])[0])


def hour_grid(times, ann, nm, maybe=False):
    """The day as a grid: four rows of six hours, one emoji = one hour (a hour counts as «no light» when the outage covers its
    second half; exact minutes are in the list below). 🟨 light, ⬛ no light, 🟧 only possible by the schedule, ▶ the row with now."""
    wins = _windows(times, ann, maybe)
    now_h = nm // 60

    def cell(h):
        t = h * 60 + 30
        kinds = {k for a, b, k in wins if _in(t, a, b)}
        if kinds & {"ann", "sched"}:
            return "⬛"
        if "maybe" in kinds and h >= now_h:           # an hour already gone that ХМВА did not announce most likely had light
            return "🟧"
        return "🟨"
    rows, seen = [], set()
    for r in range(4):
        cells = [cell(h) for h in range(r * 6, r * 6 + 6)]
        seen.update(cells)
        rows.append(f"<code>{'▶' if r * 6 <= now_h < r * 6 + 6 else ' '} {r * 6:02d}–{r * 6 + 6:02d}</code> {''.join(cells)}")
    legend = "🟨 світло є  ⬛ немає" + ("  🟧 можливо" if "🟧" in seen else "") + "  ▶ зараз"
    return "\n".join(rows) + "\n" + legend


def _plan_rows(times, ann, nm, maybe):
    """The outages of the day as a list: (start, text)."""
    b24 = lambda b: "24:00" if b == "00:00" else b  # noqa: E731
    rows = []
    for a, b, kind in _windows(times, ann, maybe):
        x = _iv(a, b)[0]
        label = f"{a}–{b24(b)}"
        if _in(nm, a, b):
            note = {"ann": "зараз · ХМВА оголосила", "sched": "зараз · за графіком", "maybe": "зараз, можливо · за графіком"}[kind]
            rows.append((x, f"{'🔌' if kind != 'maybe' else '🟠'} <b>{label}</b> — {note}"))
        elif x < nm:
            if kind == "maybe":
                continue                       # gone and never announced by ХМВА: most likely there was light (the grid shows 🟨 too)
            rows.append((x, f"✔️ {label} — вже минуло"))
        else:
            rows.append((x, {"ann": f"📢 <b>{label}</b> — ХМВА оголосила",
                             "sched": f"🗓 <b>{label}</b> — за графіком",
                             "maybe": f"🟠 <b>{label}</b> — можливо (за графіком)"}[kind]))
    return rows


def status_text(sub, now=None):
    now = now or datetime.datetime.now(KYIV)
    nm = now.hour * 60 + now.minute
    q = next((x for x in _queues() if str(x.get("q")) == sub.split(".")[0]), None)
    times = [tuple(t) for t in (q or {}).get("times") or []]
    ann = announced(sub)
    wait = ann_wait(now)
    maybe = ann_day(now) or wait     # ХМВА announces today: they, not the bare schedule, say who is really without light
    b24 = lambda b: "24:00" if b == "00:00" else b  # noqa: E731
    lines = [f"🗓 <b>Підчерга {sub}</b> · {_day(now.date())}"]
    cur = next(((a, b) for a, b in ann if _in(nm, a, b)), None)
    if cur:
        lines.append(f"🔌 <b>Зараз світла немає</b>\nУвімкнуть орієнтовно о <b>{cur[1]}</b> ({_left(_iv(*cur)[1] - nm)}) — за оголошенням ХМВА.")
    else:
        cur = next(((a, b) for a, b in times if _in(nm, a, b)), None)
        nxt_a = sorted(((_iv(a, b)[0] - nm) % 1440, a) for a, b in ann if _iv(a, b)[0] > nm)
        if cur and not maybe:
            lines.append(f"🔌 <b>Зараз світла немає</b> (за графіком)\nУвімкнуть о <b>{b24(cur[1])}</b> ({_left(_iv(*cur)[1] - nm)}).")
        elif cur and wait:
            lines.append(f"❔ <b>Чи є світло, точно невідомо</b>\nЗа графіком його може не бути до <b>{b24(cur[1])}</b>. ХМВА на сьогодні ще нічого не оголошувала.")
        elif nxt_a:
            lines.append(f"💡 <b>Зараз світло є</b>\nНаступне відключення — о <b>{nxt_a[0][1]}</b> ({_left(nxt_a[0][0])}), так оголосила ХМВА.")
        elif cur:
            lines.append(f"💡 <b>Світло поки є</b>\nХМВА для {sub} відключення не оголошувала. За графіком можуть вимкнути до {b24(cur[1])}.")
        else:
            nxt = sorted(((_iv(a, b)[0] - nm) % 1440, a) for a, b in times) if times else []
            lines.append("💡 <b>Зараз світло є</b>" + (
                ((f"\nСьогодні вже вимикали ({', '.join(f'{x}–{b24(y)}' for x, y in ann)}). Нових відключень ХМВА поки не оголошувала." if ann else
                  f"\nХМВА для {sub} ще нічого не оголошувала.") +
                 f" За графіком найближче можливе відключення — о <b>{nxt[0][1]}</b> ({_left(nxt[0][0])})." if maybe else
                 f"\nНаступне відключення — о <b>{nxt[0][1]}</b> ({_left(nxt[0][0])}).") if nxt else ""))
    no, _, aft = neighbours_off(sub) if lines[1].startswith("💡") else (0, "", "")
    if no:                                 # «Зараз світло є» while neighbours say there is none: say it is the schedule, and warn
        lines[1] = lines[1].replace("💡 <b>Зараз світло є</b>", "💡 <b>За графіком світло є</b>", 1).replace(
            "💡 <b>Світло поки є</b>", "💡 <b>За графіком світло поки є</b>", 1)
        lines.insert(2, (f"⚠️ <b>Але після {aft} світло, схоже, не повернули:</b> {neigh(no)} з {sub} написали, що світла немає"
                         if aft else f"⚠️ <b>Але {neigh(no)} з {sub} за останню годину написали, що світла немає</b>") +
                        (f". {cap(may_off(CUR_ST, sub, ('maybe', cur[0], b24(cur[1]))))}" if cur and not aft else
                         f"{'' if aft or why_dark(sub, now)[0] == 'early' else ' — схоже на аварію'}.\n📞 Аварійна Херсонобленерго: (0552) 48-06-20"))
    if lines[1].startswith("❔"):
        no, yes = neighbours_off(sub)[0], neighbours_back(sub)
        if no or yes:
            lines.insert(2, f"👥 {neigh(no or yes)} з {sub} за останню годину написали, що світл{'а немає' if no else 'о є'}.")
    nb = neighbours_back(sub) if lines[1].startswith("🔌") else 0
    if nb:
        lines.insert(2, "👥 Сусіди повідомляють, що світло <b>вже є</b> — можливо, відключення закінчилось раніше.")
    rows = _plan_rows(times, ann, nm, maybe)
    if rows:
        lines.append("\n🕐 <b>Сьогодні по годинах</b> (клітинка = 1 година):\n" + hour_grid(times, ann, nm, maybe))
        lines.append("\n📋 <b>Точний час:</b>\n" + "\n".join(r for _, r in rows))
        if any("можливо (за графіком)" in r or "зараз, можливо" in r for _, r in rows):
            lines.append("<i>«Можливо» — так буде за графіком, але ХМВА цього відключення не оголошувала. Вірте оголошенню ХМВА.</i>")
    tm = announced(sub, "next")
    if tm:
        lines.append("\n📆 <b>На завтра (оголошення ХМВА):</b>\n" + "\n".join(f"📢 <b>{a}–{b24(b)}</b>" for a, b in tm))
    lines.append("\n<i>Час орієнтовний — диспетчер Херсонобленерго може змінити.</i>")
    return "\n".join(lines)


def evening_line(sub, now=None):
    """From 20:00: tomorrow in one line, at the top of the answer — in the evening people plan the morning."""
    now = now or datetime.datetime.now(KYIV)
    if now.hour < 20:
        return ""
    return tomorrow_line(sub)


def tomorrow_line(sub):
    """Tomorrow for one підчерга in one line: the announcement if there is one, otherwise the schedule."""
    b24 = lambda b: "24:00" if b == "00:00" else b  # noqa: E731
    tm = announced(sub, "next")
    if tm:
        return "🌙 <b>Завтра</b> ХМВА оголосила: без світла " + ", ".join(f"<b>{a}–{b24(b)}</b>" for a, b in tm) + "."
    q = next((x for x in _queues() if str(x.get("q")) == sub.split(".")[0]), None)
    times = (q or {}).get("times") or []
    if not times:
        return ""
    return "🌙 <b>Завтра</b> за графіком можливо без світла: " + ", ".join(f"{a}–{b24(b)}" for a, b in times) + "."


def status_parts(sub, now=None):
    """The answer (is there light, when it changes) and, apart, the details (the hours as squares, the announcements, the schedule).
    For the people who need only the answer — children, pensioners — the details are folded away."""
    t = status_text(sub, now)
    first, _, rest = t.partition("\n")
    head, _, tail = rest.partition("\n\n")
    details = (first.replace("🗓", "📋", 1) + "\n<i>Підчерга — це номер групи будинків: від неї залежить, коли вимикають світло.</i>\n\n" + tail).strip()
    fl = fact_line(saved_facts().get(sub))
    if fl:
        details += "\n\n" + fl
    ev = evening_line(sub, now)
    if ev and len(head) + len(ev) < 255 and head.count("\n") < 3:
        head += "\n" + ev
    elif ev:
        details = ev + "\n\n" + details          # the short answer is full already: tomorrow goes first in the details
    return ab_head(sub, head), details


def ab_affects(sub):
    """The red bar is up for this підчерга: an official accident post (the whole city) or neighbours of its черга."""
    a = AB_NOW
    if not a or not sub:
        return False
    return a.get("why") == "official" or str(sub).split(".")[0] in {str(x).split(".")[0] for x in a.get("subs") or []}


def ab_head(sub, head):
    """27.12: during an accident the answer must not open with «💡 За графіком світло є» — the first line says the accident,
    the schedule comes after it, softly. Heads that already say «немає світла» stay as they are."""
    if not ab_affects(sub) or not head.startswith("💡"):
        return head
    first, _, rest = head.partition("\n")
    plain = re.sub(r"</?b>", "", first).replace("💡", "", 1).strip().replace("Зараз світло є", "За графіком світло є", 1)
    return ("⚡ <b>Зараз аварійні відключення — світла може не бути</b>\n"
            f"💡 {plain} — але графік зараз може не діяти." + (f"\n{rest}" if rest else "") +
            ("" if "48-06-20" in rest else "\n📞 Немає світла: 1549 або (0552) 48-06-20"))


def status_full(sub, now=None):
    """The whole answer unfolded. During an accident it must not say «Зараз світло є» either (01.01, «5.2 коли відключать»)."""
    first, _, rest = status_text(sub, now).partition("\n")
    head, sep, tail = rest.partition("\n\n")
    return first + "\n" + ab_head(sub, head) + sep + tail


def saved_facts():
    """The facts as the last loop wrote them to reports.json (the same the site shows)."""
    try:
        return json.loads(OUT.read_text(encoding="utf-8")).get("facts") or {}
    except Exception:  # noqa: BLE001
        return {}


def status_folded(sub, now=None, line=None):
    """The same answer everywhere: first the answer, then the подчерга (or the address), the details folded."""
    head, details = status_parts(sub, now)
    return f"{head}\n\n{line or f'📍 Підчерга <b>{sub}</b>'}\n\n<blockquote expandable>{details}</blockquote>"


META_V = 17
DESCRIPTION = ("💡 Світло Херсон — графік відключень світла за вашою адресою.\n\n"
               "📍 Напишіть адресу, наприклад «Перекопська 146» — бот скаже, коли не буде світла і коли дадуть.\n"
               "🔔 Напише, коли ХМВА оголосить відключення, і нагадає за 30 хв.\n"
               "🔌 Немає світла? Натисніть кнопку, і сусіди побачать.\n"
               "🖼 Картинка графіка для рідних у Viber.\n"
               "🔎 У будь-якому чаті: @svitlokherson_bot Перекопська 146.\n\n"
               "Безкоштовно і без реклами.\n\n"
               "ℹ️ Неофіційний бот, його робить один Херсонець у вільний час. Це не ХМВА і не Херсонобленерго.")
SHORT_DESCRIPTION = "Графік відключень світла в Херсоні за адресою. Робить один Херсонець, це не ХМВА і не Обленерго."
COMMANDS = [("mij", "🗓 Мій графік"), ("kartynka", "🖼 Картинка графіка для Viber"), ("pidpys", "🔔 Сповіщення про відключення"),
            ("nalashtuvannia", "⚙️ Налаштування сповіщень"), ("nemae", "🔌 Немає світла — повідомити"),
            ("zaraz", "⚡ Хто зараз без світла"), ("misto", "🏙️ Місто: вода, транспорт, робота"), ("kudy", "🙋 Куди звернутися: що сталося?"), ("maistry", "🔧 Майстри з відгуками"), ("telefony", "📞 Телефони служб"), ("oholoshennia", "📌 Подати безкоштовне оголошення"), ("lyst", "✍️ Написати адміністратору"), ("donate", "❤️ Підтримати сайт")]


def set_meta(st):
    """What Telegram shows before «Старт» («Що вміє цей бот?») and the «Меню» list — set once per version."""
    if st.get("meta_v") == META_V:
        return
    try:
        api("setMyDescription", description=DESCRIPTION)
        api("setMyShortDescription", short_description=SHORT_DESCRIPTION)
        api("setMyCommands", commands=[{"command": c, "description": d} for c, d in COMMANDS])
        api("setChatMenuButton", menu_button={"type": "commands"})
        admin_cmds.menus()
        st["meta_v"] = META_V
    except Exception as e:  # noqa: BLE001
        print("bot: meta failed", e)



def off_until(sub, now=None):
    """While the підчерга is without light: when it should come back («18:00»), as the answer says it; else None."""
    now = now or datetime.datetime.now(KYIV)
    nm = now.hour * 60 + now.minute
    cur = next(((a, b) for a, b in announced(sub) if _in(nm, a, b)), None)
    if not cur and not ann_day(now):
        q = next((x for x in _queues() if str(x.get("q")) == sub.split(".")[0]), None)
        cur = next(((a, b) for a, b in ((q or {}).get("times") or []) if _in(nm, a, b)), None)
    return ("24:00" if cur[1] == "00:00" else cur[1]) if cur else None


def status_kb(sub):
    rows = [[{"text": "🔔 Сповіщати мене", "callback_data": f"sub_{sub}"},
             {"text": "🔌 Немає світла", "callback_data": f"off_{sub}"}]]
    if off_until(sub):
        rows.append([{"text": "💡 Написати мені, коли дадуть світло", "callback_data": f"bk_{sub}"}])
    rows += [[{"text": "🖼 Картинка — переслати у Viber", "callback_data": f"pic_{sub}"}],
             [{"text": f"🗓 Графік {sub} на сайті", "web_app": {"url": f"{SITE}?q={sub}"}}]]
    return {"inline_keyboard": rows}


# ---------- 💡 «write to me when the light is back»: one message, for anyone (no subscription needed) ----------
def back_ask(st, uid, chat, sub, now=None):
    """Remember one «tell me when the light comes back» (the chat id encrypted, like the subscriptions)."""
    now = now or datetime.datetime.now(KYIV)
    to = off_until(sub, now)
    if not to:
        return "💡 За графіком і оголошеннями світло у вас уже має бути. Якщо його немає — натисніть «🔌 Немає світла», сусіди побачать."
    h, m = map(int, to.split(":"))
    at = now.replace(hour=0, minute=0, second=0, microsecond=0) + datetime.timedelta(minutes=h * 60 + m)
    st.setdefault("bk", {})[who(uid)] = {"c": _enc(chat), "s": sub, "at": int(at.timestamp())}
    bump(st, "bk")
    return (f"👌 Добре! Світло для <b>{sub}</b> мають дати орієнтовно о <b>{to}</b>.\n"
            "Тоді я вам напишу і спитаю, чи воно є. Одне повідомлення — без підписок.")


def back_notify(st, now=None):
    """When the time comes: «the light should be back — is it?». Later announcement (ХМВА extended it) — wait for the new time."""
    d = st.get("bk") or {}
    if not d:
        return 0
    now = now or datetime.datetime.now(KYIV)
    t = now.timestamp()
    n = 0
    for h, e in list(d.items()):
        if t < e.get("at", 0) + 60:
            continue
        if t > e.get("at", 0) + 4 * 3600:
            d.pop(h, None)                    # too late to ask (the bot was stopped)
            continue
        sub = e.get("s", "")
        to = off_until(sub, now)
        if to and to != "24:00":
            hh, mm = map(int, to.split(":"))
            nat = int(now.replace(hour=hh, minute=mm, second=0, microsecond=0).timestamp())
            if nat > e["at"]:
                e["at"] = nat                 # the outage was extended — ask at the new time
                continue
        d.pop(h, None)
        chat = _dec(e.get("c", ""))
        if not chat or ab_affects(sub):
            continue                          # an accident: no «вже мали дати — у вас є?»
        try:
            api("sendMessage", chat_id=chat,
                text=f"💡 Для підчерги <b>{sub}</b> світло вже мали дати.\n\nУ вас воно є? Натисніть — сусіди побачать, що відбувається насправді.",
                reply_markup={"inline_keyboard": [[{"text": "💡 Так, є", "callback_data": f"bkon_{sub}"},
                                                   {"text": "🔌 Ще немає", "callback_data": f"off_{sub}"}]]})
            n += 1
        except Exception as ex:  # noqa: BLE001
            print("bot: back notify failed", ex)
    if not d:
        st.pop("bk", None)
    return n


def now_text(now=None):
    now = now or datetime.datetime.now(KYIV)
    nm = now.hour * 60 + now.minute
    off_ann = {}
    for p in _news().get("posts", []):
        if p.get("cancel"):
            continue
        for it in p.get("items") or []:
            if it.get("from") and it.get("to") and _in(nm, it["from"], it["to"]):
                for s_ in it.get("subs") or []:
                    off_ann[s_] = it["to"]
    off_q = [(str(q["q"]), b) for q in _queues() for a, b in q.get("times") or [] if _in(nm, a, b)]
    # the schedule alone never says «немає» (01.01): «без світла» stands only over an announcement
    lines = [f"🔌 <b>Зараз без світла</b> — {now:%H:%M}" if off_ann else f"⚡ <b>Світло зараз</b> — {now:%H:%M}"]
    if off_q and not off_ann:
        lines.append("\nХМВА на цей час відключень не оголошувала.")
    if off_ann:
        lines.append("\n📢 За оголошеннями ХМВА:\n" + "\n".join(f"• <b>{k}</b> — до {v}" for k, v in sorted(off_ann.items())))
    if off_q:
        lines.append("\n🗓 За графіком світла може не бути: " + ", ".join(f"<b>{k} черга</b> до {'24:00' if b == '00:00' else b}" for k, b in off_q))
    if not off_ann and not off_q:
        lines.append("\nЗа графіком і оголошеннями зараз відключень немає 💡")
    lines.append("\nСвою підчергу дізнаєтесь за адресою: напишіть її, наприклад «Перекопська 146».")
    return "\n".join(lines)


def tomorrow_text(mine=()):
    nj = _news()
    own = "".join(f"\n{tomorrow_line(x).replace('🌙 <b>Завтра</b>', f'📍 Ваша <b>{x}</b>: завтра', 1)}" for x in mine if tomorrow_line(x))
    posts = [p for p in (nj.get("next") or {}).get("posts", []) if not p.get("cancel")]
    rows = [f"🔌 <b>{', '.join(it['subs'])}</b> — з {it['from']} до {it['to']}" for p in posts for it in p.get("items") or []
            if it.get("subs") and it.get("from") and it.get("to")]
    if not rows:
        return ("🗓 <b>Завтра</b>\n\nХМВА ще не оголошувала відключень на завтра. Зазвичай пише ввечері або зранку." + own +
                ("" if own else "\n\n🔔 Щоб я одразу написав вам, коли оголосять, — натисніть «🔔 Сповіщення» внизу."))
    return "🗓 <b>Оголошення ХМВА на завтра</b>\n\n" + "\n".join(dict.fromkeys(rows)) + own + "\n\n<i>Час орієнтовний.</i>"


def news_text():
    nj = _news()
    rows = []
    for p in nj.get("posts", [])[-8:]:
        its = [f"{', '.join(it['subs'])} з {it['from']} до {it['to']}" for it in p.get("items") or [] if it.get("subs") and it.get("from")]
        if its:
            rows.append(f"{'✅ скасовано: ' if p.get('cancel') else '🔌 '}{'; '.join(its)} <i>({p.get('at', '')})</i>")
    if not rows:
        return "📢 Сьогодні ХМВА ще не оголошувала відключень по підчергах."
    return "📢 <b>Оголошення ХМВА сьогодні</b>\n\n" + "\n".join(rows) + "\n\nСвою підчергу дізнаєтесь за адресою: напишіть її, наприклад «Перекопська 146»."


PHONES = ("☎️ <b>Корисні телефони Херсона</b>\n\n"
          "🆘 <b>112</b> — єдиний номер екстрених служб\n"
          "🔥 101 пожежна · 🚓 102 поліція · 🚑 103 швидка · 💨 104 запах газу\n\n"
          "⚡ <b>Немає світла (аварія):</b> Херсонобленерго (0552) 48-06-20, 48-06-06\n"
          "💧 Водоканал: 066 040 01 32\n"
          "🌡 Тепло: 067 174 88 42\n"
          "🔥 Херсонгаз, аварія: 050 396 75 10 · рахунки й показники: (0552) 31-65-55\n"
          "⚡ Лінія «Струм» (світло й енергетика, цілодобово): <b>1549</b>\n"
          "🛗 Херсонліфт: (0552) 41-49-77\n"
          "🏛 Херсонська ОВА: 0 800 101 102\n\n"
          "Більше телефонів (банки, пошта, зв’язок, інтернет) — за кнопкою нижче.")

HELP = ("ℹ️ <b>Як користуватися ботом</b>\n\n"
        "1️⃣ <b>Напишіть свою адресу</b>, наприклад «Перекопська 146» — скажу вашу підчергу й коли не буде світла.\n\n"
        "2️⃣ Натисніть <b>«🔔 Сповіщення»</b> внизу — напишу, коли ХМВА оголосить відключення, і нагадаю перед ним.\n\n"
        "3️⃣ Світла немає, хоча за графіком має бути? Натисніть <b>«🔌 Немає світла»</b> — сусіди побачать.\n\n"
        "<i>Підчерга — це номер групи будинків, наприклад 2.3. Від неї залежить, коли вимикають світло. "
        "Знаєте свою — можна написати просто «2.3».</i>\n\n"
        "Ще корисне — кнопки нижче 👇")

HELP_KB = {"inline_keyboard": [[{"text": "⚡ Хто зараз без світла", "callback_data": "cmd_zaraz"}, {"text": "📆 Завтра", "callback_data": "cmd_zavtra"}],
                               [{"text": "🌅 Графік щоранку", "callback_data": "cmd_ranok"}, {"text": "⚙️ Налаштування", "callback_data": "st_open"}],
                               [{"text": "🏙️ Місто: вода, транспорт, робота", "callback_data": "ci_n_home"}],
                               [{"text": "☎️ Телефони", "callback_data": "cmd_telefony"}, {"text": "❤️ Підтримати", "callback_data": "don:help"}]]}


# ---------- subscriptions: who gets a private message about their підчерга ----------
# Chat ids are kept encrypted (key comes from the bot token secret), so the public repository shows nothing about people.
def _enc(n):
    return adminids.enc(TOKEN, n)


def _dec(t):
    return adminids.dec(TOKEN, t)


def fw_key(chat, mid):
    return f"o{who(chat)[:10]}:{mid}"


def fw_add(st, admin, sent, person):
    """Which person the administrator's message came from — encrypted, like subscriptions; the last 300 are kept."""
    if not (isinstance(sent, dict) and sent.get("message_id")):
        return
    fw = st.setdefault("fw", {})
    fw[fw_key(admin, sent["message_id"])] = _enc(person)
    for k in list(fw)[:-300]:
        fw.pop(k, None)


SUBS_MAX = 6          # підчерги of one person: home, work, parents… (as many as saved addresses on the site)


def subscribe(st, uid, sub):
    d = st.setdefault("sb", {})
    h = who(uid)
    e = d.setdefault(h, {"c": _enc(uid), "s": []})
    if sub not in e["s"]:
        e["s"] = (e["s"] + [sub])[-SUBS_MAX:]
    return e["s"]


def set_sound(st, uid, on):
    e = (st.get("sb") or {}).get(who(uid))
    if not e:
        return None
    e["snd"] = bool(on)
    return e["snd"]


SOUND_KB = {"inline_keyboard": [[{"text": "🔔 Хочу зі звуком", "callback_data": "snd_on"},
                                 {"text": "🔕 Без звуку", "callback_data": "snd_off"}]]}
SUB_KB = {"inline_keyboard": SOUND_KB["inline_keyboard"] + [[{"text": "🌅 І щоранку о 6:30 — графік на день", "callback_data": "mo_on"}],
                                                          [{"text": "⚙️ Налаштування: коли й що надсилати", "callback_data": "st_open"}]]}
LEADS = (15, 30, 60, 0)


NAMES = ("🏠 Дім", "👵 Мама", "👪 Батьки", "💼 Робота", "🧒 Діти", "🌳 Дача",
         "👨 Тато", "👵 Бабуся", "👫 Друзі", "🚪 Сусіди", "❤️ Рідні", "📍 Інша адреса")
# ready names only: a typed one could hold an address or a surname. New ones go to the END: bot.json keeps the number


def label(st, h, sub):
    """The name the person gave to this підчерга («🏠 Дім»), or ""."""
    i = ((st.get("nm") or {}).get(h) or {}).get(sub)
    return NAMES[i] if isinstance(i, int) and 0 <= i < len(NAMES) else ""


def named(st, h, sub):
    """«5.1» or «5.1 · 🏠 Дім»."""
    n = label(st, h, sub)
    return f"{sub} · {n}" if n else sub


def set_name(st, h, sub, i):
    d = st.setdefault("nm", {})
    for k in [k for k in d if k not in (st.get("sb") or {})]:
        d.pop(k)                           # they unsubscribed: nothing about them is kept
    mine = d.setdefault(h, {})
    if i is None:
        mine.pop(sub, None)
    else:
        mine[sub] = i
    if not mine:
        d.pop(h)


def names_view(st, h, e, sub=""):
    """«🏷 Назвати підчерги»: which one, then the ready names; the same message is redrawn."""
    mine = e.get("s", [])
    sub = sub or (mine[0] if len(mine) == 1 else "")
    back = [{"text": "‹ Назад", "callback_data": "st_view"}]
    if not sub:
        return ("🏷 <b>Яку підчергу назвати?</b>", {"inline_keyboard": [[{"text": named(st, h, x), "callback_data": f"st_nm_{x}"}] for x in mine] + [back]})
    now_ = label(st, h, sub)
    btn = [{"text": ("✓ " if n == now_ else "") + n, "callback_data": f"st_nm_{sub}_{i}"} for i, n in enumerate(NAMES)]
    return (f"🏷 <b>Як назвати підчергу {sub}?</b>\nНазва буде в моїх повідомленнях замість самих цифр. Її бачите лише ви.",
            {"inline_keyboard": [btn[i:i + 2] for i in range(0, len(btn), 2)] + ([[{"text": "✕ Прибрати назву", "callback_data": f"st_nm_{sub}_x"}]] if now_ else []) + [back]})


def name_row(mine):
    """Under «Готово!» after subscribing: with two підчерги and more it is easy to mix them up."""
    return [[{"text": "🏷 Назвати: дім, мама, робота", "callback_data": "st_nm"}]] if len(mine) > 1 else []


def settings_view(e, st=None, h=""):
    """One message with all the person's notification settings; taps change it in place (no new messages)."""
    st = st or {}
    ld = e.get("ld", 30)
    yn = lambda v: "✅ так" if v else "❌ ні"  # noqa: E731
    text = ("⚙️ <b>Ваші сповіщення</b>\n"
            f"Підчерги: <b>{', '.join(named(st, h, x) for x in e.get('s', [])) or '—'}</b>\n\n"
            f"⏰ Нагадування перед відключенням: <b>{f'за {ld} хв' if ld else 'не надсилати'}</b>\n"
            f"🔔 Звук (лише вдень, 7–22): <b>{yn(e.get('snd'))}</b>\n"
            f"🌙 Не писати вночі (22:00–6:30): <b>{yn(e.get('nq'))}</b>\n"
            f"💡 «Світло дали?» після відключення (раз на день): <b>{yn(e.get('bk', True))}</b>\n"
            f"🌅 Графік щоранку о 6:30: <b>{yn(e.get('mo'))}</b>\n"
            + (f"🗓 Підсумок тижня в неділю: <b>{yn(e.get('wk', False))}</b>\n\n" if STATS_ON else "\n") + ("Оголошення ХМВА, що вийшли вночі, надішлю о 6:30.\n" if e.get("nq") else
               "Оголошення ХМВА про відключення для вашої підчерги приходять завжди — для цього ви й підписані.\n") +
            "Натисніть, що змінити 👇")
    mark = lambda on, t: ("✓ " if on else "") + t  # noqa: E731
    kb = {"inline_keyboard": [
        [{"text": "⏰ " + mark(ld == x, f"{x} хв" if x else "Не нагадувати"), "callback_data": f"st_ld{x}"} for x in LEADS[:3]],
        [{"text": mark(ld == 0, "⏰ Не нагадувати"), "callback_data": "st_ld0"}],
        [{"text": ("🔕 Вимкнути звук" if e.get("snd") else "🔔 Увімкнути звук"), "callback_data": "st_snd"},
         {"text": ("💡 Не питати «дали?»" if e.get("bk", True) else "💡 Питати «дали?»"), "callback_data": "st_bk"}],
        [{"text": ("🌅 Вимкнути ранок" if e.get("mo") else "🌅 Увімкнути ранок"), "callback_data": "st_mo"},
         *([{"text": ("🗓 Вимкнути тиждень" if e.get("wk", False) else "🗓 Увімкнути тиждень"), "callback_data": "st_wk"}] if STATS_ON else [])],
        [{"text": ("🌙 Писати й уночі" if e.get("nq") else "🌙 Не писати вночі"), "callback_data": "st_nq"},
         {"text": "🏷 Назвати підчерги", "callback_data": "st_nm"}],
        [{"text": "🏙️ Писати про воду, транспорт, роботу", "callback_data": "ci_n_top"}],
        [{"text": "➕ Додати підчергу", "callback_data": "st_sub"}, *([{"text": "➖ Прибрати підчергу", "callback_data": "st_rm"}] if len(e.get("s", [])) > 1 else [])],
        [{"text": "🔕 Вимкнути все", "callback_data": "st_off"}]]}
    return text, kb


def drop_view(st, h, e):
    """«➖ Прибрати підчергу»: which one; one tap takes it away."""
    return ("➖ <b>Яку підчергу прибрати?</b>\nПро неї я більше не писатиму. Інші залишаться.",
            {"inline_keyboard": [[{"text": "✖ " + named(st, h, x), "callback_data": f"st_rm_{x}"}] for x in e.get("s", [])] + [[{"text": "‹ Назад", "callback_data": "st_view"}]]})


def drop_sub(st, h, sub):
    """Take one підчерга out of the notifications, its name too. True when it was there."""
    e = (st.get("sb") or {}).get(h) or {}
    if sub not in (e.get("s") or []):
        return False
    e["s"] = [x for x in e["s"] if x != sub]
    if label(st, h, sub):
        set_name(st, h, sub, None)
    if not e["s"]:
        st["sb"].pop(h, None)
    return True


DROP_W = r"(?:видал\w*|прибрати|прибрать|прибер\w*|забрати|забер\w*|удал\w*|убрать|убер\w*|відпис\w*|отпис\w*|відпиш\w*|отпиш\w*)"
DROP_RE = re.compile(r"(?<!\w)" + DROP_W + r"\W+(?:(?:мене|мені|меня|мне|будь|ласка|пожалуйста|від|от|з|із|зі|из|с|бот[ауі]?|сповіщен\w*|уведомлен\w*|(?:під|под)?черг\w*|(?:под)?очеред\w*|для|про|по)\W+)*"
                     r"([1-6])\s*[.,]\s*([1-3])(?![\d.,]?\d)", re.I)
DROP_ASK = re.compile(r"(?<!\w)" + DROP_W + r"\W+(?:\w+\W+){0,4}?(?:(?:під|под)?черг\w*|(?:под)?очеред\w*)(?!\w)", re.I)


def say_dropped(st, chat, h, gone):
    left = ((st.get("sb") or {}).get(h) or {}).get("s") or []
    api("sendMessage", chat_id=chat, text=f"👌 <b>Прибрав {', '.join(gone)}</b> з ваших сповіщень." + (f" Залишились: <b>{', '.join(named(st, h, x) for x in left)}</b>." if left else
                                                                                                   " Інших підчерг у вас немає, тож про світло я більше не писатиму."),
        reply_markup={"inline_keyboard": [[{"text": "↩️ Повернути " + x, "callback_data": f"sub_{x}"}] for x in gone] + [[{"text": "⚙️ Налаштування", "callback_data": "st_view"}]][:len(left)]})


def drop_answer(st, chat, uid, text):
    """01.01: «Як видалити чергу? В мене там 6.2 і 5.2, треба видалити 5.2» — done at once; without the number — the buttons."""
    h = who(uid)
    e = (st.get("sb") or {}).get(h) or {}
    asked = list(dict.fromkeys(f"{a}.{b}" for a, b in DROP_RE.findall(text)))
    if not asked and not DROP_ASK.search(text) or not e.get("s"):
        return False
    gone = [x for x in asked if drop_sub(st, h, x)]
    left = ((st.get("sb") or {}).get(h) or {}).get("s") or []
    if gone:
        say_dropped(st, chat, h, gone)
    elif len(left) > 1:
        t, kb = drop_view(st, h, e)
        api("sendMessage", chat_id=chat, text=t, reply_markup=kb)
    else:
        t, kb = settings_view(e, st, h)
        api("sendMessage", chat_id=chat, text=t, reply_markup=kb)
    return True


def settings_tap(st, cb, data):
    """«st_…» buttons: change one setting and redraw the same message."""
    chat, mid = cb["message"]["chat"]["id"], cb["message"]["message_id"]
    e = (st.get("sb") or {}).get(who(cb["from"]["id"]))
    if not e:
        answer_cb(cb)
        api("sendMessage", chat_id=chat, text="Спершу увімкніть сповіщення: натисніть «🔔 Сповіщення» внизу й оберіть свою підчергу.")
        return
    if data == "st_sub":
        answer_cb(cb)
        ask_addr_sub(st, cb["from"]["id"], chat)
        return
    if data == "st_off":
        answer_cb(cb, text="🔕 Сповіщення вимкнено")
        unsubscribe(st, cb["from"]["id"])
        try:
            api("editMessageText", chat_id=chat, message_id=mid, text="🔕 Сповіщення вимкнено. Увімкнути знову — кнопка «🔔 Сповіщення» внизу.")
        except Exception:  # noqa: BLE001
            pass
        return
    say, h = "", who(cb["from"]["id"])
    rm_ = re.fullmatch(r"st_rm(?:_([\d.]+))?", data)
    if rm_:
        sub = rm_.group(1)
        if sub and len(e.get("s", [])) > 1 and drop_sub(st, h, sub):        # the last one goes by «Вимкнути все»
            answer_cb(cb, text=f"➖ {sub} прибрано")
        else:
            answer_cb(cb)
        redraw(chat, mid, *(drop_view(st, h, e) if not sub and len(e.get("s", [])) > 1 else settings_view(e, st, h)))
        return
    nm_ = re.fullmatch(r"st_nm(?:_([\d.]+)(?:_(\d{1,2}|x))?)?", data)
    if nm_:
        sub, i = nm_.group(1) or "", nm_.group(2)
        if sub not in e.get("s", []):
            sub, i = "", None
        if i is not None and (i == "x" or int(i) < len(NAMES)):
            set_name(st, h, sub, None if i == "x" else int(i))
            answer_cb(cb, text=f"🏷 {sub} — {label(st, h, sub)}" if i != "x" else "Назву прибрано")
            text, kb = settings_view(e, st, h)
        else:
            answer_cb(cb)
            text, kb = names_view(st, h, e, sub)
        redraw(chat, mid, text, kb)
        return
    m = re.fullmatch(r"st_ld(\d+)", data)
    if m and int(m.group(1)) in LEADS:
        e["ld"] = int(m.group(1))
        say = f"⏰ Нагадуватиму за {e['ld']} хв" if e["ld"] else "⏰ Нагадувань не буде"
    elif data == "st_snd":
        e["snd"] = not e.get("snd")
        say = "🔔 Вдень — зі звуком" if e["snd"] else "🔕 Без звуку"
    elif data == "st_bk":
        e["bk"] = not e.get("bk", True)
        e.pop("bkn", None)
        say = "💡 Питатиму «дали?»" if e["bk"] else "💡 Не питатиму «дали?»"
    elif data == "st_mo":
        e["mo"] = not e.get("mo")
        say = "🌅 Щоранку о 6:30" if e["mo"] else "🌅 Ранкових не буде"
    elif data == "st_nq":
        e["nq"] = not e.get("nq")
        say = "🌙 З 22:00 до 6:30 не писатиму" if e["nq"] else "🌙 Писатиму й уночі, без звуку"
    elif data == "st_wk" and not STATS_ON:          # a button of an old message
        say = WEEK_OFF
    elif data == "st_wk":
        e["wk"] = not e.get("wk", False)
        say = "🗓 Підсумок тижня — так" if e["wk"] else "🗓 Підсумку тижня не буде"
    if say:
        answer_cb(cb, text=say)
    else:
        answer_cb(cb)
    redraw(chat, mid, *settings_view(e, st, h))


def redraw(chat, mid, text, kb):
    try:
        api("editMessageText", chat_id=chat, message_id=mid, text=text, reply_markup=kb)
    except Exception as ex:  # noqa: BLE001
        if "not modified" not in str(ex):
            api("sendMessage", chat_id=chat, text=text, reply_markup=kb)


def unsubscribe(st, uid):
    """Everything off: the підчерги and the city topics."""
    return forget(st, who(uid))


def forget(st, h):
    """No more messages to this person (they switched them off or stopped the bot). → was there anything."""
    (st.get("cs") or {}).pop(h, None)
    (st.get("csw") or {}).pop(h, None)
    (st.get("nm") or {}).pop(h, None)
    a, b = (st.get("sb") or {}).pop(h, None), (st.get("ct") or {}).pop(h, None)
    return bool(a or b)


def stopped(ex):
    """Telegram's answer means that the person blocked the bot or deleted the account."""
    return bool(re.search(r"403|blocked|deactivated", str(ex), re.I))


# ---------- messages to many people: a queue, sent in small portions ----------
# 29.12: the reminder to ~300 people took a whole 2-minute cycle, and until it ended nobody in the chat or the bot was answered
# (17:30–18:00). Now the functions only put messages in st["oq"]; wait() sends them a few seconds at a time and answers people in between.
QUEUE_ON = False      # wait() switches it on; elsewhere (tests, manual scripts) a message goes at once
SEND_SLICE = 8        # seconds of sending between two looks at new messages
OQ_KEEP = 3600        # an unsent message older than this is dropped


def quiet_till(e, now=None):
    """«🌙 Не писати вночі» (22:00–6:30): when the person may be written to again, or None when it is all right now."""
    now = now or datetime.datetime.now(KYIV)
    if not (e or {}).get("nq") or (6, 30) <= (now.hour, now.minute) < (22, 0):
        return None
    d = now + datetime.timedelta(days=1) if now.hour >= 22 else now
    return d.replace(hour=6, minute=30, second=0, microsecond=0)


def wake_held(st):
    """At 6:30 what waited for the morning goes to the common queue."""
    t, left = time.time(), []
    for b in st.pop("held", None) or []:
        if t < b["at"]:
            left.append(b)
        elif t < b["x"] * 60:
            st.setdefault("oq", []).append({"p": b["p"], "x": min(b["x"], int(t + OQ_KEEP) // 60), "to": b["to"]})
    if left:
        st["held"] = left


def mass_send(st, h, c, exp=0, hold=0, now=None, **params):
    """One of many equal private messages. h — the subscriber's hash ("" — not a subscriber, "ct:…" — chose a city topic), c — the encrypted chat id,
    exp — when the message loses its sense («О 18:00 вимкнуть» after 18:00). Equal texts are kept once: bot.json stays small.
    hold — for people with «не писати вночі»: until when the message is still useful; then it comes at 6:30, otherwise it is not sent."""
    till = quiet_till((st.get("sb") or {}).get(h.removeprefix("ct:")), now)
    if till:
        at, x = int(till.timestamp()), int(hold) // 60
        if hold > at:
            b = next((b for b in st.setdefault("held", []) if b["p"] == params and b["at"] == at and b["x"] == x), None)
            if b:
                b["to"].append([h, c])
            else:
                st["held"].append({"p": params, "at": at, "x": x, "to": [[h, c]]})
        return None
    if not QUEUE_ON:
        return api("sendMessage", chat_id=_dec(c), **params)
    q = st.setdefault("oq", [])
    exp = int(exp or time.time() + OQ_KEEP)
    for b in reversed(q[-20:]):
        if b["p"] == params and b["x"] == exp // 60:
            b["to"].append([h, c])
            return None
    q.append({"p": params, "x": exp // 60, "to": [[h, c]]})
    return None


def flush_out(st, budget=SEND_SLICE):
    """Send the queue for at most `budget` seconds, oldest first. → how many were sent."""
    q, n, t0 = st.get("oq") or [], 0, time.time()
    while q and time.time() - t0 < budget:
        b = q[0]
        if not b["to"] or time.time() >= b["x"] * 60:
            q.pop(0)
            continue
        h, c = b["to"].pop(0)
        if h and h.removeprefix("ct:") not in (st.get("ct" if h.startswith("ct:") else "sb") or {}):
            continue                       # unsubscribed meanwhile
        uid = _dec(c)
        if not uid:
            continue
        try:
            api("sendMessage", chat_id=uid, **b["p"])
            n += 1
        except Exception as ex:  # noqa: BLE001
            if h and stopped(ex):
                forget(st, h.removeprefix("ct:"))
            else:
                print("bot: queued message failed", str(ex)[:80])
    if not q:
        st.pop("oq", None)
    return n


def notify_subs(st, fresh, now):
    """Private messages to people subscribed to the підчерги in fresh ХМВА announcements."""
    d = st.get("sb") or {}
    if not d:
        return 0
    today = now.date()
    sent_n = 0
    for h, e in list(d.items()):
        lines, till, hold = [], quiet_till(e, now), 0
        for kind, day, p, _ in fresh:
            if kind != "q":
                continue
            word = "сьогодні" if day == (till.date() if till else today) else "завтра"      # read in the morning: «завтра» is already «сьогодні»
            for it in p.get("items") or []:
                hit = [x for x in e.get("s", []) if x in (it.get("subs") or []) or x.split(".")[0] in (it.get("subs") or [])]
                if hit and it.get("from") and it.get("to"):
                    if till:
                        end = datetime.datetime.combine(day, datetime.time(), KYIV).timestamp() + _iv(it["from"], it["to"])[1] * 60
                        if end <= till.timestamp():
                            continue               # over before 6:30: nothing to tell
                        hold = max(hold, end)
                    lines.append(("✅ <b>Скасовано</b> відключення " if p.get("cancel") else "🔌 Світла не буде ") +
                                 f"{word} з {it['from']} до {it['to']} — підчерга <b>{', '.join(named(st, h, x) for x in hit)}</b>")
        if not lines:
            continue
        uid = _dec(e.get("c", ""))
        if not uid:
            continue
        try:
            mass_send(st, h, e.get("c", ""), hold=hold, now=now, disable_notification=not (e.get("snd") and 7 <= now.hour < 22),
                text="🔔 <b>Оголошення ХМВА для вашої підчерги</b>\n\n" + "\n".join(dict.fromkeys(lines)) +
                     "\n\n<i>Час орієнтовний.</i> Вимкнути сповіщення: /vidpys",
                reply_markup={"inline_keyboard": [[{"text": "🗓 Мій графік", "callback_data": f"g_{e['s'][0]}"}]]})      # no «Підтримати» next to bad news
            sent_n += 1
        except Exception as ex:  # noqa: BLE001
            if "403" in str(ex) or "blocked" in str(ex).lower() or "deactivated" in str(ex).lower():
                d.pop(h, None)              # the person stopped the bot
    return sent_n


def live_users(st, sub, now=None, web=True):
    """(people without light, people with light) of this підчерга in the report window. When two different neighbours later say
    «світло є», the earlier «немає» are over: light is back, they no longer count."""
    now = now or time.time()
    rows = recent_rows(st, sub, now, web)
    on_last = {}
    for r in rows:
        if not r["off"]:
            on_last[r["u"]] = max(on_last.get(r["u"], 0), r["t"])
    cut = sorted(on_last.values(), reverse=True)[1] if len(on_last) >= 2 else 0
    return {r["u"] for r in rows if r["off"] and r["t"] >= cut}, set(on_last)


def recent_rows(st, sub, now, web=True):
    """The reports of this підчерга that still count: the last hour, without «немає» about an announced outage that is over."""
    rows = [r for r in st["reports"] if r["s"] == sub and now - r["t"] < WINDOW]
    if web:
        rows += [r for r in web_rows(st) if r["s"] == sub and now - r["t"] < WINDOW]
    # «немає» written during an announced outage that is over now were about that outage, not an accident: drop them
    # (else at 18:00 the site would show «Світла немає не за графіком» for an hour although light is back by the schedule)
    # 31.12, 00:14: the same for the hours of the schedule ХМВА did not announce, and past midnight (windows_over knows yesterday)
    try:
        ended = [(a_ - 20 * 60, b_) for a_, b_ in windows_over(sub, now, sched=True) if now - b_ < WINDOW]
    except Exception:  # noqa: BLE001
        ended = []
    if ended:
        rows = [r for r in rows if not (r["off"] and any(a_ <= r["t"] < b_ for a_, b_ in ended))]
    # the other way round: «є» written before an announced outage began (or in its first minutes) says nothing about the light in it.
    # 01.01, 21:13: 2.1 and 2.2, announced from 21:00, were «Сусіди: є» by words of 20:40. Known from its 15th minute, as in early_on
    try:
        t_, k_ = datetime.datetime.fromtimestamp(now, KYIV), sched_now(sub, datetime.datetime.fromtimestamp(now, KYIV))
        if k_[0] == "ann":
            from_ = now - ((t_.hour * 60 + t_.minute - _iv(k_[1], k_[2])[0]) % 1440) * 60 - t_.second - t_.microsecond / 1e6 + 15 * 60
            rows = [r for r in rows if r["off"] or r["t"] >= from_]
    except Exception as e:  # noqa: BLE001
        print("bot: words before the outage", type(e).__name__)
    return rows


def split_sub(st, sub, now=None):
    """(people with light, people without) when one підчерга is really divided (28.12: half of 2.1 had light, half had not), else None.
    Their words must cross in time: two «є» after the first «немає» and two «немає» after the first «є» (the first quarter of
    each side does not set the beginning), and the smaller side must not be a stray voice. 31.12, 01:00: one «є», 33 «немає», then
    «5.3 дали» — light had just come back, and the bot said «світло не в усіх». When everybody wrote «немає»
    and then everybody «є», light simply came back; the other way round, it went off again."""
    last = {}
    for r in recent_rows(st, sub, now or time.time()):
        if r["u"] not in last or r["t"] >= last[r["u"]]["t"]:
            last[r["u"]] = r                                    # what each person said last
    ons = sorted(r["t"] for r in last.values() if not r["off"])
    offs = sorted(r["t"] for r in last.values() if r["off"])
    if (not ons or not offs or sum(t > offs[len(offs) // 4] for t in ons) < 2 or sum(t > ons[len(ons) // 4] for t in offs) < 2
            or min(len(ons), len(offs)) * 6 < max(len(ons), len(offs))):
        return None
    return len(ons), len(offs)


def split_line(st, sub):
    """One sentence for an answer about a divided підчерга, «» when it is not."""
    x = split_sub(st, sub)
    return (f"⚠️ <b>У {sub} світло не в усіх</b>: за годину одні написали, що є, інші — що немає. "
            "Будинки однієї підчерги можуть бути на різних лініях, тож у сусідів може бути інакше.") if x else ""


def web_rows(st):
    """Taps on the site («💡 Світло є / 🔌 Світла немає», no Telegram) as report rows: each tap is one pseudo-neighbour
    (st["web"] holds the new taps of every reading of GoatCounter by web_reports; one phone taps a підчерга at most once in 30 min)."""
    out, had = [], {}
    for e in st.get("web") or []:
        k = (e["s"], bool(e["off"]), e.get("h", e["t"]))              # WEB_CAP is for the whole hour, not for each reading
        n = min(int(e.get("n") or 0), WEB_CAP - had.get(k, 0))
        had[k] = had.get(k, 0) + max(n, 0)
        for i in range(n):
            out.append({"u": f"w{e['t']}{int(e['off'])}{e['s']}{i}", "s": e["s"], "off": bool(e["off"]), "t": int(e["t"]), "w": 1})
    return out


WEB_CAP = 15     # at most this many site taps per підчерга per hour count (someone tapping from many browsers changes little)
WEB_API_EVERY = 100


GC_FILTER = [True]   # GoatCounter's «filter» (path contains): if the server ever refuses it (400), ask without it from then on


def gc_get(query, tok, kind="stats/hits", tries=2):
    """GET GoatCounter /stats/hits?query: one more try after 5 s when the connection drops or the server answers 5xx;
    a 400 for the «filter» parameter → the same request without it (the code filters the paths itself anyway)."""
    if not GC_FILTER[0]:
        query = "&".join(x for x in query.split("&") if not x.startswith("filter="))
    for k in range(tries):
        try:
            req = urllib.request.Request(GC_BASE + kind + "?" + query, headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 400 and GC_FILTER[0] and "filter=" in query:
                GC_FILTER[0] = False
                print("bot: GoatCounter does not take «filter» — asking for all paths")
                return gc_get(query, tok, kind, tries)
            if e.code < 500 or k == tries - 1:
                raise
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError, http.client.HTTPException):
            if k == tries - 1:
                raise
        time.sleep(5)


GC_BASE = "https://svitlo-kherson.goatcounter.com/api/v0/"


# 30.12: GoatCounter's list of paths comes incomplete — by turns 36, 4 or 0 of the 36 «rep/…» paths. From 10:35 to 18:33, the evening accident
# included, not one tap «Як у вас зараз?» was counted. The ids never change, so they are written down here (1.1, 1.2 … 6.3) and the list is not asked.
GC_REP = {f"rep/{k}/{q}.{n + 1}": ids[(q - 1) * 3 + n] for k, ids in (
    ("off", (139781055, 139397396, 139407781, 139309912, 139410185, 139776377, 139378077, 139468408, 139406196, 139785431, 139397434, 139396104, 139434389, 139311342, 139776346, 139448095, 139378485, 139409285)),
    ("on", (139369459, 139429812, 139395533, 139321616, 139367890, 139687919, 139401720, 139379908, 139449727, 139429119, 139397500, 139310635, 139414627, 139385709, 139310170, 139387460, 139312087, 139390913))) for q in range(1, 7) for n in range(3)}


def gc_paths(st, tok, max_age=30 * 60, fetch=None, now=None):
    """{path: id} of GoatCounter paths we read («rep/off/5.3», «miss/…», «fix/…»), listed page by page with «after» (short URLs),
    kept in st["gcp"] for max_age. Reading stats then asks only for these ids («include_paths=1,2,3»): asking for every path and paging
    with «exclude_paths» made the URL so long that GoatCounter dropped the connection (25.12)."""
    now = now or time.time()
    c = st.get("gcp") or {}
    if c.get("p") is not None and now - c.get("t", 0) < max_age:
        return c["p"]
    fetch = fetch or (lambda q: gc_get(q, tok, "paths"))
    out, after = {}, None
    for _ in range(60):
        j = fetch(urllib.parse.urlencode([("limit", "200")] + ([("after", str(after))] if after else [])))
        for x in j.get("paths") or []:
            after = x.get("id")
            p_ = str(x.get("path", ""))
            if x.get("event") and (re.fullmatch(r"rep/(off|on)/[1-6]\.[1-3]", p_) or p_.startswith(("miss/", "fix/"))):
                out[p_] = x["id"]
        if not j.get("more") or after is None:
            break
    out = {**(c.get("p") or {}), **out}          # the list may miss some paths this time: those already known stay (the newest 500)
    out = dict(sorted(out.items(), key=lambda kv: kv[1])[-500:])
    st["gcp"] = {"t": int(now), "p": out}
    return out


def gc_hits(ids, start, tok, fetch=None):
    """Stats of these path ids since start: several short requests of 40 ids each («include_paths» with commas)."""
    fetch = fetch or (lambda q: gc_get(q, tok))
    hits, ids = [], list(ids)
    for k in range(0, len(ids), 40):
        j = fetch(urllib.parse.urlencode([("start", start), ("limit", "100"), ("include_paths", ",".join(map(str, ids[k:k + 40])))]))
        hits += j.get("hits") or []
    return hits


def web_reports(st, now=None, fetch=None):
    """Read the site's taps from GoatCounter every ~2 minutes: events «rep/off/5.3» / «rep/on/5.3» (kind and підчерга — nothing
    about the person), counted per hour of Kyiv time («hourly»). Only the sum of the hour is known, so what was added since the last
    reading gets the time between the two readings, and that time never changes. 31.12, 09:30: the taps used to stand «in the middle
    of the hour so far» and moved on with the clock: two «є» of 09:03 became «є» of 09:15, after the light had been switched off. Needs GOATCOUNTER_TOKEN; without it the site taps simply do not count.
    fetch(kind, query) — for tests: kind is "paths" or "hits"."""
    now = now or time.time()
    tok = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
    if not (tok or fetch) or now - st.get("web_t", 0) < WEB_API_EVERY:
        return
    st["web_t"] = int(now)
    kn = datetime.datetime.fromtimestamp(now, KYIV)
    h0 = kn.replace(minute=0, second=0, microsecond=0)
    start = (h0 - datetime.timedelta(hours=1)).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:00:00Z")
    try:
        paths = gc_paths(st, tok, fetch=lambda q: fetch("paths", q), now=now) if fetch else GC_REP
        ids = {v: k for k, v in paths.items() if k.startswith("rep/")}
        hits = gc_hits(ids, start, tok, fetch=(lambda q: fetch("hits", q)) if fetch else None) if ids else []
    except Exception as e:  # noqa: BLE001
        err = str(getattr(e, "code", "") or "") + " " + str(e)[:80]
        print("bot: site taps not read", err.replace(tok, "***") if tok else err)
        return
    seen, h1 = st.get("web_l", 0), h0 - datetime.timedelta(hours=1)
    rows = [e for e in st.get("web") or [] if e.get("h", 0) >= h1.timestamp()]
    for x in hits:
        m = re.fullmatch(r"rep/(off|on)/([1-6]\.[1-3])", str(x.get("path") or ids.get(x.get("path_id"), "")))
        if not m:
            continue
        by_day = {d.get("day"): d.get("hourly") or [] for d in x.get("stats") or []}
        for hs in (h1, h0):
            hr = by_day.get(hs.date().isoformat()) or []
            a = hs.timestamp()
            n = (int(hr[hs.hour]) if len(hr) > hs.hour else 0) - sum(e["n"] for e in rows if (e["s"], e["off"], e["h"]) == (m.group(2), m.group(1) == "off", a))
            if n > 0:
                t = (min(max(a, seen), a + 3540) + min(now, a + 3599)) / 2
                rows.append({"s": m.group(2), "off": m.group(1) == "off", "t": int(t), "n": n, "h": int(a)})
    st["web_l"] = int(now)
    st["web"] = rows
    if rows:
        st["lb_dirty"] = 1
    rows = [r for r in rows if now - r["t"] < WINDOW]
    print(f"bot: site taps — {sum(r['n'] for r in rows)} in {len(rows)} groups")


ASK_AFTER = 60 * 60


def acc_followup(st, now=None):
    """A person wrote «немає світла» while by the schedule there should be light (an accident): an hour later, one quiet message —
    «how is it now?» with the same two buttons. Their answer clears the old «немає» or keeps it, so the site stays true.
    Not at night, not during a scheduled/announced outage (remind_back asks then), at most twice a day per person."""
    now = now or datetime.datetime.now(KYIV)
    t = now.timestamp()
    ask = st.get("ask") or {}
    for h in [h for h, a in ask.items() if t - a.get("t", 0) > 3 * 3600]:
        ask.pop(h, None)
    if not ask or st.get("auto_off") or not 8 <= now.hour < 21:
        return 0
    today = now.date().isoformat()
    an = st.setdefault("askn", {})
    for k in [k for k, v in an.items() if v[0] != today]:
        an.pop(k, None)
    sent = 0
    for h, a in list(ask.items()):
        if not ASK_AFTER <= t - a["t"] <= ASK_AFTER + 40 * 60:
            continue
        ask.pop(h, None)
        sub = a["s"]
        k = sched_now(sub, now)
        if k[0] in ("ann", "sched") or (an.get(h) or [today, 0])[1] >= 2:
            continue
        uid = _dec(a.get("c", ""))
        if not uid:
            continue
        an[h] = [today, (an.get(h) or [today, 0])[1] + 1]
        try:
            api("sendMessage", chat_id=uid, disable_notification=True,
                text=(f"🔌 Годину тому ви написали, що в підчерзі <b>{sub}</b> немає світла.\n\n"
                      "<b>Як зараз?</b> Натисніть — сусіди на сайті й у боті побачать, чи дали світло."),
                reply_markup={"inline_keyboard": [[{"text": "💡 Світло вже є", "callback_data": f"on_{sub}"},
                                                   {"text": "🔌 Ще немає", "callback_data": f"off_{sub}"}]]})
            sent += 1
            bump(st, "ask_acc")
        except Exception as ex:  # noqa: BLE001
            if "403" in str(ex) or "blocked" in str(ex).lower() or "deactivated" in str(ex).lower():
                (st.get("sb") or {}).pop(h, None)
            else:
                print("bot: follow-up failed", str(ex)[:80])
    return sent


BIG_ON = True       # the owner saw the text and approved it on 25.12.2026
BIG_MIN = 15        # neighbours of one підчерга without light in the last hour (bot + site), at least BIG_BOT of them from the bot
BIG_BOT = 3
BIG_DAY = 3         # at most this many such posts a day


def off_since(st, sub, now):
    """Neighbours without light, for the public alarms (red bar, big-accident post). Only «немає» written after the last possible outage
    of the підчерга ended: announced by ХМВА or merely in the schedule. 30.12, 21:02: 60 «немає» of 20:00–21:00 (queue 4 is off
    18:00–21:00 by the schedule) became «Зараз аварійні відключення в Херсоні» a minute after 21:00. For GRACE minutes after such an end: nobody."""
    off, t = live_users(st, sub, now.timestamp())[0], now.timestamp()
    nm = now.hour * 60 + now.minute
    q = next((x for x in _queues() if str(x.get("q")) == sub.split(".")[0]), None)
    ago = [(nm - _iv(a, b)[1]) % 1440 for a, b in list(announced(sub)) + [tuple(w) for w in (q or {}).get("times") or []]]
    ago.append(nm)                            # midnight: the announcements of yesterday evening are no longer known, so its end counts too
    for p in _news().get("posts") or []:      # a cancelled outage: «немає» written while it still stood is not an accident
        if p.get("cancel") and p.get("at") and any({sub, sub.split(".")[0]} & set(it.get("subs") or []) for it in p.get("items") or []):
            ago.append((nm - _mins(p["at"])) % 1440)
    last = min(ago)
    if last < GRACE:
        return set()
    if last > WINDOW // 60:
        return off
    end = now.replace(second=0, microsecond=0).timestamp() - last * 60
    return {x["u"] for x in recent_rows(st, sub, t) if x["off"] and x["t"] >= end} & off


# «Only what we know» (30.12.2026, the owner: «чтобы небыло неправдивых и неверных информирований»). Checked on the real days
# 26–30.12. The owner said yes to the rules and the texts on 30.12.2026, 21:49. False → as before.
#  · «Аварійні відключення в Херсоні» (red bar, red post, pin, Viber, Facebook) — by an official post only;
#  · neighbours' words are called neighbours' words, stay on the site and in Telegram (can be edited and deleted), never go to Viber/Facebook;
#  · one more proof each: «немає» must be fresh, «світло дали» must be confirmed (back_sure)
TRUTH = True


def last_words(st, sub, t0, t, web=True):
    """({who: when} «немає», the same for «є») — what each person said last about the підчерга between t0 and t."""
    last = {}
    for x in recent_rows(st, sub, t, web):
        if t0 <= x["t"] <= t and x["t"] >= last.get(x["u"], (0, 0))[0]:
            last[x["u"]] = (x["t"], x["off"])
    return {u: v[0] for u, v in last.items() if v[1]}, {u: v[0] for u, v in last.items() if not v[1]}


def back_time(st, sub, now, since=0):
    """«19:50» — when the third neighbour wrote «є»: the message itself comes at least 10 minutes later (back_sure), its own time would be wrong."""
    t = now.timestamp()
    ons = sorted(last_words(st, sub, max(since, t - WINDOW), t, web=False)[1].values())
    return f"{datetime.datetime.fromtimestamp(ons[min(BACK_MIN, len(ons)) - 1], KYIV):%H:%M}" if ons else f"{now:%H:%M}"


def back_sure(st, sub, now, since=0):
    """«Світло дали» can be said aloud: BACK_MIN+ people of the bot (site taps have no names) wrote «є», and no fewer than a quarter of
    those who wrote «немає» in the hour; BACK_HOLD passed since the first «є», and almost nobody wrote «немає» after it.
    30.12, 18:52: two «є» in 4.3 — «світло дали», and 26 more people wrote «немає» within the hour."""
    t = now.timestamp()
    offs, ons = last_words(st, sub, max(since, t - WINDOW), t, web=False)
    if len(ons) < max(BACK_MIN, (len(offs) + len(ons)) * BACK_PART):
        return False
    first = min(ons.values())
    after = sum(1 for x in offs.values() if x > first)
    return t - first >= BACK_HOLD and after * BACK_RATIO <= len(ons)


BACK_PART, BACK_RATIO = 0.25, 4
BACK_MIN, BACK_HOLD = 3, 10 * 60       # 20 or 30 minutes and more people make it later, not more right (checked)


def off_fresh(st, sub, now):
    """«Немає» is still being written: 2+ people in the last 20 minutes and nobody said «є» after them."""
    t = now.timestamp()
    offs, ons = last_words(st, sub, t - 20 * 60, t)
    return len(offs) >= 2 and not (ons and max(ons.values()) > max(offs.values()))


def near_off(k, now, mins=35):
    """sched_now said «on», but the next outage (schedule or announcement) starts within `mins` minutes: light switched off a little
    early is not an accident — and ХМВА often announces it a few minutes after it began (26.12: 09:00 outage, post at 09:06)."""
    try:
        if k[0] != "on" or not k[1]:
            return False
        h, m = map(int, k[1].split(":"))
        return 0 <= (h * 60 + m - (now.hour * 60 + now.minute)) % 1440 <= mins
    except Exception:  # noqa: BLE001
        return False


EARLY_OFF = 20       # minutes: light switched off this little before the window is still that planned outage (like ann_ended)


def before_window(k, since, now):
    """True when people were already without light (`since`, a timestamp) well before the planned outage `k` began —
    then the outage does not explain it, and «це за графіком, а не аварія» would be untrue (29.12: 1.1, off since 17:15, window 18:00)."""
    if not since or len(k) < 3 or not k[1]:
        return False
    h, m = map(int, k[1].split(":"))
    ago = (now.hour * 60 + now.minute - h * 60 - m) % 1440
    return since < now.timestamp() - (ago + EARLY_OFF) * 60


def big_fix_text(items, now, since=None):
    """The correction added to a big-accident post when the same підчерги turn out to be in a scheduled/announced outage.
    since — when the post was made: before the outage began → the planned outage is only added, the accident is not taken back."""
    subs_ = sorted({x[0] for x in items if sched_now(x[0], now)[0] in ("ann", "sched", "maybe")},
                   key=lambda s: tuple(int(n) for n in s.split(".")))
    if not subs_:
        return ""
    k = sched_now(subs_[0], now)
    win = f" з {k[1]} до {k[2]}" if len(k) >= 3 and k[1] else ""
    who_ = "ХМВА оголосила відключення" if k[0] == "ann" else "за графіком зараз відключення"
    if before_window(k, since, now):
        return (f"ℹ️ <b>Уточнення {now:%H:%M}: {who_} {', '.join(subs_)}{win}.</b> "
                "Але світла не було ще до цього — так писали сусіди.")
    return f"ℹ️ <b>Уточнення {now:%H:%M}: {who_} {', '.join(subs_)}{win} — це за графіком, а не аварія.</b>"


BIG_FIX_ON = True    # the owner saw the text and approved it on 26.12.2026


def big_text(items, closed="", sure=True):
    """items: [(sub, people, after)] → the channel post. after = «18:00» when light was not given back after an announced outage."""
    late, acc = {}, []
    for sub, n, af in items:
        (late.setdefault(af, []) if af else acc).append((sub, n))
    head = [f"⚠️ <b>Світло не повернули після {af}: {', '.join(s_ for s_, _ in l)}</b>" for af, l in late.items()]
    if TRUTH:
        head = [f"👥 <b>Сусіди пишуть: світло не повернули після {af} — {', '.join(s_ for s_, _ in l)}</b>" for af, l in late.items()]
        if acc:
            head.append(f"👥 <b>Сусіди пишуть, що немає світла: {', '.join(s_ for s_, _ in acc)}</b>")
        head.append("Офіційного повідомлення про аварію поки немає.")
    elif acc:
        head.append(f"⚠️ <b>Світла немає не за графіком: {', '.join(s_ for s_, _ in acc)}</b>")
    text = ("\n".join(head) + "\n\nТак за останню годину написали сусіди.\n"
            "📞 Аварійна Херсонобленерго: (0552) 48-06-20\n\n"
            "У вас так само або вже дали? Натисніть у боті «Немає світла» чи на сайті (після пошуку адреси) «Як у вас зараз?» — так усі бачать, де насправді немає світла.")
    if closed and not sure:
        text += "\n\nℹ️ <b>Нових повідомлень «немає світла» майже немає.</b>"      # it went quiet: not the same as «світло є»
    elif closed:
        text += "\n\n✅ <b>Сусіди пишуть, що світло повернули.</b>"
    return text


# The red picture on accident posts (30.12.2026, the owner's ask): text can't be red in Telegram or Viber. Off → the same posts as text.
RED_ON = True


def red_send(send, name, kind, text, now, kb=None, photo=None):
    """An accident post in the channel: the red picture with the text under it, or the text alone if the picture did not go.
    Returns (message id, is it a picture) — a picture's text is edited by another method (red_edit)."""
    if RED_ON and photo and len(re.sub(r"<[^>]+>", "", text)) <= 900:            # Telegram takes 1024 under a picture; room for «✅ …»
        try:
            import card
            return photo("@" + name, card.render_alarm(kind, now), caption=text, reply_markup=kb)["message_id"], True
        except Exception as e:  # noqa: BLE001
            print("bot: red picture failed", str(e)[:80])
    extra = {"reply_markup": kb} if kb else {}
    return send("sendMessage", chat_id="@" + name, text=text, disable_notification=True, disable_web_page_preview=True, **extra)["message_id"], False


def red_edit(send, name, mid, text, pic):
    if pic:
        return send("editMessageCaption", chat_id="@" + name, message_id=mid, caption=text, parse_mode="HTML")
    return send("editMessageText", chat_id="@" + name, message_id=mid, text=text, disable_web_page_preview=True)


def vb_city(st, news_, said, now, when=None):
    """A short city news post → Viber (tall picture) and Facebook (wide), the same text under it (city_card.py; 02.01.2027). It has a queue
    of its own, st["vb_city"]: an announcement or an accident never waits for it.
    when — the time of the official post, it stands on the picture. False — the caller sends the text alone, as before."""
    if (now.hour, now.minute) >= (21, 45):
        return False
    try:
        import city_card
        import viber
        its = city_card.items(news_)
        text = viber.plain(said)
        full = None
        if len(text) > 768:                                     # Viber takes no more under a picture: shorter texts there, the links stay
            links_ = viber.plain(said.rsplit("\n\n", 1)[-1])
            n = max(40, (740 - len(links_)) // len(news_) - 20)
            full, text = text, viber.plain("\n\n".join("{} {}\n{}".format(*KIND.get(k, ("📢", "Місто")), _clean(t, n)) for k, t in news_)) + "\n\n" + links_
        return bool(vb_pic_queue(st, city_card.render(its, when or now, tall=True), text, now.date(), now, prefix=f"misto-{now:%H%M}",
                                 fallback_text=full, fb_png=city_card.render(its, when or now), slot="vb_city"))
    except Exception as e:  # noqa: BLE001
        print("bot: city picture failed", type(e).__name__)
        return False


def vb_city_pic(st, now=None, online=None):
    """The city pictures that wait → Viber and Facebook once they are online; after 8 minutes the text alone."""
    left = []
    for pend in st.pop("vb_city", None) or []:
        try:
            if not _vb_out(st, pend, now or datetime.datetime.now(KYIV), online, 23):
                left.append(pend)
        except Exception as e:  # noqa: BLE001
            print("bot: city picture not sent", type(e).__name__)
    if left:
        st["vb_city"] = left


def vb_red(st, kind, text, now, subs_=()):
    """The same post in Viber (tall picture) and Facebook (wide). The text alone when another picture waits, or late in the evening
    (vb_pic posts nothing after 22:00); not online in 8 minutes → the text alone too."""
    if RED_ON and not st.get("vb_pic") and (now.hour, now.minute) < (21, 45):
        try:
            import card
            if vb_pic_queue(st, card.render_alarm(kind, now, subs_, tall=True), text, now.date(), now, prefix=f"acc-{now:%H%M}",
                            fb_png=card.render_alarm(kind, now, subs_)):
                st["vb_pic"].update(late=480, red=kind)
                return True
        except Exception as e:  # noqa: BLE001
            print("bot: red picture for viber failed", type(e).__name__)
            st.pop("vb_pic", None)
    return vb(text, st)


def vb_red_drop(st, kind):
    """The accident ended before its picture went out: don't post it. True → Viber never heard of it, so no «✅» there either."""
    if (st.get("vb_pic") or {}).get("red") != kind:
        return False
    st.pop("vb_pic")
    return True


def big_acc_channel(st, now=None, send=None, photo=None):
    """A big accident (BIG_MIN neighbours of a підчерга, light due by the schedule and announcements) → one silent post in the channel;
    more підчерги meanwhile → the same post is edited; when the neighbours say light is back → «✅ 19:40 — світло повернули» added.
    By day only (8–21), at most BIG_DAY posts a day, nothing while the owner stopped automatic posts (auto_off)."""
    now = now or datetime.datetime.now(KYIV)
    photo = photo or (None if send else send_photo)
    send = send or api
    name = channel_name()
    b = st.setdefault("big", {})
    today, t = now.date().isoformat(), now.timestamp()
    if b.get("d") != today:
        b.clear()
        b.update(d=today, n=0)
    if not BIG_ON or not name or st.get("auto_off"):
        return
    if AB_NOW.get("why") == "official":
        # 28.12: the whole city is dark by an official post — the pinned 🔴 post says it; a «4.3: світла немає не за графіком» post is
        # noise and reads as if only 4.3 were dark. A post of this kind made meanwhile goes away
        cur = b.get("cur")
        if cur and cur.get("mid") and not cur.get("gone"):
            try:
                send("deleteMessage", chat_id="@" + name, message_id=cur["mid"])
            except Exception as e:  # noqa: BLE001
                print("bot: big post delete failed", str(e)[:80])
            cur["gone"] = 1
        return
    live = []
    for sub in subs():
        off, on = off_since(st, sub, now), live_users(st, sub, t)[1]
        if len(off) >= BIG_MIN and len(live_users(st, sub, t, web=False)[0]) >= BIG_BOT and len(off) > 2 * len(on) \
                and sched_now(sub, now)[0] == "on" and not near_off(sched_now(sub, now), now) and not ended_recently(sub, now):
            live.append((sub, len(off), after_end(sub, t)))
    cur = b.get("cur")
    if cur and t - cur["t"] > 4 * 3600:
        cur = b["cur"] = None                     # too old to edit: a new accident gets a new post
    if cur and not cur.get("closed") and BIG_FIX_ON:
        fx = big_fix_text(cur["items"], now, cur.get("t"))
        if fx:
            cur["closed"] = f"{now:%H:%M}"
            bump(st, "ap_bigfix")
            try:
                red_edit(send, name, cur["mid"], big_text(cur["items"]) + "\n\n" + fx, cur.get("pic"))
                if not TRUTH and not vb_red_drop(st, "subs"):
                    vb(fx, st)
            except Exception as e:  # noqa: BLE001
                print("bot: big accident correction failed", str(e)[:80])
            return
    if cur and not cur.get("closed"):
        subs_now = {s_ for s_, _, _ in live}
        # light back = few «немає» AND light due now; a підчерга in a scheduled/announced outage is not «light back» (that is big_fix_text)
        gone = [x for x in cur["items"] if x[0] not in subs_now and count_off(st, x[0]) < 5
                and sched_now(x[0], now)[0] not in ("ann", "sched", "maybe")]
        new = [x for x in live if x[0] not in {y[0] for y in cur["items"]}]
        # keep the neighbours' count honest: it was taken when it crossed BIG_MIN; refresh it once it grew by 5+
        cnt = {x[0]: x[1] for x in live}
        grew = [y for y in cur["items"] if cnt.get(y[0], 0) >= y[1] + 5]
        if (new or grew) and 8 <= now.hour < 21:
            cur["items"] = [(y[0], max(y[1], cnt.get(y[0], 0)), *y[2:]) for y in cur["items"] if y[0] in subs_now or y not in gone] + new
            if not new:
                return                                  # only more people: the text has no numbers, nothing to change
            try:
                red_edit(send, name, cur["mid"], big_text(cur["items"]), cur.get("pic"))
            except Exception as e:  # noqa: BLE001
                print("bot: big accident edit failed", str(e)[:80])
        elif len(gone) == len(cur["items"]):
            sure = not TRUTH or all(back_sure(st, x[0], now, cur["t"]) for x in cur["items"])
            ons = [last_words(st, x[0], cur["t"], t, web=False)[1] for x in cur["items"]]
            if not sure and any(o and t - min(o.values()) < BACK_HOLD + 120 for o in ons):
                return              # 31.12, 18:43: «нових повідомлень майже немає» two minutes after the first «є»: ten minutes more and it is known
            cur["closed"] = max(back_time(st, x[0], now, cur["t"]) for x in cur["items"]) if TRUTH and sure else f"{now:%H:%M}"
            lc = b.setdefault("last_closed", {})
            for x in cur["items"]:
                lc[x[0]] = int(t)
            try:
                red_edit(send, name, cur["mid"], big_text(cur["items"], cur["closed"], sure), cur.get("pic"))
                if not TRUTH and not vb_red_drop(st, "subs"):
                    vb(f"✅ Сусіди пишуть, що світло повернули: {', '.join(x[0] for x in cur['items'])}.", st)
            except Exception as e:  # noqa: BLE001
                print("bot: big accident close failed", str(e)[:80])
        return
    if not live or not 8 <= now.hour < 21 or b.get("n", 0) >= BIG_DAY:
        return
    lc = b.get("last_closed") or {}
    live = [x for x in live if t - lc.get(x[0], 0) >= 3600]
    if not live:
        return
    live.sort(key=lambda x: -x[1])
    try:
        mid, pic = red_send(send, name, "subs", big_text(live), now, photo=photo,
                            kb={"inline_keyboard": [[{"text": "📍 Мій графік", "url": "https://svitlo-kherson.github.io/"},
                                                     {"text": "🔌 Повідомити", "url": "https://t.me/svitlokherson_bot?start=nl_"}]]})
        b["cur"] = {"mid": mid, "t": int(t), "items": live, "pic": pic}
        if not TRUTH:
            vb_red(st, "subs", big_text(live), now, [x[0] for x in live])
        b["n"] = b.get("n", 0) + 1
        bump(st, "ap_big")
    except Exception as e:  # noqa: BLE001
        print("bot: big accident post failed", str(e)[:80])


def count_off(st, sub):
    return len(live_users(st, sub)[0])


def early_on(st, sub, k, now):
    """How many neighbours say «світло є» although the outage k (sched_now) should be on, 0 when that is not sure. The board and the
    post in the chat use the same rule. 30.12, 21:00: 11 «є» written before 21:00 became «відключення закінчилось раніше» the minute
    it began. Only «є» written 15+ minutes after the start counts, and nothing is said in the first half an hour: light is often
    switched off a little late."""
    off, _ = live_users(st, sub, now.timestamp())
    ran = (now.hour * 60 + now.minute - _iv(k[1], k[2])[0]) % 1440
    t0 = now.replace(second=0, microsecond=0).timestamp() - ran * 60
    on = {x["u"] for x in recent_rows(st, sub, now.timestamp()) if not x["off"] and x["t"] >= t0 + 15 * 60}
    return 0 if ran < 30 or len(on) < (BACK_MIN if TRUTH else 2) or len(on) <= len(off - on) else len(on)


def neighbours_back(sub):
    """How many neighbours say «світло є» (more than say «немає») — from reports.json, which the bot writes without personal data."""
    try:
        x = (json.loads(OUT.read_text(encoding="utf-8")).get("subs") or {}).get(sub) or {}
    except Exception:  # noqa: BLE001
        return 0
    on = x.get("on", 0)
    return on if on >= 2 and on > x.get("off", 0) else 0


def neighbours_off(sub):
    """(people, last time) when the neighbours say «немає світла» the way the site shows «Світла немає не за графіком»:
    at least 5 in the last hour and twice as many as say «є» — from reports.json."""
    try:
        x = (json.loads(OUT.read_text(encoding="utf-8")).get("subs") or {}).get(sub) or {}
    except Exception:  # noqa: BLE001
        return 0, "", ""
    off = x.get("off", 0)
    return (off, x.get("last", ""), x.get("after", "")) if off >= 5 and off > 2 * x.get("on", 0) else (0, "", "")


def after_report(sub, off, st=None, invite=True):
    n = count_off(st, sub) if st else 0
    if off:
        head = f"✅ <b>Дякуємо! Записали:</b> у підчерзі <b>{sub}</b> немає світла 🔌"
        try:
            k = sched_now(sub)
            known = why_text(why_dark(sub, st=st))
            head += ("\n\n" + ("⚡ " if AB_NOW.get("why") == "official" else "🗓 ") + known[0].upper() + known[1:] if known else
                     "\n\n📢 " + f"ХМВА оголосила відключення з {k[1]} до {k[2]} — світло мають дати орієнтовно о <b>{k[2]}</b>." if k[0] == "ann" else
                     f"\n\n🗓 Зараз відключення за графіком — до <b>{k[2]}</b>." if k[0] == "sched" else
                     f"\n\n🗓 {cap(may_off(st, sub, k))}" if k[0] == "maybe" else
                     "\n\n⚠️ За графіком зараз <b>має бути світло</b> — схоже на аварійне відключення. "
                     "Аварійна служба Херсонобленерго: <b>(0552) 48-06-20</b>.")
        except Exception:  # noqa: BLE001
            pass
        mid = (f"\n\n👥 За останню годину так написали {neigh(n)}." if n > 1 else "") + \
              "\n\nКоли багато сусідів з однієї підчерги повідомлять одне й те саме, сайт покаже це всім 💛"
        btn = [{"text": "💡 Світло вже є", "callback_data": f"on_{sub}"}]
    else:
        head = f"💡 <b>Чудово!</b> Записали: у підчерзі <b>{sub}</b> світло є."
        mid = "\n\nДякуємо, що тримаєте сусідів у курсі 💛"
        btn = [{"text": "🔌 Знову немає", "callback_data": f"off_{sub}"}]
    sched = sub_times(sub)
    if sched:
        mid += f"\n\n🗓 За графіком у {sub} світла немає: {sched}"
    rows = [btn, [{"text": "🔁 Інша підчерга", "callback_data": "pick"},
                  {"text": f"🗓 Графік {sub}", "web_app": {"url": f"{SITE}?q={sub}"}}]]
    if off and invite and neighbours_row(sub):
        rows.insert(1, neighbours_row(sub))
    if off:                         # more neighbours report → the site sees it sooner
        rows.append([{"text": "📤 Попросити сусідів теж повідомити", "url": "https://t.me/share/url?" + urllib.parse.urlencode(
            {"url": "https://t.me/svitlokherson_bot", "text": f"🔌 У підчерзі {sub} немає світла? Напишіть цьому боту «{sub} немає світла» — "
                                                                "коли нас буде багато, сайт «Світло Херсон» покаже це всім:"})}])
    if not off:                    # only when the light is back: asking for money while someone sits in the dark is not the moment
        rows.append([{"text": "💛 Подякувати", "url": JAR}])
    return head + mid, {"inline_keyboard": rows}


def sub_times(sub):
    """Today's outage hours of the черга this підчерга belongs to, from data.json."""
    try:
        q = sub.split(".")[0]
        for x in json.loads((ROOT / "data.json").read_text(encoding="utf-8")).get("queues", []):
            if str(x.get("q")) == q:
                return ", ".join(f"{a}–{'24:00' if b == '00:00' else b}" for a, b in x.get("times") or [])
    except Exception:  # noqa: BLE001
        pass
    return ""


JAR = "https://send.monobank.ua/jar/57vSCo5spS"


def dn_amounts(note=""):
    """Ready amounts: the jar link fills the sum in by itself (?a=). note — the payment comment (?t=): the person sees it and
    can change it, and the owner sees in the jar which message the payment came from."""
    t = "&t=" + urllib.parse.quote(note) if note else ""
    return [{"text": "☕ 20 ₴", "url": JAR + "?a=20" + t}, {"text": "🥤 50 ₴", "url": JAR + "?a=50" + t},
            {"text": "🥐 100 ₴", "url": JAR + "?a=100" + t}]


DN_LIGHT = "Дякую! Світло дали"                # payment comments = where the person came from
DN_MORN = "Дякую за ранковий графік"
DN_CHAN = "Дякую! З каналу"
DN_CHAT = "Дякую! З чату"
DN_HOL = "Зі святом!"


def jar_link(note):
    """The jar with a payment comment, for a link inside HTML text."""
    return html_escape(JAR + "?t=" + urllib.parse.quote(note))


def sunday_ask(now, note, n=0, shift=0):
    """The donation words of the Sunday posts: four approved endings in turn (the owner, 29.12.2026) — the same words every week stop
    being read. n — real answers about addresses this week (0 → another ending); shift — the chat gets another one than the channel.
    On the day of a holiday post nobody is asked twice: only «send it to a neighbour»."""
    share = "Немає змоги підтримати? Надішліть графік одному сусіду — це теж допомога 📤"
    if now.date().isoformat() in HOLIDAYS:
        return "Надішліть графік одному сусіду — це теж допомога 📤"
    a = f'<a href="{jar_link(note)}">'
    k = (now.date().toordinal() // 7 + shift) % 4     # not the ISO week: 53 → 1 at New Year would repeat an ending
    if k == 0 and n:
        w = "запитання" if n % 10 in (1, 2, 3, 4) and not 11 <= n % 100 <= 14 else "запитань"
        return f"Цього тижня бот відповів на <b>{n}</b> {w} про адреси. Якщо одне з них ваше — {a}підтримайте</a> 💛"
    if k == 3:
        return share
    if k == 2:
        return f"Без реклами й платних функцій. Так і залишиться, поки {a}нас підтримують сусіди</a> 🤝"
    return f"Сайт робить один Херсонець у вільний час. {a}Чашка кави від вас</a> — і робота триває ☕"
DONATE = ("💛 <b>Підтримати «Світло Херсон»</b>\n\n"
          "Бот і сайт безкоштовні й без реклами — щодня самі перевіряють графік і новини ХМВА за вас. "
          "Працюють, поки їх підтримують ті, кому вони допомагають. Ваша підтримка дає час на нове корисне.\n\n"
          "Натисніть суму — відкриється monobank, сума вже вписана. Будь-яка картка, без реєстрації 🙏")
DONATE_V = [   # 27.12: the same words every time stop being read — a different honest one each week (same four as on the site)
    "🏠 <b>Цей сайт і бот зробив Херсонець для Херсонців</b>\n\nБез реклами, грантів і фірм — сусід, який щодня перевіряє графік за вас. "
    "Чашка кави від вас — і все працює далі.",
    "⏱ <b>Скільки часу вам зекономив цей бот?</b>\n\nНе треба шукати по каналах і перепитувати в чатах — графік і оголошення ХМВА приходять самі. "
    "Якщо допомагає — віддячте, скільки не шкода.",
    "🤝 <b>Херсонці тримають «Світло Херсон» разом</b>\n\nБот і сайт живуть лише на підтримці тих, кому допомагають: без реклами й платних функцій. "
    "Навіть 20 ₴ мають значення.",
    "🧣 <b>Тепла вам цієї зими</b>\n\nМи стежимо за світлом за вас, щоб ви могли бути з рідними. Якщо бот допоміг — підтримайте, щоб він працював і далі.",
]


DONATE_DEV = ("🔧 <b>Допоможіть сайту ставати кращим</b>\n\n"         # approved by the owner 30.12.2026
              "Сайт і бот робить Херсонець у вільний час. Нещодавно пошук навчився краще розуміти назви вулиць і сіл, "
              "а години без світла тепер видно одразу. Далі — ще точніший пошук і зручніший бот. Підтримайте, скільки не шкода.")


def donate_text(now=None, uid=None):
    """The support screen: half of the people (by their hash) always see the «development» text, the others — one of four, by week."""
    now = now or datetime.datetime.now(KYIV)
    dev = uid is not None and int(who(uid)[-1], 16) % 2
    return (DONATE_DEV if dev else DONATE_V[now.isocalendar()[1] % len(DONATE_V)]) + "\n\nНатисніть суму — відкриється monobank, сума вже вписана. Будь-яка картка, без реєстрації 🙏"



INVITE = ("💛 <b>Запросіть сусідів і рідних</b>\n\n"
          "Перешліть їм це повідомлення або натисніть «Поділитися»:\n\n"
          "— — —\n"
          "💡 <b>Світло Херсон</b> — графік відключень за вашою адресою: " + "https://svitlo-kherson.github.io/" + "\n"
          "📣 Новини: t.me/svitlokherson\n"
          "💬 Чат сусідів (світло, продам/обміняю, допомога): t.me/svitlo_kherson_chat\n"
          "🤖 Повідомити, що немає світла: t.me/svitlokherson_bot")
INVITE_KB = {"inline_keyboard": [[{"text": "📤 Поділитися", "url": "https://t.me/share/url?" + urllib.parse.urlencode(
    {"url": "https://svitlo-kherson.github.io/", "text": "💡 Графік світла в Херсоні за адресою + чат сусідів t.me/svitlo_kherson_chat"})}],
    [{"text": "💬 Чат сусідів", "url": "https://t.me/svitlo_kherson_chat"}, {"text": "📣 Канал", "url": "https://t.me/svitlokherson"}]]}


WELCOME = ("👋 <b>Вітаю! Я бот «Світло Херсон»</b> 💡\n\n"
           "Я скажу, <b>коли у вас вимикають світло</b>.\n\n"
           "✍️ Напишіть свою адресу, наприклад: <b>Перекопська 146</b>\n\n"
           "🔌 Світла немає не за графіком? Натисніть «Немає світла» — сусіди побачать.\n"
           "🔔 «Сповіщення» — напишу, коли оголосять відключення.\n"
           "🏙️ «Місто» — вода, транспорт, робота й телефони.\n"
           "🙋 Щось сталося? Напишіть просто: «немає води», «загубила паспорт» — підкажу, куди звернутися.\n\n"
           "Кнопки — внизу ⬇️\n"
           "💬 Чат сусідів: t.me/svitlo_kherson_chat · 📣 Канал: t.me/svitlokherson\n\n"
           "<i>ℹ️ Неофіційний бот — за даними Херсонобленерго та ХМВА.</i>")
# big buttons under the input field: easier than /commands for everyone
MENU = {"keyboard": [[{"text": "🗓 Мій графік"}, {"text": "🔔 Сповіщення"}],
                     [{"text": "🔌 Немає світла"}, {"text": "⚡ Хто зараз без світла"}],
                     [{"text": "🏙️ Місто"}, {"text": "📞 Телефони"}],
                     [{"text": "❤️ Підтримати"}, {"text": "✍️ Адміністратору"}]],
        "resize_keyboard": True, "is_persistent": True, "input_field_placeholder": "Напишіть адресу: Перекопська 146"}
MENU_CMD = {"🗓 Мій графік": "/mij", "📅 Мій графік": "/mij", "🔔 Сповіщення": "/pidpys", "🔌 Немає світла": "/nemae", "🕯 Немає світла": "/nemae",   # the old button on phones that still show the previous menu
            "⚡ Хто зараз без світла": "/zaraz", "🏙️ Місто": "/misto", "📞 Телефони": "/telefony", "✍️ Адміністратору": "/lyst", "❤️ Підтримати": "/donate", "💛 Підтримати": "/donate"}


UNSUB_RE = re.compile(r"(?:стоп|stop|(?:хочу\s+|як\s+|как\s+)?(?:відписа(?:тися|тись|ти)|отписаться|отписать|відпишіть|отпишите)(?:\s+мене|\s+меня)?|"
                      r"(?:хочу\s+|як\s+|как\s+)?(?:вимкн(?:ути|іть|и)|відключ(?:ити|іть|и)|прибра?ти|выключить|отключить|отключите)\s+(?:всі\s+|все\s+|ці\s+)?(?:сповіщення|повідомлення|уведомления|сообщения|розсилку|рассылку)|"
                      r"(?:більше\s+|больше\s+)?не\s+(?:пишіть|пиши|пишите|надсилайте|надсилай|присылайте)\s+(?:мені|мне)(?:\s+більше|\s+больше)?)[\s.!?]*", re.I)


def add_report(st, uid, sub, off):
    now = time.time()
    h = who(uid)
    (st.get("pend") or {}).pop(h, None)      # any report (a button, a subчерга, an address) closes «waiting for the address»
    mine = [r for r in st["reports"] if r["u"] == h]
    if sum(1 for r in mine if now - r["t"] < 3600) >= PER_HOUR:
        return False
    st["reports"] = [r for r in st["reports"] if not (r["u"] == h and r["s"] == sub and now - r["t"] < WINDOW)]
    st["reports"].append({"u": h, "s": sub, "off": bool(off), "t": int(now)})
    ask = st.setdefault("ask", {})
    if off:
        ask[h] = {"c": _enc(uid), "s": sub, "t": int(now)}    # acc_followup: «an hour ago you wrote no light — how now?»
    else:
        ask.pop(h, None)
    day = datetime.datetime.now(KYIV).date().isoformat()
    dd = st.get("day") if (st.get("day") or {}).get("d") == day else {"d": day, "n": 0}
    dd["n"] = dd.get("n", 0) + 1
    st["day"] = dd
    if off:
        bump(st, "rep")
    st["lb_dirty"] = 1                         # the pinned «Світло зараз» in the chat changes soon, not in 5 minutes
    count_reporter(st, uid)
    return True


def admins():
    """Telegram ids of the administrators (scripts/admins.txt, encrypted: see adminids.py)."""
    return adminids.ids(TOKEN, ADMINS_F)


ADMIN_HELP = ("🛠 <b>Команди власника</b>\n\n"
              "/admin — панель з кнопками\n"
              "/cherga — листи без відповіді й усе, що чекає на ваше рішення\n"
              "/telefon — змінити телефон служби на сайті й у боті\n"
              "/note — оголошення на головній сайту (в канал не йде)\n"
              "/site — сховати або показати розділи сайту\n"
              "/plan — пости на тиждень, кожен можна пропустити\n"
              "/stop — зупинити всі пости й розсилки, крім світла · /start_all — увімкнути\n\n"
              "<b>На сайт і в канал</b>\n"
              "/alert ТЕКСТ — 🔴 червона смуга на сайті (3 год) + «ТЕРМІНОВО» в каналі\n"
              "/alert 12 ТЕКСТ — те саме на 12 год (можна від 1 до 48: 6, 12, 24…)\n"
              "/alert off — прибрати смугу з сайту і пост «ТЕРМІНОВО» з каналу й чату\n"
              "/zvirka — де графік розійшовся зі словами сусідів за 7 днів (у неділю приходить сама)\n"
              "/miss — що люди писали, а бот не зрозумів (без імен) — просто подивитися\n"
              "<i>Приклад:</i> /alert 6 ⚠️ У частині міста немає світла не за графіком. Причину з'ясовують — стежте за оголошеннями ХМВА.\n"
              "/news ТЕКСТ — 📢 новина на сайті (12 год) + у каналі · /news off — прибрати з сайту\n\n"
              "<b>Тільки в канал</b>\n"
              "/post ТЕКСТ — звичайний пост\n"
              "/post 18:00 ТЕКСТ — вийде о 18:00 (ще: завтра 9:00, 5.01 12:00)\n"
              "/poll Питання? | Варіант 1 | Варіант 2 — опитування\n"
              "📷 Фото з підписом «/post текст» або «/news текст» — пост з фото\n"
              "/edit НОВИЙ ТЕКСТ — виправити свій останній /post або /news\n"
              "/undo — видалити останній пост бота (канал, чат, Facebook)\n"
              "/rezhym — який графік бере сайт (Excel / новий PDF)\n"
              "/auto — щоденний пост «Світло сьогодні» (оновлюється сам), новини міста, питання дня в чаті (/auto off — вимкнути)\n\n"
              "<b>У чаті сусідів</b> — у відповідь на повідомлення людини\n"
              "/del — прибрати його\n"
              "/mute — лише читання на 24 год (/mute 3 — години, /mute 7d — дні)\n"
              "/unmute — знову дозволити писати\n"
              "/ban — заблокувати\n"
              "/warn — попередження (/warn причина), після третього за 30 днів доба лише читання\n"
              "/bans — тут, у боті: хто заблокований або мовчить\n"
              "/porada — спитати автора, чи можна показати пораду в каналі\n"
              "/chat off — закрити чат на 2 години (пишуть лише адміни), /chat on — відкрити. Це пишіть тут, у боті\n\n"
              "<b>Інше</b>\n"
              "/stan — чи все працює\n"
              "/rist — скільки людей заходить на сайт: сьогодні, по днях, ріст\n"
              "/stats — підписники, учасники чату, цифри тижня\n"
              "/links — усі посилання\n\n"
              "Повідомлення людей бот пересилає вам сюди. Фото й тексти про небезпечне бот перед публікацією перепитає.")


def links_text():
    l = links()
    return ("🔗 <b>Посилання</b>\n"
            f"🌐 Сайт: {SITE}\n"
            + (f"📣 Канал: {l['channel']}\n" if l["channel"] else "")
            + (f"💬 Чат: {l['chat']}\n" if l["chat"] else "")
            + (f"📳 Viber-канал: {l['viber']}\n" if l.get("viber") else "")
            + (f"📘 Facebook: {l['facebook']}\n" if l.get("facebook") else "")
            + "🤖 Бот: https://t.me/svitlokherson_bot\n"
            "⚙️ Перевірка сайту: https://github.com/svitlo-kherson/svitlo-kherson.github.io/actions")


def links():
    """Public channel / chat links of the site (scripts/links.json), e.g. https://t.me/svitlo_kherson."""
    try:
        d = json.loads(LINKS.read_text(encoding="utf-8"))
        return {k: str(d.get(k) or "").strip() for k in ("channel", "chat", "viber", "facebook")}
    except Exception:  # noqa: BLE001
        return {"channel": "", "chat": "", "viber": "", "facebook": ""}


def gone_msg(e):
    """The message was deleted or is too old to edit (only then is a new one posted instead)."""
    t = str(e).lower()
    return "not found" in t or "can't be edited" in t or "message_id_invalid" in t


def answer_cb(cb, **k):
    """Answer a button tap. When the bot was busy (e.g. sending hundreds of notifications) the tap may be too old to answer:
    that must not stop the actual reply."""
    if cb.pop("_acked", None) and not k:
        return                                 # ack_all() has already done it
    try:
        api("answerCallbackQuery", callback_query_id=cb["id"], **k)
    except Exception as e:  # noqa: BLE001
        print("bot: late button answer", str(e)[:80])


def ack_all(ups):
    """In a rush many taps come at once and are handled one by one: stop the «loading» on all the buttons right away (30.12).
    Taps answered with a pop-up text (cv…, st_…) are left to their own code."""
    cbs = [u["callback_query"] for u in ups if "callback_query" in u]
    cbs = [c for c in cbs if c.get("data") == "st_open" or not (c.get("data") or "").startswith(("cv", "st_", "pr_"))]
    if len(ups) < 2 or not cbs:
        return

    def one(c):
        answer_cb(c)
        c["_acked"] = True
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        list(ex.map(one, cbs))


def closed_topic(key, tp=None):
    """27.12: people talk in General, so «Балачки», «Знайомства», «Діти й школа», «Пенсії», «Авто» are closed (scripts/topics.json
    "closed") and what the bot did there now happens in General."""
    return key in ((tp or topics()).get("closed") or [])


def topic_thread(key, tp=None):
    """The thread to post in for a topic: its id, or None for General when the topic is closed (or missing)."""
    tp = tp or topics()
    return None if closed_topic(key, tp) else tp.get(key)


def in_thread(msg, tid):
    """Is the message in this topic? None = General (a reply in General may still carry a thread id, so ask is_topic_message)."""
    return not msg.get("is_topic_message") if tid is None else msg.get("message_thread_id") == tid


# ads written in General → moved to their topic (forwarded with the author's name, the original removed, a short note for 2 minutes)
MOVE = [
    ("market", re.compile(r"^\W*(?:продам|продаю|прода[єе]ться|продаётся|куплю|обміняю|обменяю|обмін|обмен|віддам|отдам|віддаю|отдаю)(?![\w])", re.I),
     "🛒 «Оголошення»", "там його побачать покупці"),
    ("rent", re.compile(r"^\W*(?:здам|здаю|сдам|сдаю|зніму|сниму)(?![\w])|(?:шукаю|ищу)\s+(?:квартир|кімнат|комнат|будин|дом)\w*\s+(?:в\s+)?(?:оренд|аренд)", re.I),
     "🛒 «Оголошення»", "там його побачать ті, хто шукає"),
    ("jobs", re.compile(r"(?<![\w])(?:вакансі\w*|ваканси\w*|шукаю\s+роботу|ищу\s+работу|потріб\w*\s+(?:працівник|робітник|продав|воді|вантажник|прибиральн)\w*"
                        r"|требу\w*\s+(?:работник|рабочи|продав|водител|грузчик|уборщиц)\w*)", re.I),
     "💼 «Робота»", "там його побачать ті, хто шукає роботу"),
    ("masters", re.compile(r"(?:шукаю|ищу|потрібен|потрібна|нужен|нужна|порадьте|посоветуйте|порекомендуйте)\s+(?:\w+\s+)?(?:майстр|мастер|електрик|электрик|сантехн|зварюв|сварщик)\w*"
                           r"|(?<![\w])(?:пропоную\s+послуги|предлагаю\s+услуги)", re.I),
     "🔧 «Майстри й послуги»", "там його побачать майстри"),
    ("pets", re.compile(r"(?:загуб\w*|потерял\w*|пропа\w*|зник\w*|втік|втекл\w*|сбежал\w*|знайш\w*|знайден\w*|найден\w*|нашли|прибил\w*)\s+(?:\w+\s+){0,2}"
                        r"(?:кіт|кот|котик\w*|кошк\w*|кішк\w*|киц\w*|пес|песик\w*|собак\w*|цуцен\w*|щен\w*|тварин\w*)(?![\w])", re.I),
     "🛒 «Оголошення»", "там його побачать і поширять"),
    ("ride", re.compile(r"(?<![\w])(?:попутк\w*|підвез\w*|подвез\w*|хто\s+їде|кто\s+едет)(?![\w])", re.I),
     "🛒 «Оголошення»", "там його побачать водії"),
]


def ad_kind(msg, tp):
    """An ad written in General (not a reply in a conversation): (key, title, why) of its topic, or None."""
    if msg.get("is_topic_message") or msg.get("reply_to_message") or not tp.get("move_ads"):
        return None
    text = (msg.get("text") or msg.get("caption") or "").strip()
    if len(text) < 8:
        return None
    for key, rx, title, why in MOVE:
        if tp.get(key) and not closed_topic(key, tp) and rx.search(text):
            return key, title, why
    return None


def move_ad(st, msg, tp):
    k = ad_kind(msg, tp)
    if not k:
        return False
    key, title, why = k
    chat = msg["chat"]["id"]
    text = (msg.get("text") or msg.get("caption") or "")
    if key == "market" and HUM.search(text) and SALE.search(text) and not FREE.search(text):
        try_delete(chat, msg["message_id"])               # a sale of humanitarian aid is not moved anywhere
        try:
            n = api("sendMessage", chat_id=chat, text=HUM_NOTE, disable_notification=True)
            if isinstance(n, dict) and n.get("message_id"):
                st.setdefault("tmp_del", []).append([chat, n["message_id"], int(time.time()) + 180])
        except Exception:  # noqa: BLE001
            pass
        bump(st, "hum")
        return True
    try:
        r = api("forwardMessage", chat_id=chat, from_chat_id=chat, message_id=msg["message_id"], message_thread_id=tp[key], disable_notification=True)
    except Exception as e:  # noqa: BLE001
        print("bot: move ad failed", e)
        return False
    if not (isinstance(r, dict) and r.get("message_id")):
        return False
    try_delete(chat, msg["message_id"])
    remember_moved(st, r["message_id"], (msg.get("from") or {}).get("id"))
    if key == "market":                                   # the moved ad counts for the evening «what neighbours offer» too
        market_check(st, dict(msg, message_id=r["message_id"], message_thread_id=tp["market"]), tp)
    if key == "masters":
        try:
            master_tip(st, dict(msg, message_id=r["message_id"], message_thread_id=tp["masters"]), tp)
        except Exception as e:  # noqa: BLE001
            print("bot: master tip failed", e)
    name = html.escape(((msg.get("from") or {}).get("first_name") or "").strip()[:40])
    try:
        n = api("sendMessage", chat_id=chat, disable_notification=True,
                text=f"📦 {name + ', п' if name else 'П'}еренесли ваше оголошення в тему {title} — {why} 🙏",
                reply_markup={"inline_keyboard": [[{"text": "👉 Перейти до теми", "url": chat_topic(key)}]]})
        if isinstance(n, dict) and n.get("message_id"):
            st.setdefault("tmp_del", []).append([chat, n["message_id"], int(time.time()) + 120])
    except Exception:  # noqa: BLE001
        pass
    bump(st, "moved")
    return True


# ---------- 30.12, 22:05, the owner's choice: reports about the light written in General go to «💡 Світло» and are answered there ----------
LIGHT_W = re.compile(r"(?<!\w)(?:світл|свет)", re.I)


def light_kind(msg, tp):
    """Is it a report or a question about the light to be moved? Only a message of its own: an answer to somebody stays where the talk is,
    and so does talk that only mentions the light («на Таврійському не вимикають уже тиждень…»), and ads and news about the whole city."""
    text = (msg.get("text") or "").strip()
    if msg.get("is_topic_message") or msg.get("reply_to_message") or not text or len(text) > 200 or text.startswith("/") \
            or not tp.get("move_ads") or not tp.get("light") or closed_topic("light", tp):
        return False
    named, words = bool(subs_in(light_norm(text))), len(re.findall(r"[^\W\d_]+", text))
    place = not named and words <= 8 and bool(addr_in(text, sentence=True))
    off, on = light_state(text, named or place)             # «Богуна 93, немає» is about the light too
    if named:
        return bool(off or on or BARE_SUB.match(text) or words <= 14 and (WHERE_Q.search(text) or words <= 6 and LIGHT_W.search(text)))
    if ANYWHERE.search(text) or words <= 12 and CITY_CHAT.search(text) and not off or bare_ask(text) or place and re.search(r"(?<!\w)(?:під)?черг|(?<!\w)(?:под)?очеред", text, re.I):
        return True
    if not (off or on) or ELSEWHERE.search(text):
        return False
    return place or words <= 6


def move_light(st, msg, tp):
    """→ True: moved (forwarded with the name, the original removed), counted once and answered in «💡 Світло». If the forward fails — False,
    and it is answered where it was written."""
    if not light_kind(msg, tp):
        return False
    chat, uid = msg["chat"]["id"], (msg.get("from") or {}).get("id")
    try:
        r = api("forwardMessage", chat_id=chat, from_chat_id=chat, message_id=msg["message_id"], message_thread_id=tp["light"], disable_notification=True)
    except Exception as e:  # noqa: BLE001
        print("bot: move light failed", e)
        return False
    if not (isinstance(r, dict) and r.get("message_id")):
        return False
    try_delete(chat, msg["message_id"])
    remember_moved(st, r["message_id"], uid)
    there = dict(msg, message_id=r["message_id"], message_thread_id=tp["light"], is_topic_message=True)
    try:
        light_reply(st, there, tp)
    except Exception as e:  # noqa: BLE001
        print("bot: light reply failed", e)
    bump(st, "mvl")
    g = st.setdefault("grp", {}).setdefault(who(uid), {})
    if time.time() - g.get("ml", 0) < 3600:          # told within the hour: they know where to look
        return True
    g["ml"] = int(time.time())
    name = html.escape(re.sub(r"[<>&@]", "", ((msg.get("from") or {}).get("first_name") or "").strip())[:30] or "Сусіде")
    try:                                             # the name is a mention: Telegram shows the person that they were spoken to
        n = api("sendMessage", chat_id=chat, disable_notification=True,
                text=f'💡 <a href="tg://user?id={uid}">{name}</a>, ваше повідомлення тепер у темі «Світло» — відповідь там. Про світло пишіть, будь ласка, одразу туди 🙏',
                reply_markup={"inline_keyboard": [[{"text": "👉 Моє повідомлення", "url": f"{chat_topic('light')}/{r['message_id']}"}]]})
        if isinstance(n, dict) and n.get("message_id"):
            st.setdefault("tmp_del", []).append([chat, n["message_id"], int(time.time()) + 600])
    except Exception as e:  # noqa: BLE001
        print("bot: move light note failed", e)
    return True


def remember_moved(st, mid, uid):
    """Who wrote a message the bot has moved: for /mute, /warn and the like in reply to it. Encrypted (PRIVATE), the last 300."""
    d = st.setdefault("mvl", {})
    d[str(mid)] = uid
    for k in list(d)[:-300]:
        d.pop(k)


def unmoved(st, src):
    """A message the bot has moved is its author's again: Telegram says it is from the bot."""
    uid = (st.get("mvl") or {}).get(str((src or {}).get("message_id")))
    if not uid or not (src.get("from") or {}).get("is_bot"):
        return src
    o = src.get("forward_origin") or {}
    return dict(src, **{"from": {"id": uid, "is_bot": False, "first_name": (o.get("sender_user") or {}).get("first_name") or o.get("sender_user_name") or ""}})


def thr_kw(tid):
    return {"message_thread_id": tid} if tid else {}


ASKS = re.compile(r"\?|(?<![\w])(?:де|куди|як|чи|хто|підкаж\w*|порад\w*|где|куда|как|кто|подскаж\w*|посовет\w*)(?![\w])", re.I)


def chat_topic(key="light"):
    """A link straight into a topic of the neighbours' chat (or the chat itself)."""
    base, tid = links().get("chat", "").rstrip("/"), topic_thread(key)
    return f"{base}/{tid}" if base and tid else base


def neighbours_row(sub):
    """«What do neighbours say» — at the moment a person really wants to know: no light, an accident, the light should be back."""
    u = chat_topic("light")
    return [{"text": f"💬 Що кажуть сусіди з {sub}", "url": u}] if u else None


def channel_name():
    m = re.search(r"t(?:elegram)?\.me/([A-Za-z0-9_]{4,})", links()["channel"])
    return m.group(1) if m else ""


POSTS = []        # this run's posts in the channel, for /undo (also kept in bot.json)
CHAT_FW = []
FOUND = {}        # this run's found addresses: typed text → street (only the street words go to queries.json, see spell.py)      # [channel message id, chat, its copy in the chat «Новини» topic] — to remove both together


def channel_kb(ask=True):
    row = [{"text": "🏠 Мій графік", "url": SITE}]
    if links()["chat"]:
        row.append({"text": "💬 Чат сусідів", "url": links()["chat"]})
    return {"inline_keyboard": [row] + ([[{"text": "❤️ Підтримати", "url": JAR}]] if ask else [])}


def to_channel(html_text, photo=None, poll=None, silent=False, ask=True, mirror=True):
    """Post to the public channel (the bot must be its admin). Returns a line for the owner with the post link.
    mirror=False — the caller sends its own copy to Viber and Facebook (rubric.py: with a picture).
    ask=False — urgent news: no «Підтримати» under it."""
    name = channel_name()
    if not name:
        return ""
    kb = channel_kb(ask)
    try:
        if poll:
            r = api("sendPoll", chat_id="@" + name, question=poll[0][:300], options=[{"text": o[:100]} for o in poll[1][:10]], is_anonymous=True)
        elif photo:
            r = api("sendPhoto", chat_id="@" + name, photo=photo, caption=html_text[:1024], parse_mode="HTML", reply_markup=kb,
                    disable_notification=silent)
        else:
            r = api("sendMessage", chat_id="@" + name, text=html_text, reply_markup=kb, disable_notification=silent)
        POSTS.append(r["message_id"])
        extra = ""
        tp = topics()
        cn = re.search(r"t(?:elegram)?\.me/([A-Za-z0-9_]{4,})", links()["chat"])
        if tp.get("news") and cn and not poll:      # the same news in the chat's «📢 Новини» topic
            try:
                fw = api("forwardMessage", chat_id="@" + cn.group(1), message_thread_id=tp["news"], from_chat_id="@" + name,
                         message_id=r["message_id"], disable_notification=True)
                CHAT_FW.append([r["message_id"], "@" + cn.group(1), fw.get("message_id")])
                extra = "\n💬 І в чаті, тема «Новини»."
            except Exception:  # noqa: BLE001
                pass
        if mirror and not poll and html_text and vb(html_text):
            extra += "\n🟣 І у Viber-каналі."
        return f"\n📣 У каналі: https://t.me/{name}/{r['message_id']}{extra}"
    except Exception as e:  # noqa: BLE001
        return f"\n⚠️ У канал не вдалося: {html.escape(str(e))[:200]}"


def prune_city(st, now=None):
    """Our own automatic city posts of the last 1.5 days that the (since improved) filter would not let in —
    interviews, deputies, attacks — are removed from the channel and from the chat «Новини» topic."""
    now = now or time.time()
    if now - st.get("prune_t", 0) < 20 * 60:
        return
    st["prune_t"] = now
    name = channel_name()
    if not name:
        return
    import news
    labels = "|".join(lab for _, lab in KIND.values())
    gone = st.setdefault("pruned", [])
    fwd = {a: (c, m) for a, c, m in st.get("cfw", [])}
    for mid, when, text in news.posts(news.fetch(f"https://t.me/s/{name}")):
        if mid in gone or now - when.timestamp() > 36 * 3600:
            continue
        head = re.match(rf"^\W*({labels})\s*\n", text)
        if not head:
            continue
        body = re.sub(r"\s*джерело(?:\s*\d)?(?:\s*·\s*джерело\s*\d)*\s*$", "", text[head.end():]).strip()
        bad = news.NOT_NEWS.search(body[:500]) or (news.DANGER.search(body) and news.city_kind(body) != "power")
        if not bad:
            continue
        try:
            api("deleteMessage", chat_id="@" + name, message_id=mid)
            print("bot: removed city post", mid, body[:60].replace("\n", " "))
        except Exception as e:  # noqa: BLE001
            print("bot: remove failed", mid, e)
        if mid in fwd and fwd[mid][1]:
            try:
                api("deleteMessage", chat_id=fwd[mid][0], message_id=fwd[mid][1])
            except Exception:  # noqa: BLE001
                pass
        gone.append(mid)
    del gone[:-200]
    prune_chat_copies(st, name, [m for m in gone if m not in fwd])


def prune_chat_copies(st, name, mids):
    """Copies in the chat «Новини» topic made before their ids were kept: look once at today's messages after the
    morning board — each is forwarded to the owner and at once deleted there — and remove the copies of removed posts."""
    todo = [m for m in mids if m not in st.setdefault("orph", [])]
    adm, chat = sorted(admins()), _chat()
    start = (st.get("board") or {}).get("chat")
    if not todo or not adm or not chat or not start:
        return
    st["orph"] = (st["orph"] + todo)[-200:]
    left, miss = set(todo), 0
    for i in range(int(start) + 1, int(start) + 400):
        if not left or miss > 60:
            break
        try:
            r = api("forwardMessage", chat_id=adm[0], from_chat_id=chat, message_id=i, disable_notification=True)
        except Exception:  # noqa: BLE001
            miss += 1
            continue
        miss = 0
        try:
            api("deleteMessage", chat_id=adm[0], message_id=r["message_id"])
        except Exception:  # noqa: BLE001
            pass
        fo = r.get("forward_origin") or {}
        if fo.get("type") == "channel" and ((fo.get("chat") or {}).get("username") or "").lower() == name.lower() and fo.get("message_id") in left:
            try:
                api("deleteMessage", chat_id=chat, message_id=i)
                print("bot: removed chat copy", i, "of", fo.get("message_id"))
            except Exception as e:  # noqa: BLE001
                print("bot: chat copy remove failed", i, e)
            left.discard(fo.get("message_id"))


def run_admin(st, chat, text, photo=None, ok=False):
    """An owner's command; ok — the owner has confirmed a post that hold() stopped."""
    if not ok and admin_cmds.hold(st, chat, text, photo):
        return
    st.setdefault("posts", [])
    before, fb0 = len(POSTS), (st.get("fb") or {}).get("last")
    try:
        handle_admin(chat, text, st, photo)
    finally:
        cmd = (re.match(r"/(\w+)", text) or [None, ""])[1].lower()
        admin_cmds.remember(st, cmd, POSTS[before:], photo, fb0)
        st["posts"] = (st["posts"] + POSTS)[-20:]
        POSTS.clear()
        keep_copies(st)


def keep_copies(st):
    """The copies in the chat «Новини» topic: written down at once, a run of the bot lives only two minutes (before 30.12 they were lost)."""
    st["cfw"] = ((st.get("cfw") or []) + CHAT_FW)[-100:]
    CHAT_FW.clear()


def handle_admin(chat, text, st=None, photo=None):
    now = datetime.datetime.now(KYIV)
    cmd0 = (re.match(r"/(\w+)", text) or [None, ""])[1].lower()
    if admin_cmds.private(st if st is not None else {}, chat, cmd0, text):
        return
    if cmd0 == "links":
        api("sendMessage", chat_id=chat, text=links_text())
        return
    if cmd0 == "miss":                           # what people wrote that the bot did not understand — one message to copy
        rep_ = miss_report()
        for i in range(0, len(rep_), 3800):
            api("sendMessage", chat_id=chat, text=rep_[i:i + 3800])
        return
    if cmd0 == "zvirka":
        api("sendMessage", chat_id=chat, text=accuracy.report(st if st is not None else {}, now))
        return
    if cmd0 == "post":
        body = re.sub(r"^/post(?:@\w+)?\s*", "", text, flags=re.S).strip()
        if not body and not photo:
            api("sendMessage", chat_id=chat, text="Напишіть так: /post ТЕКСТ (або фото з підписом /post ТЕКСТ)")
            return
        if admin_panel.timed(st if st is not None else {}, chat, body, photo):       # «/post 18:00 ТЕКСТ»
            return
        api("sendMessage", chat_id=chat, text="✅ Опубліковано." + to_channel(html.escape(body), photo=photo))
        return
    if cmd0 == "poll":
        parts = [x.strip() for x in re.sub(r"^/poll(?:@\w+)?\s*", "", text, flags=re.S).split("|") if x.strip()]
        if len(parts) < 3:
            api("sendMessage", chat_id=chat, text="Напишіть так:\n/poll Чи є у вас світло? | Так | Ні | Частково")
            return
        api("sendMessage", chat_id=chat, text="✅ Опитування опубліковано." + to_channel("", poll=(parts[0], parts[1:])))
        return
    if cmd0 == "auto":
        arg = re.sub(r"^/auto(?:@\w+)?\s*", "", text).strip().lower()
        if arg in ("off", "стоп", "вимк", "0"):
            st["auto_off"] = True
        elif arg in ("on", "вкл", "увімк", "1"):
            st.pop("auto_off", None)
        on = not (st or {}).get("auto_off")
        api("sendMessage", chat_id=chat, text=(("✅ Автопости <b>увімкнені</b>: щодня після 7:00 — один тихий пост «Світло сьогодні», "
                                               "який сам оновлюється з кожним оголошенням ХМВА; окремі тихі пости — лише про аварії води, газу, тепла, транспорту.\nВимкнути: /auto off") if on else
            "⏸ Автопости <b>вимкнені</b> разом із нагадуваннями про світло. Увімкнути: /auto on") + ("\n\n⏸ Діє /stop: виходять лише пости про світло. Увімкнути все: /start_all" if on and (st or {}).get("stop") else ""))
        return
    if cmd0 == "rezhym":
        arg = re.sub(r"^/rezhym(?:@\w+)?\s*", "", text).strip().lower()
        mp = ROOT / "mode.json"
        if arg in ("pdf", "auto"):
            mp.write_text(json.dumps({"mode": arg}) + "\n", encoding="utf-8")
        try:
            cur = json.loads(mp.read_text(encoding="utf-8")).get("mode", "auto")
        except Exception:  # noqa: BLE001
            cur = "auto"
        api("sendMessage", chat_id=chat, text=(f"📄 Режим графіка: <b>{cur}</b>\n\n"
                                               "<b>auto</b> — сайт бере Excel Херсонобленерго; новий PDF-графік вмикається сам, "
                                               "коли ХМВА почне оголошувати підчерги, яких немає в поточному (напр. 4.4, 6.1).\n"
                                               "<b>pdf</b> — одразу перейти на PDF-графік з ksoe.com.ua.\n\n/rezhym pdf · /rezhym auto"))
        return
    if cmd0 == "stats":
        l = links()
        lines = ["📊 <b>Статистика</b>"]
        for k, lab in (("channel", "📣 Підписників каналу"), ("chat", "💬 Учасників чату")):
            n = re.search(r"t(?:elegram)?\.me/([A-Za-z0-9_]{4,})", l[k])
            if n:
                try:
                    lines.append(f"{lab}: <b>{api('getChatMemberCount', chat_id='@' + n.group(1))}</b>")
                except Exception:  # noqa: BLE001
                    pass
        tnow = time.time()
        rep = [r for r in (st or {}).get("reports", []) if r["off"] and tnow - r["t"] < WINDOW]
        by = {}
        for r in rep:
            by.setdefault(r["s"], set()).add(r["u"])
        lines.append(f"🔔 Підписані на сповіщення: <b>{len((st or {}).get('sb') or {})}</b>")
        lines.append("🔌 «Немає світла» за годину: " + (", ".join(f"{k} — {len(v)}" for k, v in sorted(by.items())) or "немає"))
        c = week_counters(st or {}, now, False)
        wku = (st or {}).get("wku") or {}
        rows = [("👥 Людей писали боту", len(wku.get("h", [])) if wku.get("w") == now.strftime("%G-W%V") else 0), ("🔎 Відповідей за адресою", c.get("ans", 0)),
                ("💬 Відповідей у чаті", c.get("grp", 0)), ("🔍 Адрес не знайшов", c.get("nf", 0)), ("🤔 Не зрозумів", c.get("unk", 0)),
                ("🛡 Прибрано небезпечного в чаті", c.get("safe", 0)), ("❤️ Натиснули «Підтримати»", c.get("don", 0))]
        if any(n for _, n in rows):
            lines.append("\n🗓 <b>Цей тиждень</b>\n" + "\n".join(f"{t}: <b>{n}</b>" for t, n in rows if n))
        lines.append(f"\n🌐 {SITE}")
        api("sendMessage", chat_id=chat, text="\n".join(lines))
        return
    m = re.match(r"/(alert|news)(?:@\w+)?\s*(.*)$", text, re.S)
    if not m:
        api("sendMessage", chat_id=chat, text=ADMIN_HELP)
        return
    cmd, rest = m.group(1), m.group(2).strip()
    if cmd == "alert":
        if rest.lower() in ("off", "стоп", "прибрати", "0"):
            ALERT.write_text(json.dumps({"text": "", "until": now.isoformat(timespec="minutes"), "set": now.isoformat(timespec="minutes")}, ensure_ascii=False) + "\n", encoding="utf-8")
            gone = []
            aps = (st or {}).get("alert_posts") if st is not None else None
            for ap in (aps or []):                # the «ТЕРМІНОВО» posts of the alerts: from the channel and the chat «Новини» topic too
                name = channel_name()
                try:
                    api("deleteMessage", chat_id="@" + name, message_id=ap["ch"])
                    gone.append("з каналу")
                except Exception as e:  # noqa: BLE001
                    print("bot: alert post delete failed", e)
                if ap.get("fw"):
                    try:
                        api("deleteMessage", chat_id=ap["fw"][0], message_id=ap["fw"][1])
                        gone.append("з чату (тема «Новини»)")
                    except Exception as e:  # noqa: BLE001
                        print("bot: alert chat copy delete failed", e)
                st["posts"] = [m for m in st.get("posts", []) if m != ap["ch"]]
                st["cfw"] = [x for x in st.get("cfw", []) if x[0] != ap["ch"]]
                CHAT_FW[:] = [x for x in CHAT_FW if x[0] != ap["ch"]]
                POSTS[:] = [m for m in POSTS if m != ap["ch"]]
            if aps:
                st.pop("alert_posts", None)
            gone = list(dict.fromkeys(gone))
            api("sendMessage", chat_id=chat, text="✅ Червону смугу прибрано. На сайті зникне за 1–3 хв."
                                                  + (f"\n🗑 Пост «ТЕРМІНОВО» видалено: {' і '.join(gone)}." if gone else
                                                     "\nℹ️ Пост у каналі бот не пам'ятає (його зроблено раніше) — видаліть його командою /undo.")
                                                  + f"\n🌐 {SITE}")
            return
        hm = re.match(r"(\d{1,2})\s+(.+)$", rest, re.S)
        hours, body = (int(hm.group(1)), hm.group(2)) if hm and 1 <= int(hm.group(1)) <= 48 else (3, rest)
        body = " ".join(body.split())[:300]
        if not body:
            api("sendMessage", chat_id=chat, text=ADMIN_HELP)
            return
        until = now + datetime.timedelta(hours=hours)
        ALERT.write_text(json.dumps({"text": body, "until": until.isoformat(timespec="minutes"), "set": now.isoformat(timespec="minutes")}, ensure_ascii=False) + "\n", encoding="utf-8")
        n_posts, n_fw = len(POSTS), len(CHAT_FW)
        ch = to_channel(f"🔴 <b>ТЕРМІНОВО</b>\n\n{html.escape(body)}", photo=photo, ask=False)
        if st is not None and len(POSTS) > n_posts:            # remember it: «/alert off» takes this post away too
            st.setdefault("alert_posts", []).append({"ch": POSTS[-1], "fw": (CHAT_FW[-1][1:] if len(CHAT_FW) > n_fw else None)})
            st["alert_posts"] = st["alert_posts"][-5:]
        api("sendMessage", chat_id=chat, text=f"✅ Готово. Червона смуга на сайті до {until:%H:%M} (з’явиться за 1–3 хв):\n\n{html.escape(body)}\n\n🌐 На сайті: {SITE}{ch}")
        return
    try:
        items = json.loads(OWNER.read_text(encoding="utf-8")).get("items", [])
    except Exception:  # noqa: BLE001
        items = []
    if rest.lower() in ("off", "стоп", "прибрати", "0"):
        items = []
        msg = "Ваші новини прибрано з сайту."
    else:
        body = rest.strip()[:600]
        if not body:
            api("sendMessage", chat_id=chat, text=ADMIN_HELP)
            return
        until = now + datetime.timedelta(hours=12)
        items = [i for i in items if i.get("until", "") > now.isoformat()][-4:]
        items.append({"text": body, "at": f"{now:%H:%M}", "d": f"{now:%Y-%m-%d}", "until": until.isoformat(timespec="minutes")})
        msg = f"✅ Готово. Новина на сайті до {until:%H:%M} (з’явиться за 1–3 хв).\n🌐 На сайті: {SITE}" + to_channel(f"📢 {html.escape(body)}", photo=photo)
    OWNER.write_text(json.dumps({"items": items}, ensure_ascii=False) + "\n", encoding="utf-8")
    api("sendMessage", chat_id=chat, text=msg)


MISS_LOG = Path(tempfile.gettempdir()) / "svitlo_miss.log"      # NOT in the repository (it is public): lives as long as this bot run


def miss_log(kind, text):
    """What people wrote and the bot did not understand — without names — for the owner's /miss. Only on the runner's disk."""
    try:
        line = f"{datetime.datetime.now(KYIV):%d.%m %H:%M}|{kind}|{re.sub(chr(10), ' ', text.strip())[:160]}"
        old = MISS_LOG.read_text(encoding="utf-8").splitlines() if MISS_LOG.exists() else []
        MISS_LOG.write_text("\n".join((old + [line])[-300:]) + "\n", encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        print("bot: miss log failed", e)


def miss_report(limit=40):
    rows = []
    try:
        rows = [x.split("|", 2) for x in MISS_LOG.read_text(encoding="utf-8").splitlines() if x.count("|") >= 2][-limit:]
    except Exception:  # noqa: BLE001
        pass
    if not rows:
        return "Поки що порожньо: з моменту останнього перезапуску бота (раз на ~5 годин) нічого незрозумілого не було."
    names = {"адреса": "🔍 Адреса не визначена", "незрозуміло": "🤔 Не зрозумів", "без_підчерги": "❓ Без підчерги"}
    out = ["Що люди писали, а бот не зрозумів (без імен, останні " + str(len(rows)) + ").",
           "Робити нічого не треба: описки й нові назви вулиць бот вивчає сам, а що не зможе — покаже з кнопками.", ""]
    for kind in names:
        part = [f"• {t} — {x}" for t, k, x in rows if k == kind]
        if part:
            out += [names[kind] + ":"] + part + [""]
    out.append("ℹ️ Список живе лише поки працює цей запуск бота; в репозиторій тексти не потрапляють.")
    return "\n".join(out)


def forward_to_admins(msg, st=None, note=""):
    """What a person wrote and what the bot did with it. From the chat (the topic of ideas) it goes to the owner; a private message is only
    logged for /miss and the counts. False: nothing was taken (an ad, a link, a blocked person, the same person too often)."""
    text = (msg.get("text") or msg.get("caption") or "").strip()
    if not text or not admins():
        return False
    u = msg.get("from") or {}
    if st is not None and letters.banned(st, who(u.get("id"))):
        return False
    if u.get("id") in admins():
        return False                          # the owner's own messages (testing the site's buttons): no copy «від» themselves
    if SPAM.search(text) or SPAM_PM.search(text) or len(text) > 600:
        return False                          # links, @channels, long ads: never to the owner
    if st is not None:
        lim = st.setdefault("fwn", {})
        h = who(u.get("id"))
        day = datetime.datetime.now(KYIV).date().isoformat()
        e = lim.get(h) if (lim.get(h) or {}).get("d") == day else {"d": day, "n": 0}
        if e["n"] >= 5:
            lim[h] = e
            return False                      # the same person again and again: the bot answers them, the owner is not flooded
        e["n"] += 1
        lim[h] = e
        for k in [k for k, v in lim.items() if v.get("d") != day]:
            lim.pop(k, None)
    who_ = (u.get("first_name") or "") + (f" @{u['username']}" if u.get("username") else "")
    if (msg.get("chat") or {}).get("type") in ("group", "supergroup"):      # from the chat: answer there, by the link
        base = links().get("chat", "").rstrip("/")
        link = f"{base}/{msg.get('message_thread_id')}/{msg.get('message_id')}" if base and msg.get("message_thread_id") else base
        lines = [f"💬 <b>{html.escape(note or 'Повідомлення в чаті')}</b> від {html.escape(who_.strip() or 'людини')}:", "",
                 f"«{html.escape(text[:1500])}»", "", f"↩️ Відповісти в чаті: {link}" if link else ""]
        try:
            for a_ in admins():
                api("sendMessage", chat_id=a_, text="\n".join(lines), disable_notification=True)
        except Exception as e:  # noqa: BLE001
            print("bot: ideas to owner", e)
        return True
    # 31.12, the owner: letters by themselves. A private message is only counted here; the owner gets what is sent through «Адміністратору»
    kind = ("незрозуміло" if note.startswith("не зрозумів") else
            "адреса" if ("не знаходить адресу" in note or "адресу не визначив" in note) else
            "без_підчерги" if "запитав підчергу" in note else "")
    if kind:
        miss_log(kind, text)
    if kind == "адреса" and st is not None:
        bump(st, "nf")
    return True


NOT_CLEAR = ("🤔 <b>Я не зрозумів.</b> Спробуйте коротше:\n📍 адреса — скажу підчергу й графік\n🔌 «4.3 немає» — запишу, що немає світла\n"
             "🙋 /kudy — підкажу, куди звернутися\n\nНе допомогло? Напишіть адміністратору 👇")


def to_person(to, text):
    """The administrator's answer: a new message of the bot, not a forwarded one."""
    api("sendMessage", chat_id=to, text="💬 <b>Відповідь від «Світло Херсон»:</b>\n\n" + text +
        "\n\n<i>Можна відповісти просто тут, у боті: натисніть кнопку.</i>", reply_markup=letters.AGAIN)


def owner_reply(st, msg):
    """The owner answered («Відповісти») a forwarded message: send the text to that person."""
    rt = msg.get("reply_to_message") or {}
    key = fw_key(msg["chat"]["id"], rt.get("message_id"))
    enc = (st.get("fw") or {}).get(key)
    body = (msg.get("text") or msg.get("caption") or "").strip()
    if (msg.get("text") or "").startswith("/"):
        return False                          # «/stats» written as an answer is a command, not a letter to the person
    to = _dec(enc) if enc else None
    if not to:
        if not re.match(r"✉️|✍️ Лист|↩️ Напишіть|🔎 На сайті не знайшло", rt.get("text") or ""):
            return False
        api("sendMessage", chat_id=msg["chat"]["id"], text="⚠️ Не надіслано: це повідомлення задавнє, бот уже не пам’ятає, від кого воно.", reply_to_message_id=msg["message_id"])
        return True
    try:
        if not msg.get("text"):               # a photo goes to the person too (before 30.12 it went to the channel)
            if not msg.get("photo"):
                api("sendMessage", chat_id=msg["chat"]["id"], text="⚠️ Не надіслано: людині можна відповісти лише текстом або фото.", reply_to_message_id=msg["message_id"])
                return True
            api("sendMessage", chat_id=to, text="💬 <b>Відповідь від «Світло Херсон»:</b>", reply_markup=letters.AGAIN)
            api("copyMessage", chat_id=to, from_chat_id=msg["chat"]["id"], message_id=msg["message_id"])
            letters.answered(st, to)
            api("sendMessage", chat_id=msg["chat"]["id"], text="✅ Надіслано людині.", reply_to_message_id=msg["message_id"])
            return True
        to_person(to, html.escape(body[:3500]))
        letters.answered(st, to)
        api("sendMessage", chat_id=msg["chat"]["id"], text="✅ Надіслано людині.", reply_to_message_id=msg["message_id"])
    except Exception as e:  # noqa: BLE001
        api("sendMessage", chat_id=msg["chat"]["id"], text=f"⚠️ Не вдалося надіслати: людина, мабуть, зупинила бота.\n<code>{html.escape(str(e)[:200])}</code>")
    return True


NOLIGHT = re.compile(r"(?:нема\w*|не\s*ма[єе]|нету|нет|відсутн\w*|пропал\w*|зникл\w*|вимкн\w*|вирубил\w*|отключ\w*|відключ\w*|выключ\w*|погас\w*|згас\w*)\s+(?:\w+\s+)?(?:світл|свет|електр|струм)"
                     r"|(?:світл\w*|свет\w*|електр\w*|струм\w*)\s+(?:\w+\s+){0,2}(?:нема|не\s*ма[єе]|нет|зникл|пропал|відсутн|вимкн|відключ|отключ|выключ|погас|згас|вирубил)"
                     r"|(?:світл\w*|свет\w*)\s+(?:\w+\s+)?не\s+(?:дали|дал[аи]|включ\w*|увімкн\w*|ввімкн\w*|з.явил\w*|появил\w*)"
                     r"|(?:у|в)\s+нас\s+(?:його|его)\s+(?:нема\w*|не\s*ма[єе]\w*|нету|нет)"
                     r"|не\s+за\s+графік|без\s+світла|без\s+света|чому\s+(?:\w+\s+)?(?:нема|не\s*ма)"
                     r"|^\W*(?:знову\s+|опять\s+|вже\s+|уже\s+)?(?:вимкнул\w*|відключил\w*|отключил\w*|выключил\w*)\W*$"
                     r"|^\W*(?:знову|опять|вже|уже|досі|все\s+ще|все\s+еще)\s+(?:нема\w*|нету|нет)\W*$"
                     r"|(?:у|в)\s+нас\s+темно", re.I)


ONLIGHT = re.compile(r"(?:світл\w*|свет\w*|електр\w*)\s+(?:\w+\s+){0,3}?(?:є|есть|дали|дал[аи]|включ\w*|увімкн\w*|ввімкн\w*|з.явил\w*|появил\w*|повернул\w*|горить|горит)(?![\w])"
                     r"|(?<![\w])(?:є|есть|дали|включили|увімкнули|ввімкнули)\s+(?:\w+\s+)?(?:світл|свет)", re.I)
NOT_ON = re.compile(r"(?<![\w])(?:не|ні|ще\s+не|досі\s+не)\s+(?:\w+\s+)?(?:є|есть|дали|дал[аи]|включ|увімкн|ввімкн|з.явил|появил|повернул|горить|горит)|\?|^\s*(?:чи|коли|когда|де|где|а\s+де)\b", re.I)
NOT_SUB = re.compile(r"(?:(?:в|у)\s+(?:мене|нас|меня)\s+)?(?:не|нет|ні)\s+(?:в\s+|у\s+)?(?:підчерг\w*\s+|подочеред\w*\s+)?([1-6])\s*[.,]\s*([1-9])(?![\d])", re.I)


def onlight_answer(st, msg, chat, uid, text):
    """«Світло є», «світло поки ще є», «дали світло»: record it and say what it means for the person's підчерга."""
    if NOT_ON.search(text) or NOLIGHT.search(text) or HEARSAY.search(text) or A_WHILE.search(text):
        return False
    explicit = list(dict.fromkeys(known_subs(st, uid, text, nosub=True)))[:3]
    use = explicit or list(dict.fromkeys(known_subs(st, uid, text)))[:SUBS_MAX]       # a підчерга in the text, an ADDRESS in it, or saved subscriptions
    if not use:
        api("sendMessage", chat_id=chat, text="💡 <b>Дякуємо! А яка у вас підчерга?</b> Натисніть свою — запишемо, що світло є.\n\n"
                                              "Не знаєте підчергу — напишіть адресу, наприклад «Перекопська 146».", reply_markup=sub_keyboard("on"))
        forward_to_admins(msg, st, "«світло є» — запитав підчергу (не вказана)")
        return True
    if not explicit and len(use) > 1:
        ask_report_sub(st, uid, chat, use, off=False)
        return True
    out, notes = [], []
    for sb in use:
        add_report(st, uid, sb, False)
        k = sched_now(sb)
        if k[0] == "ann":
            why = (f"ХМВА оголосила відключення для {sb} з {k[1]} до {k[2]}, але у вас світло ще є 👍 "
                   "Буває, що вимикають трохи пізніше або відключення скасовують — про всяк випадок зарядіть телефон 🔋")
            notes.append(f"{sb}: ще є, хоча ХМВА оголосила {k[1]}–{k[2]}")
        elif k[0] == "sched":
            why = f"За графіком у {sb} зараз відключення (до {k[2]}), але світло є 👍 Можуть вимкнути пізніше — зарядіть телефон 🔋"
            notes.append(f"{sb}: є, хоча за графіком до {k[2]} немає")
        elif k[0] == "on" and k[2] == "ann":
            why = f"Так і має бути. Але ХМВА оголосила відключення для {sb} о <b>{k[1]}</b> — зарядіть телефон 🔋"
            notes.append(f"{sb}: є (відключення о {k[1]})")
        else:
            why = "Так і має бути: ХМВА зараз не оголошувала відключень для вашої підчерги."
            notes.append(f"{sb}: є")
        out.append(f"💡 <b>Підчерга {sb}</b>: записали, що світло є.\n{why}")
    rows = [[{"text": "🔌 Світла вже немає", "callback_data": f"off_{use[0]}"}, {"text": "🔁 Інша підчерга", "callback_data": "pick"}],
            [{"text": f"🗓 Графік {use[0]}", "web_app": {"url": f"{SITE}?q={use[0]}"}}]]
    out += [x for x in (split_line(st, sb) for sb in use) if x]
    api("sendMessage", chat_id=chat, text="\n\n".join(out) + "\n\nДякуємо, що тримаєте сусідів у курсі 💛", reply_markup={"inline_keyboard": rows})
    forward_to_admins(msg, st, "записав «світло є» · " + "; ".join(notes))
    return True


def notsub_answer(st, msg, chat, uid, text):
    """«В мене не 5.2»: the person is not in that підчерга — take it out of their notifications and help find the right one."""
    m = NOT_SUB.search(text)
    if not m:
        return False
    sb = f"{m.group(1)}.{m.group(2)}"
    e = (st.get("sb") or {}).get(who(uid)) or {}
    had = drop_sub(st, who(uid), sb)
    left = e.get("s") or []
    if had and left and all(f"{a}.{b}" in [sb, *left] for a, b in re.findall(r"(?<![\d.,])([1-6])\s*[.,]\s*([1-3])(?!\d)", text)):
        say_dropped(st, chat, who(uid), [sb])      # their own one is there already: nothing to look for
        forward_to_admins(msg, st, f"прибрав {sb} зі сповіщень")
        return True
    t = (f"👌 <b>Зрозумів — прибрав {sb}</b> з ваших сповіщень." + (f" Залишились: <b>{', '.join(left)}</b>." if left else " Інших підчерг у вас немає.")
         if had else f"👌 <b>Зрозумів — у вас не {sb}.</b>")
    t += ("\n\nЩоб дізнатися свою підчергу, напишіть <b>адресу</b> (наприклад «Перекопська 146») або оберіть підчергу нижче — "
          "я надсилатиму оголошення саме для неї.\n\nЯкщо Херсонобленерго назвало вам іншу підчергу, ніж сайт, — напишіть сюди адресу і цю підчергу, ми перевіримо.")
    api("sendMessage", chat_id=chat, text=t, reply_markup=sub_keyboard("sub"))
    forward_to_admins(msg, st, (f"прибрав {sb} зі сповіщень" if had else f"людина каже, що в неї не {sb}") + ", запропонував вибрати свою підчергу")
    return True


# ---------- answers to ordinary messages, without the owner ----------
INTENTS = [
    ("thanks", re.compile(r"^\W*(?:(?:дуже|щиро|велике|величезне|сердечно)\s+)*(?:дякую|дякуємо|дяк|спасиб\w*|спасибі|thanks?|thank you|супер|клас|молодц\w*|👍|❤️|💛|🙏)(?:\s+(?:вам|тобі|вас|тебе|дуже|велике|величезне|за\s+(?:допомогу|інформацію|відповідь|бот|сайт|швидку\s+відповідь)))*[\s!.,)👍❤️💛🙏]*$", re.I)),
    ("hello", re.compile(r"^\W*(?:привіт|вітаю|добр\w+\s+(?:день|ранок|вечір|ранку|вечора)|доброго\s+\w+|здрав\w*|hello|hi|start)\W*$", re.I)),
    ("wrong", re.compile(r"не\s+співпад|не\s+совпад|не\s+відповіда|неправильн|неверн|помилк|ошибк|не\s+та\s+черг|не\s+моя\s+черг|не\s+знаход|не\s+находит|не\s+працю|не\s+работа|не\s+відкрива", re.I)),
    ("water", re.compile(r"\bвод[аиуі]\b|водопостач|водоканал|воды\b", re.I)),
    ("heat", re.compile(r"опаленн|отоплен|тепло\b|батаре", re.I)),
    ("gas", re.compile(r"\bгаз\w*", re.I)),
    ("transport", re.compile(r"тролейбус|троллейбус|автобус|маршрут|транспорт", re.I)),
    ("when_on", re.compile(r"коли\s+(?:\w+\s+)?(?:дадуть|дадут|буде|будет|увімкн|включ|з.явиться|повернуть|дали)|когда\s+(?:\w+\s+)?(?:дадут|будет|включ)|до\s+котр\w+\s+(?:не\s+буде|нема)", re.I)),
    ("schedule", re.compile(r"графік|график|розклад|расписан|коли\s+(?:\w+\s+)?(?:відключ|вимкн|не\s+буде)|когда\s+(?:\w+\s+)?(?:отключ|выключ|не\s+будет)|черг|очеред", re.I)),
]


def known_subs(st, uid, text, nosub=False):
    """The person's підчерги: written in the message, an address in it, or their subscription."""
    sm = subs_in(text or "")
    if sm:
        return sm[:3]
    try:
        import addr
        r = addr.find_any(text, sentence=True)
        if r:
            return [r["sub"]]
    except Exception:  # noqa: BLE001
        pass
    if nosub:
        return []                 # an address from the site that is not in the file: ask, never the subscription's підчерга
    return (((st.get("sb") or {}).get(who(uid)) or {}).get("s") or [])[:SUBS_MAX]


def ask_report_sub(st, uid, chat, choices, off):
    """An untargeted light report with several saved підчерги needs one explicit choice."""
    verb = "немає світла" if off else "світло є"
    rows = [[{"text": f"{'🔌' if off else '💡'} {verb.capitalize()} — {named(st, who(uid), sub)}",
              "callback_data": f"{'off' if off else 'on'}_{sub}"}] for sub in choices]
    api("sendMessage", chat_id=chat,
        text="У вас збережено кілька підчерг. Щоб я записав повідомлення правильно, оберіть одну нижче або надішліть адресу:",
        reply_markup={"inline_keyboard": rows})


ASK_SUB = ("\n\nЩоб я відповів точно, напишіть <b>адресу</b> (наприклад «Перекопська 146») або <b>підчергу</b> (наприклад «2.3»). "
           "А щоб я сам писав вам про відключення — натисніть «🔔 Сповіщення» внизу.")


def city_today(kind):
    """Today's city news of this kind from the official channel (water, heat, gas, transport)."""
    nj = _news()
    today = datetime.datetime.now(KYIV).strftime("%Y-%m-%d")
    out = []
    for p in nj.get("city", []):
        if p.get("kind") == kind and p.get("d", today) == today:
            t = " ".join((p.get("text") or "").split())
            out.append(f"🕐 {p.get('at', '')} — {html.escape(t[:350])}" + ("…" if len(t) > 350 else ""))
    return out[-3:]


def _clean_post(t):
    """«🚎 До уваги херсонців! UPD: Відновили…» → «Відновили…»: the start a reader needs, without greetings and emoji."""
    t = " ".join((t or "").split())
    for _ in range(3):
        t = re.sub(r"^(?:[^\w«(]+|UPD\s*:\s*|До уваги (?:херсонців|мешканців|жителів)[^!.]*[!.]\s*|Зміни в роботі [^!.]*[!.]\s*)", "", t, flags=re.I)
    return t


def transport_text(now=None):
    """Today's transport like on the site: the newest change of the day on top, then the morning list of routes."""
    now = now or datetime.datetime.now(KYIV)
    today = now.strftime("%Y-%m-%d")
    nj = _news()
    t = nj.get("transport") or {}
    if t.get("d") != today:
        t = {}
    mins = lambda x: _mins(x) if re.fullmatch(r"\d{1,2}:\d{2}", str(x or "")) else -1  # noqa: E731
    ch = sorted((p for p in nj.get("city", []) if p.get("kind") == "transport" and p.get("d", today) == today
                 and mins(p.get("at")) > mins(t.get("at"))), key=lambda p: mins(p.get("at")))
    out = []
    if ch:
        c = _clean_post(ch[-1].get("text"))
        out.append(f"⚠️ <b>Зміни о {ch[-1].get('at')}:</b> {html.escape(c[:300])}" + ("…" if len(c) > 300 else ""))
    if t.get("bus") or t.get("trol"):
        head = f"🚌 <b>Зранку (о {t.get('at')}) курсували:</b>" if ch else "🚌 <b>Сьогодні курсують:</b>"
        out.append(head + ("\n• автобуси: " + ", ".join(t["bus"]) if t.get("bus") else "") +
                   ("\n• тролейбуси: " + ", ".join(t["trol"]) if t.get("trol") else ""))
        if t.get("note"):
            out.append("❗ " + html.escape(t["note"]))
    if not out:
        return "🚌 <b>Транспорт:</b> сьогодні офіційних повідомлень про маршрути ще не було."
    return "\n\n".join(out) + "\n\n<i>За повідомленнями ХМВА.</i>"


SHORT_OFF = re.compile(r"^\W*(?:(?:під)?черга\W*)?(?:([1-6])\s*[.,_:]\s*([1-3])\W*)?(?:(?:під)?черга\W*)?(?:(?:в|у)\s+(?:нас|мене)\s+)?"
                       r"(?:(?:теж|тоже|також|вже|уже|ще|досі|знову|опять|тільки\s+що|только\s+что|зараз|сейчас)\s+)*"
                       r"(?:нема\w*|не\s*ма[єе]|нет|нету|немає|зникл\w*|пропал\w*|вимкнул\w*|відключил\w*|отключил\w*|выключил\w*|вирубил\w*)\W*$", re.I)
IMPATIENT = re.compile(r"^\W*(?:що\s+ти\s+мовчиш|чого\s+мовчиш|ти\s+де|ало+|алло+|ну\s+і\s+ігнор|ну\s+и\s+игнор|игнор|ігнор|нет\s+ответа|немає\s+відповіді|"
                       r"відповідай\w*|ответь\w*|яка\s+причина|какая\s+причина|що\s+сталос[яь]|что\s+случилось|в\s+чому\s+справа|в\s+чем\s+дело|"
                       r"коли\s+дадуть|когда\s+дадут|коли\s+буде|когда\s+будет)\W*\??\W*$", re.I)


# «Чи є зараз світло на будь якій черзі взагалі?», «де є світло?», «есть ли где-то свет?» (27.12): the whole city at a glance
CITY_Q = re.compile(r"(?:чи|де|где|есть\s+ли|є\s+десь|хоч\s+десь)\b[^?]{0,40}?(?:світл|свет)\w*[^?]{0,40}?(?:будь\s*як|хоч\s*де|взагалі|вообще|у\s+місті|в\s+місті|в\s+городе|у\s+херсоні|в\s+херсоне|десь|где-то|где-нибудь|по\s+місту|по\s+городу|в\s+яких|в\s+каких|на\s+яких|на\s+каких)"
                    r"|(?:в|у|на)\s+(?:яких|каких)\s+(?:черг|черед|підчерг|подочеред)\w*\s+(?:є\s+|есть\s+)?(?:світл|свет)"
                    r"|(?:в|у|на)\s+(?:якому|каком)\s+рай(?:он\w*|не)\s+(?:є\s*|есть\s*)?(?:світл|свет)"
                    r"|^\W*(?:а\s+)?(?:де|где)\s+(?:зараз\s+|сейчас\s+)?(?:є|есть)\s+(?:світло|свет)\W*$", re.I)


def city_answer(st, chat):
    """The pinned «Світло зараз» board, sent to this person: every підчерга, the red bar line when it is up."""
    try:
        txt = light_board_text(st)
    except Exception as e:  # noqa: BLE001
        print("bot: city answer failed", e)
        return False
    txt = re.sub(r"\n📍 <b>Напишіть тут свою підчергу</b>.*?(?=\n)", "\n📍 Напишіть свою адресу, наприклад «Перекопська 146» — скажу саме про ваш будинок.", txt, flags=re.S)
    api("sendMessage", chat_id=chat, text=txt, disable_web_page_preview=True, reply_markup=feedback.add("city"))
    return True


# «Що зі світлом?», «Где свет?», «Свет дадут сегодня?», «А світло буде?», «Почему отключили», «Це аварія?», «Доколе» (27.12)
STATUS_Q = re.compile(r"(?:що|шо|что|чо|як|как)\s+(?:там\s+)?(?:зі?|із|со|с)\s+(?:світл|свет)|(?:^|\W)(?:де|где)\s+(?:світло|свет)\b"
                      r"|(?:світло|свет)\s+(?:сьогодні\s+|сегодня\s+)?(?:буде|будет|дадуть|дадут|включать|увімкнуть|ввімкнуть)\b"
                      r"|^\W*(?:яке|який|какое|какой)\s+(?:саме\s+|именно\s+)?(?:відключенн\w*|отключени\w*)\W*$"
                      r"|(?:^|\W)(?:чому|почему|чого|чего)\s+(?:знову\s+|опять\s+)?(?:вимкнули|відключили|отключили|выключили|вирубили|вырубили)\W*$"
                      r"|^\W*(?:це\s+|это\s+)?(?:аварі[яї]|авари[яи])\W*\??\W*$|^\W*(?:доколе|скільки\s+можна|сколько\s+можно|(?:скільки|сколько|довго|долго)\s+(?:ще\s+|еще\s+|ещё\s+)?(?:чекати|ждать))\W*$", re.I)


def impatient_answer(st, chat, uid, text, city=False):
    """«Що ти мовчиш?», «Ало», «Яка причина?», «Коли дадуть?» during an outage (27.12: people felt ignored): what we know for their
    підчерга right now, and who knows the reason."""
    mine = known_subs(st, uid, text)[:3]
    if not mine:                                    # their latest report in the last 6 hours tells the підчерга too
        h = who(uid)
        rep = [r for r in st.get("reports") or [] if r.get("u") == h and time.time() - r.get("t", 0) < 6 * 3600]
        mine = [rep[-1]["s"]] if rep else []
    if not mine and city and city_answer(st, chat):
        return True                                 # no підчерга known: the whole city at a glance
    if not mine:
        api("sendMessage", chat_id=chat, text="🙏 Я тут! Я бот — бачу графік, оголошення ХМВА й повідомлення сусідів.\n\n"
                                               "Напишіть свою <b>підчергу</b> (наприклад «5.2») або адресу — скажу, що з вашим світлом зараз." , reply_markup=MENU)
        return True
    parts = []
    for sb in mine[:2]:
        k, n = sched_now(sb), count_off(st, sb)
        if k[0] == "sched" and ann_wait():
            parts.append(f"❔ <b>{sb}</b>: {sched_line(sb).split(' ', 2)[2]}." + (f"\n👥 За годину {neigh(n)} написали, що світла немає." if n else ""))
        elif k[0] in ("ann", "sched"):
            parts.append(f"🔌 <b>{sb}</b>: відключення {'за оголошенням ХМВА' if k[0] == 'ann' else 'за графіком'} — світло мають дати орієнтовно о <b>{k[2]}</b>.")
        elif not ab_affects(sb) and (w := why_dark(sb, st=st))[0] and (n or w[0] == "late"):      # 31.12, 21:22: «Час відключення вже пройшов. Де світло»
            parts.append(f"⏳ <b>{sb}</b>: {why_text(w)}" + (f"\n👥 Так за годину написали {neigh(n)}." if n > 1 else ""))
        elif n and ab_affects(sb) and AB_NOW.get("why") == "official":
            parts.append(f"⚡ <b>{sb}</b>: {why_text(('official', '', '')).split(chr(10))[0]}\n👥 За годину {neigh(n)} написали, що світла немає.")
        elif n and k[0] == "maybe":
            parts.append(f"🔌 <b>{sb}</b>: {may_off(st, sb, k)}\n👥 За годину {neigh(n)} написали, що світла немає.")
        elif n:
            parts.append(f"⚠️ <b>{sb}</b>: світла немає <b>не за графіком</b> — так за годину написали {neigh(n)}. Схоже на аварію.")
        elif ab_affects(sb):
            parts.append(f"⚡ <b>{sb}</b>: зараз <b>аварійні відключення</b> — світла може не бути, хоч за графіком воно мало б бути.")
        else:
            parts.append(f"💡 <b>{sb}</b>: за графіком світло зараз має бути. Немає — натисніть «🔌 Немає світла», сусіди побачать.")
    parts += [x for x in (split_line(st, sb) for sb in mine[:2]) if x]
    api("sendMessage", chat_id=chat, text="🙏 Я тут! " + "\n".join(parts) +
        "\n\nПричину й точний час знає лише Херсонобленерго: <b>1549</b> або <b>(0552) 48-06-20</b>. "
        "Я бот і бачу графік та повідомлення сусідів — щойно вони напишуть, що світло дали, табло в чаті й сайт це покажуть.", reply_markup=feedback.add("imp"))
    bump(st, "imp")
    return True


def auto_reply(st, msg, chat, uid, text):
    """Ordinary questions get a real answer at once. → (handled, note for the owner or None = do not forward)."""
    kind = next((k for k, rx in INTENTS if rx.search(text)), None)
    if not kind:
        return False, None
    mine = known_subs(st, uid, text)[:3]
    if kind == "thanks":
        api("sendMessage", chat_id=chat, text="💛 Будь ласка! Радий допомогти. Якщо знадобиться — пишіть адресу або натискайте кнопки внизу.", reply_markup=MENU)
        dk = st.setdefault("dnk", {})              # a gentle ask for a donation: only at a «thank you», once in 30 days per person
        me, today = who(uid), datetime.date.today()
        try:
            last = datetime.date.fromisoformat(dk.get(me, "2000-01-01"))
        except ValueError:
            last = datetime.date(2000, 1, 1)
        if uid not in admins() and (today - last).days >= 30:
            dk[me] = str(today)
            for old in list(dk)[:-400]:
                dk.pop(old, None)
            ch = links().get("channel")
            api("sendMessage", chat_id=chat, text="🙏 Якщо сайт і бот допомогли — можна подякувати, скільки не шкода. Навіть 10 гривень допомагають."
                                                   + ("\n\n📢 А в нашому каналі — оголошення ХМВА й зміни графіка: коротко і без спаму." if ch else ""),
                reply_markup={"inline_keyboard": [dn_amounts(), [{"text": "💛 Інша сума", "url": JAR}]]
                                                 + ([[{"text": "📢 Канал", "url": ch}]] if ch else [])})
        return True, None
    if kind == "hello":
        api("sendMessage", chat_id=chat, text=WELCOME, reply_markup=MENU)
        return True, None
    if kind in ("when_on", "schedule"):
        if not mine:
            api("sendMessage", chat_id=chat, text=("💡 Коли дадуть світло — залежить від вашої підчерги." if kind == "when_on" else
                                                   "🗓 Графік залежить від вашої підчерги.") + ASK_SUB, reply_markup=MENU)
            return True, None
        parts = []
        for sb in mine:
            k = sched_now(sb)
            w = why_dark(sb, st=st)
            if kind == "when_on" and (w[0] in ("late", "official") or w[0] == "after" and count_off(st, sb) >= 2):
                t_ = why_text(w)
                parts.append(f"💡 <b>Підчерга {sb}</b>: {t_}")
            elif kind == "when_on":
                parts.append(f"💡 <b>Підчерга {sb}</b>: " + (
                    f"ХМВА оголосила відключення до {k[2]} — світло мають дати орієнтовно о <b>{k[2]}</b>." if k[0] == "ann" else
                    f"ХМВА на сьогодні ще нічого не оголошувала. Якщо світла немає за графіком, його мають дати о <b>{k[2]}</b>." if k[0] == "sched" and ann_wait() else
                    f"зараз відключення за графіком — світло має бути о <b>{k[2]}</b>." if k[0] == "sched" else
                    f"ХМВА зараз не оголошувала відключення. Якщо світла немає, схоже, вимкнули за графіком: мають дати о <b>{k[2]}</b>. "
                    "Не дадуть — телефонуйте <b>1549</b> або <b>(0552) 48-06-20</b>." if by_plan(st, sb, k) else cap(may_off(st, sb, k)) if k[0] == "maybe" else
                    "за графіком зараз <b>має бути світло</b>. Якщо його немає — це, мабуть, аварія: "
                    "Херсонобленерго (0552) 48-06-20. Натисніть «🔌 Немає світла» — сусіди побачать."))
            parts.append(status_full(sb))
        api("sendMessage", chat_id=chat, text="\n\n".join(parts), reply_markup=feedback.add(kind, status_kb(mine[0])))
        return True, None
    if kind == "transport":
        api("sendMessage", chat_id=chat, text=transport_text(),
            reply_markup=feedback.add(kind, {"inline_keyboard": [[{"text": "🔔 Писати мені про транспорт", "callback_data": "ci_n_top"}], [{"text": "🏙️ Місто", "callback_data": "ci_n_home"}]]}))
        return True, None
    if kind in ("water", "heat", "gas", "transport"):
        news = city_today(kind)
        phone = {"water": "💧 Водоканал: <b>066 040 01 32</b>", "heat": "🌡 Тепло (аварійна): <b>067 174 88 42</b>",
                 "gas": "🔥 Херсонгаз, аварія: <b>050 396 75 10</b> · запах газу — <b>104</b>",
                 "transport": "🚎 Новини транспорту — у нашому каналі t.me/svitlokherson"}[kind]
        title = {"water": "Вода", "heat": "Опалення", "gas": "Газ", "transport": "Транспорт"}[kind]
        body = (f"📢 <b>{title} — сьогодні в новинах міста:</b>\n" + "\n".join(news)) if news else \
               f"📢 <b>{title}:</b> сьогодні офіційних повідомлень про перебої немає."
        api("sendMessage", chat_id=chat, text=body + "\n\n" + phone, reply_markup=feedback.add(kind))
        return True, None
    if kind == "wrong":
        extra = ""
        if mine:
            extra = "\n\n" + "\n".join(f"🗓 Зараз: {sched_line(sb)}." for sb in mine)
        api("sendMessage", chat_id=chat, text=(
            "🙏 <b>Дякуємо, що написали!</b>\n\n"
            "Що варто знати:\n"
            "• Графік на сайті — це офіційний файл Херсонобленерго, а <b>оголошення ХМВА важливіші</b> за нього: якщо ХМВА "
            "оголосила інший час, сайт показує оголошення.\n"
            "• Якщо світла немає не за графіком — це, швидше за все, аварія: <b>(0552) 48-06-20</b>.\n"
            "• Якщо сайт показує не ту підчергу для вашого будинку — напишіть адміністратору адресу і яку підчергу вам назвали в Херсонобленерго."
            + extra), reply_markup=letters.WRITE)
        return True, "пояснив про графік і оголошення ХМВА, показав кнопку «Адміністратору»"
    return False, None



LONG_OFF = re.compile(r"(?i)(друг\w*\s+(добу|день|дні)|(?:вже|уже)\s+(\d+|дв[іае]|три|кілька|декілька|несколько)\s+(доб|дн|сут|дня|днів)|"
                      r"(втор\w*|треть\w*)\s+(сутки|день)|\bсутки\b|\bсуток\b|\bдобу\b|\bдоби\b|весь\s+день|ціл(ий|у)\s+(день|добу|ніч)|"
                      r"цел(ый|ую)\s+(день|ночь)|всю\s+ніч|всю\s+ночь|давно\s+(нема|нет)|з\s+(учора|вчора)|со\s+вчера|"
                      r"(вже|уже)\s+\d{1,2}\s*(год|час))")
LONG_OFF_TXT = ("\n\n⏳ <b>Світла немає довше, ніж за графіком?</b> Найчастіше це аварія на лінії чи в будинку — її лагодять, "
                "коли про неї знають. Повідомте, навіть якщо вже дзвонили сусіди:\n"
                "📞 Аварійна служба Херсонобленерго: <b>(0552) 48-06-20</b>, <b>(0552) 48-06-06</b>\n"
                "⚡ Лінія «Струм» (цілодобово): <b>1549</b>\n"
                "☎️ Гаряча лінія Херсонської ОВА: <b>0 800 101 102</b>\n"
                "Скажіть адресу, з якого часу немає світла і чи є світло в сусідніх будинках.")


def nolight_answer(st, msg, chat, uid, text, nosub=False, on=False, pre=""):
    """«Світла немає», «чому нема світла», «світла немає не за графіком»: record it for the person's підчерга and say
    plainly whether this is the schedule, a ХМВА announcement or something else (an accident)."""
    explicit = list(dict.fromkeys(known_subs(st, uid, text, nosub=True)))[:3]
    use = explicit or list(dict.fromkeys(known_subs(st, uid, text, nosub)))[:SUBS_MAX]  # a підчерга, address, or saved subscription
    if not nosub and not explicit and len(use) > 1:
        ask_report_sub(st, uid, chat, use, off=not on)
        return True
    if not explicit and gone_village(text):              # «Антонівка, Садова 5 немає світла»: never the city's Садова
        gone_village_say(chat, gone_village(text), report="on" if on else "off")
        return True
    if not use:
        if on:                                      # «💡 Світло дали» from the site: only the «no such house» answer is shared
            try:
                import addr
                tried = addr.sentence_candidates(text)
                hits_ = addr.street_only(" ".join(tried[0][0])) if tried and tried[0][1] else []
            except Exception:  # noqa: BLE001
                tried, hits_ = [], []
            if not hits_:
                return False
        if not on:
            pd = st.setdefault("pend", {})              # «світла нема» without an address: the next address is the report
            pd[who(uid)] = int(time.time())
            for k in list(pd)[:-300]:
                pd.pop(k, None)
        try:
            import addr
            tried = addr.sentence_candidates(text)          # an address was written, but it is not in the file
        except Exception:  # noqa: BLE001
            tried = []
        if tried:
            run, house = tried[0]
            try:
                import addr
                hits_ = addr.street_only(" ".join(run))
            except Exception:  # noqa: BLE001
                hits_ = []
            if hits_ and house:                        # the street is in the file, only this house is not («Грушевського 96»)
                g_ = neighbour_guess(hits_, house)
                why_ = (f"📍 Будинку {html_escape(house)} немає у файлі, тож записую для <b>{g_[0]}</b> — {g_[1][0].lower() + g_[1][1:]} у цій підчерзі. "
                        "Якщо у вас інша — натисніть «🔁 Інша підчерга».\n\n") if g_ else ""
                if g_ and not on:                  # the neighbours on both sides agree: record it at once, one tap less
                    return nolight_answer(st, msg, chat, uid, f"{g_[0]} немає світла", pre=why_)
                if g_ and on and add_report(st, uid, g_[0], False):
                    t_, k_ = after_report(g_[0], False, st)
                    api("sendMessage", chat_id=chat, text=why_ + t_, reply_markup={**k_, "inline_keyboard": fix_pick(k_["inline_keyboard"], g_[0], False)})
                    return True
                pf_, ic_ = ("on", "💡") if on else ("off", "🔌")
                kb_ = sub_keyboard(pf_)
                if g_:
                    kb_["inline_keyboard"].insert(0, [{"text": f"{ic_} {'Світло є' if on else 'Немає світла'} — у мене {g_[0]}", "callback_data": f"{pf_}_{g_[0]}"}])
                api("sendMessage", chat_id=chat, text=f"{ic_} Будинку <b>{html_escape(house)}</b> на вулиці <b>{html_escape(addr.pretty(hits_[0]['street']))}</b> немає у файлі Херсонобленерго, "
                    "тож підчергу точно не знаю." + (f"\n👉 {g_[1]} — у підчерзі <b>{g_[0]}</b>, найімовірніше, у вас теж." if g_ else "") +
                    f"\n\nНатисніть свою підчергу — запишу, що {'світло є' if on else 'світла немає'}, і сусіди побачать. Не знаєте її — Херсонобленерго: <b>(0552) 48-06-20</b>.",
                    reply_markup=kb_)
                forward_to_admins(msg, st, ("світло дали" if on else "немає світла") + ": будинку немає у файлі — запитав підчергу")
                return True
            note_miss(st, uid, " ".join(run), text)
            api("sendMessage", chat_id=chat, text=f"🔌 Записати хочу, але не знаходжу вулицю «{html_escape(' '.join(run))} {html_escape(house)}» у файлі Херсонобленерго. "
                                                  "Перевірте написання і надішліть ще раз (наприклад «Перекопська 146») або просто натисніть свою підчергу.\n"
                                                  "Не знаєте підчергу — Херсонобленерго: <b>(0552) 48-06-20</b>.",
                reply_markup=sub_keyboard("off"))
            forward_to_admins(msg, st, "адресу не визначив — не знайшов вулицю у файлі (не знаходить адресу)")
            return True
        api("sendMessage", chat_id=chat, text="🔌 <b>Немає світла?</b> Напишіть <b>вулицю і номер будинку</b>, наприклад «Перекопська 146» — "
                                              "я знайду вашу підчергу, запишу, що світла немає, і скажу, це за графіком чи аварія.\n\n"
                                              "Знаєте свою підчергу — просто натисніть її:" +
                                              (LONG_OFF_TXT.replace("\n\n", "\n\n", 1) if LONG_OFF.search(text or "") else ""),
            reply_markup=sub_keyboard("off"))
        forward_to_admins(msg, st, "запитав підчергу (людина її не вказала і не підписана)")
        return True
    out, off_sched, ended = [], False, ""
    for sb in use:
        add_report(st, uid, sb, True)
        k = sched_now(sb)
        n = count_off(st, sb)
        w = why_dark(sb, st=st)
        late = w[1] if w[0] == "late" else ""
        if k[0] == "ann":
            why = f"ХМВА оголосила відключення з {k[1]} до {k[2]} — світло мають дати орієнтовно о <b>{k[2]}</b>."
        elif k[0] == "sched":
            why = f"Зараз відключення за графіком — до <b>{k[2]}</b>."
        elif late:
            ended = late
            why = (f"Відключення закінчилося о <b>{late}</b>. Світло часто вмикають із затримкою 15–40 хвилин — зачекайте трохи. "
                   "Якщо світла не буде й через годину — телефонуйте в аварійну.")
        elif w[0]:
            why = why_text(w)
            why = why[0].upper() + why[1:]
        elif k[0] == "maybe":
            why = cap(may_off(st, sb, k))
        else:
            off_sched = True
            why = "За графіком зараз <b>має бути світло</b> і ХМВА нічого не оголошувала — схоже на аварійне відключення."
        few = "людини" if 2 <= ACC_MIN <= 4 else "людей"
        out.append(f"🔌 <b>Підчерга {sb}</b>: записали, що немає світла. Дякуємо — це бачать сусіди на сайті й у боті.\n{why}" +
                   (f"\n👥 За останню годину так написали {neigh(n)}." if n > 1 else
                    (f"\n👥 Поки що ви перший. Розкажіть сусідам: коли повідомлять {ACC_MIN} {few}, ми покажемо, що це аварія." if k[0] == "on" and not w[0] else "")))
    out += [x for x in (split_line(st, sb) for sb in use) if x]
    tail = (LONG_OFF_TXT if LONG_OFF.search(text or "") else
            "\n\n📞 Аварійна служба Херсонобленерго: <b>(0552) 48-06-20</b> — повідомте їм, якщо світла немає не за графіком."
            if off_sched else "")
    rows = [[{"text": "💡 Світло вже є", "callback_data": f"on_{use[0]}"}, {"text": "🔁 Інша підчерга", "callback_data": "pick"}],
            [{"text": f"🗓 Графік {use[0]}", "web_app": {"url": f"{SITE}?q={use[0]}"}}]]
    if neighbours_row(use[0]):
        rows.insert(1, neighbours_row(use[0]))
    if pre:                                # a guessed підчерга: «Інша підчерга» takes this report back first
        rows = fix_pick(rows, use[0], True)
    api("sendMessage", chat_id=chat, text=pre + "\n\n".join(out) + tail, reply_markup={"inline_keyboard": rows})
    forward_to_admins(msg, st, "записав «немає світла» в " + ", ".join(use) + (" · ⚠️ не за графіком" if off_sched else f" · відключення закінчилось о {ended}, світла ще немає" if ended else " · за графіком/оголошенням"))
    return True


# ---------- 👥 houses missing from the file: neighbours tell their підчерга ----------
HV_MIN = 3        # different people needed before the bot answers others with it


def fix_pick(rows, sub, off):
    """«🔁 Інша підчерга» under a report the bot guessed by the neighbours: take that report back, then choose."""
    return [[{**b, "callback_data": f"rx_{sub}_{int(off)}"} if b.get("callback_data") == "pick" else b for b in r] for r in rows]


def house_key(hits, num):
    """«бериславське|2Б»: the street as the file writes it (plain names before corners «А/Б»), the house number. Same on the site."""
    names = [re.sub(r"\s*\(.*?\)", "", r["street"]) for r in hits]
    plain = [n for n in names if "/" not in n] or names
    name = max(sorted(set(plain)), key=plain.count) if plain else ""
    k = re.sub(r"[^a-zа-яіїєґ0-9]", "", name.lower())
    return f"{k}|{num.upper()}" if k and num else ""


def house_hint(st, k):
    """The підчерга neighbours agreed on for this house: (sub, people) — at least HV_MIN, and at most a third as many say otherwise."""
    v = (st.get("hv") or {}).get(k) or {}
    if not v:
        return None
    top = max(v, key=lambda x: len(v[x]))
    n, rest = len(v[top]), sum(len(x) for s_, x in v.items() if s_ != top)
    return (top, n) if n >= HV_MIN and rest * 3 <= n else None


def house_vote(st, uid, sub):
    """«✋ У мене 6.2» under the «no such house in the file» answer: one vote per person and house (a new one replaces the old)."""
    p = (st.get("hsp") or {}).get(who_in(uid, "hsp"))
    if not p or time.time() - p.get("t", 0) > 86400:
        return "Напишіть адресу ще раз — і натисніть свою підчергу під відповіддю 🙏"
    k = p["k"]
    h = who_in(uid, k)
    v = st.setdefault("hv", {}).setdefault(k, {})
    for s_ in list(v):
        v[s_] = [x for x in v[s_] if x != h]
        if not v[s_]:
            v.pop(s_)
    v.setdefault(sub, []).append(h)
    v[sub] = v[sub][-20:]
    bump(st, "hv")
    hint = house_hint(st, k)
    if hint and hint[0] == sub:
        return f"🙏 Дякую! Тепер сусідам з вашого будинку бот відповідатиме: підчерга <b>{sub}</b>."
    need = max(1, HV_MIN - len(v[sub]))
    return (f"🙏 Дякую, записав: у вашому будинку підчерга <b>{sub}</b>.\n"
            f"Коли це підтвердять ще {need} {'сусід' if need == 1 else 'сусіди'} з будинку — бот відповідатиме так усім. Розкажіть їм про бота 💛")


def street_lines(hits, limit=8):
    """The file's rows of one street, plainly: «• будинки 4-10Д — підчерга 3.1» (the street name too when the rows differ)."""
    import addr
    clean = lambda r: addr.pretty(re.sub(r"\s*\(.*?\)", "", r["street"]).strip())  # noqa: E731
    one = len({clean(r) for r in hits}) == 1
    out = []
    for r in hits:
        dist = r["d"] or ""
        place = f" ({dist})" if dist and not re.fullmatch(r"(м\.?\s*)?херсон", dist, re.I) else ""
        hs = r["houses"] if len(r["houses"]) <= 45 else r["houses"][:43].rsplit(",", 1)[0] + ", …"
        ln = ("" if one else f"{clean(r)} · ") + f"будинки {hs}{place} — підчерга <b>{r['sub']}</b>"
        if ln not in out:
            out.append(ln)
    more = len(out) > limit
    return (clean(hits[0]) if one else ""), ["• " + x for x in out[:limit]] + (["…"] if more else [])


def gone_village(text):
    """The village named in the text when the schedule file does not have it («Антонівка»), else «»."""
    try:
        import addr
        return addr.gone_village(text)
    except Exception as e:  # noqa: BLE001
        print("bot: gone village failed", e)
        return ""


def gone_village_say(chat, name, report=False):
    """A village that the file does not have: say it plainly instead of a city street with the same name."""
    t = (f"📍 Населеного пункту <b>{html_escape(name)}</b> немає в нинішньому графіку Херсонобленерго, тому підчергу для нього не скажу. "
         "Вулиця з такою ж назвою в Херсоні — це інша адреса.\n\n"
         "Дізнатися підчергу: Херсонобленерго <b>(0552) 48-06-20</b>. ")
    api("sendMessage", chat_id=chat, text=t + ("Знаєте її — натисніть, і я запишу для сусідів." if report else "Знаєте її — напишіть, наприклад, «2.3»."),
        **({"reply_markup": sub_keyboard(report)} if report else {}))


def similar_answer(chat, text, site_q):
    """The street is not certain: buttons with the look-alike streets of the file. A tap is the same as typing that address («as:»)."""
    try:
        import addr
        street, num = addr.parse(text)
        names = [n for n in addr.similar(street, num) if len(f"as:{n} {num}".encode()) <= 64]      # Telegram's limit for a button
    except Exception as e:  # noqa: BLE001
        print("bot: similar streets failed", e)
        return False
    if not names:
        return False
    rows = [[{"text": f"📍 {n} {num}".strip(), "callback_data": f"as:{n} {num}".strip()}] for n in names]
    rows.append([{"text": "🔎 Немає моєї — шукати на сайті", "web_app": {"url": site_q}}])
    api("sendMessage", chat_id=chat, text=f"📍 Вулиці «<b>{html_escape(street.strip()[:50])}</b>» точно не знайшов. <b>Можливо, це одна з цих?</b> Натисніть свою.\n\n"
                                          "Немає вашої — підчергу скаже Херсонобленерго: <b>(0552) 48-06-20</b>.", reply_markup={"inline_keyboard": rows})
    return True


def street_answer(chat, text):
    """Only a street, no house number («Вишнева»): say where it is in the file (which houses — which підчерга) and ask for the number."""
    try:
        import addr
        gv_ = gone_village(text) if len(text) <= 40 and len(text.split()) <= 4 and "?" not in text else ""
        if gv_:
            gone_village_say(chat, gv_)
            return True
        hits = addr.street_only(text) or addr.street_only(addr.apply_learned(text))
        name, lines = street_lines(hits) if hits else ("", [])
    except Exception as e:  # noqa: BLE001
        print("bot: street lookup failed", e)
        return False
    if not hits:                          # «Винева»: two streets equally near — ask which one
        try:
            return addr.real_name(addr.parse(text)[0]) == ("", False) and similar_answer(chat, text, SITE + "?q=" + urllib.parse.quote(text.strip()))
        except Exception as e:  # noqa: BLE001
            print("bot: similar streets failed", e)
            return False
    nm = name or text.strip()
    head = (f"📍 <b>{html_escape(nm)}</b> — напишіть ще <b>номер будинку</b>, наприклад «{html_escape(nm)} 5», і я скажу вашу підчергу точно.")
    body = "\n\nЗа файлом Херсонобленерго:\n" + "\n".join(lines)
    subs_ = list(dict.fromkeys(r["sub"] for r in hits))
    rows = [[{"text": f"🗓 {x}", "callback_data": f"g_{x}"} for x in subs_[:4]]] if len(subs_) <= 4 else []
    rows.append([{"text": f"🗓 {nm[:30]} — на сайті", "web_app": {"url": SITE + "?q=" + urllib.parse.quote(nm)}}])
    api("sendMessage", chat_id=chat, text=head + body, reply_markup={"inline_keyboard": rows})
    return True


NOADDR = re.compile(r"нема\w*\s+(?:такої|цієї|моєї|нашої)\s+(?:адрес|вулиц)|не\s+(?:можу\s+)?(?:знайти|знаходить|знаходить|находит|найти|знайшл\w*)\s+(?:свою\s+|мою\s+|нашу\s+)?(?:адрес|вулиц)"
                    r"|нет\s+(?:такой|моей|нашей)\s+(?:улиц|адрес)|(?:адрес\w*|вулиц\w*)\s+(?:не\s+знаход|не\s+шука|немає|нема)", re.I)


def village_answer(st, msg, chat, text):
    """«Степанівка», «Селянська Степанівка»: a village with no house (or a street the file does not have there) —
    show the village's підчерги with their streets, so the person finds the street under its new name."""
    try:
        import addr
        v = addr.village(text)
        f = addr.find(text) if v else None
        if not v or f and (f.get("num") or f.get("street") != v[0]):   # a full address is answered as usual; «Зеленівка» (усе село) here
            return False
    except Exception as e:  # noqa: BLE001
        print("bot: village lookup failed", e)
        return False
    d, rest, vr = v
    whole = [r for r in vr if "(усе село)" in r["street"]]
    if (whole or not rest) and len({r["sub"] for r in vr}) == 1:   # the whole village is one підчерга: say it, no house needed
        sub = vr[0]["sub"]
        kb = status_kb(sub)
        what = "усе село в підчерзі" if whole else "усі вулиці села у файлі Херсонобленерго — підчерга"
        api("sendMessage", chat_id=chat, text=status_folded(sub, line=f"🏡 <b>с. {html_escape(d)}</b> — {what} <b>{sub}</b>"), reply_markup=kb)
        forward_to_admins(msg, st, f"відповів: с. {d} (усе село) — {sub}")
        return True
    street, num = addr.parse(rest) if rest else ("", "")
    words = [w for w in addr.ns_of(street).split(" ") if len(w) > 1]
    hits = [r for r in vr if words and all(any(t.startswith(w) for t in r["tk"]) for w in words)]
    site = {"text": f"🗓 {d} — на сайті", "web_app": {"url": SITE + "?q=" + urllib.parse.quote(d)}}
    if hits and len({r["sub"] for r in hits}) == 1:
        sub = hits[0]["sub"]
        kb = status_kb(sub)
        kb["inline_keyboard"][-1] = [site]
        api("sendMessage", chat_id=chat, text=status_folded(sub, line=f"📍 <b>{html_escape(hits[0]['street'])}, с. {html_escape(d)}</b> — підчерга <b>{sub}</b>"),
            reply_markup=kb)
        forward_to_admins(msg, st, f"відповів: {hits[0]['street']} (с. {d}) — {sub}")
        return True
    by = {}
    for r in vr:
        nm = re.sub(r"\s*\(усе село\)", "", r["street"]).strip()
        if nm and nm not in by.setdefault(r["sub"], []):
            by[r["sub"]].append(nm)
    if hits:
        head = (f"📍 <b>{html_escape(hits[0]['street'])}, с. {html_escape(d)}</b> є у кількох підчергах — напишіть ще <b>номер будинку</b>, "
                f"наприклад «{html_escape(d)}, {html_escape(hits[0]['street'])} 5».\n\n")
    elif rest:
        head = (f"🏡 У с. <b>{html_escape(d)}</b> вулиці «<b>{html_escape(rest)}</b>» у файлі Херсонобленерго немає — "
                "можливо, її перейменували, і у файлі вона під новою назвою.\n\n")
    else:
        head = f"🏡 <b>с. {html_escape(d)}</b>\n\n"
    body = "Підчерги села за файлом:\n" + "\n".join(
        f"• <b>{sb}</b>: " + html_escape(", ".join(sorted(ns, key=str.lower)[:60])) + (" …" if len(ns) > 60 else "") for sb, ns in sorted(by.items()))
    tail = ("\n\nЗнайдіть свою вулицю й натисніть свою підчергу — покажу графік. Не знаходите — зателефонуйте в "
            "Херсонобленерго: <b>(0552) 48-06-20</b>, вам скажуть підчергу.")
    rows = [[{"text": f"🗓 {sb}", "callback_data": f"g_{sb}"} for sb in sorted(by)][:4], [site]]
    api("sendMessage", chat_id=chat, text=head + body + tail, reply_markup={"inline_keyboard": rows})
    forward_to_admins(msg, st, f"показав підчерги й вулиці с. {d}" + (f" (вулиці «{rest}» у файлі немає)" if rest and not hits else ""))
    return True


def noaddr_answer(st, msg, chat, text):
    """«Там нема такої адреси», «не можу знайти свою вулицю»: how to write the address so it is found, and what if it is not there."""
    if not NOADDR.search(text or ""):
        return False
    api("sendMessage", chat_id=chat, text=(
        "😕 <b>Не знаходить адресу?</b> Напишіть її сюди так:\n"
        "• у місті — <b>вулиця і номер</b>: «Ушакова 75»\n"
        "• у селі — <b>село, вулиця і номер</b>: «Степанівка, Шкільна 5»\n\n"
        "Можна стару назву вулиці — я знайду й нову. Якщо вулиці немає у файлі Херсонобленерго (буває, що її перейменували або не вписали), "
        "підчергу скажуть за телефоном <b>(0552) 48-06-20</b> — напишіть її сюди цифрами, наприклад <b>1.3</b>."))
    forward_to_admins(msg, st, "людина не знаходить адресу — пояснив, як написати")
    return True


# houses of the December files (10, 14, 15.12) that the file of 21.12 does not have: they stood in another підчерга than the houses next
# to them, so the neighbours' підчерга must not be offered. The same list is in index.html (WAS_APART), test_houses.py compares the two
WAS_APART = json.loads("""{"сторчеусаруслана":[[45,45],[51,51]],
    "бойка":[[186,187]],
    "говардаджона":[[217,217],[219,219],[221,221],[225,232]],
    "достоєвського":[[45,45],[47,84]],
    "космічна":[[1,25],[28,28],[34,34],[45,45]],
    "огарьова":[[39,39],[41,65]],
    "оленипчілки":[[41,63]],
    "польова1":[[168,168],[170,189]],
    "ракетна":[[1,35]],
    "фонвізіна":[[51,72]],
    "чубинськогопавла":[[42,64]]}""")


def was_apart(hits, num):
    """True for a house that the file dropped and that was never in one підчерга with its neighbours («Кольцова 51»)."""
    k, _, n = house_key(hits, str(num or "")).partition("|")
    m = re.match(r"\d+", n)
    return bool(m) and any(a <= int(m.group(0)) <= b for a, b in WAS_APART.get(k, ()))


def neighbour_guess(hits, num):
    """The file skips some houses («48-50, 54-62» — no 51…): the neighbours on the same side of the street (±2, ±4, ±6),
    both in one підчерга (or one at ±2 when the other side has none) → (підчерга, «Сусідні будинки № 49 і № 55»). Like the site."""
    import addr
    m = re.match(r"\d+", str(num or ""))
    if not m or was_apart(hits, num):
        return None
    n = int(m.group(0))

    def at(n2):
        if n2 < 1:
            return None
        sc = [(r, addr.house_score(r["houses"], n2, "")) for r in hits]
        ex = [r for r, v in sc if v == 3]
        rr = ex or [r for r, v in sc if v == 1]
        return rr or None

    def side(d):
        for k in (2, 4, 6):
            r = at(n + d * k)
            if r:
                return n + d * k, {x["sub"] for x in r}, r[0]["street"]
        return None
    lo, hi = side(-1), side(1)
    if lo and hi and len(lo[1]) == 1 and lo[1] == hi[1]:
        return next(iter(lo[1])), f"Сусідні будинки № {lo[0]} і № {hi[0]}", addr.pretty(lo[2])
    o = lo or hi
    if o and not (lo and hi) and len(o[1]) == 1 and abs(o[0] - n) == 2:
        return next(iter(o[1])), f"Сусідній будинок № {o[0]}", addr.pretty(o[2])
    return None


def addr_answer(chat, text, st=None):
    """A person wrote an address («Ушакова 75»): answer with the підчерга and today's schedule, the same as the site.
    If the file is not certain (two підчерги, an unknown spelling) — a button that opens the site with this address."""
    if NOLIGHT.search(text) or (ONLIGHT.search(text) and not NOT_ON.search(text)):
        return False                                      # «Кулика 114 немає світла» is a report, not a question about the schedule
    try:
        import addr
        if not addr.looks_like_address(text):
            t2 = addr.ask_strip(text)                     # «Лавреньова 22 яка група?» — the address inside the question
            if t2 == text.strip() or not addr.looks_like_address(t2):
                return False
            text = t2
        gv_ = gone_village(text)
        if gv_:
            gone_village_say(chat, gv_)
            return "nf"
        if not addr.find(text):
            text = addr.apply_learned(text)          # «вищнева 4» → «Вишнева 4» (learned.json)
        r = addr.find_any(text, sentence=True)
    except Exception as e:  # noqa: BLE001
        print("bot: address lookup failed", e)
        return False
    site_q = SITE + "?q=" + urllib.parse.quote(text.strip())
    if r:
        sub = r["sub"]
        if r.get("street"):
            FOUND[addr.parse(text)[0]] = r["street"]  # how people write streets: kept for all time, checked against every new file
        kb = status_kb(sub)
        kb["inline_keyboard"][-1] = [{"text": "🗓 Відкрити на сайті", "web_app": {"url": site_q}}]
        fx = r.get("fix")
        note = (f"ℹ️ У файлі Херсонобленерго цей будинок записаний у {fx['file']}, але {html_escape(fx.get('why', ''))}.\n\n" if fx else "")
        also = r.get("also")
        if also and not fx:                       # the file lists this house in another підчерга too (by a range of numbers)
            note += (f"⚠️ <b>Увага:</b> цей будинок може бути ще й у підчерзі <b>{', '.join(also)}</b> — у файлі Херсонобленерго тут неточно. "
                     "Якщо графік не збігається з вашим — подзвоніть: <b>(0552) 48-06-20</b>.\n\n")
        shown = html_escape(text.strip())
        if r.get("inside"):                         # the address was found inside a sentence: show just the address
            shown = html_escape(f"{r['street']} {r['num']}")
        if r.get("fuzzy"):                          # a typo or a case ending: show how the street was understood
            shown = html_escape(f"{r['street']} {r['num']}")
            typed = re.sub(r"^(?:на|по|біля|коло|за|при)\s+(?:вулиці\s+|вулицю\s+)?", "", r["fuzzy"], flags=re.I)
            if re.sub(r"\W", "", typed.lower()) != re.sub(r"\W", "", r["street"].lower()):
                note = f"ℹ️ Читаю «{html_escape(typed)}» як «{html_escape(r['street'])}». Якщо це не ваша вулиця — напишіть її ще раз.\n\n" + note
        head, details = status_parts(sub)
        kb["inline_keyboard"].append([{"text": "❤️ Подякувати", "callback_data": "don:addr"}])
        if ab_line() and not head.startswith("⚡"):
            note = ab_line() + "\n\n" + note
        api("sendMessage", chat_id=chat, text=f"{head}\n\n📍 <b>{shown}</b> — підчерга <b>{sub}</b>\n\n" + note +
            f"<blockquote expandable>{details}</blockquote>", reply_markup=feedback.add("addr", kb))
    else:
        try:
            opts = addr.options(text)
        except Exception:  # noqa: BLE001
            opts = []
        subs_ = list(dict.fromkeys(o[2] for o in opts))
        if len(subs_) == 1:                   # one підчерга after all (a typo, an initial): answer as found
            r = {"sub": subs_[0], "street": addr.pretty(opts[0][0]), "num": addr.parse(text)[1], "fuzzy": addr.parse(text)[0]}
            head, details = status_parts(r["sub"])
            kb = status_kb(r["sub"])
            kb["inline_keyboard"][-1] = [{"text": "🗓 Відкрити на сайті", "web_app": {"url": site_q}}]
            api("sendMessage", chat_id=chat, text=f"{head}\n\n📍 <b>{html_escape(r['street'] + ' ' + r['num'])}</b> — підчерга <b>{r['sub']}</b>\n\n"
                                                  f"ℹ️ Читаю «{html_escape(r['fuzzy'])}» як «{html_escape(r['street'])}». Якщо це не ваша вулиця — напишіть її ще раз.\n\n"
                                                  f"<blockquote expandable>{details}</blockquote>", reply_markup=feedback.add("addr", kb))
            return r
        if opts:                              # the file writes this house in several підчерги: show them, the person picks by the hours
            rows_ = "\n".join(f"• {html_escape(addr.pretty(st_))}{(' · ' + html_escape(d)) if d else ''} — підчерга <b>{sb}</b>" for st_, d, sb in opts)
            api("sendMessage", chat_id=chat,
                text=f"📍 <b>{html_escape(text.strip()[:60])}</b> у файлі Херсонобленерго записано в кількох місцях:\n{rows_}\n\n"
                     "Ваша — та, чиї години збігаються з тим, коли у вас вимикають світло. Натисніть, щоб побачити графік:",
                reply_markup={"inline_keyboard": [[{"text": f"🗓 {x}", "callback_data": f"g_{x}"} for x in subs_[:4]],
                                                  [{"text": "🔎 Відкрити на сайті", "web_app": {"url": site_q}}]]})
            return "two"                          # 02.01: an answer, not «адреса не визначена» («200 років Херсона 7»: 1.1 and 4.1)
        try:                                  # the street is there, the house number is not: show which houses are where
            st_, num_ = addr.parse(text)
            hits = addr.street_only(st_) if num_ else []
        except Exception:  # noqa: BLE001
            hits = []
        k = house_key(hits, num_) if hits else ""
        hint = house_hint(st, k) if (k and st is not None) else None
        if hint:                              # neighbours from this very house told their підчерга
            sub, n = hint
            head, details = status_parts(sub)
            kb = status_kb(sub)
            kb["inline_keyboard"][-1] = [{"text": "🗓 Відкрити на сайті", "web_app": {"url": site_q}}]
            st.setdefault("hsp", {})[who_in(chat, "hsp")] = {"k": k, "t": int(time.time())}
            kb["inline_keyboard"].insert(-1, [{"text": "✋ У мене інша підчерга", "callback_data": "hvx"}])
            api("sendMessage", chat_id=chat, text=f"{head}\n\n📍 <b>{html_escape(text.strip()[:60])}</b> — підчерга <b>{sub}</b>\n\n"
                                                  f"👥 Цього будинку немає у файлі Херсонобленерго — підчергу підказали сусіди з нього.\n\n"
                                                  f"<blockquote expandable>{details}</blockquote>", reply_markup=kb)
            return {"sub": sub, "street": text.strip(), "num": num_}
        if hits:
            name, lines = street_lines(hits)
            subs_ = list(dict.fromkeys(r["sub"] for r in hits))
            guess = neighbour_guess(hits, num_)
            rows = [[{"text": f"🗓 {x}", "callback_data": f"g_{x}"} for x in subs_[:4]]] if len(subs_) <= 4 else []
            if guess:                         # like the site: the neighbours on the same side of the street are in one підчерга
                rows.insert(0, [{"text": f"🗓 Показати графік {guess[0]}", "callback_data": f"g_{guess[0]}"}])
            if k and st is not None:          # who knows their підчерга helps the next neighbour
                hsp = st.setdefault("hsp", {})
                hsp[who_in(chat, "hsp")] = {"k": k, "t": int(time.time())}
                for h_ in [h_ for h_, v_ in hsp.items() if time.time() - v_.get("t", 0) > 86400]:
                    hsp.pop(h_, None)
                hb_ = [{"text": f"✋ У мене {x}", "callback_data": f"hv_{x}"} for x in subs_[:4]]
                rows = rows[:1] if guess else []          # two in a row, so «✋ У мене 1.3» is readable on a phone
                rows += [hb_[i:i + 2] for i in range(0, len(hb_), 2)]
            rows.append([{"text": "🔎 Відкрити на сайті", "web_app": {"url": site_q}}])
            api("sendMessage", chat_id=chat,
                text=(((f"📍 Будинку <b>{html_escape(num_)}</b> на вулиці <b>{html_escape(addr.pretty(hits[0]["street"]) if hits[0].get("street") else guess[2])}</b> немає у файлі Херсонобленерго.\n\n"
                       f"👉 {guess[1]} — у підчерзі <b>{guess[0]}</b>. <b>Найімовірніше, у вас теж {guess[0]}.</b>\n"
                       "Точно скаже Херсонобленерго: <b>(0552) 48-06-20</b>.\n\n"
                       "<blockquote expandable>Усі будинки цієї вулиці у файлі:\n" + "\n".join(lines) + "</blockquote>") if guess else
                      (f"📍 Вулицю <b>{html_escape(name or st_)}</b> знайшов, але будинку <b>{html_escape(num_)}</b> у файлі Херсонобленерго немає.\n\n"
                       "На цій вулиці записані:\n" + "\n".join(lines) +
                       ("\n\nУ попередньому графіку ваш будинок був, але в іншій підчерзі, ніж сусідні. Тому вгадувати не буду. " if was_apart(hits, num_) else
                        "\n\nЯкщо ваш будинок поруч із якимось із них — найімовірніше, у вас та сама підчерга. ") +
                       "Точно скаже Херсонобленерго: <b>(0552) 48-06-20</b>.")) +
                      ("\n\n✋ <b>Знаєте свою підчергу?</b> Натисніть «У мене …» — так бот підкаже сусідам з вашого будинку." if k and st is not None else "")),
                reply_markup={"inline_keyboard": rows})
            return "nf"
        try:
            import addr as _a
            gone = _a.gone_name(st_ or "") or (_a.alias_name(st_ or "") and not _a.street_only(st_ or "") and (st_ or "").strip())
        except Exception:  # noqa: BLE001
            gone = False
        if not hits and street_answer(chat, text):   # «200-річчя Херсона», «28-ї армії»: the number is part of the name, no house
            return "nf"
        if gone:                              # a renamed street that the file does not have under either name — say it plainly
            api("sendMessage", chat_id=chat, text=f"📍 Вулиці <b>{html_escape(gone)}</b> немає в нинішньому графіку Херсонобленерго "
                                                  "(ні під новою, ні під старою назвою), тому підчергу для неї не скажу.\n\n"
                                                  "Дізнатися підчергу: Херсонобленерго <b>(0552) 48-06-20</b>. Знаєте її — напишіть, наприклад, «2.3».")
            return "nf"
        if similar_answer(chat, text, site_q):
            return "nf"
        api("sendMessage", chat_id=chat, text="📍 Не знайшов цю адресу точно. Перевірте назву вулиці (можна стару назву) і номер будинку — "
                                              "або відкрийте сайт: там пошук підкаже схожі вулиці.\n\n"
                                              "Підчергу також скаже Херсонобленерго: <b>(0552) 48-06-20</b>.",
            reply_markup={"inline_keyboard": [[{"text": f"🗓 {text.strip()[:40]} — на сайті", "web_app": {"url": site_q}}]]})
        return "nf"                           # an address, but not found for certain: the owner sees what people write
    return r                                  # the found address (truthy): handle_private learns from a corrected spelling


NF_A, NF_B = "абвгґдеєжзиіїйклмнопрстуфхцчшщьюя", "abcdefghijklmnopqrstuvwxyzABCDEFG"


def nf_decode(code):
    """The site codes the typed address into the start link (Telegram allows only Latin letters there)."""
    out = "".join(NF_A[NF_B.index(c)] if c in NF_B else " " if c == "_" else "/" if c == "-" else c for c in code)
    out = re.sub(r"\s+", " ", out).strip()
    return out[:1].upper() + out[1:]


def html_escape(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


CLOCK = re.compile(r"(?<!\w)(?:\d{1,2}\s*[:.]\s*\d{2}(?!\d)|\d+\s*(?:год\w*|час(?:а|ов|и|у)?|хв\w*|мин\w*|доб\w*|дн\w*|сут\w*|числ\w*)(?!\w)|"
                   r"(?:з|с|о|об|до|від|от|після|после|в|у|к)\s+\d{1,2}(?:\s*[-–]?\s*(?:ти|ї|ой|й|и|я))?(?=\W*$|\s+(?:до|и|і|та)\s))", re.I)


def no_house(text):
    """Every number in the message is a time («У нас по графику с 18 до 21», «зі вчора з 17:50»): there is no address in it."""
    return bool(re.search(r"\d", text or "")) and bool(CLOCK.search(text)) and not re.search(r"\d", CLOCK.sub(" ", text))


def handle_private(st, msg):
    chat = msg["chat"]["id"]
    if msg.get("reply_to_message") and (msg.get("from") or {}).get("id") in admins() and owner_reply(st, msg):
        return
    if (msg.get("from") or {}).get("id") in admins() and (phonefix.private(st, msg) or sitectl.private(st, msg)):      # /telefon waits for the new number, «Оголошення на сайті» for its text
        return
    if (msg.get("text") or "") and short_sub(msg["text"]) != msg["text"].strip():
        msg = dict(msg, text=short_sub(msg["text"]))
    if letters.private(st, msg):      # «Адміністратору»: before the forms, its text may be about anything
        return
    if ads.private(st, msg) or notices.private(st, msg) or columns.private(st, msg) or masters.private(st, msg):      # «Оголошення», «Людина міста», «Майстри»
        return
    text = (msg.get("text") or (msg.get("caption") if (msg.get("from") or {}).get("id") not in admins() else "") or "").strip()
    text = MENU_CMD.get(text, text)
    if UNSUB_RE.fullmatch(text):                   # «відписатися», «стоп»: the panel where everything is switched off
        if ((st.get("sb") or {}).get(who((msg.get("from") or {}).get("id"))) or {}).get("s"):
            text = "/nalashtuvannia"
        else:
            api("sendMessage", chat_id=chat, text="🔕 Сповіщення про світло у вас вимкнені: сам я вам про нього не пишу.", reply_markup={"inline_keyboard": [
                [{"text": "🏙️ Повідомлення про місто", "callback_data": "ci_n_top"}]]})
            return
    if not text.startswith("/") and drop_answer(st, chat, (msg.get("from") or {}).get("id"), text):
        return
    if re.search(r"[A-Za-z]{4}", text) and not text.startswith("/"):
        try:                                       # «Perekopska 146», «Gthtrjgcmrf 146» — the same as «Перекопська 146»
            import addr
            text = addr.from_keys(text)
        except Exception as e:  # noqa: BLE001
            print("bot: latin address failed", e)
    h0 = who((msg.get("from") or {}).get("id"))
    if (st.get("pend") or {}).get(h0) and text and (text.startswith("/") and not text.startswith("/nemae")
                                                   or re.search(r"\?|світло\s+(?:є|дали|вже)|дякую|завтра|графік", text, re.I)):
        st["pend"].pop(h0, None)                    # they moved on to something else: a «1.3» later is not an outage report
    sub_line, ps = "", (st.get("psub") or {}).get(h0)
    if ps and text:                                # the bot asked for the address to switch the notifications on: this is it
        x_ = re.fullmatch(r"\s*(?:підчерга\s*)?(\d)\s*[.,]\s*(\d)[\s.!?]*", text, re.I)
        if text.startswith("/") or time.time() - ps > 900:
            st["psub"].pop(h0, None)
        elif x_ and f"{x_.group(1)}.{x_.group(2)}" in subs():
            st["psub"].pop(h0, None)
            text = f"/pidpys {x_.group(1)}.{x_.group(2)}"
        elif not NOLIGHT.search(text) and not no_house(text):
            r_ = addr_in(text)
            if r_ and r_.get("sub") in subs():
                st["psub"].pop(h0, None)
                sub_line = f"📍 {html_escape(text[:60])} — підчерга <b>{r_['sub']}</b>\n\n"
                text = f"/pidpys {r_['sub']}"
    nl = re.match(r"/start\s+(nl|lb)_([A-Za-z0-9_-]{0,60})$", text or "")
    if nl:                                  # the site, an address it did not find: «🔌 Немає світла» / «💡 Світло дали» with that address
        addr_t, uid_ = nf_decode(nl.group(2)), (msg.get("from") or {}).get("id")
        if not addr_t:                      # «Інша підчерга?» on the site: just the choice
            on_ = nl.group(1) == "lb"
            api("sendMessage", chat_id=chat, text="💡 <b>Світло дали?</b> Натисніть свою підчергу:" if on_ else "🔌 <b>Немає світла?</b> Натисніть свою підчергу:",
                reply_markup=sub_keyboard("on" if on_ else "off"))
            return
        if nl.group(1) == "nl":
            nolight_answer(st, {**msg, "text": addr_t}, chat, uid_, f"{addr_t} немає світла".strip(), nosub=bool(addr_t))
            return
        use_ = list(dict.fromkeys(known_subs(st, uid_, addr_t, nosub=bool(addr_t))))[:1]
        if use_ and add_report(st, uid_, use_[0], False):
            t_, kb_ = after_report(use_[0], False, st)
            api("sendMessage", chat_id=chat, text=t_, reply_markup=kb_)
            return
        if addr_t and nolight_answer(st, {**msg, "text": addr_t}, chat, uid_, addr_t, nosub=True, on=True):
            return
        api("sendMessage", chat_id=chat, text="💡 <b>Світло дали?</b> Натисніть свою підчергу — сусіди побачать." +
            (f"\n\nАдресу «{html_escape(addr_t)}» я не знайшов у файлі Херсонобленерго. Свою підчергу можна дізнатися за телефоном <b>(0552) 48-06-20</b>." if addr_t else ""),
            reply_markup=sub_keyboard("on"))
        return
    ad = re.match(r"/start\s+ad_([A-Za-z0-9_-]{1,60})$", text or "")
    if ad:                                  # the site: «✋ Назвати свою підчергу» for a house the file does not have — as if the address was typed here
        text = nf_decode(ad.group(1))
        msg = {**msg, "text": text}
    mq = re.fullmatch(r"\s*(?:під)?(?:черга|чергу|черги|очередь|очереди|подочередь)\s*№?\s*([1-9])\s*", text or "", re.I)
    if mq and any(x.split(".")[0] == mq.group(1) for x in subs()):   # «черга 2»: which of its підчерги
        ss = [x for x in subs() if x.split(".")[0] == mq.group(1)]
        api("sendMessage", chat_id=chat, text=f"🗓 <b>Черга {mq.group(1)}</b> має підчерги: <b>{', '.join(ss)}</b>. Яка ваша? Натисніть:",
            reply_markup={"inline_keyboard": [[{"text": f"🗓 {x}", "callback_data": f"g_{x}"} for x in ss[:4]]]})
        return
    sq = re.fullmatch(r"\s*(?:під\s*черга|підчерга|черга|чергу|черги|очередь|очереди|подочередь)\s*№?\s*([1-6])(?:\s*[.,:_]\s*|\s+)([1-3])\s*", text or "", re.I)
    if sq and f"{sq.group(1)}.{sq.group(2)}" in subs():
        sub = f"{sq.group(1)}.{sq.group(2)}"
        api("sendMessage", chat_id=chat, text=status_folded(sub), reply_markup=status_kb(sub))
        bump(st, "ans")
        return
    plain = re.fullmatch(r"\s*(?:підчерга\s*)?(\d)\s*[.,]\s*(\d)[\s.!?]*", text, re.I)
    if plain:
        pend = (st.get("pend") or {}).get(who((msg.get("from") or {}).get("id")))
        if isinstance(pend, (int, float)) and time.time() - pend < 15 * 60:
            text = f"/start off_{plain.group(1)}_{plain.group(2)}"      # the bot asked «which підчерга has no light?» — this is the answer
        elif f"{plain.group(1)}.{plain.group(2)}" in subs():
            # just «5.2»: most often the person wants the schedule — show it; the report is one tap away (a false «no light» would
            # mislead the neighbours and the «Графік і насправді» numbers)
            sub = f"{plain.group(1)}.{plain.group(2)}"
            kb = {"inline_keyboard": [[{"text": "🔌 У мене зараз немає світла", "callback_data": f"off_{sub}"},
                                       {"text": "💡 Світло є", "callback_data": f"on_{sub}"}],
                                      [{"text": "🔔 Сповіщати мене", "callback_data": f"sub_{sub}"}],
                                      [{"text": "🖼 Картинка — переслати у Viber", "callback_data": f"pic_{sub}"}],
                                      [{"text": f"🗓 Графік {sub} на сайті", "web_app": {"url": f"{SITE}?q={sub}"}}]]}
            api("sendMessage", chat_id=chat, text=status_folded(sub), reply_markup=kb)
            bump(st, "ans")
            return
    m = re.match(r"/start\s+(off|on)_(\d)(?:_(\d))?$", text)
    if m:
        sub = m.group(2) + (f".{m.group(3)}" if m.group(3) else "")
        if sub not in subs():
            api("sendMessage", chat_id=chat, text="Не знайшли таку підчергу. Оберіть свою:", reply_markup=sub_keyboard("off"))
            return
        if not add_report(st, msg["from"]["id"], sub, m.group(1) == "off"):
            api("sendMessage", chat_id=chat, text="Ви вже повідомили кілька разів за останню годину — дякуємо, цього досить 🙏")
            return
        t, kb = after_report(sub, m.group(1) == "off", st)
        api("sendMessage", chat_id=chat, text=t, reply_markup=kb)
        return
    uid = (msg.get("from") or {}).get("id")
    seen_person(st, uid)
    fwd = bool(msg.get("forward_origin") or msg.get("forward_from") or msg.get("forward_from_chat"))
    media = any(k in msg for k in ("voice", "audio", "video_note", "video", "photo", "sticker", "animation", "document"))
    if uid not in admins() and ((media and not text) or fwd):
        # voice messages, audio, files and forwards from others are not passed to the owner (spam, other people's recordings —
        # nobody should be able to fill the owner's chat with them); the person gets a plain answer what the bot reads
        bump(st, "media")
        api("sendMessage", chat_id=chat, text="🎤 Я читаю тільки <b>текст, який ви написали самі</b> — голосові, аудіо, файли й переслані повідомлення не приймаю.\n\n"
                                              "📍 Напишіть <b>адресу</b> словами, наприклад «Перекопська 146» — я скажу підчергу й графік.\n"
                                              "🔌 Немає світла — натисніть кнопку внизу.", reply_markup=MENU)
        return
    if text.startswith("/id"):
        api("sendMessage", chat_id=chat, text=f"🆔 Ваш Telegram ID: <code>{uid}</code>")
        return
    nf = re.match(r"/start\s+nf_([A-Za-z0-9_-]{0,60})$", text)     # the site: «Повідомити, що не знайшло»
    if nf:
        q = nf_decode(nf.group(1))
        key = f"{datetime.date.today()}|{q.lower()}"
        seen = st.setdefault("nf", [])
        if q and key not in seen:
            seen.append(key)
            del seen[:-200]
            for a in admins():
                try:
                    r = api("sendMessage", chat_id=a, text=f"🔎 <b>На сайті не знайшло адресу</b>: {html.escape(q)}\n\n"
                                                           "Людина натиснула «Повідомити». Перевірте, чи є вулиця у файлі Херсонобленерго.\n\n"
                                                           "↩️ <i>Щоб відповісти людині — натисніть «Відповісти» на цьому повідомленні й напишіть текст.</i>")
                    fw_add(st, a, r, chat)               # the owner's Reply reaches the person, as with forwarded messages
                except Exception:  # noqa: BLE001
                    pass
        api("sendMessage", chat_id=chat, text=(f"🙏 Дякуємо! Ми отримали адресу «<b>{html.escape(q)}</b>» і перевіримо її.\n\n" if q else "🙏 Дякуємо!\n\n") +
            "Поки що свою підчергу можна дізнатися в Херсонобленерго: 📞 <b>(0552) 48-06-20</b>.\n\n"
            "Якщо вам там назвуть підчергу — напишіть її сюди цифрами (наприклад <b>2.1</b>), і бот покаже ваш графік та надішле сповіщення.")
        return
    cp = re.match(r"/start\s+misto(?:_(ut|tr|jobs|tel|top))?$", text)     # links to «Місто» from the site or the channel
    if cp:
        citymenu.show(st, uid, chat, cp.group(1) or "home")
        return
    hm = re.match(r"/(?:start\s+help(?:_([\w-]{2,20}))?|kudy)\s*$", text)
    if hm or re.fullmatch(r"\W*(?:(?:куди|куда|кому)\s+(?:звернутися|звертатися|звернутись|звертатись|обратиться|обращаться|дзвонити|звонить|подзвонити|позвонить)|гаряча\s+лінія|горячая\s+линия)\W*", text, re.I):
        helpme.show(st, chat, hm and hm.group(1))
        return
    if re.match(r"/start\s+likar$", text):
        helpme.show(st, chat, "health")
        return
    if re.match(r"/start\s+pidpys$", text):
        text = "/pidpys"
    bl = re.match(r"/start\s+bk_(\d)_(\d)$", text)     # the site: «💡 Написати мені, коли дадуть світло»
    if bl and f"{bl.group(1)}.{bl.group(2)}" in subs():
        api("sendMessage", chat_id=chat, text=back_ask(st, uid, chat, f"{bl.group(1)}.{bl.group(2)}"))
        return
    dl = re.match(r"/start\s+(sub|g)_(\d)_(\d)$", text)     # links from the site: subscribe / my schedule
    if dl:
        text = ("/pidpys " if dl.group(1) == "sub" else "/grafik ") + f"{dl.group(2)}.{dl.group(3)}"
    cmd = (re.match(r"/(\w+)", text) or [None, ""])[1].lower()
    sm = re.search(r"(\d)\s*[.,]\s*(\d)", text)
    sub = f"{sm.group(1)}.{sm.group(2)}" if sm and f"{sm.group(1)}.{sm.group(2)}" in subs() else ""
    if cmd in ("grafik", "g") or re.fullmatch(r"(графік|grafik)\b[\s\d.,]*", text, re.I):   # «графік» / «графік 2.3», not «графік не співпадає»
        if sub:
            api("sendMessage", chat_id=chat, text=status_folded(sub), reply_markup=status_kb(sub))
        else:
            api("sendMessage", chat_id=chat, text="🗓 <b>Оберіть свою підчергу:</b>", reply_markup=sub_keyboard("g"))
        return
    if cmd == "mij":
        e = (st.get("sb") or {}).get(who(uid)) or {}
        mine = [x for x in e.get("s", []) if x in subs()]
        if mine:
            for x in mine[:SUBS_MAX]:
                n_ = label(st, who(uid), x)
                api("sendMessage", chat_id=chat, text=(f"<b>{n_}</b>\n" if n_ else "") + status_folded(x), reply_markup=status_kb(x))
        else:
            api("sendMessage", chat_id=chat, text="📍 <b>Напишіть свою адресу</b> — наприклад «Перекопська 146» — і я покажу вашу підчергу та графік.",
                reply_markup=MENU)
        return
    if cmd == "nemae":
        e = (st.get("sb") or {}).get(who(uid)) or {}
        mine = [x for x in e.get("s", []) if x in subs()]
        if not mine:                                    # a new person does not know the number: the next address is the report
            pd = st.setdefault("pend", {})
            pd[who(uid)] = int(time.time())
            for k in list(pd)[:-300]:
                pd.pop(k, None)
            api("sendMessage", chat_id=chat, text="🔌 <b>Де немає світла?</b>\n\nНапишіть свою адресу, наприклад «Перекопська 146», і я запишу. Коли повідомить кілька сусідів, це побачать усі на сайті.",
                reply_markup={"inline_keyboard": [[{"text": "🔢 Я знаю свою підчергу", "callback_data": "pick"}]]})
            return
        kb = {"inline_keyboard": [[{"text": f"🔌 Немає світла — {named(st, who(uid), x)}", "callback_data": f"off_{x}"}] for x in mine[:SUBS_MAX]] +
              [[{"text": "Інша підчерга", "callback_data": "pick"}]]}
        api("sendMessage", chat_id=chat, text="🔌 <b>У якій підчерзі немає світла?</b>\nКоли повідомить кілька сусідів, це побачать усі на сайті.", reply_markup=kb)
        return
    if cmd == "zaraz" or re.fullmatch(r"(хто )?зараз( без світла)?\??", text, re.I):
        api("sendMessage", chat_id=chat, text=now_text(), reply_markup={"inline_keyboard": [[{"text": "🗓 Моя підчерга за адресою", "web_app": {"url": SITE}}]]})
        return
    if cmd == "zavtra" or re.fullmatch(r"(?:а\s+)?(?:що|як|графік|світло|відключення)?\s*(?:на\s+|буде\s+)?завтра\s*\??", text.strip(), re.I):
        api("sendMessage", chat_id=chat, text=tomorrow_text(((st.get("sb") or {}).get(who(uid)) or {}).get("s") or []))
        return
    if cmd == "novyny":
        api("sendMessage", chat_id=chat, text=news_text())
        return
    if cmd == "telefony" or re.fullmatch(r"телефони\??", text, re.I):
        api("sendMessage", chat_id=chat, text=PHONES, reply_markup={"inline_keyboard": [[{"text": "☎️ Усі телефони на сайті", "url": SITE + "telefony.html"}]]})
        return
    if cmd == "misto" or re.fullmatch(r"(?:місто|меню міста)", text, re.I):
        citymenu.show(st, uid, chat)
        return
    if re.fullmatch(r"\W*(?:(?:є|шукаю|нова|потрібна|ищу|есть)\s+)?(?:робота|роботу|работа|работу|вакансі[їія]|вакансии)\W*", text, re.I):
        citymenu.show(st, uid, chat, "jobs")
        return
    if cmd == "pidpys":
        if sub:
            mine = subscribe(st, uid, sub)
            api("sendMessage", chat_id=chat, text=sub_line + f"🔔 <b>Готово!</b> Коли ХМВА оголосить відключення для <b>{', '.join(mine)}</b>, "
                                                  "я одразу напишу вам сюди, а ще нагадаю за 30 хвилин до відключення ⏰\n\n🔕 Повідомлення приходять <b>без звуку</b>. Хочете зі звуком (вдень, 7–22)? Натисніть нижче.\nЗмінити чи вимкнути — «⚙️ Налаштування» нижче.", reply_markup={"inline_keyboard": SUB_KB["inline_keyboard"] + name_row(mine)})
        else:
            e = (st.get("sb") or {}).get(who(uid)) or {}
            if e.get("s"):                              # already subscribed: what is on, and how to change it
                t_, kb_ = settings_view(e, st, who(uid))
                api("sendMessage", chat_id=chat, text=t_, reply_markup=kb_)
            else:
                ask_addr_sub(st, uid, chat)
        return
    if cmd in ("kartynka", "kartinka", "pic") or re.fullmatch(r"(картинк\w*|kartynka)[\s\d.,]*", text, re.I):
        if not sub:
            e = (st.get("sb") or {}).get(who(uid)) or {}
            sub = next((x for x in e.get("s", []) if x in subs()), "")
        if sub:
            send_card(chat, sub)
        else:
            api("sendMessage", chat_id=chat, text="🖼 <b>Для якої підчерги зробити картинку?</b>",
                reply_markup={"inline_keyboard": [[{"text": x, "callback_data": f"pic_{x}"} for x in subs()[i:i + 3]] for i in range(0, len(subs()), 3)]})
        return
    if cmd == "tyzhden" and not STATS_ON:
        api("sendMessage", chat_id=chat, text=WEEK_OFF)
        return
    if cmd in ("ranok", "tyzhden"):
        e = (st.get("sb") or {}).get(who(uid))
        if not e:
            api("sendMessage", chat_id=chat, text="🌅 Щоб я писав вам щоранку о 6:30, оберіть свою підчергу (не знаєте — напишіть адресу):", reply_markup=sub_keyboard("subm"))
        elif cmd == "ranok":
            on = bool(e.get("mo"))
            api("sendMessage", chat_id=chat, text=f"🌅 Ранкове повідомлення (6:30, графік підчерги на день): <b>{'увімкнено' if on else 'вимкнено'}</b>.",
                reply_markup={"inline_keyboard": [[{"text": "Вимкнути" if on else "🌅 Увімкнути", "callback_data": "mo_off" if on else "mo_on"}]]})
        else:
            on = e.get("wk", False)
            api("sendMessage", chat_id=chat, text=f"🗓 Підсумок тижня в неділю ввечері: <b>{'увімкнено' if on else 'вимкнено'}</b>.",
                reply_markup={"inline_keyboard": [[{"text": "Вимкнути" if on else "🗓 Увімкнути", "callback_data": "wk_off" if on else "wk_on"}]]})
        return
    if cmd in ("nalashtuvannia", "nalashtuvannya", "settings") or re.fullmatch(r"(?:⚙\ufe0f?\s*)?(налаштування|настройки|налаштування сповіщень)", text.strip(), re.I):
        e = (st.get("sb") or {}).get(who(uid))
        if not e:
            ask_addr_sub(st, uid, chat, "⚙️ Налаштування з’являться, коли ви ввімкнете сповіщення.\n\n")
        else:
            t_, kb_ = settings_view(e, st, who(uid))
            api("sendMessage", chat_id=chat, text=t_, reply_markup=kb_)
        return
    if cmd == "zvuk":
        e = (st.get("sb") or {}).get(who(uid))
        if not e:
            api("sendMessage", chat_id=chat, text="Спершу оберіть свою підчергу — тоді зможу писати вам:", reply_markup=sub_keyboard("sub"))
        else:
            api("sendMessage", chat_id=chat, text=("Зараз повідомлення приходять " + ("🔔 <b>зі звуком</b> (вдень)." if e.get("snd") else "🔕 <b>без звуку</b>.")),
                reply_markup=SOUND_KB)
        return
    if cmd == "vidpys":
        api("sendMessage", chat_id=chat, text="🔕 Сповіщення вимкнено." if unsubscribe(st, uid) else "У вас не було сповіщень. Увімкнути: /pidpys 2.3")
        return
    if cmd == "help" and uid not in admins():
        api("sendMessage", chat_id=chat, text=HELP, reply_markup=HELP_KB)
        return
    photo = None
    if uid in admins() and msg.get("photo"):
        photo = msg["photo"][-1]["file_id"]
        text = (msg.get("caption") or "").strip() or "/post"
    if uid in admins() and re.match(r"/(alert|news|post|poll|undo|stats|links|admin|help|auto|rezhym|miss|stan|edit|chat|cherga|plan|stop|start_all|bans|warn|telefon|rist|note|site)\b", text):
        run_admin(st, chat, text, photo)
        return
    mk = None if photo or helpme.hot(text) else masters.find(text)      # «потрібен сантехнік»
    if mk is not None and masters.ON:
        masters.show(st, chat, mk)
        return
    if not photo and ut_private(st, chat, uid, text):      # «Гордієнка, немає води»: do the neighbours write the same
        return
    ca = None if photo else city_ask(st, text)          # «бензин», «тарифи», «рецепт борща», «погода»
    if ca:
        api("sendMessage", chat_id=chat, text=ca[1], reply_markup=feedback.add(ca[0], ca[2]))
        return
    if not photo and helpme.private(st, msg, chat, text):     # «нема води», «загубила паспорт», «нужна субсидия»
        return
    if not photo and uid not in admins() and plain_answer(st, msg, chat, uid, text):
        return
    if text and not text.startswith("/") and uid not in admins() and (village_answer(st, msg, chat, text) or noaddr_answer(st, msg, chat, text)):
        return
    pend = (st.get("pend") or {}).get(who(uid), 0)
    if pend and time.time() - pend < 900 and text and not text.startswith("/") and uid not in admins() and not NOLIGHT.search(text):
        r = addr_in(text)                            # they wrote «світла нема», the bot asked for the address, this is it
        if r:
            st["pend"].pop(who(uid), None)
            if nolight_answer(st, msg, chat, uid, f"{r['sub']} немає світла"):
                return
    if text and not text.startswith("/") and uid not in admins() and subs_in(light_norm(text)):
        # 30.12: «1.1немає» got «не знайшов адресу», «5.3 дали», «5.3 є», «1.1 так і немає» went to the owner: read them as in the chat
        off_, on_ = light_state(text, True)
        ss_ = ", ".join(subs_in(light_norm(text))[:3])
        if off_ and nolight_answer(st, msg, chat, uid, f"{ss_} немає світла. {text}" if LONG_OFF.search(text) else f"{ss_} немає світла"):
            return
        if on_ and onlight_answer(st, msg, chat, uid, f"{ss_} світло є"):
            return
    ar = None if no_house(text) else addr_answer(chat, text, st)
    if ar:
        if ar == "nf":
            if uid not in admins():
                forward_to_admins(msg, st, "адресу не визначив точно (немає у файлі) — показав кнопку сайту")
                try:
                    import addr
                    if not addr.street_only(addr.parse(text)[0]):          # the street is found, only the house is not: nothing to learn about the name
                        note_miss(st, uid, addr.parse(text)[0], text)
                except Exception:  # noqa: BLE001
                    pass
        else:
            bump(st, "ans")
            if isinstance(ar, dict):
                learn_from_fix(st, uid, ar)               # «Бахмутка 10» was not found, then «Бахмутська 10» was: remember
        return
    if text and not text.startswith("/") and uid not in admins():
        so = SHORT_OFF.match(text)
        if so:                                     # 27.12: «4.3 немає», «6.2 немає.», «Не має», «Тільки що зникло» went to the owner as «незрозуміло»
            if nolight_answer(st, msg, chat, uid, (f"{so.group(1)}.{so.group(2)} " if so.group(1) else "") + "немає світла"):
                return
        other = bool(ut_kind(text)) and not IS_LIGHT.search(text)           # «чи є вода?» got the board about light
        if not other and CITY_Q.search(text) and city_answer(st, chat):
            forward_to_admins(msg, st, "запитали, як зі світлом у місті — показав, що зараз по всіх підчергах")
            return
        if IMPATIENT.match(text) and impatient_answer(st, chat, uid, text):
            return
        if METER_RX.search(text) and not NOLIGHT.search(text):
            api("sendMessage", chat_id=chat, text=DOCS_QA[-1][1], disable_web_page_preview=True, reply_markup=MENU)
            forward_to_admins(msg, st, "спитали про показники лічильника води — дав контакти водоканалу")
            return
        if not other and (ALT_Q.search(text) or STATUS_Q.search(text) and not NOLIGHT.search(text)) and impatient_answer(st, chat, uid, text, city=True):
            forward_to_admins(msg, st, "спитали, що зі світлом — відповів станом підчерги / міста")
            return
    if text and not text.startswith("/") and (NOLIGHT.search(text) and not ALT_Q.search(text) or still_off(text)) and uid not in admins():
        if not SUB_RE.search(text):
            text = SUB_SP.sub(lambda m_: m_.group(0).replace(f"{m_.group(1)} {m_.group(2)}", f"{m_.group(1)}.{m_.group(2)}"), text, count=1)   # «3 1 теж не має світла»
        if nolight_answer(st, msg, chat, uid, text):
            return
    if text and not text.startswith("/") and uid not in admins() and notsub_answer(st, msg, chat, uid, text):
        return
    if text and not text.startswith("/") and uid not in admins() and ONLIGHT.search(text) and onlight_answer(st, msg, chat, uid, text):
        return
    if text and not text.startswith("/") and uid not in admins():
        done, note = auto_reply(st, msg, chat, uid, text)
        if done:
            if note:
                forward_to_admins(msg, st, note)
            return
    if text and not text.startswith("/") and uid not in admins() and len(text) <= 300 and re.search(r"\d", text):
        try:
            import addr
            r2 = addr.find_in_sentence(text)        # «Добрий день, підкажіть Перекопська 146 яка група»
        except Exception:  # noqa: BLE001
            r2 = None
        if r2 and addr_answer(chat, f"{r2['street']} {r2['num']}", st):
            bump(st, "ans")
            return
    if text and not text.startswith("/") and street_answer(chat, text):
        return
    if text and not text.startswith("/") and re.search(r"монобанк|моно\b|monobank", text, re.I) and re.search(r"нема|нет|не\s+ма[єе]|без\s+карт|не\s+користу|не\s+пользу|інш\w*\s+карт|друг\w*\s+карт|приват|ощад", text, re.I):
        api("sendMessage", chat_id=chat, text="💛 <b>Це не страшно!</b> На банку monobank можна підтримати <b>будь-якою карткою</b> (Приват, Ощад, Visa, Mastercard) — без реєстрації й застосунку monobank.\n\nА якщо немає змоги — просто надішліть сайт сусідам, це теж велика допомога 🙏",
            reply_markup={"inline_keyboard": [dn_amounts(), [{"text": "💛 Інша сума", "url": JAR}]]})
        return
    if text.startswith("/donate") or re.search(r"донат|задонат|підтрима|поддерж|подякув|баночк|банку", text, re.I):
        bump(st, "don")
        bump(st, "dt_menu")
        api("sendMessage", chat_id=chat, text=donate_text(uid=uid), reply_markup={"inline_keyboard": [dn_amounts(), [{"text": "💛 Інша сума", "url": JAR}]]})
        if uid not in admins() and not text.startswith("/"):
            forward_to_admins(msg, st, "показав, як підтримати")
        return
    if text and not text.startswith("/") and uid in admins():
        api("sendMessage", chat_id=chat, text="👋 Це ви — власник сайту. Повідомлення людей приходитимуть сюди, а свої ви бачите самі.\n\n" + ADMIN_HELP)
        return
    if text and not text.startswith("/") and uid not in admins() and subs_in(light_norm(text)) and len(re.findall(r"\w+", text)) <= 10:
        impatient_answer(st, chat, uid, text)      # «1.1 чекати світло?», «5.2 дайте світла»: what is known about that підчерга
        forward_to_admins(msg, st, "відповів станом підчерги")
        return
    if text and not text.startswith("/") and uid not in admins():
        if forward_to_admins(msg, st, "не зрозумів, показав, що вміє"):
            bump(st, "unk")
            note_unknown(st, text)
            api("sendMessage", chat_id=chat, text=NOT_CLEAR, reply_markup=letters.WRITE)
            return
    if text.startswith("/invite"):
        api("sendMessage", chat_id=chat, text=INVITE, reply_markup=INVITE_KB)
        return
    if text.startswith("/site"):
        api("sendMessage", chat_id=chat, text="🗓 <b>Сайт «Світло Херсон»</b> — графік відключень за вашою адресою:\n" + SITE, reply_markup={"inline_keyboard": [[{"text": "🗓 Відкрити графік", "web_app": {"url": SITE}}]]})
        return
    greet(chat)


def handle_callback(st, cb):
    data = cb.get("data") or ""
    chat = cb["message"]["chat"]["id"]
    if re.match(r"(on|off|bkon)_", data):          # an answer to «дали?»: this person wants the question
        e_ = (st.get("sb") or {}).get(who(cb["from"]["id"]))
        if e_ and e_.get("bkn"):
            e_["bkn"] = 0
    if data.startswith("lt:"):
        letters.tap(st, cb)                     # «Адміністратору»
        return
    letters.drop(st, who(cb["from"]["id"]))
    if data.startswith("ad:"):
        admin_cmds.tap(st, cb)                  # the owner's buttons
        return
    if data.startswith("fb_"):
        feedback.tap(st, cb)                    # «Допомогло / Не те»
        return
    if data.startswith("ci_"):
        citymenu.tap(st, cb)                    # «🏙️ Місто»
        return
    if data.startswith("hp_"):
        helpme.tap(st, cb)                      # «Куди звернутися?»
        return
    if data.startswith("ms:"):
        masters.tap(st, cb)                     # «Майстри»
        return
    if data.startswith("rk:"):
        ads.tap(st, cb)                         # paid advertising, the owner only; switched off (ads.ON)
        return
    if data.startswith("og:"):
        notices.tap(st, cb)                     # «Оголошення»
        return
    if data.startswith("cl:"):
        columns.tap(st, cb)                     # the channel's columns
        return
    if data.startswith("fd:"):
        finds.tap(st, cb)                       # «Знахідка дня»
        return
    if data.startswith("pr_"):
        lively.tap(st, cb)                      # «Порада тижня»
        return
    if data.startswith("cv"):
        bump(st, "ar_cv")                       # the «у вас є?» post is answered by its buttons
        chat_vote(st, cb)                       # a tap in the chat: a quiet pop-up, no new messages there
        return
    if data == "st_open":
        answer_cb(cb)
        e = (st.get("sb") or {}).get(who(cb["from"]["id"]))
        if e:
            t_, kb_ = settings_view(e, st, who(cb["from"]["id"]))
            api("sendMessage", chat_id=chat, text=t_, reply_markup=kb_)
        else:
            api("sendMessage", chat_id=chat, text="⚙️ Налаштування з’являться, коли ввімкнете сповіщення.\n\nНапишіть свою адресу (наприклад <b>Перекопська 146</b>) і натисніть «🔔 Сповіщати про відключення».")
        return
    if data.startswith("st_"):
        settings_tap(st, cb, data)
        return
    if re.fullmatch(r"cmd_(zaraz|zavtra|ranok|telefony)", data):     # a help button = the command itself
        answer_cb(cb)
        handle_private(st, {"chat": cb["message"]["chat"], "from": cb["from"], "text": "/" + data[4:], "message_id": cb["message"].get("message_id", 0)})
        return
    if data.startswith("as:"):                 # «Можливо, це одна з цих?»: the chosen street, as if it was typed
        answer_cb(cb)
        bump(st, "sim")
        handle_private(st, {"chat": cb["message"]["chat"], "from": cb["from"], "text": data[3:], "message_id": cb["message"].get("message_id", 0)})
        return
    answer_cb(cb)
    dm = re.match(r"don(?::(help|addr|week))?$", data)     # «don» alone — buttons under messages sent before 30.12.2026
    if dm:
        bump(st, "don")
        bump(st, "dt_" + (dm.group(1) or "old"))
        e_ = (st.get("sb") or {}).get(who(cb["from"]["id"]))
        if e_ is not None:
            e_["dn"] = int(time.time())
        api("sendMessage", chat_id=chat, text=donate_text(uid=cb["from"]["id"]), reply_markup={"inline_keyboard": [dn_amounts(), [{"text": "💛 Інша сума", "url": JAR}]]})
        return
    mz = re.match(r"mz:(7|ban):(\d+)$", data)
    if mz:
        if cb["from"]["id"] in admins() and _chat():
            uid_ = int(mz.group(2))
            if mz.group(1) == "ban":
                try:
                    api("banChatMember", chat_id=_chat(), user_id=uid_)
                    admin_panel.note(st, uid_, "ban")
                    api("sendMessage", chat_id=chat, text="⛔ Заблоковано назавжди.",
                        reply_markup={"inline_keyboard": [[{"text": "↩️ Розблокувати", "callback_data": f"ad:ub:{uid_}"}]]})
                except Exception as e:  # noqa: BLE001
                    api("sendMessage", chat_id=chat, text=f"Не вдалося заблокувати: {html.escape(str(e)[:120])}")
            else:
                ok_ = mute(_chat(), uid_, WEEK)
                if ok_:
                    admin_panel.note(st, uid_, "mute", time.time() + WEEK)
                api("sendMessage", chat_id=chat, text="🔇 7 днів лише читання." if ok_ else "Не вдалося обмежити — перевірте, чи бот адмін чату.")
        return
    rm = re.match(r"ra:(\d+)$", data)
    if rm:
        if cb["from"]["id"] in admins():
            pairs = (st.get("ra_q") or {}).get(rm.group(1)) or []
            done = [f"{nk} → {canon}" for nk, canon in pairs if learn_alias(nk, canon)]
            api("sendMessage", chat_id=chat, text=("✅ Додано в пошук:\n" + "\n".join("• " + html.escape(x) for x in done)) if done else "Це вже було в пошуку.")
        return
    om = re.match(r"(la|ln|lx):(\d+)(?::(\d+))?$", data)
    if om:
        if cb["from"]["id"] in admins():
            owner_fix(st, chat, om.group(1), int(om.group(2)), int(om.group(3) or 0))
        return
    rx = re.match(r"rx_([\d.]+)_([01])$", data)
    if rx:                                 # the guessed підчерга was wrong: forget that report and ask
        h_ = who(cb["from"]["id"])
        st["reports"] = [r for r in st["reports"] if not (r["u"] == h_ and r["s"] == rx.group(1) and time.time() - r["t"] < 3600)]
        st["lb_dirty"] = 1
        on_ = rx.group(2) == "0"
        api("sendMessage", chat_id=chat, text=f"Прибрав запис для {rx.group(1)}. {'💡 Оберіть свою підчергу, де світло є:' if on_ else '🔌 Оберіть свою підчергу, де немає світла:'}",
            reply_markup=sub_keyboard("on" if on_ else "off"))
        return
    if data == "pk_sub":
        api("sendMessage", chat_id=chat, text="🔔 <b>Оберіть свою підчергу:</b>", reply_markup=sub_keyboard("sub"))
        return
    if data == "pick":
        api("sendMessage", chat_id=chat, text="🔌 <b>Оберіть підчергу, де немає світла:</b>", reply_markup=sub_keyboard("off"))
        return
    hm = re.match(r"hv_([\d.]+)$", data)
    if hm and hm.group(1) in subs():
        api("sendMessage", chat_id=chat, text=house_vote(st, cb["from"]["id"], hm.group(1)))
        return
    if data == "hvx":
        api("sendMessage", chat_id=chat, text="Яка у вас підчерга? Натисніть:",
            reply_markup={"inline_keyboard": [[{"text": f"✋ {x}", "callback_data": f"hv_{x}"} for x in subs()[i:i + 6]]
                                              for i in range(0, len(subs()), 6)]})
        return
    bm = re.match(r"bk_([\d.]+)$", data)
    if bm and bm.group(1) in subs():
        api("sendMessage", chat_id=chat, text=back_ask(st, cb["from"]["id"], chat, bm.group(1)))
        return
    bm = re.match(r"bkon_([\d.]+)$", data)
    if bm and bm.group(1) in subs():
        add_report(st, cb["from"]["id"], bm.group(1), False)
        h = who(cb["from"]["id"])
        thx = st.setdefault("bk_thx", {})
        soft = time.time() - thx.get(h, 0) > 7 * 86400     # a gentle «thank you» button at most once a week
        if soft:
            thx[h] = int(time.time())
        extra = {"reply_markup": {"inline_keyboard": [dn_amounts(DN_LIGHT)]}} if soft else {}      # the moment of joy: one tap, the sum is filled in
        if soft:
            bump(st, "joy")
        api("sendMessage", chat_id=chat, text="💡 Ура, світло є! Дякую — сусіди вже бачать 💛"
            + ("\n\nБот допоміг дочекатися? Він безкоштовний і без реклами — підтримайте, скільки не шкода 💛" if soft else ""), **extra)
        return
    pm = re.match(r"pic_([\d.]+)$", data)
    if pm and pm.group(1) in subs():
        send_card(chat, pm.group(1))
        return
    if data in ("mo_on", "mo_off", "wk_off", "wk_on"):
        e = (st.get("sb") or {}).get(who(cb["from"]["id"]))
        if not e:
            api("sendMessage", chat_id=chat, text="Спершу оберіть свою підчергу — тоді зможу писати вам:",
                reply_markup=sub_keyboard("subm" if data == "mo_on" else "sub"))
            return
        if data.startswith("mo"):
            e["mo"] = data == "mo_on"
            api("sendMessage", chat_id=chat, text="🌅 Добре! Щоранку о 6:30 надсилатиму коротко, коли сьогодні може не бути світла. Вимкнути: /ranok"
                if e["mo"] else "🌅 Ранкові повідомлення вимкнено. Увімкнути знову: /ranok")
        elif not STATS_ON:
            api("sendMessage", chat_id=chat, text=WEEK_OFF)
        else:
            e["wk"] = data == "wk_on"
            api("sendMessage", chat_id=chat, text="🗓 Підсумок тижня в неділю " + ("надсилатиму." if e["wk"] else "більше не надсилатиму. Увімкнути: /tyzhden"))
        return
    if data in ("snd_on", "snd_off"):
        r = set_sound(st, cb["from"]["id"], data == "snd_on")
        api("sendMessage", chat_id=chat, text=("Спершу натисніть «🔔 Сповіщення» внизу й оберіть свою підчергу." if r is None else
                                               "🔔 Добре, вдень (7–22) повідомлення будуть зі звуком, вночі — тихо. Змінити — у «⚙️ Налаштування»." if r else
                                               "🔕 Добре, повідомлення приходитимуть без звуку. Змінити — у «⚙️ Налаштування»."))
        return
    sm = re.match(r"subm_([\d.]+)$", data)
    if sm and sm.group(1) in subs():               # «🌅 щоранку» before a subscription: one tap does both
        mine = subscribe(st, cb["from"]["id"], sm.group(1))
        e = (st.get("sb") or {}).get(who(cb["from"]["id"]))
        if e is not None:
            e["mo"] = True
        api("sendMessage", chat_id=chat, text=f"🌅 <b>Готово!</b> Щоранку о 6:30 надсилатиму графік для <b>{', '.join(mine)}</b> на день.\n\n"
                                              "🔔 А коли ХМВА оголосить відключення — одразу напишу й нагадаю за 30 хвилин. Повідомлення без звуку.",
            reply_markup={"inline_keyboard": [[{"text": "⚙️ Налаштування: коли й що надсилати", "callback_data": "st_open"}]]})
        return
    g = re.match(r"(g|sub)_([\d.]+)$", data)
    if g and g.group(2) in subs():
        if g.group(1) == "g":
            api("sendMessage", chat_id=chat, text=status_folded(g.group(2)), reply_markup=status_kb(g.group(2)))
        else:
            mine = subscribe(st, cb["from"]["id"], g.group(2))
            api("sendMessage", chat_id=chat, text=f"🔔 <b>Готово!</b> Коли ХМВА оголосить відключення для <b>{', '.join(mine)}</b>, "
                                                  "я одразу напишу вам сюди, а ще нагадаю за 30 хвилин до відключення ⏰\n\n🔕 Повідомлення приходять <b>без звуку</b>. Хочете зі звуком (вдень, 7–22)? Натисніть нижче.\nЗмінити чи вимкнути — «⚙️ Налаштування» нижче.", reply_markup={"inline_keyboard": SUB_KB["inline_keyboard"] + name_row(mine)})
        return
    m = re.match(r"(off|on)_([\d.]+)$", data)
    if not m or m.group(2) not in subs():
        return
    if not add_report(st, cb["from"]["id"], m.group(2), m.group(1) == "off"):
        api("sendMessage", chat_id=chat, text="Ви вже повідомили кілька разів за останню годину — дякуємо, цього досить 🙏")
        return
    t, kb = after_report(m.group(2), m.group(1) == "off", st, invite=cb["message"]["chat"].get("type") == "private")
    api("sendMessage", chat_id=chat, text=t, reply_markup=kb)


_admins = {}


def is_admin(chat, uid):
    got = _admins.get(chat)
    if not got or time.time() - got[0] > 600:
        try:
            got = (time.time(), {a["user"]["id"] for a in api("getChatAdministrators", chat_id=chat)})
        except Exception as e:  # noqa: BLE001
            # Telegram did not answer: the list we had (else the owner alone), and ask again in a minute — not «nobody is an admin»
            print("bot: chat admins not read", str(e)[:80])
            got = (time.time() - 540, got[1] if got else admins())
        _admins[chat] = got
    return uid in got[1]


INTO_MARKET = ("rent", "ride", "pets")       # 30.12: these topics were deleted, their posts live in «Оголошення» (the old «Продам»)


def topics():
    try:
        tp = json.loads((ROOT / "scripts" / "topics.json").read_text(encoding="utf-8"))
        for k in tp.get("gone") or []:
            if k in INTO_MARKET:
                tp[k] = tp["market"]         # the other deleted ones are in "closed": the bot does their things in General
        return tp
    except Exception:  # noqa: BLE001
        return {}


RISKY_FILE = re.compile(r"\.(apk|exe|bat|cmd|scr|js|vbs|msi|jar|ps1)$", re.I)


# ---------- war safety in the neighbours' chat: the enemy reads open chats ----------
WAR_HARD = re.compile(r"(?<![\w])(?:прил[іеё]т\w*|прильот\w*|прилет[іе]л\w*|прилетит\w*|прилетить|влуча\w*|влучи\w*|влучил\w*|обстр[іе]л\w*|артобстр\w*"
                      r"|шахед\w*|шахід\w*|ракет(?!к|н)\w*|ракетн\w*\s+(?:удар|атак|обстр|небезпек|загроз)\w*|м[іи]номет\w*|артилер\w*|арт[иі]лер\w*|ппо|пво|кассет\w*|касет\w*"
                      r"|виход\w*\s+(?:з|с)\s+лів\w*|ліваки|блок-?пост\w*|блокпост\w*|левобереж\w*\s+(?:б'?є|бьет|стріля\w*|стреля\w*))(?![\w])", re.I)
WAR_CAPS = re.compile(r"(?<![\w])КАБ(?:и|ів|ом|ами)?(?![\w])")
WAR_SOFT = re.compile(r"(?<![\w])(?:вибух\w*|взрыв\w*|бахн\w*|бабах\w*|гупн\w*|гупа[єюл]\w*|гуп(?![\w])|грюкн\w*)(?![\w])", re.I)
ELEC = re.compile(r"трансформ\w*|щит\w*|автомат\w*|підстанц\w*|подстанц\w*|кабел\w*|провод\w*|дріт\w*|лампоч\w*|ламп[аиу]|розетк\w*|акумулятор\w*|котел|котл\w*|бойлер\w*|генератор\w*|інвертор\w*|petard|петард\w*|салют\w*|феєрверк\w*", re.I)
WAR_DRONE = re.compile(r"(?<![\w])(?:дрон\w*|fpv|фпв|коптер\w*|квадрокоптер\w*|мав[іи]к\w*|ланцет\w*|гербер\w*)(?![\w])", re.I)
TCK = re.compile(r"(?<![\w])(?:тцк|ТЦК|воєнком\w*|военком\w*|повістк\w*|повестк\w*|людолов\w*|бусифік\w*)(?![\w])", re.I)
TCK_WHERE = re.compile(r"(?<![\w])(?:стоять|стоїть|стоит|стоят|стоїть|ловлять|ловить|ловят|пакують|пакуют|пакував\w*|роздають|раздают|вручають|вручают|перевіряють|проверяют|"
                       r"катаються|катаются|їздять|ездят|бус\w*|автобус\w*|машин\w*|біля|возле|коло|на\s+(?:вул|ул|просп|пл|[А-ЯІЇЄҐ][а-яіїєґ']+)|зараз|сейчас|обережно|осторожно)(?![\w])", re.I)
TCK_OK = re.compile(r"облік\w*|учет\w*|відстрочк\w*|отсрочк\w*|документ\w*|довідк\w*|справк\w*|військово-облік\w*|ВОД|Резерв\+|графік\s+роботи|години\s+прийому|прийом\w*", re.I)
GATHER = re.compile(r"пункт\w*\s+незламн\w*|незламн\w*|укритт\w*|укрыт\w*|бомбосхов\w*|бомбоубеж\w*|сховищ\w*|гуманітар\w*|гуманитар\w*|гумк\w*"
                    r"|видач\w*|видають|роздач\w*|раздач\w*|роздають|раздают|видаватим\w*|(?<!\w)(?:черг|очеред)\w*\s+за\s+(?!адрес|граф[іи]к|годин|номер|розклад|список)"
                    r"|(?:збираємо?с[яь]|збираються|собираемся)(?!\s+(?:\w+\s+){0,2}(?:да(?:ва)?ти|дать|давать|в?вімк|увімк|вмик|включ|вимк|вимик|відключ|выключ|отключ|віднов|восстан|ремонт|полагод|почин)\w*)", re.I)
PLACE = re.compile(r"(?<![\w])(?:вул|ул|просп|пр-т|пров|пер|бульв|пл|площ\w*|мкр|мікрорайон\w*|район\w*|школ\w*|садочк\w*|садик\w*|магазин\w*|аптек\w*|церкв\w*|храм\w*|ринк\w*|рынк\w*|АТБ|Сільпо|Епіцентр\w*)(?![\w])"
                   r"|[А-ЯІЇЄҐ][а-яіїєґ'’ʼ]{3,}\w*\s*,?\s*\d{1,3}(?!\d|[:.]\d)", re.I)
SAFE_NOTE = {
    "war": "🛡 Прибрав повідомлення: про прильоти, вибухи й рух дронів у відкритих чатах не пишемо. Під час воєнного стану так безпечніше для всіх.\n"
           "🔔 Тривоги — в застосунку «Повітряна тривога». Бережіть себе 💛",
    "gather": "🛡 Прибрав повідомлення: адрес укриттів, пунктів незламності, видачі допомоги й місць, де збираються люди, у відкритому чаті не пишемо. Під час воєнного стану так безпечніше для всіх.\n"
              "📍 Офіційна мапа — у застосунку Дія. Адресу краще передати знайомим особисто 💛",
    "tck": "🛡 Прибрав повідомлення: де стоять ТЦК чи блокпости, у відкритому чаті не пишемо — під час воєнного стану через таке в чату можуть бути "
           "проблеми із законом. Питання про облік і документи можна поставити в «💬 Загальне» 💛",
    "mil": "🛡 Прибрав повідомлення: про військових, техніку, позиції й захисні сітки у відкритому чаті не пишемо. Під час воєнного стану закон це забороняє 💛",
    "damage": "🛡 Прибрав повідомлення: про пошкодження, постраждалих і роботу рятувальників у відкритому чаті не пишемо. Під час воєнного стану так безпечніше для всіх.\n"
              "🚨 Потрібна допомога — телефонуйте 112. Немає світла — напишіть просто підчергу й «немає» 💛",
    "photo": "📷 Прибрав фото: на ньому може бути видно місце, а під час воєнного стану краще без цього. Фото можна в темі «Оголошення», без вулиць і будинків 💛",
    "link": "🔗 Прибрав повідомлення: схоже на рекламу або є посилання. Якщо це помилка, напишіть те саме без посилання 💛",
    "audio": "🎤 Голосові, аудіо, відео, кружечки й файли в чаті вимкнені — так у чаті немає спаму й чужих записів. Напишіть, будь ласка, текстом 💛",
    "crit": "🛡 Прибрав повідомлення: чи є світло, вода й генератор у лікарнях, котельнях та інших важливих об’єктах, у відкритому чаті не пишемо. Під час воєнного стану так безпечніше для всіх.\n"
            "Про своє світло пишіть просто підчергу й «немає» 💛",
    "geo": "🛡 Прибрав геолокацію: під час воєнного стану точне місце у відкритому чаті краще не показувати. Пишіть просто вулицю без номера будинку 💛",
}


def _war_text(text, msg, tp):
    thread = msg.get("message_thread_id")
    selling = thread in {tp.get(k) for k in ("market", "masters", "jobs", "auto") if tp.get(k)}
    if WAR_HARD.search(text) or WAR_CAPS.search(text) or (WAR_SOFT.search(text) and not ELEC.search(text)):
        return "war"
    if WAR_DRONE.search(text) and not selling:
        return "war"
    if GATHER.search(text) and PLACE.search(text):
        return "gather"
    if TCK.search(text) and (safety.CATCH.search(text) or TCK_WHERE.search(text) and not TCK_OK.search(text)):
        return "tck"
    return safety.kind(text, PLACE, ELEC, selling, bool(tp.get("pets")) and thread == tp["pets"])


def war_kind(msg, tp):
    """'war' (strikes, explosions, drones), 'mil' (the military, equipment), 'damage' (consequences of strikes, rescuers), 'gather' (where
    people gather), 'tck', 'geo' (a location, coordinates) or None. Split words and look-alike letters are read too, and the quoted text."""
    if msg.get("location") or msg.get("venue"):
        return "geo"
    for part in (msg.get("text") or msg.get("caption") or "", (msg.get("quote") or {}).get("text") or ""):
        for t in safety.variants(part) if part else []:
            k = _war_text(t, msg, tp)
            if k:
                return k
    return None


def photo_off(msg, tp):
    """30.12, the owner's choice: photos stay only in «Продам» and «Тварини» (an ad written in General is moved there with its photo)."""
    if not msg.get("photo"):
        return False
    if msg.get("message_thread_id") in {tp.get(k) for k in ("market", "pets") if tp.get(k)}:
        return False
    k = ad_kind(msg, tp)
    return not (k and k[0] in ("market", "pets"))


def safe_note(st, chat, thread, uid, kind):
    """A calm note, at most once per person per 6 hours; removed by itself after 3 minutes (tmp_del)."""
    g = st.setdefault("grp", {}).setdefault(who(uid), {})
    now = int(time.time())
    if now - g.get("w", 0) < 6 * 3600:
        return
    g["w"] = now
    try:
        p = {"chat_id": chat, "disable_notification": True, "text": SAFE_NOTE[kind]}
        if thread:
            p["message_thread_id"] = thread
        mid = api("sendMessage", **p)["message_id"]
        st.setdefault("tmp_del", []).append([chat, mid, now + 180])
    except Exception as e:  # noqa: BLE001
        print("bot: safe note failed", e)


# ---------- bad language in the chat: a ladder, not an instant ban ----------
_B = r"(?<![а-яіїєґёa-z'’])"
MAT = re.compile(
    _B + r"(?:на|по|ні|ни|за|от|від|а|о)?ху[йяеёєїию]\w*|" + _B + r"(?:с|з|за|від|от|роз|раз|на|по|у|ви|вы)?п[иі]зд\w*|" +
    _B + r"бля(?:д\w*|т\w*|ха-муха)?(?![а-яіїєґё])|" +
    _B + r"(?:за|на|у|ви|вы|від|от|по|до|при|раз|роз|с|з|долбо|далбо|съ|зъ)?[єеёї]б(?:а|у|л|н|и|ё|ош|ут|ат|ись)\w*|" +
    _B + r"(?:мудак\w*|мудил\w*|мудач\w*|гандон\w*|гондон\w*|залуп\w*|дроч\w*|шлюх\w*|шалав\w*|курв\w*|сука|суки|сучар\w*|сучк\w*|"
    r"підор\w*|пидор\w*|пидар\w*|підарас\w*|пидорас\w*|підар|педик\w*|пидрил\w*|підрил\w*)(?![а-яіїєґё])|" +
    _B + r"(?:за|на|у|ви|вы|від|от|по|до|при|раз|роз|с|з)?йоб\w*", re.I)
INSULT = re.compile(_B + r"(?:гандон\w*|гондон\w*|підор\w*|пидор\w*|пидар\w*|педик\w*|дебіл\w*|дебил\w*|ідіот\w*|идиот\w*|придур\w*|урод(?!ж)\w*|"
                    r"ублюд\w*|чмо|мраз\w*|твар[ьі]|сволоч\w*|скотин\w*|мудак\w*|сука|сучар\w*|клоун\w*|лох|козел|козлин\w*)(?![а-яіїєґё])", re.I)
ADDR = re.compile(_B + r"(?:адмін\w*|админ\w*|модер\w*|бот\w*|ти|ты|ви|вы|тебе|тебя|вас|тобі|тобой|тобою|твій|твой|твоя|ваш\w*)(?![а-яіїєґё])", re.I)
# 01.01, the owner's choice: «Цікаво, де сидить цей ідіот що вимикає світло?» is about nobody in the chat: it stays, nobody is silenced
THIRD = re.compile(_B + r"(?:цей|цього|той|того|ці|ті|тих|цих|який\w*|які|якийсь|хто|этот|этого|тот|эти|те|тех|какой\w*|какие|кто)\s+(?:\w+\s+)?(?:" + INSULT.pattern[len(_B):] + ")", re.I)
POWER = re.compile(r"вимика|вимкн|відключ|отключ|выключ|вируб|обленерго|энерг|енерг|світл|свет", re.I)
TO_YOU = re.compile(_B + r"(?:адмін\w*|админ\w*|модер\w*|бот\w*|ти|ты|тебе|тебя)(?![а-яіїєґё])", re.I)
MAT_NOTE = "{name}, будь ласка, без лайки 🙏 Чат читають і діти, і старші сусіди."
DAY, WEEK = 86400, 7 * 86400


def mute(chat, uid, secs):
    try:
        api("restrictChatMember", chat_id=chat, user_id=uid, until_date=int(time.time() + secs),
            permissions={"can_send_messages": False, "can_send_audios": False, "can_send_documents": False,
                         "can_send_photos": False, "can_send_videos": False, "can_send_video_notes": False,
                         "can_send_voice_notes": False, "can_send_polls": False, "can_send_other_messages": False,
                         "can_add_web_page_previews": False})
        return True
    except Exception as e:  # noqa: BLE001
        print("bot: mute failed", e)
        return False


def at_person(msg, uid, t):
    """Is the rude word said to somebody in the chat: «ти / адмін…» is there, or it answers a neighbour and is not about a third person."""
    rt = msg.get("reply_to_message") or {}
    frm = rt.get("from") or {}
    # every message in a topic «answers» the topic's first one in Telegram: that is not an answer to a person
    reply = bool(frm) and frm.get("id") != uid and not frm.get("is_bot") and rt.get("message_id") != msg.get("message_thread_id") and "forum_topic_created" not in rt
    third = bool(THIRD.search(t))
    if ADDR.search(t):
        return not (third and POWER.search(t) and not TO_YOU.search(t))      # «Ви бачили, який ідіот вимикає світло?»
    return reply and not third


def bad_words(st, msg, chat, uid, thread, text):
    """Swearing: delete + a short note that disappears (the 3rd time in a week — 7 days read-only).
    Calling a person or the admins names: delete + 24 hours read-only at once (the 2nd time in a week — 7 days), and the owner
    gets a copy with «🔇 7 днів» / «⛔ Заблокувати назавжди». The bot never bans for good by itself."""
    t = re.sub(r"\s+", " ", text or "")
    mat = bool(MAT.search(t))
    insult = bool(INSULT.search(t)) and at_person(msg, uid, t) or \
        mat and bool(re.search(_B + r"(?:адмін\w*|админ\w*|модер\w*|бот\w*)", t, re.I))
    if not (mat or insult):
        return False
    try_delete(chat, msg["message_id"])
    u = st.setdefault("grp", {}).setdefault(who(uid), {})
    now = int(time.time())
    name = re.sub(r"[<>&@]", "", ((msg.get("from") or {}).get("first_name") or "").strip())[:20] or "Сусіде"
    if insult:
        u["bi"] = [x for x in u.get("bi", []) if now - x < WEEK] + [now]
        secs = WEEK if len(u["bi"]) >= 2 else DAY
        if mute(chat, uid, secs):
            admin_panel.note(st, uid, "mute", now + secs, name, "образи")
        bump(st, "insult")
        txt = f"🔇 {name}: образи в чаті — {'7 днів' if secs == WEEK else '24 години'} лише читання."
        for a in admins():
            try:
                api("sendMessage", chat_id=a, disable_notification=True,
                    text=f"🚫 <b>Образа в чаті</b> від {html.escape(name)} — повідомлення видалено, {'7 днів' if secs == WEEK else '24 години'} лише читання.\n\n«{html.escape(t[:300])}»",
                    reply_markup={"inline_keyboard": [[{"text": "🔇 Тиша на 7 днів", "callback_data": f"mz:7:{uid}"},
                                                       {"text": "⛔ Заблокувати назавжди", "callback_data": f"mz:ban:{uid}"}]]})
            except Exception:  # noqa: BLE001
                pass
    else:
        u["bm"] = [x for x in u.get("bm", []) if now - x < WEEK] + [now]
        bump(st, "mat")
        if len(u["bm"]) >= 3:
            if mute(chat, uid, WEEK):
                admin_panel.note(st, uid, "mute", now + WEEK, name, "мати")
            txt = f"🔇 {name}: лайка втретє за тиждень — 7 днів лише читання."
        else:
            txt = MAT_NOTE.format(name=name)
    try:
        p = {"chat_id": chat, "disable_notification": True, "text": txt}
        if thread:
            p["message_thread_id"] = thread
        mid = api("sendMessage", **p)["message_id"]
        st.setdefault("tmp_del", []).append([chat, mid, now + 60])        # the note itself goes away
    except Exception as e:  # noqa: BLE001
        print("bot: bad words note failed", e)
    return True


def tmp_cleanup(st):
    now = time.time()
    keep = []
    for chat, mid, until in st.get("tmp_del", []):
        if now >= until:
            try_delete(chat, mid)
        else:
            keep.append([chat, mid, until])
    st["tmp_del"] = keep[-200:]
    if st.get("svc"):
        due, st["svc"] = [x for x in st["svc"] if now >= x[2]], [x for x in st["svc"] if now < x[2]]
        for chat, mid, _ in due:
            if chat_setup.service(links().get("chat", "").rstrip("/").split("/")[-1], mid):
                try_delete(chat, mid)
        if not st["svc"]:
            st.pop("svc")


def hide_pinned(st, chat, mid):
    """31.12: every morning the boards' pins left «закріпив повідомлення» as the last line of the topics. Telegram does not tell the number of
    that line: the next three are looked at on the public page a minute later, and only a service message is deleted."""
    st["svc"] = (st.get("svc") or [])[-20:] + [[chat, mid + i, int(time.time()) + 60] for i in (1, 2, 3)]


def fix_sub(st, msg, tp):
    """The person corrected the підчерга in a message about light: the report moves, the bot's answer about the wrong one goes away."""
    old = (st.get("lrm") or {}).get(str(msg.get("message_id")))
    new = subs_in(light_norm(msg.get("text") or ""))
    if not old or len(new) != 1 or new[0] == old or time.time() - msg.get("date", 0) > 15 * 60:
        return
    h = who(msg["from"]["id"])
    st["reports"] = [x for x in st["reports"] if not (x["u"] == h and x["s"] == old and x["t"] >= msg.get("date", 0))]
    (st.get("cs") or {}).get(h, {}).pop(old, None)
    if (st.get("cs") or {}).get(h) == {}:
        st["cs"].pop(h)
    b = (st.get("lrb") or {}).get(old) or {}
    if b.get("src") == msg["message_id"]:
        try_delete(msg["chat"]["id"], b["mid"])
        st["lrb"].pop(old)
    (st.get("grp") or {}).get(h, {}).pop("lr", None)
    light_reply(st, msg, tp)


def handle_edit(msg, st):
    """A message changed after it was sent («привіт» → an address): the same safety check. The only other
    thing: a corrected підчерга (31.12: «5.3 вимкнули» → «5.2», the report and the bot's answer stayed about 5.3). No other answers, reports or strikes."""
    chat, uid = msg["chat"]["id"], (msg.get("from") or {}).get("id")
    if not uid or (msg.get("sender_chat") or {}).get("id") == chat:
        return
    tp = topics()
    danger = war_kind(msg, tp) or ("photo" if photo_off(msg, tp) else None)
    if not danger and not is_admin(chat, uid):
        if addr_off(st, msg, tp, edited=True):
            return
        fix_sub(st, msg, tp)
    if not danger or is_admin(chat, uid):
        return
    try_delete(chat, msg["message_id"])
    st["mk"] = [x for x in st.get("mk") or [] if x[0] != msg["message_id"]]      # nor in the evening post with the ads
    safe_note(st, chat, msg.get("message_thread_id"), uid, danger)
    bump(st, "safe")


# ---------- 01.01, the owner's choice: a house number next to a person's name does not stay in the open chat ----------
ADDR_OK = ("market", "masters", "jobs", "rent", "ride", "auto", "docs", "pets", "school")       # ads, offices: an address there is not «I live here»


def house_in(text):
    """(street, house) written in a message, None when there is none: a number right after a street that exists («о 12», «3 години» are not)."""
    try:
        import addr
        text = re.sub(r"(?<!\w)(?:кв|квартир\w*)\.?\s*№?\s*\d+", " ", text, flags=re.I)
        text = re.sub(r"\d+(?:-?\w{1,2})?\s+(?:мікрорайон|микрорайон|район|мкр|квартал)", " ", text, flags=re.I)        # «Таврійський 3 мікрорайон»: a part of the city
        for run, house in addr.sentence_candidates(text):
            if not re.search(re.escape(run[-1]) + r"[\s,.№«»\"-]*(?:(?:вул|вулиця|улица|ул|буд|будинок|дом|д|б)[\s.,№]*)*" + re.escape(house), text, re.I):
                continue                                    # «З суботи на 2 Таврійському»: the number does not stand next to the name
            for k in range(len(run)):
                w = " ".join(run[k:])
                if addr.street_only(w) or addr.find(f"{w} {house}"):
                    return w, house
        return None
    except Exception as e:  # noqa: BLE001
        print("bot: house in the chat", type(e).__name__)
        return None


def addr_off(st, msg, tp, edited=False):
    """The message with a house number goes, the person gets the підчерга at once (without the address) and the word about light is counted.
    True when it was so. Never in the topics with ads and offices."""
    text, chat, thread = (msg.get("text") or msg.get("caption") or ""), msg["chat"]["id"], msg.get("message_thread_id")
    if not text or len(text) > 600 or thread and thread in {tp.get(k) for k in ADDR_OK if tp.get(k)} or ad_kind(msg, tp):
        return False
    hs = house_in(text)
    if not hs:
        return False
    try:
        import addr
        r = addr_in(text, sentence=True) or addr.find(" ".join(hs))
        ss = [r["sub"]] if r else list(dict.fromkeys(o[2] for o in addr.options(" ".join(hs))))[:4]
    except Exception:  # noqa: BLE001
        ss = []
    said = subs_in(text)
    ss = said[:1] or ss
    uid = (msg.get("from") or {}).get("id")
    if thread and thread == tp.get("ideas") and not edited:          # a mistake in an address is for the owner: passed on first
        try:
            forward_to_admins(msg, st, "🛠 тема «Ідеї, побажання, помилки»")
        except Exception as e:  # noqa: BLE001
            print("bot: ideas topic", e)
    util = bool(thread) and thread == tp.get("util")
    if util and not edited and ut_reply(st, msg, tp):                # counted by the street, answered with the phone
        ss = []
    try_delete(chat, msg["message_id"])
    nm = re.sub(r"[<>&@]", "", ((msg.get("from") or {}).get("first_name") or "").strip())[:20] or "Сусіде"
    why = "номер будинку в чаті не пишіть, його бачать усі"
    light = not util and not NOT_LIGHT.search(text)
    off, on = bool(NOLIGHT.search(text) or re.search(r"(?<!\w)(?:немає|нема|нет|нету)(?!\w)", text, re.I)), bool(ONLIGHT.search(text))
    asks = "?" in text
    if len(ss) == 1:
        body = f"📍 <b>{html.escape(nm)}</b>, ваша підчерга — <b>{ss[0]}</b>."
        if light and off != on and not asks and not edited:
            add_report(st, uid, ss[0], off)
            remember_sub(st, who(uid), ss[0])
            body += " Записали, що світл" + ("а немає." if off else "о є.")
        body += f"\n{sub_line(st, ss[0], text)}." if light and not on else ""
        body += f"\n\n🏠 Ваше повідомлення прибрали: {why}. Достатньо підчерги."
    elif ss:
        body = (f"📍 <b>{html.escape(nm)}</b>, ваш будинок записано в кількох підчергах: <b>{', '.join(ss)}</b>. Ваша та, чиї години збігаються з вашими відключеннями.\n\n"
                f"🏠 Ваше повідомлення прибрали: {why}.")
    else:
        body = f"🏠 <b>{html.escape(nm)}</b>, ваше повідомлення прибрали: {why}." + ("" if util else " Напишіть адресу мені в особисті, і я скажу підчергу.")
    try:
        p = {"chat_id": chat, "disable_notification": True, "text": body,
             "reply_markup": {"inline_keyboard": [[{"text": "✍️ Написати боту", "url": "https://t.me/svitlokherson_bot"}]]}}
        if thread:
            p["message_thread_id"] = thread
        st.setdefault("tmp_del", []).append([chat, api("sendMessage", **p)["message_id"], int(time.time()) + 1800])
    except Exception as e:  # noqa: BLE001
        print("bot: address note failed", type(e).__name__)
    bump(st, "addr_off")
    accidents(st)
    st["lb_dirty"] = 1
    return True


def ent_text(text, e):
    """The words of a Telegram entity (its offsets count UTF-16 units)."""
    b = text.encode("utf-16-le")
    return b[2 * e.get("offset", 0):2 * (e.get("offset", 0) + e.get("length", 0))].decode("utf-16-le", "ignore")


def handle_group(msg, st=None):
    """Keep the neighbours' chat clean, like good city chats: no ads, links, forwards, floods, repeats."""
    st = st if st is not None else {}
    g = st.setdefault("grp", {})
    chat = msg["chat"]["id"]
    now = time.time()
    if msg.get("new_chat_members") or msg.get("left_chat_member"):
        for u in msg.get("new_chat_members") or []:
            g.setdefault(who(u["id"]), {})["j"] = int(now)
            if not u.get("is_bot"):
                nm = re.sub(r"[<>&@]", "", (u.get("first_name") or "").strip())[:20] or "сусід"
                if re.search(r"https?|www|\.(com|net|org|ru|ua|me|io|xyz|top)\b|t\.me|\d{5,}", nm, re.I) or SPAM.search(nm) or not re.search(r"\w", nm):
                    nm = "сусід"            # spammers put links and ads into their names
                st.setdefault("greet", [])
                if nm not in st["greet"]:
                    st["greet"] = (st["greet"] + [nm])[-10:]
        try_delete(chat, msg["message_id"])
        return
    if msg.get("reply_to_message"):
        msg = dict(msg, reply_to_message=unmoved(st, msg["reply_to_message"]))
    if lively.porada(st, msg) or admin_cmds.group(st, msg):
        return
    uid = (msg.get("from") or {}).get("id")
    if not uid or is_admin(chat, uid) or (msg.get("sender_chat") or {}).get("id") == chat:
        return
    tp = topics()
    thread = msg.get("message_thread_id")
    danger = war_kind(msg, tp)
    if not danger and any(k in msg for k in ("voice", "audio", "video_note", "video", "document")):
        danger = "audio"         # voice, audio, videos, round videos and files are off in the chat (the permissions forbid them too)
    if not danger and photo_off(msg, tp):
        danger = "photo"
    if danger:
        try_delete(chat, msg["message_id"])
        safe_note(st, chat, thread, uid, danger)
        bump(st, "safe")
        return
    if bad_words(st, msg, chat, uid, thread, msg.get("text") or msg.get("caption") or ""):
        return
    in_market = bool(tp.get("market")) and (thread in {tp.get(k) for k in ("market", "rent", "ride", "jobs", "masters", "util", "auto") if tp.get(k)}
                                            or bool(ad_kind(msg, tp)))        # an ad in General keeps its @contact: it is moved, not deleted
    text = (msg.get("text") or msg.get("caption") or "")
    ents = msg.get("entities") or msg.get("caption_entities") or []
    kinds = ("url", "text_link") if in_market else ("url", "text_link", "mention", "text_mention")
    has_link = any(e.get("type") in kinds and not OK_LINKS.fullmatch(e.get("url") or ent_text(text, e)) for e in ents)
    forwarded = bool(msg.get("forward_origin") or msg.get("forward_from_chat") or msg.get("forward_from"))
    rest = OK_LINKS.sub(" ", text)
    spam = SPAM.search(re.sub(r"@\w+", "", rest) if in_market else rest) or \
        not in_market and not msg.get("reply_to_message") and SPAM_PM.search(rest)
    letters = re.sub(r"[^A-Za-zА-Яа-яІіЇїЄєҐґ]", "", text)
    shouting = len(letters) > 25 and sum(c.isupper() for c in letters) / len(letters) > 0.7
    about_light = len(text) <= 200 and not has_link and not spam and bool(subs_in(text) or re.search(r"(?<!\w)(?:світл|свет)", text, re.I))
    shouting = shouting and not about_light          # «НЕМАЄ СВІТЛА НА ШУМЕНСЬКОМУ З РАНКУ»: older people write so, it is a report
    doc = (msg.get("document") or {}).get("file_name") or ""
    junk = (forwarded or msg.get("via_bot") or (msg.get("reply_markup") or {}).get("inline_keyboard") or msg.get("contact")
            or msg.get("story") or RISKY_FILE.search(doc) or len(text) > 1500 or shouting)
    u = g.setdefault(who(uid), {})
    u["m"] = [t for t in u.get("m", []) if now - t < 30] + [int(now)]
    key = hashlib.sha256(re.sub(r"\W+", "", text.lower()).encode()).hexdigest()[:12] if len(text) > 15 else ""
    u["d"] = [x for x in u.get("d", []) if now - x[1] < 7200]
    repeat = bool(key) and not about_light and any(k == key for k, _ in u["d"])
    if key:
        u["d"].append([key, int(now)])
    flood = len(u["m"]) > 6
    too_many_ads = False
    if in_market:
        u["k"] = [t for t in u.get("k", []) if now - t < 86400]
        too_many_ads = len(u["k"]) >= 3
        if not too_many_ads:
            u["k"].append(int(now))
    if not (junk or flood or repeat or too_many_ads or has_link or spam) and addr_off(st, msg, tp):
        bump(st, "msg")
        return
    if not (junk or flood or repeat or too_many_ads or has_link or spam):
        bump(st, "msg")                             # what stayed in the chat (city_week.py)
        try:
            auto_answer(st, msg)
        except Exception:  # noqa: BLE001
            pass
        if tp.get("ideas") and thread == tp["ideas"]:          # «🛠 Ідеї, побажання, помилки»: to the owner, and a 👍 so the person sees it was read
            bump(st, "ideas")
            try:
                forward_to_admins(msg, st, "🛠 тема «Ідеї, побажання, помилки»")
                api("setMessageReaction", chat_id=chat, message_id=msg["message_id"], reaction=[{"type": "emoji", "emoji": "👍"}])
            except Exception as e:  # noqa: BLE001
                print("bot: ideas topic", e)
        try:
            if not (move_ad(st, msg, tp) or market_check(st, msg, tp) or ut_reply(st, msg, tp) or master_tip(st, msg, tp) or busy_line(st, msg, tp) or auto_tip(st, msg, tp) or docs_tip(st, msg, tp) or pets_help(st, msg, tp) or light_info(st, msg, tp)
                    or (msg.get("message_thread_id") == tp.get("light") and not subs_in(msg.get("text") or "") and acc_faq(st, msg, tp))):
                move_light(st, msg, tp) or light_reply(st, msg, tp)
            accidents(st)
        except Exception as e:  # noqa: BLE001
            print("bot: light reply failed", e)
        return
    try_delete(chat, msg["message_id"])
    if (has_link or spam or forwarded) and not flood:
        safe_note(st, chat, thread, uid, "link")        # 30.12, the owner's choice: say why an ad or a link is gone
    u["s"] = [t for t in u.get("s", []) if now - t < 86400] + [int(now)]
    if (flood or len(u["s"]) >= 3) and u.get("r", 0) < now:   # third strike in a day (or a flood): read-only for a while
        until = int(now + (3600 if flood and len(u["s"]) < 3 else 86400))
        u["r"] = until
        try:
            api("restrictChatMember", chat_id=chat, user_id=uid, until_date=until,
                permissions={"can_send_messages": False, "can_send_audios": False, "can_send_documents": False,
                             "can_send_photos": False, "can_send_videos": False, "can_send_video_notes": False,
                             "can_send_voice_notes": False, "can_send_polls": False, "can_send_other_messages": False,
                             "can_add_web_page_previews": False})
            admin_panel.note(st, uid, "mute", until, (msg.get("from") or {}).get("first_name"), "спам")
        except Exception:  # noqa: BLE001
            pass


# ---------- the «Світло» topic of the neighbours' chat: answers and a live board ----------
LIGHT_ON = re.compile(r"(?:дали|дал[иа]|з.явил\w*|появил\w*|увімкнул\w*|включил\w*|повернул\w*)\s+(?:\w+\s+)?(?:світл|свет|електр)"
                      r"|(?:світл\w*|свет\w*)\s+(?:\w+\s+)?(?:дали|є\b|есть|з.явил|появил|увімкнул|включил|повернул)|\bє\s+світло|\bсвітло\s+є\b", re.I)
ONLIGHT = re.compile(ONLIGHT.pattern + "|" + LIGHT_ON.pattern + r"|^\W*(?:ура\W+)?(?:є\W+)?світло\W*$|^\W*(?:ура\W+)?дали(?:\s+вже)?\W*$", re.I)


STATE_WORDS = re.compile(r"[\s,.!;:-]+(?:немає|нема|нет|не\s*ма[єе]|без|дали|дал[иа]|є\b|есть|світл|свет|з\s*\d|с\s*\d|від\s*\d|вже|уже|досі|до\s+сих|зник|пропал|вимкн|відключ|отключ|включ|увімк).*$", re.I)


SUB_RE = re.compile(r"(?<![\d.,:])([1-6])\s*[.,_:]\s*([1-3])(?![\d.,:]?\d)")          # «5.2зникло», «5_2», «3:3», «4,3»
SUB_SP = re.compile(r"(?:^|\b(?:під)?черг[аиі]?\s*)([1-6])\s+([1-3])(?=\s*(?:$|[^\d\s.,:]|[.,:]\s*[^\W\d]))", re.I)  # «6 2 світла немає», «підчерга 6 2», «Підчерга 6 3,світла немає»


def subs_in(text):
    """Підчерги named in a chat message, as people really write them (27.12: «5.2зникло світло», «5_2 нет света», «6 2 світла
    немає», «3:3 без світла» got «не зміг визначити»). Times stay times: «з 16.30», «о 9:45» do not count."""
    t = re.sub(r"\b(?:з|с|о|об|до|від|после|після|в)\s*\d{1,2}\s*[.:,]\s*\d{2}\b", " ", re.sub(r"^\W+", "", text), flags=re.I)      # «.5.2 світла немає»
    found = [f"{a}.{b}" for a, b in SUB_RE.findall(t)] or [f"{a}.{b}" for a, b in SUB_SP.findall(t.strip())]
    return [x for x in dict.fromkeys(found) if x in subs()]


def addr_in(text, sentence=False):
    """An address inside «Кулика 114Є немає з 10-00» → {'sub','street','num'} or None (a house letter the file lacks: the number alone)."""
    try:
        import addr
    except Exception:  # noqa: BLE001
        return None
    part = STATE_WORDS.sub("", " " + text.strip()).strip(" ,.-")
    r = None
    if part and addr.looks_like_address(part):
        r = addr.find(part)
        if not r:
            m = re.match(r"^(.*?\D)\s*(\d+)\s*[а-яіїєґa-z]$", part, re.I)
            if m:
                r = addr.find(f"{m.group(1)} {m.group(2)}")
                if r:
                    r = dict(r, num=part[len(m.group(1)):].strip())
        r = r or addr.find_loose(part)                  # «Перекопьска 146», «на Перекопській 146», «Шкільний-2»
    if not r and sentence:
        r = addr.find_in_sentence(text)                 # «добрий день, у нас немає світла, Перекопська 146»
    return r


# 30.12: «У нас первый раз включили» was read as Персикова, «Это да, у людей» as Людвіка Заменгофа
NO_STREET = re.compile(r"(?<!\w)(?:[ву]\s+(?:нас|мене|меня|вас|них|людей|всіх|всех)|это|раз|первый|перший|уже|вже)(?!\w)", re.I)


# parts of the city that are not one street: «Таврический нет света» was answered with Таврійський lane and its 1.1
DISTRICT = re.compile(r"^(?:(?:на|у|в|по)\s+)?(?:(?:район\w*|мікрорайон\w*|микрорайон\w*)\s+)?(?:центр[іе]?|остр[оі]в\w*|таврик\w*|тавр[иі](?:йськ|ческ)\w*|шуменськ\w*|шуменск\w*|"
                      r"житлоселищ\w*|жилпос[её]л\w*|забалк\w*|північн\w*|северн\w*|хбк)(?:\s+(?:район\w*|мікрорайон\w*|микрорайон\w*))?$", re.I)


def street_hint(text):
    """A street with no house number in a chat message («Кулика світла немає»): → (text, [підчерги де вона є]) or None."""
    if NO_STREET.search(text):
        return None
    try:
        import addr
        part = STATE_WORDS.sub("", " " + text.strip()).strip(" ,.-")
        if DISTRICT.match(part):
            return None
        hits = addr.street_only(part)
    except Exception as e:  # noqa: BLE001
        print("bot: street hint failed", e)
        return None
    if not hits:
        return None
    places = []
    for r in hits:
        place = ("Херсон" if addr.CITYD.search(r["d"] or "Херсон") else r["d"]) + (f" ({r['d']})" if addr.CITYD.search(r["d"] or "") and not re.fullmatch(r"(м\.?\s*)?херсон", r["d"] or "", re.I) else "")
        k = f"{place} — {r['sub']}"
        if k not in places:
            places.append(k)
    body = (f"📍 <b>{html.escape(part)}</b> — напишіть ще <b>номер будинку</b>, наприклад «{html.escape(part)} 5», і я скажу вашу підчергу точно.\n\n"
            "У файлі Херсонобленерго ця вулиця є тут:\n" + "\n".join("• " + html.escape(x) for x in places[:6]) + ("\n…" if len(places) > 6 else ""))
    return body, part


def several_subs(text):
    """An address that the file has in two or more підчерги: name them and ask which one, «» when it is not so."""
    try:
        import addr
        for run, house in addr.sentence_candidates(text):
            a = f"{' '.join(run)} {house}"
            ss = list(dict.fromkeys(o[2] for o in addr.options(a)))
            if 2 <= len(ss) <= 4:
                return (f"📍 <b>{html.escape(a)}</b> у файлі Херсонобленерго записано в кількох підчергах: <b>{', '.join(ss)}</b>. "
                        "Ваша та, чиї години збігаються з вашими відключеннями. Напишіть її сюди, наприклад «" + ss[0] + "».")
    except Exception as e:  # noqa: BLE001
        print("bot: several subs failed", e)
    return ""


def react(msg, emoji):
    try:
        api("setMessageReaction", chat_id=msg["chat"]["id"], message_id=msg["message_id"], reaction=[{"type": "emoji", "emoji": emoji}])
    except Exception:  # noqa: BLE001
        pass


ACC_Q = re.compile(r"(?:що|шо|что|чо)\s+(?:так\w*\s+|означа\w*\s+|значить\s+|за\s+)?(?:ця\s+|эта\s+)?(?:авар|ава\b)|"
                   r"(?:яка|какая|какие|які)\s+(?:ще\s+|ещё\s+|еще\s+)?авар\w*\s*\?|авар\w*\s*[-—–]\s*(?:це|это)\s+що|"
                   r"(?:хто|кто)\s+(?:вимика|выключа|отключа|відключа)\w*|(?:ви|вы)\s+(?:обленерго|облэнерго)", re.I)
ACC_A = ("ℹ️ <b>Що таке аварійне відключення</b>\n\n"
         "Це відключення <b>не за графіком</b>: пошкодили мережу (обстріл, обрив, перевантаження в мороз) "
         "або Укренерго наказало терміново зменшити споживання. Тому точного часу, коли дадуть, часто не знає навіть обленерго.\n\n"
         "📞 Що зробити: залиште заявку — <b>1549</b> (цілодобово) або Херсонобленерго <b>(0552) 48-06-20</b>.\n"
         "✍️ Напишіть тут свою підчергу й «немає» — сусіди побачать, а сайт покаже аварію всім.\n\n"
         "<i>Ми — сусідський сервіс, не обленерго: світло не вимикаємо, а збираємо графік і повідомлення сусідів в одному місці.</i>")


def acc_faq(st, msg, tp):
    """«Что означает авария?», «какая авария?», «кто выключает?», «вы обленерго?» — one calm explanation, at most every 3 hours
    per topic (27.12: many people in the chat take the bot for Херсонобленерго and argue with it)."""
    text = (msg.get("text") or "").strip()
    if not text or len(text) > 400 or not ACC_Q.search(text):
        return False
    th = msg.get("message_thread_id")
    seen = st.setdefault("accq", {})
    if time.time() - seen.get(str(th), 0) < 3 * 3600:
        return False
    seen[str(th)] = int(time.time())
    params = dict(chat_id=msg["chat"]["id"], text=ACC_A, disable_notification=True,
                  reply_parameters={"message_id": msg["message_id"], "allow_sending_without_reply": True})
    if th:
        params["message_thread_id"] = th
    try:
        api("sendMessage", **params)
    except Exception as e:  # noqa: BLE001
        print("bot: acc faq", e)
    return True


# 29.12: what the bot read the wrong way round in the chat. «4.2 світло є чи нема?» — a question, not a report
ALT_Q = re.compile(r"(?<!\w)(?:є|есть)\s+(?:світло\s+|свет\s+)?(?:чи|или|або)\s+(?:ні|нет|нема\w*|не\s*ма[єе])(?!\w)|(?<!\w)(?:чи\s+є|есть\s+ли)(?!\w)", re.I)
ASKS_ON = re.compile(r"\?|^\W*(?:чи|коли|когда|де|где)(?!\w)|(?<!\w)(?:підкаж\w*|подскаж\w*|(?:хто|кто)\s+зна\w*|[ву]\s+кого)(?!\w)", re.I)
BACK_W = r"(?:дали|дал[аи]|включил\w*|увімкнул\w*|ввімкнул\w*|з.явил\w*|появил\w*|повернул\w*)(?!\w)"
# «не появился свет», «так і не дали»; not «не було, дали»
NOT_BACK = re.compile(r"(?<!\w)не\s+(?:(?!бул|был)\w+\s+)?" + BACK_W, re.I)
# «по графику есть а так нету», «має, але немає»; not «світло є, а води нема»
BUT_OFF = re.compile(r"(?<!\w)(?:є|есть|має|бути|быть)\W+(?:\w+\W+){0,2}?(?:а|але|но)\W+(?:(?!вод|газ|тепл|опален|отоплен|інтернет|интернет)\w+\W+){0,3}?"
                     r"(?:нема\w*|нету|нет|не\s*ма[єе])(?!\w)(?!\W+(?:вод|газ|тепл|опален|отоплен|інтернет|интернет))", re.I)


def still_off(text):
    """«5.1 не появился свет», «1.2 по графику есть, а так нету»: no light, although the words «появился» / «есть» are there."""
    if ALT_Q.search(text) or not (subs_in(text) or re.search(r"світл|свет|електр|струм", text, re.I)):
        return False
    m = None
    for m in NOT_BACK.finditer(text):
        pass
    return bool(m and not re.search(r"(?<!\w)" + BACK_W, text[m.end():], re.I) or BUT_OFF.search(text))


# 30.12: what people really wrote on 28–30.12 and the bot missed or read the wrong way round (test_words.py)
GLUED = re.compile(r"(?<![\d.,:])([1-6]\s*[.,_:]\s*[1-3])(?=[^\W\d_])")                       # «1.1немає», «4.1света пришла»
GLUED_B = re.compile(r"(?<=[а-яіїєґ])(?=[1-6][.,_:][1-3](?![\d.,:]?\d))", re.I)               # «інформаціі4.3», «света2.2»


# 31.12: «Слов нет. Праздник» was read as no light in a street «Слов»
NO_WORDS = re.compile(r"(?<!\w)(?:(?:слов|слів|сил|терпінн?я|терпения|совісті|совести|нерв[іо]в)\s+(?:вже\s+|уже\s+|просто\s+)?(?:нема\w*|нету|нет|не\s*ма[єе])|"
                      r"(?:нема\w*|нету|нет|не\s*ма[єе])\s+(?:вже\s+|уже\s+|просто\s+)?(?:слов|слів|сил|терпінн?я|терпения|совісті|совести|нерв[іо]в))(?!\w)", re.I)
# «3.3 света нет, сегодня включили в 8 00»: no light now, the second half is about the morning; not «немає з ночі, сьогодні дали»
TOLD = re.compile(r"(?:світл|свет)\w*\s+(?:нема\w*|нету|нет|не\s*ма[єе])\s*[,.;!]+\s*(?:сьогодні|сегодня|вчора|вчера|зранку|вранці|утром)\s+(?:\w+\s+){0,2}?"
                  r"(?:включил|увімкнул|ввімкнул|дали)\w*\s+(?:лише\s+|тільки\s+|только\s+|аж\s+)?(?:в|о|об|у)\s*\d", re.I)


# 01.01: «3.3+», «5.1 +» — there is light; «1.3 тоже минус» — none; «Наша очередь 4/2» was read as a house in Очеретовий
PLUS = re.compile(r"^(\W*(?:(?:під|под)?(?:черга|очередь)\s*)?[1-6]\s*[.,_:]\s*[1-3])\s*(?:(?:світло|свет|теж|тоже|також|вже|уже)\s*)*(?:\++|(?:плюс)(?!\w))\W*$", re.I)
MINUS_W = re.compile(r"^(\W*(?:(?:під|под)?(?:черга|очередь)\s*)?[1-6]\s*[.,_:]\s*[1-3])\s*(?:(?:теж|тоже|також|вже|уже)\s*)*(?:мінус|минус)\W*$", re.I)
SLASH = re.compile(r"(?:(?<=черга)|(?<=черги)|(?<=чергу)|(?<=черзі)|(?<=очередь)|(?<=очереди))\s*[-–:№]?\s*([1-6])\s*/\s*([1-3])(?![\d/])|"
                   r"^\W*([1-6])/([1-3])(?=\W*$|\s*[-+]|\s+(?:нема|нет|не\s*ма|є|есть|дали|без|світл|свет))", re.I)


def short_sub(text):
    """Short signs people use instead of words, in one spelling."""
    t = SLASH.sub(lambda m: f" {m[1] or m[3]}.{m[2] or m[4]} ", text or "")
    return MINUS_W.sub(r"\1 немає світла", PLUS.sub(r"\1 світло є", t)).strip() if t else t


def light_norm(text):
    """The same words in one spelling: glued підчерги apart, 💡 = світло, «виключили / вырубили / рубанули / откл» = відключили."""
    t = GLUED_B.sub(" ", GLUED.sub(r"\1 ", text or ""))
    t = short_sub(NO_WORDS.sub(" ", re.sub(r"💡+", " світло ", t)))
    t = re.sub(r"^(\W*[1-6]\s*[.,_:]\s*[1-3])\W+(?:[еeэ]|[єе]{2,})(?!\w)(\W*)$", r"\1 є\2", t, flags=re.I)      # 30.12: «2.2 е», «4.3 єєєє»
    t = re.sub(r"((?<!\w)(?:світло|свет)\s+(?:вже\s+|уже\s+)?)[еeэ](?!\w)|(?<!\w)[еeэ](?=\s+(?:світло|свет)(?!\w))", lambda m: (m.group(1) or "") + "є", t, flags=re.I)      # 02.01: «1,2 світло е.»
    t = re.sub(r"((?<!\w)(?:світло|свет)\s+)далі(\W*)$", r"\1дали\2", t, flags=re.I)                      # «5,2 світло далі...»
    t = re.sub(r"(?<!\w)(?:виключ|вируб|выруб)(?=[иі]л)|(?<!\w)рубан(?=ул)", "відключ", t, flags=re.I)
    t = re.sub(r"відключул", "відключил", t)
    t = re.sub(r"(?<!\w)(?:откл|выкл|викл|відкл)(?!\w)\.?", "відключили", t, flags=re.I)
    t = re.sub(r"(?<!\w)(?:нема{2,}\w*|немаэ|немае)(?!\w)", "немає", t, flags=re.I)
    t = re.sub(r"(?<!\w)(?:минус|мінус|н[иі])\s+(?=свет|світл)", "без ", t, flags=re.I)
    return t


# other people's light, not the writer's: «пишут, 5.2 есть свет», «не у всіх є світло», «в каком месте дали свет 2.1»
HEARSAY = re.compile(r"(?<!\w)(?:пиш[уе]\w*|каж[уе]\w*|сказал\w*|говор\w+|знайом\w*|знаком\w*|подруг\w*|интересно|цікаво|(?:в|у)\s+как(?:ом|их)|(?:в|у)\s+як(?:ому|их)|"
                     r"(?:не\s+)?[ву]\s+(?:всіх|всех|когось|кого-то|других|інших|соседей|сусідів)|деяким|некоторым|частково|частично)(?!\w)", re.I)
BUT_US = re.compile(r"(?<!\w)(?:крім|окрім|кроме)\s+(?:нас|мене|меня)(?!\w)", re.I)
NOT_LIGHT = re.compile(r"(?<!\w)(?:вод[аиуіы]|газ\w*|тепл[оа]|опаленн\w*|отоплен\w*|батаре\w*|[іи]нтернет\w*|зв.яз\w*|связ\w*)(?!\w)", re.I)
IS_LIGHT = re.compile(r"світл|свет|електр|струм", re.I)
EV_OFF = re.compile(r"(?<!\w)(?:немає|нема|нету|нет|не\s*ма[єе]|відсутн\w*|пропа(?:л\w*|в)|зник(?:л\w*)?|вимкнул\w*|відключил\w*|отключил\w*|выключил\w*|погас\w*|згасл\w*|без\s+(?:світл|свет)\w*|"
                    r"не\s*(?:вв?микал|включал)\w*|(?:і|и|й|так|ще|ещё|еще)\s+не\s*(?:було|было))(?!\w)", re.I)
EV_ON = re.compile(r"(?<!\w)(?:дали|дал[иа]|з.яви[лв]\w*|появил\w*|увімкнул\w*|ввімкнул\w*|включил\w*|повернул\w*|пришл[аои]|прийшл[оа]|"
                   r"(?:є|есть)(?=\W*$|\s*[!🥳🎉👍]|\s+(?:світл|свет|з\s|с\s|вже|уже|а\s|але\s|но\s))|(?<=світло )є|(?<=свет )есть)(?!\w)", re.I)
# «на 4 минуты дали», «дали на 2 години»: it was given and is gone again
A_WHILE = re.compile(r"(?<!\w)на\s*(?:\d+|дв[іае]|пару|кілька|полтора|пів)\s*(?:хв|мин|год|час)\w*|"
                     r"(?<!\w)дали\s+(?:всего\s+|тільки\s+|лише\s+|только\s+)?\d+\s*(?:хв|мин|год|час)\w*(?!\w|\s*(?:назад|тому))", re.I)
# «чому комусь в 23 дали, а нам ні» (31.12, written down as «світло є»)
NOT_US = re.compile(r"(?<!\w)(?:а|але|но)\s+(?:нам|[ув]\s+нас|ми|мы)\s+(?:\w+\s+)?(?:ні|нет|нема\w*|нету|не\s+(?:дали|включил\w*|увімкнул\w*|ввімкнул\w*))(?!\w)", re.I)
MINUS = re.compile(r"^\W*(?:(?:під)?черга\s*)?[1-6]\s*[.,_:]\s*[1-3]\s*(?:(?:світл|свет)\w*\s*)?[-–—]+\W*$", re.I)      # «6.1-», «4.2 -», «4.3 Света -»


def light_state(text, in_light):
    """(off, on) that a message reports; (False, False) — a question or nothing clear: better no record than a wrong one.
    The last thing said wins: «дали и выключили через 5 минут» — no light, «не було добу, дали» — there is light."""
    text = light_norm(text)
    if ALT_Q.search(text) or re.search(r"(?<!\w)[ву]\s+одних(?!\w)", text, re.I):
        return False, False
    named = bool(subs_in(text))
    if in_light and MINUS.match(text) or named and BUT_US.search(text) and EV_ON.search(text):
        return True, False
    if still_off(text) or TOLD.search(text) or EV_ON.search(text) and NOT_US.search(text) and not NOT_LIGHT.search(text) and (named or in_light):
        return True, False
    off, on = bool(NOLIGHT.search(text)), bool(LIGHT_ON.search(text))
    ons = [m.start() for m in EV_ON.finditer(text) if not re.match(r"\s*(?:вод|газ|тепл|граф)", text[m.end():], re.I)
           and not re.search(r"(?:вод|газ|тепл|опален|отоплен|граф|[іи]нтернет)\w*\s+(?:\w+\s+)?$", text[:m.start()], re.I)]
    offs = [m.start() for m in EV_OFF.finditer(text) if not re.match(r"\s*(?:вод|газ|тепл|опален|отоплен|граф|відключ|отключ|[іи]нтернет)", text[m.end():], re.I)
            and not re.search(r"(?:вод|газ|тепл|опален|отоплен|[іи]нтернет)\w*\s+$", text[:m.start()], re.I)]
    if in_light and not off and not on and (IS_LIGHT.search(text) or not NOT_LIGHT.search(text)):
        off, on = bool(offs), bool(ons)     # in this topic «Кулика 114 немає з 10-00» / «дали о 12» is about light
    if (off or on) and ons and offs:
        off = offs[-1] > ons[-1] or bool(A_WHILE.search(text))
        on = not off
    hs = HEARSAY.search(text)
    if on and not off and hs and named and re.search(r"(?<!\w)(?:нема\w*|нет|нету)(?!\w)", text[:hs.start()], re.I) and not NOT_LIGHT.search(text) and "?" not in text:
        return True, False                  # 01.01: «3.1 ще немає, а пишуть вже є» — their own word is «немає»
    if on and (ASKS_ON.search(text) or hs or A_WHILE.search(text)):
        on = False                          # «3.1 дали світло?» asks, «пишут, 5.2 есть свет» retells: neither is a report
    if off and not named and WHOSE.search(text):
        off = False                         # «Який час у вас немає світла?» — a question to a neighbour
    return off, on


SAME_HERE = re.compile(r"^\W*(?:(?:і|и|а|у|в|на|нас|черг\w*|підчерг\w*|очеред\w*)\W+)*[1-6][.,][1-3]\W+(?:(?:так\s*(?:же|само|ж)|теж|тоже|також|также|аналогічно|аналогично)(?!\w)\W*)+$", re.I)
WHOSE = re.compile(r"(?<!\w)[ву]\s+(?:вас|тебе|тебя|кого|яких|каких)(?!\w)[^?]*\?|(?:світло|свет)\s+(?:или|чи|або)\s+(?:нет|ні|нема)|"
                   r"^\W*(?:давно|довго|тоже|теж|также|також)\s+(?:нема\w*|нет)\W*\?|[ву]\s+(?:каких|яких)\s+(?:черг|очеред)", re.I)
WHERE_Q = re.compile(r"\?|(?<!\w)(?:де|где|коли|когда|чому|почему|чи\s+буде|чекати|ждать|дайте|включите|увімкніть|ввімкніть)(?!\w)", re.I)
# the chat asks about the whole city: «Так в місті світло дали чи ні?», «есть где-то свет или нет?», «у каких очередей сейчас нет света»
CITY_CHAT = re.compile(r"(?=.*(?:світл|свет))(?=.*(?:\?|напиш|дай\s+стат|не\s+могу\s+понять|не\s+зрозум)).*(?<!\w)(?:в\s+місті|у\s+місті|в\s+городе|(?:где|де|хоч|у\s+кого|в\s+кого)[\s-]*(?:то|небудь|нибудь|сь)?|(?:в|у)\s+(?:каких|яких|других|інших))(?!\w)", re.I | re.S)

# 30.12, 17:00, the whole region went dark: «Хоть где есть свет», «Где свет есть» in the general talk got no answer
ANYWHERE = re.compile(r"^\W*(?=.*(?<!\w)(?:є|есть)(?!\w))(?:(?:а|ну|хоть|хоч|люди|сусіди|соседи|скажіть|скажите)\W+)*(?:где|де)\W+(?:(?:сейчас|зараз|то|небудь|нибудь|хоть|хоч|є|есть)\W+)*"
                      r"(?:свет|світло)(?:\W+(?:є|есть|зараз|сейчас))*\W*$", re.I)
# news about other places («Миколаївщина, Херсонщина… без світла», «Днепр, часть без света») is not somebody's own report
ELSEWHERE = re.compile(r"(?<!\w)(?:[а-яіїєґ]+щин[аиіоу]\w*|област\w*|дн[іе]про?[іе]?|днепр[еа]?|миколаїв|миколаєв[іа]|николаев[еа]?|одес[аіеу]|ки[їе]в[іеа]?|харк[іо]в[іеа]?|"
                       r"по\s+(?:всій\s+)?(?:україні|країні)|по\s+(?:всей\s+)?(?:украине|стране)|(?:пол|пів)[\s-]*(?:стран|країн|украин|україн)\w*|"
                       r"(?:все|усе|весь)\s+(?:місто|город)|мегапол\w*|(?:в|у|по)\s+(?:всьому\s+|усьому\s+)?місті|(?:в|по)\s+(?:всем\s+)?городе)(?!\w)", re.I)


def city_chat_text(st, now=None):
    """One short answer about every підчерга: what is off now by the schedule / ХМВА and what the neighbours wrote in the last hour."""
    planned, off, on, part, maybe_ = [], [], [], [], []
    for sb in subs():
        k = sched_now(sb, now) if now else sched_now(sb)
        a, b = live_users(st, sb, now.timestamp() if now else None)
        if split_sub(st, sb, now.timestamp() if now else None):
            part.append(sb)
        elif len(b) > len(a):
            on.append(sb)
        elif a:
            off.append(sb)
        if k[0] in ("ann", "sched"):
            (maybe_ if k[0] == "sched" and ann_wait(now) else planned).append(f"{sb} до {k[2]}")
    return ("💡 <b>Світло в місті зараз</b>\n"
            + ("⚡ Оголошено аварійні відключення: графік зараз може не діяти.\n" if AB_NOW.get("why") == "official" else "")
            + (f"❔ За графіком світла може не бути (ХМВА на сьогодні ще не оголошувала): {', '.join(maybe_)}\n" if maybe_ else
               f"🔌 Вимкнено за графіком чи оголошенням: {', '.join(planned)}\n" if planned else
               "" if AB_NOW.get("why") == "official" else "🔌 За графіком і оголошеннями зараз відключень немає.\n")
            + (f"😔 Сусіди пишуть, що немає: {', '.join(off)}\n" if off else "")
            + (f"💡 Сусіди пишуть, що є: {', '.join(on)}\n" if on else "")
            + (f"⚠️ Не в усіх будинках однаково: {', '.join(part)}\n" if part else "")
            + ("" if off or on or part else "👥 За останню годину сусіди ще нічого не писали.\n")
            + "Повніше — у закріпленому повідомленні вгорі теми «Світло».")


# 01.01: «5,2 коли відключать» asks when light goes off, not when it comes back
WHEN_OFF_Q = re.compile(r"(?<!\w)(?:коли|когда|(?:о\s+котрій|во\s+сколько|в\s+скільки))\s+(?:[\w.,]+\s+){0,4}?(?:від?ключать|від?ключатимуть|вимкнуть|вимикатимуть|вирублять|отключат|отключать|выключат|выключать|вырубят|"
                        r"не\s+буде|не\s+будет|(?:буде|будет|наступне|следующее)\s+(?:відключ|вимкн|отключ|выключ)\w*)(?!\w)", re.I)


def sub_line(st, sb, text=""):
    """The answer about one підчерга when nobody reported anything. 30.12: «6.2 має бути світло» to people asking «де світло 6.2?»
    while 30 neighbours wrote «немає» made them angry — say what the neighbours write and who knows more."""
    k = sched_now(sb)
    if k[0] not in ("on", "maybe"):
        return sched_line(sb)
    if split_sub(st, sb):
        return sched_line(sb)                       # the caller adds split_line
    n, there = len(live_users(st, sb)[0]), len(live_users(st, sb)[1])
    w = why_dark(sb, st=st)
    if w[0] == "early" and (n > there or re.search(r"раніше|раньше", text, re.I)):
        return why_text(w).rstrip(".")
    if WHEN_OFF_Q.search(text) and n <= there and w[0] in ("", "official", "early"):
        if w[0] != "official":
            return sched_line(sb)
        nxt = f"ХМВА оголосила наступне відключення о <b>{k[1]}</b>" if k[0] == "on" and k[2] == "ann" else f"за графіком наступне можливе о <b>{k[1]}</b>" if k[0] == "on" and k[1] else \
            f"за графіком можуть вимкнути до <b>{k[2]}</b>" if k[0] == "maybe" else "наступного відключення не оголошували"
        return f"{nxt}. Але зараз <b>аварійні відключення в Херсоні</b>, графік може не діяти (офіційне повідомлення {ab_when(AB_NOW)})"
    if w[0] == "official" and (n > there or WHERE_Q.search(text)):
        return why_text(w).rstrip(".")
    if n >= 2 and n > there and w[0] in ("late", "after"):       # 31.12, 21:08: «схоже на аварію» eight minutes after the end
        return (f"відключення мало закінчитися о <b>{w[1]}</b>, але <b>{neigh(n)}</b> написали, що світла ще немає. "
                + ("Часто вмикають із затримкою 15–40 хвилин. Не буде й за годину — телефонуйте <b>1549</b>" if w[0] == "late" else
                   "Коли дадуть, знає лише Херсонобленерго: <b>1549</b> або <b>(0552) 48-06-20</b>"))
    if n >= 2 and n > there and k[0] == "maybe":
        return may_off(st, sb, k).rstrip(".")
    if n >= 2 and n > there:
        return (f"за графіком світло мало б бути, але за годину <b>{neigh(n)}</b> написали, що його немає — схоже на аварію. "
                "Коли дадуть, знає лише Херсонобленерго: <b>1549</b> або <b>(0552) 48-06-20</b>")
    if WHERE_Q.search(text):
        if w[0] == "late":
            return f"відключення закінчилося о <b>{w[1]}</b>. Часто вмикають із затримкою 15–40 хвилин. Не буде й за годину — телефонуйте <b>1549</b>"
        return (sched_line(sb) + f". Немає? Напишіть «{sb} немає» — побачать сусіди й сайт. Аварійна: <b>1549</b>")
    return sched_line(sb)


# 30.12, chosen by the owner: «нема», «дали» after an earlier «5.1 нет света». Only words that name no other place («на Північному нема»,
# «у мами дали» are not about the writer's own home)
OWN_WORDS = re.compile(r"^(?:\W|\d|(?:світл[оа]|свет[аоу]?|електр\w*|немає|нема|нету|нет|не|має|мае|дали|дал[аи]|є|есть|вже|уже|ще|ещё|еще|знову|знов|опять|снова|досі|так|і|и|й|"
                       r"у|в|нас|мене|меня|його|его|тільки|только|що|что|щойно|зараз|сейчас|до|сих|пір|пор|ура|нарешті|наконец|теж|тоже|також|також|з|с|о|об|год\w*|час\w*|хв\w*|мин\w*|доб\w*|сут\w*|"
                       r"без|зникл\w*|пропал\w*|вимкнул\w*|відключил\w*|отключил\w*|выключил\w*|включил\w*|увімкнул\w*|ввімкнул\w*|з.яви[вл]\w*|появил\w*|погас\w*)(?!\w))+$", re.I)
CS_KEEP, CS_CLASH = 30 * 86400, 7 * 86400


def remember_sub(st, h, sub):
    """The підчерга of the person's own report in the chat: {person: {підчерга: when}}. Encrypted in bot.json (PRIVATE), 30 days."""
    cs, now = st.setdefault("cs", {}), int(time.time())
    cs[h] = dict(sorted({**cs.get(h, {}), sub: now}.items(), key=lambda kv: kv[1])[-3:])
    for k in [k for k, v in cs.items() if now - max(v.values()) > CS_KEEP]:
        cs.pop(k)


def own_sub(st, h):
    """The remembered підчерга, «» when there is none or the person lately wrote about two (their own and their mother's): then ask."""
    now = time.time()
    v = sorted(((t, sb) for sb, t in ((st.get("cs") or {}).get(h) or {}).items() if now - t < CS_KEEP and sb in subs()), reverse=True)
    return "" if not v or len(v) > 1 and now - v[1][0] < CS_CLASH else v[0][1]


BARE_SUB = re.compile(r"^\W*(?:(?:під)?черга\s*|(?:под)?очередь\s*)?[1-6]\s*[.,]\s*[1-3]\W*$", re.I)


def bare_ask(text):
    """Only a підчерга or only an address: the greeting in the general talk promises an answer to that (30.12: «5.3», «Святих Кирила і Мефодія 23» got none)."""
    if BARE_SUB.match(text):
        return True
    try:
        import addr
        return len(text) <= 60 and addr.looks_like_address(text) and bool((addr.find(text) or {}).get("num"))
    except Exception:  # noqa: BLE001
        return False


def village_sub(text):
    """«Чорнобаївка дали світло»: every street of the village is in one підчерга — that підчерга, else «»."""
    try:
        import addr
        v = addr.village(STATE_WORDS.sub("", " " + text.strip()).strip(" ,.-!"))
        ss = {x["sub"] for x in v[2]} if v and not v[1] else set()
        return ss.pop() if len(ss) == 1 else ""
    except Exception as e:  # noqa: BLE001
        print("bot: village in the chat", type(e).__name__)
        return ""


def said_no(st, msg, h):
    """«Ні» in reply to the bot's «записали, що світло є» (31.12): → the підчерга, whose report turns into «немає»; else «»."""
    rt = msg.get("reply_to_message") or {}
    if not (rt.get("from") or {}).get("is_bot") or "записали, що світло є" not in (rt.get("text") or "") or \
            not re.match(r"^\W*(?:ні|нет|не|неправда|неправильно|не\s*ма[єе]|нема\w*|нету)(?:\W+(?:нема\w*|не\s*ма[єе]|нет|нету|світла|света))*\W*$", msg.get("text") or "", re.I):
        return ""
    sub = (st.get("lrm") or {}).get(str(rt.get("message_id"))) or ""
    mine = [r for r in st.get("reports") or [] if r["u"] == h and r["s"] == sub and time.time() - r["t"] < 3600]
    return sub if mine and not mine[-1]["off"] else ""


YESTERDAY = re.compile(r"^\W*(?:[1-6][.,][1-3]\W+)?(?:поза)?(?:вчора|вчера)(?!\w)", re.I)


def light_reply(st, msg, tp):
    """A neighbour wrote about light in the chat: answer under the message — their підчерга, what the schedule says,
    how many neighbours report the same. Light reports count for the site, like the ones sent to the bot."""
    text = (msg.get("text") or "").strip()
    thread = msg.get("message_thread_id")
    uid = (msg.get("from") or {}).get("id")
    if not text or len(text) > 300 or not uid or text.startswith("/"):
        return False
    if YESTERDAY.match(text) and not light_state(text, True)[0] and not WHERE_Q.search(text):
        return False                        # 01.01: «вчора 4.2 з 18 по 21, вкл в 20.40» is a story, not a question about now
    in_light = bool(tp.get("light")) and thread == tp.get("light")
    named = subs_in(light_norm(text))
    # «6.2 немає», «5.3 дали» in the general talk mean light too; in the other topics (water, ads…) only plain words about light count
    near = in_light or bool(named) and thread in (None, tp.get("general"), tp.get("talk"), tp.get("news"))
    off, on = light_state(text, near)
    if near and len(named) == 1 and not off and not on and SAME_HERE.match(light_norm(text)):
        # «6.3 без світла з 16:20» — «3,3 так же»: the same as in the words it answers
        off, on = light_state(((msg.get("reply_to_message") or {}).get("text") or "")[:300], True)
    wrong = said_no(st, msg, who(uid)) if in_light and not named else ""
    if wrong:
        named, off, on = [wrong], True, False
    pending_key = f"{thread}:{who(uid)}"
    pending = (st.get("gpend") or {}).get(pending_key)
    pending_used = bool(wrong)
    was = (st.get("csw") or {}).get(who(uid))       # [підчерга, off, when]: answered from memory a moment ago
    if was and in_light and len(named) == 1 and named[0] != was[0] and time.time() - was[2] < 15 * 60:
        # «Якщо зараз інша — напишіть її»: they did. The report moves to that підчерга, the old one is forgotten
        st["reports"] = [x for x in st["reports"] if not (x["u"] == who(uid) and x["s"] == was[0])]
        (st.get("cs") or {}).pop(who(uid), None)
        st["csw"].pop(who(uid), None)
        if not off and not on and not WHERE_Q.search(text):
            off, on = was[1], not was[1]
        pending_used = True
    elif in_light and not off and not on and pending:
        if time.time() - pending.get("t", 0) <= 15 * 60:
            follow_subs = subs_in(text)
            follow_addr = None if follow_subs else addr_in(text, sentence=True)
            if follow_subs or follow_addr:
                off = bool(pending.get("off", True))
                on = not off
                pending_used = True
        else:
            (st.get("gpend") or {}).pop(pending_key, None)
    anywhere = not named and (in_light or thread in (None, tp.get("general"), tp.get("talk"))) and bool(ANYWHERE.search(text))
    rt = msg.get("reply_to_message") or {}      # an answer to a neighbour's words (a reply to the topic's first message is not one)
    to_neighbour = bool(rt) and rt.get("message_id") != thread and not (rt.get("from") or {}).get("is_bot")
    bare = thread in (None, tp.get("general")) and not to_neighbour and bare_ask(text)
    if not in_light and not off and not anywhere and not bare and not (near and (on or WHERE_Q.search(text))):      # «4.2 де світло?» in the general talk — answered too
        return False
    g = st.setdefault("grp", {}).setdefault(who(uid), {})
    mem = own_sub(st, who(uid)) if not named and in_light and not to_neighbour and (off or on) and "?" not in text and OWN_WORDS.match(light_norm(text)) else ""
    # «Где свет 3.1?» — «Его нет» a minute later is news, unless the same was just written down
    fresh = bool(mem) and not any(x["u"] == who(uid) and x["s"] == mem and x["off"] == bool(off) and time.time() - x["t"] < 600 for x in st["reports"])
    if time.time() - g.get("lr", 0) < 90 and not pending_used and not fresh:  # a requested address/subqueue is the same exchange, not a repeat
        return False
    sm = named
    r = None if sm or ELSEWHERE.search(text) else addr_in(text, sentence=True)      # «пол страны без света, 10 городов» was read as an address
    use = list(dict.fromkeys(sm or ([r["sub"]] if r else [])))[:3]
    if not use and in_light and (off or on) and not to_neighbour:
        use = [x for x in [village_sub(text)] if x]
    site_q = ""
    ab_lr_flag = False
    if mem and not use:
        use = [mem]
        st["csw"] = {k: v for k, v in (st.get("csw") or {}).items() if time.time() - v[2] < 15 * 60}
        st["csw"][who(uid)] = [mem, bool(off), int(time.time())]
    if not use and not to_neighbour and (anywhere or in_light and not (off and not re.search(r"\?|дай\s+стат", text)) and CITY_CHAT.search(text)):
        if time.time() - st.get("cq_t", 0) < 1800:           # one such answer in half an hour: the pinned board says the same
            return False
        st["cq_t"] = g["lr"] = int(time.time())
        api("sendMessage", chat_id=msg["chat"]["id"], text=city_chat_text(st), disable_notification=True, **thr_kw(thread),
            reply_parameters={"message_id": msg["message_id"], "allow_sending_without_reply": True})
        bump(st, "grp")
        return True
    if not use:
        if not (off or on) or not in_light or ELSEWHERE.search(text):
            return False
        try:
            import addr
            tr_ = addr.sentence_candidates(text)
            if tr_ and not addr.find_in_sentence(text):                       # an address-like phrase, but not in the file
                note_miss(st, (msg.get("from") or {}).get("id"), " ".join(tr_[0][0]), text)
        except Exception:  # noqa: BLE001
            pass
        sh = street_hint(text)
        if sh:                                    # only a street: say where it is in the file and ask for the number
            body, site_q = sh
        else:
            # 29.12: «Ну есть момент», «дали минуту назад» in a talk between neighbours got the «Прикро…» lecture: ask only when
            # the message is plainly about light, or is just a few words («на Північному нема»)
            if not (NOLIGHT.search(text) or LIGHT_ON.search(text) or still_off(text)
                    or (off and len(re.findall(r"\w+", text)) <= 4)):
                return False
            several = several_subs(text)
            if several and not to_neighbour:                   # «Ушакова 62 весь день нет света»: the address is there, but in two підчерги
                api("sendMessage", chat_id=msg["chat"]["id"], text=several, disable_notification=True, message_thread_id=thread,
                    reply_parameters={"message_id": msg["message_id"], "allow_sending_without_reply": True})
                g["lr"] = int(time.time())
                st.setdefault("gpend", {})[pending_key] = {"t": int(time.time()), "off": bool(off)}
                bump(st, "grp")
                return True
            if to_neighbour:                                   # «У вас есть?» — «Нет»: two neighbours talk, the bot keeps out
                return False
            if time.time() - g.get("nf", 0) < 6 * 3600:        # asked once already today: no second lecture, just «seen»
                g["lr"] = int(time.time())
                react(msg, "👀")
                return True
            g["nf"] = int(time.time())
            body = (("💡 Добре, що світло є! Щоб сусіди побачили, де саме, допишіть" if on else "😔 Прикро. Щоб сусіди побачили, де немає світла, допишіть") + " <b>підчергу</b> (наприклад «4.3»).\n"
                    "Не знаєте підчергу? Натисніть «Графік на сайті» нижче або напишіть адресу мені в особисті. У чаті номер будинку краще не писати.")
    else:
        lines = []
        if r:
            lines.append(f"📍 <b>{html.escape(r['street'])}</b> — підчерга <b>{r['sub']}</b>")
        for sb in use:
            if off or on:
                add_report(st, uid, sb, off)
                if len(use) == 1:
                    remember_sub(st, who(uid), sb)
            k = sched_now(sb)
            n = count_off(st, sb)
            head = "" if r else f"<b>Підчерга {sb}</b>: "
            known = why_text(why_dark(sb, st=st)) if off else ""      # switched off early, or not given back yet: not an accident
            if off:
                why = (known if known else
                       f"ХМВА оголосила відключення до <b>{k[2]}</b>." if k[0] == "ann" else
                       f"зараз відключення за графіком — до <b>{k[2]}</b>." if k[0] == "sched" else
                       may_off(st, sb, k) if k[0] == "maybe" else
                       "😔 світла немає, хоча за графіком мало б бути — схоже на <b>аварійне відключення</b>.\n"
                       "📞 Залиште заявку: <b>1549</b> або <b>(0552) 48-06-20</b> — що більше заявок, то швидше бачать масштаб.")
                lines.append(f"🔌 {head}{why}" + (f"\n👥 Без світла в {sb} — так написали {neigh(n)}" if n > 1 else ""))
            elif on:
                lines.append(f"💡 {head}записали, що світло є. " + ((f"ХМВА оголосила наступне відключення — о {k[1]}." if k[2] == "ann" else
                                                                       f"Наступне можливе за графіком — о {k[1]}.") if k[0] == "on" and k[1] else ""))
            else:
                lines.append(f"🗓 {head}{sub_line(st, sb, text)}.")
            if split_line(st, sb):
                lines.append(split_line(st, sb))
        body = "\n".join(lines)
        if off and AB_NOW.get("why") == "official":
            # 27.12 night: official emergency outage — «ХМВА не оголошувала, схоже на аварію» for every підчерга is
            # nonsense. One short reply in half an hour (02.01, the owner's yes; it was 2 hours), then only ✍ (the report is counted all the same)
            g["lr"] = int(time.time())
            if time.time() - st.get("ab_lr", 0) < 1800:
                react(msg, "✍")
                bump(st, "grp")
                return True
            st["ab_lr"] = int(time.time())
            ab_lr_flag = True
            on_note = ""
            try:
                on_s = ab_on_subs(st, datetime.datetime.now(KYIV))
                if on_s:
                    on_note = f" Подекуди сусіди вже пишуть, що світло є ({', '.join(on_s[:4])})."
            except Exception:  # noqa: BLE001
                pass
            body = (f"⚡ <b>Зараз аварійні відключення в Херсоні</b> — графік може не діяти (офіційне повідомлення {ab_when(AB_NOW)}). "
                    f"Ваше повідомлення записали 👍{on_note}\nЩо відомо — у закріпленому повідомленні «💡 Світло зараз» вгорі теми.\n\n✍ означає, що ваше повідомлення враховано.")
        lrb = st.setdefault("lrb", {})
        prev = lrb.get(use[0]) if len(use) == 1 and not r and not ab_lr_flag else None
        if prev and time.time() - prev.get("t", 0) < 1200 and prev.get("off") == bool(off) and prev.get("th") == thread:
            g["lr"] = int(time.time())
            react(msg, "✍")                                # 27.12: 278 near-identical answers a week — noise people got angry at
            try:
                api("editMessageText", chat_id=msg["chat"]["id"], message_id=prev["mid"], text=body,
                    reply_markup=prev.get("kb"))
            except Exception:  # noqa: BLE001
                pass                                       # same text («message is not modified») — fine
            bump(st, "grp")
            return True
    if mem:
        body += f"\n<i>Підчергу {mem} пам’ятаю з ваших попередніх повідомлень. Якщо зараз інша — напишіть її.</i>"
    g["lr"] = int(time.time())
    q = use[0] if use else ""
    qs = q or site_q
    kb = {"inline_keyboard": [[{"text": "🗓 Мій графік", "url": SITE + (f"?q={urllib.parse.quote(qs)}" if qs else "")},
                               {"text": "🔔 Сповіщення", "url": "https://t.me/svitlokherson_bot?start=" + (f"sub_{q.replace('.', '_')}" if q else "pidpys")}]]}
    try:
        params = dict(chat_id=msg["chat"]["id"], text=body, reply_markup=kb, disable_notification=True,
                      reply_parameters={"message_id": msg["message_id"], "allow_sending_without_reply": True})
        if thread:
            params["message_thread_id"] = thread
        r_ = api("sendMessage", **params)
        if ab_lr_flag and isinstance(r_, dict) and r_.get("message_id"):
            old = st.get("ab_lr_msg") or []                # every such reply of this accident gets «вже завершився» at its end
            st["ab_lr_msg"] = ((old if isinstance(old, list) else [old]) + [{"chat": msg["chat"]["id"], "mid": r_["message_id"], "t": int(time.time()), "txt": body, "kb": kb}])[-12:]
        if pending_used and isinstance(r_, dict) and r_.get("message_id"):
            (st.get("gpend") or {}).pop(pending_key, None)
        if not use and in_light and (off or on) and isinstance(r_, dict) and r_.get("message_id"):
            gpend = st.setdefault("gpend", {})
            t_now = int(time.time())
            for key_, value_ in list(gpend.items()):
                if t_now - value_.get("t", 0) > 15 * 60:
                    gpend.pop(key_, None)
            gpend[pending_key] = {"t": t_now, "off": bool(off)}
        if use and len(use) == 1 and not r and isinstance(r_, dict) and r_.get("message_id") and (off or on):
            lrb = st.setdefault("lrb", {})
            lrb[use[0]] = {"mid": r_["message_id"], "t": int(time.time()), "off": bool(off), "th": thread, "kb": kb, "src": msg["message_id"]}
            for k_ in [k_ for k_, v in lrb.items() if time.time() - v.get("t", 0) > 7200]:
                lrb.pop(k_, None)
        lrm = st.setdefault("lrm", {})
        if use:
            lrm[str(msg["message_id"])] = use[0]
            if isinstance(r_, dict) and r_.get("message_id"):
                lrm[str(r_["message_id"])] = use[0]
            for k_ in list(lrm)[:-300]:
                lrm.pop(k_, None)
    except Exception as e:  # noqa: BLE001
        print("bot: light reply failed", e)
    if use and (off or on):
        st["lb_dirty"] = 1
    bump(st, "grp")
    return True


def bump(st, key, n=1):
    """Counters of the week — numbers only (no texts of people: the repository is public). Used for the owner's Monday summary
    and for the Sunday post in the channel."""
    wk = st.setdefault("wk", {})
    w = datetime.datetime.now(KYIV).strftime("%G-W%V")
    if wk.get("w") != w:
        if wk.get("w"):
            st["wkp"] = dict(wk)                  # the finished week
        wk.clear()
        wk["w"] = w
    wk[key] = wk.get(key, 0) + n


AUTO_NAMES = {"prompt": "питання/опитування дня", "cq": "«Питання дня» в «Балачках»", "greet": "привітання нових",
              "cv": "«мають дати світло — у вас є?»", "acc": "«схоже на аварію»", "big": "велика аварія — пост у каналі", "bigfix": "уточнення до поста про аварію (було за графіком)"}


def auto_mark(st, kind, mid, thread=None):
    """A bot post in the chat that asks people something: remember it, so their answers can be counted (numbers only)."""
    if not mid:
        return
    am = st.setdefault("amid", {})
    am[str(mid)] = [kind, int(time.time()), thread]
    for k in sorted(am, key=lambda x: am[x][1])[:-60]:
        am.pop(k, None)


def auto_answer(st, msg):
    """A chat message that answers one of those posts: a reply to it, or (for the questions of the day) any message in the same
    topic within 3 hours after it. One count per message."""
    am = st.get("amid") or {}
    r = str(((msg.get("reply_to_message") or {}).get("message_id")) or "")
    if r in am and r != str(msg.get("message_thread_id")):
        bump(st, "ar_" + am[r][0])
        return am[r][0]
    th, t = msg.get("message_thread_id"), time.time()
    for k, (kind, t0, thr) in am.items():
        if kind in ("prompt", "cq") and thr and th == thr and 0 < t - t0 < 3 * 3600:
            bump(st, "ar_" + kind)
            return kind
    return None


def week_counters(st, now, finished):
    """The counters of the current week (finished=False) or of the last finished one (finished=True)."""
    cur = now.strftime("%G-W%V")
    wk, prev = st.get("wk") or {}, st.get("wkp") or {}
    if finished:
        return dict(prev if wk.get("w") == cur else wk)
    return dict(wk) if wk.get("w") == cur else {}


# Sunday date → «what is new» in the weekly post instead of the usual donation words, once a month. Every text is shown to the owner
# first; no entry for a Sunday = the usual ending. The first one approved 30.12.2026.
WHATS_NEW = {
    "2027-01-03": ("🔧 <b>Що нового в «Світло Херсон»</b>\n"
                   "• пошук краще розуміє назви вулиць і сіл\n"
                   "• години без світла на телефоні — одразу у відповіді\n"
                   "• бот відповідає і тоді, коли розсилає нагадування\n\n"
                   "Далі — ще точніший пошук і менше помилок. Якщо хочете допомогти розвитку — {a}підтримайте</a>, скільки не шкода 💛\n"
                   "Немає змоги? Надішліть графік сусідові, це теж допомога."),
}


def weekly_channel(st, now=None):
    """Sunday evening — one short post in the channel: what the bot and the site did this week (numbers) and a quiet word about donations."""
    now = now or datetime.datetime.now(KYIV)
    w = now.strftime("%G-W%V")
    if now.weekday() != 6 or not 19 <= now.hour < 22 or st.get("wc_w") == w or st.get("auto_off") or not channel_name():
        return
    st["wc_w"] = w
    c = week_counters(st, now, False)
    if c.get("ans", 0) + c.get("rep", 0) + c.get("grp", 0) < 30:          # too few to be worth a post
        return
    rows = [("🔎 Підказок підчерги й графіка за адресою", c.get("ans", 0)),
            ("🔌 Повідомлень «немає світла» від сусідів — так видно, де аварія", c.get("rep", 0)),
            ("⚠️ Разом знайшли аварій", c.get("acc", 0) if STATS_ON else 0)]
    text = ("📊 <b>Підсумки тижня</b>\n\n" + "\n".join(f"{t}: <b>{n}</b>" for t, n in rows if n) + _light_week(st, now) + week_facts_text(st, now) +
            "\n\n" + (WHATS_NEW[d].replace("{a}", f'<a href="{jar_link(DN_CHAN)}">') if (d := now.date().isoformat()) in WHATS_NEW
                      else sunday_ask(now, DN_CHAN, c.get("ans", 0))))
    to_channel(text, silent=True)
    st["posts"] = (st.get("posts", []) + POSTS)[-20:]
    POSTS.clear()


def week_facts_text(st, now=None):
    """For the Sunday post: how the schedule came true this week, by черга, from what neighbours wrote."""
    if not STATS_ON:
        return ""
    try:
        f = facts(st, now)
    except Exception:  # noqa: BLE001
        return ""
    by = {}
    for sub, e in f.items():
        q = by.setdefault(sub.split(".")[0], {"n": 0, "ok": 0, "late": 0, "lm": [], "acc": 0})
        q["n"] += e["n"]
        q["ok"] += e["on"] + e["early"]
        q["late"] += e["late"]
        q["acc"] += e["acc"]
        if e["lm"]:
            q["lm"].append(e["lm"])
    lines = []
    for qn in sorted(by, key=lambda x: int(x) if x.isdigit() else 99):
        q = by[qn]
        if q["n"] < 3 and not q["acc"]:
            continue
        bits = [f"вчасно {q['ok']} з {q['n']}"] if q["n"] >= 3 else []
        if q["late"] and q["lm"]:
            bits.append(f"запізнювались ≈ на {round(sum(q['lm']) / len(q['lm']) / 5) * 5} хв")
        if q["acc"]:
            bits.append(f"аварій {q['acc']}")
        lines.append(f"• Черга <b>{qn}</b>: " + ", ".join(bits))
    if not lines:
        return ""
    return ("\n\n🕰 <b>Як справджувався графік</b> (коли дали світло — зі слів сусідів у чаті й боті):\n" + "\n".join(lines) +
            "\n<i>Що більше сусідів пишуть «світло є / немає», то точніше.</i>")


def seen_person(st, uid, now=None):
    """How many different people wrote to the bot this week — a number only: the code changes every week, nothing to link."""
    if not uid or uid in admins():
        return
    w = (now or datetime.datetime.now(KYIV)).strftime("%G-W%V")
    u = st.get("wku") or {}
    if u.get("w") != w:
        if u.get("w"):
            st["wkup"] = {"w": u["w"], "n": len(u.get("h", []))}      # the finished week: just the number
        u = st["wku"] = {"w": w, "h": []}
    h = who_in(uid, "wk" + w)
    if h not in u["h"] and len(u["h"]) < 5000:
        u["h"].append(h)


def auto_week(c):
    """The bot's own posts in the chat this week and how many people answered each kind — to see what is noise."""
    rows = []
    for k, nm in AUTO_NAMES.items():
        n, a = c.get("ap_" + k, 0), c.get("ar_" + k, 0)
        if n:
            rows.append(f"• {nm}: постів <b>{n}</b>, відповідей <b>{a}</b>" + ("  ← ніхто не відповів" if not a and n >= 3 and k != "greet" else ""))
    return ("\n\n🤖 <b>Автоматичні пости в чаті</b> (чи відповідають люди):\n" + "\n".join(rows) +
            "\n<i>Якщо щось кілька тижнів без відповідей — напишіть, вимкну.</i>") if rows else ""


def watch_week(st, c):
    """What to watch after the changes of December: ideas from people, the asks for support and the channel."""
    rows = [("🛠 Повідомлень у темі «Ідеї, побажання, помилки»", c.get("ideas", 0)),
            ("💛 Місячне прохання в ранковому графіку", c.get("mask", 0)),
            ("💡 Прохання після «світло дали»", c.get("ds_light", 0) + c.get("joy", 0)),
            ("❤️ «Підтримати»: меню або /donate", c.get("dt_menu", 0)),
            ("❤️ «Підтримати» в довідці", c.get("dt_help", 0)),
            ("❤️ «Подякувати» під адресою", c.get("dt_addr", 0)),
            ("❤️ «Подякувати» в особистому тижні", c.get("dt_week", 0)),
            ("❤️ Старі кнопки", c.get("dt_old", 0)),
            ("📣 Запрошено в канал (один раз кожного)", c.get("chi", 0))]
    rows = [f"{t}: <b>{n}</b>" for t, n in rows if n]
    tip = ("\n<i>Хто заплатив — видно в банці за коментарем: «" + DN_LIGHT + "» або «" + DN_MORN + "».</i>"
           if c.get("mask") or c.get("ds_light") or c.get("joy") else "")
    return ("\n\n👀 <b>Спостерігаємо</b>\n" + "\n".join(rows) + tip) if rows else ""


UNK_KEEP = 150


def note_unknown(st, text):
    """A message the bot did not understand, for the owner's Sunday list: no name, numbers, links or @; nothing about the war is kept.
    Waits encrypted in bot.json (PRIVATE) and is erased once sent."""
    import news
    if news.DANGER.search(text):
        return
    t = re.sub(r"https?://\S+|www\.\S+|\S+@\S+|@\w+", "", text)
    t = re.sub(r"\+?\d[\d\s()-]{4,}\d", "…", t)
    t = re.sub(r"\s+", " ", re.sub(r"(?<!\d[.,])\b\d+\s*[а-яіїєґА-ЯІЇЄҐ]?\b(?![.,]\d)", "…", t)).strip()[:140]
    if len(re.sub(r"\W", "", t)) >= 3:
        st["unkq"] = (st.get("unkq") or [])[1 - UNK_KEEP:] + [t]


def unknown_week(st, now=None):
    """Sunday from 20:00, to the owner only: what people asked and the bot did not understand, the most frequent first."""
    now = now or datetime.datetime.now(KYIV)
    w, q = now.strftime("%G-W%V"), st.get("unkq") or []
    if now.weekday() != 6 or now.hour < 20 or st.get("uq_w") == w or not admins():
        return
    st["uq_w"] = w
    if not q:
        return
    by = {}
    for t in q:
        by.setdefault(re.sub(r"\W+", " ", t.lower()).strip(), []).append(t)
    rows = sorted(by.values(), key=lambda v: -len(v))
    text = "🤔 <b>Чого бот не зрозумів за тиждень</b>\nБез імен, телефонів і номерів будинків.\n"
    for n, v in enumerate(rows):
        line = f"\n• {html.escape(v[0])}" + (f" <b>×{len(v)}</b>" if len(v) > 1 else "")
        if len(text) + len(line) > 3700:
            text += f"\n\n…і ще {len(rows) - n}"
            break
        text += line
    sent = False
    for a in admins():
        try:
            api("sendMessage", chat_id=a, text=text, disable_notification=True)
            sent = True
        except Exception as e:  # noqa: BLE001
            print("bot: unknown week failed", e)
    if sent:
        st.pop("unkq", None)
    else:
        st.pop("uq_w", None)                 # try again in two minutes


def weekly_owner(st, now=None):
    """Sunday from 20:00 — to the owner, quietly: the week in numbers (people, answers, not found, «Подякувати», problems).
    How many subscribers there are and what they read is the next message: growth.py."""
    now = now or datetime.datetime.now(KYIV)
    w = now.strftime("%G-W%V")
    if now.weekday() != 6 or now.hour < 20 or st.get("wo_w") == w or not admins():
        return
    st["wo_w"] = w
    c = week_counters(st, now, False)
    ppl = len((st.get("wku") or {}).get("h", [])) if (st.get("wku") or {}).get("w") == w else 0
    houses = sum(1 for k in (st.get("hv") or {}) if house_hint(st, k))
    probs = []
    if st.get("inl_err"):
        probs.append("пошук у чатах через @бота — " + str(st["inl_err"])[:80])
    rows = [("👥 Людей писали боту", ppl), ("🔎 Відповідей за адресою", c.get("ans", 0)),
            ("🔌 Повідомлень «немає світла»", c.get("rep", 0)), ("⚠️ Виявлено аварій", c.get("acc", 0)),
            ("💬 Відповідей у чаті сусідів", c.get("grp", 0)), ("💡 «Напишіть, коли дадуть світло»", c.get("bk", 0)),
            ("✋ Сусіди підказали підчергу будинку", c.get("hv", 0)), ("🛡 Прибрано в чаті (небезпечне, аудіо)", c.get("safe", 0)),
            ("🎤 Голосові й файли боту (не пересилались)", c.get("media", 0)), ("❤️ Натиснули «Подякувати»", c.get("don", 0)), ("☕ Запропонували пригостити кавою, коли дали світло", c.get("joy", 0))]
    text = ("📊 <b>Тиждень у цифрах</b>\n\n" + "\n".join(f"{t}: <b>{n}</b>" for t, n in rows if n) +
            (f"\n\n🏠 Будинків, яких немає у файлі, але сусіди підказали підчергу: <b>{houses}</b>" if houses else "") +
            (f"\n\n🔍 Адрес не знайшов: <b>{c['nf']}</b> — вони в цьому чаті з міткою #адреса_не_визначена." if c.get("nf") else "") +
            (f"\n🤔 Не зрозумів: <b>{c['unk']}</b> — мітка #незрозуміло." if c.get("unk") else "") +
            feedback.week(c) + auto_week(c) + watch_week(st, c) +
            ("\n\n⚙️ <b>Збої:</b> " + "; ".join(probs) if probs else "\n\n⚙️ Збоїв не було — сайт і бот працюють самі."))
    for a in admins():
        try:
            api("sendMessage", chat_id=a, text=text, disable_notification=True)
        except Exception as e:  # noqa: BLE001
            print("bot: weekly owner failed", e)

ACC_MIN = 4                 # this many neighbours without light against the schedule = «схоже на аварію»
INFO = re.compile(r"аварі|ремонт|бригад|обіця|дадуть|дали\s+о|кабел|трансформатор|підстанц|сказали|сказал|кажуть|пошкодж|обрив|авари|обещ|ремонт", re.I)


def _msgs(n):
    return "повідомлення" if n % 10 in (1, 2, 3, 4) and n % 100 not in (11, 12, 13, 14) else "повідомлень"


def neigh(n):
    """Words, never a number: «один сусід», «кілька сусідів», «багато сусідів» (01.01, the owner's choice: how many people wrote is not shown to anybody)."""
    return "один сусід" if n == 1 else "кілька сусідів" if n < 5 else "багато сусідів"


def near_time(hm):
    """«17:08» → «близько 17:00»: the minute when neighbours saw the light change is not shown."""
    try:
        h, m = map(int, hm.split(":"))
    except (AttributeError, ValueError):
        return hm
    q = (h * 60 + m + 15) // 30 * 30 % 1440
    return f"близько {q // 60:02d}:{q % 60:02d}"


def rough(off, on):
    """The numbers for the public file: steps 0, 1, 2, 5, 10 that answer every question of the site and the bot as the real ones do
    (2+, 5+, 10+, more than the other side, more than twice as many), but do not say how many people wrote."""
    st_ = lambda n: max(x for x in (0, 1, 2, 5, 10) if x <= n)  # noqa: E731
    if off == on:
        return st_(off), st_(on)
    a, b = max(off, on), min(off, on)
    a_, b_ = st_(a), st_(b)
    if a > 2 * b:
        b_ = min(b_, (a_ - 1) // 2)
    else:
        b_ = max((a_ + 1) // 2, min(b_, a_ - 1))
    return (a_, b_) if off > on else (b_, a_)


def month_ask(e, now, ask=True):
    """ask=False: only count the help — before an outage or during an accident nobody is asked for money (30.12.2026).
    Once a month, to someone the bot really helped (4+ reminders or morning messages this month): one honest line with
    their own number and ready amounts. Not to someone who pressed «Підтримати» in the last 60 days."""
    mk = now.strftime("%Y-%m")
    if e.get("cm") != mk:
        e["cm"], e["cn"] = mk, 0
    e["cn"] = e.get("cn", 0) + 1
    if not ask or e.get("ak") == mk or e["cn"] < 4 or now.day < 5 or time.time() - e.get("dn", 0) < 60 * 86400:
        return "", []
    e["ak"] = mk
    n = e["cn"]
    return (f"\n\n💛 <i>Цього місяця я вже {n} {_times(n)} нагадав вам про світло. Бот і сайт — без реклами, їх робить Херсонець "
            "у вільний час. Якщо допомагають — підтримайте, хоч 20 ₴.</i>"), [dn_amounts(DN_MORN)]


def channel_invite(st, e, uid, now):
    """Once ever, to a subscriber who is not in the channel yet: one line + a button in a message they get anyway
    (not together with the monthly «Підтримати» line, not at night)."""
    name = channel_name()
    if e.get("chi") or not name or not 8 <= now.hour < 21:
        return "", []
    try:
        m = api("getChatMember", chat_id="@" + name, user_id=uid)
        if (m or {}).get("status") in ("member", "administrator", "creator"):
            e["chi"] = 1                          # already reads it
            return "", []
    except Exception:  # noqa: BLE001
        return "", []
    e["chi"] = 1
    bump(st, "chi")
    return ("\n\n📣 <i>Короткі новини про світло, воду й транспорт — у нашому каналі. Без звуку й без спаму.</i>",
            [[{"text": "📣 Канал «Світло Херсон»", "url": f"https://t.me/{name}"}]])


def tell_subs(st, sub, text, joy=False):
    """A quiet message to everyone subscribed to this підчерга (they got the accident alert — they should get its ending too).
    joy=True — the light is back: ready amounts under the message, at most once in 7 days per person."""
    for h, e in list((st.get("sb") or {}).items()):
        if sub in e.get("s", []):
            uid = _dec(e.get("c", ""))
            if uid:
                show = joy and time.time() - e.get("dl", 0) > 7 * 86400
                try:
                    mass_send(st, h, e.get("c", ""), disable_notification=True,
                        text=(f"{label(st, h, sub)}\n" if label(st, h, sub) else "") + text + ("\n\n💛 Бот допоміг? Можна подякувати, скільки не шкода:" if show else ""),
                        **({"reply_markup": {"inline_keyboard": [dn_amounts(DN_LIGHT)]}} if show else {}))
                    if show:
                        e["dl"] = int(time.time())
                        bump(st, "ds_light")
                except Exception:  # noqa: BLE001
                    pass


def many_text(ss, af):
    """One post in the chat about several підчерги; af: {підчерга: «18:00»} for those whose announced outage ended and light did not come back."""
    late, acc = {}, [x for x in ss if not af.get(x)]
    for x in ss:
        if af.get(x):
            late.setdefault(af[x], []).append(x)
    out = [f"⚠️ <b>Світло не повернули після {t}: {', '.join(l)}</b> — так пишуть сусіди." for t, l in sorted(late.items())]
    if acc:
        out.append(f"⚠️ <b>Схоже на аварію{' одразу в кількох підчергах' if len(acc) > 1 else ''}: {', '.join(acc)}</b>\nСусіди повідомили, що світла немає, "
                   "хоча ХМВА відключення не оголошувала.")
    return "\n".join(out) + "\n\n📞 Аварійна Херсонобленерго: (0552) 48-06-20"


def accidents(st, now=None):
    """Many neighbours of one підчерга report no light while the schedule says there should be: say it once in the
    «Світло» topic (and quietly to that підчерга's subscribers); when they report light again — say that too."""
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    acc = st.setdefault("acc", {})
    t = time.time()
    accq = st.setdefault("accq", {})           # without light in an official accident, no post of their own: {підчерга: since}
    for sub in subs():
        if (acc.get(sub) or {}).get("mid") and not acc[sub].get("end") or t - accq.get(sub, t) > 12 * 3600:
            accq.pop(sub, None)                # its own alert gets its own ending below
        elif AB_NOW.get("why") == "official" and sub not in accq and sched_now(sub, now)[0] != "ann" and len(off_since(st, sub, now)) >= ACC_MIN:
            accq[sub] = int(t)
        elif sub in accq and sched_now(sub, now)[0] != "ann" and back_sure(st, sub, now, accq[sub]):
            accq.pop(sub)                      # 02.01.2027: who was told of the accident only by the red post never heard that the light is back
            tell_subs(st, sub, f"💡 <b>У вашій підчерзі {sub}</b> сусіди повідомляють, що світло дали. Дякуємо всім, хто повідомляв!", joy=True)
            st["lb_dirty"] = 1
        a = acc.get(sub)
        if a and t - a.get("t", 0) > 6 * 3600:
            acc.pop(sub, None)
            a = None
        n = count_off(st, sub)
        if n >= ACC_MIN and len(live_users(st, sub, web=False)[0]) < 2:
            n = 0                              # site taps alone never post to the chat or message people
        k = sched_now(sub, now)
        late = ended_recently(sub, now)
        # within the schedule window ХМВА may announce late: wait until it has run for half an hour
        early_maybe = k[0] == "maybe" and (now.hour * 60 + now.minute - _iv(k[1], k[2])[0]) % 1440 < 30
        quiet = AB_NOW.get("why") == "official" or not 7 <= now.hour < 22   # 27.12: the city is dark anyway / night — no «схоже на аварію»
        if not quiet and not (a and a.get("mid")) and n >= ACC_MIN and len(off_since(st, sub, now)) >= ACC_MIN and (not TRUTH or off_fresh(st, sub, now)) and k[0] in ("on", "maybe") and not late and not early_maybe and not near_off(k, now):
            af = why_dark(sub, now, st)[1]            # 31.12: «ХМВА відключення не оголошувала» about 1.3, announced until 21:00 and not given back
            if af:
                text = f"⚠️ <b>{sub}: світло не повернули після {af}</b> — так написали {neigh(n)}.\n\n"
            elif k[0] == "maybe":
                text = f"🔌 <b>{sub}: світла немає</b> — {neigh(n)} повідомили. {cap(may_off(st, sub, k))}"
            else:
                text = f"⚠️ <b>{sub}: схоже на аварію</b> — {neigh(n)} повідомили, що світла немає, хоча ХМВА відключення не оголошувала.\n\n"
            text += "" if k[0] == "maybe" and not af else "📞 Аварійна Херсонобленерго: (0552) 48-06-20"
            a = acc.setdefault(sub, {"t": int(t)})
            a.update(t=int(t), n=n, at=f"{now:%H:%M}", af=af)
            bump(st, "acc")
            if not by_plan(st, sub, k):                # in the schedule's hours it is no accident for the week's numbers
                st.setdefault("fx", {}).setdefault("acc", []).append([now.date().isoformat(), sub])
            one = st.get("accm") or {}
            if one.get("mid") and k[0] == "on" and t - one["t"] < 1800 and sub not in one["s"]:
                # 30.12: ten posts in three minutes when the whole city went dark — one post now, with every підчерга in it
                one["s"], one["t"] = sorted(one["s"] + [sub]), int(t)
                one["af"] = {**(one.get("af") or {}), **({sub: af} if af else {})}
                try:
                    api("editMessageText", chat_id=chat, message_id=one["mid"],
                        text=many_text(one["s"], one["af"]))
                    a["mid"] = one["mid"]
                    (st.get("lrm") or {}).pop(str(one["mid"]), None)          # a reply to it is about no single підчерга
                except Exception as e:  # noqa: BLE001
                    print("bot: accident post edit failed", str(e)[:80])      # deleted by hand: a new one
                    st.pop("accm")
            if tp.get("light") and chat and not st.get("auto_off") and not a.get("mid"):
                try:
                    a["mid"] = api("sendMessage", chat_id=chat, message_thread_id=tp["light"], text=text, disable_notification=True)["message_id"]
                    auto_mark(st, "acc", a["mid"])
                    bump(st, "ap_acc")
                    st.setdefault("lrm", {})[str(a["mid"])] = sub
                    if k[0] == "on":
                        st["accm"] = {"mid": a["mid"], "t": int(t), "s": [sub], "af": {sub: af} if af else {}}
                except Exception as e:  # noqa: BLE001
                    print("bot: accident post failed", e)
            for h, e in list((st.get("sb") or {}).items()):
                if sub in e.get("s", []):
                    uid = _dec(e.get("c", ""))
                    if uid:
                        try:
                            mass_send(st, h, e.get("c", ""), disable_notification=True,
                                text=f"🔌 <b>У вашій підчерзі {named(st, h, sub)} немає світла</b>: {neigh(n)} повідомили. {cap(may_off(st, sub, k))}" if k[0] == "maybe" and not af else
                                     (f"⚠️ <b>У вашій підчерзі {named(st, h, sub)} світло не повернули після {af}</b>: так написали {neigh(n)}.\n\n" if af else
                                      f"⚠️ <b>У вашій підчерзі {named(st, h, sub)} схоже на аварію</b>: {neigh(n)} повідомили, що світла немає не за графіком.\n\n") +
                                     "📞 Аварійна Херсонобленерго: (0552) 48-06-20",
                                reply_markup={"inline_keyboard": [[{"text": "💡 Світло є", "callback_data": f"on_{sub}"},
                                                                   {"text": "🔌 Теж немає", "callback_data": f"off_{sub}"}]]})
                        except Exception:  # noqa: BLE001
                            pass
            st["lb_dirty"] = 1
        elif a and a.get("mid") and not a.get("end") and k[0] == "ann":
            # ХМВА announced it after all: a planned outage, not an accident
            a["end"] = f"{now:%H:%M}"
            planned = ("Але світла не було ще до цього — так писали сусіди." if before_window(k, a.get("t"), now)
                       else "Отже, це планове відключення, не аварія.")
            if tp.get("light") and chat:
                try:
                    api("sendMessage", chat_id=chat, message_thread_id=tp["light"], disable_notification=True,
                        text=f"📢 <b>{sub}</b>: ХМВА оголосила відключення з {k[1]} до {k[2]}. {planned}",
                        reply_parameters={"message_id": a["mid"], "allow_sending_without_reply": True})
                except Exception as e:  # noqa: BLE001
                    print("bot: accident explained failed", e)
            tell_subs(st, sub, f"📢 <b>У вашій підчерзі {sub}</b> ХМВА оголосила відключення з {k[1]} до {k[2]}. {planned} "
                               f"Світло мають дати орієнтовно о <b>{k[2]}</b>.")
            st["lb_dirty"] = 1
        elif a and a.get("mid") and not a.get("end"):
            a["n"] = max(a.get("n", 0), n)         # the evening summary said «4 сусіди» (the first count) about an accident of fifteen
            open_ = k[0] in ("on", "maybe")
            ons = {r["u"] for r in st["reports"] if r["s"] == sub and not r["off"] and r["t"] >= a["t"]}
            if (open_ and back_sure(st, sub, now, a["t"]) if TRUTH else len(ons) >= 2 and n <= 1) or (n == 0 and t - a["t"] > 3 * 3600):
                a["end"] = f"{now:%H:%M}"
                ons = ons if not TRUTH or open_ and back_sure(st, sub, now, a["t"]) else ()      # it just went quiet: nobody confirmed the light
                if ons and TRUTH:
                    a["end"] = back_time(st, sub, now, a["t"])
                if ons and tp.get("light") and chat:
                    try:
                        api("sendMessage", chat_id=chat, message_thread_id=tp["light"], disable_notification=True,
                            text=f"💡 <b>{sub}</b>: сусіди повідомляють, що світло дали. Дякуємо всім, хто писав!",
                            reply_parameters={"message_id": a["mid"], "allow_sending_without_reply": True})
                    except Exception as e:  # noqa: BLE001
                        print("bot: accident end failed", e)
                if ons:
                    tell_subs(st, sub, f"💡 <b>У вашій підчерзі {sub}</b> сусіди повідомляють, що світло дали. Дякуємо всім, хто повідомляв!",
                              joy=True)        # the moment of relief: one tap, the sum is filled in
                day = st.get("day") or {}
                if day.get("d") == now.date().isoformat():
                    day.setdefault("acc", []).append([sub, ("учора " if a["t"] < now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp() else "") + a.get("at", ""), a["end"] if ons else "", a.get("n", 0), a.get("af", "")])      # "": it only went quiet
                st["lb_dirty"] = 1


def early_back(st, now=None):
    """The schedule or ХМВА says «no light now», but two neighbours of the підчерга say «світло є» and nobody later says «немає»:
    tell the chat once per outage, quietly; three or more — the subscribers of this підчерга too."""
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    if not tp.get("light") or not chat or st.get("auto_off"):
        return
    seen = st.setdefault("early", {})
    for sub in subs():
        k = sched_now(sub, now)
        if k[0] not in ("ann", "sched"):
            continue
        on = early_on(st, sub, k, now)
        if not on:
            continue
        key = f"{sub}|{k[1]}|{now.date().isoformat()}"
        if key in seen:
            continue
        seen[key] = 1
        # not «закінчилось раніше»: 31.12 nobody in 4.3 had written «немає» at all, perhaps the light was never switched off
        text = (f"💡 <b>{sub}</b>: сусіди пишуть, що світло <b>є</b>, хоча "
                f"{'ХМВА оголосила відключення' if k[0] == 'ann' else 'за графіком мало б бути відключення'} до {k[2]}.")
        try:
            api("sendMessage", chat_id=chat, message_thread_id=tp["light"], text=text, disable_notification=True)
        except Exception as e:  # noqa: BLE001
            print("bot: early back failed", e)
        if on >= 3:
            tell_subs(st, sub, text)
        st["lb_dirty"] = 1
    for k_ in list(seen)[:-80]:
        seen.pop(k_, None)


MARKET_URL = "https://t.me/svitlo_kherson_chat/10"
BUSY_LINE = re.compile(r"(?=.*(?:аварійн|аварийн|обленерго|облэнерго|1549|48-?06|диспетчер)).*(?:не\s+(?:берут|беруть|отвеча|відповіда|набира|связи|зв.язк|можу\s+(?:до|на)|могу\s+(?:до|на))|"
                       r"(?:до|на)(?:дзвон|звон)\w*\s+(?:неможлив|невозможн|не\s)|не\s+(?:до|на)(?:дзв|зв)|зайнят|занят[оа]|(?:нет|немає|нема)\s+(?:связи|зв.язк))", re.I | re.S)
BUSY_TXT = ("📞 <b>Не додзвонитися?</b> Коли аварія велика, лінії перевантажені. Спробуйте ще раз за кілька хвилин або інший номер:\n"
            "• <b>1549</b> — лінія «Струм», цілодобово\n• <b>(0552) 48-06-20</b> і <b>(0552) 48-06-06</b> — Херсонобленерго")


def busy_line(st, msg, tp):
    """30.12, a big accident: «На аварійне не связи, даже не набирается» — the other numbers, once in 3 hours for the chat."""
    text = (msg.get("text") or "").strip()
    if msg.get("message_thread_id") not in (None, tp.get("light"), tp.get("general"), tp.get("talk")) or not text or len(text) > 300 or not BUSY_LINE.search(text):
        return False
    if time.time() - st.get("busy_t", 0) < 3 * 3600:
        return False
    st["busy_t"] = int(time.time())
    api("sendMessage", chat_id=msg["chat"]["id"], **thr_kw(msg.get("message_thread_id")), text=BUSY_TXT, disable_notification=True,
        reply_parameters={"message_id": msg["message_id"], "allow_sending_without_reply": True})
    return True


# 30.12, about 150 ordinary questions were typed to the bot: these went to the owner although the bot has the answer
PLAIN = (
    ("ogo", re.compile(r"^\W*(?:хочу\s+|як\s+|как\s+|можна\s+|можно\s+)?(?:(?:дати|подати|додати|дать|подать|добавить|розмістити|разместить)\s+)?(?:оголошенн\w*|объявлени\w*)\W*$|"
                       r"^\W*(?:продам|продаю|віддам|отдам)\s+[^\W\d]", re.I)),
    ("market", re.compile(r"^\W*(?:куплю|обміняю|обменяю|здам|сдам|сдаю|здаю|зніму|сниму|оренда|аренда)(?!\w)", re.I)),
    ("jobs", re.compile(r"^\W*(?:вакансі[їія]|вакансии|вакансия|пошук\s+роботи|поиск\s+работы|(?:шукаю|ищу|потрібна|нужна)\s+(?:роботу|работу|робота|работа))(?!\w)", re.I)),
    ("tr", re.compile(r"(?<!\w)(?:маршрутк\w*|тролейбус\w*|троллейбус\w*)(?!\w)", re.I)),
    ("rate", re.compile(r"^\W*(?:(?:який|какой|сьогодні|сегодня)\s+)*курс(?:\s+(?:долар|доллар|[єе]вро|валют|нбу)\w*)*\W*$", re.I)),
)


def ask_addr_sub(st, uid, chat, head=""):
    """«Сповіщення» for a person whose підчерга we do not know: the address first, the 18 numbers only for those who know theirs"""
    pd = st.setdefault("psub", {})
    pd[who(uid)] = int(time.time())
    for k in list(pd)[:-300]:
        pd.pop(k, None)
    api("sendMessage", chat_id=chat, text=head + "🔔 <b>Напишу вам, коли оголосять відключення</b>\n\nНапишіть свою адресу, наприклад «Перекопська 146».",
        reply_markup={"inline_keyboard": [[{"text": "🔢 Я знаю свою підчергу", "callback_data": "pk_sub"}]]})


def city_ask(st, text):
    try:
        import cityask
        return cityask.answer(st, text, datetime.datetime.now(KYIV))
    except Exception as e:  # noqa: BLE001
        print("bot: city question", type(e).__name__)
        return None


def plain_answer(st, msg, chat, uid, text):
    """A question whose answer the bot already has in another place: open that place. True — answered."""
    if not text or len(text) > 200 or text.startswith("/"):
        return False
    kind = next((k for k, rx in PLAIN if rx.search(text)), None)
    if kind == "ogo" and notices.ON:
        notices.private(st, dict(msg, text="/start ogo"))
    elif kind == "market":
        api("sendMessage", chat_id=chat, text="🛒 <b>Оренда, «куплю», обмін, попутки</b>\n\nНапишіть про це в чаті сусідів, у темі «Оголошення»: що потрібно, район, ціна. "
            "Без адреси й телефону: домовляйтеся в особистих. Не платіть наперед.", reply_markup=feedback.add("market", {"inline_keyboard": [[{"text": "🛒 Тема «Оголошення»", "url": MARKET_URL}]]}))
    elif kind in ("jobs", "tr"):
        citymenu.show(st, uid, chat, kind)
    elif kind == "rate":
        try:
            r = json.loads((ROOT / "rates.json").read_text(encoding="utf-8"))
            n = lambda v: f"{v:.2f}".replace(".", ",")  # noqa: E731
            api("sendMessage", chat_id=chat, text=f"💵 <b>Курс НБУ на {r['date']}</b>\nДолар: {n(r['usd'])} ₴\nЄвро: {n(r['eur'])} ₴", reply_markup=feedback.add("rate"))
        except Exception as e:  # noqa: BLE001
            print("bot: rates answer", type(e).__name__)
            return False
    elif BUSY_LINE.search(text) and not NOLIGHT.search(text):
        api("sendMessage", chat_id=chat, text=BUSY_TXT, reply_markup=feedback.add("busy"))
    else:
        return False
    bump(st, "ans")
    return True


def light_info(st, msg, tp):
    """A neighbour shares what they learnt («дзвонила, сказали що аварійне»): 👍 the message.
    30.12: its words are not repeated in the pinned board any more — they can tell what was hit and when it will be mended."""
    if msg.get("message_thread_id") != tp.get("light"):
        return False
    text = (msg.get("text") or "").strip()
    if not text or len(text) > 300 or "?" in text or not INFO.search(text):   # 29.12: «А как это работает?..» was shown as news
        return False
    rt = (msg.get("reply_to_message") or {}).get("message_id")
    lrm = st.get("lrm") or {}
    sub = lrm.get(str(rt)) if rt else None
    if not sub:
        sm = subs_in(text)
        sub = sm[0] if sm else None
    if not sub:
        return False
    ((st.get("acc") or {}).get(sub) or {}).pop("info", None)       # words kept by the earlier version
    try:
        api("setMessageReaction", chat_id=msg["chat"]["id"], message_id=msg["message_id"], reaction=[{"type": "emoji", "emoji": "👍"}])
    except Exception:  # noqa: BLE001
        pass
    st["lb_dirty"] = 1
    return True


def evening_summary(st, now=None):
    """At 21:00 one short post in «Світло»: the day's accidents, tomorrow's ХМВА announcements, thanks — and one quiet donate line."""
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    today = now.date().isoformat()
    if st.get("auto_off") or not tp.get("light") or not chat or not 21 <= now.hour < 22 or st.get("eve_d") == today:
        return
    st["eve_d"] = today
    day = st.get("day") if (st.get("day") or {}).get("d") == today else {}
    lines = [f"🌙 <b>Підсумок дня — {_day(now.date())}</b>", ""]
    accs = day.get("acc") or []
    for sb, a in (st.get("acc") or {}).items():
        if a.get("mid") and not a.get("end"):
            accs.append([sb, a.get("at", ""), "досі", a.get("n", 0), a.get("af", "")])
    late = [x for x in accs if len(x) > 4 and x[4]]          # announced, but light came back later than promised: not an accident «з 18:40»
    accs = [x[:4] for x in accs if x not in late]
    if late:
        lines.append("⏳ <b>Світло не повернули вчасно (пишуть сусіди):</b>")
        lines += [f"• <b>{sb}</b> — мали дати о {af}, " + ("досі немає" if e == "досі" else f"дали {near_time(e)}" if e else "коли дали — не писали") +
                  (f" ({neigh(n)})" if n else "") for sb, _, e, n, af in late]
    if accs:
        lines.append("⚠️ <b>Аварії за повідомленнями сусідів:</b>")
        # 01.01: an accident of 31.12, 21:30 that went quiet after midnight was «з 21:30» in the summary sent at 21:00
        hm = lambda f: (f.split() or [""])[-1]  # noqa: E731
        lines += [f"• <b>{sb}</b> — з {hm(near_time(hm(f)))}{' учора' if f.startswith('учора') else ''}" + ("" if e else ",") + " " + ("і досі" if e == "досі" else (f"до {near_time(e).split()[-1]}" if near_time(e) != near_time(hm(f)) else "недовго") if e else "далі нових повідомлень не було") + (f" ({neigh(n)})" if n else "") for sb, f, e, n in accs]
    elif not late:
        lines.append("✅ Аварій не за графіком сусіди сьогодні не помічали.")
    nj = _news()
    tomorrow = []
    if nj.get("date") == today:
        for p in (nj.get("next") or {}).get("posts", []):
            for it in p.get("items") or []:
                if it.get("subs") and it.get("from"):
                    tomorrow.append(("✅ скасовано: " if p.get("cancel") else "🔌 ") + f"<b>{', '.join(it['subs'])}</b> — з {it['from']} до {it['to']}")
    lines += ["", "📆 <b>Завтра (ХМВА):</b>"] + (list(dict.fromkeys(tomorrow)) or ["поки оголошень немає — бот напише, щойно з’являться"])
    n = day.get("n", 0)
    if n:
        lines += ["", "🙏 Дякуємо всім, хто сьогодні писав про світло: так інші бачать, де аварія."]
    if now.weekday() == 2:                     # a donate line on Wednesday only (Sunday has its own calm reminder) — not every evening
        lines += ["", f"❤️ Сайт і бот — без реклами, працюють на ваших донатах: <a href=\"{JAR}\">підтримати</a>"]
    try:
        api("sendMessage", chat_id=chat, message_thread_id=tp["light"], text="\n".join(lines), disable_notification=True)
    except Exception as e:  # noqa: BLE001
        print("bot: evening summary failed", e)



def light_board_text(st, now=None):
    """Every підчерга in a few lines: light now or not (schedule / ХМВА), until when, and what neighbours report."""
    now = now or datetime.datetime.now(KYIV)
    groups = {}
    warn = []
    for sb in subs():
        k = sched_now(sb, now)
        n = count_off(st, sb)
        early = early_on(st, sb, k, now) if k[0] in ("ann", "sched") else 0
        if split_sub(st, sb, now.timestamp()):
            key = "⚠️ світло не в усіх: одні сусіди пишуть «є», інші «немає»"
        elif early:
            key = f"💡 є — пишуть сусіди, хоча відключення мало бути до {k[2]}"
        elif k[0] == "ann":
            key = f"🔌 немає до {k[2]} (ХМВА)"
        elif k[0] == "sched":
            key = f"❔ точно невідомо · за графіком може не бути до {k[2]}, ХМВА ще не оголошувала" if ann_wait(now) else f"🔌 немає до {k[2]} (графік)"
        else:
            w, there = why_dark(sb, now, st), len(live_users(st, sb)[1])
            if w[0] == "late" and there < 2:          # 31.12, 21:05: «є» about 4.3 while light was not back yet
                key = f"⏳ відключення закінчилося о {w[1]}, світло вмикають (буває із затримкою 15–40 хвилин)"
            elif w[0] == "after" and n >= ACC_MIN and n > there:
                key = f"⚠️ сусіди пишуть, що світло не повернули після {w[1]}"
            elif n >= ACC_MIN and n > there:     # 29.12: «1.1 — є» above «1.1: 4 сусіди без світла»
                key = "⚠️ сусіди пишуть, що немає · " + (f"ХМВА не оголошувала (за графіком можливе до {k[2]})" if k[0] == "maybe"
                                                        else "за графіком мало б бути")
            elif k[0] == "maybe":
                key = f"💡 поки є · ХМВА не оголошувала (за графіком можуть вимкнути до {k[2]})"
            elif k[1] and k[2] == "ann":
                key = f"💡 є · вимкнуть о {k[1]} (ХМВА)"
            elif k[1] and k[2] == "sched":
                key = f"💡 є · за графіком вимкнуть о {k[1]}"
            else:
                key = "💡 є" + (f" · можливе відключення о {k[1]} (графік)" if k[1] else "")
            if n and not split_sub(st, sb, now.timestamp()):
                warn.append(f"⚠️ <b>{sb}</b> — " + (f"вимкнути мали о {w[1]}, але " if w[0] == "early" else "" if w[0] == "official" else f"світло мали дати о {w[1]}, але " if w[0] else
                                                    "відключення не оголошували, але ") +
                            f"{neigh(n)} {'повідомив' if n == 1 else 'повідомили'}, що світла {'вже' if w[0] == 'early' else 'ще' if w[1] else ''} немає".replace("  ", " "))
        groups.setdefault(key, []).append(sb)
    rows = sorted(groups.items(), key=lambda kv: (not kv[0].startswith("🔌"), kv[1][0]))
    lines = [f"💡 <b>Світло зараз у Херсоні</b> · станом на {now:%H:%M}", ""]
    if ab_line():
        lines += [ab_line(), ""]
    lines += [f"{k.split(' ', 1)[0]} <b>{', '.join(v)}</b> — {k.split(' ', 1)[1]}" for k, v in rows]
    if warn:
        lines += [""] + warn
    lines += ["", "📍 <b>Напишіть тут свою підчергу</b>, наприклад «4.3 немає» або «4.3 дали»: бот відповість, а сусіди побачать. "
              "Не знаєте її? Напишіть адресу боту в особисті: @svitlokherson_bot. У чаті номер будинку краще не писати.",
              "<i>Час орієнтовний: графік Херсонобленерго й оголошення ХМВА.</i>",
              f"❤️ Це повідомлення і бот без реклами — тримаються на донатах сусідів: <a href=\"{JAR}\">підтримати</a>"]
    return "\n".join(lines)


def light_board(st, now=None):
    """The live board, pinned in the «Світло» topic and quietly edited when something changes; a new one every day."""
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    if st.get("auto_off") or not tp.get("light") or not chat:
        return
    text = light_board_text(st, now)
    # 27.12: the board said «станом на 13:43» at 15:30 — nothing had changed, but to a reader it looked stale. The time is refreshed
    # every 10 minutes by day (a quiet edit), so «станом на» is always recent
    core = hashlib.sha256(re.sub(r"станом на \d\d:\d\d", "", text).encode()).hexdigest()[:12] + ("" if not 7 <= now.hour < 22 else f"|{now.hour}:{now.minute // 10}")
    b = st.get("lb") or {}
    today = now.date().isoformat()
    night = not 7 <= now.hour < 22          # a new day's board comes at 7, not right after midnight: at night only quiet edits
    keep = b.get("d") == today or (night and b.get("mid"))
    if keep and b.get("h") == core:
        return
    kb = {"inline_keyboard": [[{"text": "🏠 Мій графік", "url": SITE},
                               {"text": "🔔 Мої сповіщення", "url": "https://t.me/svitlokherson_bot?start=pidpys"}]]}
    if keep and b.get("mid"):
        try:
            api("editMessageText", chat_id=chat, message_id=b["mid"], text=text, reply_markup=kb)
            b["h"] = core
            st["lb"] = b
            return
        except Exception as e:  # noqa: BLE001
            if "not modified" in str(e):
                b["h"] = core
                st["lb"] = b
                return
            print("bot: light board edit failed", e)
            if not gone_msg(e):
                return                         # a network hiccup: try again next time, do not repost (no new pinned message)
    if night and b.get("mid"):
        return
    if b.get("mid"):
        try_delete(chat, b["mid"])
    try:
        mid = api("sendMessage", chat_id=chat, message_thread_id=tp["light"], text=text, reply_markup=kb, disable_notification=True)["message_id"]
        try:
            api("pinChatMessage", chat_id=chat, message_id=mid, disable_notification=True)
            hide_pinned(st, chat, mid)
        except Exception as e:  # noqa: BLE001
            print("bot: light board pin failed", e)
        st["lb"] = {"d": today, "mid": mid, "h": core}
    except Exception as e:  # noqa: BLE001
        print("bot: light board failed", e)



# ---------- more topics of the neighbours' chat: water/heat/gas, where to warm up, what is open ----------
# Like the «Світло» topic: people write, the bot answers under the message and keeps one pinned, quietly edited summary.
# Kept in bot.json (public repository): street names with a hashed author — encrypted (see PRIVATE), times, and short excerpts of what people posted
# in the public chat — phone numbers, @names and links are cut out.
UT_KINDS = [  # key, icon, «немає …», what, the service to call
    ("hot", "♨️", "гарячої води", re.compile(r"гаряч\w*\s+вод|горяч\w*\s+вод", re.I), "Тепло (гаряча вода): <b>067 174 88 42</b>"),
    ("water", "💧", "води", re.compile(r"(?<![\w])(?:вод[аиуіо]|воды|водопостач\w*|водоканал\w*)(?![\w])", re.I), "Водоканал: <b>066 040 01 32</b>"),
    ("heat", "🌡", "опалення", re.compile(r"опален\w*|отоплен\w*|(?<![\w])тепл[оа](?![\w])|батаре\w*|радіатор\w*", re.I), "Тепло: <b>067 174 88 42</b>"),
    ("gas", "🔥", "газу", re.compile(r"(?<![\w])газ(?:у|а|ом)?(?![\w])|газопостач\w*", re.I), "Херсонгаз: <b>050 396 75 10</b> · запах газу — <b>104</b>"),
]
UT_OFF = re.compile(r"нема\w*|(?<![\w])нет(?![\w])|не\s*ма[єе]|відсутн\w*|пропал\w*|зник\w*|відключ\w*|вимкн\w*|отключ\w*|перекри\w*|не\s+(?:йде|іде|идет|гріють|греют|гріє|топлять|подають)|холодн\w*\s+батар|ледь\s+тепл", re.I)
UT_ON = re.compile(r"(?<![\w])(?:дали|дал[аи]|з.явил\w*|появил\w*|пішла|пішло|пошла|увімкн\w*|включ\w*|відновил\w*|повернул\w*|подали|гріють|греют|(?:вже|уже)\s+є|є\s+вже)(?![\w])", re.I)
UT_WINDOW, UT_ACC = 6 * 3600, 3

def _excerpt(t, n=110):
    """A short excerpt of a public chat message: no phone numbers, @names or links."""
    t = re.sub(r"https?://\S+|www\.\S+|t\.me/\S+|@\w+", "", t or "")
    t = re.sub(r"(?:\+?38)?[\s(-]*0\d{2}[\s)-]*\d{2,3}[\s-]*\d{2}[\s-]*\d{2,3}", "📞", t)
    t = re.sub(r"\s+", " ", t).strip(" ,.-")
    return (t[: n - 1] + "…") if len(t) > n else t


def ut_street(text):
    """The street of a water/heat/gas message («Перекопська 20 — немає води з ранку», «на Перекопській теж нема води»): its name as the file has it, or ""."""
    try:
        import addr
    except Exception:  # noqa: BLE001
        return ""
    t = text
    for k in UT_KINDS:
        t = k[3].sub(" ", t)
    t = UT_OFF.sub(" ", UT_ON.sub(" ", t))
    t = re.sub(r"(?i)(?<![\w])(?:з|с|від|до|о|об)\s*\d{1,2}(?:[:.]\d\d)?|\d{1,2}:\d\d|(?<![\w])(?:теж|також|тоже|вже|уже|досі|ще|зранку|ранку|ночі|вечора|вчора|сьогодні|давно|третій|другий|день|дня|годин\w*|у\s+нас|в\s+нас|немає|нема|нет)(?![\w])", " ", t)
    t = re.sub(r"[—–!?;:]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" ,.-")
    if not t:
        return ""
    clean = lambda nm: re.sub(r"\s*\(.*?\)", "", nm).strip()  # noqa: E731
    try:
        street = re.sub(r"\s*\d+\s*[а-яіїєґ]?(?:/\d+)?\s*$", "", t).strip(" ,.-")
        words = [w for w in addr.ns_of(street).split(" ") if len(w) > 1 and w not in addr.PREP_NS and w not in addr.STOPW]
        if not words or len("".join(words)) < 4:
            words = []
        hits = addr.street_only(" ".join(words)) if words else []
        if hits and len({clean(h["street"]) for h in hits}) == 1:
            return clean(hits[0]["street"])
        R = addr.rows()
        for r in R:
            r.setdefault("ns", " ".join(r["tk"]))
        raw = [w.lower() for w in re.findall(r"[А-Яа-яІіЇїЄєҐґ'’ʼ]+", street)]
        canon = words and addr.best_name(words, addr.loose_rows(words, R), fem=any(w.endswith(("ій", "ої", "ою", "ую")) and len(w) >= 6 for w in raw))
        if canon:
            return clean(canon)
        r = addr.find_any(t, sentence=True) if re.search(r"\d", t) else None        # last: «Гордієнка 12» may stand in the file under the old name of the street
        return clean(r["street"]) if r and r.get("street") else ""
    except Exception as e:  # noqa: BLE001
        print("bot: ut street failed", e)
        return ""


def ut_kind(text):
    for k in UT_KINDS:
        if k[3].search(text):
            return k
    return None


def ut_entry(st, k, street):
    """→ the street's name as it is kept, its reports {"off": {person: when}, "on": …}."""
    d = st.setdefault("ut", {}).setdefault(k[0], {})
    words = lambda nm: sorted(re.findall(r"\w+", nm.lower()))  # noqa: E731
    street = next((x for x in d if words(x) == words(street)), street)        # «Гордієнка Костя» = «Костя Гордієнка»
    return street, d.setdefault(street, {"off": {}, "on": {}})


UT_BACK = {"hot": "гаряча вода", "water": "вода", "heat": "опалення", "gas": "газ"}
UT_CASE = {"hot": "teplo", "water": "voda", "heat": "teplo", "gas": "haz"}


def ut_private(st, chat, uid, text):
    """«Гордієнка, немає води» in private (02.01.2027, the owner's yes): only this person is told whether neighbours of the same street write
    the same. Words, never numbers; the street is not repeated, a house number is neither kept nor shown."""
    if not text or len(text) > 200 or text.startswith("/") or helpme.hot(text):
        return False
    gp, pk, now = st.setdefault("gpend", {}), f"ut:{who(uid)}", time.time()
    asked = gp.pop(pk, None) or {}
    k, on, off = ut_kind(text), bool(UT_ON.search(text)), bool(UT_OFF.search(text))
    if "?" in text:
        return False
    if not k and now - asked.get("t", 0) < 15 * 60 and len(text.split()) <= 5 and not IS_LIGHT.search(text) and not subs_in(text):
        k, off = next((x for x in UT_KINDS if x[0] == asked["k"]), None), True         # the bot asked for the street a moment ago
    if not k or IS_LIGHT.search(text) or not (on or off):
        return False
    street = ut_street(text)
    if not street:
        if off and not on and len(text.split()) <= 6 and helpme.find(text):
            helpme.private(st, {}, chat, text, "👥 Напишіть ще свою <b>вулицю</b>, і я скажу, чи пишуть про це ваші сусіди.\n\n")
            for key_ in [x for x, v in gp.items() if now - v.get("t", 0) > 15 * 60]:
                gp.pop(key_)
            gp[pk] = {"t": int(now), "k": k[0], "off": True}
            return True
        return False
    h = who(uid)
    street, e = ut_entry(st, k, street)
    state = "on" if on and not off else "off"
    e[state][h] = int(now)
    e["on" if state == "off" else "off"].pop(h, None)
    st["ub_dirty"] = 1
    head = f"{k[1]} Записав: <b>на вашій вулиці немає {k[2]}</b>." if state == "off" else f"✅ Записав: <b>на вашій вулиці {UT_BACK[k[0]]} знову є</b>. Дякуємо 💛"
    n_off, n_on = (len([1 for p, t in e[x].items() if p != h and now - t < UT_WINDOW]) for x in ("off", "on"))
    say = lambda n: f"{'пише' if n == 1 or n > 4 else 'пишуть'} ще {neigh(n)}"  # noqa: E731
    lines = ([f"👥 Що немає {k[2]}, {say(n_off)} з вашої вулиці."] if n_off else []) + ([f"👥 Що {UT_BACK[k[0]]} є, {say(n_on)} з вашої вулиці."] if n_on else [])
    lines = lines or ["👥 Інші сусіди з вашої вулиці поки про це не писали."]
    api("sendMessage", chat_id=chat, text=head + "\n" + "\n".join(lines) + f"\n\n📞 {k[4]}",
        reply_markup={"inline_keyboard": [[{"text": "Що робити", "callback_data": "hp_n_" + UT_CASE[k[0]]}]]})
    bump(st, "utp")
    return True


def ut_reply(st, msg, tp):
    """The «💧 Вода, тепло, газ» topic: «Перекопська — немає води» is recorded and answered with the service to call."""
    if not tp.get("util") or msg.get("message_thread_id") != tp.get("util"):
        return False
    text = (msg.get("text") or "").strip()
    k = ut_kind(text) if text and len(text) <= 400 else None
    uid, now, chat = (msg.get("from") or {}).get("id"), time.time(), msg["chat"]["id"]
    gp, pk = st.setdefault("gpend", {}), f"{tp['util']}:{who(uid)}"
    on, off, street = bool(UT_ON.search(text)), bool(UT_OFF.search(text)), ""
    asked = gp.get(pk) or {}
    if not k and now - asked.get("t", 0) < 15 * 60 and "?" not in text and len(text.split()) <= 6:
        street = ut_street(text)                    # the bot asked for the street a moment ago: this is it
        if street:
            k, off, on = next(x for x in UT_KINDS if x[0] == asked["k"]), asked["off"], not asked["off"]
    if not k or not (on or off):
        return False
    state = "on" if on and not off else "off"
    street = street or ut_street(text)
    gp.pop(pk, None)
    if not street:
        for key_ in [x for x, v in gp.items() if now - v.get("t", 0) > 15 * 60]:
            gp.pop(key_)
        gp[pk] = {"t": int(now), "k": k[0], "off": state == "off"}
        api("sendMessage", chat_id=chat, message_thread_id=tp["util"], reply_parameters={"message_id": msg["message_id"]},
            disable_notification=True, text=f"{k[1]} Не бачу вулиці, яку знаю. Напишіть <b>вулицю</b> ще раз, без номера будинку, наприклад «Перекопська»: так порахуємо сусідів.\n📞 {k[4]}")
        return True
    street, e = ut_entry(st, k, street)
    e[state][who(uid)] = int(now)
    e["on" if state == "off" else "off"].pop(who(uid), None)
    n = len([t for t in e["off"].values() if now - t < UT_WINDOW])
    if state == "off":
        txt = f"{k[1]} Записав: <b>на вашій вулиці немає {k[2]}</b>" + (f". Так уже написали {neigh(n)}" if n > 1 else "") + f".\n📞 {k[4]}"
    else:
        back = UT_BACK[k[0]]
        txt = f"✅ Записав: <b>на вашій вулиці {back} знову є</b>. Дякуємо, що сказали сусідам 💛"
    api("sendMessage", chat_id=chat, message_thread_id=tp["util"], reply_parameters={"message_id": msg["message_id"]}, disable_notification=True, text=txt)
    al = st.setdefault("ut_al", {})
    ak = f"{k[0]}|{street}"
    if state == "off" and n >= UT_ACC and now - al.get(ak, 0) > UT_WINDOW:
        al[ak] = int(now)
        api("sendMessage", chat_id=chat, message_thread_id=tp["util"], disable_notification=True,
            text=f"⚠️ <b>Схоже, немає {k[2]}</b> — з однієї вулиці повідомили {neigh(n)}. Якщо у вас так само — телефонуйте:\n📞 {k[4]}")
        bump(st, "acc")
    st["ub_dirty"] = 1
    return True


def util_board_text(st, now):
    t = time.time()
    lines = [f"💧🌡🔥 <b>Вода, тепло, газ у Херсоні</b> · станом на {now:%H:%M}", ""]
    today = now.date().isoformat()
    off = [c for c in (_news().get("city") or []) if c.get("d") == today and c.get("kind") in ("water", "heat", "gas")]
    icon = {"water": "💧", "heat": "🌡", "gas": "🔥"}
    if off:
        lines.append("📢 <b>Офіційно сьогодні:</b>")
        lines += [f"{icon.get(c['kind'], '•')} {c.get('at', '')} — {html.escape(_excerpt(c.get('text', ''), 150))}" for c in off[-4:]]
        lines.append("")
    lines.append("👥 <b>Сусіди повідомляють (за 6 годин):</b>")
    rows = []
    for key, ic, what, _, _ in UT_KINDS:
        n_off = n_on = streets = 0
        for e in (st.get("ut") or {}).get(key, {}).values():
            a = len([x for x in e["off"].values() if t - x < UT_WINDOW])
            b = len([x for x in e["on"].values() if t - x < UT_WINDOW])
            n_off, n_on, streets = n_off + a, n_on + b, streets + (1 if a > b else 0)
        if n_off or n_on:
            rows.append(f"{ic} немає {what}: {neigh(n_off)}" + (" (на кількох вулицях)" if streets > 1 else "") + (f" · ✅ знову є: {neigh(n_on)}" if n_on else ""))
    lines += rows or ["поки нічого — і це добре 🙂"]
    lines.append("<i>Адрес не показуємо: під час воєнного стану так безпечніше для всіх.</i>")
    lines += ["", "✍️ Немає води, тепла чи газу? Напишіть сюди: <i>вулиця (без номера будинку) — що сталося</i>, напр. «Перекопська — немає води».",
              "📞 Водоканал 066 040 01 32 · Тепло 067 174 88 42 · Херсонгаз 050 396 75 10 · запах газу 104",
              "❤️ Бот і сайт працюють на добровільні внески — кнопка нижче."]
    return "\n".join(lines)


def warm_board_text(st, now):
    return "\n".join([
        "🔋 <b>Як зарядитися й зігрітися</b>", "",
        "📍 <b>Пункти незламності</b> — на офіційній мапі в застосунку <b>Дія</b> (працює й без інтернету).",
        "☎️ Питання — гаряча лінія Херсонської ОВА <b>0 800 101 102</b>.", "",
        "🛡 <b>Не публікуйте адреси</b> пунктів незламності, укриттів і місць, де збираються люди: під час воєнного стану так безпечніше для всіх. "
        "Адресу краще передати знайомим особисто.", "",
        "🔦 Павербанк заряджайте, коли світло є; у холод тримайте телефон ближче до тіла — так він довше тримає заряд.",
        "🔥 Не грійтеся газовою плитою чи духовкою, генератор — лише надворі: чадний газ не має запаху."])


def topic_boards(st, now=None):
    """The pinned summaries of the three topics; edited only when something changed (or once an hour for the times)."""
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    if st.get("auto_off") or not chat:
        return
    if st.get("tb_v") != 3:            # the texts of the summaries changed: redraw now
        st["tb_v"], st["ub_dirty"] = 3, 1
    if not st.pop("ub_dirty", None) and time.time() - st.get("ub_t", 0) < 3600:
        return
    st["ub_t"] = int(time.time())
    kb = {"inline_keyboard": [[{"text": "🏠 Мій графік", "url": SITE}, {"text": "❤️ Підтримати", "url": JAR}]]}
    for key, fn in (("util", util_board_text), ("warm", warm_board_text)):
        if not tp.get(key):
            continue
        text = fn(st, now)
        core = hashlib.sha256(re.sub(r"станом на \d\d:\d\d", "", text).encode()).hexdigest()[:12] + (f"|{now.hour}" if 7 <= now.hour < 22 else "")
        b = (st.setdefault("tb", {})).get(key) or {}
        if b.get("gone") == tp[key]:
            continue                       # the topic was deleted in the chat: silent until topics.json gets a new id
        today = now.date().isoformat()
        night = not 7 <= now.hour < 22      # a new day's summary comes at 7, not right after midnight: at night only quiet edits
        keep = b.get("d") == today or (night and b.get("mid"))
        if keep and b.get("h") == core:
            continue
        if keep and b.get("mid"):
            try:
                api("editMessageText", chat_id=chat, message_id=b["mid"], text=text, reply_markup=kb)
                st["tb"][key] = dict(b, h=core)
                continue
            except Exception as e:  # noqa: BLE001
                if "not modified" in str(e):
                    st["tb"][key] = dict(b, h=core)
                    continue
                print("bot: topic board edit failed", key, e)
                if not gone_msg(e):
                    continue                   # a network hiccup: try again next time, do not repost
        if night and b.get("mid"):
            continue
        if b.get("mid"):
            try_delete(chat, b["mid"])
        try:
            mid = api("sendMessage", chat_id=chat, message_thread_id=tp[key], text=text, reply_markup=kb, disable_notification=True)["message_id"]
            try:
                api("pinChatMessage", chat_id=chat, message_id=mid, disable_notification=True)
                hide_pinned(st, chat, mid)
            except Exception:  # noqa: BLE001
                pass
            st["tb"][key] = {"d": today, "mid": mid, "h": core}
        except Exception as e:  # noqa: BLE001
            print("bot: topic board failed", key, e)
            if "thread not found" in str(e):
                st["tb"][key] = {"gone": tp[key]}


def hello_text(link):
    return ("🆕 <b>У чаті сусідів — нові теми</b>\n\n"
            f"💧 <a href=\"{link('util')}\">Вода, тепло, газ</a> — напишіть «вулиця — немає води» (без номера будинку). Бот підкаже, куди дзвонити, "
            "і порахує, скільки сусідів без води, тепла чи газу.\n"
            f"🔋 <a href=\"{link('warm')}\">Як зарядитися й зігрітися</a> — офіційна мапа пунктів незламності й поради.\n\n"
            "🛡 Адрес пунктів незламності, укриттів і місць, де збираються люди, у чаті не пишемо: під час воєнного стану так безпечніше для всіх.\n\n"
            "Що більше сусідів пишуть — то точніше для всіх. Запросіть рідних і сусідів 🙏")


def new_topics_hello(st):
    """Once: tell the chat about the new topics (a calm post in the general topic). nt_fix: the first post named a topic that was removed."""
    tp, chat = topics(), _chat()
    if st.get("auto_off") or not chat or not all(tp.get(k) for k in ("util", "warm")):
        return
    base = links().get("chat", "").rstrip("/")
    link = lambda k: f"{base}/{tp[k]}" if base else ""  # noqa: E731
    kb = {"inline_keyboard": [[{"text": "📤 Запросити", "url": "https://t.me/share/url?url=" + urllib.parse.quote(base or SITE)}]]}
    if st.get("nt_hello") and not st.get("nt_fix"):
        st["nt_fix"] = 1
        old = (st.get("tb") or {}).pop("open", None)
        mid = st.get("nt_mid") or (old["mid"] + 2 if old and old.get("mid") else None)   # board, its «pinned» note, then the hello
        if mid:
            try:
                api("editMessageText", chat_id=chat, message_id=mid, text=hello_text(link), reply_markup=kb)
                st["nt_mid"] = mid
            except Exception as e:  # noqa: BLE001
                print("bot: hello fix failed", e)
        return
    if st.get("nt_hello"):
        return
    st["nt_hello"] = st["nt_fix"] = 1
    try:
        st["nt_mid"] = api("sendMessage", chat_id=chat, disable_notification=True, text=hello_text(link), reply_markup=kb)["message_id"]
    except Exception as e:  # noqa: BLE001
        print("bot: new topics hello failed", e)


# ---------- «🚙 Авто»: a short memo from an auto electrician, under the question (once per kind per 2 hours in the topic) ----------
AUTO_TIPS = [
    ("bat", re.compile(r"акум\w*|аккум\w*|батаре\w*\s+(?:в|у)\s+(?:авто|машин)|сів\w*\s+акум|не\s+(?:заводит\w*|заводиц\w*|завод\w*|крутить|крутит)|стартер\w*\s+(?:ледь|ледве|еле|не)", re.I),
     "🔋 <b>Не заводиться / сів акумулятор — що перевірити</b>\n"
     "• Напруга акумулятора у спокої (мультиметр, мотор не працює): <b>12,6 В</b> — заряджений, <b>12,4</b> — ~75%, <b>12,2</b> — ~50%, нижче <b>12,0</b> — розряджений.\n"
     "• Клеми: чисті й щільно затягнуті; біла «сіль» на клемах — зачистити.\n"
     "• Крутіть стартер не довше <b>10 секунд</b>, потім пауза 30–60 секунд.\n"
     "• Мотор працює, а на клемах менше <b>13,5 В</b> — варто перевірити генератор (у нових авто з «розумною» зарядкою буває трохи нижче)."),
    ("jump", re.compile(r"прикур\w*|від\s+іншої\s+машин|от\s+другой\s+машин|бустер\w*|пусков\w*\s+пристр", re.I),
     "⚡ <b>Як правильно прикурити</b>\n"
     "1. Обидві машини вимкнені. 2. <b>Червоний</b>: «+» розрядженого → «+» донора.\n"
     "3. <b>Чорний</b>: «−» донора → <b>голий метал двигуна</b> машини, яку заводите (не на «−» акумулятора).\n"
     "4. Заведіть донора, 2–3 хвилини, потім заводьте свою.\n"
     "5. Знімайте у зворотному порядку: чорний, потім червоний. Клеми не торкаються одна одної."),
    ("inv", re.compile(r"інвертор\w*|инвертор\w*|(?:живит\w*|запит\w*|заряд\w*|підключ\w*)\s+.{0,25}(?:від|от)\s+(?:машин|авто|акум)|роутер\w*\s+від\s+машин|12\s*в(?:ольт)?\s+роутер", re.I),
     "🔌 <b>Живлення від машини, коли немає світла</b>\n"
     "• Телефон, роутер (через перехідник на 12 В) — без проблем; ноутбук — краще через інвертор.\n"
     "• Через прикурювач — інвертор до <b>120–150 Вт</b> (там запобіжник 10–15 А). Більше — лише безпосередньо до акумулятора.\n"
     "• З вимкненим мотором не розряджайте акумулятор нижче <b>12,2 В</b>, інакше вранці машина не заведеться.\n"
     "• Мотор працює — <b>тільки надворі</b>, ніколи в закритому гаражі: чадний газ без запаху."),
]



def meet_hello(st, now=None):
    """Once, by day: a quiet note in the general topic about the new topic «👋 Знайомства й дружба»."""
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    if st.get("meet_hello") or st.get("auto_off") or not chat or not tp.get("meet") or closed_topic("meet", tp) or not 10 <= now.hour < 20:
        return
    st["meet_hello"] = 1
    try:
        api("sendMessage", chat_id=chat, disable_notification=True,
            text="👋 <b>Нова тема: «Знайомства й дружба»</b>\n\n"
                 "Сусіди, познайомімося! Напишіть кілька слів про себе — ім’я, район, що любите, — "
                 "і, можливо, знайдете друзів поруч: для прогулянок, шахів, риболовлі чи просто поговорити 🙂\n\n"
                 "🔒 Телефони, адреси й місця зустрічей — тільки в особистих.",
            reply_markup={"inline_keyboard": [[{"text": "👋 Перейти до знайомств", "url": chat_topic("meet")}]]})
    except Exception as e:  # noqa: BLE001
        print("bot: meet hello failed", e)

WANT_MASTER = re.compile(r"(?=.*(?<!\w)(?:майст(?:е?р)\w*|мастер\w*|електрик(?!и\b|у\b)\w*|электрик\w*|сантехн[іи]\w*|зварюв\w*|сварщик\w*))"
                         r".*(?:\?|(?<!\w)(?:шука\w*|ищу|ищем|потріб\w*|треба|нужен|нужн\w*|надо|порад\w*|посовет\w*|порекоменд\w*|підкаж\w*|подскаж\w*|поділ\w*|подел\w*|хто\s+зна\w*|кто\s+зна\w*|чи\s+є|есть\s+ли|викликати|вызвать)(?!\w))", re.I | re.S)
OFFER = re.compile(r"(?<!\w)(?:пропону\w*|предлага\w*|надаю|послуги|услуги|викону\w*|выполня\w*|ремонтую|ремонтирую|звертайтес\w*|обращайтес\w*|досвід|опыт)(?!\w)|^\W*(?:я\s+)?(?:електрик|электрик|сантехнік|сантехник|майстер|мастер)\W*(?:\d|$|,)", re.I)
MASTER_TIP = ("🔧 <b>Майстри, відгукніться!</b> Напишіть автору в особисті: натисніть на його ім’я → «Повідомлення».\n\n"
              "🔒 Телефон краще не лишати в чаті, його бачать усі, зокрема й шахраї. Обмінюйтеся номерами в особистих. "
              "Не платіть наперед і нікому не кажіть код із SMS.")
HAS_PHONE = re.compile(r"(?<!\d)(?:\+?38)?[\s(-]*0\d{2}[\s)-]*\d{2,3}[\s-]*\d{2}[\s-]*\d{2,3}(?!\d)")


def master_tip(st, msg, tp):
    """30.12, chosen by the owner: somebody looks for an electrician — ask to write in private, not to leave a phone for everybody to see.
    Under the question; one person gets it once in 12 hours. An offer of services with its own phone is not touched."""
    text = msg.get("text") or msg.get("caption") or ""
    if not tp.get("masters") or msg.get("message_thread_id") not in (None, tp["masters"], tp.get("general"), tp.get("help"), tp.get("talk")):
        return False
    if not text or len(text) > 600 or OFFER.search(text) or not WANT_MASTER.search(text):
        return False
    g = st.setdefault("grp", {}).setdefault(who((msg.get("from") or {}).get("id")), {})
    if time.time() - g.get("mt", 0) < 12 * 3600:
        return False
    g["mt"] = int(time.time())
    api("sendMessage", chat_id=msg["chat"]["id"], **thr_kw(msg.get("message_thread_id")), disable_notification=True,
        text=MASTER_TIP + ("\n\n✋ У повідомленні є номер — його можна прибрати: натисніть на повідомлення → «Редагувати»." if HAS_PHONE.search(text) else ""),
        reply_markup={"inline_keyboard": [[{"text": "📌 Оголошення без номера — через бота", "url": "https://t.me/svitlokherson_bot?start=ogo"}]] +
                      ([[{"text": "🔧 Майстри з відгуками", "url": "https://t.me/svitlokherson_bot?start=maister"}]] if masters.live(st) else [])},
        reply_parameters={"message_id": msg["message_id"], "allow_sending_without_reply": True})
    return True


def auto_tip(st, msg, tp):
    """In «🚙 Авто» a question about the battery, jump-starting or power from the car gets a short memo under it."""
    th = topic_thread("auto", tp)
    if not tp.get("auto") or not in_thread(msg, th):
        return False
    text = msg.get("text") or msg.get("caption") or ""
    if th is None and not ASKS.search(text):
        return False                              # in General: only a real question
    if not text or len(text) > 600 or re.search(r"(?i)продам|продаю|куплю|ціна|цена|\d+\s*(?:грн|₴)", text):
        return False
    now = time.time()
    seen = st.setdefault("atip", {})
    for key, rx, tip in AUTO_TIPS:
        if rx.search(text):
            if now - seen.get(key, 0) < 2 * 3600:
                return False
            seen[key] = now
            try:
                api("sendMessage", chat_id=msg["chat"]["id"], **thr_kw(th), disable_notification=True, text=tip +
                    "\n\n<i>Це загальні поради. Якщо пахне горілим чи гріються дроти — не експериментуйте, до автоелектрика.</i>",
                    reply_parameters={"message_id": msg["message_id"], "allow_sending_without_reply": True})
            except Exception as e:  # noqa: BLE001
                print("bot: auto tip failed", e)
            return True
    return False


# ---------- «📄 Пенсії, виплати, документи»: where to call, under the question ----------
DOCS = [   # (what the question is about, the line to answer with) — numbers as on the site («Корисні телефони», checked)
    (re.compile(r"пенсі\w*|субсиді\w*|ВПО|переселен\w*|виплат\w*|допомог\w*\s+на\s+прожив", re.I),
     "👵 <b>Пенсійний фонд</b> (пенсія, субсидія, виплати ВПО): <b>0 800 503 753</b>"),
    (re.compile(r"пенсі\w*\s+(?:на|по)\s+пошт|листонош\w*|укрпошт\w*", re.I),
     "✉️ <b>Укрпошта</b> (пенсія на пошті, перекази): <b>0 800 300 545</b>"),
    (re.compile(r"паспорт\w*|ID[- ]?карт\w*|айді|прописк\w*|реєстрац\w*\s+(?:місця|проживан)|довідк\w*|ЦНАП", re.I),
     "📄 <b>ЦНАП Херсон</b> (паспорт, ID-картка, реєстрація місця проживання, довідки): <b>050 315 75 98</b>"),
    (re.compile(r"безробіт\w*|центр\w*\s+зайнят\w*|стати\s+на\s+облік\s+.{0,20}робот", re.I),
     "💼 <b>Центр зайнятості</b> (пошук роботи, допомога по безробіттю): <b>0 800 219 730</b>"),
    (re.compile(r"юрист\w*|адвокат\w*|спадщин\w*|наслідств\w*|суд\w*\b|позов\w*", re.I),
     "⚖️ <b>Безоплатна правова допомога</b> (юрист безкоштовно): <b>0 800 213 103</b>"),
    (re.compile(r"податк\w*|ІПН|ФОП|декларац\w*", re.I),
     "🧾 <b>Податкова</b> (ІПН, ФОП, декларації): <b>0 800 501 007</b>"),
]


# exact questions people ask most → a concrete answer (27.12: «як отримати пенсійне посвідчення» got only the ПФУ number).
# Checked against diia.gov.ua, the ПФУ portal, the Cabinet of Ministers and the Ministry of Development, December 2026.
DOCS_QA = [
    (re.compile(r"пенсійн\w*\s+посвідч\w*|пенсионн\w*\s+удостовер\w*|посвідченн\w*\s+пенсіонер\w*", re.I),
     "🪪 <b>Пенсійне посвідчення</b>\n• Електронне — онлайн у застосунку <b>Дія</b> (можна взагалі без паперового).\n"
     "• Паперове — замовити в особистому кабінеті на порталі ПФУ (portal.pfu.gov.ua) або в сервісному центрі ПФУ.\n"
     "☎️ Пенсійний фонд: <b>0 800 503 753</b>"),
    (re.compile(r"субсиді\w*", re.I),
     "🏠 <b>Субсидія</b>\n• Більшості її перераховують <b>автоматично</b>, якщо нічого не змінилося.\n"
     "• Нова заява — у <b>Дії</b>, на порталі ПФУ або в ЦНАП.\n• Перевірити рішення й суму — portal.pfu.gov.ua → «Моя субсидія».\n"
     "☎️ Пенсійний фонд: <b>0 800 503 753</b>"),
    (re.compile(r"(?<![\w])(?:ВПО|переселен\w*|переселенц\w*)(?![\w])", re.I),
     "🧳 <b>Облік ВПО і допомога на проживання</b>\n• Онлайн — у <b>Дії</b>, послуга «Допомога для ВПО» (довідка й виплата разом).\n"
     "• Особисто — у ЦНАП або в управлінні соцзахисту.\n• Довідки, видані раніше, лишаються чинними.\n"
     "☎️ Урядова гаряча лінія: <b>1545</b>"),
    (re.compile(r"єВідновл\w*|евосстановл\w*|компенсац\w*.{0,40}(?:житл|квартир|будин|дом)|(?:зруйнован|пошкоджен|разрушен|поврежден)\w*\s+(?:житл|квартир|будин|дом)", re.I),
     "🏚 <b>Компенсація за пошкоджене чи зруйноване житло (єВідновлення)</b>\n"
     "1. Повідомлення про пошкоджене майно — у <b>Дії</b> або в ЦНАП.\n2. Заява на компенсацію — у Дії, ЦНАП або в нотаріуса.\n"
     "3. Житло оглядає комісія й визначає суму.\nЖитло має бути зареєстроване в Державному реєстрі речових прав."),
    (METER_RX := re.compile(r"(?=[\s\S]*(?:вод|water))(?:показ\w*\s+(?:водо)?лічильник\w*|показ\w*\s+(?:водо)?счетчик\w*|(?:водо)?лічильник\w*\s+(?:води|на\s+воду)|(?:передати|передать|подати|подать)\s+показ\w*|рахун\w*\s+за\s+воду|счет\w*\s+за\s+воду|водолічильник)", re.I),
     "💧 <b>Показники лічильника води (Херсонський водоканал)</b>\n"
     "Передавайте <b>щомісяця</b> — навіть якщо водою тимчасово не користуєтеся.\n"
     "• Онлайн-кабінет: water.kherson.ua/new_cabinet/\n• Бот у Telegram: @GKH_IN_UA_BOT · у Viber: chats.viber.com/gkh_in_ua\n"
     "• Пункти обслуговування — у Таврійському, Шуменському й Північному мікрорайонах\n"
     "☎️ Контакт-центр щодня 8:00–17:00: <b>095 640 09 07</b> (і Viber), Viber також <b>050 396 90 91</b>\n"
     "Аварія, немає води — <b>066 040 01 32</b>"),
]


def docs_tip(st, msg, tp):
    """In «📄 Пенсії, виплати, документи» a question gets the right phone numbers under it (the same question kind — once an hour)."""
    th = topic_thread("docs", tp)
    if not tp.get("docs") or not in_thread(msg, th):
        return False
    text = msg.get("text") or msg.get("caption") or ""
    if not text or len(text) > 800 or (th is None and not ASKS.search(text)):
        return False
    qa = [ans for rx, ans in DOCS_QA if rx.search(text)][:1]
    lines = qa or list(dict.fromkeys(line for rx, line in DOCS if rx.search(text)))[:3]
    if not lines:
        return False
    key = "|".join(lines)
    seen = st.setdefault("dtip", {})
    now = time.time()
    if now - seen.get(key, 0) < 3600:
        return False
    seen[key] = now
    for k in [k for k, v in seen.items() if now - v > 86400]:
        seen.pop(k, None)
    try:
        api("sendMessage", chat_id=msg["chat"]["id"], **thr_kw(th), disable_notification=True,
            text=(qa[0] + "\n\n<i>Сусіди, хто вже робив, — підкажіть, як було у вас 💛</i>") if qa else
                 ("📞 <b>Куди звернутися:</b>\n" + "\n".join(lines) +
                  "\n\n☎️ Не знаєте, куди саме? Урядова гаряча лінія — <b>1545</b>.\n<i>Відповідь сусідів теж допоможе — пишіть, як вирішили 💛</i>"),
            reply_parameters={"message_id": msg["message_id"], "allow_sending_without_reply": True})
    except Exception as e:  # noqa: BLE001
        print("bot: docs tip failed", e)
    return True


# ---------- «🐾 Тварини»: a lost/found post without a photo or a district — a kind reminder of what helps to find ----------
PET_POST = re.compile(r"загуб\w*|загубил\w*|пропа\w*|зник\w*|втік|втекл\w*|убіг\w*|потерял\w*|сбежал\w*|знайш\w*|знайден\w*|найден\w*|прибил\w*|прибився|бігає\s+(?:пес|соба|кіт|кіш)", re.I)
PLACE_HINT = re.compile(r"район\w*|мкр|мікрорайон\w*|(?<![\w])вул\w*|(?<![\w])ул\.|біля|возле|коло|площ\w*|парк\w*|ринк\w*|школ\w*|\d{1,3}\b|Шуменськ\w*|Таврійськ\w*|Корабел\w*|Острів\w*|Житлоселищ\w*|Центр\w*|Північн\w*|Забалк\w*|ХБК|Зимівник\w*|Східн\w*", re.I)


# ---------- «🛒 Продам · Куплю · Обміняю · Віддам»: no selling of humanitarian aid; the evening «what neighbours offer» in the channel ----------
HUM = re.compile(r"гуманітар\w*|гуманитар\w*|гумпоміч\w*|гумпомощ\w*|(?<![\w])гумк\w*|(?<![\w])гума(?![\w])|набір\s+(?:від|з)\s+(?:ООН|Червон|ЧХ)|паек|пайок|продуктов\w*\s+набір", re.I)
SALE = re.compile(r"(?<![\w])(?:прода\w*|ціна|цена|за\s+\d+|\d+\s*(?:грн|гривень|₴|uah)|грн|₴)(?![\w])", re.I)
FREE = re.compile(r"віддам|віддаю|отдам|отдаю|безкоштовно|бесплатно|даром|задарма", re.I)
HUM_NOTE = ("🛒 Прибрав оголошення: <b>гуманітарну допомогу продавати не можна</b> — за це кримінальна відповідальність (ст. 201-2 ККУ).\n"
            "Її можна лише віддати тим, кому вона потрібніша. Свої речі й продукти — продавайте чи міняйте, будь ласка 💛")


def market_check(st, msg, tp):
    """In «Продам · Обміняю»: a sale of humanitarian aid is removed with a calm note (3 min); every other ad is remembered (a short
    first line, no contacts) for the evening post in the channel."""
    if not tp.get("market") or msg.get("message_thread_id") != tp["market"]:
        return False
    text = (msg.get("text") or msg.get("caption") or "").strip()
    if not text:
        return False
    chat = msg["chat"]["id"]
    if HUM.search(text) and SALE.search(text) and not FREE.search(text):
        try_delete(chat, msg["message_id"])
        try:
            n = api("sendMessage", chat_id=chat, message_thread_id=tp["market"], text=HUM_NOTE, disable_notification=True)
            if isinstance(n, dict) and n.get("message_id"):
                st.setdefault("tmp_del", []).append([chat, n["message_id"], int(time.time()) + 180])
        except Exception:  # noqa: BLE001
            pass
        bump(st, "hum")
        return True
    if not MOVE[0][1].search(text) and (PET_POST.search(text) or any(rx.search(text) for k, rx, *_ in MOVE if k in INTO_MARKET)):
        return False                                       # a lost cat, a flat or a lift is not «neighbours sell»
    first = re.sub(r"\s+", " ", text.split("\n")[0])
    first = re.sub(r"@\w+|https?://\S+|\+?\d[\d\s()-]{8,}\d", "", first).strip(" ,.-—:")[:70]
    if len(first) >= 6:
        bump(st, "ads")
        mk = st.setdefault("mk", [])
        mk.append([msg["message_id"], int(time.time()), first, bool(msg.get("photo"))])
        st["mk"] = [x for x in mk if time.time() - x[1] < 86400][-60:]
    return False


def market_digest(st, now=None):
    """19:00–20:00 once a day in the channel, silent: up to 8 fresh ads from the neighbours' chat (first line + a link) — only
    when there are at least 3. «Продам, обміняю, віддам» is what a city needs besides the light (27.12: the owner's wish)."""
    now = now or datetime.datetime.now(KYIV)
    name, tp = channel_name(), topics()
    today = now.date().isoformat()
    if not name or st.get("auto_off") or not tp.get("market") or not 19 <= now.hour < 20 or st.get("mkd") == today:
        return
    base = links().get("chat", "").rstrip("/")
    fresh = [x for x in st.get("mk") or [] if now.timestamp() - x[1] < 86400]
    st["mkd"] = today
    if len(fresh) < 3 or not base:
        return
    rows = [f"• {'📷 ' if x[3] else ''}{html.escape(x[2])} — <a href=\"{base}/{tp['market']}/{x[0]}\">дивитися</a>" for x in fresh[-8:]]
    text = ("🛒 <b>Сусіди продають, міняють і віддають</b>\n\n" + "\n".join(rows) +
            "\n\nСвоє оголошення — у чаті, тема «Оголошення». Без посередників і безкоштовно.\n"
            "<i>Гуманітарну допомогу не продаємо — лише віддаємо.</i>")
    to_channel(text, silent=True)
    st["posts"] = (st.get("posts", []) + POSTS)[-20:]
    POSTS.clear()


def pets_help(st, msg, tp):
    if not tp.get("pets") or msg.get("message_thread_id") != tp["pets"]:
        return False
    text = msg.get("text") or msg.get("caption") or ""
    if not PET_POST.search(text):
        return False
    bump(st, "petn")
    miss = []
    if not (msg.get("photo") or msg.get("video") or msg.get("document")):
        miss.append("📷 фото")
    if not PLACE_HINT.search(text):
        miss.append("📍 район або вулицю, де бачили востаннє")
    if not re.search(r"(?i)коли|сьогодні|вчора|зранку|ввечері|\d{1,2}[:.]\d{2}|\d{1,2}\s*(?:грудня|січня|лютого)", text):
        miss.append("🕰 коли це було")
    if not miss:
        try:
            api("setMessageReaction", chat_id=msg["chat"]["id"], message_id=msg["message_id"], reaction=[{"type": "emoji", "emoji": "🙏"}])
        except Exception:  # noqa: BLE001
            pass
        return True
    try:
        api("sendMessage", chat_id=msg["chat"]["id"], message_thread_id=tp["pets"], disable_notification=True,
            text="🐾 Щоб знайшли швидше, додайте, будь ласка: " + ", ".join(miss) + ".\n"
                 "І поділіться цим повідомленням із сусідами — так тварин знаходять найчастіше 💛",
            reply_parameters={"message_id": msg["message_id"], "allow_sending_without_reply": True})
    except Exception as e:  # noqa: BLE001
        print("bot: pets help failed", e)
    return True


# ---------- «💬 Балачки»: a calm question of the day at 19–21 (not on the day daily_prompt already asks there); yesterday's is removed ----------
QUESTIONS = [
    "☕ Що вас сьогодні порадувало? Навіть дрібниця 🙂",
    "🍲 Що найсмачніше можна приготувати, коли немає світла? Поділіться рецептом.",
    "🔦 Який ліхтарик чи лампа найкраще служать вам у відключення?",
    "📚 Яку книжку чи фільм порадите на довгий вечір без світла?",
    "🧤 Як ви зігріваєтесь удома вечорами? Що найкраще допомагає?",
    "🌱 Хто що вирощує на підвіконні чи на дачі? Що вже планує на весну?",
    "🐶 Покажіть, хто вас удома зустрічає 🙂",
    "🎲 У які ігри граєте з дітьми чи онуками, коли немає світла?",
    "🔋 Скільки разів можна зарядити телефон від вашого павербанка? Порадьте хороший.",
    "🧶 Хто що робить руками — в’яже, майструє, ремонтує? Похваліться!",
    "🏙 Яке ваше улюблене місце в Херсоні — за що ви його любите?",
    "🍞 Де в Херсоні найсмачніший хліб чи випічка?",
    "🫖 Чай чи кава? І як ви їх заварюєте без світла?",
    "💡 Яка ваша найкорисніша порада для сусідів на цю зиму?",
    "📸 Покажіть гарне фото Херсона, яке вам подобається.",
    "🧒 Чим займаються ваші діти чи онуки вечорами? Ідеї для інших батьків 🙂",
    "🍎 Що смачного можна зробити із сезонних продуктів?",
    "🛠 Що ви навчилися лагодити самі за останній рік?",
    "🌙 Як ви засинаєте, коли довго немає світла? Що заспокоює?",
]


# 27.12: the owner — «краще нічого не питати, люди й так злі» (a «book or film for an evening without light?» question during an
# accident angered people). No questions of the day, no topic prompts/polls, no quiz: the bot answers, it does not ask.
ASK_ON = False


def chat_question(st, now=None):
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    if not ASK_ON:
        if st.get("cq_mid") and chat:
            try_delete(chat, st.pop("cq_mid"))   # yesterday's / today's question goes away too
        return
    if st.get("auto_off") or not tp.get("talk") or not chat or not 19 <= now.hour < 21:
        return
    th = topic_thread("talk", tp)
    today = now.date().isoformat()
    if st.get("cq_d") == today or (prompt_day(now) and PROMPTS.get(now.weekday())):
        return                                   # on «poll» days there is no question (one bot post a day)
    st["cq_d"] = today
    if st.get("cq_mid"):
        try_delete(chat, st["cq_mid"])
    q = QUESTIONS[now.date().toordinal() % len(QUESTIONS)]
    try:
        st["cq_mid"] = api("sendMessage", chat_id=chat, **thr_kw(th), disable_notification=True,
                           text=f"💬 <b>Питання дня</b>\n\n{q}")["message_id"]
        bump(st, "ap_cq")
        auto_mark(st, "cq", st["cq_mid"], th)
    except Exception as e:  # noqa: BLE001
        print("bot: chat question failed", e)


NY_TEXT = ("🎄 <b>З прийдешнім Новим роком, херсонці!</b>\n\n"
           "Цей рік був важким, але ми трималися разом: повідомляли сусідам, коли зникало й поверталося світло, "
           "ділилися графіком із рідними й допомагали одне одному в чаті.\n\n"
           "«Світло Херсон» — сайт, бот і цей канал — робить Херсонець у вільний час. Без реклами: щодня перевіряє графік "
           "і оголошення ХМВА, щоб ви не шукали їх самі.\n\n"
           "Якщо сайт і бот допомагали вам цього року — підтримайте їх на новий рік, хоч 20 ₴ 💛\n\n"
           "Світла, тепла й тиші вам у новому році!")


XM_TEXT = ("🎄 <b>З Різдвом Христовим, херсонці!</b>\n\n"
           "Хай у кожному домі буде світло, тепло й тиша, а поруч — рідні.\n\n"
           "На свята сайт і бот працюють як завжди: стежать за графіком і оголошеннями ХМВА, щоб ви могли просто побути з родиною.\n\n"
           "💛 Якщо хочете зробити сайту маленький різдвяний подарунок — кнопка нижче. "
           "А найкращий подарунок — розповісти про нас сусідам.")
XM_ON = True                               # the owner approved XM_TEXT on 24.12.2026


def xmas_post(st, now=None, send=None):
    """25 December, 10:00–12:00: one quiet Christmas greeting in the channel with a gentle jar button and «share»."""
    now = now or datetime.datetime.now(KYIV)
    name = channel_name()
    key = f"xm{now.year}"
    if not XM_ON or not name or st.get("auto_off") or (now.month, now.day) != (12, 25) or not 10 <= now.hour < 16 or st.get(key):   # 10:00, or later that day if the loop was restarting
        return
    st[key] = 1
    share = "https://t.me/share/url?url=" + urllib.parse.quote(SITE) + "&text=" + urllib.parse.quote("Графік світла в Херсоні за адресою — зручно 💡")
    kb = {"inline_keyboard": [[{"text": "💛 Підтримати", "url": JAR}, {"text": "📤 Поділитися", "url": share}]]}
    r = (send or api)("sendMessage", chat_id="@" + name, text=XM_TEXT, disable_notification=True, reply_markup=kb)
    if isinstance(r, dict) and r.get("message_id"):
        POSTS.append(r["message_id"])


NY_ON = True                               # the owner approved NY_TEXT on 24.12.2026


def newyear_post(st, now=None, send=None, photo=None):
    """31 December, 11:00–13:00: one quiet New Year post in the channel, Viber and once in the neighbours' chat, with the jar (NY_ON: approved by the owner).
    In Telegram it goes under the picture brand.newyear; if the picture did not go — the text alone."""
    now = now or datetime.datetime.now(KYIV)
    name = channel_name()
    key = f"ny{now.year}"
    if not NY_ON or not name or st.get("auto_off") or (now.month, now.day) != (12, 31) or not 11 <= now.hour < 17 or st.get(key) or ab_line():   # 11:00, or later that day: after a restart or when an accident is over
        return
    st[key] = 1
    kb = {"inline_keyboard": [dn_amounts(DN_HOL), [{"text": "💛 Інша сума", "url": JAR}]]}
    photo, png, tall = photo or (None if send else send_photo), None, None
    if photo:
        try:
            import io

            import brand
            b, b2 = io.BytesIO(), io.BytesIO()
            brand.newyear(now.year + 1).save(b, "PNG")
            brand.newyear(now.year + 1, tall=True).save(b2, "PNG")
            png, tall = b.getvalue(), b2.getvalue()
        except Exception as e:  # noqa: BLE001
            print("bot: new year picture failed", str(e)[:80])

    def put(chat, text):
        if png:
            try:
                return photo(chat, png, caption=text, reply_markup=kb, name="novyi-rik.png")
            except Exception as e:  # noqa: BLE001
                print("bot: new year picture was not sent", str(e)[:80])
                if not isinstance(e, RuntimeError):            # no clear refusal: it may be posted already — never twice
                    return None
        return (send or api)("sendMessage", chat_id=chat, text=text, disable_notification=True, reply_markup=kb)
    r = put("@" + name, NY_TEXT)
    text = NY_TEXT + f"\n\n💛 Підтримати: {JAR}"      # Viber: the tall picture, Facebook: the wide one; another picture waits — the text alone, not to push it out
    try:
        queued = bool(tall and not st.get("vb_pic") and vb_pic_queue(st, tall, text, now.date(), now, prefix="novyi-rik", fb_png=png))
    except Exception as e:  # noqa: BLE001
        print("bot: new year picture for Viber failed", str(e)[:80])
        queued = False
    if not queued:
        vb(text, st)
    if isinstance(r, dict) and r.get("message_id"):
        POSTS.append(r["message_id"])
    if _chat():                                # most neighbours are in the chat, not in the channel (the owner agreed 29.12.2026)
        try:
            put(_chat(), NY_TEXT.replace("цей канал", "цей чат"))
        except Exception as e:  # noqa: BLE001
            print("bot: new year post in the chat failed", e)


MID_ON = True                              # the owner approved MID_TEXT and MID_ASK on 31.12.2026
MID_TEXT = ("✨ <b>Новий рік уже на порозі!</b>\n\n"
            "Херсонці, дякуємо, що цей рік ми пройшли разом. Нехай у новому буде світло в кожній оселі, тиша за вікном і рідні поруч.\n\n"
            "З Новим роком, сусіди! 🎄")
MID_ASK = "\n\n💛 Якщо хочете, зробіть «Світлу Херсон» перший подарунок у новому році, хоч 20 ₴."


def midnight_post(st, now=None, send=None):
    """31 December from 23:59, not later than 00:10: wishes in the channel and the neighbours' chat, without sound. Asked for at every turn of
    the loop (run_jobs is too rare for a minute). During an accident — the wishes alone, no money. Not to Viber: a post there rings at night."""
    now = now or datetime.datetime.now(KYIV)
    if (now.month, now.day, now.hour) == (12, 31, 23) and now.minute == 59:
        key = f"mid{now.year}"
    elif (now.month, now.day, now.hour) == (1, 1, 0) and now.minute < 10:
        key = f"mid{now.year - 1}"
    else:
        return
    name = channel_name()
    if not MID_ON or not name or st.get("auto_off") or st.get(key):
        return
    st[key] = 1
    try:                                       # neighbours without light, not by the schedule: no money either
        dark = any(sched_now(x, now)[0] in ("on", "maybe") and len(off_since(st, x, now)) >= ACC_MIN for x in subs())
    except Exception as e:  # noqa: BLE001
        print("bot: midnight post: reports not read", type(e).__name__)
        dark = False
    extra = {} if dark or ab_line() else {"reply_markup": {"inline_keyboard": [dn_amounts(DN_HOL), [{"text": "💛 Інша сума", "url": JAR}]]}}
    text = MID_TEXT if now.month == 12 else MID_TEXT.replace("уже на порозі", "настав")      # the loop was busy at 23:59: it goes out after midnight
    for chat in ["@" + name] + ([_chat()] if _chat() else []):
        try:
            r = (send or api)("sendMessage", chat_id=chat, text=text + (MID_ASK if extra else ""), disable_notification=True, **extra)
            if chat == "@" + name and isinstance(r, dict) and r.get("message_id"):
                POSTS.append(r["message_id"])
        except Exception as e:  # noqa: BLE001
            print("bot: midnight post failed", chat, e)


SUP_ON = True                              # the owner approved SUP_TEXT and the pictures on 01.01.2027 at 00:40
SUP_PIC = "img/once/pidtrymka-2027"
SUP_TEXT = ("🎄 З Новим роком, херсонці!\n\n"
            "Дякуємо, що минулого року ви були з нами: дивилися графік, писали, де є світло, і підказували сусідам.\n\n"
            "«Світло Херсон» робить один Херсонець у вільний час, безкоштовно й без реклами. "
            "Сайт щодня перевіряє графік і оголошення ХМВА, щоб вам не шукати їх самим.\n\n"
            "💛 Якщо він вам допомагає, підтримайте його:\n"
            f"☕ 20 ₴: {JAR}?a=20\n🥤 50 ₴: {JAR}?a=50\n🥐 100 ₴: {JAR}?a=100\n"
            "Підійде картка будь-якого банку.\n\n"
            "Немає змоги? Надішліть цей допис сусідові, це теж допомога.\n\n"
            "Світла, тепла й тиші вашій родині!")


def support_post(st, now=None, post=None):
    """1 January 2027 from 10:00 (after an accident — till 17:00), once: the support post in Viber and Facebook only; Telegram had its own at
    midnight. The pictures are in the repository already (img/once), so it does not wait in the queue of vb_pic."""
    now = now or datetime.datetime.now(KYIV)
    if not SUP_ON or now.date() != datetime.date(2027, 1, 1) or not 10 <= now.hour < 17 or st.get("sup27") or st.get("auto_off") or ab_line():
        return
    st["sup27"] = 1
    import viber
    if not (post or viber.post_picture)(st, RAW + SUP_PIC + ".jpeg", SUP_TEXT, thumb=RAW + SUP_PIC + "-mini.jpeg", fb_url=RAW + SUP_PIC + "-fb.jpeg") and not post:
        vb(SUP_TEXT, st, mirror_fb=False)          # Facebook was tried by post_picture itself


HOL_ON = True                              # the owner approved these four texts on 29.12.2026
HOLIDAYS = {                               # date → text; no posts asking for money on memorial days (24.02 etc.)
    "2027-02-14": ("💛 <b>З Днем закоханих, херсонці!</b>\n\n"
                   "Любов — це коли пишуть: «У тебе світло є?»\n\n"
                   "Надішліть рідним їхній графік. А якщо сайт допомагає і вам — підтримайте його, скільки не шкода."),
    "2027-03-01": ("🌱 <b>Зиму пройшли. Разом.</b>\n\n"
                   "Дякуємо всім, хто писав сусідам «світло дали» і підказував у чаті.\n\n"
                   "Якщо цієї зими ми вам допомогли — можна подякувати, хоч 20 ₴."),
    "2027-05-02": ("🐣 <b>Христос воскрес, херсонці!</b>\n\n"
                   "Миру, тепла і світла у ваш дім.\n\n"
                   "Якщо бажаєте, пригостіть сайт пасочкою: 20, 50 або 100 ₴ 💛"),
    "2027-05-09": ("🌷 <b>З Днем матері!</b>\n\n"
                   "Допоможіть мамі зберегти її адресу на сайті — графік відкриватиметься сам.\n\n"
                   "А якщо сайт корисний вашій родині — підтримайте його 💛"),
}


def holiday_post(st, now=None, send=None):
    """From 10:00 (or later that day: after a restart or when an accident is over): one quiet holiday post in the channel, Viber and
    the neighbours' chat, like the New Year one. Not during an accident; never in private messages."""
    now = now or datetime.datetime.now(KYIV)
    name, d = channel_name(), now.date().isoformat()
    if not HOL_ON or not name or st.get("auto_off") or d not in HOLIDAYS or not 10 <= now.hour < 17 or st.get("hol_d") == d or ab_line():
        return
    st["hol_d"] = d
    note = DN_HOL if d != "2027-03-01" else "Дякую за зиму"
    share = "https://t.me/share/url?" + urllib.parse.urlencode({"url": SITE, "text": "Графік світла в Херсоні за адресою — зручно 💡"})
    kb = {"inline_keyboard": [dn_amounts(note), [{"text": "💛 Інша сума", "url": JAR}, {"text": "📤 Поділитися", "url": share}]]}
    for chat in ["@" + name] + ([_chat()] if _chat() else []):
        try:
            r = (send or api)("sendMessage", chat_id=chat, text=HOLIDAYS[d], disable_notification=True, reply_markup=kb)
            if chat == "@" + name and isinstance(r, dict) and r.get("message_id"):
                POSTS.append(r["message_id"])
        except Exception as e:  # noqa: BLE001
            print("bot: holiday post failed", chat, e)
    vb(HOLIDAYS[d] + f"\n\n💛 Підтримати: {JAR}", st)


WATER_ON = True                            # the owner approved WATER_TEXT on 28.12.2026 00:23 («Да завтра»)
WATER_TEXT = ("💧 <b>Корисне для Херсона: показники води</b>\n\n"
              "Передавайте їх щомісяця, навіть якщо тимчасово не користуєтеся водою, — тоді рахунок буде за реальне споживання.\n"
              "• Кабінет: water.kherson.ua/new_cabinet/\n"
              "• Бот: Telegram @GKH_IN_UA_BOT · Viber chats.viber.com/gkh_in_ua\n"
              "• Контакт-центр: 8:00–17:00, 095 640 09 07 (є Viber); Viber також 050 396 90 91\n"
              "• Пункти обслуговування: Таврійський, Шуменський і Північний мікрорайони")


def water_post(st, now=None, send=None):
    """28 December from 10:00 (or later that day if the loop was restarting): one quiet post in the channel, Viber and Facebook."""
    now = now or datetime.datetime.now(KYIV)
    name = channel_name()
    if not WATER_ON or not name or st.get("auto_off") or now.date() != datetime.date(2026, 12, 28) or not 10 <= now.hour < 20 \
            or st.get("water28"):
        return
    st["water28"] = 1
    try:
        r = (send or api)("sendMessage", chat_id="@" + name, text=WATER_TEXT, disable_notification=True, disable_web_page_preview=True)
        if isinstance(r, dict) and r.get("message_id"):
            POSTS.append(r["message_id"])
    except Exception as e:  # noqa: BLE001
        print("bot: water post failed", str(e)[:80])
    vb(WATER_TEXT, st)


IDEAS_HELLO = ("🛠 <b>Нова тема: «Ідеї, побажання, помилки»</b>\n\n"
               "Тут можна написати розробнику сайту й бота «Світло Херсон»:\n"
               "• чого не вистачає або що зробити зручніше;\n"
               "• пошук не знайшов вашу вулицю чи будинок — напишіть, як шукали;\n"
               "• десь неправильна підчерга, години чи телефон.\n\n"
               "Розробник читає кожне повідомлення 💛")


def ideas_hello(st, now=None, send=None):
    """Once (approved by the owner on 24.12.2026): a quiet post in the chat's general topic about «🛠 Ідеї, побажання, помилки»."""
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    if st.get("ideas_hello") or st.get("auto_off") or not chat or not tp.get("ideas") or not 8 <= now.hour < 22:
        return
    base = links().get("chat", "").rstrip("/")
    if not base:
        return
    st["ideas_hello"] = 1
    kb = {"inline_keyboard": [[{"text": "🛠 Написати в тему", "url": f"{base}/{tp['ideas']}"}]]}
    try:
        (send or api)("sendMessage", chat_id=chat, text=IDEAS_HELLO, disable_notification=True, reply_markup=kb)
    except Exception as e:  # noqa: BLE001
        print("bot: ideas hello failed", e)


def tomorrow_channel(st, now=None, send=None):
    """At 20:00 one silent picture in the channel: tomorrow for every черга by the schedule (by підчерга once ХМВА announced).
    Once a day, never at night; the owner can stop all automatic posts with auto_off."""
    now = now or datetime.datetime.now(KYIV)
    today = now.date().isoformat()
    name = channel_name()
    if not name or st.get("auto_off") or not 20 <= now.hour < 22 or st.get("tmc_d") == today:
        return
    import card
    day = (now + datetime.timedelta(days=1)).date()
    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    if not any(q.get("times") for q in data.get("queues", [])):
        st["tmc_d"] = today
        return
    nj = _news()
    rows, ann = card.tomorrow_rows(data, nj, day)
    if not rows or not ann:
        # 27.12: «ХМВА ще не оголошувала» every evening was the least read post (70–80 views) — noise. The picture goes out only
        # when ХМВА announced tomorrow (it is watched until 22:00); otherwise nothing, the morning post has the day
        if not rows or (now.hour, now.minute) >= (21, 50):
            st["tmc_d"] = today
        return
    st["tmc_d"] = today
    png = card.render_tomorrow(day, data, nj)
    cap = (f"🌙 <b>Завтра, {day.day} {card.MONTHS[day.month - 1]}</b> — " +
           ("ХМВА вже оголосила відключення: ⬛ — світла не буде, 🟧 — можливо за графіком." if ann else
            "коли може не бути світла за графіком.\nХМВА ще не оголошувала відключень на завтра — щойно оголосить, бот напише підписаним, а сайт покаже.") +
           "\n\n🏠 Свою підчергу — за адресою на сайті. 🔔 Сповіщення — у боті @" + (links().get("bot") or "svitlokherson_bot"))
    row = [{"text": "🏠 Мій графік", "url": SITE}, {"text": "🔔 Сповіщення", "url": "https://t.me/svitlokherson_bot?start=pidpys"}]
    r = (send or send_photo)("@" + name, png, caption=cap, reply_markup={"inline_keyboard": [row]}, name=f"svitlo-zavtra-{day.isoformat()}.png")
    if isinstance(r, dict) and r.get("message_id"):
        POSTS.append(r["message_id"])
        st["posts"] = (st.get("posts", []) + POSTS)[-20:]
        POSTS.clear()
    try:
        vb_pic_queue(st, card.render_tomorrow_tall(day, data, nj), vb_tomorrow_text(day, data, nj), day, now, fb_png=png)   # Viber: tall, or it cuts the sides
    except Exception as e:  # noqa: BLE001
        print("bot: viber tomorrow failed", type(e).__name__)
        vb(vb_tomorrow_text(day, data, nj), st)


RAW = "https://raw.githubusercontent.com/svitlo-kherson/svitlo-kherson.github.io/main/"
VB_IMG = "img/vb"
VB_KEEP = 30          # days a posted picture stays online


def vb_shape(png):
    """PNG → the same picture in the shape of Viber's frame (card.viber_fit)."""
    import io
    import card
    from PIL import Image
    b = io.BytesIO()
    card.viber_fit(Image.open(io.BytesIO(png)).convert("RGB")).save(b, "PNG")
    return b.getvalue()


def vb_pic_queue(st, png, text, day, now, prefix="zavtra", fallback=True, fallback_text=None, fb_png=None, slot="vb_pic"):
    """Viber takes a picture only by a public link: save it into the repo (save.sh pushes img/vb), post it once it is online.
    slot "vb_city" — the separate queue of city news (a list, vb_city_pic)."""
    import viber
    if not ((viber.token() and viber.ON) or viber.facebook_enabled()):
        return
    d = ROOT / VB_IMG
    d.mkdir(parents=True, exist_ok=True)
    # a phone loads the picture only when its owner opens the channel: a deleted file is an empty grey place in the post (1.01.2027)
    for old in list(d.glob("*.png")) + list(d.glob("*.jpeg")):
        m = re.search(r"(\d{4}-\d\d-\d\d)(?:-mini)?\.jpeg$", old.name)          # Facebook keeps its own copy: «-fb» is not needed any more
        if not m or m.group(1) < (now.date() - datetime.timedelta(days=VB_KEEP)).isoformat():
            old.unlink()
    png = vb_shape(png)
    # Viber's channel posts take ONLY a JPEG (≤1 MB, the link ending in .jpeg) and a thumbnail JPEG ≤100 KB
    f = f"{VB_IMG}/{prefix}-{day.isoformat()}.jpeg"
    th = f"{VB_IMG}/{prefix}-{day.isoformat()}-mini.jpeg"
    (ROOT / f).write_bytes(to_jpeg(png, 1280, 85, 1000_000))
    (ROOT / th).write_bytes(to_jpeg(png, 400, 70, 100_000))
    pend = {"f": f, "th": th, "t": text, "since": int(now.timestamp()), "fb": fallback}
    if fb_png:                                    # Facebook shows a wide picture whole (and cuts a tall one): its own copy
        ff = f"{VB_IMG}/{prefix}-{day.isoformat()}-fb.jpeg"
        (ROOT / ff).write_bytes(to_jpeg(fb_png, 1280, 85, 1000_000))
        pend["fbf"] = ff
    if fallback_text:
        pend["ft"] = fallback_text
    if slot == "vb_city":
        st.setdefault(slot, []).append(dict(pend, late=480))
    else:
        st[slot] = pend
    return True


def to_jpeg(png, width, quality, limit):
    """PNG bytes → a JPEG no wider than width and under limit bytes (quality steps down if needed)."""
    import io
    from PIL import Image
    im = Image.open(io.BytesIO(png)).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    q = quality
    while True:
        b = io.BytesIO()
        im.save(b, "JPEG", quality=q, optimize=True, progressive=False)
        if b.tell() <= limit or q <= 40:
            return b.getvalue()
        q -= 10


def vb_today_pic(st, now, board=""):
    """The ONE morning post in Viber (and Facebook): today as a picture with a short text under it. People asked for fewer
    messages there (Viber can't send only «your» підчерга), so no separate long text; it is the fallback if the picture fails."""
    try:
        import card
        day = now.date()
        data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
        if not any(q.get("times") for q in data.get("queues", [])):
            return
        nj = _news()
        nx = {"next": nj} if nj.get("date") == day.isoformat() else {}
        png = card.render_tomorrow_tall(day, data, nx, title="Сьогодні")      # tall: Viber cuts the sides of a wide one
        wide = card.render_tomorrow(day, data, nx, title="Сьогодні")          # wide: Facebook shows it whole
        wl = wx_line(now)
        cap = (f"🌅 Світло в Херсоні — {day.day} {card.MONTHS[day.month - 1]}\n" + (re.sub(r"</?b>", "", html.unescape(wl)) + "\n" if wl else "") +
               "⬛ — оголосила ХМВА, світла не буде; 🟧 — можливо за графіком. Нові оголошення ХМВА — тут удень.\n"
               "🔔 Повідомлення лише для своєї підчерги — у Telegram-боті @svitlokherson_bot\n"
               + vb_ask(now)).rstrip()
        ad = ads.line(st, "am", now, plain=True)
        cap += ad if len(cap + ad) <= 768 else ""               # Viber takes 768 characters under a picture
        vb_pic_queue(st, png, cap, day, now, prefix="sogodni", fallback=True, fallback_text=board or None, fb_png=wide)
    except Exception as e:  # noqa: BLE001
        print("bot: viber today picture failed", type(e).__name__)


def _online(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=15) as r:
            return r.status == 200
    except Exception:  # noqa: BLE001
        return False


def vb_pic(st, now=None, online=None):
    """The queued picture → Viber as soon as GitHub serves it; after 30 minutes (or at night) the text alone, so nothing is lost."""
    pend = st.get("vb_pic")
    if pend and _vb_out(st, pend, now or datetime.datetime.now(KYIV), online):
        st.pop("vb_pic", None)


def _vb_out(st, pend, now, online=None, night=22):
    """One waiting picture: True — done with it (posted, or its text alone), False — it waits on. night — the hour after which nothing is posted."""
    import viber
    url = RAW + pend["f"]
    late = now.timestamp() - pend.get("since", 0) > pend.get("late", 1800) or now.hour >= night
    if (online or _online)(url):
        ok = viber.post_picture(st, url, pend["t"], thumb=RAW + pend["th"] if pend.get("th") else None,
                                fb_url=RAW + pend["fbf"] if pend.get("fbf") else None)
        if not ok and pend.get("fb", True):
            # post_picture already tried Facebook independently; keep the fallback Viber-only to avoid a duplicate.
            vb(pend.get("ft") or pend["t"], st, mirror_fb=False)
        return True
    if late and now.hour < night and pend.get("fb", True):
        vb(pend.get("ft") or pend["t"], st)
    return late


# ---------- the picture of the day (scripts/card.py) sent as a photo ----------
def send_photo(chat, png, caption="", reply_markup=None, name="svitlo.png", thread=None):
    """sendPhoto with the PNG bytes (multipart/form-data)."""
    import uuid
    b = uuid.uuid4().hex

    def build(kb):
        fields = {"chat_id": str(chat), "caption": tel_fix(caption) if caption else "", "parse_mode": "HTML", "disable_notification": "true",
                  "reply_markup": json.dumps(kb, ensure_ascii=False) if kb else "", "message_thread_id": str(thread or "")}
        parts = [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in fields.items() if v != ""]
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="photo"; filename="{name}"\r\nContent-Type: image/{'jpeg' if name.endswith('.jpg') else 'png'}\r\n\r\n'.encode() + png + b"\r\n")
        parts.append(f"--{b}--\r\n".encode())
        return urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/sendPhoto", data=b"".join(parts),
                                      headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    res = _tg_painted(build, reply_markup)
    if not res.get("ok"):
        raise RuntimeError(res)
    return res["result"]


def edit_photo(chat, mid, png, caption=""):
    """Put a picture into a message that is already posted (a text one too: editMessageMedia adds media to it). Nobody is notified."""
    import uuid
    b = uuid.uuid4().hex
    media = {"type": "photo", "media": "attach://pic", "caption": tel_fix(caption), "parse_mode": "HTML"}
    parts = [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
             for k, v in (("chat_id", chat), ("message_id", mid), ("media", json.dumps(media, ensure_ascii=False)))]
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="pic"; filename="svitlo.png"\r\nContent-Type: image/png\r\n\r\n'.encode()
                 + png + f"\r\n--{b}--\r\n".encode())
    res = _tg_open(urllib.request.Request(f"https://api.telegram.org/bot{TOKEN}/editMessageMedia", data=b"".join(parts),
                                          headers={"Content-Type": f"multipart/form-data; boundary={b}"}))
    if not res.get("ok"):
        raise RuntimeError(res)
    return res["result"]


HELLO_PNG = []


def greet(chat):
    """The first words of the bot, under its picture (brand.hello); without the picture if it did not go."""
    try:
        if not HELLO_PNG:
            import io

            import brand
            f = io.BytesIO()
            brand.hello().save(f, "PNG")
            HELLO_PNG.append(f.getvalue())
        send_photo(chat, HELLO_PNG[0], caption=WELCOME, reply_markup=MENU)
    except Exception as e:  # noqa: BLE001
        print("bot: greeting picture failed", str(e)[:80])
        api("sendMessage", chat_id=chat, text=WELCOME, reply_markup=MENU)


def send_card(chat, sub, address=""):
    try:
        import card
        png = card.render(sub, address=address)
        send_photo(chat, png, caption=f"🗓 Підчерга <b>{sub}</b> сьогодні. Перешліть рідним і сусідам 💛\nСвою чергу за адресою — {SITE}",
                   reply_markup={"inline_keyboard": [[{"text": "🗓 Мій графік", "callback_data": f"g_{sub}"}]]}, name=f"svitlo-{sub}.png")
    except Exception as e:  # noqa: BLE001
        print("bot: card failed", e)
        api("sendMessage", chat_id=chat, text="Не вдалося зробити картинку — ось графік текстом:\n\n" + status_folded(sub), reply_markup=status_kb(sub))


# ---------- @svitlokherson_bot Перекопська 146 — in any chat (inline mode; switched on once in @BotFather: /setinline) ----------
def _plain(t):
    return re.sub(r"<[^>]+>", "", t or "").replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def inline_results(text):
    """The answers to show above the keyboard: one for a found address / підчерга, several when the file is not sure, a hint otherwise."""
    text = (text or "").strip()[:80]
    out = []

    def art(rid, title, sub, line, desc=None):
        head, details = status_parts(sub)
        return {"type": "article", "id": rid[:60], "title": title[:100], "description": (desc or _plain(head).replace("\n", " "))[:200],
                "input_message_content": {"message_text": tel_fix(f"{head}\n\n{line}\n\n<blockquote expandable>{details}</blockquote>"),
                                          "parse_mode": "HTML", "link_preview_options": {"is_disabled": True}},
                "reply_markup": {"inline_keyboard": [[{"text": "🗓 Мій графік", "url": f"{SITE}?q={urllib.parse.quote(text or sub)}"},
                                                      {"text": "🤖 Бот", "url": f"https://t.me/{BOT_NAME}"}]]}}
    m = re.fullmatch(r"(?:підчерга\s*)?(\d)\s*[.,]\s*(\d)", text, re.I)
    if m and f"{m.group(1)}.{m.group(2)}" in subs():
        sub = f"{m.group(1)}.{m.group(2)}"
        return [art("s" + sub, f"Підчерга {sub}", sub, f"📍 Підчерга <b>{sub}</b>")]
    if len(text) >= 3:
        try:
            import addr
            r = addr.find_any(text, sentence=True)
            if r and r.get("sub"):
                name = addr.pretty(f"{r.get('street') or ''} {r.get('num') or ''}".strip()) or text
                return [art("a" + hashlib.md5(text.encode()).hexdigest()[:12], f"{name} — підчерга {r['sub']}", r["sub"],
                            f"📍 <b>{html.escape(name)}</b> — підчерга <b>{r['sub']}</b>")]
            for i, (st_, d, sb) in enumerate(addr.options(text)[:4]):
                nm = addr.pretty(st_)
                out.append(art(f"o{i}{sb}", f"{nm} ({d}) — підчерга {sb}" if d else f"{nm} — підчерга {sb}", sb,
                               f"📍 <b>{html.escape(nm)}</b>{(' · ' + html.escape(d)) if d else ''} — підчерга <b>{sb}</b>\n"
                               "<i>У файлі Херсонобленерго цей будинок записаний у кількох місцях — ваша та, чиї години збігаються.</i>"))
        except Exception as e:  # noqa: BLE001
            print("bot: inline lookup failed", e)
    if not out:
        out.append({"type": "article", "id": "hint", "title": "Напишіть адресу, наприклад: Перекопська 146",
                    "description": "або підчергу, наприклад 2.3 — і надішліть графік у цей чат",
                    "input_message_content": {"message_text": f"💡 Графік відключень світла за адресою — {SITE}\nАбо в Telegram: @{BOT_NAME}"},
                    "reply_markup": {"inline_keyboard": [[{"text": "🗓 Знайти свою чергу", "url": SITE}]]}})
    return out


def handle_inline(st, q):
    try:
        api("answerInlineQuery", inline_query_id=q["id"], results=inline_results(q.get("query", "")), cache_time=120, is_personal=False)
        bump(st, "inl")
        st.pop("inl_err", None)
    except Exception as e:  # noqa: BLE001
        print("bot: inline failed", e)
        if "too old" in str(e) or "query ID is invalid" in str(e):
            return    # typed while the bot was between its 2-minute rounds: Telegram already gave up, nothing to fix
        st["inl_err"] = [datetime.datetime.now(KYIV).strftime("%d.%m %H:%M"), str(e)[:300]]   # seen in bot.json — to fix quickly


# ---------- a line in the 30-minute reminder: what to do before the light goes ----------
PREP = [
    "🔋 Встигніть зарядити телефон і павербанк, набрати воду.",
    "🔋 Зарядіть телефон і павербанк; ліфтом зараз краще не користуватися.",
    "💧 Наберіть воду — без світла в багатоповерхівках часто не працюють насоси.",
    "🔌 Вимкніть із розеток потужну техніку: коли світло дадуть, стрибок напруги може її пошкодити.",
    "🍲 Встигніть зігріти їжу й чай — у термосі гаряче тримається довго.",
    "🔦 Покладіть ліхтарик під руку, а павербанк — на зарядку.",
]


# ---------- 🌅 the morning message (opt-in, «mo»): today's hours for the підчерга, at 6:30 ----------
def day_lines(sub, now):
    """Plain lines about today for one підчерга: announced by ХМВА and/or possible by the schedule."""
    ann = announced(sub) if _news().get("date") == now.date().isoformat() else []
    q = next((x for x in _queues() if str(x.get("q")) == sub.split(".")[0]), {})
    times = [tuple(t) for t in q.get("times") or []]
    fmt = lambda w: ", ".join(f"{a}–{'24:00' if b == '00:00' else b}" for a, b in w)  # noqa: E731
    lines = []
    if ann:
        lines.append(f"📢 ХМВА оголосила: <b>{fmt(ann)}</b>")
    nm, was = now.hour * 60 + now.minute, len(times)
    cross = lambda a, b: a[0] < b[1] and b[0] < a[1]  # noqa: E731
    # 31.12: «оголосила 06:00–09:00 · ще можливо 06:00–09:00», and at 6:30 «можливо 00:00–03:00»: only what is still to come and not announced
    times = [w for w in times if _iv(*w)[1] > nm and not any(cross(_iv(*w), _iv(a, b)) for a, b in ann)]
    if times:
        lines.append(("За графіком ще можливо: " if ann or len(times) < was else "За графіком можливо: ") + f"<b>{fmt(times)}</b>")
    elif was and not ann:
        lines.append("За графіком сьогодні відключень більше немає 🙂")
    if not lines:
        lines.append("За графіком відключень немає 🙂")
    return lines


def morning_digest(st, now=None):
    now = now or datetime.datetime.now(KYIV)
    if st.get("auto_off") or not (now.hour == 6 and now.minute >= 30 or now.hour == 7 and now.minute < 30):
        return
    today = now.date().isoformat()
    for h, e in list((st.get("sb") or {}).items()):
        if not e.get("mo") or e.get("md") == today:
            continue
        e["md"] = today
        uid = _dec(e.get("c", ""))
        mine = [x for x in e.get("s", []) if x in subs()]
        if not uid or not mine:
            continue
        parts = []
        for sub in mine[:SUBS_MAX]:
            parts.append(f"<b>Підчерга {named(st, h, sub)}</b>\n" + "\n".join(day_lines(sub, now)))
        hol = {(12, 25): "🎄 <b>З Різдвом Христовим!</b> ", (1, 1): "🎄 <b>З Новим роком!</b> "}.get((now.month, now.day), "")
        text = (f"{hol}🌅 <b>Доброго ранку!</b> Сьогодні, {_day(now.date())}:\n\n" + "\n\n".join(parts) +
                f"\n\n💡 {tip_of_day(now.date())}\n\n<i>Коли ХМВА оголосить точний час — я напишу.</i>")
        ask_t, ask_kb = month_ask(e, now, ask=not ab_line())
        if ask_kb:
            bump(st, "mask")
        else:
            ask_t, ask_kb = channel_invite(st, e, uid, now)
        text += ask_t
        try:
            mass_send(st, h, e.get("c", ""), text=text, disable_notification=True,
                reply_markup={"inline_keyboard": [[{"text": "🗓 Мій графік", "callback_data": f"g_{mine[0]}"},
                                                   {"text": "🖼 Картинка", "callback_data": f"pic_{mine[0]}"}],
                                                  [{"text": "Не надсилати зранку", "callback_data": "mo_off"}]] + ask_kb})
        except Exception as ex:  # noqa: BLE001
            if "403" in str(ex) or "blocked" in str(ex).lower() or "deactivated" in str(ex).lower():
                st["sb"].pop(h, None)


# ---------- 🗓 the personal week (Sunday 18–21, for subscribers; /tyzhden switches it off) ----------
def hist_record(st, now=None):
    """From 21:00 the day's hours without light per підчерга (announced by ХМВА, or the schedule on a day without announcements) are
    written to bot.json → hist (14 days). The schedule is what can be known — the facts from neighbours come separately."""
    now = now or datetime.datetime.now(KYIV)
    if now.hour < 21:
        return
    today = now.date().isoformat()
    hist = st.setdefault("hist", {})
    nj = _news()
    ad = nj.get("date") == today and any(it.get("subs") for p in nj.get("posts", []) if not p.get("cancel") for it in p.get("items") or [])
    day = {}
    for sub in subs():
        if ad:
            w = announced(sub)
        else:
            q = next((x for x in _queues() if str(x.get("q")) == sub.split(".")[0]), {})
            w = [tuple(t) for t in q.get("times") or []]
        day[sub] = sum(_iv(a, b)[1] - _iv(a, b)[0] for a, b in w)
    hist[today] = day
    for k in sorted(hist)[:-14]:
        hist.pop(k, None)


def week_all(st, now=None):
    """The last 7 recorded days for the site («Світло за тиждень»): {"from", "to", "m": {підчерга: minutes without light}}; {} when days are missing."""
    now = now or datetime.datetime.now(KYIV)
    hist = st.get("hist") or {}
    ds = sorted(hist)[-7:]
    if len(ds) < 7 or (datetime.date.fromisoformat(ds[-1]) - datetime.date.fromisoformat(ds[0])).days != 6 or (now.date() - datetime.date.fromisoformat(ds[-1])).days > 1:
        return {}
    return {"from": ds[0], "to": ds[-1], "m": {s: sum(hist[d].get(s, 0) for d in ds) for s in subs()}}


def week_minutes(st, sub, now):
    days = [(now.date() - datetime.timedelta(days=i)).isoformat() for i in range(7)]
    got = [(st.get("hist") or {}).get(d, {}).get(sub) for d in days]
    got = [g for g in got if g is not None]
    return (sum(got), len(got)) if got else (None, 0)


def weekly_personal(st, now=None):
    now = now or datetime.datetime.now(KYIV)
    w = now.strftime("%G-W%V")
    if not STATS_ON or st.get("auto_off") or now.weekday() != 6 or not 18 <= now.hour < 21:
        return
    fct = saved_facts()
    for h, e in list((st.get("sb") or {}).items()):
        if not e.get("wk", False) or e.get("wkd") == w:
            continue
        e["wkd"] = w
        uid = _dec(e.get("c", ""))
        mine = [x for x in e.get("s", []) if x in subs()]
        if not uid or not mine:
            continue
        lines = []
        for sub in mine[:SUBS_MAX]:
            mins, nd = week_minutes(st, sub, now)
            row = f"<b>{named(st, h, sub)}</b>: "
            row += (f"без світла ≈ <b>{round(mins / 60)} год</b> за {nd} {'день' if nd == 1 else 'дні' if 2 <= nd <= 4 else 'днів'} "
                    "(за оголошеннями ХМВА й графіком)") if mins is not None else "даних ще мало"
            fl = fact_line(fct.get(sub))
            if fl:
                row += "\n" + fl.replace("📊 За тиждень, зі слів сусідів: ", "📊 Зі слів сусідів: ")
            lines.append(row)
        try:
            mass_send(st, h, e.get("c", ""), disable_notification=True,
                text="🗓 <b>Ваш тиждень</b>\n\n" + "\n\n".join(lines) + "\n\nДякуємо, що з нами 💛 Сайт і бот безкоштовні й без реклами.",
                reply_markup={"inline_keyboard": [[{"text": "❤️ Подякувати", "callback_data": "don:week"}, {"text": "Не надсилати", "callback_data": "wk_off"}]]})
        except Exception as ex:  # noqa: BLE001
            if "403" in str(ex) or "blocked" in str(ex).lower() or "deactivated" in str(ex).lower():
                st["sb"].pop(h, None)


# ---------- 💛 «Ви допомогли сусідам»: on the 1st of the month, to those who reported light 3+ times (no names, no ranks) ----------
def count_reporter(st, uid):
    if not uid:
        return
    m = datetime.datetime.now(KYIV).strftime("%Y-%m")
    rc = st.setdefault("rc", {})
    e = rc.setdefault(who(uid), {"c": _enc(uid), "m": m, "n": 0})
    if e["m"] != m:
        e["m"], e["n"], e["told"] = m, 0, False
    e["n"] += 1


def monthly_thanks(st, now=None):
    now = now or datetime.datetime.now(KYIV)
    if st.get("auto_off") or now.day != 1 or not 11 <= now.hour < 13:
        return
    prev = (now.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")
    months = ["січні", "лютому", "березні", "квітні", "травні", "червні", "липні", "серпні", "вересні", "жовтні", "листопаді", "грудні"]
    word = months[int(prev[5:]) - 1]
    rc = st.get("rc") or {}
    for h, e in list(rc.items()):
        if e.get("m") != prev:
            if e.get("m", "") < prev:
                rc.pop(h, None)
            continue
        if e.get("told") or e.get("n", 0) < 3:
            continue
        e["told"] = True
        uid = _dec(e.get("c", ""))
        if not uid:
            continue
        n = e["n"]
        try:
            mass_send(st, "", e.get("c", ""), disable_notification=True,
                text=f"💛 <b>Дякуємо!</b> У {word} ви {n} {_times(n)} повідомили, є у вас світло чи ні.\n\n"
                     "Завдяки таким повідомленням сусіди бачать, де аварія, а графік «як справджується» стає точнішим. Ви допомагаєте всьому місту 🙏")
        except Exception:  # noqa: BLE001
            pass


# ---------- 🎒 a quiz for children on Saturday 11:00 in «Діти й школа» (Telegram shows the right answer and why) ----------
QUIZ = [
    ("Що споживає більше електрики?", ["Електрочайник", "Холодильник", "Роутер"], 0,
     "Чайник — близько 2000 Вт, але кипить лише кілька хвилин. Холодильник — 100–200 Вт, роутер — 5–10 Вт."),
    ("Скільки приблизно споживає LED-лампочка, що світить як стара на 60 Вт?", ["8–10 Вт", "60 Вт", "200 Вт"], 0,
     "Світлодіодна лампа світить так само, а бере в 6–7 разів менше. Тому від павербанка краще світити LED."),
    ("Що з цього можна довго живити від павербанка?", ["Роутер", "Обігрівач", "Праску"], 0,
     "Роутер бере 5–10 Вт — павербанка вистачить на години. Обігрівач і праска — понад 1000 Вт, павербанк таке не потягне."),
    ("Коли світло дали, як краще вмикати техніку?", ["По черзі", "Усе одразу", "Не важливо"], 0,
     "Якщо ввімкнути все разом, може вибити автомат. По черзі — безпечніше."),
    ("Де можна вмикати генератор?", ["Тільки надворі", "У коридорі", "На балконі з зачиненими вікнами"], 0,
     "Генератор виділяє чадний газ — без запаху і дуже небезпечний. Тільки надворі, подалі від вікон."),
    ("Скільки холодильник тримає холод без світла, якщо його не відчиняти?", ["Близько 4 годин", "10 хвилин", "Тиждень"], 0,
     "Близько 4 годин, а повна морозилка — до 48 годин. Тому без потреби дверцята не відчиняємо."),
    ("Що з'їдає більше заряду телефона?", ["Яскравий екран", "Темний екран", "Вимкнений екран"], 0,
     "Екран — найбільший споживач. Менша яскравість і режим енергозбереження подовжують роботу."),
    ("Пахне газом. Що робити?", ["Вийти й подзвонити 104", "Увімкнути світло, щоб роздивитися", "Подзвонити з квартири"], 0,
     "Іскра від вимикача чи телефона може підпалити газ. Спершу вийти, потім дзвонити 104."),
]


def weekly_quiz(st, now=None):
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    w = now.strftime("%G-W%V")
    if not ASK_ON:
        return
    if st.get("auto_off") or now.weekday() != 5 or not 11 <= now.hour < 13 or st.get("qz_w") == w or not tp.get("school") or not chat:
        return
    st["qz_w"] = w
    q, opts, right, why = QUIZ[now.isocalendar()[1] % len(QUIZ)]
    try:
        api("sendPoll", chat_id=chat, **thr_kw(topic_thread("school", tp)), question="🧠 Вікторина: " + q, options=[{"text": o} for o in opts],
            type="quiz", correct_option_id=right, explanation=why, is_anonymous=True, disable_notification=True)
    except Exception as e:  # noqa: BLE001
        print("bot: quiz failed", e)


def prune_group(st):
    now = time.time()
    g = st.get("grp") or {}
    for k in list(g):
        u = g[k]
        if now - max([u.get("j", 0), u.get("r", 0)] + u.get("m", []) + u.get("s", []) + u.get("k", []) + [x[1] for x in u.get("d", [])]) > 86400 * 2:
            del g[k]

def try_delete(chat, mid):
    try:
        api("deleteMessage", chat_id=chat, message_id=mid)
    except Exception:  # noqa: BLE001
        pass


def members(st):
    """How many people are in the chat and the channel — the site shows it («36 сусідів уже тут»). Once an hour."""
    if time.time() - st.get("members_t", 0) < 3600:
        return
    st["members_t"] = int(time.time())
    m = {}
    for key, cid in (("chat", _chat()), ("channel", "@" + channel_name() if channel_name() else "")):
        if cid:
            try:
                m[key] = int(api("getChatMemberCount", chat_id=cid))
            except Exception as e:  # noqa: BLE001
                print("bot: members failed", key, e)
    if m:
        st["members"] = m


MISSES = Path(__file__).resolve().parent.parent / "misses.json"


LEARNED = Path(__file__).resolve().parent.parent / "learned.json"


def learn_alias(nk, canon):
    """A new spelling that works for everybody (the site reads learned.json too). False if it was known."""
    try:
        d = json.loads(LEARNED.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        d = {}
    al = d.setdefault("aliases", {})
    if al.get(nk) == canon:
        return False
    al[nk] = canon
    if len(al) > 400:
        for k_ in list(al)[:-400]:
            al.pop(k_, None)
    d["about"] = "Spellings that the bot learned from people: what was typed (normalized) -> the street as the file has it. No people, no houses."
    LEARNED.write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return True


def norm_key(phrase):
    import addr
    return " ".join(w for w in addr.ns_of(phrase).split(" ") if len(w) > 1 and w not in addr.PREP_NS)


def learn_from_fix(st, uid, r):
    """A person did not find a street, then wrote it differently and it worked: that is a lesson. It becomes a rule when two
    different people taught the same one, and only if the two spellings look alike."""
    lm = (st.get("lastmiss") or {}).get(who(uid))
    if not lm or time.time() - lm["t"] > 900 or not r or r.get("learned"):
        return
    try:
        nk, canon = lm["nk"], r["street"]
        ck = norm_key(canon)
        if not nk or nk == ck or not ck:
            return
        h = who(uid)
        lesson(st, h, nk, canon, lm.get("ln"))
        st["lastmiss"].pop(h, None)
    except Exception as e:  # noqa: BLE001
        print("bot: learn_from_fix failed", e)


def lesson(st, h, nk, canon, lane=False):
    """One person (h) did not find «nk», then found the street «canon» (the file's name). A look-alike spelling becomes a rule when two
    different people taught it; an unrelated name (an old name → the new one) goes to rename_lesson, which needs more people."""
    import addr
    ck = norm_key(canon)
    if not nk or not ck or nk == ck or addr.gone_village(nk):      # «сонячне пионерска» must not become the city's Піонерська
        return
    if addr.lev(nk, ck) > max(3, len(ck) // 3) and nk[:4] != ck[:4]:
        rename_lesson(st, h, nk, canon, lane)
        return
    cand = st.setdefault("learn", {}).setdefault(nk, {}).setdefault(canon, [])
    if h not in cand:
        cand.append(h)
    if len(cand) >= 2 and learn_alias(nk, canon):
        print("bot: learned", nk, "->", canon)
    for k_ in list(st["learn"])[:-200]:
        st["learn"].pop(k_, None)


# ---------- 🏛 renamed streets from the city council's own news (miskrada-ks.gov.ua), once a day ----------
MR_SITE = "https://miskrada-ks.gov.ua"
MR_TG = "kherson_miskrada"                  # the same council's Telegram channel: used when the site refuses GitHub's servers
MR_WORDS = ("перейменовано", "перейменували", "перейменована")
RN_KIND = r"вулиц[яі]|провулок|проспект|бульвар|площа|проїзд|набережна|узвіз|тупик|заїзд|в\'їзд"
RN_RE = re.compile(r"(?:^|[\s🔹▫•\-–—])(" + RN_KIND + r")\s+([^;:\n()]{2,60}?)\s*(?:\(([^)]{2,80})\))?\s+перейменован\w*\s+на\s+"
                   r"(вулицю|провулок|проспект|бульвар|площу|проїзд|набережну|узвіз|тупик|заїзд)?\s*([^;\n.]{2,60}?)\s*(?:[;.\n]|$)", re.I | re.M)
HROMADA_VILLAGES = re.compile(r"старостинськ|Антонівк|Зеленівк|Комишан|Степанівк|Садов[еого]|Богданівк|Приозерн|Молодіжн|Придніпровськ|Інженерн|Петрівк|"
                              r"Наддніпрянськ|Сонячн(?:ий|ого) селищ|Велетенськ|Музиківк", re.I)


def parse_renames(page):
    """«вулиця Генерала Видригана перейменована на вулицю Широку» → [(«вулиця», «Генерала Видригана», «Широка», place)].
    The new name is put back from «на вулицю Широку» (accusative) to «Широка»; a name in the genitive («Івана Багряного») stays."""
    t = html.unescape(re.sub(r"<[^>]+>", "\n", page)).replace("’", "'").replace("ʼ", "'").replace("\xa0", " ")
    out = []
    for m in RN_RE.finditer(t):
        kind, old, place, kind2, new = m.group(1).lower(), m.group(2).strip(" ,«»\""), (m.group(3) or "").strip(), (m.group(4) or "").lower(), m.group(5).strip(" ,«»\"")
        ws = new.split()
        if kind2 in ("вулицю", "площу", "набережну", "") and ws and all(w.endswith("у") for w in ws) and not any(w[:1].isupper() and w.endswith(("ого", "ії")) for w in ws):
            new = " ".join(w[:-1] + "а" for w in ws)          # «Студентську» → «Студентська», «Молочну балку» → «Молочна балка»
        if old and new and old.lower() != new.lower():
            out.append((kind, old, new, place))
    return out


def city_renames(st, now=None, fetch=None):
    """Once a day (10–13): new news of the city council about renamed streets. A city street that the file still has under its old name
    is taught to the search by itself (the owner can undo it); a news item about the villages of the hromada is only shown to the owner
    with one «add» button. The first run only remembers the news that already exist."""
    now = now or datetime.datetime.now(KYIV)
    today = now.date().isoformat()
    if not 10 <= now.hour < 13 or st.get("mr_ok") == today or now.timestamp() - st.get("mr_t", 0) < 3600:
        return                             # read once a day; if the site did not answer, again in an hour (10, 11, 12)
    st["mr_d"], st["mr_t"] = today, int(now.timestamp())

    def get(url):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (svitlo-kherson bot; renamed streets)"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.read().decode("utf-8", "replace")
    fetch = fetch or get
    links = []
    try:
        for w in MR_WORDS:
            pg = fetch(MR_SITE + "/?s=" + urllib.parse.quote(w))
            for u in re.findall(r'href="(https://miskrada-ks\.gov\.ua/news/[^"#?]+)"', pg):
                if u not in links:
                    links.append(u)
    except Exception as e:  # noqa: BLE001
        e_site = e
        links = []
    else:
        e_site = None
    tg = {}
    if e_site is not None:                 # the city site does not let GitHub's servers in (403): the same news in the council's Telegram channel
        try:
            import news as _news_mod
            for w in ("перейменован", "перейменува"):
                for pid, _when, txt in _news_mod.posts(fetch(f"https://t.me/s/{MR_TG}?q=" + urllib.parse.quote(w))):
                    tg[f"https://t.me/{MR_TG}/{pid}"] = txt
            links = sorted(tg)
        except Exception as e2:  # noqa: BLE001
            e_site = e2 if not tg else None
        else:
            e_site = None
    if e_site is not None:
        e = e_site
        print("bot: city renames not read", str(e)[:100])
        st["mr_e"] = f"{type(e).__name__}: {str(e)[:80]}"      # what the public site answered (no secrets in it)
        st.setdefault("mr_bad", today)                          # the first day it did not work: watchdog.py waits 4 days
        return
    st["mr_ok"] = today            # read fine today (watchdog.py tells the owner if this stops for days)
    st.pop("mr_bad", None)
    st.pop("mr_e", None)
    seen = st.get("mr_seen")
    if seen is None:                       # the first time: what is there now was done by hand already
        st["mr_seen"] = links[-200:]
        print("bot: city renames — remembered", len(links), "news")
        return
    new_links = [u for u in links if u not in seen][:5]
    if not new_links:
        return
    import addr
    for u in new_links:
        seen.append(u)
        try:
            page = tg.get(u) or fetch(u)
        except Exception as e:  # noqa: BLE001
            print("bot: city renames page", str(e)[:80])
            seen.pop()
            continue
        pairs = parse_renames(page)
        if not pairs:
            continue
        villages = bool(HROMADA_VILLAGES.search(re.sub(r"<[^>]+>", " ", page)))
        added, todo, absent = [], [], []
        for kind, old, new, place in pairs:
            if place and "район" not in place.lower():
                continue                                           # «(Зеленівка)» — a village street
            if addr.street_only(new):
                continue                                           # the search already knows the new name
            rows = addr.city_rows(addr.street_only(old))
            names = sorted({r["street"] for r in rows})
            exact = sorted({n for n in names if norm_key(n) == norm_key(old)}) or \
                sorted({n for n in names if norm_key(re.split(r"[/(]", n)[0]) == norm_key(old)})
            if len(names) != 1 and len(exact) == 1:
                names = exact                                      # «Перекопська», not the corner «Перекопська/Матроська»
            if len(names) != 1:
                absent.append(f"{old} → {new}")
                continue
            if villages:
                todo.append([bot_norm(new), names[0], f"{old} → {new}"])
            elif learn_alias(bot_norm(new), names[0]):
                added.append((bot_norm(new), names[0], f"{old} → {new}"))
        if not (added or todo or absent):
            continue
        text = "🏛 <b>Міська рада перейменувала вулиці</b>\n" + html.escape(u) + "\n"
        if added:
            text += "\n✅ Бот сам додав у пошук (люди знайдуть і за новою назвою):\n" + "\n".join("• " + html.escape(x[2]) for x in added)
        if todo:
            text += "\n\n❓ У новині є й села громади — перевірте, що це вулиці Херсона, і натисніть «Додати»:\n" + "\n".join("• " + html.escape(x[2]) for x in todo)
        if absent:
            text += "\n\nℹ️ Цих вулиць немає у файлі Херсонобленерго ні під старою назвою — додавати нічого:\n" + "\n".join("• " + html.escape(x) for x in absent[:12])
        kb = [[{"text": f"❌ Скасувати {x[2]}"[:60], "callback_data": f"lx:{qpush(st, 'lrn_q', [x[0], x[1]])}"}] for x in added[:8]]
        if todo:
            kb.append([{"text": "✅ Додати в пошук", "callback_data": f"ra:{qpush(st, 'ra_q', [x[:2] for x in todo])}"}])
        for a_ in admins():
            try:
                api("sendMessage", chat_id=a_, text=text, disable_notification=True, disable_web_page_preview=True, reply_markup={"inline_keyboard": kb})
            except Exception as e:  # noqa: BLE001
                print("bot: city renames tell failed", e)
    st["mr_seen"] = seen[-200:]


def bot_norm(name):
    return norm_key(name)


GC_API = "https://svitlo-kherson.goatcounter.com/api/v0/stats/hits"


def site_lessons(st, now=None, fetch=None):
    """The site's searches (GoatCounter events, only street words — no houses, no people): «miss/вазоваа» = a visitor found nothing,
    «fix/вазоваа/ВазоваІ» = then found that street. Every 3 hours, with the bot's own misses: the same rules teach learned.json (typos
    from two visitors, renamings from three), and misses.json shows what is still not found. Needs the GOATCOUNTER_TOKEN secret
    (GoatCounter → API → a key that can read statistics); without it nothing happens."""
    now = now or datetime.datetime.now(KYIV)
    slot = f"{now:%Y-%m-%d}-{now.hour // 3}"
    tok = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
    if not (tok or fetch):
        return
    if not (st.get("site_r") or {}).get("ok", True):   # the last read failed: try again 20 minutes later, not in the next 3-hour slot
        if now.timestamp() < st.get("site_retry", 0):
            return
    elif st.get("site_s") == slot:
        return
    st["site_s"] = slot

    real = fetch is None
    hits = []
    try:
        if real:
            # the ids of «miss/…» and «fix/…» first, then their stats by id (short requests) — see gc_paths
            paths = gc_paths(st, tok, max_age=0)
            ids = {v: k for k, v in paths.items() if k.startswith(("miss/", "fix/"))}
            start = (now - datetime.timedelta(days=14)).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:00:00Z")
            for x in gc_hits(ids, start, tok):
                pth = str(x.get("path") or ids.get(x.get("path_id"), ""))
                if pth.startswith(("miss/", "fix/")):
                    hits.append((pth, int(x.get("count") or 0)))
        else:
            excl = []
            for _ in range(15):
                j = fetch(excl)
                for x in j.get("hits") or []:
                    excl.append(x.get("path_id"))
                    if x.get("event") and str(x.get("path", "")).startswith(("miss/", "fix/")):
                        hits.append((x["path"], int(x.get("count") or 0)))
                if not j.get("more"):
                    break
    except Exception as e:  # noqa: BLE001
        err = str(getattr(e, "code", "") or "") + " " + str(e)[:100]
        print("bot: site lessons not read", err.replace(tok, "***") if tok else err)
        n = (st.get("site_r") or {}).get("n", 0) + 1 if not (st.get("site_r") or {}).get("ok", True) else 1
        st["site_r"] = {"t": now.strftime("%d.%m %H:%M"), "ok": False, "n": n, "err": (err.replace(tok, "***") if tok else err).strip()[:80]}
        st["site_s"], st["site_retry"] = None, int(now.timestamp()) + 20 * 60
        return
    st.pop("site_retry", None)
    import addr
    files = {r["street"] for r in addr.rows()}
    m = st.setdefault("missn", {})
    today = now.date().isoformat()
    n_miss = n_fix = 0
    for path, c in hits:
        if c <= 0:
            continue
        if path.startswith("miss/"):
            key = path[5:].replace("_", " ").strip()
            if not 4 <= len(key) <= 40 or re.search(r"\d", key):
                continue
            e = m.setdefault(key, {"u": [], "d": today})
            e["u"] = [x for x in e["u"] if not x.startswith("site")][:6]
            e["u"] += [f"site{i}" for i in range(min(c, 6 - len(e["u"])))]
            e["nk"], e["d"] = norm_key(key), max(e.get("d") or today, today)
            n_miss += 1
        else:
            key, _, street = path[4:].partition("/")
            key, street = key.replace("_", " ").strip(), street.replace("_", " ").strip()
            if street not in files or not 4 <= len(key) <= 40:
                continue                                    # only a street the file really has
            for i in range(min(c, 12)):
                lesson(st, f"site{i}", norm_key(key), street)
            n_fix += 1
    print(f"bot: site lessons — {n_miss} not found, {n_fix} found after a miss")
    st["site_r"] = {"t": now.strftime("%d.%m %H:%M"), "ok": True, "miss": n_miss, "fix": n_fix}   # seen in bot.json: the key works


RENAME_MIN = 3        # different people who wrote an unknown name and then, within 15 min, one and the same found street
LANE_W = re.compile(r"(?i)(?<![а-яіїєґ])(пров(?:ул|\.|(?![а-яіїєґ]))|переул|пер\.|тупик|проїзд|проезд|узвіз|спуск)")


def rename_lesson(st, h, nk, canon, lane=False):
    """An old (renamed) name is not a typo: «Комкова 5» not found, then «Олександра Ковальова 5» found. It becomes a rule by itself
    only when RENAME_MIN different people did the same, nearly all of them went to that one street, the typed name is not a street of
    the file (nor a typo of one) and it is not a lane (a lane missing from the file must not get the subqueue of its big street).
    The owner is told and can undo it with one button."""
    try:
        import addr
        if len(nk) < 5 or lane or addr.street_only(nk):
            return
        if nk.split(" ")[-1].endswith("и") and not any(w.endswith("и") for w in norm_key(canon).split(" ")):
            return                                              # «Садовий 5» is a lane written without the word «провулок»
        near = addr.nearest_streets(nk)
        if near and near[0][0] <= max(2, len(nk) // 4):
            return                                              # a typo of a street that exists — the spelling rules decide
        for pair in addr.aliases() or []:                       # «сирофимовича» is Серафимовича (→ Ганни Барвінок, official), so
            for x in pair:                                       # whatever street people went to next, it must not become a rule
                xk = addr.ns_of(x)
                if abs(len(xk) - len(nk)) <= 3 and addr.lev(nk, xk) <= max(2, len(nk) // 4):
                    return
        ren = st.setdefault("ren", {})
        c = ren.setdefault(nk, {})
        if c.get("_no"):
            return                                              # the owner said this one is wrong
        u = c.setdefault(canon, [])
        if h not in u and len(u) < 12:
            u.append(h)
        c["_d"] = datetime.datetime.now(KYIV).date().isoformat()
        for k_ in sorted(ren, key=lambda x: ren[x].get("_d", ""))[:-200]:
            ren.pop(k_, None)
        allu = {x for k_, v in c.items() if not k_.startswith("_") for x in v}
        if len(u) >= RENAME_MIN and len(u) >= 0.75 * len(allu) and learn_alias(nk, canon):
            print("bot: learned a rename", nk, "->", canon)
            for e in (st.get("missn") or {}).values():
                if e.get("nk") == nk:
                    e["s"], e["to"] = f"learned (rename, {len(u)} people)", canon
            tell_learned(st, nk, canon, f"🤖 Бот сам вивчив нову назву: <b>«{html.escape(nk)}» → {html.escape(canon)}</b>\n"
                                        f"{len(u)} різних людей написали «{html.escape(nk)}», не знайшли, а потім написали «{html.escape(canon)}». "
                                        "Тепер це знаходиться на сайті й у боті. Якщо це помилка — натисніть кнопку, нічого іншого робити не треба.")
    except Exception as e:  # noqa: BLE001
        print("bot: rename_lesson failed", e)


def qpush(st, name, item):
    """Keep an item for an owner's button under a stable number (old buttons never point to another item). The last 60 are kept."""
    st[name + "_n"] = n = st.get(name + "_n", 0) + 1
    q = st.setdefault(name, {})
    if not isinstance(q, dict):
        q = st[name] = {}
    q[str(n)] = item
    for k_ in sorted(q, key=int)[:-60]:
        q.pop(k_, None)
    return n


def tell_learned(st, nk, canon, text):
    """Tell the owner(s) about a rule the bot learned by itself, with one «undo» button. Nothing is needed from them."""
    n = qpush(st, "lrn_q", [nk, canon])
    for a in admins():
        try:
            api("sendMessage", chat_id=a, text=text, disable_notification=True,
                reply_markup={"inline_keyboard": [[{"text": f"❌ Скасувати «{nk}» → {canon}"[:60], "callback_data": f"lx:{n}"}]]})
        except Exception as e:  # noqa: BLE001
            print("bot: tell_learned failed", e)


def unlearn_alias(nk, canon):
    try:
        d = json.loads(LEARNED.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return False
    if (d.get("aliases") or {}).get(nk) != canon:
        return False
    d["aliases"].pop(nk)
    LEARNED.write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return True


def owner_fix(st, chat, kind, n, j=0):
    """The owner's buttons under the bot's notes about streets: lx = undo a learned rule, la = «this is street X», ln = «not in the file»."""
    try:
        if kind == "lx":
            nk, canon = st["lrn_q"][str(n)]
            unlearn_alias(nk, canon)
            st.setdefault("ren", {}).setdefault(nk, {})["_no"] = True
            for e in (st.get("missn") or {}).values():
                if e.get("nk") == nk:
                    e["s"], e["to"] = "owner: not this street", None
            api("sendMessage", chat_id=chat, text=f"↩️ Скасовано: «{html.escape(nk)}» більше не веде до {html.escape(canon)}. Бот цього не вивчатиме знову.")
            return
        key, nk, cands = st["tri_q"][str(n)]
        e = (st.get("missn") or {}).get(key) or {}
        if kind == "la":
            canon = cands[j]
            learn_alias(nk, canon)
            e["s"], e["to"] = "learned (owner)", canon
            api("sendMessage", chat_id=chat, text=f"✅ Тепер «{html.escape(key)}» знаходиться як {html.escape(canon)} — на сайті й у боті.")
        else:
            e["s"] = "owner: not in the file"
            api("sendMessage", chat_id=chat, text=f"👌 «{html.escape(key)}» — не чіпаю. Сайт і далі чесно скаже «немає у списку Херсонобленерго».")
    except Exception as e:  # noqa: BLE001
        print("bot: owner_fix failed", e)
        api("sendMessage", chat_id=chat, text="Ця кнопка вже застаріла — нічого не змінено.")


NOT_STREET = re.compile(r"(?:під|под)?(?:черг|очеред)\w*$", re.I)       # 31.12: «Підчерга 6 3,світла немає» came to the owner as an unknown street «підчерга»


def note_miss(st, uid, phrase, raw=None):
    """A street that a person wrote and the bot could not find. Remembered: the words of the street and WHO (hashed) wrote them —
    never the house number, the sentence around it or a name. It goes to misses.json only when two different people wrote it."""
    try:
        import addr
        ws = [w.lower().replace("’", "'") for w in re.findall(r"[А-Яа-яІіЇїЄєҐґ'’ʼ\-]{3,}", phrase or "")]
        ws = [w for w in ws if w not in addr.STOPW and addr.ns_of(w) not in addr.PREP_NS][:3]
        ws = [w for w in ws if not NOT_STREET.match(w)]
        key = " ".join(ws)
        if not 4 <= len(key) <= 40 or addr.gone_village(raw or phrase):   # the street is right, the village is not in the file: no lesson
            return
        m = st.setdefault("missn", {})
        e = m.setdefault(key, {"u": [], "d": ""})
        e["nk"] = norm_key(key)
        h = who(uid)
        st.setdefault("lastmiss", {})[h] = {"nk": e["nk"], "t": time.time(),          # the next successful address of this person is a lesson
                                            **({"ln": 1} if LANE_W.search(raw or phrase or "") else {})}
        for k_ in list(st["lastmiss"])[:-300]:
            st["lastmiss"].pop(k_, None)
        if h not in e["u"] and len(e["u"]) < 6:
            e["u"].append(h)
        e["d"] = datetime.datetime.now(KYIV).date().isoformat()
        for k_ in sorted(m, key=lambda x: m[x]["d"])[:-300]:
            m.pop(k_, None)
    except Exception as e:  # noqa: BLE001
        print("bot: note_miss failed", e)


def misses_out(st):
    """What goes to the repository: only the streets that two different people wrote in the last two weeks."""
    today = datetime.datetime.now(KYIV).date()
    rows = []
    for k, e in (st.get("missn") or {}).items():
        try:
            age = (today - datetime.date.fromisoformat(e["d"])).days
        except Exception:  # noqa: BLE001
            continue
        if len(e["u"]) >= 2 and age <= 14:
            rows.append({"q": k, "status": e.get("s", "not checked yet"), **({"fixed_as": e["to"]} if e.get("to") else {})})
    rows.sort(key=lambda r: r["q"])
    return {"about": "Streets that people wrote and the bot could not find (two or more different people, last 14 days). No house numbers, no names.",
            "streets": rows[:60]}


def found_street(addr, key):
    """The streets that the search itself finds now by what was typed (a learned spelling, a typo, a Russian name)."""
    try:
        return sorted({h["street"] for h in addr.street_only(addr.apply_learned(key))})[:3]
    except Exception:  # noqa: BLE001
        return []


def known_street(addr, key):
    try:
        kw = [w for w in addr.ns_of(key).split(" ") if len(w) > 1]
        return sorted({h["street"] for h in addr.street_only(key) if kw and all(w in h["tk"] for w in kw)})[:3]
    except Exception:  # noqa: BLE001
        return []


def triage_misses(st, now=None):
    """Every 3 hours the bot looks at the streets that people could not find and fixes what needs no knowledge: a typo of a street that
    exists (two or more people, one clearly closest street). Renamed streets are learned from people (rename_lesson). The rest is told to
    the owner once, with buttons («this is street X» / «not in the file») — optional: nothing has to be done by hand."""
    now = now or datetime.datetime.now(KYIV)
    slot = f"{now:%Y-%m-%d}-{now.hour // 3}"
    if st.get("tri_s") == slot or not st.get("missn"):
        return
    st["tri_s"] = slot
    try:
        import addr
    except Exception:  # noqa: BLE001
        return
    fixed, open_ = [], []
    for key in [k_ for k_ in st["missn"] if NOT_STREET.match(k_)]:
        st["missn"].pop(key)
    for key, e in list(st["missn"].items())[:120]:
        if str(e.get("s", "")).startswith(("learned", "owner")):
            continue
        gone = addr.gone_name(key)
        if gone or addr.gone_village(key):         # 02.01: «бородина», «привокзална» — a real street that the file lacks: nothing to ask the owner, no look-alike to learn
            e["s"] = f"a real street, not in the file: {gone}" if gone else "a village that is not in the file"
            continue
        now_found = found_street(addr, key)
        if now_found and addr.ns_of(addr.parse(key)[0]) != addr.ns_of(key):       # a Russian name («железнодорожная») that the search reads by itself
            e["s"] = "in the file: " + " / ".join(now_found)
            continue
        cands = addr.nearest_streets(key)
        near = max(2, len(key) // 4)
        if cands and 0 < cands[0][0] <= near and (len(cands) == 1 or cands[1][0] - cands[0][0] >= 2) and len(e["u"]) >= 2:
            if learn_alias(e.get("nk") or norm_key(key), cands[0][1]):
                fixed.append((f"«{key}» → {cands[0][1]}", e.get("nk") or norm_key(key), cands[0][1]))
            e["s"], e["to"] = "learned", cands[0][1]
        elif known_street(addr, key) or now_found:  # the street is in the file — only the house or the choice between streets was unclear
            e["s"] = "in the file: " + " / ".join(known_street(addr, key) or now_found)
        elif not cands or cands[0][0] > max(3, len(key) // 3):
            e["s"] = "no close street in the file (a renamed street? not in the file?)"
            after = sorted(((len(v), k_) for k_, v in ((st.get("ren") or {}).get(e.get("nk") or norm_key(key)) or {}).items()
                            if not k_.startswith("_")), reverse=True)
            if len(e["u"]) >= 2:                    # what people wrote next (an old name → the new one?) — the owner may confirm it
                open_.append((f"«{key}» — немає схожої вулиці у файлі" + (f"; після неї писали: {', '.join(k_ for _, k_ in after[:2])}" if after else ""),
                              key, e.get("nk") or norm_key(key), [k_ for _, k_ in after[:2]]))
        else:
            e["s"] = "needs a look: " + " / ".join(n for _, n in cands[:2])
            if len(e["u"]) >= 2:
                open_.append((f"«{key}» — схоже на: " + " або ".join(n for _, n in cands[:2]), key, e.get("nk") or norm_key(key), [n for _, n in cands[:2]]))
    seen = st.setdefault("tri_seen", [])
    new = [x for x in open_ if x[0] not in seen]
    if (fixed or new) and admins():
        text = "🤖 <b>Бот переглянув вулиці, яких не знайшли люди</b>\n"
        kb = []
        if fixed:
            text += "\n✅ Сам виправив (тепер знаходяться на сайті й у боті):\n" + "\n".join("• " + html.escape(x[0]) for x in fixed[:15]) + "\n"
            for _, nk, canon in fixed[:4]:
                kb.append([{"text": f"❌ Скасувати «{nk}» → {canon}"[:60], "callback_data": f"lx:{qpush(st, 'lrn_q', [nk, canon])}"}])
        if new:
            text += "\n❓ Сам не зміг (двоє людей і більше):\n" + "\n".join("• " + html.escape(x[0]) for x in new[:15]) + \
                    "\n\nРобити нічого не треба: бот вивчить нову назву сам, коли троє різних людей після неї напишуть ту саму знайдену вулицю. " \
                    "Якщо знаєте відповідь — натисніть кнопку."
            for _, key, nk, cands in new[:6]:
                n = qpush(st, "tri_q", [key, nk, cands])
                kb += [[{"text": f"✅ «{key}» = {c}"[:60], "callback_data": f"la:{n}:{j}"}] for j, c in enumerate(cands[:2])]
                kb.append([{"text": f"✖ «{key}» — немає у файлі"[:60], "callback_data": f"ln:{n}"}])
        for a in admins():
            try:
                api("sendMessage", chat_id=a, text=text, disable_notification=True, **({"reply_markup": {"inline_keyboard": kb}} if kb else {}))
            except Exception as e:  # noqa: BLE001
                print("bot: triage note failed", e)
        st["tri_seen"] = (seen + [x[0] for x in new])[-100:]


# ---------- «Графік і насправді»: how the schedule came true, from what neighbours wrote (no addresses, no people) ----------
FX_DAYS = 7          # the facts shown are for the last 7 days
FX_KEEP = 14         # the outcomes are kept 14 days
FX_EARLY, FX_LATE = 15, 20   # minutes: light came back «вчасно» from 15 min before to 20 min after the end of the outage


def fact_track(st, now=None):
    """For every outage of a підчерга (by the schedule or announced by ХМВА) watch the reports: when two different neighbours say
    «світло є» after it began, the light came back — the first of them is the moment. After the outage: early / on time / late."""
    now = now or datetime.datetime.now(KYIV)
    t = time.time()
    fx = st.setdefault("fx", {})
    w = fx.setdefault("w", {})
    nm = now.hour * 60 + now.minute
    for sub in subs():
        k = sched_now(sub, now)
        if k[0] not in ("sched", "ann"):
            continue
        a, b = _iv(k[1], k[2])
        start_m = a if a <= nm else a - 1440       # minutes from today's midnight (the outage may have begun yesterday evening)
        midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
        st_ts = int((midnight + datetime.timedelta(minutes=start_m)).timestamp())
        key = f"{sub}|{st_ts}"
        if key not in w:
            w[key] = {"s": sub, "st": st_ts, "e": st_ts + (b - a) * 60, "k": k[0]}
    for key, rec in list(w.items()):
        sub = rec["s"]
        rs = [r for r in st.get("reports", []) if r["s"] == sub and r["t"] >= rec["st"]]
        users = {r["u"] for r in rs}
        rec["n"] = max(rec.get("n", 0), len(users))
        if not rec.get("back"):
            ons = sorted((r["t"], r["u"]) for r in rs if not r["off"] and r["t"] >= rec["st"] + 10 * 60)
            first = {}
            for tt, u in ons:
                first.setdefault(u, tt)
            if len(first) >= 2:
                rec["back"] = min(first.values())
        if rec.get("back") and t > rec["e"] or t > rec["e"] + 3 * 3600:
            w.pop(key, None)
            day = datetime.datetime.fromtimestamp(rec["st"], KYIV).date().isoformat()
            if rec.get("back"):
                m = round((rec["back"] - rec["e"]) / 60)
                o = "early" if m < -FX_EARLY else "late" if m > FX_LATE else "on"
                fx.setdefault("done", []).append([day, sub, o, m])
            elif rec.get("n", 0) >= 2:
                offs_after = {r["u"] for r in rs if r["off"] and r["t"] > rec["e"] + FX_LATE * 60}
                if len(offs_after) >= 2:
                    fx.setdefault("done", []).append([day, sub, "late", None])
    cut = (now.date() - datetime.timedelta(days=FX_KEEP)).isoformat()
    fx["done"] = [x for x in fx.get("done", []) if x[0] >= cut][-3000:]
    fx["acc"] = [x for x in fx.get("acc", []) if x[0] >= cut][-1000:]


def facts(st, now=None):
    """{підчерга: {n, on, early, late, lm (average minutes late), acc}} for the last FX_DAYS days, only where there is enough to say."""
    now = now or datetime.datetime.now(KYIV)
    cut = (now.date() - datetime.timedelta(days=FX_DAYS)).isoformat()
    fx = st.get("fx") or {}
    out = {}
    for d, sub, o, m in fx.get("done", []):
        if d < cut:
            continue
        e = out.setdefault(sub, {"n": 0, "on": 0, "early": 0, "late": 0, "lm": [], "acc": 0})
        e["n"] += 1
        e[o] += 1
        if o == "late" and m:
            e["lm"].append(m)
    for d, sub in fx.get("acc", []):
        if d >= cut:
            out.setdefault(sub, {"n": 0, "on": 0, "early": 0, "late": 0, "lm": [], "acc": 0})["acc"] += 1
    for e in out.values():
        e["lm"] = round(sum(e["lm"]) / len(e["lm"]) / 5) * 5 if e["lm"] else 0
    return {k: v for k, v in sorted(out.items()) if v["n"] >= 3 or v["acc"]}


def fact_line(f):
    """One plain line: «За тиждень (зі слів сусідів): світло давали вчасно 5 разів з 7, пізніше — 2 (в середньому на 30 хв)»."""
    if not f or not STATS_ON:
        return ""
    parts = []
    if f["n"] >= 3:
        parts.append(f"світло давали вчасно {f['on'] + f['early']} {_times(f['on'] + f['early'])} з {f['n']}")
        if f["late"]:
            parts.append(f"пізніше — {f['late']}" + (f" (в середньому на {f['lm']} хв)" if f["lm"] else ""))
    if f["acc"]:
        parts.append(f"аварій не за графіком — {f['acc']}")
    return "📊 За тиждень, зі слів сусідів: " + ", ".join(parts) + "." if parts else ""


def _times(n):
    return "раз" if n % 10 == 1 and n % 100 != 11 else "рази" if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else "разів"


# ---------- 🔴 the automatic red bar: an accident now (site, pinned board, bot answers) ----------
# Shows by itself when ХМВА / Херсонобленерго wrote about emergency outages (news.json, read by news.py from their channels) or when
# neighbours of 2+ підчерги report no light although it is due (BIG_MIN each, like the big-accident post); goes away by itself.
# No posts anywhere: only the bar. The owner's /alert (alert.json) is shown instead of it while set.
AB_ON = True
AB_SUBS = 2            # підчерги with BIG_MIN+ neighbours without light
AB_QUEUES = 2          # …and they are of this many different черги: 4.2 and 4.3 alone are not «аварія в Херсоні»
AB_WAIT = 10 * 60      # neighbours only: the signal must hold this long first — ХМВА may announce the outage a few minutes after it began
AB_QUIET = 10 * 60     # no signal for this long → the bar goes (reports already count for an hour, so ~an hour after the last «немає»)
AB_MAX = 4 * 3600      # never longer than this in one go (a stuck signal); then 30 minutes without it
AB_OFFICIAL = 3 * 3600 # an official post about an accident counts this long (unless a later post says light is back)
EMERG = re.compile(r"аварійн\w*\s+(?:відключ|знеструм)|екстрен\w*\s+відключ|\bГАВ\b|графік\w*\s+аварійн|перебо\w*\s+(?:зі?|із|в|у)\s+(?:електропостач|світл|електроенерг|енергопостач)"
                   r"|знеструмл\w*\s+(?:частин|ряду|кількох|більшост|міст|громад|херсон)|(?:частина|більшість)\s+(?:міста|громади)\s+без\s+світла", re.I)
# light is back — done, not promised: «відновлення електропостачання триватиме до завтра» (27.12) is the opposite
BACK_DONE = r"(?:відновлено|відновили|відновлене|повернули|повернуто|подали|подано|заживили|заживлено|увімкнули|ввімкнули)"
BACK = re.compile(BACK_DONE + r"\s+(?:[\w’'-]+\s+){0,3}?(?:електропостач|світл|енергопостач|живлен|подач\w*\s+електро)"
                  r"|(?:електропостачання|світло|енергопостачання|живлення)\s+(?:[\w’'-]+\s+){0,3}?" + BACK_DONE +
                  r"|скасован\w*\s+(?:ГАВ|графік\w*\s+аварійн|аварійн)|(?:повертаємо|повертаємось|повернулися)\s+до\s+(?:графік|ГПВ)"
                  r"|діють\s+(?:графіки\s+погодинн|ГПВ)", re.I)
NOT_YET = re.compile(r"\bне\s+(?:вдалося\s+)?(?:відновлено|відновили|повернули|повернуто|подали|подано|дали|увімкнули)|ще\s+не|триватим|трива[єю]|очіку[єю]ть?ся|орієнтовн|планують|до\s+(?:другої|першої)?\s*половини|щонайменше", re.I)
AB_NOW = {}
AB_LONG = [0]   # an official post says it will take long («триватиме щонайменше до завтра»): hold the bar until then
AB_LONGWIN = 18 * 3600
AB_LONGTXT = re.compile(r"триватим|щонайменше|до\s+(?:ранку|завтра|другої\s+половини|кінця\s+(?:дня|доби|тижня))|завтрашн|кілька\s+(?:днів|діб)|декілька\s+(?:днів|діб)", re.I)
BACK_ONLY = lambda tx: bool(BACK.search(tx) and not NOT_YET.search(tx))  # noqa: E731
AB_BACK = [0]   # when the latest official «відновлено» post came (it is newer than any accident post)


def ab_official(now, nj=None):
    """(«18:12», url, «YYYY-MM-DD») for the latest official accident post, or None."""
    nj = _news() if nj is None else nj
    rows = []
    for p in list(nj.get("city") or []) + list(nj.get("posts") or []):
        try:
            t = datetime.datetime.fromisoformat(f'{p.get("d") or nj.get("date")}T{p["at"]}').replace(tzinfo=KYIV)
        except Exception:  # noqa: BLE001
            continue
        tx = p.get("text") or ""
        win = AB_LONGWIN if AB_LONGTXT.search(tx) and not BACK_ONLY(tx) else AB_OFFICIAL
        if not 0 <= (now - t).total_seconds() < win:
            continue
        if BACK.search(tx) and not NOT_YET.search(tx):
            rows.append((t, "back", p))
        elif (p.get("kind") == "power" or EMERG.search(tx)) and not (news_mod() and news_mod().ADVICE.search(tx) and not EMERG.search(tx)):
            rows.append((t, "acc", p))
    for g in nj.get("grid") or []:            # damage to the grid: counts, but its post (about a strike) is never linked
        try:
            t = datetime.datetime.fromisoformat(f'{g["d"]}T{g["at"]}').replace(tzinfo=KYIV)
        except Exception:  # noqa: BLE001
            continue
        if 0 <= (now - t).total_seconds() < AB_OFFICIAL:
            rows.append((t, "acc", {}))
    if not rows:
        return None
    t, k, p = max(rows, key=lambda x: x[0])
    if k == "back":
        AB_BACK[0] = t.timestamp()
        return None
    if AB_LONGTXT.search(p.get("text") or ""):
        AB_LONG[0] = t.timestamp() + AB_LONGWIN    # «відновлення триватиме до завтра»: the bar holds that long (unless «відновлено»)
    nm = news_mod()
    if nm and nm.DANGER.search(p.get("text") or ""):
        return f"{t:%H:%M}", "", t.date().isoformat()  # a post that speaks of shelling: counted, never linked
    return f"{t:%H:%M}", p.get("url") or "", t.date().isoformat()


def news_mod():
    try:
        import news
        return news
    except Exception:  # noqa: BLE001
        return None


def ab_neighbours(st, now):
    """[(підчерга, people)] where BIG_MIN+ neighbours have no light although it is due by the schedule and ХМВА."""
    t = now.timestamp()
    out = []
    for sub in subs():
        off, on = off_since(st, sub, now), live_users(st, sub, t)[1]
        if len(off) >= BIG_MIN and len(off) > 2 * len(on) and sched_now(sub, now)[0] == "on" \
                and not near_off(sched_now(sub, now), now) and not ended_recently(sub, now):
            out.append((sub, len(off)))
    return sorted(out, key=lambda x: -x[1])


# 02.01.2027: the light comes back number by number, the official «відновлено» comes hours later or never
NB_END_ON = True           # the red bar goes by the neighbours' words: the owner said yes on 02.01.2027, 14:12
NB_END_SUBS, NB_END_DARK, NB_END_HOLD = 12, 3, 15 * 60      # «є» sure in 12+ of 18 підчерги, «немає» in 3 at most, for 15 minutes


def nb_end_need(now):
    """12 of 18; with an announced outage going on — the same two thirds of the rest."""
    n = sum(1 for s_ in subs() if sched_now(s_, now)[0] != "ann")
    return -(-NB_END_SUBS * n // 18)


def light_back(st, now):
    """(підчерги where the light is surely back, підчерги still without it) by the neighbours, during an accident."""
    t, back, dark = now.timestamp(), [], []
    for sub in subs():
        if sched_now(sub, now)[0] == "ann":     # only an announced outage explains the dark; the bare schedule is not in force in an accident
            continue
        off, on = live_users(st, sub, t)
        if back_sure(st, sub, now):
            back.append(sub)
        elif len(off) >= 2 and len(off) > 2 * len(on):
            dark.append(sub)
    return back, dark


def still_dark(st, now):
    """An official accident older than AB_OFFICIAL is not over: in the last hour neighbours of 3+ підчерги in 2+ черги write «немає»
    (2+ people each, more than twice as many as «є», light due now), and fewer підчерги say that the light is back."""
    t, dark = now.timestamp(), []
    for sub in subs():
        k = sched_now(sub, now)
        if k[0] != "on" or near_off(k, now) or ended_recently(sub, now):
            continue
        off, on = off_since(st, sub, now), live_users(st, sub, t)[1]
        if len(off) >= 2 and len(off) > 2 * len(on):
            dark.append(sub)
    return len(dark) >= 3 and len({x.split(".")[0] for x in dark}) >= AB_QUEUES and len(dark) > len(ab_on_subs(st, now))


def ab_on_subs(st, now):
    """Підчерги, де щонайменше 2 сусіди пишуть, що світло є (і таких більше, ніж «немає»)."""
    t = now.timestamp()
    out = []
    for sub in subs():
        off, on = live_users(st, sub, t)
        if len(on) >= 2 and len(on) > len(off):
            out.append(sub)
    return out


def acc_bar(st, now=None, nj=None):
    """The bar now: {"why": "official"|"neighbours", "at", "at_date", "url", "subs", "since", "until"} or None."""
    global AB_NOW
    now = now or datetime.datetime.now(KYIV)
    t = int(now.timestamp())
    b = st.setdefault("ab", {})
    if not AB_ON:
        b.clear()
        AB_NOW = {}
        return None
    AB_BACK[0] = 0
    AB_LONG[0] = 0
    try:
        off = ab_official(now, nj)
    except Exception as e:  # noqa: BLE001
        print("bot: acc bar official failed", e)
        off = None
    try:
        nb = ab_neighbours(st, now)
    except Exception as e:  # noqa: BLE001
        print("bot: acc bar neighbours failed", e)
        nb = []
    if len({s_.split(".")[0] for s_, _ in nb}) < AB_QUEUES:
        nb = []
    if off or len(nb) < AB_SUBS:
        b.pop("wait", None)
    elif not b.get("since") and t - b.setdefault("wait", t) < AB_WAIT:
        nb = []
    if AB_LONG[0] > t:
        b["hold"], b["hold_at"] = max(b.get("hold", 0), int(AB_LONG[0])), off[0] if off else b.get("hold_at")
        b["hold_date"] = off[2] if off else b.get("hold_date")
    if AB_BACK[0]:
        b.pop("hold", None)                   # «відновлено»: no more holding
    if not off and b.get("hold", 0) > t and b.get("hold_at"):
        try:
            on_s = ab_on_subs(st, now)
        except Exception as e:  # noqa: BLE001
            print("bot: acc bar on-subs failed", e)
            on_s = []
        if len(on_s) >= 3:
            b.pop("hold", None)               # the post scrolled out and 3+ підчерги already report light back
            if len(nb) >= AB_SUBS:
                b["since"] = t                # switch straight to «neighbours» without a 30-min gap
        else:
            hold_date = b.get("hold_date")
            if not hold_date:                  # older saved state: infer the date from its hold expiry
                try:
                    hold_date = datetime.datetime.fromtimestamp(b["hold"] - AB_LONGWIN, KYIV).date().isoformat()
                except (TypeError, ValueError, OSError):
                    hold_date = now.date().isoformat()
            off = (b["hold_at"], "", hold_date)    # the long official post scrolled out of news.json — it still holds
    if off and b.get("nb_end") == [off[0], off[2]]:
        off = None                            # this very message: the neighbours said the light is back; a newer one starts a new bar
    back, dark = [], []
    if off and b.get("since"):
        try:
            back, dark = light_back(st, now)
        except Exception as e:  # noqa: BLE001
            print("bot: acc bar light back failed", e)
        if NB_END_ON and len(back) >= max(6, nb_end_need(now)) and len(dark) <= NB_END_DARK:
            if t - b.setdefault("nb_w", t) >= NB_END_HOLD:
                nb_end = [off[0], off[2]]
                b.clear()
                b.update(cool=t, nb_end=nb_end, nb_t=t)
                AB_NOW = {}
                return None
        else:
            b.pop("nb_w", None)
    if not off and b.get("since") and b.get("ofc") and not AB_BACK[0] and not b.get("nb_end"):
        # 02.01.2027, the owner: «держать, пока пишут немає». The official post is 3 h old, nobody said the light is back, people still have none
        try:
            off = tuple(b["ofc"]) if still_dark(st, now) else None
        except Exception as e:  # noqa: BLE001
            print("bot: acc bar still dark failed", e)
    if TRUTH:
        nb = []                               # neighbours alone: never «аварійні відключення в Херсоні»
        if not off and b.get("since"):
            b["seen"] = 0                     # the official post is over: the bar goes at once, not ten minutes as «за повідомленнями сусідів»
    sig = bool(off) or len(nb) >= AB_SUBS
    if b.get("since") and AB_BACK[0] >= b["since"] - 600:
        sig = False                       # ХМВА: «світло відновлено» — the bar goes now, whatever the old reports say
        b["seen"] = 0
    if b.get("since") and not sig and AB_NOW.get("why") == "neighbours" and AB_NOW.get("subs") \
            and all(sched_now(x, now)[0] in ("ann", "sched") for x in AB_NOW["subs"]):
        b["seen"] = 0                     # ХМВА announced it after all: a planned outage, the bar goes at once
    if b.get("since") and ((t - b["since"] > AB_MAX and not off) or (not sig and t - b.get("seen", 0) > AB_QUIET)):   # AB_MAX: only a neighbours-only bar
        nb_end, nb_t = b.get("nb_end"), b.get("nb_t")
        b.clear()
        if nb_end:
            b.update(nb_end=nb_end, nb_t=nb_t)
        b["cool"] = t                     # it ended: a new bar only on a signal that is still there after the cool-down
    if sig:
        # after a bar ended: again only after 30 minutes, or at once on a new official post
        if not b.get("since") and (t - b.get("cool", 0) >= 30 * 60 or off and off[0] != b.get("last_off")):
            b["since"] = t
        if b.get("since"):
            b["seen"] = t
    if not b.get("since"):
        AB_NOW = {}
        return None
    if off:
        b["last_off"], b["ofc"] = off[0], list(off)
    r = {"why": "official" if off else "neighbours", "since": datetime.datetime.fromtimestamp(b["since"], KYIV).strftime("%H:%M"),
         "subs": [s_ for s_, _ in nb][:8], "until": (now + datetime.timedelta(minutes=30)).isoformat(timespec="minutes")}
    if off:
        r.update(at=off[0], url=off[1], at_date=off[2])
        if back:
            r.update(back=back, dark=dark)
    AB_NOW = r
    return r


def ab_line(html_=True):
    """One line for the bot's answers and the pinned board while the bar is up; '' otherwise."""
    a = AB_NOW
    if not a:
        return ""
    who_ = f"за офіційним повідомленням {ab_when(a)}" if a.get("why") == "official" else \
        ("за повідомленнями сусідів" + (f" (підчерги {', '.join(a['subs'])})" if a.get("subs") else ""))
    b_, _b = ("<b>", "</b>") if html_ else ("", "")
    return (f"🔴 {b_}Зараз аварійні відключення в Херсоні — графік може не діяти{_b} ({who_}).\n"
            "Світла немає не за графіком? 📞 1549 або (0552) 48-06-20")


def ab_when(a):
    """A clear source date and time, with a time-only fallback for older in-memory callers."""
    d = a.get("at_date") or ""
    try:
        d = datetime.date.fromisoformat(d).strftime("%d.%m.%Y")
    except (TypeError, ValueError):
        d = ""
    return (f"від {d} о " if d else "о ") + str(a.get("at") or "")


# The same bar in the Telegram channel and Viber (27.12, the owner asked for it). Channel: one quiet post, pinned silently — it sits
# on top of the channel like the bar on the site; when the bar goes, it is unpinned and deleted. Viber can't pin or delete: one
# quiet post when it starts and one «✅» when it ends — and none at all when the big-accident post already told Viber about it.
AB_POST_ON = True      # the owner saw the texts and approved them on 27.12.2026 («пусть везде и всегда будет актуальная инфа»)
AB_POST_DAY = 3


def ab_takes(st, p, now):
    """Will the red accident post carry this official message (so that no plain copy of it is posted)? 01.01.2027: the plain text came
    out first, in Viber and Facebook 4 minutes before the red picture — the owner saw an accident post without a picture."""
    if not (AB_ON and AB_POST_ON and AB_NOW.get("why") == "official") or p.get("kind") != "power" or st.get("auto_off") or not channel_name():
        return False
    q = st.get("abp") or {}
    if not (q.get("mid") and q.get("since") == AB_NOW.get("since")):        # not up yet: will ab_channel post it?
        if not 7 <= now.hour < 22 or q.get("d") == now.date().isoformat() and q.get("n", 0) >= AB_POST_DAY:
            return False
    try:
        return (AB_NOW.get("at"), AB_NOW.get("at_date")) == (p.get("at"), p.get("d")) and bool(ab_official(now, {"city": [p]}))
    except Exception:  # noqa: BLE001
        return False


def ab_src(st, a):
    """The official message itself for the red post — only while it is the one the bar stands on."""
    x = st.get("ab_src") or {}
    return x if a.get("why") == "official" and (x.get("at"), x.get("d")) == (a.get("at"), a.get("at_date")) else {}


def ab_viber_text(a, src=None):
    return ab_post_text(a, src).replace("\n\n<i>Це повідомлення зникне само, коли аварію усунуть.</i>", "")


def ab_back_lines(a):
    """«Where the light is back», for the red post: the neighbours' words, named so."""
    return (f"👥 <b>Сусіди пишуть:</b>\n💡 світло вже є: <b>{', '.join(a['back'])}</b>\n" +
            (f"🔌 ще немає: <b>{', '.join(a['dark'])}</b>\n" if a.get("dark") else "") + "\n")


def ab_post_text(a, src=None):
    said = ""
    if src:
        said = src["text"] + (f' <a href="{html.escape(a["url"])}">джерело</a>' if a.get("url") else "") + "\n\n"
    who_ = f"за офіційним повідомленням {ab_when(a)}" if a.get("why") == "official" else \
        ("за повідомленнями сусідів" + (f": підчерги {', '.join(a['subs'][:6])}" if a.get("subs") else ""))
    return (f"🔴 <b>Зараз аварійні відключення в Херсоні — графік може не діяти</b>\n"
            f"<i>{html.escape(who_)}</i>\n\n" + said +
            "Світла немає не за графіком? 📞 Херсонобленерго: 1549 або (0552) 48-06-20\n"
            f"🏠 Ваша підчерга і що пишуть сусіди: {SITE}\n\n"
            "<i>Це повідомлення зникне само, коли аварію усунуть.</i>")


def ab_end_text(b, nb=False):
    if nb:
        return (f"💡 {datetime.datetime.now(KYIV):%H:%M} — сусіди майже з усіх черг пишуть, що світло вже є. "
                f"Офіційного повідомлення про це ще немає. Що пишуть у вашій підчерзі: {SITE}")
    if TRUTH and not AB_BACK[0]:
        return (f"ℹ️ {datetime.datetime.now(KYIV):%H:%M} — нових офіційних повідомлень про аварію вже 3 години немає. "
                f"Чи є світло у вашій підчерзі і що пишуть сусіди: {SITE}")
    return f"✅ {datetime.datetime.now(KYIV):%H:%M} — аварійні відключення, схоже, закінчилися: світло дають за графіком. Свій графік: {SITE}"


def ab_close_reply(st, now=None, send=None):
    """When official accident mode ends, mark its official chat replies so readers don't think it is still active."""
    m = st.get("ab_lr_msg")
    if not m or AB_NOW.get("why") == "official":
        return
    now = now or datetime.datetime.now(KYIV)
    send = send or api
    st.pop("ab_lr_msg", None)
    for m in m if isinstance(m, list) else [m]:
        if now.timestamp() - m.get("t", 0) >= 12 * 3600:
            continue
        extra = {"reply_markup": m["kb"]} if m.get("kb") else {}
        try:
            send("editMessageText", chat_id=m["chat"], message_id=m["mid"],
                 text=m["txt"] + "\n\n✅ <i>Цей режим уже завершився — актуальний стан у закріпленому повідомленні вгорі теми.</i>",
                 **extra)
        except Exception as e:  # noqa: BLE001
            if "not modified" not in str(e):
                print("bot: acc bar close reply failed", str(e)[:80])


def ab_end_tg(send, name, text):
    """The end of the accident in the Telegram channel too (01.01.2027, the owner's yes): the red post just vanished and nobody said why."""
    try:
        send("sendMessage", chat_id="@" + name, text=text, disable_notification=True, disable_web_page_preview=True)
    except Exception as e:  # noqa: BLE001
        print("bot: acc bar end post failed", str(e)[:80])


def ab_channel(st, now=None, send=None, photo=None, repaint=None):
    """Keep the channel/Viber copy of the bar in step with AB_NOW (called every ~2 minutes)."""
    now = now or datetime.datetime.now(KYIV)
    photo, repaint = photo or (None if send else send_photo), repaint or (None if send else edit_photo)
    send = send or api
    ab_close_reply(st, now, send)
    p = st.setdefault("abp", {})
    today = now.date().isoformat()
    if p.get("d") != today:
        p.update(d=today, n=0)
    name = channel_name()
    up = bool(AB_NOW) and AB_POST_ON and not st.get("auto_off")
    if p.get("mid") and (not up or p.get("since") != AB_NOW.get("since")):
        try:
            send("unpinChatMessage", chat_id="@" + name, message_id=p["mid"])
        except Exception as e:  # noqa: BLE001
            print("bot: acc bar unpin failed", str(e)[:80])
        try:
            send("deleteMessage", chat_id="@" + name, message_id=p["mid"])
        except Exception as e:  # noqa: BLE001
            print("bot: acc bar delete failed", str(e)[:80])
        told = bool(p.get("vb")) and not vb_red_drop(st, "city")      # did Viber/Facebook hear of it
        if not AB_NOW and not st.get("auto_off"):                      # really over (not /auto off, not the next accident at once)
            if 7 <= now.hour < 22:
                end_ = ab_end_text(p, now.timestamp() - (st.get("ab") or {}).get("nb_t", 0) < 1800)
                ab_end_tg(send, name, end_)
                if told:
                    vb(end_, st)
            else:
                p["vb_back"] = bool(AB_BACK[0])
                p["vb_end"] = f"{now:%H:%M}"      # ended at night: the end is told at 7:00, not never
                p["end_vb"] = told
        if p.get("fw"):                           # its copy in the chat «Новини»
            try:
                send("deleteMessage", chat_id=p["fw"][0], message_id=p["fw"][1])
            except Exception as e:  # noqa: BLE001
                print("bot: acc bar copy delete failed", str(e)[:80])
        for k in ("mid", "since", "vb", "txt", "pic", "tries", "fw", "src"):
            p.pop(k, None)
    if p.get("vb_end") and 7 <= now.hour < 22:
        if not up and not st.get("auto_off"):
            end = (f"ℹ️ Нових офіційних повідомлень про аварію немає з ночі. Чи є світло у вашій підчерзі: {SITE}"
                   if TRUTH and not p.get("vb_back") else f"✅ Аварійні відключення закінчилися вночі (о {p['vb_end']}): світло дають за графіком. Свій графік: {SITE}")
            ab_end_tg(send, name, end)
            if p.get("end_vb", True):
                vb(end, st)
        for k in ("vb_end", "end_vb", "vb_back"):
            p.pop(k, None)
    if not up or not name:
        return
    src = ab_src(st, AB_NOW)
    txt = ab_post_text(AB_NOW, src)
    if p.get("mid") and AB_NOW.get("back"):   # the Telegram post is edited quietly as the light comes back; Viber and Facebook can't be
        more = ab_back_lines(AB_NOW)
        if len(re.sub(r"<[^>]+>", "", txt + more)) <= 1000:
            txt = txt.replace("Світла немає не за графіком?", more + "Світла немає не за графіком?", 1)
    if p.get("mid"):
        if RED_ON and repaint and not p.get("pic") and p.get("tries", 0) < 2:   # posted as text (before 30.12 17:25, or the picture failed): paint it red
            p["tries"] = p.get("tries", 0) + 1
            try:
                import card
                h, m = map(int, p["since"].split(":"))
                t0 = now.replace(hour=h, minute=m)
                repaint("@" + name, p["mid"], card.render_alarm("city", t0 if t0 <= now else t0 - datetime.timedelta(days=1)), caption=txt)
                p.update(pic=True, txt=txt)
                print("bot: the accident post is a red picture now")
            except Exception as e:  # noqa: BLE001
                print("bot: red repaint failed", str(e)[:80])
        if txt != p.get("txt"):                 # the reason changed (neighbours → ХМВА): a quiet edit
            try:
                red_edit(send, name, p["mid"], txt, p.get("pic"))
                p["txt"] = txt
            except Exception as e:  # noqa: BLE001
                if "not modified" not in str(e):
                    print("bot: acc bar edit failed", str(e)[:80])
        if src and src["id"] != p.get("src") and 7 <= now.hour < 22:      # a further official message: Viber and Facebook can't be edited → a red post there
            p["src"] = src["id"]
            vb_red_drop(st, "city")
            p["vb"] = bool(vb_red(st, "city", ab_viber_text(AB_NOW, src), now)) or p.get("vb", False)
        return
    if not 7 <= now.hour < 22 or p.get("n", 0) >= AB_POST_DAY:
        return
    try:
        mid, pic = red_send(send, name, "city", txt, now, photo=photo)
    except Exception as e:  # noqa: BLE001
        print("bot: acc bar post failed", str(e)[:80])
        return
    p.update(mid=mid, pic=pic, since=AB_NOW.get("since"), txt=txt, n=p.get("n", 0) + 1, **({"src": src["id"]} if src else {}))
    bump(st, "ap_abar")
    try:
        send("pinChatMessage", chat_id="@" + name, message_id=mid, disable_notification=True)
        try:
            send("deleteMessage", chat_id="@" + name, message_id=mid + 1)   # the «pinned a message» line Telegram adds
        except Exception:  # noqa: BLE001
            pass
    except Exception as e:  # noqa: BLE001
        print("bot: acc bar pin failed", str(e)[:80])
    big = (st.get("big") or {}).get("cur") or {}
    if TRUTH or not (big and now.timestamp() - big.get("t", 0) < 3600):       # the big-accident post went to Viber within the hour
        p["vb"] = bool(vb_red(st, "city", ab_viber_text(AB_NOW, src), now))
    cn, tp = re.search(r"t(?:elegram)?\.me/([A-Za-z0-9_]{4,})", links().get("chat") or ""), topics()
    if src and cn and tp.get("news"):              # the chat's «Новини» had the plain copy; now it has the red one, deleted together with the post
        try:
            fw = send("forwardMessage", chat_id="@" + cn.group(1), message_thread_id=tp["news"], from_chat_id="@" + name, message_id=mid,
                      disable_notification=True)
            p["fw"] = ["@" + cn.group(1), fw["message_id"]]
        except Exception as e:  # noqa: BLE001
            print("bot: acc bar copy failed", str(e)[:80])


def publish_streets(st, now=None):
    """misses.json and queries.json are public and hold street words. Written at once, they would be committed together with the traces of
    the person who has just written to the bot, so the time of the commit would hint who asked about the street. So both are written once
    a day, with the first save after midnight, all streets of the past day together. Until then they wait in st["found"] (see PRIVATE)."""
    fd = st.setdefault("found", {})                      # {typed street words: [street, times]}
    for k, street in FOUND.items():
        fd[k] = [street, (fd.get(k) or [street, 0])[1] + 1]
    FOUND.clear()
    for k in list(fd)[:-3000]:
        fd.pop(k, None)
    day = (now or datetime.datetime.now(KYIV)).date().isoformat()
    if st.setdefault("pub_d", day) == day:
        return
    st["pub_d"] = day
    try:
        mo, mold = misses_out(st), None
        try:
            mold = json.loads(MISSES.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            pass
        if mo != mold:
            MISSES.write_text(json.dumps(mo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        print("bot: misses export failed", e)
    if fd:
        try:
            import spell
            spell.add({k: v[0] for k, v in fd.items()}, times={k: v[1] for k, v in fd.items()})
            fd.clear()                                   # not written → they wait for the next day
        except Exception as e:  # noqa: BLE001
            print("bot: spellings export failed", e)


def write_out(st, me):
    now = time.time()
    prune_group(st)
    st["reports"] = [r for r in st["reports"] if now - r["t"] < KEEP]
    ann_remember(st)
    by = {}
    for sb_ in sorted({r["s"] for r in st["reports"] + web_rows(st) if now - r["t"] < WINDOW}):
        rows_ = recent_rows(st, sb_, now)         # only what still counts: «last» too is of those, not of an outage that is over
        if rows_:
            by[sb_] = {"off": set(), "on": set(), "last": max(r["t"] for r in rows_)}
    for sb_, v_ in by.items():
        v_["off"], v_["on"] = live_users(st, sb_, now)
    try:
        fct = facts(st) if STATS_ON else {}
    except Exception as e:  # noqa: BLE001
        print("bot: facts failed", e)
        fct = {}
    houses = {}
    for k in (st.get("hv") or {}):
        h_ = house_hint(st, k)
        if h_:
            houses[k] = [h_[0]]
    try:
        ab = acc_bar(st)
    except Exception as e:  # noqa: BLE001
        print("bot: acc bar failed", e)
        ab = None
    over = (st.get("ab") or {}).get("nb_end")      # the accident of this official message is over by the neighbours' words
    out = {"bot": me, "window": WINDOW // 60, **({"acc_over": over} if over and not ab else {}), **links(), "members": st.get("members") or {}, "facts": fct, "houses": houses, **({"week": wk} if STATS_ON and (wk := week_all(st)) else {}), **({"acc": ab} if ab else {}), "subs": {
        k: {**dict(zip(("off", "on"), rough(len(v["off"]), len(v["on"])))),
            "last": datetime.datetime.fromtimestamp(v["last"] // 600 * 600, KYIV).strftime("%H:%M"), **({"after": after_end(k, now)} if after_end(k, now) else {}),
            **({"soon": w_[1]} if (w_ := why_dark(k, datetime.datetime.fromtimestamp(now, KYIV), st))[0] == "early" else {})}
        for k, v in sorted(by.items())}}
    old = None
    try:
        old = json.loads(OUT.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        pass
    if old != out:
        OUT.write_text(json.dumps(out, ensure_ascii=False) + "\n", encoding="utf-8")
    try:
        import ics                                  # calendar files for the phone (ics/<підчерга>.ics)
        ics.write_all()
    except Exception as e:  # noqa: BLE001
        print("bot: ics failed", e)
    publish_streets(st)
    STATE.write_text(json.dumps(seal(st), ensure_ascii=False) + "\n", encoding="utf-8")


def _remind(st, chat, key, text, share_text, note=""):
    """Send one calm reminder and delete the previous one of the same kind, so they never pile up."""
    if st.get(key + "_mid"):
        try_delete(chat, st[key + "_mid"])
    try:
        r = api("sendMessage", chat_id=chat, disable_notification=True, text=text,
                reply_markup={"inline_keyboard": [dn_amounts(note), [{"text": "💛 Інша сума", "url": JAR},
                                                   {"text": "📤 Запросити", "url": "https://t.me/share/url?" + urllib.parse.urlencode(
                                                       {"url": SITE, "text": share_text})}]]})
        st[key + "_mid"] = r["message_id"]
    except Exception as e:  # noqa: BLE001
        print("bot: reminder failed", key, e)


def remind_donate(st, now=None):
    """Sunday evening — one calm line in the chat, with one of the four endings (sunday_ask).
    The previous reminder is removed each time."""
    now = now or datetime.datetime.now(KYIV)
    if now.weekday() != 6 or not 19 <= now.hour < 21 or now.date().isoformat() in HOLIDAYS:      # the holiday post already asked today
        return
    lk = links()
    m = re.search(r"t(?:elegram)?\.me/([A-Za-z0-9_]{4,})", lk["chat"])
    if m and time.time() - st.get("don_t", 0) > 5 * 86400:
        st["don_t"] = int(time.time())
        _remind(st, "@" + m.group(1), "don",
                ("💛 <b>Дякуємо, що ви тут і допомагаєте сусідам!</b>\n\n"
                 + sunday_ask(now, DN_CHAT, week_counters(st, now, False).get("ans", 0), shift=2)),
                "💡 Графік світла в Херсоні + чат сусідів t.me/" + m.group(1), DN_CHAT)
    name = None                                # the channel: the Sunday weekly post (weekly_channel) already has a quiet donate word — not two
    if now.weekday() == 6 and name and time.time() - st.get("dch_t", 0) > 5 * 86400:
        st["dch_t"] = int(time.time())
        _remind(st, "@" + name, "dch",
                ("💛 <b>Тиждень зі світлом і без нього — разом</b>\n\n"
                 "Щодня ми перевіряємо графіки ХМВА й оновлюємо сайт, щоб ви знали про світло за своєю адресою. "
                 "Без реклами і безкоштовно.\n\n"
                 "Якщо сайт вам допомагає — підтримайте, скільки не шкода 💛, і перешліть його сусідам 🙏"),
                "💡 Графік світла в Херсоні за адресою: " + SITE)


MONTHS = "січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня".split()
KIND = {"power": ("⚡", "Світло"), "water": ("💧", "Вода"), "gas": ("🔥", "Газ"), "heat": ("🌡", "Тепло"), "transport": ("🚌", "Транспорт")}
AUTO_AGE = 90 * 60          # announcements older than this are not posted (e.g. after a pause)


def _day(d):
    return f"{d.day} {MONTHS[d.month - 1]}"


def _clean(text, n=350):
    t = re.sub(r"#\S+", "", text)
    t = re.sub(r"[ \t]+", " ", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    if len(t) > n:
        t = t[:n].rsplit(" ", 1)[0].rstrip(" ,.;:-—") + "…"
    return html.escape(t)



def city_text(p, n=350):
    """The text of an official city post for our own posts: no strikes, and in news about light no damage or repair terms."""
    t = _clean(p.get("text", ""), 2000)
    if p.get("kind") != "power":
        return _clean(html.unescape(war_free(t, p.get("kind"))), n)
    t = html.unescape(war_free(t))
    left = safety.official(t)
    return _clean(left or "Частина міста без світла. Графік зараз може не діяти.", n)


# what a post says when nothing but the strike was in it: only light may be called «без світла» (30.12: water news said it too)
WAR_LEFT = {"water": "Є офіційне повідомлення про водопостачання.", "heat": "Є офіційне повідомлення про теплопостачання.",
            "gas": "Є офіційне повідомлення про газопостачання.", "transport": "Є офіційне повідомлення про роботу транспорту."}


def war_free(text, kind="power"):
    """27.12: an official «light gone» post can begin with the shelling that caused it — those sentences are dropped (no posts about
    strikes), the useful rest (who is without light, how long it will take) stays."""
    try:
        import news
        rx = news.DANGER
    except Exception:  # noqa: BLE001
        return text
    hit = lambda x: rx.search(x) or safety.STRUCK.search(x)  # noqa: E731
    if not hit(text or ""):
        return text
    keep = [x for x in re.split(r"(?<=[.!?…])\s+|\n+", text) if x.strip() and not hit(x)]
    if kind != "power":
        return " ".join(keep) or WAR_LEFT.get(kind, "Є офіційне повідомлення для жителів міста.")
    return "Частина міста без світла." + (" " + " ".join(keep) if keep else " Графік зараз може не діяти.")


def autopost(st, now=None):
    """New ХМВА announcements (outages by підчерга, city news about light, water, gas, heat) → one post in the channel.
    Each announcement is posted once; old ones (after a pause) are skipped. /auto off stops it."""
    now = now or datetime.datetime.now(KYIV)
    try:
        nj = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return
    done = set(st.get("auto", []))
    first = "auto" not in st                     # first run ever: just remember what is there
    today = datetime.date.fromisoformat(nj.get("date") or now.date().isoformat())
    cand = []                                     # (kind, day, post, published)

    def pub_of(d, at):
        try:
            return datetime.datetime.fromisoformat(f"{d}T{at}").replace(tzinfo=KYIV)
        except Exception:  # noqa: BLE001
            return None
    for key, day in (("posts", today), ("next", today + datetime.timedelta(days=1))):
        lst = nj.get("posts", []) if key == "posts" else (nj.get("next") or {}).get("posts", [])
        for p in lst:
            dm = re.match(r"(\d\d)\.(\d\d)", p.get("posted", ""))
            y = now.year - (1 if dm and int(dm.group(2)) == 12 and now.month == 1 else 0)
            cand.append(("q", day, p, pub_of(f"{y}-{dm.group(2)}-{dm.group(1)}", p.get("at", "")) if dm else None))
    for p in nj.get("city", []):
        cand.append((p.get("kind"), None, p, pub_of(p.get("d", ""), p.get("at", ""))))
    fresh = []
    sigs = set(st.get("auto_sig", []))
    for kind, day, p, pub in cand:
        pid = p.get("id")
        if pid in done:
            continue
        night = not 7 <= now.hour < 23
        if kind != "q" and night and not first and not st.get("auto_off"):
            continue                             # city news found at night is posted at 7 (not remembered yet)
        done.add(pid)
        # the same announcement re-posted by another official channel is not news again
        sig = f"{day}|{p.get('cancel')}|" + json.dumps(p.get("items"), sort_keys=True, ensure_ascii=False) if kind == "q" else \
            f"c|{re.sub(r'[^а-яіїєґa-z0-9]', '', p.get('text', '').lower())[:80]}"
        if sig in sigs:
            continue
        sigs.add(sig)
        age = (now - pub).total_seconds() if pub else -1
        held = kind != "q" and now.hour < 9 and (pub and not 7 <= pub.hour < 23) and 0 <= age <= 10 * 3600     # waited for the morning
        if first or st.get("auto_off") or not pub or not (0 <= age <= AUTO_AGE or held):
            continue
        fresh.append((kind, day, p, pub))
    st["auto"] = sorted(done)[-400:]
    st["auto_sig"] = sorted(sigs)[-300:]
    if not fresh:
        return
    # outage announcements go to the one daily board post (edited quietly) and privately to subscribers;
    # only real city news (no water, gas, heat, a transport change) gets its own post — silently
    city = [] if st.get("stop") else [x for x in fresh if x[0] != "q"]      # /stop: the light only
    red = [x for x in city if ab_takes(st, x[2], now)]                       # an accident: the red post says it (ab_channel), no plain copy before it
    for x in red:
        st["ab_src"] = {"id": x[2].get("id"), "at": x[2]["at"], "d": x[2]["d"], "text": city_text(x[2], 300).replace(" Графік зараз може не діяти.", "")}
    plain = [x for x in city if x not in red]
    if plain and channel_name():
        parts, src = [], []
        for kind, _, p, _ in plain:
            ic, lab = KIND.get(kind, ("📢", "Місто"))
            parts.append(f"{ic} <b>{lab}</b>\n\n{city_text(p)}")
            src.append(p.get("url", ""))
        us = [u for u in dict.fromkeys(src) if u][:6]
        links_ = (f'<a href="{html.escape(us[0])}">джерело</a>' if len(us) == 1 else
                  " · ".join(f'<a href="{html.escape(u)}">джерело {i}</a>' for i, u in enumerate(us, 1)))
        said = "\n\n".join(parts) + f"\n\n<i>{links_}</i>"
        pic = vb_city(st, [(k, html.unescape(city_text(p))) for k, _, p, _ in plain], said, now, max(x[3] for x in plain))      # Viber and Facebook: with a picture
        print("bot: city post", to_channel(said, silent=True, mirror=not pic).strip())
    try:
        citymenu.fresh(st, city, now)
    except Exception as e:  # noqa: BLE001
        print("bot: city topics failed", e)
    try:
        print("bot: notified", notify_subs(st, fresh, now))
    except Exception as e:  # noqa: BLE001
        print("bot: notify failed", e)



WMO = {0: "ясно", 1: "переважно ясно", 2: "мінлива хмарність", 3: "хмарно", 45: "туман", 48: "туман", 51: "мряка", 53: "мряка",
       55: "мряка", 56: "крижана мряка", 57: "крижана мряка", 61: "невеликий дощ", 63: "дощ", 65: "сильний дощ", 66: "крижаний дощ",
       67: "крижаний дощ", 71: "невеликий сніг", 73: "сніг", 75: "сильний сніг", 77: "снігова крупа", 80: "злива", 81: "злива",
       82: "сильна злива", 85: "снігопад", 86: "сильний снігопад", 95: "гроза", 96: "гроза з градом", 99: "гроза з градом"}


def weather_line(st):
    """Today's weather in Kherson in one line (open-meteo, refreshed every 3 hours)."""
    w = st.get("wx") or {}
    if time.time() - w.get("t", 0) < 3 * 3600 and w.get("d") == datetime.datetime.now(KYIV).date().isoformat():
        return w.get("line", "")
    try:
        u = ("https://api.open-meteo.com/v1/forecast?latitude=46.6354&longitude=32.6169&timezone=Europe%2FKyiv&forecast_days=1"
             "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,wind_speed_10m_max,sunrise,sunset")
        with urllib.request.urlopen(u, timeout=20) as r:
            d = json.loads(r.read().decode())["daily"]
        lo, hi = round(d["temperature_2m_min"][0]), round(d["temperature_2m_max"][0])
        sign = lambda x: f"+{x}" if x > 0 else str(x)
        line = f"🌡 Погода: {sign(lo)}…{sign(hi)}°, {WMO.get(d['weather_code'][0], '')}"
        if (d.get("precipitation_probability_max") or [0])[0] >= 50:
            line += f", опади {d['precipitation_probability_max'][0]}%"
        if lo <= 0 and hi >= -3:
            line += " · можлива ожеледь"
        wind = (d.get("wind_speed_10m_max") or [0])[0] or 0
        if wind >= 40:
            line += f" · сильний вітер до {round(wind)} км/год"
        try:                                  # daylight matters when there is no light at home
            sr, ss = d["sunrise"][0][-5:], d["sunset"][0][-5:]
            line += f"\n🌅 Світловий день: {sr}–{ss}"
        except Exception:  # noqa: BLE001
            pass
        st["wx"] = {"t": int(time.time()), "d": datetime.datetime.now(KYIV).date().isoformat(), "line": line}
        return line
    except Exception as e:  # noqa: BLE001
        print("bot: weather failed", e)
        return w.get("line", "") if w.get("d") == datetime.datetime.now(KYIV).date().isoformat() else ""


def extras_lines(st, today):
    out = []
    wl = weather_line(st)
    if wl:
        out.append(wl)
    t = _news().get("transport") or {}
    if t.get("d") == today.isoformat() and (t.get("bus") or t.get("trol")):
        parts = []
        if t.get("bus"):
            parts.append("автобуси " + ", ".join(t["bus"]))
        if t.get("trol"):
            parts.append("тролейбуси " + ", ".join(t["trol"]))
        out.append("🚌 Сьогодні курсують: " + "; ".join(parts))
        if t.get("note"):
            out.append("❗ " + t["note"])
        # reflect a newer transport update posted today (e.g. suspension or partial route restoration)
        upd = [p for p in (_news().get("city") or []) if p.get("kind") == "transport"
               and (p.get("d") or "") == today.isoformat() and (p.get("at") or "") > (t.get("at") or "")]
        if upd:
            latest = max(reversed(upd), key=lambda p: p.get("at") or "")
            first = re.split(r"\n+|(?<=[.!?])\s+", (latest.get("text") or "").strip())[0].strip()
            if first:
                out.append(f"❗ Оновлення о {latest['at']}: {first[:140]}")
    try:
        r = json.loads((ROOT / "rates.json").read_text(encoding="utf-8"))
        pv = (r.get("banks") or {}).get("privat") or {}
        if pv.get("usd"):
            out.append(f"💵 Долар {pv['usd'][0]:.2f}/{pv['usd'][1]:.2f}".replace(".", ",") +
                       (f" · Євро {pv['eur'][0]:.2f}/{pv['eur'][1]:.2f}".replace(".", ",") if pv.get("eur") else "") + " (ПриватБанк, купівля/продаж)")
    except Exception:  # noqa: BLE001
        pass
    return out


# One calm, useful fact a day in the morning post (the same for everyone; changes every day).
TIPS = [
    "Генератор — лише надворі й подалі від вікон: чадний газ не має запаху і дуже небезпечний.",
    "Холодильник без світла тримає холод близько 4 годин, якщо його не відчиняти; повна морозилка — до 48 годин.",
    "Перед відключенням наберіть воду: у багатоповерхівках без світла часто не працюють насоси.",
    "Під час відключення вийміть з розеток потужну техніку: коли світло дадуть, стрибок напруги може її пошкодити.",
    "Ліфтом краще не користуватися за 30 хвилин до відключення за графіком.",
    "Свічка — лише в негорючій підставці й під наглядом. Безпечніше — ліхтарик або лампа на батарейках.",
    "Режим енергозбереження й менша яскравість екрана помітно подовжують роботу телефона.",
    "Не грійтеся газовою плитою чи духовкою: у закритій кімнаті це загроза отруєння чадним газом.",
    "Головний біль, нудота, сонливість біля печі чи генератора — негайно на свіже повітря і телефонуйте 103.",
    "Павербанк заряджайте одразу, як дали світло; у холоді батареї розряджаються швидше.",
    "Тепло тримається довше, якщо зачинити двері в кімнати, якими не користуєтесь, і завісити вікна.",
    "Одягайтеся шарами: кілька тонких речей гріють краще, ніж одна товста.",
    "Діти й літні люди мерзнуть швидше — перевірте, чи їм тепло, і запропонуйте гарячий чай.",
    "Обігрівач і електроплитку не вмикайте разом в один подовжувач — він може перегрітися.",
    "Світло дали — вмикайте прилади по черзі, а не всі разом: так не виб'є автомат.",
    "Запах газу — не вмикайте світло й не телефонуйте в квартирі. Вийдіть і телефонуйте 104.",
    "Документи, ліки, ліхтарик і павербанк тримайте в одному місці — так їх легко знайти в темряві.",
    "Бот @svitlokherson_bot тихо попередить про відключення вашої підчерги за 30 хвилин — підпишіться.",
]


def tip_of_day(day):
    return TIPS[day.toordinal() % len(TIPS)]


def board_text(now, st=None):
    """Today in one post: schedule by черга, every ХМВА announcement so far, tomorrow's ones."""
    today = now.date()
    rows = []
    same = {}                                   # 27.12: six near-identical lines were hard to read — черги with the same hours share a line
    for q in _queues():
        t = ", ".join(f"{a}–{'24:00' if b == '00:00' else b}" for a, b in q.get("times") or [])
        same.setdefault(t or "без відключень", []).append(str(q.get("q")))
    for t, qs in same.items():
        rows.append(f"<b>{' і '.join(qs)}</b>: {t}")
    nj = _news()

    nowm = now.hour * 60 + now.minute
    mm = lambda hm: int(hm[:2]) * 60 + int(hm[3:5])
    span = lambda it: (mm(it["from"]), mm(it["to"]) + (1440 if mm(it["to"]) <= mm(it["from"]) else 0))

    def ann(posts, today_=False):
        out = []
        for p in posts:
            for it in p.get("items") or []:
                if it.get("subs") and it.get("from") and it.get("to"):
                    to_ = "24:00" if it["to"] == "00:00" else it["to"]
                    body = f"{', '.join(it['subs'])} — з {it['from']} до {to_}"
                    if p.get("cancel"):
                        out.append((it["from"], "✅ скасовано: <b>" + body.replace(" — ", "</b> — ", 1)))
                    elif today_ and span(it)[1] <= nowm:          # already over: greyed, so the eye goes to what is now and next
                        out.append((it["from"], f"▫️ <s>{body}</s>"))
                    else:
                        out.append((it["from"], "🔌 <b>" + body.replace(" — ", "</b> — ", 1)))
        return [x for _, x in sorted(dict.fromkeys(out))]
    same_day = nj.get("date") == today.isoformat()
    t_ann = ann(nj.get("posts", []), True) if same_day else []
    n_ann = ann((nj.get("next") or {}).get("posts", [])) if same_day else []
    # «now» in one line at the top: who is without light by ХМВА's announcement right now, and what comes next
    cur, nxt = {}, {}
    for p in (nj.get("posts", []) if same_day else []):
        if p.get("cancel"):
            continue
        for it in p.get("items") or []:
            if it.get("subs") and it.get("from") and it.get("to"):
                a_, b_ = span(it)
                if a_ <= nowm < b_:
                    cur.setdefault(it["to"], []).extend(it["subs"])
                elif nowm < a_:
                    nxt.setdefault(it["from"], []).extend(it["subs"])
    head = []
    for to, subs in sorted(cur.items(), key=lambda x: span({"from": "00:00", "to": x[0]})[1]):
        to_ = "24:00" if to == "00:00" else to
        head.append(f"🔌 <b>Зараз без світла:</b> {', '.join(sorted(set(subs)))} — до {to_}")
    if nxt:
        f0 = min(nxt, key=mm)
        head.append(f"⏰ <b>Далі:</b> о {f0} — {', '.join(sorted(set(nxt[f0])))}")
    wl = wx_line(now, nj)
    if ab_line():                              # 28.12: the morning post must not open with a schedule while the city is dark
        head = [ab_line()] + head
    lines = [f"💡 <b>Світло в Херсоні — {_day(today)}</b>"] + head + ([wl] if wl else []) + ["",
             "🗓 <b>За графіком можливі відключення, черги:</b>"] + rows + [
             "<i>Точно вимикають лише ті черги, які оголосила ХМВА ↓</i>", "", "📢 <b>Оголошення ХМВА сьогодні:</b>"]
    lines += t_ann or ["поки немає"]
    if n_ann:
        lines += ["", "📆 <b>На завтра:</b>"] + n_ann
    ex = extras_lines(st if st is not None else {}, today)
    if ex:
        lines += [""] + ex
    lines += ["", f"💡 <b>Порада дня:</b> {tip_of_day(today)}"]
    lines += ["", f"<i>Оновлено о {now:%H:%M} · пост оновлюється сам · час орієнтовний</i>",
              "🔔 Хочете повідомлення лише для своєї підчерги? Кнопка нижче — бот напише тільки вам."]
    return "\n".join(lines)


def share_button():
    """«Поділитися з сусідом»: Telegram's own window to choose a person, with the channel's link and a line about it."""
    return {"text": "📤 Поділитися з сусідом", "url": "https://t.me/share/url?" + urllib.parse.urlencode(
        {"url": f"https://t.me/{channel_name()}" if channel_name() else SITE,
         "text": "☀️ «Херсон сьогодні»: світло, вода, транспорт і погода щоранку в одному повідомленні"})}


def board_kb():
    return {"inline_keyboard": [[{"text": "🏠 Мій графік", "url": SITE},
                                 {"text": "🔔 Мої сповіщення", "url": "https://t.me/svitlokherson_bot?start=pidpys"}],
                                [{"text": "💬 Чат сусідів", "url": links()["chat"] or SITE}, {"text": "❤️ Підтримати", "url": JAR}],
                                [share_button()]]}


def today_text(now, st):
    """The morning post in Telegram: «Херсон сьогодні» (today_post.py); the long board if it is off or fails — the post must come out anyway."""
    try:
        import today_post
        if today_post.ON:
            return today_post.text(now, st) + ads.line(st, "am", now)
    except Exception as e:  # noqa: BLE001
        print("bot: today post failed", type(e).__name__, e)
    return board_text(now, st)


def daily_board(st, now=None):
    """One post a day in the channel (and in the chat «Новини» topic), quietly edited when something changes —
    instead of a new loud post for every announcement."""
    now = now or datetime.datetime.now(KYIV)
    name = channel_name()
    if st.get("auto_off") or not name:
        return
    b = st.get("board") or {}
    text = today_text(now, st)
    core = hashlib.sha256(re.sub(r"<i>Оновлено о \d\d:\d\d", "", text).encode()).hexdigest()[:12]
    today = now.date().isoformat()
    if b.get("d") != today:
        if now.hour < 7:
            return
        b = {"d": today}
        try:
            b["ch"] = api("sendMessage", chat_id="@" + name, text=text, reply_markup=board_kb(), disable_notification=True)["message_id"]
            vb_today_pic(st, now, vb_board_text(board_text(now, st), now) + ads.line(st, "am", now, plain=True))     # Viber/Facebook keep the longer text
            try:
                import viber
                viber.announcements(st, _news(), now)           # the first call of the day only remembers what the morning post had
            except Exception:  # noqa: BLE001
                pass
        except Exception as e:  # noqa: BLE001
            print("bot: board failed", e)
            return
        tp, chat = topics(), _chat()
        if tp.get("news") and chat:
            try:
                b["chat"] = api("sendMessage", chat_id=chat, message_thread_id=tp["news"], text=text, reply_markup=board_kb(),
                                disable_notification=True)["message_id"]
            except Exception as e:  # noqa: BLE001
                print("bot: board chat failed", e)
        b["h"] = core
        st["board"] = b
        return
    if b.get("h") == core:
        return
    for key, chat_id in (("ch", "@" + name), ("chat", _chat())):
        if b.get(key) and chat_id:
            try:
                api("editMessageText", chat_id=chat_id, message_id=b[key], text=text, reply_markup=board_kb())
            except Exception as e:  # noqa: BLE001
                if "not modified" not in str(e):
                    print("bot: board edit failed", key, e)
                    if "not found" in str(e).lower() or "can't be edited" in str(e):
                        b.pop(key, None)       # deleted by hand: a new one comes tomorrow
    b["h"] = core
    st["board"] = b


def remind_soon(st, now=None):
    """Subscribers: «in 30 minutes the light goes off» for their підчерга — by ХМВА announcements only
    (the regular schedule often differs from what really happens). Skipped when the announcement itself came less
    than 35 minutes before — then they have just got it."""
    now = now or datetime.datetime.now(KYIV)
    d = st.get("sb") or {}
    if not d or st.get("auto_off"):
        return 0
    nj = _news()
    if nj.get("date") != now.date().isoformat():
        return 0
    done = set(st.get("rem", []))
    today = now.date().isoformat()
    nm = now.hour * 60 + now.minute
    soon = {}                                    # підчерга → (from, to)
    for p in nj.get("posts", []):
        if p.get("cancel"):
            continue
        try:
            posted = _mins(p.get("at", "00:00"))
        except Exception:  # noqa: BLE001
            continue
        for it in p.get("items") or []:
            if not (it.get("from") and it.get("to")):
                continue
            start = _mins(it["from"])
            if 0 < start - nm <= 60:
                for s_ in it.get("subs") or []:
                    soon.setdefault(s_, (it["from"], it["to"], start - posted))
    sent_n = 0
    for h, e in list(d.items()):
        for sub in e.get("s", []):
            hit = soon.get(sub) or soon.get(sub.split(".")[0])
            if not hit:
                continue
            key = f"{today}|{h}|{sub}|{hit[0]}"
            if key in done:
                continue
            lead = e.get("ld", 30)
            if not lead or _mins(hit[0]) - nm > lead:
                continue                         # «не нагадувати», or not yet: each person chose 15 / 30 / 60 minutes
            done.add(key)
            if hit[2] < lead + 5:
                continue                         # the announcement itself came just now — no second message
            if ab_affects(sub):
                continue                         # 27.12: an accident — no light anyway, «о 00:00 вимкнуть» only angers people
            uid = _dec(e.get("c", ""))
            if not uid:
                continue
            month_ask(e, now, ask=False)       # counts the help; the request itself comes with the morning message, not with bad news
            ask_t, ask_kb = channel_invite(st, e, uid, now)
            try:
                exp = now.timestamp() + (_mins(hit[0]) - nm) * 60
                mass_send(st, h, e.get("c", ""), exp, exp, now, disable_notification=not (e.get("snd") and 7 <= now.hour < 22),
                    text=(f"⏰ <b>О {hit[0]} вимкнуть світло</b> — підчерга <b>{named(st, h, sub)}</b> (до {hit[1]}, за оголошенням ХМВА).\n\n" +
                          PREP[(now.date().toordinal() * 3 + now.hour) % len(PREP)] + ask_t),
                    reply_markup={"inline_keyboard": [[{"text": "🗓 Мій графік", "callback_data": f"g_{sub}"}]] + ask_kb +
                                                     ([[{"text": "🌅 Надсилати графік щоранку о 6:30", "callback_data": "mo_on"}]]
                                                      if not e.get("mo") and not e.get("mof") else [])})
                if not e.get("mo"):
                    e["mof"] = 1               # the morning offer is shown once — no extra message, just a button
                sent_n += 1
            except Exception as ex:  # noqa: BLE001
                if "403" in str(ex) or "blocked" in str(ex).lower() or "deactivated" in str(ex).lower():
                    d.pop(h, None)
                    break
    st["rem"] = sorted(k for k in done if today in k)
    return sent_n


def remind_back(st, now=None):
    """Subscribers, when an announced outage of their підчерга ends: «light should be back now — is it?».
    Two buttons feed the neighbours' reports, so the site shows what really happens. Not when the next outage of the same
    підчерга starts right then, and not at night."""
    now = now or datetime.datetime.now(KYIV)
    d = st.get("sb") or {}
    if not d or st.get("auto_off") or not 7 <= now.hour < 22:
        return 0
    nj = _news()
    if nj.get("date") != now.date().isoformat():
        return 0
    today = now.date().isoformat()
    nm = now.hour * 60 + now.minute
    ends, starts = {}, set()
    for p in nj.get("posts", []):
        if p.get("cancel"):
            continue
        for it in p.get("items") or []:
            if not (it.get("from") and it.get("to")):
                continue
            a, b = _mins(it["from"]), _mins(it["to"])
            for s_ in it.get("subs") or []:
                starts.add((s_, a))
                if b > a and 0 <= nm - b <= 10:
                    ends.setdefault(s_, it["to"])
    if not ends:
        return 0
    done = set(st.get("rem", []))
    sent_n = 0
    for h, e in list(d.items()):
        for sub in e.get("s", []):
            key_sub = sub if sub in ends else sub.split(".")[0] if sub.split(".")[0] in ends else None
            if not key_sub:
                continue
            to = ends[key_sub]
            if (sub, _mins(to)) in starts or (sub.split(".")[0], _mins(to)) in starts:
                continue                       # the next outage starts at once — nothing to ask
            key = f"back|{today}|{h}|{sub}|{to}"
            if key in done:
                continue
            done.add(key)
            if ab_affects(sub):
                continue                       # an accident: «світло мають повернути о …» would not come true
            bkd = st.setdefault("bkd", {})
            if not e.get("bk", True) or bkd.get(h) == today or e.get("bkn", 0) >= 3:
                continue                       # «дали?» at most once a day per person; three unanswered in a row — not asked again
            bkd[h] = today
            for k_ in [k_ for k_, v_ in bkd.items() if v_ != today]:
                bkd.pop(k_, None)
            uid = _dec(e.get("c", ""))
            if not uid:
                continue
            try:
                mass_send(st, h, e.get("c", ""), disable_notification=True,
                    text=(f"💡 <b>Світло мають повернути о {to}</b> — підчерга <b>{named(st, h, sub)}</b> (за оголошенням ХМВА).\n\n"
                          "Дали? Натисніть — сусіди побачать на сайті, як є насправді."),
                    reply_markup={"inline_keyboard": [[{"text": "💡 Так, світло є", "callback_data": f"on_{sub}"},
                                                       {"text": "🔌 Ні, немає", "callback_data": f"off_{sub}"}]] +
                                                     ([neighbours_row(sub)] if neighbours_row(sub) else [])})
                e["bkn"] = e.get("bkn", 0) + 1
                sent_n += 1
            except Exception as ex:  # noqa: BLE001
                if "403" in str(ex) or "blocked" in str(ex).lower() or "deactivated" in str(ex).lower():
                    d.pop(h, None)
                    break
    st["rem"] = sorted(k for k in done if today in k)
    return sent_n



def chat_back_ask(st, now=None):
    """The «💡 Світло» topic: when an announced outage ends — «light should be back for 1.2, 6.3 — is it?» with one-tap answers,
    so neighbours talk about it and the site learns what really happens. One live post at a time (the previous one is removed),
    nothing at night, nothing when the next outage of the same підчерга starts right then."""
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    cv = st.get("cv") or {}
    if cv.get("mid") and now.timestamp() - cv.get("t0", 0) > 3 * 3600 and not cv.get("gone"):
        try_delete(chat, cv["mid"])            # old questions do not hang in the topic
        cv["gone"] = 1
    if st.get("auto_off") or not tp.get("light") or not chat or not 9 <= now.hour < 21 or (AB_NOW and AB_NOW.get("why") == "official"):
        return                                 # the whole city is dark: nobody asks «світло мали дати — у вас є?»
    nj = _news()
    today = now.date().isoformat()
    if nj.get("date") != today:
        return
    asked = [k for k in (st.get("cv_asked") or []) if k.startswith(today)]
    if asked:
        return                                 # not pushy: once a day
    nm = now.hour * 60 + now.minute
    ends, starts = {}, set()
    for p in nj.get("posts", []):
        if p.get("cancel"):
            continue
        for it in p.get("items") or []:
            if not (it.get("from") and it.get("to")):
                continue
            a, b = _mins(it["from"]), _mins(it["to"])
            for s_ in it.get("subs") or []:
                starts.add((s_, a))
                if b > a and 0 <= nm - b <= 10:
                    ends.setdefault(it["to"], []).append(s_)
    for to, ss in sorted(ends.items()):
        ss = [x for x in dict.fromkeys(ss) if (x, _mins(to)) not in starts][:8]
        key = f"{today}|{to}"
        if not ss or key in (st.get("cv_done") or []):
            continue
        st["cv_done"] = ((st.get("cv_done") or []) + [key])[-20:]
        names = ", ".join(x if "." in x else f"черга {x}" for x in ss)
        base = (f"⏰ <b>{to} — мають дати світло</b> (за оголошенням ХМВА)\nПідчерги: <b>{names}</b>\n\n"
                "У вас уже є? Натисніть свою підчергу 👇 Сусіди одразу побачать. Можна й написати, як у вас 🙂")
        kb = {"inline_keyboard": [[{"text": f"💡 {x} є", "callback_data": f"cv1_{x}"}, {"text": f"🔌 {x} немає", "callback_data": f"cv0_{x}"}]
                                  for x in ss]}
        if cv.get("mid") and not cv.get("gone"):
            try_delete(chat, cv["mid"])
        try:
            mid = api("sendMessage", chat_id=chat, message_thread_id=tp["light"], text=base, reply_markup=kb,
                      disable_notification=True)["message_id"]
            st["cv"] = {"mid": mid, "t0": int(now.timestamp()), "subs": ss, "base": base, "kb": kb, "v": {}}
            bump(st, "ap_cv")
            auto_mark(st, "cv", mid)
            st["cv_asked"] = ((st.get("cv_asked") or []) + [key])[-6:]
        except Exception as e:  # noqa: BLE001
            print("bot: chat back ask failed", e)
        return


def chat_vote(st, cb):
    """A tap under «мають дати світло» in the chat: counted once per person (a change of mind replaces the answer)."""
    m = re.match(r"cv([01])_([\d.]+)$", cb.get("data") or "")
    cv = st.get("cv") or {}
    if not m or cb["message"]["message_id"] != cv.get("mid") or m.group(2) not in cv.get("subs", []):
        answer_cb(cb, text="Це питання вже неактуальне 🙂")
        return
    on, sub, uid = m.group(1) == "1", m.group(2), cb["from"]["id"]
    v = cv.setdefault("v", {})
    h = who(uid)
    same = v.get(h) == [sub, on]
    v[h] = [sub, on]
    if not same and sub in subs():
        add_report(st, uid, sub, not on)
    answer_cb(cb,
              text=(f"💡 Дякуємо! Записали: у {sub} світло є" if on else f"🔌 Дякуємо! Записали: у {sub} світла ще немає"))
    if same:
        return
    cnt = {}
    for s_, o in v.values():
        c = cnt.setdefault(s_, [0, 0])
        c[0 if o else 1] += 1
    lines = [f"{s_} — " + ("💡 світло є" if c[0] > c[1] else "🔌 ще немає" if c[1] > c[0] else "в одних світло є, в інших немає") for s_, c in sorted(cnt.items())]
    try:
        api("editMessageText", chat_id=cb["message"]["chat"]["id"], message_id=cv["mid"],
            text=cv["base"] + "\n\n👥 <b>Відповіли сусіди:</b>\n" + "\n".join(lines), reply_markup=cv.get("kb"))
    except Exception as e:  # noqa: BLE001
        if "not modified" not in str(e):
            print("bot: chat vote edit failed", e)

def jobs_digest(st, now=None):
    """Once a day (10–12) new official city vacancies go to the chat «Робота» topic — quietly, at most 6."""
    now = now or datetime.datetime.now(KYIV)
    tp, chat = topics(), _chat()
    if st.get("auto_off") or not tp.get("jobs") or not chat:
        return
    jobs = _news().get("jobs") or []
    seen = set(st.get("jobs_seen", []))
    first = "jobs_seen" not in st
    new = [j for j in jobs if j.get("id") not in seen]
    if first:
        st["jobs_seen"] = sorted(j.get("id") for j in jobs if j.get("id"))[-200:]
        return
    if not new or not 10 <= now.hour < 12 or st.get("jobs_d") == now.date().isoformat():
        return
    st["jobs_d"] = now.date().isoformat()
    rows = [f"• <b>{html.escape(j.get('title', ''))}</b> — {html.escape(j.get('org', ''))}" + (f", {html.escape(j['pay'])}" if j.get("pay") else "") +
            (f' · <a href="{html.escape(j["url"])}">деталі</a>' if j.get("url") else "") for j in new[:6]]
    try:
        api("sendMessage", chat_id=chat, message_thread_id=tp["jobs"], disable_notification=True,
            text="💼 <b>Нові вакансії в Херсоні</b>\n\n" + "\n".join(rows) +
                 "\n\nШукаєте працівника чи роботу самі? Пишіть тут: що за робота · район · оплата · контакт.")
    except Exception as e:  # noqa: BLE001
        print("bot: jobs digest failed", e)
    ids = [j["id"] for j in jobs if j.get("id")]             # two channels with different numbering: what is on the list now is kept last
    st["jobs_seen"] = [i for i in st["jobs_seen"] if i not in ids][-200:] + ids



PROMPTS = {   # weekday → (topic, question); Sunday is for the «thank you» reminder
    0: ("light", "💡 <b>Як у вас сьогодні зі світлом?</b>\n\nНапишіть район або вулицю і підчергу — так сусіди бачать, де світло дали, а де ще ні 🙏"),
    1: ("market", "🛒 <b>Що шукаєте або хочете продати чи віддати?</b>\n\nПавербанки, ліхтарі, обігрівачі, речі, продукти — пишіть сюди одним повідомленням з фото 👇"),
    2: ("help", "🤝 <b>Кому потрібна допомога — або хто може допомогти?</b>\n\nЗарядити телефон, принести воду, підвезти, провідати літню людину. Напишіть, що потрібно і район."),
    3: ("talk", "🔦 <b>Поділіться лайфхаком:</b> як ви переживаєте відключення?\n\nЩо найкраще допомагає — павербанк, газова плитка, термос, ліхтарик-налобник? Ваш досвід комусь стане в пригоді 💛"),
    4: ("masters", "🔧 <b>Порадьте перевіреного майстра</b>\n\nЕлектрик, сантехнік, ремонт генераторів чи техніки — хто вам добре допоміг? Напишіть район, а номер майстра надсилайте в особисті."),
    5: ("pets", "🐾 <b>Покажіть своїх хвостиків!</b>\n\nАбо напишіть, якщо когось загубили чи знайшли — сусіди допоможуть 💛"),
    6: ("light", "POLL|Як у вас було зі світлом цього тижня?|Краще, ніж минулого|Так само|Гірше|Майже весь час без світла"),
}


def _chat():
    m = re.search(r"t(?:elegram)?\.me/([A-Za-z0-9_]{4,})", links()["chat"])
    return "@" + m.group(1) if m else ""


def greet_new(st, now=None):
    """New people in the chat: one friendly hello for everyone who joined (at most every 15 min), the previous hello is removed."""
    names = st.get("greet") or []
    t = time.time() if now is None else now
    chat = _chat()
    if not names or not chat or t - st.get("greet_t", 0) < 3 * 3600:
        return                                   # one hello for everyone who joined in the last hours, not one every 15 minutes
    if not 8 <= datetime.datetime.fromtimestamp(t, KYIV).hour < 22:
        return                                   # whoever joined at night is greeted in the morning, together
    st["greet"], st["greet_t"] = [], int(t)
    if st.get("greet_mid"):
        try_delete(chat, st["greet_mid"])
    who_ = ", ".join(html.escape(n) for n in names[:15]) + (f" та ще {len(names) - 15}" if len(names) > 15 else "")
    text = (f"👋 <b>Вітаємо нових сусідів: {who_}!</b>\n\n"
            "Розкажіть, з якого ви району 🙂\n\n"
            "💡 Немає світла? Напишіть підчергу — бот одразу скаже, це за графіком чи аварія\n"
            "🛒 Щось продаєте чи шукаєте — тема «Оголошення»\n"
            "🤝 Потрібна допомога — просто напишіть тут")
    try:
        r = api("sendMessage", chat_id=chat, text=text, disable_notification=True,
                reply_markup={"inline_keyboard": [[{"text": "🏠 Мій графік", "url": SITE},
                                                   {"text": "📤 Запросити", "url": "https://t.me/share/url?" + urllib.parse.urlencode(
                                                       {"url": SITE, "text": "💡 Чат сусідів Херсона: світло, продам/обміняю, допомога " + links()["chat"]})}]]})
        st["greet_mid"] = r["message_id"]
        bump(st, "ap_greet")
        auto_mark(st, "greet", r["message_id"])
    except Exception as e:  # noqa: BLE001
        print("bot: greet failed", e)


def prompt_day(now):
    """Days (every other one) when the chat gets the topic poll/prompt; on the others — «Питання дня»."""
    return now.date().toordinal() % 2 == 0


def daily_prompt(st, now=None):
    """Once a day at 17–19 a light question in one topic, so the chat has something to talk about; yesterday's is removed."""
    now = now or datetime.datetime.now(KYIV)
    q = PROMPTS.get(now.weekday())
    chat = _chat()
    if not ASK_ON:
        if st.get("prompt_mid") and not st.get("prompt_poll") and chat:
            try_delete(chat, st.pop("prompt_mid"))
        return
    if not prompt_day(now):
        return                                   # one bot post a day in the chat: a poll one day, «Питання дня» the next
    if st.get("auto_off") or not q or not 17 <= now.hour < 19 or st.get("prompt_d") == now.date().isoformat() or not chat:
        return
    tp = topics()
    if not tp.get(q[0]):
        return
    tid = topic_thread(q[0], tp)                 # a closed topic («Балачки») → General
    st["prompt_d"] = now.date().isoformat()
    if st.get("prompt_mid") and not st.get("prompt_poll"):      # polls stay: people like to see the results
        try_delete(chat, st["prompt_mid"])
    try:
        if q[1].startswith("POLL|"):
            parts = q[1].split("|")[1:]
            r = api("sendPoll", chat_id=chat, **thr_kw(tid), question=parts[0], options=[{"text": o} for o in parts[1:]],
                    is_anonymous=True, disable_notification=True)
        else:
            r = api("sendMessage", chat_id=chat, **thr_kw(tid), text=q[1], disable_notification=True)
        st["prompt_mid"], st["prompt_poll"] = r["message_id"], q[1].startswith("POLL|")
        bump(st, "ap_prompt")
        auto_mark(st, "prompt", r["message_id"], tid)
    except Exception as e:  # noqa: BLE001
        print("bot: prompt failed", e)


def gpv_changed(st, now=None):
    """Khersonoblenergo published a new schedule file (the site picks it up by itself) → tell the channel once."""
    now = now or datetime.datetime.now(KYIV)
    if not 7 <= now.hour < 23:
        return                                   # the site updates at once; the post waits for the morning (nothing is remembered yet)
    try:
        d = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return
    sha = d.get("sha") or ""
    times = {str(q.get("q")): [list(t) for t in q.get("times") or []] for q in d.get("queues", [])}
    old_sha, old_times = st.get("gpv_sha"), st.get("gpv_times")
    new_subs = sorted(x["id"] for q in d.get("queues", []) for x in q.get("subs", []))
    old_subs = st.get("gpv_subs")
    st["gpv_subs"] = new_subs
    fsha, prev_f = d.get("fsha"), st.get("gpv_fsha")
    if fsha:
        st["gpv_fsha"] = fsha
    if not sha or sha == old_sha:
        return
    st["gpv_sha"], st["gpv_times"] = sha, times
    if fsha and prev_f in (None, fsha):
        return                                   # the same file, only read better by the site: nothing new to announce
    if not old_sha or st.get("auto_off") or not channel_name():
        return                                   # first run: only remember
    if d.get("notice"):                          # a correction written by hand: tell subscribers quietly, no channel post
        for h, e in list((st.get("sb") or {}).items()):
            uid = _dec(e.get("c", ""))
            if uid:
                try:
                    api("sendMessage", chat_id=uid, disable_notification=True, text=d["notice"])
                except Exception:  # noqa: BLE001
                    pass
        return
    rows = [f"<b>{k} черга</b>: " + (", ".join(f"{a}–{'24:00' if b == '00:00' else b}" for a, b in v) or "без відключень")
            for k, v in sorted(times.items())]
    if times != old_times:
        text = ("🔄 <b>Херсонобленерго оновило графік відключень</b>\n\nНові години, коли світла немає:\n" + "\n".join(rows) +
                "\n\nСайт уже оновився сам — перевірте свою підчергу за адресою кнопкою нижче.")
    else:
        text = ("🔄 <b>Херсонобленерго оновило списки адрес по підчергах</b>\n\nГодини ті самі, але деякі будинки могли перейти в іншу підчергу. "
                "Сайт уже оновився — перевірте свою адресу кнопкою нижче.")
    struct = (old_subs != new_subs) if old_subs is not None else (old_times is not None and set(old_times) != set(times))
    if struct:
        text = text.replace("</b>", "</b>\n\n⚠️ Змінилися черги й підчерги — номер вашої підчерги міг стати іншим. "
                                    f"Тепер {len(times)} черг і {len(new_subs)} підчерг.", 1)
        for h, e in list((st.get("sb") or {}).items()):        # subscribers: check your підчерга again
            uid = _dec(e.get("c", ""))
            if uid:
                try:
                    api("sendMessage", chat_id=uid, disable_notification=True,
                        text="🔄 <b>Херсонобленерго оновило графік</b> — змінилися черги й підчерги.\n\n"
                             f"Ви отримуєте сповіщення для <b>{', '.join(e.get('s', []))}</b>. Перевірте свою адресу на сайті або просто напишіть її сюди — "
                             f"номер підчерги міг змінитися. Поки не зміните, сповіщення йдуть для <b>{', '.join(e.get('s', []))}</b> за новим графіком. Новий номер — /pidpys, вимкнути старий — /vidpys",
                        reply_markup={"inline_keyboard": [[{"text": "🗓 Перевірити адресу", "web_app": {"url": SITE}}]]})
                except Exception:  # noqa: BLE001
                    pass
    print("bot: gpv changed", to_channel(text, silent=True).strip())


LOOK = {"t": 0.0, "pause": 1}     # when the bot last asked Telegram for messages; how long to rest after a failure


def serve(st, timeout):
    """Take what people wrote or tapped and answer it. → the updates, or None when Telegram did not answer."""
    LOOK["t"] = time.time()
    try:
        ups = api("getUpdates", offset=st["offset"], timeout=timeout, allowed_updates=["message", "edited_message", "callback_query", "inline_query"])
    except Exception as e:  # noqa: BLE001
        print("bot:", e)
        LOOK["pause"] = min(10, LOOK["pause"] * 3)       # 3, 9, 10 s: one dropped connection must not cost people 10 s
        return None
    LOOK["pause"] = 1
    ack_all(ups)
    for u in ups:
        st["offset"] = u["update_id"] + 1
        try:
            if "callback_query" in u:
                handle_callback(st, u["callback_query"])
            elif "inline_query" in u:
                handle_inline(st, u["inline_query"])
            elif "edited_message" in u:
                if u["edited_message"]["chat"]["type"] in ("group", "supergroup"):
                    handle_edit(u["edited_message"], st)
            elif "message" in u:
                msg = u["message"]
                if msg["chat"]["type"] == "private":
                    handle_private(st, msg)
                elif msg["chat"]["type"] in ("group", "supergroup"):
                    handle_group(msg, st)
        except Exception as e:  # noqa: BLE001
            if "blocked by the user" in str(e) or "user is deactivated" in str(e):
                who_ = ((u.get("message") or u.get("callback_query") or {}).get("from") or {}).get("id")
                if who_ and forget(st, who(who_)):
                    print("bot: a person blocked the bot — subscription removed")
                continue                       # they blocked the bot: nothing to answer, not an error
            print("bot: update failed", e)
    LOOK["t"] = time.time()
    return ups


def run_jobs(st, jobs):
    """The regular jobs one after another; when they take long, people are answered in between. A slow job is named in the log."""
    got = False
    for f in jobs:
        t = time.time()
        try:
            admin_panel.run(st, f)               # /stop and «Пропустити» of /plan
        except Exception as e:  # noqa: BLE001
            print("bot:", f.__name__, "failed", e)
        if time.time() - t > 5:
            print(f"bot: {f.__name__} took {time.time() - t:.0f} s")
        if time.time() - LOOK["t"] > 3:
            got = bool(serve(st, 0)) or got
    return got


SURGE_SUBS, SURGE_GAP = 3, 50      # 50 s: GitHub Pages needs about 45, a newer commit would cancel the build that is under way


def neigh_words(path=None):
    """{підчерга: "off" | "on"}: what the site says from reports.json, the same rules as its tiles."""
    try:
        subs_ = json.loads((path or OUT).read_text(encoding="utf-8")).get("subs") or {}
    except Exception:  # noqa: BLE001
        return {}
    return {k: "off" if v.get("off", 0) > v.get("on", 0) else "on" for k, v in subs_.items()
            if v.get("off", 0) >= 2 and v["off"] > v.get("on", 0) or v.get("on", 0) >= 2 and v["on"] > 2 * v.get("off", 0)}


def surge(was, now_):
    """02.01.2027, 13:35: the light went off in the whole city, and the site waited for the end of the two-minute cycle.
    The neighbours' word is new in 3+ підчерги (gone or back) → the cycle ends at once and save.sh publishes it. A word that only
    faded out (an hour has passed) is not news."""
    return sum(1 for k, v in now_.items() if was.get(k) != v) >= SURGE_SUBS


def bar_public():
    """Is there a red bar in reports.json? It too must not wait for the end of the cycle: 02.01.2027 the official post of 13:44 was on the site at 13:49."""
    try:
        return bool(json.loads(OUT.read_text(encoding="utf-8")).get("acc"))
    except Exception:  # noqa: BLE001
        return False


def wait(seconds):
    global QUEUE_ON
    began = time.time()
    end = began + seconds
    public, bar = neigh_words(), bar_public()      # what the site shows now: the file as it was committed
    QUEUE_ON = True
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)      # the log shows when things really happened, not all at the end of the cycle
    if not TOKEN:
        time.sleep(max(0, seconds))
        return
    st = load()
    try:
        adminids.seal(TOKEN, ADMINS_F)           # a plain number in admins.txt is encrypted, save.sh commits the file
    except Exception as e:  # noqa: BLE001
        print("bot: admins.txt", type(e).__name__)
    me, err = "", None
    for attempt in range(4):        # a short network hiccup must not mark the bot «down» for two minutes
        try:
            me = api("getMe").get("username", "")
            break
        except Exception as e:  # noqa: BLE001
            err = e
            if "401" in str(e) or "Unauthorized" in str(e):
                break                   # a wrong token: retrying will not help
            time.sleep(3 + attempt * 4)
    if not me:
        print("bot: getMe failed", err)
        write_out(st, "")          # the site hides the «повідомити» button while the bot is down
        time.sleep(max(0, end - time.time()))
        return
    wake_held(st)
    admin_panel.run(st, remind_donate)
    set_meta(st)
    try:
        members(st)
    except Exception as e:  # noqa: BLE001
        print("bot: members", e)
    try:
        acc_bar(st)                       # the red bar's state before the pinned board is drawn
    except Exception as e:  # noqa: BLE001
        print("bot: acc bar failed", e)
    run_jobs(st, (autopost, daily_board, accidents, fact_track, light_board, topic_boards, new_topics_hello, meet_hello, tmp_cleanup, evening_summary, remind_soon, gpv_changed, daily_prompt, chat_question, morning_digest, hist_record, weekly_personal, monthly_thanks, weekly_quiz, jobs_digest, citymenu.daily, greet_new, prune_city))
    st["posts"] = (st.get("posts", []) + POSTS)[-20:]
    POSTS.clear()
    keep_copies(st)
    write_out(st, me)
    while True:
        left = int(end - time.time())
        if left <= 1:
            break
        if st.get("oq"):
            flush_out(st, min(SEND_SLICE, left - 1))
            left = max(1, int(end - time.time()))
        ups = serve(st, 0 if st.get("oq") else min(50, left))
        if ups is None:
            time.sleep(min(LOOK["pause"], max(0, end - time.time())))
            continue
        if st.get("greet"):
            greet_new(st)
        midnight_post(st)
        try:
            support_post(st)
        except Exception as e:  # noqa: BLE001
            print("bot: support post failed", type(e).__name__)
        if time.time() - st.get("acc_t", 0) > 120:
            st["acc_t"] = int(time.time())
            ups = run_jobs(st, (web_reports, accuracy.note, acc_followup, accidents, big_acc_channel, vb_ann, weekly_extra, city_rubric, sunday_post, pin_post, weather_post, vb_pic, vb_city_pic, early_back, evening_summary, weekly_owner, growth.weekly, accuracy.weekly, unknown_week, weekly_channel, tomorrow_channel, market_digest, newyear_post, xmas_post, holiday_post, water_post, ideas_hello, site_lessons, triage_misses, city_renames, lively.weekly_talk, lively.invite, citymenu.hello, city_week.run, city_week.chat_invite, columns.run, finds.run, ask.run, notices.tidy, ads.run, masters.tidy, masters.invite, admin_cmds.chat_reopen, admin_panel.due)) or ups
            prev = (AB_NOW.get("since"), AB_NOW.get("why"))
            try:
                acc_bar(st)
            except Exception as e:  # noqa: BLE001
                print("bot: acc bar failed", e)
            try:
                ab_channel(st)
            except Exception as e:  # noqa: BLE001
                print("bot: acc bar channel failed", e)
            if prev != (AB_NOW.get("since"), AB_NOW.get("why")) or AB_NOW and time.time() - st.get("ab_w", 0) > 600:
                st["ab_w"] = int(time.time())
                st["lb_dirty"] = True
                write_out(st, me)          # the site sees the bar appear / go within ~2 minutes
        if st.pop("lb_dirty", None) or time.time() - st.get("lb_t", 0) > 300:
            st["lb_t"] = int(time.time())
            try:
                light_board(st)
            except Exception as e:  # noqa: BLE001
                print("bot: light board failed", e)
        try:
            remind_soon(st)
        except Exception as e:  # noqa: BLE001
            print("bot: remind failed", e)
        try:
            remind_back(st)
        except Exception as e:  # noqa: BLE001
            print("bot: remind back failed", e)
        try:
            chat_back_ask(st)
        except Exception as e:  # noqa: BLE001
            print("bot: chat back ask failed", e)
        try:
            back_notify(st)
        except Exception as e:  # noqa: BLE001
            print("bot: back notify failed", e)
        if ups:
            write_out(st, me)
        if time.time() - began > SURGE_GAP and not st.get("oq") and (surge(public, neigh_words()) or bar_public() != bar):
            print("bot: the light changed in many підчерги, publishing now")
            break
    keep_copies(st)
    write_out(st, me)


if __name__ == "__main__":
    sys.modules["bot"] = sys.modules[__name__]       # «import bot» in rubric.py and others must give this bot, not a second copy without AB_NOW and CUR_ST
    if len(sys.argv) >= 3 and sys.argv[1] == "wait":
        wait(int(sys.argv[2]))
    else:
        print(__doc__)
