// Ikon pembaruan di header, panel kanan berisi catatan rilis, dan nomor versi di bawah kotak input.
const updateUI=(()=>{
 const icon=document.getElementById('upd-open'), ver=document.getElementById('ver');
 const root=document.createElement('aside');
 root.id='updp';root.hidden=true;root.setAttribute('aria-label','Pembaruan');
 root.innerHTML=`<div class="upd-head"><h3>Pembaruan OnoAI</h3><button type="button" data-u="close" title="Tutup">${icons.ui('close')}</button></div>
 <div class="upd-body"></div><div class="upd-foot"></div>`;
 document.querySelector('main').after(root);
 const body=root.querySelector('.upd-body'), foot_=root.querySelector('.upd-foot');
 let state=null, texts=null, message='', working=false, models=null, timer=0;

 // "Nanti" menghentikan denyut untuk versi itu saja; badge tetap ada
 const later={get:()=>{try{return localStorage.getItem('upd-later')}catch(e){return null}},set:v=>{try{localStorage.setItem('upd-later',v)}catch(e){}}};
 const view=t=>md(t.replace(/^(#{1,4} .*)$/gm,'\n\n$1\n\n').replace(/^(?!- )(.+)\n(?=- )/gm,'$1\n\n'));
 const nomor=v=>v?'V.'+v:'';

 function draw(){
  const s=state||{}, fresh=!!s.available;
  ver.textContent=nomor(s.version);
  const need=models?.missing>0;
  icon.classList.toggle('has-update',fresh||need);
  icon.classList.toggle('pulse',(fresh&&later.get()!==s.latest)||need);
  icon.title=fresh?'Versi baru tersedia':'Pembaruan';
  if(root.hidden)return;
  const next=s.latest_version&&s.latest_version!==s.version?' '+nomor(s.latest_version):'';
  const [head,note]=!state?['Memeriksa pembaruan…','']:
   fresh?[s.failed?'Update terakhir gagal':'Versi baru'+next+' tersedia','Terpasang: '+(nomor(s.version)||'-')]:
   !s.installed?['Mode pengembangan','Update otomatis hanya untuk aplikasi yang dipasang lewat setup.']:
   !s.checked?['Tidak bisa memeriksa','GitHub tidak terjangkau. Periksa koneksi internet.']:
   ['OnoAI sudah terbaru','Terpasang: '+(nomor(s.version)||'-')];
  const t=texts||{}, lines=(t.notes||'').split('\n'), title=/^# /.test(lines[0])?lines.shift().slice(2):'';
  const rest=lines.join('\n').trim(), open=body.querySelector('details')?.open;
  body.innerHTML=`<div class="upd-status${fresh?' new':''}">${icons.ui(fresh?'download':state&&s.checked?'check':'upgrade')}<div><b>${esc(head)}</b><span class="muted">${esc(note)}</span></div></div>`
   +(texts?`<h4>${fresh?'Keterangan update':'Yang baru di versi ini'}</h4>`
     +(title?`<p class="upd-name">${esc(title)}</p>`:'')+(rest?view(rest):title?'':'<p class="muted">Belum ada catatan rilis.</p>')
     +(t.readme?`<details class="upd-readme"${open?' open':''}><summary>Readme</summary>${view(t.readme)}</details>`:''):'<p class="muted">Memuat catatan…</p>')
   +modelList()
   +(message?`<p class="upd-msg" role="status">${esc(message)}</p>`:'');
  foot_.innerHTML=fresh?`<button type="button" class="primary" data-u="now"${working||need||models===null?' disabled':''}>${icons.ui('download')} Perbaharui sekarang</button>
     <button type="button" data-u="later">Perbaharui nanti</button><span class="muted">Aplikasi akan ditutup, lalu terbuka lagi.</span>`
    :`<button type="button" data-u="check">${icons.ui('retry')} Periksa lagi</button>`;
 }
 // model wajib untuk versi ini (atau versi baru yang tersedia)
 function modelList(){
  if(!models?.models?.length)return '';
  const rows=models.models.map(m=>`<li>${icons.ui(m.installed?'check':'download')} <b>${esc(m.name)}</b> <span class="muted">${esc(m.model)} · ${esc(m.size)}${m.installed?' · terpasang':models.running&&models.model===m.model?' · '+models.percent+'%':''}</span></li>`).join('');
  return `<h4>Model wajib</h4><ul class="upd-models">${rows}</ul>`
   +(!models.ollama?'<p class="upd-msg">Ollama belum berjalan. Pasang atau buka Ollama dulu (<a href="https://ollama.com/download" target="_blank">ollama.com/download</a>).</p>':'')
   +(models.error?`<p class="upd-msg">${esc(models.error)}</p>`:'')
   +(models.missing?`<button type="button" class="primary" data-u="models"${models.running?' disabled':''}>${icons.ui('download')} ${models.running?'Memasang…':'Instal model'}</button>`:'');
 }
 const target=()=>state?.available?state.latest:'';
 async function checkModels(){
  clearTimeout(timer);
  try{models=await api().model_status(target())}catch(e){return}
  draw();
  if(models.running)timer=setTimeout(checkModels,1000);
 }
 async function load(){
  const sha=state?.available?state.latest:'';
  try{texts=await api().update_notes(sha)}catch(e){texts={}}
  draw();
 }
 async function check(){
  const before=state?.latest;
  try{state=await api().update_status()}catch(e){return}
  if(state.latest!==before){texts=null;models=null}
  draw();
  await checkModels();
  if(!root.hidden&&!texts)await load();
 }
 function close(){if(root.hidden)return;root.hidden=true;icon.classList.remove('on')}
 async function open(){
  // panel lain menempati sisi kanan yang sama
  docPanel.toggle(false);removeBg.toggle(false);side.style.display='none';
  root.hidden=false;icon.classList.add('on');message='';draw();
  if(!state)await check();
  else{if(!texts)await load();await checkModels()}
 }
 async function install(){
  if(busy){message='Tunggu jawaban selesai, atau hentikan dulu.';return draw()}
  working=true;message='Menyiapkan update…';draw();
  let r;
  try{r=await api().start_update()}catch(e){r={ok:false,error:'Update tidak bisa dimulai.'}}
  if(!r.ok){working=false;message=r.error;draw()}
 }
 icon.onclick=()=>root.hidden?open():close();
 root.addEventListener('click',async e=>{
  const a=e.target.closest('[data-u]')?.dataset.u;
  if(a==='close')close();
  if(a==='later'){later.set(state.latest);close();draw()}
  if(a==='now')install();
  if(a==='models'){const r=await api().model_install(target());if(!r.ok){message=r.error;draw()}else{message='';checkModels()}}
  if(a==='check'){state=null;texts=null;draw();await check();if(!state){state={installed:true,checked:false};texts={};draw()}}
 });

 // membuka panel kanan lain menutup panel ini
 const basePanel=panel;panel=(t,html)=>{close();basePanel(t,html)};
 const baseBg=removeBg.toggle;removeBg.toggle=(...args)=>{if(args[0]!==false)close();baseBg(...args)};
 const baseDoc=docPanel.open;docPanel.open=a=>{close();baseDoc(a)};
 const baseOutline=outline;outline=()=>{if(!root.hidden){close();side.style.display='none'}baseOutline()};

 draw();
 addEventListener('pywebviewready',()=>{check();setInterval(check,30*60*1000)});
 return {open,close,check};
})();
