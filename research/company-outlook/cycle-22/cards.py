from labels import *
from disclosure import *
def fmt(n,k=2,s=''):
 if n in ('',None):return '—'
 return f'{float(n):,.{k}f}'+s
def day(iso):
 return '/'.join(iso.split('-')[::-1])if iso else '—'
def mm(x):return fmt(float(x)/1000000,3)if x else '—'
def bilingual(a,b):return[a,b]
def make(en,he,body,hbody,links=()):return dict(en=[en,body],he=[he,hbody],links=links)
def industries(k,m):
 if m=='CN':
  names={'01':'Agriculture|חקלאות','06':'Coal|פחם','07':'Oil and gas|נפט וגז','08':'Ferrous ore|מחצבי ברזל','09':'Nonferrous ore|מחצבים אחרים','15':'Beverages|משקאות','26':'Chemicals|כימיקלים','27':'Medicine|תרופות','28':'Fibres|סיבים','29':'Plastics and rubber|פלסטיק וגומי','30':'Mineral products|מוצרים מינרליים','31':'Ferrous metals|מתכות ברזליות','32':'Other metals|מתכות אחרות','34':'Equipment|מיכון','35':'Special equipment|ציוד ייעודי','36':'Vehicles|רכב','37':'Transport equipment|ציוד תחבורה','38':'Electrical equipment|ציוד חשמל','39':'Electronics|אלקטרוניקה','44':'Power and heat|חשמל וחימום','48':'Civil works|תשתיות','50':'Construction|בנייה','51':'Wholesale|סיטונאות','52':'Retail|קמעונאות','61':'Lodging|מלונאות','65':'Software|תוכנה'}
  words=names.get(k,'Unclassified|ללא סיווג').split('|')
  return [t+' · '+(k or '—')for t in words]
 g=int(k[:2])
 name='Mining and energy|כרייה ואנרגיה'if g<=14 else 'Infrastructure|תשתיות'if g<=17 else 'Beverages|משקאות'if g==20 else 'Paper|נייר'if g==26 else 'Pharma|תרופות'if k=='2834'else 'Chemical products|מוצרים כימיים'if g==28 else 'Industrial|תעשייה'if g<=35 else 'Electronics|אלקטרוניקה'if g==36 else 'Auto parts|חלקי רכב'if g==37 else 'Devices|מכשור'if g<=38 else 'Leisure|פנאי'if g==39 else 'Transport|תחבורה'if g<=47 else 'Media|תקשורת'if g==48 else 'Utilities and waste|תשתיות ופסולת'if g==49 else 'Trade and services|מסחר ושירותים'if g<70 else 'Software and services|תוכנה ושירותים'if g==73 else 'Healthcare|בריאות'if g==80 else 'Services|שירותים'
 return [x+' · '+k for x in name.split('|')]
