"""Self-check of the live page: opens index.html in a real browser (phone and computer)
and makes sure the main things work. Exit code 1 + a list of problems if anything is broken.

Run by .github/workflows/site-check.yml after every change of the page or the data.
Locally:  python scripts/site_check.py                  (needs: pip install playwright; playwright install chromium)
          python scripts/site_check.py midnight clock   (only these checks, see CHECKS)
"""
import concurrent.futures as cf
import contextlib
import datetime
import http.server
import io
import json
import multiprocessing
import os
import pathlib
import re
import socketserver
import sys
import threading
import time
import traceback
from zoneinfo import ZoneInfo

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
KYIV = ZoneInfo("Europe/Kyiv")
PROBLEMS = []


def bad(msg):
    PROBLEMS.append(msg)
    print("  ✗", msg)


def ok(msg):
    print("  ✓", msg)


class Server(socketserver.ThreadingTCPServer):      # several browsers ask at the same time
    daemon_threads = True
    request_queue_size = 64

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], ConnectionError):      # a closed page drops its downloads: not an error
            super().handle_error(request, client_address)


def serve():
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(ROOT), **k)

        def log_message(self, *a):
            pass

        def do_GET(self):
            if self.path.split("?")[0] == "/site.json":      # what the owner has hidden in /admin is not a fault of the site (panel_check gives its own)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b"{}")
                return
            super().do_GET()

    srv = Server(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return f"http://127.0.0.1:{srv.server_address[1]}/"


def live_items():
    """Announcements for today that are still ahead or going on (what the page must show)."""
    try:
        n = json.loads((ROOT / "news.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return 0
    now = datetime.datetime.now(KYIV)
    if n.get("date") != now.date().isoformat():
        return 0
    hm = now.hour * 60 + now.minute
    cnt = 0
    for p in n.get("posts", []):
        if p.get("cancel"):
            continue
        for it in p.get("items", []):
            h, m = map(int, it["to"].split(":"))
            f = sum(int(x) * k for x, k in zip(it["from"].split(":"), (60, 1)))
            end = h * 60 + m
            if end <= f:          # crosses midnight
                end += 1440
            if end > hm:
                cnt += 1
    return cnt


def check(pw, url, label, **ctx):
    print(f"— {label}")
    b = pw.chromium.launch()
    c = b.new_context(**ctx)
    pg = c.new_page()
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    # outside services (weather, banks, counter) are not part of this check
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1500)

    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    nq = len(data["queues"])
    cards = pg.locator("#qs .qc").count()
    (ok if cards == nq else bad)(f"розклад усіх черг: {cards} карток з {nq}")
    one = pg.evaluate("(()=>{const r=q=>document.querySelector(q).getBoundingClientRect(),o=document.getElementById('one');return [o.innerText.trim(),r('#one').bottom<=r('#st').top,!r('#newsw').height||r('#nowc').bottom<=r('#newsw').top+1||innerWidth>=1000,r('#nowc').bottom<=r('#mistow').top+1]})()")
    (ok if all(one[1:]) and (one[0] or pg.evaluate("document.documentElement.classList.contains('accon')")) else bad)(f"спершу світло: відповідь, пошук, будинки, місто ({one[0][:60]!r})")
    hi = pg.evaluate("(()=>{const r=q=>document.querySelector(q).getBoundingClientRect(),h=r('#hi .sup');return h.height>30&&h.top>=r('.go').bottom&&(innerWidth>=1000||h.bottom<=r('#nowc').top+14)})()")
    (ok if hi else bad)("«Підтримати» одразу під пошуком, перед будинками")
    wish = pg.inner_text("#wish").strip()
    (ok if wish else bad)("побажання в шапці")

    exp = live_items()
    rows = pg.locator("#newsd .nr").count()
    if exp:
        (ok if rows else bad)(f"оголошення ХМВА: у файлі {exp} актуальних, на сторінці {rows}")
    else:
        ok("актуальних оголошень зараз немає")

    for q, must in [("Ушакова 75", "підчерга"), ("Миру 22А", "підчерга"), ("2.3", "2.3"),
                    ("Eifrjdf 75", "підчерга"), ("Ushakova 75", "підчерга"), ("Независимости 75", "підчерга"),
                    ("Фуки 10", "немає у списку"),
                    # real streets the file does not have: never another street's hours («Ігоря Шпака» was answered with «Ігоря Сікорського»)
                    ("Ігоря Шпака 5", "немає в нинішньому графіку"), ("Привокзальна 5", "немає в нинішньому графіку"),
                    ("Дорофєєва 5", "немає в нинішньому графіку"), ("Молочна балка 5", "немає в нинішньому графіку"),
                    ("Бородіна 5", "немає в нинішньому графіку"), ("Михайла Драгоманова 5", "немає у списку"),
                    ("Кольцова 51", "вгадувати не будемо")]:
        pg.fill("#st", q)
        pg.click(".go")
        pg.wait_for_timeout(500)
        t = pg.inner_text("#ans") if pg.locator("#ans").count() else ""
        good = must.lower() in t.lower() and (must.startswith(("немає", "вгадувати")) or pg.locator("#ans .now").count() == 1)
        (ok if good else bad)(f"пошук «{q}»")
        if q == "Ушакова 75":                             # both thank-you rows (each phone has one of them, and none while the light is off or in an accident: 02.01 a real one failed this check): the words stay inside the button (01.01: the blue one was cut)
            cut = pg.evaluate("""(()=>{if(document.documentElement.classList.contains('noask'))return[];const d=document.querySelector('#ans .dnl');const s=document.createElement('div');s.className='dnl dnl-s';s.innerHTML='<div class="dnl-b one"><a href="#">❤️ Подякувати 20&nbsp;₴</a></div>';document.querySelector('#ans .big').append(s);
              const o=[d,s].filter(Boolean).flatMap(x=>[...x.querySelectorAll('.dnl-b a')]).filter(a=>{const r=document.createRange(),b=a.getBoundingClientRect();r.selectNodeContents(a);const z=r.getBoundingClientRect();return !b.width||z.left<b.left||z.right>b.right}).map(a=>a.textContent);s.remove();return o})()""")
            (bad if cut else ok)("подяка у відповіді: слова всередині кнопок" + (": " + ", ".join(cut) if cut else ""))

    # «Світло зараз» — a street: six houses in one row, every підчерга is one tile with one word; a tap shows its card with the neighbours' counts, the link opens the queue
    st = pg.evaluate("""(()=>{const hs=[...document.querySelectorAll('#citynow .nwh')],ts=[...document.querySelectorAll('#citynow [data-nw]')],ids=ts.map(b=>b.dataset.nw);
      const all=[1,2,3,4,5,6].flatMap(n=>qOfG(n).subs.map(z=>z.id));
      return {ok:hs.length===6&&ids.length===all.length&&all.every(i=>ids.includes(i))&&ts.every(b=>/^(Є|Немає|Поки є|Сусіди: є|Сусіди: немає|Не знаємо)$/.test(b.querySelector('.nwt').textContent.replace(/\\u00a0/g,' '))&&/світл|невідомо/.test(b.getAttribute('aria-label'))),
        row:new Set(hs.map(h=>Math.round(h.getBoundingClientRect().bottom))).size===1,
        out:ts.filter(b=>{const q=b.getBoundingClientRect(),r=document.createRange();return [...b.children].some(x=>{r.selectNodeContents(x);return [...r.getClientRects()].some(z=>z.width&&(z.left<q.left+.5||z.right>q.right-.5||z.top<q.top-1||z.bottom>q.bottom+1))})}).map(b=>b.dataset.nw)}})()""")
    (bad if st["out"] else ok)("слова у вікнах «Світло зараз» не вилазять за край" + (": " + ", ".join(st["out"]) if st["out"] else ""))
    pg.locator("#citynow [data-nw]").last.click()
    pg.wait_for_timeout(200)
    card = pg.inner_text("#citynow .nwc")
    pg.locator("#citynow .nwc [data-qgo]").click()
    pg.wait_for_timeout(200)
    (ok if st["ok"] and st["row"] and card.startswith("6.3") and "Сусіди" in card and not re.search(r"(є|немає) \d|по-різному", pg.inner_text("#citynow")) and pg.locator("details.qc.flash").count() == 1 else bad)("вулиця «Світло зараз»: 6 будинків в один ряд, на плитці одне слово, натискання показує номер і слова сусідів без чисел, посилання відкриває чергу")

    if pg.locator("#mistow").is_visible():      # «🏙️ Місто»: ten rows, each has a line and opens; the light stays above it
        rows = pg.locator("#mstr>details:visible")      # «Без опалення» hides itself in the warm months
        few = rows.count() if pg.locator("#mstm").is_visible() else 8      # phone: eight main tiles, the others under «Ще … розділів»
        if pg.locator("#mstm").is_visible():
            pg.click("#mstm")
        lines = [x.strip() for x in pg.locator("#mstr>details:visible>summary small").all_text_contents()]
        for i in range(rows.count()):
            if rows.nth(i).get_attribute("open") is None:      # not opened yet
                rows.nth(i).locator("summary").first.click()
        pg.wait_for_timeout(150)
        full = all(len(x) > 10 for x in pg.locator("#mstr>details:visible>.mb").all_inner_texts())
        below = pg.evaluate("(()=>{const m=document.getElementById('mistow').getBoundingClientRect(),f=document.getElementById('fw').getBoundingClientRect();return m.top>f.bottom-1})()")
        (ok if pg.locator("#mstr>details").count() >= 12 and few == 8 and len(lines) > 12 and all(lines) and full and below and pg.locator('#mstr a[href="tel:103"]').first.is_visible() else bad)("розділ «Місто»")

        if pg.evaluate("innerWidth<1000"):       # phone: the tile opens its block right here, a second tap closes it; no vague «Показати все»
            pg.click('#mstt [data-to="trk"]')
            opened = pg.locator("#mstp #trkn").is_visible()
            pg.click('#mstt [data-to="trk"]')
            (ok if opened and not pg.locator("#trkn").is_visible() and not pg.locator("#moreb").is_visible() else bad)("плитки «Міста» відкриваються на місці")
    pg.click("#pwr summary")
    pg.locator("#pwl .pr").first.click()
    pg.wait_for_timeout(200)
    (ok if "Разом" in pg.inner_text("#pwt") else bad)("калькулятор техніки")

    wide = pg.evaluate("document.documentElement.scrollWidth>innerWidth+1")
    (bad if wide else ok)("нічого не вилазить за край екрана")
    (ok if not errs else bad)("помилки в коді сторінки: " + ("немає" if not errs else "; ".join(errs[:3])))
    b.close()


def sticky_check(pw, url):
    """Computer: the right column follows the page while scrolling, but must never slide over the block below it."""
    b = pw.chromium.launch()
    worst_all = 0
    for w, h in ((1366, 768), (1648, 985), (1920, 1080)):
        c = b.new_context(viewport={"width": w, "height": h})
        pg = c.new_page()
        pg.route("**/api.open-meteo.com/**", lambda r: r.abort())
        pg.goto(url, wait_until="load")
        pg.wait_for_timeout(1200)
        H = pg.evaluate("document.documentElement.scrollHeight")
        for y in range(0, H, 200):
            pg.evaluate(f"scrollTo(0,{y})")
            pg.wait_for_timeout(20)
            o = pg.evaluate("(()=>{const r=document.querySelector('.colR'),t=document.querySelector('main>.thx')||document.querySelector('.foot');if(!r||!t)return 0;return r.getBoundingClientRect().bottom-t.getBoundingClientRect().top})()")
            worst_all = max(worst_all, o)
        c.close()
    b.close()
    if worst_all > 1:
        bad(f"комп'ютер: права колонка при прокрутці наїжджає на блок нижче (на {round(worst_all)} px)")
    else:
        ok("комп'ютер: права колонка при прокрутці ні на що не наїжджає")


def clock_check(pw, url):
    """The page at different times of day, the updater checked 10 minutes ago:
    no errors and no false «давно не перевіряли» (also right after midnight)."""
    b = pw.chromium.launch()
    for h, m in ((0, 5), (0, 40), (6, 0), (12, 30), (23, 50)):
        now = datetime.datetime(2026, 12, 11, h, m, tzinfo=KYIV)
        chk = (now - datetime.timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M")
        c = b.new_context(viewport={"width": 393, "height": 850}, timezone_id="Europe/Kyiv")
        pg = c.new_page()
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.clock.install(time=now)
        body = json.dumps({"checked": chk})
        pg.route("**/checked.json*", (lambda bd: (lambda r: r.fulfill(status=200, content_type="application/json", body=bd)))(body))
        pg.route("**/api.open-meteo.com/**", lambda r: r.abort())
        pg.goto(url, wait_until="load")
        pg.wait_for_timeout(1200)
        fresh = pg.evaluate("window.FRESH")
        cards = pg.evaluate("document.querySelectorAll('details.qc').length")
        t = f"{h:02d}:{m:02d}"
        if errs:
            bad(f"о {t}: помилка на сторінці: {errs[0][:120]}")
        elif not fresh or fresh.get("stale"):
            bad(f"о {t}: пише «{(fresh or {}).get('txt', 'нічого')}», хоча графік перевірили 10 хвилин тому")
        elif cards != len(json.loads((ROOT / "data.json").read_text(encoding="utf-8"))["queues"]):
            bad(f"о {t}: видно {cards} черг, а в графіку їх інша кількість")
        c.close()
    b.close()
    ok("час доби (північ, ранок, день, ніч): позначка «Графік перевірено» правильна")


def midnight_check(pw, url):
    """The page stays open past midnight: yesterday's announcements must not turn into «today's» while news.json is still old.
    The neighbours' words are set here: the real ones change all day («Сусіди: є» on the tile is right too, but it is not what this checks; 01.01.2027, three false letters)."""
    hm = lambda t: int(t[:2]) * 60 + int(t[3:5])  # noqa: E731
    table = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))["queues"]
    now = [q for q in table if any(hm(a) <= 1 < hm(b) or hm(b) <= hm(a) and (hm(a) <= 1 or 1 < hm(b)) for a, b in q["times"])]      # the schedule's hours run at 00:01
    sub = now[0]["subs"][0]["id"] if now else None
    b = pw.chromium.launch()
    c = b.new_context(viewport={"width": 384, "height": 850}, timezone_id="Europe/Kyiv")
    pg = c.new_page()
    pg.clock.install(time=datetime.datetime(2026, 12, 11, 23, 58, 30, tzinfo=KYIV))
    news = {"date": "2026-12-11", "city": [], "info": [], "jobs": [], "next": {"date": "2026-12-12", "posts": []}, "posts": [
        {"id": 1, "url": "https://t.me/kherson_miskrada/1", "at": "08:42", "posted": "11.12", "text": "черга 1", "cancel": False,
         "items": [{"subs": ["1.1", "1.2", "1.3"], "from": "09:00", "to": "12:00"}]}]}
    pg.route("**/news.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(news)))
    pg.route("**/reports.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps({"window": 60, "subs": {}})))
    pg.route("**/api.open-meteo.com/**", lambda r: r.abort())
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1000)
    pg.clock.run_for(130000)
    pg.wait_for_timeout(300)
    t = pg.evaluate("document.getElementById('newsd').innerText")
    tile = " ".join(pg.evaluate("i=>(document.querySelector(`#citynow [data-nw=\"${i}\"]`)||{innerText:''}).innerText", sub).split()) if sub else ""
    c.close()
    b.close()
    if sub and "Не знаємо" not in tile:                     # 01.01: before the first announcement of the day the schedule is only «possible»
        bad(f"після півночі, до першого оголошення ХМВА, у «Світло зараз» має бути «Не знаємо», а на плитці «{tile}»")
    if "09:00" in t:
        bad("після півночі відкрита сторінка показує вчорашнє оголошення як сьогоднішнє")
    else:
        ok("після півночі вчорашні оголошення з відкритої сторінки зникають")


def trolleybus_check(pw, url):
    """«Призупинено рух на 11-му маршруті»: only №11 is grey and stands, №9 and №12 stay as they were (02.01.2027: all three were grey)."""
    import news as parser
    day = "2027-01-02"
    post = lambda at, text: {"id": int(at[:2]), "url": "https://t.me/x/1", "at": at, "d": day, "kind": "transport", "text": text}  # noqa: E731
    s11, whole = post("12:52", "🚎 До уваги херсонців!\n\nНаразі тимчасово призупинено рух електротранспорту на 11-му маршруті."), post("13:10", "Тимчасово призупинено рух тролейбусів.")
    back = post("13:20", "UPD: 🚎 Відновлено рух тролейбусів на 9-му та 12-му маршрутах.")
    b = pw.chromium.launch()
    for city, grey, line, mine in (([s11], ["11"], "№11 не їздить", "є у списку"), ([s11, whole], ["9", "11", "12"], "стоять", "рух призупинено"), ([s11, whole, back], ["11"], "Їздять №9 і №12", "є у списку")):
        nj = {"date": day, "city": city, "info": [], "jobs": [], "posts": [], "next": {"date": "2027-01-03", "posts": []},
              "transport": {"bus": ["3"], "trol": ["9", "11", "12"], "nb": 26, "nt": 5, "url": "https://t.me/x/2", "at": "08:00", "d": day}}
        nj["transport"]["now"] = parser.trol_state(nj, day)
        c = b.new_context(viewport={"width": 384, "height": 850}, timezone_id="Europe/Kyiv")
        pg = c.new_page()
        pg.clock.install(time=datetime.datetime(2027, 1, 2, 13, 30, tzinfo=KYIV))
        pg.add_init_script("localStorage.setItem('gpv-route','t12')")
        pg.route("**/news.json*", lambda r, _=None, x=json.dumps(nj): r.fulfill(status=200, content_type="application/json", body=x))
        pg.route("**/api.open-meteo.com/**", lambda r: r.abort())
        pg.goto(url, wait_until="load")
        pg.wait_for_timeout(1000)
        got = pg.evaluate("[...document.querySelectorAll('#mistow [data-r^=t].off')].map(x=>x.textContent)")
        row = pg.evaluate("document.querySelector('#mistow [data-r^=t]').closest('details').textContent")
        if got != grey or line not in row or f"Тролейбус №12: {mine}" not in row:
            bad(f"тролейбуси на головній: сірі {got}, а мають бути {grey}; рядок «{' '.join(row.split())[:120]}»")
        else:
            ok(f"тролейбуси на головній: не їздять {', '.join(grey)}")
        if os.environ.get("SHOT") and len(city) == 1:
            pg.evaluate("const d=document.querySelector('#mistow [data-r^=t]').closest('details');d.open=true;d.scrollIntoView()")
            pg.wait_for_timeout(500)
            pg.screenshot(path=os.environ["SHOT"])
        c.close()
    b.close()


def same_words_check(pw, url):
    """01.01: «Сусіди пишуть: світла немає» on top and «Світло поки є» in the card of the same number: reports.json came after the card was drawn.
    02.01, 00:31: the same only after midnight, before the first announcement: so the clock is set, every run checks the night and the day."""
    b = pw.chromium.launch()
    for h, m in ((0, 20), (14, 0)):
        now = datetime.datetime.now(KYIV).replace(hour=h, minute=m)
        pg = b.new_page(viewport={"width": 384, "height": 777}, timezone_id="Europe/Kyiv")
        pg.clock.install(time=now)
        body = json.dumps({"window": 60, "subs": {"4.2": {"off": 12, "on": 0, "last": (now - datetime.timedelta(minutes=3)).strftime("%H:%M")}}})

        def late(r, _q, body=body):
            time.sleep(2)
            r.fulfill(status=200, content_type="application/json", body=body)
        pg.route("**/reports.json*", late)
        pg.goto(url + "?q=4.2", wait_until="domcontentloaded")
        try:
            pg.wait_for_function("window.REP&&window.NWSAY&&document.querySelector('#ans .now .w')", timeout=30000)
        except Exception:  # noqa: BLE001
            bad(f"о {h:02d}:{m:02d} немає відповіді за номером")
            continue
        pg.wait_for_timeout(1000)
        said, card = pg.evaluate("[NWSAY['4.2'].h,document.querySelector('#ans .now .w').innerText.replace(/\\s+/g,' ')]")
        pg.close()
        same = said.startswith("Сусіди") == card.startswith("Сусіди") and ("немає" in said) == ("немає" in card)
        (ok if same else bad)(f"о {h:02d}:{m:02d} номер угорі й у відповіді каже те саме ({said!r} / {card!r})")
    b.close()


def silent_check(pw, url):
    """02.01.2027, 13:43: the light went off in the whole city, reports.json did not reach the owner's phone, and the page said «Є» for 12 numbers
    and «Світло є в інших». Without the neighbours' words: «за графіком» only; they come → at once; no light almost everywhere → «Є» nowhere."""
    b = pw.chromium.launch()
    now = datetime.datetime(2027, 1, 2, 13, 43, tzinfo=KYIV)
    news = json.dumps({"date": "2027-01-02", "ann_d": "2027-01-01", "posts": [], "city": [], "info": [], "jobs": [], "next": {"date": "2027-01-03", "posts": []}})
    ids = [f"{q}.{s}" for q in range(1, 7) for s in (1, 2, 3)]
    rep = lambda off, on=(): json.dumps({"window": 60, "subs": {**{i: {"off": 10, "on": 0, "last": "13:40"} for i in off}, **{i: {"off": 0, "on": 5, "last": "13:40"} for i in on}}})  # noqa: E731
    wrong, shot = [], os.environ.get("SHOT")
    for name, body, want in (("не прийшли", None, {"1.1": "Графік: є", "4.1": "Графік: є", "2.1": "Не знаємо"}), ("немає майже всюди", rep([i for i in ids if i not in ("4.1", "3.3")], ["3.3"]), {"1.1": "Сусіди: немає", "4.1": "Не знаємо", "3.3": "Є"}),
                             ("немає всюди", rep(ids), {"4.1": "Сусіди: немає"}), ("лише черга 4", rep(["4.1", "4.2", "4.3"]), {"4.1": "Сусіди: немає", "1.1": "Є"}), ("черги 2 і 5 за графіком", rep(["2.1", "5.1", "1.1"]), {"4.1": "Є", "5.1": "Сусіди: немає"}),
                             ("офіційна аварія", json.dumps({"window": 60, "acc": {"why": "official", "at": "13:44", "at_date": "2027-01-02", "until": "2027-01-02T14:20+02:00", "subs": []},
                                                             "subs": {"1.1": {"off": 10, "on": 0, "last": "13:40"}, "4.1": {"off": 2, "on": 0, "last": "13:40"}, "3.3": {"off": 1, "on": 0, "last": "13:40"}, "5.2": {"off": 0, "on": 2, "last": "13:40"},
                                                                      "2.1": {"off": 0, "on": 5, "last": "13:40"}, "2.2": {"off": 0, "on": 5, "last": "13:40"}}}), {"5.2": "Сусіди: є", "1.1": "Немає", "4.1": "Сусіди: немає", "3.3": "Не знаємо"})):
        c = b.new_context(viewport={"width": 384, "height": 777}, timezone_id="Europe/Kyiv")
        pg = c.new_page()
        pg.clock.install(time=now)
        pg.route("**/news.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=news))
        asked = []

        def answer(r, _q, body=body, asked=asked):
            asked.append(1)
            if body and len(asked) > 1:                           # the first request dies: the page must ask again by itself
                r.fulfill(status=200, content_type="application/json", body=body)
            else:
                r.abort()
        pg.route("**/reports.json*", answer)
        pg.goto(url + "?q=4.1", wait_until="load")
        for _ in range(12):
            pg.clock.run_for(1000)
            pg.wait_for_timeout(60)
        tile = lambda i: " ".join(pg.evaluate("i=>document.querySelector(`#citynow [data-nw=\"${i}\"] .nwt`).innerText", i).split())  # noqa: E731,B023
        got = {i: tile(i) for i in want}
        card = " ".join((pg.evaluate("(document.querySelector('#ans .now .w')||{}).innerText") or "").split())
        pg.goto(url, wait_until="load")
        for _ in range(12):
            pg.clock.run_for(1000)
            pg.wait_for_timeout(60)
        top = " ".join(pg.evaluate("document.getElementById('one').innerText").split())
        if got != want:
            wrong.append(f"{name}: плитки {got}")
        if name in ("не прийшли",) and ("За графіком" not in top or "ще не завантажилось" not in top or card != "За графіком світло є"):
            wrong.append(f"{name}: «{top}», картка «{card}»")
        if name.startswith("немає") and ("Світло є" in top or "Схоже на аварію" not in top or "світло є" in card.lower()):
            wrong.append(f"{name}: «{top}», картка «{card}»")
        if name.startswith("офіц") and "є у 3 з 18" not in pg.evaluate("document.querySelector('#accb .accs').innerText"):
            wrong.append("червона смуга не каже, що світло повертається")
        if name.startswith("офіц") and not pg.evaluate("(()=>{const a=document.querySelector('#citynow .nwa').getBoundingClientRect(),c=document.getElementById('citynow').getBoundingClientRect();return a.left>=c.left+2&&a.right<=c.right-2})()"):
            wrong.append("рядок «Аварія в місті» виходить за картку")
        if name.startswith("черг") and "аварію" in top:
            wrong.append(f"{name}: «{top}»")
        if shot:
            pg.evaluate("document.fonts.ready")
            pg.screenshot(path=f"{shot}-{len(name)}.png", clip={"x": 0, "y": 0, "width": 384, "height": 1250}, full_page=True)
        c.close()
    b.close()
    (bad if wrong else ok)("сайт без слів сусідів і коли світла немає майже всюди" + (": " + "; ".join(wrong) if wrong else ""))


PLATE = {"аварія": None, "коротко": (["4.1", "4.2", "4.3", "1.1"], [], []), "довго": (["1.1", "1.2", "1.3", "2.1", "2.2", "2.3", "3.1", "3.2", "4.1", "4.3", "5.2"], [], ["6.3"]),
         "найдовше": ([f"{q}.{s}" for q in range(1, 7) for s in (1, 2)], [f"{q}.3" for q in range(1, 7)], []), "невідомо": ([], ["4.1", "1.1"], []), "усі є": ([], [], []),
         "майже всюди немає": ([], ["4.1", "3.3"], [f"{q}.{s}" for q in range(1, 7) for s in (1, 2, 3) if f"{q}.{s}" not in ("4.1", "3.3")]), "сусіди: ніде немає": ([], [], [f"{q}.{s}" for q in range(1, 7) for s in (1, 2, 3)]),
         "слова сусідів не прийшли": ([], ["2.1", "2.2", "2.3", "5.1", "5.2", "5.3"], [], "sch"), "не прийшли, усі за графіком": ([], [], [], "sch")}


def plate_check(pw, url):
    """02.01, the owner: the plate about the light must never push or cover the address field, also in an accident, with long lists, with the large font."""
    import datetime as dt
    now = dt.datetime.now(dt.timezone.utc)
    acc = {"why": "official", "at": "20:10", "at_date": f"{now:%Y-%m-%d}", "until": (now + dt.timedelta(hours=1)).isoformat(), "subs": []}
    b = pw.chromium.launch()
    wrong = []
    for w, h in ((384, 777), (360, 640), (1366, 768)):
        for big in ("", "1"):
            for name, sets in PLATE.items():
                c = b.new_context(viewport={"width": w, "height": h})
                c.add_init_script(f"if('{big}')localStorage.setItem('gpv-big','1')")
                pg = c.new_page()
                pg.route(url, lambda r: r.fulfill(body=r.fetch().text().replace("window.drawAllX=()=>drawAll();", "window.drawAllX=()=>drawAll();window.oneLine=oneLine;"), content_type="text/html"))
                state = None if sets else acc
                pg.route("**/reports.json*", lambda r, _q, a=state: r.fulfill(json=dict(r.fetch().json(), acc=a)))
                pg.goto(url, wait_until="load")
                pg.wait_for_function("window.oneLine&&document.querySelector('#one>*,#accb .accb')")
                pg.wait_for_timeout(500)
                r = pg.evaluate("""s=>{const A={},sch=s&&s[3];if(sch)window.REPLATE=1;for(let q=1;q<7;q++)for(let k=1;k<4;k++){const i=q+'.'+k,[off,unk,no]=s||[[],[],[]];
                    A[i]=off.includes(i)?{l:'off',c:'off',h:'Світла немає',s:'Увімкнуть <b>о 21:00</b>'}:unk.includes(i)?{l:'unk',c:'un',h:'Точно невідомо',s:''}:no.includes(i)?{l:'no',c:'un',h:'Сусіди пишуть: світла немає',s:''}:{l:sch||'on',c:'on',h:'Світло є',s:''}}
                  if(s)oneLine(A,false,s[2].length>11);
                  const R=q=>document.querySelector(q).getBoundingClientRect(),t=document.querySelector(s?'#one>*':'#accb'),f=R('#st'),g=R('#fw .go');
                  const cut=[...document.querySelectorAll('#one b,#one span,#one small')].some(e=>e.offsetHeight&&e.scrollWidth>e.parentElement.clientWidth+1);
                  return {shown:!!(t&&t.offsetHeight),over:!!t&&t.getBoundingClientRect().bottom>f.top,field:Math.round(f.bottom),button:Math.round(g.bottom),cut,wide:document.documentElement.scrollWidth-innerWidth}}""", sets)
                if not r["shown"] or r["over"] or r["field"] > h or r["button"] > h or r["cut"] or r["wide"] > 0:
                    wrong.append(f"{w}×{h}{', великий шрифт' if big else ''}, {name}: {r}")
                c.close()
    b.close()
    (bad if wrong else ok)("плашка про світло: поле адреси й кнопка на першому екрані, нічого не наїхало" + (": " + "; ".join(wrong) if wrong else ""))


def typing_check(pw, url):
    """02.01, the owner: after a tap on the address field all three rows of houses are on his phone's screen (the keyboard closed), also in an accident and with the large font."""
    now = datetime.datetime.now(datetime.timezone.utc)
    acc = {"why": "official", "at": "13:44", "at_date": f"{now:%Y-%m-%d}", "until": (now + datetime.timedelta(hours=1)).isoformat(), "subs": []}
    b = pw.chromium.launch()
    wrong = []
    for big in ("", "1"):
        for state in (None, acc):
            c = b.new_context(viewport={"width": 384, "height": 777})
            c.add_init_script(f"if('{big}')localStorage.setItem('gpv-big','1')")
            pg = c.new_page()
            pg.route("**/reports.json*", lambda r, _q, a=state: r.fulfill(json=dict(r.fetch().json(), acc=a)))
            pg.goto(url, wait_until="load")
            pg.wait_for_selector("#citynow .nwa" if state else "#citynow .nwg")
            pg.wait_for_timeout(700)
            pg.evaluate("document.getElementById('st').focus()")
            pg.wait_for_timeout(700)
            top, low, line = pg.evaluate("""[document.getElementById('st').getBoundingClientRect().top,Math.max(...[...document.querySelectorAll('#citynow .nwg')].map(e=>e.getBoundingClientRect().bottom)),
              [...document.querySelectorAll('#citynow .nwa')].every(e=>e.scrollWidth<=e.clientWidth)]""")
            if top < 0 or low > 777 or not line:
                wrong.append(f"{'великий' if big else 'звичайний'} шрифт{', аварія' if state else ''}: поле з {top:.0f}, низ будинків {low:.0f} з 777{'' if line else ', рядок аварії обрізано'}")
            c.close()
    b.close()
    (bad if wrong else ok)("коли вводять адресу, видно всі три ряди будинків" + (": " + "; ".join(wrong) if wrong else ""))


def support_check(pw, url):
    """01.01, the owner's phone (384 × 777): «Підтримати» whole on the first screen in both fonts, also under an answer of three lines; the city in the header is not cut."""
    b = pw.chromium.launch()
    low = []
    for big in ("", "1"):
        c = b.new_context(viewport={"width": 384, "height": 777})
        c.add_init_script(f"if('{big}')localStorage.setItem('gpv-big','1')")
        pg = c.new_page()
        pg.goto(url, wait_until="load")
        pg.wait_for_timeout(1000)
        y = pg.evaluate("""(()=>{const o=document.getElementById('one');if(o.offsetHeight)o.innerHTML='<div class="ohs city"><div class="one off"><b>Немає</b><span>черги 1, 2, 3.1, 3.2, 4.1, 4.3, 5.2</span><small>Увімкнуть <b>о 21:00</b></small></div><div class="one on"><b>Світло поки є</b><span>в інших чергах</span></div><p>Сусіди пишуть, що немає і в 6.3</p></div>';
          return document.querySelector('.supw').getBoundingClientRect().bottom})()""")
        for _ in range(2):                                        # opened twice: the same 16 sections, none of them twice
            pg.click(".tmm>summary")
            pg.wait_for_timeout(250)
            m = pg.evaluate("[...document.querySelectorAll('.tmp a')].map(a=>a.textContent.trim())")
            if len(m) != 16 or len(set(m)) != 16:
                bad(f"меню: {len(m)} розділів, різних {len(set(m))}")
            pg.click(".tmm>summary")
        if y > 777:
            low.append(f"{'великий' if big else 'звичайний'} шрифт: низ кнопки {y:.0f} з 777")
        c.close()
    b.close()
    (bad if low else ok)("«Підтримати» ціла на першому екрані" + (": " + "; ".join(low) if low else ""))


def dock_check(pw, url):
    """01.01, the owner: «Підтримати» must not vanish. Below the big pair one «Підтримати» button is always whole on the screen, in both fonts;
    the bar at the bottom is centred, never there while the search or the answer is, and ✕ hides it till tomorrow."""
    b = pw.chromium.launch()
    wrong = []
    for big in ("", "1"):
        c = b.new_context(viewport={"width": 384, "height": 777}, reduced_motion="reduce")
        c.add_init_script(f"if('{big}')localStorage.setItem('gpv-big','1')")
        pg = c.new_page()
        pg.goto(url, wait_until="load")
        pg.wait_for_timeout(1000)
        H = pg.evaluate("document.documentElement.scrollHeight")
        for y in list(range(0, H, 400)) + [1500]:                 # down the page, then back up
            pg.evaluate(f"scrollTo(0,{y})")
            pg.wait_for_timeout(80)
            bar, hi, n = pg.evaluate("""[!document.getElementById('fab').hidden,document.querySelector('.supw').getBoundingClientRect().bottom,
              [...document.querySelectorAll('a[href*="send.monobank"]')].filter(a=>{const q=a.getBoundingClientRect();return q.height>=40&&q.top>=0&&q.bottom<=innerHeight}).length]""")
            if bar and hi > 0:
                wrong.append(f"плашка внизу видна разом із пошуком ({y})")
            if hi < 0 and not n:
                wrong.append(f"немає «Підтримати» на екрані ({y})")
        lr = pg.evaluate("(()=>{const r=document.querySelector('.dockr').getBoundingClientRect();return [r.left,document.documentElement.clientWidth-r.right]})()")
        if abs(lr[0] - lr[1]) > 1:
            wrong.append(f"плашка не посередині: {lr}")
        pg.click(".dock .fx")
        pg.reload(wait_until="load")
        pg.evaluate("scrollTo(0,1500)")
        pg.wait_for_timeout(300)
        if not pg.evaluate("document.getElementById('fab').hidden"):
            wrong.append("хрестик не сховав плашку")
        c.close()
    b.close()
    (bad if wrong else ok)("«Підтримати» завжди на екрані" + (": " + "; ".join(wrong[:6]) if wrong else ""))


def tiles_check(pw, url):
    """01.01, the owner: «все отцентрированы чтобы были». The icon above the word, both in the middle of the tile: bottom of the page and the menu, both fonts."""
    b = pw.chromium.launch()
    wrong = []
    for big in ("", "1"):
        c = b.new_context(viewport={"width": 384, "height": 777})
        c.add_init_script(f"if('{big}')localStorage.setItem('gpv-big','1')")
        pg = c.new_page()
        for page in ("", "misto.html", "cherha/index.html"):
            pg.goto(url.rstrip("/") + "/" + page, wait_until="load")
            pg.wait_for_timeout(600)
            pg.click(".tmm>summary")
            pg.wait_for_timeout(200)
            n, off = pg.evaluate("""(()=>{const A=[...document.querySelectorAll('.tmp a,.allp>div a,nav.city a')].filter(a=>a.querySelector('i'));return [A.length,A.filter(a=>{
              const q=a.getBoundingClientRect(),i=a.querySelector('i').getBoundingClientRect(),r=document.createRange();r.setStartAfter(a.querySelector('i'));r.setEndAfter(a.lastChild);
              const x=r.getBoundingClientRect(),m=q.left+q.width/2;return Math.abs(i.left+i.width/2-m)>1.5||Math.abs(x.left+x.width/2-m)>1.5||i.bottom>x.top+3||x.width>q.width}).map(a=>a.textContent.trim())]})()""")
            if n != 32 or off:
                wrong.append(f"{page or 'головна'}{' (великий шрифт)' if big else ''}: плиток {n}, не по центру {off[:4]}")
        c.close()
    b.close()
    (bad if wrong else ok)("плитки розділів по центру" + (": " + "; ".join(wrong) if wrong else ""))


def photos_check(pw, url):
    """02.01, the owner: «Почему фото обрезанное» (two men without heads in the question of the day). Every photo is shown whole; only the small squares in a row of text are cut."""
    b = pw.chromium.launch()
    cut, n = [], 0
    for w in (384, 1366):
        pg = b.new_page(viewport={"width": w, "height": 800})
        for page in ("index.html", "misto.html", "misto-arkhiv.html", "kalendar.html"):
            pg.goto(url.rstrip("/") + "/" + page, wait_until="load")
            pg.wait_for_timeout(600)
            r = pg.evaluate("""(async()=>{document.querySelectorAll('[hidden]').forEach(e=>e.hidden=false);document.querySelectorAll('details').forEach(e=>e.open=true);
              const I=[...document.querySelectorAll('img')].filter(i=>!/svg/.test(i.src||i.dataset.src));for(const i of I){i.loading='eager';if(i.dataset.src)i.src=i.dataset.src}
              await Promise.all(I.map(i=>i.decode().catch(()=>{})));
              return I.filter(i=>i.clientWidth>80&&i.naturalWidth).map(i=>{const n=i.naturalWidth/i.naturalHeight,q=i.clientWidth/i.clientHeight;return [i.src.split('/').pop(),getComputedStyle(i).objectFit=='contain'?1:Math.min(n/q,q/n)]})})()""")
            n += len(r)
            cut += [f"{page} {w}: {f} видно {v:.0%}" for f, v in r if v < .94]
        pg.close()
    b.close()
    (bad if cut or not n else ok)(f"фото не обрізані ({n})" + (": " + "; ".join(cut[:5]) if cut else ""))


def rates_check(pw, url):
    """The rates are drawn after everything else inside a try: an error there only hides the block (31.12: it was hidden for hours)."""
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 384, "height": 850})
    pg.route("**/api.open-meteo.com/**", lambda r: r.abort())
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1500)
    hid = pg.evaluate("(document.getElementById('fx')||{hidden:true}).hidden")
    b.close()
    if hid and (ROOT / "rates.json").exists():
        bad("курс валют не показується: блок «Курс» порожній")
    else:
        ok("курс валют видно")


