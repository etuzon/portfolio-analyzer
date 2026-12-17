import csv,json
from pathlib import Path
sources=dict(x.split() for x in Path('sources.txt').read_text().splitlines())
sources.update({x['id']:x['url'] for x in csv.DictReader(open('web_sources.csv'))})
cards=[]
def add(name,e,h,links):
    fields=['title','clue','outcome','decision']
    def link(k,en,he):
        k,_,p=k.partition('.')
        return {"url":sources[k]+("#page="+p if p else ''),"en":en,"he":he}
    cards.append(dict(name=name,en=dict(zip(fields,e)),he=dict(zip(fields,h)),sources=[link(*v)for v in links]))
add("Camtek",[
"Rising sales did not protect the margin",
"On 17/11/2022, third-quarter sales were up 16%. Operating margin fell 3.33 points after two improving quarters.",
"2023 margin fell 4.65 points. The gross margin decline cost $9.47m at actual sales. Higher material costs and fewer units mattered. Sales growth resumed in 2024 after the FRT acquisition.",
"Keep the alert. Check production cost and sales volume, including the acquired company on both sides."],[
"צמיחה במכירות לא הגנה על הרווחיות",
"ב־17/11/2022 דיווחה קמטק על צמיחה של 16% במכירות ברבעון השלישי. שיעור הרווח התפעולי ירד ב־3.33 נקודות אחוז אחרי שני רבעוני שיפור.",
"ב־2023 ירד שיעור הרווח התפעולי ב־4.65 נקודות אחוז. לפי המכירות בפועל, השחיקה בשיעור הרווח הגולמי עלתה 9.47 מיליון דולר. החומרים התייקרו ונמכרו פחות יחידות. ב־2024 התחדשה הצמיחה אחרי רכישת FRT.",
"כדאי להמשיך לבדוק את ההתרעה. יש להשוות עלות ייצור וכמות מכירות תוך הכללת החברה שנרכשה בשתי התקופות."],[('C3i.5','Third quarter','רבעון שלישי'),('CA.35','Costs','עלויות'),('CA.108','Combined results','תוצאות משולבות'),('CB.37','Recovery','התאוששות')])
add("Nova",[
"A similar warning with a smaller loss of margin",
"Operating margin fell 1.74 points in the second quarter and 4.46 in the third. On 03/11/2022 the company expected $142m to $152m of fourth-quarter sales.",
"Sales reached $151.24m that quarter. In 2023, gross profit on products fell $31.69m. Services added $7.90m and expenses fell $6.13m. Operating margin still fell 0.73 points.",
"Track service economics separately. A good quarterly sales estimate gave poor guidance for the next year."],[
"התרעה דומה עם שחיקה קטנה יותר",
"שיעור הרווח התפעולי ירד ב־1.74 נקודות אחוז ברבעון השני וב־4.46 בשלישי. ב־03/11/2022 צפתה נובה מכירות של 142 עד 152 מיליון דולר ברבעון הרביעי.",
"המכירות ברבעון הגיעו ל־151.24 מיליון דולר. ב־2023 ירד הרווח הגולמי ממוצרים ב־31.69 מיליון דולר. השירותים הוסיפו 7.90 מיליון והוצאות התפעול ירדו ב־6.13 מיליון. שיעור הרווח התפעולי בכל זאת ירד ב־0.73 נקודות אחוז.",
"יש לבחון את הרווחיות מהשירות בנפרד. התחזית הרבעונית הייתה טובה, אך הטעתה כשהשלכנו אותה על השנה הבאה."],[('N3','Guidance','תחזית'),('N4','Fourth quarter','רבעון רביעי'),('NA.121','Consolidated results','תוצאות מאוחדות'),('NB.55','Recovery','התאוששות')])
add("Kornit Digital",[
"Faster payment and higher credit exposure",
"On 05/07/2022 Kornit disclosed customer delays. The latest sales guidance excluded warrants. Customer spending could vest the warrants without guaranteeing new product orders.",
"2023 operating margin fell 14.09 points. In 2024 collection days fell from 155 to 116 but the credit allowance rose from $5.23m to $9.24m. The operating loss was still $37.32m.",
"Match invoices to cash. Include $10.75m of leased equipment production in 2024 investment. The receivables release supplied $28.17m of $33.59m left after capital spending."],[
"קיצור ימי הגבייה לצד גידול בהפרשה",
"ב־05/07/2022 דיווחה קורנית על עיכובים אצל לקוחות. תחזית המכירות לא כללה את השפעת כתבי האופציה. תשלומי הלקוח יכלו להביא להבשלת כתבי אופציה בלי להבטיח הזמנות למוצרים חדשים.",
"ב־2023 ירד שיעור הרווח התפעולי ב־14.09 נקודות אחוז. ב־2024 ירדו ימי הגבייה מ־155 ל־116 אך ההפרשה להפסדי אשראי עלתה מ־5.23 ל־9.24 מיליון דולר. עדיין נרשם הפסד תפעולי של 37.32 מיליון דולר.",
"כדאי להתאים את התשלומים לחשבוניות. יש לכלול השקעה של 10.75 מיליון דולר בייצור ציוד להשכרה. הירידה בחובות לקוחות תרמה 28.17 מיליון דולר מתוך 33.59 מיליון שנשארו אחרי ההשקעה."],[('Kpre','Customer delays','עיכובי לקוחות'),('K2021','Purchase terms','תנאי רכישה'),('K9','Cash breakdown','פירוט התזרים'),('K2024','Annual accounts','דוחות שנתיים')])
add("Bazan",[
"Hedge settlements offset a falling refining spread",
"By 13/11/2022, nine-month operating margin had fallen 0.70 points. A third-quarter hedge gain of $79m in reported results contrasted with a $107m settlement loss in adjusted results.",
"In 2023, the reference spread fell from $19.2 to $12.9 a barrel. The hedge cost fell $5 a barrel. Adjusted refining margin rose $1 and group operating margin rose 1.40 points. In 2024 it fell 3.92 points.",
"Keep the 2023 warning as a false alarm. Separate derivative marks, settlement, crude mix and utilization. Recheck liquidity after collateral."],[
"הירידה בעלות הגידור קיזזה שחיקה במרווח הזיקוק",
"ב־13/11/2022 כבר נרשמה ירידה של 0.70 נקודות אחוז בשיעור הרווח התפעולי בתשעה חודשים. ברבעון השלישי נרשם רווח גידור של 79 מיליון דולר בדוח, לעומת הפסד של 107 מיליון דולר ממימוש בחישוב המנוטרל.",
"ב־2023 ירד מרווח הייחוס מ־19.2 ל־12.9 דולר לחבית. עלות הגידור ירדה בחמישה דולרים לחבית. מרווח הזיקוק המנוטרל עלה בדולר ושיעור הרווח התפעולי של הקבוצה עלה ב־1.40 נקודות אחוז. ב־2024 הוא ירד ב־3.92 נקודות אחוז.",
"ההתרעה על 2023 נשארת התרעת שווא. יש להבחין בין שערוך למימוש ולבדוק תמהיל נפט, ניצולת ונזילות אחרי הפקדת ביטחונות."],[('B3.16','Hedges','גידור'),('B3.37','Collateral','ביטחונות'),('B8i.65','Spreads in 2023','מרווחים ב־2023'),('B9.64','Spreads in 2024','מרווחים ב־2024')])
add("M. Dias Branco",[
"More gross profit per kilogram, less in total",
"On 06/11/2020, third-quarter operating margin was up 4.71 points. Removing disclosed nonrecurring operating effects in both years leaves about 0.96 points of improvement.",
"2021 average prices rose 25.8% while volume fell 14.3%. Gross profit per kilogram rose from R$1.20 to R$1.29 but total gross profit fell R$179m. Operating margin fell 4.77 points.",
"Withdrawing this warning lost a detection. Test how much volume disappears at higher prices and separate government support from customer payments."],[
"הרווח הגולמי לקילוגרם עלה אך הרווח הכולל ירד",
"ב־06/11/2020 נרשם שיפור של 4.71 נקודות אחוז בשיעור הרווח התפעולי ברבעון השלישי. בניכוי ההשפעות התפעוליות החד־פעמיות בשתי השנים נשאר שיפור של כ־0.96 נקודות אחוז.",
"ב־2021 המחיר הממוצע עלה ב־25.8% והכמות ירדה ב־14.3%. הרווח הגולמי לקילוגרם עלה מ־1.20 ל־1.29 ריאל ברזילאי, אך הרווח הגולמי הכולל ירד ב־179 מיליון ריאל. שיעור הרווח התפעולי ירד ב־4.77 נקודות אחוז.",
"ביטול ההתרעה גרם להחמצת ההידרדרות. יש לבדוק כמה מכירות אובדות כשמעלים מחיר ולהפריד בין תמיכה ממשלתית לתשלומי לקוחות."],[('M0.7','Early disclosure','גילוי מוקדם'),('M1.15','Price and volume','מחיר וכמות'),('M1.33','Profit','רווח')])
Path('cards.json').write_text(json.dumps(cards,ensure_ascii=False,indent=2)+'\n')
