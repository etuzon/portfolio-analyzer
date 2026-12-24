"use strict";

const copy = {
  skip: ["Skip to research controls", "דילוג לבקרת המחקר"],
  help: ["Help", "עזרה"],
  close: ["Close", "סגירה"],
  title: ["Technical signal research", "מחקר איתותים טכניים"],
  subtitle: ["Local research using previously examined development data.", "מחקר מקומי על נתוני פיתוח שכבר נבדקו."],
  retry: ["Retry", "ניסיון חוזר"],
  loading: ["Connecting locally…", "מתחבר מקומית…"],
  online: ["Local controller connected", "הבקר המקומי מחובר"],
  offline: ["Controller unavailable", "הבקר אינו זמין"],
  offlineNotice: ["The local controller did not respond. Retry to refresh the status. Any displayed results are from the last successful refresh.", "הבקר המקומי לא הגיב. אפשר לנסות שוב כדי לרענן את המצב. התוצאות המוצגות הן מהרענון המוצלח האחרון."],
  controller: ["Research cycle", "מחזור מחקר"],
  runMode: ["Run mode", "מצב הרצה"],
  modeOne: ["One cycle", "מחזור אחד"],
  modeAuto: ["Continue automatically", "המשך אוטומטי"],
  start: ["Start research", "התחלת מחקר"],
  resume: ["Resume research", "חידוש המחקר"],
  stop: ["Stop after this cycle", "עצירה לאחר המחזור הזה"],
  stopping: ["Stop requested", "הוגשה בקשת עצירה"],
  pending: ["Sending request…", "שולח בקשה…"],
  startOk: ["Research started.", "המחקר החל."],
  resumeOk: ["Research resumed.", "המחקר חודש."],
  stopOk: ["The active cycle can finish and archive its evidence.", "המחזור הפעיל יוכל להסתיים ולשמור את הראיות בארכיון."],
  reviewOptions: ["Review settings", "הגדרות ביקורת"],
  codex: ["Request separate Codex reviews", "בקשת סקירות נפרדות באמצעות Codex"],
  codexNote: ["Optional. Codex receives the protocol and aggregate results only. The price file stays local. Usage charges may apply.", "אפשרות בחירה. ל־Codex נשלחים רק הפרוטוקול והתוצאות המצטברות. קובץ המחירים נשאר מקומי. השימוש עשוי להיות כרוך בתשלום."],
  codexUnavailable: ["Codex is unavailable in this environment. Local research and checks can still run.", "Codex אינו זמין בסביבה זו. אפשר עדיין להריץ מחקר ובדיקות מקומיים."],
  codexLocked: ["The review setting is fixed once research starts and applies on resume.", "הגדרת הביקורת נקבעת בתחילת המחקר ונשמרת גם בחידושו."],
  stage_prepare: ["Prepare", "הכנה"],
  stage_research: ["Research", "מחקר"],
  stage_model: ["Evaluate", "הערכה"],
  stage_audit: ["Independent audit", "ביקורת עצמאית"],
  stage_director: ["Director decision", "החלטת מנהל המחקר"],
  stage_archive: ["Archive", "שמירה בארכיון"],
  state_idle: ["Ready", "מוכן"],
  state_running: ["Running", "בהרצה"],
  state_stopping: ["Stopping after cycle", "עצירה בסיום המחזור"],
  state_paused: ["Paused", "מושהה"],
  state_finished: ["Finished", "הסתיים"],
  state_failed: ["Failed", "נכשל"],
  state_blocked: ["Blocked", "חסום"],
  state_loading: ["Loading", "בטעינה"],
  state_unknown: ["Status unavailable", "המצב אינו זמין"],
  idleNote: ["Choose a run mode to evaluate the next frozen hypothesis.", "בחרו מצב הרצה כדי לבדוק את ההשערה הבאה שנקבעה מראש."],
  runningNote: ["Cycle {cycle} is active. The completed record will become available in the archive.", "מחזור {cycle} פעיל. הרשומה תופיע בארכיון עם השלמתו."],
  stoppingNote: ["The active cycle will finish and save its evidence before research stops.", "המחזור הפעיל יסתיים וישמור את הראיות לפני עצירת המחקר."],
  pausedNote: ["Choose a run mode and resume when ready.", "אפשר לבחור מצב הרצה ולחדש את המחקר כשמוכנים."],
  scope: ["Study scope", "היקף המחקר"],
  dataset: ["Local price file", "קובץ מחירים מקומי"],
  dataAvailable: ["Available for offline research", "זמין למחקר מקומי"],
  dataMissing: ["File unavailable", "הקובץ אינו זמין"],
  primaryCohort: ["Primary test", "הבדיקה העיקרית"],
  primaryCohortValue: ["Gain 5 sessions after an upper alert", "עלייה כעבור 5 ימי מסחר מאיתות פריצה כלפי מעלה"],
  archivedCycles: ["Archived cycles", "מחזורים בארכיון"],
  cyclesWithoutProgress: ["Consecutive cycles without verified progress", "מחזורים רצופים ללא התקדמות מאומתת"],
  cycle: ["Cycle", "מחזור"],
  cycleLabel: ["Cycle {cycle}", "מחזור {cycle}"],
  plan: ["Frozen cycle plan", "תוכנית המחזורים שנקבעה מראש"],
  evidence: ["Matched comparisons", "השוואות על מדגם תואם"],
  evidenceNote: ["Each comparison uses the same matched alerts for every model. Lower Brier loss is better.", "כל השוואה משתמשת באותם איתותים תואמים לכל המודלים. הפסד ברייר נמוך יותר עדיף."],
  latest: ["Latest cycle", "המחזור האחרון"],
  noEvidence: ["Matched results appear here after the first cycle is archived.", "תוצאות על מדגם תואם יופיעו כאן לאחר שמירת המחזור הראשון בארכיון."],
  sample: ["Data sample", "מדגם הנתונים"],
  sample_standard: ["Standard sample", "מדגם רגיל"],
  sample_guarded: ["Sensitivity to moves over 40%", "רגישות לתנועות מעל 40%"],
  signal: ["Alert direction", "כיוון האיתות"],
  side_above: ["Upper alert · Gain", "פריצה כלפי מעלה · עלייה"],
  side_below: ["Lower alert · Rebound", "פריצה כלפי מטה · התאוששות"],
  horizon: ["Trading sessions", "ימי מסחר"],
  noCohort: ["There are no archived comparisons for this selection.", "אין השוואות בארכיון עבור הבחירה הזו."],
  starts: ["Study starts", "נקודות מוצא"],
  alerts: ["Alerts", "איתותים"],
  eligible: ["Eligible alerts", "איתותים כשירים"],
  matched: ["Matched alerts", "איתותים תואמים"],
  unmatched: ["Unmatched eligible", "כשירים ללא התאמה"],
  tickerCount: ["Tickers", "ניירות ערך"],
  blockCount: ["Time blocks", "גושי זמן"],
  observed: ["Matched gain rate", "שיעור העליות במדגם התואם"],
  lowSupport: ["Sample support is below the frozen minimum. Withhold conclusions for this cohort.", "תמיכת המדגם נמוכה מהרף שנקבע מראש. אין להסיק מסקנות מקבוצה זו."],
  metricTable: ["Model losses and paired differences", "הפסדי מודלים והפרשים בזוגות"],
  model: ["Model", "מודל"],
  brier: ["Brier loss", "הפסד ברייר"],
  gain: ["V2 gain", "שיפור של V2"],
  interval: ["95% interval", "רווח סמך 95%"],
  gainChart: ["Paired V2 gain", "שיפור של V2 בזוגות"],
  intervalNote: ["Gain is control loss minus V2 loss. Positive values favor V2. The 95% interval resamples time blocks with same-date stocks kept together.", "השיפור הוא הפסד הביקורת פחות הפסד V2. ערך חיובי מעיד על יתרון ל־V2. רווח הסמך של 95% מבוסס על דגימה חוזרת של גושי זמן השומרים מניות מאותו תאריך יחד."],
  controls_v2: ["V2 at confirmation", "V2 במועד האישור"],
  controls_v1: ["V1", "V1"],
  controls_base: ["Per-ticker frequency", "שכיחות לכל נייר ערך"],
  controls_origin: ["V2 at origin", "V2 בנקודת המוצא"],
  short_base: ["Frequency", "שכיחות"],
  short_origin: ["Origin", "נקודת המוצא"],
  calibration: ["Calibration and stability", "כיול ויציבות"],
  ece: ["Calibration error", "שגיאת כיול"],
  bias: ["Forecast minus outcome", "תחזית פחות תוצאה"],
  observedGains: ["Gains across all alerts", "עליות מכלל האיתותים"],
  matchedGains: ["Gains across matched alerts", "עליות באיתותים התואמים"],
  coverage: ["Share of eligible alerts matched", "שיעור ההתאמה מבין האיתותים הכשירים"],
  prior: ["Strongest prior control on matched alerts", "קבוצת הביקורת החזקה ביותר ממחזורים קודמים על איתותים תואמים"],
  priorText: ["Cycle {cycle} · {n} matched alerts · Gain {gain} · 95% interval {interval}", "מחזור {cycle} · {n} איתותים תואמים · שיפור {gain} · רווח סמך 95% {interval}"],
  priorEmpty: ["There are no matched alerts for comparison with earlier cycles.", "אין איתותים תואמים להשוואה עם מחזורים קודמים."],
  review: ["Cycle record", "רשומת המחזור"],
  reviewNotes: ["Original review notes", "הערות הסקירה בשפת המקור"],
  research: ["Research", "מחקר"],
  audit: ["Independent audit", "ביקורת עצמאית"],
  director: ["Director decision", "החלטת מנהל המחקר"],
  history: ["Cycle archive", "ארכיון המחזורים"],
  noHistory: ["No cycles have been archived yet.", "טרם נשמרו מחזורים בארכיון."],
  historyTable: ["Archived research cycles", "מחזורי מחקר בארכיון"],
  completed: ["Completed (UTC)", "הושלם (UTC)"],
  artifacts: ["Cycle evidence", "ראיות מהמחזור"],
  view: ["View results", "הצגת תוצאות"],
  viewCycle: ["View results for cycle {cycle}", "הצגת תוצאות עבור מחזור {cycle}"],
  download: ["Download ZIP", "הורדת ZIP"],
  downloadCycle: ["Download evidence for cycle {cycle} (ZIP)", "הורדת ראיות עבור מחזור {cycle} (ZIP)"],
  downloading: ["Preparing download…", "מכין את ההורדה…"],
  downloadReady: ["Download requested.", "ההורדה נשלחה."],
  downloadError: ["The ZIP could not be downloaded. Retry when the controller is connected.", "לא ניתן להוריד את קובץ ה־ZIP. אפשר לנסות שוב כשהבקר מחובר."],
  reproduce: ["Reproduce this cycle", "שחזור המחזור"],
  audit_passed: ["Passed", "עברה"],
  audit_blocked: ["Blocked", "חסומה"],
  action_continue: ["Continue", "המשך"],
  action_redirect: ["Redirect", "שינוי כיוון"],
  action_stop: ["Stop", "עצירה"],
  action_correct: ["Correct", "תיקון"],
  model_logistic: ["Regularized logistic model", "מודל לוגיסטי עם רגולריזציה"],
  model_logistic_technical: ["Logistic model with technical features", "מודל לוגיסטי עם מאפיינים טכניים"],
  model_logistic_breadth: ["Logistic model with breadth features", "מודל לוגיסטי עם מאפייני רוחב השוק"],
  model_random_forest: ["Random forest", "יער אקראי"],
  model_gradient_boosting: ["Gradient boosting", "בוסטינג גרדיאנטי"],
  hypothesis_logistic: ["Does a regularized linear combination of four confirmation inputs improve gain probabilities?", "האם שילוב ליניארי עם רגולריזציה של ארבעה מאפיינים במועד האישור משפר את אומדן ההסתברות לעלייה?"],
  hypothesis_random_forest: ["Can shallow bagged trees capture interactions between the same four inputs?", "האם אוסף עצים רדודים יכול לזהות קשרי גומלין בין אותם ארבעה מאפיינים?"],
  hypothesis_gradient_boosting: ["Do sequential shallow trees improve on the same four inputs?", "האם שרשרת עצים רדודים משפרת את התחזית על סמך אותם ארבעה מאפיינים?"],
  hypothesis_logistic_technical: ["Do candle shape, overnight gap and range expansion add information to the first model?", "האם צורת הנר, פער הפתיחה והתרחבות הטווח מוסיפים מידע למודל הראשון?"],
  hypothesis_logistic_breadth: ["Does lagged participation across the supplied tickers add information to the candle model?", "האם שיעור המניות שעלו במסחר הקודם מבין ניירות הערך שסופקו מוסיף מידע למודל הנרות?"],
  reason_single_cycle: ["One cycle completed. Resume to run the next scheduled test.", "מחזור אחד הושלם. ניתן לחדש כדי להריץ את הבדיקה הבאה."],
  reason_user_stop: ["Stopped at your request after archiving the active cycle.", "המחקר נעצר לפי בקשתכם לאחר שמירת המחזור הפעיל בארכיון."],
  reason_stagnation: ["Stopped after two consecutive cycles without verified progress.", "המחקר נעצר לאחר שני מחזורים רצופים ללא התקדמות מאומתת."],
  reason_cycle_limit: ["The five-cycle limit has been reached.", "המחקר הגיע למגבלה של חמישה מחזורים."],
  reason_qa_blocked: ["Independent audit identified an unresolved blocker. Review the archived evidence.", "הביקורת העצמאית זיהתה חסם פתוח. עיינו בראיות שבארכיון."],
  reason_director_stop: ["The Director stopped the campaign. Review the archived decision.", "מנהל המחקר עצר את סדרת הבדיקות. עיינו בהחלטה שבארכיון."],
  reason_improved: ["The cycle met the frozen progress criteria on the development sample.", "המחזור עמד בתנאי ההתקדמות שנקבעו מראש על מדגם הפיתוח."],
  reason_no_gain: ["The cycle did not meet the frozen progress criteria.", "המחזור לא עמד בתנאי ההתקדמות שנקבעו מראש."],
  reason_insufficient: ["There is insufficient evidence to establish progress.", "אין די ראיות כדי לבסס התקדמות."],
  reason_interrupted: ["The active run was interrupted. Check the archive before resuming.", "ההרצה הפעילה הופסקה. בדקו את הארכיון לפני החידוש."],
  reason_input_changed: ["The study input changed. Compare the local files with the frozen input record.", "נתוני הקלט השתנו. השוו את הקבצים המקומיים לרשומת הקלט שנקבעה מראש."],
  reason_missing_data: ["The local dataset is missing or unavailable.", "מערך הנתונים המקומי חסר או אינו זמין."],
  reason_model_error: ["The model runner could not complete the cycle.", "מנוע המודל לא הצליח להשלים את המחזור."],
  reason_audit_error: ["The audit could not complete. Check the research status before resuming.", "הביקורת לא הושלמה. בדקו את מצב המחקר לפני החידוש."],
  reason_codex_error: ["Codex review could not complete. Check that Codex is available before resuming.", "סקירת Codex לא הושלמה. ודאו ש־Codex זמין לפני החידוש."],
  reason_integrity: ["The local archive could not be verified. Compare it with the saved cycle evidence.", "לא ניתן לאמת את הארכיון המקומי. השוו אותו לראיות המחזור שנשמרו."],
  reason_busy: ["The controller is processing an action. Refresh its status and try again.", "הבקר מעבד פעולה. רעננו את המצב ונסו שוב."],
  reason_invalid_state: ["The requested action is unavailable in the current state.", "הפעולה המבוקשת אינה זמינה במצב הנוכחי."],
  reason_invalid_request: ["The controller could not accept the request. Refresh the page and try again.", "הבקר לא הצליח לקבל את הבקשה. רעננו את הדף ונסו שוב."],
  reason_unauthorized: ["This page's session is no longer recognized. Reload the dashboard from the local controller.", "הבקר אינו מזהה עוד את ההפעלה של הדף הזה. טענו מחדש את לוח המחקר מהבקר המקומי."],
  reason_internal: ["The controller could not complete the request. Retry and check the research status.", "הבקר לא הצליח להשלים את הבקשה. נסו שוב ובדקו את מצב המחקר."],
  reason_stale: ["Research status changed. Review the updated status before sending another action.", "מצב המחקר השתנה. בדקו את המצב המעודכן לפני שליחת פעולה נוספת."],
  reason_unknown: ["Check the current status and any archived evidence.", "בדקו את המצב הנוכחי ואת הראיות שבארכיון."],
  helpRunTitle: ["Start, stop or resume", "התחלה, עצירה וחידוש"],
  helpRun: ["Start research when the local price file is available. Run one cycle or allow the Director to continue automatically within the research limits. Stop after this cycle lets active work and archiving finish. Resume continues from the next unarchived cycle when the controller allows it.", "אפשר להתחיל במחקר כשקובץ המחירים המקומי זמין. ניתן להריץ מחזור אחד או לאפשר למנהל המחקר להמשיך אוטומטית במסגרת מגבלות המחקר. עצירה לאחר המחזור מאפשרת לסיים עבודה פעילה ולשמור את תוצאותיה. חידוש ממשיך מהמחזור הבא שטרם נשמר, כשהבקר מאפשר זאת."],
  helpReviewTitle: ["Audit and Director review", "ביקורת והחלטת מנהל המחקר"],
  helpReview: ["The cycle evaluates a frozen protocol, runs independent checks and records a Director decision. Review settings optionally request separate Codex sessions using the protocol and aggregate results. They may incur usage charges. The local price file is never sent.", "המחזור בודק פרוטוקול שנקבע מראש, מבצע בדיקות עצמאיות ומתעד החלטה של מנהל המחקר. בהגדרות הביקורת אפשר לבקש הפעלות נפרדות של Codex עם הפרוטוקול והתוצאות המצטברות. ייתכן חיוב בגין שימוש. קובץ המחירים המקומי אינו נשלח."],
  helpEvidenceTitle: ["Read the comparisons", "קריאת ההשוואות"],
  helpEvidence: ["The primary test compares the opening price on the next session after an upper alert with the closing price five sessions after the alert. Direction, horizon and the sensitivity sample change the displayed comparison. Model losses use identical matched alerts. Intervals show uncertainty in Brier loss differences. Future performance requires unseen observations.", "הבדיקה העיקרית משווה את שער הפתיחה ביום המסחר הבא לאחר איתות פריצה כלפי מעלה לשער הסגירה חמישה ימי מסחר לאחר האיתות. בחירת הכיוון, מספר הימים ומדגם הרגישות משנה את ההשוואה המוצגת. הפסדי המודלים מחושבים על אותם איתותים תואמים. רווחי הסמך מציגים אי־ודאות בהפרשי הפסד ברייר. בדיקת ביצועים עתידיים מחייבת תצפיות שטרם נבדקו."],
  helpArchiveTitle: ["Browse and reproduce a cycle", "עיון במחזור ושחזורו"],
  helpArchive: ["Select a cycle or open its results from the archive. Download its ZIP for the protocol, dated predictions and outcomes, calibration and stability details, exclusions, audit, decision and reproduction command. Completed dates are shown in UTC.", "בחרו מחזור או פתחו את תוצאותיו מהארכיון. הורידו את קובץ ה־ZIP שלו לקבלת הפרוטוקול, תחזיות ותוצאות מתוארכות, פרטי כיול ויציבות, החרגות, ביקורת, החלטה ופקודת שחזור. מועדי ההשלמה מוצגים לפי UTC."],
  helpRecoverTitle: ["Recover the local connection", "שחזור החיבור המקומי"],
  helpRecover: ["The dashboard refreshes while research runs. If the controller disconnects, the last results stay visible and actions pause. Retry after restoring the local controller. Inspect the audit and Director decision before resuming a stopped run.", "לוח המחקר מתרענן במהלך ההרצה. אם החיבור לבקר אובד, התוצאות האחרונות נותרות גלויות והפעולות מושהות. נסו שוב לאחר שחזור הבקר המקומי. עיינו בביקורת ובהחלטת מנהל המחקר לפני חידוש הרצה שנעצרה."]
};

