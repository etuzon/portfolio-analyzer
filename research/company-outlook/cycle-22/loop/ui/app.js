"use strict";

// Keep labels local. Prompts and research written by the user and agents stay in their original language.
const messages = {
  skip: ["Skip to research controls", "מעבר לניהול המחקר"],
  brand: ["Company Outlook", "תחזית לחברה"],
  title: ["Research loop", "מחקר במחזורים"],
  help: ["Help", "עזרה"],
  backlog_conflict: ["The local journal does not match BACKLOG.md. Restore the matching research journal before starting or resuming.", "יומן המחקר המקומי אינו תואם לקובץ BACKLOG.md. יש לשחזר את היומן המתאים לפני הפעלת המחקר או חידושו."],
  backlogPending: ["Cycle saved. BACKLOG.md could not be updated. Check the journal history, file permissions and the F-011 and F-012 markers. The next status check will retry.", "המחזור נשמר, אך עדכון הקובץ BACKLOG.md נכשל. יש לבדוק את היסטוריית היומן, את הרשאות הקובץ ואת הסימונים של F-011 ושל F-012. בבדיקת המצב הבאה יתבצע ניסיון נוסף."],
  howCompare: ["In a cycle that passed QA, check what changed and how results compare on the same cases for each objective. Earlier archives may lack paired results.", "במחזור שעבר בקרה אפשר לראות מה השתנה ולהשוות תוצאות על אותם מקרים לכל יעד. במחזורים קודמים ייתכן שחסרים נתוני השוואה."],
  review_stop: ["QA recommends stopping. Review the evidence before resuming.", "הבקרה ממליצה לעצור. יש לבחון את הראיות לפני חידוש המחקר."],
  review_redirect: ["QA recommends a different approach. Review the next question before resuming.", "הבקרה ממליצה לשנות כיוון. יש לבדוק את השאלה הבאה לפני חידוש המחקר."],
  cycleChange: ["What changed", "מה השתנה"],
  stopWhen: ["When to stop", "מתי לעצור"],
  improved: ["Improved", "שיפור"],
  regressed: ["Worse", "הרעה"],
  unchanged: ["Unchanged", "ללא שינוי"],
  mixed: ["Mixed results", "תוצאות מעורבות"],
  not_comparable: ["No comparable evidence", "אין ראיות בנות השוואה"],
  pairs: ["Matched cases", "מקרים תואמים"],
  advice_continue: ["Continue testing", "המשך הבדיקה"],
  advice_redirect: ["Change direction", "שינוי כיוון"],
  advice_stop: ["Stop this investigation", "עצירת הבדיקה"],
  howBacklog: ["With the default journal, each saved cycle updates F-011 and F-012 in BACKLOG.md with the completed cycle, QA verdict and Director’s recommendation. A failed update retries on the next status check. If the recorded archive is missing, restore the matching journal to enable Start and Resume.", "כשמשתמשים ביומן ברירת המחדל, שמירת כל מחזור מעדכנת את מספר המחזור שהסתיים, את תוצאת הבקרה ואת המלצת מנהל המחקר ברשומות F-011 ו־F-012 בקובץ BACKLOG.md. אם העדכון נכשל, בדיקת המצב הבאה תנסה שוב. אם המחזור המתועד חסר, יש לשחזר את היומן המתאים כדי להתחיל את המחקר או לחדש אותו."],
  close: ["Close", "סגירה"],
  retry: ["Retry", "ניסיון נוסף"],
  connecting: ["Connecting…", "מתבצעת התחברות…"],
  connected: ["Connected locally", "יש חיבור לשרת המקומי"],
  offline: ["Connection lost · data may be stale", "החיבור נותק · ייתכן שהנתונים לא עדכניים"],
  cycle: ["Cycle", "מחזור"],
  upcoming: ["Next cycle", "המחזור הבא"],
  start: ["Start research", "התחלת המחקר"],
  stop: ["Stop after current cycle", "עצירה בתום המחזור הנוכחי"],
  campaign_paused: ["Campaign cycle archived. Review the Director’s decision and pause reason before any separately authorized CLI action.", "מחזור המחקר נשמר בארכיון. לפני פעולה נוספת בשורת הפקודה יש לבדוק את החלטת מנהל המחקר ואת סיבת ההשהיה ולקבל הרשאה מתאימה."],
  campaignLock: ["The campaign keeps its original settings and budget on retry.", "בניסיון חוזר נשמרות ההגדרות ומכסת ההפעלה המקוריות של סדרת המחקר."],
  howCampaign: ["For Cycles 28–30, Resume retries an unfinished stage with the same settings and budget. After each archive, the controller pauses for review. This campaign ends by Cycle 30.", "במחזורים 28–30 אפשר לחדש שלב שלא הושלם עם אותן הגדרות ומכסת הפעלה. לאחר שמירת כל מחזור המחקר מושהה לבדיקה. הסדרה מסתיימת לכל המאוחר במחזור 30."],
  resume: ["Resume", "המשך המחקר"],
  requested: ["Stop requested", "בקשת העצירה נשמרה"],
  sending: ["Sending…", "מתבצעת שליחה…"],
  idle: ["Ready to start", "מוכן להפעלה"],
  starting: ["Starting", "בהפעלה"],
  running: ["Running", "המחקר מתבצע"],
  stopping: ["Finishing this cycle", "המחזור הנוכחי יסתיים כרגיל"],
  stopped: ["Stopped", "נעצר"],
  paused: ["Paused", "מושהה"],
  failed: ["Failed", "נכשל"],
  interrupted: ["Interrupted", "נקטע"],
  complete: ["Complete", "הושלם"],
  notReady: ["Setup needed", "נדרשת הגדרה"],
  preparing: ["Prepare", "הכנה"],
  research: ["Research", "מחקר"],
  qa: ["Independent QA", "בקרה עצמאית"],
  director: ["Research Director", "מנהל המחקר"],
  strategy: ["Next prompt", "ההנחיה הבאה"],
  decision_continue: ["Continue", "המשך"],
  decision_correct: ["Correct the report", "תיקון הדוח"],
  decision_redirect: ["Change direction", "שינוי כיוון"],
  decision_abandon: ["Drop the hypothesis", "ויתור על ההשערה"],
  director_escalate: ["The Research Director paused the session for your review.", "מנהל המחקר השהה את ההפעלה לעיונך."],
  director_stop: ["The Research Director ended this session.", "מנהל המחקר סיים את ההפעלה."],
  decision_escalate: ["Request user review", "בקשת עיון מהמשתמש"],
  decision_stop: ["Stop", "עצירה"],
  directorNext: ["Director’s guidance", "הנחיית מנהל המחקר"],
  directorStopWhen: ["Director’s stopping condition", "תנאי העצירה של מנהל המחקר"],
  directorLine: ["Hypothesis tested", "ההשערה שנבדקה"],
  directorAlternatives: ["Ranked alternatives", "חלופות לפי סדר עדיפות"],
  directionViable: ["Viable", "מתאימה לבדיקה"],
  directionUnavailable: ["Unavailable", "לא זמינה לבדיקה"],
  lineExhausted: ["The researcher marked this line exhausted.", "לפי החוקר, כיוון המחקר הזה מוצה."],
  saving: ["Save", "שמירה"],
  initial: ["Check the prompt and limits. Each cycle sends research material to Codex agents with web access and may incur charges.", "יש לבדוק את ההנחיה והמגבלות. בכל מחזור נשלח חומר המחקר לסוכני Codex בעלי גישה לרשת. השימוש עשוי להיות כרוך בתשלום."],
  active: ["Closing this tab leaves research running. Request a stop here to finish the current cycle and save its results.", "סגירת הלשונית משאירה את המחקר פעיל. בקשת עצירה כאן תאפשר לסיים את המחזור ולשמור את התוצאות."],
  draining: ["Stop saved. The current cycle can finish and save the QA verdict and Director’s decision. Automatic continuation is suspended.", "בקשת העצירה נשמרה. המחזור הנוכחי יוכל להסתיים ולשמור את תוצאת הבקרה ואת החלטת מנהל המחקר. ההמשך האוטומטי מושהה."],
  resumable: ["Resume uses the saved prompt and a fresh session budget. Review the last result and limits first.", "המשך המחקר ייעשה עם ההנחיה השמורה ומכסת הפעלה חדשה. כדאי לבדוק קודם את התוצאה האחרונה ואת המגבלות."],
  checkpoint: ["Resume retries the unfinished stage with the same prompt. Completed stages stay saved.", "המשך המחקר יפעיל מחדש את השלב שלא הסתיים עם אותה הנחיה. השלבים שהושלמו יישארו שמורים."],
  checkpointStop: ["Your stop request still applies. Resume will finish only this cycle.", "בקשת העצירה עדיין בתוקף. המשך המחקר נועד להשלים רק את המחזור הנוכחי."],
  finished: ["Review the saved results in cycle history.", "אפשר לעיין בתוצאות השמורות בהיסטוריית המחזורים."],
  user_stop: ["Stopped at your request.", "המחקר נעצר לבקשתך."],
  cycle_limit: ["The session reached its cycle limit.", "מכסת המחזורים להפעלה זו נוצלה."],
  time_limit: ["The session reached its time limit.", "הזמן שהוקצה להפעלה זו הסתיים."],
  token_limit: ["The session reached its token limit.", "מכסת הטוקנים להפעלה זו נוצלה."],
  usage_unknown: ["Token use is unavailable. Check usage before resuming.", "אין נתונים על צריכת הטוקנים. יש לבדוק את השימוש לפני המשך המחקר."],
  single_cycle: ["Automatic continuation is off.", "המשך אוטומטי כבוי."],
  stagnation: ["Several cycles made no progress. Review the next research question.", "בכמה מחזורים לא חלה התקדמות. כדאי לבחון מחדש את שאלת המחקר הבאה."],
  no_evidence: ["This line ran out of evidence. The controller paused for review.", "הראיות בכיוון המחקר הזה מוצו. המחקר הושהה לעיון."],
  qa_blocked: ["Independent review blocked continuation. Review the saved findings.", "הבקרה העצמאית עצרה את המשך המחקר. יש לעיין בממצאים השמורים."],
  research_error: ["The research agent failed. Check CLI sign-in, model access and connectivity.", "סוכן המחקר נכשל. יש לבדוק את הכניסה לכלי שורת הפקודה, את ההרשאה למודל ואת החיבור לרשת."],
  qa_error: ["Independent review failed. Check the local runner before resuming.", "הבקרה העצמאית נכשלה. יש לבדוק את כלי ההפעלה המקומי לפני המשך המחקר."],
  strategy_error: ["The next prompt could not be prepared.", "הכנת ההנחיה הבאה נכשלה."],
  director_error: ["The Research Director could not finish. Check model access and connectivity, then resume the saved stage.", "מנהל המחקר לא הצליח להשלים את ההחלטה. יש לבדוק את ההרשאה למודל ואת החיבור לרשת, ואז לחדש את השלב השמור."],
  invalid_fields: ["The report contains missing, unexpected or invalid fields.", "בדוח חסרים שדות או שיש בו שדות לא צפויים או לא תקינים."],
  invalid_json: ["The agent response was unreadable or too large.", "לא ניתן לקרוא את תשובת הסוכן או שהיא גדולה מדי."],
  invalid_model: ["Check the proposed function and model version. Versions must be unique.", "יש לבדוק את הפונקציה המוצעת ואת גרסת המודל. נדרשת גרסה ייחודית."],
  invalid_source: ["A source address, date or cutoff is inconsistent.", "נמצאה אי התאמה בכתובת המקור, בתאריך או במועד החיתוך."],
  invalid_review: ["The review lacks supporting checks or a required correction prompt.", "בבקרה חסרות בדיקות תומכות או הנחיית תיקון נדרשת."],
  invalid_director: ["The Research Director’s decision did not meet the required format or continuation rules.", "החלטת מנהל המחקר לא עמדה בדרישות המבנה או בכללי ההמשך."],
  no_web: ["No completed web action was recorded for a sourced report or its approval.", "לא תועדה פעולת גלישה שהושלמה עבור דוח עם מקורות או עבור אישורו."],
  invalid_output: ["The agent returned an invalid result.", "הסוכן החזיר תוצאה לא תקינה."],
  integrity: ["A file integrity check failed. Review local files before resuming.", "בדיקת תקינות הקבצים נכשלה. יש לבדוק את הקבצים המקומיים לפני המשך המחקר."],
  unavailable: ["Check the local CLI and required research files. See Help for setup.", "יש לבדוק את כלי שורת הפקודה ואת קובצי המחקר הנדרשים. הוראות ההפעלה מופיעות בעזרה."],
  restore: ["The last run was interrupted. Check saved work before resuming.", "ההפעלה האחרונה נקטעה. יש לבדוק את העבודה שנשמרה לפני המשך המחקר."],
  firstPrompt: ["Starting prompt", "הנחיית פתיחה"],
  currentPrompt: ["Cycle prompt", "הנחיית המחזור"],
  editNote: ["Edit the prompt or leave it blank to use the default. Use public information only.", "אפשר לערוך את ההנחיה או להשאיר את השדה ריק כדי להשתמש בברירת המחדל. יש להשתמש במידע ציבורי בלבד."],
  useDefault: ["Start research will use the default Company Outlook prompt.", "המחקר יתחיל עם הנחיית ברירת המחדל של תחזית החברה."],
  howDefault: ["Keep the starting prompt or leave it blank to use the Company Outlook default. Enter your own prompt to replace it. Resume keeps the saved question, QA correction or unfinished step.", "אפשר להשאיר את הנחיית הפתיחה כפי שהיא או לרוקן את השדה כדי להשתמש בברירת המחדל של תחזית החברה. אפשר גם להזין הנחיה משלכם. בחידוש המחקר נשמרים השאלה הבאה, התיקון שנדרש בבקרה או השלב שטרם הושלם."],
  fixedNote: ["Saved by the controller. Add a separate note below to guide the next cycle.", "ההנחיה שמורה במערכת. אפשר להוסיף למטה הערה נפרדת למחזור הבא."],
  resetPrompt: ["Restore prompt", "שחזור ההנחיה"],
  copy: ["Copy prompt", "העתקת ההנחיה"],
  copied: ["Prompt copied.", "ההנחיה הועתקה."],
  manualCopy: ["Text selected. Use your device’s Copy command.", "הטקסט נבחר. אפשר להעתיק אותו באמצעות פעולת ההעתקה במכשיר."],
  steering: ["Note for the next cycle", "הערה למחזור הבא"],
  steerNote: ["Used once, when the next cycle starts. Saving replaces the previous note.", "ההערה תשמש פעם אחת בתחילת המחזור הבא. שמירה תחליף את ההערה הקודמת."],
  steer: ["Save note", "שמירת הערה"],
  clear: ["Clear note", "מחיקת ההערה"],
  discard: ["Discard edits", "ביטול השינויים"],
  saved: ["Saved for the next cycle", "נשמרה למחזור הבא"],
  draft: ["Unsaved edits", "שינויים שלא נשמרו"],
  unsaved: ["Save or discard the edited note before starting.", "יש לשמור את ההערה או לבטל את השינויים לפני ההפעלה."],
  conflict: ["The saved note changed. Discard edits to load it, or save to replace it.", "ההערה השמורה השתנתה. ביטול השינויים יטען אותה, ושמירה תחליף אותה."],
  session: ["Session limits", "מגבלות ההפעלה"],
  model: ["Research and QA model", "מודל המחקר והבקרה"],
  effort: ["Reasoning effort", "רמת החשיבה"],
  low: ["Low", "נמוכה"],
  medium: ["Medium", "בינונית"],
  high: ["High", "גבוהה"],
  xhigh: ["Extra high", "גבוהה מאוד"],
  max: ["Max", "מרבית"],
  ultra: ["Ultra", "אולטרה"],
  mode: ["Continuation", "המשך המחקר"],
  continuous: ["Automatic", "אוטומטי"],
  single: ["One cycle", "מחזור אחד"],
  cycles: ["Cycles finished", "מחזורים שהסתיימו"],
  minutes: ["Time limit in minutes", "מגבלת זמן בדקות"],
  tokens: ["Tokens used", "טוקנים שנוצלו"],
  stagnant: ["Cycles without progress", "מחזורים ללא התקדמות"],
  unlimited: ["No limit", "ללא הגבלה"],
  unknown: ["Unknown", "לא ידוע"],
  limitsNote: ["Limits are checked between cycles. Campaign retries keep the session budget. Other starts and retries reset it.", "המגבלות נבדקות בין מחזורים. בניסיון חוזר בסדרת המחקר המכסה נשמרת. בשאר ההפעלות היא מתאפסת."],
  leaders: ["Research recommendations", "המלצות המחקר"],
  A: ["A · Early warning", "א · התרעה מוקדמת"],
  B: ["B · Business quality", "ב · איכות העסק"],
  C: ["C · Earnings magnitude", "ג · היקף הרווח"],
  protected: ["Research only. Production models and pending forecasts stay unchanged.", "לצורכי מחקר בלבד. המודלים שבשימוש והתחזיות הממתינות נשארים ללא שינוי."],
  history: ["Cycle history", "היסטוריית מחזורים"],
  empty: ["Saved cycles will appear here with their recommendations, next prompts and downloadable files.", "כאן יוצגו המחזורים שנשמרו ובכל אחד מהם המלצות, ההנחיה הבאה וקבצים להורדה."],
  passed: ["QA passed", "הבקרה עברה בהצלחה"],
  rejected: ["QA rejected", "נדחה בבקרה"],
  blocked: ["QA blocked", "נחסם בבקרה"],
  progress: ["New research evidence", "ראיות מחקריות חדשות"],
  noProgress: ["No verified research progress", "לא אומתה התקדמות במחקר"],
  summary: ["Findings", "ממצאים"],
  recommendation: ["Recommendation", "המלצה"],
  candidates: ["Proposed models (* marks a new version)", "מודלים מוצעים (* מסמנת גרסה חדשה)"],
  correction: ["Correction prompt", "הנחיה לתיקון"],
  conclusion: ["Reviewer’s conclusion", "מסקנת הבקרה"],
  download: ["Download ZIP", "הורדת קובץ ZIP"],
  downloadError: ["Download failed. Check the connection and try again.", "ההורדה נכשלה. יש לבדוק את החיבור ולנסות שוב."],
  settings: ["Settings", "הגדרות"],
  directorSetting: ["The Research Director uses Astra 6.3 with high reasoning effort.", "מנהל המחקר משתמש באסטרה 6.3 ברמת חשיבה גבוהה."],
  auto: ["Continue automatically after each cycle", "המשך אוטומטי אחרי כל מחזור"],
  max_cycles: ["Cycle limit", "מגבלת מחזורים"],
  stagnation_limit: ["Pause after no progress (cycles)", "השהיה לאחר מחזורים ללא התקדמות"],
  max_minutes: ["Time limit (minutes)", "מגבלת זמן בדקות"],
  max_tokens: ["Token limit", "מגבלת טוקנים"],
  budgetNote: ["Zero disables a time or token limit. A running cycle can exceed either limit while finishing.", "ערך אפס מבטל את מגבלת הזמן או הטוקנים. ייתכן שמחזור פעיל יחרוג מהמגבלה עד סיומו."],
  readOnly: ["Settings are read-only while research runs.", "ההגדרות זמינות לצפייה בלבד בזמן המחקר."],
  reload: ["Reload settings", "טעינה מחדש"],
  save: ["Save settings", "שמירת הגדרות"],
  settingsSaved: ["Settings saved", "ההגדרות נשמרו"],
  changed: ["Settings changed elsewhere. Reload settings before editing.", "ההגדרות השתנו בחלון אחר. יש לטעון אותן מחדש לפני העריכה."],
  whole: ["Enter a whole number in this range", "יש להזין מספר שלם בטווח"],
  busy: ["Research is already running. Check the current cycle.", "המחקר כבר מתבצע. יש לבדוק את המחזור הנוכחי."],
  inactive: ["No cycle is running. Check the latest state.", "אין מחזור פעיל. יש לבדוק את המצב העדכני."],
  invalid_settings: ["Check the selected model, effort and limits.", "יש לבדוק את המודל, רמת החשיבה והמגבלות."],
  invalid_prompt: ["Use a valid prompt of up to 16,000 characters or leave it blank.", "יש להזין הנחיה תקינה באורך של עד 16,000 תווים או להשאיר את השדה ריק."],
  invalid_request: ["Check the submitted values and try again.", "יש לבדוק את הערכים ולנסות שוב."],
  unauthorized: ["The local session changed. Copy any drafts and reload this page.", "החיבור המקומי השתנה. יש להעתיק את הטיוטות ולטעון את הדף מחדש."],
  invalid_state: ["The local state is unavailable. Check the controller and retry.", "המצב המקומי לא זמין. יש לבדוק את כלי ההפעלה ולנסות שוב."],
  stale: ["The state changed. Review the latest details and try again.", "המצב השתנה. יש לבדוק את הנתונים העדכניים ולנסות שוב."],
  internal: ["The local controller encountered a problem. Check its status and try again.", "אירעה תקלה בכלי ההפעלה המקומי. יש לבדוק את מצבו ולנסות שוב."],
  unconfirmed: ["The action was not confirmed. Reconnect and check the status before retrying.", "לא התקבל אישור לפעולה. יש להתחבר מחדש ולבדוק את המצב לפני ניסיון נוסף."],
  howStart: ["Run this command from the repository root. On this computer, paste the printed HTTP address into your browser. Both localhost and 127.0.0.1 work with the printed port. Keep the process running.", "יש להפעיל את הפקודה מתיקיית הפרויקט הראשית ולהדביק את כתובת ה־HTTP שתוצג בדפדפן באותו מחשב. אפשר להשתמש ב־localhost או ב־127.0.0.1 עם מספר היציאה שיוצג. יש להשאיר את התהליך פעיל."],
  howRun: ["Check CLI sign-in, model access and connectivity. Review the first prompt and session limits, then select Start research. Prompts, notes and research material go to Codex agents with public web access. Keep private and sensitive information out.", "יש לוודא כניסה לכלי שורת הפקודה, הרשאה למודל וחיבור לרשת. לאחר בדיקת הנחיית הפתיחה והמגבלות יש לבחור בהתחלת המחקר. ההנחיות, ההערות וחומר המחקר נשלחים לסוכני Codex בעלי גישה למידע ציבורי ברשת. אין להזין מידע פרטי או רגיש."],
  howStop: ["Wait for confirmation that your stop request was saved. The current cycle can finish and save its work. Closing the browser alone leaves the controller running.", "יש להמתין לאישור שבקשת העצירה נשמרה. המחזור הנוכחי יוכל להסתיים והעבודה תישמר. סגירת הדפדפן לבדה משאירה את התהליך פעיל."],
  howSteer: ["Save a note before the next cycle begins. To remove it, erase the text and choose Clear note. Unsaved edits are lost on reload.", "יש לשמור את ההערה לפני תחילת המחזור הבא. להסרתה יש למחוק את הטקסט ולבחור במחיקת ההערה. טעינת הדף מחדש תמחק שינויים שטרם נשמרו."],
  howSettings: ["Set the research and QA model and session limits between runs. Turn off automatic continuation to review every cycle. A cycle may exceed a time or token limit while it finishes.", "אפשר לשנות בין הפעלות את מודל המחקר והבקרה ואת מגבלות ההפעלה. כדי לעיין בכל מחזור יש לכבות את ההמשך האוטומטי. מחזור פעיל עשוי לחרוג ממגבלת הזמן או הטוקנים עד לסיומו."],
  howDirector: ["After each completed review, the Research Director decides what to investigate next or whether to pause. Automatic continuation can carry a rejected report’s required corrections into the next cycle. The original QA verdict stays in the archive, and a new report requires independent QA.", "לאחר כל בקרה שהושלמה, מנהל המחקר קובע מה לבדוק בהמשך או אם להשהות את המחקר. בהמשך אוטומטי אפשר להעביר למחזור הבא את התיקונים שנדרשו בדוח שנדחה. תוצאת הבקרה המקורית נשמרת בארכיון, ודוח חדש מחייב בקרה עצמאית."],
  howDirections: ["The Director ranks alternatives for early warning, business quality and estimating how much companies will earn. When a hypothesis runs out of evidence, a cycle that passes QA can switch to the strongest viable alternative. The Director can recommend ending the session if all alternatives are unavailable.", "מנהל המחקר מדרג חלופות להתרעה מוקדמת, להערכת איכות העסק ולחיזוי היקף הרווח. כשמוצו הראיות להשערה, מחזור שעבר בקרה יכול לעבור לחלופה המתאימה ביותר לבדיקה. אם כל החלופות אינן זמינות, מנהל המחקר יכול להמליץ לסיים את ההפעלה."],
  howDirectorLimits: ["An automatic change of direction requires the completed cycle to pass QA. A QA stop recommendation, session limits, repeated lack of progress and your stop request can still pause the loop. The status shows why the controller paused or stopped.", "שינוי כיוון אוטומטי דורש שמחזור המחקר שהסתיים יעבור בקרה. המלצת עצירה בבקרה, מגבלות ההפעלה, היעדר התקדמות לאורך כמה מחזורים ובקשת עצירה עדיין עשויים להשהות את המחקר. במצב ההפעלה מוצגת סיבת ההשהיה או העצירה."],
  howRedirect: ["Once a cycle is archived and the session is paused or stopped, run this command from the repository root to start a different question. Replace PATH with the path to a text file containing the new prompt. The previous prompt and QA verdict stay in the archive.", "לאחר שהמחזור נשמר בארכיון וההפעלה הושהתה או נעצרה, אפשר להתחיל שאלה אחרת באמצעות הפקודה הבאה מתיקיית הפרויקט הראשית. יש להחליף את PATH בנתיב לקובץ טקסט עם ההנחיה החדשה. ההנחיה הקודמת ותוצאת הבקרה נשמרות בארכיון."],
  howHistory: ["Expand a cycle to see its findings, QA verdict, ranked alternatives, Director’s decision and saved next prompt, or download the archive. Research text stays in its original language.", "פתיחת מחזור מציגה את הממצאים, תוצאת הבקרה, דירוג החלופות, החלטת מנהל המחקר וההנחיה השמורה למחזור הבא. אפשר גם להוריד את הארכיון. טקסט המחקר נשאר בשפת המקור."],
  recovery: ["Connection and recovery", "חיבור ושחזור"],
  howStopRetry: ["If you requested a stop before an interruption, the request remains in effect until that cycle is saved. A new note waits for the following cycle.", "אם נשלחה בקשת עצירה לפני שהמחקר נקטע, היא תישאר בתוקף עד לשמירת המחזור. הערה חדשה תמתין למחזור שאחריו."],
  howRecover: ["Status refreshes automatically. After a disconnect, check the local process and retry. After a restart, reload the local address and check the saved status before resuming. If two tabs disagree, reload settings and review your drafts.", "המצב מתעדכן אוטומטית. לאחר ניתוק יש לבדוק את התהליך המקומי ולנסות שוב. לאחר הפעלה מחדש יש לטעון את הכתובת המקומית ולבדוק את המצב השמור לפני המשך המחקר. אם יש הבדל בין לשוניות יש לטעון מחדש את ההגדרות ולבדוק את הטיוטות."]
};

