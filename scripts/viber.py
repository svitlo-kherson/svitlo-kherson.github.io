"""The Viber channel «Світло Херсон»: the same posts as the Telegram channel, as plain text (Viber Channels Post API, free).

Viber bots cost EUR 100 a month since 05.02.2024; a channel posted to through the Channels Post API costs nothing.
One-way: people read the posts and open the site for their address; nobody writes to it.

  VIBER_TOKEN   — GitHub secret: the channel's token (Viber → channel info → «Developer Tools»). Never printed.
  ON            — False until the owner has seen the texts and said yes.
Setup once (the API wants a webhook that answers 200 before the first post): .github/workflows/viber-setup.yml.
Logs print only status codes and counts — never the token, member names or ids.
"""
import html
import json
import os
import re
import time
import urllib.request

import mova
import phonefix

ON = True             # the owner saw the texts and said yes on 26.12.2026 at 14:12
API = "https://chatapi.viber.com/pa/"
SITE = "https://svitlo-kherson.github.io/"
FOOT = "\n\n🏠 Свій графік за адресою: " + SITE


def token():
    return os.environ.get("VIBER_TOKEN", "").strip()


def facebook_enabled():
    """Whether the automatic Facebook mirror is configured, even when Viber is unavailable."""
    return bool(os.environ.get("FB_PAGE_ID", "").strip() and os.environ.get("FB_PAGE_TOKEN", "").strip())


def call(method, body, tok=None, opener=None):
    """POST JSON to the Viber channel API; returns the answer (status 0 = ok)."""
    tok = tok or token()
    data = json.dumps(dict(body, auth_token=tok)).encode()
    req = urllib.request.Request(API + method, data=data, headers={"Content-Type": "application/json"})
    with (opener or urllib.request.urlopen)(req, timeout=20) as r:
        return json.load(r)


def plain(html_text):
    """Telegram HTML → Viber plain text: links as «text: url», tags dropped, entities decoded."""
    t = html_text or ""
    t = re.sub(r'<a\s+href="([^"]+)"[^>]*>(.*?)</a>',
               lambda m: m.group(2) if re.sub(r"<[^>]+>", "", m.group(2)).strip() in (m.group(1), m.group(1).rstrip("/")) else f"{m.group(2)}: {m.group(1)}",
               t, flags=re.S)
    t = re.sub(r"<tg-spoiler>.*?</tg-spoiler>", SITE + "misto.html#zagadky", t, flags=re.S)   # no spoilers in Viber: the answer is on the page
    t = re.sub(r"<br\s*/?>", "\n", t)
    t = re.sub(r"<[^>]+>", "", t)
    t = phonefix.fix(html.unescape(t))
    return mova.ob(re.sub(r"\n{3,}", "\n\n", t).strip())


_FROM = {}            # token → the super admin's id, in memory only: bot.json is public, the id must never get there


def sender(st, tok=None, opener=None):
    """The channel super admin's id (Viber wants it as «from»), asked once per run — not saved or printed anywhere."""
    tok = tok or token()
    if _FROM.get(tok):
        return _FROM[tok]
    a = call("get_account_info", {}, tok, opener)
    for m in a.get("members") or []:
        if m.get("role") == "superadmin" and m.get("id"):
            _FROM[tok] = m["id"]
            return m["id"]
    raise RuntimeError(f"no super admin in the channel (status {a.get('status')})")


def post(st, html_text, foot=True, opener=None, force=False, fb_png=None, mirror_fb=True):
    """Post to Viber and mirror independently to Facebook. Return True only when Viber accepted the post."""
    tok = token()
    text = plain(html_text)
    if foot and SITE not in text:
        text += FOOT
    text = text[:6900]
    if not tok or not (ON or force):
        if mirror_fb:
            _fb(st, text, png=fb_png)
        return False
    try:
        r = call("post", {"from": sender(st, tok, opener), "type": "text", "text": text}, tok, opener)
    except Exception as e:  # noqa: BLE001
        print("viber: post failed", type(e).__name__, str(getattr(e, "code", "")))
        _bad(st, getattr(e, "code", "") or type(e).__name__)
        if mirror_fb:
            _fb(st, text, png=fb_png)
        return False
    if r.get("status") != 0:
        print("viber: post refused, status", r.get("status"))
        _bad(st, r.get("status"))
        if r.get("status") in (2, 3, 7):          # bad token / not a super admin / no such id: forget the cached sender
            _FROM.pop(tok, None)
        if mirror_fb:
            _fb(st, text, png=fb_png)
        return False
    v = st.setdefault("vb", {})
    v.pop("bad", None), v.pop("err", None)
    v["n"] = v.get("n", 0) + 1
    v["t"] = int(time.time())
    if mirror_fb:
        _fb(st, text, png=fb_png)
    return True


