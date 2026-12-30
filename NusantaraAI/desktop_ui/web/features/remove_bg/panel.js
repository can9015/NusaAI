// Panel Remove BG di sebelah kotak chat.
const removeBg=(()=>{
 const COLORS=['#ffffff','#000000','#9a9a9a','#d61f1f','#ff8c1a','#ffd400','#1f9d45','#87ceeb','#1e5bd8','#0b2a6f','#7b3fbf','#ff8fc0','#7a4a21'];
 const TYPES=/^image\/(png|jpeg|webp|bmp)$/, MAX=20e6;
 let items=[], active=null, working=false, seq=0, infoTimer, wiping=[];

 const root=document.createElement('aside');
 root.id='rbg';root.hidden=true;
 root.innerHTML=`<div class="head"><h3>Remove BG</h3><button data-a="close" title="Tutup">×</button></div>
 <div class="zone" data-a="add"><b>Tarik gambar ke sini</b><span class="muted">PNG, JPG, WEBP, BMP · maksimal 20 MB</span></div>
 <div class="stage" hidden><div class="frame"><canvas></canvas><img class="before" alt="" hidden><span class="scan" hidden></span><div class="shade"><i></i></div><div class="crop">${['nw','n','ne','e','se','s','sw','w'].map(h=>`<b data-h="${h}"></b>`).join('')}</div></div></div>
 <p class="status muted" role="status"></p>
 <div class="tools">
  <div class="palette"><button class="sw-c sw-t" data-c="" title="Transparan"></button>${COLORS.map(c=>`<button class="sw-c" data-c="${c}" style="background:${c}" title="${c}"></button>`).join('')}<input type="color" value="#0b6e6e" title="Warna lain"></div>
  <div class="info"></div>
  <div class="actions"><button class="primary done" data-a="save">⬇ Download hasil</button><button class="done" data-a="copy">⧉ Salin gambar</button><button class="done" data-a="orig">⬇ File original</button><button class="done" data-a="reset">Reset crop</button><button data-a="add">＋ Add file</button></div>
 </div>
 <div class="strip"></div>
 <input type="file" accept="image/png,image/jpeg,image/webp,image/bmp" multiple hidden>`;
 document.querySelector('main').after(root);

 const $=s=>root.querySelector(s), canvas=$('canvas'), strip=$('.strip'), input=$('input[type=file]'), picker=$('input[type=color]'), menuBtn=document.getElementById('rbg-menu');
 const current=()=>items.find(x=>x.id===active);
 const size=n=>n>=1e6?(n/1e6).toFixed(2)+' MB':Math.max(1,Math.round(n/1e3))+' KB';
 const bytes=url=>{const d=url.slice(url.indexOf(',')+1);return d.length*3/4-(d.endsWith('==')?2:d.endsWith('=')?1:0)};
 const load=src=>new Promise((ok,fail)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=fail;i.src=src});
 const read=file=>new Promise((ok,fail)=>{const r=new FileReader();r.onload=()=>ok(r.result);r.onerror=fail;r.readAsDataURL(file)});
 const say=t=>$('.status').textContent=t;
 const crop=cropBox($('.frame'),()=>info());

 // Area crop dalam piksel gambar asli.
 function area(it){
  const W=it.img.naturalWidth,H=it.img.naturalHeight,c=it.crop,x=Math.round(c.x*W),y=Math.round(c.y*H);
  return {x,y,w:Math.max(1,Math.min(W-x,Math.round(c.w*W))),h:Math.max(1,Math.min(H-y,Math.round(c.h*H)))};
 }
 function paint(target,it,a){
  target.width=a.w;target.height=a.h;
  const g=target.getContext('2d');
  if(it.color){g.fillStyle=it.color;g.fillRect(0,0,a.w,a.h)}
  g.drawImage(it.img,a.x,a.y,a.w,a.h,0,0,a.w,a.h);
  return target;
 }
 const result=it=>paint(document.createElement('canvas'),it,area(it)).toDataURL('image/png');

 function info(){
  clearTimeout(infoTimer);
  const it=current();if(!it?.img)return;
  const a=area(it);
  const write=s=>$('.info').innerHTML=`<div>${esc(it.name)}</div><div>Original: ${it.img.naturalWidth} × ${it.img.naturalHeight} px · ${size(it.size)}</div><div>Hasil: ${a.w} × ${a.h} px · ${s}</div>`;
  write('menghitung…');
  // ukuran hasil dihitung setelah geseran berhenti agar tidak tersendat
  infoTimer=setTimeout(()=>write(size(bytes(result(it)))+' (PNG)'),250);
 }
 function show(){
  const it=current(), ready=!!it?.img, shown=it?.img||it?.orig;
  stopWipe();
  $('.zone').hidden=!!shown;$('.stage').hidden=!shown;
  root.querySelectorAll('.done').forEach(el=>el.hidden=!ready);
  $('.palette').classList.toggle('off',!ready);
  $('.frame').classList.toggle('busy',!!it&&!ready&&!it.error);
  $('.shade').hidden=$('.crop').hidden=!ready;
  say(!it?'':it.error?it.error:!ready?'Menghapus background… (pemakaian pertama lebih lama)':it.note||'');
  root.querySelectorAll('.sw-c').forEach(el=>el.classList.toggle('on',ready&&el.dataset.c===it.color));
  if(shown)paint(canvas,ready?it:{img:shown,color:''},{x:0,y:0,w:shown.naturalWidth,h:shown.naturalHeight});
  if(ready){crop.show(it.crop);info()}else{clearTimeout(infoTimer);$('.info').innerHTML=''}
  if(ready&&!it.played&&!root.hidden)wipe(it);
  drawStrip();
 }
 function drawStrip(){
  // saat belum ada file, tampilkan 5 kotak kosong
  strip.innerHTML=!items.length?'<div class="slot"></div>'.repeat(5):items.map(it=>`<div class="item${it.id===active?' on':''}${it.img?'':' wait'}" data-id="${it.id}" title="${esc(it.name)}">
   <img src="${esc(it.thumb||it.src)}" alt="${esc(it.name)}">${it.img?'':`<em>${it.error?'Ulangi':'Proses…'}</em>`}<button data-a="remove" title="Hapus">×</button></div>`).join('');
 }
 // Animasi: gambar asli tersapu dari kiri ke kanan, memperlihatkan hasil tanpa latar.
 function stopWipe(){
  wiping.forEach(a=>a.cancel());wiping=[];
  $('.before').hidden=$('.scan').hidden=true;
 }
 function wipe(it){
  it.played=true;
  const before=$('.before'),scan=$('.scan'),timing={duration:1800,easing:'ease-in-out',fill:'forwards'};
  before.src=it.src;before.hidden=scan.hidden=false;
  $('.shade').hidden=$('.crop').hidden=true;
  // hasil disembunyikan di sisi yang belum tersapu supaya latar terlihat benar-benar hilang
  wiping=[before.animate([{clipPath:'inset(0 0 0 0)'},{clipPath:'inset(0 0 0 100%)'}],timing),
   scan.animate([{left:'0%'},{left:'100%'}],timing),
   canvas.animate([{clipPath:'inset(0 100% 0 0)'},{clipPath:'inset(0 0 0 0)'}],timing)];
  wiping[0].onfinish=()=>{stopWipe();$('.shade').hidden=$('.crop').hidden=false};
 }
 function thumb(it){
  // gambar langsung pada ukuran kecil, tanpa membuat salinan ukuran penuh dulu
  const c=document.createElement('canvas'),a=area(it),k=Math.min(1,160/Math.max(a.w,a.h)),g=c.getContext('2d');
  c.width=Math.max(1,a.w*k);c.height=Math.max(1,a.h*k);
  if(it.color){g.fillStyle=it.color;g.fillRect(0,0,c.width,c.height)}
  g.drawImage(it.img,a.x,a.y,a.w,a.h,0,0,c.width,c.height);
  it.thumb=c.toDataURL('image/png');
 }

 async function work(){
  if(working)return;working=true;
  // satu per satu supaya model tidak membebani komputer
  let it;
  while((it=items.find(x=>!x.img&&!x.error))){
   try{
    const r=await api().remove_bg(it.name,it.src);
    if(r.ok){const img=await load(r.image);it.img=img;it.note=r.note;thumb(it)}else it.error=r.error;
   }catch(e){it.error=String(e?.message||e||'Gagal memproses gambar.')}
   if(items.includes(it)){if(it.id===active)show();else drawStrip()}
  }
  working=false;
 }
 async function add(list){
  const skipped=[], added=[];
  for(const f of [...list]){
   if(!TYPES.test(f.type)||f.size>MAX){skipped.push(f.name);continue}
   const src=await read(f);
   added.push({id:++seq,name:f.name,size:f.size,src,orig:await load(src).catch(()=>null),crop:{x:0,y:0,w:1,h:1},color:''});
  }
  if(added.length){items.push(...added);active=added[0].id;show();strip.querySelector('.on')?.scrollIntoView({block:'nearest',inline:'nearest'});work()}
  if(skipped.length)say('Dilewati (bukan gambar yang didukung atau lebih dari 20 MB): '+skipped.join(', '));
 }
 function copy_(btn,it){
  const done=t=>{btn.textContent=t;setTimeout(()=>btn.textContent='⧉ Salin gambar',1500)};
  clip.copyImage(new Promise(ok=>paint(document.createElement('canvas'),it,area(it)).toBlob(ok,'image/png')))
   .then(()=>done('✓ Disalin'),()=>done('Gagal menyalin'));
 }
 function setColor(c){const it=current();if(!it?.img)return;it.color=c;thumb(it);show()}
 function toggle(open=root.hidden){
  root.hidden=!open;menuBtn.classList.toggle('on',open);
  if(open){side.style.display='none';show()}
 }

 root.addEventListener('click',e=>{
  const item=e.target.closest('.item'), a=e.target.closest('[data-a]')?.dataset.a, color=e.target.closest('.sw-c'), it=current();
  if(color)return setColor(color.dataset.c);
  if(a==='remove'){
   const i=items.findIndex(x=>x.id===+item.dataset.id), [gone]=items.splice(i,1);
   if(gone.id===active)active=(items[i]||items[i-1])?.id??null;
   return show();
  }
  if(item){
   active=+item.dataset.id;
   const picked=current();
   // klik thumbnail yang gagal untuk mencoba lagi
   if(picked.error){picked.error='';work()}
   return show();
  }
  if(a==='close')toggle(false);
  if(a==='add')input.click();
  if(a==='save')api().save_image(it.name.replace(/\.[^.]*$/,'')+'-hasil.png',result(it));
  if(a==='orig')api().save_image(it.name,it.src);
  if(a==='copy')copy_(e.target,it);
  if(a==='reset'){Object.assign(it.crop,{x:0,y:0,w:1,h:1});show()}
 });
 // perbarui thumbnail setelah selesai menggeser crop
 $('.crop').addEventListener('pointerup',()=>{const it=current();if(it?.img){thumb(it);drawStrip()}});
 picker.oninput=()=>setColor(picker.value);
 input.onchange=()=>{add(input.files);input.value=''};
 strip.addEventListener('wheel',e=>{if(strip.scrollWidth>strip.clientWidth){e.preventDefault();strip.scrollLeft+=e.deltaY+e.deltaX}},{passive:false});

 // Drag & drop di panel ditangani di sini, tidak diteruskan ke lampiran chat.
 for(const type of ['dragenter','dragover','dragleave','drop'])root.addEventListener(type,e=>{
  if(!isFile(e))return;
  e.preventDefault();e.stopPropagation();
  if(type==='dragleave')return root.classList.toggle('over',root.contains(e.relatedTarget));
  root.classList.toggle('over',type!=='drop');
  if(type==='drop'){depth=0;drop.style.display='none';add(e.dataTransfer.files)}
 });

 // Panel samping bawaan (menu ⋯, Outline, dll.) menempati tempat yang sama.
 const basePanel=panel;
 panel=(t,html)=>{toggle(false);basePanel(t,html)};

 show();
 return {toggle,add,isOpen:()=>!root.hidden};
})();
