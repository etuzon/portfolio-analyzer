function overview(){
  const rows=archive.filter(r=>r.sample==="final"&&graded(r,"accel")&&graded(r,"third"));
  const n=rows.length, accel=hits(rows,"accel"), third=hits(rows,"third");
  const strict=rows.filter(r=>r.strict).length;
  const delta=sign(100*(accel-third)/n);
  html("conclusion",t(`On ${n} final historical Q1 results, sales acceleration matched ${accel} and Q3 alone matched ${third}. The difference was ${b(delta)} percentage points. Check reporting changes and wait for new results before adopting a quarterly model.`,
    `ב־${n} תוצאות היסטוריות במדגם הסופי של הרבעון הראשון התקבלו ${accel} התאמות לפי האצה בצמיחת המכירות ו־${third} לפי הרבעון השלישי לבדו. ההפרש היה ${b(delta)} נקודות אחוז. לפני אימוץ מודל רבעוני כדאי לבדוק שינויים בבסיס הדיווח ולהמתין לתוצאות חדשות.`));
  const card=(value,caption,link)=>`<div><strong>${value}</strong>${link?`<a href="#${link}">${caption}</a>`:`<span>${caption}</span>`}</div>`;
  html("counts",card(b(strict+" / "+n),t("Q1 cases passing the stored data check","מקרי רבעון 1 שעברו את בדיקת הקבצים בלבד"))+
    card(count(latest.length),t("New Q1 forecasts","תחזיות חדשות לרבעון 1"),"forecasts")+
    card(count(271),t("Earlier forecasts still pending","תחזיות קודמות שממתינות לתוצאות"))+
    card(count(2187),t("Simulations for arithmetic only","הדמיות לבדיקת החישוב בלבד")));
  set("visibility",t("The 154 cases passed a check of stored extracts only. Recruitment also screened quarterly figures in memory. Excluding every group with a screened member leaves 12 forecasts and 7 grades. Both methods made identical calls and got 5 right. This subset cannot distinguish them.",
    "154 המקרים עברו בדיקה של הקבצים השמורים בלבד. בבחירת חברות חדשות נבדקו גם נתונים רבעוניים בזיכרון. אחרי הסרת כל קבוצה שבה נבדקה אחת החברות נותרו 12 תחזיות ורק 7 תוצאות. התחזיות לפי שתי השיטות היו זהות ושתיהן צדקו ב־5 מקרים. מדגם זה אינו מאפשר להכריע ביניהן."));
  set("compare",t("Historical comparisons","השוואות היסטוריות"));
  set("jump",t("Inspect company results","לתוצאות לפי חברה"));
  el("jump").href="#companies";
}
function show(id){
  el(id).focus({preventScroll:true});
  el(id).scrollIntoView({block:"start"});
}
function navigate(move=false){
  const target=location.hash.slice(1);
  const current=["forecasts","precision","review"].includes(target)?target:"results";
  for(const item of document.querySelectorAll("article"))item.hidden=item.id!==current;
  for(const link of document.querySelectorAll("nav a")){
    if(link.hash==="#"+current)link.setAttribute("aria-current","page");
    else link.removeAttribute("aria-current");
  }
  if(target==="companies"&&move)show("companiesTitle");
  else if(move){
    document.querySelector("article:not([hidden]) h1").focus({preventScroll:true});
    window.scrollTo(0,0);
  }
}
function render(preserve=false){
  const lang=state.he?"he":"en";
  document.documentElement.lang=lang;
  document.dir=state.he?"rtl":"ltr";
  document.title=t("Company Outlook · Cycle 10","תחזית לחברה · סבב 10");
  set("brand",document.title);
  set("language",t("עברית","English"));
  el("language").lang=state.he?"en":"he";
  const titles={
    results:[t("Results","תוצאות"),t("Keep annual v6. Test quarters separately.","להשאיר את גרסה 6 השנתית ולבדוק רבעונים בנפרד")],
    forecasts:[t("Pending forecasts","תחזיות פתוחות"),t("New forecasts for Q1 2027","תחזיות חדשות לרבעון הראשון של 2027")],
    precision:[t("Uncertainty","אי ודאות"),t("How much evidence is independent?","כמה מהתצפיות בלתי תלויות?")],
    review:[t("Filings and methods","דוחות ושיטות"),t("What the filings reveal","מה אפשר ללמוד מהדוחות")]};
  for(const [id,[caption,headline]] of Object.entries(titles)){
    document.querySelector(`nav a[href="#${id}"]`).textContent=caption;
    document.querySelector(`#${id} h1`).textContent=headline;
  }
  overview();
  results(preserve);
  schedule();
  pending(preserve);
  precision();
  planning();
  set("reviewIntro",t("These examples explain historical errors using the original disclosures. They leave the recorded forecasts and outcomes intact.",
    "הדוגמאות מסבירות טעויות היסטוריות בעזרת הדיווחים המקוריים. התחזיות והתוצאות שנרשמו נשמרו ללא שינוי."));
  stories();
  guidance(preserve);
  set("methodHeading",t("Reading the results","איך לקרוא את התוצאות"));
  method(preserve);
  set("provenance",t("Local research · Filed financial results only. No stock-return forecast. Original filings open online.",
    "מחקר מקומי על נתונים מדווחים בלבד. אין כאן תחזית לתשואה במניות. דוחות המקור נפתחים באינטרנט."));
  set("back",t("Back to top","לראש העמוד"));
  navigate();
}
function resetCompany(){
  state.kind="all";
  state.index=0;
  el("find").value="";
}
for(const id of ["sample","candidate","year","sic","kind","evidence"]){
  el(id).onchange=e=>{
    state[id]=e.target.value;
    state.index=0;
    if(id==="sample"){state.year="all";state.evidence="all";resetCompany()}
    if(id==="sample"||id==="year")state.sic="all";
    if(id==="kind")companies(cohort());
    else results();
  };
}
el("compareTo").onchange=e=>{state.compareTo=e.target.value;displayEffects(cohort())};

