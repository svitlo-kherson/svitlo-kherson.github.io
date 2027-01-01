#!/usr/bin/env python3
"""Watchdog: checks that everything keeps updating on its own, and tells the owner in Telegram if not.

  watchdog.py check        exit 1 and add lines to site_check_problems.txt if data went stale
  watchdog.py say TEXT     send TEXT to the owner(s) listed in scripts/admins.txt (needs TELEGRAM_TOKEN)
"""
import datetime, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
KYIV = ZoneInfo("Europe/Kyiv")


def problems(now):
    return data_problems(now) + channel_problems(now) + site_searches(now)


def channel_problems(now, fetch=None):
    """The announcements come from ХМВА's public channel. If the channel moves, or Telegram's page or the wording changes, news.json goes on
    being «fresh» with nothing in it — and people see «no announcements». So the page itself is looked at here."""
    try:
        import news
    except Exception as e:  # noqa: BLE001
        return [f"Не запускається scripts/news.py ({type(e).__name__})"]
    page, err = None, ""
    for i in range(3):
        try:
            page = (fetch or news.fetch)(news.URL)
            break
        except Exception as e:  # noqa: BLE001
            err = str(e)[:80]
            if not fetch:
                time.sleep(5 * (i + 1))
    if page is None:
        return [f"Не відкривається канал ХМВА {news.URL} ({err}) — нові оголошення про відключення не надходять"]
    ps = news.posts(page)
    if not ps:
        return [f"На сторінці каналу ХМВА {news.URL} не знайдено жодного допису — канал переїхав або сторінка Telegram змінилася (scripts/news.py, posts)"]
    out = []
    last = max(w for _, w, _ in ps)
    if now - last > datetime.timedelta(hours=36):
        out.append(f"Канал ХМВА мовчить з {last:%d.%m %H:%M} — можливо, вони перейшли на інший канал ({news.URL})")
    # an announcement in new words: підчерги and hours are there, but the reader took nothing out of it
    odd = [f"{news.URL.replace('/s/', '/')}/{i}" for i, w, t in ps if now - w < datetime.timedelta(hours=24) and unread(news, t)]
    if odd:
        out.append("Допис ХМВА схожий на оголошення про відключення, але бот його не розібрав: " + ", ".join(odd[:3]) + " (scripts/news.py)")
    print(f"канал ХМВА: останній допис {last:%d.%m %H:%M}, дописів на сторінці {len(ps)}")
    return out


def unread(news, text):
    """Two signs of an announcement (підчерга numbers after «підчерг…», hours), and nothing read from it."""
    if re.search(r"скасован|не відбудет|не буде відключ|не планує", text, re.I) or not re.search(r"підчерг\w*[^\n]{0,40}?[1-6]\s*[.,]\s*[1-9]", text, re.I):
        return False
    if len(re.findall(r"(?<!\d)\d{1,2}[:.]\d{2}(?!\d|\.\d)", text)) < 2:
        return False
    return not (news.OUTAGE.search(text) and news.QUEUE.search(text) and news.parse(text))


def schedule_problems():
    """Do ХМВА's announcements lie inside the hours of the table the site shows? If most do not, the table is no longer in force."""
    try:
        import gpv_update
        d = json.loads((ROOT / "data.json").read_text())
        said = gpv_update.announced(ROOT)
        ok = gpv_update.fits(d, said)
    except Exception as e:  # noqa: BLE001
        print("watchdog: schedule against the announcements skipped", type(e).__name__)
        return []
    if len(said) < 6 or ok / len(said) >= 0.5:
        return []
    return [f"Оголошення ХМВА не збігаються з годинами графіка на сайті (збіглося {ok} з {len(said)}). Схоже, діє вже інша таблиця, "
            "а нового файлу на ksoe.com.ua немає або він не прочитався. Години з оголошень люди бачать правильно"]


def tariff_problems(now):
    try:
        import tariffs
        return tariffs.problems(now.date())
    except Exception as e:  # noqa: BLE001
        return [f"Не прочитався tariffs.json ({type(e).__name__})"]


def official_problems(now):
    try:
        d = json.loads((ROOT / "official.json").read_text())
        n = (now.date() - datetime.date.fromisoformat(d["tried"])).days
    except Exception as e:  # noqa: BLE001
        return [f"Не прочитався official.json ({type(e).__name__})"]
    return [f"Офіційні сторінки про виплати й телефони не перевірялись {n} дн. (official.yml)"] if n >= 4 else []


def network_problems():
    """Facebook and Viber refuse posts silently when a key stops working: three refusals in a row are told."""
    try:
        b = json.loads((ROOT / "bot.json").read_text())
    except Exception:  # noqa: BLE001
        return []
    return [f"{name} не приймає дописи: {b[k]['bad']} поспіль (код {b[k].get('err')}). Найімовірніше, перестав діяти ключ ({key})"
            for k, name, key in (("fb", "Facebook", "FB_PAGE_TOKEN"), ("vb", "Viber", "VIBER_TOKEN")) if (b.get(k) or {}).get("bad", 0) >= 3]


