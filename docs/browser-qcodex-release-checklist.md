# Browser QCodex release checklist

Use this checklist for a change to Desktop, a guest, a tool, an editor, Files, the signed service or a viewer that packages them. Track one feature at a time. Keep a verified way back to the previous edition. The [edition and cache guide](../deploy/PUBLIC-APP-CACHE.md) covers public delivery.

## Before building

- [ ] Name the affected apps, the person responsible for the switch and the person testing the signed path. Coordinate the window with owners of shared services. Record the previous release identifier, the intended change and the success and rollback conditions.
- [ ] Resolve the parent and component Git revisions, including the actual native CLI, Linux guest recipe, engine and browser wrappers. Verify content hashes, file counts, the guest byte length and all part digests. Compare the release inputs against [the component record](browser-qcodex-sources.md). Distinguish a test-only difference from a change in executable code.
- [ ] Update the owning component first. Regenerate its tool catalog from the same registry used by the app where supported. Check the browser schema, the signed service allowlist and any packaged catalog against each other. Include shared writer and storage dependencies. Preserve existing app identity, pricing, default branches and unrelated work.
- [ ] Set the intended editor list explicitly. Count the tools the model actually receives, by namespace. Keep terminal and built-in tools separate. Compare against [the tool inventory](browser-qcodex-tools.md). Check an absent or invalid catalog, another supported app, a closed window and a changed account.

- [ ] Test a response that repeats the entire menu, including all presentation and PDF tools. Confirm the completed call matches the proposed arguments before invoking the editor. Reject truncated replies.
- [ ] Test the inference definition limit and the per-message call limit separately. Keep test results for the largest valid count, the next count and a real editor profile.

## Prove the candidate in isolation

- [ ] Compare a small prompt, a named editor, a multi-app prompt and a directory-wide request. Verify the menu and any read-only fallback independently. Check the first and last pages for gaps.
- [ ] In one signed-in desktop open two terminals, first in one workspace and then across workspaces. Give them different documents and identical test call IDs. Close one with the other still working. Verify the surviving editor, distinct histories and both sets of receipts.
- [ ] Delay the final usage event on a goal. Check pause, fresh browser, idle status and one explicit resume. Compare usage against the original replies.
- [ ] Run component tests, integration tests and a fresh browser with the built assets. Record the renderer and whether a real device or emulation was used. Test keyboard and touch, resizing, focus, workspace changes and returning to the window. A simulated provider proves only that path.
- [ ] Use synthetic files. Try an ordinary task, a multi-step goal and a recoverable failure. Type during a command. Verify the linked document, separate cursors and both history modes where implemented. After a conflict require a fresh read and selection. Check refusal after revocation or replacement. Ensure a retry cannot duplicate an edit.
- [ ] Save a copy, test an existing destination and interrupt a request. Download and independently inspect the result. Verify the original remains intact. Reopen with a fresh browser and compare the result again. For a read-only tool, compare with its source and confirm no changes.
- [ ] Reopen a paused goal with a fresh login. Blank Enter and bare `/goal` must leave it idle. Confirm `/goal resume` creates one continuation on the same chat. Check pause, a late result, clear, a second restart, saved model and reasoning. Confirm idle actions incur no inference charge.
- [ ] Run regressions for shared dependencies and already enabled apps. Check the previous client against the new service and verify the rollback combination. Keep any untested combination out of the pass list.

## Switch and verify

- [ ] Before a live switch, confirm authorization and the maintenance window, hold the shared release locks, and check for active requests, streaming jobs and unsettled work. Defer on a conflict. Verify the expected previous edition again and prepare a tested rollback. Keep existing hashed assets available to open tabs.
- [ ] Verify the public and signed-in asset trees, the manifest, profile, app and engine hashes, all referenced guest parts and HTTPS delivery. Check service health, normal login and an existing session. If a gate fails, stop, protect files in progress and recover the last verified combination under the same safeguards.
- [ ] Repeat the intended task through the ordinary signed browser with an authorized test account. Keep real model testing separate from provider fixtures. Inspect the result independently. Reconcile visible charges, accepted work, title requests, cancellations, postings and pending balances. Check for duplicate or late requests after exit and restart.
- [ ] End test sessions, remove temporary test data through the normal account lifecycle and hand back the shared window. Keep raw evidence in private storage. Publish only validated outcomes and non-sensitive reproduction steps.

## Verify the saved selection and native copy