def sky_check(pw, url):
    """Header skyline (31.12, instead of the old drawing with clickable houses): the picture of the theme loads, stands under the buttons, goes dark in a city accident."""
    b = pw.chromium.launch()
    for w in (320, 393, 1366, 1920):
        for th, want in (("dark", "skyline-n"), ("light", "skyline-d")):
            c = b.new_context(viewport={"width": w, "height": 800})
            pg = c.new_page()
            pg.route("**/api.open-meteo.com/**", lambda r: r.abort())
            pg.add_init_script(f"localStorage.setItem('gpv-theme','{th}')")
            pg.goto(url, wait_until="load")
            pg.wait_for_timeout(500)
            get = """async()=>{const e=document.querySelector('.top .skl'),r=e.getBoundingClientRect(),u=getComputedStyle(e).backgroundImage.slice(5,-2),i=new Image();i.src=u;
              await i.decode().catch(()=>0);const h=Math.max(...[...document.querySelectorAll('.top>.wrap>p')].map(a=>a.getBoundingClientRect().bottom));return [u,i.naturalWidth,r.width,r.height,r.top-h]}"""
            u, iw, rw, rh, gap = pg.evaluate(get)
            if want not in u and not pg.evaluate("document.documentElement.classList.contains('citydark')") or iw < 500 or rw < w - 20 or rh < 60 or gap < -1:
                bad(f"місто в шапці ({w}px, {th}): {u}, ширина {iw}, місце {rw}x{rh}, відступ від слів {gap}")
            pg.evaluate("document.documentElement.classList.add('citydark')")
            if th == "dark" and "skyline-x" not in pg.evaluate(get)[0]:
                bad(f"місто в шапці ({w}px): під час аварії вікна світяться")
            c.close()
    pg = b.new_page(viewport={"width": 1366, "height": 800})
    for u in ("voda.html", "misto.html"):
        pg.goto(url.split("?")[0].rsplit("/", 1)[0] + "/" + u)
        pg.wait_for_timeout(500)
        if not pg.evaluate("document.querySelectorAll('#fsc .fm').length>2&&!/NaN|undefined/.test(document.getElementById('fsc').innerHTML)&&document.getElementById('fsay').textContent.length>9"):
            bad(f"жива картина внизу {u}: не намалювалась")
        if pg.evaluate("document.querySelector('.skl').getBoundingClientRect().width") < 1300:
            bad(f"місто в шапці {u}: не на всю ширину")
    pg = b.new_page(viewport={"width": 384, "height": 800})
    pg.route("**/api.open-meteo.com/**", lambda r: r.abort())
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(800)
    pg.evaluate("document.getElementById('fsc').scrollIntoView()")
    pg.wait_for_timeout(600)
    pos = "[...document.querySelectorAll('#fsc .fm')].map(e=>e.getBoundingClientRect().x)"
    x0 = pg.evaluate(pos)
    pg.wait_for_timeout(700)
    x1 = pg.evaluate(pos)
    if len(x0) < 8 or any(p == q for p, q in zip(x0, x1)):
        bad("вулиця внизу: щось не рухається")
    for k in ("ship", "boat", "rak", "trol", "bus", "old", "fish"):
        before = pg.inner_text("#fsay")
        pg.evaluate(f"document.querySelector('#fsc [data-f={k}]').click()")
        if pg.inner_text("#fsay") == before:
            bad(f"вулиця внизу: дотик «{k}» нічого не каже")
    b.close()
    ok("місто в шапці: малюнок є на кожному екрані, удень і вночі, в аварію темний")


