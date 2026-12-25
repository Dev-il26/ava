"""Facilitator only. Drive the normal command over stdin, without importing it."""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Independent test transcriptions. Never an input source for a participant round.
INPUTS = {
    "elm": """harbour k57 2 11:50 c82 s36
harbour k57 c82 2 11:56 DEMO-UNIT-4 3 02-04/10:30
harbour k57 s36 2 11:58 DEMO-UNIT-3 4 02-03/14:00""",
    "reed": """harbour m26 2 11:49 c37 s81
harbour m26 c37 2 11:55 DEMO-UNIT-3 4 02-06/09:30
harbour m26 s81 2 11:57 DEMO-UNIT-4 3 02-05/13:00""",
    "ash": """harbour d83 2 11:50 c46 s59
harbour d83 c46 2 11:55 DEMO-UNIT-4 4 02-10/11:00
harbour d83 s59 2 11:47 DEMO-UNIT-4 4 02-10/11:00""",
    "pine": """harbour w19 2 11:34 c95 s27
harbour w19 c95 2 11:54 DEMO-UNIT-3 3 02-12/14:30
harbour w19 s27 2 11:38 DEMO-UNIT-3 3 02-12/14:30""",
}
CURRENT = {
    "elm": ("DEMO-UNIT-4 · Unit 4 · Feb 4, 2032 · 10:30 AM", "DEMO-UNIT-3 · Unit 3 · Feb 3, 2032 · 2:00 PM"),
    "reed": ("DEMO-UNIT-3 · Unit 3 · Feb 6, 2032 · 9:30 AM", "DEMO-UNIT-4 · Unit 4 · Feb 5, 2032 · 1:00 PM"),
}


def main():
    assert __debug__
    turns = [cmd for code, text in INPUTS.items() for cmd in ("A "+code, "B "+code+"\n"+text)]
    turns.extend(["A unknown", "B elm\n?", "B elm\nharbour k57 2 11:50 c82",
                  "B elm\n"+INPUTS["elm"].replace("c82", "c28"),
                  "B elm\n"+INPUTS["elm"].replace("harbour", "cedar"),
                  "B ash\n"+INPUTS["ash"].replace("11:47", "11:59"),
                  "B reed\n"+INPUTS["reed"].replace("3 4 02-", "3 3 02-"), "end"])
    result = subprocess.run([sys.executable, "-B", str(HERE/"rehearse.py")],
                            input="\n".join(turns)+"\n", text=True, capture_output=True)
    print(result.stderr, end="")
    assert result.returncode == 0
    parts = result.stdout.split("Method and card, or end\n")[1:]
    assert len(parts) == len(turns) and parts[-1] == ""
    for i, code in enumerate(INPUTS):
        original = (HERE/(code+".md")).read_text()
        a, b = parts[2*i:2*i+2]
        assert a == original + "\nUse your usual authorized workflow. Record the decision on paper.\n"
        assert b.startswith(original+"\nLink ") and b.count("Customer confirmation: **No**") == 1
        body = b.split("Showing team change record revision taken property unit slot\n")[1]
        if code in CURRENT:
            now, old = CURRENT[code]
            current, prior = body.split("**Superseded, do not use** · Revision 1")
            assert "**Current buyer request** · AVA revision 2" in current
            assert now+" (UTC-05:00)" in current and old+" (UTC-05:00)" in prior
            assert "| CRM | Matches | **Different** | Matches |" in current
            assert "| Showing system | **Different** | Matches | **Different** |" in current
            assert current.count("**Different**") == 3 and "rechecked with Core" in body
        else:
            assert body.startswith("# Comparison paused\n\n**Showing system snapshot stale.")
            assert "Details withheld" in body and not any(
                x in body for x in ("DEMO-", "Unit ", "2032", "Superseded", "Matches", "Different"))
        print("PASS", code, "same raw pack A/B,", "three differences" if code in CURRENT else "stale stop")
    for output in parts[8:-1]:
        assert output.endswith("STOP. Check the original records and permissions. No comparison or transfer.\n")
        assert "Buyer viewing change" not in output and "rechecked" not in output
    assert "DEMO-" not in parts[8]
    assert not any(v in result.stdout for v in ("Bearer ", "preview_tag", "WITHHELD-CONFLICT",
                                               "appointment_id", "review_id", "example.invalid", "5550142"))
    print("PASS unknown card, unknown input, missing ID, decoy, tenant swap, edited capture and unit refused")
    assert "four access stops" in result.stderr and "queues 22 previews 2 tags 2" in result.stderr
    assert "34 table sets unchanged | 5 tasks | logs clean" in result.stderr
    assert "Private lab removed and both ports released." in result.stderr
    print("PASS held review, current-only, observer and foreign key stopped before packet release")
    print("PASS read-only state, trace counts, canaries and private teardown")


if __name__ == "__main__":
    main()
