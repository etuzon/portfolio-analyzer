"""Build the offline Cycle 23 timing supplement from the adjacent exposed evidence."""
import csv
import json
from pathlib import Path
import re
from statistics import mean, median

HERE = Path(__file__).resolve().parent


def records(file):
    with (HERE / file).open(encoding="utf-8", newline="") as src:
        return list(csv.DictReader(src))


def evidence():
    rows, panels, serious, returns = map(records, ("timing.csv", "panels.csv", "serious.csv", "returns.csv"))
    assert len(rows) == len({(r["id"], r["year"]) for r in rows}) == 665
    assert [r for r in rows if r["severe"] == "1"] == serious and len(serious) == 53
    assert sum(r["pressure"] == "1" for r in serious) == 51
    assert sum(r["timing"] == "missing" for r in rows) == 170
    assert all(not r[k] or r[k].startswith("https://www.sec.gov/Archives/") for r in rows
               for k in ("q3_url", "old_q3_url", "annual_url", "base_url", "outcome"))
    focus = [r for r in rows if r["pressure"] == "1" and r["timing"] == "fell"]
    assert (len(focus), sum(r["actual"] == "1" for r in focus), sum(r["severe"] == "1" for r in focus),
            median(int(r["first_annual_lag_days"]) for r in focus)) == (163, 73, 19, 77)
    assert len(returns) == 16 and len(panels) == 216
    for item in returns:
        group = [r for r in focus if item["cohort"] in ("all", r["cell"])
                 or (item["cohort"] == "serious" and r["severe"] == "1")]
        suffix = "_50" if item["bp_per_side"] == "50" else ""
        excess = [float(r["hold"+suffix]) - (float(r["spy"+suffix]) if item["comparator"] == "spy" else 0)
                  for r in group if r["coverage"] == "original"]
        assert (len(group), len(excess)) == (int(item["eligible"]), int(item["priced"]))
        assert abs(mean(excess) - float(item["mean_excess_pp"])) < 1e-8
    notes = (HERE / "diodes.md").read_text(encoding="utf-8")
    assert "15/12/2026" in (HERE / "scope.md").read_text(encoding="utf-8")
    links = dict(re.findall(r"\[(\d\d/\d\d/\d{4}) release\]\((https://www\.sec\.gov/[^)]+)\)", notes))
    assert {"09/11/2020", "08/11/2023"} <= links.keys()
    # This replay labels a comparison-year shift. Keep its denominator and target
    # separate from the original following-year decision rows.
    tags = [r for r in records("annotation-summary.csv") if r["panel"] == "all"]
    assert [r["method"] for r in tags] == ["Q4 Replacement Boundary* v1", "Nine-month margin",
                                        "Repeat prior Q4 (never tag)", "Always tag"]
    matched = sum(r["pressure"] == "1" and r["timing"] != "missing" for r in rows)
    for r in tags:
        tp, fp, fn, tn = (int(r[k]) for k in ("tp", "fp", "fn", "tn"))
        assert int(r["n"]) == matched == tp + fp + fn + tn == 404
        assert tp + fn == len(focus) and tp + fp == int(r["tagged"])
        assert round((tp + tn) * 100 / matched, 6) == float(r["accuracy"])
    assert [tags[0][k] for k in ("tagged", "original_detections_in_tags",
                                "original_serious_in_tags")] == ["62", "22", "3"]
    keys = "panel pressure shift event n severe".split()
    return {"rows": rows, "panels": [{k: p[k] for k in keys} for p in panels],
            "returns": returns, "links": links, "tags": tags}


