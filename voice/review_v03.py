"""Private synthetic Voice review outbox. No booking, reviewer or provider access."""
import hmac
import http.client
import os
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID

from adapter import encode, instant, parse, require, signed, string

REF = r"[a-zA-Z0-9][a-zA-Z0-9_:.~-]{0,99}"
# Normalized evidence shape -> Core reason, permitted current facts.
PROFILES = {
    ("building", "unit"): ("ambiguous_details", {"listing_ref", "street"}),
    ("priority",): ("mixed_intent", {"listing_ref", "slots", "callback", "viewing"}),
    ("slots",): ("revision_conflict", {"listing_ref"}),
    ("prior_call",): ("delivery_uncertain", {"listing_ref", "intent"}),
    ("listing_ref", "slots"): ("correction_after_attempt", set()),
    ("unit",): ("ambiguous_details", {"listing_ref"}),
}
WIRE = {"building": "other", "priority": "intent", "prior_call": "identity"}


def _revision(n):
    require(type(n) is int and 1 <= n <= 2147483647)
    return n


def _value(name, value):
    if value is None:
        return None
    if name == "slots":
        require(type(value) is list and 1 <= len(value) <= 3)
        for slot in value:
            instant(slot)
        return ", ".join(value)
    if name in ("callback", "viewing"):
        require(type(value) is bool)
        return str(value).lower()
    string(value, r"[A-Za-z0-9][A-Za-z0-9 ._~:-]*", 1024)
    return "building " + value if name == "building" else value


def _body(event):
    src, current = event["source"], event["current"]
    fields, variants = tuple(event["disputed"]), event["observations"]
    require(fields in PROFILES and type(variants) is list and variants)
    reason, context = PROFILES[fields]
    require(set(current) == context | set(fields) | {"input_revision"})
    base_rev = _revision(current["input_revision"])
    require(set(event) == {"source", "current", "observations", "disputed"} |
            ({"base"} if "base" in event else set()))
    if "base" in event:
        base = event["base"]
        require(set(base) == {"appointment", "approval", "revision", "status"})
        _revision(base["revision"])
        for key in ("appointment", "approval", "status"):
            string(base[key], REF)
    if reason == "mixed_intent":
        require(current["callback"] is True and current["viewing"] is True)
    if reason == "revision_conflict":
        require(len(variants) >= 2 and len({v["input_revision"] for v in variants}) == 1)
        require(len({encode(v["fields"]) for v in variants}) > 1)
    if reason in ("revision_conflict", "correction_after_attempt"):
        require("base" in event and all(v["input_revision"] > base_rev for v in variants))
    if reason == "correction_after_attempt":
        require(event["base"]["status"] == "approved")
    # Group label then one original/proposed pair per field. Never zip alternatives
    # together, collapse nulls, or omit a proposal that agrees with the base.
    rows, seen = [], set()
    facts = ["current r%d" % base_rev]
    for key in sorted(context):
        value = _value(key, current[key])
        facts.append(f"{key}={value if value is not None else '?'}")
    for v in variants:
        require(set(v) == {"id", "input_revision", "fields"} and set(v["fields"]) == set(fields))
        label = string(v["id"], REF)
        require(label not in seen)
        seen.add(label)
        rev = _revision(v["input_revision"])
        rows.append(dict(field="other", original=" | ".join(facts),
                         proposed=f"{label} r{rev} | {', '.join(fields)}"))
        for key in fields:
            rows.append(dict(field=WIRE.get(key, key), original=_value(key, current[key]),
                             proposed=_value(key, v["fields"][key])))
    require(1 <= len(rows) <= 12)
    for row in rows:
        for side in ("original", "proposed"):
            require(row[side] is None or 1 <= len(row[side]) <= 160)
    body = encode(dict(source="voice", synthetic=True, event_id=src["delivery"],
                       call_id=src["call"], input_revision=max(v["input_revision"] for v in variants),
                       reason=reason, disputed_fields=rows))
    require(len(body) <= 16384)
    return body


def _loopback(path, headers, body):
    conn = http.client.HTTPConnection("127.0.0.1", 8000, timeout=8)
    try:
        conn.request("POST", path, body, headers)
        reply = conn.getresponse()
        raw = reply.read(16385)
        return reply.status, raw
    finally:
        conn.close()


def _receipt(raw, event):
    require(type(raw) is bytes and len(raw) <= 16384)
    item = parse(raw)
    require(set(item) == {"review_id", "event_id", "duplicate", "confirmed"})
    require(item["event_id"] == event and item["confirmed"] is False)
    require(type(item["duplicate"]) is bool and type(item["review_id"]) is str)
    require(str(UUID(item["review_id"])) == item["review_id"])
    return item["review_id"]


