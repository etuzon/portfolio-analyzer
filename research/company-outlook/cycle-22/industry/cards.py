"""Emit parallel case notes with direct page links, no thresholds or fitted inputs."""
from pathlib import Path
import json,csv
base=Path(__file__).parent
docs={r['report']:r for r in csv.DictReader((base/'sources.csv').open())}
notes=[]
def card(en,he,keys,more=()):
    links=[]
    for k in keys.split():
        c,y,p=k.split('.')
        report=docs[f'{c}.20{y}.'+('q3' if y in ['15','19'] else 'fy')]
        links.append([c+' · '+report['publication']+' · '+p,report['pdf']+'#page='+p])
    notes.append(dict(en=en,he=he,links=links+list(more)))
card(['Huiquan Beer · Why a better margin missed falling demand',
      'On 12/12/2015, quarterly sales were down 21.7% but the operating margin was up 0.37 points. The nine-month profit increase disappeared after removing investment income. The two beer peers both lost margin, adding a correct Product peers* warning. In 2016 volume fell 16.48%. About CNY 41.75m of the CNY 48.43m beer gross profit loss came from volume. The unit cost was almost flat. In 2017 asset disposals earned CNY 75.29m against CNY 41.37m reported operating profit. The apparent recovery fails an operating check.'],
     ['מבשלת חווי־צ׳ואן · שיעור הרווח עלה והמכירות נפלו',
      'ב־12/12/2015 כבר היה ידוע שהמכירות ברבעון ירדו ב־21.7% ושיעור הרווח התפעולי עלה ב־0.37 נקודות אחוז. בניכוי הכנסות מהשקעות נעלמה העלייה ברווח בתשעת החודשים. אצל שתי המבשלות להשוואה נשחק שיעור הרווח, ומודל ההשוואה לפי מוצר* הוסיף התרעה נכונה. בשנת 2016 ירדה הכמות שנמכרה ב־16.48%. הירידה בכמות מסבירה כ־41.75 מתוך 48.43 מיליון יואן שאבדו ברווח הגולמי מבירה. העלות ליחידה כמעט לא השתנתה. ב־2017 נרשם רווח ממימוש נכסים בסך 75.29 מיליון יואן, מול רווח תפעולי מדווח של 41.37 מיליון בלבד. עסקי הבירה עדיין לא התאוששו.'],
     '600573.15.14 600090.15.15 600600.15.15 600573.16.14 600573.16.104 600573.17.55')
card(['Two spirits false alarms · One common peer',
      'The same two weak competitors drove both Product peers* additions in 2019. Laobaigan supplied the median decline of 2.54 points in both cases. Shede and Fenjiu themselves gained 8.08 and 3.55 points in Q3. In 2020 Shede sold 24.24% fewer mid-to-high-tier litres while revenue per litre rose about 27.63%. Fenjiu sold 18.19% more of its flagship range with only 3.77% more revenue per litre. Both grew operating margins through different mechanisms. Treat the overlapping peer evidence as dependent.'],
     ['שתי התרעות שווא בענף המשקאות החריפים · אותה חברה קבעה את החציון',
      'שתי מתחרות חלשות הובילו לשתי התרעות נוספות במודל ההשוואה לפי מוצר* ב־2019. בשני המקרים קבעה לאובאיגאן את החציון, ירידה של 2.54 נקודות אחוז. אצל שדה ופנג׳יו עצמן עלה שיעור הרווח התפעולי ברבעון השלישי ב־8.08 וב־3.55 נקודות אחוז בהתאמה. ב־2020 מכרה שדה 24.24% פחות ליטרים בדרגות המחיר הבינונית והגבוהה, אך ההכנסה לליטר עלתה בכ־27.63%. פנג׳יו מכרה 18.19% יותר מסדרת הדגל עם עלייה של 3.77% בלבד בהכנסה לליטר. בשתיהן השתפר שיעור הרווח התפעולי. החפיפה בין קבוצות ההשוואה מגבילה את עצמאות הראיות.'],
     '600199.19.14 600559.19.15 600702.19.14 600809.19.15 600702.20.19 600809.20.12')
