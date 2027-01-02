// Tempel gambar (Ctrl+V) ke chat atau Remove BG, dan salin gambar ke clipboard.
const clip=(()=>{
 let inPanel=false;
 // tujuan Ctrl+V mengikuti area yang terakhir diklik
 addEventListener('pointerdown',e=>{inPanel=!!e.target.closest('#rbg, #rbg-menu')},true);

 addEventListener('paste',e=>{
  if(document.querySelector('dialog[open]'))return;
  const images=[...e.clipboardData.items].filter(i=>i.kind==='file'&&i.type.startsWith('image/')).map(i=>i.getAsFile()).filter(Boolean);
  if(!images.length)return;
  const toPanel=inPanel&&removeBg.isOpen();
  // salinan dari Word/Excel berisi teks dan gambar: di luar panel, tempel sebagai teks
  if(!toPanel&&e.clipboardData.getData('text/plain'))return;
  e.preventDefault();
  const stamp=new Date().toTimeString().slice(0,8).replace(/:/g,'');
  // tangkapan layar selalu bernama "image.png", jadi diberi nama unik
  const named=images.map((f,n)=>/^image\.\w+$/i.test(f.name)?new File([f],`tempel-${stamp}${n?'-'+n:''}.${f.type.split('/')[1]}`,{type:f.type}):f);
  if(toPanel)removeBg.add(named);else addFiles(named);
 });

 // blob boleh berupa Promise supaya izin dari klik tombol tidak hangus
 const copyImage=blob=>navigator.clipboard.write([new ClipboardItem({'image/png':blob})]);
 return {copyImage};
})();
