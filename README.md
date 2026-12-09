# Marketing channel ROI

Separate, aggregate-only dashboard: https://aims-product.github.io/marketing-roi-dashboard/

Channel comparison and goals: https://aims-product.github.io/marketing-roi-dashboard/trends.html

The Trends view defaults to October versus November, pairing each channel's booked/shown/closed counts, adjacent unit costs, revenue, cost and contracted ROI. Select month-over-month or exact Friday–Thursday week-over-week periods. Partial periods show results without improvement percentages. Comparison CSV retains both periods and changes.

January 2027 booked-call goals are in `config/goals.json`: minimum/stretch monthly totals395/830 and supplied weekly totals91/192. February onward grows 1% compounded per month from the January baseline. Historical 2026 goal percentages remain blank. Other channels have one shared target, never a repeated target for each member channel. The preview shows future targets without invented actuals. Monthly/weekly reporting views continue refreshing daily in the cloud.

Click the arrow beside a channel in Report or Trends to expand its UTM breakdown. Webinar groups by UTM content; other channels group by UTM campaign. Scoped booked calls and independently verified closes/revenue are shown. Shown calls, costs and ROI remain at channel level until a scoped UTM split is verified. Child details never add to channel totals or goal progress.

The existing MTD and rep dashboards are read-only sources. This repository does not deploy over either one.

## Refresh

Read `AGENTS.md` and `docs/reporting-contract.md`. Use the connected Supabase reporting project to supply actual daily Google/Meta spend in ignored `.local/spend.json`, shaped as `{ "retrieved_at": "ISO timestamp", "daily": [{ "day": "YYYY-MM-DD", "channel": "Google Ads", "spend": "123.45" }] }`. Channels are Google Ads, Internal Webinar, Meta Ads. Reconcile Google campaign costs with raw campaign costMicros; check Meta campaign/day duplicates before exporting. Do not fill missing days with zero.

```
python3 tools/refresh.py --read --max-writes 0 --env-file '/Users/jessmayo/AIMS Projects/Content Planning/.env' --spend-input .local/spend.json --months 2026-10 2026-11
python3 -m unittest discover -s tests
node --test tests/format.test.mjs
```

The refresh verifies public MTD releases and reads Close without writing to source systems. Private responses remain under ignored `.local/`. Only aggregate `site/data/dashboard.json` is published. If a source read or validation fails, the previous published data is retained.

Edit dated fees and confirmations in `config/costs.json`, then rerun the refresh. Monthly overrides are keyed by YYYY-MM and raw channel name. Unknown costs remain pending. Monthly fees are full month; Friday–Thursday weekly fees accrue per calendar day.

Review git status and the staged diff before committing. Push main to deploy this site's own GitHub Pages workflow. GitHub Actions also refreshes the data daily at 09:30 Eastern and on the first of each month at 09:45 Eastern, independently of any Mac. Friday–Thursday weeks and calendar months remain separate report views; daily refresh does not change their boundaries. Use the workflow's Run workflow button for an immediate refresh. Scheduled runs may start a little later if GitHub is busy.

October 2026 is included from the historical MTD archive. It predates shared release manifests, so `config/legacy-archives.json` pins its verified Git commit, SHA-256 and rule version. Its historical call attribution stays explicit; period wins are independently checked using the same Lane 2 and WeScale exclusions. October costs confirmed by Jess: webinar agency $0 (in-house), website $0, YouTube $5,000, other organic channels $0. These dated overrides preserve November onward fees. The hosted spend reader covers October 1, 2026 onward.

The workflow reads `CLOSE_API_KEY` and `ROI_SPEND_TOKEN` from encrypted repository secrets. `tools/cloud_refresh.py` obtains verified daily aggregate spend from the isolated `marketing-roi-spend` Supabase function, then runs the existing GET-only collector. The function checks its own high-entropy bearer token against a SHA-256 verifier, reads only the three reporting tables, and returns only day/channel/spend plus verification results. It never returns campaign records or database credentials. The database service credential remains inside Supabase; GitHub has only the aggregate-read token. No RLS policy, table or existing MTD deployment is changed.

The function source is under `supabase/functions/marketing-roi-spend/`. It is deployed separately from the Pages workflow; edits to that source require an explicit function deployment. To rotate its aggregate-read token, generate a new random token privately, replace the SHA-256 verifier in the function, deploy it, and replace the GitHub secret. Never commit the actual token. Failed reads or checks prevent report commit and deployment, retaining the last valid published data. GitHub automatically disables schedules after 60 days without repository activity; normal successful report commits maintain activity.

For local review, serve `site/` with Python's HTTP server. No package installation or build step is required.
