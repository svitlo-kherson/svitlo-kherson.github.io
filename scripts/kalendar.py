"""«Календар господаря» (31.12.2026, the owner: «перекидной календарь с советами хозяйки, хозяину, посевной календарь и полезности в быту»).
A wall calendar one can flip: a leaf for every day of any year — a tip for her, a tip for him, the garden, a useful thing — and below it what to sow, month by month.

scripts/kalendar.txt   all the words; which day gets which tip is worked out here (plan), the same for every year, nothing to refill
kalendar.html          the page: today's leaf is written into it, so it reads without JavaScript; the script turns the leaves with kalendar.json
index.html             one tip of the day in the card «Сьогодні» (tip_today, drawn by misto.today_card)
The sun and the moon are computed (finds.py), in the page by the same formulas. save.sh runs this file once a day.

  python scripts/kalendar.py [2027-03-20]"""
import datetime
import html
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import city_look as look  # noqa: E402
import finds  # noqa: E402
import misto  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
E = html.escape
NAME = "Календар господаря"
GAP = 40                                        # days before a tip may come again (test_kalendar.py)
MON = ["січень", "лютий", "березень", "квітень", "травень", "червень", "липень", "серпень", "вересень", "жовтень", "листопад", "грудень"]
GEN = finds.MONTHS
WD = ["понеділок", "вівторок", "середа", "четвер", "п’ятниця", "субота", "неділя"]
SEAS = {"w": (12, 1, 2), "s": (3, 4, 5), "u": (6, 7, 8), "a": (9, 10, 11)}
KIND = [("h", "Порада господині"), ("m", "Порада господарю"), ("g", "Город, сад, балкон"), ("p", "Корисно в побуті")]
ICO = {"h": '<path d="M4 11h16v5a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5zM2 11h20M9 7c0-2 2-2 2-4M14 7c0-2 2-2 2-4"/>', "m": look.LINE["🔧"],
       "g": '<path d="M12 21v-9M12 12C12 7 8 5 3 5c0 5 3 8 9 7zM12 14c0-4 3-6 9-6 0 5-3 7-9 6z"/>', "p": look.LINE["💡"]}
# the photo of the month: the numbers of finds.json's files, looked at by eye; the author and the licence are shown under the picture
PICS = json.loads((ROOT / "scripts" / "kalendar_pics.json").read_text(encoding="utf-8"))


def texts():
    """{"h": [(text, months)], "m":…, "p":…, "g": {"1.1": [text]}, "c": [[name, seedlings, ground, harvest, tip]]}"""
    out, k = {"h": [], "m": [], "p": [], "g": {}, "c": []}, None
    for s in (ROOT / "scripts" / "kalendar.txt").read_text(encoding="utf-8").splitlines():
        if s.startswith("## "):
            k = s[3]
        elif s and s[0] != "#":
            if k == "g":
                w, t = s.split(" ", 1)
                out["g"].setdefault(w, []).append(t)
            elif k == "c":
                n, *r, t = [x.strip() for x in s.split("|")]
                out["c"].append([n, *map(spans, r), t])
            else:
                t, _, w = s.partition("|")
                out[k].append((t, tuple(map(int, w.split(","))) if w[:1].isdigit() else tuple(m for c in w for m in SEAS[c])))
    return out


def spans(s):
    """«3.1–4.1, 6.2–7.1» → the half-months 0…23."""
    n = lambda x: (int(x.split(".")[0]) - 1) * 2 + int(x.split(".")[1]) - 1  # noqa: E731
    out = []
    for r in re.findall(r"[\d.]+–[\d.]+", s):
        a, b = map(n, r.split("–"))
        out += range(a, b + 1)
    return out


def days():
    d = datetime.date(2028, 1, 1)               # a leap year: 29 February has its leaf too
    return [d + datetime.timedelta(days=i) for i in range(366)]


def plan(items):
    """The number of the tip for each of the 366 days: the one not seen for the longest time, the season's own ones first. Two turns, so December knows what January says."""
    last, out = {}, []
    for turn in (0, 1):
        out = []
        for i, d in enumerate(days()):
            t = turn * 366 + i
            soon = set(out[:max(0, i + GAP - 366)])      # what January says next
            can = [n for n, (_, ms) in enumerate(items) if (not ms or d.month in ms) and n not in soon]
            n = max(can, key=lambda n: (min(t - last.get(n, t - 200 - (n * 37) % 100), 300) + (45 if items[n][1] else 0) if t - last.get(n, -999) >= GAP else t - last[n] - 1000, -n))
            last[n] = t
            out.append(n)
    return out


def data():
    t, p = texts(), {}
    for k in "hmp":
        p[k] = plan(t[k])
    return {"h": [x for x, _ in t["h"]], "m": [x for x, _ in t["m"]], "p": [x for x, _ in t["p"]], "g": t["g"], "d": p, "pic": [[E(x["t"]), E(x["a"]), x["l"], x["u"]] for x in PICS]}


