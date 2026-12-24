"""Build docs/ (served by GitHub Pages): a gated index for Eyal and Ofir, and one page per
brand (money / studio), each with two tabs — the marketing plan (content/plan-<page>.html,
a fragment with its own scoped <style>) and the posts (upcoming + past, straight from
posts/**/*.json; images from raw.githubusercontent.com/<repo>/main/out, like publish.py).

The gate is client-side: the page keeps a SHA-256 of the password, never the password.
Anyone who can read the repository can read the content — this is a curtain, not a lock.
"""
import html
import json
import os
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
GATE_HASH = "d0f4a76d4eb86c2edee3507ef18fe54fd8ed3745f49ebf81140f07adb0c670e4"
IMAGE_BASE = os.environ.get("IMAGE_BASE_URL", "https://raw.githubusercontent.com/eyal-hg/hk-social/main/out").rstrip("/")
PAGES = {
    "money": {"title": "HK Money", "sub": "לבעלי עסקים", "site": "hak.co.il"},
    "studio": {"title": "HK Studio", "sub": "ליועצים", "site": "studio.hak.co.il"},
}
STATUS = {"pending": "ממתין לאישור", "approved": "מאושר", "published": "פורסם", "rejected": "נדחה"}

# ה-tokens שקטעי התוכנית של שני העמודים מצפים להם (plan-money / plan-studio)
CSS = """
:root{--navy:#0c4068;--navy-2:#082f4d;--navy2:#082f4d;--salmon:#e48375;--blue:#39abe2;--sky:#39abe2;--coral:#E8635A;--off:#eef4f9;
--bg:#f6f9fc;--surface:#fff;--card:#fff;--ink:#16283a;--muted:#5a6b7c;--line:#d5e2ec;--tint:#e4f0f8;--soft:#e4f0f8;--good:#2e9e6b;--green:#13895B;--bad:#c0392b;--amber:#D9922B}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:Heebo,Rubik,Arial,sans-serif;line-height:1.6}
.sh-top{background:var(--navy-2);color:#fff;padding:18px 24px;display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap}
.sh-top a{color:#fff;text-decoration:none;font-weight:700}.sh-top .sh-sub{color:var(--blue);font-size:14px}
.sh-tabs{display:flex;gap:6px;padding:16px 24px 0;max-width:1100px;margin:0 auto}
.sh-tabs button{font:inherit;font-weight:700;padding:10px 18px;border:1px solid var(--line);border-bottom:0;background:#fff;color:var(--muted);border-radius:12px 12px 0 0;cursor:pointer}
.sh-tabs button[aria-selected=true]{color:var(--navy);border-color:var(--navy);border-bottom:2px solid #fff;margin-bottom:-1px}
.sh-panel{max-width:1100px;margin:0 auto;padding:24px;background:#fff;border-top:1px solid var(--navy)}
.sh-panel[hidden]{display:none}
.sh-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:18px}
.sh-card{border:1px solid var(--line);border-radius:14px;overflow:hidden;background:#fff;border-top:4px solid var(--salmon)}
.sh-card img{width:100%;display:block;aspect-ratio:4/5;object-fit:cover;background:var(--off)}
.sh-card .m{padding:12px 14px;font-size:14px}.sh-card .r{display:flex;justify-content:space-between;font-weight:700}
.sh-card .cap{color:var(--ink);white-space:pre-line;margin:8px 0 0;font-size:13.5px;line-height:1.5}
.sh-card .st{font-size:12px;color:var(--muted)}.sh-h small{font-size:.6em;font-weight:400}.s-approved{border-top-color:var(--good)}.s-published{border-top-color:var(--navy);opacity:.75}
.sh-h{font-family:Rubik,Heebo,sans-serif;color:var(--navy);margin:28px 0 12px;font-size:22px}.sh-h:first-child{margin-top:0}
.sh-empty{color:var(--muted);padding:14px;border:1px dashed var(--line);border-radius:12px}
@media(max-width:600px){.sh-panel{padding:16px}}
"""

GATE_JS = """
(function(){
  try{ if(sessionStorage.getItem('hk-site-ok')==='1'){ document.documentElement.classList.add('ok'); return; } }catch(e){}
  if(/index\\.html$|\\/$/.test(location.pathname)) return;
  location.replace('index.html');
})();
"""

