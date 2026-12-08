"""Dated cost allocation and financially meaningful missing-value semantics."""
from __future__ import annotations

import calendar
import datetime as dt
from decimal import Decimal, ROUND_HALF_UP


def number(value):
    return Decimal(str(value))


def rounded(value):
    return float(number(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def dates(start, end):
    while start < end:
        yield start
        start += dt.timedelta(days=1)


def expense(channel, period, ledger, spend, include_webinar_agency=True):
    start = dt.date.fromisoformat(period["start"])
    end = dt.date.fromisoformat(period["cost_end_exclusive"])
    month = start.strftime("%Y-%m")
    if channel in ledger["unallocated_channels"]:
        return {"cost": None, "known_cost": 0, "fee": None, "ads": None,
                "state": "unallocated", "pending": [], "fee_kind": ""}
    override = ledger.get("monthly_overrides", {}).get(month, {}).get(channel)
    recurring_rule = ledger["recurring_fees"].get(channel)
    fee_rule = recurring_rule
    if override is not None:
        fee_rule = {**(recurring_rule or {}), "amount": override,
                    "kind": (recurring_rule or {}).get("kind", "monthly override")}
    fee = Decimal(0)
    fee_kind = fee_rule["kind"] if fee_rule else ""
    fee_confirmed = not fee_rule or start >= dt.date.fromisoformat(ledger["recurring_from"]) or override is not None
    agency_excluded = bool(fee_rule and fee_rule.get("scenario_toggle") and not include_webinar_agency)
    if fee_rule and fee_confirmed:
        amount = number(fee_rule["amount"])
        if fee_rule.get("scenario_toggle") and not include_webinar_agency:
            amount = Decimal(0)
        if period["kind"] == "month":
            fee = amount
        else:
            for day in dates(start, end):
                day_override = ledger.get("monthly_overrides", {}).get(day.strftime("%Y-%m"), {}).get(channel)
                day_amount = number(day_override) if day_override is not None else number((recurring_rule or fee_rule)["amount"])
                if fee_rule.get("scenario_toggle") and not include_webinar_agency:
                    day_amount = Decimal(0)
                fee += day_amount / calendar.monthrange(day.year, day.month)[1]
    pending = []
    if not fee_confirmed and not agency_excluded:
        pending.append(month + " fee confirmation")
    ad_total = Decimal(0)
    if channel in ledger["ad_channels"]:
        for day in dates(start, end):
            key = (day.isoformat(), channel)
            if key not in spend:
                pending.append(day.isoformat())
            else:
                ad_total += number(spend[key])
    elif not fee_rule:
        for day in dates(start, end):
            if channel not in ledger["confirmed_zero_months"].get(day.strftime("%Y-%m"), []):
                pending.append(day.strftime("%Y-%m"))
    known = fee + ad_total
    return {"cost": None if pending else rounded(known), "cost_exact": None if pending else str(known), "known_cost": rounded(known),
            "fee": rounded(fee) if fee_confirmed or agency_excluded else None, "ads": rounded(ad_total),
            "state": "pending" if pending else "confirmed", "pending": sorted(set(pending)),
            "fee_kind": fee_kind}


def unit(cost, count):
    return None if cost is None or not count else rounded(number(cost) / count)


def metrics(row, allocated):
    cost = allocated["cost"]
    unit_basis = allocated.get("cost_exact", cost)
    revenue = number(row["revenue"])
    roi = None
    if cost is not None and cost > 0:
        roi = float(((revenue / number(cost) - 1) * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
    return {**row, **allocated, "cost_per_booked": unit(unit_basis, row["booked"]),
            "cost_per_shown": unit(unit_basis, row["shown"]), "cost_per_closed": unit(unit_basis, row["closed"]),
            "roi": roi, "net": None if cost is None else rounded(revenue - number(cost))}


def scenario(rows, period, ledger, spend, agency):
    rows = list(rows)
    present = {row["channel"] for row in rows}
    for channel in sorted(set(ledger["recurring_fees"]) | set(ledger["ad_channels"])):
        if channel not in present:
            rows.append({"channel": channel, "booked": 0, "shown": 0, "closed": 0, "revenue": 0})
    output = [metrics(row, expense(row["channel"], period, ledger, spend, agency)) for row in rows]
    pending = [row["channel"] for row in output if row["state"] == "pending"]
    total_cost = sum(number(row["known_cost"]) for row in output)
    totals = {"channel": "Total", "booked": sum(row["booked"] for row in output),
              "shown": sum(row["shown"] for row in output), "closed": sum(row["closed"] for row in output),
              "revenue": rounded(sum(number(row["revenue"]) for row in output))}
    totals = metrics(totals, {"cost": None if pending else rounded(total_cost), "known_cost": rounded(total_cost),
                             "fee": None if any(row["state"] == "pending" and row["fee"] is None for row in output) else rounded(sum(number(row["fee"] or 0) for row in output)), "ads": None,
                             "state": "pending" if pending else "confirmed", "pending": pending, "fee_kind": ""})
    return {"rows": output, "totals": totals, "pending_cost_channels": pending}