const $ = id => document.getElementById(id);
const token = document.querySelector('meta[name="token"]').content;
let lang = "en";
try { lang = localStorage.getItem("f014-v2-locale") === "he" ? "he" : "en"; } catch {}
let status = null;
let connected = false;
let refreshing = false;
let actionPending = false;
let actionRevision = 0;
let timer;
let archivedKey;
let planKey;
let viewedCycle = "latest";
let modeEdited = false;
let savedNotice = "";
let savedFeedback = "";
let connectionFault = false;

function t(key, values = {}) {
  return (copy[key]?.[lang === "he" ? 1 : 0] ?? "—")
    .replace(/\{(\w+)\}/g, (_, name) => String(values[name] ?? "—"));
}

function update(node, value) {
  if (node.textContent !== value) node.textContent = value;
}

function reason(code) {
  if (!code) return "";
  return t(copy[`reason_${code}`] ? `reason_${code}` : "reason_unknown");
}

function setMessage(id, key) {
  if (id === "notice") savedNotice = key;
  else savedFeedback = key;
  update($(id), key ? t(key) : "");
  if (id === "notice") $(id).hidden = !key;
}

const countFormat = new Intl.NumberFormat("en-GB");
const metricFormat = new Intl.NumberFormat("en-GB", { minimumFractionDigits: 4, maximumFractionDigits: 4 });
const signFormat = new Intl.NumberFormat("en-GB", { minimumFractionDigits: 4, maximumFractionDigits: 4, signDisplay: "exceptZero" });
const smallSignFormat = new Intl.NumberFormat("en-GB", { minimumFractionDigits: 6, maximumFractionDigits: 6, signDisplay: "exceptZero" });
const percentFormat = new Intl.NumberFormat("en-GB", { style: "percent", maximumFractionDigits: 1 });
const dateFormat = new Intl.DateTimeFormat("en-GB", { day: "2-digit", month: "2-digit", year: "numeric", timeZone: "UTC" });
const num = value => Number.isFinite(value) ? countFormat.format(value) : "—";
const metric = value => Number.isFinite(value) ? metricFormat.format(value) : "—";
function signed(value) {
  if (!Number.isFinite(value)) return "—";
  if (value !== 0 && Math.abs(value) < 0.0000005) return value.toExponential(2);
  return (value !== 0 && Math.abs(value) < 0.00005 ? smallSignFormat : signFormat).format(value);
}
const pct = value => Number.isFinite(value) ? percentFormat.format(value) : "—";

