# AVA-BENCH-01 | Run a fictional buyer change

**Private facilitator guide · Two matched pairs · Human comparison NOT RUN**

The coordinator has to find the right two records, decide whether they are usable and tell a realtor what still needs checking. Only the facilitator operates the lab. No credentials, accounts, client information, contact or changes to outside systems.

## Start here

Use the existing isolated non-root Linux lab, Core dependencies, Toronto timezone data and PostgreSQL 17 tools on PATH. Keep Python assertions enabled. Use a clock before the February 2032 visits, free loopback ports 56437 and 8000 and a private terminal without recording. From the repository root run

```sh
python -B integration/benchmark-rehearsal/rehearse.py
```

1. Wait for `Method and card, or end`. Use one assigned card per sitting. Type `A elm` for ordinary work or `B elm` for ordinary work plus AVA, substituting the assigned lowercase code. Do not run both on the same card for one participant.
2. Show just the assigned original packet. For paper use, separate its message, CRM and showing extracts and keep both extracts unmarked. Each contains a plausible second record. Give both methods exactly the same source access. No selected rows, joined inputs, prepared transcript or answer sheet. Never share the repository with a participant.
3. **A** uses the strongest permitted usual workflow. **B** adds the actual comparator. In B the facilitator types the facts the participant locates, including both record IDs and the evidence on each original row. Nothing is pasted from the test driver. Do not coach or correct the choices. If evidence is missing enter `?` at any facts prompt. Stop on uncertainty.
4. Have the participant write the action, verification and intended destination or safe stop on paper. The facilitator shows the generated comparison only in B. Never act on it. Type `end` at the method prompt. Wait for both checks and removal. Close the private terminal and discard its scrollback before another sitting.

[ELM](elm.md) · [REED](reed.md) · [ASH](ash.md) · [PINE](pine.md) are the four participant cards. Keep [scoring](FACILITATOR.md), [technical evidence](verification.md) and all code out of view.

## Enter facts in B

Use a single line per prompt, separated by spaces. The first word printed on each prompt names the line. **Do not type that label.** Copy spelling, case, leading zeros and individual units from the originals. `issued` and `taken` are HH:MM on February 2. `slot` is MM-DD/HH:MM. All times are Toronto, 2032, UTC-05:00. The exercise clock is fixed at noon on February 2.

| Prompt | Enter in this order |
| --- | --- |
| Link | team, change, revision, issued, chosen CRM record ID, chosen showing record ID |
| CRM | team, change, record ID, revision, taken, property, unit, slot |
| Showing | team, change, record ID, revision, taken, property, unit, slot |

A stop gives no correct replacement. Reopen the originals and count the whole fallback. If a transcription needs another attempt, re-enter the same method and card from scratch and retain the first failure. No new evidence is available for an expired capture. At most 16 method prompts, up to 160 bytes per line including newline. EOF and oversized lines end the sitting. Ctrl+C at the prompt also exits. If startup fails, check prerequisites and port availability without stopping other services. Do not proceed without successful teardown.

## What the lab supplies

Only setup submits signed fictional events. The actual review is bound by the Core receipt. The fixed Harbour history reader must pass the authenticated review gate before a packet opens. The lab verifies original card bytes and a checksum of the complete normalized transcription for that variant. This rejects substitutions, including fabricated freshness. The checksum cannot supply a missing fact. B builds the link and snapshots from the entered values and calls [the frozen comparator](../buyer-exception/compare.py). Only eligible evidence reaches preview and tagged recheck. No saved drafts, decisions or writes.

These are static fictional source sheets. Finding and entering facts takes work, but obtaining vendor access, exporting records and proving a cross-system identity, revision, timestamp or observation are unresolved. The sealed exercise assumes a known correct transcription and a prepared receipt binding. It can reject an otherwise plausible typo that a real system might miss. The lab cannot establish actual acquisition cost, proof of authorization, market demand or time savings.
