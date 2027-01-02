// Panel preview dokumen di sisi kanan chat.
const docPanel=(()=>{
 const FORMATS={docx:'Word',pdf:'PDF',xlsx:'Excel',pptx:'PowerPoint',zip:'ZIP',svg:'SVG',png:'PNG',txt:'TXT'};
 const DOCS=['docx','pdf','xlsx','txt'];
 const label=f=>FORMATS[f]||f.toUpperCase();
 // tombol unduh yang masuk akal untuk tiap jenis hasil
 const downloads=a=>a.image?['png']:a.format==='svg'?['svg','png']:a.format==='pptx'?['pptx','docx','pdf','txt']:
  DOCS.includes(a.format)?DOCS:[a.format,'txt'];
 let art=null;

 const root=document.createElement('aside');
 root.id='docp';root.hidden=true;
 root.innerHTML=`<div class="head"><h3></h3><button data-a="close" title="Tutup">${icons.ui('close')}</button></div>
 <div class="tabs"><button data-a="view" class="on">Pratinjau</button><button data-a="edit">Edit</button><span class="grow"></span><button data-a="copy">${icons.ui('copy')} Salin</button></div>
 <div class="paper"></div><iframe sandbox="" title="Preview halaman web" hidden></iframe><textarea spellcheck="true" lang="id" aria-label="Isi dokumen" hidden></textarea>
 <p class="status muted" role="status"></p>
 <div class="actions"></div>`;
 document.querySelector('main').after(root);
 // toggle asli Remove BG; yang dipasang ulang di bawah ikut menutup panel ini
 const baseToggle=removeBg.toggle;
 const $=s=>root.querySelector(s), frame=$('iframe'), paper=$('.paper'), editor=$('textarea'), say=t=>$('.status').textContent=t;

 // baris judul dipisah agar md() tidak menggabungkannya dengan baris berikutnya
 const view=t=>md(t.replace(/^(#{1,4} .*)$/gm,'\n\n$1\n\n').replace(/([^|\n])\n(\|)/g,'$1\n\n$2'));
 const svgUrl=t=>'data:image/svg+xml;charset=utf-8,'+encodeURIComponent(t);
 const picture=src=>`<img class="art" src="${esc(src)}" alt="${esc(art.title||'Gambar')}">`;
 function preview_(){
  const f=art.format, web=f==='html';
  frame.hidden=!web;paper.hidden=web;
  if(web)return frame.srcdoc=art.document; // sandbox kosong: skrip tidak dijalankan
  if(art.image)paper.innerHTML=picture(art.image);
  else if(f==='svg')paper.innerHTML=picture(svgUrl(art.document));
  else if(f==='zip')paper.innerHTML=art.document.split(/^=== FILE: (.+?) ===[ \t]*$/m).slice(1).reduce((h,x,i)=>h+(i%2?`<pre>${esc(x.trim())}</pre>`:`<b>${icons.file(x)} ${esc(x)}</b>`),'')||`<pre>${esc(art.document)}</pre>`;
  else if(art.source||DOCS.includes(f)||f==='pptx'||f==='md')paper.innerHTML=view(art.document);
  else paper.innerHTML=`<pre>${hl(art.document)}</pre>`;
 }
 // SVG digambar ke canvas agar bisa diunduh sebagai PNG
 const toPng=t=>new Promise((ok,fail)=>{const i=new Image();i.onload=()=>{const c=document.createElement('canvas'),w=i.naturalWidth||800,h=i.naturalHeight||800,k=1600/Math.max(w,h);c.width=Math.round(w*k);c.height=Math.round(h*k);c.getContext('2d').drawImage(i,0,0,c.width,c.height);ok(c.toDataURL('image/png'))};i.onerror=()=>fail(new Error('SVG tidak valid.'));i.src=svgUrl(t)});

 function tab(edit){
  editor.hidden=!edit;
  $('[data-a=edit]').classList.toggle('on',edit);$('[data-a=view]').classList.toggle('on',!edit);
  if(edit){paper.hidden=frame.hidden=true}else preview_();
 }
 function toggle(open){
  root.hidden=!open;
  if(open){baseToggle(false);side.style.display='none'}
 }
 function open(a){
  art=a;toggle(true);say('');
  $('h3').innerHTML=icons.file('x.'+(a.image?'png':a.format||'docx'))+' '+esc(a.title||'Hasil');editor.value=a.document||'';
  $('.tabs').hidden=!!a.image;
  $('.actions').innerHTML=downloads(a).map((f,i)=>`<button data-f="${esc(f)}" class="${f===a.format||a.image||!i&&a.format==='svg'?'primary':''}">${icons.file('x.'+f)} ${icons.ui('download')} ${esc(label(f))}</button>`).join('');
  tab(false);
 }
 root.addEventListener('click',async e=>{
  const a=e.target.closest('[data-a]')?.dataset.a, f=e.target.closest('[data-f]')?.dataset.f;
  if(a==='close')toggle(false);
  if(a==='view'||a==='edit')tab(a==='edit');
  if(a==='copy'){copy(art.document);say('Disalin ke clipboard.')}
  if(f){
   const name=(art.title||'dokumen').replace(/\.[^.]*$/,'');
   if(f==='png'){
    try{await api().save_image(art.image?art.title||'gambar.png':name+'.png',art.image||await toPng(art.document));say('')}catch(err){say(err.message)}
    return;
   }
   say('Membuat file…');
   const r=await api().export_document(name,art.document,f);
   say(!r.ok?r.error:r.saved?'File tersimpan.':'');
  }
 });
 editor.oninput=()=>{art.document=editor.value};
 editor.onchange=()=>save();

 // Panel lain menempati tempat yang sama, jadi preview ditutup lebih dulu.
 const basePanel=panel;
 panel=(t,html)=>{toggle(false);basePanel(t,html)};
 removeBg.toggle=(...args)=>{toggle(false);baseToggle(...args)};
 const baseOpen=open_;
 open_=(id,nohist)=>{if(id!==cur)toggle(false);baseOpen(id,nohist)};

 const card=(i,n)=>{const a=chat().messages[i].art[n];return `<button class="doc-card" onclick="docPanel.open(chat().messages[${i}].art[${n}])">${icons.file('x.'+(a.format||'docx'))} <b>${esc(a.title||'Dokumen')}</b><span class="muted">${a.source?'Lihat isi file':'Preview &amp; unduh · '+esc(label(a.format||'docx'))}</span></button>`};

 // Blok kode yang cukup panjang di jawaban juga dijadikan file yang bisa dipreview dan diunduh.
 const EXT={python:'py',py:'py',javascript:'js',js:'js',typescript:'ts',html:'html',css:'css',json:'json',sql:'sql',powershell:'ps1',ps1:'ps1',bat:'bat',bash:'sh',sh:'sh',xml:'xml',yaml:'yml',csv:'csv',svg:'svg',markdown:'md'};
 function codeFiles(text){
  return [...text.matchAll(/^```([\w+-]*)[^\n]*\n([\s\S]*?)^```/gm)].filter(x=>EXT[x[1].toLowerCase()]&&x[2].trim().split('\n').length>=8)
   .map((x,i)=>({title:'kode-'+(i+1),format:EXT[x[1].toLowerCase()],document:x[2].replace(/\n$/,'')}));
 }

 // Perintah lanjutan ("muat ke excel juga", "perbaiki ejaannya") memakai file atau dokumen terakhir.
 const FOLLOW=/\b(tambah\w*|ubah|ganti|hapus|perbaiki|rapikan)\b.{0,60}\b(gambar(nya)?|logo(nya)?|poster(nya)?|dokumen(nya)?|surat(nya)?|tabel(nya)?|slide|presentasi(nya)?|kode(nya)?)(?![\w])|\b(ke|jadi|jadikan|jadiin|muat|muatkan|simpan|buat|buatkan|format|export|ekspor)\b[\w ]{0,20}\b(word|docx|pdf|excel|exel|xlsx)\b|\b(gambar|foto|file|dokumen|tulisan|isi)(nya\b| (ini|itu|tadi|tersebut))|\b(ketik ulang|salin ulang|perbaiki ejaan|terjemahkan|ringkas(kan)?) ?(ini|itu|nya|tadi)?$/i;
 function followUp(messages,text){
  // permintaan membuat sesuatu yang baru tidak memakai file lama
  if(/^\W*(tolong )?(buat|buatkan|bikin|bikinin|buatin|gambarin)\b(?!.*\b(ini|itu|tadi|tersebut)\b)/i.test(text))return null;
  if(/\b(script|skrip|python|program)\b/i.test(text)||!FOLLOW.test(text.trim()))return null;
  for(const m of [...messages].reverse()){
   const doc=m.art?.find(a=>a.document!==undefined&&!a.source);
   if(doc){
    const data=btoa(Array.from(new TextEncoder().encode(doc.document),b=>String.fromCharCode(b)).join(''));
    const f=doc.format||'docx', ext=DOCS.includes(f)?'md':['pptx','zip'].includes(f)?f+'.md':f;
    return [{name:(doc.title||'dokumen')+'.'+ext,type:'text/markdown',size:doc.document.length,data:'data:text/markdown;base64,'+data,doc:true}];
   }
   if(m.role==='user'&&m.files?.length)return m.files;
  }
  return null;
 }
 return {open,toggle,card,followUp,codeFiles};
})();
