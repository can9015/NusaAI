// Indikator sumber yang sedang ditelusuri, daftar sumber, dan catatan ingatan.
const researchUI=(()=>{
 const host=u=>{try{return new URL(u).hostname.replace(/^www\./,'')}catch(e){return ''}};
 // ikon asli tiap situs; bila tidak ada, pakai ikon bola dunia
 const favicon=u=>`<img class="sicon" alt="" referrerpolicy="no-referrer" src="https://${esc(host(u))}/favicon.ico" onerror="this.outerHTML=icons.globe">`;
 function live(m){
  return (m.searching||[]).map((s,i,a)=>`<span class="src-pill${i===a.length-1&&!m.sources?' on':''}">${icons.site(s.id)} ${i===a.length-1&&!m.sources?'Menelusuri ':''}${esc(s.label)}</span>`).join('');
 }
 function done(m){
  const links=(m.sources||[]).filter(s=>/^https?:\/\//.test(s.url)).map((s,i)=>`<a class="src-pill" href="${esc(s.url)}" target="_blank" title="${esc(s.title)}">${favicon(s.url)} [${i+1}] ${esc(s.title)} <span class="muted">${esc(host(s.url))}</span></a>`).join('');
  return (links?`<div class="sources"><span class="muted">${icons.globe} Sumber yang ditelusuri</span>${links}</div>`:'')
   +(m.searching&&m.sources&&!m.sources.length?'<div class="muted">Sumber web tidak ditemukan atau tidak terjangkau; jawaban berasal dari model.</div>':'')
   +(m.memory?.length?`<div class="muted memory">Mengingat: ${m.memory.map(esc).join(' · ')}</div>`:'');
 }
 function onEvent(m,e){
  if(e.type==='searching')(m.searching||=[]).push({id:e.id,label:e.label});
  else if(e.type==='sources')m.sources=e.items;
  else if(e.type==='memory')m.memory=e.titles;
 }
 return {live,done,onEvent};
})();