def overflow_check(pw, url):
    """Phones, normal and big font: nothing sticks out of the queue cards, phone tiles and buttons."""
    b = pw.chromium.launch()
    probs = []
    for w in (320, 360, 393):
        for big in (0, 1):
            c = b.new_context(viewport={"width": w, "height": 800})
            pg = c.new_page()
            pg.route("**/api.open-meteo.com/**", lambda r: r.abort())
            if big:
                pg.add_init_script("localStorage.setItem('gpv-big','1')")
            pg.goto(url, wait_until="load")
            pg.wait_for_timeout(700)
            pg.evaluate("document.querySelectorAll('details.more').forEach(d=>d.open=true)")
            pg.evaluate("(()=>{const q=document.getElementById('qall');if(q&&!q.hidden)q.click();const m=document.getElementById('moreb');if(m&&m.offsetParent)m.click();const a=document.getElementById('msta');if(a)a.open=true})()")
            pg.wait_for_timeout(200)       # the short phone view: all queue cards and «Ще корисне» opened, so every card is measured
            found = pg.evaluate("""[...document.querySelectorAll('.bks a,.qc>summary,.sos a,.nzl,.svc a,.pls a,.pht a,.calls a')].filter(a=>{const r=a.getBoundingClientRect();if(!r.width)return false;
              return [...a.querySelectorAll('*')].some(e=>{const q=e.getBoundingClientRect();return q.width&&(q.right>r.right+1||q.left<r.left-1)})}).map(a=>a.textContent.trim().slice(0,24))""")
            for t in found:
                probs.append(f"{w}px{' (більший шрифт)' if big else ''}: «{t}»")
            narrow = pg.evaluate("(()=>{const a=document.querySelector('.qc'),f=document.querySelector('#fw .form');return a&&f?f.getBoundingClientRect().width-a.getBoundingClientRect().width:0})()")
            if narrow > 4:
                probs.append(f"{w}px: картки черг вужчі за форму пошуку на {round(narrow)} px")
            c.close()
    b.close()
    if probs:
        bad("текст вилазить за межі картки: " + "; ".join(probs[:6]))
    else:
        ok("телефон: у картках черг, банків і кнопках нічого не вилазить за край")


