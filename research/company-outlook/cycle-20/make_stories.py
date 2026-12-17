"""Bilingual investigator notes added after grading. Links come from the frozen disclosure identities."""
import csv,json
from pathlib import Path
rows={(r['id'],r['year']):r for r in csv.DictReader(open('withdrawals.csv'))}
cards=[]
def source(url,en,he):return dict(url=url,en=en,he=he)
def filings(code,y,label=''):
 r=rows[code,str(y)]
 return [source(r['q3_url'],f'{label}Q3 {y}',f'{label}רבעון שלישי {y}'),source(r['outcome'],f'{label}FY {y+1}',f'{label}דוח שנתי {y+1}')]
def add(name,en,he,sources):
 c=dict(name=name,sources=sources)
 for k,v in [('en',en),('he',he)]:
  c[k]=dict(zip(['title','clue','outcome','decision'],v,strict=True))
 cards.append(c)
add('Kronos Worldwide · Tronox',[
 'A busy factory can still be exposed to falling prices',
 'At 06/11/2024 Kronos reported 21% higher third-quarter sales volume of titanium dioxide and 1% lower prices. Utilization rose from 73% to 92%. At product rival Tronox, volume fell 7% from Q2, more than expected.',
 'In 2025 Kronos sold 2% more volume at prices down 4%. Unabsorbed fixed costs grew from $12m to $111m. Operating profit of $122.9m turned into a $36.5m loss. The first decline located was in Q2, filed 06/08/2025.',
 'Retain the warning. Even restoring the $99m extra cost leaves profit below the margin threshold. The share lost 55.9% net in the historical comparison.'
],[
 'גם מפעל עמוס חשוף לירידת מחירים',
 'ב־06/11/2024 דיווחה קרונוס על גידול שנתי של 21% בכמות הטיטניום הדו־חמצני שנמכרה ברבעון השלישי, לצד ירידה של 1% במחיר. הניצולת עלתה מ־73% ל־92%. אצל המתחרה טרונוקס ירדה הכמות ב־7% לעומת הרבעון השני, יותר מהצפוי.',
 'ב־2025 עלתה כמות המכירות ב־2% והמחירים ירדו ב־4%. עלויות קבועות שלא נספגו עלו מ־12 ל־111 מיליון דולר. רווח תפעולי של 122.9 מיליון דולר הפך להפסד של 36.5 מיליון. השחיקה הראשונה שנמצאה הייתה ברבעון השני, בדוח מ־06/08/2025.',
 'יש להשאיר את ההתרעה. גם ביטול מלוא תוספת העלות של 99 מיליון דולר אינו מספיק למניעת השחיקה. המניה איבדה 55.9% נטו בהשוואה ההיסטורית.'
],filings('0001257640',2024)+[source(rows['0001257640','2024']['next2_url'],'Q2 2025','רבעון שני 2025'),source('https://www.tronox.com/tronox-reports-third-quarter-2024-financial-results/','Tronox Q3','טרונוקס ברבעון השלישי'),source('https://www.tronox.com/tronox-reports-fourth-quarter-and-full-year-2024-financial-results/','Tronox Q4','טרונוקס ברבעון הרביעי')])
add('Cinesystem',[
 'A genuine improvement met a forced shutdown',
 'By 14/11/2019 cinema occupancy rose from 17.6% to 21.1% in Q3 with the same 160 screens. Lease accounting increased nine-month reported operating cash by R$7.20m. Management expected approved credit to bridge a gap.',
 'All screens closed on 19/03/2020. Sales fell from R$166.48m to R$41.13m. A profit of R$11.69m before financing and tax became a loss of R$35.05m. Q1 results were filed on 05/06/2020.',
 'Stress fixed rent and actual draw rights. The cancelled warning was costly in accounting terms. There is no evidence that a cinema could have forecast this shutdown in December 2019.'
],[
 'שיפור אמיתי נקטע בסגירה כפויה',
 'עד 14/11/2019 דיווחה החברה שתפוסת האולמות ברבעון השלישי עלתה מ־17.6% ל־21.1%, עם אותם 160 מסכים. שינוי חשבונאי בחכירות הוסיף לתזרים המדווח מפעילות שוטפת 7.20 מיליון ריאל בתשעה חודשים. ההנהלה צפתה שאשראי מאושר יכסה פער מימוני.',
 'כל בתי הקולנוע נסגרו ב־19/03/2020. המכירות נפלו מ־166.48 ל־41.13 מיליון ריאל. רווח לפני מימון ומס של 11.69 מיליון ריאל הפך להפסד של 35.05 מיליון. הדוח לרבעון הראשון הוגש ב־05/06/2020.',
 'יש לבחון את דמי השכירות הקבועים ואת הזכות למשוך אשראי בתרחיש לחץ. ביטול ההתרעה החמיץ הידרדרות חמורה. אין ראיה שניתן היה לחזות בדצמבר 2019 את הסגירה.'
],filings('07.437.016/0001-05',2019)+[source(rows['07.437.016/0001-05','2019']['next1_url'],'Q1 2020','רבעון ראשון 2020')])
add('Marfrig · M. Dias Branco',[
 'One industry median, two pricing cycles',
 'At 12/12/2020 both food groups had three improving quarters. Q3 sales were up 32.1% and 30.9%. Each faced the same peer median decline of 0.93 points.',
 'In 2021 Marfrig gained 3.13 margin points. Its North American gross margin rose from 17.6% to 24.4%, while South America fell from 15.5% to 8.5%. M. Dias lost 4.77 points despite higher gross profit per kilogram. Its volume fell 14.3%.',
 'Check the local selling price, usable yield, input cost and units absorbed in each market. Group sales growth alone would have dismissed both warnings.'
],[
 'חציון ענפי אחד ושני מחזורי תמחור',
 'ב־12/12/2020 היו לשתי קבוצות המזון שלושה רבעוני שיפור. המכירות ברבעון השלישי צמחו ב־32.1% וב־30.9%. בשתי קבוצות ההשוואה ירד חציון הרווחיות ב־0.93 נקודת אחוז.',
 'ב־2021 עלה שיעור הרווח של מרפריג ב־3.13 נקודות אחוז. שיעור הרווח הגולמי בצפון אמריקה עלה מ־17.6% ל־24.4% ובדרום אמריקה ירד מ־15.5% ל־8.5%. אצל מ׳ דיאס נרשמה שחיקה של 4.77 נקודות אחוז למרות עלייה ברווח הגולמי לקילוגרם. הכמות שנמכרה ירדה ב־14.3%.',
 'יש לבדוק בכל שוק את המחיר המקומי, התפוקה שניתנת למכירה, עלות התשומות והכמות שנמכרה. הסתמכות על צמיחת ההכנסות של הקבוצה הייתה מבטלת את שתי ההתרעות.'
],filings('03.853.896/0001-40',2020,'Marfrig · ')+filings('07.206.816/0001-15',2020,'M. Dias · ')+[source('https://api.mziq.com/mzfilemanager/v2/d/b8180300-b881-4e6c-b970-12ad72a86ec8/89c4550b-11cb-8918-9117-543c2b0a6759?origin=1','Marfrig regions','אזורי הפעילות של מרפריג'),source('https://api.mziq.com/mzfilemanager/v2/d/fcf0301a-c792-45d6-a615-fc81722c9abe/e4a52d61-4af0-0d30-64cf-0923d6181d5f?origin=1#page=15','M. Dias units','כמויות אצל מ׳ דיאס')])
add('United States Lime & Minerals',[
 'The same signal reversed its meaning',
 'In Q3 2021 fuel costs pressured results. By Q3 2024 price and volume were up 14.2% and 5.4% even though nine-month volume was still down 4%. Strong quarterly results cancelled both alerts.',
 'In 2022 operating profit rose $8.37m but margin fell 1.33 points. In 2025 higher demand supported an 11.7% volume gain, a 5.6% price increase and a 3.03 point margin gain.',
 'Track fuel per tonne and customers by end market. Shares gained 14.6% net in the first comparison and lost 18.8% in the second. Both returns went against the margin direction.'
],[
 'אותו סימן קיבל משמעות הפוכה',
 'ברבעון השלישי של 2021 הכבידו עלויות הדלק על התוצאות. ברבעון השלישי של 2024 עלו המחיר והכמות ב־14.2% וב־5.4%, אף שהכמות בתשעת החודשים עדיין ירדה ב־4%. התוצאות הרבעוניות החזקות ביטלו את שתי ההתרעות.',
 'ב־2022 עלה הרווח התפעולי ב־8.37 מיליון דולר ושיעורו ירד ב־1.33 נקודות אחוז. ב־2025 תמך הביקוש בעלייה של 11.7% בכמות ושל 5.6% במחיר. שיעור הרווח עלה ב־3.03 נקודות אחוז.',
 'יש לעקוב אחר הוצאות דלק לטונה ואחר הביקוש בכל שוק יעד. המניה עלתה ב־14.6% נטו בהשוואה הראשונה וירדה ב־18.8% בשנייה. בשתיהן התשואה הייתה בכיוון ההפוך לשינוי ברווחיות.'
],filings('0000082020',2021)+filings('0000082020',2024))
add('Diodes · IPG Photonics',[
 'A sector code concealed a supply dependency',
 'On 03/11/2021 both companies in US industry 3674 disclosed higher Q3 margins. IPG described reliance on internal sole sources across several countries, including Russia.',
 'In 2022 IPG took a $74.1m Russia-related inventory charge and lost 13.33 points of operating margin. Even reversing that charge leaves a decline. Diodes raised gross margin to 41.3% and gained 5.12 operating points.',
 'Check which parts can be replaced, in what time and at what cost. The later sanctions were unknown. Both shares fell, by 43.4% and 29.3% net respectively.'
],[
 'סיווג ענפי משותף הסתיר תלות באספקה',
 'ב־03/11/2021 דיווחו שתי החברות המסווגות בענף 3674 בארה״ב על עלייה בשיעור הרווח ברבעון השלישי. איי־פי־ג׳י תיארה תלות במקורות ייצור פנימיים יחידים בכמה מדינות ובהן רוסיה.',
 'ב־2022 רשמה איי־פי־ג׳י הוצאות הקשורות למלאי ברוסיה בסך 74.1 מיליון דולר. שיעור הרווח התפעולי ירד ב־13.33 נקודות אחוז. גם ביטול ההוצאה לא היה מונע שחיקה. דיודות העלתה את שיעור הרווח הגולמי ל־41.3% ואת שיעור הרווח התפעולי ב־5.12 נקודות אחוז.',
 'יש לבדוק אילו חלקים ניתנים להחלפה, תוך כמה זמן ובאיזו עלות. הסנקציות שהוטלו בהמשך טרם היו ידועות. שתי המניות ירדו, ב־43.4% וב־29.3% נטו בהתאמה.'
],filings('0000029002',2021,'Diodes · ')+filings('0001111928',2021,'IPG · '))
Path('cards.json').write_text(json.dumps(cards,ensure_ascii=False,indent=2)+'\n')
