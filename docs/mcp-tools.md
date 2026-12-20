# WebOS MCP tool names and execution records

**WebOS convention v1 · 20 December 2026**
Use **`mcp__<app>__<tool>`** wherever WebOS needs one fully qualified tool name.
Both separators are **two underscores**. In `mcp__wordcraft__save_document`,
`wordcraft` identifies the app and `save_document` is one tool. The single
underscore inside the tool is part of its name.

This guide sets the integration contract for new and migrated apps. Examples describe
the target behavior. Check the deployed app catalog and a real execution before
claiming a tool is available. Publishing this guide enables no tools or logging.

## One operation at each boundary

| Boundary | Weather example | Rule |
| --- | --- | --- |
| App registration | `weather` | Use one stable, reviewed server ID per logical app. Display names, source directories, languages, models and windows may change. |
| Native MCP | `forecast` on server `weather` | Preserve the exact local name and schema from `tools/list`. Send that name in `tools/call`. |
| Grouped Responses request | namespace `mcp__weather`, function `forecast` | Advertise the function inside this namespace. Map MCP `inputSchema` to function `parameters`. |
| Model call | `namespace=mcp__weather`, `name=forecast` | Require a complete structured call with a scoped `call_id`. Text, examples and partial streamed arguments have no authority. |
| Adapter needing one name | `mcp__weather__forecast` | Derive from the registered pair. Translate back through the same request's lookup table. |
| Browser execution and server receipt | `mcp__weather__forecast` | Keep the same identity through dispatch, completion and reconciliation. Recover it from the original call if the output carries just an ID. |

