"""«А ви б упоралися?» (01.01.2027, the owner: «всё внутри как-то скучно и серо, придумай интерактив»): a picture that answers the choice.
Every page of TRY has three short questions; the picture shows what the choice does (the valve closes, the lift stands still, the smell goes away).
Nothing new is claimed here: every answer repeats advice that is already on the same page. No toy pictures, no candles; without JavaScript the block is hidden.

A question: (words, [answers], number of the right one, what we say after a right one, after a wrong one). `data-q` on the picture is the number of the
question, class `ok` / `bad` is the last answer, class `done` is the end."""
import html
import json

from city_look import LINE

E = html.escape
svg = lambda s, h=220: f'<svg viewBox="0 0 360 {h}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">{s}</svg>'  # noqa: E731
g = lambda i, a, b, v=1: f'<linearGradient id="{i}" x1="0" y1="0" x2="{0 if v else 1}" y2="{1 if v else 0}"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>'  # noqa: E731


def lift_pic():
    """The cabin stands in the middle, the house moves past it: nine floors, 150 high each."""
    fl = ""
    for n in range(1, 11):
        y = 196 - (n - 1) * 150
        fl += (f'<g transform="translate(0 {y})"><path d="M0-138h112v138H0zM248-138h112v138H248z" fill="url(#lw)"/><path d="M0-66h112v66H0zM248-66h112v66H248z" fill="#4f9a8c"/><path d="M0-67h112M248-67h112" stroke="#2f6f63" stroke-width="2"/>'
               f'<path d="M0 0h112v12H0zM248 0h112v12H248z" fill="#8d949f"/><path d="M0 0h112M248 0h112" stroke="#c9ced6" stroke-width="2"/>'
               f'<circle class="lmp" cx="56" cy="-128" r="6" fill="#fff3c4"/><circle class="lmp" cx="304" cy="-128" r="6" fill="#fff3c4"/>'
               f'<text x="56" y="-84" text-anchor="middle" font-size="30" font-weight="700" fill="#2b4b66">{n}</text><text x="56" y="-71" text-anchor="middle" font-size="9" fill="#2b4b66">поверх</text>'
               f'<path d="M24-54h62M24-46v46M39-46v46M54-46v46M69-46v46M84-46v46" stroke="#2d3b4c" stroke-width="2.5"/><path d="M20-56h70" stroke="#a5672f" stroke-width="5" stroke-linecap="round"/>'
               f'<path d="M278-98h50v98h-50z" fill="{("#7b4a2b", "#35566f", "#6b3434")[n % 3]}"/><path d="M284-91h38v38h-38zM284-46h38v38h-38z" fill="none" stroke="#ffffff38" stroke-width="2"/><circle cx="322" cy="-50" r="3" fill="#f0c84a"/><circle cx="303" cy="-72" r="2.500" fill="#111"/><path d="M276-1h54v4h-54z" fill="#5a4636"/></g>')
    return svg("<defs>" + g("lw", "#f3efe2", "#e2dcc8") + g("lc", "#c79a63", "#a87742") + g("lm", "#dcecf5", "#9fbccd") + """</defs>
<path d="M0 0h360v220H0z" fill="#20252e"/><g class="flo">""" + fl + """</g><path d="M112 0h136v220H112z" fill="#171b23"/><path d="M118 0v220M242 0v220" stroke="#4c5665" stroke-width="3"/><g class="cab">
<path d="M172-10V62M188-10V62" stroke="#98a2b2" stroke-width="2"/><path d="M124 62h112v136H124z" fill="#59616f"/><path d="M130 70h100v122H130z" fill="url(#lc)"/><path d="M155 70v122M205 70v122" stroke="#8a5f33" stroke-width="1.500"/><path d="M130 70h100v9H130z" fill="#e9edf2"/><path class="cl" d="M150 72h60v5h-60z" fill="#fff6cf"/>
<path d="M138 90h24v62h-24z" fill="url(#lm)" stroke="#6c7a86" stroke-width="1.500"/><path d="M134 158h44" stroke="#dfe4ea" stroke-width="3" stroke-linecap="round"/><path d="M130 184h100v8H130z" fill="#6d4b2c"/>
<path d="M214 106h12v46h-12z" fill="#dfe4ea"/><g fill="#7b8796"><circle cx="218" cy="114" r="1.800"/><circle cx="223" cy="114" r="1.800"/><circle cx="218" cy="121" r="1.800"/><circle cx="223" cy="121" r="1.800"/><circle cx="218" cy="128" r="1.800"/><circle cx="223" cy="128" r="1.800"/></g><circle class="sos1" cx="220.500" cy="142" r="4" fill="#e2483a"/>
<g class="man"><path d="M183 184l2-36h16l2 36h-7l-3-25-3 25z" fill="#2e3a52"/><path d="M180 184h10v4h-12zM196 184h10l2 4h-12z" fill="#1b1f29"/><path d="M180 152c-1-20 2-32 8-35h10c6 3 9 15 8 35z" fill="#a33b45"/><path d="M193 117v35" stroke="#7d2932" stroke-width="1.500"/><path class="arm" d="M203 122c5 6 7 13 6 23" fill="none" stroke="#8d303a" stroke-width="6" stroke-linecap="round"/><path d="M183 122c-5 6-6 14-5 24" fill="none" stroke="#8d303a" stroke-width="6" stroke-linecap="round"/><path d="M189 111h8v8h-8z" fill="#d9a583"/><ellipse cx="193" cy="104" rx="7.500" ry="9" fill="#e6b593"/><path d="M185 104c-1-9 3-13 8-13s9 4 8 13c-2-5-4-7-8-7s-7 2-8 7z" fill="#4a342a"/></g></g>
<path class="dk" d="M0 0h360v220H0z" fill="#050914"/><g class="ph"><path d="M196 128h9v15h-9z" fill="#10151f"/><path d="M197.500 130h6v10h-6z" fill="#9fe0ff"/><circle cx="200" cy="135" r="26" fill="#8fd6ff" opacity=".22"/></g>
<g class="num"><rect x="152" y="8" width="56" height="30" rx="6" fill="#0b0f16" stroke="#59616f" stroke-width="2"/><text class="fn" x="180" y="31" text-anchor="middle" font-size="22" font-weight="700" fill="#ff8a3c">1</text></g>""")


