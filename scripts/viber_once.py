#!/usr/bin/env python3
"""Manual one-off post in the Viber channel (Actions → «📳 Разовий пост у Viber»): a JPEG from the repo (img/vb/….jpeg; Viber takes no PNG) with text,
or text alone. Only on the owner's request. Prints only statuses."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import viber  # noqa: E402

RAW = "https://raw.githubusercontent.com/svitlo-kherson/svitlo-kherson.github.io/main/"
pic, text = os.environ.get("PIC", "").strip(), os.environ.get("TEXT", "").strip()
if not viber.token() or not text:
    sys.exit("немає VIBER_TOKEN або тексту")
st = {}
thumb = RAW + pic[:-5] + "-mini.jpeg" if pic.endswith(".jpeg") and os.path.exists(pic[:-5] + "-mini.jpeg") else None
ok = viber.post_picture(st, RAW + pic, text, thumb=thumb) if pic else viber.post(st, text)
print("viber:", "OK" if ok else "не вийшло")
sys.exit(0 if ok else 1)
