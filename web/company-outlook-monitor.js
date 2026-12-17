// Read-only monitor. No research ledger or individual protected release is loaded.
(() => {
  "use strict";
  const panel = $("outlookMonitor");
  const original = $("outlookForecastView");
  const pageSize = 16;
  let generation = 0, snapshot, failure, origin, view, loading;
  const initial = () => ({ section: "overview", study: "", model: "", page: 0, filters: {}, qa: "", objective: "" });
  const en = (english, hebrew) => state.language === "he" ? hebrew : english;
  const copy = record => esc(record[state.language]);
  const bdi = text => `<bdi dir="ltr">${esc(text)}</bdi>`;
  const num = (value, unit = "", digits = 2) => Number.isFinite(value) ? bdi(fmt(value, digits) + unit) : "—";
  const numYear = value => Number.isFinite(value) ? bdi(String(value)) : "—";
  const pct = value => num(value, "%");
  const count = (x, n) => Number.isFinite(x) && Number.isFinite(n) ? bdi(fmt(x, 0) + "/" + fmt(n, 0)) : "—";
  const range = (lo, hi, unit = "") => [lo, hi].every(Number.isFinite) ? bdi(`[${fmt(lo, 2)}, ${fmt(hi, 2)}]${unit}`) : "—";
  const day = value => /^\d{4}-\d{2}-\d{2}/.test(value) ? bdi(formatDate(value.slice(0, 10))) : "—";
  const time = value => {
    if (typeof value !== "string" || !value.includes("T")) return day(value);
    const instant = new Date(value);
    if (!Number.isFinite(instant.valueOf())) return "—";
    const utc = instant.toISOString();
    return `${day(utc)} ${bdi(utc.slice(11, 19) + " UTC")}`;
  };
  const text = value => value ? `<bdi dir="auto">${esc(value)}</bdi>` : "—";
  const visibleRowKey = row => JSON.stringify([row.issuer, row.company, row.date, row.horizon]);
  const studyIndex = new WeakMap();
  const empty = message => `<p class="om-empty">${message}</p>`;
  const tag = label => `<span class="om-tag">${label}</span>`;
  const stat = (label, value, note = "") => `<div><span>${label}</span><strong>${value}</strong>${note ? `<small>${note}</small>` : ""}</div>`;
  const cards = (...items) => `<div class="om-cards">${items.join("")}</div>`;
  const button = (caption, action, value = "", options = "") =>
    `<button type="button" class="secondary" data-om="${action}" data-value="${esc(value)}" ${options}>${caption}</button>`;
  const disclosure = (label, body, key = label) => `<details data-om-detail="${esc(key)}"><summary>${label}</summary>${body}</details>`;
  const select = (id, label, options, value) => `<label>${label}<select data-om-select="${id}">${options.map(([key, title]) =>
    `<option value="${esc(key)}" ${String(key) === String(value) ? "selected" : ""}>${esc(title)}</option>`).join("")}</select></label>`;
  const table = (label, headers, rows) => `<div class="om-table" role="region" tabindex="0" aria-label="${esc(label)}"><table>
    <thead><tr>${headers.map(x => `<th scope="col">${x}</th>`).join("")}</tr></thead>
    <tbody>${rows.map(row => `<tr>${row.map(x => `<td>${x}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  const sections = () => ({
    overview: en("Overview", "סקירה"), compare: en("Model comparison", "השוואת מודלים"),
    rows: en("Forecasts", "תחזיות"), calendar: en("Calendar", "לוח מועדים"), history: en("Research history", "היסטוריית המחקר"),
  });
  const objective = key => ({
    A: en("Early warnings", "התרעה מוקדמת"), B: en("Business quality", "איכות העסק"),
    C: en("Forecast size", "היקף השינוי החזוי"), D: en("Annual peer comparison", "השוואה שנתית לעמיתים"),
    E: en("Next quarter vs peers", "הרבעון הבא מול העמיתים"),
  })[key] || "—";
  const model = key => ({
    combined: en("19 · Combined", "19 · משולב"), pressure: en("21 · Pressure reminder", "21 · תזכורת ללחצים"),
    annual: en("Annual profitability", "רווחיות שנתית"), both: en("Annual + nine months", "שנתי ותשעה חודשים"),
    flat: en("No change", "ללא שינוי"), shared: en("Shared annual and Q3 movement", "שינוי משותף לשנה ולרבעון השלישי"),
    overhead: en("Fixed overhead", "הוצאות קבועות"), gross: en("Gross sensitivity", "רגישות לרווח הגולמי"),
    v6: en("Production v6", "המודל הפעיל v6"), v7: en("Experimental v7", "מודל ניסיוני v7"),
    q3: en("Standalone Q3", "רבעון שלישי בנפרד"), nine: en("Nine-month continuation", "המשך מגמת תשעה חודשים"),
    prior: en("Prior-year persistence", "חזרה על השנה הקודמת"), neutral: en("Always neutral", "ניטרלי תמיד"),
  })[key] || "—";
  const kind = key => ({ live: en("Saved annual forecasts", "תחזיות שנתיות שמורות"),
    historical: en("Historical", "היסטורי"), shadow: en("Shadow", "מעקב מקביל") })[key];
  const studyLabel = s => ({
    long: en("Annual vs peers · Second full year", "מול העמיתים בשנה המלאה השנייה"),
    profit: en("Operating profit", "רווח תפעולי"), net: en("Net profit", "רווח נקי"), sales: en("Revenue growth", "צמיחת הכנסות"),
    underway: en("Annual vs peers · Year underway", "מול העמיתים בשנה הנוכחית"),
    annual: en("Annual vs peers · Next full year", "מול העמיתים בשנה המלאה הבאה"),
  })[s.key] || objective(s.objective);
  const reason = key => ({
    not_evaluated: en("Ungraded", "ללא ציון"), missing_input: en("Missing input", "נתון חסר"),
    missing_control: en("Missing benchmark", "חסר מדד השוואה"), missing_outcome: en("Missing outcome", "חסרה תוצאה"),
    legacy_model: en("Earlier model", "מודל קודם"), batch_or_backtest: en("Batch or backtest", "הרצה קבוצתית או בדיקה היסטורית"),
    not_scored: en("No forecast score", "ללא ציון תחזית"), not_prospective: en("Retrospective", "בדיעבד"),
    evaluation_contract_mismatch: en("Evaluation rules differ", "כללי הערכה שונים"),
    invalid_horizon_date: en("Invalid cutoff", "מועד סיום שגוי"), unverified_recording_time: en("Unconfirmed time", "מועד לא מאומת"),
    prediction_date_mismatch: en("Recording date mismatch", "אי־התאמה בתאריך הרישום"),
    invalid_baseline_period: en("Invalid base period", "תקופת בסיס שגויה"),
    unavailable_baseline_filings: en("Missing original filings", "דוחות מקור חסרים"),
    baseline_filing_after_recorded: en("Input published after forecast", "נתון פורסם לאחר התחזית"),
    duplicate_economic_outcome: en("Repeated outcome", "תוצאה שכבר נכללה"),
    invalid_actual_period: en("Incompatible period", "תקופה שאינה תואמת"),
    actual_filing_not_after_recorded: en("Publication predates or coincides with recording", "פרסום במועד הרישום או לפניו"),
    actual_not_observed: en("Unconfirmed publication", "פרסום לא מאומת"),
    unverified_outcome_cohort: en("Unverified company or peer evidence", "נתוני החברה או העמיתים לא אומתו"),
    non_binary_or_inconsistent_grade: en("Inconsistent grade", "ציון לא עקבי"),
    missing_target: en("Missing company result", "חסרה תוצאת החברה"), missing_both: en("Company and peer results missing", "חסרות תוצאות החברה והעמיתים"),
    pending: en("Pending", "בהמתנה"), withheld: en("Grade withheld", "לא ניתן ציון"),
    revision: en("Revised report", "דוח מתוקן"), deleted: en("Removed card", "כרטיס שהוסר"),
    unverified: en("Unverified", "לא אומת"), provider_error: en("Provider error", "שגיאת ספק"),
    unavailable: en("Unavailable", "לא זמין"), unresolved: en("Unresolved", "טרם הוכרע"),
    incompatible: en("Incompatible", "אין התאמה"), late: en("Late report", "דוח מאוחר"), missing_peer: en("Missing peer", "עמית חסר"),
  })[key] || en("Evidence incomplete", "מידע חלקי");
  const horizon = value => {
    if (!value) return "—";
    if (/^\d{4}-/.test(value)) return formatDate(value.slice(0, 10));
    if (value === "guidance") return en("Sales guidance", "תחזית מכירות של ההנהלה");
    if (value === "base") return en("FY2026 baseline", "שנת הבסיס 2026");
    if (value === "FY+1") return en("Next year", "השנה הבאה");
    if (value === "FY+2") return en("Two years ahead", "בעוד שנתיים");
    if (value === "FY") return en("Fiscal year", "שנת כספים");
    return en(value, value.replace("foreign ", "דיווח זר · ").replace("FY", "שנת ").replace(/^Q(\d)/, "רבעון $1"));
  };
  const matched = () => snapshot.studies.find(s => s.key === view.study);
  const gateRate = field => snapshot.gate.eligible_count ? bdi(companyOutlookRateText(snapshot.gate, field) + "%") : "—";
  const hasOutcome = row => !row.reason && Number.isFinite(row.actual);
  const graded = row => hasOutcome(row) && Number.isFinite(row.models[view.model]);
  const correct = row => matched().objective === "C" ? Math.sign(row.models[view.model]) === Math.sign(row.actual) : row.models[view.model] === row.actual;

  function overview() {
    const { gate, windows, director, releases, assessments, last_review } = snapshot;
    const locked = windows.filter(w => !w.supplement && w.status !== "released").reduce((n, w) => n + w.count, 0);
    const released = releases.filter(r => windows.some(w => !w.supplement && w.key === r.key)).reduce((n, r) => n + r.graded, 0);
    const live = snapshot.studies.find(s => s.kind === "live");
    const pending = live?.rows.filter(r => r.reason === "pending").length;
    const upcoming = windows.filter(w => w.status === "upcoming" && w.open).sort((a,b) => a.open.localeCompare(b.open));
    const status = director.status === "review_decline" ? en("Investigate weaker results", "יש לבדוק את הירידה בביצועים")
      : director.status === "review_evidence" ? en("Review the evidence", "יש לבחון את הראיות")
      : en("Wait for independent results", "יש להמתין לתוצאות בלתי תלויות");
    return `<section class="om-box om-disposition"><div class="om-line"><h4>${status}</h4>
      ${tag(en("Research paused · Cycle 30", "המחקר הושהה · מחזור 30"))}</div>
      <p>${en("Keep v6. Eight consecutive cycles yielded no qualifying improvement.", "יש לשמור על v6. בשמונה מחזורים רצופים לא הוכח שיפור שעומד בתנאים.")}</p></section>
    <div class="om-split">
      <section class="om-box">
        <div class="om-line"><h4>${en("Annual validation · v6", "אימות שנתי · v6")}</h4>${tag(!gate.eligible_count ? en("Awaiting results", "בהמתנה לתוצאות") :
          gate.passed ? en("Numerical criteria met", "התנאים המספריים התקיימו") : en("Criteria unmet", "התנאים טרם התקיימו"))}</div>
        ${cards(stat(en("Eligible results", "תוצאות כשירות"), num(gate.eligible_count), `${en("Pending", "בהמתנה")} · ${num(pending)}`),
          stat(en("Exact accuracy", "דיוק בכיוון"), gateRate("validation_accuracy_percent"), gate.eligible_count ? count(gate.matched_count, gate.eligible_count) : ""),
          stat(en("95% Wilson lower bound", "גבול וילסון תחתון ברמת 95%"), gateRate("accuracy_lower_bound_percent")))}
        <p>${en("At least 30 distinct eligible results. Exact accuracy and the unrounded lower bound must each reach 75%.", "דרושות לפחות 30 תוצאות נפרדות וכשירות. גם הדיוק וגם הגבול התחתון לפני עיגול חייבים להגיע ל־75%.")}</p>
        ${disclosure(en("How to read the lower bound", "כיצד לקרוא את הגבול התחתון"), `<p>${en("Wilson gives a range for accuracy from the number of correct and eligible outcomes. Smaller samples generally give wider ranges. The calculation assumes independent trials. Repeated companies, shared peers and overlapping years can weaken that assumption.", "רווח וילסון מתאר טווח לדיוק על סמך מספר התחזיות הנכונות והתוצאות הכשירות. מדגמים קטנים מניבים בדרך כלל טווחים רחבים יותר. החישוב מניח אי־תלות בין התצפיות. חברות חוזרות, עמיתים משותפים ושנים חופפות עלולים להחליש את ההנחה.")}</p>`, "overview-wilson")}
        ${live ? button(en("Review saved forecasts", "לתחזיות השמורות"), "live", live.key) : ""}
      </section>
      <section class="om-box">
        <div class="om-line"><h4>${en("Independently held research", "מחקר בשמירה בלתי תלויה")}</h4></div>
        ${cards(stat(en("Sealed forecasts", "תחזיות חסויות"), num(locked)), stat(en("Released grades", "ציונים שפורסמו"), num(released)), stat(en("Next window", "החלון הבא"), day(upcoming[0]?.open)))}
        <p>${en("The original registrations overlap across companies and periods. Only totals released after independent verification appear here.", "בין התחזיות המקוריות יש חפיפה בחברות ובתקופות. מוצגים רק סיכומים שפורסמו לאחר אימות בלתי תלוי.")}</p>
        ${button(en("Reporting calendar", "מועדי הדיווח"), "section", "calendar")}
      </section>
    </div>
    <section class="om-box om-director">
      <h4>${en("Research Director’s review", "סקירת מנהל המחקר")}</h4>
      <p>${en("A new campaign needs a different question, independently frozen evidence and separate authorization.", "מחקר חדש מחייב שאלה שונה, ראיות שנקבעו מראש באופן בלתי תלוי ואישור נפרד.")}</p>
      ${last_review ? `<p>${en("Last periodic review", "סקירה תקופתית אחרונה")} · ${time(last_review)}</p>` :
        `<p>${en("First periodic review pending.", "הסקירה התקופתית הראשונה טרם נערכה.")}</p>`}
      ${director.n ? `<p>${en("Current eligible results", "תוצאות כשירות כעת")} ${num(director.n)} · ${en("Accuracy", "דיוק")} ${pct(director.accuracy)} · ${en("95% interval", "רווח סמך 95%")} ${range(director.lower,director.upper,"%")}</p>` : ""}
      ${snapshot.reviews?.length ? disclosure(en("Periodic review history","היסטוריית הסקירות התקופתיות"),table(en("Periodic reviews","סקירות תקופתיות"),
        [en("Date","תאריך"), en("Eligible","כשירות"), en("Accuracy","דיוק"),en("Shadow pairs","זוגות במעקב מקביל"),en("Released windows","חלונות שפורסמו")],
        [...snapshot.reviews].reverse().map(r => [day(r.day),num(r.director.n),pct(r.director.accuracy),num(r.director.shadow_pairs),num(r.director.releases)])), "periodic-reviews") : ""}
      ${director.n ? `<p>${en("Accuracy gain vs neutral, pp","שיפור בדיוק מול תחזית ניטרלית, נקודות אחוז")} ${num(director.delta)} · ${en("Holm-adjusted p","ערך p בתיקון הולם")} ${num(director.adjusted_p,"",5)} ·
        ${director.trend.slice(-2).map(r => `${bdi(r.year)} · ${pct(r.accuracy)} (${num(r.n)})`).join(" / ")}</p>` : ""}
      ${director.shadow_pairs ? `<p>${en("Prior-year shadow vs v6, pp", "מעקב אחר חזרה על השנה הקודמת מול v6, נקודות אחוז")} ${num(director.shadow_delta)} · ${en("Pairs", "זוגות")} ${num(director.shadow_pairs)}</p>` : ""}
      ${assessments.map(item => disclosure(objective(item.objective), `<p>${copy(item)}</p>`, `assessment-${item.objective}`)).join("")}
    </section>`;
  }

  function calendar() {
    const labels = {upcoming: en("Upcoming", "עתידי"), open: en("Window open", "חלון פתוח"),
      closed: en("Window closed", "חלון סגור"), released: en("Released", "פורסם")};
    const {windows, releases} = snapshot;
    const lines = windows.slice().sort((a,b) => a.close.localeCompare(b.close)).map(w => {
      const release = releases.find(r => r.key === w.key);
      const cells = w.verification_error ? empty(en("Verification failed. Results withheld.", "האימות נכשל. התוצאות חסויות.")) :
        release ? disclosure(`${en("Graded", "קיבלו ציון")} · ${count(release.graded,w.count)}`,
          `<p>${en("Released", "פורסם")} · ${time(release.released_at)}</p>` + release.cells.map(c =>
            `<p>${en("Panel", "קבוצה")} ${num(c.panel)} · ${en("Correct out of graded", "נכונות מתוך מדורגות")} ${count(c.correct,c.graded)} · ${en("Ungraded", "ללא ציון")} ${num(c.ungraded)}
            ${Object.entries(c.reasons).filter(([,n]) => n).map(([k,n]) => ` · ${reason(k)} ${num(n)}`).join("")}</p>`).join("")) : "";
      return `<div class="om-window">
        <div><strong>${esc(horizon(w.horizon))}</strong> · ${en("Cycle", "מחזור")} ${num(w.cycle)}
          <small>${w.supplement ? en("Overlapping supplement", "בדיקה משלימה חופפת") : en("Registered forecasts", "תחזיות רשומות")} · ${num(w.count)}</small></div>
        <div>${w.open ? day(w.open) : en("After recording", "לאחר הרישום")} – ${day(w.close)}
          ${w.announcement ? `<small>${en("Announcement by", "הודעה עד")} ${day(w.announcement)}</small>` : ""}</div>
        <div>${tag(labels[w.status])}${cells}</div></div>`;
    });
    return `<section class="om-box"><h4>${en("Reporting windows · UTC", "חלונות דיווח · שעון עולמי")}</h4>
      <p>${en("Dates include the last day. Keep the first eligible original. Each panel is assessed separately. Cycle 12 counts summarize 127 panels for planning only.", "התאריכים כוללים את היום האחרון. יש לשמור את הדוח המקורי הראשון שעומד בתנאים. כל קבוצה נבדקת בנפרד. המספרים במחזור 12 מסכמים 127 קבוצות לצורכי תכנון בלבד.")}</p>
      <p>${en("Cycle 13 uses the 2026 report as a prerequisite. The supplement adds no independent trials. Opening this page never checks filings.", "במחזור 13 דוח 2026 הוא תנאי מקדים. הבדיקה המשלימה אינה מוסיפה תצפיות עצמאיות. פתיחת העמוד אינה מפעילה בדיקת דוחות.")}</p>
      ${lines.join("") || empty(en("No reporting windows available.", "אין חלונות דיווח זמינים."))}</section>`;
  }

  function history() {
    const qa = {passed: en("Review passed", "הביקורת עברה"), rejected: en("Rejected", "נדחה"), archived: en("See archive", "ראו בארכיון")};
    const decisions = {stop: en("Stop", "עצירה"), redirect: en("Redirect", "שינוי כיוון"), correct: en("Correct", "נדרש תיקון"),
      continue: en("Continue", "המשך"), archived: qa.archived};
    const rows = snapshot.history.filter(h => (!view.qa || h.qa === view.qa) && (!view.objective || h.objective === view.objective))
      .sort((a,b) => b.cycle-a.cycle);
    return `<div class="om-filters">${select("objective", en("Research question", "שאלת המחקר"), [["",en("All questions", "כל השאלות")], ...[..."ABCDE"].map(x => [x,objective(x)])], view.objective)}
      ${select("qa", en("Independent review", "ביקורת בלתי תלויה"), [["",en("All verdicts", "כל ההכרעות")], ...Object.entries(qa)], view.qa)}</div>
      <section class="om-box"><h4>${en("Historical research", "מחקר היסטורי")} · ${num(rows.length)}</h4>
      <p>${en("A passed review can confirm a negative result. None of these cycles contributes prospective observations.", "ביקורת שעברה יכולה לאשר ממצא שלילי. אף מחזור כאן אינו מוסיף תצפיות לאימות קדימה.")}</p>
      ${rows.map(h => disclosure(`${en("Cycle", "מחזור")} ${num(h.cycle)} · ${objective(h.objective)} · ${qa[h.qa]}`,
        `<p>${copy(h)}</p><strong>${en("Director", "מנהל המחקר")} · ${decisions[h.decision]}</strong>`, `cycle-${h.cycle}`)).join("") || empty(en("No matching cycles", "אין מחזורים מתאימים"))}</section>`;
  }

  const sizeUnit = () => matched().unit === "sales" ? "%" : en(" pp", " נק׳ אחוז");
  function value(v, sign = false) {
    if (!Number.isFinite(v)) return "—";
    const s = matched();
    if (s.objective === "A") return v ? en("Decline", "הרעה") : en("No decline", "ללא הרעה");
    if (s.objective === "B") return v ? en("Failure", "כישלון") : en("No failure", "ללא כישלון");
    if (s.objective === "C" && !sign) return num(v, sizeUnit());
    return v === 1 ? en("Positive", "חיובי") : v === -1 ? en("Negative", "שלילי") : en("Neutral", "ניטרלי");
  }
  const metric = (record, size) => size ? record.mae : record.accuracy;
  function bars(items, size, label, action) {
    if (!items.length) return empty(en("No eligible results yet.", "עדיין אין תוצאות כשירות."));
    const unit = size ? sizeUnit() : "%";
    const max = size ? Math.max(1, ...items.map(item => Math.ceil(item.amount ?? 0))) : 100;
    return `<figure aria-label="${esc(label)}"><figcaption>${label}</figcaption>
      <div class="om-scale"><span></span><span>${num(0, unit)}${num(max, unit)}</span></div>
      ${items.map(({title,key,amount,n}) => {
      const known = Number.isFinite(amount);
      const amountText = known ? fmt(amount, 2) + unit : en("Unavailable", "לא זמין");
      const tip = `${title} · ${label} · ${amountText} · ${en("Matched results", "תוצאות משותפות")} ${fmt(n, 0)}`;
      const width = known ? amount*100/max : 0;
      return button(`<span>${esc(title)} <small>(${num(n)})</small></span><span class="om-track" aria-hidden="true">${known ? `<i style="width:${width}%"></i>` : ""}</span>${known ? bdi(amountText) : `<span class="om-missing">${amountText}</span>`}`,
        action, key, `title="${esc(tip)}" aria-label="${esc(tip)}" ${action === "model" ? `aria-pressed="${view.model === key}"` : ""}`);
    }).join("")}</figure>`;
  }

  function compare() {
    const s = matched(), x = s.stats[view.model], size = s.objective === "C";
    const ranking = s.models.map(m => ({key: m, title: model(m), n:s.stats[m].n, amount: metric(s.stats[m], size)}))
      .sort((a,b) => Number(Number.isFinite(b.amount)) - Number(Number.isFinite(a.amount)) || (size ? 1 : -1) * (a.amount-b.amount));
    const title = size ? en("Mean absolute error · Lower is better", "שגיאה מוחלטת ממוצעת · עדיף ערך נמוך")
      : en("Directional accuracy · Higher is better", "דיוק בכיוון · עדיף ערך גבוה");
    const hint = {
      A: en("An event is a fall of more than 0.5 percentage points in annual operating margin. Serious cases also cross from profit to loss.", "הרעה היא ירידה של יותר מחצי נקודת אחוז בשיעור הרווח התפעולי השנתי. במקרים חמורים יש גם מעבר מרווח להפסד."),
      B: en("Failure means nonpositive operating income in either of the next two full years. Both reports are required.", "כישלון הוא רווח תפעולי אפסי או שלילי באחת משתי השנים המלאות הבאות. שני הדוחות נדרשים."),
      C: s.unit === "sales" ? en("Revenue growth in percent. The sign and size are assessed separately.", "צמיחת הכנסות באחוזים. הכיוון והגודל נבחנים בנפרד.")
        : en("Profit change in percentage points of prior sales. A smaller absolute error can still have the wrong sign.", "השינוי ברווח בנקודות אחוז מהמכירות בתקופה הקודמת. גם תחזית עם שגיאה קטנה יותר עלולה לטעות בכיוון."),
      D: en("Joint direction of revenue growth and net margin versus the original peers.", "הכיוון המשותף של צמיחת ההכנסות ושיעור הרווח הנקי ביחס לעמיתים שנקבעו מראש."),
      E: en("First-quarter revenue growth and net margin versus the original peers.", "צמיחת ההכנסות ושיעור הרווח הנקי ברבעון הראשון לעומת העמיתים שנקבעו מראש."),
    }[s.objective];
    const metrics = [
      [en("Correct directions", "תחזיות בכיוון הנכון"), count(x.correct, x.n)], [en("Incorrect directions", "תחזיות בכיוון שגוי"), num(x.incorrect)],
      [en("Opposite directions", "כיוונים הפוכים"), num(x.opposite)], [en("Accuracy", "דיוק"), pct(x.accuracy)],
      [en("95% Wilson interval", "רווח וילסון 95%"), range(x.lower,x.upper,"%")],
      [en("Balanced accuracy", "דיוק מאוזן"), pct(x.balanced)], [en("Macro F1", "ממוצע מדדי F1"), pct(x.macro_f1)],
      [en("Coverage", "כיסוי"), pct(x.coverage)], [en("Outside comparison", "מחוץ להשוואה"), pct(x.exclusion_rate)],
    ];
    if (size) metrics.unshift([en("Mean absolute error", "שגיאה מוחלטת ממוצעת"), num(x.mae, sizeUnit())],
      [en("Median absolute error", "חציון השגיאה המוחלטת"), num(x.median_ae, sizeUnit())], [en("Signed bias", "הטיה"), num(x.bias, sizeUnit())]);
    if (s.objective === "A") metrics.unshift([en("Serious cases detected", "מקרים חמורים שזוהו"), count(x.serious_hits,x.serious)],
      [en("Serious detection rate", "שיעור זיהוי מקרים חמורים"), pct(x.serious_rate)], [en("Median days to filing", "חציון ימים עד לדיווח"), num(x.lead_days)],
      [en("Median days to observed interim decline", "חציון ימים עד להרעה שנצפתה בדוח ביניים"), num(x.interim_days)],
      [en("Interim evidence / detections", "ראיות ביניים מתוך זיהויים"),count(x.interim_n,x.tp)],
      [en("Warnings incl. ungraded", "התרעות כולל ללא ציון"), num(x.reviews)]);
    const classes = Object.entries(x.classes).sort(([a],[b]) => b-a).map(([k,c]) =>
      [value(+k,true),num(c.tp),num(c.tn),num(c.fp),num(c.fn),pct(c.precision),pct(c.recall),pct(c.specificity)]);
    const classTitle = en("Performance by outcome", "ביצועים לפי תוצאה");
    const definitions = disclosure(en("Read the statistics", "פירוש המדדים"), `<div class="om-note-list">
      <p>${en("Accuracy is correct directions divided by matched outcomes. Coverage is matched outcomes divided by attempted cases. Balanced accuracy averages recall across the outcome classes. Macro F1 averages each class’s balance of precision and recall.", "דיוק הוא שיעור הכיוונים הנכונים מתוך התוצאות המשותפות. כיסוי הוא שיעור התוצאות המשותפות מתוך המקרים שנבדקו. דיוק מאוזן הוא ממוצע הרגישות בקטגוריות התוצאה. מאקרו F1 הוא ממוצע של מדד המשלב דיוק בזיהוי ורגישות בכל קטגוריה.")}</p>
      <p>${en("Precision asks how many calls for an outcome were correct. Recall asks how many occurrences were caught. Specificity asks how often other outcomes were correctly ruled out.", "דיוק בזיהוי מודד כמה מהתחזיות לתוצאה מסוימת היו נכונות. רגישות מודדת כמה מהמקרים שבהם התוצאה התרחשה זוהו. סגוליות מודדת באיזו תדירות נשללו נכון שאר התוצאות.")}</p>
      ${size ? `<p>${en("Absolute error measures distance between forecast and outcome. Signed bias averages forecast minus outcome. Directional accuracy compares signs, including zero.", "שגיאה מוחלטת מודדת את המרחק בין התחזית לתוצאה. הטיה היא ממוצע התחזית פחות התוצאה. דיוק בכיוון משווה את הסימנים, כולל אפס.")}</p>` : ""}
      <p>${en("The Wilson range assumes independent observations. Shared companies, peers and periods can weaken that assumption. A dash means unavailable.", "רווח וילסון מניח תצפיות בלתי תלויות. חברות, עמיתים ותקופות משותפים עלולים להחליש את ההנחה. מקף מציין נתון שאינו זמין.")}</p></div>`, "comparison-statistics");
    return `<p>${hint}</p>
      <div class="om-split">
        <section class="om-box"><h4>${en("Matched results", "תוצאות על אותן תצפיות")} · ${count(x.n,x.attempts)}</h4>
        ${x.n ? bars(ranking, size, title, "model") : empty(en("No eligible results yet.", "עדיין אין תוצאות כשירות."))}
        <p>${en("The heading shows matched cases out of all attempted cases. Select a model to see its metrics.", "בכותרת מוצג מספר המקרים המשותפים מתוך כלל המקרים שנבדקו. בחרו מודל כדי לעיין במדדים שלו.")}</p>
        ${button(en("Inspect forecasts", "עיון בתחזיות"), "section", "rows")}</section>
        <section class="om-box"><h4>${model(view.model)} · ${en("Issued", "תחזיות שניתנו")} ${num(x.issued)}</h4>
        ${cards(stat(size ? en("Mean absolute error", "שגיאה מוחלטת ממוצעת") : en("Directional accuracy", "דיוק בכיוון"), size ? num(x.mae, sizeUnit()) : pct(x.accuracy), count(x.correct,x.n)),
          stat(en("95% Wilson interval for accuracy", "רווח וילסון 95% לדיוק"),range(x.lower,x.upper,"%")),
          stat(en("Coverage", "כיסוי"), pct(x.coverage), count(x.n,x.attempts)),
          ...(s.objective === "A" ? [stat(en("Serious cases detected", "מקרים חמורים שזוהו"),count(x.serious_hits,x.serious)),
            stat(en("Interim evidence / detections", "ראיות ביניים מתוך זיהויים"),count(x.interim_n,x.tp))] : []))}
        ${disclosure(en("All model metrics", "כל מדדי המודל"), `<dl class="om-measures">${metrics.map(([name,v]) => `<div><dt>${name}</dt><dd>${v}</dd></div>`).join("")}</dl>`, "all-model-metrics")}
        ${definitions}</section>
      </div>
      ${x.n ? `<section class="om-box"><h4>${classTitle}</h4>
        ${table(classTitle, [en("Outcome", "תוצאה"),en("True positives", "זיהויים נכונים"),en("True negatives", "שלילות נכונות"),en("False positives", "התרעות שווא"),en("False negatives", "החמצות"),en("Precision", "דיוק בזיהוי"),en("Recall", "רגישות"),en("Specificity", "סגוליות")], classes)}
        <p>${en("Each row scores that outcome against all other outcomes.", "בכל שורה נבחנת התוצאה הרשומה ביחס לכל יתר התוצאות.")}</p></section>
        <div class="om-split"><section class="om-box"><h4>${en("Prediction year", "שנת התחזית")}</h4>
        ${bars(x.trend.map(r => ({title:String(r.year), key:r.year, amount:r.accuracy,n:r.n})), false, en("Directional accuracy", "דיוק בכיוון"), "year")}
        ${size ? bars(x.trend.map(r => ({title:String(r.year), key:r.year, amount:r.mae, n:r.n})), true, title, "year") : ""}
        <p>${en("Select a year to review its matched forecasts. Years without eligible outcomes are omitted.", "בחרו שנה לעיון בתחזיות המשותפות שלה. שנים ללא תוצאות כשירות אינן מוצגות.")} ${x.decline ? en("The latest year weakened against the previous observed year. Coverage may differ.", "חלה הרעה בשנה האחרונה לעומת השנה הנצפית הקודמת. ייתכן שוני בכיסוי.") : ""}</p></section>
        ${paired(s, x, size)}</div>` : ""}`;
  }

  function paired(s, x, size) {
    const axes = {industry:en("Industry", "ענף"), issuer: en("Company", "חברה"), sector: en("Sector", "מגזר"), group: en("Linked group", "קבוצה קשורה"),
      year: en("Year", "שנה"), cross: en("Group × year", "קבוצה × שנה")};
    const entries = Object.entries(s.comparisons).filter(([key]) => view.model === s.reference || key === view.model);
    const unit = size ? sizeUnit() : en(" pp", " נק׳ אחוז");
    const details = entries.map(([key, p]) => {
      const rows = Object.entries(axes).map(([axis, label]) =>
        [label, range(p.intervals[axis]?.[0], p.intervals[axis]?.[1], unit), range(p.omissions[axis]?.[0], p.omissions[axis]?.[1], unit)]);
      return `<div class="om-line"><strong>${model(key)}</strong><span>${en("Change", "שינוי")} ${num(p.delta,unit)} · ${en("Wins / losses", "שיפורים / הרעות")} ${count(p.wins,p.losses)}</span></div>
        <p>${en("Crossed 95% interval", "רווח סמך מוצלב 95%")} ${range(p.low,p.high,unit)} · ${en("Holm-adjusted p", "ערך p בתיקון הולם")} ${num(p.adjusted_p,"",5)}</p>
        ${s.objective === "A" ? `<p>${en("Serious detections gained / lost","זיהוי מקרים חמורים שנוספו או אבדו")} · ${count(p.serious_gained,p.serious_lost)}</p>` : ""}
        ${p.missing ? `<p>${en("Missing results · disagreements / unresolved", "תוצאות חסרות · מחלוקות מתוך המקרים הפתוחים")} ${count(p.unknown_switches,p.missing)} · ${en("Possible accuracy change if resolved","טווח שינוי אפשרי לאחר השלמה")} ${range(p.bounds?.[0],p.bounds?.[1],unit)}</p>` : ""}
        ${disclosure(en("Robustness checks", "בדיקות עמידות"), table(model(key),[en("Grouping", "חלוקה"), en("95% interval", "רווח סמך 95%"), en("Omit one group", "השמטת קבוצה אחת")], rows), `robustness-${key}`)}`;
    });
    return `<section class="om-box"><h4>${en("Compared with", "בהשוואה אל")} ${model(s.reference)}</h4>
      <p>${size ? en("Change in mean absolute error. Negative favors the challenger.", "שינוי בשגיאה המוחלטת הממוצעת. ערך שלילי לטובת המודל המתחרה.") :
        en("Change in accuracy, in percentage points. Positive favors the challenger.", "שינוי בדיוק בנקודות אחוז. ערך חיובי לטובת המודל המתחרה.")}</p>
      <p>${en("Companies", "חברות")} ${num(x.issuers)} · ${en("Sectors", "מגזרים")} ${num(x.sectors)} · ${en("Groups", "קבוצות")} ${num(x.groups)} · ${en("Years", "שנים")} ${num(x.origins)}</p>
      ${details.join("") || empty(en("No matched benchmark", "אין השוואה תואמת"))}
      ${disclosure(en("Read paired uncertainty", "פירוש אי־הוודאות בהשוואה"), `<p>${en("Both models are scored on the same results. The crossed interval resamples linked groups and years together, using up to 5,000 draws. Omit-one ranges show how the change varies when a group is removed. Too few groups or missing labels can prevent estimation. Holm adjusts exploratory p-values for multiple comparisons.", "שני המודלים נמדדים על אותן תוצאות. הרווח המוצלב מבוסס על עד 5,000 דגימות חוזרות של קבוצות קשורות ושנים יחד. טווחי ההשמטה מראים כיצד ההפרש משתנה כשמוציאים קבוצה אחת. מעט מדי קבוצות או תוויות חסרות עלולים למנוע אומדן. תיקון הולם מתאים את ערכי p להשוואות מרובות.")}</p>`, "paired-statistics")}
      </section>`;
  }

  const fieldLabel = field => ({
    company:en("Company", "חברה"), sector:en("Sector", "מגזר"), industry:en("Industry", "ענף"),
    horizon:en("Horizon", "טווח"), year:en("Year", "שנה"), result:en("Result", "תוצאה"),
  })[field];
  function fieldValue(field, v) {
    if (!v) return "—";
    if (field === "horizon") return horizon(v);
    if (["sector","industry"].includes(field)) return /^\d+$/.test(v) ? "SIC " + v : industryDisplayLabel(v);
    return String(v);
  }
  const factor = code => ({
    revenue:en("Revenue growth", "צמיחת הכנסות"), gross_margin:en("Gross margin", "שיעור רווח גולמי"),
    operating_margin:en("Operating margin", "שיעור רווח תפעולי"), net_margin:en("Net margin", "שיעור רווח נקי"),
    debt:en("Long-term debt / sales", "חוב לטווח ארוך / מכירות"), capex:en("Capital expenditure / sales", "השקעות הוניות / מכירות"),
    receivables:en("Receivables / sales", "לקוחות / מכירות"), working_capital:en("Working capital", "הון חוזר"),
  })[code] || "—";
  const outcomes = () => ({
    hit:en("Correct direction", "כיוון נכון"), miss:en("Incorrect direction", "כיוון שגוי"),
    ungraded:en("Ungraded", "ללא ציון"), graded:en("Graded", "עם ציון"),
  });
  function sources(list) {
    const provenance = list.some(s => s.seen || s.provider);
    const providers = {sec:"SEC",sec_companyfacts:"SEC",sec_company_facts:"SEC",alpha_vantage:"Alpha Vantage",financial_modeling_prep:"Financial Modeling Prep"};
    const dated = list.some(s => s.first || s.fiscal_date);
    const names = {
      annual:en("Annual filing", "דוח שנתי"), baseline_peer:en("Peer baseline", "בסיס להשוואה לעמית"), q3:en("Third quarter", "רבעון שלישי"), q1:en("First quarter", "רבעון ראשון"),
      q2:en("Second quarter", "רבעון שני"), outcome:en("Outcome", "תוצאה"), second:en("Second year", "שנה שנייה"),
      peer:en("Peer", "עמית"), revision:en("Revision", "תיקון"), original:en("Original report", "דוח מקורי"),
    };
    const heading = en("Financial evidence", "מקורות פיננסיים");
    const entries = list.map(src => {
      const link = /^https:\/\/www\.sec\.gov\/Archives\/edgar\/data\//.test(src.url);
      const label = names[src.type] || heading;
      return [link ? `<a href="${esc(src.url)}" target="_blank" rel="noopener noreferrer">${label} ↗</a>` : label,
        text(src.symbol), day(src.date), ...(dated ? [day(src.first),day(src.fiscal_date)] : []), pct(src.growth), pct(src.margin),
        ...(provenance ? [text(providers[src.provider]),text(src.form),text(src.accession),time(src.seen),text(currencyDisplayLabel(src.currency)),num(src.revenue),num(src.income)] : [])];
    });
    return entries.length ? table(heading, [heading, en("Symbol", "סימול"),en("Filed", "הוגש"),...(dated ? [en("First filed","הגשה ראשונה"),en("Fiscal end","סוף התקופה")] : []),factor("revenue"),factor("net_margin"),
          ...(provenance ? [en("Provider","ספק"),en("Form","טופס"),en("Accession","מזהה הגשה"),en("Observed","מועד התצפית"),en("Currency","מטבע"),en("Revenue","הכנסות"),en("Net income","רווח נקי")] : [])],entries)
      : empty(en("Source details unavailable", "פרטי המקור אינם זמינים"));
  }

  function gaps(row) {
    if (!row.gaps || !graded(row)) return "";
    const heading = en("Actual gaps vs peer medians · percentage points", "פערים בפועל מחציוני העמיתים · נקודות אחוז");
    const cells = [["growth", "revenue",1],["margin","net_margin",0.5]].map(([key, label, tol]) => {
      const gap = row.gaps[key];
      const axis = !Number.isFinite(gap) ? "—" : Math.abs(gap) <= tol + 1e-10 ? en("Inside band","בתחום הסף") :
        row.models[view.model] * gap < 0 ? en("Opposite sign","כיוון הפוך") : value(Math.sign(gap));
      return [factor(label), num(gap,"",6), bdi("±" + tol), axis];
    });
    return table(heading,[heading,en("Gap","פער"),en("Band","תחום הסף"),en("Direction","כיוון")],cells) +
      `<p>${en("Both gaps must exceed the bands in the same direction. All other complete outcomes are neutral.", "שני הפערים חייבים לחרוג מהסף באותו כיוון. יתר התוצאות המלאות ניטרליות.")}</p>`;
  }

  function driver(key) {
    return ({demand: en("Demand","ביקוש"), acquisitions: en("Acquisitions","רכישות"), policy: en("Policy","מדיניות"),
      capacity:en("Capacity","כושר ייצור"),peers:en("Peers","עמיתים"),inventory:en("Inventory","מלאי"),
      nonrecurring:en("Exceptional items","סעיפים חריגים"),pricing:en("Pricing","תמחור"),mix:en("Product mix","תמהיל מוצרים"),
      costs:en("Costs","עלויות")})[key] || "—";
  }

  function caseNotes(notes) {
    if (!notes) return "";
    return `<div><strong>${notes.drivers.map(driver).join(" · ")}</strong>
      <p>${en("At decision","במועד ההחלטה")} · ${copy(notes.before)}</p>
      <p>${en("Disclosed later","נחשף בהמשך")} · ${copy(notes.after)}</p></div>`;
  }

  function rowDetails(row) {
    const s = matched(), size = s.objective === "C", archive = s.kind === "historical";
    const missed = graded(row) && !correct(row);
    const estimates = s.models.map(m => {
      const estimate = row.models[m];
      const supported = hasOutcome(row) && Number.isFinite(estimate);
      const hit = Math.sign(estimate) === Math.sign(row.actual);
      return [model(m), value(estimate), supported ? outcomes()[hit ? "hit" : "miss"] : "—",
        ...(size ? [supported ? num(estimate-row.actual, sizeUnit()) : "—"] : [])];
    });
    const heading = en("Available estimates", "תחזיות זמינות");
    const factors = row.factors.filter(f => Number.isFinite(f.before) || Number.isFinite(f.after));
    const analysis = en("Financial changes", "שינויים פיננסיים");
    const timing = archive ? `${en("Historical origin year", "שנת מוצא היסטורית")} ${numYear(row.year)}` :
      `${en("Recorded decision", "מועד רישום ההחלטה")} ${time(row.date)}`;
    const sign = Number.isFinite(row.models[view.model]) && Number.isFinite(row.actual) && row.models[view.model] * row.actual < 0;
    const outcome = en("Why this outcome was recorded", "כיצד נקבעה התוצאה");
    return `<div class="om-detail">
      <p>${timing} · ${fieldLabel("horizon")} ${text(horizon(row.horizon))} · ${en("Outcome filing", "דוח תוצאה")} ${day(row.published)}
        ${row.evaluated_at ? en(" · Evaluated ", " · נבדק ") + time(row.evaluated_at) : ""}
        ${row.removed ? tag(en("Card removed","הכרטיס הוסר")) : ""}
        ${row.version ? " · " + text(row.version) : ""}${row.serious ? tag(en("Serious deterioration", "הרעה חמורה")) : ""}</p>
      <p>${fieldLabel("sector")} ${text(fieldValue("sector",row.sector))} · ${fieldLabel("industry")} ${text(fieldValue("industry",row.industry))}
        · ${en("Peers", "עמיתים")} ${row.peers?.map(text).join(", ") || "—"}</p>
      ${row.thesis || Number.isFinite(row.score) ? `<section class="om-case"><h5>${en("Saved v6 decision rationale", "נימוק ההחלטה השמור של v6")}</h5>
        ${Number.isFinite(row.score) ? `<p>${en("Original v6 score", "ציון v6 המקורי")} · ${num(row.score)}</p>` : ""}
        ${row.thesis ? `<p class="om-thesis" dir="auto">${esc(row.thesis)}</p>` : ""}</section>` : ""}
      ${table(heading,[en("Model", "מודל"),en("Predicted", "חזוי"),fieldLabel("result"),...(size ? [en("Forecast minus actual", "תחזית פחות תוצאה")] : [])],estimates)}
      ${row.reason ? `<p>${en("Outside matched comparison", "מחוץ להשוואה התואמת")} · ${reason(row.reason)}</p>` : ""}
      ${missed ? `<p class="om-case"><strong>${sign ? en("Opposite direction", "כיוון הפוך") : en("Missed direction", "טעות בכיוון")}</strong> · ${en("Review the reported outcome and filings below. Disclosures may explain changes; they cannot establish the cause of a forecast error on their own.", "עיינו בתוצאה ובדוחות להלן. הדיווחים עשויים להסביר שינויים, אך לבדם הם אינם קובעים מה גרם לטעות בתחזית.")}</p>` : ""}
      ${row.operating || row.warning_period || Object.keys(row.gaps || {}).length ? `<h5>${outcome}</h5>` : ""}
      ${row.operating ? `<p>${en("Future operating income", "רווח תפעולי בשנים הבאות")} · ${esc(currencyDisplayLabel("USD"))}
        ${row.operating.map((v,i) => ` · ${bdi(+row.year+i+1)} · ${num(v)}`).join("")}</p>` : ""}
      ${row.fallback ? `<p>${en("v7 used the fallback", "מודל v7 השתמש בחלופה")} · ${model(row.fallback)}</p>` : ""}
      ${row.warning_period ? `<p>${en("Operating margins published after the decision", "שיעורי הרווח התפעולי שפורסמו לאחר ההחלטה")} ·
        ${bdi(row.year)} ${pct(row.warning_period.prior)} · ${bdi(+row.year+1)} ${pct(row.warning_period.current)} ·
        ${en("Change in percentage points", "שינוי בנקודות אחוז")} ${num(row.warning_period.delta, "", 6)} ·
        ${en("Days to filing", "ימים עד להגשה")} ${num(row.lead_days)}</p>` : ""}
      ${row.filing_note ? `<p><strong>${en("Q3 filing at decision","דוח הרבעון השלישי במועד ההחלטה")} · ${day(row.filing_note.date)}</strong> · ${copy(row.filing_note)}</p>` : ""}
      ${gaps(row)}${caseNotes(row.notes)}
      ${factors.length ? table(analysis,[analysis,en("At decision", "במועד ההחלטה"),en("Reported later", "דווח בהמשך")],factors.map(f => [factor(f.code),pct(f.before),pct(f.after)])) : ""}
      <h5>${en("Filing provenance", "מקור הדוחות")}</h5>
      <p>${archive ? en("Individual filing dates come from the archive. The origin year identifies a cohort.", "תאריכי ההגשה נלקחו מהארכיון. שנת המוצא מזהה קבוצת תצפיות.") :
        en("Use the filing date and report type to distinguish original inputs, later outcomes and revisions.", "השתמשו בתאריך ההגשה ובסוג הדוח כדי להבדיל בין נתוני המקור, התוצאות המאוחרות והתיקונים.")}</p>
      ${sources(row.sources)}
    </div>`;
  }

  function breakdown(rows, size) {
    const eligible = rows.filter(graded);
    const hits = eligible.filter(correct).length;
    const mae = eligible.length ? eligible.reduce((acc,r) => acc+Math.abs(r.models[view.model]-r.actual),0)/eligible.length : null;
    const trends = new Map(), themes = new Map();
    for (const r of eligible.filter(r => !correct(r))) {
      for (const key of r.notes?.drivers || []) themes.set(key,(themes.get(key)||0)+1);
      for (const f of r.factors) {
        if (!Number.isFinite(f.before) || !Number.isFinite(f.after)) continue;
        const tally = trends.get(f.code) || {down:0,total:0};
        tally.total++;
        if (f.after < f.before) tally.down++;
        trends.set(f.code,tally);
      }
    }
    const patterns = [...trends].map(([code,tally]) => [factor(code), count(tally.down,tally.total)]);
    const title = en("Patterns in missed directions", "דפוסים בטעויות כיוון");
    const themesList = [...themes].map(([key,n]) => driver(key) + " · " + num(n)).join(" · ");
    return `${cards(stat(en("Filtered forecasts", "תחזיות לאחר סינון"), num(rows.length)), stat(en("Correct / graded", "נכונות / מדורגות"),count(hits,eligible.length)),
      stat(en("Directional accuracy", "דיוק בכיוון"), pct(eligible.length ? 100*hits/eligible.length : null)),
      size ? stat(en("Mean absolute error", "שגיאה מוחלטת ממוצעת"), num(mae,sizeUnit())) : stat(en("Ungraded", "ללא ציון"),num(rows.length-eligible.length)))}
      ${eligible.length > hits ? disclosure(title, (patterns.length ? table(title,[en("Measure", "מדד"),en("Lower / comparable", "ירידות / מקרים להשוואה")], patterns) : empty(en("No comparable financial measures", "אין מדדים פיננסיים בני השוואה"))) +
        `${themesList ? `<p>${en("Selected case notes","מקרים נבחרים")} · ${themesList}</p>` : ""}<p>${en("Counts compare available readings at decision and outcome. Changes can reflect different periods and do not establish causation.", "הספירה משווה נתונים זמינים במועד ההחלטה ובמועד התוצאה. השינויים עשויים לנבוע מהבדלי תקופות ואינם מוכיחים סיבתיות.")}</p>`, "failed-patterns") : ""}`;
  }

  function indexStudy(s) {
    if (studyIndex.has(s)) return studyIndex.get(s);
    const fields = ["company", "sector", "industry", "year", "horizon"];
    const values = Object.fromEntries(fields.map(field => [field, new Set()]));
    let notes = false;
    for (const row of s.rows) {
      for (const field of fields) if (row[field]) values[field].add(row[field]);
      notes ||= !!(row.notes || row.filing_note);
    }
    const index = { rows: [...s.rows].sort((a,b) => String(b.date).localeCompare(String(a.date))), notes,
      values: Object.fromEntries(fields.map(field => [field, [...values[field]].sort()])) };
    studyIndex.set(s, index);
    return index;
  }

  function companySuggestions(companies, query) {
    const search = query.trim().toLowerCase();
    const options = [];
    if (!search) return "";
    for (const company of companies) {
      if (!company.toLowerCase().includes(search)) continue;
      options.push(`<option value="${esc(company)}"></option>`);
      if (options.length === 12) break;
    }
    return options.join("");
  }

  function forecasts() {
    const s = matched(), filters = view.filters;
    const index = indexStudy(s), large = index.values.company.length > 500;
    const controls = ["company","sector","industry","year","horizon","result"].map(field => {
      if (field === "company" && large) return `<form class="om-company-search">
        <label>${fieldLabel(field)}<input type="search" value="${esc(filters.company || "")}" list="omCompanySuggestions" data-om-select="company"></label>
        <datalist id="omCompanySuggestions">${companySuggestions(index.values.company,filters.company || "")}</datalist>
        <button type="submit" class="secondary">${en("Apply", "החלה")}</button></form>`;
      const values = index.values[field];
      const options = field === "result" ? Object.entries(outcomes()) : values.map(v => [v,fieldValue(field,v)]);
      return select(field, fieldLabel(field), [["",en("All", "הכול")], ...options], filters[field] || "");
    });
    if (index.notes) controls.push(select("notes",en("Case notes","הערות מחקר"),[["",en("All","הכול")],["yes",en("Documented examples","מקרים מתועדים")]],filters.notes || ""));
    const activeFilters = Object.entries(filters).filter(([,v]) => v);
    const companyQuery = filters.company?.toLowerCase();
    const rows = index.rows.filter(row => activeFilters.every(([k, v]) => {
      if (k === "notes") return !!(row.notes || row.filing_note);
      if (k === "company" && large) return (row.company || "").toLowerCase().includes(companyQuery);
      if (k !== "result") return String(row[k]) === v;
      if (v === "ungraded") return !graded(row);
      return graded(row) && (v === "graded" || (v === "hit") === correct(row));
    }));
    const maxPage = Math.max(0,Math.ceil(rows.length/pageSize)-1);
    view.page = Math.min(view.page,maxPage);
    const start = view.page*pageSize;
    const entries = rows.slice(start,start+pageSize).map(r => {
      const result = graded(r) ? outcomes()[correct(r) ? "hit" : "miss"] : reason(r.reason);
      return disclosure(`<span class="om-row"><strong>${text(r.company || r.issuer)}</strong>${s.kind === "historical" ? numYear(r.year) : day(r.date)}
        <span>${en("Predicted", "חזוי")} · ${value(r.models[view.model])}</span><span>${en("Actual", "בפועל")} · ${value(r.actual)}</span>
        <span>${result}</span></span>`,rowDetails(r), visibleRowKey(r));
    });
    return `<div class="om-filters om-forecast-filters">${controls.join("")}${button(en("Clear filters", "ניקוי מסננים"), "clear")}</div>
      <p>${en("These filters change only the details below. Open a forecast to see other models, dates and evidence.", "המסננים משנים את הפירוט להלן בלבד. פתחו תחזית כדי לעיין במודלים האחרים, בתאריכים ובמקורות.")}</p>
      ${breakdown(rows,s.objective === "C")}
      <section class="om-box"><div class="om-line"><h4 tabindex="0" id="omResults">${model(view.model)} · ${en("Forecast history", "היסטוריית תחזיות")}</h4>
        ${maxPage ? `<div class="om-pager">${button(en("Previous", "הקודם"),"page",view.page-1,view.page ? "" : "disabled")} <span aria-label="${en("Page", "עמוד")} ${view.page+1} / ${maxPage+1}">${count(view.page+1,maxPage+1)}</span> ${button(en("Next", "הבא"),"page",view.page+1,view.page < maxPage ? "" : "disabled")}</div>` : ""}</div>
        ${entries.join("") || empty(s.rows.length ? en("No forecasts match these filters. Clear filters to see more.", "אין תחזיות שתואמות את המסננים. נקו את המסננים להצגת תוצאות נוספות.") : en("No forecasts have been recorded for this study.", "טרם נרשמו תחזיות למחקר זה."))}</section>`;
  }

  function studyControls() {
    const s = matched();
    const studies = snapshot.studies.map(a => [a.key, kind(a.kind) + " · " + studyLabel(a)]);
    const intro = s.kind === "historical" ? en("These are historical reconstructions. They contribute no prospective results.", "אלו שחזורים היסטוריים. הם אינם מוסיפים תוצאות לאימות קדימה.") :
      s.kind === "shadow" ? en("Only shadow forecasts frozen at issuance are compared.", "נכללות רק תחזיות מקבילות שקובעו במועד יצירת התחזית.") :
      en("Annual v6 uses only eligible first observations. The neutral rule is a fixed benchmark.", "מודל v6 השנתי משתמש רק בתצפיות ראשונות כשירות. תחזית ניטרלית היא בסיס השוואה קבוע.");
    const caveat = s.objective === "A" ? en("Days to filing measure publication lag. Actionable information may have appeared earlier.", "מספר הימים עד להגשה מודד את הזמן עד לפרסום. ייתכן שמידע שימושי הופיע קודם.") :
      ["q1","annual","long"].includes(s.key) ? en("v6 is shown as a comparator outside its original forecast horizon.", "מודל v6 מוצג להשוואה מחוץ לטווח התחזית המקורי שלו.") : "";
    const archiveNote = s.kind === "historical" && ["D","E"].includes(s.objective) ? en("The archive retains original tags and grades. Some sales tags cover only part of revenue.", "הארכיון שומר על התגיות והציונים המקוריים. חלק מתגיות המכירות מכסות רק חלק מההכנסות.") : "";
    return `<div class="om-filters om-study">${select("study",en("Study", "מחקר"),studies,s.key)}
      ${select("model", en("Model", "מודל"),s.models.map(m => [m,model(m)]),view.model)}</div><p>${intro} ${caveat} ${archiveNote}</p>`;
  }

  function render() {
    if (panel.hidden) return;
    const active = document.activeElement;
    const focused = panel.contains(active) ? active : null;
    const draft = focused?.matches('input[type="search"]') ? focused.value : undefined;
    const scrollBox = panel.closest(".research-card");
    const scrollTop = scrollBox.scrollTop;
    const statusSpace = () => {
      const element = $("omStatus");
      return element ? element.getBoundingClientRect().height + parseFloat(getComputedStyle(element).marginBlockStart) : 0;
    };
    const formerStatusHeight = statusSpace();
    const detail = focused?.closest("details");
    const focusIndex = detail ? [...detail.querySelectorAll("summary,a,[tabindex]")].indexOf(focused) : -1;
    const open = new Map([...panel.querySelectorAll("details[open]")].map(item => [item.dataset.omDetail,
      [...item.querySelectorAll(".om-table")].map(box => [box.scrollLeft, box.scrollTop])]));
    const title = en("Validation and research", "אימות ומחקר");
    let body = "";
    if (snapshot) {
      const tab = view.section;
      const requiresStudy = ["rows","compare"].includes(tab);
      body = `<nav class="om-nav" aria-label="${title}">${Object.entries(sections()).map(([key,label]) =>
        button(label,"section",key,`aria-pressed="${key === tab}"`)).join("")}</nav>
        ${requiresStudy && !matched() ? empty(en("No studies available.", "אין מחקרים זמינים.")) :
          (requiresStudy ? studyControls() : "") + ({overview,compare,rows:forecasts,history,calendar})[tab]()}`;
    }
    panel.innerHTML = `<div class="om-line om-header"><h3 tabindex="0" id="outlookMonitorTitle">${title}</h3>
      <div class="om-pager">${snapshot ? `<span>${en("Snapshot date", "תאריך תמונת המצב")} ${day(snapshot.as_of)}</span>` : ""}${button(en("Return to forecasts","חזרה לתחזיות"),"back")}
        ${button(en("Refresh","רענון"),"refresh")}</div></div>
      <div id="omStatus" role="status" aria-atomic="true"></div>${body}`;
    updateStatus();
    let replacement;
    for (const item of panel.querySelectorAll("details")) {
      const key = item.dataset.omDetail;
      if (open.has(key)) {
        item.open = true;
        item.querySelectorAll(".om-table").forEach((box,i) => {
          if (open.get(key)[i]) [box.scrollLeft, box.scrollTop] = open.get(key)[i];
        });
      }
      if (focusIndex >= 0 && key === detail?.dataset.omDetail) replacement = item.querySelectorAll("summary,a,[tabindex]")[focusIndex];
    }
    if (focused && !replacement) {
      const {om, value, omSelect} = focused.dataset;
      replacement = focused.id ? $(focused.id) : [...panel.querySelectorAll("select,input,button")].find(element =>
        omSelect ? element.dataset.omSelect === omSelect : om && element.dataset.om === om && element.dataset.value === value);
    }
    if (draft !== undefined && replacement?.matches('input[type="search"]')) replacement.value = draft;
    replacement?.focus({preventScroll:true});
    scrollBox.scrollTop = scrollTop > 0 ? scrollTop - formerStatusHeight + statusSpace() : scrollTop;
  }

  function updateStatus() {
    const status = $("omStatus");
    const refreshButton = panel.querySelector('[data-om="refresh"]');
    status.textContent = loading ? (snapshot ? en("Refreshing saved evidence…", "רענון המידע השמור…") : en("Loading saved evidence…", "טעינת המידע השמור…"))
      : failure === 401 || failure === 403 ? en("Access denied. Sign in with an authorized account and retry.", "אין הרשאת צפייה. התחברו לחשבון מורשה ונסו שוב.")
      : failure ? en("Could not load validation results. Retry to load the snapshot.", "טעינת תוצאות האימות נכשלה. נסו שוב כדי לטעון את תמונת המצב.") : "";
    refreshButton.setAttribute("aria-disabled", String(!!loading));
    refreshButton.textContent = failure ? en("Retry","ניסיון חוזר") : en("Refresh","רענון");
  }

  function reset() {
    generation++;
    panel.hidden = true;
    original.hidden = false;
    panel.replaceChildren();
    snapshot = view = origin = failure = loading = null;
  }

  function chooseStudy(key) {
    view.study = key;
    view.model = matched().models[0];
    view.filters = {};
    view.page = 0;
  }

  async function refresh() {
    const serial = ++generation;
    loading = true;
    failure = null;
    if (snapshot || $("omStatus")) updateStatus();
    else render();
    try {
      const data = await api("/api/company-outlook/monitor",{cache:"no-store"});
      if (serial !== generation) return;
      const live = data.studies.find(s => s.key === "live");
      const shadow = data.studies.find(s => s.key === "shadow");
      if (shadow?.links && live) shadow.rows = shadow.links.map(([index,prior]) => {
        const row = live.rows[index];
        return {...row, models:{...row.models,prior}, version:"prior-v1"};
      });
      snapshot = data;
      if (data.studies.length && (!matched() || !matched().models.includes(view.model))) chooseStudy(data.studies.find(s => s.key === "warning")?.key || data.studies[0].key);
      loading = false;
      render();
    } catch (err) {
      if (serial !== generation) return;
      failure = err.status || true;
      loading = false;
      if (snapshot) {
        snapshot = null;
        render();
      } else updateStatus();
    }
  }

  document.querySelectorAll("[data-open-monitor]").forEach(trigger => trigger.addEventListener("click", () => {
    origin = trigger;
    view = initial();
    panel.hidden = false;
    original.hidden = true;
    panel.closest(".research-card").scrollTop = 0;
    refresh();
    $("outlookMonitorTitle").focus({preventScroll:true});
  }));
  panel.addEventListener("change", event => {
    const {dataset,value} = event.target;
    const key = dataset.omSelect;
    if (!key || !snapshot || event.target.matches('input[type="search"]')) return;
    if (key === "study") chooseStudy(value);
    else if (["objective","qa","model"].includes(key)) view[key] = value;
    else view.filters[key] = value;
    view.page = 0;
    render();
  });
  panel.addEventListener("input", event => {
    if (!event.target.matches('.om-company-search input')) return;
    $("omCompanySuggestions").innerHTML = companySuggestions(indexStudy(matched()).values.company, event.target.value);
  });
  panel.addEventListener("submit", event => {
    if (!event.target.matches(".om-company-search")) return;
    event.preventDefault();
    view.filters.company = event.target.querySelector("input").value.trim();
    view.page = 0;
    render();
    panel.querySelector('.om-company-search input').focus({preventScroll:true});
  });
  panel.addEventListener("click", event => {
    const control = event.target.closest("[data-om]");
    if (!control || control.getAttribute("aria-disabled") === "true") return;
    const {om,value} = control.dataset;
    if (om === "refresh") return refresh();
    if (om === "back") {
      const previous = origin;
      reset();
      previous?.focus({preventScroll:true});
      previous?.scrollIntoView({block:"center"});
      return;
    }
    if (om === "section") {
      if (value === "rows" && !view.seenStudy && snapshot.studies.some(s => s.key === "live")) chooseStudy("live");
      view.section = value;
      if (["rows","compare"].includes(value)) view.seenStudy = true;
    }
    if (om === "live" || om === "year") {
      view.section = "rows";
      view.seenStudy = true;
      if (om === "live") chooseStudy(value);
      if (om === "year") view.filters = {year:value,result:"graded"};
      view.page = 0;
    }
    if (om === "clear") { view.filters = {}; view.page = 0; }
    if (om === "page") view.page = Number(value);
    if (om === "model") view.model = value;
    render();
    if (om === "page" || (["live","year","section"].includes(om) && !panel.contains(document.activeElement))) {
      ($("omResults") || panel.querySelector('.om-nav [aria-pressed="true"]'))?.focus();
    }
  });
  globalThis.OutlookMonitor = {reset,render};
})();

