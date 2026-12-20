# Browser QCodex and WordCraft

The browser uses `qcodex resume` to open a saved chat. In the chat, use `/goal resume` to continue a paused goal. Choosing a chat or inspecting its goal should leave it idle.

The WebOS terminal starts Bash while Python and the CLI warm up. Each VM receives one settings file before the first shell or a saved conversation opens. The file can include more than 65,535 bytes of tool definitions. The launcher sends UTF-8 data over standard input, verifies its digest in the disposable VM and replaces the settings file only after that check passes. It keeps the selected thread ID as a distinct validated argument. Returning to Bash preserves changes made through `/model`.

## Releasing editors in groups

A mixed viewer can set `qcodexEditors` in `viewer-profile.json` to an array of packaged editor IDs. Start with `["wordcraft"]` when WordCraft is the only newly prepared editor. An empty list disables these editor providers. Omitting the field keeps the full viewer behavior. Add an editor only after checking both the app wrapper and its native engine. Keep the previous hashed files for tabs already open.

Desktop still checks account ownership and editor availability. WordCraft verifies its catalog before registering tools. The signed service verifies each namespace. A missing or altered WordCraft catalog left Weather, Files and Desktop available in the first browser rehearsal. No command from a saved chat is authority to modify a document.

The fully qualified identity is `mcp__<app>__<function>`. For example, the wire namespace `mcp__wordcraft` and function `save_document` identify `mcp__wordcraft__save_document`. Do not treat assistant prose as a request to execute a function.

## Reproduce the checks

In the browser QCodex checkout, run `node --test tests/config-stream.test.mjs tests/desktop.test.mjs tests/saved-chat.test.mjs tests/warm.test.mjs`. In Desktop run `node --test tests/qcodex-editions.test.mjs`. Use an isolated account to create a DOCX with a bold title and two paragraphs, type an additional note in the editor, change workspaces, save, and inspect the downloaded DOCX after closing and reopening. Repeat with an existing filename and a cancelled save. The original and the human note must survive.

The 20 December 2026 browser rehearsals covered a 28-tool WordCraft release profile and a 274-tool full configuration. The latter used fixtures for six catalogs. These are separate scopes. The full set of editors still needs independent verification with actual packaged assets.

This source review retains the existing public guest build inputs. The browser integration tests used a separately supplied pause-aware 0.179.0 runtime. Reproducing a deployed edition also requires its matching runtime locks, native source and guest build receipts.
