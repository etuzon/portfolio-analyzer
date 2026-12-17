const views = {results,factors,companies,outlooks,studies,validation};
const viewId = () => location.hash.slice(1)==='factors-check' ? 'factors' :
  Object.hasOwn(views,location.hash.slice(1)) ? location.hash.slice(1) : 'results';
function sizeTables() {
  for(const node of main.querySelectorAll('.scroll')) {
    if(node.closest('details:not([open])')) continue;
    node.classList.toggle('wide',node.scrollWidth>node.clientWidth+1);
  }
}
function render(restore='') {
  const key=viewId(), root=document.documentElement;
  const expanded=[...main.querySelectorAll('details[open]')].map(x=>x.id);
  root.lang=t('en','he');
  root.dir=t('ltr','rtl');
  $('#skip').textContent=t('Skip to findings','דילוג לממצאים');
  $('#brand').textContent=t('Company Outlook · Cycle 17','תחזית לחברה · סבב 17');
  document.title=pages()[key]+' · '+$('#brand').textContent;
  const lang=$('#language');
  lang.lang=t('he','en');
  lang.textContent=t('עברית','English');
  $('nav').setAttribute('aria-label',t('Report sections','פרקי הדוח'));
  $('nav').innerHTML=Object.entries(pages()).map(([id,name])=>
    `<a href="#${id}"${id===key?' aria-current="page"':''}>${name}</a>`).join('');
  main.dataset.view=key;
  main.innerHTML=views[key]();
  for(const id of expanded) {
    const el=document.getElementById(id);
    if(el) el.open=true;
  }
  $('footer .wrap').innerHTML=`<span>${t(
    'Offline report · 15/12/2026 · Original sources open online in a new tab. No change to production.',
    'דוח מקומי · 15/12/2026 · המקורות נפתחים ברשת בלשונית חדשה. המודל הפעיל לא השתנה.'
  )}</span><a href="#results">${t('Findings','ממצאים')}</a>`;
  sizeTables();
  if(restore) $(restore)?.focus({preventScroll:true});
}
function resetFilters(method='early',result='all') {
  Object.assign(state,{query:'',year:'all',sector:'all',sample:'all',method,result,page:0});
}
function list() {
  $('#records').innerHTML=records();
}
function navigate() {
  const target=location.hash==='#factors-check'?'#factors-check':'#main';
  render(target);
  if(target==='#main') window.scrollTo(0,0);
  else $(target).scrollIntoView();
}
$('#language').addEventListener('click',()=>{
  state.he=!state.he;
  render('#language');
});
$('#skip').addEventListener('click',ev=>{
  ev.preventDefault();
  main.focus();
});
main.addEventListener('input',ev=>{
  if(ev.target.id==='query') {
    state.query=ev.target.value;
    state.page=0;
    list();
  }
});
main.addEventListener('change',ev=>{
  const {id,value}=ev.target;
  if(main.dataset.view==='companies' && ['method','year','sector','sample','result'].includes(id)) {
    state[id]=value;
    state.page=0;
    list();
  } else if(['measure','sort','balance','method','israelMethod','israelCompany','quality','growth','secondary'].includes(id)) {
    state[id]=value;
    render('#'+id);
  }
});
main.addEventListener('click',ev=>{
  const el=ev.target.closest('a,button');
  if(!el) return;
  if(el.dataset.method) {
    resetFilters(el.dataset.method,el.dataset.result);
  } else if(el.dataset.horizon) {
    state.horizon=el.dataset.horizon;
    if(!originYears().includes(state.year)) state.year='all';
    if(!sectors().includes(state.sector)) state.sector='all';
    if(!labels()[state.sample] && !noteLabels()[state.sample]) state.sample='all';
    state.page=0;
    render(`[data-horizon="${state.horizon}"]`);
  } else if(el.id==='next'||el.id==='prev') {
    state.page+=el.id==='next'?1:-1;
    list();
    const btn=$('#'+el.id);
    (btn && !btn.disabled?btn:$('#count')).focus({preventScroll:true});
  } else if(el.id==='reset') {
    resetFilters();
    render('#query');
  }
});
window.addEventListener('resize',sizeTables);
main.addEventListener('toggle',ev=>{
  if(ev.target.open) sizeTables();
},true);
window.addEventListener('hashchange',navigate);
if(location.hash) navigate(); else render();