[MCP tool discovery and invocation](https://modelcontextprotocol.io/specification/2025-11-25/server/tools)
use server-local names. The prefix and double separators belong to WebOS and
its client adapters. For example, a local request on the Weather connection is

```json
{"jsonrpc":"2.0","id":42,"method":"tools/call","params":{"name":"forecast","arguments":{"city":"Cedartown, GA"}}}
```

On the grouped client path these are corresponding synthetic call and output
items. Only the call carries the name. The output references the original call.

```json
[
  {"type":"function_call","namespace":"mcp__weather","name":"forecast","call_id":"call_01","arguments":"{\"city\":\"Cedartown, GA\"}"},
  {"type":"function_call_output","call_id":"call_01","output":"Forecast displayed."}
]
```

Allow only registered app namespaces with approved local functions at the
signed browser gateway. Reject a client-supplied flat function claiming an MCP prefix,
unknown pairs, duplicates and nested groups. A trusted provider adapter may
flatten a pair internally when required. Never infer authority from a prefix.

## Register an app

1. Reserve the stable app ID. Use the launcher ID when it identifies the same
   app. Record any explicit mapping, such as source `apps/pohoda` to `weather`.
   Treat Weather Maps as a separate app unless its adapter deliberately
   delegates a forecast to Weather. Keep client identity separate from tool
   owner. QCodex asking Weather still executes `mcp__weather__forecast`.
2. Discover tools from the pinned native provider or the app's own browser
   command descriptors. Use this source to build the client schema, dispatch
   table and gateway allowlist. Review window routing fields explicitly.
   Compare the app schema with the actual client advertisement. A client may
   omit bounds during conversion. Always validate the full app schema and
   current permissions at dispatch, including text length and window range.
   Expose only implemented functions. Register missing actions with the app.
   Keep existing UI, shortcuts and shell commands on the same validated
   handlers. Avoid maintaining a second hand-written model menu.
3. Use lowercase ASCII app IDs beginning with a letter, with digits and
   internal single hyphens or underscores allowed. Prefer lowercase
   `verb_object` for new tools. Preserve the exact spelling and case of
   compatible native tools. In the portable profile each tool consists of
   ASCII letters, digits, internal single underscores or hyphens. Reserve
   `__` for the two boundaries. Reject empty parts, leading or trailing
   separators and ambiguous names. Check all transport limits, including
   the 64-character full name limit on a constrained function path. If a
   provider cannot represent a name, require an explicit, reviewed, reversible
   mapping or leave the tool unavailable. Never truncate, fold case or guess.
4. Pin the descriptor and adapter revision. Keep version, deployment,
   language and model separate from the name. Preserve semantics under an
   existing name. Register a new tool for incompatible behavior. Record
   migrations and retire aliases only after clients upgrade. Historical names
   retain their original meaning.

| App | Namespace | Example local tool | Qualified name |
| --- | --- | --- | --- |
| Weather | `mcp__weather` | `forecast` | `mcp__weather__forecast` |
| WordCraft | `mcp__wordcraft` | `save_document` | `mcp__wordcraft__save_document` |
| GridCraft | `mcp__gridcraft` | `save_workbook` | `mcp__gridcraft__save_workbook` |
| SolidCraft | `mcp__solidcraft` | `save` | `mcp__solidcraft__save` |

Use the same registration steps for Files, DeckCraft, PDFCraft, media,
graphics, CAD and later apps. Derive their names from verified exports.
The table is illustrative. It is never an execution allowlist.

## Execute safely in the browser

- Apply the user's current client, thread and app controls. A listing grants
  no file or window access. Show unavailable, read or edit access for the
  actual target. Keep required confirmations and explicit revocation effective.
- Bind a request to the authenticated owner, browser session, source workspace,
  window instance, document and current revision as applicable. A window
  number alone cannot authorize an edit. If two files match, ask which one.
  Keep human and agent selections independent. Switching focus, workspaces or
  tabs, Esc and Ctrl+C must not silently transfer the target or disconnect
  QCodex. Interrupting one command leaves the editor connection intact.
- Recheck the binding and permission at execution and before committing.
  Consume each mutation authorization once. On change, close, revocation or
  cancellation, discard pending authority. Preserve human edits and obtain
  fresh state before proceeding. Treat a lost acknowledgement as unknown.
  Reconcile against the app before retrying a write. Verify the persisted
  revision and reopen the file before reporting a verified save.
- Run browser actions in the user's browser through the registered handler.
  A call name cannot grant a server shell, network, filesystem or hosted
  connector. Preserve the same target checks in QCodex, AI Chat, Open WebUI
  and any future Assistant caller.

## Correlate one action across the round trip

The gateway binds the original pair to the authenticated conversation, turn
and provider `call_id`. Allocate one opaque operation reference for that
logical call. Associate any transport-local MCP request ID with its connection
and that operation. JSON-RPC ID 42 on two connections refers to two separate
requests. A tool name alone never identifies an invocation.

- Assemble streamed fragments by response and item index or ID. Validate one
  complete name, argument set and call ID before dispatch. Resolve outputs by
  the original scoped call ID, including out-of-order replies. Reject unknown,
  conflicting, cross-session or replayed outputs. Deduplicate redelivery.
- Keep the operation reference on retry or resume. Count separate calls to
  the same tool separately. After a restart, recover the verified binding or
  report an unknown result. Never attach to the last tool used or replay
  an uncertain mutation. Preserve completed effects if delivery fails.
- Distinguish a model generation, browser execution and result delivery.
  A single model request can emit several tool calls. Multiple model requests
  can serve one task. A browser action or a delivery retry is never a new
  model charge. Reconcile actual billed generations with Ledger separately.

### Minimal measurement contract

Use this allowlisted shape for an approved measurement path. The example is
synthetic. The operation reference is short-lived, opaque and scoped. It
cannot be a raw user, thread, file, request or session identifier.

```json
{"v":1,"operation":"op_01","attempt":1,"phase":"execution","caller":"qcodex","tool":"mcp__weather__forecast","schema":"s1","release":"r1","outcome":"succeeded","elapsed_ms":241}
```

Derive the app and local tool from the registered pair. Use phases `selection`,
`execution` and `delivery`. A selection records the admission decision.
An execution reports what the browser actually did. A delivery records the
return to the caller. Use controlled outcomes such as `accepted`, `denied`,
`ambiguous`, `stale`, `cancelled`, `failed`, `unknown` and `succeeded`.
Track monotonic elapsed milliseconds for each phase and number attempts from
one within a phase. For each operation, phase and attempt accept one terminal
record. Identical receipts deduplicate. Conflicting receipts require review.

For usage, group by qualified tool, caller, schema and release. Count distinct
operations that reached execution. Count successful effects once per operation.
Report rejected selections, unknown outcomes, retries, delivery failures and
execution latency separately. A successful delivery does not prove a save.
Measure prompts or credits only through their own authorized accounting path.

Keep prompts, arguments, output bodies, document contents, paths, titles,
coordinates, account details, raw IDs, keys and free-form errors out of these
records. Never infer a browser receipt solely from model text. Until a verified
return path exists, label coverage missing. This contract introduces no new
collection, billing, database schema or retention policy.

## Acceptance before marking an app ready

- Compare the pinned provider, advertised schema, grouped calls and tool
  results on each supported client and model route. Check a real human flow
  and a plain-language agent request, including the visible outcome.
- Replay two same-name calls, two apps with the same local tool, split events,
  cancellation, a dropped reply, duplicate delivery, a stale window and a
  restart. Verify one effect per accepted operation and no cross-target edits.
- Inspect a synthetic receipt at both ends. Verify stable names, no content
  leakage, correct counts, latency and separate billing reconciliation.
  Record source pins, browser results, deployment and any unsupported paths.
- Run `python3 scripts/check_mcp_tools.py` from the WebOS root for the offline
  naming and counting examples. Pass a synthetic grouped Responses request
  as the optional file argument to check its app names too. The check does
  no network or model work. Runtime authorization and live acceptance remain
  separate checks.
