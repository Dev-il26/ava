"""One fictional characterization. Exit 2 means policy differences, 1 means incomplete."""
import json
import os
import secrets
import subprocess
import sys
import tempfile
import traceback
from collections import Counter
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "core"))
from app.database import session
from tests import review_lab as lab
from tests.client import act, get, http, opener, send, unique, viewing
from tests.integrity_lab import clear, info, race, transfer
from tests.test_reviews import decide, deliver, dispute, find, headers, key, review
from tests.test_safety import callback_data

P = json.loads((HERE / "policy.json").read_bytes())
ALL = set(P["all_operations"])
ROLES = P["roles"]
RESULTS = {}
PRIVATE = set()
MINE = "open clear active_assignment"
FRESH = MINE + " fresh_revision verified_current viewing"


def allows(role, op, facts):
    rule = ROLES.get(role, {}).get(op)
    return rule is not None and ALL.union(rule) <= facts


def contract():
    with opener.open("http://127.0.0.1:8000/openapi.json", timeout=4) as res:
        paths = json.load(res)["paths"]
    actual = {m.upper()+" "+path for path, route in paths.items() for m in route}
    mapped = {k.replace(" /", " "+P["prefix"]+"/") for k in P["routes"]}
    assert actual == mapped | {"GET /healthz", "GET /readyz"}
    assert P["default"] == "deny" and not ROLES["observer"]
    assert set(ROLES["owner"]) == {"config_read", "config_write"}
    for role, ops in ROLES.items():
        for op, guards in ops.items():
            facts = ALL.union(guards)
            assert allows(role, op, facts)
            assert all(not allows(role, op, facts-{item}) for item in facts)
    assert not allows("reviewer", "assign", ALL | {"open", "clear", "unassigned"})
    assert not allows("dispatcher", "assign", ALL | {"open","clear","unassigned","fresh_revision","routing_scope"})
    assert not allows("adjudicator", "retain_original", ALL | {"held","independent","fresh_revision","fresh_generation"})
    assert not allows("unknown", "detail", ALL)
    assert not any(op in ops for ops in ROLES.values() for op in ("legacy_detail", "legacy_list", "legacy_change"))
    assert set(P["field_caps"]["triage.list"]) == {"opaque_ref","category","age_bucket","held"}
    assert set(P["field_caps"]["held_non_adjudicator"]) == set(P["field_caps"]["triage.list"])
    assert not any("disputed_fields" in fields for fields in P["field_caps"].values())


def record(group, name, agrees):
    assert type(agrees) is bool and (group, name) not in RESULTS
    RESULTS[group, name] = "COMPLIANT" if agrees else "GAP"


def observed(group, name, permitted, role, op, context="", *, foreign=False):
    # One narrow predicate at a time. Facts model the proposed grant, never change runtime.
    assert type(permitted) is bool and role in ROLES and op in {x for ops in P["routes"].values() for x in ops}
    facts = ALL.union(context.split())
    if foreign:
        facts.remove("same_tenant")
    record(group, name, permitted is allows(role, op, facts))


def marked(data, suffix):
    marker = "fiction-" + unique()
    data["buyer"] = dict(full_name=marker, email=marker+"@example.invalid", phone="+190555501"+suffix)
    PRIVATE.update([marker, data["buyer"]["phone"], data["event_id"], data["call_id"]])
    return data


def audit(ref, actor="alice"):
    return review("/"+ref+"/audit", actor)["entries"]


def metrics(actor):
    return http("GET", "/review-metrics", headers=headers(actor))


