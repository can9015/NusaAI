// Kartu koneksi dan izin di chat. GitHub dan Folder PC berdiri sendiri-sendiri.
const connectUI=(()=>{
 let repos=null, loading=false, draft='', message='';
 const leaf=p=>String(p).split(/[\\/]/).filter(Boolean).pop()||p;
 const btn=(act,i,type,label,cls='')=>`<button type="button" class="${cls}" data-cn="${act}" data-i="${i}" data-type="${type}">${label}</button>`;
 const always=(access,type)=>(access.permissions?.[type]||'ask')!=='ask';
 const mentioned=(items,hint,label)=>{const words=String(hint||'').toLowerCase().split(/[^\w.-]+/);return items.find(x=>words.includes(label(x).toLowerCase()))};
 const withRef=(url,ref)=>ref?url+'/tree/'+ref:url;

 // target yang sudah pasti untuk satu penyedia; '' bila pengguna masih harus memilih
 function choose(access,target,type){
  if(type==='local'){
   if(access.folders.includes(target.root))return target.root;
   const hit=mentioned(access.folders,target.hint,leaf);
   return hit||(access.folders.length===1?access.folders[0]:'');
  }
  if(target.url||target.repo)return target.url||target.repo;
  if(!repos?.ok)return '';
  const hit=mentioned(repos.items,target.hint,r=>r.name.split('/')[1])||(repos.items.length===1?repos.items[0]:null);
  return hit?withRef(hit.url,target.ref):'';
 }

 async function loadRepos(){
  if(repos||loading)return;
  loading=true;
  try{repos=await api().github_repos()}catch(e){repos={ok:false,error:'Daftar repo gagal dimuat.'}}
  loading=false;
 }
 const reset=()=>{repos=null;message='';draft=''};

 function allow(access,i,type,ready){
  if(!ready)return '';
  return '<div class="au-row">'+(always(access,type)?btn('go',i,type,'Telusuri','primary')
   :btn('once',i,type,'Izinkan sekali','primary')+btn('always',i,type,'Selalu izinkan'))+'</div>';
 }

 function github(access,target,i){
  let h='<h5>GitHub</h5>';
  if(!access.github){
   h+=`<p class="muted">Belum terhubung. Tempel fine-grained token dengan izin <b>Contents: Read-only</b>.</p>
    <div class="au-row"><input type="password" data-cn="token" autocomplete="off" placeholder="github_pat_…" value="${esc(draft)}">${btn('connect',i,'github','Hubungkan GitHub','primary')}</div>
    <p class="muted">${esc(message)||'Token disimpan terenkripsi di komputer ini, tidak di riwayat chat.'} <a href="https://github.com/settings/personal-access-tokens/new" target="_blank">Buat token</a></p>`;
   if(target.url)h+=`<p class="muted">Repo publik <code>${esc(target.url)}</code> bisa dibaca tanpa token.</p>`+allow(access,i,'github',true);
   return h;
  }
  h+=`<p class="muted">Terhubung sebagai <b>${esc(access.login)}</b>.</p>`;
  if(target.url)return h+`<p>Repo: <code>${esc(target.url)}</code></p>`+allow(access,i,'github',true);
  if(!repos){loadRepos().then(render);return h+'<p class="muted">Memuat daftar repo…</p>'}
  if(!repos.ok||!repos.items.length)return h+`<p class="muted">${esc(repos.error||'Token ini belum diberi akses ke repo mana pun.')}</p>`+btn('retry',i,'github','Muat ulang');
  const picked=choose(access,target,'github');
  h+=`<div class="au-row"><select data-cn="repo" data-i="${i}"><option value="">Pilih repo…</option>${repos.items.map(r=>{const u=withRef(r.url,target.ref);return `<option value="${esc(u)}" ${u===picked?'selected':''}>${esc(r.name)}</option>`}).join('')}</select></div>`;
  return h+allow(access,i,'github',true);
 }

 function local(access,target,i){
  let h='<h5>Folder PC</h5>';
  if(!access.folders.length)return h+`<p class="muted">Belum terhubung. Pilih folder proyek yang boleh dibaca.</p><div class="au-row">${btn('folder',i,'local','Hubungkan folder PC','primary')}</div>`;
  const picked=choose(access,target,'local')||access.folders[0];
  h+=`<div class="au-row"><select data-cn="root" data-i="${i}">${access.folders.map(f=>`<option value="${esc(f)}" ${f===picked?'selected':''}>${esc(f)}</option>`).join('')}</select>${btn('folder',i,'local','Folder lain…')}</div>`;
  return h+allow(access,i,'local',true);
 }

 function card(m,i,access){
  const t=m.audit.target, both=t.type==='ambiguous';
  return `<div class="au"><b>${both?'Audit yang mana: GitHub atau folder di PC?':'Izin akses (hanya baca)'}</b><p class="muted">Tidak ada yang diubah.</p>`
   +(t.type!=='local'?github(access,t,i):'')+(t.type!=='github'?local(access,t,i):'')
   +`<div class="au-row">${btn('deny',i,t.type,'Tolak')}</div></div>`;
 }

 msgs.addEventListener('input',e=>{if(e.target.dataset?.cn==='token')draft=e.target.value});
 msgs.addEventListener('change',e=>{
  const s=e.target.closest('select[data-cn]');if(!s)return;
  const a=chat()?.messages[+s.dataset.i]?.audit;if(!a)return;
  a.target[s.dataset.cn==='repo'?'repo':'root']=s.value;
 });
 msgs.addEventListener('click',async e=>{
  const b=e.target.closest('button[data-cn]');if(!b||busy)return;
  const m=chat()?.messages[+b.dataset.i], a=m?.audit;if(!a||a.stage!=='ask')return;
  const act=b.dataset.cn, type=b.dataset.type, box=b.closest('.au');
  if(act==='deny'){a.stage='denied';save();return render()}
  if(act==='retry'){reset();return render()}
  if(act==='folder'){
   const folder=await api().audit_add_folder();
   if(folder){a.target.root=folder;await auditUI.load();render()}
   return;
  }
  if(act==='connect'){
   b.disabled=true;
   const r=await api().github_connect(draft);
   if(r.ok){reset();await auditUI.load()}else message=r.error;
   return render();
  }
  // once | always | go
  const access=await auditUI.load();
  const value=type==='github'?(box.querySelector('select[data-cn=repo]')?.value||a.target.url)
   :(box.querySelector('select[data-cn=root]')?.value||a.target.root);
  if(!value){m.text='Pilih repo dulu.';return render()}
  b.disabled=true;
  a.target=type==='github'?{type,url:value,hint:a.target.hint}:{type,root:value,hint:a.target.hint};
  if(act==='once')a.target.grant=await api().audit_grant(type,value);
  if(act==='always'&&!always(access,type)){await api().audit_set_permission(type,'low');await auditUI.load()}
  auditUI.scan(m);
 });

 return {card,choose,loadRepos,reset};
})();
