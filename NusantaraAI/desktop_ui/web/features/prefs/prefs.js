// Halaman Appearance, Capabilities, Notifications, dan Apps, beserta penerapan pilihannya.
(()=>{
 const FONTS={system:'system-ui,sans-serif',arial:'Arial,Helvetica,sans-serif',verdana:'Verdana,Geneva,sans-serif',serif:'Georgia,"Times New Roman",serif'};
 const WIDTHS={narrow:'740px',medium:'940px',wide:'1240px'};
 const dark=matchMedia('(prefers-color-scheme: dark)');
 const on=k=>S?.[k]!==false;

 const baseApply=apply;
 apply=()=>{
  baseApply();
  const b=document.body, cl=(c,v)=>b.classList.toggle(c,!!v);
  cl('dark',S.theme==='dark'||(S.theme==='system'&&dark.matches));
  b.style.fontFamily=FONTS[S.font_ui]||'';
  b.style.setProperty('--reply-font',S.font_reply==='serif'?FONTS.serif:'inherit');
  b.style.setProperty('--col',WIDTHS[S.width]||WIDTHS.narrow);
  cl('virtual',S.virtualize);cl('broadcast',S.broadcast);
  cl('motion-reduce',S.motion==='reduce');cl('motion-system',(S.motion||'system')==='system');
  cl('contrast-high',S.contrast==='high');cl('contrast-system',(S.contrast||'system')==='system');
 };
 dark.addEventListener('change',()=>{if(S)apply()});

 // ikon di menu dialog Settings
 const ICONS={general:'ui:settings',account:'ui:user',onoai:'app:memory',billing:'ui:card',upgrade:'ui:upgrade',appearance:'ui:eye',language:'ui:language',
  notifications:'ui:bell',wellbeing:'ui:heart',privacy:'ui:shield',projects:'ui:folder',library:'ui:library',explore:'ui:explore',
  capabilities:'ui:apps',plugins:'ui:plugin',code:'app:code',apps:'ui:monitor',help:'ui:help'};
 const baseMenu=drawMenu;
 drawMenu=()=>{
  baseMenu();
  el('smenu').querySelectorAll('button').forEach(b=>{
   const id=(b.getAttribute('onclick')||'').match(/openSettings\('(\w+)'\)/)?.[1];
   if(!ICONS[id])return;
   const [g,n]=ICONS[id].split(':');b.insertAdjacentHTML('afterbegin',icons[g](n));
  });
 };

 const sec=t=>`<h4 class="sec">${t}</h4>`;
 const opt=(label,note,control)=>row(`<span class="lbl">${label}${note?`<small>${note}</small>`:''}</span>`,control);
 const sel=(id,list,value)=>`<select id="${id}">${list.map(([v,n])=>`<option value="${esc(v)}" ${v===value?'selected':''}>${esc(n)}</option>`).join('')}</select>`;
 const toggle=(key,label,note,fallback)=>opt(label,note,sw('s_'+key,fallback===false?S[key]:on(key)));
 const binds=()=>el('spage').querySelectorAll('[id^="s_"]').forEach(x=>bind(x.id,x.id.slice(2)));

 PAGES.appearance={render(b){
  b.innerHTML='<h3>Appearance</h3>'
  +sec('General')
  +opt('Tema','',sel('s_theme',[['light','Terang'],['dark','Gelap'],['system','Ikuti sistem']],S.theme||'light'))
  +opt('Huruf antarmuka','Untuk seluruh tampilan: menu, sidebar, dan panel.',sel('s_font_ui',[['default','Default (Segoe UI)'],['system','Huruf sistem'],['arial','Arial'],['verdana','Verdana'],['serif','Serif']],S.font_ui||'default'))
  +opt('Huruf jawaban','Huruf balasan asisten.',sel('s_font_reply',[['sans','Sama dengan antarmuka'],['serif','Serif']],S.font_reply||'sans'))
  +opt('Ukuran huruf','',`<input type="number" id="s_font" min="12" max="22" value="${+S.font||15}">`)
  +opt('Lebar percakapan','Seberapa lebar percakapan dan kotak pesan.',sel('s_width',[['narrow','Sempit'],['medium','Sedang'],['wide','Lebar']],S.width||'narrow'))
  +sec('Aksesibilitas')
  +opt('Gerakan','Animasi dan transisi.',sel('s_motion',[['system','Ikuti sistem'],['reduce','Kurangi'],['full','Penuh']],S.motion||'system'))
  +opt('Kontras','',sel('s_contrast',[['system','Ikuti sistem'],['normal','Normal'],['high','Tinggi']],S.contrast||'system'))
  +toggle('auto_dismiss','Tutup pemberitahuan otomatis','Panel pemberitahuan singkat menutup sendiri.')
  +toggle('virtualize','Percakapan dinamis','Hanya pesan yang terlihat yang digambar. Berguna untuk chat panjang.',false)
  +toggle('scroll_on_send','Gulir ke bawah saat mengirim','Matikan agar posisi baca Anda tidak berpindah.')
  +toggle('single_keys','Pintasan satu tombol','Mulai mengetik di mana saja untuk menulis pesan, dan tekan / untuk mencari.');
  binds()}};

 PAGES.capabilities={async render(box){
  const voices=(window.speechSynthesis?.getVoices()||[]).map(v=>[v.name,v.name+' ('+v.lang+')']);
  box.innerHTML='<h3>Capabilities</h3>'
  +toggle('charts','Bagan dan diagram di chat','Gambar SVG dari jawaban ditampilkan langsung.')
  +toggle('code_files','Jadikan kode panjang sebagai file','Blok kode 8 baris atau lebih bisa dipreview dan diunduh.')
  +toggle('auto_preview','Buka preview otomatis','File hasil langsung tampil di panel kanan.')
  +toggle('web','Pencarian web','Hanya teks pertanyaan yang dikirim ke sumber pencarian.')
  +sec('Suara')
  +opt('Mikrofon','Diatur di pengaturan suara Windows.','<span class="muted">Sama dengan sistem</span>')
  +opt('Bahasa dikte','',sel('s_dictation',[['','Otomatis (Indonesia)'],['id-ID','Bahasa Indonesia'],['en-US','English']],S.dictation||''))
  +opt('Suara pembaca','Suara yang terpasang di komputer ini.',sel('s_voice',[['','Otomatis'],...voices],S.voice||''))
  +opt('Kecepatan baca','',sel('s_rate',[['0.8','Lambat'],['1','Normal'],['1.25','Cepat'],['1.5','Sangat cepat']],String(S.rate||'1')))
  +sec('Lanjutan')
  +opt('Plugin di chat baru','Aktifkan Code dan Blender sesuai kebutuhan.','<button id="to-plugins">Kelola plugin</button>')
  +sec('Skill backend')+'<div id="skills"><p class="muted">Memuat…</p></div>';
  binds();
  el('to-plugins').onclick=()=>openSettings('plugins');
  const r=await api().plugins();if(page!=='capabilities'||!el('skills'))return;
  el('skills').innerHTML=r.ok?r.items.map(i=>row(esc(i.name),i.enabled?'Aktif':'Nonaktif')).join(''):`<div class="error">${esc(r.error)}</div>`}};

 PAGES.notifications={render(b){
  b.innerHTML='<h3>Notifications</h3>'
  +sec('Notifikasi Windows')
  +toggle('notify_done','Jawaban selesai','Muncul saat jendela OnoAI tidak sedang dipakai.')
  +toggle('notify_attention','Butuh perhatian','Saat jawaban gagal dan perlu dicoba lagi.')
  +toggle('notify_update','Versi baru tersedia','')
  +sec('Di dalam aplikasi')
  +toggle('sound','Bunyi saat balasan selesai','',false)
  +toggle('update_auto','Pasang update otomatis saat OnoAI dibuka','',false)
  +sec('Email')+'<p class="muted">Notifikasi email, sebutan, komentar, dan artifact yang dibagikan belum tersedia: OnoAI berjalan di komputer Anda tanpa akun online.</p>';
  binds()}};

 const size=n=>n>1e9?(n/1e9).toFixed(1)+' GB':(n/1e6).toFixed(0)+' MB';
 PAGES.apps={async render(box){
  box.innerHTML='<h3>Apps &amp; extensions</h3><p class="muted">Memuat…</p>';
  const a=await api().app_info();if(page!=='apps')return;
  const keys=[['Ctrl+N','Chat baru'],['Ctrl+K','Cari'],['/','Cari (pintasan satu tombol)'],['Enter','Kirim pesan'],['Shift+Enter','Baris baru'],['Ctrl+V','Tempel gambar']];
  box.innerHTML='<h3>Apps &amp; extensions</h3>'
  +sec('Aplikasi desktop')
  +opt('Versi aplikasi','',`<span>${a.version?'V.'+esc(a.version):'-'}</span>`)
  +opt('Kanal rilis','',`<span>${a.installed?'Stable':'Pengembangan'}</span>`)
  +opt('Jalankan saat Windows menyala',a.installed&&a.windows?'':'Hanya untuk aplikasi yang dipasang lewat setup.',sw('startup',a.startup,!(a.installed&&a.windows)))
  +toggle('keep_awake','Jaga komputer tetap menyala','Selama OnoAI terbuka. Menutup layar laptop tetap membuatnya tidur.',false)
  +toggle('ask_download','Tanyakan lokasi simpan','Matikan agar file langsung masuk ke folder unduhan.')
  +opt('Folder unduhan',`<span id="dir">${esc(a.download_dir)}</span>`,'<button id="pick">Pilih folder</button>')
  +opt('Ruang yang dipakai','Aplikasi dan data. Model Ollama tidak dihitung.','<button id="du">Hitung</button>')
  +toggle('broadcast','Mode siaran','Menyamarkan nama akun, ID, dan token saat berbagi layar. Isi chat tetap terlihat.',false)
  +sec('Pintasan keyboard')+keys.map(([k,n])=>row(esc(n),`<kbd>${esc(k)}</kbd>`)).join('')
  +sec('Ekstensi')
  +opt('Aplikasi dan alat di komputer','Blender dan Code diatur di Plugins.','<button id="to-plugins">Kelola plugin</button>')
  +opt('Aplikasi HP','','<button disabled>Segera hadir</button>')
  +opt('Ekstensi browser','','<button disabled>Segera hadir</button>')
  +'<p class="muted" id="apps-msg" role="status"></p>';
  binds();
  el('startup').onchange=async e=>{const t=e.target,r=await api().set_startup(t.checked);if(!r.ok){t.checked=!t.checked;el('apps-msg').textContent=r.error}};
  el('pick').onclick=async()=>{const d=await api().choose_folder();if(d){S.download_dir=d;put();el('dir').textContent=d}};
  el('du').onclick=async e=>{const b=e.target;b.disabled=true;b.textContent='Menghitung…';const r=await api().disk_usage();b.textContent=`Aplikasi ${size(r.app)} · data ${size(r.data)}`};
  el('to-plugins').onclick=()=>openSettings('plugins');
 }};

 // diagram SVG di jawaban digambar; sebagai <img> skrip di dalamnya tidak dijalankan
 const baseMd=md;
 md=t=>S?.charts===false?baseMd(t):String(t).split(/(^```svg[^\n]*\n[\s\S]*?^```[^\n]*$)/m).map((p,i)=>{
  if(!(i%2))return baseMd(p);
  const svg=p.replace(/^.*\n/,'').replace(/\n?```[^\n]*$/,'');
  return `<img class="diagram" alt="Diagram" src="data:image/svg+xml;charset=utf-8,${encodeURIComponent(svg)}">`+baseMd(p);
 }).join('');

 const baseCode=docPanel.codeFiles;
 docPanel.codeFiles=t=>on('code_files')?baseCode(t):[];

 const tell=(title,body)=>{if(!document.hasFocus())api().notify(title,body)};
 const baseEvent=onEvent;
 onEvent=(id,e)=>{
  const mine=run&&run.id===id, m=mine?run.m:null, title=mine?chats.find(c=>c.id===run.chat)?.title:'';
  const open=docPanel.open;
  if(!on('auto_preview'))docPanel.open=()=>{};
  try{baseEvent(id,e)}finally{docPanel.open=open}
  if(mine&&e.type==='done'){
   if(m.error){if(on('notify_attention'))tell('OnoAI butuh perhatian',m.error)}
   else if(on('notify_done'))tell('Jawaban selesai',title);
  }
 };
 let told=false;
 new MutationObserver(()=>{
  if(!told&&document.getElementById('upd-open').classList.contains('has-update')&&S&&on('notify_update')){told=true;tell('OnoAI','Versi baru tersedia.')}
 }).observe(document.getElementById('upd-open'),{attributes:true,attributeFilter:['class']});

 // hanya panel pemberitahuan; panel berisi isian tidak ikut ditutup
 const BRIEF=['Share','Istirahat','Suara','File terlalu besar'];
 let timer=null;
 const basePanel=panel;
 panel=(t,html)=>{
  clearTimeout(timer);basePanel(t,html);
  if(on('auto_dismiss')&&BRIEF.includes(t))timer=setTimeout(()=>{if(side.querySelector('h3')?.textContent===t)side.style.display='none'},8000);
 };

 addEventListener('keydown',e=>{
  if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();if(!document.querySelector('dialog[open]'))searchUI.open();return}
  if(!on('single_keys')||e.ctrlKey||e.metaKey||e.altKey||e.isComposing||e.key.length!==1||e.key===' ')return;
  if(document.querySelector('dialog[open]')||e.target.closest?.('input,textarea,select,[contenteditable]'))return;
  if(e.key==='/'){e.preventDefault();searchUI.open()}else input.focus();
 });
})();
