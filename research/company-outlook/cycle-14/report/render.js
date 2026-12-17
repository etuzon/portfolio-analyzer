const pages={home,investors,inventory,earnings,drivers,methods,records,stress,audit,history:past};
function render(){
 let id=location.hash.slice(1); if(!Object.hasOwn(pages,id))id='home';
 const labels=titles();
 const expanded=[...document.querySelectorAll('details')].map(d=>d.open);
 const same=$('content').dataset.view===id,active=document.activeElement.id;
 const doc=document.documentElement;
 doc.dir=he?'rtl':'ltr';doc.lang=he?'he':'en';
 $('brand').textContent=t('Company Outlook  /  Research 14','תחזית לחברה  /  מחקר 14');
 $('day').innerHTML=b('F-011 · F-012')+'  ·  '+b('14/12/2026')+'  ·  '+t('Local study','מחקר מקומי');
 $('language').textContent=t('עברית','English');$('language').lang=t('he','en');
 document.title=$('brand').textContent+' · '+labels[id];
 $('nav').setAttribute('aria-label',t('Report sections','פרקי הדוח'));
 $('nav').innerHTML=Object.entries(labels).map(([k,v])=>`<a href="#${k}" ${k===id?'aria-current="page"':''}>${v}</a>`).join('');
 $('mobile').innerHTML=select('section',t('Section','פרק'),labels,id);
 $('content').innerHTML=pages[id]();$('content').dataset.view=id;
 $('foot').textContent=t('Local research only. No forecast revisions, production changes, monitoring or release. Original reports open online in a separate tab.','מחקר מקומי בלבד. אין תיקון תחזיות, שינוי במערכת הפעילה, ניטור או הפצה. הדוחות המקוריים נפתחים באינטרנט בלשונית נפרדת.');
 if(id==='records')showRows();
 if(same){
  document.querySelectorAll('details').forEach((d,i)=>d.open=expanded[i]||false);
  if(active)$(active)?.focus({preventScroll:true})
 }else{
  window.scrollTo(0,0);if(Object.keys(expanded).length||active)$('content').focus({preventScroll:true})
 }
}
document.addEventListener('change',e=>{
 const {id,value}=e.target;
 if(id==='section'){location.hash=value;return}
 if(e.target.tagName!=='SELECT'||!Object.hasOwn(state,id))return;
 state[id]=value;
 if(id==='test'){
  state.experiment=['if','iy'].includes(value)?'smooth':value==='of'?'reversion':'finished';
  state.comparator=({oq:'q3',of:'season',iq:'third',if:'persistence',iy:'persistence'})[value];
 }
 if(['sample','subset'].includes(id))state.page=0;
 render()
});
document.addEventListener('input',e=>{
 if(e.target.id==='search'){state.search=e.target.value;state.page=0;showRows()}
 if(e.target.id==='cost'){state.cost=Number(e.target.value);$('mult').textContent=state.cost+'×';$('costText').textContent='';$('costText').innerHTML=costText()}
});
$('language').onclick=()=>{he=!he;const url=new URL(location.href);url.searchParams.set('lang',he?'he':'en');try{window.history.replaceState(null,'',url)}catch{}render()};
window.addEventListener('hashchange',render);
render();
