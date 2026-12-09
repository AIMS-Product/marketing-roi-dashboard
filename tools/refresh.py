#!/usr/bin/env python3
"""Refresh this dashboard only: verified MTD calls, pipeline-checked wins and dated costs."""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import costs, source, utms


def load_key(path):
    key = os.environ.get("CLOSE_API_KEY")
    if key:
        return key
    if path:
        for line in Path(path).read_text().splitlines():
            if line.strip().startswith("CLOSE_API_KEY="):
                return line.split("=", 1)[1].strip().strip("\"'")
    return None


def spend_index(document):
    result = {}
    for row in document.get("daily", []):
        day = dt.date.fromisoformat(row["day"])
        key = (day.isoformat(), row["channel"])
        if key in result:
            raise ValueError("Duplicate ad channel/day: " + str(key))
        if row["spend"] is not None:
            amount = Decimal(str(row["spend"]))
            if not amount.is_finite() or amount < 0:
                raise ValueError("Ad spend must be a finite nonnegative amount")
            result[key] = row["spend"]
    return result


def select_periods(current, provenance, months):
    frames = []
    for month in sorted(set(months)):
        data, src = source.month_source(month, current, provenance)
        frames.append((source.period(data, src), data))
    for start, data in current.get("weeks", {}).items():
        view = data["view"]
        if dt.date.fromisoformat(start).weekday() != 4:
            continue
        if data["rules_version"] != current["rules_version"]:
            raise ValueError("Weekly period does not share the verified release rules")
        frame = source.period(data, provenance)
        frame["source"] = {**provenance, "url": provenance["url"].rsplit("/", 1)[0] + "/mtd-week-" + start + ".html"}
        frames.append((frame, data))
    return frames


