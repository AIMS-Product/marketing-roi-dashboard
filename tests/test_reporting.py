import json,unittest
from pathlib import Path
from tools import costs
from tools.refresh import validate_public,spend_index

ROOT=Path(__file__).resolve().parents[1]
class Reporting(unittest.TestCase):
 def setUp(self):
  self.ledger=json.loads((ROOT/'config/costs.json').read_text())
  self.month={'start':'2026-11-01','cost_end_exclusive':'2026-12-01','kind':'month'}
 def test_monthly_fee(self):
  self.assertEqual(costs.expense('Website',self.month,self.ledger,{})['cost'],600)
 def test_cross_month_daily_fee(self):
  p={'start':'2026-11-27','cost_end_exclusive':'2026-12-04','kind':'week'}
  self.assertEqual(costs.expense('Website',p,self.ledger,{})['cost'],round(600*4/30+600*3/31,2))
 def test_missing_ads_not_zero(self):
  self.assertIsNone(costs.expense('Google Ads',self.month,self.ledger,{})['cost'])
 def test_zero_not_carried(self):
  self.assertEqual(costs.expense('Instagram',self.month,self.ledger,{})['cost'],0)
  p={**self.month,'start':'2026-12-01','cost_end_exclusive':'2027-01-01'}
  self.assertIsNone(costs.expense('Instagram',p,self.ledger,{})['cost'])
 def test_undefined_metrics(self):
  self.assertIsNone(costs.unit(100,0))
  self.assertEqual(costs.unit(0,2),0)
 def test_duplicate_spend(self):
  r={'day':'2026-11-01','channel':'Google Ads','spend':1}
  with self.assertRaises(ValueError):spend_index({'daily':[r,r]})
 def test_approved_baseline_and_public_safety(self):
  d=json.loads((ROOT/'site/data/dashboard.json').read_text());validate_public(d)
  p=next(x for x in d['periods'] if x['id']=='month:2026-11')
  a=p['scenarios']['with_agency']['totals'];b=p['scenarios']['without_webinar_agency']['totals']
  self.assertEqual([a[k] for k in ['booked','shown','closed','revenue','cost','roi']],[152,71,11,82174,38752.72,112.0])
  self.assertEqual(b['cost'],31252.72)
  self.assertEqual(b['roi'],162.9)
  for k in ['booked','shown','closed','revenue']:self.assertEqual(a[k],b[k])
 def test_empty_scenario(self):
  result=costs.scenario([],self.month,self.ledger,{},True)
  self.assertEqual(result['totals']['fee'],13100)
  self.assertIsNone(result['totals']['cost'])
  self.assertEqual(len(result['rows']),5)
if __name__=='__main__':unittest.main()