card(['Whose cash arrived at the distiller?',
      'Fenjiu attributed its 2019 nine-month operating cash improvement partly to bill discounting. Finance costs rose as well. At Shede a court transferred CNY 484.17m on 08/01/2021, including CNY 440m of related-party principal. That was recovery of corporate funds. It tells us nothing about repeat retail purchases. Shede’s 2020 fee of CNY 40.25m was below operating profit. Subtracting it from the prediction target would create a second error.'],
     ['מאין הגיע הכסף למזקקה?',
      'פנג׳יו ייחסה חלק מהשיפור בתזרים התפעולי בתשעת החודשים של 2019 לניכיון שטרות. גם הוצאות המימון עלו. אצל שדה העביר בית המשפט ב־08/01/2021 סכום של 484.17 מיליון יואן, מתוכו קרן של 440 מיליון שהחזיר צד קשור. הכסף חזר לחברה, אך מכך אי אפשר ללמוד על רכישות חוזרות בחנויות. ב־2020 רשמה שדה הכנסה של 40.25 מיליון יואן בגין השימוש בכספים, בסעיף שמופיע אחרי הרווח התפעולי. הפחתת הסכום ממדד החיזוי תיצור טעות נוספת.'],
     '600809.19.6 600702.20.144 600702.20.162')
card(['Huayin Power · A wrong warning and a later real loss',
      'Lower receipts added a false Cash receipts reminder* in 2019. In 2020 gross receivables fell CNY 507.15m and allowances rose CNY 49.26m. Neither identifies who paid. Fuel outlays in cost of sales could rise just 2.41% before erasing 2020 profit, other items fixed. In 2021 fuel costs rose CNY 3.58bn against only CNY 1.30bn of extra power revenue. Operating profit turned into a CNY 2.17bn loss. The later loss earns no earlier credit.'],
     ['חברת החשמל חוואיין · התרעת שווא והפסד אמיתי בשנה שאחר כך',
      'הירידה בתקבולים יצרה התרעת שווא במודל תזכורת התקבולים* ב־2019. ב־2020 קטנה יתרת הלקוחות ברוטו ב־507.15 מיליון יואן, וההפרשה גדלה ב־49.26 מיליון. שני הנתונים אינם מזהים מי שילם. עלייה של 2.41% בלבד בעלות הדלק הייתה מוחקת את הרווח של 2020, אם יתר הנתונים קבועים. ב־2021 התייקר סעיף הדלק ב־3.58 מיליארד יואן לעומת תוספת של 1.30 מיליארד בלבד בהכנסות מחשמל. נרשם הפסד תפעולי של 2.17 מיליארד יואן. ההפסד המאוחר אינו מזכה את ההתרעה המוקדמת.'],
     '600744.19.6 600744.20.105 600744.20.106 600744.21.11 600744.21.70')
card(['Huayin Power · A cash balance depends on refinancing',
      'At year-end 2020, CNY 1.316bn in cash equivalents faced CNY 6.085bn of short debt, current maturities and bonds. Repeat 2020 operating cash less long-term asset purchases, interest and distributions, spread everything evenly and refinance half. Cash turns negative in Q4. With zero refinancing it turns negative in Q2. These are timing scenarios. Actual 2021 opening cash plus operating and investing flows was negative CNY 615m. Net financing of CNY 1.551bn brought closing cash to CNY 936m.'],
     ['חוואיין · יתרת המזומנים תלויה במחזור החוב',
      'בסוף 2020 עמדו לרשות החברה 1.316 מיליארד יואן במזומנים ושווי מזומנים מול 6.085 מיליארד בחוב קצר, חלויות ואיגרות חוב קצרות. בתרחיש שבו התזרים התפעולי, ההשקעות בנכסים, הריבית והחלוקות חוזרים על נתוני 2020 בפריסה אחידה ומחצית החוב ממוחזרת, המזומנים אוזלים ברבעון הרביעי. ללא מחזור הם אוזלים ברבעון השני. במציאות, יתרת הפתיחה והתזרים התפעולי וההשקעתי ב־2021 הסתכמו בגירעון של 615 מיליון יואן. מימון נטו של 1.551 מיליארד הותיר 936 מיליון בסוף השנה.'],
     '600744.20.67 600744.20.132 600744.20.156 600744.21.72')
