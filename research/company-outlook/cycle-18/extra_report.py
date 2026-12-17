# Additional tables stay separate from the main study
from datetime import datetime
def todate(x):return datetime.strptime(x,'%d/%m/%Y').date().isoformat()
def code(x):return {'q3':'q3own','nine':'nineown','trailing':'early','flat':'never','m9':'nineown','old_fy':'annual'}.get(x,x)
names.update(price=L('Price reset','עדכון מחיר'),volume=L('Volume at fixed cost','כמות בעלות קבועה'),volume_zero_profit=L('Volume at zero added profit','כמות ללא תוספת רווח'),price_yoy=L('Lower unit price','ירידה במחיר ליחידה'),volume_yoy=L('Fewer units','ירידה בכמות'),reported=L('Reported backlog','צבר מדווח'),firm=L('Firm orders','הזמנות מחייבות'))
ix=len(g)
isr=read('finance/reset_metrics.csv')
g.append(dict(horizon='future',title=L('Israel · ZIM and ICL','ישראל · צים ואיי־סי־אל'),note=L('Two selected exporters, four years. Price and volume scenarios hold other sales fixed. The volume assumption can reverse which declines get caught. No historical peer calls.','שתי יצואניות שנבחרו וארבע שנים. בתרחישי מחיר וכמות יתר המכירות קבועות. הנחות העלות משנות אילו ירידות מזוהות. אין תחזיות עמיתים היסטוריות.'),total=8,rows=[dict(id=code(r['method']),name=names[code(r['method'])],issued=8,severe=int(r['missed_switches']),**{k:int(r[k.upper()]) for k in ['tp','fp','fn','tn']}) for r in isr]))
src={r['id']:r for r in read('finance/sources.csv')}
for r in read('finance/resets.csv'):
    if r['method']!='price':continue
    w=next(z for z in read('finance/warnings.csv') if z['issuer']==r['issuer'] and z['year']==r['year'])
    cases.append(dict(group=ix,name=r['issuer'],industry=L('Shipping','ספנות') if r['issuer']=='ZIM' else L('Minerals','מחצבים'),date=r['cut'],delta=num(r['actual_margin']),actual=bit(r['decline']),severe=bit(r['profit_to_loss']),lead=int(r['days_from_cut']),calls={code(m['method']):bit(w[m['method']]) for m in isr},events=[dict(date=src[s]['published'],url=src[s]['url'],text=label) for s,label in [(w['annualID'],L('Previous full year','השנה הקודמת')),(w['q'],L('Third quarter and physical volumes','רבעון שלישי וכמויות פיזיות')),(r['outcome'],L('Full-year outcome','תוצאה שנתית'))]]))
for m,en,he,c,d in [('price','What if the Q3 unit price replaced the nine-month average? Reprice exposed sales only.','מה יקרה אם מחיר הרבעון השלישי יחליף את ממוצע תשעת החודשים במכירות החשופות בלבד?','Mix, freight rates and contracts can reset again.','התמהיל, תעריפי ההובלה והחוזים עשויים להשתנות שוב.'),('volume','Use three times Q3 units in place of nine-month units at unchanged total costs.','מחליפים את כמות תשעת החודשים בפי שלושה מכמות הרבעון האחרון ללא שינוי בעלות הכוללת.','Variable costs can adjust.','עלויות משתנות עשויות להתאים את עצמן.'),('volume_zero_profit','Use the same volume shift with no incremental operating profit.','אותו שינוי בכמות ללא תוספת לרווח התפעולי.','A changing denominator alone shifts margin.','שינוי במכנה לבדו מזיז את שיעור הרווח.'),('price_yoy','Falling Q3 price versus last year can lower contribution.','ירידה במחיר מול הרבעון המקביל עלולה לשחוק תרומה.','Costs may fall faster.','העלויות עשויות לרדת מהר יותר.'),('volume_yoy','Lower Q3 physical volume can hurt utilization.','ירידה בכמות מול הרבעון המקביל יכולה לפגוע בניצולת.','Closing an unprofitable line can help.','סגירת קו מפסיד יכולה להועיל.')]:
    factors.append(dict(name=names[m],category=L('Israeli drivers','גורמים בישראל'),when=L('Q3 release before 12 December.','פרסום הרבעון השלישי לפני 12 בדצמבר.'),why=L(en,he),false=L(c,d),method=m,group=ix))
