PAGES.plugins={async render(box){
 box.innerHTML='<h3>Plugins</h3><p>Memeriksa…</p>';
 const b=await api().blender_status(), on=S.plugins;
 if(page!=='plugins')return;
 box.innerHTML='<h3>Plugins</h3>'
 +row(`<b>Blender</b><br><span class="muted">Aplikasi: ${b.blender?'terpasang':'tidak terdeteksi'} · MCP: ${b.mcp?'terpasang':'tidak ada'} · ${b.state}</span>`,
   `<span><button id="connect">Koneksikan</button> ${sw('p_blender',on.blender)}</span>`)
 +row('<b>Code</b>',sw('p_code',on.code))
 +row('<b>Chat</b><br><span class="muted">Selalu aktif</span>',sw('p_chat',true,true))
 +'<p class="muted" id="hint">Jika Blender diaktifkan, pilih mode Blender di kiri atas.</p>';
 for(const k of ['blender','code'])el('p_'+k).onchange=e=>{on[k]=e.target.checked;put()};
 el('connect').onclick=async()=>{await this.render(box);if(el('hint')&&!el('spage').textContent.includes('Running'))el('hint').textContent='Buka Blender, aktifkan add-on MCP, jalankan server-nya, lalu klik Koneksikan lagi.'};
}};
