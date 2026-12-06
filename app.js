const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
function lvl(r){return r>=60?['High risk','bad']:r>=30?['Medium risk','warn']:['Low risk','ok']}
function meter(v,label,cls,invert){const off=251*(1-v/100);return `<svg viewBox="0 0 200 110" role="img" aria-label="${label} ${v} out of 100"><path d="M20 100a80 80 0 0 1 160 0" fill="none" stroke="var(--line)" stroke-width="14" stroke-linecap="round"/><path class="v" d="M20 100a80 80 0 0 1 160 0" fill="none" stroke="var(--${cls})" stroke-width="14" stroke-linecap="round" stroke-dasharray="251" stroke-dashoffset="${off}"/></svg><b class="${cls}">${v}</b><div class="muted">${label}</div>`}
function esc(s){return String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function show(res,o){o=o||$('#out');let h='';
 if(res.risk!=null){const [t,c]=lvl(res.risk);h+=`<div style="display:flex;gap:12px;justify-content:center;flex-wrap:wrap"><div style="flex:1;min-width:150px">${meter(res.risk,'Offer risk',c)}</div>${res.ready!=null?`<div style="flex:1;min-width:150px">${meter(res.ready,'Deal readiness',res.ready>=70?'ok':res.ready>=40?'warn':'bad')}</div>`:''}</div><span class="stamp ${c}">${t}</span>`}
 if(res.big)h+=`<div style="margin:30px 0 8px"><b class="${res.big[1]}" style="font:800 3rem 'Bricolage Grotesque'">${res.big[0]}</b><div class="muted">${res.bigl}</div></div>`;
  if(res.intelligence){const I=res.intelligence;h+=`<div style="text-align:left;margin-top:20px"><h3>Offer intelligence</h3><p style="margin:0 0 8px">${esc(I.summary)}</p>${(I.patterns||[]).map(p=>`<span class="chip" title="${esc(p.why)}">${esc(p.name)}</span>`).join('')}</div>`}
 h+=`<div style="text-align:left;margin-top:22px">`+(res.flags.length?res.flags.map(f=>`<div class="flag"><i class="${f[2]||'warn'}">${f[3]||'Flag'}</i><div>${esc(f[0])}<small>${esc(f[1])}</small></div></div>`).join(''):'<p class="ok">No warning signs found by the current rules.</p>')+`</div>`;
 if(res.intelligence&&res.intelligence.details&&res.intelligence.details.length)h+=`<div style="text-align:left;margin-top:14px"><h3>What we found in the text</h3>${res.intelligence.details.map(d=>`<div class="flag wide"><i class="muted">${esc(d[0])}</i><div>${esc(d[1])}</div></div>`).join('')}</div>`;
 if(res.positives&&res.positives.length)h+=`<div style="text-align:left;margin-top:14px"><h3>What looks reassuring</h3>${res.positives.map(t=>`<div class="flag"><i class="ok">Good</i><div>${esc(t)}</div></div>`).join('')}</div>`;
 if(res.unknowns&&res.unknowns.length)h+=`<div style="text-align:left;margin-top:14px"><h3>What we could not check</h3>${res.unknowns.map(t=>`<div class="flag"><i class="muted">Unknown</i><div>${esc(t)}</div></div>`).join('')}</div>`;
 if(res.signup&&$('#qc'))h+=`<p style="margin-top:20px"><a class="h-btn" href="${$('#qc').dataset.login}#register">Create a free account to save this report</a></p>`;
 const items=res.items||(res.list||[]).map(t=>({text:t}));
 if(items.length)h+=`<div style="text-align:left;margin-top:14px"><h3>Your safe-deal checklist</h3>${items.map(x=>`<label class="chk"><input type="checkbox"${x.id?` data-id="${x.id}"`:''}><span>${esc(x.text)}</span></label>`).join('')}</div>`;
 if(res.report_url)h+=`<p style="margin-top:18px"><a class="btn o" href="${res.report_url}">Open full report</a></p>`;
 o.innerHTML=h;if(o.id==='out'&&window.innerWidth<=820)o.scrollIntoView({behavior:'smooth',block:'start'})}
/* ---- Analyzer page ---- */
if($('#tabs')){
const names={offer:'Offer and payment',contract:'Contract check',scope:'Scope creep',exposure:'Payment exposure',client:'Client check'};let cur='offer';
$('#tabs').innerHTML=Object.keys(names).map(k=>`<button role="tab" data-k="${k}" class="${k==cur?'on':''}">${names[k]}</button>`).join('');
$('#tabs').onclick=e=>{const k=e.target.dataset.k;if(!k)return;cur=k;$$('#tabs button').forEach(b=>b.classList.toggle('on',b.dataset.k==k));$$('.pane').forEach(p=>p.classList.toggle('on',p.dataset.t==k))};
const ENDPOINT={offer:'/api/analyze-offer'};
const PAYLOAD={
 offer:()=>({offer_text:$('#o1').value,payment_terms:$('#o2').value}),
 contract:()=>({contract_text:$('#c1').value}),
 scope:()=>({original:$('#s1').value,new_request:$('#s2').value}),
 exposure:()=>({total:$('#x1').value,percent:$('#x2').value,paid:$('#x3').value}),
 client:()=>({name:$('#k1').value,company:$('#k2').value,email:$('#k3').value,website:$('#k4').value,age_months:$('#k5').value})};
$('#run').onclick=async()=>{
 try{
  const r=await fetch(ENDPOINT[cur]||'/api/analyze/'+cur,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(PAYLOAD[cur]())});
  const d=await r.json();
  if(!r.ok){alert(d.error||'Could not run this check.');return}
  show(d);
 }catch(e){alert('Could not reach the server. Please sign in again and retry.')}
};
}
/* ---- Sign in / create account page ---- */
if($('#lf')){
 const f=$('#lf'),tabs=$$('.lg-tab');
 function mode(reg){
  tabs.forEach(t=>{const on=(t.dataset.mode==='register')===reg;t.classList.toggle('on',on);t.setAttribute('aria-selected',on)});
  $('#nm').hidden=!reg;$('#n').required=reg;$('#rm-row').hidden=reg;
  $('#lt').textContent=reg?'Create your account':'Welcome back';
  $('#ls').textContent=reg?'Free, and it takes a minute.':'Sign in to check your deals.';
  $('#lb').textContent=reg?'Create account':'Sign in';
  f.action=reg?f.dataset.register:f.dataset.login;
  $('#p').autocomplete=reg?'new-password':'current-password';
 }
 tabs.forEach(t=>t.addEventListener('click',()=>mode(t.dataset.mode==='register')));
 $('#eye').addEventListener('click',()=>{const p=$('#p'),show=p.type==='password';p.type=show?'text':'password';$('#eye').classList.toggle('on',show);$('#eye').setAttribute('aria-label',show?'Hide password':'Show password')});
 if(location.hash==='#register')mode(true);
 addEventListener('hashchange',()=>mode(location.hash==='#register'));
}
/* ---- Home page ---- */
if($('#demo')){
$('#demo').innerHTML=meter(72,'Offer risk','bad')+'<span class="stamp bad">High risk</span><div style="text-align:left;margin-top:18px"><div class="flag"><i class="bad">Risk</i><div>Asks you to pay first<small>Real clients do not charge freelancers to start work.</small></div></div><div class="flag"><i class="warn">Gap</i><div>No deadline stated<small>Agree on this in writing before starting.</small></div></div></div>';
}
/* ---- Dashboard page (Chart.js) ---- */
function charts(){const D=window.DASH;if(!D||!window.Chart||!$('#c-risk'))return;
 Chart.defaults.font.family="'Source Sans 3',system-ui,sans-serif";Chart.defaults.color='#6B7A90';
 new Chart($('#c-risk'),{type:'line',data:{labels:D.labels,datasets:[
  {label:'Offer risk',data:D.scores,borderColor:'#2457E6',backgroundColor:'rgba(36,87,230,.10)',fill:true,tension:.35,pointRadius:3,borderWidth:2.5},
  {label:'Deal readiness',data:D.ready,borderColor:'#1B8A5A',tension:.35,pointRadius:3,borderWidth:2.5}]},
  options:{maintainAspectRatio:false,scales:{y:{min:0,max:100,grid:{color:'rgba(120,135,160,.18)'}},x:{grid:{display:false}}},plugins:{legend:{display:false}}}});
 new Chart($('#c-levels'),{type:'doughnut',data:{labels:['Low','Medium','High'],datasets:[{data:D.levels,backgroundColor:['#1B8A5A','#E0A21A','#D9473B'],borderWidth:0}]},
  options:{rotation:-90,circumference:180,cutout:'72%',maintainAspectRatio:false,plugins:{legend:{display:false}}}});}
