"""Verified public MTD releases and GET-only private sales evidence."""
from __future__ import annotations

import base64
import concurrent.futures
import datetime as dt
import hashlib
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo
from tools import utms

PACIFIC = ZoneInfo("America/Los_Angeles")
SHARED = "https://aims-product.github.io/rep-dashboard/shared/"
ARCHIVES = "https://aims-product.github.io/mtd-funnel-dashboard/v2/archives/"
RULES_URL = "https://raw.githubusercontent.com/AIMS-Product/mtd-funnel-dashboard/main/v2/rules.json"


def public_bytes(url):
    request = urllib.request.Request(url, headers={"Cache-Control": "no-cache"}, method="GET")
    with urllib.request.urlopen(request, timeout=40) as response:
        return response.read()


def public_json(url):
    return json.loads(public_bytes(url))


def release(release_id=None):
    pointer = public_json(SHARED + "current.json") if release_id is None else None
    identity = pointer["release_id"] if pointer else release_id
    if not re.fullmatch(r"[a-f0-9]{24}", identity or ""):
        raise ValueError("Invalid MTD release identity")
    root = SHARED + "releases/" + identity + "/"
    manifest = public_json(root + "manifest.json")
    raw = public_bytes(root + "mtd.json")
    report = json.loads(raw)
    digest = hashlib.sha256(raw).hexdigest()
    if digest != manifest["files"]["mtd.json"] or (pointer and digest != pointer["files"]["mtd.json"]):
        raise ValueError("MTD payload checksum mismatch")
    for key in ("release_id", "cutoff", "rules_version"):
        if manifest[key] != report["publication"][key] or (pointer and pointer[key] != manifest[key]):
            raise ValueError("Mixed MTD release")
    if report["publication"]["roster"] != manifest["roster"]:
        raise ValueError("Mixed MTD roster provenance")
    return report, {"release_id": identity, "url": root + "mtd.html", "data_url": root + "mtd.json",
                    "checksum": digest, "cutoff": manifest["cutoff"], "rules_version": manifest["rules_version"]}


def month_source(month, current, provenance):
    if current["view"]["month"] == month:
        return current, provenance
    archive = public_json(ARCHIVES + "data-" + month + ".json")
    if not archive.get("publication"):
        # Older MTD archives precede the joint release manifest. Pin their verified Git content.
        pins = json.loads((Path(__file__).resolve().parents[1] / "config/legacy-archives.json").read_text())
        pin = pins.get(month)
        if not pin:
            raise ValueError("Historical archive has no verified publication or pinned Git source")
        url = "https://raw.githubusercontent.com/AIMS-Product/mtd-funnel-dashboard/" + pin["commit"] + "/v2/archives/data-" + month + ".json"
        raw = public_bytes(url)
        if hashlib.sha256(raw).hexdigest() != pin["sha256"]:
            raise ValueError("Historical archive checksum mismatch")
        archive = json.loads(raw)
        if archive["view"]["month"] != month or archive["rules_version"] != pin["rules_version"]:
            raise ValueError("Historical archive period or rules mismatch")
        return archive, {"archive_commit": pin["commit"], "url": ARCHIVES + month + ".html",
                         "data_url": url, "checksum": pin["sha256"], "cutoff": archive["source_cutoff"],
                         "rules_version": archive["rules_version"], "basis": "Pinned historical MTD archive"}
    data, source = release(archive["publication"]["release_id"])
    if data["view"]["month"] != month:
        raise ValueError("Archive release belongs to a different month")
    return data, source


def period(data, source):
    view = data["view"]
    start = dt.date.fromisoformat(view["start"])
    end = dt.date.fromisoformat(view["end_exclusive"])
    kind = view["kind"]
    cutoff = dt.datetime.fromisoformat(data["source_cutoff"]).astimezone(PACIFIC)
    if kind == "week" and (start.weekday() != 4 or end != start + dt.timedelta(days=7)):
        raise ValueError("Only exact Friday-Thursday weekly windows are accepted")
    if kind == "month" and (start.day != 1 or end.day != 1 or start >= end):
        raise ValueError("Invalid monthly window")
    effective_end = min(end, cutoff.date() + dt.timedelta(days=1))
    if start >= effective_end:
        raise ValueError("Source cutoff precedes the reporting window")
    status = "complete" if cutoff >= dt.datetime.combine(end, dt.time.min, PACIFIC) else "to_date"
    if kind == "month" and (cutoff.year, cutoff.month) != (dt.datetime.now(PACIFIC).year, dt.datetime.now(PACIFIC).month):
        status = "snapshot" if status != "complete" else status
    return {"id": ("month:" if kind == "month" else "week:") + start.isoformat()[:7 if kind == "month" else 10],
            "kind": kind, "label": view["label"], "start": start.isoformat(), "end_exclusive": end.isoformat(),
            "cost_end_exclusive": effective_end.isoformat(), "status": status, "source_cutoff": cutoff.isoformat(),
            "source": source}