def exercise():
    contract()
    req = marked(viewing(), "41")
    req["listing_ref"] = "UNIT-" + unique()
    first = send(req)
    assert first["confirmed"] is False
    record(8, "minimal_viewing_receipt", not ({"customer_id","customer_created"} & first.keys()))
    aid = first["appointment_id"]
    v = find(aid)
    rid = v["review_id"]
    cb = marked(callback_data(), "42")
    cid = send(cb, path="callback")["callback_id"]
    d = dispute()
    proposed = "fiction-" + unique()
    d["disputed_fields"][0]["proposed"] = proposed
    receipt = deliver(d)
    mid = receipt["review_id"]
    PRIVATE.update([rid, aid, mid, cid, proposed, d["event_id"], d["call_id"],
                    req["listing_ref"], first["approval_id"], first["customer_id"]])

    # 1. Same tenant, different writer. An open transfer currently needs no assignment.
    unassigned = transfer(v, "bob")
    observed(1, "open_preview", unassigned["current"]["property"] == req["listing_ref"],
             "reviewer", "preview", "open clear fresh_revision verified_current viewing")
    mine = decide(v, "assign", assignee="alice")
    queue = review("?status=all", "bob")["items"]
    other = review("/"+rid, "bob")
    assert other["assignee"] == "alice" and other["review_id"] == rid
    observed(1, "other_queue", any(r["review_id"] == rid for r in queue), "reviewer", "list", "open clear")
    observed(1, "other_detail", True, "reviewer", "detail", "open clear")
    transfer(mine, "bob", 409)
    observed(1, "other_preview", False, "reviewer", "preview", "open clear fresh_revision verified_current viewing")

    # 2. Unique contact and dispute canaries. Hold must actually suppress both.
    observed(2, "other_contact", other["buyer"] == req["buyer"], "reviewer", "contact", "open clear necessary")
    manual = decide(find(mid), "assign", assignee="alice")
    data = review("/"+mid)
    outside = review("/"+mid, "bob")
    record(2, "other_raw_dispute", proposed not in json.dumps(outside))
    assert data["disputed_fields"][0]["proposed"] == proposed
    record(2, "assigned_raw_dispute", not data["disputed_fields"])
    assert deliver(dict(d, reason="other"), expected=409)["confirmed"] is False
    hidden = review("/"+mid)
    assert hidden["integrity"]["held"] and hidden["revision"] > manual["revision"]
    record(2, "held_disputes_masked", hidden["disputed_fields"] == [] and proposed not in json.dumps(hidden))
    observed(2, "held_detail_still_readable", True, "reviewer", "detail", "held")

    # 3. At this checkpoint Bob has zero assignments. Count the actual list and totals.
    entries = audit(rid, "bob")
    assert entries[-1]["assignee"] == "alice"
    observed(3, "other_audit", True, "reviewer", "audit", "open clear redacted")
    totals = metrics("bob")
    assert totals["assigned"] == 1 and len(queue) == 3 and all(r["assignee"] != "bob" for r in queue)
    observed(3, "other_totals", totals["viewing"] == 1, "reviewer", "metrics", "open clear")
    record(3, "visible_count", len(queue) == 0)
    record(3, "audit_no_payload", not any(x in json.dumps(entries) for x in PRIVATE))

    # 4. Existing writer routing is deliberately broader than the proposal.
    c = find(cid)
    a = decide(c, "assign", assignee="alice")
    b = decide(a, "assign", "bob", assignee="bob")
    assert (a["assignee"], b["assignee"]) == ("alice", "bob")
    observed(4, "self_assign", True, "reviewer", "assign")
    observed(4, "self_reassign", True, "reviewer", "reassign")
    decide(b, "resolve", expected=403, resolution="handled")
    observed(4, "other_resolve", False, "reviewer", "resolve", "open clear fresh_revision")
    done = decide(b, "resolve", "bob", resolution="handled")
    observed(4, "assignee_resolve", done["status"] == "resolved", "reviewer", "resolve", MINE+" fresh_revision")
    reopened = decide(done, "reopen")
    observed(4, "writer_reopen", reopened["status"] == "open", "reviewer", "reopen")
    history = audit(c["review_id"])
    record(4, "revision_audit", [(r["revision"], r["actor"], r["action"]) for r in history[1:]] ==
           [(2,"alice","assign"), (3,"bob","assign"), (4,"bob","resolve"), (5,"alice","reopen")])

    # 5. Separate who may win from the concurrency property.
    codes = race(lambda: decide(reopened, "assign", assignee="alice"),
                 lambda: decide(reopened, "assign", "bob", assignee="bob"))
    winner = find(cid)
    record(5, "single_commit", sorted(codes) == [200,409] and winner["revision"] == 6
           and len(audit(c["review_id"])) == len(history)+1)
    observed(5, "unauthorized_claim_won", 200 in codes, "reviewer", "assign")
    decide(reopened, "resolve", winner["assignee"], 409, resolution="handled")
    record(5, "stale_rejected", winner == find(cid))

    # 6. Reassignment is observable. A grant-revocation endpoint does not exist.
    preview = transfer(mine)
    tag = preview["preview_tag"]
    assert preview["simulation_only"] and preview["current"]["property"] == req["listing_ref"]
    observed(9, "assigned_preview", True, "reviewer", "preview", FRESH)
    observed(9, "assigned_copy", transfer(mine, tag=tag) == preview, "reviewer", "copy_check", FRESH+" same_preview")
    buyer = review("/"+rid)["buyer"]
    observed(9, "assigned_contact", buyer == req["buyer"], "reviewer", "contact", MINE+" necessary")
    moved = decide(mine, "assign", assignee="bob")
    assert moved["assignee"] == "bob"
    former = review("/"+rid)
    observed(6, "former_contact", former["buyer"] == buyer, "reviewer", "contact", "open clear necessary")
    transfer(mine, code=409, tag=tag)
    transfer(moved, code=409)
    transfer(moved, "bob", 409, tag=tag)
    record(6, "stale_copy_and_former_preview_denied", moved["revision"] > mine["revision"])
    observed(6, "tag_not_portable", False, "reviewer", "copy_check", FRESH)
    fresh = transfer(moved, "bob")["preview_tag"]
    PRIVATE.update([tag, fresh, unassigned["preview_tag"]])
    assert send(dict(req, listing_ref="FICTION-CHANGED"), expected=409)["confirmed"] is False
    held = review("/"+rid, "bob")
    assert held["integrity"]["held"] and held["assignee"] is None
    record(2, "held_contact_masked", held["buyer"] is held["listing_ref"] is held["starts_at"] is None
           and held["call_id"] == "withheld")
    transfer(moved, "bob", 409, tag=fresh)
    transfer(held, "bob", 409)
    record(6, "held_transfer_denied", held["revision"] > moved["revision"])

    # 7. Owner access is a separate contract in the frozen application.
    observed(7, "owner_config", bool(http("GET", "/integrations")), "owner", "config_read")
    http("GET", "/reviews", expected=401)
    observed(7, "owner_review_denied", False, "owner", "list")
    observed(7, "owner_queue", any(x["id"] == aid for x in http("GET", "/queue")), "owner", "legacy_list")
    observed(7, "owner_held_buyer", get(aid)["customer"]["email"] == buyer["email"], "owner", "legacy_detail")
    observed(7, "owner_callbacks", http("GET", "/callbacks")[0]["buyer"] == cb["buyer"], "owner", "legacy_list")
    observed(7, "owner_callback", http("GET", "/callbacks/"+cid)["buyer"] == cb["buyer"], "owner", "legacy_detail")
    separate = send(marked(viewing(), "43"))
    changed = act(separate, "decline")
    assert changed["confirmed"] is False
    observed(7, "owner_action", changed["status"] == "declined", "owner", "legacy_change")

    roles(d, receipt, held, mid, req, c["review_id"])
    boundaries(rid, aid)