def alert_check(pw, url):
    """The owner's urgent message (alert.json) shows as a red bar and in the answer; an expired one is hidden."""
    import json as _j, datetime as _d
    b = pw.chromium.launch()
    now = _d.datetime.now(_d.timezone.utc)
    for live in (True, False):
        a = {"text": "Перевірка: у всьому місті немає світла", "set": now.isoformat(),
             "until": (now + _d.timedelta(hours=2 if live else -1)).isoformat()}
        c = b.new_context(viewport={"width": 393, "height": 800})
        c.route("**/api.open-meteo.com/**", lambda r: r.abort())
        c.route("**/alert.json*", (lambda bd: (lambda r: r.fulfill(status=200, body=bd, content_type="application/json")))(_j.dumps(a, ensure_ascii=False)))
        pg = c.new_page()
        pg.goto(url, wait_until="load")
        pg.wait_for_timeout(1200)
        shown = pg.evaluate("!document.getElementById('alertb').hidden")
        if shown != live:
            bad("термінове повідомлення: " + ("не показується" if live else "не ховається, коли час минув"))
        c.close()
    b.close()
    ok("термінове повідомлення: червона смуга з'являється і ховається вчасно")


def news_parse_check(path=None):
    """Every підчерга named in a ХМВА announcement («підчерги 2.1; 2.2; 2.3») must be in its parsed hours.
    A missed one means people of that підчерга are told «no outage» during an announced outage."""
    try:
        n = json.loads((path or ROOT / "news.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    posts = list(n.get("posts") or []) + list((n.get("next") or {}).get("posts") or [])
    miss = []
    for p in posts:
        m = re.search(r"підчерг\w*\s*([^)]*)\)", p.get("text") or "")
        if p.get("cancel") or not m:
            continue
        named = set(re.findall(r"(?<!\d)([1-6]\.[1-6])(?!\d)", m.group(1)))
        got = {x for it in p.get("items") or [] for x in it.get("subs", [])}
        if named - got:
            miss.append(f"{p.get('id')} ({p.get('at')}): у тексті {sorted(named)}, на сайті {sorted(got)}")
    if miss:
        bad("оголошення ХМВА розібрані не повністю: " + "; ".join(miss))
    else:
        ok(f"оголошення ХМВА розібрані повністю ({len(posts)} шт.)")


def announce_vs_table_check(news_path=None, data_path=None):
    """Today's ХМВА announcements must agree with the schedule table the site shows: the announced hours lie inside the hours of
    that підчерга, and the announced підчерги exist in the table. Many disagreements = the table is old or read wrongly."""
    try:
        n = json.loads((news_path or ROOT / "news.json").read_text(encoding="utf-8"))
        d = json.loads((data_path or ROOT / "data.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return

    def mins(t):
        h, m = t.split(":")
        return int(h) * 60 + int(m)

    win = {x["id"]: [(mins(a), mins(b) or 1440) for a, b in q.get("times", [])] for q in d.get("queues", []) for x in q.get("subs", [])}
    total, off = 0, []
    for p in list(n.get("posts") or []) + list((n.get("next") or {}).get("posts") or []):
        if p.get("cancel"):
            continue
        for it in p.get("items") or []:
            a, b = mins(it["from"]), mins(it["to"]) or 1440
            for sub in it.get("subs", []):
                total += 1
                if not any(a >= x and b <= y for x, y in win.get(sub, [])):
                    off.append(f"{sub} {it['from']}–{it['to']}")
    if total >= 6 and len(off) / total > 0.4:
        print(f"  ⚠ оголошення ХМВА не збігаються з таблицею графіка ({len(off)} з {total}: {', '.join(off[:5])}) — таблиця застаріла або розібрана неправильно")
    else:
        ok(f"оголошення ХМВА збігаються з таблицею графіка ({total - len(off)} з {total})")


def spelling_check(pw, url):
    """The site finds what people searched in the bot (queries.json: street words as people wrote them, no house numbers).
    Every spelling people used + a sample of the file's street names: the page must never say «немає у списку»."""
    try:
        q = json.loads((ROOT / "queries.json").read_text(encoding="utf-8")).get("q", {})
    except Exception:  # noqa: BLE001
        ok("пошук написань людей: queries.json ще немає")
        return
    ppl = [e.get("t") or e.get("to") for e in q.values() if e.get("src") == "people" and (e.get("t") or e.get("to"))][:250]
    rest = [e.get("t") or e.get("to") for e in q.values() if e.get("src") != "people" and (e.get("t") or e.get("to"))]
    probe = list(dict.fromkeys(ppl + rest[::max(1, len(rest) // 60)]))
    b = pw.chromium.launch()
    pg = b.new_page()
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1200)
    miss = []
    for s in probe:
        pg.fill("#st", s)
        pg.click(".go")
        pg.wait_for_timeout(120)
        if "немає у списку" in (pg.inner_text("#ans") if pg.locator("#ans").count() else ""):
            miss.append(s)
    b.close()
    (ok if not miss else bad)(f"пошук написань людей і назв з файлу: {len(probe) - len(miss)} з {len(probe)} знаходяться" +
                              (" · не знайдено: " + ", ".join(miss[:10]) if miss else ""))


def village_check(pw, url):
    """A village the file does not have never gets the підчерга of a city street with the same name; «нефтяников» is Нафтовиків;
    «Сонячна» answered with the lane «Сонячний» says so. Streets with look-alike names still work."""
    b = pw.chromium.launch()
    pg = b.new_page()
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1200)
    js = """q=>{const s=document.getElementById('st'),a=document.getElementById('ans');s.value=q;document.getElementById('sf').requestSubmit();
      const big=a.querySelector('.big'),nf=a.querySelector('.msg.nf h2'),fx=a.querySelector('.fixn');
      return{big:!!big,nf:nf?nf.innerText:'',fix:fx?fx.innerText:'',t:a.innerText}}"""
    wrong = []
    in_file = {r["d"] for r in _addr_rows()}
    for v, ru in (("Сонячне", "Солнечное"), ("Антонівка", "Антоновка"), ("Садове", "Садовое"), ("Приозерне", "Приозерное"), ("Комишани", "Камышаны")):
        if any(v in (d or "") for d in in_file):
            continue                                    # a new file has it now
        for q in (f"{v}, Піонерська 5", f"с. {v} Піонерська 5", f"{ru}, Пионерская 5", f"{v}, Садова 5", v):
            r = pg.evaluate(js, q)
            if r["big"] or v not in r["nf"]:
                wrong.append(q)
    for q, want in (("нефтяников 8", "Нафтовиків"), ("Піонерська 5", "Піонерська"), ("Молодіжна 5", "Молодіжна"), ("Чорнобаївка Таврійська 5", "Чорнобаївка"),
                    ("Приозерна", "Приозерна")):
        r = pg.evaluate(js, q)
        if r["nf"] or r["fix"] or want not in r["t"]:
            wrong.append(q)
    r = pg.evaluate(js, "Сонячна 5")
    if r["big"] and "Сонячний" in r["t"]:                  # still only the lane in the file (there as «Сибірський»)
        if "Сонячний" not in r["fix"]:
            wrong.append("Сонячна 5")
        pg.evaluate("dispatchEvent(new Event('news'))")       # the page redraws the answer by itself: the line must stay
        if not pg.query_selector("#ans .fixn"):
            wrong.append("Сонячна 5 (рядок зник)")
    else:
        print("    «Сонячна 5»: у файлі вже не лише провулок — рядок не перевірено")
    if pg.evaluate(js, "Сонячний 5")["fix"]:
        wrong.append("Сонячний 5")
    b.close()
    (ok if not wrong else bad)("пошук: села, яких немає у файлі, «нефтяников», «Сонячна»" + (" · не так: " + ", ".join(wrong) if wrong else ""))


def look_alike_check(pw, url):
    """A real street never gets the підчерга of a look-alike (the same cases as test_realnames.py for the bot)."""
    b = pw.chromium.launch()
    pg = b.new_page()
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1200)
    js = """q=>{const s=document.getElementById('st'),a=document.getElementById('ans');s.value=q;document.getElementById('sf').requestSubmit();
      const nf=a.querySelector('.msg.nf h2');return{big:!!a.querySelector('.big'),nf:nf?nf.innerText:'',t:a.innerText}}"""
    _addr_rows()
    import addr
    wrong = []
    for name, qs in (("Ігоря Шпака", ("Ігора Шпака 5", "Ігорь Шпака 5")), ("40-річчя Перемоги", ("40-річчя Перемоги 5",)), ("Героїв Херсона", ("Героїв Херсона 5",)),
                     ("Марії Фортус", ("Марїі Фортус 5",)), ("Гетьманський", ("гетмански 5",))):
        for q in qs if not addr.file_has(name) else ():
            r = pg.evaluate(js, q)
            if r["big"] or name not in r["nf"]:
                wrong.append(q)
    rows = addr.rows()
    for name in ("Новий", "Нафтовий", "Котляревського"):       # the house is not in the file: «немає», never another street
        own = [r for r in rows if name in r["street"]]
        n = next((n for n in range(150, 40, -1) if not any(addr.house_score(r["houses"], n, "") for r in own)), 0)
        if own and n and pg.evaluate(js, f"{name} {n}")["big"]:
            wrong.append(f"{name} {n}")
    for q in ("Героїв Коваленка 5", "Шевчука 5", "Миколаївське шосе 5 км"):
        if pg.evaluate(js, q)["big"]:
            wrong.append(q)
    b.close()
    (ok if not wrong else bad)("пошук: схожа назва не дає чужої підчерги" + (" · не так: " + ", ".join(wrong) if wrong else ""))


def russian_check(pw, url):
    """Streets by their Russian names give the same answer as by the Ukrainian ones (every 5th pair of ru_streets.txt and the ones that once went
    to another street); «Чорнобаївка, Шкільна 5» never answers with a street of the city; the suggestions understand Russian too."""
    _addr_rows()
    import test_russian
    once = ("Детский", "Степная", "Военный городок", "Херсонских летчиков", "Херсонская", "Полевая", "Лавренева", "40 лет Октября", "9 Января")
    P = [p for i, p in enumerate(test_russian.pairs()) if i % 5 == 0 or p[1] in once]
    b = pw.chromium.launch()
    pg = b.new_page()
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1200)
    js = """qs=>qs.map(q=>{const s=document.getElementById('st'),a=document.getElementById('ans');s.value=q;document.getElementById('sf').requestSubmit();
      const g=a.querySelector('.big');return g?'big '+(g.innerText.match(/\\b[1-6]\\.[1-9]\\b/)||[''])[0]:a.querySelector('.msg.nf')?'nf':'list'})"""
    ua, ru = pg.evaluate(js, [f"{p[0]}, {p[2]}" for p in P]), pg.evaluate(js, [f"{p[1]}, {p[2]}" for p in P])
    wrong = [f"{p[1]}, {p[2]}" for p, x, y in zip(P, ua, ru) if x != y]
    r = pg.evaluate("""q=>{const s=document.getElementById('st'),a=document.getElementById('ans');s.value=q;document.getElementById('sf').requestSubmit();
      const g=a.querySelector('.big');return g?g.innerText:''}""", "Чорнобаївка, Шкільна 5")
    if r and "Чорнобаївка" not in r:
        wrong.append("Чорнобаївка, Шкільна 5")
    if any("Залізничн" in x["street"] for x in _addr_rows()):
        pg.fill("#st", "железнодор")
        pg.wait_for_timeout(150)
        if "Залізничн" not in pg.inner_text("#sug"):
            wrong.append("підказки: «железнодор»")
    b.close()
    (ok if not wrong else bad)(f"пошук: російські назви вулиць ({len(P)}) дають те саме, що українські" + (" · не так: " + ", ".join(wrong[:10]) if wrong else ""))


def suggest_check(pw, url):
    """The suggestions name real streets that the file lacks, marked «немає у файлі»; a street of the file is never marked so."""
    b = pw.chromium.launch()
    pg = b.new_page()
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1200)
    _addr_rows()
    import addr
    wrong = []
    for name, typed in (("Привокзальна", "Привок"), ("Дорофєєва", "Дорофеева 5"), ("Перекопська", "Перек"), ("Ушакова", "Ушак")):
        pg.fill("#st", typed)
        s = pg.evaluate("[...document.querySelectorAll('#sug:not([hidden]) button')].map(b=>b.innerText)")
        mine = [x for x in s if name in x]
        if not mine or ("немає у файлі" in mine[0]) == addr.file_has(name):
            wrong.append(typed)
    b.close()
    (ok if not wrong else bad)("підказки: вулиці, яких немає у файлі, позначені" + (" · не так: " + ", ".join(wrong) if wrong else ""))


def _addr_rows():
    sys.path.insert(0, str(ROOT / "scripts"))
    import addr
    return addr.rows()


TYPO = []      # the answers of one part of typo_check; main() puts the parts together


def typo_part(pw, url, part):
    """Every street of the file, as people really type it: exact, small letters, «вул. …, N», a glued number, Russian letters, the old name,
    and two kinds of typos (a missing letter, two letters swapped). The right підчерга must be in the answer (alone or in a short list).
    Thousands of searches, the longest check: done in three parts at the same time, typo_report() counts them together."""
    import random
    sys.path.insert(0, str(ROOT / "scripts"))
    import addr
    rnd = random.Random(7)
    seen = {}
    for r in addr.rows():
        m = re.match(r"^(\d+(?:/\d+)?[А-ЯІЇЄҐа-яіїєґ]?)", (r["houses"] or "").strip())
        if m and "усе село" not in r["street"]:
            seen.setdefault((r["street"], r["d"]), (r["street"], m.group(1), r["sub"], r["d"]))
    city = re.compile(r"(?i)херсон|центр|район|таврійськ|житлоселищ|забалк|воєнк|шуменськ|зимівник|північн")

    def edit(w, kind):
        if len(w) < 7 or re.search(r"\d", w):
            return None
        i = rnd.randint(2, len(w) - 3)
        return w[:i] + w[i + 1:] if kind == "del" else w[:i] + w[i + 1] + w[i] + w[i + 2:]
    cases = []
    for st, n, sub, d in seen.values():
        base = re.sub(r"\s*\(([^()]*)\)\s*", " ", st).strip()
        old = re.search(r"\(([^()]*)\)", st)
        vil = "" if not d or city.search(d) else d.replace("с. ", "") + ", "
        first = base.split(" ")[0]
        ru = base.translate(str.maketrans("іїєІ", "ииеИ", "'’"))
        v = {"точно": f"{vil}{base} {n}", "малими": f"{vil}{base} {n}".lower(), "вул.": f"{vil}вул. {base}, {n}",
             "російськими літерами": f"{vil}{ru} {n}" if ru != base else None, "стара назва": f"{vil}{old.group(1)} {n}" if old else None}
        for kind in ("del", "swap"):
            e = edit(first, kind)
            v["пропущена літера" if kind == "del" else "переставлені літери"] = f"{vil}{base.replace(first, e, 1)} {n}" if e else None
        cases += [{"k": k, "q": q, "sub": sub} for k, q in v.items() if q]
    js = """(cases)=>{const out=[];const st=document.getElementById('st'),ans=document.getElementById('ans'),f=document.getElementById('sf');
      for(const c of cases){st.value=c.q;f.requestSubmit();const t=ans.innerText||'',has=new RegExp('(^|[^0-9.])'+c.sub.replace('.','\\\\.')+'(?![0-9])').test(t);
        out.push([c.k,c.q,ans.querySelector('.msg.nf')&&!ans.querySelector('.vnf .grp,.vnf li')?'nf':has?'ok':ans.querySelector('.big')?'wrong':'other'])}return out}"""
    b = pw.chromium.launch()
    pg = b.new_page()
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1200)
    cases = cases[part::3]
    for i in range(0, len(cases), 300):
        TYPO.extend(pg.evaluate(js, cases[i:i + 300]))
    b.close()


def typo1_check(pw, url):
    typo_part(pw, url, 0)


def typo2_check(pw, url):
    typo_part(pw, url, 1)


def typo3_check(pw, url):
    typo_part(pw, url, 2)


def typo_report(res):
    kinds = list(dict.fromkeys(x[0] for x in res))
    worst = []
    for k in kinds:
        rr = [x for x in res if x[0] == k]
        fail = [x for x in rr if x[2] in ("nf", "wrong", "other")]
        limit = 0.02 if k in ("пропущена літера", "переставлені літери") else 0.005
        line = f"пошук «{k}»: {len(rr) - len(fail)} з {len(rr)}"
        if len(fail) > limit * len(rr):
            worst.append(line + " · не так: " + ", ".join(x[1] for x in fail[:6]))
        else:
            ok(line)
    for w in worst:
        bad(w)


def tools_check(pw, url):
    """📅 the calendar and 🖼 the picture under the answer: the buttons are there, the picture is made, a calendar file exists for every підчерга."""
    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    subs = [s["id"] for q in data["queues"] for s in q["subs"]]
    miss = [x for x in subs if not (ROOT / "ics" / f"{x}.ics").exists()]
    if miss:
        bad(f"календар: немає файлів ics для {miss}")
    else:
        ok(f"календар: файли для всіх {len(subs)} підчерг")
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 390, "height": 900}, accept_downloads=True)
    pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
    errs = []
    pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(url, wait_until="load")
    pg.wait_for_timeout(1000)
    pg.fill("#st", subs[0])
    pg.keyboard.press("Enter")
    pg.wait_for_timeout(800)
    if not pg.query_selector("#cal") or not pg.query_selector("#pic"):
        bad("під відповіддю немає кнопок «У календар» і «Картинка»")
    else:
        pg.click("#cal")
        hrefs = pg.eval_on_selector_all("#calp a", "e=>e.map(a=>a.href)")
        if not any(h.startswith("webcal://") and h.endswith(f"/ics/{subs[0]}.ics") for h in hrefs):
            bad(f"календар: неправильне посилання {hrefs}")
        try:
            with pg.expect_download(timeout=8000):
                pg.click("#pic")
            ok("картинка графіка робиться, календар відкривається")
        except Exception as e:  # noqa: BLE001
            bad(f"картинка графіка не зробилась: {str(e)[:80]}")
    if errs:
        bad(f"помилки JS: {errs[:2]}")
    b.close()


