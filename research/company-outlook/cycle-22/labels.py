"""User-facing labels are kept separate from the frozen machine-readable method identifiers."""
def dictionary(t):
 return {k:[a,b]for k,a,b in (l.split('|')for l in t.strip().splitlines())}
N=dictionary("""
base|19 · Combined|19 · משולב
pressure|21 · Pressure reminder|21 · תזכורת ללחץ
memory|20 · Earlier reminders|20 · תזכורת מרבעונים קודמים
exchange|21 · Combined changes|21 · שינויים משולבים
product_rule|22 · Product peers*|22 · חברות לפי מוצר*
earned|22 · Gross profit reminder*|22 · תזכורת לפי רווח גולמי*
collected|22 · Cash receipts reminder*|22 · תזכורת לפי תקבולים*
gp_down|22 · Gross profit falls*|22 · ירידה ברווח הגולמי*
receipts_down|22 · Receipts fall*|22 · ירידה בתקבולים*
product_signal|22 · Product median*|22 · חציון לפי מוצר*
priority|22 · Initial red proxy*|22 · אומדן אדום ראשוני*
no_q2|22 · Exclude Q2 reminder*|22 · ללא תזכורת מרבעון שני*
follow_alarm|22 · Red or Q1 escalation*|22 · אדום או החמרה ברבעון הראשון*
pressure_release|22 · Pressure less Q1 recoveries*|22 · לחץ לאחר הסרת התאוששות ברבעון הראשון*
split|21 · Diverging peers|21 · פער בין מתחרות
breadth|21 · Unanimous peers|21 · תמימות דעים בענף
joint|21 · Quality and growth veto|21 · ביטול לפי איכות וצמיחה
red|21 · Initial red|21 · אדום ראשוני
staged|21 · Red or Q1 escalation|21 · אדום או החמרה ברבעון הראשון
release|21 · Q1 recovery|21 · התאוששות ברבעון הראשון
consensus|21 · Shared change|21 · שינוי משותף
safe|20 · Three improving quarters|20 · שלושה רבעוני שיפור
isolated|20 · Own signals only|20 · נתוני החברה בלבד
durable|20 · Two improving quarters|20 · שני רבעוני שיפור
repeat|20 · Two declines in three|20 · שתי הרעות בשלושה רבעונים
demand|20 · Falling peer sales|20 · ירידה במכירות המתחרות
rescue|20 · Thin margin reminder|20 · תזכורת על רווחיות נמוכה
logit|20 · Pooled logistic|20 · רגרסיה לוגיסטית כללית
tree|20 · Decision tree|20 · עץ החלטה
industry|20 · Industry logistic|20 · רגרסיה לוגיסטית ענפית
v6|Production v6 · negative|ייצור v6 · שלילי
v7|Experimental v7 · negative|ניסוי v7 · שלילי
early|17 · Trailing warning|17 · התרעה על השנה החולפת
stream|18 · Contract recognition|18 · הכרה בהכנסה מחוזים
wrate|19 · Write-off rate|19 · שיעור מחיקות
q3|Q3 alone|רבעון שלישי בלבד
nine|Nine months|תשעה חודשים
annual|Previous year|שנה קודמת
peer|Industry median|חציון ענפי
always|Always warn|התרעה תמיד
never|Never warn|ללא התרעות
central|20 · Quarterly median|20 · חציון רבעוני
market|20 · Q3 or peers|20 · רבעון שלישי או מתחרות
prior|19 · Annual or Q3|19 · שנתי או רבעון שלישי
arload|19 · Receivables burden|19 · יתרת לקוחות ביחס למכירות
absorption|19 · Receivables cash use|19 · ספיגת מזומן ביתרות לקוחות
overhead|19 · Selling and administration|19 · שיווק והנהלה
gross|19 · Gross margin|19 · שיעור רווח גולמי
remaining|19 · Remaining obligations|19 · יתרת מחויבויות ביצוע
debtgap|19 · Debt less cash|19 · חוב בניכוי מזומן
creditgap|19 · Debt less cash and lines|19 · חוב בניכוי מזומן ומסגרות
op_check|21 · Annual and nine months|21 · שנתי ותשעה חודשים
op_last|Latest annual sign|סימן התוצאה השנתית האחרונה
op_persistent|20 · Persistence|20 · התמדה
op_both|Two earlier years|שתי שנים קודמות
fcf_last|Annual cash after equipment|תזרים שנתי לאחר ציוד
fcf_check|21 · Annual and 9M cash|21 · תזרים שנתי ותשעה חודשים
cross|21 · Cash veto|21 · ביטול לפי תזרים
flat|No change|ללא שינוי
shared|21 · Shared movement|21 · תנועה משותפת
product|22 · Product median*|22 · חציון לפי מוצר*
sector|Industry median|חציון ענפי
median|20 · Three-quarter median|20 · חציון שלושה רבעונים
history_mean|22 · Mean of three changes*|22 · ממוצע שלושה שינויים*
sales|Sales growth %|צמיחת מכירות באחוזים
margin|Operating margin Δ pp|שינוי בשיעור הרווח התפעולי בנקודות אחוז
netmargin|Net margin Δ pp|שינוי בשיעור הרווח הנקי בנקודות אחוז
profit|Δ operating profit / sales %|שינוי ברווח תפעולי ביחס למכירות באחוזים
net|Δ net income / sales %|שינוי ברווח נקי ביחס למכירות באחוזים
US|United States|ארה״ב
CN|Shanghai|שנגחאי
""")
L=dictionary("""
fp|False alarm|התרעת שווא
tp|Decline detected|הרעה שזוהתה
tn|No alert and no decline|ללא התרעה וללא הרעה
fn|Decline missed|הרעה שלא זוהתה
severe_miss|Serious decline missed|הרעה חמורה שלא זוהתה
ungraded|Annual comparison unavailable|אין השוואה שנתית
unclassified|Insufficient original data|נתוני בסיס חסרים
G|Green|ירוק
Y|Yellow|צהוב
R|Red proxy|אומדן אדום
?|Unknown|לא ידוע
""")
M=dictionary("""
lager|Beer|בירה
baijiu|Baijiu spirits|משקאות באיג׳יו
steel|Steel mills|מפעלי פלדה
coal|Coal mining|כריית פחם
cement|Cement|מלט
pharmacy|Traditional medicines|תרופות מסורתיות
retail|Department stores|בתי כלבו
thermal|Thermal power|ייצור חשמל תרמי
bus|Bus manufacturing|ייצור אוטובוסים
gold|Gold mining|כריית זהב
iron|Iron ore|עפרות ברזל
viscose|Viscose|ויסקוזה
shale|US gas production|הפקת גז בארה״ב
frac|US well completion|השלמת בארות בארה״ב
aggregates|Aggregates|אגרגטים לבנייה
powertrain|Vehicle propulsion|מערכות הנעה לרכב
solar|Solar equipment|ציוד סולארי
localtv|Local television|טלוויזיה מקומית
radio|Radio|רדיו
gaspipe|Gas pipelines|הולכת גז
regulated|Regulated utilities|תשתיות בפיקוח
casino|Casino resorts|מלונות קזינו
hospitals|Hospitals|בתי חולים
payments|Payment processing|סליקת תשלומים
trial|Clinical research services|שירותי מחקר קליני
games|Games|משחקים
digitalads|Digital advertising|פרסום דיגיטלי
""")
