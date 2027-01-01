/* Cash-flow-aware performance; drafts remain local until explicitly saved. */
let benchmarkView = {version:0,operation:0,loading:false,busy:false,data:null,error:"",message:"",filters:{account_id:"",benchmark_id:"sp500"},drafts:{},indexDrafts:{},advancedOpen:false,editorOpen:false,indexOpen:false};
const BENCHMARK_HE = {
 "What is XIRR?":"מהי תשואת XIRR?",
 "What is TWRR?":"מהי תשואת TWRR?",
 "XIRR shows the annualized return on your money. It accounts for how much you deposited or withdrew and when. Over short periods, a small gain or loss can look much larger when annualized.":"XIRR מציגה את התשואה על הכסף שהשקעתם במונחים שנתיים. החישוב מתחשב בסכומי ההפקדות והמשיכות ובמועדיהן. בתקופה קצרה, גם רווח או הפסד קטנים עשויים להיראות גדולים בהרבה בחישוב שנתי.",
 "TWRR shows how your investments performed over the selected period. It links the returns between deposits and withdrawals so that adding money does not count as a gain and withdrawing money does not count as a loss.":"TWRR מציגה את התשואה המצטברת של ההשקעות בתקופה שנבחרה. החישוב משרשר את התשואות בין ההפקדות והמשיכות, כך שהפקדה אינה נחשבת לרווח ומשיכה אינה נחשבת להפסד.",
 "Both returns start on the same date. The previous return ends on the last earlier valuation date.":"שתי התשואות מחושבות מאותו תאריך התחלה. התשואה הקודמת מחושבת עד לתאריך השווי האחרון שקדם לתאריך הסיום.",
 "Previous return through":"תשואה קודמת עד",
 "Estimated previous return through":"אומדן התשואה הקודמת עד",
 "No earlier valuation within this period.":"אין שווי תיק קודם בתוך התקופה שנבחרה.",
 "The data sources differ, so the change is unavailable.":"מקורות הנתונים שונים ולכן לא מוצג שינוי.",
 "percentage point":"נקודת אחוז",
 "percentage points":"נקודות אחוז",
 "Higher annualized return":"התשואה השנתית עלתה",
 "Lower annualized return":"התשואה השנתית ירדה",
 "Annualized return unchanged":"התשואה השנתית ללא שינוי",
 "Higher cumulative return":"התשואה המצטברת עלתה",
 "Lower cumulative return":"התשואה המצטברת ירדה",
 "Cumulative return unchanged":"התשואה המצטברת ללא שינוי",
 "Smaller annualized loss":"ההפסד במונחים שנתיים הצטמצם",
 "Larger annualized loss":"ההפסד במונחים שנתיים גדל",
 "Smaller cumulative loss":"ההפסד המצטבר הצטמצם",
 "Larger cumulative loss":"ההפסד המצטבר גדל",
 "Advanced settings":"הגדרות מתקדמות",
 "Retry":"ניסיון חוזר",
 "Loading market history…":"טוען נתוני שוק היסטוריים…",
 "Could not load market history.":"לא ניתן לטעון נתוני שוק היסטוריים.",
 "Could not load the comparison. Your draft is retained.":"לא ניתן לטעון את ההשוואה. הטיוטה נשמרה בטופס.",
 "Historical exchange rates are missing for the index.":"חסרים שערי חליפין היסטוריים להמרת המדד.",
 "Index and exchange rates use the latest observation on or before each date, up to seven days earlier.":"למדד ולשערי החליפין נבחרת התצפית האחרונה עד לתאריך הנדרש, לכל היותר שבעה ימים קודם לכן.",
 "Exchange rates in ILS":"שערי חליפין בשקלים",
 "Converted level":"ערך מדד לאחר המרה",
 "Index levels are converted automatically using historical exchange rates.":"ערכי המדד מומרים אוטומטית לפי שערי חליפין היסטוריים.",
 "Growth of 100 (estimate)":"צמיחה של 100 (אומדן)",
 "Benchmark XIRR (estimate)":"XIRR של המדד (אומדן)",
 "Benchmark TWRR (estimate)":"TWRR של המדד (אומדן)",
 "Benchmark gain":"רווח במדד",
 "Gross total return including dividends":"תשואה כוללת ברוטו עם דיבידנדים",
 "Estimated benchmark gain":"רווח משוער במדד",
 "Gain vs. benchmark":"פער הרווח מול המדד",
 "Estimated gain vs. benchmark":"פער הרווח המשוער מול המדד",
 "Estimated benchmark ending value":"שווי סופי משוער במדד",
 "Classified cash flows only":"תנועות מזומן מסווגות בלבד",
 "Some market history is missing.":"חלק מנתוני השוק ההיסטוריים חסרים.",
 "Portfolio XIRR (estimate)":"XIRR של התיק (אומדן)",
 "Portfolio TWRR (estimate)":"TWRR של התיק (אומדן)",
 "Estimated investment gain":"רווח השקעה משוער",
 "Classified cash flows only. Enter dated flows before confirming.":"רק תנועות מזומן שסווגו. הזינו תנועות מתוארכות לפני האישור.",
 "No classified external cash flows are recorded for this period.":"לא נמצאו תנועות מזומן חיצוניות מסווגות בתקופה זו.",
 "Check Cash history for invalid entries or unmatched transfers.":"בדקו בהיסטוריית המזומן רשומות שגויות או העברות ללא תנועה תואמת.",
 "Cash flows need historical exchange rates in the comparison currency.":"לחישוב התנועות נדרשים שערי חליפין היסטוריים במטבע ההשוואה.",
 "The ledger preview uses the account currency, or ILS for mixed accounts.":"התצוגה מהיסטוריית המזומן משתמשת במטבע החשבון, או בשקלים בחשבונות במטבעות שונים.",
 "Automatic dates":"תאריכים אוטומטיים",
 "Saved account balances":"יתרות חשבון שמורות",
 "Saved balances converted to ILS":"יתרות שמורות בהמרה לשקלים",
 "For confirmed returns, save both valuations and confirm external flows in Performance inputs.":"לחישוב תשואות לפי נתונים מאושרים, שמרו את שני ערכי השווי ואשרו את התנועות החיצוניות בנתוני ביצועים.",
 "Historical exchange rates are missing for the selected balance. Choose one account or supply a consolidated valuation.":"חסרים שערי חליפין היסטוריים לשווי בתאריך שנבחר. בחרו חשבון אחד או הזינו שווי מאוחד.",
 "Dates without historical exchange rates are excluded from suggestions.":"תאריכים ללא שערי חליפין היסטוריים אינם נכללים בהצעות.",
 "Match the form currency to the suggested balances before copying. Check the currency of any external flows.":"לפני ההעתקה יש להתאים את מטבע הטופס למטבע היתרות המוצעות ולבדוק את מטבע התנועות החיצוניות.",
 "No history is saved for the selected index.":"אין היסטוריה שמורה למדד שנבחר.",
 "No saved performance inputs match this account scope. In Performance inputs, save opening and closing portfolio values and confirm complete external deposits and withdrawals.":"אין נתוני ביצועים שמורים שתואמים לחשבונות שנבחרו. בנתוני ביצועים יש לשמור שווי פתיחה וסגירה של התיק ולאשר שכל ההפקדות והמשיכות החיצוניות נרשמו.",
 "Investment account":"חשבון השקעות", "All investment accounts":"כל חשבונות ההשקעה", "From":"מתאריך", "To":"עד תאריך", "Benchmark":"מדד ייחוס", "Compare":"השוואה", "Reload":"טעינה מחדש",
 "Loading saved performance data…":"טוען נתוני ביצועים שמורים…", "Could not load the comparison. Your inputs are retained. Use Compare to retry.":"לא ניתן לטעון את ההשוואה. הנתונים שהזנת נשמרו בטופס.",
 "Unavailable":"לא זמין", "Portfolio XIRR":"XIRR של התיק", "Annualized, money-weighted return":"תשואה שנתית משוקללת כסף", "Portfolio TWRR":"TWRR של התיק", "Cumulative, time-weighted return":"תשואה מצטברת משוקללת זמן", "Benchmark XIRR, same cash flows":"XIRR של המדד, באותן הפקדות ומשיכות", "Benchmark TWRR":"TWRR של המדד", "Opening value":"שווי התחלתי", "Closing value":"שווי סופי", "Net deposits / withdrawals":"הפקדות פחות משיכות", "Investment gain":"רווח השקעה", "Currency":"מטבע", "Price return; dividends excluded":"תשואת מחיר; ללא דיבידנדים", "Total return; dividends included":"תשואה כוללת; כולל דיבידנדים", "Source":"מקור", "No source supplied":"לא הוזן מקור", "Legacy index":"מדד היסטורי", "Portfolio":"תיק", "Growth of 100":"צמיחה של 100", "Show chart values":"הצגת ערכי הגרף", "Date":"תאריך", "Performance inputs":"נתוני ביצועים", "All values must describe the complete selected portfolio, including cash, in one currency. Saving performance inputs does not change holdings or account cash.":"כל שווי חייב לתאר את מלוא התיק שנבחר, כולל מזומן, במטבע אחד. שמירת נתוני הביצועים אינה משנה החזקות או מזומן בחשבון.",
 "Portfolio value CSV":"CSV של שווי התיק", "External cash-flow CSV":"CSV של הפקדות ומשיכות חיצוניות", "Dates: dd/mm/yyyy. Values: decimal numbers without thousands separators.":"תאריכים: dd/mm/yyyy. סכומים: מספרים עשרוניים ללא הפרדת אלפים.", "Positive amounts are deposits; negative amounts are withdrawals. Trades, dividends and interest retained inside the account are not external flows.":"סכום חיובי הוא הפקדה; סכום שלילי הוא משיכה. עסקאות, דיבידנדים וריבית שנשארו בחשבון אינם תנועות חיצוניות.", "Flows occur at end of day. Portfolio valuations must be after that day's flows. Exact TWRR needs a valuation on every cash-flow date; XIRR needs the opening and closing values and complete flows.":"הפקדות ומשיכות נרשמות בסוף היום. השווי חייב להיות לאחר תנועות אותו יום. TWRR מדויק מחייב שווי בכל יום של תנועה חיצונית; XIRR מחייב שווי פתיחה וסגירה ואת כל התנועות החיצוניות.",
 "I confirm all external deposits and withdrawals between the first and last saved valuation dates are recorded, including none if there were no flows.":"אני מאשר שכל ההפקדות והמשיכות החיצוניות בין תאריך השווי השמור הראשון והאחרון נרשמו, כולל היעדר תנועות אם לא היו כאלה.", "Save portfolio inputs":"שמירת נתוני התיק", "Use saved balance suggestions":"שימוש בהצעות שווי שמורות", "Balance suggestions copied. Review every valuation, add all external flows and confirm completeness before saving.":"הצעות השווי הועתקו. יש לבדוק כל שווי, להוסיף את כל התנועות החיצוניות ולאשר שהרישום מלא לפני השמירה.", "Index history":"היסטוריית המדד", "Index name":"שם המדד", "Return basis":"סוג התשואה", "Price":"מחיר", "Total return":"תשואה כוללת", "Index levels CSV":"CSV של ערכי המדד", "Index history must be in the portfolio currency. Import a historically converted series to compare different currencies; current exchange rates are not applied to past returns.":"היסטוריית המדד חייבת להיות במטבע התיק. להשוואת מטבעות שונים יש לייבא סדרה שהומרה לפי שערים היסטוריים; שערי חליפין נוכחיים אינם מוחלים על תשואות עבר.", "Save index history":"שמירת היסטוריית המדד", "Refresh index data":"עדכון נתוני המדד", "CSV file":"קובץ CSV", "Viewer access: saved inputs can be inspected; only an operator or administrator can save or refresh.":"גישה לצפייה: ניתן לבדוק נתונים שמורים; רק מפעיל או מנהל יכולים לשמור או לעדכן.", "Saved. Comparison updated.":"נשמר. ההשוואה עודכנה.", "Saved, but the comparison could not reload. Your draft is retained.":"נשמר, אך לא ניתן לטעון את ההשוואה מחדש. הטיוטה נשמרה.", "Could not save. Your draft is retained. Check the source, currency and dated values, then retry.":"לא ניתן לשמור. הטיוטה נשמרה. יש לבדוק את המקור, המטבע והערכים המתוארכים ולנסות שוב.", "Saving…":"שומר…", "Refreshing index data…":"מעדכן נתוני מדד…", "Index data refreshed.":"נתוני המדד עודכנו.", "Could not refresh the index. Saved history is retained. Retry or import sourced index levels.":"לא ניתן לעדכן את המדד. ההיסטוריה השמורה נשמרה. ניתן לנסות שוב או לייבא ערכי מדד עם מקור.", "Enter two valid dates with From before To.":"יש להזין שני תאריכים תקינים, כאשר תאריך ההתחלה קודם לתאריך הסיום.", "CSV needs two columns: date and a finite numeric value. Valuation and index dates must be unique.":"CSV מחייב שתי עמודות: תאריך וערך מספרי סופי. כל תאריך שווי או מדד חייב להופיע פעם אחת בלבד.", "Enter a source and a three-letter currency code.":"יש להזין מקור וקוד מטבע בן שלוש אותיות.", "Could not read the CSV file. Paste the values instead.":"לא ניתן לקרוא את קובץ ה־CSV. אפשר להדביק את הערכים במקום זאת.", "The CSV file must be no larger than 1 MB.":"גודל קובץ ה־CSV חייב להיות עד 1 MB.", "CSV loaded into the form. Review before saving.":"ה־CSV נטען לטופס. יש לבדוק אותו לפני השמירה.", "Portfolio returns require dated balances and cash flows. Index comparisons also require saved index history.":"לחישוב תשואות התיק נדרשים ערכי שווי ותנועות מזומן עם תאריכים. להשוואה למדד נדרשת גם היסטוריה שמורה של המדד.", "No matching data":"אין נתונים תואמים", "Complete external flows have not been confirmed.":"טרם אושר שכל התנועות החיצוניות נרשמו.", "Opening or closing valuation is missing.":"חסר שווי לתחילת התקופה או לסופה.", "A valuation is missing on a cash-flow date.":"חסר שווי בתאריך של הפקדה או משיכה.", "The return is undefined for these cash flows or values.":"לא ניתן להגדיר תשואה עבור תנועות או ערכים אלה.", "More than one XIRR solution exists; no single rate is shown.":"קיים יותר מפתרון XIRR אחד; לא מוצגת תשואה יחידה.", "Cash-flow signs change more than once; XIRR may have multiple solutions.":"סימן התנועות החיצוניות משתנה יותר מפעם אחת; ל־XIRR עשויים להיות כמה פתרונות.", "No XIRR solution was found.":"לא נמצא פתרון XIRR.", "Portfolio and index currencies differ.":"מטבע התיק ומטבע המדד שונים.", "Index history is missing for a required date.":"חסרה היסטוריית מדד לתאריך נדרש.", "The selected period falls outside the dates of this index.":"התקופה שנבחרה חורגת מטווח התאריכים של המדד.", "Benchmark withdrawals exceed the simulated available value.":"המשיכות מהמדד עולות על השווי הזמין בהדמיה.", "This result needs more valid observations.":"לתוצאה זו נדרשות תצפיות תקינות נוספות.", "Data saved locally":"נתונים שנשמרו מקומית", "Historical results do not predict future returns.":"תוצאות עבר אינן מנבאות תשואות עתידיות.", "After-fee portfolio return and index return may use different tax and cost assumptions.":"תשואת התיק לאחר עמלות ותשואת המדד עשויות להתבסס על הנחות שונות של מס ועלויות.", "Your unsaved inputs are retained separately for each account and index.":"הנתונים שטרם נשמרו נשמרים בטופס בנפרד לכל חשבון ומדד.", "Copying balance suggestions does not establish complete transaction or cash-flow history.":"העתקת הצעות שווי אינה מעידה על היסטוריית עסקאות או תנועות חיצוניות מלאה.", "Comparison unavailable":"ההשוואה אינה זמינה", "XIRR uses actual dates and a 365-day year; it is annualized even for periods shorter than a year.":"XIRR משתמש בתאריכים בפועל ובשנה של 365 יום; הוא מחושב במונחים שנתיים גם בתקופה קצרה משנה.", "No exact TWRR chart available":"לא זמין גרף TWRR מדויק"
};
function benchmarkText(text) { return state.language === "he" ? BENCHMARK_HE[text] || t(text) : text; }
function benchmarkEsc(text) { return esc(benchmarkText(text)); }
function benchmarkCanWrite() { return typeof canEditPortfolio === "function" ? canEditPortfolio() : canWrite(); }
function benchmarkNumber(value,digits=2) { return value === null || value === undefined || !Number.isFinite(Number(value)) ? benchmarkText("Unavailable") : fmt(Number(value),digits); }
// Match fmt's two-decimal rounding before deciding the sign or comparing readings.
const benchmarkPrecision = new Intl.NumberFormat("en", {maximumFractionDigits:2, useGrouping:false});
function benchmarkRounded(value) {
 return Number.isFinite(value) ? Number(benchmarkPrecision.format(value)) || 0 : null;
}
function benchmarkTone(value) { return value>0 ? "up" : value<0 ? "down" : "flat"; }
function benchmarkRate(value) {
 if(value==null) return benchmarkEsc("Unavailable");
 return `<bdi dir="ltr" data-return="${benchmarkTone(value)}">${esc(benchmarkNumber(value))}%</bdi>`;
}
Object.assign(BENCHMARK_HE, {
 "Reload saved inputs":"טעינת נתונים שמורים מחדש", "Reload replaces unsaved edits in the selected account and index forms.":"טעינה מחדש מחליפה את השינויים שטרם נשמרו בטפסי החשבון והמדד שנבחרו.",
 "Saved inputs reloaded.":"הנתונים השמורים נטענו מחדש.", "The account is no longer available. Select another account.":"החשבון אינו זמין עוד. יש לבחור חשבון אחר.", "Choose an available benchmark.":"יש לבחור מדד זמין.", "Enter valid dates that are not in the future.":"יש להזין תאריכים תקינים שאינם בעתיד.", "No index provider is configured. Import sourced index levels instead.":"לא הוגדר ספק נתונים למדד. אפשר לייבא ערכי מדד עם מקור.", "Automatic refresh is unavailable for this index. Import sourced index levels.":"עדכון אוטומטי אינו זמין למדד זה. יש לייבא ערכי מדד עם מקור.", "Inputs changed during refresh. Reload saved inputs before retrying.":"הנתונים השתנו במהלך העדכון. יש לטעון מחדש את הנתונים השמורים לפני ניסיון נוסף.",
 "Enter valid nonnegative portfolio values and positive index levels.":"יש להזין שווי תיק תקין שאינו שלילי וערכי מדד חיוביים.", "Each valuation and index date must appear only once.":"כל תאריך שווי או מדד חייב להופיע פעם אחת בלבד.", "Cash-flow rows must have a nonzero amount.":"סכום בתנועת הפקדה או משיכה חייב להיות שונה מאפס.", "Enter an index name and choose price or total return.":"יש להזין שם מדד ולבחור תשואת מחיר או תשואה כוללת.", "Enter at least one valid dated observation, up to 10000 rows.":"יש להזין לפחות תצפית מתוארכת תקינה אחת, ועד 10000 שורות.", "Benchmark ending value":"שווי סופי במדד", "Index observations used":"תצפיות המדד ששימשו בחישוב", "Required date":"תאריך נדרש", "Observed date":"תאריך התצפית", "Index level":"ערך המדד", "On non-trading days, the latest earlier index observation may be used, up to 7 days old. Actual dates are shown below.":"בימים ללא מסחר ניתן להשתמש בתצפית המדד הקודמת האחרונה, עד גיל 7 ימים. התאריכים בפועל מוצגים להלן.", "Other index":"מדד אחר"
});
const BENCHMARK_ERRORS = {
 benchmark_unknown_account:"The account is no longer available. Select another account.", benchmark_unknown_index:"Choose an available benchmark.", unknown_benchmark:"Choose an available benchmark.",
 benchmark_invalid_dates:"Enter valid dates that are not in the future.", invalid_date:"Enter valid dates that are not in the future.", future_date:"Enter valid dates that are not in the future.", invalid_period:"Enter two valid dates with From before To.",
 benchmark_provider_not_configured:"No index provider is configured. Import sourced index levels instead.", benchmark_refresh_unsupported:"Automatic refresh is unavailable for this index. Import sourced index levels.",
 benchmark_inputs_changed:"Inputs changed during refresh. Reload saved inputs before retrying.", benchmark_refresh_failed:"Could not refresh the index. Saved history is retained. Retry or import sourced index levels.",
 invalid_number:"Enter valid nonnegative portfolio values and positive index levels.", currency_required:"Enter a source and a three-letter currency code.",source_required:"Enter a source and a three-letter currency code.",
 duplicate_date:"Each valuation and index date must appear only once.",zero_cash_flow:"Cash-flow rows must have a nonzero amount.",index_name_required:"Enter an index name and choose price or total return.",index_basis_required:"Enter an index name and choose price or total return.",
 invalid_rows:"Enter at least one valid dated observation, up to 10000 rows."
};
function benchmarkFailure(error,fallback) { return BENCHMARK_ERRORS[error?.code] || BENCHMARK_ERRORS[error?.message] || fallback; }
function benchmarkReason(status) {
 const reasons = {
  review_history:"For confirmed returns, save both valuations and confirm external flows in Performance inputs.",
  incomplete_cash_flows:"Complete external flows have not been confirmed.", flows_incomplete:"Complete external flows have not been confirmed.", incomplete_flows:"Complete external flows have not been confirmed.",
  missing_boundary_valuation:"Opening or closing valuation is missing.", missing_portfolio:"No saved performance inputs match this account scope. In Performance inputs, save opening and closing portfolio values and confirm complete external deposits and withdrawals.", missing_boundaries:"Opening or closing valuation is missing.", missing_boundary_values:"Opening or closing valuation is missing.", missing_valuation:"Opening or closing valuation is missing.",
  missing_flow_valuation:"A valuation is missing on a cash-flow date.", missing_flow_valuations:"A valuation is missing on a cash-flow date.",
  nonpositive_base:"The return is undefined for these cash flows or values.", negative_pre_flow_value:"The return is undefined for these cash flows or values.", numeric_overflow:"The return is undefined for these cash flows or values.", invalid_cash_flow_signs:"The return is undefined for these cash flows or values.", invalid_cash_flows:"The return is undefined for these cash flows or values.", invalid_values:"The return is undefined for these cash flows or values.", nonpositive_value:"The return is undefined for these cash flows or values.",
  ambiguous_cash_flows:"Cash-flow signs change more than once; XIRR may have multiple solutions.", no_convergence:"No XIRR solution was found.", multiple_roots:"More than one XIRR solution exists; no single rate is shown.", no_root:"No XIRR solution was found.",
  missing_index_fx:"Historical exchange rates are missing for the index.", missing_index:"No history is saved for the selected index.", missing_index_level:"Index history is missing for a required date.", currency_mismatch:"Portfolio and index currencies differ.", missing_index_history:"Index history is missing for a required date.", missing_index_levels:"Index history is missing for a required date.",
  index_outside_lifetime:"The selected period falls outside the dates of this index.", legacy_period:"The selected period falls outside the dates of this index.", legacy_index_period:"The selected period falls outside the dates of this index.",
  benchmark_overdrawn:"Benchmark withdrawals exceed the simulated available value.", insufficient_dates:"This result needs more valid observations.", insufficient_benchmark_value:"Benchmark withdrawals exceed the simulated available value.", insufficient_data:"This result needs more valid observations."
 };
 return !status || status === "ok" ? "" : benchmarkText(reasons[status] || "Comparison unavailable");
}
function benchmarkCsv(rows,key) { return `date,${key}\n` + (rows || []).map(row=>`${formatDate(row.date)},${row[key]}`).join("\n"); }
function benchmarkNamedIndex(name) {
 const value=String(name || "").trim().toLocaleLowerCase();
 return (benchmarkView.data?.catalog || benchmarkView.catalog || []).find(row=>[row.name,benchmarkText(row.name)].some(label=>String(label || "").trim().toLocaleLowerCase()===value));
}
function benchmarkQuery(filters) {
 return new URLSearchParams(Object.entries(filters).filter(([,value])=>value)).toString();
}
function benchmarkDraftKey() { return benchmarkView.filters.account_id || "__all__"; }
function benchmarkCapture() {
 const view=benchmarkView, portfolio=view.drafts[view.renderedAccount], index=view.indexDrafts[view.renderedIndex];
 const fields = [[portfolio,"currency","benchmarkCurrency"],[portfolio,"source","benchmarkSource"],[portfolio,"values","benchmarkValues"],[portfolio,"flows","benchmarkFlows"],[index,"currency","benchmarkIndexCurrency"],[index,"source","benchmarkIndexSource"],[index,"name","benchmarkIndexName"],[index,"basis","benchmarkIndexBasis"],[index,"levels","benchmarkLevels"]];
 fields.forEach(([draft,key,id])=>{
  if(!draft || !$(id)) return;
  // Selecting another catalog entry changes scope, not the outgoing index name.
  const selected=id==="benchmarkIndexName" ? benchmarkNamedIndex($(id).value) : null;
  if(selected && selected.id!==view.renderedIndex) return;
  draft[key]=$(id).value;
 });
 if(portfolio && $("benchmarkComplete")) portfolio.flows_complete=$("benchmarkComplete").checked;
 if($("benchmarkAdvanced")) view.advancedOpen=$("benchmarkAdvanced").open;
 if($("benchmarkObservations")) view.observationsOpen=$("benchmarkObservations").open;
 if($("benchmarkValuesTable")) view.valuesOpen=$("benchmarkValuesTable").open;
 if($("benchmarkInputs")) view.editorOpen=$("benchmarkInputs").open;
 if($("benchmarkIndexInputs")) view.indexOpen=$("benchmarkIndexInputs").open;
}
function resetBenchmarkComparison() {
 benchmarkView={version:benchmarkView.version+1,operation:benchmarkView.operation+1,loading:false,busy:false,data:null,error:"",message:"",filters:{account_id:"",benchmark_id:"sp500"},drafts:{},indexDrafts:{},advancedOpen:false,editorOpen:false,indexOpen:false};
 renderBenchmarkComparison();
}
function benchmarkInitDrafts(data) {
 const v=benchmarkView, d=data.dataset || {}, idx=data.index_dataset || {};
 if(!v.drafts[benchmarkDraftKey()]) v.drafts[benchmarkDraftKey()]={currency:d.currency || data.suggested_currency || "",source:d.source || "",flows_complete:!!d.flows_complete,values:benchmarkCsv(d.valuations,"value"),flows:benchmarkCsv(d.cash_flows,"amount")};
 if(!v.indexDrafts[v.filters.benchmark_id]) v.indexDrafts[v.filters.benchmark_id]={name:idx.name || (v.filters.benchmark_id === "custom" ? "" : (data.catalog || []).find(row=>row.id===v.filters.benchmark_id)?.name) || "",currency:idx.currency || (data.catalog || []).find(row=>row.id===v.filters.benchmark_id)?.currency || "",source:idx.source || "",basis:idx.basis || "price",levels:benchmarkCsv(idx.levels,"level")};
}
function benchmarkMovement(key, current, previous) {
 const earlier=previous?.[key];
 if(!earlier) return current==null ? "" : `<p>${benchmarkEsc("No earlier valuation within this period.")}</p>`;
 const prior=benchmarkRounded(earlier.value);
 const label=earlier.estimated && prior!=null ? "Estimated previous return through" : "Previous return through";
 const reading=`<p class="benchmark-previous">${benchmarkEsc(label)} <bdi dir="ltr">${esc(formatDate(previous.date_to))}</bdi> · <b>${benchmarkRate(prior)}</b></p>`;
 if(current==null || prior==null) return reading;
 if(!earlier.comparable) return reading+`<p>${benchmarkEsc("The data sources differ, so the change is unavailable.")}</p>`;
 const change=benchmarkRounded(current-prior);
 const annual=key==="xirr";
 let meaning;
 if(change===0) meaning=annual ? "Annualized return unchanged" : "Cumulative return unchanged";
 else if(current<0 && prior<0) meaning=annual
    ? (change>0 ? "Smaller annualized loss" : "Larger annualized loss")
    : (change>0 ? "Smaller cumulative loss" : "Larger cumulative loss");
 else meaning=annual
    ? (change>0 ? "Higher annualized return" : "Lower annualized return")
    : (change>0 ? "Higher cumulative return" : "Lower cumulative return");
 const points=benchmarkEsc(Math.abs(change)===1 ? "percentage point" : "percentage points");
 return reading+`<p class="benchmark-change" data-return="${benchmarkTone(change)}">
   <bdi dir="ltr">${change>0 ? "+" : ""}${esc(benchmarkNumber(change))}</bdi> ${points} · ${benchmarkEsc(meaning)}</p>`;
}