INDEX = """<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>HK · סושיאל</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;700&family=Rubik:wght@700;800&display=swap">
<style>%(css)s
.gate{min-height:100vh;display:grid;place-items:center;padding:24px}
.box{background:#fff;border-radius:18px;padding:32px;max-width:440px;width:100%%;box-shadow:0 18px 50px rgba(12,64,104,.12);text-align:center}
.box h1{font-family:Rubik,sans-serif;color:var(--navy);margin:0 0 6px}.box p{color:var(--muted);margin:0 0 18px}
.box input{font:inherit;width:100%%;padding:12px 14px;border:1px solid var(--line);border-radius:10px;direction:ltr;text-align:center}
.box button{font:inherit;font-weight:700;width:100%%;margin-top:10px;padding:12px;border:0;border-radius:10px;background:var(--navy);color:#fff;cursor:pointer}
.err{color:var(--bad);font-size:13px;min-height:1.4em;margin-top:8px}
.links{display:none;grid-template-columns:1fr 1fr;gap:14px}.ok .links{display:grid}.ok form{display:none}
.links a{display:block;padding:22px 16px;border-radius:14px;background:var(--navy-2);color:#fff;text-decoration:none;font-weight:700;font-size:18px}
.links a small{display:block;color:var(--blue);font-weight:500;font-size:13px}
</style></head><body><div class="gate"><div class="box">
<h1>HK · סושיאל</h1><p>תוכניות השיווק והפוסטים של שני העמודים.</p>
<form id="f"><input id="pw" type="password" autocomplete="current-password" placeholder="סיסמה" required><button>כניסה</button><div class="err" id="err"></div></form>
<div class="links"><a href="money.html">HK Money<small>לבעלי עסקים · hak.co.il</small></a><a href="studio.html">HK Studio<small>ליועצים · studio.hak.co.il</small></a><a href="consultants.html" style="grid-column:1/-1">יועצים<small>רשימת פנייה · מוצפנת בסיסמת האתר</small></a></div>
</div></div>
<script>
%(gate)s
document.getElementById('f').addEventListener('submit', async function(e){
  e.preventDefault();
  var buf=new TextEncoder().encode(document.getElementById('pw').value);
  var h=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',buf))).map(function(b){return b.toString(16).padStart(2,'0')}).join('');
  if(h==='%(hash)s'){ try{sessionStorage.setItem('hk-site-ok','1')}catch(x){} document.documentElement.classList.add('ok');
    try{ // מפתח הפענוח של רשימת היועצים נגזר כאן מהסיסמה, כדי שלא יהיה צורך להקליד אותה שוב בעמוד הרשימה
      var m=await (await fetch('consultants.enc.json',{cache:'no-store'})).json(), dec=function(t){return Uint8Array.from(atob(t),function(c){return c.charCodeAt(0)})};
      var base=await crypto.subtle.importKey('raw',buf,'PBKDF2',false,['deriveBits']);
      var bits=new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:dec(m.salt),iterations:m.iter},base,256));
      sessionStorage.setItem('hk-ckey',btoa(String.fromCharCode.apply(null,bits)));
    }catch(x){} }
  else { document.getElementById('err').textContent='הסיסמה לא נכונה.'; }
});
</script></body></html>"""

PAGE = """<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>%(title)s · סושיאל</title>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;700;800&family=Rubik:wght@500;700;800&family=Karantina:wght@400;700&family=Frank+Ruhl+Libre:wght@700;800&display=swap">
<style>%(css)s</style><script>%(gate)s</script></head><body>
<div class="sh-top"><div><a href="index.html">← כל העמודים</a></div><div><b>%(title)s</b> <span class="sh-sub">%(sub)s · %(site)s</span></div></div>
<div class="sh-tabs" role="tablist">
  <button role="tab" aria-selected="true" aria-controls="plan">תוכנית שיווק</button>
  <button role="tab" aria-selected="false" aria-controls="posts">פוסטים</button>%(caltab)s
</div>
<section class="sh-panel" id="plan" role="tabpanel">%(plan)s</section>
<section class="sh-panel" id="posts" role="tabpanel" hidden>
  <h2 class="sh-h">הפוסטים הבאים</h2>%(upcoming)s
  <h2 class="sh-h">הפוסטים שהיו</h2>%(past)s
  <h2 class="sh-h">מודעות ממומנות <small class="st">— לא מופיעות בפיד</small></h2>%(ads)s
</section>
%(calpanel)s
<script>
(function(){
  var tabs=document.querySelectorAll('[role=tab]');
  function show(id){ tabs.forEach(function(t){ var on=t.getAttribute('aria-controls')===id; t.setAttribute('aria-selected',on); document.getElementById(t.getAttribute('aria-controls')).hidden=!on; }); }
  tabs.forEach(function(t){ t.addEventListener('click',function(){ show(t.getAttribute('aria-controls')); history.replaceState(null,'','#'+t.getAttribute('aria-controls')); }); });
  if(location.hash==='#posts') show('posts'); if(location.hash==='#cal'&&document.getElementById('cal')) show('cal');
})();
</script></body></html>"""


