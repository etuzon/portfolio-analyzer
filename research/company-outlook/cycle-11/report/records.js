const groupInfo=c=>data.selection[c.year+"-"+c.cik];
const profile=(year,k)=>data.inputs[year+"-"+k];
const methodGroup=c=>c.dataset==="forward"?"open":c.dataset;
function caseInputs(c){
  const record=groupInfo(c);
  if(!record||!["annual","q1"].includes(c.dataset))return "";
  const mode=methodGroup(c);
  const annual=mode==="annual";
  const name=t("Original earnings and sales","הרווח והמכירות המקוריים");
  const fields=annual?["sales","ni","group"]:["qs","qp","qn","qg"];
  const heads=[t("Company","חברה"),t("Sales","מכירות"),t("Prior sales","מכירות קודמות"),
    t("Original income","רווח מקורי"),t("Group profit","רווח מאוחד")];
  if(annual)heads.splice(1,2,t("Year","שנה"),t("Sales","מכירות"));
  const rows=[c.cik,...record.original.split(" ")].flatMap(k=>{
    const issuer=profile(c.year,k),acc=annual?issuer.a:issuer.q;
    const url=companyUrl(k,{acc});
    const firm=href(url,'<span class="name" dir="ltr">'+safe(issuer.name)+'</span>');
    const amounts=fields.map(f=>num(issuer[f]));
    if(!annual)return [{cells:[firm,...amounts]}];
    return [{cells:[firm,b(c.year-1),...amounts]},
      {cells:[firm,b(c.year-2),num(issuer.prior),num(issuer.old),num(issuer.oldgroup)]}];
  });
  const original=annual&&record.scores?
    line(t("v6 and partial score","ציון גרסה 6 וציון לאחר התאמה חלקית"),
      num(record.scores[0],1)+" / "+num(record.scores[1],1)):"";
  const when=annual?t("Annual report for ","דוח שנתי לשנת ")+b(Number(c.year)-1):
    t("Q3 filing for ","דוח לרבעון השלישי של ")+b(c.year);
  return fold("figures-"+c.cik+"-"+c.year,name,note(when+" · "+t("USD","דולר"))+
    table(name,heads,rows)+original+line(t("Evidence checks met","בדיקות נתונים שעברו"),pair(record[mode].quality,4))+
    line(t("Agreement count","מספר המדדים המסכימים"),pair(record[mode].tier,2))+
    note(t("The original earnings figure is the amount used by the baseline. A separate consolidated figure is shown only when explicitly reported. The annual substitution requires both years and a positive prior profit.",
      "הרווח המקורי הוא הסכום ששימש בשיטת הבסיס. הרווח המאוחד מוצג בנפרד רק כשדווח במפורש. בהתאמה השנתית דרושים נתונים משתי השנים ורווח חיובי בשנה הקודמת.")));
}
function peerTests(c){
  const record=groupInfo(c), mode=methodGroup(c);
  if(!record||!record[mode])return "";
  const heading=t("Peers for each selection test","חברות השוואה בכל בדיקת בחירה");
  const policy=record[mode];
  const choices=Object.entries(record.choices).map(([key,ids],i)=>{
    const peers=ids?ids.split(" ").map(k=>{
      const company=profile(c.year,k);
      return '<div>'+href(companyUrl(k,{acc:company.a}),name(company.name))+'</div>';
    }).join(""):missing();
    return {cells:[model(key),peers,direction(policy.calls[i])]};
  });
  return fold("peer-tests-"+c.cik+"-"+c.year,heading,note(t(
    "A different prediction group never changes the companies used for the actual result. Missing inputs or too few candidates leave a method unavailable. Each link opens the annual filing used for that peer.",
    "החלפת חברות לצורך החיזוי אינה משנה את החברות שעל בסיסן מחושבת התוצאה. אם חסרים נתונים או שאין די מועמדות, השיטה אינה זמינה. כל קישור מוביל לדוח השנתי של חברת ההשוואה."))+
    table(heading,[t("Test","בדיקה"),t("Chosen companies","חברות שנבחרו"),t("Direction","כיוון")],choices));
}