def lessons_check(pw, url):
    """A street nobody knows → the page tells the bot which one («miss/…»), or the bot cannot learn new spellings.
    Checked on the page itself: the visitor statistics are sampled and show 0 of these rare marks on an ordinary day (30.12)."""
    b = pw.chromium.launch()
    pg = b.new_page()
    pg.add_init_script("window.SENT=[];window.goatcounter={count:x=>window.SENT.push(String(x.path))}")
    pg.route("**/gc.zgo.at/**", lambda r: r.abort())
    pg.goto(url)
    pg.wait_for_function("window.gcPath && window.LRN")
    pg.fill("#st", "Абракадабрська 5")
    pg.press("#st", "Enter")
    try:
        pg.wait_for_function("window.SENT.some(x=>x.startsWith('miss/'))", timeout=8000)
        ok("незнайдена вулиця: сайт передає боту, яку не знайшли")
    except Exception:  # noqa: BLE001
        bad("сайт не передає боту, які вулиці люди не знайшли (index.html → LRN.miss)")
    # «first time today» (/rist): once a day, again the next day, and kept over a reload
    day = "window.SENT.filter(x=>/^day\\/[0-6]\\/[0-9]$/.test(x)).length"
    pg.evaluate("localStorage.removeItem('gpv-day');SENT.length=0;gcDay();gcDay()")
    one = pg.evaluate(day)
    pg.reload()
    pg.wait_for_function("!!window.gcDay")
    again = pg.evaluate("gcDay()," + day)
    pg.evaluate("localStorage.setItem('gpv-day','2020-01-01');gcDay()")
    if (one, again, pg.evaluate(day)) == (1, 0, 1):
        ok("різні люди за добу: сайт передає перший захід раз на день")
    else:
        bad("сайт неправильно рахує різних людей за добу (index.html → gcDay)")
    b.close()


