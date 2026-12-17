const routes={
  summary:[summary,["Decision","החלטה"],["Retain annual v6 unchanged","להשאיר את גרסה 6 השנתית ללא שינוי"]],
  history:[historyView,["Accuracy","דיוק"],["Historical accuracy and coverage","דיוק וכיסוי בנתוני העבר"]],
  confidence:[confidence,["Confidence","ביטחון"],["Calibration, abstention and independence","כיול, הימנעות מחיזוי ואי־תלות"]],
  audit:[audit,["Companies","חברות"],["Financial data quality","איכות הנתונים הכספיים"]],
  peers:[peerReview,["Peers","השוואה"],["Economic peer review","התאמה כלכלית של חברות ההשוואה"]],
  mistakes:[mistakes,["Errors","טעויות"],["Investigating incorrect forecasts","בדיקת תחזיות שגויות"]],
  pending:[pending,["Forecasts","תחזיות"],["Pending forecasts","תחזיות ממתינות"]],
  sources:[sources,["Sources","מקורות"],["Validation limits and sources","מגבלות האימות ומקורות"]]
};
const active=()=>Object.hasOwn(routes,location.hash.slice(1))?location.hash.slice(1):"summary";
function render(restore=true){
  const id=active(),route=routes[id],focus=document.activeElement?.id;
  const opened=restore?Array.from(document.querySelectorAll("details[open]"),v=>v.dataset.item):[];
  document.documentElement.lang=t("en","he");
  document.dir=t("ltr","rtl");
  el("brand").textContent=t("Company Outlook · Study 12","תחזית לחברה · מחקר 12");
  el("language").textContent=t("עברית","English");
  el("language").lang=t("he","en");
  el("skip").textContent=t("Skip to report","דילוג לדוח");
  el("disclaimer").textContent=t("Research snapshot · No live updates or trading signals","מחקר מקומי · ללא עדכונים חיים או איתותי מסחר");
  el("top").textContent=t("Back to top","חזרה למעלה");
  el("title").textContent=t(...route[2]);
  document.title=el("title").textContent+" · "+el("brand").textContent;
  document.querySelector("nav").innerHTML=Object.entries(routes).map(([k,v])=>`<a href="#${k}" ${id===k?'aria-current="page"':""}>${t(...v[1])}</a>`).join("");
  if(!metric(S.h,S.method))S.method=reference(S.h);
  el("content").innerHTML=route[0]();
  for(const x of document.querySelectorAll("details"))if(opened.includes(x.dataset.item))x.open=true;
  if(restore&&focus)el(focus)?.focus({preventScroll:true});
}
const clearList=id=>{
  S.page[id]=0;S.q[id]="";
  for(const k of resetKeys[id]||[])S[k]="all";
};
function change(control){
  const key=control.dataset.state;
  S[key]=control.value;
  if(key==="h"||key==="method")S.page.hist=0;
  if(key==="population")S.page.companies=0;
  if(key==="wave"||key==="period")S.panel="all";
  for(const [k,v] of Object.entries(resetKeys))if(v.includes(key))S.page[k]=0;
  render();
}
document.addEventListener("change",e=>{if(e.target.matches("select[data-state]"))change(e.target)});
document.addEventListener("input",e=>{
  const id=e.target.dataset.query;
  if(!id)return;
  S.q[id]=e.target.value;S.page[id]=0;
  el("list-"+id).innerHTML=listRenderers[id]();
});
document.addEventListener("click",e=>{
  const c=e.target.closest("button,a");
  if(!c)return;
  const k=c.dataset;
  if(c.id==="language"){
    S.he=!S.he;
    try{const url=new URL(location.href);url.searchParams.set("lang",t("en","he"));history.replaceState(null,"",url)}catch{}
    render();
  }else if(k.state)change(c);
  else if(k.page){
    S.page[k.page]=+c.value;
    el("list-"+k.page).innerHTML=listRenderers[k.page]();
    const focus=el(c.id);
    (focus&&!focus.disabled?focus:el("list-"+k.page).querySelector("button:enabled"))?.focus({preventScroll:true});
  }else if(k.reset){clearList(k.reset);render();el("query-"+k.reset).focus()}
  else if(k.period){
    clearList("open");S.period=k.period;S.wave="new";render();
    el("ledger").focus();el("ledger").scrollIntoView();
  }else if(k.cik){
    const key=c.hash==="#audit"?"companies":"open";
    S.q[key]=k.cik;S.page[key]=0;
    if(key==="companies"){S.status=S.kind=S.aspect=S.level=S.population="all"}
    else S.wave=S.period=S.panel=S.screen="all";
    S.navigateTo=key;
  }else if(c.hash==="#title"){
    e.preventDefault();el("title").focus();window.scrollTo(0,0);
  }
});
window.addEventListener("hashchange",()=>{
  render(false);
  if(S.navigateTo){
    const item=el("query-"+S.navigateTo);S.navigateTo=null;
    if(item){item.focus();item.scrollIntoView({block:"center"});return}
  }
  el("title").focus({preventScroll:true});window.scrollTo(0,0);
});
render(false);

