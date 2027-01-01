#!/usr/bin/env python3
"""The drawn covers of the city sections, img/p/*.svg: a day and a night one (-n) for each (01.01.2027, the owner: «Рисованный Херсон»).
Used on the tiles of «Місто» (index.html). Run after a change: python3 scripts/covers.py

What is drawn is what the section is about: the picture is understood before the words are read. The round icon of the tile covers the middle of the
bottom edge, so nothing important stands there. No candle (it reads as mourning), no addresses, nothing of energy, port or army."""
import pathlib
import re

OUT = pathlib.Path(__file__).resolve().parent.parent / "img" / "p"
W, H = 360, 200


def n(v):
    return f"{v:.1f}".rstrip("0").rstrip(".")


def rect(x, y, w, h, f, r=0, x2=""):
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"{f" rx={chr(34)}{n(r)}{chr(34)}" if r else ""} fill="{f}"{" " + x2 if x2 else ""}/>'


def path(d, f="none", x=""):
    return f'<path d="{d}" fill="{f}"{" " + x if x else ""}/>'


def line(d, c, w=2, x=""):
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{n(w)}" stroke-linecap="round" stroke-linejoin="round"{" " + x if x else ""}/>'


def circ(x, y, r, f, x2=""):
    return f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(r)}" fill="{f}"{" " + x2 if x2 else ""}/>'


def ell(x, y, a, b, f, x2=""):
    return f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(a)}" ry="{n(b)}" fill="{f}"{" " + x2 if x2 else ""}/>'


def at(x, y, s, z=1):
    return f'<g transform="translate({n(x)} {n(y)})' + (f" scale({z})" if z != 1 else "") + f'">{s}</g>'


def grad(i, *c, h=False):
    k = len(c) - 1
    return f'<linearGradient id="{i}" x2="{1 if h else 0}" y2="{0 if h else 1}">' + "".join(f'<stop offset="{n(j / k)}" stop-color="{v}"/>' for j, v in enumerate(c)) + "</linearGradient>"


def cloud(x, y, z=1, o=.9):
    return at(x, y, f'<g fill="#fff" opacity="{o}">' + circ(-15, 2, 9, "#fff") + circ(0, -5, 13, "#fff") + circ(16, 1, 10, "#fff") + rect(-24, 1, 50, 10, "#fff", 5) + "</g>", z)


def sky(N, h=200, sun=300):
    s = grad("sk", *(("#121a3e", "#2c3568", "#6a4f86") if N else ("#4f9fe0", "#a9d5f5", "#e6f4fd"))) + rect(0, 0, W, h, "url(#sk)")
    if N:
        s += '<g fill="#fff">' + "".join(circ((i * 97 + 23) % W, 10 + i * 41 % 70, .8 + i % 3 * .35, "#fff") for i in range(20)) + "</g>"
        return s + circ(sun, 32, 22, "#fff3cf", 'opacity=".12"') + circ(sun, 32, 13, "#fff0c2") + circ(sun - 4, 29, 2.4, "#e4d2a0") + circ(sun + 4, 36, 1.8, "#e4d2a0")
    return s + circ(sun, 32, 25, "#fff2b8", 'opacity=".45"') + circ(sun, 32, 15, "#ffd95c") + cloud(60, 32, .9) + cloud(205, 24, .65, .8)


