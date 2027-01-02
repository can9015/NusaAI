// Settings > Plugins: satu kartu per plugin. Tombol + bila belum terhubung, panah bila sudah.
PAGES.plugins=(()=>{
 const MODES=[['ask','Selalu tanya','Tanya sebelum membaca atau membuat perubahan.','Bawaan'],
  ['read','Izinkan alat baca','Baca tanpa bertanya, tanya sebelum menyusun atau menyimpan perbaikan.',''],
  ['low','Izinkan alat berisiko rendah','Baca dan susun usulan tanpa bertanya, tanya sebelum menyimpan berkas.',''],
  ['all','Izinkan semua','Tanpa bertanya. Perintah audit di chat langsung berjalan.','Risiko lebih tinggi']];
 const open=new Set(), perm=new Set();
 let box=null, blender={}, access={folders:[],permissions:{}}, repos=null, message='';

 const button=(act,label,extra='',cls='')=>`<button type="button" class="${cls}" data-pl="${act}" ${extra}>${label}</button>`;
 const info=(k,v)=>`<div class="pl-line"><span class="muted">${k}</span><span>${v}</span></div>`;
 const link=(url,label)=>`<a href="${esc(url)}" target="_blank">${label}</a>`;

 function card({id,icon,name,desc,on,body}){
  const shown=open.has(id);
  return `<div class="pl${shown?' open':''}" data-card="${id}"><div class="pl-head">
   ${button('toggle',`<span class="pl-logo">${icon}</span><span><b>${name}</b><small class="muted">${desc}</small></span>`,`data-id="${id}" aria-expanded="${shown}"`,'pl-title')}
   ${on?button('toggle',icons.ui('down'),`data-id="${id}" aria-label="Rincian ${name}"`,'pl-act pl-chev')
      :button('add',icons.ui('plus'),`data-id="${id}" aria-label="Hubungkan ${name}" title="Hubungkan"`,'pl-act')}
   </div>${shown?`<div class="pl-body">${body}</div>`:''}</div>`;
 }

 function permission(plugin){
  const now=access.permissions?.[plugin]||'ask', shown=perm.has(plugin);
  return `<div class="pl-perm">${button('perm',`${icons.ui('shield')}<span><b>Izin</b><small class="muted">Kapan OnoAI harus meminta persetujuan</small></span>
    <span class="pl-now">${MODES.find(x=>x[0]===now)[1]}</span>`,`data-id="${plugin}" aria-expanded="${shown}"`,'pl-title')}
   ${shown?`<div class="pl-modes" role="radiogroup">${MODES.map(([id,title,text,tag])=>button('mode',
     `<span class="pl-tick">${id===now?icons.ui('check'):''}</span><span><b>${title}</b>${tag?` <em class="${id==='all'?'warn':''}">${tag}</em>`:''}<small class="muted">${text}</small></span>`,
     `role="radio" aria-checked="${id===now}" data-id="${plugin}" data-mode="${id}"`,'pl-mode')).join('')}</div>`:''}</div>`;
 }

 function github(){
  if(!access.github)return `<p>Hubungkan dengan fine-grained token (izin <b>Contents: Read-only</b>). Repo publik tetap bisa diaudit tanpa token.</p>
   <div class="pl-form"><input type="password" id="gh-token" autocomplete="off" placeholder="github_pat_…">${button('gh-on','Hubungkan','','primary')}</div>
   <p class="muted" id="gh-msg">${esc(message)||'Token disimpan terenkripsi di komputer ini.'}</p>`
   +`<p>${link('https://github.com/settings/personal-access-tokens/new','Buat token di GitHub')}</p>`+permission('github');
  const user=/^[\w-]+$/.test(access.login)?access.login:'';
  const list=!repos?'<p class="muted">Memuat daftar repo…</p>':!repos.ok?`<p class="muted">${esc(repos.error)}</p>`
   :repos.items.length?`<div class="pl-repos">${repos.items.map((r,n)=>`<div class="pl-line"><span class="pl-repo">${icons.app('github')}<span>${esc(r.name)}<small class="muted">${r.private?'Privat':'Publik'}${r.language?' · '+esc(r.language):''}</small></span></span>${button('audit','Audit',`data-n="${n}"`)}</div>`).join('')}</div>`
   :'<p class="muted">Token ini belum diberi akses ke repo mana pun.</p>';
  return permission('github')
   +`<h5>Akun terhubung</h5><div class="pl-line"><span class="pl-user">${user?`<img src="https://github.com/${user}.png?size=64" alt="" onerror="this.remove()">`:''}<b>${esc(access.login)}</b></span>${button('gh-off','Putuskan')}</div>`
   +`<h5>Repositori</h5>${list}`
   +info('Akses repositori',link('https://github.com/settings/personal-access-tokens','Atur di GitHub'))
   +`<h5>Tentang</h5>`+info('Terhubung sejak',esc(access.since||'-'))+info('Kategori','Alat pengembang')+info('Situs',link('https://github.com/','github.com'))
   +info('Privasi','Token hanya dikirim ke api.github.com');
 }

 function folders(){
  return permission('local')+'<h5>Folder yang diizinkan</h5>'
   +(access.folders.length?access.folders.map((f,n)=>`<div class="pl-line"><span class="pl-path">${esc(f)}</span>${button('del','Cabut izin',`data-n="${n}"`)}</div>`).join(''):'<p class="muted">Belum ada.</p>')
   +`<div class="pl-form">${button('folder','Tambah folder')}</div><p class="muted">Hanya folder di daftar ini yang boleh dibaca, apa pun mode izinnya.</p>`;
 }

 function cards(){
  const on=S.plugins, simple=(id,icon,name,desc,body)=>({id,icon:icons.app(icon),name,desc,on:true,body});
  return '<h3>Plugins</h3><h4 class="sec">Koneksi &amp; mode</h4>'+[
   {id:'github',icon:icons.app('github'),name:'GitHub',desc:access.github?'Terhubung sebagai '+esc(access.login):'Audit kode di repositori',on:access.github,body:github()},
   {id:'local',icon:icons.app('folder'),name:'Folder PC',desc:access.folders.length?access.folders.length+' folder diizinkan':'Audit kode di komputer ini',on:!!access.folders.length,body:folders()},
   {id:'blender',icon:icons.app('blender'),name:'Blender',desc:on.blender?'Aktif':'Perintah 3D lewat MCP',on:!!on.blender,body:
     info('Aplikasi',blender.blender?'Terpasang':'Tidak terdeteksi')+info('MCP',blender.mcp?'Terpasang':'Tidak ada')+info('Status',esc(blender.state||'-'))
     +info('Aktif di chat',sw('p_blender',on.blender))+`<div class="pl-form">${button('connect','Koneksikan')}</div>
     <p class="muted">Bila belum tersambung: buka Blender, aktifkan add-on MCP, jalankan server-nya, lalu klik Koneksikan.</p>`},
   {id:'code',icon:icons.app('code'),name:'Code',desc:'Mode menulis dan menjalankan kode',on:!!on.code,body:info('Aktif di chat',sw('p_code',on.code))}
  ].map(card).join('')+'<h4 class="sec">Fitur bawaan</h4>'+[
   simple('chat','chat','Chat','Selalu aktif',info('Status','Selalu aktif')),
   simple('files','files','Baca &amp; buat file','Word, PDF, Excel, PowerPoint',info('Cara pakai','Lampirkan berkas lalu tanyakan isinya')),
   simple('remove_bg','remove_bg','Remove BG','Hapus latar gambar',info('Cara pakai','Buka menu Remove BG di sidebar')),
   simple('web','web','Pencarian web','Sumber terbuka',info('Pengaturan',button('caps','Buka Capabilities'))),
   simple('clip','clipboard','Clipboard','Tempel gambar',info('Cara pakai','Ctrl+V di kotak chat'))
  ].map(card).join('')+'<p class="muted">Plugin tambahan: segera hadir.</p>';
 }

 function draw(){
  if(page!=='plugins'||!box)return;
  const top=box.scrollTop;
  box.innerHTML=`<div id="pl">${cards()}</div>`;box.scrollTop=top;
  box.firstChild.onclick=click;
  for(const k of ['blender','code'])if(el('p_'+k))el('p_'+k).onchange=e=>{S.plugins[k]=e.target.checked;put();draw()};
  if(open.has('github')&&access.github&&!repos)loadRepos();
 }
 let loading=false;
 async function loadRepos(){
  if(loading)return;loading=true;
  try{repos=await api().github_repos()}catch(e){repos={ok:false,error:'Daftar repo gagal dimuat.'}}
  loading=false;draw();
 }
 const refresh=async()=>{access=await auditUI.load();draw()};

 async function click(e){
  const b=e.target.closest('button[data-pl]');if(!b)return;
  const {pl:act,id,mode,n}=b.dataset;
  if(act==='toggle'){open.has(id)?open.delete(id):open.add(id);draw()}
  else if(act==='add'){
   open.add(id);
   if(id==='local'&&await api().audit_add_folder())return refresh();
   if(id==='code'||id==='blender'){S.plugins[id]=true;put()}
   if(id==='blender')blender=await api().blender_status();
   draw();if(id==='github')el('gh-token')?.focus();
  }
  else if(act==='perm'){perm.has(id)?perm.delete(id):perm.add(id);draw()}
  else if(act==='mode'){await api().audit_set_permission(id,mode);perm.delete(id);refresh()}
  else if(act==='gh-on'){
   const token=el('gh-token').value;b.disabled=true;el('gh-msg').textContent='Memeriksa…';
   const r=await api().github_connect(token);
   message=r.ok?'':r.error;repos=null;
   if(r.ok){connectUI.reset();refresh()}else{b.disabled=false;el('gh-msg').textContent=r.error}
  }
  else if(act==='gh-off'){await api().github_disconnect();connectUI.reset();repos=null;message='';refresh()}
  else if(act==='folder'){if(await api().audit_add_folder())refresh()}
  else if(act==='del'){await api().audit_remove_folder(access.folders[n]);refresh()}
  else if(act==='connect'){b.disabled=true;blender=await api().blender_status();draw()}
  else if(act==='caps')openSettings('capabilities');
  else if(act==='audit'&&!busy){const url=repos.items[n].url;dlg.close();open_(null);input.value='audit '+url;send()}
 }

 return {async render(b){
  box=b;b.innerHTML='<h3>Plugins</h3><p>Memeriksa…</p>';
  [blender,access]=await Promise.all([api().blender_status(),auditUI.load()]);
  draw();
 }};
})();
