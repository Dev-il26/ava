"""AVA-BENCH-01. A supervised fictional packet, with optional manual comparison."""
import hashlib
import os
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "buyer-exception"))
from compare import Blocked, compare, eligible, instant, require

# Original packet bytes and normalized manual transcript. Neither populates an input.
SEALS = {
    "elm": ("296dcd723c8b137f97ee8ec019dfd3a7019d1115ecb1ca5e72829b2a6059a526",
            "2d00e1c228928a5070863bfa5de833e1b339af3fc1383b5cb95ad9e800f45ce6"),
    "reed": ("c260a3d1afd131a337269860d6f68915e53c06fcd343d44d39d892a96353c157",
             "93b903ee8e373b60eb4b4b88157926dd2b647653245e86439f9173f3093620a0"),
    "ash": ("95008e298e767b02acb10259b3cea41c2f9034cbad41ee94acbf46f5b06093e8",
            "b8eefaa1ff2376a78af379404221a728f74322c91c29e7cce592ccf611a210f4"),
    "pine": ("cd59a66a2cc8543e60512d56759ac3f95d4e1f15b6e23ed654f22436719cc147",
             "53dedc86ef3c2f347b5b834fb08441d6af7133404131cdd19ede30db89810d9b"),
}
STOP = "STOP. Check the original records and permissions. No comparison or transfer."
AS_OF = "2032-02-02T12:00:00-05:00"


def slot(value):
    return "2032-" + value.replace("/", "T") + ":00-05:00"


def ask(prompt):
    print(prompt, flush=True)
    line = sys.stdin.buffer.readline(161)
    if not line.endswith(b"\n") or len(line) > 160:
        raise EOFError
    require(all(32 <= c <= 126 for c in line[:-1]))
    return line.decode("ascii").split()


def packet(code, link, actor):
    row = eligible(link, actor)
    # Both arms include original messages. Only the lab's history reader may open them.
    require(row["listing_ref"] and instant(row["starts_at"]))
    require(code in SEALS and link.case == code and link.request_revision == 2)
    data = (HERE / (code + ".md")).read_bytes()
    require(hashlib.sha256(data).hexdigest() == SEALS[code][0])
    return data.decode("utf8")


def collect(code, binding):
    labels = ("Link    team change revision issued CRM-ID showing-ID",
              "CRM     team change record revision taken property unit slot",
              "Showing team change record revision taken property unit slot")
    lines = []
    for prompt, count in zip(labels, (6, 8, 8)):
        fields = ask(prompt)
        require(len(fields) == count and "?" not in fields)
        lines.append(" ".join(fields))
    # A fixed exercise truth check prevents swapping a decoy or 'fixing' stale evidence.
    require(hashlib.sha256("\n".join(lines).encode()).hexdigest() == SEALS[code][1])
    team, change, revision, issue, crm, showing = lines[0].split()
    require(team == binding.tenant and int(revision) == binding.request_revision)
    link = replace(binding, case=change, crm=crm, showing=showing, effective=slot("02-02/" + issue))
    snapshots = {"synthetic": True}
    for source, line in zip(("crm", "showing"), lines[1:]):
        tenant, case, record, rev, taken, prop, unit, start = line.split()
        snapshots[source] = [dict(tenant=tenant, case=case, source=source, record=record,
                                  request_revision=int(rev), captured_at=slot("02-02/" + taken),
                                  fields=dict(property=prop, unit=unit, time=slot(start)),
                                  checked=["property", "unit", "time"])]
    return link, snapshots


def session(bindings, actor):
    print("Fictional only. Facilitator enters verified facts. Enter ? to stop.", flush=True)
    for _ in range(16):
        try:
            command = ask("Method and card, or end")
            if command == ["end"]:
                return
            require(len(command) == 2 and command[0] in ("A", "B") and command[1] in bindings)
            method, code = command
            binding = bindings[code]
            print(packet(code, binding, actor), flush=True)
            if method == "A":
                print("Use your usual authorized workflow. Record the decision on paper.", flush=True)
            else:
                link, snapshots = collect(code, binding)
                print(compare(link, actor, snapshots, AS_OF), flush=True)
        except Blocked:
            print(STOP, flush=True)
        except EOFError:
            print(STOP, flush=True)
            return


if __name__ == "__main__":
    if len(sys.argv) != 1 or not __debug__ or os.geteuid() == 0 or sys.platform != "linux":
        raise SystemExit("Use non-root Linux Python with assertions and no arguments.")
    import signal
    import traceback
    from private_lab import run

    def cancel(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, cancel)
    try:
        run(session, packet, slot)
    except KeyboardInterrupt:
        sys.exit("Stopped by facilitator.")
    except Exception as error:
        print("FAIL", type(error).__name__, [(Path(t.filename).name, t.lineno)
              for t in traceback.extract_tb(error.__traceback__)], file=sys.stderr)
        sys.exit(1)