el("find").oninput=()=>{state.index=0;companies(cohort())};
el("clear").onclick=()=>{
  resetCompany();
  state.year=state.sic="all";
  state.evidence="all";
  results();
  el("find").focus();
};
for(const id of ["test","reference","group"]){
  el(id).onchange=e=>{state[id]=e.target.value;precision()};
}
el("examples").onclick=e=>{
  const button=e.target.closest("button[data-issuer]");
  if(!button)return;
  resetCompany();
  Object.assign(state,{sample:"final",year:"2025",sic:"all",evidence:"strict",candidate:"accel"});
  el("find").value=button.dataset.issuer;
  results();
  const item=el("cases").querySelector(`[data-id="final-2025-${button.dataset.issuer}"]`);
  if(item)item.open=true;
  location.hash="companies";
};
el("guide").onchange=e=>{state.guide=e.target.value;guidance()};
function setPanel(key){
  state.panel=key;
  state.page=0;
  state.filter="all";
  el("search").value="";
  schedule();
  pending();
}
el("panel").onchange=e=>setPanel(e.target.value);
el("schedule").onclick=e=>{
  const button=e.target.closest("button");
  if(button){setPanel(button.dataset.panel);show("panel")}
};
el("filter").onchange=e=>{state.filter=e.target.value;state.page=0;pending()};
el("search").oninput=()=>{state.page=0;pending()};
el("reset").onclick=()=>{setPanel(state.panel);el("search").focus()};
for(const [id,slot,focus] of [["pages","index","find"],["paging","page","search"]]){
  const [prev,next]=el(id).querySelectorAll("button");
  for(const [button,delta] of [[prev,-1],[next,1]])button.onclick=()=>{
    state[slot]+=delta;
    if(slot==="page")pending();else companies(cohort());
    show(focus);
  };
}
el("language").onclick=()=>{
  state.he=!state.he;
  render(true);
};
window.addEventListener("hashchange",()=>navigate(true));
document.querySelector("nav").onclick=e=>{
  const current=e.target.closest("a");
  if(current&&current.hash===location.hash){
    e.preventDefault();
    navigate(true);
  }
};
el("jump").onclick=e=>{
  e.preventDefault();
  show("companiesTitle");
};
el("back").onclick=e=>{
  e.preventDefault();
  document.querySelector("nav a[aria-current]").focus({preventScroll:true});
  window.scrollTo(0,0);
};
if(!Object.hasOwn(newGroups(),state.panel))state.panel=Object.keys(panels())[0];
render();
window.addEventListener("pageshow",()=>requestAnimationFrame(()=>location.hash==="#companies"?show("companiesTitle"):window.scrollTo(0,0)));