def data_problems(now):
    """What the files of the repository say, without the network (also the owner's /stan)."""
    out = []
    try:
        cj = json.loads((ROOT / "checked.json").read_text())
        chk = datetime.datetime.strptime(cj["checked"], "%Y-%m-%d %H:%M").replace(tzinfo=KYIV)
        if now - chk > datetime.timedelta(minutes=100):
            if cj.get("fail") and re.search("PDF|incompletely", cj.get("err") or ""):
                out.append(f"Новий файл графіка Херсонобленерго не вдалося розібрати (останній вдалий графік — {chk:%d.%m %H:%M}; {cj.get('err')}). "
                           "Сайт показує попередній графік — треба виправити scripts/gev_parse.py")
            elif cj.get("fail"):
                out.append(f"Херсонобленерго не віддає файл графіка з {chk:%d.%m %H:%M} ({cj.get('err') or 'помилка'}). "
                           "Сайт показує останній відомий графік. Якщо файл перейменували — він знайдеться сам, коли з’явиться на ksoe.com.ua")
            else:
                out.append(f"Графік Херсонобленерго не перевірявся з {chk:%d.%m %H:%M} — оновлення зупинилось")
    except Exception as e:  # noqa: BLE001
        out.append(f"Не прочитався checked.json ({e})")
    try:
        nd = json.loads((ROOT / "news.json").read_text()).get("date")
        if now.hour >= 2 and nd != now.date().isoformat():
            out.append(f"Новини ХМВА не оновлювались (остання дата {nd})")
    except Exception as e:  # noqa: BLE001
        out.append(f"Не прочитався news.json ({e})")
    try:
        if not json.loads((ROOT / "reports.json").read_text()).get("bot"):
            out.append("Бот у Telegram не відповідає — можливо, токен змінився (секрет TELEGRAM_TOKEN)")
    except Exception:  # noqa: BLE001
        pass
    return out + schedule_problems() + network_problems() + tariff_problems(now) + official_problems(now)