PAGE = r"""<!doctype html>
<html lang="en" dir="ltr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>Company Outlook · 23</title>
<style>
:root{--ink:#102f40;--sea:#04685d;--muted:#46606c;--line:#cbd7d5;--pale:#e3f5ef;--warm:#8c3708;
 font:16px/1.52 system-ui,sans-serif;color:var(--ink);background:#f8f8f3;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
:root[lang=he]{font:17px/1.52 Arial,sans-serif}
*{box-sizing:border-box}body,p,h1,h2,h3,figure{margin:0}
.wrap{width:min(94%,1120px);margin:auto}
header{background:var(--ink);border-top:4px solid #67d3b5;color:#fff}
header .wrap{padding:13px 0}header small{color:#b4f4e4}
.line,.tools{display:flex;flex-wrap:wrap;align-items:center;gap:12px}.line{justify-content:space-between}
a,button{color:var(--sea);font-weight:650;text-underline-offset:.22em}
button,select,input{font:inherit;font-size:.93rem;min-height:40px;max-width:100%;padding:7px 12px;
 color:var(--ink);background:#fff;border:1px solid #7d9d9d;border-radius:7px}
button,select{cursor:pointer}button{font-weight:650;color:var(--sea)}
button:hover:enabled{background:var(--pale)}button:disabled{cursor:default;opacity:.65}
button.link{background:none;border:0;text-align:start;padding:3px 0;text-decoration:underline;text-underline-offset:.22em}
#lang{background:transparent;border-color:#7ca3aa;color:white;min-width:85px}#lang:hover{background:#214558}
:focus-visible{outline:3px solid #ad4300;outline-offset:2px}#lang:focus-visible{outline-color:#ffdb8e}
main{padding-block:28px 40px}h1{font:600 clamp(2rem,4vw,3.15rem)/1.08 Georgia,serif;letter-spacing:-.035em;text-wrap:balance}
[lang=he] h1{font-family:Arial,sans-serif;letter-spacing:0}h2{font-size:1.25rem;line-height:1.24}h3{font-size:1.04rem}
p{max-width:90ch;margin-top:8px}small,.note,label{font-size:.89rem;color:var(--muted)}
.lead{font-size:1.08rem;max-width:96ch}.summary{display:grid;grid-template-columns:repeat(3,1fr);
 background:var(--ink);color:white;border-radius:12px;margin-top:20px;padding:20px;gap:18px}
.summary strong{font-size:1.75rem;line-height:1.22;display:block;color:#9ff1d9}
.summary div+div{border-inline-start:1px solid #4a6974;padding-inline-start:22px}
section{background:white;border:1px solid var(--line);border-radius:12px;padding:clamp(14px,2vw,22px);margin-top:16px}
.scroller{overflow-x:auto;margin-top:15px}table{border-collapse:collapse;width:100%;min-width:740px;font-size:.91rem;overflow-wrap:normal}
th,td{padding:9px 10px;text-align:end;border-bottom:1px solid #dce6e4}
th:first-child,td:first-child{text-align:start}thead{background:#eef3f3}
th{font-size:.88rem;color:#365564}th[scope=row]{color:var(--ink)}.num{white-space:nowrap}
.focus{background:var(--pale)}.total{font-weight:700}.warn{color:var(--warm);font-weight:650}
#timingTest th{min-width:78px}#timingTest th:first-child{min-width:172px}
#timingTest tr:first-child{background:#fff3e6}
.controls{margin-top:15px;align-items:end}.tools label{display:flex;flex-direction:column;gap:4px;font-weight:600}
.tools .check{flex-direction:row;align-items:center}input[type=checkbox]{width:18px;min-height:18px;accent-color:var(--sea)}
.controls label:first-child{flex:1 1 190px}.line>label{display:flex;align-items:center;gap:8px;flex-wrap:wrap}label select{min-height:40px}bdi{white-space:nowrap}
.band{position:relative;width:150px;height:20px;display:inline-block;vertical-align:middle;direction:ltr;
 background:linear-gradient(90deg,transparent 49.55%,#55737a 49.55% 50.45%,transparent 50.45%)}
.band span{position:absolute;top:8px;height:4px;background:var(--sea);border-radius:3px}
.band i{position:absolute;top:4px;width:12px;height:12px;transform:translateX(-50%);background:var(--ink);border-radius:50%}
.cases{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-top:12px}
article{border-inline-start:4px solid #68bea6;padding-inline-start:14px}article+article{border-color:#d39563}
article p{font-size:.93rem}.pager{margin-top:14px}.name{min-width:162px;max-width:246px}
#ledger td{font-size:.88rem}#ledger td:first-child{line-height:1.25;overflow-wrap:anywhere}
.tag{display:block;color:var(--warm);font-size:.83rem;font-weight:700}
footer{padding:19px 0}.files a{display:inline-block;padding:6px 0}.files{margin-top:6px}
dialog{color:var(--ink);background:white;border:0;box-shadow:0 25px 80px #062d4244;border-radius:14px;
 width:min(95%,720px);padding:20px;max-height:92dvh}dialog::backdrop{background:#062131ba}
dialog h3{margin-top:16px}dialog p{font-size:.93rem}dialog .line{position:sticky;top:-20px;background:white;padding-block:8px}
dialog h2{max-width:75%}dialog .line button{margin-inline-start:auto}
@media(max-width:720px){
 .summary,.cases{grid-template-columns:1fr;gap:12px}.summary div+div{padding:0;border:0}
 .summary div{display:grid;grid-template-columns:95px 1fr;align-items:center;gap:7px}.summary strong{font-size:1.36rem}
 .summary{padding:15px}.tools label{max-width:100%}td,th{padding:8px 7px}
 header small{display:block}table{min-width:680px}.name{min-width:125px}header strong{font-size:1rem}.line,.tools{gap:8px}
 .collapse{display:none}.controls label{flex:1 1 110px}.pager button{padding-inline:10px}
 dialog h2{max-width:65%;font-size:1.03rem}
}
</style></head>
<body>
<header><div class="wrap line"><div><strong id="brand"></strong> <small>· 15/12/2026</small></div>
<button id="lang" lang="he">עברית</button></div></header>
<main class="wrap" id="main"><noscript>Enable JavaScript for the offline tables. <span lang="he">יש להפעיל JavaScript להצגת הטבלאות.</span></noscript></main>
<dialog id="detail" aria-labelledby="company"></dialog>
<script id="data" type="application/json">__EVIDENCE__</script>
<script>
"use strict";
const $ = id => document.getElementById(id);
const {rows,panels,returns,links,tags} = JSON.parse($("data").textContent);
let he=false, page=0, panel="all", bp="10", ref="spy";
const f={search:"",year:"",grade:"",bridge:"",serious:false}, size=12;
const T=(en,il)=>he?il:en;
const esc=v=>String(v).replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;");
const b=v=>`<bdi dir="ltr">${esc(v)}</bdi>`;
const fmt=(v,n=2,sign=true,unit="")=>v===""?"—":b((sign&&+v>0?"+":"")+(+v).toFixed(n).replace("-","−")+unit);
const pct=(v,n=2,sign=true)=>fmt(v,n,sign,"%");
const date=d=>d?b(d.split("-").reverse().join("/")):"—";
const link=(url,txt)=>url?`<a href="${esc(url)}" target="_blank" rel="noopener noreferrer">${txt}</a>`:"";
const opt=(id,title,items,val)=>`<label>${title}<select id="${id}">${Object.entries(items).map(([k,v])=>`<option value="${k}" ${k===val?"selected":""}>${v}</option>`).join("")}</select></label>`;
const shifts=()=>({fell:T("Fell > 0.5 pp","ירידה מעל 0.5 נק׳"),other:T("Other comparable","שאר ההשוואות"),missing:T("Unavailable","לא זמין")});
const grades=()=>({TP:T("Correct warning","התרעה נכונה"),FP:T("False alarm","התרעת שווא"),FN:T("Missed decline","הרעה שהוחמצה"),TN:T("Correct silence","ללא התרעה ובצדק")});
const serious=()=>T("Serious","חמורה");
const years={"2020":"2020","2021":"2021","2022":"2022","2023":"2023","2024":"2024"};
function table(id,title,heads){
 return `<div class="scroller" tabindex="0" role="region" aria-label="${title}"><table aria-label="${title}"><thead><tr>${heads.map(v=>`<th scope="col">${v}</th>`).join("")}</tr></thead><tbody id="${id}"></tbody></table></div>`;
}
function draw(){
 document.documentElement.dir=he?"rtl":"ltr"; document.documentElement.lang=he?"he":"en";
 $("lang").textContent=T("עברית","English"); $("lang").lang=T("he","en");
 document.title=$("brand").textContent=T("Company Outlook · Cycle 23","תחזית לחברה · מחזור 23");
 const ledger=T("Company decisions","החלטות לפי חברה");
 const price=T("Holding versus the alternative","החזקת המניה מול החלופה");
 const history=T("What followed the warning?","מה קרה אחרי ההתרעה?");
 $("main").innerHTML=`
 <h1>${T("Did the damage end in the first year?","האם הפגיעה הסתיימה בשנה הראשונה?")}</h1>
 <p class="lead">${T("Keep the warning open. For 163 warnings, the annual operating margin later came in more than half a percentage point below the September trailing margin. In 73 of them, it fell by more than half a point again the next year.","יש להמשיך לבדוק את ההתרעה. לאחר 163 התרעות שיעור הרווח התפעולי השנתי היה נמוך ביותר מחצי נקודת אחוז מהשיעור ב־12 החודשים עד ספטמבר. ב־73 מהם נרשמה בשנה הבאה ירידה נוספת של יותר מחצי נקודה.")}</p>
 <div class="summary">
 <div><strong>${b("73 / 163")}</strong>${T("44.8% deteriorated again. The other 90 were false alarms.","44.8% הידרדרו שוב. 90 ההתרעות האחרות היו התרעות שווא.")}</div>
 <div><strong>19</strong>${T("of the 73 crossed from operating profit to loss.","מתוך 73 עברו מרווח תפעולי להפסד.")}</div>
 <div><strong>77 ${T("days","ימים")}</strong>${T("Median wait from the decision to the first annual filing in those 163 cases.","זמן ההמתנה החציוני מההחלטה ועד לפרסום הדוח השנתי ב־163 המקרים.")}</div>
 </div>
 <p class="note">${T("US decisions · 2020–2024. Both annual results became public after 12 December. The outcomes were already known. This is a retrospective test only.","בדיקה היסטורית בארה״ב · <bdi dir=ltr>2020–2024</bdi>. שני הדוחות השנתיים פורסמו לאחר ההחלטה ב־12 בדצמבר. התוצאות כבר היו ידועות ולכן זו בדיקה בדיעבד בלבד.")}</p>
 <section><div class="line"><h2>${history}</h2>
 ${opt("panel",T("Table sample","מדגם בטבלה"),{all:T("All decisions","כל ההחלטות"),first_issuer:T("First per issuer","ראשונה לכל חברה"),first_usable_issuer:T("First comparable per issuer","השוואה ראשונה לכל חברה"),first_group:T("First per linked group","ראשונה לכל קבוצה קשורה"),...years},panel)}</div>
 <p>${T("In the full sample, Cycle 21 Pressure Reminder flagged 547 of 665 decisions. It caught 51 of 53 serious declines. Overall, 286 decisions were correct (43.01%).","במדגם המלא תזכורת הלחץ ממחזור 21 התריעה ב־547 מתוך 665 החלטות וזיהתה 51 מ־53 הרעות חמורות. בסך הכול התקבלו 286 החלטות נכונות (43.01%).")}</p>
 ${table("matrix",history,[T("Year vs September","שנתי מול ספטמבר"),T("Warnings","התרעות"),T("Correct","נכונות"),T("False","שווא"),T("Serious caught","חמורות שזוהו"),T("Missed","הוחמצו"),T("Serious missed","חמורות שהוחמצו"),T("Correct silence","שקט מוצדק"),T("Total","סה״כ")])}
 <p class="note">${T("Serious cases are included in correct warnings or misses. Unavailable means the September comparison cannot be reconstructed. The original outcome still counts. First observations use year, then SEC issuer ID.","המקרים החמורים כלולים בזיהויים ובהחמצות. כשאי אפשר לשחזר את ההשוואה לספטמבר, התוצאה המקורית עדיין נספרת. בחירת תצפית ראשונה נעשית לפי שנה ואז לפי מזהה החברה ברשות ניירות הערך.")}</p>
 </section>
 <section id="timingQuestion">
 <h2>${T("Separate test · Could we anticipate the first drop?","בדיקה נפרדת · האם אפשר היה לזהות את הירידה הראשונה מראש?")}</h2>
 <p>${T("Only 404 of 547 graded warnings could be reconciled later. Here a tag predicts that the decision year will close more than 0.5 points below September’s trailing operating margin. The new proposal (*) assumes fourth-quarter sales equal third-quarter sales at last year’s fourth-quarter margin.","רק 404 מתוך 547 התרעות עם תוצאה אפשרו השוואה בדיעבד. הסימון צופה ששיעור הרווח התפעולי בשנת ההחלטה יהיה נמוך ביותר מחצי נקודת אחוז מהשיעור ב־12 החודשים עד ספטמבר. ההצעה החדשה (*) מניחה מכירות כמו ברבעון השלישי בשיעור הרווח של הרבעון הרביעי אשתקד.")}</p>
 ${table("timingTest",T("Decision-year drop · 404 matched warnings","ירידה בשנת ההחלטה · 404 התרעות בנות השוואה"),[T("Timing method","שיטת הסימון"),T("Accuracy","דיוק כולל"),T("Tagged","סומנו"),T("Correct tags","סימונים נכונים"),T("False tags","סימוני שווא"),T("Missed","הוחמצו"),T("Correct silence","ללא סימון בצדק"),T("Recall","שיעור הזיהוי"),T("Precision","דיוק הסימונים")])}
 <p id="timingResult"></p>
 <p class="note">${T("Model A still grades the following year against the decision year. Of the 62 proposed tags, 22 were correct Model A warnings, including 3 serious declines. All original warnings and grades stand.","מודל א עדיין בוחן את השנה שאחרי שנת ההחלטה ביחס לשנת ההחלטה. מתוך 62 המקרים שסומנו בהצעה, 22 היו התרעות נכונות של מודל א ובהן 3 הרעות חמורות. כל ההתרעות והתוצאות המקוריות נשמרו.")}</p>
 <div class="tools files note">${link("annotation-plan.md",T("Replay plan","תוכנית הבדיקה"))}${link("annotation-summary.csv",T("Results by year and first issuer observation","תוצאות לפי שנה ותצפית ראשונה לכל חברה"))}${link("annotation.csv",T("Underlying records","רשומות המקור"))}</div>
 </section>
 <section><div class="line"><h2>${price}</h2><div class="tools">
 ${opt("ref",T("Alternative","חלופה"),{spy:"SPY",cash:T("Cash at 0%","מזומן ב־0%")},ref)}
 ${opt("bp",T("Cost per side","עלות לכל צד"),{"10":"0.10%","50":"0.50%"},bp)}</div></div>
 <p>${T("Only the 163 warnings followed by the initial drop. Each row compares holding the share with the same dates in the alternative. A win means holding did better.","רק 163 ההתרעות שאחריהן נרשמה הירידה הראשונה. כל שורה משווה החזקה במניה לחלופה באותם תאריכים. הפרש חיובי מעיד על יתרון להחזקה.")}</p>
 ${table("investment",price,[T("Warnings","התרעות"),T("Priced / total","מחיר זמין מתוך הסך"),T("Wins","יתרון למניה"),T("Mean","ממוצע"),T("Median","חציון"),T("Mean and interval","ממוצע וטווח"),T("95% range (pp)","טווח 95% בנקודות")])}
 <p id="money" aria-live="polite"></p>
 <p class="note">${T("Net differences in percentage points. The dot shows the mean and the center line marks zero. Intervals use the middle 95% of valid draws from 5,000 resamples of linked groups and decision years. Only five years and 25 missing windows limit inference. The serious row is a subset of correct warnings. These groups were unknowable at entry.","הפרשים נטו בנקודות אחוז. הנקודה מייצגת את הממוצע וקו האמצע מסמן אפס. הטווחים כוללים את 95% התוצאות המרכזיות התקינות מתוך 5,000 דגימות מחדש של קבוצות קשורות ושנות החלטה. חמש שנים בלבד ו־25 תקופות חסרות מגבילות את המסקנות. השורה החמורה כלולה בהתרעות הנכונות. בעת הכניסה להשקעה טרם היה ידוע לאיזו קבוצה תשתייך כל מניה.")}</p></section>
 <section><h2>${T("Diodes · two warnings, different economics","דיודס · שתי התרעות בנסיבות כלכליות שונות")}</h2>
 <div class="cases">${[2020,2023].map(example).join("")}</div>
 <p class="note">${T("Selected after seeing outcomes. Check both what leaves the comparison and whether weak orders and factory utilization persist.","המקרים נבחרו לאחר חשיפת התוצאות. יש לבדוק גם אילו סעיפים יוצאים מבסיס ההשוואה וגם אם החולשה בהזמנות ובניצולת המפעל נמשכת.")} ${link("diodes.md",T("Calculations and original filings","חישובים ודוחות מקוריים"))}</p></section>
 <section><div class="line"><h2>${ledger}</h2><button id="miss">${T("Show both serious misses","הצגת שתי ההחמצות החמורות")}</button></div>
 <div class="tools controls">
 <label>${T("Company, ticker or CIK","חברה, סימול או מזהה")}<input id="search" type="search" value="${esc(f.search)}"></label>
 ${opt("year",T("Decision year","שנת ההחלטה"),{"":T("All years","כל השנים"),...years},f.year)}
 ${opt("grade",T("Result","תוצאה"),{"":T("All decisions","כל ההחלטות"),alert:T("All warnings","כל ההתרעות"),...grades()},f.grade)}
 ${opt("bridge",T("Year vs September","שנתי מול ספטמבר"),{"":T("All","הכול"),...shifts()},f.bridge)}
 <label class="check"><input type="checkbox" id="serious" ${f.serious?"checked":""}>${T("Serious only","חמורות בלבד")}</label>
 <button id="reset">${T("Reset","איפוס")}</button></div>
 <p class="note">${T("Select a company for filings, execution dates and the margin calculation. Changes are in percentage points. Share and SPY returns use the selected cost per side. There are 555 original windows, 4 restored separately and 106 missing. A dash means unavailable.","בחירת חברה תציג דוחות, מועדי ביצוע וחישובי רווחיות. השינויים בנקודות אחוז. תשואות המניה וקרן הסל לפי העלות שנבחרה לכל צד. יש 555 תקופות מקוריות, 4 ששוחזרו בנפרד ו־106 חסרות. קו מציין נתון חסר.")}</p>
 ${table("ledger",ledger,[T("Company","חברה"),T("Year","שנה"),T("Result","תוצאה"),T("Year vs September","שנתי מול ספטמבר"),T("Following year Δ","שינוי בשנה הבאה"),T("Share","מניה"),"SPY"])}
 <div class="line pager"><span role="status" id="matches"></span><div class="tools"><button id="prev">${T("Previous","הקודם")}</button><button id="next">${T("Next","הבא")}</button></div></div>
 </section>
 <footer class="note">${T("Sources and reproduction","מקורות ושחזור")}<div class="files tools" dir="ltr">${["scope.md","timing.csv","panels.csv","serious.csv","returns.csv","timing.py","returns.py","make_timing.py"].map(x=>link(x,x)).join("")}</div></footer>`;
 $("panel").onchange=e=>{panel=e.target.value; matrix()};
 $("ref").onchange=e=>{ref=e.target.value; money()};
 $("bp").onchange=e=>{bp=e.target.value; money(); ledgerRows()};
 for(const key of Object.keys(f)) $(key).oninput=e=>{f[key]=key==="serious"?e.target.checked:e.target.value;page=0;ledgerRows()};
 $("prev").onclick=()=>{page--; ledgerRows()}; $("next").onclick=()=>{page++;ledgerRows()};
 $("reset").onclick=()=>quick(false); $("miss").onclick=()=>quick(true);
 matrix(); timingTest(); money(); ledgerRows()
}
function timingTest(){
 const il=["סף החלפת הרבעון הרביעי* · גרסה 1","שיעור הרווח בתשעה חודשים","חזרה על הרבעון הרביעי הקודם (ללא סימון)","סימון כל המקרים"];
 $("timingTest").innerHTML=tags.map((r,i)=>`<tr><th scope="row">${T(esc(r.method),il[i])}</th>
   <td><strong>${pct(r.accuracy,2,false)}</strong></td>
   ${[r.tagged,r.tp,r.fp,r.fn,r.tn].map(v=>`<td>${b(v)}</td>`).join("")}
   <td>${pct(r.recall,2,false)}</td><td>${pct(r.precision,2,false)}</td></tr>`).join("");
 const [boundary,nine]=tags, ratio=r=>pct(r.accuracy,2,false);
 $("timingResult").innerHTML=T(
   `The proposed test scored ${ratio(boundary)} against ${ratio(nine)} for the simpler nine-month margin. In disagreements, the simpler method was right ${nine.better_than_boundary} times and the proposal ${nine.worse_than_boundary} times.`,
   `הדיוק של השיטה המוצעת היה ${ratio(boundary)} לעומת ${ratio(nine)} בבדיקה הפשוטה של שיעור הרווח בתשעה חודשים. כשהשיטות נחלקו, הבדיקה הפשוטה צדקה ב־${nine.better_than_boundary} מקרים והשיטה המוצעת ב־${nine.worse_than_boundary}.`);
}
function matrix(){
 $("matrix").innerHTML=Object.entries({...shifts(),all:T("All","הכול")}).map(([key,name])=>{
   const part=(pressure,event)=>panels.find(r=>r.panel===panel&&r.shift===key&&r.pressure===pressure&&r.event===event);
   const tp=part("1","1"),fp=part("1","0"),fn=part("0","1"),tn=part("0","0");
   const n=+tp.n + +fp.n;
   return `<tr class="${key==="fell"?"focus":key==="all"?"total":""}"><th scope="row">${name}</th>${[n,tp.n,fp.n,tp.severe,fn.n,fn.severe,tn.n,n+Number(fn.n)+Number(tn.n)].map(v=>`<td>${v}</td>`).join("")}</tr>`;
 }).join("");
}
function money(){
 const data=returns.filter(r=>r.bp_per_side===bp&&r.comparator===ref);
 const overall=data.find(r=>r.cohort==="all");
 const labels={all:T("All","כולן"),...grades(),serious:serious()};
 $("investment").innerHTML=data.map(r=>{
   const pos=x=>(Number(x)+70)*100/140;
   const chart=`<span class="band" aria-hidden="true"><span style="left:${pos(r.low)}%;width:${pos(r.high)-pos(r.low)}%"></span><i style="left:${pos(r.mean_excess_pp)}%"></i></span>`;
   return `<tr class="${r===overall?"focus":""}"><th scope="row">${labels[r.cohort]}</th><td>${b(r.priced+" / "+r.eligible)}</td><td>${r.positive_count}</td><td>${fmt(r.mean_excess_pp)}</td><td>${fmt(r.median_excess_pp)}</td><td>${chart}</td><td>${b((+r.low).toFixed(2)+" … "+(+r.high).toFixed(2))}</td></tr>`;
 }).join("");
 const gain=b("$"+(+overall.missed_gains_per_one_dollar_per_row).toFixed(2)),loss=b("$"+(+overall.avoided_losses_per_one_dollar_per_row).toFixed(2));
 const falseCases=returns.filter(r=>r.bp_per_side===bp&&r.cohort==="FP");
 const vsCash=pct(falseCases.find(r=>r.comparator==="cash").mean_excess_pp), vsSpy=fmt(falseCases.find(r=>r.comparator==="spy").mean_excess_pp);
 $("money").innerHTML=T(`The 76 priced false alarms averaged ${vsCash} but trailed SPY (${vsSpy} points). The intervals against cash and SPY both include zero. `,`ב־76 התרעות השווא עם מחיר זמין התשואה הממוצעת הייתה ${vsCash}, וביחס לקרן SPY ההפרש היה ${vsSpy} נקודות. שני הטווחים כוללים אפס. `)+T(`With $1 per priced decision, choosing the alternative would have missed ${gain} of relative upside and avoided ${loss} of relative losses across 138 decisions. These sums ignore compounding.`,`בהשקעה של דולר לכל החלטה עם מחיר זמין, בחירה בחלופה הייתה מוותרת על רווח יחסי של ${gain} ומונעת הפסד יחסי של ${loss} בסך 138 ההחלטות. הסכומים ללא ריבית דריבית.`);
}
function example(year){
 const i=rows.findIndex(r=>r.id==="0000029002"&&+r.year===year),r=rows[i];
 const when=year===2020?"09/11/2020":"08/11/2023";
 const note=year===2020?
 T("A $24.3m gain on a land sale was about to leave the comparison. Distributors reported 19% sequential growth in sales to end customers.","רווח של 24.3 מיליון דולר ממכירת קרקע עמד לצאת מבסיס ההשוואה. מכירות המפיצים ללקוחות הקצה עלו ב־19% לעומת הרבעון הקודם."):
 T("Customers were reducing inventory. Lower factory utilization weighed on profit. Third-quarter gross margin slipped from 41.8% to 38.5%.","הלקוחות צמצמו מלאי. ניצולת נמוכה במפעלים העיקה על הרווח. שיעור הרווח הגולמי ברבעון השלישי ירד מ־41.8% ל־38.5%.");
 return `<article><h3><button class="link" data-id="${i}">${year} · ${grades()[r.cell]}</button></h3>
 <p>${link(links[when],b(when))} · ${note}</p><p>${T("Later annual margin","שיעור הרווח התפעולי השנתי שהתפרסם בהמשך")} · ${b(year)} ${pct(r.comparison,2,false)} · ${b(year+1)} ${pct(r.target,2,false)}</p></article>`;
}
function quick(miss){
 Object.assign(f,{year:"",search:"",grade:miss?"FN":"",serious:miss,bridge:""});
 for(const key of Object.keys(f)) $(key)[key==="serious"?"checked":"value"]=f[key];
 page=0; ledgerRows();
}
const suffix=()=>bp==="50"?"_50":"";
function ledgerRows(){
 const matches=rows.map((r,i)=>i).filter(i=>{
   const r=rows[i];
   return (!f.year||r.year===f.year)&&(!f.serious||r.severe==="1")&&(!f.bridge||f.bridge===r.timing)
     &&(!f.grade||f.grade===r.cell||f.grade==="alert"&&r.pressure==="1")
     &&[r.name,r.ticker,r.id].some(v=>v.toLowerCase().includes(f.search.trim().toLowerCase()));
 });
 const start=page*size,end=Math.min(start+size,matches.length);
 $("ledger").innerHTML=matches.slice(start,end).map(i=>{
   const r=rows[i];
   return `<tr><td class="name"><button class="link" data-id="${i}" dir="auto">${esc(r.name)}</button></td><td>${r.year}</td>
    <td>${grades()[r.cell]}${r.severe==="1"?`<span class="tag">${serious()}</span>`:""}</td>
    <td>${fmt(r.shift_pp)}${r.timing==="missing"?`<small> ${shifts().missing}</small>`:""}</td>
    <td>${fmt(r.graded_pp)}</td><td>${pct(r["hold"+suffix()])}${r.coverage==="added"?`<span class="tag">${T("Restored","שוחזר")}</span>`:""}</td>
    <td>${pct(r["spy"+suffix()])}</td></tr>`;
 }).join("");
 $("matches").innerHTML=matches.length?b(`${start+1}–${end} / ${matches.length}`)+" "+T("decisions","החלטות"):T("No matches. Try Reset.","אין התאמות. אפשר לאפס את הסינון.");
 $("prev").disabled=!page; $("next").disabled=end>=matches.length;
}
function openCase(r){
 const y=Number(r.year), tag=v=>v==="1"?T("Warning","התרעה"):T("No warning","ללא התרעה");
 const reasons={
 "different sales concepts":T("Different sales definitions","הגדרות מכירות שונות"),
 "September recast":T("September figures restated","נתוני ספטמבר הוצגו מחדש"),
 "comparison recast":T("Comparison year restated","שנת ההשוואה הוצגה מחדש"),
 "prior annual recast":T("Prior year restated","השנה הקודמת הוצגה מחדש"),
 "missing value":T("Missing amount","סכום חסר"), "missing report":T("Missing filing","דוח חסר")};
 const coverage={original:T("Original window","תקופה מקורית"),added:T("Restored separately","שוחזר בנפרד"),missing:T("Share return unavailable","תשואת המניה חסרה")};
 const yes=r.timing!=="missing",source=(key,name)=>link(r[key],name);
 $("detail").innerHTML=`<div class="line"><h2 id="company" dir="auto">${esc(r.name)} · ${y}</h2><button id="close" autofocus>${T("Close","סגירה")}</button></div>
 <p class="note">${b([r.ticker,"CIK "+r.id].filter(Boolean).join(" · "))} · ${grades()[r.cell]} ${r.severe==="1"?" · "+serious():""}</p>
 <h3>${date(r.decision)} · ${T("Known at the decision","מידע שהיה ידוע בהחלטה")}</h3>
 <p>${T("Cycle 19 Combined","משולב 19")} · ${tag(r.base)}<br>${T("Cycle 21 Pressure Reminder","תזכורת הלחץ 21")} · ${tag(r.pressure)}</p>
 <p>${T("September trailing operating margin","שיעור הרווח התפעולי ב־12 החודשים עד ספטמבר")} · ${pct(r.trailing,3,false)}</p>
 <div class="tools files">${source("annual_url",T("Annual","שנתי")+" "+(y-1))}${source("old_q3_url",T("Q3","דוח ספטמבר")+" "+(y-1))}${source("q3_url",T("Q3","דוח ספטמבר")+" "+y)}</div>
 <h3>${T("Annual figures published later","נתונים שנתיים שפורסמו בהמשך")}</h3>
 <p>${b(y)} · ${pct(r.comparison,3,false)} · ${source("base_url",date(r.base_date))||"—"}
 ${yes?" · "+r.first_annual_lag_days+" "+T("days later","ימים לאחר ההחלטה"):""}<br>
 ${b(y+1)} · ${pct(r.target,3,false)} · ${source("outcome",date(r.published))}</p>
 ${yes?`<p>${T("Q4 margins","שיעורי הרווח ברבעון הרביעי")} · ${b(y-1)} ${pct(r.q4_old,3,false)} · ${b(y)} ${pct(r.q4_new,3,false)}</p>
 <p>${T("September to year-end in points","מספטמבר עד סוף השנה בנקודות")} · ${T("sales scale","היקף המכירות")} ${fmt(r.scale_pp,3)} · ${T("Q4 margin","רווחיות ברבעון הרביעי")} ${fmt(r.margin_pp,3)} · <strong>${T("total","סך השינוי")} ${fmt(r.shift_pp,3)}</strong></p>
 <p class="note">${T("Replace last Q4 sales at the old Q4 margin first, then use the new margin. Full-year adjustments can enter Q4. The components cannot identify prices, volumes or causes. Figures round independently.","תחילה מחליפים את מכירות הרבעון הרביעי בשיעור הרווח הישן, ואז מעדכנים את שיעור הרווח. הרבעון עשוי לכלול התאמות שנתיות. הרכיבים אינם מבודדים מחיר, כמות או סיבה. הנתונים מעוגלים בנפרד.")}</p>`:
 `<p class="warn">${reasons[r.unavailable]}. ${T("The numerical bridge is unavailable. The original result remains in the sample.","אי אפשר לשחזר את השינויים המספריים. התוצאה המקורית כלולה במדגם.")}</p>`}
 <p><strong>${T("Graded change","השינוי שלפיו נקבעה התוצאה")} · ${fmt(r.graded_pp,3)} ${T("pp","נק׳ אחוז")}</strong></p>
 <p class="note">${T("Only a drop greater than half a point from one annual margin to the next counts. A serious event also crosses from operating profit to loss.","רק ירידה של יותר מחצי נקודת אחוז בשיעור הרווח התפעולי משנה לשנה נספרת. הרעה חמורה כוללת גם מעבר מרווח תפעולי להפסד.")}</p>
 <h3>${T("Investment window","תקופת ההשקעה")}</h3>
 <p>${date(r.entry)} – ${date(r.exit)} · ${coverage[r.coverage]}</p>
 <p>${T("Share","מניה")} ${pct(r["hold"+suffix()])} · SPY ${pct(r["spy"+suffix()])} · ${bp} ${T("basis points per side, net USD returns","נקודות בסיס לכל צד, תשואות נטו בדולרים")}</p>`;
 $("close").onclick=()=>$("detail").close();
 $("detail").showModal(); $("detail").scrollTop=0;
}
$("main").onclick=e=>{const item=e.target.closest("[data-id]"); if(item)openCase(rows[item.dataset.id])};
$("lang").onclick=()=>{he=!he;draw()};
draw();
</script></body></html>
"""


if __name__ == "__main__":
    raw = json.dumps(evidence(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    (HERE / "timing.html").write_text(PAGE.replace("__EVIDENCE__", raw), encoding="utf-8")
