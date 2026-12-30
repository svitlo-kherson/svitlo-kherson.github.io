"""The one look of «Світло Херсон» in Telegram, Viber and Facebook (30.12.2026): the sign, the evening city, the avatars.
The sign is a light bulb with a bolt inside (a bolt alone means an accident). Never a candle: the owner's rule.
The houses are invented on purpose: no real building or place may be recognised in them.
Everything is drawn here, so there are no picture files to keep. Run: python scripts/brand.py OUT_DIR  (writes the three avatars)."""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

INK, INK2, YEL, WHITE = "#141519", "#2b3040", "#ffd23f", "#ffffff"
HOUSE, DIM = "#363c4e", "#4a5166"
BOLT = ((66, 0), (0, 92), (46, 92), (28, 168), (110, 64), (60, 64), (92, 0))
# (width, height, windows across, roof) — shares of the strip; roof 1 = a gable
HOUSES = ((.13, .62, 2, 1), (.10, .92, 2, 0), (.15, .50, 3, 0), (.11, .76, 2, 1), (.13, 1., 3, 0), (.14, .56, 3, 1), (.10, .82, 2, 0), (.14, .64, 3, 1))
S = 4                                                          # drawn four times bigger, then made smaller: smooth edges


def bolt(d, cx, cy, h, fill):
    k = h / 168
    d.polygon([(cx + (x - 55) * k, cy + (y - 84) * k) for x, y in BOLT], fill=fill)


def bulb(size, face=False, body=YEL, inside=INK, rays=True, base="#c9ccd6"):
    """The sign, size×size with a clear background. face: the bot — two eyes and a smile instead of the bolt."""
    n = size * S
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    u = n / 100
    cx, cy, r = 50 * u, 44 * u, 27 * u
    if rays:
        import math
        for a in (180, 215, 270, 325, 360):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            x1, y1, x2, y2 = cx + c * 34 * u, cy + s * 34 * u, cx + c * 41 * u, cy + s * 41 * u
            d.line((x1, y1, x2, y2), fill=body, width=round(5 * u))
            for x, y in ((x1, y1), (x2, y2)):
                d.ellipse((x - 2.5 * u, y - 2.5 * u, x + 2.5 * u, y + 2.5 * u), fill=body)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=body)
    d.polygon([(cx - 23.4 * u, cy + 13.5 * u), (cx + 23.4 * u, cy + 13.5 * u), (cx + 12 * u, cy + 33.4 * u), (cx - 12 * u, cy + 33.4 * u)], fill=body)
    for y, w in ((80, 12), (87.5, 8)):
        d.rounded_rectangle((cx - w * u, y * u, cx + w * u, (y + 5.5) * u), round(2.7 * u), fill=base)
    if face:
        for x in (-10, 10):
            d.ellipse((cx + (x - 4) * u, cy - 8 * u, cx + (x + 4) * u, cy + 3 * u), fill=inside)
        d.arc((cx - 11 * u, cy - 4 * u, cx + 11 * u, cy + 15 * u), 25, 155, fill=inside, width=round(3.6 * u))
    else:
        bolt(d, cx, cy + 2 * u, 37 * u, inside)
    return im.resize((size, size), Image.LANCZOS)


def city(w, h, house=HOUSE, lit=YEL, dim=DIM, unit=None):
    """A strip of evening houses, some windows lit. The same picture every time (no chance in it)."""
    W, H = w * S, h * S
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    unit = (unit or h * 9) * S                                # how wide the row of eight houses is before it repeats
    x, i = -.03 * unit, 0
    while x < W:
        bw, bh, cols, roof = HOUSES[i % len(HOUSES)]
        bw, bh = bw * unit, bh * H * .9
        top = H - bh
        if roof:
            d.polygon([(x, top + bw * .28), (x + bw / 2, top), (x + bw, top + bw * .28)], fill=house)
            top += bw * .28
        d.rectangle((x, top, x + bw - unit * .008, H), fill=house)
        step = bw / (cols + .5)
        s = step * .5
        y, j = top + step * .4, 0
        while y + s < H:
            for c in range(cols):
                on = (i * 7 + j * 5 + c * 3 + i * j) % 5 in (0, 2)
                xx = x + step * (c + .5)
                d.rectangle((xx, y, xx + s, y + s * 1.15), fill=lit if on else dim)
            y += step * .95
            j += 1
        x += bw
        i += 1
    return im.resize((w, h), Image.LANCZOS)


def night(w, h, a=INK, b=INK2):
    top, bot = Image.new("RGB", (w, h), a), Image.new("RGB", (w, h), b)
    return Image.composite(bot, top, Image.linear_gradient("L").resize((w, h)))


def _glow(im, cx, cy, r, power=90):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).ellipse((cx - r, cy - r, cx + r, cy + r), fill=power)
    im.paste(Image.new("RGB", im.size, YEL), (0, 0), m.filter(ImageFilter.GaussianBlur(r * .45)))


