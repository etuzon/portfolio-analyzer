"use strict";

(() => {
  const version = document.documentElement.dataset.version ?? "3";
  const isV4 = version === "4";
  const isV5 = version === "5";
  const hasPairedControls = isV4 || isV5;
  const singleFamilies = new Set(["regime", "relative", "breadth", "quality", "compression", "peers", "failures"]);
  const v4Models = new Set([...singleFamilies, "combined", "lightgbm", "xgboost", "catboost", "experts",
    "vote", "adaptive", "bayes", "sigmoid"]);
  const copy = {
    title: ["Technical signal research", "מחקר איתותים טכניים"],
    subtitle: ["V3 model development on previously examined historical data.", "פיתוח מודלים בגרסה 3 על נתונים היסטוריים שכבר נבדקו."],
    training: ["Training", "אימון"],
    checkpoints: ["Training checkpoints", "נקודות ביקורת באימון"],
    waiting: ["Waiting for the local controller…", "ממתינים לבקר המקומי…"],
    online: ["Local controller connected", "הבקר המקומי מחובר"],
    offline: ["Local controller disconnected", "הבקר המקומי מנותק"],
    retry: ["Retry connection", "ניסיון התחברות נוסף"],
    reconnect: ["Status unavailable. Reconnect to verify progress and use the training controls.", "המצב אינו זמין. התחברו מחדש כדי לבדוק התקדמות ולהשתמש בבקרת האימון."],
    staleResults: ["Showing the last reported progress and results.", "מוצגים ההתקדמות והתוצאות שהתקבלו בעדכון האחרון."],
    unavailable: ["Training controls unavailable", "בקרת האימון אינה זמינה"],
    closed: ["Run closed", "ההרצה נסגרה"],
    pending: ["Sending request…", "שולחים בקשה…"],
    start: ["Start training", "התחלת אימון"],
    stop: ["Stop training", "עצירת אימון"],
    resume: ["Resume training", "חידוש אימון"],
    startOk: ["Training start requested.", "נשלחה בקשה להתחלת אימון."],
    stopOk: ["Stop requested. The current checkpoint will finish.", "נשלחה בקשת עצירה. נקודת הביקורת הנוכחית תושלם."],
    resumeOk: ["Training resume requested.", "נשלחה בקשה לחידוש האימון."],
    state_idle: ["Ready", "מוכן"],
    state_running: ["Running", "פועל"],
    state_stopping: ["Stopping", "עוצר"],
    state_paused: ["Paused", "מושהה"],
    state_failed: ["Interrupted", "ההרצה הופסקה"],
    state_blocked: ["Blocked", "חסום"],
    state_finished: ["Development complete", "הפיתוח הושלם"],
    state_unknown: ["Checking status", "בודקים מצב"],
    idleNote: ["Run the fixed V3 protocol on the local historical dataset.", "הריצו את פרוטוקול גרסה 3 הקבוע על מערך הנתונים ההיסטורי המקומי."],
    runningNote: ["Stop saves progress after the current checkpoint.", "עצירה שומרת את ההתקדמות לאחר השלמת נקודת הביקורת הנוכחית."],
    stoppingNote: ["The worker is finishing the current checkpoint before pausing.", "תהליך האימון משלים את נקודת הביקורת הנוכחית לפני ההשהיה."],
    pausedNote: ["Resume continues from saved progress.", "חידוש האימון ממשיך מהנקודה שנשמרה."],
    finishedNote: ["The local development run is complete.", "הרצת הפיתוח המקומית הושלמה."],
    research: ["Researcher · Preparing historical data", "חוקר · הכנת הנתונים ההיסטוריים"],
    modelStage: ["ML Developer · Training and forward validation", "מפתח למידת מכונה · אימון ותיקוף קדימה"],
    lastCheckpoint: ["Last checkpoint", "נקודת הביקורת האחרונה"],
    qa: ["Independent QA · Checking data and results", "בקרת איכות עצמאית · בדיקת הנתונים והתוצאות"],
    director: ["Research Director · Reviewing the evidence", "מנהל המחקר · סקירת הראיות"],
    directorClosed: ["Research Director · Stopped after review", "מנהל המחקר · ההרצה נעצרה לאחר סקירה"],
    reason_interrupted: ["Training was interrupted. Resume to use the last intact checkpoint when available.", "האימון הופסק. חדשו את האימון כדי להמשיך מנקודת הביקורת התקינה האחרונה, אם היא זמינה."],
    reason_integrity: ["The saved research records could not be verified.", "לא ניתן היה לאמת את רשומות המחקר השמורות."],
    reason_input_changed: ["The research inputs changed. Check them against the saved run configuration.", "קלט המחקר השתנה. השוו אותו לתצורת ההרצה שנשמרה."],
    reason_missing_data: ["The local historical dataset is unavailable.", "מערך הנתונים ההיסטורי המקומי אינו זמין."],
    reason_missing_history: ["Required verified V2 comparison evidence is unavailable.", "ראיות ההשוואה המאומתות הנדרשות מגרסה 2 אינן זמינות."],
    reason_qa_blocked: ["Quality checks found a blocker in the development evidence.", "בדיקות האיכות זיהו חסם בראיות הפיתוח."],
    reason_internal: ["The local controller could not complete the request. Check the current status before retrying.", "הבקר המקומי לא השלים את הבקשה. בדקו את המצב הנוכחי לפני ניסיון נוסף."],
    reason_user_stop: ["Paused after saving a checkpoint. Resume to continue.", "האימון הושהה לאחר שמירת נקודת ביקורת. חדשו אותו כדי להמשיך."],
    reason_no_untouched: ["The development results are available. The target requires untouched data and remains unverified.", "תוצאות הפיתוח זמינות. היעד דורש נתונים שטרם נבדקו ועדיין אינו מאומת."],
    reason_stale: ["Training status changed. Review the updated state before retrying.", "מצב האימון השתנה. בדקו את המצב המעודכן לפני ניסיון נוסף."],
    reason_busy: ["The controller is processing another request. Review the status before retrying.", "הבקר מעבד בקשה אחרת. בדקו את המצב לפני ניסיון נוסף."],
    reason_invalid_state: ["That action is unavailable in the current training state.", "הפעולה אינה זמינה במצב האימון הנוכחי."],
    reason_invalid_request: ["The controller rejected the request. Reload the dashboard and try again.", "הבקר דחה את הבקשה. טענו את לוח המחקר מחדש ונסו שוב."],
    reason_unauthorized: ["Reload this dashboard from the local controller to restore access.", "טענו מחדש את לוח המחקר מהבקר המקומי כדי לשחזר גישה."],
    scope: ["Research scope", "היקף המחקר"],
    dataset: ["Historical dataset", "מערך נתונים היסטורי"],
    signal: ["Signal and horizon", "איתות וטווח זמן"],
    primary: ["Upper breakout · 5 trading sessions", "פריצה כלפי מעלה · 5 ימי מסחר"],
    target: ["Untouched Brier target", "יעד ברייר על נתונים שטרם נבדקו"],
    blockedTarget: ["Blocked until evaluated on untouched data. All results here are for development.", "אימות היעד חסום עד לבדיקה על נתונים שטרם נבדקו. כל התוצאות כאן מיועדות לפיתוח."],
    rankings: ["Model rankings", "דירוג מודלים"],
    rankingsNote: ["Matched forward tests · lower Brier is better.", "בדיקות תיקוף קדימה על תצפיות תואמות · ציון ברייר נמוך יותר עדיף."],
    sample: ["Sample", "מדגם"],
    standard: ["Standard", "רגיל"],
    guarded: ["Guarded", "מסונן"],
    noResults: ["Results appear after the development run passes its quality checks.", "התוצאות יופיעו לאחר שהרצת הפיתוח תעבור את בדיקות האיכות."],
    noEvidence: ["No verified results are available for this run.", "אין תוצאות מאומתות להרצה זו."],
    noImprovement: ["No candidate passed the historical improvement criteria across both samples.", "אף מודל מועמד לא עמד בתנאי השיפור ההיסטוריים בשני המדגמים."],
    matched: ["Matched alerts", "איתותים תואמים"],
    totalEligible: ["Eligible alerts", "איתותים כשירים"],
    bestModel: ["Lowest matched model Brier", "ציון ברייר הנמוך ביותר בקרב המודלים בהתאמה"],
    bestControl: ["Strongest historical control", "קבוצת הביקורת ההיסטורית הטובה ביותר"],
    controlScores: ["Historical control scores", "ציוני הביקורת ההיסטוריים"],
    rank: ["Rank", "דירוג"],
    model: ["Model", "מודל"],
    control: ["Control", "ביקורת"],
    brier: ["Brier", "ברייר"],
    matchedBrier: ["Matched Brier", "ברייר על תצפיות תואמות"],
    allBrier: ["All eligible Brier", "ברייר על כלל התצפיות הכשירות"],
    gain: ["Gain vs. best control", "שיפור לעומת הביקורת הטובה ביותר"],
    interval: ["95% gain interval", "רווח סמך של 95% לשיפור"],
    diagnostics: ["Model diagnostics", "בדיקות אבחון למודל"],
    history: ["Brier score history", "היסטוריית ציוני ברייר"],
    historyNote: ["Matched forward Brier by validation year.", "ציון ברייר על תצפיות תואמות בבדיקת תיקוף קדימה, לפי שנה."],
    curve: ["Learning curve", "עקומת למידה"],
    curveNote: ["Fit and matched forward Brier by training sample size.", "ציון ברייר בהתאמה ובבדיקת תיקוף קדימה על תצפיות תואמות, לפי גודל מדגם האימון."],
    exactValues: ["View data table", "הצגת טבלת הנתונים"],
    importance: ["Feature importance", "חשיבות מאפיינים"],
    importanceNote: ["Change in matched forward Brier after shuffling each feature within year. Positive values mean higher error after shuffling.", "השינוי בציון ברייר בבדיקת תיקוף קדימה על תצפיות תואמות לאחר ערבוב כל מאפיין בתוך אותה שנה. ערך חיובי מציין שגיאה גבוהה יותר לאחר הערבוב."],
    feature: ["Feature", "מאפיין"],
    changeInBrier: ["Brier change", "שינוי בציון ברייר"],
    year: ["Validation year", "שנת תיקוף"],
    trainingCount: ["Training observations", "תצפיות באימון"],
    trainBrier: ["Fit Brier", "ברייר בהתאמה"],
    forwardBrier: ["Forward Brier", "ברייר בתיקוף קדימה"],
    controlBrier: ["Best control Brier", "ברייר של הביקורת הטובה ביותר"],
    noChartData: ["No observations available.", "אין תצפיות זמינות."],
    model_logistic: ["Logistic regression", "רגרסיה לוגיסטית"],
    model_random_forest: ["Random forest", "יער אקראי"],
    model_gradient_boosting: ["Gradient boosting", "בוסטינג גרדיאנטי"],
    model_ensemble: ["Ensemble", "שילוב מודלים"],
    control_v1: ["V1 baseline", "קו בסיס גרסה 1"],
    control_base: ["Historical ticker rate", "שיעור היסטורי לפי סימול"],
    control_pooled: ["Historical pooled rate", "שיעור היסטורי משוקלל"],
    control_coin: ["Constant 50% forecast", "תחזית קבועה של 50%"],
    control_cycle: ["V2 confirmation · cycle {id}", "גרסה 2 באישור האיתות · מחזור {id}"],
    control_origin: ["V2 origin · cycle {id}", "גרסה 2 בנקודת המוצא · מחזור {id}"],
    feature_distance: ["Breakout distance", "מרחק מהפריצה"],
    feature_relative_volume: ["Relative volume", "נפח מסחר יחסי"],
    feature_rsi: ["Relative strength index (RSI)", "מדד חוזק יחסי (RSI)"],
    feature_spread: ["Moving average spread", "פער בין ממוצעים נעים"],
    feature_body: ["Candle body", "גוף הנר"],
    feature_gap: ["Opening gap", "פער פתיחה"],
    feature_range: ["Candle range", "טווח הנר"],
    feature_breadth: ["Market breadth", "רוחב השוק"],
    feature_volume_body: ["Volume × candle body", "נפח מסחר × גוף הנר"],
    feature_distance_range: ["Distance × candle range", "מרחק × טווח הנר"],
    feature_momentum: ["Momentum", "מומנטום"],
    feature_participation: ["Market participation", "השתתפות בשוק"],
    archive: ["V2 archived evidence", "ראיות ארכיון גרסה 2"],
    helpRunTitle: ["Start, stop and resume training", "התחלה, עצירה וחידוש של אימון"],
    helpRun: ["Start runs the fixed local test on the historical NASDAQ-100 file with verified V2 comparison evidence. Stop finishes the current checkpoint, then pauses. Resume uses saved progress. Closing the page does not stop the worker.", "התחלה מפעילה את הבדיקה המקומית הקבועה על קובץ נאסד״ק 100 היסטורי, עם ראיות השוואה מאומתות מגרסה 2. עצירה משלימה את נקודת הביקורת הנוכחית ואז משהה את האימון. חידוש ממשיך מההתקדמות שנשמרה. סגירת הדף אינה עוצרת את האימון."],
    helpResultsTitle: ["Read the rankings", "קריאת דירוג המודלים"],
    helpSignalTitle: ["Signal and samples", "האיתות והמדגמים"],
    helpSignal: ["After a confirmed upper breakout, a gain means that the fifth session’s close after confirmation exceeds the next session’s open. Both samples restart at data gaps. Guarded also restarts when the absolute close-to-close move exceeds 40%.", "לאחר אישור פריצה כלפי מעלה, נרשמת עלייה אם שער הסגירה ביום המסחר החמישי לאחר האישור גבוה משער הפתיחה ביום המסחר שאחרי האישור. שני המדגמים מתחילים מחדש לאחר פער בנתונים. המדגם המסונן מתחיל מחדש גם כאשר השינוי המוחלט בין שערי סגירה עוקבים עולה על 40%."],
    helpResults: ["Rankings use matched Brier, the mean squared probability error on the same alerts. Positive gains favor the model over the strongest historical control. The 95% interval uses paired quarterly resampling. The target of 0.15 or lower requires untouched data. These results are for local development.", "הדירוג מבוסס על ברייר בהתאמה, ממוצע ריבועי השגיאות בהסתברויות לאותם האיתותים. שיפור חיובי מעיד על יתרון למודל מול הביקורת ההיסטורית הטובה ביותר. רווח הסמך של 95% משתמש בדגימה חוזרת של רבעונים מזווגים. יעד של 0.15 ומטה דורש נתונים שטרם נבדקו. התוצאות מיועדות לפיתוח מקומי."],
    helpChartsTitle: ["Inspect a model or earlier research", "בדיקת מודל או מחקר קודם"],
    helpCharts: ["Choose a model to see Brier by validation year, fit and forward Brier by training size, and the Brier change when each input is shuffled. Open the data tables for the plotted values and sample counts. Open V2 archived evidence to inspect prior cycles and download their ZIP files.", "בחרו מודל לצפייה בציון ברייר לפי שנת תיקוף, בציוני ההתאמה והתיקוף קדימה לפי גודל מדגם האימון ובשינוי ציון ברייר לאחר ערבוב כל קלט. פתחו את טבלאות הנתונים לערכי התרשימים ולגודלי המדגמים. פתחו את ראיות ארכיון גרסה 2 לצפייה במחזורים קודמים ולהורדת קובצי ה־ZIP שלהם."],
    helpRecoverTitle: ["Reconnect to the local run", "התחברות מחדש להרצה המקומית"],
    helpRecover: ["The page refreshes progress automatically. If disconnected, retry the connection or reopen the same local controller. Training controls wait for current status. Results appear after quality checks. Use the dashboard only on the trusted research computer.", "הדף מעדכן את ההתקדמות אוטומטית. במקרה של ניתוק, נסו להתחבר מחדש או פתחו שוב את אותו בקר מקומי. בקרת האימון ממתינה למצב עדכני. התוצאות מופיעות לאחר בדיקות האיכות. השתמשו בלוח המחקר רק במחשב המחקר המהימן."],
    v4_subtitle: ["V4 feature and model tests on previously examined historical data.", "בדיקות מאפיינים ומודלים בגרסה 4 על נתונים היסטוריים שכבר נבדקו."],
    v4_idleNote: ["Run the fixed V4 protocol on the local historical dataset.", "הריצו את פרוטוקול גרסה 4 הקבוע על מערך הנתונים ההיסטורי המקומי."],
    v4_reason_missing_history: ["Required verified V2 or V3 evidence is unavailable.", "ראיות מאומתות נדרשות מגרסה 2 או 3 אינן זמינות."],
    reason_missing_dependencies: ["Required training packages are unavailable on the local controller.", "חבילות תוכנה הנדרשות לאימון אינן זמינות בבקר המקומי."],
    v4_blockedTarget: ["Evaluation on untouched data is unavailable. These are development results.", "בדיקה על נתונים שטרם נבדקו אינה זמינה. אלה תוצאות פיתוח."],
    v4_rankingsNote: ["Matched forward tests. Lower Brier is better. Each single-family candidate adds one input family to V2 boosting.", "בדיקות תיקוף קדימה על תצפיות תואמות. ציון ברייר נמוך יותר עדיף. כל מועמד ממשפחה אחת מוסיף משפחת מאפיינים אחת למודל הבוסטינג של גרסה 2."],
    v4_gain: ["Gain vs. strongest control", "שיפור לעומת הביקורת הטובה ביותר"],
    v4_controlScores: ["Historical controls and paired comparisons", "ביקורות היסטוריות והשוואות מזווגות"],
    v4_helpRun: ["Start runs the fixed test on the local historical NASDAQ-100 file and requires verified V2 and V3 evidence. Stop pauses after the current checkpoint. Resume uses saved progress. Closing the page leaves the worker running.", "התחלה מפעילה את הבדיקה הקבועה על קובץ נאסד״ק 100 היסטורי מקומי ודורשת ראיות מאומתות מגרסה 2 ומגרסה 3. עצירה משהה את האימון לאחר נקודת הביקורת הנוכחית. חידוש ממשיך מההתקדמות שנשמרה. סגירת הדף משאירה את האימון פועל."],
    v4_helpResults: ["Choose Standard or Guarded. Filter to single-family additions to inspect their global ranks within that sample. Matched Brier is mean squared probability error on alerts shared with the controls. All eligible Brier includes every eligible alert for the candidate. The target of 0.15 or lower requires data that have never been examined.", "בחרו מדגם רגיל או מסונן. סננו לתוספות ממשפחה אחת כדי לראות את דירוגן בין כלל המועמדים באותו מדגם. ברייר בהתאמה הוא ממוצע ריבועי השגיאות בהסתברויות לאיתותים המשותפים לביקורות. ברייר על כלל התצפיות הכשירות כולל כל איתות כשיר של המועמד. יעד של 0.15 ומטה דורש נתונים שמעולם לא נבדקו."],
    helpControlsTitle: ["Compare with earlier versions", "השוואה לגרסאות קודמות"],
    helpControls: ["Expand Historical controls and paired comparisons and choose a control. Positive gain means lower matched Brier. The 95% intervals use paired quarterly resampling. Controls show an all-eligible score when they cover every eligible alert. V3 calibration compares forecasts reconstructed after the study with the issued forecasts on matched alerts.", "פתחו את ביקורות היסטוריות והשוואות מזווגות ובחרו ביקורת. שיפור חיובי מציין ברייר נמוך יותר על תצפיות תואמות. רווחי הסמך של 95% מבוססים על דגימה חוזרת של רבעונים מזווגים. ציון ביקורת על כלל התצפיות מוצג עבור ביקורת שמכסה כל איתות כשיר. כיול גרסה 3 משווה בין תחזיות ששוחזרו לאחר המחקר לבין התחזיות שהופקו, על איתותים תואמים."],
    candidates: ["Candidates", "מועמדים"],
    allCandidates: ["All models", "כל המודלים"],
    familyCandidates: ["Single-family additions", "תוספות ממשפחה אחת"],
    noCandidates: ["No ranked models for this selection.", "אין מודלים מדורגים עבור הבחירה הזו."],
    gainCycle3: ["Gain vs. V2 cycle 3", "שיפור לעומת מחזור 3 בגרסה 2"],
    gainV3: ["Gain vs. best issued V3", "שיפור לעומת תחזיות גרסה 3 הטובות ביותר"],
    rankedControl: ["Best issued V3 on this sample · {control}", "תחזיות גרסה 3 הטובות ביותר במדגם · {control}"],
    compareWith: ["Compare with", "השוואה מול"],
    controlTable: ["Historical control scores", "ציוני הביקורות ההיסטוריות"],
    pairedComparisons: ["Paired control comparisons", "השוואות מזווגות מול ביקורת"],
    pairedGain: ["Gain vs. selected control", "שיפור לעומת הביקורת שנבחרה"],
    diagnosisTitle: ["V3 calibration", "כיול גרסה 3"],
    diagnosisNote: ["The uncalibrated V3 forecasts were reconstructed after the study. Positive gain means lower matched Brier after calibration.", "תחזיות גרסה 3 ללא כיול שוחזרו לאחר המחקר. שיפור חיובי מציין ברייר נמוך יותר על איתותים תואמים לאחר הכיול."],
    rawBrier: ["Before calibration", "לפני הכיול"],
    calibratedBrier: ["After calibration", "אחרי הכיול"],
    calibrationGain: ["Gain from calibration", "השיפור בעקבות הכיול"],
    control_v3: ["V3 issued · {model}", "גרסה 3, תחזיות שהופקו · {model}"],
    control_raw: ["V3 uncalibrated replay · {model}", "גרסה 3, שחזור ללא כיול · {model}"],
    model_regime: ["Market regime", "מצב השוק"],
    model_relative: ["Relative strength", "חוזק יחסי מול השוק"],
    model_breadth: ["Market breadth", "רוחב השוק"],
    model_quality: ["Breakout quality", "איכות הפריצה"],
    model_compression: ["Range and volatility compression", "התכווצות טווח ותנודתיות"],
    model_peers: ["Peer behavior", "התנהגות מניות דומות"],
    model_failures: ["Past breakout failures", "פריצות כושלות בעבר"],
    model_combined: ["All seven families", "כל שבע המשפחות"],
    model_lightgbm: ["LightGBM", "LightGBM"],
    model_xgboost: ["XGBoost", "XGBoost"],
    model_catboost: ["CatBoost", "CatBoost"],
    model_experts: ["Regime-specific models", "מודלים לפי מצב שוק"],
    model_vote: ["Equal-weight ensemble", "שילוב מודלים במשקל שווה"],
    model_adaptive: ["Adaptive-weight ensemble", "שילוב מודלים במשקל מסתגל"],
    model_bayes: ["Bayesian calibration", "כיול בייסיאני"],
    model_sigmoid: ["Sigmoid calibration", "כיול סיגמואידי"],
    feature_market_return: ["Market return", "תשואת השוק"],
    feature_market_volatility: ["Market volatility", "תנודתיות השוק"],
    feature_relative_5: ["Relative return · 5 sessions", "תשואה יחסית · 5 ימי מסחר"],
    feature_relative_20: ["Relative return · 20 sessions", "תשואה יחסית · 20 ימי מסחר"],
    feature_advance_share: ["Share of advancing stocks", "שיעור המניות העולות"],
    feature_above_average: ["Share above moving average", "שיעור המניות מעל הממוצע הנע"],
    feature_close_location: ["Close within daily range", "מיקום הסגירה בטווח היומי"],
    feature_consolidation: ["Price consolidation", "דשדוש המחיר"],
    feature_volume_surge: ["Volume surge", "זינוק בנפח המסחר"],
    feature_range_ratio: ["Trading range ratio", "יחס טווחי המסחר"],
    feature_vol_ratio: ["Volatility ratio", "יחס התנודתיות"],
    feature_peer_return: ["Peer return", "תשואת מניות דומות"],
    feature_peer_correlation: ["Peer correlation", "מתאם עם מניות דומות"],
    feature_failure_rate: ["Share of past alerts closing back at or below breakout", "שיעור האיתותים הקודמים שנסגרו שוב ברמת הפריצה או מתחתיה"],
    feature_failure_count: ["Past alerts without a gain", "מספר האיתותים הקודמים ללא עלייה"],
    v5_subtitle: ["V5 tests whether earnings filing timing and market volatility improve historical forecasts.", "גרסה 5 בודקת אם מועד הגשת דוחות כספיים ותנודתיות השוק משפרים תחזיות היסטוריות."],
    v5_idleNote: ["Run the fixed V5 protocol with local price, filing and volatility data.", "הריצו את פרוטוקול גרסה 5 הקבוע על נתוני מחירים, דוחות כספיים ותנודתיות מקומיים."],
    v5_reason_missing_history: ["Required verified evidence from V2, V3 or V4 is unavailable.", "ראיות מאומתות נדרשות מגרסאות 2, 3 או 4 אינן זמינות."],
    reason_missing_sources: ["Required local SEC filing or Cboe VIX data are unavailable. Restore the verified source files, then check the run status.", "נתוני דוחות ה־SEC או נתוני מדד VIX של Cboe הנדרשים אינם זמינים. שחזרו את קובצי המקור המאומתים ובדקו שוב את מצב ההרצה."],
    v5_rankingsNote: ["Matched forward tests. Lower Brier is better. Each candidate adds context to V4 range and volatility compression.", "בדיקות תיקוף קדימה על תצפיות תואמות. ציון ברייר נמוך יותר עדיף. כל מועמד מוסיף נתוני הקשר להתכווצות הטווח והתנודתיות של גרסה 4."],
    coverageTitle: ["Source coverage", "כיסוי מקורות הנתונים"],
    coverageNote: ["Among {eligible} eligible alerts. Alerts with missing inputs stay in the evaluation.", "מתוך {eligible} איתותים כשירים. איתותים עם נתונים חסרים נשארים בבדיקה."],
    coverageEarnings: ["Prior results filing", "דיווח תוצאות קודם"],
    coverageVix: ["Prior VIX close and change", "סגירה ושינוי קודמים במדד VIX"],
    coverageBoth: ["Both sources", "שני המקורות"],
    gainV4: ["Gain vs. best V4", "שיפור לעומת גרסה 4 הטובה ביותר"],
    v5_rankedControl: ["Best V4 control on this sample · {control}", "הביקורת הטובה ביותר מגרסה 4 במדגם · {control}"],
    control_v4: ["V4 · {model}", "גרסה 4 · {model}"],
    model_earnings: ["Earnings filing timing", "מועד דיווח התוצאות"],
    model_volatility: ["Market volatility (VIX)", "תנודתיות השוק (VIX)"],
    model_joint: ["Earnings filing timing and VIX", "מועד דיווח התוצאות ומדד VIX"],
    feature_filing_age: ["Days since prior results filing", "ימים מאז דיווח התוצאות הקודם"],
    feature_vix_close: ["Prior VIX close (points)", "שער הסגירה הקודם של מדד VIX (נקודות)"],
    feature_vix_change: ["Prior VIX change over 5 sessions (points)", "שינוי קודם במדד VIX ב־5 ימי מסחר (נקודות)"],
    v5_helpRun: ["Start runs the fixed local test. It needs the historical NASDAQ-100 file, verified V2–V4 evidence, local SEC and Cboe source files, and the training packages. Stop pauses after the current checkpoint. Resume uses saved progress. Closing the page leaves the worker running.", "התחלה מפעילה את הבדיקה המקומית הקבועה. נדרשים קובץ נאסד״ק 100 ההיסטורי, ראיות מאומתות מגרסאות 2 עד 4, קובצי המקור המקומיים של SEC ו־Cboe וחבילות האימון. עצירה משהה את האימון לאחר נקודת הביקורת הנוכחית. חידוש ממשיך מההתקדמות שנשמרה. סגירת הדף משאירה את האימון פועל."],
    v5_helpResults: ["Choose Standard or Guarded. Matched Brier is mean squared probability error on alerts shared with the controls. All eligible Brier includes every eligible alert. The target of 0.15 or lower requires data that have never been examined.", "בחרו מדגם רגיל או מסונן. ברייר על תצפיות תואמות הוא ממוצע ריבועי השגיאות בהסתברויות לאיתותים המשותפים לביקורות. ברייר על כלל התצפיות הכשירות כולל כל איתות כשיר. יעד של 0.15 ומטה דורש נתונים שמעולם לא נבדקו."],
    v5_helpControls: ["Expand Historical controls and paired comparisons and choose one of 34 controls, including all 16 V4 models. Positive gain means lower matched Brier. The 95% intervals use paired quarterly resampling. Controls show an all-eligible score when they cover every eligible alert.", "פתחו את ביקורות היסטוריות והשוואות מזווגות ובחרו ביקורת אחת מתוך 34, כולל כל 16 המודלים של גרסה 4. שיפור חיובי מציין ברייר נמוך יותר על תצפיות תואמות. רווחי הסמך של 95% מבוססים על דגימה חוזרת של רבעונים מזווגים. ציון ביקורת על כלל התצפיות מוצג עבור ביקורת שמכסה כל איתות כשיר."],
    helpSourcesTitle: ["Read source coverage", "קריאת כיסוי מקורות הנתונים"],
    helpSources: ["Filing timing counts calendar days since the latest original SEC Form 8-K Item 2.02 results filing in ZipLime, using the later of its filing and public availability dates. The filing must be from 1 to 120 days before the alert day. The VIX count requires the previous session’s Cboe VIX close and its change from five sessions earlier, both in index points. Alerts with missing inputs stay in the sample. The models flag missing inputs and fill them with training medians, using zero if no training value is available.", "מרחק הזמן מהדיווח נמדד בימים קלנדריים מהדיווח המקורי העדכני ביותר על תוצאות בטופס 8-K של SEC, סעיף 2.02, במאגר ZipLime. המדידה משתמשת במועד המאוחר מבין תאריך ההגשה ותאריך הזמינות לציבור, בטווח של יום עד 120 ימים לפני יום האיתות. כיסוי מדד VIX דורש את שער הסגירה ביום המסחר הקודם ואת השינוי לעומת הסגירה חמישה ימי מסחר קודם לכן, לפי נתוני Cboe. שני הערכים נמדדים בנקודות מדד. איתותים עם נתונים חסרים נשארים במדגם. המודלים מסמנים נתונים חסרים ומשלימים אותם בחציון מנתוני האימון, או באפס אם אין ערך זמין באימון."],
  };

  const $ = id => document.getElementById(id);
  const language = () => document.documentElement.lang;
  function t(key, args = {}) {
    const v5Copy = isV5 ? copy[`v5_${key}`] : undefined;
    const comparisonCopy = hasPairedControls ? copy[`v4_${key}`] : undefined;
    const localized = (v5Copy ?? comparisonCopy ?? copy[key])?.[language() === "he" ? 1 : 0] ?? "—";
    return localized.replace(/\{(\w+)\}/g, (_, name) => args[name] ?? "—");
  }
  const count = new Intl.NumberFormat("en-GB");
  const decimal = new Intl.NumberFormat("en-GB", { minimumFractionDigits: 4, maximumFractionDigits: 7 });
  const signedDecimal = new Intl.NumberFormat("en-GB", {
    minimumFractionDigits: 4, maximumFractionDigits: 7, signDisplay: "exceptZero",
  });
  const number = value => Number.isFinite(value) ? count.format(value) : "—";
  const score = value => Number.isFinite(value) ? decimal.format(value) : "—";
  function signed(value) {
    if (!Number.isFinite(value)) return "—";
    if (hasPairedControls) return signedDecimal.format(value);
    return value > 0 ? `+${score(value)}` : score(value);
  }
  const isolate = value => node("bdi", value, { dir: "ltr" });
  const reason = code => t(Object.hasOwn(copy, `reason_${code}`) ? `reason_${code}` : "reason_internal");
  const interval = comparison => Number.isFinite(comparison?.lo) && Number.isFinite(comparison?.hi) ?
    `${signed(comparison.lo)} … ${signed(comparison.hi)}` : "—";

  function modelName(model) {
    return t(`model_${model}`);
  }

  function controlName(key) {
    const match = /^(cycle|origin)_(\d+)$/.exec(key);
    if (match) return t(`control_${match[1]}`, { id: `\u2066${match[2]}\u2069` });
    const v3 = /^(v3|raw)_(.+)$/.exec(key);
    if (isV5 && v4Models.has(key)) return t("control_v4", { model: modelName(key) });
    return v3 ? t(`control_${v3[1]}`, { model: modelName(v3[2]) }) : t(`control_${key}`);
  }

  function node(tag, value, attrs = {}) {
    const result = document.createElement(tag);
    if (value !== undefined) result.textContent = value;
    for (const [name, attribute] of Object.entries(attrs)) result.setAttribute(name, attribute);
    return result;
  }

  function update(id, value) {
    if ($(id).textContent !== value) $(id).textContent = value;
  }

  function table(target, label, headers, rows) {
    const old = $(target).firstElementChild;
    const reflows = hasPairedControls || target !== "v3-control-table";
    const wrap = node("div", undefined, {
      class: reflows ? "table-scroll v3-reflow-table" : "table-scroll",
      role: "region", "aria-label": t(label), tabindex: "0",
    });
    const content = node("table", undefined, { role: "table", "aria-label": t(label) });
    const thead = content.createTHead();
    thead.setAttribute("role", "rowgroup");
    const head = thead.insertRow();
    head.setAttribute("role", "row");
    for (const column of headers) {
      const th = node("th", t(column), { role: "columnheader", scope: "col" });
      if (label === "rankings" && column === "matchedBrier") th.setAttribute("aria-sort", "ascending");
      head.append(th);
    }
    const body = content.createTBody();
    body.setAttribute("role", "rowgroup");
    for (const [name, ...values] of rows) {
      const row = body.insertRow();
      row.setAttribute("role", "row");
      const cell = node("th", typeof name === "string" ? name : undefined, { role: "rowheader", scope: "row" });
      if (name instanceof Node) cell.append(name);
      row.append(cell);
      for (const [index, value] of values.entries()) {
        const cell = row.insertCell();
        cell.setAttribute("role", "cell");
        if (reflows && !(value instanceof Node)) {
          cell.append(node("span", t(headers[index + 1]), { class: "v3-cell-label", "aria-hidden": "true" }));
        }
        if (value instanceof Node) cell.append(value);
        else {
          cell.className = "number";
          cell.append(isolate(value));
        }
      }
    }
    const restoreFocus = old && document.activeElement === old;
    $(target).replaceChildren(wrap);
    wrap.append(content);
    if (old) wrap.scrollLeft = old.scrollLeft;
    if (restoreFocus) wrap.focus({ preventScroll: true });
  }

  function mount() {
    const template = $("v3-template").content.cloneNode(true);
    for (const [selector, show] of [["[data-v4-only]", isV4], ["[data-v5-only]", isV5], ["[data-v4-v5]", hasPairedControls]]) {
      template.querySelectorAll(selector).forEach(target => { target.hidden = !show; });
    }
    const brand = document.querySelector(".brand");
    brand.setAttribute("aria-label", `F-014 V${version}`);
    brand.lastElementChild.textContent = `V${version}`;
    for (const [selector, id] of [[".masthead h1", "v3-title"], [".masthead p", "v3-subtitle"]]) {
      const target = document.querySelector(selector);
      target.removeAttribute("data-text");
      target.id = id;
    }
    const archive = template.getElementById("v3-legacy");
    archive.append(document.querySelector(".masthead .connection"), $("notice"),
      document.querySelector(".evidence"), document.querySelector(".history"));
    document.querySelector(".masthead").append(template.getElementById("v3-connection"));
    document.querySelector(".run-grid").hidden = true;
    document.querySelector("#help-dialog .help-content").replaceWith(template.getElementById("v3-help"));
    document.getElementById("main").append(template);
  }

  const token = document.querySelector('meta[name="token"]').content;
  let status;
  let connection = "waiting";
  let pending = false;
  let request;
  let timer;
  let feedback;
  let notice;
  let sample = "standard";
  let selectedModel;
  let candidates = "all";
  let selectedControl;
  let resultsKey;
  let plotObserver;

  const allowedAction = () => ["stop", "resume", "start"].find(action => status?.[`can_${action}`]);

  function renderStatus() {
    const state = status?.state ?? "unknown";
    const action = allowedAction();
    const notes = { idle: "idleNote", running: "runningNote", stopping: "stoppingNote", paused: "pausedNote", finished: "finishedNote" };
    const stateLabel = `state_${state}`;
    update("v3-state", t(Object.hasOwn(copy, stateLabel) ? stateLabel : "state_unknown"));
    $("v3-state").dataset.tone = state === "running" ? "ok" :
      ["failed", "blocked"].includes(state) ? "warning" : "";
    update("v3-state-note", status?.reason ? reason(status.reason) : t(notes[state] ?? "waiting"));
    update("v3-connection-text", t(connection));
    $("v3-connection").dataset.tone = connection;
    $("v3-retry").hidden = connection !== "offline";
    $("v3-retry").setAttribute("aria-disabled", String(Boolean(request)));
    $("v3-action").dataset.action = action ?? "";
    $("v3-action").setAttribute("aria-disabled", String(!action || pending || connection !== "online"));
    const inactiveAction = state === "finished" ? "closed" : status ? "unavailable" : "start";
    update("v3-action", t(pending ? "pending" : action ?? inactiveAction));
    update("v3-feedback", feedback ? t(feedback) : "");
    let message = notice ? reason(notice) : connection === "offline" ? t("reconnect") : "";
    if (status && connection === "offline" && !notice) message += ` ${t("staleResults")}`;
    update("v3-notice", message);
    $("v3-notice").hidden = !message;

    const progress = $("v3-progress");
    const done = status?.done ?? 0;
    const total = status?.total ?? 12;
    progress.max = total;
    progress.value = done;
    update("v3-progress-count", `${number(done)} / ${number(total)}`);
    const stage = status?.stage;
    const parts = [];
    if (state === "finished") parts.push(t("directorClosed"));
    if (state === "paused" && stage) parts.push(t("lastCheckpoint"));
    if (["running", "stopping", "paused"].includes(state)) {
      if (stage) parts.push(t(stage === "model" ? "modelStage" : stage));
      if (status?.mode) parts.push(t(status.mode));
      if (Number.isInteger(status?.year)) parts.push(`\u2066${status.year}\u2069`);
    }
    update("v3-stage", parts.join(" · "));

    const empty = !status && connection === "waiting" ? "waiting" :
      ["failed", "blocked", "finished"].includes(state) ? "noEvidence" : "noResults";
    update("v3-empty", t(empty));
  }

  function renderCopy() {
    document.title = `F-014 V${version} · ${t("title")}`;
    update("v3-title", t("title"));
    update("v3-subtitle", t("subtitle"));
    for (const target of document.querySelectorAll("[data-v3-text]")) {
      target.textContent = t(target.dataset.v3Text);
    }
  }

  function fillMetrics(report, best) {
    const pairs = [
      ["matched", number(report.matched), `${t("totalEligible")} · \u2066${number(report.eligible)}\u2069`],
      ["bestModel", score(best.brier), modelName(best.model)],
      ["bestControl", score(report.controls[report.best_control]), controlName(report.best_control)],
    ];
    const boxes = pairs.map(([label, value, subtitle]) => {
      const box = node("div");
      const data = node("dd");
      data.append(isolate(value), node("small", subtitle));
      box.append(node("dt", t(label)), data);
      return box;
    });
    $("v3-metrics").replaceChildren(...boxes);
  }

  function fillCoverage(report) {
    update("v5-coverage-note", t("coverageNote", { eligible: `\u2066${number(report.eligible)}\u2069` }));
    const rows = [["earnings", "coverageEarnings"], ["vix", "coverageVix"], ["both", "coverageBoth"]];
    $("v5-coverage-counts").replaceChildren(...rows.map(([key, label]) => {
      const row = node("div");
      const value = node("dd");
      value.append(isolate(number(report.coverage?.[key])));
      row.append(node("dt", t(label)), value);
      return row;
    }));
  }

  function fillRankings(report, rankings) {
    const controls = Object.entries(report.controls)
      .sort((a, b) => (a[1] ?? Infinity) - (b[1] ?? Infinity));
    if (hasPairedControls) fillPairedRankings(report, rankings, controls);
    else {
      const rows = rankings.map((model, i) => [
        isolate(number(i + 1)), node("span", modelName(model.model)), score(model.brier), score(model.all_brier),
        signed(model.gain), interval(model),
      ]);
      table("v3-rankings-table", "rankings", ["rank", "model", "matchedBrier", "allBrier", "gain", "interval"], rows);
    }
    const headers = hasPairedControls ? ["control", "matchedBrier", "allBrier"] : ["control", "matchedBrier"];
    table("v3-control-table", hasPairedControls ? "controlTable" : "controlScores", headers,
      controls.map(([key, value]) => [controlName(key), score(value),
        ...(hasPairedControls ? [score(report.all_controls?.[key])] : [])]));
  }

  function showCandidate(model) {
    return !isV4 || candidates === "all" || singleFamilies.has(model.model);
  }

  function fillPairedRankings(report, rankings, controls) {
    const bestEarlierModel = controls.find(([key, value]) => Number.isFinite(value) &&
      (isV5 ? v4Models.has(key) : key.startsWith("v3_")))?.[0];
    $("v4-ranked-control").hidden = !bestEarlierModel;
    if (bestEarlierModel) {
      const name = modelName(isV5 ? bestEarlierModel : bestEarlierModel.slice(3));
      update("v4-ranked-control", t("rankedControl", { control: name }));
    }
    const rows = rankings.map((model, rank) => ({ model, rank: rank + 1 }))
      .filter(({ model }) => showCandidate(model))
      .map(({ model, rank }) => [
        modelName(model.model), number(rank), score(model.brier), score(model.all_brier),
        signed(model.comparisons?.cycle_3?.gain), signed(model.comparisons?.[bestEarlierModel]?.gain),
        signed(model.gain), interval(model),
      ]);
    if (rows.length) {
      table("v3-rankings-table", "rankings",
        ["model", "rank", "matchedBrier", "allBrier", "gainCycle3", isV5 ? "gainV4" : "gainV3", "gain", "interval"], rows);
    } else {
      $("v3-rankings-table").replaceChildren(node("p", t("noCandidates"), { class: "empty" }));
    }
    const select = $("v4-control");
    select.replaceChildren(...controls.map(([key]) => node("option", controlName(key), { value: key })));
    select.value = Object.hasOwn(report.controls, selectedControl) ? selectedControl : report.best_control;
    $("v4-paired").hidden = !controls.length;
    fillPairedComparisons(rankings);
  }

  function fillPairedComparisons(rankings) {
    const control = $("v4-control").value;
    const rows = rankings.filter(showCandidate).map(model => {
      const comparison = model.comparisons?.[control];
      return [modelName(model.model), signed(comparison?.gain), interval(comparison)];
    });
    if (rows.length) {
      table("v4-paired-table", "pairedComparisons", ["model", "pairedGain", "interval"], rows);
    } else {
      $("v4-paired-table").replaceChildren(node("p", t("noCandidates"), { class: "empty" }));
    }
  }

  function fillDiagnosis(diagnosis) {
    const rows = (diagnosis ?? []).map(row => {
      const available = Number.isFinite(row.raw_brier) && Number.isFinite(row.calibrated_brier);
      return [modelName(row.model), number(row.matched), score(row.raw_brier), score(row.calibrated_brier),
        signed(available ? row.raw_brier - row.calibrated_brier : undefined)];
    });
    const target = $("v4-diagnosis-content");
    update("v4-diagnosis-note", rows.length ? t("diagnosisNote") : t("noChartData"));
    if (rows.length) {
      table(target.id, "diagnosisTitle", ["model", "matched", "rawBrier", "calibratedBrier", "calibrationGain"], rows);
    } else {
      target.replaceChildren();
    }
  }

  function rankedModels(report) {
    return report?.rankings?.filter(model => Number.isFinite(model.brier)).sort((a, b) => a.brier - b.brier) ?? [];
  }

  function importanceChart(importance) {
    const values = Object.entries(importance).filter(([, value]) => Number.isFinite(value)).sort((a, b) => b[1] - a[1]);
    if (!values.length) {
      $("v3-importance-table").replaceChildren(node("p", t("noChartData"), { class: "empty" }));
      return;
    }
    const bound = Math.max(...values.map(([, value]) => Math.abs(value))) || 1;
    const list = node("dl", undefined, { class: "v3-feature-bars", "aria-label": t("importance") });
    for (const [feature, value] of values) {
      const row = node("div");
      const data = node("dd");
      const track = node("span", undefined, { class: "v3-bar-track", "aria-hidden": "true", dir: "ltr" });
      const bar = node("span", undefined, { class: "v3-bar", "data-sign": value < 0 ? "negative" : "positive" });
      bar.style.inlineSize = `${Math.abs(value / bound) * 50}%`;
      track.append(bar);
      data.append(isolate(signed(value)), track);
      row.append(node("dt", t(`feature_${feature}`)), data);
      list.append(row);
    }
    $("v3-importance-table").replaceChildren(list);
  }

  const color = ["#12624f", "#435684"];

  function draw(canvas, rows, { xKey, xLabel, series }) {
    const context = canvas.getContext("2d");
    const width = canvas.clientWidth;
    if (!context || !width) return;
    const height = canvas.clientHeight;
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    context.scale(ratio, ratio);

    const left = 45;
    const right = width - 26;
    const bottom = height - 50;
    const top = 16;
    const yValues = rows.flatMap(row => series.map(({ key }) => row[key])).filter(Number.isFinite);
    if (!yValues.length) return;
    const low = Math.min(...yValues);
    const high = Math.max(...yValues);
    const padding = Math.max((high - low) * .12, .001);
    const minY = Math.max(0, low - padding);
    const maxY = high + padding;
    const minX = rows[0][xKey];
    const maxX = rows.at(-1)[xKey];
    const x = v => maxX === minX ? (left + right) / 2 : left + (v - minX) / (maxX - minX) * (right - left);
    const y = v => bottom - (v - minY) / (maxY - minY) * (bottom - top);

    context.font = "12px system-ui";
    context.fillStyle = "#476367";
    context.strokeStyle = "#cedbd8";
    context.textAlign = "right";
    const tickSize = (maxY - minY) / 4;
    const precision = Math.max(2, Math.ceil(-Math.log10(tickSize)));
    for (let tick = 0; tick <= 4; tick++) {
      const value = minY + tickSize * tick;
      const yTick = y(value);
      context.fillText(value.toFixed(precision), left - 8, yTick + 4);
      context.beginPath();
      context.moveTo(left, yTick);
      context.lineTo(right, yTick);
      context.stroke();
    }
    context.textAlign = "center";
    const seen = new Set();
    const tryLabel = (value, force = false) => {
      const position = x(value);
      if (!force && [...seen].some(prior => Math.abs(position - prior) < 55)) return;
      if (seen.has(position)) return;
      context.fillText(xKey === "year" ? String(value) : number(value), position, bottom + 20);
      seen.add(position);
    };
    tryLabel(minX, true);
    if (right - left >= 55) tryLabel(maxX, true);
    for (const row of rows) tryLabel(row[xKey]);
    context.direction = language() === "he" ? "rtl" : "ltr";
    context.fillText(t(xLabel), (left + right) / 2, height - 8);
    context.direction = "ltr";

    for (const [index, { key }] of series.entries()) {
      context.lineWidth = 2;
      context.strokeStyle = color[index];
      context.fillStyle = color[index];
      context.setLineDash(index === 1 ? [5, 4] : []);
      context.beginPath();
      let started = false;
      let previousYear;
      for (const row of rows) {
        if (Number.isFinite(row[key])) {
          const point = [x(row[xKey]), y(row[key])];
          if (started && row.year === previousYear + 1) context.lineTo(...point);
          else context.moveTo(...point);
          started = true;
        } else started = false;
        previousYear = row.year;
      }
      context.stroke();
      context.setLineDash([]);
      for (const row of rows) {
        if (!Number.isFinite(row[key])) continue;
        const centerX = x(row[xKey]);
        const centerY = y(row[key]);
        if (index === 1) context.fillRect(centerX - 3, centerY - 3, 6, 6);
        else {
          context.beginPath();
          context.arc(centerX, centerY, 3.6, 0, 2 * Math.PI);
          context.fill();
        }
      }
    }
  }

  function lineChart(target, label, rows, settings) {
    if (!rows.length || !rows.some(row => settings.series.some(({ key }) => Number.isFinite(row[key])))) {
      $(target).replaceChildren(node("p", t("noChartData"), { class: "empty" }));
      return;
    }
    const canvas = node("canvas", undefined, { role: "img", "aria-label": t(label) });
    const legend = node("figcaption", undefined, { class: "v3-legend" });
    settings.series.forEach(({ label }, index) => {
      const entry = node("span");
      entry.append(node("i", undefined, { "aria-hidden": "true", "data-series": index }), document.createTextNode(t(label)));
      legend.append(entry);
    });
    $(target).replaceChildren(legend, canvas);
    const redraw = () => draw(canvas, rows, settings);
    plotObserver.observe(canvas);
    canvas.v3Redraw = redraw;
    redraw();
  }

  function fillDiagnostics(model) {
    const rows = model.curve.filter(row => Number.isInteger(row.year)).sort((a, b) => a.year - b.year);
    const historySeries = [{ key: "brier", label: "forwardBrier" }, { key: "control_brier", label: "controlBrier" }];
    const fitSeries = [{ key: "brier", label: "forwardBrier" }, { key: "train_brier", label: "trainBrier" }];
    renderPlot("history", rows, { xKey: "year", xLabel: "year", series: historySeries });
    renderPlot("curve", rows.filter(row => Number.isFinite(row.train_n)).sort((a, b) => a.train_n - b.train_n),
      { xKey: "train_n", xLabel: "trainingCount", series: fitSeries });
    importanceChart(model.importance);
  }

  function renderPlot(name, rows, settings) {
    lineChart(`v3-${name}-chart`, name, rows, settings);
    const headers = ["year", "trainingCount", ...settings.series.map(({ label }) => label), "matched"];
    const records = rows.map(row => [isolate(String(row.year)), number(row.train_n),
      ...settings.series.map(({ key }) => score(row[key])), number(row.matched)]);
    table(`v3-${name}-table`, name, headers, records);
  }

  function renderResults() {
    const report = status?.results?.[sample];
    const gates = Object.values(status?.historical_gates ?? {});
    const noImprovement = gates.length && !gates.some(Boolean);
    $("v3-rankings-verdict").hidden = !noImprovement;
    const key = JSON.stringify([language(), report, selectedModel, candidates]);
    if (key === resultsKey) return;
    resultsKey = key;
    const rankings = rankedModels(report);
    const best = rankings[0];
    $("v3-sample").disabled = !status?.results;
    $("v3-results").hidden = !best;
    $("v3-empty").hidden = Boolean(best);
    $("v3-diagnostics").hidden = !best;
    if (isV4) {
      $("v4-candidates").disabled = !best;
      $("v4-diagnosis").hidden = !best;
    }
    plotObserver.disconnect();
    if (!best) return;
    const model = rankings.find(model => model.model === selectedModel) ?? best;
    const select = $("v3-model");
    const options = rankings.map(row => node("option", modelName(row.model), { value: row.model }));
    select.replaceChildren(...options);
    select.value = model.model;
    fillMetrics(report, best);
    fillRankings(report, rankings);
    if (isV4) fillDiagnosis(report.diagnosis);
    if (isV5) fillCoverage(report);
    fillDiagnostics(model);
  }

  function render() {
    renderStatus();
    renderResults();
  }

  async function api(path, options = {}) {
    const response = await fetch(`/api/v${version}/${path}`, {
      cache: "no-store", ...options,
      headers: { "X-Research-Token": token, ...options.headers },
    });
    const payload = await response.json();
    if (!response.ok || payload?.error) throw new Error(payload?.error ?? "internal");
    if (!Number.isInteger(payload?.revision) || typeof payload?.state !== "string") throw new Error("internal");
    return payload;
  }

  async function refresh() {
    if (pending || request) return;
    clearTimeout(timer);
    const current = new AbortController();
    request = current;
    renderStatus();
    try {
      const next = await api("status", { signal: AbortSignal.any([current.signal, AbortSignal.timeout(9000)]) });
      if (request !== current) return;
      if (status?.state && next.state !== status.state) feedback = undefined;
      status = next;
      connection = "online";
      if (notice === "unauthorized") notice = undefined;
    } catch (error) {
      if (request !== current) return;
      connection = "offline";
      if (error.message === "unauthorized") notice = "unauthorized";
    } finally {
      if (request === current) {
        request = undefined;
        const focusedRetry = document.activeElement === $("v3-retry");
        render();
        if (focusedRetry && connection === "online") $("v3-action").focus({ preventScroll: true });
        timer = setTimeout(refresh, ["running", "stopping"].includes(status?.state) ? 1350 : 4000);
      }
    }
  }

  async function act() {
    const action = allowedAction();
    if (!action || pending || connection !== "online") return;
    clearTimeout(timer);
    request?.abort();
    request = undefined;
    pending = true;
    notice = undefined;
    feedback = undefined;
    renderStatus();
    try {
      status = await api(action, {
        method: "POST", signal: AbortSignal.timeout(9000), headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ revision: status.revision }),
      });
      feedback = `${action}Ok`;
    } catch (error) {
      notice = error.message;
      connection = "offline";
    } finally {
      pending = false;
      render();
      refresh();
    }
  }

  mount();
  plotObserver = new ResizeObserver(entries => entries.forEach(({ target }) => target.v3Redraw?.()));
  $("v3-action").addEventListener("click", act);
  $("v3-retry").addEventListener("click", () => {
    if (!request) refresh();
  });
  $("v3-sample").addEventListener("change", event => {
    sample = event.target.value;
    renderResults();
  });
  $("v3-model").addEventListener("change", event => {
    selectedModel = event.target.value;
    renderResults();
  });
  if (isV4) {
    $("v4-candidates").addEventListener("change", event => {
      candidates = event.target.value;
      renderResults();
    });
  }
  if (hasPairedControls) {
    $("v4-control").addEventListener("change", event => {
      selectedControl = event.target.value;
      fillPairedComparisons(rankedModels(status?.results?.[sample]));
    });
  }
  new MutationObserver(() => {
    renderCopy();
    render();
  }).observe(document.documentElement, { attributes: true, attributeFilter: ["lang"] });
  renderCopy();
  render();
  refresh();
})();
