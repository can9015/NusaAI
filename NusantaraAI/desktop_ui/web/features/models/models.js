// Pemilih model di bawah kotak chat: menu terbuka ke atas. Nilainya tetap di <select id="model"> yang dibaca chat.
(()=>{
 const button=document.getElementById('mbtn'), menu=document.getElementById('mmenu');
 let list={ollama:true,items:[]};
 const name=m=>m.label||m.model.replace(/:latest$/,'');
 const current=()=>list.items.find(m=>m.model===model.value);
 function label(){
  const text=model.value?(current()?name(current()):model.value):'Otomatis';
  button.innerHTML=`<span>${esc(text)}</span>${icons.ui('down')}`;
  button.title=model.value||'Otomatis: model bawaan';
 }
 function pick(value){
  model.innerHTML=`<option value="${esc(value)}" selected>${esc(value||'Otomatis')}</option>`;
  label();
 }
 function option(value,title,detail,disabled){
  const on=model.value===value;
  return `<button type="button" role="option" aria-selected="${on}" data-model="${esc(value)}" ${disabled?'disabled':''}>
   <span class="mtick">${on?icons.ui('check'):''}</span><span><b>${esc(title)}</b><small class="muted">${esc(detail)}</small></span></button>`;
 }
 function draw(){
  menu.innerHTML=option('','Otomatis','Model bawaan OnoAI')
   +list.items.map(m=>option(m.model,name(m),[m.label?m.model:'',m.chat?(m.vision?'bisa membaca gambar':''):'pencari dokumen, bukan untuk chat'].filter(Boolean).join(' · '),!m.chat)).join('')
   +(list.ollama?'':'<p class="muted">Ollama belum berjalan.</p>');
 }
 async function load(){
  try{list=await api().model_list()}catch(e){return false}
  // model yang sudah dihapus dari Ollama kembali ke Otomatis
  if(model.value&&list.ollama&&!list.items.some(m=>m.model===model.value&&m.chat)){pick('');if(S){S.model='';put()}}
  label();return true;
 }
 function show(open){menu.hidden=!open;button.setAttribute('aria-expanded',open)}
 button.onclick=async()=>{
  if(!menu.hidden)return show(false);
  draw();show(true);
  if(await load())draw();
 };
 menu.onclick=e=>{
  const b=e.target.closest('button[data-model]');if(!b)return;
  pick(b.dataset.model);if(S){S.model=model.value;put()}
  show(false);button.focus();
 };
 // composedPath: isi tombol bisa sudah diganti saat klik sampai di sini
 addEventListener('click',e=>{if(!e.composedPath().includes(button.parentElement))show(false)});
 addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){show(false);button.focus()}});
 label();
 addEventListener('pywebviewready',async()=>{pick((await api().get_settings()).model||'');load()});
})();
