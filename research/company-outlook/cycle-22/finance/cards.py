from panel import read,H,json
refs={r['identifier']:r['url'] for r in read('sources.csv')}
cards=[]
def add(a,b,c,d,links):
    cards.append(dict(en=[a,b],he=[c,d],links=[[s,refs[k]] for k,s in links.items()]))
add(
'When did the margin actually fall?',
'The profit margin used for comparison was still unknown on 12 December. Among 240 of 332 false alarms with consistent figures, 36 ended more than 0.5 percentage points below the September trailing margin. In 33 of those 36 the comparison year itself had already slipped by more than half a point by December. This timing explains some false alarms. All 332 still count.',
'מתי נשחק שיעור הרווח בפועל?',
'ב־12 בדצמבר עדיין לא היה ידוע שיעור הרווח השנתי שישמש להשוואה. מתוך 332 התרעות שווא היו נתונים עקביים ל־240. ב־36 מהן השנה הבאה הסתיימה ביותר מחצי נקודת אחוז מתחת לשיעור ב־12 החודשים שהסתיימו בספטמבר. ב־33 מתוך ה־36 כבר נשחק שיעור הרווח של שנת ההשוואה עצמה ביותר מחצי נקודה עד דצמבר. כל 332 התרעות השווא נשארות בספירה.',
{})
add(
'The 13 later losses were a different test',
'Of 332 false alarms, 141 had another eligible annual decision. Thirteen of those later targets turned serious, versus none of 33 observable quiet non-events. All 13 received another warning. At every repeat decision the first annual result was still unpublished. QVC and its parent both recorded the same $902m goodwill and $578m brand losses. These two filings describe one exposure.',
'שלושה עשר הפסדים מאוחרים שייכים למבחן אחר',
'מתוך 332 התרעות שווא נמצאה החלטה כשירה לשנה העוקבת ב־141 מקרים. ב־13 מהיעדים החדשים נרשמה הידרדרות חמורה, לעומת אפס מתוך 33 מקרים זמינים שבהם לא ניתנה התרעה ולא נרשמה הידרדרות ביעד המקורי. בכל ה־13 ניתנה התרעה נוספת לפני פרסום התוצאה הראשונה. קיו־וי־סי והחברה האם רשמו אותן ירידות ערך במוניטין ובמותגים בסך 902 ו־578 מיליון דולר. החשיפה משותפת.',
{'41_parent':'QVC 2023','43_parent':'Qurate 2023','41_late':'QVC 2024','43_late':'Qurate 2024'})
add(
'An impairment can change the sign and leave the damage',
'Eleven of the 13 later reports disclosed asset write-downs. Adding back the selected expense in both annual columns restored positive operating profit in eight. Only Clarus, FIS and Blackbaud then cleared the original margin boundary. Excluding QVC leaves seven and three out of ten. At Quest, even $1.05m of mechanically restored profit was $0.33m short. These reversals cannot recover lost capital.',
'גם כשההפסד נעלם בחישוב, הפגיעה עשויה להישאר',
'ב־11 מתוך 13 הדוחות המאוחרים נרשמו ירידות ערך. הוספת ההוצאה שנבחרה בחזרה לרווח בשתי שנות ההשוואה החזירה שמונה חברות לרווח תפעולי חיובי. רק קלארוס, אף־איי־אס ובלאקבוד עברו גם את סף הרווחיות המקורי. ללא החברה הבת קיו־וי־סי התוצאות הן שבע ושלוש מתוך עשר. בקווסט גם רווח מחושב של 1.05 מיליון דולר היה נמוך מהדרוש ב־0.33 מיליון. החישוב אינו משיב הון שאבד.',
{'36_late':'Clarus','37_late':'FIS','42_late':'Blackbaud','44_late':'Quest'})
add(
'Beasley missed a loss despite a rebound in advertising',
'By 12/12/2021 radio sales were recovering. A 10% reduction in estimated values across 13 license markets would have cost $10.65m using stale 2020 data. Updated values were unknown. The later $52.87m loss in asset value also reflected a sale, goodwill and esports. Undoing the whole charge clears the margin boundary by $4.29m. Reversing only radio license losses leaves about $10.4m of operating loss.',
'ביזלי עברה להפסד למרות התאוששות הפרסום',
'ב־12/12/2021 כבר התאוששו הכנסות הרדיו. ירידה של 10% בשווי המוערך ב־13 שווקים הייתה גורעת 10.65 מיליון דולר לפי נתוני 2020 שכבר התיישנו. השווי העדכני לא היה ידוע. ירידות הערך המאוחרות בסך 52.87 מיליון דולר כללו גם מכירה, מוניטין וספורט אלקטרוני. ביטול ההוצאה כולה עובר את סף הרווחיות ב־4.29 מיליון דולר. ביטול ירידת ערך רישיונות הרדיו בלבד מותיר הפסד תפעולי של כ־10.4 מיליון.',
{'10_annual':'Beasley 2020','10_q3':'Beasley 09/2021','10_outcome':'Beasley 2022'})
add(
'Stoneridge lost business where the market was expected to grow',
'In November 2023 North American auto production was forecast to rise, yet domestic programs faced lower volumes and a supplier needed support. A major customer also expected a softer truck market. In 2024 European launches helped Electronics. North American auto losses of $52.9m in Control Devices included programs reaching their end. Replacing those sales would have required 15.54% contribution to clear the margin boundary. Just 0.72% would have erased the loss.',
'סטונרידג׳ איבדה מכירות בשוק שצפו לו צמיחה',
'בנובמבר 2023 התחזית הייתה לעלייה בייצור רכב בצפון אמריקה, אך בתוכניות מקומיות נרשמה חולשה וספק נזקק לתמיכה. לקוח מרכזי צפה היחלשות בשוק המשאיות. ב־2024 השקות באירופה סייעו לאלקטרוניקה. מכירות חטיבת הבקרה לרכב בצפון אמריקה ירדו ב־52.9 מיליון דולר גם בשל סיום תוכניות ייצור. החלפת המכירות חייבה שיעור תרומה של 15.54% כדי לעבור את סף הרווחיות. לאיזון בלבד נדרשו 0.72%.',
{'21_annual':'Stoneridge 2022','21_q3':'Stoneridge 09/2023','21_refi':'Stoneridge 02/11/2023','21_outcome':'Stoneridge 2024'})
add(
'PACCAR could pay and still order fewer parts',
'The customer’s nine-month operating cash rose 68.9% as inventory grew 19.3% from December. Its European truck deliveries then fell 28.2% in 2024. Lower worldwide truck volumes cost $457.6m of gross profit on $2,107.6m of sales, or 21.7%, above the earlier reported truck gross margin of 16.4%. This measured change belongs to PACCAR. Stoneridge’s own variable cost per component remains unknown.',
'פאקר יכלה לשלם ועדיין להזמין פחות חלקים',
'התזרים השוטף של הלקוחה בתשעה חודשים עלה ב־68.9% והמלאי גדל ב־19.3% מדצמבר. ב־2024 מסירות המשאיות שלה באירופה ירדו ב־28.2%. ירידת הכמות בעולם גרעה 457.6 מיליון דולר מהרווח הגולמי על ירידה של 2,107.6 מיליון במכירות. מדובר ב־21.7%, מעל שיעור הרווח הגולמי הקודם של 16.4% במשאיות. הנתון שייך לפאקר. העלות המשתנה לרכיב אצל סטונרידג׳ אינה ידועה.',
{'34_release':'PACCAR 24/10/2023','34_q3':'PACCAR 02/11/2023','34_outcome':'PACCAR 2024'})
add(
'Management correctly called a slowdown and missed its size',
'PACCAR’s 2024 market midpoint was 280,000 heavy trucks in each region. US and Canadian sales were 268,100. European registrations were 316,100, above the upper end by 16,100. Capital investment exceeded the high estimate by $70.8m. Research expense fell $17.1m below the low estimate. Track each promise by unit and release date. A directionally sound outlook can still misstate investment needs.',
'ההנהלה זיהתה את כיוון ההאטה וטעתה בעוצמתה',
'אמצע טווח התחזית של פאקר ל־2024 היה 280 אלף משאיות כבדות בכל אחד משני השווקים. בארה״ב ובקנדה נמכרו 268,100. באירופה נרשמו 316,100, מעל התקרה ב־16,100. השקעות הוניות חרגו ב־70.8 מיליון דולר מהתקרה והוצאות המחקר והפיתוח היו נמוכות ב־17.1 מיליון מהרף התחתון. יש לעקוב אחרי כל תחזית לפי יחידה ומועד פרסום גם כשהכיוון נכון.',
{'34_release':'PACCAR 24/10/2023','34_outcome':'PACCAR 2024'})
add(
'TSS had a real financing problem inside a false alarm',
'Resale explained about 94% of the September 2021 quarter’s lost sales. One customer accounted for 96% of remaining revenue. Only $77,000 was available against a $1.5m credit ceiling and nothing was available at year-end. In 2022 operating profit recovered to $914,000. Receivables transfer fees rose by $633,000 below operating profit. A bank payment does not prove customer collection.',
'בתוך התרעת שווא התגלה קושי מימוני אמיתי',
'מכירה חוזרת הסבירה כ־94% מהירידה במכירות ברבעון שהסתיים בספטמבר 2021. לקוח אחד סיפק 96% מההכנסות שנותרו. רק 77 אלף דולר היו זמינים מתוך מסגרת של 1.5 מיליון ובסוף השנה לא הייתה אפשרות למשוך כלל. ב־2022 הרווח התפעולי התאושש ל־914 אלף דולר. עמלות העברת חובות לקוחות גדלו ב־633 אלף דולר ונרשמו בהוצאות המימון. תשלום מהבנק אינו מוכיח גבייה מהלקוח.',
{'11_q3':'TSS 09/2021','11_base':'TSS 2021','11_outcome':'TSS 2022'})
add(
'The timing of supplier payments changed the cash answer',
'In a TSS stress scenario, paying all $10.58m of recorded supplier and accrued balances with no additional receipts leaves about $1.38m in December and a $0.79m gap in July 2022. Receiving the $1.08m opening balance instead leaves $0.29m after July repayment. All other net flows are held flat. Actual debt was paid early and warrants later created 1,883,326 new shares.',
'עיתוי תשלומי הספקים הכריע בתרחיש המזומן',
'בתרחיש לחץ, תשלום מלוא החוב לספקים וההוצאות לשלם בסך 10.58 מיליון דולר ללא תקבולים נוספים משאיר לחברה כ־1.38 מיליון בדצמבר ומחסור של 0.79 מיליון ביולי 2022. גביית יתרת הפתיחה של 1.08 מיליון מותירה 0.29 מיליון אחרי הפירעון ביולי. יתר התזרימים נטו הוחזקו באפס. בפועל החוב נפרע מוקדם ומימוש כתבי אופציה הוסיף 1,883,326 מניות.',
{'11_q3':'TSS 09/2021','11_outcome':'TSS 2022'})
add(
'Primoris earned revenue beyond its estimate. What was protected?',
'September 2023 backlog included $2,059m of estimated framework work. Four quarters of subsequent revenue in that category reached $2,195m. New orders can explain part of this. At the cutoff $164.6m of unapproved changes were already in cumulative revenue. Reversing a quarter of that balance against nine-month results alone would cut operating margin from 4.24% to 3.30%. Protected profit remains unknown.',
'פרימוריס עברה את אומדן ההכנסות. כמה היה מובטח?',
'הצבר בספטמבר 2023 כלל אומדן של 2,059 מיליון דולר בחוזי מסגרת. ההכנסה בקטגוריה בארבעת הרבעונים הבאים הגיעה ל־2,195 מיליון, וייתכן שחלקה נבע מהזמנות חדשות. במועד ההחלטה כבר הוכרו במצטבר 164.6 מיליון דולר בגין שינויים שטרם אושרו. הפחתת רבע מהיתרה מתוצאות תשעת החודשים בלבד הייתה מקטינה את שיעור הרווח התפעולי מ־4.24% ל־3.30%. הרווח המובטח אינו ידוע.',
{'24_q3':'Primoris 09/2023','24_base':'Primoris 2023','24_follow':'Primoris 09/2024','24_outcome':'Primoris 2024'})
add(
'Kronos sold more tonnes and suffered a severe loss',
'First-quarter 2025 volume and prices rose and operating profit nearly doubled. By 06/08/2025 second-quarter utilization had dropped from 99% to 81%. In the fourth quarter sales rose about 8,000 tonnes while output fell about 50,000. Full-year idle production cost rose from $12m to $111m. Reversing the extra $99m restores $62.5m profit but leaves it $49.3m below the margin boundary. Waiting for confirmation forfeited the initial warning.',
'קרונוס מכרה יותר טונות ועברה להפסד כבד',
'ברבעון הראשון של 2025 עלו הכמות והמחיר והרווח התפעולי כמעט הוכפל. ב־06/08/2025 פורסם כי הניצולת ברבעון השני ירדה מ־99% ל־81%. ברבעון הרביעי המכירות גדלו בכ־8,000 טונות והתפוקה ירדה בכ־50 אלף. העלות השנתית של כושר ייצור לא מנוצל עלתה מ־12 ל־111 מיליון דולר. גם אחרי ביטול התוספת של 99 מיליון, הרווח המחושב של 62.5 מיליון נמוך ב־49.3 מיליון מסף הרווחיות. המתנה לאישור איבדה את ההתרעה המקורית.',
{'35_q3':'Kronos 09/2024','35_next':'Kronos 03/2025','35_q2':'Kronos 06/2025','35_q3b':'Kronos 09/2025','35_outcome':'Kronos 2025'})
add(
'Similar sales pressure, different plastics businesses',
'At Myers an acquisition added $102.7m to 2024 sales as volume and prices together removed $79.1m. Undoing $22m of goodwill expense leaves a $3.81m shortfall. Avient recovered with cheaper inputs and higher demand. Removing $89.5m of favorable changes in remediation, insurance and restructuring still leaves $53.1m above the boundary. Check each product’s spread and customer inventory cycle.',
'לחץ דומה על מכירות בשתי חברות פלסטיק שונות',
'במאיירס רכישה הוסיפה 102.7 מיליון דולר למכירות 2024 בזמן שכמות ומחיר גרעו יחד 79.1 מיליון. ביטול ירידת ערך מוניטין של 22 מיליון עדיין מותיר פער של 3.81 מיליון לרף הנדרש. אוויאנט התאוששה בזכות תשומות זולות יותר וביקוש משופר. נטרול שינויים חיוביים של 89.5 מיליון בשיקום סביבתי, ביטוח וארגון מחדש עדיין משאיר 53.1 מיליון מעל לרף. יש לבדוק את המרווח ומלאי הלקוחות לכל מוצר.',
{'17_q3':'Myers 09/2023','17_outcome':'Myers 2024','23_q3':'Avient 09/2023','23_outcome':'Avient 2024'})
add(
'Regulation did not resolve the warning',
'Tampa’s reported quarterly sales fell $117m in 2023 as a gas operation left the business. Electric sales rose $43m. Unitil’s electricity volume fell 4.9% while rates supported adjusted gross profit. Both warnings were false. At Old Dominion Electric the tariff targets a net return linked to interest. Its operating margin still lost 1.98 percentage points. A blanket exemption would have lost a correct detection.',
'הפיקוח אינו פותר את שאלת ההתרעה',
'מכירות טמפה ברבעון ירדו ב־117 מיליון דולר ב־2023 עם העברת פעילות הגז. מכירות החשמל עלו ב־43 מיליון. ביוניטיל כמות החשמל ירדה ב־4.9% והתעריפים תמכו ברווח הגולמי המתואם. שתי ההתרעות היו שגויות. באולד דומיניון אלקטריק התעריף מכוון לרווח נקי הקשור לריבית. שיעור הרווח התפעולי בכל זאת איבד 1.98 נקודות אחוז. פטור גורף היה מחמיץ זיהוי נכון.',
{'18_q3':'Tampa Electric 09/2023','19_q3':'Unitil 09/2023','20_q3':'ODEC 09/2023','20_outcome':'ODEC 2024'})
(H/'cards.json').write_text(json.dumps(cards,ensure_ascii=False,indent=2)+'\n')