def leaf(d, dat):
    """[(kind, title, text)] of the day."""
    i = (datetime.date(2028, d.month, d.day) - datetime.date(2028, 1, 1)).days
    g = dat["g"][f"{d.month}.{1 if d.day < 16 else 2}"]
    return [(k, n, g[(d.day - 1) % 15 % len(g)] if k == "g" else dat[k][dat["d"][k][i]]) for k, n in KIND]


def sun(d):
    """Sunrise and sunset in Kherson by the clock."""
    n = (d - datetime.date(2000, 1, 1)).days
    g, q = math.radians((357.529 + 0.98560028 * n) % 360), (280.459 + 0.98564736 * n) % 360
    lon = math.radians(q + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g))
    ra = math.degrees(math.atan2(math.cos(math.radians(23.439)) * math.sin(lon), math.cos(lon)))
    eot = ((q - ra + 180) % 360 - 180) * 4
    tz = datetime.datetime(d.year, d.month, d.day, 12, tzinfo=finds.KYIV).utcoffset().seconds / 60
    noon, half = 720 + tz - 32.62 * 4 - eot, finds.day_minutes(d) / 2
    f = lambda m: f"{int(m + .5) // 60}:{int(m + .5) % 60:02d}"  # noqa: E731
    return f(noon - half), f(noon + half)


def moon(d):
    """(0…7: which picture, the words, the folk saying for the garden)"""
    k = math.floor((d - datetime.date(2000, 1, 6)).days / 29.530588861) - 2
    ph = [(finds._phase(k + i / 2).date(), i % 2) for i in range(8)]
    a = max((x for x in ph if x[0] <= d), key=lambda x: x[0])
    b = min((x for x in ph if x[0] > d), key=lambda x: x[0])
    if a[0] == d:
        return (4, "Повний місяць") if a[1] else (0, "Новий місяць")
    q = (d - a[0]).days / (b[0] - a[0]).days
    n = 1 + (q > .38) + (q > .62)
    return (n + 4, "Місяць спадає") if a[1] else (n, "Місяць росте")


FOLK = {"Місяць росте": "сіють те, що росте над землею: зелень, огірки, помідори", "Місяць спадає": "сіють те, що росте в землі: моркву, буряк, картоплю, цибулю",
        "Повний місяць": "не сіють і не пересаджують, рослинам дають спокій", "Новий місяць": "не сіють і не пересаджують, рослинам дають спокій"}


