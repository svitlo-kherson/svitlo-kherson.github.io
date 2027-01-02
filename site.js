/* What the owner sets with the buttons of the bot's /admin (scripts/sitectl.py → site.json): the announcement on the main page and hidden sections.
   Every page loads this file. The keys are the same as PARTS in sitectl.py. The last answer is kept on the phone: a hidden section does not blink. */
(()=>{
const root=document.documentElement,base=(document.currentScript&&document.currentScript.src||'site.js').replace(/site\.js.*$/,''),KEY='gpv-site',
 PAGES=['voda','haz','teplo','lift','transport','robota','vyplaty','taryfy','palne','oholoshennia','retsepty','kalendar','misto'];
const H=(k,...s)=>s.map(x=>`html[data-hide~="${k}"] ${x}`).join(',')+'{display:none!important}';
const css=PAGES.map(k=>k==='palne'?H(k,'a.k-palne','#strip a[href*="#palne"]'):H(k,`a.k-${k}`,`.tm nav a[href$="${k}.html"]`,`.tdy>a[href*="${k}.html"]`)).join('')+
 H('misto','.allp p a[href*="misto"]','.tdq>a')+H('today','.tdy')+H('quiz','#tdq')+H('finds','#mistow>:not(.tdy):not(.mst)')+H('wish','#wishw')+
 ['wxw','fxw','trk'].map(k=>H(k,'#'+k,`#strip [data-to="${k}"]`)).join('')+H('porady','#tips','#volt','#pwr','#allsv')+
 /* one tile less: the last row stays in the middle */
 `html[data-hide] body :is(.allp>div,.tmp>div,nav.city:not(.x):not(.y)){--g:8px;display:flex!important;flex-wrap:wrap;justify-content:center;gap:var(--g)!important}
html[data-hide] body :is(.allp>div,.tmp>div,nav.city)>a{flex:0 0 calc((100% - var(--g))/2);box-sizing:border-box;min-width:0}
@media(min-width:620px){html[data-hide] body :is(.allp>div,nav.city)>a{flex-basis:calc((100% - 3*var(--g))/4)}}
@media(min-width:1000px){html[data-hide] body #tm .tmp>div>a{flex-basis:calc((100% - 3*var(--g))/4)}}
html[data-hide] body #strip .mstt{display:flex;flex-wrap:wrap}html[data-hide] body #strip .mstt>*{flex:1 1 76px}
html[data-hide~="quiz"] body #mistow>.tdy,html[data-hide~="misto"][data-hide~="retsepty"][data-hide~="kalendar"] body #mistow>.tdy{grid-template-columns:minmax(0,1fr)}
html[data-hide~="misto"][data-hide~="retsepty"][data-hide~="kalendar"] body #mistow .tdq{grid-area:auto;border:0;padding-left:0;width:100%;max-width:600px;margin:0 auto;box-sizing:border-box}
@media(min-width:1000px){html[data-hide] body .mst #mstr{display:flex!important;flex-wrap:wrap;justify-content:center}html[data-hide] body .mst #mstr>*{flex:0 0 calc((100% - (var(--n,8) - 1)*12px)/var(--n,8));box-sizing:border-box;min-width:0}html[data-hide] body .mst #mstr>[open]{flex-basis:100%}}
html[data-hide~="misto"][data-hide~="retsepty"][data-hide~="kalendar"][data-hide~="quiz"] .tdy,html[data-hide~="wxw"][data-hide~="fxw"][data-hide~="trk"][data-hide~="palne"] #strip{display:none!important}
#sitew{order:3;padding-top:14px}.sitn{padding:12px 16px 14px;border-radius:18px;border:2px solid light-dark(#8fb4e8,#4a6a9c);background:light-dark(#eaf3ff,#1b2a44);color:light-dark(#14233a,#f0eee8);text-align:center}
.sitn b{display:block;font-size:17px}.sitn p{margin:4px 0 0;font-size:19px;line-height:1.4;white-space:pre-line;overflow-wrap:anywhere;text-wrap:pretty}.sitn a{color:inherit;font-weight:700}.sitn .tel{white-space:nowrap}`;
const st=document.createElement('style');st.textContent=css;document.head.appendChild(st);

const hi=document.getElementById('hi');
function say(n){                                        /* the announcement: under the address and the answer, above everything else */
 if(!hi)return;let w=document.getElementById('sitew');
 if(!n||!n.t||n.until&&Date.parse(n.until)<=Date.now()){if(w)w.remove();return}
 if(w&&w.dataset.t===n.t)return;
 if(!w){w=document.createElement('section');w.className='wrap';w.id='sitew';w.setAttribute('aria-label','Оголошення сайту');hi.before(w)}
 w.dataset.t=n.t;w.innerHTML='<div class="sitn"><b><span aria-hidden="true">📌</span> Оголошення</b><p></p></div>';
 const p=w.querySelector('p'),link=(u,x,c)=>{const a=document.createElement('a');a.href=u;a.textContent=x;if(c)a.className=c;else{a.rel='noopener';a.target='_blank'}p.append(a)};
 /* text, links and phone numbers only, no HTML of its own */
 String(n.t).split(/(https:\/\/[^\s<>"]*[^\s<>".,!?;:)»]|\(0\d{3}\) ?\d\d-\d\d-\d\d(?!\d)|(?<![\d+])0(?:\d\d ?\d{3} ?\d\d ?\d\d| ?800 ?\d{3} ?\d{3})(?!\d))/).forEach((x,i)=>{
  if(!(i%2))p.append(x);else if(x[0]==='h')link(x,x.replace(/^https:\/\//,'').replace(/\/$/,''));else link('tel:+38'+x.replace(/\D/g,''),x,'tel')})}
function show(j){j=j||{};window.HIDE=Array.isArray(j.hide)?j.hide:[];
 if(window.HIDE.length)root.dataset.hide=window.HIDE.join(' ');else delete root.dataset.hide;
 say(j.note);try{window.mistoDraw&&mistoDraw()}catch(e){}try{window.colBal&&colBal()}catch(e){}}
let was='';
async function load(){try{const r=await fetch(base+'site.json?t='+Date.now(),{cache:'no-store'});if(!r.ok)return;const t=await r.text(),j=JSON.parse(t);
 if(t===was)return say(j.note);was=t;try{localStorage.setItem(KEY,t)}catch(e){}show(j)}catch(e){}}
try{show(JSON.parse(localStorage.getItem(KEY)||'null'))}catch(e){}
load();setInterval(()=>{if(!document.hidden)load()},3e5);document.addEventListener('visibilitychange',()=>{if(!document.hidden)load()});
})();
