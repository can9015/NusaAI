const MENU=[['projects','Projects'],['library','Your library'],['explore','Explore'],['account','Account'],['billing','Billing'],['appearance','Appearance'],['capabilities','Capabilities'],['notifications','Notifications'],['privacy','Privacy'],['wellbeing','Wellbeing'],['plugins','Plugins'],['code','Code']];
function drawMenu(){
 el('smenu').innerHTML='<button onclick="dlg.close()">× Tutup</button>'+MENU.map(([id,n])=>`<button class="${id===page?'on':''}" onclick="openSettings('${id}')">${n}</button>`).join('');
}
