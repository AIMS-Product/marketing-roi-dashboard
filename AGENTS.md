# Marketing ROI Dashboard

This repository is a separate, aggregate-only companion to the existing MTD dashboard.
Never change or publish to `mtd-funnel-dashboard`, `rep-dashboard`, or their deployment settings.

## Reporting contract

- Use published MTD activity, not a cohort of leads created in the reporting month.
- Include Marketing and Social DM activity. Exclude Lane 2 bookings, shows, wins and revenue.
- Exclude WeScale sales by pipeline. Opportunity ownership is never an exclusion or proof of who closed a sale.
- Booked uses meeting creation; shown uses native Completed calls occurring in the period; won uses native date_won. These populations are independent.
- Weekly windows are Friday through Thursday in America/Los_Angeles; monthly windows are calendar months in the same timezone.
- Actual cash and cash ROI remain unknown unless verified. Revenue here is contracted opportunity value.
- Costs and zero costs must be dated and confirmed. Never turn missing data into zero. Weekly fixed fees accrue by covered calendar day; monthly reports include the monthly fee.
- Preserve the November 2026 approved baseline and source receipts when refreshing later periods.
- January 2027 booked-call goals live in `config/goals.json`, increasing 1% per month from February. Do not apply them to October, November or December 2026. Other channels share one combined target. Preserve the screenshot's independently rounded weekly targets and total.
- Trends compare selected period activity, not lead cohorts. Partial periods do not receive improvement percentages. ROI changes use percentage points; zero baselines and unknown costs never yield infinite growth.

## Privacy and publication

- `site/` contains public aggregates only. Never put names, emails, CRM IDs, raw API results, credentials, or private source evidence there.
- Private inputs, API responses and audits belong in ignored `.local/` only. Read credentials from environment or an explicitly supplied ignored `.env` file. Never print them.
- The page is GitHub Pages. CI deploys only `site/` from this repository.
- Inspect `git status` and the staged diff before each commit. Do not commit `.local/`, `.env`, or private exports.
- No dependency installation is needed. Python standard library and native browser JavaScript are sufficient.

## Refresh

Read README.md and docs/reporting-contract.md before changing formulas or filters.
Run `python3 -m unittest discover -s tests` and `node --test tests/*.test.mjs` before publishing.
Recurring runs update only this repository. Keep source/cost gaps visible and publish valid counts even when a cost needs confirmation.