function benchmarkMetricCard(key,portfolio,index,estimate,estimatedIndex,previous) {
 const annual=key==="xirr";
 let title=annual ? "Portfolio XIRR" : "Portfolio TWRR";
 const kind=annual ? "Annualized, money-weighted return" : "Cumulative, time-weighted return";
 const explanation=annual
  ? "XIRR shows the annualized return on your money. It accounts for how much you deposited or withdrew and when. Over short periods, a small gain or loss can look much larger when annualized."
  : "TWRR shows how your investments performed over the selected period. It links the returns between deposits and withdrawals so that adding money does not count as a gain and withdrawing money does not count as a loss.";
 if (portfolio?.value == null && estimate) {
  portfolio = estimate;
  if (estimate.value != null) title += " (estimate)";
 }
 const indexTitle = annual ? (estimatedIndex ? "Benchmark XIRR (estimate)" : "Benchmark XIRR, same cash flows")
  : (estimatedIndex ? "Benchmark TWRR (estimate)" : "Benchmark TWRR");
 const warning = benchmarkReason(portfolio?.status) || (index?.status==="ambiguous_cash_flows" || index?.status==="no_convergence" ? benchmarkReason(index.status) : "");
 const value=benchmarkRounded(portfolio?.value);
 const open=benchmarkView.info===key;
 return `<section class="benchmark-kpi">
  <div class="benchmark-heading"><h3>${benchmarkEsc(title)}</h3>
   <button type="button" class="benchmark-info" data-benchmark-info="${key}" id="benchmarkInfo-${key}"
    aria-label="${benchmarkEsc(annual ? "What is XIRR?" : "What is TWRR?")}" aria-expanded="${open}"
    aria-controls="benchmarkHelp-${key}"><span aria-hidden="true">i</span></button>
  </div>
  <p class="benchmark-definition" id="benchmarkHelp-${key}"${open ? "" : " hidden"}>${benchmarkEsc(explanation)} ${benchmarkEsc("Both returns start on the same date. The previous return ends on the last earlier valuation date.")}</p>
  <strong>${benchmarkRate(value)}</strong><p>${benchmarkEsc(kind)}</p>
  ${benchmarkMovement(key,value,previous)}
  <p class="benchmark-peer">${benchmarkEsc(indexTitle)} <b>${benchmarkRate(benchmarkRounded(index?.value))}</b></p>
  ${warning ? `<p class="benchmark-warning">${esc(warning)}</p>` : ""}</section>`;
}
function benchmarkChart(points, estimated=false) {
 const title=estimated ? "Growth of 100 (estimate)" : "Growth of 100";
 const rows=(points || []).filter(row=>Number.isFinite(Date.parse(row.date))).sort((a,b)=>a.date.localeCompare(b.date));
 if(rows.filter(row=>Number.isFinite(row.portfolio_growth)||Number.isFinite(row.benchmark_growth)).length<2) return "";
 const values=rows.flatMap(row=>[row.portfolio_growth,row.benchmark_growth]).filter(Number.isFinite);
 const low=Math.min(100,...values), high=Math.max(100,...values);
 const plot=PortfolioCharts.plot({
  id:"benchmarkGrowthPlot",label:benchmarkText(title),kind:"index",dates:rows.map(row=>row.date),
  low:high===low?low-1:low,high,series:[
   {label:benchmarkText("Portfolio"),color:"#b09bff",values:rows.map(row=>row.portfolio_growth)},
   ...(rows.some(row=>Number.isFinite(row.benchmark_growth)) ? [{label:benchmarkText("Benchmark"),color:"#62bbff",values:rows.map(row=>row.benchmark_growth)}] : []),
  ],
 });
 const table=rows.map(row=>`<tr><td>${esc(formatDate(row.date))}</td><td>${esc(benchmarkNumber(row.portfolio_growth))}</td><td>${esc(benchmarkNumber(row.benchmark_growth))}</td></tr>`).join("");
 return `<figure class="benchmark-plot"><figcaption>${benchmarkEsc(title)}</figcaption>${plot}<details id="benchmarkValuesTable" class="benchmark-history"${benchmarkView.valuesOpen ? " open" : ""}><summary id="benchmarkTableTitle">${benchmarkEsc("Show chart values")}</summary><div class="table-wrap" tabindex="0" role="region" aria-label="${benchmarkEsc("Show chart values")}"><table><thead><tr><th scope="col">${benchmarkEsc("Date")}</th><th scope="col">${benchmarkEsc("Portfolio")}</th><th scope="col">${benchmarkEsc("Benchmark")}</th></tr></thead><tbody>${table}</tbody></table></div></details></figure>`;
}
function benchmarkHistoryLabel(data) {
 const mixed = !data.account_id && new Set(data.accounts.map(row => row.currency)).size > 1;
 return benchmarkText(mixed ? "Saved balances converted to ILS" : "Saved account balances");
}

