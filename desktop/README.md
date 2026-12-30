# AVA Studio 4.0 for Mac

This directory contains the local personal assistant. The desktop release is independent of the AVA business project.

## Update

Finish active tasks and export important chats. In the AVA menu choose **Check GitHub for Updates…**, confirm 4.0 and let AVA reopen. This needs GitHub CLI access to this private repository. The optional launch check still asks before installing.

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

## The new desktop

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
- **Quick** requests thinking off on managed Splash. **Auto-continue** can request up to four segments and shorten the earlier conversation to leave room. The meter is approximate. Very large inputs still need splitting. Type a follow-up during generation and press Return to queue it. Five follow-ups fit in the queue. Stop clears waiting prompts.
- **Capture** selects a screen region for the next message. Vision requires a compatible model. Supported inputs up to 12 MB include PNG, JPEG, WebP, text, PDF text layers, DOCX and cached XLSX values. Use a screenshot for scans. Attachments apply once. Text quoted in answers can remain in saved chats.
- **Dictate** requires on-device recognition for your Mac language and stops after 55 seconds. **Read / stop** speaks a reply. macOS may request microphone, speech, screen recording, folder or automation permissions. **Point & type** needs Accessibility and targets one line in TextEdit only. **Draft in TextEdit** creates a new unsaved document.
- **Auto web** first evaluates the current short question locally using rules and, where needed, the local model. It can send keywords to DuckDuckGo, Bing and Google News, stopping at the first provider with results. **Web on** requests a search for the short question. Choose **Offline** before entering private information. Filters can miss sensitive text. Voice mode, phone chat and attached files skip web lookup. Prior chat history, SSD notes and recalled questions are excluded from search requests.
- **Read result pages** is on by default for desktop searches. It can contact up to three distinct result hosts plus redirects. Sites can see your connection. AVA uses bounded excerpts from public HTTPS HTML pages. A search snippet remains available if a page is inaccessible or requires scripts. Switch this setting off in **Memory & web** to use snippets alone. For a connection check, select **Test web search** and confirm the fixed public query. This test contacts providers without sending chat content.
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
