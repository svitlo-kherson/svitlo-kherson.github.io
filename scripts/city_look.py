"""The look of the city pages (voda, transport, robota, vyplaty, telefony, oholoshennia, misto): the drawn scene of the header, the six tiles
of the menu, the styles and the small scripts. The words and the data are in city_pages.py and misto.py.

Rules: pictures are inline SVG (no files to load), night in the dark theme and day in the light one; movement only by `transform` and it stops off screen
and for people who asked for less motion. Everything opens and reads without JavaScript: controls that need it are `hidden` until the script runs."""

PAGES = [("voda", "Вода"), ("transport", "Транспорт"), ("robota", "Робота"), ("vyplaty", "Виплати"), ("telefony", "Телефони"), ("oholoshennia", "Оголошення")]
ICONS = {
    "voda": '<path d="M12 3s6.5 6.8 6.5 11.3a6.5 6.5 0 0 1-13 0C5.500 9.800 12 3 12 3z" fill="#fff" fill-opacity=".25"/><path d="M9 14.500a3 3 0 0 0 3 3"/>',
    "transport": '<rect x="4" y="4" width="16" height="13" rx="3" fill="#fff" fill-opacity=".25"/><path d="M4 11h16M12 4v7M7 17v2.500M17 17v2.500M7.500 14h.01M16.500 14h.01"/>',
    "robota": '<rect x="3" y="8" width="18" height="12" rx="2.500" fill="#fff" fill-opacity=".25"/><path d="M8.500 8V6a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v2M3 13h18M12 12v2.500"/>',
    "vyplaty": '<rect x="2.500" y="6" width="19" height="12" rx="2.500" fill="#fff" fill-opacity=".25"/><circle cx="12" cy="12" r="2.800"/><path d="M6 12h.01M18 12h.01"/>',
    "telefony": '<path d="M7.200 3.500 9.800 8 7.700 10.200a13 13 0 0 0 6.100 6.100L16 14.200l4.500 2.600c-.2 2.300-1.700 3.900-4 3.700C9.600 19.900 4.100 14.400 3.500 7.500c-.2-2.300 1.400-3.800 3.700-4z" fill="#fff" fill-opacity=".25"/>',
    "oholoshennia": '<path d="M8.500 3h7l-1 6 3.500 4.500H6L9.500 9z" fill="#fff" fill-opacity=".25"/><path d="M12 13.500V21"/>',
}


def icon(k):
    return f'<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">{ICONS[k]}</svg>'


def nav(cur=""):
    return '<nav class="city" aria-label="Місто">' + "".join(
        f'<a class="k-{k}" href="{k}.html"' + (' aria-current="page"' if k == cur else "") + f"><i>{icon(k)}</i>{n}</a>" for k, n in PAGES) + "</nav>"


# ---------- scenes: 384 x 140, the ground runs far to both sides, so the picture fills any width ----------
def _far():
    w = [(0, 34, 40), (38, 26, 58), (68, 44, 34), (116, 24, 66), (144, 38, 46), (186, 30, 30), (220, 28, 62), (252, 46, 38), (302, 26, 52), (332, 44, 32)]
    unit = "".join(f"M{x + 384 * n} 122v-{h}h{b}v{h}z" for n in range(-4, 6) for x, b, h in w)
    return f'<path class="far" d="{unit}"/>'


STARS = '<g class="st">' + "".join(f'<circle cx="{x}" cy="{y}" r="{r}"/>' for x, y, r in ((22, 20, 1), (64, 38, .8), (118, 12, 1.1), (205, 22, .8), (262, 10, 1), (340, 44, 1), (366, 14, .8), (-60, 30, 1), (-190, 14, 1), (450, 26, 1), (590, 12, 1))) + "</g>"
SKY = STARS + '<g class="moon"><path d="M336 12a13 13 0 1 0 12 19 11 11 0 0 1-12-19z"/></g><g class="sun"><circle cx="340" cy="26" r="13"/></g>'
GROUND = '<path class="gr" d="M-1600 118h3600v24h-3600z"/><path class="ge" d="M-1600 118h3600v2.500h-3600z"/>'


def scene(inner, back=None):
    return f'<svg class="sc" viewBox="0 0 384 140" aria-hidden="true">{SKY}{_far() if back is None else back}{inner}</svg>'