const $ = id => document.getElementById(id);
const baselineHe = {
  "Cycle 21 Pressure Reminder on Cycle 19 Combined": "תזכורת הלחץ ממחזור 21 על בסיס השיטה המשולבת ממחזור 19",
  "Annual + nine-month operating sign": "בדיקת רווח או הפסד תפעולי בדוח השנתי ובדוח לתשעה חודשים",
  "No change for earnings magnitude": "ללא שינוי בהיקף הרווח"
};
const token = document.querySelector('meta[name="loop-token"]').content;
const active = () => ["starting", "running", "stopping"].includes(state.status);
const stopping = () => active() && (state.stop_requested || state.status === "stopping");
const initial = () => state.status === "idle";
const t = key => (Object.hasOwn(messages, key) ? messages[key] : messages.unknown)[he ? 1 : 0];
const count = value => value == null ? t("unknown") : value.toLocaleString("en-US");
const ratio = (used, limit) => limit ? count(used) + " / " + count(limit) : count(used);
const fields = ["max_cycles", "stagnation_limit", "max_minutes", "max_tokens"];
let he = false;
let state, timer, polling, settingsBase, noteBase;
let online = false, busy = "", actionError = "", connectionError = "", formError = "", copyResult = "";

function text(id, value) {
  if ($(id).textContent !== value) $(id).textContent = value;
}

