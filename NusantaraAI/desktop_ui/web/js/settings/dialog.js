let S=null, page='account';
const PAGES={};
const dlg=document.body.appendChild(document.createElement('dialog'));
dlg.id='settings';
dlg.innerHTML='<nav id="smenu"></nav><section id="spage"></section>';
const row=(label,control)=>`<div class="set"><span>${label}</span>${control}</div>`;
const sw=(id,on,off)=>`<input type="checkbox" class="sw" id="${id}" ${on?'checked':''} ${off?'disabled':''}>`;
const el=id=>document.getElementById(id);
const put=()=>{api().set_settings(S);apply()};
function bind(id,key){el(id).onchange=e=>{const t=e.target;S[key]=t.type==='checkbox'?t.checked:t.type==='number'?Math.max(0,+t.value):t.value;put()}}
function apply(){
 document.body.classList.toggle('dark',S.theme==='dark');document.body.classList.toggle('wrap',S.wrap);
 document.body.style.fontSize=S.font+'px';
 const modes=['Chat'].concat(S.plugins.code?['Code']:[],S.plugins.blender?['Blender']:[]), was=kind.value;
 kind.innerHTML=modes.map(m=>`<option>${m}</option>`).join('');if(modes.includes(was))kind.value=was;
 foot.textContent='● '+(S.name||'Akun lokal')+' · Settings';
}
async function openSettings(id){if(!S)return;page=id||page;if(!dlg.open)dlg.showModal();drawMenu();await PAGES[page].render(el('spage'))}
plugins=()=>openSettings('plugins');
foot.style.cursor='pointer';foot.onclick=()=>openSettings('account');
let lastBreak=Date.now(), wasBusy=false;
setInterval(()=>{
 if(S?.sound&&wasBusy&&!busy){const a=new AudioContext(),o=a.createOscillator();o.connect(a.destination);o.start();o.stop(a.currentTime+.15)}
 wasBusy=busy;
 if(S?.break_minutes&&Date.now()-lastBreak>S.break_minutes*60000){lastBreak=Date.now();panel('Istirahat','Sudah waktunya rehat sebentar.')}
},700);
addEventListener('pywebviewready',async()=>{S=await api().get_settings();apply()});