CONSULTANTS = r"""<!DOCTYPE html><html lang="he" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>יועצים · סושיאל</title><meta name="robots" content="noindex,nofollow">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Heebo:wght@400;500;700;800&family=Rubik:wght@500;700;800&display=swap">
<style>__CSS__
.cz{max-width:1280px;margin:0 auto;padding:20px 24px 60px}
.cz h1{font-family:Rubik,Heebo,sans-serif;color:var(--navy);font-size:26px;margin:6px 0 2px}
.cz .lede{color:var(--muted);margin:0 0 16px;font-size:14.5px}
.cz-bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;background:#fff;border:1px solid var(--line);border-radius:14px;padding:12px 14px;position:sticky;top:0;z-index:5}
.cz-bar input[type=search],.cz-bar select{font:inherit;padding:9px 12px;border:1px solid var(--line);border-radius:10px;background:#fff;color:var(--ink);min-width:0}
.cz-bar input[type=search]{flex:1 1 220px}.cz-bar select{flex:0 1 170px}
.cz-bar label{display:inline-flex;align-items:center;gap:6px;font-size:14px;color:var(--ink);white-space:nowrap}
.cz-bar button,.cz-more{font:inherit;font-weight:700;padding:9px 16px;border-radius:10px;border:1px solid var(--navy);background:var(--navy);color:#fff;cursor:pointer}
.cz-bar button.sec{background:#fff;color:var(--navy)}
.cz-fin{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 14px}.cz-fin div{background:#fff;border:1px solid var(--line);border-radius:12px;padding:10px 16px;min-width:130px}
.cz-fin b{display:block;font-family:Rubik,Heebo,sans-serif;font-size:24px;color:var(--navy);line-height:1.2;font-variant-numeric:tabular-nums}.cz-fin span{font-size:13px;color:var(--muted)}
.cz-fin .all{background:transparent;border-style:dashed}.cz-fin .all b{color:var(--muted)}.cz-count a{color:var(--navy);font-weight:700}
.cz-tabs{display:flex;gap:8px;overflow-x:auto;padding:2px 2px 10px;margin:0 0 6px}
.cz-tabs button{font:inherit;font-weight:700;flex:0 0 auto;padding:9px 14px;border:1px solid var(--line);border-radius:12px;background:#fff;color:var(--muted);cursor:pointer;text-align:right;line-height:1.3}
.cz-tabs button b{color:var(--navy);font-variant-numeric:tabular-nums}.cz-tabs button small{display:block;font-weight:400;font-size:12px;color:var(--muted)}
.cz-tabs button[aria-selected=true]{background:var(--navy);border-color:var(--navy);color:#fff}.cz-tabs button[aria-selected=true] b{color:#fff}.cz-tabs button[aria-selected=true] small{color:#cfe3f1}
.cz-count{margin:14px 2px 8px;color:var(--muted);font-size:14px}.cz-count b{color:var(--navy);font-size:17px}
.cz-wrap{overflow-x:auto;border:1px solid var(--line);border-radius:14px;background:#fff}
.cz table{border-collapse:collapse;width:100%;font-size:14px;min-width:880px}
.cz th{position:sticky;top:0;background:var(--tint);color:var(--navy);text-align:right;padding:10px 12px;font-size:12.5px;white-space:nowrap}
.cz td{padding:10px 12px;border-top:1px solid var(--line);vertical-align:top}
.cz td.n{font-weight:700;color:var(--navy);min-width:180px}.cz td.n small{display:block;font-weight:400;color:var(--muted);font-size:12.5px;margin-top:2px}
.cz td a{color:var(--navy);text-decoration:none;border-bottom:1px solid var(--line)}.cz td a:hover{border-bottom-color:var(--navy)}
.cz .ph{direction:ltr;unicode-bidi:embed;white-space:nowrap;font-variant-numeric:tabular-nums}
.cz .seg{display:inline-block;padding:2px 9px;border-radius:50px;background:var(--tint);color:var(--navy);font-size:12.5px;font-weight:700;white-space:nowrap}
.cz .seg.top{background:rgba(228,131,117,.18);color:#a8483a}
.cz .ex{display:inline-block;padding:2px 9px;border-radius:50px;background:rgba(46,158,107,.14);color:#1f7550;font-size:12.5px;font-weight:700}
.cz .rt{white-space:nowrap;font-variant-numeric:tabular-nums}.cz .rt small{color:var(--muted)}
.cz-more{display:block;margin:16px auto 0}
.cz-lock{max-width:440px;margin:60px auto;background:#fff;border:1px solid var(--line);border-radius:18px;padding:28px;text-align:center}
.cz-lock h2{font-family:Rubik,sans-serif;color:var(--navy);margin:0 0 6px}.cz-lock p{color:var(--muted);margin:0 0 16px;font-size:14.5px}
.cz-lock input{font:inherit;width:100%;padding:12px 14px;border:1px solid var(--line);border-radius:10px;direction:ltr;text-align:center}
.cz-lock button{font:inherit;font-weight:700;width:100%;margin-top:10px;padding:12px;border:0;border-radius:10px;background:var(--navy);color:#fff;cursor:pointer}
.cz-err{color:var(--bad);font-size:13px;min-height:1.4em;margin-top:8px}
@media(max-width:640px){.cz{padding:14px 16px 50px}.cz-bar{position:static}.cz-bar select{flex:1 1 44%}}
</style><script>__GATE__</script></head><body>
<div class="sh-top"><div><a href="index.html">← כל העמודים</a></div><div><b>יועצים</b> <span class="sh-sub">רשימת פנייה · HK Studio</span></div></div>
<div class="cz">
  <div id="lock" class="cz-lock" hidden><h2>רשימת היועצים</h2><p id="lockmsg">הרשימה מוצפנת. הקלד את סיסמת האתר כדי לפתוח אותה.</p>
    <form id="lf"><input id="lpw" type="password" autocomplete="current-password" placeholder="סיסמה" required><button>פתיחה</button><div class="cz-err" id="lerr"></div></form></div>
  <div id="app" hidden>
    <h1>יועצים לפנייה</h1><p class="lede" id="lede"></p>
    <div class="cz-fin" id="fin"></div>
    <div class="cz-tabs" id="tabs" role="tablist" aria-label="סוג היועץ"></div>
    <div class="cz-bar">
      <input id="q" type="search" placeholder="חיפוש לפי שם, עיר, טלפון או מייל" aria-label="חיפוש">
      <select id="fcity" aria-label="עיר"></select><select id="fsrc" aria-label="מקור"></select>
      <select id="sort" aria-label="מיון"><option value="pri">מיון: לפי עדיפות</option><option value="rating">מיון: דירוג</option><option value="reviews">מיון: מספר ביקורות</option><option value="name">מיון: שם</option></select>
      <label><input type="checkbox" id="hideex" checked> להסתיר לקוחות קיימים</label>
      <label><input type="checkbox" id="hasmail"> יש מייל</label>
      <label><input type="checkbox" id="hassite"> יש אתר</label>
      <button id="csv" class="sec" type="button">ייצוא CSV</button>
    </div>
    <p class="cz-count" id="count"></p>
    <div class="cz-wrap"><table><thead><tr><th>שם</th><th>תחום</th><th>עיר</th><th>טלפון</th><th>מייל</th><th>אתר</th><th>דירוג</th><th>מקור</th></tr></thead><tbody id="rows"></tbody></table></div>
    <button id="more" class="cz-more" type="button" hidden>הצג עוד</button>
  </div>
</div>
<script>
(function(){
  var PRI=['יועץ פיננסי לעסקים','CFO / ניהול כספים','כלכלן','יועץ עסקי','תכנון פיננסי','יועץ משכנתאות','יועץ מס','רואה חשבון'];
  var FIN=['יועץ פיננסי לעסקים','CFO / ניהול כספים','כלכלן','תכנון פיננסי'];
  // לשונית לכל סוג: [מפתח לקישור (#tab=…), ערך segment בקובץ, כותרת]. 'all' = הכל.
  var TABS=[['fin','יועץ פיננסי לעסקים','יועצים פיננסיים לעסקים'],['cfo','CFO / ניהול כספים','CFO / ניהול כספים'],['econ','כלכלן','כלכלנים'],['plan','תכנון פיננסי','תכנון פיננסי'],
    ['biz','יועץ עסקי','יועצים עסקיים'],['tax','יועץ מס','יועצי מס'],['all','','הכל']], tab='fin';
  function tabSeg(){for(var i=0;i<TABS.length;i++)if(TABS[i][0]===tab)return TABS[i][1];return ''}
  var PAGE=100, $=function(id){return document.getElementById(id)}, meta=null, all=[], view=[], shown=0;
  function fin(r){return FIN.indexOf(r.segment)>=0}
  function dec(t){return Uint8Array.from(atob(t),function(c){return c.charCodeAt(0)})}
  function esc(v){return String(v==null?'':v).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]})}
  async function derive(pw){
    var base=await crypto.subtle.importKey('raw',new TextEncoder().encode(pw),'PBKDF2',false,['deriveBits']);
    return new Uint8Array(await crypto.subtle.deriveBits({name:'PBKDF2',hash:'SHA-256',salt:dec(meta.salt),iterations:meta.iter},base,256));
  }
  async function unlock(raw){
    var key=await crypto.subtle.importKey('raw',raw,'AES-GCM',false,['decrypt']);
    var plain=await crypto.subtle.decrypt({name:'AES-GCM',iv:dec(meta.iv)},key,dec(meta.ct));
    var text=await new Response(new Blob([plain]).stream().pipeThrough(new DecompressionStream('gzip'))).text();
    return JSON.parse(text);
  }
  function pri(r){var i=PRI.indexOf(r.segment);return i<0?PRI.length:i}
  function fill(sel,label,values){sel.innerHTML='<option value="">'+esc(label)+'</option>'+values.map(function(v){return '<option value="'+esc(v[0])+'">'+esc(v[0])+' ('+v[1]+')</option>'}).join('')}
  function counts(key,order){
    var m={};all.forEach(function(r){var v=r[key];if(v)m[v]=(m[v]||0)+1});
    var a=Object.keys(m).map(function(k){return [k,m[k]]});
    a.sort(order||function(x,y){return y[1]-x[1]||x[0].localeCompare(y[0],'he')});return a;
  }
  function site(u){u=String(u||'').trim();if(!u)return '';if(!/^https?:\/\//i.test(u))u='https://'+u;try{var x=new URL(u);return /^https?:$/.test(x.protocol)?x.href:''}catch(e){return ''}}
  function row(r){
    var tel=String(r.phone||'').replace(/[^0-9+]/g,''), w=site(r.website), host='';
    if(w){try{host=new URL(w).hostname.replace(/^www\./,'')}catch(e){}}
    return '<tr><td class="n">'+esc(r.name)+(r.existing?' <span class="ex">לקוח קיים'+(r.existing_status?' · '+esc(r.existing_status):'')+'</span>':'')+(r.note?'<small>'+esc(r.note)+'</small>':'')+'</td>'
      +'<td><span class="seg'+(pri(r)<2?' top':'')+'">'+esc(r.segment)+'</span></td><td>'+esc(r.city)+'</td>'
      +'<td>'+(tel?'<a class="ph" href="tel:'+esc(tel)+'">'+esc(r.phone)+'</a>':'')+'</td>'
      +'<td>'+(r.email?'<a href="mailto:'+esc(r.email)+'">'+esc(r.email)+'</a>':'')+'</td>'
      +'<td>'+(w?'<a href="'+esc(w)+'" target="_blank" rel="noopener noreferrer">'+esc(host||'אתר')+'</a>':'')+'</td>'
      +'<td class="rt">'+(r.rating?esc(r.rating)+(r.reviews?' <small>('+esc(r.reviews)+')</small>':''):'')+'</td><td>'+esc(r.source)+'</td></tr>';
  }
  function more(){var next=view.slice(shown,shown+PAGE);$('rows').insertAdjacentHTML('beforeend',next.map(row).join(''));shown+=next.length;$('more').hidden=shown>=view.length;if(!$('more').hidden)$('more').textContent='הצג עוד ('+(view.length-shown).toLocaleString('he-IL')+' נוספים)'}
  function apply(){
    var q=$('q').value.trim().toLowerCase(), seg=tabSeg(), city=$('fcity').value, src=$('fsrc').value, he=$('hideex').checked, hm=$('hasmail').checked, hs=$('hassite').checked, so=$('sort').value;
    var qd=q.replace(/[^0-9]/g,'');
    view=all.filter(function(r){
      if(he&&r.existing)return false; if(seg&&r.segment!==seg)return false; if(city&&r.city!==city)return false;
      if(src&&String(r.source||'').indexOf(src)<0)return false; if(hm&&!r.email)return false; if(hs&&!r.website)return false;
      if(!q)return true;
      return (r._t.indexOf(q)>=0)||(qd.length>=3&&r._d.indexOf(qd)>=0);
    });
    var num=function(v){return v==null||v===''?-1:+v};
    view.sort(so==='rating'?function(a,b){return num(b.rating)-num(a.rating)||num(b.reviews)-num(a.reviews)}
      :so==='reviews'?function(a,b){return num(b.reviews)-num(a.reviews)}
      :so==='name'?function(a,b){return String(a.name).localeCompare(String(b.name),'he')}
      :function(a,b){return pri(a)-pri(b)||num(b.reviews)-num(a.reviews)||num(b.rating)-num(a.rating)||String(a.name).localeCompare(String(b.name),'he')});
    $('rows').innerHTML='';shown=0;more();
    var inTab=seg?all.filter(function(r){return r.segment===seg}).length:all.length;
    $('count').innerHTML='מוצגים <b>'+view.length.toLocaleString('he-IL')+'</b> מתוך '+inTab.toLocaleString('he-IL')+' בלשונית הזו';
  }
  function csv(){
    var cols=[['name','שם'],['segment','תחום'],['city','עיר'],['phone','טלפון'],['email','מייל'],['website','אתר'],['rating','דירוג'],['reviews','ביקורות'],['source','מקור'],['existing_status','סטטוס לקוח קיים'],['note','הערה']];
    var q=function(v){v=String(v==null?'':v);if(/^[=+\-@]/.test(v)&&!/^\+?[0-9 ()-]+$/.test(v))v="'"+v;return '"'+v.replace(/"/g,'""')+'"'};
    var out=[cols.map(function(c){return q(c[1])}).join(',')].concat(view.map(function(r){return cols.map(function(c){return q(r[c[0]])}).join(',')}));
    var a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['﻿'+out.join('\r\n')],{type:'text/csv;charset=utf-8'}));
    a.download='consultants-'+tab+'-'+view.length+'.csv';document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(a.href);a.remove()},500);
  }
  function start(rows){
    all=rows;all.forEach(function(r){r._t=[r.name,r.city,r.email,r.segment,r.note].join(' ').toLowerCase();r._d=String(r.phone||'').replace(/[^0-9]/g,'')});
    var f=all.filter(fin), n=function(v){return v.toLocaleString('he-IL')};
    var hm=(location.hash.match(/tab=([a-z]+)/)||[])[1]; if(hm&&TABS.some(function(t){return t[0]===hm})) tab=hm;
    $('tabs').innerHTML=TABS.map(function(t){var rs=t[1]?all.filter(function(r){return r.segment===t[1]}):all;
      return '<button type="button" role="tab" data-tab="'+t[0]+'" aria-selected="'+(t[0]===tab)+'">'+esc(t[2])+' <b>'+n(rs.length)+'</b><small>'+n(rs.filter(function(r){return r.email}).length)+' עם מייל</small></button>'}).join('');
    $('tabs').addEventListener('click',function(e){var b=e.target.closest('button[data-tab]');if(!b)return;tab=b.getAttribute('data-tab');
      $('tabs').querySelectorAll('button').forEach(function(x){x.setAttribute('aria-selected',x===b)});try{history.replaceState(null,'','#tab='+tab)}catch(x){} apply()});
    $('fin').innerHTML='<div><b>'+n(f.length)+'</b><span>יועצים פיננסיים (4 הלשוניות הראשונות)</span></div><div><b>'+n(f.filter(function(r){return r.phone}).length)+'</b><span>מהם עם טלפון</span></div>'
      +'<div><b>'+n(f.filter(function(r){return r.email}).length)+'</b><span>מהם עם מייל</span></div><div class="all"><b>'+n(all.length)+'</b><span>סך הכול ברשימה, כל התחומים</span></div>';
    fill($('fcity'),'כל הערים',counts('city'));
    var sm={};all.forEach(function(r){String(r.source||'').split(' + ').forEach(function(v){if(v)sm[v]=(sm[v]||0)+1})});
    fill($('fsrc'),'כל המקורות',Object.keys(sm).map(function(k){return [k,sm[k]]}).sort(function(x,y){return y[1]-x[1]}));
    $('lede').textContent='לשונית לכל סוג יועץ, הפיננסיים ראשונים. החיפוש, הסינון והייצוא פועלים בתוך הלשונית הפתוחה. עודכן: '+String(meta.updated||'').replace('T',' ')+' · לשימוש פנימי בלבד.';
    ['q','fcity','fsrc','sort','hideex','hasmail','hassite'].forEach(function(id){$(id).addEventListener(id==='q'?'input':'change',apply)});
    $('more').addEventListener('click',more);$('csv').addEventListener('click',csv);
    $('lock').hidden=true;$('app').hidden=false;apply();
  }
  async function boot(){
    try{var r=await fetch('consultants.enc.json',{cache:'no-store'});if(!r.ok)throw 0;meta=await r.json()}
    catch(e){$('lock').hidden=false;$('lf').hidden=true;$('lockmsg').textContent='הרשימה עוד לא הועלתה לאתר.';return}
    if(!window.DecompressionStream||!crypto.subtle){$('lock').hidden=false;$('lf').hidden=true;$('lockmsg').textContent='הדפדפן הזה ישן מדי לפתיחת הרשימה. נסה Chrome או Safari מעודכן.';return}
    try{var k=sessionStorage.getItem('hk-ckey');if(k){start(await unlock(dec(k)));return}}catch(e){try{sessionStorage.removeItem('hk-ckey')}catch(x){}}
    $('lock').hidden=false;
    $('lf').addEventListener('submit',async function(e){
      e.preventDefault();$('lerr').textContent='';
      try{var raw=await derive($('lpw').value);var rows=await unlock(raw);try{sessionStorage.setItem('hk-ckey',btoa(String.fromCharCode.apply(null,raw)))}catch(x){} $('lpw').value='';start(rows)}
      catch(x){$('lerr').textContent='הסיסמה לא נכונה.'}
    });
  }
  boot();
})();
</script></body></html>"""