function translate() {
  const lang = he ? "he" : "en";
  document.documentElement.lang = lang;
  document.documentElement.dir = he ? "rtl" : "ltr";
  document.title = t("title") + " · " + t("brand");
  document.querySelectorAll("[data-text]").forEach(el => el.textContent = t(el.dataset.text));
  $("language").lang = he ? "en" : "he";
  $("language").dir = he ? "ltr" : "rtl";
  text("language", he ? "English" : "עברית");
  if ($("settings").open) updateEffort($("effort").value);
  render(true);
}

function render(retranslate = false) {
  const connected = online ? "connected" : polling && !state ? "connecting" : "offline";
  text("connectionText", t(connected));
  $("online").className = "dot " + (online ? "ok" : connected === "offline" ? "bad" : "");
  $("retry").hidden = online || connected === "connecting";
  const problem = connectionError || actionError || (state?.backlog_conflict ? "backlog_conflict" :
    state?.backlog_pending ? "backlogPending" :
    state && !state.ready && !active() ? "unavailable" : "");
  $("notice").hidden = !problem;
  text("notice", problem ? t(problem) : "");
  if (!state) return;
  $("console").hidden = false;
  const finished = state.status === "complete";
  const running = active();
  const stop = stopping();
  const action = running ? "stop" : initial() ? "start" : "resume";
  const status = stop ? "stopping" : initial() && !state.ready ? "notReady" : state.status;
  text("cycle", t(running || initial() || state.checkpoint || finished ? "cycle" : "upcoming") + " " + state.cycle);
  text("status", t(status));
  $("status").className = "badge " + (
    ["failed", "interrupted"].includes(status) ? "bad" :
    ["stopping", "notReady", "paused"].includes(status) ? "warn" :
    ["running", "starting", "complete"].includes(status) ? "ok" : ""
  );
  $("action").hidden = finished;
  $("action").dataset.action = action;
  $("action").classList.toggle("stop", running);
  $("symbol").setAttribute("d", running ? "M2 2H14V14H2Z" : "M3 1 15 8 3 15Z");
  text("actionText", t(busy === action ? "sending" : stop ? "requested" : action));
  let explanation = t(stop ? "draining" : running ? "active" : initial() ? "initial" : finished ? "finished" : "resumable");
  if (!running && state.checkpoint) {
    explanation = t("checkpoint") + (state.stop_requested ? " " + t("checkpointStop") : "");
  }
  if (state.campaign === "archived") explanation = t("campaign_paused");
  text("explain", explanation);
  const reason = state.reason === "interrupted" ? "restore" : state.reason;
  $("reason").hidden = !reason || running || finished || reason === problem;
  text("reason", reason ? t(reason) + (state.detail ? " " + t(state.detail) : "") : "");

  const steps = [...$("flow").children];
  const stepName = state.stage === "strategy" ? "director" : state.stage;
  const stage = running || state.checkpoint ? steps.findIndex(el => el.dataset.step === stepName) : -1;
  text("directorStep", t(state.stage === "strategy" ? "strategy" : "director"));
  steps.forEach((step, index) => {
    step.classList.toggle("ok", index < stage);
    if (index === stage) step.setAttribute("aria-current", "step");
    else step.removeAttribute("aria-current");
  });
  text("stage", stage < 0 ? "" : t(state.stage));
  $("flow").hidden = finished;
  text("promptTitle", t(initial() ? "firstPrompt" : running || state.checkpoint ? "currentPrompt" : "strategy"));
  text("promptNote", t(initial() ? "editNote" : "fixedNote"));
  text("copyResult", copyResult ? t(copyResult) : "");
  $("prompt").readOnly = !initial() || !!busy;
  $("steering").readOnly = !!busy || finished;
  updateDrafts();

  const s = state.settings;
  const name = s.model === "gpt-6.3-astra" ? (he ? "אסטרה 6.3" : "Astra 6.3") : s.model;
  text("modelName", name + " · " + t(s.effort));
  text("mode", t(s.auto_continue ? "continuous" : "single"));
  text("cycles", ratio(state.session.cycles, s.max_cycles));
  text("tokens", ratio(state.session.tokens, s.max_tokens));
  text("minutes", s.max_minutes ? count(s.max_minutes) : t("unlimited"));
  text("stagnant", ratio(state.stagnation, s.stagnation_limit));
  for (const key of ["A", "B", "C"]) {
    const name = state.best[key] || t("unknown");
    text("best" + key, he && Object.hasOwn(baselineHe, name) ? baselineHe[name] : name);
  }
  if ($("feedback").textContent) text("feedback", t("settingsSaved"));
  renderHistory(retranslate);
  if ($("settings").open) renderSettings();
}