def _fb(st, text, picture=None, png=None):
    """Try the Facebook copy independently of Viber (fb.py; no-op without its secrets)."""
    try:
        import fb
        return fb.mirror(st, text, picture, png=png)
    except Exception as e:  # noqa: BLE001
        print("fb: failed", type(e).__name__)
        return False


def _bad(st, why):
    """One more post in a row that Viber did not take: watchdog.py tells the owner (a key can stop working without a word)."""
    v = st.setdefault("vb", {})
    v["bad"], v["err"] = v.get("bad", 0) + 1, str(why)[:40]


def subscribers(opener=None):
    """How many people are in the Viber channel (for the owner's Sunday summary); None if unknown."""
    tok = token()
    if not tok:
        return None
    try:
        n = call("get_account_info", {}, tok, opener).get("subscribers_count")
        return int(n) if n is not None else None
    except Exception:  # noqa: BLE001
        return None


def post_picture(st, url, html_text, opener=None, thumb=None, fb_url=None):
    """A picture post with its text under it (768 characters). Viber's channel posts take ONLY a public JPEG ≤1 MB whose link
    ends in .jpeg (a PNG is accepted by the API but shows as an empty grey picture); thumb: a JPEG ≤100 KB. Facebook is tried
    independently, using fb_url when the Facebook card has a different aspect ratio."""
    tok = token()
    text = plain(html_text)
    if SITE not in text and len(text) + len(FOOT) <= 760:
        text += FOOT
    if not tok or not ON or not url.endswith(".jpeg") or len(text) > 768:
        _fb(st, text, fb_url or url)
        return False
    try:
        body = {"from": sender(st, tok, opener), "type": "picture", "media": url, "text": text}
        if thumb:
            body["thumbnail"] = thumb
        r = call("post", body, tok, opener)
    except Exception as e:  # noqa: BLE001
        print("viber: picture failed", type(e).__name__, str(getattr(e, "code", "")))
        _fb(st, text, fb_url or url)
        return False
    if r.get("status") != 0:
        print("viber: picture refused, status", r.get("status"))
        _fb(st, text, fb_url or url)
        return False
    v = st.setdefault("vb", {})
    v.pop("bad", None), v.pop("err", None)
    v["n"] = v.get("n", 0) + 1
    v["t"] = int(time.time())
    _fb(st, text, fb_url or url)                    # Facebook: its own (wide) picture when there is one
    return True


SETTLE_MIN = 6        # minutes a new ХМВА post waits before it goes to Viber (they often fix a post right away)


def _over(it, nowm):
    """The announced outage has already ended today («21:00–00:00» and past-midnight ones have not)."""
    try:
        a, b = (int(x[:2]) * 60 + int(x[3:5]) for x in (it["from"], it["to"]))
    except (KeyError, TypeError, ValueError):
        return False
    return (b if b > a else b + 1440) <= nowm


