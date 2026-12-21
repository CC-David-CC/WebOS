# How to publish a WebOS edition

For browser QCodex releases, also use the [app and guest release checklist](../docs/browser-qcodex-release-checklist.md). After every batch, update the affected component guides and [WebOS status](../docs/browser-qcodex.md) with dated results and remaining checks.

A browser keeps the public parts of an app it has used. A changed app gets a new address. A person with WebOS open sees **Update** when a new edition is available. Save work and wait for active tasks to finish before choosing to reload. **Later** keeps the current desktop. Tabs opened before the update checker shipped need one normal reopening.

## What counts as a new edition?

| Item | What changes | How long a browser may use it |
| --- | --- | --- |
| Public app bundle | The SHA-256 directory in `assets/desktop/apps/APP/HASH/` covers the file inventory. Any changed file needs a new bundle address. | Up to one year in a private browser cache. Browsers can evict entries sooner. |
| qcodex disk | The disk SHA-256 selects its directory. Each gzip piece in `parts/` is named by its own SHA-256. | Up to one year. Only requested pieces are downloaded. |
| Engine files with stable names and older bundles whose inventory hash cannot be reproduced | The browser checks with the server before each reuse. | The server can return 304 when the file is unchanged. |
| Desktop, profile, app list and edition marker | Read from the active release. | No storage in this cache. |
| Identity, documents, chats, model calls, billing, account previews and authenticated endpoints | Use the existing access checks on every request. | Excluded. The existing application storage rules still apply. |

A year is a maximum age, not an update schedule. A new address works immediately. The browser can remove public downloads at any time. This scheme does not install a service worker or promise offline access. The legacy `offlineCache` flag stays false, and the legacy manifest version describes that retired worker.

## Build

1. Start from the current signed release. Keep the old viewer, Caddy configuration and service configuration available for rollback. Use new WebOS review branches. Commit and publish changed components, verify the remote tips, update the parent pins, then commit the parent. The parent commit is the edition recorded by the builder. Keep credentials, databases, signed requests, compiled outputs and private trial evidence out of Git.
   The parent stores SHA-1 repositories as Git submodules. The independent SHA-256 qcodex repository uses `component-sources.json`, like Motion Studio. Fetch that component into `apps/qcodex` and verify its full 64-character commit against the lock before building. Keep the local object format and the published repository in agreement.
2. Build from those exact commits. Keep previously published bundle paths intact. The viewer builder computes the bundle digest from each file name, byte count and content hash. A changed file requires a **new** digest directory and a matching entry in `assets/desktop/apps.json`. Preserve unmodified packages and their URLs. Do not use an arbitrary version string for a bundle digest.
3. For the dedicated qcodex guest, use [the disk and cache build instructions](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-credit/guest/GUEST.md) and [the account service guide](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-credit/server/README.md). Add `--terminal account-home --qcodex-inputs DIRECTORY` to the normal viewer build. The directory contains the verified public archive, dedicated disk and notices. Keep the original Terminal (ARM64) inputs unchanged.
4. Finalize `bootstrap.js`, `viewer-profile.json` and `assets/desktop/apps.json` before writing `assets/desktop/cache-manifest.json`. Its `id` is the 64 lowercase hex digits of SHA-256 over those three files concatenated in that order, **including** their exact newlines. Its `release` is the full 40-character WebOS parent commit. The second value covers shell-only changes. Never reuse the pair for changed code. Record the finished marker, profile, registry and all delivered assets in the release file inventory. Recompute the viewer release digest last.

The full builder and the single-app overlay builder both write that marker. Any other assembly path needs the same finalization. In an additive release the latest `appOverlays` entry carries the new parent. Keep the original assembler's provenance intact.

The ksu.codes Desktop also has a retained Public Safety menu. When changing the Desktop host, use `retain_menu(previous, deployed, proposed)` from `scripts/assemble_public_safety.py` with the previous Desktop source bytes, the deployed `app.js` and the proposed source bytes. It checks that the previous source plus those five launchers reproduces the deployed file exactly. Use the returned bytes for the new viewer and its inventory. Stop if a different menu edit is present.

## Check the release and generate the header rules

Use Python 3.12 or newer and Node 24 on the build host. Set `PREVIOUS` and `NEXT` to the old and staged public viewer directories and `PRIVATE_STAGE` to a private staging directory outside either viewer. Run from the clean WebOS parent checkout.

```sh
set -eu
PARENT=$(git rev-parse HEAD)
python3 -B tests/test_public_app_cache.py
python3 -B scripts/verify_viewer_apps.py "$NEXT" --catalog apps/launchers.json
python3 -B deploy/public_app_cache.py "$NEXT" --previous "$PREVIOUS" \
  --parent "$PARENT" > "$PRIVATE_STAGE/public-app-headers.caddy"
```

For a sparse overlay, use the previous root as the first argument and add `--overlay "$OVERLAY"` to the last command. Check the complete staged viewer and its inventory before activation. A changed file under an old public bundle URL, missing piece, stale edition or changed preview list stops the check. Rebuild and fix the source when it fails. The generated header fragment is specific to this edition.

## Stage, switch and recover

1. Replace the **previous app cache fragment** in a private copy of the ksu.codes site block with the generated fragment. On the first installation replace only the existing global `header >Cache-Control "no-store"` line in that block. Keep the remaining routes, preview proxy, security headers and other sites intact. Include the matching viewer root in both root directives and the signing gateway. Check any path-specific browser policies, especially Notebook, against the new bundle paths.
2. Validate the complete candidate and backup with `caddy validate --adapter caddyfile --config FILE`. Test the exact staged assets and signed services in isolation. Confirm ordinary GET and HEAD requests for public app bundles receive the generated private policy, and that requests with Authorization, preview URLs, the desktop and the edition marker remain uncached. Check the old root independently. Retain the old edition's files for open tabs. Never edit a hard-linked release in place.
3. Use the shared deployment lock at `/run/lock/webos-walkthrough-cutover.lock`. Recheck the active roots, backups, service digests, open requests, settlements and active connections. Use the reviewed release controller and a quiet window. Activate the compatible signing gateway first, then the matching viewer and headers on both roots. Keep the inference and billing workers running. Record the exact commits, asset hashes, lock window, package digest and recovery path in the private release receipt.
4. Check the live profile, marker and menu. In a fresh browser, load an ordinary app twice and verify the second load reuses a cached file. Change to a different tested edition in isolation and verify a new URL downloads immediately. Check guest and signed-in access and the protected previews. For qcodex, also verify a cold start, a browser restart, a real file write, model charge and fresh-device resume.
5. Open desktops read the marker on startup, every five minutes while visible and on return. A changed marker offers a user-controlled reload. Test with an unsaved draft. An update must never silently close a document or end a running job. See the [Desktop update behavior](https://github.com/CC-David-CC/desktop/blob/webos/qcodex-desktop/README.md).
6. If a gate fails after activation, use the tested controller to restore the preceding viewer, headers and compatible gateway under the same lock. Preserve records already created. Verify the restored marker and both roots. An earlier edition has its own addresses, so users can return to it without clearing site data. Never clear private browser storage to force an update.
