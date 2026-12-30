PAGES.account={async render(box){
 const s=await api().server_info();
 box.innerHTML='<h3>Account</h3>'
 +row('Foto profil',`<img class="avatar" alt="" src="${esc(S.photo)}"><input type="file" id="photo" accept="image/*">`)
 +row('Nama lengkap',`<input id="fname" value="${esc(S.name)}">`)
 +row('Organization ID',`<span><code>${esc(S.org_id)}</code> <button id="cid">Salin</button></span>`)
 +row('Token sesi',`<span><code id="tok">••••••••</code> <button id="see">Lihat</button><button id="ctk">Salin</button></span>`)
 +row('Server',esc(s.error||(s.ready?'Running · '+s.url:'Sedang menyala…')))
 +row('Login Google','<button disabled>Belum tersedia</button>');
 bind('fname','name');
 el('cid').onclick=()=>copy(S.org_id);el('ctk').onclick=()=>copy(s.token);el('see').onclick=()=>el('tok').textContent=s.token;
 el('photo').onchange=e=>{const f=e.target.files[0];if(!f||f.size>2e6)return;const r=new FileReader();r.onload=()=>{S.photo=r.result;put();openSettings()};r.readAsDataURL(f)};
}};
