library=()=>openSettings('library');
filterProject=()=>openSettings('projects');
const projectNames=()=>[...project.options].map(o=>o.value).filter(Boolean);
addEventListener('pywebviewready',async()=>{(await api().get_settings()).projects?.forEach(addProject)});
PAGES.projects={render(b){
 b.innerHTML='<h3>Projects</h3>'+row('<input id="pname" placeholder="Nama proyek baru">','<button id="padd">Buat</button>')
 +(projectNames().map((n,i)=>row(`${esc(n)} <span class="muted">${chats.filter(c=>c.project===n).length} chat</span>`,`<button data-i="${i}">Buka</button>`)).join('')||'<p class="muted">Belum ada proyek.</p>');
 const use=n=>{project.value=n;dlg.close();open_(null)};
 el('padd').onclick=()=>{const n=el('pname').value.trim();if(!n)return;addProject(n);S.projects=projectNames();put();use(n)};
 b.querySelectorAll('[data-i]').forEach(x=>x.onclick=()=>use(projectNames()[x.dataset.i]))}};
PAGES.library={render(b){
 b.innerHTML='<h3>Your library</h3>'+(chats.flatMap(c=>c.messages.flatMap(m=>m.files||[])).map(f=>chip(f,-1)).join('')||'<p class="muted">File yang Anda lampirkan di chat muncul di sini.</p>')}};
const IDEAS=['Jelaskan cara kerja AI lokal dengan sederhana','Buat fungsi python untuk menghitung luas lingkaran','Bantu saya menyusun rencana kerja minggu ini'];
PAGES.explore={render(b){
 b.innerHTML='<h3>Explore</h3>'+IDEAS.map((t,i)=>row(t,`<button data-i="${i}">Coba</button>`)).join('');
 b.querySelectorAll('[data-i]').forEach(x=>x.onclick=()=>{dlg.close();open_(null);input.value=IDEAS[x.dataset.i];input.focus()})}};