def s_voda(calm=True):
    """The tap runs only while there is no report of trouble; with a report it only drips."""
    flow = ('<path d="M168 66h8l1 38h-10z" fill="#58b8ff"/><path class="run" d="M172 62V104" stroke="#d9f1ff" stroke-width="2.500" stroke-dasharray="9 7" fill="none"/>' if calm else
            '<path class="drip" d="M172 68s4.500 5.500 4.500 8.500a4.500 4.500 0 0 1-9 0C167.500 73.500 172 68 172 68z" fill="#58b8ff"/>')
    y = 86 if calm else 104
    return scene(GROUND + f"""
<g><path d="M62 62h20v7c9 3 13 8 13 16v33H49V85c0-8 4-13 13-16z" fill="#4aa3e8" fill-opacity=".45" stroke="#9fd4fa" stroke-width="2"/><path d="M50 88h44v29H50z" fill="#2f8fe0" fill-opacity=".75"/><rect x="60" y="55" width="24" height="8" rx="2.500" fill="#1f6fb8"/><path d="M56 96v14" stroke="#d9f1ff" stroke-width="3" stroke-linecap="round" opacity=".7"/></g>
<path d="M112 118c-3-9-3-20 1-26h20c4 6 4 17 1 26z" fill="#e58a4a"/><path d="M110 92h26" stroke="#c46a2e" stroke-width="4" stroke-linecap="round"/><path d="M123 92c-9-9-13-15-9-25 7 3 9 10 9 18 1-9 4-16 12-18 2 11-4 18-12 25z" fill="#3fae74"/>
{flow}
<path d="M233 118V50a30.500 30.500 0 0 0-61 0v10" fill="none" stroke="#8b9bb3" stroke-width="16"/><path d="M229 116V50a26.500 26.500 0 0 0-53 0v8" fill="none" stroke="#dfe8f3" stroke-width="4" opacity=".85"/>
<rect x="161" y="57" width="22" height="8" rx="2.500" fill="#66758d"/><rect x="220" y="110" width="26" height="8" rx="2" fill="#66758d"/><rect x="239" y="80" width="15" height="10" rx="2" fill="#66758d"/><rect x="252" y="72" width="11" height="26" rx="5" fill="#3b9cf0"/>
<path d="M152 {y}h40l-3.300 {117 - y}h-33.400z" fill="#3b9cf0" fill-opacity=".8"/><ellipse class="{'rip' if calm else ''}" cx="172" cy="{y}" rx="19" ry="2.500" fill="#a9dcff"/><path d="M149 76h46l-5 42h-36z" fill="#fff" fill-opacity=".14" stroke="#dcefff" stroke-width="2.200" stroke-linejoin="round"/>
<path d="M284 86h46l-5 32h-36z" fill="#5d6f8d"/><path d="M284 86c0-26 46-26 46 0" fill="none" stroke="#a9b8cc" stroke-width="2.500"/><ellipse cx="307" cy="86" rx="23" ry="5" fill="#8fd0ff"/><path d="M291 94l3 18" stroke="#a9b8cc" stroke-width="3" stroke-linecap="round" opacity=".6"/>""")


def _bus(x, num, col, dark, trol=False, cls=""):
    wires = f'<path d="M{x + 52} 71 L{x + 88} 41 M{x + 58} 71 L{x + 94} 41" stroke="#aebcd0" stroke-width="1.600"/>' if trol else ""
    win = "".join(f'<rect x="{x + 9 + i * 20}" y="80" width="17" height="14" rx="2.500"/>' for i in range(5))
    return f"""<g class="veh {cls}">{wires}<path d="M{x} 78a7 7 0 0 1 7-7h110a9 9 0 0 1 9 7l3 18v17a4 4 0 0 1-4 4H{x + 4}a4 4 0 0 1-4-4z" fill="{col}"/>
<path d="M{x} 100h129v5H{x}z" fill="{dark}"/><g class="win">{win}<path d="M{x + 111} 80h9l3 14h-12z"/></g>
<rect x="{x + 84}" y="62" width="34" height="14" rx="3" fill="#10141f"/><text class="num" x="{x + 101}" y="73.200" text-anchor="middle" font-size="12" font-weight="700" fill="#ffd21f">{num}</text>
<path d="M{x + 125} 106h5" stroke="#fff3b8" stroke-width="4" stroke-linecap="round"/>
<g fill="#1b2130" stroke="#8794aa" stroke-width="3"><circle cx="{x + 27}" cy="117" r="8.500"/><circle cx="{x + 101}" cy="117" r="8.500"/></g></g>"""


