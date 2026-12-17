"""Discovery only. Isolate the exact locations of profit and cash pressure without estimating demand."""
from methods import *
from collections import Counter
def bridge(r,doc):
 vals=[number(r['raw_'+k]) for k in ['sales','prev_sales','op','prev_op','gross','prev_gross']]
 s,t,o,p,g,h=vals
 a=dict(sample=r['sample'],id=r['id'],year=r['year'],filed=r['q3_date'],url=r['q3_url'],unit='CNY'if doc else 'USD',page=doc.get('pl_page'),cash_page=doc.get('cf_page'),note_line=doc.get('receipts_line'),gross_bridge='unknown',gross_sales_scale=None,gross_rate=None,other_income_expense=None,change_op=None,cash_gap=None,change_receipts=None,change_sales=None,cash_sales='unknown')
 if None not in vals and min(s,t)>0:
  scale=(s-t)*h/t;rate=g-s*h/t;other=o-g-(p-h)
  assert abs(sum((scale,rate,other))-(o-p))<D('1e-9')
  how='both'if g<h and other<0 else 'gross'if g<h else 'other'if other<0 else 'neither'
  a.update(gross_bridge=how,gross_sales_scale=scale,gross_rate=rate,other_income_expense=other,change_op=o-p)
 if doc:
  v=[number(doc.get(k)) for k in 'nine_sales nine_prev_sales receipts prev_receipts'.split()]
  if None not in v:
   x,y,c,d=v
   a.update(cash_gap=(c-d)-(x-y),change_receipts=c-d,change_sales=x-y,cash_sales=('both_down'if x<y else 'cash_down')if c<d else('sales_down'if x<y else 'neither'))
 return a
def note(r,a):
 signals={
 'gross':['Gross profit fell while the remaining lines improved or held. Check delivered units, price resets and input spreads.','הרווח הגולמי ירד ויתר הסעיפים השתפרו או נשארו יציבים. יש לבדוק כמות שסופקה, עדכון מחירים ומרווח מול תשומות.'],
 'both':['Both gross profit and the remaining lines worsened. Separate product economics from finance, investment and exceptional charges.','הרווח הגולמי ויתר הסעיפים הורעו. יש להפריד את רווחיות המוצר ממימון, השקעות וחיובים חריגים.'],
 'other':['Gross profit held or rose but the remaining lines weakened. Check fixed costs, financing, investment income and impairment.','הרווח הגולמי נשמר או עלה אך יתר הסעיפים נחלשו. יש לבדוק עלויות קבועות, מימון, הכנסות מהשקעות וירידת ערך.'],
 'neither':['Neither component fell in money terms. Check revenue mix, segment weakness and whether the original pressure was confined to peers or earlier periods.','שני הרכיבים לא ירדו במונחים כספיים. יש לבדוק תמהיל הכנסות, חולשה מגזרית ולחץ שמקורו במתחרות או בתקופות קודמות.'],
 'unknown':['Gross and other effects cannot be separated from this extraction. Read the consolidated statement before drawing a conclusion.','אין אפשרות להפריד בין הרווח הגולמי ליתר הסעיפים בחילוץ זה. יש לעיין בדוח המאוחד לפני הסקת מסקנה.']}
 rec={'cash_down':['Receipts fell despite stable or higher sales. Trace actual remittances and advances.','התקבולים ירדו אף שהמכירות נשמרו או עלו. יש להתחקות אחר הגבייה והמקדמות.'],'sales_down':['Sales fell while receipts held or rose. Test collection of older sales against new orders.','המכירות ירדו והתקבולים נשמרו או עלו. יש להבחין בין גביית חובות ישנים להזמנות חדשות.'],'both_down':['Both sales and receipts fell. Check orders separately from settlement.','המכירות והתקבולים ירדו. יש לבדוק הזמנות בנפרד מפירעון.'],'neither':['Receipts and sales did not fall. Verify margins and payer identity.','המכירות והתקבולים לא ירדו. יש לבדוק רווחיות וזהות המשלם.'],'unknown':['Cash comparison missing.','השוואת תקבולים חסרה.']}
 words=[' '.join(u[i]for u in [['Accounting screen only. Cause and duration unresolved.','בדיקה חשבונאית בלבד. הסיבה ומשך החולשה לא הוכחו.'],signals[a['gross_bridge']],rec[a['cash_sales']]])for i in [0,1]]
 return dict(en=words[0],he=words[1],mechanism='accounting location only',lines=a['note_line'],source_note=a['url'],note_url=(a['url']+'#page='+a['page']) if a['page']else None)
def run():
 rows=read('ledger.csv')
 docs={(r['code'],r['year']):r for y in ['2015','2019']for r in read('facts'+y+'.csv')if r['period']=='q3'}
 out=[bridge(r,docs.get((r['id'],r['year']),{}))for r in rows]
 save('pressure_location.csv',out)
 b=[]
 for smp in ['US','CN']:
  for col in ['gross_bridge','cash_sales']:
   if col=='cash_sales' and smp=='US':continue
   for val in sorted({r[col]for r in out if r['sample']==smp}):
    z=[t for r,t in zip(out,rows,strict=True)if smp==r['sample'] and r[col]==val and t['pressure']=='1']
    b.append(dict(sample=smp,field=col,location=val,alerts=len(z),declines=sum(r['actual']=='1'for r in z),false=sum(r['actual']=='0'for r in z),unknown=sum(not r['actual']for r in z),severe=sum(r['severe']=='1'for r in z)))
 save('locations.csv',b)
if __name__=='__main__':run()
