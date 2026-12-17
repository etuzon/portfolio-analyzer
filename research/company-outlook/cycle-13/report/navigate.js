const routes={
  summary:[summary,["Decision","החלטה"],["Keep annual v6. Test the individual indicators.","להשאיר את גרסה 6 השנתית ולבחון כל מדד בנפרד"]],
  results:[results,["Accuracy","דיוק"],["Which changes can we forecast?","אילו שינויים אפשר לחזות?"]],
  history:[observations,["Cases","מקרים"],["Reconstruct the comparisons","שחזור ההשוואות"]],
  finance:[finance,["Filings","דוחות"],["What do the statements support?","מה עולה מהדוחות הכספיים?"]],
  peers:[peers,["Peers","השוואה"],["Do companies of similar size face the same pressures?","האם חברות בגודל דומה מתמודדות עם אותם לחצים?"]],
  forecasts:[forecasts,["Indicators","מדדים"],["Indicator forecasts for 2027","תחזיות המדדים לשנת 2027"]],
  pending:[pending,["Register","מרשם"],["Earlier forecasts awaiting results","תחזיות קודמות הממתינות לתוצאות"]],
  limits:[limits,["Limits","מגבלות"],["How much evidence would change the decision?","כמה ראיות דרושות כדי לשנות את ההחלטה?"]]
};
const active=()=>Object.hasOwn(routes,location.hash.slice(1))?location.hash.slice(1):"summary";
function render(restore=true){
  const id=active(),route=routes[id],focus=document.activeElement?.id;
  const opened=restore?Array.from(document.querySelectorAll("details[open]"),v=>v.dataset.item):[];
  document.documentElement.lang=t("en","he");
  document.dir=t("ltr","rtl");
  el("brand").textContent=t("Company Outlook · Research 13","תחזית לחברה · מחקר 13");
  el("language").textContent=t("עברית","English");
  el("language").lang=t("he","en");
  el("skip").textContent=t("Skip to report","דילוג לדוח");
  el("disclaimer").textContent=t("Research only · Frozen snapshot · No monitoring or trading signals","למחקר בלבד · תמונת מצב קבועה · ללא מעקב או איתותי מסחר");
  el("top").textContent=t("Back to top","חזרה למעלה");
  el("title").textContent=t(...route[2]);
  document.title=el("title").textContent+" · "+el("brand").textContent;
  document.querySelector("nav").innerHTML=Object.entries(routes).map(([k,v])=>`<a href="#${k}" ${id===k?'aria-current="page"':""}>${t(...v[1])}</a>`).join("");
  el("content").innerHTML=route[0]();
  for(const x of document.querySelectorAll("details"))if(opened.includes(x.dataset.item))x.open=true;
  if(restore&&focus)el(focus)?.focus({preventScroll:true});
}
const keysByList={
  cases:["result","year","signal"],future:["status","cohort"],open:["wave","period","panel","screen"],
  notes:["basis","decision","selection"],pairs:["branch","fit"],issuers:["branch","role"]
};
const clearList=id=>{
  S.page[id]=0;S.q[id]="";
  for(const k of keysByList[id])S[k]="all";
};
function change(control){
  const key=control.dataset.state;
  S[key]=control.value;
  if(key==="horizon"||key==="indicator"||key==="control"){
    S.page.cases=S.page.future=0;
    if(key==="horizon")S.year="all";
    if(key==="indicator"){S.signal="all";S.result="all"}
  }
  if(key==="wave"||key==="period")S.panel="all";
  for(const [k,v] of Object.entries(keysByList))if(v.includes(key))S.page[k]=0;
  render();
}
document.addEventListener("change",e=>{if(e.target.matches("select[data-state]"))change(e.target)});
document.addEventListener("input",e=>{
  const id=e.target.dataset.query;
  if(!id)return;
  S.q[id]=e.target.value;S.page[id]=0;
  el("list-"+id).innerHTML=listRenderers[id]();
});
function focusDestination(){
  if(S.navigateTo){
    const item=el("query-"+S.navigateTo);S.navigateTo=null;
    if(item){item.focus();item.scrollIntoView({block:"center"});return}
  }
  el("title").focus({preventScroll:true});window.scrollTo(0,0);
}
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
    const key=k.list;
    if(key==="issuers"||key==="pairs")S.peerSet=key;
    clearList(key);S.q[key]=k.cik;S.navigateTo=key;
    if(k.panel)S.panel=k.panel;
    if(k.measure){S.indicator=k.measure;clearList("cases")}
  }else if(k.indicator){
    S.indicator=k.indicator;
    if(k.control)S.control=k.control;
    if(k.horizon)S.horizon=k.horizon;
    clearList("cases");S.page.future=0;
    if(k.result)S.result=k.result;
  }else if(c.hash==="#title"){
    e.preventDefault();el("title").focus();window.scrollTo(0,0);return;
  }
  if(c.tagName==="A"&&c.hash==="#"+active()){
    e.preventDefault();render(false);focusDestination();
  }
});
window.addEventListener("hashchange",()=>{render(false);focusDestination()});
render(false);
