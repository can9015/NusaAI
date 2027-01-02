// Settings > Pengetahuan: pilih folder dokumen yang boleh dibaca untuk menjawab.
(()=>{
 MENU.push(['knowledge','Pengetahuan']);
 PAGES.knowledge={render(b){
  const dir=S.knowledge_dir||'';
  b.innerHTML='<h3>Pengetahuan</h3>'+row('Folder dokumen<br><small class="muted">'+esc(dir||'Belum dipilih')+'</small>','<button id="kpick">Pilih folder</button>'+(dir?' <button id="koff">Matikan</button>':''))
   +'<p class="muted">OnoAI menjawab dari PDF, Word, Excel, PowerPoint, teks, dan kode di folder ini, serta menyebut nama berkasnya. Semua diproses di komputer ini. Pengindeksan pertama berjalan saat Anda bertanya.</p>';
  el('kpick').onclick=async()=>{const d=await api().choose_folder();if(d){S.knowledge_dir=d;put();this.render(b)}};
  if(dir)el('koff').onclick=()=>{S.knowledge_dir='';put();this.render(b)};
 }};
 const base=onEvent;
 onEvent=(id,e)=>{
  const m=run&&run.id===id?run.m:null;
  if(m&&e.type==='knowledge'){
   (m.trace||=[]).push({icon:'library',label:e.titles.length?'Membaca dokumen Anda':'Pengetahuan',detail:[e.titles.join(', '),e.note].filter(Boolean).join(' · '),t:Date.now()});
   return render();
  }
  base(id,e);
 };
})();