CAL_CSS = r'''
.cal-top{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px;margin:0 0 22px}
.cal-box{border:1px solid var(--line);border-radius:14px;padding:14px 16px;background:var(--bg)}
.cal-box h3{font-family:Rubik,Heebo,sans-serif;color:var(--navy);margin:0 0 8px;font-size:17px}
.cal-box ul{margin:0;padding-inline-start:18px;font-size:14px}.cal-box li{margin-bottom:4px}.cal-box small{color:var(--muted)}
.cal-m{font-family:Rubik,Heebo,sans-serif;color:#fff;background:var(--navy-2);border-radius:12px;padding:12px 16px;margin:30px 0 6px;font-size:19px}
.cal-m small{display:block;font-weight:400;font-size:13.5px;color:var(--blue)}
.cal-w{font-family:Rubik,Heebo,sans-serif;color:var(--navy);margin:20px 0 8px;font-size:16px;display:flex;justify-content:space-between;align-items:center;gap:10px}
.cal-w button,.cal-bar button{font:inherit;font-size:13px;font-weight:700;padding:6px 12px;border-radius:9px;border:1px solid var(--navy);background:#fff;color:var(--navy);cursor:pointer}
.cal-d{display:grid;grid-template-columns:86px 1fr auto;gap:12px;align-items:start;border:1px solid var(--line);border-radius:12px;padding:10px 12px;margin-bottom:8px;background:#fff}
.cal-d.ok{border-color:var(--good);background:rgba(46,158,107,.06)}.cal-d.no{border-color:var(--bad);background:rgba(192,57,43,.05)}
.cal-dt b{display:block;font-family:Rubik,Heebo,sans-serif;color:var(--navy);font-size:18px;line-height:1.1}.cal-dt span{font-size:13px;color:var(--muted)}
.cal-b{min-width:0}.cal-b h4{margin:0 0 2px;font-size:15.5px;color:var(--ink)}.cal-b p{margin:2px 0 0;font-size:13.5px;color:var(--muted)}
.cal-f{display:inline-block;font-size:12px;font-weight:700;padding:2px 9px;border-radius:50px;background:var(--tint);color:var(--navy);margin-inline-end:6px}
.cal-f.v{background:rgba(57,171,226,.2)}.cal-f.p{background:rgba(228,131,117,.22);color:#a8483a}.cal-f.c{background:var(--navy);color:#fff}
.cal-s{font-size:12px;font-weight:700;color:var(--muted)}.cal-s.r{color:var(--good)}.cal-s.t{color:#b0741a}
.cal-th{display:flex;gap:6px;overflow-x:auto;margin-top:8px}.cal-th img{height:150px;border-radius:8px;border:1px solid var(--line);flex:0 0 auto;cursor:zoom-in}
.cal-cap{white-space:pre-line;font-size:13px;color:var(--ink);background:var(--bg);border-radius:8px;padding:8px 10px;margin-top:8px}
.cal-a{display:flex;flex-direction:column;gap:6px;min-width:120px}.cal-a .bt{display:flex;gap:6px}
.cal-a button{font:inherit;font-size:13px;font-weight:700;flex:1;padding:6px 8px;border-radius:9px;border:1px solid var(--line);background:#fff;cursor:pointer;color:var(--ink)}
.cal-a button.on.y{background:var(--good);border-color:var(--good);color:#fff}.cal-a button.on.n{background:var(--bad);border-color:var(--bad);color:#fff}
.cal-a input{font:inherit;font-size:13px;padding:6px 8px;border:1px solid var(--line);border-radius:9px;width:100%}
.cal-bar{position:sticky;bottom:0;background:#fff;border-top:2px solid var(--navy);padding:12px 4px;display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:20px}
.cal-bar button.main{background:var(--navy);color:#fff;font-size:15px;padding:10px 18px}.cal-bar span{font-size:14px;color:var(--muted)}
.cal-zoom{position:fixed;inset:0;background:rgba(8,47,77,.9);display:none;place-items:center;z-index:50;cursor:zoom-out}.cal-zoom img{max-height:94vh;max-width:94vw;border-radius:10px}
@media(max-width:640px){.cal-d{grid-template-columns:1fr}.cal-a{flex-direction:row;flex-wrap:wrap}.cal-th img{height:120px}}
'''
CAL_JS = r'''
(function(){
  var K='hk-cal-decisions', D={}; try{D=JSON.parse(localStorage.getItem(K)||'{}')}catch(e){}
  function save(){try{localStorage.setItem(K,JSON.stringify(D))}catch(e){} paint()}
  function paint(){var y=0,n=0;document.querySelectorAll('.cal-d').forEach(function(r){var d=D[r.dataset.id]||{};r.classList.toggle('ok',d.v==='y');r.classList.toggle('no',d.v==='n');
    r.querySelector('.y').classList.toggle('on',d.v==='y');r.querySelector('.n').classList.toggle('on',d.v==='n');var i=r.querySelector('input');if(document.activeElement!==i)i.value=d.t||'';if(d.v==='y')y++;if(d.v==='n')n++});
    var c=document.getElementById('calcount');if(c)c.textContent='סומנו: '+y+' מאושרים, '+n+' לתיקון';}
  document.addEventListener('click',function(e){var b=e.target.closest('.cal-a button');if(b){var r=b.closest('.cal-d'),id=r.dataset.id,v=b.classList.contains('y')?'y':'n';D[id]=D[id]||{};D[id].v=D[id].v===v?'':v;save();return}
    var w=e.target.closest('[data-week]');if(w){document.querySelectorAll('.cal-d[data-w="'+w.dataset.week+'"]').forEach(function(r){D[r.dataset.id]=D[r.dataset.id]||{};D[r.dataset.id].v='y'});save();return}
    var im=e.target.closest('.cal-th img');var z=document.getElementById('calzoom');if(im){z.firstChild.src=im.src;z.style.display='grid';return} if(e.target.closest('#calzoom')){z.style.display='none';return}
    if(e.target.id==='calcopy'){var L=['החלטות על לוח הסושיאל של HK Studio:'];document.querySelectorAll('.cal-d').forEach(function(r){var d=D[r.dataset.id];if(d&&(d.v||d.t))L.push(r.dataset.id+' ('+r.dataset.date+') — '+(d.v==='y'?'מאושר':d.v==='n'?'לתקן':'הערה')+(d.t?': '+d.t:''))});
      var t=L.join('\n');(navigator.clipboard?navigator.clipboard.writeText(t):Promise.reject()).then(function(){e.target.textContent='הועתק. להדביק לקלוד בצ׳אט';},function(){prompt('להעתיק:',t)})}
    if(e.target.id==='calclear'&&confirm('לנקות את כל הסימונים?')){D={};save()}});
  document.addEventListener('input',function(e){var i=e.target.closest('.cal-a input');if(i){var id=i.closest('.cal-d').dataset.id;D[id]=D[id]||{};D[id].t=i.value;try{localStorage.setItem(K,JSON.stringify(D))}catch(x){}}});
  paint();
})();
'''