// Polls can advance the active stage, consume a saved note or deliver a new prompt.
// Keep in-progress edits separate from those server updates.
function accept(next) {
  if (!Number.isInteger(next.revision)) throw new Error("invalid_state");
  if (state && next.revision < state.revision) return;
  if (online && !busy && state && next.revision === state.revision && next.ready === state.ready &&
      next.backlog_conflict === state.backlog_conflict) return;
  if (!state || state.next_prompt !== next.next_prompt || state.status === "idle" && next.status !== "idle") {
    $("prompt").value = next.next_prompt;
    copyResult = "";
  }
  if (!state || busy === "steer" || $("steering").value === noteBase || $("steering").value === next.steering) {
    $("steering").value = noteBase = next.steering;
  }
  state = next;
  online = true;
  connectionError = "";
  render();
}

function updateDrafts() {
  const dirty = $("steering").value !== state.steering;
  const conflict = dirty && noteBase !== state.steering;
  const blank = !$("prompt").value.trim();
  $("action").disabled = state.campaign === "archived" || !!busy || !online || stopping() ||
    (!active() && (!state.ready || state.backlog_conflict != null || dirty || (!initial() && blank)));
  $("copy").disabled = blank;
  $("resetPrompt").hidden = !initial() || $("prompt").value === state.next_prompt || !!busy;
  if (initial() && blank) text("promptNote", t("useDefault"));
  else if (initial()) text("promptNote", t("editNote"));
  $("discard").hidden = !dirty || !!busy;
  $("steer").disabled = !online || !!busy || !dirty || state.status === "complete";
  const clear = dirty && !$("steering").value.trim();
  text("steer", t(busy === "steer" ? "sending" : clear ? "clear" : "steer"));
  const label = conflict ? "conflict" : dirty ? (active() ? "draft" : "unsaved") : state.steering ? "saved" : "";
  text("steerStatus", label ? t(label) : "");
  $("steerStatus").classList.toggle("draft", dirty);
}

