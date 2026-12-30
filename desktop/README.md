# AVA Studio 4.5 for Mac

This directory contains the local personal assistant. The desktop release is independent of the AVA business project.

## Update

Finish active tasks and export important chats. In the AVA menu choose **Check GitHub for Updates…**, confirm 4.5 and let AVA reopen. This needs GitHub CLI access to this private repository. The optional launch check still asks before installing.

The updater preserves the app path, bundle identifier and chat storage origin. It compiles a temporary app, verifies its local signature, checks both interfaces in JavaScriptCore, tests native PDF pagination and exercises temporary folder access before replacing the app. It saves a ZIP of the previous app in the matching folder under ~/Library/Application Support. Chats, models and documents are separate from that backup. If replacement or the macOS open command fails, the updater restores the old app. For a later startup failure, quit AVA, move the new app aside and restore the unzipped backup to its original location.

### Manual installation

Use macOS 13+, Apple Command Line Tools and Python 3.10+ at ~/QwenAssistant/.venv/bin/python. The app uses the Python standard library. Splash, Ollama, models, GitHub CLI and Tailscale are separate. Only install trusted releases. This builds an ad hoc signed app locally. It has no Apple notarization.

From the folder containing Update_AVA.py, choose the relevant command.

| Operation | Command |
|---|---|
| Portable checks | `python3 Update_AVA.py --self-test` |
| Temporary Mac build without replacing the app | `~/QwenAssistant/.venv/bin/python Update_AVA.py --check` |
| Update after quitting AVA | `~/QwenAssistant/.venv/bin/python Update_AVA.py` |
| Choose between two installed editions | `~/QwenAssistant/.venv/bin/python Update_AVA.py "$HOME/Applications/AVA Private.app"` |
| First install only | `~/QwenAssistant/.venv/bin/python Update_AVA.py --install` |
| Extract readable code and tests to a new folder | `python3 Update_AVA.py --extract AVA-source` |

**Check SSD for Updates…** reads /Volumes/AI_Models/AVA/Updates/Update_AVA.py and asks for a trusted SHA-256. The GitHub menu retrieves desktop/Update_AVA.py from feature/desktop-updates and trusts that branch. Neither update changes your model files.

## 4.5 · Local work and supplier review

Open **Tasks** with ⌘2. The new workflows are Mac-only. A linked phone cannot view or approve these jobs. A phone with shared task access still has the existing folder tools. Keep sharing off for sensitive folders.

### Reconcile a supplier statement

**Invoice review → Try sample audit** uses fictional records and works without a model. Expect four flags, including a repeated charge, a missing credit and two discrepancies for one invoice. Flags can overlap. Never sum them as recovered cash.

For your own review, choose a dedicated folder with one period of UTF-8 CSV or TSV exports. Use one row per invoice, credit note or statement posting. Give each document and its statement posting the same vendor, reference and three-letter currency. The following CSV shows a matched charge and credit.

```csv
Vendor,Type,Reference,Amount,Currency,Subtotal,Tax
Example,invoice,INV-001,113.00,CAD,100.00,13.00
Example,credit,CN-002,10.00,CAD,,
Example,statement,INV-001,113.00,CAD,,
Example,statement,CN-002,-10.00,CAD,,
```

- Choose **Invoice review → Run task**. This reads all CSV and TSV exports within the folder scope. Use positive charges and negative credits on statements, or explicitly label the rows charge and statement credit. Amounts take up to two decimal places without symbols or thousands separators. Supply both subtotal and tax or leave both empty.
- The report compares amounts using exact decimals and groups by currency, charge or credit, vendor and reference. Vendor and reference ignore case and surrounding spaces. Leading zeroes matter. The review excludes invalid rows and flags coverage gaps. Confirm payment timing, partial payments, tax treatment and overlapping exports manually. Limits are 100 exports, 12 MB each, 20 MB combined and 25,000 rows. Very long lists show a partial warning.
- **Export report** opens the format picker. Approving a save creates a Markdown file in AVA Reports. Original files stay in place.
- For a short PDF with text, XLSX or TXT, select **Draft ledger from a document** and enter a relative path. The local model drafts CSV from up to 5,500 characters. The model can omit or misread rows. Check every field and the document count. After saving, move only the verified CSV from AVA Reports into the input folder. Use a CSV export for large statements or scans without text.

### Assign a small coding job

**Local worker** queues one standalone Python script per assignment. Choose a folder first if you want to save the file. Try “Write a function that groups order totals by supplier and include two tests.” AVA sends the assignment to the selected local model, checks Python syntax and looks for two assert statements. It can retry once. This check does not establish that assertions run or pass.

