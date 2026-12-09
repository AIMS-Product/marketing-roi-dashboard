# Reporting contract

The November 2026 baseline approved by Jess contains 152 booked, 71 shown, 11 won opportunities and $82,174 contracted revenue. It includes Marketing plus Social DM and excludes Lane 2 and WeScale sales. It is an MTD activity view, not a cohort of leads first created in November.

## Source and dates

Read the public MTD shared-release pointer, immutable manifest and mtd.json. Verify release identity, rule version, roster provenance and SHA-256. Archived months are resolved to their immutable release, not substituted with the live month. Friday-Thursday weeks come only from exact Friday-start published weekly views. Do not transform Monday weeks or add partial weekly totals together.

October 2026 predates the shared publication format. Read its verified Git-pinned archive using `config/legacy-archives.json`; check SHA-256, period and historical rule version. No arbitrary unsigned archive fallback is allowed. October retains the MTD archive's 223 Marketing plus Social DM bookings and 117 shows; native period wins are independently filtered. October's historical Monday-based weekly archives are not presented as Friday–Thursday weeks.

The public source's call counts and source cutoff remain explicit. A historical month whose last source cutoff precedes month-end is a snapshot, not a claim of later full-day coverage. Period wins are checked independently against Close by date_won. A period close can originate from an earlier booking. The page must never imply a booking-to-close cohort conversion rate.

All reporting windows use America/Los_Angeles, retaining the MTD convention. Recurring refresh jobs are scheduled in America/New_York.

## Filters

Calls retain the published Marketing and Social DM counts. Native Completed occurring-call counts retain those same groups, including rows with shows but zero new bookings. Lane 2 is excluded throughout.

Sales are independently read from Close. Exclude the WeScale pipeline by business scope. Exclude Lane 2 setter attribution using the current canonical title registry plus published Lane 2 setter rows. Retain inbound/DM attribution; an unfamiliar named setter needs positive booking evidence or remains pending. A reschedule inside an existing Marketing episode does not automatically turn the sale into Lane 2.

Do not filter revenue using opportunity owner, creator, importer or rep-dashboard owner exclusions. In December 2026, two real partner records were created by a non-sales importer; the correct reason to exclude them from this report is their WeScale pipeline, not who owns them.

No PII, CRM object IDs or source notes may enter the public data. Keep private reads and row-level audits under `.local/`.

## Costs

Daily Google and Meta spend is supplied from the website's verified reporting tables. Google maps to Google Ads. Meta campaigns assigned to Webinar map to Internal Webinar; other Meta campaigns map to Meta Ads. Do not charge the same spend to both. Group campaign/day charges and investigate duplicate renamed campaign rows before summing. Missing days remain missing.

October 2026 exceptions confirmed by Jess on December 8: webinar produced in-house with $0 agency fee; website $0; YouTube $5,000; all other organic channels $0. Actual ads remain separately verified. Both webinar fee scenarios are identical for October. These dated overrides do not alter November onward costs.

Confirmed recurring monthly costs from November 2026: webinar agency $7,500; website agency $600; YouTube monthly cost $5,000. November Instagram and the other listed channels have a user-confirmed $0 expense. Those November-only zero confirmations are dated in the ledger. Later unknown costs stay pending rather than becoming zero.

Monthly reports include the full fixed monthly fee, including in a current month-to-date view. Weekly fees are prorated per covered calendar day using each day's month length. Cross-month weeks use the correct daily rate for each month. Google/Meta ad costs always use actual dated spend, not a monthly average.

The webinar agency switch changes only that fee and the resulting costs/ROI. It never changes calls, sales or revenue. It never adds a second webinar channel or charges the fee twice.

ROI is `(contracted revenue - included cost) / included cost`. It is not realized cash or profit ROI. A positive cost and zero revenue gives -100%; zero cost gives undefined ROI. A zero stage count gives undefined unit cost, even if cost is also zero. Confirmed zero cost with a positive stage count gives $0 per result. Unknown-source calls have no allocated channel cost.

