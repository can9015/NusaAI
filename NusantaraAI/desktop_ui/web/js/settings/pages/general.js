PAGES.billing={render(b){b.innerHTML='<h3>Billing</h3>'+row('Paket','Lokal (tanpa tagihan)')}};
PAGES.appearance={render(b){
 b.innerHTML='<h3>Appearance</h3>'+row('Tema',`<select id="theme"><option value="light">Terang</option><option value="dark">Gelap</option></select>`)+row('Ukuran huruf',`<input type="number" id="font" min="12" max="22" value="${+S.font}">`);
 el('theme').value=S.theme;bind('theme','theme');bind('font','font')}};
PAGES.capabilities={async render(b){
 b.innerHTML='<h3>Capabilities</h3><p>Memuat…</p>';
 const r=await api().plugins();if(page!=='capabilities')return;
 b.innerHTML='<h3>Capabilities backend</h3>'+(r.ok?r.items.map(i=>row(esc(i.name),i.enabled?'Aktif':'Nonaktif')).join(''):`<div class="error">${esc(r.error)}</div>`)}};
PAGES.notifications={render(b){b.innerHTML='<h3>Notifications</h3>'+row('Bunyi saat balasan selesai',sw('sound',S.sound))+row('Pasang update otomatis saat OnoAI dibuka',sw('update_auto',S.update_auto));bind('sound','sound');bind('update_auto','update_auto')}};
PAGES.privacy={render(b){
 b.innerHTML='<h3>Privacy</h3>'+row('Simpan riwayat chat',sw('history',S.history))+row('Ingat percakapan lain',sw('memory',S.memory))+row('Pencarian web (hanya teks pertanyaan yang dikirim)',sw('web',S.web))+row('Hapus semua riwayat','<button id="wipe">Hapus</button>');
 bind('history','history');bind('memory','memory');bind('web','web');
 el('wipe').onclick=e=>{if(!e.target.dataset.armed){e.target.dataset.armed=1;return e.target.textContent='Klik lagi'}if(busy)stop();api().clear_history();chats=[];open_(null);e.target.textContent='Terhapus'}}};
PAGES.wellbeing={render(b){b.innerHTML='<h3>Wellbeing</h3>'+row('Pengingat istirahat (menit, 0 = mati)',`<input type="number" id="brk" min="0" value="${+S.break_minutes}">`);bind('brk','break_minutes')}};
PAGES.code={render(b){b.innerHTML='<h3>Code</h3>'+row('Bungkus baris kode panjang',sw('wrap',S.wrap));bind('wrap','wrap')}};
