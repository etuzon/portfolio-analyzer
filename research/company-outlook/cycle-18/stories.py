from extract import *
import json
def L(x,y):return {'en':x,'he':y}
out=json.loads(Path('finance/stories.json').read_text())
for v in out:v['category']=L('Israel and FIMI','ישראל ופימי')
def story(name,date,en,he,links,cat=0):
    a,b,c=en;aa,bb,cc=he
    out.append(dict(name=name,date=date,en=dict(signal=a,then=b,action=c),he=dict(signal=aa,then=bb,action=cc),links=links,category=[L('Operating warnings','התרעות תפעוליות'),L('Financing and exits','מימון ויציאה מהמסחר'),L('Buffett','באפט'),L('Revenue quality','איכות ההכנסות')][cat]))
sec='https://www.sec.gov/Archives/edgar/data/'
bh='https://www.berkshirehathaway.com/letters/'
book=read('ledger.csv')
def case(name,y,more=[]):
    r=next(v for v in book if v['name'].startswith(name) and v['year']==str(y) and v['horizon']=='future')
    return [[r['filed'].replace('-','/')[8:]+'/'+r['filed'][5:7]+'/'+str(y),r['url']]]+([[r['published'][8:]+'/'+r['published'][5:7]+'/'+r['published'][:4],r['outcome']]] if r['outcome'] else [])+more
