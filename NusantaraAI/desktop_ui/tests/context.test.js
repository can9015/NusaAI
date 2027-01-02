const test=require('node:test'), assert=require('node:assert');
const {resolve}=require('../web/features/connect/context.js');
const type=(text,last)=>resolve(text,last)?.type??null;

test('konteks GitHub',()=>{
 for(const t of ['audit repo github','audit repo github saya','audit github','cek repo github saya','saya mau audit repo github','bisa audit github?'])
  assert.equal(type(t),'github',t);
});
test('konteks PC',()=>{
 for(const t of ['audit pc','tolong audit folder pc saya','audit kode di komputer','periksa folder proyek'])
  assert.equal(type(t),'local',t);
});
test('belum jelas: tampilkan dua pilihan',()=>{
 for(const t of ['audit repo','saya mau audit repo','audit project saya','audit repo di pc dan github'])
  assert.equal(type(t),'ambiguous',t);
});
test('chat biasa tidak diganggu',()=>{
 for(const t of ['apa itu repo github?','bagaimana cara audit repo','audit laporan keuangan','cek pc saya lambat','review kode ini','audit kode berikut:\nx=1','halo','lanjutkan'])
  assert.equal(type(t),null,t);
});
test('alamat repo, termasuk pesan panjang dan branch',()=>{
 const long='https://github.com/can9015/NusaAI.git\n\naudit menyeluruh repo github. khususnya pada stable '+'supaya tepat '.repeat(30);
 assert.deepEqual(resolve(long),{type:'github',url:'https://github.com/can9015/NusaAI.git/tree/stable',auto:true});
 assert.deepEqual(resolve('https://github.com/a/b'),{type:'github',url:'https://github.com/a/b'});
 assert.equal(resolve('apa isi https://github.com/a/b'),null);
});
test('lanjutkan audit memakai target terakhir tanpa izin sekali yang lama',()=>{
 assert.deepEqual(resolve('lanjutkan audit',{type:'local',root:'C:/p',grant:'x'}),{type:'local',root:'C:/p',grant:'',auto:true});
 assert.equal(type('lanjutkan audit'),'ambiguous');
});
test('kata kerja audit lain perlu menyebut repo, folder, atau GitHub',()=>{
 for(const t of ['koreksi repo github','telusuri alur folder pc','pahami arsitektur repo','simpulkan repo github saya','cari bug di repo','mengaudit kode'])
  assert.notEqual(type(t),null,t);
 for(const t of ['koreksi kode ini','simpulkan artikel ini','perbaiki kalimat saya','cari bug','pahami alur fotosintesis'])
  assert.equal(type(t),null,t);
});
