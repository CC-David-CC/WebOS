# Open an empty editor from chat

Sign in to AI Chat or Open WebUI. In Assistant, open Browser tools and allow app commands for this conversation or for this chat app by default. Ask “Create a blank document” or “Open an empty workbook”. Use one request in the foreground with the target editor closed.

The model can request the named editor. If Open WebUI asks for tool permission, Allow passes the request to Desktop. Desktop always asks before opening the window. Use Deny, Cancel or Escape to decline. A successful launch leaves a new unsaved document in Document Editor or a new unsaved workbook in Spreadsheet. Choose Save in the editor when ready.

On a phone, Back to chat returns to the originating conversation when it is still available. The taskbar stays available if the conversation, permissions or workspace change. Switching chats cancels a pending request. If you have started typing, keep working in the editor. A delayed or interrupted reply cannot close it, save it or retry the action.

Use the Office menu directly when the command is unavailable. For an existing file, open Files or use the [Files workflow](ASSISTANT-FILES.md). Opening a blank editor grants no document access. Reading, editing or saving requires a separate action.

## Service settings

Set `WEBOS_BLANK_EDITORS=1` separately on the WebOS gateway for AI Chat and the Open WebUI backend. Every other value disables this feature. Restart only the affected service after changing its environment. Neither the public inference service nor a worker needs this setting.

The gateway checks the original signed LibreChat submission as well as the provider turn. Open WebUI matches the direct submission to its saved owner, message and originating socket. A queued or multi-model launch is refused before it can become another tab's work. Each offer expires after one minute. One complete native function call with empty arguments can consume the offer once. Text, reasoning, tool fragments, attempts to change the target and reconstructed calls cannot open a window.

When disabled or incompatible, the recognized direct request gets local Office menu guidance before model dispatch. An enabled request that reaches the model uses normal metering, even if the user later declines. The verified local result ends the turn without a second model call. The two chat histories remain independent.

## Build and check

Use the pinned Desktop, both WebOS wrappers, both backends and the Open WebUI renderer together. Build the Open WebUI client from its locked dependencies. Build the LibreChat chat package before the client when including first-reply recovery. Preserve the previous content-addressed assets for existing tabs. Keep compiled outputs outside the source repositories.

Point `FILES_VIEWER` at a development viewer containing both wrappers and both editors. Run the Python tests with the corresponding gateway and Open WebUI dependencies and Playwright Chromium.

    PYTHONPATH=scripts python -B tests/test_blank_editors.py
    PYTHONASYNCIODEBUG=1 PYTHONPATH=scripts python -B tests/test_ai_blank_provider.py
    PYTHONPATH=scripts python -B tests/assistant_blank_browser.py
    python -B platform/desktop/tests/assistant-documents.py
    (cd apps/ai-chat && node --test webos/tests/*.test.mjs)
    (cd apps/open-webui && python -B webos/blank_commands.py && node --test webos/*.test.mjs)

Use a sealed test provider for real browser transport checks. Verify both editors and each approval, Stop before and during approval, a normal follow-up in the same chat, first-chat navigation, reload, permission revocation, thread changes, phone return and older tabs. Check disabled and mixed-version combinations for zero model requests. Check saved histories and events for raw provider content.

## Rollback

Under the shared deployment lock, wait for outstanding turns, approvals and settlements to finish. Withdraw the affected service's opt-in and retain its local refusal path. Verify the older viewer and renderer can still open ordinary chats and cannot launch an editor. Restore the previous viewer on both roots and the previous renderer entry points if necessary. Preserve older and newer immutable assets so open tabs can finish loading. Do not reset browser storage or discard in-progress edits. Check both service users, signed-in sessions, access denials, public file hashes and the inference process identity.
