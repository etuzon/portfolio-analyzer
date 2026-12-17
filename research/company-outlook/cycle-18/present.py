from study import *
import json
def L(e,h):return dict(en=e,he=h)
def link(e,h,url):return [L(e,h),url]
def num(x):return float(x) if x!='' else None
def bit(x):return bool(int(x)) if x!='' else None
def block(e,h,a,b,**kw):return dict(title=L(e,h),body=L(a,b),**kw)
g=[];cases=[];factors=[]
names={r['id']:L(*r['name']) for r in json.loads(Path('../cycle-17/factors.json').read_text())}
names.update(early=L('Cycle 17','סבב 17'),q3own=L('Latest quarter','הרבעון האחרון'),annual=L('Last annual change','השינוי השנתי האחרון'),frequency=L('Historical majority by Q3','רוב היסטורי לפי רבעון שלישי'),nineown=L('Nine months','תשעה חודשים'),v6=L('v6 negative call','תחזית שלילית v6'),v7=L('v7 negative call','תחזית שלילית v7'),never=L('Never warn','ללא התרעות'),always=L('Always warn','התרעה תמיד'))
for line in Path('indicators.txt').read_text().splitlines():
    k,e,h,re,rh,ce,ch=line.split('|');names[k]=L(e,h)
    when=L('Original Q3 filing. Compare the same nine months.','בדוח הרבעון השלישי המקורי מול תשעת החודשים המקבילים.')
    if k in 'balance remaining asset assetcur unbilled obligation cost'.split():when=L('September balance sheets, one year apart.','מאזני ספטמבר בהפרש שנה.')
    if k=='opening':when=L('Last two annual reports before the decision.','שני הדוחות השנתיים שקדמו להחלטה.')
    factors.append(dict(name=names[k],category=L('Contract tests','בדיקות חוזים'),why=L(re,rh),when=when,false=L(ce,ch),method=k))
rows=read('ledger.csv')
dates={r['url']:r['filed'] for r in read('inputs.csv')}
notes={r['url']:r for r in read('notes.csv')}
metrics=read('matched.csv')
def row(r):
    return dict(id=r['method'],name=names[r['method']],**{x:int(r[x]) for x in 'tp fp fn tn severe issued'.split()},**{k:float(r[k]) for k in ['lo','hi'] if r[k]})
def group(h,k,title,note,extra=None):
    x=[v for v in metrics if v['panel']==k and v['horizon']==h] if not extra else extra
    base=[r for r in rows if r['horizon']==h]
    a=sample(base,[v['method'] for v in x])
    if extra:a=[r for r in a if notes[r['url']]['scope'] in ('opening','limited')]
    index=len(g)
    g.append(dict(horizon=h,title=title,total=len(base),rows=list(map(row,x)),note=note))
    for r in a:
        ev=[]
        def event(url,txt,date=None):
            dt=date or dates.get(url)
            if dt and url:ev.append(dict(date=dt,text=txt,url=url))
        event(r['base_url'],L('Prior annual accounts','דוחות שנתיים קודמים'))
        event(r['prev_url'],L('Previous September','ספטמבר הקודם'))
        info=L('Latest quarterly accounts','הדוח הרבעוני האחרון')
        if r['url'] in notes:
            n=notes[r['url']]
            v=list(f"{int(n[f])/1e6:,.3f}".rstrip('0').rstrip('.') for f in ('convert','prior'))
            qualifier={'movement':('Total movement only','תנועה כוללת בלבד'),'limited':('Limited scope','כיסוי חלקי'),'runoff':('Quarry rights','זכויות במחצבות'),'opening':('Opening cohort','יתרת הפתיחה')}[n['scope']]
            info=L(f'Tagged revenue from contract liabilities, USD millions over nine months. Current {v[0]}, prior {v[1]}. {qualifier[0]}',f'הכנסה מתויגת מהתחייבויות חוזיות בתשעה חודשים במיליוני דולר. נוכחי {v[0]}, קודם {v[1]}. {qualifier[1]}')
        event(r['url'],info)
        event(r['outcome'],L('Outcome filing','הדוח לקביעת התוצאה'),r['published'])
        c=dict(group=index,name=r['name'],date=r['year']+'-12-12',industry='SIC '+r['sector'],delta=num(r['delta']),actual=bit(r['actual']),severe=bit(r['severe']),calls={v['method']:bit(r[v['method']]) for v in x},events=sorted(ev,key=lambda u:u['date']))
        if r['lead']:c['lead']=int(r['lead'])
        cases.append(c)
    return index