- [ ] In WordCraft put the human and agent selections in different paragraphs. Apply a style through the agent, inspect both selections and verify each participant’s Undo and Redo. Open the saved copy again and check both the heading and body with `select_text` and `execute` using `format.state`. Repeat in a fresh browser and an independent DOCX reader.
- [ ] In a folder with more items than fit on screen, scroll to the requested file before checking its bytes. Record any failure in the original check. A read-only follow-up should need no new model requests.
- [ ] For Linux PdfCraft compare the full and compact registries. Check an empty window and an explicit stale target. In compact mode, use `tool_search` and `tool_call` for page rotation and a copy save. Verify page angles and render every page independently. Keep the original file and compare its digest.
- [ ] Separate tool registration, the user-visible result, retries and model adherence to the requested tools. A passing artifact does not prove compliance with a tools-only instruction.

## Fast checks before spending credits

- [ ] Run the [menu tests](https://github.com/CC-David-CC/webos-qcodex/blob/96e450b1f118459015ba2bdc2794a6f13e2a96a21e80d2a6d7b4785df61de6d6/docs/browser-qcodex-179.md#quick-check-without-inference) after a provider or editor change. Compare fully qualified names with the current browser registrations. Check a newly added definition, same-name commands in two apps, a switch between providers and a follow-up in the original app.
- [ ] Use one signed model request for an operation and reopen the same saved output in a new browser without inference. If only the verification step failed, preserve the original receipt and recheck the file before repeating a write.
- [ ] Keep one full-menu chat for the initial and follow-up questions. Use a separate fresh chat on the same worker for the cross-chat comparison. Keep title requests, extra tool calls and failed attempts in the ledger totals.
- [ ] Record answers and instruction following separately. For example, an accurate answer after an unwanted directory call fails a request to answer from declarations alone.

- [ ] For each editor, record whether the model made the change through the app, used a terminal for inspection or needed a retry. A successful output and compliance with a tools-only instruction are separate checks.
- [ ] For a freshly started goal, try a named copy in PhotoCraft and VectorCraft. Check a distinct path, one write, an unchanged source, goal completion and a fresh open of both files. Keep failed attempts in the release history.

## Measure tool selection and prompt reuse

- [ ] Compare the signed account's paginated directory with its own launcher and registered tools. Keep synthetic providers and smaller lab profiles separate.
- [ ] Hash the ordered declarations. On the same worker, measure an initial request, a follow-up and a fresh chat. Record actual reused tokens, prompt time, generation time and blocking checkpoint time separately.
- [ ] Compare the assistant's answer with an independently parsed file and a fresh browser read. Verify original preservation, final path and how many writes occurred after a retry.
- [ ] Document which tool groups were offered and which operations completed. Keep request charges separate from the cost of manual checks.

## After every batch

- [ ] Update the affected repositories’ README links and guides with the release date, usage, inputs, controls, exact tool names, dependencies, renderer and device coverage, tests and limitations. For shared code, link each owning repository.
- [ ] Update the [WebOS summary](browser-qcodex.md), [editor release notes](QCODEX-EDITOR-RELEASES.md) and [workflow review](browser-qcodex-179-review.md). Refresh the component and tool records when they change. Preserve earlier failures as dated history and link to the retest. Keep unresolved gaps visible.
- [ ] Label results **live**, **offered**, **isolated** or **untested** per workflow. Give the signed release identifier, date, checks, counts and remaining gaps. Distinguish “opened the app”, “offered a tool”, “called it” and “verified the saved result”.
- [ ] Review only the intended documentation diff. Exclude private transcripts, account data, service paths, secrets, generated assets and raw logs. Check links and headings against exact revisions. Publish component guides first, then the parent links. Verify GitHub tips, default branches, source pins and public links. Record the published revisions and follow-up owner.

### Recheck edits that finish during a long reply

- [ ] Allow AutoSave to finish while the model is thinking. Issue a same-file Save and check the exact stored version. Change the file from a second writer and confirm the old operation cannot overwrite it.
- [ ] Save a PDF copy and keep the original open. Compare the original bytes and page rotations independently. Record whether QCodex can reopen the copy itself.
- [ ] After switching the viewer, start a fresh signed browser. For every changed editor, record both offered namespaces and actual tool calls. Verify download, reopen, posted credits and any uncertain outcomes. Update the app guide, source record, release results and WebOS summary together.

### Example of a useful result

On 20 December 2026 viewer `e0108600` offered 28 app functions. In a signed R730 WordCraft test, a person typed a note while QCodex changed a number. Personal Undo removed only the note. Redo restored it. The saved DOCX retained its bold heading and all four paragraphs after a fresh login. Physical phone behavior still needs a separate test.