CSS = """
.k-kalendar{--c:#8a3b2e;--c2:#b8584a;--pap:#fffdf7;--pi:#1d1a16;--pm:#5d564b;--pl:#e4dccb;--red:#b3261e}
.cal{position:relative;max-width:560px;margin:30px auto 0;perspective:1800px;touch-action:pan-y}
.cal::before,.cal::after{content:"";position:absolute;left:10px;right:10px;bottom:-7px;height:30px;border-radius:0 0 14px 14px;background:#e9e1d0;border:1px solid #cfc5b0;z-index:-1}.cal::after{left:20px;right:20px;bottom:-13px;background:#d9d0bd;z-index:-2}
.leaf{position:relative;background:var(--pap);color:var(--pi);border-radius:14px;border:1px solid #cfc5b0;box-shadow:0 10px 26px #0003;overflow:hidden;transform-origin:50% 0;backface-visibility:hidden}
.leaf.gone{position:absolute;inset:0;z-index:3;pointer-events:none}
.rings{position:absolute;z-index:4;left:0;right:0;top:-15px;display:flex;justify-content:space-around;padding:0 9%;pointer-events:none}.rings i{width:9px;height:34px;border-radius:6px;background:linear-gradient(90deg,#6f757e,#e8ebef 45%,#7b818a);box-shadow:0 2px 3px #0004}
.leaf .ph{position:relative;aspect-ratio:16/9;background:#cfd8df}.leaf .ph img{display:block;width:100%;height:100%;object-fit:cover}
.leaf .mo{position:absolute;left:0;right:0;bottom:0;padding:34px 12px 8px;color:#fff;font-weight:700;font-size:22px;letter-spacing:.06em;text-transform:uppercase;background:linear-gradient(#0000,#000b)}
.leaf .dn{font-size:112px;line-height:.95;font-weight:700;margin:12px 0 0;font-variant-numeric:lining-nums}.leaf .wd{font-size:23px;font-weight:700;margin:4px 0 0}.leaf.su .dn,.leaf.su .wd{color:var(--red)}
.sky2{display:grid;grid-template-columns:1fr 1fr;gap:0;margin:12px 14px 0;padding:10px 0;border:solid var(--pl);border-width:2px 0}.sky2>div{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:3px;font-size:16.5px;line-height:1.25;color:var(--pm)}.sky2>div+div{border-left:2px solid var(--pl)}.sky2 b{color:var(--pi)}.sky2 svg{width:30px;height:30px}
.tip{padding:14px 18px 0}.tip h3{display:flex;align-items:center;justify-content:center;gap:9px;margin:0 0 5px;font-size:18px;color:var(--c)}.tip h3 svg{width:23px;height:23px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round;flex:none}.tip p{margin:0;font-size:19px;line-height:1.42;text-wrap:pretty}.tip+.tip{margin-top:14px;border-top:1px dashed #cfc5b0}
.leaf{padding-bottom:16px}.folk{margin:14px 14px 0;padding:10px 12px;border-radius:12px;background:#f3ecdc;color:var(--pm);font-size:16.5px;line-height:1.35}
.kn{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;max-width:560px;margin:14px auto 0}.kn button,.kn2 button,.vb button,.vh button,.kv{min-height:54px;padding:6px 4px;border-radius:14px;border:2px solid var(--line);background:var(--card);color:var(--ink);font:inherit;font-weight:700;font-size:17px;cursor:pointer}.kn button:last-child{background:linear-gradient(135deg,var(--c),var(--c2));border-color:transparent;color:#fff}
.kn2{display:grid;grid-template-columns:1fr;gap:8px;max-width:560px;margin:28px auto 0}.src2{font-size:15px;color:var(--mute);margin:12px 0 0}
.kv{display:flex;align-items:center;justify-content:center;max-width:560px;margin:8px auto 0;text-decoration:none}.kv[hidden]{display:none}#vichnyi{scroll-margin-top:84px}
.vc{max-width:560px;margin:12px auto 0;padding:16px 12px;border:2px solid var(--line);border-radius:18px;background:var(--card)}.vs{display:grid;grid-template-columns:minmax(0,3fr) minmax(0,5fr) minmax(0,4fr);gap:8px}.vs label{display:grid;gap:4px;font-size:16px;color:var(--mute)}
.vs select,.vs input{width:100%;min-height:54px;padding:4px;border-radius:12px;border:2px solid var(--line);background:var(--bg);color:var(--ink);font:inherit;font-weight:700;font-size:18px;text-align:center;text-align-last:center}
.va span{white-space:pre-line}.va{display:grid;gap:2px;margin:14px 0;padding:14px 10px;border-radius:14px;background:#fffdf7;color:#1d1a16;border:1px solid #cfc5b0;font-size:18px;line-height:1.35}.va strong{font-size:38px;line-height:1.15;color:#8a3b2e;overflow-wrap:normal}.va strong.su{color:#b3261e}
.vh{display:grid;grid-template-columns:54px 1fr 54px;align-items:center;gap:8px}.vh button{font-size:26px;background:var(--bg)}.vh b{font-size:20px}.vh b::first-letter{text-transform:uppercase}
.vg{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:4px;margin:10px 0 12px}.vg span{font-size:16px;color:var(--mute);line-height:1.8}.vg button{min-height:44px;padding:0;border:2px solid transparent;border-radius:12px;background:var(--bg);color:var(--ink);font:inherit;font-weight:600;font-size:18px;cursor:pointer}.vg .we{color:#b3261e}:root[data-theme=dark] .vg .we{color:#ff9a8d}@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .vg .we{color:#ff9a8d}}.vg .td{border-color:var(--c2)}.vg button[aria-pressed=true]{background:linear-gradient(135deg,var(--c),var(--c2));color:#fff!important}
.vb{display:grid;grid-template-columns:1fr 1fr;gap:8px}.vb button{background:var(--bg)}.vb button:only-child,.vb button[hidden]+button{grid-column:1/-1}.vb.one{grid-template-columns:1fr}.big .vs{grid-template-columns:1fr 1fr}.big .vs label:last-child{grid-column:1/-1}.big .vg button{font-size:16px}.big .va strong{font-size:32px}
.ms{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:7px;margin:12px 0}.ms .chip{border-radius:12px;padding:6px 2px;font-size:16px}@media(min-width:700px){.ms{grid-template-columns:repeat(6,minmax(0,1fr))}}
.big .ms .chip{font-size:14px}.big .kn button{font-size:13.5px}.big .leaf .dn{font-size:92px}
#gar .box{gap:3px;padding:14px 6px}#gar .box strong{font-size:27px;line-height:1.2}#gar .box small{text-wrap:balance}
.crop{padding:12px 10px 13px;margin:9px 0}.crop h3{margin:0 0 2px;font-size:19px}.crop p{font-size:17px;line-height:1.35}.crop .do{font-weight:700;color:var(--c)}:root[data-theme=dark] .crop .do{color:#f0a596}@media (prefers-color-scheme:dark){:root:not([data-theme=light]) .crop .do{color:#f0a596}}
.yr{display:grid;grid-template-columns:repeat(24,1fr);gap:0;height:12px;margin:9px 0 0;border-radius:6px;overflow:hidden;background:var(--bg)}.yr i{border-right:1px solid var(--card)}.yr .r{background:#7a62c9}.yr .g{background:#2f8a4d}.yr .z{background:#d08a1e}
.yl{display:grid;grid-template-columns:repeat(12,1fr);font-size:12.5px;color:var(--mute);margin-top:2px;line-height:1.2}.lg{display:flex;flex-wrap:wrap;justify-content:center;gap:4px 16px;font-size:16px;margin:8px 0 0!important}.lg i{display:inline-block;width:14px;height:14px;border-radius:4px;margin-right:6px;vertical-align:-1px}
@media (prefers-reduced-motion:no-preference){.leaf.gone{animation:flip .62s cubic-bezier(.45,.05,.6,1) forwards}.leaf.back{animation:flip .62s cubic-bezier(.3,.6,.4,1) reverse both;z-index:3}}
@keyframes flip{to{transform:rotateX(-112deg);box-shadow:0 60px 40px #0002}}
"""