**Review & test** opens a copy in the Python runner. Review it before choosing **Run in Docker**. Edits in the runner stay separate. Approving a save writes the original preview under AVA Reports. The runner requires the local Docker image described below.

**Local worker → Use GitHub issue** reads a single open issue number from private Dev-il26/ava using your Mac’s GitHub CLI. Only its title and body provide task context. There is no automatic polling or checkout. A separate approval sends the original preview to GitHub under ava-worker-results on a new ava-worker branch based on feature/desktop-updates. This may trigger repository workflows. It does not merge, update the release branch or close the issue. Review generated code for secrets and correctness before publishing. Keep the Mac awake with AVA open until completion.

## 4.4 changes

- The Mac keeps the original request during automatic continuation. Manual Continue restores the last assignment and the available answer tail locally without searching old chats online. Use **Reuse prompt** on the original message for fresh research. Reattach any files. Larger context windows keep more recent text, but earlier details can still drop out.
- Settings → Memory & web → Project note pins up to 900 characters to this chat on the Mac. The note itself is excluded from exports, automatic recall and search queries. An answer may quote it.
- For sequential numbered assignments of 3 to 24 items, expand the progress summary below the answer. Seen headings are a navigation aid, not proof of task completion. Detected restarts and near-duplicate paragraphs pause generation. Reworded repetitions can slip through. The model's own stop still ends generation.
- Common explicit word limits such as “within 5,000 words” and “in 50–70 words” cap output at the upper bound across parts. Counting uses whitespace, including code. This can cut off a reply. Minimums are not guaranteed. Follow up with a separate request to expand.
- A local check flags discrepancies in standalone numeric equations and common MB/GB transfer-time examples with decimal units, outside code fences. It checks at most 100 recognized calculations and shows up to five flags, including in exports. It cannot verify assumptions or arbitrary math and never runs generated code.
- The Auto Web planner handles technical context and latency terms in explicit inference-engine research using fixed public queries. Offline mode and sensitive inputs still block lookup. Availability and relevance of live results depend on providers.

## 4.3 changes

Auto-continue is on by default and respects your saved switch. For new replies, AVA keeps generating after output limits without the four-part cutoff. It saves progress at desktop segment boundaries and stops on completion, Stop, empty output, detected repetition or errors. After an hour it pauses at the next output limit. Manual Continue remains available. Earlier conversation can fall outside the model context during long runs.

## 4.2 changes

- Splash Think has a configurable estimated reasoning budget in Models. AVA estimates separate reasoning events by byte length without displaying or saving them. Servers that hide reasoning still get a total output limit. When Think returns empty, Quick gets a fresh generation budget with the original prompt and sources. This adds one local request and does not repeat the web lookup.
- Explicit inference research can use fixed software queries for Splash, llama.cpp, MLX and Apple Silicon even with throughput units and an offline-operation feature requirement. Offline mode, voice and attachments still block lookup. Check the source list before relying on results.

## 4.1 changes