function interval(lo, hi) {
  return Number.isFinite(lo) && Number.isFinite(hi) ? `[${signed(lo)}, ${signed(hi)}]` : "—";
}

function date(value) {
  const parsed = new Date(value ?? "");
  return Number.isFinite(parsed.getTime()) ? dateFormat.format(parsed) : "—";
}

function element(tag, value, attributes = {}) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  for (const [key, val] of Object.entries(attributes)) node.setAttribute(key, val);
  return node;
}

const isolated = value => element("bdi", value, { dir: "ltr" });

function badge(text, tone) {
  return element("span", text, { class: "badge", "data-tone": tone });
}

function renderController() {
  const stepNames = ["prepare", "research", "model", "audit", "director", "archive"];
  const state = status?.state || (connectionFault ? "unknown" : "loading");
  const active = state === "running" || state === "stopping";
  const stepIndex = stepNames.indexOf(status?.stage);
  const complete = state === "finished" && status?.cycles.length > 0;
  update($("connection-text"), t(connected ? "online" : connectionFault ? "offline" : "loading"));
  $("connection-dot").dataset.tone = connected ? "ok" : connectionFault ? "warning" : "";
  $("retry").hidden = !connectionFault;
  $("retry").disabled = refreshing;
  update($("run-status"), t(`state_${state}`));
  $("run-status").dataset.tone = ["running", "finished", "idle"].includes(state) ? "ok" :
    ["failed", "blocked", "paused", "stopping"].includes(state) ? "warning" : "";
  const explanations = { idle: "idleNote", running: "runningNote", stopping: "stoppingNote", paused: "pausedNote" };
  update($("run-explanation"), reason(status?.reason) ||
    (explanations[state] ? t(explanations[state], { cycle: num(status?.active_cycle) }) : ""));
  for (const [index, step] of Array.from($("steps").children).entries()) {
    if (active && index === stepIndex) step.setAttribute("aria-current", "step");
    else step.removeAttribute("aria-current");
    step.toggleAttribute("data-done", complete || (active && stepIndex > index));
  }
  update($("phase-announcement"), active && stepIndex >= 0 ?
    `${t("cycleLabel", { cycle: num(status.active_cycle) })} · ${t(`stage_${stepNames[stepIndex]}`)}` : "");

  const selectable = connected && !actionPending && (status?.can_start || status?.can_resume);
  $("controls").disabled = !selectable;
  const codexLocked = !!status && status.state !== "idle";
  $("codex").disabled = !selectable || codexLocked || !status?.codex_available;
  if (codexLocked) $("codex").checked = !!status.codex;
  $("codex-note").textContent = t(codexLocked ? "codexLocked" :
    status && !status.codex_available ? "codexUnavailable" : "codexNote");

  let action = "start";
  if (state === "stopping") action = "stopping";
  else if (active) action = "stop";
  else if (status?.can_resume || ["paused", "failed", "blocked", "finished"].includes(state)) action = "resume";
  const enabled = { start: status?.can_start, resume: status?.can_resume, stop: status?.can_stop };
  const button = $("run-action");
  button.dataset.action = action;
  button.disabled = !connected || !status;
  button.setAttribute("aria-disabled", String(button.disabled || actionPending || !enabled[action]));
  update(button, t(actionPending ? "pending" : action));

  update($("dataset"), status?.dataset?.name || "—");
  update($("dataset-state"), status?.dataset ? t(status.dataset.available ? "dataAvailable" : "dataMissing") : "");
  update($("cycle-count"), status ? `${num(status.cycles.length)} / 5` : "—");
  update($("stagnation"), status ? `${num(status.stagnation)} / 2` : "—");

  const nextPlanKey = JSON.stringify([lang, status?.plans]);
  if (planKey !== nextPlanKey) {
    planKey = nextPlanKey;
    const plans = status?.plans || [];
    $("plan").hidden = !plans.length;
    $("plan-content").replaceChildren(...plans.map(plan => {
      const item = element("p", undefined, { class: "muted" });
      item.append(element("strong", `${t("cycleLabel", { cycle: num(plan.cycle) })} · ${t(`model_${plan.model}`)}`));
      if (plan.hypothesis) {
        const code = `hypothesis_${plan.model}`;
        item.append(element("br"), element("span", lang === "he" && copy[code] ? t(code) : plan.hypothesis));
      }
      return item;
    }));
  }
}

