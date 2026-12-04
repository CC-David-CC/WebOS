# Fourth normal form review of the 21 business apps and WebOS-owned stores

The review covers every persistent business fact in the 21 registered apps and every operational store WebOS owns. It should answer three questions for each fact. Who can write it? What identifies it? Can a user recover exactly what was accepted, with the access they are entitled to today?

The December 2 starting point is deployed WebOS `004546ace73770f68d986e2c164ef7b2f4cc0b35`, with 21 released apps and 252 PostgreSQL migration receipts. All 21 already have desktop and physical Galaxy S10+ evidence, six business scenarios have passed, and the four-hour account worker has run in production. The registered-app matrix predates the account cutover. Record the revision behind each result. [Release digests](ACTIVE-RELEASE.md) · [Account lifecycle](test-maintenance/managed-accounts.md)

## 1. Establish the release and discover the stores

Start on surface16-2 in `~/craft-language-jobs/puter-browser-silos/qualification-4nf`. Use `PROGRESS.md`, `LIVE-APPS.tsv`, `STORE-REGISTER.md`, `ACCOUNT-LIFETIME.md` and the six current rows in `../scenario-kits/business-months/PROGRESS.md`. Build and run the packaged replays on R730 using the existing qualification workspace.

1. Capture the serving viewer and backend digests, WebOS and component commits, installed migrations, runtime roles, release eligibility and installed service/timer configuration. Compare the deployed source with the published refs. Date the capture and record any difference. A later documentation commit can point to an earlier running build.
2. On box-webhost, inventory the configured services, timers, workers and maintenance commands that can write state. Trace their packaged commands and effective configuration to PostgreSQL schemas and writable paths. Cross-check the PostgreSQL catalog, local databases, files and queues back to a service and repository. Include on-demand handlers and old fallback paths that an idle-process snapshot can miss. Use read-only inspection on the host.
3. Give every discovered store an entry in `STORE-REGISTER.md`. Record the owning component, purpose, source pin, relations or paths, authoritative writer, other readers and writers, service role, recovery procedure, and evidence for the legacy writer's disposition. Classify exact uploaded bytes, derived caches, temporary guest data and provider-owned state explicitly. For a replaced writer, trace the active configuration and run its normal operation on the restore. Verify the PostgreSQL commit and check the former store for any write, including SQLite WAL activity.

| Start the inventory with | First checks |
| --- | --- |
| Accounts, sessions, management, app release policy and retirement | Immutable subject, revoke/disable, ordinary and operator access, retained accounts, service acknowledgements and safe username reuse. |
| Files, app project catalog, team membership and sharing | Ownership, grants, file placement, accepted revisions, generated projects, original bytes, addressed handoffs and revocation. |
| Gateway admission, quotas and document operations | Challenge consumption, reservations, usage, retries and the link from a document-operation receipt to its accepted revision. |
| Credits, Treasury, Ledger and account lifetime | One 10,000-credit signup grant. The 200-credit debit, Treasury credit and four-hour extension commit together once per funded renewal. Retained accounts generate zero renewal movements. Verify Treasury separately from the operator's personal balance. |
| Registered Chat and WebOS mail management | Conversation membership, archives, mailbox bindings, policy and cleanup acknowledgements. Trace the boundary where Stalwart owns mailbox contents. |
| Compute queue and registered guest-network services | Job claim, interruption and recovery, paused compute billing, guest permissions, reservations and usage. |
| App records and cross-app postings | Project keys, signed decisions, source events, routes, destination receipts, corrections and deduplication. Add every additional WebOS-owned store found during discovery. |

## 2. Prove each schema and its callers

