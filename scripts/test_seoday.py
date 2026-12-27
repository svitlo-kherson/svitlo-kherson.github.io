"""Today's date in the title, description, the visible line and the sitemap; only those three places change.
Run: python scripts/test_seoday.py"""
import datetime, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seo_day  # noqa: E402

bad = []
html = (Path(__file__).resolve().parent.parent / "index.html").read_text(encoding="utf-8")
d = datetime.date(2027, 1, 3)
new = seo_day.apply(html, d)
if "<title>Графік відключень світла Херсон на 3 січня" not in new:
    bad.append("title")
if "на 3 січня 2027: ваша черга" not in new:
    bad.append("description")
if "<!--SEODAY-->Графік відключень світла за вашою адресою — на 3 січня.<!--/SEODAY-->" not in new:
    bad.append("visible line")
strip = lambda s: re.sub(r"<title>.*?</title>|<meta name=\"description\"[^>]*>|<!--SEODAY-->.*?<!--/SEODAY-->", "", s, flags=re.S)
if strip(new) != strip(html):
    bad.append("something else in the page changed")
if seo_day.apply(new, d) != new:
    bad.append("not stable")
if "<lastmod>2027-01-03</lastmod>" not in seo_day.sitemap(d):
    bad.append("sitemap")
print("\n".join(bad) or "seo day: all OK")
sys.exit(1 if bad else 0)