def announcements(st, news, now, opener=None, pic=None):
    """Each new ХМВА announcement of today → one short post (Viber cannot edit the morning post as Telegram does).
    The first call of a day only remembers what is already there (it went into the morning post)."""
    v = st.setdefault("vb", {})
    today = now.date().isoformat()
    if news.get("date") != today:
        return 0
    seen = v.get("ann") if v.get("ann_d") == today else None
    posts = news.get("posts") or []
    subs_of = lambda p: sorted({s for it in p.get("items") or [] for s in it.get("subs") or []})
    keys = [str(p.get("at", "")) + "|" + ",".join(subs_of(p)) for p in posts]
    if seen is None:
        v["ann_d"], v["ann"] = today, keys
        v["annid"] = {str(p.get("id")): subs_of(p) for p in posts if p.get("id")}
        return 0
    ids = v.setdefault("annid", {})
    for p, k in zip(posts, keys):                               # posts already told today are known by id (also a state from before 27.12)
        if p.get("id") and k in seen and str(p["id"]) not in ids:
            ids[str(p["id"])] = subs_of(p)
    nowm = now.hour * 60 + now.minute
    n = 0
    for p, k in zip(posts, keys):
        if k in seen:
            continue
        pid, subs = str(p.get("id") or ""), subs_of(p)
        if pid and pid in ids:
            # the same ХМВА post, edited afterwards (27.12: «1.1, 1.3» became «1.1, 1.2, 1.3»): only what changed, not the whole again
            seen.append(k)
            old = set(ids[pid])
            ids[pid] = subs
            add, gone = [x for x in subs if x not in old], [x for x in sorted(old) if x not in subs]
            lines = []
            # 29.12: a parser fix «added» 2.1 to the 12:00–15:00 outage and the channel told it at 21:01 — what is over is not news
            left = [it for it in p.get("items") or [] if not _over(it, nowm)]
            for it in left:
                a = [x for x in it.get("subs") or [] if x in add]
                if a and it.get("from"):
                    lines.append(f"• додано {'підчерги' if len(a) > 1 else 'підчергу'} {', '.join(a)} — з {it['from']} до {it.get('to', '')}")
            if gone and (left or not p.get("items")):
                lines.append(f"• {'підчерги' if len(gone) > 1 else 'підчергу'} {', '.join(gone)} прибрано з оголошення")
            if lines and 7 <= now.hour < 22 and post(st, f"✏️ ХМВА уточнила оголошення ({p.get('at', '')}):\n" + "\n".join(lines), opener=opener):
                n += 1
            continue
        try:                                                    # a fresh post settles a few minutes first: ХМВА often corrects
            age = nowm - (int(str(p.get("at"))[:2]) * 60 + int(str(p.get("at"))[3:5]))   # a post right after publishing it
        except ValueError:
            age = 99
        if 0 <= age < SETTLE_MIN:
            continue
        if pic and st.get("vb_pic") and 0 <= age < 15 and nowm < 21 * 60 + 40:
            continue                                            # another picture is on its way (about 2 minutes): this one goes right after it
        seen.append(k)
        if pid:
            ids[pid] = subs
        lines = []
        for it in p.get("items") or []:                         # time first, then each черга on its own line: easy to find yours
            if not (it.get("from") and it.get("subs")):
                continue
            byq = {}
            for x in it["subs"]:
                byq.setdefault(x.split(".")[0], []).append(x)
            lines.append(f"\n🔌 З {it['from']} до {it.get('to', '')} — без світла:")
            for q in sorted(byq, key=lambda q: int(q) if q.isdigit() else 99):
                lines.append(f"черга {q} ({'підчерги' if len(byq[q]) > 1 else 'підчерга'} {', '.join(byq[q])})")
        if p.get("cancel"):
            lines.append("\n✅ Частину відключень скасовано")
        if not lines:
            continue
        png = None
        try:                                                    # Facebook gets it as a picture: a text post there is hardly seen
            import card
            png = card.render_announce(p.get("items") or [], now.date(), p.get("at", "")) if any(i.get("from") for i in p.get("items") or []) else None
        except Exception as e:  # noqa: BLE001
            print("viber: announce card failed", type(e).__name__)
        text = f"📢 ХМВА оголосила на сьогодні (о {p.get('at', '')}):\n" + "\n".join(lines)
        # 27.12: as a picture in Viber too (big hours are seen at once). It needs about two minutes to go online. Until 1.01.2027 the text
        # went alone when the outage began in less than 20 minutes: ХМВА often writes that late, so half of the posts had no picture.
        # Now it is always the picture; with little time left it waits 4 minutes at most, then the text goes alone
        starts = [int(it["from"][:2]) * 60 + int(it["from"][3:5]) for it in p.get("items") or [] if it.get("from")]
        soon = any(0 <= (m - nowm) % 1440 < 20 for m in starts)
        if 7 <= now.hour and nowm < 21 * 60 + 50 and pic and png:       # nothing is posted after 22:00, so a late one goes as text at once
            try:
                import card
                if pic(text, card.render_announce_tall(p.get("items") or [], now.date(), p.get("at", "")), png):
                    if soon and st.get("vb_pic"):
                        st["vb_pic"]["late"] = 240
                    n += 1
                    continue
            except Exception as e:  # noqa: BLE001
                print("viber: announce picture failed", type(e).__name__)
        if 7 <= now.hour < 22 and post(st, text, opener=opener, fb_png=png):
            n += 1
    if len(ids) > 40:
        v["annid"] = dict(list(ids.items())[-40:])
    v["ann"] = seen[-40:]
    return n


