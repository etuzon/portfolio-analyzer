"""Run locally. Uses only the transcribed inputs in this directory."""
import csv,hashlib,json
from pathlib import Path
from fractions import Fraction as R
from datetime import date

D=Path(__file__).resolve().parent
def read(f):
    with (D/f).open() as file:
        return list(csv.DictReader(file))
def write(f,header,rows):
    with (D/f).open('w') as file:
        writer=csv.writer(file)
        writer.writerow(header.split())
        writer.writerows(rows)
for line in (D/'lock.sha256').read_text().splitlines():
    digest,file=line.split()
    assert hashlib.sha256((D/file).read_bytes()).hexdigest()==digest
def fmt(x): return round(float(x),6)
ops=[]
for r in read('statements.csv'):
    a,b,c,d=[R(r[k]) for k in ('earlier_sales','earlier_op','later_sales','later_op')]
    change=d/c-b/a
    ops.append([r['issuer'],r['period'],fmt(b/a*100),fmt(d/c*100),fmt(change*100),int(change<R(-1,200)),int(b>0>d and change<R(-1,200))])
write('operations.csv','issuer period earlier_pct later_pct change_pp decline serious',ops)
bars={(r['share'],r['bar']):r for r in read('prices.csv')}
symbols={'m':'MTRN','t':'MORE.S9','p':'POOL','k':'KMDA','s':'SPY'}
ret=[]
for r in read('actions.csv'):
    name=r['share']
    under,code=name
    scale=100 if code in 'mt' else 1
    divs=[p for p in read('cash.csv') if p['share']==code and p['ex']>r['start']]
    assert r['ex_like_jumps'].split()==[p['ex'] for p in divs]
    for when in ['early','late']:
        row=bars[name,when]
        assert bars[under+under,when]['date']==row['date']
        exitrow=bars[name,'exit']
        start=R(row['open'])/scale
        end=R(exitrow['close'])/scale
        div=sum(R(p['USD']) for p in divs if row['date']<p['ex']<=exitrow['date'])
        pending=sum(R(p['USD']) for p in divs if row['date']<p['ex']<=exitrow['date']<p['paid'])
        def pnl(bp):
            fee=R(bp,10000)
            return 100*((end*(1-fee)+div)/(start*(1+fee))-1)
        ret.append([symbols[under],symbols[code],when,date.fromisoformat(row['date']).strftime('%d/%m/%Y'),'ILS' if scale==100 else 'USD',*[fmt(x) for x in (start,end,div,pending,pnl(0),pnl(10),pnl(50))]])
write('returns.csv','case asset entry date currency open exit gross_dividend of_which_receivable gross_pct net10_pct net50_pct',ret)
m0=200/1.821
lines=[
    ("MTRN_backlog_growth_pct",100*(122686/96246-1)),
    ("MTRN_Q1_private_GP_change_pct",100*(60069/92324-1)),
    ("MTRN_Q1_26_no_short_debt_ILS_m",123.393-87.594),
    ("MTRN_Q1_26_cash_with_20pct_receipts_delay_ILS_m",123.393-87.594-.2*231.271),
    ("Lee_run_rate_saving_USD_m",449.6*.04),
    ("Lee_start_shares_pct",100*6.263/(6.263+16)),
    ("KMDA_interest_excluded_cash_USD_m",25.490-9.846-.972-5.889-1.921),
('residential_GP_loss_share_pct',199851/209865*100),
('residential_GP_sales_effect_ILS_m',(966.205-1178.027)*430.453/1178.027),
('residential_GP_rate_effect_ILS_m',230.602-966.205*430.453/1178.027),
('customer_decline_2024_pct',100*(217.558/358.141-1)),
('customer_decline_2025_pct',100*(176.189/217.558-1)),
('customer_share_of_sales_drop_2025_pct',100*(217.558-176.189)/(1626.453-1405.646)),
('MTRN_2024_post_investment_ILS_m',129.538-43.237-49.908-28.837),
('MTRN_2025_post_investment_ILS_m',293.331-22.691-32.925-35.311),
('MTRN_2025_ex_flows_ILS_m',293.331-22.691-32.925-35.311-284.244),
('MTRN_private_price_rise_pct',100*132.832/966.205),
('MTRN_private_restored_GP_rate_pct',100*(230.602+132.832)/966.205),
('MTRN_private_at_old_GP_rate_ILS_m',-132.832+966.205*430.453/1178.027-230.602),
('MTRN_first_issue_m',m0),
('MTRN_options_m',50/2.276+100/2.732),
('MTRN_existing_after_full_pct',100*m0/(2*m0+50/2.276+100/2.732)),
('MTRN_nominal_room_ILS_m',109.087+22.015+215),
('MTRN_min_renewal_ILS_m',533.173-109.087-22.015-215),
('POOL_margin_change_without_tax_pp',100*(580204/5289396-((617204-12600)/5310953))),
('KMDA_2024_cash_after_claims_USD_m',47.594-10.74-1.251-12.667),
('KMDA_2025_cash_after_claims_USD_m',25.490-9.846-.972-5.889),
('KMDA_2025_after_distribution_USD_m',25.490-9.846-.972-5.889-11.534),
('KMDA_placement_mark_gain_pct',100*((7.06+.2)/4.75-1)),
('KMDA_placement_mark_gain_USD_m',(7.06+.2-4.75)*12.631579),
('Lee_interest_at_closing_balance_USD_m',576*.09),
('HK_proposed_min_interest_USD_m',8.25*.07)]
assert round(3.206+.317-2.084-.239,3)==1.200
assert round(374.912-40.917-277.497-139.007-50.323,3)==-132.832
assert round(230.602+55.926+88.384,3)==374.912
assert round(430.453+56.645+97.679,3)==584.777
write('checks.csv','measure value',[(key,fmt(value)) for key,value in lines])
if (D/'cards.json').exists():
    cards=json.loads((D/'cards.json').read_text())
    assert all(len(i['en'])==len(i['he'])==2 and all(url.startswith('https://') for label,url in i['links']) for i in cards)