def cases():
 records=read('investigations.csv');locations=read('pressure_location.csv');ledger=read('ledger.csv')
 cn_prices={(r['id'],r['year']):r for r in read('money/shanghai/windows.csv')}
 cn_later={(r['id'],r['year']):r for r in read('money/shanghai/delayed.csv')}
 sources={(r['code'],r['year']):r for r in read('industry.csv')}
 orig={(r['code'],r['year']):r for y in ('2015','2019')for r in read('products'+y+'.csv')}
 codes={(r['id'],r['year']):r['name']for r in ledger}
 for r,a,u in zip(ledger,records,locations,strict=True):
  assert r['id']==a['id']and r['year']==a['year']
  ref=r['id'],r['year'];us=r['sample']=='US'
  money='USD'if us else 'CNY'
  f=r['initial_flag']
  tags=[t for t,x in [('false',f=='fp'),('miss',f=='severe_miss'),('disagree',r['disagree']=='1'),('switch',r['economic_switch']=='1'),('apparent',r['apparent']=='1'),('repeated',int(r['run_length']or 0)>=2)]if x]
  title=r['name']+' · '+r['id']+ (' · '+a['ticker'] if a.get('ticker')else'')
  links=[]
  for k,lab in [('annual',['Prior FY','דוח שנתי קודם']),('q1',['Q1','רבעון ראשון']),('q2',['Q2 / H1','רבעון שני או מחצית']),('q3',['Q3','רבעון שלישי']),('next1',['Later Q1','רבעון ראשון בהמשך']),('outcome',['Annual result','תוצאה שנתית']),('second',['Second year','שנה שנייה'])]:
   url=r.get(k+'_url')or r.get(k)
   if url and url.startswith('https://'):links.append([lab,url])
  if a.get('note_url') and a['note_url']!=r['q3_url']:links.append([['Disclosure','דיווח'],a['note_url']])
  if not us:links.append(['CSRC',sources[ref]['url']])
  if not us and cn_prices[ref].get('source'):links.append([['Trading history','היסטוריית מסחר'],cn_prices[ref]['source']])
  item=dict(name=title,industry=industries(r['sector'],r['sample']),flags=tags,date=day(r['decision']),market=r['sample'],links=links)
  for j,l in enumerate(['en','he']):
   def t(x,y):return[x,y][j]
   def v(k):return {'1':t('warn','התרעה'),'0':t('quiet','ללא התרעה'),'':'—'}[r[k]]
   def pct(k):return fmt(r[k],2,'%')
   h=L[f][j]+' · '+L[r['light']or'?'][j]
   if r['severe']=='1':h+=t(' · profit to loss',' · מעבר מרווח להפסד')
   z=[]
   if a.get(l):z.append(a[l])
   z.append(t('Published ','פרסום ')+day(r['q3_date'])+' · '+t('Q3 sales ','מכירות ברבעון השלישי ')+pct('q3_sales')+t(' YoY. Margin changes in pp, Q1 / Q2 / Q3 / nine months ',' לעומת אשתקד. שינוי בשיעור הרווח בנקודות אחוז ברבעונים הראשון, השני והשלישי ובתשעה חודשים ')+ ' / '.join(fmt(r[k+'_pp'])for k in ['q1','q2','q3','nine'])+'.')
   z.append(t('Q3 sales / operating profit / gross profit, millions ','מכירות, רווח תפעולי ורווח גולמי ברבעון השלישי, במיליונים ')+money+' · '+' / '.join(mm(r['raw_'+k])for k in ['sales','op','gross'])+'. '+t('Uniform price cut to zero profit ','ירידת מחיר אחידה עד לאיזון ')+fmt(a['price_hit'],2,'%')+t(', or increase in all operating costs ',', או עלייה בכלל עלויות התפעול ')+fmt(a['cost_hit'],2,'%')+'.')
   if u['gross_bridge']!='unknown':
    z.append(t('Q3 profit bridge in millions. Sales at prior gross rate, rate effect, remaining lines, total change ','התאמת רווח רבעונית במיליונים. מכירות בשיעור רווח גולמי קודם, השפעת השיעור, יתר הסעיפים, שינוי כולל ')+ ' / '.join(mm(u[k])for k in ['gross_sales_scale','gross_rate','other_income_expense','change_op'])+'.')
   if r['product']:
    z.append(M[r['product']][j]+' · '+t('Product median vs industry, pp ','חציון המוצר מול הענף בנקודות אחוז ')+fmt(r['c_margin_product'])+' / '+fmt(r['peer_pp'])+'. '+t('Comparison firms ','חברות להשוואה ')+(', '.join(codes.get((i,ref[1]),i)for i in r['product_ids'].split())or '—')+'.')
   else:z.append(t('Industry margin change, pp ','שינוי בשיעור הרווח בענף בנקודות אחוז ')+fmt(r['peer_pp'])+t('. Product match unavailable.','. אין התאמת מוצר מבוססת.'))
   if r.get('receipts'):z.append(t('9M goods and service receipts, prior → current, CNY millions ','תקבולים ממכירות ושירותים בתשעה חודשים, קודם ונוכחי במיליוני יואן ')+mm(r['prev_receipts'])+' → '+mm(r['receipts'])+'.')
   if a.get('fcf'):z.append(t('Nine months of operating cash less equipment, USD millions ','תזרים תפעולי בניכוי ציוד בתשעה חודשים, במיליוני דולר ')+mm(a['fcf'])+'.')
   z.append(' · '.join(N[k][j]+' '+v(k) for k in ['base','memory','pressure','exchange','product_rule','earned']+([]if us else['collected'])))
   z.append(t('Later Q1 ','רבעון ראשון בהמשך ')+day(r['next1_date'])+t(' · margin change, pp ',' · שינוי בשיעור הרווח בנקודות אחוז ')+fmt(r['q1_next_pp'])+' · '+t('Base after Q1 recovery test ','הבסיס אחרי מבחן התאוששות ')+v('release')+'. '+(t('Apparent recovery only.','התאוששות לכאורה בלבד.')if r['apparent']=='1'else t('Escalation proxy.','אומדן החמרה.')if r['pressure_up']=='1'else''))
   if a['comparison_less_trailing_pp']:z.append(t('Change from September trailing year to December base, then through target, pp ','שינוי מהשנה שהסתיימה בספטמבר לבסיס בדצמבר, ואחר כך לשנת היעד, בנקודות אחוז ')+fmt(a['comparison_less_trailing_pp'])+' / '+fmt(r['delta'])+'.')
   if not us and a['category']=='ungraded':
    z.append(t('The first annual filing could not be graded under the fixed text or business scope checks.','הדוח השנתי הראשון לא עמד בדרישות החילוץ או ההיקף העסקי שנקבעו מראש.'))
   if r['actual']:
    z.append(t('Annual filing ','דיווח שנתי ')+day(r['published'])+' · '+money+t(' millions. Sales ',' במיליונים. מכירות ')+mm(r['prev_sales'])+' → '+mm(r['sales'])+t(', operating profit ',', רווח תפעולי ')+mm(r['prev_op'])+' → '+mm(r['op'])+t(', margin change in pp ',', שינוי בשיעור הרווח בנקודות אחוז ')+fmt(r['delta'])+t('. Profit over the event boundary ','. עודף רווח ביחס לסף ההרעה ')+mm(a['clearance'])+'.')
   else:z.append(t('No verified annual margin comparison.','אין השוואה שנתית מאומתת של שיעור הרווח.'))
   if a.get('hold'):z.append(day(a['entry'])+' – '+day(a['exit'])+t(' · Net USD return, share vs SPY ',' · תשואה נטו בדולרים, המניה מול קרן SPY ')+fmt(a['hold'],2,'%')+' / '+fmt(a['spy'],2,'%')+'. '+t('Q1 entry ','כניסה ברבעון הראשון ')+fmt(a['late'],2,'%')+'.')
   if not us:
    c=cn_prices[ref];d=cn_later.get(ref,{})
    if c['net'] and r['pressure']:z.append(day(c['entry'])+' – '+day(c['exit'])+t(' · Net CNY return, share vs 510300 ',' · תשואה נטו ביואן, מניה מול קרן 510300 ')+fmt(c['net'],2,'%')+' / '+fmt(c['passive'],2,'%')+'. '+t('Q1 entry ','כניסה אחרי רבעון ראשון ')+fmt(d.get('stock'),2,'%')+'.')
    else:z.append(t('No eligible initial investment comparison.','אין השוואת השקעה התחלתית כשירה.'))
   if a.get('different_target_severe')=='1':z.append(t('A different, later annual target turned serious. No change to this grade.','בשנת היעד הבאה חלה הרעה חמורה. התוצאה כאן אינה משתנה.'))
   item[l]=[h,'\n'.join(z)]
  yield item
