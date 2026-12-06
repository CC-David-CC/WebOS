# AI Chat on ksu.codes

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

## Implementation checkpoint, December 6, 2026

The launcher, signed WebOS session handoff, Qwen endpoint and one-credit queue integration are committed. The private LibreChat service passed its readiness check and the selected Qwen worker answered a multi-turn probe. A direct worker probe does not exercise browser sign-in, billing or history. The public launcher and the release checks above still need end-to-end verification.

## Second milestone

After basic chat passes, add a WordCraft example in the same app. The user gives an instruction, reviews the document, then asks for a revision in the same thread. Scope each tool call to the current WebOS account and document. Verify the changes through WordCraft and reopen the saved document from WebOS.
