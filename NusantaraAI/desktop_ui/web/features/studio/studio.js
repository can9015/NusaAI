// Studio Blender: permintaan model 3D -> siapkan kode -> izin -> tulis ke Blender -> screenshot.
(()=>{
 const note=(m,icon,label,detail='')=>(m.trace||=[]).push({icon,label,detail,t:Date.now()});
 const wants=t=>/blender/i.test(t)&&/\b(buat|buatkan|bangun|bikin|model(kan)? ?3d|3d)\b/i.test(t)
  &&!/^\s*(proyek|audit|bagaimana|gimana|cara|apa|kenapa|how)\b/i.test(t);
 // setelah ada model di chat ini, perintah membuat atau mengubah tetap dikerjakan di Blender
 const again=t=>chat()?.messages.some(m=>m.studio)&&!/^\s*(bagaimana|gimana|cara|apa|kenapa|mengapa|how|why)\b/i.test(t)
  &&/\b(buat\w*|bikin\w*|tambah\w*|lanjut\w*|jadi\w*|siang|malam|ubah|ganti|edit|pindah\w*|geser|putar|perbesar|perkecil|warnai|animasi\w*|gerakkan|bergerak|berjalan|hapus|hilangkan|buang|putarkan|kamera|pasang\w*|tekstur|tektur|rapikan|perbaiki)\b/i.test(t)
  &&!/\b(email|surat|puisi|cerita|patch|teks|gambar|aplikasi|file|berkas|error|eror)\b/i.test(t);
 const HOW='### Buka di Blender\n\n1. Tekan **Unduh .py**.\n2. Di Blender, buka tab **Scripting**, klik **Open**, pilih berkasnya.\n3. Klik **Run Script**.\n\nAgar saya bisa menulis langsung: buka Blender, nyalakan server di add-on MCP, lalu tekan **Coba sambungkan**.';

 async function work(m,label,job){
  if(busy)return;
  const mine={id:'studio'+Date.now(),chat:chat().id,m,start:Date.now()};
  busy=true;run=mine;m.error='';m.status=label;render();
  try{await job(()=>run===mine)}catch(e){if(run===mine){m.error=e.message||String(e);note(m,'close','Gagal',m.error.slice(0,90))}}
  finally{
   m.seconds=(m.seconds||0)+Math.max(1,Math.round((Date.now()-mine.start)/1000));
   if(run===mine){busy=false;run=null}
   save();render();
  }
 }
 const call=async(action,value)=>{const r=await api().studio_run(action,value);if(!r.ok)throw new Error(r.error);return r};
 const offline=(title,why)=>`Skrip **${title}** sudah siap, tetapi Blender belum tersambung.\n\nSebab: \`${(why||'tidak diketahui').replace(/`/g,"'")}\`\n\n${HOW}`;

 function open(m){
  work(m,'Membuka Blender…',async alive=>{
   note(m,'plugin','Membuka Blender dan menunggu MCP');render();
   const r=await call('open','');
   if(!alive())return;
   m.studio.stage=r.connected?'ask':'offline';m.studio.always=await api().studio_allowed();
   note(m,r.connected?'check':'close',r.connected?'Blender tersambung (MCP)':'Blender belum tersambung',r.problem);
   m.text=r.connected?`Skrip **${m.studio.title}** siap ditulis ke Blender.`:offline(m.studio.title,r.problem);
   if(r.connected&&await api().studio_allowed())setTimeout(()=>execute(m),0);
  });
 }

 function execute(m){
  work(m,'Memeriksa scene lalu menulis di Blender…',async alive=>{
   m.studio.stage='run';render();
   const log=m.studio.log||=[];
   let r;
   try{r=await call('run',m.studio.job)}catch(e){log.push(['Gagal menjalankan kode',(e.message||String(e))+'\n\n'+m.studio.code]);m.studio.stage='failed';m.text='Gagal membuat model di Blender.';throw e}
   if(!alive())return;
   log.push(['Memeriksa isi scene · '+r.scene,r.detail||r.scene]);
   log.push(['Menjalankan Python di Blender',m.studio.code]);
   if(r.repaired){
    log.push(['Blender menolak: '+r.error,r.traceback]);
    Object.assign(m.studio,{code:r.code,stage:'ask'});
    note(m,'edit','Memperbaiki kode',r.error);
    m.text='Kode pertama ditolak Blender dan sudah diperbaiki. Perubahan yang gagal sudah dibatalkan.';
    if(m.studio.always)setTimeout(()=>execute(m),0);
    return;
   }
   log[log.length-1][1]=r.code;
   Object.assign(m.studio,{stage:'done',title:r.title,code:r.code,before:r.before,image:r.image});
   note(m,'search','Memeriksa isi scene',r.scene);
   note(m,'edit','Menulis Python di Blender',r.title);
   note(m,'check','Objek dibuat',`${r.objects??'?'} objek`);
   if(r.image)note(m,'library','Merender gambar hasil');
   m.text=`**${r.title}** sudah ${r.objects===0?'diterapkan di Blender':`dibuat di Blender (${r.objects??'?'} objek)`}. File belum disimpan, tekan **Ctrl+S** bila sudah cocok.`+(r.image?'':'\n\nGambar hasil tidak terambil. Lihat langsung di Blender.');
  });
 }
 function prepare(m){
  work(m,'Menyiapkan skrip…',async alive=>{
   note(m,'search','Memahami permintaan',m.studio.request.slice(0,90));
   const r=await call('prepare',m.studio.request);
   if(!alive())return;
   m.studio.always=await api().studio_allowed();
   Object.assign(m.studio,{job:r.job,title:r.title,code:r.code,stage:r.connected?'ask':'offline'});
   note(m,'edit',r.template?'Memakai rancangan teruji':'Menulis kode',r.title);
   note(m,r.connected?'plugin':'close',r.connected?'Blender tersambung (MCP)':'Blender belum tersambung');
   m.text=r.connected?`Skrip **${r.title}** siap. Izinkan saya menulisnya ke Blender?`:offline(r.title,r.problem);
   if(await api().studio_allowed())setTimeout(()=>r.connected?execute(m):open(m),0);
  });
 }

 const btn=(act,i,label,cls='')=>`<button type="button" class="${cls}" data-bs="${act}" data-i="${i}">${label}</button>`;
 const svg=d=>`<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${d}"/></svg>`;
 const FILE='M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8zM14 3v5h5M10 13l-2 2 2 2M14 13l2 2-2 2';
 const DOWN='M12 4v11M7 11l5 5 5-5M5 20h14';
 const fileCard=(s,i)=>`<div class="bs-file"><span class="bs-ico">${svg(FILE)}</span><span class="bs-name"><b>${esc(s.title)}</b><small>model_onoai.py · ${s.code.split('\n').length} baris</small></span><button type="button" data-bs="save" data-i="${i}" title="Unduh" aria-label="Unduh">${svg(DOWN)}</button></div>`;
 function card(m,i){
  const s=m.studio;
  if(busy&&run?.m===m)return '';
  const code=s.code?`<details data-k="${i}-code"><summary>Kode Python (${s.code.split('\n').length} baris)</summary><pre>${esc(s.code)}</pre></details>`:'';
  let row='';
  if(s.stage==='ask'&&!s.always)row='<b>OnoAI ingin menjalankan Python di Blender</b><div class="bs-row">'+btn('no',i,'Tolak')+btn('always',i,'Selalu izinkan')+btn('once',i,'Izinkan sekali','primary')+'</div>';
  else if(s.stage==='offline')row='<div class="bs-row">'+(s.always?btn('retry',i,'Coba lagi','primary'):btn('retry',i,'Coba sambungkan')+btn('auto',i,'Selalu izinkan (buka Blender)','primary'))+'</div>';
  else if(s.stage==='done')row='<div class="bs-row">'+btn('ask',i,'Selalu tanya lagi')+'</div>';
  else if(!s.stage||s.stage==='denied'||s.stage==='failed')row='<div class="bs-row">'+btn('retry',i,'Coba lagi')+'</div>';
  const shot=(s.before?`<details data-k="${i}-before"><summary>Kondisi sebelum dibuat</summary><img src="${esc(s.before)}" alt="Scene sebelum"></details>`:'')+(s.image?`<img src="${esc(s.image)}" alt="Hasil di Blender">`:'');
  const steps=(s.log||[]).map(([title,body],n)=>`<details class="bs-step" data-k="${i}-step${n}"><summary>${esc(title)}</summary><pre>${esc(body||'')}</pre></details>`).join('');
  return `<div class="bs">${steps}${shot}${s.code?fileCard(s,i):''}${s.log?.length?'':code}${row}</div>`;
 }
 const baseHtml=aiHtml;
 aiHtml=(m,i,last)=>m.studio?baseHtml(m,i,last).replace(/<\/div>\s*$/,()=>card(m,i)+'</div>'):baseHtml(m,i,last);

 msgs.addEventListener('click',async e=>{
  const b=e.target.closest('button[data-bs]');if(!b||busy)return;
  const m=chat()?.messages[+b.dataset.i], s=m?.studio;if(!s)return;
  const act=b.dataset.bs;
  if(act==='once')execute(m);
  else if(act==='always'){await api().studio_allow(true);execute(m)}
  else if(act==='auto'){await api().studio_allow(true);open(m)}
  else if(act==='ask'){await api().studio_allow(false);b.textContent='Akan ditanya lagi'}
  else if(act==='no'){s.stage='denied';m.text='Ditolak. Tidak ada yang diubah di Blender.';save();render()}
  else if(act==='retry'){m.trace=[];prepare(m)}
  else if(act==='save')api().audit_save('model_onoai.py',s.code);
 });

 const baseSend=send;
 send=()=>{
  const text=input.value.trim();
  if(busy||files.length||!(wants(text)||again(text)))return baseSend();
  let c=chat();if(!c){c={id:'c'+Date.now(),title:text.slice(0,50),project:project.value,messages:[]};chats.unshift(c);open_(c.id)}
  // "ya model 3d di blender": topiknya ada di pesan sebelumnya
  const before=c.messages.filter(x=>x.role==='user').slice(-6).map(x=>x.text);
  const m={role:'assistant',text:'Siap.',steps:[],art:[],error:'',studio:{request:[text,...before.reverse()].join('\n')}};
  c.messages.push({role:'user',text,files:[]},m);input.value='';
  prepare(m);
 };
 const baseRegen=regen;
 regen=()=>{const m=chat()?.messages.at(-1);if(!m?.studio)return baseRegen();if(!busy){m.trace=[];prepare(m)}};
})();