def gas_pic():
    tiles = "".join(f'<path d="M{x} {y}h22v22h-22z"/>' for x in range(2, 360, 24) for y in range(60, 132, 24))
    return svg("<defs>" + g("kw", "#f7e7c4", "#f2d9a5") + g("ks", "#8fc9f0", "#dff1fb") + g("kg", "#f4f6f8", "#c8d0d8") + g("kf", "#d5dbe2", "#a9b3bf") + '<radialGradient id="kh"><stop offset="0" stop-color="#d6c33a" stop-opacity=".75"/><stop offset="1" stop-color="#d6c33a" stop-opacity="0"/></radialGradient></defs>' + f"""
<path d="M0 0h360v220H0z" fill="url(#kw)"/><g fill="#ffffff" stroke="#d9c9a5" stroke-width="1">{tiles}</g><path d="M0 200h360v20H0z" fill="#9a6a3f"/><path d="M0 200h360" stroke="#6f4a2a" stroke-width="2"/>
<g><path d="M232 22h104v92H232z" fill="#fff" stroke="#c9b68e" stroke-width="2"/><path d="M240 30h88v76h-88z" fill="url(#ks)"/><path d="M240 84h18V62h16v22h12V54h20v30h22v22h-88z" fill="#8ea3b6"/><g class="wl"><path d="M240 30h43v76h-43z" fill="#ffffff30" stroke="#fff" stroke-width="5"/></g><g class="wr"><path d="M285 30h43v76h-43z" fill="#ffffff30" stroke="#fff" stroke-width="5"/><path d="M289 64h4v10h-4z" fill="#98a2b2"/></g><path d="M224 114h120v7H224z" fill="#fff" stroke="#c9b68e"/></g>
<path class="cu" d="M226 16c6 30 2 60-4 92h20c8-30 8-60 2-92zM342 16c-6 30-2 60 4 92h-20c-8-30-8-60-2-92z" fill="#3f9a6b"/><path d="M220 15h128" stroke="#7b4a2b" stroke-width="4" stroke-linecap="round"/>
<path d="M0 132h74v68H0zM176 132h184v68H176z" fill="#3b7d9c"/><path d="M0 126h74v8H0zM176 126h184v8H176z" fill="#e9dfc9"/><path d="M36 138v58M222 138v58M268 138v58M314 138v58" stroke="#2c6079" stroke-width="2"/><g fill="#dfe6ea"><path d="M28 160h4v12h-4zM40 160h4v12h-4zM214 160h4v12h-4zM226 160h4v12h-4zM306 160h4v12h-4zM318 160h4v12h-4z"/></g>
<path d="M90 0v88h-8M90 88v34" fill="none" stroke="#e4b21c" stroke-width="6"/><g class="vlv" transform="rotate(0 90 72)"><path d="M70 69h40v7H70z" fill="#d23c2e"/></g><circle cx="90" cy="72" r="5" fill="#8c6b10"/>
<path d="M80 122h90v78H80z" fill="url(#kg)" stroke="#8b96a3" stroke-width="2"/><path d="M76 118h98v8H76z" fill="#3a414d"/><path d="M90 146h70v42H90z" fill="#2a303b"/><path d="M95 151h60v32H95z" fill="#4a5363"/><path d="M90 142h70" stroke="#98a2b2" stroke-width="3" stroke-linecap="round"/><g fill="#3a414d"><circle cx="96" cy="133" r="4"/><circle cx="112" cy="133" r="4"/><circle cx="138" cy="133" r="4"/><circle cx="154" cy="133" r="4"/></g>
<path d="M86 114h34M130 114h34" stroke="#1d222b" stroke-width="5" stroke-linecap="round"/><path d="M130 88h36v24h-36z" fill="#c2503e"/><path d="M127 86h42v5h-42z" fill="#a53e2e"/><path d="M144 82h8v4h-8z" fill="#33261f"/><path d="M122 96h8M166 96h8" stroke="#a53e2e" stroke-width="4" stroke-linecap="round"/>
<g class="sw"><path d="M28 80h20v28H28z" fill="#fff" stroke="#98a2b2" stroke-width="1.500"/><path d="M33 86h10v16H33z" fill="#e6e9ee" stroke="#b9c1cb"/></g><path class="spk" d="M38 68l5 14-9-1 8 18-22-24 10 1-4-13z" fill="#ffd21f" stroke="#e2483a" stroke-width="2"/>
<g class="hz"><ellipse cx="104" cy="92" rx="74" ry="44" fill="url(#kh)"/><ellipse cx="170" cy="62" rx="90" ry="46" fill="url(#kh)"/><ellipse cx="60" cy="40" rx="80" ry="42" fill="url(#kh)"/></g>
<path class="red" d="M0 0h360v220H0z" fill="#e2483a"/>""")