def s_transport(bus="", trol="", bus2=""):
    """Both go along the street; while the administration says the trolleybuses stand, there is no trolleybus in the picture (city_pages gives trol="")."""
    second = _bus(214, trol, "#23966a", "#17704d", True, "v2") if trol else _bus(214, bus2, "#3d8fd9", "#2767a3", cls="v2")
    lamp = "".join(f'<path d="M{x} 118V34h12" fill="none" stroke="#6d7c95" stroke-width="3"/>' for x in range(-1344, 1900, 192))
    return scene(f"""<path class="gr" d="M-1600 106h3600v36h-3600z"/><g class="lamps">{lamp}</g><path d="M-1600 41h3600" stroke="#8a99b0" stroke-width="1.300"/>
<path class="road" d="M-1600 116h3600v26h-3600z"/><path class="dash" d="M-1600 134h3700" stroke="#e8edf5" stroke-width="2.500" stroke-dasharray="24 24" opacity=".75"/>
{_bus(34, bus, "#2c7fd1", "#1c5a9a", cls="v1")}{second}""", back=f'<g class="roll">{_far()}</g>')


def s_robota():
    disc = lambda x, y, c, p, n: f'<g class="fl f{n}"><circle cx="{x}" cy="{y}" r="19" fill="{c}"/><g transform="translate({x - 12} {y - 12})" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{p}</g></g>'  # noqa: E731
    return scene(GROUND + """<rect x="139" y="66" width="106" height="60" rx="10" fill="#8a5a34"/><path d="M139 76a10 10 0 0 1 10-10h86a10 10 0 0 1 10 10v16c-34 11-72 11-106 0z" fill="#a8703f"/>
<path d="M172 66v-9a8 8 0 0 1 8-8h24a8 8 0 0 1 8 8v9" fill="none" stroke="#6b4326" stroke-width="6"/><rect x="183" y="90" width="18" height="14" rx="3" fill="#ffd257"/><path d="M149 72h84" stroke="#d29a63" stroke-width="2" stroke-dasharray="5 4"/>
<path d="M258 118c0-20 12-30 28-30s28 10 28 30z" fill="#ffb83d"/><path d="M280 88h12v16h-12z" fill="#ffd98a"/><rect x="250" y="114" width="72" height="7" rx="3.500" fill="#e8952a"/>
<rect x="68" y="88" width="50" height="30" rx="3" fill="#3c4a63"/><rect x="72" y="92" width="42" height="22" rx="1.500" fill="#7fc0ff"/><path d="M77 108l8-7 7 4 14-9" fill="none" stroke="#fff" stroke-width="2.200"/><rect x="60" y="117" width="66" height="5" rx="2.500" fill="#66758d"/>""" +
                 disc(44, 58, "#1f74c4", '<path d="M13 3 6 13.500h5L10 21l8-11h-5.500z" fill="#fff" fill-opacity=".3"/>', 1) +
                 disc(120, 40, "#1a7f55", '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="2"/><path d="M4.500 11H10M14 11h5.500M12 14v6"/>', 2) +
                 disc(262, 42, "#b8417a", '<path d="M12 20S4 15 4 9.500A4.200 4.200 0 0 1 12 7.500 4.200 4.200 0 0 1 20 9.500C20 15 12 20 12 20zM12 10v5M9.500 12.500h5"/>', 3) +
                 disc(338, 72, "#6a52cf", '<circle cx="6.500" cy="6.500" r="2.500"/><circle cx="6.500" cy="17.500" r="2.500"/><path d="M8.500 8.200 20 17M8.500 15.800 20 7"/>', 4))


def s_vyplaty():
    coin = lambda x, y: f'<path d="M{x - 17} {y}v6c0 3 8 5.500 17 5.500s17-2.500 17-5.500v-6z" fill="#c98a1b"/><ellipse cx="{x}" cy="{y}" rx="17" ry="5.500" fill="#ffd257"/><ellipse cx="{x}" cy="{y}" rx="11" ry="3" fill="none" stroke="#c98a1b" stroke-width="1.500"/>'  # noqa: E731
    return scene(GROUND + """<g transform="rotate(-7 150 80)"><rect x="112" y="40" width="66" height="84" rx="6" fill="#cfd9e8"/></g><rect x="126" y="34" width="70" height="88" rx="6" fill="#fff"/><rect x="126" y="34" width="70" height="17" rx="6" fill="#2b86d9"/><path d="M126 46h70v5h-70z" fill="#ffd21f"/>
<path d="M136 62h50M136 71h50M136 80h34" stroke="#a9b6c9" stroke-width="3.500" stroke-linecap="round"/><g class="stamp"><circle cx="177" cy="100" r="14" fill="#fff" stroke="#1d9a68" stroke-width="3"/><path d="M170 100l5 5 9-10" fill="none" stroke="#1d9a68" stroke-width="3.500" stroke-linecap="round" stroke-linejoin="round"/></g>
<path d="M40 82 70 58l30 24v36H40z" fill="#e7a978"/><path d="M34 84 70 55l36 29" fill="none" stroke="#a5543a" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><path d="M70 104c-9-6-12-10-12-14a6 6 0 0 1 12-2 6 6 0 0 1 12 2c0 4-3 8-12 14z" fill="#d9486f"/>""" +
                 "".join(coin(232, y) for y in (110, 101, 92)) + "".join(coin(274, y) for y in (110, 101, 92, 83, 74)) + "".join(coin(316, y) for y in (110, 101)) +
                 '<g class="fl f2"><circle cx="253" cy="42" r="17" fill="#ffd257" stroke="#c98a1b" stroke-width="2.500"/><text x="253" y="49.500" text-anchor="middle" font-size="21" font-weight="700" fill="#7a4f05">₴</text></g>')


