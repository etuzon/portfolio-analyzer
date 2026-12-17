"""Arithmetic regressions, run in this directory. Does not replace independent QA."""
import unittest
from market import read, key
from statistics import mean
from decimal import Decimal as D
class Checks(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.p=read('positions.csv')
  cls.o=[r for r in cls.p if r['coverage']=='original']
 def test_positions(self):
  self.assertEqual((len(set(map(key,self.p))),len(self.o)),(781,576))
  old={key(x):x for x in read('../../cycle-21/returns.csv')}
  for x in self.p:
   self.assertTrue(x['decision']<x['entry']<x['exit'])
   if x['late']:
    self.assertTrue(x['next1_date']<x['wait']<=x['exit'])
    self.assertAlmostEqual((1+float(x['sell'])/100)*(1+float(x['late'])/100)*1.001/.999,1+float(x['hold'])/100)
   if x['coverage']=='original':
    for k,m in [('hold','net'),('hold_50','stress'),('late','later')]:
     if old[key(x)][m]:self.assertAlmostEqual(float(x[k]),float(old[key(x)][m]))
     else:self.assertEqual(x[k],'')
   if x['coverage']=='missing':self.assertEqual(x['hold'],'')
 def test_mergers(self):
  rec={r['ticker']:r for r in read('recovered.csv')if r['merger']}
  self.assertEqual(len(rec),5)
  quote=next(r for r in read('prices.csv')if r['ticker']=='SNPS'and r['date']=='2025-12-31')
  self.assertAlmostEqual(float(rec['ANSS']['terminal']),199.91+.3399*float(quote['close']))
  self.assertAlmostEqual(float(rec['CTXS']['net']),100*(104*.999/(81.99*1.001)-1))
  self.assertLess(max(abs(float(r['difference']))for r in read('passive.csv')if r['difference']),.02)
 def test_scores(self):
  for r in read('methods.csv'):
   if r['panel']!='original':continue
   m=r['method'].rstrip('*')
   a=[z for z in self.o if z[m]in ('0','1')]
   self.assertEqual(len(a),int(r['n']))
   if not a:continue
   for act in ['cash','equity']:
    vals=[D(z['hold'])if z[m]=='0'else D('0')if act=='cash'else D(z['spy'])for z in a]
    self.assertAlmostEqual(float(mean(vals)),float(r[act]))
  pair=[r for r in self.o if r['actual']]
  self.assertEqual(len(pair),555)
  self.assertEqual(sum((float(r['hold'])<float(r['spy']))==(r['actual']=='1')for r in pair),303)
  self.assertEqual(sum(r['pressure_apparent']=='1'and r['severe']=='1'and float(r['late'])<0 for r in self.o),5)
if __name__=='__main__':unittest.main()
