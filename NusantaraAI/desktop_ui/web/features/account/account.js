// Footer akun, menu akun, serta halaman Language, Upgrade, Help, dan Apps.
(()=>{
 const LINKS={desktop:'',mobile:''}; // isi alamat website nanti
 const bar=document.createElement('div');bar.id='acct';
 bar.innerHTML=`<button id="acct-main" aria-haspopup="menu"><span id="acct-pic"></span><span class="who"><b></b><small></small></span>${icons.ui('chevron')}</button>
 <button data-app="desktop" title="Aplikasi desktop">${icons.ui('monitor')}</button><button data-app="mobile" title="Aplikasi HP">${icons.ui('phone')}</button>`;
 document.getElementById('foot').hidden=true;
 document.getElementById('nav').append(bar);

 const pop=document.createElement('div');pop.className='acct-menu';pop.hidden=true;document.body.append(pop);
 const item=(id,label,off)=>`<button data-go="${id}" ${off?'disabled title="Tersedia setelah login dibuat"':''}>${icons.ui(id)} ${label}</button>`;

 function refresh(){
  const name=S?.name||'Akun lokal', pro=S?.plan==='pro';
  bar.querySelector('b').textContent=name;
  bar.querySelector('small').textContent=pro?'Pro':'Free';
  bar.querySelector('#acct-pic').innerHTML=S?.photo?`<img alt="" src="${esc(S.photo)}">`:esc(name[0].toUpperCase());
 }
 const baseApply=apply;
 apply=()=>{baseApply();refresh()};
 refresh();

 const openApps=()=>openSettings('apps');
 bar.querySelector('#acct-main').onclick=()=>{
  if(!pop.hidden)return pop.hidden=true;
  pop.innerHTML=`<div class="mail">${esc(S?.email||'Belum masuk')}</div>`+item('settings','Settings')+item('language','Language')+item('help','Help')
   +'<hr>'+item('upgrade','Upgrade plan')+item('apps','Get apps and extensions')+'<hr>'+item('logout','Log out',true);
  pop.hidden=false;
  const r=bar.getBoundingClientRect();
  pop.style.left=r.left+'px';pop.style.bottom=(innerHeight-r.top+6)+'px';
 };
 bar.querySelectorAll('[data-app]').forEach(b=>b.onclick=()=>LINKS[b.dataset.app]?window.open(LINKS[b.dataset.app],'_blank'):openApps());
 pop.onclick=e=>{const go=e.target.closest('[data-go]')?.dataset.go;if(!go)return;pop.hidden=true;openSettings(go==='settings'?'account':go)};
 addEventListener('pointerdown',e=>{if(!pop.contains(e.target)&&!e.target.closest('#acct-main'))pop.hidden=true});
 addEventListener('keydown',e=>{if(e.key==='Escape')pop.hidden=true});

 MENU.push(['language','Language'],['upgrade','Upgrade plan'],['apps','Apps & extensions'],['help','Help']);

 PAGES.language={render(b){
  b.innerHTML='<h3>Language</h3>'+row('Bahasa aplikasi','<select id="lang"><option value="id">Bahasa Indonesia</option><option value="en">English</option></select>')
   +'<p class="muted">Hanya untuk tampilan. OnoAI tetap menjawab dalam bahasa yang Anda pakai di chat.</p>';
  el('lang').value=S.language||'id';bind('lang','language');
 }};

 // DRAF: harga dan batas belum final, belum ditegakkan backend
 const PLANS=[
  {id:'free',name:'Free',price:'Rp0',features:['Chat dan Code dengan model lokal','8.000 karakter per pesan','8 lampiran per pesan, 20 MB per file','Buat Word, PDF, Excel, PowerPoint','Remove BG','Pencarian Wikipedia dan Stack Overflow']},
  {id:'pro',name:'Pro',price:'Rp49.000 / bulan',features:['Semua fitur Free','Model cloud yang lebih pintar (rencana)','Pencarian web lebih dalam (rencana)','Sinkronisasi antar perangkat (rencana)','Batas lampiran lebih besar (rencana)','Dukungan prioritas (rencana)']}];
 PAGES.upgrade={render(b){
  const mine=S.plan==='pro'?'pro':'free';
  b.innerHTML='<h3>Upgrade plan</h3><div class="plans">'+PLANS.map(p=>`<div class="plan"><h4>${p.name}</h4><b>${p.price}</b><ul>${p.features.map(f=>`<li>${f}</li>`).join('')}</ul><button disabled>${p.id===mine?'Paket Anda':'Segera hadir'}</button></div>`).join('')+'</div><p class="muted">Harga dan batas masih draf. Pembayaran belum tersedia.</p>';
 }};

 PAGES.apps={render(b){
  b.innerHTML='<h3>Apps &amp; extensions</h3>'+[['desktop','Aplikasi desktop','monitor'],['mobile','Aplikasi HP','phone'],['ext','Ekstensi browser','plugin']]
   .map(([id,n,i])=>row(icons.ui(i)+' '+n,LINKS[id]?`<a href="${LINKS[id]}" target="_blank">Unduh</a>`:'<button disabled>Segera hadir</button>')).join('');
 }};

 PAGES.help={render(b){
  b.innerHTML='<h3>Help</h3><p class="muted">Draf, belum ditinjau secara hukum.</p>'+Object.values(LEGAL).map(([title,parts])=>
   `<details class="legal"><summary>${title}</summary>${parts.map(([h,t])=>`<h4>${h}</h4><p>${esc(t)}</p>`).join('')}</details>`).join('');
 }};
})();
