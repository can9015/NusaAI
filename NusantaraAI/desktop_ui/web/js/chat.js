let chats=[],cur=null,files=[],busy=false,run=null,hist=[],pos=-1;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';');
const api=()=>window.pywebview.api, save=()=>api().save(chats), chat=()=>chats.find(c=>c.id===cur);
const hl=s=>esc(s).replace(/(#(?!\d+;).*|(?<!:)\/\/.*)|(&#3[49];.*?&#3[49];)|\b(def|class|return|import|from|if|else|for|while|const|let|function|async|await|try|except)\b/g,
 (m,c,s,k)=>`<span class="${c?'c':s?'s':'k'}">${m}</span>`);
const math=t=>t.split(/(`[^`]*`)/).map((x,i)=>i%2&&!/^`\$[^`]*\$`$/.test(x)?x:x.replace(/`?\$\$?([^$\n]*[\\^][^$\n]*)\$\$?`?/g,(_,f)=>f
 .replace(/\\frac\{([^{}]*)\}\{([^{}]*)\}/g,'($1)/($2)').replace(/\\sqrt\{([^{}]*)\}/g,'√($1)').replace(/\\pi/g,'π').replace(/\\times/g,'×').replace(/\\cdot/g,'·').replace(/\\approx/g,'≈').replace(/\\leq?(?![a-z])/g,'≤').replace(/\\geq?(?![a-z])/g,'≥')
 .replace(/\^\{?([23])\}?/g,(m,n)=>n==='2'?'²':'³').replace(/\\text\{([^{}]*)\}/g,'$1'))).join('');
function md(t){
 return t.split(/^[ \t]*```/m).map((p,i)=>{
  if(i%2){const n=p.indexOf('\n');return codeUI.html(n<0?'':p.slice(0,n),n<0?p:p.slice(n+1))}
  return mdBlocks(math(p));
 }).join('');
}
// teks biasa: kode sebaris dilindungi dari tebal/miring
const mdInline=t=>esc(t).split(/(`[^`\n]+`)/).map((x,i)=>i%2?`<code>${x.slice(1,-1)}</code>`:x
 .replace(/\*\*(.+?)\*\*/g,'<b>$1</b>').replace(/(^|[^*\w])\*(?![\s*])([^*\n]+?)\*(?![*\w])/g,'$1<i>$2</i>')
 .replace(/\[([^\]]+)\]\((https?:[^)\s]+)\)/g,'<a href="$2" target="_blank">$1</a>')).join('');
const MD_ITEM=/^([ \t]*)([-*•]|\d+[.)])[ \t]+(.*)$/;
// dibaca per baris, jadi judul, daftar, dan tabel tetap rapi walau tanpa baris kosong
function mdBlocks(text){
 const lines=text.split(/\r?\n/), out=[];
 let i=0,m;
 const special=l=>/^\s{0,3}#{1,4}\s|^\s*\||^>\s?|^\s*(-{3,}|\*{3,})\s*$/.test(l)||MD_ITEM.test(l);
 while(i<lines.length){
  const line=lines[i];
  if(!line.trim()){i++;continue}
  if(m=line.match(/^\s{0,3}(#{1,4})\s+(.*)$/)){out.push(`<h${m[1].length+1}>${mdInline(m[2].replace(/\s*#+$/,''))}</h${m[1].length+1}>`);i++}
  else if(/^\s*(-{3,}|\*{3,})\s*$/.test(line)){out.push('<hr>');i++}
  else if(/^\s*\|/.test(line)){
   const rows=[];while(i<lines.length&&/^\s*\|/.test(lines[i]))rows.push(lines[i++].trim());
   const head=rows.length>1&&/^[|\s:-]+$/.test(rows[1]);
   out.push('<div class="tbl"><table>'+rows.filter(r=>!/^[|\s:-]+$/.test(r)).map((r,n)=>{
    const tag=head&&!n?'th':'td';
    return '<tr>'+r.replace(/^\||\|$/g,'').split('|').map(c=>`<${tag}>${mdInline(c.trim())}</${tag}>`).join('')+'</tr>'}).join('')+'</table></div>');
  }else if(MD_ITEM.test(line))out.push(mdList(lines,i,(n)=>i=n));
  else if(/^>\s?/.test(line)){
   const q=[];while(i<lines.length&&/^>\s?/.test(lines[i]))q.push(lines[i++].replace(/^>\s?/,''));
   out.push(`<blockquote>${q.map(mdInline).join('<br>')}</blockquote>`);
  }else{
   const p=[line];i++;while(i<lines.length&&lines[i].trim()&&!special(lines[i]))p.push(lines[i++]);
   out.push(`<p>${p.map(mdInline).join('<br>')}</p>`);
  }
 }
 return out.join('');
}
function mdList(lines,start,done){
 const first=lines[start].match(MD_ITEM), base=first[1].length, ordered=/\d/.test(first[2]), items=[];
 let i=start;
 while(i<lines.length){
  const m=lines[i].match(MD_ITEM);
  if(m&&m[1].length<=base+1){
   if(/\d/.test(m[2])!==ordered||m[1].length<base)break;
   items.push({text:[m[3]],sub:''});i++;
  }else if(m)items.at(-1).sub+=mdList(lines,i,n=>i=n);
  else if(lines[i].trim()&&/^\s{2,}/.test(lines[i])){items.at(-1).text.push(lines[i].trim());i++}
  else if(!lines[i].trim()){
   const next=lines.slice(i+1).find(l=>l.trim())?.match(MD_ITEM);
   if(!next||(next[1].length<=base+1&&/\d/.test(next[2])!==ordered))break;
   i++;
  }else break;
 }
 done(i);
 const num=ordered?parseInt(first[2]):1, tag=ordered?'ol':'ul';
 return `<${tag}${ordered&&num!==1?` start="${num}"`:''}>${items.map(x=>`<li>${x.text.map(mdInline).join('<br>')}${x.sub}</li>`).join('')}</${tag}>`;
}
const isImg=f=>f.type.startsWith('image/')&&f.data;
const chip=(f,i)=>isImg(f)?`<span class="thumb"><img src="${esc(f.data)}" alt="${esc(f.name)}" title="${esc(f.name)}">${i>=0?`<button title="Hapus" onclick="files.splice(${i},1);chips_()">×</button>`:''}</span>`:`<span class="chip">${f.type.startsWith('image/')&&f.data?`<img src="${esc(f.data)}" alt="">`:icons.file(f.name)} ${esc(f.name)} <span class="muted">${(f.size/1024).toFixed(0)} KB</span>${i>=0?`<button onclick="files.splice(${i},1);chips_()">×</button>`:''}</span>`;
const saveImg=(i,n)=>{const a=chat().messages[i].art[n];api().save_image(a.title,a.image)};
function preview(i){const pics=(chat().messages[i-1]?.sent||[]).filter(isImg);return pics.map(f=>`<div class="proc"><img src="${esc(f.data)}" alt=""><span class="timer"></span></div>`).join('')}
function aiHtml(m,i,last){
 const live=busy&&last;
 return `<div class="ai">${m.steps.map(s=>`<details data-k="${i}-${esc(s.id)}"><summary>${esc(s.label)}</summary>${esc(s.body)}</details>`).join('')}
 ${md(m.text)}${live?'':researchUI.done(m)}${m.art.map((a,n)=>a.document!==undefined?docPanel.card(i,n):a.image?`<figure class="result"><img src="${esc(a.image)}" alt="${esc(a.title)}" onclick="docPanel.open(chat().messages[${i}].art[${n}])" title="Buka preview"><button onclick="saveImg(${i},${n})">⬇ Simpan PNG</button></figure>`:`<details><summary>${esc(a.title||'Artifact')}</summary>${esc(a.content)}</details>`).join('')}
 ${live?preview(i):''}${live?`<div class="muted thinking"><span class="wave"><i></i><i></i><i></i><i></i></span>${esc((m.status||'Berpikir').replace(/…$/,''))} <span id="elapsed"></span></div>`:''}${live&&m.searching?`<div class="searching">${researchUI.live(m)}</div>`:''}
 ${m.error?`<div class="error">${esc(m.error)} <button onclick="regen()">Try again</button></div>`:''}
 ${live?'':`<div class="muted"><button title="Salin balasan" onclick="copyMsg(this,${i})">${icons.ui('copy')} Salin</button><button title="Bacakan" onclick="speak(this,${i})">${speaking===cur+':'+i?icons.ui('stop')+' Berhenti':icons.ui('speak')+' Bacakan'}</button>${last?'<button title="Buat ulang jawaban" onclick="regen()">'+icons.ui('retry')+' Ulangi</button>':''}</div>`}</div>`;
}
function render(){
 const c=chat(), box=document.getElementById('chat'), bottom=box.scrollHeight-box.scrollTop-box.clientHeight<80;
 const opened=[...msgs.querySelectorAll('details[open]')].map(d=>d.dataset.k);
 const h=new Date().getHours(), greet=h<11?'Selamat pagi':h<15?'Selamat siang':h<18?'Selamat sore':'Selamat malam';
 msgs.innerHTML=c?c.messages.map((m,i)=>m.role==='user'?`<div style="text-align:right">${(m.files||[]).map(f=>chip(f,-1)).join('')}</div><div class="user">${esc(m.text)}</div><div class="uact muted"><button title="Salin pesan" onclick="copyMsg(this,${i})">${icons.ui('copy')} Salin</button></div>`:aiHtml(m,i,i===c.messages.length-1)).join(''):`<div id="home"><img src="assets/brand/onoai.svg" alt=""> ${greet}</div>`;
 msgs.querySelectorAll('details').forEach(d=>d.open=opened.includes(d.dataset.k));
 box.style.flex=c?'1':'0 0 auto'; input.placeholder=c?'Reply…':'Ada yang bisa saya bantu?';
 title.textContent=c?c.title:''; more.hidden=!c; go_();
 list.innerHTML=chats.filter(x=>(!project.value||x.project===project.value)&&JSON.stringify([x.title,x.messages.map(m=>m.text)]).toLowerCase().includes(q.value.toLowerCase()))
  .map(x=>`<div class="row"><button class="grow" onclick="open_('${x.id}')">${esc(x.title)}</button><button onclick="menu('${x.id}')">⋯</button></div>`).join('');
 if(bottom)box.scrollTop=box.scrollHeight;
}
function go_(){document.querySelector('[title=Kembali]').disabled=pos<=0;document.querySelector('[title=Maju]').disabled=pos>=hist.length-1;document.getElementById('go').innerHTML=icons.ui(busy?'stop':'send')}
function open_(id,nohist){cur=id;if(!nohist){hist=hist.slice(0,pos+1);hist.push(id);pos++}render();input.focus()}
function go(d){if(hist[pos+d]!==undefined){pos+=d;open_(hist[pos],true)}}
function panel(t,html){side.style.display='block';side.innerHTML=`<button onclick="side.style.display='none'">×</button><h3>${esc(t)}</h3>${html}`}
function outline(){if(side.style.display==='block')return side.style.display='none';panel('Outline',(chat()?.messages||[]).filter(m=>m.role==='user').map(m=>`<p>${esc(m.text.slice(0,80))}</p>`).join(''))}
function library(){panel('Your library',chats.flatMap(c=>c.messages.flatMap(m=>m.files||[])).map(f=>chip(f,-1)).join('')||'Lampirkan file di chat untuk mengisinya.')}
async function plugins(){const r=await api().plugins();panel('Plugins',r.ok?r.items.map(p=>`<p>${esc(p.name)}: ${p.enabled?'aktif':'nonaktif'}</p>`).join(''):`<div class="error">${esc(r.error)}</div>`)}
function addProject(n){if(n&&![...project.options].some(o=>o.value===n))project.add(new Option(n,n))}
function ask(label,value,done){panel(label,`<input id="ans" value="${esc(value)}"> <button id="ok">Simpan</button>`);ok.onclick=()=>{side.style.display='none';done(ans.value.trim())}}
function newProject(){ask('Nama proyek','',n=>{addProject(n);project.value=n;open_(null)})}
function filterProject(){panel('Projects','Pilih proyek pada menu di bawah kotak input.')}
function menu(id){const c=chats.find(x=>x.id===id);
 panel(c.title,'<button id="rn">Rename</button><button id="ex">Export</button><button id="del">Delete</button>');
 rn.onclick=()=>ask('Judul baru',c.title,n=>{if(n){c.title=n;save();render()}});
 ex.onclick=()=>api().export('chat.md',c.messages.map(m=>`## ${m.role}\n\n${m.text}`).join('\n\n'));
 del.onclick=()=>{if(del.textContent==='Delete')return del.textContent='Klik lagi untuk hapus';if(busy&&id===run?.chat)stop();chats=chats.filter(x=>x.id!==id);save();side.style.display='none';open_(cur===id?null:cur)};
}
const copy=t=>navigator.clipboard.writeText(t).catch(()=>{const a=document.body.appendChild(document.createElement('textarea'));a.value=t;a.select();document.execCommand('copy');a.remove()});
function copyMsg(btn,i){copy(chat().messages[i].text).then(()=>{btn.innerHTML=icons.ui('check')+' Disalin';setTimeout(()=>btn.innerHTML=icons.ui('copy')+' Salin',1500)})}
const share=()=>chat()&&copy(chat().messages.map(m=>m.text).join('\n\n')).then(()=>panel('Share','Percakapan disalin ke clipboard.'));
let speaking=null;
function speak(btn,i){
 const key=cur+':'+i, stopIt=speaking===key&&speechSynthesis.speaking;speechSynthesis.cancel();speaking=null;
 if(!stopIt){const u=new SpeechSynthesisUtterance(chat().messages[i].text.replace(/```[\s\S]*?```/g,' ').replace(/[*#`>|_]/g,''));u.lang='id-ID';const v=speechSynthesis.getVoices().find(v=>v.name===S?.voice);if(v){u.voice=v;u.lang=v.lang}u.rate=+S?.rate||1;u.onend=u.onerror=()=>{if(speaking===key){speaking=null;render()}};speaking=key;speechSynthesis.speak(u)}
 render();
}
function voice(){const R=window.SpeechRecognition||window.webkitSpeechRecognition;if(!R)return panel('Suara','Input suara tidak tersedia. Tekan Win+H untuk dikte Windows.');const r=new R();r.lang=S?.dictation||'id-ID';r.onresult=e=>input.value+=e.results[0][0].transcript;r.onerror=()=>panel('Suara','Gagal merekam. Tekan Win+H untuk dikte Windows.');r.start()}
function chips_(){chips.innerHTML=files.map(chip).join('')}
function addFiles(l){for(const f of l){if(f.size>20e6){panel('File terlalu besar',esc(f.name)+' melebihi 20 MB.');continue}const r=new FileReader();r.onload=()=>{files.push({name:f.name,type:f.type,size:f.size,data:r.result});chips_()};r.readAsDataURL(f)}}
function send(){
 const text=input.value.trim();if(busy||(!text&&!files.length))return;
 let c=chat();if(!c){c={id:'c'+Date.now(),title:(text||files[0].name).slice(0,50),project:project.value,messages:[]};chats.unshift(c);open_(c.id)}
 c.messages.push({role:'user',text,files});files=[];input.value='';chips_();ask_(c);
}
function ask_(c){
 const u=c.messages.at(-1), history=c.messages.slice(0,-1).map(m=>({role:m.role,content:m.text}));
 // perintah lanjutan soal latar memakai gambar terakhir
 u.sent=u.files?.length?u.files:/background|bagro|latar|\bbg\b/i.test(u.text)?[...c.messages].reverse().find(x=>x.files?.some(isImg))?.files.filter(isImg)||docPanel.followUp(c.messages.slice(0,-1),u.text)||[]:docPanel.followUp(c.messages.slice(0,-1),u.text)||[];
 const m={role:'assistant',text:'',steps:[],art:[],error:''};c.messages.push(m);busy=true;run={id:'r'+Date.now(),chat:c.id,m,start:Date.now()};render();
 api().send(run.id,{message:u.text,files:u.sent,history,model:model.value,level:level.value,mode:mode.value.toLowerCase(),kind:kind.value.toLowerCase()});
}
function step(m,id,label,body,append){let s=m.steps.find(x=>x.id===id);if(!s)m.steps.push(s={id,label,body:''});s.label=label;s.body=append?s.body+body:body||s.body}
function onEvent(id,e){
 if(!run||run.id!==id)return;const m=run.m;
 if(e.type==='token')m.text+=e.text;
 else if(e.type==='status')m.status=e.text;
 else if(['searching','sources','memory'].includes(e.type))researchUI.onEvent(m,e);
 else if(e.type==='thinking')step(m,'think','Thought process',e.text||'',true);
 else if(e.type==='tool_start')step(m,e.id||e.name,`Menjalankan ${e.name}…`,e.input||'');
 else if(e.type==='tool_end')step(m,e.id||e.name,`Used ${e.name}`,e.output||'');
 else if(e.type==='source')step(m,'src','Searched sources',`${e.title||''} ${e.url||''}\n${e.snippet||''}\n`,true);
 else if(e.type==='artifact'){m.art.push(e);if((e.document!==undefined&&!e.source||e.image)&&run.chat===cur)docPanel.open(e)}
 else if(e.type==='error')m.error=e.message;
 else if(e.type==='done'){if(!m.art.length){m.art.push(...docPanel.codeFiles(m.text));if(m.art.length&&run.chat===cur)docPanel.open(m.art[0])}busy=false;run=null;save()}
 render();
}
function stop(){api().stop();busy=false;run=null;save();render()}
function regen(){const c=chat();if(busy||!c)return;c.messages.pop();ask_(c)}
input.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();send()}};
onkeydown=e=>{if(e.ctrlKey&&e.key.toLowerCase()==='n'){e.preventDefault();open_(null)}};
let depth=0;const isFile=e=>e.dataTransfer.types.includes('Files');
ondragenter=e=>{if(isFile(e)){depth++;drop.style.display='grid'}};
ondragleave=e=>{if(isFile(e)&&!--depth)drop.style.display='none'};
ondragover=e=>e.preventDefault();
ondrop=e=>{e.preventDefault();depth=0;drop.style.display='none';addFiles(e.dataTransfer.files)};
addEventListener('pywebviewready',async()=>{chats=await api().load();chats.forEach(c=>addProject(c.project));open_(null)});
setInterval(()=>{if(run)document.querySelectorAll('#elapsed,.timer').forEach(e=>e.textContent=Math.round((Date.now()-run.start)/1000)+' dtk')},500);
