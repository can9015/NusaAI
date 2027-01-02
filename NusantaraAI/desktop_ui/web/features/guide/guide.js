// "Lanjut yang mana?" di akhir jawaban terakhir ditampilkan sebagai tombol yang bisa diklik.
const guideUI=(()=>{
 const NEXT=/(?:^|\n)[ \t]*(?:#{1,4}[ \t]*|\*\*)?(?:Lanjut(?:kan)? yang mana|What(?:'s)? next)\??(?:\*\*)?:?[ \t]*\n+((?:[ \t]*(?:[-*•]|\d+[.)])[ \t]+[^\n]+\n?){1,4})\s*$/i;
 function split(text){
  const found=String(text||'').match(NEXT);
  if(!found)return {text,options:[]};
  const options=found[1].trim().split('\n').map(l=>l.trim().replace(/^([-*•]|\d+[.)])\s+/,'').replace(/[*`"]/g,'').trim()).filter(Boolean);
  return {text:text.slice(0,found.index).trimEnd(),options};
 }
 const base=aiHtml;
 aiHtml=(m,i,last)=>{
  if(!last||busy)return base(m,i,last);
  const {text,options}=split(m.text);
  if(!options.length)return base(m,i,last);
  const chips=`<div class="next"><span class="muted">Lanjut yang mana?</span>${options.map(o=>`<button type="button" data-next="${esc(o)}">${esc(o)}</button>`).join('')}</div>`;
  return base({...m,text},i,last).replace(/<\/div>\s*$/,()=>chips+'</div>');
 };
 msgs.addEventListener('click',e=>{
  const b=e.target.closest('button[data-next]');if(!b||busy||input.value.trim())return;
  input.value=b.dataset.next;send();
 });
 return {split};
})();