def heat_pic():
    return svg("<defs>" + g("hw", "#e8c9a0", "#dcb487") + g("hn", "#16224a", "#3a5590") + g("hs", "#7a3b52", "#5d2a3e") + '<radialGradient id="hg"><stop offset="0" stop-color="#ff8a2a" stop-opacity=".8"/><stop offset="1" stop-color="#ff8a2a" stop-opacity="0"/></radialGradient></defs>' + """
<path d="M0 0h360v180H0z" fill="url(#hw)"/><path d="M0 176h360v44H0z" fill="#8a5a34"/><path d="M0 190h360M0 206h360M60 176v14M150 190v16M250 176v14M310 190v16" stroke="#6f4526" stroke-width="1.500"/><path d="M0 170h360v8H0z" fill="#f3e6cf"/>
<path d="M22 24h92v92H22z" fill="#fff"/><path d="M29 31h78v78H29z" fill="url(#hn)"/><path d="M68 31v78M29 66h78" stroke="#fff" stroke-width="5"/><g class="sn" fill="#fff"><circle cx="40" cy="44" r="2"/><circle cx="55" cy="58" r="1.600"/><circle cx="82" cy="42" r="2"/><circle cx="96" cy="56" r="1.600"/><circle cx="44" cy="84" r="1.800"/><circle cx="60" cy="98" r="2"/><circle cx="84" cy="82" r="1.700"/><circle cx="98" cy="98" r="2"/></g>
<path d="M10 18c8 40 6 90-2 152h28c10-50 10-110 2-152zM126 18c-8 40-6 90 2 152h-28c-10-50-10-110-2-152z" fill="#2f7f86"/><path d="M16 18c6 50 4 100-2 152M28 18c6 50 5 100 0 152M120 18c-6 50-4 100 2 152M108 18c-6 50-5 100 0 152" stroke="#21656b" stroke-width="2" fill="none"/><path d="M4 17h130" stroke="#5f3a20" stroke-width="5" stroke-linecap="round"/>
<path d="M214 30h54v40h-54z" fill="#6a4424"/><path d="M219 35h44v30h-44z" fill="#a9d3ea"/><path d="M219 55c12-10 20-2 28-8s12-2 16 2v16h-44z" fill="#5f9a53"/>
<path d="M234 114h120v58H234z" fill="url(#hs)"/><path d="M226 128h20v44h-20zM342 128h18v44h-18z" fill="#8c4760"/><path d="M246 138h96v20h-96z" fill="#95506a"/><path d="M294 138v20" stroke="#6b3147" stroke-width="2"/><path d="M232 172h8v10h-8zM346 172h8v10h-8z" fill="#3c2418"/><path d="M262 116h52l-6 44h-52z" fill="#e0a63a"/><path d="M262 126h51M260 138h51M258 150h50M276 116l-6 44M296 116l-6 44" stroke="#c0532d" stroke-width="3"/>
<ellipse cx="190" cy="204" rx="86" ry="9" fill="#a8423a"/><ellipse cx="190" cy="204" rx="68" ry="6" fill="#d8a24a"/>
<path d="M150 62c60 10 120 8 206 0" fill="none" stroke="#5b4a3a" stroke-width="1.500"/><g class="sock2"><path d="M172 65h12v18l10 7-5 6-17-9zM192 66h12v18l10 7-5 6-17-9z" fill="#3a6fb5" stroke="#244d85"/></g>
<g class="ht"><circle class="gl" cx="27" cy="150" r="62" fill="url(#hg)"/><path d="M0 128h54v50H0z" fill="#f4f1ea" stroke="#9b958a" stroke-width="2"/><path d="M9 130v46M18 130v46M27 130v46M36 130v46M45 130v46" stroke="#b9b3a7" stroke-width="3"/><path d="M54 134h9v36h-9z" fill="#3a414d"/><circle class="led" cx="58.500" cy="142" r="2.800" fill="#ff5a36"/><path d="M4 178h10v6H4zM42 178h10v6H42z" fill="#3a414d"/><g class="sock1"><path d="M6 122h12v16l9 6-4 6-17-8zM30 122h12v16l9 6-4 6-17-8z" fill="#3a6fb5" stroke="#244d85"/></g>
<g class="smk" fill="#4d4a48"><circle cx="20" cy="112" r="10"/><circle cx="32" cy="96" r="14"/><circle cx="18" cy="76" r="17"/></g></g><path class="red" d="M0 0h360v220H0z" fill="#e2483a"/>""")


def water_pic():
    tiles = "".join(f'<path d="M{x} {y}h28v28h-28z"/>' for x in range(1, 360, 30) for y in range(1, 190, 30))
    return svg("<defs>" + g("vs", "#ffffff", "#ccd7df") + g("vp", "#e6ebf0", "#8f9dab", 0) + f"""</defs><path d="M0 0h360v220H0z" fill="#9fd0e0"/><g fill="#d9eef4">{tiles}</g><path d="M0 192h360v28H0z" fill="#5d7f93"/><path d="M0 192h360" stroke="#456577" stroke-width="2"/>
<path d="M92 6h60v52H92z" fill="#bfe0ee" stroke="#8b6a3c" stroke-width="5"/><path d="M98 48l34-38M112 54l36-40" stroke="#fff" stroke-width="3" opacity=".6"/>
<path d="M58 78h128l-14 36H72z" fill="url(#vs)" stroke="#9db0bd" stroke-width="2"/><path d="M52 72h140v9H52z" fill="#fff" stroke="#9db0bd" stroke-width="1.500"/><path d="M118 72V58c0-8 16-8 16 0v3" fill="none" stroke="#8f9dab" stroke-width="6" stroke-linecap="round"/><path d="M104 66h24" stroke="#8f9dab" stroke-width="5" stroke-linecap="round"/><path class="jet" d="M134 62v24" stroke="#9a6a35" stroke-width="6" stroke-linecap="round"/>
<path d="M122 114v24c0 12 30 12 30 0s34-10 34 6v6h40" fill="none" stroke="url(#vp)" stroke-width="10"/><path d="M226 0v192" stroke="url(#vp)" stroke-width="13"/><path d="M226 0v192" stroke="#7f8f9d" stroke-width="13" opacity=".35"/><path d="M216 90h20v14h-20zM216 146h20v14h-20z" fill="#7a8896"/>
<g class="v2"><path d="M204 44h44v8h-44z" fill="#d23c2e"/></g><circle cx="226" cy="48" r="7" fill="#9b2b20"/>
<g class="lk"><path d="M233 98c34 6 40 40 42 92M233 96c50-2 66 44 68 94M233 100c16 12 20 50 20 90" fill="none" stroke="#3b9be0" stroke-width="5" stroke-linecap="round" stroke-dasharray="14 9"/></g><ellipse class="pud" cx="262" cy="204" rx="74" ry="11" fill="#3b9be0"/><ellipse class="pud" cx="246" cy="202" rx="30" ry="4" fill="#9fd4f7"/>
<g><path d="M300 126h34v34h-34z" fill="#fff" stroke="#8c9aa6" stroke-width="2"/><circle cx="317" cy="143" r="10" fill="#e4e9ee" stroke="#aeb9c3"/><circle cx="313" cy="143" r="2" fill="#333"/><circle cx="321" cy="143" r="2" fill="#333"/></g><path class="zap" d="M318 108l6 14-10-1 8 20-24-26 11 1-5-14z" fill="#ffd21f" stroke="#d9822b" stroke-width="2"/>
<g><path d="M286 14h58v72h-58z" fill="#e7eaee" stroke="#8c9aa6" stroke-width="2"/><path d="M294 22h42v18h-42z" fill="#26303c"/><text x="315" y="36" text-anchor="middle" font-size="12" font-weight="700" fill="#8ef0b0">04312</text><g class="brk"><path d="M308 50h14v28h-14z" fill="#3a414d"/><path class="lev" d="M311 52h8v11h-8z" fill="#2fb573"/></g></g><path class="red" d="M0 0h360v220H0z" fill="#e2483a"/>""")


