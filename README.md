# WebOS source project

Use the [WebOS MCP tool standard](docs/mcp-tools.md) when connecting an app to an assistant. It defines `mcp__<app>__<tool>`, browser dispatch and how to count completed actions across retries.

For releases, follow the [edition and browser cache checklist](deploy/PUBLIC-APP-CACHE.md). Changing an app changes its bundle address. Open desktops check for the new edition and let people save before reloading.

## QCodex in the browser

Sign in and choose **Apps → Programming → qcodex**. Open the terminal and run `qcodex`. Try “Open WordCraft, write a short greeting in a new document and read it back.” Use **Apps → Edit together** to link a file that is already open. Start with a copy. Commands can change account files automatically, and local images may go to the model and into chat history. The **CC** display separates model and chat title charges.

Use the [shared app directory](https://github.com/CC-David-CC/webos-qcodex/blob/96e450b1f118459015ba2bdc2794a6f13e2a96a21e80d2a6d7b4785df61de6d6/docs/browser-qcodex-179.md) in browser QCodex. Ask **Which apps can edit this document?** or **Compare all available app tools.** Each terminal sees the tools for its current task and keeps its own editor connection. Two terminals can work in parallel on different apps. Files still belong to the signed-in account.

On 21 December 2026, [ksu.codes](https://ksu.codes/) viewer `91fb2f8d9600` offered **nine editors** through browser QCodex. An ordinary chat starts with 25 tools. A full comparison can load 278 app and service functions plus 13 terminal functions. The directory listed 182 launchable apps. Eleven had tools, including Files and Weather.

Signed Qwen4 runs across successive editions saved and reopened a DOCX, recalculated an XLSX, edited PPTX speaker notes, rotated a PDF page and measured two solid models. Later checks mirrored PNG and SVG copies, saved a two-layer PhotoCraft project and measured DXFs in both CAD editors. [See the results and limits for each edition](docs/QCODEX-EDITOR-RELEASES.md).

Ask QCodex to reopen a saved WordCraft document and check the title and body separately. The [signed test](docs/QCODEX-EDITOR-RELEASES.md#wordcraft-formatting-on-21-december-2026) verified both styles and recorded the extra tools the model used. For Linux, see the [five desktop workflows](docs/QCODEX-EDITOR-RELEASES.md#linux-desktop-checks-with-qcodex).

- [Tool names and counts](docs/browser-qcodex-tools.md) and [source revisions](docs/browser-qcodex-sources.md)
- [Browser QCodex](https://github.com/CC-David-CC/webos-qcodex/blob/96e450b1f118459015ba2bdc2794a6f13e2a96a21e80d2a6d7b4785df61de6d6/docs/browser-qcodex-179.md), [Native QCodex](https://github.com/CC-David-CC/codex/blob/27faccc57ef346b32f8d7c526af4d10a99d31f8f/docs/browser-qcodex-179.md) and [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/ae74dc249cd313dd1699bd5ada171423672e31ba/docs/browser-qcodex-179.md)
- [Editor release notes](docs/QCODEX-EDITOR-RELEASES.md), [workflow review](docs/browser-qcodex-179-review.md) and [release checklist](docs/browser-qcodex-release-checklist.md)

The [launcher catalog](apps/CATALOG.md) and [deployment guide](deploy/QCODEX.md) cover the separate ARM64 guest and account integration. The original Terminal (ARM64) remains available.

## OpenViking and the two WebOS chat apps

Use the [live editing guide](docs/craft-editor-control.md) to work beside WordCraft, GridCraft or PdfCraft. You can also [run Python or use the ARM64 browser terminal](https://github.com/CC-David-CC/open-webui/blob/webos/craft-live/webos/USING-OPENVIKING.md#use-python-notebook-or-terminal-arm64) in a window you select. The guide covers access, costs, disconnection and recovery.

**[Try the three-question OpenViking demo on ksu.codes](https://github.com/CC-David-CC/open-webui/blob/webos/craft-live/webos/USING-OPENVIKING.md)**.
Try two sample notices, open an app with `/open` and write beside chat in WordCraft. See [editor support and verification](docs/craft-editor-control.md) for supported actions, phone controls, shared history and receipts.

This branch pins the matching [Desktop](platform/desktop), [Open WebUI](apps/open-webui) and [AI Chat](apps/ai-chat) components. The [integration guide](deploy/openviking/README.md) explains the **Sources and tools** menu, service boundaries, build and tests. Use the [live viewer manifest](https://ksu.codes/viewer-release.json) to identify the active assembly.

## Project inventory from December 12, 2026

**179 launchers on [ksu.codes](https://ksu.codes/)** on December 12, 2026. The signed-in menu showed all 179 and the guest menu showed 151. Turnover is included under Management. The 178 browser packages include one Grid Tools package for both Fabrication Studio and Mesh Editor.

Linux X11 (ARM64) is the active graphical Linux launcher under Programming. The slower [Linux X11](https://github.com/CC-David-CC/linux-x11) launcher is deprecated and disabled on ksu.codes. Both Terminal launchers remain available.

[Launcher and source matrix](apps/CATALOG.md) · [Menu paths and guest visibility](apps/launchers.json) · [Release notes](deploy/ACTIVE-RELEASE.md)

[Release manifest](https://ksu.codes/viewer-release.json) · [Build](https://ksu.codes/viewer-build.json) · [Desktop profile](https://ksu.codes/viewer-profile.json) · [Bundle registry](https://ksu.codes/assets/desktop/apps.json)

Organized source for future WebOS development. Start with [START-HERE.md](START-HERE.md) and the [historical source-organization matrix](migration/APP-MATRIX.md), sorted by category with functional priorities, source locations, interfaces and build gaps. Applications are independent Git repositories pinned by this parent.

The existing Desktop/Workspace viewer is in platform/desktop/active-system/. The unsolicited replacement implementation and its parent builder/browser harnesses are removed. This repository does not claim a currently assembled replacement website or full beta parity. Neither website is changed by source organization.

## Build the core viewer from a checkout

Use Git with Git LFS, Node.js 24, Python 3.12 or later, and Rust 1.95 with
the `wasm32-unknown-unknown` target. WordCraft also uses Trunk 0.21.14 and the
`wasm-bindgen-cli` version in its `Cargo.lock`.

```sh
git clone --branch webos/craft-live --recurse-submodules https://github.com/CC-David-CC/WebOS.git
cd WebOS
git submodule status --recursive
npm ci --ignore-scripts --no-audit --no-fund
(cd apps/pohoda && npm ci --ignore-scripts --no-audit --no-fund)
webos_build_dir=$(mktemp -d "${TMPDIR:-/tmp}/webos-build.XXXXXXXX")
```

Keep full submodule history. The backend packager uses the Accounts revision
`c53a2f64b287b1f59bd90cdcd355766c5d713e63`, an ancestor of the selected
Accounts commit. The WordCraft build also uses earlier shared-library revisions.

Follow the **Complete browser assets** instructions in
[WordCraft's WebOS build guide](https://github.com/CC-David-CC/wordcraft/blob/edeb4a090cd301cd7d4405e20af795007b37b69b/webos/README.md#complete-browser-assets). Use
`$webos_build_dir/wordcraft` as its site output. The Git submodules under
`assets/` provide the fonts and translations. Select the exact revisions in
`apps/wordcraft/webos/craft-fonts.rev` and `apps/wordcraft/craft-i18n.rev` in
separate detached checkouts. Prepare the two bare providers from
`libraries/egui` and `libraries/craft-libs` with every revision for their
respective upstream URLs listed in WordCraft's `Cargo.lock`. Keep the providers
and compiler cache outside the assembly.

```sh
node scripts/build_viewer.mjs \
  --output "$webos_build_dir/viewer" --wordcraft-site "$webos_build_dir/wordcraft"
python3 scripts/package_viewer_backend.py \
  --output "$webos_build_dir/backend" --archive "$webos_build_dir/backend.tar.gz"
```

The default viewer assembles Calculator, Files, Text, WordCraft, Help, Weather
and Weather Maps. Additional applications supply their own separately built
inputs through the viewer build's app-specific flags. The build receipts in the
output directories identify the component revisions and files.
