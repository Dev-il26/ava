# AVA-PITCH-02 | Recorded buyer correction

25 December 2026 ET · Showing · Tested privately · C$0

Open [AVA-Buyer-Correction-Replay.html](AVA-Buyer-Correction-Replay.html) directly. Base `44d98be23438f9e4b1391bc4ca07409f25117b7b`. Read rules and register from private main `19aa0c8ec9abfd8406017f35d6268c735e568337` without merging. Sources are [the generated report](../../integration/buyer-exception/SAMPLE.md), [fixture](../../integration/buyer-exception/fixture.json), [clock and original request](../../integration/buyer-exception/gate.py) and [disclosure contract](../../integration/buyer-exception/CONTRACT.md). Only the field verdicts are displayed for the two source snapshots.

## Observable checkpoints

1. Request shows original Unit 3, Feb 3 at 2 PM, superseded by Unit 4, Feb 4 at 10:30 AM.
2. Compare records shows property / unit / time. CRM at 11:57 AM reads Matches / Different / Matches. Showing system at 11:59 AM reads Different / Matches / Different. Both refer to request revision 2.
3. Reveal recorded report shows the noon check, human verification steps, customer confirmation No and no authorization or changes. Expand original text to inspect the exact Markdown. Back, Reset and Replay return to the expected stage.

## File check

Caption-only rerun · Chromium file:// at 1360×880 and 390×844 passed 2/2. Request caption reads “Toronto time (UTC-05:00)”. Compare → Reveal → original text matched SAMPLE.md byte for byte. Only the local HTML loaded. The wider checks below apply to the parent commit.

Linux · Node 24.24.0 · Playwright 1.62.1 · headless Chromium 143.0.7499.0 · **2 viewport groups passed, 0 failed, 0 skipped**. Commands used from the isolated source root, with the existing browser path supplied via CHROMIUM_PATH and a temporary, uncommitted Playwright driver on stdin.

```sh
CHROMIUM_PATH="$CHROMIUM_PATH" node < /tmp/ava-pitch02-check-166.js
sha256sum demo/buyer-exception/AVA-Buyer-Correction-Replay.html integration/buyer-exception/SAMPLE.md
```

Both file:// paths through the replay passed at 1360×880 (mouse) and 390×844 (touch), including arrow keys and Enter. Each loaded only the HTML. Zero external requests, console/page errors or horizontal overflow. Empty cookies, local/session storage and IndexedDB. The driver independently derived six verdicts from fixture fields and offset-aware instants, checked Toronto capture times under a Vancouver browser clock, compared both rendered tables and checked every non-table report line. The expanded source matched SAMPLE.md byte for byte.

- Corrected HTML · 15,702 bytes · SHA-256 `49523785429bab6e9931c678ec2e422f0d588e255d06e105bb29784abc941ed2`
- Expanded report and SAMPLE.md SHA-256 `a2e6516d0cffbe211c0410772036703000c30795379e5a169d60a87d96c13e37`

The 90 seconds describe presentation pacing. No product, database, security or blind benchmark run. No human timing, market validation, live comparison, OS clipboard or physical-device result.