def light_pic():
    """The street with the fallen wire on the left, the flat with the meter, the lamp and the refrigerator on the right."""
    win = "".join(f'<path d="M{x} {y}h11v13h-11z"/>' for x in (8, 26, 44) for y in (70, 92, 114, 136))
    return svg("<defs>" + g("es", "#1a2450", "#7b5a86") + g("ew", "#f0dcb4", "#e2c58f") + g("ef", "#f7f9fb", "#c4ced8") + '<radialGradient id="el"><stop offset="0" stop-color="#fff0a8" stop-opacity=".95"/><stop offset="1" stop-color="#fff0a8" stop-opacity="0"/></radialGradient></defs>' + f"""
<path d="M0 0h190v220H0z" fill="url(#es)"/><path d="M0 58h62v134H0z" fill="#3b3a5c"/><g fill="#ffd977">{win}</g><path d="M0 186h190v34H0z" fill="#4b5563"/><path d="M0 186h190v6H0z" fill="#7d8794"/><path d="M10 207h30M62 207h30M114 207h30" stroke="#d8dde4" stroke-width="3"/>
<path d="M104 20h9v168h-9z" fill="#8d8578"/><path d="M82 32h54v6H82z" fill="#6c6459"/><path d="M86 24h5v8h-5zM127 24h5v8h-5z" fill="#dfe9ee"/><path d="M88 25C60 40 30 44 0 42" fill="none" stroke="#11151d" stroke-width="2.500"/><path d="M129 25c22 30 10 90 22 130 4 14 8 26 2 33" fill="none" stroke="#11151d" stroke-width="3.500"/><path class="sprk" d="M152 166l5 13 12-7-6 13 13 4-14 4 3 11-12-8-10 8 2-12-13-3 13-5-4-12 9 7z" fill="#ffe14a" stroke="#ff9d2e" stroke-width="1.500"/><ellipse class="zone" cx="153" cy="191" rx="34" ry="8" fill="none" stroke="#ffd21f" stroke-width="2.500" stroke-dasharray="6 5"/>
<g class="gal"><path d="M76 184l2-30h12l2 30h-6l-2-20-2 20z" fill="#26304a"/><path d="M74 184h9v4H72zM85 184h8l2 4H85z" fill="#14181f"/><path d="M73 158c-1-19 2-28 7-31h8c5 3 7 13 7 31z" fill="#2f8a73"/><path d="M76 131c-5 6-5 13-4 21M92 131c5 6 5 13 4 21" fill="none" stroke="#24705d" stroke-width="5" stroke-linecap="round"/><path d="M81 121h6v7h-6z" fill="#d9a583"/><ellipse cx="84" cy="114" rx="6.500" ry="8" fill="#e6b593"/><path d="M77 116c-2-10 2-13 7-13s9 3 7 13c-1-5-3-7-7-7s-6 2-7 7z" fill="#c0392f"/></g>
<path d="M190 0h170v220H190z" fill="url(#ew)"/><path d="M186 0h8v220h-8z" fill="#8f8b86"/><path d="M194 190h166v30H194z" fill="#8a5a34"/><path d="M194 186h166v5H194z" fill="#f6ecd6"/>
<g class="lit"><circle cx="276" cy="44" r="70" fill="url(#el)"/></g><path d="M276 0v24" stroke="#4a4038" stroke-width="2"/><path d="M256 44c2-14 10-20 20-20s18 6 20 20z" fill="#b8453a"/><circle class="blb" cx="276" cy="47" r="7" fill="#fff6cf"/>
<path d="M204 72h48v66h-48z" fill="#e7eaee" stroke="#8c9aa6" stroke-width="2"/><path d="M210 79h36v16h-36z" fill="#26303c"/><text x="228" y="92" text-anchor="middle" font-size="11" font-weight="700" fill="#8ef0b0">04312</text><path d="M210 102h36v28h-36z" fill="#3a414d"/><path d="M214 106h6v9h-6zM236 106h6v9h-6z" fill="#2fb573"/><path class="lv2" d="M225 106h6v9h-6z" fill="#2fb573"/>
<path d="M300 76h46v112h-46z" fill="url(#ef)" stroke="#8b96a3" stroke-width="2"/><path d="M300 112h46" stroke="#8b96a3" stroke-width="2"/><path d="M306 92v14M306 120v24" stroke="#6b7683" stroke-width="3.500" stroke-linecap="round"/><path d="M326 84h12v10h-12z" fill="#d9553f"/><path d="M324 122h14v12h-14z" fill="#f2c94c"/>
<path d="M262 150h22v22h-22z" fill="#fff" stroke="#8c9aa6" stroke-width="2"/><circle cx="273" cy="161" r="7" fill="#e4e9ee" stroke="#aeb9c3"/><g class="plg"><path d="M300 176c-10 4-16 0-18-8" fill="none" stroke="#2b313b" stroke-width="3"/><path d="M267 155h13v12h-13z" fill="#2b313b"/></g><path class="red" d="M0 0h360v220H0z" fill="#e2483a"/>""")


def phone(msgs):
    """A telephone with the message itself; one message for each question."""
    return '<div class="phn">' + "".join(f'<div class="msg" data-m="{i}"><small>{E(a)}</small><p>{E(b)}</p></div>' for i, (a, b) in enumerate(msgs)) + "</div>"


def signs(*ks):
    return '<div class="sgn">' + "".join(f'<div class="msg" data-m="{i}"><svg viewBox="0 0 24 24" aria-hidden="true">{LINE[k]}</svg></div>' for i, k in enumerate(ks)) + "</div>"