function createTable(caption, headers) {
  const table = element("table", undefined, { role: "table" });
  table.append(element("caption", t(caption), { class: "sr" }));
  const tr = element("tr", undefined, { role: "row" });
  for (const header of headers) tr.append(element("th", t(header), { scope: "col", role: "columnheader" }));
  const thead = element("thead", undefined, { role: "rowgroup" });
  thead.append(tr);
  const body = element("tbody", undefined, { role: "rowgroup" });
  table.append(thead, body);
  const scroll = element("div", undefined, { class: "table-scroll", tabindex: "0", role: "region", "aria-label": t(caption) });
  scroll.append(table);
  return { scroll, body };
}

function addRow(body, label, entries) {
  const row = element("tr");
  row.append(element("th", label, { scope: "row" }));
  entries.forEach(entry => {
    const td = element("td", undefined, { class: "number" });
    td.append(typeof entry === "string" ? isolated(entry) : entry);
    row.append(td);
  });
  body.append(row);
}

const comparisons = [
  { name: "controls_v1", short: "controls_v1", loss: "v1_brier", gain: "gain_vs_v1" },
  { name: "controls_base", short: "short_base", loss: "base_brier", gain: "gain_vs_base" },
  { name: "controls_origin", short: "short_origin", loss: "origin_model_brier", gain: "gain_vs_origin_model" }
];

