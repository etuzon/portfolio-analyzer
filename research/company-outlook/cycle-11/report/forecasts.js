const softwareNames={ADBE:"Adobe",DOCU:"DocuSign",ZM:"Zoom",AMZN:"Amazon",EBAY:"eBay",META:"Meta"};
function panelNames(){
  return {
    "annual-original":t("FY2026 · Original","2026 · שנתי מקורי"),
    "annual-screened":t("FY2026 · Screened","2026 · שנתי מסונן"),
    software:t("Sales · Software","מכירות · תוכנה"),holiday:t("Sales · Holiday","מכירות · עונת החגים"),
    "q1-original":t("Q1 · Original","רבעון 1 · מקורי"),
    "q1-screened":t("Q1 · Screened","רבעון 1 · מסונן"),
    "q2-original":t("Q2 · Original","רבעון 2 · מקורי"),
    "q2-screened":t("Q2 · Screened","רבעון 2 · מסונן"),
    forward:t("Q1 · US annual","רבעון 1 · ארה״ב שנתי"),
    forwardMix:t("Q1 · Mixed annual","רבעון 1 · מעורב שנתי"),
    forwardExt:t("Q1 · Quarterly only","רבעון 1 · רבעוני בלבד"),
    Q1_US:t("New Q1 · US","חדש · רבעון 1 · ארה״ב"),
    Q2_US:t("New Q2 · US","חדש · רבעון 2 · ארה״ב"),
    Q1_mixed:t("New Q1 · Mixed","חדש · רבעון 1 · מעורב"),
    Q2_mixed:t("New Q2 · Mixed","חדש · רבעון 2 · מעורב")
  };
}
const isSales=panel=>["holiday","software"].includes(panel);
function pendingRows(){
  const rows=[];
  for(const [panel,values] of Object.entries(data.panels)){
    for(const v of values){
      if(isSales(panel)){
        rows.push({panel,tag:"sales",name:softwareNames[v.symbol]+" · "+v.symbol,cik:v.cik,peers:[],record:v});
      }else if(panel.startsWith("forward")){
        const r=data.previous[v];
        rows.push({panel,tag:"recent",name:r.name,cik:v,peers:[...r.peers,...r.peerNames],record:r});
      }else{
        const r=data.issuers[v];
        rows.push({panel,tag:"old",name:r.name,cik:v,peers:r.peers.flatMap(k=>[k,data.issuers[k].name]),record:r});
      }
    }
  }
  for(const r of data.new)rows.push({panel:r.panel,tag:"new",name:r.name,cik:r.cik,
    peers:r.members.slice(1).flatMap(m=>[m.cik,m.name]),record:r});
  return rows.sort((a,b)=>a.name.localeCompare(b.name)||a.panel.localeCompare(b.panel));
}
const outstanding=pendingRows();
function deadline(panel){
  if(isSales(panel))return t("Announce by ","פרסום עד ")+b("31/03/2027")+" · "+t("File by ","דוח עד ")+b("30/04/2027");
  if(panel.startsWith("annual"))return t("Through ","עד ")+b("06/03/2028");
  return b(panel.toLowerCase().startsWith("q2")?"01/07/2027 – 30/09/2027":"01/04/2027 – 30/06/2027");
}
const oldLabels=()=>({...labels(),
  annualMargin:t("Net margin check","בדיקת שיעור הרווח הנקי"),operating:t("Operating margin check","בדיקת שיעור הרווח התפעולי"),
  cash:t("Cash flow check","בדיקת תזרים"),repeatCash:t("Repetition with cash check","חזרה עם בדיקת תזרים"),
  repeatMargin:t("Repetition with margin change","חזרה עם שינוי ברווחיות"),
  other_peers:t("Peers by issuer ID","עמיתות לפי מזהה מנפיק"),sales:t("Sales growth check","בדיקת צמיחת מכירות"),
  earnings:t("Earnings growth check","בדיקת צמיחת רווחים"),leverage:t("Debt to sales","יחס חוב למכירות"),
  liquidity:t("Liquidity check","בדיקת נזילות"),change:t("Margin change","שינוי ברווחיות"),
  service:t("Interest coverage check","בדיקת כיסוי ריבית"),sector:t("Cash check by industry","בדיקת תזרים לפי ענף"),
  cycle:t("Cash check by unemployment","בדיקת תזרים לפי רמת האבטלה")
});
function olderCompany(cik,role){
  const r=data.issuers[cik];
  const url="https://www.sec.gov/Archives/edgar/data/"+Number(cik)+"/"+r.accession.replaceAll("-","")+"/"+r.accession+"-index.htm";
  return '<h4>'+name(r.name)+'</h4><small>'+role+" · "+b(cik)+'</small>'+
    links([href(url,t("Annual","שנתי")),href(r.q3,t("Q3","רבעון 3"))]);
}
function older(r,cik,panel){
  const annual=panel.startsWith("annual"),q=r.quarter, names=oldLabels();
  const calls=annual?Object.entries(r.annual).map(([k,d])=>line(names[k],direction(d))).join(""):"";
  const cut=annual?t("Annual calls","תחזיות שנתיות"):t("Quarterly checks","בדיקות רבעוניות");
  const extra=q?["v6","third","growth","margin","both","nine","persistence","neutral"]
    .filter(k=>!annual||!(k in r.annual)).map(k=>line(names[k],direction(q[k]))).join(""):"";
  const issues={control:t("Control or reporting changes","שליטה או שינויים בדיווח"),asset_event:t("Acquisition or disposal","רכישה או מכירה"),
    q3_recast:t("Prior Q3 sales changes","שינוי במכירות ברבעון המקביל"),annual_sales_flag:t("Annual sales conflict","פער במכירות השנתיות")};
  const alerts=Object.entries({...r.alerts,control:r.control}).filter(([k,ids])=>ids.length&&(annual||k!=="annual_sales_flag"))
    .map(([k,ids])=>flag(issues[k]+" · "+ids.map(b).join(", "))).join("");
  return '<div class="split"><div><h3>'+cut+'</h3>'+line(t("v6 strength score","ציון חוסן בגרסה 6"),num(r.score,1))+calls+
    (extra&&annual?'<h3>'+t("Quarterly inputs for the same annual result","נתונים רבעוניים לאותה תוצאה שנתית")+'</h3>':"")+extra+
    '</div><div><h3>'+t("Original reports","דוחות מקור")+'</h3>'+olderCompany(cik,t("Target","חברה נבדקת"))+
    r.peers.map(k=>olderCompany(k,t("Peer","חברת השוואה"))).join("")+alerts+'</div></div>';
}
function salesForecast(r){
  const methods={raw:t("Midpoint","אמצע הטווח"),adjusted:t("Adjusted","אחרי התאמה"),
    growth:t("Repeat growth","חזרה על שיעור הצמיחה"),last:t("Repeat last quarter","חזרה על הרבעון האחרון"),
    year:t("Repeat prior year","חזרה על הרבעון המקביל"),always_up:t("Always up","תמיד עלייה")};
  return '<div class="split"><div><h3>'+t("Sales · USD millions","מכירות · מיליוני דולרים")+'</h3>'+
    Object.entries(methods).map(([k,label])=>line(label,(k==="always_up"?"":num(r.amounts[k],3)+" · ")+direction(r.directions[k]))).join("")+
    '</div><div><h3>'+t("Management guidance","תחזית ההנהלה")+'</h3>'+
    line(t("Range","טווח"),b(format(r.low,2)+" – "+format(r.high,2)))+
    line(t("Break-even estimate","אומדן לנקודת השוויון"),num(r.tie,3))+
    line(t("Period","תקופה"),r.end?b(r.start+" – "+r.end):t("Q1 FY2027","רבעון 1 בשנת הכספים 2027"))+
    line(t("Published","פורסם"),href(r.url,b(r.issued)))+
    note(t("A move beyond ±1% from the year-ago quarter defines direction. Keep the original midpoint and check the first announcement separately from the periodic filing.",
      "השינוי לעומת הרבעון המקביל צריך לחרוג מאחוז אחד לכל כיוון. יש לשמור על אמצע הטווח המקורי ולבדוק בנפרד את ההודעה הראשונה ואת הדוח התקופתי."))+'</div></div>';
}
function recentForecast(r){
  const titles=labels();
  const calls=Object.entries(r.calls).map(([k,d])=>line(titles[k],direction(d))).join("");
  const reports=[r.links,...r.peerLinks].map((m,i)=>'<h4>'+name([r.name,...r.peerNames][i])+'</h4>'+
    '<small>'+b([r.cik,...r.peers][i])+'</small>'+links([href(m.annual,t("Annual","שנתי")),
      href(m.q2,t("Q2","רבעון 2")),href(m.q3,t("Q3","רבעון 3"))])).join("");
  return '<div class="split"><div><h3>'+t("Frozen calls","תחזיות שנקבעו מראש")+'</h3>'+calls+
    '</div><div><h3>'+t("Target and two peers","החברה ושתי חברות ההשוואה")+'</h3>'+reports+
    '<button data-audit="'+r.cik+'">'+t("Review all figures","בדיקת כל הנתונים")+'</button></div></div>';
}
function newForecast(r){
  const titles=labels();
  const calls=Object.entries(titles).filter(([k])=>Object.hasOwn(r,k)).map(([k,title])=>
    line(title,k==="abstain"&&!r[k]?t("Withheld","לא ניתנה תחזית"):direction(r[k]))).join("");
  const concerns={
    merger:t("A proposed merger could affect continuity. Check the business and reporting basis at settlement.",
      "מיזוג מוצע עלול להשפיע על הרציפות. יש לבדוק את הפעילות ואת בסיס הדיווח עם קבלת התוצאות."),
    reit:t("Hotel property ownership and franchise fees involve different capital needs and revenue streams.",
      "בעלות על מלונות והכנסות מדמי זיכיון כרוכות בצורכי הון ובמקורות הכנסה שונים."),
    alternate_scope:t("The added candidate operates aircraft charters, unlike the medical device group. Similar asset ratios can select an unsuitable peer.",
      "המועמדת הנוספת מפעילה טיסות שכר ושאר החברות עוסקות בציוד רפואי. יחס נכסים דומה עלול להוביל להשוואה לא מתאימה."),
    revenue_basis:t("Twilio, Roblox and CoreWeave have materially different sources of revenue. Check comparability beyond industry codes.",
      "לחברות Twilio, Roblox ו־CoreWeave מקורות הכנסה שונים מהותית. יש לבדוק את הדמיון מעבר לקוד הענפי.")
  };
  const issues=(r.review||"").split(" ").filter(Boolean).map(k=>flag(concerns[k])).join("");
  const roles={target:t("Target","חברה נבדקת"),peer:t("Original peer","חברת השוואה מקורית"),
    alternate:t("Additional peer for input tests only","חברת השוואה נוספת לבדיקת נתוני הקלט בלבד")};
  const members=r.members.map(m=>'<div class="member"><div class="between"><h3>'+name(m.name)+'</h3>'+
    links([href(m.annual_url,t("Annual","שנתי")),href(m.q2_url,t("Q2","רבעון 2")),href(m.q3_url,t("Q3","רבעון 3"))])+
    '</div><small>'+roles[m.role]+" · "+b(m.cik)+" · "+b(m.country)+'</small>'+
    '<div class="split"><div>'+line(t("Sales","מכירות"),num(m.sales))+line(t("Prior sales","מכירות בתקופה המקבילה"),num(m.prior_sales))+
    line(t("Net PP&E / assets · FY2025","רכוש קבוע נטו מתוך הנכסים · 2025"),pct(m.intensity))+
    '</div><div>'+line(t("Parent earnings","רווח המיוחס לחברה האם"),num(m.net_income))+
    line(t("Group earnings","רווח מאוחד"),num(m.profit_loss))+'</div></div></div>').join("");
  return issues+'<div class="split"><div><h3>'+t("Frozen calls","תחזיות שנקבעו מראש")+'</h3>'+calls+
    '</div><div><h3>'+t("Reference group","קבוצת הייחוס")+'</h3>'+
    line(t("Largest / smallest annual sales","יחס המכירות השנתיות הגבוהות לנמוכות"),b(format(r.size_ratio,2)+"×"))+
    line(t("Previously studied members","חברות שנבדקו בעבר"),pair(r.historical_members,3))+
    '<h4>'+t("Peers selected for capital intensity","עמיתות שנבחרו לפי עצימות ההון")+'</h4>'+
    peerNames((r.capital_peers||"").split(" ").filter(Boolean).map(k=>r.members.find(m=>m.cik===k).name))+
    note(t("Use the first two peers for the outcome. Where there is a fourth company, the alternative uses the two closest net property, plant and equipment shares of total assets. This proxy cannot verify a common business model.",
      "לתוצאה משתמשים בשתי חברות ההשוואה המקוריות. כשיש חברה רביעית החלופה משתמשת בשתי החברות הקרובות ביותר לפי שיעור הרכוש הקבוע נטו מסך הנכסים. הדמיון במדד זה אינו מעיד בהכרח על מודל עסקי משותף."))+
    '</div></div>'+note(t("Q3 2026 · US dollars. Business address codes do not identify end markets.",
      "רבעון 3 בשנת 2026 · דולר ארה״ב. קודי כתובת העסק אינם מזהים את שוקי היעד."))+members;
}
function pendingEntry(v){
  const {panel,cik,name:title,tag,record:r}=v;
  let body,summary=quick("",panelNames()[panel]);
  const q3=t("Q3","רבעון 3");
  if(tag==="sales"){
    summary+=quick(t("Midpoint","אמצע"),num(r.amounts.raw,2))+quick(t("Adjusted","מותאם"),num(r.amounts.adjusted,2));
    body=salesForecast(r);
  }else if(tag==="old"){
    const annual=panel.startsWith("annual");
    summary+=quick(t("v6","גרסה 6"),direction(r.annual.v6))+
      (annual?quick(t("Repeat","חזרה"),direction(r.annual.persistence)):quick(q3,direction(r.quarter.third)));
    body=older(r,cik,panel);
  }else if(tag==="recent"){
    summary+=quick(q3,direction(r.calls.third))+quick(t("Acceleration","האצה"),direction(r.calls.accel));
    body=recentForecast(r);
  }else{
    summary+=quick(q3,direction(r.third))+quick(t("Partial","חלקי"),direction(r.normalized));
    body=newForecast(r);
  }
  const status=note(b(cik)+(r.sic?" · "+b("SIC "+r.sic):"")+" · "+deadline(panel));
  return entry(panel+"-"+cik,title,summary,status+body);
}
function openList(){
  const rows=outstanding.filter(v=>(state.openPanel==="all"||state.openPanel===v.panel)&&
    (state.openFilter==="all"||v.tag===state.openFilter)&&match(state.openQuery,v.cik,v.name,v.peers,v.record.sic||""));
  page(rows,outstanding.length,"openPage",pendingEntry);
}
function forecasts(){
  const panelOptions=Object.entries(panelNames()).filter(([k])=>outstanding.some(r=>r.panel===k));
  const registry=t("Separate filing windows","חלונות דיווח נפרדים");
  const scope={old:t("Earlier direction","כיוון בסבבים הקודמים"),sales:t("Sales guidance","תחזיות מכירות"),
    recent:t("Cycle 10","סבב 10"),new:t("Cycle 11","סבב 11")};
  const schedule=table(registry,[t("Panel","קבוצה"),t("Study","מחקר"),t("Evidence window","מועדי בדיקה"),t("Pending","בהמתנה")],
    panelOptions.map(([k,label])=>{
      const records=outstanding.filter(r=>r.panel===k);
      return {cells:['<button data-panel="'+safe(k)+'">'+label+'</button>',scope[records[0].tag],deadline(k),num(records.length)]};
    }));
  const newCount=data.new.length;
  html("content",intro(t("All 348 earlier forecasts remain pending after checking 380 SEC filing histories. Cycle 11 records "+newCount+" additional forecasts. Keep the original peers, thresholds and deadlines for every panel.",
    "כל 348 התחזיות הקודמות עדיין ממתינות לתוצאות אחרי בדיקת היסטוריית הדיווחים של 380 מנפיקים. בסבב 11 נוספו "+newCount+" תחזיות. בכל קבוצה נשמרות חברות ההשוואה המקוריות, דרישות הסף והמועדים."))+
    flag(t("No observed prospective accuracy is available. First-quarter and second-quarter results cover different periods in 2027. One reporting season cannot demonstrate stability across years. No monitoring is active.",
      "עדיין אין נתוני דיוק ממעקב עתידי. תוצאות הרבעון הראשון והשני שייכות לתקופות שונות ב־2027. עונת דיווח אחת אינה מאפשרת להראות יציבות לאורך שנים. אין מעקב אוטומטי פעיל."))+
    fold("schedule",registry+" · "+panelOptions.length,schedule)+
    '<section>'+heading(t("Forecast register","רשימת התחזיות"))+
    note(t("The new panels have quarterly data only. They test consolidated earnings where available, with a separate check requiring all three. Sales guidance is in millions of US dollars. Each score measures financial strength on a 0–100 scale.",
      "בקבוצות החדשות יש נתונים רבעוניים בלבד. נבדק הרווח המאוחד כשיש נתון זמין, ובנפרד כשיש נתון לכל שלוש החברות. תחזיות המכירות מוצגות במיליוני דולר ארה״ב. כל ציון מודד חוסן פיננסי בסולם של 0 עד 100."))+
    '<div class="filters">'+query("openQuery")+select("openFilter",t("Study","מחקר"),{all:t("All studies","כל המחקרים"),...scope})+
    select("openPanel",t("Panel","קבוצה"),[["all",t("All panels","כל הקבוצות")],...panelOptions])+reset()+'</div>'+ledger()+'</section>');
  bindList("openPage","openQuery",["openPanel","openFilter"],openList);
  for(const btn of document.querySelectorAll("[data-panel]"))btn.onclick=()=>{
    Object.assign(state,{openPage:0,openQuery:"",openFilter:"all",openPanel:btn.dataset.panel});
    render();el("openPanel").focus();el("openPanel").scrollIntoView({block:"center"});
  };
  el("records").onclick=e=>{
    const button=e.target.closest("[data-audit]");
    if(!button)return;
    openAudit(button.dataset.audit);
  };
}