TRY = {
    "lift": ("Ліфт зупинився. Упораєтеся?", "Натисніть поверх і поїхали. Це гра, нічого страшного.", lift_pic, [
        ("Світло зникло, ліфт став. Що зробите?", ["Натисну кнопку виклику", "Розсуну двері руками", "Пострибаю, раптом поїде"], 0, "Так! Диспетчер почує, що ви тут.", "Ні, це небезпечно: кабіна може рушити. Спершу кнопка виклику."),
        ("Ніхто не відповідає. А тепер?", ["Вилізу через щілину", "Подзвоню в Херсонліфт або 112"], 1, "Правильно. Скажіть адресу, під’їзд і скільки вас.", "Ні, самі не вилазьте. Дзвоніть у Херсонліфт, а не відповідають, то 112."),
        ("Допомога їде. Що робити в кабіні?", ["Сяду і спокійно почекаю", "Буду бити у двері ногами"], 0, "Саме так. Жарко? Розстебніться.", "Краще сядьте й чекайте: так безпечно.")]),
    "haz": ("Пахне газом. Упораєтеся?", "Виберіть, що зробити, і подивіться на кухню.", gas_pic, [
        ("На кухні запах газу. Що зробите першим?", ["Закрию кран на трубі", "Увімкну світло й подивлюся"], 0, "Так! Газ більше не йде.", "Ні! Від вимикача буває іскра. Світла не чіпайте, закрийте кран."),
        ("Кран закрито, а запах лишився.", ["Запалю сірник і перевірю", "Відчиню вікна"], 1, "Правильно. Запах виходить надвір.", "Ніколи! Жодного вогню. Відчиніть вікна."),
        ("Звідки дзвонити 104?", ["З кухні, поки провітрюється", "Знадвору, коли всі вийшли"], 1, "Саме так. Виведіть усіх і дзвоніть знадвору.", "Ні, спершу всі надвір, і вже звідти 104.")]),
    "teplo": ("Чи безпечно стоїть обігрівач?", "Виберіть, і кімната зміниться.", heat_pic, [
        ("Обігрівач стоїть біля штори. Що зробите?", ["Лишу, там тепліше", "Поставлю далі від штори й дивана"], 1, "Так! Тепер ніщо не загориться.", "Ні, штора може загорітися. Відсуньте його."),
        ("На ньому сохнуть шкарпетки.", ["Повішу їх на мотузку", "Хай сохнуть, так швидше"], 0, "Правильно. На обігрівачі нічого не сушимо.", "Ні, одяг загориться. Повісьте його окремо."),
        ("Ви йдете в магазин. А обігрівач?", ["Хай гріє, я швидко", "Вимкну"], 1, "Саме так. Без нагляду не лишаємо.", "Ні, навіть на хвилинку вимикайте.")]),
    "voda": ("Тече труба. Упораєтеся?", "Виберіть, що зробити, і подивіться на трубу.", water_pic, [
        ("Вода б’є з труби. Що першим?", ["Перекрию кран на трубі", "Буду витирати підлогу"], 0, "Так! Вода більше не тече.", "Води буде більше. Спершу перекрийте кран."),
        ("Калюжа дісталася розетки.", ["Вийму вилку мокрою рукою", "Вимкну автомат сухою рукою"], 1, "Правильно. Тепер струму у воді немає.", "Ні, може вдарити струмом. Вимкніть автомат сухою рукою."),
        ("Воду полагодили, а вона каламутна.", ["Зіллю першу воду", "Одразу наберу в чайник"], 0, "Саме так. А для пиття прокип’ятіть.", "Перша вода буває брудна. Злийте її.")]),
    "svitlo": ("А ви б упоралися?", "Виберіть, що зробити, і подивіться на картинку.", light_pic, [
        ("На землі лежить обірваний провід.", ["Відійду далі 8 метрів", "Відсуну його палицею"], 0, "Так! І заберіть дітей та тварин.", "Ні! Навіть палицею не можна. Відійдіть далі 8 метрів."),
        ("Вибило автомат біля лічильника.", ["Одразу підніму назад", "Спершу вийму все з розеток"], 1, "Правильно. Тоді підніміть його один раз сухою рукою.", "Спершу вийміть усе з розеток, інакше знову виб’є."),
        ("Світло блимає. Що з холодильником?", ["Вийму вилку з розетки", "Хай працює"], 0, "Саме так. Від стрибків напруги він може згоріти.", "Він може згоріти. Вийміть вилку.")]),
    "telefony": ("Який номер набрати?", "Чотири випадки. Виберіть номер.", lambda: signs("👃", "🚑", "🚒", "🆘"), [
        ("Пахне газом", ["101", "103", "104"], 2, "Так, 104. Дзвоніть знадвору.", "Газова служба це 104."),
        ("Людині стало погано", ["103", "102", "104"], 0, "Так, 103, швидка.", "Швидка це 103."),
        ("Горить сміття біля будинку", ["102", "101", "103"], 1, "Так, 101, пожежна.", "Пожежна це 101."),
        ("Біда, а номер забули", ["112", "Шукатиму в інтернеті"], 0, "Так, 112. Там викличуть кого треба.", "Дзвоніть 112, там викличуть кого треба.")]),
    "vyplaty": ("Це шахраї чи ні?", "Прочитайте повідомлення й виберіть.", lambda: phone([("Невідомий номер", "Вам нараховано 6 500 грн. Назвіть код із SMS, щоб отримати."), ("Повідомлення", "Для виплати спершу переказ 150 грн за оформлення."), ("Повідомлення", "Дія: підтвердьте виплату за посиланням.")]), [
        ("Просять код із SMS. Ваша дія?", ["Назву код", "Покладу слухавку"], 1, "Так! Код не кажемо нікому.", "Ні! З цим кодом заберуть гроші з картки."),
        ("Просять гроші наперед.", ["Не платитиму", "Заплачу, сума маленька"], 0, "Правильно. Держава не просить платити за виплату.", "Це шахраї. Держава не просить платити за виплату."),
        ("Дати дані за посиланням?", ["Відкрию посилання", "Зайду в Дію сам, без посилання"], 1, "Саме так. Посилання може бути підробкою.", "Не треба. Посилання може бути підробкою.")]),
    "robota": ("Справжня робота чи шахраї?", "Прочитайте повідомлення й виберіть.", lambda: phone([("Роботодавець", "Вас прийнято! Сплатіть 500 грн за оформлення."), ("Роботодавець", "Для зарплати потрібен CVV вашої картки."), ("Роботодавець", "Зараз прийде SMS. Продиктуйте код.")]), [
        ("Просять гроші за оформлення.", ["Відмовлюся", "Заплачу"], 0, "Так! Справжній роботодавець грошей не бере.", "Це шахраї. Справжній роботодавець грошей не бере."),
        ("Просять CVV, три цифри на картці.", ["Надішлю", "Не скажу"], 1, "Правильно. CVV не кажемо нікому.", "Ні! З CVV можуть забрати гроші."),
        ("Просять код із SMS.", ["Не скажу й закінчу розмову", "Продиктую"], 0, "Саме так.", "Ні! Код із SMS не кажемо нікому.")]),
    "oholoshennia": ("Чи можна йому вірити?", "Прочитайте повідомлення й виберіть.", lambda: phone([("Продавець", "Велосипед ваш, тільки спершу перекажіть 500 грн."), ("Покупець", "Беру! Продиктуйте код із SMS, і гроші прийдуть."), ("Незнайомець", "Напишіть свою адресу в оголошенні, так зручніше.")]), [
        ("Просить гроші наперед.", ["Спершу побачу річ", "Перекажу"], 0, "Так! Незнайомим наперед не платимо.", "Ризиковано. Незнайомим наперед не платимо."),
        ("Просить код із SMS.", ["Продиктую", "Не скажу"], 1, "Правильно. Щоб отримати гроші, код не потрібен.", "Ні! З цим кодом забирають гроші."),
        ("Писати адресу в оголошенні?", ["Ні, скажу лише тому, з ким домовився", "Так, хай бачать усі"], 0, "Саме так.", "Краще ні. Скажіть її лише тому, з ким домовилися.")]),
    "transport": ("Як доїхати безпечно?", "Виберіть відповідь.", lambda: signs("⚡", "🚕", "🛑"), [
        ("Тролейбуси стали: немає струму.", ["Поїду автобусом", "Чекатиму на зупинці"], 0, "Так! Автобусам струм не потрібен.", "Можна чекати довго. Автобусам струм не потрібен."),
        ("Бабусі важко ходити, треба в лікарню.", ["Хай їде автобусом", "Замовлю соціальне таксі"], 1, "Правильно. Воно безкоштовне, запис за 2 дні.", "Є соціальне таксі. Воно безкоштовне, запис за 2 дні."),
        ("Вийшли з автобуса, треба через дорогу.", ["Почекаю, поки він поїде", "Обійду його спереду"], 0, "Саме так: тоді видно всю дорогу. І лише переходом.", "Небезпечно: з-за автобуса вас не видно. Почекайте.")]),
}