- **Auto web** can break a single desktop request into independent public lookups. Expand **Research** above the reply to see which checks returned sources. A match indicates retrieval only. Missing data is flagged, and if every lookup fails, AVA restores the prompt for editing. **Performance** separates research time from the total wait for first text.
- The planner uses local rules, up to 14 checks, four concurrent workers and a 23-second collection budget. It filters results for relevance and tries another provider when no results qualify. It recognizes selected public topics in mixed personal requests and splits distinct public research questions. It can miss topics. For best results put one question per line.
- Weather requests support up to four named city centers from a built-in New York and Ontario directory. A short single-city question can also use [Open-Meteo geocoding](https://open-meteo.com/en/docs/geocoding-api) with GeoNames data. Specify the state, province or country for shared names. AVA checks grid coordinates, units and dates and uses the city time zone. Use an ISO date or tomorrow for a specific day. Expand **View hourly data** for the underlying forecast. A failed point lookup never falls back to a different city's weather.
- [Weather data by Open-Meteo](https://open-meteo.com/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), reformatted to local times, metric units and condition names. The free service is for [noncommercial use](https://open-meteo.com/en/terms). Disable point forecasts in **Settings → Memory & web** if needed. Alert checks use [NWS](https://www.weather.gov/documentation/services-web-api) for supported US cities. Canadian alert links, road conditions and charging locations use filtered web results. Coverage is incomplete. Check live official warnings, 511 and vehicle navigation before driving. USD/CAD uses a dated [Bank of Canada observation](https://www.bankofcanada.ca/valet/observations/FXUSDCAD/json?recent=1).
- Replies render headings, lists, pipe tables, quotes, code and numbered source links while text arrives. Opening a link requires confirmation. Copy and export preserve Markdown.
- **Settings → Models → Unload idle Splash after** defaults to 10 minutes. Select a timeout or Never, then click Apply. AVA releases only its own Splash server after idle time and wakes it for the next model request. Keep the SSD connected. The first reply after sleeping can take longer. An interrupted connection can retry once before any output. The performance panel also looks up the backing disk on APFS when available.

## Desktop controls

- Select the model name or open **Settings → Models** with Command + comma to switch engines, context or temperature. Apply the engine settings, then save a model setup to switch back to it later. AVA loads one managed Splash model at a time. Model default leaves temperature unset.
- The sidebar has **Check for updates**. The menu bar route still works. Use the menu bar on older installs.
- Press **Option + Space** while AVA is open to bring the current chat into a floating window. Press it again or Escape to restore the regular window. If another app owns that shortcut, use **Quick window** in the sidebar. Disable the shortcut in **Settings → App**. The capture button lets you choose a screen area. Review the attachment and send your own request.
- **Voice** or ⌘3 opens a full-window view. Start the microphone, review the transcript, then send. Voice mode disables web lookup and reads up to 5,000 characters of the reply aloud. Close Voice to end recording and playback. Ordinary dictation in the composer uses your selected chat mode.
- Open the **context indicator** in the header for speed, first visible text, RAM, swap, memory pressure, free model drive space and disk throughput when available. AVA estimates speed from text size, or uses Ollama’s reported rate when supplied. The SSD figure measures the entire reported disk. Hardware polling for this panel runs while it is open.
- In **Personalize**, choose a name, answer style and one of four themes. Switch off animation or use the macOS reduced-motion preference.
- Choose **Export** under a reply or use ⌘S for a conversation. PDF is a paginated text report, Word supports headings and simple tables, Excel maps pipe tables into columns and writes formula-like strings as text. Markdown preserves the original formatting. You choose where to save each file.
- The optional **Python runner** needs a local Docker Desktop engine and the python:3.12-alpine image. If you choose to use it, running `docker pull python:3.12-alpine` explicitly downloads that image. Open the runner from Settings → App or choose **Review Python** below a Python code block. Read and confirm the code first. The runner uses one disposable container with networking disabled, no host folder mounts, a read-only root, an unprivileged user, a CPU and memory limit, a 15-second client timeout and a 64 KB output limit. Only run code you trust. It never pulls a missing image or automatically runs a model response.

## Local calculator

In Mac chat with no attachment, enter /calc 13% of 250 or = (90*4)+(30*8)+(80*4)+(100*3). Expect 32.5 and 1220. Calculations bypass model and web lookup for that turn. Plain arithmetic can also trigger this automatically. Use decimal points without thousands separators. Exponents must be integers from -32 to 32. Repeating decimals include the exact fraction. No general Python execution.

## First task

Make a temporary folder with two identical text files and one different file. Open **Tasks → Choose folder**, select it, then run **Find duplicate files**. Expect one group. Click **Approve & save** to create a CSV under **AVA Reports** or decline to leave it unsaved.

- **⌘2** switches between chat and tasks. **⌘.** stops current work and pauses the task queue. Resume on the Mac. Stopping cannot undo a delivered action or erase partial output.
- **Choose for me** asks your local model to select one supported workflow. Choose a specific workflow to skip planning. The model has no arbitrary shell access.
- **Folder audit** runs an inventory, duplicate detection and CSV invoice review in sequence. It shows one combined report and waits for approval before saving. You can schedule this workflow on the Mac.
- **Check invoice exports** flags repeated vendor and invoice IDs from CSVs, ignoring case and outer spaces. Include Vendor, Invoice and optionally Amount. A match alone cannot establish duplicate payment.
- **Ask a folder** draws on excerpts from up to eight documents ranked by filename and date. Use **Find filenames** and **Read a document** for a specific source. **Edit a copy** creates a new Markdown document. **Organize copies** creates new files with type prefixes.
- **Schedule a report** supports one-time or repeating inventory, duplicate, invoice and Mac health checks. Keep AVA open and the Mac awake. Missed runs combine into one. Reselect the folder after restarting. Changing folders clears session tasks and disconnects task sharing.
- Review tickets expire in 15 minutes. Up to 24 recent jobs stay in session memory. A local SQLite database keeps schedules, folder fingerprints, pause state and the last 300 task events. It excludes prompt and report bodies.
- Scans skip hidden entries, links and selected system and dependency folders. Limits include 5,000 files, 1,500 directories, nine subfolder levels, 2 GB of duplicate candidates and 50,000 invoice rows. Organize copies handles up to 100 files and 60 MB total. Long reports can be shortened.

## Models, chat and Mac tools

Open **Settings → Models** to choose the engine, model and context. Click **Apply** after changing the engine or context. Start with **16K** or try **8K** if memory pressure stays high. The Tasks dashboard reports estimates. Larger contexts depend on the model and available memory.

- **Splash** runs one managed offline server on port 8000. It expects the two UD-Q2_K_XL shards under Qwen4 or Qwen4-Abliterated, the Qwen4-Draft folder and Qwen4/mmproj-F16.gguf on /Volumes/AI_Models. Use **Local API** on port 8000 for an existing manual server.
- **Ollama** lists installed models on port 11434. **Local API** lists models from an OpenAI-compatible loopback server. That server sets its actual context. Use only trusted servers and check their own network behavior.
- **Quick** requests thinking off on managed Splash. **Auto-continue** can request additional segments and shorten the earlier conversation to leave room. The meter is approximate. Very large inputs still need splitting. Type a follow-up during generation and press Return to queue it. Five follow-ups fit in the queue. Stop clears waiting prompts.
- **Capture** selects a screen region for the next message. Vision requires a compatible model. Supported inputs up to 12 MB include PNG, JPEG, WebP, text, PDF text layers, DOCX and cached XLSX values. Use a screenshot for scans. Attachments apply once. Text quoted in answers can remain in saved chats.
- **Dictate** requires on-device recognition for your Mac language and stops after 55 seconds. **Read / stop** speaks a reply. macOS may request microphone, speech, screen recording, folder or automation permissions. **Point & type** needs Accessibility and targets one line in TextEdit only. **Draft in TextEdit** creates a new unsaved document.
- **Auto web** uses the current message only for planning. A short ambiguous question can be classified by your local model. **Web on** can send a short public question directly. Both modes can send public phrases to DuckDuckGo, Bing or Google News, city names or city-center coordinates to Open-Meteo, US city-center points to the National Weather Service and a fixed exchange-rate request to the Bank of Canada. Providers see your connection. No device GPS is requested. Long prompts are processed locally to extract public topics. Filters can miss sensitive data. Choose **Offline** before typing private details. Attachments, voice mode and phone chat skip web lookups. Prior chats, notes and recalled questions stay out of provider requests.
- **Read result pages** can contact up to three distinct result hosts plus redirects. AVA uses limited excerpts from public HTTPS pages. Switching it off keeps ordinary results to snippets. Point forecasts and rates are separate lookups. **Test web search** asks before sending a fixed public query.
- **Memory & web** lets you edit SSD notes in /Volumes/AI_Models/AVA/memory.txt. Use **Remember** after a reply to review and save it. **Use saved SSD notes** controls whether those notes are included. Cross-chat recall is a separate opt-in setting. It selects up to three matching user questions from recent other conversations saved since 4.0. It excludes voice, offline and attachment turns and uses no external embeddings. Delete the originating chat to remove a question from recall. Within a long chat AVA automatically keeps salient excerpts and recent turns. The model may miss details. Keep durable instructions in notes. Local storage has no separate app-level encryption.
- **Tasks → Research** opens a separate web window after review. Search sends the visible query to DuckDuckGo. Sites can see visits and text you enter immediately. Use public text only. The field helper does not click Submit. **Attach page** adds an excerpt to the next chat.

## iPhone

Your Mac runs the model. Leave AVA open and the Mac awake.

1. Connect both devices to the same private Tailscale network. In AVA, open **Phone → Get code**. Task access defaults to off.
2. Check existing routes with `tailscale serve status`. If there is no Serve route, run `tailscale serve http://127.0.0.1:8792` on the Mac. Leave it running. Use private [Tailscale Serve](https://tailscale.com/kb/1242/tailscale-serve) only. Never publish the desktop or model ports or use public Funnel.
3. Open the returned HTTPS address in Safari and enter the one-time code within five minutes. Sessions last up to 12 hours. Disconnect, replace the code or quit AVA to end access. Stop a foreground Serve command with Control-C when finished.

Phone chat lives in its own tab. **Allow task access** also reveals session task inputs, reports and activity. It permits scans, briefs, approving report saves and copies, and stopping work. Use only with your own device. The phone cannot choose a folder, manage schedules, resume a paused queue, open websites through AVA or operate the Mac desktop. Pair again after changing folder or model.

## Verification

Portable tests use temporary files, simulated model responses and loopback HTTP. Node 18+ enables a simulated desktop and phone interaction test. Search fixtures exercise provider fallback, page filtering and destination checks without sending real queries. These tests do not exercise physical devices, macOS permissions or real model quality. After updating, test a real chat, screen capture, dictation and phone pairing before using sensitive documents.