function lossTable(cell) {
  const { scroll, body } = createTable("metricTable", ["model", "brier", "gain", "interval"]);
  addRow(body, t("controls_v2"), [metric(cell.v2_brier), "—", "—"]);
  for (const { name, loss, gain } of comparisons) {
    addRow(body, t(name), [metric(cell[loss]), signed(cell[gain]), interval(cell[`${gain}_lo`], cell[`${gain}_hi`])]);
  }
  return scroll;
}

function gainPlot(cell) {
  const rows = comparisons.map(({ short, gain }) =>
    [short, cell[gain], cell[`${gain}_lo`], cell[`${gain}_hi`]])
    .filter(([, ...numbers]) => numbers.every(Number.isFinite));
  if (!rows.length) return null;

  const max = Math.max(0.001, ...rows.flatMap(([, ...values]) => values.map(Math.abs)));
  const step = 10 ** Math.floor(Math.log10(max));
  const bound = Math.ceil(max / step) * step;
  const position = value => `${50 + 47 * value / bound}%`;
  const figure = element("figure", undefined, { "aria-hidden": "true" });
  figure.append(element("figcaption", t("gainChart"), { class: "figure-caption" }));
  const chart = element("div", undefined, { class: "chart" });
  for (const [short, gain, lo, hi] of rows) {
    const plot = element("div", undefined, { class: "plot" });
    plot.style.setProperty("--low", position(lo));
    plot.style.setProperty("--high", position(hi));
    plot.style.setProperty("--value", position(gain));
    plot.append(element("span", undefined, { class: "range" }), element("span", undefined, { class: "point" }));
    chart.append(element("span", t(short)), plot);
  }
  const axis = element("div", undefined, { class: "axis" });
  axis.append(element("span", signed(-bound)), element("span", "0"), element("span", signed(bound)));
  chart.append(axis);
  figure.append(chart);
  return figure;
}