def s_telefony():
    return scene(GROUND + """<g><path d="M26 86a4 4 0 0 1 4-4h62l16 16v18H26z" fill="#d9483b"/><path d="M80 87h10l10 11H80z" class="wn"/><path d="M26 104h82v4H26z" fill="#fff" opacity=".85"/><path d="M28 78h52M32 74v8M44 74v8M56 74v8M68 74v8" stroke="#dfe6ef" stroke-width="2.500"/><rect class="bl" x="84" y="76" width="12" height="6" rx="2" fill="#5fb4ff"/></g>
<g><path d="M276 82a4 4 0 0 1 4-4h54v38h-58zM334 86h12l12 14v16h-24z" fill="#f4f7fb"/><path d="M338 90h7l8 10h-15z" class="wn"/><path d="M276 104h82v4h-82z" fill="#e0574a"/><path d="M300 84v15M292.500 91.500h15" stroke="#e0574a" stroke-width="5"/><rect class="bl b2" x="318" y="72" width="12" height="6" rx="2" fill="#5fb4ff"/></g>
<g fill="#1b2130" stroke="#8794aa" stroke-width="3"><circle cx="44" cy="117" r="8"/><circle cx="90" cy="117" r="8"/><circle cx="292" cy="117" r="8"/><circle cx="342" cy="117" r="8"/></g>
<g fill="none" stroke="#7fc0ff" stroke-width="4" stroke-linecap="round"><g class="wv"><path d="M150 54a26 26 0 0 0 0 38M234 54a26 26 0 0 1 0 38"/></g><g class="wv w2"><path d="M138 44a42 42 0 0 0 0 58M246 44a42 42 0 0 1 0 58"/></g></g>
<g class="ring"><rect x="164" y="24" width="56" height="98" rx="10" fill="#10141f" stroke="#8794aa" stroke-width="2.500"/><rect x="169" y="32" width="46" height="80" rx="4" fill="#3a5cc7"/><circle cx="192" cy="58" r="14" fill="#fff" fill-opacity=".2"/><text x="192" y="64" text-anchor="middle" font-size="16" font-weight="700" fill="#fff">112</text><circle cx="192" cy="94" r="11" fill="#2fb573"/><g transform="translate(184 86) scale(.67)" fill="#fff"><path d="M7.200 3.500 9.800 8 7.700 10.200a13 13 0 0 0 6.100 6.100L16 14.200l4.500 2.600c-.2 2.300-1.700 3.900-4 3.700C9.600 19.900 4.100 14.400 3.500 7.500c-.2-2.300 1.400-3.800 3.700-4z"/></g></g>""")


def s_oholoshennia():
    pin = lambda x, y, c: f'<circle cx="{x}" cy="{y}" r="5" fill="{c}"/><circle cx="{x - 1.5}" cy="{y - 1.5}" r="1.600" fill="#fff" opacity=".8"/>'  # noqa: E731
    return scene(GROUND + """<path d="M66 96v30M318 96v30" stroke="#6b4a2f" stroke-width="9"/><rect x="38" y="16" width="308" height="92" rx="8" fill="#7d5636"/><rect x="46" y="24" width="292" height="76" rx="4" fill="#c99a66"/>
<path d="M60 40h.01M95 88h.01M140 34h.01M160 92h.01M236 34h.01M250 90h.01M330 60h.01M322 32h.01" stroke="#a87a48" stroke-width="3" stroke-linecap="round"/>""" +
                 '<g class="sw"><rect x="62" y="36" width="70" height="56" rx="3" fill="#fff4c9"/><path d="M84 62h27l-3 13H87zM79 57h4l3 13" fill="none" stroke="#1f74c4" stroke-width="3.500" stroke-linejoin="round" stroke-linecap="round"/><circle cx="90" cy="82" r="3" fill="#1f74c4"/><circle cx="105" cy="82" r="3" fill="#1f74c4"/>' + pin(97, 40, "#e0574a") + "</g>" +
                 '<g class="sw s2"><rect x="157" y="32" width="70" height="60" rx="3" fill="#d8f0df"/><path d="M175 60h34v22h-34z" fill="#b8417a"/><path d="M172 54h40v8h-40z" fill="#d9588f"/><path d="M192 54v28M192 53c-12 0-13-9-7-9 4 0 7 5 7 9zm0 0c12 0 13-9 7-9-4 0-7 5-7 9z" fill="none" stroke="#ffd257" stroke-width="3.500"/>' + pin(192, 36, "#2c7fd1") + "</g>" +
                 '<g class="sw s3"><rect x="252" y="36" width="70" height="56" rx="3" fill="#dfe8fb"/><path d="M276 82l17-17a9 9 0 0 1 10-12l-5 6 2 5 5 1 5-5a9 9 0 0 1-12 9l-16 17a4 4 0 0 1-6-4z" fill="#5d6f8d"/>' + pin(287, 40, "#23966a") + "</g>")


