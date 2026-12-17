"use strict";
const el = id => document.getElementById(id);
const data = JSON.parse(el("data").textContent);
const firstSet = data.sets[0].id;
const shadow = Object.fromEntries(data.cases.filter(r=>r.dataset==="forward").map(r=>[r.cik,r]));
const auditRows = Object.values(data.previous).sort((a,b)=>a.name.localeCompare(b.name));
const state = {
  he:new URLSearchParams(location.search).get("lang")==="he",
  resultSet:firstSet, resultFamily:"core",confFamily:"core",
  confSet:firstSet, caseQuery:"",caseFilter:"all",casePage:0,
  auditQuery:"",auditFlag:"all",auditPanel:"all",auditPage:0,
  foreignPage:0,foreignQuery:"",foreignWave:"all",foreignGrade:"all",
  openQuery:"",openPanel:"all",openFilter:"all",openPage:0
};
const t = (en,he) => state.he ? he : en;
const safe = v => String(v).replaceAll("&","&amp;").replaceAll("<","&lt;")
  .replaceAll(">","&gt;").replaceAll('"',"&quot;");
const tr = obj => safe(Array.isArray(obj)? t(...obj) : t(obj.en,obj.he));
const b = v => '<bdi>'+safe(v)+'</bdi>';
const plain = v => String(v).replace(/<[^>]+>/g,"");
const set = (id,value)=>{el(id).textContent=value};
const html = (id,value)=>{el(id).innerHTML=value};
const missing = () => '<span class="note">'+t("Unavailable","לא זמין")+'</span>';
const absent = n => n===null||n===undefined||n===""||!Number.isFinite(Number(n));
const format = (n,k=0)=>Number(n).toLocaleString("en-US",{minimumFractionDigits:k,maximumFractionDigits:k});
const num = (n,k=0)=>absent(n)?missing():b(format(n,k));
const pct = n=>absent(n)?missing():b(format(n*100,2)+"%");
const pc = n=>absent(n)?missing():b(format(n,2)+"%");
const ratio = (n,d)=>d?pct(n/d):missing();
const sign = n=>(n>0?"+":n<0?"−":"")+format(Math.abs(n),2);
const diff = x=>absent(x)?missing():b(sign(x*100));
const raw = x=>absent(x)?missing():b(sign(x));
const pair = (a,bottom)=>b(format(a)+" / "+format(bottom));
const name = v=>'<span class="name" dir="ltr">'+safe(v)+'</span>';
const href = (url,title)=>{
  if(!url || !/^https:\/\//.test(url))return "";
  return '<a target="_blank" rel="noreferrer" href="'+safe(url)+'">'+title+' ↗</a>';
};
const links = items=>'<div class="linklist">'+items.filter(Boolean).join("")+'</div>';
const model = id=>tr(data.models.find(r=>r.id===id));
const sample = id=>data.sets.find(r=>r.id===id);
const setOptions = ()=>data.sets.map(s=>[s.id,tr(s)]);
const labels = ()=>({
  v6:t("Annual v6","גרסה 6 שנתית"),third:t("Q3 alone","רבעון 3 לבדו"),nine:t("Nine months","תשעה חודשים"),
  persistence:t("Repeat prior year","חזרה על השנה הקודמת"),neutral:t("Always neutral","תמיד ניטרלי"),
  growth:t("v6 + Q3 growth","גרסה 6 וצמיחה ברבעון 3"),margin:t("v6 + Q3 margin","גרסה 6 ורווחיות ברבעון 3"),
  both:t("v6 + both Q3 signals","גרסה 6 ושני מדדי רבעון 3"),
  accel:t("Sales acceleration","האצה בצמיחת המכירות"),net:t("Margin trend","מגמת שיעור הרווח הנקי"),
  operating:t("Operating margin trend","מגמת הרווחיות התפעולית"),cash:t("Cash and earnings","תזרים ורווח"),
  debt:t("Interest coverage","כיסוי ריבית"),stability:t("Current ratio","יחס שוטף"),
  industry:t("Industry growth","צמיחת הענף"),scope:t("Comparable reports","דוחות בני השוואה"),
  abstain:t("Q3 and nine months agree","התאמה בין הרבעון לתשעה חודשים"),
  normalized:t("Group profit where available","רווח מאוחד כשזמין"),
  normalized_strict:t("Group profit for all three","רווח מאוחד בשלוש החברות"),
  capital:t("Capital intensity","עצימות הון"), combined:t("Capital intensity and group profit","עצימות הון ורווח מאוחד"),
  peer_count:t("All three peers","שלוש חברות השוואה")
});
const direction = value=>{
  const labels = {positive:t("Positive","חיובי"),negative:t("Negative","שלילי"),neutral:t("Neutral","ניטרלי"),
    up:t("Up","עלייה"),down:t("Down","ירידה"),flat:t("Flat","יציב")};
  return value&&Object.hasOwn(labels,value)?'<b class="'+value+'">'+labels[value]+'</b>':missing();
};
const line = (title,value)=>'<div class="line"><span>'+title+'</span><span>'+value+'</span></div>';
const quick = (title,value)=>'<span>'+title+' '+value+'</span>';
const stat = (value,title,route)=>route?
  '<a href="#'+route+'"><strong>'+value+'</strong><span>'+title+' →</span></a>':
  '<div><strong>'+value+'</strong><span>'+title+'</span></div>';
const heading = text=>'<h2>'+text+'</h2>';
const intro = s=>'<p class="lead">'+s+'</p>';
const note = s=>'<p class="note">'+s+'</p>';
const flag = s=>'<p class="flag">'+s+'</p>';
const insight = s=>'<p class="insight">'+s+'</p>';
const fold = (id,title,body)=>'<details class="fold" data-key="'+safe(id)+'"><summary>'+title+
  '</summary><div class="inside">'+body+'</div></details>';
function table(caption,columns,rows){
  const headers=columns.map(s=>'<th scope="col">'+s+'</th>').join("");
  const body=rows.map(({cells,cls=""})=>'<tr class="'+cls+'"><th scope="row">'+cells[0]+'</th>'+
    cells.slice(1).map((v,i)=>'<td data-label="'+safe(plain(columns[i+1]))+'">'+v+'</td>').join("")+'</tr>').join("");
  return '<div class="panel"><table aria-label="'+safe(plain(caption))+'"><thead><tr>'+headers+
    '</tr></thead><tbody>'+body+'</tbody></table></div>';
}
function bar(x){
  if(absent(x))return missing();
  return '<div class="bar"><span class="track" aria-hidden="true"><i style="width:'+(x*100)+
    '%"></i></span>'+pct(x)+'</div>';
}
function select(id,title,options,cls=""){
  const list=Array.isArray(options)?options:Object.entries(options);
  return '<label class="'+cls+'"><span>'+title+'</span><select id="'+id+'">'+list.map(([k,s])=>
    '<option value="'+safe(k)+'" '+(state[id]===k?"selected":"")+'>'+s+'</option>').join("")+'</select></label>';
}
function query(id){
  return '<label class="long"><span>'+t("Company, peer or SEC identifier","חברה, חברת השוואה או מזהה מנפיק")+
    '</span><input autocomplete="off" type="search" dir="auto" value="'+safe(state[id])+'" id="'+id+'"></label>';
}
const reset = ()=>'<button id="reset">'+t("Clear filters","ניקוי מסננים")+'</button>';
const match = (q,...parts)=>parts.flat().join(" ").toLowerCase().includes(q.trim().toLowerCase());
const ledger = ()=>'<p id="status" class="note" role="status"></p><div id="records"></div>'+
  '<div class="pager" id="pager"><button id="prev">'+t("Previous","הקודם")+
  '</button><span id="which"></span><button id="next">'+t("Next","הבא")+'</button></div>';
function page(rows,total,key,draw){
  const size=7, start=state[key]*size, end=Math.min(start+size,rows.length);
  const pages=Math.ceil(rows.length/size);
  el("pager").hidden=pages<2;
  set("status",rows.length?
    t("Showing "+(start+1)+"–"+end+" of "+rows.length+" matches, across "+total+" records.",
      "מוצגות רשומות "+(start+1)+"–"+end+" מתוך "+rows.length+" שנמצאו. מספר הרשומות הכולל הוא "+total+"."):
    t("No records match. Clear the filters or try a different search.","לא נמצאו רשומות. אפשר לנקות את המסננים או לנסות חיפוש אחר."));
  html("records",rows.length?'<div class="panel ledger">'+rows.slice(start,end).map(draw).join("")+'</div>':"");
  html("which",pair(state[key]+1,pages));
  el("prev").disabled=start===0;
  el("next").disabled=end===rows.length;
}
function bindList(key,queryId,controls,renderRows,clear){
  const update=()=>{state[key]=0;renderRows()};
  el(queryId).oninput=e=>{state[queryId]=e.target.value;update()};
  for(const id of controls)el(id).onchange=e=>{state[id]=e.target.value;update()};
  el("reset").onclick=()=>{
    state[queryId]="";state[key]=0;
    controls.forEach(id=>{state[id]="all"});
    if(clear)clear();
    render();el(queryId).focus();
  };
  for(const [id,inc] of [["prev",-1],["next",1]])el(id).onclick=()=>{
    state[key]+=inc;renderRows();el(queryId).focus();el(queryId).scrollIntoView({block:"center"});
  };
  renderRows();
}
function entry(key,title,stats,body){
  return '<details class="entry" data-key="'+safe(key)+'"><summary>'+name(title)+
    '<span class="quick">'+stats+'</span></summary><div class="inside">'+body+'</div></details>';
}