function selected() {
  const cycles = status?.cycles || [];
  return viewedCycle === "latest" ? cycles.at(-1) :
    cycles.find(item => item.cycle === Number(viewedCycle));
}

function countBoxes(cell) {
  const unmatched = Number.isFinite(cell.eligible) && Number.isFinite(cell.matched) ? cell.eligible - cell.matched : null;
  const data = [
    ["starts", num(cell.starts)], ["alerts", num(cell.alerts)], ["eligible", num(cell.eligible)],
    ["matched", num(cell.matched)], ["unmatched", num(unmatched)], ["observed", pct(cell.observed)]
  ];
  return data.map(([label, value]) => {
    const item = element("div");
    const dd = element("dd");
    dd.append(isolated(value));
    item.append(element("dt", t(label)), dd);
    return item;
  });
}

function renderCohort() {
  const record = selected();
  const run = $("sample").value;
  const side = $("side").value;
  const sessions = Number($("horizon").value);
  const cell = record?.metrics?.find(item =>
    item.run === run && item.side === side && Number(item.sessions) === sessions);
  $("evidence-content").hidden = !record;
  $("evidence-empty").hidden = !!record;
  $("cohort").hidden = !cell;
  $("cohort-empty").hidden = !!cell;
  if (cell) {
    $("counts").replaceChildren(...countBoxes(cell));
    $("support-note").hidden = cell.supported !== false;
    update($("support-note"), t("lowSupport"));
    $("comparison-table").replaceChildren(lossTable(cell));
    const plot = gainPlot(cell);
    $("interval-figure").replaceChildren(...(plot ? [plot] : []));
    $("interval-figure").hidden = !plot;
    $("metric-content").classList.toggle("without-plot", !plot);
    $("interval-note").hidden = !plot;
    const info = [
      ["ece", pct(cell.v2_ece)], ["bias", pct(cell.v2_bias)], ["observedGains", num(cell.gains)],
      ["matchedGains", num(cell.matched_gains)], ["coverage", pct(cell.coverage)],
      ["tickerCount", num(cell.tickers)], ["blockCount", num(cell.blocks)]
    ];
    let diagnostics = $("diagnostics");
    if (!diagnostics) {
      diagnostics = element("details", undefined, { id: "diagnostics" });
      diagnostics.append(element("summary"), element("dl", undefined, { class: "diagnostics-list" }));
      $("cohort").append(diagnostics);
    }
    update(diagnostics.firstElementChild, t("calibration"));
    diagnostics.lastElementChild.replaceChildren(...info.map(([key, value]) => {
      const item = element("div");
      const dd = element("dd");
      dd.append(isolated(value));
      item.append(element("dt", t(key)), dd);
      return item;
    }));
  }
  const prior = record?.prior;
  $("previous-comparison").hidden = !prior || run !== "standard" || side !== "above" || sessions !== 5;
  if (prior) {
    const explanation = prior.cycle === null ? t("priorEmpty") : t("priorText", {
      cycle: num(prior.cycle), n: num(prior.n), gain: `\u2066${signed(prior.gain)}\u2069`,
      interval: `\u2066${interval(prior.lo, prior.hi)}\u2069`
    });
    $("previous-comparison").replaceChildren(element("h3", t("prior")), element("p", explanation, { class: "muted" }));
  }
}

