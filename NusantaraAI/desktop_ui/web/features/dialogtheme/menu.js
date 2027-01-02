// Menu dialog dikelompokkan; Account paling atas.
(()=>{
 const GROUPS=[['account','onoai','billing','upgrade'],['appearance','language','notifications','wellbeing','privacy'],
  ['projects','library','explore'],['knowledge','capabilities','plugins','code'],['apps','help']];
 dlg.tabIndex=-1;
 drawMenu=()=>{
  if(document.activeElement?.id==='sclose')dlg.focus();
  const names=new Map(MENU), known=GROUPS.flat();
  const rest=MENU.map(m=>m[0]).filter(id=>!known.includes(id));
  el('smenu').innerHTML=[...GROUPS,rest].map(g=>g.filter(id=>names.has(id))
    .map(id=>`<button class="${id===page?'on':''}" onclick="openSettings('${id}')">${names.get(id)}</button>`).join(''))
   .filter(Boolean).join('<hr>');
 };
})();