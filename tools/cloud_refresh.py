"""Cloud runner: authenticated aggregate spend GET, then existing verified refresh."""
import datetime as dt
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parents[1]
URL='https://aacisvhkmsaabqdvdmmf.supabase.co/functions/v1/marketing-roi-spend'

def main():
    now=dt.datetime.now(ZoneInfo('America/Los_Angeles'))
    token=os.environ.get('ROI_SPEND_TOKEN')
    if not token or not os.environ.get('CLOSE_API_KEY'):
        raise SystemExit('Required reporting credentials are missing')
    req=urllib.request.Request(URL+'?start=2026-10-01&end='+now.date().isoformat(),headers={'Authorization':'Bearer '+token},method='GET')
    try:
        with urllib.request.urlopen(req,timeout=120) as response: spend=json.load(response)
    except urllib.error.HTTPError as e:
        raise SystemExit('Spend endpoint failed: HTTP '+str(e.code)) from None
    if spend.get('validation')!={'google_micros_agrees':True,'meta_duplicate_campaign_days':0}:
        raise SystemExit('Spend source validation failed')
    path=ROOT/'.local/spend.json';path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(spend))
    months=sorted({'2026-10','2026-11',now.strftime('%Y-%m'),(now.replace(day=1)-dt.timedelta(days=1)).strftime('%Y-%m')})
    subprocess.run([sys.executable,str(ROOT/'tools/refresh.py'),'--read','--max-writes','0','--spend-input',str(path),'--months',*months],cwd=ROOT,check=True)

if __name__=='__main__':main()
