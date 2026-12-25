# AVA-DEMO-01 | Offline owner walkthrough

25 December 2026 ET · Showing · Tested · C$0

Open [AVA-Owner-Demo-v0.3.1.html](AVA-Owner-Demo-v0.3.1.html) directly in a browser. Pick an inquiry, then try Preview transfer → Simulate conflict → Escalate for review → Retain original & clear hold → Simulate source refresh → Mark reviewed. Reset all restores the original six cases.

Parent `871624e1b51e6f9a826617fdcf85503dd762a7d4`. Adapted the queue styling, status language and fictional cases from showing/workspace/workspace.css and showing/connected/{README.md,index.html,desk.js,lab.py}. Main rules and register read at `d458f1a2c2f57c267e75bf7c669e7aa350a7b4e3`. No merge. The missing-check example replaces the second held case in the headed lab. Role changes and checks are illustrative local steps.

HTML SHA-256 `6cb186c5aa8b7310e19683967c044cf227ae24bb8206a87f0c0464563d63a3f9`

## File entry check

One targeted Playwright run in Linux headless Chromium 143.0.7499.0. Two viewport groups passed, zero failed. Opened the exact download via file:// at 1360×880 and 390×844. Inspected both layouts. No horizontal overflow. Both loads requested only their own HTML. Zero subrequests, external requests or page errors. Local and session storage remained empty.

- Desktop verified current Unit 4 vs SUPERSEDED Unit 3, clearing the preview on conflict, locked approval and transfer, separate simulated adjudication, source refresh, pending review, unknown unit, terminal cancellation and reset.
- Mobile verified the conflict sequence, pending review, callback handling and reopening, missing permission, comparison instructions and reset. Customer confirmed=false remained visible in the header for every tested state.

No real clipboard, intake, API, credentials, CRM, provider or booking activity. Safari, Mac Chrome, physical devices, connected suites and human timing were not run. The optional six-task comparison is instructional only. No security or ROI claim.