def calendar_html(key, posts):
    """לוח תוכן (content/calendar-<page>.json): יום-יום, עם תמונות הפוסטים המוכנים וסימון אישור שנשמר בדפדפן ומועתק לצ'אט."""
    f = ROOT / "content" / f"calendar-{key}.json"
    if not f.exists():
        return ""
    cal = json.loads(f.read_text(encoding="utf-8"))
    status = {p["id"]: p.get("status", "pending") for p in posts}
    e = html.escape
    dm = lambda d: f"{int(d[8:10])}.{int(d[5:7])}"
    out = [f'<h2 class="sh-h">{e(cal["title"])} <small class="st">· מ-{dm(cal["start"])} עד {dm(cal["end"])} · עודכן {dm(cal["updated"])}</small></h2>',
           '<p class="st" style="margin:0 0 14px;font-size:14px">מסמנים «מאשר» או «לתקן» ליד כל יום, כותבים הערה אם צריך, ולוחצים למטה «העתק את ההחלטות». את הטקסט מדביקים לקלוד, והוא מעדכן את המכונה. פוסט עולה רק אחרי אישור.</p>',
           '<div class="cal-top">']
    out.append('<div class="cal-box"><h3>הקצב השבועי</h3><ul>' + "".join(f"<li><b>{e(a)}</b> · {e(b)}<br><small>{e(c)}</small></li>" for a, b, c in cal["rhythm"]) + "</ul></div>")
    out.append('<div class="cal-box"><h3>ימי צילום · אייל ואופיר</h3><ul>' + "".join(
        f"<li><b>{dm(s['date'])}</b> · {e(s['name'])} · {e(s['len'])}<br><small>{e(s['covers'])}</small><ul>" + "".join(f"<li>{e(c)}" + ("<br><small>" + e(" · ".join(s["points"][i])) + "</small>" if s.get("points") else "") + "</li>" for i, c in enumerate(s["clips"])) + "</ul></li>" for s in cal["sessions"]) + "</ul></div>")
    out.append('<div class="cal-box"><h3>מועדי אישור</h3><ul>' + "".join(f"<li><b>{dm(a['date'])}</b> · {e(a['what'])}</li>" for a in cal["approvals"]) + "</ul></div></div>")
    month_of = {w: m for m in cal["months"] for w in range(m["from"], m["to"] + 1)}
    seen_m, seen_w = set(), set()
    for it in cal["items"]:
        w = it["week"]; m = month_of[w]
        if m["name"] not in seen_m:
            seen_m.add(m["name"]); out.append(f'<div class="cal-m">{e(m["name"])}<small>{e(m["theme"])}</small></div>')
        if w not in seen_w:
            seen_w.add(w); out.append(f'<div class="cal-w"><span>שבוע {w}</span><button type="button" data-week="{w}">לאשר את כל השבוע</button></div>')
        st = status.get(it["id"]); state = STATUS.get(st, st) if st and st != "pending" else it["state"]
        fc = "c" if "קרוסלה" in it["format"] else "v" if "סרטון" in it["format"] else "p" if "למצלמה" in it["format"] else ""
        sc = "r" if state in ("מוכן לאישור", "מאושר", "פורסם") else "t" if state.startswith("דורש") else ""
        body = f'<span class="cal-f {fc}">{e(it["format"])}</span><span class="cal-s {sc}">{e(state)}</span>' + (f' <span class="cal-s">· {e(it["series"])}</span>' if it.get("series") else "")
        body += f'<h4>{e(it["title"])}</h4>'
        if it.get("outline"): body += "<p>" + e(" · ".join(it["outline"])) + "</p>"
        extra = " · ".join(x for x in (it.get("who"), it.get("note"), it.get("linkedin")) if x)
        if extra: body += f"<p>{e(extra)}</p>"
        if it.get("images"): body += '<div class="cal-th">' + "".join(f'<img src="{IMAGE_BASE}/{e(i)}.jpg" alt="" loading="lazy">' for i in it["images"]) + "</div>"
        if it.get("caption"): body += f'<details><summary class="st">הכיתוב</summary><div class="cal-cap">{e(it["caption"])}</div></details>'
        out.append(f'<div class="cal-d" data-id="{e(it["id"])}" data-w="{w}" data-date="{dm(it["date"])}"><div class="cal-dt"><b>{dm(it["date"])}</b><span>יום {e(it["dow"])}</span></div><div class="cal-b">{body}</div>'
                   '<div class="cal-a"><div class="bt"><button type="button" class="y">מאשר</button><button type="button" class="n">לתקן</button></div><input type="text" placeholder="הערה" aria-label="הערה"></div></div>')
    out.append('<div class="cal-bar"><button type="button" class="main" id="calcopy">העתק את ההחלטות</button><span id="calcount"></span><button type="button" id="calclear">ניקוי</button></div><div class="cal-zoom" id="calzoom"><img alt=""></div>')
    return "".join(out)


