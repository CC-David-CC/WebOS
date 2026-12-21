# Browser QCodex 0.179.0 sources

## WordCraft selection on 21 December 2026

Signed viewer `91fb2f8d9600132fe7644a5aafde229b59862fc051060dd0bb1d43edfe4e50e1` used the [WebOS source](https://github.com/CC-David-CC/WebOS/tree/c3b35415d26e7ba35bc918e69b18cafed5cfe88b) with [WordCraft `f55f762561cd`](https://github.com/CC-David-CC/wordcraft/commit/f55f762561cdc9efe24d5d7d2dcd27eff6d5cbf7) at `apps/wordcraft`. This Git submodule is separate from the [component list](https://github.com/CC-David-CC/WebOS/blob/c3b35415d26e7ba35bc918e69b18cafed5cfe88b/component-sources.json). The [browser client](https://github.com/CC-David-CC/webos-qcodex/tree/a17d08e9e452b0e14d689216e13a00fb0c6158282cc0d936e3d83180ad3d24f8) stayed at the preceding version, as did the ARM64 guest, signed service and eight other editors. The release check verified 1,118 HTTPS paths. The app exposed the same 20 WordCraft functions.

The [model test](QCODEX-EDITOR-RELEASES.md#wordcraft-formatting-on-21-december-2026) checked the style at the agent’s selection after saving. The Linux guides cover separate native tests and may include newer desktop changes. See [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/ae74dc249cd313dd1699bd5ada171423672e31ba/docs/browser-qcodex-179.md), [GridCraft](https://github.com/CC-David-CC/gridcraft/blob/eebd45f37a5f1157c5f694e6a85e1a879d9c5ae6/docs/browser-qcodex-179.md), [DeckCraft](https://github.com/CC-David-CC/deckcraft/blob/5eda7f847a8936351ecb46c493062439fc268ed0/docs/browser-qcodex-179.md), [PdfCraft](https://github.com/CC-David-CC/pdfcraft/blob/38b95465a85d45eb5315a590a037b7285b456bc3/docs/browser-qcodex-179.md), [SolidCraft](https://github.com/CC-David-CC/solidcraft/blob/e4bb9249a6b49630f7491d412f2cce8ac7c6d2e7/docs/browser-qcodex-179.md).

## Named artwork copies on 21 December 2026

Signed viewer `d78b3f5937ca446635e9a23d960f4dcc6086c75d49e8dc9b5484dbbaae953ad3` uses [the WebOS component list](https://github.com/CC-David-CC/WebOS/blob/b12339ab1fb5fcc5c516cd336b260c5f9b25ed89/component-sources.json) and [the QCodex client](https://github.com/CC-David-CC/webos-qcodex/tree/a17d08e9e452b0e14d689216e13a00fb0c6158282cc0d936e3d83180ad3d24f8). This build asks QCodex to create the copy directly and treats the editor’s verified path and size as evidence. When there is no linked canvas, the PhotoCraft adapter explains which operations are available. The [preceding client](https://github.com/CC-David-CC/webos-qcodex/tree/aea70be059d175d92befaa57839ceb868ccbe4b8e2166308f80114cb24804238) in [the previous WebOS pin](https://github.com/CC-David-CC/WebOS/blob/d2ecdd20528546c4eaf8ac90aedfaf49670e65b4/component-sources.json) paired named copies with the initial goal and request. Only the QCodex launcher changed. All editor builds, the guest and the server package stayed at their previous versions. The public and signed viewer hashes matched, and we checked 1,091 runtime paths after activation.

## Graphics and DXF viewers on 21 December 2026

Signed viewer `68b3a3382c01cc9fa19d7997c5a09ad9316974bc9481b6008cde4c505a750cbe` used ARM64 QCodex 0.179.0. The earlier graphics viewer was `7780806335e75b7074185de895dec83284f0392c3dc58c2beea87df0d63082d3`. The later edition added both DXF editors and a PhotoCraft startup fallback. The signed service and ARM64 guest were unchanged. The [WebOS source](https://github.com/CC-David-CC/WebOS/tree/e83bc3cb1c8773a1fab2549524a351f76ed7b6c9) includes the viewer fix. The [client source](https://github.com/CC-David-CC/webos-qcodex/tree/1e02122944d0be52568eac90230e95078f833d7c6c116ea99db30b36ea5e180b) includes the read queue. The [updated tests and guide](https://github.com/CC-David-CC/webos-qcodex/blob/96e450b1f118459015ba2bdc2794a6f13e2a96a21e80d2a6d7b4785df61de6d6/docs/browser-qcodex-179.md) describe the same client.

| Editor | Engine used by the viewer | Signed workflow guide |
| --- | --- | --- |
| PhotoCraft | [`07b7ae10ad7b`](https://github.com/CC-David-CC/photocraft/tree/07b7ae10ad7b0bc881786f6d594293a2bcc1aed8) | [Tested workflow](https://github.com/CC-David-CC/photocraft/blob/4bf8af9814c6b4ae7d1e6dfaacc837f398514086/docs/browser-qcodex-179.md) |
| VectorCraft | [`8031393b4753`](https://github.com/CC-David-CC/vectorcraft/tree/8031393b4753519aea1344ca547c07845a9e9540) | [Tested workflow](https://github.com/CC-David-CC/vectorcraft/blob/d0526a18261be53809ad9d8e7c80b922be564302/docs/browser-qcodex-179.md) |
| CADCraft | [`2877c11c0afe`](https://github.com/CC-David-CC/cadcraft/tree/2877c11c0afedf1d2858dad82445ddd0ca6d53a3) | [Tested workflow](https://github.com/CC-David-CC/cadcraft/blob/780dc72f142873c43241f1c473c0bb176eeb3b77/docs/browser-qcodex-179.md) |
| OpenCADStudio | [`54dc67f8a517`](https://github.com/CC-David-CC/OpenCADStudio/tree/54dc67f8a5177a3d9869a79645b4413ace654de4) | [Tested workflow](https://github.com/CC-David-CC/OpenCADStudio/blob/e081fafe20066645c4919052ffa6e100d9cdb83d/docs/browser-qcodex-179.md) |

The [Files guide](https://github.com/CC-David-CC/files/blob/d7e52d407e3b671b99112ab63e547950bdeee6c0/docs/browser-qcodex-179.md) and [FFmpeg guide](https://github.com/CC-David-CC/engine-ffmpeg/blob/81932169b9d63db67a3669a6756d46065899f5ba/docs/browser-qcodex-179.md) record the audio check. Guide revisions can be newer than engine pins. The [release evidence](QCODEX-EDITOR-RELEASES.md) separates signed operation from the smaller, isolated CADCraft package.

## Browser client for overlapping inspections

The [browser client at `1e02122944d0`](https://github.com/CC-David-CC/webos-qcodex/commit/1e02122944d0be52568eac90230e95078f833d7c6c116ea99db30b36ea5e180b) uses the same ARM64 guest and signed service code as viewer `daa756588e8b`. Two isolated builds produced the same JavaScript entry file with SHA-256 `a4ee6f6b73696342b122542300b9d976aebd402d159f6e9146fe0ff74329c49b`. See the [terminal checks](QCODEX-EDITOR-RELEASES.md) for test scope.

## Earlier catalog build on 21 December 2026

The [signed results](QCODEX-EDITOR-RELEASES.md) use viewer `daa756588e8befcab38dadb1eb7c0d98a2d614ea761739027638a4e00c1deabf`. These pins record the tested code. Later guide updates are linked from the results.

| Component | Verified source |
| --- | --- |
| Browser QCodex and signed relay | [`e28978e3bc41`](https://github.com/CC-David-CC/webos-qcodex/commit/e28978e3bc41d4901acadaa2b10af3a6979f4452c312477a58f73ce3805c1c53) |
| ARM64 guest source | [`a45bf2301525`](https://github.com/CC-David-CC/codex/commit/a45bf2301525ef0082872c6338d8f2b9b9cf011c) |
| WebOS desktop shell | [`3455e5c76072`](https://github.com/CC-David-CC/desktop/commit/3455e5c760729d4455f6835dbfbc52698f81b459) |
| PdfCraft | [`2f4e9822fc69`](https://github.com/CC-David-CC/pdfcraft/commit/2f4e9822fc69531d5f3422cd50021d99034d7e10) |
| DeckCraft | [`ec580318efee`](https://github.com/CC-David-CC/deckcraft/commit/ec580318efeed9a97db6ef96a0f3ad33cf78ce51) |

The [component manifest](../component-sources.json) selects the browser client. The other three components are Git submodules. [The guest lock](https://github.com/CC-David-CC/webos-qcodex/blob/e28978e3bc41d4901acadaa2b10af3a6979f4452c312477a58f73ce3805c1c53/guest/guest-lock.json) records the native build. The ARM64 disk SHA-256 is `3e3743fba3b059e8157786a016f67b80184db1eace6df118adfd5354076a5860` and the QCodex bundle SHA-256 is `196973541ae8bef438ac19614693e16961efdf921f1f92b5ac7c1a5089351ccf`. Two isolated package builds reproduced the same files. [Review the test results](QCODEX-EDITOR-RELEASES.md).

## Previous five-editor viewer

The [editor release record](QCODEX-EDITOR-RELEASES.md) separates results by viewer. The five-editor viewer is `44d8252d090042ae5f89fb04d22211ab6893fa2df442b3a801a2c3ceb3d70c06`. Its [browser client](https://github.com/CC-David-CC/webos-qcodex/tree/bdaf1f20dc67f981c8cf9005e5ef1b9abb65c3a85404e375b59053a0679414ab) includes the complete-menu streaming fix. This review branch pins that source in [component-sources.json](../component-sources.json). The editor guides link the native launcher work separately. Those Linux-only changes do not replace the browser engine pins.

## Earlier signed WordCraft profile

The following historical inventory describes viewer `e01086009270fe78d1c3217102482ef0255d5a1c2c657d1f5e9f3f1f4564a140` from 20 December 2026.

## Guest and viewer

- The [runtime lock](https://github.com/CC-David-CC/webos-qcodex/blob/de18716d6ec49d66dcc00c91184d7ac40e89d58c1914970efd3f06015f979597/runtime-lock.json) identifies the [guest recipe](https://github.com/CC-David-CC/webos-qcodex/blob/de18716d6ec49d66dcc00c91184d7ac40e89d58c1914970efd3f06015f979597/guest/GUEST.md) and the [native CLI](https://github.com/CC-David-CC/codex/tree/3e0f7999a06db1dc2715f9eb9032b3a161c477c0). Its 383,651,840-byte disk has SHA-256 `bf9bcefba971ee74ae095105a5790f4c9ea9aa0ee9b9b376153111b5508176ff`. The browser loads 732 parts of up to 512 KiB each.
- [The WebOS component file](../component-sources.json) records the browser source separately. The native CLI comes through the guest recipe. [The parent tree](https://github.com/CC-David-CC/WebOS/tree/12f69a08059add02c2d55c896c86af15d8858b2f) pins Desktop, apps and engines. Documentation commits leave those revisions unchanged.
- In the comparison with the viewer build inputs, changes to the published QCodex, Desktop and WordCraft trees were confined to tests and documentation. The release identifier describes packaged assets. Reproducing them also requires the build inputs, exact viewer profile and binaries.
- The earlier `b3aa7ab0` native build and `d44e74c5` disk are retained in the [historical review](browser-qcodex-179-review.md). Use the matching guest, service and profile for a retest.

## Component pins

This table records the earlier build. For subsequent versions, follow the dated entries at the top, including the WordCraft engine change.

Follow a guide for usage and test coverage or the revision link for source. The guest row records the CLI dependency of the QCodex image. The SolidCraft and PhotoCraft guides also include later graphics reports. Those reports changed only README files.

| Guide | Repository | Location or dependency | Source revision |
| --- | --- | --- | --- |
| [WebOS](browser-qcodex.md) | `WebOS` | `.` | [`12f69a08059a`](https://github.com/CC-David-CC/WebOS/commit/12f69a08059add02c2d55c896c86af15d8858b2f) |
| [Browser QCodex](https://github.com/CC-David-CC/webos-qcodex/blob/5cd4b76dadacdf63a1cb199c8b40bea426f22f8d1fbd4c8c8f2ae8412150fccd/docs/browser-qcodex-179.md) | `webos-qcodex` | `apps/qcodex` | [`de18716d6ec4`](https://github.com/CC-David-CC/webos-qcodex/commit/de18716d6ec49d66dcc00c91184d7ac40e89d58c1914970efd3f06015f979597) |
| [Native QCodex](https://github.com/CC-David-CC/codex/blob/27faccc57ef346b32f8d7c526af4d10a99d31f8f/docs/browser-qcodex-179.md) | `codex` | `guest` | [`3e0f7999a06d`](https://github.com/CC-David-CC/codex/commit/3e0f7999a06db1dc2715f9eb9032b3a161c477c0) |
| [Terminal ARM64](https://github.com/CC-David-CC/terminal-arm64/blob/6608b4fa568240597f53ba48272cd49acb2d33b4/docs/browser-qcodex-179.md) | `terminal-arm64` | `apps/terminal-arm64` | [`93a251910dcb`](https://github.com/CC-David-CC/terminal-arm64/commit/93a251910dcba38985323d93699e2f4c29c54407) |
| [Desktop](https://github.com/CC-David-CC/desktop/blob/4c0513fc2aa65f7a539b4323a76184e9da2ff8f4/docs/browser-qcodex-179.md) | `desktop` | `platform/desktop` | [`8de3a881728b`](https://github.com/CC-David-CC/desktop/commit/8de3a881728b2470f38803798b0c800f23a34d0e) |
| [Files](https://github.com/CC-David-CC/files/blob/d7e52d407e3b671b99112ab63e547950bdeee6c0/docs/browser-qcodex-179.md) | `files` | `apps/files` | [`949fccf1db46`](https://github.com/CC-David-CC/files/commit/949fccf1db467be8519aab0851c623207bee9e4d) |
| [Weather](https://github.com/CC-David-CC/pohoda/blob/9bfed0f1cabb172b922a9c6a0a4d156d658f4b28/docs/browser-qcodex-179.md) | `pohoda` | `apps/pohoda` | [`6ce6ae4035ed`](https://github.com/CC-David-CC/pohoda/commit/6ce6ae4035edea47ae25e65d935c6015a578b6bf) |
| [Weather Maps](https://github.com/CC-David-CC/isobar/blob/fcd284b1dcaaecc1da06c3b6c2ff7ede93750125/docs/browser-qcodex-179.md) | `isobar` | `apps/isobar` | [`2a2d1987acd3`](https://github.com/CC-David-CC/isobar/commit/2a2d1987acd39554c07c8472c57a5e23fefe0770) |
| [WordCraft](https://github.com/CC-David-CC/wordcraft/blob/faf29c1b4c1f91dc82b063f81518507b9f0e84d9/docs/browser-qcodex-179.md) | `wordcraft` | `apps/wordcraft` | [`efa812b4a147`](https://github.com/CC-David-CC/wordcraft/commit/efa812b4a147e8721e9644b113676155c73dcfc9) |
| [GridCraft](https://github.com/CC-David-CC/gridcraft/blob/2a519b136ed08477e452ad5d5131e90e3608cef1/docs/browser-qcodex-179.md) | `gridcraft` | `apps/gridcraft` | [`7bda03514eb8`](https://github.com/CC-David-CC/gridcraft/commit/7bda03514eb8eebcc304d9a13e858aec7b733ba4) |
| [DeckCraft](https://github.com/CC-David-CC/deckcraft/blob/eee4da36a43671b9b7474cde9037d079dcc43f97/docs/browser-qcodex-179.md) | `deckcraft` | `apps/deckcraft` | [`18383575364c`](https://github.com/CC-David-CC/deckcraft/commit/18383575364c66b197c524d1d3d98cf13eb9e618) |
| [PdfCraft](https://github.com/CC-David-CC/pdfcraft/blob/3acb8cfc26ff1c131be6ebc01ed6919cf0d9125c/docs/browser-qcodex-179.md) | `pdfcraft` | `apps/pdfcraft` | [`59374100c14f`](https://github.com/CC-David-CC/pdfcraft/commit/59374100c14f22543ca8e5d08d63dacad339df72) |
| [SolidCraft](https://github.com/CC-David-CC/solidcraft/blob/2e7e3ce57da8d89f142c91c407a4aa72b07aa1ce/docs/browser-qcodex-179.md) | `solidcraft` | `apps/solidcraft` | [`389d8aee3463`](https://github.com/CC-David-CC/solidcraft/commit/389d8aee346318c184c3e7e2857f15549fece8f3) |
| [FFmpeg](https://github.com/CC-David-CC/engine-ffmpeg/blob/81932169b9d63db67a3669a6756d46065899f5ba/docs/browser-qcodex-179.md) | `engine-ffmpeg` | `engines/ffmpeg` | [`f076ef7e2a76`](https://github.com/CC-David-CC/engine-ffmpeg/commit/f076ef7e2a765721c9e858bf6c737f0d0c5391bb) |
| [PhotoCraft](https://github.com/CC-David-CC/photocraft/blob/4bf8af9814c6b4ae7d1e6dfaacc837f398514086/docs/browser-qcodex-179.md) | `photocraft` | `apps/photocraft` | [`07b7ae10ad7b`](https://github.com/CC-David-CC/photocraft/commit/07b7ae10ad7b0bc881786f6d594293a2bcc1aed8) |
| [VectorCraft](https://github.com/CC-David-CC/vectorcraft/blob/d0526a18261be53809ad9d8e7c80b922be564302/docs/browser-qcodex-179.md) | `vectorcraft` | `apps/vectorcraft` | [`8031393b4753`](https://github.com/CC-David-CC/vectorcraft/commit/8031393b4753519aea1344ca547c07845a9e9540) |
| [CADCraft](https://github.com/CC-David-CC/cadcraft/blob/780dc72f142873c43241f1c473c0bb176eeb3b77/docs/browser-qcodex-179.md) | `cadcraft` | `apps/cadcraft` | [`2877c11c0afe`](https://github.com/CC-David-CC/cadcraft/commit/2877c11c0afedf1d2858dad82445ddd0ca6d53a3) |
| [OpenCADStudio](https://github.com/CC-David-CC/OpenCADStudio/blob/e081fafe20066645c4919052ffa6e100d9cdb83d/docs/browser-qcodex-179.md) | `OpenCADStudio` | `apps/opencadstudio` | [`54dc67f8a517`](https://github.com/CC-David-CC/OpenCADStudio/commit/54dc67f8a5177a3d9869a79645b4413ace654de4) |

## Original review references

The 20 December source check matched all 105 named review tips from 14 repositories to Git objects. Four additional dependencies complete the record for Terminal ARM64, Weather Maps, FFmpeg and CADCraft. The links below freeze the reviewed commits so a later branch change cannot change this record. The headings group the 109 references by owner. A branch may contain multiple iterations of one feature.

### WebOS

- `webos/browser-179-answers` at [`57b194d6598b`](https://github.com/CC-David-CC/WebOS/commit/57b194d6598b07c218ec49d903e06eaed71bca56)
- `webos/browser-179-audio` at [`92df991e0c20`](https://github.com/CC-David-CC/WebOS/commit/92df991e0c2093b07368f5a0ae0208e396a9a4d7)
- `webos/browser-179-cadcraft` at [`c39f44cbc650`](https://github.com/CC-David-CC/WebOS/commit/c39f44cbc650cadcd9a3ee30be5a19c90ead9e8a)
- `webos/browser-179-choices` at [`8ec6d56ebf8f`](https://github.com/CC-David-CC/WebOS/commit/8ec6d56ebf8f72e1248f729f8ee90046a3662d8b)
- `webos/browser-179-deckcraft` at [`fde2dd5b752d`](https://github.com/CC-David-CC/WebOS/commit/fde2dd5b752d8c73af40163a3452c877fdc0bec9)
- `webos/browser-179-deckcraft-release` at [`60c8071a6887`](https://github.com/CC-David-CC/WebOS/commit/60c8071a6887764bcfa5022b7fec1ba3526f8e92)
- `webos/browser-179-editor-polish` at [`6d3061036eb3`](https://github.com/CC-David-CC/WebOS/commit/6d3061036eb37cc466644c24233a9a58b4d61b31)
- `webos/browser-179-gridcraft` at [`d0be0aae8608`](https://github.com/CC-David-CC/WebOS/commit/d0be0aae860854106dc19e10776c5c1b3e0b6aae)
- `webos/browser-179-gridcraft-release` at [`eff011759716`](https://github.com/CC-David-CC/WebOS/commit/eff011759716feff2bca6858051ad1c9cc2efbc8)
- `webos/browser-179-guest` at [`92b2d5072435`](https://github.com/CC-David-CC/WebOS/commit/92b2d5072435f9381fe513d69e40fa5c1ee1523f)
- `webos/browser-179-literal-choices` at [`8ce51e638f5d`](https://github.com/CC-David-CC/WebOS/commit/8ce51e638f5d36fec6e7c50c297db176ab1ba737)
- `webos/browser-179-named-path` at [`049ee992a915`](https://github.com/CC-David-CC/WebOS/commit/049ee992a9156168ded18f59ed4dafde38d3b49e)
- `webos/browser-179-opencadstudio` at [`42aeea40883e`](https://github.com/CC-David-CC/WebOS/commit/42aeea40883e06994a199bc69bd02e0d3830f172)
- `webos/browser-179-opencadstudio-keys` at [`f507bcbe2dab`](https://github.com/CC-David-CC/WebOS/commit/f507bcbe2dab4412c8d76a5152507b2ed90ea2fd)
- `webos/browser-179-opencadstudio-mobile` at [`ae31a5ba4a7d`](https://github.com/CC-David-CC/WebOS/commit/ae31a5ba4a7dc9a8facd790e581211aff8b4fe97)
- `webos/browser-179-pdfcraft` at [`708ff6caeb18`](https://github.com/CC-David-CC/WebOS/commit/708ff6caeb18b62ebc996fe8575cd21b057423bc)
- `webos/browser-179-pdfcraft-release` at [`8bef702879df`](https://github.com/CC-David-CC/WebOS/commit/8bef702879df604eb29ecd388e0cf45cd57880f7)
- `webos/browser-179-photocraft` at [`436084990fc8`](https://github.com/CC-David-CC/WebOS/commit/436084990fc8590e5f20f10666bce36b143430ef)
- `webos/browser-179-photocraft-editor` at [`b74031b39bf4`](https://github.com/CC-David-CC/WebOS/commit/b74031b39bf432e9c6ded30bc087215662ca14e7)
- `webos/browser-179-reminder` at [`40d2d9b90929`](https://github.com/CC-David-CC/WebOS/commit/40d2d9b90929b8ff3355825a7e6aadcf3b0d7292)
- `webos/browser-179-saved-model` at [`464c173c0d8a`](https://github.com/CC-David-CC/WebOS/commit/464c173c0d8a61cf90875363b784c8b81dcad93c)
- `webos/browser-179-solidcraft` at [`eda88e5b90bb`](https://github.com/CC-David-CC/WebOS/commit/eda88e5b90bb8d0a020687129a6f50424ad5d48b)
- `webos/browser-179-solidcraft-release` at [`38a69c15b51a`](https://github.com/CC-David-CC/WebOS/commit/38a69c15b51a9bb9a72193c830382eb7390f1790)
- `webos/browser-179-surface` at [`851b32815a5f`](https://github.com/CC-David-CC/WebOS/commit/851b32815a5fc9f7ef5b82a663cdf7aac5c40e9b)
- `webos/browser-179-vectorcraft` at [`563ad01461b8`](https://github.com/CC-David-CC/WebOS/commit/563ad01461b802721a7173dbbcb1504bf1dab893)
- `webos/browser-179-withdraw` at [`96cecefaa8d8`](https://github.com/CC-David-CC/WebOS/commit/96cecefaa8d8178d631cc766568944f836fcf96d)
- `webos/browser-179-wordcraft` at [`eae5563d8ff7`](https://github.com/CC-David-CC/WebOS/commit/eae5563d8ff7973f51e9f9918530071071443084)
- `webos/browser-179-wordcraft-drafts` at [`0b8a72ceb2cc`](https://github.com/CC-David-CC/WebOS/commit/0b8a72ceb2cc453ab1d114e95e60ba576c49135c)
- `webos/browser-179-wordcraft-fresh-read` at [`12f69a08059a`](https://github.com/CC-David-CC/WebOS/commit/12f69a08059add02c2d55c896c86af15d8858b2f)
- `webos/browser-179-wordcraft-loading` at [`1bc84ac6394d`](https://github.com/CC-David-CC/WebOS/commit/1bc84ac6394db89727bc14d962e04af9c4521c72)
- `webos/browser-179-wordcraft-startup-focus` at [`282ce387b561`](https://github.com/CC-David-CC/WebOS/commit/282ce387b56128dafd38d4934638379236f216c1)
- `webos/browser-179-wordcraft-stream` at [`c6923757ad4a`](https://github.com/CC-David-CC/WebOS/commit/c6923757ad4a90c8b86f6a533f510feb3e395e82)
- `webos/weather-owner-179` at [`844c7e19a3f7`](https://github.com/CC-David-CC/WebOS/commit/844c7e19a3f7bd0b0f18e95f8e3caf68e0e910e8)

### Browser QCodex

- `webos/browser-179-answers` at [`b84e6a5b8bbc`](https://github.com/CC-David-CC/webos-qcodex/commit/b84e6a5b8bbca1daf0d75e7079280193ce22442f47dc55b7417db2da34697f08)
- `webos/browser-179-audio` at [`38c9da26453c`](https://github.com/CC-David-CC/webos-qcodex/commit/38c9da26453c834d8058032f43fb05ff075a377c1b49e645bd39467e28676401)
- `webos/browser-179-cadcraft` at [`824eb1e1a0a2`](https://github.com/CC-David-CC/webos-qcodex/commit/824eb1e1a0a2a373a0b548f0eeda86ec24afb8fad82eee02581c1ae1d49a9d75)
- `webos/browser-179-choices` at [`bd9ecdefdabd`](https://github.com/CC-David-CC/webos-qcodex/commit/bd9ecdefdabd638625f6d6851c3908d91779cf54950b4390c8a17157b9f9b59e)
- `webos/browser-179-deckcraft` at [`1aa9a96e2b41`](https://github.com/CC-David-CC/webos-qcodex/commit/1aa9a96e2b412f21e4c4eb9c212d7f701a9e8234298f82d3786c9ded0fbb7329)
- `webos/browser-179-gridcraft` at [`21358aa4c7b4`](https://github.com/CC-David-CC/webos-qcodex/commit/21358aa4c7b466a1afb968e2083d278bd46daaf20b4da5976f57947a85068241)
- `webos/browser-179-guest` at [`d165bba25644`](https://github.com/CC-David-CC/webos-qcodex/commit/d165bba2564499231ce445f161ff0333b7a122e8b640d55921dcea61d619e265)
- `webos/browser-179-literal-choices` at [`410657df373b`](https://github.com/CC-David-CC/webos-qcodex/commit/410657df373baaf5db68910e19c805d8f1bbe46c3b5dfd16f1d6f2a602a23bab)
- `webos/browser-179-opencadstudio` at [`457a9788c7a0`](https://github.com/CC-David-CC/webos-qcodex/commit/457a9788c7a058ff70504be006334c3404aa849f6bfbc2bbdd75b2cdf0d5451b)
- `webos/browser-179-opencadstudio-keys` at [`3e4006dab918`](https://github.com/CC-David-CC/webos-qcodex/commit/3e4006dab918a830ae74370c729092e0b156504230044d1a7435837d0296f704)
- `webos/browser-179-pdfcraft` at [`a0f764fec0a1`](https://github.com/CC-David-CC/webos-qcodex/commit/a0f764fec0a1724de330a38e87273298e1b9611bf2bc824f9199a7e906ff74b7)
- `webos/browser-179-photocraft` at [`10f2e61fac3b`](https://github.com/CC-David-CC/webos-qcodex/commit/10f2e61fac3b72ffefe3299bad003f455d7e3472aabd4339811fb085f5fde20d)
- `webos/browser-179-photocraft-editor` at [`229c79c2a23d`](https://github.com/CC-David-CC/webos-qcodex/commit/229c79c2a23d24ddfeeda231e3471c52837414f961e47b0ca9b9a1fe77fafc22)
- `webos/browser-179-reminder` at [`d1aa12c3e502`](https://github.com/CC-David-CC/webos-qcodex/commit/d1aa12c3e502cd698dad18b04ee3155a72f73756861b5d154ba908a1bbf43052)
- `webos/browser-179-saved-model` at [`d0cfcc3e444f`](https://github.com/CC-David-CC/webos-qcodex/commit/d0cfcc3e444f02895146c92ed15e66de966616d8b0c2859b06a75c340c7c9f68)
- `webos/browser-179-saved-model-mobile-check` at [`a5dcdb776eff`](https://github.com/CC-David-CC/webos-qcodex/commit/a5dcdb776eff8080daed22140d95959679fb364bb8e5c88b54f530904a9a60ec)
- `webos/browser-179-solidcraft` at [`53ef7fa74b6d`](https://github.com/CC-David-CC/webos-qcodex/commit/53ef7fa74b6d3fcf4ce781bab6d713645e24a25562b646645146c88a374b5d5f)
- `webos/browser-179-surface` at [`413bd18118f8`](https://github.com/CC-David-CC/webos-qcodex/commit/413bd18118f8976a629aca3aad31513c3d077e98142cd653d8e48ff16e132a05)
- `webos/browser-179-vectorcraft` at [`d7b73b24b2fa`](https://github.com/CC-David-CC/webos-qcodex/commit/d7b73b24b2fab09c7f28a7c37ccd4af754ad415968cb723bc84cf820a88eb48c)
- `webos/browser-179-withdraw` at [`8fbb668b1f86`](https://github.com/CC-David-CC/webos-qcodex/commit/8fbb668b1f86b131040c0150a030d9169d05d23765176831220f914a1ec03bef)
- `webos/browser-179-wordcraft` at [`62a734fb5992`](https://github.com/CC-David-CC/webos-qcodex/commit/62a734fb5992198c4350486ddb3a98a6a33063f46f1b2868218f72e324ba07f6)
- `webos/browser-179-wordcraft-drafts` at [`b37a8db8cd70`](https://github.com/CC-David-CC/webos-qcodex/commit/b37a8db8cd70b24f116042d644afacaf26dbfb1d238e0e5dd3d8a3e371585a70)
- `webos/browser-179-wordcraft-fresh-read` at [`de18716d6ec4`](https://github.com/CC-David-CC/webos-qcodex/commit/de18716d6ec49d66dcc00c91184d7ac40e89d58c1914970efd3f06015f979597)
- `webos/browser-179-wordcraft-loading` at [`fe53ba98598d`](https://github.com/CC-David-CC/webos-qcodex/commit/fe53ba98598d6abab5acf4cf2b5c0dff4884fa41d4e0d000298ea83eb33d2853)
- `webos/browser-179-wordcraft-stream` at [`4922a4269138`](https://github.com/CC-David-CC/webos-qcodex/commit/4922a42691382a4430d000e30dfc9c4305212bc4a1d63cab654ffce6bb834a02)

### Native QCodex

- `webos/179-pause-qualification` at [`3e0f7999a06d`](https://github.com/CC-David-CC/codex/commit/3e0f7999a06db1dc2715f9eb9032b3a161c477c0)
- `webos/browser-179-native-b3aa7ab0` at [`b3aa7ab058be`](https://github.com/CC-David-CC/codex/commit/b3aa7ab058be7d3a3b7978c421dcc4cd25954d67)

### Terminal ARM64

- `webos/qcodex-auto` at [`93a251910dcb`](https://github.com/CC-David-CC/terminal-arm64/commit/93a251910dcba38985323d93699e2f4c29c54407)

### Desktop

- `webos/browser-179-answers` at [`ab6fb97e6b2c`](https://github.com/CC-David-CC/desktop/commit/ab6fb97e6b2c07b68c9abd11495efb36b2e917fb)
- `webos/browser-179-audio` at [`bc7f4e79a1dc`](https://github.com/CC-David-CC/desktop/commit/bc7f4e79a1dc99e48f454817d84009dcaf2edff4)
- `webos/browser-179-cadcraft` at [`14aa5737c78e`](https://github.com/CC-David-CC/desktop/commit/14aa5737c78e063d0c5cc70b8f59fca62c1aa2d7)
- `webos/browser-179-choices` at [`36bc4a5819e0`](https://github.com/CC-David-CC/desktop/commit/36bc4a5819e0e75fd0d5804f9da0c9ba1d5800a6)
- `webos/browser-179-deckcraft` at [`e45f1e194935`](https://github.com/CC-David-CC/desktop/commit/e45f1e19493595e6d5f998efafe27c55e604ccdd)
- `webos/browser-179-gridcraft` at [`72131fb4dfc2`](https://github.com/CC-David-CC/desktop/commit/72131fb4dfc2b7c1fd45abc740804fcea7465838)
- `webos/browser-179-named-path` at [`e9e1c8404dc5`](https://github.com/CC-David-CC/desktop/commit/e9e1c8404dc5d2fa904049f704bd1cffc8c5bb54)
- `webos/browser-179-opencadstudio` at [`079d2fd3b657`](https://github.com/CC-David-CC/desktop/commit/079d2fd3b65734b9e9a8b32cc1d9b2173eb0fe23)
- `webos/browser-179-pdfcraft` at [`6410e0ddeff5`](https://github.com/CC-David-CC/desktop/commit/6410e0ddeff5c3e2bceac272155460add40d06c1)
- `webos/browser-179-photocraft` at [`aa612ca10bd7`](https://github.com/CC-David-CC/desktop/commit/aa612ca10bd79b9877b4c9125c0b7f4253f162f9)
- `webos/browser-179-photocraft-editor` at [`70f7f2539145`](https://github.com/CC-David-CC/desktop/commit/70f7f2539145c8fe98cc2ee886844f5c10171c37)
- `webos/browser-179-solidcraft` at [`169895aae448`](https://github.com/CC-David-CC/desktop/commit/169895aae4480e9e387f1a593e9e635567b9a4d3)
- `webos/browser-179-surface` at [`671dce1d944d`](https://github.com/CC-David-CC/desktop/commit/671dce1d944dbc8c85fdb2c3c9ee7659fd915b9d)
- `webos/browser-179-vectorcraft` at [`8671f355dc49`](https://github.com/CC-David-CC/desktop/commit/8671f355dc49f81c0352f6fafc5c3c2c73db700b)
- `webos/browser-179-withdraw` at [`ae88c3e46f9a`](https://github.com/CC-David-CC/desktop/commit/ae88c3e46f9a0b060b45916bc75b8a65367076a7)
- `webos/browser-179-wordcraft` at [`9d6ad7dc4437`](https://github.com/CC-David-CC/desktop/commit/9d6ad7dc443714a08b72a8a4c866e41264d114fc)
- `webos/browser-179-wordcraft-drafts` at [`21954217ad1f`](https://github.com/CC-David-CC/desktop/commit/21954217ad1f4fec7fced61255bcfd6cbad354f2)
- `webos/browser-179-wordcraft-loading` at [`8de3a881728b`](https://github.com/CC-David-CC/desktop/commit/8de3a881728b2470f38803798b0c800f23a34d0e)
- `webos/browser-179-wordcraft-stream` at [`e87cc3e59f7d`](https://github.com/CC-David-CC/desktop/commit/e87cc3e59f7d0fca85bc41b9fcf205a2df1738f7)

### Files

- `webos/browser-179-audio` at [`4fa215fc5a78`](https://github.com/CC-David-CC/files/commit/4fa215fc5a78a5c5282b75e4f57e558ebd68f71e)
- `webos/browser-179-deckcraft` at [`d2df4925cde4`](https://github.com/CC-David-CC/files/commit/d2df4925cde4c2f5f2b49940aedd8ceb33b309d0)
- `webos/browser-179-photocraft` at [`fe43c1cc811f`](https://github.com/CC-David-CC/files/commit/fe43c1cc811fce2575388ac18bb93773c864f63b)
- `webos/browser-179-photocraft-editor` at [`949fccf1db46`](https://github.com/CC-David-CC/files/commit/949fccf1db467be8519aab0851c623207bee9e4d)
- `webos/browser-179-solidcraft` at [`227e1c863613`](https://github.com/CC-David-CC/files/commit/227e1c8636131148f81959113f2507398d236276)
- `webos/browser-179-vectorcraft` at [`cf52f34d7a8a`](https://github.com/CC-David-CC/files/commit/cf52f34d7a8abe75522a5d250cfb65331553e2df)

### Weather

- `webos/weather-owner-179` at [`6ce6ae4035ed`](https://github.com/CC-David-CC/pohoda/commit/6ce6ae4035edea47ae25e65d935c6015a578b6bf)

### Weather Maps

- `webos/qcodex-weather-maps` at [`2a2d1987acd3`](https://github.com/CC-David-CC/isobar/commit/2a2d1987acd39554c07c8472c57a5e23fefe0770)

### WordCraft

- `webos/browser-179-wordcraft-fresh-read` at [`efa812b4a147`](https://github.com/CC-David-CC/wordcraft/commit/efa812b4a147e8721e9644b113676155c73dcfc9)
- `webos/browser-179-wordcraft-graphics` at [`e8741a7bf39b`](https://github.com/CC-David-CC/wordcraft/commit/e8741a7bf39b0ac5bc6905fb49c72db36f17e410)
- `webos/browser-179-wordcraft-loading` at [`6d280e2c9b33`](https://github.com/CC-David-CC/wordcraft/commit/6d280e2c9b33d0232a87cf94ddcd655989164763)
- `webos/browser-179-wordcraft-startup-focus` at [`6c9ec27dced8`](https://github.com/CC-David-CC/wordcraft/commit/6c9ec27dced80838a2c1758aed7e2768fd36eed8)

### GridCraft

- `webos/browser-179-gridcraft-release` at [`7bda03514eb8`](https://github.com/CC-David-CC/gridcraft/commit/7bda03514eb8eebcc304d9a13e858aec7b733ba4)

### DeckCraft

- `webos/browser-179-deckcraft-release` at [`18383575364c`](https://github.com/CC-David-CC/deckcraft/commit/18383575364c66b197c524d1d3d98cf13eb9e618)
- `webos/browser-179-editor-polish` at [`1aeace5ce8e9`](https://github.com/CC-David-CC/deckcraft/commit/1aeace5ce8e9a15eacbc111fb9404d27e8436728)

### PdfCraft

- `webos/browser-179-editor-polish` at [`211c9a04e6dd`](https://github.com/CC-David-CC/pdfcraft/commit/211c9a04e6dd485ac22797e2ad260b54d5cd4ddd)
- `webos/browser-179-pdfcraft-release` at [`59374100c14f`](https://github.com/CC-David-CC/pdfcraft/commit/59374100c14f22543ca8e5d08d63dacad339df72)

### SolidCraft

- `webos/browser-179-solidcraft` at [`a70a9db5778c`](https://github.com/CC-David-CC/solidcraft/commit/a70a9db5778c317d0fbe1b8963dbc12ee87dc182)
- `webos/browser-179-solidcraft-graphics` at [`68c0a2764fc4`](https://github.com/CC-David-CC/solidcraft/commit/68c0a2764fc4d279445883dc63fb7f3537856248)
- `webos/browser-179-solidcraft-release` at [`389d8aee3463`](https://github.com/CC-David-CC/solidcraft/commit/389d8aee346318c184c3e7e2857f15549fece8f3)

### FFmpeg

- `main` at [`f076ef7e2a76`](https://github.com/CC-David-CC/engine-ffmpeg/commit/f076ef7e2a765721c9e858bf6c737f0d0c5391bb)

### PhotoCraft

- `webos/browser-179-photocraft` at [`7407cb77e994`](https://github.com/CC-David-CC/photocraft/commit/7407cb77e994db2aa4f7f9e09d28eab0d861fd88)
- `webos/browser-179-photocraft-editor` at [`07b7ae10ad7b`](https://github.com/CC-David-CC/photocraft/commit/07b7ae10ad7b0bc881786f6d594293a2bcc1aed8)
- `webos/browser-179-photocraft-graphics` at [`b1f6fc149095`](https://github.com/CC-David-CC/photocraft/commit/b1f6fc14909521b63d7700ac1abcd3d46c104d52)

### VectorCraft

- `webos/browser-179-vectorcraft` at [`8031393b4753`](https://github.com/CC-David-CC/vectorcraft/commit/8031393b4753519aea1344ca547c07845a9e9540)

### CADCraft

- `webos/qcodex-cad` at [`2877c11c0afe`](https://github.com/CC-David-CC/cadcraft/commit/2877c11c0afedf1d2858dad82445ddd0ca6d53a3)

### OpenCADStudio

- `webos/browser-179-opencadstudio` at [`f6cddc5bef2b`](https://github.com/CC-David-CC/OpenCADStudio/commit/f6cddc5bef2b0ad08cfc08733ba4536836840922)
- `webos/browser-179-opencadstudio-keys` at [`34184ea1705a`](https://github.com/CC-David-CC/OpenCADStudio/commit/34184ea1705aaa77f1a107391aab78f32da97182)
- `webos/browser-179-opencadstudio-mobile` at [`54dc67f8a517`](https://github.com/CC-David-CC/OpenCADStudio/commit/54dc67f8a5177a3d9869a79645b4413ace654de4)