def block(key):
    h, p, pic, qs = TRY[key]
    data = json.dumps([{"q": q, "a": a, "n": n, "y": y, "x": x} for q, a, n, y, x in qs], ensure_ascii=False).replace("<", "\\u003c")
    pad = '<div class="pad" role="group" aria-label="Поверхи">' + "".join(f'<button type="button" data-f="{n}">{n}</button>' for n in range(2, 10)) + "</div>" if key == "lift" else ""
    return (f'<section class="try t-{key}" id="hra" data-js hidden><h2>{E(h)}</h2><p>{E(p)}</p><div class="tr-c"><div class="tr-p" data-q="0">{pic()}</div><div class="tr-b"><div class="tr-d" aria-hidden="true">{"<i></i>" * len(qs)}</div>'
            f'<h3 aria-live="polite"></h3>{pad}<div class="tr-a"></div><p class="tr-f" aria-live="polite"></p><button type="button" class="btn tr-n" hidden>Далі</button></div></div><script type="application/json">{data}</script></section>\n')


CSS = """.tr-c{display:grid;overflow:hidden;border-radius:22px;border:3px solid var(--c2);background:color-mix(in srgb,var(--c2) 12%,var(--card))}.tr-p{position:relative;overflow:hidden;min-height:190px;background:linear-gradient(135deg,var(--c),var(--c2))}.tr-p>svg{display:block;width:100%;height:100%;max-height:330px}.tr-b{display:flex;flex-direction:column;justify-content:center;padding:14px 14px 18px}
.tr-b h3{margin:8px 0 12px;font-size:22px;line-height:1.25;text-wrap:balance}.tr-d{display:flex;justify-content:center;gap:8px}.tr-d i{width:30px;height:9px;border-radius:9px;background:color-mix(in srgb,var(--c2) 30%,var(--card))}.tr-d .now{background:#ffd21f}.tr-d .ok{background:#27a06e}.tr-d .no{background:#d9822b}
.tr-a{display:grid;gap:10px}.tr-a button{min-height:58px;padding:8px 14px;border:0;border-radius:16px;background:linear-gradient(135deg,#2368b4,#2d7fd0);color:#fff;font:inherit;font-size:19px;font-weight:700;line-height:1.25;text-wrap:balance;cursor:pointer;box-shadow:0 3px 0 #0003}.tr-a button:nth-child(2){background:linear-gradient(135deg,#7a3fa8,#9a5cc8)}.tr-a button:nth-child(3){background:linear-gradient(135deg,#a8481a,#c05f26)}.tr-a button:active{transform:translateY(2px);box-shadow:none}
.tr-a .ok{background:#1f7a4d!important}.tr-a .no{background:#b4531a!important}.tr-a .x{opacity:.4}.tr-f{margin:12px 0 0!important;font-size:19px;line-height:1.35;text-wrap:balance}.tr-f:empty{display:none}.tr-n{align-self:center;margin-top:12px;min-width:150px;border:0}@media(min-width:700px){.tr-c{grid-template-columns:1fr 1fr}.tr-p{min-height:330px}}
.red{opacity:0;pointer-events:none}.bad .red{animation:rd .9s}@keyframes rd{30%{opacity:.5}}.tr-p svg *{transition:opacity .7s,transform .9s}
.msg{display:none}[data-q="0"] [data-m="0"],[data-q="1"] [data-m="1"],[data-q="2"] [data-m="2"],[data-q="3"] [data-m="3"]{display:block}
.phn,.sgn{display:grid;place-items:center;height:100%;min-height:190px;padding:18px}.phn{align-items:end;padding-bottom:0}.phn .msg{width:min(250px,86%);min-height:160px;padding:34px 16px 18px;border:9px solid #11151d;border-bottom:0;border-radius:32px 32px 0 0;background:linear-gradient(#dfeaf8,#f7fafd);color:#17202e;text-align:left;position:relative}.phn .msg::before{content:"";position:absolute;top:9px;left:50%;width:64px;height:9px;margin-left:-32px;border-radius:9px;background:#11151d}.phn small{display:block;font-size:15px;font-weight:700;color:#3f5570;text-align:center}.phn p{margin:8px 0 0!important;padding:11px 13px;border-radius:5px 17px 17px 17px;background:#fff;color:#17202e;font-size:18px;line-height:1.3;box-shadow:0 2px 6px #0002}
.sgn .msg svg{width:128px;height:128px;fill:#ffffff2b;stroke:#fff;stroke-width:1.500;stroke-linecap:round;stroke-linejoin:round;filter:drop-shadow(0 5px 8px #0004)}@media (prefers-reduced-motion:no-preference){.msg{animation:up .3s ease-out}.ok .sgn svg{animation:hop .5s}.bad .sgn svg,.bad .phn .msg{animation:shk .4s}}@keyframes hop{40%{transform:scale(1.14)}}@keyframes shk{25%{transform:translateX(-7px)}75%{transform:translateX(7px)}}
"""
CSS_OF = {
    "svitlo": """.tr-p .gal{transform:translate(38px,0)}.tr-p.s1 .gal{transform:translate(-52px,0)}.zone{opacity:0}.s1 .zone{opacity:1}[data-q="1"]:not(.s2) .lv2{transform:translateY(13px);fill:#d23c2e}[data-q="1"]:not(.s2) :is(.lit,.blb){opacity:.06}.s3 .plg{transform:translate(0,22px)}@media (prefers-reduced-motion:no-preference){.sprk{animation:bl .7s steps(2) infinite}[data-q="2"]:not(.s3):not(.done) .lit{animation:bl .45s steps(3) infinite}}@keyframes bl{50%{opacity:.15}}""",
    "lift": """.pad{display:grid;grid-template-columns:repeat(4,minmax(0,58px));justify-content:center;gap:10px}.pad button{width:100%;padding:0;aspect-ratio:1;border-radius:50%;border:4px solid #a7b1be;background:radial-gradient(circle at 35% 30%,#fff,#cfd7e0);color:#1b2433;font:inherit;font-size:24px;font-weight:700;cursor:pointer}.pad .on{border-color:#ff8a3c;background:#fff0d8}.pad[hidden]+.tr-a{margin-top:0}
.tr-p .flo{transition:transform var(--t,2s) cubic-bezier(.35,0,.5,1)}.dk{opacity:0}.ph,.sos1{opacity:0}.sos1{opacity:1}.stop .dk{opacity:.66}.stop .lmp,.stop .cl{opacity:.12}.stop.cal .ph{opacity:1}@media (prefers-reduced-motion:no-preference){.stop .sos1{animation:bl 1s infinite}.stop.bad .cab{animation:shk .35s 2}}@keyframes bl{50%{opacity:.25}}""",
    "haz": """.vlv{transform-box:fill-box;transform-origin:50% 50%}.tr-p .vlv{transform:rotate(90deg)}.s1 .vlv{transform:none}.hz{opacity:1}.s1 .hz{opacity:.65}.s2 .hz{opacity:0;transform:translate(150px,-30px)}.tr-p .hz{transition:opacity 2s,transform 2.500s}.wl,.wr{transform-box:fill-box}.wl{transform-origin:0 50%}.wr{transform-origin:100% 50%}.s2 .wl,.s2 .wr{transform:scaleX(.28)}.spk{opacity:0}.bad[data-q="0"] .spk{animation:rd 1s}@media (prefers-reduced-motion:no-preference){.hz ellipse{animation:hzm 5s ease-in-out infinite alternate}.hz ellipse:nth-child(2){animation-delay:-2s}}@keyframes hzm{to{transform:translate(16px,-10px)}}""",
    "teplo": """.tr-p .ht{transform:translate(52px,6px)}.tr-p.s1 .ht{transform:translate(148px,16px)}.sock2{opacity:0}.s2 .sock1{opacity:0}.s2 .sock2{opacity:1}.s3 .gl{opacity:0}.s3 .led{opacity:.15}.smk{opacity:0}.bad:not([data-q="2"]) .smk{animation:rd 1.600s}@media (prefers-reduced-motion:no-preference){.gl{animation:bl2 2.500s ease-in-out infinite alternate}.sn{animation:snw 4s linear infinite alternate}}.s3 .gl{animation:none}@keyframes bl2{from{opacity:.65}}@keyframes snw{to{transform:translateY(7px)}}""",
    "voda": """.v2{transform-box:fill-box;transform-origin:50% 50%}.tr-p .v2{transform:rotate(90deg)}.s1 .v2{transform:none}.s1 .lk{opacity:0}.zap{opacity:0}[data-q="1"]:not(.s2) .zap{opacity:1}.lev{fill:#2fb573}.s2 .lev{transform:translateY(13px);fill:#d23c2e}.jet{opacity:0}[data-q="2"] .jet{opacity:1}[data-q="2"] .pud{opacity:0}.s3 .jet{stroke:#4aa8ea}@media (prefers-reduced-motion:no-preference){.lk path{animation:lk .5s linear infinite}}@keyframes lk{to{stroke-dashoffset:-23}}""",
}

