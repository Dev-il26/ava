# Receiving to Credit: Test Evidence

Tested: 2026-12-25 19:29 EST (America/Toronto), 2026-12-26T00:29:28Z. Final safety fix retested; earlier cases retained where unchanged.
File tested: `Receiving_to_Credit_Blueprint_Calculator.html` (394 lines, 22,656 bytes).
Method: extracted the inline `<script>` from the HTML and ran its `computeROI` function in Node v24.22.1. No formulas were replicated separately; the shipped function was executed. Exit code 0, all assertions PASS.

## Logic test cases and actual outputs

### 1. Blank inputs, hypothetical fee default C$3,500
Input: all zero/blank, fee 3500.
Output: exceptions 0, minutesSaved 0, labourSaving 0, lossSaving 0, gross 0, toolCost 0, netMonthly 0, paybackMonths null, paybackText "Not achievable at these inputs", netYear1 -3500.
Assertions: PASS blank net 0; PASS blank payback not achievable; PASS blank netYear1 -3500.

### 2. Hypothetical example (button values)
Input: volume 300, exceptionRate 10%, minutes 30, hourly C$40, labourReduction 40%, verifiedLoss C$500, lossReduction 40%, toolCost C$50, fee C$3,500.
Output: exceptions 30, minutesSaved 360, labourSaving C$240, lossSaving C$200, gross C$440, toolCost C$50, netMonthly C$390, paybackMonths 8.974358974358974, paybackText "9.0 months", netYear1 C$1,180.
Hand check: 300 x 10% = 30 exceptions; 30 x 30 min x 40% = 360 minutes saved; 360/60 x C$40 = C$240 labour; C$500 x 40% = C$200 loss; gross C$440; net C$440 - C$50 = C$390; payback 3500/390 = 8.97, shown 9.0 months; net year 1 = 390 x 12 - 3500 = C$1,180.
Assertions: PASS example exceptions 30; PASS minutesSaved 360; PASS labour 240; PASS loss 200; PASS gross 440; PASS net 390; PASS payback 9.0; PASS netYear1 1180.

### 3. Negative net monthly
Input: volume 100, exceptionRate 5%, minutes 10, hourly C$30, labourReduction 10%, verifiedLoss 0, lossReduction 0%, toolCost C$200, fee C$3,500.
Output: exceptions 5, minutesSaved 5, labourSaving C$2.50, lossSaving 0, gross C$2.50, netMonthly C$-197.50, paybackMonths null, paybackText "Not achievable at these inputs", netYear1 C$-5,870.
Assertions: PASS negative net; PASS negative payback text. No negative payback months are shown.

### 4. Reduction above 100% (now rejected, not capped)
Input: volume 100, exceptionRate 10%, minutes 60, hourly C$60, labourReduction 150%, verifiedLoss C$1,000, lossReduction 150%, toolCost 0, fee C$3,500.
Output after safety fix: valid false, errors for labourReduction and lossReduction (must be between 0 and 100), netMonthly null, paybackText "Invalid: check inputs". No capped estimate or payback is shown.
Assertions: PASS validation reduction >100 in safety-fix run below.

### 5. Separate labour and loss reductions
Input: volume 200, exceptionRate 10%, minutes 30, hourly C$40, labourReduction 0%, verifiedLoss C$1,000, lossReduction 25%, toolCost 0, fee C$3,500.
Output: exceptions 20, minutesSaved 0, labourSaving 0, lossSaving C$250, gross C$250, netMonthly C$250, paybackText "14.0 months", netYear1 C$-500.
Assertions: PASS separate labour 0 loss 250. Labour and loss reductions operate independently.

### 6. Zero fee with positive net
Input: volume 100, exceptionRate 10%, minutes 60, hourly C$60, labourReduction 100%, verifiedLoss 0, lossReduction 0%, toolCost 0, fee 0.
Output: netMonthly C$600, paybackText "0.0 months", netYear1 C$7,200.
Assertion: PASS zero fee payback 0.0.

## Offline, network, and storage checks

Grep for external/network/storage patterns returned NO_MATCHES:
patterns checked: `https?://`, `//cdn`, `fetch(`, `XMLHttpRequest`, `localStorage`, `sessionStorage`, `indexedDB`, `document.cookie`, external script `src=`, external link `href=`, CSS `url(`.
The page has no external URLs, scripts, fonts, fetch calls, or browser storage. All CSS and JS are inline.

## Internal-notes leak check

Grep for internal-only terms returned NO_MATCHES:
patterns checked: `internal notes`, `do not forward`, `US$120`, `kill criteria`, `discovery call`, `deposit`.
Internal notes were read for context and were not included in the HTML.

## Required wording checks

Found in HTML:
- Viewport meta at line 5: `width=device-width, initial-scale=1`.
- Mobile breakpoint `@media (max-width:640px)` at line 41.
- Print rules `@media print` at line 49.
- "Human review stays in the workflow" at line 88, plus explicit statement that routine cases are not claimed to pass without human oversight.
- "No guaranteed cash savings" at line 123.
- "Load hypothetical example" button at line 126 and hypothetical-example banner at line 131.
- Fee hint at line 200: default C$3,500 hypothetical, not an executable quote, written quote required.
- Payback default text "Not achievable at these inputs" at line 218 and in JS at line 283.