def validate_public(document):
    raw = json.dumps(document)
    for marker in ("lead_id", "opportunity_id", "meeting_id", "contact_id", "created_by", "Authorization", "api_key"):
        if marker in raw:
            raise ValueError("Private field or identifier in public output: " + marker)
    def check_strings(value):
        if isinstance(value, str) and "@" in value and value not in utms.PLACEHOLDERS:
            raise ValueError("Email or unverified @ value in public output")
        if isinstance(value, dict):
            for child in value.values(): check_strings(child)
        elif isinstance(value, list):
            for child in value: check_strings(child)
    check_strings(document)
    for frame in document["periods"]:
        for name, scenario in frame["scenarios"].items():
            rows = scenario["rows"]
            if len(rows) != len({row["channel"] for row in rows}):
                raise ValueError("Duplicate channels in a report")
            for field in ("booked", "shown", "closed"):
                if sum(row[field] for row in rows) != scenario["totals"][field]:
                    raise ValueError("Public report total mismatch")
                if any(not isinstance(row[field], int) or row[field] < 0 for row in rows):
                    raise ValueError("Invalid event count")
            if any(row.get("roi") is not None and row.get("cost") in (None, 0) for row in rows):
                raise ValueError("ROI cannot be computed without a positive known cost")
            for row in rows:
                if "utm_breakdown" in row:
                    for field in ("booked", "closed", "revenue"):
                        if abs(sum(d[field] for d in row["utm_breakdown"]) - row[field]) > 0.01:
                            raise ValueError("Scoped UTM total mismatch: " + field)
        a = frame["scenarios"]["with_agency"]
        b = frame["scenarios"]["without_webinar_agency"]
        for field in ("booked", "shown", "closed", "revenue"):
            if a["totals"][field] != b["totals"][field]:
                raise ValueError("A fee scenario must not change results")


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument("--read", action="store_true")
    parser.add_argument("--max-writes", type=int, choices=[0], default=0,
                        help="All external source access is GET-only")
    parser.add_argument("--env-file", type=Path)
    parser.add_argument("--spend-input", type=Path)
    parser.add_argument("--months", nargs="+", default=["2026-11"])
    args = parser.parse_args()
    if not args.read:
        print(json.dumps({"plan": "Read verified MTD periods and native non-WeScale/non-Lane2 wins; apply local cost ledger", "external_writes": 0}))
        return
    if not args.spend_input:
        parser.error("--spend-input is required; missing ad days must not become zero")
    now = dt.datetime.now(dt.timezone.utc)
    run = ROOT / ".local" / "runs" / now.strftime("%Y%m%dT%H%M%SZ")
    run.mkdir(parents=True, exist_ok=True)
    ledger = json.loads((ROOT / "config/costs.json").read_text())
    spend_document = json.loads(args.spend_input.read_text())
    spend = spend_index(spend_document)
    current, provenance = source.release()
    months = list(args.months) + [current["view"]["month"]]
    reader = source.CloseReader(load_key(args.env_file), run / "close")
    rules_raw = source.public_bytes(source.RULES_URL)
    rules = json.loads(rules_raw)
    audit = {"started_at": now.isoformat(), "public_source": provenance,
             "classification_rules_sha256": hashlib.sha256(rules_raw).hexdigest(), "periods": []}
    previous_path = ROOT / "site/data/dashboard.json"
    previous = json.loads(previous_path.read_text()) if previous_path.exists() else {"periods": []}
    existing = {frame["id"]: frame for frame in previous["periods"]}
    fresh = []
    for frame, data in select_periods(current, provenance, months):
        rows = source.call_rows(data, rules)
        wins, receipt = source.revenue_rows(reader, frame, data, rules)
        by_channel = {row["channel"]: row for row in rows}
        for channel, result in wins.items():
            row = by_channel.setdefault(channel, {"channel": channel, "booked": 0, "shown": 0, "closed": 0, "revenue": 0})
            row.update(result)
        rows = list(by_channel.values())
        for row in rows:
            row["utm_field"] = "utm_content" if row["channel"] == "Internal Webinar" else "utm_campaign"
            row["utm_breakdown"] = utms.combine(row.get("utm_breakdown", []), row.pop("utm_sales", []))
        frame["sales_checked_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
        frame["sales_audit"] = receipt
        frame["revenue_pending"] = receipt["unclassified_setters"] > 0
        frame["scenarios"] = {"with_agency": costs.scenario(rows, frame, ledger, spend, True),
                              "without_webinar_agency": costs.scenario(rows, frame, ledger, spend, False)}
        if frame["revenue_pending"]:
            for scenario in frame["scenarios"].values():
                scenario["totals"]["roi"] = None
        frame["fee_basis"] = "Full monthly fees" if frame["kind"] == "month" else "Fixed fees prorated by calendar day"
        frame["spend_checked_at"] = spend_document.get("retrieved_at")
        existing[frame["id"]] = frame
        audit["periods"].append({"id": frame["id"], **receipt})
        fresh.append(frame["id"])
        print(json.dumps({"period": frame["id"], "booked": frame["scenarios"]["with_agency"]["totals"]["booked"],
                          "closed": receipt["retained_wins"], "costs_pending": frame["scenarios"]["with_agency"]["pending_cost_channels"]}), flush=True)
    # Later cost confirmations also repair retained weeks, without changing their source results.
    for identity, frame in existing.items():
        if identity in fresh:
            continue
        rows = [{key: row[key] for key in ("channel", "booked", "shown", "closed", "revenue")}
                for row in frame["scenarios"]["with_agency"]["rows"]]
        for row, previous_row in zip(rows, frame["scenarios"]["with_agency"]["rows"]):
            for key in ("utm_field", "utm_breakdown"):
                if key in previous_row: row[key] = previous_row[key]
        first = dt.date.fromisoformat(frame["start"])
        last = dt.date.fromisoformat(frame["cost_end_exclusive"])
        required = [(day.isoformat(), channel) for day in costs.dates(first, last) for channel in ledger["ad_channels"]]
        if all(key in spend for key in required):
            frame["scenarios"] = {"with_agency": costs.scenario(rows, frame, ledger, spend, True),
                                  "without_webinar_agency": costs.scenario(rows, frame, ledger, spend, False)}
            frame["spend_checked_at"] = spend_document.get("retrieved_at")
            if frame.get("revenue_pending"):
                for scenario in frame["scenarios"].values():
                    scenario["totals"]["roi"] = None
    document = {"schema_version": 1, "title": "Marketing channel ROI", "reporting_timezone": "America/Los_Angeles",
                "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "default_period": previous.get("default_period", "month:2026-11"),
                "costs_confirmed_at": ledger["confirmation_date"], "goals": json.loads((ROOT / "config/goals.json").read_text()),
                "periods": sorted(existing.values(), key=lambda f: (f["kind"], f["start"]))}
    validate_public(document)
    previous_path.parent.mkdir(parents=True, exist_ok=True)
    temp = previous_path.with_suffix(".tmp")
    temp.write_text(json.dumps(document, indent=2) + "\n")
    temp.replace(previous_path)
    (run / "audit.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(json.dumps({"refreshed": fresh, "public_file": "site/data/dashboard.json", "external_writes": 0}))


if __name__ == "__main__":
    main()
