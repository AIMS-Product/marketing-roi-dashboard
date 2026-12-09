import copy,json,unittest
from pathlib import Path
from tools import source,utms
from tools.refresh import validate_public

class UTMs(unittest.TestCase):
 def test_scoped_bookings_exclude_lane2(self):
  rules={'candidate_policy':{'social_dm_setter':'Pearl'}}
  data={'totals':{'marketing':2,'social_dms':1},'channels':[{'channel':'Google Ads','marketing':2,'social_dms':1,'setters':[], 'drilldowns':[{'value':'a','marketing':2,'lane2':7},{'value':'b','social_dms':1,'lane2':5}]}]}
  r=source.call_rows(data,rules)[0]
  self.assertEqual(sum(x['booked'] for x in r['utm_breakdown']),3)
  self.assertEqual(r['utm_field'],'utm_campaign')
 def test_merge_keeps_sales_from_older_bookings(self):
  rows=utms.combine([{'value':'a','booked':2}],[{'value':'b','closed':1,'revenue':5997}])
  self.assertEqual(sum(r['booked'] for r in rows),2)
  self.assertEqual(sum(r['closed'] for r in rows),1)
  self.assertEqual(next(r for r in rows if r['value']=='b')['booked'],0)
 def test_private_values_redacted_and_campaign_ids_preserved(self):
  for value in ['person@example.com','person%40example.com','lead_ABC123','api_key=secret-value','+1 (312) 555-0100']:
   self.assertEqual(utms.label(value),'Redacted UTM value')
  self.assertEqual(utms.label('23805931083'),'23805931083')
  self.assertEqual(utms.label('@utm_campaign'),'@utm_campaign')
 def test_public_utm_totals_and_scenarios_reconcile(self):
  d=json.loads((Path(__file__).resolve().parents[1]/'site/data/dashboard.json').read_text());validate_public(d)
  for p in d['periods']:
   a=p['scenarios']['with_agency']['rows'];b=p['scenarios']['without_webinar_agency']['rows']
   for x,y in zip(a,b):
    self.assertEqual(x.get('utm_breakdown'),y.get('utm_breakdown'))
  broken=copy.deepcopy(d);r=next(r for r in broken['periods'][0]['scenarios']['with_agency']['rows'] if r.get('utm_breakdown'));r['utm_breakdown'][0]['booked']+=1
  with self.assertRaisesRegex(ValueError,'UTM total mismatch'):validate_public(broken)
 def test_unverified_show_or_cost_not_in_utm_rows(self):
  r=utms.combine([{'value':'a','booked':1,'shown':10,'cost':200}])[0]
  self.assertNotIn('shown',r);self.assertNotIn('cost',r);self.assertNotIn('roi',r)

if __name__=='__main__':unittest.main()
