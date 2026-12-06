const HISTORY_START_DATE = "2026-04-14";
const DATE_PLACEHOLDER = "dd/mm/yyyy";
const SECURITY_CHART_MIN_VISIBLE_POINTS = 5;

const state = {
  items: [],
  allPortfolioItems: [],
  portfolioFilterCriteria: null,
  accountTrend: { accounts: [] },
  dashboard: null,
  bannerItems: [],
  configuredBannerItems: [],
  historySnapshots: [],
  tradeHistory: null,
  tradeHistoryLoading: false,
  tradeHistoryPage: 1,
  positionsAccounts: [],
  positionsPeople: [],
  fxRates: {},
  coreFxRates: {},
  bannerFxRates: {},
  baseCurrency: "ILS",
  localAccounts: [],
  manualSecurities: [],
  industryClassifications: [],
  industryCatalog: [],
  industryClassificationTarget: null,
  securityExposureTarget: null,
  localTransactions: [],
  localEvents: [],
  eventDividendSettings: null,
  focusedEventId: "",
  localPrices: [],
  equityCompQuotes: {},
  priceFocus: null,
  priceEntry: { initialized: false, scope: "", saving: false },
  securityDetail: null,
  positionTransactionsDetail: null,
  positionTransactionSaving: false,
  editingPositionTransactionId: "",
  securityChartPeriod: "1y",
  securityChartMode: "line",
  securityChartLevelPeriods: ["1y"],
  securityChartMaWindows: ["30"],
  securityChartStartDate: HISTORY_START_DATE,
  securityHistory: [],
  securityHistoryMeta: {},
  securityDetailLoad: null,
  securityChartZoom: null,
  localFunds: [],
  activeReportFilters: null,
  activeReport: null,
  fundAmountHistory: [],
  fundHistoryFundId: "",
  editingFundHistoryId: "",
  longTermView: "total",
  longTermIncludePension: true,
  brokers: [],
  familyMembers: [],
  localAccountPersons: [],
  editAccountPersons: [],
  importSkippedAccounts: [],
  editingAccountId: "",
  editingBrokerId: "",
  brokerSaving: false,
  brokerEditorVersion: 0,
  brokerEditorMessage: "",
  editingFamilyMemberId: "",
  familyMemberSaving: false,
  deletingFamilyMemberIds: [],
  familyMembersLoaded: false,
  familyStatusMessage: "",
  familyMemberError: "",
  familyMemberErrorField: "",
  editingFundId: "",
  editingManualSecurityId: "",
  editingTransactionId: "",
  securitiesWorkflow: "general",
  employeeOptionGrants: [],
  employeeOptionWizardMode: "browse",
  employeeOptionWizardStep: 1,
  employeeOptionWizardMaxStep: 1,
  editingEmployeeOptionSecurityId: "",
  editingEmployeeOptionTransactionId: "",
  returnToEmployeeOptionsAfterAccount: false,
  activeEmployeeListingSecurityId: "",
  activeEmployeeExerciseSecurityId: "",
  pensionScenarios: [],
  pensionSimulationResults: [],
  pensionSimulationGrid: null,
  pensionSimulationKey: "",
  pensionSimulationAutoRunningKey: "",
  pensionSimulationErrorKey: "",
  pensionSimulationError: "",
  financeReport: null,
  companyOutlook: null,
  companyOutlookHistory: [],
  companyOutlookHistoryData: null,
  companyOutlookHistorySymbol: "",
  companyOutlookHistoryVersion: 0,
  companyOutlookEvaluationUi: {},
  researchSection: "finance",
  macroScenarioSettings: null,
  alertData: null,
  alertRuleFilter: "",
  alertRefreshTimer: null,
  alertDismissPending: [],
  alertClientDismissals: [],
  alertDismissStatus: null,
  alertOptions: { metrics: [], operators: [], signals: [], match_modes: [] },
  alertConditions: [],
  editingAlertId: "",
  vestingAlertDays: 30,
  vestingNoticeSaved: false,
  clearedAlarmCount: 0,
  alarmsLoadFailed: false,
  alarmsEventsLoaded: false,
  alarmSignalsLoadFailed: false,
  dismissedAlarmIds: [],
  activePensionScenarioIndex: null,
  localOptions: {
    account_types: ["Investment", "Long-Term Savings", "Bank", "ESOP"],
    fund_kinds: ["Pension", "Provident Fund", "Savings Fund"],
    asset_classes: ["EQUITY", "ETF", "MUTUALFUND", "BOND", "OPTION", "FUTURE", "RSU", "EMPLOYEE_STOCK_OPTION", "PRIVATE_STOCK", "STOCK_OPTION"],
    instrument_types: ["STOCK", "ETF", "MUTUALFUND", "BOND", "OPTION", "FUTURE", "EMPLOYEE_STOCK_OPTION", "PRIVATE_STOCK", "STOCK_OPTION"],
    option_types: ["CALL", "PUT"],
    issuer_listing_statuses: ["PRIVATE", "PUBLIC"],
  },
  optionsReady: false,
  portfolioReady: false,
  portfolioAlarmLoadFailed: false,
  tableMaPeriod: "30",
  backupSettings: null,
  apiAccess: null,
  mcpAccess: null,
  pendingFullRestoreFile: null,
  pendingFullRestoreInspection: null,
  riskSnapshot: null,
  auth: { user: null, csrfToken: "", forcedPasswordChange: false },
  users: [],
  authenticatedAppStarted: false,
  aiEnrichment: { job: null, outcomes: [], pending: false, resume: false, ratingsOnly: false, message: "", timer: null, polls: 0 },
  language: "he",
};

const $ = (id) => document.getElementById(id);

const DASHBOARD_WIDGETS = [
  { id: "portfolio_value", title: "Portfolio value", view: "basic", size: "wide", area: "investments" },
  { id: "stock_heatmap", title: "Portfolio stocks heatmap", view: "basic", size: "wide", area: "investments" },
  { id: "long_term_savings", title: "Long-term savings", view: "basic", size: "wide", area: "long_term" },
  { id: "account_trend", title: "Account value trend", view: "basic", size: "wide", area: "investments" },
  { id: "long_term", title: "Long-term funds", view: "basic", size: "wide", area: "long_term" },
  { id: "market_cost", title: "Market vs cost basis", view: "basic", size: "wide", area: "investments" },
  { id: "asset_mix", title: "Asset mix", view: "basic", size: "compact", area: "investments" },
  { id: "cash_currency", title: "Cash by currency", view: "basic", size: "compact", area: "investments" },
  { id: "industry_split", title: "Industry split", view: "basic", size: "wide", area: "investments" },
  { id: "top_holdings", title: "Top holdings", view: "basic", size: "medium", area: "investments" },
  { id: "bond_currency", title: "Bonds by currency", view: "basic", size: "compact", area: "investments" },
  { id: "coverage", title: "Provider data coverage", view: "expanded", size: "medium", area: "investments" },
  { id: "currency", title: "Currency allocation", view: "expanded", size: "compact", area: "investments" },
  { id: "equity_comp", title: "Equity compensation", view: "expanded", size: "wide", area: "employee" },
  { id: "profit", title: "Unrealized P/L by holding", view: "expanded", size: "wide", area: "investments" },
  { id: "snapshot", title: "Portfolio snapshot", view: "expanded", size: "wide", area: "investments" },
];

// Existing browser preference keys remain stable across the product rename.
const DASHBOARD_STORAGE_KEY = "portfolioAnalyzer.dashboard";
const DASHBOARD_ACCOUNT_STORAGE_KEY = "portfolioAnalyzer.dashboard.accountTrend";
const DASHBOARD_LONG_TERM_STORAGE_KEY = "portfolioAnalyzer.dashboard.longTerm";
const TABLE_SETTINGS_STORAGE_KEY = "portfolioAnalyzer.tableSettings";
const LANGUAGE_STORAGE_KEY = "portfolioAnalyzer.language";
const PENSION_SIMULATION_STORAGE_KEY = "portfolioAnalyzer.pensionSimulation";
const MACRO_SCENARIO_STORAGE_KEY = "portfolioAnalyzer.macroScenarios";
const VESTING_ALERT_SETTINGS_STORAGE_KEY = "portfolioAnalyzer.vestingAlerts";
const ALARM_DISMISSALS_STORAGE_KEY = "portfolioAnalyzer.alarmDismissals";
const LOG_PREFIX = "[Accounts Manager]";
const SENSITIVE_LOG_KEY = /(password|passwd|secret|token|api[_-]?key|authorization|credential|connection|string)/i;
const PENSION_INSURANCE_TRACKS = {
  comprehensive: { label: "Comprehensive", disability: 75, spouse: 60, children: 40 },
  savings_30: { label: "Savings 30/20", disability: 75, spouse: 30, children: 20 },
  savings_40: { label: "Savings 40/30", disability: 75, spouse: 40, children: 30 },
  survivors_oriented: { label: "Survivors-oriented", disability: 37.5, spouse: 60, children: 40 },
  single: { label: "Single status", disability: 75, spouse: 0, children: 0 },
  custom: { label: "Custom", disability: "", spouse: "", children: "" },
};
const DISABILITY_COVERAGE_OPTIONS = [75, 37.5];
const SPOUSE_SURVIVORS_OPTIONS = [60, 40, 30, 0];
const CHILDREN_SURVIVORS_OPTIONS = [40, 30, 20, 0];
const DASHBOARD_SECTIONS = [
  { view: "basic", label: "Glance" },
  { view: "expanded", label: "Full" },
  { view: "hidden", label: "Hidden" },
];
const DASHBOARD_AREAS = ["all", "investments", "long_term", "employee"];
const DASHBOARD_AREA_FEATURES = {
  investments: ["portfolio_value", "stock_heatmap", "account_trend", "asset_mix", "top_holdings", "bond_currency"],
  long_term: ["long_term_savings", "long_term"],
  employee: ["equity_comp"],
};
const SUPPORT_RESISTANCE_PERIODS = [
  { key: "5y", label: "5Y" },
  { key: "3y", label: "3Y" },
  { key: "1y", label: "1Y" },
  { key: "6m", label: "6M" },
  { key: "1m", label: "1M" },
];

const REGION_CODES = "AF AX AL DZ AS AD AO AI AQ AG AR AM AW AU AT AZ BS BH BD BB BY BE BZ BJ BM BT BO BQ BA BW BV BR IO BN BG BF BI CV KH CM CA KY CF TD CL CN CX CC CO KM CG CD CK CR CI HR CU CW CY CZ DK DJ DM DO EC EG SV GQ ER EE SZ ET FK FO FJ FI FR GF PF TF GA GM GE DE GH GI GR GL GD GP GU GT GG GN GW GY HT HM VA HN HK HU IS IN ID IR IQ IE IM IL IT JM JP JE JO KZ KE KI KP KR KW KG LA LV LB LS LR LY LI LT LU MO MG MW MY MV ML MT MH MQ MR MU YT MX FM MD MC MN ME MS MA MZ MM NA NR NP NL NC NZ NI NE NG NU NF MK MP NO OM PK PW PA PG PY PE PH PN PL PT PR QA RE RO RU RW BL SH KN LC MF PM VC WS SM ST SA SN RS SC SL SG SX SK SI SB SO ZA GS SS ES LK SD SR SJ SE CH SY TW TJ TZ TH TL TG TK TO TT TN TR TM TC TV UG UA AE GB US UM UY UZ VU VE VN VG VI WF EH YE ZM ZW".split(" ");
const ACCOUNT_COUNTRIES = ["USA", "Israel"];
const ACCOUNT_COUNTRY_CODES = { USA: "US", Israel: "IL" };
const MARKET_OPTIONS = ["NASDAQ", "NYSE", "AMEX", "NYSEARCA", "OTC", "TASE"];
const FALLBACK_CURRENCIES = "USD ILS EUR GBP JPY CHF CAD AUD NZD CNY HKD SGD INR KRW MXN BRL ARS CLP COP ZAR AED SAR TRY PLN CZK HUF SEK NOK DKK ISK RUB UAH RON BGN HRK RSD THB IDR MYR PHP VND TWD ILS".split(" ");
const SUPPORTED_MANAGEMENT_CURRENCIES = ["ILS", "USD", "EUR"];
const HEBREW_CURRENCY_NAMES = { ILS: "שקל חדש", USD: "דולר אמריקאי", EUR: "אירו" };
const TRANSLATIONS = {
  en: {
    appName: "Accounts Manager",
    brand: "Accounts Manager",
    overview: "Home",
    loadingPortfolio: "Loading portfolio",
    readingCachedAnalytics: "Reading cached analytics",
    dashboard: "Dashboard",
    reports: "Reports",
    research: "Research",
    companyReports: "Company Reports",
    companyOutlook: "Company Outlook",
    signalRules: "Portfolio Signals",
    portfolioData: "Portfolio Data",
    accounts: "Accounts",
    brokers: "Brokers",
    employeeOptions: "Employee Stock Options",
    securities: "Securities",
    positions: "Positions",
    prices: "Prices",
    events: "Events",
    people: "People",
    familyMembers: "Family Members",
    accountOwnership: "Account Ownership",
    retirement: "Retirement",
    pensionsFunds: "Pensions & Funds",
    retirementProjections: "Retirement Projections",
    pensionFunds: "Pension/Funds",
    marketsAlerts: "Markets",
    marketScreener: "Market Screener",
    macroScenarios: "US–Israel Scenarios",
    alerts: "Alerts",
    marketBanner: "Market Banner",
    system: "System",
    users: "Users",
    settings: "Settings",
    about: "About",
    help: "Help",
    markets: "Markets",
    currencyIndexesCommodities: "Currency, indexes, and commodities",
    manage: "Manage",
    longTermSavings: "Long-term savings",
    pensionAccountsFunds: "Pension accounts and funds",
    pension: "pension",
    provident: "provident",
    savingsFund: "savings fund",
    longTermAccounts: "long-term accounts",
    accountHoldingsCash: "account holdings/cash",
    pensionMonthlyEstimate: "pension monthly estimate",
    notApplicable: "Not applicable",
    language: "Language",
    display: "Display",
    appLanguage: "App language",
    condition: "condition",
    conditions: "conditions",
    saveDisplaySettings: "Save display settings",
    displaySettingsSaved: "Display settings saved",
    tableDisplay: "Table display",
    tableMaPeriod: "Table MA period",
    saveTableSettings: "Save table settings",
    data: "Data",
    backupSchedule: "Backup schedule",
  },
  he: {
    appName: "ניהול חשבונות",
    brand: "ניהול חשבונות",
    overview: "ראשי",
    loadingPortfolio: "טוען תיק",
    readingCachedAnalytics: "קורא נתוני ניתוח שמורים",
    dashboard: "לוח בקרה",
    reports: "דוחות",
    research: "מחקר",
    companyReports: "דוחות חברות",
    companyOutlook: "תחזית חברה",
    signalRules: "איתותי תיק ההשקעות",
    portfolioData: "נתוני תיק",
    accounts: "חשבונות",
    brokers: "ברוקרים",
    employeeOptions: "אופציות עובדים",
    securities: "ניירות ערך",
    positions: "החזקות",
    prices: "מחירים",
    events: "אירועים",
    people: "אנשים",
    familyMembers: "בני משפחה",
    accountOwnership: "שיוך חשבונות",
    retirement: "פרישה",
    pensionsFunds: "פנסיה וקופות",
    retirementProjections: "תחזיות פרישה",
    pensionFunds: "פנסיה וקופות",
    marketsAlerts: "שווקים",
    marketScreener: "סורק שוק",
    macroScenarios: "תרחישי ארה״ב–ישראל",
    alerts: "התראות",
    marketBanner: "סרגל שוק",
    system: "מערכת",
    users: "משתמשים",
    settings: "הגדרות",
    about: "אודות",
    help: "עזרה",
    markets: "שווקים",
    currencyIndexesCommodities: "מטבעות, מדדים וסחורות",
    manage: "ניהול",
    longTermSavings: "חסכון לטווח ארוך",
    pensionAccountsFunds: "חשבונות פנסיה וקופות",
    pension: "פנסיה",
    provident: "גמל",
    savingsFund: "קרן השתלמות",
    longTermAccounts: "חשבונות לטווח ארוך",
    accountHoldingsCash: "יתרת חשבון/ניירות ערך",
    pensionMonthlyEstimate: "אומדן קצבה חודשית",
    notApplicable: "לא רלוונטי",
    language: "שפה",
    display: "תצוגה",
    appLanguage: "שפת הממשק",
    condition: "תנאי",
    conditions: "תנאים",
    saveDisplaySettings: "שמור הגדרות תצוגה",
    displaySettingsSaved: "הגדרות התצוגה נשמרו",
    tableDisplay: "תצוגת טבלה",
    tableMaPeriod: "תקופת ממוצע נע בטבלה",
    saveTableSettings: "שמור הגדרות טבלה",
    data: "נתונים",
    backupSchedule: "תזמון גיבוי",
  },
};

function locale() {
  return state.language === "he" ? "he-IL" : undefined;
}

function t(key) {
  const text = TRANSLATIONS[state.language]?.[key] || TRANSLATIONS.en[key] || key;
  return window.PortfolioI18n?.translate(text, state.language) || text;
}

const ALERT_METRIC_LOCALIZATIONS = {
  he: {
    dividend_yield_percent: { label: "תשואת דיבידנד", guidance: { description: "סך הדיבידנדים השנתיים למניה חלקי מחיר המניה הנוכחי.", example: "תשואת דיבידנד > 2.5%", use: "מציג את שיעור ההכנסה הנוכחי, אך אינו מבטיח שהדיבידנד בטוח." } },
    dividend_growth_percent: { label: "צמיחת דיבידנד", guidance: { description: "השינוי בדיבידנד השנתי לעומת השנה הקודמת.", example: "צמיחת דיבידנד > 5%", use: "מציג אם תשלומי הדיבידנד לבעלי המניות גדלים או קטנים." } },
    market_cap_millions: { label: "שווי שוק", guidance: { description: "שווי השוק הכולל של כל מניות החברה, במיליוני דולרים.", example: "שווי שוק > 10,000 מיליון דולר", use: "מבדיל בין חברות גדולות ומבוססות לבין סיכון של חברות קטנות יותר." } },
    annual_net_income_millions: { label: "רווח נקי שנתי", guidance: { description: "רווח לאחר הוצאות ומס בדוח השנתי האחרון, במיליוני דולרים.", example: "רווח נקי שנתי > 500 מיליון דולר", use: "מאשר שהרווח המדווח חיובי ומהותי." } },
    profit_market_cap_percent: { label: "רווח / שווי שוק", guidance: { description: "הרווח הנקי השנתי האחרון חלקי שווי השוק; מדד הדומה לתשואת רווחים.", example: "רווח / שווי שוק > 5%", use: "משווה בין הרווח לשווי, אך אינו המלצת תמחור." } },
    price_earnings_ratio: { label: "מכפיל רווח", guidance: { description: "שווי השוק חלקי הרווח הנקי השנתי האחרון.", example: "מכפיל רווח < 20", use: "מציג כמה המשקיעים משלמים עבור כל יחידת רווח נוכחי." } },
    revenue_growth_percent: { label: "צמיחת הכנסות", guidance: { description: "השינוי השנתי במכירות לפי הדוח השנתי האחרון.", example: "צמיחת הכנסות > 10%", use: "מציג אם הביקוש והיקף הפעילות של החברה מתרחבים." } },
    net_income_growth_percent: { label: "צמיחת רווח", guidance: { description: "השינוי השנתי ברווח הנקי לפי הדוח השנתי האחרון.", example: "צמיחת רווח > 10%", use: "מציג אם הרווחים משתפרים מהר יותר או לאט יותר מבעבר." } },
    net_margin_percent: { label: "שיעור רווח נקי", guidance: { description: "הרווח הנקי כאחוז מההכנסות.", example: "שיעור רווח נקי > 15%", use: "מציג כמה מכל שקל הכנסה נשאר לאחר כל ההוצאות." } },
    free_cash_flow_millions: { label: "תזרים מזומנים חופשי", guidance: { description: "מזומן שנותר לאחר עלויות תפעול והשקעות הון, במיליוני דולרים.", example: "תזרים מזומנים חופשי > 250 מיליון דולר", use: "מציג מזומן הזמין להפחתת חוב, דיבידנדים, רכישות עצמיות או השקעה מחדש." } },
    free_cash_flow_yield_percent: { label: "תשואת תזרים מזומנים חופשי", guidance: { description: "תזרים המזומנים החופשי חלקי שווי השוק.", example: "תשואת תזרים חופשי > 4%", use: "משווה את ייצור המזומנים למחיר שהמשקיעים משלמים עבור העסק." } },
    debt_to_revenue_percent: { label: "חוב / הכנסות", guidance: { description: "סך החוב כאחוז מההכנסות השנתיות.", example: "חוב / הכנסות < 100%", use: "מסמן מינוף ביחס לגודל הפעילות." } },
    current_ratio: { label: "יחס שוטף", guidance: { description: "נכסים שוטפים חלקי התחייבויות שוטפות.", example: "יחס שוטף > 1.5", use: "מצביע על נזילות לטווח קצר, אך אינו מדד מלא ליכולת פירעון." } },
    unrealized_profit_percent: { label: "רווח/הפסד לא ממומש בהחזקה", guidance: { description: "הרווח או ההפסד הנוכחי בהחזקה ביחס לעלות הקנייה.", example: "רווח/הפסד לא ממומש < ‎-15%", use: "מדגיש החזקות שדורשות בדיקה, אך אינו הוראת מכירה." } },
    holding_allocation_percent: { label: "הקצאה בתיק", guidance: { description: "אחוז ההחזקה מתוך שווי התיק הכולל.", example: "הקצאה בתיק > 10%", use: "מזהה סיכון ריכוזיות וגודל פוזיציה." } },
    price_vs_ma30_percent: { label: "מחיר לעומת ממוצע נע 30", guidance: { description: "המחיר הנוכחי ביחס לממוצע הנע של 30 ימי מסחר.", example: "מחיר לעומת ממוצע נע 30 > 5%", use: "מציג מומנטום מחיר קצר טווח ביחס למגמה האחרונה." } },
    ma30_slope_percent: { label: "שיפוע ממוצע נע 30", guidance: { description: "הכיוון האחרון של הממוצע הנע ל־30 ימי מסחר.", example: "שיפוע ממוצע נע 30 > 0%", use: "מציג אם המגמה האחרונה עולה או יורדת." } },
    relative_volume_20d: { label: "מחזור יחסי לעומת 20 ימים", guidance: { description: "מחזור המסחר היום חלקי המחזור הממוצע ב־20 ימי המסחר האחרונים.", example: "מחזור יחסי > 1.5×", use: "מסמן מסחר חריג שיכול לאשש או לאתגר תנועת מחיר." } },
    confirmed_breakout: { label: "פריצת התנגדות מאושרת", guidance: { description: "האם המחיר חצה רמת התנגדות מחושבת עם אישור.", example: "פריצה מאושרת = 1", use: "מסמן אירוע טכני למחקר; רמות התנגדות הן הערכות." } },
    price_from_high_1y_percent: { label: "מחיר מהשיא השנתי", guidance: { description: "מרחק המחיר הנוכחי מהמחיר הגבוה ביותר בשנה האחרונה.", example: "מחיר מהשיא השנתי < ‎-20%", use: "מציג ירידה מהשיא השנתי, ולא אם מניה זולה." } },
    price_from_high_3y_percent: { label: "מחיר מהשיא ב־3 שנים", guidance: { description: "מרחק המחיר הנוכחי מהמחיר הגבוה ביותר ב־3 השנים האחרונות, באחוזים. היסטוריה חלקית מוצגת כלא זמינה.", example: "מחיר מהשיא ב־3 שנים < ‎-20%", use: "ערך נמוך מ־‎-20% מציין שהמחיר נמוך ביותר מ־20% מהשיא ב־3 שנים; ערך גבוה מ־‎-20% מציין שהמחיר קרוב יותר לשיא." } },
    price_from_high_5y_percent: { label: "מחיר מהשיא ב־5 שנים", guidance: { description: "מרחק המחיר הנוכחי מהמחיר הגבוה ביותר ב־5 השנים האחרונות, באחוזים. היסטוריה חלקית מוצגת כלא זמינה.", example: "מחיר מהשיא ב־5 שנים < ‎-20%", use: "ערך נמוך מ־‎-20% מציין שהמחיר נמוך ביותר מ־20% מהשיא ב־5 שנים; ערך גבוה מ־‎-20% מציין שהמחיר קרוב יותר לשיא." } },
  },
};
const OPTION_LABELS = {
  MUTUALFUND: "Mutual Fund",
  OPTION: "Exchange-Traded Option",
  EMPLOYEE_STOCK_OPTION: "Employee Stock Option",
  PRIVATE_STOCK: "Private Company Shares",
  STOCK_OPTION: "Stock Option (Legacy)",
  RSU: "RSU",
};

function optionLabel(value) {
  const label = OPTION_LABELS[value] || value;
  return window.PortfolioI18n?.translate(label, state.language) || label;
}

function industryDisplayLabel(value) {
  return window.PortfolioI18n?.industry?.(value, state.language) || optionLabel(value);
}

function flagFor(code) {
  return code.replace(/./g, (char) => String.fromCodePoint(127397 + char.charCodeAt(0)));
}

function bidiIsolate(value, direction = "auto") {
  const opener = direction === "rtl" ? "\u2067" : direction === "ltr" ? "\u2066" : "\u2068";
  return `${opener}${String(value || "")}\u2069`;
}

function countryName(code, language = state.language) {
  try {
    const names = typeof Intl.DisplayNames === "function"
      ? new Intl.DisplayNames([language === "he" ? "he-IL" : "en"], { type: "region" })
      : null;
    return names?.of(code) || code;
  } catch {
    return code;
  }
}

function countryCodeForLocation(location) {
  const text = String(location || "").trim().toLowerCase();
  if (!text) return "";
  if (["usa", "us", "u.s.", "u.s.a.", "united states", "united states of america", "ארצות הברית"].includes(text)) return "US";
  if (["israel", "il", "state of israel", "ישראל"].includes(text)) return "IL";
  return REGION_CODES.find((code) => (
    code.toLowerCase() === text
    || countryName(code, "en").toLowerCase() === text
    || countryName(code, "he").toLowerCase() === text
  )) || "";
}

function countryDisplayLabel(location) {
  const code = countryCodeForLocation(location);
  if (!code) return String(location || "").trim();
  const label = state.language === "he"
    ? `${countryName(code)} ${flagFor(code)}`
    : `${flagFor(code)} ${countryName(code)}`;
  return state.language === "he" ? bidiIsolate(label, "rtl") : label;
}

function currencySymbol(code) {
  try {
    const part = new Intl.NumberFormat(locale(), { style: "currency", currency: code, currencyDisplay: "narrowSymbol" })
      .formatToParts(0)
      .find((item) => item.type === "currency");
    return part?.value || code;
  } catch {
    return code;
  }
}

function currencyName(code) {
  if (state.language === "he" && HEBREW_CURRENCY_NAMES[code]) return HEBREW_CURRENCY_NAMES[code];
  try {
    const names = typeof Intl.DisplayNames === "function"
      ? new Intl.DisplayNames([locale() || navigator.language || "en"], { type: "currency" })
      : null;
    return names?.of(code) || code;
  } catch {
    return code;
  }
}

function currencyDisplayLabel(code) {
  const normalized = String(code || "").trim().toUpperCase();
  if (!normalized) return "";
  const label = state.language === "he"
    ? `${currencyName(normalized)} ${currencySymbol(normalized)}`
    : `${currencySymbol(normalized)} ${normalized}`;
  return state.language === "he" ? bidiIsolate(label, "rtl") : label;
}

function bannerValueSymbol(item) {
  if (item.type === "index" || item.quote_unit === "index_points") return "";
  if (item.type === "fx") {
    const base = String(item.symbol || "").split("/")[0];
    return base ? currencySymbol(base) : "";
  }
  return item.currency ? currencySymbol(item.currency) : "";
}

function changeArrow(value) {
  const number = Number(value || 0);
  if (number > 0) return "▲";
  if (number < 0) return "▼";
  return "▬";
}

function acronym(value, max = 3) {
  const text = String(value || "").replace(/[^A-Za-z0-9 ]/g, " ").trim();
  const words = text.split(/\s+/).filter(Boolean);
  if (!words.length) return "IDX";
  if (words.length === 1) return words[0].slice(0, max).toUpperCase();
  return words.map((word) => word[0]).join("").slice(0, max).toUpperCase();
}

function indexBadge(item) {
  const symbol=String(item.symbol || "").toUpperCase(),text=`${item.label || ""} ${symbol}`.toLowerCase();
  if (/TA125/.test(symbol)) return "TA125";
  if (/TA90/.test(symbol)) return "TA90";
  if (/TA35/.test(symbol)) return "TA35";
  if (symbol === "^AXJO") return "ASX";
  if (symbol === "^GSPTSE") return "TSX";
  if (symbol === "^FCHI") return "CAC";
  if (symbol === "^STOXX50E") return "EU50";
  if (symbol === "^HSI") return "HSI";
  if (symbol === "000001.SS") return "SSE";
  if (symbol === "^BSESN") return "BSE";
  if (symbol === "^NSEI") return "NF50";
  if (/NDX/.test(symbol) || /nasdaq.?100/.test(text)) return "N100";
  if (/(nasdaq|ixic)/.test(text)) return "NAS";
  if (/(s&p|sp500|gspc|spx|inx)/.test(text)) return "S&P";
  if (/(dow|dji|dia)/.test(text)) return "DOW";
  if (/(russell|rut|iwm)/.test(text)) return "RUT";
  if (/vix/.test(text)) return "VIX";
  if (/(dax|gdaxi)/.test(text)) return "DAX";
  if (/ftse/.test(text)) return "FT100";
  if (/(nikkei|n225)/.test(text)) return "N225";
  return acronym(item.label || item.symbol, 3);
}

function commodityIcon(item) {
  const symbol=String(item.symbol || "").toUpperCase(),text=String(item.label || "").toLowerCase();
  const ticker=symbol.split("=")[0];
  const kind=/^(GC|GCUSD|XAUUSD|XAU\/USD)$/.test(ticker)?"gold":/^(SI|SIUSD|XAGUSD|XAG\/USD)$/.test(ticker)?"silver":
    /^(PL|PLUSD|XPTUSD)$/.test(ticker)?"platinum":/^(PA|PAUSD|XPDUSD)$/.test(ticker)?"palladium":
    /^(HG|HGUSD)$/.test(ticker)?"copper":/^(CL|CLUSD|BZ|BZUSD)$/.test(ticker)?"oil":/^(NG|NGUSD)$/.test(ticker)?"gas":
    /gold|זהב/.test(text)?"gold":/silver|כסף/.test(text)?"silver":/platinum|פלטינה/.test(text)?"platinum":
    /palladium|פלדיום/.test(text)?"palladium":/copper|נחושת/.test(text)?"copper":/oil|brent|wti|נפט/.test(text)?"oil":/natural gas|גז טבעי/.test(text)?"gas":"generic";
  const title=typeof bannerDisplayLabel==="function"?bannerDisplayLabel(item):item.label || item.symbol || t("Commodity");
  const coin={gold:"Au",silver:"Ag",platinum:"Pt",palladium:"Pd"}[kind];
  let shape;
  if(coin)shape=`<ellipse class="icon-shadow" cx="24" cy="42" rx="15" ry="3"/><circle class="metal-edge" cx="24" cy="23" r="19"/><circle class="metal-face" cx="24" cy="22" r="16"/><circle class="metal-rim" cx="24" cy="22" r="13.5"/><path class="metal-shine" d="M13 13a14 14 0 0 1 20-1"/><text class="metal-mark" x="24" y="27" text-anchor="middle">${coin}</text><path class="metal-glint" d="m37 5 1.4 3.6L42 10l-3.6 1.4L37 15l-1.4-3.6L32 10l3.6-1.4z"/>`;
  else if(kind==="oil")shape='<ellipse class="icon-shadow" cx="24" cy="43" rx="15" ry="3"/><path class="barrel-body" d="M12 10h24v28c0 3-24 3-24 0z"/><ellipse class="barrel-top" cx="24" cy="10" rx="12" ry="4"/><path class="barrel-band" d="M11 18h26M11 32h26"/><path class="oil-drop" d="M24 19c-3 4-5 6-5 9a5 5 0 0 0 10 0c0-3-2-5-5-9z"/><path class="barrel-shine" d="M16 12v23"/>';
  else if(kind==="gas")shape='<ellipse class="icon-shadow" cx="24" cy="43" rx="14" ry="3"/><path class="gas-outer" d="M25 4c5 11-1 13 4 18 3-3 5-7 4-11 8 9 9 17 5 24-6 11-23 10-27-1C6 22 15 14 25 4z"/><path class="gas-inner" d="M24 23c4 6 9 9 6 15-3 6-13 4-13-2 0-5 5-8 7-13z"/><path class="gas-core" d="M24 31c3 4 5 6 3 9-2 2-6 0-6-3 0-2 2-4 3-6z"/>';
  else if(kind==="copper")shape='<ellipse class="icon-shadow" cx="24" cy="42" rx="17" ry="3"/><path class="copper-side" d="m12 13 10-5h12l5 7v20l-9 6H17l-5-7z"/><ellipse class="copper-face" cx="20" cy="25" rx="13" ry="16"/><ellipse class="copper-ring" cx="20" cy="25" rx="9" ry="12"/><ellipse class="copper-hole" cx="20" cy="25" rx="5" ry="8"/><path class="copper-shine" d="M12 17c2-5 5-7 9-7"/>';
  else shape='<ellipse class="icon-shadow" cx="24" cy="42" rx="17" ry="3"/><path class="commodity-block" d="m8 30 7-13h18l7 13-5 10H13z"/><path class="commodity-facet" d="m15 17 9 13 9-13M8 30h32M24 30v10"/>';
  return `<div class="instrument-icon banner-market-icon commodity-icon commodity-${kind}" title="${esc(title)}" role="img" aria-label="${esc(title)}"><svg viewBox="0 0 48 48" aria-hidden="true">${shape}</svg></div>`;
}

function bannerIconHtml(item) {
  const type=String(item.type || "").toLowerCase();
  const title=typeof bannerDisplayLabel==="function"?bannerDisplayLabel(item):item.label || item.symbol || t(type==="index"?"Index":"Security price");
  if(type==="commodity")return commodityIcon(item);
  if(type==="fx") {
    const [base,quote]=String(item.symbol || "").split("/");
    return `<div class="instrument-icon banner-market-icon currency-icon" title="${esc(title)}" role="img" aria-label="${esc(title)}"><svg viewBox="0 0 48 48" aria-hidden="true"><ellipse class="icon-shadow" cx="24" cy="42" rx="18" ry="3"/><circle class="currency-back" cx="29" cy="19" r="15"/><circle class="currency-back-rim" cx="29" cy="19" r="11"/><text class="currency-mark currency-mark-back" x="29" y="24" text-anchor="middle">${esc(currencySymbol(quote || base))}</text><circle class="currency-front" cx="18" cy="28" r="15"/><circle class="currency-front-rim" cx="18" cy="28" r="11"/><text class="currency-mark" x="18" y="33" text-anchor="middle">${esc(currencySymbol(base || quote))}</text><path class="currency-shine" d="M8 23a11 11 0 0 1 12-6"/></svg></div>`;
  }
  if(type==="index")return `<div class="instrument-icon banner-market-icon index-icon" title="${esc(title)}" role="img" aria-label="${esc(title)}"><svg viewBox="0 0 48 48" aria-hidden="true"><path class="index-grid" d="M8 11h32M8 21h32M8 31h32M16 7v28M28 7v28"/><path class="index-area" d="m8 29 9-12 8 7 8-10 7 4v17H8z"/><path class="index-line" d="m8 29 9-12 8 7 8-10 7 4"/><circle class="index-dot" cx="33" cy="14" r="2.5"/></svg><b>${esc(indexBadge(item))}</b></div>`;
  return `<div class="instrument-icon banner-market-icon quote-icon" title="${esc(title)}" role="img" aria-label="${esc(title)}"><svg viewBox="0 0 48 48" aria-hidden="true"><path class="quote-sheet" d="M10 6h21l7 7v28H10z"/><path class="quote-fold" d="M31 6v8h7"/><path class="quote-bars" d="M16 31v-7M23 31V18M30 31v-5"/></svg><b>${esc(acronym(item.symbol || item.label,2))}</b></div>`;
}

function currencyCodes() {
  if (Intl.supportedValuesOf) {
    try {
      return Intl.supportedValuesOf("currency");
    } catch {
      return FALLBACK_CURRENCIES;
    }
  }
  return FALLBACK_CURRENCIES;
}

function preferredCurrencyForLocation(location) {
  const text = String(location || "").trim().toLowerCase();
  if (["israel", "il", "state of israel"].includes(text)) return "ILS";
  if (["usa", "us", "u.s.", "u.s.a.", "united states", "united states of america"].includes(text)) return "USD";
  return "";
}

function normalizeAccountCountry(location) {
  const text = String(location || "").trim().toLowerCase();
  if (["israel", "il", "state of israel"].includes(text)) return "Israel";
  if (["usa", "us", "u.s.", "u.s.a.", "united states", "united states of america"].includes(text)) return "USA";
  return ACCOUNT_COUNTRIES.includes(location) ? location : "USA";
}

function sanitizeLogValue(value, depth = 0) {
  if (depth > 2) return "[nested]";
  if (Array.isArray(value)) return value.slice(0, 10).map((item) => sanitizeLogValue(item, depth + 1));
  if (!value || typeof value !== "object") return value;
  return Object.fromEntries(Object.entries(value).map(([key, item]) => (
    SENSITIVE_LOG_KEY.test(key) ? [key, "[redacted]"] : [key, sanitizeLogValue(item, depth + 1)]
  )));
}

function appLog(event, details = {}) {
  console.info(LOG_PREFIX, event, sanitizeLogValue(details));
}

function appWarn(event, details = {}) {
  console.warn(LOG_PREFIX, event, sanitizeLogValue(details));
}

async function api(path, options = {}) {
  const started = performance.now();
  const method = options.method || "GET";
  const endpoint = String(path).split("?")[0];
  const { headers: requestedHeaders = {}, ...fetchOptions } = options;
  const headers = {
    "Content-Type": "application/json",
    ...requestedHeaders,
  };
  if (!["GET", "HEAD", "OPTIONS"].includes(String(method).toUpperCase()) && state.auth.csrfToken) {
    headers["X-CSRF-Token"] = state.auth.csrfToken;
  }
  try {
    const response = await fetch(path, {
      ...fetchOptions,
      method,
      headers,
    });
    appLog("api.response", { method, endpoint, status: response.status, ms: Math.round(performance.now() - started) });
    if (!response.ok) {
      let message = `${response.status} ${response.statusText}`;
      let code = "";
      let detail;
      let requestId = "";
      let reason = "";
      let recovery = "";
      try {
        const data = await response.json();
        detail = data.detail;
        message = data.detail?.message || (typeof data.detail === "string" ? data.detail : message);
        code = data.detail?.code || "";
        requestId = data.detail?.request_id || "";
        reason = data.detail?.reason || "";
        recovery = data.detail?.recovery || "";
      } catch {
        // Keep the HTTP status text when the API returns no JSON body.
      }
      if (response.status === 401 || code === "authentication_required") showLogin();
      if (code === "password_change_required") showPasswordChange({ forced: true });
      const failure = new Error(message);
      failure.code = code;
      failure.detail = detail;
      failure.requestId = requestId;
      failure.status = response.status;
      failure.reason = reason;
      failure.recovery = recovery;
      throw failure;
    }
    if (!["GET", "HEAD", "OPTIONS"].includes(String(method).toUpperCase()) && endpoint.startsWith("/api/local/")
      && endpoint !== "/api/local/trading-journal" && !endpoint.startsWith("/api/local/trading-journal/")
      && endpoint !== "/api/local/var-fx-history"
      && typeof invalidateTradePlans === "function") invalidateTradePlans();
    return response.json();
  } catch (error) {
    appWarn("api.error", { method, endpoint, message: error.message, request_id: error.requestId || undefined });
    throw error;
  }
}

function assistantUi() {
  const owner = currentUser()?.id || "";
  if (!state.assistant || state.assistant.owner !== owner) {
    state.assistant?.liveProgress?.stop?.();
    state.assistant = {
      owner, chats: [], chat: null, enabled: null, maxChats: 10,
      loading: false, selecting: false, creating: false, sending: false, pendingPrompt: "", status: "", requestId: "", retry: "",
      deleteChatId: "", deleting: false, liveProgress: null,
      loadVersion: 0, selectVersion: 0, drafts: {}, settingsVersion: 0,
    };
    if ($("assistantPrompt")) $("assistantPrompt").value = "";
    if ($("assistantLauncher")) $("assistantLauncher").value = "";
  }
  return state.assistant;
}

function assistantText(template, values = {}) {
  return Object.entries(values).reduce((text, [key, value]) => text.replaceAll(`{${key}}`, String(value)), t(template));
}

function assistantChatLabel(chat) {
  if (chat?.risk_context && typeof riskChatTitle === "function") return riskChatTitle(chat.risk_context);
  return chat?.message_count || chat?.messages?.length ? String(chat.title || t("Untitled chat")) : t("New chat");
}

function assistantUserName() {
  const user = currentUser();
  return [user?.first_name, user?.last_name].map((value) => String(value || "").trim()).filter(Boolean).join(" ")
    || String(user?.username || "").trim() || t("Signed-in user");
}

function assistantReferenceId(value) {
  const reference = String(value || "").trim();
  return /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(reference) ? reference : "";
}

function assistantAnswerText(content) {
  const prefix = /^\s*(?:(?:[-*+]\s+|\d+[.)]\s+))?(?:\*\*|__|`)?\s*(?:sources?|מקור|מקורות)\s*(?:\*\*|__|`)?\s*[:：]/i;
  const endpoint = /^\s*(?:(?:[-*+]\s+|\d+[.)]\s+))?(?:\*\*|__|`)?\s*GET(?:\*\*|__|`)?\s+\/?api\//i;
  return String(content || "").split(/\r?\n/).filter((line) => !prefix.test(line) && !endpoint.test(line)).join("\n").replace(/\n{3,}/g, "\n\n").trim();
}

function assistantMessageText(message) {
  if (message.role === "user") return String(message.content || "");
  if (message.support_status === "unsupported") return t("This request is not supported by the available app data or approved read tools.");
  return assistantAnswerText(message.content);
}

function assistantMessageMetadata(message) {
  if (message.role === "user" || message.support_status !== "unsupported") return "";
  const reference = assistantReferenceId(message.request_id);
  return `<p class="assistant-message-outcome"><span>${esc(t("Unsupported request"))}</span>${reference ? `<span>${esc(assistantText("Reference: {id}", { id: `\u2066${reference}\u2069` }))}</span>` : ""}</p>`;
}

function assistantMessageHtml(message) {
  const text = assistantMessageText(message);
  if (message.role === "user" || message.support_status === "unsupported" || !window.PortfolioAssistantFormat) return esc(text);
  return window.PortfolioAssistantFormat.render(text, {
    locale: state.language,
    currencyLabel: code => currencyDisplayLabel(code),
    chartFallback: t("The chart could not be displayed. Ask for a table instead."),
    chartTableLabel: t("Show chart values"), chartTableHint: t("Exact values are available in the table below."),
    chartSummary: t("Chart uses the values in the answer; missing values remain gaps."),
    missingLabel: t("Not available"), dateLabel: t("Date"), categoryLabel: t("Category"),
    units: {amount:t("Amount"),price:t("Price"),percent:t("Percent"),count:t("Count"),shares:t("Shares")},
    tableLabel: t("Answer table. Scroll horizontally to see all columns."),
    codeLabel: t("Code block. Scroll to read all code."), columnLabel: t("Column {count}"),
    tones: { positive: t("Positive"), negative: t("Negative"), warning: t("Warning"), info: t("Information"), muted: t("Note") },
  });
}

function assistantLiveStageText(ui) {
  const progress = ui.liveProgress?.state;
  if (progress?.unavailable) return t("Live status is temporarily unavailable. Waiting for the question response.");
  return t({sending:"Sending your question…", queued:"Waiting to start…", preparing:"Preparing your question…", model:"Thinking about your question…", reading:"Reading saved portfolio data…", writing:"Writing your answer…", retrying:"The AI service is busy. Retrying…", saving:"Saving the answer…", completed:"Answer ready.", failed:"Request stopped."}[progress?.stage] || "Sending your question…");
}

function assistantLiveProgressHtml(ui) {
  if (!ui.sending) return "";
  const progress = ui.liveProgress?.state;
  return `<article id="assistantLiveProgress" class="assistant-live-progress" aria-label="${esc(t("Current request status"))}"><span class="assistant-live-dot" aria-hidden="true"></span><div><p id="assistantLiveStage" role="status" aria-live="polite">${esc(assistantLiveStageText(ui))}</p><p id="assistantLiveDetails" aria-live="off">${esc(assistantText("Elapsed: {seconds}s",{seconds:fmt(progress?.elapsed_seconds || 0,0)}))}${progress ? ` · ${esc(assistantText("AI steps: {count} · Data checks: {reads}",{count:fmt(progress.model_requests,0),reads:fmt(progress.rest_requests,0)}))}` : ""}</p></div></article>`;
}

function updateAssistantLiveProgress(ui) {
  if (assistantUi() !== ui || !ui.sending) return;
  const stage = $("assistantLiveStage"), details = $("assistantLiveDetails");
  if (stage && stage.textContent !== assistantLiveStageText(ui)) stage.textContent = assistantLiveStageText(ui);
  const progress = ui.liveProgress?.state;
  if (details && progress) details.textContent = assistantText("Elapsed: {seconds}s",{seconds:fmt(progress.elapsed_seconds,0)}) + " · " + assistantText("AI steps: {count} · Data checks: {reads}",{count:fmt(progress.model_requests,0),reads:fmt(progress.rest_requests,0)});
  const status = $("assistantStatus");
  if (status && status.textContent !== assistantLiveStageText(ui)) status.textContent = assistantLiveStageText(ui);
}

function assistantStatusText(ui) {
  if (ui.sending) return assistantLiveStageText(ui);
  if (ui.loading) return t("Loading your chats…");
  if (ui.status) {
    const reference = assistantReferenceId(ui.requestId);
    return [t(ui.status), reference ? assistantText("Reference: {id}", { id: `\u2066${reference}\u2069` }) : ""].filter(Boolean).join(" ");
  }
  if (ui.enabled === false) return t("Connect the local AI bridge or configure an AI provider. Saved chats are still available.");
  return "";
}

function renderAssistantChat() {
  if (!$("assistantChatList")) return;
  const ui = assistantUi();
  const busy = ui.loading || ui.sending || ui.creating || ui.deleting;
  $("assistantHistoryCount").textContent = assistantText("{count} of {max} saved chats", { count: fmt(ui.chats.length, 0), max: fmt(ui.maxChats, 0) });
  $("assistantChatList").innerHTML = ui.chats.length ? ui.chats.map((chat) => `
    <div class="assistant-chat-row"><button class="assistant-chat-item${chat.id === ui.chat?.id ? " active" : ""}" type="button" data-assistant-chat="${esc(chat.id)}"${chat.id === ui.chat?.id ? ' aria-current="true"' : ""}${busy ? " disabled" : ""}>
      <span class="assistant-chat-name" dir="auto" data-i18n-skip>${esc(assistantChatLabel(chat))}</span>
      <time datetime="${esc(chat.updated_at || "")}">${esc(chat.updated_at ? formatDateTime(chat.updated_at) : "")}</time>
    </button><button class="secondary assistant-chat-delete" type="button" data-delete-assistant-chat="${esc(chat.id)}" aria-label="${esc(assistantText("Delete chat: {title}", { title: assistantChatLabel(chat) }))}" title="${esc(t("Delete chat"))}"${busy ? " disabled" : ""}><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M4 7h16M9 7V4h6v3M6 7l1 13h10l1-13M10 10v7M14 10v7"/></svg></button></div>`).join("") : `<p class="assistant-empty">${esc(t(ui.loading ? "Loading your chats…" : "No saved chats yet."))}</p>`;
  const deleteTarget = ui.chats.find((chat) => chat.id === ui.deleteChatId);
  $("assistantDeleteConfirm").hidden = !deleteTarget;
  $("assistantDeleteChatName").textContent = deleteTarget ? assistantChatLabel(deleteTarget) : "";
  $("confirmAssistantDelete").disabled = busy;
  $("cancelAssistantDelete").disabled = busy;
  $("confirmAssistantDelete").textContent = t(ui.deleting ? "Deleting chat…" : "Delete chat");
  const title = $("assistantChatTitle");
  title.textContent = assistantChatLabel(ui.chat);
  title.setAttribute("data-i18n-skip", "");
  const messages = [...(ui.chat?.messages || [])];
  if (ui.sending && ui.pendingPrompt) messages.push({ role: "user", content: ui.pendingPrompt });
  $("assistantMessages").innerHTML = messages.length ? messages.map((message, index) => `
    <article class="assistant-message assistant-message-${message.role === "user" ? "user" : "answer"}">
      <div class="assistant-message-meta"><b dir="auto"${message.role === "user" ? " data-i18n-skip" : ""}>${esc(message.role === "user" ? assistantUserName() : t("Portfolio assistant"))}</b>${message.created_at ? `<time datetime="${esc(message.created_at)}">${esc(formatDateTime(message.created_at))}</time>` : ""}</div>
      <div class="assistant-message-content${message.role === "user" ? " assistant-message-plain" : " assistant-message-rich"}" dir="auto" data-i18n-skip>${assistantMessageHtml(message)}</div>
      ${assistantMessageMetadata(message)}
      ${typeof riskChatProposalHtml === "function" ? riskChatProposalHtml(message, index) : ""}
    </article>`).join("") : `<div class="assistant-empty"><p>${esc(t("Ask a question about your portfolio."))}</p><p>${esc(t("Answers use approved app data. If the data is missing, the assistant will say so."))}</p></div>`;
  if (ui.sending) $("assistantMessages").innerHTML += assistantLiveProgressHtml(ui);
  $("assistantMessages").setAttribute("aria-busy", String(ui.sending || ui.loading));
  $("assistantStatus").textContent = assistantStatusText(ui);
  $("newAssistantChat").disabled = busy;
  $("assistantPrompt").disabled = ui.sending || ui.selecting || ui.deleting;
  $("askAssistant").disabled = busy || ui.enabled !== true;
  $("askAssistant").textContent = t(ui.sending ? "Sending…" : "Send");
  $("retryAssistant").hidden = !ui.retry || busy;
  if (typeof renderRiskChatContext === "function") renderRiskChatContext();
}

function saveAssistantDraft() {
  const ui = assistantUi();
  ui.drafts[ui.chat?.id || ui.riskDraftKey || "new"] = $("assistantPrompt").value;
}

function requestAssistantChatDeletion(chatId) {
  const ui = assistantUi();
  if (ui.loading || ui.sending || ui.creating || ui.deleting || !ui.chats.some((chat) => chat.id === chatId)) return;
  saveAssistantDraft();
  ui.deleteChatId = chatId;
  ui.status = "";
  ui.requestId = "";
  ui.retry = "";
  renderAssistantChat();
  $("cancelAssistantDelete").focus();
}

function cancelAssistantChatDeletion() {
  const ui = assistantUi();
  if (ui.deleting) return;
  const chatId = ui.deleteChatId;
  ui.deleteChatId = "";
  ui.status = "";
  ui.requestId = "";
  renderAssistantChat();
  const buttons = $("assistantChatList").querySelectorAll?.("[data-delete-assistant-chat]") || [];
  [...buttons].find((button) => button.dataset.deleteAssistantChat === chatId)?.focus();
}

async function deleteAssistantChat() {
  const ui = assistantUi();
  const chatId = ui.deleteChatId;
  if (!chatId || ui.loading || ui.sending || ui.creating || ui.deleting) return;
  saveAssistantDraft();
  const deletingCurrent = ui.chat?.id === chatId;
  ++ui.loadVersion;
  ++ui.selectVersion;
  ui.deleting = true;
  ui.status = "Deleting chat…";
  ui.requestId = "";
  ui.retry = "";
  renderAssistantChat();
  try {
    const data = await api(`/api/assistant/chats/${encodeURIComponent(chatId)}`, { method: "DELETE" });
    if (assistantUi() !== ui) return;
    if (data.deleted !== true || data.chat_id !== chatId || !Array.isArray(data.chats)) throw new Error("Invalid chat deletion response");
    ui.chats = data.chats;
    ui.maxChats = data.max_chats || ui.maxChats;
    delete ui.drafts[chatId];
    ui.deleteChatId = "";
    ui.deleting = false;
    ui.status = "Chat deleted.";
    if (deletingCurrent) {
      ui.chat = null;
      const nextId = ui.chats[0]?.id;
      $("assistantPrompt").value = nextId ? ui.drafts[nextId] || "" : "";
      renderAssistantChat();
      if (nextId) await selectAssistantChat(nextId, { preserveDraft: true });
      if (!$("assistantModal").hidden) $("assistantPrompt").focus();
    }
  } catch (error) {
    if (assistantUi() !== ui) return;
    setAssistantFailure(ui, error, "Could not delete this chat. Your chat and draft are unchanged. Try again.");
  } finally {
    if (assistantUi() === ui) {
      ui.deleting = false;
      renderAssistantChat();
    }
  }
}

function assistantFailure(error, fallback) {
  const messages = {
    assistant_unavailable: "The assistant is unavailable. Reconnect the local AI bridge and try again.",
    assistant_limit: "The request reached its read limit. Try a narrower question.",
    assistant_invalid_response: "The assistant returned an invalid answer. Your draft is kept. Try again.",
    assistant_invalid_request: "The question could not be accepted. Check your draft and try again.",
    assistant_busy: "A chat request is already running. Wait for it to finish, then retry.",
    assistant_chat_not_found: "This chat is no longer available. Start a new chat or refresh your history.",
    assistant_failed: "The assistant could not complete this request. Your draft is kept. Try again.",
    assistant_unsupported: "This request is not supported by the available app data or approved read tools.",
  };
  if (messages[error?.code]) return messages[error.code];
  return /not configured/i.test(String(error?.message || ""))
    ? "Connect the local AI bridge or configure an AI provider. Saved chats are still available."
    : /limit|read limit/i.test(String(error?.message || ""))
      ? "The request reached its read limit. Try a narrower question."
      : fallback;
}

function setAssistantFailure(ui, error, fallback) {
  ui.status = assistantFailure(error, fallback);
  ui.requestId = assistantReferenceId(error?.requestId);
}

async function selectAssistantChat(chatId, { preserveDraft = false } = {}) {
  const ui = assistantUi();
  if (ui.sending || ui.deleting || ui.creating) return;
  if (!preserveDraft) saveAssistantDraft();
  const version = ++ui.selectVersion;
  ui.loading = true;
  ui.selecting = !preserveDraft;
  if (!preserveDraft) { ui.retry = ""; ui.status = ""; ui.requestId = ""; ui.deleteChatId = ""; }
  renderAssistantChat();
  try {
    const chat = await api(`/api/assistant/chats/${encodeURIComponent(chatId)}`);
    if (assistantUi() !== ui || version !== ui.selectVersion) return;
    ui.chat = chat;
    ui.pendingRiskContext = null; ui.riskDraftKey = ""; ui.riskReview = null;
    if (!preserveDraft) $("assistantPrompt").value = ui.drafts[chat.id] || "";
    ui.loading = false;
    ui.selecting = false;
    renderAssistantChat();
    $("assistantMessages").scrollTop = $("assistantMessages").scrollHeight;
  } catch (error) {
    if (assistantUi() !== ui || version !== ui.selectVersion) return;
    ui.loading = false;
    ui.selecting = false;
    setAssistantFailure(ui, error, "Could not load this chat. Retry to refresh your saved chats.");
    ui.retry = "load";
    renderAssistantChat();
  }
}

async function loadAssistantChats() {
  const ui = assistantUi();
  if (ui.sending || ui.creating || ui.deleting) { renderAssistantChat(); return; }
  const version = ++ui.loadVersion;
  ++ui.selectVersion;
  ui.selecting = false;
  ui.loading = true;
  ui.status = "";
  ui.requestId = "";
  ui.deleteChatId = "";
  ui.retry = "";
  renderAssistantChat();
  const results = await Promise.allSettled([api("/api/assistant/chats"), api("/api/assistant/status")]);
  if (assistantUi() !== ui || version !== ui.loadVersion) return;
  const [history, service] = results;
  if (service.status === "fulfilled") {
    ui.enabled = Boolean(service.value.enabled);
  } else {
    ui.enabled = null;
    setAssistantFailure(ui, service.reason, "Could not check the assistant connection. Retry to reconnect.");
    ui.retry = "load";
  }
  ui.loading = false;
  if (history.status !== "fulfilled") {
    setAssistantFailure(ui, history.reason, "Could not load your chats. Retry to reconnect.");
    ui.retry = "load";
    renderAssistantChat();
    return;
  }
  ui.chats = history.value.chats || [];
  ui.maxChats = history.value.max_chats || 10;
  if (ui.chat && !ui.chats.some((chat) => chat.id === ui.chat.id)) ui.chat = null;
  const selected = ui.chat?.id || ui.chats[0]?.id;
  renderAssistantChat();
  if (selected) await selectAssistantChat(selected, { preserveDraft: true });
}

async function newAssistantChat() {
  const ui = assistantUi();
  if (ui.loading || ui.sending || ui.deleting) return;
  saveAssistantDraft();
  ++ui.loadVersion;
  ++ui.selectVersion;
  ui.loading = true;
  ui.creating = true;
  ui.status = "";
  ui.requestId = "";
  ui.deleteChatId = "";
  ui.retry = "";
  renderAssistantChat();
  try {
    const data = await api("/api/assistant/chats", { method: "POST", body: JSON.stringify({}) });
    if (assistantUi() !== ui) return;
    ui.chat = data.chat;
    ui.pendingRiskContext = null; ui.riskDraftKey = ""; ui.riskReview = null;
    ui.chats = data.chats || [];
    ui.maxChats = data.max_chats || ui.maxChats;
    $("assistantPrompt").value = "";
    ui.loading = false;
    ui.creating = false;
    renderAssistantChat();
    $("assistantPrompt").focus();
  } catch (error) {
    if (assistantUi() !== ui) return;
    ui.loading = false;
    ui.creating = false;
    setAssistantFailure(ui, error, "Could not start a new chat. Your current chat is unchanged. Try again.");
    renderAssistantChat();
  }
}

async function askPortfolioAssistant() {
  const ui = assistantUi();
  if (ui.sending || ui.loading || ui.creating || ui.deleting || ui.enabled !== true) return;
  const prompt = $("assistantPrompt").value.trim();
  if (!prompt) {
    ui.status = "Enter a question first.";
    ui.requestId = "";
    renderAssistantChat();
    $("assistantPrompt").focus();
    return;
  }
  ++ui.loadVersion;
  ++ui.selectVersion;
  ui.sending = true;
  ui.pendingPrompt = prompt;
  ui.status = "";
  ui.requestId = "";
  ui.deleteChatId = "";
  ui.retry = "";
  ui.liveProgress?.stop?.();
  ui.liveProgress = window.PortfolioAssistantProgress?.begin({
    poll: requestId => api(`/api/assistant/progress?request_id=${encodeURIComponent(requestId)}`),
    isCurrent: () => assistantUi() === ui && ui.sending,
    onUpdate: () => updateAssistantLiveProgress(ui),
  }) || null;
  renderAssistantChat();
  $("assistantMessages").scrollTop = $("assistantMessages").scrollHeight;
  try {
    const result = await api("/api/assistant/questions", {
      method: "POST", body: JSON.stringify({ prompt, language: state.language, ...(ui.liveProgress?.requestId ? {request_id:ui.liveProgress.requestId} : {}), ...(ui.chat?.id ? { chat_id: ui.chat.id } : {}), ...(ui.pendingRiskContext ? { risk_context: ui.pendingRiskContext } : {}) }),
    });
    if (assistantUi() !== ui) return;
    delete ui.drafts[ui.chat?.id || ui.riskDraftKey || "new"];
    ui.pendingRiskContext = null; ui.riskDraftKey = ""; ui.riskReview = null;
    ui.chat = result.chat;
    ui.chats = result.chats || [];
    ui.maxChats = result.max_chats || ui.maxChats;
    $("assistantPrompt").value = "";
    ui.status = result.support_status === "unsupported" ? "Unsupported request" : "Answer saved in this chat.";
  } catch (error) {
    if (assistantUi() !== ui) return;
    setAssistantFailure(ui, error, "Could not send your question. Your draft is kept. Retry when ready.");
    ui.retry = "send";
  } finally {
    ui.liveProgress?.stop?.();
    if (assistantUi() === ui) {
      ui.sending = false;
      ui.pendingPrompt = "";
      renderAssistantChat();
      $("assistantMessages").scrollTop = $("assistantMessages").scrollHeight;
      if (!$("assistantModal").hidden) $("assistantPrompt").focus();
    }
  }
}

function openAssistantFromLauncher(event) {
  if (event?.isComposing || !$("assistantLauncher").value) return;
  const draft = $("assistantLauncher").value;
  const ui = assistantUi();
  if (ui.sending || ui.deleting) return;
  $("assistantLauncher").value = "";
  $("assistantPrompt").value = [$("assistantPrompt").value, draft].filter(Boolean).join(" ");
  saveAssistantDraft();
  openModal("assistantModal", $("assistantLauncher"));
  requestAnimationFrame(() => {
    $("assistantPrompt").focus();
    $("assistantPrompt").setSelectionRange($("assistantPrompt").value.length, $("assistantPrompt").value.length);
  });
}

async function loadAssistantSettings() {
  const ui = assistantUi();
  const version = ++ui.settingsVersion;
  $("saveAssistantSettings").disabled = true;
  $("assistantSettingsStatus").textContent = t("Loading chat settings…");
  try {
    const data = await api("/api/settings/assistant");
    if (assistantUi() !== ui || version !== ui.settingsVersion) return;
    ui.maxChats = data.max_chats || 10;
    $("assistantMaxChats").value = ui.maxChats;
    $("assistantSettingsStatus").textContent = "";
  } catch {
    if (assistantUi() !== ui || version !== ui.settingsVersion) return;
    $("assistantSettingsStatus").textContent = t("Could not load chat settings. Reopen this section to retry.");
  } finally {
    if (assistantUi() === ui && version === ui.settingsVersion) $("saveAssistantSettings").disabled = false;
  }
}

async function saveAssistantSettings() {
  const ui = assistantUi();
  const maxChats = Number($("assistantMaxChats").value);
  if (!Number.isInteger(maxChats) || maxChats < 1 || maxChats > 100) {
    $("assistantSettingsStatus").textContent = t("Enter a whole number from 1 to 100.");
    return;
  }
  $("saveAssistantSettings").disabled = true;
  $("assistantSettingsStatus").textContent = t("Saving chat settings…");
  try {
    const data = await api("/api/settings/assistant", { method: "PUT", body: JSON.stringify({ max_chats: maxChats }) });
    if (assistantUi() !== ui) return;
    ui.maxChats = data.max_chats;
    ui.chats = data.chats || ui.chats;
    if (ui.chat && !ui.chats.some((chat) => chat.id === ui.chat.id)) {
      ui.chat = null;
      $("assistantPrompt").value = "";
    }
    $("assistantSettingsStatus").textContent = t("Chat settings saved. Older chats beyond the limit have been removed.");
    renderAssistantChat();
  } catch {
    if (assistantUi() !== ui) return;
    $("assistantSettingsStatus").textContent = t("Could not save chat settings. Your saved limit is unchanged. Try again.");
  } finally {
    if (assistantUi() === ui) $("saveAssistantSettings").disabled = false;
  }
}

function loggingSettingsUi() {
  const owner = currentUser()?.id || "";
  if (!state.loggingSettings || state.loggingSettings.owner !== owner) {
    state.loggingSettings = { owner, loading: false, saving: false, status: "", version: 0 };
  }
  return state.loggingSettings;
}

function renderLoggingSettings() {
  if (!$("loggingSettingsStatus")) return;
  const ui = loggingSettingsUi();
  $("loggingSettingsStatus").textContent = t(ui.status);
  const disabled = ui.loading || ui.saving || !canAdmin();
  $("saveLoggingSettings").disabled = disabled;
  $("loggingMaxFiles").disabled = disabled;
  $("loggingMaxSizeMb").disabled = disabled;
}

async function loadLoggingSettings() {
  if (!canAdmin()) return;
  const ui = loggingSettingsUi();
  const version = ++ui.version;
  ui.loading = true;
  ui.status = "Loading logging settings…";
  renderLoggingSettings();
  try {
    const data = await api("/api/settings/logging");
    if (!canAdmin() || loggingSettingsUi() !== ui || version !== ui.version) return;
    $("loggingMaxFiles").value = data.max_files;
    $("loggingMaxSizeMb").value = data.max_size_mb;
    ui.status = "";
  } catch {
    if (!canAdmin() || loggingSettingsUi() !== ui || version !== ui.version) return;
    ui.status = "Could not load logging settings. Reopen this section to retry.";
  } finally {
    if (loggingSettingsUi() === ui && version === ui.version) {
      ui.loading = false;
      renderLoggingSettings();
    }
  }
}

async function saveLoggingSettings() {
  if (!canAdmin()) return;
  const ui = loggingSettingsUi();
  if (ui.loading || ui.saving) return;
  const maxFiles = Number($("loggingMaxFiles").value);
  const maxSizeMb = Number($("loggingMaxSizeMb").value);
  if (!Number.isInteger(maxFiles) || maxFiles < 1 || maxFiles > 100 || !Number.isInteger(maxSizeMb) || maxSizeMb < 1 || maxSizeMb > 1024) {
    ui.status = "Enter whole numbers: 1–100 files and 1–1024 MB.";
    renderLoggingSettings();
    return;
  }
  const version = ++ui.version;
  ui.saving = true;
  ui.status = "Saving logging settings…";
  renderLoggingSettings();
  try {
    const data = await api("/api/settings/logging", { method: "PUT", body: JSON.stringify({ max_files: maxFiles, max_size_mb: maxSizeMb }) });
    if (!canAdmin() || loggingSettingsUi() !== ui || version !== ui.version) return;
    $("loggingMaxFiles").value = data.max_files;
    $("loggingMaxSizeMb").value = data.max_size_mb;
    ui.status = "Logging settings saved for all components.";
  } catch {
    if (!canAdmin() || loggingSettingsUi() !== ui || version !== ui.version) return;
    ui.status = "Could not save logging settings. Your saved limits are unchanged. Try again.";
  } finally {
    if (loggingSettingsUi() === ui && version === ui.version) {
      ui.saving = false;
      renderLoggingSettings();
    }
  }
}

const WRITE_CONTROL_IDS = new Set([
  "addHistoricalPrice",
  "aiEnrichmentStart", "aiEnrichmentStartAll", "aiEnrichmentResume", "aiEnrichmentRetryRatings",
  "refreshSecurityCreditRatings",
  "saveManualCreditRating", "clearManualCreditRating",
  "saveXrayReport", "fetchXrayIssuer", "chooseXrayReportFile",
  "addAlertCondition", "newAlertRule", "addBannerItem", "addPensionPeriod", "addPensionRate", "addPensionScenario",
  "saveAISchedule", "applyBackupSchedule", "attachAccountToMember", "attachEditAccountPerson", "attachLocalAccountPerson",
  "captureHistorySnapshot", "chooseFullRestore", "chooseImportData", "clearAlarms", "clearMatchingAlarms", "accountCashSave", "dashboardEdit",
  "dashboardReset", "importSource", "newEmployeeOptionGrant", "newPensionScenario", "runAlerts",
  "runBackupNow", "runCompanyOutlook", "runCompanyOutlookBacktest", "runDividendEvents", "saveAlarmSettings",
  "saveAlert", "saveApiAccessSettings", "saveBackupSettings", "saveBroker", "saveDetailPrice", "saveDisplaySettings", "saveEditAccount",
  "saveEditFund", "saveEmployeeExercise", "saveEmployeeListing", "saveEmployeeOptionGrant", "saveFamilyMember",
  "saveFund", "saveFundHistory", "saveHistorySnapshot", "saveLocalAccount", "saveManualSecurity",
  "newSecurityTransaction", "saveIndustryClassification", "removeIndustryClassification", "savePositionTransaction", "savePrice", "saveSecurity", "saveTableSettings", "saveUser", "showFundCreate",
  "addSecurityExposureCurrency", "saveSecurityExposure", "removeSecurityExposure", "newFamilyMember", "newBroker", "newManualSecurity",
  "showPensionPeriodEntry", "showPensionRateEntry", "saveAlertDismissalSettings",
]);
const WRITE_DATA_ACTIONS = new Set([
  "data-add-skipped-account", "data-dashboard-move", "data-dashboard-set-view", "data-delete-account",
  "data-delete-alert", "data-delete-broker", "data-delete-company-outlook", "data-delete-employee-option-grant",
  "data-delete-family-member", "data-delete-fund", "data-delete-fund-history", "data-delete-manual-security",
  "data-delete-pension-period", "data-delete-pension-rate", "data-delete-pension-scenario", "data-delete-price",
  "data-delete-security", "data-edit-account", "data-edit-alert", "data-edit-broker", "data-edit-employee-option-grant",
  "data-edit-family-member", "data-edit-fund", "data-edit-fund-history", "data-edit-manual-security",
  "data-edit-pension-scenario", "data-edit-position-transaction", "data-edit-security", "data-evaluate-company-outlook",
  "data-exercise-employee-option", "data-fix-skipped-account", "data-link-employee-listing", "data-remove-alert-condition", "data-add-alert-condition",
  "data-move-banner", "data-remove-banner", "data-run-alert", "data-schedule-pension-scenario", "data-toggle-alert", "data-use-manual-security",
  "data-user-enabled", "data-delete-user",
  "data-remove-exposure-currency",
  "data-edit-manual-credit",
  "data-position-action", "data-dismiss-alert-signal", "data-clear-alarm", "data-update-account-cash",
]);

function currentUser() {
  return state.auth.user;
}

function canAdmin() {
  return currentUser()?.role === "Admin";
}

function canWrite() {
  return ["Admin", "Operator"].includes(currentUser()?.role);
}

function aiSecurityKey(holding = {}) {
  return [holding.symbol, holding.stock_market, holding.currency].map((value) => String(value || "").trim().toUpperCase()).join("|");
}

function aiOutcomeMessage(outcome) {
  const messages = {
    data_found: "Verified data was saved.",
    partial_data: outcome?.ratings_only ? "Supported agency facts were saved. Missing agency information remains Unknown." : "Some data was found; other fields remain unavailable.",
    data_unavailable: outcome?.ratings_only ? "No supported rating evidence was verified. Unknown does not mean Unrated. Use Add manually in the security overview to record your own information." : "Reliable data could not be found. You can enter it in Prices or security settings.",
    ai_unavailable: "AI research is unavailable. Check the AI configuration or try again later.",
    ai_disabled: "AI is disabled. An administrator must enable it before research can start.",
    ai_bridge_missing: "The host AI bridge is not running. An administrator must start it, then start a new request.",
    ai_bridge_unavailable: "The app cannot connect to the host AI bridge. An administrator must restore the connection, then start a new request.",
    ai_provider_unavailable: "The AI service could not complete this check. Saved results are retained; retry the remaining checks. If the failure repeats, ask an administrator to inspect the AI service.",
    ai_provider_timeout: "The AI check timed out. Saved results are retained; retry the remaining checks.",
    ai_provider_busy: "The AI service is busy. Saved results are retained; retry the remaining checks shortly.",
    request_limit: "The request limit was reached. This security may need a new request.",
    provider_unavailable: "The data source is unavailable. Try again later or enter verified data manually.",
    source_read_failed: "Search found source pages, but they could not be read. Try again later; saved data is retained.",
    source_identity_unavailable: "The retrieved pages did not identify this exact security. Saved data is retained.",
    provider_timeout: "The source check took longer than expected. Saved data is retained; use Refresh or try again later.",
    bond_reference_only: "API bond reference data is available. Portfolio valuation still requires a defined quantity/face-value convention.",
    research_unavailable: "Internet research is unavailable. Configure the search service and try again.",
    search_not_configured: "The selected search service requires configuration. Choose automatic search or configure its key.",
    search_blocked: "The search service temporarily blocked this request. Try again later or choose another search provider.",
    api_price_ready: "Verified API prices are ready to save.",
    already_available: "Another update already supplied this price. Your saved price was kept.",
    api_managed: "Prices use automatic API updates. Company credit ratings are researched separately from public sources.",
    api_not_configured: "Price-provider setup or access is required for prices. Public-source company rating research is independent of this price route.",
    configuration_required: "Price-provider setup or access is required for prices. Public-source company rating research is independent of this price route.",
    api_unavailable: "The API update is unavailable. Use dashboard Refresh to retry; this security stays on its API route.",
    evidence_rejected: "The source did not provide enough verified information.",
    research_incomplete: "Sources were found, but this security was not fully checked before the request ended.",
    proposal_invalid: "The AI response could not be verified. Saved data is retained; start a new request to retry.",
    reader_not_configured: "The page reader needs configuration. Saved data is retained.",
    invalid_source: "The selected source is unavailable for this request. Saved data is retained.",
    source_limit: "The source limit was reached. Start another request to continue.",
    source_section_not_found: "The requested report section was not found. Saved data is retained.",
    invalid_request: "The research request could not be completed. Saved data is retained.",
    search_failed: "The search service could not complete this search. Try again later.",
    not_processed: "This security was not checked in this request.",
    not_open: "This security is no longer eligible for this request.",
    authentication_expired: "Sign in again before continuing AI research.",
    job_failed: "AI research could not finish. Saved data is retained.",
    nothing_missing: outcome?.ratings_only ? "No eligible company securities are available for rating research in the selected scope." : "No supported market-data gaps or company rating checks are available in the selected scope.",
  };
  return t(messages[outcome?.code] || (outcome?.status === "updated" ? messages.data_found : outcome?.status === "partial" ? messages.partial_data : messages.data_unavailable));
}

function aiOutcomeFor(item) {
  if (item.api_data_route && item.api_data_route.owner !== "ai") return undefined;
  const key = aiSecurityKey(item.holding);
  return state.aiEnrichment.outcomes.find((outcome) => aiSecurityKey(outcome) === key);
}

function aiOutcomeTooltip(outcome) {
  const labels = { prices: "Recent dated price / price history", price_history: "Price history",
    profile: "Security name / industry", fundamentals: "Annual financial reports",
    dividends: "Dividend history", reference: "Instrument reference information" };
  const fields = (values, missing = false) => {
    if (!Array.isArray(values)) return [t("Field details were not recorded.")];
    if (!values.length) return [t("None")];
    return [...new Set(values)].flatMap((field) => {
      if (missing && field === "profile" && (outcome.needs_name || outcome.needs_industry)) {
        return [outcome.needs_name && t("Security name"), outcome.needs_industry && t("Industry")].filter(Boolean);
      }
      return [t(labels[field] || "Other requested information")];
    }).map((label) => `• ${label}`);
  };
  return [aiOutcomeMessage(outcome), "", t("Available fields"), ...fields(outcome.available_fields),
    "", t("Still missing"), ...fields(outcome.missing_fields, true)].join("\n");
}

function resetAIEnrichment() {
  const ui = state.aiEnrichment;
  clearTimeout(ui.timer);
  state.aiEnrichment = { job: null, outcomes: [], pending: false, resume: false, ratingsOnly: false, message: "", timer: null, polls: 0 };
  window.AIResearchTargets?.reset();
  window.AIResearchSchedules?.reset();
  renderAIEnrichment();
}

function renderAIEnrichmentRecovery() {
  const retry = $("aiEnrichmentRetryRatings"), ui = state.aiEnrichment, job = ui.job;
  if (!retry) return;
  const unfinished = [job, job?.credit_ratings, job?.risk_inputs, job?.country_ratings].some((panel) =>
    (panel?.outcomes || []).some((outcome) => ["pending", "not_attempted"].includes(outcome.status))
    || Number(panel?.summary?.not_attempted) > 0
    || (Number(panel?.progress?.total) > Number(panel?.progress?.completed)));
  retry.hidden = !job?.request_id || job.status !== "failed" || !unfinished || ui.pending || ui.resume;
  retry.disabled = !canWrite() || ui.pending || ui.resume || state.auth.forcedPasswordChange || Boolean(currentUser()?.must_change_password);
  retry.textContent = t(job?.ratings_only ? "Retry remaining rating checks" : "Retry remaining checks");
  retry.setAttribute("aria-describedby", "aiEnrichmentStatus aiEnrichmentCounts");
}

function isAIEnrichmentRequestExpired(error) {
  return error?.status === 404 && [error.code, error.message].includes("enrichment_request_not_found");
}

function expireAIEnrichmentRequest(ui) {
  ui.version = (ui.version || 0) + 1;
  clearTimeout(ui.timer);
  ui.timer = null;
  ui.job = null;
  ui.pending = false;
  ui.resume = false;
  ui.polls = 0;
  ui.message = "The previous AI request is no longer available. Saved results are retained; start a new request.";
  renderAIEnrichment();
}

function renderAIEnrichment() {
  const opener = $("enrichMissingData"), button = $("aiEnrichmentStart");
  if (!button || !opener) return;
  const ui = state.aiEnrichment;
  const ratingsOnly = Boolean(ui.ratingsOnly);
  const mode = $("aiEnrichmentRatingsOnly");
  mode.checked = ratingsOnly;
  mode.disabled = !canWrite() || ui.pending || ui.resume || state.auth.forcedPasswordChange || Boolean(currentUser()?.must_change_password);
  const bondScope = $("aiEnrichmentBondScope");
  const bonds = [...new Map(state.allPortfolioItems.filter((item) => isBondHolding(item.holding))
    .map((item) => [aiSecurityKey(item.holding), item])).values()];
  const apiBonds = bonds.filter((item) => item.api_data_route?.owner === "api");
  bondScope.hidden = ratingsOnly || !bonds.length;
  bondScope.innerHTML = bonds.length ? `${esc(t("Open bond securities: {total}. These results are not the full holdings list.").replace("{total}", fmt(bonds.length, 0)))}${apiBonds.length ? ` ${esc(t("These bonds keep their API price route and remain in Holdings; eligible company ratings are researched separately:"))} ${apiBonds.map((item) => `<bdi dir="auto">${esc(item.holding.symbol)}</bdi>`).join(", ")}` : ""}` : "";
  $("aiEnrichmentFooterNote").textContent = t(ui.pending || ui.resume
    ? "You can close this window while research continues. Reopen it from Portfolio to see progress."
    : "You can close this window. Reopen it from Portfolio to view results or start a new request.");
  opener.disabled = !currentUser();
  opener.textContent = t("Find missing data with AI");
  opener.classList.toggle("is-running", ui.pending);
  opener.title = t(ui.pending ? "AI research is running. Open to see progress." : "Open AI research and saved results.");
  const disabled = !canWrite() || ui.pending || state.auth.forcedPasswordChange || Boolean(currentUser()?.must_change_password);
  for (const [id, label] of [["aiEnrichmentStart", "Search open positions"], ["aiEnrichmentStartAll", "Search open and closed positions"]]) {
    const control = $(id);
    control.disabled = disabled || ui.resume;
    control.textContent = t(label);
  }
  const resumeButton = $("aiEnrichmentResume");
  resumeButton.hidden = !ui.resume;
  resumeButton.disabled = disabled;
  resumeButton.textContent = t("Check AI progress");
  const permission = t("AI data updates require Admin or Operator permission.");
  button.title = canWrite() ? t(ratingsOnly ? "Research only company credit ratings in the selected scope, including API-priced stocks. Skip price and profile work." : "Choose open positions or open and closed positions. Company ratings include API-priced stocks; missing market data keeps its existing route.") : permission;
  $("aiEnrichmentStartAll").title = button.title;
  $("aiEnrichmentAction").title = button.title;
  $("aiEnrichmentAction").tabIndex = canWrite() ? -1 : 0;
  $("aiEnrichmentAction").setAttribute("aria-label", button.title);
  const status = $("aiEnrichmentStatus");
  const ratingWork = Boolean(ui.job?.credit_ratings && (Number(ui.job.credit_ratings.summary?.total_candidates) > 0 || ui.job.credit_ratings.outcomes?.length));
  const riskWork = Boolean(ui.job?.risk_inputs && (Number(ui.job.risk_inputs.progress?.total) > 0 || ui.job.risk_inputs.outcomes?.length));
  const countryWork = Boolean(ui.job?.country_ratings && (Number(ui.job.country_ratings.progress?.total) > 0 || ui.job.country_ratings.outcomes?.length));
  const nothingMissing = ui.job?.code === "nothing_missing" && !ratingWork && !riskWork && !countryWork;
  let message = ui.message ? t(ui.message) : (!canWrite() && currentUser() ? permission : "");
  if (ui.pending) message = t("Researching eligible holdings. You can keep using the dashboard.");
  else if (!message && ui.job) {
    message = nothingMissing ? aiOutcomeMessage(ui.job) : "";
    if (ui.job.status === "failed") message = aiOutcomeMessage(ui.job);
    else if (ui.job.status === "completed" && ui.job.risk_inputs && (ui.job.data_types?.includes("risk_inputs") || riskWork)) message = window.AIResearchTargets?.completionText(ui.job.risk_inputs) || "";
  }
  if (status.textContent !== message) status.textContent = message;
  status.hidden = !message;
  const stage = ui.pending && ui.job?.status === "failed" ? "queued" : ui.job?.progress?.stage || (ui.pending ? "queued" : ui.job?.status === "failed" ? "failed" : ui.job ? "completed" : "ready");
  const phases = { ready: "Ready to research", queued: "Waiting to start", checking_apis: "Checking AI eligibility", researching: "Researching remaining gaps", researching_market_data: "Researching missing market data", researching_ratings: "Researching public-source company ratings", researching_risk_inputs: "Researching risk inputs", researching_country_ratings: "Researching public-source country ratings", saving: "Saving verified results", completed: "Research finished", failed: "Research stopped" };
  const phaseText = t(ui.resume ? "Progress check needed" : nothingMissing ? "No AI research needed" : phases[stage] || "Research in progress");
  if ($("aiEnrichmentPhase").textContent !== phaseText) $("aiEnrichmentPhase").textContent = phaseText;
  const phaseProgress = (stage === "researching_ratings" || ratingsOnly) && ui.job?.credit_ratings ? ui.job.credit_ratings.progress
    : stage === "researching_risk_inputs" && ui.job?.risk_inputs ? ui.job.risk_inputs.progress
    : stage === "researching_country_ratings" && ui.job?.country_ratings ? ui.job.country_ratings.progress : ui.job?.progress;
  const completed = Number(phaseProgress?.completed), total = Number(phaseProgress?.total);
  const knownProgress = Number.isFinite(completed) && completed >= 0 && Number.isFinite(total) && total > 0;
  const progress = $("aiEnrichmentProgress");
  progress.hidden = !ui.pending && !knownProgress;
  if (knownProgress) { progress.max = total; progress.value = Math.min(completed, total); }
  else { progress.removeAttribute("value"); progress.removeAttribute("max"); }
  $("aiEnrichmentCounts").hidden = !knownProgress;
  const countText = knownProgress ? t(stage === "researching_country_ratings" ? "Country checks: {completed} of {total}" : "Checked {completed} of {total} securities in this phase").replace("{completed}", fmt(completed, 0)).replace("{total}", fmt(total, 0)) : "";
  if ($("aiEnrichmentCounts").textContent !== countText) $("aiEnrichmentCounts").textContent = countText;
  if (countText) progress.setAttribute("aria-valuetext", countText); else progress.removeAttribute("aria-valuetext");
  const current = ui.pending ? (phaseProgress?.current_securities || (phaseProgress?.current_security ? [phaseProgress.current_security] : [])) : [];
  $("aiEnrichmentCurrent").hidden = !current.length;
  const currentText = current.map(item => [item.symbol, item.stock_market, item.currency].filter(Boolean).join(" · ")).join(" / ");
  if ($("aiEnrichmentCurrentSecurity").textContent !== currentText) $("aiEnrichmentCurrentSecurity").textContent = currentText;
  const summary = ui.job?.summary;
  const marketSelected = !ui.job?.data_types || ui.job.data_types.some(type => ["prices", "profile"].includes(type));
  $("aiEnrichmentSummary").hidden = ratingsOnly || !marketSelected || !summary || ui.pending || ui.job?.code === "nothing_missing";
  if ($("aiEnrichmentMarketTitle")) $("aiEnrichmentMarketTitle").hidden = ratingsOnly || !marketSelected || !summary || ui.pending || !ui.job?.credit_ratings;
  $("aiEnrichmentSummary").innerHTML = summary ? [[summary.updated || 0, "Updated"], [summary.partial || 0, "Partial results"], [(summary.unavailable || 0) + (summary.not_attempted || 0), "Unavailable or not checked"]].map(([count, label]) => `<div><strong>${esc(fmt(count, 0))}</strong><span>${esc(t(label))}</span></div>`).join("") : "";
  const displayedOutcomes = (ui.job ? ui.job.outcomes || [] : ui.pending ? [] : ui.outcomes).filter((outcome) => {
    if (ratingsOnly) return false;
    const item = state.allPortfolioItems.find((entry) => aiSecurityKey(entry.holding) === aiSecurityKey(outcome));
    if (item?.api_data_route) return item.api_data_route.owner === "ai";
    return Boolean(ui.job);
  });
  $("aiEnrichmentDetails").hidden = !displayedOutcomes.length;
  $("aiEnrichmentResultsTitle").textContent = t(ui.job?.credit_ratings ? "Market-data results by security" : ui.job ? "Results by security" : "Latest saved results");
  $("aiEnrichmentEmpty").hidden = ratingsOnly || Boolean(displayedOutcomes.length) || nothingMissing || ratingWork || riskWork || countryWork;
  $("aiEnrichmentEmpty").textContent = t(ui.pending ? "Results will appear as checks finish." : "No AI research results yet.");
  const results = $("aiEnrichmentResults");
  const resultHtml = displayedOutcomes.map((outcome) => {
    const statusLabel = t({ updated: "Updated", partial: "Partial results", unavailable: "Unavailable", not_attempted: "Not checked" }[outcome.status] || "Unavailable");
    const tone = outcome.status === "updated" ? "ok" : outcome.status === "partial" ? "partial" : "neutral";
    const identity = [outcome.symbol, outcome.stock_market, outcome.currency].filter(Boolean).join(" · ");
    const accessibleLabel = `${t("Research result details")}: ${identity} · ${statusLabel}`;
    return `<li><div class="ai-enrichment-result-heading"><bdi dir="auto">${esc(identity)}</bdi><button type="button" class="badge ai-outcome-details ${tone}" data-explanation="${esc(aiOutcomeTooltip(outcome))}" aria-describedby="riskBadgeExplanation" aria-label="${esc(accessibleLabel)}">${esc(statusLabel)} ⓘ</button></div><p>${esc(aiOutcomeMessage(outcome))}</p></li>`;
  }).join("");
  if (results.innerHTML !== resultHtml) {
    const scrollTop = results.scrollTop;
    results.innerHTML = resultHtml;
    results.scrollTop = scrollTop;
  }
  document.querySelectorAll("[data-ai-gap-key]").forEach((node) => {
    const item = state.allPortfolioItems.find((entry) => aiSecurityKey(entry.holding) === node.dataset.aiGapKey);
    if (item) node.title = dataGapTooltip(item);
  });
  if (typeof renderAIEnrichmentCreditRatings === "function") renderAIEnrichmentCreditRatings();
  renderAIEnrichmentRecovery();
  window.AIResearchTargets?.render();
}

function openAIEnrichment() {
  if (!currentUser() || currentUser().must_change_password) return;
  const mobile = window.matchMedia("(max-width: 760px)").matches;
  openModal("aiEnrichmentModal", mobile ? $("navigationToggle") : $("enrichMissingData"));
  // Focus before asynchronous status rendering; a delayed initial focus must
  // not take the keyboard away from a user already changing a data target.
  $("aiEnrichmentTitle").focus({ preventScroll: true });
  document.querySelectorAll(".nav-menu[open]").forEach((menu) => { menu.open = false; });
  setMobileNavigation(false);
  renderAIEnrichment();
  if (window.ScheduleEditor) {
    if (window.AIResearchSchedules) AIResearchSchedules.open();
    else loadAISchedule({ preserveDraft: true });
    window.AIResearchTargets?.open();
    if (!state.aiEnrichment.pending) loadAIEnrichmentStatus().catch(() => {});
  }
}

function acceptAIEnrichmentJob(job) {
  const ui = state.aiEnrichment;
  ui.job = job;
  if (typeof job.ratings_only === "boolean") ui.ratingsOnly = job.ratings_only;
  if (Array.isArray(job.outcomes)) {
    const outcomes = new Map(ui.outcomes.map((outcome) => [aiSecurityKey(outcome), outcome]));
    job.outcomes.forEach((outcome) => outcomes.set(aiSecurityKey(outcome), outcome));
    ui.outcomes = [...outcomes.values()];
  }
  ui.pending = ["queued", "running"].includes(job.status);
  ui.resume = false;
  ui.message = "";
  renderAIEnrichment();
  if (!ui.pending) {
    (job.outcomes || []).forEach((outcome) => {
      const log = outcome.status === "updated" ? appLog : appWarn;
      log("security.ai_enrichment.result", { symbol: outcome.symbol, stock_market: outcome.stock_market, currency: outcome.currency, status: outcome.status, code: outcome.code });
    });
    if (job.portfolio_refresh_required && ui.refreshedJob !== job.request_id) {
      ui.refreshedJob = job.request_id;
      loadPortfolio().then(() => {
        if (typeof refreshAIEnrichmentCreditRatings === "function") refreshAIEnrichmentCreditRatings(job, ui, { table: false });
      }).catch(() => {
        if (state.aiEnrichment !== ui) return;
        ui.message = "Verified data was saved. Use Refresh to reload the displayed portfolio.";
        renderAIEnrichment();
        if (typeof refreshAIEnrichmentCreditRatings === "function") refreshAIEnrichmentCreditRatings(job, ui);
      });
    } else if (typeof refreshAIEnrichmentCreditRatings === "function") refreshAIEnrichmentCreditRatings(job, ui);
  }
}

function scheduleAIEnrichmentPoll() {
  const ui = state.aiEnrichment;
  const version = ui.version;
  clearTimeout(ui.timer);
  if (!ui.pending) return;
  if (ui.polls >= 120) {
    ui.pending = false;
    ui.resume = true;
    ui.message = "AI research is taking longer. Check AI progress to read the same request.";
    renderAIEnrichment();
    return;
  }
  ui.timer = setTimeout(async () => {
    if (state.aiEnrichment !== ui || ui.version !== version || !currentUser()) return;
    ui.polls += 1;
    try {
      const job = await api(`/api/securities/enrichment/ai/${encodeURIComponent(ui.job.request_id)}`);
      if (state.aiEnrichment !== ui || ui.version !== version) return;
      acceptAIEnrichmentJob(job);
      scheduleAIEnrichmentPoll();
    } catch (error) {
      if (state.aiEnrichment !== ui || ui.version !== version) return;
      if (isAIEnrichmentRequestExpired(error)) {
        expireAIEnrichmentRequest(ui);
        return;
      }
      ui.pending = false;
      ui.resume = true;
      ui.message = "AI progress could not be loaded. Check AI progress to retry the same request.";
      renderAIEnrichment();
    }
  }, 3000);
}

async function loadAIEnrichmentStatus() {
  const ui = state.aiEnrichment;
  const version = ui.version;
  const data = await api("/api/securities/enrichment/status");
  if (state.aiEnrichment !== ui || ui.version !== version) return;
  if (!data.active_job && !data.last_job && (ui.pending || ui.resume || ["failed", "queued", "running"].includes(ui.job?.status))) {
    if (data.items?.length) ui.outcomes = data.items;
    expireAIEnrichmentRequest(ui);
    return;
  }
  ui.outcomes = data.items || [];
  if (data.active_job) {
    acceptAIEnrichmentJob(data.active_job);
    scheduleAIEnrichmentPoll();
  } else if (data.last_job) acceptAIEnrichmentJob(data.last_job);
  else renderAIEnrichment();
}

async function requestAIEnrichment(positionScope = "open", { resumeRequestId = "" } = {}) {
  const ui = state.aiEnrichment;
  if (!canWrite() || ui.pending || state.auth.forcedPasswordChange || currentUser()?.must_change_password) return;
  const resumeJob = resumeRequestId && !ui.resume ? ui.job : null;
  if (resumeJob && resumeJob.request_id !== resumeRequestId) return;
  const ratingsOnly = resumeJob ? Boolean(resumeJob.ratings_only) : Boolean(ui.ratingsOnly);
  ui.ratingsOnly = ratingsOnly;
  ui.version = (ui.version || 0) + 1;
  const version = ui.version;
  clearTimeout(ui.timer);
  ui.pending = true;
  ui.message = "";
  ui.polls = 0;
  renderAIEnrichment();
  try {
    if (ui.resume) {
      if (ui.job?.request_id) {
        const job = await api(`/api/securities/enrichment/ai/${encodeURIComponent(ui.job.request_id)}`);
        if (state.aiEnrichment !== ui || ui.version !== version) return;
        acceptAIEnrichmentJob(job);
      } else {
        await loadAIEnrichmentStatus();
        if (state.aiEnrichment !== ui || ui.version !== version) return;
        if (!ui.job && ui.pending) {
          ui.pending = false;
          ui.resume = false;
          ui.message = "No active AI request was found. Start a new request when ready.";
          renderAIEnrichment();
        }
      }
    } else {
      const targetOptions = window.AIResearchTargets?.requestOptions(resumeJob) || {};
      if (resumeJob) {
        delete ui.refreshedJob;
        delete ui.refreshedRatingsJob;
      } else ui.job = null;
      const job = await api("/api/securities/enrichment/ai", { method: "POST", body: JSON.stringify({ position_scope: resumeJob?.position_scope || positionScope, ratings_only: targetOptions.data_types ? targetOptions.data_types.length === 1 && targetOptions.data_types[0] === "company_ratings" : ratingsOnly, ...targetOptions, ...(resumeJob?.risk_mode && resumeJob.risk_mode !== "api_then_ai" ? { risk_mode: resumeJob.risk_mode } : {}), ...(Array.isArray(resumeJob?.security_keys) ? { security_keys: resumeJob.security_keys } : {}), ...(resumeRequestId ? { resume_request_id: resumeRequestId } : {}) }) });
      if (state.aiEnrichment !== ui || ui.version !== version) return;
      acceptAIEnrichmentJob(job);
    }
    scheduleAIEnrichmentPoll();
  } catch (error) {
    if (state.aiEnrichment !== ui || ui.version !== version) return;
    if (isAIEnrichmentRequestExpired(error)) {
      expireAIEnrichmentRequest(ui);
      return;
    }
    ui.pending = false;
    ui.resume = true;
    ui.message = "AI progress could not be loaded. Check AI progress to retry the same request.";
    appWarn("security.ai_enrichment.interrupted", { code: error.code || "request_interrupted" });
    renderAIEnrichment();
  }
}

function authRequestHeaders(headers = {}) {
  return state.auth.csrfToken ? { ...headers, "X-CSRF-Token": state.auth.csrfToken } : { ...headers };
}

function isWriteControl(button) {
  if (!(button instanceof HTMLButtonElement)) return false;
  if (WRITE_CONTROL_IDS.has(button.id)) return true;
  return [...button.attributes].some((attribute) => WRITE_DATA_ACTIONS.has(attribute.name));
}

function applyRolePermissions(root = document) {
  const readOnly = currentUser()?.role === "Viewer";
  document.body.dataset.accessRole = currentUser()?.role || "anonymous";
  document.querySelectorAll("button[data-admin-only]").forEach((control) => { control.hidden = !canAdmin(); });
  const notice = $("readOnlyNotice");
  if (notice) notice.hidden = !readOnly;
  const buttons = [];
  if (root instanceof HTMLButtonElement) buttons.push(root);
  if (root.querySelectorAll) buttons.push(...root.querySelectorAll("button"));
  buttons.filter(isWriteControl).forEach((button) => {
    if (readOnly && !button.disabled) {
      button.disabled = true;
      button.dataset.roleDisabled = "true";
      button.classList.add("role-write-disabled");
      button.setAttribute("aria-disabled", "true");
      button.title = optionLabel("Viewer access is read-only");
    } else if (!readOnly && button.dataset.roleDisabled === "true") {
      button.disabled = false;
      delete button.dataset.roleDisabled;
      button.classList.remove("role-write-disabled");
      button.removeAttribute("aria-disabled");
      button.removeAttribute("title");
    }
  });
}

const rolePermissionObserver = new MutationObserver((mutations) => {
  mutations.forEach((mutation) => mutation.addedNodes.forEach((node) => {
    if (node instanceof HTMLElement) applyRolePermissions(node);
  }));
});
rolePermissionObserver.observe(document.body, { childList: true, subtree: true });

function setAppAuthenticationLock(locked) {
  const shell = $("appShell");
  if (!shell) return;
  shell.inert = Boolean(locked);
  shell.setAttribute("aria-hidden", String(Boolean(locked)));
}

function renderCurrentUser() {
  const user = currentUser();
  const name = [user?.first_name, user?.last_name].filter(Boolean).join(" ") || user?.username || "";
  if ($("currentUserName")) {
    $("currentUserName").textContent = name;
    $("currentUserName").title = name;
  }
  if ($("currentUserRole")) $("currentUserRole").textContent = user ? optionLabel(user.role) : "";
  applyRolePermissions();
  renderAIEnrichment();
  renderPriceEntryState();
  if (typeof renderSecurityCreditRatings === "function" && state.securityDetail) renderSecurityCreditRatings();
  if (typeof renderSovereignCreditRatings === "function") renderSovereignCreditRatings();
  if (typeof renderHoldingsCreditRatings === "function") renderHoldingsCreditRatings();
  renderAssistantChat();
}

function setAuthenticatedSession(payload) {
  if (state.auth.user?.id !== payload?.user?.id) {
    if (typeof resetPortfolioCard === "function") resetPortfolioCard();
    clearMacroResearch();
    resetMacroMonitorSession();
    resetPriceEntry();
    if (typeof resetTransactionEntry === "function") resetTransactionEntry();
    resetAIEnrichment();
    state.alarmClearPending = false;
    state.alarmClearMessage = null;
    clearBrokerForm();
    if (typeof resetTradePlannerViews === "function") resetTradePlannerViews();
    if (typeof resetTradeSimulator === "function") resetTradeSimulator();
    if (typeof resetRiskScenarios === "function") resetRiskScenarios();
    if (typeof resetHoldingsSort === "function") resetHoldingsSort();
    if (typeof resetTransactionFilters === "function") resetTransactionFilters();
    if (typeof resetAISchedules === "function") resetAISchedules();
    if (typeof resetCorrelation === "function") resetCorrelation();
    if (typeof resetBenchmarkComparison === "function") resetBenchmarkComparison();
    if (typeof resetTradingJournal === "function") resetTradingJournal();
    if (typeof resetAccountLoans === "function") resetAccountLoans();
    if (typeof resetCreditExpenses === "function") resetCreditExpenses();
    if (typeof resetOptimization === "function") resetOptimization();
    if (typeof resetVar === "function") resetVar();
    if (typeof resetHeatmap === "function") resetHeatmap();
    if (typeof resetXray === "function") resetXray();
    if (typeof resetDividendCalendar === "function") resetDividendCalendar();
    resetCompanyOutlookHistoryUi();
  }
  state.auth.user = payload?.user || null;
  state.auth.csrfToken = String(payload?.csrf_token || "");
  state.auth.forcedPasswordChange = Boolean(payload?.user?.must_change_password);
  renderCurrentUser();
  ensureHierarchicalNav();
  bindNavAccordion();
}

function showLogin(message = "") {
  if (typeof resetCreditExpenses === "function") resetCreditExpenses();
  if (typeof resetPortfolioCard === "function") resetPortfolioCard();
  resetMacroMonitorSession();
  clearMacroResearch();
  if (typeof resetAccountLoans === "function") resetAccountLoans();
  resetPriceEntry();
  resetAIEnrichment();
  clearBrokerForm();
  if (typeof resetVar === "function") resetVar();
  if (typeof resetHeatmap === "function") resetHeatmap();
  if (typeof resetOptimization === "function") resetOptimization();
  if (typeof resetTradingJournal === "function") resetTradingJournal();
  if (typeof resetBenchmarkComparison === "function") resetBenchmarkComparison();
  if (typeof resetDividendCalendar === "function") resetDividendCalendar();
  if (typeof resetXray === "function") resetXray();
  if (typeof resetCorrelation === "function") resetCorrelation();
  resetCompanyOutlookHistoryUi();
  if (typeof resetTradePlannerViews === "function") resetTradePlannerViews();
  if (typeof resetTradeSimulator === "function") resetTradeSimulator();
  if (typeof resetRiskScenarios === "function") resetRiskScenarios();
  if (typeof resetHoldingsSort === "function") resetHoldingsSort();
  if (typeof resetTransactionFilters === "function") resetTransactionFilters();
    if (typeof resetAISchedules === "function") resetAISchedules();
  if (typeof resetTransactionEntry === "function") resetTransactionEntry();
  state.portfolioRefreshPending = false;
  state.alarmClearPending = false;
  state.alarmClearMessage = null;
  state.alertDismissPending = [];
  state.portfolioLoadVersion = (state.portfolioLoadVersion || 0) + 1;
  stopPortfolioUpdates();
  state.auth = { user: null, csrfToken: "", forcedPasswordChange: false };
  state.authenticatedAppStarted = false;
  if (typeof resetRiskHistory === "function") resetRiskHistory();
  document.querySelectorAll(".modal").forEach((modal) => { modal.hidden = true; });
  setAppAuthenticationLock(true);
  $("authOverlay").hidden = false;
  $("loginForm").hidden = false;
  $("passwordChangeForm").hidden = true;
  $("loginPassword").value = "";
  $("loginStatus").textContent = message;
  renderCurrentUser();
  ensureHierarchicalNav();
  bindNavAccordion();
  requestAnimationFrame(() => $("loginUsername")?.focus());
}

let passwordChangeReturnFocus = null;

function showPasswordChange({ forced = false } = {}) {
  state.auth.forcedPasswordChange = forced || Boolean(currentUser()?.must_change_password);
  passwordChangeReturnFocus = state.auth.forcedPasswordChange ? null : document.activeElement;
  setAppAuthenticationLock(true);
  $("authOverlay").hidden = false;
  $("loginForm").hidden = true;
  $("passwordChangeForm").hidden = false;
  $("cancelPasswordChange").hidden = state.auth.forcedPasswordChange;
  $("passwordChangeDescription").textContent = state.auth.forcedPasswordChange
    ? optionLabel("You must replace the temporary password before continuing.")
    : optionLabel("Enter the current password, then choose a new one.");
  $("currentPassword").value = "";
  $("newPassword").value = "";
  $("confirmPassword").value = "";
  $("passwordChangeStatus").textContent = "";
  requestAnimationFrame(() => $("currentPassword")?.focus());
}

function hideAuthOverlay() {
  $("authOverlay").hidden = true;
  setAppAuthenticationLock(false);
  const returnFocus = passwordChangeReturnFocus;
  passwordChangeReturnFocus = null;
  if (returnFocus?.isConnected) requestAnimationFrame(() => returnFocus.focus());
}

async function authResponse(response) {
  if (response.ok) return response.json();
  let message = `${response.status} ${response.statusText}`;
  try {
    const data = await response.json();
    message = data.detail?.message || data.detail || message;
  } catch {
    // Keep status text for non-JSON failures.
  }
  throw new Error(message);
}

async function restoreAuthSession() {
  const response = await fetch("/api/auth/session", { headers: { Accept: "application/json" } });
  if (response.status === 401) {
    showLogin();
    return false;
  }
  const payload = await authResponse(response);
  setAuthenticatedSession(payload);
  if (payload.user?.must_change_password) {
    showPasswordChange({ forced: true });
    return false;
  }
  hideAuthOverlay();
  return true;
}

const REMEMBER_USERNAME_KEY = "portfolioAnalyzer.rememberedUsername";

function restoreRememberedUsername() {
  try {
    const username = localStorage.getItem(REMEMBER_USERNAME_KEY);
    $("loginRemember").checked = Boolean(username);
    if (username && !$("loginUsername").value) $("loginUsername").value = username;
  } catch {
    // Browser storage may be disabled; signing in still works.
  }
}

function saveRememberedUsername(username, remember) {
  try {
    if (remember) localStorage.setItem(REMEMBER_USERNAME_KEY, username);
    else localStorage.removeItem(REMEMBER_USERNAME_KEY);
  } catch {
    // A persistent cookie can work even when local storage is unavailable.
  }
}

async function signIn() {
  const button = $("loginButton");
  button.disabled = true;
  $("loginStatus").textContent = optionLabel("Signing in");
  try {
    const username = $("loginUsername").value.trim();
    const remember = $("loginRemember").checked;
    const response = await fetch("/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password: $("loginPassword").value, remember_me: remember }),
    });
    const payload = await authResponse(response);
    saveRememberedUsername(payload.user.username, remember);
    setAuthenticatedSession(payload);
    $("loginPassword").value = "";
    if (payload.user?.must_change_password) {
      showPasswordChange({ forced: true });
      return;
    }
    hideAuthOverlay();
    await startAuthenticatedApp();
  } finally {
    button.disabled = false;
  }
}

async function submitPasswordChange() {
  const newPassword = $("newPassword").value;
  if (newPassword !== $("confirmPassword").value) throw new Error(optionLabel("New password and confirmation do not match"));
  const button = $("changePasswordSubmit");
  button.disabled = true;
  $("passwordChangeStatus").textContent = optionLabel("Saving new password");
  try {
    const payload = await api("/api/auth/change-password", {
      method: "POST",
      body: JSON.stringify({
        current_password: $("currentPassword").value,
        new_password: newPassword,
        confirm_password: $("confirmPassword").value,
      }),
    });
    setAuthenticatedSession(payload);
    hideAuthOverlay();
    await startAuthenticatedApp();
  } finally {
    button.disabled = false;
  }
}

async function signOut() {
  await api("/api/auth/logout", { method: "POST", body: "{}" });
  window.location.reload();
}

let loadingRequests = 0;
let clientStateSyncTimer = null;

function setLoading(active, detail = "") {
  const overlay = $("loadingOverlay");
  const loadingDetailText = detail || t("readingCachedAnalytics");
  if (active && loadingRequests === 0) {
    appLog("loading.start", { detail: loadingDetailText });
  }
  loadingRequests = Math.max(0, loadingRequests + (active ? 1 : -1));
  if (overlay) overlay.hidden = true;
  document.body.classList.remove("is-loading-portfolio");
  if ($("loadingTitle")) $("loadingTitle").textContent = t("loadingPortfolio");
  if ($("loadingDetail")) $("loadingDetail").textContent = loadingDetailText;
  $("refresh")?.classList.toggle("is-loading", loadingRequests > 0);
  if (loadingRequests === 0) appLog("loading.end");
}

function esc(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({
    "&": "&amp;",
    "<": "&lt;",
    ">": "&gt;",
    "\"": "&quot;",
    "'": "&#39;",
  })[char]);
}

function parseDateInput(value) {
  const text = String(value || "").trim();
  if (!text) return "";
  const iso = text.match(/^(\d{4})-(\d{2})-(\d{2})$/);
  if (iso) return validIsoDate(text) ? text : "";
  const display = text.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
  if (!display) return "";
  const day = display[1].padStart(2, "0");
  const month = display[2].padStart(2, "0");
  const candidate = `${display[3]}-${month}-${day}`;
  return validIsoDate(candidate) ? candidate : "";
}

function validIsoDate(value) {
  const [year, month, day] = String(value || "").split("-").map(Number);
  if (!year || !month || !day) return false;
  const date = new Date(Date.UTC(year, month - 1, day));
  return date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day;
}

function formatDate(value) {
  const iso = parseDateInput(value);
  if (!iso) return value || "";
  const [year, month, day] = iso.split("-");
  return `${day}/${month}/${year}`;
}

function formatDateTime(value) {
  if (!value) return "Not run";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  return new Intl.DateTimeFormat(state.language === "he" ? "he-IL" : "en-GB", {
    day: "2-digit",
    month: "2-digit",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

function formatBackupDateTime(value) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return String(value);
  const twoDigits = (part) => String(part).padStart(2, "0");
  return `${twoDigits(date.getDate())}/${twoDigits(date.getMonth() + 1)}/${date.getFullYear()} ${twoDigits(date.getHours())}:${twoDigits(date.getMinutes())}`;
}

function dateValue(id) {
  return parseDateInput(valueOf(id));
}

function setDateField(id, value) {
  const input = $(id);
  if (input) input.value = formatDate(value || "");
}

function nativeDatePicker() {
  let picker = $("nativeDatePicker");
  if (picker) return picker;
  picker = document.createElement("input");
  picker.id = "nativeDatePicker";
  picker.type = "date";
  picker.className = "native-date-picker";
  picker.tabIndex = -1;
  document.body.appendChild(picker);
  return picker;
}

function focusWithoutDatePicker(input) {
  if (!input) return;
  input.dataset.suppressDatePicker = "true";
  try {
    input.focus({ preventScroll: true });
  } finally {
    delete input.dataset.suppressDatePicker;
  }
}

function pickerBoundsForDateField(input) {
  const min = input.id === "securityChartStartDate" ? HISTORY_START_DATE : "";
  const max = input.id === "accountCashDate" ? state.accountCash?.context?.effective_date || ""
    : ["reportFrom", "reportTo", "pcFrom", "pcTo"].includes(input.id) ? reportCalendarToday()
    : ["familyMemberBirthDate", "simBirthDate"].includes(input.id) ? todayString() : "";
  return { min, max };
}

function datePickerAnchorPosition(input) {
  const rect = input.getBoundingClientRect();
  const viewportWidth = Math.max(document.documentElement.clientWidth || 0, window.innerWidth || 0);
  const viewportHeight = Math.max(document.documentElement.clientHeight || 0, window.innerHeight || 0);
  const margin = 12;
  const gap = 10;
  const estimatedPopupWidth = Math.min(280, Math.max(1, viewportWidth - margin * 2));
  const estimatedPopupHeight = Math.min(330, Math.max(1, viewportHeight - margin * 2));
  const fieldCenter = rect.left + rect.width / 2;
  const towardCenterLeft = fieldCenter <= viewportWidth / 2
    ? rect.right + gap
    : rect.left - estimatedPopupWidth - gap;
  const maxLeft = Math.max(margin, viewportWidth - estimatedPopupWidth - margin);
  const left = Math.min(Math.max(towardCenterLeft, margin), maxLeft);
  const below = rect.bottom + gap;
  const above = rect.top - estimatedPopupHeight - gap;
  const maxTop = Math.max(margin, viewportHeight - estimatedPopupHeight - margin);
  const top = below + estimatedPopupHeight <= viewportHeight - margin
    ? below
    : Math.min(Math.max(above, margin), maxTop);
  return { left: Math.round(left), top: Math.round(top) };
}

function positionNativeDatePicker(picker, input) {
  const position = datePickerAnchorPosition(input);
  picker.style.insetInlineStart = "auto";
  picker.style.insetInlineEnd = "auto";
  picker.style.right = "auto";
  picker.style.bottom = "auto";
  picker.style.left = `${position.left}px`;
  picker.style.top = `${position.top}px`;
}

function openDatePickerFor(input) {
  if (!input || input.hidden || input.disabled || input.readOnly) return;
  const now = Date.now();
  if (Number(input.dataset.lastPickerOpen || 0) + 450 > now) return;
  input.dataset.lastPickerOpen = String(now);
  const picker = nativeDatePicker();
  const { min, max } = pickerBoundsForDateField(input);
  picker.min = min;
  picker.max = max;
  picker.value = parseDateInput(input.value) || (min && todayString() < min ? min : todayString());
  positionNativeDatePicker(picker, input);
  picker.onchange = () => {
    if (!picker.value) return;
    const target = !input.isConnected && input.dataset.pcField ? $(input.id) : input;
    if (!target) return;
    target.value = formatDate(picker.value);
    target.dispatchEvent(new Event("input", { bubbles: true }));
    target.dispatchEvent(new Event("change", { bubbles: true }));
  };
  try {
    if (typeof picker.showPicker === "function") {
      picker.showPicker();
    } else {
      picker.click();
    }
  } catch (_error) {
    picker.click();
  }
}

const NAV_MENU_ICONS = Object.freeze({
  reports: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></svg>',
  portfolio: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 7h18v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2Z"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M3 12h18M10 12v2h4v-2"/></svg>',
  people: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
  retirement: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 12a9 9 0 0 1 18 0Z"/><path d="M12 12v9M8 21h8M7 12V9M17 12V9"/></svg>',
  research: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="6"/><path d="m20 20-4.35-4.35M11 8v6M8 11h6"/></svg>',
  calculations: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 11h2M14 11h2M8 15h2M14 15h2M8 18h2M14 18h2"/></svg>',
  markets: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 17 9 11l4 4 8-9"/><path d="M15 6h6v6"/></svg>',
  expenses: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round"><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 10h18M7 15h4"/></svg>',
  system: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .34 1.88l.06.06-2.2 2.2-.06-.06a1.7 1.7 0 0 0-1.88-.34 1.7 1.7 0 0 0-1.03 1.56v.1h-3.12v-.1a1.7 1.7 0 0 0-1.03-1.56 1.7 1.7 0 0 0-1.88.34l-.06.06-2.2-2.2.06-.06A1.7 1.7 0 0 0 6.74 15a1.7 1.7 0 0 0-1.56-1.03h-.1v-3.12h.1A1.7 1.7 0 0 0 6.74 9.8a1.7 1.7 0 0 0-.34-1.88l-.06-.06 2.2-2.2.06.06a1.7 1.7 0 0 0 1.88.34 1.7 1.7 0 0 0 1.03-1.56v-.1h3.12v.1a1.7 1.7 0 0 0 1.03 1.56 1.7 1.7 0 0 0 1.88-.34l.06-.06 2.2 2.2-.06.06a1.7 1.7 0 0 0-.34 1.88 1.7 1.7 0 0 0 1.56 1.03h.1v3.12h-.1A1.7 1.7 0 0 0 19.4 15Z"/></svg>',
  help: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M9.4 9a2.7 2.7 0 1 1 4.7 1.8c-.9.9-2.1 1.35-2.1 2.7M12 17h.01"/></svg>',
});

function navMenuSummary(icon, label) {
  return `<summary><span class="nav-menu-icon" aria-hidden="true">${NAV_MENU_ICONS[icon]}</span><span class="nav-menu-label">${esc(label)}</span></summary>`;
}

function ensureHierarchicalNav() {
  const nav = document.querySelector(".nav");
  if (!nav) return;
  // Reuse the chat controls so language/role updates retain their listeners and draft.
  const chatLauncher = nav.querySelector?.(".assistant-launcher");
  const restoreChatFocus = chatLauncher?.contains(document.activeElement);
  const aiAction = $("enrichMissingData");
  const restoreAIFocus = aiAction && document.activeElement === aiAction;
  // Top-level groups open as compact popovers, so keep the header uncluttered
  // until the user chooses a group.
  const defaultOpen = "";
  nav.innerHTML = `
    <details class="nav-menu"${defaultOpen}>
      ${navMenuSummary("portfolio", t("Portfolio Data"))}
      <div class="nav-children">
        <button class="nav-item" type="button" data-modal="positionsModal">${esc(t("positions"))}</button>
        <button class="nav-item" type="button" data-modal="instrumentCatalogModal">${esc(t("Securities"))}</button>
        <button class="nav-item" type="button" data-modal="securitiesModal">${esc(t("Transactions"))}</button>
        <button class="nav-item" type="button" data-modal="tradingJournalModal">${esc(t("Trading Journal"))}</button>
        <button class="nav-item" type="button" data-modal="eventsModal" data-dividends-section="calendar">${esc(t("Dividends & Events"))}</button>
        <button class="nav-item" type="button" data-modal="pricesModal">${esc(t("prices"))}</button>
        <span data-ai-enrichment-slot hidden></span>
      </div>
    </details>
    <details class="nav-menu">
      ${navMenuSummary("calculations", t("Portfolio Analysis"))}
      <div class="nav-children">
        <button class="nav-item" type="button" data-modal="researchModal" data-research-section="signals">${esc(t("Portfolio Signals"))}</button>
        <button class="nav-item" type="button" data-modal="reportsModal">${esc(t("Portfolio Reports"))}</button>
        <button class="nav-item" type="button" data-modal="benchmarkModal">${esc(t("Benchmark Comparison"))}</button>
        <button class="nav-item" type="button" data-open-financial-risk="" aria-haspopup="dialog" aria-controls="financialRiskModal">${esc(t("Financial risk"))}</button>
        <button class="nav-item" type="button" data-modal="riskHistoryModal">${esc(t("Risk history"))}</button>
        <button class="nav-item" type="button" data-modal="varModal">${esc(t("Value at Risk"))}</button>
        <button class="nav-item" type="button" data-modal="correlationModal">${esc(t("Correlation Matrix"))}</button>
        <button class="nav-item" type="button" data-modal="xrayModal">${esc(t("X-Ray"))}</button>
        <button class="nav-item" type="button" data-modal="tradeSimulatorModal">${esc(t("Trade Simulation"))}</button>
        <button class="nav-item" type="button" data-modal="optimizationModal">${esc(t("Portfolio Optimization"))}</button>
      </div>
    </details>
    <details class="nav-menu">
      ${navMenuSummary("research", t("Market Research"))}
      <div class="nav-children">
        <button class="nav-item" type="button" data-modal="marketModal">${esc(t("marketScreener"))}</button>
        <button class="nav-item" type="button" data-modal="researchModal" data-research-section="finance">${esc(t("Company Analysis"))}</button>
        <button class="nav-item" type="button" data-modal="macroScenarioModal">${esc(t("Macro Scenarios"))}</button>
        <button id="openCountryRatings" class="nav-item" type="button" aria-haspopup="dialog" aria-controls="countryRatingsModal">${esc(t("Country ratings"))}</button>
      </div>
    </details>
    <details class="nav-menu">
      ${navMenuSummary("people", t("Accounts & People"))}
      <div class="nav-children">
        <button class="nav-item" type="button" data-modal="accountsModal">${esc(t("accounts"))}</button>
        <button class="nav-item" type="button" data-account-loans="" aria-haspopup="dialog" aria-controls="accountLoansModal">${esc(t("Loans"))}</button>
        <button class="nav-item" type="button" data-modal="creditCardExpensesModal" data-expense-section="companies" aria-haspopup="dialog" aria-controls="creditCardExpensesModal">${esc(t("Credit Card Companies"))}</button>
        <button class="nav-item" type="button" data-modal="brokersModal">${esc(t("brokers"))}</button>
        <button class="nav-item" type="button" data-modal="familyModal" data-modal-target="familyMembersSection" data-modal-focus="newFamilyMember">${esc(t("familyMembers"))}</button>
        <button class="nav-item" type="button" data-modal="familyModal" data-modal-target="accountOwnershipSection" data-modal-focus="familyAttachAccount">${esc(t("accountOwnership"))}</button>
      </div>
    </details>
    <details class="nav-menu">
      ${navMenuSummary("expenses", t("Expenses"))}
      <div class="nav-children">
        <button class="nav-item" type="button" data-modal="creditCardExpensesModal" aria-haspopup="dialog" aria-controls="creditCardExpensesModal">${esc(t("Monthly Expenses"))}</button>
        <button class="nav-item" type="button" data-modal="creditCardExpensesModal" data-expense-section="cards" aria-haspopup="dialog" aria-controls="creditCardExpensesModal">${esc(t("Credit Cards"))}</button>
        <button class="nav-item" type="button" data-modal="creditCardExpensesModal" data-expense-section="standing_orders" aria-haspopup="dialog" aria-controls="creditCardExpensesModal">${esc(t("Standing Orders"))}</button>
      </div>
    </details>
    <details class="nav-menu">
      ${navMenuSummary("retirement", t("Retirement & Benefits"))}
      <div class="nav-children">
        <button class="nav-item" type="button" data-modal="fundsModal" data-modal-target="fundsTitle" data-modal-focus="showFundCreate">${esc(t("pensionsFunds"))}</button>
        <button class="nav-item" type="button" data-modal="fundsModal" data-modal-target="simulatorPanel" data-modal-focus="simPersonSource">${esc(t("retirementProjections"))}</button>
        <button class="nav-item" type="button" data-modal="securitiesModal" data-securities-workflow="employee-options">${esc(t("employeeOptions"))}</button>
      </div>
    </details>
    <details class="nav-menu">
      ${navMenuSummary("system", t("settings"))}
      <div class="nav-children">
        <button class="nav-item" type="button" data-modal="settingsModal">${esc(t("Application Settings"))}</button>
        <button class="nav-item" type="button" data-modal="bannerModal">${esc(t("marketBanner"))}</button>
        ${canAdmin() ? `<button class="nav-item" type="button" data-modal="usersModal">${esc(t("users"))}</button>` : ""}
      </div>
    </details>
    <details class="nav-menu">
      ${navMenuSummary("help", t("help"))}
      <div class="nav-children">
        <button class="nav-item" type="button" data-modal="helpModal">${esc(t("User Guide"))}</button>
        <button class="nav-item" type="button" data-modal="aboutModal">${esc(t("about"))}</button>
      </div>
    </details>`;
  if (aiAction) {
    nav.querySelector?.("[data-ai-enrichment-slot]")?.replaceWith(aiAction);
    if (restoreAIFocus) {
      const menu = aiAction.closest("details");
      if (menu) menu.open = true;
      aiAction.focus();
    }
  }
  if (chatLauncher) {
    nav.append(chatLauncher);
    if (restoreChatFocus) $("assistantLauncher").focus();
  }
}

function bindNavAccordion() {
  document.querySelectorAll(".nav-menu").forEach((navMenu) => {
    navMenu.addEventListener("toggle", () => {
      if (!navMenu.open) return;
      document.querySelectorAll(".nav-menu[open]").forEach((menu) => {
        if (menu !== navMenu) menu.open = false;
      });
    });
  });
}

function setMobileNavigation(expanded) {
  $("appNavigation")?.classList.toggle("is-expanded", expanded);
  $("navigationToggle")?.setAttribute("aria-expanded", String(expanded));
  if (!expanded) document.querySelectorAll(".nav-menu[open]").forEach((menu) => { menu.open = false; });
}

function fmt(value, digits = 2) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "∅";
  return Number(value).toLocaleString(locale(), { maximumFractionDigits: digits });
}

function money(value, currency = "USD", digits = 0) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "∅";
  try {
    return new Intl.NumberFormat(locale(), {
      style: "currency",
      currency: currency || "USD",
      maximumFractionDigits: digits,
    }).format(Number(value));
  } catch {
    return `${esc(currency)} ${fmt(value, digits)}`;
  }
}

function compactMoney(value, currency = "USD") {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "∅";
  try {
    return new Intl.NumberFormat(locale(), {
      style: "currency",
      currency: currency || "USD",
      notation: "compact",
      maximumFractionDigits: 2,
    }).format(Number(value));
  } catch {
    return `${esc(currency)} ${compactNumber(value)}`;
  }
}

function pct(value) {
  if (value === null || value === undefined) return "∅";
  return `${fmt(value)}%`;
}

function compactNumber(value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "Not available";
  return new Intl.NumberFormat(locale(), {
    notation: "compact",
    maximumFractionDigits: 2,
  }).format(Number(value));
}

function sum(values) {
  return values.reduce((total, value) => total + Number(value || 0), 0);
}

function normalizedField(item, field) {
  const h = item.holding;
  const value = Number(h[field] || 0);
  const currency = h.currency || state.baseCurrency;
  if (currency === state.baseCurrency) return value;
  const direct = state.fxRates[`${currency}/${state.baseCurrency}`];
  if (direct) return value * direct;
  const reverse = state.fxRates[`${state.baseCurrency}/${currency}`];
  if (reverse) return value / reverse;
  return value;
}

function normalizedAmount(value, currency) {
  const number = Number(value || 0);
  if (!currency || currency === state.baseCurrency) return number;
  const direct = state.fxRates[`${currency}/${state.baseCurrency}`];
  if (direct) return number * direct;
  const reverse = state.fxRates[`${state.baseCurrency}/${currency}`];
  if (reverse) return number / reverse;
  return number;
}

function updateFxRates() {
  state.fxRates = { ...(state.coreFxRates || {}), ...(state.bannerFxRates || {}) };
}

function setCoreFxRates(data) {
  state.coreFxRates = (data?.quotes || []).reduce((rates, item) => {
    const rate = Number(item?.quote?.rate || 0);
    if (item?.pair && rate > 0) rates[item.pair] = rate;
    return rates;
  }, {});
  updateFxRates();
}

function groupValues(items, keyFn, valueFn = (item) => normalizedField(item, "market_value")) {
  return Object.entries(items.reduce((groups, item) => {
    const key = keyFn(item) || "Unknown";
    groups[key] = (groups[key] || 0) + valueFn(item);
    return groups;
  }, {}))
    .map(([label, value]) => ({ label, value }))
    .sort((a, b) => b.value - a.value);
}

function colorAt(index) {
  return ["#21a7ff", "#2ee59d", "#ffae18", "#8c86ff", "#f5f6fb", "#00c2a8", "#5f67ff"][index % 7];
}

function defaultDashboard() {
  return {
    mode: "basic",
    area: "all",
    edit: false,
    accountTrendAccountId: "total",
    accountTrendCurrencyMode: "",
    widgets: DASHBOARD_WIDGETS.map((widget, index) => ({ id: widget.id, view: widget.view, order: index })),
  };
}

function loadDashboardSettings() {
  const base = defaultDashboard();
  try {
    const saved = JSON.parse(localStorage.getItem(DASHBOARD_STORAGE_KEY) || "{}");
    const savedWidgets = new Map((saved.widgets || []).map((widget) => [widget.id, widget]));
    base.mode = ["basic", "expanded"].includes(saved.mode) ? saved.mode : base.mode;
    base.area = DASHBOARD_AREAS.includes(saved.area) ? saved.area : base.area;
    base.edit = false;
    base.accountTrendAccountId = saved.accountTrendAccountId || localStorage.getItem(DASHBOARD_ACCOUNT_STORAGE_KEY) || base.accountTrendAccountId;
    base.accountTrendCurrencyMode = typeof saved.accountTrendCurrencyMode === "string" ? saved.accountTrendCurrencyMode : "";
    state.longTermView = ["total", "people", "funds"].includes(saved.longTermView)
      ? saved.longTermView
      : localStorage.getItem(DASHBOARD_LONG_TERM_STORAGE_KEY) || state.longTermView;
    state.longTermIncludePension = saved.longTermIncludePension !== false;
    base.widgets = DASHBOARD_WIDGETS.map((widget, index) => {
      const savedWidget = savedWidgets.get(widget.id) || {};
      return {
        id: widget.id,
        view: ["basic", "expanded", "hidden"].includes(savedWidget.view) ? savedWidget.view : widget.view,
        order: Number.isFinite(Number(savedWidget.order)) ? Number(savedWidget.order) : index,
      };
    }).sort((a, b) => a.order - b.order);
  } catch {
    // Ignore corrupt saved layout and fall back to the default dashboard.
  }
  state.dashboard = base;
}

function saveDashboardSettings() {
  if (!state.dashboard) return;
  localStorage.setItem(DASHBOARD_STORAGE_KEY, JSON.stringify({
    ...state.dashboard,
    longTermView: state.longTermView,
    longTermIncludePension: state.longTermIncludePension,
  }));
  scheduleClientStateSync();
}

function loadTableSettings() {
  try {
    const settings = JSON.parse(localStorage.getItem(TABLE_SETTINGS_STORAGE_KEY) || "{}");
    if (["7", "15", "30"].includes(String(settings.maPeriod))) {
      state.tableMaPeriod = String(settings.maPeriod);
    }
  } catch {
    state.tableMaPeriod = "30";
  }
}

function saveTableSettings() {
  localStorage.setItem(TABLE_SETTINGS_STORAGE_KEY, JSON.stringify({ maPeriod: state.tableMaPeriod }));
  scheduleClientStateSync();
}

function loadLanguageSettings() {
  const saved = localStorage.getItem(LANGUAGE_STORAGE_KEY);
  state.language = saved === "en" ? "en" : "he";
}

function saveLanguageSettings() {
  localStorage.setItem(LANGUAGE_STORAGE_KEY, state.language);
  scheduleClientStateSync();
}

function loadMacroScenarioSettings() {
  const model = window.PortfolioScenarioModel;
  state.macroScenarioSettings = model
    ? model.normalizeSettings(readLocalJson(MACRO_SCENARIO_STORAGE_KEY, {}))
    : null;
}

function saveMacroScenarioSettings() {
  if (!state.macroScenarioSettings) return;
  localStorage.setItem(MACRO_SCENARIO_STORAGE_KEY, JSON.stringify(state.macroScenarioSettings));
  scheduleClientStateSync();
}

function normalizedVestingAlertDays(value) {
  const days = Math.round(Number(value));
  return Number.isFinite(days) ? Math.min(Math.max(days, 1), 365) : 30;
}

function loadVestingAlertSettings() {
  const settings = readLocalJson(VESTING_ALERT_SETTINGS_STORAGE_KEY, {});
  state.vestingAlertDays = normalizedVestingAlertDays(settings?.leadDays);
}

function normalizedAlarmDismissals(value) {
  if (!Array.isArray(value)) return [];
  return [...new Set(value.map((item) => String(item || "").trim()).filter(Boolean))].slice(-2000);
}

function loadAlarmDismissals() {
  state.dismissedAlarmIds = normalizedAlarmDismissals(readLocalJson(ALARM_DISMISSALS_STORAGE_KEY, []));
}

function saveAlarmDismissals() {
  state.dismissedAlarmIds = normalizedAlarmDismissals(state.dismissedAlarmIds);
  localStorage.setItem(ALARM_DISMISSALS_STORAGE_KEY, JSON.stringify(state.dismissedAlarmIds));
  scheduleClientStateSync();
}

function saveVestingAlertSettings() {
  state.vestingAlertDays = normalizedVestingAlertDays(valueOf("vestingAlertDays"));
  localStorage.setItem(VESTING_ALERT_SETTINGS_STORAGE_KEY, JSON.stringify({ leadDays: state.vestingAlertDays }));
  $("vestingAlertDays").value = String(state.vestingAlertDays);
  state.vestingNoticeSaved = true;
  scheduleClientStateSync();
  renderAlarms();
}

function readLocalJson(key, fallback = null) {
  try {
    const raw = localStorage.getItem(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

function collectClientState() {
  return {
    version: 1,
    saved_at: new Date().toISOString(),
    dashboard: state.dashboard ? {
      ...state.dashboard,
      longTermView: state.longTermView,
      longTermIncludePension: state.longTermIncludePension,
    } : readLocalJson(DASHBOARD_STORAGE_KEY, {}),
    table: { maPeriod: state.tableMaPeriod || "30" },
    language: state.language || "en",
    bannerItems: Array.isArray(state.bannerItems) ? state.bannerItems : readLocalJson("portfolioAnalyzer.bannerItems", []),
    pensionSimulation: readLocalJson(PENSION_SIMULATION_STORAGE_KEY, {}),
    macroScenarios: state.macroScenarioSettings || readLocalJson(MACRO_SCENARIO_STORAGE_KEY, {}),
    alarms: {
      vestingLeadDays: state.vestingAlertDays,
      dismissedIds: normalizedAlarmDismissals(state.dismissedAlarmIds),
    },
  };
}

function applyClientState(clientState) {
  if (!clientState || typeof clientState !== "object") return false;
  if (clientState.dashboard && typeof clientState.dashboard === "object") {
    localStorage.setItem(DASHBOARD_STORAGE_KEY, JSON.stringify(clientState.dashboard));
    if (clientState.dashboard.longTermView) localStorage.setItem(DASHBOARD_LONG_TERM_STORAGE_KEY, clientState.dashboard.longTermView);
  }
  if (clientState.table?.maPeriod) {
    localStorage.setItem(TABLE_SETTINGS_STORAGE_KEY, JSON.stringify({ maPeriod: clientState.table.maPeriod }));
  }
  if (clientState.language) {
    localStorage.setItem(LANGUAGE_STORAGE_KEY, clientState.language === "he" ? "he" : "en");
  }
  if (Array.isArray(clientState.bannerItems)) {
    localStorage.setItem("portfolioAnalyzer.bannerItems", JSON.stringify(clientState.bannerItems));
  }
  if (clientState.pensionSimulation && typeof clientState.pensionSimulation === "object") {
    localStorage.setItem(PENSION_SIMULATION_STORAGE_KEY, JSON.stringify(clientState.pensionSimulation));
  }
  if (clientState.macroScenarios && typeof clientState.macroScenarios === "object") {
    localStorage.setItem(MACRO_SCENARIO_STORAGE_KEY, JSON.stringify(clientState.macroScenarios));
  }
  if (clientState.alarms && typeof clientState.alarms === "object") {
    localStorage.setItem(VESTING_ALERT_SETTINGS_STORAGE_KEY, JSON.stringify({
      leadDays: normalizedVestingAlertDays(clientState.alarms.vestingLeadDays),
    }));
    if (Array.isArray(clientState.alarms.dismissedIds)) {
      localStorage.setItem(ALARM_DISMISSALS_STORAGE_KEY, JSON.stringify(
        normalizedAlarmDismissals(clientState.alarms.dismissedIds),
      ));
    }
  }
  return true;
}

function loadClientStateFromStorage() {
  loadLanguageSettings();
  loadDashboardSettings();
  loadTableSettings();
  loadPensionSimulationState();
  loadMacroScenarioSettings();
  loadVestingAlertSettings();
  loadAlarmDismissals();
  renderPensionInsuranceControls();
  applyLanguage();
}

function clientStateFromExportPayload(payload) {
  const rows = payload?.data?.app_preferences || payload?.app_preferences || [];
  const row = Array.isArray(rows) ? rows.find((item) => item?.key === "client_state") : null;
  if (!row?.value) return null;
  try {
    return typeof row.value === "string" ? JSON.parse(row.value) : row.value;
  } catch {
    return null;
  }
}

async function syncClientStateToServer() {
  await api("/api/settings/client-state", {
    method: "PUT",
    body: JSON.stringify(collectClientState()),
  });
}

function scheduleClientStateSync() {
  if (!canWrite()) return;
  clearTimeout(clientStateSyncTimer);
  clientStateSyncTimer = setTimeout(() => {
    syncClientStateToServer().catch((error) => appWarn("client_state.sync_failed", { message: error.message }));
  }, 500);
}

async function loadClientStateFromServer() {
  const data = await api("/api/settings/client-state");
  applyClientState(data.state);
}

function applyAutoDirection() {
  document.querySelectorAll('input:not([type="number"]):not([type="date"]):not([type="file"]), textarea').forEach((field) => {
    field.setAttribute("dir", "auto");
  });
}

function applyLanguage() {
  document.documentElement.lang = state.language === "he" ? "he" : "en";
  document.documentElement.dir = state.language === "he" ? "rtl" : "ltr";
  document.title = t("appName");
  if(typeof renderAppVersion === "function")renderAppVersion();
  const topTitle = $("dashboardTitle");
  if (topTitle) topTitle.textContent = t("appName");
  const marketEyebrow = document.querySelector(".ticker-panel .eyebrow");
  if (marketEyebrow) marketEyebrow.textContent = t("markets");
  const marketTitle = document.querySelector(".ticker-panel h2");
  if (marketTitle) marketTitle.textContent = t("currencyIndexesCommodities");
  const marketManage = document.querySelector('.ticker-panel [data-modal="bannerModal"]');
  if (marketManage) marketManage.textContent = t("manage");
  const settingsTitle = $("settingsTitle");
  if (settingsTitle) settingsTitle.textContent = t("settings");
  const loadingTitle = $("loadingTitle");
  if (loadingTitle) loadingTitle.textContent = t("loadingPortfolio");
  const loadingDetail = $("loadingDetail");
  if (loadingDetail && !loadingDetail.textContent.trim()) loadingDetail.textContent = t("readingCachedAnalytics");
  const languageSelect = $("appLanguage");
  if (languageSelect) languageSelect.value = state.language;
  const authLanguageSelect = $("authLanguage");
  if (authLanguageSelect) authLanguageSelect.value = state.language;
  refreshLocalizedFormOptions();
  refreshBrokerSelects();
  renderBrokersList();
  renderBrokerEditor();
  renderLocalAccountsList();
  renderFamilyMembers();
  renderFamilyMemberEditor();
  refreshFamilyMemberSelects();
  refreshFamilyAccountSelects();
  renderImportSkippedAccounts();
  renderFundAccountOwners();
  document.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(node.dataset.i18n);
  });
  if ($("securityExposureModal") && !$("securityExposureModal").hidden && state.securityExposureTarget) {
    const target = state.securityExposureTarget;
    const item = portfolioItemBySecurity(target.symbol, target.stockMarket);
    if (item) {
      renderSecurityExposurePresentation(item);
      $("securityExposureTradingCurrency").textContent = `${optionLabel("Trading currency")}: ${currencyDisplayLabel(item.holding?.currency)}`;
      $("securityExposureModal").querySelectorAll("[data-exposure-currency] option, #securityExposureFxReference option").forEach((option) => {
        option.textContent = option.value ? currencyDisplayLabel(option.value) : optionLabel(option.closest("[data-exposure-currency]") ? "Choose currency" : "Unknown");
      });
      updateSecurityExposureCurrencyState();
    }
  }
  ensureHierarchicalNav();
  bindNavAccordion();
  setResearchSection(state.researchSection);
  if ($("securitiesTitle")) $("securitiesTitle").textContent = t(employeeOptionsWorkflowActive() ? "Employee Stock Options" : "Transactions");
  renderCurrentUser();
  renderAlarms();
  renderMacroScenario();
  if ($("dataGapsModal") && !$("dataGapsModal").hidden) renderDataGapsModal($("dataGapsModal").dataset.gapScope);
  if (state.alertData) renderAlerts(state.alertData);
  if (typeof renderTradePlannerViews === "function") renderTradePlannerViews();
  if (typeof renderTradeSimulator === "function") renderTradeSimulator();
  if (typeof renderCorrelation === "function") renderCorrelation();
  if (typeof renderBenchmarkComparison === "function") renderBenchmarkComparison();
  if (typeof renderTradingJournal === "function") renderTradingJournal();
  if (typeof renderOptimization === "function") renderOptimization();
  if (typeof renderVar === "function") renderVar();
  if (typeof renderHeatmap === "function") renderHeatmap();
  if (typeof renderXray === "function") renderXray();
  if (typeof renderDividendCalendar === "function") renderDividendCalendar();
  renderAssistantChat();
  renderLoggingSettings();
  renderAlertDismissalSettings();
  if (state.companyOutlook) renderCompanyOutlook(state.companyOutlook);
  if (state.companyOutlookHistoryData) renderCompanyOutlookHistory(state.companyOutlookHistoryData);
  if (state.financeReport) renderFinanceReport(state.financeReport);
  if (typeof paintPortfolioCard === "function") paintPortfolioCard();
  if (state.activeReport) renderReportSummary(state.activeReport);
  if (state.activeReportTrend) renderAccountTrend(state.activeReportTrend);
  if (state.tradeHistory || state.tradeHistoryLoading) { refreshPositionFilterOptions(); renderTradeHistory(); }
  if (state.tradeHistoryDetail) renderTradeHistoryDetails(state.tradeHistoryDetail);
  if (typeof renderLocalTransactions === "function") renderLocalTransactions();
  if (state.items?.length) renderRows(state.items);
  if (state.positionTransactionsDetail) syncPositionTransactionLimit();
  if (state.securityDetail && $("securityDetailModal")?.hidden === false) renderSecurityDetail();
  renderBondReference("prices");
  if (state.eventDividendSettings) renderEvents();
  refreshReportFilterOptions();
  document.querySelectorAll(".modal:not([hidden])").forEach(mountModalHomeLink);
  applyAutoDirection();
  if ($("manualSecuritiesList")) renderManualSecuritiesList();
  if (typeof renderRiskHistory === "function" && $("riskHistoryModal")?.hidden === false) renderRiskHistory();
  if ($("creditCardExpensesModal")?.hidden === false) renderCreditExpenses();
  if (typeof renderRiskScenarios === "function" && !$("riskScenariosModal")?.hidden) renderRiskScenarios();
  if (typeof relocalizeAISchedules === "function") relocalizeAISchedules();
  window.ScheduleEditor?.relocalize($("backupScheduleEditor"), t);
  if (typeof syncPriceUnitHints === "function") syncPriceUnitHints();
  if (typeof prepareBannerInstrumentPicker === "function" && currentUser() && !currentUser().must_change_password) renderBannerSettings();
  if (state.bannerResolvedItems) renderBanner(state.bannerResolvedItems);
  window.PortfolioI18n?.applyToDocument(state.language);
  window.PortfolioI18n?.observe();
}

function revealInitializedApp() {
  document.documentElement.classList.remove("i18n-pending");
}

function updateDashboardStatusVisibility() {
  const node = $("status");
  const text = node.textContent.trim();
  const countPrefix = text.match(/^\d+\s+/)?.[0] || "";
  const summary = countPrefix && ["portfolio positions", "portfolio positions matched"].some((label) => text.slice(countPrefix.length).startsWith(t(label)));
  const routine = ["Preparing dashboard", "Refreshing analytics", "Updating analytics in the background", "Analytics updated"].some((label) => text === t(label));
  node.classList.toggle("sr-only", !text || Boolean(summary) || routine);
  const failedSummary = summary && ["Financial data could not be updated. Use Refresh to retry.", "updates failed. Use Refresh to retry."].some((label) => text.includes(t(label)));
  const notice = $("dashboardNotice");
  notice.hidden = !failedSummary;
  notice.textContent = failedSummary ? t("Financial data could not be updated. Use Refresh to retry.") : "";
}

const dashboardStatusObserver = new MutationObserver(updateDashboardStatusVisibility);
dashboardStatusObserver.observe($("status"), { childList: true, characterData: true, subtree: true });

function normalizeDashboardOrders() {
  if (!state.dashboard) return;
  DASHBOARD_SECTIONS.forEach((section) => {
    state.dashboard.widgets
      .filter((widget) => widget.view === section.view)
      .sort((a, b) => a.order - b.order)
      .forEach((widget, index) => { widget.order = index; });
  });
}

function widgetMeta(id) {
  return DASHBOARD_WIDGETS.find((widget) => widget.id === id) || DASHBOARD_WIDGETS[0];
}

function visibleDashboardWidgets() {
  const dashboard = state.dashboard || defaultDashboard();
  const sections = DASHBOARD_SECTIONS.filter((section) => (
    section.view === "basic" || (dashboard.mode === "expanded" && section.view === "expanded")
  ));
  const visible = sections.flatMap((section) => (
    dashboard.widgets
      .filter((widget) => widget.view === section.view)
      .sort((a, b) => a.order - b.order)
  ));
  if (dashboard.area === "all") return visible;
  const areaWidgetIds = new Set(DASHBOARD_WIDGETS
    .filter((widget) => widget.area === dashboard.area)
    .map((widget) => widget.id));
  if (dashboard.mode === "expanded") {
    return visible.filter((widget) => areaWidgetIds.has(widget.id));
  }
  const featuredIds = new Set(DASHBOARD_AREA_FEATURES[dashboard.area] || []);
  return dashboard.widgets
    .filter((widget) => widget.view !== "hidden" && areaWidgetIds.has(widget.id) && featuredIds.has(widget.id))
    .sort((left, right) => (
      (DASHBOARD_AREA_FEATURES[dashboard.area]?.indexOf(left.id) ?? 0)
      - (DASHBOARD_AREA_FEATURES[dashboard.area]?.indexOf(right.id) ?? 0)
    ));
}

function dashboardWidgetConfig(id) {
  const dashboard = state.dashboard || defaultDashboard();
  return dashboard.widgets.find((widget) => widget.id === id);
}

function setDashboardWidgetView(id, view) {
  const widget = dashboardWidgetConfig(id);
  if (!widget) return;
  const changed = widget.view !== view;
  widget.view = view;
  if (changed) {
    const sectionWidgets = state.dashboard.widgets.filter((item) => item.view === view && item.id !== id);
    widget.order = sectionWidgets.length ? Math.max(...sectionWidgets.map((item) => Number(item.order || 0))) + 1 : 0;
  }
  normalizeDashboardOrders();
  saveDashboardSettings();
  renderAnalytics(state.items || []);
}

function moveDashboardWidget(id, direction) {
  const source = dashboardWidgetConfig(id);
  if (!source) return;
  const widgets = (state.dashboard || defaultDashboard()).widgets
    .filter((widget) => widget.view === source.view)
    .sort((a, b) => a.order - b.order);
  const index = widgets.findIndex((widget) => widget.id === id);
  const swapIndex = index + direction;
  if (index < 0 || swapIndex < 0 || swapIndex >= widgets.length) return;
  [widgets[index].order, widgets[swapIndex].order] = [widgets[swapIndex].order, widgets[index].order];
  normalizeDashboardOrders();
  saveDashboardSettings();
  renderAnalytics(state.items || []);
}

function setDashboardMode(mode) {
  if (!["basic", "expanded"].includes(mode)) return;
  state.dashboard.mode = mode;
  saveDashboardSettings();
  renderAnalytics(state.items || []);
}

function setDashboardArea(area) {
  if (!DASHBOARD_AREAS.includes(area)) return;
  state.dashboard.area = area;
  saveDashboardSettings();
  renderAnalytics(state.items || []);
}

function setDashboardEdit(editing) {
  state.dashboard.edit = editing;
  saveDashboardSettings();
  renderAnalytics(state.items || []);
}

function resetDashboard() {
  state.dashboard = defaultDashboard();
  saveDashboardSettings();
  renderAnalytics(state.items || []);
}

function reorderDashboardWidgets(sourceId, targetId) {
  if (!sourceId || !targetId || sourceId === targetId) return;
  const source = dashboardWidgetConfig(sourceId);
  const target = dashboardWidgetConfig(targetId);
  if (!source || !target) return;
  source.view = target.view;
  const widgets = state.dashboard.widgets
    .filter((widget) => widget.view === target.view && widget.id !== sourceId)
    .sort((a, b) => a.order - b.order);
  const targetIndex = widgets.findIndex((widget) => widget.id === targetId);
  widgets.splice(targetIndex, 0, source);
  widgets.forEach((widget, index) => { widget.order = index; });
  normalizeDashboardOrders();
  saveDashboardSettings();
  renderAnalytics(state.items || []);
}

function appendDashboardWidgetToSection(sourceId, view) {
  const source = dashboardWidgetConfig(sourceId);
  if (!source || !DASHBOARD_SECTIONS.some((section) => section.view === view)) return;
  source.view = view;
  const sectionWidgets = state.dashboard.widgets.filter((widget) => widget.view === view && widget.id !== sourceId);
  source.order = sectionWidgets.length ? Math.max(...sectionWidgets.map((widget) => Number(widget.order || 0))) + 1 : 0;
  normalizeDashboardOrders();
  saveDashboardSettings();
  renderAnalytics(state.items || []);
}

function moveDashboardWidgetToPosition(sourceId, view, index) {
  const source = dashboardWidgetConfig(sourceId);
  if (!source || !DASHBOARD_SECTIONS.some((section) => section.view === view)) return;
  source.view = view;
  const widgets = state.dashboard.widgets
    .filter((widget) => widget.view === view && widget.id !== sourceId)
    .sort((a, b) => a.order - b.order);
  const targetIndex = Math.max(0, Math.min(Number(index || 0), widgets.length));
  widgets.splice(targetIndex, 0, source);
  widgets.forEach((widget, order) => { widget.order = order; });
  normalizeDashboardOrders();
  saveDashboardSettings();
  renderAnalytics(state.items || []);
}

function dashboardDropIndex(grid, event) {
  const widgets = [...(grid?.querySelectorAll(".dashboard-widget:not(.dragging)") || [])]
    .sort((a, b) => {
      const aRect = a.getBoundingClientRect();
      const bRect = b.getBoundingClientRect();
      return Math.abs(aRect.top - bRect.top) > 8 ? aRect.top - bRect.top : aRect.left - bRect.left;
    });
  if (!widgets.length) return 0;
  const pointerX = event.clientX;
  const pointerY = event.clientY;
  for (let index = 0; index < widgets.length; index += 1) {
    const rect = widgets[index].getBoundingClientRect();
    const sameRow = pointerY >= rect.top - 8 && pointerY <= rect.bottom + 8;
    if ((sameRow && pointerX < rect.left + rect.width / 2) || pointerY < rect.top + rect.height / 2) {
      return index;
    }
  }
  return widgets.length;
}

function renderDashboardEditor(renderers) {
  return DASHBOARD_SECTIONS.map((section) => {
    const widgets = state.dashboard.widgets
      .filter((widget) => widget.view === section.view)
      .sort((a, b) => a.order - b.order);
    return `
      <div class="dashboard-section" data-dashboard-section="${esc(section.view)}">
        <div class="dashboard-section-head">
          <h3>${esc(section.label)}</h3>
          <span>${widgets.length} cards</span>
        </div>
        <div class="dashboard-section-grid">
          ${widgets.length ? widgets.map((widget) => withDashboardToolbar(widget, renderers[widget.id]())).join("") : '<div class="empty">Drop cards here</div>'}
        </div>
      </div>
    `;
  }).join("");
}

function renderDashboardControls() {
  const dashboard = state.dashboard || defaultDashboard();
  document.querySelectorAll("[data-dashboard-mode]").forEach((button) => {
    const active = button.dataset.dashboardMode === dashboard.mode;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  });
  document.querySelectorAll("[data-dashboard-area]").forEach((button) => {
    const active = button.dataset.dashboardArea === dashboard.area;
    button.classList.toggle("active", active);
    button.setAttribute("aria-pressed", String(active));
  });
  const editButton = $("dashboardEdit");
  if (editButton) {
    editButton.textContent = dashboard.edit ? "Done" : "Edit";
    editButton.classList.toggle("active", dashboard.edit);
  }
}

function dashboardWidgetToolbar(widget) {
  const meta = widgetMeta(widget.id);
  if (!state.dashboard?.edit) return "";
  return `
    <div class="dashboard-widget-toolbar">
      <span class="dashboard-drag-handle" title="Drag to move">☰</span>
      <div class="widget-placement" role="group" aria-label="${esc(meta.title)} placement">
        <button type="button" data-dashboard-set-view="${esc(widget.id)}" data-view="basic" class="${widget.view === "basic" ? "active" : ""}" title="Show in glance view">Glance</button>
        <button type="button" data-dashboard-set-view="${esc(widget.id)}" data-view="expanded" class="${widget.view === "expanded" ? "active" : ""}" title="Show in full view">Full</button>
        <button type="button" data-dashboard-set-view="${esc(widget.id)}" data-view="hidden" class="${widget.view === "hidden" ? "active" : ""}" title="Hide this card">Hidden</button>
      </div>
      <button class="icon-button mini-icon" type="button" data-dashboard-move="${esc(widget.id)}" data-direction="-1" title="Move up" aria-label="Move ${esc(meta.title)} up">↑</button>
      <button class="icon-button mini-icon" type="button" data-dashboard-move="${esc(widget.id)}" data-direction="1" title="Move down" aria-label="Move ${esc(meta.title)} down">↓</button>
    </div>
  `;
}

function withDashboardToolbar(widget, html) {
  const meta = widgetMeta(widget.id);
  const size = meta.size || "medium";
  const editClass = state.dashboard?.edit ? " dashboard-editing" : "";
  const draggable = state.dashboard?.edit ? ' draggable="true"' : "";
  return html.replace(
    /<div class="chart-card ([^"]*)">/,
    `<div class="chart-card $1 dashboard-widget dashboard-widget-${esc(size)}${editClass}" data-widget="${esc(widget.id)}"${draggable}>${dashboardWidgetToolbar(widget)}`,
  );
}

function signedMoney(value, currency = "USD") {
  const prefix = Number(value) > 0 ? "+" : "";
  return `${prefix}${money(value, currency)}`;
}

function groupByCurrency(items, field) {
  return items.reduce((totals, item) => {
    const currency = item.holding.currency || "USD";
    totals[currency] = (totals[currency] || 0) + Number(item.holding[field] || 0);
    return totals;
  }, {});
}

function isEquityCompAccount(account) {
  return String(account?.type || "").toUpperCase() === "ESOP";
}

function portfolioAccounts() {
  return (state.localAccounts || []).filter((account) => !isEquityCompAccount(account));
}

function isEquityCompHolding(item) {
  const holding = item?.holding || {};
  const assetClass = String(holding.asset_class || holding.asset_sub_class || "").toUpperCase();
  const account = state.localAccounts.find((candidate) => String(candidate.id || "") === String(holding.account_id || ""));
  return isEquityCompAccount(account)
    || String(holding.account_type || "").toUpperCase() === "ESOP"
    || ["RSU", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"].includes(assetClass);
}

function portfolioItems(items) {
  return (items || []).filter((item) => !isEquityCompHolding(item));
}

function portfolioCashValue() {
  return sum(portfolioAccounts().map(accountCashValue));
}

function assetMixGroups(items) {
  const groups = groupValues(items, (item) => securityExposureApplicableFocus(item)
    ? EXPOSURE_FOCUS_LABELS[securityExposureApplicableFocus(item)] || securityExposureApplicableFocus(item)
    : ["ETF", "MUTUALFUND"].includes(String(item.holding.asset_class || "").toUpperCase())
      ? "Unclassified funds" : securityExposureDirectEquity(item) ? "EQUITY" : item.holding.asset_class);
  groups.push({ label: "Cash", value: portfolioCashValue() });
  return groups.sort((left, right) => Number(right.value || 0) - Number(left.value || 0));
}

function currencyAllocationGroups(items) {
  const totals = {};
  const unavailableAmounts = new Set();
  items.forEach((item) => {
    const value = normalizedField(item, "market_value");
    const amountAvailable = checkedAccountShareAmount(item.holding.market_value, item.holding.currency) !== null;
    const exposure = economicCurrencyExposure(item);
    exposure.allocations.forEach(({ currency, percent }) => {
      totals[currency] = (totals[currency] || 0) + value * Number(percent || 0) / 100;
      if (!amountAvailable && Number(percent) > 0) unavailableAmounts.add(currency);
    });
    if (exposure.unknownPercent > 0) {
      totals.Unknown = (totals.Unknown || 0) + value * exposure.unknownPercent / 100;
      if (!amountAvailable) unavailableAmounts.add("Unknown");
    }
  });
  portfolioAccounts().forEach((account) => {
    const currency = account.currency || state.baseCurrency;
    const cash = accountCashValue(account);
    if (cash <= 0.005) return;
    totals[currency] = (totals[currency] || 0) + cash;
    if (accountNativeCashBalance(account) === null
      || checkedAccountShareAmount(accountCashBalance(account), account.currency) === null) unavailableAmounts.add(currency);
  });
  return Object.entries(totals)
    .map(([label, value]) => ({ label, value, ...(unavailableAmounts.has(label) ? { amountUnavailable: true } : {}) }))
    .sort((left, right) => Number(right.value || 0) - Number(left.value || 0));
}

function financialExternalCollateral(item) {
  const evidence=item.financial_risk || {},contract=evidence.contract || {},h=item.holding || {};
  return evidence.valuation?.status === "ok" && contract.kind === "future" && contract.market_value_basis !== "posted_margin"
    && contract.margin_in_cash === false && String(contract.margin_account_id || "") === String(h.account_id || "")
    && Number.isFinite(contract.margin_posted) && contract.margin_posted >= 0 ? contract.margin_posted : 0;
}

function groupByAccount(items) {
  const groups = items.reduce((result, item) => {
    const holding = item.holding;
    const account = cleanSourceLabel(holding.account) || "Unassigned";
    const key = holding.account_id || account;
    const group = result[key] || {
      account,
      accountId: holding.account_id || "",
      value: 0,
      profit: 0,
      localValues: {},
      symbols: [],
      currencies: new Set(),
      type: holding.account_type || "",
      location: holding.location || "",
    };
    const currency = holding.currency || state.baseCurrency;
    group.hasUnknownValue = Boolean(group.hasUnknownValue || holding.market_value === null);
    group.value += normalizedField(item, "market_value");
    const collateral = typeof financialExternalCollateral === "function" ? financialExternalCollateral(item) : 0;
    const collateralBase = typeof riskStrictBaseValue === "function" ? riskStrictBaseValue(collateral,currency) : normalizedAmount(collateral,currency);
    if(collateralBase === null)group.hasUnknownValue = true;else group.value += collateralBase;
    group.profit += normalizedField(item, "unrealized_profit");
    group.localValues[currency] = (group.localValues[currency] || 0) + Number(holding.market_value || 0);
    group.localValues[currency] += collateral;
    group.symbols.push(holding.symbol);
    group.currencies.add(currency);
    result[key] = group;
    return result;
  }, {});
  portfolioAccounts().forEach((account) => {
    const label = cleanSourceLabel(accountLabel(account)) || account.id || "Unassigned";
    const matchingKey = groups[account.id]
      ? account.id
      : Object.keys(groups).find((key) => groups[key].account === label);
    const cashLocal = accountCashBalance(account);
    const key = matchingKey || account.id || label;
    const group = groups[key] || {
      account: label,
      accountId: account.id || "",
      value: 0,
      profit: 0,
      localValues: {},
      symbols: [],
      currencies: new Set(),
      type: account.type || "",
      location: account.location || "",
    };
    const currency = account.currency || state.baseCurrency;
    group.value += normalizedAmount(cashLocal, currency);
    group.localValues[currency] = (group.localValues[currency] || 0) + cashLocal;
    const loanLocal=typeof accountLoanValue==="function"?accountLoanValue(account):0;
    const loanBase=typeof checkedAccountShareAmount==="function"?checkedAccountShareAmount(loanLocal,currency):null;
    if(loanLocal===null || loanBase===null)group.hasUnknownValue=true;
    else {group.value-=loanBase;group.localValues[currency]-=loanLocal;}
    group.loanLocal=loanLocal;
    group.cashLocal = cashLocal;
    group.cashCurrency = currency;
    group.currencies.add(currency);
    groups[key] = group;
  });
  return Object.values(groups).map((group) => ({ ...group, currencies: [...group.currencies] }));
}

function checkedAccountShareAmount(value, currency) {
  if (!["number", "string"].includes(typeof value) || String(value).trim() === "") return null;
  const amount = Number(value);
  if (!Number.isFinite(amount)) return null;
  if (amount === 0) return 0;
  const base = String(state.baseCurrency || "").trim().toUpperCase();
  const source = String(currency || "").trim().toUpperCase();
  if (!base || !source) return null;
  if (source === base) return amount;
  const validRate = (raw) => ["number", "string"].includes(typeof raw) && String(raw).trim() !== "" && Number.isFinite(Number(raw)) && Number(raw) > 0;
  const direct = state.fxRates?.[`${source}/${base}`];
  const reverse = state.fxRates?.[`${base}/${source}`];
  const converted = validRate(direct) ? amount * Number(direct) : validRate(reverse) ? amount / Number(reverse) : null;
  return converted !== null && Number.isFinite(converted) ? converted : null;
}

function accountShareSnapshot() {
  const unavailable = () => ({ available: false, total: null, shares: new Map() });
  const items = portfolioItems(state.items || []);
  const accounts = portfolioAccounts();
  // Validate every contribution before aggregation, including amounts that
  // offset each other. Never inherit normalizedAmount's missing-FX fallback.
  if (items.some((item) => checkedAccountShareAmount(item.holding.market_value, item.holding.currency) === null)
    || accounts.some((account) => checkedAccountShareAmount(accountCashBalance(account), account.currency) === null
      || typeof accountLoanValue==="function" && checkedAccountShareAmount(accountLoanValue(account),account.currency)===null)) return unavailable();
  const groups = groupByAccount(items);
  const values = groups.map((group) => {
    const amounts = Object.entries(group.localValues || {}).map(([currency, value]) => checkedAccountShareAmount(value, currency));
    return amounts.some((value) => value === null) ? null : amounts.reduce((total, value) => total + value, 0);
  });
  if (values.some((value) => value === null || !Number.isFinite(value))) return unavailable();
  const total = values.reduce((value, amount) => value + amount, 0);
  if (!Number.isFinite(total) || total <= 0) return unavailable();
  const percentages = values.map((value) => value / total * 100);
  if (percentages.some((value) => !Number.isFinite(value))) return unavailable();
  const shares = new Map();
  groups.forEach((group, index) => shares.set(String(group.account), percentages[index]));
  groups.forEach((group, index) => { if (group.accountId) shares.set(String(group.accountId), percentages[index]); });
  return { available: true, total, shares };
}

function accountShareBadge(share) {
  const available = Number.isFinite(share);
  const chartAvailable = available && share >= 0 && share <= 100;
  const label = optionLabel("Share of total accounts");
  const value = available ? `${fmt(share, 1)}%` : optionLabel("Not available");
  const chart = chartAvailable
    ? `<svg class="account-share-ring" viewBox="0 0 28 28" aria-hidden="true" focusable="false"><circle class="account-share-ring-track" cx="14" cy="14" r="11"/><circle class="account-share-ring-value" cx="14" cy="14" r="11" pathLength="100" stroke-dasharray="${share} ${100 - share}"/></svg>`
    : `<span class="account-share-ring-placeholder" aria-hidden="true">${available ? "!" : "—"}</span>`;
  return `<span class="account-risk-portfolio-share" role="group" aria-label="${esc(label)}" title="${esc(label)}">${chart}<bdi dir="auto">${esc(value)}</bdi></span>`;
}

function accountCashBalance(account, asOfDate = null) {
  if (!account) return 0;
  const transactions = state.localTransactions.filter((tx) => String(tx.account_db_id || "") === String(account.id || "")
    && (!asOfDate || String(tx.trade_date || "") <= asOfDate));
  return Number(account.initial_cash || 0) + sum(transactions.map(transactionCashImpact));
}

function accountNativeCashBalance(account) {
  const validNumber = (value) => ["number", "string"].includes(typeof value)
    && String(value).trim() !== "" && Number.isFinite(Number(value));
  const currency = String(account?.currency || "").trim().toUpperCase();
  if (!currency || !validNumber(account?.initial_cash)) return null;
  const parts = Object.fromEntries(new Intl.DateTimeFormat("en", { timeZone: "Asia/Jerusalem", year: "numeric", month: "2-digit", day: "2-digit" })
    .formatToParts(new Date(state.riskAsOf || Date.now())).map((part) => [part.type, part.value]));
  const today = `${parts.year}-${parts.month}-${parts.day}`;
  for (const tx of state.localTransactions || []) {
    if (String(tx.account_db_id || "") !== String(account.id || "")) continue;
    if (!["BUY", "SELL", "SHORT", "DIVIDEND", "INTEREST", "FEE", "CASH_IN", "CASH_OUT"].includes(tx.action)) continue;
    if (!validNumber(tx.quantity) || !validNumber(tx.price) || Number(tx.quantity) < 0 || Number(tx.price) < 0) return null;
    const impact = transactionCashImpact(tx);
    if (!Number.isFinite(impact) || (impact !== 0 && String(tx.currency || "").trim().toUpperCase() !== currency)) return null;
    if (impact !== 0) {
      const day = String(tx.trade_date || "");
      const stamp = Date.parse(`${day}T00:00:00Z`);
      if (!/^\d{4}-\d{2}-\d{2}$/.test(day) || !Number.isFinite(stamp)
        || new Date(stamp).toISOString().slice(0, 10) !== day || day > today) return null;
    }
  }
  const balance = accountCashBalance(account);
  return Number.isFinite(balance) ? balance : null;
}

function accountLoanValue(account) {
  if (!account || !Object.hasOwn(account,"loan_summary")) return 0;
  const loan=account.loan_summary;
  if (!loan || loan.complete!==true || loan.currency!==account.currency
      || typeof loan.total_due!=="number" || !Number.isFinite(loan.total_due) || loan.total_due<0) return null;
  return loan.total_due;
}

function riskLoanAccounts(accounts=state.localAccounts || [],baseCurrency=state.baseCurrency) {
  return accounts.filter(account=>Object.hasOwn(account,"loan_summary")).map(account=>{
    const loan=account.loan_summary || {},native=accountLoanValue(account);
    const convert=value=>typeof value==="number" && Number.isFinite(value) && value>=0
      ?riskStrictBaseValue(value,account.currency,baseCurrency):null;
    return {account_id:String(account.id),currency:account.currency,value:convert(native),
      principal:convert(loan.principal),accrued_interest:convert(loan.accrued_interest),
      annual_interest:convert(loan.annual_interest_estimate),loan_count:loan.loan_count,
      complete:native!==null && loan.complete===true};
  });
}

function accountCashValue(account) {
  if (!account) return 0;
  return Math.max(0, normalizedAmount(accountCashBalance(account), account.currency));
}

function accountRiskCashValue(account) {
  return account ? normalizedAmount(accountCashBalance(account), account.currency) : 0;
}

function accountRecordForHolding(holding) {
  return state.localAccounts.find((account) => account.id === holding.account_id)
    || state.localAccounts.find((account) => cleanSourceLabel(accountLabel(account)) === cleanSourceLabel(holding.account));
}

function assetRiskFactor(item) {
  const h = item.holding || {};
  const asset = String(h.asset_class || h.asset_sub_class || "").toUpperCase();
  const instrument = String(h.asset_sub_class || "").toUpperCase();
  const symbol = String(h.symbol || "").toUpperCase();
  if (["OPTION", "FUTURE", "DERIVATIVE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"].includes(asset) || ["OPTION", "FUTURE", "DERIVATIVE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"].includes(instrument)) return 1;
  if (symbol.includes("3X") || symbol.includes("2X") || symbol.includes("LEVERAGED")) return 1;
  const focus = securityExposureApplicableFocus(item);
  const focusFactors = {
    money_market: 0.12, government_bond: 0.2, investment_grade_bond: 0.35,
    high_yield_bond: 0.6, broad_equity: 0.65, single_country_equity: 0.75,
    sector_equity: 0.8, multi_asset: 0.5, real_estate: 0.7,
    commodity: 0.85, derivative: 1, other: 0.7,
  };
  if (focus && Object.hasOwn(focusFactors, focus)) return focusFactors[focus];
  if (asset === "BOND") return 0.35;
  if (asset === "ETF" || asset === "MUTUALFUND") return 0.45;
  if (["EQUITY", "STOCK", "RSU"].includes(asset)) return 0.65;
  if (["CRYPTO", "COMMODITY", "OTHER"].includes(asset)) return 0.85;
  return 0.7;
}

function clamp(value, min, max) {
  return Math.min(Math.max(Number(value || 0), min), max);
}

function holdingValuePct(item, totalValue) {
  return totalValue > 0 ? Math.abs(normalizedField(item, "market_value")) / totalValue * 100 : 0;
}

function derivativeHolding(item) {
  const h = item.holding || {};
  const asset = String(h.asset_class || "").toUpperCase();
  const instrument = String(h.asset_sub_class || "").toUpperCase();
  return ["OPTION", "FUTURE", "DERIVATIVE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"].includes(asset) || ["OPTION", "FUTURE", "DERIVATIVE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"].includes(instrument);
}

function diversifiedFund(item) {
  const h = item.holding || {};
  const asset = String(h.asset_class || "").toUpperCase();
  const symbol = String(h.symbol || "").toUpperCase();
  const industry = String(item.industry || h.industry || h.sector || "").toLowerCase();
  if (!["ETF", "MUTUALFUND"].includes(asset)) return false;
  if (derivativeHolding(item)) return false;
  const focus = item.exposure_profile?.asset_focus;
  if (focus) {
    const sector = String(item.exposure_profile.sector_exposure || "").trim().toLowerCase();
    return (!sector || sector === "broad market")
      && ["broad_equity", "multi_asset", "money_market", "government_bond", "investment_grade_bond"].includes(focus);
  }
  if (industry.includes("sector") || industry.includes("industry")) return false;
  return !/(ARKK|SOXX|XLK|XLE|XLF|XLV|XLI|XLY|XLP|XLU|XLB|XLC|XBI|KWEB|TAN|ICLN|SMH)/.test(symbol);
}

function industryLabel(item) {
  const h = item.holding || {};
  const asset = String(h.asset_class || "").toUpperCase();
  const instrument = String(h.asset_sub_class || "").toUpperCase();
  if (asset === "BOND" || instrument === "BOND") return "Bonds";
  if (item.industry_source === "manual") return String(item.industry || "").trim();
  if (item.exposure_profile?.sector_exposure) return item.exposure_profile.sector_exposure;
  if (securityExposureApplicableFocus(item) === "money_market") return "Money market";
  if (diversifiedFund(item)) return "Diversified fund";
  return String(item.industry || h.industry || h.sector || "").trim();
}

function issuerLabel(item) {
  const h = item.holding || {};
  return String(h.symbol || h.name || "Unknown").trim().toUpperCase();
}

function countryLabel(item) {
  const h = item.holding || {};
  const fund = ["ETF", "MUTUALFUND"].includes(String(h.asset_class || "").toUpperCase());
  if (fund) return item.exposure_profile?.asset_focus === "single_country_equity"
    ? String(item.exposure_profile.geography || "").trim() : "";
  if (item.exposure_profile?.geography) return item.exposure_profile.geography;
  return String(h.country || h.location || "").trim();
}

function economicCurrencyExposure(item) {
  const h = item.holding || {};
  const profile = item.exposure_profile;
  const fund = ["ETF", "MUTUALFUND"].includes(String(h.asset_class || "").toUpperCase());
  if (!profile && !fund) return { allocations: [{ currency: h.currency || state.baseCurrency, percent: 100 }], unknownPercent: 0 };
  const enteredAllocations = profile?.currency_exposures || [];
  // A named FX exposure is a complete allocation when the user has not supplied
  // a detailed split. This avoids making users enter the same currency twice.
  const allocations = profile?.fx_basis === "unknown" ? []
    : (enteredAllocations.length
      ? enteredAllocations
      : (profile?.fx_reference_currency
        ? [{ currency: profile.fx_reference_currency, percent: 100 }]
        : []));
  return { allocations, unknownPercent: Math.max(0, 100 - sum(allocations.map((row) => Number(row.percent || 0)))) };
}

function volatilityProxy(item) {
  const h = item.holding || {};
  const range = item.price_ranges?.["1y"] || {};
  const high = Number(range.high || 0);
  const low = Number(range.min || 0);
  const current = Number(range.current || h.market_value / Math.max(Math.abs(Number(h.quantity || 0)), 1) || 0);
  if (high > 0 && low > 0 && current > 0 && high >= low) {
    return clamp(((high - low) / current) * 100, 0, 120);
  }
  if (derivativeHolding(item)) return 90;
  const asset = String(h.asset_class || "").toUpperCase();
  if (asset === "BOND") return 14;
  if (securityExposureApplicableFocus(item) === "money_market") return 12;
  if (asset === "ETF" || asset === "MUTUALFUND") return diversifiedFund(item) ? 24 : 36;
  if (["EQUITY", "STOCK", "RSU"].includes(asset)) return 48;
  return 55;
}

function personHorizonYears(person) {
  const age = Number(person?.age || ageFromBirthDate(person?.birth_date));
  if (!age) return null;
  return Math.max(0, Number(person?.retire_age || 67) - age);
}

function accountHorizonYears(account) {
  const horizons = (account?.persons || []).map(personHorizonYears).filter((value) => value !== null);
  if (horizons.length) return Math.min(...horizons);
  if (account?.type === "Long-Term Savings") return 15;
  return null;
}

function riskBand(score) {
  // Legacy index labels retain their frozen bands.
  if (!Number.isFinite(score)) return {key:"incomplete",label:optionLabel("Incomplete"),symbol:"—"};
  let band;
  if (score <= 20) band = { key: "low", label: "Low", symbol: "●" };
  else if (score <= 40) band = { key: "moderate", label: "Moderate", symbol: "◆" };
  else if (score <= 60) band = { key: "elevated", label: "Elevated", symbol: "▲" };
  else if (score <= 80) band = { key: "high", label: "High", symbol: "⬟" };
  else band = { key: "extreme", label: "Extreme", symbol: "!" };
  return { ...band, label: optionLabel(band.label) };
}

function riskAllocationBand(item) {
  const asset=String(item.holding?.asset_class || "").toUpperCase();
  if (derivativeHolding(item)) return "high";
  const focus=securityExposureApplicableFocus(item);
  if (focus === "money_market") return "no-risk";
  if (asset === "BOND" || ["government_bond","investment_grade_bond","high_yield_bond"].includes(focus)) return "low";
  return ["ETF","MUTUALFUND"].includes(asset) ? "medium" : "high";
}

function riskAllocationForItems(items, options = {}) {
  const cash = Math.max(0, Number(options.cash || 0));
  const cashCurrency = String(options.cashCurrency || state.baseCurrency || "").toUpperCase();
  const baseCurrency = String(state.baseCurrency || "").toUpperCase();
  const bands = [
    { key: "no-risk", label: "Cash and money market", value: cash },
    { key: "low", label: "Bonds", value: 0 },
    { key: "medium", label: "Funds", value: 0 },
    { key: "high", label: "Shares and other assets", value: 0 },
  ];
  const byKey = Object.fromEntries(bands.map((band) => [band.key, band]));
  (items || []).forEach((item) => {
    byKey[riskAllocationBand(item)].value += Math.abs(normalizedField(item, "market_value"));
  });
  const total = sum(bands.map((band) => band.value));
  let allocatedPercent = 0;
  return {
    total,
    bands: bands.map((band, index) => {
      const percent = total
        ? (index === bands.length - 1 ? Math.max(0, 100 - allocatedPercent) : Math.round(band.value / total * 1000) / 10)
        : 0;
      allocatedPercent += percent;
      return { ...band, percent };
    }),
  };
}

function riskBadge(risk) {
  if (!risk) return "";
  if (Number.isFinite(risk.score) && (risk.score < 0 || risk.score > 100)) return "";
  if (!["portfolio-risk-v3", "portfolio-risk-v4"].includes(risk.model) && !Number.isFinite(risk.score)) return "";
  const current = risk.model === "portfolio-risk-v4";
  const presentation = ["portfolio-risk-v3", "portfolio-risk-v4"].includes(risk.model) && typeof stressRiskDisplay === "function" ? stressRiskDisplay(risk) : null;
  const estimate = !Number.isFinite(risk.score) && Number.isFinite(risk.estimated_score);
  const number = presentation ? presentation.number : current ? (Number.isFinite(risk.score) || estimate) && Number.isFinite(risk.loss_pct) ? risk.loss_pct : null : Number.isFinite(risk.score) ? risk.score : estimate ? risk.estimated_score : null;
  const metricLabel = (current ? presentation?.scoreLabel : presentation?.metricLabel) || optionLabel(current ? "Stress-loss score" : "Risk");
  const band = current ? {key:Number.isFinite(number) ? "stress" : "incomplete",label:metricLabel,symbol:presentation?.nonpositiveEquity ? "!" : ""}
    : presentation?.unknownScope ? {key:"incomplete",label:optionLabel("Uncertain scope"),symbol:"⚠"}
    : presentation?.ceiling ? {key:"incomplete",label:optionLabel("Precautionary ceiling"),symbol:"⚠"} : riskBand(number);
  const value = presentation ? current ? presentation.scoreValue : presentation.fullValue : number === null ? optionLabel("Incomplete") : `${estimate && !current ? "~" : ""}${current ? Math.min(100,Math.round(number+1e-10)) : number}`;
  const status = presentation ? presentation.statusLabel : estimate ? optionLabel("Estimate") : "";
  const missing = presentation?.missing === true || current && ((risk.gaps || []).length > 0 || risk.coverage?.complete === false);
  const colorScore = Math.round(presentation?.compatibilityScore ?? risk.score ?? risk.estimated_score);
  const colorBand = current && Number.isFinite(number)
    ? ` risk-${colorScore <= 10 ? "low" : colorScore <= 30 ? "moderate" : colorScore <= 50 ? "elevated" : colorScore <= 70 ? "high" : "extreme"}` : "";
  const label = `${metricLabel}: ${value}${status ? ` · ${status}` : ""}${missing && status !== optionLabel("Partial data") ? ` · ${optionLabel("Partial data")}` : ""}${current ? "" : ` · ${band.label}`}`;
  const sections = typeof stressRiskExplanationSections === "function" ? stressRiskExplanationSections(risk) : null;
  const sectionData = Array.isArray(sections) && sections.length ? ` data-risk-explanation-sections="${esc(JSON.stringify(sections))}"` : "";
  return `<button class="risk-badge risk-${band.key}${colorBand}${missing ? " has-missing-risk-data" : ""}${presentation?.nonpositiveEquity ? " risk-funding-boundary" : ""}" type="button" data-risk-badge="${esc(risk.label || presentation?.metricLabel || "Risk")}" data-risk-explanation="${esc(riskTooltip(risk))}"${sectionData} aria-label="${esc(label)}" aria-describedby="riskBadgeExplanation"><b><bdi dir="ltr">${esc(value)}</bdi></b>${missing ? '<span class="risk-data-warning" aria-hidden="true">⚠</span>' : ""}${status ? `<small class="risk-data-status">${esc(status)}</small>` : ""}</button>`;
}

function riskTooltip(risk) {
  if (["portfolio-risk-v3", "portfolio-risk-v4"].includes(risk?.model) && typeof stressRiskTooltip === "function") return stressRiskTooltip(risk);
  const band = riskBand(risk.score);
  const meaning = "This is a model-based risk estimate, not a probability or forecast of loss.";
  const componentSpecs = [
    ["concentration", "Concentration", 16],
    ["asset_mix", "Asset mix", 14],
    ["currency", "Currency exposure", 10],
    ["industry", "Industry concentration", 10],
    ["cash", "Cash buffer", 7],
    ["derivatives", "Options, futures and leverage", 10],
    ["volatility", "Volatility", 10],
    ["horizon", "Investment horizon", 10],
    ["issuer_country", "Issuer and country concentration", 8],
    ["data_quality", "Missing data", 5],
    ["borrowing", "Borrowing adjustment", 100],
  ];
  const simpleDriver = (driver) => {
    const text = String(driver || "");
    if (text.startsWith("Top holding ")) return `the largest single holding is ${text.slice(12)} of total value, including cash`;
    if (text.startsWith("Holding weight ")) return `this holding is ${text.slice(15)} of the portfolio`;
    if (text.startsWith("Foreign currency ")) return `${text.slice(17)} is exposed to foreign currencies`;
    if (text.startsWith("Options/futures/leverage ")) return `${text.slice(25)} uses options, futures, or leverage`;
    if (text.startsWith("1Y volatility proxy ")) return `its recent price movement is about ${text.slice(20)}`;
    if (text.startsWith("Horizon ")) return `the investment horizon is ${text.slice(8)}`;
    if (text.startsWith("Issuer concentration ")) return `one issuer represents ${text.slice(21)}`;
    if (text.startsWith("Symbol concentration ")) return `after combining holdings with the same symbol, one security is ${text.slice(21)} of securities value, excluding cash`;
    if (text.startsWith("Country concentration ")) return `one country represents ${text.slice(22)}`;
    if (text.startsWith("Low cash ")) return `the cash buffer is low (${text.slice(9)})`;
    if (text.startsWith("High cash ")) return `a large share is held in cash (${text.slice(10)})`;
    if (text.startsWith("Missing industry ")) return `industry information is missing for ${text.slice(17)}`;
    if (text.startsWith("Unknown FX exposure ")) return `currency exposure is unknown for ${text.slice(20)} of the portfolio`;
    if (text.startsWith("Asset factor ")) return "its asset type carries market risk";
    if (text === "Non-positive net equity") return optionLabel("Non-positive net equity is scored as extreme risk.");
    if (text === "ETF/fund treated as diversified proxy") return "the fund is treated as diversified";
    if (text === "Option/future/leveraged instrument") return "it uses an option, future, or leveraged instrument";
    if (text.startsWith("Missing ")) {
      const missingField = text.slice(8).trim();
      return state.language === "he"
        ? `היעדר נתוני ${optionLabel(missingField)} מקטין את ודאות האומדן`
        : `Missing ${missingField.toLowerCase()} data makes the estimate less certain`;
    }
    return text.toLowerCase();
  };
  const drivers = (risk.drivers || []).slice(0, 4).map(simpleDriver).map(optionLabel);
  const components = risk.show_component_breakdown === false ? [] : componentSpecs
    .filter(([key]) => risk.components && Number.isFinite(Number(risk.components[key])) && (key !== "borrowing" || risk.cash_debt > 0))
    .map(([key, label, maximum]) => key === "borrowing" ? `${optionLabel(label)}: +${fmt(risk.components[key], 1)}`
      : `${optionLabel(label)}: ${fmt(risk.components[key], 1)}/${maximum}`);
  const title = state.language === "he"
    ? `${optionLabel("Risk")} ${band.label} · ${risk.score}`
    : `${band.label} risk · ${risk.score}`;
  return [
    title,
    optionLabel(meaning),
    ...(risk.cash_debt > 0 ? [optionLabel("Negative cash is modeled as borrowing and increases the risk score."),
      risk.net_equity > 0 ? `${optionLabel("Borrowing / net equity")}: ${fmt(risk.cash_debt / risk.net_equity * 100, 1)}%`
        : optionLabel("Non-positive net equity is scored as extreme risk.")] : []),
    ...(components.length ? ["", optionLabel("Components:"), ...components.map((component) => `• ${component}`)] : []),
    "",
    optionLabel("Main reasons:"),
    ...(drivers.length ? drivers.map((driver) => `• ${driver}`) : [`• ${optionLabel("No single factor stands out")}`]),
    ...(typeof riskMissingDataTooltipLines === "function" ? riskMissingDataTooltipLines(risk.quality_details, state.language, { compact: true }) : []),
  ].join("\n");
}


function riskStrictBaseValue(value, currency, baseCurrency = state.baseCurrency) {
  if (typeof value !== "number" || !Number.isFinite(value)) return null;
  const source = String(currency || "").toUpperCase(), base = String(baseCurrency || "").toUpperCase();
  if (!source || !base) return value === 0 ? 0 : null;
  if (source === base || value === 0) return value;
  const direct = state.fxRates?.[`${source}/${base}`], reverse = state.fxRates?.[`${base}/${source}`];
  const rate = Number.isFinite(direct) && direct > 0 ? direct : Number.isFinite(reverse) && reverse > 0 ? 1/reverse : null;
  return rate === null ? null : value * rate;
}

function financialRiskSourceIssues(items,options={}) {
  if (Object.hasOwn(options,"sourceIssues")) return options.sourceIssues || [];
  const ids=new Set([...(options.cashAccounts || []).map(a=>String(a.account_id)),...(items || []).map(i=>String(i.holding?.account_id || ""))]);
  const parts=Object.fromEntries(new Intl.DateTimeFormat("en",{timeZone:"Asia/Jerusalem",year:"numeric",month:"2-digit",day:"2-digit"})
    .formatToParts(new Date(options.asOf || state.riskAsOf || Date.now())).map(p=>[p.type,p.value]));
  const today=`${parts.year}-${parts.month}-${parts.day}`;
  const pending=(options.transactions || state.localTransactions || []).some(tx=>(!ids.size || ids.has(String(tx.account_db_id)))
    && ["ADD","REMOVE","BUY","SELL","SHORT"].includes(tx.action) && typeof tx.trade_date === "string" && tx.trade_date>today);
  const explicit=state.financialSourceIssues || [];
  const explicitApplies=!state.financialSourceAccounts?.length || state.financialSourceAccounts.some(id=>!ids.size || ids.has(String(id)));
  return pending || explicitApplies && explicit.includes("future_transactions") ? ["future_transactions"] : [];
}

function riskScoreForItems(items, options = {}) {
  const model = typeof PortfolioStressRisk !== "undefined" ? PortfolioStressRisk : globalThis.PortfolioStressRisk;
  const baseCurrency = options.baseCurrency || state.baseCurrency;
  const normalizeField = options.normalizeField || ((item, field) => riskStrictBaseValue(item.holding?.[field], item.holding?.currency, baseCurrency));
  const settings = { sourceRevision:state.riskRevision, ...options, baseCurrency, normalizeField, asOf: options.asOf || state.riskAsOf || new Date().toISOString() };
  if (!model) return { model:"portfolio-risk-v4", score_unit:"percent_capital_loss", score_scale:"stress-loss-percent-v1", scenario_horizon:"instantaneous_revaluation", status:"incomplete", score:null, estimated_score:null,
    provisional_model:"portfolio-risk-provisional-v3", provisional_score:null,
    provisional_basis:"asset_aware_scenarios", provisional_loss:null, provisional_loss_pct:null, provisional_known_loss_pct:null, provisional_net_equity:null,
    provisional_proxy_gross:null, provisional_assumptions:[], provisional_scope:"known_values", provisional_range:{min:0,max:100},
    label:options.label || "Portfolio risk", gaps:[{code:"parameters_unavailable"}], components:{}, quality_details:[], position_risks:new Map() };
  if (!Object.hasOwn(settings,"loanAccounts") && typeof riskLoanAccounts==="function" && Array.isArray(options.cashAccounts)) {
    const ids=new Set(options.cashAccounts.map(row=>String(row.account_id)));
    const loans=riskLoanAccounts((state.localAccounts || []).filter(account=>ids.has(String(account.id))),baseCurrency);
    if(loans.length)settings.loanAccounts=loans;
  }
  settings.sourceIssues = typeof financialRiskSourceIssues === "function" ? financialRiskSourceIssues(items,settings) : options.sourceIssues || [];
  const risk = model.calculate(items || [], settings);
  if (typeof PortfolioFinancialRisk !== "undefined") risk.assessment = PortfolioFinancialRisk.calculate(items || [], {
    ...settings, sourceRevision:options.financialRevision || options.sourceRevision || state.financialRevision || settings.sourceRevision,
    sourceIssues:settings.sourceIssues,
    funding:options.funding || state.financialFunding || {}, fxHistory:options.fxHistory || state.financialFxHistory || {},
    selection:options.selection === undefined ? (typeof financialRiskSelection === "function" ? financialRiskSelection() : PortfolioFinancialRisk.DEFAULT_SELECTION) : options.selection,
    convertAmount:options.convertAmount || ((value,currency)=>riskStrictBaseValue(value,currency,baseCurrency)),
  });
  if(risk.assessment?.credit_coverage)risk.coverage={...risk.coverage,credit_research:risk.assessment.credit_coverage};
  if (risk.assessment?.gaps?.some(row=>row.code === "source_positions_unknown")) {
    Object.assign(risk,{status:"incomplete",score:null,estimated_score:null,provisional_model:null,provisional_score:null,
      loss_pct:null,stress_loss:null,partial_stress_loss:null,worst_scenario:null,net_equity:null,cash_pct:null,components:{},scenarios:[],
      coverage:{...risk.coverage,complete:false,covered_value_percent:null},gaps:[...(risk.gaps || []),{code:"future_transactions"}]});
  }
  risk.position_risks = new Map((items || []).map(item => {
    const intrinsic={...item,holding:{...item.holding,market_value:Math.abs(item.holding?.market_value),quantity:Math.abs(item.holding?.quantity)}};
    const contribution=risk.position_contributions?.find(row=>row.security_key === (item.stress_risk?.security_key || "") && row.symbol === (item.holding?.symbol || "") && String(row.account_id) === String(item.holding?.account_id || ""));
    return [item,{...model.calculate([intrinsic], {...settings,cash:0,cashDebt:0,cashAccounts:[],loanAccounts:undefined}),
      intrinsic:true,contribution,label:`${item.holding?.symbol || ""} holding risk`}];
  }));
  return risk;
}

function portfolioRiskSnapshot(items) {
  const accounts = portfolioAccounts();
  const byId = new Map(accounts.map(account => [String(account.id), account]));
  const grouped = new Map();
  for (const item of items || []) {
    const key = String(item.holding?.account_id || "Unassigned");
    if (!grouped.has(key)) grouped.set(key, []);
    grouped.get(key).push(item);
  }
  const cashAccounts = accounts.map(account => {
    const native = accountNativeCashBalance(account);
    return { account_id:String(account.id), currency:account.currency,
      value:riskStrictBaseValue(native, account.currency, state.baseCurrency) };
  });
  for (const cash of cashAccounts) {
    const loan=typeof accountLoanValue==="function"?accountLoanValue(byId.get(cash.account_id)):0;
    if ((cash.value!==0 || loan!==0) && !grouped.has(cash.account_id)) grouped.set(cash.account_id,[]);
  }
  const accountRisks = [...grouped].map(([key, rows]) => {
    const account = byId.get(key), cash = cashAccounts.find(row => row.account_id === key) || {value:null,currency:account?.currency};
    const label = account ? cleanSourceLabel(accountLabel(account)) : key;
    const knownValues = rows.map(item => riskStrictBaseValue(item.holding?.market_value, item.holding?.currency, state.baseCurrency));
    return { key, account:label, value:sum(knownValues.filter(Number.isFinite).map(Math.abs)) + Math.max(0,cash.value || 0),
      horizonYears:accountHorizonYears(account),
      risk:riskScoreForItems(rows, {label:`${label} risk`,cash:cash.value,cashCurrency:cash.currency,cashAccounts:[cash]}),
      allocation:riskAllocationForItems(rows, {cash:cash.value,cashCurrency:cash.currency}) };
  });
  const totalRisk = riskScoreForItems(items || [], {label:"Total portfolio stress loss",cashAccounts});
  totalRisk.scope = "securities_and_cash";
  totalRisk.coverage ||= {complete:false,covered_value_percent:null};
  totalRisk.coverage.unmodeled_savings_count = (state.localFunds || []).length;
  totalRisk.coverage.whole_wealth_available = !(state.localFunds || []).length;
  return { total:totalRisk, accounts:accountRisks };
}

function cleanSourceLabel(value) {
  const legacyName = String.fromCharCode(71, 104, 111, 115, 116, 102, 111, 108, 105, 111);
  return String(value || "").replace(new RegExp(legacyName, "gi"), "").replace(/import-/gi, "").replace(/\s+/g, " ").trim().replace(/^[\s-]+|[\s-]+$/g, "");
}

function providerDisplayName(value) {
  const key = String(value || "").toLowerCase().replace(/[.\s-]+/g, "_");
  const names = {
    yahoo: "Yahoo",
    yahoo_finance: "Yahoo",
    google: "Google",
    google_finance: "Google",
    alpha_vantage: "Alpha Vantage",
    financial_modeling_prep: "FMP",
    fmp: "FMP",
    stooq: "Stooq",
    sec_company_facts: "SEC",
    sec_company_tickers: "SEC",
    external_import_market_data: "Import DB",
    local_portfolio: "Local portfolio",
    local: "Local",
    manual: "Manual",
  };
  return optionLabel(names[key] || cleanSourceLabel(value));
}

function isProviderName(value) {
  const key = String(value || "").toLowerCase().replace(/[.\s-]+/g, "_");
  return [
    "yahoo",
    "yahoo_finance",
    "google",
    "google_finance",
    "alpha_vantage",
    "financial_modeling_prep",
    "fmp",
    "stooq",
    "sec_company_facts",
    "sec_company_tickers",
    "external_import_market_data",
    "local",
  ].includes(key);
}

function holdingMarketKey(h) {
  return h.platform || h.stock_market || h.data_source || "MANUAL";
}

function stockMarketDisplay(h, marketKey = "", exchange = "") {
  const candidate = [h.stock_market, exchange, marketKey].find((value) => String(value || "").trim() && !isProviderName(value));
  return candidate ? cleanSourceLabel(candidate).toUpperCase() : optionLabel("Not available");
}

function dataProviderDisplay(item, h, marketKey = "") {
  if (item.market_data?.security && ["treasury_direct", "finnhub"].includes(item.market_data.provider)) return bondReferenceProvider(item.market_data.provider);
  if (item.valuation_price_provider === "maya") return "MAYA";
  if (item.valuation_price_provider === "eodhd") return "EODHD";
  if (item.valuation_price_provider === "manual") return providerDisplayName("manual");
  if (["treasury_direct", "finnhub"].includes(item.valuation_price_provider)) return bondReferenceProvider(item.valuation_price_provider);
  if (isProviderName(marketKey)) return providerDisplayName(marketKey);
  const usable = Object.entries(item.provider_status || {}).filter(([key, value]) => (
    ["ok", "stale"].some((stateName) => String(value).toLowerCase().includes(stateName)) && key.includes(".")
  ));
  const provider = usable.find(([key, value]) => key.startsWith("prices.") && String(value).toLowerCase() === "ok")
    || usable.find(([key]) => key.startsWith("prices."))
    || usable.find(([, value]) => String(value).toLowerCase() === "ok")
    || usable[0];
  if (provider) return providerDisplayName(provider[0].split(".").pop());
  if (h.data_source && h.data_source !== "LOCAL") return providerDisplayName(h.data_source);
  return providerDisplayName(h.data_source || "local");
}

function bestCurrencyTotal(totals) {
  const entries = Object.entries(totals);
  if (!entries.length) return ["USD", 0];
  return entries.sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))[0];
}

function trendClass(direction) {
  if (direction === "up") return "up";
  if (direction === "down") return "down";
  return "neutral";
}

function changeClass(value) {
  const number = Number(value || 0);
  if (number > 0) return "up";
  if (number < 0) return "down";
  return "neutral";
}

function changeText(value) {
  const number = Number(value || 0);
  if (number > 0) return "Up";
  if (number < 0) return "Down";
  return "Flat";
}

function trendText(direction) {
  if (direction === "up") return "Up";
  if (direction === "down") return "Down";
  if (direction === "flat") return "Flat";
  return "Missing";
}

function seriesDate(trend, offset) {
  const series = trend?.series || [];
  const row = series[series.length - offset];
  return formatDate(row?.date || "");
}

function formatMetricValue(value, kind, currency) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "Not available";
  if (kind === "dividend") return `${money(value, currency, 2)} / ${t("share")}`;
  if (kind === "percent") return pct(Number(value) * 100);
  return compactNumber(value);
}

function analyticsStateCell(label, state, message) {
  const failed = state === "error";
  return `<div class="metric-cell analytics-state-cell"><div class="metric-head"><span class="metric-name">${esc(t(label))}</span><span class="metric-pill ${failed ? "warn" : "neutral"}">${esc(t(failed ? "Update failed" : "Loading"))}</span></div><small>${esc(t(message))}</small></div>`;
}

function trendCell(trend, label, { kind = "number", currency = "USD", marketCap = null, displayPercent = false } = {}) {
  if (["pending", "error"].includes(trend?.state)) return analyticsStateCell(label, trend.state, trend.state === "pending" ? "Loading financial data" : "Financial data could not be updated");
  if (!trend || trend.state === "missing") {
    const message = trend?.message || `Provider did not return enough ${label.toLowerCase()} history`;
    return `<div class="metric-cell missing-state" title="${esc(message)}">
      <div class="metric-head">
        <span class="metric-name">${esc(label)}</span>
        <span class="metric-pill warn">Missing</span>
      </div>
      <div class="metric-row"><span>Status</span><b>Missing data</b></div>
      ${marketCap ? `<div class="metric-row"><span>Market cap</span><b>${compactMoney(marketCap, currency)}</b></div>` : ""}
      <small>${esc(message)}</small>
    </div>`;
  }
  const currentDate = seriesDate(trend, 1);
  const previousDate = seriesDate(trend, 2);
  const numericChange = typeof trend.percent_change === "number" && Number.isFinite(trend.percent_change);
  const percentClass = displayPercent && !numericChange ? "warn" : changeClass(trend.percent_change);
  const changeLabel = !numericChange ? t("Not available")
    : trend.percent_change !== 0 && Math.abs(trend.percent_change) < 0.01
      ? `${trend.percent_change > 0 ? "+" : "−"}<0.01%`
      : `${trend.percent_change > 0 ? "+" : ""}${pct(trend.percent_change)}`;
  return `<div class="metric-cell">
    <div class="metric-head">
      <span class="metric-name">${esc(label)}</span>
      <span class="metric-pill ${percentClass}">${displayPercent ? `<bdi dir="${numericChange ? "ltr" : "auto"}">${esc(changeLabel)}</bdi>` : esc(changeText(trend.percent_change))}</span>
    </div>
    <div class="metric-row"><span>Current</span><b>${esc(formatMetricValue(trend.current, kind, currency))}</b>${currentDate ? `<em>${esc(currentDate)}</em>` : ""}</div>
    <div class="metric-row"><span>Previous</span><b>${esc(formatMetricValue(trend.previous, kind, currency))}</b>${previousDate ? `<em>${esc(previousDate)}</em>` : ""}</div>
    <div class="metric-row"><span>Change</span><b class="${percentClass}">${displayPercent ? `<bdi dir="${numericChange ? "ltr" : "auto"}">${esc(changeLabel)}</bdi>` : pct(trend.percent_change)}</b></div>
    ${marketCap ? `<div class="metric-row"><span>Market cap</span><b>${compactMoney(marketCap, currency)}</b></div>` : ""}
  </div>`;
}

function rangeCell(range, currency) {
  if (["pending", "error"].includes(range?.state)) return analyticsStateCell("Price range", range.state, range.state === "pending" ? "Loading price history" : "Price history could not be updated");
  if (range.state !== "ok" && range.state !== "partial") {
    return `<div class="metric-cell missing-state">
      <div class="metric-head">
        <span class="metric-name">Price range</span>
        <span class="metric-pill warn">Missing</span>
      </div>
      <div class="metric-row"><span>Status</span><b>No price history</b></div>
      <small>${esc(range.message || "Provider has no 1Y price data")}</small>
    </div>`;
  }
  return `<div class="metric-cell">
    <div class="metric-head">
      <span class="metric-name">High / Low</span>
      ${range.state === "partial" ? '<span class="metric-pill warn">Partial</span>' : '<span class="metric-pill ok">Data available</span>'}
    </div>
    <div class="metric-row"><span>High</span><b>${money(range.high, currency)}</b>${range.high_date ? `<em>${esc(formatDate(range.high_date))}</em>` : ""}</div>
    <div class="metric-row"><span>Low</span><b>${money(range.min, currency)}</b>${range.min_date ? `<em>${esc(formatDate(range.min_date))}</em>` : ""}</div>
    ${range.state === "partial" ? `<small class="warn-text">${esc(range.message)}</small>` : ""}
  </div>`;
}

function technicalsCell(sr, movingAverage, currency, maPeriod) {
  if (["pending", "error"].includes(sr?.state)) return analyticsStateCell("Technicals", sr.state, sr.state === "pending" ? "Loading price history" : "Price history could not be updated");
  if (sr.state !== "ok") {
    return `<div class="metric-cell missing-state">
      <div class="metric-head">
        <span class="metric-name">Technicals</span>
        <span class="metric-pill warn">Missing</span>
      </div>
      <div class="metric-row"><span>Status</span><b>No levels</b></div>
      <small>${esc(sr.message || "Not enough price history for support/resistance")}</small>
    </div>`;
  }
  return `<div class="metric-cell">
    <div class="metric-head">
      <span class="metric-name">Support / resistance</span>
    </div>
    <div class="metric-row"><span>Support</span><b>${money(sr.support.price, currency)}</b></div>
    <div class="metric-row"><span>Resistance</span><b>${money(sr.resistance.price, currency)}</b></div>
    <div class="metric-row"><span>MA ${esc(maPeriod)}</span><b>${movingAverage.state === "ok" ? money(movingAverage.value, currency, 2) : esc(movingAverage.message || "Not available")}</b></div>
  </div>`;
}

function providerStatusHint(providerStatus) {
  const entries = Object.entries(providerStatus || {});
  const okProviders = [...new Set(entries
    .filter(([, value]) => String(value).toLowerCase() === "ok")
    .map(([key]) => providerDisplayName(key.split(".").pop())))];
  const staleProviders = [...new Set(entries
    .filter(([, value]) => String(value).toLowerCase().includes("stale") || value === "cached")
    .map(([key]) => providerDisplayName(key.split(".").pop())))];
  const failedProviders = [...new Set(entries
    .filter(([, value]) => String(value).toLowerCase().includes("error"))
    .map(([key]) => providerDisplayName(key.split(".").pop())))];
  const missingKeyProviders = [...new Set(entries
    .filter(([, value]) => String(value).toLowerCase().includes("api key"))
    .map(([key]) => providerDisplayName(key.split(".").pop())))];
  if (staleProviders.length) return `Saved local history: ${staleProviders.slice(0, 2).join(", ")}${staleProviders.length > 2 ? ` +${staleProviders.length - 2}` : ""}`;
  if (okProviders.length) return `Data from ${okProviders.slice(0, 2).join(", ")}${okProviders.length > 2 ? ` +${okProviders.length - 2}` : ""}`;
  if (missingKeyProviders.length) return `Missing key: ${missingKeyProviders.slice(0, 2).join(", ")}`;
  if (failedProviders.length) return `Fallback failed: ${failedProviders.slice(0, 2).join(", ")}`;
  const values = entries.map(([, value]) => String(value));
  if (values.some((value) => value.toLowerCase().includes("missing"))) return "Some provider fields missing";
  return "";
}

function dataGapStatus(item, label = "") {
  if (["queued", "updating", "refreshing"].includes(item.analytics_state)) return "updating";
  if (item.analytics_state === "failed") return "failed";
  const metric = item[{ income: "income_trend", profit: "profit_trend", dividend: "dividend_trend", "profit/market cap": "profit_market_cap_trend" }[label]];
  const states = label === "price history" ? Object.values(item.price_ranges || {}).map((row) => row.state) : [metric?.state];
  if (states.includes("pending")) return "updating";
  if (states.includes("error")) return "failed";
  return "missing";
}

function dataGapDetails(item) {
  return [...new Set(item.missing || [])].map((label) => {
    let reason = "";
    const status = dataGapStatus(item, label);
    const metric = item[{
      income: "income_trend", profit: "profit_trend", dividend: "dividend_trend", "profit/market cap": "profit_market_cap_trend",
    }[label]];
    if (status === "failed") reason = label === "price history" ? "Price history could not be updated" : label === "industry" ? "The latest analytics update is incomplete. Refresh the portfolio to retry." : "Financial data could not be updated";
    else if (status === "updating") reason = label === "price history" ? "Loading price history" : label === "industry" ? "Updating analytics" : "Loading financial data";
    else if (label === "dividend") reason = metric?.series?.length
      ? "At least two years of dividend history are needed."
      : "No dividend history was returned. This does not confirm a zero dividend.";
    else if (label === "profit/market cap") reason = !item.market_cap
      ? "Market capitalization is unavailable, so profit / market cap cannot be calculated."
      : "At least two annual profit reports are needed.";
    else if (label === "income") reason = "At least two annual revenue reports are needed.";
    else if (label === "profit") reason = "At least two annual profit reports are needed.";
    else if (label === "price history") reason = "No price history is available.";
    else if (label === "industry") reason = "No industry classification is available.";
    return { label, reason, status };
  });
}

function dataGapTooltip(item) {
  const reasons = dataGapDetails(item).map(({ label, reason }) => `• ${optionLabel(label)}${reason ? `: ${t(reason)}` : ""}`);
  const outcome = aiOutcomeFor(item);
  const route = securityDataRouteHint(item);
  return [t("Missing data"), ...reasons, ...(route ? [route] : []), ...(outcome ? [`${t("Last AI research")}: ${aiOutcomeMessage(outcome)}`] : [])].join("\n");
}

function securityDataRouteHint(item) {
  const route = item.api_data_route;
  if (!route?.owner) return "";
  const names = { maya: "MAYA", treasury_direct: "TreasuryDirect", finnhub: "Finnhub", eodhd: "EODHD", alpha_vantage: "Alpha Vantage", financial_modeling_prep: "FMP", nasdaq_quote: "Nasdaq", stooq: "Stooq", sec_company_facts: "SEC", yahoo_finance: "Yahoo Finance" };
  const provider = names[route.provider] ? ` · ${names[route.provider]}` : "";
  if (route.owner === "api") {
    if (route.configured === false || route.coverage === "not_configured" || ["api_not_configured", "configuration_required"].includes(route.reason)) {
      return `${t("API configuration required")}${provider}\n${t("Set up the price provider, then use dashboard Refresh for prices. Public-source company rating research is separate.")}`;
    }
    if (route.coverage === "unsupported" || route.reason === "api_coverage_unsupported") {
      return `${t("API coverage unavailable")}${provider}\n${t("Check the price provider's coverage or use dashboard Refresh for prices. Eligible company rating research still uses public sources.")}`;
    }
    if (["api_unavailable", "provider_unavailable"].includes(route.reason)) {
      return `${t("API update unavailable")}${provider}\n${t("Use dashboard Refresh to retry prices. Saved data is retained; eligible company rating research is separate.")}`;
    }
    return `${t("Automatic API refresh route")}${provider}\n${t("Normal background updates and dashboard Refresh use this price route. Company rating research includes eligible API-priced stocks.")}`;
  }
  if (route.owner === "ai") {
    if (route.reason === "api_access_denied") return `${t("API access denied")}${provider}\n${t("No other usable API route is available. AI research can use public sources; dashboard Refresh retries API access.")}`;
    return `${t("No supported price/reference API route")}\n${t("For an open holding, use Portfolio Data → Find missing data with AI to research unavailable information.")}`;
  }
  return t("This instrument is excluded from automatic price research. Its saved valuation is retained.");
}

function statusCell(item) {
  if (["queued", "updating"].includes(item.analytics_state)) {
    const saved = [item.income_trend, item.profit_trend, item.dividend_trend].some((metric) => ["ok", "partial", "stale"].includes(metric?.state));
    const label = item.analytics_state === "queued" ? (saved ? "Saved data · awaiting update" : "Awaiting update") : (saved ? "Saved data · updating" : "Updating analytics");
    return `<div class="status-cell status-cell-compact"><span class="badge neutral">${esc(t(label))}</span></div>`;
  }
  if (item.analytics_state === "refreshing" || item.analytics_state === "failed") {
    return `<div class="status-cell status-cell-compact"><span class="badge ${item.analytics_state === "failed" ? "partial" : "neutral"}">${esc(t(item.analytics_state === "failed" ? "Update failed" : "Updating analytics"))}</span></div>`;
  }
  if (!item.missing.length) {
    return `<div class="status-cell status-cell-compact">
      <span class="badge ok" title="${esc(t("This status covers market and report analytics. Credit ratings are shown separately."))}">${esc(t("Analytics available"))}</span>
    </div>`;
  }
  const details = dataGapDetails(item);
  const confirmed = details.filter((entry) => entry.status === "missing").length;
  return `<div class="status-cell status-cell-compact">
    ${confirmed ? `<strong data-ai-gap-key="${esc(aiSecurityKey(item.holding))}" tabindex="0" title="${esc(dataGapTooltip(item))}">${esc(t(`${confirmed} data gaps`))}</strong>` : ""}
    ${details.some((entry) => entry.status === "updating") ? `<span class="badge neutral" data-ai-gap-key="${esc(aiSecurityKey(item.holding))}" tabindex="0" title="${esc(dataGapTooltip(item))}">${esc(t("Updating analytics"))}</span>` : ""}
    ${details.some((entry) => entry.status === "failed") ? `<span class="badge partial" data-ai-gap-key="${esc(aiSecurityKey(item.holding))}" tabindex="0" title="${esc(dataGapTooltip(item))}">${esc(t("Update failed"))}</span>` : ""}
  </div>`;
}

function criteriaFromForm() {
  return {
    query: $("query").value.trim(),
    account: $("account").value,
    accountType: $("accountType").value,
    location: $("locationFilter").value.trim(),
    assetClass: $("assetClass").value,
    currency: $("currency").value,
    sector: $("sector").value.trim(),
    minHoldingValue: $("minHoldingValue").value,
    maxHoldingValue: $("maxHoldingValue").value,
    technicalPeriod: $("technicalPeriod").value,
    technicalLevel: $("technicalLevel").value,
    technicalDirection: $("technicalDirection").value,
    technicalDistancePct: $("technicalDistancePct").value,
    includeMissing: $("includeMissing").checked,
  };
}

function filterNumber(value) {
  if (value === null || value === undefined || String(value).trim() === "") return null;
  const number = Number(value);
  return Number.isFinite(number) ? number : null;
}

function portfolioTechnicalMatch(item, criteria) {
  const levelKind = String(criteria.technicalLevel || "").toLowerCase().trim();
  const distanceLimit = filterNumber(criteria.technicalDistancePct);
  if (!levelKind && distanceLimit === null) return true;
  if (!["support", "resistance"].includes(levelKind) || distanceLimit === null) return true;
  const levels = item.support_resistance?.[String(criteria.technicalPeriod || "1y").toLowerCase()] || {};
  if (levels.state !== "ok") return false;
  const levelPrice = filterNumber(levels[levelKind]?.price);
  const current = filterNumber(levels.current_price);
  const previous = filterNumber(levels.previous_price);
  if (levelPrice === null || levelPrice <= 0 || current === null) return false;
  const distance = ((current - levelPrice) / Math.abs(levelPrice)) * 100;
  const limit = Math.abs(distanceLimit);
  switch (String(criteria.technicalDirection || "near").toLowerCase()) {
    case "up": return distance >= 0 && distance <= limit;
    case "down": return distance >= -limit && distance <= 0;
    case "cross_up": return previous !== null && previous <= levelPrice && current > levelPrice && distance >= 0 && distance <= limit;
    case "cross_down": return previous !== null && previous >= levelPrice && current < levelPrice && distance >= -limit && distance <= 0;
    default: return Math.abs(distance) <= limit;
  }
}

function hasActivePortfolioFilter(criteria) {
  if (!criteria) return false;
  return Boolean(
    criteria.query || criteria.account || criteria.accountType || criteria.location
    || criteria.assetClass || criteria.currency || criteria.sector
    || filterNumber(criteria.minHoldingValue) !== null
    || filterNumber(criteria.maxHoldingValue) !== null
    || (criteria.technicalLevel && filterNumber(criteria.technicalDistancePct) !== null)
    || criteria.includeMissing === false
  );
}

function filterPortfolioItems(items, criteria) {
  if (!hasActivePortfolioFilter(criteria)) return portfolioItems(items);
  const query = String(criteria.query || "").toLowerCase();
  const account = String(criteria.account || "").toLowerCase();
  const sector = String(criteria.sector || "").toLowerCase();
  const minValue = filterNumber(criteria.minHoldingValue);
  const maxValue = filterNumber(criteria.maxHoldingValue);
  return (items || []).filter((item) => {
    const holding = item.holding || {};
    if (query && ![holding.symbol, holding.secondary_symbol, holding.name].some((value) => String(value || "").toLowerCase().includes(query))) return false;
    if (account && !String(holding.account || "").toLowerCase().includes(account)) return false;
    if (criteria.accountType && String(holding.account_type || "").toLowerCase() !== String(criteria.accountType).toLowerCase()) return false;
    if (criteria.location && String(holding.location || holding.country || "").toLowerCase() !== String(criteria.location).toLowerCase()) return false;
    if (criteria.assetClass && String(holding.asset_class || "").toUpperCase() !== String(criteria.assetClass).toUpperCase()) return false;
    if (criteria.currency && String(holding.currency || "").toUpperCase() !== String(criteria.currency).toUpperCase()) return false;
    if (sector && !String(holding.sector || "").toLowerCase().includes(sector)) return false;
    if (minValue !== null && Number(holding.market_value || 0) < minValue) return false;
    if (maxValue !== null && Number(holding.market_value || 0) > maxValue) return false;
    if (!portfolioTechnicalMatch(item, criteria)) return false;
    if (criteria.includeMissing === false && (item.missing || []).length) return false;
    return true;
  });
}

function setSelectOptions(id, values, label) {
  const select = $(id);
  const current = select.value;
  // Keep an active filter even if an update removes its last matching holding.
  // Resetting the control would silently broaden the next Apply operation.
  const options = [...new Set([...values, current].filter(Boolean))];
  select.innerHTML = `<option value="">${esc(optionLabel(label))}</option>` + options
    .filter(Boolean)
    .sort((a, b) => a.localeCompare(b))
    .map((value) => `<option value="${esc(value)}">${esc(id === "currency" ? currencyDisplayLabel(value) : optionLabel(value))}</option>`)
    .join("");
  select.value = current;
}

function setOptions(id, values, label = "") {
  const select = $(id);
  if (!select) return;
  const current = select.value;
  select.innerHTML = (label ? `<option value="">${esc(label)}</option>` : "") + values.map((value) => `<option value="${esc(value)}">${esc(optionLabel(value))}</option>`).join("");
  if (values.includes(current)) select.value = current;
}

function refreshMarketOptions() {
  $("marketOptions").innerHTML = MARKET_OPTIONS.map((market) => `<option value="${esc(market)}"></option>`).join("");
}

function setCurrencyOptions(id, supportedCodes = null) {
  const select = $(id);
  if (!select) return;
  const current = select.value;
  const codes = Array.isArray(supportedCodes)
    ? [...new Set(supportedCodes)]
    : [...new Set(currencyCodes())].sort();
  select.innerHTML = codes.map((code) => `<option value="${esc(code)}">${esc(currencyDisplayLabel(code))}</option>`).join("");
  select.value = codes.includes(current) ? current : (codes.includes("USD") ? "USD" : codes[0]);
}

function setAccountCountryOptions(selectId, preferred = "") {
  const select = $(selectId);
  if (!select) return;
  const current = normalizeAccountCountry(preferred || select.value);
  select.innerHTML = ACCOUNT_COUNTRIES.map((value) => {
    return `<option value="${esc(value)}">${esc(countryDisplayLabel(ACCOUNT_COUNTRY_CODES[value]))}</option>`;
  }).join("");
  select.value = current;
}

function companyCountryChoices() {
  return REGION_CODES.map((code) => {
    const name = countryName(code);
    const value = code === "US" ? "USA" : code === "IL" ? "Israel" : name;
    return { code, name, value };
  }).sort((a, b) => a.name.localeCompare(b.name));
}

function normalizedCompanyLocation(location, choices = companyCountryChoices()) {
  const code = countryCodeForLocation(location);
  if (code === "US") return "USA";
  if (code === "IL") return "Israel";
  return choices.find((choice) => choice.code === code)?.value || "";
}

function setCompanyLocationOptions(preferred = "", selectId = "manualSecurityLocation") {
  const select = $(selectId);
  if (!select) return;
  const choices = companyCountryChoices();
  const current = normalizedCompanyLocation(preferred || select.value, choices);
  select.innerHTML = choices.map((choice) => (
    `<option value="${esc(choice.value)}">${esc(countryDisplayLabel(choice.code))}</option>`
  )).join("");
  select.value = current || "USA";
}

function refreshCountryDatalist() {
  const datalist = $("countryOptions");
  if (!datalist) return;
  datalist.innerHTML = REGION_CODES.map((code) => {
    const name = countryName(code);
    return `<option value="${esc(name)}" label="${esc(countryDisplayLabel(code))}"></option>`;
  }).join("");
}

function refreshLocalizedFormOptions() {
  setOptions("localAccountType", state.localOptions.account_types);
  setOptions("editAccountType", state.localOptions.account_types);
  setOptions("fundKind", state.localOptions.fund_kinds);
  setOptions("editFundKind", state.localOptions.fund_kinds);
  const assetClasses = state.localOptions.asset_classes || ["EQUITY", "ETF", "MUTUALFUND", "BOND", "OPTION", "FUTURE", "RSU", "EMPLOYEE_STOCK_OPTION", "PRIVATE_STOCK", "STOCK_OPTION"];
  setOptions("securityAssetClass", assetClasses);
  setOptions("priceAssetClass", assetClasses);
  setOptions("manualInstrumentType", (state.localOptions.instrument_types || ["STOCK", "ETF", "MUTUALFUND", "BOND", "OPTION", "FUTURE", "EMPLOYEE_STOCK_OPTION", "PRIVATE_STOCK", "STOCK_OPTION"])
    .filter((type) => type !== "STOCK_OPTION"));
  setOptions("manualOptionType", state.localOptions.option_types || ["CALL", "PUT"]);
  refreshCountryDatalist();
  ["localAccountLocation", "editAccountLocation", "brokerCountry"]
    .forEach((id) => setAccountCountryOptions(id, valueOf(id) || "USA"));
  setCompanyLocationOptions(valueOf("manualSecurityLocation") || "USA");
  setCompanyLocationOptions(valueOf("employeeWizardLocation") || "USA", "employeeWizardLocation");
  ["localAccountCurrency", "editAccountCurrency", "brokerCurrency", "employeeWizardCurrency"]
    .forEach((id) => setCurrencyOptions(id, SUPPORTED_MANAGEMENT_CURRENCIES));
  setCurrencyOptions("tradePlanCurrency", SUPPORTED_MANAGEMENT_CURRENCIES);
  setCurrencyOptions("priceCurrency");
  setCurrencyOptions("manualSecurityCurrency", SUPPORTED_MANAGEMENT_CURRENCIES);
}

function syncCurrencyFromLocation(locationId, currencyId) {
  const currency = preferredCurrencyForLocation(valueOf(locationId));
  const select = $(currencyId);
  if (currency && select && [...select.options].some((option) => option.value === currency)) {
    select.value = currency;
  }
}

function populateStaticOptions() {
  refreshMarketOptions();
  refreshLocalizedFormOptions();
  $("localAccountLocation").value = "USA";
  $("editAccountLocation").value = "USA";
  $("brokerCountry").value = "USA";
  $("brokerCurrency").value = "USD";
  $("manualSecurityLocation").value = "USA";
  $("priceLocation").value = "USA";
  setDateField("securityDate", todayString());
  setDateField("priceDate", todayString());
  setDateField("historyDate", todayString());
  setDateField("reportTo", reportCalendarToday());
  setDateField("reportFrom", reportDefaultStart());
  toggleManualInstrumentFields();
  toggleTransactionCompFields();
}

function todayString() {
  return new Date().toISOString().slice(0, 10);
}

function reportCalendarToday() {
  return new Intl.DateTimeFormat("sv-SE", { timeZone: "Asia/Jerusalem", year: "numeric", month: "2-digit", day: "2-digit" }).format(new Date());
}

function reportDefaultStart(today = reportCalendarToday()) {
  const dayMs = 86400000;
  const recent = Date.parse(today) - 29 * dayMs;
  const earliest = Date.parse(HISTORY_START_DATE) + dayMs;
  return new Date(Math.min(Date.parse(today), Math.max(recent, earliest))).toISOString().slice(0, 10);
}

function clampedHistoryDate(value) {
  const dateValue = parseDateInput(value);
  return dateValue && dateValue > HISTORY_START_DATE ? dateValue : HISTORY_START_DATE;
}

function startDateForPeriod(period) {
  if (period === "max") return HISTORY_START_DATE;
  const days = { "1m": 31, "6m": 183, "1y": 366, "3y": 366 * 3, "5y": 366 * 5 }[period] || 366;
  return clampedHistoryDate(new Date(Date.now() - days * 86400000).toISOString().slice(0, 10));
}

function populateOptions(items) {
  setSelectOptions("account", [...new Set(items.map((item) => item.holding.account))], "Any account");
  setSelectOptions("currency", [...new Set(items.map((item) => item.holding.currency))], "Any currency");
  setSelectOptions("accountType", [...new Set(items.map((item) => item.holding.account_type)), ...state.localOptions.account_types], "Any account type");
  state.optionsReady = true;
}

function missingStats(items) {
  const counts = new Map();
  let total = 0, positions = 0, updating = 0, failed = 0;
  for (const item of items) {
    const details = dataGapDetails(item);
    const confirmed = details.filter((entry) => entry.status === "missing");
    total += confirmed.length;
    if (confirmed.length) positions += 1;
    if (dataGapStatus(item) === "updating" || details.some((entry) => entry.status === "updating")) updating += 1;
    if (dataGapStatus(item) === "failed" || details.some((entry) => entry.status === "failed")) failed += 1;
    for (const { label } of confirmed) counts.set(label, (counts.get(label) || 0) + 1);
  }
  const topLabels = [...counts.entries()].sort((a, b) => b[1] - a[1]).map(([label, count]) => `${optionLabel(label)}: ${count}`).join("\n");
  return {
    total, positions, updating, failed, topLabels,
  };
}

function dataGapsOverview(items) {
  const gaps = missingStats(items);
  const lines = [ `${t("Data gaps")}: ${gaps.total}`, t("{affected} of {total} positions have confirmed gaps").replace("{affected}", gaps.positions).replace("{total}", items.length) ];
  if (gaps.updating) lines.push(t("Positions updating: {count}").replace("{count}", gaps.updating));
  if (gaps.failed) lines.push(t("Positions with failed updates: {count}").replace("{count}", gaps.failed));
  if (gaps.topLabels) lines.push("", t("Missing fields"), gaps.topLabels);
  for (const item of items) {
    const details = dataGapDetails(item), status = dataGapStatus(item);
    if (!details.length && status === "missing") continue;
    lines.push("", `${item.holding?.symbol || t("Unknown")} — ${item.holding?.account || t("Account")}`);
    if (status !== "missing") lines.push(t(status === "updating" ? "Updating analytics" : "Update failed"));
    lines.push(...details.map(({ label, reason }) => `• ${optionLabel(label)}${reason ? `: ${t(reason)}` : ""}`));
  }
  if (!gaps.total) lines.push("", t(gaps.updating || gaps.failed ? "No confirmed gaps yet; some data is still updating or could not be checked." : "No missing analytics fields"));
  return lines.join("\n");
}

function renderDataGapsStat(items, scope, bubble = false) {
  state.dataGapSnapshots ||= {};
  state.dataGapSnapshots[scope] = { owner: currentUser()?.id, items };
  const gaps = missingStats(items), overview = dataGapsOverview(items);
  const detail = t(`${gaps.positions}/${items.length} positions`);
  const content = bubble
    ? `<span>${esc(t("Data gaps"))}</span><i aria-hidden="true"><strong>${gaps.total}</strong></i><small>${esc(detail)}</small>`
    : `<b>${gaps.total}</b><span>${esc(t("Data gaps"))}</span><small>${esc(detail)}</small>`;
  if ($("dataGapsModal") && !$("dataGapsModal").hidden && $("dataGapsModal").dataset.gapScope === scope) renderDataGapsModal(scope);
  return `<button class="${bubble ? "bubble-stat" : "stat summary-stat"} data-gaps-trigger" type="button" data-data-gaps-scope="${scope}" aria-haspopup="dialog" aria-controls="dataGapsModal" aria-label="${esc(`${t("Data gaps")}: ${gaps.total}. ${t("Open data gap details")}`)}" title="${esc(overview)}"${bubble ? ' style="--bubble-color:#9b4dff"' : ""}>${content}</button>`;
}

function renderDataGapsModal(scope) {
  const snapshot = state.dataGapSnapshots?.[scope], root = $("dataGapsContent");
  if (!root || !snapshot || snapshot.owner !== currentUser()?.id) return;
  const items = snapshot.items, gaps = missingStats(items), scrollTop = root.scrollTop;
  const rows = items.map((item) => ({ item, details: dataGapDetails(item), status: dataGapStatus(item) })).filter(({ details, status }) => details.length || status !== "missing");
  root.innerHTML = `<p class="section-note">${esc(t("{affected} of {total} positions have confirmed gaps").replace("{affected}", gaps.positions).replace("{total}", items.length))} · ${esc(t("Data gaps"))}: ${gaps.total}</p>
    ${gaps.updating ? `<p class="section-note">${esc(t("Positions updating: {count}").replace("{count}", gaps.updating))}</p>` : ""}
    ${gaps.failed ? `<p class="section-note">${esc(t("Positions with failed updates: {count}").replace("{count}", gaps.failed))}</p>` : ""}
    ${gaps.topLabels ? `<p class="data-gaps-field-counts">${esc(gaps.topLabels)}</p>` : ""}
    ${!gaps.total ? `<p class="section-note">${esc(t(gaps.updating || gaps.failed ? "No confirmed gaps yet; some data is still updating or could not be checked." : "No missing analytics fields"))}</p>` : ""}
    ${rows.map(({ item, details, status }) => `<article class="data-gap-position"><h3><bdi dir="auto">${esc(item.holding?.symbol || t("Unknown"))}</bdi></h3><p class="section-note">${esc(item.holding?.account || t("Account"))}</p>${status !== "missing" ? `<p class="section-note">${esc(t(status === "updating" ? "Updating analytics" : "Update failed"))}</p>` : ""}<ul>${details.map(({ label, reason, status: fieldStatus }) => `<li><strong>${esc(optionLabel(label))}</strong><span>${esc(t(reason))}</span>${fieldStatus !== "missing" ? `<small>${esc(t(fieldStatus === "updating" ? "Updating analytics" : "Update failed"))}</small>` : ""}</li>`).join("")}</ul></article>`).join("")}`;
  root.scrollTop = scrollTop;
}

function openDataGaps(scope, trigger) {
  if (state.dataGapSnapshots?.[scope]?.owner !== currentUser()?.id) return;
  $("dataGapsModal").dataset.gapScope = scope;
  renderDataGapsModal(scope);
  openModal("dataGapsModal", trigger, { focusId: "dataGapsTitle" });
}

function renderSummary(items) {
  state.riskSnapshot = portfolioRiskSnapshot(items);
  if (typeof renderAlarms === "function") renderAlarms();
}

function renderPortfolioValueDashboard(items) {
  if (!state.portfolioReady) {
    return `
      <div class="chart-card portfolio-value-card">
        <div class="balance-panel">
          <p class="eyebrow">Portfolio value</p>
          <div class="balance-value portfolio-value-loading">Loading…</div>
        </div>
      </div>`;
  }
  state.riskSnapshot = portfolioRiskSnapshot(items);
  const securitiesValue = sum(items.map((item) => normalizedField(item, "market_value")));
  const collateralValues = items.map(item=>{
    const value=typeof financialExternalCollateral === "function" ? financialExternalCollateral(item) : 0;
    return value === 0 ? 0 : typeof riskStrictBaseValue === "function" ? riskStrictBaseValue(value,item.holding?.currency) : null;
  });
  const collateralValue = sum(collateralValues.filter(Number.isFinite));
  const cashValue = sum(portfolioAccounts().map((account) => normalizedAmount(accountCashBalance(account), account.currency || state.baseCurrency)));
  const loanValues=portfolioAccounts().map(account=>{
    const amount=typeof accountLoanValue==="function"?accountLoanValue(account):0;
    return typeof checkedAccountShareAmount==="function"?checkedAccountShareAmount(amount,account.currency):amount===0?0:null;
  });
  const loanValue=sum(loanValues.filter(Number.isFinite));
  const primaryValue = securitiesValue + cashValue + collateralValue - loanValue;
  const partialValue = loanValues.some(value=>value===null) || collateralValues.some(value=>value === null) || items.some(item=>item.holding?.market_value === null);
  const cashByAccount = portfolioAccounts().filter((account) => account.type === "Investment").map((account) => {
    const currency = String(account.currency || "").trim();
    const balance = accountNativeCashBalance(account);
    return `${accountLabel(account)} · ${optionLabel("Cash")}: ${balance !== null ? money(balance, currency, 2) : optionLabel("Not available")}`;
  });
  const totalTooltip = [
    `${optionLabel(partialValue ? "Known subtotal" : "Portfolio value")}: ${money(primaryValue, state.baseCurrency, 0)}`,
    `${optionLabel("Securities")}: ${money(securitiesValue, state.baseCurrency, 0)}`,
    `${optionLabel("Cash")}: ${money(cashValue, state.baseCurrency, 0)}`,
    ...(loanValue ? [`${optionLabel("Recorded loans")}: −${money(loanValue,state.baseCurrency,0)}`] : []),
    ...(collateralValue ? [`${optionLabel("Collateral outside recorded cash")}: ${money(collateralValue,state.baseCurrency,0)}`] : []),
    ...(cashByAccount.length ? [optionLabel("Cash by account"), ...cashByAccount] : []),
  ].join("\n");
  const primaryProfit = sum(items.map((item) => normalizedField(item, "unrealized_profit")));
  const partialProfit = items.some(item=>item.holding?.unrealized_profit === null);
  const accountTotals = groupByAccount(items).sort((a, b) => Math.abs(b.value) - Math.abs(a.value));
  const symbols = new Set(items.map((item) => item.holding.symbol)).size;
  const bonds = items.filter((item) => isBondHolding(item.holding)).length;
  const equities = items.filter((item) => item.holding.asset_class === "EQUITY").length;
  const accountShares = accountShareSnapshot();
  const risksByAccount = new Map(state.riskSnapshot.accounts.map((entry) => [String(entry.key), entry]));
  const localAccountsById = new Map(state.localAccounts.map((account) => [String(account.id), account]));
  const localAccountsByLabel = new Map();
  state.localAccounts.forEach((account) => {
    const label = cleanSourceLabel(accountLabel(account));
    if (!localAccountsByLabel.has(label)) localAccountsByLabel.set(label, []);
    localAccountsByLabel.get(label).push(account);
  });
  const canonicalAccountForGroup = (account) => {
    const linked = localAccountsById.get(String(account.accountId || ""));
    if (linked) return linked;
    const matches = localAccountsByLabel.get(cleanSourceLabel(account.account)) || [];
    return matches.length === 1 ? matches[0] : null;
  };
  const investmentAccountTotals = accountTotals.filter((account) => {
    const linked = canonicalAccountForGroup(account);
    if (linked) return linked.type === "Investment";
    const labelMatches = localAccountsByLabel.get(cleanSourceLabel(account.account)) || [];
    if (labelMatches.length) return labelMatches.every((candidate) => candidate.type === "Investment");
    return account.type === "Investment";
  });
  const accountsHtml = investmentAccountTotals
    .map((account) => {
      const accountKey = String(account.accountId || account.account);
      const riskEntry = risksByAccount.get(accountKey);
      const accountRisk = riskEntry?.risk;
      const share = accountShares.shares.get(accountKey);
      const localAccount = canonicalAccountForGroup(account);
      const localAmounts = Object.entries(account.localValues || {})
        .filter(([currency]) => currency !== state.baseCurrency)
        .sort(([left], [right]) => left.localeCompare(right))
        .map(([currency, value]) => money(value, currency, 0));
      const localLine = `<small class="account-summary-local"${localAmounts.length ? ` title="${esc(optionLabel("Source currencies"))}"` : ' aria-hidden="true"'}><bdi dir="auto">${esc(localAmounts.join(" · "))}</bdi></small>`;
      const title = [
        `${optionLabel("Account")}: ${account.account}`,
        `${optionLabel("Account type")}: ${optionLabel("Investment")}`,
        account.location ? `${optionLabel("Location")}: ${countryDisplayLabel(account.location)}` : "",
        `${optionLabel("Source currencies")}: ${account.currencies.map(currencyDisplayLabel).join(", ")}`,
        account.cashCurrency ? `${optionLabel("Cash")}: ${money(account.cashLocal || 0, account.cashCurrency, 2)}` : "",
      ].filter(Boolean).join("\n");
      const cashSummary = typeof accountCashSummaryHtml === "function" ? accountCashSummaryHtml(localAccount, { compact: true, entry: "dashboard" }) : "";
      const allocation = riskEntry?.allocation;
      const segments = allocation?.total ? allocation.bands.map((band) => `<span class="account-risk-segment account-risk-${band.key}" style="--risk-allocation:${band.percent}%" title="${esc(`${optionLabel(band.label)}: ${fmt(band.percent, 1)}%`)}"></span>`).join("") : "";
      const labels = allocation?.total ? allocation.bands.map((band) => `<span class="account-risk-allocation-label"><i class="account-risk-dot account-risk-${band.key}"></i>${esc(optionLabel(band.label))} <b>${esc(fmt(band.percent, 1))}%</b></span>`).join("") : "";
      return `<article class="account-chip account-summary-card" data-account-summary="${esc(accountKey)}">
        <h3 class="account-summary-name" title="${esc(title)}"><bdi dir="auto">${esc(account.account)}</bdi></h3>
        <div class="account-summary-finances">
          <div class="account-summary-balance"><span>${esc(optionLabel(account.hasUnknownValue ? "Known subtotal" : "Account value"))}</span><strong><bdi dir="auto">${money(account.value, state.baseCurrency, 0)}</bdi></strong>${localLine}</div>
          ${cashSummary}
        </div>
        <div class="account-summary-metrics">
          ${accountRisk ? `<div><span class="account-summary-metric-label">${esc(optionLabel(accountRisk.model === "portfolio-risk-v4" ? "Stress-loss score" : "Risk"))}</span>${riskBadge(accountRisk)}${typeof stressRiskSummaryHtml === "function" ? stressRiskSummaryHtml(accountRisk,{compact:true}) : ""}</div>` : ""}
          <div><span class="account-summary-metric-label">${esc(optionLabel("Portfolio share"))}</span>${accountShareBadge(share)}</div>
        </div>
        <div class="account-summary-allocation"${segments ? ` title="${esc(optionLabel("Allocation shows asset categories. Credit, interest-rate and currency risks are assessed in the stress score; cash and money-market holdings are not guaranteed risk-free."))}"` : ' aria-hidden="true"'}>${segments ? `
          <div class="account-risk-allocation-bar" role="img" aria-label="${esc(`${optionLabel("Asset allocation")}: ${allocation.bands.map((band) => `${optionLabel(band.label)} ${fmt(band.percent, 1)}%`).join(", ")}`)}">${segments}</div>
          <div class="account-risk-allocation-labels">${labels}</div>
        ` : ""}</div>
        <div class="account-summary-footer">${accountRisk && typeof riskDataQualityHtml === "function" ? riskDataQualityHtml(accountRisk) : ""}</div>
      </article>`;
    })
    .join("");

  const totalRiskDisplay = typeof stressRiskDisplay === "function" ? stressRiskDisplay(state.riskSnapshot.total) : null;
  const totalRiskBand = totalRiskDisplay?.current ? {key:Number.isFinite(totalRiskDisplay.number) ? "stress" : "incomplete",label:""}
    : totalRiskDisplay?.unknownScope ? {key:"incomplete",label:optionLabel("Uncertain scope")}
    : totalRiskDisplay?.ceiling ? {key:"incomplete",label:optionLabel("Precautionary ceiling")} : riskBand(totalRiskDisplay?.number ?? state.riskSnapshot.total.score ?? state.riskSnapshot.total.estimated_score);
  const statsHtml = [
    { label: totalRiskDisplay?.current ? "Stress-loss score" : "Risk", content: riskBadge(state.riskSnapshot.total), tooltip: riskTooltip(state.riskSnapshot.total), detail: totalRiskBand.label, className: `risk-${totalRiskBand.key}` },
    { label: "Positions", value: items.length, tooltip: "Number of open positions shown after filters" },
    { label: "Securities", value: symbols, tooltip: "Unique security symbols" },
    { label: "Equities", value: equities, tooltip: "Open equity positions" },
    { label: "Bonds", value: bonds, tooltip: "Open bond positions" },
    { label: "Data gaps" },
  ].map((item) => item.label === "Data gaps" ? renderDataGapsStat(items, "portfolio") : `
    <div class="stat summary-stat ${esc(item.className || "")}" title="${esc(t(item.tooltip || ""))}">
      ${item.content || `<b>${esc(item.value)}</b>`}
      <span>${esc(t(item.label))}</span>
      ${item.detail ? `<small>${esc(t(item.detail))}</small>` : ""}
    </div>
  `).join("");
  const profitClass = primaryProfit > 0 ? "up" : primaryProfit < 0 ? "down" : "neutral";
  return `
    <div class="chart-card portfolio-value-card">
      <div class="balance-panel">
        <div class="portfolio-summary-metrics">
          <div class="portfolio-summary-value">
            <p class="eyebrow">${esc(t(partialValue ? "Known subtotal" : "Portfolio value"))}</p>
            <div class="balance-value" tabindex="0" role="note" aria-label="${esc(totalTooltip)}" title="${esc(totalTooltip)}">${money(primaryValue, state.baseCurrency)}</div>
            ${partialValue ? `<small>${esc(t("Some current valuations are unavailable; this is a subtotal of known values. Review Financial risk for the missing contract evidence."))}</small>` : ""}
          </div>
          <div class="portfolio-summary-profit">
            <p class="eyebrow">${esc(optionLabel("Holding Profit"))}</p>
            <div class="delta ${partialProfit ? "neutral" : profitClass}" title="Holding profit converted to ${esc(state.baseCurrency)} using displayed FX rates when available">${partialProfit ? esc(t("Not available")) : signedMoney(primaryProfit, state.baseCurrency)}</div>
          </div>
          <div class="portfolio-risk-summary">
            <span>${esc(optionLabel("Total portfolio stress loss"))}</span>
            ${riskBadge(state.riskSnapshot.total)}
            ${typeof stressRiskSummaryHtml === "function" ? stressRiskSummaryHtml(state.riskSnapshot.total) : ""}

            ${typeof riskDataQualityHtml === "function" ? riskDataQualityHtml(state.riskSnapshot.total) : ""}
          </div>
          ${typeof portfolioCardSection === "function" ? portfolioCardSection() : ""}
        </div>
        <details class="summary-drawer">
          <summary>Portfolio stats</summary>
          <div class="summary">${statsHtml}</div>
        </details>
        ${accountsHtml ? `<section class="account-summary-grid account-risk-allocations-grid" aria-label="${esc(optionLabel("Accounts"))}">${accountsHtml}</section>` : ""}
      </div>
    </div>
  `;
}

function renderPensionDashboardTable(monthlyEstimate) {
  const grid = state.pensionSimulationGrid;
  const hasResults = Boolean(grid && state.pensionSimulationResults.length);
  const currentKey = pensionScenarioKey();
  const simulationError = state.pensionSimulationErrorKey === currentKey ? state.pensionSimulationError : "";
  const canAutoRun = state.pensionScenarios.length && state.pensionScenarios.every((scenario) => (
    scenario.current_age
    && scenario.retire_age
    && scenario.retire_age > scenario.current_age
    && !pensionScenarioScheduleIssue(scenario)
    && !scenarioNeedsGenderForInsurance(scenario)
  ));
  const scenarios = hasResults ? (grid.baseScenarios || []) : state.pensionScenarios;
  const resultFor = (rowIndex) => hasResults ? (state.pensionSimulationResults[rowIndex] || null) : null;
  if (scenarios.length) {
    if (!hasResults && canAutoRun) schedulePensionSimulationAutoRun();
    return `
      <div class="dashboard-projection-table" data-preserve-scroll="pension-projection">
        <table class="projection-result-table compact-projection-table">
          <thead>
            <tr>
              <th>Pension Scenario</th>
              <th>Age Range</th>
              <th>Starting Balance</th>
              <th>Monthly Pension</th>
              <th>Final Amount</th>
              <th>Net Deposits</th>
              <th>Investment Gain</th>
            </tr>
          </thead>
          <tbody>
            ${scenarios.map((scenario, rowIndex) => {
              const result = resultFor(rowIndex);
              const rowNeedsGender = scenarioNeedsGenderForInsurance(scenario);
              const statusText = simulationError || (rowNeedsGender ? "Set gender" : (canAutoRun ? "Calculating" : "Add return period"));
              const statusTitle = simulationError || (rowNeedsGender ? "Set Male/Female gender to calculate pension insurance cost" : "");
              return `
                <tr>
                  <td><b>${esc(scenario.name)}</b><small>${esc(scenario.person_name || "Manual")}</small></td>
                  <td>${fmt(scenario.current_age, 1)}-${fmt(scenario.retire_age, 1)}</td>
                  <td>${result ? money(result.starting_amount || 0, state.baseCurrency, 0) : ""}</td>
                  <td>${result ? `<b>${money(result.monthly_pension || 0, state.baseCurrency, 0)}</b>` : `<span class="muted-inline" title="${esc(statusTitle)}">${esc(statusText)}</span>`}</td>
                  <td>${result ? money(result.final_amount || 0, state.baseCurrency, 0) : ""}</td>
                  <td>${result ? money(result.total_deposits || 0, state.baseCurrency, 0) : ""}</td>
                  <td>${result ? money(result.investment_gain || 0, state.baseCurrency, 0) : ""}</td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      </div>
    `;
  }
  return `
    <div class="dashboard-projection-table" data-preserve-scroll="pension-projection">
      <table class="projection-result-table compact-projection-table compact-projection-table-empty">
        <thead>
          <tr>
            <th>Pension Scenario</th>
            <th>Monthly Estimate</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><b>Saved Funds Estimate</b><small>Pension records only</small></td>
            <td><b>${monthlyEstimate ? money(monthlyEstimate, state.baseCurrency, 0) : t("notApplicable")}</b></td>
            <td><span class="muted-inline">Add scenarios in Manage</span></td>
          </tr>
        </tbody>
      </table>
    </div>
  `;
}

function renderFundsOverviewDashboard() {
  const funds = state.localFunds || [];
  const longTermLocalAccounts = (state.localAccounts || []).filter((account) => account.type === "Long-Term Savings");
  const longTermAccountItems = (state.items || []).filter((item) => item.holding.account_type === "Long-Term Savings");
  const longTermAccounts = new Set([
    ...longTermLocalAccounts.map(accountLabel),
    ...longTermAccountItems.map((item) => item.holding.account),
  ].filter(Boolean));
  const securitiesValue = sum(longTermAccountItems.map((item) => normalizedField(item, "market_value")));
  const accountCash = sum(longTermLocalAccounts.map((account) => normalizedAmount(accountCashBalance(account), account.currency || state.baseCurrency)));
  const pensionSaved = sum(funds.filter((fund) => fund.kind === "Pension").map((fund) => fund.amount));
  const providentSaved = sum(funds.filter((fund) => fund.kind === "Provident Fund").map((fund) => fund.amount));
  const savingsSaved = sum(funds.filter((fund) => fund.kind === "Savings Fund").map((fund) => fund.amount));
  const accountSaved = securitiesValue + accountCash;
  const pensionMonthlyFunds = funds.filter((fund) => fund.kind === "Pension" && fund.monthly_estimate !== null && fund.monthly_estimate !== undefined);
  const monthly = sum(pensionMonthlyFunds.map((fund) => fund.monthly_estimate));
  const hasAccountOnlyValue = Math.abs(accountSaved) > 0.005;
  const fundTitle = funds.map((fund) => {
    const label = [fund.kind, fund.fund_name || "", fund.pension_id].filter(Boolean).join(" ");
    const monthlyText = fund.kind === "Pension" && fund.monthly_estimate !== null && fund.monthly_estimate !== undefined
      ? `, ${t("pensionMonthlyEstimate")} ${fmt(fund.monthly_estimate, 0)}`
      : "";
    return `${label}: saved ${fmt(fund.amount, 0)}${monthlyText}`;
  }).join("; ");
  const accountTitle = [...longTermAccounts].join(", ");
  const savedBreakdown = [
    `${t("pension")} ${money(pensionSaved, state.baseCurrency, 0)}`,
    `${t("provident")} ${money(providentSaved, state.baseCurrency, 0)}`,
    `${t("savingsFund")} ${money(savingsSaved, state.baseCurrency, 0)}`,
    hasAccountOnlyValue ? `${t("accountHoldingsCash")} ${money(accountSaved, state.baseCurrency, 0)}` : "",
  ].filter(Boolean).join("; ");
  const title = [accountTitle ? `Long-term accounts: ${accountTitle}` : "", fundTitle, savedBreakdown].filter(Boolean).join("; ");
  const projectionTable = renderPensionDashboardTable(pensionMonthlyFunds.length ? monthly : 0);
  return `
    <div class="chart-card long-term-savings-card">
      <div class="funds-overview-panel">
        <div>
          <p class="eyebrow">${esc(t("longTermSavings"))}</p>
          <h2>${esc(t("pensionAccountsFunds"))}</h2>
        </div>
        <div class="funds-overview-stats" title="${esc(title || "No pension fund records")}">
          <span><b>${esc(longTermAccounts.size)}</b> ${esc(t("accounts"))}</span>
          <span><b>${esc(funds.length)}</b> ${esc(t("pensionFunds"))}</span>
          <span title="Pension fund saved balance"><b>${money(pensionSaved, state.baseCurrency, 0)}</b> ${esc(t("pension"))}</span>
          <span title="Provident fund saved balance"><b>${money(providentSaved, state.baseCurrency, 0)}</b> ${esc(t("provident"))}</span>
          <span title="Savings fund saved balance"><b>${money(savingsSaved, state.baseCurrency, 0)}</b> ${esc(t("savingsFund"))}</span>
          ${hasAccountOnlyValue ? `<span title="Account-level securities and cash not recorded as pension, provident, or savings fund balances"><b>${money(accountSaved, state.baseCurrency, 0)}</b> ${esc(t("accountHoldingsCash"))}</span>` : ""}
        </div>
        ${projectionTable}
        <button class="secondary" type="button" data-modal="fundsModal">${esc(t("manage"))}</button>
      </div>
    </div>
  `;
}

function renderFundsOverview() {
  renderAnalytics(state.items || []);
}

function companyLogoHtml(holding) {
  const symbol = String(holding.symbol || "").trim();
  const assetClass = String(holding.asset_class || "EQUITY").toUpperCase();
  const supportsCompanyLogo = ["EQUITY", "ETF", "MUTUALFUND", "RSU"].includes(assetClass);
  const canResolve = supportsCompanyLogo && /^[A-Z0-9.-]+$/i.test(symbol);
  if (!canResolve) return "";
  const params = new URLSearchParams({ symbol, stock_market: holding.stock_market || "" });
  if (holding.secondary_symbol) params.set("secondary_symbol", holding.secondary_symbol);
  return `<span class="company-logo-frame" title="${esc(optionLabel("Company logo"))}" aria-hidden="true"><img class="company-logo" src="/api/company-logo?${esc(params.toString())}" alt="" decoding="async" fetchpriority="low" /></span>`;
}

function bindCompanyLogoImages(scope) {
  scope.querySelectorAll(".company-logo").forEach((image) => {
    const frame = image.closest(".company-logo-frame");
    const reveal = () => frame?.classList.add("has-logo");
    const discard = () => frame?.remove();
    image.addEventListener("load", reveal, { once: true });
    image.addEventListener("error", discard, { once: true });
    if (image.complete) (image.naturalWidth > 0 ? reveal : discard)();
  });
}

function preserveRenderedInteraction(root) {
  if (!root) return () => {};
  const active = root.contains(document.activeElement) ? document.activeElement : null;
  const rowKey = active?.closest("[data-portfolio-position]")?.dataset.portfolioPosition;
  const accountKey = active?.closest("[data-account-summary]")?.dataset.accountSummary;
  const riskGapKey = active?.closest("[data-risk-gap-key]")?.dataset.riskGapKey;
  const identity = active ? [...active.attributes].filter((attr) => /^(id|data-position-action|data-clear-alarm|data-open-macro-monitor|data-profit-holding-key|data-update-account-cash|data-cash-entry|data-risk-badge|data-risk-inputs-security-key|data-stress-risk-exposure|data-holdings-credit-info|data-edit-security|data-delete-security|data-open-risk-scenarios|data-open-risk-input-retrieval|data-open-(signal|risk|dividend|vesting|maturity|macro)-alarm|data-alarm-signal-type|data-.*(symbol|market-key|market|account-id|currency|asset))$/.test(attr.name)).map((attr) => [attr.name, attr.value]) : [];
  const detailKey = (node) => JSON.stringify([node.closest?.("[data-account-summary]")?.dataset.accountSummary || "", node.id, node.className]);
  const detailStates = new Map();
  root.querySelectorAll("details").forEach((node) => {
    const key = detailKey(node);
    if (!detailStates.has(key)) detailStates.set(key, []);
    const scroller = node.querySelector?.(".stress-risk-gap-list");
    detailStates.get(key).push({open: node.open, top: scroller?.scrollTop || 0, left: scroller?.scrollLeft || 0});
  });
  const tagName = active?.tagName, className = active?.className;
  const caret = active?.dataset?.pcField && typeof active.selectionStart === "number"
    ? [active.selectionStart, active.selectionEnd, active.selectionDirection] : null;
  return () => {
    const detailOffsets = new Map();
    root.querySelectorAll("details").forEach((node) => {
      const key = detailKey(node), index = detailOffsets.get(key) || 0;
      const previous = detailStates.get(key)?.[index];
      if (previous !== undefined) {
        node.open = previous.open;
        const scroller = node.querySelector?.(".stress-risk-gap-list");
        if (scroller) { scroller.scrollTop = previous.top; scroller.scrollLeft = previous.left; }
      }
      detailOffsets.set(key, index + 1);
    });
    if (!active || active.isConnected) return;
    const scope = rowKey ? [...root.querySelectorAll("[data-portfolio-position]")].find((node) => node.dataset.portfolioPosition === rowKey)
      : accountKey ? [...root.querySelectorAll("[data-account-summary]")].find((node) => node.dataset.accountSummary === accountKey) : root;
    const focusScope = riskGapKey ? [...(scope?.querySelectorAll("[data-risk-gap-key]") || [])].find((node) =>
      node.dataset.riskGapKey === riskGapKey && (node.closest("[data-account-summary]")?.dataset.accountSummary || "") === (accountKey || "")) : scope;
    const replacement = [...(focusScope?.querySelectorAll(tagName) || [])].find((node) => identity.length
      ? identity.every(([name, value]) => node.getAttribute(name) === value)
      : node.className === className);
    if (replacement?.dataset?.pcField) focusWithoutDatePicker(replacement);
    else replacement?.focus({ preventScroll: true });
    if (caret && replacement?.value === active.value) replacement.setSelectionRange(...caret);
  };
}

let holdingsTableSort = { key: null, direction: "asc" };
let holdingsTableRows = [];

function resetHoldingsSort() {
  holdingsTableSort = { key: null, direction: "asc" };
  holdingsTableRows = [];
  updateHoldingsSortHeaders();
}

function holdingsStatusSortLabel(item) {
  if (["queued", "updating"].includes(item.analytics_state)) {
    const saved = [item.income_trend, item.profit_trend, item.dividend_trend].some((metric) => ["ok", "partial", "stale"].includes(metric?.state));
    return t(item.analytics_state === "queued" ? (saved ? "Saved data · awaiting update" : "Awaiting update") : (saved ? "Saved data · updating" : "Updating analytics"));
  }
  if (["refreshing", "failed"].includes(item.analytics_state)) return t(item.analytics_state === "failed" ? "Update failed" : "Updating analytics");
  if (!item.missing?.length) return t("Analytics available");
  const details = dataGapDetails(item), confirmed = details.filter((entry) => entry.status === "missing").length;
  return [confirmed ? t(`${confirmed} data gaps`) : "", details.some((entry) => entry.status === "updating") ? t("Updating analytics") : "",
    details.some((entry) => entry.status === "failed") ? t("Update failed") : ""].filter(Boolean).join(" · ");
}

function sortHoldingsRows(items) {
  if (typeof HoldingsSort === "undefined") return [...items];
  return HoldingsSort.sortRows(items, holdingsTableSort, { language: state.language, maPeriod: state.tableMaPeriod,
    account: (holding) => cleanSourceLabel(holding.account), status: holdingsStatusSortLabel,
    risk: (item) => {
      const risk = state.riskSnapshot?.total?.position_risks?.get(item);
      return ["portfolio-risk-v3", "portfolio-risk-v4"].includes(risk?.model) && typeof stressRiskDisplay === "function"
        ? stressRiskDisplay(risk).number : risk?.score;
    },
    amount: (value, currency) => reportAmount(value, currency, state.baseCurrency) });
}

function updateHoldingsSortHeaders() {
  document.querySelectorAll(".holdings-table-wrap th[data-holdings-sort-column]").forEach((heading) => heading.removeAttribute("aria-sort"));
  document.querySelectorAll("[data-holdings-sort]").forEach((button) => {
    const key = button.dataset.holdingsSort, selected = key === holdingsTableSort.key;
    const next = selected ? holdingsTableSort.direction === "asc" ? "Descending" : "Ascending" : HoldingsSort.isText(key) ? "Ascending" : "Descending";
    const label = t(button.dataset.sortLabel);
    const hint = HoldingsSort.isMonetary(key) ? ` · ${t("Amounts are sorted in dashboard currency")}: ${state.baseCurrency}` : "";
    button.setAttribute("aria-pressed", String(selected));
    button.setAttribute("aria-label", `${t("Sort by")} ${label} · ${t(next)}${hint}`);
    button.title = `${t("Sort by")} ${label} · ${t(next)}${hint}`;
    button.querySelector(".holdings-sort-arrow").textContent = selected ? holdingsTableSort.direction === "asc" ? "↑" : "↓" : "↕";
    if (selected) button.closest("th").setAttribute("aria-sort", holdingsTableSort.direction === "asc" ? "ascending" : "descending");
  });
  const mobileSort = document.getElementById("holdingsMobileSort");
  const mobileDirection = document.getElementById("holdingsMobileSortDirection");
  if (mobileSort) mobileSort.value = holdingsTableSort.key || "";
  if (mobileDirection) {
    const ascending = holdingsTableSort.direction === "asc";
    mobileDirection.disabled = !holdingsTableSort.key;
    mobileDirection.textContent = `${t(ascending ? "Ascending" : "Descending")} ${ascending ? "↑" : "↓"}`;
    mobileDirection.setAttribute("aria-label", `${t("Sort direction")}: ${t(ascending ? "Descending" : "Ascending")}`);
  }
}

document.querySelector(".holdings-table-wrap thead")?.addEventListener("click", (event) => {
  const button = event.target.closest("[data-holdings-sort]");
  if (!button || typeof HoldingsSort === "undefined") return;
  const key = button.dataset.holdingsSort;
  holdingsTableSort = { key, direction: key === holdingsTableSort.key ? holdingsTableSort.direction === "asc" ? "desc" : "asc" : HoldingsSort.isText(key) ? "asc" : "desc" };
  renderRows(holdingsTableRows);
});

document.getElementById("holdingsMobileSort")?.addEventListener("change", (event) => {
  const key = event.target.value;
  holdingsTableSort = key ? { key, direction: key === holdingsTableSort.key ? holdingsTableSort.direction : HoldingsSort.isText(key) ? "asc" : "desc" }
    : { key: null, direction: "asc" };
  renderRows(holdingsTableRows);
});

document.getElementById("holdingsMobileSortDirection")?.addEventListener("click", () => {
  if (!holdingsTableSort.key) return;
  holdingsTableSort.direction = holdingsTableSort.direction === "asc" ? "desc" : "asc";
  renderRows(holdingsTableRows);
});

function renderRows(items) {
  holdingsTableRows = [...items];
  items = sortHoldingsRows(items);
  updateHoldingsSortHeaders();
  const restoreInteraction = preserveRenderedInteraction($("rows"));
  $("count").textContent = `${items.length} shown`;
  $("rows").innerHTML = items.map((item) => {
    const h = item.holding;
    const range = item.price_ranges["1y"] || {};
    const maPeriod = state.tableMaPeriod || "30";
    const movingAverage = item.moving_averages[maPeriod] || {};
    const sr = item.support_resistance["1y"] || {};
    const marketKey = holdingMarketKey(h);
    const market = stockMarketDisplay(h, marketKey, item.exchange);
    const provider = dataProviderDisplay(item, h, marketKey);
    const hasAPIReference = Boolean(item.market_data?.security && ["treasury_direct", "finnhub"].includes(item.market_data.provider));
    const referenceBadge = hasAPIReference ? `<div class="security-reference-badges"><span class="badge neutral" title="${esc(t("API reference data does not change the holding's valuation."))}">${esc(t("API reference"))}: ${esc(provider)}</span></div>` : "";
    const securityName = String(h.name || "").trim();
    const companyLine = securityName || String(h.symbol || "").trim();
    const industry = industryLabel(item);
    const industryLine = `<div class="security-industry">${esc(optionLabel("Industry"))}: ${esc(industry ? industryDisplayLabel(industry) : optionLabel("Not available"))}</div>`;
    const exposure = item.exposure_profile;
    const exposureText = exposure
      ? [securityExposureApplicableFocus(item) && optionLabel(EXPOSURE_FOCUS_LABELS[securityExposureApplicableFocus(item)] || securityExposureApplicableFocus(item)),
        exposure.fx_reference_currency && `${currencyDisplayLabel(exposure.fx_reference_currency)} (${optionLabel("Named exposure")})`,
        exposure.currency_exposures?.length
          ? exposure.currency_exposures.map((row) => `${currencyDisplayLabel(row.currency)} ${fmt(row.percent, 1)}%`).join(" · ") : optionLabel("FX unknown"),
        !securityExposureDirectEquity(item) && exposure.fx_policy_limit_percent != null && `${optionLabel("Policy maximum")} ${fmt(exposure.fx_policy_limit_percent, 1)}%`,
        ["reported", "estimated"].includes(exposure.fx_basis) && optionLabel(exposure.fx_basis === "reported" ? "Reported holdings" : "Manual estimate"),
        exposure.as_of && formatDate(exposure.as_of)].filter(Boolean).join(" · ")
      : ["ETF", "MUTUALFUND"].includes(String(h.asset_class || "").toUpperCase())
        ? optionLabel("Exposure unclassified")
        : "";
    const exposureLine = `<div class="security-exposure"><button class="secondary compact-button" type="button" data-edit-security-exposure-symbol="${esc(h.symbol)}" data-edit-security-exposure-market="${esc(marketKey)}" title="${esc(optionLabel("Edit exposure profile"))}">${esc(optionLabel("Exposure"))} ✎</button>${exposureText ? `<span>${esc(exposureText)}</span>` : ""}</div>`;
    const routeHint = securityDataRouteHint(item);
    const marketLine = `${optionLabel(h.asset_class || "Asset")} · ${currencyDisplayLabel(h.currency || "")} · ${optionLabel("Market")}: ${market} · ${hasAPIReference ? `${t("API reference source")}: ${provider} · ${t("Valuation price source")}: ${dataProviderDisplay({ ...item, market_data: null }, h, marketKey)}` : `API: ${provider}`}${routeHint ? `\n${routeHint}` : ""}`;
    const accountMeta = h.account_type
      ? optionLabel(h.account_type)
      : h.location
        ? countryDisplayLabel(h.location)
        : cleanSourceLabel(h.sector || "");
    const rowRisk = state.riskSnapshot?.total?.position_risks?.get(item);
    const averageBuyPrice = Math.abs(Number(h.quantity || 0)) > 0
      ? Math.abs(Number(h.cost_basis || 0) / Number(h.quantity || 0))
      : 0;
    return `<tr data-portfolio-position="${esc(JSON.stringify([h.account_id, h.symbol, marketKey, h.currency, h.asset_class]))}">
      <td data-label="Security"><div class="security-cell"><div class="security-symbols">${companyLogoHtml(h)}<button class="symbol security-history-link" type="button" data-security-detail-symbol="${esc(h.symbol)}" data-security-detail-market-key="${esc(marketKey)}" data-security-detail-stock-market="${esc(market)}" data-security-detail-provider="${esc(provider)}" data-security-detail-asset="${esc(h.asset_class)}" data-security-detail-currency="${esc(h.currency)}" data-security-detail-location="${esc(h.country || h.location || "")}" title="Open security overview">${esc(h.symbol)}</button>${h.secondary_symbol ? `<span class="secondary-symbol" title="Secondary symbol">${esc(h.secondary_symbol)}</span>` : ""}<span class="ux-tooltip security-meta-tooltip" tabindex="0" role="note" aria-label="Security details" title="${esc(marketLine)}" data-tooltip="${esc(marketLine)}">i</span></div><div class="security-name">${esc(companyLine)}</div>${referenceBadge}${industryLine}${exposureLine}</div></td>
      <td data-label="Account"><div>${esc(cleanSourceLabel(h.account) || "∅")}</div><div class="sub">${esc(accountMeta)}</div>${holdingTransactionActionsHtml(h)}</td>
      <td class="holding-risk-cell" data-label="${esc(optionLabel(rowRisk?.model === "portfolio-risk-v4" ? "Stress-loss score" : "Risk"))}">${riskBadge(rowRisk)}</td>
      <td data-label="Value / P&L"><div class="value-cell">
        <strong>${h.market_value === null ? esc(t("Not available")) : money(h.market_value, h.currency)}</strong>
        <button class="units-history-link" type="button" data-position-history-symbol="${esc(h.symbol)}" data-position-history-market="${esc(marketKey)}" data-position-history-account-id="${esc(h.account_id || "")}" data-position-history-account="${esc(cleanSourceLabel(h.account) || "")}" data-position-history-currency="${esc(h.currency || state.baseCurrency)}" data-position-history-quantity="${esc(h.quantity || 0)}" data-position-history-average="${esc(averageBuyPrice)}" data-position-history-asset="${esc(h.asset_class || "EQUITY")}" data-position-history-location="${esc(h.country || h.location || "")}" title="Open buy and sell history">${fmt(h.quantity, 3)} ${esc(optionLabel("units"))}</button>
        <span class="average-buy-price">${esc(optionLabel("Avg buy"))} ${averageBuyPrice ? money(averageBuyPrice, h.currency, 2) : esc(optionLabel("Not available"))}</span>
        <b class="${h.unrealized_profit === null ? "neutral" : Number(h.unrealized_profit) >= 0 ? "positive" : "negative"}">${h.unrealized_profit === null ? esc(t("Not available")) : signedMoney(h.unrealized_profit, h.currency)}</b>
      </div></td>
      <td data-label="1Y High / Low">${rangeCell(range, h.currency)}</td>
      <td data-label="Net income">${trendCell(item.profit_trend, "Net income", { currency: h.currency, marketCap: item.market_cap, displayPercent: true })}</td>
      <td data-label="Dividend Trend">${trendCell(item.dividend_trend, "Annual dividend", { kind: "dividend", currency: h.currency })}</td>
      ${typeof holdingCreditRatingsCellHtml === "function" ? holdingCreditRatingsCellHtml(item) : `<td class="holding-credit-ratings-cell" data-label="${esc(t("Credit ratings"))}">—</td>`}
      <td data-label="Support / Resistance">${technicalsCell(sr, movingAverage, h.currency, maPeriod)}</td>
      <td data-label="Data Status">${statusCell(item)}</td>
    </tr>`;
  }).join("");
  bindCompanyLogoImages($("rows"));
  restoreInteraction();
}

function chartPath(values, width, height, pad = 14) {
  if (!values.length) return { line: "", area: "", points: [] };
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const points = values.map((value, index) => {
    const x = values.length === 1 ? width / 2 : pad + (index / (values.length - 1)) * (width - pad * 2);
    const y = height - pad - ((value - min) / span) * (height - pad * 2);
    return [x, y, value];
  });
  const line = points.map(([x, y], index) => `${index ? "L" : "M"} ${x.toFixed(1)} ${y.toFixed(1)}`).join(" ");
  const area = `${line} L ${points.at(-1)[0].toFixed(1)} ${height - pad} L ${points[0][0].toFixed(1)} ${height - pad} Z`;
  return { line, area, points };
}

function linePath(points, xFn, yFn) {
  return points.map((point, index) => `${index ? "L" : "M"} ${xFn(point, index).toFixed(1)} ${yFn(point, index).toFixed(1)}`).join(" ");
}

function addCurrencyAmount(bucket, currency, value) {
  const code = currency || state.baseCurrency;
  bucket[code] = (bucket[code] || 0) + Number(value || 0);
}

function historyCurrencyOptions(accounts) {
  const currencies = [...new Set(accounts.map((entry) => entry.account?.currency).filter(Boolean))].sort();
  return [...currencies.map((currency) => ({ value: `native:${currency}`, currency,
    label: t(accounts.length === 1 ? "Recorded account currency ({currency})" : "Recorded {currency} accounts").replace("{currency}", currency) })),
    { value: "base", currency: state.baseCurrency, label: t("Dashboard currency ({currency})").replace("{currency}", state.baseCurrency) }];
}

function historyCurrencySelection(accounts, requested) {
  const options = historyCurrencyOptions(accounts);
  const mode = options.some((option) => option.value === requested) ? requested
    : accounts.length === 1 && accounts[0].account?.currency ? `native:${accounts[0].account.currency}` : "base";
  const currency = mode === "base" ? state.baseCurrency : mode.slice(7);
  return { options, mode, currency, native: mode !== "base",
    accounts: mode === "base" ? accounts : accounts.filter((entry) => entry.account?.currency === currency) };
}

function historyPointAmount(point, field, currency, mode = "base") {
  const value = point?.[field];
  if (value === null || value === undefined || value === "" || !Number.isFinite(Number(value))) return null;
  if (mode !== "base") return mode === `native:${currency}` && point.native_available === true && point.native_currency === currency ? Number(value) : null;
  return reportAmount(value, currency, state.baseCurrency);
}

function historyLinePath(points, x, y, field = "value") {
  let connected = false;
  return points.map((point, index) => {
    if (!Number.isFinite(point[field])) { connected = false; return ""; }
    const segment = `${connected ? "L" : "M"} ${x(point, index).toFixed(1)} ${y(point[field]).toFixed(1)}`;
    connected = true;
    return segment;
  }).filter(Boolean).join(" ");
}

function aggregateTrendAccounts(accounts, mode = "base") {
  if (mode !== "base") accounts = accounts.filter((entry) => mode === `native:${entry.account?.currency}`);
  const dates = [...new Set(accounts.flatMap((entry) => (entry.points || []).map((point) => point.date).filter((date) => Number.isFinite(Date.parse(date)))))].sort();
  const series = accounts.map((entry) => new Map(trendSeriesForAccount(entry, mode).map((point) => [point.date, point])));
  return dates.map((date) => {
    const members = series.map((points) => points.get(date));
    const result = { date, value_by_currency: {}, cash_by_currency: {}, profit_by_currency: {} };
    for (const field of ["value", "cash", "profit"]) {
      result[field] = members.some((point) => !Number.isFinite(point?.[field])) ? null : sum(members.map((point) => point[field]));
      accounts.forEach((entry, index) => {
        const value = members[index]?.[`${field}_by_currency`]?.[entry.account.currency];
        if (Number.isFinite(value)) addCurrencyAmount(result[`${field}_by_currency`], entry.account.currency, value);
      });
    }
    return result;
  });
}

function trendAccountOptions() {
  return [{ id: "total", label: "All accounts" }].concat((state.accountTrend.accounts || []).map((account) => ({
    id: account.account.id, label: accountLabel(account.account),
  })));
}

function selectedTrendPoints() {
  const accounts = state.accountTrend.accounts || [];
  const selected = state.dashboard?.accountTrendAccountId || "total";
  const scoped = selected === "total" ? accounts : accounts.filter((entry) => entry.account.id === selected);
  const selection = historyCurrencySelection(scoped, state.dashboard?.accountTrendCurrencyMode);
  return filterAccountTrendPoints(selected === "total" ? aggregateTrendAccounts(selection.accounts, selection.mode) : trendSeriesForAccount(selection.accounts[0], selection.mode));
}

function accountTrendDateRange() {
  const rawFrom = String(state.dashboard?.accountTrendFrom || "").trim();
  const rawTo = String(state.dashboard?.accountTrendTo || "").trim();
  const from = parseDateInput(rawFrom), to = parseDateInput(rawTo);
  const error = rawFrom && !from || rawTo && !to ? "Enter valid dates in dd/mm/yyyy format."
    : from && to && from > to ? "From date must be on or before To date." : "";
  return { from, to, error, rawFrom, rawTo };
}

function filterAccountTrendPoints(points, range = accountTrendDateRange()) {
  if (range.error) return [];
  return points.filter((point) => (!range.from || point.date >= range.from) && (!range.to || point.date <= range.to));
}

function accountTrendDateControls(range) {
  return `${[["From", "from", range.rawFrom], ["To", "to", range.rawTo]].map(([label, field, value]) => `<label class="history-currency-control account-trend-date"><span>${esc(t(label))}</span><input id="dashboardAccountTrend${field === "from" ? "From" : "To"}" class="date-field" type="text" inputmode="numeric" placeholder="dd/mm/yyyy" dir="ltr" data-account-trend-date="${field}" value="${esc(value)}" aria-describedby="accountTrendDateStatus"${range.error ? ' aria-invalid="true"' : ""} /></label>`).join("")}<button class="secondary compact-button" type="button" data-account-trend-clear>${esc(t("Clear dates"))}</button>`;
}

document.addEventListener("click", (event) => {
  if (event.target.closest("[data-account-trend-clear]")) {
    state.dashboard.accountTrendFrom = ""; state.dashboard.accountTrendTo = "";
    rerenderAccountValueTrend();
  }
});

function trendSeriesForAccount(account, mode = "base") {
  if (!account) return [];
  const currency = account.account.currency;
  return (account.points || []).map((point) => ({
    ...point,
    value: historyPointAmount(point, "value", currency, mode),
    cash: historyPointAmount(point, "cash", currency, mode),
    profit: historyPointAmount(point, "profit", currency, mode),
    value_by_currency: { [currency]: point.value }, cash_by_currency: { [currency]: point.cash }, profit_by_currency: { [currency]: point.profit },
  })).filter((point) => Number.isFinite(Date.parse(point.date))).sort((a, b) => String(a.date).localeCompare(String(b.date)));
}

function localTrendAmount(point, field) {
  return Object.entries(point?.[`${field}_by_currency`] || {}).filter(([currency, value]) => currency !== state.baseCurrency && Number.isFinite(value))
    .sort(([left], [right]) => left.localeCompare(right)).map(([currency, value]) => money(value, currency, 0)).join(" · ");
}

function trendAmount(point, field, currency = state.baseCurrency, mode = "base") {
  if (!Number.isFinite(point?.[field])) return t("Not available");
  const value = money(point[field], currency, 0);
  const local = mode === "base" ? localTrendAmount(point, field) : "";
  return local ? `${value} (${local})` : value;
}

function historyCurrencyControl(selection, id, attribute) {
  return `<label class="history-currency-control"><span>${esc(t("Currency display"))}</span><select id="${id}" ${attribute} aria-label="${esc(t("Currency display"))}">${selection.options.map((option) => `<option value="${esc(option.value)}"${option.value === selection.mode ? " selected" : ""}>${esc(option.label)}</option>`).join("")}</select></label>`;
}

function renderAccountValueTrend() {
  const accounts = state.accountTrend.accounts || [];
  const options = trendAccountOptions();
  if (!options.some((option) => option.id === state.dashboard.accountTrendAccountId)) state.dashboard.accountTrendAccountId = "total";
  const total = state.dashboard.accountTrendAccountId === "total";
  const scoped = total ? accounts : accounts.filter((entry) => entry.account.id === state.dashboard.accountTrendAccountId);
  const selection = historyCurrencySelection(scoped, state.dashboard.accountTrendCurrencyMode);
  state.dashboard.accountTrendCurrencyMode = selection.mode;
  const range = accountTrendDateRange();
  const points = filterAccountTrendPoints(total ? aggregateTrendAccounts(selection.accounts, selection.mode) : trendSeriesForAccount(selection.accounts[0], selection.mode), range);
  const selectedLabel = t(options.find((option) => option.id === state.dashboard.accountTrendAccountId)?.label || "All accounts");
  const controls = `<div class="account-trend-controls"><label class="history-currency-control"><span>${esc(t("Account"))}</span><select id="dashboardAccountTrendAccount" data-account-trend-select title="${esc(selectedLabel)}" aria-label="${esc(t("Account trend source"))}">${options.map((option) => `<option value="${esc(option.id)}"${option.id === state.dashboard.accountTrendAccountId ? " selected" : ""}>${esc(t(option.label))}</option>`).join("")}</select></label>${historyCurrencyControl(selection, "dashboardAccountTrendCurrency", "data-account-trend-currency")}${accountTrendDateControls(range)}</div>`;
  const last = points.at(-1);
  const header = `<div class="chart-header"><div><div class="chart-title">${esc(t("Account value trend"))}</div><small class="chart-subtitle">${esc(selectedLabel)} · ${esc(selection.currency)}${last ? ` · ${esc(t("Value"))} ${esc(trendAmount(last, "value", selection.currency, selection.mode))} · ${esc(t("Cash"))} ${esc(trendAmount(last, "cash", selection.currency, selection.mode))}` : ""}</small></div></div>${controls}<p id="accountTrendDateStatus" class="status-line" role="status" aria-live="polite">${esc(t(range.error))}</p>`;
  const note = `<p class="section-note">${esc(t("Balance changes include deposits and withdrawals; they are not investment returns."))} ${esc(t(selection.native ? "Recorded account currency removes dashboard conversion, not currency exposure within holdings." : "Historical amounts use current saved exchange rates."))}</p>`;
  const accountSeries = total ? selection.accounts.map((entry) => ({ account: entry.account, points: filterAccountTrendPoints(trendSeriesForAccount(entry, selection.mode), range) })) : [];
  const values = points.flatMap((point) => [point.value, point.cash]).concat(accountSeries.flatMap((entry) => entry.points.map((point) => point.value))).filter(Number.isFinite);
  const missing = points.some((point) => !Number.isFinite(point.value) || !Number.isFinite(point.cash));
  const gapNote = missing ? `<p class="section-note">${esc(t(selection.native ? "Some history points are unavailable in recorded account currency. Missing or mixed-currency evidence is shown as a gap." : "Some history points are unavailable because a value, account record or exchange rate is missing."))}</p>` : "";
  if (!values.length) return `<div class="chart-card account-trend-card">${header}${range.error ? "" : `<div class="empty">${esc(t(points.length ? "No comparable history values are available in this currency view." : "No account history in this date range"))}</div>`}${gapNote}${note}</div>`;
  const width = 640, height = 230, left = 82, right = 22, top = 22, bottom = 188;
  const rawMin = Math.min(...values), rawMax = Math.max(...values, 1), span = rawMax - rawMin || Math.max(Math.abs(rawMax), 1);
  const min = rawMin >= 0 ? Math.max(0, rawMin - span * .08) : rawMin - span * .08, max = rawMax + span * .08;
  const firstDate = Date.parse(points[0].date), lastDate = Date.parse(points.at(-1).date);
  const x = (point) => left + (Date.parse(point.date) - firstDate) / (lastDate - firstDate || 1) * (width - left - right);
  const y = (value) => bottom - (value - min) / (max - min || 1) * (bottom - top);
  const ticks = [max, min + (max - min) * .67, min + (max - min) * .33, min];
  const dateTicks = points.length <= 3 ? points : [points[0], points[Math.floor((points.length - 1) / 2)], points.at(-1)];
  const accountLines = accountSeries.map((entry, index) => {
    const lookup = new Map(entry.points.map((point) => [point.date, point]));
    const aligned = points.map((point) => lookup.get(point.date) || { date: point.date, value: null });
    return `<path class="account-trend-account-line" d="${historyLinePath(aligned, x, y)}" fill="none" stroke="${colorAt(index)}"><title>${esc(accountLabel(entry.account))}</title></path>`;
  }).join("");
  const markers = ["value", "cash"].map((field) => points.filter((point) => Number.isFinite(point[field])).map((point) => {
    const tooltip = `${formatDate(point.date)} · ${selectedLabel} · ${t(field === "value" ? "Total amount" : "Cash")}: ${trendAmount(point, field, selection.currency, selection.mode)}`;
    return `<g tabindex="0" role="img" aria-label="${esc(tooltip)}"><circle class="trend-hit" cx="${x(point).toFixed(1)}" cy="${y(point[field]).toFixed(1)}" r="14" fill="transparent"><title>${esc(tooltip)}</title></circle><circle cx="${x(point).toFixed(1)}" cy="${y(point[field]).toFixed(1)}" r="3.5" fill="${field === "value" ? "#21a7ff" : "#ffae18"}"><title>${esc(tooltip)}</title></circle></g>`;
  }).join("")).join("");
  return `<div class="chart-card account-trend-card">${header}<div class="chart-legend"><span><i style="background:#21a7ff"></i>${esc(t("Total amount"))}</span><span><i style="background:#ffae18"></i>${esc(t("Cash"))}</span></div>${gapNote}<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(`${t("Historic account total amount and cash")} · ${selection.currency}`)}">${ticks.map((tick) => `<line class="chart-grid" x1="${left}" y1="${y(tick).toFixed(1)}" x2="${width-right}" y2="${y(tick).toFixed(1)}"></line><text class="axis-label y-axis-label" x="${left-8}" y="${(y(tick)+3).toFixed(1)}">${esc(money(tick, selection.currency, 0))}</text>`).join("")}<text class="axis-title" x="16" y="${top+(bottom-top)/2}" transform="rotate(-90 16 ${top+(bottom-top)/2})">${esc(selection.currency)}</text>${accountLines}<path d="${historyLinePath(points, x, y)}" fill="none" stroke="#21a7ff" stroke-width="4" stroke-linejoin="round"></path><path d="${historyLinePath(points, x, y, "cash")}" fill="none" stroke="#ffae18" stroke-width="3" stroke-dasharray="7 6"></path>${markers}${dateTicks.map((point, index) => `<text class="axis-label" x="${x(point).toFixed(1)}" y="218" text-anchor="${index === 0 ? "start" : index === dateTicks.length-1 ? "end" : "middle"}">${esc(formatDate(point.date))}</text>`).join("")}</svg>${note}</div>`;
}

function rerenderAccountValueTrend() {
  const card = document.querySelector('[data-widget="account_trend"]');
  if (!card) return;
  const restoreView = preservePortfolioViewport();
  const restoreInteraction = preserveRenderedInteraction(card);
  const toolbar = card.querySelector(".dashboard-widget-toolbar");
  const template = document.createElement("template");
  template.innerHTML = renderAccountValueTrend();
  try {
    card.replaceChildren(...template.content.firstElementChild.childNodes);
    if (toolbar) card.prepend(toolbar);
    const board = $("analyticsBoard");
    if (board && !state.dashboard.edit) layoutDashboardCards(board);
    restoreInteraction();
  } finally { restoreView(); }
}

function longTermPersonKey(person) {
  const name = personFullName(person);
  return name && name !== "Family member" ? name : "Unassigned";
}

function longTermDates() {
  const dates = new Set([todayString()]);
  (state.accountTrend.accounts || []).forEach((entry) => {
    (entry.points || []).forEach((point) => {
      if (point.date) dates.add(point.date);
    });
  });
  return [...dates].sort((left, right) => left.localeCompare(right));
}

function emptyLongTermSeries(dates) {
  return Object.fromEntries(dates.map((date) => [date, 0]));
}

function addLongTermValue(groups, key, dates, valueByDate) {
  if (!groups[key]) groups[key] = emptyLongTermSeries(dates);
  dates.forEach((date) => {
    groups[key][date] += Number(valueByDate[date] || 0);
  });
}

function longTermSeriesHasValue(values, dates) {
  return dates.some((date) => Math.abs(Number(values[date] || 0)) > 0.005);
}

function longTermAccountSeries(dates) {
  const trendsById = new Map((state.accountTrend.accounts || []).map((entry) => [entry.account.id, entry]));
  return (state.localAccounts || [])
    .filter((account) => account.type === "Long-Term Savings")
    .map((account) => {
      const points = trendSeriesForAccount(trendsById.get(account.id));
      const values = emptyLongTermSeries(dates);
      if (points.length) {
        let latest = 0;
        dates.forEach((date) => {
          const point = points.find((item) => item.date === date);
          if (point) latest = Number(point.value || 0);
          values[date] = latest;
        });
      } else {
        dates.forEach((date) => { values[date] = normalizedAmount(accountCashBalance(account, date), account.currency || state.baseCurrency); });
      }
      return { account, values };
    });
}

function longTermData() {
  const dates = longTermDates();
  const today = dates.at(-1) || todayString();
  const byPerson = {};
  const byCategory = {};
  const total = emptyLongTermSeries(dates);
  const details = [];
  let monthly = 0;

  (state.localFunds || [])
    .filter((fund) => state.longTermIncludePension || String(fund.kind || "").trim().toLowerCase() !== "pension")
    .forEach((fund) => {
    const amount = normalizedAmount(fund.amount, state.baseCurrency);
    const values = Object.fromEntries(dates.map((date) => [date, amount]));
    const people = (fund.persons || []).length ? fund.persons : [{ name: "Unassigned" }];
    const share = amount / Math.max(people.length, 1);
    dates.forEach((date) => { total[date] += amount; });
    people.forEach((person) => {
      addLongTermValue(byPerson, longTermPersonKey(person), dates, Object.fromEntries(dates.map((date) => [date, share])));
    });
    addLongTermValue(byCategory, fund.kind || "Fund", dates, values);
    const monthlyEstimate = fund.kind === "Pension" && fund.monthly_estimate !== null && fund.monthly_estimate !== undefined
      ? Number(fund.monthly_estimate || 0)
      : null;
    monthly += Number(monthlyEstimate || 0);
    details.push({ label: [fund.kind, fund.fund_name || "", fund.pension_id].filter(Boolean).join(" · "), value: amount, monthly: monthlyEstimate, type: fund.kind || "Fund" });
    });

  longTermAccountSeries(dates).forEach(({ account, values }) => {
    if (!longTermSeriesHasValue(values, dates)) return;
    const people = (account.persons || []).length ? account.persons : [{ name: "Unassigned" }];
    dates.forEach((date) => { total[date] += Number(values[date] || 0); });
    people.forEach((person) => {
      addLongTermValue(
        byPerson,
        longTermPersonKey(person),
        dates,
        Object.fromEntries(dates.map((date) => [date, Number(values[date] || 0) / Math.max(people.length, 1)])),
      );
    });
    addLongTermValue(byCategory, t("accountHoldingsCash"), dates, values);
    details.push({ label: accountLabel(account), value: Number(values[today] || 0), monthly: 0, type: t("accountHoldingsCash") });
  });

  const sortByLatest = (left, right) => Number(right.values[today] || 0) - Number(left.values[today] || 0);
  return {
    dates,
    today,
    total,
    byPerson,
    byCategory,
    details,
    monthly,
    lineSets: {
      total: [{ label: "Total long-term", values: total }],
      people: Object.entries(byPerson).map(([label, values]) => ({ label, values })).sort(sortByLatest),
      funds: Object.entries(byCategory).map(([label, values]) => ({ label, values })).sort(sortByLatest),
    },
  };
}

function renderLongTermDashboard() {
  const data = longTermData();
  const view = ["total", "people", "funds"].includes(state.longTermView) ? state.longTermView : "total";
  const lines = data.lineSets[view] || data.lineSets.total;
  const latest = Number(data.total[data.today] || 0);
  const pensionToggle = `
    <label class="long-term-pension-toggle">
      <input type="checkbox" data-long-term-include-pension ${state.longTermIncludePension ? "checked" : ""} />
      <span>${esc(optionLabel("Include pension"))}</span>
    </label>`;
  if (!data.details.length || !lines.length) {
    return `
      <div class="chart-card long-term-card">
        <div class="chart-header">
          <div class="chart-title">Long-term funds</div>
          <div class="long-term-controls">${pensionToggle}</div>
        </div>
        <div class="empty">${state.longTermIncludePension ? "No long-term funds or savings accounts yet" : "No non-pension savings to display"}</div>
      </div>`;
  }

  const width = 640;
  const height = 230;
  const padLeft = 116;
  const padRight = 22;
  const padTop = 22;
  const padBottom = 40;
  const plotWidth = width - padLeft - padRight;
  const plotHeight = height - padTop - padBottom;
  const allValues = lines.flatMap((line) => data.dates.map((date) => Number(line.values[date] || 0)));
  const rawMax = Math.max(...allValues, 1);
  const max = rawMax * 1.08;
  const x = (_date, index) => padLeft + (index / Math.max(1, data.dates.length - 1)) * plotWidth;
  const yValue = (value) => padTop + plotHeight - (Number(value || 0) / (max || 1)) * plotHeight;
  const yTicks = [max, max * 0.67, max * 0.33, 0];
  const xTicks = data.dates.length <= 3 ? data.dates : [data.dates[0], data.dates[Math.floor((data.dates.length - 1) / 2)], data.dates.at(-1)];
  const paths = lines.map((line, index) => {
    const points = data.dates.map((date) => ({ date, value: Number(line.values[date] || 0) }));
    const path = linePath(points, (_point, pointIndex) => x(_point.date, pointIndex), (point) => yValue(point.value));
    const color = colorAt(index);
    return `
      <path class="long-term-line" d="${path}" fill="none" stroke="${color}"></path>
      ${points.map((point, pointIndex) => `
        <circle class="trend-hit" cx="${x(point.date, pointIndex).toFixed(1)}" cy="${yValue(point.value).toFixed(1)}" r="15" fill="transparent">
          <title>${esc(`${formatDate(point.date)}\n${line.label}\n${money(point.value, state.baseCurrency, 0)}`)}</title>
        </circle>
      `).join("")}
    `;
  }).join("");
  const lineLegend = lines.map((line, index) => `
    <span title="${esc(`${line.label}\n${money(Number(line.values[data.today] || 0), state.baseCurrency, 0)}`)}"><i style="background:${colorAt(index)}"></i>${esc(line.label)}</span>
  `).join("");
  const personStats = Object.entries(data.byPerson)
    .sort(([, left], [, right]) => Number(right[data.today] || 0) - Number(left[data.today] || 0))
    .slice(0, 4);
  const monthlySummary = state.longTermIncludePension
    ? ` · <span class="${data.monthly ? "" : "muted-inline"}">${esc(optionLabel("Monthly pension estimate"))} ${data.monthly ? fmt(data.monthly, 0) : optionLabel("N/A")}</span>`
    : "";
  return `
    <div class="chart-card long-term-card">
      <div class="chart-header">
        <div>
          <div class="chart-title">Long-term funds</div>
          <small class="chart-subtitle">${esc(optionLabel("Saved"))} ${money(latest, state.baseCurrency, 0)}${monthlySummary}</small>
        </div>
        <div class="long-term-controls">
          <div class="long-term-control-row">
            ${pensionToggle}
            <div class="dashboard-view-toggle long-term-toggle" aria-label="Long-term dashboard view">
              <button type="button" data-long-term-view="total" class="${view === "total" ? "active" : ""}">Total</button>
              <button type="button" data-long-term-view="people" class="${view === "people" ? "active" : ""}">People</button>
              <button type="button" data-long-term-view="funds" class="${view === "funds" ? "active" : ""}">Funds</button>
            </div>
          </div>
          <div class="chart-legend long-term-legend">${lineLegend}</div>
        </div>
      </div>
      <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Long-term funds line graph">
        ${yTicks.map((tick) => {
          const tickY = yValue(tick);
          return `
            <line class="chart-grid" x1="${padLeft}" y1="${tickY.toFixed(1)}" x2="${width - padRight}" y2="${tickY.toFixed(1)}"></line>
            <text class="axis-label y-axis-label" x="${padLeft - 8}" y="${(tickY + 3).toFixed(1)}">${money(tick, state.baseCurrency, 0)}</text>
          `;
        }).join("")}
        <line class="axis-line" x1="${padLeft}" y1="${height - padBottom}" x2="${width - padRight}" y2="${height - padBottom}"></line>
        <line class="axis-line" x1="${padLeft}" y1="${padTop}" x2="${padLeft}" y2="${height - padBottom}"></line>
        ${paths}
        ${xTicks.map((date, index) => {
          const tickX = x(date, data.dates.indexOf(date));
          const anchor = index === 0 ? "start" : index === xTicks.length - 1 ? "end" : "middle";
          return `<text class="axis-label" x="${tickX.toFixed(1)}" y="${height - 12}" text-anchor="${anchor}">${esc(formatDate(date))}</text>`;
        }).join("")}
      </svg>
      <div class="long-term-summary">
        ${personStats.length ? personStats.map(([label, values], index) => `
          <span title="${esc(`${label}\n${money(values[data.today], state.baseCurrency, 0)}`)}"><i style="background:${colorAt(index)}"></i>${esc(label)} <b>${money(values[data.today], state.baseCurrency, 0)}</b></span>
        `).join("") : '<span>No assigned family members</span>'}
      </div>
    </div>`;
}

function renderMarketCostBars(items) {
  const top = [...items].sort((a, b) => normalizedField(b, "market_value") - normalizedField(a, "market_value")).slice(0, 7);
  const width = 360;
  const longestLabel = Math.max(9, ...top.map((item) => String(item.holding.symbol || "").length));
  const padBottom = 44 + Math.max(0, longestLabel - 9) * 3;
  const height = 168 + padBottom;
  const padLeft = 28;
  const padRight = 22;
  const padTop = 22;
  const plotHeight = height - padTop - padBottom;
  const rows = top.map((item) => ({
    symbol: item.holding.symbol,
    market: Math.max(0, normalizedField(item, "market_value")),
    cost: Math.max(0, normalizedField(item, "cost_basis")),
    localMarket: Math.max(0, Number(item.holding.market_value || 0)),
    localCost: Math.max(0, Number(item.holding.cost_basis || 0)),
    currency: item.holding.currency || state.baseCurrency,
  }));
  const max = Math.max(...rows.flatMap((row) => [row.market, row.cost]), 1);
  const groupWidth = (width - padLeft - padRight) / Math.max(rows.length, 1);
  const barWidth = Math.min(14, Math.max(6, groupWidth * 0.24));
  const gap = Math.min(5, Math.max(3, groupWidth * 0.08));
  const baseline = height - padBottom;
  const barHeight = (value) => {
    if (!value) return 0;
    return Math.max(3, (value / max) * plotHeight);
  };
  return `
    <div class="chart-card area-card comparison-card">
      <div class="chart-header">
        <div class="chart-title">Market vs cost basis</div>
        <div class="chart-legend" aria-hidden="true">
          <span><i class="market-key"></i>Market</span>
          <span><i class="cost-key"></i>Cost</span>
        </div>
      </div>
      <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Market value compared with cost basis">
        <defs>
          <linearGradient id="barMarket" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stop-color="#8c86ff" />
            <stop offset="100%" stop-color="#5b58f6" />
          </linearGradient>
          <linearGradient id="barCost" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stop-color="#f5f6fb" />
            <stop offset="100%" stop-color="#d9dde8" />
          </linearGradient>
        </defs>
        <line class="chart-grid" x1="${padLeft}" y1="${padTop}" x2="${width - padRight}" y2="${padTop}"></line>
        <line class="chart-grid" x1="${padLeft}" y1="${padTop + plotHeight / 2}" x2="${width - padRight}" y2="${padTop + plotHeight / 2}"></line>
        <line class="axis-line" x1="${padLeft}" y1="${baseline}" x2="${width - padRight}" y2="${baseline}"></line>
        ${rows.map((row, index) => {
          const center = padLeft + groupWidth * index + groupWidth / 2;
          const marketHeight = barHeight(row.market);
          const costHeight = barHeight(row.cost);
          const marketX = center - barWidth - gap / 2;
          const costX = center + gap / 2;
          const labelX = center + 6;
          const labelY = baseline + 16;
          const localTooltip = row.currency !== state.baseCurrency
            ? `\nLocal market: ${money(row.localMarket, row.currency, 0)}\nLocal cost: ${money(row.localCost, row.currency, 0)}`
            : "";
          const tooltip = `${row.symbol}\nMarket: ${money(row.market, state.baseCurrency, 0)}\nCost: ${money(row.cost, state.baseCurrency, 0)}${localTooltip}`;
          return `
            <g>
              <title>${esc(tooltip)}</title>
              <rect class="comparison-bar market-bar" x="${marketX.toFixed(1)}" y="${(baseline - marketHeight).toFixed(1)}" width="${barWidth.toFixed(1)}" height="${marketHeight.toFixed(1)}" rx="4" fill="url(#barMarket)"></rect>
              <rect class="comparison-bar cost-bar" x="${costX.toFixed(1)}" y="${(baseline - costHeight).toFixed(1)}" width="${barWidth.toFixed(1)}" height="${costHeight.toFixed(1)}" rx="4" fill="url(#barCost)"></rect>
              <text class="tilted-axis-label comparison-axis-label" x="${labelX.toFixed(1)}" y="${labelY.toFixed(1)}" transform="rotate(-25 ${labelX.toFixed(1)} ${labelY.toFixed(1)})">${esc(row.symbol)}</text>
            </g>
          `;
        }).join("")}
      </svg>
    </div>`;
}

function renderDonut(groups, title, centerLabel, total, centerSub = null, extraClass = "") {
  const circumference = 2 * Math.PI * 42;
  let offset = 0;
  const visibleGroups = groups.slice(0, 6);
  const localizedTitle = optionLabel(title);
  const groupLabel = (label) => extraClass === "currency-allocation-card" && label !== "Unknown" && label !== "Other currencies"
    ? currencyDisplayLabel(label) : optionLabel(label);
  const tooltipLabel = (label) => extraClass === "currency-allocation-card" && label !== "Unknown" && label !== "Other currencies"
    ? currencySymbol(label) : optionLabel(label);
  const requestedCenterSub = centerSub || (state.language === "he" ? ["נכס", "מוביל"] : ["TOP", "ASSET"]);
  const centerSubLines = requestedCenterSub.filter(Boolean).map(groupLabel);
  const centerSubText = `<foreignObject x="45" y="66" width="40" height="18" aria-hidden="true"><div xmlns="http://www.w3.org/1999/xhtml" class="donut-center-caption" dir="auto" title="${esc(requestedCenterSub.filter(Boolean).map(tooltipLabel).join(" "))}">${centerSubLines.slice(0, 2).map((line) => `<span>${esc(line)}</span>`).join("")}</div></foreignObject>`;
  return `
    <div class="chart-card donut-card ${esc(extraClass)}">
      <div class="chart-title">${esc(localizedTitle)}</div>
      <svg viewBox="0 0 130 130" role="img" aria-label="${esc([localizedTitle, centerLabel, ...centerSubLines].filter(Boolean).join(" · "))}">
        <circle cx="65" cy="65" r="42" fill="none" stroke="#202a3f" stroke-width="14"></circle>
        ${visibleGroups.map((group, index) => {
          const dash = total ? (group.value / total) * circumference : 0;
          const percent = total ? Math.round(group.value / total * 100) : 0;
          const baseAmount = group.amountUnavailable ? optionLabel("Not available") : money(group.value, state.baseCurrency, 0);
          const tooltip = `${tooltipLabel(group.label)}\n${baseAmount}\n${percent}%${group.localAmountText ? `\n${group.localAmountText}` : ""}`;
          const circle = `<circle cx="65" cy="65" r="42" fill="none" stroke="${colorAt(index)}" stroke-width="14" stroke-dasharray="${dash.toFixed(1)} ${(circumference - dash).toFixed(1)}" stroke-dashoffset="${(-offset).toFixed(1)}" transform="rotate(-90 65 65)"><title>${esc(tooltip)}</title></circle>`;
          offset += dash;
          return circle;
        }).join("")}
        <circle cx="65" cy="65" r="28" fill="#171c24" stroke="#2f3848" stroke-width="2"></circle>
        <text x="65" y="60" class="donut-center">${esc(centerLabel)}</text>
        ${centerSubText}
      </svg>
      <div class="donut-legend">
        ${visibleGroups.map((group, index) => {
          const percent = total ? Math.round(group.value / total * 100) : 0;
          const cashAmount = group.label === "Cash" ? ` · ${money(group.value, state.baseCurrency, 0)}` : "";
          const localAmount = group.localAmountText ? `<bdi class="currency-exposure-amount" dir="auto">${esc(group.localAmountText)}</bdi>` : "";
          const baseAmount = group.amountUnavailable ? optionLabel("Not available") : money(group.value, state.baseCurrency, 0);
          const tooltip = `${tooltipLabel(group.label)} · ${baseAmount} · ${percent}%${group.localAmountText ? ` · ${group.localAmountText}` : ""}`;
          return `<span title="${esc(tooltip)}"><i style="background:${colorAt(index)}"></i>${esc(groupLabel(group.label))} ${percent}%${cashAmount}${localAmount}</span>`;
        }).join("")}
      </div>
    </div>`;
}

function renderCurrencyAllocation(groups, total) {
  const quotes = Object.entries(state.fxRates || {}).map(([pair, rate]) => ({ pair, quote: { rate } }));
  const convert = PortfolioTradePlanner.converter(quotes, state.baseCurrency);
  const known = groups.filter((group) => group.label !== "Unknown");
  const unknown = groups.find((group) => group.label === "Unknown");
  const visible = known.slice(0, 4);
  const other = sum(known.slice(4).map((group) => group.value));
  if (other) visible.push({ label: "Other currencies", value: other, amountUnavailable: known.slice(4).some((group) => group.amountUnavailable) });
  if (unknown) visible.push(unknown);
  visible.sort((left, right) => right.value - left.value);
  const topPercent = total ? Math.round((visible[0]?.value || 0) / total * 100) : 0;
  const displayed = visible.map((group) => {
    const aggregate = ["Unknown", "Other currencies"].includes(group.label);
    const currency = aggregate ? state.baseCurrency : group.label;
    const amount = group.amountUnavailable || typeof group.value !== "number" || !Number.isFinite(group.value)
      ? null : convert(group.value, state.baseCurrency, currency);
    const text = amount !== null && Number.isFinite(amount) ? money(amount, currency, 0) : optionLabel("Not available");
    return { ...group, localAmountText: aggregate ? `${optionLabel("Base equivalent")}: ${text}` : text };
  });
  return renderDonut(displayed, "Economic currency exposure", `${topPercent}%`, total, [visible[0]?.label || state.baseCurrency], "currency-allocation-card");
}

function cashByCurrencyData() {
  const totals = {};
  portfolioAccounts().forEach((account) => {
    const currency = account.currency || state.baseCurrency;
    const amount = Math.max(0, accountCashBalance(account));
    if (amount <= 0.005) return;
    totals[currency] = (totals[currency] || 0) + amount;
  });
  return Object.entries(totals)
    .map(([currency, amount]) => ({
      currency,
      amount,
      baseValue: normalizedAmount(amount, currency),
    }))
    .sort((left, right) => right.baseValue - left.baseValue);
}

function renderCashByCurrencyBars() {
  const rows = cashByCurrencyData();
  const title = optionLabel("Cash by currency");
  if (!rows.length) {
    return `
      <div class="chart-card cash-currency-card">
        <div class="chart-title">${esc(title)}</div>
        <div class="empty">${esc(optionLabel("No cash balances"))}</div>
      </div>`;
  }
  const max = Math.max(...rows.map((row) => row.baseValue), 1);
  return `
    <div class="chart-card cash-currency-card">
      <div class="chart-title">${esc(title)}</div>
      <div class="cash-currency-bars" role="img" aria-label="${esc(title)}">
        ${rows.map((row, index) => {
          const width = Math.max(row.baseValue / max * 100, 2);
          const amount = fmt(row.amount, 0);
          const tooltip = `${bidiIsolate(`${amount}${currencySymbol(row.currency)}`, "ltr")}\n${optionLabel("Base equivalent")}: ${money(row.baseValue, state.baseCurrency, 0)}`;
          return `
            <div class="cash-currency-row" title="${esc(tooltip)}">
              <div class="cash-currency-label">
                <span>${esc(currencyDisplayLabel(row.currency))}</span>
                <b>${esc(amount)}</b>
              </div>
              <div class="cash-currency-track"><i style="width:${width.toFixed(1)}%;background:${colorAt(index)}"></i></div>
            </div>`;
        }).join("")}
      </div>
    </div>`;
}

function isBondHolding(holding = {}) {
  return [holding.asset_class, holding.asset_sub_class]
    .some((value) => String(value || "").toUpperCase() === "BOND");
}

function bondsByCurrencyData(items) {
  const groups = (items || []).reduce((totals, item) => {
    const holding = item.holding || {};
    if (!isBondHolding(holding)) return totals;
    const currency = String(holding.currency || state.baseCurrency).toUpperCase();
    const group = totals[currency] || { currency, amount: 0, positions: 0 };
    group.amount += Number(holding.market_value || 0);
    group.positions += 1;
    totals[currency] = group;
    return totals;
  }, {});
  return Object.values(groups)
    .map((group) => ({
      ...group,
      baseValue: normalizedAmount(group.amount, group.currency),
    }))
    .sort((left, right) => Math.abs(right.baseValue) - Math.abs(left.baseValue));
}

function renderBondsByCurrency(items) {
  const rows = bondsByCurrencyData(items);
  const title = optionLabel("Bonds by currency");
  if (!rows.length) {
    return `
      <div class="chart-card bond-currency-card">
        <div class="chart-title">${esc(title)}</div>
        <div class="empty">${esc(optionLabel("No bond holdings"))}</div>
      </div>`;
  }
  const max = Math.max(...rows.map((row) => Math.abs(row.baseValue)), 1);
  const totalBaseValue = sum(rows.map((row) => row.baseValue));
  const positionCount = sum(rows.map((row) => row.positions));
  const positionLabel = optionLabel(positionCount === 1 ? "bond position" : "bond positions");
  return `
    <div class="chart-card bond-currency-card">
      <div class="chart-header bond-currency-header">
        <div>
          <div class="chart-title">${esc(title)}</div>
          <span class="chart-subtitle">${fmt(positionCount, 0)} ${esc(positionLabel)} · ${esc(optionLabel("Base equivalent"))} ${money(totalBaseValue, state.baseCurrency, 0)}</span>
        </div>
      </div>
      <div class="bond-currency-bars" role="img" aria-label="${esc(title)}">
        ${rows.map((row, index) => {
          const width = Math.max(Math.abs(row.baseValue) / max * 100, 2);
          const amount = fmt(row.amount, 0);
          const rowPositionLabel = optionLabel(row.positions === 1 ? "bond position" : "bond positions");
          const tooltip = `${bidiIsolate(`${amount}${currencySymbol(row.currency)}`, "ltr")}\n${row.positions} ${rowPositionLabel}\n${optionLabel("Base equivalent")}: ${money(row.baseValue, state.baseCurrency, 0)}`;
          return `
            <div class="bond-currency-row" title="${esc(tooltip)}">
              <div class="bond-currency-label">
                <span>${esc(currencyDisplayLabel(row.currency))}</span>
                <b>${esc(amount)}</b>
              </div>
              <div class="bond-currency-track"><i style="width:${width.toFixed(1)}%;background:${colorAt(index)}"></i></div>
            </div>`;
        }).join("")}
      </div>
    </div>`;
}

function industryHoldingsBySecurity(items) {
  const groups = new Map();
  for (const item of items) {
    const h = item.holding;
    const symbol = String(h.symbol || "Unknown");
    const market = String(h.stock_market || item.exchange || holdingMarketKey(h)).toUpperCase();
    const identity = [symbol.toUpperCase(), market, h.currency || "", h.asset_class || "", h.asset_sub_class || "",
      h.option_type || "", h.underlying_symbol || "", h.expiration_date || "", h.strike_price ?? "", h.contract_multiplier ?? ""].join("|");
    if (!groups.has(identity)) groups.set(identity, { symbol, name:h.name || symbol, stockMarket:holdingMarketKey(h),
      assetClass:String(h.asset_class || "").toUpperCase(), assetSubClass:String(h.asset_sub_class || "").toUpperCase(),
      industrySource:item.industry_source || "", nativeCurrency:h.currency || "", listingMarket:market,
      strikePrice:h.strike_price, expirationDate:h.expiration_date || "", optionType:h.option_type || "", value:0, accounts:new Map() });
    const group = groups.get(identity);
    const value = Math.abs(normalizedField(item, "market_value"));
    group.value += value;
    if (item.industry_source === "manual") group.industrySource = "manual";
    const account = (state.localAccounts || []).find(row => row.id === h.account_id);
    const accountId = h.account_id || h.account || "Unassigned";
    const label = h.account || account?.account_id || optionLabel("Unassigned");
    if (!group.accounts.has(accountId)) group.accounts.set(accountId, {label, quantity:0, value:0});
    const row = group.accounts.get(accountId);
    row.value += value;
    row.quantity = row.quantity !== null && Number.isFinite(h.quantity) ? row.quantity + h.quantity : null;
  }
  return [...groups.values()].map(group => ({...group, accounts:[...group.accounts.values()]})).sort((a,b) => b.value-a.value);
}

function industryHoldingHtml(holding) {
  const title = [
    `${holding.name}: ${optionLabel("Gross value")}: ${money(holding.value, state.baseCurrency, 0)}`,
    `${optionLabel("Stock market")}: ${holding.listingMarket} · ${optionLabel("Currency")}: ${currencyDisplayLabel(holding.nativeCurrency)}`,
    holding.strikePrice !== null && holding.strikePrice !== undefined ? `${optionLabel("Strike")}: ${fmt(holding.strikePrice, 4)}` : "",
    holding.expirationDate ? `${optionLabel("Expiration Date")}: ${formatDate(holding.expirationDate)}` : "",
    ...holding.accounts.map(account => `${optionLabel("Account")}: ${account.label} · ${optionLabel("Quantity")}: ${account.quantity === null ? optionLabel("Not available") : fmt(account.quantity, 4)} · ${optionLabel("Gross value")}: ${money(account.value, state.baseCurrency, 0)}`),
  ].filter(Boolean).join("\n");
  const isBond = holding.assetClass === "BOND" || holding.assetSubClass === "BOND";
  if (isBond) return `<span tabindex="0" title="${esc(title)}">${esc(holding.symbol)}</span>`;
  const actionLabel = holding.industrySource === "manual" ? "Edit manual industry" : "Classify industry";
  return `<button class="industry-holding-button${holding.industrySource === "manual" ? " is-manual" : ""}" type="button" data-classify-industry-symbol="${esc(holding.symbol)}" data-classify-industry-market="${esc(holding.stockMarket)}" title="${esc(`${optionLabel(actionLabel)}\n${title}`)}"><span>${esc(holding.symbol)}</span><i aria-hidden="true">✎</i><span class="sr-only">${esc(optionLabel(actionLabel))}</span></button>`;
}

function renderIndustrySplit(items) {
  const groups = Object.values(items.reduce((result, item) => {
    const label = industryLabel(item) || "Not classified";
    const value = Math.abs(normalizedField(item, "market_value"));
    const group = result[label] || { label, value: 0, holdings: [], items: [] };
    group.value += value;
    group.items.push(item);
    result[label] = group;
    return result;
  }, {}))
    .map((group) => ({ ...group, label: industryDisplayLabel(group.label), holdings: industryHoldingsBySecurity(group.items) }))
    .sort((a, b) => b.value - a.value);
  const total = sum(groups.map((group) => group.value));
  const combinedCash = sum(portfolioAccounts().map(accountRiskCashValue));
  const combinedDebt = sum(portfolioAccounts().map((account) => Math.max(0, -accountRiskCashValue(account))));
  const portfolioHorizons = portfolioAccounts().map(accountHorizonYears).filter((value) => value !== null);
  const horizonYears = portfolioHorizons.length ? Math.min(...portfolioHorizons) : null;
  groups.forEach((group) => {
    const allocatedCash = total ? combinedCash * (group.value / total) : 0;
    group.risk = riskScoreForItems(group.items, {
      label: `${group.label} industry risk`,
      cash: allocatedCash,
      cashAccounts: portfolioAccounts().map(account => ({account_id:String(account.id),currency:account.currency,value:riskStrictBaseValue(accountNativeCashBalance(account),account.currency) === null ? null : riskStrictBaseValue(accountNativeCashBalance(account),account.currency) * (total ? group.value/total : 0)})),
      loanAccounts:typeof riskLoanAccounts==="function"?riskLoanAccounts(portfolioAccounts()).map(row=>({...row,
        ...Object.fromEntries(["value","principal","accrued_interest","annual_interest"].map(field=>[field,Number.isFinite(row[field])?row[field]*(total?group.value/total:0):row[field]]))})):[],
      cashDebt: total ? combinedDebt * (group.value / total) : 0,
      horizonYears,
    });
  });
  const totalRisk = state.riskSnapshot?.total || portfolioRiskSnapshot(items).total;
  return `
    <div class="chart-card industry-split-card">
      <div class="chart-header">
        <div>
          <div class="chart-title">Industry split</div>
          <span class="chart-subtitle">${state.language === "he" ? `${groups.length} ענפים · ההפסד בתרחיש לחץ לכל ענף מחושב בנפרד ואחוזיו אינם מתחברים להפסד הכולל` : `${groups.length} industries · each industry stress loss is assessed separately; percentages do not add to the total`}</span>
        </div>
        <div class="industry-total-risk">
          <small>${esc(optionLabel("Total portfolio stress loss"))}</small>
          ${riskBadge(totalRisk)}
        </div>
      </div>
      <div class="industry-split-list" data-preserve-scroll="industry-split">
        ${groups.map((group, index) => {
          const percent = total ? group.value / total * 100 : 0;
          return `
            <div class="industry-split-row">
              <div class="industry-split-head">
                <b>${esc(group.label)}</b>
                <div class="industry-holdings">
                  ${group.holdings.map((holding) => industryHoldingHtml(holding)).join("")}
                </div>
                <div class="industry-split-metrics">
                  <span>${money(group.value, state.baseCurrency, 0)} · ${fmt(percent, 1)}%</span>
                  <small>${esc(optionLabel("Industry stress loss"))}</small>
                  ${riskBadge(group.risk)}
                </div>
              </div>
              <div class="industry-split-track" title="${esc(`${group.label}: ${fmt(percent, 1)}%`)}">
                <i style="width:${Math.max(percent, 0.8)}%;background:${colorAt(index)}"></i>
              </div>
            </div>
          `;
        }).join("")}
      </div>
    </div>`;
}

function renderMiniBars(items) {
  const top = [...items].sort((a, b) => normalizedField(b, "market_value") - normalizedField(a, "market_value")).slice(0, 12);
  const max = Math.max(...top.map((item) => normalizedField(item, "market_value")), 1);
  return `
    <div class="chart-card bars-card">
      <div class="chart-header">
        <div class="chart-title">Top holdings</div>
        <div class="chart-legend" aria-hidden="true">
          <span><i style="background:#21a7ff"></i>Market value</span>
        </div>
      </div>
      <div class="mini-bars">
        ${top.map((item, index) => {
          const value = normalizedField(item, "market_value");
          const localValue = Number(item.holding.market_value || 0);
          const currency = item.holding.currency || state.baseCurrency;
          const localTooltip = currency !== state.baseCurrency ? `\nLocal value: ${money(localValue, currency, 0)}` : "";
          const tooltip = `${item.holding.symbol}\nMarket value: ${money(value, state.baseCurrency, 0)}${localTooltip}`;
          return `<div class="mini-bar-wrap" title="${esc(tooltip)}">
            <div class="mini-bar" style="height:${Math.max(6, (value / max) * 112)}px;background:${colorAt(index)}"></div>
            <span>${String(index + 1).padStart(2, "0")}</span>
          </div>`;
        }).join("")}
      </div>
      <div class="mini-bars-legend">
        ${top.slice(0, 6).map((item, index) => `
          <span title="${esc(item.holding.symbol)}"><i style="background:${colorAt(index)}"></i>${String(index + 1).padStart(2, "0")} - ${esc(item.holding.symbol.slice(0, 8))}</span>
        `).join("")}
      </div>
    </div>`;
}

function renderCompleteness(items) {
  const total = items.length;
  const metrics = [
    ["Price history", "price history", "#21a7ff"],
    ["Profit trend", "profit", "#ffae18"],
    ["Dividend trend", "dividend", "#9b4dff"],
  ].map(([label, missingLabel]) => {
    const usable = (metric) => metric && ["ok", "partial", "stale"].includes(metric.state);
    const ok = items.filter((item) => missingLabel === "price history"
      ? Object.values(item.price_ranges || {}).some(usable)
      : usable(item[missingLabel === "profit" ? "profit_trend" : "dividend_trend"])).length;
    return { label, ok, total, percent: total ? Math.round((ok / total) * 100) : 0 };
  });
  return `
    <div class="chart-card meters-card">
      <div class="chart-title">Provider data coverage</div>
      ${items.some((item) => ["refreshing", "queued", "updating"].includes(item.analytics_state)) ? `<p class="section-note">${esc(t("Updating analytics in the background"))}</p>` : ""}
      <div class="coverage-list">
        ${metrics.map((metric, index) => `
          <div class="coverage-row" title="${esc(`${metric.ok} of ${metric.total} positions have ${metric.label.toLowerCase()} data`)}">
            <div class="coverage-row-head">
              <span>${esc(metric.label)}</span>
              <b>${metric.percent}%</b>
            </div>
            <div class="coverage-bar">
              <i style="width:${metric.percent}%;--bar-color:${colorAt(index)}"></i>
            </div>
            <small>${metric.ok}/${metric.total} positions with data</small>
          </div>
        `).join("")}
      </div>
    </div>`;
}

function renderProfitBars(items) {
  const quotes = Object.entries(state.fxRates || {}).map(([pair, rate]) => ({ pair, quote: { rate } }));
  const convert = PortfolioTradePlanner.converter(quotes, state.baseCurrency);
  const entries = items.map((item) => {
    const currency = item.holding.currency;
    const amount = item.holding.unrealized_profit;
    return { item, currency, local: convert(amount, currency, currency),
      value: convert(amount, currency), ils: convert(amount, currency, "ILS") };
  });
  const unavailable = entries.filter((entry) => entry.value === null).length;
  const top = entries.filter((entry) => entry.value !== null)
    .sort((a, b) => Math.abs(b.value) - Math.abs(a.value))
    .slice(0, 10);
  const total = unavailable ? t("Not available") : money(sum(entries.map((entry) => entry.value)), state.baseCurrency, 0);
  const maxAbs = Math.max(...top.map((entry) => Math.abs(entry.value)), 1);
  const longestAmount = Math.max(1, ...top.map((entry) => String(fmt(entry.value, 0)).length));
  const longestSymbol = Math.max(9, ...top.map((entry) => String(entry.item.holding.symbol || "").length));
  const minBarSlot = Math.max(36, longestAmount * 6.5 + 10);
  const padLeft = Math.max(38, Math.ceil(longestSymbol * 6 * Math.cos(25 * Math.PI / 180) - minBarSlot / 2 - 2));
  const padRight = 26;
  const baseline = 78;
  const topGuide = 25;
  const symbolY = baseline + 82;
  const height = symbolY + Math.max(32, Math.ceil(longestSymbol * 3) + 10);
  const width = Math.max(430, padLeft + padRight + top.length * minBarSlot);
  const barSlot = (width - padLeft - padRight) / Math.max(1, top.length);
  const barWidth = Math.min(22, Math.max(8, barSlot * 0.54));
  const gainColor = "#726dff";
  const lossColor = "#ff5f6d";
  return `
    <div class="chart-card line-card profit-chart-card">
      <div class="chart-header">
        <div>
          <div class="chart-title">${esc(t("Unrealized P/L by holding"))}</div>
          <span class="chart-subtitle profit-total-summary">${esc(optionLabel("Total P/L"))} ${esc(total)} · ${esc(t("Chart currency"))}: ${esc(currencyDisplayLabel(state.baseCurrency))}</span>
        </div>
        <div class="chart-legend"><span><i style="background:${gainColor}"></i>${esc(t("Gain"))}</span><span><i style="background:${lossColor}"></i>${esc(t("Loss"))}</span></div>
      </div>
      <div class="profit-chart-scroll"><svg viewBox="0 0 ${width} ${height}" style="min-width:${width}px" role="group" aria-label="${esc(t("Unrealized profit and loss by holding"))}">
        <line x1="${padLeft}" y1="${topGuide}" x2="${width - padRight}" y2="${topGuide}"></line>
        <line x1="${padLeft}" y1="${baseline}" x2="${width - padRight}" y2="${baseline}" class="axis-line"></line>
        ${top.map(({ item, value, local, currency, ils }, index) => {
          const tooltip = `${item.holding.symbol}\n${t("Local P/L")}: ${money(local, currency, 2)}\n${t("Converted to ILS")}: ${ils === null ? t("Not available") : money(ils, "ILS", 2)}\n${t("ILS P/L uses the current saved exchange rate, not historical FX gains or losses.")}`;
          const barHeight = Math.max(3, Math.abs(value) / maxAbs * 48);
          const x = padLeft + index * barSlot + (barSlot - barWidth) / 2;
          const y = value >= 0 ? baseline - barHeight : baseline;
          const color = value >= 0 ? gainColor : lossColor;
          const labelY = value >= 0 ? topGuide - 8 : baseline + 48 + 8;
          return `
          <g tabindex="0" role="img" data-profit-holding-key="${esc(JSON.stringify([item.holding.account_id, item.holding.symbol, item.holding.stock_market, currency]))}" aria-label="${esc(tooltip)}" aria-describedby="profitChartTooltip">
            <rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${barWidth.toFixed(1)}" height="${barHeight.toFixed(1)}" rx="4" fill="${color}" opacity="${value >= 0 ? "1" : "0.94"}"></rect>
            <text class="profit-value-label" x="${(x + barWidth / 2).toFixed(1)}" y="${labelY.toFixed(1)}" dominant-baseline="${value >= 0 ? "auto" : "hanging"}" direction="ltr" unicode-bidi="isolate">${fmt(value, 0)}</text>
          </g>
        `;
        }).join("")}
        ${top.map(({ item }, index) => {
          const x = padLeft + index * barSlot + barSlot / 2 + 10;
          const y = symbolY;
          return `<text class="tilted-axis-label" x="${x.toFixed(1)}" y="${y}" transform="rotate(-25 ${x.toFixed(1)} ${y})">${esc(item.holding.symbol)}</text>`;
        }).join("")}
      </svg></div>
      <div id="profitChartTooltip" class="profit-chart-tooltip" role="tooltip" hidden></div>
      ${unavailable ? `<p class="section-note">${esc(t("Holdings with unavailable P/L or chart-currency conversion are omitted; total P/L is unavailable."))}</p>` : ""}
    </div>`;
}

function showProfitChartTooltip(event) {
  const bar = event.target.closest?.("[data-profit-holding-key]");
  if (!bar) return;
  const tooltip = bar.closest(".profit-chart-card")?.querySelector(".profit-chart-tooltip");
  if (!tooltip) return;
  tooltip.textContent = bar.getAttribute("aria-label");
  tooltip.hidden = false;
}

function hideProfitChartTooltip(event) {
  const bar = event.target.closest?.("[data-profit-holding-key]");
  if (!bar || bar.contains(event.relatedTarget)) return;
  const tooltip = bar.closest(".profit-chart-card")?.querySelector(".profit-chart-tooltip");
  if (tooltip) tooltip.hidden = true;
}

document.addEventListener("pointerover", showProfitChartTooltip);
document.addEventListener("focusin", showProfitChartTooltip);
document.addEventListener("pointerout", hideProfitChartTooltip);
document.addEventListener("focusout", hideProfitChartTooltip);
document.addEventListener("keydown", function dismissProfitChartTooltip(event) {
  if (event.key === "Escape") document.querySelectorAll(".profit-chart-tooltip").forEach((tooltip) => { tooltip.hidden = true; });
});

function renderRadialRings(groups, total) {
  return `
    <div class="chart-card rings-card">
      <div class="chart-title">Currency allocation</div>
      <svg viewBox="0 0 210 170" role="img" aria-label="Currency allocation rings">
        ${groups.slice(0, 5).map((group, index) => {
          const r = 66 - index * 10;
          const circumference = 2 * Math.PI * r;
          const dash = total ? (group.value / total) * circumference : 0;
          return `
            <circle cx="105" cy="85" r="${r}" fill="none" stroke="#202a3f" stroke-width="8"></circle>
            <circle cx="105" cy="85" r="${r}" fill="none" stroke="${colorAt(index)}" stroke-width="8" stroke-dasharray="${dash.toFixed(1)} ${(circumference - dash).toFixed(1)}" transform="rotate(-90 105 85)"></circle>
            <text x="28" y="${28 + index * 17}">${esc(group.label)}</text>
            <text x="150" y="${28 + index * 17}">${Math.round((group.value / total) * 100)}%</text>
          `;
        }).join("")}
      </svg>
    </div>`;
}

function renderBubbles(items) {
  const symbols = new Set(items.map((item) => item.holding.symbol)).size;
  const positive = items.filter((item) => Number(item.holding.unrealized_profit) > 0).length;
  const gaps = missingStats(items);
  return `
    <div class="chart-card bubbles-card">
      ${[
        ["Positions", items.length, "#21a7ff", "holdings"],
        ["Securities", symbols, "#21a7ff", "unique symbols"],
        ["Winners", positive, "#ffae18", "positive P/L"],
        ["Data gaps", gaps.total, "#9b4dff", `${gaps.positions}/${items.length} positions`],
      ].map(([label, value, color, detail]) => label === "Data gaps" ? renderDataGapsStat(items, "snapshot", true) : `
        <div class="bubble-stat" style="--bubble-color:${color}" title="${esc(t(detail))}">
          <span>${esc(t(label))}</span>
          <i aria-hidden="true"><strong>${esc(value)}</strong></i>
          <small>${esc(t(detail))}</small>
        </div>
      `).join("")}
    </div>`;
}

function txMarketKey(symbol, stockMarket = "") {
  return `${String(symbol || "").toUpperCase().trim()}|${String(stockMarket || "").toUpperCase().trim()}`;
}

function txInstrumentType(tx) {
  return String(tx.instrument_type || tx.asset_class || "").toUpperCase().trim();
}

function equityCompKind(tx) {
  const type = txInstrumentType(tx);
  const asset = String(tx.asset_class || "").toUpperCase().trim();
  if (type === "RSU" || asset === "RSU") return "rsu";
  if (["EMPLOYEE_STOCK_OPTION", "STOCK_OPTION"].includes(type) || ["EMPLOYEE_STOCK_OPTION", "STOCK_OPTION"].includes(asset)) return "option";
  return "";
}

function transactionSignedQuantity(tx) {
  const quantity = Number(tx.quantity || 0);
  const action = String(tx.action || "").toUpperCase();
  return ["SELL", "REMOVE", "SHORT"].includes(action) ? -quantity : quantity;
}

function compensationPriceMap(items) {
  const prices = new Map();
  [...(state.localPrices || [])]
    .sort((a, b) => String(a.price_date || "").localeCompare(String(b.price_date || "")))
    .forEach((priceRow) => {
      const price = Number(priceRow.price || 0);
      if (!priceRow.symbol || !Number.isFinite(price) || price <= 0) return;
      const entry = { price, currency: priceRow.currency || state.baseCurrency, source: "saved price" };
      prices.set(txMarketKey(priceRow.symbol, priceRow.stock_market), entry);
      prices.set(txMarketKey(priceRow.symbol), entry);
    });
  Object.values(state.equityCompQuotes || {}).forEach((quoteRow) => {
    const price = Number(quoteRow.value || 0);
    if (!quoteRow.symbol || !Number.isFinite(price) || price <= 0) return;
    const entry = { price, currency: quoteRow.currency || state.baseCurrency, source: "market quote" };
    prices.set(txMarketKey(quoteRow.symbol), entry);
  });
  [...(state.allPortfolioItems || []), ...(items || [])].forEach((item) => {
    const h = item.holding || {};
    const quantity = Math.abs(Number(h.quantity || 0));
    if (!h.symbol || !quantity) return;
    const price = Math.abs(Number(h.market_value || 0)) / quantity;
    if (!Number.isFinite(price) || price <= 0) return;
    const entry = { price, currency: h.currency || state.baseCurrency, source: "current holding price" };
    [h.symbol, h.secondary_symbol].filter(Boolean).forEach((symbol) => {
      prices.set(txMarketKey(symbol, h.stock_market), entry);
      if (!prices.has(txMarketKey(symbol))) prices.set(txMarketKey(symbol), entry);
    });
  });
  return prices;
}

function publicStockMarket(stockMarket) {
  const market = String(stockMarket || "").toUpperCase().trim();
  return Boolean(market && !["PRIVATE", "MANUAL", "LOCAL", "UNKNOWN", "N/A", "NONE"].includes(market));
}

function equityCompQuoteSymbols() {
  return [...new Set((state.localTransactions || [])
    .filter((tx) => {
      if (!equityCompKind(tx)) return false;
      const market = txInstrumentType(tx) === "EMPLOYEE_STOCK_OPTION" ? tx.public_market : tx.stock_market;
      return publicStockMarket(market);
    })
    .map((tx) => {
      if (txInstrumentType(tx) === "EMPLOYEE_STOCK_OPTION") return tx.public_symbol;
      return equityCompKind(tx) === "option" ? (tx.underlying_symbol || tx.symbol) : (tx.secondary_symbol || tx.symbol);
    })
    .map(cleanSecuritySymbol)
    .filter(Boolean))];
}

async function loadEquityCompQuotes() {
  const symbols = equityCompQuoteSymbols();
  if (!symbols.length) {
    state.equityCompQuotes = {};
    if (state.items?.length) renderAnalytics(state.items);
    return;
  }
  const data = await api("/api/banner/resolve", {
    method: "POST",
    body: JSON.stringify({ items: symbols.map((symbol) => ({ symbol, type: "quote", label: symbol })) }),
  });
  state.equityCompQuotes = Object.fromEntries((data.items || [])
    .filter((item) => item.symbol && Number(item.value || 0) > 0)
    .map((item) => [cleanSecuritySymbol(item.symbol), item]));
  if (state.items?.length) renderAnalytics(state.items);
}

function equityCompLots(kind, items) {
  const prices = compensationPriceMap(items);
  const lots = [];
  [...(state.localTransactions || [])]
    .filter((tx) => equityCompKind(tx) === kind)
    .sort((a, b) => String(a.trade_date || "").localeCompare(String(b.trade_date || "")) || String(a.created_at || "").localeCompare(String(b.created_at || "")))
    .forEach((tx) => {
      const quantity = transactionSignedQuantity(tx);
      const key = txMarketKey(tx.symbol, tx.stock_market);
      if (quantity > 0) {
        const employeeOption = txInstrumentType(tx) === "EMPLOYEE_STOCK_OPTION";
        const priceSymbol = employeeOption
          ? (tx.public_symbol || "")
          : kind === "option" ? (tx.underlying_symbol || tx.symbol) : (tx.secondary_symbol || tx.symbol);
        const priceMarket = employeeOption ? tx.public_market : tx.stock_market;
        const marketPrice = prices.get(txMarketKey(priceSymbol, priceMarket))
          || prices.get(txMarketKey(priceSymbol))
          || prices.get(key)
          || (employeeOption && String(tx.listing_status || "PRIVATE") !== "PUBLIC" && Number(tx.manual_share_value || 0) > 0
            ? { price: Number(tx.manual_share_value), currency: tx.currency || state.baseCurrency, source: "private company valuation" }
            : null);
        const txPrice = Number(tx.price || tx.price_input || 0);
        const scheduleTranches = Array.isArray(tx.vesting_schedule?.tranches) ? tx.vesting_schedule.tranches : [];
        const tranches = scheduleTranches.length
          ? scheduleTranches.map((tranche) => ({ quantity: Number(tranche.quantity || 0), vestDate: parseDateInput(tranche.vest_date), sequence: tranche.sequence }))
          : [{ quantity, vestDate: parseDateInput(tx.vest_date), sequence: 1 }];
        tranches.filter((tranche) => tranche.quantity > 0).forEach((tranche) => lots.push({
            key,
            transactionId: tx.id || "",
            trancheSequence: tranche.sequence,
            symbol: employeeOption ? (tx.company_name || tx.security_name || "Employee option") : (tx.symbol || "Unknown"),
            internalSymbol: tx.symbol || "",
            secondarySymbol: tx.secondary_symbol || "",
            underlyingSymbol: employeeOption ? (tx.public_symbol || "") : (tx.underlying_symbol || tx.symbol || ""),
            stockMarket: employeeOption ? (tx.public_market || "PRIVATE") : (tx.stock_market || ""),
            assetClass: tx.asset_class || (kind === "rsu" ? "EQUITY" : "OPTION"),
            location: tx.location || tx.country || "",
            listingStatus: employeeOption ? (tx.listing_status || "PRIVATE") : "PUBLIC",
            quantity: tranche.quantity,
            vestDate: tranche.vestDate,
            strikePrice: Number(tx.strike_price || 0),
            optionType: employeeOption ? "" : (tx.option_type || ""),
            publicMarket: publicStockMarket(priceMarket),
            currentPrice: Number(marketPrice?.price || 0),
            hasMarketPrice: Number(marketPrice?.price || 0) > 0,
            priceSource: marketPrice?.source || "",
            currency: marketPrice?.currency || tx.currency || state.baseCurrency,
            unitPrice: kind === "rsu" ? Number(marketPrice?.price || txPrice || 0) : Number(marketPrice?.price || 0),
          }));
        return;
      }
      let remaining = Math.abs(quantity);
      lots
        .filter((lot) => lot.key === key && lot.quantity > 0)
        .sort((a, b) => String(a.vestDate || "9999-12-31").localeCompare(String(b.vestDate || "9999-12-31")))
        .forEach((lot) => {
          if (remaining <= 0) return;
          const used = Math.min(lot.quantity, remaining);
          lot.quantity -= used;
          remaining -= used;
        });
    });
  return lots.filter((lot) => lot.quantity > 0.000001);
}

function lotVestingStatus(lot) {
  const vestDate = parseDateInput(lot.vestDate);
  return vestDate && vestDate <= todayString() ? "vested" : "unvested";
}

function lotBaseValue(lot) {
  return normalizedAmount(Number(lot.quantity || 0) * Number(lot.unitPrice || 0), lot.currency || state.baseCurrency);
}

function optionLotValue(lot) {
  if (!lot.hasMarketPrice) return 0;
  return normalizedAmount(Math.max(Number(lot.currentPrice || 0) - Number(lot.strikePrice || 0), 0) * Number(lot.quantity || 0), lot.currency || state.baseCurrency);
}

function equityCompLotValue(kind, lot) {
  return kind === "option" ? optionLotValue(lot) : lotBaseValue(lot);
}

function equityCompLotLocalValue(kind, lot) {
  if (kind === "option") {
    if (!lot.hasMarketPrice) return 0;
    return Math.max(Number(lot.currentPrice || 0) - Number(lot.strikePrice || 0), 0) * Number(lot.quantity || 0);
  }
  return Number(lot.quantity || 0) * Number(lot.unitPrice || 0);
}

function localCurrencyValueText(kind, lots) {
  const byCurrency = lots.reduce((acc, lot) => {
    const currency = lot.currency || state.baseCurrency;
    acc[currency] = (acc[currency] || 0) + equityCompLotLocalValue(kind, lot);
    return acc;
  }, {});
  return Object.entries(byCurrency)
    .filter(([, value]) => Math.abs(Number(value || 0)) > 0.005)
    .map(([currency, value]) => money(value, currency, 0))
    .join(" / ");
}

function equityCompValueHtml(kind, lots) {
  const quantity = sum(lots.map((lot) => lot.quantity));
  if (!quantity) return '<span class="muted-inline">∅</span>';
  if (kind === "rsu" && lots.every((lot) => Number(lot.unitPrice || 0) <= 0)) return '<span class="muted-inline">Missing market price</span>';
  if (kind === "option" && lots.every((lot) => !lot.publicMarket && !lot.hasMarketPrice)) return '<span class="muted-inline">Private company · add share valuation</span>';
  if (kind === "option" && lots.every((lot) => !lot.hasMarketPrice)) return '<span class="muted-inline">Missing stock price</span>';
  const baseValue = sum(lots.map((lot) => equityCompLotValue(kind, lot)));
  const localText = localCurrencyValueText(kind, lots);
  const baseText = money(baseValue, state.baseCurrency, 0);
  return `
    <span class="dual-currency-value">
      <b>${esc(baseText)}</b>
      ${localText && localText !== baseText ? `<small>${esc(localText)}</small>` : ""}
    </span>
  `;
}

function weightedAverageStrike(lots) {
  const quantity = sum(lots.map((lot) => lot.quantity));
  if (!quantity) return 0;
  return sum(lots.map((lot) => Number(lot.strikePrice || 0) * Number(lot.quantity || 0))) / quantity;
}

function vestingDetailsTitle(lots, unitLabel) {
  if (!lots.length) return "";
  return lots.map((lot) => {
    const date = lot.vestDate ? formatDate(lot.vestDate) : "Missing vest date";
    return `${fmt(lot.quantity, 2)} ${unitLabel} - Vest Date: ${date}`;
  }).join("\n");
}

function equityCompRows(rsuLots, optionLots) {
  return [
    ...rsuLots.map((lot) => ({ ...lot, kind: "rsu" })),
    ...optionLots.map((lot) => ({ ...lot, kind: "option" })),
  ].reduce((acc, lot) => {
    const key = [
      lot.kind,
      lot.symbol,
      lot.stockMarket,
      lot.kind === "option" ? lot.underlyingSymbol : "",
      lot.kind === "option" ? lot.strikePrice : "",
      lot.kind === "option" ? lot.optionType : "",
    ].join("|");
    acc[key] = acc[key] || { ...lot, vested: [], unvested: [] };
    acc[key][lotVestingStatus(lot)].push(lot);
    return acc;
  }, {});
}

function equityCompPriceText(group) {
  if (group.kind === "rsu") {
    const price = Number(group.unitPrice || group.currentPrice || 0);
    return price > 0 ? money(price, group.currency || state.baseCurrency, 2) : "Missing market price";
  }
  if (!group.publicMarket && !group.hasMarketPrice) return "Private company · valuation missing";
  const current = Number(group.currentPrice || 0);
  const currentText = current > 0 ? money(current, group.currency || state.baseCurrency, 2) : "Missing stock price";
  const source = !group.publicMarket && group.priceSource ? ` (${group.priceSource})` : "";
  return `${currentText}${source} / ${money(group.strikePrice || 0, group.currency || state.baseCurrency, 2)}`;
}

function equityCompPriceHtml(group) {
  const text = equityCompPriceText(group);
  const missingPrice = group.kind === "rsu"
    ? Number(group.unitPrice || group.currentPrice || 0) <= 0
    : group.publicMarket && !group.hasMarketPrice;
  if (!missingPrice) return esc(text);
  const priceSymbol = group.kind === "option"
    ? (group.underlyingSymbol || group.internalSymbol || group.symbol)
    : (group.internalSymbol || group.symbol);
  return `
    <div class="equity-price-cell">
      <span class="muted-inline">${esc(text)}</span>
      <button class="secondary compact-button equity-price-action" type="button"
        data-price-history-symbol="${esc(priceSymbol)}"
        data-price-history-market="${esc(group.stockMarket || "MANUAL")}"
        data-price-history-asset="${esc(group.kind === "rsu" ? "EQUITY" : (group.assetClass || "OPTION"))}"
        data-price-history-currency="${esc(group.currency || state.baseCurrency)}"
        data-price-history-location="${esc(group.location || "")}">Add market price</button>
    </div>
  `;
}

function renderEquityCompTable(rsuLots, optionLots) {
  const groups = Object.values(equityCompRows(rsuLots, optionLots)).sort((a, b) => (
    a.kind.localeCompare(b.kind) || a.symbol.localeCompare(b.symbol) || Number(a.strikePrice || 0) - Number(b.strikePrice || 0)
  ));
  if (!groups.length) return '<div class="empty compact-empty">No RSU or stock option grants</div>';
  return `
    <div class="equity-comp-table-wrap">
      <table class="equity-comp-table">
        <thead>
          <tr>
            <th>Instrument</th>
            <th>Investment type</th>
            <th>Market / strike price</th>
            <th>Vested</th>
            <th>Unvested</th>
          </tr>
        </thead>
        <tbody>
          ${groups.map((group) => {
            const vestedQty = sum(group.vested.map((lot) => lot.quantity));
            const unvestedQty = sum(group.unvested.map((lot) => lot.quantity));
            const unitLabel = group.kind === "rsu" ? "RSU" : "options";
            const vestedTitle = vestingDetailsTitle(group.vested, unitLabel);
            const unvestedTitle = vestingDetailsTitle(group.unvested, unitLabel);
            const instrumentDetail = group.kind === "option"
              ? `${group.publicMarket ? (group.stockMarket || "Public") : "Private company"}${group.underlyingSymbol ? ` · Linked ${group.underlyingSymbol}` : ""}${group.optionType ? ` · ${group.optionType}` : ""}`
              : (group.stockMarket || "No market");
            return `
              <tr>
                <td><b>${esc(group.symbol)}${group.secondarySymbol ? ` · ${esc(group.secondarySymbol)}` : ""}</b><small>${esc(instrumentDetail)}</small></td>
                <td><span class="equity-kind ${group.kind}">${group.kind === "rsu" ? "RSU" : "Option"}</span></td>
                <td>${equityCompPriceHtml(group)}</td>
                <td class="equity-position-cell ${vestedQty ? "vesting-tooltip-cell" : ""}" title="${esc(vestedTitle)}">
                  <div class="equity-position-content">
                    <span class="equity-position-quantity">${fmt(vestedQty, 2)}</span>
                    ${equityCompValueHtml(group.kind, group.vested)}
                  </div>
                </td>
                <td class="equity-position-cell ${unvestedQty ? "vesting-tooltip-cell" : ""}" title="${esc(unvestedTitle)}">
                  <div class="equity-position-content">
                    <span class="equity-position-quantity">${fmt(unvestedQty, 2)}</span>
                    ${equityCompValueHtml(group.kind, group.unvested)}
                  </div>
                </td>
              </tr>
            `;
          }).join("")}
        </tbody>
      </table>
    </div>
  `;
}

function renderEquityCompDashboard(items) {
  const rsuLots = equityCompLots("rsu", items);
  const optionLots = equityCompLots("option", items);
  const rsuQuantity = sum(rsuLots.map((lot) => lot.quantity));
  const optionQuantity = sum(optionLots.map((lot) => lot.quantity));
  const hasData = rsuLots.length || optionLots.length;
  return `
    <div class="chart-card equity-comp-card">
      <div class="chart-header">
        <div>
          <div class="chart-title">RSU and stock options</div>
          <span class="chart-subtitle">RSU value uses the app market price. Options use public quotes or the latest private share valuation, minus strike.</span>
        </div>
        <div class="chart-legend">
          ${rsuLots.length ? `<span><i style="background:#2ee59d"></i>${fmt(rsuQuantity, 2)} RSU shares</span>` : ""}
          ${optionLots.length ? `<span><i style="background:#21a7ff"></i>${fmt(optionQuantity, 2)} stock options</span>` : ""}
        </div>
      </div>
      ${hasData ? renderEquityCompTable(rsuLots, optionLots) : '<div class="empty compact-empty">No RSU or stock option grants</div>'}
    </div>
  `;
}

function dashboardScrollPositions(board) {
  return new Map([...board.querySelectorAll("[data-preserve-scroll]")]
    .map((element) => [element.dataset.preserveScroll, {
      left: element.scrollLeft,
      top: element.scrollTop,
    }]));
}

function restoreDashboardScrollPositions(board, positions) {
  positions.forEach(({ left, top }, key) => {
    const element = board.querySelector(`[data-preserve-scroll="${key}"]`);
    if (element) {
      element.scrollLeft = left;
      element.scrollTop = top;
    }
  });
}

let dashboardLayoutObserver = null;
let dashboardLayoutFrame = 0;

function layoutDashboardCards(board) {
  const width = board.clientWidth;
  const layout = width >= 1120 ? "wide" : width >= 780 ? "medium" : width >= 540 ? "narrow" : "single";
  board.dataset.layout = layout;
  const cards = [...board.children].filter((card) => card.classList.contains("dashboard-widget"));
  if (layout === "single" || !width) {
    board.classList.remove("dashboard-packed");
    cards.forEach((card) => { card.style.gridRowEnd = ""; });
    return;
  }
  const styles = getComputedStyle(board);
  const gap = parseFloat(styles.rowGap) || 12;
  const row = parseFloat(styles.gridAutoRows) || 1;
  // Read every intrinsic height before writing spans. Cards keep their natural
  // height, so a tall neighbour cannot create an empty band below shorter ones.
  const spans = cards.map((card) => Math.max(1, Math.ceil((card.getBoundingClientRect().height + gap) / (row + gap))));
  // Do not expose one-pixel grid tracks before new cards have measured spans:
  // a forced layout in that state clamps the page's scroll position.
  board.classList.add("dashboard-packed");
  cards.forEach((card, index) => {
    const span = `span ${spans[index]}`;
    if (card.style.gridRowEnd !== span) card.style.gridRowEnd = span;
  });
}

function observeDashboardLayout(board) {
  dashboardLayoutObserver?.disconnect();
  cancelAnimationFrame(dashboardLayoutFrame);
  dashboardLayoutFrame = 0;
  delete board.dataset.layout;
  board.classList.remove("dashboard-packed");
  const cards = [...board.children].filter((card) => card.classList.contains("dashboard-widget"));
  if (state.dashboard?.edit || !cards.length) return;
  layoutDashboardCards(board);
  if (typeof ResizeObserver === "undefined") return;
  let width = board.clientWidth;
  dashboardLayoutObserver = new ResizeObserver((entries) => {
    // Grid height changes are an output, not another reason to lay out again.
    if (!entries.some((entry) => entry.target !== board) && board.clientWidth === width) return;
    width = board.clientWidth;
    if (!dashboardLayoutFrame) dashboardLayoutFrame = requestAnimationFrame(() => {
      dashboardLayoutFrame = 0;
      layoutDashboardCards(board);
    });
  });
  dashboardLayoutObserver.observe(board);
  cards.forEach((card) => dashboardLayoutObserver.observe(card));
}

function renderAnalytics(items) {
  const board = $("analyticsBoard");
  if (!board) return;
  const previousMinHeight = board.style.minHeight;
  // Heatmap rendering and packing measure the new DOM synchronously. Keep the
  // old footprint until all spans are ready so those reads cannot shorten the
  // document and push a scrolled reader back toward the top.
  const previousHeight = board.getBoundingClientRect().height;
  if (previousHeight > 0) board.style.minHeight = `${previousHeight}px`;
  try {
    const restoreInteraction = preserveRenderedInteraction(board);
    // Background enrichment replaces dashboard markup. Keep a reader's place in
    // bounded lists so that the refresh is not perceived as a jump to the top.
    const scrollPositions = dashboardScrollPositions(board);
    if (!state.dashboard) loadDashboardSettings();
    renderDashboardControls();
    const heatmapOnly = !items.length && !(state.localFunds || []).length && state.dashboard.area !== "employee";
    const heatmapAccountIds = new Set((state.localAccounts || []).filter((account) => account.type === "Investment").map((account) => account.id));
    const hasHeatmapHoldings = (state.allPortfolioItems || []).some((item) =>
      heatmapAccountIds.has(item.holding?.account_id) && ["EQUITY", "STOCK", "RSU", "ETF", "MUTUALFUND"].includes(String(item.holding?.asset_class || "").toUpperCase()));
    const cashAccountsOnly = heatmapOnly && state.portfolioReady && portfolioAccounts().length > 0;
    if (heatmapOnly && !hasHeatmapHoldings && !cashAccountsOnly) {
      board.innerHTML = '<div class="empty">No portfolio data</div>';
      observeDashboardLayout(board);
      restoreInteraction();
      return;
    }
    const assetGroups = assetMixGroups(items);
    const assetTotal = sum(assetGroups.map((group) => group.value)) || 1;
    const currencyGroups = currencyAllocationGroups(items);
    const currencyTotal = sum(currencyGroups.map((group) => group.value)) || 1;
    const renderers = {
      portfolio_value: () => renderPortfolioValueDashboard(items),
      stock_heatmap: () => renderDashboardHeatmap(),
      long_term_savings: () => renderFundsOverviewDashboard(),
      account_trend: () => renderAccountValueTrend(),
      long_term: () => renderLongTermDashboard(),
      market_cost: () => renderMarketCostBars(items),
      asset_mix: () => renderDonut(assetGroups, "Asset mix", `${Math.round((assetGroups[0]?.value || 0) / assetTotal * 100)}%`, assetTotal, null, "asset-mix-card"),
      cash_currency: () => renderCashByCurrencyBars(),
      industry_split: () => renderIndustrySplit(items),
      top_holdings: () => renderMiniBars(items),
      bond_currency: () => renderBondsByCurrency(items),
      coverage: () => renderCompleteness(items),
      currency: () => renderCurrencyAllocation(currencyGroups, currencyTotal),
      equity_comp: () => renderEquityCompDashboard(items),
      profit: () => renderProfitBars(items),
      snapshot: () => renderBubbles(items),
    };
    if (state.dashboard.edit) {
      board.innerHTML = renderDashboardEditor(renderers);
      observeDashboardLayout(board);
      if (typeof renderHeatmap === "function") renderHeatmap();
      restoreDashboardScrollPositions(board, scrollPositions);
      restoreInteraction();
      return;
    }
    const visible = visibleDashboardWidgets().filter((widget) => !heatmapOnly
      || (widget.id === "stock_heatmap" && hasHeatmapHoldings) || (widget.id === "portfolio_value" && cashAccountsOnly));
    board.innerHTML = visible.length
      ? visible.map((widget) => withDashboardToolbar(widget, renderers[widget.id]())).join("")
      : '<div class="empty">No dashboard cards in this area</div>';
    if (typeof renderHeatmap === "function") renderHeatmap();
    observeDashboardLayout(board);
    restoreDashboardScrollPositions(board, scrollPositions);
    restoreInteraction();
    // Restoring open details changes intrinsic card heights. Repack before the
    // old footprint is released so the page cannot clamp a reader's scroll.
    if (visible.length) layoutDashboardCards(board);
    if (typeof syncPortfolioCard === "function") syncPortfolioCard();
  } finally {
    board.style.minHeight = previousMinHeight;
  }
}

function preservePortfolioViewport() {
  const root = document.querySelector(".workspace");
  if (!root) return () => {};
  const restoreInteraction = preserveRenderedInteraction(root);
  const originalMinHeight = root.style.minHeight;
  const height = root.getBoundingClientRect().height;
  const x = window.scrollX, y = window.scrollY;
  const active = document.activeElement;
  const selection = typeof active?.selectionStart === "number"
    ? [active.selectionStart, active.selectionEnd, active.selectionDirection] : null;
  const scrollPositions = dashboardScrollPositions(root);
  const scrollers = [...root.querySelectorAll("*")].filter((node) => node.scrollTop || node.scrollLeft)
    .map((node) => ({ node, top: node.scrollTop, left: node.scrollLeft }));
  if (height > 0) root.style.minHeight = `${height}px`;
  return () => {
    restoreInteraction();
    restoreDashboardScrollPositions(root, scrollPositions);
    scrollers.forEach(({ node, top, left }) => {
      if (node.isConnected) { node.scrollTop = top; node.scrollLeft = left; }
    });
    if (selection && document.activeElement === active) active.setSelectionRange(...selection);
    root.style.minHeight = originalMinHeight;
    window.scrollTo({ left: x, top: y, behavior: "instant" });
  };
}

function renderPortfolio(items) {
  const restore = preservePortfolioViewport();
  try {
    const rows = portfolioItems(items);
    renderSummary(rows);
    renderAnalytics(rows);
    renderRows(rows);
    renderAIEnrichment();
  } finally {
    restore();
  }
}

function rerenderPortfolioIfLoaded() {
  if (state.items.length) renderPortfolio(state.items);
}

function reportBackgroundError(error) {
  $("status").textContent = `Error: ${error.message}`;
}

function valueOf(id) {
  return $(id)?.value?.trim() || "";
}

function setStatusMessage(id, message, { prominentSuccess = false } = {}) {
  const status = $(id);
  if (!status) return;
  status.textContent = message;
  status.classList.toggle("status-prominent-success", prominentSuccess);
}

function accountLabel(account) {
  const parts = [account.management_company, account.username, account.account_id]
    .map(cleanSourceLabel)
    .filter(Boolean)
    .filter((value, index, values) => values.indexOf(value) === index);
  return parts.join(" · ") || optionLabel("Unnamed account");
}

function accountOptionHtml(account) {
  return `<option value="${esc(account.id)}">${esc(accountLabel(account))}</option>`;
}

function brokerLabel(broker) {
  const name = state.language === "he" ? bidiIsolate(broker.name, "ltr") : broker.name;
  return `${name} · ${countryDisplayLabel(broker.country)} · ${currencyDisplayLabel(broker.currency)}`;
}

function brokerByName(name) {
  return state.brokers.find((broker) => broker.name === name);
}

function ensureBrokerOption(name) {
  const value = String(name || "").trim();
  if (!value) return;
  ["localAccountBroker", "editAccountBroker"].forEach((id) => {
    const select = $(id);
    if (!select || [...select.options].some((option) => option.value === value)) return;
    select.insertAdjacentHTML("beforeend", `<option value="${esc(value)}">${esc(value)} · Unlisted</option>`);
  });
}

function refreshBrokerSelects() {
  ["localAccountBroker", "editAccountBroker"].forEach((id) => {
    const select = $(id);
    if (!select) return;
    const current = select.value;
    select.innerHTML = '<option value="">Choose broker</option>' + state.brokers
      .map((broker) => `<option value="${esc(broker.name)}">${esc(brokerLabel(broker))}</option>`)
      .join("");
    if ([...select.options].some((option) => option.value === current)) select.value = current;
  });
}

function applyBrokerToAccount(brokerId, locationId, currencyId) {
  const broker = brokerByName(valueOf(brokerId));
  if (!broker) return;
  $(locationId).value = normalizeAccountCountry(broker.country);
  $(currencyId).value = broker.currency;
}

async function loadBrokers() {
  const userId = state.auth?.user?.id || "";
  let data;
  try { data = await api("/api/local/brokers"); }
  catch (error) { if (userId !== (state.auth?.user?.id || "")) return false; throw error; }
  if (userId !== (state.auth?.user?.id || "")) return false;
  state.brokers = data.items || [];
  refreshBrokerSelects();
  renderBrokersList();
  return true;
}

function renderBrokersList() {
  const list = $("brokersList");
  if (list) {
    list.innerHTML = state.brokers.length ? state.brokers.map((broker) => `
      <div class="stack-item management-item broker-management-item">
        <div class="broker-management-main">
          <button class="broker-name-button" type="button" data-edit-broker="${esc(broker.id)}" aria-label="${esc(t("Edit broker"))}: ${esc(broker.name)}"${canWrite() ? "" : " disabled"}><bdi>${esc(broker.name)}</bdi></button>
          <span>${esc(countryDisplayLabel(broker.country))} · ${esc(currencyDisplayLabel(broker.currency))} · ${esc(t("Accounts"))}: ${fmt(Number(broker.attached_accounts || 0), 0)}</span>
          <div class="sub">${esc(broker.comments || t("No comments"))}</div>
        </div>
        <div class="broker-row-actions"><button class="secondary compact-button" type="button" data-edit-broker="${esc(broker.id)}"${canWrite() ? "" : " disabled"}>${esc(t("Edit"))}</button>
        <button class="secondary compact-button" type="button" data-delete-broker="${esc(broker.id)}"${broker.attached_accounts || !canWrite() ? " disabled" : ""} title="${esc(t(broker.attached_accounts ? "Cannot delete while attached to an account" : "Remove broker"))}">${esc(t("Remove"))}</button></div>
      </div>
    `).join("") : `<div class="empty">${esc(t("No brokers yet"))}</div>`;
  }
}

function setBrokerStatus(message = "") {
  state.brokerListMessage = message;
  if ($("brokerStatus")) $("brokerStatus").textContent = t(message);
}

async function saveBroker() {
  if (!canWrite() || state.brokerSaving) return;
  if (!valueOf("brokerName")) {
    state.brokerEditorMessage = "Enter a broker name.";
    renderBrokerEditor();
    $("brokerName").focus();
    return;
  }
  const version = state.brokerEditorVersion;
  const editing = Boolean(state.editingBrokerId);
  state.brokerSaving = true;
  state.brokerEditorMessage = "";
  renderBrokerEditor();
  try {
    const result = await api("/api/local/brokers", {
      method: "POST",
      body: JSON.stringify({ id: state.editingBrokerId || undefined, name: valueOf("brokerName"),
        country: valueOf("brokerCountry"), currency: valueOf("brokerCurrency"), comments: valueOf("brokerComments") }),
    });
    if (version !== state.brokerEditorVersion) return;
    if (result?.id) {
      const previous = state.brokers.find((broker) => broker.id === result.id);
      state.brokers = [...state.brokers.filter((broker) => broker.id !== result.id), { ...previous, ...result }];
      refreshBrokerSelects();
      renderBrokersList();
    }
    state.brokerSaving = false;
    closeModal($("brokerEditorModal"));
    setBrokerStatus(editing ? "Broker updated" : "Broker saved");
    try { await loadBrokers(); }
    catch { setBrokerStatus("Broker saved, but the list could not reload. Close and reopen Brokers to refresh it."); }
  } catch {
    if (version !== state.brokerEditorVersion) return;
    state.brokerEditorMessage = "Could not save broker. Your entries are retained. Try again.";
  } finally {
    if (version === state.brokerEditorVersion) {
      state.brokerSaving = false;
      renderBrokerEditor();
    }
  }
}

function clearBrokerForm() {
  state.brokerEditorVersion = (state.brokerEditorVersion || 0) + 1;
  state.brokerSaving = false;
  state.brokerEditorMessage = "";
  state.editingBrokerId = "";
  ["brokerName", "brokerComments"].forEach((id) => { if ($(id)) $(id).value = ""; });
  if ($("brokerCountry")) $("brokerCountry").value = "USA";
  if ($("brokerCurrency")) $("brokerCurrency").value = "USD";
  renderBrokerEditor();
}

function renderBrokerEditor() {
  if (!$("brokerEditorTitle")) return;
  if ($("brokerStatus")) $("brokerStatus").textContent = t(state.brokerListMessage || "");
  $("brokerEditorTitle").textContent = t(state.editingBrokerId ? "Edit broker" : "New broker");
  $("brokerEditorStatus").textContent = t(state.brokerSaving ? "Saving broker…" : state.brokerEditorMessage || "");
  $("saveBroker").textContent = t(state.brokerSaving ? "Saving broker…" : "Save broker");
  $("saveBroker").disabled = state.brokerSaving || !canWrite();
  ["brokerName", "brokerCountry", "brokerCurrency", "brokerComments"].forEach((id) => { $(id).disabled = state.brokerSaving || !canWrite(); });
  $("brokerEditorModal").querySelectorAll("[data-close]").forEach((button) => { if (button instanceof HTMLButtonElement) button.disabled = Boolean(state.brokerSaving); });
}

function newBroker(returnFocus = $("newBroker")) {
  if (!canWrite() || state.brokerSaving) return;
  clearBrokerForm();
  openModal("brokerEditorModal", returnFocus);
}

function editBroker(brokerId, returnFocus = document.activeElement) {
  if (!canWrite() || state.brokerSaving) return;
  const broker = state.brokers.find((item) => item.id === brokerId);
  if (!broker) { setBrokerStatus("This broker is no longer available. Reopen Brokers to refresh the list."); return; }
  clearBrokerForm();
  state.editingBrokerId = broker.id;
  $("brokerName").value = broker.name || "";
  $("brokerCountry").value = normalizeAccountCountry(broker.country);
  $("brokerCurrency").value = broker.currency || preferredCurrencyForLocation(broker.country) || "USD";
  $("brokerComments").value = broker.comments || "";
  renderBrokerEditor();
  openModal("brokerEditorModal", returnFocus);
}

function personFullName(person) {
  return [person.first_name, person.last_name].map((part) => String(part || "").trim()).filter(Boolean).join(" ") || person.name || "Family member";
}

function memberLabel(member) {
  return personFullName(member);
}

function memberMetaHtml(member) {
  const rows = [
    ["Gender", member.gender || "Not set"],
    ["Birth Date", formatDate(member.birth_date)],
    ["Retire Age", member.retire_age != null ? fmt(member.retire_age, 1) : "Not set"],
    ["Age", member.age != null ? fmt(member.age, 1) : ""],
  ].filter(([, value]) => value !== "");
  return rows.map(([label, value]) => `<span><strong>${esc(t(label))}</strong><bdi>${esc(t(value))}</bdi></span>`).join("");
}

function familyMemberById(id) {
  return state.familyMembers.find((member) => member.id === id);
}

function personFromFamilyMember(member) {
  return {
    member_id: member.id,
    name: memberLabel(member),
    first_name: member.first_name || "",
    last_name: member.last_name || "",
    gender: member.gender || "",
    birth_date: member.birth_date,
    retire_age: member.retire_age,
    age: member.age,
  };
}

function refreshFamilyMemberSelects() {
  const options = `<option value="">${esc(t("Choose family member"))}</option>` + state.familyMembers
    .map((member) => `<option value="${esc(member.id)}" data-i18n-skip>${esc(memberLabel(member))}</option>`)
    .join("");
  ["localAccountFamilyMember", "editAccountFamilyMember", "familyAttachMember"].forEach((id) => {
    const select = $(id);
    if (!select) return;
    const current = select.value;
    select.innerHTML = options;
    if ([...select.options].some((option) => option.value === current)) select.value = current;
  });
}

function selectedReportPersonName() {
  const member = familyMemberById(valueOf("reportPerson"));
  return member ? memberLabel(member) : "";
}

function reportAccountMatchesPrimaryFilters(account) {
  const personId = valueOf("reportPerson");
  const personName = selectedReportPersonName().toLocaleLowerCase();
  if (account.type !== "Investment") return false;
  if (!personId) return true;
  return (account.persons || []).some((person) => (
    String(person.member_id || "") === personId
    || (!person.member_id && String(person.name || "").toLocaleLowerCase() === personName)
  ));
}

function refreshReportPersonSelect() {
  const select = $("reportPerson");
  if (!select) return;
  const current = select.value;
  select.innerHTML = `<option value="">${esc(optionLabel("All people"))}</option>` + state.familyMembers
    .map((member) => `<option value="${esc(member.id)}">${esc(memberLabel(member))}</option>`)
    .join("");
  if ([...select.options].some((option) => option.value === current)) select.value = current;
}

function refreshReportAccountSelect() {
  const select = $("reportAccount");
  if (!select) return;
  const current = select.value;
  const accounts = state.localAccounts.filter(reportAccountMatchesPrimaryFilters);
  select.innerHTML = `<option value="">${esc(optionLabel("All matching accounts"))}</option>`
    + accounts.map(accountOptionHtml).join("");
  if ([...select.options].some((option) => option.value === current)) select.value = current;
}

function refreshReportFilterOptions() {
  refreshReportPersonSelect();
  refreshReportAccountSelect();
}

function refreshFamilyAccountSelects() {
  const options = `<option value="">${esc(t("Choose account"))}</option>` + state.localAccounts
    .map((account) => `<option value="${esc(account.id)}" data-i18n-skip>${esc(accountLabel(account))} · ${esc(t(account.type))}</option>`)
    .join("");
  ["familyAttachAccount"].forEach((id) => {
    const select = $(id);
    if (!select) return;
    const current = select.value;
    select.innerHTML = options;
    if ([...select.options].some((option) => option.value === current)) select.value = current;
  });
}

async function loadFamilyMembers() {
  const data = await api("/api/local/family-members");
  state.familyMembers = data.items || [];
  state.familyMembersLoaded = true;
  refreshFamilyMemberSelects();
  refreshReportPersonSelect();
  refreshReportAccountSelect();
  refreshFamilyAccountSelects();
  renderSimulationPersonOptions();
  renderFamilyMembers();
}

function setFamilyStatus(message = "") {
  state.familyStatusMessage = message;
  if ($("familyStatus")) $("familyStatus").textContent = t(message);
}

function renderFamilyMembers() {
  setFamilyStatus(state.familyStatusMessage || "");
  const list = $("familyMembersList");
  if (list && state.familyMembersLoaded) {
    list.innerHTML = state.familyMembers.length ? state.familyMembers.map((member) => {
      const attachedAccounts = member.attached_account_items || [];
      const attached = Number(member.attached_accounts || 0) > 0 || attachedAccounts.length > 0;
      const deleting = (state.deletingFamilyMemberIds || []).includes(member.id);
      return `
      <div class="stack-item management-item family-member-item">
        <div class="family-member-main">
          <b dir="auto" data-i18n-skip>${esc(memberLabel(member))}</b>
          <div class="family-member-meta">${memberMetaHtml(member)}</div>
          ${member.comments ? `<div class="sub" dir="auto" data-i18n-skip>${esc(member.comments)}</div>` : ""}
        </div>
        <div class="family-member-actions">
          <button class="secondary compact-button" type="button" data-edit-family-member="${esc(member.id)}"${deleting ? " disabled" : ""}>${esc(t("Edit"))}</button>
          <button class="secondary compact-button" type="button" data-delete-family-member="${esc(member.id)}"${attached || deleting ? " disabled" : ""} title="${esc(t(attached ? "Cannot delete while attached to an account" : "Remove family member"))}">${esc(t(deleting ? "Deleting…" : "Delete"))}</button>
        </div>
        <div class="attached-account-list">
          ${attachedAccounts.length ? attachedAccounts.map((account) => `<span><bdi data-i18n-skip>${esc(account.label)}</bdi> · ${esc(t(account.type))}</span>`).join("") : `<em>${esc(t("No attached accounts"))}</em>`}
          ${attached ? `<small class="family-member-delete-note">${esc(t("Cannot delete while attached to an account"))}</small>` : ""}
        </div>
      </div>
    `;
    }).join("") : `<div class="empty">${esc(t("No family members yet"))}</div>`;
  }
}

async function saveFamilyMember() {
  if (!canWrite() || state.familyMemberSaving) return;
  const firstName = valueOf("familyMemberFirstName");
  const birthDate = dateValue("familyMemberBirthDate");
  const retireAge = valueOf("familyMemberRetireAge");
  if (!firstName) return familyMemberValidation("First name is required.", "familyMemberFirstName");
  if (!birthDate) {
    return familyMemberValidation("Enter a valid birth date in dd/mm/yyyy.", "familyMemberBirthDate");
  }
  if (birthDate > todayString()) return familyMemberValidation("Birth date cannot be in the future.", "familyMemberBirthDate");
  if ($("familyMemberRetireAge").validity.badInput || (retireAge !== "" && (!Number.isFinite(Number(retireAge)) || Number(retireAge) < 0))) {
    return familyMemberValidation("Retirement age must be zero or a positive number.", "familyMemberRetireAge");
  }
  const editingId = state.editingFamilyMemberId;
  const payload = {
      id: editingId || undefined,
      first_name: firstName,
      last_name: valueOf("familyMemberLastName"),
      gender: valueOf("familyMemberGender"),
      birth_date: birthDate,
      retire_age: retireAge,
      comments: valueOf("familyMemberComments"),
  };
  state.familyMemberError = "";
  state.familyMemberErrorField = "";
  setFamilyMemberSaving(true);
  try {
    const saved = await api("/api/local/family-members", { method: "POST", body: JSON.stringify(payload) });
    const existing = familyMemberById(saved.id);
    state.familyMembers = [...state.familyMembers.filter((member) => member.id !== saved.id), { ...existing, ...saved }];
    state.familyMembersLoaded = true;
    refreshFamilyMemberSelects();
    refreshReportPersonSelect();
    renderSimulationPersonOptions();
    renderFamilyMembers();
    const refreshed = await Promise.allSettled([loadFamilyMembers(), loadLocalAccounts()]);
    setFamilyStatus(refreshed.some((result) => result.status === "rejected")
      ? "Person saved. Some linked data could not refresh; reopen People to retry."
      : editingId ? "Person updated" : "Person saved");
    setFamilyMemberSaving(false);
    if (!$("familyMemberModal").hidden) closeModal($("familyMemberModal"));
  } catch (_error) {
    state.familyMemberError = "Could not save this person. Check the details and try again.";
    renderFamilyMemberEditor();
  } finally {
    setFamilyMemberSaving(false);
    if (state.familyMemberError && !$("familyMemberModal").hidden) requestAnimationFrame(() => $("saveFamilyMember")?.focus());
  }
}

function clearFamilyMemberForm() {
  state.editingFamilyMemberId = "";
  ["familyMemberFirstName", "familyMemberLastName", "familyMemberBirthDate", "familyMemberRetireAge", "familyMemberComments"].forEach((id) => { $(id).value = ""; });
  $("familyMemberGender").value = "";
  state.familyMemberError = "";
  state.familyMemberErrorField = "";
}

function familyMemberValidation(message, field) {
  state.familyMemberError = message;
  state.familyMemberErrorField = field;
  renderFamilyMemberEditor();
  $(field)?.focus();
}

function renderFamilyMemberEditor() {
  if (!$("familyMemberEditorTitle")) return;
  $("familyMemberEditorTitle").textContent = t(state.editingFamilyMemberId ? "Edit person" : "Add person");
  $("familyMemberEditorStatus").textContent = t(state.familyMemberError || "");
  $("saveFamilyMember").textContent = t(state.familyMemberSaving ? "Saving person…" : "Save person");
  $("familyMemberForm").querySelectorAll("input, select, textarea").forEach((field) => {
    if (field.id === state.familyMemberErrorField) {
      field.setAttribute("aria-invalid", "true");
      field.setAttribute("aria-describedby", "familyMemberEditorStatus");
    } else {
      field.removeAttribute("aria-invalid");
      field.removeAttribute("aria-describedby");
    }
  });
}

function setFamilyMemberSaving(saving) {
  state.familyMemberSaving = saving;
  $("familyMemberModal").querySelectorAll("button, input, select, textarea").forEach((control) => { control.disabled = saving; });
  $("saveFamilyMember").disabled = saving || !canWrite();
  $("newFamilyMember").disabled = saving || !canWrite();
  $("familyMemberForm").setAttribute("aria-busy", String(saving));
  renderFamilyMemberEditor();
}

function openFamilyMemberEditor(memberId = "", returnFocus = document.activeElement) {
  if (!canWrite() || state.familyMemberSaving) return;
  const member = memberId ? familyMemberById(memberId) : null;
  if (memberId && !member) return;
  clearFamilyMemberForm();
  if (member) {
    state.editingFamilyMemberId = member.id;
    $("familyMemberFirstName").value = member.first_name || "";
    $("familyMemberLastName").value = member.last_name || "";
    $("familyMemberGender").value = member.gender || "";
    setDateField("familyMemberBirthDate", member.birth_date || "");
    $("familyMemberRetireAge").value = member.retire_age ?? "";
    $("familyMemberComments").value = member.comments || "";
  }
  renderFamilyMemberEditor();
  $("familyModal").inert = true;
  $("familyModal").setAttribute("aria-hidden", "true");
  openModal("familyMemberModal", returnFocus, { focusId: "familyMemberFirstName" });
}

function editFamilyMember(memberId, returnFocus = document.activeElement) {
  openFamilyMemberEditor(memberId, returnFocus);
}

async function deleteFamilyMember(memberId) {
  if (!canWrite() || (state.deletingFamilyMemberIds || []).includes(memberId)) return;
  const member = familyMemberById(memberId);
  if (!member) return;
  if (Number(member.attached_accounts || 0) > 0 || member.attached_account_items?.length) {
    setFamilyStatus("Cannot delete while attached to an account");
    return;
  }
  if (!window.confirm(t("Delete {name}? This cannot be undone.").replace("{name}", memberLabel(member)))) return;
  state.deletingFamilyMemberIds = [...(state.deletingFamilyMemberIds || []), memberId];
  renderFamilyMembers();
  try {
    await api(`/api/local/family-members/${encodeURIComponent(memberId)}`, { method: "DELETE" });
    state.familyMembers = state.familyMembers.filter((item) => item.id !== memberId);
    renderFamilyMembers();
    refreshFamilyMemberSelects();
    refreshReportPersonSelect();
    renderSimulationPersonOptions();
    const refreshed = await Promise.allSettled([loadFamilyMembers(), loadLocalAccounts()]);
    setFamilyStatus(refreshed.some((result) => result.status === "rejected") ? "Person deleted. Reopen People to refresh linked data." : "Person deleted");
    $("newFamilyMember")?.focus();
  } catch (_error) {
    setFamilyStatus("Could not delete this person. They may have linked accounts; refresh People and try again.");
  } finally {
    state.deletingFamilyMemberIds = state.deletingFamilyMemberIds.filter((id) => id !== memberId);
    renderFamilyMembers();
  }
}

function attachFamilyMember(listKey, selectId, statusId, { single = false } = {}) {
  const member = familyMemberById(valueOf(selectId));
  if (!member) {
    setStatusMessage(statusId, "Choose a family member first");
    return;
  }
  const person = personFromFamilyMember(member);
  const current = state[listKey] || [];
  if (current.some((item) => item.member_id === person.member_id)) {
    setStatusMessage(statusId, "Family member already attached");
    return;
  }
  state[listKey] = single ? [person] : current.concat(person);
  $(selectId).value = "";
  setStatusMessage(statusId, single ? "Family member attached" : `${state[listKey].length} family members attached`);
  renderPersonLists();
}

function accountAllowsMultipleMembers(account) {
  return !["Long-Term Savings", "ESOP"].includes(account?.type);
}

function validateAccountOwnership(type, persons, statusId) {
  if (!persons.length) {
    setStatusMessage(statusId, state.language === "he"
      ? "יש לשייך כל חשבון לאדם אחד לפחות"
      : "Every account must be assigned to at least one person");
    return false;
  }
  if (!["Long-Term Savings", "ESOP"].includes(type) || persons.length === 1) return true;
  setStatusMessage(statusId, state.language === "he"
    ? "לחשבון חיסכון ארוך טווח או אופציות לעובדים חייב להיות אדם אחד בדיוק"
    : "Long-Term Savings and ESOP accounts must have exactly one person");
  return false;
}

function accountSavePayload(account, persons) {
  return {
    id: account.id,
    type: account.type,
    location: account.location,
    currency: account.currency,
    initial_cash: account.initial_cash || 0,
    username: account.username || "",
    account_id: account.account_id || "",
    management_company: account.management_company || "",
    persons,
    comments: account.comments || "",
  };
}

async function attachAccountToMember() {
  const account = state.localAccounts.find((item) => item.id === valueOf("familyAttachAccount"));
  const member = familyMemberById(valueOf("familyAttachMember"));
  if (!account || !member) {
    $("accountOwnershipStatus").textContent = "Choose an account and a family member";
    return;
  }
  const person = personFromFamilyMember(member);
  const current = account.persons || [];
  if (current.some((item) => item.member_id === person.member_id)) {
    $("accountOwnershipStatus").textContent = "That member is already attached to this account";
    return;
  }
  const persons = accountAllowsMultipleMembers(account) ? current.concat(person) : [person];
  await api("/api/local/accounts", {
    method: "POST",
    body: JSON.stringify(accountSavePayload(account, persons)),
  });
  $("accountOwnershipStatus").textContent = accountAllowsMultipleMembers(account)
    ? "Member attached to account"
    : "Member attached as the account owner";
  await Promise.all([loadLocalAccounts(), loadFamilyMembers(), loadPortfolio()]);
}

function isImportedAccount(account) {
  return String(account.account_id || "").startsWith("import-") || String(account.source || "").includes("import") || String(account.comments || "").toLowerCase().includes("imported");
}

function refreshLocalAccountSelects() {
  const accountOptions = '<option value="">All local accounts</option>' + state.localAccounts.map(accountOptionHtml).join("");
  ["securityAccount", "employeeWizardAccount", "employeeExerciseAccount"].forEach((id) => {
    const select = $(id);
    if (!select) return;
    const current = select.value;
    const employeeWorkflowAccounts = (id === "employeeWizardAccount" || (id === "securityAccount" && state.securitiesWorkflow === "employee-options"))
      ? state.localAccounts.filter((account) => String(account.type || "").toUpperCase() === "ESOP")
      : state.localAccounts;
    select.innerHTML = ["securityAccount", "employeeWizardAccount", "employeeExerciseAccount"].includes(id)
      ? (employeeWorkflowAccounts.map(accountOptionHtml).join("") || (["securityAccount", "employeeWizardAccount"].includes(id) ? '<option value="">Create an ESOP account first</option>' : ""))
      : accountOptions;
    if ([...select.options].some((option) => option.value === current)) select.value = current;
  });
  refreshReportAccountSelect();
  updateEmployeeOptionsAccountNotice();
  const historySelect = $("historyAccount");
  if (historySelect) {
    const current = historySelect.value;
    historySelect.innerHTML = '<option value="">Choose account</option>'
      + state.localAccounts.filter((account) => account.type === "Investment").map(accountOptionHtml).join("");
    if ([...historySelect.options].some((option) => option.value === current)) historySelect.value = current;
  }
  refreshFundAccountSelects();
}

function refreshFundAccountSelects() {
  const accounts = (state.localAccounts || []).filter((account) => account.type === "Long-Term Savings" && (account.persons || []).length === 1);
  const emptyLabel = state.language === "he" ? "בחירת חשבון חיסכון ארוך טווח" : "Choose a long-term account";
  const options = `<option value="">${esc(emptyLabel)}</option>` + accounts.map(accountOptionHtml).join("");
  ["fundAccount", "editFundAccount"].forEach((id) => {
    const select = $(id);
    if (!select) return;
    const current = select.value;
    select.innerHTML = options;
    if ([...select.options].some((option) => option.value === current)) select.value = current;
  });
  renderFundAccountOwners();
  updateFundActionStates();
}

function renderFundAccountOwner(selectId, targetId) {
  const target = $(targetId);
  if (!target) return;
  const account = state.localAccounts.find((item) => item.id === valueOf(selectId));
  const person = account?.persons?.[0];
  if (!account || !person) {
    target.textContent = state.language === "he"
      ? "יש לבחור חשבון חיסכון ארוך טווח כדי להשתמש באדם המשויך אליו."
      : "Choose a long-term account to use its assigned person.";
    return;
  }
  target.textContent = state.language === "he"
    ? `האדם ישויך אוטומטית מהחשבון: ${personLabel(person)}`
    : `Person inherited automatically from the account: ${personLabel(person)}`;
}

function renderFundAccountOwners() {
  renderFundAccountOwner("fundAccount", "fundAccountOwner");
  renderFundAccountOwner("editFundAccount", "editFundAccountOwner");
}

async function accountLoansDidChange() {
  await loadPortfolio();
  refreshLocalAccountSelects();
  renderLocalAccountsList();
  if ($('securitiesModal')?.hidden===false) await loadLocalSecurities();
  if ($('financialRiskModal')?.hidden===false && typeof loadFinancialRisk === 'function') await loadFinancialRisk();
  if ($('reportsModal')?.hidden===false && typeof loadReports === 'function') await loadReports();
}

async function loadLocalAccounts({ renderDashboard = true } = {}) {
  const data = await api("/api/local/accounts");
  state.localAccounts = data.items || [];
  refreshLocalAccountSelects();
  refreshFamilyAccountSelects();
  if (renderDashboard) {
    renderFundsOverview();
    rerenderPortfolioIfLoaded();
  }
  const importedAccounts = state.localAccounts.filter(isImportedAccount).length;
  const manualAccounts = state.localAccounts.length - importedAccounts;
  $("accountsSummary").innerHTML = [
    ["Imported accounts", importedAccounts, "Accounts synced from the configured import source"],
    ["Manual accounts", manualAccounts, "Accounts created directly in this dashboard"],
    ["Attached securities", data.sync?.attached_positions ?? data.status?.transactions ?? 0, "Imported securities linked to local account records"],
    ["Local DB records", data.status?.transactions ?? 0, "Stored security transactions and imported position links"],
  ].map(([label, value, tooltip]) => `<div class="stat" title="${esc(tooltip)}"><b>${esc(value)}</b><span>${esc(label)}</span></div>`).join("");
  renderLocalAccountsList();
  renderPersonLists();
}

function renderLocalAccountsList() {
  const list = $("accountsList");
  if (!list) return;
  list.innerHTML = state.localAccounts.length ? state.localAccounts.map((account) => {
    const attachmentRows = [
      ["transactions", "Security transactions"],
      ["funds", "Pension and fund records"],
      ["account_snapshots", "Account history points"],
      ["events", "Account events"],
      ["loans", "Loans"],
      ["equity_transitions", "Equity transitions"],
    ].map(([key, label]) => [Number(account.attachment_counts?.[key] || 0), label]).filter(([count]) => count > 0);
    const removalDisabled = account.can_delete === false || attachmentRows.length > 0;
    const removalHelp = removalDisabled ? `
      <details class="row-action-help account-delete-help" style="--attachment-rows:${attachmentRows.length}">
        <summary aria-label="${esc(optionLabel("Why account removal is disabled"))}" title="${esc(optionLabel("Why account removal is disabled"))}">i</summary>
        <div class="row-action-help-popover" role="note">
          <strong>${esc(optionLabel("Cannot remove this account while data is attached."))}</strong>
          <span>${esc(optionLabel("Attached to this account"))}</span>
          <ul>${attachmentRows.map(([count, label]) => `<li><span>${esc(optionLabel(label))}</span><b>${esc(fmt(count, 0))}</b></li>`).join("")}</ul>
        </div>
      </details>` : "";
    return `
      <div class="stack-item management-item account-management-item">
        <div class="account-management-main">
          <b>${esc(accountLabel(account))}</b>
          <span>${esc(optionLabel(account.type))} · ${esc(countryDisplayLabel(account.location))} · ${esc(currencyDisplayLabel(account.currency))} · ${esc(optionLabel(isImportedAccount(account) ? "Imported" : "Manual"))}</span>
          ${isImportedAccount(account) ? '<span class="badge ok" title="Synced from the configured import source. Refresh with Sync import.">Synced</span>' : '<span class="badge" title="Manual account">Manual</span>'}
        </div>
        <div class="row-actions account-management-actions">
          <button class="secondary compact-button" type="button" data-account-loans="${esc(account.id)}">${esc(t("Loans"))}</button>
          <button class="secondary compact-button" type="button" data-edit-account="${esc(account.id)}">Edit</button>
          <button class="secondary compact-button" type="button" data-delete-account="${esc(account.id)}"${removalDisabled ? " disabled" : ""}>Remove</button>
          ${removalHelp}
        </div>
        ${typeof accountCashSummaryHtml === "function" ? accountCashSummaryHtml(account, { entry: "accounts" }) : ""}
        <div class="sub">${esc(optionLabel("Initial cash"))} ${fmt(account.initial_cash)}${(account.persons || []).length ? ` · ${(account.persons || []).map(personLabel).map(esc).join(" · ")}` : ""} · ${esc(cleanSourceLabel(account.comments) || optionLabel("No comments"))}</div>
      </div>
    `;
  }).join("") : '<div class="empty">No local accounts yet</div>';
}

async function removeLocalAccount(accountId) {
  const account = state.localAccounts.find((item) => item.id === accountId);
  if (!account || account.can_delete === false) return;
  const question = state.language === "he"
    ? `להסיר את החשבון ${accountLabel(account)}? לא ניתן לבטל פעולה זו.`
    : `Remove account ${accountLabel(account)}? This cannot be undone.`;
  if (!confirm(question)) return;
  await api(`/api/local/accounts/${accountId}`, { method: "DELETE" });
  setStatusMessage("accountsStatus", state.language === "he" ? "החשבון הוסר" : "Account removed");
  await Promise.all([loadLocalAccounts(), loadPortfolio()]);
}

function setAccountsTab(tab) {
  const activeTab = tab === "existing" ? "existing" : "new";
  document.querySelectorAll("[data-account-tab]").forEach((button) => {
    button.classList.toggle("active", button.dataset.accountTab === activeTab);
  });
  $("accountNewPanel").hidden = activeTab !== "new";
  $("accountExistingPanel").hidden = activeTab !== "existing";
}

async function saveLocalAccount() {
  const country = normalizeAccountCountry(valueOf("localAccountLocation"));
  const accountType = valueOf("localAccountType");
  if (!validateAccountOwnership(accountType, state.localAccountPersons, "accountsStatus")) return;
  const payload = {
    type: accountType,
    location: country,
    currency: valueOf("localAccountCurrency") || "USD",
    initial_cash: valueOf("localInitialCash") || 0,
    username: valueOf("localUsername"),
    account_id: valueOf("localAccountId"),
    management_company: valueOf("localAccountBroker"),
    persons: state.localAccountPersons.map((person) => ({ ...person })),
    comments: valueOf("localAccountComments"),
  };
  await api("/api/local/accounts", { method: "POST", body: JSON.stringify(payload) });
  setStatusMessage("accountsStatus", "Account created", { prominentSuccess: true });
  resetNewAccountForm();
  await loadLocalAccounts();
  await loadPortfolio();
  if (state.returnToEmployeeOptionsAfterAccount && payload.type === "ESOP") {
    state.returnToEmployeeOptionsAfterAccount = false;
    closeModal($("accountsModal"));
    setSecuritiesWorkflow("employee-options");
    openModal("securitiesModal");
    $("employeeOptionListStatus").textContent = "ESOP account created. You can now save employee option grants.";
    requestAnimationFrame(() => $("employeeWizardCompany")?.focus());
  }
}

function resetNewAccountForm() {
  $("localAccountType").value = "Investment";
  $("localAccountLocation").value = "USA";
  $("localAccountCurrency").value = "USD";
  ["localInitialCash", "localUsername", "localAccountId", "localAccountBroker", "localAccountComments", "localAccountFamilyMember"].forEach((id) => { $(id).value = ""; });
  state.localAccountPersons = [];
  renderPersonLists();
}

function editLocalAccount(accountId) {
  const account = state.localAccounts.find((item) => item.id === accountId);
  if (!account) return;
  state.editingAccountId = account.id;
  $("editAccountType").value = account.type || "Investment";
  $("editAccountLocation").value = normalizeAccountCountry(account.location);
  $("editAccountCurrency").value = account.currency || "USD";
  $("editInitialCash").value = account.initial_cash || 0;
  $("editUsername").value = account.username || "";
  $("editAccountId").value = account.account_id || "";
  ensureBrokerOption(account.management_company);
  $("editAccountBroker").value = account.management_company || "";
  $("editAccountComments").value = account.comments || "";
  $("editAccountFamilyMember").value = "";
  state.editAccountPersons = (account.persons || []).map((person) => ({ ...person }));
  $("editAccountStatus").textContent = accountLabel(account);
  renderPersonLists();
  if (typeof renderAccountEditCash === "function") renderAccountEditCash(account);
  openModal("accountEditModal");
}

async function saveEditAccount() {
  const account = state.localAccounts.find((item) => item.id === state.editingAccountId);
  if (!account) {
    $("editAccountStatus").textContent = "Choose an account to edit";
    return;
  }
  const accountType = valueOf("editAccountType");
  if (!validateAccountOwnership(accountType, state.editAccountPersons, "editAccountStatus")) return;
  if (!confirm(`Save changes to ${accountLabel(account)}?`)) return;
  const country = normalizeAccountCountry(valueOf("editAccountLocation"));
  const payload = {
    id: account.id,
    type: accountType,
    location: country,
    currency: valueOf("editAccountCurrency") || "USD",
    initial_cash: valueOf("editInitialCash") || 0,
    username: valueOf("editUsername"),
    account_id: valueOf("editAccountId"),
    management_company: valueOf("editAccountBroker"),
    persons: state.editAccountPersons.map((person) => ({ ...person })),
    comments: valueOf("editAccountComments"),
  };
  await api("/api/local/accounts", { method: "POST", body: JSON.stringify(payload) });
  setStatusMessage("accountsStatus", "Account updated");
  $("editAccountStatus").textContent = "Account updated";
  closeModal($("accountEditModal"));
  state.editingAccountId = "";
  state.editAccountPersons = [];
  await loadLocalAccounts();
  await loadPortfolio();
}

async function importSourceToLocal() {
  setStatusMessage("accountsStatus", "Importing holdings");
  state.importSkippedAccounts = [];
  renderImportSkippedAccounts();
  appLog("source_import.start");
  const result = await api("/api/local/import/source", { method: "POST", body: "{}" });
  appLog("source_import.done", {
    accounts: result.accounts,
    positions: result.positions,
    source_transactions: result.source_transactions,
    price_history: result.price_history,
    skipped_accounts: (result.skipped_accounts || []).length,
    skipped_positions: result.skipped_positions || 0,
    skipped_transactions: result.skipped_transactions || 0,
    source: result.source,
  });
  state.importSkippedAccounts = result.skipped_accounts || [];
  if (result.partial) {
    setStatusMessage("accountsStatus", state.language === "he"
      ? `הייבוא הושלם עם שגיאות: ${state.importSkippedAccounts.length} חשבונות דולגו, ${result.skipped_positions || 0} החזקות ו־${result.skipped_transactions || 0} תנועות לא יובאו.`
      : `Import completed with errors: ${state.importSkippedAccounts.length} accounts skipped; ${result.skipped_positions || 0} positions and ${result.skipped_transactions || 0} transactions were not imported.`);
  } else {
    setStatusMessage("accountsStatus", state.language === "he"
      ? `יובאו ${result.positions || 0} החזקות ועודכנו ${result.account_cash_updated || 0} חשבונות.`
      : `Imported ${result.positions || 0} positions and updated ${result.account_cash_updated || 0} accounts.`);
  }
  if (result.account_cash_preserved) {
    $("accountsStatus").textContent += ` ${t("Local cash updates were preserved for {count} accounts.").replace("{count}", fmt(result.account_cash_preserved, 0))}`;
  }
  renderImportSkippedAccounts();
  await loadLocalAccounts();
  await loadLocalSecurities();
  await loadLocalPrices();
  await loadPortfolio({ refresh: true });
}

function renderImportSkippedAccounts() {
  const frame = $("importSkippedList");
  if (!frame) return;
  const items = state.importSkippedAccounts || [];
  frame.hidden = !items.length;
  frame.innerHTML = items.map((item, index) => {
    const reason = item.reason === "account_owner_required"
      ? (state.language === "he" ? "החשבון קיים אך חסר לו שיוך תקין לאדם." : "The account exists but does not have a valid person assignment.")
      : (state.language === "he" ? "החשבון אינו קיים מקומית ולכן הנתונים שלו דולגו." : "The account does not exist locally, so its data was skipped.");
    const facts = [
      `${state.language === "he" ? "מטבע" : "Currency"}: ${currencyDisplayLabel(item.currency)}`,
      item.has_cash ? `${state.language === "he" ? "מזומן שלא יובא" : "Cash not imported"}: ${fmt(item.cash, 2)}` : "",
      `${state.language === "he" ? "החזקות שלא יובאו" : "Positions not imported"}: ${item.positions || 0}`,
      `${state.language === "he" ? "תנועות שלא יובאו" : "Transactions not imported"}: ${item.transactions || 0}`,
    ].filter(Boolean).join(" · ");
    const action = item.existing_account_id
      ? `<button class="secondary compact-button" type="button" data-fix-skipped-account="${index}">${state.language === "he" ? "שיוך אדם לחשבון" : "Assign a person"}</button>`
      : `<button class="secondary compact-button" type="button" data-add-skipped-account="${index}">${state.language === "he" ? "הוספת החשבון ידנית" : "Add account manually"}</button>`;
    return `
      <div class="stack-item management-item import-skipped-item">
        <b>${esc(state.language === "he" ? `לא יובא: ${item.account}` : `Not imported: ${item.account}`)}</b>
        <span>${esc(reason)}</span>
        ${action}
        <div class="sub">${esc(facts)}</div>
      </div>
    `;
  }).join("");
}

function prepareSkippedImportAccount(index) {
  const item = state.importSkippedAccounts?.[Number(index)];
  if (!item) return;
  if (item.existing_account_id) {
    editLocalAccount(item.existing_account_id);
    $("editAccountStatus").textContent = state.language === "he"
      ? "יש לשייך אדם אחד לפחות לפני הייבוא הבא."
      : "Assign at least one person before the next import.";
    requestAnimationFrame(() => $("editAccountFamilyMember")?.focus());
    return;
  }
  resetNewAccountForm();
  setAccountsTab("new");
  $("localAccountType").value = "Investment";
  $("localAccountLocation").value = item.currency === "ILS" ? "Israel" : "USA";
  $("localAccountCurrency").value = item.currency || "USD";
  $("localInitialCash").value = item.has_cash ? item.cash : 0;
  $("localUsername").value = item.account || "";
  $("localAccountId").value = item.required_account_id || item.account || "";
  ensureBrokerOption(item.platform);
  $("localAccountBroker").value = item.platform || "";
  $("localAccountComments").value = state.language === "he" ? "נוצר ידנית עבור ייבוא חיצוני" : "Created manually for external import";
  setStatusMessage("accountsStatus", state.language === "he"
    ? "החשבון הוכן. יש לשייך אדם אחד לפחות ולאחר השמירה להפעיל שוב את הייבוא."
    : "The account is ready. Assign at least one person, save it, then run the import again.");
  requestAnimationFrame(() => $("localAccountFamilyMember")?.focus());
}

function transactionCashImpact(tx) {
  const value = Number(tx.quantity || 0) * Number(tx.price || 0);
  if (tx.action === "BUY" || tx.action === "CASH_OUT") return -value;
  if (tx.action === "SELL" || tx.action === "SHORT" || tx.action === "DIVIDEND" || tx.action === "INTEREST" || tx.action === "CASH_IN") return value;
  if (tx.action === "FEE") return -value;
  return 0;
}

function cleanSecuritySymbol(value) {
  const text = String(value || "").trim().toUpperCase();
  return text.startsWith("GF_") ? text.slice(3) : text;
}

function instrumentLabel(item) {
  const name = item.name && item.name !== item.symbol ? ` · ${item.name}` : "";
  const employeeOption = item.instrument_type === "EMPLOYEE_STOCK_OPTION";
  const displayIdentity = employeeOption
    ? `${item.company_name || item.name || "Employee option"}${item.grant_id ? ` · ${item.grant_id}` : ""}`
    : `${item.symbol}${item.secondary_symbol ? ` · ${item.secondary_symbol}` : ""}`;
  const derivative = ["OPTION", "EMPLOYEE_STOCK_OPTION", "STOCK_OPTION"].includes(item.instrument_type)
    ? ` · ${item.option_type} ${fmt(item.strike_price, 4)} · exp ${formatDate(item.expiration_date)}`
    : item.instrument_type === "FUTURE"
      ? ` · exp ${formatDate(item.expiration_date)}`
      : "";
  return `${displayIdentity}${name} · ${optionLabel(item.instrument_type)}${derivative}`;
}

function instrumentById(id) {
  return state.manualSecurities.find((item) => item.id === id);
}

function selectedTransactionInstrumentType() {
  const instrument = instrumentById(valueOf("securityKnownInstrument"));
  return String(instrument?.instrument_type || valueOf("securityAssetClass") || "").toUpperCase();
}

function addCalendarMonths(isoDate, months) {
  const iso = parseDateInput(isoDate);
  if (!iso || !Number.isInteger(Number(months))) return "";
  const [year, month, day] = iso.split("-").map(Number);
  const monthIndex = month - 1 + Number(months);
  const targetYear = year + Math.floor(monthIndex / 12);
  const targetMonthIndex = ((monthIndex % 12) + 12) % 12;
  const lastDay = new Date(Date.UTC(targetYear, targetMonthIndex + 1, 0)).getUTCDate();
  const targetDay = Math.min(day, lastDay);
  return `${targetYear}-${String(targetMonthIndex + 1).padStart(2, "0")}-${String(targetDay).padStart(2, "0")}`;
}

function vestingScheduleFromForm(totalQuantity = Number(valueOf("securityQuantity") || 0)) {
  return {
    enabled: true,
    mode: valueOf("securityVestingMode") || "PERCENT",
    vesting_start_date: dateValue("securityVestingStartDate"),
    duration_months: Number(valueOf("securityVestingDuration") || 0),
    cliff_months: Number(valueOf("securityVestingCliffMonths") || 0),
    cliff_value: Number(valueOf("securityVestingCliffValue") || 0),
    interval_months: Number(valueOf("securityVestingInterval") || 0),
    installment_value: Number(valueOf("securityVestingInstallmentValue") || 0),
    total_quantity: Number(totalQuantity || 0),
  };
}

function buildVestingPreview(config) {
  const total = Number(config.total_quantity || 0);
  const duration = Number(config.duration_months);
  const cliffMonths = Number(config.cliff_months);
  const interval = Number(config.interval_months);
  const cliffValue = Number(config.cliff_value);
  const installmentValue = Number(config.installment_value);
  if (!parseDateInput(config.vesting_start_date)) throw new Error("Enter the Vesting Start Date");
  if (!(total > 0)) throw new Error("Enter the total number of options");
  if (!Number.isInteger(duration) || duration < 1 || duration > 600) throw new Error("Total period must be 1–600 months");
  if (!Number.isInteger(cliffMonths) || cliffMonths < 0 || cliffMonths > duration) throw new Error("Cliff must be within the total period");
  if (!Number.isInteger(interval) || interval < 1 || interval > duration) throw new Error("Recurring interval must be within the total period");
  if (!(cliffValue > 0)) throw new Error("Cliff amount must be greater than zero");
  if (config.mode === "PERCENT" && cliffValue > 100) throw new Error("Cliff percentage cannot exceed 100%");
  const toQuantity = (value) => config.mode === "PERCENT" ? total * value / 100 : value;
  const epsilon = Math.max(1e-8, Math.abs(total) * 1e-10);
  let vested = 0;
  const tranches = [];
  const addTranche = (monthOffset, requested) => {
    const quantity = Math.min(requested, total - vested);
    if (quantity <= epsilon) return;
    vested = Math.min(total, vested + quantity);
    tranches.push({
      sequence: tranches.length + 1,
      vest_date: addCalendarMonths(config.vesting_start_date, monthOffset),
      quantity: Number(quantity.toFixed(8)),
      cumulative_quantity: Number(vested.toFixed(8)),
      cumulative_percent: Number((vested / total * 100).toFixed(6)),
    });
  };
  addTranche(cliffMonths, toQuantity(cliffValue));
  if (vested < total - epsilon) {
    if (!(installmentValue > 0)) throw new Error("Recurring amount must be greater than zero");
    if (config.mode === "PERCENT" && installmentValue > 100) throw new Error("Recurring percentage cannot exceed 100%");
    for (let offset = cliffMonths + interval; vested < total - epsilon && offset <= duration; offset += interval) {
      addTranche(offset, toQuantity(installmentValue));
    }
  }
  if (vested < total - epsilon) {
    throw new Error(`${fmt(total - vested, 4)} options remain unvested by month ${duration}`);
  }
  return tranches;
}

function renderVestingSchedulePreview() {
  const preview = $("vestingSchedulePreview");
  if (!preview) return;
  const isSchedule = valueOf("securityVestingStyle") === "SCHEDULE";
  const isEmployeeGrantAdd = selectedTransactionInstrumentType() === "EMPLOYEE_STOCK_OPTION" && valueOf("securityAction") === "ADD";
  $("vestingScheduleFields").hidden = !isSchedule;
  $("securityVestDateField").hidden = !isEmployeeGrantAdd || isSchedule;
  const mode = valueOf("securityVestingMode") || "PERCENT";
  $("securityVestingCliffValueLabel").textContent = mode === "PERCENT" ? "Cliff Amount (%)" : "Cliff Amount (options)";
  $("securityVestingInstallmentValueLabel").textContent = mode === "PERCENT" ? "Each Installment (%)" : "Each Installment (options)";
  if (!isSchedule) {
    preview.classList.remove("error");
    preview.innerHTML = '<span>Choose the single vest date above.</span>';
    return;
  }
  try {
    const tranches = buildVestingPreview(vestingScheduleFromForm());
    const vested = tranches.filter((tranche) => tranche.vest_date <= todayString()).reduce((total, tranche) => total + tranche.quantity, 0);
    preview.classList.remove("error");
    preview.innerHTML = `
      <div class="vesting-preview-summary"><b>${tranches.length} vesting dates</b><span>${fmt(vested, 4)} vested as of ${esc(formatDate(todayString()))}</span></div>
      <div class="vesting-preview-tranches">
        ${tranches.map((tranche) => `<span class="vesting-tranche-chip ${tranche.vest_date <= todayString() ? "vested" : "future"}" title="Cumulative ${fmt(tranche.cumulative_percent, 4)}%">${esc(formatDate(tranche.vest_date))} · ${fmt(tranche.quantity, 4)}</span>`).join("")}
      </div>`;
  } catch (error) {
    preview.classList.add("error");
    preview.innerHTML = `<span>${esc(error.message)}</span>`;
  }
}

function syncPriceUnitHints() {
  if (!window.PriceInputUnits) return;
  const accountFor = (id) => (state.localAccounts || []).find((account) => String(account.id) === String(id)) || {};
  const metadataFor = (id, symbol, market) => instrumentById(id) || (state.manualSecurities || []).find((item) =>
    String(item.symbol || "").toUpperCase() === cleanSecuritySymbol(symbol).toUpperCase()
    && String(item.stock_market || "").toUpperCase() === String(market || "").trim().toUpperCase()) || {};
  const locationCurrency = (metadata, account, explicit = {}) => {
    const location = explicit.location || metadata.location || account.location || "USA";
    const currency = explicit.currency || metadata.currency || account.currency
      || (["israel", "il", "state of israel"].includes(String(location).trim().toLowerCase()) ? "ILS" : "USD");
    return { location, currency };
  };
  const bind = (prefix, context, hintId = `${prefix}UnitHint`) => window.PriceInputUnits.bind({
    input: $(prefix), unit: $(`${prefix}Unit`), info: $(`${prefix}UnitInfo`), hint: $(hintId),
  }, context, t);
  const metadata = metadataFor(valueOf("securityKnownInstrument"), valueOf("securitySymbol"), valueOf("securityMarket"));
  bind("securityPrice", {
    ...locationCurrency(metadata, accountFor(valueOf("securityAccount"))),
    assetClass: valueOf("securityAssetClass") || metadata.asset_class || "EQUITY", action: valueOf("securityAction"),
  });
  const detail = state.positionTransactionsDetail;
  if (detail) {
    const positionMetadata = metadataFor("", detail.symbol, detail.market);
    bind("positionTransactionPrice", {
      ...locationCurrency(positionMetadata, accountFor(detail.accountId), detail),
      assetClass: detail.assetClass || "EQUITY", action: valueOf("positionTransactionAction"),
    });
  }
  bind("priceInput", {
    location: valueOf("priceLocation") || "USA", currency: valueOf("priceCurrency") || "USD",
    assetClass: valueOf("priceAssetClass") || "EQUITY",
  }, "priceEntryUnits");
}

function toggleTransactionCompFields() {
  const type = selectedTransactionInstrumentType();
  const isRsu = String(valueOf("securityAssetClass") || "").toUpperCase() === "RSU";
  const isEmployeeOption = type === "EMPLOYEE_STOCK_OPTION";
  const isEmployeeGrantAdd = isEmployeeOption && valueOf("securityAction") === "ADD";
  const isOptionGrant = type === "STOCK_OPTION" || isEmployeeOption;
  const isEquityComp = isRsu || isOptionGrant;
  if (typeof syncBondMaturityForm === "function") syncBondMaturityForm();
  document.querySelectorAll("[data-equity-comp-field]").forEach((node) => { node.hidden = !isEquityComp; });
  document.querySelectorAll("[data-option-grant-field]").forEach((node) => { node.hidden = !isOptionGrant; });
  document.querySelectorAll("[data-employee-option-derived-field]").forEach((node) => {
    node.hidden = node.hidden || isEmployeeOption || employeeOptionsWorkflowActive();
  });
  document.querySelectorAll("[data-employee-option-transaction-field]").forEach((node) => { node.hidden = !isEmployeeGrantAdd; });
  $("securityPriceField").hidden = isEquityComp || employeeOptionsWorkflowActive();
  $("securityStrikePrice").required = isOptionGrant;
  $("securityPrice").placeholder = "Price";
  $("securityPurchasePrice").placeholder = isOptionGrant ? "Exercise/purchase price" : "Purchase price (optional)";
  if (isEquityComp && valueOf("securityAction") === "BUY") $("securityAction").value = "ADD";
  if (isEquityComp) $("securityPrice").value = "";
  if (!isEquityComp) {
    ["securityVestDate", "securityPurchasePrice", "securityStrikePrice"].forEach((id) => { $(id).value = ""; });
  }
  if (isEmployeeOption) renderVestingSchedulePreview();
  if (typeof syncPriceUnitHints === "function") syncPriceUnitHints();
}

function refreshManualSecuritySelects() {
  const transactionInstruments = employeeOptionsWorkflowActive()
    ? state.manualSecurities.filter((item) => item.instrument_type === "EMPLOYEE_STOCK_OPTION")
    : state.manualSecurities;
  const options = `<option value="">${esc(t(employeeOptionsWorkflowActive() ? "Choose a saved employee option grant" : "Free symbol / not defined"))}</option>` + transactionInstruments
    .map((item) => `<option value="${esc(item.id)}">${esc(instrumentLabel(item))}</option>`)
    .join("");
  const securitySelect = $("securityKnownInstrument");
  if (securitySelect) {
    const current = securitySelect.value;
    securitySelect.innerHTML = options;
    if ([...securitySelect.options].some((option) => option.value === current)) securitySelect.value = current;
  }
  const priceSelect = $("priceKnownInstrument");
  if (priceSelect) {
    const current = priceSelect.value;
    priceSelect.innerHTML = `<option value="">${esc(t("Free symbol / not defined"))}</option>` + state.manualSecurities
      .map((item) => `<option value="${esc(item.id)}">${esc(instrumentLabel(item))}</option>`)
      .join("");
    if ([...priceSelect.options].some((option) => option.value === current)) priceSelect.value = current;
  }
  refreshMarketOptions();
}

function applyInstrumentToForm(item, prefix) {
  if (!item) return;
  $(`${prefix}Symbol`).value = item.symbol;
  $(`${prefix}Market`).value = item.stock_market;
  $(`${prefix}AssetClass`).value = item.asset_class;
  if (prefix === "price") {
    $("priceLocation").value = item.location || "USA";
    $("priceCurrency").value = item.currency || "USD";
  }
  if (prefix === "security") {
    $("securityAllowManual").checked = true;
    if (item.strike_price) $("securityStrikePrice").value = item.strike_price;
    if (item.instrument_type === "EMPLOYEE_STOCK_OPTION") {
      $("securityAction").value = "ADD";
      setDateField("securityDate", item.grant_date || todayString());
      setDateField("securityVestingStartDate", item.vesting_start_date || item.grant_date || "");
      $("securityVestingStyle").value = "SCHEDULE";
    }
    toggleTransactionCompFields();
  }
}

function setSecurityEditMode(tx = null) {
  state.editingTransactionId = tx?.id || "";
  const saveButton = $("saveSecurity");
  const cancelButton = $("cancelSecurityEdit");
  if (saveButton) saveButton.textContent = tx
    ? (employeeOptionsWorkflowActive() ? "Update employee option grant" : "Update transaction")
    : (employeeOptionsWorkflowActive() ? "Save employee option grant" : "Save transaction");
  if (cancelButton) cancelButton.hidden = false;
  updateEmployeeOptionsAccountNotice();
}

function clearSecurityForm() {
  if ($("securityBondMaturityDate")) { setDateField("securityBondMaturityDate", ""); delete $("securityBondMaturityDate").dataset.securityKey; $("securityBondMaturityDate").setCustomValidity(""); }
  ["securitySymbol", "securityMarket", "securityQuantity", "securityPrice", "securityVestDate", "securityPurchasePrice", "securityStrikePrice", "securityVestingStartDate", "securityComments"].forEach((id) => { $(id).value = ""; });
  $("securityAllowManual").checked = false;
  $("securityKnownInstrument").value = "";
  $("securityVestingStyle").value = "SCHEDULE";
  $("securityVestingMode").value = "PERCENT";
  $("securityVestingDuration").value = "48";
  $("securityVestingCliffMonths").value = "12";
  $("securityVestingCliffValue").value = "25";
  $("securityVestingInterval").value = "3";
  $("securityVestingInstallmentValue").value = "6.25";
  setSecurityEditMode(null);
  toggleTransactionCompFields();
}

function editSecurityTransaction(transactionId) {
  return openTransactionEntry({ transactionId });
}

function fillSecurityTransaction(transactionId) {
  const tx = state.localTransactions.find((item) => item.id === transactionId);
  if (!tx) return;
  $("securityAccount").value = tx.account_db_id || "";
  $("securityKnownInstrument").value = tx.security_id || state.manualSecurities.find((item) => item.symbol === tx.symbol && item.stock_market === tx.stock_market)?.id || "";
  $("securityAction").value = tx.action || "BUY";
  $("securitySymbol").value = tx.symbol || "";
  $("securityMarket").value = tx.stock_market || "";
  $("securityAssetClass").value = tx.asset_class || "EQUITY";
  $("securityQuantity").value = tx.quantity || "";
  $("securityPrice").value = tx.price_input ?? "";
  setDateField("securityDate", tx.trade_date || "");
  setDateField("securityVestDate", tx.vest_date || "");
  const schedule = tx.vesting_schedule || {};
  $("securityVestingStyle").value = schedule.enabled ? "SCHEDULE" : "SINGLE";
  setDateField("securityVestingStartDate", schedule.vesting_start_date || tx.vesting_start_date || tx.grant_date || "");
  if (schedule.enabled) {
    $("securityVestingMode").value = schedule.mode || "PERCENT";
    $("securityVestingDuration").value = schedule.duration_months ?? 48;
    $("securityVestingCliffMonths").value = schedule.cliff_months ?? 12;
    $("securityVestingCliffValue").value = schedule.cliff_value ?? 25;
    $("securityVestingInterval").value = schedule.interval_months ?? 3;
    $("securityVestingInstallmentValue").value = schedule.installment_value ?? 6.25;
  }
  $("securityPurchasePrice").value = tx.purchase_price || "";
  $("securityStrikePrice").value = tx.strike_price || "";
  $("securityComments").value = tx.comments || "";
  $("securityAllowManual").checked = true;
  setSecurityEditMode(tx);
  toggleTransactionCompFields();
  if ($("securityBondMaturityDate")) setDateField("securityBondMaturityDate", tx.maturity_date || "");
  $("securityStatus").textContent = `Editing ${tx.action} ${tx.symbol}`;
}

function fillPriceFormFromFocus() {
  const focus = state.priceFocus;
  if (!focus) return;
  $("priceSymbol").value = cleanSecuritySymbol(focus.symbol);
  $("priceMarket").value = focus.stock_market || "MANUAL";
  $("priceAssetClass").value = focus.asset_class || "EQUITY";
  $("priceLocation").value = focus.location || "USA";
  $("priceCurrency").value = focus.currency || "USD";
  setDateField("priceDate", todayString());
}

function resetPriceEntry() {
  state.priceEntry = { initialized: false, scope: "", saving: false };
  state.priceFocus = null;
  const parent = $("pricesModal"), entry = $("priceEntryModal");
  if (parent) { parent.inert = false; parent.removeAttribute("aria-hidden"); }
  if (entry) { entry.hidden = true; delete entry.dataset.parentModalId; }
  ["priceKnownInstrument", "priceSymbol", "priceMarket", "priceInput", "priceComments"].forEach((id) => { if ($(id)) $(id).value = ""; });
  if ($("priceEntryStatus")) $("priceEntryStatus").textContent = "";
}

function renderPriceEntryState() {
  const form = $("priceEntryForm");
  if (!form) return;
  const saving = Boolean(state.priceEntry?.saving);
  form.querySelectorAll("input,select,button").forEach((control) => { control.disabled = saving; });
  $("savePrice").disabled = saving || !canWrite();
  $("savePrice").textContent = t(saving ? "Saving historical price…" : "Save price");
  $("priceEntryModal").querySelectorAll("button[data-close]").forEach((button) => { button.disabled = saving; });
  if (typeof syncPriceUnitHints === "function") syncPriceUnitHints();
}

function preparePriceEntry() {
  const ui = state.priceEntry;
  const scope = JSON.stringify([currentUser()?.id, state.priceFocus?.symbol || "", state.priceFocus?.stock_market || "", state.priceFocus?.currency || ""]);
  if (!ui.initialized || ui.scope !== scope) {
    ["priceKnownInstrument", "priceSymbol", "priceMarket", "priceInput", "priceComments"].forEach((id) => { $(id).value = ""; });
    if (state.priceFocus) fillPriceFormFromFocus();
    else setDateField("priceDate", todayString());
    ui.scope = scope;
    ui.initialized = true;
    $("priceEntryStatus").textContent = "";
    $("priceEntryForm").querySelectorAll("[aria-invalid]").forEach((control) => control.removeAttribute("aria-invalid"));
  }
  renderPriceEntryState();
}

function priceEvidenceText(price) {
  const comments = String(price.comments || "");
  if (!["api_evidence", "web_evidence"].includes(price.source)) return comments;
  let evidence;
  try { evidence = JSON.parse(comments); } catch { return comments; }
  if (evidence?.kind !== "price_evidence_v1") return comments;
  let source = { treasury_direct: "TreasuryDirect", maya: "MAYA", finnhub: "Finnhub", eodhd: "EODHD" }[evidence.provider] || "";
  try { if (!source && evidence.source_url) source = new URL(evidence.source_url).hostname; } catch { /* Keep the evidence label when the URL is unavailable. */ }
  const basis = { redemption: "Redemption price", nav: "Net asset value", net_asset_value: "Net asset value" }[evidence.price_basis];
  const units = { agorot: "Agorot", cents: "Cents", currency: "Recorded currency", percent_of_par: "Percent of par" }[evidence.quote_unit];
  return [source && `${t("Source")}: ${source}`, evidence.price_basis && `${t("Price basis")}: ${basis ? t(basis) : bondReferenceConvention(evidence.price_basis)}`,
    evidence.side && `${t("Quote side")}: ${bondReferenceConvention(evidence.side)}`, units && `${t("Source units")}: ${t(units)}`].filter(Boolean).join(" · ") || t("Verified source evidence");
}

function renderPriceFocusBar() {
  const bar = $("priceFocusBar");
  if (!bar) return;
  const focus = state.priceFocus;
  bar.hidden = !focus;
  if (!focus) {
    bar.innerHTML = "";
    return;
  }
  bar.innerHTML = `
    <span>${esc(t("Price history for"))} <b>${esc(focus.symbol)}</b> · ${esc(focus.stock_market || "MANUAL")} · ${esc(optionLabel(focus.asset_class || ""))} · ${esc(currencyDisplayLabel(focus.currency || ""))}</span>
    <button class="secondary compact-button" type="button" data-clear-price-focus>${esc(t("Show all prices"))}</button>
  `;
}

function priceMatchesFocus(price) {
  const focus = state.priceFocus;
  if (!focus) return true;
  return cleanSecuritySymbol(price.symbol) === cleanSecuritySymbol(focus.symbol)
    && String(price.stock_market || "").toUpperCase() === String(focus.stock_market || "").toUpperCase();
}

function bondReferenceIdentifier(target) {
  if (!target) return "";
  const holding = target.item?.holding || target;
  if (![target.asset_class, target.asset_sub_class, holding.asset_class, holding.asset_sub_class].some((value) => String(value || "").toUpperCase() === "BOND")) return "";
  const attached = target.market_data || target.item?.market_data || (state.securityDetail === target ? state.securityHistoryMeta?.market_data : null);
  const confirmed = attached?.security && attached.request?.identifier;
  if (confirmed && /^(?:[A-Z0-9*@#]{8}\d|US[A-Z0-9]{9}\d)$/i.test(confirmed)) return String(confirmed).toUpperCase();
  const location = String(holding.location || "").toLowerCase().replace(/[\W_]+/gu, "");
  const market = String(holding.stock_market || target.market_key || "").toUpperCase();
  const usListing = ["us", "usa", "unitedstates", "unitedstatesofamerica"].includes(location)
    || ["ארהב", "ארצותהברית"].includes(String(holding.location || "").replace(/[\s׳״'"._-]/gu, ""))
    || ["US", "USA", "NASDAQ", "NYSE", "NYSEARCA", "AMEX", "TREASURY"].includes(market)
    || (["MANUAL", "BOND"].includes(market) && String(holding.currency || "").toUpperCase() === "USD");
  return [target.symbol, holding.symbol, target.secondary_symbol, holding.secondary_symbol].map((value) => String(value || "").trim().toUpperCase())
    .find((value) => /^US[A-Z0-9]{9}\d$/.test(value) || usListing && /^[A-Z0-9*@#]{8}\d$/.test(value)) || "";
}

function isBondReferenceTarget(target) {
  return Boolean(bondReferenceIdentifier(target));
}

function bondReferenceProvider(value) {
  return { treasury_direct: "TreasuryDirect", finnhub: "Finnhub", eodhd: "EODHD" }[value] || t("Not available");
}

function bondReferenceUnit(row) {
  const currency = /^[A-Z]{3}$/.test(String(row.currency || "")) ? row.currency : "";
  if (row.quote_unit === "percent_of_par" && currency) return t("{currency} per 100 {currency} face value").replaceAll("{currency}", currency);
  if (row.quote_unit === "percent_of_par") return t("Percent of par; face-value currency not specified");
  if (row.quote_unit === "currency_per_unit" && currency) return t("{currency} per source-defined unit").replace("{currency}", currency);
  return t("Unit not specified by source");
}

function bondReferenceConvention(value) {
  return t({ valuation: "Reference valuation", programme_purchase: "Programme purchase price", programme_redemption: "Programme redemption price",
    programme_purchase_mean: "Programme purchase mean", programme_redemption_bid: "Programme redemption bid",
    clean: "Clean price", dirty: "Dirty price", close: "Closing price", bid: "Bid quote", ask: "Offer quote", last: "Last trade" }[value] || "Not specified");
}

function bondReferenceURL(value) {
  try { const url = new URL(value); return ["https:", "http:"].includes(url.protocol) ? url.href : ""; }
  catch { return ""; }
}

function renderBondReference(context) {
  const target = context === "detail" ? state.securityDetail : state.priceFocus;
  const frame = $(context === "detail" ? "securityMarketReference" : "priceMarketReference");
  if (!frame) return;
  frame.hidden = !isBondReferenceTarget(target);
  if (frame.hidden) return;
  const data = target.market_data || (context === "detail" ? state.securityHistoryMeta?.market_data || target.item?.market_data : null);
  const loading = target.referenceLoading || (context === "detail" && state.securityDetailLoad?.history === "loading");
  const button = frame.querySelector("[data-bond-reference]");
  button.disabled = false;
  button.setAttribute("aria-disabled", String(Boolean(loading)));
  button.setAttribute("aria-busy", String(Boolean(loading)));
  button.textContent = t(loading ? "Loading API reference…" : data?.security ? "Refresh API reference" : "Load API reference");
  const content = frame.querySelector(".bond-reference-content");
  const active = content.contains(document.activeElement) ? document.activeElement : null;
  const focusSelector = ["[data-bond-reference-earlier]", "[data-bond-reference-latest]", ".bond-reference-history > summary", ".bond-reference-method > summary", ".bond-reference-table-wrap", "a"].find((selector) => active?.matches(selector));
  const historyOpen = content.querySelector(".bond-reference-history")?.open ?? context === "prices";
  const methodOpen = content.querySelector(".bond-reference-method")?.open || false;
  const table = content.querySelector(".bond-reference-table-wrap");
  const scroll = { top: table?.scrollTop || 0, left: table?.scrollLeft || 0 };
  const rows = (Array.isArray(data?.items) ? data.items : []).filter((row) => row && Number.isFinite(row.price) && row.price >= 0 && /^\d{4}-\d{2}-\d{2}$/.test(row.price_date || ""));
  const quote = data?.latest_in_range || data?.quote;
  const details = data?.details || {}, coverage = data?.coverage || {};
  const unitRow = quote || rows[0];
  const mixedConventions = new Set(rows.map((row) => [row.quote_unit, row.price_basis, row.side].join("|"))).size > 1;
  const statuses = { ok: "API data available", partial: "Partial API data", stale: "Saved API data is stale", missing: "No saved API data", not_configured: "API source needs configuration", not_found: "No API data returned", provider_error: "API lookup unavailable" };
  const source = bondReferenceURL(data?.source_url || details.source_url);
  const profile = [["Name", data?.security?.name], ["API source", data?.provider ? bondReferenceProvider(data.provider) : null],
    ["CUSIP", data?.security?.cusip], ["ISIN", data?.security?.isin],
    ["Coupon rate", Number.isFinite(details.coupon_rate_pct ?? details.coupon_rate_percent) ? `${fmt(details.coupon_rate_pct ?? details.coupon_rate_percent, 6)}% ${t("annually")}` : null],
    ["Maturity date", details.maturity_date ? formatDate(details.maturity_date) : null]];
  const first = coverage.first_observation || coverage.first_date || rows[0]?.price_date;
  const last = coverage.last_observation || coverage.last_date || rows.at(-1)?.price_date;
  const requestedFrom = data?.request?.date_from || coverage.requested_from, requestedTo = data?.request?.date_to || coverage.requested_to;
  const continuation = coverage.next_date_to || coverage.next_date;
  const canContinue = /^\d{4}-\d{2}-\d{2}$/.test(continuation || "") && continuation >= (requestedFrom || HISTORY_START_DATE) && continuation < (requestedTo || todayString());
  const providerErrors = { entitlement_required: "The provider subscription does not include this data.", not_configured: "This provider needs configuration.", rate_limited: "The source limited requests. Try again later.",
    invalid_response: "The source returned data that could not be verified.", request_limit: "This lookup reached its request limit. History may be partial.", not_found: "This source did not return data for this security.", unsupported: "This source did not return data for this security." };
  content.innerHTML = `<p class="section-note bond-reference-notice">${esc(t("API reference data; portfolio valuation, quantity, saved prices and chart are unchanged."))}</p>
    <div class="bond-reference-badges">${String(target.market_key || target.stock_market || "").toUpperCase() === "MANUAL" ? `<span class="badge neutral" title="${esc(t("Manual describes instrument registration, not whether API reference data is available."))}">${esc(t("Manual registration"))}</span>` : ""}${data ? `<span class="badge ${data.status === "ok" ? "ok" : "partial"}">${esc(t(statuses[data.status] || "API lookup unavailable"))}</span>` : ""}</div>
    ${loading ? `<p class="section-note" role="status">${esc(t("Loading API reference…"))}</p>` : ""}
    ${target.referenceError ? `<p class="section-note" role="status">${esc(target.referenceError === "provider_timeout" ? aiOutcomeMessage({ code: target.referenceError }) : t("API reference data could not be loaded. Saved reference data is retained; try again later."))}</p>` : ""}
    ${!data && !loading && !target.referenceError ? `<p class="section-note">${esc(t("No API reference data is loaded. Use Load API reference to check this identifier."))}</p>` : ""}
    ${profile.some(([, value]) => value !== null && value !== undefined && value !== "") ? `<dl class="bond-reference-profile">${profile.filter(([, value]) => value !== null && value !== undefined && value !== "").map(([label, value]) => `<div><dt>${esc(t(label))}</dt><dd><bdi dir="auto">${esc(value)}</bdi></dd></div>`).join("")}</dl>` : ""}
    ${quote && Number.isFinite(quote.price) ? `<div class="bond-reference-quote"><span>${esc(t("Latest API observation in requested range"))}</span><strong><bdi dir="ltr">${fmt(quote.price, 6)}</bdi></strong><span>${esc(bondReferenceUnit(quote))}</span><span>${esc(formatDate(quote.price_date))} · ${esc(bondReferenceConvention(quote.price_basis))} · ${esc(bondReferenceConvention(quote.side))}</span></div>` : ""}
    ${data?.security && !rows.length ? `<p class="section-note">${esc(t("Reference details only; no dated API prices were returned."))}</p>` : ""}
    ${unitRow?.quote_unit === "percent_of_par" ? `<p class="section-note">${esc(t("Prices are per 100 of face value, not cents or a recorded holding unit. Clean/dirty basis is unspecified unless reported."))}</p>` : ""}
    ${requestedFrom && requestedTo ? `<p class="section-note">${esc(t("Requested range"))}: ${esc(formatDate(requestedFrom))} – ${esc(formatDate(requestedTo))}</p>` : ""}
    ${first && last ? `<p class="section-note">${esc(t("Observed range"))}: ${esc(formatDate(first))} – ${esc(formatDate(last))} · ${esc(t("{count} API observations").replace("{count}", fmt(rows.length, 0)))}</p>` : ""}
    ${data && !coverage.complete ? `<p class="section-note">${esc(t("API history is partial. Missing dates are not filled, and full trading-day coverage is not established."))}${coverage.next_date_to || coverage.next_date ? ` ${esc(t("Earlier-history continuation date"))}: ${esc(formatDate(coverage.next_date_to || coverage.next_date))}.` : ""}</p>` : ""}
    ${requestedTo && requestedTo < todayString() ? `<button class="secondary compact-button" type="button" data-bond-reference-latest="${context}" aria-disabled="${Boolean(loading)}">${esc(t("Load latest API observations"))}</button>` : ""}
    ${canContinue ? `<button class="secondary compact-button" type="button" data-bond-reference-earlier="${context}" data-reference-to="${esc(continuation)}" aria-disabled="${Boolean(loading)}">${esc(t("Load earlier API observations"))}</button>` : ""}
    ${data?.quote_status === "stale" || data?.status === "stale" ? `<p class="section-note">${esc(t("The API evidence is dated and may be stale. It is not a live quote."))}</p>` : ""}
    ${data?.quote_status === "matured" ? `<p class="section-note">${esc(t("This bond has matured. API observations are historical, not a current price."))}</p>` : ""}
    ${mixedConventions ? `<p class="section-note">${esc(t("History contains different quote conventions; compare each row's unit, basis and side."))}</p>` : ""}
    ${(data?.provider_errors || []).map((entry) => `<p class="section-note">${esc(bondReferenceProvider(entry.provider))}: ${esc(t(providerErrors[entry.code] || "The source could not be reached. Saved API evidence is retained; retry later."))}</p>`).join("")}
    ${rows.length ? `<details class="bond-reference-history"${historyOpen ? " open" : ""}><summary>${esc(t("API price history"))} (${rows.length})</summary><div class="bond-reference-table-wrap" tabindex="0" role="region" aria-label="${esc(t("API price history"))}"><table><thead><tr>${["Observation date", "Raw API price", "Quote unit", "Price basis", "Quote side"].map((label) => `<th scope="col">${esc(t(label))}</th>`).join("")}</tr></thead><tbody>${[...rows].reverse().map((row) => `<tr><td>${esc(formatDate(row.price_date))}</td><td><bdi dir="ltr">${fmt(row.price, 6)}</bdi></td><td>${esc(bondReferenceUnit(row))}</td><td>${esc(bondReferenceConvention(row.price_basis))}</td><td>${esc(bondReferenceConvention(row.side))}</td></tr>`).join("")}</tbody></table></div></details>` : ""}
    <details class="bond-reference-method"${methodOpen ? " open" : ""}><summary>${esc(t("Source and conventions"))}</summary>
    ${data?.provider === "treasury_direct" ? `<p class="section-note">${esc(t("Treasury special-security reference/programme prices are not broker quotes. Programme purchase/redemption is not generic market bid/ask."))}</p>` : ""}
    ${data?.security ? `<p class="section-note">${esc(t("Current profile terms are shown alongside dated observations."))}</p>` : ""}
    <p class="section-note">${esc(t("Public TreasuryDirect coverage is limited to supported Treasury securities. Other U.S. bonds may require a configured bond provider."))}</p></details>
    ${source ? `<p><a href="${esc(source)}" target="_blank" rel="noopener noreferrer">${esc(t("Open source"))}</a></p>` : ""}`;
  const nextTable = content.querySelector(".bond-reference-table-wrap");
  if (nextTable) { nextTable.scrollTop = scroll.top; nextTable.scrollLeft = scroll.left; }
  if (focusSelector) (content.querySelector(focusSelector) || button).focus({ preventScroll: true });
}

async function loadBondReference(context, { refresh = true, dateTo = "" } = {}) {
  const target = context === "detail" ? state.securityDetail : state.priceFocus;
  if (!isBondReferenceTarget(target) || target.referenceLoading || !currentUser()) return;
  const owner = currentUser().id, token = {};
  target.referenceLoad = token;
  target.referenceLoading = true;
  target.referenceError = "";
  renderBondReference(context);
  const shown = target.market_data || (context === "detail" ? state.securityHistoryMeta?.market_data || target.item?.market_data : null);
  const params = new URLSearchParams({ identifier: bondReferenceIdentifier(target), kind: "bond", date_from: shown?.request?.date_from || state.securityChartStartDate || HISTORY_START_DATE, date_to: dateTo || shown?.request?.date_to || todayString(), refresh: String(refresh) });
  const controller = new AbortController(), timeout = setTimeout(() => controller.abort(), 30000);
  const isCurrent = () => (context === "detail" ? state.securityDetail : state.priceFocus) === target && target.referenceLoad === token && currentUser()?.id === owner;
  try {
    const data = await api(`/api/security/market-data?${params}`, { signal: controller.signal });
    if (!isCurrent()) return;
    const saved = target.market_data || (context === "detail" ? state.securityHistoryMeta?.market_data || target.item?.market_data : null);
    if (!data.security && !data.items?.length && saved?.security) {
      target.market_data = { ...saved, status: "stale", provider_errors: data.provider_errors || [] };
      target.referenceError = "provider_unavailable";
    } else target.market_data = data;
  } catch (error) {
    if (!isCurrent()) return;
    target.referenceError = error.name === "AbortError" ? "provider_timeout" : "provider_unavailable";
  } finally {
    clearTimeout(timeout);
    if (isCurrent()) {
      target.referenceLoading = false;
      if (context === "detail") renderSecurityDetail(); else renderBondReference(context);
    }
  }
}

function openPriceHistoryForSecurity(dataset, returnFocus = document.activeElement) {
  state.priceFocus = {
    symbol: cleanSecuritySymbol(dataset.priceHistorySymbol || dataset.securityDetailSymbol),
    stock_market: String(dataset.priceHistoryMarket || dataset.securityDetailMarketKey || "MANUAL").toUpperCase(),
    asset_class: dataset.priceHistoryAsset || dataset.securityDetailAsset || "EQUITY",
    currency: dataset.priceHistoryCurrency || dataset.securityDetailCurrency || "USD",
    location: dataset.priceHistoryLocation || dataset.securityDetailLocation || "USA",
  };
  openModal("pricesModal", returnFocus, { focusId: "pricesTitle" });
  const item = (state.allPortfolioItems || []).find((entry) => securityMatches(entry, state.priceFocus.symbol, state.priceFocus.stock_market));
  if (item) {
    state.priceFocus.secondary_symbol = item.holding?.secondary_symbol || "";
    state.priceFocus.asset_sub_class = item.holding?.asset_sub_class || "";
    if (item.market_data) state.priceFocus.market_data = item.market_data;
  }
  renderBondReference("prices");
  if (isBondReferenceTarget(state.priceFocus)) loadBondReference("prices", { refresh: false });
}

function securityMatches(item, symbol, market) {
  const h = item.holding || item;
  return cleanSecuritySymbol(h.symbol) === cleanSecuritySymbol(symbol)
    && String(holdingMarketKey(h)).toUpperCase() === String(market || "").toUpperCase();
}

function transactionMatchesSecurity(tx, detail) {
  return cleanSecuritySymbol(tx.symbol) === cleanSecuritySymbol(detail.symbol)
    && String(tx.stock_market || "").toUpperCase() === String(detail.market_key || detail.stock_market || "").toUpperCase();
}

function transactionMatchesPosition(tx, detail) {
  return transactionMatchesSecurity(tx, { symbol: detail.symbol, market_key: detail.market })
    && (!detail.accountId || String(tx.account_db_id || "") === String(detail.accountId));
}

function holdingTransactionActions(quantity) {
  const current = Number(quantity);
  if (!Number.isFinite(current)) return [];
  if (current > 0) return ["BUY", "SELL"];
  if (current < 0) return ["SHORT", "BUY"];
  return ["BUY"];
}

function holdingTransactionActionLabel(action, quantity) {
  return t(action === "BUY" ? (Number(quantity) < 0 ? "Buy to cover" : "Buy")
    : action === "SHORT" ? "Add short" : "Sell");
}

function holdingTransactionActionsHtml(holding) {
  if (!canWrite() || !holding.account_id) return "";
  const quantity = Number(holding.quantity);
  const average = quantity ? Math.abs(Number(holding.cost_basis || 0) / quantity) : 0;
  const attributes = {
    symbol: holding.symbol, market: holdingMarketKey(holding), accountId: holding.account_id,
    account: cleanSourceLabel(holding.account || ""), currency: holding.currency || state.baseCurrency,
    quantity, average, asset: holding.asset_class || "EQUITY", location: holding.country || holding.location || "",
  };
  const context = Object.entries(attributes).map(([key, value]) => {
    const name = key.replace(/[A-Z]/gu, (letter) => `-${letter.toLowerCase()}`);
    return `data-position-history-${name}="${esc(value)}"`;
  }).join(" ");
  return `<div class="row-actions holding-transaction-actions">${holdingTransactionActions(quantity).map((action) => {
    const label = holdingTransactionActionLabel(action, quantity);
    return `<button class="secondary compact-button" type="button" data-position-action="${action}" ${context} aria-label="${esc(`${label} · ${holding.symbol} · ${attributes.account}`)}">${esc(label)}</button>`;
  }).join("")}</div>`;
}

function positionTransactionDisplayAction(tx) {
  const importedAction = String(tx?.comments || "").match(/^Imported source (BUY|SELL|SHORT|ADD|REMOVE)\b/i)?.[1];
  return String(importedAction || tx?.action || "").toUpperCase();
}

function positionTransactionEditingRow() {
  return state.localTransactions.find((tx) => tx.id === state.editingPositionTransactionId) || null;
}

function positionTransactionAvailableQuantity(action = valueOf("positionTransactionAction")) {
  const detail = state.positionTransactionsDetail;
  if (!detail) return 0;
  if (positionTransactionEditingRow()) return Infinity;
  let current = Number(detail.quantity || 0);
  if (action === "SELL") return Math.max(0, current);
  if (action === "BUY" && current < 0) return Math.abs(current);
  return Infinity;
}

function syncPositionBondMaturity(reset = false) {
  const input = $("positionTransactionBondMaturityDate"), field = $("positionTransactionBondMaturityField"), detail = state.positionTransactionsDetail;
  if (!input || !field || !detail) return;
  const isBond = detail.assetClass === "BOND";
  field.hidden = !isBond;
  input.disabled = !isBond || !canWrite();
  if (reset) { input.dataset.maturityDirty = ""; input.setCustomValidity(""); }
  if (input.dataset.maturityDirty !== "true") setDateField("positionTransactionBondMaturityDate", detail.maturityDate || "");
}

function syncPositionTransactionLimit() {
  const input = $("positionTransactionQuantity");
  const limit = $("positionTransactionLimit");
  const detail = state.positionTransactionsDetail;
  if (!input || !limit || !detail) return;
  const action = valueOf("positionTransactionAction");
  const current = Number(detail.quantity || 0);
  const actionSelect = $("positionTransactionAction");
  const allowed = holdingTransactionActions(current);
  [...actionSelect.options].forEach((option) => {
    option.disabled = !state.editingPositionTransactionId && !allowed.includes(option.value);
    option.hidden = option.disabled;
    option.textContent = holdingTransactionActionLabel(option.value, current);
  });
  const available = positionTransactionAvailableQuantity(action);
  input.removeAttribute("max");
  if (Number.isFinite(available)) input.max = String(available);
  if (state.editingPositionTransactionId) {
    limit.textContent = t("The full transaction history will be checked");
  } else if (action === "SELL") {
    limit.textContent = available > 0 ? t("Available to sell: {quantity} units").replace("{quantity}", fmt(available, 4)) : t("No long units available to sell");
  } else if (action === "BUY" && current < 0) {
    limit.textContent = t("Short cover limit: {quantity} units").replace("{quantity}", fmt(available, 4));
  } else if (action === "SHORT" && current > 0 && !state.editingPositionTransactionId) {
    limit.textContent = t("Sell the long position before opening a short");
  } else {
    limit.textContent = t(current < 0 ? "{quantity} units short" : "{quantity} units held").replace("{quantity}", fmt(Math.abs(current), 4));
  }
  if ($("positionTransactionAction").disabled) limit.textContent = `${limit.textContent} · ${t("Imported action stays unchanged")}`;
  if (typeof syncPriceUnitHints === "function") syncPriceUnitHints();
  if (typeof syncPositionBondMaturity === "function") syncPositionBondMaturity();
}

function clearPositionTransactionForm(message = "") {
  state.editingPositionTransactionId = "";
  $("positionTransactionFormTitle").textContent = t("Add transaction");
  $("positionTransactionAction").disabled = false;
  $("positionTransactionAction").value = "BUY";
  $("positionTransactionQuantity").value = "";
  $("positionTransactionPrice").value = "";
  $("positionTransactionComments").value = "";
  setDateField("positionTransactionDate", todayString());
  if (typeof syncPositionBondMaturity === "function") syncPositionBondMaturity(true);
  $("savePositionTransaction").textContent = t("Save");
  $("cancelPositionTransactionEdit").hidden = true;
  $("positionTransactionStatus").textContent = t(message);
  syncPositionTransactionLimit();
}

function editPositionTransaction(transactionId) {
  const tx = state.localTransactions.find((item) => item.id === transactionId);
  if (!tx) return;
  state.editingPositionTransactionId = tx.id;
  const actualAction = String(tx.action || "").toUpperCase();
  const displayAction = positionTransactionDisplayAction(tx);
  $("positionTransactionFormTitle").textContent = t("Edit {action} transaction").replace("{action}", t({ BUY: "Buy", SELL: "Sell", SHORT: "Short", ADD: "Add", REMOVE: "Remove" }[displayAction] || displayAction).toLowerCase());
  $("positionTransactionAction").value = ["BUY", "SELL", "SHORT"].includes(displayAction) ? displayAction : "BUY";
  $("positionTransactionAction").disabled = !["BUY", "SELL", "SHORT"].includes(actualAction);
  $("positionTransactionQuantity").value = tx.quantity || "";
  $("positionTransactionPrice").value = tx.price_input ?? tx.price ?? "";
  setDateField("positionTransactionDate", tx.trade_date || "");
  if (state.positionTransactionsDetail && Object.hasOwn(tx, "maturity_date")) state.positionTransactionsDetail.maturityDate = tx.maturity_date || "";
  if (typeof syncPositionBondMaturity === "function") syncPositionBondMaturity(true);
  $("positionTransactionComments").value = tx.comments || "";
  $("savePositionTransaction").textContent = t("Update");
  $("cancelPositionTransactionEdit").hidden = false;
  $("positionTransactionStatus").textContent = t("Editing {action} from {date}").replace("{action}", t({ BUY: "Buy", SELL: "Sell", SHORT: "Short", ADD: "Add", REMOVE: "Remove" }[displayAction] || displayAction)).replace("{date}", formatDate(tx.trade_date));
  syncPositionTransactionLimit();
  $("positionTransactionQuantity").focus();
}

function validatePositionTransactionForm() {
  const action = valueOf("positionTransactionAction");
  const quantity = Number(valueOf("positionTransactionQuantity"));
  const price = Number(valueOf("positionTransactionPrice") || 0);
  const tradeDate = dateValue("positionTransactionDate");
  if (!Number.isFinite(quantity) || quantity <= 0) throw new Error("Units must be greater than zero");
  if (!Number.isFinite(price) || price < 0) throw new Error("Unit price cannot be negative");
  if (!tradeDate) throw new Error(`Date must use ${DATE_PLACEHOLDER}`);
  if (!state.editingPositionTransactionId && !holdingTransactionActions(state.positionTransactionsDetail?.quantity).includes(action)) {
    throw new Error(t("This action is unavailable for the current position"));
  }
  const available = positionTransactionAvailableQuantity(action);
  if (action === "SELL" && available <= 0) throw new Error("There are no long units available to sell");
  if (Number.isFinite(available) && quantity > available + 1e-9) {
    throw new Error(action === "SELL" ? `You can sell at most ${fmt(available, 4)} units` : `You can buy at most ${fmt(available, 4)} units to close this short`);
  }
  const current = Number(state.positionTransactionsDetail?.quantity || 0);
  if (action === "SHORT" && current > 0 && !state.editingPositionTransactionId) {
    throw new Error("Sell the long position before opening a short");
  }
  return { action, quantity, price, tradeDate };
}

function refreshPositionTransactionDetail(positionQuantity) {
  const detail = state.positionTransactionsDetail;
  if (!detail) return;
  const refreshed = state.items.find((item) => {
    const holding = item.holding || {};
    return securityMatches(item, detail.symbol, detail.market)
      && (!detail.accountId || String(holding.account_id || "") === String(detail.accountId));
  });
  const holding = refreshed?.holding || {};
  detail.quantity = Number(holding.quantity ?? positionQuantity ?? detail.quantity ?? 0);
  detail.average = Math.abs(Number(holding.quantity || 0)) > 0
    ? Math.abs(Number(holding.cost_basis || 0) / Number(holding.quantity || 0))
    : 0;
}

async function savePositionTransaction() {
  const detail = state.positionTransactionsDetail;
  if (!detail || !canWrite() || state.positionTransactionSaving) return;
  const values = validatePositionTransactionForm();
  const editing = positionTransactionEditingRow();
  const action = editing && !["BUY", "SELL", "SHORT"].includes(String(editing.action || "").toUpperCase())
    ? editing.action
    : values.action;
  const maturityDate = detail.assetClass === "BOND" && typeof bondMaturityDateInput === "function" ? bondMaturityDateInput("positionTransactionBondMaturityDate") : undefined;
  if (maturityDate === null) return;
  const payload = {
    maturity_date: maturityDate,
    account_db_id: detail.accountId,
    action,
    symbol: detail.symbol,
    stock_market: detail.market,
    asset_class: detail.assetClass || "EQUITY",
    quantity: values.quantity,
    price_input: values.price,
    trade_date: values.tradeDate,
    currency: detail.currency,
    location: detail.location || "",
    allow_manual: true,
    comments: valueOf("positionTransactionComments"),
  };
  state.positionTransactionSaving = true;
  $("savePositionTransaction").disabled = true;
  $("positionTransactionStatus").textContent = t(editing ? "Updating transaction…" : "Saving transaction…");
  const path = editing ? `/api/local/securities/${encodeURIComponent(editing.id)}` : "/api/local/securities";
  let result;
  try {
    result = await api(path, { method: editing ? "PUT" : "POST", body: JSON.stringify(payload) });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(t("Could not confirm the save. Check transaction history before trying again."));
    }
    throw error;
  } finally {
    state.positionTransactionSaving = false;
    $("savePositionTransaction").disabled = !canWrite();
  }
  state.localTransactions = [result, ...state.localTransactions.filter((tx) => tx.id !== result.id)];
  const message = t(editing ? "Transaction updated successfully." : "Transaction added successfully.")
    + (result.position_closed ? ` ${t("Position closed. No units remain.")}` : "");
  if (state.positionTransactionsDetail === detail) {
    if (maturityDate !== undefined) detail.maturityDate = maturityDate;
    detail.quantity = Number(result.position_quantity);
    clearPositionTransactionForm(message);
    renderPositionTransactionHistory();
  }
  // The saved transaction is already confirmed; analytics must not delay or undo its feedback.
  loadPortfolio().then(() => {
    if (!$("positionsModal")?.hidden) loadTradeHistory();
    if (state.positionTransactionsDetail !== detail) return;
    refreshPositionTransactionDetail(result.position_quantity);
    renderPositionTransactionHistory();
  }).catch(() => {
    if (state.positionTransactionsDetail !== detail) return;
    $("positionTransactionStatus").textContent = `${message} ${t("Dashboard refresh failed. Your transaction is saved; refresh the dashboard to update totals.")}`;
  });
}

function investmentJournalTrade(tx, fallbackAccountId = "") {
  const accountId = tx.account_db_id || tx.account_id || fallbackAccountId;
  return ["BUY", "SELL", "SHORT"].includes(tx.action) && (state.localAccounts || []).some((account) => account.id === accountId && account.type === "Investment");
}

function renderPositionTransactionHistory() {
  const detail = state.positionTransactionsDetail;
  if (!detail) return;
  const positionActions = new Set(["BUY", "SELL", "ADD", "REMOVE", "SHORT"]);
  const transactions = state.localTransactions
    .filter((tx) => positionActions.has(String(tx.action || "").toUpperCase()))
    .filter((tx) => transactionMatchesPosition(tx, detail))
    .sort((a, b) => String(b.trade_date || "").localeCompare(String(a.trade_date || ""))
      || String(b.created_at || "").localeCompare(String(a.created_at || "")));
  $("positionTransactionsTitle").textContent = t(`${detail.symbol} buy / sell history`);
  $("positionTransactionsSubtitle").textContent = [detail.account, `${fmt(detail.quantity, 3)} ${t("units")}`, detail.average ? `${t("Avg buy")} ${money(detail.average, detail.currency, 2)}` : ""].filter(Boolean).join(" · ");
  $("positionTransactionsRows").innerHTML = transactions.length ? transactions.map((tx) => {
    const displayAction = positionTransactionDisplayAction(tx);
    const sourceLabel = String(tx.source || "").toLowerCase().endsWith("_import") ? "Imported" : cleanSourceLabel(tx.source || "Manual");
    const amount = Math.abs(Number(tx.quantity || 0) * Number(tx.price || 0));
    const actionClass = ["BUY", "ADD"].includes(displayAction) ? "positive" : "negative";
    return `<tr>
      <td>${esc(formatDate(tx.trade_date))}</td>
      <td><span class="transaction-action ${actionClass}">${esc(t({ BUY: "Buy", SELL: "Sell", SHORT: "Short", ADD: "Add", REMOVE: "Remove" }[displayAction] || displayAction))}</span></td>
      <td>${fmt(tx.quantity, 4)}</td>
      <td>${money(tx.price, tx.currency || detail.currency, 4)}</td>
      <td>${money(amount, tx.currency || detail.currency, 2)}</td>
      <td>${esc(sourceLabel)}</td>
      <td>${esc(cleanSourceLabel(tx.comments || "")) || "—"}</td>
      <td><button class="secondary compact-button" type="button" data-edit-position-transaction="${esc(tx.id)}">Edit</button>${investmentJournalTrade(tx) ? ` <button class="secondary compact-button" type="button" data-trading-journal="${esc(tx.id)}">${esc(t("Journal"))}</button>` : ""}</td>
    </tr>`;
  }).join("") : '<tr><td colspan="8" class="empty-cell">No buy or sell transactions found for this position</td></tr>';
}

async function openPositionTransactionHistory(dataset, returnFocus) {
  const requestedAction = dataset.positionAction;
  if (requestedAction && (!canWrite() || !dataset.positionHistoryAccountId
    || !holdingTransactionActions(dataset.positionHistoryQuantity).includes(requestedAction))) return;
  state.positionTransactionsDetail = {
    symbol: cleanSecuritySymbol(dataset.positionHistorySymbol),
    market: String(dataset.positionHistoryMarket || "MANUAL").toUpperCase(),
    accountId: dataset.positionHistoryAccountId || "",
    account: cleanSourceLabel(dataset.positionHistoryAccount || ""),
    currency: dataset.positionHistoryCurrency || state.baseCurrency,
    quantity: Number(dataset.positionHistoryQuantity || 0),
    average: Number(dataset.positionHistoryAverage || 0),
    assetClass: dataset.positionHistoryAsset || "EQUITY",
    location: dataset.positionHistoryLocation || "",
  };
  const maturityHolding = (state.allPortfolioItems || state.items || []).find(item => transactionMatchesPosition({ account_db_id: item.holding?.account_id, symbol: item.holding?.symbol, stock_market: item.holding?.stock_market }, state.positionTransactionsDetail))?.holding;
  state.positionTransactionsDetail.maturityDate = maturityHolding?.maturity_date || "";
  const detail = state.positionTransactionsDetail;
  openModal("positionTransactionsModal", returnFocus);
  clearPositionTransactionForm();
  if (requestedAction) {
    $("positionTransactionAction").value = requestedAction;
    syncPositionTransactionLimit();
    $("positionTransactionQuantity").focus();
  }
  $("positionTransactionsRows").innerHTML = '<tr><td colspan="8" class="empty-cell">Loading transaction history…</td></tr>';
  const data = await api("/api/local/securities");
  if (state.positionTransactionsDetail !== detail) return;
  state.localTransactions = data.items || [];
  const maturityRow = state.localTransactions.find(tx => transactionMatchesPosition(tx, state.positionTransactionsDetail));
  if (maturityRow && Object.hasOwn(maturityRow, "maturity_date")) state.positionTransactionsDetail.maturityDate = maturityRow.maturity_date || "";
  if (typeof syncPositionBondMaturity === "function") syncPositionBondMaturity();
  renderPositionTransactionHistory();
}

function priceMatchesSecurity(price, detail) {
  return [detail.symbol, detail.secondary_symbol].some((symbol) => cleanSecuritySymbol(price.symbol) === cleanSecuritySymbol(symbol))
    && String(price.stock_market || "").toUpperCase() === String(detail.market_key || detail.stock_market || "").toUpperCase();
}

async function openSecurityDetail(dataset, returnFocus = document.activeElement) {
  const symbol = cleanSecuritySymbol(dataset.securityDetailSymbol);
  const marketKey = String(dataset.securityDetailMarketKey || "MANUAL").toUpperCase();
  const item = (state.allPortfolioItems || state.items).find((candidate) => securityMatches(candidate, symbol, marketKey));
  const h = item?.holding || {};
  state.securityDetail = {
    item,
    symbol,
    secondary_symbol: h.secondary_symbol || "",
    market_key: marketKey,
    stock_market: dataset.securityDetailStockMarket || stockMarketDisplay(h, marketKey, item?.exchange),
    data_provider: dataset.securityDetailProvider || dataProviderDisplay(item || {}, h, marketKey),
    valuation_provider: dataProviderDisplay({ ...(item || {}), market_data: null }, h, marketKey),
    asset_class: dataset.securityDetailAsset || h.asset_class || "EQUITY",
    asset_sub_class: h.asset_sub_class || "",
    currency: dataset.securityDetailCurrency || h.currency || "USD",
    location: dataset.securityDetailLocation || h.country || h.location || "USA",
    name: dataset.securityDetailName || h.name || symbol,
  };
  state.securityHistory = [];
  state.securityHistoryMeta = {};
  state.securityDetailLoad = null;
  state.securityChartStartDate = clampedHistoryDate(state.securityChartStartDate);
  resetSecurityChartZoom({ render: false });
  setDateField("securityChartStartDate", state.securityChartStartDate);
  setDateField("detailPriceDate", todayString());
  $("detailPriceInput").value = "";
  $("detailPriceComments").value = "";
  openModal("securityDetailModal", returnFocus);
  if (typeof openSecurityCreditRatings === "function") openSecurityCreditRatings(state.securityDetail);
  if (typeof openSovereignCreditRatings === "function") openSovereignCreditRatings(state.securityDetail);
  await loadSecurityDetail();
}

async function loadSecurityDetail() {
  const detail = state.securityDetail;
  if (!detail) return;
  delete detail.market_data;
  detail.referenceLoad = null;
  detail.referenceLoading = false;
  detail.referenceError = "";
  const params = new URLSearchParams({
    symbol: detail.symbol,
    stock_market: detail.market_key,
    period: state.securityChartPeriod || "1y",
  });
  if (state.securityChartLevelPeriods?.length) params.set("level_periods", state.securityChartLevelPeriods.join(","));
  if (state.securityChartStartDate) params.set("date_from", state.securityChartStartDate);
  const load = { history: "loading", transactions: "loading", prices: "loading" };
  state.securityDetailLoad = load;
  const isCurrent = () => state.securityDetail === detail && state.securityDetailLoad === load;
  const fetchPart = async (part, path, apply) => {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 30000);
    try {
      const data = await api(path, { signal: controller.signal });
      if (!isCurrent()) return;
      apply(data);
      load[part] = "ready";
    } catch {
      if (!isCurrent()) return;
      load[part] = "error";
    } finally {
      clearTimeout(timeout);
      if (isCurrent()) renderSecurityDetail();
    }
  };
  renderSecurityDetail();
  await Promise.all([
    fetchPart("transactions", "/api/local/securities", (data) => { state.localTransactions = data.items || []; }),
    fetchPart("prices", "/api/local/prices", (data) => { state.localPrices = data.items || []; }),
    fetchPart("history", `/api/security/history?${params}`, (data) => {
      state.securityHistoryMeta = data;
      if (data.state === "error" || (!data.points?.length && Object.values(data.status || {}).some((status) => /^error\b/i.test(String(status))))) {
        throw new Error("Price history unavailable");
      }
      state.securityHistory = data.points || [];
    }),
  ]);
}

function securityTransactionCommentText(tx) {
  const text = String(tx.comments || "").trim();
  // Keep audit/source keys in the ledger; show people a readable source description.
  const generatedComments = [
    [/^Dividend event\s+dividend:[^\s·;|]+/iu, "Automatic dividend"],
    [/^Imported source\s+(?:BUY|SELL|SHORT|ADD|REMOVE|DIVIDEND|INTEREST|FEE|order|profile)\b/iu, "Imported transaction"],
    [/^Imported quantity\s+[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?\b/iu, "Imported holding"],
    [/^Employee stock option exercise\b/iu, "Option exercise"],
    [/^Shares acquired by exercising employee stock options\b/iu, "Shares acquired by exercising employee stock options"],
    [/^Shares acquired from employee stock options\b/iu, "Shares acquired from employee stock options"],
  ];
  for (const [pattern, label] of generatedComments) {
    const match = text.match(pattern);
    if (!match) continue;
    const note = text.slice(match[0].length).replace(/^\s*(?:[·;|]\s*)?/u, "").trim();
    return [t(label), note].filter(Boolean).join(" · ");
  }
  return text;
}

function renderSecurityDetail() {
  const detail = state.securityDetail;
  if (!detail) return;
  const h = detail.item?.holding || {};
  const load = state.securityDetailLoad || {};
  const bondReference = isBondReferenceTarget(detail);
  const manualRegistration = bondReference && String(detail.market_key || "").toUpperCase() === "MANUAL";
  const referenceData = detail.market_data || state.securityHistoryMeta?.market_data || detail.item?.market_data;
  $("securityDetailTitle").textContent = t(`${detail.symbol}${detail.secondary_symbol ? ` · ${detail.secondary_symbol}` : ""} overview`);
  $("securityDetailOverview").innerHTML = [
    ["Name", h.name || detail.name || detail.symbol],
    ...(detail.secondary_symbol ? [["Secondary symbol", detail.secondary_symbol, "Optional alternate ticker used for market-data lookup."]] : []),
    [manualRegistration ? "Instrument registration" : "Stock market", manualRegistration ? t("Manual registration") : detail.stock_market, manualRegistration ? "Manual describes instrument registration, not whether API reference data is available." : "The exchange/market where the security trades. This is not the API provider."],
    ...(bondReference ? [["Valuation price source", detail.valuation_provider || detail.data_provider, "Source of the prices currently used for the holding's value."], ["API reference source", referenceData?.security ? bondReferenceProvider(referenceData.provider) : t("Not available"), "API reference data does not change the holding's valuation."]]
      : [["Data provider", detail.data_provider, "Where the market data was read from."]]),
    ["Type", optionLabel(h.asset_class || detail.asset_class)],
    ["Currency", currencyDisplayLabel(h.currency || detail.currency)],
    ["Quantity", fmt(h.quantity || 0, 4)],
    ["Market value", h.market_value === null ? t("Not available") : money(h.market_value || 0, h.currency || detail.currency)],
    ["Cost basis", money(h.cost_basis || 0, h.currency || detail.currency)],
    ["Average buy price", Math.abs(Number(h.quantity || 0)) ? money(Math.abs(Number(h.cost_basis || 0) / Number(h.quantity || 0)), h.currency || detail.currency, 2) : t("Not available")],
    ["Holding profit (open)", h.unrealized_profit === null ? t("Not available") : signedMoney(h.unrealized_profit || 0, h.currency || detail.currency), "Profit/loss on the quantity still held. It changes with the current price."],
    ["Closed profit", signedMoney(h.realized_profit || 0, h.currency || detail.currency), "Profit/loss already recorded by sell, cover, dividend, interest, or fee transactions."],
    ["Account", cleanSourceLabel(h.account || "")],
  ].map(([label, value, title]) => `<div class="security-kpi" title="${esc(optionLabel(title || ""))}"><span>${esc(optionLabel(label))}</span><b>${esc(value || "∅")}</b></div>`).join("");
  const txs = state.localTransactions.filter((tx) => transactionMatchesSecurity(tx, detail));
  $("securityDetailTransactions").innerHTML = txs.length ? txs.map((tx) => {
    const action = { ADD: "Add security", REMOVE: "Remove security" }[tx.action];
    const actionLabel = action ? t(action) : tradeHistoryActionLabel(tx.action);
    const cash = transactionCashImpact(tx);
    const note = securityTransactionCommentText(tx);
    const metadata = [cash ? `${t("Cash")} ${signedMoney(cash, tx.currency)}` : t("No cash movement"),
      cleanSourceLabel(tx.management_company || ""), cleanSourceLabel(tx.account_id || ""), note].filter(Boolean);
    return `
    <div class="stack-item management-item">
      <b>${esc(actionLabel)} <bdi>${fmt(tx.quantity, 4)}</bdi></b>
      <span>${esc(formatDate(tx.trade_date))} · ${esc(t("Entered price"))} <bdi>${fmt(tx.price_input, 4)}</bdi> · <bdi>${esc(currencyDisplayLabel(tx.currency))} ${fmt(tx.price, 4)}</bdi></span>
      <button class="secondary compact-button" type="button" data-edit-security="${esc(tx.id)}">${esc(t("Edit"))}</button>
      <button class="secondary compact-button" type="button" data-delete-security="${esc(tx.id)}">${esc(t("Delete"))}</button>
      <div class="sub">${metadata.map((value) => `<bdi>${esc(value)}</bdi>`).join(" · ")}</div>
    </div>
  `;
  }).join("") : `<div class="empty">${esc(t(load.transactions === "loading" ? "Loading transaction history…"
    : load.transactions === "error" ? "Could not load transaction history." : "No transactions for this security"))}</div>`;
  const prices = state.localPrices.filter((price) => priceMatchesSecurity(price, detail));
  $("securityDetailPrices").innerHTML = prices.length ? prices.map((price) => `
    <div class="stack-item management-item">
      <b>${esc(formatDate(price.price_date))}</b>
      <span>${fmt(price.price_input, 4)} · ${esc(currencyDisplayLabel(price.currency))} ${fmt(price.price, 4)}</span>
      <button class="secondary compact-button" type="button" data-delete-price="${esc(price.id)}">${esc(t("Remove"))}</button>
      <div class="sub">${esc(optionLabel(price.asset_class))} · ${esc(countryDisplayLabel(price.location))}${price.comments ? ` · ${esc(priceEvidenceText(price))}` : ""}</div>
    </div>
  `).join("") : `<div class="empty">${esc(t(load.prices === "loading" ? "Loading price history"
    : load.prices === "error" ? "Could not load saved prices." : "No saved price history for this security"))}</div>`;
  renderSecurityTechnicalSignal();
  renderSecurityChart();
  renderBondReference("detail");
  if (typeof renderSecurityCreditRatings === "function") renderSecurityCreditRatings();
  if (typeof renderSovereignCreditRatings === "function") renderSovereignCreditRatings();
  if ($("securityLocalPriceScope")) $("securityLocalPriceScope").hidden = !bondReference;
  if ($("securityChartTitle")) $("securityChartTitle").textContent = t(bondReference ? "Local valuation price history" : "Price chart");
  const failed = Object.values(load).includes("error");
  const message = load.history === "loading" ? "Loading price history"
    : load.history === "error" ? "Could not load price history. Retry to load the chart."
    : failed ? "Some transaction or saved-price details could not be loaded. Retry to load them." : "";
  if ($("securityChartStatus")) $("securityChartStatus").textContent = t(message);
  if ($("retrySecurityHistory")) {
    $("retrySecurityHistory").hidden = !failed;
    $("retrySecurityHistory").disabled = load.history === "loading";
  }
}

function renderSecurityTechnicalSignal() {
  const frame = $("securityTechnicalSignal");
  if (!frame) return;
  if (["loading", "error"].includes(state.securityDetailLoad?.history)) {
    frame.innerHTML = `<p>${esc(t(state.securityDetailLoad.history === "loading" ? "Loading price history" : "Price history could not be updated"))}</p>`;
    return;
  }
  const signal = state.securityHistoryMeta?.technical_signals?.confirmed_breakout || {};
  const missing = signal.state !== "ok";
  const triggered = signal.state === "ok" && signal.triggered === true;
  const title = missing ? "Signal unavailable" : triggered ? "Confirmed breakout" : "Breakout watch";
  const summary = missing
    ? "More price or volume history is required."
    : triggered
      ? "The resistance breakout has both volume and MA30 confirmation."
      : "Confirmation is incomplete; review the conditions below.";
  const fallbackLabels = {
    resistance_breakout: "Price crossed above 1Y resistance",
    relative_volume: "Volume is at least 1.5× its 20D average",
    above_ma30: "Price is above MA30",
    rising_ma30: "MA30 is rising",
  };
  const conditionDetail = (key, condition) => {
    if (key === "resistance_breakout") {
      return condition.resistance == null ? "Not available" : `Previous ${fmt(condition.previous_price, 4)} · resistance ${fmt(condition.resistance, 4)} · latest ${fmt(condition.current_price, 4)}`;
    }
    if (key === "relative_volume") {
      return condition.value == null ? "Not available" : `${fmt(condition.value, 2)}× · required ${fmt(condition.minimum, 2)}×`;
    }
    if (key === "above_ma30") {
      return condition.ma30 == null ? "Not available" : `Price ${fmt(condition.current_price, 4)} · MA30 ${fmt(condition.ma30, 4)}`;
    }
    return condition.slope_percent == null ? "Not available" : `Slope ${condition.slope_percent >= 0 ? "+" : ""}${fmt(condition.slope_percent, 3)}%`;
  };
  const conditions = Object.entries(signal.conditions || {}).map(([key, condition]) => {
    const status = condition.met === true ? "met" : condition.met === false ? "unmet" : "unavailable";
    const icon = condition.met === true ? "✓" : condition.met === false ? "×" : "–";
    return `
      <div class="technical-signal-condition ${status}">
        <span class="technical-condition-icon" aria-hidden="true">${icon}</span>
        <span><b>${esc(condition.label || fallbackLabels[key] || key)}</b><small>${esc(conditionDetail(key, condition))}</small></span>
      </div>
    `;
  }).join("");
  const score = Number.isFinite(Number(signal.score_total))
    ? `${Number(signal.score_met || 0)} / ${Number(signal.score_total)} conditions`
    : "Waiting for data";
  frame.className = `technical-signal ${missing ? "missing" : triggered ? "confirmed" : "watch"}`;
  frame.innerHTML = `
    <div class="technical-signal-head">
      <div><span class="technical-signal-kicker">Technical signal</span><h3>${esc(title)}</h3><p>${esc(summary)}</p></div>
      <span class="technical-signal-score">${esc(score)}</span>
    </div>
    <div class="technical-signal-conditions">${conditions}</div>
    <p class="technical-signal-disclaimer">Research indicator · not investment advice</p>
  `;
}

function securityChartPoints() {
  return (state.securityHistory || [])
    .map((point) => {
      const close = Number(point.adjusted_close || point.close || point.price || 0);
      return {
        date: point.date,
        price: close,
        open: Number(point.open || close),
        high: Number(point.high || close),
        low: Number(point.low || close),
        close: Number(point.close || close),
        adjustedClose: close,
        volume: Number(point.volume || 0),
      };
    })
    .filter((point) => point.date && Number.isFinite(point.price) && point.price > 0);
}

function securityChartZoomWindow(pointCount) {
  const full = { start: 0, end: Math.max(0, pointCount - 1), isFull: true };
  if (pointCount <= 1 || !state.securityChartZoom) return full;
  let start = Math.max(0, Math.min(pointCount - 1, Math.floor(Number(state.securityChartZoom.start) || 0)));
  let end = Math.max(start, Math.min(pointCount - 1, Math.floor(Number(state.securityChartZoom.end) || pointCount - 1)));
  const minVisible = Math.min(SECURITY_CHART_MIN_VISIBLE_POINTS, pointCount);
  if (end - start + 1 < minVisible) {
    end = Math.min(pointCount - 1, start + minVisible - 1);
    start = Math.max(0, end - minVisible + 1);
  }
  if (start === 0 && end === pointCount - 1) {
    state.securityChartZoom = null;
    return full;
  }
  state.securityChartZoom = { start, end };
  return { start, end, isFull: false };
}

function focusSecurityChart() {
  $("securityDetailChart")?.querySelector("svg")?.focus({ preventScroll: true });
}

function setSecurityChartZoom(start, end, pointCount = securityChartPoints().length, { focusChart = false } = {}) {
  if (!pointCount) return;
  const minVisible = Math.min(SECURITY_CHART_MIN_VISIBLE_POINTS, pointCount);
  let nextStart = Math.max(0, Math.min(pointCount - 1, Math.round(start)));
  let nextEnd = Math.max(nextStart, Math.min(pointCount - 1, Math.round(end)));
  if (nextEnd - nextStart + 1 < minVisible) {
    const center = (nextStart + nextEnd) / 2;
    nextStart = Math.round(center - (minVisible - 1) / 2);
    nextEnd = nextStart + minVisible - 1;
  }
  if (nextStart < 0) {
    nextEnd -= nextStart;
    nextStart = 0;
  }
  if (nextEnd >= pointCount) {
    nextStart -= nextEnd - pointCount + 1;
    nextEnd = pointCount - 1;
  }
  nextStart = Math.max(0, nextStart);
  state.securityChartZoom = nextStart === 0 && nextEnd === pointCount - 1 ? null : { start: nextStart, end: nextEnd };
  renderSecurityChart();
  if (focusChart) focusSecurityChart();
}

function zoomSecurityChart(factor, anchor = 0.5, { focusChart = false } = {}) {
  const pointCount = securityChartPoints().length;
  if (!pointCount) return;
  const window = securityChartZoomWindow(pointCount);
  const currentSpan = window.end - window.start + 1;
  const minVisible = Math.min(SECURITY_CHART_MIN_VISIBLE_POINTS, pointCount);
  const nextSpan = Math.max(minVisible, Math.min(pointCount, Math.round(currentSpan * factor)));
  const safeAnchor = Math.max(0, Math.min(1, anchor));
  const anchorIndex = window.start + safeAnchor * Math.max(currentSpan - 1, 0);
  const nextStart = Math.round(anchorIndex - safeAnchor * Math.max(nextSpan - 1, 0));
  setSecurityChartZoom(nextStart, nextStart + nextSpan - 1, pointCount, { focusChart });
}

function panSecurityChart(direction, { focusChart = false } = {}) {
  const pointCount = securityChartPoints().length;
  const window = securityChartZoomWindow(pointCount);
  if (!pointCount || window.isFull) return;
  const span = window.end - window.start + 1;
  const shift = Math.max(1, Math.round(span * 0.2)) * direction;
  let start = window.start + shift;
  let end = window.end + shift;
  if (start < 0) {
    end -= start;
    start = 0;
  }
  if (end >= pointCount) {
    start -= end - pointCount + 1;
    end = pointCount - 1;
  }
  setSecurityChartZoom(start, end, pointCount, { focusChart });
}

function resetSecurityChartZoom({ render = true, focusChart = false } = {}) {
  state.securityChartZoom = null;
  if (render) renderSecurityChart();
  if (render && focusChart) focusSecurityChart();
}

function renderSecurityChartZoomControls(allPoints, window) {
  const count = allPoints.length;
  const span = count ? window.end - window.start + 1 : 0;
  const status = $("securityChartZoomStatus");
  if (status) {
    if (!count) status.textContent = state.language === "he" ? "אין נתונים להצגה" : "No data to display";
    else if (window.isFull) status.textContent = state.language === "he" ? `כל הטווח · ${count} נקודות` : `Full range · ${count} points`;
    else status.textContent = `${formatDate(allPoints[window.start].date)} – ${formatDate(allPoints[window.end].date)} · ${span} / ${count} ${state.language === "he" ? "נקודות" : "points"}`;
  }
  document.querySelectorAll("[data-security-chart-zoom]").forEach((button) => {
    const action = button.dataset.securityChartZoom;
    button.disabled = !count
      || (action === "in" && span <= Math.min(SECURITY_CHART_MIN_VISIBLE_POINTS, count))
      || (["out", "reset"].includes(action) && window.isFull)
      || (action === "earlier" && (window.isFull || window.start === 0))
      || (action === "later" && (window.isFull || window.end === count - 1));
  });
}

function renderSecurityChart() {
  document.querySelectorAll("[data-security-chart-period]").forEach((button) => {
    button.classList.toggle("active", button.dataset.securityChartPeriod === state.securityChartPeriod);
  });
  document.querySelectorAll("[data-security-chart-mode]").forEach((button) => {
    button.classList.toggle("active", button.dataset.securityChartMode === state.securityChartMode);
  });
  document.querySelectorAll(".security-sr-toggle").forEach((input) => {
    input.checked = (state.securityChartLevelPeriods || []).includes(input.value);
  });
  document.querySelectorAll(".security-ma-toggle").forEach((input) => {
    input.checked = state.securityChartMaWindows.includes(input.value);
  });
  setDateField("securityChartStartDate", clampedHistoryDate(state.securityChartStartDate));
  const frame = $("securityDetailChart");
  frame.setAttribute?.("aria-busy", String(state.securityDetailLoad?.history === "loading"));
  const allPoints = securityChartPoints();
  const zoomWindow = securityChartZoomWindow(allPoints.length);
  renderSecurityChartZoomControls(allPoints, zoomWindow);
  const points = allPoints.slice(zoomWindow.start, zoomWindow.end + 1);
  if (!allPoints.length) {
    const message = state.securityDetailLoad?.history === "loading" ? "Loading price history"
      : state.securityDetailLoad?.history === "error" ? "Could not load price history. Retry to load the chart." : "No price history for this period";
    frame.innerHTML = `<div class="empty" role="status">${esc(t(message))}</div>`;
    return;
  }
  const meta = state.securityHistoryMeta || {};
  const showCandles = state.securityChartMode === "candles" && meta.has_candles;
  const hasVolume = points.some((point) => point.volume > 0);
  const width = 820;
  const height = hasVolume ? 340 : 270;
  const padTop = 24;
  const padRight = 36;
  const padBottom = 36;
  const padLeft = 58;
  const volumeGap = hasVolume ? 20 : 0;
  const volumeHeight = hasVolume ? 58 : 0;
  const plotWidth = width - padLeft - padRight;
  const plotHeight = height - padTop - padBottom - volumeGap - volumeHeight;
  const selectedMaWindows = state.securityChartMaWindows || [];
  const maSeries = Object.fromEntries(selectedMaWindows.map((window) => [window, movingAverageSeries(allPoints, Number(window))
    .filter((point) => point.index >= zoomWindow.start && point.index <= zoomWindow.end)
    .map((point) => ({ ...point, index: point.index - zoomWindow.start }))]));
  const selectedLevelPeriods = state.securityChartLevelPeriods || [];
  const chartLevels = selectedLevelPeriods.flatMap((period) => supportResistanceChartLevels(meta.support_resistance || {}, period, points));
  const levelPrices = chartLevels.map((level) => level.price).filter(Number.isFinite);
  const priceValues = points.flatMap((point) => [point.high, point.low, point.price])
    .concat(Object.values(maSeries).flat().map((point) => point.value))
    .concat(levelPrices);
  const min = Math.min(...priceValues);
  const max = Math.max(...priceValues);
  const span = max - min || 1;
  const mid = min + span / 2;
  const x = (index) => padLeft + (index / Math.max(points.length - 1, 1)) * plotWidth;
  const y = (price) => padTop + ((max - price) / span) * plotHeight;
  const d = points.map((point, index) => `${index ? "L" : "M"} ${x(index).toFixed(1)} ${y(point.price).toFixed(1)}`).join(" ");
  const first = points[0];
  const middle = points[Math.floor((points.length - 1) / 2)];
  const middleX = x(Math.floor((points.length - 1) / 2));
  const last = points.at(-1);
  const change = last.price - first.price;
  const changePct = first.price ? (change / Math.abs(first.price)) * 100 : 0;
  const cls = change > 0 ? "positive" : change < 0 ? "negative" : "neutral";
  const lastX = x(points.length - 1);
  const lastY = y(last.price);
  const calloutWidth = 108;
  const calloutHeight = 36;
  const calloutX = Math.max(padLeft + 4, Math.min(width - padRight - calloutWidth, lastX - calloutWidth - 10));
  const calloutY = lastY < height / 2
    ? Math.min(height - padBottom - calloutHeight - 4, lastY + 18)
    : Math.max(padTop + 4, lastY - calloutHeight - 18);
  const calloutTextColor = change > 0 ? "#45e38a" : change < 0 ? "#ff5b73" : "#58a6ff";
  const candleWidth = Math.max(3, Math.min(11, plotWidth / Math.max(points.length, 1) * 0.62));
  const volumeBase = height - padBottom;
  const volumeTop = volumeBase - volumeHeight;
  const maxVolume = Math.max(...points.map((point) => point.volume), 1);
  const maColors = { 7: "#ffae18", 10: "#9b4dff", 15: "#5f67ff", 30: "#f7f9ff" };
  const maPaths = Object.entries(maSeries)
    .filter(([, series]) => series.length)
    .map(([window, series]) => {
      const path = series.map((point, index) => `${index ? "L" : "M"} ${x(point.index).toFixed(1)} ${y(point.value).toFixed(1)}`).join(" ");
      return `<path d="${path}" fill="none" stroke="${maColors[window] || "#aab4cf"}" stroke-width="1.8" opacity="0.9" />`;
    }).join("");
  const levelMarkers = chartLevels.map((level, index) => {
    const px = x(level.index);
    const py = y(level.price);
    const markerX = Math.max(padLeft + 2, Math.min(width - padRight - 48, px + (level.kind === "support" ? 7 : -42)));
    const markerY = Math.max(padTop + 2, Math.min(padTop + plotHeight - 14, py - 7 + (index % 3) * 13));
    const color = level.kind === "support" ? "#2dde98" : "#ff5b73";
    return `
      <g>
        <title>${esc(level.label)} ${esc(t(level.kind === "support" ? "Support" : "Resistance"))} ${esc(fmt(level.price, 4))}</title>
        <rect x="${markerX.toFixed(1)}" y="${markerY.toFixed(1)}" width="9" height="9" rx="1.5" fill="${color}" />
        <text x="${(markerX + 13).toFixed(1)}" y="${(markerY + 8.5).toFixed(1)}" fill="${color}" font-size="11" font-weight="900">${esc(level.label)}</text>
      </g>
    `;
  }).join("");
  const candles = points.map((point, index) => {
    const px = x(index);
    const up = point.close >= point.open;
    const color = up ? "#2dde98" : "#ff5b73";
    const bodyTop = Math.min(y(point.open), y(point.close));
    const bodyHeight = Math.max(Math.abs(y(point.close) - y(point.open)), 2);
    return `
      <line x1="${px.toFixed(1)}" y1="${y(point.high).toFixed(1)}" x2="${px.toFixed(1)}" y2="${y(point.low).toFixed(1)}" stroke="${color}" stroke-width="1.4" />
      <rect x="${(px - candleWidth / 2).toFixed(1)}" y="${bodyTop.toFixed(1)}" width="${candleWidth.toFixed(1)}" height="${bodyHeight.toFixed(1)}" rx="1.5" fill="${up ? "rgba(45,222,152,0.34)" : "rgba(255,91,115,0.34)"}" stroke="${color}" stroke-width="1" />
    `;
  }).join("");
  const volumeBars = hasVolume ? points.map((point, index) => {
    const px = x(index);
    const previous = points[index - 1] || point;
    const up = point.close >= previous.close;
    const barHeight = Math.max(1, (point.volume / maxVolume) * volumeHeight);
    const barWidth = Math.max(2, Math.min(9, plotWidth / Math.max(points.length, 1) * 0.72));
    return `<rect x="${(px - barWidth / 2).toFixed(1)}" y="${(volumeBase - barHeight).toFixed(1)}" width="${barWidth.toFixed(1)}" height="${barHeight.toFixed(1)}" rx="1.5" fill="${up ? "#2dde98" : "#ff5b73"}" opacity="0.72" />`;
  }).join("") : "";
  const legend = [
    showCandles ? `<span><i style="background:#2dde98"></i>${esc(t("Up candle"))}</span><span><i style="background:#ff5b73"></i>${esc(t("Down candle"))}</span>` : `<span><i style="background:#21a7ff"></i>${esc(t("Adjusted close"))}</span>`,
    ...selectedMaWindows.map((window) => `<span><i style="background:${maColors[window] || "#aab4cf"}"></i>MA ${esc(window)}</span>`),
    ...selectedLevelPeriods.flatMap((period) => [
      `<span><i style="background:#2dde98"></i>${esc(levelPeriodLabel(period))} ${esc(t("Support"))}</span>`,
      `<span><i style="background:#ff5b73"></i>${esc(levelPeriodLabel(period))} ${esc(t("Resistance"))}</span>`,
    ]),
    hasVolume ? `<span><i style="background:#2dde98"></i>${esc(t("Volume up"))}</span><span><i style="background:#ff5b73"></i>${esc(t("Volume down"))}</span>` : "",
  ].filter(Boolean).join("");
  const volumeText = hasVolume
    ? `${t("Volume")} ${fmt(meta.volume?.latest || last.volume, 0)} · ${t("Avg 20D")} ${meta.volume?.average_20d ? fmt(meta.volume.average_20d, 0) : t("N/A")} · ${t("Avg 90D")} ${meta.volume?.average_90d ? fmt(meta.volume.average_90d, 0) : t("N/A")}`
    : t("No volume data from provider for this period");
  const pointCountText = `${fmt(points.length, 0)}${zoomWindow.isFull ? "" : ` ${t("of")} ${fmt(allPoints.length, 0)}`} ${t(points.length === 1 ? "price point" : "price points")}`;
  const chartNotice = state.securityChartMode === "candles" && !meta.has_candles ? `<div class="chart-notice">${esc(t("Candles need OHLC data. Showing line chart for this source."))}</div>` : "";
  frame.innerHTML = `
    ${chartNotice}
    <svg viewBox="0 0 ${width} ${height}" role="img" tabindex="0" aria-label="${esc(t("Interactive security price history. Drag horizontally to zoom."))}">
      ${[max, mid, min].map((value) => `<line x1="${padLeft}" y1="${y(value).toFixed(1)}" x2="${width - padRight}" y2="${y(value).toFixed(1)}" stroke="#1e2835" stroke-dasharray="5 7" />`).join("")}
      <line x1="${padLeft}" y1="${padTop}" x2="${padLeft}" y2="${height - padBottom}" stroke="#344052" />
      <line x1="${padLeft}" y1="${(padTop + plotHeight).toFixed(1)}" x2="${width - padRight}" y2="${(padTop + plotHeight).toFixed(1)}" stroke="#344052" />
      ${hasVolume ? `<line x1="${padLeft}" y1="${volumeTop.toFixed(1)}" x2="${width - padRight}" y2="${volumeTop.toFixed(1)}" stroke="#26303d" stroke-dasharray="5 7" /><line x1="${padLeft}" y1="${volumeBase.toFixed(1)}" x2="${width - padRight}" y2="${volumeBase.toFixed(1)}" stroke="#344052" />${volumeBars}<text x="${padLeft}" y="${(volumeTop - 6).toFixed(1)}" fill="#9cacc2" font-size="11" font-weight="800">${esc(t("Volume"))}</text>` : ""}
      <line x1="${middleX.toFixed(1)}" y1="${height - padBottom}" x2="${middleX.toFixed(1)}" y2="${(height - padBottom + 5).toFixed(1)}" stroke="#344052" />
      ${[max, mid, min].map((value) => `<text x="${padLeft - 8}" y="${(y(value) + 4).toFixed(1)}" fill="#9cacc2" font-size="11" font-weight="700" text-anchor="end">${esc(fmt(value, 4))}</text>`).join("")}
      ${showCandles ? candles : `<path d="${d}" fill="none" stroke="#21a7ff" stroke-width="3" />`}
      ${maPaths}
      ${levelMarkers}
      <g data-security-hover-marker hidden>
        <line data-security-hover-line x1="${padLeft}" y1="${padTop}" x2="${padLeft}" y2="${height - padBottom}" stroke="#8fb7e8" stroke-width="1" stroke-dasharray="4 5" opacity="0.75" />
        <circle data-security-hover-point cx="${padLeft}" cy="${height - padBottom}" r="4.5" fill="#f7f9ff" stroke="#21a7ff" stroke-width="2" />
      </g>
      <rect data-security-zoom-selection x="${padLeft}" y="${padTop}" width="0" height="${height - padTop - padBottom}" rx="3" fill="rgba(33,167,255,0.18)" stroke="#58a6ff" stroke-width="1.5" stroke-dasharray="5 4" pointer-events="none" hidden />
      <circle cx="${lastX.toFixed(1)}" cy="${lastY.toFixed(1)}" r="4" fill="#ffb21a" />
      <rect x="${calloutX.toFixed(1)}" y="${calloutY.toFixed(1)}" width="${calloutWidth}" height="${calloutHeight}" rx="7" fill="#0b1018" stroke="#2d3543" opacity="0.96" />
      <text x="${(calloutX + calloutWidth - 9).toFixed(1)}" y="${(calloutY + 15).toFixed(1)}" fill="#dce7ff" font-size="13" font-weight="800" text-anchor="end">${esc(fmt(last.price, 4))}</text>
      <text x="${(calloutX + calloutWidth - 9).toFixed(1)}" y="${(calloutY + 30).toFixed(1)}" fill="${calloutTextColor}" font-size="11" font-weight="800" text-anchor="end">${esc(signedMoney(change, state.securityDetail?.currency || "USD"))} · ${esc(changePct.toFixed(2))}%</text>
      <text x="${padLeft}" y="${height - 10}" fill="#9cacc2" font-size="11" font-weight="700">${esc(formatDate(first.date))}</text>
      <text x="${middleX.toFixed(1)}" y="${height - 10}" fill="#9cacc2" font-size="11" font-weight="700" text-anchor="middle">${esc(formatDate(middle.date))}</text>
      <text x="${width - padRight}" y="${height - 10}" fill="#9cacc2" font-size="11" font-weight="700" text-anchor="end">${esc(formatDate(last.date))}</text>
      <rect data-security-chart-hitbox x="${padLeft}" y="${padTop}" width="${plotWidth}" height="${height - padTop - padBottom}" fill="transparent" />
    </svg>
    <div class="chart-hover-tip" hidden></div>
    <div class="security-chart-footer">
      <div class="chart-legend">${legend}</div>
      <div class="sub ${cls}">${esc(pointCountText)} · ${esc(volumeText)}</div>
    </div>
  `;
  attachSecurityChartHover(frame, points, { width, height, padLeft, padRight, padTop, padBottom, plotWidth, plotHeight, min, max });
  attachSecurityChartZoom(frame, allPoints, zoomWindow, { width, height, padLeft, padRight, padTop, padBottom, plotWidth });
}

function levelPeriodLabel(period) {
  return SUPPORT_RESISTANCE_PERIODS.find((item) => item.key === period)?.label || String(period || "").toUpperCase();
}

function supportResistanceChartLevels(levels, period, points) {
  const sr = levels?.[period] || {};
  if (sr.state !== "ok") return [];
  return ["support", "resistance"].map((kind) => {
    const level = sr[kind] || {};
    const price = Number(level.price);
    if (!Number.isFinite(price) || price <= 0) return null;
    const dateIndex = points.findIndex((point) => point.date === level.date);
    const priceIndex = points.reduce((best, point, index) => {
      const diff = Math.abs(point.price - price);
      return diff < best.diff ? { index, diff } : best;
    }, { index: Math.max(points.length - 1, 0), diff: Number.POSITIVE_INFINITY }).index;
    return {
      kind,
      period,
      label: levelPeriodLabel(period),
      price,
      index: dateIndex >= 0 ? dateIndex : priceIndex,
    };
  }).filter(Boolean);
}

function movingAverageSeries(points, window) {
  if (!window || points.length < window) return [];
  return points.map((point, index) => {
    if (index + 1 < window) return null;
    const slice = points.slice(index + 1 - window, index + 1);
    return { index, value: slice.reduce((total, item) => total + item.price, 0) / window };
  }).filter(Boolean);
}

function attachSecurityChartHover(frame, points, dims) {
  const svg = frame.querySelector("svg");
  const hitbox = frame.querySelector("[data-security-chart-hitbox]");
  const marker = frame.querySelector("[data-security-hover-marker]");
  const line = frame.querySelector("[data-security-hover-line]");
  const point = frame.querySelector("[data-security-hover-point]");
  const tip = frame.querySelector(".chart-hover-tip");
  if (!svg || !hitbox || !marker || !line || !point || !tip) return;
  const xFor = (index) => dims.padLeft + (index / Math.max(points.length - 1, 1)) * dims.plotWidth;
  const yFor = (price) => dims.padTop + ((dims.max - price) / (dims.max - dims.min || 1)) * dims.plotHeight;
  const hide = () => {
    marker.setAttribute("hidden", "");
    tip.hidden = true;
  };
  hitbox.addEventListener("mouseleave", hide);
  hitbox.addEventListener("mousemove", (event) => {
    const rect = svg.getBoundingClientRect();
    const svgX = ((event.clientX - rect.left) / rect.width) * dims.width;
    const ratio = Math.max(0, Math.min(1, (svgX - dims.padLeft) / dims.plotWidth));
    const index = Math.round(ratio * (points.length - 1));
    const selected = points[index];
    if (!selected) return;
    const px = xFor(index);
    const py = yFor(selected.price);
    marker.removeAttribute("hidden");
    line.setAttribute("x1", px.toFixed(1));
    line.setAttribute("x2", px.toFixed(1));
    point.setAttribute("cx", px.toFixed(1));
    point.setAttribute("cy", py.toFixed(1));
    tip.hidden = false;
    tip.innerHTML = `
      <b>${esc(formatDate(selected.date))}</b>
      <span>Close ${esc(money(selected.price, state.securityDetail?.currency || "USD", 4))}</span>
      <span>Open ${esc(fmt(selected.open, 4))} · High ${esc(fmt(selected.high, 4))} · Low ${esc(fmt(selected.low, 4))}</span>
      <span>Volume ${esc(fmt(selected.volume || 0, 0))}</span>
    `;
    const tipLeft = Math.max(8, Math.min(rect.width - tip.offsetWidth - 8, (px / dims.width) * rect.width - tip.offsetWidth / 2));
    const tipTop = Math.max(8, Math.min(rect.height - tip.offsetHeight - 8, (py / dims.height) * rect.height - tip.offsetHeight - 12));
    tip.style.left = `${tipLeft}px`;
    tip.style.top = `${tipTop}px`;
  });
}

function attachSecurityChartZoom(frame, allPoints, zoomWindow, dims) {
  const svg = frame.querySelector("svg");
  const hitbox = frame.querySelector("[data-security-chart-hitbox]");
  const selection = frame.querySelector("[data-security-zoom-selection]");
  if (!svg || !hitbox || !selection || allPoints.length < 2) return;
  const pointers = new Map();
  let drag = null;
  let pinch = null;
  const svgPoint = (event) => {
    const rect = svg.getBoundingClientRect();
    return {
      x: ((event.clientX - rect.left) / Math.max(rect.width, 1)) * dims.width,
      y: ((event.clientY - rect.top) / Math.max(rect.height, 1)) * dims.height,
    };
  };
  const clampedX = (value) => Math.max(dims.padLeft, Math.min(dims.padLeft + dims.plotWidth, value));
  const ratioForX = (value) => Math.max(0, Math.min(1, (clampedX(value) - dims.padLeft) / dims.plotWidth));
  const distance = (first, second) => Math.hypot(second.x - first.x, second.y - first.y);
  const hideSelection = () => {
    selection.setAttribute("hidden", "");
    selection.setAttribute("width", "0");
  };
  const updateSelection = (fromX, toX) => {
    const start = clampedX(Math.min(fromX, toX));
    const end = clampedX(Math.max(fromX, toX));
    selection.setAttribute("x", start.toFixed(1));
    selection.setAttribute("width", Math.max(0, end - start).toFixed(1));
    selection.removeAttribute("hidden");
  };
  hitbox.addEventListener("pointerdown", (event) => {
    const point = svgPoint(event);
    pointers.set(event.pointerId, point);
    hitbox.setPointerCapture?.(event.pointerId);
    svg.focus({ preventScroll: true });
    if (pointers.size === 1) {
      drag = { pointerId: event.pointerId, start: point, current: point };
      pinch = null;
    } else if (pointers.size === 2) {
      const [first, second] = [...pointers.values()];
      pinch = {
        startDistance: Math.max(distance(first, second), 1),
        currentDistance: Math.max(distance(first, second), 1),
        anchor: ratioForX((first.x + second.x) / 2),
      };
      drag = null;
      hideSelection();
      event.preventDefault();
    }
  });
  hitbox.addEventListener("pointermove", (event) => {
    if (!pointers.has(event.pointerId)) return;
    const point = svgPoint(event);
    pointers.set(event.pointerId, point);
    if (pinch && pointers.size >= 2) {
      const [first, second] = [...pointers.values()];
      pinch.currentDistance = Math.max(distance(first, second), 1);
      event.preventDefault();
      return;
    }
    if (!drag || drag.pointerId !== event.pointerId) return;
    drag.current = point;
    const dx = point.x - drag.start.x;
    const dy = point.y - drag.start.y;
    if (Math.abs(dx) >= 5 && Math.abs(dx) >= Math.abs(dy)) {
      updateSelection(drag.start.x, point.x);
      event.preventDefault();
    }
  });
  const finishPointer = (event, cancelled = false) => {
    if (!pointers.has(event.pointerId)) return;
    const point = svgPoint(event);
    pointers.set(event.pointerId, point);
    if (!cancelled && pinch && pointers.size >= 2) {
      const factor = Math.max(0.25, Math.min(4, pinch.startDistance / Math.max(pinch.currentDistance, 1)));
      const anchor = pinch.anchor;
      pointers.clear();
      pinch = null;
      drag = null;
      hideSelection();
      if (Math.abs(factor - 1) >= 0.04) zoomSecurityChart(factor, anchor, { focusChart: true });
      return;
    }
    if (!cancelled && drag?.pointerId === event.pointerId) {
      const dx = point.x - drag.start.x;
      const dy = point.y - drag.start.y;
      if (Math.abs(dx) >= 18 && Math.abs(dx) >= Math.abs(dy)) {
        const visibleSpan = zoomWindow.end - zoomWindow.start;
        const startRatio = ratioForX(Math.min(drag.start.x, point.x));
        const endRatio = ratioForX(Math.max(drag.start.x, point.x));
        const start = zoomWindow.start + Math.round(startRatio * visibleSpan);
        const end = zoomWindow.start + Math.round(endRatio * visibleSpan);
        pointers.clear();
        drag = null;
        hideSelection();
        setSecurityChartZoom(start, end, allPoints.length, { focusChart: true });
        return;
      }
    }
    pointers.delete(event.pointerId);
    drag = null;
    pinch = null;
    hideSelection();
  };
  hitbox.addEventListener("pointerup", (event) => finishPointer(event));
  hitbox.addEventListener("pointercancel", (event) => finishPointer(event, true));
  svg.addEventListener("wheel", (event) => {
    if (!event.ctrlKey && !event.metaKey) return;
    event.preventDefault();
    const anchor = ratioForX(svgPoint(event).x);
    zoomSecurityChart(event.deltaY > 0 ? 1.35 : 0.72, anchor, { focusChart: true });
  }, { passive: false });
  svg.addEventListener("keydown", (event) => {
    if (["+", "="].includes(event.key)) zoomSecurityChart(0.72, 0.5, { focusChart: true });
    else if (["-", "_"].includes(event.key)) zoomSecurityChart(1.35, 0.5, { focusChart: true });
    else if (event.key === "ArrowLeft") panSecurityChart(-1, { focusChart: true });
    else if (event.key === "ArrowRight") panSecurityChart(1, { focusChart: true });
    else if (["Escape", "0", "Home"].includes(event.key)) resetSecurityChartZoom({ focusChart: true });
    else return;
    event.preventDefault();
  });
}

async function saveSecurityDetailPrice() {
  const detail = state.securityDetail;
  if (!detail) return;
  const payload = {
    symbol: detail.symbol,
    stock_market: detail.market_key,
    asset_class: detail.asset_class,
    location: detail.location || "USA",
    currency: detail.currency || "USD",
    price_input: valueOf("detailPriceInput"),
    price_date: dateValue("detailPriceDate") || todayString(),
    comments: valueOf("detailPriceComments"),
  };
  await api("/api/local/prices", { method: "POST", body: JSON.stringify(payload) });
  $("securityDetailStatus").textContent = "Price history saved";
  $("detailPriceInput").value = "";
  $("detailPriceComments").value = "";
  await loadSecurityDetail();
  await loadPortfolio();
}

function employeeOptionsWorkflowActive() {
  return state.securitiesWorkflow === "employee-options";
}

function setEmployeeOptionGuideStep(step, { complete = false } = {}) {
  if (!employeeOptionsWorkflowActive()) return;
  const normalizedStep = Math.max(1, Math.min(3, Number(step) || 1));
  state.employeeOptionWizardStep = normalizedStep;
  state.employeeOptionWizardMaxStep = complete
    ? 3
    : Math.max(state.employeeOptionWizardMaxStep || 1, normalizedStep);
  document.querySelectorAll("[data-employee-guide-step]").forEach((node) => {
    const nodeStep = Number(node.dataset.employeeGuideStep || 0);
    const active = nodeStep === normalizedStep && !complete;
    node.classList.toggle("active", active);
    node.classList.toggle("complete", nodeStep < normalizedStep || (complete && nodeStep <= normalizedStep));
    node.disabled = nodeStep > state.employeeOptionWizardMaxStep;
    if (active) node.setAttribute("aria-current", "step");
    else node.removeAttribute("aria-current");
  });
  document.querySelectorAll("[data-employee-wizard-panel]").forEach((panel) => {
    panel.hidden = Number(panel.dataset.employeeWizardPanel || 0) !== normalizedStep;
  });
}

function toggleEmployeeWizardCompanyFields() {
  const isPublic = valueOf("employeeWizardCompanyStatus") === "PUBLIC";
  document.querySelectorAll("[data-employee-wizard-public]").forEach((node) => { node.hidden = !isPublic; });
  document.querySelectorAll("[data-employee-wizard-private]").forEach((node) => { node.hidden = isPublic; });
}

function syncEmployeeWizardIssuerFromCompany() {
  const companyName = valueOf("employeeWizardCompany").toLocaleLowerCase();
  if (!companyName) return;
  const match = state.manualSecurities.find((item) => (
    item.instrument_type === "EMPLOYEE_STOCK_OPTION"
    && String(item.company_name || "").toLocaleLowerCase() === companyName
  ));
  if (!match) return;
  $("employeeWizardCompanyStatus").value = match.listing_status || "PRIVATE";
  setCompanyLocationOptions(match.location || "USA", "employeeWizardLocation");
  setCurrencyOptions("employeeWizardCurrency", SUPPORTED_MANAGEMENT_CURRENCIES);
  $("employeeWizardCurrency").value = SUPPORTED_MANAGEMENT_CURRENCIES.includes(match.currency) ? match.currency : "USD";
  $("employeeWizardPublicSymbol").value = match.public_symbol || "";
  $("employeeWizardPublicMarket").value = match.public_market || "";
  $("employeeWizardShareValue").value = Number(match.manual_share_value || 0) > 0 ? match.manual_share_value : "";
  setDateField("employeeWizardValuationDate", match.valuation_date || "");
  toggleEmployeeWizardCompanyFields();
  $("employeeWizardGrantStatus").textContent = `Using the saved company details for ${match.company_name}. This will still be a separate grant.`;
}

function employeeWizardFirstField(step) {
  return step === 1
    ? $("employeeWizardCompany")
    : step === 2
      ? $("employeeWizardAccount")
      : $("saveEmployeeOptionGrant");
}

function showEmployeeOptionWizard(mode = "create") {
  state.employeeOptionWizardMode = mode;
  $("employeeOptionWizard").hidden = false;
  $("employeeOptionsGuide").hidden = false;
  $("employeeOptionWizardTitle").textContent = mode === "edit" ? "Edit employee option grant" : "Add employee option grant";
  $("employeeOptionWizardHint").textContent = mode === "edit"
    ? "Update the grant terms or vesting rule, then review every date before saving."
    : "You will review every vesting date before anything is saved.";
  $("cancelEmployeeOptionWizard").textContent = mode === "edit" ? "Cancel edit" : "Cancel";
}

function hideEmployeeOptionWizard() {
  state.employeeOptionWizardMode = "browse";
  state.employeeOptionWizardStep = 1;
  state.employeeOptionWizardMaxStep = 1;
  state.editingEmployeeOptionSecurityId = "";
  state.editingEmployeeOptionTransactionId = "";
  $("employeeOptionWizard").hidden = true;
  $("employeeOptionsGuide").hidden = true;
}

function clearEmployeeOptionWizard() {
  [
    "employeeWizardCompany", "employeeWizardGrantId", "employeeWizardGrantDate", "employeeWizardExpiration",
    "employeeWizardStrikePrice", "employeeWizardPublicSymbol", "employeeWizardPublicMarket", "employeeWizardTaxScheme",
    "employeeWizardShareValue", "employeeWizardValuationDate", "employeeWizardRestrictionEnd", "employeeWizardComments",
    "employeeWizardQuantity", "employeeWizardVestingStart", "employeeWizardSingleVestDate",
  ].forEach((id) => { $(id).value = ""; });
  $("employeeWizardCompanyStatus").value = "PRIVATE";
  setCompanyLocationOptions("USA", "employeeWizardLocation");
  setCurrencyOptions("employeeWizardCurrency", SUPPORTED_MANAGEMENT_CURRENCIES);
  $("employeeWizardCurrency").value = "USD";
  $("employeeWizardEarlyExercise").checked = false;
  $("employeeWizardVestingStyle").value = "SCHEDULE";
  $("employeeWizardVestingMode").value = "PERCENT";
  $("employeeWizardFirstMonths").value = "12";
  $("employeeWizardFirstValue").value = "25";
  $("employeeWizardInstallmentValue").value = "6.25";
  $("employeeWizardInterval").value = "3";
  const esopAccount = state.localAccounts.find((account) => String(account.type || "").toUpperCase() === "ESOP");
  $("employeeWizardAccount").value = esopAccount?.id || "";
  ["employeeWizardGrantStatus", "employeeWizardVestingStatus", "employeeOptionWizardStatus"].forEach((id) => { $(id).textContent = ""; });
  const advanced = $("employeeOptionWizard")?.querySelector(".employee-wizard-advanced");
  if (advanced) advanced.open = false;
  toggleEmployeeWizardCompanyFields();
  renderEmployeeWizardVestingPreview();
}

function beginNewEmployeeOptionGrant() {
  state.editingEmployeeOptionSecurityId = "";
  state.editingEmployeeOptionTransactionId = "";
  state.employeeOptionWizardMaxStep = 1;
  clearEmployeeOptionWizard();
  showEmployeeOptionWizard("create");
  setEmployeeOptionGuideStep(1);
  $("employeeOptionListStatus").textContent = "";
  requestAnimationFrame(() => $("employeeWizardCompany")?.focus());
}

function employeeWizardValidationError(statusId, message, fieldId) {
  $(statusId).textContent = message;
  if (fieldId) $(fieldId)?.focus();
  return false;
}

function validateEmployeeWizardGrant() {
  const required = [
    ["employeeWizardCompany", "Enter the company name."],
    ["employeeWizardGrantDate", "Enter the grant date in dd/mm/yyyy format."],
    ["employeeWizardLocation", "Choose the company location."],
    ["employeeWizardCurrency", "Choose the grant currency."],
    ["employeeWizardExpiration", "Enter the expiration date in dd/mm/yyyy format."],
    ["employeeWizardStrikePrice", "Enter a strike price greater than zero."],
  ];
  for (const [fieldId, message] of required) {
    if (!valueOf(fieldId)) return employeeWizardValidationError("employeeWizardGrantStatus", message, fieldId);
  }
  const grantDate = dateValue("employeeWizardGrantDate");
  const expirationDate = dateValue("employeeWizardExpiration");
  if (!grantDate) return employeeWizardValidationError("employeeWizardGrantStatus", "Enter a valid Grant Date in dd/mm/yyyy format.", "employeeWizardGrantDate");
  if (!expirationDate) return employeeWizardValidationError("employeeWizardGrantStatus", "Enter a valid Expiration Date in dd/mm/yyyy format.", "employeeWizardExpiration");
  if (expirationDate <= grantDate) return employeeWizardValidationError("employeeWizardGrantStatus", "Expiration Date must be after the Grant Date.", "employeeWizardExpiration");
  if (!(Number(valueOf("employeeWizardStrikePrice")) > 0)) return employeeWizardValidationError("employeeWizardGrantStatus", "Strike Price must be greater than zero.", "employeeWizardStrikePrice");
  if (!SUPPORTED_MANAGEMENT_CURRENCIES.includes(valueOf("employeeWizardCurrency"))) {
    return employeeWizardValidationError("employeeWizardGrantStatus", "Currency must be ILS, USD, or EUR.", "employeeWizardCurrency");
  }
  if (valueOf("employeeWizardCompanyStatus") === "PUBLIC") {
    if (!valueOf("employeeWizardPublicSymbol")) return employeeWizardValidationError("employeeWizardGrantStatus", "Enter the public company symbol.", "employeeWizardPublicSymbol");
    if (!valueOf("employeeWizardPublicMarket")) return employeeWizardValidationError("employeeWizardGrantStatus", "Enter the public stock market.", "employeeWizardPublicMarket");
  }
  if (Number(valueOf("employeeWizardShareValue") || 0) > 0 && !dateValue("employeeWizardValuationDate")) {
    return employeeWizardValidationError("employeeWizardGrantStatus", "Enter the valuation date for the latest share value.", "employeeWizardValuationDate");
  }
  $("employeeWizardGrantStatus").textContent = "";
  return true;
}

function employeeWizardScheduleData() {
  const total = Number(valueOf("employeeWizardQuantity") || 0);
  const start = dateValue("employeeWizardVestingStart") || dateValue("employeeWizardGrantDate");
  if (!(total > 0)) throw new Error("Enter the total number of options granted");
  if (!start) throw new Error("Enter the Vesting Start Date in dd/mm/yyyy format");
  if (valueOf("employeeWizardVestingStyle") === "SINGLE") {
    const vestDate = dateValue("employeeWizardSingleVestDate");
    if (!vestDate) throw new Error("Enter the Vest Date in dd/mm/yyyy format");
    return {
      style: "SINGLE",
      vestDate,
      schedule: {},
      tranches: [{
        sequence: 1,
        vest_date: vestDate,
        quantity: total,
        cumulative_quantity: total,
        cumulative_percent: 100,
      }],
    };
  }
  const mode = valueOf("employeeWizardVestingMode") || "PERCENT";
  const firstMonths = Number(valueOf("employeeWizardFirstMonths"));
  const firstValue = Number(valueOf("employeeWizardFirstValue"));
  const interval = Number(valueOf("employeeWizardInterval"));
  const installmentValue = Number(valueOf("employeeWizardInstallmentValue"));
  if (!Number.isInteger(firstMonths) || firstMonths < 0 || firstMonths > 600) throw new Error("First vest must be 0–600 whole months after vesting starts");
  if (!Number.isInteger(interval) || interval < 1 || interval > 600) throw new Error("Repeating interval must be 1–600 whole months");
  if (!(firstValue > 0)) throw new Error("Enter the amount that vests first");
  const toQuantity = (value) => mode === "PERCENT" ? total * value / 100 : value;
  const firstQuantity = toQuantity(firstValue);
  if (firstQuantity > total) throw new Error(`The first vest cannot exceed ${fmt(total, 4)} options`);
  const remaining = Math.max(0, total - firstQuantity);
  if (remaining > 0 && !(installmentValue > 0)) throw new Error("Enter the amount that repeats after the first vest");
  const installmentQuantity = toQuantity(installmentValue);
  if (remaining > 0 && !(installmentQuantity > 0)) throw new Error("The repeating vest amount must be greater than zero");
  const recurringCount = remaining > 0 ? Math.ceil(remaining / installmentQuantity) : 0;
  const durationMonths = firstMonths + recurringCount * interval;
  if (durationMonths > 600) throw new Error("This schedule lasts more than 600 months; increase each repeating vest amount");
  const schedule = {
    enabled: true,
    mode,
    vesting_start_date: start,
    duration_months: durationMonths,
    cliff_months: firstMonths,
    cliff_value: firstValue,
    interval_months: interval,
    installment_value: installmentValue,
    total_quantity: total,
  };
  return { style: "SCHEDULE", vestDate: "", schedule, tranches: buildVestingPreview(schedule) };
}

function employeeWizardScheduleSentence(data, total = Number(valueOf("employeeWizardQuantity") || 0)) {
  if (data.style === "SINGLE") return `All ${fmt(total, 4)} options vest on ${formatDate(data.vestDate)}.`;
  const schedule = data.schedule;
  const unit = schedule.mode === "PERCENT" ? "% of the grant" : "options";
  return `First vest after ${schedule.cliff_months} month${schedule.cliff_months === 1 ? "" : "s"}: ${fmt(schedule.cliff_value, 4)} ${unit}. Then ${fmt(schedule.installment_value, 4)} ${unit} every ${schedule.interval_months} month${schedule.interval_months === 1 ? "" : "s"} until fully vested.`;
}

function employeeWizardTrancheTable(tranches) {
  return `
    <div class="employee-vesting-table-wrap">
      <table class="employee-vesting-table">
        <thead><tr><th>Vest</th><th>Date</th><th>Options</th><th>Total Vested</th></tr></thead>
        <tbody>${tranches.map((tranche) => `
          <tr>
            <td>${esc(tranche.sequence)}</td>
            <td>${esc(formatDate(tranche.vest_date))}</td>
            <td>${fmt(tranche.quantity, 4)}</td>
            <td>${fmt(tranche.cumulative_quantity, 4)} <small>(${fmt(tranche.cumulative_percent, 4)}%)</small></td>
          </tr>
        `).join("")}</tbody>
      </table>
    </div>`;
}

function renderEmployeeWizardVestingPreview() {
  const preview = $("employeeWizardVestingPreview");
  if (!preview) return;
  const single = valueOf("employeeWizardVestingStyle") === "SINGLE";
  $("employeeWizardRecurringFields").hidden = single;
  $("employeeWizardSingleFields").hidden = !single;
  const absolute = valueOf("employeeWizardVestingMode") === "ABSOLUTE";
  $("employeeWizardRecurringUnit").textContent = absolute ? "options every" : "% of the grant every";
  try {
    const data = employeeWizardScheduleData();
    const expiration = dateValue("employeeWizardExpiration");
    const last = data.tranches.at(-1);
    if (expiration && last.vest_date > expiration) throw new Error(`The final vest on ${formatDate(last.vest_date)} is after the option expiration date`);
    preview.classList.remove("error");
    preview.innerHTML = `
      <div class="employee-preview-summary">
        <b>${data.tranches.length} vesting date${data.tranches.length === 1 ? "" : "s"}</b>
        <span>First: ${esc(formatDate(data.tranches[0].vest_date))}</span>
        <span>Fully vested: ${esc(formatDate(last.vest_date))}</span>
      </div>
      <p>${esc(employeeWizardScheduleSentence(data))}</p>
      ${employeeWizardTrancheTable(data.tranches)}`;
    return data;
  } catch (error) {
    const incomplete = /^(Enter|Choose)/.test(error.message);
    preview.classList.toggle("error", !incomplete);
    preview.innerHTML = `<p>${esc(error.message)}</p>`;
    return null;
  }
}

function validateEmployeeWizardVesting() {
  if (!valueOf("employeeWizardAccount")) return employeeWizardValidationError("employeeWizardVestingStatus", "Choose an ESOP account. Create one first if the list is empty.", "employeeWizardAccount");
  const data = renderEmployeeWizardVestingPreview();
  if (!data) return employeeWizardValidationError("employeeWizardVestingStatus", "Correct the vesting rule shown above before continuing.", "employeeWizardQuantity");
  const expiration = dateValue("employeeWizardExpiration");
  if (expiration && data.tranches.at(-1).vest_date > expiration) {
    return employeeWizardValidationError("employeeWizardVestingStatus", "The vesting schedule must finish before the option Expiration Date.", "employeeWizardFirstMonths");
  }
  $("employeeWizardVestingStatus").textContent = "";
  return true;
}

function employeeWizardGrantPayload() {
  const isPublic = valueOf("employeeWizardCompanyStatus") === "PUBLIC";
  return {
    id: state.editingEmployeeOptionSecurityId || undefined,
    instrument_type: "EMPLOYEE_STOCK_OPTION",
    company_name: valueOf("employeeWizardCompany"),
    listing_status: isPublic ? "PUBLIC" : "PRIVATE",
    public_symbol: isPublic ? cleanSecuritySymbol(valueOf("employeeWizardPublicSymbol")) : "",
    public_market: isPublic ? valueOf("employeeWizardPublicMarket") : "",
    currency: valueOf("employeeWizardCurrency"),
    location: valueOf("employeeWizardLocation"),
    grant_id: valueOf("employeeWizardGrantId"),
    grant_date: dateValue("employeeWizardGrantDate"),
    vesting_start_date: dateValue("employeeWizardVestingStart") || dateValue("employeeWizardGrantDate"),
    expiration_date: dateValue("employeeWizardExpiration"),
    strike_price: valueOf("employeeWizardStrikePrice"),
    contract_multiplier: 1,
    tax_scheme: valueOf("employeeWizardTaxScheme"),
    early_exercise_allowed: $("employeeWizardEarlyExercise").checked,
    manual_share_value: valueOf("employeeWizardShareValue") || undefined,
    valuation_date: dateValue("employeeWizardValuationDate"),
    restriction_end_date: dateValue("employeeWizardRestrictionEnd"),
    comments: valueOf("employeeWizardComments"),
  };
}

function renderEmployeeWizardReview() {
  const grant = employeeWizardGrantPayload();
  const vesting = employeeWizardScheduleData();
  const account = state.localAccounts.find((item) => item.id === valueOf("employeeWizardAccount"));
  const total = Number(valueOf("employeeWizardQuantity") || 0);
  $("employeeWizardReview").innerHTML = `
    <div class="employee-review-card">
      <h4>Grant</h4>
      <dl>
        <div><dt>Company</dt><dd>${esc(grant.company_name)}</dd></div>
        <div><dt>Grant ID</dt><dd>${esc(grant.grant_id || "Not provided")}</dd></div>
        <div><dt>Grant Date</dt><dd>${esc(formatDate(grant.grant_date))}</dd></div>
        <div><dt>Expiration Date</dt><dd>${esc(formatDate(grant.expiration_date))}</dd></div>
        <div><dt>Strike Price</dt><dd>${money(grant.strike_price, grant.currency, 4)}</dd></div>
        <div><dt>Company</dt><dd>${esc(grant.listing_status === "PUBLIC" ? `${grant.public_symbol} · ${grant.public_market}` : "Private Company")}</dd></div>
      </dl>
    </div>
    <div class="employee-review-card">
      <h4>Options and vesting</h4>
      <dl>
        <div><dt>ESOP Account</dt><dd>${esc(account ? accountLabel(account) : "Not selected")}</dd></div>
        <div><dt>Total Options</dt><dd>${fmt(total, 4)}</dd></div>
        <div><dt>Vesting Starts</dt><dd>${esc(formatDate(grant.vesting_start_date))}</dd></div>
        <div><dt>Schedule</dt><dd>${esc(employeeWizardScheduleSentence(vesting, total))}</dd></div>
      </dl>
    </div>
    <div class="employee-review-schedule">
      <h4>Exact vesting dates</h4>
      ${employeeWizardTrancheTable(vesting.tranches)}
    </div>`;
}

async function saveEmployeeOptionGrant() {
  if (!validateEmployeeWizardGrant() || !validateEmployeeWizardVesting()) return;
  const vestingData = employeeWizardScheduleData();
  const editing = Boolean(state.editingEmployeeOptionSecurityId);
  const payload = {
    security_id: state.editingEmployeeOptionSecurityId || undefined,
    transaction_id: state.editingEmployeeOptionTransactionId || undefined,
    grant: employeeWizardGrantPayload(),
    vesting: {
      id: state.editingEmployeeOptionTransactionId || undefined,
      account_db_id: valueOf("employeeWizardAccount"),
      quantity: valueOf("employeeWizardQuantity"),
      vest_date: vestingData.style === "SINGLE" ? vestingData.vestDate : "",
      vesting_schedule: vestingData.style === "SCHEDULE" ? vestingData.schedule : {},
      trade_date: dateValue("employeeWizardGrantDate"),
      comments: valueOf("employeeWizardComments"),
    },
  };
  const button = $("saveEmployeeOptionGrant");
  button.disabled = true;
  $("employeeOptionWizardStatus").textContent = editing ? "Updating grant…" : "Saving grant…";
  try {
    const path = editing
      ? `/api/local/employee-option-grants/${encodeURIComponent(state.editingEmployeeOptionSecurityId)}`
      : "/api/local/employee-option-grants";
    const saved = await api(path, { method: editing ? "PUT" : "POST", body: JSON.stringify(payload) });
    hideEmployeeOptionWizard();
    await Promise.all([loadLocalSecurities(), loadEmployeeOptionGrants()]);
    await loadPortfolio();
    const company = saved.security?.company_name || "Employee option grant";
    $("employeeOptionListStatus").textContent = editing ? `${company} was updated.` : `${company} was saved with its vesting schedule.`;
  } catch (error) {
    $("employeeOptionWizardStatus").textContent = `Could not save the grant: ${error.message}. Your entries are still here.`;
  } finally {
    button.disabled = false;
  }
}

function employeeGrantCardSchedule(grant) {
  const tx = grant.transaction;
  if (!tx) return "Vesting setup is incomplete";
  const schedule = tx.vesting_schedule || {};
  const tranches = Array.isArray(schedule.tranches) ? schedule.tranches : [];
  if (!tranches.length) return tx.vest_date ? `All options vest on ${formatDate(tx.vest_date)}` : "No vesting date saved";
  const first = tranches[0];
  const last = tranches.at(-1);
  return `${tranches.length} vesting dates · first ${formatDate(first.vest_date)} · fully vested ${formatDate(last.vest_date)}`;
}

function renderEmployeeOptionGrants() {
  const list = $("employeeOptionGrantsList");
  if (!list) return;
  if (!state.employeeOptionGrants.length) {
    list.innerHTML = '<div class="empty">No grants yet. The wizard above will guide you through the first one.</div>';
    if (employeeOptionsWorkflowActive() && state.employeeOptionWizardMode === "browse") beginNewEmployeeOptionGrant();
    return;
  }
  list.innerHTML = state.employeeOptionGrants.map((grant) => {
    const security = grant.security || {};
    const tx = grant.transaction;
    const account = tx ? state.localAccounts.find((item) => item.id === tx.account_db_id) : null;
    const lockedReason = grant.has_lifecycle_history
      ? "This grant has exercise or listing history"
      : "This grant has additional activity";
    return `
      <article class="employee-grant-card">
        <div class="employee-grant-main">
          <div class="employee-grant-title">
            <h4>${esc(security.company_name || security.name || "Employee option grant")}</h4>
            <span class="badge ${tx ? "ok" : "warn"}">${tx ? "Complete" : "Setup incomplete"}</span>
          </div>
          <p>${esc(security.grant_id ? `Grant ${security.grant_id}` : "No grant ID")} · Granted ${esc(formatDate(security.grant_date))} · Expires ${esc(formatDate(security.expiration_date))}</p>
          <p>${tx ? `${fmt(tx.quantity, 4)} options · ${esc(account ? accountLabel(account) : tx.account_id || "ESOP account")}` : "Open Edit to add the option quantity and vesting rule."}</p>
          <p class="employee-grant-schedule">${esc(employeeGrantCardSchedule(grant))}</p>
        </div>
        <div class="employee-grant-actions row-actions">
          <button class="secondary compact-button" type="button" data-edit-employee-option-grant="${esc(security.id)}"${grant.can_edit ? "" : ` disabled title="${esc(lockedReason)}"`}>Edit</button>
          <button class="secondary compact-button danger-button" type="button" data-delete-employee-option-grant="${esc(security.id)}"${grant.can_delete ? "" : ` disabled title="${esc(lockedReason)}"`}>Delete</button>
          ${security.listing_status !== "PUBLIC" ? `<button class="secondary compact-button" type="button" data-link-employee-listing="${esc(security.id)}">Link listing</button>` : ""}
          ${tx ? `<button class="secondary compact-button" type="button" data-exercise-employee-option="${esc(security.id)}">Exercise</button>` : ""}
        </div>
      </article>`;
  }).join("");
}

async function loadEmployeeOptionGrants() {
  const data = await api("/api/local/employee-option-grants");
  state.employeeOptionGrants = data.items || [];
  renderEmployeeOptionGrants();
}

function editEmployeeOptionGrant(securityId) {
  const grant = state.employeeOptionGrants.find((item) => item.security?.id === securityId);
  if (!grant || !grant.can_edit) {
    $("employeeOptionListStatus").textContent = "This grant cannot be edited because it has additional lifecycle activity.";
    return;
  }
  const security = grant.security;
  const tx = grant.transaction;
  clearEmployeeOptionWizard();
  state.editingEmployeeOptionSecurityId = security.id;
  state.editingEmployeeOptionTransactionId = tx?.id || "";
  $("employeeWizardCompany").value = security.company_name || "";
  $("employeeWizardGrantId").value = security.grant_id || "";
  setDateField("employeeWizardGrantDate", security.grant_date || "");
  $("employeeWizardCompanyStatus").value = security.listing_status || "PRIVATE";
  setCompanyLocationOptions(security.location || "USA", "employeeWizardLocation");
  setCurrencyOptions("employeeWizardCurrency", SUPPORTED_MANAGEMENT_CURRENCIES);
  $("employeeWizardCurrency").value = security.currency || "USD";
  setDateField("employeeWizardExpiration", security.expiration_date || "");
  $("employeeWizardStrikePrice").value = security.strike_price || "";
  $("employeeWizardPublicSymbol").value = security.public_symbol || "";
  $("employeeWizardPublicMarket").value = security.public_market || "";
  $("employeeWizardTaxScheme").value = security.tax_scheme || "";
  $("employeeWizardShareValue").value = Number(security.manual_share_value || 0) > 0 ? security.manual_share_value : "";
  setDateField("employeeWizardValuationDate", security.valuation_date || "");
  setDateField("employeeWizardRestrictionEnd", security.restriction_end_date || "");
  $("employeeWizardEarlyExercise").checked = Boolean(security.early_exercise_allowed);
  $("employeeWizardComments").value = security.comments || tx?.comments || "";
  if (tx) {
    $("employeeWizardAccount").value = tx.account_db_id || "";
    $("employeeWizardQuantity").value = tx.quantity || "";
    const schedule = tx.vesting_schedule || {};
    $("employeeWizardVestingStyle").value = schedule.enabled ? "SCHEDULE" : "SINGLE";
    setDateField("employeeWizardVestingStart", schedule.vesting_start_date || security.vesting_start_date || security.grant_date || "");
    setDateField("employeeWizardSingleVestDate", tx.vest_date || "");
    if (schedule.enabled) {
      $("employeeWizardVestingMode").value = schedule.mode || "PERCENT";
      $("employeeWizardFirstMonths").value = schedule.cliff_months ?? 12;
      $("employeeWizardFirstValue").value = schedule.cliff_value ?? 25;
      $("employeeWizardInstallmentValue").value = schedule.installment_value ?? 6.25;
      $("employeeWizardInterval").value = schedule.interval_months ?? 3;
    }
  } else {
    setDateField("employeeWizardVestingStart", security.vesting_start_date || security.grant_date || "");
  }
  toggleEmployeeWizardCompanyFields();
  renderEmployeeWizardVestingPreview();
  state.employeeOptionWizardMaxStep = 3;
  showEmployeeOptionWizard("edit");
  setEmployeeOptionGuideStep(1);
  $("employeeOptionListStatus").textContent = `Editing ${security.company_name || security.name}.`;
  $("employeeOptionWizard")?.scrollIntoView({ block: "start", behavior: "smooth" });
  const modal = $("securitiesModal"), opening = modal.dataset.openGeneration;
  requestAnimationFrame(() => {
    if (!modal.hidden && modal.dataset.openGeneration === opening) $("employeeWizardCompany")?.focus({ preventScroll: true });
  });
}

async function deleteEmployeeOptionGrant(securityId) {
  const grant = state.employeeOptionGrants.find((item) => item.security?.id === securityId);
  if (!grant) return;
  const company = grant.security.company_name || grant.security.name || "this grant";
  if (!window.confirm(`Delete the ${company} grant and its vesting schedule? This cannot be undone.`)) return;
  $("employeeOptionListStatus").textContent = `Deleting ${company}…`;
  try {
    await api(`/api/local/employee-option-grants/${encodeURIComponent(securityId)}`, { method: "DELETE" });
    await Promise.all([loadLocalSecurities(), loadEmployeeOptionGrants()]);
    await loadPortfolio();
    $("employeeOptionListStatus").textContent = `${company} was deleted.`;
  } catch (error) {
    $("employeeOptionListStatus").textContent = `Could not delete the grant: ${error.message}`;
  }
}

function updateEmployeeOptionsAccountNotice() {
  const notice = $("employeeOptionsAccountNotice");
  if (!notice) return;
  const hasEsopAccount = state.localAccounts.some((account) => String(account.type || "").toUpperCase() === "ESOP");
  notice.hidden = !employeeOptionsWorkflowActive() || hasEsopAccount;
  const saveButton = $("saveSecurity");
  if (saveButton && !state.editingTransactionId) saveButton.disabled = employeeOptionsWorkflowActive() && !hasEsopAccount;
  const wizardSaveButton = $("saveEmployeeOptionGrant");
  if (wizardSaveButton) wizardSaveButton.disabled = employeeOptionsWorkflowActive() && !hasEsopAccount;
}

function setSecuritiesWorkflow(workflow = "general") {
  const employeeOptions = workflow === "employee-options";
  state.securitiesWorkflow = employeeOptions ? "employee-options" : "general";
  $("securitiesModal")?.classList.toggle("employee-options-mode", employeeOptions);
  if ($("tradePlannerSection")) $("tradePlannerSection").hidden = employeeOptions;
  $("employeeOptionSavedSection").hidden = !employeeOptions;
  $("instrumentDefinitionSection").hidden = employeeOptions;
  if ($("definedInstrumentsSection")) $("definedInstrumentsSection").hidden = employeeOptions;
  $("accountTransactionSection").hidden = false;
  if ($("newSecurityTransaction")) $("newSecurityTransaction").hidden = employeeOptions;
  $("savedTransactionsLabel").hidden = employeeOptions;
  $("securitiesList").hidden = employeeOptions;
  if ($("transactionListFilters")) $("transactionListFilters").hidden = employeeOptions;
  $("instrumentDefinitionBadge").hidden = true;
  $("accountTransactionBadge").hidden = true;
  $("securitiesTitle").textContent = t(employeeOptions ? "Employee Stock Options" : "Transactions");
  $("securitiesSubtitle").textContent = t(employeeOptions
    ? "Add, review, edit, or delete a grant and its complete vesting schedule."
    : "Choose a defined instrument and record its transaction in an account.");
  $("instrumentDefinitionTitle").textContent = employeeOptions ? "Enter grant details" : "Instrument definition";
  $("instrumentDefinitionHint").textContent = employeeOptions
    ? "Use the dates and strike price shown in your company grant agreement."
    : "Describe the security once so it can be reused in transactions and price history.";
  $("accountTransactionTitle").textContent = employeeOptions ? "Add options and vesting" : "Account transaction";
  $("accountTransactionHint").textContent = employeeOptions
    ? "Choose the ESOP account, enter the total options granted, and review the calculated vesting dates."
    : "Choose an account and record the security movement.";
  $("savedTransactionsLabel").textContent = t(employeeOptions ? "Saved employee option activity" : "Saved transactions");
  $("saveManualSecurity").textContent = employeeOptions ? "Continue to options and vesting" : "Save instrument";
  $("saveSecurity").textContent = employeeOptions ? "Save employee option grant" : "Save transaction";
  $("securityQuantityLabel").textContent = t(employeeOptions ? "Total Options Granted *" : "Quantity *");
  $("securityDateLabel").textContent = t(employeeOptions ? "Grant Added Date *" : "Transaction Date *");
  document.querySelectorAll("[data-general-security-field], [data-general-transaction-field]").forEach((node) => {
    node.hidden = employeeOptions;
  });
  const instrumentType = $("manualInstrumentType");
  if (instrumentType) {
    if (employeeOptions) instrumentType.value = "EMPLOYEE_STOCK_OPTION";
    else if (instrumentType.value === "EMPLOYEE_STOCK_OPTION") instrumentType.value = "STOCK";
    instrumentType.disabled = employeeOptions;
  }
  const action = $("securityAction");
  if (action) {
    if (employeeOptions) action.value = "ADD";
    action.disabled = employeeOptions;
  }
  if (employeeOptions) {
    hideEmployeeOptionWizard();
    renderEmployeeOptionGrants();
  } else {
    $("employeeOptionWizard").hidden = true;
    $("employeeOptionsGuide").hidden = true;
  }
  refreshLocalAccountSelects();
  refreshManualSecuritySelects();
  toggleManualInstrumentFields();
  toggleTransactionCompFields();
  updateEmployeeOptionsAccountNotice();
  if (typeof renderLocalTransactions === "function") renderLocalTransactions();
}

function syncBondMaturityForm() {
  const input = $("securityBondMaturityDate"), field = $("securityBondMaturityField");
  if (!input || !field) return;
  const isBond = valueOf("securityAssetClass") === "BOND";
  field.hidden = !isBond;
  input.disabled = !isBond;
  const symbol = cleanSecuritySymbol(valueOf("securitySymbol"));
  const market = String(valueOf("securityMarket")).toUpperCase();
  const key = `${symbol}|${market}`;
  if (input.dataset.securityKey !== key) {
    const instrument = instrumentById(valueOf("securityKnownInstrument"));
    const transaction = (state.localTransactions || []).find(tx => tx.symbol === symbol && tx.stock_market === market);
    setDateField("securityBondMaturityDate", instrument?.maturity_date || transaction?.maturity_date || "");
    input.dataset.securityKey = key;
  }
}

function bondMaturityDateInput(id) {
  const raw = valueOf(id), parsed = dateValue(id);
  if (raw && !parsed) {
    $(id).setCustomValidity(t("Enter a valid maturity date as dd/mm/yyyy."));
    $(id).reportValidity();
    $(id).focus();
    return null;
  }
  $(id).setCustomValidity("");
  return parsed;
}

function toggleManualInstrumentFields() {
  const type = valueOf("manualInstrumentType") || "STOCK";
  const isEmployeeOption = type === "EMPLOYEE_STOCK_OPTION";
  setCurrencyOptions("manualSecurityCurrency", SUPPORTED_MANAGEMENT_CURRENCIES);
  const isOption = type === "OPTION" || type === "STOCK_OPTION" || isEmployeeOption;
  const isDerivative = isOption || type === "FUTURE";
  document.querySelectorAll("[data-bond-maturity-field]").forEach(node => { node.hidden = type !== "BOND"; });
  if ($("manualBondMaturityDate")) $("manualBondMaturityDate").disabled = type !== "BOND";
  document.querySelectorAll("[data-derivative-field]").forEach((node) => { node.hidden = !isDerivative; });
  document.querySelectorAll("[data-option-field]").forEach((node) => { node.hidden = !isOption; });
  document.querySelectorAll("[data-non-employee-derivative-field]").forEach((node) => { node.hidden = !isDerivative || isEmployeeOption; });
  document.querySelectorAll("[data-non-employee-option-field]").forEach((node) => { node.hidden = !isOption || isEmployeeOption; });
  document.querySelectorAll("[data-employee-option-field]").forEach((node) => { node.hidden = !isEmployeeOption; });
  const isPrivate = isEmployeeOption && valueOf("manualIssuerStatus") !== "PUBLIC";
  document.querySelectorAll("[data-private-issuer-field]").forEach((node) => { node.hidden = !isPrivate; });
  document.querySelectorAll("[data-public-issuer-field]").forEach((node) => { node.hidden = isPrivate; });
  $("manualSecuritySymbol").disabled = isPrivate;
  $("manualSecurityMarket").disabled = isPrivate;
  $("manualSecuritySymbol").placeholder = isEmployeeOption ? (isPrivate ? "Not required for a private company" : "Public symbol") : "ID or symbol";
  $("manualSecurityMarket").placeholder = isEmployeeOption ? (isPrivate ? "Not required for a private company" : "Public stock market") : "Market";
  $("manualUnderlyingSymbol").hidden = isEmployeeOption || !isDerivative;
  $("manualOptionType").hidden = isEmployeeOption || !isOption;
  $("manualContractMultiplier").hidden = isEmployeeOption || !isDerivative;
  if (isPrivate) {
    $("manualSecuritySymbol").value = "";
    $("manualSecurityMarket").value = "";
  }
  if (isEmployeeOption) {
    $("manualContractMultiplier").value = "1";
    $("manualOptionType").value = "CALL";
  } else if (isOption && !valueOf("manualContractMultiplier")) {
    $("manualContractMultiplier").value = "100";
  }
  if (!isDerivative) {
    ["manualUnderlyingSymbol", "manualExpirationDate", "manualStrikePrice", "manualContractMultiplier"].forEach((id) => { $(id).value = ""; });
  }
}

async function loadManualSecurities() {
  const ownerId = currentUser()?.id;
  if ($("manualSecurityListStatus")) $("manualSecurityListStatus").textContent = optionLabel("Loading instruments…");
  const data = await api("/api/local/manual-securities").catch(error => {
    if ($("manualSecurityListStatus")) $("manualSecurityListStatus").textContent = optionLabel("Could not load instruments. Reopen Securities to retry.");
    throw error;
  });
  if (currentUser()?.id !== ownerId) return;
  state.manualSecurities = data.items || [];
  const companyOptions = $("employeeCompanyOptions");
  if (companyOptions) {
    const companies = [...new Set(state.manualSecurities
      .filter((item) => item.instrument_type === "EMPLOYEE_STOCK_OPTION" && item.company_name)
      .map((item) => item.company_name))].sort((a, b) => a.localeCompare(b));
    companyOptions.innerHTML = companies.map((company) => `<option value="${esc(company)}"></option>`).join("");
  }
  refreshManualSecuritySelects();
  renderManualSecuritiesList();
}

function filteredManualSecurities(items, query, type, sort, direction) {
  const search = String(query || "").trim().toLocaleLowerCase();
  const compare = (a, b) => String(a || "").localeCompare(String(b || ""), state.language === "he" ? "he" : "en", { numeric: true, sensitivity: "base" });
  const key = item => sort === "symbol" ? item.symbol : sort === "type" ? optionLabel(item.instrument_type) : (item.name || item.company_name || item.symbol);
  return items.filter(item => (!type || item.instrument_type === type) && (!search || [item.name, item.symbol, item.secondary_symbol, item.company_name, item.grant_id].some(value => String(value || "").toLocaleLowerCase().includes(search))))
    .sort((a, b) => (compare(key(a), key(b)) || compare(a.symbol, b.symbol) || compare(a.id, b.id)) * (direction === "desc" ? -1 : 1));
}

function renderManualSecuritiesList() {
  const list = $("manualSecuritiesList");
  if (!list) return;
  const scopedSecurities = employeeOptionsWorkflowActive()
    ? state.manualSecurities.filter((item) => item.instrument_type === "EMPLOYEE_STOCK_OPTION")
    : state.manualSecurities;
  const typeSelect = $("manualSecurityTypeFilter");
  if (typeSelect) {
    const selected = typeSelect.value;
    const types = [...new Set(scopedSecurities.map(item => item.instrument_type).filter(Boolean))];
    typeSelect.innerHTML = `<option value="">${esc(optionLabel("All types"))}</option>` + types.sort((a,b) => optionLabel(a).localeCompare(optionLabel(b), state.language)).map(type => `<option value="${esc(type)}">${esc(optionLabel(type))}</option>`).join("");
    typeSelect.value = types.includes(selected) ? selected : "";
  }
  const visibleSecurities = filteredManualSecurities(scopedSecurities, $("manualSecurityQuery")?.value, typeSelect?.value, $("manualSecuritySort")?.value, $("manualSecurityDirection")?.value);
  if ($("manualSecurityListStatus")) $("manualSecurityListStatus").textContent = `${visibleSecurities.length} / ${scopedSecurities.length} ${optionLabel("instruments")}`;
  list.innerHTML = visibleSecurities.length ? visibleSecurities.map((item) => {
    const attachmentRows = manualSecurityAttachmentRows(item);
    const removalDisabled = item.can_delete === false || attachmentRows.length > 0;
    const removalHelp = removalDisabled ? `
      <details class="row-action-help security-delete-help" style="--attachment-rows:${attachmentRows.length}">
        <summary aria-label="${esc(optionLabel("Why instrument removal is disabled"))}" title="${esc(optionLabel("Why instrument removal is disabled"))}">i</summary>
        <div class="row-action-help-popover" role="note">
          <strong>${esc(optionLabel("Cannot remove this instrument while data is attached."))}</strong>
          <span>${esc(optionLabel("Attached to this instrument"))}</span>
          <ul>${attachmentRows.map(([count, label]) => `<li><span>${esc(optionLabel(label))}</span><b>${esc(fmt(count, 0))}</b></li>`).join("")}</ul>
        </div>
      </details>` : "";
    return `
      <div class="stack-item management-item security-management-item">
        <div class="security-management-main">
          <b>${esc(item.instrument_type === "EMPLOYEE_STOCK_OPTION" ? (item.company_name || item.name) : `${item.symbol}${item.secondary_symbol ? ` · ${item.secondary_symbol}` : ""}`)}</b>
          <span>${esc(item.name || item.symbol)} · ${esc(optionLabel(item.instrument_type))} · ${item.instrument_type === "EMPLOYEE_STOCK_OPTION" ? `<span class="badge ${item.listing_status === "PUBLIC" ? "ok" : "warn"}">${esc(item.listing_status === "PUBLIC" ? `${item.public_symbol} · ${item.public_market}` : "Private Company")}</span>` : `${esc(item.stock_market)} · ${esc(currencyDisplayLabel(item.currency))}`}</span>
          <div class="sub">${esc(optionLabel(item.asset_class))}${item.grant_id ? ` · Grant ID ${esc(item.grant_id)}` : ""}${item.grant_date ? ` · Grant Date ${esc(formatDate(item.grant_date))}` : ""}${item.vesting_start_date ? ` · Vesting Start ${esc(formatDate(item.vesting_start_date))}` : ""}${item.underlying_symbol ? ` · Underlying ${esc(item.underlying_symbol)}` : ""}${item.option_type && item.instrument_type !== "EMPLOYEE_STOCK_OPTION" ? ` · ${esc(item.option_type)} option` : ""}${item.expiration_date ? ` · Exp ${esc(formatDate(item.expiration_date))}` : ""}${item.instrument_type === "BOND" ? ` · ${esc(t("Bond maturity date"))}: ${esc(item.maturity_date ? formatDate(item.maturity_date) : t("Not set"))}` : ""}${item.strike_price ? ` · Strike ${fmt(item.strike_price, 4)}` : ""}${item.instrument_type !== "EMPLOYEE_STOCK_OPTION" && item.contract_multiplier ? ` · Multiplier ${fmt(item.contract_multiplier, 4)}` : ""}${item.manual_share_value ? ` · Valuation ${money(item.manual_share_value, item.currency, 4)} on ${esc(formatDate(item.valuation_date))}` : ""}${item.comments ? ` · ${esc(item.comments)}` : ""}</div>
        </div>
        <div class="row-actions security-management-actions">
          ${["STOCK", "BOND"].includes(item.instrument_type) ? `<button class="secondary compact-button" type="button" data-security-detail-symbol="${esc(item.symbol)}" data-security-detail-market-key="${esc(item.stock_market || "MANUAL")}" data-security-detail-stock-market="${esc(item.stock_market || "MANUAL")}" data-security-detail-asset="${esc(item.asset_class || (item.instrument_type === "BOND" ? "FIXED_INCOME" : "EQUITY"))}" data-security-detail-currency="${esc(item.currency)}" data-security-detail-location="${esc(item.location || "")}" data-security-detail-name="${esc(item.name || item.symbol)}" aria-haspopup="dialog" aria-controls="securityDetailModal">${esc(t("Ratings"))}</button>` : ""}
          <button class="secondary compact-button" type="button" data-use-manual-security="${esc(item.id)}">${employeeOptionsWorkflowActive() ? "Add to account" : "Use"}</button>
          <button class="secondary compact-button" type="button" data-edit-manual-security="${esc(item.id)}">Edit</button>
          ${item.instrument_type === "EMPLOYEE_STOCK_OPTION" && item.listing_status !== "PUBLIC" ? `<button class="secondary compact-button" type="button" data-link-employee-listing="${esc(item.id)}">Link public listing</button>` : ""}
          ${item.instrument_type === "EMPLOYEE_STOCK_OPTION" ? `<button class="secondary compact-button" type="button" data-exercise-employee-option="${esc(item.id)}">Exercise</button>` : ""}
          <button class="secondary compact-button" type="button" data-delete-manual-security="${esc(item.id)}"${removalDisabled ? " disabled" : ""}>Remove</button>
          ${removalHelp}
        </div>
      </div>`;
  }).join("") : `<div class="empty">${scopedSecurities.length ? optionLabel("No instruments match the current filters.") : optionLabel(employeeOptionsWorkflowActive() ? "No employee option grants yet. Enter your first grant above." : "No defined instruments yet")}</div>`;
}

function syncEmployeeIssuerFromCompany() {
  const companyName = valueOf("manualCompanyName").toLocaleLowerCase();
  if (!companyName) return;
  const match = state.manualSecurities.find((item) => (
    item.instrument_type === "EMPLOYEE_STOCK_OPTION"
    && String(item.company_name || "").toLocaleLowerCase() === companyName
  ));
  if (!match) return;
  $("manualIssuerStatus").value = match.listing_status || "PRIVATE";
  $("manualSecuritySymbol").value = match.public_symbol || "";
  $("manualSecurityMarket").value = match.public_market || "";
  setCompanyLocationOptions(match.location || valueOf("manualSecurityLocation") || "USA");
  const matchCurrency = String(match.currency || "").toUpperCase();
  $("manualSecurityCurrency").value = SUPPORTED_MANAGEMENT_CURRENCIES.includes(matchCurrency)
    ? matchCurrency
    : preferredCurrencyForLocation(valueOf("manualSecurityLocation")) || "USD";
  $("manualShareValue").value = Number(match.manual_share_value || 0) > 0 ? match.manual_share_value : "";
  setDateField("manualValuationDate", match.valuation_date || "");
  setDateField("manualRestrictionEndDate", match.restriction_end_date || "");
  toggleManualInstrumentFields();
  $("manualSecurityStatus").textContent = `Using existing issuer details for ${match.company_name}. This grant remains separate.`;
}

function manualSecurityAttachmentRows(item) {
  return [
    ["transactions", "Security transactions"],
    ["price_history", "Saved price history"],
    ["events", "Security events"],
    ["equity_transitions", "Equity transitions"],
  ].map(([key, label]) => [Number(item.attachment_counts?.[key] || 0), label]).filter(([count]) => count > 0);
}

function clearManualSecurityForm() {
  state.editingManualSecurityId = "";
  [
    "manualSecuritySymbol", "manualSecondarySymbol", "manualSecurityName", "manualSecurityMarket", "manualCompanyName", "manualGrantId",
    "manualGrantDate", "manualVestingStartDate", "manualUnderlyingSymbol", "manualExpirationDate", "manualBondMaturityDate", "manualStrikePrice",
    "manualContractMultiplier", "manualTaxScheme", "manualShareValue", "manualValuationDate",
    "manualRestrictionEndDate", "manualSecurityComments",
  ].forEach((id) => { $(id).value = ""; });
  $("manualEarlyExercise").checked = false;
  $("manualIssuerStatus").value = "PRIVATE";
  $("manualInstrumentType").value = "STOCK";
  $("manualSecuritySymbol").disabled = false;
  $("manualSecurityMarket").disabled = false;
  $("saveManualSecurity").textContent = t("Save instrument");
  $("cancelManualSecurityEdit").hidden = false;
  toggleManualInstrumentFields();
}

function newManualSecurity() {
  if (!canWrite()) return;
  clearManualSecurityForm();
  $("instrumentDefinitionSection").hidden = false;
  $("instrumentDefinitionTitle").textContent = optionLabel("Add security manually");
  $("manualSecurityStatus").textContent = "";
  openModal("instrumentEditorModal");
}

function editManualSecurity(securityId) {
  if (!canWrite()) return;
  const item = instrumentById(securityId);
  if (!item) return;
  if (item.instrument_type === "EMPLOYEE_STOCK_OPTION") {
    if (!$("instrumentCatalogModal").hidden) closeModal($("instrumentCatalogModal"));
    setSecuritiesWorkflow("employee-options");
    openModal("securitiesModal", document.querySelector('[data-securities-workflow="employee-options"]'), { employeeOptionSecurityId: securityId });
    return;
  }
  state.editingManualSecurityId = item.id;
  $("manualSecuritySymbol").value = item.symbol || "";
  $("manualSecondarySymbol").value = item.secondary_symbol || "";
  $("manualSecurityName").value = item.name || "";
  $("manualSecurityMarket").value = item.stock_market || "";
  $("manualInstrumentType").value = item.instrument_type || "STOCK";
  $("manualSecurityCurrency").value = item.currency || "USD";
  setCompanyLocationOptions(item.location || "USA");
  $("manualUnderlyingSymbol").value = item.underlying_symbol || "";
  $("manualOptionType").value = item.option_type || "CALL";
  setDateField("manualExpirationDate", item.expiration_date || "");
  setDateField("manualBondMaturityDate", item.maturity_date || "");
  $("manualStrikePrice").value = Number(item.strike_price || 0) || "";
  $("manualContractMultiplier").value = Number(item.contract_multiplier || 0) || "";
  $("manualSecurityComments").value = item.comments || "";
  toggleManualInstrumentFields();
  const identityLocked = item.can_delete === false;
  $("manualSecuritySymbol").disabled = identityLocked;
  $("manualSecurityMarket").disabled = identityLocked;
  $("saveManualSecurity").textContent = t("Update instrument");
  $("cancelManualSecurityEdit").hidden = false;
  $("manualSecurityStatus").textContent = identityLocked
    ? t("Editing instrument. Its symbol and stock market stay locked while attached data exists.")
    : t("Editing instrument.");
  $("instrumentDefinitionSection").hidden = false;
  $("instrumentDefinitionTitle").textContent = optionLabel("Edit instrument");
  openModal("instrumentEditorModal");
}

async function saveManualSecurity() {
  if (!canWrite() || state.manualSecuritySaving) return;
  state.manualSecuritySaving = true;
  $("saveManualSecurity").disabled = true;
  try {
    await persistManualSecurity();
  } finally {
    state.manualSecuritySaving = false;
    $("saveManualSecurity").disabled = !canWrite();
  }
}

async function persistManualSecurity() {
  const editing = Boolean(state.editingManualSecurityId);
  const isEmployeeOption = valueOf("manualInstrumentType") === "EMPLOYEE_STOCK_OPTION";
  const listingStatus = valueOf("manualIssuerStatus") || "PRIVATE";
  const currency = valueOf("manualSecurityCurrency") || "USD";
  const primarySymbol = isEmployeeOption && listingStatus === "PRIVATE" ? "" : cleanSecuritySymbol(valueOf("manualSecuritySymbol"));
  const secondarySymbol = isEmployeeOption ? "" : cleanSecuritySymbol(valueOf("manualSecondarySymbol"));
  if (!SUPPORTED_MANAGEMENT_CURRENCIES.includes(currency)) {
    $("manualSecurityStatus").textContent = "Security currency must be ILS, USD, or EUR.";
    $("manualSecurityCurrency").focus();
    return;
  }
  if (secondarySymbol && secondarySymbol === primarySymbol) {
    $("manualSecurityStatus").textContent = "Secondary symbol must be different from the primary symbol.";
    $("manualSecondarySymbol").focus();
    return;
  }
  const maturityDate = valueOf("manualInstrumentType") === "BOND" ? bondMaturityDateInput("manualBondMaturityDate") : undefined;
  if (maturityDate === null) return;
  const payload = {
    maturity_date: maturityDate,
    id: state.editingManualSecurityId || undefined,
    symbol: primarySymbol,
    secondary_symbol: secondarySymbol,
    name: valueOf("manualSecurityName"),
    stock_market: isEmployeeOption && listingStatus === "PRIVATE" ? "" : valueOf("manualSecurityMarket"),
    instrument_type: valueOf("manualInstrumentType"),
    currency,
    location: valueOf("manualSecurityLocation") || "USA",
    underlying_symbol: cleanSecuritySymbol(valueOf("manualUnderlyingSymbol")),
    option_type: valueOf("manualOptionType"),
    expiration_date: dateValue("manualExpirationDate"),
    strike_price: valueOf("manualStrikePrice") || 0,
    contract_multiplier: valueOf("manualContractMultiplier") || 0,
    company_name: valueOf("manualCompanyName"),
    listing_status: listingStatus,
    public_symbol: listingStatus === "PUBLIC" ? cleanSecuritySymbol(valueOf("manualSecuritySymbol")) : "",
    public_market: listingStatus === "PUBLIC" ? valueOf("manualSecurityMarket") : "",
    grant_id: valueOf("manualGrantId"),
    grant_date: dateValue("manualGrantDate"),
    vesting_start_date: dateValue("manualVestingStartDate") || dateValue("manualGrantDate"),
    tax_scheme: valueOf("manualTaxScheme"),
    early_exercise_allowed: $("manualEarlyExercise").checked,
    manual_share_value: valueOf("manualShareValue") || undefined,
    valuation_date: dateValue("manualValuationDate"),
    restriction_end_date: dateValue("manualRestrictionEndDate"),
    comments: valueOf("manualSecurityComments"),
  };
  const saved = await api("/api/local/manual-securities", { method: "POST", body: JSON.stringify(payload) });
  $("manualSecurityStatus").textContent = isEmployeeOption
    ? `Grant details saved for ${saved.company_name || saved.symbol}. Complete the options and vesting step below.`
    : `${editing ? "Instrument updated" : "Instrument saved"}: ${saved.company_name || saved.symbol}${saved.grant_id ? ` · ${saved.grant_id}` : ""}`;
  state.editingManualSecurityId = saved.id;
  await loadManualSecurities();
  if (isEmployeeOption) clearManualSecurityForm();
  if (!isEmployeeOption) {
    state.manualSecuritySaved = true;
    closeModal($("instrumentEditorModal"));
    state.manualSecuritySaved = false;
  }
  if (isEmployeeOption) {
    $("securityKnownInstrument").value = saved.id;
    applyInstrumentToForm(saved, "security");
    const esopAccount = state.localAccounts.find((account) => String(account.type || "").toUpperCase() === "ESOP");
    if (esopAccount) $("securityAccount").value = esopAccount.id;
    setEmployeeOptionGuideStep(2);
    $("securityStatus").textContent = esopAccount
      ? "Grant selected. Enter the total options and confirm the vesting schedule."
      : "Grant details are saved. Create an ESOP account to add the options and vesting schedule.";
    requestAnimationFrame(() => {
      $("accountTransactionSection")?.scrollIntoView({ block: "start", behavior: "smooth" });
      $("securityQuantity")?.focus({ preventScroll: true });
    });
  }
  await loadPortfolio();
}

function openEmployeeListing(securityId) {
  const security = instrumentById(securityId);
  if (!security) return;
  state.activeEmployeeListingSecurityId = securityId;
  $("employeeListingSubtitle").textContent = `${security.company_name || security.name}${security.grant_id ? ` · Grant ${security.grant_id}` : ""}`;
  $("employeeListingSymbol").value = security.public_symbol || "";
  $("employeeListingMarket").value = security.public_market || "";
  setDateField("employeeListingDate", security.listing_date || todayString());
  setDateField("employeeListingRestrictionDate", security.restriction_end_date || "");
  $("employeeListingAllowManual").checked = false;
  $("employeeListingStatus").textContent = "Linking changes the issuer valuation source; the grant identity and vesting history remain unchanged.";
  openModal("employeeListingModal");
}

async function saveEmployeeListing() {
  const securityId = state.activeEmployeeListingSecurityId;
  if (!securityId) return;
  const result = await api(`/api/local/manual-securities/${encodeURIComponent(securityId)}/link-listing`, {
    method: "POST",
    body: JSON.stringify({
      public_symbol: cleanSecuritySymbol(valueOf("employeeListingSymbol")),
      public_market: valueOf("employeeListingMarket"),
      listing_date: dateValue("employeeListingDate"),
      restriction_end_date: dateValue("employeeListingRestrictionDate"),
      allow_manual: $("employeeListingAllowManual").checked,
    }),
  });
  $("employeeListingStatus").textContent = result.unchanged ? "This listing was already linked." : "Public listing linked. Existing grants and schedules were preserved.";
  await Promise.all([loadManualSecurities(), loadLocalSecurities(), loadPortfolio()]);
}

function openEmployeeExercise(securityId) {
  const security = instrumentById(securityId);
  if (!security) return;
  state.activeEmployeeExerciseSecurityId = securityId;
  refreshLocalAccountSelects();
  const esopAccount = state.localAccounts.find((account) => String(account.type || "").toUpperCase() === "ESOP");
  if (esopAccount) $("employeeExerciseAccount").value = esopAccount.id;
  $("employeeExerciseSubtitle").textContent = `${security.company_name || security.name}${security.grant_id ? ` · Grant ${security.grant_id}` : ""} · Strike ${money(security.strike_price || 0, security.currency || state.baseCurrency, 4)}`;
  $("employeeExerciseQuantity").value = "";
  $("employeeExerciseRatio").value = "1";
  $("employeeExerciseCostBasis").value = security.strike_price || "";
  setDateField("employeeExerciseDate", todayString());
  $("employeeExerciseComments").value = "";
  $("employeeExerciseStatus").textContent = security.early_exercise_allowed
    ? "Early exercise is enabled for this grant."
    : "Only options vested by the Exercise Date can be exercised.";
  openModal("employeeExerciseModal");
}

async function saveEmployeeExercise() {
  const securityId = state.activeEmployeeExerciseSecurityId;
  if (!securityId) return;
  const result = await api(`/api/local/manual-securities/${encodeURIComponent(securityId)}/exercise`, {
    method: "POST",
    body: JSON.stringify({
      account_db_id: valueOf("employeeExerciseAccount"),
      quantity: valueOf("employeeExerciseQuantity"),
      share_ratio: valueOf("employeeExerciseRatio") || 1,
      share_cost_basis: valueOf("employeeExerciseCostBasis"),
      exercise_date: dateValue("employeeExerciseDate"),
      comments: valueOf("employeeExerciseComments"),
    }),
  });
  $("employeeExerciseStatus").textContent = `Exercise recorded: ${fmt(result.option_quantity_exercised, 4)} options became ${fmt(result.share_quantity_acquired, 4)} shares. ${fmt(result.remaining_option_quantity, 4)} options remain.`;
  await Promise.all([loadManualSecurities(), loadLocalSecurities(), loadLocalPrices(), loadPortfolio()]);
}

function transactionVestingSummary(tx) {
  const tranches = Array.isArray(tx.vesting_schedule?.tranches) ? tx.vesting_schedule.tranches : [];
  if (tranches.length) {
    const first = tranches[0];
    const last = tranches[tranches.length - 1];
    return " · " + t("{count} vesting dates, {first}–{last}").replace("{count}", fmt(tranches.length, 0)).replace("{first}", formatDate(first.vest_date)).replace("{last}", formatDate(last.vest_date));
  }
  return tx.vest_date ? " · " + t("Vests {date}").replace("{date}", formatDate(tx.vest_date)) : "";
}

let transactionListView = { criteria: TransactionList.defaults(), applied: TransactionList.defaults(), accountLabels: new Map() };

function transactionListActionLabel(action) {
  return t({ BUY:"Buy", SELL:"Sell", SHORT:"Short", ADD:"Add", REMOVE:"Remove", DIVIDEND:"Dividend", INTEREST:"Interest", FEE:"Fee", CASH_IN:"Cash in", CASH_OUT:"Cash out" }[action] || action);
}

function resetTransactionFilters() {
  transactionListView = { criteria: TransactionList.defaults(), applied: TransactionList.defaults(), accountLabels: new Map() };
  if ($("transactionListFilters")) renderLocalTransactions();
}

function transactionListNumber(value, digits = 4) {
  return ["number", "string"].includes(typeof value) && String(value).trim() !== "" && Number.isFinite(Number(value))
    ? fmt(value, digits) : t("Not available");
}

function transactionListCashText(tx) {
  if (!["BUY", "SELL", "SHORT", "DIVIDEND", "INTEREST", "FEE", "CASH_IN", "CASH_OUT"].includes(tx.action)) return t("No cash movement");
  const known = value => ["number", "string"].includes(typeof value) && String(value).trim() !== "" && Number.isFinite(Number(value));
  if (!known(tx.quantity) || !known(tx.price)) return t("Cash movement unavailable");
  const impact = transactionCashImpact(tx);
  return Number.isFinite(impact) ? impact ? `${t("Cash")} ${signedMoney(impact, tx.currency)}` : t("No cash movement") : t("Cash movement unavailable");
}

function transactionTableHeader(key, label) {
  const sort = transactionListView.applied;
  const active = sort.sort === key;
  const next = active ? (sort.direction === "asc" ? "desc" : "asc") : (["date", "quantity"].includes(key) ? "desc" : "asc");
  const accessible = t(next === "asc" ? "Sort {column} ascending" : "Sort {column} descending").replace("{column}", t(label));
  return `<th scope="col" data-transaction-sort-column="${key}"${active ? ` aria-sort="${sort.direction === "asc" ? "ascending" : "descending"}"` : ""}><button id="transactionSort-${key}" class="transaction-table-sort" type="button" data-transaction-sort="${key}" aria-label="${esc(accessible)}"><span>${esc(t(label))}</span><span aria-hidden="true">${active ? sort.direction === "asc" ? "↑" : "↓" : "↕"}</span></button></th>`;
}

function transactionTableDetails(tx) {
  const metadata = [
    ["Stock market", tx.instrument_type === "EMPLOYEE_STOCK_OPTION" ? tx.listing_status === "PUBLIC" ? `${tx.public_symbol || ""} · ${tx.public_market || ""}` : t("Private company") : tx.stock_market],
    ["Asset class", tx.asset_class ? optionLabel(tx.asset_class) : ""],
    ["Instrument type", tx.instrument_type ? optionLabel(tx.instrument_type) : ""],
    ["Option type", tx.instrument_type !== "EMPLOYEE_STOCK_OPTION" && tx.option_type ? optionLabel(tx.option_type) : ""],
    ["Currency", tx.currency],
    ["Grant", tx.grant_id],
    ["Expiration", tx.expiration_date ? formatDate(tx.expiration_date) : ""],
    ["Bond maturity date", tx.maturity_date ? formatDate(tx.maturity_date) : ""],
    ["Vesting", transactionVestingSummary(tx).replace(/^ · /, "")],
    ["Strike price", tx.strike_price ? transactionListNumber(tx.strike_price) : ""],
    ["Purchase price", tx.purchase_price ? transactionListNumber(tx.purchase_price) : ""],
    ["Comments", tx.comments],
  ].filter(([, value]) => value !== null && value !== undefined && String(value).trim() !== "");
  if (!metadata.length) return "";
  const id = esc(encodeURIComponent(String(tx.id)));
  return `<details class="transaction-table-details" id="transactionDetails-${id}"><summary id="transactionDetailsToggle-${id}">${esc(t("Details"))}</summary><dl>${metadata.map(([label, value]) => `<div><dt>${esc(t(label))}</dt><dd>${esc(value)}</dd></div>`).join("")}</dl></details>`;
}

function transactionTableEnteredPrice(tx) {
  let unit = "", hint = t("Original recorded input. The unit price above is in the recorded currency per unit.");
  // Imported activity can preserve provider-specific raw inputs. Only apply the
  // manual-entry convention to records explicitly saved through that workflow.
  if (tx.source === "manual" && tx.location && window.PriceInputUnits) {
    const info = PriceInputUnits.describe({ location: tx.location, currency: tx.currency, assetClass: tx.asset_class, action: tx.action });
    unit = t(info.unitKey).replaceAll("{currency}", info.currency);
    hint = t(info.hintKey).replaceAll("{currency}", info.currency);
  }
  return `<small title="${esc(hint)}">${esc(t("Entered price"))}${unit ? ` (${esc(unit)})` : ""}: <bdi>${esc(transactionListNumber(tx.price_input))}</bdi></small>`;
}

function transactionTableRows(rows) {
  return rows.map(tx => {
    const employee = tx.instrument_type === "EMPLOYEE_STOCK_OPTION";
    const symbol = tx.symbol || tx.company_name || tx.security_name || t("Not available");
    const name = employee ? tx.company_name || tx.security_name || "" : tx.security_name || tx.company_name || "";
    const knownPrice = ["number", "string"].includes(typeof tx.price) && String(tx.price).trim() !== "" && Number.isFinite(Number(tx.price));
    const price = knownPrice ? money(tx.price, tx.currency, 4) : t("Not available");
    return `<tr data-transaction-id="${esc(tx.id)}">
      <td class="transaction-date"><bdi>${esc(TransactionList.dateKey(tx.trade_date) ? formatDate(tx.trade_date) : t("Not available"))}</bdi></td>
      <td class="transaction-action-cell">${esc(transactionListActionLabel(TransactionList.displayAction(tx)))}</td>
      <td class="transaction-security"><bdi class="transaction-security-symbol">${esc(symbol)}</bdi>${tx.secondary_symbol ? `<small><bdi>${esc(tx.secondary_symbol)}</bdi></small>` : ""}${name && name !== symbol ? `<small>${esc(name)}</small>` : ""}${transactionTableDetails(tx)}</td>
      <td class="transaction-account"><span>${esc(tx.management_company || "")}</span>${tx.account_id ? `<bdi>${esc(tx.account_id)}</bdi>` : ""}${!tx.management_company && !tx.account_id ? esc(t("Not available")) : ""}</td>
      <td class="transaction-quantity"><bdi>${esc(transactionListNumber(tx.quantity))}</bdi></td>
      <td class="transaction-unit-price"><bdi>${esc(price)}</bdi>${transactionTableEnteredPrice(tx)}</td>
      <td class="transaction-cash">${esc(transactionListCashText(tx))}</td>
      <td class="transaction-actions">${tx.transition_id
        ? `<span class="badge ok" title="${esc(t("Created by an audited employee-option lifecycle action"))}">${esc(t("Lifecycle transaction · read-only"))}</span>`
        : `<div class="transaction-row-actions"><button class="secondary compact-button" type="button"${canWrite() ? "" : " disabled"} data-edit-security="${esc(tx.id)}">${esc(t("Edit"))}</button><button class="secondary compact-button" type="button"${canWrite() ? "" : " disabled"} data-delete-security="${esc(tx.id)}">${esc(t("Delete"))}</button></div>`}</td>
    </tr>`;
  }).join("");
}

function transactionTableHtml(rows, emptyMessage) {
  return `<table id="savedTransactionsTable" class="saved-transactions-table"><caption class="sr-only">${esc(t("Saved transactions"))}</caption><colgroup><col class="transaction-col-date"><col class="transaction-col-action"><col class="transaction-col-security"><col class="transaction-col-account"><col class="transaction-col-quantity"><col class="transaction-col-price"><col class="transaction-col-cash"><col class="transaction-col-actions"></colgroup><thead><tr>
    ${transactionTableHeader("date", "Date")}${transactionTableHeader("action", "Action")}${transactionTableHeader("security", "Security")}${transactionTableHeader("account", "Account")}${transactionTableHeader("quantity", "Quantity")}<th scope="col">${esc(t("Unit price"))}</th><th scope="col">${esc(t("Cash movement"))}</th><th scope="col">${esc(t("Actions"))}</th>
    </tr></thead><tbody>${rows.length ? transactionTableRows(rows) : `<tr><td colspan="8" class="empty-cell">${esc(t(emptyMessage))}</td></tr>`}</tbody></table>`;
}

function renderLocalTransactions() {
  const list = $("securitiesList");
  if (!list) return;
  const previousFocus = list.contains(document.activeElement) ? document.activeElement : null;
  const scrollTop = list.scrollTop, scrollLeft = list.scrollLeft;
  const restore = preserveRenderedInteraction(list);
  const employeeOptions = employeeOptionsWorkflowActive();
  const all = employeeOptions
    ? state.localTransactions.filter(tx => tx.instrument_type === "EMPLOYEE_STOCK_OPTION")
    : state.localTransactions.filter(tx => !["account_loan", "cash_adjustment", "cash_activity"].includes(tx.source) && !["CASH_IN", "CASH_OUT"].includes(tx.action));
  const view = transactionListView, criteria = view.criteria;
  const toolbar = $("transactionListFilters");
  if (toolbar) toolbar.hidden = employeeOptions;
  if ($("transactionTableHint")) $("transactionTableHint").hidden = employeeOptions;
  const options = TransactionList.accountOptions(all, state.language);
  options.forEach(row => view.accountLabels.set(row.value, row.label));
  if (criteria.account && !options.some(row => row.value === criteria.account)) options.push({ value: criteria.account, label: view.accountLabels.get(criteria.account) || t("Selected account is unavailable") });
  const accountSelect = $("transactionFilterAccount");
  if (accountSelect) accountSelect.innerHTML = `<option value="">${esc(t("All accounts"))}</option>${options.map(row => `<option value="${esc(row.value)}">${esc(row.label || t("Account"))}</option>`).join("")}`;
  const fields = { account:"transactionFilterAccount", action:"transactionFilterAction", query:"transactionFilterQuery", from:"transactionFilterFrom", to:"transactionFilterTo" };
  Object.entries(fields).forEach(([key, id]) => { if ($(id) && $(id).value !== criteria[key]) $(id).value = criteria[key]; });
  const from = TransactionList.dateKey(criteria.from), to = TransactionList.dateKey(criteria.to);
  let validation = "";
  if ((criteria.from.trim() && !from) || (criteria.to.trim() && !to)) validation = "Enter valid From and To dates as dd/mm/yyyy. Previous results remain displayed.";
  else if (from && to && from > to) validation = "From date must be on or before To date. Previous results remain displayed.";
  for (const [id, raw, value] of [["transactionFilterFrom", criteria.from, from], ["transactionFilterTo", criteria.to, to]]) {
    const field = $(id);
    if (field) field.setAttribute("aria-invalid", String(Boolean(raw.trim() && !value) || Boolean(from && to && from > to)));
  }
  if (!validation) view.applied = { ...criteria, from, to };
  // Sorting is independent of date validation; retain the last valid membership.
  view.applied.sort = criteria.sort;
  view.applied.direction = criteria.direction;
  const visibleTransactions = employeeOptions ? all : TransactionList.filterAndSort(all, view.applied, state.language, { actionLabel: transactionListActionLabel });
  const status = $("transactionFilterStatus");
  if (status) status.hidden = employeeOptions;
  if (status) status.textContent = validation && !employeeOptions ? t(validation)
    : t("Showing {shown} of {total} saved transactions.").replace("{shown}", fmt(visibleTransactions.length, 0)).replace("{total}", fmt(all.length, 0));
  const emptyMessage = employeeOptions ? "No employee option activity saved yet" : all.length ? "No transactions match these filters. Reset filters to see all saved activity." : "No saved transactions.";
  list.innerHTML = transactionTableHtml(visibleTransactions, emptyMessage);
  restore();
  list.scrollTop = scrollTop;
  list.scrollLeft = scrollLeft;
  if (previousFocus && !previousFocus.isConnected && !list.contains(document.activeElement)) $("resetTransactionFilters")?.focus({ preventScroll: true });
}

document.addEventListener("input", event => {
  const key = { transactionFilterQuery:"query", transactionFilterFrom:"from", transactionFilterTo:"to" }[event.target.id];
  if (!key) return;
  transactionListView.criteria[key] = event.target.value;
  renderLocalTransactions();
});
document.addEventListener("change", event => {
  const key = { transactionFilterAccount:"account", transactionFilterAction:"action", transactionFilterFrom:"from", transactionFilterTo:"to" }[event.target.id];
  if (!key) return;
  transactionListView.criteria[key] = event.target.value;
  renderLocalTransactions();
});
document.addEventListener("click", event => {
  if (event.target.closest?.("#resetTransactionFilters")) resetTransactionFilters();
  const header = event.target.closest?.("[data-transaction-sort]");
  if (!header) return;
  const key = header.dataset.transactionSort;
  if (!["date", "action", "security", "account", "quantity"].includes(key)) return;
  const criteria = transactionListView.criteria;
  criteria.direction = criteria.sort === key ? criteria.direction === "asc" ? "desc" : "asc" : ["date", "quantity"].includes(key) ? "desc" : "asc";
  criteria.sort = key;
  renderLocalTransactions();
});

async function loadLocalSecurities() {
  const ownerId = currentUser()?.id;
  await loadManualSecurities();
  if (currentUser()?.id !== ownerId) return;
  const data = await api("/api/local/securities");
  if (currentUser()?.id !== ownerId) return;
  state.localTransactions = data.items || [];
  refreshMarketOptions();
  if (state.items?.length) renderAnalytics(state.items);
  renderLocalTransactions();
  renderAlarms();
  loadEquityCompQuotes().catch(reportBackgroundError);
}

function resetTransactionEntry() {
  if (state.transactionEntry) state.transactionEntry.version += 1;
  state.transactionEntry = null;
  const modal = $("transactionEntryModal"), parent = $(modal?.dataset.parentModalId);
  if (parent) { parent.inert = false; parent.removeAttribute("aria-hidden"); }
  if (modal) { modal.hidden = true; delete modal.dataset.parentModalId; }
  clearSecurityForm();
}

function renderTransactionEntry() {
  const ui = state.transactionEntry || {};
  const busy = Boolean(ui.loading || ui.saving);
  $("accountTransactionSection").querySelectorAll("input, select, button").forEach((node) => { node.disabled = busy || !canWrite(); });
  $("transactionEntryModal").querySelectorAll("button[data-close]").forEach((node) => { node.disabled = Boolean(ui.saving); });
  $("accountTransactionSection").setAttribute("aria-busy", String(busy));
  $("saveSecurity").disabled = busy || ui.unknownSave || ui.ready === false || !canWrite();
  $("saveSecurity").textContent = t(ui.saving ? "Saving transaction…" : state.editingTransactionId ? "Update transaction" : "Save transaction");
  $("cancelSecurityEdit").textContent = t("Cancel");
}

async function openTransactionEntry({ transactionId = "", instrumentId = "", returnFocus = document.activeElement } = {}) {
  if (!canWrite() || state.auth.forcedPasswordChange || currentUser()?.must_change_password || state.transactionEntry?.saving) return;
  const transaction = transactionId ? state.localTransactions.find((item) => item.id === transactionId) : null;
  setSecuritiesWorkflow(transaction?.instrument_type === "EMPLOYEE_STOCK_OPTION" ? "employee-options" : "general");
  const ui = state.transactionEntry ||= { version: 0 };
  const version = ++ui.version;
  ui.loading = true; ui.saving = false; ui.ready = false; ui.unknownSave = false;
  clearSecurityForm();
  $("securityAction").value = "BUY";
  setDateField("securityDate", todayString());
  $("securityAssetClass").value = "EQUITY";
  $("securityStatus").textContent = t("Loading transaction details…");
  $("transactionEntryTitle").textContent = t(transactionId ? "Edit transaction" : "New transaction");
  openModal("transactionEntryModal", returnFocus);
  renderTransactionEntry();
  try {
    await Promise.all([loadLocalAccounts(), loadManualSecurities()]);
    if (state.transactionEntry !== ui || ui.version !== version || $("transactionEntryModal").hidden) return;
    if (transactionId && !state.localTransactions.some((item) => item.id === transactionId)) {
      ui.loading = false;
      $("securityStatus").textContent = t("This transaction is no longer available. Close the entry window and reload Transactions.");
      renderTransactionEntry();
      return;
    }
    if (instrumentId && !instrumentById(instrumentId)) {
      ui.loading = false;
      $("securityStatus").textContent = t("This instrument is no longer available. Close the entry window and reload Securities.");
      renderTransactionEntry();
      return;
    }
    if (transactionId) fillSecurityTransaction(transactionId);
    else if (instrumentId) {
      const item = instrumentById(instrumentId);
      applyInstrumentToForm(item, "security");
      $("securityKnownInstrument").value = item?.id || "";
    }
    $("securityStatus").textContent = "";
    ui.loading = false;
    ui.ready = true;
    renderTransactionEntry();
    requestAnimationFrame(() => {
      if (ui.version === version && !$("transactionEntryModal").hidden) $(instrumentId || transactionId ? "securityQuantity" : "securityAccount").focus({ preventScroll: true });
    });
  } catch {
    if (state.transactionEntry !== ui || ui.version !== version || $("transactionEntryModal").hidden) return;
    ui.loading = false;
    $("securityStatus").textContent = t("Could not load transaction details. Close and reopen the entry window to retry.");
    renderTransactionEntry();
    $("saveSecurity").disabled = true;
  }
}

async function saveSecurity() {
  const ui = state.transactionEntry ||= { version: 0 };
  if (ui.saving || ui.loading || ui.ready === false || ui.unknownSave || !canWrite() || state.auth.forcedPasswordChange || currentUser()?.must_change_password || $("transactionEntryModal").hidden) return;
  const instrumentType = selectedTransactionInstrumentType();
  const usesSchedule = instrumentType === "EMPLOYEE_STOCK_OPTION" && valueOf("securityAction") === "ADD" && valueOf("securityVestingStyle") === "SCHEDULE";
  const maturityDate = valueOf("securityAssetClass") === "BOND" ? bondMaturityDateInput("securityBondMaturityDate") : undefined;
  if (maturityDate === null) return;
  const payload = {
    maturity_date: maturityDate,
    account_db_id: valueOf("securityAccount"),
    security_id: valueOf("securityKnownInstrument"),
    action: valueOf("securityAction"),
    symbol: cleanSecuritySymbol(valueOf("securitySymbol")),
    stock_market: valueOf("securityMarket"),
    asset_class: valueOf("securityAssetClass"),
    quantity: valueOf("securityQuantity"),
    price_input: valueOf("securityPrice"),
    vest_date: usesSchedule ? "" : dateValue("securityVestDate"),
    vesting_schedule: usesSchedule ? vestingScheduleFromForm() : {},
    purchase_price: valueOf("securityPurchasePrice"),
    strike_price: valueOf("securityStrikePrice"),
    trade_date: dateValue("securityDate") || todayString(),
    allow_manual: $("securityAllowManual").checked,
    comments: valueOf("securityComments"),
  };
  ui.saving = true;
  renderTransactionEntry();
  const editingId = state.editingTransactionId, ownerId = currentUser()?.id;
  try {
    const path = editingId ? `/api/local/securities/${encodeURIComponent(editingId)}` : "/api/local/securities";
    await api(path, { method: editingId ? "PUT" : "POST", body: JSON.stringify(payload) });
  } catch (error) {
    if (state.transactionEntry !== ui || currentUser()?.id !== ownerId) return;
    ui.saving = false;
    ui.unknownSave = !Number.isFinite(error.status) || error.status >= 500;
    $("securityStatus").textContent = t(ui.unknownSave
      ? "The save result is unknown. Close this window and check saved transactions before entering it again."
      : "Could not save transaction. Review the fields and try again.");
    renderTransactionEntry();
    return;
  }
  if (state.transactionEntry !== ui || currentUser()?.id !== ownerId) return;
  ui.saving = false;
  closeModal($("transactionEntryModal"));
  $("securitiesListStatus").textContent = t(editingId ? "Security transaction updated" : "Security transaction saved");
  try {
    await Promise.all([loadLocalSecurities(), loadPortfolio()]);
  } catch {
    if (state.transactionEntry !== ui || currentUser()?.id !== ownerId) return;
    $("securitiesListStatus").textContent = t("Transaction saved. Reopen Transactions or use Refresh to reload the displayed data.");
  }
}

async function loadEvents() {
  let data;
  try { data = await api("/api/local/events"); }
  catch (error) {
    state.alarmsLoadFailed = true;
    renderAlarms();
    throw error;
  }
  state.localEvents = data.items || [];
  state.eventDividendSettings = data.dividends || {};
  state.alarmsLoadFailed = false;
  state.alarmsEventsLoaded = true;
  renderEvents();
  renderAlarms();
  focusEventRow();
}

function renderEvents() {
  const settings = state.eventDividendSettings || {};
  const status = $("eventsStatus");
  if (status) {
    status.textContent = `${t("Dividend scan starts")} ${formatDate(settings.start_date || "")} · ${t("Tax")} ${pct(Number(settings.tax_rate || 0) * 100)} · ${t("Next scan")}: ${settings.next_run ? formatDate(String(settings.next_run).slice(0, 10)) : t("Not scheduled")}`;
  }
  const list = $("eventsList");
  if (!list) return;
  list.innerHTML = state.localEvents.length ? state.localEvents.map((event) => {
    const currency = event.currency || state.baseCurrency;
    const details = event.details || {};
    const statusLabel = { processed: "Payment recorded", pending: "Pending", failed: "Failed", skipped: "Skipped" }[event.status] || "Status unavailable";
    const account = event.account_label && event.account_label !== event.account_db_id ? event.account_label : t("Account unavailable");
    const facts = [account];
    if (Number(details.shares) > 0) facts.push(`${t("Shares")}: ${fmt(Number(details.shares), 3)}`);
    if (Number(details.gross_per_share) > 0) facts.push(`${t("Dividend per share")}: ${money(Number(details.gross_per_share), currency, 4)}`);
    facts.push(`${t("Gross")}: ${money(event.gross_amount || 0, currency, 2)}`, `${t("Tax")}: ${money(event.tax_amount || 0, currency, 2)}`);
    return `
    <div class="stack-item management-item event-item ${state.focusedEventId === event.id ? "focused-event" : ""}" data-event-id="${esc(event.id)}">
      <b>${esc(t(event.type === "DIVIDEND" ? "Dividend" : "Event"))} ${esc(event.symbol || "")}</b>
      <span>${esc(formatDate(event.event_date))} · ${esc(t(statusLabel))} · ${t("Net")}: ${money(event.net_amount || 0, currency, 2)}</span>
      ${event.transaction_id ? `<button class="secondary compact-button" type="button" data-edit-security="${esc(event.transaction_id)}">${t("Edit transaction")}</button>` : ""}
      <div class="sub">${esc(facts.join(" · "))}</div>
    </div>
  `;
  }).join("") : `<div class="empty">${t("No events yet")}</div>`;
}

async function runDividendEvents() {
  $("eventsStatus").textContent = t("Scanning dividends");
  const result = await api("/api/local/events/dividends/run", { method: "POST", body: "{}" });
  state.localEvents = result.items || [];
  $("eventsStatus").textContent = t(`Checked ${result.checked} holdings · ${result.processed} processed · ${result.pending} pending · ${result.skipped} skipped`);
  await Promise.all([loadEvents(), loadLocalSecurities(), loadPortfolio({ refresh: true })]);
}

function eventDaysFromToday(eventDate) {
  const iso = parseDateInput(eventDate);
  if (!iso) return 0;
  const [year, month, day] = iso.split("-").map(Number);
  const eventUtc = Date.UTC(year, month - 1, day);
  const todayIso = todayString();
  const [todayYear, todayMonth, todayDay] = todayIso.split("-").map(Number);
  const todayUtc = Date.UTC(todayYear, todayMonth - 1, todayDay);
  return Math.round((eventUtc - todayUtc) / 86400000);
}

function alarmText(template, values = {}) {
  return t(template).replace(/\{(\w+)\}/gu, (placeholder, key) => Object.hasOwn(values, key) ? String(values[key]) : placeholder);
}

function alarmValue(value) {
  return `\u2066${value}\u2069`;
}

function alarmDueText(days, date) {
  if (days === 0) return t("today");
  if (days === 1) return t("in 1 day");
  if (days > 1) return alarmText("in {days} days", { days: fmt(days, 0) });
  return alarmText("on {date}", { date: alarmValue(formatDate(date)) });
}

function dividendAlarmMessage(event) {
  const details = event.details || {};
  const currency = event.currency || state.baseCurrency;
  const perShare = Number(details.gross_per_share || 0);
  const shares = Number(details.shares || 0);
  const perShareText = perShare > 0 ? alarmText("{amount} per share", { amount: alarmValue(money(perShare, currency, 4)) }) : t("per-share amount not available");
  const shareText = shares > 0 ? alarmText(shares === 1 ? "{count} share" : "{count} shares", { count: alarmValue(fmt(shares, 3)) }) : t("shares not available");
  const values = {
    symbol: alarmValue(event.symbol),
    perShare: perShareText,
    shares: shareText,
    net: alarmValue(money(event.net_amount || 0, currency, 2)),
    gross: alarmValue(money(event.gross_amount || 0, currency, 2)),
    tax: alarmValue(money(event.tax_amount || 0, currency, 2)),
    date: alarmValue(formatDate(event.event_date)),
  };
  const days = eventDaysFromToday(event.event_date);
  const validDate = /^\d{4}-\d{2}-\d{2}$/.test(String(event.event_date || "")) && Number.isFinite(Date.parse(`${event.event_date}T00:00:00Z`)) && new Date(`${event.event_date}T00:00:00Z`).toISOString().slice(0, 10) === event.event_date;
  if (!validDate) return { tone: "unconfirmed", title: `${event.symbol} · ${t("Dividend schedule unavailable")}`,
    body: t("Review the event date and payment status in the saved event and broker statement."), meta: t("Date unavailable") };
  if (!["pending", "processed"].includes(event.status)) {
    const title = event.status === "failed" ? "Dividend recording failed" : event.status === "skipped" ? "Dividend not recorded" : "Dividend status unavailable";
    return { tone: "unconfirmed", title: `${event.symbol} · ${t(title)}`,
      body: t("The saved event does not confirm a recorded payment. Review the event and broker statement."),
      meta: alarmText("Payment date {date} · Gross {gross}", values) };
  }
  if (event.status === "pending") {
    values.due = alarmDueText(days, event.event_date);
    return {
      tone: !validDate || days < 0 ? "unconfirmed" : "future",
      title: alarmText("{symbol} dividend is expected {due}", values),
      body: alarmText("Expected {perShare}. Estimated net total {net} after {tax} tax for {shares}.", values),
      meta: alarmText("Payment date {date} · Gross {gross}", values),
    };
  }
  return {
    tone: "paid",
    title: alarmText("{symbol} dividend payment recorded", values),
    body: event.transaction_id && Number(event.net_amount) > 0
      ? alarmText("Recorded {net} in local cash from {perShare} for {shares}.", values)
      : t("A dividend payment is recorded locally. Check the event for its cash entry."),
    meta: alarmText("Payment date {date} · Gross {gross} · Tax {tax}", values),
  };
}

function dividendAlarms() {
  return (state.localEvents || [])
    .filter((event) => event.type === "DIVIDEND")
    .map((event) => ({ event, ...dividendAlarmMessage(event) }))
    .sort((a, b) => {
      if (a.event.status !== b.event.status) return a.event.status === "pending" ? -1 : 1;
      return String(a.event.event_date || "").localeCompare(String(b.event.event_date || ""));
    });
}

function vestingAlarms() {
  const leadDays = normalizedVestingAlertDays(state.vestingAlertDays);
  const lots = [
    ...equityCompLots("rsu", state.items || []).map((lot) => ({ ...lot, kind: "rsu" })),
    ...equityCompLots("option", state.items || []).map((lot) => ({ ...lot, kind: "option" })),
  ];
  return lots
    .filter((lot) => lot.vestDate)
    .map((lot) => ({ lot, days: eventDaysFromToday(lot.vestDate) }))
    .filter(({ days }) => days >= 0 && days <= leadDays)
    .map(({ lot, days }) => {
      const singular = Number(lot.quantity) === 1;
      const values = { symbol: alarmValue(lot.symbol), quantity: alarmValue(fmt(lot.quantity, 2)), due: alarmDueText(days, lot.vestDate), date: alarmValue(formatDate(lot.vestDate)), days: leadDays };
      const title = lot.kind === "rsu" ? "{symbol} RSU vesting {due}" : "{symbol} stock option vesting {due}";
      const body = lot.kind === "rsu"
        ? singular ? "{quantity} RSU is scheduled to vest." : "{quantity} RSUs are scheduled to vest."
        : singular ? "{quantity} stock option is scheduled to vest." : "{quantity} stock options are scheduled to vest.";
      return {
        kind: "vesting",
        tone: "vesting",
        transactionId: lot.transactionId,
        trancheSequence: lot.trancheSequence,
        title: alarmText(title, values),
        body: alarmText(body, values),
        meta: alarmText("Vest Date: {date} · {days}-day notice window", values),
        sortDate: lot.vestDate,
      };
    })
    .sort((a, b) => String(a.sortDate).localeCompare(String(b.sortDate)) || a.title.localeCompare(b.title));
}

function bondMaturityAlarms(now = new Date()) {
  const parts = new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Jerusalem", year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(now);
  const part = type => parts.find(value => value.type === type)?.value;
  const today = `${part("year")}-${part("month")}-${part("day")}`;
  const unique = new Map();
  for (const item of state.allPortfolioItems || state.items || []) {
    const holding = item.holding || {};
    const maturity = parseDateInput(holding.maturity_date);
    if (String(holding.asset_class).toUpperCase() !== "BOND" || !Number.isFinite(holding.quantity) || holding.quantity <= 1e-9 || !maturity || maturity > today) continue;
    const market = holdingMarketKey(holding);
    const key = [holding.account_id, holding.symbol, market].join("|");
    if (unique.has(key)) continue;
    unique.set(key, { kind: "maturity", tone: "red", key, holding, maturityDate: maturity,
      title: alarmText("{symbol} bond maturity requires action", { symbol: alarmValue(holding.symbol) }),
      body: alarmText("{quantity} units are still recorded. Record the redemption or sale after checking the broker statement.", { quantity: alarmValue(fmt(holding.quantity, 4)) }),
      meta: alarmText("Maturity: {date} · {account}", { date: alarmValue(formatDate(maturity)), account: alarmValue(holding.account || holding.account_id) }) });
  }
  return [...unique.values()].sort((a, b) => a.maturityDate.localeCompare(b.maturityDate) || a.key.localeCompare(b.key));
}

async function openBondMaturityAlarm(key, returnFocus = document.activeElement) {
  const alarm = bondMaturityAlarms().find(item => item.key === key);
  if (!alarm) { renderAlarms(); return; }
  closeModal($("alarmsModal"));
  const h = alarm.holding;
  await openPositionTransactionHistory({ positionAction: canWrite() ? "SELL" : "", positionHistorySymbol: h.symbol,
    positionHistoryMarket: holdingMarketKey(h), positionHistoryAccountId: h.account_id,
    positionHistoryAccount: h.account, positionHistoryCurrency: h.currency,
    positionHistoryQuantity: h.quantity, positionHistoryAsset: h.asset_class, positionHistoryLocation: h.country || h.location }, returnFocus);
}

function alarmDismissalId(alarm) {
  if (alarm.kind === "vesting") {
    return ["vesting", alarm.transactionId, alarm.trancheSequence || 1, alarm.sortDate].join(":");
  }
  const event = alarm.event || {};
  return ["dividend", event.id || [event.symbol, event.event_date, event.status].join(":")].join(":");
}

function currentAlarms({ includeDismissed = false } = {}) {
  const dismissed = new Set(state.dismissedAlarmIds);
  const visible = (alarms) => includeDismissed
    ? alarms
    : alarms.filter((alarm) => !dismissed.has(alarmDismissalId(alarm)));
  return {
    dividends: visible(dividendAlarms()),
    vesting: visible(vestingAlarms()),
  };
}

function clearAlarms() {
  return clearSelectedAlarms({ all: true });
}

function renderAlarms() {
  const { dividends, vesting } = currentAlarms();
  const extras = typeof visiblePriorityAlarms === "function" ? visiblePriorityAlarms() : [];
  const alarms = [...vesting, ...dividends, ...extras, ...(typeof bondMaturityAlarms === "function" ? bondMaturityAlarms() : [])];
  if (typeof alarmAppearance === "function") alarms.sort((a, b) => ALARM_PRIORITY[alarmAppearance(a).tone] - ALARM_PRIORITY[alarmAppearance(b).tone]);
  const count = $("alarmsCount");
  if (count) count.textContent = String(alarms.length);
  const button = $("alarmsButton");
  if (button) button.classList.toggle("has-alarms", alarms.length > 0);
  const notes = typeof renderAlarmPriority === "function" ? renderAlarmPriority(alarms) : [];
  const clearButton = $("clearAlarms");
  if (clearButton) clearButton.disabled = !alarms.some(alarm => alarm.kind !== "maturity") || !canWrite() || Boolean(state.alarmClearPending);
  const status = $("alarmsStatus");
  if (status) {
    const summary = alarms.length ? alarmText("Alarms: {count}", { count: alarms.length }) : state.clearedAlarmCount
      ? alarmText(state.clearedAlarmCount === 1 ? "{count} alarm cleared. New alarms will still appear." : "{count} alarms cleared. New alarms will still appear.", { count: state.clearedAlarmCount })
      : t("No current alarms.");
    status.textContent = [...notes, ...(notes.length && !alarms.length ? [] : [summary])].join(" · ");
  }
  if ($("vestingAlertDays")) $("vestingAlertDays").value = String(state.vestingAlertDays);
  if ($("alarmSettingsStatus")) {
    const notice = state.vestingNoticeSaved
      ? state.vestingAlertDays === 1 ? "Vesting alerts will appear {days} day before vesting." : "Vesting alerts will appear {days} days before vesting."
      : state.vestingAlertDays === 1 ? "Showing vest dates up to {days} day in advance." : "Showing vest dates up to {days} days in advance.";
    $("alarmSettingsStatus").textContent = alarmText(notice, { days: state.vestingAlertDays });
  }
  const list = $("alarmsList");
  if (!list) return;
  const restoreInteraction = typeof preserveRenderedInteraction === "function" ? preserveRenderedInteraction(list) : () => {};
  const scroller = list.closest?.(".modal-card");
  const scrollTop = scroller?.scrollTop;
  list.innerHTML = alarms.length ? alarms.map(renderAlarmListItem).join("")
    : `<div class="empty">${esc(notes.length ? notes.join(" ") : t("No current alarms."))}</div>`;
  restoreInteraction();
  if (scroller && Number.isFinite(scrollTop)) scroller.scrollTop = scrollTop;
  if ($("alarmRiskModal")?.hidden === false) renderAlarmRiskDetails(extras.find(alarm => alarm.key === $("alarmRiskModal").dataset.alarmKey));
}

function focusEventRow() {
  if (!state.focusedEventId) return;
  const row = [...document.querySelectorAll("[data-event-id]")]
    .find((item) => item.dataset.eventId === state.focusedEventId);
  if (!row) return;
  row.classList.add("focused-event");
  row.scrollIntoView({ block: "center", behavior: "smooth" });
}

function openDividendAlarm(eventId) {
  state.focusedEventId = eventId;
  const alarmsModal = $("alarmsModal");
  if (alarmsModal && !alarmsModal.hidden) closeModal(alarmsModal);
  openModal("eventsModal", document.activeElement, { dividendsSection: "events" });
  setTimeout(focusEventRow, 100);
}

function openVestingAlarm(transactionId) {
  const alarmsModal = $("alarmsModal");
  if (alarmsModal && !alarmsModal.hidden) closeModal(alarmsModal);
  const transaction = state.localTransactions.find((item) => item.id === transactionId);
  setSecuritiesWorkflow(transaction?.instrument_type === "EMPLOYEE_STOCK_OPTION" ? "employee-options" : "general");
  openModal("securitiesModal");
  if (transactionId) editSecurityTransaction(transactionId);
}

async function loadLocalPrices() {
  await loadManualSecurities();
  const data = await api("/api/local/prices");
  state.localPrices = data.items || [];
  renderPriceFocusBar();
  renderBondReference("prices");
  if (state.items?.length) renderAnalytics(state.items);
  const visiblePrices = state.localPrices.filter(priceMatchesFocus);
  $("pricesList").innerHTML = visiblePrices.length ? visiblePrices.map((price) => `
    <div class="stack-item management-item">
      <b>${esc(price.symbol)}</b>
      <span>${esc(formatDate(price.price_date))} · ${fmt(price.price_input, 4)} (${esc(currencyDisplayLabel(price.currency))} ${fmt(price.price, 4)})</span>
      <button class="secondary compact-button" type="button" data-delete-price="${esc(price.id)}">${esc(t("Remove"))}</button>
      <div class="sub">${esc(price.stock_market)} · ${esc(price.asset_class)} · ${esc(countryDisplayLabel(price.location))} · ${esc(priceEvidenceText(price))}</div>
    </div>
  `).join("") : `<div class="empty">${esc(t(state.priceFocus ? "No saved history for this security yet" : "No saved prices yet"))}</div>`;
}

async function savePrice() {
  const ui = state.priceEntry, owner = currentUser()?.id;
  if (!canWrite() || ui.saving || currentUser()?.must_change_password) return;
  const invalid = !valueOf("priceSymbol") ? ["priceSymbol", "Enter a security symbol."]
    : !valueOf("priceMarket") ? ["priceMarket", "Enter a stock market."]
    : !valueOf("priceInput") || !Number.isFinite(Number(valueOf("priceInput"))) ? ["priceInput", "Enter a finite historical price."]
    : Number(valueOf("priceInput")) < 0 ? ["priceInput", "Enter a historical price of zero or more."]
    : !dateValue("priceDate") ? ["priceDate", "Enter a valid observation date (dd/mm/yyyy)."]
    : dateValue("priceDate") > todayString() ? ["priceDate", "Use an observation date on or before today."] : null;
  $("priceEntryForm").querySelectorAll("[aria-invalid]").forEach((control) => control.removeAttribute("aria-invalid"));
  if (invalid) {
    $("priceEntryStatus").textContent = t(invalid[1]);
    $(invalid[0]).setAttribute("aria-invalid", "true");
    $(invalid[0]).focus();
    return;
  }
  const payload = {
    symbol: cleanSecuritySymbol(valueOf("priceSymbol")),
    stock_market: valueOf("priceMarket"),
    asset_class: valueOf("priceAssetClass"),
    location: valueOf("priceLocation") || "USA",
    currency: valueOf("priceCurrency") || "USD",
    price_input: valueOf("priceInput"),
    price_date: dateValue("priceDate"),
    comments: valueOf("priceComments"),
  };
  ui.saving = true;
  $("priceEntryStatus").textContent = t("Saving historical price…");
  renderPriceEntryState();
  try {
    await api("/api/local/prices", { method: "POST", body: JSON.stringify(payload) });
    if (state.priceEntry !== ui || currentUser()?.id !== owner) return;
    ui.saving = false;
    ui.initialized = false;
    renderPriceEntryState();
    closeModal($("priceEntryModal"));
    $("priceStatus").textContent = t("Historic price saved");
    ["priceSymbol", "priceMarket", "priceInput", "priceComments"].forEach((id) => { $(id).value = ""; });
    const results = await Promise.allSettled([loadLocalPrices(), loadPortfolio()]);
    if (state.priceEntry === ui && currentUser()?.id === owner && results.some((result) => result.status === "rejected")) {
      $("priceStatus").textContent = t("Price saved. Some displayed data could not reload. Reopen Prices or use dashboard Refresh to retry.");
    }
  } catch {
    if (state.priceEntry !== ui || currentUser()?.id !== owner) return;
    $("priceEntryStatus").textContent = t("The price could not be saved. Your draft is kept. Try again.");
  } finally {
    if (state.priceEntry === ui) { ui.saving = false; renderPriceEntryState(); }
  }
}

// Report totals must never silently treat unlike currencies as equivalent.
function reportAmount(value, currency, target = state.baseCurrency) {
  if (value === null || value === undefined || !Number.isFinite(Number(value))) return null;
  if (!currency || !target) return null;
  if (currency === target) return Number(value);
  if (Number(value) === 0) return 0;
  const direct = Number(state.fxRates[`${currency}/${target}`]);
  const reverse = Number(state.fxRates[`${target}/${currency}`]);
  if (Number.isFinite(direct) && direct > 0) return Number(value) * direct;
  if (Number.isFinite(reverse) && reverse > 0) return Number(value) / reverse;
  if (currency !== state.baseCurrency && target !== state.baseCurrency) {
    const baseValue = reportAmount(value, currency, state.baseCurrency);
    return baseValue === null ? null : reportAmount(baseValue, state.baseCurrency, target);
  }
  return null;
}

function reportSum(values) {
  return values.some((value) => value === null) ? null : sum(values);
}

function reportMoney(value, currency = state.baseCurrency) {
  return value === null ? t("Not available") : money(value, currency, 0);
}

function reportAccountAmounts(account, currency = state.baseCurrency) {
  const cash = reportAmount(account.cash, account.currency, currency);
  const securities = reportSum((account.holdings || []).map((holding) => reportAmount(holding.market_value, holding.currency || account.currency, currency)));
  const profit = reportSum((account.holdings || []).map((holding) => reportAmount(holding.profit, holding.currency || account.currency, currency)));
  const loan=account.loan_summary;
  const nativeLoans=Object.hasOwn(account,"loan_summary")
    ?loan?.complete===true && loan.currency===account.currency && typeof loan.total_due==="number" && Number.isFinite(loan.total_due) && loan.total_due>=0?loan.total_due:null
    :Object.hasOwn(account,"loan_liability")?account.loan_liability:0;
  const loans=reportAmount(nativeLoans,account.currency,currency);
  return { cash, securities, profit, loans, value: reportSum([cash, securities,loans===null?null:-loans]) };
}

const TRADE_HISTORY_ISSUES = Object.freeze({
  imported_position_date_unknown: "Purchase date unavailable — imported position snapshot",
  opening_date_unknown: "Opening date is unavailable",
  unsupported_instrument: "P/L is unavailable for this instrument type",
  trade_date_unknown: "A transaction date is unavailable",
  zero_duration: "Daily and yearly P/L are unavailable for a same-day position",
  valuation_before_as_of: "Valuation uses the saved price date shown in Details",
  missing_valuation: "No suitable saved price is available",
  transfer_without_profit: "A transfer or removal does not establish sale profit",
  incomplete_cost_basis: "The recorded position or cost basis is incomplete",
  ambiguous_cash_allocation: "Some income or fees cannot be assigned to this holding period",
  invalid_transaction: "An invalid transaction needs review",
  unsupported_action: "An unsupported transaction action needs review",
  unallocated_cash_entry: "Income or fees recorded while no position was open remain unallocated",
  transfer_without_position: "A removal has no recorded open position",
  excess_closing_quantity: "A closing quantity exceeds the recorded position",
});

function tradeHistoryIssueText(issue) {
  return t(TRADE_HISTORY_ISSUES[issue] || "Some history data is incomplete");
}

function tradeHistoryAmount(value, currency) {
  return value === null || value === undefined || !Number.isFinite(Number(value))
    ? t("Not available") : money(value, currency, 2);
}

function tradeHistoryActionLabel(action) {
  const labels = { BUY: "Buy", SELL: "Sell", ADD: "Add", REMOVE: "Remove", SHORT: "Short", DIVIDEND: "Dividend", INTEREST: "Interest", FEE: "Fee", CASH_IN: "Cash balance increase", CASH_OUT: "Cash balance decrease" };
  return t(labels[action] || "Other activity");
}

function tradeHistorySourceLabel(source) {
  const key = String(source || "").toLowerCase();
  if (key.endsWith("_import")) return t("Imported");
  if (key === "manual") return t("Manual");
  if (key === "dividend_scan") return t("Automatic dividend");
  if (key === "employee_option_exercise") return t("Option exercise");
  return t("Recorded locally");
}

function positionAccountMatchesScope(account) {
  const type = valueOf("positionAccountType");
  const personId = valueOf("positionPerson");
  if (type && account.type !== type) return false;
  if (!personId) return true;
  const member = (state.positionsPeople || []).find((person) => person.id === personId);
  const normalize = (name) => String(name || "").trim().replace(/\s+/g, " ").toLocaleLowerCase();
  const name = member ? normalize(memberLabel(member)) : "";
  return (account.persons || []).some((person) => String(person.member_id || "") === personId
    || (!person.member_id && name && normalize(person.name) === name));
}

function positionAccountMatchesFilters(accountId) {
  const selected = valueOf("positionAccount");
  if (selected && accountId !== selected) return false;
  if (!valueOf("positionAccountType") && !valueOf("positionPerson")) return true;
  const account = (state.positionsAccounts || []).find((row) => row.id === accountId);
  return Boolean(account && positionAccountMatchesScope(account));
}

function refreshPositionAccountSelect() {
  const select = $("positionAccount");
  const current = select.value;
  select.innerHTML = `<option value="">${esc(t("All matching accounts"))}</option>`
    + (state.positionsAccounts || []).filter(positionAccountMatchesScope).map(accountOptionHtml).join("");
  if ([...select.options].some((option) => option.value === current)) select.value = current;
  select.title = select.selectedOptions?.[0]?.textContent || "";
}

function positionStockKey(row) {
  const asset = ["STOCK", "RSU"].includes(row.asset_class) ? "EQUITY" : row.asset_class || "";
  return JSON.stringify([row.symbol || "", row.stock_market || "", row.currency || "", asset, row.security_id || ""]);
}

function refreshPositionStockSelect() {
  const select = $("positionStock"), current = select.value;
  const securities = new Map();
  (state.tradeHistory?.items || []).filter((row) => positionAccountMatchesFilters(row.account_id)).forEach((row) => {
    const key = positionStockKey(row);
    if (!securities.has(key)) securities.set(key, row);
  });
  const rows = [...securities.entries()].sort((a, b) => String(a[1].symbol).localeCompare(String(b[1].symbol), locale()) || a[0].localeCompare(b[0]));
  const labels = rows.map(([, row]) => [row.symbol, row.name !== row.symbol ? row.name : "", row.stock_market, currencyDisplayLabel(row.currency), optionLabel(row.asset_class)].filter(Boolean).join(" · "));
  select.innerHTML = `<option value="">${esc(t("All securities"))}</option>` + rows.map(([key, row], index) => {
    const duplicate = labels.indexOf(labels[index]) !== labels.lastIndexOf(labels[index]);
    const label = labels[index] + (duplicate ? ` · ${t("Instrument")}: ${row.security_id || t("Not available")}` : "");
    return `<option value="${esc(key)}">${esc(label)}</option>`;
  }).join("");
  if ([...select.options].some((option) => option.value === current)) select.value = current;
  select.title = select.selectedOptions?.[0]?.textContent || "";
}

function refreshPositionFilterOptions() {
  const populate = (id, options, all) => {
    const select = $(id), current = select.value;
    select.innerHTML = `<option value="">${esc(t(all))}</option>` + options.map(([value, label]) => `<option value="${esc(value)}">${esc(label)}</option>`).join("");
    if ([...select.options].some((option) => option.value === current)) select.value = current;
  };
  populate("positionPerson", (state.positionsPeople || []).map((person) => [person.id, memberLabel(person)]), "All people");
  const types = [...new Set(["Investment", ...(state.positionsAccounts || []).map((account) => account.type)])].filter(Boolean);
  populate("positionAccountType", types.map((type) => [type, optionLabel(type)]), "All account categories");
  refreshPositionAccountSelect();
  refreshPositionStockSelect();
}

function positionMonetarySort(key = valueOf("positionSort")) {
  return ["total_profit", "realized_profit", "unrealized_profit", "profit_per_day", "profit_per_year"].includes(key);
}

function filteredTradeHistoryItems() {
  const status = valueOf("tradeHistoryPositionStatus") || "all";
  const query = valueOf("tradeHistorySearch").toLocaleLowerCase();
  const stock = valueOf("positionStock");
  const key = valueOf("positionSort") || "opened_date";
  const direction = valueOf("positionSortDirection") === "asc" ? 1 : -1;
  const numeric = ["duration_days", "total_profit", "realized_profit", "unrealized_profit", "profit_per_day", "profit_per_year"].includes(key);
  const rows = (state.tradeHistory?.items || []).filter((item) => (
    positionAccountMatchesFilters(item.account_id)
    && (!stock || positionStockKey(item) === stock)
    && (status === "all" || item.status === status)
    && (!query || [item.symbol, item.name, item.account_label, item.stock_market,
      formatDate(item.opened_date || ""), formatDate(item.closed_date || "")]
      .some((part) => String(part || "").toLocaleLowerCase().includes(query)))
  ));
  return rows.sort((a, b) => {
    const valid = (value) => value !== null && value !== undefined && value !== "" && (!numeric || Number.isFinite(Number(value)));
    const sortValue = (row) => key === "status" ? t(row.status === "closed" ? "Closed position" : "Open position")
      : key === "currency" ? currencyDisplayLabel(row.currency) : row[key];
    const av = sortValue(a), bv = sortValue(b);
    if (valid(av) !== valid(bv)) return valid(av) ? -1 : 1;
    if (positionMonetarySort(key) && a.currency !== b.currency) return String(a.currency || "").localeCompare(String(b.currency || ""));
    const order = !valid(av) ? 0 : numeric ? Number(av) - Number(bv) : String(av).localeCompare(String(bv), locale());
    return order * direction || String(a.symbol || "").localeCompare(String(b.symbol || ""), locale()) || String(a.id || "").localeCompare(String(b.id || ""));
  });
}

function updatePositionFilters({ scopeChanged = false, accountChanged = false } = {}) {
  if (scopeChanged) refreshPositionAccountSelect();
  if (scopeChanged || accountChanged) refreshPositionStockSelect();
  state.tradeHistoryPage = 1;
  renderTradeHistory();
  $("tradeHistoryTable").scrollTop = 0;
}

function resetPositionFilters() {
  $("positionPerson").value = "";
  $("positionAccountType").value = "Investment";
  $("positionAccount").value = "";
  $("positionStock").value = "";
  $("tradeHistoryPositionStatus").value = "all";
  $("tradeHistorySearch").value = "";
  $("positionSort").value = "opened_date";
  $("positionSortDirection").value = "desc";
  updatePositionFilters({ scopeChanged: true });
}

function setPositionColumnSort(key) {
  const select = $("positionSort");
  if (![...select.options].some((option) => option.value === key)) return;
  $("positionSortDirection").value = select.value === key
    ? (valueOf("positionSortDirection") === "asc" ? "desc" : "asc")
    : (["symbol", "name", "account_label", "currency", "stock_market", "status"].includes(key) ? "asc" : "desc");
  select.value = key;
  updatePositionFilters();
  $("tradeHistoryTable").querySelector(`[data-position-sort="${key}"]`)?.focus({ preventScroll: true });
}

async function loadTradeHistory() {
  const version = (state.tradeHistoryRequestVersion || 0) + 1;
  state.tradeHistoryRequestVersion = version;
  state.tradeHistoryLoading = true;
  state.tradeHistoryError = false;
  renderTradeHistory();
  try {
    const [data, accounts, people] = await Promise.all([
      api("/api/local/trade-history"), api("/api/local/accounts"), api("/api/local/family-members"),
    ]);
    if (version !== state.tradeHistoryRequestVersion) return;
    state.tradeHistory = data;
    state.positionsAccounts = accounts.items || [];
    state.positionsPeople = people.items || [];
    refreshPositionFilterOptions();
    state.tradeHistoryPage = 1;
  } catch (_error) {
    if (version !== state.tradeHistoryRequestVersion) return;
    state.tradeHistory = null;
    state.tradeHistoryError = true;
  } finally {
    if (version === state.tradeHistoryRequestVersion) {
      state.tradeHistoryLoading = false;
      renderTradeHistory();
    }
  }
}

function renderTradeHistory() {
  const status = $("tradeHistoryStatus");
  const table = $("tradeHistoryTable");
  const unallocated = $("tradeHistoryUnallocated");
  $("retryTradeHistory").hidden = !state.tradeHistoryError;
  $("exportTradeHistoryCsv").disabled = true;
  $("positionSortNote").hidden = !positionMonetarySort();
  if (state.tradeHistoryLoading) {
    status.textContent = t("Loading recorded trade history…");
    table.innerHTML = "";
    unallocated.innerHTML = "";
    return;
  }
  if (state.tradeHistoryError) {
    status.textContent = t("Could not load trade history. Retry to load this section.");
    table.innerHTML = "";
    unallocated.innerHTML = "";
    return;
  }
  const data = state.tradeHistory;
  if (!data) return;
  const rows = filteredTradeHistoryItems();
  const pageSize = 20;
  const pages = Math.max(1, Math.ceil(rows.length / pageSize));
  const page = Math.min(Math.max(Number(state.tradeHistoryPage || 1), 1), pages);
  state.tradeHistoryPage = page;
  $("exportTradeHistoryCsv").disabled = !rows.length;
  status.textContent = `${rows.length} ${t("Holding periods")} · ${t("As of")} ${formatDate(data.as_of_date)} · ${t("Saved local prices")}`;
  const headers = ["Security / account", "Position status", "Opened / closed", "Total P/L", "P/L per day", "P/L per year", "Actions"];
  const sortFields = [
    [["symbol", "Security"], ["name", "Security name"], ["account_label", "Account name"], ["currency", "Currency"], ["stock_market", "Market"]],
    [["status", "Position status"]],
    [["opened_date", "Opened"], ["closed_date", "Closed"], ["duration_days", "Days held"]],
    [["total_profit", "Total P/L"], ["realized_profit", "Realized P/L"], ["unrealized_profit", "Unrealized P/L"]],
    [["profit_per_day", "P/L per day"]], [["profit_per_year", "P/L per year"]], [],
  ];
  const sortKey = valueOf("positionSort"), ascending = valueOf("positionSortDirection") === "asc";
  const heading = (header, index) => {
    const fields = sortFields[index], active = fields.some(([key]) => key === sortKey);
    const buttons = fields.map(([key, label]) => {
      const selected = key === sortKey;
      const text = ["symbol", "name", "account_label", "currency", "stock_market", "status"].includes(key);
      const nextDirection = selected ? (ascending ? "Descending" : "Ascending") : text ? "Ascending" : "Descending";
      return `<button class="position-sort-button${selected ? " active" : ""}" type="button" data-position-sort="${key}" aria-pressed="${selected}" aria-label="${esc(`${t("Sort by")} ${t(label)} · ${t(nextDirection)}`)}">${esc(t(label))}<span aria-hidden="true">${selected ? (ascending ? "↑" : "↓") : "↕"}</span></button>`;
    }).join("");
    return `<th scope="col"${active ? ` aria-sort="${ascending ? "ascending" : "descending"}"` : ""}>${fields.length > 1 ? `<span class="position-header-label">${esc(t(header))}</span>` : ""}${buttons ? `<div class="position-header-sorts">${buttons}</div>` : esc(t(header))}</th>`;
  };
  const cell = (label, content, extra = "") => `<td data-label="${esc(t(label))}"${extra}>${content}</td>`;
  table.innerHTML = rows.length ? `<table class="holdings-table compact-report-table trade-history-table"><thead><tr>${headers.map(heading).join("")}</tr></thead><tbody>${rows.slice((page - 1) * pageSize, page * pageSize).map((row) => `<tr>
    ${cell("Security / account", `<b>${esc(row.symbol)}</b>${row.name && row.name !== row.symbol ? `<small>${esc(row.name)}</small>` : ""}<small>${esc(row.account_label)}</small><small>${esc(currencyDisplayLabel(row.currency))} · ${esc(row.stock_market)}</small>`)}
    ${cell("Position status", `<span class="badge ${row.status === "closed" ? "ok" : "partial"}">${esc(t(row.status === "closed" ? "Closed position" : "Open position"))}</span>${row.issues?.length ? `<small title="${esc(row.issues.map(tradeHistoryIssueText).join(" · "))}">${esc(t("Limited data"))} · ${row.issues.length}</small>` : ""}`)}
    ${cell("Opened / closed", `<span>${esc(t("Opened"))}: ${esc(row.opened_date ? formatDate(row.opened_date) : t("Not available"))}</span><small>${esc(t("Closed"))}: ${esc(row.closed_date ? formatDate(row.closed_date) : t(row.status === "open" ? "Still open" : "Not available"))}</small><small>${esc(t("Days held"))}: ${esc(row.duration_days ?? t("Not available"))}</small>`)}
    ${cell("Total P/L", `<b class="${row.total_profit > 0 ? "positive" : row.total_profit < 0 ? "negative" : ""}">${esc(tradeHistoryAmount(row.total_profit, row.currency))}</b><small>${esc(t("Realized P/L"))}: ${esc(tradeHistoryAmount(row.realized_profit, row.currency))}</small><small>${esc(t("Unrealized P/L"))}: ${esc(tradeHistoryAmount(row.unrealized_profit, row.currency))}</small>`)}
    ${["profit_per_day", "profit_per_year"].map((key, index) => cell(headers[index + 4], esc(tradeHistoryAmount(row[key], row.currency)), ` class="${row[key] > 0 ? "positive" : row[key] < 0 ? "negative" : ""}"`)).join("")}
    ${cell("Actions", `<button class="secondary compact-button" type="button" data-trade-history-details="${esc(row.id)}" aria-label="${esc(t("Position history details"))}: ${esc(row.symbol)} · ${esc(row.account_label)}">${esc(t("Details"))}</button>`)}
  </tr>`).join("")}</tbody></table>${pages > 1 ? `<div class="trade-history-pagination"><button type="button" class="secondary compact-button" data-trade-history-page="-1"${page === 1 ? " disabled" : ""}>${esc(t("Previous"))}</button><span>${esc(t("Page"))} ${page} / ${pages}</span><button type="button" class="secondary compact-button" data-trade-history-page="1"${page === pages ? " disabled" : ""}>${esc(t("Next"))}</button></div>` : ""}`
    : `<div class="empty">${esc(t(data.items?.length ? "No positions match these history filters" : "No recorded position history is available"))}${data.items?.length ? `<button class="secondary compact-button" type="button" data-reset-position-filters>${esc(t("Reset filters"))}</button>` : ""}</div>`;
  const query = valueOf("tradeHistorySearch").toLocaleLowerCase();
  const selectedStock = valueOf("positionStock");
  const entries = (data.unallocated_transactions || []).filter((entry) => positionAccountMatchesFilters(entry.account_id) && (!selectedStock || positionStockKey(entry) === selectedStock) && (!query || String(entry.symbol || "").toLocaleLowerCase().includes(query)));
  const reportIssues = [...new Set(entries.flatMap((entry) => entry.issues || []))];
  unallocated.innerHTML = reportIssues.length || entries.length ? `<details class="trade-history-data-note"><summary>${esc(t("History data notes"))}${entries.length ? ` · ${entries.length} ${esc(t("Unallocated activities"))}` : ""}</summary>${reportIssues.map((issue) => `<p class="section-note">${esc(tradeHistoryIssueText(issue))}</p>`).join("")}${entries.map((entry) => `<p class="section-note"><b>${esc(entry.symbol)}</b> · ${esc(entry.trade_date ? formatDate(entry.trade_date) : t("Not available"))} · ${esc(tradeHistoryActionLabel(entry.action))} · ${esc(tradeHistoryAmount(Number.isFinite(entry.quantity) && Number.isFinite(entry.price) ? entry.quantity * entry.price : null, entry.currency))}</p>`).join("")}</details>` : "";
}

function openTradeHistoryDetails(id, trigger) {
  const row = state.tradeHistory?.items?.find((item) => item.id === id);
  if (!row) return;
  state.tradeHistoryDetail = row;
  renderTradeHistoryDetails(row);
  $("positionsModal").inert = true;
  $("positionsModal").setAttribute("aria-hidden", "true");
  openModal("tradeHistoryDetailModal", trigger, { focusId: "tradeHistoryDetailTitle" });
}

function renderTradeHistoryDetails(row) {
  $("tradeHistoryDetailTitle").textContent = `${row.symbol} · ${t("Position history details")}`;
  $("tradeHistoryDetailSubtitle").textContent = [row.account_label, currencyDisplayLabel(row.currency),
    t(row.side === "short" ? "Short position" : "Long position"), t(row.status === "closed" ? "Closed position" : "Open position"),
    `${t("Opened")}: ${row.opened_date ? formatDate(row.opened_date) : t("Not available")}`,
    `${t("Closed")}: ${row.closed_date ? formatDate(row.closed_date) : t(row.status === "open" ? "Still open" : "Not available")}`].join(" · ");
  $("tradeHistoryDetailSummary").innerHTML = [
    ["Days held", row.duration_days ?? t("Not available")],
    ["Units remaining", fmt(row.quantity_remaining, 4)],
    ["Trading realized P/L", tradeHistoryAmount(row.realized_trading_profit, row.currency)],
    ["Recorded income", tradeHistoryAmount(row.income, row.currency)],
    ["Recorded fees", tradeHistoryAmount(row.fees, row.currency)],
    ["Unrealized P/L", tradeHistoryAmount(row.unrealized_profit, row.currency)],
    ["Total P/L", tradeHistoryAmount(row.total_profit, row.currency)],
    ["P/L per day", tradeHistoryAmount(row.profit_per_day, row.currency)],
    ["P/L per year", tradeHistoryAmount(row.profit_per_year, row.currency)],
    ["Price date", row.valuation_date ? formatDate(row.valuation_date) : t("Not applicable")],
  ].map(([label, value]) => `<div class="stat"><span>${esc(t(label))}</span><b dir="auto">${esc(value)}</b></div>`).join("");
  $("tradeHistoryDetailIssues").textContent = (row.issues || []).map(tradeHistoryIssueText).join(" · ");
  const headers = ["Date", "Action", "Units", "Unit price", "Total", "Source", "Journal"];
  $("tradeHistoryDetailTransactions").innerHTML = `<table class="holdings-table compact-report-table trade-history-table"><thead><tr>${headers.map((header) => `<th scope="col">${esc(t(header))}</th>`).join("")}</tr></thead><tbody>${(row.transactions || []).map((tx) => {
    const quantity = tx.allocated_quantity ?? tx.quantity;
    const values = [tx.trade_date ? formatDate(tx.trade_date) : t("Not available"), tradeHistoryActionLabel(tx.action), fmt(quantity, 4),
      tx.price === null || tx.price === undefined ? t("Not available") : money(tx.price, tx.currency || row.currency, 4),
      tradeHistoryAmount(Number.isFinite(quantity) && Number.isFinite(tx.price) ? quantity * tx.price : null, tx.currency || row.currency),
      tradeHistorySourceLabel(tx.source)];
    return `<tr>${values.map((value, index) => `<td data-label="${esc(t(headers[index]))}">${esc(value)}</td>`).join("")}<td data-label="${esc(t("Journal"))}">${investmentJournalTrade(tx, row.account_id) ? `<button class="secondary compact-button" type="button" data-trading-journal="${esc(tx.id)}">${esc(t("Journal"))}</button>` : "—"}</td></tr>`;
  }).join("")}</tbody></table>`;
}

function tradeHistoryCsvCell(value) {
  let text = value === null || value === undefined ? "" : String(value);
  if (typeof value !== "number" && /^\s*[=+\-@]/.test(text)) text = `'${text}`;
  return `"${text.replaceAll('"', '""')}"`;
}

function exportTradeHistoryCsv() {
  const rows = filteredTradeHistoryItems();
  if (!rows.length) return;
  const headers = ["Symbol", "Account", "Currency", "Position status", "Opened", "Closed", "Days held", "Realized P/L", "Unrealized P/L", "Total P/L", "P/L per day", "P/L per year", "History data notes"];
  const lines = [headers.map(t), ...rows.map((row) => [row.symbol, row.account_label, currencyDisplayLabel(row.currency),
    t(row.status === "closed" ? "Closed position" : "Open position"), row.opened_date ? formatDate(row.opened_date) : "", row.closed_date ? formatDate(row.closed_date) : "", row.duration_days,
    row.realized_profit, row.unrealized_profit, row.total_profit, row.profit_per_day, row.profit_per_year, (row.issues || []).map(tradeHistoryIssueText).join(" · ")])];
  const blob = new Blob(["\uFEFF", lines.map((line) => line.map(tradeHistoryCsvCell).join(",")).join("\r\n")], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `trade-history-${formatDate(state.tradeHistory.as_of_date).replaceAll("/", "-")}.csv`;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

function renderReportSummary(report) {
  const profitCell = (value, label, display) => {
    const tone = Number.isFinite(value) ? value > 0 ? "positive" : value < 0 ? "negative" : "" : "";
    const text = Number.isFinite(value) ? (value > 0 ? "+" : "") + display(value) : t("Not available");
    return `<td data-label="${esc(t(label))}"><bdi class="${tone}" dir="ltr">${esc(text)}</bdi></td>`;
  };
  const accountDetails = report.account_details || [];
  const amounts = accountDetails.map((account) => reportAccountAmounts(account));
  const reportCash = reportSum(amounts.map((account) => account.cash));
  const reportSecurities = reportSum(amounts.map((account) => account.securities));
  const reportProfit = reportSum(amounts.map((account) => account.profit));
  const reportLoans=reportSum(amounts.map(account=>account.loans));
  const total = reportSum(amounts.map(account=>account.value));
  const funds = accountDetails.flatMap((account) => (account.funds || []).map((fund) => ({...fund, currency: account.currency})));
  const fundAmount = reportSum(funds.map((fund) => reportAmount(fund.amount, fund.currency)));
  const monthlyPension = reportSum(funds.filter((fund) => fund.kind === "Pension").map((fund) => reportAmount(fund.monthly_estimate, fund.currency)));
  $("reportsSummary").innerHTML = [
    [reportLoans!==0?"Net equity":"Cash + securities", total, "Excludes linked fund records"],
    ...(reportLoans!==0?[["Recorded loans",reportLoans,"Liabilities deducted from net account value"]]:[]),
    ["Cash", reportCash, "Recorded account cash"],
    ["Securities", reportSecurities, "Value of open positions"],
    ["P/L on open positions", reportProfit, "Realized + unrealized P/L attached to open positions; excludes closed positions and dividends"],
  ].map(([label, value, note]) => `<div class="stat"><span>${esc(t(label))}</span><b dir="auto">${esc(reportMoney(value))}</b><small>${esc(t(note))}</small></div>`).join("");
  $("reportValuationNote").textContent = total === null || reportProfit === null || fundAmount === null || monthlyPension === null
    ? t("Some totals are unavailable because an exchange rate or amount is missing. Account details retain their original currencies.")
    : `${t("Summary currency")}: ${currencyDisplayLabel(state.baseCurrency)} · ${t("Converted using current exchange rates")}`;
  $("reportRetirementSummary").innerHTML = funds.length ? `<div><b>${esc(t("Linked long-term funds"))}</b><span>${esc(t("Shown separately; not added to cash + securities to avoid double counting"))}</span></div><dl><div><dt>${esc(t("Recorded fund balances"))}</dt><dd>${esc(reportMoney(fundAmount))}</dd></div><div><dt>${esc(t("Monthly pension estimate"))}</dt><dd>${esc(reportMoney(monthlyPension))}</dd></div></dl>` : "";
  $("reportsDetails").innerHTML = accountDetails.length ? accountDetails.map((account, index) => {
    const owners = (account.persons || []).map(personLabel).join(", ") || optionLabel("No assigned people");
    const holdings = account.holdings || [];
    const funds = account.funds || [];
    const native = reportAccountAmounts(account, account.currency);
    return `
      <details class="report-account-card"${index === 0 ? " open" : ""}>
        <summary>
          <span><b>${esc(cleanSourceLabel(account.label) || account.id)}</b><small>${esc(optionLabel(account.type))} · ${esc(countryDisplayLabel(account.location))} · ${esc(owners)}</small></span>
          <strong>${reportMoney(native.value, account.currency)}</strong>
        </summary>
        <div class="report-account-content">
          <dl class="report-account-facts">
            <div><dt>Cash</dt><dd>${money(account.cash, account.currency, 0)}</dd></div>
            <div><dt>Securities</dt><dd>${reportMoney(native.securities, account.currency)}</dd></div>
            ${native.loans!==0?`<div><dt>${esc(t("Recorded loans"))}</dt><dd>${reportMoney(native.loans,account.currency)}</dd></div>`:""}
            <div><dt>${esc(t("P/L on open positions"))}</dt><dd>${reportMoney(native.profit, account.currency)}</dd></div>
            <div><dt>Holdings</dt><dd>${esc(holdings.length)}</dd></div>
          </dl>
          <div class="table-wrap report-holdings-table">
            ${holdings.length ? `<table class="holdings-table compact-report-table">
              <thead><tr><th class="report-holding-symbol">Symbol</th><th>Name</th><th>Asset class</th><th>Quantity</th><th>Value</th><th>${esc(t("P/L on open positions"))}</th><th>${esc(t("Unrealized P/L %"))}</th></tr></thead>
              <tbody>${holdings.map((holding) => {
                const symbol = String(holding.symbol || "").trim();
                const name = String(holding.name || "").trim();
                const hasName = name && name.toUpperCase() !== symbol.toUpperCase();
                return `<tr>
                <td class="report-holding-symbol" data-label="${esc(t("Symbol"))}"><bdi><b>${esc(symbol)}</b></bdi></td>
                <td data-label="${esc(t("Name"))}"><bdi${hasName ? " data-i18n-skip" : ""}>${esc(hasName ? name : t("Not available"))}</bdi></td>
                <td data-label="${esc(t("Asset class"))}">${esc(optionLabel(holding.asset_class || ""))}</td>
                <td data-label="${esc(t("Quantity"))}">${fmt(holding.quantity, 3)}</td>
                <td data-label="${esc(t("Value"))}">${money(holding.market_value, holding.currency || account.currency, 0)}</td>
                ${profitCell(holding.profit, "P/L on open positions", (value) => money(value, holding.currency || account.currency, 0))}
                ${profitCell(holding.unrealized_profit_percent, "Unrealized P/L %", (value) => fmt(value, 2) + "%")}
              </tr>`;
              }).join("")}</tbody>
            </table>` : '<div class="empty">No holdings in this account</div>'}
          </div>
          ${funds.length ? `<div class="report-account-funds"><h4>Linked long-term funds</h4>${funds.map((fund) => `
            <span><b>${esc(fund.fund_name || fund.pension_id || fund.kind)}</b><small>${esc(optionLabel(fund.kind))} · ${money(fund.amount, account.currency, 0)}</small></span>`).join("")}</div>` : ""}
        </div>
      </details>`;
  }).join("") : '<div class="empty report-empty-state"><b>No accounts match these filters</b><span>Try All people, All matching accounts, or clear the location filter.</span></div>';
  const totalsBy = (field) => {
    const groups = new Map();
    accountDetails.forEach((account, index) => {
      const label = account[field] || "Unknown";
      if (!groups.has(label)) groups.set(label, []);
      groups.get(label).push(amounts[index].value);
    });
    return [...groups].map(([label, values]) => [label, reportSum(values)]);
  };
  const breakdown = (items, formatLabel) => items
    .sort((left, right) => (right[1] ?? -Infinity) - (left[1] ?? -Infinity))
    .map(([label, value]) => `<div class="report-breakdown-row"><span>${esc(formatLabel(label))}</span><b>${esc(reportMoney(value))}${total > 0 && value !== null ? `<small>${pct(value / total * 100)}</small>` : ""}</b></div>`)
    .join("") || `<div class="empty">${esc(t("No report data"))}</div>`;
  $("reportsByType").innerHTML = breakdown(totalsBy("type"), optionLabel);
  $("reportsByLocation").innerHTML = breakdown(totalsBy("location"), countryDisplayLabel);
  if (report.performance) renderPeriodPerformance(report.performance);
  renderReportScopeSummary(report);
}

function reportPerformanceReason(reason) {
  const reasonLabels = {
    opening_history_missing: "Opening value is missing",
    closing_history_missing: "Closing value is missing",
    unclassified_cash_adjustment: "Classify balance adjustments in Cash history",
    unclassified_position_change: "A position changed without a recorded cash movement",
    missing_historical_fx: "Historical exchange rates are missing",
    non_positive_capital: "Weighted invested capital is zero or negative",
    invalid_cash_history: "Cash history contains invalid entries",
    loan_balance_change: "A loan balance change needs reconciliation",
    linked_fund_statements_required: "Linked fund accounts need account statements at both dates",
    mixed_transaction_currencies: "The account history uses multiple currencies",
  };
  return t(reasonLabels[reason] || "Additional history is needed");
}

function renderPeriodPerformance(performance) {
  const root = $("reportPerformance");
  const restore = preserveRenderedInteraction(root);
  const { accounts, total, currency_totals: subtotals, opening_date: openingDate, date_from: fromDate, date_to: toDate } = performance;
  if (!accounts?.length) {
    root.innerHTML = `<p class="section-note">${esc(t("No accounts match these filters"))}</p>`;
    return;
  }
  const amount = (value, currency) => Number.isFinite(value) && currency ? money(value, currency, 2) : t("Not available");
  const cell = (value, text) => `<td><bdi class="${value > 0 ? "positive" : value < 0 ? "negative" : ""}">${esc(text)}</bdi></td>`;
  const row = (item, name, highlight = false) => {
    const key = highlight ? "total" : item.account_id ? `account-${item.account_id}` : `currency-${item.currency}`;
    const reasons = [...new Set((item.reasons || []).map(reportPerformanceReason))];
    const details = [["Opening equity", item.opening_value], ["Net capital flows", item.net_flows], ["Closing equity", item.closing_value]];
    return `<tr${highlight ? ' class="report-performance-total"' : ""}><th scope="row"><span>${esc(name)}</span>${item.currency ? ` <small class="report-performance-currency" dir="ltr">${esc(item.currency)}</small>` : ""}
      ${reasons.length ? `<ul class="report-performance-reasons">${reasons.map((reason) => `<li>${esc(reason)}</li>`).join("")}</ul>` : ""}
      ${details.some(([, value]) => Number.isFinite(value)) ? `<details id="report-performance-${esc(key)}" class="report-performance-details"><summary data-performance-account-id="${esc(key)}">${esc(t("Calculation details"))}</summary><dl>${details.map(([label, value]) =>
        `<div><dt>${esc(t(label))}</dt><dd><bdi>${esc(amount(value, item.currency))}</bdi></dd></div>`).join("")}</dl></details>` : ""}</th>
        ${cell(item.profit, amount(item.profit, item.currency))}
        ${cell(item.return_percent, Number.isFinite(item.return_percent) ? pct(item.return_percent) : t("Not available"))}</tr>`;
  };
  const currencyRows = !Number.isFinite(total.profit) && subtotals?.length > 1
    ? subtotals.map((item) => row(item, t("Subtotal"))).join("") : "";
  root.innerHTML = `<p class="section-note"><bdi dir="ltr">${esc(formatDate(fromDate))} – ${esc(formatDate(toDate))}</bdi> · ${esc(t("Opening values as of {date}").replace("{date}", formatDate(openingDate)))}</p>
    <div class="table-wrap"><table class="report-performance-table" aria-labelledby="reportPerformanceTitle">
      <thead><tr><th scope="col">${esc(t("Account"))}</th><th scope="col">${esc(t("Period profit"))}</th><th scope="col">${esc(t("Estimated return"))}</th></tr></thead>
      <tbody>${row(total, t("Total for selected accounts"), true)}${currencyRows}${accounts.map((item) => row(item, item.label || item.account_id)).join("")}</tbody>
    </table></div>
    <p class="section-note">${esc(t("Profit is the change in equity after removing deposits, withdrawals and transfers. Estimated return uses Modified Dietz, which weights those flows by how long the money was invested."))}</p>`;
  restore();
}

function currentReportFilters() {
  const today = reportCalendarToday();
  return {
    account_id: valueOf("reportAccount"),
    account_type: "Investment",
    location: valueOf("reportLocation"),
    person_id: valueOf("reportPerson"),
    person_name: selectedReportPersonName(),
    date_from: dateValue("reportFrom") || reportDefaultStart(today),
    date_to: dateValue("reportTo") || today,
  };
}

function reportQueryParams(filters, { includeDates = false } = {}) {
  const keys = ["account_id", "account_type", "location", "person_id", "person_name"];
  if (includeDates) keys.push("date_from", "date_to");
  const params = new URLSearchParams();
  keys.forEach((key) => {
    if (filters[key]) params.set(key, filters[key]);
  });
  return params;
}

function renderReportScopeSummary(report) {
  const filters = state.activeReportFilters || currentReportFilters();
  const accountLabelText = filters.account_id
    ? (report.account_details || []).find((account) => account.id === filters.account_id)?.label
    : "";
  const scope = [
    filters.person_name ? `${optionLabel("Person")}: ${filters.person_name}` : "",
    filters.account_type ? optionLabel(filters.account_type) : "",
    accountLabelText || "",
    filters.location ? countryDisplayLabel(filters.location) : "",
  ].filter(Boolean);
  const title = scope.length ? scope.join(" · ") : optionLabel("Entire portfolio");
  $("reportScopeSummary").innerHTML = `<b>${esc(title)}</b><span>${esc(report.accounts)} ${esc(t("Accounts"))} · ${esc(report.holdings)} ${esc(t("Holdings"))} · ${esc(report.funds?.count || 0)} ${esc(t("Linked funds"))}</span>`;
}

function markReportFiltersChanged() {
  refreshReportAccountSelect();
  if (!state.activeReportFilters) return;
  const changed = JSON.stringify(currentReportFilters()) !== JSON.stringify(state.activeReportFilters);
  $("reportsExportStatus").textContent = changed
    ? t("Filters changed. Generate the report to update the preview; PDF download still uses the displayed report.")
    : "";
}

async function exportReportsPdf() {
  if (!state.activeReportFilters) await loadReports();
  if (!state.activeReportFilters) return;
  const button = $("exportReportsPdf");
  button.disabled = true;
  button.setAttribute("aria-busy", "true");
  $("reportsExportStatus").textContent = t("Preparing PDF report");
  try {
    const params = reportQueryParams(state.activeReportFilters, { includeDates: true });
    params.set("language", state.language);
    const response = await fetch(`/api/local/reports.pdf?${params}`);
    await downloadResponse(response, `portfolio-report-${todayString()}.pdf`);
    $("reportsExportStatus").textContent = t("PDF report downloaded");
  } finally {
    button.disabled = false;
    button.removeAttribute("aria-busy");
  }
}

function renderAccountTrend(trend) {
  state.activeReportTrend = trend;
  const root = $("accountTrendChart");
  if (!root) return;
  const scope = (trend.accounts || []).map((entry) => `${entry.account?.id}:${entry.account?.currency}`).sort().join("|");
  if (state.reportTrendCurrencyScope !== scope) state.reportTrendCurrencyMode = "";
  state.reportTrendCurrencyScope = scope;
  const selection = historyCurrencySelection(trend.accounts || [], state.reportTrendCurrencyMode);
  state.reportTrendCurrencyMode = selection.mode;
  const metric = ["value", "profit", "profit_percent"].includes(state.reportTrendMetric) ? state.reportTrendMetric : "value";
  const isAmount = metric !== "profit_percent";
  const metricLabel = t(metric === "value" ? "Account value" : metric === "profit" ? "Recorded P/L amount" : "Recorded profit %");
  const controls = `<div class="report-history-chart-controls"><div class="report-chart-metrics" role="group" aria-label="${esc(t("Chart measure"))}">${[["value", "Account value"], ["profit", "Recorded P/L amount"], ["profit_percent", "Recorded profit %"]].map(([key, label]) => `<button type="button" class="secondary compact-button" data-report-metric="${key}" aria-pressed="${metric === key}">${esc(t(label))}</button>`).join("")}</div>${historyCurrencyControl(selection, "reportHistoryCurrency", "data-report-trend-currency")}</div>`;
  const accounts = selection.accounts.map((entry, index) => ({ ...entry, color: colorAt(index),
    points: (entry.points || []).filter((point) => Number.isFinite(Date.parse(point.date))).map((point) => ({ ...point,
      plotted: isAmount ? historyPointAmount(point, metric, entry.account?.currency, selection.mode)
        : point.profit_percent !== null && point.profit_percent !== undefined && point.profit_percent !== "" && Number.isFinite(Number(point.profit_percent))
          && (!selection.native || point.native_available === true && point.native_currency === entry.account?.currency) ? Number(point.profit_percent) : null,
    })).sort((a, b) => String(a.date).localeCompare(String(b.date))),
  }));
  const valid = accounts.flatMap((entry) => entry.points.filter((point) => Number.isFinite(point.plotted)));
  const dates = [...new Set(accounts.flatMap((entry) => entry.points.map((point) => point.date)))].sort();
  const startDate = dates[0], endDate = dates.at(-1);
  const period = startDate ? `${formatDate(startDate)} – ${formatDate(endDate)}` : "";
  const missing = accounts.some((entry) => entry.points.some((point) => !Number.isFinite(point.plotted)));
  const note = `<p class="section-note">${esc(t(metric === "value" ? "Balance changes include deposits and withdrawals; they are not investment returns." : "Recorded P/L uses saved values; calculated P/L covers open positions and is not a period return."))} ${esc(t(selection.native ? "Recorded account currency removes dashboard conversion, not currency exposure within holdings." : "Historical amounts use current saved exchange rates."))}</p>`;
  const gapNote = missing ? `<p class="section-note">${esc(t(selection.native ? "Some history points are unavailable in recorded account currency. Missing or mixed-currency evidence is shown as a gap." : "Some history points are unavailable because a value, account record or exchange rate is missing."))}</p>` : "";
  const header = `<div class="chart-header"><div><div class="chart-title">${esc(metricLabel)}</div><small class="chart-subtitle"><bdi dir="ltr">${esc(period)}</bdi> · ${esc(selection.currency)}${!isAmount ? ` · ${esc(t("Saved or calculated P/L %; not a period return"))}` : ""}</small></div></div>${controls}`;
  const draw = () => {
    if (!valid.length) return `${header}<div class="empty">${esc(t("No comparable history values are available in this currency view."))}</div>${gapNote}${note}`;
    const width = 920, height = 270, left = 100, right = 40, top = 22, bottom = 226;
    const minimum = Math.min(...valid.map((point) => point.plotted), 0), maximum = Math.max(...valid.map((point) => point.plotted), 1);
    const first = Date.parse(startDate), last = Date.parse(endDate);
    const x = (point) => left + (Date.parse(point.date) - first) / (last - first || 1) * (width - left - right);
    const y = (value) => bottom - (value - minimum) / (maximum - minimum || 1) * (bottom - top);
    const display = (value) => !Number.isFinite(value) ? t("Not available") : isAmount ? compactMoney(value, selection.currency) : pct(value);
    const grid = [0, .5, 1].map((fraction) => {
      const value = minimum + (maximum - minimum) * fraction;
      return `<line x1="${left}" y1="${y(value)}" x2="${width-right}" y2="${y(value)}"></line><text x="${left-12}" y="${y(value)+4}" text-anchor="end">${esc(display(value))}</text>`;
    }).join("");
    const lines = accounts.map((entry) => {
      const path = historyLinePath(entry.points, x, y, "plotted");
      const markers = entry.points.filter((point) => Number.isFinite(point.plotted)).map((point) => {
        const tooltip = `${accountLabel(entry.account)} · ${formatDate(point.date)} · ${metricLabel}: ${isAmount ? money(point.plotted, selection.currency, 2) : pct(point.plotted)}`;
        return `<g tabindex="0" role="img" aria-label="${esc(tooltip)}"><circle cx="${x(point)}" cy="${y(point.plotted)}" r="4" fill="${entry.color}"><title>${esc(tooltip)}</title></circle></g>`;
      }).join("");
      return `<g><title>${esc(accountLabel(entry.account))}</title><path d="${path}" fill="none" stroke="${entry.color}" stroke-width="3"/>${markers}</g>`;
    }).join("");
    const legend = accounts.map((entry) => {
      const point = entry.points.at(-1);
      return `<div class="report-trend-account" title="${esc(accountLabel(entry.account))}"><b><i style="--line-color:${entry.color}"></i>${esc(accountLabel(entry.account))}</b><span>${esc(display(point?.plotted))}${point ? ` · ${esc(formatDate(point.date))}` : ""}</span></div>`;
    }).join("");
    return `${header}${gapNote}<div class="report-plot-scroll"><svg viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(`${metricLabel} · ${isAmount ? selection.currency : "%"}`)}"><title>${esc(t("Account history"))} · ${esc(period)}</title>${grid}${lines}<text x="${left}" y="256">${esc(formatDate(startDate))}</text>${startDate !== endDate ? `<text x="${width-right}" y="256" text-anchor="end">${esc(formatDate(endDate))}</text>` : ""}</svg></div><div class="report-trend-legend">${legend}</div>${note}`;
  };
  const restore = preserveRenderedInteraction(root);
  const scroller = root.closest(".modal-card");
  const scrollTop = scroller?.scrollTop, scrollLeft = scroller?.scrollLeft;
  const previousMin = root.style.minHeight;
  const height = root.getBoundingClientRect().height;
  if (height > 0) root.style.minHeight = `${height}px`;
  try { root.innerHTML = draw(); restore(); }
  finally {
    root.style.minHeight = previousMin;
    if (scroller) { scroller.scrollTop = scrollTop; scroller.scrollLeft = scrollLeft; }
  }
}

function financeReportMetricTooltip(metric, row, previous) {
  const definitions = {
    "Years": "Number of annual financial reports available for this company.",
    "Fiscal date": "The fiscal year-end date of this annual report; it is not the filing date or today's date.",
    "Latest revenue": "Total revenue reported for the latest available fiscal year.",
    "Revenue": "Total revenue reported for this fiscal year.",
    "Revenue growth": "Change in annual revenue between comparable annual periods. Missing years or nonpositive prior revenue leave growth unavailable.",
    "Net income": "Annual net income after expenses and taxes, as reported by the company.",
    "Net income growth": "Change in annual net income between comparable annual periods. Missing years or nonpositive prior income leave growth unavailable.",
    "Net margin": "Annual net income divided by annual revenue, multiplied by 100. Both amounts are from the same fiscal year.",
    "Free cash flow": "Annual operating cash flow minus capital expenditures from the same fiscal year.",
    "Long-term debt": "Long-term borrowing at fiscal year-end, including the portion due within one year when reported.",
    "Debt": "Long-term borrowing at fiscal year-end, including the portion due within one year when reported.",
  };
  const parts = [t(definitions[metric] || metric)];
  if (metric === "Years") return parts[0];
  if (!row) return parts[0];
  if (row.fiscal_date) parts.push(t("Fiscal year ending {date}.").replace("{date}", formatDate(row.fiscal_date)));
  if (["Revenue growth", "Net income growth"].includes(metric)) {
    const comparisonDate = row.comparison_fiscal_date || previous?.fiscal_date;
    if (!comparisonDate) return [...parts, t("No earlier annual report is available for comparison.")].join(" ");
    parts.push(t("Compares fiscal years ending {previous} and {current}; these may not be calendar years.")
      .replace("{previous}", formatDate(comparisonDate)).replace("{current}", formatDate(row.fiscal_date)));
    const field = metric === "Revenue growth" ? "revenue" : "net_income";
    const prior = row[`previous_${field}`] ?? previous?.[field];
    if (prior != null && row[field] != null) {
      parts.push(t("Previous amount: {previous}. Current amount: {current}.")
        .replace("{previous}", fmt(prior, 0)).replace("{current}", fmt(row[field], 0)));
    }
    parts.push(t(row.growth_comparable === false ? "Growth is unavailable because the reporting periods or currencies are not comparable."
      : prior === 0 ? "Growth is unavailable because the previous amount is zero."
      : prior < 0 ? "Growth is unavailable because the previous amount is negative."
      : "Formula: (current amount − previous amount) / previous amount × 100, when the previous amount is positive."));
  }
  return parts.join(" ");
}

function renderFinanceReport(report) {
  state.financeReport = report;
  const profile = report.profile || {};
  const summary = report.summary || {};
  const reports = report.reports || [];
  const company = profile.name || report.symbol || t("Company");
  $("financeReportStatus").textContent = `${company} · ${t(providerStatusHint(report.provider_status || {}) || "Online data loaded")}`;
  $("financeReportSummary").innerHTML = [
    ["Years", summary.years || 0],
    ["Latest revenue", fmt(summary.latest_revenue, 0)],
    ["Revenue growth", pct(summary.latest_revenue_growth_percent)],
    ["Net income", fmt(summary.latest_net_income, 0)],
    ["Net margin", pct(summary.latest_net_margin_percent)],
    ["Free cash flow", fmt(summary.latest_free_cash_flow, 0)],
    ["Long-term debt", fmt(summary.latest_long_term_debt, 0)],
  ].map(([label, value]) => `<div class="stat" tabindex="0" title="${esc(financeReportMetricTooltip(label, reports[0], reports[1]))}"><b>${esc(value)}</b><span>${esc(t(label))}</span></div>`).join("");
  if (!reports.length) {
    $("financeReportTable").innerHTML = `<div class="empty">${t("No annual online finance report data found for this symbol")}</div>`;
    return;
  }
  $("financeReportTable").innerHTML = `
    <table class="holdings-table compact-report-table">
      <thead>
        <tr>
          ${["Fiscal date", "Revenue", "Revenue growth", "Net income", "Net income growth", "Net margin", "Free cash flow", "Debt"].map((label) => `<th class="finance-metric-label" title="${esc(financeReportMetricTooltip(label, reports[0], reports[1]))}">${esc(t(label))}</th>`).join("")}
        </tr>
      </thead>
      <tbody>
        ${reports.map((row, index) => `
          <tr>
            ${[
              ["Fiscal date", formatDate(row.fiscal_date)], ["Revenue", fmt(row.revenue, 0)],
              ["Revenue growth", pct(row.revenue_growth_percent)], ["Net income", fmt(row.net_income, 0)],
              ["Net income growth", pct(row.net_income_growth_percent)], ["Net margin", pct(row.net_margin_percent)],
              ["Free cash flow", fmt(row.free_cash_flow, 0)], ["Debt", fmt(row.long_term_debt, 0)],
            ].map(([label, value]) => `<td tabindex="0" data-label="${esc(t(label))}" title="${esc(financeReportMetricTooltip(label, row, reports[index + 1]))}">${esc(value)}</td>`).join("")}
          </tr>
        `).join("")}
      </tbody>
    </table>`;
}

function resetCompanyOutlookHistoryUi() {
  state.companyOutlookEvaluationUi = {};
  state.companyOutlookHistoryVersion = (state.companyOutlookHistoryVersion || 0) + 1;
  state.companyOutlookHistoryData = null;
  state.companyOutlookHistory = [];
  state.companyOutlookHistorySymbol = "";
  if ($("companyOutlookHistory")) $("companyOutlookHistory").innerHTML = "";
  if ($("companyOutlookScorecard")) $("companyOutlookScorecard").innerHTML = "";
}

function companyOutlookEvaluationMessage(item) {
  const ui = state.companyOutlookEvaluationUi?.[item.id] || {};
  if (ui.status === "checking") return t("Checking for a newer annual report…");
  if (ui.status === "error") return t("Could not check this prediction. Try again.");
  const evaluation = item.evaluation ? t(item.evaluation) : "";
  const message = ui.status === "done"
    ? `${t("Check complete")}: ${evaluation || t("Prediction evaluated")}` : evaluation;
  return ui.refreshFailed ? `${message} ${t("The check finished, but the history totals could not be refreshed.")}` : message;
}

function companyOutlookCheckStatus(item) {
  const ui = state.companyOutlookEvaluationUi?.[item.id] || {};
  if (ui.status === "checking") return { label: "Checking…", help: "Checking for a newer annual report…", className: "pending" };
  if (ui.status === "error") return { label: "Check failed", help: "Could not check this prediction. Try again.", className: "pending" };
  if (item.actual?.retryable) return { label: "Comparison data unavailable", help: item.evaluation || "A newer company report was found, but there is not enough comparable peer data to evaluate this forecast. Check company reports again when the missing reports are available.", className: "pending" };
  if (item.evaluation === "No newer annual report is available yet.") {
    return { label: "Checked — no new report", help: "The last check found no newer annual report. Check again after the next annual report is published. Checks are manual.", className: "checked" };
  }
  if (item.checked_at || item.evaluation) return { label: "Checked", help: item.evaluation || "Prediction evaluated", className: "checked" };
  return { label: "Not compared with a newer report", help: "The baseline annual report was already analyzed to create this forecast. Check company reports compares all pending forecasts for this company, each against its own baseline and report cutoff. Checks are manual.", className: "pending" };
}

function companyOutlookCanCheck(item) {
  return (item.actual_direction || "pending") === "pending" || item.actual?.retryable === true;
}

function companyOutlookUsesCurrentFormula(item) {
  return item.model_version === "report-outlook-v5" || item.baseline?.model_version === "report-outlook-v5";
}

function companyOutlookHasScore(item) {
  return (item.score_status || item.baseline?.score_status) !== "insufficient" && item.score != null && Number.isFinite(Number(item.score));
}

function companyOutlookEvidenceReason(item) {
  const coverage = item.coverage || item.baseline?.coverage || {};
  const reasons = {
    industry_model_required: "This industry needs a specialized scoring model. Its reports remain available for review.",
    insufficient_peers: "At least two companies with comparable annual reports are required.",
    stale_reports: "The latest annual report is too old for a current forecast.",
    missing_metrics: "Required financial measurements are missing from the company or its comparison group.",
  };
  return t(reasons[coverage.reason] || "");
}

function companyOutlookRankText(item) {
  const rank = item.rank ?? item.baseline?.rank;
  const coverage = item.coverage || item.baseline?.coverage || {};
  const count = item.ranked_company_count ?? item.baseline?.ranked_company_count ?? Number(coverage.usable_peer_count ?? 0) + 1;
  if (rank == null || !Number.isFinite(Number(rank)) || !(count >= 2)) return t("Comparison unavailable");
  return t(item.rank_tied || item.baseline?.rank_tied ? "Tied {rank}/{count}" : "{rank}/{count}")
    .replace("{rank}", fmt(rank, 0)).replace("{count}", fmt(count, 0));
}

function companyOutlookEvaluationHelp(item) {
  const contract = item.evaluation_contract || item.baseline?.evaluation_contract;
  if (contract?.version === "peer-revenue-margin-v1") return `${t("The next annual report is compared with peers using revenue growth and net margin. The comparison rule stays the same when reports are missing.")} ${t("Revenue-growth tolerance: {revenue} percentage points. Net-margin tolerance: {margin} percentage points. At least {count} usable peers are required.")
    .replace("{revenue}", fmt(contract.revenue_tolerance_pp, 1)).replace("{margin}", fmt(contract.margin_tolerance_pp, 1)).replace("{count}", fmt(contract.minimum_peers, 0))} ${contract.require_full_cohort ? `${t("All comparison companies saved with this forecast must have usable reports.")} ` : ""}${t("The evaluation grade measures agreement on that report outcome. It does not test stock returns or every driver of the financial score.")}`;
  return t("This saved forecast retains the earlier scoring and evaluation rules. Its evaluation grade is not independent evidence for the current formula.");
}

function companyOutlookScoreHelp(item) {
  if (companyOutlookUsesCurrentFormula(item)) {
    if (!companyOutlookHasScore(item)) return `${t("There is not enough comparable financial evidence to assign an outlook score.")} ${companyOutlookConfidenceHelp(item)}`;
    const band = { Strong: "Strong: 80–100.", Good: "Good: 65 to below 80.", Mixed: "Mixed: 35 to below 65.", Weak: "Weak: below 35." };
    return `${t("The score compares annual growth, profitability, cash flow and balance-sheet measures with comparable companies. Industry and related-company information is context and does not add points.")} ${t(band[item.label] || "")} ${t("The score is not a probability of investment gains.")}`;
  }
  const band = { Strong: "Strong: 80–100.", Good: "Good: 65 to below 80.", Mixed: "Mixed: 50 to below 65.", Weak: "Weak: below 50." };
  return `${t("Outlook score: {score}/100. Higher scores mean a stronger outlook based on company reports, the comparison group and industry conditions.").replace("{score}", fmt(item.score, 1))} ${t(band[item.label] || "")} ${t("Data coverage describes the supporting reports, not whether the outlook is positive.")} ${t("This score was saved under an earlier formula and has not been recalculated.")}`;
}

function companyOutlookDataCoverage(confidence) {
  return t(({ High: "Broad", Medium: "Moderate", Low: "Limited" })[confidence || "Low"] || "Not available");
}

function companyOutlookNarrative(text) {
  return t(text || "")
    .replace("missing statement evidence lowers confidence.", t("Missing report data limits the analysis."))
    .replace(/Confidence: (High|Medium|Low)\./gu, (_match, level) => `${t("Analysis data coverage")}: ${companyOutlookDataCoverage(level)}.`);
}

function companyOutlookConfidenceHelp(item) {
  const coverage = item.coverage || item.baseline?.coverage;
  if (coverage) {
    const labels = {
      revenue_growth_percent: "Revenue growth", net_income_growth_percent: "Net income growth",
      profit_margin_percent: "Net margin", net_margin_percent: "Net margin",
      free_cash_flow_margin_percent: "FCF margin", cash_conversion_percent: "Cash conversion",
      debt_to_revenue_percent: "Debt / revenue", current_ratio: "Current ratio",
      net_margin_change_percent: "Net-margin change", cash_quality: "Cash quality",
    };
    const parts = [t("Comparable financial coverage: {percent}%. Usable comparison companies: {count}.")
      .replace("{percent}", fmt(coverage.percent ?? 0, 0)).replace("{count}", fmt(coverage.usable_peer_count ?? 0, 0)),
    t("Missing measurements are not scaled up to a full score.")];
    if (coverage.missing_metrics?.length) parts.push(`${t("Missing or limited")}: ${coverage.missing_metrics.map((metric) => t(labels[metric] || "Other financial measurements")).join(", ")}.`);
    if (companyOutlookEvidenceReason(item)) parts.push(companyOutlookEvidenceReason(item));
    return parts.join(" ");
  }
  const levels = {
    High: "Broad: at least 3 annual report years and at least 4 comparison companies.",
    Medium: "Moderate: at least 2 annual report years and at least 2 comparison companies.",
    Low: "Limited: fewer than 2 annual report years or fewer than 2 comparison companies.",
  };
  return `${t("Data coverage describes how many annual report years and comparison companies support the analysis. It does not guarantee accuracy or a positive outcome.")} ${t(levels[item.confidence || "Low"] || "")}`;
}

function companyOutlookHistoryThesis(item) {
  if (companyOutlookUsesCurrentFormula(item)) {
    if (!companyOutlookHasScore(item)) return t("There is not enough comparable financial evidence to assign an outlook score.");
    const rank = companyOutlookRankText(item);
    return `${item.symbol}: ${rank}. ${rank === t("Comparison unavailable") ? "" : `${t("1 is strongest in this comparison group.")} `}${t("The score uses comparable annual financial measurements. Report checks compare revenue growth and net margin with peers under the saved evaluation rule.")}`;
  }
  const source = item.thesis || "No report-backed summary was stored for this prediction.";
  const match = source.match(/^(.+) ranks (\d+) of (\d+) on available report growth signals\.\s*(.*)$/u);
  if (!match) return companyOutlookNarrative(source);
  const rank = Number(match[2]), count = Number(match[3]);
  const ranking = count <= 1 ? t("No other companies were available for comparison.")
    : t("Place {rank} of {count} in this comparison group (1 = strongest; {count} = weakest).")
      .replace("{rank}", fmt(rank, 0)).replaceAll("{count}", fmt(count, 0));
  return `${match[1]}: ${ranking} ${companyOutlookNarrative(match[4])}`;
}

function positionCompanyOutlookHelp(help) {
  const panel = help.querySelector(".outlook-help-description");
  if (!panel || panel.hidden) return;
  const container = help.closest(".outlook-help-anchor").getBoundingClientRect();
  const anchor = help.getBoundingClientRect();
  const dialog = help.closest(".modal-card")?.getBoundingClientRect();
  const top = Math.max(8, (dialog?.top || 0) + 8);
  const bottom = Math.min(window.innerHeight - 8, dialog ? dialog.bottom - 8 : window.innerHeight - 8);
  const width = Math.min(320, container.width);
  panel.style.width = `${width}px`;
  const desiredLeft = document.documentElement.dir === "rtl" ? anchor.right - width : anchor.left;
  panel.style.left = `${Math.max(container.left, Math.min(desiredLeft, container.right - width)) - container.left}px`;
  const below = Math.max(0, bottom - anchor.bottom - 8);
  const above = Math.max(0, anchor.top - top - 8);
  const showAbove = panel.scrollHeight > below && above > below;
  panel.style.insetBlockStart = showAbove ? "auto" : `${anchor.bottom - container.top}px`;
  panel.style.insetBlockEnd = showAbove ? `${container.bottom - anchor.top}px` : "auto";
  panel.style.maxHeight = `${Math.max(40, showAbove ? above : below)}px`;
  panel.style.overflowY = "auto";
}

function setCompanyOutlookHelpVisible(help, visible) {
  const panel = help.querySelector(".outlook-help-description");
  if (!panel) return;
  panel.hidden = !visible;
  if (visible) positionCompanyOutlookHelp(help);
}

for (const eventName of ["pointerover", "focusin"]) {
  document.addEventListener(eventName, (event) => {
    const help = event.target.closest?.(".outlook-help");
    if (help && !help.contains(event.relatedTarget)) setCompanyOutlookHelpVisible(help, true);
  });
}

for (const eventName of ["pointerout", "focusout"]) {
  document.addEventListener(eventName, (event) => {
    const help = event.target.closest?.(".outlook-help");
    if (!help || help.contains(event.relatedTarget)) return;
    if (eventName === "pointerout" && help.contains(document.activeElement)) return;
    if (eventName === "focusout" && help.matches(":hover")) return;
    setCompanyOutlookHelpVisible(help, false);
  });
}

window.addEventListener("resize", () => {
  document.querySelectorAll(".outlook-help-description:not([hidden])").forEach((panel) => positionCompanyOutlookHelp(panel.closest(".outlook-help")));
});

function updateCompanyOutlookEvaluationUi(predictionId) {
  const item = state.companyOutlookHistory.find((prediction) => prediction.id === predictionId);
  const card = [...document.querySelectorAll("[data-company-outlook-prediction]")]
    .find((node) => node.dataset.companyOutlookPrediction === predictionId);
  if (!item || !card) return;
  const ui = state.companyOutlookEvaluationUi?.[predictionId] || {};
  const busy = ui.status === "checking";
  card.setAttribute("aria-busy", String(busy));
  const feedback = card.querySelector(".outlook-prediction-feedback");
  feedback.textContent = companyOutlookEvaluationMessage(item);
  feedback.classList.toggle("is-error", ui.status === "error");
  const checkStatus = companyOutlookCheckStatus(item);
  const badge = card.querySelector(".outlook-pending-trigger");
  if (badge) {
    badge.textContent = t(checkStatus.label);
    badge.classList.toggle("checked", checkStatus.className === "checked");
    badge.classList.toggle("pending", checkStatus.className === "pending");
  }
  const help = card.querySelector(".outlook-pending-description");
  if (help) help.textContent = t(checkStatus.help);
  const button = card.querySelector("[data-evaluate-company-outlook]");
  if (button) {
    button.disabled = busy;
    button.textContent = t(busy ? "Checking…" : ui.status === "error" ? "Retry" : "Check company reports");
  }
  const remove = card.querySelector("[data-delete-company-outlook]");
  if (remove) remove.disabled = busy;
}

function renderCompanyOutlookHistory(data) {
  const history = $("companyOutlookHistory");
  const active = document.activeElement;
  const focusedId = active?.closest?.("[data-company-outlook-prediction]")?.dataset.companyOutlookPrediction;
  const focusSelector = active?.dataset?.evaluateCompanyOutlook ? "[data-evaluate-company-outlook]"
    : active?.dataset?.deleteCompanyOutlook ? "[data-delete-company-outlook]"
    : active?.dataset?.outlookHelp ? `.outlook-help-trigger[data-outlook-help="${active.dataset.outlookHelp}"]` : ".outlook-prediction-feedback";
  const openedHelp = [...(history.querySelectorAll?.(".outlook-help-description:not([hidden])") || [])]
    .map((panel) => ({ id: panel.closest("[data-company-outlook-prediction]")?.dataset.companyOutlookPrediction, kind: panel.closest(".outlook-help")?.dataset.outlookHelp }));
  state.companyOutlookHistoryData = data;
  state.companyOutlookHistory = data.items || [];
  const scorecard = data.scorecard || {};
  const qualityGate = scorecard.quality_gate || {};
  const gradeHelp = t("Average evaluation grade for the displayed forecasts. A grade measures agreement with a report outcome, not the probability of investment gains.");
  const validationCounts = qualityGate.eligible_count == null ? "" : t("Distinct report checks: {count}/{minimum}.")
    .replace("{count}", fmt(qualityGate.eligible_count, 0)).replace("{minimum}", fmt(qualityGate.minimum_evaluated_predictions || 30, 0));
  const failureLabels = {
    insufficient_observations: "More distinct later-report outcomes are needed.",
    accuracy_below_target: "The evaluation grade is below the validation target.",
    confidence_bound_below_target: "The statistical confidence bound is below the validation target.",
  };
  const validationHelp = [t("Validation applies to the current formula using distinct prospective report outcomes. Repeated observations, earlier formulas and calibration runs do not establish validation."), validationCounts,
    qualityGate.legacy_count == null ? "" : t("Earlier forecasts excluded: {count}.").replace("{count}", fmt(qualityGate.legacy_count, 0)),
    ...(qualityGate.failed_reasons || []).map((reason) => t(failureLabels[reason] || "Validation evidence is incomplete."))].filter(Boolean).join(" ");
  $("companyOutlookScorecard").innerHTML = [
    ["Predictions", scorecard.total || 0],
    ["Evaluated", scorecard.evaluated || 0],
    ["Awaiting a newer report", scorecard.pending || 0],
    ["Evaluation grade", scorecard.accuracy_percent == null ? "Not evaluated" : outlookScoreText(scorecard.accuracy_percent), gradeHelp],
    ["Validation", qualityGate.passed ? "Validation criteria met" : "Not validated", validationHelp],
  ].map(([label, value, help]) => `<div class="stat"${help ? ` tabindex="0" title="${esc(help)}"` : ""}><b>${esc(t(String(value)))}</b><span>${esc(t(label))}</span>${label === "Validation" && validationCounts ? `<small>${esc(validationCounts)}</small>` : ""}</div>`).join("");
  $("companyOutlookHistory").innerHTML = state.companyOutlookHistory.length ? state.companyOutlookHistory.map((item, index) => {
    const direction = item.actual_direction || "pending";
    const canCheck = companyOutlookCanCheck(item);
    const checkStatus = companyOutlookCheckStatus(item);
    const stateLabel = canCheck ? checkStatus.label : direction.charAt(0).toUpperCase() + direction.slice(1);
    const ui = state.companyOutlookEvaluationUi?.[item.id] || {};
    const busy = ui.status === "checking";
    const checkedAt = item.checked_at || item.evaluated_at;
    return `
      <article class="stack-item management-item outlook-history-item" data-company-outlook-prediction="${esc(item.id)}" aria-busy="${busy}">
        <header class="outlook-history-head outlook-help-anchor">
          <div class="outlook-history-identity">
            <b><bdi dir="ltr">${esc(item.symbol)}</bdi> · ${companyOutlookHasScore(item) ? `<bdi dir="ltr">${esc(outlookScoreText(item.score))}</bdi>` : esc(t("Unscored"))}</b>
            <span class="outlook-help outlook-history-label outlook-help-trigger" data-outlook-band="${companyOutlookHasScore(item) ? esc((item.label || "Mixed").toLowerCase()) : "insufficient"}" data-outlook-help="score" tabindex="0" aria-describedby="outlookScoreHelp${index}">${esc(t(companyOutlookHasScore(item) ? item.label || "Mixed" : "Insufficient data"))}<span id="outlookScoreHelp${index}" class="outlook-help-description" role="tooltip" hidden>${esc(companyOutlookScoreHelp(item))}</span></span>
          </div>
          <div class="outlook-history-status">
            ${canCheck ? `<span class="outlook-pending-help outlook-help" data-outlook-help="status"><span class="outlook-history-state ${checkStatus.className} outlook-pending-trigger outlook-help-trigger" data-outlook-help="status" tabindex="0" aria-describedby="outlookPendingHelp${index}">${esc(t(stateLabel))}</span><span id="outlookPendingHelp${index}" class="outlook-pending-description outlook-help-description" role="tooltip" hidden>${esc(t(checkStatus.help))}</span></span>` : `<span class="outlook-history-state ${esc(direction)}">${esc(t(stateLabel))}</span>`}
          </div>
        </header>
        <div class="outlook-history-meta outlook-help-anchor">
          <span><small>${esc(t("Created"))}</small><b>${esc(formatDate(String(item.created_at || "").slice(0, 10)))}</b></span>
          <span><small>${esc(t("Analyzed annual report"))}</small><b>${esc(item.baseline?.target?.fiscal_date ? formatDate(item.baseline.target.fiscal_date) : t("Not available"))}</b></span>
          <span><small>${esc(t("Evaluate after"))}</small><b>${esc(formatDate(item.horizon_date))}</b></span>
          <span class="outlook-help outlook-help-trigger" data-outlook-help="confidence" tabindex="0" aria-describedby="outlookConfidenceHelp${index}"><small>${esc(t("Analysis data coverage"))}</small><b>${esc(companyOutlookDataCoverage(item.confidence))}</b><span id="outlookConfidenceHelp${index}" class="outlook-help-description" role="tooltip" hidden>${esc(companyOutlookConfidenceHelp(item))}</span></span>
          ${checkedAt ? `<span><small>${esc(t("Last checked"))}</small><time datetime="${esc(checkedAt)}">${esc(formatBackupDateTime(checkedAt))}</time></span>` : ""}
        </div>
        <p class="outlook-history-thesis">${esc(companyOutlookHistoryThesis(item))}</p>
        ${direction === "pending" || item.accuracy_score == null ? "" : `<p class="outlook-history-evaluation" tabindex="0" title="${esc(companyOutlookEvaluationHelp(item))}">${esc(t("Evaluation grade"))} ${esc(outlookScoreText(item.accuracy_score))}</p>`}
        <p class="outlook-prediction-feedback${ui.status === "error" ? " is-error" : ""}" role="status" aria-live="polite" tabindex="-1">${esc(companyOutlookEvaluationMessage(item))}</p>
        <footer class="row-actions outlook-history-actions">
          ${canCheck ? `<button class="secondary compact-button" type="button" title="${esc(companyOutlookUsesCurrentFormula(item) ? companyOutlookEvaluationHelp(item) : t("Checks all pending forecasts for this company using each forecast's own baseline and report cutoff."))}" data-evaluate-company-outlook="${esc(item.id)}"${busy ? " disabled" : ""}>${esc(t(busy ? "Checking…" : ui.status === "error" ? "Retry" : "Check company reports"))}</button>` : ""}
          <button class="secondary compact-button" type="button" data-delete-company-outlook="${esc(item.id)}" data-prediction-symbol="${esc(item.symbol)}"${busy ? " disabled" : ""}>${esc(t("Remove"))}</button>
        </footer>
      </article>
    `;
  }).join("") : '<div class="empty">No saved company predictions yet</div>';
  const cards = [...document.querySelectorAll("[data-company-outlook-prediction]")];
  for (const { id, kind } of openedHelp) {
    const help = cards.find((card) => card.dataset.companyOutlookPrediction === id)?.querySelector(`.outlook-help[data-outlook-help="${kind}"]`);
    if (help) setCompanyOutlookHelpVisible(help, true);
  }
  if (focusedId) {
    const card = cards.find((node) => node.dataset.companyOutlookPrediction === focusedId);
    const target = card?.querySelector(focusSelector);
    (target && !target.disabled ? target : card?.querySelector(".outlook-prediction-feedback"))?.focus({ preventScroll: true });
  }
}

async function loadCompanyOutlookHistory(symbol = "", options = {}) {
  const version = (state.companyOutlookHistoryVersion || 0) + 1;
  state.companyOutlookHistoryVersion = version;
  state.companyOutlookHistorySymbol = symbol;
  const query = symbol ? `?symbol=${encodeURIComponent(symbol)}` : "";
  const data = await api(`/api/company-outlook/predictions${query}`, options);
  if (version === state.companyOutlookHistoryVersion) renderCompanyOutlookHistory(data);
}

let companyOutlookDiagramSequence = 0;

function companyOutlookDiagramSource(source) {
  // Translate labels before Mermaid turns them into SVG foreignObject content.
  return String(source || "").replace(/"([^"\n]*)"/gu, (_match, label) => {
    const localized = label.split("<br/>").map((line) => {
      const separator = line.indexOf(": ");
      return separator < 0 ? t(line)
        : `${t(line.slice(0, separator))}: ${t(line.slice(separator + 2))}`;
    }).join("<br/>");
    return `"${localized.replace(/"/gu, "'")}"`;
  });
}

function renderCompanyOutlookDiagramFallback(outlook) {
  const graph = outlook.graph || {};
  const nodes = graph.nodes || [];
  const labels = Object.fromEntries(nodes.map((node) => [node.id, node.label || node.id]));
  const edges = graph.edges || [];
  return `
    <div class="outlook-map-fallback">
      <div class="outlook-map-nodes">
        ${nodes.map((node) => `<span class="outlook-map-node ${esc(node.type || "")}">${esc(t(node.label || node.id))}</span>`).join("")}
      </div>
      <div class="outlook-map-relations">
        ${edges.length ? edges.map((edge) => `<span><b>${esc(t(labels[edge.from] || edge.from))}</b> → ${esc(t(edge.label || "related to"))} → <b>${esc(t(labels[edge.to] || edge.to))}</b></span>`).join("") : `<span>${t("No report-backed relationships were available.")}</span>`}
      </div>
    </div>
  `;
}

async function renderCompanyOutlookDiagram(outlook) {
  const diagram = $("companyOutlookDiagram");
  const language = state.language;
  const sequence = ++companyOutlookDiagramSequence;
  diagram.innerHTML = "";
  if (!outlook.mermaid) {
    diagram.innerHTML = renderCompanyOutlookDiagramFallback(outlook);
    return;
  }
  if (!window.mermaid) {
    diagram.innerHTML = renderCompanyOutlookDiagramFallback(outlook);
    return;
  }
  try {
    window.mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: "dark" });
    const rendered = await window.mermaid.render(`companyOutlookMap${sequence}`, companyOutlookDiagramSource(outlook.mermaid));
    if (sequence !== companyOutlookDiagramSequence || language !== state.language) return;
    diagram.innerHTML = rendered.svg;
    rendered.bindFunctions?.(diagram);
  } catch (error) {
    if (sequence !== companyOutlookDiagramSequence || language !== state.language) return;
    diagram.innerHTML = renderCompanyOutlookDiagramFallback(outlook);
    $("companyOutlookStatus").textContent = "Analysis loaded · Relationship map shown as a list";
    appWarn("company_outlook.diagram_fallback", { message: error?.message || "Diagram render failed" });
  }
}

function outlookScoreText(value, maximum = 100) {
  if (value == null || !Number.isFinite(Number(value)) || maximum <= 0) return t("Not available");
  return `${fmt(Math.round(Number(value) / maximum * 1000) / 10, 1)}/100`;
}

function renderCompanyOutlook(outlook) {
  state.companyOutlook = outlook;
  $("companyOutlookEmpty").hidden = true;
  $("companyOutlookResults").hidden = false;
  const industry = outlook.industry || {};
  const components = outlook.score_components || {};
  const currentFormula = companyOutlookUsesCurrentFormula(outlook);
  const hasScore = companyOutlookHasScore(outlook);
  const componentMaximum = outlook.score_component_limits?.company_fundamentals || (currentFormula ? 100 : 45);
  const finalLabel = hasScore ? outlook.label || "Mixed" : "Insufficient data";
  $("companyOutlookStatus").textContent = `${outlook.symbol} · ${t(finalLabel)} · ${t("Analysis data coverage")}: ${companyOutlookDataCoverage(outlook.confidence)} · ${t(outlook.peer_source || "")}`;
  const summary = currentFormula ? [
    ["Final score", hasScore ? outlookScoreText(outlook.score) : t("Insufficient data"), companyOutlookScoreHelp(outlook)],
    ["Peer rank — 1 is strongest", companyOutlookRankText(outlook), t("Ranks only companies with comparable financial measurements. Tied companies share the same rank.")],
    ["Analysis data coverage", `${fmt(outlook.coverage?.percent ?? 0, 0)}%`, companyOutlookConfidenceHelp(outlook)],
    ["Industry", industry.health || "Not available", t("Industry and related-company information provides context and does not change the financial score.")],
    ["Related companies", fmt((outlook.related_industries || []).length, 0), t("Industry and related-company information provides context and does not change the financial score.")],
  ] : [
    ["Final score", outlookScoreText(outlook.score), "Final outlook score on a 0–100 scale. Combines company fundamentals, industry outlook, related-industry effects, peer rank and data quality."],
    ["Peer rank — 1 is strongest", (outlook.ranked_company_count ?? (outlook.companies || []).length) <= 1 ? "No comparison group" : `${outlook.rank || 1}/${outlook.ranked_company_count ?? outlook.companies.length}`],
    ["Industry", industry.health || "Not available"],
    ["Industry score", outlookScoreText(industry.score, 25), "Industry score on a 0–100 scale. Contributes up to 25 points to the final outlook score."],
    ["Company signals", outlookScoreText(components.company_fundamentals, 45), "Company fundamentals on a 0–100 scale. Contributes up to 45 points to the final outlook score."],
    ["Related effect", outlookScoreText(components.related_industry_effect, 15), "Related-industry effect on a 0–100 scale. Contributes up to 15 points to the final outlook score."],
  ];
  $("companyOutlookSummary").innerHTML = summary.map(([label, value, tooltip]) => `<div class="stat${label === "Final score" ? " outlook-result-score" : ""}"${label === "Final score" ? ` data-outlook-band="${hasScore ? esc((outlook.label || "Mixed").toLowerCase()) : "insufficient"}"` : ""}${tooltip ? ` tabindex="0" title="${esc(t(tooltip))}"` : ""}><b>${esc(t(value))}</b><span>${esc(t(label))}</span></div>`).join("");
  const words = currentFormula
    ? hasScore ? t("The score uses comparable annual financial measurements. Report checks compare revenue growth and net margin with peers under the saved evaluation rule.")
      : `${t("There is not enough comparable financial evidence to assign an outlook score.")} ${companyOutlookEvidenceReason(outlook)} ${t("No forecast was saved. The available reports and missing measurements are shown below.")}`
    : companyOutlookNarrative(outlook.simple_words || "");
  $("companyOutlookWords").innerHTML = `
    <p>${esc(words)}</p>
    ${outlook.missing?.length ? `<div class="sub">${t("Missing or limited")}: ${esc(outlook.missing.map((item) => t(item)).join(", "))}</div>` : ""}
  `;
  const companies = outlook.companies || [];
  const fundamentalsTooltip = currentFormula
    ? t("Company financial score, out of 100. Uses comparable growth, profitability, cash-flow and balance-sheet measurements. Missing or unsupported evidence remains unscored.")
    : t("Company fundamentals score, out of 100. Compares growth, profitability, cash flow and balance-sheet metrics with the peer group. This component contributes up to 45 points to the final outlook score shown above.");
  $("companyOutlookTable").innerHTML = companies.length ? `
    <table class="holdings-table compact-report-table outlook-table">
      <thead><tr>${["Company", "Industry", "Fiscal date", "Revenue growth", "Operating margin", "Net margin", "FCF margin", "Current ratio", "Company signals"].map((label) => `<th${label === "Company signals" ? ` title="${esc(fundamentalsTooltip)}"` : ""}>${esc(t(label))}</th>`).join("")}</tr></thead>
      <tbody>${companies.map((company) => `
        <tr>
          <td data-label="${esc(t("Company"))}"><b>${esc(company.symbol)}</b><div class="sub">${esc(company.name || "")}</div></td>
          <td data-label="${esc(t("Industry"))}">${esc(industryDisplayLabel(company.industry || "Not available"))}</td>
          <td data-label="${esc(t("Fiscal date"))}">${esc(formatDate(company.fiscal_date))}</td>
          <td data-label="${esc(t("Revenue growth"))}">${pct(company.revenue_growth_percent)}</td>
          <td data-label="${esc(t("Operating margin"))}">${pct(company.operating_margin_percent)}</td>
          <td data-label="${esc(t("Net margin"))}">${pct(company.net_margin_percent)}</td>
          <td data-label="${esc(t("FCF margin"))}">${pct(company.free_cash_flow_margin_percent)}</td>
          <td data-label="${esc(t("Current ratio"))}">${fmt(company.current_ratio, 2)}</td>
          <td data-label="${esc(t("Company signals"))}" title="${esc(fundamentalsTooltip)}">${outlookScoreText(company.symbol === outlook.symbol ? currentFormula && !hasScore ? null : components.company_fundamentals ?? company.score : company.score, componentMaximum)}</td>
        </tr>
      `).join("")}</tbody>
    </table>
  ` : '<div class="empty">No company report data was available for this analysis</div>';
  renderCompanyOutlookDiagram(outlook);
}

function setCompanyOutlookBusy(mode = "") {
  const active = Boolean(mode);
  const analyzeButton = $("runCompanyOutlook");
  const backtestButton = $("runCompanyOutlookBacktest");
  analyzeButton.disabled = active;
  backtestButton.disabled = active;
  analyzeButton.classList.toggle("is-working", mode === "analyze");
  backtestButton.classList.toggle("is-working", mode === "backtest");
  analyzeButton.textContent = mode === "analyze" ? "Analyzing reports" : "Analyze and save";
  backtestButton.textContent = mode === "backtest" ? "Running backtest" : "Run backtest";
  $("companyOutlookWorkbench").setAttribute("aria-busy", String(active));
}

async function loadCompanyOutlook() {
  const symbol = cleanSecuritySymbol(valueOf("outlookSymbol"));
  $("outlookSymbol").value = symbol;
  if (!symbol) {
    $("companyOutlookStatus").textContent = "Enter a target ticker symbol";
    $("outlookSymbol").setAttribute("aria-invalid", "true");
    $("outlookSymbol").focus();
    return;
  }
  $("outlookSymbol").removeAttribute("aria-invalid");
  $("companyOutlookStatus").textContent = "Reading company and industry reports";
  const peers = valueOf("outlookPeers").split(",").map((item) => cleanSecuritySymbol(item)).filter(Boolean);
  const relatedCompanies = valueOf("outlookRelated").split(",").map((item) => cleanSecuritySymbol(item)).filter(Boolean);
  setCompanyOutlookBusy("analyze");
  try {
    const outlook = await api(`/api/company-outlook/${encodeURIComponent(symbol)}`, {
      method: "POST",
      body: JSON.stringify({
        peers,
        industry: valueOf("outlookIndustry"),
        related_companies: relatedCompanies,
        related_effect: valueOf("outlookRelatedEffect"),
        horizon_months: Number(valueOf("outlookHorizon")) || 12,
        save_prediction: true,
      }),
    });
    renderCompanyOutlook(outlook);
    await loadCompanyOutlookHistory(symbol);
  } finally {
    setCompanyOutlookBusy();
  }
}

async function loadCompanyOutlookBacktest() {
  const symbol = cleanSecuritySymbol(valueOf("outlookSymbol"));
  const asOfDate = dateValue("outlookAsOfDate");
  $("outlookSymbol").value = symbol;
  if (!symbol || !asOfDate) {
    $("companyOutlookStatus").textContent = "Enter a target ticker and historical backtest date";
    if (!symbol) {
      $("outlookSymbol").setAttribute("aria-invalid", "true");
      $("outlookSymbol").focus();
    } else {
      $("outlookAsOfDate").setAttribute("aria-invalid", "true");
      $("outlookAsOfDate").focus();
    }
    return;
  }
  $("outlookSymbol").removeAttribute("aria-invalid");
  $("outlookAsOfDate").removeAttribute("aria-invalid");
  $("companyOutlookStatus").textContent = "Running historical report backtest";
  const peers = valueOf("outlookPeers").split(",").map((item) => cleanSecuritySymbol(item)).filter(Boolean);
  const relatedCompanies = valueOf("outlookRelated").split(",").map((item) => cleanSecuritySymbol(item)).filter(Boolean);
  setCompanyOutlookBusy("backtest");
  try {
    const result = await api(`/api/company-outlook/${encodeURIComponent(symbol)}/backtest`, {
      method: "POST",
      body: JSON.stringify({
        peers,
        industry: valueOf("outlookIndustry"),
        related_companies: relatedCompanies,
        related_effect: valueOf("outlookRelatedEffect"),
        horizon_months: Number(valueOf("outlookHorizon")) || 12,
        as_of_date: asOfDate,
      }),
    });
    renderCompanyOutlook(result.analysis || {});
    const evaluation = result.evaluation || {};
    const actual = evaluation.actual_direction || "pending";
    const actualLabel = t(actual.charAt(0).toUpperCase() + actual.slice(1));
    const backtestDate = t("Backtest from {date}").replace("{date}", formatDate(result.as_of_date));
    $("companyOutlookStatus").textContent = evaluation.accuracy_score == null
      ? `${backtestDate}: ${actualLabel}. ${companyOutlookNarrative(evaluation.evaluation || "")}`
      : `${backtestDate}: ${t("Evaluation grade")} ${outlookScoreText(evaluation.accuracy_score)} (${actualLabel}).`;
    await loadCompanyOutlookHistory(symbol);
  } finally {
    setCompanyOutlookBusy();
  }
}

async function evaluateCompanyOutlookPrediction(predictionId) {
  const evaluations = state.companyOutlookEvaluationUi ||= {};
  const selected = state.companyOutlookHistory.find((item) => item.id === predictionId);
  if (!selected) return;
  const ids = state.companyOutlookHistory.filter((item) => item.id === predictionId || (item.symbol === selected.symbol && companyOutlookCanCheck(item))).map((item) => item.id);
  if (ids.some((id) => evaluations[id]?.status === "checking")) return;
  const updates = new Map(ids.map((id) => [id, { status: "checking" }]));
  updates.forEach((ui, id) => { evaluations[id] = ui; });
  const isCurrent = () => state.companyOutlookEvaluationUi === evaluations && evaluations[predictionId] === updates.get(predictionId);
  const filter = state.companyOutlookHistorySymbol || "";
  const returnFocus = document.activeElement;
  ids.forEach(updateCompanyOutlookEvaluationUi);
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 60000);
  try {
    const result = await api(`/api/company-outlook/predictions/${encodeURIComponent(predictionId)}/evaluate`, {
      method: "POST", body: "{}", signal: controller.signal,
    });
    if (!isCurrent()) return;
    const { checked_predictions = [], failed_prediction_ids = [], ...primary } = result;
    const checked = new Map([primary, ...checked_predictions].filter((item) => !failed_prediction_ids.includes(item.id)).map((item) => [item.id, item]));
    updates.forEach((ui, id) => {
      if (failed_prediction_ids.includes(id)) ui.status = "error";
      else if (checked.has(id)) ui.status = "done";
      else delete evaluations[id];
    });
    const items = state.companyOutlookHistory.map((item) => checked.has(item.id) ? { ...item, ...checked.get(item.id) } : item);
    renderCompanyOutlookHistory({ ...(state.companyOutlookHistoryData || {}), items });
    try {
      if (filter === state.companyOutlookHistorySymbol) await loadCompanyOutlookHistory(filter, { signal: controller.signal });
    } catch {
      if (isCurrent()) updates.forEach((ui) => { if (ui.status === "done") ui.refreshFailed = true; });
    }
  } catch {
    if (isCurrent()) updates.forEach((ui) => { ui.status = "error"; });
  } finally {
    clearTimeout(timeout);
    if (isCurrent()) {
      ids.forEach(updateCompanyOutlookEvaluationUi);
      if (document.activeElement === returnFocus || document.activeElement === document.body) {
        const card = [...document.querySelectorAll("[data-company-outlook-prediction]")]
          .find((node) => node.dataset.companyOutlookPrediction === predictionId);
        card?.querySelector(".outlook-prediction-feedback")?.focus({ preventScroll: true });
      }
    }
  }
}

async function deleteCompanyOutlookPrediction(predictionId, symbol) {
  if (!confirm(`Remove the saved ${symbol || "company"} prediction? This cannot be undone.`)) return;
  await api(`/api/company-outlook/predictions/${encodeURIComponent(predictionId)}`, { method: "DELETE" });
  $("companyOutlookStatus").textContent = `${symbol || "Company"} prediction removed`;
  await loadCompanyOutlookHistory(valueOf("outlookSymbol"));
}

async function loadFinanceReport() {
  const symbol = cleanSecuritySymbol(valueOf("financeReportSymbol"));
  $("financeReportSymbol").value = symbol;
  if (!symbol) {
    $("financeReportStatus").textContent = t("Enter a ticker symbol");
    return;
  }
  $("financeReportStatus").textContent = t("Fetching online finance report");
  const report = await api(`/api/finance-reports/${encodeURIComponent(symbol)}`);
  renderFinanceReport(report);
}

function renderHistorySnapshots() {
  $("historyList").innerHTML = state.historySnapshots.length ? state.historySnapshots.map((snapshot) => `
    <div class="stack-item management-item">
      <b>${esc(formatDate(snapshot.snapshot_date))} · ${esc(cleanSourceLabel(snapshot.account_label) || snapshot.account_db_id)}</b>
      <span>Value ${fmt(snapshot.value, 0)} · Cash ${fmt(snapshot.cash, 0)} · Profit ${fmt(snapshot.profit, 0)} · ${pct(snapshot.profit_percent)}</span>
      <button class="secondary compact-button" type="button"
        data-edit-history-snapshot
        data-history-account="${esc(snapshot.account_db_id)}"
        data-history-date="${esc(snapshot.snapshot_date)}"
        data-history-value="${esc(snapshot.value)}"
        data-history-cash="${esc(snapshot.cash)}"
        data-history-profit="${esc(snapshot.profit)}"
        data-history-profit-percent="${esc(snapshot.profit_percent)}">Edit</button>
      <button class="secondary compact-button" type="button" data-delete-history-snapshot data-history-account="${esc(snapshot.account_db_id)}" data-history-date="${esc(snapshot.snapshot_date)}">Delete</button>
      <div class="sub">${esc(currencyDisplayLabel(snapshot.account?.currency || ""))} · ${esc(t(snapshot.source || "manual"))}</div>
    </div>
  `).join("") : '<div class="empty">No saved history points in this range</div>';
}

async function loadHistorySnapshots(filters = currentReportFilters()) {
  const params = reportQueryParams(filters, { includeDates: true });
  const data = await api(`/api/local/account-snapshots?${params}`);
  state.historySnapshots = data.items || [];
  renderHistorySnapshots();
}

async function saveHistorySnapshot() {
  const accountId = valueOf("historyAccount");
  if (!accountId) {
    $("historyStatus").textContent = "Choose an account before saving history";
    return;
  }
  const snapshotDate = dateValue("historyDate");
  if (valueOf("historyDate") && !snapshotDate) {
    $("historyStatus").textContent = t("Enter valid dates in dd/mm/yyyy format.");
    $("historyDate").focus();
    return;
  }
  const value = valueOf("historyValue");
  if (!value.trim() || !Number.isFinite(Number(value))) {
    $("historyStatus").textContent = t("Enter a total value before saving history. Blank values do not replace existing records.");
    $("historyValue").setAttribute("aria-invalid", "true");
    $("historyValue").focus();
    return;
  }
  $("historyValue").removeAttribute("aria-invalid");
  await api("/api/local/account-snapshots", {
    method: "POST",
    body: JSON.stringify({
      account_id: accountId,
      snapshot_date: snapshotDate || todayString(),
      value,
      cash: valueOf("historyCash") || 0,
      profit: valueOf("historyProfit") || 0,
      profit_percent: valueOf("historyProfitPercent") || 0,
    }),
  });
  $("historyStatus").textContent = "History point saved";
  ["historyValue", "historyCash", "historyProfit", "historyProfitPercent"].forEach((id) => { $(id).value = ""; });
  await Promise.all([loadReports(), loadPortfolio()]);
}

async function captureHistorySnapshot() {
  const snapshotDate = dateValue("historyDate");
  if (valueOf("historyDate") && !snapshotDate) {
    $("historyStatus").textContent = t("Enter valid dates in dd/mm/yyyy format.");
    $("historyDate").focus();
    return;
  }
  if (snapshotDate && snapshotDate < HISTORY_START_DATE) {
    $("historyStatus").textContent = t("Calculated history starts on {date}. Save an entered account value for an earlier date.").replace("{date}", formatDate(HISTORY_START_DATE));
    return;
  }
  const result = await api("/api/local/account-snapshots/capture", {
    method: "POST",
    body: JSON.stringify({ snapshot_date: snapshotDate || todayString(), investment_only: true }),
  });
  $("historyStatus").textContent = `Captured ${result.snapshots} account history points for ${formatDate(result.date)}`;
  await Promise.all([loadReports(), loadPortfolio()]);
}

async function loadReports() {
  const filters = currentReportFilters();
  if (["reportFrom", "reportTo"].some((id) => valueOf(id) && !dateValue(id)) || filters.date_from > filters.date_to) {
    $("reportsExportStatus").textContent = t("Enter a valid history range: From must be on or before To (dd/mm/yyyy).");
    return;
  }
  const trendParams = reportQueryParams(filters, { includeDates: true });
  const button = $("loadReports");
  const historyButton = $("updateReportHistory");
  const version = (state.reportLoadVersion || 0) + 1;
  state.reportLoadVersion = version;
  button.disabled = true;
  historyButton.disabled = true;
  button.setAttribute("aria-busy", "true");
  $("reportsExportStatus").textContent = t("Generating report");
  try {
    const { report, trend, snapshots } = await api(`/api/local/report-view?${trendParams}`);
    if (version !== state.reportLoadVersion) return;
    state.activeReportFilters = filters;
    state.activeReport = report;
    state.historySnapshots = snapshots.items || [];
    renderReportSummary(report);
    renderAccountTrend(trend);
    renderHistorySnapshots();
    $("reportsExportStatus").textContent = t(report.accounts
      ? `Report ready · ${report.accounts} accounts included`
      : "No accounts match these filters");
  } catch (error) {
    if (version === state.reportLoadVersion) {
      $("reportsExportStatus").textContent = t(error.message === "Invalid report date range"
        ? "Choose a report date range ending on or before today."
        : state.activeReport
        ? "Could not update the report. The previous report is still displayed. Try again."
        : "Could not load the report. Try again.");
    }
    throw error;
  } finally {
    if (version === state.reportLoadVersion) {
      button.disabled = false;
      historyButton.disabled = false;
      button.removeAttribute("aria-busy");
    }
  }
}

async function loadFunds() {
  const data = await api("/api/local/funds");
  state.localFunds = data.items || [];
  refreshFundAccountSelects();
  renderFundsOverview();
  rerenderPortfolioIfLoaded();
  renderPensionSimulatorControls();
  $("fundsList").innerHTML = state.localFunds.length ? state.localFunds.map((fund) => {
    const hasMonthlyEstimate = fund.kind === "Pension" && fund.monthly_estimate !== null && fund.monthly_estimate !== undefined;
    const estimate = hasMonthlyEstimate
      ? `<span>${esc(optionLabel("Saved"))} ${fmt(fund.amount, 0)} · ${esc(optionLabel("Monthly pension estimate"))} ${fmt(fund.monthly_estimate, 0)}</span>`
      : `<span>${esc(optionLabel("Saved"))} ${fmt(fund.amount, 0)} · <em class="muted-inline">${esc(optionLabel("Monthly pension estimate"))} ${esc(optionLabel("N/A"))}</em></span>`;
    const accountText = fund.account_label ? ` · ${esc(optionLabel("Account"))} ${esc(fund.account_label)}` : "";
    const historyChange = Number(fund.history_change || 0);
    const historyText = Number(fund.history_points || 0) > 1
      ? (state.language === "he"
        ? `התקדמות ${historyChange > 0 ? "+" : ""}${fmt(historyChange, 0)} (${historyChange > 0 ? "+" : ""}${pct(fund.history_change_percent)}) מאז ${formatDate(fund.history_first_date)}`
        : `Progress ${historyChange > 0 ? "+" : ""}${fmt(historyChange, 0)} (${historyChange > 0 ? "+" : ""}${pct(fund.history_change_percent)}) since ${formatDate(fund.history_first_date)}`)
      : (state.language === "he" ? `${fmt(fund.history_points || 0, 0)} נקודות היסטוריה שמורות` : `${fmt(fund.history_points || 0, 0)} saved history point`);
    return `
      <div class="stack-item management-item fund-management-item">
        <div class="fund-management-main">
          <b>${esc([optionLabel(fund.kind), fund.fund_name || "", fund.pension_id].filter(Boolean).join(" · "))}</b>
          ${estimate}
        </div>
        <div class="row-actions fund-management-actions">
          <button class="secondary compact-button" type="button" data-fund-history="${esc(fund.id)}">${esc(optionLabel("History"))}</button>
          <button class="secondary compact-button" type="button" data-edit-fund="${esc(fund.id)}">Edit</button>
          <button class="secondary compact-button" type="button" data-delete-fund="${esc(fund.id)}">Remove</button>
        </div>
        <div class="sub">${esc(historyText)}${fund.history_latest_date ? ` · ${esc(optionLabel("Updated"))} ${esc(formatDate(fund.history_latest_date))}` : ""} · ${(fund.persons || []).length ? `${(fund.persons || []).map(personLabel).map(esc).join(" · ")} · ` : ""}${esc(fund.comments || optionLabel("No comments"))}${accountText}</div>
      </div>
    `;
  }).join("") : '<div class="empty">No pension, provident, or savings funds yet</div>';
  renderPersonLists();
}

function resetFundHistoryForm() {
  state.editingFundHistoryId = "";
  $("fundHistoryDate").value = formatDate(todayString());
  $("fundHistoryAmount").value = "";
  $("fundHistoryComments").value = "";
  $("fundHistoryFormTitle").textContent = "Add saved amount";
  $("saveFundHistory").textContent = "Add history point";
  $("cancelFundHistoryEdit").hidden = true;
}

function renderFundAmountHistory(data) {
  const fund = data.fund || state.localFunds.find((item) => item.id === state.fundHistoryFundId) || {};
  const items = [...(data.items || [])].sort((left, right) => String(left.amount_date).localeCompare(String(right.amount_date)));
  state.fundAmountHistory = items;
  const first = items[0];
  const latest = items.at(-1);
  const change = first && latest ? Number(latest.amount || 0) - Number(first.amount || 0) : 0;
  const changePercent = first && Number(first.amount || 0) ? change / Math.abs(Number(first.amount)) * 100 : null;
  $("fundHistorySubtitle").textContent = `${[fund.kind, fund.fund_name, fund.pension_id].filter(Boolean).join(" · ")} · The latest dated balance is used as the current saved amount.`;
  $("fundHistorySummary").innerHTML = [
    ["Current saved amount", latest ? fmt(latest.amount, 0) : fmt(fund.amount, 0)],
    ["Total progress", items.length > 1 ? `${change > 0 ? "+" : ""}${fmt(change, 0)}` : "Not enough history"],
    ["Progress %", items.length > 1 ? `${changePercent > 0 ? "+" : ""}${pct(changePercent)}` : "Not enough history"],
    ["History points", items.length],
  ].map(([label, value]) => `<div class="stat"><b>${esc(value)}</b><span>${esc(label)}</span></div>`).join("");

  if (!items.length) {
    $("fundHistoryChart").innerHTML = '<div class="empty">Add the first dated amount to start tracking progress</div>';
  } else {
    const width = 900;
    const height = 260;
    const padLeft = 66;
    const padRight = 28;
    const padTop = 32;
    const padBottom = 46;
    const values = items.map((item) => Number(item.amount || 0));
    const rawMin = Math.min(...values);
    const rawMax = Math.max(...values);
    const padding = Math.max((rawMax - rawMin) * 0.15, rawMax * 0.03, 1);
    const minValue = Math.max(0, rawMin - padding);
    const maxValue = rawMax + padding;
    const plotWidth = width - padLeft - padRight;
    const plotHeight = height - padTop - padBottom;
    const pointX = (index) => items.length === 1 ? padLeft + plotWidth / 2 : padLeft + (index / (items.length - 1)) * plotWidth;
    const pointY = (amount) => padTop + (1 - (Number(amount) - minValue) / (maxValue - minValue || 1)) * plotHeight;
    const line = items.map((item, index) => `${index ? "L" : "M"} ${pointX(index)} ${pointY(item.amount)}`).join(" ");
    const area = `${line} L ${pointX(items.length - 1)} ${padTop + plotHeight} L ${pointX(0)} ${padTop + plotHeight} Z`;
    const points = items.map((item, index) => `
      <circle cx="${pointX(index)}" cy="${pointY(item.amount)}" r="5">
        <title>${esc(`${formatDate(item.amount_date)} · Saved ${fmt(item.amount, 0)}`)}</title>
      </circle>
    `).join("");
    const dateLabels = items.length === 1
      ? `<text x="${padLeft + plotWidth / 2}" y="${height - 12}" text-anchor="middle">${esc(formatDate(first.amount_date))}</text>`
      : `<text x="${padLeft}" y="${height - 12}">${esc(formatDate(first.amount_date))}</text><text x="${padLeft + plotWidth}" y="${height - 12}" text-anchor="end">${esc(formatDate(latest.amount_date))}</text>`;
    $("fundHistoryChart").innerHTML = `
      <div class="chart-header">
        <div>
          <div class="chart-title">Saved amount progress</div>
          <small class="chart-subtitle">Each point is a balance entered for that date.</small>
        </div>
      </div>
      <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Saved amount progress over time">
        <line x1="${padLeft}" y1="${padTop}" x2="${padLeft}" y2="${padTop + plotHeight}"></line>
        <line x1="${padLeft}" y1="${padTop + plotHeight}" x2="${padLeft + plotWidth}" y2="${padTop + plotHeight}"></line>
        <text x="8" y="${padTop + 5}">${fmt(maxValue, 0)}</text>
        <text x="8" y="${padTop + plotHeight}">${fmt(minValue, 0)}</text>
        <path class="fund-history-area" d="${area}"></path>
        <path class="fund-history-line" d="${line}"></path>
        ${points}
        ${dateLabels}
      </svg>`;
  }

  $("fundHistoryRows").innerHTML = items.length ? [...items].reverse().map((item, reverseIndex) => {
    const index = items.length - 1 - reverseIndex;
    const previous = index > 0 ? items[index - 1] : null;
    const delta = previous ? Number(item.amount || 0) - Number(previous.amount || 0) : null;
    return `<tr>
      <td data-label="Date">${esc(formatDate(item.amount_date))}</td>
      <td data-label="Saved amount"><b>${fmt(item.amount, 0)}</b></td>
      <td data-label="Change" class="${delta > 0 ? "positive" : delta < 0 ? "negative" : ""}">${delta === null ? "Opening" : `${delta > 0 ? "+" : ""}${fmt(delta, 0)}`}</td>
      <td data-label="Comments">${esc(item.comments || cleanSourceLabel(item.source) || "—")}</td>
      <td data-label="Actions"><div class="row-actions"><button class="secondary compact-button" type="button" data-edit-fund-history="${esc(item.id)}">Edit</button><button class="secondary compact-button" type="button" data-delete-fund-history="${esc(item.id)}">Delete</button></div></td>
    </tr>`;
  }).join("") : '<tr><td colspan="5" class="empty-cell">No saved amount history yet</td></tr>';
}

async function loadFundAmountHistory() {
  if (!state.fundHistoryFundId) return;
  const data = await api(`/api/local/funds/${encodeURIComponent(state.fundHistoryFundId)}/amount-history`);
  renderFundAmountHistory(data);
}

async function openFundAmountHistory(fundId) {
  const fund = state.localFunds.find((item) => item.id === fundId);
  if (!fund) return;
  state.fundHistoryFundId = fund.id;
  resetFundHistoryForm();
  $("fundHistoryStatus").textContent = "Loading saved amounts";
  openModal("fundHistoryModal");
  await loadFundAmountHistory();
  $("fundHistoryStatus").textContent = "";
}

function editFundAmountHistory(historyId) {
  const item = state.fundAmountHistory.find((row) => row.id === historyId);
  if (!item) return;
  state.editingFundHistoryId = item.id;
  $("fundHistoryDate").value = formatDate(item.amount_date);
  $("fundHistoryAmount").value = item.amount;
  $("fundHistoryComments").value = item.comments || "";
  $("fundHistoryFormTitle").textContent = "Edit saved amount";
  $("saveFundHistory").textContent = "Update history point";
  $("cancelFundHistoryEdit").hidden = false;
  $("fundHistoryStatus").textContent = `Editing ${formatDate(item.amount_date)}`;
}

async function saveFundAmountHistory() {
  const amount = Number(valueOf("fundHistoryAmount") || 0);
  const amountDate = dateValue("fundHistoryDate");
  if (!amountDate) {
    $("fundHistoryStatus").textContent = "Date is required";
    return;
  }
  if (amount <= 0) {
    $("fundHistoryStatus").textContent = "Saved amount must be greater than zero";
    return;
  }
  const editingId = state.editingFundHistoryId;
  const path = editingId
    ? `/api/local/funds/${encodeURIComponent(state.fundHistoryFundId)}/amount-history/${encodeURIComponent(editingId)}`
    : `/api/local/funds/${encodeURIComponent(state.fundHistoryFundId)}/amount-history`;
  await api(path, {
    method: editingId ? "PUT" : "POST",
    body: JSON.stringify({ amount_date: amountDate, amount, comments: valueOf("fundHistoryComments") }),
  });
  resetFundHistoryForm();
  $("fundHistoryStatus").textContent = editingId ? "History point updated" : "History point added";
  await Promise.all([loadFundAmountHistory(), loadFunds(), loadReports()]);
}

async function deleteFundAmountHistory(historyId) {
  if (!confirm("Delete this saved amount from the fund history?")) return;
  await api(`/api/local/funds/${encodeURIComponent(state.fundHistoryFundId)}/amount-history/${encodeURIComponent(historyId)}`, { method: "DELETE" });
  if (state.editingFundHistoryId === historyId) resetFundHistoryForm();
  $("fundHistoryStatus").textContent = "History point deleted";
  await Promise.all([loadFundAmountHistory(), loadFunds(), loadReports()]);
}

function numberValue(id) {
  const value = valueOf(id);
  return value === "" ? "" : Number(value);
}

function ageFromBirthDate(value) {
  if (!value) return "";
  const birth = new Date(`${value}T00:00:00`);
  if (Number.isNaN(birth.getTime())) return "";
  const today = new Date();
  const diffDays = (Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()) - Date.UTC(birth.getFullYear(), birth.getMonth(), birth.getDate())) / 86400000;
  return diffDays >= 0 ? Math.round((diffDays / 365.2425) * 100) / 100 : "";
}

function personLabel(person) {
  const age = person.age ?? ageFromBirthDate(person.birth_date);
  return `${personFullName(person)} · ${formatDate(person.birth_date)}${age ? ` · ${optionLabel("Age")} ${fmt(age, 1)}` : ""}`;
}

function addPersonTo(listKey, nameId, birthDateId, statusId) {
  const name = valueOf(nameId);
  const birthDate = dateValue(birthDateId);
  if (!birthDate) {
    $(statusId).textContent = "Birthday is required for a family member";
    return;
  }
  state[listKey].push({ name: name || `Person ${state[listKey].length + 1}`, birth_date: birthDate });
  $(nameId).value = "";
  $(birthDateId).value = "";
  renderPersonLists();
}

function renderPersonList(id, people, deleteAttr) {
  const frame = $(id);
  if (!frame) return;
  frame.innerHTML = people.length ? people.map((person, index) => `
    <div class="person-chip">
      <span>${esc(personLabel(person))}</span>
      <button class="secondary compact-button" type="button" ${deleteAttr}="${index}">Remove</button>
    </div>
  `).join("") : '<div class="empty compact-empty">No family members added</div>';
}

function renderPersonLists() {
  renderPersonList("localAccountPersons", state.localAccountPersons, "data-delete-local-person");
  renderPersonList("editAccountPersons", state.editAccountPersons, "data-delete-edit-person");
}

function renderPensionSimulatorControls() {
  renderSimulationPersonOptions();
  renderPensionInsuranceControls();
  renderPensionPeriods();
  renderPensionRates();
  renderPensionScenarios();
  renderPensionSimulationResults();
  syncSimulationFactorState();
  syncPensionPeriodFromMode();
  syncPensionRateFromMode();
  syncScenarioDerivedFields();
  updatePensionActionStates();
}

function coverageOptionsHtml(values, selected, emptyLabel = "No coverage") {
  const current = selected === undefined || selected === null ? "" : String(selected);
  return `<option value=""${current === "" ? " selected" : ""}>${esc(emptyLabel)}</option>` + values.map((value) => (
    `<option value="${esc(value)}"${String(value) === current ? " selected" : ""}>${esc(value)}%</option>`
  )).join("");
}

function renderPensionInsuranceControls() {
  const disability = $("simDisabilityCoverage");
  const spouse = $("simSpouseSurvivorsCoverage");
  const children = $("simChildrenSurvivorsCoverage");
  if (!disability || !spouse || !children) return;
  disability.innerHTML = coverageOptionsHtml(DISABILITY_COVERAGE_OPTIONS, disability.value);
  spouse.innerHTML = coverageOptionsHtml(SPOUSE_SURVIVORS_OPTIONS, spouse.value);
  children.innerHTML = coverageOptionsHtml(CHILDREN_SURVIVORS_OPTIONS, children.value);
  syncPensionInsuranceTrack({ force: true });
}

function syncPensionInsuranceTrack({ force = false } = {}) {
  const trackId = valueOf("simInsuranceTrack") || "comprehensive";
  const track = PENSION_INSURANCE_TRACKS[trackId];
  if (!track || trackId === "custom") return;
  const fields = [
    ["simDisabilityCoverage", track.disability],
    ["simSpouseSurvivorsCoverage", track.spouse],
    ["simChildrenSurvivorsCoverage", track.children],
  ];
  fields.forEach(([id, value]) => {
    const input = $(id);
    if (input && (force || input.value === "")) input.value = String(value);
  });
  const factor = $("simSurvivorsFactor");
  if (factor && !factor.value) factor.value = "200";
}

function pensionInsuranceTrackFor(period) {
  const disability = Number(period?.disability_coverage_percent ?? 0);
  const spouse = Number(period?.spouse_survivors_coverage_percent ?? 0);
  const children = Number(period?.children_survivors_coverage_percent ?? 0);
  const match = Object.entries(PENSION_INSURANCE_TRACKS).find(([, track]) => (
    track.disability === disability && track.spouse === spouse && track.children === children
  ));
  return match?.[0] || "custom";
}

function syncSimulationFactorState() {
  const factorInput = $("simFactor");
  if (!factorInput) return;
  factorInput.disabled = false;
  factorInput.classList.remove("muted-control");
  factorInput.placeholder = "Payout factor";
  factorInput.title = "Pension payout factor";
  if (!factorInput.value) factorInput.value = "200";
}

function renderSimulationPersonOptions() {
  const select = $("simPersonSource");
  if (!select) return;
  const current = select.value;
  const people = state.familyMembers;
  select.innerHTML = '<option value="">Choose person</option>' + people.map((person, index) => (
    `<option value="${index}">${esc(personLabel(person))}</option>`
  )).join("");
  select.value = [...select.options].some((option) => option.value === current) ? current : (people.length === 1 ? "0" : "");
  if (select.value) applySimulationPerson();
}

function selectedSimulationPerson() {
  const people = state.familyMembers;
  const raw = valueOf("simPersonSource");
  if (raw === "") return null;
  const index = Number(raw);
  return Number.isInteger(index) ? people[index] : null;
}

function sameSimulationPerson(left, right) {
  if (!left || !right) return false;
  const leftMember = String(left.member_id || left.id || "").trim();
  const rightMember = String(right.member_id || right.id || "").trim();
  if (leftMember && rightMember) return leftMember === rightMember;
  const leftBirth = parseDateInput(left.birth_date || "");
  const rightBirth = parseDateInput(right.birth_date || "");
  if (!leftBirth || leftBirth !== rightBirth) return false;
  const leftName = personFullName(left).toLowerCase();
  const rightName = personFullName(right).toLowerCase();
  if (leftName === rightName) return true;
  return [leftName, rightName].some((name) => /^person \d+$/.test(name) || name === "family member");
}

function scenarioPerson(scenario) {
  const raw = scenario?.person_index;
  if (raw !== "" && raw !== undefined && raw !== null) {
    const index = Number(raw);
    if (Number.isInteger(index) && state.familyMembers[index]) return state.familyMembers[index];
  }
  return state.familyMembers.find((person) => sameSimulationPerson(person, {
    name: scenario?.person_name,
    birth_date: scenario?.birth_date,
  })) || null;
}

function scenarioGender(scenario) {
  return String(scenario?.gender || scenarioPerson(scenario)?.gender || "").trim();
}

function scenarioInsuranceSex(scenario) {
  const text = scenarioGender(scenario).toLowerCase();
  if (["male", "m", "man", "זכר", "גבר"].includes(text)) return "male";
  if (["female", "f", "woman", "נקבה", "אישה", "אשה"].includes(text)) return "female";
  return "";
}

function scenarioNeedsGenderForInsurance(scenario) {
  const rows = scenario?.income_periods || [];
  const hasInsurance = rows.some((period) => (
    Number(period?.disability_coverage_percent || 0) > 0
    || Number(period?.spouse_survivors_coverage_percent || 0) > 0
    || Number(period?.children_survivors_coverage_percent || 0) > 0
  ));
  return hasInsurance && !scenarioInsuranceSex(scenario);
}

function pensionSimulationPayloadScenarios() {
  return state.pensionScenarios.map((scenario) => ({
    ...scenario,
    gender: scenarioInsuranceSex(scenario) || scenarioGender(scenario),
  }));
}

function simulationFundsForPerson(person, kind = "Pension") {
  if (!person) return [];
  return state.localFunds.filter((fund) => {
    if ((fund.kind || "Pension") !== kind) return false;
    return (fund.persons || []).some((fundPerson) => sameSimulationPerson(person, fundPerson));
  });
}

function simulationPersonAmount(person, kind = "Pension") {
  return sum(simulationFundsForPerson(person, kind).map((fund) => Number(fund.amount || 0)));
}

function applySimulationPersonAmount() {
  const person = selectedSimulationPerson();
  if (!person) return;
  const amount = simulationPersonAmount(person, "Pension");
  $("simAmount").value = amount || "";
}

function syncScenarioDerivedFields() {
  document.querySelectorAll(".scenario-internal-field").forEach((node) => {
    node.hidden = true;
  });
}

function applySimulationPerson() {
  const person = selectedSimulationPerson();
  if (person) {
    setDateField("simBirthDate", person.birth_date || "");
    $("simCurrentAge").value = ageFromBirthDate(person.birth_date);
    if (person.retire_age) $("simRetireAge").value = person.retire_age;
    applySimulationPersonAmount();
  }
  syncScenarioDerivedFields();
}

function syncPensionPeriodFromMode() {
  const custom = valueOf("simPeriodFromMode") === "custom";
  const input = $("simPeriodFrom");
  const field = $("simPeriodFromField");
  if (!input) return;
  input.hidden = !custom;
  if (field) field.hidden = !custom;
  if (!custom) input.value = "";
}

function syncPensionRateFromMode() {
  const custom = valueOf("simRateFromMode") === "custom";
  const input = $("simRateFrom");
  const field = $("simRateFromField");
  if (!input) return;
  input.hidden = !custom;
  if (field) field.hidden = !custom;
  if (!custom) input.value = "";
}

function pensionPeriodSummary() {
  const scenario = activePensionScenario();
  const rows = scenario?.income_periods || [];
  if (!scenario) return "No scenario selected";
  if (!rows.length) return "No salary periods";
  return `${rows.length} salary period${rows.length === 1 ? "" : "s"}`;
}

function activePensionScenario() {
  const index = state.activePensionScenarioIndex;
  return Number.isInteger(index) && state.pensionScenarios[index] ? state.pensionScenarios[index] : null;
}

function selectedPensionScenarioRows() {
  const scenario = activePensionScenario();
  return scenario?.income_periods || [];
}

function selectedPensionReturnRows() {
  const scenario = activePensionScenario();
  return scenario?.return_periods || [];
}

function projectionFormValid() {
  const person = selectedSimulationPerson();
  const currentAge = numberValue("simCurrentAge") || ageFromBirthDate(dateValue("simBirthDate"));
  const retireAge = numberValue("simRetireAge");
  const factor = numberValue("simFactor") || 200;
  return Boolean(person)
    && Boolean(valueOf("simName"))
    && Number.isFinite(Number(currentAge))
    && Number(currentAge) > 0
    && Number.isFinite(Number(retireAge))
    && Number(retireAge) > Number(currentAge)
    && Number.isFinite(Number(factor))
    && Number(factor) > 0;
}

function pensionPeriodFormValid() {
  const scenario = activePensionScenario();
  if (!scenario) return false;
  const fromAge = valueOf("simPeriodFromMode") === "now" ? scenario.current_age : numberValue("simPeriodFrom");
  const toAge = numberValue("simPeriodTo");
  const spouse = numberValue("simSpouseSurvivorsCoverage") || 0;
  const children = numberValue("simChildrenSurvivorsCoverage") || 0;
  const survivorsFactor = numberValue("simSurvivorsFactor");
  return Number.isFinite(Number(fromAge))
    && Number.isFinite(Number(toAge))
    && Number(toAge) > Number(fromAge)
    && (!(spouse > 0 || children > 0) || (Number.isFinite(Number(survivorsFactor)) && Number(survivorsFactor) > 0));
}

function pensionRateFormValid() {
  const scenario = activePensionScenario();
  if (!scenario) return false;
  const fromAge = valueOf("simRateFromMode") === "now" ? scenario.current_age : numberValue("simRateFrom");
  const toAge = numberValue("simRateTo");
  const annualReturn = numberValue("simRateAnnual");
  return Number.isFinite(Number(fromAge))
    && Number.isFinite(Number(toAge))
    && Number(toAge) > Number(fromAge)
    && annualReturn !== ""
    && Number.isFinite(Number(annualReturn));
}

function scheduleAgeLabel(value) {
  return String(Math.round(Number(value) * 100) / 100);
}

function pensionScheduleCoverageIssue(scenario, field, label) {
  const currentAge = Number(scenario?.current_age);
  const retireAge = Number(scenario?.retire_age);
  if (!Number.isFinite(currentAge) || !Number.isFinite(retireAge) || retireAge <= currentAge) return "";
  const tolerance = 1e-6;
  const sourceRows = Array.isArray(scenario?.[field]) ? scenario[field] : [];
  const periods = sourceRows.map((period) => ({
    fromAge: Math.max(Number(period?.from_age), currentAge),
    toAge: Math.min(Number(period?.to_age), retireAge),
    annualReturn: period?.annual_return,
  })).filter((period) => (
    Number.isFinite(period.fromAge)
    && Number.isFinite(period.toAge)
    && period.toAge > currentAge + tolerance
    && period.fromAge < retireAge - tolerance
  )).sort((left, right) => left.fromAge - right.fromAge);
  let cursor = currentAge;
  if (!periods.length) {
    return `${label} schedule is missing ages ${scheduleAgeLabel(currentAge)}–${scheduleAgeLabel(retireAge)}.`;
  }
  for (const period of periods) {
    if (field === "return_periods" && (
      period.annualReturn === ""
      || period.annualReturn === null
      || period.annualReturn === undefined
      || !Number.isFinite(Number(period.annualReturn))
    )) {
      return "Return schedule has an invalid annual return.";
    }
    if (period.fromAge > cursor + tolerance) {
      return `${label} schedule is missing ages ${scheduleAgeLabel(cursor)}–${scheduleAgeLabel(period.fromAge)}.`;
    }
    if (period.fromAge < cursor - tolerance) {
      return `${label} schedule has overlapping periods at ages ${scheduleAgeLabel(period.fromAge)}–${scheduleAgeLabel(Math.min(cursor, period.toAge))}.`;
    }
    cursor = Math.max(cursor, period.toAge);
  }
  if (cursor < retireAge - tolerance) {
    return `${label} schedule is missing ages ${scheduleAgeLabel(cursor)}–${scheduleAgeLabel(retireAge)}.`;
  }
  return "";
}

function pensionScenarioScheduleIssue(scenario) {
  return pensionScheduleCoverageIssue(scenario, "income_periods", "Salary")
    || pensionScheduleCoverageIssue(scenario, "return_periods", "Return");
}

function scenarioHasProfitRates(scenario) {
  return !pensionScheduleCoverageIssue(scenario, "return_periods", "Return");
}

function pensionScenarioKey() {
  return JSON.stringify(state.pensionScenarios.map((scenario) => ({
    name: scenario.name,
    kind: scenario.kind,
    gender: scenarioInsuranceSex(scenario) || scenarioGender(scenario),
    current_age: scenario.current_age,
    retire_age: scenario.retire_age,
    amount: scenario.amount,
    factor: scenario.factor,
    income_periods: scenario.income_periods || [],
    return_periods: scenario.return_periods || [],
  })));
}

function schedulePensionSimulationAutoRun() {
  const key = pensionScenarioKey();
  if (!key || key === state.pensionSimulationKey || key === state.pensionSimulationAutoRunningKey || key === state.pensionSimulationErrorKey) return;
  state.pensionSimulationAutoRunningKey = key;
  setTimeout(() => {
    if (state.pensionSimulationAutoRunningKey !== key || key !== pensionScenarioKey()) return;
    runPensionSimulation({ silent: true }).catch((error) => {
      state.pensionSimulationAutoRunningKey = "";
      state.pensionSimulationErrorKey = key;
      state.pensionSimulationError = error.message;
      $("pensionSimulationStatus").textContent = `Error: ${error.message}`;
      savePensionSimulationState();
      renderPensionSimulationResults();
      renderFundsOverview();
    });
  }, 0);
}

function savePensionSimulationState() {
  try {
    localStorage.setItem(PENSION_SIMULATION_STORAGE_KEY, JSON.stringify({
      scenarios: state.pensionScenarios,
      results: state.pensionSimulationResults,
      grid: state.pensionSimulationGrid,
      key: state.pensionSimulationKey,
      errorKey: state.pensionSimulationErrorKey,
      error: state.pensionSimulationError,
      activeIndex: state.activePensionScenarioIndex,
    }));
    scheduleClientStateSync();
  } catch (error) {
    appWarn("pension.storage.save_failed", { message: error.message });
  }
}

function loadPensionSimulationState() {
  try {
    const raw = localStorage.getItem(PENSION_SIMULATION_STORAGE_KEY);
    if (!raw) return;
    const saved = JSON.parse(raw);
    state.pensionScenarios = Array.isArray(saved.scenarios) ? saved.scenarios : [];
    state.activePensionScenarioIndex = Number.isInteger(saved.activeIndex) && state.pensionScenarios[saved.activeIndex]
      ? saved.activeIndex
      : null;
    const key = pensionScenarioKey();
    if (saved.errorKey && saved.errorKey === key) {
      state.pensionSimulationErrorKey = saved.errorKey;
      state.pensionSimulationError = saved.error || "";
    }
    if (saved.key && saved.key === key && Array.isArray(saved.results)) {
      state.pensionSimulationResults = saved.results;
      state.pensionSimulationGrid = saved.grid || { baseScenarios: state.pensionScenarios };
      state.pensionSimulationKey = saved.key;
    }
  } catch (error) {
    appWarn("pension.storage.load_failed", { message: error.message });
  }
}

function updatePensionActionStates() {
  const hasActiveScenario = Boolean(activePensionScenario());
  const projectionButton = $("addPensionScenario");
  if (projectionButton) {
    projectionButton.disabled = !projectionFormValid();
    projectionButton.textContent = hasActiveScenario ? "Save changes" : "Save scenario";
    projectionButton.title = hasActiveScenario
      ? "Save the changes to this retirement scenario."
      : "Save this retirement scenario.";
  }
  const editorTitle = $("pensionScenarioFormTitle");
  if (editorTitle) editorTitle.textContent = hasActiveScenario ? "Edit scenario" : "Create scenario";
  const periodButton = $("addPensionPeriod");
  if (periodButton) periodButton.disabled = !pensionPeriodFormValid();
  const rateButton = $("addPensionRate");
  if (rateButton) rateButton.disabled = !pensionRateFormValid();
  const stopButton = $("pensionStopWorkNow");
  if (stopButton) stopButton.disabled = !hasActiveScenario;
  const showPeriodButton = $("showPensionPeriodEntry");
  const salaryIssue = hasActiveScenario
    ? pensionScheduleCoverageIssue(activePensionScenario(), "income_periods", "Salary")
    : "";
  if (showPeriodButton) {
    showPeriodButton.disabled = !hasActiveScenario || !salaryIssue.includes("is missing ages");
    showPeriodButton.title = !hasActiveScenario
      ? "Choose a scenario before adding salary periods."
      : salaryIssue || "The salary schedule already covers the full age range.";
  }
  const showRateButton = $("showPensionRateEntry");
  const returnIssue = hasActiveScenario
    ? pensionScheduleCoverageIssue(activePensionScenario(), "return_periods", "Return")
    : "";
  if (showRateButton) {
    showRateButton.disabled = !hasActiveScenario || !returnIssue.includes("is missing ages");
    showRateButton.title = !hasActiveScenario
      ? "Choose a scenario before adding return periods."
      : returnIssue || "The return schedule already covers the full age range.";
  }
  const runButton = $("runPensionSimulation");
  const scheduleProblem = state.pensionScenarios.map((scenario) => ({
    scenario,
    issue: pensionScenarioScheduleIssue(scenario),
  })).find((item) => item.issue);
  const scheduleProblemText = scheduleProblem
    ? `${scheduleProblem.scenario.name}: ${scheduleProblem.issue}`
    : "";
  if (runButton) {
    runButton.disabled = !state.pensionScenarios.length || Boolean(scheduleProblem);
    runButton.title = !state.pensionScenarios.length
      ? "Save at least one scenario before running the comparison."
      : scheduleProblem
        ? scheduleProblemText
        : "Calculate and compare every saved scenario.";
  }
  const runHint = $("pensionRunHint");
  if (runHint) {
    runHint.textContent = !state.pensionScenarios.length
      ? "Save a scenario and add its return periods before running the comparison."
      : scheduleProblem
        ? scheduleProblemText
        : "All scenarios are ready to compare.";
  }
}

function resetPensionPeriodForm() {
  ["simPeriodFrom", "simPeriodTo", "simPeriodIncome", "simPeriodContribution", "simPeriodDeposit"].forEach((id) => {
    const input = $(id);
    if (input) input.value = "";
  });
  const mode = $("simPeriodFromMode");
  if (mode) mode.value = "now";
  const track = $("simInsuranceTrack");
  if (track) track.value = "comprehensive";
  syncPensionInsuranceTrack({ force: true });
  const factor = $("simSurvivorsFactor");
  if (factor) factor.value = "200";
  syncPensionPeriodFromMode();
  updatePensionActionStates();
}

function resetPensionRateForm() {
  ["simRateFrom", "simRateTo", "simRateAnnual"].forEach((id) => {
    const input = $(id);
    if (input) input.value = "";
  });
  const mode = $("simRateFromMode");
  if (mode) mode.value = "now";
  syncPensionRateFromMode();
  updatePensionActionStates();
}

function setPensionEntryVisibility(entryId, triggerId, visible, focusId, { focus = true } = {}) {
  const entry = $(entryId);
  const trigger = $(triggerId);
  if (!entry || !trigger) return;
  entry.hidden = !visible;
  trigger.hidden = visible;
  trigger.setAttribute("aria-expanded", String(visible));
  if (!focus) return;
  requestAnimationFrame(() => {
    const target = visible ? $(focusId) : trigger;
    target?.focus();
  });
}

function nextPensionScheduleStart(scenario, field) {
  const currentAge = Number(scenario?.current_age);
  const retireAge = Number(scenario?.retire_age);
  if (!Number.isFinite(currentAge) || !Number.isFinite(retireAge)) return currentAge;
  const periods = (Array.isArray(scenario?.[field]) ? scenario[field] : []).map((period) => ({
    fromAge: Math.max(Number(period?.from_age), currentAge),
    toAge: Math.min(Number(period?.to_age), retireAge),
  })).filter((period) => Number.isFinite(period.fromAge) && Number.isFinite(period.toAge) && period.toAge > period.fromAge)
    .sort((left, right) => left.fromAge - right.fromAge);
  let cursor = currentAge;
  for (const period of periods) {
    if (period.fromAge > cursor + 1e-6) return cursor;
    if (period.fromAge <= cursor + 1e-6 && period.toAge > cursor) cursor = period.toAge;
  }
  return Math.min(cursor, retireAge);
}

function openPensionPeriodEntry() {
  resetPensionPeriodForm();
  const scenario = activePensionScenario();
  const nextAge = nextPensionScheduleStart(scenario, "income_periods");
  if (Number.isFinite(nextAge) && nextAge > Number(scenario?.current_age) + 1e-6) {
    $("simPeriodFromMode").value = "custom";
    $("simPeriodFrom").value = scheduleAgeLabel(nextAge);
    syncPensionPeriodFromMode();
  }
  setPensionEntryVisibility("pensionPeriodEntry", "showPensionPeriodEntry", true, "simPeriodFromMode");
}

function closePensionPeriodEntry({ focus = true } = {}) {
  resetPensionPeriodForm();
  setPensionEntryVisibility("pensionPeriodEntry", "showPensionPeriodEntry", false, "simPeriodFromMode", { focus });
}

function openPensionRateEntry() {
  resetPensionRateForm();
  const scenario = activePensionScenario();
  const nextAge = nextPensionScheduleStart(scenario, "return_periods");
  if (Number.isFinite(nextAge) && nextAge > Number(scenario?.current_age) + 1e-6) {
    $("simRateFromMode").value = "custom";
    $("simRateFrom").value = scheduleAgeLabel(nextAge);
    syncPensionRateFromMode();
  }
  setPensionEntryVisibility("pensionRateEntry", "showPensionRateEntry", true, "simRateFromMode");
}

function closePensionRateEntry({ focus = true } = {}) {
  resetPensionRateForm();
  setPensionEntryVisibility("pensionRateEntry", "showPensionRateEntry", false, "simRateFromMode", { focus });
}

function openPensionPeriodModal(index = state.activePensionScenarioIndex) {
  if (Number.isInteger(index) && state.pensionScenarios[index]) {
    state.activePensionScenarioIndex = index;
  }
  const scenario = activePensionScenario();
  if (!scenario) {
    $("pensionProjectionStatus").textContent = "Add or edit a scenario before adding salary periods";
    return;
  }
  resetPensionPeriodForm();
  resetPensionRateForm();
  setPensionEntryVisibility("pensionPeriodEntry", "showPensionPeriodEntry", false, "simPeriodFromMode", { focus: false });
  setPensionEntryVisibility("pensionRateEntry", "showPensionRateEntry", false, "simRateFromMode", { focus: false });
  const name = $("pensionPeriodProjectionName");
  if (name) name.textContent = scenario.name;
  const status = $("pensionPeriodStatus");
  if (status) status.textContent = pensionScenarioScheduleIssue(scenario);
  renderPensionScenarios();
  renderPensionPeriods();
  renderPensionRates();
  openModal("pensionPeriodModal", document.activeElement, { focusId: "pensionPeriodTitle" });
}

function currentPensionScenario() {
  const person = selectedSimulationPerson();
  const birthDate = dateValue("simBirthDate") || person?.birth_date || "";
  const kind = "Pension";
  const personAmount = simulationPersonAmount(person, kind);
  const existing = activePensionScenario();
  return {
    name: valueOf("simName"),
    kind,
    birth_date: birthDate,
    gender: person?.gender || "",
    person_name: person?.name || "",
    person_index: valueOf("simPersonSource"),
    current_age: numberValue("simCurrentAge") || ageFromBirthDate(birthDate),
    retire_age: numberValue("simRetireAge") || person?.retire_age,
    amount: personAmount || numberValue("simAmount") || 0,
    annual_return: 0,
    monthly_income: 0,
    contribution_percent: 0,
    monthly_deposit: 0,
    factor: numberValue("simFactor") || 200,
    income_periods: (existing?.income_periods || []).map((period) => ({ ...period })),
    return_periods: (existing?.return_periods || []).map((period) => ({ ...period })),
  };
}

function pensionPeriodCoverageSelect(index, field, values, selected) {
  return `<select data-pension-period-index="${index}" data-pension-period-field="${esc(field)}">${coverageOptionsHtml(values, selected)}</select>`;
}

function pensionPeriodTrackSelect(index, period) {
  const selected = period?.insurance_track || pensionInsuranceTrackFor(period);
  return `
    <select data-pension-period-index="${index}" data-pension-period-field="insurance_track">
      ${Object.entries(PENSION_INSURANCE_TRACKS).map(([id, track]) => (
        `<option value="${esc(id)}"${id === selected ? " selected" : ""}>${esc(track.label)}</option>`
      )).join("")}
    </select>
  `;
}

function renderPensionPeriods() {
  const frame = $("pensionPeriodRows");
  if (!frame) return;
  const scenario = activePensionScenario();
  const rows = selectedPensionScenarioRows();
  if (!scenario) {
    frame.innerHTML = '<div class="empty compact-empty">Choose a scenario before adding salary periods</div>';
    updatePensionActionStates();
    return;
  }
  frame.innerHTML = rows.length ? rows.map((period, index) => `
    <article class="retirement-period-card" aria-label="Salary period ${index + 1}">
      <div class="retirement-period-card-head">
        <h4>Salary period ${index + 1}</h4>
        <button class="secondary compact-button" type="button" data-delete-pension-period="${index}" title="Remove this salary period from the selected scenario.">Remove</button>
      </div>
      <div class="retirement-period-fields salary-period-fields">
        <div class="retirement-period-group">
        <label class="management-field"><span>From age</span><input data-pension-period-index="${index}" data-pension-period-field="from_age" type="number" min="0" step="0.1" value="${esc(period.from_age ?? "")}" /></label>
        <label class="management-field"><span>To age</span><input data-pension-period-index="${index}" data-pension-period-field="to_age" type="number" min="0" step="0.1" value="${esc(period.to_age ?? "")}" /></label>
        <label class="management-field"><span>Monthly salary</span><input data-pension-period-index="${index}" data-pension-period-field="monthly_income" type="number" min="0" step="0.01" value="${esc(period.monthly_income ?? 0)}" /></label>
        <label class="management-field"><span>Pension deposit %</span><input data-pension-period-index="${index}" data-pension-period-field="contribution_percent" type="number" min="0" step="0.01" value="${esc(period.contribution_percent ?? 0)}" /></label>
        <label class="management-field"><span>Extra monthly deposit</span><input data-pension-period-index="${index}" data-pension-period-field="monthly_deposit" type="number" min="0" step="0.01" value="${esc(period.monthly_deposit ?? 0)}" /></label>
        </div>
        <div class="retirement-period-group">
        <label class="management-field"><span>Insurance track</span>${pensionPeriodTrackSelect(index, period)}</label>
        <label class="management-field"><span>Disability coverage</span>${pensionPeriodCoverageSelect(index, "disability_coverage_percent", DISABILITY_COVERAGE_OPTIONS, period.disability_coverage_percent)}</label>
        <label class="management-field"><span>Spouse survivors coverage</span>${pensionPeriodCoverageSelect(index, "spouse_survivors_coverage_percent", SPOUSE_SURVIVORS_OPTIONS, period.spouse_survivors_coverage_percent)}</label>
        <label class="management-field"><span>Children survivors coverage</span>${pensionPeriodCoverageSelect(index, "children_survivors_coverage_percent", CHILDREN_SURVIVORS_OPTIONS, period.children_survivors_coverage_percent)}</label>
        <label class="management-field"><span>Survivors factor</span><input data-pension-period-index="${index}" data-pension-period-field="survivors_capitalization_factor" type="number" min="1" step="0.01" value="${esc(period.survivors_capitalization_factor ?? 200)}" /></label>
        </div>
      </div>
    </article>
  `).join("") : '<div class="empty compact-empty">No salary periods yet. Add the first period directly below.</div>';
  updatePensionActionStates();
}

function renderPensionRates() {
  const frame = $("pensionRateRows");
  if (!frame) return;
  const scenario = activePensionScenario();
  const rows = selectedPensionReturnRows();
  if (!scenario) {
    frame.innerHTML = '<div class="empty compact-empty">Choose a scenario before adding return periods</div>';
    updatePensionActionStates();
    return;
  }
  frame.innerHTML = rows.length ? rows.map((period, index) => `
    <article class="retirement-period-card" aria-label="Return period ${index + 1}">
      <div class="retirement-period-card-head">
        <h4>Return period ${index + 1}</h4>
        <button class="secondary compact-button" type="button" data-delete-pension-rate="${index}" title="Remove this return period from the selected scenario.">Remove</button>
      </div>
      <div class="retirement-period-fields return-period-fields">
        <label class="management-field"><span>From age</span><input data-pension-rate-index="${index}" data-pension-rate-field="from_age" type="number" min="0" step="0.1" value="${esc(period.from_age ?? "")}" /></label>
        <label class="management-field"><span>To age</span><input data-pension-rate-index="${index}" data-pension-rate-field="to_age" type="number" min="0" step="0.1" value="${esc(period.to_age ?? "")}" /></label>
        <label class="management-field"><span>Annual profit %</span><input data-pension-rate-index="${index}" data-pension-rate-field="annual_return" type="number" step="0.01" value="${esc(period.annual_return ?? 0)}" /></label>
      </div>
    </article>
  `).join("") : '<div class="empty compact-empty">No return periods yet. Add at least one period directly below.</div>';
  updatePensionActionStates();
}

function renderPensionScenarios() {
  const frame = $("pensionScenarios");
  if (!frame) return;
  const count = $("pensionScenarioCount");
  if (count) {
    const scenarioCount = state.pensionScenarios.length;
    count.textContent = optionLabel(`${scenarioCount} saved scenario${scenarioCount === 1 ? "" : "s"}`);
  }
  frame.innerHTML = state.pensionScenarios.length ? state.pensionScenarios.map((scenario, index) => {
    const salaryCount = scenario.income_periods?.length || 0;
    const returnCount = scenario.return_periods?.length || 0;
    const salaryIssue = pensionScheduleCoverageIssue(scenario, "income_periods", "Salary");
    const returnIssue = pensionScheduleCoverageIssue(scenario, "return_periods", "Return");
    return `
      <article class="retirement-scenario-card" aria-label="Scenario ${esc(scenario.name)}">
        <div class="retirement-scenario-card-head">
          <div>
            <h4>${esc(scenario.name)}</h4>
          </div>
        </div>
        <dl class="retirement-scenario-facts">
          <div><dt>Person</dt><dd>${esc(scenario.person_name || "Manual")}</dd></div>
          <div><dt>Age range</dt><dd>${fmt(scenario.current_age, 1)}–${fmt(scenario.retire_age, 1)}</dd></div>
          <div><dt>Pension total</dt><dd>${money(scenario.amount, state.baseCurrency, 0)}</dd></div>
          <div class="${salaryIssue ? "needs-attention" : ""}"${salaryIssue ? ` title="${esc(salaryIssue)}"` : ""}><dt>Salary periods</dt><dd>${esc(salaryCount)}${salaryIssue ? " · Incomplete" : ""}</dd></div>
          <div class="${returnIssue ? "needs-attention" : ""}"${returnIssue ? ` title="${esc(returnIssue)}"` : ""}><dt>Return periods</dt><dd>${esc(returnCount)}${returnIssue ? " · Incomplete" : ""}</dd></div>
        </dl>
        <div class="retirement-scenario-actions">
          <button class="secondary compact-button" type="button" data-edit-pension-scenario="${index}" title="Open this saved scenario in the edit dialog.">Edit scenario</button>
          <button class="secondary compact-button" type="button" data-schedule-pension-scenario="${index}" title="Edit salary, deposits, insurance, and return assumptions for this scenario.">Salary &amp; returns</button>
          <button class="secondary compact-button danger-outline" type="button" data-delete-pension-scenario="${index}" title="Remove this scenario and all of its saved periods.">Remove scenario</button>
        </div>
      </article>
    `;
  }).join("") : '<div class="empty compact-empty">No scenarios yet. Select New scenario to create your first retirement alternative.</div>';
  updatePensionActionStates();
}

function renderPensionSimulationResults() {
  const frame = $("pensionSimulationResults");
  if (!frame) return;
  const grid = state.pensionSimulationGrid;
  if (!state.pensionSimulationResults.length || !grid) {
    frame.innerHTML = '<div class="empty compact-empty">Run scenarios to create the pension simulation table</div>';
    return;
  }
  const rows = grid.baseScenarios || [];
  frame.innerHTML = `
    <div class="projection-result-wrap">
      <table class="projection-result-table">
        <thead>
          <tr>
            <th>Scenario</th>
            <th>Return Periods</th>
            <th>Starting Balance</th>
            <th>Monthly Pension</th>
            <th>Final Amount</th>
            <th>Net Deposits</th>
            <th>Insurance Cost</th>
            <th>Investment Gain</th>
          </tr>
        </thead>
        <tbody>
          ${rows.map((scenario, rowIndex) => {
            const result = state.pensionSimulationResults[rowIndex] || {};
            return `
              <tr>
                <td>
                  <b>${esc(scenario.name)}</b>
                  <small>${esc(optionLabel(scenario.kind))} · ${esc(optionLabel("Age"))} ${fmt(scenario.current_age, 1)}-${fmt(scenario.retire_age, 1)} · ${scenario.income_periods?.length || 0} ${esc(optionLabel("salary periods"))}</small>
                </td>
                <td>${esc(scenario.return_periods?.length || 0)}</td>
                <td>${money(result.starting_amount || 0, state.baseCurrency, 0)}</td>
                <td><b>${money(result.monthly_pension || 0, state.baseCurrency, 0)}</b></td>
                <td>${money(result.final_amount || 0, state.baseCurrency, 0)}</td>
                <td>${money(result.total_deposits || 0, state.baseCurrency, 0)}</td>
                <td>${money(result.total_insurance_cost || 0, state.baseCurrency, 0)}</td>
                <td>${money(result.investment_gain || 0, state.baseCurrency, 0)}</td>
              </tr>
            `;
          }).join("")}
        </tbody>
      </table>
    </div>
  `;
}

function invalidatePensionSimulation() {
  state.pensionSimulationResults = [];
  state.pensionSimulationGrid = null;
  state.pensionSimulationKey = "";
  state.pensionSimulationAutoRunningKey = "";
  state.pensionSimulationErrorKey = "";
  state.pensionSimulationError = "";
  savePensionSimulationState();
  renderPensionSimulationResults();
}

function editPensionScenario(index) {
  const scenario = state.pensionScenarios[index];
  if (!scenario) return;
  const returnFocus = document.activeElement;
  state.activePensionScenarioIndex = index;
  $("simPersonSource").value = scenario.person_index ?? "";
  $("simName").value = scenario.name || "";
  setDateField("simBirthDate", scenario.birth_date || "");
  $("simCurrentAge").value = scenario.current_age || "";
  $("simRetireAge").value = scenario.retire_age || "";
  $("simAmount").value = scenario.amount || "";
  $("simFactor").value = scenario.factor || 200;
  $("pensionProjectionStatus").textContent = "";
  syncScenarioDerivedFields();
  savePensionSimulationState();
  renderPensionPeriods();
  renderPensionRates();
  updatePensionActionStates();
  openModal("pensionScenarioModal", returnFocus, { focusId: "pensionScenarioFormTitle" });
}

function newPensionScenario() {
  const returnFocus = document.activeElement;
  state.activePensionScenarioIndex = null;
  ["simName", "simBirthDate", "simCurrentAge", "simRetireAge", "simAmount"].forEach((id) => { $(id).value = ""; });
  $("simFactor").value = "200";
  const people = state.familyMembers || [];
  $("simPersonSource").value = people.length === 1 ? "0" : "";
  if ($("simPersonSource").value) applySimulationPerson();
  syncScenarioDerivedFields();
  $("pensionProjectionStatus").textContent = "";
  savePensionSimulationState();
  renderPensionPeriods();
  renderPensionRates();
  updatePensionActionStates();
  openModal("pensionScenarioModal", returnFocus, { focusId: "simPersonSource" });
}

function addPensionPeriod() {
  const scenario = activePensionScenario();
  if (!scenario) {
    $("pensionPeriodStatus").textContent = "Add or edit a pension scenario first";
    updatePensionActionStates();
    return;
  }
  const fromAge = valueOf("simPeriodFromMode") === "now" ? scenario.current_age : numberValue("simPeriodFrom");
  const period = {
    from_age: fromAge,
    to_age: numberValue("simPeriodTo"),
    monthly_income: numberValue("simPeriodIncome") || 0,
    contribution_percent: numberValue("simPeriodContribution") || 0,
    monthly_deposit: numberValue("simPeriodDeposit") || 0,
    insurance_track: valueOf("simInsuranceTrack") || "comprehensive",
    disability_coverage_percent: numberValue("simDisabilityCoverage") || 0,
    spouse_survivors_coverage_percent: numberValue("simSpouseSurvivorsCoverage") || 0,
    children_survivors_coverage_percent: numberValue("simChildrenSurvivorsCoverage") || 0,
    survivors_capitalization_factor: numberValue("simSurvivorsFactor") || 200,
  };
  if (!pensionPeriodFormValid()) {
    $("pensionPeriodStatus").textContent = "Fill To Age and survivors factor when survivors coverage is selected";
    return;
  }
  scenario.income_periods = [...(scenario.income_periods || []), period];
  invalidatePensionSimulation();
  renderPensionScenarios();
  renderPensionPeriods();
  renderFundsOverview();
  const remainingIssue = pensionScenarioScheduleIssue(scenario);
  $("pensionPeriodStatus").textContent = remainingIssue || "Salary period added";
  closePensionPeriodEntry();
}

function addPensionRate() {
  const scenario = activePensionScenario();
  if (!scenario) {
    $("pensionPeriodStatus").textContent = "Add or edit a pension scenario first";
    updatePensionActionStates();
    return;
  }
  const fromAge = valueOf("simRateFromMode") === "now" ? scenario.current_age : numberValue("simRateFrom");
  const period = {
    from_age: fromAge,
    to_age: numberValue("simRateTo"),
    annual_return: numberValue("simRateAnnual"),
  };
  if (!pensionRateFormValid()) {
    $("pensionPeriodStatus").textContent = "Fill To Age and Annual Profit %";
    return;
  }
  scenario.return_periods = [...(scenario.return_periods || []), period];
  invalidatePensionSimulation();
  renderPensionScenarios();
  renderPensionRates();
  renderFundsOverview();
  const remainingIssue = pensionScenarioScheduleIssue(scenario);
  $("pensionPeriodStatus").textContent = remainingIssue || "Return period added";
  closePensionRateEntry();
}

function stopPensionWorkNow() {
  const scenario = activePensionScenario();
  if (!scenario) {
    $("pensionPeriodStatus").textContent = "Add or edit a pension scenario first";
    return;
  }
  const currentAge = scenario.current_age || 0;
  const retireAge = scenario.retire_age || currentAge;
  scenario.income_periods = currentAge && retireAge > currentAge
    ? [{ from_age: currentAge, to_age: retireAge, monthly_income: 0, contribution_percent: 0, monthly_deposit: 0 }]
    : [];
  invalidatePensionSimulation();
  $("pensionPeriodStatus").textContent = "Scenario set to no future salary deposits";
  renderPensionScenarios();
  renderPensionPeriods();
  renderPensionRates();
  closePensionPeriodEntry({ focus: false });
}

function addPensionScenario() {
  if (!projectionFormValid()) {
    $("pensionProjectionStatus").textContent = "Fill scenario name, age range, and payout factor";
    updatePensionActionStates();
    return;
  }
  const editing = Boolean(activePensionScenario());
  const scenario = currentPensionScenario();
  if (editing) {
    state.pensionScenarios[state.activePensionScenarioIndex] = scenario;
    $("pensionSimulationStatus").textContent = "Scenario updated";
  } else {
    state.pensionScenarios.push(scenario);
    state.activePensionScenarioIndex = state.pensionScenarios.length - 1;
    $("pensionSimulationStatus").textContent = "Scenario added";
  }
  const savedIndex = state.activePensionScenarioIndex;
  invalidatePensionSimulation();
  closeModal($("pensionScenarioModal"));
  renderPensionScenarios();
  renderPensionPeriods();
  renderPensionRates();
  renderFundsOverview();
  requestAnimationFrame(() => {
    document.querySelector(`[data-edit-pension-scenario="${savedIndex}"]`)?.focus();
  });
}

async function runPensionSimulation({ silent = false } = {}) {
  const baseScenarios = pensionSimulationPayloadScenarios();
  if (!baseScenarios.length || baseScenarios.some((scenario) => !scenario.current_age || !scenario.retire_age || scenario.retire_age <= scenario.current_age)) {
    if (!silent) $("pensionSimulationStatus").textContent = "Add at least one valid pension scenario before running";
    renderPensionSimulationResults();
    return;
  }
  const scheduleProblem = baseScenarios.map((scenario) => ({
    scenario,
    issue: pensionScenarioScheduleIssue(scenario),
  })).find((item) => item.issue);
  if (scheduleProblem) {
    if (!silent) $("pensionSimulationStatus").textContent = `${scheduleProblem.scenario.name}: ${scheduleProblem.issue}`;
    renderPensionSimulationResults();
    return;
  }
  if (state.pensionScenarios.some((scenario) => scenarioNeedsGenderForInsurance(scenario))) {
    const message = "Set Male/Female gender before running scenarios with pension insurance coverage";
    if (!silent) $("pensionSimulationStatus").textContent = message;
    state.pensionSimulationErrorKey = pensionScenarioKey();
    state.pensionSimulationError = message;
    savePensionSimulationState();
    renderPensionSimulationResults();
    renderFundsOverview();
    return;
  }
  const key = pensionScenarioKey();
  state.pensionSimulationAutoRunningKey = silent ? state.pensionSimulationAutoRunningKey : "";
  state.pensionSimulationErrorKey = "";
  state.pensionSimulationError = "";
  let data;
  try {
    data = await api("/api/local/pension-simulate", {
      method: "POST",
      body: JSON.stringify({ scenarios: baseScenarios }),
    });
  } catch (error) {
    const message = error.message || "Pension simulation failed";
    state.pensionSimulationAutoRunningKey = "";
    state.pensionSimulationErrorKey = key;
    state.pensionSimulationError = message;
    savePensionSimulationState();
    if (!silent) $("pensionSimulationStatus").textContent = `Error: ${message}`;
    renderPensionSimulationResults();
    renderFundsOverview();
    return;
  }
  state.pensionSimulationResults = data.results || [];
  state.pensionSimulationGrid = { baseScenarios };
  state.pensionSimulationKey = key;
  state.pensionSimulationAutoRunningKey = "";
  state.pensionSimulationErrorKey = "";
  state.pensionSimulationError = "";
  savePensionSimulationState();
  if (!silent) $("pensionSimulationStatus").textContent = `${baseScenarios.length} scenario${baseScenarios.length === 1 ? "" : "s"} calculated`;
  renderPensionSimulationResults();
  renderFundsOverview();
}

function clearFundCreateForm() {
  ["fundName", "fundPensionId", "fundAmount", "fundAccount", "fundComments"].forEach((id) => { $(id).value = ""; });
  renderFundAccountOwners();
  updateFundActionStates();
}

function updateFundActionStates() {
  const button = $("saveFund");
  if (!button) return;
  button.disabled = !valueOf("fundPensionId") || Number(valueOf("fundAmount") || 0) <= 0 || !valueOf("fundAccount");
}

function showFundCreate() {
  $("fundCreateSection").hidden = false;
  $("fundStatus").textContent = "";
  updateFundActionStates();
}

function hideFundCreate({ clear = false } = {}) {
  $("fundCreateSection").hidden = true;
  if (clear) clearFundCreateForm();
}

async function saveFund() {
  if (!valueOf("fundPensionId")) {
    $("fundStatus").textContent = "Fund ID is required";
    return;
  }
  if (Number(valueOf("fundAmount") || 0) <= 0) {
    $("fundStatus").textContent = "Saved amount is required";
    return;
  }
  if (!valueOf("fundAccount")) {
    $("fundStatus").textContent = state.language === "he" ? "יש לבחור חשבון חיסכון ארוך טווח" : "Choose a long-term account";
    return;
  }
  await api("/api/local/funds", {
    method: "POST",
    body: JSON.stringify({
      kind: valueOf("fundKind"),
      fund_name: valueOf("fundName"),
      pension_id: valueOf("fundPensionId"),
      amount: valueOf("fundAmount"),
      account_id: valueOf("fundAccount"),
      comments: valueOf("fundComments"),
    }),
  });
  $("fundStatus").textContent = "Fund saved";
  hideFundCreate({ clear: true });
  await loadFunds();
}

function editFund(fundId) {
  const fund = state.localFunds.find((item) => item.id === fundId);
  if (!fund) return;
  state.editingFundId = fund.id;
  $("editFundKind").value = fund.kind || "Pension";
  $("editFundName").value = fund.fund_name || "";
  $("editFundPensionId").value = fund.pension_id || "";
  $("editFundAmount").value = fund.amount || "";
  refreshFundAccountSelects();
  $("editFundAccount").value = fund.account_id || "";
  $("editFundComments").value = fund.comments || "";
  renderFundAccountOwners();
  $("editFundStatus").textContent = "";
  openModal("fundEditModal");
}

async function saveEditFund() {
  const fund = state.localFunds.find((item) => item.id === state.editingFundId);
  if (!fund) {
    $("editFundStatus").textContent = "Choose a fund to edit";
    return;
  }
  if (!valueOf("editFundPensionId")) {
    $("editFundStatus").textContent = "Fund ID is required";
    return;
  }
  if (Number(valueOf("editFundAmount") || 0) <= 0) {
    $("editFundStatus").textContent = "Saved amount is required";
    return;
  }
  if (!valueOf("editFundAccount")) {
    $("editFundStatus").textContent = state.language === "he" ? "יש לבחור חשבון חיסכון ארוך טווח" : "Choose a long-term account";
    return;
  }
  await api("/api/local/funds", {
    method: "POST",
    body: JSON.stringify({
      id: fund.id,
      kind: valueOf("editFundKind"),
      fund_name: valueOf("editFundName"),
      pension_id: valueOf("editFundPensionId"),
      amount: valueOf("editFundAmount"),
      account_id: valueOf("editFundAccount"),
      comments: valueOf("editFundComments"),
    }),
  });
  $("fundStatus").textContent = "Fund updated";
  $("editFundStatus").textContent = "Fund updated";
  closeModal($("fundEditModal"));
  state.editingFundId = "";
  await loadFunds();
  await loadReports();
}

function portfolioItemBySecurity(symbol, stockMarket) {
  const cleanSymbol = String(symbol || "").trim().toUpperCase();
  const cleanMarket = String(stockMarket || "").trim().toUpperCase();
  return (state.allPortfolioItems || []).find((item) => {
    const holding = item.holding || {};
    return String(holding.symbol || "").trim().toUpperCase() === cleanSymbol
      && holdingMarketKey(holding).toUpperCase() === cleanMarket;
  });
}

function openIndustryClassification(symbol, stockMarket, returnFocus) {
  const item = portfolioItemBySecurity(symbol, stockMarket);
  if (!item) return;
  const holding = item.holding || {};
  const asset = String(holding.asset_class || "").toUpperCase();
  const instrument = String(holding.asset_sub_class || "").toUpperCase();
  if (asset === "BOND" || instrument === "BOND") return;
  const catalog = [...new Set(state.industryCatalog || [])]
    .sort((left, right) => optionLabel(left).localeCompare(optionLabel(right), state.language === "he" ? "he" : "en"));
  const current = String(item.industry || "").trim();
  const provider = String(item.provider_industry || holding.sector || "").trim();
  state.industryClassificationTarget = {
    symbol: String(holding.symbol || symbol).trim(),
    stockMarket: holdingMarketKey(holding),
  };
  $("industryClassificationSecurity").textContent = `${holding.symbol}${holding.name ? ` · ${holding.name}` : ""}`;
  $("industryClassificationProvider").textContent = provider
    ? `${optionLabel("Provider classification")}: ${industryDisplayLabel(provider)}`
    : optionLabel("The provider did not classify this security.");
  $("industryClassificationSelect").innerHTML = [
    `<option value="">${esc(optionLabel("Choose an industry"))}</option>`,
    ...catalog.map((industry) => `<option value="${esc(industry)}">${esc(industryDisplayLabel(industry))}</option>`),
  ].join("");
  $("industryClassificationSelect").value = catalog.includes(current) ? current : "";
  $("industryClassificationStatus").textContent = "";
  $("removeIndustryClassification").hidden = item.industry_source !== "manual";
  openModal("industryClassificationModal", returnFocus);
  applyRolePermissions($("industryClassificationModal"));
  requestAnimationFrame(() => $("industryClassificationSelect")?.focus());
}

async function saveIndustryClassification() {
  const target = state.industryClassificationTarget;
  if (!target) return;
  const industry = valueOf("industryClassificationSelect");
  if (!industry) {
    $("industryClassificationStatus").textContent = optionLabel("Choose an industry before saving.");
    $("industryClassificationSelect").focus();
    return;
  }
  const button = $("saveIndustryClassification");
  button.disabled = true;
  $("industryClassificationStatus").textContent = optionLabel("Saving classification");
  try {
    await api("/api/local/security-industry-overrides", {
      method: "PUT",
      body: JSON.stringify({ symbol: target.symbol, stock_market: target.stockMarket, industry }),
    });
    closeModal($("industryClassificationModal"));
    await loadPortfolio();
    $("status").textContent = optionLabel("Industry classification saved");
  } finally {
    button.disabled = false;
  }
}

async function removeIndustryClassification() {
  const target = state.industryClassificationTarget;
  if (!target) return;
  const button = $("removeIndustryClassification");
  button.disabled = true;
  $("industryClassificationStatus").textContent = optionLabel("Restoring provider classification");
  try {
    const params = new URLSearchParams({ stock_market: target.stockMarket });
    await api(`/api/local/security-industry-overrides/${encodeURIComponent(target.symbol)}?${params}`, { method: "DELETE" });
    closeModal($("industryClassificationModal"));
    await loadPortfolio();
    $("status").textContent = optionLabel("Provider classification restored");
  } finally {
    button.disabled = false;
  }
}

const EXPOSURE_FOCUS_LABELS = {
  money_market: "Money market", government_bond: "Government bonds",
  investment_grade_bond: "Investment grade bonds", high_yield_bond: "High yield bonds",
  broad_equity: "Broad equities", single_country_equity: "Single-country equities",
  sector_equity: "Sector equities", multi_asset: "Mixed assets", real_estate: "Real estate",
  commodity: "Commodities", derivative: "Derivatives / leverage", other: "Other assets",
};

const EXPOSURE_CURRENCIES = ["ILS", "USD", "EUR", "GBP", "INR", "JPY", "CHF", "CAD", "AUD"];

function securityExposureDirectEquity(item) {
  const holding = item?.holding || {};
  const asset = String(holding.asset_class || "").toUpperCase();
  const instrument = String(holding.asset_sub_class || "").toUpperCase();
  return ["STOCK", "EQUITY", "RSU"].includes(asset)
    && !["BOND", "ETF", "MUTUALFUND", "FUND", "MONEY_MARKET_FUND", "BOND_FUND", "OPTION", "FUTURE", "DERIVATIVE", "STOCK_OPTION", "EMPLOYEE_STOCK_OPTION"].includes(instrument);
}

function securityExposureApplicableFocus(item) {
  return securityExposureDirectEquity(item) ? "" : item?.exposure_profile?.asset_focus || "";
}

function securityExposureEvidenceRecord(risk, field, value) {
  const comparable = (input) => input && typeof input === "object" && !Array.isArray(input)
    ? JSON.stringify(Object.entries(input).sort(([left], [right]) => left.localeCompare(right)))
    : JSON.stringify(input);
  const currentDate = new Date();
  currentDate.setUTCHours(0, 0, 0, 0);
  const currentObservation = (record) => {
    const observed = parseDateInput(record.as_of);
    if (!observed) return false;
    const age = (currentDate.getTime() - Date.parse(`${observed}T00:00:00Z`)) / 86400000;
    return age >= 0 && age <= 550;
  };
  return (risk.source_evidence || []).find((record) => record.field === field
    && record.verification_status === "verified" && !record.stale && !record.conflicting
    && record.units === (["country_exposures", "currency_exposures"].includes(field) ? "fraction" : "identity_or_classification")
    && (!["country_code", "country_exposures"].includes(field)
      || ["reported_allocation", "reported_operating_country"].includes(record.basis))
    && ["agency_public", "issuer_ir", "regulatory", "government_public", "licensed_api"].includes(record.source_kind)
    && currentObservation(record)
    && comparable(record.value) === comparable(value)) || null;
}

function securityExposureIndustryRecord(risk) {
  const currentDate = new Date();
  currentDate.setUTCHours(0, 0, 0, 0);
  return (risk.source_evidence || []).find((record) => {
    if (record.field !== "industry_classification" || record.verification_status !== "verified"
        || record.source_kind !== "regulatory" || record.basis !== "sec_company_classification"
        || record.stale || record.conflicting || record.value?.scheme !== "SEC_SIC"
        || !/^\d{4}$/.test(String(record.value.code || ""))
        || typeof record.value.description !== "string" || !record.value.description.trim()
        || !Number.isFinite(Date.parse(record.retrieved_at))) return false;
    const retrieved = parseDateInput(String(record.retrieved_at).slice(0, 10));
    const age = (currentDate.getTime() - Date.parse(`${retrieved}T00:00:00Z`)) / 86400000;
    if (!(age >= 0 && age <= 550)) return false;
    try {
      const url = new URL(record.source_url);
      return url.protocol === "https:" && url.hostname === "data.sec.gov"
        && /^\/submissions\/CIK\d{10}\.json$/.test(url.pathname) && !url.search && !url.hash;
    } catch { return false; }
  }) || null;
}

function securityExposureEvidenceFacts(item) {
  const risk = item.stress_risk || {};
  const countries = risk.country_exposures;
  const currencies = risk.currency_exposures;
  const allocation = (value, label) => value && typeof value === "object" && !Array.isArray(value)
    && Object.keys(value).length && Object.values(value).every((weight) => typeof weight === "number" && Number.isFinite(weight) && weight > 0 && weight <= 1)
    && Math.abs(Object.values(value).reduce((total, weight) => total + weight, 0) - 1) <= 0.00001
    ? Object.entries(value).map(([code, weight]) => `${label(code)} ${fmt(weight * 100, 1)}%`).join(" · ") : "";
  let geography = { value: "", record: null };
  const countryRecord = securityExposureEvidenceRecord(risk, "country_exposures", countries);
  if (countryRecord) geography = { value: allocation(countries, countryDisplayLabel), record: countryRecord };
  // Current researched parameters remain separate from the effective model's
  // local country override. Never recover inactive facts from raw sources alone.
  const companyCountry = risk.researched_parameters && typeof risk.researched_parameters === "object"
    ? { country_code: risk.researched_parameters.country_code, basis: risk.researched_parameters.country_basis }
    : risk.country || {};
  if (!geography.value && companyCountry.basis === "economic_exposure" && companyCountry.country_code
      && !["manual", "user_entered", "risk_input_assumption"].includes(companyCountry.source_kind)) {
    const record = securityExposureEvidenceRecord(risk, "country_code", companyCountry.country_code);
    if (record) geography = { value: countryDisplayLabel(companyCountry.country_code), record };
  }
  const currencyRecord = securityExposureEvidenceRecord(risk, "currency_exposures", currencies);
  const industry = String(item.provider_industry || (item.industry_source === "provider" ? item.industry : "") || "").trim();
  let sector = { value: industry ? industryDisplayLabel(industry) : "", provider: Boolean(industry) };
  if (!industry) {
    const record = securityExposureIndustryRecord(risk);
    if (record) {
      const description = industryDisplayLabel(record.value.description);
      const displayDescription = state.language === "he" && description === optionLabel("Provider industry translation unavailable")
        ? optionLabel("Classification description translation unavailable") : description;
      sector = { value: `${bidiIsolate(`SIC ${record.value.code}`, "ltr")} · ${displayDescription}`, record, retrieved: true, classification: true };
    }
  }
  return {
    geography,
    sector,
    currency: { value: currencyRecord ? allocation(currencies, currencyDisplayLabel) : "", record: currencyRecord },
  };
}

function securityExposureSourceMarkup(record, retrieved = false) {
  if (!record) return "";
  const date = `${optionLabel(retrieved ? "Retrieved" : "Information date")}: ${formatDate(retrieved ? String(record.retrieved_at).slice(0, 10) : record.as_of)}`;
  let link = "";
  try {
    const url = new URL(record.source_url);
    if (["http:", "https:"].includes(url.protocol)) {
      link = `<a href="${esc(url.href)}" target="_blank" rel="noopener noreferrer">${esc(optionLabel("Verified source"))} · ${esc(url.hostname.replace(/^www\./, ""))}</a> · `;
    }
  } catch { /* Source dates remain visible when a record has no usable link. */ }
  return `${link}${esc(date)}`;
}

function renderSecurityExposurePresentation(item) {
  const direct = securityExposureDirectEquity(item);
  const setText = (id, text) => { $(id).dataset.i18n = text; $(id).textContent = optionLabel(text); };
  setText("securityExposureTitle", direct ? "Company exposure" : "Edit exposure profile");
  setText("securityExposureIntro", direct
    ? "This is direct company equity. Review its business exposure below. Trading currency does not establish economic currency exposure."
    : "Describe underlying assets and economic exposure. Unknown values remain unclassified in risk calculations.");
  setText("securityExposureGeographyLabel", direct ? "Company operating geography" : "Underlying geography");
  setText("securityExposureSectorLabel", direct ? "Company sector" : "Underlying sector");
  const reportedOption = $("securityExposureFxBasis").querySelector('[value="reported"]');
  reportedOption.dataset.i18n = direct ? "Reported allocation" : "Reported holdings";
  reportedOption.textContent = optionLabel(reportedOption.dataset.i18n);
  $("securityExposureAssetType").hidden = !direct;
  $("securityExposureAssetType").textContent = optionLabel("Direct equity");
  $("securityExposureFocusField").hidden = direct;
  $("securityExposureFxLimitField").hidden = direct;
  $("securityExposurePolicyNote").hidden = direct;
  $("securityExposureEvidence").hidden = !direct;
  $("securityExposureLegacyNote").hidden = !direct || !(item.exposure_profile?.asset_focus || item.exposure_profile?.fx_policy_limit_percent != null);
  $("securityExposureGeography").placeholder = optionLabel(direct ? "Choose a company operating country" : "Choose an underlying country");
  $("securityExposureSector").placeholder = optionLabel(direct ? "Company industry" : "Technology / Broad market");
  $("securityExposureSource").placeholder = optionLabel(direct ? "Company filing or your estimate" : "Fund report, provider, or your estimate");
  $("securityExposureFields").setAttribute("aria-label", optionLabel("Local exposure values"));
  const reportedFacts = $("securityExposureReportedFacts");
  const reportedHtml = direct && typeof stressRiskCompanyFactsHtml === "function"
    ? stressRiskCompanyFactsHtml(item.stress_risk || {}) : "";
  reportedFacts.hidden = !reportedHtml;
  reportedFacts.innerHTML = reportedHtml;
  if (!direct) return;
  const facts = securityExposureEvidenceFacts(item);
  const row = (label, fact, unavailable) => `<div class="exposure-evidence-fact"><dt>${esc(optionLabel(label))}</dt><dd><span>${esc(fact.value || optionLabel("Unknown"))}</span><small>${fact.value
    ? fact.provider ? `${esc(optionLabel("Provider classification"))} · ${esc(optionLabel("Date not supplied"))}`
      : `${fact.classification ? `${esc(optionLabel("SEC industry classification"))} · ` : ""}${securityExposureSourceMarkup(fact.record, fact.retrieved)}`
    : esc(optionLabel(unavailable))}</small></dd></div>`;
  $("securityExposureEvidenceFacts").innerHTML = row("Company operating geography", facts.geography, reportedHtml ? "Complete operating-country allocation is not established." : "No verified operating-country evidence.")
    + row("Company sector", facts.sector, "No company industry classification is available.")
    + row("Economic currency exposure", facts.currency, reportedHtml ? "Complete economic currency allocation is not established." : "No verified currency allocation.");
}

function securityExposureCurrencyOptions(selected = "") {
  return [...new Set([...EXPOSURE_CURRENCIES, selected].filter(Boolean))]
    .map((code) => `<option value="${esc(code)}"${code === selected ? " selected" : ""}>${esc(currencyDisplayLabel(code))}</option>`).join("");
}

function securityExposureCurrencyRow(currency = "", percent = "") {
  return `<div class="exposure-currency-row">
    <label class="field"><span>${esc(optionLabel("Currency"))}</span><select data-exposure-currency><option value="">${esc(optionLabel("Choose currency"))}</option>${securityExposureCurrencyOptions(currency)}</select></label>
    <label class="field"><span>${esc(optionLabel("Exposure %"))}</span><input data-exposure-percent type="number" min="0.1" max="100" step="0.1" value="${esc(percent)}" /></label>
    <button class="secondary compact-button" type="button" data-remove-exposure-currency aria-label="${esc(optionLabel("Remove currency"))}">×</button>
  </div>`;
}

function updateSecurityExposureCurrencyState() {
  const known = $("securityExposureFxBasis").value !== "unknown";
  $("addSecurityExposureCurrency").disabled = !known || !canWrite();
  $("securityExposureCurrencies").querySelectorAll("select, input, button").forEach((field) => { field.disabled = !known || !canWrite(); });
  const inputs = [...$("securityExposureCurrencies").querySelectorAll("[data-exposure-percent]")];
  const total = known ? inputs.length ? inputs.reduce((value, input) => value + Number(input.value || 0), 0)
    : $("securityExposureFxReference").value ? 100 : 0 : 0;
  $("securityExposureUnknown").textContent = `${optionLabel("Unclassified currency exposure")}: ${fmt(Math.max(0, 100 - total), 1)}%`;
}

function openSecurityExposure(symbol, stockMarket, returnFocus) {
  const item = portfolioItemBySecurity(symbol, stockMarket);
  if (!item) return;
  const holding = item.holding || {};
  const profile = item.exposure_profile || {};
  state.securityExposureTarget = { symbol: holding.symbol, stockMarket: String(holding.stock_market || "").trim(), directEquity: securityExposureDirectEquity(item) };
  $("securityExposureSecurity").textContent = `${holding.symbol}${holding.name ? ` · ${holding.name}` : ""}`;
  $("securityExposureTradingCurrency").textContent = `${optionLabel("Trading currency")}: ${currencyDisplayLabel(holding.currency)}`;
  $("securityExposureFocus").innerHTML = `<option value="">${esc(optionLabel("Unknown"))}</option>`
    + Object.entries(EXPOSURE_FOCUS_LABELS).map(([key, label]) => `<option value="${esc(key)}">${esc(optionLabel(label))}</option>`).join("");
  $("securityExposureFocus").value = profile.asset_focus || "";
  $("securityExposureGeography").value = profile.geography || "";
  $("securityExposureSector").value = profile.sector_exposure || "";
  $("securityExposureFxBasis").value = profile.fx_basis || "unknown";
  $("securityExposureFxReference").innerHTML = `<option value="">${esc(optionLabel("Unknown"))}</option>${securityExposureCurrencyOptions(profile.fx_reference_currency || "")}`;
  $("securityExposureFxReference").value = profile.fx_reference_currency || "";
  $("securityExposureCurrencies").innerHTML = (profile.currency_exposures || [])
    .map((row) => securityExposureCurrencyRow(row.currency, row.percent)).join("");
  $("securityExposureFxLimit").value = profile.fx_policy_limit_percent ?? "";
  setDateField("securityExposureDate", profile.as_of || "");
  $("securityExposureSource").value = profile.source_note || "";
  $("securityExposureStatus").textContent = "";
  $("removeSecurityExposure").hidden = !item.exposure_profile;
  $("securityExposureOverride").open = Boolean(item.exposure_profile) || !securityExposureDirectEquity(item);
  $("securityExposureFields").disabled = !canWrite();
  renderSecurityExposurePresentation(item);
  updateSecurityExposureCurrencyState();
  openModal("securityExposureModal", returnFocus);
  applyRolePermissions($("securityExposureModal"));
  requestAnimationFrame(() => {
    if (securityExposureDirectEquity(item)) {
      $("securityExposureModal").querySelector(".modal-card").scrollTop = 0;
      $("securityExposureTitle").focus({ preventScroll: true });
    } else $("securityExposureFocus")?.focus();
  });
}

async function saveSecurityExposure() {
  const target = state.securityExposureTarget;
  if (!target) return;
  const basis = $("securityExposureFxBasis").value;
  const rows = basis === "unknown" ? [] : [...$("securityExposureCurrencies").querySelectorAll(".exposure-currency-row")];
  const currencyExposures = rows.map((row) => ({
    currency: row.querySelector("[data-exposure-currency]").value,
    percent: Number(row.querySelector("[data-exposure-percent]").value),
  }));
  const total = sum(currencyExposures.map((row) => row.percent));
  if (currencyExposures.some((row) => !row.currency || !Number.isFinite(row.percent) || row.percent <= 0) || total > 100.00001) {
    $("securityExposureStatus").textContent = optionLabel("Enter unique currencies with positive percentages totaling at most 100%.");
    return;
  }
  const enteredDate = valueOf("securityExposureDate");
  const asOf = parseDateInput(enteredDate);
  if (enteredDate && !asOf) {
    $("securityExposureStatus").textContent = optionLabel("Enter a valid date as dd/mm/yyyy.");
    return;
  }
  if (basis === "reported" && currencyExposures.length && !asOf) {
    $("securityExposureStatus").textContent = optionLabel("Reported currency exposures require an information date.");
    return;
  }
  const profile = {
    asset_focus: target.directEquity ? "" : valueOf("securityExposureFocus"),
    geography: valueOf("securityExposureGeography"),
    sector_exposure: valueOf("securityExposureSector"),
    fx_basis: basis,
    fx_reference_currency: valueOf("securityExposureFxReference"),
    currency_exposures: currencyExposures,
    fx_policy_limit_percent: target.directEquity ? null : valueOf("securityExposureFxLimit") || null,
    as_of: asOf,
    source_note: valueOf("securityExposureSource"),
  };
  if (!target.directEquity && profile.asset_focus === "single_country_equity" && !profile.geography) {
    $("securityExposureStatus").textContent = optionLabel("Choose an underlying country for a single-country fund.");
    $("securityExposureGeography").focus();
    return;
  }
  if (!target.directEquity && profile.asset_focus === "sector_equity" && !profile.sector_exposure) {
    $("securityExposureStatus").textContent = optionLabel("Choose an underlying sector for a sector fund.");
    $("securityExposureSector").focus();
    return;
  }
  const button = $("saveSecurityExposure");
  button.disabled = true;
  $("securityExposureStatus").textContent = optionLabel("Saving exposure profile");
  try {
    await api("/api/local/security-exposure-profiles", {
      method: "PUT", body: JSON.stringify({ symbol: target.symbol, stock_market: target.stockMarket, profile }),
    });
    closeModal($("securityExposureModal"));
    await loadPortfolio();
    $("status").textContent = optionLabel("Exposure profile saved");
  } finally {
    button.disabled = false;
  }
}

async function removeSecurityExposure() {
  const target = state.securityExposureTarget;
  if (!target) return;
  const button = $("removeSecurityExposure");
  button.disabled = true;
  try {
    const params = new URLSearchParams({ stock_market: target.stockMarket });
    await api(`/api/local/security-exposure-profiles/${encodeURIComponent(target.symbol)}?${params}`, { method: "DELETE" });
    closeModal($("securityExposureModal"));
    await loadPortfolio();
    $("status").textContent = optionLabel("Exposure profile removed");
  } finally {
    button.disabled = false;
  }
}

let portfolioUpdateSource = null;

function stopPortfolioUpdates() {
  portfolioUpdateSource?.close();
  portfolioUpdateSource = null;
}

function portfolioRefreshText(data) {
  const progress = data.refresh_progress;
  return data.refresh_pending && progress?.total
    ? `${t("Updating analytics")}: ${progress.completed}/${progress.total} ${t("securities completed")}`
    : data.refresh_state === "failed" && progress?.failed
      ? `${t("Update finished")}: ${progress.completed - progress.failed}/${progress.total} ${t("securities updated")} · ${progress.failed} ${t("updates failed. Use Refresh to retry.")}`
      : t(data.refresh_pending ? "Updating analytics in the background" : data.refresh_state === "failed" ? "Financial data could not be updated. Use Refresh to retry." : "Analytics updated");
}

function watchPortfolioUpdates(version, revision) {
  stopPortfolioUpdates();
  if (typeof EventSource !== "function") {
    if (state.portfolioRefreshPending) $("status").textContent = t("Update notifications are unavailable. Use Refresh to load the latest results.");
    return;
  }
  const source = new EventSource("/api/portfolio/updates");
  let connectionInterrupted = false;
  portfolioUpdateSource = source;
  source.onmessage = (event) => {
    if (source !== portfolioUpdateSource || version !== state.portfolioLoadVersion) return;
    let data;
    try { data = JSON.parse(event.data); } catch { return; }
    if (!["refreshing", "ready", "failed"].includes(data.refresh_state)) return;
    if (!data.refresh_pending && (state.portfolioRefreshPending || (revision !== undefined && data.update_revision !== revision))) {
      stopPortfolioUpdates();
      // Only completion replaces the displayed data. Duplicate/old callbacks
      // cannot reload again after the source has been detached.
      loadPortfolio({ notification: true }).catch(() => {});
      return;
    }
    // The first idle event and a reconnect with unchanged data do no work.
    if (!data.refresh_pending && !connectionInterrupted) return;
    connectionInterrupted = false;
    revision = data.update_revision;
    if (data.refresh_pending) {
      state.portfolioRefreshPending = true;
      state.portfolioSourceState = "refreshing";
    }
    const count = hasActivePortfolioFilter(state.portfolioFilterCriteria)
      ? filterPortfolioItems(state.allPortfolioItems, state.portfolioFilterCriteria).length : state.items.length;
    $("status").textContent = `${count} ${t(hasActivePortfolioFilter(state.portfolioFilterCriteria) ? "portfolio positions matched" : "portfolio positions")} · ${portfolioRefreshText(data)}`;
  };
  source.onerror = () => {
    if (source !== portfolioUpdateSource || version !== state.portfolioLoadVersion) return;
    connectionInterrupted = true;
    if (source.readyState === EventSource.CLOSED) {
      $("status").textContent = t("Update notifications are unavailable. Use Refresh to load the latest results.");
      stopPortfolioUpdates();
    } else {
      $("status").textContent = t("Connection interrupted. Reconnecting to update notifications; displayed data is retained. Use Refresh to retry.");
    }
  };
}

async function loadPortfolio({ refresh = false, notification = false } = {}) {
  const version = (state.portfolioLoadVersion || 0) + 1;
  state.portfolioLoadVersion = version;
  stopPortfolioUpdates();
  if (!notification) $("status").textContent = t(refresh ? "Refreshing analytics" : "Preparing dashboard");
  setLoading(true, refresh ? "Refreshing portfolio analytics" : "Loading portfolio analytics");
  appLog("portfolio.load.start", { refresh });
  try {
    const trendParams = new URLSearchParams({
      date_from: HISTORY_START_DATE,
      date_to: todayString(),
    });
    const portfolioPath = refresh ? "/api/portfolio?refresh=true" : "/api/portfolio";
    const [data, fxData, accountData, transactionData, classificationData] = await Promise.all([
      api(portfolioPath),
      api("/api/fx").catch(() => ({ quotes: [] })),
      api("/api/local/accounts"),
      api("/api/local/securities"),
      api("/api/local/security-industry-overrides"),
    ]);
    if (version !== state.portfolioLoadVersion) return;
    // History must not capture an older refresh state than the headline data.
    const trend = await api(`/api/local/account-trends?${trendParams}`);
    if (version !== state.portfolioLoadVersion) return;
    state.portfolioRefreshPending = Boolean(data.refresh_pending);
    state.portfolioSourceState = data.refresh_state || "unknown";
    state.portfolioAlarmLoadFailed = false;
    setCoreFxRates(fxData);
    state.localAccounts = accountData.items || [];
    state.localTransactions = transactionData.items || [];
    state.industryClassifications = classificationData.items || [];
    state.industryCatalog = classificationData.industries || [];
    const allItems = data.items || [];
    state.allPortfolioItems = allItems;
    state.items = portfolioItems(allItems);
    if (typeof loadHoldingsCreditRatings === "function") loadHoldingsCreditRatings(state.items);
    if (typeof checkTradePlannerInputs === "function") checkTradePlannerInputs();
    state.riskAsOf = data.risk_as_of || new Date().toISOString();
    state.riskRevision = data.risk_revision || "";
    state.financialFunding = data.financial_funding || {};
    state.financialRevision = data.financial_revision || "";
    state.portfolioReady = true;
    state.accountTrend = {
      ...trend,
      accounts: (trend.accounts || []).filter((entry) => !isEquityCompAccount(entry.account)),
    };
    populateOptions(allItems);
    const refreshText = portfolioRefreshText(data);
    $("status").textContent = `${state.items.length} ${t("portfolio positions")} · ${refreshText}`;
    const restoreView = typeof preservePortfolioViewport === "function" ? preservePortfolioViewport() : () => {};
    try {
      renderPortfolio(state.items);
      if (!$("macroScenarioModal")?.hidden) renderMacroScenario();
      if (hasActivePortfolioFilter(state.portfolioFilterCriteria)) {
        const matches = filterPortfolioItems(state.allPortfolioItems, state.portfolioFilterCriteria);
        renderRows(matches);
        $("status").textContent = `${matches.length} ${t("portfolio positions matched")} · ${refreshText}`;
      }
    } finally {
      restoreView();
    }
    if (typeof loadHeatmap === "function") loadHeatmap();
    appLog("portfolio.load.done", {
      count: state.items.length,
      equity_comp_positions_excluded: allItems.length - state.items.length,
      status: data.status,
      trend_accounts: state.accountTrend.accounts.length,
    });
    if (!data.count) {
      appWarn("portfolio.empty", {
        local_accounts: state.localAccounts.length,
        message: "Portfolio has no local position transactions. Use Accounts > Sync import to import positions.",
      });
    }
    watchPortfolioUpdates(version, data.update_revision);
    if (!data.refresh_pending && data.refresh_state !== "failed" && typeof recordRiskHistory === "function") {
      recordRiskHistory().then(() => {
        if (typeof loadRiskHistory === "function" && $("riskHistoryModal")?.hidden === false) loadRiskHistory({capture:false});
      });
    }
  } catch (error) {
    if (version !== state.portfolioLoadVersion) return;
    state.portfolioAlarmLoadFailed = true;
    if (typeof renderAlarms === "function") renderAlarms();
    $("status").textContent = t("Portfolio data could not be updated. Displayed data is retained. Use Refresh to retry.");
    throw error;
  } finally {
    setLoading(false);
  }
}

async function loadLocalOptions() {
  try {
    state.localOptions = await api("/api/local/options");
  } catch {
    state.localOptions = {
      account_types: ["Investment", "Long-Term Savings", "Bank", "ESOP"],
      fund_kinds: ["Pension", "Provident Fund", "Savings Fund"],
      asset_classes: ["EQUITY", "ETF", "MUTUALFUND", "BOND", "OPTION", "FUTURE", "RSU", "EMPLOYEE_STOCK_OPTION", "PRIVATE_STOCK", "STOCK_OPTION"],
      instrument_types: ["STOCK", "ETF", "MUTUALFUND", "BOND", "OPTION", "FUTURE", "EMPLOYEE_STOCK_OPTION", "PRIVATE_STOCK", "STOCK_OPTION"],
      option_types: ["CALL", "PUT"],
      issuer_listing_statuses: ["PRIVATE", "PUBLIC"],
    };
  }
  populateStaticOptions();
}

function applyFilter() {
  state.portfolioFilterCriteria = criteriaFromForm();
  const matches = filterPortfolioItems(state.allPortfolioItems, state.portfolioFilterCriteria);
  $("status").textContent = `${matches.length} portfolio positions matched`;
  renderRows(matches);
}

function prepareMarketStrip() {
  if(typeof window === "undefined" || state.marketStripReady)return;
  const panel=document.querySelector(".ticker-panel"),nav=document.querySelector(".sidebar");
  if(!panel || !nav)return;
  state.marketStripReady=true;
  const update=()=>document.documentElement.style.setProperty("--market-sticky-top",`${Math.ceil(nav.getBoundingClientRect().height)}px`);
  update();
  if(typeof ResizeObserver !== "undefined") {
    state.marketStripObserver=new ResizeObserver(update);state.marketStripObserver.observe(nav);
  }
  window.addEventListener("resize",update,{passive:true});
  const detail=$("marketQuoteDetail");
  if(!detail)return;
  const hide=()=>{
    detail.hidden=true;state.marketDetailKey=null;
    panel.querySelectorAll("[aria-details=marketQuoteDetail]").forEach(card=>card.removeAttribute("aria-details"));
  };
  const show=card=>{
    if(!card || state.restoringMarketFocus)return;
    state.marketDetailKey=card.getAttribute("data-banner-key");
    detail.hidden=false;
    if(typeof renderMarketQuoteDetail === "function")renderMarketQuoteDetail(card);else detail.textContent=card.title;
  };
  panel.addEventListener("focusin",event=>{
    const card=event.target.closest(".ticker-card");
    if(!card)return;
    const row=$("bannerItems"),visible=row.getBoundingClientRect(),bounds=card.getBoundingClientRect();
    const delta=bounds.left<visible.left+2?bounds.left-visible.left-2:bounds.right>visible.right-2?bounds.right-visible.right+2:0;
    // Move only the horizontal strip; keep the user's dashboard scroll position.
    if(delta)row.scrollBy({left:delta,behavior:"instant"});
    show(card);
  });
  panel.addEventListener("focusout",event=>{if(!event.relatedTarget?.closest?.(".ticker-card, #marketQuoteDetail"))hide();});
  panel.addEventListener("pointerover",event=>show(event.target.closest(".ticker-card")));
  panel.addEventListener("pointerleave",()=>{if(!document.activeElement?.closest?.(".ticker-card, #marketQuoteDetail"))hide();});
  panel.addEventListener("click",event=>{const card=event.target.closest(".ticker-card");if(card){card.focus({preventScroll:true});show(card);}});
  panel.addEventListener("keydown",event=>{
    if(event.key!=="Escape")return;
    const key=state.marketDetailKey,returnFocus=detail.contains(document.activeElement);
    hide();
    if(returnFocus && key) {
      const card=Array.from($("bannerItems").querySelectorAll(".ticker-card")).find(row=>row.getAttribute("data-banner-key")===key);
      state.restoringMarketFocus=true;
      try {card?.focus({preventScroll:true});} finally {state.restoringMarketFocus=false;}
    }
  });
  document.addEventListener("pointerdown",event=>{if(!panel.contains(event.target))hide();});
}

function loadSavedBannerItems() {
  try {
    const raw = localStorage.getItem("portfolioAnalyzer.bannerItems");
    const items=raw?JSON.parse(raw):null;
    return Array.isArray(items)?items:null;
  } catch {
    return null;
  }
}

function saveBannerItems() {
  localStorage.setItem("portfolioAnalyzer.bannerItems", JSON.stringify(state.bannerItems));
  scheduleClientStateSync();
}

function bannerItemIdentity(item) {return JSON.stringify([String(item.type || (String(item.symbol || "").includes("/")?"fx":"quote")).toLowerCase(),String(item.symbol || "").trim()]);}
function bannerQuoteSelectionSignature(items) {
  // Quote work belongs to the selected instruments; display order may change.
  return JSON.stringify((items || []).map(item=>JSON.stringify(item)).sort());
}
function bannerRowsInDisplayOrder(rows) {
  const available=new Map(rows.map(item=>[bannerItemIdentity(item),item]));
  return (state.bannerItems || []).slice(0,24).map(item=>available.get(bannerItemIdentity(item)) || bannerSelectionRows([item],[],"loading")[0]);
}
function bannerHasUsableValue(item) {
  const type=String(item?.type || (String(item?.symbol || "").includes("/")?"fx":"quote")).toLowerCase();
  return Number.isFinite(item?.value) && (type!=="fx" || item.value>0);
}
function bannerSelectionRows(selection,quotes=[],phase="ready") {
  const previous=new Map((state.bannerResolvedItems || []).map(item=>[bannerItemIdentity(item),item]));
  const received=new Map(quotes.filter(item=>item && typeof item==="object").map(item=>[bannerItemIdentity(item),item]));
  return selection.map(item=>{
    const key=bannerItemIdentity(item),fresh=received.get(key),saved=previous.get(key);
    const usableFresh=bannerHasUsableValue(fresh),usableSaved=bannerHasUsableValue(saved);
    const quote=usableFresh?fresh:usableSaved?saved:fresh || {};
    const quoteState=phase==="loading"?"loading":usableFresh?"ready":usableSaved?"saved":"unavailable";
    return {...quote,label:item.label || item.symbol,type:String(item.type || (String(item.symbol || "").includes("/")?"fx":"quote")).toLowerCase(),symbol:String(item.symbol || "").trim(),value:usableFresh?fresh.value:usableSaved?saved.value:null,
      banner_quote_state:quoteState,...(!usableFresh && !usableSaved?{change:null,changes_percentage:null,time:null}:{})};
  });
}

async function resolveBannerItems() {
  const request=(state.bannerResolveVersion || 0)+1;
  state.bannerResolveVersion=request;
  for(const controller of state.bannerQuoteRequests || [])controller.abort();
  const controllers=new Set();state.bannerQuoteRequests=controllers;
  const selection=(state.bannerItems || []).slice(0,24).map(item=>({...item}));
  const signature=bannerQuoteSelectionSignature(state.bannerItems),owner=currentUser()?.id;
  const isCurrent=()=>request===state.bannerResolveVersion && signature===bannerQuoteSelectionSignature(state.bannerItems) && owner===currentUser()?.id;
  let rows=bannerSelectionRows(selection,[],"loading"),next=0,firstError=null;
  renderBanner(rows);
  if(!selection.length){renderBannerSettings();return true;}
  async function worker() {
    while(isCurrent() && next<selection.length) {
      const index=next++,item=selection[index],controller=new AbortController();
      controllers.add(controller);
      let timer;
      const cancelled=new Promise((_,reject)=>{
        controller.signal.addEventListener("abort",()=>reject(new Error("Market quote request cancelled or timed out")),{once:true});
        timer=setTimeout(()=>controller.abort(),30_000);
      });
      try {
        // Each market is independent: a slow source must not hide completed quotes.
        const data=await Promise.race([api("/api/banner/resolve",{method:"POST",body:JSON.stringify({items:[item]}),signal:controller.signal}),cancelled]);
        if(!isCurrent())return;
        rows[index]=bannerSelectionRows([item],Array.isArray(data.items)?data.items:[])[0];
      } catch(error) {
        if(!isCurrent())return;
        firstError ||= error;
        rows[index]=bannerSelectionRows([item],[],"failed")[0];
      } finally {
        clearTimeout(timer);controllers.delete(controller);
      }
      // Publish only this completed identity; other cards keep their pending state.
      renderBanner(bannerRowsInDisplayOrder(rows));
    }
  }
  await Promise.all(Array.from({length:Math.min(4,selection.length)},()=>worker()));
  if(!isCurrent())return false;
  renderBannerSettings();
  if(firstError)throw firstError;
  return true;
}

async function loadBanner() {
  if(typeof prepareMarketStrip === "function")prepareMarketStrip();
  if (typeof loadBannerInstrumentCatalog === "function") loadBannerInstrumentCatalog();
  const request=(state.bannerLoadVersion || 0)+1;
  state.bannerLoadVersion=request;
  const owner=currentUser()?.id,saved=loadSavedBannerItems(),signature=JSON.stringify(state.bannerItems);
  if(saved){
    state.bannerItems=saved;
    renderBannerSettings();
    return resolveBannerItems();
  }
  // Configured defaults apply only until the user has saved their own list.
  // A late GET must not repaint those defaults over an Add/Remove or user switch.
  const data = await api("/api/banner?resolve=false");
  if(request!==state.bannerLoadVersion || owner!==currentUser()?.id
      || signature!==JSON.stringify(state.bannerItems) || loadSavedBannerItems()!==null)return false;
  state.configuredBannerItems=Array.isArray(data.configured)?data.configured:[];
  state.bannerItems=state.configuredBannerItems;
  renderBannerSettings();
  return resolveBannerItems();
}

function renderBanner(items) {
  const focusedCard=typeof document !== "undefined"?document.activeElement?.closest?.(".ticker-card"):null;
  const focusedKey=focusedCard?.getAttribute("data-banner-key");
  const openDetailKey=state.marketDetailKey && !$("marketQuoteDetail")?.hidden?state.marketDetailKey:null;
  state.bannerResolvedItems = items;
  const previousFx = JSON.stringify(Object.entries(state.bannerFxRates || {}).sort());
  state.bannerFxRates = items.reduce((rates, item) => {
    if (item.type === "fx" && Number.isFinite(item.value) && item.value>0) rates[item.symbol] = item.value;
    return rates;
  }, {});
  updateFxRates();
  $("bannerItems").innerHTML = items.length ? items.map((item) => {
    const hasValue = bannerHasUsableValue(item);

    const changeValue = item.changes_percentage;
    const change = changeValue !== null && changeValue !== undefined
      ? `<span class="ticker-change ${Number(changeValue) >= 0 ? "positive" : "negative"}">${esc(changeArrow(changeValue))} ${pct(Math.abs(Number(changeValue)))}</span>`
      : "";
    const symbol = bannerValueSymbol(item);
    const unit = typeof bannerInstrumentUnit === "function" ? bannerInstrumentUnit(item) : "";
    const observed = item.time ? bannerQuoteDate(item.time) : "";
    const savedWarning = hasValue && (item.banner_quote_state==="saved" || bannerQuoteIsStale(item)) ? t("Saved quote; current data unavailable") : "";
    const loading = item.banner_quote_state==="loading";
    const loadingLabel = loading ? t(hasValue?"Updating saved quote…":"Loading quote…") : "";
    const contractName = item.type === "commodity" && item.instrument_type === "FUTURE" ? item.source_name || "" : "";
    const meta = `<small class="ticker-meta"><bdi>${esc(item.symbol)}</bdi>${unit ? ` · ${esc(unit)}` : ""}${contractName ? ` · <bdi>${esc(contractName)}</bdi>` : ""}${observed ? ` · <bdi>${esc(observed)}</bdi>` : ""}${savedWarning ? ` · ${esc(savedWarning)}` : ""}${loadingLabel ? ` · ${esc(loadingLabel)}` : ""}${!hasValue && !loading ? ` · ${esc(t("Price unavailable"))}` : ""}</small>`;
    const label=typeof bannerDisplayLabel === "function" ? bannerDisplayLabel(item) : item.label;
    const detail=[label,item.symbol,hasValue?`${symbol || ""}${fmt(item.value,item.type === "fx"?4:2)}`:loading?"":t("Price unavailable"),unit,contractName,observed,savedWarning,loadingLabel].filter(Boolean).join("\n");
    return `<div class="ticker-card" data-banner-key="${esc(bannerItemIdentity(item))}" tabindex="0" title="${esc(detail)}" aria-label="${esc(detail)}" aria-busy="${loading}">
      ${bannerIconHtml(item)}
      <div class="ticker-body">
        <span class="ticker-label" dir="auto">${esc(typeof bannerDisplayLabel === "function" ? bannerDisplayLabel(item) : item.label)}</span>
        <strong>${symbol ? `<small class="ticker-symbol">${esc(symbol)}</small>` : ""}${hasValue ? fmt(item.value, item.type === "fx" ? 4 : 2) : "—"}</strong>
        ${change}
        ${meta}
      </div>
    </div>`;
  }).join("") : `<div class="empty">${esc(t("No banner items"))}</div>`;
  if(focusedKey) {
    state.restoringMarketFocus=true;
    try {Array.from($("bannerItems").querySelectorAll(".ticker-card")).find(card=>card.getAttribute("data-banner-key")===focusedKey)?.focus({preventScroll:true});}
    finally {state.restoringMarketFocus=false;}
  }
  // Replacing the focused DOM can fire focusout and hide the popup. Restore
  // only the popup that was already open; Escape-dismissed details stay closed.
  if(openDetailKey)state.marketDetailKey=openDetailKey;
  if(state.marketDetailKey && $("marketQuoteDetail")) {
    const card=Array.from($("bannerItems").querySelectorAll(".ticker-card")).find(card=>card.getAttribute("data-banner-key")===state.marketDetailKey);
    if(card){$("marketQuoteDetail").hidden=false;if(typeof renderMarketQuoteDetail === "function")renderMarketQuoteDetail(card);else $("marketQuoteDetail").textContent=card.title;}
    else {$("marketQuoteDetail").hidden=true;state.marketDetailKey=null;}
  }
  if (state.items.length && previousFx !== JSON.stringify(Object.entries(state.bannerFxRates).sort())) renderPortfolio(state.items);
}

function renderBannerSettings() {
  if (typeof prepareBannerInstrumentPicker === "function") prepareBannerInstrumentPicker();
  const active=typeof document !== "undefined"?document.activeElement:null;
  const focusedKey=active?.closest?.(".banner-setting-item")?.getAttribute("data-banner-key");
  const focusedStep=active?.getAttribute?.("data-banner-step"),focusedRemove=active?.hasAttribute?.("data-remove-banner");
  $("bannerList").innerHTML = state.bannerItems.map((item, index) => {
    const type=String(item.type || (String(item.symbol || "").includes("/")?"fx":"quote")).toLowerCase();
    const displayItem={...item,type,symbol:String(item.symbol || "").trim()};
    const label=typeof bannerDisplayLabel === "function" ? bannerDisplayLabel(displayItem) : item.label || displayItem.symbol;
    return `<div class="stack-item banner-setting-item" role="listitem" tabindex="-1" data-banner-key="${esc(bannerItemIdentity(item))}">
      <b dir="auto" data-i18n-skip>${esc(label)}</b>
      <span>${esc(typeof bannerInstrumentTypeLabel === "function" ? bannerInstrumentTypeLabel(type) : type)} · <bdi>${esc(displayItem.symbol)}</bdi></span>
      <div class="banner-item-actions">
        <button class="secondary compact-button" type="button" data-move-banner="${index}" data-banner-step="-1" title="${esc(t("Move earlier"))}" aria-label="${esc(t("Move earlier"))}: ${esc(label)}"${index===0?" disabled":""}>↑</button>
        <button class="secondary compact-button" type="button" data-move-banner="${index}" data-banner-step="1" title="${esc(t("Move later"))}" aria-label="${esc(t("Move later"))}: ${esc(label)}"${index===state.bannerItems.length-1?" disabled":""}>↓</button>
        <button class="secondary compact-button" type="button" data-remove-banner="${index}">${esc(t("Remove"))}</button>
      </div>
    </div>`;
  }).join("");
  if(typeof applyRolePermissions === "function")applyRolePermissions($("bannerList"));
  if(focusedKey) {
    const row=Array.from($("bannerList").querySelectorAll(".banner-setting-item")).find(item=>item.getAttribute("data-banner-key")===focusedKey);
    const action=row?.querySelector(focusedRemove?"[data-remove-banner]":`[data-banner-step="${focusedStep}"]`);
    const target=action && !action.disabled?action:row;
    target?.focus({preventScroll:true});
    target?.scrollIntoView({block:"nearest",inline:"nearest"});
  }
}

function moveBannerItem(index, step) {
  if(!canWrite() || !Number.isInteger(index) || ![-1,1].includes(step))return false;
  const target=index+step;
  if(index<0 || index>=state.bannerItems.length || target<0 || target>=state.bannerItems.length)return false;
  const [item]=state.bannerItems.splice(index,1);
  state.bannerItems.splice(target,0,item);
  saveBannerItems();
  renderBannerSettings();
  renderBanner(bannerRowsInDisplayOrder(state.bannerResolvedItems || []));
  if(typeof bannerInstrumentStatus === "function")bannerInstrumentStatus("Display order saved.");
  return true;
}

function addBannerItem() {
  if (!canWrite()) return;
  const item = bannerInstrumentDraft();
  if (!item) return;
  state.bannerItems.push(item);
  $("bannerLabel").value = "";
  resetBannerInstrumentPicker();
  saveBannerItems();
  renderBannerSettings();
  bannerInstrumentStatus("Added to the banner. Loading the quote…");
  resolveBannerItems().then(applied => { if(applied) bannerInstrumentStatus("Banner updated. Missing quotes remain unavailable."); }).catch(() => {
    bannerInstrumentStatus("The instrument was saved, but its quote could not load. Use dashboard Refresh to retry.");
  });
}

function alertMetric(metricKey) {
  const metric = (state.alertOptions.metrics || []).find((item) => item.key === metricKey) || {
    key: metricKey,
    label: metricKey.replaceAll("_", " "),
    unit: "",
    digits: 2,
  };
  const localized = ALERT_METRIC_LOCALIZATIONS[state.language]?.[metricKey];
  return localized ? { ...metric, ...localized, guidance: { ...metric.guidance, ...localized.guidance } } : metric;
}

function alertMetricValue(metricKey, value) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return "Data unavailable";
  const metric = alertMetric(metricKey);
  const amount = fmt(value, Number(metric.digits ?? 2));
  if (metric.unit === "%") return `${amount}%`;
  if (metric.unit === "×") return `${amount}×`;
  if (metric.unit === "ratio") return amount;
  return metric.unit ? `${amount} ${metric.unit}` : amount;
}

function alertMetricOptions(selected = "") {
  const groups = (state.alertOptions.metrics || []).reduce((result, metric) => {
    const group = metric.group || "Financials";
    (result[group] ||= []).push(alertMetric(metric.key));
    return result;
  }, {});
  if (!Object.keys(groups).length) return '<option value="">Loading metrics</option>';
  return Object.entries(groups).map(([group, metrics]) => `
    <optgroup label="${esc(group)}">
      ${metrics.map((metric) => `<option value="${esc(metric.key)}"${metric.key === selected ? " selected" : ""}>${esc(metric.label)}${metric.unit ? ` (${esc(metric.unit)})` : ""}</option>`).join("")}
    </optgroup>
  `).join("");
}

function alertMetricGuidance(metricKey) {
  return alertMetric(metricKey).guidance || {
    description: "The latest available value for this financial measure.",
    example: "Choose a threshold that fits your research question.",
    use: "Use it with other conditions to narrow the review list.",
  };
}

function alertConditionGuidanceHtml(metricKey) {
  const guidance = alertMetricGuidance(metricKey);
  const labels = state.language === "he"
    ? { measures: "מה המדד מודד:", example: "דוגמה:", tells: "מה ניתן ללמוד ממנו:" }
    : { measures: "What it measures:", example: "Example:", tells: "What it tells you:" };
  return `<b>${labels.measures}</b> ${esc(guidance.description)} <b>${labels.example}</b> ${esc(guidance.example)} <b>${labels.tells}</b> ${esc(guidance.use)}`;
}

function alertConditionGuidanceTooltip(metricKey) {
  const metric = alertMetric(metricKey);
  const guidance = alertMetricGuidance(metricKey);
  const labels = state.language === "he"
    ? { example: "דוגמה:", tells: "מה ניתן ללמוד ממנו:" }
    : { example: "Example:", tells: "What it tells you:" };
  return `${metric.label}. ${guidance.description} ${labels.example} ${guidance.example}. ${labels.tells} ${guidance.use}`;
}

function readAlertConditions() {
  return [...document.querySelectorAll("[data-alert-condition]")].map((row) => ({
    metric: row.querySelector("[data-alert-condition-metric]")?.value || "",
    operator: row.querySelector("[data-alert-condition-operator]")?.value || ">",
    value: row.querySelector("[data-alert-condition-value]")?.value ?? "",
  }));
}

function renderAlertConditions() {
  const operatorOptions = state.alertOptions.operators || [];
  const conditionCount = state.alertConditions.length;
  const count = $("alertConditionCount");
  if (count) count.textContent = `${conditionCount} ${t(conditionCount === 1 ? "condition" : "conditions")}`;
  $("alertConditions").innerHTML = state.alertConditions.map((condition, index) => `
    <div class="signal-condition-row" data-alert-condition="${index}">
      <div class="signal-condition-metric"><label for="alertConditionMetric${index}"><span>Financial measure</span></label><div class="signal-condition-control"><select id="alertConditionMetric${index}" data-alert-condition-metric>${alertMetricOptions(condition.metric)}</select><button class="ux-tooltip signal-condition-help" type="button" aria-label="Explain ${esc(alertMetric(condition.metric).label)}" data-tooltip="${esc(alertConditionGuidanceTooltip(condition.metric))}">?</button></div></div>
      <label><span>Comparison</span><select data-alert-condition-operator>${operatorOptions.map((operator) => `<option value="${esc(operator.key)}"${operator.key === condition.operator ? " selected" : ""}>${esc(operator.label)}</option>`).join("")}</select></label>
      <label><span>Value</span><input data-alert-condition-value type="number" step="any" value="${esc(condition.value)}" inputmode="decimal" /></label>
      <button class="icon-button signal-remove-condition" type="button" data-remove-alert-condition="${index}" aria-label="Remove condition" title="Remove condition">×</button>
      <p class="signal-condition-guidance">${alertConditionGuidanceHtml(condition.metric)}</p>
    </div>
  `).join("");
}

function updateAlertConditionGuidance(row) {
  const metricKey = row.querySelector("[data-alert-condition-metric]")?.value || "";
  const metric = alertMetric(metricKey);
  const help = row.querySelector(".signal-condition-help");
  if (help) {
    help.setAttribute("aria-label", `Explain ${metric.label}`);
    help.dataset.tooltip = alertConditionGuidanceTooltip(metricKey);
  }
  const guidance = row.querySelector(".signal-condition-guidance");
  if (guidance) guidance.innerHTML = alertConditionGuidanceHtml(metricKey);
}

function resetAlertForm() {
  state.editingAlertId = "";
  state.alertConditions = [{ metric: "dividend_yield_percent", operator: ">", value: 2.5 }];
  $("alertName").value = "";
  $("alertSignal").value = "buy";
  $("alertMatchMode").value = "all";
  $("alertEnabled").checked = true;
  $("saveAlert").textContent = t("Save rule");
  $("cancelAlertEdit").hidden = true;
  renderAlertConditions();
}

function addAlertCondition() {
  state.alertConditions = readAlertConditions();
  if (state.alertConditions.length >= 12) {
    $("alertStatus").textContent = "A rule can contain up to 12 conditions.";
    return;
  }
  const defaultMetrics = ["profit_market_cap_percent", "revenue_growth_percent", "price_earnings_ratio"];
  const used = new Set(state.alertConditions.map((condition) => condition.metric));
  const metric = defaultMetrics.find((key) => !used.has(key)) || state.alertOptions.metrics?.[0]?.key || "dividend_yield_percent";
  state.alertConditions.push({ metric, operator: ">", value: "" });
  renderAlertConditions();
  $("alertConditions").querySelector("[data-alert-condition]:last-child [data-alert-condition-value]")?.focus();
}

function removeAlertCondition(index) {
  state.alertConditions = readAlertConditions();
  state.alertConditions.splice(index, 1);
  renderAlertConditions();
}

function alertConditionText(condition) {
  const metric = alertMetric(condition.metric);
  return `${metric.label} ${condition.operator} ${alertMetricValue(condition.metric, condition.value)}`;
}

function alertReasonText(reason) {
  const metric = alertMetric(reason.metric);
  return `${metric.label}: ${alertMetricValue(reason.metric, reason.value)} ${reason.operator} ${alertMetricValue(reason.metric, reason.threshold)}`;
}

async function openAlertSignalChart(symbol, button) {
  const normalized = cleanSecuritySymbol(symbol);
  const item = (state.allPortfolioItems || state.items || []).find((candidate) => cleanSecuritySymbol((candidate.holding || {}).symbol) === normalized);
  const holding = item?.holding || {};
  await openSecurityDetail({
    securityDetailSymbol: normalized,
    securityDetailMarketKey: holdingMarketKey(holding),
    securityDetailStockMarket: stockMarketDisplay(holding, holdingMarketKey(holding), item?.exchange),
    securityDetailProvider: dataProviderDisplay(item || {}, holding, holdingMarketKey(holding)),
    securityDetailAsset: holding.asset_class || "EQUITY",
    securityDetailCurrency: holding.currency || "USD",
    securityDetailLocation: holding.country || holding.location || "USA",
  }, button);
}

function alertRunStatusText(status) {
  const value = String(status || "completed");
  if (value === "Running" || value === "running") return t("Running…");
  if (value === "completed") return t("Completed");
  if (value === "failed") return t("Failed");
  if (value === "Not run") return t("Not run");
  if (value === "No matches") return t("No matches");
  const match = value.match(/^(\d+) match(?:es)?$/);
  if (match) return `${fmt(Number(match[1]), 0)} ${t(Number(match[1]) === 1 ? "match" : "matches")}`;
  if (value.startsWith("Rule check failed:")) return t("Rule check failed.");
  return t(value);
}

function alertRunProgressText(progress) {
  const value = progress || {};
  const completed = Number(value.completed || 0);
  const total = Number(value.total || 0);
  const label = {
    starting: t("Starting…"),
    loading_saved_data: t("Loading saved portfolio data…"),
    loading_rule_data: t("Loading rule data…"),
    evaluating: t("Evaluating rule…"),
  }[String(value.phase || "starting")] || t("Running…");
  return total ? `${label} ${fmt(completed, 0)}/${fmt(total, 0)}` : label;
}

function resetMacroMonitorSession() {
  state.macroMonitorSaving = false;
  state.macroApprovalDraft = null;
  state.alertData = null;
  clearTimeout(state.alertRefreshTimer);
  state.alertRefreshTimer = null;
}

function macroMonitorStatusText(monitor) {
  if (!monitor) return t("Loading monitoring rule…");
  if (!monitor.rule) return t("No monitoring rule saved.");
  if (monitor.running) return t("Checking macro scenarios…");
  if (!monitor.rule.enabled) return t("Monitoring paused.");
  return monitor.next_run ? `${t("Next check")} · ${formatDateTime(monitor.next_run)}` : t("Not scheduled");
}

function macroMonitorRunText(run) {
  const labels = {
    complete: "Macro check complete", partial: "Some scenarios had insufficient evidence",
    valuation_unavailable: "Current portfolio values unavailable", failed: "Macro check failed",
  };
  const status = t(labels[run.status] || labels.failed);
  const detail = run.total ? ` · ${t("Scenarios checked")} ${run.checked}/${run.total}` : "";
  return `${status}${detail} · ${t("Macro alerts")} ${run.matches} · ${formatDateTime(run.run_at)}`;
}

function macroMonitorAlarms() {
  const user = currentUser()?.id;
  if (!user) return [];
  const dismissed = new Set(state.dismissedAlarmIds || []);
  return (state.alertData?.macro_monitor?.alarms || []).map((item) => ({
    kind: "macro", key: item.key, side: item.side, scenario: item.scenario, snapshot: item,
    dismissalId: `macro:${user}:${item.episode}`,
    title: optionLabel(item.scenario_label),
    body: `${optionLabel(item.outcome)} · ${signedMoney(item.amount, item.currency)} (${fmt(item.pct, 2)}%)`,
    meta: [
      item.ai_assumption_scopes?.length && t("Uses an approved AI assumption"),
      `${t("Evidence date")} ${formatDate(item.observed_on)}`, `${t("Estimate through")} ${formatDate(item.horizon)}`, item.holdings.join(", "),
    ].filter(Boolean).join(" · "),
  })).filter((alarm) => !dismissed.has(alarm.dismissalId));
}

function macroAlertAssumptions(scope, settings, saved) {
  const candidates = {};
  for (const key of new Set([...Object.keys(saved), ...Object.keys(settings?.research || {})])) {
    if (scope !== "all" && key !== (scope === "unchanged" ? "local" : scope)) continue;
    const value = key === "local" ? settings?.localTrigger : settings?.triggerPriors?.[key];
    const estimate = settings?.research?.[key] || (value == null ? saved[key] : null);
    if (estimate?.method === "ai_assumption" && !window.PortfolioScenarioModel.researchExpired(estimate)) {
      candidates[key] = settings?.research?.[key] ? { ...estimate, selected_case: settings.aiCase || "central" } : estimate;
    }
  }
  return candidates;
}

function selectedMacroAlertAssumptions(candidates, approvals) {
  return Object.fromEntries(Object.entries(candidates).filter(([scope, estimate]) => {
    const saved = approvals[scope];
    return saved?.approval_id && saved.approval_id === estimate.approval_id
      && (saved.selected_case || "central") === (estimate.selected_case || "central");
  }));
}

function renderMacroAlertApprovals() {
  const section = $("macroApproveEstimates");
  if (!section) return;
  const scope = $("macroMonitorScope").value;
  const saved = state.alertData?.macro_monitor?.rule?.approved_ai_estimates || {};
  const candidates = macroAlertAssumptions(scope, state.macroScenarioSettings, saved);
  const approved = selectedMacroAlertAssumptions(candidates, state.macroApprovalDraft || saved);
  const entries = Object.entries(candidates);
  section.hidden = !entries.length;
  const all = $("macroApproveAll");
  all.checked = entries.length > 0 && Object.keys(approved).length === entries.length;
  all.indeterminate = !all.checked && Boolean(Object.keys(approved).length);
  all.disabled = !canWrite() || Boolean(state.macroMonitorSaving);
  $("macroApprovalCount").textContent = t("AI assumptions for alerts ({count})").replace("{count}", fmt(entries.length, 0));
  const list = $("macroApprovalOptions");
  const rows = entries.map(([key, estimate]) => `<div class="macro-approval-row">
    <label><input type="checkbox" id="macroApprove-${esc(key)}" data-macro-approve="${esc(key)}" ${approved[key] ? "checked" : ""} ${all.disabled ? "disabled" : ""}>
      <span>${esc(macroResearchLabel(key))} · <bdi>${esc(macroStudyPercent(window.PortfolioScenarioModel.assumptionValue(estimate, estimate.selected_case)))}</bdi></span></label>
    ${macroResearchEvidence(estimate, "macroApproveDetails-" + key)}</div>`).join("");
  if (list.renderedRows !== rows) {
    const restore = preserveRenderedInteraction(list);
    list.innerHTML = rows;
    list.renderedRows = rows;
    restore();
  }
}

function changeMacroApproval(input) {
  const saved = state.alertData?.macro_monitor?.rule?.approved_ai_estimates || {};
  const candidates = macroAlertAssumptions($("macroMonitorScope").value, state.macroScenarioSettings, saved);
  const draft = { ...(state.macroApprovalDraft || saved) };
  const keys = input.id === "macroApproveAll" ? Object.keys(candidates) : [input.dataset.macroApprove];
  for (const key of keys) {
    if (input.checked && candidates[key]) draft[key] = candidates[key];
    else delete draft[key];
  }
  state.macroApprovalDraft = draft;
}

function renderMacroMonitor({ hydrate = false } = {}) {
  const select = $("macroMonitorScope");
  const model = window.PortfolioScenarioModel;
  if (!select || !model) return;
  const monitor = state.alertData?.macro_monitor;
  const rule = monitor?.rule;
  if (!select.options.length || select.dataset.language !== state.language) {
    const selection = select.value || "all";
    select.innerHTML = `<option value="all">${esc(t("All scenarios"))}</option>` +
      model.WORKFLOWS.map(({ id, label }) => `<option value="${esc(id)}">${esc(optionLabel(label))}</option>`).join("");
    select.value = selection;
    select.dataset.language = state.language;
  }
  if (hydrate && !$("macroMonitorForm").dataset.dirty) {
    select.value = rule?.scope || "all";
    $("macroMonitorDirection").value = rule?.sides.length === 1 ? rule.sides[0] : "both";
    $("macroMonitorThreshold").value = String(rule?.threshold ?? 1);
    $("macroMonitorEnabled").checked = rule?.enabled ?? true;
  }
  for (const id of ["macroMonitorScope", "macroMonitorDirection", "macroMonitorThreshold", "macroMonitorEnabled", "saveMacroMonitor"]) {
    $(id).disabled = !canWrite() || Boolean(state.macroMonitorSaving);
  }
  if (!monitor) $("saveMacroMonitor").disabled = true;
  renderMacroAlertApprovals();
  $("runMacroMonitor").disabled = !canWrite() || !rule?.enabled || monitor.running ||
    Boolean(state.macroMonitorSaving || $("macroMonitorForm").dataset.dirty);
  $("macroMonitorStatus").textContent = [macroMonitorStatusText(monitor), monitor?.runs?.[0] && macroMonitorRunText(monitor.runs[0])].filter(Boolean).join(" · ");

  const signals = $("macroActiveSignals");
  const alarms = !state.alertRuleFilter || state.alertRuleFilter === "macro-monitor" ? macroMonitorAlarms() : [];
  signals.hidden = !alarms.length;
  const restore = preserveRenderedInteraction(signals);
  signals.innerHTML = alarms.map(renderAlarmListItem).join("");
  restore();
  const saved = $("macroSavedRule");
  saved.hidden = !rule;
  const savedFocus = preserveRenderedInteraction(saved);
  const direction = rule?.sides.length === 1
    ? rule.sides[0] === "upside" ? "Upside only" : "Downside only" : "Upside and downside";
  const scope = rule?.scope === "all" ? t("All scenarios") : optionLabel(model.WORKFLOWS.find(({ id }) => id === rule?.scope)?.label || "");
  saved.innerHTML = rule ? `<button type="button" class="alarm-item" data-open-macro-monitor="true">
    <b>${esc(t("Monitor portfolio impact"))}</b>
    <span>${esc([scope, t(direction), `${fmt(rule.threshold, 2)}%`, macroMonitorStatusText(monitor)].join(" · "))}</span>
  </button>` : "";
  savedFocus();
  const history = $("macroRunHistory");
  history.hidden = !monitor?.runs?.length;
  history.innerHTML = (monitor?.runs || []).map((run) => `<p>${esc(macroMonitorRunText(run))}</p>`).join("");
}

async function updateMacroMonitor(run = false) {
  if (!canWrite() || state.macroMonitorSaving || !state.alertData?.macro_monitor) return;
  const user = currentUser()?.id;
  const session = state.auth?.csrfToken;
  const same = () => currentUser()?.id === user && state.auth?.csrfToken === session;
  state.alertDismissRevision = (state.alertDismissRevision || 0) + 1;
  const direction = $("macroMonitorDirection").value;
  const { overrides, impactOverrides } = state.macroScenarioSettings;
  const saved = state.alertData?.macro_monitor?.rule?.approved_ai_estimates || {};
  const candidates = macroAlertAssumptions($("macroMonitorScope").value, state.macroScenarioSettings, saved);
  const approved = selectedMacroAlertAssumptions(candidates, state.macroApprovalDraft || saved);
  state.macroMonitorSaving = true;
  renderMacroMonitor();
  $("macroMonitorFeedback").textContent = "";
  try {
    const monitor = await api(`/api/market-research/macro-monitor${run ? "/run" : ""}`, {
      method: run ? "POST" : "PUT",
      ...(run ? {} : { body: JSON.stringify({
        scope: $("macroMonitorScope").value, sides: direction === "both" ? ["upside", "downside"] : [direction],
        threshold: Number($("macroMonitorThreshold").value), enabled: $("macroMonitorEnabled").checked,
        assumptions: { overrides, impactOverrides },
        ...(Object.keys(approved).length ? { approved_ai_estimates: approved } : {}),
      }) }),
    });
    if (!same()) return;
    state.alertDismissRevision = (state.alertDismissRevision || 0) + 1;
    state.alertData = { ...state.alertData, macro_monitor: monitor };
    state.macroApprovalDraft = null;
    delete $("macroMonitorForm").dataset.dirty;
    $("macroMonitorFeedback").textContent = t(run ? "Macro check started." : "Monitoring rule saved.");
    renderAlarms();
    renderAlerts(state.alertData, { signalsOnly: true });
  } catch {
    if (same()) $("macroMonitorFeedback").textContent = t("Could not update macro monitoring. Try again.");
  } finally {
    if (same()) {
      state.macroMonitorSaving = false;
      renderMacroMonitor({ hydrate: true });
    }
  }
}

function renderAlerts(data, { signalsOnly = false } = {}) {
  $("saveAlert").textContent = t(state.editingAlertId ? "Update rule" : "Save rule");
  const wasRunning = alertRunIsActive(state.alertData);
  state.alertData = data;
  state.alarmSignalsLoadFailed = false;
  if (typeof renderAlarms === "function") renderAlarms();
  state.alertOptions = data.options || state.alertOptions;
  if (!signalsOnly) {
    if (!state.alertConditions.length) resetAlertForm();
    else renderAlertConditions();
  }

  const rules = data.rules || [];
  const locallyDismissed = (state.alertClientDismissals || []).filter((entry) => Date.parse(entry.expires_at) > Date.now());
  const activeSignals = (data.active_signals || []).filter((signal) => !locallyDismissed.some((entry) => entry.symbol === String(signal.symbol || "").toUpperCase() && entry.signal === signal.signal));
  const ruleKey = (signal) => signal.rule_id ? `rule:${signal.rule_id}` : signal.rule_name ? `name:${signal.rule_name}` : "unassigned";
  const filterRules = new Map(rules.filter((rule) => rule.id).map((rule) => [`rule:${rule.id}`, rule.name || t("Rule")]));
  for (const signal of activeSignals) {
    if (!filterRules.has(ruleKey(signal))) filterRules.set(ruleKey(signal), signal.rule_name || t("Unknown rule"));
  }
  if (data.macro_monitor?.rule) filterRules.set("macro-monitor", t("Monitor portfolio impact"));
  const nameCounts = new Map(), nameOrdinals = new Map();
  for (const name of filterRules.values()) nameCounts.set(name, (nameCounts.get(name) || 0) + 1);
  const filterLabels = new Map([...filterRules].map(([id, name]) => {
    const ordinal = (nameOrdinals.get(name) || 0) + 1;
    nameOrdinals.set(name, ordinal);
    return [id, nameCounts.get(name) > 1 ? `${name} (${ordinal})` : name];
  }));
  if (state.alertRuleFilter && !filterRules.has(state.alertRuleFilter)) state.alertRuleFilter = "";
  const selectedRule = state.alertRuleFilter || "";
  const signals = selectedRule ? activeSignals.filter((signal) => ruleKey(signal) === selectedRule) : activeSignals;
  const macroCount = data.macro_monitor ? macroMonitorAlarms().length : 0;
  const visibleMacroCount = !selectedRule || selectedRule === "macro-monitor" ? macroCount : 0;
  if (data.macro_monitor) renderMacroMonitor({ hydrate: true });
  const filter = $("alertRuleFilter");
  if (filter) {
    filter.innerHTML = `<option value="">${esc(t("All rules"))}</option>${[...filterLabels].map(([id, name]) => `<option value="${esc(id)}">${esc(name)}</option>`).join("")}`;
    filter.value = selectedRule;
  }
  if ($("alertSignalFilterCount")) $("alertSignalFilterCount").textContent = t("Signals shown: {shown} of {total}")
    .replace("{shown}", fmt(signals.length + visibleMacroCount, 0)).replace("{total}", fmt(activeSignals.length + macroCount, 0));
  const runs = data.runs || [];
  const dismissalDays = Number.isInteger(Number(data.dismissal_days)) && Number(data.dismissal_days) >= 1 ? Number(data.dismissal_days) : 60;
  if ($("alertSignalStatus")) {
    const message = state.alertDismissStatus;
    $("alertSignalStatus").textContent = message ? Object.entries(message.values || {}).reduce((text, [key, value]) => text.replaceAll(`{${key}}`, value), t(message.template)) : "";
  }
  $("alertActiveSummary").textContent = fmt(activeSignals.length + macroCount, 0);
  $("alertRuleSummary").textContent = `${rules.filter((rule) => rule.enabled).length} of ${rules.length}`;
  $("alertScheduleSummary").textContent = data.schedule?.next_run ? formatDateTime(data.schedule.next_run) : t("Not scheduled");
  $("alertRunSummary").textContent = runs[0]?.run_at
    ? `${runs[0].status === "failed" ? `${t("Failed")} · ` : ""}${formatDateTime(runs[0].run_at)}`
    : t("Not run");

  const restoreSignalInteraction = typeof preserveRenderedInteraction === "function" ? preserveRenderedInteraction($("alertsSignals")) : () => {};
  $("alertsSignals").hidden = !signals.length && visibleMacroCount > 0;
  $("alertsSignals").innerHTML = signals.length ? signals.map((signal, index) => {
    const signalType = ["buy", "sell", "watch"].includes(signal.signal) ? signal.signal : "watch";
    const reasons = (signal.reasons || []).map((reason) => `<li>${esc(alertReasonText(reason))}</li>`).join("");
    const missing = (signal.missing || []).filter(Boolean);
    const missingRuleMetrics = (signal.missing_metrics || []).map((metric) => alertMetric(metric).label);
    const dismissing = (state.alertDismissPending || []).includes(`${String(signal.symbol || "").toUpperCase()}|${signalType}`);
    return `<article class="signal-card signal-match-card signal-${esc(signalType)}" data-signal-rule="${esc(ruleKey(signal))}">
      <div class="signal-card-head">
        <div><span class="signal-badge">${esc(t(`${signalType[0].toUpperCase()}${signalType.slice(1)} signal`))}</span><h5>${esc(signal.symbol)} <small>${esc(signal.name || "")}</small></h5></div>
        <span class="signal-time">${esc(formatDateTime(signal.matched_at))}</span>
      </div>
      <p class="signal-rule-name">${esc(t(`Matched “${filterLabels.get(ruleKey(signal)) || signal.rule_name || t("Rule")}”`))}</p>
      ${reasons ? `<ul class="signal-reasons">${reasons}</ul>` : ""}
      ${missingRuleMetrics.length ? `<p class="signal-missing">Rule data unavailable: ${esc(missingRuleMetrics.join(", "))}</p>` : ""}
      ${missing.length ? `<p class="signal-missing">Some provider data is unavailable: ${esc(missing.join(", "))}</p>` : ""}
      <div class="signal-card-actions">
        <button id="signal-chart-${esc(encodeURIComponent(JSON.stringify([signal.symbol, signalType, ruleKey(signal)])))}" class="secondary compact-button" type="button" data-alert-chart="${esc(signal.symbol)}">${t("Chart")}</button>
        <button class="secondary compact-button" type="button" data-investigate-signal="${esc(signal.symbol)}">${esc(t("Investigate & score"))}</button>
        ${typeof tradePlannerSignalAction === "function" ? tradePlannerSignalAction(signal, index) : ""}
        <button class="secondary compact-button" type="button" data-dismiss-alert-signal="${esc(signal.symbol)}" data-dismiss-alert-type="${esc(signalType)}" aria-label="${esc(`${t("Dismiss signal")}: ${signal.symbol}`)}" title="${esc(t("Dismiss this stock and signal type across all rules for {days} days.").replace("{days}", fmt(dismissalDays, 0)))}"${dismissing ? " disabled" : ""}>${esc(t(dismissing ? "Dismissing…" : "Dismiss"))}</button>
      </div>
      ${typeof tradePlannerSignalPanel === "function" ? tradePlannerSignalPanel(signal, index) : ""}
    </article>`;
  }).join("") : `<div class="empty signal-empty">${esc(t(selectedRule ? "No signals match the selected rule." : "No current matches. Run the rules now or wait for the next daily check."))}</div>`;
  restoreSignalInteraction();

  if (signalsOnly) return;

  $("alertsList").innerHTML = rules.length ? rules.map((rule) => {
    const conditions = rule.conditions || [];
    const joiner = rule.match_mode === "any" ? ` ${t("or")} ` : ` ${t("and")} `;
    const conditionText = conditions.length ? conditions.map(alertConditionText).join(joiner) : "This older rule needs a condition before it can run.";
    const matchCount = (rule.last_matches || []).length;
    const isRunning = rule.last_status === "Running";
    return `<article class="signal-card saved-rule-card${rule.enabled ? "" : " is-disabled"}${isRunning ? " is-running" : ""}">
      <div class="signal-card-head">
        <div><span class="signal-badge signal-${esc(rule.signal || "watch")}">${esc(rule.signal || "watch")}</span><h5>${esc(filterLabels.get(`rule:${rule.id}`) || rule.name)}</h5></div>
        <span class="rule-state">${isRunning ? t("Running…") : rule.enabled ? t("Daily") : t("Paused")}</span>
      </div>
      <p>${esc(conditionText)}</p>
      <div class="signal-rule-meta"><span>${isRunning ? esc(alertRunProgressText(rule.last_progress)) : esc(alertRunStatusText(rule.last_status || "Not run"))}</span><span>${isRunning ? t("Results will appear automatically.") : `${fmt(matchCount, 0)} ${t(matchCount === 1 ? "current match" : "current matches")}`}</span></div>
      <div class="signal-card-actions">
        <button class="secondary compact-button" type="button" data-run-alert="${esc(rule.id)}"${isRunning ? " disabled" : ""}>${isRunning ? t("Running…") : t("Run now")}</button>
        <button class="secondary compact-button" type="button" data-edit-alert="${esc(rule.id)}">${t("Edit")}</button>
        <button class="secondary compact-button" type="button" data-toggle-alert="${esc(rule.id)}">${rule.enabled ? t("Pause") : t("Enable")}</button>
        <button class="danger compact-button" type="button" data-delete-alert="${esc(rule.id)}">${t("Remove")}</button>
      </div>
    </article>`;
  }).join("") : '<div class="empty signal-empty">No saved rules. The example above starts with dividend yield &gt; 2.5%.</div>';

  const history = $("alertRunHistory");
  const historyScrollTop = history.scrollTop;
  const historyBounds = history.getBoundingClientRect?.();
  const readingRow = historyScrollTop > 0 && historyBounds
    ? [...history.querySelectorAll("[data-alert-run]")].find((row) => row.getBoundingClientRect().bottom > historyBounds.top + 2)
    : null;
  const readingKey = readingRow?.dataset.alertRun;
  const readingOffset = readingRow ? readingRow.getBoundingClientRect().top - historyBounds.top : 0;
  history.innerHTML = runs.length ? runs.map((run, index) => {
    const providerErrors = run.metadata?.provider_errors?.length || 0;
    return `<article class="signal-card signal-run-card${run.status === "failed" ? " is-failed" : ""}" data-alert-run="${esc(run.id || run.run_at || index)}">
      <div class="signal-card-head"><h5>${esc(formatDateTime(run.run_at))}</h5><span class="run-state">${esc(alertRunStatusText(run.status))}</span></div>
      ${run.error ? `<p class="signal-missing">${esc(alertRunStatusText(run.error))}</p>` : ""}
      ${run.status === "running" ? `<p class="signal-run-progress">${esc(alertRunProgressText(run.progress))}</p>` : ""}
      <div class="signal-run-stats"><span><b>${fmt(run.evaluated_symbols || 0, 0)}</b> ${t("stocks checked")}</span><span><b>${fmt(run.matched_signals || 0, 0)}</b> ${t("matches")}</span><span><b>${fmt(providerErrors, 0)}</b> ${t("data errors")}</span></div>
    </article>`;
  }).join("") : '<div class="empty signal-empty">No run history yet.</div>';
  const replacement = readingKey === undefined ? null
    : [...history.querySelectorAll("[data-alert-run]")].find((row) => row.dataset.alertRun === readingKey);
  if (replacement) {
    history.scrollTop += replacement.getBoundingClientRect().top - history.getBoundingClientRect().top - readingOffset;
  } else if (Number.isFinite(historyScrollTop)) history.scrollTop = historyScrollTop;
  if (wasRunning && !alertRunIsActive(data)) {
    const latestRun = runs[0];
    $("alertStatus").textContent = latestRun?.status === "failed" ? t("Rule check failed.") : t("Rule check finished.");
  } else if ($("alertStatus").textContent === t("Connection interrupted. Retrying run updates…")) {
    $("alertStatus").textContent = alertRunIsActive(data) ? t("Running your saved portfolio rule…") : "";
  }
  scheduleAlertRefresh();
}

function alertRunIsActive(data) {
  return (data?.rules || []).some((rule) => String(rule.last_status).toLowerCase() === "running")
    || (data?.runs || []).some((run) => run.status === "running");
}

function scheduleAlertRefresh() {
  if (state.alertRefreshTimer) clearTimeout(state.alertRefreshTimer);
  state.alertRefreshTimer = null;
  if (!alertRunIsActive(state.alertData) && !state.alertData?.macro_monitor?.rule?.enabled) return;
  state.alertRefreshTimer = window.setTimeout(async () => {
    state.alertRefreshTimer = null;
    try {
      await loadAlerts();
    } catch {
      $("alertStatus").textContent = t("Connection interrupted. Retrying run updates…");
      scheduleAlertRefresh();
    }
  }, alertRunIsActive(state.alertData) ? 1500 : state.alertData?.macro_monitor?.running ? 4000 : 60000);
}

async function loadAlerts() {
  const userId = state.auth?.user?.id;
  const session = state.auth?.csrfToken;
  const same = () => state.auth?.user?.id === userId && state.auth?.csrfToken === session;
  const revision = state.alertDismissRevision || 0;
  let data;
  try { data = await api("/api/alerts"); }
  catch (error) {
    if (!same()) return;
    state.alarmSignalsLoadFailed = true;
    if (typeof renderAlarms === "function") renderAlarms();
    throw error;
  }
  if (!same() || revision !== (state.alertDismissRevision || 0)) return;
  renderAlerts(data);
}

async function dismissAlertSignal(symbol, signal, button) {
  if (!canWrite()) return;
  const sessionUserId = state.auth?.user?.id;
  const sessionToken = state.auth?.csrfToken;
  const normalized = String(symbol || "").trim().toUpperCase();
  if (!normalized || !["buy", "sell", "watch"].includes(signal)) return;
  const key = `${normalized}|${signal}`;
  state.alertDismissPending ||= [];
  if (state.alertDismissPending.includes(key)) return;
  state.alertDismissPending.push(key);
  state.alertDismissRevision = (state.alertDismissRevision || 0) + 1;
  const restoreFocus = document.activeElement === button;
  const sourceModal = button?.closest?.(".modal") || null;
  state.alertDismissStatus = { template: "Dismissing {symbol}…", values: { symbol: normalized } };
  document.querySelectorAll("[data-dismiss-alert-signal]").forEach((control) => {
    if (String(control.dataset.dismissAlertSignal).toUpperCase() === normalized && control.dataset.dismissAlertType === signal) {
      control.disabled = true;
      control.textContent = t("Dismissing…");
    }
  });
  if ($("alertSignalStatus")) $("alertSignalStatus").textContent = t("Dismissing {symbol}…").replace("{symbol}", normalized);
  let nextState = null;
  try {
    const result = await api("/api/alerts/dismiss", { method: "POST", body: JSON.stringify({ symbol: normalized, signal }) });
    if (state.auth?.user?.id !== sessionUserId || state.auth?.csrfToken !== sessionToken) return;
    if (!result.dismissed || !result.state || !result.expires_at) throw new Error("Invalid dismissal response");
    state.alertClientDismissals ||= [];
    state.alertClientDismissals.push({ symbol: normalized, signal, expires_at: result.expires_at });
    state.alertDismissStatus = { template: "{symbol} signal dismissed until {date}.", values: { symbol: normalized, date: formatDateTime(result.expires_at) } };
    nextState = result.state;
  } catch {
    if (state.auth?.user?.id !== sessionUserId || state.auth?.csrfToken !== sessionToken) return;
    state.alertDismissStatus = { template: "Could not dismiss the signal. Try again.", values: {} };
  } finally {
    if (state.auth?.user?.id !== sessionUserId || state.auth?.csrfToken !== sessionToken) return;
    state.alertDismissPending = state.alertDismissPending.filter((entry) => entry !== key);
    state.alertDismissRevision = (state.alertDismissRevision || 0) + 1;
    const shouldRestoreFocus = restoreFocus && (document.activeElement === button || document.activeElement === document.body);
    if (nextState || state.alertData) renderAlerts(nextState || state.alertData);
    if (shouldRestoreFocus && (!sourceModal || (!sourceModal.hidden && !sourceModal.inert))) {
      requestAnimationFrame(() => $("alertSignalStatus")?.focus({ preventScroll: true }));
    }
  }
}

async function saveAlert() {
  const conditions = readAlertConditions();
  const payload = {
    name: $("alertName").value.trim() || "Daily portfolio rule",
    enabled: $("alertEnabled").checked,
    signal: $("alertSignal").value,
    match_mode: $("alertMatchMode").value,
    conditions,
    notification: { channels: ["dashboard"] },
  };
  $("saveAlert").disabled = true;
  $("alertStatus").textContent = state.editingAlertId ? "Updating rule…" : "Saving rule…";
  try {
    await api(state.editingAlertId ? `/api/alerts/${encodeURIComponent(state.editingAlertId)}` : "/api/alerts", {
      method: state.editingAlertId ? "PUT" : "POST",
      body: JSON.stringify(payload),
    });
    resetAlertForm();
    $("alertStatus").textContent = t("Rule saved. Start the next rule above, or add more conditions before saving it.");
    await loadAlerts();
  } catch (error) {
    $("alertStatus").textContent = `Error: ${error.message}`;
  } finally {
    $("saveAlert").disabled = false;
  }
}

function editAlertRule(ruleId) {
  const rule = (state.alertData?.rules || []).find((item) => item.id === ruleId);
  if (!rule) return;
  state.editingAlertId = rule.id;
  state.alertConditions = (rule.conditions || []).map((condition) => ({ ...condition }));
  $("alertName").value = rule.name || "";
  $("alertSignal").value = rule.signal || "watch";
  $("alertMatchMode").value = rule.match_mode || "all";
  $("alertEnabled").checked = Boolean(rule.enabled);
  $("saveAlert").textContent = t("Update rule");
  $("cancelAlertEdit").hidden = false;
  $("alertStatus").textContent = `Editing “${rule.name}”`;
  renderAlertConditions();
  $("signalRuleBuilderTitle").scrollIntoView({ behavior: "smooth", block: "start" });
  $("alertName").focus({ preventScroll: true });
}

async function toggleAlertRule(ruleId) {
  const rule = (state.alertData?.rules || []).find((item) => item.id === ruleId);
  if (!rule) return;
  await api(`/api/alerts/${encodeURIComponent(ruleId)}`, {
    method: "PUT",
    body: JSON.stringify({
      name: rule.name,
      enabled: !rule.enabled,
      signal: rule.signal,
      match_mode: rule.match_mode,
      conditions: rule.conditions,
      notification: rule.notification,
    }),
  });
  $("alertStatus").textContent = rule.enabled ? "Rule paused." : "Rule enabled.";
  await loadAlerts();
}

async function runAlertRule(ruleId, button) {
  const rule = (state.alertData?.rules || []).find((item) => item.id === ruleId);
  if (!rule) return;
  if (button) {
    button.disabled = true;
    button.textContent = t("Running…");
    button.closest(".saved-rule-card")?.classList.add("is-running");
  }
  $("alertStatus").textContent = `Checking “${rule.name}” now…`;
  try {
    const result = await api(`/api/alerts/${encodeURIComponent(ruleId)}/run`, { method: "POST", body: "{}" });
    renderAlerts(result.state);
    $("alertStatus").textContent = result.started ? t("Running your saved portfolio rule…") : t("This rule is already running.");
  } catch (error) {
    $("alertStatus").textContent = `Error: ${error.message}`;
  }
}

async function deleteAlertRule(ruleId) {
  const rule = (state.alertData?.rules || []).find((item) => item.id === ruleId);
  if (!rule || !window.confirm(`Remove the rule “${rule.name}”?`)) return;
  await api(`/api/alerts/${encodeURIComponent(ruleId)}`, { method: "DELETE" });
  if (state.editingAlertId === ruleId) resetAlertForm();
  $("alertStatus").textContent = "Rule removed.";
  await loadAlerts();
}

async function investigateAlertSignal(symbol) {
  setResearchSection("outlook");
  $("outlookSymbol").value = cleanSecuritySymbol(symbol);
  $("companyOutlookStatus").textContent = `Investigating ${cleanSecuritySymbol(symbol)} using company reports…`;
  $("researchOutlookPanel").scrollIntoView({ block: "start" });
  await loadCompanyOutlook();
}

function macroPercent(value, digits = 1) {
  return value === null || value === undefined ? "∅" : `${fmt(Number(value) * 100, digits)}%`;
}

function setMacroProbabilityInput(id, value) {
  const input = $(id);
  if (!input || document.activeElement === input) return;
  input.value = value === null || value === undefined ? "" : String(Number((value * 100).toFixed(4)));
}

function macroLeafNodes(result) {
  const parents = new Set(result.nodes.map((entry) => entry.parent).filter(Boolean));
  return result.nodes.filter((entry) => !parents.has(entry.id));
}

function macroMostLikelyEnd(result, direction) {
  return macroLeafNodes(result)
    .filter((entry) => entry.direction === direction)
    .sort((left, right) => right.conditional - left.conditional)[0] || null;
}

function macroScenarioFallback(result) {
  const labels = Object.fromEntries(result.nodes.map((entry) => [entry.id, entry.label]));
  return `<div class="macro-network-fallback">
    <div class="macro-network-trigger"><b>${esc(optionLabel(result.triggerLabel))}</b><span>${esc(optionLabel("Trigger P"))}: ${esc(macroPercent(result.triggerProbability))}</span></div>
    ${result.nodes.map((entry) => `<div class="macro-network-edge ${esc(entry.direction)}">
      <span>${esc(optionLabel(labels[entry.parent] || result.triggerLabel))}</span>
      <b>→ P=${esc(macroPercent(entry.probability))} →</b>
      <span>${esc(optionLabel(entry.label))} · ${esc(optionLabel("Path P"))} ${esc(macroPercent(entry.conditional))}</span>
    </div>`).join("")}
  </div>`;
}

let macroScenarioDiagramSequence = 0;

function macroMermaidText(result) {
  const clean = (value) => optionLabel(value).replace(/["<>]/g, "").replace(/\n/g, " ");
  const trigger = result.triggerProbability === null
    ? optionLabel("Set trigger priors")
    : macroPercent(result.triggerProbability);
  const lines = [
    "flowchart LR",
    `trigger["${clean(result.triggerLabel)}<br/>P(trigger) = ${clean(trigger)}"]`,
  ];
  result.nodes.forEach((entry) => {
    lines.push(`${entry.id}["${clean(entry.label)}<br/>P(path) = ${macroPercent(entry.conditional)}"]`);
    lines.push(`${entry.parent || "trigger"} -->|"P = ${macroPercent(entry.probability)}"| ${entry.id}`);
    lines.push(`class ${entry.id} ${entry.direction}`);
  });
  lines.push("classDef positive fill:#123524,stroke:#6ee787,color:#f4fff7");
  lines.push("classDef negative fill:#3b1821,stroke:#ff6b88,color:#fff4f6");
  lines.push("classDef mixed fill:#332b14,stroke:#f0d86a,color:#fffbea");
  lines.push("classDef trigger fill:#183b56,stroke:#64d2ff,color:#f4fbff");
  lines.push("class trigger trigger");
  return lines.join("\n");
}

async function renderMacroScenarioDiagram(result) {
  const diagram = $("macroScenarioDiagram");
  if (!diagram) return;
  diagram.innerHTML = macroScenarioFallback(result);
  if (!window.mermaid) return;
  try {
    window.mermaid.initialize({ startOnLoad: false, securityLevel: "strict", theme: "dark", flowchart: { htmlLabels: true } });
    macroScenarioDiagramSequence += 1;
    const sequence = macroScenarioDiagramSequence;
    const rendered = await window.mermaid.render(`macroScenarioMap${sequence}`, macroMermaidText(result));
    if (sequence !== macroScenarioDiagramSequence || state.macroScenarioSettings?.selected !== result.id) return;
    diagram.innerHTML = rendered.svg;
    rendered.bindFunctions?.(diagram);
  } catch (error) {
    appWarn("macro_scenario.diagram_fallback", { message: error?.message || "Diagram render failed" });
  }
}

function renderMacroPriorStatus() {
  const model = window.PortfolioScenarioModel;
  const settings = state.macroScenarioSettings;
  if (!model || !settings || !$("macroPriorStatus")) return;
  setMacroProbabilityInput("macroPriorIncrease", settings.priors.increase);
  setMacroProbabilityInput("macroPriorDecrease", settings.priors.decrease);
  setMacroProbabilityInput("macroPriorUnchanged", settings.priors.unchanged);
  setMacroProbabilityInput("macroLocalTrigger", settings.localTrigger);
  ["macroPriorIncrease", "macroPriorDecrease", "macroPriorUnchanged", "macroLocalTrigger"].forEach((id) => {
    $(id).title = macroProbabilityTooltip(settings.research[id === "macroLocalTrigger" ? "local" : "fed"]);
  });
  const localLabel = $("macroLocalEstimateLabel");
  const local = settings.research.local;
  localLabel.hidden = local?.method !== "ai_assumption";
  localLabel.textContent = localLabel.hidden ? "" : `${macroAssumptionLabel(local)} · ${formatDate(local.calculated_on)}`;
  const prior = model.priorStatus(settings);
  const invalidTotal = prior.complete && !prior.valid;
  ["macroPriorIncrease", "macroPriorDecrease", "macroPriorUnchanged"].forEach((id) => {
    $(id)?.setAttribute("aria-invalid", String(invalidTotal));
  });
  const outdated = model.researchExpired(settings.research.fed) || model.researchExpired(settings.research.local);
  const mismatched = settings.research.fed && settings.research.local && settings.research.fed.horizon !== settings.research.local.horizon;
  const status = outdated
    ? optionLabel("An AI estimate has expired. Research it again or enter a manual assumption.")
    : mismatched
      ? optionLabel("The Fed and Israeli shock estimates cover different decisions. Update the shock estimate to combine them.")
      : !prior.complete
    ? optionLabel("Enter all three Fed priors to calculate absolute probabilities.")
    : !prior.valid
      ? `${optionLabel("Fed priors total")} ${macroPercent(prior.total)}. ${optionLabel("They must total 100%.")}`
      : settings.localTrigger === null
        ? optionLabel("Fed priors are valid. Set the domestic-shock probability to complete the unchanged-rate scenario.")
        : optionLabel("Trigger priors are valid. Absolute probabilities are enabled.");
  $("macroPriorStatus").textContent = status;
  $("macroPriorStatus").classList.toggle("negative", invalidTotal);
  $("macroPriorStatus").classList.toggle("positive", !outdated && !mismatched && prior.valid && settings.localTrigger !== null);
}

const macroResearch = { scope: "fed", pending: false, outcomes: {}, active: "", progress: "" };
const macroCaseLabels = { low: "Low likelihood", central: "Medium likelihood", high: "High likelihood" };
const macroOutcomeLabels = {
  applied: "Published estimate applied",
  assumption: "AI what-if assumption applied",
  kept: "Your existing probability was kept.",
  no_matching_probability: "No verified probability matched this event and time window.",
  no_search_results: "The search returned no sources.",
  missing_schedule: "The next decision or release date could not be verified.",
  discovery_failed: "Public search was unavailable.",
  source_read_failed: "The source pages could not be read.",
  partial_source_read: "Some sources could not be read. The others gave no matching probability.",
  request_limit: "The research call limit was reached.",
  timeout: "The search timed out.",
  ai_unavailable: "The AI service was unavailable.",
  research_busy: "Another probability check was running.",
  edited: "Field in use or edited. Your value was kept.",
  expired: "The estimate had already expired.",
  failed: "The request failed. Try again.",
  permission: "Permission to run research is required.",
};
const retryableMacroOutcomes = new Set(["discovery_failed", "source_read_failed", "partial_source_read", "request_limit", "timeout",
  "ai_unavailable", "research_busy", "failed"]);

function macroResearchLabel(scope) {
  const model = window.PortfolioScenarioModel;
  if (scope === "all") return optionLabel("All scenarios");
  if (scope === "fed") return optionLabel("Next Fed decision");
  if (scope === "local") return optionLabel("Israeli shock if the Fed holds rates");
  return optionLabel(model.TRIGGER_MODULES.find((definition) => definition.id === scope)?.label || "Selected scenario");
}

function macroStudyPercent(value, significantDigits = 10) {
  if (typeof value !== "number" || !Number.isFinite(value)) return optionLabel("Not available");
  return value.toLocaleString(locale(), { style: "percent", maximumSignificantDigits: significantDigits });
}

function macroAssumptionLabel(estimate, selectedCase = estimate.selected_case || state.macroScenarioSettings?.aiCase || "central") {
  return [optionLabel("AI what-if assumption"), optionLabel(macroCaseLabels[selectedCase]),
    `${optionLabel("Range")} \u2066${macroStudyPercent(estimate.range.low)}–${macroStudyPercent(estimate.range.high)}\u2069`].join(" · ");
}

function macroProbabilityTooltip(estimate) {
  if (!estimate) return "";
  const method = estimate.method === "ai_assumption" ? macroAssumptionLabel(estimate) : optionLabel("Published estimate");
  return `${method} · ${optionLabel("AI estimate calculated on")} ${formatDate(estimate.calculated_on)} · ${optionLabel("Evidence date")} ${formatDate(estimate.observed_on)} · ${optionLabel("Estimate through")} ${formatDate(estimate.horizon)}`;
}

function macroBenchmarkEvidence(anchor) {
  if (!anchor) return "";
  const historical = anchor.kind === "historical_frequency";
  const label = historical ? "Historical frequency" :
    anchor.relation === "subset" ? "Odds for a narrower event" : "Odds for a related event";
  const sample = historical ? optionLabel("{events} of {periods} periods of {days} days")
    .replace("{events}", fmt(anchor.events, 0)).replace("{periods}", fmt(anchor.periods, 0))
    .replace("{days}", fmt(anchor.window_days, 0)) : "";
  return `<p><b>${esc(optionLabel(label))} · <bdi>${esc(macroStudyPercent(anchor.probability, historical ? 4 : 10))}</bdi></b>
    · ${esc(formatDate(anchor.observed_on))}${sample ? ` · ${esc(sample)} · <bdi dir="ltr">${esc(formatDate(anchor.sample_start))}–${esc(formatDate(anchor.sample_end))}</bdi>` : ""}
    <br><span dir="auto">${esc(anchor.definition || "")}</span></p>`;
}

function macroResearchEvidence(estimate, id = "") {
  const date = (label, value) => `<span>${esc(optionLabel(label))} <time datetime="${esc(value)}">${esc(formatDate(value))}</time></span>`;
  const sources = Array.isArray(estimate.evidence) ? estimate.evidence : [];
  const links = sources.map(({ url, quote, observation_quote, observed_on }) => {
    try {
      const source = new URL(url);
      if (source.protocol !== "https:") return "";
      return `<li><a href="${esc(source.href)}" target="_blank" rel="noopener noreferrer">${esc(source.hostname)}</a>${observed_on ? ` · ${date("Evidence date", observed_on)}` : ""}${[observation_quote, quote].filter(Boolean).map(text => `<p dir="auto">${esc(text)}</p>`).join("")}</li>`;
    } catch {
      return "";
    }
  }).join("");
  const methods = {
    fed_futures: "Market-implied Fed probabilities grouped from the futures distribution.",
    cpi_market_trade: "Market-implied estimate from the latest verified Yes trade on the matching CPI contract.",
    boi_market_prices: "Market-implied estimate from the sum of the two rate-cut contract prices.",
    published_probability: "Published probability matched to this scenario and horizon.",
    ai_assumption: "AI what-if assumption",
  };
  const expired = window.PortfolioScenarioModel.researchExpired(estimate);
  return `<details class="macro-research-evidence"${id ? ` id="${esc(id)}"` : ""}>
    <summary>${estimate.method === "ai_assumption" ? esc(macroAssumptionLabel(estimate)) + " · " : ""}${date("AI estimate calculated on", estimate.calculated_on)}</summary>
    <div class="macro-research-dates">${date("Evidence date", estimate.observed_on)}${date("Estimate through", estimate.horizon)}</div>
    ${estimate.method === "ai_assumption" ? `<div class="macro-research-dates">${Object.entries(macroCaseLabels).map(([key, label]) =>
      `<span>${esc(optionLabel(label))} <bdi>${esc(macroStudyPercent(window.PortfolioScenarioModel.assumptionValue(estimate, key)))}</bdi></span>`).join("")}</div>${macroBenchmarkEvidence(estimate.anchor)}<p dir="auto">${esc(estimate.rationale)}</p>
      <p><b>${esc(optionLabel("Uncertainty"))}</b> · <span dir="auto">${esc(estimate.limitation)}</span></p>` :
      `<p>${esc(optionLabel(methods[estimate.method] || methods.published_probability))}</p>`}
    ${expired ? `<p>${esc(optionLabel("An AI estimate has expired. Research it again or enter a manual assumption."))}</p>` : ""}
    ${links ? `<ul>${links}</ul>` : ""}
  </details>`;
}

function renderMacroResearch() {
  const model = window.PortfolioScenarioModel;
  const select = $("macroResearchScope");
  if (!model || !select) return;
  const groups = model.TRIGGER_MODULES.reduce((result, definition) => {
    (result[definition.category] ||= []).push(definition);
    return result;
  }, {});
  const option = (scope) => `<option value="${esc(scope)}">${esc(macroResearchLabel(scope))}</option>`;
  const options = option("all") + option("fed") + option("local") + Object.entries(groups).map(([category, definitions]) =>
    `<optgroup label="${esc(optionLabel(category))}">${definitions.map(({ id }) => option(id)).join("")}</optgroup>`).join("");
  if (select.dataset.language !== state.language || !select.options.length) {
    select.innerHTML = options;
    select.dataset.language = state.language;
  }
  select.value = macroResearch.scope;
  select.disabled = macroResearch.pending || !canWrite();
  const button = $("runMacroProbabilityResearch");
  button.disabled = macroResearch.pending || !canWrite();
  const rows = Object.entries(macroResearch.outcomes);
  const published = rows.filter(([, outcome]) => outcome === "applied").length;
  const assumed = rows.filter(([, outcome]) => outcome === "assumption").length;
  const progress = macroResearch.pending && macroResearch.active
    ? `${optionLabel("Researching scenario")} ${macroResearch.progress}: ${macroResearchLabel(macroResearch.active)}`
    : rows.length ? optionLabel("Checked {total} · Published estimates applied {published} · AI assumptions applied {assumed}")
      .replace("{total}", fmt(rows.length, 0)).replace("{published}", fmt(published, 0)).replace("{assumed}", fmt(assumed, 0)) : "";
  $("macroResearchStatus").textContent = canWrite() ? progress : optionLabel("AI probability research requires Admin or Operator access.");
  $("macroResearchReport").hidden = !canWrite() || !rows.length;
  $("macroResearchOutcomes").innerHTML = rows.map(([key, outcome]) =>
    `<li><b>${esc(macroResearchLabel(key))}</b> · ${esc(optionLabel(macroOutcomeLabels[outcome]))}</li>`).join("");
  $("retryMacroResearch").hidden = !canWrite() || !rows.some(([, outcome]) => retryableMacroOutcomes.has(outcome));
  $("retryMacroResearch").disabled = macroResearch.pending;
}

function macroResearchScopeIsEditing(scope) {
  const input = document.activeElement;
  if (scope === "fed") return ["macroPriorIncrease", "macroPriorDecrease", "macroPriorUnchanged"].includes(input?.id);
  if (scope === "local") return input?.id === "macroLocalTrigger";
  return input?.dataset?.macroTriggerPrior === scope;
}

async function runMacroProbabilityResearch(retry = false) {
  if (!canWrite() || macroResearch.pending) return;
  const scope = macroResearch.scope;
  const scopes = retry ? Object.keys(macroResearch.outcomes).filter((key) => retryableMacroOutcomes.has(macroResearch.outcomes[key]))
    : scope === "all" ? ["fed", "local", ...window.PortfolioScenarioModel.TRIGGER_MODULES.map(({ id }) => id)] : [scope];
  if (!scopes.length) return;
  const user = currentUser()?.id;
  const request = new AbortController();
  macroResearch.request = request;
  macroResearch.pending = true;
  if (!retry) macroResearch.outcomes = {};
  const snapshot = (key) => {
    const settings = state.macroScenarioSettings;
    const evidence = settings.research[key];
    if (evidence?.method === "ai_assumption") return JSON.stringify(evidence);
    return JSON.stringify(key === "fed" ? settings.priors : key === "local" ? settings.localTrigger : settings.triggerPriors[key]);
  };
  const originals = Object.fromEntries(scopes.map((key) => [key, snapshot(key)]));
  try {
    for (const [index, key] of scopes.entries()) {
      if (macroResearch.request !== request || currentUser()?.id !== user || !canWrite()) return;
      macroResearch.active = key;
      macroResearch.progress = `${index + 1}/${scopes.length}`;
      renderMacroResearch();
      try {
        const params = new URLSearchParams({ scope: key, language: state.language === "he" ? "he" : "en" });
        const estimate = await api(`/api/market-research/macro-probability?${params}`, { method: "POST", signal: request.signal });
        if (macroResearch.request !== request || currentUser()?.id !== user || !canWrite()) return;
        let outcome;
        if (estimate.status === "insufficient_evidence" || estimate.status === "search_unavailable") {
          const fallback = estimate.status === "search_unavailable" ? "discovery_failed" : "no_matching_probability";
          outcome = Object.hasOwn(macroOutcomeLabels, estimate.reason) ? estimate.reason : fallback;
        } else if (estimate.status !== "estimated" || estimate.scope !== key) {
          outcome = "failed";
        } else if (window.PortfolioScenarioModel.researchExpired(estimate)) {
          outcome = "expired";
        } else if (macroResearchScopeIsEditing(key) || snapshot(key) !== originals[key]) {
          outcome = "edited";
        } else {
          const settings = state.macroScenarioSettings;
          const prior = key === "local" ? settings.localTrigger : settings.triggerPriors[key];
          const existing = settings.research[key];
          if (estimate.method === "ai_assumption" && prior != null &&
              (!existing || (existing.method !== "ai_assumption" && !window.PortfolioScenarioModel.researchExpired(existing)))) {
            outcome = "kept";
          } else {
            applyMacroProbabilityResearch(estimate);
            outcome = estimate.method === "ai_assumption" ? "assumption" : "applied";
          }
        }
        macroResearch.outcomes[key] = outcome;
      } catch (error) {
        if (macroResearch.request !== request || currentUser()?.id !== user || !canWrite()) return;
        macroResearch.outcomes[key] = error.code === "ai_unavailable" ? "ai_unavailable"
          : error.status === 409 ? "research_busy" : error.status === 403 ? "permission" : "failed";
      }
    }
  } finally {
    if (macroResearch.request === request) {
      macroResearch.request = null;
      macroResearch.pending = false;
      renderMacroResearch();
    }
  }
}

function clearMacroResearch() {
  macroResearch.request?.abort();
  Object.assign(macroResearch, { request: null, scope: "fed", pending: false, outcomes: {}, active: "", progress: "" });
}

function applyMacroProbabilityResearch(estimate) {
  const settings = state.macroScenarioSettings;
  if (!canWrite() || !estimate || !settings || window.PortfolioScenarioModel.researchExpired(estimate)) return;
  const probability = estimate.method === "ai_assumption"
    ? window.PortfolioScenarioModel.assumptionValue(estimate, settings.aiCase) : estimate.probabilities[estimate.scope];
  if (estimate.scope === "fed") {
    Object.assign(settings.priors, estimate.probabilities);
  } else if (estimate.scope === "local") {
    settings.localTrigger = probability;
  } else {
    settings.triggerPriors[estimate.scope] = probability;
  }
  settings.research[estimate.scope] = estimate;
  saveMacroScenarioSettings();
  renderMacroScenario();
}

function renderMacroScenarioOverview(result) {
  const model = window.PortfolioScenarioModel;
  const settings = state.macroScenarioSettings;
  if (!model || !settings) return;
  const focused = document.activeElement?.dataset.macroScenario;
  $("macroScenarioTabs").innerHTML = model.SCENARIOS.map((definition) => {
    const active = definition.id === result.id;
    return `<button class="macro-scenario-tab ${active ? "active" : ""}" type="button" role="tab" aria-selected="${String(active)}" data-macro-scenario="${esc(definition.id)}">
      <b>${esc(optionLabel(definition.label))}</b>
    </button>`;
  }).join("");
  if (focused) $("macroScenarioTabs").querySelector(`[data-macro-scenario="${CSS.escape(focused)}"]`)?.focus({ preventScroll: true });
  const probability = (label, value) => `<div><span>${esc(optionLabel(label))}</span><bdi dir="auto">${esc(value === null ? optionLabel("Not available") : macroPercent(value))}</bdi></div>`;
  const evidence = result.kind === "independent" ? settings.research[result.id] : null;
  $("macroScenarioOverview").innerHTML = `<article class="macro-overview-card ${esc(result.id)}">
    <div><h3>${esc(optionLabel(result.label))}</h3><p>${esc(optionLabel(result.triggerLabel))}</p></div>
    <div class="macro-overview-probabilities">
      ${probability("Trigger probability", result.triggerProbability)}
      ${probability("If the event occurs", result.headline.conditional)}
      ${probability("Including event chance", result.headline.absolute)}
    </div>
    <p>${esc(optionLabel("Modeled outcome"))} · ${esc(optionLabel(result.headline.label))}</p>
    ${evidence ? macroResearchEvidence(evidence) : ""}
  </article>`;
}

function macroFieldEstimateLabel(estimate) {
  const label = estimate.method === "ai_assumption" ? macroAssumptionLabel(estimate) : optionLabel("Published estimate");
  return `${label} · ${formatDate(estimate.calculated_on)}`;
}

function renderMacroTriggerLibrary() {
  const model = window.PortfolioScenarioModel;
  const settings = state.macroScenarioSettings;
  const library = $("macroTriggerLibrary");
  if (!model || !settings || !library) return;
  const focused = library.contains(document.activeElement) ? document.activeElement : null;
  if (focused?.dataset.macroTriggerPrior) {
    library.querySelectorAll("[data-macro-trigger-prior]").forEach((input) => {
      const scope = input.dataset.macroTriggerPrior;
      if (input !== focused) {
        const prior = settings.triggerPriors[scope];
        input.value = prior === null ? "" : String(Number((prior * 100).toFixed(4)));
      }
      const estimate = settings.research[scope];
      input.title = macroProbabilityTooltip(estimate);
      const note = input.closest?.("label")?.querySelector("small");
      if (note) {
        note.hidden = !estimate;
        note.textContent = estimate ? macroFieldEstimateLabel(estimate) : "";
      }
    });
    return;
  }
  const groups = model.TRIGGER_MODULES.reduce((result, definition) => {
    (result[definition.category] ||= []).push(definition);
    return result;
  }, {});
  library.innerHTML = Object.entries(groups).map(([category, definitions]) => {
    const categoryId = `macro-trigger-${category.replace(/[^a-z0-9]+/gi, "-").toLowerCase()}`;
    return `<section class="macro-trigger-group" aria-labelledby="${esc(categoryId)}">
      <h4 id="${esc(categoryId)}">${esc(optionLabel(category))}</h4>
      <div class="macro-trigger-grid">
        ${definitions.map((definition) => {
          const selected = settings.selected === definition.id;
          const prior = settings.triggerPriors[definition.id];
          return `<article class="macro-trigger-card${selected ? " active" : ""}">
            <button type="button" data-macro-scenario="${esc(definition.id)}" aria-pressed="${String(selected)}">
              <b>${esc(optionLabel(definition.label))}</b>
              <small>${esc(optionLabel(definition.triggerLabel))}</small>
            </button>
            <label><span>${esc(optionLabel("Trigger P"))}</span><span class="probability-input compact"><input type="number" min="0" max="100" step="0.1" inputmode="decimal" value="${prior === null ? "" : esc(Number((prior * 100).toFixed(4)))}" data-macro-trigger-prior="${esc(definition.id)}" title="${esc(macroProbabilityTooltip(settings.research[definition.id]))}" aria-label="${esc(`${optionLabel("Trigger probability")}: ${optionLabel(definition.label)}`)}" placeholder="${esc(optionLabel("Set prior"))}" /><b>%</b></span><small${settings.research[definition.id] ? "" : " hidden"}>${settings.research[definition.id] ? esc(macroFieldEstimateLabel(settings.research[definition.id])) : ""}</small></label>
          </article>`;
        }).join("")}
      </div>
    </section>`;
  }).join("");
  if (focused?.dataset.macroScenario) {
    library.querySelector(`[data-macro-scenario="${CSS.escape(focused.dataset.macroScenario)}"]`)?.focus({ preventScroll: true });
  } else if (focused?.dataset.macroTriggerPrior) {
    const input = library.querySelector(`[data-macro-trigger-prior="${CSS.escape(focused.dataset.macroTriggerPrior)}"]`);
    if (input) {
      input.focus({ preventScroll: true });
    }
  }
}

function macroImpactLabel(entry) {
  const prefix = entry.direction === "positive" ? "+" : entry.direction === "negative" ? "−" : "±";
  return `${prefix}${macroPercent(entry.impactMagnitude)}`;
}

function renderMacroScenarioRows(result) {
  const labels = Object.fromEntries(result.nodes.map((entry) => [entry.id, entry.label]));
  $("macroScenarioRows").innerHTML = result.nodes.map((entry) => `
    <tr>
      <td data-label="Group"><b>${esc(optionLabel(entry.group))}</b><small class="macro-source ${esc(entry.source)}">${esc(optionLabel(entry.source === "provided" ? "Provided probability" : "Editable assumption"))}</small></td>
      <td data-label="Outcome node"><div class="macro-node-label">${esc(optionLabel(entry.label))}</div><div class="macro-node-meta"><label class="macro-impact-input"><span>${esc(optionLabel("Impact"))}</span><input type="number" min="0" max="100" step="0.1" inputmode="decimal" value="${esc(Number((entry.impactMagnitude * 100).toFixed(4)))}" data-macro-impact="${esc(entry.id)}" aria-label="${esc(`${optionLabel("Impact assumption")}: ${optionLabel(entry.label)}`)}" /><b>%</b></label><span>${esc(optionLabel("Horizon"))} ${esc(optionLabel(entry.horizon))}</span><span>${esc(optionLabel("Lag"))} ${esc(optionLabel(entry.lag))}</span><span>${esc(optionLabel("Persistence"))} ${esc(optionLabel(entry.persistence))}</span><span>${esc(optionLabel("Confidence"))} ${esc(optionLabel(entry.confidence))}</span><span>${esc(optionLabel("Correlation"))} ${esc(optionLabel(entry.correlation))}</span><span>${esc(optionLabel("Assumption date"))} ${esc(entry.asOf)}</span></div></td>
      <td data-label="Direction"><span class="macro-direction ${esc(entry.direction)}">${esc(optionLabel(entry.direction))}</span></td>
      <td data-label="Prior event">${esc(optionLabel(labels[entry.parent] || result.triggerLabel))}</td>
      <td data-label="Conditional P"><label class="probability-input compact"><span class="sr-only">${esc(optionLabel("Conditional probability"))}: ${esc(optionLabel(entry.label))}</span><input type="number" min="0" max="100" step="0.1" inputmode="decimal" value="${esc(Number((entry.probability * 100).toFixed(4)))}" data-macro-node="${esc(entry.id)}" /><b>%</b></label></td>
      <td data-label="Path P"><b>${esc(macroPercent(entry.conditional))}</b></td>
      <td data-label="Absolute P">${entry.absolute === null ? `<span class="muted-inline">${esc(optionLabel("Set trigger priors"))}</span>` : `<b>${esc(macroPercent(entry.absolute))}</b>`}</td>
    </tr>`).join("");
}

function renderMacroPortfolioImpact(result) {
  const panel = $("macroPortfolioImpact");
  if (!panel) return;
  if (!state.portfolioReady) {
    panel.innerHTML = `<div class="macro-panel-head"><div><h3 id="macroPortfolioImpactTitle">${esc(optionLabel("Portfolio exposure"))}</h3><p>${esc(optionLabel("Portfolio holdings are still loading."))}</p></div></div>`;
    return;
  }
  const allItems = state.items || [];
  const positions = allItems.flatMap((item) => {
    const holding = item.holding;
    if (!holding || holding.market_value === null || holding.market_value === undefined || holding.market_value === "") return [];
    const currency = holding.currency || state.baseCurrency;
    const forward = Number(state.fxRates[`${currency}/${state.baseCurrency}`]);
    const reverse = Number(state.fxRates[`${state.baseCurrency}/${currency}`]);
    const rate = currency === state.baseCurrency ? 1 : forward > 0 && Number.isFinite(forward)
      ? forward : reverse > 0 && Number.isFinite(reverse) ? 1 / reverse : null;
    const value = Number(holding.market_value);
    return rate !== null && Number.isFinite(value) ? [{ item, value: value * rate }] : [];
  });
  const totalPortfolioValue = sum(positions.map(({ value }) => Math.abs(value)));
  const excluded = allItems.length - positions.length;
  const exposures = macroLeafNodes(result)
    .map((entry) => window.PortfolioScenarioModel.portfolioExposure(entry, totalPortfolioValue, positions))
    .filter((item) => item.exposedValue > 0)
    .sort((left, right) => right.exposedValue - left.exposedValue)
    .slice(0, 12);
  const probabilityContext = optionLabel(exposures.some((item) => item.probabilityBasis === "Conditional")
    ? "Assuming this event occurs: {trigger}. Each percentage is the chance of reaching the row's outcome along its modeled path."
    : "Selected event: {trigger}. Each percentage includes both the event's chance and the chance of reaching the row's outcome along its modeled path.")
    .replace("{trigger}", optionLabel(result.triggerLabel || result.label));
  const rows = exposures.map((item) => {
    const symbols = item.holdings.map((holding) => holding.holding?.symbol).filter(Boolean).join(", ");
    const estimate = item.entry.direction === "mixed"
      ? `<span class="muted-inline">${esc(optionLabel("Direction not quantified"))}</span>`
      : `<b class="${item.estimatedImpact > 0 ? "positive" : item.estimatedImpact < 0 ? "negative" : ""}">${esc(signedMoney(item.estimatedImpact, state.baseCurrency))}</b>`;
    return `<tr>
      <td data-label="Outcome"><b>${esc(optionLabel(item.entry.label))}</b><small title="${esc(symbols)}">${esc(fmt(item.holdings.length, 0))} ${esc(optionLabel("matching holdings"))}</small></td>
      <td data-label="Exposed value">${esc(money(item.exposedValue, state.baseCurrency))}</td>
      <td data-label="Portfolio share">${esc(macroPercent(item.exposurePercent))}</td>
      <td data-label="Outcome chance"><span class="macro-probability-value"><b><bdi dir="ltr">${esc(macroPercent(item.probability))}</bdi></b><small>${esc(optionLabel(item.probabilityBasis === "Conditional" ? "If the event occurs" : "Including event chance"))}</small></span></td>
      <td data-label="Impact assumption">${esc(macroImpactLabel(item.entry))}</td>
      <td data-label="Probability-weighted impact">${estimate}</td>
    </tr>`;
  }).join("");
  panel.innerHTML = `
    <div class="macro-panel-head"><div><h3 id="macroPortfolioImpactTitle">${esc(optionLabel("Portfolio exposure"))}</h3><p>${esc(optionLabel("Exposure shows gross position value. Estimated impact equals probability × signed impact assumption × net position value."))}</p></div><div class="macro-portfolio-total"><span>${esc(optionLabel("Portfolio value analyzed"))}</span><b>${esc(money(totalPortfolioValue, state.baseCurrency))}</b></div></div>
    ${excluded ? `<p class="macro-exposure-note">${esc(optionLabel("Positions excluded for missing value or exchange rate: {count}").replace("{count}", fmt(excluded, 0)))}</p>` : ""}
    ${rows ? `<p id="macroProbabilityContext" class="macro-probability-context">${esc(probabilityContext)}</p><div class="table-wrap"><table class="macro-exposure-table" aria-describedby="macroProbabilityContext"><thead><tr><th>${esc(optionLabel("Outcome"))}</th><th>${esc(optionLabel("Exposed value"))}</th><th>${esc(optionLabel("Portfolio share"))}</th><th>${esc(optionLabel("Outcome chance"))}</th><th>${esc(optionLabel("Impact assumption"))}</th><th>${esc(optionLabel("Probability-weighted impact"))}</th></tr></thead><tbody>${rows}</tbody></table></div>` : `<div class="empty">${esc(optionLabel("No holdings matched this workflow's terminal exposure tags."))}</div>`}
    <p class="macro-exposure-note">${esc(optionLabel("Do not add these rows together: outcomes can overlap, share holdings, and be correlated. Matching uses available holding country, sector, industry, currency, asset class, symbol, and name metadata."))}</p>`;
}

function renderMacroMathSummary(result) {
  const model = window.PortfolioScenarioModel;
  const path = model.pathTo(result.id, result.coreEnd, state.macroScenarioSettings);
  const equation = path.map((entry) => entry.probability.toFixed(2)).join(" × ");
  const best = macroMostLikelyEnd(result, "positive");
  const worst = macroMostLikelyEnd(result, "negative");
  const absolute = result.headline?.absolute === null
    ? optionLabel("Set trigger priors to calculate the unconditional end-state probability.")
    : `P(${optionLabel(result.headline.label)}) = ${macroPercent(result.triggerProbability)} × ${macroPercent(result.headline.conditional)} = ${macroPercent(result.headline.absolute)}`;
  $("macroMathSummary").innerHTML = `
    <p class="section-note">${esc(optionLabel("Multiplication follows the selected parent chain; sibling outcomes are not multiplied together."))}</p>
    <div class="macro-equation" dir="ltr">P(${esc(optionLabel(result.headline?.label || result.label))} | ${esc(optionLabel(result.triggerLabel))}) = ${esc(equation)} = <b>${esc(macroPercent(result.headline?.conditional))}</b></div>
    <div class="macro-equation" dir="ltr">${esc(absolute)}</div>
    <div class="macro-end-states">
      <div class="negative"><span>${esc(optionLabel("Most likely adverse leaf"))}</span><b>${esc(worst ? optionLabel(worst.label) : optionLabel("Not available"))}</b><em>${esc(macroPercent(worst?.conditional))}</em></div>
      <div class="positive"><span>${esc(optionLabel("Most likely favorable leaf"))}</span><b>${esc(best ? optionLabel(best.label) : optionLabel("Not available"))}</b><em>${esc(macroPercent(best?.conditional))}</em></div>
    </div>`;
}

function renderMacroScenario() {
  const model = window.PortfolioScenarioModel;
  if (!model || !$("macroScenarioModal")) return;
  state.macroScenarioSettings = model.normalizeSettings(state.macroScenarioSettings || {});
  const settings = state.macroScenarioSettings;
  $("macroAiCase").value = settings.aiCase;
  renderMacroPriorStatus();
  $("macroFedEvidence").innerHTML = ["fed", "local"].filter((scope) => settings.research[scope]).map((scope) =>
    `<div><b>${esc(macroResearchLabel(scope))}</b>${macroResearchEvidence(settings.research[scope])}</div>`).join("");
  const result = model.calculateScenario(settings.selected, settings);
  renderMacroResearch();
  renderMacroAlertApprovals();
  renderMacroScenarioOverview(result);
  renderMacroTriggerLibrary();
  renderMacroScenarioRows(result);
  renderMacroPortfolioImpact(result);
  renderMacroMathSummary(result);
  if ($("macroNetworkDetails").open) renderMacroScenarioDiagram(result);
}

function updateMacroScenarioProbability(target) {
  const settings = state.macroScenarioSettings;
  if (!settings) return;
  const priorIds = {
    macroPriorIncrease: "increase",
    macroPriorDecrease: "decrease",
    macroPriorUnchanged: "unchanged",
  };
  const raw = String(target.value || "").trim();
  const percent = raw === "" ? null : Number(raw);
  const value = percent === null ? null : percent / 100;
  if (percent !== null && (!Number.isFinite(percent) || percent < 0 || percent > 100)) {
    target.setAttribute("aria-invalid", "true");
    $("macroPriorStatus").textContent = optionLabel("Probability must be between 0% and 100%.");
    return;
  }
  target.removeAttribute("aria-invalid");
  if (priorIds[target.id]) {
    settings.priors[priorIds[target.id]] = value;
    delete settings.research.fed;
  } else if (target.id === "macroLocalTrigger") {
    settings.localTrigger = value;
    delete settings.research.local;
  } else if (target.dataset.macroTriggerPrior) {
    settings.triggerPriors[target.dataset.macroTriggerPrior] = value;
    delete settings.research[target.dataset.macroTriggerPrior];
  }
  else if (target.dataset.macroImpact) {
    if (value === null) delete settings.impactOverrides[target.dataset.macroImpact];
    else settings.impactOverrides[target.dataset.macroImpact] = value;
  }
  else if (target.dataset.macroNode) {
    if (value === null) delete settings.overrides[target.dataset.macroNode];
    else settings.overrides[target.dataset.macroNode] = value;
  }
  saveMacroScenarioSettings();
  renderMacroScenario();
}

function resetMacroScenario() {
  if (!window.confirm(optionLabel("Reset all trigger priors and conditional probabilities to their defaults?"))) return;
  clearMacroResearch();
  state.macroScenarioSettings = window.PortfolioScenarioModel.defaultSettings();
  saveMacroScenarioSettings();
  renderMacroScenario();
  $("macroPriorStatus").textContent = optionLabel("Scenario assumptions reset.");
}

async function runAlerts() {
  state.alertConditions = readAlertConditions();
  $("runAlerts").disabled = true;
  $("alertStatus").textContent = "Checking portfolio stocks against the enabled rules…";
  try {
    const result = await api("/api/alerts/run", { method: "POST", body: "{}" });
    renderAlerts(result.state);
    const latestRun = result.state?.runs?.[0];
    $("alertStatus").textContent = latestRun?.status === "failed" ? latestRun.error || "Rule check failed." : "Rule check finished.";
  } catch (error) {
    $("alertStatus").textContent = `Error: ${error.message}`;
  } finally {
    $("runAlerts").disabled = false;
  }
}

function optionalMarketNumber(id, multiplier = 1) {
  const raw = valueOf(id);
  if (raw === "") return "";
  const number = Number(raw);
  return Number.isFinite(number) ? number * multiplier : "";
}

function marketCriteria() {
  return {
    query: valueOf("marketQuery"),
    exchange: valueOf("marketExchange"),
    sector: valueOf("marketSector"),
    industry: valueOf("marketIndustry"),
    country: valueOf("marketCountry"),
    priceMoreThan: optionalMarketNumber("marketPriceMin"),
    priceLowerThan: optionalMarketNumber("marketPriceMax"),
    marketCapMoreThan: optionalMarketNumber("marketCapMinMillions", 1_000_000),
    marketCapLowerThan: optionalMarketNumber("marketCapMaxMillions", 1_000_000),
    dividendYieldMoreThan: optionalMarketNumber("marketDividendYieldMin"),
    dividendYieldLowerThan: optionalMarketNumber("marketDividendYieldMax"),
    annualNetIncomeMoreThan: optionalMarketNumber("marketAnnualProfitMinMillions", 1_000_000),
    profitMarketCapMoreThan: optionalMarketNumber("marketProfitCapMin"),
    profitMarketCapLowerThan: optionalMarketNumber("marketProfitCapMax"),
    priceEarningsLowerThan: optionalMarketNumber("marketPeMax"),
    revenueGrowthMoreThan: optionalMarketNumber("marketRevenueGrowthMin"),
    netIncomeGrowthMoreThan: optionalMarketNumber("marketProfitGrowthMin"),
    netMarginMoreThan: optionalMarketNumber("marketNetMarginMin"),
    freeCashFlowMoreThan: optionalMarketNumber("marketFcfMinMillions", 1_000_000),
    freeCashFlowYieldMoreThan: optionalMarketNumber("marketFcfYieldMin"),
    debtRevenueLowerThan: optionalMarketNumber("marketDebtRevenueMax"),
    currentRatioMoreThan: optionalMarketNumber("marketCurrentRatioMin"),
    betaLowerThan: optionalMarketNumber("marketBetaMax"),
    volumeMoreThan: optionalMarketNumber("marketVolumeMin"),
    includeMissing: $("marketIncludeMissing").checked,
    sortBy: valueOf("marketSortBy") || "market_cap:desc",
    limit: Number(valueOf("marketResultLimit") || 25),
  };
}

function validateMarketRange(criteria, minimumKey, maximumKey, label) {
  const minimum = Number(criteria[minimumKey]);
  const maximum = Number(criteria[maximumKey]);
  if (criteria[minimumKey] !== "" && criteria[maximumKey] !== "" && minimum > maximum) {
    throw new Error(`${label} minimum cannot exceed maximum`);
  }
}

function marketMetricPercent(value, digits = 1) {
  return value === null || value === undefined ? "∅" : `${fmt(value, digits)}%`;
}

function marketMetricAmount(value, currency = "USD") {
  return value === null || value === undefined ? "∅" : `${esc(currency || "USD")} ${esc(compactNumber(value))}`;
}

function marketValueClass(value) {
  if (value === null || value === undefined) return "";
  return Number(value) >= 0 ? "positive" : "negative";
}

function resetMarketScreener() {
  [
    "marketQuery", "marketSector", "marketIndustry", "marketCountry", "marketPriceMin", "marketPriceMax",
    "marketCapMinMillions", "marketCapMaxMillions", "marketDividendYieldMin", "marketDividendYieldMax",
    "marketAnnualProfitMinMillions", "marketProfitCapMin", "marketProfitCapMax", "marketPeMax",
    "marketRevenueGrowthMin", "marketProfitGrowthMin", "marketNetMarginMin", "marketFcfMinMillions",
    "marketFcfYieldMin", "marketDebtRevenueMax", "marketCurrentRatioMin", "marketBetaMax", "marketVolumeMin",
  ].forEach((id) => { $(id).value = ""; });
  $("marketExchange").value = "";
  $("marketSortBy").value = "market_cap:desc";
  $("marketResultLimit").value = "25";
  $("marketIncludeMissing").checked = false;
  $("marketStatus").textContent = "Filters reset";
  $("marketFilterSummary").textContent = "";
  $("marketRows").innerHTML = "";
}

async function runMarketScreener() {
  const criteria = marketCriteria();
  validateMarketRange(criteria, "priceMoreThan", "priceLowerThan", "Price");
  validateMarketRange(criteria, "marketCapMoreThan", "marketCapLowerThan", "Market cap");
  validateMarketRange(criteria, "dividendYieldMoreThan", "dividendYieldLowerThan", "Dividend yield");
  validateMarketRange(criteria, "profitMarketCapMoreThan", "profitMarketCapLowerThan", "Profit / market cap");
  $("marketStatus").textContent = "Searching market and annual statements…";
  $("marketFilterSummary").textContent = "";
  const data = await api("/api/market/screener", { method: "POST", body: JSON.stringify(criteria) });
  const meta = data.meta || {};
  const provider = providerStatusHint(data.status || {});
  const reportText = meta.latest_annual_reports ? ` · ${meta.financial_rows || 0}/${meta.enriched || 0} annual reports available` : "";
  $("marketStatus").textContent = `${data.count} symbols${reportText}${provider ? ` · ${provider}` : ""}`;
  const activeFilters = meta.filters_applied || [];
  $("marketFilterSummary").textContent = activeFilters.length
    ? `Applied: ${activeFilters.join(", ")}${meta.include_missing ? " · missing values included" : " · rows missing filtered values excluded"}`
    : "No financial thresholds applied";
  $("marketRows").innerHTML = data.items.length ? data.items.map((item) => `
    <tr>
      <td><div class="symbol">${esc(item.symbol)}</div><div class="sub">${esc(item.exchange || "Unknown exchange")}</div></td>
      <td>${esc(item.name || "Unknown company")}<div class="sub">${esc([item.sector ? industryDisplayLabel(item.sector) : "", item.industry ? industryDisplayLabel(item.industry) : "", item.country ? countryDisplayLabel(item.country) : ""].filter(Boolean).join(" · ") || "Classification unavailable")}</div></td>
      <td>${item.price === null || item.price === undefined ? "∅" : money(item.price, item.currency || "USD", 2)}</td>
      <td>${marketMetricAmount(item.market_cap, item.currency)}</td>
      <td>${marketMetricPercent(item.dividend_yield_percent, 2)}<div class="sub">${item.annual_dividend === null || item.annual_dividend === undefined ? "" : `${money(item.annual_dividend, item.currency || "USD", 3)} / share`}</div></td>
      <td class="${marketValueClass(item.annual_net_income)}">${marketMetricAmount(item.annual_net_income, item.currency)}<div class="sub">${item.fiscal_year || "Year unavailable"}</div></td>
      <td>${marketMetricPercent(item.profit_market_cap_percent, 2)}</td>
      <td class="${marketValueClass(item.revenue_growth_percent)}">${marketMetricPercent(item.revenue_growth_percent)}</td>
      <td class="${marketValueClass(item.net_income_growth_percent)}">${marketMetricPercent(item.net_income_growth_percent)}</td>
      <td>${marketMetricPercent(item.net_margin_percent)}</td>
      <td class="${marketValueClass(item.free_cash_flow)}">${marketMetricAmount(item.free_cash_flow, item.currency)}<div class="sub">Yield ${marketMetricPercent(item.free_cash_flow_yield_percent)}</div></td>
      <td>${item.price_earnings_ratio === null || item.price_earnings_ratio === undefined ? "∅" : fmt(item.price_earnings_ratio, 1)}</td>
      <td>${item.beta === null || item.beta === undefined ? "∅" : fmt(item.beta, 2)}</td>
      <td><button class="secondary compact-button" type="button" data-open-market-report="${esc(item.symbol)}">Report</button></td>
    </tr>
  `).join("") : '<tr><td colspan="14" class="empty-cell">No companies match these filters, or the required provider data is unavailable.</td></tr>';
}

async function loadCacheStatus() {
  const settings = await api("/api/settings");
  const data = settings.cache || {};
  const backup = settings.backup || {};
  state.apiAccess = settings.integration_access?.rest || settings.api_access || { mode: "disabled", active_tokens: 0, token_ttl_seconds: 28800 };
  state.mcpAccess = settings.integration_access?.mcp || settings.mcp_access || { mode: "disabled", active_tokens: 0, token_ttl_seconds: 28800 };
  state.backupSettings = {
    ...backup,
    schedule_config: normalizeBackupScheduleConfig(backup.schedule_config),
    missed_policy: backup.missed_policy === "run" ? "run" : "wait",
  };
  $("tableMaPeriod").value = state.tableMaPeriod || "30";
  $("backupEnabled").value = String(backup.enabled !== false);
  $("backupTimezone").value = backup.timezone || "";
  $("backupKeep").value = backup.keep || 100;
  updateBackupScheduleSummary();
  syncBackupEnabledControls();
  $("cacheStatus").innerHTML = [
    ["Cache file", data.path],
    ["API response entries", data.entries],
    ["Cached daily prices", data.price_entries ?? 0],
    ["Saved security snapshots", data.security_snapshots ?? 0],
    ["Securities with saved history", data.security_symbols ?? 0],
    ["Cached company logos", data.company_logos ?? 0],
    ["Blank logo records", data.missing_company_logos ?? 0],
    ["Current size", `${data.size_mb} MB`],
    ["Max size", `${data.max_mb} MB`],
    ["TTL", `${data.ttl_hours} hours`],
  ].map(([label, value]) => `<div class="setting-row"><span>${esc(label)}</span><b>${esc(value)}</b></div>`).join("");
  const backupRows = [
    ["Backup directory", backup.directory || ""],
    ["Backup contents", backup.backup_type === "full" ? "Full application state · sensitive" : "Portfolio data only"],
    ["Schedule", backup.enabled === false ? "Disabled" : backupScheduleSummary(backup.schedule_config)],
    ["Next run", backup.next_run ? formatBackupDateTime(backup.next_run) : "Disabled"],
    ["Latest backup", backup.latest?.filename || "None"],
    ["Backup files", backup.backup_count ?? (backup.backups || []).length],
  ].map(([label, value]) => `<div class="setting-row"><span>${esc(label)}</span><b>${esc(value)}</b></div>`).join("");
  const backupFiles = (backup.backups || []).map((file) => `
    <div class="setting-row backup-file-row">
      <span class="backup-file-summary">
        <bdi class="backup-file-name" dir="ltr">${esc(file.filename)}</bdi>
        <span class="backup-file-separator" aria-hidden="true">·</span>
        <small>${esc(optionLabel(file.type === "full" ? "Full backup · sensitive" : "Data-only backup"))}</small>
        <span class="backup-file-separator" aria-hidden="true">·</span>
        <time datetime="${esc(file.modified_at || "")}" dir="ltr">${esc(formatBackupDateTime(file.modified_at))}</time>
        <span class="backup-file-separator" aria-hidden="true">·</span>
        <span class="backup-file-size" dir="ltr">${esc(fmt(file.size_kb ?? 0, 1))} KB</span>
      </span>
      <button class="secondary compact-button" type="button" data-download-backup="${esc(file.filename)}">Download</button>
    </div>
  `).join("");
  $("backupStatus").innerHTML = backupRows;
  $("backupFiles").innerHTML = backupFiles;
  $("backupFiles").hidden = !backupFiles;
  renderApiAccessSettings();
}

const SETTINGS_SECTIONS = new Set(["display", "security", "table", "signals", "assistant", "api", "logging", "data", "backup", "system"]);

function alertDismissalSettingsUi() {
  return state.alertDismissalSettingsUi ||= { loading: false, saving: false, loaded: false, version: 0, status: "" };
}

function renderAlertDismissalSettings() {
  const input = $("alertDismissalDays");
  if (!input) return;
  const ui = alertDismissalSettingsUi();
  input.disabled = ui.loading || ui.saving || !ui.loaded || !canWrite();
  $("saveAlertDismissalSettings").disabled = input.disabled;
  $("reloadAlertDismissalSettings").disabled = ui.loading || ui.saving;
  $("alertDismissalSettingsForm").setAttribute("aria-busy", String(ui.loading || ui.saving));
  $("alertDismissalSettingsStatus").textContent = t(ui.status);
}

async function loadAlertDismissalSettings() {
  const ui = alertDismissalSettingsUi();
  if (ui.loading || ui.saving) return;
  const version = ++ui.version;
  ui.loading = true;
  ui.status = "Loading signal settings…";
  renderAlertDismissalSettings();
  try {
    const result = await api("/api/settings/alerts");
    if (version !== ui.version) return;
    const days = Number(result.dismissal_days);
    if (!Number.isInteger(days) || days < 1 || days > 3650) throw new Error("Invalid dismissal period");
    $("alertDismissalDays").value = String(days);
    ui.loaded = true;
    ui.status = "";
  } catch {
    if (version !== ui.version) return;
    ui.status = "Could not load signal settings. Reload to try again.";
  } finally {
    if (version === ui.version) {
      ui.loading = false;
      renderAlertDismissalSettings();
    }
  }
}

async function saveAlertDismissalSettings() {
  const ui = alertDismissalSettingsUi();
  if (!canWrite() || !ui.loaded || ui.loading || ui.saving) return;
  const raw = $("alertDismissalDays").value.trim();
  const days = Number(raw);
  if (!/^\d+$/u.test(raw) || !Number.isInteger(days) || days < 1 || days > 3650) {
    ui.status = "Enter a whole number of days from 1 to 3650.";
    renderAlertDismissalSettings();
    $("alertDismissalDays").focus();
    return;
  }
  ui.saving = true;
  ui.status = "Saving signal settings…";
  renderAlertDismissalSettings();
  try {
    const result = await api("/api/settings/alerts", { method: "PUT", body: JSON.stringify({ dismissal_days: days }) });
    const savedDays = Number(result.dismissal_days);
    if (!Number.isInteger(savedDays) || savedDays < 1 || savedDays > 3650) throw new Error("Invalid dismissal period");
    $("alertDismissalDays").value = String(savedDays);
    if (state.alertData) renderAlerts({ ...state.alertData, dismissal_days: savedDays });
    ui.status = "Signal dismissal period saved. Existing dismissals keep their original expiry.";
  } catch {
    ui.status = "Could not save signal settings. Your value is kept. Try again.";
  } finally {
    ui.saving = false;
    renderAlertDismissalSettings();
  }
}

function setSettingsSection(requestedSection = "display", { focus = false } = {}) {
  const allowedSection = !["api", "logging"].includes(requestedSection) || canAdmin();
  const section = SETTINGS_SECTIONS.has(requestedSection) && allowedSection ? requestedSection : "display";
  document.querySelectorAll("[data-settings-section]").forEach((button) => {
    const active = button.dataset.settingsSection === section;
    button.classList.toggle("active", active);
    if (active) button.setAttribute("aria-current", "page");
    else button.removeAttribute("aria-current");
  });
  document.querySelectorAll("[data-settings-panel]").forEach((panel) => {
    panel.hidden = panel.dataset.settingsPanel !== section;
  });
  document.querySelectorAll(".settings-menu-help[open]").forEach((details) => details.removeAttribute("open"));
  if (section === "api" || section === "backup" || section === "system") {
    loadCacheStatus().catch((error) => { $("settingsStatus").textContent = `Error: ${error.message}`; });
  }
  if (section === "assistant") loadAssistantSettings();
  if (section === "signals") loadAlertDismissalSettings();
  if (section === "logging") loadLoggingSettings();
  if (focus) requestAnimationFrame(() => document.querySelector(`[data-settings-section="${section}"]`)?.focus());
}

function apiAccessModeLabel(mode) {
  return {
    disabled: optionLabel("Off"),
    read_only: optionLabel("Read only"),
    read_write: optionLabel("Read and write"),
  }[mode] || optionLabel("Off");
}

function renderApiAccessSettings() {
  [
    ["apiAccessMode", "apiAccessSummary", state.apiAccess],
    ["mcpAccessMode", "mcpAccessSummary", state.mcpAccess],
  ].forEach(([radioName, summaryId, rawAccess]) => {
    const access = rawAccess || { mode: "disabled", active_tokens: 0, token_ttl_seconds: 28800 };
    const selected = document.querySelector(`input[name="${radioName}"][value="${access.mode}"]`)
      || document.querySelector(`input[name="${radioName}"][value="disabled"]`);
    if (selected) selected.checked = true;
    const summary = $(summaryId);
    if (!summary) return;
    const hours = Math.max(1, Math.round(Number(access.token_ttl_seconds || 28800) / 3600));
    summary.innerHTML = `<b>${esc(apiAccessModeLabel(access.mode))}</b><span>${esc(access.active_tokens || 0)} ${esc(optionLabel("active tokens"))} · ${esc(optionLabel("Tokens expire after"))} ${esc(hours)} ${esc(optionLabel("hours"))}</span>`;
  });
}

async function saveApiAccessSettings() {
  const restMode = document.querySelector('input[name="apiAccessMode"]:checked')?.value || "disabled";
  const mcpMode = document.querySelector('input[name="mcpAccessMode"]:checked')?.value || "disabled";
  const turnsOffService = (state.apiAccess?.mode !== "disabled" && restMode === "disabled")
    || (state.mcpAccess?.mode !== "disabled" && mcpMode === "disabled");
  if (turnsOffService
      && !confirm(optionLabel("Turning a service off immediately revokes its active tokens. Continue?"))) {
    renderApiAccessSettings();
    return;
  }
  const button = $("saveApiAccessSettings");
  button.disabled = true;
  button.setAttribute("aria-busy", "true");
  $("settingsStatus").textContent = optionLabel("Saving integration access");
  try {
    const access = await api("/api/settings/integration-access", {
      method: "PUT",
      body: JSON.stringify({ rest_mode: restMode, mcp_mode: mcpMode }),
    });
    state.apiAccess = access.rest;
    state.mcpAccess = access.mcp;
    renderApiAccessSettings();
    $("settingsStatus").textContent = optionLabel("Integration access saved");
  } finally {
    button.disabled = false;
    button.removeAttribute("aria-busy");
  }
}

function clearFullRestorePreview() {
  state.pendingFullRestoreFile = null;
  state.pendingFullRestoreInspection = null;
  const input = $("fullRestoreFile");
  if (input) input.value = "";
  const preview = $("fullRestorePreview");
  if (preview) {
    preview.hidden = true;
    preview.innerHTML = "";
  }
}

function renderFullRestorePreview(file, inspection) {
  const preview = $("fullRestorePreview");
  if (!preview) return;
  const contains = inspection.contains || {};
  const included = [
    contains.portfolio_database ? "Portfolio database" : "",
    contains.credit_cards ? "Registered credit cards" : "",
    contains.credit_card_expenses ? "Credit Card Expenses" : "",
    contains.client_preferences_and_pension_simulations ? "Pension simulations and preferences" : "",
    contains.application_config ? "config.yaml" : "",
    contains.runtime_data_and_caches ? "Runtime data and caches" : "",
    contains.tls_certificates ? "TLS certificates" : "",
  ].filter(Boolean).join(" · ");
  preview.innerHTML = `
    <h4>Full backup verified</h4>
    <dl class="restore-summary">
      <dt>File</dt><dd dir="ltr" data-i18n-skip>${esc(file.name)}</dd>
      <dt>Created</dt><dd dir="ltr">${esc(formatBackupDateTime(inspection.created_at))}</dd>
      <dt>Application version</dt><dd dir="ltr">${esc(inspection.app_version || "Unknown")}</dd>
      <dt>Contents</dt><dd>${esc(included || "No recognized contents")}</dd>
      <dt>Files</dt><dd>${esc(fmt(inspection.files || 0, 0))} · ${esc(fmt((inspection.total_size_bytes || 0) / 1024, 1))} KB</dd>
    </dl>
    <p class="restore-warning">Restoring replaces the current application state. The app will first create a full safety backup automatically.</p>
    <label class="restore-confirmation"><input id="confirmFullRestoreRisk" type="checkbox" /> <span>I understand that the current database, settings, configuration, caches, and certificates will be replaced.</span></label>
    <div class="restore-actions">
      <button id="runFullRestore" class="danger-button" type="button" disabled>Restore full backup</button>
      <button id="cancelFullRestore" class="secondary" type="button">Cancel</button>
    </div>`;
  preview.hidden = false;
}

async function inspectFullRestore(file) {
  if (!file) return;
  $("settingsStatus").textContent = "Validating full backup";
  const response = await fetch("/api/local/backups/inspect", {
    method: "POST",
    headers: authRequestHeaders({ "Content-Type": "application/zip", "X-Backup-Filename": encodeURIComponent(file.name) }),
    body: file,
  });
  if (!response.ok) {
    let detail = "Backup validation failed";
    const responseText = await response.text();
    try { detail = JSON.parse(responseText).detail || detail; } catch { detail = responseText || detail; }
    throw new Error(optionLabel(detail));
  }
  const inspection = await response.json();
  state.pendingFullRestoreFile = file;
  state.pendingFullRestoreInspection = inspection;
  renderFullRestorePreview(file, inspection);
  $("settingsStatus").textContent = "Full backup verified. Review the details before restoring.";
}

async function restoreFullBackup() {
  const file = state.pendingFullRestoreFile;
  const confirmation = $("confirmFullRestoreRisk");
  if (!file || !confirmation?.checked) return;
  const restoreButton = $("runFullRestore");
  if (restoreButton) restoreButton.disabled = true;
  $("settingsStatus").textContent = "Creating a safety backup and restoring the full application";
  const response = await fetch("/api/local/backups/restore", {
    method: "POST",
    headers: authRequestHeaders({
      "Content-Type": "application/zip",
      "X-Backup-Filename": encodeURIComponent(file.name),
      "X-Restore-Confirm": "replace-current-application-state",
    }),
    body: file,
  });
  if (!response.ok) {
    let detail = "Full restore failed";
    const responseText = await response.text();
    try { detail = JSON.parse(responseText).detail || detail; } catch { detail = responseText || detail; }
    if (restoreButton) restoreButton.disabled = false;
    throw new Error(optionLabel(detail));
  }
  const result = await response.json();
  clearFullRestorePreview();
  $("settingsStatus").textContent = `Full restore completed. Safety backup: ${result.safety_backup}. Restart the application to load restored configuration and certificates.`;
  await loadCacheStatus();
}

async function downloadResponse(response, defaultFilename) {
  if (!response.ok) throw new Error(await response.text());
  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") || "";
  const filename = disposition.match(/filename="([^"]+)"/)?.[1] || defaultFilename;
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

async function exportLocalData() {
  $("settingsStatus").textContent = "Exporting data";
  if (canWrite()) await syncClientStateToServer();
  const response = await fetch("/api/local/export");
  await downloadResponse(response, "portfolio-data.json");
  $("settingsStatus").textContent = "Data exported";
}

async function importLocalData(file) {
  if (!file) return;
  const text = await file.text();
  const payload = JSON.parse(text);
  if (!confirm("Import will replace the local portfolio data. Continue?")) return;
  $("settingsStatus").textContent = "Importing data";
  const result = await api("/api/local/import", { method: "POST", body: JSON.stringify(payload) });
  if (applyClientState(clientStateFromExportPayload(payload))) {
    loadClientStateFromStorage();
  } else {
    await loadClientStateFromServer().catch(() => {});
    loadClientStateFromStorage();
  }
  const total = Object.values(result.imported || {}).reduce((count, value) => count + Number(value || 0), 0);
  $("settingsStatus").textContent = `Imported ${total} records`;
  await Promise.all([loadLocalAccounts(), loadPortfolio(), loadCacheStatus(), loadBanner()]);
}

async function runBackupNow() {
  $("settingsStatus").textContent = "Creating full backup";
  await syncClientStateToServer();
  const result = await api("/api/local/backups", { method: "POST", body: "{}" });
  $("settingsStatus").textContent = `Backup saved: ${result.filename}`;
  await loadCacheStatus();
}

async function downloadBackup(filename) {
  $("settingsStatus").textContent = `Downloading ${filename}`;
  const response = await fetch(`/api/local/backups/${encodeURIComponent(filename)}`);
  await downloadResponse(response, filename);
  $("settingsStatus").textContent = `Downloaded ${filename}`;
}

async function downloadBackupsZip() {
  $("settingsStatus").textContent = "Downloading backup ZIP";
  const response = await fetch("/api/local/backups.zip");
  await downloadResponse(response, "portfolio-backups.zip");
  $("settingsStatus").textContent = "Backup ZIP downloaded";
}

function defaultBackupScheduleConfig() {
  return { frequency: "weekly", weekdays: [0, 2, 4], month_days: [1], hour: 23, minute: 45 };
}

function normalizeBackupScheduleConfig(config = {}) {
  const base = defaultBackupScheduleConfig();
  const frequency = ["minutely", "hourly", "daily", "weekly", "monthly"].includes(config.frequency) ? config.frequency : base.frequency;
  const hour = Math.min(Math.max(Number(config.hour ?? base.hour), 0), 23);
  const minute = Math.min(Math.max(Number(config.minute ?? base.minute), 0), 59);
  const weekdays = Array.isArray(config.weekdays) ? config.weekdays.map(Number).filter((day) => day >= 0 && day <= 6) : base.weekdays;
  const monthDays = Array.isArray(config.month_days) ? config.month_days.map(Number).filter((day) => day >= 1 && day <= 31) : base.month_days;
  return {
    frequency,
    interval: Number(config.interval || 1),
    weekdays: [...new Set(weekdays)].sort((a, b) => a - b),
    month_days: [...new Set(monthDays)].sort((a, b) => a - b),
    hour,
    minute,
  };
}

function backupScheduleSummary(config = defaultBackupScheduleConfig()) {
  const item = normalizeBackupScheduleConfig(config);
  const time = `${String(item.hour).padStart(2, "0")}:${String(item.minute).padStart(2, "0")}`;
  if (window.ScheduleEditor) return ScheduleEditor.summary({ schedule_config: item, enabled: true, timezone: state.backupSettings?.timezone || "UTC" }, t);
  if (item.frequency === "daily") return `Every day at ${time}`;
  if (item.frequency === "monthly") return `Monthly on day ${item.month_days.join(", ")} at ${time}`;
  const names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
  return `${item.weekdays.map((day) => names[day]).join(", ")} at ${time}`;
}

function updateBackupScheduleSummary() {
  const backup = state.backupSettings || {};
  if (backup.enabled === false || $("backupEnabled")?.value === "false") {
    $("backupScheduleSummary").innerHTML = '<span>Schedule</span><b>Automatic backup disabled</b><small>Manual backups remain available</small>';
    return;
  }
  const summary = backupScheduleSummary(backup.schedule_config);
  $("backupScheduleSummary").innerHTML = `<span>Schedule</span><b>${esc(summary)}</b><small>${backup.missed_policy === "run" ? "Backup now if the selected time already passed" : "Wait for the next selected time"}</small>`;
}

function populateBackupScheduleForm() {
  const backup = state.backupSettings || {};
  ScheduleEditor.mount($("backupScheduleEditor"), { ...backup, schedule_config: backup.schedule_config || defaultBackupScheduleConfig() }, { translate: t, editable: canAdmin() });
  $("backupMissedPolicy").value = backup.missed_policy === "run" ? "run" : "wait";
  $("backupScheduleError").textContent = "";
}

function applyBackupSchedule() {
  try {
    const settings = ScheduleEditor.read($("backupScheduleEditor"));
    state.backupSettings = { ...(state.backupSettings || {}), ...settings, missed_policy: valueOf("backupMissedPolicy") || "wait" };
    $("backupEnabled").value = String(settings.enabled);
    $("backupTimezone").value = settings.timezone;
    state.backupSettings.schedule_summary = backupScheduleSummary(settings.schedule_config);
    updateBackupScheduleSummary();
    syncBackupEnabledControls();
    closeModal($("backupScheduleModal"));
  } catch (error) {
    $("backupScheduleError").textContent = t(error.message);
  }
}

let aiScheduleLoading = false;
let aiSchedulesView = { userId: null, selected: "open", rows: {}, drafts: {}, dirty: new Set(), messages: {}, loaded: false };

function resetAISchedules() {
  aiScheduleLoading = false;
  aiSchedulesView = { userId: null, selected: "open", rows: {}, drafts: {}, dirty: new Set(), messages: {}, loaded: false };
  if ($("aiScheduleOverview")) $("aiScheduleOverview").replaceChildren();
  if ($("aiScheduleEditor")) {
    if ($("aiScheduleScopeFields") && $("aiScheduleEditor").contains($("aiScheduleScopeFields"))) $("aiScheduleEditor").after($("aiScheduleScopeFields"));
    $("aiScheduleEditor").replaceChildren(); delete $("aiScheduleEditor").dataset.scope;
  }
  if ($("aiScheduleStatus")) $("aiScheduleStatus").textContent = "";
  if ($("saveAISchedule")) $("saveAISchedule").disabled = true;
}

function aiScheduleScopeLabel(scope) {
  return t(scope === "all" ? "Open and closed positions" : "Open positions");
}

function captureAIScheduleDraft() {
  const editor = $("aiScheduleEditor");
  if (!editor?.dataset.scope || !window.ScheduleEditor?.snapshot) return;
  const draft = ScheduleEditor.snapshot(editor);
  if (draft) aiSchedulesView.drafts[editor.dataset.scope] = draft;
}

function aiScheduleNextRun(row) {
  if (!row.enabled) return t("No automatic run scheduled");
  if (!row.next_run || !Number.isFinite(Date.parse(row.next_run))) return t("Next run unavailable");
  try {
    const parts = new Intl.DateTimeFormat(state.language === "he" ? "he-IL" : "en-GB", {
      timeZone: row.timezone || "UTC", day: "2-digit", month: "2-digit", year: "numeric", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
    }).formatToParts(new Date(row.next_run));
    const get = name => parts.find(part => part.type === name)?.value;
    return `${t("Next run")}: ${get("day")}/${get("month")}/${get("year")} ${get("hour")}:${get("minute")} · ${row.timezone || "UTC"}`;
  } catch { return t("Next run unavailable"); }
}

function renderAIScheduleOverview() {
  const view = aiSchedulesView, container = $("aiScheduleOverview");
  if (!container) return;
  container.innerHTML = ["open", "all"].map(scope => {
    const row = view.rows[scope], selected = view.selected === scope;
    return `<li class="ai-schedule-scope-row${selected ? " selected" : ""}"${selected ? ' aria-current="true"' : ""}>
      <div class="ai-schedule-scope-heading"><b>${esc(aiScheduleScopeLabel(scope))}</b>${view.dirty.has(scope) ? `<span class="ai-schedule-draft">${esc(t("Unsaved changes"))}</span>` : ""}</div>
      <span>${esc(row ? ScheduleEditor.summary(row, t) : t("Schedule not loaded"))}</span>
      ${row ? `<small>${esc(aiScheduleNextRun(row))}</small>` : ""}
    </li>`;
  }).join("");
}

function renderAIScheduleControls({ mount = true } = {}) {
  const view = aiSchedulesView, editor = $("aiScheduleEditor");
  if (!editor || !window.ScheduleEditor) return;
  const scopeFocused = document.activeElement === $("aiScheduleScope");
  const active = editor.contains(document.activeElement) ? document.activeElement : null;
  const focus = active?.dataset.scheduleField ? { field: active.dataset.scheduleField, value: active.value } : null;
  if (mount) {
    const draft = view.drafts[view.selected] || view.rows[view.selected] || { enabled: false, timezone: "UTC" };
    ScheduleEditor.mount(editor, draft, { translate: t, editable: canWrite() && view.loaded && !aiScheduleLoading, afterEnabled: $("aiScheduleScopeFields") });
    editor.dataset.scope = view.selected;
  } else if (aiScheduleLoading) editor.querySelectorAll("input,select").forEach(control => { control.disabled = true; });
  $("aiScheduleScope").value = view.selected;
  $("aiScheduleScope").disabled = aiScheduleLoading;
  $("saveAISchedule").disabled = !canWrite() || !view.loaded || aiScheduleLoading;
  $("reloadAISchedule").disabled = aiScheduleLoading;
  renderAIScheduleOverview();
  const message = view.messages[view.selected];
  $("aiScheduleStatus").textContent = aiScheduleLoading ? t(view.pendingMessage || "Loading schedule…")
    : message ? `${t(message)}${message === "Schedule saved." ? ` ${aiScheduleNextRun(view.rows[view.selected] || {})}` : ""}`
      : view.rows[view.selected] ? aiScheduleNextRun(view.rows[view.selected]) : t("Schedule not loaded");
  if (mount && scopeFocused && !$("aiScheduleScope").disabled) $("aiScheduleScope").focus({ preventScroll: true });
  if (mount && focus) {
    [...editor.querySelectorAll("[data-schedule-field]")].find(control => control.dataset.scheduleField === focus.field
      && (!["weekdays", "month_days"].includes(focus.field) || control.value === focus.value))?.focus({ preventScroll: true });
  }
}

function acceptAIScheduleResponse(response) {
  const view = aiSchedulesView;
  const items = Array.isArray(response.items) ? response.items : [response];
  for (const row of items) {
    const scope = row.position_scope || "open";
    if (!["open", "all"].includes(scope)) continue;
    view.rows[scope] = { ...row, position_scope: scope };
    if (!view.dirty.has(scope)) view.drafts[scope] = { ...row, schedule_config: { ...row.schedule_config } };
  }
  // Legacy responses describe only one scope. Other scopes begin disabled.
  for (const scope of ["open", "all"]) if (!view.rows[scope]) {
    view.rows[scope] = { enabled: false, position_scope: scope, timezone: response.timezone || "UTC", schedule_config: { frequency: "daily", hour: 8, minute: 0 }, next_run: null };
    view.drafts[scope] = { ...view.rows[scope] };
  }
}

function switchAIScheduleScope(scope) {
  if (aiScheduleLoading || !["open", "all"].includes(scope)) return;
  captureAIScheduleDraft();
  aiSchedulesView.selected = scope;
  renderAIScheduleControls();
}

async function loadAISchedule({ preserveDraft = false } = {}) {
  if (aiScheduleLoading) return;
  const userId = currentUser()?.id;
  if (aiSchedulesView.userId !== userId) { resetAISchedules(); aiSchedulesView.userId = userId; }
  captureAIScheduleDraft();
  const view = aiSchedulesView, scope = view.selected, first = !view.loaded;
  aiScheduleLoading = true;
  view.pendingMessage = "Loading schedule…";
  renderAIScheduleControls({ mount: false });
  try {
    const saved = await api("/api/settings/ai-enrichment-schedule");
    if (aiSchedulesView !== view || currentUser()?.id !== userId) return;
    acceptAIScheduleResponse(saved);
    if (first && ["open", "all"].includes(saved.position_scope)) view.selected = saved.position_scope;
    if (!preserveDraft) {
      view.dirty.delete(first ? view.selected : scope);
      const selected = first ? view.selected : scope;
      view.drafts[selected] = { ...view.rows[selected], schedule_config: { ...view.rows[selected].schedule_config } };
    }
    view.loaded = true;
    delete view.messages[view.selected];
  } catch {
    if (aiSchedulesView === view && currentUser()?.id === userId) view.messages[scope] = "Could not load schedule. Select Reload schedule to retry.";
  } finally {
    if (aiSchedulesView === view && currentUser()?.id === userId) { aiScheduleLoading = false; renderAIScheduleControls(); }
  }
}

async function saveAISchedule() {
  if (!canWrite() || aiScheduleLoading || !aiSchedulesView.loaded) return;
  let draft;
  try { draft = ScheduleEditor.read($("aiScheduleEditor")); }
  catch (error) { $("aiScheduleStatus").textContent = error.message; return; }
  captureAIScheduleDraft();
  const view = aiSchedulesView, scope = view.selected, userId = currentUser()?.id;
  aiScheduleLoading = true;
  view.pendingMessage = "Saving schedule…";
  renderAIScheduleControls({ mount: false });
  try {
    const saved = await api("/api/settings/ai-enrichment-schedule", { method: "PUT", body: JSON.stringify({ ...draft, position_scope: scope, language: state.language }) });
    if (aiSchedulesView !== view || currentUser()?.id !== userId) return;
    view.dirty.delete(scope);
    acceptAIScheduleResponse(saved);
    view.messages[scope] = "Schedule saved.";
  } catch {
    if (aiSchedulesView === view && currentUser()?.id === userId) view.messages[scope] = "Could not save schedule. Review the fields and try again.";
  } finally {
    if (aiSchedulesView === view && currentUser()?.id === userId) { aiScheduleLoading = false; renderAIScheduleControls(); }
  }
}

function relocalizeAISchedules() {
  captureAIScheduleDraft();
  renderAIScheduleControls();
}

document.addEventListener("change", event => {
  if (event.target.id === "aiScheduleScope") switchAIScheduleScope(event.target.value);
});
for (const type of ["input", "change"]) document.addEventListener(type, event => {
  if (!event.target.matches?.("[data-schedule-field]") || !$("aiScheduleEditor")?.contains(event.target) || aiScheduleLoading || !canWrite()) return;
  captureAIScheduleDraft();
  aiSchedulesView.dirty.add(aiSchedulesView.selected);
  delete aiSchedulesView.messages[aiSchedulesView.selected];
  renderAIScheduleOverview();
});

function syncBackupEnabledControls() {
  const enabled = $("backupEnabled").value === "true";
  $("editBackupSchedule").disabled = !enabled;
  state.backupSettings = {
    ...(state.backupSettings || {}),
    enabled,
  };
  updateBackupScheduleSummary();
}

async function saveBackupSettings() {
  $("settingsStatus").textContent = "Saving backup schedule";
  state.backupSettings = {
    ...(state.backupSettings || {}),
    schedule_config: normalizeBackupScheduleConfig(state.backupSettings?.schedule_config),
    missed_policy: state.backupSettings?.missed_policy === "run" ? "run" : "wait",
  };
  const backup = await api("/api/settings/backup", {
    method: "PUT",
    body: JSON.stringify({
      enabled: $("backupEnabled").value === "true",
      schedule_config: state.backupSettings.schedule_config,
      missed_policy: state.backupSettings.missed_policy,
      timezone: $("backupTimezone").value.trim(),
      keep: $("backupKeep").value,
    }),
  });
  state.backupSettings = backup;
  $("settingsStatus").textContent = backup.enabled ? `${t("Schedule saved.")} ${backupScheduleSummary(backup.schedule_config)}` : t("Backup disabled");
  await loadCacheStatus();
}

function renderAppVersion() {
  const node=$("appVersion");
  if(!node)return;
  const version=String(state.appVersion || "");
  node.textContent=version;node.hidden=!version;
  node.title=t("Application version");
  node.setAttribute("aria-label",`${t("Version")}: ${version}`);
}

async function loadAppVersion() {
  const health=await api("/api/health");
  if(typeof health.version === "string" && /^\d+\.\d+\.\d+(?:[-+][A-Za-z0-9.-]+)?$/.test(health.version)) {
    state.appVersion=health.version;
    renderAppVersion();
  }
}

async function loadAbout() {
  const about = await api("/api/about");
  const name = about.name || "Accounts Manager";
  const version = about.version || "";
  if(version){state.appVersion=version;renderAppVersion();}
  $("aboutContent").innerHTML = `
    <section class="about-product" aria-labelledby="aboutProductName">
      <span class="about-product-mark" aria-hidden="true"></span>
      <div>
        <div class="about-product-heading">
          <h3 id="aboutProductName">${esc(name)}</h3>
          ${version ? `<span class="about-version">Version <bdi dir="ltr">${esc(version)}</bdi></span>` : ""}
        </div>
        <p>A private, self-hosted workspace for understanding investments, long-term savings, retirement scenarios, company research, and portfolio alerts.</p>
      </div>
    </section>
    <div class="about-principles">
      <article>
        <h4>One financial picture</h4>
        <p>Bring household accounts, holdings, pensions, reports, and research together without turning the dashboard into a public service.</p>
      </article>
      <article>
        <h4>Local control</h4>
        <p>Portfolio changes stay in this installation. Role-based access separates administration, editing, and read-only viewing.</p>
      </article>
    </div>
    <p class="about-disclaimer" role="note">Analytics, market signals, and retirement projections are decision-support estimates. They are not financial, tax, or pension advice.</p>`;
}

function renderUsers() {
  const container = $("usersList");
  if (!container) return;
  if ($("userCount")) $("userCount").textContent = String(state.users.length);
  if (!state.users.length) {
    container.innerHTML = `<div class="empty">${esc(optionLabel("No users found"))}</div>`;
    return;
  }
  container.innerHTML = state.users.map((user) => {
    const isCurrent = user.id === currentUser()?.id;
    const status = user.enabled ? "Enabled" : "Disabled";
    const passwordState = user.must_change_password ? optionLabel("Password change required") : optionLabel("Password active");
    return `
      <article class="user-management-item${user.enabled ? "" : " is-disabled"}">
        <div class="user-summary">
          <strong>${esc(`${user.first_name} ${user.last_name}`.trim() || user.username)}</strong>
          <span><bdi dir="ltr">@${esc(user.username)}</bdi> · ${esc(optionLabel(user.role))} · ${esc(optionLabel(status))}</span>
          <span>${esc(passwordState)}${isCurrent ? ` · ${esc(optionLabel("Current user"))}` : ""}</span>
        </div>
        <div class="user-actions">
          <button class="secondary" type="button" data-user-enabled="${esc(user.id)}" data-enabled="${String(!user.enabled)}"${isCurrent ? " disabled" : ""}>${esc(optionLabel(user.enabled ? "Disable" : "Enable"))}</button>
          <button class="secondary danger-outline" type="button" data-delete-user="${esc(user.id)}"${isCurrent ? " disabled" : ""}>${esc(optionLabel("Delete"))}</button>
        </div>
      </article>`;
  }).join("");
}

async function loadUsers() {
  const data = await api("/api/auth/users");
  state.users = data.items || [];
  renderUsers();
  applyRolePermissions($("usersList"));
}

async function createUser() {
  const button = $("saveUser");
  button.disabled = true;
  $("userFormStatus").textContent = optionLabel("Adding user");
  try {
    await api("/api/auth/users", {
      method: "POST",
      body: JSON.stringify({
        first_name: $("userFirstName").value,
        last_name: $("userLastName").value,
        username: $("userUsername").value,
        password: $("userPassword").value,
        role: $("userRole").value,
      }),
    });
    $("userCreateForm").reset();
    $("userPassword").value = "";
    $("userFormStatus").textContent = optionLabel("User added. A password change is required at first sign-in.");
    await loadUsers();
  } finally {
    button.disabled = false;
  }
}

async function setUserEnabled(userId, enabled) {
  $("usersStatus").textContent = optionLabel(enabled ? "Enabling user" : "Disabling user");
  await api(`/api/auth/users/${encodeURIComponent(userId)}/status`, {
    method: "PUT",
    body: JSON.stringify({ enabled }),
  });
  $("usersStatus").textContent = optionLabel(enabled ? "User enabled" : "User disabled");
  await loadUsers();
}

async function removeUser(userId) {
  if (!confirm(optionLabel("Delete this user? This cannot be undone."))) return;
  $("usersStatus").textContent = optionLabel("Deleting user");
  await api(`/api/auth/users/${encodeURIComponent(userId)}`, { method: "DELETE" });
  $("usersStatus").textContent = optionLabel("User deleted");
  await loadUsers();
}

function setResearchSection(section = "finance") {
  const selected = ["finance", "outlook", "signals"].includes(section) ? section : "finance";
  state.researchSection = selected;
  if ($("researchTitle")) $("researchTitle").textContent = t(selected === "signals" ? "Portfolio Signals" : "Company Analysis");
  if ($("researchTabs")) $("researchTabs").hidden = selected === "signals";
  if ($("researchDescription")) $("researchDescription").hidden = selected === "signals";
  document.querySelectorAll("[data-research-panel]").forEach((panel) => {
    const active = panel.dataset.researchPanel === selected;
    panel.hidden = !active;
    panel.setAttribute("aria-hidden", String(!active));
  });
  document.querySelectorAll("[data-research-tab]").forEach((tab) => {
    tab.hidden = tab.dataset.researchTab === "signals";
    const active = tab.dataset.researchTab === selected;
    tab.classList.toggle("active", active);
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active && !tab.hidden ? 0 : -1;
  });
}

function setDividendsSection(section = "calendar", { load = true } = {}) {
  const selected = section === "events" ? "events" : "calendar";
  document.querySelectorAll("[data-dividends-panel]").forEach((panel) => {
    const active = panel.dataset.dividendsPanel === selected;
    panel.hidden = !active;
    panel.setAttribute("aria-hidden", String(!active));
  });
  document.querySelectorAll("[data-dividends-tab]").forEach((tab) => {
    const active = tab.dataset.dividendsTab === selected;
    tab.classList.toggle("active", active);
    tab.setAttribute("aria-selected", String(active));
    tab.tabIndex = active ? 0 : -1;
  });
  if (!load) return;
  if (selected === "calendar") {
    loadDividendCalendar();
  } else {
    $("eventsStatus").textContent = t("Loading events…");
    loadEvents().catch(() => {
      $("eventsStatus").textContent = t("Could not load events. Select Events again to retry.");
    });
  }
}

function moveWorkspaceTab(event, selector) {
  const active = event.target.closest?.(selector);
  if (!active || !["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return false;
  const tabs = [...active.closest('[role="tablist"]').querySelectorAll(selector)].filter((tab) => !tab.hidden && !tab.disabled);
  const index = tabs.indexOf(active);
  if (index < 0 || !tabs.length) return false;
  const forward = state.language === "he" ? -1 : 1;
  const next = event.key === "Home" ? 0 : event.key === "End" ? tabs.length - 1
    : (index + (event.key === "ArrowRight" ? forward : -forward) + tabs.length) % tabs.length;
  event.preventDefault();
  tabs[next].focus();
  tabs[next].click();
  return true;
}

const modalReturnFocus = new Map();

function focusModalDestination(modal, { targetId = "", focusId = "" } = {}) {
  const target = targetId ? $(targetId) : null;
  const focusTarget = focusId ? $(focusId) : null;
  if ((!target || !modal.contains(target)) && (!focusTarget || !modal.contains(focusTarget))) return;
  requestAnimationFrame(() => {
    if (target && modal.contains(target)) target.scrollIntoView({ block: "start" });
    if (focusTarget && modal.contains(focusTarget)) focusTarget.focus({ preventScroll: Boolean(target) });
  });
}

function mountModalHomeLink(modal) {
  modal.querySelector(".modal-home-link")?.remove();
  const brand = $("dashboardHome");
  if (!brand) return;
  const link = brand.cloneNode(true);
  link.removeAttribute("id");
  link.querySelectorAll("[id]").forEach((node) => node.removeAttribute("id"));
  link.classList.add("modal-home-link");
  link.setAttribute("aria-label", t("Return to dashboard"));
  link.setAttribute("title", t("Return to dashboard"));
  modal.append(link);
  positionModalHomeLinks();
}

function positionModalHomeLinks() {
  const brand = $("dashboardHome");
  if (!brand) return;
  const rect = brand.getBoundingClientRect();
  document.querySelectorAll(".modal-home-link").forEach((link) => {
    link.style.left = `${Math.min(Math.max(rect.left, 8), Math.max(8, window.innerWidth - rect.width - 8))}px`;
    link.style.top = "max(8px, env(safe-area-inset-top))";
  });
}

function returnToDashboard() {
  if (state.priceEntry?.saving) return;
  if (typeof accountCashSaving === "function" && accountCashSaving()) return;
  document.querySelectorAll(".modal:not([hidden])").forEach((modal) => {
    modal.hidden = true;
    modal.inert = false;
    modal.removeAttribute("aria-hidden");
    modal.querySelector(".modal-home-link")?.remove();
  });
  modalReturnFocus.clear();
  setMobileNavigation(false);
  state.returnToEmployeeOptionsAfterAccount = false;
  document.querySelectorAll(".nav-menu[open]").forEach((menu) => { menu.open = false; });
  window.scrollTo({ top: 0, behavior: "instant" });
  $("dashboardTitle")?.focus({ preventScroll: true });
}

window.addEventListener("resize", positionModalHomeLinks);

function openModal(id, returnFocus = document.activeElement, destination = {}) {
  if (["priceEntryModal", "transactionEntryModal"].includes(id) && !canWrite()) return;
  if (id === "dividendCalendarModal") {
    id = "eventsModal";
    destination = { ...destination, dividendsSection: "calendar" };
  }
  const modal = $(id);
  if (!modal) return;
  if (returnFocus instanceof HTMLElement) modalReturnFocus.set(id, returnFocus);
  // CSS stacking and the keyboard focus trap both follow modal document order.
  modal.parentElement?.append(modal);
  modal.hidden = false;
  mountModalHomeLink(modal);
  if (id === "correlationModal") loadCorrelation();
  if (id === "benchmarkModal") loadBenchmarkComparison();
  if (id === "optimizationModal") loadOptimization();
  if (id === "varModal") loadVar();
  if (id === "riskHistoryModal") loadRiskHistory();
  if (id === "creditCardExpensesModal") {
    setCreditExpenseSection(destination.expenseSection || "review");
    renderCreditExpenses();
    loadCreditExpenses(destination.expenseSection === "standing_orders" ? creditExpensesCalendarMonth() : undefined);
    requestAnimationFrame(() => { if (!modal.hidden) $("creditExpensesTitle").focus({ preventScroll: true }); });
  }
  if (["brokerEditorModal", "instrumentEditorModal", "transactionEntryModal"].includes(id)) {
    const parentModal = returnFocus instanceof HTMLElement ? returnFocus.closest(".modal:not([hidden])") : $(id === "instrumentEditorModal" ? (!$("instrumentCatalogModal").hidden ? "instrumentCatalogModal" : "securitiesModal") : id === "transactionEntryModal" ? "securitiesModal" : "brokersModal");
    if (parentModal && parentModal !== modal && !parentModal.hidden) {
      modal.dataset.parentModalId = parentModal.id;
      parentModal.inert = true;
      parentModal.setAttribute("aria-hidden", "true");
    }
    requestAnimationFrame(() => { if (!modal.hidden) $(id === "transactionEntryModal" ? "transactionEntryTitle" : id === "instrumentEditorModal" ? (state.editingManualSecurityId ? "manualSecurityName" : "manualSecuritySymbol") : "brokerName").focus({ preventScroll: true }); });
  }
  if (id === "tradingJournalModal") {
    const parentModal = returnFocus instanceof HTMLElement ? returnFocus.closest(".modal:not([hidden])") : null;
    if (parentModal && parentModal !== modal) {
      modal.dataset.parentModalId = parentModal.id;
      parentModal.inert = true;
      parentModal.setAttribute("aria-hidden", "true");
    }
    loadTradingJournal();
  }
  if (id === "xrayModal") loadXray();
  if (["stressRiskInputsModal", "riskRetrievalModal", "accountLoansModal"].includes(id)) {
    const parent = returnFocus?.closest?.(".modal:not([hidden])");
    if (parent && parent.id !== id) { modal.dataset.parentModalId=parent.id;parent.inert=true;parent.setAttribute("aria-hidden","true"); }
    if (id === "riskRetrievalModal") {
      modal.dataset.riskRetrievalOpener = returnFocus?.dataset?.openRiskInputRetrieval || "";
      modal.dataset.riskRetrievalOpenerAccount = returnFocus?.closest?.("[data-account-summary]")?.dataset.accountSummary || "";
    }
  }
  if (id === "securityDetailModal") {
    const parentModal = returnFocus instanceof HTMLElement ? returnFocus.closest(".modal:not([hidden])") : null;
    if (parentModal && parentModal !== modal) {
      modal.dataset.parentModalId = parentModal.id;
      parentModal.inert = true;
      parentModal.setAttribute("aria-hidden", "true");
    }
    requestAnimationFrame(() => {
      if (!modal.hidden) modal.querySelector("button[data-close]")?.focus({ preventScroll: true });
    });
  }
  if (id === "assistantModal") {
    if (!destination.skipAssistantLoad) loadAssistantChats();
    requestAnimationFrame(() => $("assistantPrompt")?.focus());
  }
  if (id === "accountsModal") {
    setAccountsTab("existing");
    Promise.all([loadBrokers(), loadFamilyMembers(), loadLocalAccounts()]);
  }
  if (id === "tradeSimulatorModal") {
    $("tradeSimulatorStatus").textContent = "";
    loadLocalAccounts().then(() => { renderTradeSimulator(); }).catch(() => {
      const status = $("tradeSimulatorStatus");
      if (status) status.textContent = t("Could not load accounts. Close and reopen to retry.");
    });
    if (typeof renderTradeSimulator === "function") renderTradeSimulator();
  }
  if (id === "brokersModal") {
    setBrokerStatus("Loading brokers…");
    loadBrokers().then((loaded) => { if (loaded && state.brokerListMessage === "Loading brokers…") setBrokerStatus(); })
      .catch(() => setBrokerStatus("Could not load brokers. Close and reopen Brokers to retry."));
  }
  if (id === "familyModal") {
    setFamilyStatus("Loading people…");
    Promise.all([loadLocalAccounts(), loadFamilyMembers()])
      .then(() => setFamilyStatus())
      .catch(() => setFamilyStatus("Could not load people. Close and reopen People to retry."));
  }
  if (id === "instrumentCatalogModal") {
    setSecuritiesWorkflow("general");
    Promise.all([loadLocalAccounts(), loadManualSecurities()]).catch(() => {
      $("manualSecurityListStatus").textContent = t("Could not load instruments. Reopen Securities to retry.");
    });
    requestAnimationFrame(() => { if (!modal.hidden) $("instrumentCatalogTitle").focus({ preventScroll: true }); });
  }
  if (id === "securitiesModal") {
    const entryGeneration = state.transactionEntry?.version || 0;
    const opening = String((Number(modal.dataset.openGeneration) || 0) + 1);
    modal.dataset.openGeneration = opening;
    const isCurrentOpening = () => !modal.hidden && modal.dataset.openGeneration === opening;
    Promise.all([
      loadLocalAccounts(),
      loadLocalSecurities(),
      employeeOptionsWorkflowActive() ? loadEmployeeOptionGrants() : Promise.resolve(),
    ]).then(() => {
      if (!isCurrentOpening() || (state.transactionEntry?.version || 0) !== entryGeneration) return;
      if (destination.instrumentId && !employeeOptionsWorkflowActive()) {
        openTransactionEntry({ instrumentId: destination.instrumentId, returnFocus: $("newSecurityTransaction") });
      }
      if (!employeeOptionsWorkflowActive()) return;
      if (destination.employeeOptionSecurityId) {
        editEmployeeOptionGrant(destination.employeeOptionSecurityId);
        return;
      }
      const focusTarget = state.employeeOptionWizardMode === "browse" ? $("newEmployeeOptionGrant") : employeeWizardFirstField(1);
      requestAnimationFrame(() => { if (isCurrentOpening()) focusTarget?.focus(); });
    }).catch((error) => {
      if (!isCurrentOpening()) return;
      const status = employeeOptionsWorkflowActive() ? $("employeeOptionListStatus") : $("securitiesListStatus");
      if (status) status.textContent = t(employeeOptionsWorkflowActive()
        ? "Could not load employee option grants. Reopen Employee Stock Options to retry."
        : "Could not load transactions. Reopen Transactions to retry.");
    });
  }
  if (id === "pricesModal") {
    loadLocalPrices().catch(() => { $("priceStatus").textContent = t("Price history could not be loaded. Reopen Prices to retry."); });
    requestAnimationFrame(() => { if (!modal.hidden) $("pricesTitle").focus({ preventScroll: true }); });
  }
  if (id === "priceEntryModal") {
    const parent = $("pricesModal");
    if (parent && !parent.hidden) {
      modal.dataset.parentModalId = parent.id;
      parent.inert = true;
      parent.setAttribute("aria-hidden", "true");
    }
    preparePriceEntry();
    requestAnimationFrame(() => { if (!modal.hidden) $(state.priceFocus ? "priceInput" : "priceSymbol").focus({ preventScroll: true }); });
  }
  if (id === "eventsModal") {
    setDividendsSection(destination.dividendsSection || "calendar");
  }
  if (id === "alarmsModal") {
    state.alarmsLoadFailed = false;
    renderAlarms();
    loadEvents().catch(() => { state.alarmsLoadFailed = true; renderAlarms(); });
    loadAlerts().catch(() => {});
  }
  if (id === "reportsModal") {
    const opening = String((Number(modal.dataset.openGeneration) || 0) + 1);
    modal.dataset.openGeneration = opening;
    const current = () => !modal.hidden && modal.dataset.openGeneration === opening;
    if (destination.portfolioCardPeriod) {
      const { date_from, date_to } = destination.portfolioCardPeriod;
      $("reportPerson").value = $("reportAccount").value = $("reportLocation").value = "";
      setDateField("reportFrom", date_from);
      setDateField("reportTo", date_to);
    }
    refreshReportAccountSelect();
    Promise.all([loadLocalAccounts(), loadFamilyMembers()]).then(() => {
      if (current()) return loadReports();
    }).catch(() => {
      if (current()) $("reportsExportStatus").textContent = t("Could not load the report. Try again.");
    });
  }
  if (id === "positionsModal") {
    loadTradeHistory();
    requestAnimationFrame(() => $("tradeHistoryTitle").focus());
  }
  if (id === "researchModal") {
    setResearchSection(state.researchSection);
    loadCompanyOutlookHistory().catch((error) => { $("companyOutlookStatus").textContent = `Error: ${error.message}`; });
    loadAlerts().catch((error) => { $("alertStatus").textContent = `Error: ${error.message}`; });
    requestAnimationFrame(() => modal.querySelector("[data-modal-initial-focus]")?.focus());
  }
  if (id === "fundsModal") {
    hideFundCreate({ clear: true });
    Promise.all([loadLocalAccounts(), loadFamilyMembers(), loadFunds()]);
  }
  if (id === "macroScenarioModal") {
    $("macroMonitorSelectedAlert").hidden = true;
    state.macroApprovalDraft = null;
    delete $("macroMonitorForm").dataset.dirty;
    $("macroMonitorFeedback").textContent = "";
    renderMacroMonitor({ hydrate: true });
    loadAlerts().catch(() => {
      if (!$("macroScenarioModal").hidden) $("macroMonitorStatus").textContent = t("Could not load the monitoring rule. Reopen this window to retry.");
    });
    renderMacroScenario();
    requestAnimationFrame(() => {
      if (!returnFocus?.dataset?.openMacroMonitor) modal.querySelector("[data-modal-initial-focus]")?.focus();
    });
  }
  if (id === "bannerModal") renderBannerSettings();
  if (id === "usersModal") {
    $("userFormStatus").textContent = "";
    $("usersStatus").textContent = "";
    loadUsers().catch((error) => { $("usersStatus").textContent = `Error: ${error.message}`; });
  }
  if (id === "settingsModal") {
    setSettingsSection("display", { focus: true });
    clearFullRestorePreview();
    $("settingsStatus").textContent = "";
  }
  if (id === "backupScheduleModal") populateBackupScheduleForm();
  if (id === "aboutModal") loadAbout().catch((error) => { $("aboutContent").innerHTML = `<div class="empty">Error: ${esc(error.message)}</div>`; });
  if (id === "helpModal") requestAnimationFrame(() => modal.querySelector("[data-modal-initial-focus]")?.focus());
  focusModalDestination(modal, destination);
}

function closeModal(modal) {
  if (!modal) return;
  if (modal.id === "accountLoansModal" && typeof accountLoansView !== "undefined" && accountLoansView.busy) return;
  if (modal.id === "priceEntryModal" && state.priceEntry?.saving) return;
  if (modal.id === "transactionEntryModal" && state.transactionEntry?.saving) return;
  if (modal.id === "accountCashModal" && accountCashSaving()) return;
  if (modal.id === "accountCashModal") modalReturnFocus.set(modal.id, accountCashReturnFocus());
  if (modal.id === "dataGapsModal" && !modalReturnFocus.get(modal.id)?.isConnected) {
    modalReturnFocus.set(modal.id, document.querySelector(`[data-data-gaps-scope="${modal.dataset.gapScope}"]`));
  }
  if (modal.id === "brokerEditorModal" && state.brokerSaving) return;
  if (modal.id === "instrumentEditorModal" && state.manualSecuritySaving && !state.manualSecuritySaved) return;
  if (modal.id === "assistantModal") saveAssistantDraft();
  if (["assistantModal", "financialRiskModal", "stressRiskInputsModal", "riskRetrievalModal", "securityDetailModal", "tradingJournalModal", "brokerEditorModal", "instrumentEditorModal", "alarmRiskModal", "accountCashModal", "accountLoansModal", "priceEntryModal", "transactionEntryModal"].includes(modal.id) && modal.dataset.parentModalId) {
    const parentModal = $(modal.dataset.parentModalId);
    if (parentModal) {
      parentModal.inert = false;
      parentModal.removeAttribute("aria-hidden");
    }
    delete modal.dataset.parentModalId;
  }
  if (modal.id === "riskRetrievalModal" && !modalReturnFocus.get(modal.id)?.isConnected) {
    const accountKey = modal.dataset.riskRetrievalOpenerAccount;
    const scope = accountKey ? [...document.querySelectorAll("[data-account-summary]")].find(node => node.dataset.accountSummary === accountKey) : document;
    const current = [...(scope?.querySelectorAll("[data-open-risk-input-retrieval]") || [])]
      .find(button => button.dataset.openRiskInputRetrieval === modal.dataset.riskRetrievalOpener);
    modalReturnFocus.set(modal.id, current || document.querySelector("[data-open-risk-input-retrieval]"));
  }
  if (modal.id === "riskScenariosModal" && !modalReturnFocus.get(modal.id)?.isConnected) {
    const current = [...document.querySelectorAll("[data-open-risk-scenarios]")]
      .find(button => button.dataset.openRiskScenarios === (modal.dataset.riskScenarioOpenerAccount || ""));
    modalReturnFocus.set(modal.id, current || (window.matchMedia("(max-width: 760px)").matches ? $("navigationToggle") : document.querySelector('#appNavigation [data-open-financial-risk]')));
  }
  if (modal.id === "alarmRiskModal" && !modalReturnFocus.get(modal.id)?.isConnected) {
    const current = [...$("alarmsList").querySelectorAll("[data-open-risk-alarm]")].find(button => button.dataset.openRiskAlarm === modal.dataset.alarmKey);
    modalReturnFocus.set(modal.id, current || $("alarmsModal").querySelector("button[data-close]"));
  }
  if (modal.id === "instrumentEditorModal") {
    if (!modalReturnFocus.get(modal.id)?.isConnected) {
      const editButton = [...document.querySelectorAll("[data-edit-manual-security]")].find(button => button.dataset.editManualSecurity === state.editingManualSecurityId);
      modalReturnFocus.set(modal.id, editButton || $("newManualSecurity"));
    }
    clearManualSecurityForm();
  }
  if (modal.id === "brokerEditorModal") {
    if (!modalReturnFocus.get(modal.id)?.isConnected) {
      const editButton = [...document.querySelectorAll(".broker-row-actions [data-edit-broker]")].find((button) => button.dataset.editBroker === state.editingBrokerId);
      modalReturnFocus.set(modal.id, editButton || $("newBroker"));
    }
    clearBrokerForm();
  }
  if (modal.id === "transactionEntryModal") {
    if (state.transactionEntry) state.transactionEntry.version += 1;
    clearSecurityForm();
  }
  if (modal.id === "familyMemberModal") {
    if (state.familyMemberSaving) return;
    $("familyModal").inert = false;
    $("familyModal").removeAttribute("aria-hidden");
    if (!modalReturnFocus.get(modal.id)?.isConnected) {
      const editButton = [...document.querySelectorAll("[data-edit-family-member]")]
        .find((button) => button.dataset.editFamilyMember === state.editingFamilyMemberId);
      modalReturnFocus.set(modal.id, editButton || $("newFamilyMember"));
    }
    clearFamilyMemberForm();
    renderFamilyMemberEditor();
  }
  if (modal.id === "tradeHistoryDetailModal") {
    $("positionsModal").inert = false;
    $("positionsModal").removeAttribute("aria-hidden");
  }
  modal.hidden = true;
  modal.querySelector(".modal-home-link")?.remove();
  if (modal.id === "accountsModal" && state.returnToEmployeeOptionsAfterAccount) {
    state.returnToEmployeeOptionsAfterAccount = false;
  }
  const returnFocus = modalReturnFocus.get(modal.id);
  modalReturnFocus.delete(modal.id);
  const fallbackSelector = modal.id === "reportsModal" && returnFocus?.id === "portfolioCardReport" ? "#portfolioCardReport"
    : modal.id === "countryRatingsModal" ? "#openCountryRatings" : modal.id === "securitiesModal" && employeeOptionsWorkflowActive()
    ? '[data-modal="securitiesModal"][data-securities-workflow="employee-options"]'
    : modal.id === "transactionEntryModal" ? "#newSecurityTransaction" : `[data-modal="${modal.id}"]`;
  requestAnimationFrame(() => {
    // A previous close must not take focus from a reopened or newer dialog.
    if (!modal.hidden) return;
    const focusTarget = returnFocus?.isConnected ? returnFocus : document.querySelector(fallbackSelector);
    const activeModal = [...document.querySelectorAll(".modal:not([hidden])")].at(-1);
    if (activeModal && focusTarget?.closest(".modal:not([hidden])") !== activeModal) return;
    if (focusTarget instanceof HTMLElement) {
      const parentMenu = focusTarget.closest("details");
      if (parentMenu && !parentMenu.open) parentMenu.open = true;
      focusTarget.focus({ preventScroll: ["tradeHistoryDetailModal", "securityDetailModal", "alarmRiskModal", "accountCashModal", "dataGapsModal", "priceEntryModal"].includes(modal.id) });
    }
  });
}

document.addEventListener("keydown", (event) => {
  const authOverlay = $("authOverlay");
  if (authOverlay && !authOverlay.hidden) {
    if (event.key === "Escape" && !$("passwordChangeForm").hidden && !state.auth.forcedPasswordChange) {
      event.preventDefault();
      hideAuthOverlay();
    } else if (event.key === "Tab") {
      const controls = [...authOverlay.querySelectorAll('button:not([disabled]), input:not([disabled]), select:not([disabled])')]
        .filter((control) => control.getClientRects().length > 0);
      const index = controls.indexOf(document.activeElement);
      if (controls.length && (index === -1 || (event.shiftKey && index === 0) || (!event.shiftKey && index === controls.length - 1))) {
        event.preventDefault();
        controls[event.shiftKey ? controls.length - 1 : 0].focus();
      }
    }
    return;
  }
  if (event.target.id === "query" && event.key === "Enter") {
    event.preventDefault();
    applyFilter();
    return;
  }

  if (event.key === "Escape") {
    const openHelp = [...document.querySelectorAll(".outlook-help-description:not([hidden])")];
    if (openHelp.length) {
      event.preventDefault();
      openHelp.forEach((panel) => setCompanyOutlookHelpVisible(panel.closest(".outlook-help"), false));
      return;
    }
  }
  if (moveWorkspaceTab(event, "[data-research-tab]") || moveWorkspaceTab(event, "[data-dividends-tab]")) return;

  const activeModal = [...document.querySelectorAll(".modal:not([hidden])")].at(-1);
  if (!activeModal) {
    if (event.key === "Escape") {
      const menu = event.target.closest?.(".nav-menu[open]") || document.querySelector(".nav-menu[open]");
      if (menu) {
        event.preventDefault();
        menu.open = false;
        menu.querySelector("summary")?.focus();
      } else if (window.matchMedia("(max-width: 760px)").matches && $("appNavigation")?.classList.contains("is-expanded")) {
        event.preventDefault();
        setMobileNavigation(false);
        $("navigationToggle")?.focus();
      }
    }
    return;
  }
  if (event.key === "Escape") {
    event.preventDefault();
    closeModal(activeModal);
    return;
  }
  if (event.key !== "Tab") return;
  const focusable = [...activeModal.querySelectorAll('button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), summary, [href], [tabindex]:not([tabindex="-1"])')]
    .filter((element) => element.getClientRects().length > 0);
  if (!focusable.length) return;
  const currentIndex = focusable.indexOf(document.activeElement);
  if (currentIndex === -1) {
    event.preventDefault();
    focusable[event.shiftKey ? focusable.length - 1 : 0].focus();
  } else if (event.shiftKey && currentIndex === 0) {
    event.preventDefault();
    focusable.at(-1).focus();
  } else if (!event.shiftKey && currentIndex === focusable.length - 1) {
    event.preventDefault();
    focusable[0].focus();
  }
});

document.addEventListener("click", (event) => {
  if (event.target.closest("[data-show-saved-rules]")) {
    $("savedRulesTitle").scrollIntoView({ block: "start" });
    $("savedRulesTitle").focus({ preventScroll: true });
    return;
  }
  if (event.target.closest("#navigationToggle")) {
    setMobileNavigation($("navigationToggle").getAttribute("aria-expanded") !== "true");
    return;
  }
  if (event.target.closest("[data-dashboard-home]")) {
    event.preventDefault();
    returnToDashboard();
    return;
  }
  const tradeDetail = event.target.closest("[data-trade-history-details]");
  if (tradeDetail) {
    openTradeHistoryDetails(tradeDetail.dataset.tradeHistoryDetails, tradeDetail);
    return;
  }
  const positionSort = event.target.closest("[data-position-sort]");
  if (positionSort) {
    setPositionColumnSort(positionSort.dataset.positionSort);
    return;
  }
  if (event.target.closest("[data-reset-position-filters]")) {
    resetPositionFilters();
    return;
  }
  const tradePage = event.target.closest("[data-trade-history-page]");
  if (tradePage) {
    state.tradeHistoryPage += Number(tradePage.dataset.tradeHistoryPage);
    renderTradeHistory();
    $("tradeHistoryTitle").scrollIntoView({ block: "nearest" });
    return;
  }
  const actionHelpSummary = event.target.closest(".row-action-help summary");
  if (actionHelpSummary) {
    requestAnimationFrame(() => {
      const help = actionHelpSummary.parentElement;
      if (!help?.open) return;
      const popover = help.querySelector(".row-action-help-popover");
      const scrollContainer = help.closest(".management-list");
      help.classList.remove("open-up");
      if (popover && scrollContainer) {
        const availableBelow = scrollContainer.getBoundingClientRect().bottom - actionHelpSummary.getBoundingClientRect().bottom;
        help.classList.toggle("open-up", availableBelow < popover.offsetHeight + 10);
      }
      actionHelpSummary.scrollIntoView({ block: "nearest", behavior: "smooth" });
    });
  }

  const gapTrigger = event.target.closest("[data-data-gaps-scope]");
  if (gapTrigger) {
    openDataGaps(gapTrigger.dataset.dataGapsScope, gapTrigger);
    return;
  }
  const modalTrigger = event.target.closest("[data-modal]");
  const modalId = modalTrigger?.dataset.modal;
  if (modalId) {
    if (modalTrigger.dataset.researchSection) setResearchSection(modalTrigger.dataset.researchSection);
    if (modalId === "securitiesModal") setSecuritiesWorkflow(modalTrigger.dataset.securitiesWorkflow || "general");
    const mobileNavigation = modalTrigger.closest("#appNavigation") && window.matchMedia("(max-width: 760px)").matches;
    openModal(modalId, mobileNavigation ? $("navigationToggle") : modalTrigger, {
      targetId: modalTrigger.dataset.modalTarget || "",
      focusId: modalTrigger.dataset.modalFocus || "",
      dividendsSection: modalTrigger.dataset.dividendsSection || "calendar",
      expenseSection: modalTrigger.dataset.expenseSection,
    });
    if (mobileNavigation) setMobileNavigation(false);
  }

  const userEnabledButton = event.target.closest("[data-user-enabled]");
  if (userEnabledButton) {
    setUserEnabled(userEnabledButton.dataset.userEnabled, userEnabledButton.dataset.enabled === "true")
      .catch((error) => { $("usersStatus").textContent = `Error: ${error.message}`; });
  }

  const deleteUserButton = event.target.closest("[data-delete-user]");
  if (deleteUserButton) {
    removeUser(deleteUserButton.dataset.deleteUser)
      .catch((error) => { $("usersStatus").textContent = `Error: ${error.message}`; });
  }

  const settingsSection = event.target.closest("[data-settings-section]")?.dataset.settingsSection;
  if (settingsSection) setSettingsSection(settingsSection);

  if (event.target.id === "cancelFullRestore") clearFullRestorePreview();
  if (event.target.id === "runFullRestore") {
    restoreFullBackup().catch((error) => { $("settingsStatus").textContent = `Error: ${error.message}`; });
  }

  const employeeWizardStep = Number(event.target.closest("[data-employee-guide-step]")?.dataset.employeeGuideStep || 0);
  if (employeeWizardStep && employeeWizardStep <= state.employeeOptionWizardMaxStep) {
    if (employeeWizardStep === 3) renderEmployeeWizardReview();
    setEmployeeOptionGuideStep(employeeWizardStep);
    requestAnimationFrame(() => employeeWizardFirstField(employeeWizardStep)?.focus());
  }

  const editEmployeeGrantId = event.target.closest("[data-edit-employee-option-grant]")?.dataset.editEmployeeOptionGrant;
  if (editEmployeeGrantId) editEmployeeOptionGrant(editEmployeeGrantId);

  const deleteEmployeeGrantId = event.target.closest("[data-delete-employee-option-grant]")?.dataset.deleteEmployeeOptionGrant;
  if (deleteEmployeeGrantId) deleteEmployeeOptionGrant(deleteEmployeeGrantId);

  if (event.target.id === "createEsopAccountFromOptions") {
    state.returnToEmployeeOptionsAfterAccount = true;
    closeModal($("securitiesModal"));
    openModal("accountsModal", event.target);
    setAccountsTab("new");
    $("localAccountType").value = "ESOP";
    setStatusMessage("accountsStatus", "Create an ESOP account for your employee stock option grants.");
    requestAnimationFrame(() => $("localUsername")?.focus());
  }

  const dividendsTab = event.target.closest("[data-dividends-tab]")?.dataset.dividendsTab;
  if (dividendsTab) setDividendsSection(dividendsTab);

  const researchTab = event.target.closest("[data-research-tab]")?.dataset.researchTab;
  if (researchTab) setResearchSection(researchTab);

  const macroScenario = event.target.closest("[data-macro-scenario]")?.dataset.macroScenario;
  if (macroScenario && window.PortfolioScenarioModel?.WORKFLOWS.some((item) => item.id === macroScenario)) {
    state.macroScenarioSettings.selected = macroScenario;
    if (!macroResearch.pending && !macroResearch.result) {
      macroResearch.scope = window.PortfolioScenarioModel.SCENARIOS.some(({ id }) => id === macroScenario) ? "fed" : macroScenario;
    }
    saveMacroScenarioSettings();
    renderMacroScenario();
  }
  if (event.target.id === "resetMacroScenario") resetMacroScenario();
  if (event.target.id === "retryMacroResearch") runMacroProbabilityResearch(true);
  if (event.target.id === "runMacroProbabilityResearch") runMacroProbabilityResearch();

  const investigateSignal = event.target.closest("[data-investigate-signal]")?.dataset.investigateSignal;
  if (investigateSignal) {
    investigateAlertSignal(investigateSignal).catch((error) => {
      $("companyOutlookStatus").textContent = `Error: ${error.message}`;
    });
  }

  const alertChartButton = event.target.closest("[data-alert-chart]");
  if (alertChartButton) {
    openAlertSignalChart(alertChartButton.dataset.alertChart, alertChartButton).catch((error) => {
      $("alertStatus").textContent = `Error: ${error.message}`;
    });
  }

  const dismissSignalButton = event.target.closest("[data-dismiss-alert-signal]");
  if (dismissSignalButton) dismissAlertSignal(dismissSignalButton.dataset.dismissAlertSignal, dismissSignalButton.dataset.dismissAlertType, dismissSignalButton);

  const editAlertId = event.target.closest("[data-edit-alert]")?.dataset.editAlert;
  if (editAlertId) editAlertRule(editAlertId);

  const toggleAlertId = event.target.closest("[data-toggle-alert]")?.dataset.toggleAlert;
  if (toggleAlertId) {
    toggleAlertRule(toggleAlertId).catch((error) => { $("alertStatus").textContent = `Error: ${error.message}`; });
  }

  const runAlertButton = event.target.closest("[data-run-alert]");
  const runAlertId = runAlertButton?.dataset.runAlert;
  if (runAlertId) runAlertRule(runAlertId, runAlertButton).catch((error) => { $("alertStatus").textContent = `Error: ${error.message}`; });

  const deleteAlertId = event.target.closest("[data-delete-alert]")?.dataset.deleteAlert;
  if (deleteAlertId) {
    deleteAlertRule(deleteAlertId).catch((error) => { $("alertStatus").textContent = `Error: ${error.message}`; });
  }

  const removeAlertConditionIndex = event.target.closest("[data-remove-alert-condition]")?.dataset.removeAlertCondition;
  if (removeAlertConditionIndex !== undefined) removeAlertCondition(Number(removeAlertConditionIndex));

  if (event.target.closest("[data-add-alert-condition]")) addAlertCondition();

  const marketReportSymbol = event.target.closest("[data-open-market-report]")?.dataset.openMarketReport;
  if (marketReportSymbol) {
    closeModal($("marketModal"));
    setResearchSection("finance");
    openModal("researchModal");
    $("financeReportSymbol").value = cleanSecuritySymbol(marketReportSymbol);
    loadFinanceReport().catch((error) => { $("financeReportStatus").textContent = `Error: ${error.message}`; });
  }

  const dividendAlarmId = event.target.closest("[data-open-dividend-alarm]")?.dataset.openDividendAlarm;
  if (dividendAlarmId) openDividendAlarm(dividendAlarmId);

  if (event.target.id === "runMacroMonitor") updateMacroMonitor(true);
  const monitorLink = event.target.closest("[data-open-macro-monitor]");
  if (monitorLink) {
    openModal("macroScenarioModal", monitorLink);
    $("macroMonitorPanel").open = true;
    $("macroMonitorPanel").querySelector("summary").focus();
  }
  const macroAlarm = event.target.closest("[data-open-macro-alarm]");
  if (macroAlarm && state.macroScenarioSettings) {
    const alarm = macroMonitorAlarms().find(({ key }) => key === macroAlarm.dataset.openMacroAlarm);
    if (!alarm) return;
    if (!$("alarmsModal").hidden) closeModal($("alarmsModal"));
    state.macroScenarioSettings.selected = alarm.scenario;
    openModal("macroScenarioModal");
    const details = $("macroMonitorSelectedAlert");
    details.hidden = false;
    const snapshot = alarm.snapshot;
    const sources = (snapshot.evidence || []).flatMap(({ url }) => {
      try {
        const source = new URL(url);
        return source.protocol === "https:" ? [`<a href="${esc(source.href)}" target="_blank" rel="noopener noreferrer">${esc(source.hostname)}</a>`] : [];
      } catch { return []; }
    });
    const weights = [
      `${t("Outcome chance")} ${macroPercent(snapshot.probability, 2)}`,
      `${t("Impact assumption")} ${macroPercent(snapshot.magnitude, 2)}`,
      `${t("Impact threshold")} ${fmt(snapshot.threshold, 2)}%`,
    ];
    details.innerHTML = `<h3>${esc(t("Saved macro check"))} · ${esc(t(alarmAppearance(alarm).label))}</h3>
      <p>${esc(alarm.body)}</p><p>${esc(alarm.meta)} · ${esc(formatDateTime(snapshot.checked_at))}</p>
      <p>${esc(weights.join(" · "))}</p>
      ${Object.entries(snapshot.ai_assumptions || {}).map(([scope, estimate]) => `<div><b>${esc(macroResearchLabel(scope))}</b>${macroResearchEvidence(estimate)}</div>`).join("")}
      ${sources.length ? `<p>${[...new Set(sources)].join(" · ")}</p>` : ""}`;
  }

  const maturityAlarm = event.target.closest("[data-open-maturity-alarm]");
  if (maturityAlarm) openBondMaturityAlarm(maturityAlarm.dataset.openMaturityAlarm, maturityAlarm).catch(() => { $("positionTransactionStatus").textContent = t("Could not load transaction history. Reopen the alarm to retry."); });

  const vestingAlarmId = event.target.closest("[data-open-vesting-alarm]")?.dataset.openVestingAlarm;
  if (vestingAlarmId) openVestingAlarm(vestingAlarmId);

  const signalAlarm = event.target.closest("[data-open-signal-alarm]");
  if (signalAlarm) openSignalAlarm(signalAlarm.dataset.openSignalAlarm, signalAlarm.dataset.alarmSignalType);
  const riskScenarioOpener = event.target.closest("[data-open-risk-scenarios]");
  if (riskScenarioOpener) openRiskScenarios(riskScenarioOpener.dataset.openRiskScenarios, riskScenarioOpener);
  const riskAlarmKey = event.target.closest("[data-open-risk-alarm]")?.dataset.openRiskAlarm;
  if (riskAlarmKey) openRiskAlarm(riskAlarmKey);

  const accountTab = event.target.closest("[data-account-tab]")?.dataset.accountTab;
  if (accountTab) setAccountsTab(accountTab);

  const longTermView = event.target.closest("[data-long-term-view]")?.dataset.longTermView;
  if (longTermView) {
    state.longTermView = longTermView;
    localStorage.setItem(DASHBOARD_LONG_TERM_STORAGE_KEY, longTermView);
    saveDashboardSettings();
    renderAnalytics(state.items || []);
  }

  const industryClassificationButton = event.target.closest("[data-classify-industry-symbol]");
  if (industryClassificationButton) {
    openIndustryClassification(
      industryClassificationButton.dataset.classifyIndustrySymbol,
      industryClassificationButton.dataset.classifyIndustryMarket,
      industryClassificationButton,
    );
  }

  const exposureButton = event.target.closest("[data-edit-security-exposure-symbol]");
  if (exposureButton) {
    openSecurityExposure(exposureButton.dataset.editSecurityExposureSymbol, exposureButton.dataset.editSecurityExposureMarket, exposureButton);
  }
  if (event.target.closest("[data-remove-exposure-currency]")) {
    event.target.closest(".exposure-currency-row")?.remove();
    updateSecurityExposureCurrencyState();
  }

  if (event.target.matches("[data-close]")) {
    closeModal(event.target.closest(".modal"));
  }

  const bannerMoveButton=event.target.closest("[data-move-banner]");
  if(bannerMoveButton)moveBannerItem(Number(bannerMoveButton.dataset.moveBanner),Number(bannerMoveButton.dataset.bannerStep));

  const removeIndex = event.target.closest("[data-remove-banner]")?.dataset.removeBanner;
  if (removeIndex !== undefined) {
    state.bannerItems.splice(Number(removeIndex), 1);
    saveBannerItems();
    renderBannerSettings();
    resolveBannerItems().catch(() => { if (typeof bannerInstrumentStatus === "function") bannerInstrumentStatus("The banner was saved, but quotes could not load. Refresh to retry."); });
  }

  const predictionId = event.target.closest("[data-evaluate-company-outlook]")?.dataset.evaluateCompanyOutlook;
  if (predictionId) {
    evaluateCompanyOutlookPrediction(predictionId).catch((error) => {
      $("companyOutlookStatus").textContent = `Error: ${error.message}`;
    });
  }

  const deletePrediction = event.target.closest("[data-delete-company-outlook]");
  if (deletePrediction) {
    deleteCompanyOutlookPrediction(deletePrediction.dataset.deleteCompanyOutlook, deletePrediction.dataset.predictionSymbol).catch((error) => {
      $("companyOutlookStatus").textContent = `Error: ${error.message}`;
    });
  }

  const accountId = event.target.closest("[data-delete-account]")?.dataset.deleteAccount;
  if (accountId) {
    removeLocalAccount(accountId).catch((error) => {
      setStatusMessage("accountsStatus", `Error: ${error.message}`);
    });
  }

  const securityDetailButton = event.target.closest("[data-security-detail-symbol]");
  if (securityDetailButton) {
    openSecurityDetail(securityDetailButton.dataset).catch((error) => {
      $("status").textContent = `Error: ${error.message}`;
    });
  }

  const positionHistoryButton = event.target.closest("[data-position-history-symbol]");
  if (positionHistoryButton) {
    openPositionTransactionHistory(positionHistoryButton.dataset, positionHistoryButton).catch((error) => {
      $("positionTransactionsRows").innerHTML = `<tr><td colspan="8" class="empty-cell">Error: ${esc(error.message)}</td></tr>`;
    });
  }

  const editPositionTransactionId = event.target.closest("[data-edit-position-transaction]")?.dataset.editPositionTransaction;
  if (editPositionTransactionId) editPositionTransaction(editPositionTransactionId);

  if (event.target.id === "cancelPositionTransactionEdit") {
    clearPositionTransactionForm("Transaction edit cancelled");
  }

  const securityChartPeriod = event.target.closest("[data-security-chart-period]")?.dataset.securityChartPeriod;
  if (event.target.closest("#retrySecurityHistory")) loadSecurityDetail();
  if (securityChartPeriod) {
    state.securityChartPeriod = securityChartPeriod;
    state.securityChartStartDate = startDateForPeriod(securityChartPeriod);
    resetSecurityChartZoom({ render: false });
    if ($("securityChartStartDate")) $("securityChartStartDate").value = state.securityChartStartDate;
    loadSecurityDetail().catch((error) => { $("securityDetailStatus").textContent = `Error: ${error.message}`; });
  }

  const securityChartMode = event.target.closest("[data-security-chart-mode]")?.dataset.securityChartMode;
  if (securityChartMode) {
    state.securityChartMode = securityChartMode === "candles" ? "candles" : "line";
    renderSecurityChart();
  }

  const securityChartZoom = event.target.closest("[data-security-chart-zoom]")?.dataset.securityChartZoom;
  if (securityChartZoom === "in") zoomSecurityChart(0.72, 0.5);
  if (securityChartZoom === "out") zoomSecurityChart(1.35, 0.5);
  if (securityChartZoom === "earlier") panSecurityChart(-1);
  if (securityChartZoom === "later") panSecurityChart(1);
  if (securityChartZoom === "reset") resetSecurityChartZoom();

  if (event.target.id === "openFocusedPrices" && state.securityDetail) {
    openPriceHistoryForSecurity({
      securityDetailSymbol: state.securityDetail.symbol,
      securityDetailMarketKey: state.securityDetail.market_key,
      securityDetailStockMarket: state.securityDetail.stock_market,
      securityDetailProvider: state.securityDetail.data_provider,
      securityDetailAsset: state.securityDetail.asset_class,
      securityDetailCurrency: state.securityDetail.currency,
      securityDetailLocation: state.securityDetail.location,
    });
  }

  const equityPriceTrigger = event.target.closest("[data-price-history-symbol]");
  if (equityPriceTrigger) openPriceHistoryForSecurity(equityPriceTrigger.dataset, equityPriceTrigger);
  const referenceTrigger = event.target.closest("[data-bond-reference]");
  if (referenceTrigger) loadBondReference(referenceTrigger.dataset.bondReference);
  const earlierReference = event.target.closest("[data-bond-reference-earlier]");
  if (earlierReference) loadBondReference(earlierReference.dataset.bondReferenceEarlier, { refresh: false, dateTo: earlierReference.dataset.referenceTo });
  const latestReference = event.target.closest("[data-bond-reference-latest]");
  if (latestReference) loadBondReference(latestReference.dataset.bondReferenceLatest, { refresh: false, dateTo: todayString() });

  if (event.target.closest("[data-clear-price-focus]")) {
    state.priceFocus = null;
    renderPriceFocusBar();
    renderBondReference("prices");
    loadLocalPrices();
  }

  const securityId = event.target.closest("[data-delete-security]")?.dataset.deleteSecurity;
  if (securityId) {
    api(`/api/local/securities/${securityId}`, { method: "DELETE" })
      .then(() => Promise.all([loadLocalSecurities(), loadPortfolio()]))
      .catch((error) => { $("securityStatus").textContent = `Error: ${error.message}`; });
  }

  if (event.target.closest("#newSecurityTransaction")) openTransactionEntry();
  const editSecurityId = event.target.closest("[data-edit-security]")?.dataset.editSecurity;
  if (editSecurityId) openTransactionEntry({ transactionId: editSecurityId, returnFocus: event.target.closest("[data-edit-security]") });

  const editAccountId = event.target.closest("[data-edit-account]")?.dataset.editAccount;
  if (editAccountId) {
    editLocalAccount(editAccountId);
  }

  const addSkippedAccount = event.target.closest("[data-add-skipped-account]")?.dataset.addSkippedAccount;
  if (addSkippedAccount !== undefined) prepareSkippedImportAccount(addSkippedAccount);

  const fixSkippedAccount = event.target.closest("[data-fix-skipped-account]")?.dataset.fixSkippedAccount;
  if (fixSkippedAccount !== undefined) prepareSkippedImportAccount(fixSkippedAccount);

  const editManualSecurityId = event.target.closest("[data-edit-manual-security]")?.dataset.editManualSecurity;
  if (editManualSecurityId) editManualSecurity(editManualSecurityId);

  if (event.target.id === "cancelManualSecurityEdit") closeModal($("instrumentEditorModal"));

  const manualSecurityId = event.target.closest("[data-delete-manual-security]")?.dataset.deleteManualSecurity;
  if (manualSecurityId) {
    api(`/api/local/manual-securities/${manualSecurityId}`, { method: "DELETE" })
      .then(() => Promise.all([loadManualSecurities(), loadPortfolio()]))
      .catch((error) => { $("manualSecurityListStatus").textContent = `${optionLabel("Error")}: ${error.message}`; });
  }

  const useManualSecurityId = event.target.closest("[data-use-manual-security]")?.dataset.useManualSecurity;
  if (useManualSecurityId && canWrite()) {
    const item = instrumentById(useManualSecurityId);
    if (item?.instrument_type === "EMPLOYEE_STOCK_OPTION" && !$("instrumentCatalogModal").hidden) {
      editManualSecurity(useManualSecurityId);
    } else if (!$("instrumentCatalogModal").hidden) {
      closeModal($("instrumentCatalogModal"));
      setSecuritiesWorkflow("general");
      openModal("securitiesModal", document.querySelector('[data-modal="securitiesModal"]'), { instrumentId: useManualSecurityId });
    } else {
      if (item?.instrument_type !== "EMPLOYEE_STOCK_OPTION") {
        openTransactionEntry({ instrumentId: useManualSecurityId, returnFocus: event.target.closest("[data-use-manual-security]") });
      } else {
        applyInstrumentToForm(item, "security");
        $("securityKnownInstrument").value = useManualSecurityId;
      }
      if (item?.instrument_type === "EMPLOYEE_STOCK_OPTION") {
        setEmployeeOptionGuideStep(2);
        requestAnimationFrame(() => {
          $("accountTransactionSection")?.scrollIntoView({ block: "start", behavior: "smooth" });
          $("securityQuantity")?.focus({ preventScroll: true });
        });
      }
    }
  }

  const listingSecurityId = event.target.closest("[data-link-employee-listing]")?.dataset.linkEmployeeListing;
  if (listingSecurityId) openEmployeeListing(listingSecurityId);

  const exerciseSecurityId = event.target.closest("[data-exercise-employee-option]")?.dataset.exerciseEmployeeOption;
  if (exerciseSecurityId) openEmployeeExercise(exerciseSecurityId);

  const priceId = event.target.closest("[data-delete-price]")?.dataset.deletePrice;
  if (priceId) {
    api(`/api/local/prices/${priceId}`, { method: "DELETE" }).then(() => Promise.all([loadLocalPrices(), loadSecurityDetail(), loadPortfolio()]));
  }

  const editSnapshot = event.target.closest("[data-edit-history-snapshot]");
  if (editSnapshot) {
    $("historyAccount").value = editSnapshot.dataset.historyAccount || "";
    setDateField("historyDate", editSnapshot.dataset.historyDate || todayString());
    $("historyValue").value = editSnapshot.dataset.historyValue || "";
    $("historyCash").value = editSnapshot.dataset.historyCash || "";
    $("historyProfit").value = editSnapshot.dataset.historyProfit || "";
    $("historyProfitPercent").value = editSnapshot.dataset.historyProfitPercent || "";
    $("historyStatus").textContent = "Editing selected history point";
  }

  const deleteSnapshot = event.target.closest("[data-delete-history-snapshot]");
  if (deleteSnapshot) {
    const account = deleteSnapshot.dataset.historyAccount;
    const day = deleteSnapshot.dataset.historyDate;
    api(`/api/local/account-snapshots/${encodeURIComponent(account)}/${encodeURIComponent(day)}`, { method: "DELETE" })
      .then(() => Promise.all([loadReports(), loadPortfolio()]));
  }

  const fundId = event.target.closest("[data-delete-fund]")?.dataset.deleteFund;
  if (fundId) {
    api(`/api/local/funds/${fundId}`, { method: "DELETE" }).then(loadFunds);
  }

  const fundHistoryId = event.target.closest("[data-fund-history]")?.dataset.fundHistory;
  if (fundHistoryId) {
    openFundAmountHistory(fundHistoryId).catch((error) => { $("fundStatus").textContent = `Error: ${error.message}`; });
  }

  const editFundHistoryId = event.target.closest("[data-edit-fund-history]")?.dataset.editFundHistory;
  if (editFundHistoryId) editFundAmountHistory(editFundHistoryId);

  const deleteFundHistoryId = event.target.closest("[data-delete-fund-history]")?.dataset.deleteFundHistory;
  if (deleteFundHistoryId) {
    deleteFundAmountHistory(deleteFundHistoryId).catch((error) => { $("fundHistoryStatus").textContent = `Error: ${error.message}`; });
  }

  const editFundId = event.target.closest("[data-edit-fund]")?.dataset.editFund;
  if (editFundId) {
    editFund(editFundId);
  }

  const familyMemberId = event.target.closest("[data-delete-family-member]")?.dataset.deleteFamilyMember;
  if (familyMemberId) {
    deleteFamilyMember(familyMemberId);
  }

  const editFamilyMemberId = event.target.closest("[data-edit-family-member]")?.dataset.editFamilyMember;
  if (editFamilyMemberId) {
    editFamilyMember(editFamilyMemberId, event.target.closest("[data-edit-family-member]"));
  }

  const brokerId = event.target.closest("[data-delete-broker]")?.dataset.deleteBroker;
  if (brokerId) {
    api(`/api/local/brokers/${brokerId}`, { method: "DELETE" })
      .then(loadBrokers)
      .catch(() => setBrokerStatus("Could not remove broker. It may still be linked to an account. Reopen Brokers to refresh the list."));
  }

  const editBrokerId = event.target.closest("[data-edit-broker]")?.dataset.editBroker;
  if (editBrokerId) {
    editBroker(editBrokerId, event.target.closest("[data-edit-broker]"));
  }

  const localPersonIndex = event.target.closest("[data-delete-local-person]")?.dataset.deleteLocalPerson;
  if (localPersonIndex !== undefined) {
    state.localAccountPersons.splice(Number(localPersonIndex), 1);
    renderPersonLists();
  }

  const editPersonIndex = event.target.closest("[data-delete-edit-person]")?.dataset.deleteEditPerson;
  if (editPersonIndex !== undefined) {
    state.editAccountPersons.splice(Number(editPersonIndex), 1);
    renderPersonLists();
  }

  const periodIndex = event.target.closest("[data-delete-pension-period]")?.dataset.deletePensionPeriod;
  if (periodIndex !== undefined) {
    const scenario = activePensionScenario();
    if (scenario) scenario.income_periods.splice(Number(periodIndex), 1);
    invalidatePensionSimulation();
    renderPensionScenarios();
    renderPensionPeriods();
    renderFundsOverview();
    if (scenario) $("pensionPeriodStatus").textContent = pensionScenarioScheduleIssue(scenario);
  }

  const rateIndex = event.target.closest("[data-delete-pension-rate]")?.dataset.deletePensionRate;
  if (rateIndex !== undefined) {
    const scenario = activePensionScenario();
    if (scenario) scenario.return_periods.splice(Number(rateIndex), 1);
    invalidatePensionSimulation();
    renderPensionScenarios();
    renderPensionRates();
    renderFundsOverview();
    if (scenario) $("pensionPeriodStatus").textContent = pensionScenarioScheduleIssue(scenario);
  }

  if (event.target.id === "pensionStopWorkNow") {
    stopPensionWorkNow();
  }

  const scheduleScenarioIndex = event.target.closest("[data-schedule-pension-scenario]")?.dataset.schedulePensionScenario;
  if (scheduleScenarioIndex !== undefined) {
    openPensionPeriodModal(Number(scheduleScenarioIndex));
  }

  const editScenarioIndex = event.target.closest("[data-edit-pension-scenario]")?.dataset.editPensionScenario;
  if (editScenarioIndex !== undefined) {
    editPensionScenario(Number(editScenarioIndex));
  }

  const scenarioIndex = event.target.closest("[data-delete-pension-scenario]")?.dataset.deletePensionScenario;
  if (scenarioIndex !== undefined) {
    const removed = Number(scenarioIndex);
    const scenario = state.pensionScenarios[removed];
    if (!scenario || !confirm(optionLabel("Remove this scenario? Its salary and return periods will also be deleted."))) return;
    state.pensionScenarios.splice(removed, 1);
    if (state.activePensionScenarioIndex === removed) {
      state.activePensionScenarioIndex = null;
    } else if (Number.isInteger(state.activePensionScenarioIndex) && state.activePensionScenarioIndex > removed) {
      state.activePensionScenarioIndex -= 1;
    }
    invalidatePensionSimulation();
    renderPensionScenarios();
    renderPensionPeriods();
    renderFundsOverview();
    $("pensionSimulationStatus").textContent = "Scenario removed";
  }

  const moveButton = event.target.closest("[data-dashboard-move]");
  if (moveButton) {
    moveDashboardWidget(moveButton.dataset.dashboardMove, Number(moveButton.dataset.direction || 0));
  }

  const placementButton = event.target.closest("[data-dashboard-set-view]");
  if (placementButton) {
    setDashboardWidgetView(placementButton.dataset.dashboardSetView, placementButton.dataset.view);
  }

  const areaButton = event.target.closest("[data-dashboard-area]");
  if (areaButton) {
    setDashboardArea(areaButton.dataset.dashboardArea);
  }

  const modeButton = event.target.closest("[data-dashboard-mode]");
  if (modeButton) {
    setDashboardMode(modeButton.dataset.dashboardMode);
  }

  const backupDownload = event.target.closest("[data-download-backup]")?.dataset.downloadBackup;
  if (backupDownload) {
    downloadBackup(backupDownload).catch((error) => { $("settingsStatus").textContent = `Error: ${error.message}`; });
  }
});

document.addEventListener("change", (event) => {
  if (event.target.id === "alertRuleFilter") {
    state.alertRuleFilter = event.target.value;
    if (state.alertData) renderAlerts(state.alertData, { signalsOnly: true });
    $("alertsSignals").scrollTop = 0;
    return;
  }
  const alertMetricSelect = event.target.closest("[data-alert-condition-metric]");
  if (alertMetricSelect) updateAlertConditionGuidance(alertMetricSelect.closest("[data-alert-condition]"));
  if (event.target.id === "macroAiCase") {
    window.PortfolioScenarioModel.setAssumptionCase(state.macroScenarioSettings, event.target.value);
    saveMacroScenarioSettings();
    renderMacroScenario();
  }
  if (event.target.id === "macroResearchScope") {
    macroResearch.scope = event.target.value;
    macroResearch.outcomes = {};
    renderMacroResearch();
  }
  if (["macroPriorIncrease", "macroPriorDecrease", "macroPriorUnchanged", "macroLocalTrigger"].includes(event.target.id)
    || event.target.matches("[data-macro-node], [data-macro-trigger-prior], [data-macro-impact]")) {
    updateMacroScenarioProbability(event.target);
  }
  if (event.target.id === "confirmFullRestoreRisk") {
    const restoreButton = $("runFullRestore");
    if (restoreButton) restoreButton.disabled = !event.target.checked;
  }
  if (event.target.id === "employeeWizardCompanyStatus") toggleEmployeeWizardCompanyFields();
  if (event.target.id === "employeeWizardCompany") syncEmployeeWizardIssuerFromCompany();
  if (event.target.id === "employeeWizardLocation") syncCurrencyFromLocation("employeeWizardLocation", "employeeWizardCurrency");
  if (["employeeWizardVestingStyle", "employeeWizardVestingMode"].includes(event.target.id)) renderEmployeeWizardVestingPreview();
  if (event.target.id === "employeeWizardGrantDate" && !valueOf("employeeWizardVestingStart")) {
    setDateField("employeeWizardVestingStart", dateValue("employeeWizardGrantDate"));
    renderEmployeeWizardVestingPreview();
  }

  const pensionPeriodInput = event.target.closest("[data-pension-period-index][data-pension-period-field]");
  if (pensionPeriodInput) {
    const index = Number(pensionPeriodInput.dataset.pensionPeriodIndex);
    const field = pensionPeriodInput.dataset.pensionPeriodField;
    const scenario = activePensionScenario();
    const period = scenario?.income_periods?.[index];
    const numericFields = [
      "from_age", "to_age", "monthly_income", "contribution_percent", "monthly_deposit",
      "disability_coverage_percent", "spouse_survivors_coverage_percent", "children_survivors_coverage_percent",
      "survivors_capitalization_factor",
    ];
    if (period && field === "insurance_track") {
      const track = PENSION_INSURANCE_TRACKS[pensionPeriodInput.value];
      period.insurance_track = pensionPeriodInput.value;
      if (track && pensionPeriodInput.value !== "custom") {
        period.disability_coverage_percent = track.disability;
        period.spouse_survivors_coverage_percent = track.spouse;
        period.children_survivors_coverage_percent = track.children;
        if (!period.survivors_capitalization_factor) period.survivors_capitalization_factor = 200;
      }
      invalidatePensionSimulation();
      renderPensionScenarios();
      renderPensionPeriods();
      renderFundsOverview();
    } else if (period && numericFields.includes(field)) {
      period[field] = pensionPeriodInput.value === "" ? 0 : Number(pensionPeriodInput.value);
      period.insurance_track = pensionInsuranceTrackFor(period);
      invalidatePensionSimulation();
      renderPensionScenarios();
      renderPensionPeriods();
      renderFundsOverview();
    }
  }

  const pensionRateInput = event.target.closest("[data-pension-rate-index][data-pension-rate-field]");
  if (pensionRateInput) {
    const index = Number(pensionRateInput.dataset.pensionRateIndex);
    const field = pensionRateInput.dataset.pensionRateField;
    const scenario = activePensionScenario();
    if (scenario?.return_periods?.[index] && ["from_age", "to_age", "annual_return"].includes(field)) {
      scenario.return_periods[index][field] = pensionRateInput.value === "" ? "" : Number(pensionRateInput.value);
      invalidatePensionSimulation();
      renderPensionScenarios();
      renderPensionRates();
      renderFundsOverview();
    }
  }

  const accountTrendSelect = event.target.closest("[data-account-trend-select]");
  if (accountTrendSelect) {
    state.dashboard.accountTrendAccountId = accountTrendSelect.value;
    state.dashboard.accountTrendCurrencyMode = "";
    localStorage.setItem(DASHBOARD_ACCOUNT_STORAGE_KEY, accountTrendSelect.value);
    rerenderAccountValueTrend();
    saveDashboardSettings();
  }

  const accountTrendCurrency = event.target.closest("[data-account-trend-currency]");
  if (accountTrendCurrency) {
    state.dashboard.accountTrendCurrencyMode = accountTrendCurrency.value;
    rerenderAccountValueTrend();
    saveDashboardSettings();
  }

  const accountTrendDate = event.target.closest("[data-account-trend-date]");
  if (accountTrendDate) {
    const key = accountTrendDate.dataset.accountTrendDate === "from" ? "accountTrendFrom" : "accountTrendTo";
    state.dashboard[key] = parseDateInput(accountTrendDate.value) ? formatDate(accountTrendDate.value) : accountTrendDate.value;
    rerenderAccountValueTrend();
  }

  const longTermPensionToggle = event.target.closest("[data-long-term-include-pension]");
  if (longTermPensionToggle) {
    state.longTermIncludePension = longTermPensionToggle.checked;
    saveDashboardSettings();
    renderAnalytics(state.items || []);
  }

  if (event.target.id === "manualInstrumentType" || event.target.id === "manualIssuerStatus") {
    toggleManualInstrumentFields();
  }

  if (event.target.id === "manualCompanyName") {
    syncEmployeeIssuerFromCompany();
  }

  if (event.target.id === "manualGrantDate" && !dateValue("manualVestingStartDate")) {
    setDateField("manualVestingStartDate", dateValue("manualGrantDate"));
  }

  if (event.target.id === "manualSecurityLocation") {
    syncCurrencyFromLocation("manualSecurityLocation", "manualSecurityCurrency");
  }

  if (event.target.id === "brokerCountry") {
    syncCurrencyFromLocation("brokerCountry", "brokerCurrency");
  }

  if (event.target.id === "localAccountBroker") {
    applyBrokerToAccount("localAccountBroker", "localAccountLocation", "localAccountCurrency");
  }

  if (event.target.id === "editAccountBroker") {
    applyBrokerToAccount("editAccountBroker", "editAccountLocation", "editAccountCurrency");
  }

  if (["securityAccount", "securitySymbol", "securityMarket"].includes(event.target.id)) syncPriceUnitHints();

  if (event.target.id === "securityKnownInstrument") {
    applyInstrumentToForm(instrumentById(event.target.value), "security");
    toggleTransactionCompFields();
    if (employeeOptionsWorkflowActive()) setEmployeeOptionGuideStep(event.target.value ? 2 : 1);
  }

  if (event.target.id === "securityAssetClass" || event.target.id === "securityAction") {
    toggleTransactionCompFields();
  }

  if (["securityVestingStyle", "securityVestingMode"].includes(event.target.id)) {
    renderVestingSchedulePreview();
  }

  if (event.target.id === "priceKnownInstrument") {
    applyInstrumentToForm(instrumentById(event.target.value), "price");
  }
  if (["priceKnownInstrument", "priceAssetClass", "priceLocation", "priceCurrency"].includes(event.target.id)) renderPriceEntryState();

  if (event.target.id === "securityChartStartDate") {
    state.securityChartStartDate = clampedHistoryDate(event.target.value);
    resetSecurityChartZoom({ render: false });
    event.target.value = formatDate(state.securityChartStartDate);
    loadSecurityDetail().catch((error) => { $("securityDetailStatus").textContent = `Error: ${error.message}`; });
  }

  if (event.target.classList?.contains("security-sr-toggle")) {
    state.securityChartLevelPeriods = [...document.querySelectorAll(".security-sr-toggle:checked")]
      .map((input) => input.value);
    loadSecurityDetail().catch((error) => { $("securityDetailStatus").textContent = `Error: ${error.message}`; });
  }

  if (event.target.classList?.contains("security-ma-toggle")) {
    state.securityChartMaWindows = [...document.querySelectorAll(".security-ma-toggle:checked")]
      .map((input) => input.value);
    renderSecurityChart();
  }

  if (event.target.id === "simPersonSource") {
    applySimulationPerson();
    updatePensionActionStates();
  }

  if (event.target.id === "simPeriodFromMode") {
    syncPensionPeriodFromMode();
    updatePensionActionStates();
  }

  if (event.target.id === "simRateFromMode") {
    syncPensionRateFromMode();
    updatePensionActionStates();
  }

  if (event.target.id === "simInsuranceTrack") {
    syncPensionInsuranceTrack({ force: true });
    updatePensionActionStates();
  }

  if (["simDisabilityCoverage", "simSpouseSurvivorsCoverage", "simChildrenSurvivorsCoverage"].includes(event.target.id)) {
    const track = $("simInsuranceTrack");
    if (track) track.value = "custom";
    updatePensionActionStates();
  }

  if (event.target.id === "simBirthDate" && !$("simCurrentAge").value) {
    $("simCurrentAge").value = ageFromBirthDate(dateValue("simBirthDate"));
    updatePensionActionStates();
  }


  if (event.target.id === "backupEnabled") {
    syncBackupEnabledControls();
  }

  if (event.target.classList.contains("date-field")) {
    const iso = event.target.id === "securityChartStartDate"
      ? clampedHistoryDate(event.target.value)
      : parseDateInput(event.target.value);
    if (iso) event.target.value = formatDate(iso);
  }
});

document.addEventListener("input", (event) => {
  if (["securitySymbol", "securityMarket"].includes(event.target.id)) syncPriceUnitHints();
  const pensionIds = [
    "simName", "simBirthDate", "simCurrentAge", "simRetireAge", "simAmount", "simFactor",
    "simPeriodFrom", "simPeriodTo", "simPeriodIncome", "simPeriodContribution", "simPeriodDeposit",
    "simSurvivorsFactor",
    "simRateFrom", "simRateTo", "simRateAnnual",
  ];
  if (pensionIds.includes(event.target.id)) updatePensionActionStates();
  if (["fundKind", "fundPensionId", "fundAmount"].includes(event.target.id)) updateFundActionStates();
  if (["outlookSymbol", "outlookAsOfDate"].includes(event.target.id) && event.target.value.trim()) {
    event.target.removeAttribute("aria-invalid");
  }
  if ([
    "securityQuantity", "securityVestingStartDate", "securityVestingDuration", "securityVestingCliffMonths",
    "securityVestingCliffValue", "securityVestingInterval", "securityVestingInstallmentValue",
  ].includes(event.target.id)) renderVestingSchedulePreview();
  if ([
    "employeeWizardQuantity", "employeeWizardVestingStart", "employeeWizardSingleVestDate",
    "employeeWizardFirstMonths", "employeeWizardFirstValue", "employeeWizardInstallmentValue",
    "employeeWizardInterval", "employeeWizardExpiration",
  ].includes(event.target.id)) renderEmployeeWizardVestingPreview();
});

document.addEventListener("focusin", (event) => {
  if (event.target.classList?.contains("date-field") && !event.target.dataset.suppressDatePicker) {
    openDatePickerFor(event.target);
  }
});

document.addEventListener("click", (event) => {
  if (event.target.classList?.contains("date-field")) {
    openDatePickerFor(event.target);
  }
});

document.addEventListener("dragstart", (event) => {
  const widget = event.target.closest(".dashboard-widget");
  if (!widget || !state.dashboard?.edit) return;
  event.dataTransfer.setData("text/plain", widget.dataset.widget);
  event.dataTransfer.effectAllowed = "move";
  widget.classList.add("dragging");
});

document.addEventListener("dragend", (event) => {
  event.target.closest(".dashboard-widget")?.classList.remove("dragging");
  document.querySelectorAll(".dashboard-section-grid.drag-over").forEach((grid) => grid.classList.remove("drag-over"));
});

document.addEventListener("dragover", (event) => {
  const grid = event.target.closest(".dashboard-section-grid");
  if (!state.dashboard?.edit || !grid) return;
  event.preventDefault();
  event.dataTransfer.dropEffect = "move";
  document.querySelectorAll(".dashboard-section-grid.drag-over").forEach((item) => {
    if (item !== grid) item.classList.remove("drag-over");
  });
  grid.classList.add("drag-over");
});

document.addEventListener("drop", (event) => {
  const grid = event.target.closest(".dashboard-section-grid");
  const section = event.target.closest(".dashboard-section");
  if (!state.dashboard?.edit || !grid || !section) return;
  event.preventDefault();
  const sourceId = event.dataTransfer.getData("text/plain");
  grid.classList.remove("drag-over");
  moveDashboardWidgetToPosition(sourceId, section.dataset.dashboardSection, dashboardDropIndex(grid, event));
});

restoreRememberedUsername();
$("loginRemember").addEventListener("change", () => {
  if (!$("loginRemember").checked) saveRememberedUsername("", false);
});
$("loginForm").addEventListener("submit", (event) => {
  event.preventDefault();
  signIn().catch((error) => { $("loginStatus").textContent = error.message; });
});
$("passwordChangeForm").addEventListener("submit", (event) => {
  event.preventDefault();
  submitPasswordChange().catch((error) => { $("passwordChangeStatus").textContent = error.message; });
});
$("cancelPasswordChange").addEventListener("click", hideAuthOverlay);
$("changePasswordButton").addEventListener("click", () => showPasswordChange({ forced: false }));
$("logoutButton").addEventListener("click", () => signOut().catch((error) => { $("status").textContent = `Error: ${error.message}`; }));
$("authLanguage").addEventListener("change", () => {
  state.language = $("authLanguage").value === "en" ? "en" : "he";
  localStorage.setItem(LANGUAGE_STORAGE_KEY, state.language);
  applyLanguage();
});
$("userCreateForm").addEventListener("submit", (event) => {
  event.preventDefault();
  createUser().catch((error) => { $("userFormStatus").textContent = `Error: ${error.message}`; });
});

$("refresh").addEventListener("click", () => {
  if(typeof resetBannerHistory === "function")resetBannerHistory();
  loadPortfolio({ refresh: true }).catch((error) => { $("status").textContent = `Error: ${error.message}`; });
  loadBanner().catch(() => {});
});
$("enrichMissingData").addEventListener("click", openAIEnrichment);
$("saveAISchedule").addEventListener("click", saveAISchedule);
$("reloadAISchedule").addEventListener("click", loadAISchedule);
$("aiEnrichmentStart").addEventListener("click", () => requestAIEnrichment("open"));
$("aiEnrichmentStartAll").addEventListener("click", () => requestAIEnrichment("all"));
$("aiEnrichmentResume").addEventListener("click", () => requestAIEnrichment());
$("aiEnrichmentRetryRatings").addEventListener("click", () => requestAIEnrichment(state.aiEnrichment.job?.position_scope || "open", { resumeRequestId: state.aiEnrichment.job?.request_id || "" }));
$("aiEnrichmentRatingsOnly").addEventListener("change", (event) => {
  const ui = state.aiEnrichment;
  if (canWrite() && !ui.pending && !ui.resume) ui.ratingsOnly = event.target.checked;
  renderAIEnrichment();
});
$("assistantComposer").addEventListener("submit", (event) => {
  event.preventDefault();
  askPortfolioAssistant();
});
$("assistantPrompt").addEventListener("input", saveAssistantDraft);
$("assistantPrompt").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
    event.preventDefault();
    askPortfolioAssistant();
  }
});
$("assistantLauncher").addEventListener("input", openAssistantFromLauncher);
$("assistantLauncher").addEventListener("compositionend", openAssistantFromLauncher);
$("newAssistantChat").addEventListener("click", newAssistantChat);
$("assistantChatList").addEventListener("click", (event) => {
  const deleteId = event.target.closest("[data-delete-assistant-chat]")?.dataset.deleteAssistantChat;
  if (deleteId) { requestAssistantChatDeletion(deleteId); return; }
  const chatId = event.target.closest("[data-assistant-chat]")?.dataset.assistantChat;
  if (chatId) selectAssistantChat(chatId);
});
$("confirmAssistantDelete").addEventListener("click", deleteAssistantChat);
$("cancelAssistantDelete").addEventListener("click", cancelAssistantChatDeletion);
$("retryAssistant").addEventListener("click", () => {
  if (assistantUi().retry === "send") askPortfolioAssistant();
  else if (assistantUi().retry === "risk" && typeof openRiskChat === "function") openRiskChat(assistantUi().riskRetryContext, $("financialRiskTitle"));
  else loadAssistantChats();
});
$("assistantSettingsForm").addEventListener("submit", (event) => {
  event.preventDefault();
  saveAssistantSettings();
});
$("loggingSettingsForm").addEventListener("submit", (event) => {
  event.preventDefault();
  saveLoggingSettings();
});
$("apply").addEventListener("click", applyFilter);
$("saveAlert").addEventListener("click", saveAlert);
$("runAlerts").addEventListener("click", runAlerts);
$("addAlertCondition").addEventListener("click", addAlertCondition);
$("newAlertRule").addEventListener("click", () => {
  resetAlertForm();
  $("alertStatus").textContent = t("New rule ready. Add one or more conditions, then save it.");
  $("alertName").focus();
});
$("cancelAlertEdit").addEventListener("click", () => {
  resetAlertForm();
  $("alertStatus").textContent = "Edit cancelled.";
});

$("runMarketScreener").addEventListener("click", () => runMarketScreener().catch((error) => { $("marketStatus").textContent = `Error: ${error.message}`; }));
$("resetMarketScreener").addEventListener("click", resetMarketScreener);
$("saveLocalAccount").addEventListener("click", () => saveLocalAccount().catch((error) => { setStatusMessage("accountsStatus", `Error: ${error.message}`); }));
$("saveEditAccount").addEventListener("click", () => saveEditAccount().catch((error) => { $("editAccountStatus").textContent = `Error: ${error.message}`; }));
$("brokerForm").addEventListener("submit", (event) => { event.preventDefault(); saveBroker(); });
$("newBroker").addEventListener("click", () => newBroker());
$("newFamilyMember").addEventListener("click", () => openFamilyMemberEditor("", $("newFamilyMember")));
$("familyMemberForm").addEventListener("submit", (event) => {
  event.preventDefault();
  saveFamilyMember().catch(() => familyMemberValidation("Could not save this person. Check the details and try again.", ""));
});
$("attachAccountToMember").addEventListener("click", () => attachAccountToMember().catch((error) => { $("accountOwnershipStatus").textContent = `Error: ${error.message}`; }));
$("attachLocalAccountPerson").addEventListener("click", () => attachFamilyMember("localAccountPersons", "localAccountFamilyMember", "accountsStatus", { single: !accountAllowsMultipleMembers({ type: valueOf("localAccountType") }) }));
$("attachEditAccountPerson").addEventListener("click", () => attachFamilyMember("editAccountPersons", "editAccountFamilyMember", "editAccountStatus", { single: !accountAllowsMultipleMembers({ type: valueOf("editAccountType") }) }));
$("importSource").addEventListener("click", () => importSourceToLocal().catch((error) => { setStatusMessage("accountsStatus", `Error: ${error.message}`); }));
$("exportData").addEventListener("click", () => exportLocalData().catch((error) => { $("settingsStatus").textContent = `Error: ${error.message}`; }));
$("chooseImportData").addEventListener("click", () => $("importDataFile").click());
$("importDataFile").addEventListener("change", (event) => importLocalData(event.target.files?.[0]).catch((error) => { $("settingsStatus").textContent = `Error: ${error.message}`; }).finally(() => { event.target.value = ""; }));
$("chooseFullRestore").addEventListener("click", () => $("fullRestoreFile").click());
$("fullRestoreFile").addEventListener("change", (event) => {
  const file = event.target.files?.[0];
  clearFullRestorePreview();
  if (!file) return;
  inspectFullRestore(file).catch((error) => {
    $("settingsStatus").textContent = `Error: ${error.message}`;
    clearFullRestorePreview();
  });
});
$("runBackupNow").addEventListener("click", () => runBackupNow().catch((error) => { $("settingsStatus").textContent = `Error: ${error.message}`; }));
$("downloadBackupsZip").addEventListener("click", () => downloadBackupsZip().catch((error) => { $("settingsStatus").textContent = `Error: ${error.message}`; }));
$("saveBackupSettings").addEventListener("click", () => saveBackupSettings().catch((error) => { $("settingsStatus").textContent = `Error: ${error.message}`; }));
$("saveApiAccessSettings").addEventListener("click", () => saveApiAccessSettings().catch((error) => { $("settingsStatus").textContent = `Error: ${error.message}`; }));
$("saveTableSettings").addEventListener("click", () => {
  state.tableMaPeriod = $("tableMaPeriod").value;
  saveTableSettings();
  $("settingsStatus").textContent = `Table moving average set to MA ${state.tableMaPeriod}`;
  renderRows(state.items || []);
});
$("saveDisplaySettings").addEventListener("click", () => {
  state.language = valueOf("appLanguage") === "he" ? "he" : "en";
  saveLanguageSettings();
  applyLanguage();
  renderFundsOverview();
  renderSummary(state.items || []);
  renderAnalytics(state.items || []);
  loadCacheStatus().catch(reportBackgroundError);
  $("settingsStatus").textContent = t("displaySettingsSaved");
});
$("saveAlertDismissalSettings").addEventListener("click", saveAlertDismissalSettings);
$("reloadAlertDismissalSettings").addEventListener("click", loadAlertDismissalSettings);
$("dashboardEdit").addEventListener("click", () => setDashboardEdit(!state.dashboard.edit));
$("dashboardReset").addEventListener("click", resetDashboard);
$("newManualSecurity").addEventListener("click", newManualSecurity);
$("manualSecurityQuery").addEventListener("input", renderManualSecuritiesList);
["manualSecurityTypeFilter", "manualSecuritySort", "manualSecurityDirection"].forEach(id => $(id).addEventListener("change", renderManualSecuritiesList));
$("resetManualSecurityFilters").addEventListener("click", () => {
  $("manualSecurityQuery").value = "";
  $("manualSecurityTypeFilter").value = "";
  $("manualSecuritySort").value = "name";
  $("manualSecurityDirection").value = "asc";
  renderManualSecuritiesList();
});
$("saveManualSecurity").addEventListener("click", () => saveManualSecurity().catch((error) => { $("manualSecurityStatus").textContent = `Error: ${error.message}`; }));
$("saveIndustryClassification").addEventListener("click", () => saveIndustryClassification().catch((error) => { $("industryClassificationStatus").textContent = `Error: ${error.message}`; }));
$("removeIndustryClassification").addEventListener("click", () => removeIndustryClassification().catch((error) => { $("industryClassificationStatus").textContent = `Error: ${error.message}`; }));
$("securityExposureFxBasis").addEventListener("change", updateSecurityExposureCurrencyState);
$("securityExposureFxReference").addEventListener("change", updateSecurityExposureCurrencyState);
$("securityExposureCurrencies").addEventListener("input", updateSecurityExposureCurrencyState);
$("addSecurityExposureCurrency").addEventListener("click", () => {
  $("securityExposureCurrencies").insertAdjacentHTML("beforeend", securityExposureCurrencyRow());
  updateSecurityExposureCurrencyState();
});
$("saveSecurityExposure").addEventListener("click", () => saveSecurityExposure().catch(() => { $("securityExposureStatus").textContent = optionLabel("Could not save the local exposure profile. Your entries are kept. Try again."); }));
$("removeSecurityExposure").addEventListener("click", () => removeSecurityExposure().catch(() => { $("securityExposureStatus").textContent = optionLabel("Could not remove the local exposure profile. Try again."); }));
$("saveSecurity").addEventListener("click", () => saveSecurity().catch((error) => { $("securityStatus").textContent = `Error: ${error.message}`; }));
$("newEmployeeOptionGrant").addEventListener("click", beginNewEmployeeOptionGrant);
$("cancelEmployeeOptionWizard").addEventListener("click", hideEmployeeOptionWizard);
$("employeeWizardToVesting").addEventListener("click", () => {
  if (!validateEmployeeWizardGrant()) return;
  if (!dateValue("employeeWizardVestingStart")) setDateField("employeeWizardVestingStart", dateValue("employeeWizardGrantDate"));
  renderEmployeeWizardVestingPreview();
  setEmployeeOptionGuideStep(2);
  requestAnimationFrame(() => employeeWizardFirstField(2)?.focus());
});
$("employeeWizardBackToGrant").addEventListener("click", () => {
  setEmployeeOptionGuideStep(1);
  requestAnimationFrame(() => employeeWizardFirstField(1)?.focus());
});
$("employeeWizardToReview").addEventListener("click", () => {
  if (!validateEmployeeWizardVesting()) return;
  renderEmployeeWizardReview();
  setEmployeeOptionGuideStep(3);
  requestAnimationFrame(() => employeeWizardFirstField(3)?.focus());
});
$("employeeWizardBackToVesting").addEventListener("click", () => {
  setEmployeeOptionGuideStep(2);
  requestAnimationFrame(() => employeeWizardFirstField(2)?.focus());
});
$("saveEmployeeOptionGrant").addEventListener("click", () => saveEmployeeOptionGrant().catch((error) => { $("employeeOptionWizardStatus").textContent = `Error: ${error.message}`; }));
$("saveEmployeeListing").addEventListener("click", () => saveEmployeeListing().catch((error) => { $("employeeListingStatus").textContent = `Error: ${error.message}`; }));
$("saveEmployeeExercise").addEventListener("click", () => saveEmployeeExercise().catch((error) => { $("employeeExerciseStatus").textContent = `Error: ${error.message}`; }));
$("savePositionTransaction").addEventListener("click", () => savePositionTransaction().catch((error) => { $("positionTransactionStatus").textContent = `${t("Error")}: ${t(error.message)}`; }));
$("positionTransactionAction").addEventListener("change", syncPositionTransactionLimit);
$("runDividendEvents").addEventListener("click", () => runDividendEvents().catch((error) => { $("eventsStatus").textContent = `Error: ${error.message}`; }));
$("saveAlarmSettings").addEventListener("click", saveVestingAlertSettings);
$("clearAlarms").addEventListener("click", clearAlarms);
$("priceEntryForm").addEventListener("submit", (event) => { event.preventDefault(); savePrice(); });
$("saveDetailPrice").addEventListener("click", () => saveSecurityDetailPrice().catch((error) => { $("securityDetailStatus").textContent = `Error: ${error.message}`; }));
$("loadReports").addEventListener("click", () => loadReports().catch(() => {}));
$("updateReportHistory").addEventListener("click", () => loadReports().catch(() => {}));
$("reportLastCalendarYear").addEventListener("click", () => {
  const year = Number(reportCalendarToday().slice(0, 4)) - 1;
  setDateField("reportFrom", `${year}-01-01`);
  setDateField("reportTo", `${year}-12-31`);
  loadReports().catch(() => {});
});
$("accountTrendChart").addEventListener("click", (event) => {
  const metric = event.target.closest("[data-report-metric]")?.dataset.reportMetric;
  if (!["value", "profit", "profit_percent"].includes(metric)) return;
  state.reportTrendMetric = metric;
  if (state.activeReportTrend) renderAccountTrend(state.activeReportTrend);
  $("accountTrendChart").querySelector(`[data-report-metric="${metric}"]`)?.focus({ preventScroll: true });
});
$("accountTrendChart").addEventListener("change", (event) => {
  if (!event.target.matches("[data-report-trend-currency]")) return;
  state.reportTrendCurrencyMode = event.target.value;
  if (state.activeReportTrend) renderAccountTrend(state.activeReportTrend);
});
$("positionPerson").addEventListener("change", () => updatePositionFilters({ scopeChanged: true }));
$("positionAccountType").addEventListener("change", () => updatePositionFilters({ scopeChanged: true }));
$("positionAccount").addEventListener("change", () => { $("positionAccount").title = $("positionAccount").selectedOptions?.[0]?.textContent || ""; updatePositionFilters({ accountChanged: true }); });
$("positionStock").addEventListener("change", () => { $("positionStock").title = $("positionStock").selectedOptions?.[0]?.textContent || ""; updatePositionFilters(); });
$("tradeHistoryPositionStatus").addEventListener("change", () => updatePositionFilters());
$("tradeHistorySearch").addEventListener("input", () => updatePositionFilters());
$("positionSort").addEventListener("change", () => updatePositionFilters());
$("positionSortDirection").addEventListener("change", () => updatePositionFilters());
$("resetPositionFilters").addEventListener("click", resetPositionFilters);
$("retryTradeHistory").addEventListener("click", loadTradeHistory);
$("exportTradeHistoryCsv").addEventListener("click", exportTradeHistoryCsv);
$("exportReportsPdf").addEventListener("click", () => exportReportsPdf().catch(() => { $("reportsExportStatus").textContent = t("Could not download the PDF report. Try again."); }));
["reportPerson", "reportAccount", "reportLocation", "reportFrom", "reportTo"].forEach((id) => {
  $(id).addEventListener("change", markReportFiltersChanged);
});
$("loadFinanceReport").addEventListener("click", () => loadFinanceReport().catch((error) => { $("financeReportStatus").textContent = `Error: ${error.message}`; }));
$("runCompanyOutlook").addEventListener("click", () => loadCompanyOutlook().catch((error) => { $("companyOutlookStatus").textContent = `Error: ${error.message}`; }));
$("runCompanyOutlookBacktest").addEventListener("click", () => loadCompanyOutlookBacktest().catch((error) => { $("companyOutlookStatus").textContent = `Error: ${error.message}`; }));
$("saveHistorySnapshot").addEventListener("click", () => saveHistorySnapshot().catch((error) => { $("historyStatus").textContent = `Error: ${error.message}`; }));
$("captureHistorySnapshot").addEventListener("click", () => captureHistorySnapshot().catch((error) => { $("historyStatus").textContent = `Error: ${error.message}`; }));
$("showFundCreate").addEventListener("click", showFundCreate);
$("cancelFundCreate").addEventListener("click", () => hideFundCreate({ clear: true }));
$("saveFund").addEventListener("click", () => saveFund().catch((error) => { $("fundStatus").textContent = `Error: ${error.message}`; }));
$("saveFundHistory").addEventListener("click", () => saveFundAmountHistory().catch((error) => { $("fundHistoryStatus").textContent = `Error: ${error.message}`; }));
$("cancelFundHistoryEdit").addEventListener("click", () => { resetFundHistoryForm(); $("fundHistoryStatus").textContent = "Edit cancelled"; });
$("saveEditFund").addEventListener("click", () => saveEditFund().catch((error) => { $("editFundStatus").textContent = `Error: ${error.message}`; }));
$("fundAccount").addEventListener("change", () => { renderFundAccountOwners(); updateFundActionStates(); });
$("editFundAccount").addEventListener("change", renderFundAccountOwners);
$("addPensionPeriod").addEventListener("click", addPensionPeriod);
$("addPensionRate").addEventListener("click", addPensionRate);
$("showPensionPeriodEntry").addEventListener("click", openPensionPeriodEntry);
$("cancelPensionPeriodEntry").addEventListener("click", closePensionPeriodEntry);
$("showPensionRateEntry").addEventListener("click", openPensionRateEntry);
$("cancelPensionRateEntry").addEventListener("click", closePensionRateEntry);
$("addPensionScenario").addEventListener("click", addPensionScenario);
$("newPensionScenario").addEventListener("click", newPensionScenario);
$("runPensionSimulation").addEventListener("click", () => runPensionSimulation().catch((error) => { $("pensionSimulationStatus").textContent = `Error: ${error.message}`; }));
$("applyBackupSchedule").addEventListener("click", applyBackupSchedule);
$("localAccountLocation").addEventListener("change", () => syncCurrencyFromLocation("localAccountLocation", "localAccountCurrency"));
$("editAccountLocation").addEventListener("change", () => syncCurrencyFromLocation("editAccountLocation", "editAccountCurrency"));
$("brokerCountry").addEventListener("change", () => syncCurrencyFromLocation("brokerCountry", "brokerCurrency"));
$("priceLocation").addEventListener("change", () => syncCurrencyFromLocation("priceLocation", "priceCurrency"));
["manualSecuritySymbol", "manualSecondarySymbol", "manualUnderlyingSymbol", "securitySymbol", "priceSymbol", "financeReportSymbol", "outlookSymbol"].forEach((id) => {
  $(id).addEventListener("blur", () => { $(id).value = cleanSecuritySymbol($(id).value); });
});

async function startAuthenticatedApp() {
  if (state.authenticatedAppStarted || !currentUser() || currentUser().must_change_password) return;
  state.authenticatedAppStarted = true;
  await loadClientStateFromServer().catch((error) => appWarn("client_state.load_failed", { message: error.message }));
  loadClientStateFromStorage();
  renderCurrentUser();
  loadAIEnrichmentStatus().catch(() => {});
  loadPortfolio().catch(reportBackgroundError);
  loadBanner().catch(() => {});
  loadAlerts().catch(() => {});
  loadLocalOptions().catch(reportBackgroundError);
  loadBrokers().catch(reportBackgroundError);
  loadFamilyMembers().catch(reportBackgroundError);
  loadLocalAccounts().catch(reportBackgroundError);
  loadLocalSecurities().catch(reportBackgroundError);
  loadLocalPrices().catch(reportBackgroundError);
  loadEvents().catch(reportBackgroundError);
  loadFunds().catch(reportBackgroundError);
}

async function initializeApp() {
  loadClientStateFromStorage();
  revealInitializedApp();
  loadAppVersion().catch(() => {});
  try {
    if (await restoreAuthSession()) await startAuthenticatedApp();
  } catch (error) {
    appWarn("auth.session_failed", { message: error.message });
    showLogin(optionLabel("Unable to verify the session. Sign in again."));
  }
}

initializeApp().catch(reportBackgroundError).finally(revealInitializedApp);

// Re-evaluate date-driven notices while the dashboard remains open.
setInterval(() => { if (state.auth?.user && typeof renderAlarms === "function") renderAlarms(); }, 60000);
document.addEventListener("input", event => {
  if (["securitySymbol", "securityMarket"].includes(event.target.id)) syncBondMaturityForm();
  if (["securityBondMaturityDate", "manualBondMaturityDate", "positionTransactionBondMaturityDate"].includes(event.target.id)) event.target.setCustomValidity("");
  if (event.target.id === "positionTransactionBondMaturityDate") event.target.dataset.maturityDirty = "true";
});


// Local risk evidence changes invalidate current derived views. Captured trade
// scenarios remain explicitly frozen; new runs read a fresh coherent context.
let stressRiskReloadTimer = null;
document.addEventListener("stress-risk-inputs-changed", () => {
  if (typeof invalidateRiskScenarios === "function") invalidateRiskScenarios();
  clearTimeout(stressRiskReloadTimer);
  stressRiskReloadTimer = setTimeout(() => {
    if (currentUser()) loadPortfolio({notification:true}).catch(reportBackgroundError);
  }, 100);
});
$("macroNetworkDetails")?.addEventListener("toggle", (event) => {
  if (!event.target.open || !state.macroScenarioSettings) return;
  const settings = state.macroScenarioSettings;
  renderMacroScenarioDiagram(window.PortfolioScenarioModel.calculateScenario(settings.selected, settings));
});
document.addEventListener("click", event => {
  if (!event.target.closest?.("#openSecurityRiskInputs") || !state.securityDetail) return;
  const detail=state.securityDetail;
  openStressRiskInputs({security_key:detail.item?.stress_risk?.security_key,
    symbol:detail.symbol,stock_market:detail.market_key,currency:detail.currency},event.target.closest("button"));
});

document.addEventListener("input", (event) => {
  if (!event.target.closest("#macroMonitorForm")) return;
  if (event.target.id === "macroApproveAll" || event.target.dataset.macroApprove) changeMacroApproval(event.target);
  $("macroMonitorForm").dataset.dirty = "true";
  renderMacroMonitor();
});
document.addEventListener("submit", (event) => {
  if (event.target.id !== "macroMonitorForm") return;
  event.preventDefault();
  updateMacroMonitor();
});