meta=L('Only decisions with every listed call enter each comparison. Missing outcomes stay open. Severe misses cross from profit to loss during a qualifying decline. Descriptive 95% ranges resample linked groups and years.','רק החלטות עם כל התחזיות המוצגות נכללות בהשוואה. תוצאות חסרות נותרו פתוחות. החמצה חמורה היא מעבר מרווח להפסד עם ירידה מעבר לסף. טווחי 95% מבוססים על דגימה חוזרת של קבוצות קשורות ושנים.')
def more(e,h):return L(e+' '+meta['en'],h+' '+meta['he'])
group('future','stream',L('Next full year · contract revenue tag','השנה המלאה הבאה · תיוג הכנסות חוזיות'),more('87 of 781 had usable tags. 72 had every benchmark and 69 had outcomes. Some tags capture new work too.','ב־87 מתוך 781 היו נתונים מתאימים. ב־72 היו כל תחזיות ההשוואה וב־69 גם תוצאה. חלק מהנתונים כוללים גם עבודה חדשה.'))
group('future','stream',L('Next year · explicit opening disclosure','השנה הבאה · גילוי מפורש על יתרת הפתיחה'),more('Separate note check after grading. Require explicit attribution to opening liabilities, even for a limited product.','בדיקה נפרדת לאחר מדידת התוצאות. נדרש ייחוס מפורש ליתרת הפתיחה, גם אם מדובר במוצר מוגבל.'),[r for r in read('note_metrics.csv') if r['scope']=='explicit' and r['method']!='fraction'])
group('future','base',L('Cycle 17 · wider comparison','סבב 17 · מדגם רחב'),more('Same operating target with printed pipeline totals. The new warning cannot cover this whole panel.','אותו יעד תפעולי עם סך ההכנסות של חברות הצינורות. ההתרעה החדשה אינה מכסה את כל המדגם.'))
for h,e,b in [('q1','First future quarter · January–March','הרבעון העתידי הראשון · ינואר–מרץ'),('current','Current year · nine months known','השנה הנוכחית · תשעה חודשים ידועים'),('long','Second full year vs first','השנה המלאה השנייה מול הראשונה')]:
    group(h,'stream',L(e,b),more('Separate experiment. Use the same opening warning without refitting.','ניסוי נפרד. אותה התרעה על יתרות הפתיחה ללא כיול מחדש.'))
for f in factors:
    k=f['method']
    idx=0 if k=='stream' else group('future',k,L('Next year · '+names[k]['en'],'השנה הבאה · '+names[k]['he']),meta)
    n=sum(g[idx]['rows'][0][k] for k in ['tp','fp','fn','tn'])
    f.update(group=idx,test=L(f'{sum(r[k]!="" and r["horizon"]=="future" for r in rows)} calls before controls. {n} matched grades. Exploratory.',f'{sum(r[k]!="" and r["horizon"]=="future" for r in rows)} תחזיות לפני התאמה. {n} תוצאות מותאמות. בדיקה ראשונית.'))
if Path('extra_report.py').exists():exec(Path('extra_report.py').read_text())
summary=[L('The contract warning missed 16 of 21 declines. Its higher accuracy than the latest quarter came from fewer false alarms. No method proved 75% reliability.','התרעת החוזים החמיצה 16 מ־21 ירידות. יתרון הדיוק מול הרבעון האחרון נבע מפחות התרעות שווא. שום שיטה לא הוכיחה אמינות של 75%.'),L('Read the delivery and cost clauses. A falling amount recognized from opening liabilities caught only four declines on the 59 cases with explicit opening disclosures. The latest quarter caught twelve. Each was right 33 times.','חשוב לקרוא את תנאי האספקה והעלות. ירידה בהכנסה מיתרות פתיחה זיהתה רק ארבע ירידות ב־59 מקרים עם גילוי מפורש. הרבעון האחרון זיהה שתים עשרה. כל שיטה צדקה 33 פעמים.'),L('Use disclosures to question the budget, cash needs and valuation. A warning alone gives no estimate of avoided investment losses.','היעזרו בדיווחים לבדיקת התקציב, צורכי המזומן והשווי. התרעה לבדה אינה אומדן להפסד השקעה שנמנע.')]
data=dict(date='2026-12-15',groups=g,cases=cases,factors=factors,summary=summary,methods=[],quality=[],growth=[],stories=[],recommendations=[],files=[])
if Path('editorial.py').exists():exec(Path('editorial.py').read_text())
for q,group in enumerate(g):
    for m in group['rows']:
        scored=[r for r in cases if r['group']==q and r['actual'] is not None and r['calls'][m['id']] is not None]
        for k,p,y in [('tp',1,1),('fp',1,0),('fn',0,1),('tn',0,0)]:
            assert sum(r['calls'][m['id']]==p and r['actual']==y for r in scored)==m[k],(q,m)
Path('report/data.js').write_text('window.STUDY='+json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).replace('<','\\u003c')+';\n')
print(len(g),len(cases),len(factors))
