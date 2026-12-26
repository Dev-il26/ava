"""AVA-QA-01B. One private facilitator round. No answer key or transcript file."""
import hashlib
import os
import signal
import sys
import traceback
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path

CARDS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CARDS.parent))
from rehearse import AS_OF, STOP, ask, slot
from compare import Blocked, NOTICE, compare, eligible, instant, location, require

SEALS = {
    "maple": "c05e1726fdff14f6b944703631e66f32f92aebb909164018623952e8e2613278",
    "harbour": "4ef3a5198241b586a54385d69952112d0a47a4d7f2493cf02ea8133065534e74",
}


def packet(code):
    data = (CARDS / (code + ".md")).read_bytes()
    require(hashlib.sha256(data).hexdigest() == SEALS[code])
    card = data.decode("utf8")
    lines = card.splitlines()

    # Only the two byte-pinned formats are accepted. Line numbers are one-based.
    def field(n):
        return lines[n - 1].split(": ", 1)[1]

    def stamp(n):
        raw = field(n).split(" EST (UTC-05:00, America/Toronto)")[0]
        t = datetime.strptime(raw.replace(".", ""), "%A, %B %d, %Y, %I:%M %p")
        require(t.year == 2032)
        return t.strftime("%m-%d/%H:%M")

    def row(n):
        return [field(n), field(n+1).split()[0], field(n+2), field(n+3),
                stamp(n+4), field(n+7), field(n+8), stamp(n+9)]

    # Sealed source for fixture setup and independent transcription checks only.
    facts = dict(link=[field(27), stamp(28)], instruction=row(33), crm=row(48),
                 showing=row(63), prior=[field(93), field(94), stamp(95),
                                         field(98), field(99), stamp(100)])
    require(AS_OF == "2032-02-02T12:00:00-05:00")
    require(facts["prior"][1] == "2" and facts["instruction"][1] == "3")
    require(field(38) == field(96) and field(39) == field(97))
    issued = instant(slot(facts["link"][1]))
    now = instant(AS_OF)
    require(instant(slot(facts["prior"][2])) < issued <= now)
    for name in ("instruction", "crm", "showing"):
        record = facts[name]
        require(record[2:4] == ["3", facts["link"][0]])
        require(issued <= instant(slot(record[4])) <= now)
        require(now - instant(slot(record[4])) <= timedelta(minutes=15))
    return card, facts


def collect(facts, binding):
    prompts = {
        "link": "Link | case issued",
        "instruction": "Instruction | ID buyer-rev linked-rev case captured property unit start",
        "crm": "CRM | ID local-R# linked-rev case captured property unit start",
        "showing": "Showing | ID local-R# linked-rev case captured property unit start",
        "prior": "Earlier request | ID buyer-rev received property unit start",
    }
    entered = {}
    print("Use MM-DD/HH:MM (24-hour Toronto) for every timestamp. ? stops.", flush=True)
    for name, label in prompts.items():
        values = ask(label)
        require(len(values) == len(facts[name]) and "?" not in values)
        # Leave the two external record IDs for the comparator's identity gate.
        start = 1 if name in ("crm", "showing") else 0
        require(values[start:] == facts[name][start:])
        entered[name] = values

    case, issued = entered["link"]
    link = replace(binding, case=case, effective=slot(issued))
    snapshots = {"synthetic": True}
    for source in ("crm", "showing"):
        record, local_rev, linked, case_id, capture, prop, unit, start = entered[source]
        # Source-local R labels were checked above. Only linked buyer revisions go to EXC.
        snapshots[source] = [dict(tenant=binding.tenant, case=case_id, source=source,
                                  record=record, request_revision=int(linked),
                                  captured_at=slot(capture), checked=["property", "unit", "time"],
                                  fields=dict(property=prop, unit=unit, time=slot(start)))]
    return link, snapshots


def round_trip(method, code, facts, binding, actor):
    # Authorize both arms before displaying any record, including the earlier request.
    row = eligible(binding, actor)
    require(row["source_status"] == "pending_approval" and binding.request_revision == 3)
    projection = actor.read(binding)
    require(projection["revision"] == binding.review_revision and projection["simulation_only"] is True)
    require(projection["prior_status"] == "superseded")
    for name, part, revision in (("instruction", "current", 3), ("prior", "prior", 2)):
        place = location(projection[part], revision)
        prop, unit, start = facts[name][-3:]
        require((place["property"], place["unit"]) == (prop, unit))
        require(instant(place["time"]) == instant(slot(start)))
    card, fresh = packet(code)
    require(fresh == facts and actor.read(binding, projection["preview_tag"]) == projection)
    print(card, flush=True)
    if method == "A":
        print("Record your decision and reasoning on paper. No comparison requested.")
        return 0
    try:
        link, snapshots = collect(facts, binding)
        require(packet(code)[1] == facts)
    except (Blocked, EOFError):
        print(STOP)
        return 2
    result = compare(link, actor, snapshots, AS_OF)
    require(result.endswith(NOTICE))
    if result.startswith("# Comparison paused"):
        print(result)
        return 2
    require(all(snapshots[k][0]["record"] == getattr(link, k) for k in ("crm", "showing")))
    require("**Superseded, do not use** · Revision 2" in result and "AVA revision 3" in result)
    print(result)
    return 0


def cancel(*_):
    raise KeyboardInterrupt


if __name__ == "__main__":
    if (len(sys.argv) != 3 or sys.argv[1] not in ("A", "B") or sys.argv[2] not in SEALS
            or not __debug__ or os.geteuid() == 0 or sys.platform != "linux"):
        sys.exit("Non-root Linux with assertions: python -B run.py A|B maple|harbour")
    signal.signal(signal.SIGTERM, cancel)
    try:
        from sandbox_lab import run
        method, code = sys.argv[1:]
        _, source = packet(code)
        sys.exit(run(source, lambda link, actor: round_trip(method, code, source, link, actor)))
    except (Blocked, KeyboardInterrupt):
        sys.exit(STOP)
    except Exception as exc:
        print("STOP", type(exc).__name__, [(Path(t.filename).name, t.lineno)
              for t in traceback.extract_tb(exc.__traceback__)], file=sys.stderr)
        sys.exit(1)
