// Kotak crop dengan 8 titik. Nilai crop disimpan sebagai pecahan 0..1 dari ukuran gambar.
function cropBox(frame,onChange){
 const shade=frame.querySelector('.shade i'), box=frame.querySelector('.crop'), MIN=.05;
 let crop=null, drag=null;
 const limit=(v,a,b)=>Math.min(b,Math.max(a,v));
 function draw(){for(const el of [shade,box])Object.assign(el.style,{left:crop.x*100+'%',top:crop.y*100+'%',width:crop.w*100+'%',height:crop.h*100+'%'})}
 box.onpointerdown=e=>{
  e.preventDefault();box.setPointerCapture(e.pointerId);
  drag={h:e.target.dataset.h||'',px:e.clientX,py:e.clientY,c:{...crop}};
 };
 box.onpointermove=e=>{
  if(!drag)return;
  const r=frame.getBoundingClientRect(), dx=(e.clientX-drag.px)/r.width, dy=(e.clientY-drag.py)/r.height, {h,c}=drag;
  let l=c.x, t=c.y, rt=c.x+c.w, b=c.y+c.h;
  if(!h){l=limit(c.x+dx,0,1-c.w);t=limit(c.y+dy,0,1-c.h);rt=l+c.w;b=t+c.h}
  if(h.includes('w'))l=limit(l+dx,0,rt-MIN);
  if(h.includes('e'))rt=limit(rt+dx,l+MIN,1);
  if(h.includes('n'))t=limit(t+dy,0,b-MIN);
  if(h.includes('s'))b=limit(b+dy,t+MIN,1);
  Object.assign(crop,{x:l,y:t,w:rt-l,h:b-t});draw();onChange();
 };
 box.onpointerup=box.onpointercancel=()=>drag=null;
 return {show(c){crop=c;drag=null;draw()}};
}
