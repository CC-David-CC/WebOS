# Git source formats in WebOS releases

WebOS accepts SHA-1 and SHA-256 Git repositories in the same assembly. Existing repositories can continue receiving commits in their original format. The owner chooses the format when creating a repository. Turnover is the first independent SHA-256 source selected by this SHA-1 assembly. GitHub sets a repository’s object format at creation. [GitHub repository formats](https://blog.github.com/changelog/2026-12-03-sha-256-git-repositories-are-now-in-public-preview/)

## Select and check out a component

A native Git submodule records a commit in the assembly’s object format. For a repository using a different format, commit its checkout path, HTTPS URL, object format and full Git commit in the assembly’s component source lock. A path has one owner. The reader rejects overlapping paths and mismatched hash lengths. Add the independent checkout directory to the parent’s ignore file. [Component source lock](../component-sources.json) · [Git object format compatibility](https://git-scm.com/docs/git-init)

From the WebOS checkout, initialize the required native submodules as usual. Install the locked sources for the selected parent commit with the following commands.

```sh
python3 scripts/component_sources.py checkout
python3 scripts/component_sources.py verify apps/field-service apps/turnover
```

The checkout fetches the exact commit, independently of subsequent branch changes. Rerunning it updates a clean component to a new pin. A changed working copy is preserved. For a staged assembly preview, pass `--revision :`. To reproduce an older assembly, check out its parent commit and initialize the components it selects. Historical parents without a source lock resolve through their Git links.

## Read a release

`parentCommit` and `components` identify the assembly and packaged sources. `sourceObjectFormats` states which Git algorithm produced each ID. `lockedSources` lists independent checkouts selected by that assembly. An entry there may precede a launcher or a shipped build. Git IDs are 40 lowercase hexadecimal digits for SHA-1 or 64 for SHA-256. The bytes of every published file and the release manifest itself continue to use SHA-256.

To check metadata in either a historical or current release, use the verifier on the downloaded manifest. Packaging and deployment also check the actual source and file bytes.

```sh
python3 scripts/component_sources.py verify-release viewer-release.json
```

## Future SHA-1 retirement

Both formats are supported now. The owner sets the date for adopting SHA-256 across newly created repositories. At that point, record the policy and audit creation tools, CI, source consumers and release tooling against a SHA-256 repository. Existing SHA-1 repositories still build and deploy during that phase.

A later decision can retire SHA-1 from new releases. Inventory the still-active SHA-1 sources and upstream dependencies first. For any repository the owner chooses to replace, retain the original repository, map the cutover revisions and compare the built files. Exercise a clean checkout, deployment and rollback before switching the source pin. Move the parent assembly separately when its tooling and dependencies are ready.

Consider a write cutoff only when supported production builds and rollbacks no longer need new SHA-1 pins. Keep historical manifests and their original IDs readable so old releases can still be verified. No migration date is scheduled.
