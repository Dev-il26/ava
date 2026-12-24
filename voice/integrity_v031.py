"""Server-only synthetic Voice outbox. Core is the sole hold authority."""
import hashlib
import hmac
import http.client
from datetime import datetime
from uuid import UUID

from adapter import encode, parse, require, signed, string
from review_v03 import REF, ReviewHandoff, _body, _loopback, _revision


def _notice(event, ref, accepted, different):
    require(type(ref) is str and str(UUID(ref)) == ref)
    for raw in (accepted, different):
        require(type(raw) is bytes and 0 < len(raw) <= 16384)
        obj = parse(raw)
        require(obj["event_id"] == event and obj["synthetic"] is True and obj["source"] == "voice")
    require(accepted != different)
    return encode(dict(kind="review_conflict", event_id=event, review_id=ref,
                       accepted_sha256=hashlib.sha256(accepted).hexdigest(),
                       conflict_sha256=hashlib.sha256(different).hexdigest()))


def _state(raw):
    require(type(raw) is bytes and len(raw) <= 16384)
    data = parse(raw)
    require(set(data) == {"revision", "confirmed", "integrity"} and data["confirmed"] is False)
    info = data["integrity"]
    require(type(info) is dict and set(info) == {"held", "reason", "generation", "raised_at"})
    require(type(info["held"]) is bool)
    require(_revision(data["revision"]) > _revision(info["generation"]))
    if info["held"]:
        require(info["reason"] == "delivery_mismatch" and type(info["raised_at"]) is str)
        require(datetime.fromisoformat(info["raised_at"]).utcoffset() is not None)
    else:
        require(info["reason"] is info["raised_at"] is None)
        require(data["revision"] >= info["generation"] + 2)
    return data


