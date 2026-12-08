import json,unittest
import hashlib
from unittest.mock import patch
from pathlib import Path
from tools import costs,source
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
 def test_pre_confirmation_fees_unknown_not_zero(self):
  p={**self.month,'start':'2026-10-01','cost_end_exclusive':'2026-11-01'}
  unconfirmed={**self.ledger,'monthly_overrides':{}}
  for channel in ['Website','YouTube','Internal Webinar']:
   r=costs.expense(channel,p,unconfirmed,{})
   self.assertIsNone(r['cost']);self.assertIsNone(r['fee'])
 def test_october_confirmed_exceptions(self):
  p={**self.month,'start':'2026-10-01','cost_end_exclusive':'2026-11-01'}
  self.assertEqual(costs.expense('Website',p,self.ledger,{})['cost'],0)
  self.assertEqual(costs.expense('YouTube',p,self.ledger,{})['cost'],5000)
  self.assertEqual(costs.expense('Instagram',p,self.ledger,{})['cost'],0)
  for agency in [True,False]:self.assertEqual(costs.expense('Internal Webinar',p,self.ledger,{},agency)['fee'],0)
 def test_october_agency_scenarios_identical(self):
  d=json.loads((ROOT/'site/data/dashboard.json').read_text())
  p=next(x for x in d['periods'] if x['id']=='month:2026-10')
  a=p['scenarios']['with_agency']['totals'];b=p['scenarios']['without_webinar_agency']['totals']
  self.assertEqual(a,b);self.assertEqual(a['fee'],5000)
  self.assertEqual(a['cost'],56898.81);self.assertEqual(a['booked'],223);self.assertEqual(a['shown'],117)
 def test_historical_webinar_ads_only_does_not_require_agency_fee(self):
  p={'start':'2026-10-01','cost_end_exclusive':'2026-10-02','kind':'week'}
  r=costs.expense('Internal Webinar',p,self.ledger,{('2026-10-01','Internal Webinar'):'50'},False)
  self.assertEqual(r['cost'],50);self.assertEqual(r['fee'],0)
 def test_verified_legacy_archive(self):
  archive={'view':{'month':'2026-10'},'rules_version':'historical','source_cutoff':'2026-11-01T00:00:00-07:00'}
  raw=json.dumps(archive).encode();pins={'2026-10':{'commit':'a'*40,'sha256':hashlib.sha256(raw).hexdigest(),'rules_version':'historical'}}
  with patch.object(source,'public_json',return_value=archive),patch.object(source,'public_bytes',return_value=raw),patch.object(Path,'read_text',return_value=json.dumps(pins)):
   result,receipt=source.month_source('2026-10',{'view':{'month':'2026-12'}},{})
   self.assertEqual(result,archive);self.assertEqual(receipt['checksum'],pins['2026-10']['sha256'])
   self.assertIn('a'*40,receipt['data_url'])
 def test_unverified_legacy_archive_rejected(self):
  with patch.object(source,'public_json',return_value={'view':{'month':'2026-09'}}):
   with self.assertRaisesRegex(ValueError,'no verified publication'):
    source.month_source('2026-09',{'view':{'month':'2026-12'}},{})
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
