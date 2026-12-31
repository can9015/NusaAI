// Melengkapi halaman Settings. Halaman yang sudah ada hanya ditambah, tidak diganti.
(()=>{
 const sec=t=>`<h4 class="sec">${t}</h4>`, note=t=>`<p class="muted">${t}</p>`, q=s=>el('spage').querySelector(s);
 const soon='<button disabled>Segera hadir</button>';
 const extend=(id,add)=>{const base=PAGES[id].render;PAGES[id].render=async function(b){await base.call(this,b);if(page===id)add(b)}};
 const append=(b,html)=>b.insertAdjacentHTML('beforeend',html);
 const confirm2=(btn,run)=>btn.onclick=()=>{if(btn.dataset.ok)return run();btn.dataset.ok=1;btn.textContent='Klik lagi'};
 const save_=(name,text)=>api().export(name,text);
 const items=()=>chats.flatMap(c=>c.messages.flatMap(m=>[
  ...(m.files||[]).map(f=>({c,m,key:'files',o:f,name:f.name})),
  ...(m.art||[]).map(a=>({c,m,key:'art',o:a,name:(a.title||'hasil')+'.'+(a.image?'png':a.format||'docx')}))]));

 MENU.push(['onoai','Your OnoAI']);
 PAGES.onoai={render(b){
  b.innerHTML='<h3>Your OnoAI</h3>'+sec('Instructions')
   +note('Dipakai OnoAI di setiap chat. Maksimal 1.500 karakter.')+`<textarea id="instr" maxlength="1500" rows="5" placeholder="Contoh: jawab dalam Bahasa Indonesia, ringkas.">${esc(S.instructions||'')}</textarea>`
   +sec('Memory')+row('Ingat percakapan lain',sw('mem',S.memory))
   +sec('Tentang saya')+note('Bisa juga ditempel dari ringkasan memory asisten AI lain.')+`<textarea id="about" maxlength="1500" rows="4">${esc(S.about||'')}</textarea>`
   +row('Ekspor instruksi dan catatan (.md)','<button id="mexp">Ekspor</button>');
  bind('instr','instructions');bind('about','about');bind('mem','memory');
  el('mexp').onclick=()=>save_('onoai-memory.md',`# Instructions\n\n${S.instructions||''}\n\n# Tentang saya\n\n${S.about||''}\n`);
 }};

 extend('privacy',b=>{
  append(b,sec('Data Anda')+row('Ekspor semua chat (.json)','<button id="xall">Ekspor</button>')+row('File yang diunggah dan dibuat','<button id="xlib">Kelola</button>')
   +sec('Transparansi')+note('Chat disimpan di komputer ini. OnoAI tidak melatih model dari chat Anda dan tidak memakai lokasi Anda. Rincian ada di Help.'));
  el('xall').onclick=()=>save_('onoai-chats.json',JSON.stringify(chats,null,1));
  el('xlib').onclick=()=>openSettings('library');
 });

 const DAYS=['Min','Sen','Sel','Rab','Kam','Jum','Sab'];
 extend('wellbeing',b=>{
  const days=S.quiet_days||[], mine=chats.flatMap(c=>c.messages).filter(m=>m.role==='user').length;
  append(b,sec('Quiet hours')+row('Aktifkan',sw('qon',S.quiet_on))
   +row('Dari – sampai',`<span><input type="time" id="qfrom" value="${S.quiet_from||'22:00'}"> <input type="time" id="qto" value="${S.quiet_to||'06:00'}"></span>`)
   +row('Hari',`<span class="days">${DAYS.map((d,i)=>`<button data-d="${i}" class="${days.includes(i)?'on':''}">${d}</button>`).join('')}</span>`)
   +sec('Laporan Anda')+row('Jumlah chat',chats.length)+row('Pesan yang Anda kirim',mine)+row('Chat mode proyek',chats.filter(c=>c.project).length)+row('File di library',items().length));
  bind('qon','quiet_on');bind('qfrom','quiet_from');bind('qto','quiet_to');
  b.querySelectorAll('[data-d]').forEach(x=>x.onclick=()=>{const i=+x.dataset.d,l=S.quiet_days||[];S.quiet_days=l.includes(i)?l.filter(n=>n!==i):[...l,i];x.classList.toggle('on');put()});
 });
 let warned='';
 setInterval(()=>{
  if(!S?.quiet_on)return;
  const d=new Date(), t=d.toTimeString().slice(0,5), from=S.quiet_from||'22:00', to=S.quiet_to||'06:00';
  const inside=from<to?t>=from&&t<to:t>=from||t<to;
  if(inside&&(S.quiet_days||[]).includes(d.getDay())&&warned!==d.toDateString()){warned=d.toDateString();panel('Quiet hours','Ini jam tenang Anda. Pertimbangkan untuk beristirahat.')}
 },30000);

 const TYPES={Image:/\.(png|jpe?g|webp|gif|svg|bmp)$/i,Dokumen:/\.(docx?|pdf|xlsx?|pptx?|csv|txt|md)$/i,ZIP:/\.(zip|rar|7z|gz)$/i,Code:/\.(py|js|ts|html|css|json|sql|ps1|bat|sh|ya?ml|toml)$/i};
 const typeOf=n=>Object.keys(TYPES).find(k=>TYPES[k].test(n))||'Lainnya';
 // gambar ditampilkan sebagai thumbnail, bukan baris daftar
 const src=i=>i.o.image||(String(i.o.data||'').startsWith('data:image/')?i.o.data:'')
  ||(i.o.format==='svg'&&i.o.document?'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(i.o.document):'');
 const grid=list=>{const cards=list.map((i,n)=>src(i)?`<figure title="${esc(i.name)} - ${esc(i.c.title)}"><button data-open="${n}" aria-label="Buka chat ${esc(i.c.title)}"><img loading="lazy" src="${esc(src(i))}" alt="${esc(i.name)}"></button><input type="checkbox" data-n="${n}" aria-label="Pilih ${esc(i.name)}"></figure>`:'').join('');
  return cards&&`<div class="gallery">${cards}</div>`};
 let tab='All';
 PAGES.library={async render(b){
  const all=items(), shown=all.filter(i=>tab==='All'||typeOf(i.name)===tab), picked=new Set();
  b.innerHTML='<h3>Your library</h3><nav class="tabs">'+['All',...Object.keys(TYPES),'Lainnya'].map(t=>`<button data-t="${t}" class="${t===tab?'on':''}">${t}</button>`).join('')+'</nav>'
   +row('<label><input type="checkbox" id="lall"> Pilih semua</label>','<button id="ldel" disabled>Hapus</button>')
   +grid(shown)
   +(shown.map((i,n)=>src(i)?'':row(`<label class="file"><input type="checkbox" data-n="${n}"> ${icons.file(i.name)} <span>${esc(i.name)}<small class="muted">${esc(i.c.title)}</small></span></label>`,`<button data-open="${n}">Buka chat</button>`)).join(''))
   +(shown.length?'':note('Belum ada file di tab ini.'))
   +sec('Penyimpanan')+row('Folder unduhan<br><small class="muted" id="ldir"></small>','<button id="lpick">Pilih folder</button>')
   +note('Hapus hanya mengeluarkan file dari chat. File yang sudah diunduh tetap ada di folder.');
  const boxes=[...b.querySelectorAll('[data-n]')], del=el('ldel');
  const sync=()=>{picked.clear();boxes.forEach(x=>x.checked&&picked.add(+x.dataset.n));del.disabled=!picked.size;del.textContent=picked.size?`Hapus (${picked.size})`:'Hapus';delete del.dataset.ok;el('lall').checked=!!boxes.length&&picked.size===boxes.length};
  boxes.forEach(x=>x.onchange=sync);
  el('lall').onchange=e=>{boxes.forEach(x=>x.checked=e.target.checked);sync()};
  confirm2(del,()=>{picked.forEach(n=>{const i=shown[n];i.m[i.key]=i.m[i.key].filter(x=>x!==i.o)});save();render();this.render(b)});
  b.querySelectorAll('[data-t]').forEach(x=>x.onclick=()=>{tab=x.dataset.t;this.render(b)});
  b.querySelectorAll('[data-open]').forEach(x=>x.onclick=()=>{dlg.close();open_(shown[+x.dataset.open].c.id)});
  el('lpick').onclick=async()=>{const d=await api().choose_folder();if(d){S.download_dir=d;put();el('ldir').textContent=d}};
  const info=await api().app_info();if(el('ldir'))el('ldir').textContent=info.download_dir;
 }};

 const IDEAS={Menulis:['Buat surat penawaran singkat','Rapikan tulisan berikut agar lebih sopan:'],'Kerja & file':['Buat tabel Excel anggaran bulanan','Buat dokumen Word notulen rapat'],
  Code:['Buat fungsi python untuk mengganti nama banyak file','Jelaskan error berikut:'],Belajar:['Jelaskan cara kerja AI lokal dengan sederhana','Buat 5 soal latihan tentang jaringan komputer']};
 PAGES.explore={render(b){
  const list=Object.values(IDEAS).flat();
  b.innerHTML='<h3>Explore</h3>'+Object.entries(IDEAS).map(([k,v])=>sec(k)+v.map(t=>row(t,`<button data-i="${list.indexOf(t)}">Coba</button>`)).join('')).join('');
  b.querySelectorAll('[data-i]').forEach(x=>x.onclick=()=>{dlg.close();open_(null);input.value=list[x.dataset.i];input.focus()});
 }};

 extend('billing',b=>{
  append(b,row('Status',S.plan==='pro'?'Pro':'Free, tanpa tagihan')+row('Metode pembayaran',soon)+sec('Riwayat tagihan')+note('Belum ada tagihan.')+row('Paket dan harga','<button id="bup">Lihat paket</button>'));
  el('bup').onclick=()=>openSettings('upgrade');
 });
 extend('upgrade',b=>append(b,sec('Perbandingan batas')+'<table class="cmp"><tr><th></th><th>Free</th><th>Pro (rencana)</th></tr>'
  +[['Karakter per pesan','8.000','Lebih besar'],['Lampiran per pesan','8','Lebih banyak'],['Ukuran per file','20 MB','Lebih besar'],['Model','Lokal','Lokal + cloud'],['Sinkronisasi','–','Ya']]
   .map(r=>'<tr>'+r.map(c=>`<td>${c}</td>`).join('')+'</tr>').join('')+'</table>'));
 extend('account',b=>{
  append(b,row('Email',esc(S.email||'Belum masuk'))+row('Paket','<button id="aup">'+(S.plan==='pro'?'Pro':'Free')+'</button>')+row('Keluar',soon)
   +row('Hapus akun<br><small class="muted">Akun online belum ada.</small>','<button id="ahelp">Cara hapus data</button>'));
  el('aup').onclick=()=>openSettings('upgrade');el('ahelp').onclick=()=>openSettings('help');
 });
 extend('code',b=>{
  append(b,row('Jadikan kode panjang sebagai file',sw('cfile',S.code_files!==false))+row('Buka preview otomatis',sw('cprev',S.auto_preview!==false))+row('Plugin Code',sw('cplug',S.plugins.code)));
  bind('cfile','code_files');bind('cprev','auto_preview');el('cplug').onchange=e=>{S.plugins.code=e.target.checked;put()};
 });
 extend('plugins',b=>append(b,sec('Fitur bawaan')+[['Baca & buat file','Word, PDF, Excel, PowerPoint'],['Remove BG','Hapus latar gambar'],['Pencarian web','Atur di Capabilities'],['Clipboard','Tempel gambar']]
  .map(([n,d])=>row(`<b>${n}</b><br><span class="muted">${d}</span>`,'Tersedia')).join('')+sec('Plugin tambahan')+row('Pasang plugin lain',soon)));
})();