card(['SDIC Power and Hengyuan Coal · Opposite sides of a fuel shock',
      'SDIC had 49.10% hydro capacity at the end of 2018. In 2021 thermal plants lost CNY 1.374bn at gross level while hydro earned CNY 12.206bn. Huayin had more than 92% thermal capacity in 2018. Hengyuan, an upstream exposure, earned CNY 338 gross per tonne sold in 2021 against CNY 233 in 2020. These are different fuel exposures. No direct supply relationship is established. The tariff reform effective 15/10/2021 came well after the prediction.'],
     ['ייצור חשמל וכריית פחם · השפעות מנוגדות של התייקרות הדלק',
      'בסוף 2018 היו תחנות הידרואלקטריות 49.10% מכושר הייצור של אס־די־איי־סי. ב־2021 הפסידו התחנות התרמיות שלה 1.374 מיליארד יואן ברווח הגולמי, ואילו התחנות ההידרואלקטריות הרוויחו 12.206 מיליארד. בחוואיין עלה משקל התחנות התרמיות על 92% ב־2018. אצל כורת הפחם הנגיואן הרווח הגולמי לטונה שנמכרה עלה מ־233 יואן ב־2020 ל־338 ב־2021. לא הוכח קשר אספקה ישיר. הרפורמה בתעריפים נכנסה לתוקף ב־15/10/2021, זמן רב אחרי התחזית.'],
     '600886.18.13 600744.18.9 600886.21.24 600886.21.25 600971.20.15 600971.21.18',
     [('1439 · 15/10/2021','https://www.ndrc.gov.cn/xwdt/gdzt/jgjzgg/zcjd/202110/t20211027_1301157.html')])
card(['Dongfeng · Light trucks and the engine venture',
      'The 2019 sales plan missed by 2.37% in vehicles and 11.98% in revenue. Yet Q3 gross profit rose CNY 54.45m as investment income fell CNY 60.69m. Both alternative reminders avoided a 2020 false alarm. In 2020 light truck sales rose 23.36%. The engine venture added CNY 455.76m of recognized profit and declared CNY 398.15m in distributions. Never count both as operating gains. In 2021 freight reclassification altered comparative cost of sales by CNY 235.36m.'],
     ['דונגפנג · משאיות קלות והמיזם המשותף למנועים',
      'ב־2019 נמכרו 2.37% פחות כלי רכב מהיעד וההכנסות היו נמוכות מהיעד ב־11.98%. ברבעון השלישי עלה הרווח הגולמי ב־54.45 מיליון יואן, וההכנסות מהשקעות ירדו ב־60.69 מיליון. שתי חלופות התזכורת מנעו התרעת שווא ל־2020. באותה שנה עלו מכירות המשאיות הקלות ב־23.36%. חלק החברה ברווחי מיזם המנועים היה 455.76 מיליון יואן, והחלוקה שהוכרזה הייתה 398.15 מיליון. אין לספור את שניהם כרווח. ב־2021 שינה סיווג הוצאות ההובלה את עלות המכר בתקופת ההשוואה ב־235.36 מיליון יואן.'],
     '600006.18.23 600006.19.16 600006.20.16 600006.20.104 600006.21.40')