def site_searches(now):
    """The site's searches that found nothing reach the bot through GoatCounter (bot.site_lessons, every 3 hours).
    Checked here: the GOATCOUNTER_TOKEN key is accepted, and the bot read them lately (bot.json → site_r)."""
    out = []
    tok = os.environ.get("GOATCOUNTER_TOKEN", "").strip()
    if tok:
        start = (now - datetime.timedelta(days=14)).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:00:00Z")
        req = urllib.request.Request("https://svitlo-kherson.goatcounter.com/api/v0/stats/hits?limit=100&start=" + start,
                                     headers={"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                hits = json.load(r).get("hits") or []
            ev = [h for h in hits if h.get("event") and str(h.get("path", "")).startswith(("miss/", "fix/"))]
            try:                           # the same 24 hours: the site's old summary events vs the new «miss/» ones — do the new ones arrive?
                s12 = (now - datetime.timedelta(hours=24)).astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:00:00Z")
                cnt, excl = {}, []
                for _ in range(10):
                    q = urllib.parse.urlencode([("start", s12), ("limit", "100")] + [("exclude_paths", str(x)) for x in excl])
                    with urllib.request.urlopen(urllib.request.Request("https://svitlo-kherson.goatcounter.com/api/v0/stats/hits?" + q, headers={
                            "Authorization": "Bearer " + tok, "Content-Type": "application/json"}), timeout=30) as r12:
                        j12 = json.load(r12)
                    for h in j12.get("hits") or []:
                        excl.append(h.get("path_id"))
                        pth = str(h.get("path", ""))
                        k = "miss/" if pth.startswith("miss/") else "fix/" if pth.startswith("fix/") else pth if pth.startswith("event-пошук") else None
                        if k:
                            cnt[k] = cnt.get(k, 0) + int(h.get("count") or 0)
                    if not j12.get("more"):
                        break
                print("пошуки сайту за добу (відвідувачі):", ", ".join(f"{k} {v}" for k, v in sorted(cnt.items())) or "нічого")
                # 30.12, 23:31: «130 не знайшли, позначок 0» was a false alarm. GoatCounter shows a sample (every number is a multiple of
                # ten), so rare «miss/…» paths may all fall out of it. Whether the site sends them is checked on the page: site_check.lessons_check
            except Exception as e12:  # noqa: BLE001
                print("пошуки сайту за 12 год: не прочитано", type(e12).__name__)
            print(f"пошуки сайту: ключ GoatCounter працює; за 14 днів «не знайшли» — {sum(1 for h in ev if h['path'].startswith('miss/'))}, "
                  f"«знайшли після цього» — {sum(1 for h in ev if h['path'].startswith('fix/'))} (на першій сторінці)")
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                out.append("Ключ GOATCOUNTER_TOKEN не підходить (" + ("неправильний або видалений ключ" if e.code == 401 else "у ключа немає права «Read statistics»")
                           + ") — бот не бачить, які вулиці люди не знайшли на сайті. Створіть новий ключ у GoatCounter → API і замініть секрет на GitHub")
            else:
                def why(err):                      # only the error text GoatCounter gives (never any data) — the log is public
                    try:
                        return str(json.loads(err.read(400).decode("utf-8", "replace")).get("error", ""))[:120]
                    except Exception:  # noqa: BLE001
                        return ""
                print("пошуки сайту: GoatCounter відповів", e.code, why(e))
                for u in ("/api/v0/stats/total", "/api/v0/stats/hits"):    # which request is refused — status codes only
                    try:
                        with urllib.request.urlopen(urllib.request.Request("https://svitlo-kherson.goatcounter.com" + u, headers={
                                "Authorization": "Bearer " + tok, "Content-Type": "application/json"}), timeout=30) as r2:
                            print("   ", u, r2.status)
                    except urllib.error.HTTPError as e2:
                        print("   ", u, e2.code, why(e2))
                    except Exception as e2:  # noqa: BLE001
                        print("   ", u, type(e2).__name__)
        except Exception as e:  # noqa: BLE001
            print("пошуки сайту: GoatCounter недоступний", str(e)[:80])     # a network hiccup is not the owner's problem
    try:
        r = json.loads((ROOT / "bot.json").read_text()).get("site_r")
    except Exception:  # noqa: BLE001
        r = None
    try:                                   # the city council's news about renamed streets (bot.city_renames, once a day)
        b = json.loads((ROOT / "bot.json").read_text())
        ok, since, err = b.get("mr_ok"), b.get("mr_bad"), b.get("mr_e")
        days = (datetime.datetime.now(KYIV).date() - datetime.date.fromisoformat(since)).days if since else 0
        print(f"новини міськради: востаннє прочитано {ok or 'ще ні'}" + (f"; не відповідає з {since} ({err})" if since else ""))
        if since and days >= 4 and "403" not in (err or ""):   # 403: the city site does not let GitHub's servers in — no use alarming every day            # a site can be down for a day or two — only days in a row are a problem
            out.append(f"Бот {days} дн. не може прочитати новини міськради про перейменування вулиць (востаннє вдалося: {ok or 'жодного разу'}; {err}) — "
                       "сайт miskrada-ks.gov.ua недоступний або змінився")
    except Exception:  # noqa: BLE001
        pass
    if r:
        try:
            t = datetime.datetime.strptime(f"{now.year}.{r['t']}", "%Y.%d.%m %H:%M").replace(tzinfo=KYIV)
            if t > now + datetime.timedelta(days=1):
                t = t.replace(year=now.year - 1)
        except Exception:  # noqa: BLE001
            t = now
        if not r.get("ok") and (r.get("n", 1) >= 2 or str(r.get("err", "")).strip().startswith(("401", "403"))):   # one network hiccup is not a problem
            out.append(f"Бот не зміг прочитати пошуки сайту з GoatCounter ({r.get('t')}: {r.get('err')})")
        elif r.get("ok") and now - t > datetime.timedelta(hours=8):
            out.append(f"Бот не читав пошуки сайту з {r.get('t')} (має щотри години)")
        elif r.get("ok"):
            print(f"пошуки сайту: бот прочитав {r.get('t')} — «не знайшли» {r.get('miss')}, «знайшли після» {r.get('fix')}")
    return out


def say(text):
    tok = os.environ.get("TELEGRAM_TOKEN", "").strip()
    if not tok:
        print("no TELEGRAM_TOKEN")
        return False
    import adminids
    ids = adminids.ids(tok)
    if not ids:
        print("say: no administrator can be read from admins.txt")
    sent = False
    for i in ids:
        data = urllib.parse.urlencode({"chat_id": i, "text": text[:4000], "disable_web_page_preview": "true"}).encode()
        for _ in range(3):
            try:
                urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data=data, timeout=30).read()
                sent = True
                break
            except Exception as e:  # noqa: BLE001
                print("say failed", e)
    return sent


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "say":
        say("\n".join(sys.argv[2:]))
    elif len(sys.argv) >= 2 and sys.argv[1] == "check":
        p = problems(datetime.datetime.now(KYIV))
        if p:
            with open(ROOT / "site_check_problems.txt", "a", encoding="utf-8") as f:
                f.write("".join(f"- {x}\n" for x in p))
            print("\n".join(p))
            sys.exit(1)
        print("watchdog: усе оновлюється")
    else:
        print(__doc__)
