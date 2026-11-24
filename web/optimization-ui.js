/* Read-only allocations from one shared history sample and explicit assumptions. */
let optimizationView = {
  version: 0, operation: 0, loading: false, calculating: false, data: null, result: null,
  accounts: [], currencies: [], selected: [], overrides: {}, initialized: false,
  drafts: {}, assetsOpen: true, step:"assets", returnsOpen:false, frontierOpen:false, activePoint: "solution", error: "", message: "",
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
  "Could not calculate allocations. Your assumptions are retained. Use Calculate proposal to retry.":"לא ניתן לחשב הקצאות. ההנחות שהזנתם נשמרו. נסו שוב באמצעות חישוב הצעה.",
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
const OPTIMIZATION_GUIDE_HE=Object.freeze({
  "Choose assets": "בחירת נכסים",
  "Your current mix exceeds the new per-asset limit. The proposal meets that limit, so it can have higher estimated volatility than your current mix.": "ההרכב הנוכחי שלכם חורג מהמגבלה החדשה לנכס. ההצעה עומדת במגבלה הזו, ולכן התנודתיות המוערכת שלה עשויה להיות גבוהה יותר מזו של ההרכב הנוכחי.",
  "Annual comparison rate": "ריבית השוואה שנתית",
  "Compares the return above your chosen annual benchmark with estimated fluctuations. Higher means more excess return per unit of volatility under the same assumptions. Negative means below the benchmark, even when the return estimate is positive. Calculation: return estimate minus comparison rate, divided by volatility; no percent unit.": "השוואת התשואה שמעבר לריבית ההשוואה השנתית שבחרתם לתנודות המוערכות. ערך גבוה יותר מציין יותר תשואה עודפת לכל יחידת תנודתיות, לפי אותן הנחות. ערך שלילי מציין תשואה מתחת לריבית ההשוואה, גם כאשר אומדן התשואה חיובי. החישוב: אומדן התשואה פחות ריבית ההשוואה, חלקי התנודתיות; ללא יחידת אחוז.",
  "Changes how strongly the calculation uses relationships between assets’ past returns. 0% keeps the measured relationships. 100% ignores relationships between assets and keeps each asset’s own estimated fluctuations. The default 10% moves partway between these. This changes the estimate; it is not data accuracy or a guarantee of lower risk.": "שינוי מידת השימוש בקשרים בין תשואות העבר של הנכסים. 0% שומרים על הקשרים שנמדדו. 100% מתעלמים מהקשרים בין הנכסים ומשאירים את התנודות המוערכות של כל נכס בנפרד. ברירת המחדל של 10% נמצאת בין השניים. זהו שינוי באומדן; האחוז אינו מציין דיוק של הנתונים או הבטחה לסיכון נמוך יותר.",
  "Lowest and highest return estimates available under your allocation limits. Actual future returns can fall outside this range.": "אומדני התשואה הנמוכים והגבוהים ביותר האפשריים במסגרת מגבלות ההקצאה שלכם. התשואות בפועל בעתיד עשויות להיות מחוץ לטווח הזה.",
  "Choose goal": "בחירת מטרה",
  "Review proposal": "בדיקת ההצעה",
  "Allocation steps": "שלבי ההקצאה",
  "Continue to goal": "המשך לבחירת מטרה",
  "Back to assets": "חזרה לנכסים",
  "Calculate proposal": "חישוב הצעה",
  "Adjust goal": "שינוי המטרה",
  "Change assets": "שינוי הנכסים",
  "Your allocation proposal": "הצעת ההקצאה שלכם",
  "Alternative allocation {number}": "הקצאה חלופית {number}",
  "Company name unavailable": "שם החברה אינו זמין",
  "Company and listing": "חברה ונייר ערך",
  "Current share %": "משקל נוכחי %",
  "Price history": "היסטוריית מחירים",
  "Optional return assumptions": "הנחות תשואה לפי בחירה",
  "Historical estimates are used unless you enter your own assumptions.": "אומדנים היסטוריים משמשים לחישוב אלא אם הזנתם הנחות משלכם.",
  "{count} custom return assumptions": "{count} הנחות תשואה אישיות",
  "What should this allocation aim for?": "מה מטרת ההקצאה?",
  "Lower estimated volatility": "תנודתיות מוערכת נמוכה יותר",
  "Higher return per unit of volatility": "תשואה גבוהה יותר ליחידת תנודתיות",
  "Meet a minimum return estimate": "עמידה באומדן תשואה מזערי",
  "Maximum share per asset %": "משקל מרבי לנכס %",
  "Annual comparison rate %": "ריבית השוואה שנתית %",
  "Minimum annual return estimate %": "אומדן תשואה שנתי מזערי %",
  "More assumptions": "הנחות נוספות",
  "Compare the same selected assets": "השוואה של אותם נכסים שנבחרו",
  "Current selected holdings": "ההחזקות שנבחרו כיום",
  "Proposed allocation": "ההקצאה המוצעת",
  "Difference": "הפרש",
  "Annualized return estimate": "אומדן תשואה שנתי",
  "Annual volatility": "תנודתיות שנתית",
  "Lower estimated volatility, lower return estimate.": "תנודתיות מוערכת נמוכה יותר לצד אומדן תשואה נמוך יותר.",
  "Return and volatility estimates change together.": "אומדני התשואה והתנודתיות משתנים יחד.",
  "Volatility changes from {before} to {after}; the annual return estimate changes from {returnBefore} to {returnAfter}.": "התנודתיות משתנה מ־{before} ל־{after}; אומדן התשואה השנתי משתנה מ־{returnBefore} ל־{returnAfter}.",
  "The return estimate is negative. This goal prioritizes volatility and does not require a positive return. Consider a minimum-return goal if you want to set a floor.": "אומדן התשואה שלילי. מטרה זו נותנת עדיפות לתנודתיות ואינה דורשת תשואה חיובית. אם תרצו לקבוע רף תחתון, בחרו מטרה של תשואה מזערית.",
  "The return estimate is negative. This is an estimate from the sample and your assumptions, not a forecast.": "אומדן התשואה שלילי. זהו אומדן מהמדגם ומההנחות שלכם, ולא תחזית.",
  "Using your return assumptions": "לפי הנחות התשואה שלכם",
  "Using saved-price return estimates": "לפי אומדני תשואה ממחירים שמורים",
  "Comparison with current holdings is unavailable because current selected values could not be established.": "ההשוואה להחזקות הנוכחיות אינה זמינה כי לא ניתן לקבוע את השווי הנוכחי של הנכסים שנבחרו.",
  "Proposed weight changes": "שינויי המשקל המוצעים",
  "Proposed share %": "משקל מוצע %",
  "Change (percentage points)": "שינוי בנקודות אחוז",
  "Explore other return and volatility trade-offs": "בחינת שילובים אחרים של תשואה ותנודתיות",
  "Other modeled allocations": "הקצאות מודל אחרות",
  "Preview alternative": "בדיקת חלופה",
  "Return to your goal’s proposal": "חזרה להצעה לפי המטרה שלכם",
  "You are previewing alternative {number}; the comparison and weights below follow this selection.": "אתם בודקים את חלופה {number}; ההשוואה והמשקלים בהמשך מתייחסים לבחירה הזו.",
  "Sample and calculation details": "פרטי המדגם והחישוב",
  "Read-only analysis; no trades or holdings are changed.": "ניתוח לקריאה בלבד; לא מתבצעות עסקאות או שינויים בהחזקות.",
  "Saved prices are observations; calculation needs at least {count} common weekly returns.": "מחירים שמורים הם תצפיות; לחישוב נדרשות לפחות {count} תשואות שבועיות משותפות.",
  "Your goal": "המטרה שלכם",
  "Model estimates, not forecasts.": "אומדני מודל, ולא תחזיות.",
  "Inputs changed. Calculate a new proposal.": "הנתונים השתנו. חשבו הצעה חדשה.",
  "Percentage points": "נקודות אחוז",
  "Scope and history": "טווח והיסטוריה",
  "Select assets to compare in one quote currency.": "בחרו נכסים להשוואה במטבע מחיר אחד.",
  "Custom annual return %": "הנחת תשואה שנתית %",
  "Point {number}": "נקודה {number}",
  "Find the mix with the lowest estimated volatility. It can have a negative return estimate because this goal does not require positive returns.": "מציאת השילוב בעל התנודתיות המוערכת הנמוכה ביותר. אומדן התשואה עשוי להיות שלילי כי המטרה אינה דורשת תשואה חיובית.",
  "Seek the highest estimated return above your benchmark per unit of volatility. Requires positive feasible excess return; this is not the highest-return goal.": "חיפוש התשואה המוערכת הגבוהה ביותר מעל ריבית ההשוואה לכל יחידת תנודתיות. נדרשת תשואה עודפת חיובית אפשרית; זו אינה מטרה של התשואה הגבוהה ביותר.",
  "Find the lowest-volatility mix with an annual return estimate at least as high as your target. The target is an assumption, not a promised return.": "מציאת השילוב בעל התנודתיות הנמוכה ביותר שאומדן התשואה השנתי שלו עומד לפחות ביעד שלכם. היעד הוא הנחה, ולא תשואה מובטחת.",
  "By default, average matching weekly price returns and multiply by 52. Your optional asset-return assumptions replace these averages. This is not a forecast or compound growth rate.": "כברירת מחדל מחושב ממוצע תשואות מחיר שבועיות תואמות ומוכפל ב־52. הנחות התשואה לנכסים שהזנתם מחליפות ממוצעים אלה. זו אינה תחזית או תשואה שנתית בחישוב ריבית דריבית.",
  "Estimated size of return fluctuations, including gains and falls, scaled to one year. This is not a maximum loss or a probability.": "אומדן לעוצמת התנודות בתשואה, כולל עליות וירידות, במונחים שנתיים. זהו אינו הפסד מרבי או הסתברות.",
  "Return estimate minus your annual comparison rate, divided by estimated volatility. Negative means below that comparison rate; the ratio has no percent unit.": "אומדן התשואה פחות ריבית ההשוואה השנתית שלכם, חלקי התנודתיות המוערכת. ערך שלילי מציין תשואה מתחת לריבית ההשוואה; ליחס אין יחידת אחוז.",
  "Your annual comparison-rate assumption in this currency. Used for Sharpe ratios and maximum-Sharpe selection; it does not allocate money to cash.": "הנחת ריבית ההשוואה השנתית שלכם במטבע הזה. היא משמשת ליחסי שארפ ולבחירה לפי יחס שארפ מרבי; היא אינה מקצה כסף למזומן.",
  "Maximum share of this selected allocation in one asset. This is an upper limit, not a target; selected assets may receive 0%. Two assets need at least 50%; three need 33.34% at two decimals.": "המשקל המרבי לנכס יחיד בהקצאה שנבחרה. זהו גבול עליון, לא יעד; נכסים שנבחרו עשויים לקבל 0%. לשני נכסים נדרשים לפחות 50%; לשלושה נדרשים 33.34% בשתי ספרות אחרי הנקודה.",
  "Optional annual estimate: 5 means 5%; blank uses history, and 0 means 0%. This changes return assumptions, not saved price history.": "אומדן שנתי לפי בחירה: 5 פירושו 5%; שדה ריק משתמש בהיסטוריה, ו־0 פירושו 0%. הוא משנה את הנחות התשואה, ולא את היסטוריית המחירים השמורה.",
  "Cash distributions are not added to raw price returns. Dividends and unadjusted splits can affect the estimate; this is not a total-return calculation.": "חלוקות מזומן אינן מתווספות לתשואות מחירים לא מתואמים. דיבידנדים ופיצולים שלא תואמו עשויים להשפיע על האומדן; זהו אינו חישוב תשואה כוללת.",
  "The current comparison applies the same history and assumptions to today’s selected weights, scaled to 100%. Cash and unselected holdings are excluded. This is not your realized portfolio return.": "ההשוואה הנוכחית מיישמת את אותה היסטוריה ואת אותן ההנחות על המשקלים של ההחזקות שנבחרו כיום, מנורמלים ל־100%. מזומן והחזקות שלא נבחרו אינם נכללים. זו אינה התשואה שהתממשה בתיק שלכם.",
  "Proposed share minus current selected share, in percentage points. This is not a trade amount.": "המשקל המוצע פחות המשקל הנוכחי של הנכסים שנבחרו, בנקודות אחוז. זהו אינו סכום לעסקה.",
  "Other mixes under the same assumptions and limits. Each point trades estimated return against volatility. Select a point to preview its weights; no trades are placed.": "שילובים אחרים לפי אותן הנחות ומגבלות. כל נקודה מציגה שילוב אחר של אומדן תשואה ותנודתיות. בחרו נקודה להצגת המשקלים שלה; לא מתבצעות עסקאות.",
  "Input-list weights cover all displayed long holdings in this currency. Result comparisons use only your selected assets.": "המשקלים ברשימת הקלט כוללים את כל החזקות הלונג המוצגות במטבע הזה. השוואות התוצאות מתייחסות רק לנכסים שבחרתם.",
  "Reads saved prices without downloading new history. Choosing a longer period does not create missing observations.": "קריאת מחירים שמורים ללא הורדת היסטוריה חדשה. בחירת תקופה ארוכה יותר אינה יוצרת תצפיות חסרות.",
  "Only assets quoted in this currency are included. No currency conversion or hedging is performed.": "נכללים רק נכסים שמחירם נקוב במטבע הזה. לא מתבצעת המרת מטבע או הגנה מסיכון מטבע.",
  "Covariance shrinkage moves the sample matrix toward its diagonal. 0% uses the sample matrix; 100% removes cross-asset covariances while retaining asset variances.": "כיווץ מטריצת השונות המשותפת מקרב את המטריצה המדגמית לאלכסון שלה. 0% משתמשים במטריצה המדגמית; 100% מסירים שונויות משותפות בין נכסים תוך שמירת השונות של כל נכס.",
  "The current comparison can lie away from the curve or exceed your new weight cap; it is shown for reference.": "ההשוואה הנוכחית יכולה להימצא מחוץ לעקומה או לחרוג ממגבלת המשקל החדשה; היא מוצגת כנקודת ייחוס.",
  "Saved price count, actual dates and price basis. At least 26 common weekly returns are needed after aligning all selected assets.": "מספר המחירים השמורים, התאריכים בפועל ובסיס המחיר. לאחר התאמת כל הנכסים שנבחרו נדרשות לפחות 26 תשואות שבועיות משותפות."
});
function optimizationText(text) { return state.language === "he" ? (OPTIMIZATION_GUIDE_HE[text] || OPTIMIZATION_HE[text] || t(text)) : text; }
function optimizationEsc(text) { return esc(optimizationText(text)); }
function optimizationPhrase(text,values={}) { return optimizationText(text).replace(/\{(\w+)\}/g,(match,key)=>Object.hasOwn(values,key)?String(values[key]):match); }
function optimizationNumber(value,digits=2) { return value===null || value===undefined || value==="" || !Number.isFinite(Number(value)) ? optimizationText("Unavailable") : fmt(Math.abs(Number(value))<.5*Math.pow(10,-digits)?0:Number(value),digits); }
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
  if($("optimizationReturns"))v.returnsOpen=$("optimizationReturns").open;
  if($("optimizationFrontier"))v.frontierOpen=$("optimizationFrontier").open;
}
function optimizationInvalidate() { const v=optimizationView;v.version++;v.operation++;v.result=null;v.activePoint="solution";v.error="";v.message="Inputs changed. Calculate a new proposal.";v.calculating=false;optimizationDraft(); }
function resetOptimization() {
  const previous=optimizationView;
  if($("optimizationContent"))$("optimizationContent").innerHTML="";
  optimizationView={version:previous.version+1,operation:previous.operation+1,loading:false,calculating:false,data:null,result:null,accounts:[],currencies:[],selected:[],overrides:{},initialized:false,drafts:{},assetsOpen:true,step:"assets",returnsOpen:false,frontierOpen:false,activePoint:"solution",error:"",message:"",config:{account_id:"",period:"3y",currency:"",objective:"min_variance",max_weight_percent:"100",risk_free_rate_percent:"0",target_return_percent:"",shrinkage_percent:"10"}};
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
  return ({raw_prices:OPTIMIZATION_HELP.raw,raw_basis:OPTIMIZATION_HELP.raw,unadjusted_prices:OPTIMIZATION_HELP.raw,limited_history:"Fewer than 52 matching weekly returns are available. Estimates rely on limited history.",stale_history:"The latest shared observations are older than 14 days.",stale_common_history:"The latest shared observations are older than 14 days.",stale_prices:"Some latest asset prices are more than 7 days old.",missing_current_values:"Some current position values are unavailable.",current_weights_unavailable:"Some current position values are unavailable.",covariance_stabilized:"Covariance required numerical stabilization.",singular_covariance:"The covariance matrix is singular. Some allocation combinations have no distinct estimated risk.",partial_frontier:"Some frontier points could not be solved. Available points remain visible.",current_exceeds_cap:"The current comparison can lie away from the curve or exceed your new weight cap; it is shown for reference."})[String(code).replace(/^optimization_/,"")] || optimizationReason(code);
}
function optimizationAssetLabel(asset) {
  const market=asset.resolved_stock_market || (["NYSE","NASDAQ","TASE","AMEX","LSE","XETRA","TSX"].includes(asset.stock_market)?asset.stock_market:"");
  return [asset.symbol,market].filter(Boolean).join(" · ");
}
function optimizationAssetIdentity(asset) {
  const saved=optimizationView.data?.assets?.find(row=>row.id===asset.id) || {};
  const name=[asset.name,saved.name].find(value=>typeof value==="string" && value.trim() && value.trim()!==asset.symbol);
  return `<span class="optimization-company" dir="auto">${esc(name || optimizationText("Company name unavailable"))}</span><bdi class="optimization-listing" dir="ltr">${esc(optimizationAssetLabel({...saved,...asset}))}</bdi>`;
}
const OPTIMIZATION_HELP={
  min_variance:"Find the mix with the lowest estimated volatility. It can have a negative return estimate because this goal does not require positive returns.",
  max_sharpe:"Seek the highest estimated return above your benchmark per unit of volatility. Requires positive feasible excess return; this is not the highest-return goal.",
  target_return:"Find the lowest-volatility mix with an annual return estimate at least as high as your target. The target is an assumption, not a promised return.",
  return:"By default, average matching weekly price returns and multiply by 52. Your optional asset-return assumptions replace these averages. This is not a forecast or compound growth rate.",
  volatility:"Estimated size of return fluctuations, including gains and falls, scaled to one year. This is not a maximum loss or a probability.",
  sharpe:"Compares the return above your chosen annual benchmark with estimated fluctuations. Higher means more excess return per unit of volatility under the same assumptions. Negative means below the benchmark, even when the return estimate is positive. Calculation: return estimate minus comparison rate, divided by volatility; no percent unit.",
  benchmark:"Your annual comparison-rate assumption in this currency. Used for Sharpe ratios and maximum-Sharpe selection; it does not allocate money to cash.",
  cap:"Maximum share of this selected allocation in one asset. This is an upper limit, not a target; selected assets may receive 0%. Two assets need at least 50%; three need 33.34% at two decimals.",
  override:"Optional annual estimate: 5 means 5%; blank uses history, and 0 means 0%. This changes return assumptions, not saved price history.",
  raw:"Cash distributions are not added to raw price returns. Dividends and unadjusted splits can affect the estimate; this is not a total-return calculation.",
  current:"The current comparison applies the same history and assumptions to today’s selected weights, scaled to 100%. Cash and unselected holdings are excluded. This is not your realized portfolio return.",
  change:"Proposed share minus current selected share, in percentage points. This is not a trade amount.",
  frontier:"Other mixes under the same assumptions and limits. Each point trades estimated return against volatility. Select a point to preview its weights; no trades are placed.",
  input:"Input-list weights cover all displayed long holdings in this currency. Result comparisons use only your selected assets.",
  range:"Lowest and highest return estimates available under your allocation limits. Actual future returns can fall outside this range.",
  history:"Saved price count, actual dates and price basis. At least 26 common weekly returns are needed after aligning all selected assets."
};
function optimizationTip(label,help) {
  return `<button type="button" class="optimization-help" data-explanation="${esc(optimizationText(help))}" aria-describedby="riskBadgeExplanation" aria-label="${esc(optimizationText(label)+": "+optimizationText(help))}"><span aria-hidden="true">?</span></button>`;
}
function optimizationLabel(label,help) {return `<span class="optimization-label">${optimizationEsc(label)}${help?optimizationTip(label,help):""}</span>`;}
function optimizationGoalText() {return {min_variance:"Lower estimated volatility",max_sharpe:"Higher return per unit of volatility",target_return:"Meet a minimum return estimate"}[optimizationView.config.objective] || "Lower estimated volatility";}

