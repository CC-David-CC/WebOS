# WebOS desktop follow-ups

The five changes work within the existing WebOS Desktop, app registry and Files integration.

| App | Source revision | Desktop Chromium result |
| --- | --- | --- |
| ProjectCraft | `d2f29aed7d378988f88fcbce4d6a897b610a44cf` | The complete Import Report and both actions fit at 708 CSS pixels. The imported six-task project saved from the report workflow. |
| TextCraft | `5013ab7dfde6ed14f10bfcf55499576b21ad1226` | Settings, About and the opening label show TextCraft. |
| ProCraft | `a04369d6648a6cf281b8e0b19ccf6c3115111812` | The Gallery switch updates the caption, status and Files path. Save modifies the selected drawing and preserves the other drawing's bytes. |
| OxiGuitar | `b0951d383698378dd78d1101f48bbd68ee1c0bec` | The toolbar starts the selected passage. Captured playback contains only the selected notes, with 2.400-second repeats at 100% and 1.400–1.430-second repeats at 171%. Eight native playback tests passed. |
| FireCraft | `eee757e465188f5b3cef7f02cc20f2bea1d5527f` | The status and statistics are readable at 708 and 1140 CSS pixels. After a corrupt open, the edited drawing stayed intact, saved to the original file, and reopened with both layers editable. All 19 repository gates passed. |

The release assembly starts from `80178aea01886d3fa035e0ab95474ac3b4977e63`, the WebOS source for viewer `3d4dd07c5fc326bc56fc3282dc1a406272a344d171248a5b3575999441da1da4`. ProjectCraft, TextCraft and ProCraft already shipped in that viewer. This assembly advances the OxiGuitar and FireCraft source pins.

The OxiGuitar release build uses Trunk 0.21.14 with Rust 1.99.1 and the locked dependencies. Its Wasm SHA-256 is `dfedfea43a0bbb72dca695a5f4fe0c72139ce66d7f8bd7048977d5f87759e01e`. FireCraft's `cargo run -p xtask -- dist --web` built a 21,317,343-byte Wasm with SHA-256 `1dc97e8df05c2c2bd499cc5b3eb8e9befc7a52f3d829b4dc3036d5c82dc330d6`. Verify the packaged module and launch from the combined WebOS viewer before activating it. Replay toolbar Loop and Play with a selected bar at both speeds. In FireCraft, edit the fill, reject a corrupt project through Files, save and reopen the original drawing. Keep the preceding viewer available for rollback.