## Blank-default and clear behaviour

- 8 inputs have `placeholder="Blank"` and no value: volume, exceptionRate, minutes, hourly, labourReduction, verifiedLoss, lossReduction, toolCost.
- Only the one-time fee is prefilled: `id="fee" ... value="3500"` at line 202, labelled hypothetical, not an executable quote.
- Clear button resets the 8 inputs to blank and restores the fee to the labelled C$3,500 hypothetical default, hides the example banner, and re-renders.
- Loading the hypothetical example shows the banner. Editing any example field keeps the banner visible with text "Example edited; some assumptions may still be fictional." until Clear. Editing before loading an example does not show the banner.

## Responsive and accessibility inspection

Desktop: main column max-width 920px, workflow grid 4 columns, calculator grid 2 columns, results label/value grid.
Mobile at 640px and below: body padding 16px, workflow and calculator grids collapse to 1 column, results stack label above value, table scrolls horizontally inside its container, buttons full width.
Print: buttons hidden, results and table headers print on white, inputs show as underlined values, headings avoid orphaning, tables/fieldsets/results avoid breaking inside where possible.
Accessibility: `lang="en-CA"`, every input has a linked label with hint text, fieldsets with legends separate labour, verified loss, and costs, results region uses `aria-live="polite"`, focus-visible outlines on inputs and buttons, table uses caption and column headers, colour is not the only signal.

This was CSS and markup inspection, not a live browser render. No browser screenshot test was run in this revision.

## Identical source copy

`Receiving_to_Credit_Blueprint_Calculator.html.txt` is an exact copy of the HTML.
SHA-256, both files: `0dfed242e5f7c4b4b24ae2398dc01c099541f6517c58ff53489b55ee9b4a575f`
`cmp` result: CMP_IDENTICAL.

## Final safety fix (2026-12-25 19:29 EST)

Method: extracted inline `<script>`, executed shipped `nextBannerState`, `BANNER_TEXT`, `validateInput`, and `computeROI` in Node v24.22.1. 17 assertions, exit code 0, all PASS. DOM wiring inspected in source: input events call `setBanner("edit")`, example button `setBanner("load")`, clear button `setBanner("clear")`, invalid render shows `#validation` role=alert, sets `aria-invalid` on offending fields, and sets every output to "Invalid: check inputs". No live browser render was run.

Banner state logic PASS:
- hidden + edit stays hidden; load -> example; example + edit -> edited with exact text "Example edited; some assumptions may still be fictional."; edited + edit stays edited; edited + clear -> hidden; clear then edit stays hidden.

Blank/example/clear PASS:
- Blank (fee C$3,500 only): valid, netMonthly 0, payback "Not achievable at these inputs".
- Example unchanged: netMonthly C$390, paybackText "9.0 months".
- Clear behaviour is banner hidden state above plus blank-input computation; clear handler resets fields and fee default in source.

Validation PASS, each returns valid false, visible error message, netMonthly null, paybackText "Invalid: check inputs", no silent zero/cap:
- Negative volume -1 and negative fee -5: rejected, ranges 0 to 1,000,000 and 0 to 10,000,000.
- Exception rate 101% and labour reduction 150%: rejected, percentages 0 to 100.
- Non-finite volume Infinity and hourly NaN: rejected as must be a finite number in range. Browser bad-input also maps to NaN in `readInput`.
- Over upper bound volume 1,000,001 (max 1,000,000) and minutes 10,081 (max 10,080): rejected.
- Stated ranges in page assumptions and `FIELD_RANGES`: volume 0-1,000,000; percentages 0-100; minutes 0-10,080; hourly C$0-10,000; verified loss and fee C$0-10,000,000; tool cost C$0-1,000,000. Blank counts as 0.

Offline grep rerun after fix: NO_MATCHES for external URL/CDN/fetch/XHR/storage/cookie/external script or link/CSS url patterns.
Identical copy rerun: `cmp` CMP_IDENTICAL, SHA-256 above for both `.html` and `.html.txt`.

## badInput fix (2026-12-25 19:31 EST)

One-line `readInput` fix: `els[id].validity.badInput ? NaN : (raw === "" ? 0 : Number(raw))`. Explicit NaN when `validity.badInput` is true, otherwise blank counts as 0 and valid nonblank uses `Number(raw)`.

Method: extracted inline `<script>`, executed shipped JS in Node with mocked DOM elements (`value`, `validity.badInput`, listeners, output elements). 24 assertions, exit code 0, all PASS (18+ required). Includes prior banner, blank/example, and validation cases, plus DOM `readInput` cases:
- Blank, `badInput=false`: valid, net C$0.00.
- Valid complete exponent `1e2`, `badInput=false`: parsed as 100, exceptions 10.
- Incomplete exponent (typed `1e`; browser value `""`, `validity.badInput=true`): invalid, validation shown, `aria-invalid=true`, outputs "Invalid: check inputs", finite-number error. Not silently 0.
- Raw `1e` with `badInput=true`: invalid, payback "Invalid: check inputs".
- Recovery to `100`, `badInput=false`: valid again.

Identical copy: `cmp` CMP_IDENTICAL, SHA-256 `0dfed242e5f7c4b4b24ae2398dc01c099541f6517c58ff53489b55ee9b4a575f` for both `.html` and `.html.txt`.
