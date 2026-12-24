"""Synthetic Vapi tool call -> local durable intake -> injected offline transport."""
import hashlib
import hmac
import json
import re
import sqlite3
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import UUID
from zoneinfo import ZoneInfo

TORONTO = ZoneInfo("America/Toronto")
FIELDS = {"name", "phone", "email", "listing", "times", "callback"}
META = {"revision", "final", "corrections"}
REF = r"[a-zA-Z0-9][a-zA-Z0-9_:.~-]{0,79}"


class Rejected(ValueError):
    pass


def require(test, reason="invalid_input"):
    if not test:
        raise Rejected(reason)


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":"), sort_keys=True).encode()


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "ambiguous_json")
    return result


def parse(raw):
    try:
        obj = json.loads(raw.decode("utf8"), object_pairs_hook=unique,
                         parse_constant=lambda _: require(False))
        require(isinstance(obj, dict))
        encode(obj)
        return obj
    except (ValueError, RecursionError, OverflowError):
        raise Rejected("invalid_json") from None


def string(value, pattern, limit=100):
    require(isinstance(value, str) and len(value) <= limit)
    require(re.fullmatch(pattern, value))
    return value


def instant(s):
    string(s, r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:(?:00|30)(?::00)?(?:Z|[+-][0-9]{2}:[0-5][0-9])")
    try:
        stamp = datetime.fromisoformat(s.replace("Z", "+00:00"))
        utc = stamp.astimezone(timezone.utc)
        # Input is Toronto wall time with matching offset, or explicit UTC.
        require(s.endswith(("Z", "+00:00")) or
                stamp.utcoffset() == utc.astimezone(TORONTO).utcoffset())
        require(utc.minute in (0, 30))
        return utc.isoformat()
    except (ValueError, OverflowError):
        raise Rejected("invalid_time") from None


def normalize(raw, assistant):
    message = parse(raw).get("message")
    require(type(message) is dict and message.get("type") == "tool-calls")
    call = message.get("call")
    require(type(call) is dict and call.get("assistantId") == assistant, "wrong_route")
    cid = string(call.get("id"), REF)
    tools = message.get("toolCallList")
    require(type(tools) is list and len(tools) == 1 and type(tools[0]) is dict)
    tid = string(tools[0].get("id"), REF)
    fn = tools[0].get("function")
    require(type(fn) is dict and fn.get("name") == "requestViewing")
    a = fn.get("arguments")
    if isinstance(a, str):
        a = parse(a.encode())
    require(type(a) is dict and a.keys() <= FIELDS | META)
    rev, final = a.get("revision"), a.get("final")
    require(type(rev) is int and 1 <= rev <= 100000 and type(final) is bool)
    edits = a.get("corrections", [])
    require(type(edits) is list and len(edits) <= 12)
    for patch in edits:
        require(type(patch) is dict and patch and patch.keys() <= FIELDS)
        a.update(patch)
    name = " ".join(string(a.get("name"), r"[^<>\x00-\x1f]+").split())
    require(len(name) >= 2 and name.lower() not in {"none", "unknown"})
    phone = re.sub(r"[ ()-]", "", string(a.get("phone"), r"\+?[0-9 ()-]+"))
    if re.fullmatch(r"[0-9]{10}", phone):
        phone = "+1" + phone
    elif re.fullmatch(r"1[0-9]{10}", phone):
        phone = "+" + phone
    string(phone, r"\+[1-9][0-9]{7,14}")
    require(not phone.startswith("+1") or len(phone) == 12)
    buyer = dict(full_name=name, phone=phone)
    if a.get("email") is not None:
        buyer["email"] = string(a["email"], r"[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+", 254).lower()
    callback = a.get("callback", False)
    require(type(callback) is bool)
    listing = a.get("listing")
    if listing is not None:
        listing = string(listing, REF)  # preserve opaque identifier case
    times = a.get("times", [])
    require(type(times) is list and len(times) <= 3)
    slots = [instant(t) for t in times]
    require(len(slots) == len(set(slots)))
    require(callback or (listing and slots) or not final)
    return cid, tid, rev, dict(buyer=buyer, listing_ref=listing, slots=slots,
                               callback=callback, final=final)


def signed(business, hook, body, now):
    stamp = str(int(now))
    mac = hmac.new(hook.encode("ascii"), f"{business}.{stamp}.".encode() + body,
                   hashlib.sha256).hexdigest()
    return (f"/v1/{business}/webhooks/viewing",
            {"Content-Type": "application/json", "X-Ava-Timestamp": stamp,
             "X-Ava-Signature": mac}, body)


def receipt(value, business):
    try:
        if not (isinstance(value, dict) and value.get("business") == business
                and value.get("status") == "pending_approval"
                and type(value.get("revision")) is int and value["revision"] == 1
                and type(value.get("duplicate")) is bool
                and type(value.get("customer_created")) is bool):
            return None
        return encode({k: str(UUID(value[k])) for k in
                       ("appointment_id", "approval_id", "customer_id")} |
                      {"revision": 1, "duplicate": value["duplicate"]})
    except (ValueError, AttributeError, KeyError, TypeError):
        return None


class Intake:
    """One private file per route. Transport is injected. Use only offline doubles or the isolated loopback harness."""
    schema = "p1"

    def __init__(self, path, *, business, assistant, agent, bearer, hook, clock=time.time):
        require(business in ("harbour", "cedar"))
        self.business, self.assistant, self.agent = business, string(assistant, REF), string(agent, REF)
        require(bearer != hook and all(isinstance(k, str) and re.fullmatch(
            r"[!-~]{32,256}", k) for k in (bearer, hook)), "bad_config")
        self.path, self.bearer, self.hook, self.clock = path, bearer, hook, clock
        require(str(path) not in ("", ":memory:"))
        with self.tx() as db:
            db.execute("CREATE TABLE IF NOT EXISTS route(id INTEGER PRIMARY KEY, data BLOB)")
            route = encode([business, assistant, agent] + ([] if self.schema == "p1" else [self.schema]))
            db.execute("INSERT OR IGNORE INTO route VALUES(1,?)", (route,))
            require(db.execute("SELECT data FROM route").fetchone()[0] == route, "wrong_database")
            db.execute("""CREATE TABLE IF NOT EXISTS requests(
                cid TEXT PRIMARY KEY, rev INTEGER, snapshot BLOB, phase TEXT,
                body BLOB, sent_rev INTEGER, attempts INTEGER DEFAULT 0,
                due INTEGER DEFAULT 0, ack BLOB, reason TEXT DEFAULT '')""")
            db.execute("""CREATE TABLE IF NOT EXISTS history(
                cid TEXT, rev INTEGER, snapshot BLOB, PRIMARY KEY(cid,rev))""")

    @contextmanager
    def tx(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            with db:
                db.execute("PRAGMA synchronous=FULL")
                db.execute("BEGIN IMMEDIATE")
                yield db
        finally:
            db.close()

    def receive(self, authorization, raw):
        require(isinstance(authorization, str) and hmac.compare_digest(
            authorization.encode(), ("Bearer " + self.bearer).encode()), "unauthorized")
        require(type(raw) is bytes and len(raw) <= 32768, "invalid_size")
        cid, tid, rev, item = normalize(raw, self.assistant)
        snapshot = encode(item)
        with self.tx() as db:
            row = db.execute("SELECT * FROM requests WHERE cid=?", (cid,)).fetchone()
            prev = db.execute("SELECT snapshot FROM history WHERE cid=? AND rev=?",
                              (cid, rev)).fetchone()
            if prev:
                require(prev[0] == snapshot, "revision_conflict")
                disposition = "duplicate"
            elif row and row["rev"] > rev:
                disposition = "stale"
            else:
                disposition = "stored"
                db.execute("INSERT INTO history VALUES(?,?,?)", (cid, rev, snapshot))
                if row and (row["attempts"] or row["sent_rev"] is not None):
                    # A timeout may already have committed. Never rewrite a sent command.
                    db.execute("""UPDATE requests SET rev=?,snapshot=?,phase='review',
                        reason='correction_after_attempt' WHERE cid=?""", (rev, snapshot, cid))
                else:
                    phase, body = self._initial(cid, rev, item)
                    db.execute("""INSERT INTO requests(cid,rev,snapshot,phase,body)
                        VALUES(?,?,?,?,?) ON CONFLICT(cid) DO UPDATE SET
                        rev=excluded.rev,snapshot=excluded.snapshot,
                        phase=excluded.phase,body=excluded.body,reason=''""",
                        (cid, rev, snapshot, phase, body))
            current = db.execute("SELECT rev,phase FROM requests WHERE cid=?", (cid,)).fetchone()
        return {"results": [{"toolCallId": tid, "result": encode(dict(
            intake=disposition, revision=current["rev"], delivery=current["phase"],
            showing="pending", confirmed=False)).decode()}]}

    def _initial(self, cid, rev, item):
        phase, body = "draft", None
        if item["final"]:
            if item["listing_ref"] and item["slots"]:
                phase = "queued"
                body = encode(dict(event_id="vapi:" + cid, call_id=cid,
                    source="vapi-adapter", agent=self.agent,
                    buyer=item["buyer"], listing_ref=item["listing_ref"],
                    slots=item["slots"]))
            else:
                phase = "callback_review"
        return phase, body

    def _exchange(self, send, body, now):
        code, data = send(*signed(self.business, self.hook, body, now))
        return code, receipt(data, self.business) if code == 200 else None

    def _archive(self, db, cid, rev, body):
        pass

    def queue(self):
        with self.tx() as db:
            return [dict(call_id=r["cid"], revision=r["rev"], latest=parse(r["snapshot"]),
                         delivery=r["phase"], reason=r["reason"], attempts=r["attempts"],
                         next_check=r["due"] if r["phase"] in ("sending","retry") else None,
                         sent_revision=r["sent_rev"], receipt=parse(r["ack"]) if r["ack"] else None,
                         showing="pending", confirmed=False) for r in db.execute(
                             "SELECT * FROM requests ORDER BY cid")]

    def drain_one(self, send):
        now = int(self.clock())
        with self.tx() as db:
            r = db.execute("""SELECT * FROM requests WHERE phase IN ('queued','retry','sending')
                            AND due<=? ORDER BY due,cid LIMIT 1""", (now,)).fetchone()
            if not r:
                return "idle"
            cid, rev, body = r["cid"], r["rev"], r["body"]
            if not r["attempts"] and any(datetime.fromisoformat(s).timestamp() <= now
                                         for s in parse(body).get("slots", [])):
                db.execute("UPDATE requests SET phase='review', reason='expired' WHERE cid=?", (cid,))
                return "review"
            self._archive(db, cid, rev, body)
            attempt = r["attempts"] + 1
            db.execute("""UPDATE requests SET phase='sending', attempts=?,due=?,sent_rev=?
                        WHERE cid=?""", (attempt, now+60, rev, cid))
        # Lease is durable before entering transport. Retries reuse every body byte.
        ack, phase, reason = None, "retry", "transport"
        try:
            code, ack = self._exchange(send, body, now)
            if code == 200:
                phase, reason = ("acknowledged", "") if ack else ("review", "invalid_receipt")
            elif type(code) is int:
                reason = f"http_{code}"
                if code not in (408,425,429) and not 500 <= code <= 599:
                    phase = "review"
        except (OSError, ValueError, TypeError):
            pass
        if phase == "retry" and attempt >= 8:
            phase = "review"
        with self.tx() as db:
            row = db.execute("SELECT * FROM requests WHERE cid=?", (cid,)).fetchone()
            if row["attempts"] != attempt or row["sent_rev"] != rev:
                return "superseded"
            if row["rev"] != rev:
                db.execute("UPDATE requests SET ack=? WHERE cid=?", (ack, cid))
                return "review"
            db.execute("""UPDATE requests SET phase=?,reason=?,ack=?,due=? WHERE cid=?""",
                       (phase, reason, ack, int(self.clock())+min(300, 2**attempt), cid))
        return phase

    def resume_outage(self, call_id, revision):
        """Explicit offline operator recovery. No new event or revised payload."""
        with self.tx() as db:
            row = db.execute("SELECT * FROM requests WHERE cid=?", (call_id,)).fetchone()
            require(row and row["phase"] == "review" and row["rev"] == revision
                    and row["sent_rev"] == revision and row["ack"] is None
                    and re.fullmatch(r"transport|http_(408|425|429|5[0-9]{2})", row["reason"]),
                    "unsafe_resume")
            # Preserve the monotone attempt fence. Each additional attempt needs review.
            db.execute("UPDATE requests SET phase='retry',due=0 WHERE cid=?", (call_id,))
