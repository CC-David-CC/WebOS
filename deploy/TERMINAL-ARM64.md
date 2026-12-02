# Terminal (ARM64) loopback qualification

The desktop menu entry **Programming → Terminal (ARM64)** is present when the
viewer is built with `--terminal-arm64-inputs` and `--terminal account-home`.
The latter enables the existing x86 Files device. The x86 guest uses its
existing kernel and image with an added `/workspace` link to `/home/guest`.
The separate ARM64 guest boots a pinned, reproducible EROFS image and mounts
the same account Files service directly at `/workspace`.

## Build and start

Initialize these pinned submodules in the terminal release branch.

```sh
git submodule update --init --depth 1 -- apps/terminal apps/terminal-arm64 \
  apps/linux engines/v86 platform/desktop platform/runtime platform/login \
  platform/accounts platform/storage apps/files apps/help apps/calculator \
  apps/text apps/pohoda apps/wordcraft apps/pdfcraft libraries/codemirror
npm ci
npm ci --prefix platform/runtime/active-system/tools/app-builder
```

Use fresh directories outside the checkout. The ARM64 disk recipe needs
mkfs.erofs 1.9.1, Node 24, curl and tar. The x86 downloader checks the
existing runtime and image hashes recorded in Git.

```sh
node apps/terminal-arm64/prepare-runtime.mjs /tmp/terminal-arm64-inputs
node scripts/terminal_x86_inputs.mjs /tmp/terminal-x86-inputs
node scripts/build_viewer.mjs --profile files-preview \
  --terminal account-home --terminal-x86-inputs /tmp/terminal-x86-inputs \
  --terminal-arm64-inputs /tmp/terminal-arm64-inputs --output /tmp/terminal-preview
```

Run the development server with the locked Python dependencies from
`deploy/backend-requirements.lock`. It uses separate local Accounts and Files
state and binds to loopback.

```sh
PYTHONPATH=platform/storage/src:platform/runtime/src:platform/accounts/src \
  python scripts/run_development.py --public-root /tmp/terminal-preview \
  --private-root /tmp/terminal-preview-state --port 17689
```

At http://127.0.0.1:17689, open Apps → Programming and launch each Terminal.
Run `uname -m` and `ls /workspace` in each. Save in nano on ARM64, edit the
same path on x86, and reopen or download it in System Tools → Files.

## Timing and tests

Run the saved checks from [the app's README](../apps/terminal-arm64/README.md).
The startup measurement runs from clicking the launcher to the workspace
shell prompt. Cold starts use a new Chromium context. Warm starts close and
reopen the shell in the same tab. x86 reuses its running guest and ARM64
boots a fresh guest in the warmed tab. Each kernel has one online CPU.
The two guest workloads measure elapsed Linux time through `/proc/uptime`
at 10 ms resolution. Report the three individual measurements and median.

For a hosted release, assemble the qualified files over the then-current
viewer manifest and retain its previous release pointer for rollback. Keep
the ARM64 launcher, application registry entry, runtime and x86
`/workspace` image in one release. The account backend and database need
no migration for this feature. Qualify the two-shell and Files flows against
the resulting viewer before swapping the production pointer.