def s_misto():
    return scene("""<path d="M-1600 104h3600v38h-3600z" class="riv"/><g class="wave"><path d="M-1600 112q12-5 24 0t24 0""" + " t24 0" * 148 + """" fill="none" stroke="#9fd4fa" stroke-width="2" opacity=".55"/></g><g class="wave w2"><path d="M-1600 128q12-5 24 0t24 0""" + " t24 0" * 148 + """" fill="none" stroke="#9fd4fa" stroke-width="2" opacity=".4"/></g>
<path d="M20 108c10-9 66-9 78 0z" fill="#7d8b6a"/><path class="beam" d="M60 33 -70 8v44zM60 33 220 4v46z" fill="#ffe89a"/><path d="M51 42h18l9 62H42z" fill="#f4f7fb"/><path d="M49.500 53h21l1.800 12H47.700zM46 79h28l1.800 12H44.200z" fill="#d9483b"/><rect x="50" y="26" width="20" height="15" rx="2" fill="#ffd257"/><path d="M46 42h28M60 26v-8" stroke="#66758d" stroke-width="3.500"/><path d="M48 27l12-10 12 10z" fill="#a5342a"/>
<g class="boat"><path d="M150 100h92l-14 18h-66z" fill="#8a5a34"/><path d="M150 100h92l-3 5h-86z" fill="#c98f5b"/><path d="M194 100V32" stroke="#6b4326" stroke-width="4"/><path d="M198 36c26 14 34 36 34 56h-34z" fill="#ffd257"/><path d="M190 46c-18 14-26 30-28 46h28z" fill="#4aa3e8"/></g>
<g><circle cx="312" cy="92" r="27" fill="#2c8a4f"/><path d="M296 71c-7 12-7 30 0 42M312 65v54M328 71c7 12 7 30 0 42" fill="none" stroke="#1a5f35" stroke-width="5" stroke-linecap="round"/><path d="M312 65c0-6 4-9 9-9" fill="none" stroke="#7d8b4a" stroke-width="3.500" stroke-linecap="round"/><path d="M330 119a31 31 0 0 0 44-30z" fill="#2c8a4f"/><path d="M332.500 115.500a27 27 0 0 0 37-23.500z" fill="#fff"/><path d="M335 112.500a24 24 0 0 0 32-19z" fill="#e8505b"/><path d="M345 111l1.500 1.500M353 106l1.500 1.500M359 101l1 1.500" stroke="#3a1015" stroke-width="2.500" stroke-linecap="round"/></g>""")


