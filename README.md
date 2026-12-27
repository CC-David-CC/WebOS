# WebOS source project

For releases, follow the [edition and browser cache checklist](deploy/PUBLIC-APP-CACHE.md). Changing an app changes its bundle address. Open desktops check for the new edition and let people save before reloading.

## GuitarCraft

Open **Apps → Audio Tools → GuitarCraft** to edit guitar tablature, see the score, play it back or export a copy. Guest Files last for the current session. Sign in to use account storage and browser QCodex. In Files, select a Guitar Pro project and choose **Open With → GuitarCraft**.

To try automation, open **Programming → qcodex → Open terminal**, enter `qcodex` and ask “In GuitarCraft make a blank nine-bar score called Practice at 98 BPM. Save Practice.gp, reopen it and export Proof.pdf.” Choose unused file names. See the [score editor and MCP guide](https://github.com/CC-David-CC/GuitarCraft/tree/06cb97e49c80744351ec9e8576a99abfe8e1c71f/webos) and [build and test instructions](deploy/GUITARCRAFT.md).

## qcodex in the browser

Sign in to WebOS and open **Apps**, **Programming**, **qcodex**. Follow the [file, document and saved chat guide](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-warm/README.md). Commands run automatically and can change your entire WebOS Files drive. The app shows model and chat naming charges separately. Opening the terminal and choosing a saved chat are free.

Try “Open WordCraft, write a short greeting in the new window and read it back.” qcodex can open an app and link one WordCraft, GridCraft, CADCraft or PdfCraft window automatically. Use **Apps** to choose an open document. [Type beside qcodex in WordCraft](deploy/QCODEX.md#write-together-in-wordcraft) or switch WebOS workspaces while it writes. To disconnect, choose **×** on the link bar or type `/exit` in qcodex. Esc and Ctrl+C stay in the terminal. Local images can go to the model and private chat history. For a picture, give its path in Files. WebOS does not fetch image URLs or capture the screen.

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
