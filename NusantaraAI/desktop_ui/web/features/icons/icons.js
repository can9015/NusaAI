// Ikon SVG buatan sendiri untuk jenis file dan sumber pencarian (bukan logo resmi).
const icons=(()=>{
 const TYPES=[[/^(docx?|rtf|odt)$/,'DOC','#2457c5'],[/^pdf$/,'PDF','#c62828'],[/^(xlsx?|xlsm|csv)$/,'XLS','#1b7f3b'],
  [/^pptx?$/,'PPT','#d2601a'],[/^(zip|rar|7z|gz)$/,'ZIP','#8a6d1d'],[/^(png|jpe?g|webp|bmp|gif|tiff?)$/,'IMG','#7b3fbf'],
  [/^svg$/,'SVG','#b0307a'],[/^(mp3|wav|ogg|m4a)$/,'AUD','#0b7285'],[/^(mp4|mov|mkv|avi)$/,'VID','#5f3dc4'],
  [/^(py|js|ts|html|css|json|sql|bat|ps1|sh|xml|ya?ml|toml|ini)$/,'','#0b6e6e'],[/^(txt|md|log)$/,'TXT','#5f6368']];
 const badge=(text,color)=>`<svg class="ficon" viewBox="0 0 24 28" aria-hidden="true"><path d="M4 1h11l7 7v17a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V3a2 2 0 0 1 2-2z" fill="#fff" stroke="${color}" stroke-width="1.6"/><path d="M15 1v7h7" fill="none" stroke="${color}" stroke-width="1.6"/><rect x="2" y="15" width="20" height="9" fill="${color}"/><text x="12" y="22" text-anchor="middle" font-size="7" font-weight="700" font-family="Segoe UI,sans-serif" fill="#fff">${text}</text></svg>`;
 function file(name){
  const ext=String(name||'').toLowerCase().split('.').pop().replace(/[^a-z0-9]/g,'');
  const hit=TYPES.find(t=>t[0].test(ext));
  return hit?badge(hit[1]||ext.toUpperCase().slice(0,4),hit[2]):badge('FILE','#5f6368');
 }
 const globe='<svg class="sicon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M2 12h20M12 2c3 3 4 6.500 4 10s-1 7-4 10c-3-3-4-6.500-4-10s1-7 4-10z"/></svg>';
 const SITES={wikipedia:['W','#333'],wikipedia_en:['W','#333'],stackoverflow:['SO','#c4640f']};
 const site=id=>{const s=SITES[id];return s?`<svg class="sicon" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="11" fill="${s[1]}"/><text x="12" y="16" text-anchor="middle" font-size="${s[0].length>1?9:11}" font-weight="700" font-family="Georgia,serif" fill="#fff">${s[0]}</text></svg>`:globe};
 return {file,site,globe};
})();