## Trends and goals, December 8

Jess supplied January targets and clarified they apply moving forward from January 2027, growing 1% each month. Use the unrounded January baseline times `1.01 ** elapsed_months`, with February as the first increase. The `config/goals.json` plan is included in each public refresh. Do not backfill historical targets into October, November or December 2026. Goal progress is actual booked calls divided by the full selected period target; it is not elapsed-time pacing. Future goal previews have blank actuals and progress, not zero.

Instagram, Webinar, YouTube and Google have individual targets. Website, LinkedIn, X, Anthony channels, newsletter and podcast channels share one combined Other target. Listed aliases map native source names; channels outside this mapping have no individual target. All-marketing actuals include all marketing bookings, including unassigned-source channels. The total target is the supplied all-marketing target. January weekly row targets sum differently from the supplied weekly total because each was rounded independently; preserve the supplied rows and total rather than silently changing them. Weekly growth uses the month of the Friday start.

The separate Trends page compares paired values by native channel. Higher booked/shown/closed counts, revenue and ROI are favorable; lower unit costs are favorable. Spend changes are neutral. ROI changes use percentage points. A zero baseline has no defined relative percentage growth; label a new positive result as New, not infinity. Unknown metrics remain blank. Partial current weeks/months do not receive improvement percentages; historical snapshots retain visible cutoff coverage. Do not present these as cohort conversion rates or invent historical Friday-start weeks from older Monday archives.

## Update routine

### Channel UTM dropdowns, December 9

Use the MTD's grouping: webinar `utm_content`, every other channel `utm_campaign`. UTM booked counts come from the published drilldown's Marketing plus Social DM fields, excluding its Lane 2 count. Independently filtered native wins supply UTM closes/revenue from the same contact fields used by MTD. Reconcile every child booked/closed/revenue total to its parent channel. A close can appear without a booking in the same period.

Do not reuse the public MTD drilldown's unpartitioned shown, closed or revenue totals: they can include Lane 2. Native revenue is filtered before grouping. Scoped shown counts and verified UTM-level spend are unavailable, so those metrics remain at channel level rather than being allocated or guessed. UTM values render as text; redact emails, private CRM identifiers and credential-like values. Retain safe numeric campaign IDs and literal tracking placeholders. Disclosure rows are details, never extra contributions to totals or goal progress.

Weekly: Friday morning, report the preceding complete Friday-Thursday period and retain the current week as a separately marked partial view. Monthly: the first morning of the new month, report the preceding calendar month and retain the current month-to-date view.

Daily refresh added December 8: run at 09:30 America/New_York every day, refreshing the same calendar-month and exact Friday–Thursday views. This replaces the Friday-only trigger; Friday is still included. The first-day 09:45 monthly trigger remains. Refresh cadence and reporting date windows are independent. Spend history now starts October 1, 2026. Unconfirmed historical fees remain pending, never zero.

Automation reads source data, updates only this repository, runs checks, inspects staged file scope, publishes aggregate data and verifies the Pages deployment. Source errors preserve the last valid dataset. Missing cost confirmations do not block valid call/result updates; totals and ROI must show the missing-cost state. Ask Jess once for a new month's missing confirmations, not every weekly run.

December 8 cloud migration: the GitHub Pages workflow now also runs the authenticated collector at Friday 09:30 and monthly first-day 09:45 America/New_York. These scheduled/manual runs call a dedicated, authenticated Supabase aggregate-spend function, verify results, commit only `site/data/dashboard.json`, deploy Pages and check the published SHA-256. Source access stays read-only. Local Codex refresh automations are retired after a successful full cloud run. New cost confirmations are supplied through the dated ledger; the dashboard exposes pending costs while valid metrics continue refreshing. The cloud workflow does not send messages or open issues automatically.