function optimizationSelectedPoint() { const v=optimizationView;return v.activePoint==="solution" ? v.result?.solution : v.result?.frontier?.[Number(v.activePoint)]; }
function optimizationWeights(solution,index,asset) {
  const values=solution?.weights;
  const weight=Array.isArray(values) ? values[index] : values && typeof values==="object" ? values[asset.id] : null;
  return typeof weight==="number" && Number.isFinite(weight) ? weight*100 : null;
}
function optimizationInline(value) { return state.language==="he"?"\u2066"+value+"\u2069":String(value); }
function optimizationPointDescription(point,label,result) {
  return [optimizationText(label),`${optimizationText("Annualized return estimate")}: ${optimizationInline(optimizationPct(point?.expected_return_percent))}`,
    `${optimizationText("Annual volatility")}: ${optimizationInline(optimizationPct(point?.volatility_percent))}`,`${optimizationText("Sharpe ratio")}: ${optimizationInline(optimizationNumber(point?.sharpe))}`,
    `${result.observations ?? 0} ${optimizationText("matching weekly returns")}`,optimizationInline(`${formatDate(result.from)} – ${formatDate(result.to)}`)].join("\n");
}
function optimizationChart(result) {
  const frontier=(result.frontier || []).map((point,index)=>({...point,index})).filter(point=>Number.isFinite(point.volatility_percent)&&Number.isFinite(point.expected_return_percent));
  if(!frontier.length)return `<p class="section-note">${optimizationEsc("No frontier chart is available for these inputs.")}</p>`;
  const chosen=optimizationSelectedPoint(),current=result.current,valid=point=>point&&Number.isFinite(point.volatility_percent)&&Number.isFinite(point.expected_return_percent);
  const all=[...frontier,chosen,current].filter(valid),minX=Math.min(...all.map(p=>p.volatility_percent)),maxX=Math.max(...all.map(p=>p.volatility_percent)),minY=Math.min(...all.map(p=>p.expected_return_percent)),maxY=Math.max(...all.map(p=>p.expected_return_percent));
  const compact=$("optimizationContent")?.clientWidth<650,w=compact?360:760,h=260,left=compact?54:68,right=compact?15:22,top=20,bottom=38,dx=maxX-minX || Math.max(Math.abs(maxX)*.1,1),dy=maxY-minY || Math.max(Math.abs(maxY)*.1,1);
  const x=value=>left+(.06+.88*(value-minX)/dx)*(w-left-right),y=value=>h-bottom-(.06+.88*(value-minY)/dy)*(h-top-bottom);
  const grid=[0,.5,1].map(part=>`<line class="optimization-grid" x1="${left}" x2="${w-right}" y1="${y(minY+dy*part)}" y2="${y(minY+dy*part)}"/><text x="${left-10}" y="${y(minY+dy*part)+4}" text-anchor="end">${esc(optimizationNumber(minY+dy*part,1))}</text><text x="${x(minX+dx*part)}" y="${h-10}" text-anchor="middle">${esc(optimizationNumber(minX+dx*part,1))}</text>`).join("");
  const path=frontier.map((point,index)=>`${index?"L":"M"}${x(point.volatility_percent).toFixed(2)},${y(point.expected_return_percent).toFixed(2)}`).join(" ");
  const pointAttrs=(point,label)=>`tabindex="0" aria-describedby="riskBadgeExplanation" data-explanation="${esc(optimizationPointDescription(point,label,result))}" aria-label="${esc(optimizationPointDescription(point,label,result))}"`;
  const dots=frontier.map(point=>`<circle id="optimizationFrontierPoint-${point.index}" class="optimization-point${String(point.index)===String(optimizationView.activePoint)?" selected":""}" data-optimization-point="${point.index}" cx="${x(point.volatility_percent)}" cy="${y(point.expected_return_percent)}" r="5" role="button" ${pointAttrs(point,optimizationPhrase("Alternative allocation {number}",{number:point.index+1}))}/>`).join("");
  const marker=valid(current)?`<path id="optimizationCurrentPoint" class="optimization-current-point" d="M${x(current.volatility_percent)},${y(current.expected_return_percent)-7}l7,7l-7,7l-7,-7Z" role="img" ${pointAttrs(current,"Current selected holdings")}/>`:"";
  const selected=valid(chosen)?`<circle id="optimizationChosenPoint" class="optimization-point selected" cx="${x(chosen.volatility_percent)}" cy="${y(chosen.expected_return_percent)}" r="7" role="img" ${pointAttrs(chosen,"Proposed allocation")}/>`:"";
  const rows=frontier.map(point=>`<tr><th scope="row">${point.index+1}</th><td><bdi>${esc(optimizationPct(point.expected_return_percent))}</bdi></td><td><bdi>${esc(optimizationPct(point.volatility_percent))}</bdi></td><td><bdi>${esc(optimizationNumber(point.sharpe))}</bdi></td><td><button type="button" class="secondary compact-button" data-optimization-point="${point.index}" aria-pressed="${String(String(point.index)===String(optimizationView.activePoint))}" aria-label="${esc(optimizationPointDescription(point,optimizationPhrase("Alternative allocation {number}",{number:point.index+1}),result))}">${optimizationEsc("Preview alternative")}</button></td></tr>`).join("");
  return `<figure class="optimization-plot"><figcaption class="optimization-legend"><span>${optimizationEsc("Other modeled allocations")}</span><span>${optimizationEsc("Proposed allocation")}</span><span>${optimizationEsc("Current selected holdings")}</span></figcaption><div class="optimization-chart-axis">${optimizationLabel("Annualized return estimate",OPTIMIZATION_HELP.return)}<span>(%)</span></div><svg viewBox="0 0 ${w} ${h}" role="group" aria-label="${optimizationEsc("Other modeled allocations")}"><title>${optimizationEsc("Other modeled allocations")}</title>${grid}<path class="optimization-frontier-line" d="${path}"/>${dots}${marker}${selected}</svg><div class="optimization-chart-axis optimization-axis-x">${optimizationLabel("Annual volatility",OPTIMIZATION_HELP.volatility)}<span>(%)</span></div><p class="section-note">${optimizationEsc(OPTIMIZATION_HELP.frontier)} ${optimizationEsc("The current comparison can lie away from the curve or exceed your new weight cap; it is shown for reference.")}</p><details class="optimization-frontier-table"><summary>${optimizationEsc("View frontier allocations")}</summary><div class="table-wrap optimization-data-scroll" tabindex="0" role="region" aria-label="${optimizationEsc("View frontier allocations")}"><table><thead><tr>${["Allocation","Annualized return estimate","Annual volatility","Sharpe ratio","Preview alternative"].map(label=>`<th scope="col">${optimizationEsc(label)}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div></details></figure>`;
}
function optimizationDelta(value,before) {
  if(!Number.isFinite(value)||!Number.isFinite(before))return optimizationText("Unavailable");
  const difference=value-before,rounded=Math.abs(difference)<.005?0:difference;
  return `${rounded>0?"+":""}${optimizationNumber(rounded)}`;
}
function optimizationResultHtml(result) {
  const v=optimizationView,selected=optimizationSelectedPoint(),assets=result.assets || [],current=result.current,currentKnown=current&&current.status!=="unavailable"?current:null;
  let html=`<section class="optimization-results" aria-labelledby="optimizationResultTitle"><div class="optimization-result-heading"><h3 id="optimizationResultTitle" tabindex="-1">${optimizationEsc("Your allocation proposal")}</h3><span class="section-note">${optimizationEsc("Model estimates, not forecasts.")}</span></div>`;
  const account=(v.data?.accounts || v.accounts).find(row=>row.id===v.config.account_id),scopeAccount=v.config.account_id?(account?accountLabel(account):optimizationText("Unavailable")):optimizationText("All investment accounts"),scopeCurrency=result.currency || v.config.currency;
  html+=`<p class="optimization-result-scope"><span dir="auto">${esc(scopeAccount)}</span><span aria-hidden="true"> · </span><bdi>${esc(typeof currencyDisplayLabel==="function"?currencyDisplayLabel(scopeCurrency):scopeCurrency)}</bdi><span aria-hidden="true"> · </span><span><bdi>${assets.length}</bdi> ${optimizationEsc("selected assets")}</span></p>`;
  const recoveryAssets=["insufficient_common_history","ineligible_assets","invalid_returns","constant_returns"].includes(result.reason);
  if(result.status!=="ok" || !selected)return html+`<p class="optimization-notice optimization-warning">${optimizationEsc(optimizationReason(result.reason))}</p>${result.feasible_return_range?`<p>${optimizationLabel("Feasible annual return range",OPTIMIZATION_HELP.range)}: <bdi>${esc(optimizationPct(result.feasible_return_range.min_percent))} – ${esc(optimizationPct(result.feasible_return_range.max_percent))}</bdi></p>`:""}<button type="button" class="secondary" data-optimization-step="${recoveryAssets?"assets":"goal"}">${optimizationEsc(recoveryAssets?"Change assets":"Adjust goal")}</button></section>`;
  html+=`<p class="optimization-result-goal">${optimizationEsc("Your goal")}: <strong>${optimizationEsc(optimizationGoalText())}</strong>${optimizationTip("Your goal",OPTIMIZATION_HELP[v.config.objective])}</p>`;
  if(v.activePoint!=="solution")html+=`<div class="optimization-preview-note"><p>${esc(optimizationPhrase("You are previewing alternative {number}; the comparison and weights below follow this selection.",{number:Number(v.activePoint)+1}))}</p><button type="button" class="secondary compact-button" id="optimizationOriginal">${optimizationEsc("Return to your goal’s proposal")}</button></div>`;
  if(currentKnown && assets.some((asset,index)=>optimizationWeights(currentKnown,index,asset)>Number(v.config.max_weight_percent)+1e-6))html+=`<p class="optimization-notice optimization-cap-comparison">${optimizationEsc("Your current mix exceeds the new per-asset limit. The proposal meets that limit, so it can have higher estimated volatility than your current mix.")}</p>`;
  const comparable=[currentKnown?.volatility_percent,currentKnown?.expected_return_percent,selected.volatility_percent,selected.expected_return_percent].every(Number.isFinite);
  if(comparable){const lower=selected.volatility_percent<currentKnown.volatility_percent-.005 && selected.expected_return_percent<currentKnown.expected_return_percent-.005;
    html+=`<div class="optimization-tradeoff"><h4>${optimizationEsc(lower?"Lower estimated volatility, lower return estimate.":"Return and volatility estimates change together.")}</h4><p>${esc(optimizationPhrase("Volatility changes from {before} to {after}; the annual return estimate changes from {returnBefore} to {returnAfter}.",{before:optimizationInline(optimizationPct(currentKnown.volatility_percent)),after:optimizationInline(optimizationPct(selected.volatility_percent)),returnBefore:optimizationInline(optimizationPct(currentKnown.expected_return_percent)),returnAfter:optimizationInline(optimizationPct(selected.expected_return_percent))}))}</p></div>`;
  }else html+=`<p class="optimization-notice">${optimizationEsc("Comparison with current holdings is unavailable because current selected values could not be established.")}</p>`;
  if(Number.isFinite(selected.expected_return_percent)&&Number(selected.expected_return_percent.toFixed(2))<0)html+=`<p class="optimization-notice optimization-warning optimization-negative-return">${optimizationEsc(v.activePoint==="solution" && v.config.objective==="min_variance"?"The return estimate is negative. This goal prioritizes volatility and does not require a positive return. Consider a minimum-return goal if you want to set a floor.":"The return estimate is negative. This is an estimate from the sample and your assumptions, not a forecast.")}</p>`;
  const metrics=[["Annualized return estimate","expected_return_percent",OPTIMIZATION_HELP.return,true],["Annual volatility","volatility_percent",OPTIMIZATION_HELP.volatility,true],["Sharpe ratio","sharpe",OPTIMIZATION_HELP.sharpe,false]];
  html+=`<table class="optimization-comparison" role="table" aria-label="${optimizationEsc("Compare the same selected assets")}"><thead><tr><th scope="col">${optimizationEsc("Compare the same selected assets")}</th>${["Current selected holdings","Proposed allocation","Difference"].map(label=>`<th scope="col">${optimizationEsc(label)}</th>`).join("")}</tr></thead><tbody>${metrics.map(([label,key,help,percent])=>`<tr><th scope="row">${optimizationLabel(label,help)}</th><td data-label="${optimizationEsc("Current selected holdings")}"><bdi>${esc(percent?optimizationPct(currentKnown?.[key]):optimizationNumber(currentKnown?.[key]))}</bdi></td><td data-label="${optimizationEsc("Proposed allocation")}" class="optimization-proposed-value"><bdi>${esc(percent?optimizationPct(selected[key]):optimizationNumber(selected[key]))}</bdi></td><td data-label="${optimizationEsc("Difference")}"><bdi>${esc(optimizationDelta(selected[key],currentKnown?.[key]))}</bdi>${percent?`<small>${optimizationEsc("Percentage points")}</small>`:""}</td></tr>`).join("")}</tbody></table>`;
  html+=`<p class="section-note optimization-benchmark">${optimizationLabel("Annual comparison rate",OPTIMIZATION_HELP.benchmark)}: <bdi>${esc(optimizationPct(Number(v.config.risk_free_rate_percent)))}</bdi></p>`;
  const custom=v.selected.some(id=>String(v.overrides[id] ?? "").trim()!=="");
  html+=`<p class="optimization-sample-strip"><span>${result.observations ?? 0} ${optimizationEsc("matching weekly returns")}</span><bdi>${esc(formatDate(result.from))} – ${esc(formatDate(result.to))}</bdi><span>${optimizationEsc(custom?"Using your return assumptions":"Using saved-price return estimates")}</span>${optimizationTip("Price history",result.basis==="adjusted_close"?OPTIMIZATION_HELP.history:OPTIMIZATION_HELP.raw)}</p>`;
  html+=(result.warnings || []).map(code=>`<p class="section-note optimization-result-warning">${optimizationEsc(optimizationWarning(code))}</p>`).join("");
  const ordered=assets.map((asset,index)=>({asset,index,weight:optimizationWeights(selected,index,asset),before:optimizationWeights(currentKnown,index,asset)})).sort((a,b)=>(Math.abs(b.weight-(b.before ?? 0)) || 0)-(Math.abs(a.weight-(a.before ?? 0)) || 0));
  html+=`<h4 class="optimization-weights-title">${optimizationEsc("Proposed weight changes")}${optimizationTip("Proposed weight changes",OPTIMIZATION_HELP.current)}</h4><div class="table-wrap optimization-data-scroll" data-optimization-scroll="weights" tabindex="0" role="region" aria-label="${optimizationEsc("Proposed weight changes")}"><table class="optimization-weights" role="table"><thead><tr>${[["Company and listing",null],["Current weight %",OPTIMIZATION_HELP.current],["Proposed share %",OPTIMIZATION_HELP.cap],["Change (percentage points)",OPTIMIZATION_HELP.change]].map(([label,help])=>`<th scope="col">${optimizationLabel(label,help)}</th>`).join("")}</tr></thead><tbody>${ordered.map(({asset,weight,before})=>`<tr><th scope="row">${optimizationAssetIdentity(asset)}</th><td data-label="${optimizationEsc("Current weight %")}"><bdi>${esc(optimizationPct(before))}</bdi></td><td data-label="${optimizationEsc("Proposed share %")}"><bdi>${esc(optimizationPct(weight))}</bdi>${weight!==null?`<span class="optimization-weight-track" aria-hidden="true"><span style="width:${Math.max(0,Math.min(100,weight))}%"></span></span>`:""}</td><td data-label="${optimizationEsc("Change (percentage points)")}"><bdi>${esc(optimizationDelta(weight,before))}</bdi></td></tr>`).join("")}</tbody></table></div>`;
  html+=`<details id="optimizationFrontier" class="optimization-frontier-disclosure"${v.frontierOpen?" open":""}><summary>${optimizationEsc("Explore other return and volatility trade-offs")}${optimizationTip("Other modeled allocations",OPTIMIZATION_HELP.frontier)}</summary>${optimizationChart(result)}</details>`;
  html+=`<details class="optimization-coverage"><summary>${optimizationEsc("Sample and calculation details")}</summary><p>${optimizationEsc("Actual sample")}: <bdi>${esc(formatDate(result.from))} – ${esc(formatDate(result.to))}</bdi> · ${result.observations ?? 0} ${optimizationEsc("matching weekly returns")}</p><p>${optimizationEsc("Requested history")}: <bdi>${esc(formatDate(result.requested_from))} – ${esc(formatDate(result.requested_to))}</bdi></p><p>${optimizationEsc("Annualization")}: ${result.annualization || 52} ${optimizationEsc("weeks per year")} · ${optimizationEsc(result.basis==="adjusted_close"?"Provider adjusted close":"Unadjusted close")} · ${optimizationEsc("Covariance shrinkage %")}: ${esc(optimizationNumber(result.shrinkage_percent))}</p>${result.feasible_return_range?`<p>${optimizationLabel("Feasible annual return range",OPTIMIZATION_HELP.range)}: <bdi>${esc(optimizationPct(result.feasible_return_range.min_percent))} – ${esc(optimizationPct(result.feasible_return_range.max_percent))}</bdi></p>`:""}${result.intervals?.length?`<details><summary>${optimizationEsc("Actual weekly intervals")} (${result.intervals.length})</summary><div class="table-wrap optimization-data-scroll" tabindex="0" role="region" aria-label="${optimizationEsc("Actual weekly intervals")}"><table class="optimization-intervals-table"><thead><tr><th scope="col">${optimizationEsc("From")}</th><th scope="col">${optimizationEsc("To")}</th></tr></thead><tbody>${result.intervals.map(row=>`<tr><td>${esc(formatDate(row.from))}</td><td>${esc(formatDate(row.to))}</td></tr>`).join("")}</tbody></table></div></details>`:""}</details><p class="section-note">${optimizationEsc("These are statistical estimates from saved history and your assumptions. Expected returns and allocations can change substantially with the sample. They do not predict future returns or assess personal suitability.")}</p></section>`;
  return html;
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
  if($("optimizationStep-results"))$("optimizationStep-results").disabled=!optimizationView.result || optimizationView.loading || optimizationView.calculating;
  if($("optimizationStep-goal"))$("optimizationStep-goal").disabled=!optimizationSelectionReady();
  if($("optimizationContinue"))$("optimizationContinue").disabled=!optimizationSelectionReady();
  if(hint){hint.textContent=optimizationText(readiness.message);hint.hidden=!readiness.message;}
  if($("optimizationCapHint"))$("optimizationCapHint").textContent=optimizationCapHint();
  return readiness;
}
function optimizationSelectionReady() {
  const v=optimizationView;
  return Boolean(v.data&&!v.loading&&!v.calculating&&v.selected.length>=2&&v.selected.length<=(v.data.max_assets || 30));
}
function optimizationAssetsHtml(assets,disabled) {
  const v=optimizationView,eligible=assets.filter(asset=>asset.eligible).length;
  const guidance=eligible===1?"Only one asset is eligible in this scope. Choose another account or currency, or maintain saved history for another holding.":v.selected.length===1?"Select at least one more asset in this currency.":"";
  let html=`<section class="optimization-asset-selection" aria-labelledby="optimizationAssetsTitle"><div class="optimization-view-heading"><h3 id="optimizationAssetsTitle" tabindex="-1">${optimizationEsc("Choose assets")}</h3><span class="optimization-selection-count">${esc(optimizationPhrase("{selected} selected · {eligible} eligible",{selected:v.selected.length,eligible}))}</span></div>`;
  if(guidance)html+=`<p class="optimization-notice optimization-warning">${optimizationEsc(guidance)}</p>`;
  html+=`<div class="optimization-selection-toolbar"><p class="section-note">${optimizationEsc("Select assets to compare in one quote currency.")}</p><div><button id="optimizationSelectAll" type="button" class="secondary compact-button"${disabled}>${optimizationEsc("Select all available")}</button><button id="optimizationClear" type="button" class="secondary compact-button"${disabled}>${optimizationEsc("Clear selection")}</button></div></div>`;
  if(assets.length)html+=`<div class="table-wrap optimization-assets-scroll" data-optimization-scroll="assets" tabindex="0" role="region" aria-label="${optimizationEsc("Choose assets")}"><table class="optimization-table" role="table"><thead><tr><th scope="col"><span class="sr-only">${optimizationEsc("Select asset")}</span></th><th scope="col">${optimizationEsc("Company and listing")}</th><th scope="col">${optimizationLabel("Current share %",OPTIMIZATION_HELP.input)}</th><th scope="col">${optimizationLabel("Price history",OPTIMIZATION_HELP.history)}</th></tr></thead><tbody>${assets.map((asset,index)=>`<tr class="${asset.eligible?"":"optimization-asset-ineligible"}"><td class="optimization-select-cell"><label class="optimization-checkbox-target"><input id="optimizationAsset-${index}" type="checkbox" data-optimization-asset="${esc(asset.id)}" aria-label="${esc(`${optimizationText("Select asset")}: ${asset.name || optimizationAssetLabel(asset)}`)}"${v.selected.includes(asset.id)?" checked":""}${!asset.eligible || v.loading || v.calculating?" disabled":""}/></label></td><th scope="row">${optimizationAssetIdentity(asset)}${!asset.eligible?`<p class="section-note optimization-asset-reason">${optimizationEsc(optimizationReason(asset.status))}</p>`:""}</th><td><span class="optimization-cell-label">${optimizationLabel("Current share %",OPTIMIZATION_HELP.input)}</span><bdi>${esc(optimizationPct(asset.current_weight_percent))}</bdi></td><td><span class="optimization-cell-label">${optimizationLabel("Price history",OPTIMIZATION_HELP.history)}</span><div class="optimization-history-facts"><span><bdi>${esc(asset.price_count ?? 0)}</bdi> ${optimizationEsc("Saved prices")}</span><span><bdi>${asset.from?`${esc(formatDate(asset.from))} – ${esc(formatDate(asset.to))}`:optimizationEsc("No saved history")}</bdi></span></div></td></tr>`).join("")}</tbody></table></div>`;
  else html+=`<p class="optimization-notice">${optimizationEsc("No eligible assets in this account and currency. Add supported long holdings and saved price history, or choose another scope.")}</p>`;
  html+=`<div class="optimization-step-actions"><button id="optimizationContinue" type="button"${optimizationSelectionReady()?"":" disabled"} aria-describedby="optimizationSelectionHint">${optimizationEsc("Continue to goal")}</button><p id="optimizationSelectionHint" class="optimization-run-hint" role="status">${v.selected.length<2 || v.selected.length>(v.data.max_assets || 30)?optimizationEsc("Select at least two assets and no more than 30."):""}</p></div>`;
  if(v.data.excluded?.length)html+=`<details id="optimizationExclusions" class="optimization-coverage"${v.exclusionsOpen?" open":""}><summary>${optimizationEsc("Excluded holdings")} (${v.data.excluded.length})</summary><p class="section-note">${optimizationEsc("Cash, shorts, derivatives, unsupported assets and other currencies are outside this allocation.")}</p><ul>${v.data.excluded.map(asset=>`<li><bdi>${esc(optimizationAssetLabel(asset))}</bdi>${asset.currency && typeof currencyDisplayLabel==="function"?` · <bdi>${esc(currencyDisplayLabel(asset.currency))}</bdi>`:""} · ${optimizationEsc(optimizationReason(asset.reason || asset.status))}</li>`).join("")}</ul></details>`;
  return html+`</section>`;
}
function optimizationReturnsHtml(assets,disabled) {
  const v=optimizationView,custom=v.selected.filter(id=>String(v.overrides[id] ?? "").trim()!=="").length;
  return `<details id="optimizationReturns" class="optimization-returns"${v.returnsOpen?" open":""}><summary>${optimizationEsc("Optional return assumptions")}${custom?`<span class="optimization-selection-count">${esc(optimizationPhrase("{count} custom return assumptions",{count:custom}))}</span>`:""}</summary><p id="optimizationOverrideHelp" class="section-note">${optimizationEsc(OPTIMIZATION_HELP.override)}</p><div class="table-wrap optimization-data-scroll" data-optimization-scroll="returns" tabindex="0" role="region" aria-label="${optimizationEsc("Optional return assumptions")}"><table class="optimization-returns-table"><thead><tr><th scope="col">${optimizationEsc("Company and listing")}</th><th scope="col">${optimizationLabel("Custom annual return %",OPTIMIZATION_HELP.override)}</th></tr></thead><tbody>${assets.map((asset,index)=>`<tr${v.selected.includes(asset.id)?"":" hidden"}><th scope="row">${optimizationAssetIdentity(asset)}</th><td><input id="optimizationReturn-${index}" type="number" step="any" min="-10000" max="10000" inputmode="decimal" data-optimization-return="${esc(asset.id)}" value="${esc(v.overrides[asset.id] ?? "")}" placeholder="${optimizationEsc("Historical estimate")}" aria-label="${esc(optimizationText("Custom annual return %")+": "+(asset.name || optimizationAssetLabel(asset)))}" aria-describedby="optimizationOverrideHelp"${!asset.eligible || v.loading || v.calculating?" disabled":""}/></td></tr>`).join("")}</tbody></table></div></details>`;
}
function optimizationGo(step) {
  const v=optimizationView;
  if(v.loading || v.calculating || !["assets","goal","results"].includes(step) || step==="goal"&&!optimizationSelectionReady() || step==="results"&&!v.result)return;
  optimizationCapture();v.step=step;renderOptimization();
  const card=$("optimizationModal")?.querySelector?.(".modal-card");if(card)card.scrollTop=0;
  const heading=step==="assets"?"optimizationAssetsTitle":step==="goal"?"optimizationGoalTitle":"optimizationResultTitle";
  $(heading)?.focus?.({preventScroll:true});
}
function renderOptimization() {
  const target=$("optimizationContent");if(!target)return;
  optimizationCapture();
  const active=document.activeElement,id=active?.id,start=active?.selectionStart,end=active?.selectionEnd;
  const scroll=[...(target.querySelectorAll?.("[data-optimization-scroll]") || [])].map(node=>({key:node.dataset.optimizationScroll,top:node.scrollTop,left:node.scrollLeft}));
  const v=optimizationView,c=v.config,d=v.data,disabled=v.calculating || v.loading?" disabled":"",step=v.step || "assets";
  let html=`<nav class="optimization-steps" aria-label="${optimizationEsc("Allocation steps")}">${[["assets","Choose assets"],["goal","Choose goal"],["results","Review proposal"]].map(([key,label],index)=>`<button id="optimizationStep-${key}" type="button" data-optimization-step="${key}" aria-pressed="${String(step===key)}"${v.loading || v.calculating || key==="goal"&&!optimizationSelectionReady() || key==="results"&&!v.result?" disabled":""}><span aria-hidden="true">${index+1}</span>${optimizationEsc(label)}</button>`).join("")}</nav><p id="optimizationStatus" class="status-line optimization-status" role="status">${optimizationEsc(v.loading?"Loading saved asset history…":v.calculating?"Calculating allocations…":v.error || v.message)}</p>`;
  html+=`<form id="optimizationForm" novalidate${step==="results"?" hidden":""}><section id="optimizationAssetsView" class="optimization-view"${step==="assets"?"":" hidden"}><div class="optimization-controls"><label class="field" for="optimizationAccount">${optimizationLabel("Investment account",null)}<select id="optimizationAccount"${disabled}><option value="">${optimizationEsc("All investment accounts")}</option>${(d?.accounts || v.accounts).filter(account=>account.type==="Investment").map(account=>`<option value="${esc(account.id)}"${c.account_id===account.id?" selected":""}>${esc(accountLabel(account))}</option>`).join("")}</select></label><label class="field" for="optimizationCurrency">${optimizationLabel("Currency","Only assets quoted in this currency are included. No currency conversion or hedging is performed.")}<select id="optimizationCurrency"${disabled}>${!c.currency?`<option value="">${optimizationEsc("Choose currency")}</option>`:""}${(d?.currencies || v.currencies).map(currency=>`<option value="${esc(currency)}"${c.currency===currency?" selected":""}>${esc(typeof currencyDisplayLabel==="function"?currencyDisplayLabel(currency):currency)}</option>`).join("")}</select></label><label class="field" for="optimizationPeriod">${optimizationLabel("History","Reads saved prices without downloading new history. Choosing a longer period does not create missing observations.")}<select id="optimizationPeriod"${disabled}>${["1y","3y","5y"].map(period=>`<option value="${period}"${c.period===period?" selected":""}>${optimizationEsc({"1y":"1 year","3y":"3 years","5y":"5 years"}[period])}</option>`).join("")}</select></label><button id="optimizationReload" type="button" class="secondary"${disabled}>${optimizationEsc("Reload saved history")}</button></div>${d?optimizationAssetsHtml(d.assets || [],disabled):""}</section>`;
  if(d){
    const field=(id,label,value,min,max,help)=>`<label class="field" for="${id}">${optimizationLabel(label,help)}<input id="${id}" type="number" step="any" inputmode="decimal" min="${min}" max="${max}" value="${esc(value)}"${disabled}/></label>`;
    html+=`<section id="optimizationGoalView" class="optimization-view"${step==="goal"?"":" hidden"}><div class="optimization-view-heading"><h3 id="optimizationGoalTitle" tabindex="-1">${optimizationEsc("Choose goal")}</h3><span class="optimization-selection-count">${v.selected.length} ${optimizationEsc("selected assets")}</span></div><div class="optimization-goal-layout"><label class="field optimization-objective" for="optimizationObjective">${optimizationLabel("What should this allocation aim for?",OPTIMIZATION_HELP[c.objective])}<select id="optimizationObjective" aria-describedby="optimizationGoalExplanation"${disabled}>${["min_variance","max_sharpe","target_return"].map(objective=>`<option value="${objective}"${c.objective===objective?" selected":""}>${optimizationEsc({min_variance:"Lower estimated volatility",max_sharpe:"Higher return per unit of volatility",target_return:"Meet a minimum return estimate"}[objective])}</option>`).join("")}</select></label>${field("optimizationMaxWeight","Maximum share per asset %",c.max_weight_percent,.01,100,OPTIMIZATION_HELP.cap)}${c.objective==="target_return"?field("optimizationTarget","Minimum annual return estimate %",c.target_return_percent,-10000,10000,OPTIMIZATION_HELP.target_return):""}</div><p id="optimizationGoalExplanation" class="optimization-goal-explanation">${optimizationEsc(OPTIMIZATION_HELP[c.objective])}</p><p id="optimizationCapHint" class="section-note">${esc(optimizationCapHint())}</p><details id="optimizationAdvanced" class="optimization-coverage"${v.advancedOpen?" open":""}><summary>${optimizationEsc("More assumptions")}</summary><div class="optimization-parameters">${field("optimizationRiskFree","Annual comparison rate %",c.risk_free_rate_percent,-10000,10000,OPTIMIZATION_HELP.benchmark)}${field("optimizationShrinkage","Covariance shrinkage %",c.shrinkage_percent,0,100,"Changes how strongly the calculation uses relationships between assets’ past returns. 0% keeps the measured relationships. 100% ignores relationships between assets and keeps each asset’s own estimated fluctuations. The default 10% moves partway between these. This changes the estimate; it is not data accuracy or a guarantee of lower risk.")}</div></details>${optimizationReturnsHtml(d.assets || [],disabled)}<div class="optimization-step-actions"><button id="optimizationBackAssets" type="button" class="secondary" data-optimization-step="assets"${disabled}>${optimizationEsc("Back to assets")}</button><button id="optimizationRun" type="submit" aria-describedby="optimizationRunHint"${disabled}>${optimizationEsc("Calculate proposal")}</button><p id="optimizationRunHint" class="optimization-run-hint" role="status" aria-live="polite"></p></div></section>`;
  }
  html+=`</form><section id="optimizationResultsView" class="optimization-view"${step==="results"?"":" hidden"}>${v.result?optimizationResultHtml(v.result):""}</section><p class="section-note optimization-readonly">${optimizationEsc("Read-only analysis; no trades or holdings are changed.")}</p>`;
  target.innerHTML=html;v.renderedScope=optimizationScope();optimizationUpdateReadiness();
  if(id && $(id) && !$(id).disabled){$(id).focus?.({preventScroll:true});if(Number.isInteger(start) && Number.isInteger(end))try{$(id).setSelectionRange?.(start,end);}catch{}}
  for(const position of scroll){const node=[...(target.querySelectorAll?.("[data-optimization-scroll]") || [])].find(node=>node.dataset.optimizationScroll===position.key);if(node){node.scrollTop=position.top;node.scrollLeft=position.left;}}
}
async function loadOptimization() {
  if(optimizationView.calculating){renderOptimization();return false;}
  optimizationCapture();if(optimizationView.data)optimizationDraft();
  const v=optimizationView,version=++v.version;v.step="assets";v.loading=true;v.result=null;v.error="";v.message="";renderOptimization();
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
  try{const result=await api("/api/portfolio/optimization",{method:"POST",body:JSON.stringify(payload)});if(operation!==optimizationView.operation || version!==optimizationView.version)return;v.result=result;v.activePoint="solution";v.step="results";v.frontierOpen=false;}
  catch(error){if(operation!==optimizationView.operation || version!==optimizationView.version)return;const code=error?.code || error?.message;v.error=String(code || "").startsWith("optimization_") ? optimizationReason(code) : "Could not calculate allocations. Your assumptions are retained. Use Calculate proposal to retry.";}
  if(operation!==optimizationView.operation || version!==optimizationView.version)return;v.calculating=false;renderOptimization();if(!$("optimizationModal")?.hidden){const card=$("optimizationModal")?.querySelector?.(".modal-card");if(card&&v.result)card.scrollTop=0;$(v.result?"optimizationResultTitle":"optimizationRun")?.focus?.({preventScroll:true});}
}
function optimizationChoosePoint(index) {
  const v=optimizationView;if(v.calculating || !v.result)return;
  if(index!=="solution" && !v.result.frontier?.[Number(index)])return;
  v.activePoint=String(index);if(index!=="solution")v.frontierOpen=true;renderOptimization();
}
document.addEventListener("change",event=>{
  const v=optimizationView;if(v.calculating || v.loading)return;
  const scope={optimizationAccount:"account_id",optimizationCurrency:"currency",optimizationPeriod:"period"}[event.target.id];
  if(scope){optimizationCapture();optimizationDraft();v.config[scope]=event.target.value;if(scope==="account_id")v.config.currency="";v.data=null;v.selected=[];v.overrides={};v.result=null;loadOptimization();return;}
  const asset=event.target.dataset?.optimizationAsset;
  if(asset){optimizationCapture();v.selected=event.target.checked ? [...new Set([...v.selected,asset])] : v.selected.filter(id=>id!==asset);optimizationInvalidate();renderOptimization();return;}
  if(event.target.id==="optimizationObjective"){optimizationCapture();if(v.config.objective==="max_sharpe"){v.advancedOpen=true;if($("optimizationAdvanced"))$("optimizationAdvanced").open=true;}optimizationInvalidate();renderOptimization();}
});
document.addEventListener("input",event=>{
  const v=optimizationView;if(v.calculating || v.loading)return;
  if(["optimizationMaxWeight","optimizationRiskFree","optimizationTarget","optimizationShrinkage"].includes(event.target.id) || event.target.dataset?.optimizationReturn){optimizationCapture();optimizationInvalidate();optimizationUpdateReadiness();const node=$("optimizationStatus");if(node)node.textContent=optimizationText(v.message);if($("optimizationContent") && v.result===null){const prior=document.querySelector?.("#optimizationContent .optimization-results");prior?.remove?.();}}
});
document.addEventListener("submit",event=>{if(event.target.id==="optimizationForm"){event.preventDefault();if(optimizationView.step==="goal")runOptimization();else optimizationGo("goal");}});
document.addEventListener("click",event=>{
  const v=optimizationView;const step=event.target.closest?.("[data-optimization-step]")?.dataset?.optimizationStep;if(step)optimizationGo(step);if(event.target.closest?.("#optimizationContinue"))optimizationGo("goal");if(event.target.closest?.("#optimizationReload") && !v.calculating && !v.loading)loadOptimization();
  if(event.target.closest?.("#optimizationSelectAll") && !v.calculating){optimizationCapture();v.selected=(v.data?.assets || []).filter(asset=>asset.eligible).slice(0,v.data?.max_assets || 30).map(asset=>asset.id);optimizationInvalidate();renderOptimization();}
  if(event.target.closest?.("#optimizationClear") && !v.calculating){optimizationCapture();v.selected=[];optimizationInvalidate();renderOptimization();}
  const point=event.target.closest?.("[data-optimization-point]");if(point)optimizationChoosePoint(point.dataset.optimizationPoint);
  if(event.target.closest?.("#optimizationOriginal"))optimizationChoosePoint("solution");
});
document.addEventListener("keydown",event=>{const point=event.target.closest?.("circle[data-optimization-point]");if(point && ["Enter"," "].includes(event.key)){event.preventDefault();optimizationChoosePoint(point.dataset.optimizationPoint);}});