function element(tag, value, className) {
  const node = document.createElement(tag);
  if (value != null) node.textContent = value;
  if (className) node.className = className;
  return node;
}

function timestamp(iso) {
  if (!iso || isNaN(Date.parse(iso))) return t("unknown");
  const d = new Date(iso).toISOString();
  return d.slice(8, 10) + "/" + d.slice(5, 7) + "/" + d.slice(0, 4) + " · " + d.slice(11, 16) + " UTC";
}

function rankedDirections(alternatives) {
  const list = element("ol", null, "ranked-directions");
  for (const alternative of alternatives) {
    const item = element("li");
    const label = element("div", null, "cluster");
    label.append(element("strong", t(alternative.objective)),
      element("span", t(alternative.viable ? "directionViable" : "directionUnavailable"),
        "badge" + (alternative.viable ? " ok" : "")));
    const mechanism = element("p", alternative.mechanism, "direction-mechanism");
    const rationale = element("p", alternative.rationale);
    for (const description of [mechanism, rationale]) {
      description.dir = "auto";
      description.lang = "en";
    }
    item.append(label, mechanism, rationale);
    list.append(item);
  }
  return list;
}

function historyItem(row) {
  const item = element("details");
  item.dataset.cycle = row.cycle;
  const heading = element("summary", t("cycle") + " " + row.cycle);
  const date = element("small", timestamp(row.finished_at));
  date.dir = "ltr";
  heading.append(element("span", t(row.status), "badge " + (row.status === "passed" ? "ok" : "warn")), date);
  const body = element("div", null, "result");
  const top = element("div", null, "row");
  const info = t(row.progress ? "progress" : "noProgress") + " · " + t("tokens") + " " + count(row.tokens);
  const download = element("button", t("download"), "small");
  const error = element("div", null, "feedback draft");
  error.setAttribute("role", "alert");
  download.onclick = async () => {
    download.disabled = true;
    error.textContent = "";
    try {
      const response = await request("cycles/" + Number(row.cycle) + "/download");
      const url = URL.createObjectURL(await response.blob());
      const link = element("a");
      link.href = url;
      link.download = "outlook-cycle-" + Number(row.cycle) + ".zip";
      link.click();
      setTimeout(() => URL.revokeObjectURL(url), 30000);
    } catch (err) {
      error.textContent = t(err.message === "unauthorized" ? "unauthorized" : "downloadError");
    } finally {
      download.disabled = false;
    }
  };
  top.append(element("small", info), download);
  body.append(top, error);
  if (row.reason) body.append(element("p", t(row.reason), "note"));
  const passed = row.status === "passed";
  const sections = [["summary", row.summary], [passed ? "recommendation" : "conclusion", row.recommendation]];
  if (row.director) {
    sections.push(["director", row.director.rationale, "decision_" + row.director.action]);
    if (row.director.current_line) sections.push(["directorLine", row.director.current_line]);
    if (row.director.alternatives?.length) {
      sections.push(["directorAlternatives", rankedDirections(row.director.alternatives)]);
    }
    if (row.director.next_prompt && row.director.next_prompt !== row.next_prompt) {
      sections.push(["directorNext", row.director.next_prompt]);
    }
    sections.push(["directorStopWhen", row.director.stop_when]);
  }
  const review = row.comparison;
  if (passed && review) {
    sections.push(["cycleChange", review.change]);
    for (const key of ["A", "B", "C"]) {
      const {effect, pairs, evidence} = review[key];
      const support = pairs ? " · " + t("pairs") + " " + count(pairs) : "";
      sections.push([key, t(effect) + support + "\n" + evidence]);
    }
    sections.push(["advice_" + review.advice, review.rationale], ["stopWhen", review.stop_when]);
  }
  if (row.models?.length) sections.push(["candidates", row.models.join("\n")]);
  if (row.next_prompt) sections.push([passed ? "strategy" : "correction", row.next_prompt]);
  for (const [label, value, decision] of sections) {
    const heading = element("h3", t(label));
    if (label === "directorAlternatives") {
      body.append(heading, value);
      continue;
    }
    const p = element("p", value || t("unknown"));
    p.dir = "auto";
    if (["strategy", "correction", "directorNext"].includes(label)) {
      p.className = "prompt";
      p.tabIndex = 0;
    }
    if (decision) {
      heading.classList.add("cluster");
      heading.append(element("span", t(decision), "badge"));
    }
    if (decision || ["directorLine", "directorNext", "directorStopWhen"].includes(label)) p.lang = "en";
    body.append(heading, p);
    if (label === "directorLine" && row.line_exhausted) {
      body.append(element("p", t("lineExhausted"), "note"));
    }
  }
  if (row.archive_sha256) {
    const digest = element("small", "SHA-256 · " + row.archive_sha256);
    digest.dir = "ltr";
    body.append(digest);
  }
  item.append(heading, body);
  return item;
}