class ReviewHandoff:
    """One private SQLite path per trusted tenant and source. Use server-side only."""

    def __init__(self, path, *, tenant, principal, source_key, review_hook, clock=time.time):
        require(tenant in ("harbour", "cedar"))
        string(principal, REF)
        for key in (source_key, review_hook):
            string(key, r"[0-9a-f]{64}")
        require(source_key != review_hook and str(path) not in ("", ":memory:"))
        self.path, self.tenant, self.principal = Path(path), tenant, principal
        self._source, self._hook, self.clock = source_key, review_hook, clock
        require(self.path.parent.stat().st_mode & 0o077 == 0, "private_directory_required")
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        try:
            require(os.fstat(fd).st_mode & 0o077 == 0, "private_file_required")
        finally:
            os.close(fd)
        with self._tx() as db:
            db.execute("CREATE TABLE IF NOT EXISTS scope(k INTEGER PRIMARY KEY, tenant TEXT, actor TEXT)")
            db.execute("INSERT OR IGNORE INTO scope VALUES(1,?,?)", (tenant, principal))
            require(tuple(db.execute("SELECT tenant,actor FROM scope WHERE k=1").fetchone())
                    == (tenant, principal), "wrong_route")
            db.execute("""CREATE TABLE IF NOT EXISTS outbox(
                event TEXT PRIMARY KEY, evidence BLOB NOT NULL, body BLOB,
                phase TEXT NOT NULL, attempts INTEGER DEFAULT 0, due INTEGER DEFAULT 0,
                stamp INTEGER DEFAULT 0, review_id TEXT)""")
            db.execute("""CREATE TABLE IF NOT EXISTS conflicts(
                event TEXT, evidence BLOB, PRIMARY KEY(event,evidence))""")

    @contextmanager
    def _tx(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def receive(self, principal, tenant, credential, raw):
        """Trusted ingress supplies identity outside the untrusted evidence bytes."""
        require(type(credential) is str and credential.isascii()
                and hmac.compare_digest(credential, self._source)
                and (principal, tenant) == (self.principal, self.tenant), "unauthorized")
        require(type(raw) is bytes and 0 < len(raw) <= 32768)
        event = parse(raw)
        src = event.get("source")
        require(type(src) is dict and set(src) == {"tenant", "principal", "delivery", "call"}
                and (src["tenant"], src["principal"]) == (tenant, principal), "unauthorized")
        key = string(src["delivery"], REF)
        string(src["call"], REF)
        frozen = encode(event)
        try:
            body = _body(event)
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            body = None  # Authenticated, addressable evidence stays intact for review.
        with self._tx() as db:
            old = db.execute("SELECT evidence,phase FROM outbox WHERE event=?", (key,)).fetchone()
            if old is None:
                phase = "queued" if body else "hold_unrepresentable"
                db.execute("INSERT INTO outbox(event,evidence,body,phase) VALUES(?,?,?,?)",
                           (key, frozen, body, phase))
            elif old["evidence"] != frozen:
                db.execute("INSERT OR IGNORE INTO conflicts VALUES(?,?)", (key, frozen))
                phase = "hold_conflict"
                db.execute("UPDATE outbox SET phase=? WHERE event=?", (phase, key))
            else:
                phase = old["phase"]
        return dict(delivery=phase, confirmed=False)

    def drain_one(self, send=_loopback):
        """One leased attempt. Delivery status never represents a customer booking."""
        now = int(self.clock())
        with self._tx() as db:
            row = db.execute("""SELECT * FROM outbox WHERE phase IN ('queued','retry','sending')
                                AND due<=? AND stamp<? ORDER BY due,rowid LIMIT 1""",
                             (now, now)).fetchone()
            if not row:
                return "idle"
            event, attempt = row["event"], row["attempts"] + 1
            db.execute("""UPDATE outbox SET phase='sending',attempts=?,due=?,stamp=?
                          WHERE event=?""", (attempt, now + 60, now, event))
        path, headers, raw = signed(self.tenant, self._hook, row["body"], now)
        phase, ref = "retry", None
        try:
            code, data = send(path.removesuffix("viewing") + "review", headers, raw)
            if code == 200:
                ref = _receipt(data, event)
                phase = "acknowledged"
            elif code == 409:
                phase = "hold_conflict"
            elif code in (401, 403):
                phase = "hold_unauthorized"
            elif code not in (408, 425, 429) and not 500 <= code < 600:
                phase = "hold_rejected"
        except (OSError, http.client.HTTPException):
            pass
        except (ValueError, TypeError):
            phase = "hold_receipt"
        if phase == "retry" and attempt >= 8:
            phase = "hold_outage"
        with self._tx() as db:
            updated = db.execute("""UPDATE outbox SET phase=?,review_id=?,due=?
                WHERE event=? AND phase='sending' AND attempts=?""",
                (phase, ref, int(self.clock()) + min(300, 2**min(attempt, 8)), event, attempt))
            return phase if updated.rowcount else "superseded"

    def counts(self):
        with self._tx() as db:
            return dict(db.execute("SELECT phase,count(*) FROM outbox GROUP BY phase"))