def roles(d, receipt, held, mid, req, cb_ref):
    # 8. Scope the observer, signing credentials and tenant adjudicator separately.
    observer = review(actor="observer")
    assert observer["can_decide"] is False
    observed(8, "observer_list", bool(observer["items"]), "observer", "list")
    observed(8, "observer_contact", bool(review("/"+cb_ref, "observer")["buyer"]), "observer", "contact")
    observed(8, "observer_audit", bool(audit(mid, "observer")), "observer", "audit")
    observed(8, "observer_metrics", metrics("observer")["manual_review"] == 1, "observer", "metrics")
    decide(held, "assign", "observer", 403, assignee="alice")
    transfer(held, "observer", 403)
    observed(8, "observer_action", False, "observer", "assign")
    observed(8, "observer_preview", False, "observer", "preview")
    review(actor="adjudicator", expected=401)
    observed(8, "adjudicator_queue", False, "adjudicator", "list")
    state = info(mid)
    assert state["integrity"]["held"] and set(state) == {"revision","integrity","confirmed"}
    observed(8, "unassigned_integrity", True, "adjudicator", "integrity", "held independent")
    clear(mid, state, 401, "alice")
    observed(8, "reviewer_clear", False, "reviewer", "retain_original")
    cleared = clear(mid, state)
    observed(8, "unassigned_disposition", not cleared["integrity"]["held"], "adjudicator",
             "retain_original", "held independent fresh_revision fresh_generation")
    record(8, "clear_no_approval", cleared["confirmed"] is False and find(mid)["status"] == "open")
    review(actor="hook", expected=401)
    observed(8, "hook_read", False, "review_hook", "list")
    send(req, secret=key("hook"), expected=401)
    observed(8, "review_hook_viewing", False, "review_hook", "viewing")
    deliver(dict(d, source="other"), expected=422)
    observed(8, "wrong_source", False, "review_hook", "exception", "signed")
    retry = deliver(d)
    assert retry["duplicate"] and retry["review_id"] == mid
    observed(8, "voice_receipt", set(receipt) == {"review_id","event_id","duplicate","confirmed"},
             "review_hook", "exception", "source_bound signed voice")
    other = dict(marked(callback_data(), "44"), source="local-adapter")
    accepted = send(other, path="callback")
    observed(8, "general_hook_second_source", bool(accepted["callback_id"]), "intake_hook", "callback", "signed")