def lane2_names(data, rules):
    names = {row["setter_name"] for row in rules["title_rules"] if row.get("setter_name")
             and row.get("bucket") != "Social DMs"
             and row["setter_name"] != rules["candidate_policy"]["social_dm_setter"]}
    names.update(row["value"] for row in data["setters"] if row.get("lane2", 0) > 0)
    return names


def call_rows(data, rules):
    labels = {"Marketing", "Unassigned", rules["candidate_policy"]["social_dm_setter"]}
    output = []
    for row in data["channels"]:
        shows = sum(setter.get("showed", 0) for setter in row.get("setters", [])
                    if setter["value"] in labels or setter.get("marketing", 0) > 0 or setter.get("social_dms", 0) > 0)
        output.append({"channel": row["channel"], "booked": row.get("marketing", 0) + row.get("social_dms", 0),
                       "shown": shows, "closed": 0, "revenue": 0,
                       "utm_field": "utm_content" if row["channel"] == "Internal Webinar" else "utm_campaign",
                       "utm_breakdown": utms.combine([{"value": d["value"], "booked": d.get("marketing", 0) + d.get("social_dms", 0)} for d in row.get("drilldowns", [])])})
        if sum(d["booked"] for d in output[-1]["utm_breakdown"]) != output[-1]["booked"]:
            raise ValueError("Scoped UTM bookings do not reconcile for " + row["channel"])
    if sum(row["booked"] for row in output) != data["totals"]["marketing"] + data["totals"]["social_dms"]:
        raise ValueError("Non-Lane2 source bookings do not reconcile")
    return output


def custom(record, field):
    value = record.get("custom." + field, (record.get("custom") or {}).get(field))
    if isinstance(value, list):
        value = value[0] if value else None
    if isinstance(value, dict):
        value = value.get("name") or value.get("label")
    return str(value).strip() if value is not None else None


def source_channel(lead, contacts, rules):
    labels = {value.casefold(): value for value in rules["marketing_sources"]}
    for field in ("original_source", "funnel"):
        value = custom(lead, rules["lead_fields"][field])
        if value and value.casefold() in labels:
            return labels[value.casefold()]
    origins = set()
    for contact in contacts:
        value = custom(contact, rules["contact_utm_fields"]["source"])
        if not value:
            continue
        raw, *query = re.split(r"[&?]", value.casefold(), maxsplit=1)
        mapped = rules["utm_source_map"].get(raw)
        overrides = rules.get("source_medium_overrides", {}).get(raw)
        if overrides:
            medium = (custom(contact, rules["contact_utm_fields"]["medium"]) or "").casefold()
            if not medium and query:
                medium = urllib.parse.parse_qs(query[0]).get("utm_medium", [""])[0]
            mapped = overrides.get(medium, mapped)
        origins.add(mapped)
    return next(iter(origins)) if len(origins) == 1 and None not in origins else "Unknown (Needs Review)"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class CloseReader:
    def __init__(self, key, private_dir):
        if not key:
            raise ValueError("CLOSE_API_KEY is required for pipeline-based revenue verification")
        self.auth = "Basic " + base64.b64encode((key + ":").encode()).decode()
        self.private = Path(private_dir)
        self.private.mkdir(parents=True, exist_ok=True)

    def get(self, path, params=None):
        if path.startswith(("http:", "https:", "//")):
            raise ValueError("Only relative Close API paths are allowed")
        identity = json.dumps([path, params or {}], sort_keys=True)
        name = self.private / (hashlib.sha256(identity.encode()).hexdigest() + ".json")
        if name.exists():
            return json.loads(name.read_text())["data"]
        url = "https://api.close.com/api/v1/" + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        for attempt in range(5):
            request = urllib.request.Request(url, headers={"Authorization": self.auth, "Accept": "application/json"}, method="GET")
            try:
                with urllib.request.build_opener(NoRedirect).open(request, timeout=45) as response:
                    data = json.load(response)
                name.write_text(json.dumps({"path": path, "params": params, "data": data}))
                return data
            except urllib.error.HTTPError as error:
                if error.code not in (429, 500, 502, 503, 504) or attempt == 4:
                    raise RuntimeError("Close GET failed with HTTP " + str(error.code)) from None
                time.sleep(min(float(error.headers.get("Retry-After", 2 ** attempt)), 10))
        raise RuntimeError("Close retry limit")

    def pages(self, path, params=None):
        output = []
        skip = 0
        while True:
            page = self.get(path, dict(params or {}, _limit=100, _skip=skip))
            rows = page.get("data", [])
            output.extend(rows)
            if not page.get("has_more"):
                break
            if not rows:
                raise ValueError("Incomplete Close pagination")
            skip += len(rows)
        if len(output) != len({row["id"] for row in output}):
            raise ValueError("Duplicate source IDs")
        return output


