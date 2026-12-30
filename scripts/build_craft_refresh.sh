#!/usr/bin/env bash
# Build the engine and any dedicated worker. Run from a clean, pinned checkout.
set -euo pipefail
if [[ $# -ne 3 ]]; then
    echo "Usage: $0 APP SOURCE_DIRECTORY OUTPUT_DIRECTORY" >&2
    exit 2
fi
app=$1
source_dir=$(realpath "$2")
mkdir -p "$3"
output=$(realpath "$3")
: "${CRAFT_FONTS_DIR:?Set CRAFT_FONTS_DIR to the pinned craft-fonts checkout}"
: "${CARGO_TARGET_DIR:?Set an absolute target directory outside the source tree}"
[[ "$CARGO_TARGET_DIR" = /* && "$CRAFT_FONTS_DIR" = /* && -d "$CRAFT_FONTS_DIR" ]]
scripts=$(dirname "$(realpath "$0")")
cd "$source_dir"
if [[ -f webos/craft-fonts.rev ]]; then export CRAFT_FONTS_REQUIRED=1; fi
if [[ -f craft-i18n.rev ]]; then
    export CRAFT_I18N_REQUIRED=1
else
    unset CRAFT_I18N_DIR CRAFT_I18N_REQUIRED
fi
if [[ "$app" == pdfcraft ]]; then export PDFCRAFT_SYSTEM_FONTS=0; fi
PYTHONPATH="$scripts" python3 -B -c 'import sys
from pathlib import Path
from package_craft_engine import resources
resources(sys.argv[1], Path.cwd())' "$app"
[[ -z "$(git status --porcelain --untracked-files=no)" ]]
export CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_LTO=off CARGO_INCREMENTAL=0
export CARGO_PROFILE_RELEASE_OPT_LEVEL=s CARGO_PROFILE_RELEASE_CODEGEN_UNITS=32
export CARGO_PROFILE_RELEASE_INCREMENTAL=false CARGO_PROFILE_RELEASE_STRIP=debuginfo
export CARGO_BUILD_JOBS="${CARGO_BUILD_JOBS:-4}" RAYON_NUM_THREADS="${RAYON_NUM_THREADS:-4}"
case "$app" in
    photocraft|materialcraft|vectorcraft) export RUSTUP_TOOLCHAIN=1.100.0 ;;
    filmcraft|lightcraft|pdfcraft|effectcraft|anicraft|designcraft|figcraft|texturecraft|soundcraft|wordcraft|deckcraft|cadcraft|gridcraft)
        export RUSTUP_TOOLCHAIN=1.99.1 ;;
    *) echo "Unknown app" >&2; exit 2 ;;
esac
bindgen="${WASM_BINDGEN:-wasm-bindgen}"
expected=0.2.129
if [[ "$app" == photocraft || "$app" == materialcraft ]]; then expected=0.2.130; fi
[[ "$("$bindgen" --version)" == "wasm-bindgen $expected" ]] || { echo "Select wasm-bindgen $expected" >&2; exit 1; }

function compile_craft_module() {
    local package=$1 folder=$2 module=$3 mode=$4
    local target="$CARGO_TARGET_DIR/wasm32-unknown-unknown/release"
    local artifact="$target/$package.wasm"
    cargo build --locked --release --target wasm32-unknown-unknown -p "$package"
    if [[ ! -f "$artifact" ]]; then artifact="$target/${package//-/_}.wasm"; fi
    mkdir -p "$output/$folder"
    "$bindgen" --target "$mode" --no-typescript --remove-name-section --out-name "$module" \
        --out-dir "$output/$folder" "$artifact"
}
package="$app-web"
if [[ "$app" == anicraft ]]; then package=anicraft; fi
compile_craft_module "$package" "$app" engine web
case "$app" in
    pdfcraft) compile_craft_module pdfcraft-ocr-worker ocr ocr web ;;
    vectorcraft) compile_craft_module vectorcraft-plugin-worker vworker vectorcraft-plugin-worker no-modules ;;
esac
case "$app" in
    photocraft)
        cargo build --locked -p photocraft-cli
        python3 -IB webos/catalog.py "$CARGO_TARGET_DIR/debug/photocraft-cli" "$output/$app" ;;
    wordcraft|deckcraft|gridcraft|pdfcraft)
        registry_package="$app-mcp"
        if [[ "$app" == pdfcraft ]]; then registry_package=pdfcraft-automation; fi
        cargo run --locked -p "$registry_package" --example webos_registry >"$output/$app/mcp-tools.json" ;;
esac