class IntegrityHandoff(ReviewHandoff):
    """Use instead of ReviewHandoff. One private database per tenant and source."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        with self._tx() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS notices(
                event TEXT NOT NULL, evidence BLOB NOT NULL, wire BLOB,
                notice BLOB, phase TEXT NOT NULL, attempts INTEGER DEFAULT 0,
                due INTEGER DEFAULT 0, stamp INTEGER DEFAULT 0, response BLOB,
                PRIMARY KEY(event,evidence))""")
            # Old local conflicts have no immutable divergent wire. Never reconstruct one.
            db.execute("""INSERT OR IGNORE INTO notices(event,evidence,phase)
                          SELECT event,evidence,'escalate' FROM conflicts""")

    def receive(self, principal, tenant, credential, raw):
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
        evidence = encode(event)
        try:
            wire = _body(event)
        except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
            wire = None
        with self._tx() as db:
            old = db.execute("SELECT * FROM outbox WHERE event=?", (key,)).fetchone()
            if not old:
                phase = "queued" if wire else "hold_unrepresentable"
                db.execute("INSERT INTO outbox(event,evidence,body,phase) VALUES(?,?,?,?)",
                           (key, evidence, wire, phase))
            elif old["evidence"] != evidence:
                # A variant never goes on the review delivery queue. Leave any
                # attempted original eligible for exact retry to recover its receipt.
                comparable = bool(old["body"] and wire and old["body"] != wire)
                if not old["attempts"] or not old["body"]:
                    db.execute("UPDATE outbox SET phase='hold_conflict' WHERE event=?", (key,))
                elif comparable and old["phase"] == "hold_receipt" and old["attempts"] < 8:
                    db.execute("UPDATE outbox SET phase='retry' WHERE event=?", (key,))
                phase = "pending" if comparable and old["attempts"] else "escalate"
                db.execute("""INSERT OR IGNORE INTO notices(event,evidence,wire,phase)
                              VALUES(?,?,?,?)""", (key, evidence, wire, phase))
        return self.status(key)

    def status(self, event):
        """Trusted snapshot only. Unknown and locally escalated states have no held bit."""
        with self._tx() as db:
            item = db.execute("SELECT phase FROM outbox WHERE event=?", (event,)).fetchone()
            require(item, "unknown_delivery")
            rows = db.execute("SELECT phase,response FROM notices WHERE event=?", (event,)).fetchall()
        phase = item["phase"]
        last = None
        if phase.startswith("hold_") or any(r["phase"] == "escalate" for r in rows):
            phase = "local_escalation"
        elif rows:
            if phase != "acknowledged":
                phase = "receipt_pending"
            elif any(r["phase"] != "observed" for r in rows):
                phase = "notice_pending"
            else:
                last = max((_state(r["response"]) for r in rows), key=lambda s: s["revision"])
                phase = "core_held" if last["integrity"]["held"] else "core_not_held"
        return dict(delivery=phase, last_observed=last, confirmed=False)

    def reconcile(self, event):
        """Explicitly resubmit the last bound notice. Never issues an adjudication."""
        with self._tx() as db:
            require(db.execute("""UPDATE notices SET phase='pending',due=0,attempts=0
                WHERE rowid=(SELECT max(rowid) FROM notices WHERE event=?)
                AND phase='observed' AND notice IS NOT NULL""", (event,)).rowcount,
                "no_observed_notice")
        return self.status(event)

    def _claim(self, now):
        with self._tx() as db:
            row = db.execute("""SELECT n.rowid AS seq,n.*,o.body,o.review_id
                FROM notices n JOIN outbox o USING(event)
                WHERE o.phase='acknowledged' AND n.phase IN ('pending','sending')
                AND n.due<=? AND n.stamp<?
                AND NOT EXISTS (SELECT 1 FROM notices p WHERE p.event=n.event
                    AND p.rowid<n.rowid AND p.phase IN ('sending','pending'))
                ORDER BY n.due,n.rowid LIMIT 1""", (now, now)).fetchone()
            if row is None:
                return None
            try:
                body = _notice(row["event"], row["review_id"], row["body"], row["wire"])
                require(row["notice"] is None or body == row["notice"])
            except (ValueError, TypeError, KeyError):
                db.execute("UPDATE notices SET phase='escalate' WHERE rowid=?", (row["seq"],))
                return False
            db.execute("""UPDATE notices SET notice=?, phase='sending',attempts=attempts+1,
                          stamp=?,due=? WHERE rowid=?""", (body, now, now+60, row["seq"]))
            return row, body

    def drain_one(self, send=_loopback):
        now = int(self.clock())
        claim = self._claim(now)
        if claim is False:
            return "local_escalation"
        if claim is None:
            # Reuse the original byte-preserving lease, signature and receipt checks.
            sent = []

            def deliver(path, headers, raw):
                sent.append(parse(raw)["event_id"])
                return send(path, headers, raw)

            outcome = super().drain_one(deliver)
            if not sent or outcome == "superseded":
                return outcome
            return self.status(sent[0])["delivery"]

        row, body = claim
        path, headers, _ = signed(self.tenant, self._hook, body, now)
        phase, response = "pending", None
        try:
            code, raw = send(path.removesuffix("viewing") + "review-conflict", headers, body)
            if code == 200:
                state = _state(raw)
                response, phase = encode(state), "observed"
            elif code not in (408, 425, 429) and not 500 <= code < 600:
                phase = "escalate"
        except (OSError, http.client.HTTPException):
            pass
        except (ValueError, TypeError, KeyError, OverflowError):
            phase = "escalate"
        attempt = row["attempts"] + 1
        if phase == "pending" and attempt >= 8:
            phase = "escalate"
        with self._tx() as db:
            if response:
                for prior, in db.execute("""SELECT response FROM notices
                        WHERE event=? AND response IS NOT NULL""", (row["event"],)):
                    prev = _state(prior)
                    if (state["revision"] < prev["revision"]
                            or state["integrity"]["generation"] < prev["integrity"]["generation"]
                            or (state["revision"] == prev["revision"] and state != prev)):
                        phase, response = "escalate", None
                        break
            changed = db.execute("""UPDATE notices SET phase=?,response=COALESCE(?,response),due=?
                WHERE rowid=? AND phase='sending' AND attempts=? AND stamp=?""",
                (phase, response, int(self.clock()) + 2**attempt, row["seq"], attempt, now))
            if not changed.rowcount:
                return "superseded"
        return self.status(row["event"])["delivery"]

    def counts(self):
        with self._tx() as db:
            events = [r[0] for r in db.execute("SELECT event FROM outbox")]
        totals = {}
        for event in events:
            label = self.status(event)["delivery"]
            totals[label] = totals.get(label, 0) + 1
        return totals
