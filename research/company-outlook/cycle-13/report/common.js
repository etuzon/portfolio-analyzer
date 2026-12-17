"use strict";
const el=id=>document.getElementById(id), D=JSON.parse(el("data").textContent);
const S={
  he:new URLSearchParams(location.search).get("lang")==="he",
  horizon:"q1",indicator:"operating",control:"season",axis:"cross",effect:"3",
  wave:"all",period:"all",panel:"all",screen:"all",breakdown:"year",
  result:"all",year:"all",signal:"all",status:"all",cohort:"all",
  basis:"all",decision:"all",selection:"all",peerSet:"pairs",branch:"all",
  fit:"all",role:"all",q:{},page:{}
};
const t=(a,b)=>S.he?b:a;
const esc=v=>String(v??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const tr=(r,prefix="")=>esc(t(r[prefix+"en"],r[prefix+"he"]));
const noteText=r=>tr(r,"note_");
const b=v=>`<bdi dir="ltr">${esc(v)}</bdi>`;
const miss=v=>v==null||v===""||!Number.isFinite(+v);
const na=()=>`<span class="dim"><span aria-hidden="true">—</span><span class="sr">${t("Unavailable","לא זמין")}</span></span>`;
const fmt=(x,k=0)=>(+x).toLocaleString("en-US",{maximumFractionDigits:k,minimumFractionDigits:k});
const num=(v,k=0)=>miss(v)?na():b(fmt(v,k));
const pc=(v,k=1)=>miss(v)?na():b(fmt(v,k)+"%");
const pct=(v,k=1)=>miss(v)?na():pc(v*100,k);
const signed=(x,k=2)=>miss(x)?na():b((+x>0?"+":"")+fmt(x,k));
const pp=x=>miss(x)?na():signed(100*x);
const intervalText=(lo,hi)=>miss(lo)||miss(hi)?na():b("["+fmt(lo*100,2)+", "+fmt(hi*100,2)+"]");
const pair=(x,y)=>b(fmt(x)+" / "+fmt(y));
const tag=(text,c="")=>`<span class="tag ${c}">${text}</span>`;
const panel=body=>`<div class="panel">${body}</div>`;
const p=(value,c="")=>value?`<p class="${c}">${value}</p>`:"";
const note=s=>p(s,"note"), lead=s=>p(s,"lead"), tip=s=>p(s,"tip");
const h2=s=>`<h2>${s}</h2>`, h3=s=>`<h3>${s}</h3>`;
const links=items=>`<div class="links">${items.filter(Boolean).join("")}</div>`;
const link=(url,title)=>url&&url.startsWith("https://")?`<a href="${esc(url)}" rel="noopener noreferrer" target="_blank">${title} <span aria-hidden="true">↗</span></a>`:"";
const fileLink=(url,title=t("Original filing","הדוח המקורי"))=>link(url,title);
const line=(k,v)=>`<div class="line"><span>${k}</span><span>${v}</span></div>`;
const split=(a,c)=>`<div class="split"><div>${a}</div><div>${c}</div></div>`;
const fold=(key,title,body)=>`<details data-item="${esc(key)}"><summary>${title}</summary><div class="inside">${body}</div></details>`;
const row=(title,...labels)=>`<span class="row"><span>${title}</span><span class="tags">${labels.filter(Boolean).join(" · ")}</span></span>`;
const stats=items=>`<div class="stats">${items.map(([v,k,id])=>{const elem=id?"a":"div";return `<${elem}${id?' href="#'+id+'"':""}><b>${v}</b><span>${k}</span></${elem}>`}).join("")}</div>`;
const table=(title,cols,rows)=>`<div class="sheet responsive"><table aria-label="${esc(title)}"><thead><tr>${cols.map(v=>`<th scope="col">${v}</th>`).join("")}</tr></thead><tbody>${rows.map(r=>`<tr><th scope="row">${r[0]}</th>${r.slice(1).map((v,i)=>`<td data-label="${esc(cols[i+1])}"><span>${v}</span></td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
const track=(v,color="")=>miss(v)?"":`<span aria-hidden="true" class="track"><i class="${color}" style="width:${v*100}%"></i></span>`;
const bar=(v,color="")=>`<span class="mark">${pct(v)}${track(v,color)}</span>`;
const options=(keys,fn)=>Object.fromEntries(keys.map(k=>[k,fn(k)]));
const unique=xs=>[...new Set(xs)];
const select=(key,title,items)=>`<label>${title}<select data-state="${key}" id="${key}">${Object.entries(items).map(([k,v])=>`<option value="${esc(k)}" ${S[key]===k?"selected":""}>${esc(v)}</option>`).join("")}</select></label>`;
const pills=(key,title,items)=>`<div class="pills" role="group" aria-label="${title}">${Object.entries(items).map(([k,v])=>`<button id="${key}-${k}" data-state="${key}" value="${k}" aria-pressed="${S[key]===k}">${v}</button>`).join("")}</div>`;
const filters=(...fields)=>`<div class="filters">${fields.join("")}</div>`;
const allLabel=()=>t("All","הכול");
const allPlus=obj=>({all:allLabel(),...obj});
const search=(id,label=t("Company, CIK or SIC","חברה, קוד חברה או ענף"))=>`<label class="search">${label}<input type="search" autocomplete="off" dir="auto" id="query-${id}" data-query="${id}" value="${esc(S.q[id])}"></label>`;
const reset=id=>`<button id="reset-${id}" data-reset="${id}">${t("Reset","איפוס")}</button>`;
const match=(id,...values)=>values.join(" ").toLowerCase().includes((S.q[id]||"").trim().toLowerCase());
const direction=x=>x?tag(({positive:t("Positive","חיובי"),negative:t("Negative","שלילי"),neutral:t("Neutral","ניטרלי")})[x],x):na();
const statuses=()=>({limited:t("Limited checks","בדיקה מוגבלת"),accounting:t("Accounting issue","סוגיה חשבונאית"),exceptional:t("Exceptional event","אירוע חריג"),insufficient:t("Insufficient data","אין די נתונים"),peers:t("Weak peer fit","התאמה חלשה")});
const testLabels=()=>({checked:t("Checked","נבדק"),review:t("Review","טעון בדיקה"),unavailable:t("Unavailable","לא זמין"),exceptional:t("Exceptional","חריג")});
const dimensions=()=>({source:t("Source","מקור"),accounting:t("Accounting","חשבונאות"),period:t("Period","תקופה"),revenue:t("Sales","מכירות"),earnings:t("Earnings","רווח"),cash:t("Cash flow","תזרים מזומנים"),stability:t("Financial stability","יציבות פיננסית"),event:t("Events","אירועים"),peers:t("Peer fit","התאמת חברות")});
const tests=r=>Object.entries(dimensions()).map(([k,v])=>line(v,tag(testLabels()[r[k]],r[k]))).join("");
const status=x=>tag(statuses()[x],x);
const firm=k=>D.companies[k]?b(D.companies[k].name):b(k);
const date=v=>v?b(v.slice(0,10).split("-").reverse().join("/")):na();
const periodName=k=>k==="guidance"?t("Sales guidance","תחזית מכירות"):k.startsWith("FY")?t("FY ","שנתי ")+k.slice(-4):t("Q","רבעון ")+k[1]+" · "+k.slice(-4);
const groupNames=keys=>keys?keys.split(" ").map(firm).join(" · "):na();
const ids=x=>(x||"").split(" ").filter(Boolean);
const listRenderers={};
function list(id,getRows,render,size=10){
  listRenderers[id]=()=>{
    const rows=getRows(),last=Math.max(0,Math.ceil(rows.length/size)-1),page=Math.min(S.page[id]||0,last);
    const start=page*size,end=Math.min(start+size,rows.length);
    const controls=`<div class="pager"><span role="status">${rows.length?b(fmt(start+1)+"–"+fmt(end))+" "+t("of","מתוך")+" "+num(rows.length):t("No matches. Reset filters or change the search.","אין התאמות. אפשר לאפס את המסננים או לשנות את החיפוש.")}</span>${last?[[-1,t("Previous","הקודם")],[1,t("Next","הבא")]].map(([d,label])=>`<button id="page-${id}-${d}" data-page="${id}" value="${page+d}" ${page+d<0||page+d>last?"disabled":""}>${label}</button>`).join(""):""}</div>`;
    return controls+rows.slice(start,end).map(render).join("");
  };
  return `<div id="list-${id}">${listRenderers[id]()}</div>`;
}


const filter=(key,value)=>S[key]==="all"||value===S[key];
const go=(section,title)=>`<a href="#${section}">${title}</a>`;
const lookup=(section,id,key,label)=>`<a data-cik="${esc(key)}" data-list="${id}" href="#${section}">${label}</a>`;
const inRegister=(k,title=t("Original forecasts","התחזיות המקוריות"))=>D.companies[k]?lookup("pending","open",k,title):"";
const q13=(k,measure="")=>supplementTargets.has(k)?`<a href="#forecasts" data-list="future" data-cik="${esc(k)}" data-measure="${esc(measure)}">${t("Indicator forecasts","תחזיות המדדים")}</a>`:"";
const ref=(v)=>b("CIK "+v);
const industry=v=>v?b("SIC "+v):na();
const expandRows=([keys,records])=>records.map(row=>Object.fromEntries(keys.map((key,i)=>[key,row[i]])));
const dashes=()=>note(t("A dash means the value is missing or inapplicable. A reported zero is shown as 0.","קו מציין נתון חסר או לא ישים. ערך אפס שדווח מוצג בספרה 0."));
