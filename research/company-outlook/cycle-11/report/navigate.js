const routes={summary:overview,results,confidence,audit,international,forecasts,reading};
function titles(){
  return {
    summary:[t("Decision","המלצה"),t("Keep annual v6. Verify the financial inputs.","להשאיר את גרסה 6 השנתית ולאמת את נתוני הדוחות")],
    results:[t("Accuracy","דיוק"),t("Accuracy and coverage by sample","דיוק וכיסוי לפי מדגם")],
    confidence:[t("Confidence","רמת ביטחון"),t("Does greater agreement improve accuracy?","האם הסכמה רחבה משפרת את הדיוק?")],
    audit:[t("Filing audit","בדיקת דוחות"),t("When does the accounting basis matter?","מתי בסיס הדיווח משנה את התחזית?")],
    international:[t("International","מדגם בין־לאומי"),t("Foreign issuers in the historical test","מנפיקים זרים בבדיקת נתוני העבר")],
    forecasts:[t("Pending forecasts","תחזיות פתוחות"),t("Forecasts awaiting original filings","תחזיות שממתינות לדוחות המקוריים")],
    reading:[t("Errors and sources","טעויות ומקורות"),t("What the original reports explain","מה אפשר ללמוד מהדוחות המקוריים")]};
}
const active=()=>Object.hasOwn(routes,location.hash.slice(1))?location.hash.slice(1):"summary";
const openDetails={};
function capture(){
  const key=el("content").dataset.route;
  if(key)openDetails[key]=[...document.querySelectorAll("details[open]")].map(node=>node.dataset.key);
}
let focusAudit="";
function openAudit(cik){
  Object.assign(state,{auditQuery:cik,auditPage:0,auditFlag:"all",auditPanel:"all"});
  focusAudit=cik;
  location.hash="audit";
}
function render(preserve=true){
  if(preserve)capture();
  const root=document.documentElement;
  root.lang=t("en","he");root.dir=t("ltr","rtl");
  const tab=active(),title=titles()[tab];
  const brand=t("Company Outlook · Cycle 11","תחזית לחברה · סבב 11");
  document.title=brand+" · "+title[0];
  set("brand",brand);set("language",t("עברית","English"));el("language").lang=t("he","en");
  const nav=document.querySelector("nav");
  nav.innerHTML=Object.entries(titles()).map(([id,[caption]])=>'<a href="#'+id+'" '+(id===tab?'aria-current="page"':"")+'>'+caption+'</a>').join("");
  nav.setAttribute("aria-label",t("Report sections","פרקי הדוח"));
  document.querySelector("h1").textContent=title[1];
  el("content").dataset.route=tab;
  routes[tab]();
  const opened=new Set(openDetails[tab]||[]);
  document.querySelectorAll("[data-key]").forEach(d=>{if(opened.has(d.dataset.key))d.open=true});
  set("back",t("Back to top","לראש העמוד"));
  set("disclaimer",t("Local financial research · No stock-return prediction. The original filings open online.",
    "מחקר פיננסי מקומי · אין כאן תחזית לתשואת מניות. קישורים לדוחות המקור נפתחים באינטרנט."));
}
function navigate(){
  render();
  if(focusAudit&&active()==="audit"){
    const row=el("records").querySelector('[data-key="audit-'+focusAudit+'"]');
    focusAudit="";
    if(row){
      row.open=true;
      row.firstElementChild.focus({preventScroll:true});
      row.scrollIntoView({block:"start"});return;
    }
  }
  document.querySelector("h1").focus({preventScroll:true});window.scrollTo(0,0);
}
el("language").onclick=()=>{
  state.he=!state.he;
  const url=new URL(location.href);url.searchParams.set("lang",t("en","he"));
  try{history.replaceState(null,"",url)}catch{}
  render();
};
el("back").onclick=e=>{
  e.preventDefault();
  document.querySelector("nav a[aria-current]").focus({preventScroll:true});window.scrollTo(0,0);
};
document.querySelector("nav").onclick=e=>{
  const link=e.target.closest("a");
  if(link&&link.hash===location.hash){e.preventDefault();navigate()}
};
window.addEventListener("hashchange",navigate);
render(false);
