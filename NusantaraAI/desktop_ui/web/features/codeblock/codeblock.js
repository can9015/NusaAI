// Blok kode: judul bahasa di kiri, tombol salin di kanan, berlaku untuk semua bahasa.
const codeUI=(()=>{
 const NAMES={dart:'Dart',py:'Python',python:'Python',js:'JavaScript',javascript:'JavaScript',jsx:'React JSX',ts:'TypeScript',typescript:'TypeScript',tsx:'React TSX',
  html:'HTML',xml:'XML',css:'CSS',scss:'SCSS',json:'JSON',yaml:'YAML',yml:'YAML',toml:'TOML',sql:'SQL',java:'Java',kotlin:'Kotlin',kt:'Kotlin',swift:'Swift',
  c:'C',cpp:'C++','c++':'C++',cs:'C#',csharp:'C#',php:'PHP',rb:'Ruby',ruby:'Ruby',go:'Go',rust:'Rust',rs:'Rust',md:'Markdown',markdown:'Markdown',
  powershell:'PowerShell',ps1:'PowerShell',ps:'PowerShell',cmd:'Command Prompt',bat:'Command Prompt',batch:'Command Prompt',
  bash:'Terminal',sh:'Terminal',shell:'Terminal',zsh:'Terminal',console:'Terminal',text:'Teks',txt:'Teks'};
 // dipakai bila model tidak menulis nama bahasa
 const GUESS=[['powershell',/(^|\n)\s*(\$\w+\s*=|(Get|Set|New|Write|Start|Remove)-\w+)/],['bash',/^\s*(\$ )?(cd|git|npm|pip|uv|flutter|dart|sudo|mkdir|python|winget|docker)\b/],
  ['dart',/import 'package:|void main\(\)/],['python',/(^|\n)\s*(def |from \w+ import |import \w+\s*(\n|$))/],['html',/^\s*<(!doctype|html|div)/i],['json',/^\s*[\[{]\s*"/],['sql',/^\s*(select|insert|update|create table)\b/i]];
 function html(info,code){
  const [lang='',...rest]=String(info).trim().split(/\s+/), id=lang.toLowerCase()||(GUESS.find(g=>g[1].test(code))?.[0]||'');
  const title=(NAMES[id]||lang||'Kode')+(rest.length?' · '+rest.join(' '):'');
  return `<div class="codebox"><div class="codehead"><span>${esc(title)}</span><button title="Salin kode" aria-label="Salin kode" onclick="codeUI.copy(this)">${icons.ui('copy')}</button></div><pre><code>${hl(code.replace(/\n$/,''))}</code></pre></div>`;
 }
 function copyCode(btn){
  copy(btn.closest('.codebox').querySelector('code').textContent).then(()=>{btn.innerHTML=icons.ui('check');setTimeout(()=>btn.innerHTML=icons.ui('copy'),1500)});
 }
 return {html,copy:copyCode};
})();
