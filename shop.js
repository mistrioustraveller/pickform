const tag='';
document.querySelectorAll('.notice').forEach(n=>n.textContent=tag?'As an Amazon Associate I earn from qualifying purchases.':'These Amazon links currently earn no commission.');
if(tag)document.querySelectorAll('a[data-model]').forEach(a=>a.href+='&tag='+encodeURIComponent(tag))