function renderHistory(retranslate) {
  const rows = state.history;
  text("count", count(rows.length));
  $("empty").hidden = rows.length > 0;
  const host = $("results");
  // Completed cycles are immutable. Add new rows without rebuilding expanded entries.
  if (retranslate) {
    const open = new Set([...host.querySelectorAll("details[open]")].map(el => el.dataset.cycle));
    host.replaceChildren();
    for (const row of rows) {
      const item = historyItem(row);
      item.open = open.has(item.dataset.cycle);
      host.prepend(item);
    }
  } else {
    for (const row of rows.slice(host.childElementCount)) host.prepend(historyItem(row));
  }
}

function updateEffort(preferred) {
  const choices = state.models[$("model").value] || [];
  $("effort").replaceChildren(...choices.map(name => new Option(t(name), name)));
  if (choices.includes(preferred)) $("effort").value = preferred;
}

function loadSettings() {
  settingsBase = JSON.stringify(state.settings);
  const s = state.settings;
  formError = "";
  $("model").replaceChildren(...Object.keys(state.models).map(name => new Option(name, name)));
  $("model").value = s.model;
  updateEffort(s.effort);
  $("auto_continue").checked = s.auto_continue;
  for (const key of fields) $(key).value = s[key];
  renderSettings();
}

function renderSettings() {
  const changed = settingsBase !== JSON.stringify(state.settings);
  const lock = !online ? "offline" : active() ? "readOnly" : state.campaign === "checkpoint" ? "campaignLock" : changed ? "changed" : "";
  $("fields").disabled = !!lock || !!busy;
  $("save").disabled = $("fields").disabled;
  $("reset").disabled = !online || !!busy || active() || state.campaign === "checkpoint";
  text("lock", lock ? t(lock) : "");
  const field = fields.includes(formError) ? $(formError) : null;
  text("formError", field ? t("whole") + " " + field.min + "–" + field.max : formError ? t(formError) : "");
}