# colours and movement of the pictures: for the pages here and for the main page (misto_scenes.js)
SCENE_CSS = """.far{fill:var(--far)}.gr{fill:var(--gr)}.ge{fill:var(--ge)}.road{fill:var(--road)}.riv{fill:var(--riv)}.st{fill:#fff;opacity:var(--night)}.moon{fill:#ffe9b0;opacity:var(--night)}.sun{fill:#ffcf4a;opacity:var(--day)}.win,.wn{fill:var(--win)}.sc text{font-family:inherit}.beam{opacity:var(--beam)}
@media (prefers-reduced-motion:no-preference){.sc *{transform-box:fill-box}
.run{animation:run .5s linear infinite}@keyframes run{to{stroke-dashoffset:-16}}.rip{transform-origin:center;animation:rip 1.2s ease-in-out infinite alternate}@keyframes rip{to{transform:scaleX(.86)}}
.drip{animation:drip 3s ease-in infinite}@keyframes drip{0%,30%{transform:none;opacity:1}70%{transform:translateY(28px);opacity:1}71%,100%{transform:translateY(28px);opacity:0}}
.roll{animation:roll 48s linear infinite}@keyframes roll{to{transform:translateX(-384px)}}.lamps{animation:lamps 6s linear infinite}@keyframes lamps{to{transform:translateX(-192px)}}.dash{animation:dash .9s linear infinite}@keyframes dash{to{transform:translateX(-48px)}}
.veh{animation:bob .55s ease-in-out infinite alternate}.v2{animation-duration:.68s}@keyframes bob{to{transform:translateY(-1.3px)}}
.fl{animation:fl 2.6s ease-in-out infinite alternate}.f2{animation-delay:-.9s}.f3{animation-delay:-1.7s}.f4{animation-delay:-2.300s}@keyframes fl{to{transform:translateY(-6px)}}
.stamp{transform-origin:center;animation:stamp .5s .3s ease-out backwards}@keyframes stamp{from{transform:scale(2.2);opacity:0}}
.ring{transform-origin:50% 100%;animation:ring 3s ease-in-out infinite}@keyframes ring{0%,40%,100%{transform:none}5%,15%,25%{transform:rotate(-3deg)}10%,20%,30%{transform:rotate(3deg)}}.wv{animation:wv 1.500s ease-in-out infinite alternate}.w2.wv{animation-delay:.5s}@keyframes wv{from{opacity:.15}}.bl{animation:wv .7s steps(2) infinite alternate}.b2{animation-delay:.35s}
.sw{transform-origin:50% 6%;animation:sw 3s ease-in-out infinite alternate}.s2{animation-duration:3.700s;animation-delay:-1s}.s3{animation-duration:3.300s;animation-delay:-2s}@keyframes sw{from{transform:rotate(-3deg)}to{transform:rotate(3deg)}}
.wave{animation:dash 5s linear infinite}.wave.w2{animation-duration:8s}.boat{transform-origin:50% 90%;animation:boat 3.500s ease-in-out infinite alternate}@keyframes boat{from{transform:rotate(-2.500deg)}to{transform:rotate(2.500deg) translateY(2px)}}
.off .sc *{animation-play-state:paused}.off::after{animation-play-state:paused!important}}
"""
CSS = """
/* 31.12: сторінки міста з малюнком (scripts/city_look.py) */
:root{--c:#3a5cc7;--c2:#5c80e8;--sk1:#cbe6f9;--sk2:#eef7fd;--hi:#14233a;--far:#b9d2e6;--gr:#8fa5ba;--ge:#dfeaf4;--road:#5b6679;--day:1;--night:0;--beam:0;--riv:#2c74b8;--win:#dff1ff}
:root[data-theme=dark]{--sk1:#0d1230;--sk2:#27315f;--hi:#f6f4ec;--far:#202a52;--gr:#141b38;--ge:#3a4672;--road:#1a2036;--day:0;--night:1;--beam:.16;--riv:#173a70;--win:#ffd977}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--sk1:#0d1230;--sk2:#27315f;--hi:#f6f4ec;--far:#202a52;--gr:#141b38;--ge:#3a4672;--road:#1a2036;--day:0;--night:1;--beam:.16;--riv:#173a70;--win:#ffd977}}
.k-voda{--c:#1f6fbd;--c2:#2d8fe0}.k-transport{--c:#1a7a52;--c2:#27a06e}.k-robota{--c:#6249c4;--c2:#8a70ea}.k-vyplaty{--c:#0f757f;--c2:#1a9ea6}.k-telefony{--c:#3a5cc7;--c2:#5c80e8}.k-oholoshennia{--c:#ad3a71;--c2:#d25c95}.k-misto{--c:#6b4a9e;--c2:#9a72cc}
header{position:relative;overflow:hidden;background:linear-gradient(var(--sk1),var(--sk2) 75%);color:var(--hi);padding:14px 16px 0}
header h1{margin:12px 0 4px}header a.back{border-color:var(--hi);color:var(--hi);padding:7px 16px;font-size:16px}
.sc{display:block;width:calc(100% + 32px);max-width:600px;margin:6px -16px 0;overflow:visible;position:relative}@media(min-width:568px){.sc{width:100%;margin:10px auto 0}}
""" + SCENE_CSS + """nav.city,nav.city:not(.x){grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:14px 0 16px}nav.city a{flex-direction:column;justify-content:center;gap:5px;min-height:78px;padding:9px 2px 8px;font-size:15.500px;line-height:1.2;border-radius:16px}
nav.city i,.ico{display:grid;place-items:center;width:38px;height:38px;border-radius:12px;background:linear-gradient(135deg,var(--c2),var(--c));flex:none;font-style:normal;font-size:21px;line-height:1}
.ic{width:25px;height:25px;fill:none;stroke:#fff;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}
nav a[aria-current]{background:linear-gradient(135deg,var(--c2),var(--c));color:#fff;border-color:transparent}nav.city a[aria-current] i{background:#ffffff33}
@media(min-width:620px){nav.city,nav.city:not(.x){grid-template-columns:repeat(6,minmax(0,1fr))}}
.lead{position:relative;overflow:hidden;border:0;background:linear-gradient(135deg,var(--c),var(--c2));color:#fff;padding:18px 16px}.lead a:not(.btn){color:#fff}.lead .when{color:#fff}
.k-voda .lead,.k-transport .lead,.k-robota .lead,.k-vyplaty .lead,.k-oholoshennia .lead{background:linear-gradient(135deg,var(--c) 45%,var(--c2))}
.lead::after{content:"";position:absolute;right:-50px;top:-60px;width:170px;height:170px;border-radius:50%;box-shadow:0 0 0 18px #ffffff12,0 0 0 40px #ffffff0d;pointer-events:none}
.lead.bad{background:#fff1e2!important;color:#3a2106;border:2px solid #d9822b}.lead.bad .when,.lead.bad a:not(.btn){color:inherit}:root[data-theme=dark] .lead.bad{background:#3a2412!important;color:#ffe9d2}@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .lead.bad{background:#3a2412!important;color:#ffe9d2}}
.lead .big{position:relative}.lead .ico{margin:0 auto 8px;background:#ffffff2e;width:46px;height:46px;font-size:26px}.lead.bad .ico{background:#d9822b}
/* рядок телефону: кругла кнопка, назва, номер */
.tl,article>.tl:first-child,article>.tl:last-child{display:flex;align-items:center;gap:14px;padding:12px 2px;text-align:left;min-height:64px}.tl>span{flex:1;min-width:0}.tl b,.tl small{text-wrap:wrap}.tl b{font-size:19px}
.tl strong{display:block;margin:2px 0 0;min-height:0;border:0;background:none;text-align:left;font-size:21px;max-width:none}.tl strong::before{content:none}
.tl i{flex:none;display:grid;place-items:center;width:50px;height:50px;border-radius:50%;background:linear-gradient(135deg,#2fb573,#1a7f50)}.tl:active i{transform:scale(.93)}article>ul+.tl{padding-top:14px}
/* плитки, фільтри, лічильники */
.g2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:12px 0}.g3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:12px 0}@media(min-width:620px){.g2.w4{grid-template-columns:repeat(4,minmax(0,1fr))}}
.box{display:flex;flex-direction:column;align-items:center;gap:8px;padding:14px 8px;border-radius:16px;border:2px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-size:17px;line-height:1.3;text-decoration:none;text-align:center;overflow-wrap:break-word}.box b{font-size:18px;line-height:1.2}.g3 .box b{font-size:15px}.g3 .box{padding-inline:4px}.box[href]{white-space:normal!important}.big nav.city a{font-size:13.500px!important}.big .g3 .box{font-size:14.500px;padding-inline:2px}.big .g3 .box b{font-size:12.800px}.big .fold>summary{gap:8px}@media(max-width:360px){.g3 .box b{font-size:14px}}.box small{display:block;font-size:15px;color:var(--mute);line-height:1.3}.box .ico{width:46px;height:46px;font-size:25px}
button.box,button.chip{cursor:pointer}.chips{display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin:12px 0}.chips[hidden],.g2[hidden],.g3[hidden]{display:none}
.chip{min-height:46px;padding:6px 14px;border-radius:999px;border:2px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-size:17px;font-weight:600;line-height:1.2}.chip small{font-size:15px;opacity:.75}
[aria-pressed=true].chip,[aria-pressed=true].box{background:linear-gradient(135deg,var(--c),var(--c2));border-color:transparent;color:#fff}[aria-pressed=true].box small{color:#fff}
.fold{background:var(--card);border:2px solid var(--line);border-radius:18px;margin:10px 0;padding:0 14px;scroll-margin-top:12px}.fold>summary{display:flex;align-items:center;gap:12px;min-height:66px;padding:10px 0;color:var(--ink);list-style:none;text-align:left}.fold>summary::-webkit-details-marker{display:none}
.fold>summary>span:not(.ico){flex:1;min-width:0;line-height:1.25;font-size:19px}.fold>summary small{display:block;font-size:16px;font-weight:400;color:var(--mute);margin-top:2px}.fold>summary::after{content:"";flex:none;width:11px;height:11px;margin:0 6px 6px 0;border:solid var(--mute);border-width:0 3px 3px 0;transform:rotate(45deg);transition:transform .2s}.fold[open]>summary::after{transform:rotate(-135deg);margin:6px 6px 0 0}
.fold[open]{border-color:var(--c2)}.fold[open]>summary{border-bottom:1px solid var(--line)}.fold:target{outline:4px solid #ffd21f}.fold>.in{padding:12px 0 14px}.fold>.in>.tl:first-child{border-top:0}.fold>.in>p{margin:0}.fold ul{list-style:none;margin:12px 0 0;padding:0;display:grid;gap:8px}.fold li{padding:10px 12px;border-radius:12px;background:var(--bg);line-height:1.4}.fold ul+.tl{margin-top:8px;border-top:0}
.fold .tag{display:table;margin-top:5px;padding:2px 10px;border-radius:999px;background:linear-gradient(135deg,var(--c),var(--c2));color:#fff;font-size:16px;font-weight:700}.fold .tag.no{background:var(--line);color:var(--ink)}
.find{width:100%;min-height:56px;padding:8px 18px;border-radius:16px;border:2px solid var(--line);background:var(--card);color:var(--ink);font:inherit;text-align:center}.find::placeholder{color:var(--mute);opacity:1}.none{margin:16px 0;color:var(--mute)}
@keyframes up{from{opacity:0;transform:translateY(10px)}}@media (prefers-reduced-motion:no-preference){.fold[open]>.in,.pop{animation:up .25s ease-out}}
.k-oholoshennia :is(.moon,.sun){display:none!important}.lead p+p{margin-top:12px}
/* 31.12, власник: «строго отцентровано». Кружок ліворуч, така сама порожня ширина праворуч, підпис рівно посередині */
.tl,article>.tl:first-child,article>.tl:last-child{text-align:center;gap:8px}.tl strong{text-align:center}.tl :is(b,small){text-wrap:balance}.tl::after{content:"";flex:none;width:50px}
.big .tl{flex-direction:column}.big .tl::after{display:none}.big .tl>span{flex:none}
.fold>summary{text-align:center}.fold>summary>span:not(.ico){text-wrap:balance}.fold>summary::after,.fold[open]>summary::after{margin-left:13px;margin-right:14px}@media(max-width:370px){.big .g3{grid-template-columns:repeat(2,minmax(0,1fr))}.big .g2 .box{padding-inline:3px;font-size:15px}.big .g2 .box small{font-size:13px;overflow-wrap:anywhere}}@media(max-width:420px){.big .g3 .box small{font-size:12.5px}}.fold .tag{margin-inline:auto;border-radius:14px;text-wrap:balance}
.big .fold>summary::after,.big .fold[open]>summary::after{margin-left:6px;margin-right:6px}
[hidden]{display:none!important}
"""

