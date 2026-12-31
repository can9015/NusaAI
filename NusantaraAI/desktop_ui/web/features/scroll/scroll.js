// Tombol turun ke bawah, ikuti jawaban asisten, dan kotak ketik maksimal 8 baris.
(()=>{
 const MAX_LINES=8;
 const box=document.getElementById('chat'), composer=document.getElementById('composer');
 const btn=document.createElement('button');
 btn.className='gobottom';btn.hidden=true;btn.title='Ke pesan terbaru';btn.setAttribute('aria-label',btn.title);
 btn.innerHTML='<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 5v14M5 12l7 7 7-7"/></svg>';
 composer.prepend(btn);

 let follow=true, lastTop=0, shown=null, lastValue='';
 const near=()=>box.scrollHeight-box.scrollTop-box.clientHeight<40;
 const update=()=>{btn.hidden=follow||near()};
 const down=smooth=>{follow=true;box.scrollTo({top:box.scrollHeight,behavior:smooth?'smooth':'auto'});update()};
 btn.onclick=()=>{down(true);input.focus()};
 // hanya gerakan ke atas yang menghentikan ikut-otomatis
 box.addEventListener('scroll',()=>{if(near())follow=true;else if(box.scrollTop<lastTop)follow=false;lastTop=box.scrollTop;update()});

 function fit(){
  const s=getComputedStyle(input), line=parseFloat(s.lineHeight)||parseFloat(s.fontSize)*1.65;
  const max=Math.round(line*MAX_LINES+parseFloat(s.paddingTop)+parseFloat(s.paddingBottom));
  const top=input.scrollTop;
  input.style.height='auto';
  const full=input.scrollHeight;
  input.style.height=Math.min(full,max)+'px';
  input.style.overflowY=full>max+1?'auto':'hidden';
  input.scrollTop=input.selectionEnd===input.value.length?full:top;
  lastValue=input.value;
 }
 input.addEventListener('input',fit);
 setInterval(()=>{if(input.value!==lastValue)fit()},300); // isian dari suara atau kode

 const baseRender=render;
 render=()=>{
  const top=box.scrollTop;
  if(cur!==shown){shown=cur;follow=true}
  baseRender();
  if(follow)down();else box.scrollTop=top;
  fit();update();
 };
 // kirim pesan atau buat ulang: langsung ke bawah
 const baseAsk=ask_;
 ask_=c=>{if(S?.scroll_on_send!==false)follow=true;baseAsk(c)};
 // jawaban selesai: fokus ke balasan terbaru
 const baseEvent=onEvent;
 onEvent=(id,e)=>{
  const mine=run&&run.id===id&&run.chat===cur;
  baseEvent(id,e);
  if(mine&&e.type==='done')requestAnimationFrame(()=>down(true));
 };
 // gambar dimuat atau ukuran berubah
 const watch=new ResizeObserver(()=>{if(follow&&cur)box.scrollTop=box.scrollHeight;update()});
 watch.observe(box);watch.observe(document.getElementById('msgs'));
})();