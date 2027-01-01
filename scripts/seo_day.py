#!/usr/bin/env python3
"""Once a day: today's date in the page title, the description, one visible line under the header and the sitemap — people google
«графік відключень Херсон сьогодні / 28 грудня», and Google prefers a page that says it is about today (27.12: 2.2k visits came from
Google with no effort). Changes the files only when the date changes, so it is one small commit a day."""
import datetime, re, sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
MONTHS = ["січня", "лютого", "березня", "квітня", "травня", "червня", "липня", "серпня", "вересня", "жовтня", "листопада", "грудня"]


def day_words(d):
    return f"{d.day} {MONTHS[d.month - 1]}"


def apply(html, d):
    w = day_words(d)
    html = re.sub(r"<title>[^<]*</title>", f"<title>Графік відключень світла Херсон на {w} — за адресою | Світло Херсон</title>", html, count=1)
    html = re.sub(r'(<meta name="description" content=")[^"]*(")',
                  lambda m: m.group(1) + f"Графік відключень світла в Херсоні на {w} {d.year}: ваша черга й підчерга за адресою, чи є зараз світло, "
                  "коли вимкнуть і увімкнуть, оголошення ХМВА. Оновлюється кожні 15 хвилин." + m.group(2), html, count=1)
    html = re.sub(r"<!--SEODAY-->.*?<!--/SEODAY-->", f"<!--SEODAY-->Графік відключень світла за вашою адресою — на {w}.<!--/SEODAY-->", html, count=1, flags=re.S)
    return html


def sitemap(d):
    import cherha      # here, not above: cherha → city_pages → seo_day
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            f'  <url><loc>https://svitlo-kherson.github.io/</loc><lastmod>{d.isoformat()}</lastmod><changefreq>hourly</changefreq><priority>1.0</priority></url>\n'
            f'  <url><loc>https://svitlo-kherson.github.io/misto-arkhiv.html</loc><changefreq>weekly</changefreq><priority>0.5</priority></url>\n'
            f'  <url><loc>https://svitlo-kherson.github.io/misto.html</loc><lastmod>{d.isoformat()}</lastmod><changefreq>daily</changefreq><priority>0.7</priority></url>\n'
            + "".join(f'  <url><loc>https://svitlo-kherson.github.io/{p}.html</loc>{m}<changefreq>{f}</changefreq><priority>0.8</priority></url>\n' for p, m, f in (
                ("voda", f"<lastmod>{d.isoformat()}</lastmod>", "daily"), ("transport", f"<lastmod>{d.isoformat()}</lastmod>", "daily"),
                ("robota", f"<lastmod>{d.isoformat()}</lastmod>", "daily"), ("vyplaty", "", "weekly"), ("telefony", "", "monthly"), ("oholoshennia", f"<lastmod>{d.isoformat()}</lastmod>", "daily"), ("retsepty", "", "monthly"), ("taryfy", "", "weekly"), ("teplo", "", "weekly"), ("haz", "", "weekly"), ("svitlo", "", "weekly"), ("lift", "", "monthly"), ("kalendar", f"<lastmod>{d.isoformat()}</lastmod>", "daily"))) +
            "".join(f'  <url><loc>https://svitlo-kherson.github.io/{p}</loc><lastmod>{m}</lastmod><changefreq>weekly</changefreq><priority>0.9</priority></url>\n' for p, m in cherha.urls()) +
            '</urlset>\n')


def main(d=None):
    d = d or datetime.datetime.now(ZoneInfo("Europe/Kyiv")).date()
    page = ROOT / "index.html"
    html = page.read_text(encoding="utf-8")
    new = apply(html, d)
    if new != html:
        page.write_text(new, encoding="utf-8")
        print("seo: page →", day_words(d))
    sm = ROOT / "sitemap.xml"
    s = sitemap(d)
    if not sm.exists() or sm.read_text(encoding="utf-8") != s:
        sm.write_text(s, encoding="utf-8")


if __name__ == "__main__":
    main(datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None)