JS = r"""(function(){var C=document.getElementById('cal'),L=C.querySelector('.leaf'),D=null,Z='Europe/Kyiv',R=Math.PI/180,
M=__MON__,G=__GEN__,W=['неділя','понеділок','вівторок','середа','четвер','п’ятниця','субота'],F=__FOLK__,DAY=864e5,
now=function(){return Date.parse(new Intl.DateTimeFormat('en-CA',{timeZone:Z}).format(new Date())+'T12:00Z')},T=now(),cur=T,busy=0,
$=function(e,q){return e.querySelector(q)},
hm=function(m){m=Math.floor(m+.5);return Math.floor(m/60)+':'+('0'+m%60).slice(-2)};
function sun(t){var n=Math.floor((t-Date.UTC(2000,0,1))/DAY),g=(357.529+.98560028*n)%360*R,q=(280.459+.98564736*n)%360,l=(q+1.915*Math.sin(g)+.02*Math.sin(2*g))*R,e=23.439*R,
ra=Math.atan2(Math.cos(e)*Math.sin(l),Math.cos(l))/R,eq=(((q-ra+180)%360+360)%360-180)*4,d=Math.asin(Math.sin(e)*Math.sin(l)),p=46.64*R,
c=(Math.sin(-.833*R)-Math.sin(p)*Math.sin(d))/(Math.cos(p)*Math.cos(d)),h=Math.round(Math.acos(c)/R*8)/2,
tz=(+new Intl.DateTimeFormat('en-GB',{timeZone:Z,hour:'2-digit',hourCycle:'h23'}).format(t)-12)*60,n0=720+tz-32.62*4-eq;return[hm(n0-h),hm(n0+h)]}
function ph(k){var t=k/1236.85,s=(2.5534+29.1053567*k)*R,m=(201.5643+385.81693528*k)*R,f=(160.7108+390.67050284*k)*R,w=k%1==0,S=Math.sin,
j=2451550.09766+29.530588861*k+.00015437*t*t+(w?-.4072:-.40614)*S(m)+(w?.17241:.17302)*S(s)+(w?.01608:.01614)*S(2*m)+(w?.01039:.01043)*S(2*f)+.0074*S(m-s)-.0051*S(m+s)+.0021*S(2*s);
return Date.parse(new Intl.DateTimeFormat('en-CA',{timeZone:Z}).format(new Date(Date.UTC(2000,0,1,12)+(j-2451545)*DAY-7e4))+'T12:00Z')}
function moon(t){var k=Math.floor((t-Date.UTC(2000,0,6,12))/DAY/29.530588861)-2,a,b,A;for(var i=0;i<8;i++){var x=ph(k+i/2);if(x<=t){a=x;A=i%2}else{b=x;break}}
if(a==t)return A?[4,'Повний місяць']:[0,'Новий місяць'];var q=(t-a)/(b-a),n=1+(q>.38)+(q>.62);return A?[n+4,'Місяць спадає']:[n,'Місяць росте']}
function mp(n){var a=[0,.25,.5,.75,1,.75,.5,.25][n],x=Math.abs(1-2*a)*11,r=n>0&&n<4,o='<circle cx="15" cy="15" r="11" fill="#5b6472"/>';if(n==0)return o;if(n==4)return'<circle cx="15" cy="15" r="11" fill="#f0c95a" stroke="#b98f22"/>';
return o+'<path d="M15 4A11 11 0 0 '+(r?1:0)+' 15 26A'+x+' 11 0 0 '+((a>.5)==r?1:0)+' 15 4z" fill="#f0c95a"/>'}
function fill(e,t){var d=new Date(t),m=d.getUTCMonth(),n=d.getUTCDate(),i=Math.round((Date.UTC(2028,m,n)-Date.UTC(2028,0,1))/DAY),s=sun(t),o=moon(t),g=D.g[(m+1)+'.'+(n<16?1:2)],im=$(e,'img'),p=D.pic[m];
e.classList.toggle('su',d.getUTCDay()==0);if(im.getAttribute('src')!='img/kal/'+(m+1)+'.jpg')im.src='img/kal/'+(m+1)+'.jpg';im.alt=p[0];$(e,'.mo').textContent=M[m]+' '+d.getUTCFullYear();$(e,'.dn').textContent=n;$(e,'.wd').textContent=W[d.getUTCDay()];
$(e,'.sn').textContent=s[0]+' – '+s[1];$(e,'.mn').textContent=o[1].replace(/ ?місяць ?/i,'').toLowerCase();$(e,'.mp').innerHTML=mp(o[0]);$(e,'.folk').textContent='За народною прикметою: '+F[o[1]]+'.';$(e,'.folk').hidden=m==11||m==0;
['h','m','p'].forEach(function(k){$(e,'.t-'+k+' p').textContent=D[k][D.d[k][i]]});$(e,'.t-g p').textContent=g[(n-1)%15%g.length]}
function cap(){var p=D.pic[new Date(cur).getUTCMonth()],a=document.createElement('a');a.href=p[3];a.textContent=p[1]+', '+p[2];var s=document.getElementById('kpic');s.innerHTML='Фото: '+p[0]+'. ';s.append(a);
var l=document.querySelectorAll('.kn button');l[1].disabled=cur==T;l[1].style.opacity=cur==T?.5:1}
function go(t){if(!D||busy||t==cur)return;var f=t>cur,o=L.cloneNode(true),q=matchMedia('(prefers-reduced-motion:reduce)').matches;cur=t;
if(q){fill(L,t);cap();return}busy=1;if(f){o.classList.add('gone');C.append(o);fill(L,t)}else{o.style.cssText='position:absolute;inset:0;pointer-events:none';C.insertBefore(o,L);fill(L,t);L.classList.add('back')}cap();
setTimeout(function(){o.remove();L.classList.remove('back');busy=0},620)}
var K=document.querySelectorAll('.kn button');K[0].onclick=function(){go(cur-DAY)};K[1].onclick=function(){go(T)};K[2].onclick=function(){go(cur+DAY)};
var x0=null,y0;C.addEventListener('touchstart',function(e){x0=e.touches[0].clientX;y0=e.touches[0].clientY},{passive:true});C.addEventListener('touchend',function(e){if(x0===null)return;var a=e.changedTouches[0],x=a.clientX-x0,y=a.clientY-y0;x0=null;if(Math.abs(x)>50&&Math.abs(x)>1.6*Math.abs(y))go(cur+(x<0?DAY:-DAY))},{passive:true});
addEventListener('keydown',function(e){if(/INPUT|TEXTAREA/.test(e.target.tagName))return;if(e.key=='ArrowRight')go(cur+DAY);if(e.key=='ArrowLeft')go(cur-DAY)});
/* the perpetual calendar: any date of 1800-2200 (Gregorian) and its day of the week; it needs nothing from the network */
(function(){var I=function(i){return document.getElementById(i)},A=1800,Z9=2200,now0=new Date(T),y=now0.getUTCFullYear(),m=now0.getUTCMonth(),d=now0.getUTCDate(),U=function(a,b,c){return Date.UTC(a,b,c,12)},
pl=function(n,a,b,c){var x=n%100,z=n%10;return x>10&&x<20?c:z==1?a:z>1&&z<5?b:c},sp=function(n){return String(n).replace(/\B(?=(\d{3})+$)/g,'\u00a0')},len=function(){return new Date(U(y,m+1,0)).getUTCDate()};
function draw(){var n=len(),i,t,w,q=I('vg'),s='',t0=new Date(T);d=Math.min(d,n);if(I('vd').options.length!=n){for(i=1;i<=n;i++)s+='<option>'+i+'</option>';I('vd').innerHTML=s}I('vd').value=d;I('vm').value=m;if(document.activeElement!=I('vy')||+I('vy').value!=y)I('vy').value=y;
t=U(y,m,d);w=new Date(t).getUTCDay();var k=Math.round((t-T)/DAY),a=k<0?[y,m,d]:[t0.getUTCFullYear(),t0.getUTCMonth(),t0.getUTCDate()],b=k<0?[t0.getUTCFullYear(),t0.getUTCMonth(),t0.getUTCDate()]:[y,m,d],Y=b[0]-a[0]-(b[1]<a[1]||b[1]==a[1]&&b[2]<a[2]?1:0),D=Math.abs(k);
I('v1').textContent=d+' '+G[m]+' '+y+' року';I('v2').textContent=W[w];I('v2').className=w==0?'su':'';
I('v3').textContent=k==0?'Це сьогодні':k==-1?'Це було вчора':k==1?'Це буде завтра':(Y?(k<0?pl(Y,'Минув ','Минуло ','Минуло '):pl(Y,'Лишився ','Лишилося ','Лишилося '))+Y+' '+pl(Y,'повний рік','повні роки','повних років')+'\nабо '+sp(D)+' '+pl(D,'день','дні','днів'):(k<0?pl(D,'Минув ','Минуло ','Минуло '):pl(D,'Лишився ','Лишилося ','Лишилося '))+D+' '+pl(D,'день','дні','днів'));
I('vt').textContent=M[m]+' '+y;I('vp').disabled=y==A&&!m;I('vn').disabled=y==Z9&&m==11;I('vo').hidden=t>=U(1918,1,16);var old=y<2020||y>2099;I('vl').hidden=old;I('vl').parentNode.classList.toggle('one',old);
q.textContent='';['пн','вт','ср','чт','пт','сб','нд'].forEach(function(x){var e=document.createElement('span');e.textContent=x;q.append(e)});
for(i=1;i<=n;i++){var e=document.createElement('button'),v=new Date(U(y,m,i)).getUTCDay();e.type='button';e.textContent=i;e.setAttribute('aria-pressed',i==d);e.setAttribute('aria-label',i+' '+G[m]+', '+W[v]);if(i==1)e.style.gridColumnStart=(v+6)%7+1;if(v%6==0)e.classList.add('we');if(U(y,m,i)==T)e.classList.add('td');e.onclick=function(){d=+this.textContent;draw()};q.append(e)}}
var step=function(s){m+=s;if(m<0){m=11;y--}if(m>11){m=0;y++}draw()};I('vp').onclick=function(){step(-1)};I('vn').onclick=function(){step(1)};I('vd').onchange=function(){d=+this.value;draw()};I('vm').onchange=function(){m=+this.value;draw()};
I('vy').onfocus=function(){this.select()};I('vy').oninput=function(){var v=this.value.replace(/\D/g,'');if(v!=this.value)this.value=v;if(v.length==4&&+v>=A&&+v<=Z9){y=+v;draw()}};I('vy').onblur=function(){var v=+this.value;if(this.value.length==4)y=Math.max(A,Math.min(Z9,v));draw()};I('vy').onkeydown=function(e){if(e.key=='Enter')this.blur()};
I('vz').onclick=function(){var x=new Date(T);y=x.getUTCFullYear();m=x.getUTCMonth();d=x.getUTCDate();draw()};I('vl').onclick=function(){go(U(y,m,d));document.querySelector('.kn').scrollIntoView({block:'center'})};draw()})();
document.getElementById('ks').onclick=function(){var d=new Date(cur),s=d.getUTCDate()+' '+G[d.getUTCMonth()]+'. '+['h','m','g','p'].map(function(k){return $(L,'.t-'+k+' h3').textContent.trim()+': '+$(L,'.t-'+k+' p').textContent}).join('\n\n'),u='https://svitlo-kherson.github.io/kalendar.html',b=this;
if(navigator.share)navigator.share({text:s,url:u}).catch(function(){});else if(navigator.clipboard)navigator.clipboard.writeText(s+'\n\n'+u).then(function(){b.textContent='Скопійовано'},function(){b.textContent='Не вдалося скопіювати'})};
fetch('kalendar.json').then(function(r){return r.json()}).then(function(j){D=j;var h=/^#(\d{4}-\d\d-\d\d)$/.exec(location.hash),t=h&&Date.parse(h[1]+'T12:00Z');if(t)cur=t;fill(L,cur);cap();document.querySelectorAll('[data-k2]').forEach(function(e){e.hidden=false})}).catch(function(){});
document.addEventListener('visibilitychange',function(){var n=now();if(!document.hidden&&n!=T){var w=cur==T;T=n;if(w)go(n);else if(D)cap()}});
var B=[].slice.call(document.querySelectorAll('.ms .chip')),X=[].slice.call(document.querySelectorAll('.crop'));function mon(m){B.forEach(function(b,i){b.setAttribute('aria-pressed',i==m)});var any=0;X.forEach(function(e){var w=e.dataset,r=[],h=function(k){return(','+w[k]+',').indexOf(','+m*2+',')>=0||(','+w[k]+',').indexOf(','+(m*2+1)+',')>=0};
if(h('r'))r.push('на розсаду');if(h('g'))r.push('у землю');if(h('z'))r.push('збираємо');e.hidden=!r.length;any+=r.length;$(e,'.do').textContent=r.join(', ').replace(/^./,function(c){return c.toUpperCase()})});document.getElementById('c0').hidden=!!any}
B.forEach(function(b,i){b.onclick=function(){mon(i)}});mon(new Date(T).getUTCMonth());
/* 01.01: the first night with frost of the week and the warmth of the soil, 6 cm deep, by the forecast; no answer — no block */
fetch('https://api.open-meteo.com/v1/forecast?latitude=46.6354&longitude=32.6169&daily=temperature_2m_min&hourly=soil_temperature_6cm&timezone=Europe%2FKyiv&forecast_days=7').then(function(r){return r.ok?r.json():null}).then(function(j){
var d=j&&j.daily,a=j&&j.hourly&&j.hourly.soil_temperature_6cm,V=function(x){return typeof x=='number'&&isFinite(x)},S=function(x){x=Math.round(x);return(x>0?'+':x<0?'−':'')+Math.abs(x)+'°'},$i=function(i){return document.getElementById(i)};
if(!d||!d.time||!a||d.time[0]!=new Date(T).toISOString().slice(0,10)||!d.temperature_2m_min.every(V))return;var t=a.slice(0,24).filter(V);if(t.length<20)return;
var i=d.temperature_2m_min.findIndex(function(x){return x<=0}),n=d.time[i]&&new Date(d.time[i]+'T12:00Z');
$i('gf').textContent=i<0?'Не буде':S(d.temperature_2m_min[i]);$i('gf2').textContent=i<0?'найближчі 7 днів':(i?n.getUTCDate()+' '+G[n.getUTCMonth()]:'сьогодні')+', найхолодніше за добу';
var s=t.reduce(function(x,y){return x+y})/t.length,m=new Date(T).getUTCMonth();$i('gs').textContent=S(s);
$i('gs2').textContent=m>9||m<1?'город відпочиває':s<5?'холодна, сіяти рано':s<8?'можна редиску, горох, моркву':s<13?'можна картоплю, буряк, цибулю':'тепла: огірки, квасоля, помідори';$i('gar').hidden=false}).catch(function(){})})();"""


