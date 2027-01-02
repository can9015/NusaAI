// Menu kecil titik tiga: rename, export, delete.
(()=>{
 const pop=document.createElement('div');pop.className='cmenu';pop.hidden=true;
 pop.innerHTML=['rename:Rename','export:Export','delete:Delete'].map(x=>{const [a,t]=x.split(':');return `<button data-a="${a}">${t}</button>`}).join('');
 const dlg=document.createElement('dialog');dlg.className='rename';
 dlg.innerHTML='<form method="dialog"><h3>Rename chat</h3><input required maxlength="80" aria-label="Judul chat"><div><button type="button" data-cancel>Batal</button><button class="primary">Simpan</button></div></form>';
 document.body.append(pop,dlg);
 const field=dlg.querySelector('input');
 let target=null;
 const close=()=>{pop.hidden=true};

 menu=id=>{
  const anchor=window.event?.target.closest('button');
  if(!anchor||(!pop.hidden&&target===id))return close();
  target=id;pop.hidden=false;
  const r=anchor.getBoundingClientRect();
  pop.style.left=Math.max(8,Math.min(r.left,innerWidth-pop.offsetWidth-8))+'px';
  pop.style.top=(r.bottom+pop.offsetHeight+8>innerHeight?r.top-pop.offsetHeight-4:r.bottom+4)+'px';
 };

 pop.onclick=e=>{
  const a=e.target.closest('[data-a]')?.dataset.a, c=chats.find(x=>x.id===target);
  close();if(!a||!c)return;
  if(a==='rename'){field.value=c.title;dlg.showModal();field.select()}
  if(a==='export'){
   const name=c.title.replace(/[\\/:*?"<>|\n]+/g,' ').trim()||'chat';
   api().export(name+'.md','# '+c.title+'\n\n'+c.messages.map(m=>`## ${m.role==='user'?'Anda':'OnoAI'}\n\n${m.text}`).join('\n\n'));
  }
  if(a==='delete'){
   if(busy&&run?.chat===c.id)stop();
   chats=chats.filter(x=>x.id!==c.id);save();
   if(cur===c.id)open_(null);else render();
  }
 };
 dlg.querySelector('[data-cancel]').onclick=()=>dlg.close();
 dlg.querySelector('form').onsubmit=()=>{
  const c=chats.find(x=>x.id===target), title=field.value.trim();
  if(c&&title){c.title=title;save();render()}
 };
 addEventListener('pointerdown',e=>{if(!pop.contains(e.target)&&!e.target.closest('[onclick^="menu("]'))close()});
 addEventListener('keydown',e=>{if(e.key==='Escape')close()});
 addEventListener('resize',close);
 document.getElementById('recents').addEventListener('scroll',close);
})();