function benchmarkFacts(data, amount) {
 const {portfolio, estimated_benchmark: simulation} = data.result;
 const benchmark = simulation || data.result.benchmark;
 const simulated = simulation?.status === "ok";
 const ledger = portfolio.recorded_cash_flows;
 const estimated = portfolio.gain == null && portfolio.estimated_gain != null;
 const flowStatus = {
  recorded: "Classified cash flows only",
  no_records: "No classified external cash flows are recorded for this period.",
  unclassified: "Check Cash history for invalid entries or unmatched transfers.",
  missing_fx: "Cash flows need historical exchange rates in the comparison currency.",
  currency_mismatch: "The ledger preview uses the account currency, or ILS for mixed accounts.",
 };
 const fields = [
  ["Opening value", portfolio.opening_value, portfolio.opening_source],
  ["Closing value", portfolio.closing_value, portfolio.closing_source],
  ["Net deposits / withdrawals", portfolio.net_flows],
  estimated ? ["Estimated investment gain", portfolio.estimated_gain] : ["Investment gain", portfolio.gain],
  [simulated ? "Estimated benchmark gain" : "Benchmark gain", benchmark.gain],
  [simulated ? "Estimated gain vs. benchmark" : "Gain vs. benchmark", benchmark.gain_difference],
  [simulated ? "Estimated benchmark ending value" : "Benchmark ending value", benchmark.ending_value],
 ];
 return fields.map(([label, value, source], i) => {
  const flow = label === "Net deposits / withdrawals" && value == null ? ledger : null;
  const note = source === "history" ? benchmarkHistoryLabel(data) : benchmarkText(flowStatus[flow?.status] || "");
  const display = flow?.amount != null ? money(flow.amount, flow.currency, 2) : amount(value);
  const tone = i>=3 && i<=5 && value!=null ? (Math.abs(value)<.005 ? "flat" : value>0 ? "up" : "down") : "";
  return `<span${tone ? ` data-gain="${tone}"` : ""}>${benchmarkEsc(label)}<b><bdi>${esc(display)}</bdi></b>${note ? `<small>${esc(note)}</small>` : ""}</span>`;
 }).join("");
}

