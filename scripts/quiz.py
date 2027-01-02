"""The quiz «Чи знаєте ви Херсон?» on «Наш Херсон» and the question of the day on the main page (01.01.2027, the owner: «щоб і школяру було цікаво, і пенсіонеру»).
Questions: old-places.json (the old pictures) and quiz.txt (the stories of rubrics.json). A question about a story comes out on the day of the story, so the
list grows by itself. quiz.json holds them all with their days; the page takes those that are out.

  python scripts/quiz.py      after every change of quiz.txt, old-places.json or of the order of the stories"""
import datetime
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "quiz.json"
E = html.escape
# the old picture has nothing to do with its question: another one in the quiz
BETTER = {"synahoha": "img/old/hoshkevych.jpg", "marka": "img/story/51.jpg", "lektsiia1912": "img/story/56.jpg", "moloda": "img/old/rusov.jpg"}


def ratio(f):
    """Width / height of a picture of the site, from its header (no image library where the page is built): every photo is shown whole,
    the frame takes the shape of the photo (02.01.2027, the owner: «Почему фото обрезанное»)"""
    b = (ROOT / f).read_bytes()
    if b[:3] == b"\xff\xd8\xff":
        i = 2
        while i < len(b) - 9:
            n = int.from_bytes(b[i + 2:i + 4], "big")
            if b[i + 1] in (0xC0, 0xC1, 0xC2):
                return round(int.from_bytes(b[i + 7:i + 9], "big") / int.from_bytes(b[i + 5:i + 7], "big"), 3)
            i += 2 + n
    if b[1:4] == b"PNG":
        return round(int.from_bytes(b[16:20], "big") / int.from_bytes(b[20:24], "big"), 3)
    return 1.5


def frame(f):
    """The style of a photo in its own shape: a wide one takes the whole width, a tall one stands in the middle (CSS: --h, the greatest height)"""
    return f'style="--r:{ratio(f)}"' + (' class="tall"' if ratio(f) < 1 else "")


def first_days():
    """{number of the story: the first day it is out}, "" for those that were there from the start"""
    import misto
    import rubric
    out = {n: "" for n, x in enumerate(rubric.DATA["city"]) if n < misto.FIRST["city"] or x.get("m") == "o"}
    for i in range(rubric.DAYS2):
        d = rubric.START + datetime.timedelta(days=i)
        it = rubric.item(d)
        if it and it[0] == "city":
            out.setdefault(it[1], d.isoformat())
    return out


def questions():
    """[{q, a: three answers, ok: number of the right one, f: fact, p: picture, d: first day}]"""
    import misto
    days, out = first_days(), []
    for x in json.loads((ROOT / "old-places.json").read_text(encoding="utf-8")):
        if x["f"] == "hovard":
            continue                           # about a grave: not for a game
        out.append({"q": x["q"], "a": x["a"], "ok": x["ok"], "f": x["fact"], "p": BETTER.get(x["f"], f"img/old/{x['f']}.jpg"), "d": ""})
    for s in (ROOT / "scripts/quiz.txt").read_text(encoding="utf-8").splitlines():
        if not s.strip() or s.startswith("#"):
            continue
        n, q, *a, fact = [x.strip() for x in s.split("|")]
        if int(n) not in days:
            continue                           # the story is not planned in these two years
        k = int(n) * 7 % 3                     # the right answer is not always the first
        a = a[1:k + 1] + a[:1] + a[k + 1:]
        out.append({"q": q, "a": a, "ok": k, "f": fact, "p": misto.PICS[n]["f"], "d": days[int(n)]})
    return [{**x, "r": ratio(x["p"])} for x in out]


def of_day(today, used=""):
    """The question of the day, not about the picture that the story of the day already shows"""
    day, xs = today.isoformat(), json.loads(OUT.read_text(encoding="utf-8"))
    xs = [x for x in xs if x["d"] <= day and x["p"] != used]
    return xs[today.toordinal() * 11 % len(xs)]