$("options").onsubmit = event => {
  event.preventDefault();
  if ($("fields").disabled) return;
  const data = {model: $("model").value, effort: $("effort").value, auto_continue: $("auto_continue").checked};
  for (const key of fields) {
    if (!$(key).validity.valid) {
      formError = key;
      renderSettings();
      $(key).focus();
      return;
    }
    data[key] = $(key).valueAsNumber;
  }
  submit("settings", data);
};

async function request(path, data) {
  const headers = {"X-Loop-Token": token};
  const options = {
    mode: "same-origin", cache: "no-store", redirect: "error", headers,
    signal: AbortSignal.timeout(path.endsWith("/download") ? 60000 : 10000)
  };
  if (data) {
    headers["Content-Type"] = "application/json";
    if (path !== "stop") headers["X-Loop-Revision"] = String(state.revision);
    options.method = "POST";
    options.body = JSON.stringify(data);
  }
  const response = await fetch("/api/" + path, options);
  if (!response.ok) {
    const result = await response.json().catch(() => ({}));
    throw new Error(Object.hasOwn(messages, result.error) ? result.error : "internal");
  }
  return response;
}

// Never replay a mutation after a timeout. Reconnect read-only and let the user verify its effect.
async function submit(action, payload) {
  if (busy || !online) return;
  busy = action;
  formError = actionError = "";
  render();
  try {
    const response = await request(action, payload);
    accept(await response.json());
    if (action === "settings") {
      $("settings").close();
      text("feedback", t("settingsSaved"));
    }
  } catch (err) {
    const code = Object.hasOwn(messages, err.message) ? err.message : "unconfirmed";
    if (code === "unconfirmed" || code === "stale" || code === "unauthorized") online = false;
    if ($("settings").open && action === "settings") formError = code;
    else actionError = code;
  } finally {
    busy = "";
    render();
    poll();
  }
}