function reviewBlock(record) {
  const heading = element("div", undefined, { class: "split review-heading" });
  const download = downloadButton(record.cycle);
  heading.append(element("h3", t("review")), download);
  const grid = element("div", undefined, { class: "review-grid" });
  const panels = [
    ["research", t(`model_${record.model}`), record.notes?.research],
    ["audit", t(`audit_${record.audit}`), record.notes?.qa],
    ["director", t(`action_${record.action}`), record.notes?.director]
  ];
  for (const [label, value, notes] of panels) {
    const panel = element("div", undefined, { class: "review-item" });
    panel.append(element("h3", t(label)), element("p", value));
    if (typeof notes === "string" && notes) {
      panel.append(element("details", undefined, { class: "role-notes" }));
      panel.lastElementChild.append(element("summary", t("reviewNotes")), element("p", notes, { dir: "auto" }));
    }
    if (label === "director" && record.reason) panel.append(element("p", reason(record.reason), { class: "muted" }));
    grid.append(panel);
  }
  $("review").replaceChildren(heading, grid);
  if (record.command) {
    const details = element("details");
    details.append(element("summary", t("reproduce")));
    details.append(element("code", record.command, { class: "reproduce", dir: "ltr" }));
    $("review").append(details);
  }
}

function downloadButton(cycle) {
  const button = element("button", t("download"), {
    type: "button", class: "download", "data-cycle": cycle,
    "aria-label": t("downloadCycle", { cycle: num(cycle) })
  });
  button.disabled = !connected;
  button.addEventListener("click", () => downloadCycle(cycle, button));
  return button;
}

function renderHistory() {
  const cycles = (status?.cycles || []).slice().reverse();
  $("history-empty").hidden = !!cycles.length;
  const pick = $("cycle-pick");
  pick.replaceChildren(new Option(t("latest"), "latest"));
  for (const item of cycles) pick.append(new Option(t("cycleLabel", { cycle: num(item.cycle) }), item.cycle));
  if (viewedCycle !== "latest" && !selected()) viewedCycle = "latest";
  pick.value = viewedCycle;
  pick.disabled = !cycles.length;
  if (!cycles.length) {
    $("history-table").replaceChildren();
    return;
  }

  const { scroll, body } = createTable("historyTable", ["cycle", "completed", "model", "audit", "director", "artifacts"]);
  function cell(label, value) {
    const item = element("td", undefined, { role: "cell" });
    item.append(element("span", t(label), { class: "mobile-field", "aria-hidden": "true" }), value);
    return item;
  }
  for (const item of cycles) {
    const row = element("tr", undefined, { role: "row" });
    const view = element("button", t("view"), {
      type: "button", class: "history-button", "data-view-cycle": item.cycle,
      "aria-label": t("viewCycle", { cycle: num(item.cycle) }), "aria-pressed": "false"
    });
    view.addEventListener("click", () => {
      viewedCycle = String(item.cycle);
      pick.value = viewedCycle;
      showSelected();
      const heading = $("evidence-title");
      heading.setAttribute("tabindex", "-1");
      heading.focus();
    });
    const evidence = element("td", undefined, { role: "cell" });
    evidence.append(view, downloadButton(item.cycle));
    const cycleName = element("th", undefined, { scope: "row", role: "rowheader" });
    cycleName.append(element("span", t("cycle"), { class: "mobile-field", "aria-hidden": "true" }), isolated(num(item.cycle)));
    row.append(cycleName, cell("completed", isolated(date(item.completed))),
      cell("model", element("span", t(`model_${item.model}`))),
      cell("audit", badge(t(`audit_${item.audit}`), item.audit === "passed" ? "ok" : "warning")),
      cell("director", element("span", t(`action_${item.action}`))), evidence);
    body.append(row);
  }
  $("history-table").replaceChildren(scroll);
}

function showSelected() {
  renderCohort();
  const record = selected();
  $("review").dataset.record = JSON.stringify([lang, record]);
  if (record) reviewBlock(record);
  else $("review").replaceChildren();
  updateSelectedButtons();
}

function updateSelectedButtons() {
  const record = selected();
  document.querySelectorAll("[data-view-cycle]").forEach(button =>
    button.setAttribute("aria-pressed", String(Number(button.dataset.viewCycle) === record?.cycle)));
}