Start with Files revisions and grants as the shared platform example, then Accounting's remaining collections and settings as the first app review. Its journals, attachments and statement tests give a known reference. Trace each remaining field from the native format through import, PostgreSQL, export and a fresh reopen. [Accounting's documented review gap](https://github.com/CC-David-CC/accounting/blob/5018b0d650cf9dd06651663417177526dc61d00a/WEBOS.md)

For each store and app, put the following evidence in the owning component's existing qualification notes. Link it from the app matrix or store register.

| Review step | Evidence required |
| --- | --- |
| Describe the facts | Map every relation and structured field, including repeated values inside JSON or arrays, to a business fact. Record all candidate keys with tenant, project, revision and ordering scope as applicable. Write down the functional and multivalued dependencies and the business rule behind each. |
| Check fourth normal form | For each nontrivial multivalued dependency, show that its determinant is a superkey or identify the decomposition needed. Cite the primary, unique and scoped foreign keys and any transaction or constraint enforcing a cross-row rule. Record unresolved business semantics as an open question. |
| Prove lossless reconstruction | Give the dependency that makes each split lossless. Use an independent expected fixture and SQL comparisons in both directions, including multiplicities, ordering, empty sets and colliding tenant-local IDs. For example, three covered spaces, two signers and one guarantee for a particular suite must reopen with those exact sets and that single guarantee. |
| Check authority and recovery | Exercise the normal authenticated caller and the actual restricted PostgreSQL role, including row-security policies and access through scoped functions. Check success and denial across owners, tenants, revoked grants and applicable guest, worker and operator roles. Reopen as an entitled user after restoring PostgreSQL and referenced bytes. Verify keys, foreign keys, permissions, accepted revisions, amounts and original digests. |

Reuse earlier evidence when the relevant schema, code, permissions and caller still match. Record the source pin and comparison. A changed migration, writer, policy or codec needs its affected checks rerun. If the review finds a defect, capture a failing fixture, fix it in the owning repository, and apply the migration to an isolated restore containing old and new revisions. Compare before/after facts, grants and exports, then rerun the affected callers and downstream apps.

## 3. Review all 21 apps through their business workflows

Inventory commands from each app's UI and server handlers. For every material transition, record the role, starting state, successful outcome, denial or failure, and outcome after fresh sign-in. Use each app's real launcher and My files. Cover import, edit, Save, Save As, Close, rename/move, export, reimport and reopen. Check wrong-app and malformed imports, concurrent or stale saves, recovery of the unsaved edit, and supported date, time-zone and currency boundaries. Verify that routine edits commit relational facts and the accepted revision together, with zero new serialized whole-project copies. Compare uploaded or signed originals byte for byte and reopen a previously accepted byte-backed revision.

The table assigns each app one primary review. Replay the linked apps together even when their schema was reviewed in another row.

| Business fixture | Primary apps | Independent acceptance check |
| --- | --- | --- |
| Vale Homes | Contracts, Property Management, Records | Both parties recover the same signed lease. Rent, the partial receipt and the $180 repair reconcile to $10,220 in Checking and $400 receivable. |
| Hedgerow Honey | Inventory, Point of Sale, Invoicing, Accounting | Two tills, a return and the $64 collection reconcile to $254 in Checking, with four jars held on July reopen. |
| Branch & Bough | Field Service, Shifts, Time Tracking, Expenses | Approved work and corrected costs reach their destinations once. The $450 invoice has $150 due and Checking closes at $535. |
| PO-108 delivery and claim | Fleet, CRM, Help Desk, Legal Case Management | The failed delivery, scoped scan, replacement, closed claim and issued $125 bill retain their actors, revisions and receipts. |
| Willow employer and childcare | Hiring, Workspace Wiki, Asset Register, Childcare, Surveys | Verify onboarding, equipment return, rejected pickups, a valid 510-minute attendance record and one owner-only survey response. |
| Lantern financing | Cap Table | Verify the corrected funding with Expenses and Accounting, $1,920 in Checking, the employee's 800-share view and revocation of the investor's access. |

Exercise interrupted, duplicate and unavailable deliveries on a disposable restore. Submit the same receipt from two sources, then reopen or copy the source and check for duplicate stock or money movements. An approved time or invoice posting awaiting delivery can defer an exhausted owner's retirement indefinitely. Verify the existing authorized retry, exactly one destination receipt and subsequent cleanup. Track the missing operator recovery path as an implementation finding with its own regression case. The local replay is recorded in `ACCOUNT-LIFETIME.md` under “Invoicing evidence and pending billing before retirement.” [Deployed retirement guard](https://github.com/CC-David-CC/invoicing/blob/74f50a6811fa5080499da2e5e2578351322d30ae/server/migrations/008_retired_invoice_editions.sql)

## 4. Reconcile the final release and record the verdict

1. On one identified serving release, use synthetic accounts to open all 21 launchers and all 21 file associations. Run the six linked scenarios through their real controls, reopen in fresh role sessions, and compare the accepted revisions against **both** independently queried SQL and the fixture's expected business totals. Include cross-business handoffs, automatic postings, guest isolation and robot revocation. Record desktop and physical S10+ results against the release and each app.
2. Restore the same database and referenced original bytes into a separate stack. Verify schema, grants, balances, stock, revision contents and receipt links. Exercise service interruption, retries and rollback to the previous compatible viewer, backend and schema there. Keep box-webhost running with its scheduled timer.
3. Update `LIVE-APPS.tsv`, `STORE-REGISTER.md` and `PROGRESS.md` after each completed review. For each unit record its exact release, evidence, verdict, remaining issue and next action. Use **proven**, **proof missing**, or **implementation defect** for each check. Report the counts as apps reviewed out of 21, stores reviewed out of the discovered total, and business scenarios reconciled out of six. Publish the source pins and shareable results to GitHub. Keep raw databases, credentials and private account evidence outside Git.

The final qualification requires 21 proven app reviews, a supported disposition for every discovered store and former writer, and six reconciled scenarios on the recorded release. Any open check stays visible with its effect on users and the evidence needed to close it.