JS = """(function(){var S=document.getElementById('hra');if(!S)return;var $=function(q){return S.querySelector(q)},Q=JSON.parse($('script').textContent),P=$('.tr-p'),A=$('.tr-a'),F=$('.tr-f'),N=$('.tr-n'),H=$('h3'),D=S.querySelectorAll('.tr-d i'),pad=$('.pad'),flo=$('.flo'),fn=$('.fn'),i=0,good=0,fl=1,tm=[];
function go(a,b,s){if(!flo)return;flo.style.setProperty('--t',s+'s');flo.style.transform='translateY('+(b-1)*150+'px)';var n=Math.abs(Math.ceil(b)-a);for(var k=1;k<=n;k++)(function(k){tm.push(setTimeout(function(){fn.textContent=a+(b>a?k:-k)},s*1000*k/(n+.3)))})(k)}
function ask(){var q=Q[i];P.dataset.q=i;P.classList.remove('ok','bad');D.forEach(function(d,j){d.classList.toggle('now',j==i)});H.textContent=q.q;F.textContent='';N.hidden=true;A.textContent='';q.a.forEach(function(t,j){var b=document.createElement('button');b.type='button';b.textContent=t;b.onclick=function(){hit(j)};A.append(b)})}
function hit(j){var q=Q[i],y=j==q.n;good+=y;P.classList.remove('ok','bad');void P.offsetWidth;P.classList.add(y?'ok':'bad');setTimeout(function(){P.classList.add('s'+(i+1))},y?0:1100);if(flo&&i==1)P.classList.add('cal');D[i].className=y?'ok':'no';
[].forEach.call(A.children,function(b,k){b.disabled=true;b.className=k==q.n?'ok':k==j?'no':'x'});F.textContent=q[y?'y':'x'];N.textContent=i<Q.length-1?'Далі':'Готово';N.hidden=false;N.focus({preventScroll:true})}
function end(){A.textContent='';F.textContent='';P.classList.remove('ok','bad');P.classList.add('done');
H.textContent=(flo?'Світло є, ліфт поїхав! ':'')+(good==Q.length?'Усе правильно! Ви впораєтеся.':'Правильно '+good+' з '+Q.length+'. Тепер ви знаєте більше.');N.textContent='Ще раз';N.hidden=false;if(flo){P.classList.remove('stop','cal');go(Math.ceil(fl),Math.ceil(fl),2)}}
function start(){i=0;good=0;tm.forEach(clearTimeout);tm=[];P.className='tr-p';P.dataset.q=0;D.forEach(function(d){d.className=''});if(!pad)return ask();A.textContent=F.textContent='';N.hidden=true;H.textContent='На який поверх?';pad.hidden=false;[].forEach.call(pad.children,function(b){b.className=''});fl=1;fn.textContent=1;go(1,1,1)}
N.onclick=function(){if(N.textContent=='Ще раз')return start();i++;i<Q.length?ask():end()};
if(pad)pad.onclick=function(e){var b=e.target.closest('button');if(!b||pad.dataset.b)return;var t=+b.dataset.f,s=Math.min(1+t*.35,3.5);b.className='on';pad.dataset.b=1;H.textContent='Їдемо на '+t+' поверх';fl=t-.55;go(1,fl,s);setTimeout(function(){P.classList.add('stop')},s*1000);setTimeout(function(){delete pad.dataset.b;pad.hidden=true;ask()},s*1000+900)};
start()})();"""