def revenue_rows(reader, frame, data, rules):
    fields_by_name = {r["name"].lower(): r["id"] for r in reader.pages("custom_field/contact/", {"_fields": "id,name"})}
    utm_fields = {key: fields_by_name[key] for key in ("utm_campaign", "utm_content")}
    first = dt.date.fromisoformat(frame["start"])
    last = dt.date.fromisoformat(frame["cost_end_exclusive"]) - dt.timedelta(days=1)
    fields = "id,lead_id,value,value_currency,date_won,pipeline_name,pipeline_id,user_id"
    opportunities = reader.pages("opportunity/", {"status_type": "won", "date_won__gte": first.isoformat(),
                                                 "date_won__lte": last.isoformat(), "_fields": fields})
    eligible = []
    counts = {"source_wins": len(opportunities), "wescale_excluded": 0, "lane2_excluded": 0,
              "non_usd_excluded": 0, "unclassified_setters": 0, "retained_wins": 0}
    for opportunity in opportunities:
        name = opportunity.get("pipeline_name")
        if not name:
            name = reader.get("opportunity/" + opportunity["id"] + "/").get("pipeline_name")
        if not name:
            raise ValueError("A won opportunity has no verified pipeline")
        if re.search(r"\bwescale\b", name, re.I):
            counts["wescale_excluded"] += 1
            continue
        currency = opportunity.get("value_currency")
        if currency and currency != "USD":
            counts["non_usd_excluded"] += 1
            continue
        eligible.append(opportunity)
    lane2 = lane2_names(data, rules)
    known_non_lane2 = {"Marketing", "Marketing / Unassigned", "Unassigned", rules["candidate_policy"]["social_dm_setter"]}
    known_non_lane2.update(row["value"] for row in data["setters"] if row.get("marketing", 0) > 0 or row.get("social_dms", 0) > 0)

    def details(lead_id):
        lead_fields = ["id", "date_created"] + ["custom." + value for value in rules["lead_fields"].values()]
        lead = reader.get("lead/" + lead_id + "/", {"_fields": ",".join(lead_fields)})
        contacts = []
        contact_fields = "id," + ",".join("custom." + value for value in [*rules["contact_utm_fields"].values(), *utm_fields.values()])
        contacts = reader.pages("contact/", {"lead_id": lead_id, "_fields": contact_fields})
        return lead_id, (lead, contacts)

    ids = sorted({row["lead_id"] for row in eligible if row.get("lead_id")})
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        leads = dict(pool.map(details, ids))
    output = {}
    for opportunity in eligible:
        if not opportunity.get("lead_id"):
            continue
        lead, contacts = leads[opportunity["lead_id"]]
        setter = custom(lead, rules["lead_fields"]["setter_name"])
        if setter in lane2:
            counts["lane2_excluded"] += 1
            continue
        if setter and setter not in known_non_lane2:
            # A named setter with no known Lane2 credit needs positive inbound evidence.
            history = reader.pages("activity/meeting/", {"lead_id": lead["id"], "_fields": "id,title,status,date_created,starts_at"})
            inbound = False
            outbound = False
            for meeting in history:
                if meeting.get("status") in ("canceled", "declined-by-org", "declined-by-lead"):
                    continue
                title = str(meeting.get("title") or "")
                if title.casefold().startswith(("canceled", "cancelled")):
                    continue
                event_day = str(meeting.get("date_created") or "")[:10]
                if not event_day or event_day > opportunity["date_won"]:
                    continue
                outbound |= any(re.search(rule["pattern"], title, re.I) and rule.get("setter_name") in lane2 for rule in rules["title_rules"])
                inbound |= any(re.search(pattern, title, re.I) for pattern in rules["new_call_patterns"])
            if outbound or not inbound:
                counts["unclassified_setters"] += 1
                continue
        channel = source_channel(lead, contacts, rules)
        row = output.setdefault(channel, {"closed": 0, "revenue": 0})
        row["closed"] += 1
        row["revenue"] += float(opportunity["value"]) / 100
        field = "utm_content" if channel == "Internal Webinar" else "utm_campaign"
        value = next((custom(contact, utm_fields[field]) for contact in contacts if custom(contact, utm_fields[field])), "Unattributed")
        row.setdefault("utm_sales", []).append({"value": utms.label(value), "closed": 1, "revenue": float(opportunity["value"]) / 100})
        counts["retained_wins"] += 1
    return output, counts