function render(all = false) {
  if (all) {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "he" ? "rtl" : "ltr";
    document.title = `F-014 V2 · ${t("title")}`;
    $("locale").lang = lang === "he" ? "en" : "he";
    $("locale").dir = lang === "he" ? "ltr" : "rtl";
    update($("locale"), lang === "he" ? "English" : "עברית");
    document.querySelectorAll("[data-text]").forEach(node => update(node, t(node.dataset.text)));
    setMessage("notice", savedNotice);
    setMessage("feedback", savedFeedback);
  }
  renderController();
  const nextKey = JSON.stringify([lang, status?.cycles]);
  if (archivedKey !== nextKey) {
    const oldRecord = $("review").dataset.record;
    const newRecord = JSON.stringify([lang, selected()]);
    const history = $("history-table");
    const active = document.activeElement;
    const focusCycle = history.contains(active) && (active.dataset.viewCycle || active.dataset.cycle);
    const focusSelector = active?.dataset?.viewCycle ? "[data-view-cycle]" : "[data-cycle]";
    const oldScroll = history.firstElementChild?.scrollLeft ?? 0;
    archivedKey = nextKey;
    renderHistory();
    if (oldRecord !== newRecord) showSelected();
    else updateSelectedButtons();
    if (history.firstElementChild) history.firstElementChild.scrollLeft = oldScroll;
    if (focusCycle) {
      Array.from(history.querySelectorAll(focusSelector)).find(node =>
        (node.dataset.viewCycle || node.dataset.cycle) === focusCycle)?.focus({ preventScroll: true });
    } else if (active?.classList.contains("table-scroll") && !active.isConnected) {
      history.firstElementChild?.focus({ preventScroll: true });
    }
  }
  for (const button of document.querySelectorAll("button.download[data-cycle]")) {
    button.disabled = !connected || button.hasAttribute("data-pending");
  }
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    cache: "no-store",
    signal: AbortSignal.timeout(9000),
    ...options,
    headers: { "X-Research-Token": token, ...options.headers }
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(error.error || "internal");
  }
  return response;
}

function acceptStatus(next) {
  if (!next || typeof next.state !== "string" || !Array.isArray(next.cycles)) throw new Error("internal");
  if (!modeEdited || next.state === "running" || next.state === "stopping") {
    document.querySelector(`input[name="mode"][value="${next.auto === false ? "one" : "auto"}"]`).checked = true;
  }
  status = next;
  connected = true;
  if (connectionFault) setMessage("notice", "");
  connectionFault = false;
}

async function refresh() {
  if (refreshing || actionPending) return;
  clearTimeout(timer);
  refreshing = true;
  const revision = actionRevision;
  $("retry").disabled = true;
  try {
    const next = await (await api("/api/status")).json();
    if (revision === actionRevision) {
      const previousState = status?.state;
      acceptStatus(next);
      if (previousState !== status.state && savedFeedback) setMessage("feedback", "");
    }
  } catch (error) {
    if (revision === actionRevision) {
      connected = false;
      connectionFault = true;
      setMessage("notice", error.message === "unauthorized" ? "reason_unauthorized" : "offlineNotice");
    }
  } finally {
    refreshing = false;
    render();
    if (!actionPending && revision === actionRevision) {
      timer = setTimeout(refresh, ["running", "stopping"].includes(status?.state) ? 1350 : 4000);
    }
  }
}

async function act() {
  const button = $("run-action");
  const action = button.dataset.action;
  if (button.getAttribute("aria-disabled") === "true" || !["start", "resume", "stop"].includes(action)) return;
  clearTimeout(timer);
  actionRevision++;
  actionPending = true;
  setMessage("feedback", "");
  setMessage("notice", "");
  render();
  try {
    const body = { revision: status.revision };
    if (action !== "stop") {
      body.auto = document.querySelector('input[name="mode"]:checked').value === "auto";
      body.codex = $("codex").checked;
    }
    const response = await api(`/api/${action}`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body)
    });
    const payload = await response.json();
    if (payload.error) throw new Error(payload.error);
    modeEdited = false;
    acceptStatus(payload);
    setMessage("feedback", `${action}Ok`);
  } catch (error) {
    const key = `reason_${error.message}`;
    setMessage("notice", Object.hasOwn(copy, key) ? key : "reason_internal");
  } finally {
    actionPending = false;
    render();
    const waitForRefresh = () => {
      if (refreshing) timer = setTimeout(waitForRefresh, 250);
      else refresh();
    };
    timer = setTimeout(waitForRefresh, 850);
  }
}

async function downloadCycle(cycle, button) {
  button.setAttribute("data-pending", "");
  button.disabled = true;
  update(button, t("downloading"));
  try {
    const response = await api(`/api/cycles/${cycle}.zip`);
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = element("a", undefined, { href: url, download: `f014-v2-cycle-${cycle}.zip` });
    document.body.append(anchor);
    anchor.click();
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
    setMessage("feedback", "downloadReady");
  } catch {
    setMessage("notice", "downloadError");
  } finally {
    button.removeAttribute("data-pending");
    button.disabled = !connected;
    update(button, t("download"));
    if (button.isConnected && document.activeElement === document.body && connected) button.focus();
  }
}

$("locale").addEventListener("click", () => {
  lang = lang === "he" ? "en" : "he";
  try { localStorage.setItem("f014-v2-locale", lang); } catch {}
  render(true);
});
$("help-open").addEventListener("click", () => $("help-dialog").showModal());
$("help-close").addEventListener("click", () => $("help-dialog").close());
$("help-dialog").addEventListener("close", () => {
  if (document.activeElement === document.body) $("help-open").focus();
});
$("retry").addEventListener("click", refresh);
$("controls").addEventListener("change", () => { modeEdited = true; });
$("run-action").addEventListener("click", act);
$("cycle-pick").addEventListener("change", event => {
  viewedCycle = event.target.value;
  showSelected();
});
for (const id of ["sample", "side", "horizon"]) $(id).addEventListener("change", renderCohort);
render(true);
refresh();
