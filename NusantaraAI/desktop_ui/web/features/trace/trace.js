// Jejak proses: skill dan langkah yang benar-benar dijalankan untuk tiap jawaban.
(()=>{
 const SKILL={chat:'Chat',code:'Code',file:'File',blender:'Blender',remove_bg:'Remove BG'};
 const host=u=>{try{return new URL(u).hostname.replace(/^www\./,'')}catch(e){return ''}};
 const short=(t,n=90)=>{t=String(t||'').split('\n')[0].trim();return t.length>n?t.slice(0,n)+'…':t};
 const add=(m,icon,label,detail='')=>(m.trace||=[]).push({icon,label,detail,t:Date.now()});

 const baseAsk=ask_;
 ask_=c=>{
  baseAsk(c);
  const m=run?.m;if(!m)return;
  const user=[...c.messages].reverse().find(x=>x.role==='user');
  add(m,'search','Memahami permintaan',short(user?.text));
  if(user?.files?.length)add(m,'folder','Membaca lampiran',user.files.map(f=>f.name).join(', '));
  render();
 };

 const baseEvent=onEvent;
 onEvent=(id,e)=>{
  const m=run&&run.id===id?run.m:null;
  if(m){
   if(e.type==='searching')add(m,'explore','Menelusuri '+e.label);
   else if(e.type==='sources')add(m,'library',e.items.length?`Membaca ${e.items.length} sumber`:'Tidak ada sumber yang terjangkau',[...new Set(e.items.map(s=>host(s.url)))].join(', '));
   else if(e.type==='composing')add(m,'edit','Menyusun jawaban');
   else if(e.type==='memory')add(m,'library','Mengingat percakapan lain',e.titles.join(', '));
   else if(e.type==='tool_end'&&String(e.name).startsWith('skill ')){m.skill=e.name.slice(6);add(m,'plugin','Skill '+(SKILL[m.skill]||m.skill))}
   else if(e.type==='artifact')add(m,'download','Membuat hasil',e.title||e.format||'');
   else if(e.type==='error')add(m,'close','Gagal',short(e.text||e.message));
   if(e.type==='done'||e.type==='error')m.seconds=Math.max(1,Math.round((Date.now()-(m.trace?.[0]?.t||Date.now()))/1000));
  }
  baseEvent(id,e);
 };

 const baseHtml=aiHtml;
 aiHtml=(m,i,last)=>{
  if(!m.trace?.length)return baseHtml(m,i,last);
  const live=run?.m===m&&busy, now=m.trace[m.trace.length-1];
  const head=live?now.label:[m.skill?'Skill '+(SKILL[m.skill]||m.skill):'Proses',m.trace.length+' langkah',m.seconds?m.seconds+' dtk':''].filter(Boolean).join(' · ');
  const rows=m.trace.map(s=>`<li>${icons.ui(s.icon)}<span>${esc(s.label)}${s.detail?`<small>${esc(s.detail)}</small>`:''}</span></li>`).join('');
  const block=`<details class="trace${live?' live':''}" data-k="${i}-trace"><summary>${esc(head)}</summary><ul>${rows}</ul></details>`;
  const steps=(m.steps||[]).filter(s=>!String(s.label).startsWith('Used skill '));
  return baseHtml({...m,steps},i,last).replace('<div class="ai">',()=>'<div class="ai">'+block);
 };
})();