# the picture stands still when it is off the screen
BASE_JS = """(function(){var h=document.querySelector('header');if(h&&'IntersectionObserver'in window)new IntersectionObserver(function(e){h.classList.toggle('off',!e[0].isIntersecting)}).observe(h);
document.querySelectorAll('[data-js]').forEach(function(e){e.hidden=false});
var o=function(){var e=location.hash.length>1&&document.getElementById(decodeURIComponent(location.hash.slice(1)));if(e&&e.tagName=='DETAILS'){e.open=true;e.scrollIntoView()}};addEventListener('hashchange',o);o()})();"""

CALL = '<i><svg class="ic" viewBox="0 0 24 24" aria-hidden="true">' + ICONS["telefony"] + "</svg></i>"


def main_js():
    """misto_scenes.js: the same pictures for the opened rows of «Місто» on the main page, loaded after the page itself. «%1» is the place of a route number."""
    import json
    d = {"css": SCENE_CSS, "voda": s_voda(), "voda0": s_voda(False), "transport": s_transport("%1", "%2"), "transport0": s_transport("%1", "", "%3"), "robota": s_robota(), "vyplaty": s_vyplaty(),
         "telefony": s_telefony(), "oholoshennia": s_oholoshennia()}
    return "/* made by scripts/city_look.py, not by hand */\nwindow.MSC=" + json.dumps(d, ensure_ascii=False, separators=(",", ":")) + ";\n"


if __name__ == "__main__":      # after a change of a picture: python scripts/city_look.py
    import pathlib
    (pathlib.Path(__file__).resolve().parent.parent / "misto_scenes.js").write_text(main_js(), encoding="utf-8", newline="\n")