def moon_svg(n):
    a = [0, .25, .5, .75, 1, .75, .5, .25][n]
    x, r, dark = abs(1 - 2 * a) * 11, 0 < n < 4, '<circle cx="15" cy="15" r="11" fill="#5b6472"/>'
    if n in (0, 4):
        return '<circle cx="15" cy="15" r="11" fill="#f0c95a" stroke="#b98f22"/>' if n else dark
    return dark + f'<path d="M15 4A11 11 0 0 {int(r)} 15 26A{x:g} 11 0 0 {int((a > .5) == r)} 15 4z" fill="#f0c95a"/>'


def svg(k):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true">{ICO[k]}</svg>'


def leaf_html(d, dat):
    s, (n, words), p = sun(d), moon(d), PICS[d.month - 1]
    tips = "".join(f'<div class="tip t-{k}"><h3>{svg(k)}{E(t)}</h3><p>{E(x)}</p></div>' for k, t, x in leaf(d, dat))
    return (f'<div class="leaf{" su" if d.weekday() == 6 else ""}"><div class="ph"><img src="img/kal/{d.month}.jpg" alt="{E(p["t"])}" width="960" height="540"><div class="mo">{MON[d.month - 1]} {d.year}</div></div>'
            f'<p class="dn">{d.day}</p><p class="wd">{WD[d.weekday()]}</p>'
            f'<div class="sky2"><div><svg viewBox="0 0 30 30" aria-hidden="true"><circle cx="15" cy="15" r="6" fill="#e2a21c"/><path d="M15 3v4M15 23v4M3 15h4M23 15h4M6.5 6.5l2.8 2.8M20.7 20.7l2.8 2.8M6.5 23.5l2.8-2.8M20.7 9.3l2.8-2.8" stroke="#e2a21c" stroke-width="2" stroke-linecap="round"/></svg><span>Сонце</span><b class="sn">{s[0]} – {s[1]}</b></div>'
            f'<div><svg class="mp" viewBox="0 0 30 30" aria-hidden="true">{moon_svg(n)}</svg><span>Місяць</span><b class="mn">{words.lower().replace("місяць", "").strip()}</b></div></div>{tips}'
            f'<p class="folk"{" hidden" if d.month in (1, 12) else ""}>За народною прикметою: {FOLK[words]}.</p></div>')


