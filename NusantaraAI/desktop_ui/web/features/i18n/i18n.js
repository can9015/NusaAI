// Bahasa tampilan (Settings > Language). Hanya teks antarmuka: isi chat, nama file, dan kode tidak disentuh,
// dan model AI tidak terpengaruh.
const i18n=(()=>{
 // isi buatan pengguna, model, atau sumber luar
 const SKIP='.mdx,.user,pre,code,textarea,#list,#title,#docp .paper,.upd-readme,.legal,.chip,.src-pill[href],[data-next],.trace small,.pl-path,.pl-repo,[data-noi18n]';
 const ATTRS=['placeholder','title','aria-label'];
 // label lama berbahasa Inggris yang perlu padanan saat memilih Bahasa Indonesia
 const EXTRA={id:{'Settings':'Pengaturan','Search':'Cari','Projects':'Daftar proyek','Your library':'Pustaka Anda','Explore':'Jelajahi','Plugins':'Plugin',
  'New':'Baru','Recents':'Terbaru','Share':'Bagikan','Outline':'Kerangka','Update':'Perbarui','Low':'Rendah','Medium':'Sedang','High':'Tinggi',
  'Delete':'Hapus','Rename':'Ubah nama','Export':'Ekspor','All':'Semua','Files':'Berkas','Reply…':'Balas…','Account':'Akun',
  'Billing':'Tagihan','Privacy':'Privasi','Wellbeing':'Kesejahteraan','Appearance':'Tampilan','Notifications':'Notifikasi','Capabilities':'Kemampuan',
  'Language':'Bahasa','Help':'Bantuan','Upgrade plan':'Tingkatkan paket','Progress':'Progres','Artifacts':'Artefak','Sessions':'Sesi',
  'Project':'Proyek','Scheduled':'Terjadwal','Output':'Keluaran','Memory':'Ingatan','Instructions':'Instruksi','Quiet hours':'Jam tenang',
  'General':'Umum','Apps & extensions':'Aplikasi & ekstensi','Reasoning':'Penalaran','New chat':'Chat baru','Edit':'Ubah','Log out':'Keluar akun',
  'Try again':'Coba lagi','Organization ID':'ID organisasi','Used in this session':'Dipakai di sesi ini','Web Search':'Pencarian Web',
  'Get apps and extensions':'Unduh aplikasi dan ekstensi','Reset crop':'Atur ulang crop','Rename chat':'Ubah nama chat','Code':'Code','Chat':'Chat'}};
 let lang='id';
 const maps={id:new Map(),en:new Map()}, patterns={id:[],en:[]};
 const escRe=s=>s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');
 for(const [id,en] of I18N_PAIRS){
  for(const [to,from,out] of [['en',id,en],['id',en,id]]){
   if(from===out||maps[to].has(from))continue;
   // templat butuh cukup huruf tetap supaya tidak menangkap teks sembarangan
   if(from.includes('{}')){if(from.replace(/[^A-Za-z]/g,'').length>=3)patterns[to].push([new RegExp('^'+from.split('{}').map(escRe).join('([\\s\\S]+?)')+'$'),out]);}
   else maps[to].set(from,out);
  }
 }
 for(const [from,out] of Object.entries(EXTRA.id))if(from!==out)maps.id.set(from,out);
 function tr(text,depth=0){
  const key=String(text).trim();
  if(!key)return text;
  let out=maps[lang].get(key);
  if(out===undefined&&depth<2)for(const [re,to] of patterns[lang]){
   const m=key.match(re);if(!m)continue;
   let n=1;out=to.replace(/\{\}/g,()=>tr(m[n++]||'',depth+1));break;
  }
  return out===undefined?text:String(text).replace(key,()=>out);
 }
 // simpan teks asli agar ganti bahasa bolak-balik tetap tepat
 const memo=new WeakMap();
 function swap(node,key,value,write){
  const seen=memo.get(node)||{};
  const source=seen[key]&&seen[key].shown===value?seen[key].source:value;
  const shown=tr(source);
  seen[key]={source,shown};memo.set(node,seen);
  if(shown!==value)write(shown);
 }
 function element(el){
  // nilai <option> tanpa atribut value = teksnya; kunci dulu agar logika tidak ikut berubah
  if(el.tagName==='OPTION'&&!el.hasAttribute('value'))el.setAttribute('value',el.textContent);
  if(el.closest(SKIP)&&el.tagName!=='TEXTAREA')return;
  for(const a of ATTRS)if(el.hasAttribute(a))swap(el,a,el.getAttribute(a),v=>el.setAttribute(a,v));
 }
 function text(node){
  const p=node.parentElement;
  if(!p||p.closest(SKIP)||p.closest('script,style'))return;
  swap(node,'text',node.nodeValue,v=>node.nodeValue=v);
 }
 function walk(root){
  if(root.nodeType===3)return text(root);
  if(root.nodeType!==1||root.tagName==='SCRIPT'||root.tagName==='STYLE'||root.tagName==='svg')return;
  element(root);
  for(const child of root.childNodes)walk(child);
 }
 new MutationObserver(list=>{
  for(const m of list){
   if(m.type==='childList')m.addedNodes.forEach(walk);
   else if(m.type==='characterData')text(m.target);
   else element(m.target);
  }
 }).observe(document.body,{subtree:true,childList:true,characterData:true,attributes:true,attributeFilter:ATTRS});
 function set(value){
  lang=value==='en'?'en':'id';
  document.documentElement.lang=lang;
  walk(document.body);
 }
 // dialog konfirmasi bawaan tidak lewat DOM
 const ask=window.confirm.bind(window);
 window.confirm=message=>ask(tr(message));
 const baseApply=apply;
 apply=()=>{baseApply();set(S?.language)};
 return {set,tr};
})();