# External sample. Wilson intervals only for the broad contractor screen.
originals={r['id']:r for d in ['input','output'] for r in read('qa/'+d+'_sources.csv')}
entities={r['id']:r for r in read('qa/sample.csv')}
for yr,ks,title,note in [('2010',['reported','q3','m9','old_fy','always','never'],L('Independent check · contractors','בדיקה עצמאית · קבלנים'),L('One year, four grades, one decline. Reported books include internal or segment work. No comparable pair of firm external orders. Wilson intervals assume independence. NCC withdrawn.','שנה אחת, ארבע תוצאות וירידה אחת. הצבר המדווח כולל פעילות פנימית או מגזרית. אין זוג בר השוואה של הזמנות חיצוניות מחייבות. טווחי וילסון מניחים עצמאות. חברת NCC הוצאה מהבדיקה.')),('2008',['reported','always','never'],L('Independent check · wind','בדיקה עצמאית · רוח'),L('Broad orders only. One matched pair of firm order balances at Vestas, none at Nordex. Gamesa withheld after a reporting change.','צבר רחב בלבד. רק בווסטאס נמצא זוג יתרות הזמנות מחייבות. בנורדקס לא נמצא זוג מתאים. גמסה לא הוערכה עקב שינוי בדיווח.'))]:
    ix=len(g)
    records=[r for r in read('qa/graded.csv') if r['cutoff'].endswith(yr)]
    rates=[r for r in read('qa/rates.csv') if r['cutoff'].endswith(yr) and r['indicator'] in ks]
    out=[]
    for m in ks:
        r=next(x for x in rates if x['indicator']==m)
        v=dict(id=code(m),name=names[code(m)] if m!='old_fy' else L('Annual, historical basis','שנתי לפי הבסיס המקורי'),issued=int(r['issued']),severe=0,**{k:int(r[k.upper()]) for k in ['tp','fp','fn','tn']})
        if yr=='2010':v.update(lo=100*float(r['low']),hi=100*float(r['high']))
        out.append(v)
    g.append(dict(horizon='future',title=title,total=len(records),note=note,rows=out))
    for r in records:
        co=entities[r['id']]
        annual=next(x for x in read('qa/annual.csv') if x['id']==r['id'])
        seq=[]
        if co['use']=='1':
            for s,t in [(co['sources'].split()[0],L('Interim evidence','דוח ביניים')),(annual['release'],L('Later accounts','דוחות מאוחרים'))]:
                src=originals[s];seq.append(dict(date=todate(src['document_date']),url=src['url'],text=t))
        cs=dict(group=ix,name=co['issuer'],date=todate(r['cutoff']),delta=num(r['reported_pp']) if r['event'] else None,actual=bit(r['event']),severe=bit(r['crossing']),calls={code(k):bit(r[k]) for k in ks},events=seq)
        if r['days'] and r['event']:cs['lead']=int(r['days'])
        cases.append(cs)
# Prior frozen probes, without treating them as new trials
old={r['method']:r for r in read('../cycle-17/controls.csv') if r['sample']=='simple' and r['reference']=='q3own'}
for f in json.loads(Path('../cycle-17/factors.json').read_text()):
    if f['id'] not in old:continue
    r=old[f['id']]
    n,x,y,z,w=[r[k] for k in ['n','newly_caught','lost_detections','new_alarms','removed_alarms']]
    factors.append(dict(name=L(*f['name']),category=L('Cycle 17 · archive','סבב 17 · ארכיון'),why=L(*f['formula']),when=L('Published by 12 December, original comparison.','פורסם עד 12 בדצמבר, השוואה מקורית.'),false=L(*f['caution']),test=L(f'{n} grades vs original Q3. Detections +{x} / −{y}, false alarms +{z} / −{w}.',f'{n} תוצאות מול הרבעון המקורי. נוספו {x} זיהויים ואבדו {y}. נוספו {z} התרעות שווא והוסרו {w}.') if int(n) else L('No matched outcomes.','אין תוצאות מותאמות.')))
ix=len(g)
names.update(q_rev=L('Adverse Q3 revisions','עדכונים שליליים ברבעון השלישי'),m_rev=L('Adverse nine-month revisions','עדכונים שליליים בתשעה חודשים'),claims_rise=L('More recognized claims','גידול בתביעות שהוכרו'))
g.append(dict(horizon='future',title=L('MYR · project revisions','MYR · עדכון אומדני פרויקטים'),total=5,note=L('Selected after seeing the outcomes. Only one contractor. Change orders still being negotiated are included in recognized claims.','נבחר לאחר בחינת התוצאות. קבלן אחד בלבד. הסכומים כוללים שינויי הזמנה שעדיין במחלוקת.'),rows=[row(r) for r in read('project_metrics.csv')]))
for r in read('project.csv'):
    cases.append(dict(group=ix,name='MYR Group',date=r['year']+'-12-12',lead=int(r['lead']),actual=bit(r['actual']),delta=num(r['delta']),severe=bit(r['severe']),calls={m['id']:bit(r[m['id']]) for m in g[ix]['rows']},events=[dict(date=r['filed'],url=r['url'],text=L('Operating profit impact of revisions over nine months, USD millions · '+r['op_revision_9m'],'השפעת עדכוני האומדן על הרווח התפעולי בתשעה חודשים במיליוני דולר · '+r['op_revision_9m'])),dict(date=r['published'],url=r['outcome'],text=L('Annual outcome','תוצאה שנתית'))]))
for m in ['q_rev','m_rev','claims_rise']:
    factors.append(dict(name=names[m],category=L('Construction','בנייה'),group=ix,method=m,why=L('Higher costs to finish or disputed work can reduce expected profit on fixed prices.','התייקרות השלמת העבודה או מחלוקת על אישורה עלולות לשחוק את הרווח בחוזה במחיר קבוע.'),when=L('Q3 notes. Compare claims with prior September. Test negative revision impacts independently.','ביאורי הרבעון השלישי. תביעות מול ספטמבר קודם. השפעה שלילית של עדכון אומדנים נבדקת בנפרד.'),false=L('A revision may absorb the remaining loss. A claim can be collected.','ייתכן שכל ההפסד כבר הוכר או שהתביעה תשולם.')))