def crops(cs):
    out = ""
    for n, r, g, z, t in cs:
        bar = "".join(f'<i class="{"g" if i in g else "r" if i in r else "z" if i in z else ""}"></i>' for i in range(24))
        j = lambda x: ",".join(map(str, x))  # noqa: E731
        out += (f'<article class="crop" data-r="{j(r)}" data-g="{j(g)}" data-z="{j(z)}"><h3>{E(n)}</h3><p class="do"></p><p>{E(t)}</p><div class="yr" aria-hidden="true">{bar}</div>'
                '<div class="yl" aria-hidden="true">' + "".join(f"<span>{i}</span>" for i in range(1, 13)) + "</div></article>")
    return out


def page(d, dat, links):
    title, url = "Календар порад на кожен день і посівний календар для Херсона", f"{misto.SITE}kalendar.html"
    desc = "Перекидний календар: порада господині, порада господарю, що робити на городі й корисне в побуті на кожен день. Посівний календар для Херсона й півдня."
    p = PICS[d.month - 1]
    js = JS.replace("__MON__", json.dumps(MON, ensure_ascii=False)).replace("__GEN__", json.dumps(GEN, ensure_ascii=False)).replace("__FOLK__", json.dumps(FOLK, ensure_ascii=False))
    return look.line(f"""<!DOCTYPE html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="google" content="notranslate">
<title>{E(title)} | Світло Херсон</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{misto.SITE}og.png"><meta property="og:locale" content="uk_UA">
<link rel="icon" type="image/png" sizes="192x192" href="icon-192.png">
{misto.THEME}
<style>
{misto.CSS}{CSS}</style>
</head>
<body class="k-kalendar wide">
{look.top('kalendar')}
<header><div>
<h1>{NAME}</h1><p>Щодня новий листок: поради для дому, городу й побуту.</p></div>{look.SKYLINE}</header>
<main>
<div class="kn" data-k2 hidden><button type="button">‹ Назад</button><button type="button">Сьогодні</button><button type="button">Далі ›</button></div>
<a class="kv" href="#vichnyi" data-js hidden>Вибрати будь-яку дату</a>
<div class="cal" id="cal"><div class="rings" aria-hidden="true">{"<i></i>" * 6}</div>{leaf_html(d, dat)}</div>
<div class="kn2" data-k2 hidden><button type="button" id="ks">Переслати листок</button></div>
<p class="src2" id="kpic">Фото: {E(p["t"])}. <a href="{E(p["u"])}">{E(p["a"])}, {p["l"]}</a></p>
<section id="vichnyi" data-js hidden><h2>Вічний календар</h2><p>Виберіть будь-яку дату й побачите день тижня.</p>
<div class="vc"><div class="vs"><label>День<select id="vd"></select></label><label>Місяць<select id="vm">{"".join(f'<option value="{i}">{m}</option>' for i, m in enumerate(GEN))}</select></label><label>Рік<input id="vy" type="text" inputmode="numeric" maxlength="4" autocomplete="off"></label></div>
<div class="va" aria-live="polite"><span id="v1"></span><strong id="v2"></strong><span id="v3"></span></div>
<div class="vh"><button type="button" id="vp" aria-label="Попередній місяць">‹</button><b id="vt"></b><button type="button" id="vn" aria-label="Наступний місяць">›</button></div>
<div class="vg" id="vg"></div>
<div class="vb"><button type="button" id="vz">Сьогодні</button><button type="button" id="vl">Відкрити листок</button></div><p class="src2" id="vo" hidden>До 1918 року в нас жили за старим стилем. Тут дата за новим.</p></div></section>
<section id="gar" hidden><h2>Город цими днями</h2><div class="g2"><div class="box"><b>Заморозок</b><strong id="gf"></strong><small id="gf2"></small></div><div class="box"><b>Земля</b><strong id="gs"></strong><small id="gs2"></small></div></div><p class="src2">Прогноз Open-Meteo для Херсона, оновлюється сам</p></section>
<h2 id="posiv">Посівний календар</h2><p>Для Херсона й півдня. Виберіть місяць.</p>
<div class="ms" data-js hidden>{"".join(f'<button type="button" class="chip" aria-pressed="false">{m.capitalize()}</button>' for m in MON)}</div>
<p class="lg"><span><i style="background:#7a62c9"></i>на розсаду</span><span><i style="background:#2f8a4d"></i>у землю</span><span><i style="background:#d08a1e"></i>збираємо</span></p>
<p class="none" id="c0" hidden>Цього місяця город відпочиває. Гляньте, що сіяти в лютому.</p>
{crops(texts()["c"])}
<article><h3>Дати приблизні</h3><p>Весна щороку інша, тому дивіться на тепло землі й прогноз на ніч. Приморозок біля землі на півдні буває ще на початку травня.</p><p>Сівба за місяцем — народна традиція, наука її не підтверджує. Копайте лише там, де безпечно: побачили підозрілий предмет, не чіпайте й телефонуйте 101 або 102.</p></article>
{look.nav("kalendar")}
<section class="end"><h2>Маєте свою пораду?</h2><p>Поділіться нею в <a href="{E(links["chat"])}">чаті сусідів</a>.</p>
<div class="btns"><a class="btn" href="{E(links["channel"])}">Telegram</a><a class="btn" href="{E(links["viber"])}">Viber</a><a class="btn" href="{E(links["facebook"])}">Facebook</a><a class="btn" href="misto.html">Історії</a></div>
<p>Сайт безкоштовний і без реклами, його можна <a href="{misto.JAR}">підтримати</a> 💛</p>
{look.ABOUT}</section>
</main>
{look.live("sad")}
{look.BAR}
<script>{look.BASE_JS}{js}</script>
</body>
</html>
""")


def tip_today(d, dat=None):
    """(name, text): one tip for the card «Сьогодні» on the main page, господиня and господар by turns."""
    x = {k: (n, t) for k, n, t in leaf(d, dat or data())}
    return x["hm"[d.toordinal() % 2]]


def main(d=None):
    d = d or datetime.datetime.now(finds.KYIV).date()
    dat = data()
    links = json.loads((ROOT / "scripts" / "links.json").read_text(encoding="utf-8"))
    new = {"kalendar.html": page(d, dat, links), "kalendar.json": json.dumps(dat, ensure_ascii=False, separators=(",", ":")) + "\n",
           }
    for f, t in new.items():
        if not (ROOT / f).exists() or (ROOT / f).read_text(encoding="utf-8") != t:
            (ROOT / f).write_text(t, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(datetime.date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else None)
