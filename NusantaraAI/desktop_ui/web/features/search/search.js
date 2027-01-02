// Dialog Search: mencari dan membuka chat, hasil file, kode, dan proyek.
const searchUI=(()=>{
 const TABS=[['all','All'],['progress','Progress'],['artifacts','Artifacts'],['sessions','Sessions'],['code','Code'],['project','Project'],['scheduled','Scheduled']];
 const CODE=['py','js','ts','html','css','json','sql','ps1','bat','sh','xml','yml'];
 const box=document.body.appendChild(document.createElement('dialog'));
 box.id='search';box.setAttribute('aria-label','Search');
 box.innerHTML=`<header><h3>Search</h3><button type="button" id="search-x" title="Tutup" aria-label="Tutup">${icons.ui('close')}</button></header>
 <input id="search-q" type="search" placeholder="Cari chat, file, atau proyek…" autocomplete="off">
 <nav role="tablist">${TABS.map(([id,n])=>`<button type="button" role="tab" data-tab="${id}">${n}</button>`).join('')}</nav>
 <section></section>`;
 const input_=box.querySelector('#search-q'), body=box.querySelector('section');
 let tab='all', runs=[];

 const has=(...parts)=>parts.join(' ').toLowerCase().includes(input_.value.trim().toLowerCase());
 const close=()=>box.close();
 const go=fn=>()=>{close();fn()};
 function item(icon,title,note,run){
  runs.push(run);
  return `<button type="button" class="s-item" data-i="${runs.length-1}">${icon}<span class="s-title">${esc(title)}</span><span class="muted">${esc(note||'')}</span></button>`;
 }
 const block=(title,rows,empty)=>`<h4>${title}</h4>${rows.join('')||`<p class="muted">${empty}</p>`}`;
 const date=c=>{const t=+c.id.slice(1);return t?new Date(t).toLocaleDateString('id-ID',{day:'numeric',month:'short'}):''};
 const found=()=>chats.filter(c=>has(c.title,c.project||'',...c.messages.map(m=>m.text)));
 const chatRow=c=>item(icons.app('chat'),c.title,[c.project,date(c)].filter(Boolean).join(' · '),go(()=>open_(c.id)));

 // semua file hasil asisten, terbaru dulu
 const outputs=list=>list.flatMap(c=>c.messages.flatMap(m=>(m.art||[]).filter(a=>a.document!==undefined||a.image).map(a=>({c,a})))).reverse();
 const artRow=({c,a})=>item(icons.file('x.'+(a.image?'png':a.format||'docx')),a.title||'Hasil',c.title,go(()=>{open_(c.id);docPanel.open(a)}));
 const arts=list=>outputs(list).filter(({c,a})=>has(a.title||'',a.format||'',c.title)).map(artRow);

 function useProject(name){project.value=name;open_(null)}

 const VIEWS={
  all(){
   const actions=[['ui:plus','New chat',()=>open_(null)],['ui:folder','Projects',()=>filterProject()],['ui:library','Your library',()=>library()],
    ['app:remove_bg','Remove BG',()=>removeBg.toggle(true)],['ui:plugin','Plugins',()=>openSettings('plugins')],['ui:settings','Settings',()=>openSettings('account')]];
   return block('Recents',found().slice(0,8).map(chatRow),'Belum ada chat yang cocok.')
    +block('Action',actions.filter(a=>has(a[1])).map(([i,n,f])=>{const [g,k]=i.split(':');return item(icons[g](k),n,'',go(f))}),'Tidak ada aksi yang cocok.');
  },
  progress(){
   const c=chat()||chats[0];
   if(!c)return '<p class="muted">Belum ada sesi. Mulai chat dulu.</p>';
   const msgs_=c.messages;
   const used=[...msgs_.flatMap(m=>m.files||[]).map(f=>({icon:icons.file(f.name),name:f.name,note:'Lampiran'})),
    ...msgs_.flatMap(m=>m.steps||[]).filter(s=>s.id!=='think').map(s=>({icon:icons.ui('check'),name:s.label,note:'Skill'}))];
   const links=msgs_.flatMap(m=>m.sources||[]).filter(s=>/^https?:\/\//.test(s.url)&&has(s.title||'',s.url));
   const memory=[...new Set(msgs_.flatMap(m=>m.memory||[]))].filter(t=>has(t));
   return `<p class="muted">Sesi: ${esc(c.title)}</p>`
    +block('Output',outputs([c]).filter(({a})=>has(a.title||'',a.format||'')).map(artRow),'Belum ada file hasil.')
    +block('Used in this session',used.filter(u=>has(u.name)).map(u=>item(u.icon,u.name,u.note,go(()=>open_(c.id)))),'Belum ada file atau skill yang dipakai.')
    +block('Web Search',links.map(s=>`<a class="s-item" href="${esc(s.url)}" target="_blank">${icons.site(s.provider)}<span class="s-title">${esc(s.title||s.url)}</span><span class="muted">${esc(s.url)}</span></a>`),'Belum ada pencarian web.')
    +block('Memory',memory.map(t=>`<div class="s-item">${icons.app('memory')}<span class="s-title">${esc(t)}</span></div>`),'Belum ada ingatan yang dipakai.');
  },
  artifacts:()=>block('Artifacts',arts(chats),'Belum ada file hasil.'),
  sessions:()=>block('Sessions',found().map(chatRow),'Belum ada sesi.'),
  code(){
   const files_=outputs(chats).filter(({c,a})=>CODE.includes(a.format)&&has(a.title||'',c.title)).map(artRow);
   const talks=found().filter(c=>c.messages.some(m=>/```/.test(m.text))).map(chatRow);
   return block('File kode',files_,'Belum ada file kode.')+block('Chat berisi kode',talks,'Belum ada chat berisi kode.');
  },
  project(){
   const names=[...project.options].map(o=>o.value).filter(Boolean);
   const rows=names.filter(n=>has(n)).map(n=>item(icons.ui('folder'),n,chats.filter(c=>c.project===n).length+' chat'+(project.value===n?' · aktif':''),go(()=>useProject(n))));
   if(rows.length||project.value)rows.unshift(item(icons.ui('library'),'Semua proyek',project.value?'':'aktif',go(()=>useProject(''))));
   return block('Project',rows,'Belum ada proyek.')+item(icons.ui('plus'),'Proyek baru','',go(()=>newProject()));
  },
  scheduled:()=>'<h4>Scheduled</h4><p class="muted">Belum ada tugas terjadwal. Fitur penjadwalan belum tersedia di OnoAI.</p>'
 };

 function draw(){
  runs=[];
  box.querySelectorAll('[data-tab]').forEach(b=>{const on=b.dataset.tab===tab;b.classList.toggle('on',on);b.setAttribute('aria-selected',on)});
  body.innerHTML=VIEWS[tab]();
 }
 function open(id){tab=id||'all';input_.value='';if(!box.open)box.showModal();draw();input_.focus()}

 box.addEventListener('click',e=>{
  // klik di latar gelap (di luar kotak dialog) menutup; klik di sela isi tidak
  const r=box.getBoundingClientRect(), outside=e.target===box&&(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom);
  if(outside||e.target.closest('#search-x'))return close();
  const t=e.target.closest('[data-tab]');
  if(t){tab=t.dataset.tab;body.scrollTop=0;return draw()}
  const i=e.target.closest('[data-i]');
  if(i)runs[+i.dataset.i]();
 });
 input_.oninput=draw;
 document.getElementById('search-btn').onclick=()=>open();
 // Ctrl+N jangan membuka chat baru di belakang dialog
 box.addEventListener('keydown',e=>e.stopPropagation());

 // Proyek yang sedang disaring ditulis di judul Recents, dengan tombol untuk melepasnya.
 const summary=document.querySelector('#recents summary');
 const baseRender=render;
 render=()=>{
  baseRender();
  const name=project.value;
  summary.innerHTML=name?`Recents · ${esc(name)} <span class="clear-project" title="Tampilkan semua proyek">${icons.ui('close')}</span>`:'Recents';
 };
 summary.addEventListener('click',e=>{if(!e.target.closest('.clear-project'))return;e.preventDefault();project.value='';render()});
 return {open};
})();
