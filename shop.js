// Compatibility for pages cached before static affiliate links were introduced.
document.querySelectorAll('.notice').forEach(n=>n.textContent='As an Amazon Associate I earn from qualifying purchases.');
document.querySelectorAll('a[data-model]').forEach(a=>{
 const u=new URL(a.href);
 if(u.origin!=='https://www.amazon.com')return;
 u.searchParams.set('tag','pickform-20');
 a.href=u.href;
 if(!a.textContent.includes('(paid link)'))a.append(' (paid link)');
});
