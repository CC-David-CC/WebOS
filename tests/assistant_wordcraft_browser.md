# WordCraft live editing from Open WebUI

Run this test after assembling the Desktop viewer and compiling the Open WebUI frontend. It needs Python 3.11 or newer, Playwright for Python with WebSocket routing support (1.48 or newer), and its matching Chromium already installed. Run with assertions enabled.

From the repository root, set VIEWER to the local static root containing desktop-apps.js, style.css, assets/desktop/apps.json and wordcraft/index.html with its engine assets.

```sh
python3 -B tests/assistant_wordcraft_browser.py --viewer "$VIEWER"
```

For separate build locations, use any of the optional flags below. An overlay supplies newer viewer files first. The WebUI directory defaults to apps/open-webui in this checkout, and the renderer defaults to its build directory.

```sh
python3 -B tests/assistant_wordcraft_browser.py \
  --viewer "$VIEWER" --overlay "$OVERLAY" \
  --webui "$WEBUI" --renderer "$RENDERER"
```

The test opens two adjacent windows and uses the compiled chat renderer, Desktop command registry, consent controls, Python command broker and native WordCraft engine. It checks an attachment in a saved conversation, source-scoped command selection, three numbered steps, Undo and Redo, manual takeover, and rejection of a stale insertion after Stop. The final check reads the actual draft from the engine.

The isolated shell, signed-in session, saved messages, note extraction, model choices and transport are simulated. There is no account storage, service startup, model request or billing. All HTTP and WebSocket traffic is intercepted in Chromium. The test uses reserved invalid domains and runs without an HTTP server. It checks the SHA-256 of the local WebAssembly module after reassembling it in the browser.

Keep assistant_wordcraft_host.js alongside the Python file. No environment file, token or additional data fixture is needed.
