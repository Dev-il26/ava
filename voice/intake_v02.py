"""Core 0.2 transport policy over the original P1 durable inbox and outbox."""
import hashlib
from uuid import UUID

from adapter import Intake, encode, parse, require, signed, receipt


def ident(value):
    return isinstance(value, str) and str(UUID(value)) == value


def positive(value):
    return type(value) is int and value > 0


def state(data):
    """Validate and project a contact-free Core lookup. Never infer confirmation."""
    require(type(data) is dict and data.get("confirmed") is False)
    require(type(data.get("event_recorded")) is bool and positive(data.get("input_revision")))
    status = data.get("status")
    if status == "pending_review":
        require(ident(data.get("callback_id")))
        require(all(data.get(k) is None for k in ("appointment_id", "approval_id", "revision")))
        label = "callback_review"
    else:
        require(status in ("pending_approval", "approved", "confirmed", "cancelled", "declined"))
        require(positive(data.get("revision")) and data.get("callback_id") is None)
        require(ident(data.get("appointment_id")) and ident(data.get("approval_id")))
        label = {"cancelled": "cancelled", "declined": "declined",
                 "confirmed": "manual_review"}.get(status, "pending")
    keys = ("event_recorded", "appointment_id", "approval_id", "callback_id",
            "revision", "input_revision", "status")
    return {**{k: data.get(k) for k in keys}, "showing": label, "confirmed": False}


class Voice(Intake):
    schema = "v0.2"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        with self.tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS commands(
                cid TEXT, rev INTEGER, body BLOB NOT NULL, PRIMARY KEY(cid,rev))""")

    def receive(self, authorization, raw):
        reply = super().receive(authorization, raw)
        result = reply["results"][0]
        msg = parse(result["result"].encode())
        # A local delivery disposition is never a fresh remote showing status.
        msg["showing"] = "unverified"
        result["result"] = encode(msg).decode()
        return reply

    def queue(self):
        return [dict(row, showing="unverified") for row in super().queue()]

    def _initial(self, cid, rev, item):
        if not item["final"]:
            return "draft", None
        if item["callback"]:
            if item["listing_ref"] or item["slots"]:
                return "review", None
            data = dict(event_id="vapi:" + cid, call_id=cid, source="vapi-adapter",
                        buyer=item["buyer"], kind="callback")
        else:
            _, body = super()._initial(cid, rev, item)
            data = parse(body)
        return "queued", encode(dict(data, input_revision=rev))

    def _archive(self, db, cid, rev, body):
        db.execute("INSERT OR IGNORE INTO commands VALUES(?,?,?)", (cid, rev, body))
        old = db.execute("SELECT body FROM commands WHERE cid=? AND rev=?", (cid, rev)).fetchone()
        require(old[0] == body, "immutable_command")

    def _post(self, send, route, raw):
        path, headers, body = signed(self.business, self.hook, raw, self.clock())
        return send(path.removesuffix("viewing") + route, headers, body)

    def _lookup(self, send, command):
        keys = {k: command[k] for k in ("event_id", "call_id", "source")}
        code, data = self._post(send, "reconcile", encode(dict(keys, kind="reconcile")))
        if code != 200:
            return code, None
        try:
            return code, state(data)
        except ValueError:
            return 200, None

    def current(self, send, cid, input_revision):
        """Trusted server read only. Never expose cached acknowledgement as live state."""
        with self.tx() as db:
            row = db.execute("SELECT body FROM commands WHERE cid=? AND rev=?",
                             (cid, input_revision)).fetchone()
        require(row, "unknown_command")
        code, result = self._lookup(send, parse(row[0]))
        require(code == 200 and result, "reconciliation_unavailable")
        return result

    def _exchange(self, send, body, now):
        cmd = parse(body)
        route = ("amendment" if "expected_revision" in cmd else cmd.get("kind", "viewing"))
        code, data = self._post(send, route, body)
        if code == 409:
            # event_recorded alone cannot distinguish divergent payloads.
            try:
                _, observed = self._lookup(send, cmd)
                if observed:
                    return 409, encode(dict(observed, disputed=True))
            except (ValueError, OSError, TypeError):
                pass
            return 409, None
        if code != 200:
            return code, None
        if not (type(data) is dict and data.get("business") == self.business
                and data.get("confirmed") is False and type(data.get("duplicate")) is bool):
            return 200, None
        if route == "viewing" and receipt(data, self.business) is None:
            return 200, None
        if route != "viewing" and (not positive(data.get("input_revision"))
                                  or data["input_revision"] != cmd["input_revision"]):
            return 200, None
        if route == "amendment" and (data.get("appointment_id") != cmd["appointment_id"]
                or data.get("approval_id") == cmd["approval_id"]
                or data.get("revision") != cmd["expected_revision"] + 1):
            return 200, None
        status, live = self._lookup(send, cmd)
        if status != 200:
            return (503 if status == 404 else status), None
        if not live or not live["event_recorded"] or live["input_revision"] != cmd["input_revision"]:
            return 200, None
        keys = ("callback_id",) if route == "callback" else ("appointment_id","approval_id","revision")
        expected = "pending_review" if route == "callback" else "pending_approval"
        if (live["status"] != expected or data.get("status") != expected
                or any(live[k] != data.get(k) for k in keys)):
            return 200, None
        return 200, encode(dict(live, duplicate=data["duplicate"]))

    def stage_amendment(self, send, cid, input_revision, base_revision, approval_id):
        """Explicit agreement bound to a known receipt. No automatic version upgrade."""
        with self.tx() as db:
            row = db.execute("SELECT * FROM requests WHERE cid=?", (cid,)).fetchone()
        require(row and row["phase"] == "review" and row["reason"] == "correction_after_attempt"
                and row["rev"] == input_revision and row["ack"] and not parse(row["ack"]).get("disputed"), "review_required")
        base, item = parse(row["ack"]), parse(row["snapshot"])
        require(item["final"] and not item["callback"] and base["appointment_id"]
                and positive(base_revision) and positive(input_revision)
                and base_revision == base["revision"] and approval_id == base["approval_id"]
                and input_revision > base["input_revision"], "review_required")
        live = self.current(send, cid, base["input_revision"])
        require(live["status"] in ("pending_approval","approved") and live["event_recorded"]
                and all(live[k] == base[k] for k in
                        ("revision","input_revision","approval_id","appointment_id")), "review_required")
        event = "amend:" + hashlib.sha256(encode([cid,input_revision])).hexdigest()
        body = encode(dict(event_id=event, source="vapi-adapter", call_id=cid,
            buyer=item["buyer"], agent=self.agent, listing_ref=item["listing_ref"],
            slots=item["slots"], expected_revision=base_revision, input_revision=input_revision,
            appointment_id=base["appointment_id"], approval_id=approval_id))
        with self.tx() as db:
            cur = db.execute("""UPDATE requests SET body=?,phase='queued',reason='',due=0,
                attempts=0,ack=NULL WHERE cid=? AND rev=? AND phase='review' AND ack=?""",
                (body,cid,input_revision,row["ack"]))
            require(cur.rowcount == 1, "review_required")
