// Penentu konteks chat: GitHub, folder PC, belum jelas (ambiguous), atau chat biasa (null).
// Fungsi murni tanpa DOM, supaya bisa diuji dengan Node.
const chatContext=(()=>{
 const QUESTION=/^(apa|apakah|bagaimana|gimana|kenapa|mengapa|cara|what|how|why)\b/;
 const LEAD='(?:(?:tolong|coba|mohon|bantu|bantuin|please|saya|aku|gue|mau|ingin|pengen|bisa|bisakah|dong|sekarang)[\\s,]+)*';
 const VERBS='audit|mengaudit|review|periksa|memeriksa|cek|mengecek|koreksi|mengoreksi|telusuri|menelusuri|pahami|memahami|simpulkan|menyimpulkan|analisa|analisis|menganalisa|menganalisis|evaluasi|perbaiki|cari (?:bug|error|eror|masalah)';
 const COMMAND=new RegExp('^'+LEAD+'('+VERBS+')(?:kan|in)?\\b');
 const ANY_VERB=new RegExp('\\b('+VERBS+')(?:kan|in)?\\b');
 const AGAIN=/^(?:(?:tolong|coba)\s+)?(lanjut(?:kan)?|teruskan|ulangi)\s+(?:lagi\s+)?audit(?:nya)?(?:\s+(?:tadi|lagi))?[.!?]*$/;
 const GITHUB=/\bgithub\b/, PC=/\b(pc|komputer|laptop|folder|direktori|directory|lokal|local)\b/;

 function branch(text){
  return text.match(/\b(?:branch|cabang)\s+([\w.\/-]*\w)/i)?.[1]
   ||text.match(/\b(?:pada|di)\s+(stable|main|master|develop)\b/i)?.[1]||'';
 }

 // last: target audit terakhir di chat ini, bila ada
 function resolve(input,last){
  const text=String(input||'').trim(), lower=text.toLowerCase();
  const found=text.match(/https?:\/\/github\.com\/[^\s"'<>()]+/i)?.[0];
  if(found){
   let url=found.replace(/[.,;!?]+$/,'');
   const rest=text.replace(found,' ').trim(), words=rest.toLowerCase();
   // alamat saja: ditawari audit tanpa memulai pemilihan berkas otomatis
   if(!rest)return {type:'github',url};
   if(QUESTION.test(words))return null;
   if(!(/\baudit\b/.test(words)||(rest.length<=200&&ANY_VERB.test(words))))return null;
   const ref=branch(rest);
   if(ref&&!/\/tree\//.test(url))url=url.replace(/\/$/,'')+'/tree/'+ref;
   return {type:'github',url,auto:true};
  }
  if(AGAIN.test(lower))return last&&last.type!=='ambiguous'?{...last,grant:'',auto:true}:{type:'ambiguous',auto:true};
  const verb=lower.match(COMMAND)?.[1];
  if(!verb||text.length>200||text.includes('\n')||text.includes('```')||/\b(berikut|di bawah)\b/.test(lower))return null;
  const github=GITHUB.test(lower), pc=PC.test(lower), repo=/\b(repo|repository)\b/.test(lower);
  const project=/\b(proyek|project|kode|code)(ku|nya)?\b/.test(lower);
  // selain "audit", kata kerjanya terlalu umum: perlu menyebut repo, folder, atau GitHub
  if(/audit$/.test(verb)?!(github||pc||repo||project):!(github||repo||/\bfolder\b/.test(lower)))return null;
  const type=github&&!pc?'github':pc&&!github?'local':'ambiguous';
  const ref=type==='local'?'':branch(text);
  return {type,auto:true,...(ref?{ref}:{})};
 }
 return {resolve};
})();
if(typeof module!=='undefined')module.exports=chatContext;