function benchmarkResults(data, catalog, filters) {
 const r=data.result, p=r.portfolio, b=r.estimated_benchmark || r.benchmark;
 const idx=b.name ? b : data.index_dataset;
 const currency=r.currency || data.dataset?.currency || (p.recorded_cash_flows?.amount != null ? p.recorded_cash_flows.currency : "");
 const amount=value=>value==null || !currency ? benchmarkText("Unavailable") : money(Math.abs(value)<.005 ? 0 : value,currency,2);
 const missingRate = (!data.dataset && !data.suggested_valuations?.length && data.missing_fx_dates?.length)
   || (p.opening_value == null && data.missing_fx_dates?.includes(r.date_from))
   || (p.closing_value == null && data.missing_fx_dates?.includes(r.date_to));
 const incomplete = ["missing_portfolio","incomplete_cash_flows","missing_boundary_valuation"];
 const metric = value => incomplete.includes(value?.status) ? {value:null} : value;
 const portfolioWarning = missingRate ? benchmarkText("Historical exchange rates are missing for the selected balance. Choose one account or supply a consolidated valuation.")
   : p.opening_value == null || p.closing_value == null ? benchmarkReason("missing_boundary_valuation") : "";
 const indexWarning = incomplete.includes(b.status) ? "" : benchmarkReason(b.status);
 const warning = [portfolioWarning, indexWarning].filter(Boolean).map(esc).join(" ");
 const indexName = idx?.name || benchmarkText(catalog.find(row=>row.id===filters.benchmark_id)?.name || "");
 const yahooTase=idx?.basis==="total_return" && ["ta35","ta125"].includes(filters.benchmark_id)
    && (data.index_dataset?.market_provider==="yahoo_finance" || !data.index_dataset);
 const basis = yahooTase ? "Yahoo Finance · "+benchmarkEsc("Gross total return including dividends")
   : idx ? benchmarkEsc(idx.basis==="total_return" ? "Total return; dividends included" : "Price return; dividends excluded") : "";
 const estimated = !!r.estimated_benchmark && b.status==="ok";
 const chart = r.chart?.length ? r.chart : r.estimated_chart;
 return `<div class="benchmark-results" aria-busy="${String(benchmarkView.loading)}"><div class="benchmark-kpis">
   ${benchmarkMetricCard("xirr",metric(p.xirr),b.xirr,p.estimated_xirr,estimated,p.previous)}
   ${benchmarkMetricCard("twrr",metric(p.twrr),b.twrr,p.estimated_twrr,estimated,p.previous)}
   </div><div class="benchmark-facts">${benchmarkFacts(data, amount)}</div>
   ${warning ? `<p class="benchmark-warning">${warning}</p>` : ""}
   <p class="section-note"><bdi dir="ltr">${esc(formatDate(r.date_from))} – ${esc(formatDate(r.date_to))}</bdi> · ${benchmarkEsc("Currency")}: <bdi>${esc(currency || benchmarkText("Unavailable"))}</bdi>
   · <bdi>${esc(indexName)}</bdi>${basis ? ' · '+basis : ""}
   ${idx?.currency && currency && currency!==idx.currency ? ` · <bdi dir="ltr">${esc(idx.currency)} → ${esc(currency)}</bdi>` : ""}</p>
   ${benchmarkChart(chart, !!r.estimated_chart?.length)}
   ${benchmarkIndexObservations(b.level_dates, idx, currency)}</div>`;
}

