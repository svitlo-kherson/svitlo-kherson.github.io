/* Paid advertising on the page (scripts/ads.py). The page loads this file only after `python scripts/ads.py switch`; until then nobody gets it.
   The word «Реклама» is small, in the corner (the owner chose it on 31.12.2026); it must stay: the law forbids hidden advertising.
   One card under «Місто», below the light and the hours. No pictures, no foreign scripts, nothing about the person. Hidden during an accident. */
(async()=>{try{
 const at=document.getElementById('mistow');if(!at)return;
 const r=await fetch('ads.json?t='+Date.now(),{cache:'no-store'});if(!r.ok)return;
 const day=new Intl.DateTimeFormat('en-CA',{timeZone:'Europe/Kyiv'}).format(new Date());
 const xs=((await r.json()).items||[]).filter(x=>x.to>=day&&/^(https:\/\/|tel:\+\d+$)/.test(x.u));if(!xs.length)return;
 const x=xs[Math.floor(Date.parse(day)/864e5)%xs.length],ev=t=>{try{window.gcEvent&&gcEvent('Реклама '+x.id+': '+t)}catch(e){}};
 const st=document.createElement('style');
 st.textContent=`#adsw{order:3;padding-top:14px}html.noask #adsw{display:none}.adc{position:relative;padding:12px 16px 14px;border-radius:18px;border:2px solid var(--line);color:var(--ink)}
.adc small{position:absolute;top:10px;right:14px;font-size:12px;color:var(--mute)}.adc b{display:block;padding-right:58px;font-size:20px;line-height:1.25}.adc p{margin:4px 0 12px;font-size:18px;line-height:1.4}
.adc a{display:flex;align-items:center;justify-content:center;min-height:50px;border-radius:14px;border:2px solid var(--line);color:inherit;font-size:18px;font-weight:700;text-decoration:none}`;
 document.head.appendChild(st);
 const s=document.createElement('section'),c=document.createElement('div');s.className='wrap';s.id='adsw';s.setAttribute('aria-label','Реклама');c.className='adc';
 for(const [tag,t] of [['small','Реклама'],['b',x.n],['p',x.t]]){const e=document.createElement(tag);e.textContent=t;c.appendChild(e)}
 const a=document.createElement('a');a.href=x.u;a.rel='sponsored noopener';if(!x.c)a.target='_blank';a.textContent=x.c?'📞 '+x.c:'Докладніше';a.onclick=()=>ev('натиснули');c.appendChild(a);
 s.appendChild(c);
 const put=()=>at.after(s);put();                      /* «Місто» moves between the columns: the card goes with it */
 const mq=matchMedia('(min-width:1000px)');mq.addEventListener&&mq.addEventListener('change',()=>setTimeout(put,60));
 if('IntersectionObserver' in window){const o=new IntersectionObserver(es=>{if(es.some(e=>e.isIntersecting)){o.disconnect();ev('показ')}},{threshold:.6});o.observe(s)}
}catch(e){}})();