def gps_check(pw, url):
    """«Знайти мою адресу» with a fake phone and a fake map: a rough or a foreign place never shows somebody else's підчерга."""
    rows = _addr_rows()
    vil = next((v for v in ("Антонівка", "Комишани", "Садове") if not any(v in (r["d"] or "") for r in rows)), "")

    def house(street, num, dy):                            # dy — metres to the north of the point
        return {"type": "node", "lat": LA + dy / 111e3, "lon": LO, "tags": {"addr:street": street, "addr:housenumber": num}}
    LA, LO, CORS = 46.64, 32.61, {"Access-Control-Allow-Origin": "*"}
    two = [house("вулиця Піонерська", "5", 14), house("Перекопська вулиця", "146", 20), house("Перекопська вулиця", "148", 30), house("Перекопська вулиця", "150", 40)]
    mixed = [house("Перекопська вулиця", "146", 5), house("Перекопська вулиця", "148", 12)]   # 5.1 and 6.3 in the file
    # the person is inside a long building whose centre is farther than the next house
    wide = {"type": "way", "tags": {"addr:street": "Перекопська вулиця", "addr:housenumber": "146"},
            "geometry": [{"lat": LA + y / 111e3, "lon": LO + x / 76e3} for y, x in ((-5, -5), (-5, 75), (5, 75), (5, -5), (-5, -5))]}
    city = {"road": "Перекопська вулиця", "house_number": "146", "city": "Херсон"}
    # name, points [(lat, lon, accuracy)] of the satellites, point without them, address on the map, houses (None — the map is silent)
    cases = [
        ("точно", [(LA, LO, 12)], None, city, two),
        ("точно, карта будинків мовчить", [(LA, LO, 15)], None, city, None),
        ("поруч інша підчерга", [(LA, LO, 20)], None, city, mixed),
        ("довгий будинок", [(LA, LO, 12)], None, {"road": "Перекопська вулиця", "city": "Херсон"}, [house("Перекопська вулиця", "148", 14), wide]),
        ("±120 м", [(LA, LO, 120)], None, city, two),
        ("±800 м", [(LA, LO, 800)], None, city, two),
        ("±3 км", [(LA, LO, 3000)], None, city, two),
        ("за містом", [(45.0, 34.0, 5)], None, city, two),
        ("супутники за містом, Wi-Fi у місті", [(45.0, 34.0, 5)], (LA, LO, 12), city, two),
        ("лише Wi-Fi", [], (LA, LO, 12), city, two),
        ("без номера", [(LA, LO, 15)], None, {"road": "Ушакова", "city": "Херсон"}, two),
        ("будинок за 200 м", [(LA, LO, 15)], None, dict(city, far=1), []),
        ("карти немає", [(LA, LO, 15)], None, None, None),
        ("село з файлу", [(LA, LO, 15)], None, {"road": "Шкільна вулиця", "house_number": "5", "village": "Степанівка"}, []),
        ("інше місто", [(LA, LO, 15)], None, {"road": "Перекопська вулиця", "house_number": "146", "town": "Олешки"}, two),
    ]
    if vil:
        cases.append(("село не з файлу", [(LA, LO, 15)], None, {"road": "Перекопська вулиця", "house_number": "146", "village": vil}, two))
    b, wrong = pw.chromium.launch(), []
    for name, sat, wifi, address, houses in cases:
        pg = b.new_page()

        def route(r):                                     # called at once, before the next case
            u = r.request.url
            if u.startswith(url):
                return r.continue_()
            if "nominatim" in u and address:
                return r.fulfill(json={"address": address, "boundingbox": [str(LA + .0018), str(LA + .002), str(LO), str(LO)] if "far" in address else []}, headers=CORS)
            if "overpass" in u and houses is not None:
                return r.fulfill(json={"elements": houses}, headers=CORS)
            return r.abort()
        pg.route("**/*", route)
        pg.add_init_script("""([sat,wifi])=>{const P=a=>({coords:{latitude:a[0],longitude:a[1],accuracy:a[2]},timestamp:Date.now()});
          const T=window.setTimeout;window.setTimeout=(f,ms,...a)=>T(f,ms>=6000&&ms<=10000?ms/20:ms,...a);
          Object.defineProperty(navigator,'geolocation',{value:{watchPosition(ok){sat.forEach((a,i)=>T(()=>ok(P(a)),20*(i+1)));return 1},clearWatch(){},
            getCurrentPosition(ok,bad){T(()=>wifi?ok(P(wifi)):bad({code:3}),20)}}})}""".join(("(", f")({json.dumps([sat, wifi])})")))
        pg.goto(url, wait_until="load")
        pg.wait_for_timeout(500)
        pg.click("#gps")
        pg.wait_for_function("!document.getElementById('gps').disabled")
        pg.wait_for_timeout(300)
        js = """()=>{const q=s=>[...document.querySelectorAll(s)];const n=document.querySelector('#ans .big .num');
          return{sub:n?n.innerText.trim():'',msg:document.getElementById('gpsm').innerText,st:document.getElementById('st').value,ans:document.getElementById('ans').innerText,
            btn:q('.gpsalt button').map(x=>[x.querySelector('span').innerText,(x.querySelector('em')||{innerText:''}).innerText.replace('підчерга ','')])}}"""
        r = pg.evaluate(js)
        good = {
            "точно": r["sub"] and "146" in r["st"] and len(r["btn"]) == 3,
            "точно, карта будинків мовчить": r["sub"] and not r["btn"],
            "поруч інша підчерга": not r["sub"] and "різними" in r["msg"] and len({x[1] for x in r["btn"]}) == 2,
            "довгий будинок": r["sub"] and "146" in r["st"],
            "±120 м": not r["sub"] and "±120" in r["msg"] and len(r["btn"]) == 3 and all(x[1] for x in r["btn"]),
            "±800 м": not r["sub"] and not r["btn"] and "Wi-Fi" in r["msg"],
            "±3 км": not r["sub"] and not r["btn"] and "Точне" in r["msg"] and "3 км" in r["msg"],
            "за містом": not r["sub"] and "за межами" in r["msg"],
            "супутники за містом, Wi-Fi у місті": r["sub"] and "146" in r["st"],
            "лише Wi-Fi": r["sub"] and "146" in r["st"],
            "без номера": not r["sub"] and len(r["btn"]) >= 3,
            "будинок за 200 м": not r["sub"] and "вручну" in r["msg"],
            "карти немає": not r["sub"] and "вручну" in r["msg"],
            "село з файлу": r["st"].startswith("Степанівка") and "Степанівка" in r["ans"],
            "інше місто": not r["sub"] and "Олешки" in r["msg"],
            "село не з файлу": not r["sub"] and vil in r["ans"],
        }[name]
        if not good:
            wrong.append(f"{name}: {r}")
        # what a button promises is what the answer says
        for i, (_, sub) in enumerate(r["btn"] if name in ("±120 м", "поруч інша підчерга") else []):
            pg.click("#gps")
            pg.wait_for_selector(".gpsalt button")
            pg.locator(".gpsalt button").nth(i).click()
            pg.wait_for_timeout(200)
            if pg.evaluate(js)["sub"] != sub:
                wrong.append(f"кнопка {r['btn'][i]}: {pg.evaluate(js)['sub']}")
        pg.close()
    # the phone refuses: what to do depends on why
    TG, VB, IP = "Mozilla/5.0 (Linux; Android 14) Telegram-Android/11", "Mozilla/5.0 (Linux; Android 14; Pixel; wv) Chrome/140", "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari"
    for ua, state, want in ((None, "prompt", "ще раз і оберіть"), (None, "granted", "вимкнене"), (None, "denied", "значок ліворуч"),
                            (TG, "prompt", "у браузері"), (VB, "denied", "у браузері"), (IP, "prompt", "Служби локації")):
        pg = b.new_page(**({"user_agent": ua} if ua else {}))
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(url) else r.abort())
        pg.add_init_script("""const S=%s;navigator.permissions.query=async()=>({state:S});Object.defineProperty(navigator,'geolocation',{value:{
          watchPosition(ok,bad){setTimeout(()=>bad({code:1}),20);return 1},clearWatch(){},getCurrentPosition(){}}})""" % json.dumps(state))
        pg.goto(url, wait_until="load")
        pg.wait_for_timeout(500)
        pg.click("#gps")
        pg.wait_for_timeout(300)
        got = pg.evaluate("document.getElementById('gpsm').innerText")
        if want not in got:
            wrong.append(f"відмова {state} {ua}: {got}")
        pg.close()
    b.close()
    (ok if not wrong else bad)("GPS: неточне місце, село, місце за містом" + (" · не так: " + "; ".join(wrong)[:1500] if wrong else ""))