def card(post):
    st = post.get("status", "pending")
    return f"""<article class="sh-card s-{html.escape(st)}">
  <img src="{IMAGE_BASE}/{html.escape(post['id'])}.jpg" alt="" loading="lazy">
  <div class="m"><div class="r"><span>{html.escape(post['publish_date'])}</span><span class="st">{STATUS.get(st, st)}</span></div>
  <div class="st">{'<b>מודעה</b> · ' if post.get('dark') else ''}{html.escape(post.get('kicker') or post.get('type',''))} · {html.escape(post.get('layout','statement'))}</div>
  <p class="cap">{html.escape(post.get('caption',''))}</p></div></article>"""


def grid(posts):
    return f'<div class="sh-grid">{"".join(card(p) for p in posts)}</div>' if posts else '<p class="sh-empty">אין עדיין.</p>'


def main():
    DOCS.mkdir(exist_ok=True)
    (DOCS / ".nojekyll").touch()
    today = date.today().isoformat()
    posts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((ROOT / "posts").rglob("*.json"))]
    (DOCS / "index.html").write_text(INDEX % {"css": CSS, "gate": GATE_JS, "hash": GATE_HASH}, encoding="utf-8")
    # רשימת היועצים: הנתונים עצמם ב-docs/consultants.enc.json, מוצפנים (scripts/encrypt_consultants.mjs). הריפו והאתר ציבוריים.
    (DOCS / "consultants.html").write_text(CONSULTANTS.replace("__CSS__", CSS).replace("__GATE__", GATE_JS), encoding="utf-8")
    for key, meta in PAGES.items():
        allmine = [p for p in posts if p.get("page", "money") == key and p.get("status") != "rejected"]
        ads = sorted([p for p in allmine if p.get("dark")], key=lambda p: p["publish_date"])
        mine = [p for p in allmine if not p.get("dark")]
        past = sorted([p for p in mine if p.get("status") == "published" or p["publish_date"] < today], key=lambda p: p["publish_date"], reverse=True)
        upcoming = sorted([p for p in mine if p not in past], key=lambda p: p["publish_date"])
        plan_file = ROOT / "content" / f"plan-{key}.html"
        plan = plan_file.read_text(encoding="utf-8") if plan_file.exists() else '<p class="sh-empty">תוכנית השיווק עוד לא נכנסה לכאן.</p>'
        cal = calendar_html(key, posts)
        caltab = '<button role="tab" aria-selected="false" aria-controls="cal">לוח 3 חודשים</button>' if cal else ""
        calpanel = f'<section class="sh-panel" id="cal" role="tabpanel" hidden>{cal}</section><style>{CAL_CSS}</style><script>{CAL_JS}</script>' if cal else ""
        (DOCS / f"{key}.html").write_text(PAGE % {"css": CSS, "gate": GATE_JS, "caltab": caltab, "calpanel": calpanel, "title": meta["title"], "sub": meta["sub"], "site": meta["site"],
                                                  "plan": plan, "upcoming": grid(upcoming), "past": grid(past), "ads": grid(ads)}, encoding="utf-8")
        print(f"docs/{key}.html  upcoming={len(upcoming)} past={len(past)} plan={'yes' if plan_file.exists() else 'placeholder'}")
    print("docs/index.html, docs/consultants.html")


if __name__ == "__main__":
    main()
