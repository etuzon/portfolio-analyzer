/* Read-only allocations from one shared history sample and explicit assumptions. */
let optimizationView = {
  version: 0, operation: 0, loading: false, calculating: false, data: null, result: null,
  accounts: [], currencies: [], selected: [], overrides: {}, initialized: false,
  drafts: {}, assetsOpen: true, activePoint: "solution", error: "", message: "",
  config: {account_id: "", period: "3y", currency: "", objective: "min_variance", max_weight_percent: "100", risk_free_rate_percent: "0", target_return_percent: "", shrinkage_percent: "10"},
};
const OPTIMIZATION_HE = Object.freeze({
  "Scope and saved history":"טווח החישוב והיסטוריה שמורה",
  "Reload reads saved prices only. Use dashboard Refresh or Prices to maintain history.":"טעינה מחדש קוראת מחירים שמורים בלבד. לעדכון ההיסטוריה השתמשו ברענון בלוח הבקרה או במחירים.",
  "Currency selects quoted assets; no currency conversion or hedging is performed.":"המטבע קובע אילו נכסים נכללים לפי מטבע המחיר שלהם; לא מתבצעת המרת מטבע או הגנה ממטבע.",
  "Assets and return assumptions":"נכסים והנחות תשואה",
  "{selected} selected · {eligible} eligible":"נבחרו {selected} · מתאימים {eligible}",
  "Only one asset is eligible in this scope. Choose another account or currency, or maintain saved history for another holding.":"רק נכס אחד מתאים בטווח הזה. בחרו חשבון או מטבע אחר, או השלימו היסטוריה שמורה להחזקה נוספת.",
  "Select at least one more asset in this currency.":"בחרו לפחות נכס נוסף אחד במטבע הזה.",
  "Saved history":"היסטוריה שמורה",
  "Expected annual return %":"תשואה שנתית מוערכת %",
  "Optional override":"הנחה חלופית לפי בחירה",
  "Historical estimate":"אומדן היסטורי",
  "Leave blank for the historical estimate. Enter 5 for 5%, or 0 for a zero-return assumption.":"השאירו ריק לשימוש באומדן ההיסטורי. הזינו 5 עבור 5%, או 0 להנחת תשואה אפסית.",
  "At least {count} matching weekly returns are required. Saved price counts are observations, not matching weekly returns.":"נדרשות לפחות {count} תשואות שבועיות תואמות. מספר המחירים השמורים מציין תצפיות, ולא תשואות שבועיות תואמות.",
  "History requires {count} matching weekly returns":"להיסטוריה נדרשות {count} תשואות שבועיות תואמות",
  "Current weights in the asset list cover all displayed long holdings in this currency. Results compare only the selected assets.":"המשקלים הנוכחיים ברשימת הנכסים כוללים את כל החזקות הלונג המוצגות במטבע הזה. התוצאות משוות רק בין הנכסים שנבחרו.",
  "Allocation settings":"הגדרות ההקצאה",
  "This is an upper limit for each asset, not a target weight. An optimized asset may receive 0%.":"זהו גבול עליון לכל נכס, ולא משקל יעד. נכס בהקצאה המחושבת עשוי לקבל 0%.",
  "With {count} selected assets, a cap of at least {percent}% can accommodate 100%.":"כאשר נבחרו {count} נכסים, משקל מרבי של {percent}% לפחות מאפשר להקצות 100%.",
  "Used for Sharpe ratios and maximum-Sharpe optimization.":"משמש לחישוב יחסי שארפ ולאופטימיזציה לפי יחס שארפ מרבי.",
  "The allocation must meet at least this annual return assumption.":"ההקצאה נדרשת לעמוד לפחות בהנחת התשואה השנתית הזו.",
  "Enter a maximum weight greater than 0 and no more than 100%.":"הזינו משקל מרבי גדול מ־0 ועד 100%.",
  "Enter a risk-free rate from -10000% to 10000% per year.":"הזינו ריבית חסרת סיכון בין ‎-10000% ל־10000% לשנה.",
  "Enter covariance shrinkage from 0% to 100%.":"הזינו כיווץ מטריצת שונות משותפת בין 0% ל־100%.",
  "Enter annual return overrides from -10000% to 10000%, or leave them blank.":"הזינו הנחות תשואה שנתית חלופיות בין ‎-10000% ל־10000%, או השאירו אותן ריקות.",
  "Cash, shorts, derivatives, unsupported assets and other currencies are outside this allocation.":"מזומן, שורטים, נגזרים, נכסים שאינם נתמכים ומטבעות אחרים אינם נכללים בהקצאה הזו.",
  "Investment account":"חשבון השקעות", "All investment accounts":"כל חשבונות ההשקעה", "Currency":"מטבע", "Choose currency":"בחירת מטבע", "History":"היסטוריה",
  "1 year":"שנה אחת", "3 years":"3 שנים", "5 years":"5 שנים", "Reload saved history":"טעינת היסטוריה שמורה מחדש",
  "Mean–Variance Optimization":"אופטימיזציית ממוצע–שונות", "Objective":"מטרת האופטימיזציה", "Minimum volatility":"תנודתיות מזערית", "Maximum Sharpe ratio":"יחס שארפ מרבי", "Target return":"תשואת יעד",
  "Maximum weight per asset %":"משקל מרבי לנכס %", "Risk-free rate per year %":"ריבית חסרת סיכון לשנה %", "Target return per year %":"תשואת יעד לשנה %", "Covariance shrinkage %":"כיווץ מטריצת השונות המשותפת %",
  "Optimize":"ביצוע אופטימיזציה", "Loading saved asset history…":"טוען היסטוריית נכסים שמורה…", "Calculating allocations…":"מחשב הקצאות…",
  "Could not load optimization inputs. Your assumptions are retained. Use Reload saved history to retry.":"לא ניתן לטעון נתונים לאופטימיזציה. ההנחות שהזנתם נשמרו. נסו שוב באמצעות טעינת היסטוריה שמורה מחדש.",
  "Could not calculate allocations. Your assumptions are retained. Use Optimize to retry.":"לא ניתן לחשב הקצאות. ההנחות שהזנתם נשמרו. נסו שוב באמצעות ביצוע אופטימיזציה.",
  "Assets and assumptions":"נכסים והנחות", "Choose 2 to 30 assets in one currency. Weights are long-only and total 100%.":"בחרו 2 עד 30 נכסים במטבע אחד. המשקלים הם ללונג בלבד ומסתכמים ב־100%.",
  "Select all available":"בחירת כל הנכסים הזמינים", "Clear selection":"ביטול הבחירה", "selected assets":"נכסים שנבחרו", "Minimum feasible cap":"המשקל המרבי המזערי האפשרי",
  "Asset":"נכס", "Select asset":"בחירת נכס", "Current weight in this currency":"משקל נוכחי במטבע זה", "Saved prices":"מחירים שמורים", "History basis":"בסיס ההיסטוריה", "Expected return override per year %":"הנחת תשואה חלופית לשנה %",
  "Use historical estimate":"שימוש באומדן היסטורי", "Provider adjusted close":"מחיר סגירה מתואם מהספק", "Unadjusted close":"מחיר סגירה לא מתואם", "Unavailable":"לא זמין", "No saved history":"אין היסטוריה שמורה", "Available":"זמין",
  "Enter a return override only when you want to replace that asset's historical annualized mean. Blank fields use the historical estimate.":"הזינו הנחת תשואה חלופית רק אם ברצונכם להחליף את הממוצע ההיסטורי השנתי של הנכס. שדות ריקים משתמשים באומדן ההיסטורי.",
  "Advanced estimation":"הנחות אמידה מתקדמות", "Shrinkage moves covariance toward its diagonal. At 0% the sample covariance is used; at 100% estimated cross-asset covariances are removed.":"כיווץ מקרב את מטריצת השונות המשותפת לאלכסון שלה. ב־0% נעשה שימוש במטריצה המדגמית; ב־100% מוסרות השונויות המשותפות המוערכות בין הנכסים.",
  "No eligible assets in this account and currency. Add supported long holdings and saved price history, or choose another scope.":"אין נכסים מתאימים בחשבון ובמטבע שנבחרו. הוסיפו החזקות לונג נתמכות והיסטוריית מחירים שמורה, או בחרו טווח אחר.",
  "Excluded holdings":"החזקות שלא נכללו", "Cash, shorts, derivatives and other currencies are outside this allocation. Current weights are normalized across selected eligible long assets only.":"מזומן, שורטים, נגזרים ומטבעות אחרים אינם נכללים בהקצאה זו. המשקלים הנוכחיים מנורמלים רק בין נכסי הלונג המתאימים שנבחרו.",
  "Select at least two assets and no more than 30.":"יש לבחור לפחות שני נכסים ולא יותר מ־30.", "Enter finite numeric assumptions. Weight cap must be greater than 0 and no more than 100; shrinkage must be from 0 to 100.":"יש להזין הנחות מספריות תקינות. המשקל המרבי חייב להיות גדול מ־0 ועד 100; הכיווץ חייב להיות בין 0 ל־100.",
  "The weight cap cannot accommodate all selected assets. Increase the cap or select more assets.":"המשקל המרבי אינו מאפשר להקצות 100% בין הנכסים שנבחרו. הגדילו אותו או בחרו נכסים נוספים.", "Enter a target return for the target-return objective.":"יש להזין תשואת יעד עבור מטרת תשואת יעד.",
  "Calculated allocation":"הקצאה מחושבת", "Frontier allocation":"הקצאה על החזית", "Current selected sleeve":"החלק הנבחר בתיק כיום", "Estimated annual return":"תשואה שנתית מוערכת", "Annualized volatility":"תנודתיות שנתית", "Sharpe ratio":"יחס שארפ",
  "Efficient frontier":"החזית היעילה", "Selected allocation":"הקצאה נבחרת", "View frontier allocations":"הצגת ההקצאות על החזית", "View weights":"הצגת משקלים", "Allocation":"הקצאה", "Expected return %":"תשואה מוערכת %", "Volatility %":"תנודתיות %", "Sharpe":"שארפ",
  "Choose a frontier point or a row below to inspect that allocation's weights.":"בחרו נקודה על החזית או שורה בטבלה כדי לבדוק את משקלי ההקצאה.", "Back to calculated allocation":"חזרה להקצאה המחושבת", "Portfolio weights":"משקלי התיק", "Current weight %":"משקל נוכחי %", "Optimized weight %":"משקל מחושב %", "Change in percentage points":"שינוי בנקודות אחוז",
  "Calculation history":"היסטוריית החישוב", "matching weekly returns":"תשואות שבועיות תואמות", "Actual sample":"המדגם בפועל", "Requested history":"ההיסטוריה המבוקשת", "Annualization":"המרה לשיעור שנתי", "weeks per year":"שבועות בשנה", "Feasible annual return range":"טווח התשואה השנתית האפשרי",
  "These are statistical estimates from saved history and your assumptions. Expected returns and allocations can change substantially with the sample. They do not predict future returns or assess personal suitability.":"אלה אומדנים סטטיסטיים המבוססים על היסטוריה שמורה ועל ההנחות שלכם. התשואות המוערכות וההקצאות עשויות להשתנות מאוד לפי המדגם. הן אינן מנבאות תשואות עתידיות ואינן בוחנות התאמה אישית.",
  "This calculation is read-only. It does not submit trades or change holdings.":"החישוב מיועד לניתוח בלבד. הוא אינו שולח עסקאות ואינו משנה החזקות.",
  "Inputs changed. Use Optimize to calculate again.":"הנתונים השתנו. השתמשו בביצוע אופטימיזציה לחישוב מחדש.",
  "Current selected-sleeve metrics are unavailable because current position values could not be established.":"נתוני החלק הנבחר בתיק כיום אינם זמינים, מכיוון שלא ניתן לקבוע שווי נוכחי להחזקות.",
  "Not enough matching weekly history. Choose a longer period, fewer assets or maintain more saved prices.":"אין מספיק היסטוריה שבועית תואמת. בחרו תקופה ארוכה יותר או פחות נכסים, או הוסיפו מחירים שמורים.",
  "The requested target return is outside the feasible range for these assets and constraints.":"תשואת היעד המבוקשת נמצאת מחוץ לטווח האפשרי עבור הנכסים והאילוצים שנבחרו.",
  "No portfolio has positive estimated excess return over the chosen risk-free rate. Choose another rate, objective or return assumptions.":"אין תיק עם תשואה עודפת מוערכת חיובית מעל הריבית חסרת הסיכון שנבחרה. בחרו ריבית אחרת, מטרה אחרת או הנחות תשואה אחרות.",
  "The solver could not establish a valid allocation under these constraints. Adjust assumptions and retry.":"הפותר לא הצליח לקבוע הקצאה תקינה תחת האילוצים האלה. שנו את ההנחות ונסו שוב.",
  "Currency histories cannot be combined without historical FX. Select assets in one currency.":"לא ניתן לשלב היסטוריות במטבעות שונים ללא שערי חליפין היסטוריים. בחרו נכסים במטבע אחד.",
  "The selected account is no longer available. Choose another account.":"החשבון שנבחר אינו זמין עוד. בחרו חשבון אחר.", "The selected asset is no longer available. Reload saved history and review the selection.":"הנכס שנבחר אינו זמין עוד. טענו מחדש את ההיסטוריה השמורה ובדקו את הבחירה.",
  "The selected period or objective is invalid. Review the controls and retry.":"התקופה או המטרה שנבחרו אינן תקינות. בדקו את הבחירות ונסו שוב.",
  "Unadjusted prices are used consistently across all selected assets. Splits and dividends may affect the estimates.":"מחירים לא מתואמים משמשים באופן עקבי לכל הנכסים שנבחרו. פיצולי מניות ודיבידנדים עשויים להשפיע על האומדנים.",
  "Fewer than 52 matching weekly returns are available. Estimates rely on limited history.":"זמינות פחות מ־52 תשואות שבועיות תואמות. האומדנים מסתמכים על היסטוריה מוגבלת.",
  "The latest shared observations are older than 14 days.":"התצפיות המשותפות האחרונות ישנות מ־14 ימים.", "Some current position values are unavailable.":"חלק מערכי ההחזקות הנוכחיים אינם זמינים.",
  "Covariance required numerical stabilization.":"מטריצת השונות המשותפת חייבה ייצוב מספרי.", "Some frontier points could not be solved. Available points remain visible.":"לא ניתן היה לחשב חלק מנקודות החזית. הנקודות הזמינות מוצגות.",
  "Short position":"פוזיציית שורט", "Unsupported instrument":"מכשיר לא נתמך", "Different currency":"מטבע אחר", "Conflicting currency":"מטבעות סותרים", "Insufficient history":"היסטוריה לא מספקת", "Invalid price":"מחיר לא תקין", "No positive long position":"אין החזקת לונג חיובית",
  "No frontier chart is available for these inputs.":"אין גרף חזית זמין עבור הנתונים האלה.", "The current selected sleeve exceeds the optimized position cap.":"החלק הנבחר בתיק כיום חורג מהמשקל המרבי שנקבע לאופטימיזציה.",
  "Some selected assets are ineligible. Reload saved history and review the selection.":"חלק מהנכסים שנבחרו אינם מתאימים. טענו מחדש את ההיסטוריה השמורה ובדקו את הבחירה.", "Saved history contains unusable returns. Review the selected assets and saved prices.":"ההיסטוריה השמורה כוללת תשואות שאינן תקינות. בדקו את הנכסים שנבחרו ואת המחירים השמורים.",
  "Observed returns do not vary enough to estimate this allocation. Review the history or choose other assets.":"התשואות שנצפו אינן משתנות מספיק לאמידת הקצאה זו. בדקו את ההיסטוריה או בחרו נכסים אחרים.", "The selected currency is unavailable. Choose an available currency.":"המטבע שנבחר אינו זמין. בחרו מטבע זמין.", "Conflicting instrument classification":"סיווגי מכשיר סותרים",
  "An estimated zero-volatility portfolio has positive excess return, so a finite maximum Sharpe ratio is undefined. Choose another objective or review the data.":"לתיק בעל תנודתיות מוערכת אפס יש תשואה עודפת חיובית, ולכן לא מוגדר יחס שארפ מרבי סופי. בחרו מטרה אחרת או בדקו את הנתונים.",
  "Some latest asset prices are more than 7 days old.":"חלק ממחירי הנכסים האחרונים ישנים מ־7 ימים.", "The covariance matrix is singular. Some allocation combinations have no distinct estimated risk.":"מטריצת השונות המשותפת סינגולרית. לחלק מצירופי ההקצאות אין סיכון מוערך נבדל.",
  "Actual weekly intervals":"מרווחים שבועיים בפועל", "From":"מתאריך", "To":"עד תאריך", "Each interval uses the same actual endpoints for every selected asset. Longer gaps are excluded.":"כל מרווח משתמש באותם תאריכי קצה בפועל לכל הנכסים שנבחרו. מרווחים ארוכים יותר אינם נכללים.",
  "Return and risk-free assumptions must be between -10000% and 10000% per year.":"הנחות התשואה והריבית חסרת הסיכון חייבות להיות בין ‎-10000% ל־10000% לשנה.",
  "A recorded position quantity is invalid or too large to combine.":"כמות רשומה בהחזקה אינה תקינה או גדולה מדי לשילוב.",
});
function optimizationText(text) { return state.language === "he" ? (OPTIMIZATION_HE[text] || t(text)) : text; }
function optimizationEsc(text) { return esc(optimizationText(text)); }
function optimizationPhrase(text,values={}) { return optimizationText(text).replace(/\{(\w+)\}/g,(match,key)=>Object.hasOwn(values,key)?String(values[key]):match); }
function optimizationNumber(value,digits=2) { return value===null || value===undefined || value==="" || !Number.isFinite(Number(value)) ? optimizationText("Unavailable") : fmt(Number(value),digits); }
function optimizationPct(value) { return value===null || value===undefined || value==="" || !Number.isFinite(Number(value)) ? optimizationText("Unavailable") : `${optimizationNumber(value)}%`; }
function optimizationScope() { const c=optimizationView.config;return JSON.stringify([c.account_id,c.period,c.currency]); }
function optimizationDraft() { optimizationView.drafts[optimizationScope()]={selected:[...optimizationView.selected],overrides:{...optimizationView.overrides}}; }
function optimizationCapture() {
  const v=optimizationView;
  for(const key of ["objective","max_weight_percent","risk_free_rate_percent","target_return_percent","shrinkage_percent"]) {
    const id={objective:"optimizationObjective",max_weight_percent:"optimizationMaxWeight",risk_free_rate_percent:"optimizationRiskFree",target_return_percent:"optimizationTarget",shrinkage_percent:"optimizationShrinkage"}[key];
    if($(id)) v.config[key]=$(id).value;
  }
  if(v.renderedScope===optimizationScope() && typeof document.querySelectorAll === "function") document.querySelectorAll("[data-optimization-return]").forEach(node=>{v.overrides[node.dataset.optimizationReturn]=node.value;});
  if($("optimizationAssets")) v.assetsOpen=$("optimizationAssets").open;
  if($("optimizationAdvanced")) v.advancedOpen=$("optimizationAdvanced").open;
  if($("optimizationExclusions")) v.exclusionsOpen=$("optimizationExclusions").open;
  if($("optimizationHistoryNotes")) v.historyNotesOpen=$("optimizationHistoryNotes").open;
}
function optimizationInvalidate() { const v=optimizationView;v.version++;v.operation++;v.result=null;v.activePoint="solution";v.error="";v.message="Inputs changed. Use Optimize to calculate again.";v.calculating=false;optimizationDraft(); }
function resetOptimization() {
  const previous=optimizationView;
  if($("optimizationContent"))$("optimizationContent").innerHTML="";
  optimizationView={version:previous.version+1,operation:previous.operation+1,loading:false,calculating:false,data:null,result:null,accounts:[],currencies:[],selected:[],overrides:{},initialized:false,drafts:{},assetsOpen:true,activePoint:"solution",error:"",message:"",config:{account_id:"",period:"3y",currency:"",objective:"min_variance",max_weight_percent:"100",risk_free_rate_percent:"0",target_return_percent:"",shrinkage_percent:"10"}};
  renderOptimization();
}
function optimizationReason(code) {
  const messages={
    insufficient_history:"Not enough matching weekly history. Choose a longer period, fewer assets or maintain more saved prices.", insufficient_common_history:"Not enough matching weekly history. Choose a longer period, fewer assets or maintain more saved prices.", insufficient_observations:"Not enough matching weekly history. Choose a longer period, fewer assets or maintain more saved prices.",
    infeasible_target:"The requested target return is outside the feasible range for these assets and constraints.", target_infeasible:"The requested target return is outside the feasible range for these assets and constraints.", infeasible_bounds:"The weight cap cannot accommodate all selected assets. Increase the cap or select more assets.", infeasible_cap:"The weight cap cannot accommodate all selected assets. Increase the cap or select more assets.", infeasible_weights:"The weight cap cannot accommodate all selected assets. Increase the cap or select more assets.",
    no_positive_excess_return:"No portfolio has positive estimated excess return over the chosen risk-free rate. Choose another rate, objective or return assumptions.", no_positive_excess:"No portfolio has positive estimated excess return over the chosen risk-free rate. Choose another rate, objective or return assumptions.",
    solver_failed:"The solver could not establish a valid allocation under these constraints. Adjust assumptions and retry.", numerical_failure:"The solver could not establish a valid allocation under these constraints. Adjust assumptions and retry.", zero_variance:"The solver could not establish a valid allocation under these constraints. Adjust assumptions and retry.", degenerate_covariance:"Observed returns do not vary enough to estimate this allocation. Review the history or choose other assets.", zero_risk_excess_return:"An estimated zero-volatility portfolio has positive excess return, so a finite maximum Sharpe ratio is undefined. Choose another objective or review the data.",
    currency_mismatch:"Currency histories cannot be combined without historical FX. Select assets in one currency.", currency_conflict:"Conflicting currency", conflicting_currency:"Conflicting currency", unknown_account:"The selected account is no longer available. Choose another account.", unknown_asset:"The selected asset is no longer available. Reload saved history and review the selection.",
    invalid_assets:"Select at least two assets and no more than 30.", invalid_selection:"Select at least two assets and no more than 30.", too_many_assets:"Select at least two assets and no more than 30.", too_few_assets:"Select at least two assets and no more than 30.", invalid_period:"The selected period or objective is invalid. Review the controls and retry.", invalid_objective:"The selected period or objective is invalid. Review the controls and retry.",
    invalid_number:"Enter finite numeric assumptions. Weight cap must be greater than 0 and no more than 100; shrinkage must be from 0 to 100.", invalid_cap:"Enter finite numeric assumptions. Weight cap must be greater than 0 and no more than 100; shrinkage must be from 0 to 100.", invalid_weight:"Enter finite numeric assumptions. Weight cap must be greater than 0 and no more than 100; shrinkage must be from 0 to 100.", invalid_shrinkage:"Enter finite numeric assumptions. Weight cap must be greater than 0 and no more than 100; shrinkage must be from 0 to 100.", target_required:"Enter a target return for the target-return objective.",
    short:"Short position", short_position:"Short position", unsupported:"Unsupported instrument", unsupported_instrument:"Unsupported instrument", currency:"Different currency", other_currency:"Different currency", different_currency:"Different currency", missing_history:"No saved history", missing_prices:"No saved history", missing_price:"No saved history", invalid_price:"Invalid price", nonpositive_position:"No positive long position", no_long_position:"No positive long position", ok:"Available",
    ineligible_assets:"Some selected assets are ineligible. Reload saved history and review the selection.",invalid_returns:"Saved history contains unusable returns. Review the selected assets and saved prices.",constant_returns:"Observed returns do not vary enough to estimate this allocation. Review the history or choose other assets.",unknown_currency:"The selected currency is unavailable. Choose an available currency.",classification_conflict:"Conflicting instrument classification",unsupported_asset:"Unsupported instrument",invalid_assumptions:"Enter finite numeric assumptions. Weight cap must be greater than 0 and no more than 100; shrinkage must be from 0 to 100.",
    invalid_position:"A recorded position quantity is invalid or too large to combine.",
  };
  return messages[String(code || "").replace(/^optimization_/,"")] || "The solver could not establish a valid allocation under these constraints. Adjust assumptions and retry.";
}
function optimizationWarning(code) {
  return ({raw_prices:"Unadjusted prices are used consistently across all selected assets. Splits and dividends may affect the estimates.",raw_basis:"Unadjusted prices are used consistently across all selected assets. Splits and dividends may affect the estimates.",unadjusted_prices:"Unadjusted prices are used consistently across all selected assets. Splits and dividends may affect the estimates.",limited_history:"Fewer than 52 matching weekly returns are available. Estimates rely on limited history.",stale_history:"The latest shared observations are older than 14 days.",stale_common_history:"The latest shared observations are older than 14 days.",stale_prices:"Some latest asset prices are more than 7 days old.",missing_current_values:"Some current position values are unavailable.",current_weights_unavailable:"Some current position values are unavailable.",covariance_stabilized:"Covariance required numerical stabilization.",singular_covariance:"The covariance matrix is singular. Some allocation combinations have no distinct estimated risk.",partial_frontier:"Some frontier points could not be solved. Available points remain visible.",current_exceeds_cap:"The current selected sleeve exceeds the optimized position cap."})[String(code).replace(/^optimization_/,"")] || optimizationReason(code);
}
function optimizationAssetLabel(asset) { return [asset.symbol,asset.stock_market].filter(Boolean).join(" · "); }
function optimizationSelectedPoint() { const v=optimizationView;return v.activePoint==="solution" ? v.result?.solution : v.result?.frontier?.[Number(v.activePoint)]; }
function optimizationWeights(solution,index,asset) {
  const values=solution?.weights;
  const weight=Array.isArray(values) ? values[index] : values && typeof values==="object" ? values[asset.id] : null;
  return typeof weight==="number" && Number.isFinite(weight) ? weight*100 : null;
}
function optimizationKpi(title,key,selected,current,isPercent=true) {
  const display=value=>isPercent ? optimizationPct(value) : optimizationNumber(value);
  return `<section class="optimization-kpi"><h3>${optimizationEsc(title)}</h3><strong><bdi>${esc(display(selected?.[key]))}</bdi></strong><p>${optimizationEsc("Current selected sleeve")}: <bdi>${esc(display(current?.[key]))}</bdi></p></section>`;
}
function optimizationChart(result) {
  const frontier=(result.frontier || []).map((point,index)=>({...point,index})).filter(point=>Number.isFinite(point.volatility_percent)&&Number.isFinite(point.expected_return_percent));
  if(!frontier.length) return `<p class="section-note">${optimizationEsc("No frontier chart is available for these inputs.")}</p>`;
  const chosen=optimizationSelectedPoint(),current=result.current,all=[...frontier,chosen,current].filter(point=>point&&Number.isFinite(point.volatility_percent)&&Number.isFinite(point.expected_return_percent));
  const minX=Math.min(...all.map(point=>point.volatility_percent)),maxX=Math.max(...all.map(point=>point.volatility_percent)),minY=Math.min(...all.map(point=>point.expected_return_percent)),maxY=Math.max(...all.map(point=>point.expected_return_percent));
  const w=900,h=340,left=75,right=25,top=24,bottom=58,dx=maxX-minX || Math.max(maxX*.1,1),dy=maxY-minY || Math.max(Math.abs(maxY)*.1,1);
  const x=value=>left+((value-minX)/dx*.84+.08)*(w-left-right),y=value=>h-bottom-((value-minY)/dy*.84+.08)*(h-top-bottom);
  const desc=point=>`${optimizationText("Expected return %")}: ${optimizationNumber(point.expected_return_percent)}; ${optimizationText("Volatility %")}: ${optimizationNumber(point.volatility_percent)}`;
  const grid=[0,.5,1].map(part=>{const vx=minX+dx*part,vy=minY+dy*part;return `<line class="optimization-grid" x1="${left}" x2="${w-right}" y1="${y(vy)}" y2="${y(vy)}"/><text x="${left-9}" y="${y(vy)+4}" text-anchor="end">${esc(optimizationNumber(vy,1))}</text><text x="${x(vx)}" y="${h-bottom+22}" text-anchor="middle">${esc(optimizationNumber(vx,1))}</text>`;}).join("");
  const line=frontier.map((point,index)=>`${index ? "L" : "M"}${x(point.volatility_percent).toFixed(2)},${y(point.expected_return_percent).toFixed(2)}`).join(" ");
  const circles=frontier.map(point=>`<circle class="optimization-point${String(point.index)===String(optimizationView.activePoint) ? " selected" : ""}" data-optimization-point="${point.index}" cx="${x(point.volatility_percent)}" cy="${y(point.expected_return_percent)}" r="6" tabindex="0" role="button" aria-label="${esc(`${optimizationText("View weights")} ${point.index+1}: ${desc(point)}`)}"><title>${esc(desc(point))}</title></circle>`).join("");
  const marker=(point,cls,radius)=>point&&Number.isFinite(point.volatility_percent)&&Number.isFinite(point.expected_return_percent) ? `<circle class="${cls}" cx="${x(point.volatility_percent)}" cy="${y(point.expected_return_percent)}" r="${radius}"><title>${esc(desc(point))}</title></circle>` : "";
  const rows=frontier.map(point=>`<tr><th scope="row">${point.index+1}</th><td>${esc(optimizationPct(point.expected_return_percent))}</td><td>${esc(optimizationPct(point.volatility_percent))}</td><td>${esc(optimizationNumber(point.sharpe))}</td><td><button type="button" class="secondary compact-button" data-optimization-point="${point.index}" aria-pressed="${String(String(point.index)===String(optimizationView.activePoint))}">${optimizationEsc("View weights")}</button></td></tr>`).join("");
  return `<figure class="optimization-plot"><figcaption class="optimization-legend"><span>${optimizationEsc("Efficient frontier")}</span><span>${optimizationEsc("Selected allocation")}</span><span>${optimizationEsc("Current selected sleeve")}</span></figcaption><svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${optimizationEsc("Efficient frontier")}"><title>${optimizationEsc("Efficient frontier")}</title>${grid}<path class="optimization-frontier-line" d="${line}"/>${circles}${marker(current,"optimization-current-point",6)}${marker(chosen,"optimization-point selected",7)}<text x="${w/2}" y="${h-8}" text-anchor="middle">${optimizationEsc("Annualized volatility")} (%)</text><text x="${left}" y="15">${optimizationEsc("Estimated annual return")} (%)</text></svg><p class="section-note">${optimizationEsc("Choose a frontier point or a row below to inspect that allocation's weights.")}</p><details class="optimization-frontier-table"><summary>${optimizationEsc("View frontier allocations")}</summary><div class="table-wrap" tabindex="0" role="region" aria-label="${optimizationEsc("View frontier allocations")}"><table><thead><tr>${["Allocation","Expected return %","Volatility %","Sharpe","View weights"].map(title=>`<th scope="col">${optimizationEsc(title)}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div></details></figure>`;
}
function optimizationResultHtml(result) {
  const selected=optimizationSelectedPoint(),assets=result.assets || [],current=result.current;
  let html=`<div class="optimization-results" aria-live="polite"><h3>${optimizationEsc(optimizationView.activePoint==="solution" ? "Calculated allocation" : "Frontier allocation")}</h3>`;
  html+=(result.warnings || []).map(code=>`<p class="optimization-notice optimization-warning">${optimizationEsc(optimizationWarning(code))}</p>`).join("");
  if(result.status!=="ok" || !selected) return html+`<p class="optimization-notice optimization-warning">${optimizationEsc(optimizationReason(result.reason))}</p>${result.feasible_return_range ? `<p>${optimizationEsc("Feasible annual return range")}: <bdi>${esc(optimizationPct(result.feasible_return_range.min_percent))} – ${esc(optimizationPct(result.feasible_return_range.max_percent))}</bdi></p>` : ""}</div>`;
  html+=`<div class="optimization-kpis">${optimizationKpi("Estimated annual return","expected_return_percent",selected,current)}${optimizationKpi("Annualized volatility","volatility_percent",selected,current)}${optimizationKpi("Sharpe ratio","sharpe",selected,current,false)}</div><p class="section-note">${result.observations ?? 0} ${optimizationEsc("matching weekly returns")} · <bdi>${esc(formatDate(result.from))} – ${esc(formatDate(result.to))}</bdi> · ${optimizationEsc(result.basis==="adjusted_close" ? "Provider adjusted close" : "Unadjusted close")}</p>${optimizationChart(result)}`;
  if(optimizationView.activePoint!=="solution") html+=`<button type="button" class="secondary compact-button" id="optimizationOriginal">${optimizationEsc("Back to calculated allocation")}</button>`;
  html+=`<h3>${optimizationEsc("Portfolio weights")}</h3><div class="table-wrap" tabindex="0" role="region" aria-label="${optimizationEsc("Portfolio weights")}"><table class="optimization-weights" role="table"><thead role="rowgroup"><tr role="row">${["Asset","Current weight %","Optimized weight %","Change in percentage points"].map(title=>`<th scope="col" role="columnheader">${optimizationEsc(title)}</th>`).join("")}</tr></thead><tbody role="rowgroup">${assets.map((asset,index)=>{
    const weight=optimizationWeights(selected,index,asset),before=optimizationWeights(current,index,asset) ?? asset.current_weight_percent,change=typeof weight==="number" && typeof before==="number" ? weight-before : null;
    return `<tr role="row"><th scope="row" role="rowheader"><bdi>${esc(optimizationAssetLabel(asset))}</bdi></th><td role="cell" data-label="${optimizationEsc("Current weight %")}"><bdi>${esc(optimizationPct(before))}</bdi></td><td role="cell" data-label="${optimizationEsc("Optimized weight %")}"><bdi>${esc(optimizationPct(weight))}</bdi>${typeof weight==="number" ? `<span class="optimization-weight-track" aria-hidden="true"><span style="width:${Math.max(0,Math.min(100,weight))}%"></span></span>` : ""}</td><td role="cell" data-label="${optimizationEsc("Change in percentage points")}"><bdi>${esc(change===null ? optimizationText("Unavailable") : `${change>0 ? "+" : ""}${optimizationNumber(change)}`)}</bdi></td></tr>`;
  }).join("")}</tbody></table></div>`;
  html+=`<details class="optimization-coverage"><summary>${optimizationEsc("Calculation history")}</summary><p>${result.observations ?? 0} ${optimizationEsc("matching weekly returns")} · ${optimizationEsc("Actual sample")}: <bdi>${esc(formatDate(result.from))} – ${esc(formatDate(result.to))}</bdi></p><p>${optimizationEsc("Requested history")}: <bdi>${esc(formatDate(result.requested_from))} – ${esc(formatDate(result.requested_to))}</bdi></p><p>${optimizationEsc("Annualization")}: ${esc(result.annualization || 52)} ${optimizationEsc("weeks per year")}. ${optimizationEsc(result.basis==="adjusted_close" ? "Provider adjusted close" : "Unadjusted close")}. ${optimizationEsc("Covariance shrinkage %")}: ${esc(optimizationNumber(result.shrinkage_percent))}</p>${result.feasible_return_range ? `<p>${optimizationEsc("Feasible annual return range")}: <bdi>${esc(optimizationPct(result.feasible_return_range.min_percent))} – ${esc(optimizationPct(result.feasible_return_range.max_percent))}</bdi></p>` : ""}<ul>${assets.map(asset=>`<li><bdi>${esc(optimizationAssetLabel(asset))}</bdi> · ${optimizationEsc("Estimated annual return")}: <bdi>${esc(optimizationPct(asset.expected_return_percent))}</bdi></li>`).join("")}</ul></details>`;
  if(result.intervals?.length)html+=`<details class="optimization-frontier-table"><summary>${optimizationEsc("Actual weekly intervals")} (${result.intervals.length})</summary><p class="section-note">${optimizationEsc("Each interval uses the same actual endpoints for every selected asset. Longer gaps are excluded.")}</p><div class="table-wrap" tabindex="0" role="region" aria-label="${optimizationEsc("Actual weekly intervals")}"><table><thead><tr><th scope="col">${optimizationEsc("From")}</th><th scope="col">${optimizationEsc("To")}</th></tr></thead><tbody>${result.intervals.map(row=>`<tr><td><bdi>${esc(formatDate(row.from))}</bdi></td><td><bdi>${esc(formatDate(row.to))}</bdi></td></tr>`).join("")}</tbody></table></div></details>`;
  return html+`<p class="section-note">${optimizationEsc("These are statistical estimates from saved history and your assumptions. Expected returns and allocations can change substantially with the sample. They do not predict future returns or assess personal suitability.")}</p></div>`;
}
function optimizationReadiness() {
  const v=optimizationView,c=v.config;
  if(v.loading || v.calculating || !v.data)return {ready:false,message:""};
  try { optimizationPayload(false);return {ready:true,message:""}; }
  catch(error) {
    let message=error.message;
    if(v.selected.length>=2 && v.selected.length<=(v.data.max_assets || 30)) {
      const invalid=(value,min,max)=>String(value).trim()==="" || !Number.isFinite(Number(value)) || Number(value)<min || Number(value)>max;
      if(invalid(c.max_weight_percent,0,100) || Number(c.max_weight_percent)<=0)message="Enter a maximum weight greater than 0 and no more than 100%.";
      else if(invalid(c.risk_free_rate_percent,-10000,10000))message="Enter a risk-free rate from -10000% to 10000% per year.";
      else if(invalid(c.shrinkage_percent,0,100))message="Enter covariance shrinkage from 0% to 100%.";
      else if(v.selected.some(id=>String(v.overrides[id] ?? "").trim()!=="" && invalid(v.overrides[id],-10000,10000)))message="Enter annual return overrides from -10000% to 10000%, or leave them blank.";
    }
    return {ready:false,message};
  }
}
function optimizationCapHint() {
  const count=optimizationView.selected.length;
  const meaning=optimizationText("This is an upper limit for each asset, not a target weight. An optimized asset may receive 0%.");
  // Round the suggested entry upward: 33.33% cannot allocate 100% over three assets.
  const percent=count>=2 && count<=(optimizationView.data?.max_assets || 30)?Math.ceil((100/count-1e-12)*100)/100:null;
  return meaning+(percent===null?"":" "+optimizationPhrase("With {count} selected assets, a cap of at least {percent}% can accommodate 100%.",{count,percent:optimizationNumber(percent)}));
}
function optimizationUpdateReadiness() {
  const readiness=optimizationReadiness(),button=$("optimizationRun"),hint=$("optimizationRunHint");
  if(button)button.disabled=!readiness.ready;
  if(hint){hint.textContent=optimizationText(readiness.message);hint.hidden=!readiness.message;}
  if($("optimizationCapHint"))$("optimizationCapHint").textContent=optimizationCapHint();
  return readiness;
}
function optimizationAssetsHtml(assets,disabled) {
  const v=optimizationView,eligible=assets.filter(asset=>asset.eligible).length;
  const columns=["Select asset","Asset","Current weight in this currency","Saved history","Expected annual return %"];
  const guidance=eligible===1?"Only one asset is eligible in this scope. Choose another account or currency, or maintain saved history for another holding.":v.selected.length===1?"Select at least one more asset in this currency.":"";
  let html=`<details id="optimizationAssets" class="optimization-assets"${v.assetsOpen?" open":""}><summary>${optimizationEsc("Assets and return assumptions")}<span class="optimization-selection-count">${esc(optimizationPhrase("{selected} selected · {eligible} eligible",{selected:v.selected.length,eligible}))}</span></summary>`;
  if(guidance)html+=`<p class="optimization-notice optimization-warning">${optimizationEsc(guidance)}</p>`;
  html+=`<div class="optimization-actions optimization-selection-actions"><button id="optimizationSelectAll" type="button" class="secondary compact-button"${disabled}>${optimizationEsc("Select all available")}</button><button id="optimizationClear" type="button" class="secondary compact-button"${disabled}>${optimizationEsc("Clear selection")}</button></div><p class="section-note" id="optimizationOverrideHelp">${optimizationEsc("Leave blank for the historical estimate. Enter 5 for 5%, or 0 for a zero-return assumption.")}</p>`;
  if(assets.length)html+=`<div class="table-wrap optimization-assets-scroll" data-optimization-scroll="assets" tabindex="0" role="region" aria-label="${optimizationEsc("Assets and return assumptions")}"><table class="optimization-table" role="table"><thead role="rowgroup"><tr role="row">${columns.map(label=>`<th scope="col" role="columnheader">${label==="Select asset"?`<span class="sr-only">${optimizationEsc(label)}</span>`:optimizationEsc(label)}${label==="Expected annual return %"?`<small>${optimizationEsc("Optional override")}</small>`:""}</th>`).join("")}</tr></thead><tbody role="rowgroup">${assets.map((asset,index)=>`<tr role="row" class="${asset.eligible?"":"optimization-asset-ineligible"}"><td role="cell" class="optimization-select-cell" data-label="${optimizationEsc("Select asset")}"><input id="optimizationAsset-${index}" type="checkbox" data-optimization-asset="${esc(asset.id)}" aria-label="${esc(`${optimizationText("Select asset")}: ${optimizationAssetLabel(asset)}`)}"${v.selected.includes(asset.id)?" checked":""}${!asset.eligible || v.loading || v.calculating?" disabled":""}/></td><th scope="row" role="rowheader"><bdi>${esc(optimizationAssetLabel(asset))}</bdi>${asset.name && asset.name!==asset.symbol?`<p class="section-note" dir="auto">${esc(asset.name)}</p>`:""}${!asset.eligible?`<p class="section-note optimization-asset-reason">${optimizationEsc(optimizationReason(asset.status))}</p>`:""}</th><td role="cell" data-label="${optimizationEsc("Current weight in this currency")}"><bdi>${esc(optimizationPct(asset.current_weight_percent))}</bdi></td><td role="cell" data-label="${optimizationEsc("Saved history")}"><div class="optimization-history-facts"><span><bdi>${esc(asset.price_count ?? 0)}</bdi> ${optimizationEsc("Saved prices")}</span><span><bdi>${asset.from?`${esc(formatDate(asset.from))} – ${esc(formatDate(asset.to))}`:optimizationEsc("No saved history")}</bdi></span><span>${optimizationEsc(asset.basis==="adjusted_close" || asset.adjusted_available?"Provider adjusted close":"Unadjusted close")}</span></div></td><td role="cell" data-label="${optimizationEsc("Expected annual return %")}"><input id="optimizationReturn-${index}" type="number" step="any" min="-10000" max="10000" inputmode="decimal" data-optimization-return="${esc(asset.id)}" value="${esc(v.overrides[asset.id] ?? "")}" placeholder="${optimizationEsc("Historical estimate")}" aria-label="${esc(`${optimizationText("Expected return override per year %")}: ${optimizationAssetLabel(asset)}`)}" aria-describedby="optimizationOverrideHelp"${!asset.eligible || v.loading || v.calculating?" disabled":""}/></td></tr>`).join("")}</tbody></table></div>`;
  else html+=`<p>${optimizationEsc("No eligible assets in this account and currency. Add supported long holdings and saved price history, or choose another scope.")}</p>`;
  return html+`<details id="optimizationHistoryNotes" class="optimization-history-notes optimization-coverage"${v.historyNotesOpen?" open":""}><summary>${esc(optimizationPhrase("History requires {count} matching weekly returns",{count:v.data.min_observations || 26}))}</summary><p class="section-note">${esc(optimizationPhrase("At least {count} matching weekly returns are required. Saved price counts are observations, not matching weekly returns.",{count:v.data.min_observations || 26}))}</p><p class="section-note">${optimizationEsc("Current weights in the asset list cover all displayed long holdings in this currency. Results compare only the selected assets.")}</p></details></details>`;
}
function renderOptimization() {
  const target=$("optimizationContent");if(!target)return;
  optimizationCapture();
  const active=document.activeElement,id=active?.id,start=active?.selectionStart,end=active?.selectionEnd;
  const scroll=[...(target.querySelectorAll?.("[data-optimization-scroll]") || [])].map(node=>({key:node.dataset.optimizationScroll,top:node.scrollTop,left:node.scrollLeft}));
  const v=optimizationView,c=v.config,d=v.data,disabled=v.calculating || v.loading?" disabled":"";
  let html=`<p class="optimization-intro">${optimizationEsc("Choose 2 to 30 assets in one currency. Weights are long-only and total 100%.")}</p><section class="optimization-scope" aria-labelledby="optimizationScopeTitle"><h3 id="optimizationScopeTitle">${optimizationEsc("Scope and saved history")}</h3><div class="optimization-controls"><label class="field"><span>${optimizationEsc("Investment account")}</span><select id="optimizationAccount"${disabled}><option value="">${optimizationEsc("All investment accounts")}</option>${(d?.accounts || v.accounts).filter(account=>account.type==="Investment").map(account=>`<option value="${esc(account.id)}"${c.account_id===account.id?" selected":""}>${esc(accountLabel(account))}</option>`).join("")}</select></label><label class="field"><span>${optimizationEsc("Currency")}</span><select id="optimizationCurrency"${disabled}>${!c.currency?`<option value="">${optimizationEsc("Choose currency")}</option>`:""}${(d?.currencies || v.currencies).map(currency=>`<option value="${esc(currency)}"${c.currency===currency?" selected":""}>${esc(typeof currencyDisplayLabel==="function"?currencyDisplayLabel(currency):currency)}</option>`).join("")}</select></label><label class="field"><span>${optimizationEsc("History")}</span><select id="optimizationPeriod"${disabled}>${["1y","3y","5y"].map(period=>`<option value="${period}"${c.period===period?" selected":""}>${optimizationEsc({"1y":"1 year","3y":"3 years","5y":"5 years"}[period])}</option>`).join("")}</select></label><button id="optimizationReload" type="button" class="secondary"${disabled}>${optimizationEsc("Reload saved history")}</button></div><p class="section-note">${optimizationEsc("Reload reads saved prices only. Use dashboard Refresh or Prices to maintain history.")}</p><p class="section-note">${optimizationEsc("Currency selects quoted assets; no currency conversion or hedging is performed.")}</p></section><p id="optimizationStatus" class="status-line optimization-status" role="status">${optimizationEsc(v.loading?"Loading saved asset history…":v.calculating?"Calculating allocations…":v.error || v.message)}</p>`;
  if(d) {
    const field=(id,label,value,min,max,help="")=>`<label class="field"><span>${optimizationEsc(label)}</span><input id="${id}" type="number" step="any" inputmode="decimal"${min!==undefined?` min="${min}"`:""}${max!==undefined?` max="${max}"`:""} value="${esc(value)}"${help?` aria-describedby="${id}Help"`:""}${disabled}/>${help?`<small id="${id}Help">${optimizationEsc(help)}</small>`:""}</label>`;
    html+=`<form id="optimizationForm" novalidate>${optimizationAssetsHtml(d.assets || [],disabled)}<section class="optimization-settings" aria-labelledby="optimizationSettingsTitle"><h3 id="optimizationSettingsTitle">${optimizationEsc("Allocation settings")}</h3><div class="optimization-parameters"><label class="field optimization-objective"><span>${optimizationEsc("Objective")}</span><select id="optimizationObjective"${disabled}>${["min_variance","max_sharpe","target_return"].map(objective=>`<option value="${objective}"${c.objective===objective?" selected":""}>${optimizationEsc({min_variance:"Minimum volatility",max_sharpe:"Maximum Sharpe ratio",target_return:"Target return"}[objective])}</option>`).join("")}</select></label>${field("optimizationMaxWeight","Maximum weight per asset %",c.max_weight_percent,.01,100)}${field("optimizationRiskFree","Risk-free rate per year %",c.risk_free_rate_percent,-10000,10000,"Used for Sharpe ratios and maximum-Sharpe optimization.")}${c.objective==="target_return"?field("optimizationTarget","Target return per year %",c.target_return_percent,-10000,10000,"The allocation must meet at least this annual return assumption."):""}</div><p id="optimizationCapHint" class="section-note">${esc(optimizationCapHint())}</p><details id="optimizationAdvanced" class="optimization-coverage"${v.advancedOpen?" open":""}><summary>${optimizationEsc("Advanced estimation")}</summary>${field("optimizationShrinkage","Covariance shrinkage %",c.shrinkage_percent,0,100)}<p class="section-note">${optimizationEsc("Shrinkage moves covariance toward its diagonal. At 0% the sample covariance is used; at 100% estimated cross-asset covariances are removed.")}</p></details></section><div class="optimization-actions optimization-run-actions"><button id="optimizationRun" type="submit" aria-describedby="optimizationRunHint">${optimizationEsc("Optimize")}</button><p id="optimizationRunHint" class="optimization-run-hint" role="status" aria-live="polite"></p></div></form><p class="section-note">${optimizationEsc("Cash, shorts, derivatives, unsupported assets and other currencies are outside this allocation.")}</p>`;
    if(d.excluded?.length)html+=`<details id="optimizationExclusions" class="optimization-coverage"${v.exclusionsOpen?" open":""}><summary>${optimizationEsc("Excluded holdings")} (${d.excluded.length})</summary><ul>${d.excluded.map(asset=>`<li><bdi>${esc(optimizationAssetLabel(asset))}</bdi>${asset.currency && typeof currencyDisplayLabel==="function"?` · <bdi>${esc(currencyDisplayLabel(asset.currency))}</bdi>`:""} · ${optimizationEsc(optimizationReason(asset.reason || asset.status))}</li>`).join("")}</ul></details>`;
  }
  if(v.result)html+=optimizationResultHtml(v.result);
  html+=`<p class="section-note optimization-readonly">${optimizationEsc("This calculation is read-only. It does not submit trades or change holdings.")}</p>`;
  target.innerHTML=html;v.renderedScope=optimizationScope();optimizationUpdateReadiness();
  if(id && $(id) && !$(id).disabled){$(id).focus?.({preventScroll:true});if(Number.isInteger(start) && Number.isInteger(end))try{$(id).setSelectionRange?.(start,end);}catch{}}
  for(const position of scroll){const node=[...(target.querySelectorAll?.("[data-optimization-scroll]") || [])].find(node=>node.dataset.optimizationScroll===position.key);if(node){node.scrollTop=position.top;node.scrollLeft=position.left;}}
}
async function loadOptimization() {
  if(optimizationView.calculating){renderOptimization();return false;}
  optimizationCapture();if(optimizationView.data)optimizationDraft();
  const v=optimizationView,version=++v.version;v.loading=true;v.result=null;v.error="";v.message="";renderOptimization();
  const params=new URLSearchParams({account_id:v.config.account_id,period:v.config.period,...(v.config.currency ? {currency:v.config.currency} : {})});
  try {
    const data=await api(`/api/portfolio/optimization?${params}`);
    if(version!==optimizationView.version)return false;
    v.data=data;v.accounts=(data.accounts || []).filter(row=>row.type==="Investment");data.accounts=v.accounts;v.currencies=data.currencies || [];v.config.currency=data.currency || v.config.currency;
    const draft=v.drafts[optimizationScope()],available=(data.assets || []).filter(asset=>asset.eligible).map(asset=>asset.id);
    v.selected=draft ? draft.selected.filter(id=>available.includes(id)) : available.slice(0,data.max_assets || 30);v.overrides=draft ? {...draft.overrides} : {};
    v.loading=false;v.initialized=true;optimizationDraft();renderOptimization();return true;
  }catch(error){if(version!==optimizationView.version)return false;if(v.config.account_id && (error?.code || error?.message)==="optimization_unknown_account"){v.config.account_id="";v.config.currency="";v.data=null;v.accounts=[];v.result=null;v.selected=[];v.overrides={};v.loading=false;renderOptimization();return loadOptimization();}v.loading=false;v.error=error?.code || error?.message?.startsWith("optimization_") ? optimizationReason(error.code || error.message) : "Could not load optimization inputs. Your assumptions are retained. Use Reload saved history to retry.";renderOptimization();return false;}
}
function optimizationPayload(capture=true) {
  if(capture)optimizationCapture();const v=optimizationView,c=v.config;
  if(v.selected.length<2 || v.selected.length>(v.data?.max_assets || 30))throw new Error("Select at least two assets and no more than 30.");
  const cap=Number(c.max_weight_percent),risk=Number(c.risk_free_rate_percent),shrinkage=Number(c.shrinkage_percent);
  if([c.max_weight_percent,c.risk_free_rate_percent,c.shrinkage_percent].some(value=>String(value).trim()==="") || ![cap,risk,shrinkage].every(Number.isFinite) || cap<=0 || cap>100 || shrinkage<0 || shrinkage>100)throw new Error("Enter finite numeric assumptions. Weight cap must be greater than 0 and no more than 100; shrinkage must be from 0 to 100.");
  if(Math.abs(risk)>10000)throw new Error("Return and risk-free assumptions must be between -10000% and 10000% per year.");
  if(cap*v.selected.length<100-1e-8)throw new Error("The weight cap cannot accommodate all selected assets. Increase the cap or select more assets.");
  const payload={account_id:c.account_id,period:c.period,currency:c.currency,asset_ids:[...v.selected],objective:c.objective,max_weight_percent:cap,risk_free_rate_percent:risk,shrinkage_percent:shrinkage,expected_returns:{}};
  for(const id of v.selected){const text=String(v.overrides[id] ?? "").trim();if(!text)continue;const value=Number(text);if(!Number.isFinite(value))throw new Error("Enter finite numeric assumptions. Weight cap must be greater than 0 and no more than 100; shrinkage must be from 0 to 100.");if(Math.abs(value)>10000)throw new Error("Return and risk-free assumptions must be between -10000% and 10000% per year.");payload.expected_returns[id]=value;}
  if(c.objective==="target_return"){if(String(c.target_return_percent).trim()==="" || !Number.isFinite(Number(c.target_return_percent)))throw new Error("Enter a target return for the target-return objective.");if(Math.abs(Number(c.target_return_percent))>10000)throw new Error("Return and risk-free assumptions must be between -10000% and 10000% per year.");payload.target_return_percent=Number(c.target_return_percent);}
  return payload;
}
async function runOptimization() {
  const v=optimizationView;if(v.calculating || v.loading)return;
  let payload;try{payload=optimizationPayload();}catch(error){v.error=error.message;renderOptimization();return;}
  const operation=++v.operation,version=v.version;v.calculating=true;v.error="";v.message="";v.result=null;renderOptimization();
  try{const result=await api("/api/portfolio/optimization",{method:"POST",body:JSON.stringify(payload)});if(operation!==optimizationView.operation || version!==optimizationView.version)return;v.result=result;v.activePoint="solution";}
  catch(error){if(operation!==optimizationView.operation || version!==optimizationView.version)return;const code=error?.code || error?.message;v.error=String(code || "").startsWith("optimization_") ? optimizationReason(code) : "Could not calculate allocations. Your assumptions are retained. Use Optimize to retry.";}
  if(operation!==optimizationView.operation || version!==optimizationView.version)return;v.calculating=false;renderOptimization();if(!$("optimizationModal")?.hidden)$("optimizationRun")?.focus?.({preventScroll:true});
}
function optimizationChoosePoint(index) {
  const v=optimizationView;if(v.calculating || !v.result)return;
  if(index!=="solution" && !v.result.frontier?.[Number(index)])return;
  v.activePoint=String(index);renderOptimization();
}
document.addEventListener("change",event=>{
  const v=optimizationView;if(v.calculating || v.loading)return;
  const scope={optimizationAccount:"account_id",optimizationCurrency:"currency",optimizationPeriod:"period"}[event.target.id];
  if(scope){optimizationCapture();optimizationDraft();v.config[scope]=event.target.value;if(scope==="account_id")v.config.currency="";v.data=null;v.selected=[];v.overrides={};v.result=null;loadOptimization();return;}
  const asset=event.target.dataset?.optimizationAsset;
  if(asset){optimizationCapture();v.selected=event.target.checked ? [...new Set([...v.selected,asset])] : v.selected.filter(id=>id!==asset);optimizationInvalidate();renderOptimization();return;}
  if(event.target.id==="optimizationObjective"){optimizationCapture();optimizationInvalidate();renderOptimization();}
});
document.addEventListener("input",event=>{
  const v=optimizationView;if(v.calculating || v.loading)return;
  if(["optimizationMaxWeight","optimizationRiskFree","optimizationTarget","optimizationShrinkage"].includes(event.target.id) || event.target.dataset?.optimizationReturn){optimizationCapture();optimizationInvalidate();optimizationUpdateReadiness();const node=$("optimizationStatus");if(node)node.textContent=optimizationText(v.message);if($("optimizationContent") && v.result===null){const prior=document.querySelector?.("#optimizationContent .optimization-results");prior?.remove?.();}}
});
document.addEventListener("submit",event=>{if(event.target.id==="optimizationForm"){event.preventDefault();runOptimization();}});
document.addEventListener("click",event=>{
  const v=optimizationView;if(event.target.closest?.("#optimizationReload") && !v.calculating && !v.loading)loadOptimization();
  if(event.target.closest?.("#optimizationSelectAll") && !v.calculating){optimizationCapture();v.selected=(v.data?.assets || []).filter(asset=>asset.eligible).slice(0,v.data?.max_assets || 30).map(asset=>asset.id);optimizationInvalidate();renderOptimization();}
  if(event.target.closest?.("#optimizationClear") && !v.calculating){optimizationCapture();v.selected=[];optimizationInvalidate();renderOptimization();}
  const point=event.target.closest?.("[data-optimization-point]");if(point)optimizationChoosePoint(point.dataset.optimizationPoint);
  if(event.target.closest?.("#optimizationOriginal"))optimizationChoosePoint("solution");
});
document.addEventListener("keydown",event=>{const point=event.target.closest?.("circle[data-optimization-point]");if(point && ["Enter"," "].includes(event.key)){event.preventDefault();optimizationChoosePoint(point.dataset.optimizationPoint);}});
