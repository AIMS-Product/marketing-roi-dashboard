# Marketing channel ROI

Separate, aggregate-only dashboard: https://aims-product.github.io/marketing-roi-dashboard/

The existing MTD and rep dashboards are read-only sources. This repository does not deploy over either one.

## Refresh

Read `AGENTS.md` and `docs/reporting-contract.md`. Use the connected Supabase reporting project to supply actual daily Google/Meta spend in ignored `.local/spend.json`, shaped as `{ "retrieved_at": "ISO timestamp", "daily": [{ "day": "YYYY-MM-DD", "channel": "Google Ads", "spend": "123.45" }] }`. Channels are Google Ads, Internal Webinar, Meta Ads. Reconcile Google campaign costs with raw campaign costMicros; check Meta campaign/day duplicates before exporting. Do not fill missing days with zero.

```
python3 tools/refresh.py --read --max-writes 0 --env-file '/Users/jessmayo/AIMS Projects/Content Planning/.env' --spend-input .local/spend.json --months 2026-11
python3 -m unittest discover -s tests
node --test tests/format.test.mjs
```

The refresh verifies public MTD releases and reads Close without writing to source systems. Private responses remain under ignored `.local/`. Only aggregate `site/data/dashboard.json` is published. If a source read or validation fails, the previous published data is retained.

Edit dated fees and confirmations in `config/costs.json`, then rerun the refresh. Monthly overrides are keyed by YYYY-MM and raw channel name. Unknown costs remain pending. Monthly fees are full month; Friday–Thursday weekly fees accrue per calendar day.

Review git status and the staged diff before committing. Push main to deploy this site's own GitHub Pages workflow. No source credentials are required by GitHub Actions. Codex's attached weekly and monthly automations perform the authenticated refresh locally; the desktop must be available for those runs.

For local review, serve `site/` with Python's HTTP server. No package installation or build step is required.