def _bubbles(size):
    n = size * S
    u = n / 100
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((38 * u, 14 * u, 94 * u, 54 * u), round(15 * u), fill=WHITE)
    d.polygon([(72 * u, 50 * u), (88 * u, 50 * u), (88 * u, 67 * u)], fill=WHITE)
    gap = Image.new("L", (n, n), 0)                            # a clear line between the two bubbles
    g = ImageDraw.Draw(gap)
    tail = [(14 * u, 74 * u), (31 * u, 74 * u), (14 * u, 92 * u)]
    g.rounded_rectangle((3 * u, 31 * u, 69 * u, 81 * u), round(19 * u), fill=255)
    im.putalpha(ImageChops.subtract(im.getchannel("A"), gap))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((6 * u, 34 * u, 66 * u, 78 * u), round(16 * u), fill=YEL)
    d.polygon(tail, fill=YEL)
    bolt(d, 36 * u, 56 * u, 31 * u, INK)
    return im.resize((size, size), Image.LANCZOS)


def avatar(kind, n=1024):
    """kind: channel | bot | chat. Telegram cuts a circle out of it, so nothing important is in the corners."""
    blue = kind == "bot"                                       # the bot is blue: it is not mixed up with the channel in the list of chats
    im = night(n, n, *(("#12305f", "#2a62ad") if blue else (INK, INK2)))
    _glow(im, n / 2, n * .42, n * .30)
    c = city(n, round(n * .25), unit=n * 1.05, **({"house": "#183a70", "dim": "#2f5594"} if blue else {}))
    im.paste(c, (0, n - c.height), c)
    s = round(n * (.70 if kind != "chat" else .64))
    sign = _bubbles(s) if kind == "chat" else bulb(s, face=kind == "bot")
    im.paste(sign, ((n - s) // 2, round(n * (.10 if kind != "chat" else .13))), sign)
    return im


# ---------- the frame of every picture: the dark strip with the sign on top, the evening city at the bottom ----------
def paste(img, x, y, part):
    img.paste(part, (round(x), round(y)), part)


def top(img, h, line="Світло Херсон", a=INK, b=INK2, right=""):
    """The strip across the top: the sign and the name in the middle (or the date on the right). Returns where it ends."""
    import card
    W = img.width
    img.paste(night(W, h, a, b), (0, 0))
    d = ImageDraw.Draw(img)
    s = round(h * .74)
    f = card._font(round(h * .36), True)
    w = s + h * .12 + d.textlength(line, font=f)
    x = W * .045 if right else (W - w) / 2
    paste(img, x, (h - s) / 2, bulb(s))
    d.text((x + s + h * .12, h / 2), line, font=f, fill=WHITE, anchor="lm")
    if right:
        d.text((W * .955, h / 2), right, font=card._font(round(h * .27)), fill="#d5d8e2", anchor="rm")
    return h


def foot(img, h, line="svitlo-kherson.github.io", a=INK2, b=INK, note="", house=HOUSE, dim=DIM):
    """The strip across the bottom: the evening city, and the address of the site under it."""
    import card
    W, H = img.size
    img.paste(night(W, h, a, b), (0, H - h))
    band = round(h * .46)
    paste(img, 0, H - h, city(W, band, house=house, dim=dim))
    d = ImageDraw.Draw(img)
    d.rectangle((0, H - h + band, W, H), fill=house)
    y = H - (h - band) / 2
    size = round((h - band) * .5)
    while size > 18 and d.textlength(note + line, font=card._font(size, True)) > W * .92:
        size -= 1
    f, g = card._font(size, True), card._font(size)
    x = (W - d.textlength(note, font=g) - d.textlength(line, font=f)) / 2
    if note:
        d.text((x, y), note, font=g, fill="#e6e8ee", anchor="lm")
    d.text((x + d.textlength(note, font=g), y), line, font=f, fill=YEL, anchor="lm")


def hello(w=1280, h=720):
    """The bot's first picture: over its greeting, and (made 640×360) in «Що вміє цей бот?», which only @BotFather can set."""
    import card
    im = night(w, h, "#12305f", "#2a62ad")
    _glow(im, w * .24, h * .40, h * .30)
    c = city(w, round(h * .20), unit=h * 1.1, house="#183a70", dim="#2f5594")
    paste(im, 0, h - c.height, c)
    s = round(h * .74)
    paste(im, w * .24 - s / 2, h * .06, bulb(s, face=True))
    d = ImageDraw.Draw(im)
    cx = w * .69
    d.text((cx, h * .17), "Світло Херсон", font=card._font(round(h * .105), True), fill=WHITE, anchor="mm")
    d.text((cx, h * .29), "Коли у вас вимикають світло?", font=card._font(round(h * .055)), fill="#dbe6fa", anchor="mm")
    d.rounded_rectangle((cx - w * .25, h * .39, cx + w * .25, h * .57), round(h * .09), fill=WHITE)
    d.text((cx, h * .48), "Перекопська 146", font=card._font(round(h * .07), True), fill=INK, anchor="mm")
    d.text((cx, h * .66), "Напишіть свою адресу", font=card._font(round(h * .062), True), fill=YEL, anchor="mm")
    return im


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    for k in ("channel", "bot", "chat"):
        avatar(k).save(out / f"avatar-{k}.png")
        print("avatar", k)
    hello().save(out / "bot-hello.png")
    hello().resize((640, 360), Image.LANCZOS).save(out / "bot-hello-640x360.png")