card(['BTG Hotels · Gross profit missed the rent',
      'The Gross profit reminder* lost a correct 2015 warning. A travel agency left the accounts and a hotel business joined. Quarterly gross profit climbed CNY 58.97m. Homeinns announced a signed deal on 07/12/2015. After it closed, BTG booked CNY 1.42bn of rent in 2016 selling expenses. Annual operating margin fell 2.84 points even as profit and earnings per share rose. By 2017 mature Homeinns hotels also showed 5.1% higher revenue per available room.'],
     ['מלונות בי־טי־ג׳י · דמי השכירות לא הופיעו בעלות המכר',
      'מודל תזכורת הרווח הגולמי* החמיץ התרעה נכונה מ־2015. סוכנות נסיעות יצאה מהדוחות המאוחדים ועסקי מלונאות הצטרפו. הרווח הגולמי ברבעון עלה ב־58.97 מיליון יואן. ב־07/12/2015 הודיעה רשת הום אין על הסכם רכישה חתום. לאחר השלמת העסקה רשמה הרוכשת 1.42 מיליארד יואן של דמי שכירות בהוצאות המכירה של 2016. שיעור הרווח התפעולי השנתי ירד ב־2.84 נקודות אחוז אף שהרווח והרווח למניה עלו. ב־2017 רשמו גם המלונות הוותיקים של הרשת עלייה של 5.1% בהכנסה לחדר זמין.'],
     '600258.15.8 600258.16.92 600258.16.174 600258.16.183 600258.17.20',
     [('HMIN · 07/12/2015','https://www.sec.gov/Archives/edgar/data/1376972/000114420415069503/v426374_ex99-1.htm')])
card(['Laobaigan · A narrow escape and advance payments',
      'The Cash receipts reminder* avoided one false alarm in 2015. The next annual margin fell 0.4224 points, leaving only CNY 1.89m above the event boundary. In 2016 wholesale revenue per litre fell 21.62% as shipments grew. Advances rose CNY 394.61m as dealers ordered ahead of the holiday. Operating cash swung from positive CNY 797.12m in 2016 to negative CNY 154.53m in 2017. Most overdue bills were later collected. Payment timing and final demand remain separate questions.'],
     ['לאובאיגאן · פער קטן מהסף ומקדמות מלקוחות',
      'מודל תזכורת התקבולים* מנע התרעת שווא ב־2015. בשנה שלאחר מכן ירד שיעור הרווח התפעולי ב־0.4224 נקודות אחוז, והרווח נותר רק 1.89 מיליון יואן מעל סף ההידרדרות. ב־2016 גדלה הכמות שנשלחה לסיטונאים אך ההכנסה לליטר ירדה ב־21.62%. המקדמות גדלו ב־394.61 מיליון יואן כשהמפיצים הקדימו הזמנות לחג. התזרים התפעולי עבר מעודף של 797.12 מיליון יואן ב־2016 לגירעון של 154.53 מיליון ב־2017. מרבית השטרות שבפיגור נפרעו בהמשך. עיתוי התשלום לבדו אינו מעיד על הביקוש בחנויות.'],
     '600559.15.6 600559.16.16 600559.16.54 600559.16.101 600559.17.100')
card(['Guorui · The distinction between billing and collection',
      'The automated reading could not grade 2016 because note number 7.61 preceded sales. Reading the original table gives a 1.50 point margin gain. Only the separate sensitivity therefore counts the Cash receipts reminder* addition as false. Work performed but still unbilled reached CNY 760.54m. In 2017 receipts rose CNY 229.47m as operating margin fell 4.01 points. Collection of old work can improve while new orders slow.'],
     ['גוואורוי · בין ביצוע העבודה, החיוב והגבייה',
      'הקריאה האוטומטית לא הצליחה לדרג את 2016 כי מספר הביאור 7.61 הופיע לפני ההכנסות. קריאת הטבלה המקורית מגלה עלייה של 1.50 נקודות אחוז בשיעור הרווח התפעולי. לכן רק בבדיקת הרגישות הנפרדת נרשמה התוספת של מודל תזכורת התקבולים* כהתרעת שווא. שווי העבודות שבוצעו וטרם חויבו הגיע ל־760.54 מיליון יואן. ב־2017 גדלו התקבולים ב־229.47 מיליון יואן ושיעור הרווח התפעולי ירד ב־4.01 נקודות אחוז. גביית חובות ישנים יכולה להשתפר בזמן שקצב ההזמנות החדשות נחלש.'],
     '600562.15.22 600562.16.52 600562.16.90 600562.17.11 600562.17.51')
(base/'cards.json').write_text(json.dumps(notes,ensure_ascii=False,indent=2)+'\n')
