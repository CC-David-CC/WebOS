# AI Chat on ksu.codes

## Reports and files in AI Chat

Type the report request and your notes in the composer. Each confirmed DOCX save includes **Open in WordCraft**. Follow-ups update the same file. Opening an earlier reply opens the latest revision. Use **Files in this chat → Add from My Files** to share an existing DOCX, text or Markdown file. The composer keeps what you have typed.

| Read | Edit | What the chat can do |
| --- | --- | --- |
| Off | Off | Keep the file listed with both permissions paused. |
| On | Off | Read its current contents. This is the initial state for an existing file. |
| On | On | Read and revise the original. This is the initial state for a report created in this chat. |

**Remove from chat** takes away future access, including permission to commit a pending edit. The file stays in My Files. Earlier messages can still contain quotes. Files are scoped to one account and one conversation. The gateway checks permissions and the current file revision at save time. Older chats can share an existing file again using the picker.

Each completed reply costs 1 CC. A completed compaction also costs 1 CC. When a long conversation needs compaction before an answer, the two completed operations cost 2 CC total with zero transfer fee. Retrying the same operation uses the original billing reference.

On December 6, a signed-in desktop test created a pond report, revised it twice, opened the latest version from the first reply, and saved a sentence directly in WordCraft. A new chat selected the file, read that sentence, edited it with permission, and removed access. A fresh physical Moto G 5G (2023) session opened the latest version from the original conversation. These checks used an adult-operated QA account.

## Live Qwen settings checks

WebOS `c16b3b2` pins LibreChat `7dd4275`. The browser reports a **396K** input budget on a fresh conversation. The llm-49 slot holds 400,000 tokens and the app applies a single 1% margin after the requested output allowance. A browser-submitted request reached the worker with 386,411 prompt tokens, returned a label from the start in about 64 seconds, and persisted the reply in the test account’s LibreChat history. That probe used one long unbroken string and stalled the Chromium renderer. In a separate test with spaced text, the browser displayed the correct reply to a 375,202-token prompt and showed 375.2K / 396K in the meter.

A dedicated account sent a normal turn with the default temperature 0.7, top-p 0.8, and presence penalty 1.5. After changing the sliders, the live compute queue recorded 0.22, 0.66, and 0.33. Setting the output cap to one produced a one-token reply. The worker reported zero reasoning tokens. A manual **Compact context** action returned a summary, posted one 1 CC charge, and allowed the next reply to recall the boat name from the original conversation.

The student-report release gives compaction and the answer separate, repeatable compute request IDs. A live five-prompt small-window test completed all five replies and two additional billed operations for compaction, totaling 7 CC and zero transfer fee.

## First release

A registered user opens AI Chat from the WebOS desktop under their existing login, talks to local Qwen, and continues the same conversation on another device. A user can create several independent conversations with the same model.

| Responsibility | Source and runtime |
| --- | --- |
| Identity and launcher | The WebOS desktop opens AI Chat and requests a short-lived launch ticket from the gateway. The gateway ties access to the registered account and active WebOS session. |
| Chat interface and history | The WebOS fork of LibreChat in `apps/ai-chat` serves the composer, thread list and messages. FerretDB stores the app's data in the dedicated PostgreSQL cluster on port 55432. The existing person-to-person WebOS Chat remains a separate app. |
| Inference | LibreChat sends each user turn to the WebOS compute queue. The first worker is local Qwen on llm-49. One working host is enough for this release. |
| Credits | The existing WebOS ledger on PostgreSQL port 5432 reserves 1 CC per submitted turn and settles 1 CC per completed reply. There is no transfer fee. Opening a thread or reading history is free. A retry of the same accepted request must never produce a second debit. |

The WebOS assembly branch is `webos/ai-chat-live`. Its Git links pin `platform/desktop` and `apps/ai-chat`. The desktop and LibreChat repositories each use the branch `webos/ai-chat`.

## Release checks

1. Verify the private LibreChat service is ready, the chat database persists documents, and Qwen answers through the configured local route. Verify that the existing WebOS database and site remain healthy.
2. Apply the compute request-kind migration and exercise the paid path with a dedicated funded test account. Match the job and ledger record. Check that two completed turns cost exactly 2 CC, that a repeated submission adds no debit, that a zero-credit request cannot start inference, and that reading history leaves the balance unchanged.
3. Sign in on the desktop and open AI Chat without another login. Tell Qwen a distinctive fact and ask a follow-up. Start a second thread with the same model and verify its history is independent.
4. Open AI Chat on a phone under the same WebOS account. Reopen the first thread and continue it. Use a second registered test account to verify it can only see its own conversations. Record whether the phone check used physical hardware or browser emulation.
5. Record the deployed source revisions and results. If the new route fails, restore the previous viewer and gateway configuration while preserving the chat documents and ledger records.

## Live results, December 6, 2026

The initial chat release used WebOS `f341c6c`, desktop `3484ca8` and LibreChat `5b7c0cf`. A registered desktop test account opened AI Chat through the Apps menu using its WebOS session. It told Qwen a project code and received the correct code on the next turn. A second conversation with the same model retained a different code and its own history.