def boundaries(rid, aid):
    # 9. Distinct positive Cedar fixture, mismatched credentials and foreign records.
    own = marked(callback_data(), "45")
    ref = send(own, "cedar", path="callback")["callback_id"]
    queue = review(business="cedar")["items"]
    assert len(queue) == 1 and queue[0]["callback_id"] == ref
    record(9, "tenant_queue", rid not in json.dumps(queue) and aid not in json.dumps(queue))
    http("GET", "/reviews", business="cedar", headers=headers(), expected=401)
    observed(9, "foreign_credential", False, "reviewer", "list", MINE, foreign=True)
    review("/"+rid, business="cedar", expected=404)
    review("/"+rid+"/audit", business="cedar", expected=404)
    observed(9, "foreign_detail", False, "reviewer", "detail", MINE, foreign=True)
    observed(9, "foreign_audit", False, "reviewer", "audit", MINE+" redacted", foreign=True)
    deliver(dispute(), business="cedar", secret=key("hook"), expected=401)
    observed(9, "foreign_submission", False, "review_hook", "exception", "source_bound signed voice", foreign=True)
    with session("harbour", readonly=True) as db:
        assert [r["version"] for r in db.execute("SELECT version FROM schema_migrations ORDER BY 1")] == [1,2,3,4]
        assert not db.execute("SELECT FROM confirmation_checks").fetchall()
        assert not db.execute("SELECT FROM appointments WHERE status='confirmed'").fetchall()


def run():
    if not __debug__ or os.geteuid() == 0 or sys.platform != "linux":
        raise SystemExit("Use non-root Linux with assertions enabled")
    assert " 17." in subprocess.check_output(["postgres", "--version"], text=True)
    os.chdir(lab.ROOT)
    for port in (lab.PORT, 8000):
        lab.available(port)
    with tempfile.TemporaryDirectory(prefix="ava-sec02a-", dir="/tmp") as tmp:
        folder = Path(tmp)
        env = {k: os.environ[k] for k in ("PATH","PYTHONTZPATH","LD_LIBRARY_PATH") if k in os.environ}
        env.update(PGHOST=lab.HOST, PGPORT=str(lab.PORT), PGUSER="postgres", PGDATA=str(folder/"pg"),
                   AVA_DB_HOST=lab.HOST, AVA_DB_PORT=str(lab.PORT), AVA_DISPOSABLE_FIXTURES="yes",
                   HARBOUR_REVIEW_TRANSFER="alice,bob")
        for name in ["PGPASSWORD","AVA_DB_PASSWORD","N8N_DB_PASSWORD"] + [
            t+"_"+role for t in ("HARBOUR","CEDAR") for role in
            ("OWNER","HOOK","REVIEW_ALICE","REVIEW_BOB","REVIEW_OBSERVER","REVIEW_ADJUDICATOR","REVIEW_HOOK")]:
            env[name] = secrets.token_hex(32)
            PRIVATE.add(env[name])
        with patch.dict(os.environ, env, clear=True):
            lab.run("initdb","--encoding=UTF8","--locale=C","--auth=scram-sha-256","-U","postgres",
                    "--pwfile=/dev/stdin",input=(env["PGPASSWORD"]+"\n").encode())
            with (folder/"pg/postgresql.conf").open("a") as f:
                print(f"listen_addresses='127.0.0.1'\nunix_socket_directories=''\nport={lab.PORT}",file=f)
                print("log_min_error_statement=panic\nlog_parameter_max_length_on_error=0",file=f)
            with lab.database(folder):
                for step in ("bootstrap","001","002","003","004"):
                    lab.migrate(step)
                with lab.api(folder):
                    exercise()
        log = (folder/"api.log").read_text()
        entries = [json.loads(line) for line in log.splitlines()]
        assert entries and all(set(x) == {"time","request_id","method","route","status","ms","error"}
                               and x["status"] < 500 for x in entries)
        log += (folder/"database.log").read_text()
        assert all(x not in log for x in PRIVATE | {"Bearer ", "preview_tag", "FICTION-CHANGED"})
    assert not folder.exists()
    for port in (lab.PORT, 8000):
        lab.available(port)
    assert {g for g, _ in RESULTS} == set(range(1,10))
    print("PG17/004 | redaction checks clean | storage removed | ports free")
    print("HTTP", sorted(Counter(x["status"] for x in entries).items()))
    for group, capabilities in P["unsupported"].items():
        for name in capabilities:
            RESULTS[int(group), name] = "UNSUPPORTED"
    for group in range(1,10):
        for outcome in ("COMPLIANT", "GAP", "UNSUPPORTED"):
            names = [k for (g,k), v in RESULTS.items() if g == group and v == outcome]
            if names:
                print(group, outcome, *names)
    counts = Counter(RESULTS.values())
    print("TOTAL", dict(counts))
    return 2 if counts["GAP"] or counts["UNSUPPORTED"] else 0


if __name__ == "__main__":
    try:
        sys.exit(run())
    except Exception as error:
        print("INCOMPLETE", type(error).__name__, [(Path(t.filename).name, t.lineno)
              for t in traceback.extract_tb(error.__traceback__)])
        sys.exit(1)
