// Judul versi di atas Recents; tombol muncul bila ada versi baru di GitHub.
const updateUI=(()=>{
 const box=document.getElementById('update');
 let state=null, armed=false, message='';
 function draw(){
  const s=state||{};
  const version=s.installed?(s.version?'versi '+s.version:''):'mode pengembangan';
  box.innerHTML=`<div class="upd-title">OnoAI <span class="muted">${esc(version)}</span></div>`
   +(s.available?`<div class="upd-card"><b>${s.failed?'Update terakhir gagal':'Update tersedia'}</b><span class="muted">${esc(s.title||'')}</span>
     <button onclick="updateUI.install()">${armed?'Klik lagi: aplikasi akan ditutup':s.failed?'Coba lagi':'⬇ Download &amp; pasang'}</button></div>`:'')
   +(message?`<div class="muted">${esc(message)}</div>`:'');
 }
 async function check(){
  try{state=await api().update_status()}catch(e){return}
  draw();
 }
 async function install(){
  if(!armed){armed=true;draw();setTimeout(()=>{armed=false;draw()},5000);return}
  armed=false;message='Menyiapkan update…';draw();
  const r=await api().start_update();
  if(!r.ok){message=r.error;draw()}
 }
 draw();
 addEventListener('pywebviewready',()=>{check();setInterval(check,30*60*1000)});
 return {check,install};
})();