A fresh Chrome session on a physical Moto G 5G (2023), running Android 14, signed in to the same WebOS account, selected the original thread in the sidebar and continued it. Qwen returned the original code. A second registered account could neither list that thread nor read its conversation or messages.

Across those checks, the funded test account went from 10,000 to 9,996 CC. All four completed generation jobs matched posted ledger records for exactly 1 CC with a transfer fee of 0. Launching the app and reading history incurred no additional debit. A separate queue test using a temporary ledger and the same live Qwen worker verified that retrying the same request preserved the balance and that an unfunded request was declined. The retry and zero-balance checks used that temporary ledger.

The release manifest and component revisions can be checked at [ksu.codes](https://ksu.codes/viewer-release.json).

## WordCraft document turns

On December 6, 2026, a signed-in desktop browser on ksu.codes used local Qwen on llm-49 to create an agenda, a letter and a brief. Follow-up turns revised each original account file. The agenda received two successive revisions in its conversation. After closing chat, a fresh browser opened all three documents from WebOS Files, verified their revised content and saved a manual WordCraft edit in each.

**Reference WebOS File** reads a selected file into the chat. **Edit WebOS File** grants the conversation permission to change and save that original. The save checks the original file revision in WebOS Files. New WordCraft documents pass through the native WordCraft MCP open and save tools. A selected DOCX uses a targeted text replacement to preserve the surrounding document.

The two-tab test passed with WebOS `9fb4341`, desktop `3985e27`, LibreChat `03661be` and WordCraft `7f6a774`. The test opened an externally authored, two-page résumé in WordCraft and selected its original DOCX in AI Chat. The user asked Qwen to change “Managed weekly intake.” to “Led weekly intake.” The open editor showed the saved revision without a manual refresh. After closing and reopening the editor, the PDF export still had two pages. The three operations bullets retained their WordCraft coordinates, and “References available upon request.” remained the final line on page two. The original LibreOffice PDF and the WordCraft export had different vertical spacing before the edit.

### WordCraft 0.20.1 on ksu.codes

The CC-David-CC WordCraft fork fast-forwarded its upstream-tracking `main` to `d9bc1e70`. The `webos/merge-upstream-20261206` branch at `405c8fca` contains that upstream revision and all 52 commits from the previous WebOS branch. Upstream added ten more commits during qualification. The fork’s main branch advanced to `4675f0a8`, and the live release retains the tested integration commit. Naked Builder compiled the browser and native MCP artifacts. The live viewer and gateway use WebOS `ec3800f`, desktop `3985e27` and LibreChat `03661be`. The browser package uses the optimized development profile and totals 179,209,484 uncompressed bytes. [WordCraft integration branch](https://github.com/CC-David-CC/wordcraft/tree/webos/merge-upstream-20261206) · [Live browser build receipt](https://ksu.codes/wordcraft/component-build.json)

An initial letter test caught a reply that claimed a date change without saving the file. The gateway now requests a specific tool for explicit save instructions and rejects a plain text response in that case. On the final live run, local Qwen on llm-49 produced seven confirmed document saves across three independent chat threads.

| File in the test account | Revision confirmed in a fresh WordCraft browser session |
| --- | --- |
| Aster Agenda.docx | Two successive chat revisions put Budget first, renamed Staffing to Volunteers and kept the meeting at 30 minutes. |
| Aster Letter.docx | The invitation moved from July 12 to July 15 and kept Jordan as the recipient and Robin as the sender. |
| Aster Brief.docx | Planting moved to Jordan. Robin kept the watering assignment. |

After chat closed, each original file reopened from WebOS Files and accepted a direct WordCraft edit and save. The two-tab résumé test also passed. A read-only reference returned the original bullet. Selecting **Edit WebOS File** and asking for the replacement changed the open document without a manual refresh. The reopened DOCX exported to two pages. Every line began within 0.1 point of its position in the pre-edit WordCraft PDF, and the final line remained on page two. A separate run with an unsaved WordCraft edit kept the local draft and showed a newer-revision notice.

The seven document turns, one reference question and one résumé edit each posted a 1 CC charge with zero transfer fee. These checks ran in desktop Chromium. The earlier Android check covered basic chat.

## Rechecking availability after maintenance

On December 13, 2026 the database was running after maintenance, but
FerretDB and Chat had stayed stopped. Starting FerretDB and then Chat
restored a successful health response. Check both dependents after a database
restart. Service enablement alone did not ensure that both had resumed.

1. Verify the dedicated database is accepting connections and check FerretDB.
2. Check the model service, the Chat service and its internal `/health`
   response. Use the existing service configuration for the endpoint.
3. From an authorized desktop session, open Chat and check for a usable
   composer. An initial unavailable page offers a manual retry. Retry loads
   the opening page once and never resubmits a message.
4. Record service, browser and model results separately. A successful health
   check alone says nothing about inference, file permissions or billing.

The browser adapter previously came from
`c05c0b62252d4527afcb35c1d0b1a87f5cc61f14`. It was byte-identical in
`1c1c5f295b80aabeb4e4db60d5c661bafdd190d9`, the base for the retry change.
The separate server retained its existing release label
`a2c462461c75ca24e57927969c6363b772b36c20`. This browser change did not
rebuild the server or verify all deployed server files against that revision.
The automatic recovery of the dependency chain still needs a maintenance
rehearsal.