async function poll() {
  if (busy || polling) return;
  clearTimeout(timer);
  const revision = state?.revision;
  polling = true;
  try {
    const response = await request("state");
    const next = await response.json();
    if (!busy && state?.revision === revision) accept(next);
  } catch (err) {
    if (!busy && state?.revision === revision) {
      online = false;
      connectionError = Object.hasOwn(messages, err.message) ? err.message : "invalid_state";
      polling = false;
      render();
    }
  } finally {
    polling = false;
    timer = setTimeout(poll, 1600);
  }
}

$("retry").onclick = poll;
$("helpOpen").onclick = () => $("help").showModal();
$("settingsOpen").onclick = () => {
  text("feedback", "");
  loadSettings();
  $("settings").showModal();
};
document.querySelectorAll("[data-close]").forEach(button => {
  button.onclick = () => button.closest("dialog").close();
});
$("model").onchange = () => updateEffort($("effort").value);
$("reset").onclick = loadSettings;
// A status poll between pointer-down and release must never turn a Stop into a Resume.
let intent;
$("action").onpointerdown = () => { intent = $("action").dataset.action; };
$("action").onkeydown = event => {
  if (!["Enter", " "].includes(event.key)) return;
  if (event.repeat) event.preventDefault();
  else intent = $("action").dataset.action;
};
$("action").onclick = () => {
  const action = $("action").dataset.action;
  const previous = intent;
  intent = null;
  if (previous && previous !== action) {
    actionError = "stale";
    render();
    return;
  }
  const prompt = $("prompt").value;
  submit(action, action === "start" ? {prompt: prompt.trim() ? prompt : state.next_prompt} : {});
};
$("prompt").oninput = () => {
  copyResult = "";
  text("copyResult", "");
  updateDrafts();
};
$("resetPrompt").onclick = () => {
  $("prompt").value = state.next_prompt;
  $("prompt").oninput();
  $("prompt").focus();
};
$("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText($("prompt").value);
    copyResult = "copied";
  } catch {
    $("prompt").focus();
    $("prompt").select();
    copyResult = "manualCopy";
  }
  text("copyResult", t(copyResult));
};
$("steering").oninput = updateDrafts;
$("discard").onclick = () => {
  $("steering").value = noteBase = state.steering;
  updateDrafts();
  $("steering").focus();
};
$("steer").onclick = () => submit("steer", {text: $("steering").value.trim()});
$("language").onclick = () => {
  he = !he;
  try { localStorage.setItem("outlook-loop-language", he ? "he" : "en"); } catch {}
  translate();
};
try { he = localStorage.getItem("outlook-loop-language") === "he"; } catch {}
poll();
translate();