if($('#c-risk'))charts();

/* ---- Checklist ticks (analyze results and report page): saved in MySQL ---- */
document.addEventListener('change',async e=>{
 const box=e.target;if(!box.matches||!box.matches('input[type=checkbox][data-id]'))return;
 const label=box.closest('label');
 try{
  const r=await fetch('/api/checklist/'+box.dataset.id,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({done:box.checked})});
  const d=await r.json();if(!r.ok)throw new Error(d.error);
  if(label)label.classList.toggle('done',box.checked);
  const t=$('#prog-text'),b=$('#prog-bar');
  if(t)t.textContent=d.done+' of '+d.total+' done';
  if(b)b.style.width=Math.round(d.done/d.total*100)+'%';
 }catch(err){box.checked=!box.checked;alert('Could not save your tick. Please try again.')}
});

/* ---- Menu button on phones ---- */
(function(){const n=document.querySelector('nav'),b=document.querySelector('.navtoggle');if(!n||!b)return;
 b.addEventListener('click',()=>{const o=n.classList.toggle('open');b.setAttribute('aria-expanded',o);b.textContent=o?'Close':'Menu'})})();

/* ---- Home page: free quick check (no account needed) ---- */
if($('#qc')){
 $('#qc-run').onclick=async()=>{
  const btn=$('#qc-run'),out=$('#qc-out');btn.disabled=true;btn.textContent='Checking...';
  try{
   const r=await fetch('/api/quick-check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({offer_text:$('#qc-text').value})});
   const d=await r.json();
   if(!r.ok){out.innerHTML='<p class="bad" style="margin-top:16px">'+esc(d.error||'Could not check this offer.')+'</p>'}else{show(d,out)}
  }catch(e){out.innerHTML='<p class="bad" style="margin-top:16px">Could not reach the server. Please try again.</p>'}
  btn.disabled=false;btn.textContent='Check this offer';
 };
}

/* ---- "My tools" dropdown (click to open, click outside to close) ---- */
(function(){const dd=document.querySelector('.dd');if(!dd)return;const btn=dd.querySelector('.ddbtn');
 btn.addEventListener('click',e=>{e.stopPropagation();const o=dd.classList.toggle('open');btn.setAttribute('aria-expanded',o)});
 document.addEventListener('click',e=>{if(!dd.contains(e.target)){dd.classList.remove('open');btn.setAttribute('aria-expanded','false')}});
 document.addEventListener('keydown',e=>{if(e.key==='Escape')dd.classList.remove('open')})})();

/* ---- App shell: mobile sidebar and the quick check panel ---- */
(function(){
 const sb=$('#sb');if(!sb)return;const bd=$('#sb-backdrop');
 const open=o=>{sb.classList.toggle('open',o);bd.classList.toggle('on',o)};
 $('#sb-open').addEventListener('click',()=>open(true));bd.addEventListener('click',()=>open(false));
 sb.querySelectorAll('a').forEach(a=>a.addEventListener('click',()=>open(false)));
 const qp=$('#qpanel'),qOpen=o=>{qp.classList.toggle('open',o);if(o)setTimeout(()=>$('#qp-text').focus(),250)};
 $('#fab').addEventListener('click',()=>qOpen(!qp.classList.contains('open')));$('#fab-top').addEventListener('click',()=>qOpen(true));$('#qp-close').addEventListener('click',()=>qOpen(false));
 document.addEventListener('keydown',e=>{if(e.key==='Escape'){qOpen(false);open(false)}});
 $('#qp-run').addEventListener('click',async()=>{
  const btn=$('#qp-run'),out=$('#qp-out');btn.disabled=true;btn.textContent='Checking...';
  try{const r=await fetch('/api/quick-check',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({offer_text:$('#qp-text').value})});
   const d=await r.json();
   if(!r.ok){out.innerHTML='<p class="bad" style="margin-top:14px">'+esc(d.error||'Could not check this offer.')+'</p>'}else{d.signup=false;show(d,out)}
  }catch(e){out.innerHTML='<p class="bad" style="margin-top:14px">Could not reach the server.</p>'}
  btn.disabled=false;btn.textContent='Check this offer';});
})();