def panel_check(pw, url):
    """«Оголошення на сайті» and «Розділи сайту» of the bot's /admin: site.json → the main page and the menus (site.js)."""
    b, wrong = pw.chromium.launch(), []
    import sitectl
    keys = list(sitectl.NAMES)
    for w in (390, 1280):
        pg = b.new_page(viewport={"width": w, "height": 850})
        state = {"note": {"t": "<b>Тест</b> https://svitlo-kherson.github.io/voda.html, (0552) 48-06-20", "until": None}, "hide": ["retsepty", "wish", "quiz"]}
        pg.on("pageerror", lambda e: wrong.append(f"{w}: помилка {e}"))
        pg.route("**/*", lambda r: r.abort() if not r.request.url.startswith(url) else r.continue_())
        pg.route("**/site.json*", lambda r: r.fulfill(status=200, content_type="application/json", body=json.dumps(state)))
        seen = lambda: pg.evaluate("""()=>{const v=s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).length,n=document.querySelector('#sitew p');document.documentElement.classList.add('x');
          const m=document.getElementById('mstm');if(m&&m.offsetHeight&&m.getAttribute('aria-expanded')==='false')m.click();
          return{note:n?n.textContent:'',links:n?n.querySelectorAll('a').length:0,bold:n?n.querySelectorAll('b').length:0,under:n?n.getBoundingClientRect().top>document.getElementById('fw').getBoundingClientRect().bottom-1:null,
           food:v('a.k-retsepty,details.k-retsepty,.tdy a[href*=retsepty]'),wish:v('#wishw'),quiz:v('#tdq'),rows:v('#mstr>*'),all:v('.allp>div>a'),wide:document.documentElement.scrollWidth>innerWidth,
           always:[v('#st'),v('#nowc'),v('details.k-svitlo'),v('details.k-telefony')].every(x=>x)}}""")  # noqa: E731
        pg.goto(url, wait_until="load")
        pg.wait_for_timeout(900)
        r = seen()
        if r["note"] != "<b>Тест</b> svitlo-kherson.github.io/voda.html, (0552) 48-06-20" or r["links"] != 2 or r["bold"] or not r["under"]:
            wrong.append(f"{w}: оголошення {r}")
        if r["food"] or r["wish"] or r["quiz"] or r["wide"] or not r["always"] or r["all"] != 15:
            wrong.append(f"{w}: сховане {r}")
        state.update(note={"t": "старе", "until": "2026-01-01T10:00+02:00"}, hide=keys)      # all that can be hidden; the announcement is over
        pg.reload(wait_until="load")
        pg.wait_for_timeout(900)
        r = seen()
        if r["note"] or r["all"] != 3 or not r["always"] or r["wide"] or pg.evaluate("[...document.querySelectorAll('#strip,.tdy')].some(e=>e.getClientRects().length)"):
            wrong.append(f"{w}: сховано все {r}")
        pg.goto(url + "haz.html", wait_until="load")
        pg.wait_for_timeout(500)
        n = pg.evaluate("[...document.querySelectorAll('nav.city>a')].filter(e=>e.offsetHeight).length")
        state.update(hide=[])
        pg.goto(url, wait_until="load")
        pg.wait_for_timeout(900)
        r = seen()
        if n != 3 or not r["food"] or r["all"] != 16:
            wrong.append(f"{w}: меню сторінок {n}, повернуто {r}")
        pg.close()
    b.close()
    (ok if not wrong else bad)("оголошення й сховані розділи з /admin" + (" · не так: " + "; ".join(wrong)[:1500] if wrong else ""))


