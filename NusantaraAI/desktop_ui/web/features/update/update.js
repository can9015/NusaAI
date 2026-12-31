// Nomor versi di bawah kotak input; tombol update muncul bila ada versi baru.
const updateUI=(()=>{
 const box=document.getElementById('update');
 let state=null, armed=false, message='';
 function draw(){
  const s=state||{}, next=s.latest_version&&s.latest_version!==s.version?' V.'+s.latest_version:'';
  const label=armed?'Klik lagi: aplikasi akan ditutup':(s.failed?'Update gagal, coba lagi':'Update'+next);
  box.innerHTML=(s.version?`<span class="ver">V.${esc(s.version)}</span>`:'')
   +(s.available?`<button class="upd-btn" title="${esc(s.title||'Update tersedia')}" onclick="updateUI.install()">${icons.ui('download')} ${esc(label)}</button>`:'')
   +(message?`<span class="upd-msg">${esc(message)}</span>`:'');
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
 return {check,install,version:()=>state?.version||''};
})();