def urls(*args):return [[label,sec+x] for label,x in args]
story('MYR Group','2023-04-26',[
'The first quarter showed a $5.1m operating hit from project estimates and a $25.2m balance of recognized changes or claims still under negotiation. By September the figures were $32.2m over nine months and $57.1m outstanding. Q3 margin and Cycle 17 were silent. The prior annual signal and v6 warned.',
'The 2024 annual margin fell 1.93 points as estimate changes cut operating income by $146.5m. The same clue gave a false alarm in 2024. Estimates still cost $52.8m in 2025, yet margin recovered 2.95 points.',
'Ask which projects remain open and whether customers have approved the claims. A smaller additional loss can improve the year-on-year comparison. Five decisions give only one company.'],[
'ברבעון הראשון הפחיתו עדכוני אומדנים 5.1 מיליון דולר מהרווח התפעולי. יתרת ההכנסות שהוכרו משינויים ותביעות שעדיין במשא ומתן הייתה 25.2 מיליון. בספטמבר הגיעה הפגיעה המצטברת ל־32.2 מיליון וההכנסות שבמחלוקת ל־57.1 מיליון. הרבעון האחרון וסבב 17 לא התריעו. הנתון השנתי וגרסה 6 התריעו.',
'ב־2024 ירד שיעור הרווח התפעולי ב־1.93 נקודות אחוז. עדכוני האומדנים גרעו 146.5 מיליון דולר. אותה התרעה נכשלה ב־2024. ב־2025 נגרעו 52.8 מיליון אך שיעור הרווח התאושש ב־2.95 נקודות אחוז.',
'בדקו אילו עבודות עדיין פתוחות והאם אושרו התביעות. הפסד נוסף קטן יותר יכול לשפר את התוצאה לעומת השנה הקודמת. חמש החלטות בחברה אחת.'],urls(('26/04/2023','700923/000070092323000042/myrg-20230331.htm'),('26/07/2023','700923/000070092323000056/myrg-20230630.htm'))+case('MYR ',2023)+case('MYR ',2024))
story('Eastman Kodak','2023-05-09',[
'In Q1 lower Print volume cost $40m of sales, offset by $30m of pricing and mix. By Q3 the volume drag was $37m for just $4m of offset. Nine-month opening revenue fell from $36m to $31m. Q3, nine months, the last annual change, Cycle 17 and both peer models missed.',
'FY2024 revenue fell $74m. Gross profit lost $7m, overhead rose $20m and other operating items partly offset the damage. Operating profit of $4m became a $7m loss even as net income rose from $75m to $102m.',
'Test customer volumes after each price increase. Prepaid service revenue did not measure the Print volume loss. The warning was right but its causal link is weak.'],[
'ברבעון הראשון גרעה הירידה בכמות בתחום הדפוס 40 מיליון דולר מהמכירות ומחיר ותמהיל קיזזו 30 מיליון. ברבעון השלישי נגרעו 37 מיליון ורק 4 מיליון קוזזו. בתשעה חודשים ירדה ההכנסה מיתרות פתיחה מ־36 ל־31 מיליון. הרבעון, תשעת החודשים, השינוי השנתי האחרון, סבב 17 ושתי גרסאות מודל העמיתים החמיצו.',
'ב־2024 ירדו ההכנסות ב־74 מיליון דולר. הרווח הגולמי פחת ב־7 מיליון והוצאות המכירה וההנהלה גדלו ב־20 מיליון. סעיפים אחרים קיזזו חלק מהפגיעה. רווח תפעולי של 4 מיליון הפך להפסד של 7 מיליון אף שהרווח הנקי עלה מ־75 ל־102 מיליון.',
'בדקו את הכמויות אחרי כל העלאת מחיר. הכנסות משירות ששולם מראש אינן מודדות את הירידה בכמויות הדפוס. ההתרעה הצליחה אך הקשר הסיבתי חלש.'],urls(('09/05/2023','31235/000143774923013304/ekc20230331_10q.htm'))+case('EASTMAN KODAK',2023))
story('NACCO Industries','2022-08-03',[
'The June report flagged future depreciation at the Mississippi mine. On 02/11/2022 management expected materially worse 2023 earnings there. Cost increases would precede contractual escalation. Other mines had different protections. Q3 warned, while the royalty stream and Cycle 17 missed.',
'The group swung from $69.986m operating profit to a $70.137m loss. A $65.9m impairment recorded in late 2023 magnified the damage. Even reversing it mechanically leaves a loss. Group operating profit recovered to $35.705m in 2024.',
'Stress delivered tons, diesel and repair expenses against the actual index lag. The contract identified the exposed mine well before the impairment. It did not predict the charge or the stock return.'],[
'דוח יוני התריע על הוצאות פחת עתידיות במכרה במיסיסיפי. ב־02/11/2022 צפתה ההנהלה ירידה ניכרת ברווח שם ב־2023. ההתייקרות הקדימה את ההצמדה החוזית. במכרות אחרים היו תנאים שונים. הרבעון האחרון התריע, התמלוגים וסבב 17 החמיצו.',
'רווח תפעולי קבוצתי של 69.986 מיליון דולר הפך להפסד של 70.137 מיליון. ירידת ערך של 65.9 מיליון החריפה את הפגיעה. גם בנטרול חשבונאי נותר הפסד. ב־2024 הרווח התפעולי התאושש ל־35.705 מיליון.',
'השוו טונות שסופקו, דלק ותיקונים לפיגור בעדכון המחיר. החוזה זיהה את המכרה החשוף מוקדם, ללא תחזית לסכום המחיקה או לתשואה.'],urls(('03/08/2022','789933/000078993322000050/nacco-20220630.htm'))+case('NACCO ',2022)+case('NACCO ',2023))
story('ZoomInfo','2023-05-01',[
'Management expected macro pressure on retention after 104% in 2022. By October the opening revenue stream had grown to $375.8m from $325.9m and management considered the credit allowance insignificant. Both peer flags and all three simple margin comparisons missed.',
'Annual net retention was later reported at 87% in both 2023 and 2024. In 2024 the company tightened prepayment rules, revised receivable reserves and recorded $53.3m of office impairment. Margin fell 12.91 points.',
'Ask for bookings and collections by vintage and customer size. The early retention concern could justify diligence. It did not reveal the office write-down or the later reserve charge.'],[
'לאחר שימור הכנסות נטו של 104% ב־2022 הזהירה ההנהלה מלחץ כלכלי. באוקטובר ההכנסה מיתרות פתיחה עלתה מ־325.9 ל־375.8 מיליון דולר וההפרשה להפסדי אשראי הוגדרה לא מהותית. שתי תחזיות העמיתים ושלוש השוואות הרווחיות החמיצו.',
'שימור ההכנסות השנתי היה 87% ב־2023 וב־2024. ב־2024 הוחמרו דרישות התשלום מראש, עודכנו הפרשות ונרשמה ירידת ערך של 53.3 מיליון דולר בגין משרדים. שיעור הרווח ירד ב־12.91 נקודות אחוז.',
'בקשו הזמנות וגבייה לפי זמן הצטרפות וגודל לקוח. החשש לשימור הצדיק בירור, אך לא גילה את המחיקה במשרדים או את סכום ההפרשה.'],urls(('01/05/2023','1794515/000179451523000080/zi-20230331.htm'))+case('ZOOMINFO',2023))
story('Activision Blizzard','2021-11-02',[
'The previous opening-balance alarm was false. A year later the measure rose from $1.3bn to $1.7bn. Monthly active users fell 4% sequentially but were comparable year over year. Quarterly net bookings increased. No main alarm anticipated the 2022 margin drop.',
'Margin fell 14.84 points amid weaker title comparisons. Microsoft’s subsequent agreement offered $95, a 45.3% premium to the 14/01/2022 close. On 13/10/2023 eligible shares became rights to that cash.',
'Price the standalone business and the deal separately. The bid was unknown at the cutoff. A correct margin warning could have induced a sale before the premium. This is no measured return from the decision date.'],[
'התרעת יתרת הפתיחה הקודמת הייתה שגויה. כעבור שנה עלה הסכום מ־1.3 ל־1.7 מיליארד דולר. מספר המשתמשים הפעילים בחודש ירד ב־4% לעומת הרבעון הקודם אך היה דומה למקביל אשתקד. ההזמנות נטו גדלו. לא התקבלה התרעה מרכזית.',
'שיעור הרווח ירד ב־14.84 נקודות אחוז על רקע חולשה במכירות כותרים. מיקרוסופט הציעה בהמשך 95 דולר, פרמיה של 45.3% על שער 14/01/2022. ב־13/10/2023 המניות הזכאיות הומרו בזכות לקבל את התמורה.',
'העריכו בנפרד את העסק ואת העסקה. ההצעה לא הייתה ידועה במועד ההחלטה. התרעה נכונה יכלה לגרום למכירה לפני הפרמיה. אין כאן מדידת תשואה ממועד ההחלטה.'],case('ACTIVISION',2020)+case('ACTIVISION',2021)+urls(('02/11/2021','718877/000110465921133016/tm2131449d1_ex99-1.htm'),('Microsoft · 2022','718877/000110465922025210/tm225196-3_prem14a.htm'),('13/10/2023','718877/000110465923108985/tm2328253d1_8k.htm')),1)
story('Yellow Corporation','2023-02-09',[
'A $500m asset-based facility had just $47.7m available in December. Management would access $6.7m. On 03/05/2023 it reported $154.7m cash plus $12.8m managed access, against $1,296.8m due in two 2024 maturities.',
'The July waiver introduced weekly liquidity reporting. A threatened strike led customers to move shipments even though the notice was recalled. Yellow filed on 06/08/2023, 95 days after the March accounts were filed. Nasdaq began delisting proceedings.',
'Stress a sudden loss of freight and eligible receivables before the maturity date. The public figures supported a funding review. The trigger and filing date were unknowable. This is a selected credit case outside the margin panel.'],[
'במסגרת אשראי של 500 מיליון דולר היו בדצמבר רק 47.7 מיליון זמינים. ההנהלה הייתה מנצלת 6.7 מיליון. ב־03/05/2023 דווח על 154.7 מיליון במזומן ועוד 12.8 מיליון זמינים לפי מדיניות החברה מול שני פירעונות בסך 1,296.8 מיליון ב־2024.',
'בהסדר יולי נדרש דיווח נזילות שבועי. איום בשביתה גרם ללקוחות להעביר משלוחים אף שההודעה בוטלה. ב־06/08/2023 הוגשה בקשה להגנה מפני נושים, 95 ימים אחרי פרסום דוחות מרץ. החלו הליכי מחיקה מהמסחר.',
'בדקו אובדן פתאומי של הובלות וחייבים כשירים לפני הפירעון. המספרים הצדיקו בדיקת מימון אך לא חשפו את מועד הכשל. זהו מקרה אשראי נבחר מחוץ למדגם הרווחיות.'],urls(('09/02/2023','716006/000095017023002332/yell-20221231.htm'),('03/05/2023','716006/000095017023017145/yell-20230331.htm'),('10/07/2023','716006/000095017023032330/yell-20230707.htm'),('2023 Q2','716006/000095017023042071/yell-20230630.htm'),('09/08/2023','716006/000095017023040179/yell-20230807.htm')),1)
story('MRC Global','2024-11-06',[
'Revenue from opening deposits declined to $6m from $8m. The operating comparisons also warned.',
'DNOW acquired MRC Global and the exchange filed for removal from listing. No comparable stand-alone FY2025 margin was available.',
'Retain the attempt and the exit. Counting a missing year as either a correct warning or stability biases the test.'],[
'ההכנסה מיתרת המקדמות ירדה מ־8 ל־6 מיליון דולר. גם השוואות הרווח התפעולי התריעו.',
'חברת DNOW רכשה את החברה והבורסה הגישה בקשת מחיקה. אין שיעור רווח עצמאי בר השוואה ל־2025.',
'שמרו את הניסיון ואת סיבת היציאה. ייחוס הצלחה או יציבות לשנה החסרה מטה את הבדיקה.'],case('MRC GLOBAL',2024)+urls(('06/11/2025','1439095/000119312525269775/d265684d8k.htm')),1)
story('Allison Transmission','2024-10-30',[
'The tag showed $29m vs $35m. But opening $130m plus $37m of additions less $29m earned equals $138m. The note reports a full movement.',
'The margin fell 1.52 points. This looked like a new detection. Assuming no reversals, revenue from old obligations could have been anywhere from zero to $29m, compared with zero to $35m earlier.',
'A numerical hit fails its economic definition. Withhold a directional conclusion until the note isolates opening amounts.'],[
'התג הציג 29 מול 35 מיליון דולר. יתרת פתיחה של 130 מיליון ועוד 37 מיליון תוספות פחות 29 מיליון שהוכרו נותנת 138 מיליון. הביאור מציג תנועה מלאה.',
'שיעור הרווח ירד ב־1.52 נקודות אחוז. לכאורה זהו זיהוי נוסף. בהנחה שאין ביטולי רישום, ההכנסה מהתחייבויות ישנות יכולה להיות בין אפס ל־29 מיליון, מול אפס עד 35 מיליון קודם.',
'התאמה מספרית נכשלת בהגדרה הכלכלית. אין לקבוע כיוון בלי פירוט של ההכנסה מיתרת הפתיחה.'],case('ALLISON',2024),3)
story('GEICO · Berkshire Hathaway','1981-02-27',[
'Buffett’s retrospective described underestimated claims, underpriced policies and near failure. He backed Jack Byrne and the structural cost advantage in 1976.',
'The 1980 letter shows $47.138m cost. In 1983 Berkshire tendered shares for $21m, keeping the same ownership percentage. A restated $19.575m gain implies $1.425m cost removed. That explains the later $45.713m carrying cost. In 1995 Berkshire agreed to buy the remaining half for $2.3bn.',
'Verify loss development and adequate capital until policies reset. The enduring advantage must survive realistic claims costs. The date shown is the letter, not a contemporaneous forecast.'],[
'באפט תיאר בדיעבד הערכת חסר של תביעות, תמחור נמוך וסכנת קריסה. ב־1976 הוא נתן אמון בג׳ק ביירן וביתרון העלות המבני.',
'ב־1980 דווחה עלות של 47.138 מיליון דולר. ב־1983 מכרה ברקשייר מניות לגייקו תמורת 21 מיליון בלי שינוי בשיעור הבעלות. רווח שהוצג מחדש בסך 19.575 מיליון משקף גריעת עלות של 1.425 מיליון. כך מוסברת יתרת עלות של 45.713 מיליון. ב־1995 הוסכם על רכישת המחצית שנותרה תמורת 2.3 מיליארד דולר.',
'בדקו את התפתחות התביעות ואת ההון עד חידוש הפוליסות. יתרון התחרות חייב לשרוד עלויות אמיתיות. התאריך הוא מועד המכתב בדיעבד.'],[['1980',bh+'1980.html'],['1983',bh+'1983.html'],['1984',bh+'1984.html'],['1995',bh+'1995.html'],['1996',bh+'1996.html'],['2010',bh+'2010ltr.pdf#page=8']],2)
story('Tesco · Berkshire Hathaway','2015-02-27',[
'Buffett’s letter describes losing confidence in management in 2013. Berkshire sold 114m shares at a $43m profit but kept substantial exposure.',
'On 22/09/2014 Tesco disclosed accelerated commercial income and delayed costs. Its interim report confirmed a £263m overstatement of expected profit. After exiting in 2014 Berkshire reported a $444m after-tax loss on the investment.',
'Test whether traffic can return without lasting price cuts and whether supplier income is earned. This later explanation cannot time a historical exit. GEICO shows why reflexively exiting every troubled company can also fail.'],[
'במכתב תיאר באפט אובדן אמון בהנהלה ב־2013. ברקשייר מכרה 114 מיליון מניות ברווח של 43 מיליון דולר אך נשארה חשופה.',
'ב־22/09/2014 דיווחה טסקו על הקדמת הכנסה מסחרית ודחיית הוצאות. דוח הביניים אישר הפרזה של 263 מיליון ליש״ט בתחזית הרווח. לאחר היציאה ב־2014 דיווחה ברקשייר על הפסד של 444 מיליון דולר לאחר מס בהשקעה.',
'בדקו אם אפשר להשיב קונים ללא הוזלה קבועה ואם ההכנסה מספקים אכן נצברה. ההסבר המאוחר אינו מתזמן יציאה. גייקו ממחישה גם את הסיכון במכירה אוטומטית.'],[['22/09/2014','https://www.tescoplc.com/news/news-releases/2014/trading-update-1'],['2014/15','https://www.tescoplc.com/media/hm2hnfbe/interim_2014-15_results_statement.pdf'],['2014',bh+'2014ltr.pdf#page=16']],2)
Path('stories.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
