"""Public, scoped UTM summaries. Never allocate channel spend to a UTM."""
import re
from urllib.parse import unquote

PLACEHOLDERS = {"@utm_campaign", "@utm_content"}

def label(value):
    value = str(value or "Unattributed").strip() or "Unattributed"
    scan = unquote(value)
    if (("@" in scan and value not in PLACEHOLDERS)
        or re.search(r"\b(?:lead|oppo|cont|acti)_[A-Za-z0-9]+", scan)
        or re.search(r"(?:api[_-]?key|access[_-]?token|password|secret)\s*[:=]", scan, re.I)
        or re.search(r"\+\d[\d ()-]{8,}\d", scan)):
        return "Redacted UTM value"
    return value[:500]

def combine(bookings, sales=()):
    groups = {}
    for rows, fields in ((bookings, ("booked",)), (sales, ("closed", "revenue"))):
        for row in rows:
            value = label(row["value"])
            group = groups.setdefault(value, {"value": value, "booked": 0, "closed": 0, "revenue": 0})
            for field in fields:
                group[field] += row.get(field, 0)
    return sorted((r for r in groups.values() if r["booked"] or r["closed"]), key=lambda r: (-r["booked"], -r["closed"], r["value"]))