def day_row(today, used=""):
    """The last row of the card «Сьогодні» on the main page; the answer is checked by the script «питання дня» in index.html"""
    x = of_day(today, used)
    return (f'<div class="tdq" id="tdq" data-ok="{x["ok"]}"><img src="{x["p"]}" alt="" {frame(x["p"])} loading="lazy" decoding="async"><small>Питання дня</small><b>{E(x["q"])}</b><div>' + "".join(f'<button type="button">{E(a)}</button>' for a in x["a"]) +
            f'</div><p aria-live="polite" data-f="{E(x["f"])}"></p><a href="misto.html#viktoryna" data-gc="quiz">Ще питання про Херсон</a></div>')


def block():
    return """<section class="quiz" id="viktoryna"><article class="lead" id="qz"><span class="ico">🧩</span><b class="big">Чи знаєте ви Херсон?</b><p>П’ять питань зі старими листівками й фото. Грайте разом: онуки читають, бабусі згадують.</p>
<p data-js hidden><button type="button" class="btn" id="qgo">Почати</button></p><noscript><p>Для гри потрібен JavaScript. Історії нижче читаються й без нього.</p></noscript></article></section>"""


CSS = """#qz .big{position:relative;display:block;font-size:25px;line-height:1.25;margin-bottom:6px}.quiz{scroll-margin-top:10px;margin-top:20px}.quiz .btn{min-height:56px;padding:8px 34px;font-size:20px}#qz:not(.lead){padding:0 0 18px;overflow:hidden}#qz>img{display:block;width:min(100%,calc(420px*var(--r,1.5)));aspect-ratio:var(--r,1.5);margin:0 auto}.qcov:has(#qz:not(.lead)) .cov{height:auto;min-height:0;aspect-ratio:9/5;align-self:center}#qz>img.tall{margin-top:14px!important;border-radius:14px}#qz .in{padding:14px 14px 0}#qz h3{font-size:23px;margin:10px 0 0}
.qd{display:flex;justify-content:center;gap:8px;align-items:center;font-size:17px;color:var(--mute)}.qd i{width:16px;height:16px;border-radius:50%;border:2px solid var(--mute)}.qd .y{background:#1f7a4d;border-color:#1f7a4d}.qd .n{background:#b5651d;border-color:#b5651d}.qd .c{border-color:var(--c2);border-width:5px}
.qa{display:grid;gap:10px;margin-top:14px}.qa button{min-height:56px;padding:8px 10px;border-radius:14px;border:2px solid var(--line);background:var(--bg);color:var(--ink);font:inherit;font-weight:700;font-size:19px;line-height:1.25;cursor:pointer}.qa .ok{background:#1f7a4d;border-color:#1f7a4d;color:#fff}.qa .no{background:#b5651d;border-color:#b5651d;color:#fff}.qa .x{opacity:.5}
.qf{margin:14px 0!important}.qf b{display:block;font-size:21px}.qs5{font-size:54px!important;line-height:1.1!important}.qb{display:grid;gap:10px;justify-items:center;margin-top:14px}.qb .l{background:none;border:2px solid #fff;color:#fff}
.hint{display:inline-flex;align-items:center;min-height:48px;margin-top:10px;padding:8px 16px;border:2px solid var(--line);border-radius:12px;background:var(--bg);color:var(--link);font:inherit;font-weight:700;cursor:pointer}.hint:disabled{color:var(--ink);border-style:dashed;letter-spacing:.06em;opacity:1}#rnd{margin:0 auto 4px}
"""
JS = """;(function(){var A=document.getElementById('qz'),T=null,Q=[],n=0,R=[],K='gpv-quiz',el=function(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
function seen(){try{return JSON.parse(localStorage.getItem(K)||'[]')}catch(e){return[]}}
function pick(){var s=seen(),d=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Kyiv'}).format(new Date()),a=T.filter(function(x){return x.d<=d}),f=a.filter(function(x){return s.indexOf(x.q)<0});if(f.length<5){s=[];f=a}
f=f.map(function(x){return[Math.random(),x]}).sort(function(x,y){return x[0]-y[0]}).slice(0,5).map(function(x){return x[1]});try{localStorage.setItem(K,JSON.stringify(s.concat(f.map(function(x){return x.q}))))}catch(e){}return f}
function dots(){var d=el('div','qd');d.append('Питання '+(n+1)+' з '+Q.length);Q.forEach(function(_,i){d.append(el('i',i<R.length?(R[i]?'y':'n'):i==n?'c':''))});return d}
function top(){A.scrollIntoView({block:'start',behavior:matchMedia('(prefers-reduced-motion:reduce)').matches?'auto':'smooth'})}
function ask(){var x=Q[n],im=el('img'),b=el('div','in'),q=el('div','qa'),f=el('div');A.className='pop';A.textContent='';if(x.r){im.style.setProperty('--r',x.r);if(x.r<1)im.className='tall'}im.src=x.p;im.alt='';f.setAttribute('aria-live','polite');b.append(dots(),el('h3','',x.q),q,f);A.append(im,b);
x.a.forEach(function(t,i){var e=el('button','',t);e.type='button';e.onclick=function(){var ok=i==x.ok;R.push(ok);[].forEach.call(q.children,function(k,j){k.disabled=true;k.className=j==x.ok?'ok':j==i?'no':'x'});b.replaceChild(dots(),b.firstChild);
var p=el('p','qf pop');p.append(el('b','',ok?'Правильно!':'Не вгадали, але тепер знатимете'),x.f);var g=el('button','btn',n+1<Q.length?'Далі':'Мій результат');g.type='button';g.onclick=function(){n++;n<Q.length?ask():end();top()};f.append(p,g);g.scrollIntoView({block:'nearest'})};q.append(e)});
if(Q[n+1])new Image().src=Q[n+1].p}
function end(){var s=R.filter(Boolean).length,w=s==5?'Ви знаєте Херсон, як свій двір!':s>2?'Добре знаєте рідне місто!':'Тепер знатимете більше. Спробуйте ще!',u=location.origin+location.pathname+'#viktoryna',c=el('div','qb'),a=el('button','btn','Ще п’ять питань'),h=el('button','btn l','Переслати друзям'),t='Я знаю Херсон на '+s+' з '+Q.length+'. А ви?';
A.className='lead pop';A.textContent='';A.append(el('b','big qs5',s+' з '+Q.length),el('b','big',w),c);c.append(a,h);a.type=h.type='button';a.onclick=function(){go();top()};
h.onclick=function(){if(navigator.share){navigator.share({text:t,url:u}).catch(function(){});return}var z=function(){h.textContent='Скопійовано, вставте в повідомлення'};navigator.clipboard?navigator.clipboard.writeText(t+' '+u).then(z,function(){prompt('Скопіюйте:',t+' '+u)}):prompt('Скопіюйте:',t+' '+u)}}
function go(){Q=pick();n=0;R=[];ask()}
document.getElementById('qgo').onclick=function(){var b=this;if(T)return go();b.disabled=true;fetch('quiz.json').then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(j){T=j;go();top()}).catch(function(){b.disabled=false;b.textContent='Немає інтернету, спробуйте ще раз'})};
document.querySelectorAll('.hint').forEach(function(b){b.onclick=function(){b.textContent=b.dataset.h;b.disabled=true}});
var r=document.getElementById('rnd');if(r)r.onclick=function(){var l=JSON.parse(r.dataset.n),i,o=r.dataset.o;do{i=l[Math.floor(Math.random()*l.length)]}while(l.length>1&&i==o);r.dataset.o=i;if(document.getElementById('city-'+i)){if(location.hash=='#city-'+i)document.getElementById('city-'+i).scrollIntoView();else location.hash='city-'+i}else location.href='misto-arkhiv.html#city-'+i}})();"""


def hint(answer):
    """«Підказка» for a riddle whose answer is one word: the first letter and the number of letters"""
    w = answer.strip()
    if not 3 <= len(w) <= 12 or not all(c.isalpha() or c in "’'" for c in w):
        return ""
    return f'<button type="button" class="hint" data-js hidden data-h="{E(w[0].upper() + " " + " ".join("_" if c.isalpha() else c for c in w[1:]))}">Підказка</button>'


def main():
    t = json.dumps(questions(), ensure_ascii=False, separators=(",", ":")) + "\n"
    OUT.write_text(t, encoding="utf-8", newline="\n")
    print("quiz:", t.count('"q"'))


if __name__ == "__main__":
    import sys
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
    main()
