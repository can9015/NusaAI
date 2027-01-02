// Audit kode: izin akses, daftar file, laporan bertahap, dan usulan perbaikan. Tidak mengubah sumber.
const auditUI=(()=>{
 let access={folders:[],github:false,login:'',permissions:{}};
 // mode izin per plugin: ask (selalu tanya), read, low (bawaan), all
 const mode=t=>access.permissions?.[t.type]||'low';
 const allowed=(m,step)=>{
  const level={ask:0,read:1,low:2,all:3}[mode(m.audit.target)];
  if(step==='fix'?level>=2:level>=3)return true;
  return confirm(step==='fix'?'Izinkan OnoAI menyusun usulan perbaikan untuk berkas ini?':'Izinkan OnoAI menyimpan berkas hasil perbaikan ke komputer ini?');
 };
 const load=async()=>{try{access=await api().audit_access()}catch(e){}return access};
 const leaf=p=>String(p).split(/[\\/]/).filter(Boolean).pop()||p;
 const name=t=>t.type==='github'?t.url.replace(/^https?:\/\/github\.com\//,''):t.root||'folder di PC';
 const btn=(act,i,label,cls='',extra='')=>`<button type="button" class="${cls}" data-au="${act}" data-i="${i}" ${extra}>${label}</button>`;
 const note=(m,icon,label,detail='')=>(m.trace||=[]).push({icon,label,detail,t:Date.now()});

 // ── laporan (disimpan di m.text supaya bisa disalin, diekspor, dan dibahas lanjut) ──
 function findingsOf(r){
  return r.checks.map(c=>`- [${c.level}] baris ${c.line}: ${c.message}`).join('\n');
 }
 function report(m){
  const a=m.audit, p=a.plan;
  let t=`### Audit ${p.label}${p.ref?' ('+p.ref+')':''}\n\n${p.total} berkas kode. Bahasa: ${p.languages.join(', ')}.`;
  if(a.summary)t+='\n\n'+a.summary;
  for(const r of a.results){
   t+=`\n\n### ${r.path}`;
   if(r.error){t+=`\n\n**Gagal diperiksa:** ${r.error}`;continue}
   t+=`\n\n${r.lines} baris${r.partial?' (hanya bagian awal yang dinilai model)':''}.`;
   t+=r.checks.length?`\n\n**Pemeriksaan pasti**\n\n${findingsOf(r)}`:'\n\n**Pemeriksaan pasti:** tidak ada masalah yang terdeteksi.';
   t+=r.review?`\n\n**Penilaian model (periksa kembali)**\n\n${r.review}`:'\n\n**Penilaian model:** tidak ada temuan.';
   if(r.fix)t+=`\n\n**Usulan perbaikan (belum diterapkan)**\n\n`+(r.fix.patch?'```diff\n'+r.fix.patch+'```':'Model tidak mengubah apa pun.')
    +(r.fix.warnings.length?`\n\nPeringatan pada hasil perbaikan:\n\n${findingsOf({checks:r.fix.warnings})}`:'');
  }
  m.text=t;
 }

 // ── pekerjaan berjalan: memakai indikator dan tombol stop yang sama dengan chat ──
 async function work(m,label,job){
  if(busy)return;
  const c=chat(), mine={id:'audit'+Date.now(),chat:c.id,m,start:Date.now()};
  busy=true;run=mine;m.error='';m.status=label;render();
  const alive=()=>run===mine;
  const call=async(...args)=>{
   const r=await api().audit_run(...args);
   if(!alive())throw 'stop';
   if(!r.ok)throw new Error(r.error);
   return r;
  };
  try{await job(call,alive)}
  catch(e){if(e!=='stop'&&alive()){m.error=e.message||String(e);note(m,'close','Gagal',m.error.slice(0,90))}}
  finally{
   m.seconds=(m.seconds||0)+Math.max(1,Math.round((Date.now()-mine.start)/1000));
   if(alive()){busy=false;run=null}
   save();render();
  }
 }

 function scan(m){
  work(m,'Menelusuri struktur…',async call=>{
   note(m,'search','Menelusuri struktur',name(m.audit.target));
   const p=await call('plan',m.audit.target);
   m.audit.plan=p;m.audit.stage='plan';m.audit.picked=p.files.slice(0,5).map(f=>f.path);
   note(m,'library',`Menemukan ${p.total} berkas kode`,p.structure.slice(0,6).join(', '));
   if(mode(m.audit.target)==='all'&&m.audit.auto&&m.audit.picked.length)setTimeout(()=>examine(m),0);
   m.text=`### ${p.label}\n\n${p.total} berkas kode. Bahasa: ${p.languages.join(', ')}.\n\n**Struktur**\n\n${p.structure.map(s=>'- '+s).join('\n')}\n\nPilih berkas yang mau diaudit.`;
  });
 }

 function examine(m){
  const a=m.audit;
  a.stage='running';
  a.results=a.results.filter(r=>!r.error); // berkas yang gagal dicoba lagi
  work(m,'Mengaudit…',async call=>{
   const todo=a.picked.filter(p=>!a.results.some(r=>r.path===p));
   for(const [n,path] of todo.entries()){
    m.status=`Memeriksa ${leaf(path)} (${n+1}/${todo.length})…`;render();
    let r;
    try{r=await call('file',a.target,path)}
    catch(e){if(e==='stop')throw e;r={path,lines:0,checks:[],review:'',error:e.message,fixable:false}}
    a.results.push(r);note(m,r.error?'close':'check',`Memeriksa ${path}`,r.error||`${r.checks.length} temuan pasti`);
    report(m);render();
   }
   m.status='Menyusun kesimpulan…';render();
   const overview=a.plan.structure.join('\n')+'\nBahasa: '+a.plan.languages.join(', ')+'\nDiperiksa: '+a.results.map(r=>r.path).join(', ');
   const found=a.results.map(r=>`## ${r.path}\n${findingsOf(r)}\n${r.review}${r.error?'gagal diperiksa':''}`).join('\n');
   a.summary=(await call('summary',a.target,'',overview,found)).answer;
   a.stage='done';note(m,'edit','Menyusun kesimpulan');report(m);
  });
 }

 function repair(m,r){
  work(m,`Menyusun perbaikan ${leaf(r.path)}…`,async call=>{
   r.fix=await call('fix',m.audit.target,r.path,'',findingsOf(r)+'\n'+r.review);
   note(m,'edit','Menyusun usulan perbaikan',r.path);report(m);
  });
 }

 // ── kartu di bawah jawaban ──
 function card(m,i){
  const a=m.audit;
  if(busy&&run?.m===m)return '';
  if(a.stage==='ask'){
   const local=a.target.type==='local';
   return `<div class="au"><b>Izin akses (hanya baca)</b><p>OnoAI meminta izin membaca ${local?'berkas kode di folder pilihan Anda':'repo GitHub <code>'+esc(name(a.target))+'</code>'}. Tidak ada yang diubah.</p>`
    +(local?(access.folders.length?`<select data-au="pick" data-i="${i}">${access.folders.map(f=>`<option ${f===a.target.root?'selected':''}>${esc(f)}</option>`).join('')}</select> `:'')+btn('folder',i,'Pilih folder…')
     :(access.github?'':`<p class="muted">GitHub belum terhubung: hanya repo publik, dengan batas permintaan per jam.</p>`))
    +`<div class="au-row">${local&&!access.folders.length?'':btn('allow',i,'Izinkan dan telusuri','primary')}${btn('deny',i,'Tolak')}${local?'':btn('plugins',i,'Hubungkan GitHub')}</div></div>`;
  }
  if(a.stage==='denied')return '<div class="au muted">Akses ditolak. Tidak ada berkas yang dibaca.</div>';
  if(a.stage==='plan')return `<div class="au"><b>Berkas yang akan diperiksa</b><p class="muted">Diperiksa satu per satu oleh model lokal, jadi makin banyak makin lama.</p>
   <div class="au-files">${a.plan.files.map(f=>`<label><input type="checkbox" data-au="file" data-i="${i}" value="${esc(f.path)}" ${a.picked.includes(f.path)?'checked':''}> ${esc(f.path)} <span class="muted">${(f.size/1024).toFixed(1)} KB</span></label>`).join('')}</div>
   <div class="au-row">${btn('start',i,`Setujui dan mulai audit (${a.picked.length})`,'primary',a.picked.length?'':'disabled')}</div></div>`;
  if(a.stage==='running')return `<div class="au"><span class="muted">Audit belum selesai.</span><div class="au-row">${btn('start',i,'Lanjutkan','primary')}</div></div>`;
  if(a.stage!=='done')return a.plan?'':`<div class="au"><div class="au-row">${btn('allow',i,'Coba lagi')}</div></div>`;
  const rows=a.results.map((r,n)=>{
   const bad=r.checks.length||r.review;
   if(r.fix)return `<div class="au-row"><span>${esc(r.path)}</span>${btn('full',i,'Unduh file lengkap','',`data-n="${n}"`)}${r.fix.patch?btn('patch',i,'Unduh .patch','',`data-n="${n}"`):''}</div>`;
   if(!bad)return '';
   return `<div class="au-row"><span>${esc(r.path)}</span>${r.fixable?btn('fix',i,'Buat perbaikan','',`data-n="${n}"`):'<span class="muted">terlalu besar untuk ditulis ulang</span>'}</div>`;
  }).join('');
  return rows?`<div class="au"><b>Perbaikan</b><p class="muted">Hanya usulan. Berkas Anda berubah bila Anda sendiri yang menerapkannya.</p>${rows}</div>`:'';
 }
 const baseHtml=aiHtml;
 aiHtml=(m,i,last)=>m.audit?baseHtml(m,i,last).replace(/<\/div>\s*$/,()=>card(m,i)+'</div>'):baseHtml(m,i,last);

 msgs.addEventListener('click',async e=>{
  const b=e.target.closest('button[data-au]');if(!b||busy)return;
  const m=chat()?.messages[+b.dataset.i], a=m?.audit;if(!a)return;
  const r=a.results[+b.dataset.n], act=b.dataset.au;
  if(act==='allow'){
   if(a.target.type==='local')a.target.root=b.closest('.au').querySelector('select')?.value||a.target.root||access.folders[0];
   scan(m);
  }else if(act==='deny'){a.stage='denied';save();render()}
  else if(act==='folder'){const f=await api().audit_add_folder();if(f){await load();a.target.root=f;render()}}
  else if(act==='plugins')openSettings('plugins');
  else if(act==='start')examine(m);
  else if(act==='fix'){if(allowed(m,'fix'))repair(m,r)}
  else if(act==='full'){if(allowed(m,'save'))api().audit_save(leaf(r.path),r.fix.content)}
  else if(act==='patch'){if(allowed(m,'save'))api().audit_save(leaf(r.path)+'.patch',r.fix.patch)}
 });
 msgs.addEventListener('change',e=>{
  const t=e.target.closest('[data-au]');if(!t)return;
  const a=chat()?.messages[+t.dataset.i]?.audit;if(!a)return;
  if(t.dataset.au==='pick'){a.target.root=t.value;return}
  if(t.dataset.au!=='file')return;
  a.picked=t.checked?[...a.picked,t.value]:a.picked.filter(p=>p!==t.value);render();
 });

 // ── mulai dari chat: "audit https://github.com/..." atau "audit folder proyek saya" ──
 function detect(text){
  const found=text.match(/https?:\/\/github\.com\/[^\s"'<>()]+/)?.[0];
  const url=found?.replace(/[.,;!?]+$/,'');
  if(url){
   // kata perintah boleh sebelum atau sesudah alamat; alamat saja juga ditawari audit (tanpa mulai otomatis)
   const rest=text.replace(found,' ').trim();
   if(!rest)return {type:'github',url};
   const verb=/\b(audit|review|periksa|cek)\b/i.test(rest)&&!/^(apa|bagaimana|gimana|kenapa|mengapa)\b/i.test(rest);
   if(verb&&rest.length<=200)return {type:'github',url,auto:true};
  }
  if(!url&&/^\s*((tolong|coba|mohon)\s+)?audit\b.*\b(folder|direktori|directory|repo|repository|proyek|project|kode|code)\b/i.test(text))return {type:'local',root:'',auto:true};
  return null;
 }
 async function begin(text,target){
  let c=chat();if(!c){c={id:'c'+Date.now(),title:text.slice(0,50),project:project.value,messages:[]};chats.unshift(c);open_(c.id)}
  const m={role:'assistant',text:'',steps:[],art:[],error:'',audit:{stage:'ask',target,auto:!!target.auto,results:[],picked:[]}};
  c.messages.push({role:'user',text,files:[]},m);input.value='';
  await load();
  // sudah diatur di Plugins: langsung telusuri
  if(target.type==='local'){
   const words=text.toLowerCase(), hit=access.folders.find(f=>words.includes(leaf(f).toLowerCase()));
   target.root=hit||(access.folders.length===1?access.folders[0]:'');
  }
  m.text='Siap mengaudit. Perlu izin akses dulu.';
  save();render();
  if(mode(target)!=='ask'&&(target.type==='github'?access.github:target.root)){m.text='';scan(m)}
 }
 const baseSend=send;
 send=()=>{
  const text=input.value.trim(), target=!busy&&!files.length&&detect(text);
  return target?begin(text,target):baseSend();
 };
 const baseRegen=regen;
 regen=()=>{
  const m=chat()?.messages.at(-1);
  if(!m?.audit)return baseRegen();
  if(busy)return;
  Object.assign(m.audit,{stage:'ask',results:[],picked:[],plan:null,summary:''});m.trace=[];m.seconds=0;m.error='';m.text='Siap mengaudit ulang.';
  load().then(render);render();
 };

 addEventListener('pywebviewready',()=>load());
 return {detect,load};
})();
