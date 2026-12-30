// Tombol tutup diam di pojok kanan atas dialog, tidak ikut ter-scroll.
(()=>{
 const x=document.createElement('button');
 x.id='sclose';x.type='button';x.title='Tutup';x.setAttribute('aria-label','Tutup');
 x.innerHTML=icons.ui('close');x.onclick=()=>dlg.close();
 dlg.append(x);
 const base=drawMenu;
 drawMenu=()=>{base();el('smenu').querySelector('[onclick="dlg.close()"]')?.remove()};
})();