# ---------- the voltage: a slider and four things of the house that answer ----------
VOLT = """<div data-js hidden class="vlt" data-z="1"><p class="vn"><b id="vv">230</b> вольт</p><input type="range" id="vr" min="150" max="280" value="230" step="1" aria-label="Напруга, вольти"><p class="vs" id="vs" aria-live="polite"></p>
<div class="g2 w4">%s</div></div>""" % "".join(f'<div class="box" data-t="{k}"><span class="ico">{i}</span><b>{n}</b><small></small></div>' for k, i, n in (("lamp", "💡", "Лампа"), ("tel", "📱", "Телефон"), ("fr", "🧊", "Холодильник"), ("tv", "📺", "Телевізор")))
VOLT_CSS = """.vlt{padding:16px 14px;border-radius:22px;border:3px solid var(--c2);background:color-mix(in srgb,var(--c2) 12%,var(--card))}.vn{margin:0;font-size:22px}.vn b{font-size:54px;line-height:1.1;font-variant-numeric:tabular-nums}.vlt input{width:100%;height:44px;margin:8px 0;appearance:none;-webkit-appearance:none;background:linear-gradient(90deg,#c8372b 0 31%,#e0a21f 31% 44%,#27a06e 44% 79%,#c8372b 79%) 50%/100% 16px no-repeat;border-radius:16px;cursor:pointer}.vlt input::-webkit-slider-thumb{-webkit-appearance:none;width:42px;height:42px;border-radius:50%;background:#fff;border:6px solid #16181f;box-shadow:0 2px 6px #0006}.vlt input::-moz-range-thumb{width:32px;height:32px;border-radius:50%;background:#fff;border:6px solid #16181f}
.vs{margin:4px 0 12px!important;font-size:21px;font-weight:700;text-wrap:balance}.vlt .g2 .box{transition:background .3s,border-color .3s;background:color-mix(in srgb,#27a06e 24%,var(--card))!important;border-color:#27a06e!important;--c:#1a7a52;--c2:#27a06e}.vlt .g2 .off{background:color-mix(in srgb,#c8372b 22%,var(--card))!important;border-color:#c8372b!important;--c:#a82b20;--c2:#d4493b}.vlt .box small{font-weight:700;color:var(--ink)}.big .vlt .box{padding-inline:2px}.big .vlt .box b{font-size:15.500px}"""
VOLT_JS = """(function(){var r=document.getElementById('vr');if(!r)return;var T=document.getElementById('volt4');T.hidden=true;function f(){var v=+r.value,z=v<190?0:v<207?1:v<=253?2:3;document.getElementById('vv').textContent=v;document.getElementById('vs').textContent=['Замало. Вимкніть усе, що з мотором','Слабкувато. Холодильник краще вимкнути','Норма. Вмикайте все','Забагато! Вийміть техніку з розеток'][z];
var ok={lamp:z<3,tel:z==1||z==2,fr:z==2,tv:z==2};document.querySelectorAll('.vlt [data-t]').forEach(function(b){var y=ok[b.dataset.t];b.classList.toggle('off',!y);b.querySelector('small').textContent=y?(z<2&&b.dataset.t=='lamp'?'світить слабко':'можна'):z<2&&b.dataset.t!='fr'||z==1?'краще вимкнути':'вимкніть'})}r.oninput=f;f()})();"""