function renderBenchmarkComparison() {
 const target=$("benchmarkContent"); if(!target) return;
 const active=document.activeElement;
 const activeId=active?.id;
 const selection=active?.tagName==="TEXTAREA" || active?.tagName==="INPUT" ? [active.selectionStart,active.selectionEnd] : null;
 benchmarkCapture();
 const v=benchmarkView, data=v.data, f=v.filters, disabled=v.busy ? " disabled" : "", read=benchmarkCanWrite() ? "" : " readonly", ds=benchmarkCanWrite() ? "" : " disabled";
 // A market backfill replaces the results while someone may be reading a table.
 const tableScope=data && JSON.stringify([f.account_id,f.benchmark_id,data.result?.date_from,data.result?.date_to]);
 const positions=tableScope && tableScope===v.tableScope
  ? Array.from(target.querySelectorAll?.(".benchmark-history[open] > .table-wrap") || [], box=>({
     id:box.parentElement.id,top:box.scrollTop,left:box.scrollLeft,focused:box===active,
    })) : [];
 const catalog=data?.catalog || v.catalog || [{id:"sp500",name:"S&P 500"}], accounts=data?.accounts || v.accounts || [];
 const accountOptions=`<option value="">${benchmarkEsc("All investment accounts")}</option>`+accounts.filter(row=>row.type==="Investment").map(row=>`<option value="${esc(row.id)}"${f.account_id===row.id ? " selected" : ""}>${esc(accountLabel(row))}</option>`).join("");
 const indexOptions=catalog.map(row=>`<option value="${esc(row.id)}"${f.benchmark_id===row.id ? " selected" : ""}>${benchmarkEsc(row.name)}${(row.valid_to || row.legacy_end) ? ` · ${benchmarkEsc("Legacy index")}` : ""}</option>`).join("");
 const from=formatDate(f.date_from ?? data?.date_from ?? data?.result?.date_from ?? "");
 const to=formatDate(f.date_to ?? data?.date_to ?? data?.result?.date_to ?? "");
 const dateField=(id,label,value)=>`<label class="field"><span>${benchmarkEsc(label)}</span><input id="${id}" class="date-field" dir="ltr" inputmode="numeric" placeholder="dd/mm/yyyy" aria-describedby="benchmarkStatus" value="${esc(value)}"${disabled}/></label>`;
 const controls=`<div class="benchmark-controls">
  <label class="field"><span>${benchmarkEsc("Investment account")}</span><select id="benchmarkAccount"${disabled}>${accountOptions}</select></label>
  ${dateField("benchmarkFrom","From",from)}${dateField("benchmarkTo","To",to)}
  <label class="field"><span>${benchmarkEsc("Benchmark")}</span><select id="benchmarkIndex"${disabled}>${indexOptions}</select></label>
  <div class="benchmark-control-actions"><button type="button" class="secondary" id="benchmarkAutoDates"${disabled}>${benchmarkEsc("Automatic dates")}</button></div></div>`;
 const status=v.backfilling ? "Loading market history…" : v.loading ? "Loading saved performance data…" : v.error || (data?.market_data_missing ? "Some market history is missing." : "");
 let html=!v.loading && (v.error || data?.market_data_missing) ? `<button type="button" id="benchmarkRetry" class="secondary"${disabled}>${benchmarkEsc("Retry")}</button>` : "";
 const current = v.appliedQuery==null || v.appliedQuery===benchmarkQuery(f);
 if(data?.result && current) html+=benchmarkResults(data,catalog,f);
 if(data) {
  const p=v.drafts[benchmarkDraftKey()],i=v.indexDrafts[f.benchmark_id];
  const field=(id,label,value,wide=false)=>`<label class="field${wide ? " benchmark-wide" : ""}"><span>${benchmarkEsc(label)}</span><input id="${id}" value="${esc(value)}"${read}${disabled}/></label>`;
  const csv=(id,label,value)=>`<label class="field"><span>${benchmarkEsc(label)}</span><textarea id="${id}" dir="ltr" spellcheck="false"${read}${disabled}>${esc(value)}</textarea>${benchmarkCanWrite() ? `<span>${benchmarkEsc("CSV file")}<input class="benchmark-file" type="file" accept=".csv,text/csv,text/plain" data-benchmark-file="${id}"${disabled}/></span>` : ""}</label>`;
  const historyWarning = data.missing_fx_dates?.length ?
   `<p class="benchmark-warning">${benchmarkEsc("Dates without historical exchange rates are excluded from suggestions.")}</p>` : "";
  const suggestions = benchmarkCanWrite() && data.suggested_valuations?.length ?
   `<div class="benchmark-actions benchmark-wide">
    <button type="button" id="benchmarkUseSuggestions" class="secondary"${disabled}>${benchmarkEsc("Use saved balance suggestions")}</button>
    <span id="benchmarkCopyStatus" role="status" aria-live="polite"></span>
   </div>` : "";
  html+=`<details id="benchmarkAdvanced" class="benchmark-inputs"${v.advancedOpen ? " open" : ""}><summary id="benchmarkAdvancedTitle">${benchmarkEsc("Advanced settings")}</summary>
   <div class="benchmark-actions"><button type="button" class="secondary" id="benchmarkReload" aria-describedby="benchmarkReloadNote"${disabled}>${benchmarkEsc("Reload saved inputs")}</button>
   <span id="benchmarkReloadNote" class="section-note">${benchmarkEsc("Reload replaces unsaved edits in the selected account and index forms.")}</span></div>`;
  html+=`<details id="benchmarkInputs" class="benchmark-inputs"${v.editorOpen ? " open" : ""}><summary id="benchmarkInputsTitle">${benchmarkEsc("Performance inputs")}</summary><p class="section-note">${benchmarkEsc("All values must describe the complete selected portfolio, including cash, in one currency. Saving performance inputs does not change holdings or account cash.")}</p>${historyWarning}<form id="benchmarkPortfolioForm"><div class="benchmark-editor">${field("benchmarkCurrency","Currency",p.currency)}${field("benchmarkSource","Source",p.source)}${suggestions}${csv("benchmarkValues","Portfolio value CSV",p.values)}${csv("benchmarkFlows","External cash-flow CSV",p.flows)}<p class="section-note benchmark-wide">${benchmarkEsc("Dates: dd/mm/yyyy. Values: decimal numbers without thousands separators.")}<br>${benchmarkEsc("Positive amounts are deposits; negative amounts are withdrawals. Trades, dividends and interest retained inside the account are not external flows.")}</p><label class="checkbox-field benchmark-wide"><input type="checkbox" id="benchmarkComplete"${p.flows_complete ? " checked" : ""}${ds}${disabled}/><span>${benchmarkEsc("I confirm all external deposits and withdrawals between the first and last saved valuation dates are recorded, including none if there were no flows.")}</span></label></div>${benchmarkCanWrite() ? `<div class="benchmark-actions"><button id="benchmarkSavePortfolio" type="submit"${disabled}>${benchmarkEsc("Save portfolio inputs")}</button></div>` : ""}</form><p class="section-note">${benchmarkEsc("Flows occur at end of day. Portfolio valuations must be after that day's flows. Exact TWRR needs a valuation on every cash-flow date; XIRR needs the opening and closing values and complete flows.")}</p><p class="section-note">${benchmarkEsc("Copying balance suggestions does not establish complete transaction or cash-flow history.")}</p></details>`;
  html+=`<details id="benchmarkIndexInputs" class="benchmark-inputs"${v.indexOpen ? " open" : ""}><summary id="benchmarkIndexTitle">${benchmarkEsc("Index history")}</summary><p class="section-note">${benchmarkEsc("Index levels are converted automatically using historical exchange rates.")}</p><form id="benchmarkIndexForm"><div class="benchmark-editor benchmark-index-editor"><label class="field benchmark-index-name"><span>${benchmarkEsc("Index name")}</span><input id="benchmarkIndexName" list="benchmarkIndexNames" value="${esc(i.name)}" autocomplete="off"${read}${disabled}/><datalist id="benchmarkIndexNames">${catalog.map(row=>`<option value="${benchmarkEsc(row.name)}"></option>`).join("")}</datalist></label>${field("benchmarkIndexCurrency","Currency",i.currency)}${field("benchmarkIndexSource","Source",i.source)}<label class="field"><span>${benchmarkEsc("Return basis")}</span><select id="benchmarkIndexBasis"${ds}${disabled}><option value="price"${i.basis==="price" ? " selected" : ""}>${benchmarkEsc("Price")}</option><option value="total_return"${i.basis==="total_return" ? " selected" : ""}>${benchmarkEsc("Total return")}</option></select></label>${csv("benchmarkLevels","Index levels CSV",i.levels)}</div>${benchmarkCanWrite() ? `<div class="benchmark-actions"><button id="benchmarkSaveIndex" type="submit"${disabled}>${benchmarkEsc("Save index history")}</button>${catalog.find(row=>row.id===f.benchmark_id)?.can_refresh || ["sp500","nasdaq","dow"].includes(f.benchmark_id) ? `<button type="button" id="benchmarkRefresh" class="secondary"${disabled}>${benchmarkEsc("Refresh index data")}</button>` : ""}</div>` : ""}</form></details>`;
  html+=`<p class="section-note">${benchmarkEsc("XIRR uses actual dates and a 365-day year; it is annualized even for periods shorter than a year.")} ${benchmarkEsc("After-fee portfolio return and index return may use different tax and cost assumptions.")}</p>`;
  if(!benchmarkCanWrite()) html+=`<p class="section-note">${benchmarkEsc("Viewer access: saved inputs can be inspected; only an operator or administrator can save or refresh.")}</p>`;
  html+="</details>";
 }
 html+=`<p id="benchmarkSaveStatus" class="status-line benchmark-save-status" role="status" aria-live="polite">${benchmarkEsc(v.busy ? v.message || "Saving…" : v.message)}</p>`;
 // Keep the toolbar and live region mounted across date commits and market
 // updates. In particular, a change on blur must not swallow the next click.
 const controlsKey=JSON.stringify([accountOptions,indexOptions,disabled,state.language]);
 if($("benchmarkBody") && controlsKey===v.controlsKey) {
  if(activeId!=="benchmarkFrom") $("benchmarkFrom").value=from;
  if(activeId!=="benchmarkTo") $("benchmarkTo").value=to;
  $("benchmarkStatus").textContent=benchmarkText(status);
  $("benchmarkBody").innerHTML=html;
 } else {
  target.innerHTML=controls+`<p id="benchmarkStatus" class="status-line" role="status" aria-live="polite">${benchmarkEsc(status)}</p><div id="benchmarkBody">${html}</div>`;
 }
 v.controlsKey=controlsKey;v.renderedAccount=benchmarkDraftKey();v.renderedIndex=f.benchmark_id;
 v.tableScope=tableScope;
 for(const pos of positions) {
  const box=$(pos.id)?.querySelector(".table-wrap");
  if(!box) continue;
  box.scrollTop=pos.top;
  box.scrollLeft=pos.left;
  if(pos.focused) box.focus({preventScroll:true});
 }
 const next=activeId && $(activeId);
 if(next && next!==active) {
  next.focus?.({preventScroll:true});
  if(selection && selection[0]!=null) next.setSelectionRange?.(...selection);
 }
}
async function loadBenchmarkComparison() {
 benchmarkCapture();
 const v=benchmarkView, version=++v.version;
 const params=benchmarkQuery(v.filters);
 const path=`/api/portfolio/benchmark?${params}`;
 v.loading=true;v.error="";v.backfilling=false;
 if(!v.data) renderBenchmarkComparison();
 else {
  $("benchmarkStatus").textContent=benchmarkText("Loading saved performance data…");
  const panel=$("benchmarkContent").querySelector?.(".benchmark-results");
  if(panel) {
   panel.hidden=v.appliedQuery!==params;
   panel.setAttribute("aria-busy","true");
  }
 }
 function receive(data, backfilling) {
  v.appliedQuery=params;v.data=data;v.catalog=data.catalog;v.accounts=(data.accounts || []).filter(row=>row.type==="Investment");data.accounts=v.accounts;
  benchmarkInitDrafts(data);
  v.loading=backfilling;v.backfilling=backfilling;
  renderBenchmarkComparison();
 }
 try {
  const data=await api(path);
  if(version!==benchmarkView.version) return false;
  receive(data,!!data.market_data_missing);
  if(data.market_data_missing) {
   // Keep usable local results visible while the server fills only market caches.
   try {
    const updated=await api(path+"&backfill=true");
    if(version!==benchmarkView.version) return false;
    receive(updated,false);
   } catch {
    if(version!==benchmarkView.version) return false;
    v.loading=false;v.backfilling=false;v.error="Could not load market history.";
    renderBenchmarkComparison();
   }
  }
  return true;
 } catch(error) {
  if(version!==benchmarkView.version) return false;
  if(v.filters.account_id && (error?.code || error?.message)==="benchmark_unknown_account"){delete v.drafts[v.filters.account_id];v.filters.account_id="";v.data=null;v.accounts=[];v.renderedAccount=undefined;v.loading=false;renderBenchmarkComparison();return loadBenchmarkComparison();}
  v.loading=false;v.error=benchmarkFailure(error,"Could not load the comparison. Your draft is retained.");renderBenchmarkComparison();return false;
 }
}
function benchmarkReadCsv(text,key) {
 const lines=String(text).replace(/^\uFEFF/,"").split(/\r?\n/).map(line=>line.trim()).filter(Boolean),rows=[],seen=new Set();
 if(lines.length && /^"?date"?\s*[,;\t]/i.test(lines[0])) lines.shift();
 for(const line of lines) {
  const cells=line.split(/[,;\t]/).map(cell=>cell.trim().replace(/^"|"$/g,""));
  if(cells.length!==2 || !cells[1]) throw new Error("benchmark_csv");
  const date=parseDateInput(cells[0]),value=Number(cells[1]);
  if(!date || !Number.isFinite(value) || (key!=="amount" && seen.has(date))) throw new Error("benchmark_csv");
  rows.push({date,[key]:value});seen.add(date);
 }
 return rows.sort((a,b)=>a.date.localeCompare(b.date));
}
function benchmarkReadFilters(requireDates = false) {
 const fromInput = $("benchmarkFrom").value.trim(), toInput = $("benchmarkTo").value.trim();
 const from = parseDateInput(fromInput), to = parseDateInput(toInput);
 const today=typeof todayString==="function" ? todayString() : "9999-12-31";
 const invalidFrom=!!fromInput && (!from || from>today);
 const invalidTo=!!toInput && (!to || to>today);
 const order=from && to && from>=to;
 $("benchmarkFrom").setAttribute?.("aria-invalid",String(!!(invalidFrom || order)));
 $("benchmarkTo").setAttribute?.("aria-invalid",String(!!(invalidTo || order)));
 if (invalidFrom || invalidTo || order || (requireDates && (!from || !to))) {
  benchmarkView.error = invalidFrom || invalidTo ? "Enter valid dates that are not in the future." : "Enter two valid dates with From before To.";
  $("benchmarkStatus").textContent = benchmarkText(benchmarkView.error);
  return null;
 }
 return {date_from:from, date_to:to};
}
async function benchmarkSave(kind) {
 if(!benchmarkCanWrite() || benchmarkView.busy) return;
 benchmarkCapture();
 const v=benchmarkView, isIndex=kind==="index", draft=isIndex ? v.indexDrafts[v.filters.benchmark_id] : v.drafts[benchmarkDraftKey()];
 let payload;
 try {
  if(!draft.source.trim() || !/^[A-Za-z]{3}$/.test(draft.currency.trim())) throw new Error("benchmark_metadata");
  payload=isIndex ? {benchmark_id:v.filters.benchmark_id,name:draft.name,currency:draft.currency.toUpperCase(),basis:draft.basis,source:draft.source,levels:benchmarkReadCsv(draft.levels,"level")} : {account_id:v.filters.account_id,currency:draft.currency.toUpperCase(),source:draft.source,flows_complete:draft.flows_complete,valuations:benchmarkReadCsv(draft.values,"value"),cash_flows:benchmarkReadCsv(draft.flows,"amount")};
 } catch(error) {v.message=error.message==="benchmark_metadata" ? "Enter a source and a three-letter currency code." : "CSV needs two columns: date and a finite numeric value. Valuation and index dates must be unique.";renderBenchmarkComparison();return;}
 const operation=++v.operation;v.busy=true;v.message="Saving…";renderBenchmarkComparison();
 try {
  await api(`/api/local/benchmark-${isIndex ? "index" : "portfolio"}`,{method:"PUT",body:JSON.stringify(payload)});
  if(operation!==benchmarkView.operation) return;
  const loaded=await loadBenchmarkComparison();
  if(operation!==benchmarkView.operation) return;
  v.message=loaded ? "Saved. Comparison updated." : "Saved, but the comparison could not reload. Your draft is retained.";
 } catch(error) {if(operation===benchmarkView.operation) v.message=benchmarkFailure(error,"Could not save. Your draft is retained. Check the source, currency and dated values, then retry.");}
 if(operation!==benchmarkView.operation) return;
 v.busy=false;renderBenchmarkComparison();
}
async function benchmarkRefresh() {
 if(!benchmarkCanWrite() || benchmarkView.busy) return;
 const dates = benchmarkReadFilters(true);
 if(!dates) return;
 benchmarkCapture();const v=benchmarkView,operation=++v.operation;v.busy=true;v.message="Refreshing index data…";renderBenchmarkComparison();
 try {
  await api("/api/portfolio/benchmark/refresh",{method:"POST",body:JSON.stringify({benchmark_id:v.filters.benchmark_id,...dates})});
  if(operation!==benchmarkView.operation) return;
  // An explicit refresh replaces only saved index evidence; preserve the user's unsaved form.
  const loaded=await loadBenchmarkComparison();if(operation!==benchmarkView.operation) return;
  v.message=loaded ? "Index data refreshed." : "Saved, but the comparison could not reload. Your draft is retained.";
 } catch(error) {if(operation===benchmarkView.operation) v.message=benchmarkFailure(error,"Could not refresh the index. Saved history is retained. Retry or import sourced index levels.");}
 if(operation!==benchmarkView.operation) return;v.busy=false;renderBenchmarkComparison();
}
function benchmarkIndexObservations(rows, idx, currency) {
 if(!rows?.length) return "";
 const converted=rows.some(row=>row.fx);
 const columns=["Required date","Observed date","Index level"];
 if(converted) columns.push("Exchange rates in ILS","Converted level");
 const values=rows.map(row=>{
  const fx=(row.fx || []).map(q=>`<bdi dir="ltr">${esc(q.currency)} · ${esc(benchmarkNumber(q.rate,6))} · ${esc(formatDate(q.date))}</bdi>`).join("<br>");
  return `<tr><td>${esc(formatDate(row.date))}</td><td>${esc(formatDate(row.level_date) || benchmarkText("Unavailable"))}</td>
   <td>${esc(benchmarkNumber(row.level,4))}</td>${converted ? `<td>${fx || benchmarkEsc("Unavailable")}</td><td>${esc(benchmarkNumber(row.converted_level,4))} ${esc(currency)}</td>` : ""}</tr>`;
 }).join("");
 return `<details id="benchmarkObservations" class="benchmark-history"${benchmarkView.observationsOpen ? " open" : ""}><summary id="benchmarkObservationsTitle">${benchmarkEsc("Index observations used")}</summary>
  <p class="section-note">${benchmarkEsc("Source")}: <bdi>${esc(idx?.source || benchmarkText("No source supplied"))}</bdi> · <bdi>${esc(idx?.currency)}</bdi></p>
  <p class="section-note">${benchmarkEsc("Index and exchange rates use the latest observation on or before each date, up to seven days earlier.")}</p>
  <div class="table-wrap" tabindex="0" role="region" aria-label="${benchmarkEsc("Index observations used")}"><table><thead><tr>${columns.map(label=>`<th scope="col">${benchmarkEsc(label)}</th>`).join("")}</tr></thead><tbody>${values}</tbody></table></div></details>`;
}
async function benchmarkReloadSaved() {
 if(benchmarkView.busy) return;
 benchmarkCapture();const v=benchmarkView,operation=++v.operation;v.busy=true;v.message="";renderBenchmarkComparison();
 const loaded=await loadBenchmarkComparison();if(operation!==benchmarkView.operation) return;
 if(loaded){delete v.drafts[benchmarkDraftKey()];delete v.indexDrafts[v.filters.benchmark_id];benchmarkInitDrafts(v.data);v.renderedAccount=undefined;v.renderedIndex=undefined;v.message="Saved inputs reloaded.";}
 v.busy=false;renderBenchmarkComparison();
}
async function benchmarkReadFile(input) {
 const file=input.files?.[0],id=input.dataset.benchmarkFile;if(!file || !benchmarkCanWrite() || benchmarkView.busy) return;
 benchmarkCapture();const version=benchmarkView.version, operation=++benchmarkView.operation;
 if(file.size>1000000){benchmarkView.message="The CSV file must be no larger than 1 MB.";renderBenchmarkComparison();return;}
 try {
  const text=await file.text();if(version!==benchmarkView.version || operation!==benchmarkView.operation) return;
  if($(id)) $(id).value=text;benchmarkCapture();benchmarkView.message="CSV loaded into the form. Review before saving.";
 } catch {if(operation===benchmarkView.operation) benchmarkView.message="Could not read the CSV file. Paste the values instead.";}
 if(version===benchmarkView.version && operation===benchmarkView.operation) renderBenchmarkComparison();
}
function benchmarkCommitDate(input) {
 const v=benchmarkView;
 if(v.busy) return;
 const key=input.id==="benchmarkFrom" ? "date_from" : "date_to";
 const value=parseDateInput(input.value) || input.value.trim();
 if(value) v.filters[key]=value; else delete v.filters[key];
 if(!benchmarkReadFilters()) {
  ++v.version;v.loading=false;v.backfilling=false;
  const panel=$("benchmarkContent").querySelector?.(".benchmark-results");
  if(panel) panel.hidden=true;
  return;
 }
 const query=JSON.stringify(v.filters);
 if(v.dateRequest===query && !v.error) return;
 v.dateRequest=query;
 loadBenchmarkComparison();
}
function benchmarkShowInfo(key) {
 benchmarkView.info=key;
 for(const metric of ["xirr","twrr"]) {
  const button=$("benchmarkInfo-"+metric);
  if(!button) continue;
  button.setAttribute("aria-expanded",String(metric===key));
  $("benchmarkHelp-"+metric).hidden=metric!==key;
 }
}
document.addEventListener("keydown",event=>{
 if(event.key==="Escape" && benchmarkView.info && event.target.closest?.("#benchmarkModal")) {
  const trigger=$("benchmarkInfo-"+benchmarkView.info);
  if(trigger) {
   event.preventDefault();
   event.stopImmediatePropagation();
   benchmarkShowInfo(null);
   trigger.focus({preventScroll:true});
   return;
  }
 }
 if(event.key==="Enter" && ["benchmarkFrom","benchmarkTo"].includes(event.target.id)) {
  event.preventDefault();benchmarkCommitDate(event.target);
 }
});
document.addEventListener("change",event=>{
 if(["benchmarkFrom","benchmarkTo"].includes(event.target.id)) {
  benchmarkCommitDate(event.target);return;
 }
 if(["benchmarkAccount","benchmarkIndex"].includes(event.target.id)) {
  if(benchmarkView.busy) return;benchmarkCapture();const v=benchmarkView;
  if(event.target.id==="benchmarkAccount") v.filters.account_id=event.target.value;else v.filters.benchmark_id=event.target.value;
  v.data=null;v.message="";loadBenchmarkComparison();
 }
 if(event.target.id==="benchmarkIndexName" && benchmarkCanWrite() && !benchmarkView.busy) {
  const selected=benchmarkNamedIndex(event.target.value);
  if(selected && selected.id!==benchmarkView.filters.benchmark_id) {
   benchmarkCapture();benchmarkView.catalog=benchmarkView.data?.catalog || benchmarkView.catalog;benchmarkView.filters.benchmark_id=selected.id;
   benchmarkView.data=null;benchmarkView.message="";loadBenchmarkComparison();
  }
 }
 if(event.target.matches?.("[data-benchmark-file]")) benchmarkReadFile(event.target);
});
document.addEventListener("input", event => {
 const input = event.target;
 if (input.id === "benchmarkFrom" || input.id === "benchmarkTo") {
  const field = input.id === "benchmarkFrom" ? "date_from" : "date_to";
  // Only send dates entered by the user. Automatic dates belong to the returned scope.
  benchmarkView.filters[field] = parseDateInput(input.value) || input.value.trim();
  benchmarkView.dateRequest=null;
 }
 if (input.closest?.("#benchmarkContent")) benchmarkCapture();
});
document.addEventListener("submit",event=>{
 if(event.target.id==="benchmarkPortfolioForm"){event.preventDefault();benchmarkSave("portfolio");}
 if(event.target.id==="benchmarkIndexForm"){event.preventDefault();benchmarkSave("index");}
});
document.addEventListener("click",event=>{
 const info=event.target.closest("[data-benchmark-info]");
 if(info) {
  const key=info.dataset.benchmarkInfo;
  benchmarkShowInfo(benchmarkView.info===key ? null : key);
  return;
 }
 if (event.target.closest("#benchmarkAutoDates") && !benchmarkView.busy) {
  benchmarkView.dateRequest=null;
  $("benchmarkFrom").removeAttribute?.("aria-invalid");
  $("benchmarkTo").removeAttribute?.("aria-invalid");
  delete benchmarkView.filters.date_from;
  delete benchmarkView.filters.date_to;
  loadBenchmarkComparison();
 }
 if (event.target.closest("#benchmarkRetry") && !benchmarkView.busy && benchmarkReadFilters()) {
  if (!benchmarkView.filters.date_from) delete benchmarkView.filters.date_from;
  if (!benchmarkView.filters.date_to) delete benchmarkView.filters.date_to;
  loadBenchmarkComparison();
 }
 if(event.target.closest("#benchmarkRefresh")) benchmarkRefresh();
 if(event.target.closest("#benchmarkReload")) benchmarkReloadSaved();
 if(event.target.closest("#benchmarkUseSuggestions") && benchmarkCanWrite() && !benchmarkView.busy){
  const data = benchmarkView.data;
  if (!data?.suggested_valuations?.length) return;
  const status = $("benchmarkCopyStatus");
  benchmarkView.message = "";
  $("benchmarkSaveStatus").textContent = "";
  const currency = $("benchmarkCurrency").value.trim().toUpperCase();
  const hasFlows = $("benchmarkFlows").value.trim().replace(/^date,amount$/i, "") !== "";
  if ((currency || hasFlows) && currency !== data.suggested_currency) {
   status.textContent = benchmarkText("Match the form currency to the suggested balances before copying. Check the currency of any external flows.");
  } else {
   // Update the controls first so subsequent renders capture the copied draft.
   $("benchmarkValues").value = benchmarkCsv(data.suggested_valuations, "value");
   $("benchmarkCurrency").value = data.suggested_currency;
   $("benchmarkSource").value = benchmarkHistoryLabel(data);
   $("benchmarkComplete").checked = false;
   benchmarkCapture();
   status.textContent = benchmarkText("Balance suggestions copied. Review every valuation, add all external flows and confirm completeness before saving.");
  }
  $("benchmarkUseSuggestions").scrollIntoView?.({block:"center"});
 }
});