def house(x, y, w, h, wall, side, lit, cols=4, N=0, roof="#7a8390", dark=()):
    """a panel high-rise: side wall in shade, seams, windows with a cross bar; lit: which windows shine"""
    s = path(f"M{n(x + w)} {n(y - h)}l11 5V{n(y)}h-11z", side) + rect(x, y - h, w, h, wall) + rect(x - 2, y - h - 4, w + 4, 5, roof, 1)
    rows = max(2, int((h - 16) // 21))
    cw, rh = w / cols, (h - 16) / rows
    for r in range(rows):
        if r:
            s += rect(x, y - h + 4 + r * rh, w, .9, "#000", 0, 'opacity=".13"')
        for c in range(cols):
            on = lit(r, c)
            f = "#ffdf8a" if on else ("#232a47" if N else "#a9c8dd")
            wx, wy, ww, wh = x + c * cw + cw * .2, y - h + 9 + r * rh, cw * .6, rh * .56
            s += rect(wx - 1.2, wy - 1.2, ww + 2.4, wh + 2.4, "#fff", 1, f'opacity="{.25 if N else .8}"') + rect(wx, wy, ww, wh, f) + rect(wx + ww / 2 - .5, wy, 1, wh, "#fff", 0, f'opacity="{.3 if N else .75}"')
            if not on and not N:
                s += path(f"M{n(wx)} {n(wy + wh)}V{n(wy + wh * .4)}L{n(wx + ww * .4)} {n(wy)}H{n(wx + ww * .7)}z", "#fff", 'opacity=".28"')
    return s


def man(c, c2="#2d3650", hair="#5a4030", skin="#f0c29c", arm=""):
    """a person, 62 high, feet at 0,0: round head, coat, legs; no face, the style of the whole site"""
    return (ell(0, 0, 13, 2.6, "#000", 'opacity=".18"') + line("M-4 -24V-3M4 -24V-3", c2, 6) + line("M-5 -1.5h4M3 -1.5h4", "#1c2130", 3.6) + path("M-9 -44q0 -6 6 -6h6q6 0 6 6l2 24h-22z", c)
            + path("M1 -50h2q6 0 6 6l2 24h-6z", "#000", 'opacity=".12"') + arm + rect(-2.5, -53, 5, 5, skin) + circ(0, -57, 6.6, skin) + path("M-6.800 -56q-1.200 -9 6.800 -9t6.800 9q-3 -5 -6.800 -5t-6.800 5z", hair))


def room(N, wall, floor, yf=150):
    return grad("wl", *wall) + rect(0, 0, W, yf, "url(#wl)") + grad("fl", *floor) + rect(0, yf, W, H - yf, "url(#fl)") + rect(0, yf, W, 2, "#000", 0, 'opacity=".12"')


def table(y, c=("#b5814e", "#8f5f35")):
    return grad("tb", *c) + rect(0, y, W, H - y, "url(#tb)") + rect(0, y, W, 3, "#fff", 0, 'opacity=".3"') + "".join(line(f"M{x} {y + 12 + k * 13}h{w}", "#000", 1, 'opacity=".1"') for k, (x, w) in enumerate([(20, 90), (210, 120), (90, 70)]))


def tiles(N, h, a, b, step=26):
    return rect(0, 0, W, h, a) + "".join(rect(0, y, W, 1.4, b) for y in range(step - 4, h, step)) + "".join(rect(x, 0, 1.4, h, b) for x in range(10, W, step))


def window(x, y, w, h, N, frame="#fff", inside=""):
    c = f"wn{x}"
    s = f'<clipPath id="{c}"><rect x="{x}" y="{y}" width="{w}" height="{h}"/></clipPath>' + rect(x - 7, y - 7, w + 14, h + 14, "#000", 3, 'opacity=".1"') + rect(x - 6, y - 7, w + 12, h + 13, frame, 3)
    s += f'<g clip-path="url(#{c})">' + grad("ws" + str(x), *(("#16204a", "#4b4a82") if N else ("#7dbcec", "#dff0fb"))) + rect(x, y, w, h, f"url(#ws{x})") + inside + "</g>"
    return s + rect(x + w / 2 - 2, y, 4, h, frame) + rect(x - 11, y + h + 4, w + 22, 6, frame, 2) + rect(x - 11, y + h + 9, w + 22, 2, "#000", 0, 'opacity=".15"')


def svitlo(N):
    """evening: the houses at the sides are lit, the middle one is dark; a person with a torch before it"""
    s = grad("sk", "#141b42", "#3a3b74", "#b06a86") + rect(0, 0, W, H, "url(#sk)") + '<g fill="#fff">' + "".join(circ((i * 97 + 23) % W, 8 + i * 41 % 56, .8 + i % 3 * .35, "#fff") for i in range(18)) + "</g>" + circ(322, 26, 11, "#fff0c2")
    s += "".join(rect(x, 150 - h, 30, h, "#2a2f5e") for x, h in ((0, 90), (36, 64), (96, 100), (222, 84), (262, 108), (330, 80)))
    s += house(8, 156, 84, 118, "#8d7f86", "#665b68", lambda r, c: (r * 5 + c * 3) % 4, 4, 1, "#5d5870")
    s += house(268, 156, 84, 104, "#96735f", "#6d5248", lambda r, c: (r * 3 + c * 5) % 5, 4, 1, "#5d4b50")
    s += house(122, 156, 110, 132, "#565b7a", "#40445f", lambda r, c: 0, 5, 1, "#3c405c") + rect(170, 134, 18, 22, "#1a1f38", 2)
    s += grad("gr", "#3a3e66", "#23274a") + rect(0, 156, W, 44, "url(#gr)") + rect(0, 156, W, 2, "#fff", 0, 'opacity=".12"')
    s += path("M262 156L198 144v40z", "#ffe9a0", 'opacity=".34"') + path("M262 158L214 150v22z", "#fff4c8", 'opacity=".4"')
    s += at(276, 190, man("#b8444a", "#2a3050", arm=line("M-5 -42l-7 9l-3 1", "#a33a40", 5) + rect(-20, -35, 8, 4.5, "#e8c14a", 1)), .92)
    return s + line("M52 190V112q0 -7 9 -7", "#10152c", 3) + circ(64, 110, 24, "#ffe08a", 'opacity=".22"') + path("M56 105h15l-3 7h-9z", "#ffe9a8")


def voda(N):
    """kitchen: water runs from the tap into a jug, the Dnipro with the «Rocket» in the window"""
    s = tiles(N, 152, "#33507a" if N else "#dcedf5", "#3f5f8c" if N else "#c4dde9")
    riv = rect(0, 62, W, 60, "#24406f" if N else "#3f8ccb") + "".join(circ(30 + k * 17, 60, 9, "#1f3b45" if N else "#6aa46c") for k in range(9)) + "".join(line(f"M{40 + k * 31} {76 + k % 2 * 12}h14", "#fff", 1.4, 'opacity=".5"') for k in range(4))
    boat = at(62, 76, path("M0 6h52l7 -6q-2 10 -10 11H6q-5 0 -6 -5z", "#fff") + path("M8 5q2 -6 9 -6h22q6 0 9 6z", "#dbe6f0") + rect(14, 0, 28, 3, "#ffd977" if N else "#4b86b8", 1) + line("M2 8h52", "#d43c3c", 1.5))
    s += window(30, 18, 108, 84, N, "#d3d9e6" if N else "#fff", riv + boat)
    s += table(150, ("#5a6786", "#445070") if N else ("#eef1f4", "#cfd6de"))
    s += path("M178 150h150l-10 26q-3 8 -12 8H200q-9 0 -12 -8z", "#8d9ab5" if N else "#fff") + path("M178 150h150l-2 6H180z", "#000", 'opacity=".12"') + line("M196 166q30 10 60 10", "#fff", 2, 'opacity=".5"')
    s += grad("tp", "#f4f7fa", "#8e9bab", "#dfe6ec", h=True) + path("M288 150V84q0 -32 -32 -32t-30 28v8h13v-6q0 -17 17 -17t18 20v65z", "url(#tp)") + rect(281, 142, 21, 10, "#9aa6b5", 2) + rect(301, 104, 22, 8, "#b9c3cf", 4) + circ(326, 108, 6.5, "#2f86d6") + rect(223, 84, 19, 6, "#8b97a6", 2)
    s += grad("wt", "#bfe6ff", "#4aa8ea") + path("M227 90h11l1 60h-13z", "url(#wt)", 'opacity=".92"') + line("M230 94V146", "#fff", 1.6, 'opacity=".75"')
    j = path("M-25 -46h50l-4 46q-.5 4 -5 4h-32q-4.500 0 -5 -4z", "#e9f6ff", 'opacity=".55"') + path("M-22.500 -24q11 -5 22 0t23 0l-2.200 24q-.5 3 -4 3h-32q-3.500 0 -4 -3z", "#3f9be4", 'opacity=".9"') + line("M-25 -46h50l-4 46q-.5 4 -5 4h-32q-4.500 0 -5 -4z", "#9fc4dc", 2) + line("M24 -38q16 0 14 14q-1 12 -17 12", "#9fc4dc", 4) + line("M-17 -38l2 30", "#fff", 2.6, 'opacity=".8"')
    return s + at(232, 172, j) + circ(222, 142, 2.5, "#fff", 'opacity=".9"') + circ(243, 138, 2, "#fff", 'opacity=".9"') + circ(217, 128, 1.6, "#bfe6ff")


def haz(N):
    """a white stove: blue flame, a red kettle steams, a pan beside it"""
    s = tiles(N, 200, "#4a3f63" if N else "#f6ecdb", "#5a4d76" if N else "#e6d6bd")
    s += rect(0, 20, 74, 9, "#7a5233", 2) + rect(0, 29, 74, 3, "#000", 0, 'opacity=".15"') + "".join(rect(6 + k * 22, 0, 16, 20, c, 3) + rect(6 + k * 22, 6, 16, 6, "#fff", 0, 'opacity=".55"') for k, c in enumerate(("#b8443e", "#d99a2e", "#4c8a5c")))
    s += window(284, 14, 56, 60, N, "#d3d9e6" if N else "#fff")
    s += grad("st", "#fdfefe", "#d3dae2") + rect(62, 118, 236, 90, "url(#st)", 8) + rect(62, 118, 236, 13, "#39414f", 6) + rect(62, 131, 236, 26, "#e4e9ee") + "".join(circ(x, 144, 7.5, "#39414f") + rect(x - 1, 138, 2, 7, "#fff") for x in (88, 112, 248, 272))
    s += rect(84, 166, 192, 40, "#2a3140", 6) + rect(96, 174, 168, 30, "#465066", 4) + rect(96, 161, 168, 4, "#8b95a3", 2)
    fl = "".join(path(f"M{x} 0q-6 -7 0 -16q6 9 0 16z", "#2f7ff0") + path(f"M{x} 0q-3 -4 0 -9q3 5 0 9z", "#a9dcff") for x in range(-30, 31, 10))
    for x in (120, 236):
        s += at(x, 118, line("M-42 -15h84", "#1f2530", 4) + line("M-38 -15v14M38 -15v14", "#1f2530", 3.4) + fl)
    k = grad("kt", "#e8564a", "#b32d2b") + path("M-38 0q-9 -2 -9 -12q0 -40 47 -40t47 40q0 10 -9 12z", "url(#kt)") + path("M42 -26q20 -4 26 -24l6 3q-3 28 -28 36z", "#b32d2b") + line("M-30 -46q0 -34 30 -34t30 34", "#2b303c", 6) + ell(0, -51, 21, 5, "#8f2223") + circ(0, -57, 5, "#2b303c") + path("M-34 -22q4 -20 24 -24q-16 10 -18 26z", "#fff", 'opacity=".45"')
    s += at(120, 103, k, .92) + "".join(line(f"M{x} {y}q-7 -9 0 -18t0 -18", "#fff", 4, f'opacity="{o}"') for x, y, o in ((192, 50, .85), (206, 44, .5)))
    return s + at(236, 103, path("M-36 -32h72v24q0 8 -8 8h-56q-8 0 -8 -8z", "#4f7fb5") + rect(-40, -36, 80, 6, "#8aa9c9", 3) + rect(-7, -43, 14, 7, "#39414f", 3) + line("M-38 -22h-9M38 -22h9", "#39414f", 5) + path("M-30 -26h10v20h-10z", "#fff", 'opacity=".28"'))


def teplo(N):
    """a frosty window, a warm radiator, a ginger cat on the sill, woollen socks drying"""
    s = room(N, ("#5b3f4c", "#6d4a50") if N else ("#fbe5cd", "#f6d4b2"), ("#5a3f33", "#48322a") if N else ("#c58f5f", "#a97549"), 178)
    snow = ell(60, 90, 120, 26, "#9fb2e0" if N else "#fff") + "".join(at(x, 76, path("M0 0V-24", "none", 'stroke="#6b513d" stroke-width="3"') + path("M0 -46l13 22h-26zM0 -36l16 24h-32z", "#2f5a50" if N else "#4f8a62") + path("M0 -46l6 10q-6 4 -12 0z", "#fff"), .8) for x in (118, 226)) + "".join(circ(70 + k * 29 % 190, 20 + k * 37 % 66, 1.7 + k % 2, "#fff") for k in range(20))
    s += window(92, 12, 172, 74, N, "#dfe3ee" if N else "#fff", '<g transform="translate(20 8)">' + snow + "</g>") + path("M92 86v-18q8 4 10 12t16 6zM264 86v-22q-10 4 -12 14t-18 8z", "#fff", 'opacity=".75"')
    s += path("M58 6h34q-2 60 -24 84q-6 -40 -10 -84zM302 6h-34q2 60 24 84q6 -40 10 -84z", "#a8432f" if N else "#dc6b44") + rect(48, 3, 264, 6, "#7a5233", 3)
    cat = path("M-26 0q-4 -22 14 -25q16 -2 26 6q8 7 6 19z", "#dd8b3c") + path("M14 -14q-3 -17 9 -18l3 -6l5 5h5l5 -5l2 9q3 12 -8 16t-21 -1z", "#dd8b3c") + line("M-24 -3q-16 2 -19 11", "#dd8b3c", 7) + line("M-14 -24l3 8M-4 -25l2 8M6 -22l1 7", "#b9662a", 3) + line("M27 -22q2 2 4 0M35 -22q2 2 4 0", "#4a2a1a", 1.6) + path("M31 -18h4l-2 2.600z", "#7a3a2a")
    s += at(160, 96, cat, .95)
    s += grad("rd", "#fff", "#cfd5dc", h=True) + "".join(rect(84 + k * 21.5, 106, 18, 64, "url(#rd)", 7) + rect(88 + k * 21.5, 113, 4, 50, "#fff", 2) for k in range(9)) + rect(70, 114, 218, 6, "#dfe4e9", 3) + rect(70, 156, 218, 6, "#c4cbd3", 3) + line("M288 117h20v61M288 159h10v19", "#b9c1ca", 6) + circ(296, 117, 6, "#c33a33")
    sock = path("M0 0h17v22q0 5 5 8l7 4q5 4 1 9q-3 3 -9 2l-16 -6q-5 -3 -5 -9z", "#b8443e") + rect(-1.5, -3, 20, 8, "#fff", 3) + line("M0 11h17M0 17h17", "#fff", 2, 'opacity=".8"')
    return s + at(97, 104, sock, .95) + at(232, 104, sock, .95) + "".join(line(f"M{x} 100q-4 -5 0 -10t0 -10", "#ff9a5a", 2.4, 'opacity=".7"') for x in (110, 246))


def lift(N):
    """the hall: a lift with open doors, people inside, the button and the floor number"""
    s = room(N, ("#3c4f5c", "#4a606c") if N else ("#dfeadf", "#c9dccc"), ("#4b4f5e", "#3c404e") if N else ("#b9b3a6", "#9d978a"), 176)
    s += rect(0, 104, W, 72, "#31555a" if N else "#7fb096") + rect(0, 102, W, 4, "#fff", 0, 'opacity=".5"')
    s += rect(98, 20, 164, 158, "#6b7686", 4) + grad("lf", "#fff5d8", "#e6cf9c") + rect(110, 38, 140, 140, "url(#lf)") + ell(180, 42, 46, 5, "#fff") + rect(114, 116, 132, 4, "#a98a55", 2)
    s += at(160, 176, man("#7b5a9c", "#4a4458", "#d8d3cf", arm=line("M8 -40l7 14", "#6b4c8a", 5) + rect(10, -27, 12, 13, "#c9803a", 2) + line("M12 -27q4 -7 8 0", "#8a5522", 1.6)), 1.5) + at(203, 176, man("#3f78a8", "#2d3650", "#5a4030", arm=line("M-8 -40l-3 16", "#356a96", 5)), 1.28)
    s += grad("dr", "#aab4c0", "#dfe5ea", "#9ba6b3", h=True) + rect(106, 36, 30, 142, "url(#dr)") + rect(224, 36, 30, 142, "url(#dr)") + rect(134, 36, 2, 142, "#58626f") + rect(224, 36, 2, 142, "#58626f")
    s += rect(150, 22, 60, 15, "#151a26", 3) + line("M164 32V27M161 29.500l3 -3.500l3 3.500", "#ff6a4a", 2) + f'<text x="190" y="34" font-family="Arial,sans-serif" font-weight="700" font-size="13" text-anchor="middle" fill="#ff6a4a">9</text>'
    s += rect(280, 88, 20, 36, "#8a95a3", 4) + circ(290, 99, 5.5, "#ffcf4a") + circ(290, 114, 5.5, "#eef2f5")
    s += "".join(rect(26 + (k % 2) * 26, 44 + (k // 2) * 20, 23, 17, "#5f7fa8", 2) + rect(30 + (k % 2) * 26, 49 + (k // 2) * 20, 15, 2, "#223") for k in range(4))
    return s + at(330, 180, path("M-13 0l-3 -22h32l-3 22z", "#b5623a") + "".join(path(f"M0 -20q{a} -20 {b} -40q{-a * .2} 24 {-b} 40z", "#3f8a55" if k % 2 else "#57a86c") for k, (a, b) in enumerate(((-16, -18), (16, 18), (-6, -6), (8, 7)))))


def transport(N):
    """a street: a red and white trolleybus at the stop, a yellow minibus behind"""
    s = sky(N, 150, 320) + house(4, 132, 66, 92, "#7f8299" if N else "#c9ced6", "#5f627a" if N else "#a0a8b4", lambda r, c: N and (r + c * 2) % 3, 3, N) + house(88, 132, 74, 74, "#8a6d5d" if N else "#c98f6c", "#6b5246" if N else "#a3704f", lambda r, c: N and (r * 2 + c) % 3, 4, N, "#8a5a44") + house(262, 132, 76, 104, "#8a8168" if N else "#dccb9c", "#6a6350" if N else "#b5a577", lambda r, c: N and (r + c) % 3, 4, N)
    s += "".join(at(x, 134, path("M-2 0h4V-22h-4z", "#6b513d") + circ(0, -32, 14, "#234a48" if N else "#5b9a5e") + circ(-6, -38, 7, "#2f5f58" if N else "#7ab878")) for x in (186, 240))
    s += rect(0, 132, W, 16, "#5b6090" if N else "#d5d9dd") + rect(0, 146, W, 3, "#8d93a0") + grad("ro", *(("#2c3152", "#1f2340") if N else ("#747e8b", "#5f6874"))) + rect(0, 149, W, 51, "url(#ro)") + line("M0 192H360", "#fff", 2.4, 'stroke-dasharray="20 16" opacity=".6"') + line("M0 22H360M0 28H360", "#39445c", 1.2)
    b = ell(0, 3, 116, 5, "#000", 'opacity=".22"') + line("M-6 -84L-96 -122M2 -84L-84 -116", "#2b3346", 2.4) + rect(-34, -88, 60, 7, "#8b95a3", 3)
    b += grad("tr", "#e9514a", "#b92d2c") + path("M-112 -6V-72q0 -12 12 -12H96q14 0 16 14l4 42v22z", "url(#tr)") + path("M-112 -38H114l1.500 14H-112z", "#fff") + "".join(rect(-102 + k * 32, -75, 26, 29, "#ffe2a0" if N else "#bfe0f2", 3) + path(f"M{-102 + k * 32} -52l14 -23h7l-16 29h-5z", "#fff", 'opacity=".4"') for k in range(5))
    b += path("M64 -75h30q8 0 9 8l3 25H64z", "#ffe2a0" if N else "#d3ecf8") + rect(26, -76, 30, 72, "#8f2223", 2) + rect(29, -73, 11, 56, "#cfe7f4", 1) + rect(42, -73, 11, 56, "#cfe7f4", 1) + circ(108, -18, 4.500, "#fff3b8") + rect(-113, -7, 229, 6, "#39414f", 2) + rect(63, -86, 42, 10, "#1a1f2c", 2) + f'<text x="84" y="-78" font-family="Arial,sans-serif" font-weight="700" font-size="8" text-anchor="middle" fill="#ffcf4a">ХЕРСОН</text>'
    b += "".join(circ(x, -3, 13, "#1b1e28") + circ(x, -3, 6, "#a9b2bf") + circ(x, -3, 2, "#39414f") for x in (-72, 76))
    s += at(330, 150, path("M-36 -4V-34q0 -6 6 -6H18q8 0 12 10l6 14v12z", "#e9b92e") + "".join(rect(-31 + k * 16, -35, 12, 13, "#ffe9b0" if N else "#cfe6f2", 2) for k in range(3)) + circ(-20, -3, 6.5, "#1b1e28") + circ(20, -3, 6.5, "#1b1e28"), .9)
    return s + at(150, 176, b)


def robota(N):
    """three trades: a builder, a nurse, a cook"""
    s = sky(N, 200, 330) + "".join(rect(x, 200 - h, 34, h, "#2b356a" if N else "#9cc4e2", 0, 'opacity=".8"') for x, h in ((0, 104), (40, 78), (88, 120), (150, 92), (206, 126), (250, 84), (300, 112)))
    s += rect(0, 168, W, 40, "#3b4566" if N else "#b9c9a6")

    def bust(x, coat, coat2, hair, top, skin="#eebd96", z=1):
        return at(x, 206, path("M-52 0q-2 -56 26 -64q26 -8 52 0q28 8 26 64z", coat) + path("M26 -64q28 8 26 64h-20q4 -44 -14 -66z", "#000", 'opacity=".1"') + coat2 + rect(-9, -82, 18, 18, skin) + path("M-9 -70q9 7 18 0v-4h-18z", "#000", 'opacity=".12"') + hair + ell(0, -98, 20, 23, skin) + top, z)
    vest = path("M-30 -62L-20 0h-24q-4 -40 14 -62zM30 -62L20 0h24q4 -40 -14 -62z", "#f08a24") + rect(-43, -30, 21, 7, "#f5f0c8") + rect(22, -30, 21, 7, "#f5f0c8")
    helmet = path("M-25 -106q0 -28 25 -28t25 28z", "#f5c02c") + rect(-29, -109, 58, 7, "#dca51a", 3) + rect(-4, -135, 8, 27, "#fbd860", 3)
    nurse_h = path("M-25 -72q-4 -52 25 -54q29 2 25 54q-8 6 -14 0v-30h-22v30q-6 6 -14 0z", "#6a3f2c")
    nurse_t = path("M-20 -104q2 -18 20 -18t20 18q-10 -10 -20 -9t-20 9z", "#6a3f2c") + path("M-19 -116q-2 -17 19 -17t19 17q-19 -8 -38 0z", "#fff") + rect(-18, -120, 36, 4, "#8fd0c8", 1)
    steth = line("M-14 -66q-4 24 8 32M14 -66q4 20 -2 28", "#39414f", 3) + circ(-4, -32, 5, "#8b95a3") + path("M-10 -68L0 -52L10 -68z", "#8fd0c8")
    cook = path("M-20 -112v-10q-14 -2 -12 -14q3 -12 16 -9q5 -11 16 -11t16 11q13 -3 16 9q2 12 -12 14v10z", "#fff") + rect(-20, -115, 40, 9, "#e3e8ec", 2) + line("M-8 -128v11M0 -131v14M8 -128v11", "#d3dae0", 1.6)
    btn = "".join(circ(x, y, 2.4, "#39414f") for x in (-9, 9) for y in (-46, -30)) + path("M-16 -69q16 14 32 0l-4 12q-12 8 -24 0z", "#d6403a")
    s += bust(66, "#4d79a8", vest, "", helmet, z=.98) + bust(294, "#fff", btn, path("M-20 -106v12q2 4 3 0l2 -12zM20 -106v12q-2 4 -3 0l-2 -12z", "#4a3226"), cook, "#e9b48a", .98)
    return s + bust(180, "#f6fafb", steth, nurse_h, nurse_t, z=1.08)


def vyplaty(N):
    """a wallet with hryvnias, a passport and a form on the table"""
    s = room(N, ("#2f5660", "#3a6a72") if N else ("#d8f0ee", "#bfe3e0"), ("#000", "#000"), 200) + table(118, ("#7d5a3c", "#5e412a") if N else ("#cf9d68", "#ad7b48"))

    def note(c, d, v):
        return rect(-62, -28, 124, 56, c, 3) + rect(-58, -24, 116, 48, "none", 2, f'stroke="{d}" stroke-width="1.6"') + ell(0, 0, 19, 20, d, 'opacity=".45"') + circ(0, -5, 7, "#fff", 'opacity=".75"') + path("M-12 15q12 -16 24 0z", "#fff", 'opacity=".75"') + f'<g font-family="Arial,sans-serif" font-weight="700" fill="{d}"><text x="-52" y="-8" font-size="17">{v}</text><text x="53" y="20" font-size="17" text-anchor="end">{v}</text></g>' + line("M28 -14h22M28 -8h16", d, 2)
    for c, d, v, x, y, a in (("#c9b6e2", "#6b4a9e", "1000", 96, 66, -17), ("#b9dcae", "#3f7d45", "500", 122, 56, -5), ("#f0c0a2", "#b3562a", "100", 150, 62, 9)):
        s += f'<g transform="translate({x} {y}) rotate({a})">' + note(c, d, v) + "</g>"
    s += ell(122, 172, 92, 8, "#000", 'opacity=".22"') + grad("wa", "#9a5a34", "#6d3a1f") + rect(38, 80, 168, 90, "url(#wa)", 12) + rect(44, 86, 156, 78, "none", 8, 'stroke="#e0b08a" stroke-width="1.8" stroke-dasharray="5 4" opacity=".8"') + rect(160, 108, 54, 34, "#5a2f19", 10) + circ(174, 125, 7, "#f0c445") + circ(174, 125, 3, "#c9931a")
    s += '<g transform="translate(282 84) rotate(7)">' + rect(-42, -62, 84, 118, "#000", 4, 'opacity=".15"') + rect(-44, -65, 84, 118, "#fff", 4) + rect(-34, -54, 46, 7, "#2d8a8f", 2) + "".join(rect(-34, -38 + k * 13, w, 4, "#b9c6cf", 2) for k, w in enumerate((64, 58, 64, 40))) + "".join(rect(-34, 18 + k * 14, 10, 10, "none", 2, 'stroke="#2d8a8f" stroke-width="2"') + line(f"M-32 {23 + k * 14}l3 3l6 -7", "#27a06e", 2.6) + rect(-18, 21 + k * 14, 42, 4, "#b9c6cf", 2) for k in range(2)) + "</g>"
    return s + '<g transform="translate(262 158) rotate(-9)">' + rect(-37, -21, 78, 50, "#000", 5, 'opacity=".2"') + rect(-40, -24, 78, 50, "#2f6fb5", 5) + rect(-40, 1, 78, 25, "#f2cb3a", 0) + rect(-40, 20, 78, 6, "#f2cb3a", 5) + rect(-30, -15, 22, 28, "#fff", 2) + circ(-19, -5, 5, "#9aa8b5") + path("M-28 10q9 -12 18 0z", "#9aa8b5") + rect(0, -14, 30, 4, "#fff", 2) + rect(0, -6, 22, 4, "#fff", 2) + "</g>"


def taryfy(N):
    """a light meter, a water meter and a bill"""
    s = room(N, ("#6a4d3e", "#7d5c48") if N else ("#fdeed6", "#f5d9b4"), ("#000", "#000"), 200) + "".join(rect(x, 0, 2, 200, "#000", 0, 'opacity=".04"') for x in range(20, W, 34))
    s += line("M78 0V18M78 152V200", "#e6ebf0" if not N else "#a9b2c4", 7) + grad("mt", "#fff", "#d8dfe7") + rect(23, 21, 116, 140, "#000", 12, 'opacity=".16"') + rect(20, 16, 116, 140, "url(#mt)", 12) + rect(32, 30, 92, 62, "#39414f", 8)
    s += "".join(rect(38 + k * 16.4, 42, 14, 22, "#12161f" if k < 4 else "#c33a33", 2) + f'<text x="{n(45 + k * 16.4)}" y="59" font-family="Arial,sans-serif" font-weight="700" font-size="16" text-anchor="middle" fill="#fff">{d}</text>' for k, d in enumerate("04327")) + rect(40, 74, 76, 9, "#c9d2dc", 2) + rect(70, 74, 12, 9, "#c33a33")
    s += path("M84 100l-16 24h12l-5 20l19 -26h-12z", "#f2b51f", 'stroke="#c98a10" stroke-width="1.5" stroke-linejoin="round"')
    s += line("M160 128H206M286 128H360", "#4d86b8", 15) + line("M160 124H206M286 124H360", "#fff", 2.4, 'opacity=".5"') + rect(196, 114, 14, 28, "#c99a3a", 3) + rect(282, 114, 14, 28, "#c99a3a", 3) + circ(246, 126, 45, "#000", 'opacity=".14"') + circ(246, 122, 45, "#3f7fb5") + circ(246, 122, 36, "#fff")
    s += "".join(rect(222 + k * 12, 100, 10.6, 17, "#12161f" if k < 3 else "#c33a33", 1.5) + f'<text x="{n(227.3 + k * 12)}" y="113" font-family="Arial,sans-serif" font-weight="700" font-size="12" text-anchor="middle" fill="#fff">{d}</text>' for k, d in enumerate("0186")) + path("M246 124q9 10 9 17a9 9 0 0 1 -18 0q0 -7 9 -17z", "#3f9be4")
    return s + '<g transform="translate(318 52) rotate(8)">' + path("M-32 -44h64v82l-8 -6l-8 6l-8 -6l-8 6l-8 -6l-8 6l-8 -6l-8 6z", "#000", 'opacity=".14"') + path("M-34 -47h64v82l-8 -6l-8 6l-8 -6l-8 6l-8 -6l-8 6l-8 -6l-8 6z", "#fff") + rect(-26, -38, 34, 6, "#96491a", 2) + "".join(rect(-26, -24 + k * 11, 26, 4, "#c3ccd4", 2) + rect(8, -24 + k * 11, 14, 4, "#8b95a3", 2) for k in range(3)) + rect(-26, 10, 48, 1.5, "#8b95a3") + f'<text x="22" y="26" font-family="Arial,sans-serif" font-weight="700" font-size="15" text-anchor="end" fill="#96491a">₴</text>' + "</g>"


def palne(N):
    """a petrol station: a pump with a hose, a car under the roof"""
    s = sky(N, 150, 42) + "".join(at(x, 140, path("M0 0V-14", "none", 'stroke="#6b513d" stroke-width="3"') + path("M0 -58q9 22 5 46h-10q-4 -24 5 -46z", "#234a48" if N else "#4f8a5a")) for x in (18, 44, 330, 350))
    s += rect(0, 138, W, 62, "#3a4160" if N else "#aab2bb") + rect(0, 138, W, 2, "#fff", 0, 'opacity=".4"')
    s += rect(92, 52, 9, 96, "#8b95a3") + rect(300, 52, 9, 96, "#8b95a3") + path("M62 24h280v30H62z", "#2c6fae") + rect(62, 46, 280, 8, "#f2cb3a") + rect(62, 54, 280, 3, "#000", 0, 'opacity=".2"')
    if N:
        s += path("M110 57h180l26 96H80z", "#fff1b8", 'opacity=".2"')
    s += rect(104, 148, 200, 6, "#dfe4e9", 2)
    s += grad("pm", "#f5f8fa", "#c9d2db") + rect(118, 66, 58, 84, "url(#pm)", 6) + rect(118, 66, 58, 14, "#d6403a", 6) + rect(126, 86, 42, 24, "#16202c", 3) + f'<text x="147" y="103" font-family="Arial,sans-serif" font-weight="700" font-size="14" text-anchor="middle" fill="#7df0a0">А-95</text>' + "".join(rect(128 + k * 14, 118, 10, 16, c, 2) for k, c in enumerate(("#27a06e", "#2d8fe0", "#39414f")))
    s += line("M176 92q20 2 18 30t14 22", "#22283a", 4.5) + path("M200 138l16 -6l5 9l-14 7z", "#27a06e")
    car = ell(0, 2, 66, 5, "#000", 'opacity=".25"') + grad("cr", "#3f9a86", "#256d5f") + path("M-62 -6q-3 -18 8 -21l18 -4q12 -20 24 -21h22q13 0 25 21l20 5q9 3 7 20z", "url(#cr)") + path("M-29 -31q9 -15 18 -16h9v16zM4 -47h7q9 0 18 16H4z", "#ffe2a0" if N else "#d3ecf8") + line("M1 -30V-8", "#1d584d", 1.4) + rect(6, -26, 8, 2.4, "#1d584d", 1) + path("M-62 -18h7v6h-8z", "#fff3b8") + rect(56, -20, 7, 7, "#d6403a", 2)
    return s + at(262, 172, car + "".join(circ(x, -4, 12, "#1b1e28") + circ(x, -4, 5.5, "#b9c1ca") for x in (-36, 38)), 1.12)


def oholoshennia(N):
    """a board in the yard: notes with tear-off strips"""
    s = sky(N, 200, 326) + house(0, 160, 70, 112, "#7f8299" if N else "#cdd3da", "#5f627a" if N else "#a5adb8", lambda r, c: N and (r + c * 2) % 3, 3, N) + house(290, 160, 72, 96, "#8a6d5d" if N else "#d29a76", "#6b5246" if N else "#a3704f", lambda r, c: N and (r * 2 + c) % 3, 3, N, "#8a5a44")
    s += rect(0, 158, W, 42, "#33405a" if N else "#9cc07a") + ell(180, 190, 130, 8, "#000", 'opacity=".12"')
    s += rect(84, 40, 9, 152, "#6d4526") + rect(267, 40, 9, 152, "#6d4526") + path("M68 34L180 8L292 34v9H68z", "#8f3d31") + path("M68 34L180 8L292 34v3L180 12L68 37z", "#fff", 'opacity=".25"') + rect(78, 42, 204, 112, "#8a5a34", 4) + rect(85, 49, 190, 98, "#d9a566") + "".join(circ(92 + i * 53 % 180, 54 + i * 31 % 90, 1.3, "#b07f45") for i in range(30))

    def note(x, y, a, c, h, w, pin, tear=0):
        r = f'<g transform="translate({x} {y}) rotate({a})">' + rect(1.5, 2, w, h, "#000", 1, 'opacity=".18"') + rect(0, 0, w, h, c, 1) + rect(6, 9, w * .62, 5, pin, 2) + "".join(rect(6, 19 + k * 8, w - 12 - k * 7 % 12, 3, "#8b95a3", 1) for k in range(int((h - 24 - tear * 14) // 8)))
        if tear:
            r += rect(0, h - 16, w, 1, "#8b95a3") + "".join(rect(4 + k * w / 5, h - 16, 1, 16, "#8b95a3") for k in range(1, 5)) + rect(2 * w / 5 + 4, h - 15, w / 5, 17, "#d9a566")
        return r + circ(w / 2, 4, 3.4, pin) + "</g>"
    return s + note(94, 56, -4, "#fff", 76, 52, "#d6403a", 1) + note(154, 54, 3, "#fff3a8", 46, 50, "#2d8fe0") + note(212, 58, -2, "#fff", 80, 54, "#27a06e", 1) + note(152, 106, -3, "#ffd2dd", 34, 48, "#ad3a71") + at(40, 190, man("#4d79a8", arm=line("M7 -42l14 -14", "#416a96", 5)), 1.15) + at(322, 192, man("#a34a6c", "#4a4458", "#d8d3cf", arm=line("M-7 -40l-8 14", "#8f3d5c", 5)), 1.1)


def retsepty(N):
    """borscht with sour cream, pampushky and garlic on an embroidered cloth"""
    s = table(0, ("#6d4a30", "#523622") if N else ("#c8925c", "#a87242")) + "".join(rect(x, 0, 2, 200, "#000", 0, 'opacity=".09"') for x in (70, 148, 226, 300))
    s += path("M40 200L66 26H294L320 200z", "#d9dce8" if N else "#fff") + "".join(path(f"M{n(a)} {n(y)}l5 -6l5 6l-5 6z", c) for y, a0, st in ((40, 72, 14.6), (188, 50, 17.8)) for k in range(15) for a, c in [(a0 + k * st, "#c0332f" if k % 2 else "#23283a")]) + line("M67 52H293M49 176H311", "#c0332f", 1.6)
    s += ell(186, 122, 96, 52, "#000", 'opacity=".2"') + ell(184, 112, 96, 54, "#f7f9fb") + ell(184, 112, 96, 54, "none", 'stroke="#3f74ac" stroke-width="3.5" stroke-dasharray="9 6"') + ell(184, 110, 74, 40, "#d9e0e7") + grad("bo", "#c22a2e", "#8f151f") + ell(184, 111, 71, 37, "url(#bo)")
    s += "".join(ell(x, y, 4.5, 2.6, c) for x, y, c in ((132, 104, "#e0762f"), (148, 128, "#e9b34a"), (226, 126, "#e0762f"), (238, 104, "#e9b34a"), (166, 136, "#e0762f"), (206, 138, "#d9473f"), (140, 118, "#d9473f"), (222, 92, "#e0762f"), (160, 88, "#e9b34a"))) + path("M152 104q2 -18 26 -19q32 -1 38 15q4 15 -18 19q-46 6 -46 -15z", "#fff") + path("M162 104q12 -12 26 -7t20 2", "none", 'stroke="#e3e6ec" stroke-width="3.5" stroke-linecap="round"')
    s += "".join(line(d, c, 2.6) for d, c in (("M176 92q8 -10 18 -12M186 86l-1 -8M190 83l8 1", "#3f8a45"), ("M214 116q12 -2 18 -8M222 114l6 5", "#4f9f52"), ("M146 116q-8 -6 -8 -14", "#3f8a45")))
    bun = ell(2, 6, 25, 15, "#000", 'opacity=".18"') + ell(0, 0, 25, 17, "#d98f3c") + ell(-3, -4, 20, 11, "#eeb35f") + line("M-12 -7q7 -5 14 -4", "#fff", 2.4, 'opacity=".6"') + "".join(circ(x, y, 1.6, "#4f9f52") for x, y in ((-9, 2), (2, -7), (11, -1), (4, 5)))
    s += at(54, 74, bun) + at(38, 108, bun, 1.05) + at(70, 112, bun)
    g = path("M0 -24q3 10 12 15q10 7 8 18q-3 12 -20 12t-20 -12q-2 -11 8 -18q9 -5 12 -15z", "#f6f0ea") + line("M0 -22V20M-3 -12q-10 12 -6 30M3 -12q10 12 6 30", "#c9b2c4", 1.6)
    s += at(318, 66, g, 1.05) + at(338, 100, g, .8)
    return s + "".join(line(f"M{x} 62q-7 -9 0 -18t0 -18", "#fff", 4, f'opacity="{o}"') for x, o in ((164, .5), (184, .75), (204, .5)))


def kalendar(N):
    """a wall calendar and seedlings on the window sill, a watering can"""
    gard = rect(0, 70, W, 80, "#27474a" if N else "#8fc06f") + "".join(circ(20 + k * 42, 74, 17, "#1f3b45" if N else "#5f9f60") for k in range(10)) + "".join(line(f"M0 {96 + k * 14}H360", "#2f3b3f" if N else "#8a5f3c", 5) for k in range(3))
    s = room(N, ("#4a4f72", "#5a5f84") if N else ("#fdf3e0", "#f8e5c6"), ("#000", "#000"), 200) + window(122, 14, 218, 104, N, "#dfe3ee" if N else "#fff", '<g transform="translate(0 0)">' + gard + "</g>" + ("" if N else circ(300, 40, 15, "#ffd95c")))
    s += grad("sl", *(("#8f97b5", "#6f7796") if N else ("#fff", "#dfe3e8"))) + rect(0, 148, W, 52, "url(#sl)") + rect(0, 148, W, 3, "#000", 0, 'opacity=".1"')
    s += rect(22, 31, 82, 106, "#000", 7, 'opacity=".18"') + rect(18, 26, 82, 106, "#fff", 7) + path("M18 33q0 -7 7 -7h68q7 0 7 7v20H18z", "#b8443e") + "".join(circ(x, 27, 4.5, "#39414f") + rect(x - 1.5, 17, 3, 12, "#8b95a3", 1.5) for x in (38, 80)) + "".join(rect(28 + k % 4 * 17, 57 + k // 4 * 17, 12, 11, "#f0c445" if k == 6 else "#e4e9ee" if k % 4 < 3 else "#f2cfc9", 2.5) for k in range(14)) + path("M100 110v15q0 7 -7 7h-15z", "#dfe3e8")

    def pot(x, z, k):
        leaf = lambda a, b: path(f"M0 {b}q{a * .2} {-abs(a) * .8} {a} {-abs(a) * .5}q{-a * .3} {abs(a) * .8} {-a} {abs(a) * .5}z", "#4f9f52") + path(f"M0 {b}q{a * .2} {-abs(a) * .8} {a} {-abs(a) * .5}z", "#79c26f")
        return at(x, 178, ell(0, 1, 22, 4, "#000", 'opacity=".18"') + line(f"M0 -30q{k} -16 0 -40", "#3f8a45", 3) + leaf(22, -44) + leaf(-22, -48) + leaf(15, -62) + leaf(-15, -66) + path("M-20 -30h40l-5 30h-30z", "#c0653a") + rect(-23, -34, 46, 9, "#d97a4a", 2) + path("M8 -25h10l-4 25h-7z", "#000", 'opacity=".12"'), z)
    s += pot(140, 1, 3) + pot(226, 1, -3)
    can = ell(4, 2, 40, 5, "#000", 'opacity=".18"') + path("M-24 0l-4 -40h48l-4 40z", "#3f8fc9") + path("M8 -40h12l-4 40h-10z", "#000", 'opacity=".12"') + line("M-24 -12L-50 -44", "#3f8fc9", 8) + path("M-60 -44l16 -12l5 7l-16 12z", "#2f78ad") + line("M20 -34q26 2 20 20q-4 10 -22 8M-20 -40q2 -18 20 -18t16 18", "#2f78ad", 5)
    return s + at(304, 180, can)


def telefony(N):
    """a red dial telephone and a notebook with numbers"""
    s = room(N, ("#2f4a44", "#3c5d54") if N else ("#dff1e4", "#c2e2cd"), ("#000", "#000"), 200) + "".join(path(f"M{x} {y}l5 7l-5 7l-5 -7z", "#fff", 'opacity=".18"') for y in range(6, 110, 34) for x in range(18 + y % 3 * 9, W, 44)) + table(126, ("#7d5a3c", "#5e412a") if N else ("#cf9d68", "#ad7b48"))
    s += ell(132, 178, 100, 9, "#000", 'opacity=".22"') + grad("ph", "#e4544a", "#a82a2a")
    s += path("M52 176q-8 0 -7 -9l12 -66q3 -17 20 -17h108q17 0 20 17l12 66q1 9 -7 9z", "url(#ph)") + path("M66 104q4 -12 14 -12h100q-90 4 -104 66z", "#fff", 'opacity=".18"')
    s += path("M78 86v-14h22v14zM162 86v-14h22v14z", "#8f2223") + path("M28 66q-4 -44 58 -46h90q62 2 58 46q0 8 -8 8h-34q-8 0 -8 -8q0 -14 -16 -15h-74q-16 1 -16 15q0 8 -8 8h-34q-8 0 -8 -8z", "url(#ph)") + line("M46 42q12 -14 40 -14h80", "#fff", 4, 'opacity=".45"')
    s += circ(131, 130, 39, "#fff") + circ(131, 130, 36, "#eef1f3") + "".join(circ(131 + 26 * c, 130 + 26 * d, 5.800, "#39414f") for c, d in [(0.0, -1.0), (.588, -.809), (.951, -.309), (.951, .309), (.588, .809), (0.0, 1.0), (-.588, .809), (-.951, .309), (-.951, -.309), (-.588, -.809)]) + circ(131, 130, 13, "#c9403c") + circ(131, 130, 5, "#fff")
    s += line("M218 160q26 12 30 -4t22 -2t20 10", "#8f2223", 4)
    return s + '<g transform="translate(292 78) rotate(6)">' + rect(-41, -52, 88, 118, "#000", 5, 'opacity=".18"') + rect(-44, -56, 88, 118, "#2d6fb0", 5) + rect(-36, -52, 78, 110, "#fff", 3) + "".join(circ(-40, -42 + k * 15, 3, "#dfe4e9") for k in range(7)) + "".join(f'<text x="-4" y="{-27 + k * 26}" font-family="Arial,sans-serif" font-weight="700" font-size="21" fill="{c}">{t}</text>' + circ(-19, -34 + k * 26, 8.5, c) + path(f"M{-22.5} {-34 + k * 26}h7M-19 {-37.5 + k * 26}v7", "none", 'stroke="#fff" stroke-width="2.4" stroke-linecap="round"') for k, (t, c) in enumerate((("101", "#d9702e"), ("102", "#2d6fb0"), ("103", "#c9403c"), ("104", "#7b4b8a")))) + "</g>"


def misto(N):
    """old Kherson: a theatre with columns, a carriage and a lamp"""
    s = (sky(N, 160, 322) if N else grad("sk", "#8fbfe0", "#dfe6e0", "#fbe9c9") + rect(0, 0, W, 160, "url(#sk)") + circ(322, 32, 15, "#ffe08a") + cloud(54, 30, .9, .85) + cloud(282, 50, .6, .8))
    w1, w2, w3 = ("#7c6a7c", "#62536a", "#8f7c86") if N else ("#ecd0a0", "#cfae7c", "#fff6e4")
    lit = "#ffdf8a" if N else "#7f9db3"
    for x, c, d in ((-14, "#6d5f78", "#55496a") if N else (-14, "#d99a84", "#b57662"), (286, "#5f6a84", "#4a5470") if N else (286, "#a9c4b4", "#84a392")):
        s += rect(x, 72, 88, 84, c) + rect(x - 3, 66, 94, 8, d) + "".join(path(f"M{x + 10 + k * 26} {y + 24}v-17q0 -7 7.500 -7t7.500 7v17z", lit, f'stroke="{w3}" stroke-width="2"') for k in range(3) for y in (82, 118))
    s += rect(84, 62, 192, 96, w1) + path("M76 62L180 18L284 62z", w1) + path("M96 58L180 24L264 58z", w2) + rect(74, 58, 212, 8, w3) + circ(180, 44, 9, w3) + path("M176 40v8M180 38v10M184 40v8M174 44q0 7 6 7t6 -7", "none", f'stroke="{w2}" stroke-width="1.6" stroke-linecap="round"')
    s += "".join(path(f"M{x} 148v-46q0 -14 12 -14t12 14v46z", lit) + line(f"M{x + 12} 90V148M{x} 118h24", w3, 1.6) for x in (106, 140, 196, 230)) + path("M168 156v-56q0 -14 12 -14t12 14v56z", "#6d4526") + "".join(rect(x, 68, 9, 84, w3) + rect(x + 6, 68, 3, 84, "#000", 0, 'opacity=".12"') + rect(x - 2, 66, 13, 5, w3) + rect(x - 2, 150, 13, 6, w3) for x in (91, 126, 161, 190, 225, 260)) + rect(80, 154, 200, 5, w3) + rect(74, 158, 212, 5, w2)
    s += grad("pv", *(("#4a4f78", "#363a60") if N else ("#d9c9a8", "#c2ae88"))) + rect(0, 162, W, 38, "url(#pv)") + "".join(line(f"M{x} {170 + x % 3 * 9}h16", "#000", 1.2, 'opacity=".12"') for x in range(6, W, 34))
    c = "#1f2434"
    car = line("M-30 -8L-10 -18H10M10 -18h40", c, 2.6) + path("M-34 -40q-6 -14 6 -22q16 -10 26 2l-6 22z", c) + path("M-32 -36h42q2 14 -8 18h-24q-10 -4 -10 -18z", "#8f2223") + "".join(circ(x, -r, r, "none", f'stroke="{c}" stroke-width="2.6"') + "".join(line(f"M{x} {-r}l{n(a * r)} {n(b * r)}", c, 1.1) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1), (.7, .7), (-.7, -.7), (.7, -.7), (-.7, .7))) for x, r in ((-22, 14), (12, 10)))
    horse = path("M46 -32q16 -6 34 0l9 -16q1 -9 8 -11l3 -5l2 6l10 9q0 5 -5 5l-7 -1l-8 22q-1 8 -6 10l1 13h-4l-3 -12h-20l-3 12h-4l1 -14q-10 -6 -8 -18z", "#7a4a2c") + line("M46 -30q-8 4 -7 16", "#3f2617", 4) + line("M90 -50l-7 16", "#3f2617", 4)
    coach = path("M8 -38q0 -9 6 -9t6 9l2 16h-14z", "#3a4a6a") + circ(14, -51, 5, "#eebd96") + rect(7, -58, 14, 4, c, 1) + rect(10, -64, 8, 7, c) + line("M18 -40l60 4", c, 1)
    s += at(218, 192, ell(30, 0, 74, 4, "#000", 'opacity=".2"') + car + coach + horse, .98)
    return s + line("M48 192V112M40 192h16M42 120h12", c, 3) + path("M41 110h14l-2 -15h-10zM43 94h10l-5 -6z", "#ffe08a" if N else "#f4f0dc", f'stroke="{c}" stroke-width="1.6"') + (circ(48, 102, 26, "#ffe08a", 'opacity=".2"') if N else "") + at(96, 192, man("#6b5a8a", "#4a4458", "#d8d3cf"), .8) + at(116, 192, man("#8a5a3c", "#3a3430"), .84)


def porady(N):
    """a dark kitchen: a torch shines on a thermos, a phone charges from a power bank"""
    s = grad("dk", "#1b2145", "#2c2f5c") + rect(0, 0, W, H, "url(#dk)") + window(228, 14, 100, 72, 1, "#59608a", "".join(rect(x, 90 - h, 20, h, "#131938") for x, h in ((228, 30), (252, 46), (278, 34), (304, 52))) + circ(304, 30, 8, "#fff0c2"))
    s += table(132, ("#6d5140", "#4a3529")) + path("M84 120L236 52V176L84 144z", "#ffe9a0", 'opacity=".26"') + path("M84 124L190 84v86L84 140z", "#fff4c8", 'opacity=".25"')
    s += ell(56, 150, 44, 5, "#000", 'opacity=".3"') + grad("to", "#f2b632", "#c27c12") + rect(14, 120, 52, 24, "url(#to)", 5) + path("M64 120l20 -8v40l-20 -8z", "#d9941c") + ell(84, 132, 5, 20, "#fffbe0") + rect(32, 115, 14, 6, "#39414f", 2) + line("M22 126h30", "#fff", 2.4, 'opacity=".5"')
    s += ell(182, 166, 26, 5, "#000", 'opacity=".3"') + grad("th", "#d5554a", "#8f2526", h=True) + rect(160, 76, 42, 90, "url(#th)", 8) + rect(160, 92, 42, 5, "#dfe4e9") + rect(160, 148, 42, 5, "#dfe4e9") + grad("tc", "#eef2f5", "#9aa6b3", h=True) + rect(164, 54, 34, 24, "url(#tc)", 5) + rect(167, 100, 6, 44, "#fff", 3, 'opacity=".4"')
    s += ell(286, 170, 60, 6, "#000", 'opacity=".3"') + rect(228, 136, 58, 32, "#e9edf1", 7) + "".join(circ(238 + k * 9, 146, 2.800, "#27a06e") for k in range(4)) + rect(236, 156, 24, 4, "#b9c3cd", 2) + line("M286 152q12 0 12 -10t10 -8", "#dfe4e9", 3.4)
    return s + '<g transform="translate(324 128) rotate(8)">' + rect(-20, -40, 40, 78, "#0e1224", 7) + rect(-16, -34, 32, 64, "#2d6fb0", 3) + path("M3 -22l-11 18h8l-3 15l12 -19h-8z", "#ffdf5a") + rect(-10, 20, 20, 4, "#fff", 2, 'opacity=".8"') + "</g>"


KEYS = "svitlo voda haz teplo lift transport robota vyplaty taryfy palne oholoshennia retsepty kalendar telefony misto porady".split()


def draw(key, night):
    s = globals()[key](night)
    s = re.sub(r"(\d\.\d*?[1-9])0+(?=\D|$)", r"\1", s)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">{s}</svg>\n'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for k in KEYS:
        for night in (0, 1):
            (OUT / (k + "-n" * night + ".svg")).write_text(draw(k, night), encoding="utf-8")


if __name__ == "__main__":
    main()
