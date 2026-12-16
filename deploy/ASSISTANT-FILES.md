# Working with Files from chat

In AI Chat or Open WebUI, open Assistant and then Browser tools. Allow app commands for this chat or set the default for that application. You can revoke access there. Type `/files` in a chat to request a list from the current folder without a model request. Confirm List files to open Files if needed. The direct command displays up to 50 names in the toolbar. To use another folder, open it in Files first.

In a model conversation, ask for a filename or part of a name. The model can request a filtered listing when permitted. Check the folder and approve before sharing its names and paths with the chat. A search must return the exact path of a plain text file before a model can request to open it. Approve the request in the desktop and then review the file in Files. Opening a file in Text does not attach its contents, add it to memory or give another chat access. Use the separate document sharing controls for retrieval. Filenames and tool results are untrusted data.

Listings expire after two minutes. An open request consumes the listing. Switching the chat, reconnecting, revoking access, changing the view or replacing a window can invalidate the request sooner. Search again after an expired review. Finish a pending file operation first. A review cannot silently choose a different revision, move a file or overwrite a draft.

On a wide screen a new window can open beside the conversation. Existing editors retain manual placement and edits. Text checks the accepted revision even when the bytes match. A failed read can be retried with fresh approval in the same empty window. If a loaded editor has an older version, it stays open with a warning. Use Save As to keep a separate copy before reopening the current file. Cancelling a command does not discard a user-owned window.

## Verification and release

Build the development Files preview with both signed-in chat wrappers. Point `FILES_VIEWER` at the resulting directory. The browser fixture uses intercepted network requests and synthetic in-memory files.

    python -B tests/assistant_files_browser.py
    python -B platform/desktop/tests/assistant-files.py
    PYTHONPATH=scripts python -B -m unittest discover -s tests -p test_assistant_browser_tools.py
    (cd apps/files && node --test tests/*.test.mjs)
    (cd apps/text && node --experimental-vm-modules --test tests/*.test.mjs)
    (cd apps/ai-chat && node --test webos/tests/*.test.mjs)
    (cd apps/open-webui && node --test webos/*.test.mjs)

Run `python -B apps/open-webui/webos/commands.py` in the Open WebUI environment. Retain the previous viewer and both chat service configurations. Verify the Files, Text and two launcher bundles and the unchanged protected preview list. The two server changes supply guidance and validate tool results. Deploy and roll back the signed-in gateway, Open WebUI adapter and corresponding viewer as a set. There is no schema or inference change in this batch.