HU_ON = False          # «⏰ in 30 minutes» posts: off 26.12 — Viber readers asked for fewer messages (no per-підчерга there)


def _qs(subs):
    return ", ".join(sorted({s.split(".")[0] for s in subs}, key=lambda x: int(x) if x.isdigit() else 99))


def headsup_text(t, offs, ons):
    """offs: [(subs, to)], ons: [subs] at the time t («15:00»)."""
    lines = [f"⏰ О {t} (за оголошенням ХМВА):"]
    for subs, to in offs:
        lines.append(f"🔌 вимкнуть світло — черги {_qs(subs)} (підчерги {', '.join(subs)}), орієнтовно до {to}. Зарядіть телефон і павербанк.")
    for subs in ons:
        lines.append(f"💡 мають дати світло — черги {_qs(subs)} (підчерги {', '.join(subs)}).")
    if ons:
        lines.append("\nНе дали? Повідомте сусідам — на сайті «Як у вас зараз?» або в Telegram-боті @svitlokherson_bot.")
    return "\n".join(lines)


def headsup(st, news, now, opener=None):
    """Viber has no bot to warn each person, so the channel warns everyone 30 minutes before each announced change:
    one post per moment («О 15:00: вимкнуть 2, 5 · мають дати 3, 6»). Not at night, not right after the announcement itself
    (it has just said the same), each moment once."""
    if not HU_ON or not 7 <= now.hour < 22 or news.get("date") != now.date().isoformat():
        return 0
    v = st.setdefault("vb", {})
    done = v.get("hu") if v.get("hu_d") == now.date().isoformat() else []
    ev = {}
    for p in news.get("posts") or []:
        if p.get("cancel"):
            continue
        for it in p.get("items") or []:
            if not (it.get("subs") and it.get("from") and it.get("to")):
                continue
            e = ev.setdefault(it["from"], {"off": {}, "on": [], "at": []})
            e["off"].setdefault(it["to"], []).extend(it["subs"])
            e["at"].append(p.get("at", ""))
            if it["to"] not in ("24:00", "00:00"):
                ev.setdefault(it["to"], {"off": {}, "on": [], "at": []})["on"].extend(it["subs"])
    n = 0
    mins = lambda hm: int(hm[:2]) * 60 + int(hm[3:5])
    nowm = now.hour * 60 + now.minute
    for t in sorted(ev):
        if t in done or not (mins(t) - 30 <= nowm < mins(t) - 5):
            continue
        e = ev[t]
        ann = [mins(a) for a in e["at"] if re.fullmatch(r"\d\d:\d\d", a or "")]
        if e["off"] and ann and min(mins(t) - a for a in ann) < 40 and not e["on"]:
            done.append(t)                       # the announcement came just now: it already said this
            continue
        offs = [(sorted(set(s)), to) for to, s in sorted(e["off"].items())]
        ons = [sorted(set(e["on"]))] if e["on"] else []
        done.append(t)
        if post(st, headsup_text(t, offs, ons), opener=opener):
            n += 1
    v["hu_d"], v["hu"] = now.date().isoformat(), done
    return n
