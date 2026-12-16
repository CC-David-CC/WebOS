# Weather in the desktop and chats

Sign in and open Assistant under Office. Choose AI Chat or Open WebUI and expand **Browser tools**. Enable app commands with confirmation. A conversation can override its app default in the chat's Assistant settings. Turning the permission off invalidates pending commands. The browser cancels a pending request when you change conversations.

Ask the chat to show the forecast for Portland, Maine. Review the place and network disclosure and choose **Get forecast**. The same control is available through the command **/weather Portland, Maine**. Weather opens beside chat on a wide desktop when space allows. It can reuse an existing visible Weather window. If several places match, choose the full place and region. You can take over the window at any time. Neither command changes your saved home. The forecast appears in Weather and the chat receives the approved result. A chat's own history can retain those results.

## Location

The desktop keeps the latest fix in memory for this visible tab and session. Location can start automatically when browser permission is already granted. Otherwise, use the Location control or the location action in Weather. The browser still decides whether to grant access. The desktop control lists active apps and lets you turn it off. The watch pauses while the page is hidden, and ends on revocation or sign-out. Weather stays closed on sign-in.

Weather Maps can use a precise marker and request map and radar tiles for the displayed region. Weather rounds a device fix to 0.01 degrees per axis for forecasts. A series of refinements stays in the browser. Forecast refreshes are throttled, and the same rounded cell needs no extra request. No device fix goes to chat, preferences, saved places or memory. The named-city command uses the supplied name or a matching visible saved place. The browser can send a search term and a forecast area to weather services after approval.

## Reproduce the checks

Use the pinned component sources. Install the locked Weather dependencies in `apps/pohoda` and run `npm run typecheck`, `npm test` and `npm run build:webos` there. Run `npm test` in `apps/isobar`. The viewer builder accepts `--weather enabled` in the Files preview profile. Production assemblies already include both apps. A preview is a development fixture.

Run these from the WebOS assembly with Chromium and Playwright installed. Provider tests intercept network traffic.

    python -B tests/assistant_weather_browser.py
    python -B platform/desktop/tests/browser-location.py
    python -B platform/desktop/tests/assistant-weather.py
    python -B apps/pohoda/tests/forecast_browser.py --adapter assembly/viewer/weather-locations.mjs
    python -B apps/pohoda/tests/places_browser.py --adapter assembly/viewer/weather-locations.mjs
    python -B apps/isobar/test/location_browser.py --service platform/desktop/active-system/assets/desktop/browser-location.mjs --weather apps/pohoda/dist/pohoda.mjs
    PYTHONPATH=scripts python -B -m unittest discover -s tests -p test_assistant_browser_tools.py

Use the Open WebUI environment for `python -B apps/open-webui/webos/commands.py`. The desktop and command registry tests cover trusted clicks, cancelled actions, stale tabs and document identity. Before releasing, verify the previous catalog, all unaffected application bundles, both weather packages, runtime, desktop, chat command adapters and protected preview policy. Preserve the old viewer and service overrides for rollback. This batch requires no inference, worker, billing, model or database change.
