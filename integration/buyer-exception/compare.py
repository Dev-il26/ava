"""Synthetic, read-only comparison. Only render the result of a fresh final check."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from http.client import HTTPConnection, HTTPException
import json
import re
from uuid import UUID
from zoneinfo import ZoneInfo

TORONTO = ZoneInfo("America/Toronto")
SOURCES = {"crm": "CRM", "showing": "Showing system"}
FIELDS = ("property", "unit", "time")
NOTICE = ("Fictional example · Read only · Customer confirmation: **No**\n\n"
          "No booking, access or travel is authorized. No records were changed.\n")
STOP = "Stop and request a fresh, authorized review."
DENIED = "Stop. Check the reviewer's access and team."
STALE = "Stop. Reload the latest review and request revision."
HELD = "Integrity hold. Escalate to the separate adjudicator before proceeding."


class Blocked(Exception):
    """Only fixed instructions, never source data."""


def require(ok, reason=STOP):
    if not ok:
        raise Blocked(reason)


@dataclass(frozen=True, repr=False)
class Link:
    """Trusted controller inputs, independent of the candidate snapshot rows."""
    tenant: str
    review: str
    appointment: str
    review_revision: int
    request_revision: int
    case: str
    crm: str
    showing: str
    effective: str


@dataclass(repr=False)
class Reviewer:
    tenant: str
    credential: str
    trace: list = field(default_factory=list)  # operations and status codes only

    def read(self, link, tag=None, *, queue=False):
        require(self.tenant in ("harbour", "cedar") and self.tenant == link.tenant, DENIED)
        require(re.fullmatch("[0-9a-f]{64}", self.credential), DENIED)
        path = f"/v1/{self.tenant}/reviews"
        op, body = "reviews", None
        if queue:
            path += "?status=all"
        else:
            path += f"/{UUID(link.review)}/transfer"
            op = "preview" if tag is None else "copy_check"
            args = dict(action=op, expected_revision=link.review_revision,
                        expected_appointment_revision=link.request_revision)
            if tag is not None:
                args["preview_tag"] = tag
            body = json.dumps(args)
        conn = HTTPConnection("127.0.0.1", 8000, timeout=5)
        try:
            conn.request("GET" if queue else "POST", path, body, {
                "Authorization": "Bearer " + self.credential, "Content-Type": "application/json"})
            reply = conn.getresponse()
            self.trace.append((op, reply.status))
            require(reply.status == 200, DENIED if reply.status in (401,403,404) else STOP)
            result = json.loads(reply.read())
            require(result["confirmed"] is False)
            return result
        finally:
            conn.close()


def instant(value):
    # An explicit instant distinguishes both occurrences of a repeated local hour.
    if not isinstance(value, str) or not re.fullmatch(
            r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:Z|[+-](?:0\d|1[0-4]):[0-5]\d)", value):
        return None
    if value.endswith("-00:00"):
        return None
    try:
        return datetime.fromisoformat(value).astimezone(timezone.utc)
    except (ValueError, OverflowError):
        return None


def local(value):
    t = instant(value).astimezone(TORONTO)
    offset = t.strftime("%z")
    return (f"{t:%b} {t.day}, {t.year} · {t.hour % 12 or 12}:{t:%M}"
            + (f":{t:%S}" if t.second else "") + f" {t:%p} (UTC{offset[:3]}:{offset[3:]})")


def check_sources(link, snapshots, as_of):
    require(snapshots.get("synthetic") is True and set(snapshots) <= {"synthetic", *SOURCES})
    now, effective = instant(as_of), instant(link.effective)
    require(now and effective and effective <= now)
    linked = {}
    for code, title in SOURCES.items():
        rows = snapshots.get(code)
        require(rows is not None and rows != [], f"{title} snapshot missing. Obtain a current record.")
        require(isinstance(rows, list) and len(rows) == 1,
                f"{title} identity ambiguous. Verify the record link manually.")
        row = rows[0]
        expected = dict(tenant=link.tenant, case=link.case, source=code, record=getattr(link, code))
        require(all(isinstance(v, str) and re.fullmatch(r"[a-z0-9-]{1,60}", v)
                    and row.get(k) == v for k,v in expected.items()),
                f"{title} identity unverified. Check the team and record link manually.")
        rev, capture = row.get("request_revision"), instant(row.get("captured_at"))
        require(type(rev) is int and 0 < rev <= link.request_revision and capture and capture <= now,
                f"{title} revision or capture time unverified. Check the original record.")
        require(rev == link.request_revision and capture >= effective and now-capture <= timedelta(minutes=15),
                f"{title} snapshot stale. Obtain the latest revision and capture time.")
        require(set(row) <= {*expected, "fields", "checked", "captured_at", "request_revision"})
        require(isinstance(row.get("fields", {}), dict) and set(row.get("fields", {})) <= set(FIELDS))
        checked = row.get("checked", [])
        require(isinstance(checked, list) and set(checked) <= set(FIELDS) and len(checked)==len(set(checked)))
        linked[code] = row
    return linked


def eligible(link, reader):
    require(str(UUID(link.review)) == link.review and str(UUID(link.appointment)) == link.appointment)
    require(all(type(n) is int and n > 0 for n in (link.review_revision, link.request_revision)))
    q = reader.read(link, queue=True)
    actor = q["reviewer"]
    require(actor in ("alice","bob") and q["can_decide"] is True, DENIED)
    rows = [r for r in q["items"] if r["review_id"] == link.review or r["appointment_id"] == link.appointment]
    require(len(rows) == 1, DENIED)
    row = rows[0]
    require(row["review_id"] == link.review and row["appointment_id"] == link.appointment, DENIED)
    integrity = row["integrity"]
    require(integrity["held"] is False, HELD)
    require(integrity["reason"] is None and integrity["raised_at"] is None
            and type(integrity["generation"]) is int and integrity["generation"] >= 0)
    require(row["revision"] == link.review_revision and
            row["appointment_revision"] == link.request_revision, STALE)
    require(row["kind"] == "viewing" and row["confirmed"] is False and
            row["source_status"] in ("pending_approval","approved"))
    require((row["status"],row["assignee"]) in (("open",None),("assigned",actor)), DENIED)
    return row


def valid(name, value):
    if name == "time":
        return instant(value)
    pattern = r"[A-Z0-9-]{1,64}" if name == "property" else r"[A-Za-z0-9-]{1,8}"
    return value if isinstance(value, str) and re.fullmatch(pattern,value) else None


def location(data, revision):
    require(data["appointment_revision"] == revision and revision > 0)
    require(valid("property",data["property"]) and instant(data["starts_at"]))
    require((data["unit_status"] == "known" and valid("unit",data["unit"])) or
            (data["unit_status"] == "unknown" and data["unit"] is None))
    return dict(property=data["property"], unit=data["unit"], time=data["starts_at"])


def verdict(row, name, current):
    candidate = row.get("fields", {}).get(name)
    if not current:
        return "Unknown in AVA"
    if candidate is None or candidate == "":
        return "Missing"
    value = valid(name, candidate)
    if value is None or name not in row.get("checked", []):
        return "Unverified"
    return "Matches" if value == valid(name, current) else "Different"


def render(link, as_of, sources, current, prior):
    table, actions, captures = [], [], []
    for code, label in SOURCES.items():
        row = sources[code]
        states = {k:verdict(row,k,current[k]) for k in FIELDS}
        checks = [k for k,v in states.items() if v != "Matches"]
        if checks:
            names = " and ".join(checks) if len(checks) < 3 else "property, unit and time"
            system = "CRM" if code == "crm" else "showing system"
            actions.append(f"the {names} in the {system}")
        table.append("| " + label + " | " + " | ".join(
            v if v == "Matches" else "**"+v+"**" for v in states.values()) + " |")
        captures.append(f"- {label} · {local(row['captured_at'])} · request revision {row['request_revision']}")
    action = ("Check " + ", then ".join(actions) + " before handoff."
              if actions else "The fields agree. Booking checks are still outstanding.")

    def line(place):
        unit = place["unit"] or "unknown"
        return f"{place['property']} · Unit {unit} · {local(place['time'])}"

    history = ("**Superseded, do not use** · Revision " + str(link.request_revision-1) +
               "\n\n" + line(prior) if prior else "Earlier details unavailable.")
    return "\n".join([
        "# Buyer viewing change", "", "> **" + action + "**", "",
        f"**Current buyer request** · AVA revision {link.request_revision} · Toronto time",
        "", line(current), "", "## What needs checking", "",
        "| Fictional record | Property | Unit | Time |", "| --- | --- | --- | --- |", *table, "",
        "Each result compares that record with the current buyer request. A difference does not identify which record is wrong.",
        "", history, "", "## What still needs a person", "",
        "1. Verify the buyer’s latest instructions against both original records. If anything is unclear, pause and ask the assigned realtor.",
        "2. Check the realtor’s calendar and listing-side permission for the exact property, unit and time before anyone relies on the request.",
        "", f"**Checked at** {local(as_of)} · Toronto time", "",
        f"- AVA · review revision {link.review_revision} · request revision {link.request_revision} · rechecked with Core",
        *captures, "", NOTICE])


def compare(link, reader, snapshots, as_of):
    """The caller receives Markdown only, including on any denial. No cached draft."""
    try:
        row = eligible(link, reader)
        sources = check_sources(link, snapshots, as_of)
        projection = reader.read(link)
        require(projection["simulation_only"] is True and projection["revision"] == link.review_revision)
        current = location(projection["current"], link.request_revision)
        require(current["property"] == row["listing_ref"] and
                instant(current["time"]) == instant(row["starts_at"]) and instant(current["time"]) > instant(as_of))
        prior = None
        if projection["prior_status"] == "superseded":
            prior = location(projection["prior"], link.request_revision - 1)
        else:
            require(projection["prior_status"] == "unavailable" and projection["prior"] is None)
        tag = projection["preview_tag"]
        require(re.fullmatch("[0-9a-f]{64}", tag))
        require(reader.read(link, tag) == projection)
        return render(link, as_of, sources, current, prior)
    except Blocked as exc:
        reason = str(exc)
    except (ValueError, KeyError, TypeError, AttributeError, OverflowError, OSError, HTTPException):
        reason = STOP
    return f"# Comparison paused\n\n**{reason}**\n\nDetails withheld. Do not transfer anything.\n\n{NOTICE}"