def phone_check(pw, url):
    check(pw, url, "телефон", **pw.devices["Pixel 5"])


def computer_check(pw, url):
    check(pw, url, "комп'ютер", viewport={"width": 1366, "height": 800})


CHECKS = (typo1_check, typo2_check, typo3_check, phone_check,      # the longest first
          computer_check, clock_check, midnight_check, trolleybus_check, same_words_check, silent_check, plate_check, typing_check, support_check, dock_check, tiles_check, photos_check, rates_check, sticky_check, sky_check, overflow_check, alert_check,
          spelling_check, village_check, look_alike_check, russian_check, suggest_check, tools_check, lessons_check, gps_check, panel_check)


def run_one(name, url):
    """One check in a process and a browser of its own. A check that breaks is a problem too, and the others still run."""
    PROBLEMS.clear()
    TYPO.clear()
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            with sync_playwright() as pw:
                globals()[name](pw, url)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc(file=out)
            bad(f"перевірка {name} обірвалася: {str(e).splitlines()[0][:150] if str(e) else type(e).__name__}")
    return out.getvalue(), list(PROBLEMS), list(TYPO)


def main(names=()):
    todo = [f.__name__ for f in CHECKS if not names or f.__name__.removesuffix("_check") in names]
    if not todo:
        sys.exit("немає такої перевірки; є: " + ", ".join(f.__name__.removesuffix("_check") for f in CHECKS))
    url = serve()
    news_parse_check()
    announce_vs_table_check()
    found, typed = list(PROBLEMS), []
    PROBLEMS.clear()
    # several at a time, one core is left free: the checks wait for the page by the clock.
    # On GitHub one by one: three browsers at once (7 GB and all the cores) and GitHub switched the machine off after a minute (01.01.2027, twice)
    workers = 1 if os.environ.get("GITHUB_ACTIONS") else max(1, min(3, (os.cpu_count() or 2) - 1))
    with cf.ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn")) as ex:
        for f in cf.as_completed([ex.submit(run_one, n, url) for n in todo]):
            out, probs, typo = f.result()
            print(out, end="", flush=True)
            found += probs
            typed += typo
    typo_report(typed)
    found += PROBLEMS
    if found:
        print("\nПРОБЛЕМИ:\n" + "\n".join("- " + p for p in found))
        (ROOT / "site_check_problems.txt").write_text("".join(f"- {p}\n" for p in found), encoding="utf-8")
        sys.exit(1)
    print("\nУсе працює.")


if __name__ == "__main__":
    main(sys.argv[1:])
