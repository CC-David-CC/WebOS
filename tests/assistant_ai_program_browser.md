# AI Chat control of Terminal (ARM64) and Python Notebook

Use this offline test with Python 3.11 or newer, Playwright 1.48 or newer, and its matching locally installed Chromium. Run with Python assertions enabled. The test expects a compiled WebOS viewer with the application catalog, ARM64 Linux guest image and JupyterLite assets. Keep `assistant_ai_program_host.js` alongside the Python test.

Set `VIEWER` to the local static viewer root, then run the test from the WebOS parent.

```sh
python3 -B tests/assistant_ai_program_browser.py --viewer "$VIEWER"
```

For a partial viewer rebuild, add `--overlay "$OVERLAY"`. The overlay takes precedence over the base viewer. The test loads the Python command rules from the parent of `tests/`. Use `--webos "$WEBOS"` to select another checkout. The default widths are 1480 and 390 pixels. Use `--width 390` to repeat one width.

## What this checks

- The real Desktop app loader, registry, consent controls and AI Chat wrapper bind each program to a signed-in session and saved conversation. The regular Terminal has a disconnected test PTY and receives no commands.
- Without a grant the browser offers neither program. With a grant only the selected program is available. The Python command rules check schemas, direct requests, arguments and results.
- Simultaneous and subsequent copies of a terminal action run only once in the browser's ARM64 guest. Manual typing, generation cancellation and Stop each prevent a pending input. At phone width the test uses View and Back to chat.
- Real JupyterLite and Pyodide read a cell, replace its source, run it, and return its output across four separate messages. The test checks that a second action cannot run in the same turn.
- Reselecting the same window cannot revive an older request. Changing conversations and returning clears the grant. Revoking app access blocks a pending edit, verified against the native cell source.

The harness uses synthetic window layout, account, permission records, composer, generation receipts, command requests and socket transport. It intercepts browser requests on a reserved invalid domain, blocks service workers and disables JupyterLite's service worker feature detection. It does not start services or contact a model. Full LibreChat rendering, server authorization, billing, account persistence, hardware keyboards and touch devices need separate testing.
