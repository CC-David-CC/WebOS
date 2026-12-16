# Browser commands in chat

A tool request from a model must arrive as a structured call. A response
containing instructions, an example, or a JSON object in a message is text.
It cannot open a file or trigger a review.

In AI Chat, first approve a Files listing. For an explicit request to open
the single listed text file, the desktop can offer one current selection.
A complete listing must contain exactly one eligible text file. A named
target must match the entire path, including case. A snapshot-specific
hash binds that path to the listing outside the model's tool descriptions.
The gateway can then request one named function. It checks the actual
function, path and revision again before dispatch. Missing calls and stale
listings report that no file opened. A user can request a new listing.
There is no automatic retry.

The original expiry, account and thread checks still apply. Files asks
before listing and again before opening the selected file in Text. Manual
window placement, app permissions and unsaved edits remain under user control.

An interactive WebOS session in Open WebUI skips text recovery on every tool
round. This includes attached files and built-in commands. Desktop tools
also disable text recovery when routed through a generic or paged dispatcher.
Other Open WebUI sessions keep their existing ordinary tool behavior.

## Local checks

Run the gateway tests from the parent repository with the backend dependencies
available. The tests use local fixtures and do not send prompts to a provider.

```sh
for suite in test_assistant_browser_tools test_explicit_files_review test_wordcraft_save_choice
do
  PYTHONPATH=scripts python -B -m unittest discover -s tests -p "$suite.py"
done
```

Run `python -B apps/open-webui/webos/commands.py` with the Open WebUI dependencies
and `python -B platform/desktop/tests/assistant-files.py` with Playwright.
For an assembled viewer set `FILES_VIEWER` and run
`python -B tests/assistant_files_browser.py`. The browser checks cover expiry,
revocation, ownership changes, pending reads, thread changes and cancelled
approvals without sending a model request.
