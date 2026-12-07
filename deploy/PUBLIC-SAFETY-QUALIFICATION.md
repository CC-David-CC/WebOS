# Public Safety qualification on ksu.codes

Open **Apps → Public Safety** on the WebOS desktop. The Portal accepts resident submissions to an agency's enabled public destination. Staff sign in with named accounts in Police Dispatch and Police Records.

## Reproduce the workflow

1. In Dispatch, a configured agency administrator selects **Provision an agency**, chooses training or operational mode, enrolls staff by WebOS subject, and adds a unit. Enable the public resident destination and enter a label. Staff start their own shifts under **My desks**.
2. As a guest in Public Safety Portal, select the destination, send a description and photo, and save the intake ID and private receipt code. For a machine-generated event, enroll an agency-bound source with the installed Portal admin command and submit the event through the authenticated loopback producer.
3. In Dispatch, accept the report, link the duplicate event, and assign the unit. The officer acknowledges it, opens the linked report in Records, and records a custody transfer. A second officer can return the item.
4. A supervisor returns the report for correction and approves the resubmission. The clerk prepares and reviews a redacted extract for the resident, publishes it, and saves it to WebOS Files. The officer can amend the case.
5. Reopen the Portal in a fresh browser and use **Check a receipt**. The reviewed extract appears. An unrelated receipt code is denied.

## Observed results

The release desktop was qualified on a clean staging database with zero agencies, requests, calls or reports. The general staff, background reconnect, conflicting assignment, queued update, handover and cross-agency isolation checks passed. Local upgrade comparisons matched 234 historical rows across 19 relations. The staging desktop used development identity settings. The three tested browser bundles matched the production archive byte for byte.

On ksu.codes, training agency **Campus qualification 5aa15508** accepted a guest photo report and received the kiosk event. A retry returned the same event ID. Dispatch linked both intakes to call **4**. Case **4** recorded custody, correction, approval and a subsequent amendment. The reviewer-issued extract remained pinned to approved revision **5**. A different receipt code was denied. The temporary QA provisioning grant was removed and the WebOS service restarted. Fresh Chromium sessions reopened the private receipt, case history, custody history, and the same Files revision. All 77 pre-existing police rows in 15 production tables matched the backup after the run.

| Component | Deployed revision |
|---|---|
| police-dispatch | `6c497870ba5b16781d5ff51439cc88e28bf67e416f90d9414bf2c558497eb764` |
| police-records | `3526af5c47283cbdf6b2e2f5ad3e6aa0c60e3fd409909407d34247675f59210c` |
| public-safety-portal | `5ef3af170019844f02226f2af5c128918f4081ed8cf25006517d4df8cc608630` |
| WebOS | `dc1bb5d2376d0b28a2b00346ca94c71eb112c6eb` |

Viewer manifest SHA-256 `b519f300c4e9a27b9f13ee311307e84829f0432d93ab1e517db6d90d835ce7a3`. Release file SHA-256 `c6a2aa72af6ec7dfd87f15b351049263d3c1ea93c4075d6d9de5ecfb37d6315a`.

The repeatable split browser run lives in [tests/public_safety_campus.mjs](../tests/public_safety_campus.mjs). It accepts a private resume file between the exercise and reopen phases. Treat that file and the QA account roster as credentials. The signed staff and agency isolation checks are in [tests/public_safety_desktop.mjs](../tests/public_safety_desktop.mjs) and [tests/public_safety_access.py](../tests/public_safety_access.py).

## Local two-shift and store-van exploration

A newly provisioned training agency on the isolated regional desktop received a resident report at Buymart Marietta. The store manager selected an existing EarthCraft property, and Dispatch approved sharing its name and coordinates with that agency’s public destination. The report, assigned field desk and linked case carried the same mapped property. An authorized officer looked up VAN-101 against the incident time. A registrar subsequently replaced the plate and corrected the original transcription. Fresh signed desktop sessions after a service restart showed the original lookup, later corrections, mapped place and reviewed resident outcome.

Dispatch assigned the field unit. The outgoing and incoming dispatchers handed over two open incidents. The second dispatcher saw the responsible desk and outstanding reception task before closing the incidents. A Records supervisor assigned a witness interview to a second officer, who recorded the result. The field desk had no controls to assign a unit, name dispatch relief, accept a desk handover or take dispatch coverage. These were separate named Chromium sessions.

To repeat, start an isolated regional WebOS desktop with a manager-linked EarthCraft store, a business that manager can register a van for, and named fixture accounts. Run `tests/public_safety_desktop.mjs` with `WEBOS_VIEWER_ORIGIN`, `WEBOS_BROWSER_HELPERS`, `PUBLIC_SAFETY_QA_ACCOUNTS`, `PUBLIC_SAFETY_STORE_BUSINESS`, `PUBLIC_SAFETY_MAPPED_PLACE`, and an unused private `PUBLIC_SAFETY_RESUME_FILE`. Restart the service, set `PUBLIC_SAFETY_REOPEN` to the saved file, and rerun.

The independent Dispatch test `rehearsal/coverage-source.py` exercises two published Shifts editions in a rolled-back database transaction. It covers shift end, a relief dispatcher arriving while the outgoing desk is still signed in, a changed recipient, ambiguous coverage, a no-show and duplicate acceptance. The named desktop run above used an explicit dispatcher handover. The desktop swap and restart check below exercised the published change. The live Campus evidence above predates these changes.


### Published swap through the desktop

On the isolated regional installation a scheduler published two contiguous dispatcher slots in Shifts and linked that board to a new training agency. The outgoing dispatcher left an open incident with an outstanding store check and ended the shift. In separate Shifts sessions the original relief worker requested a swap, the replacement consented, and the scheduler published revision 2. Dispatch showed the original recipient the changed name and no acceptance control. The replacement saw the outgoing owner until the due handover was accepted. After restarting the service, the replacement reopened the incident, responsible desk and outstanding task. Run `tests/public_safety_shifts.py` against a fresh site and three workers available during the test interval. Its optional `PUBLIC_SAFETY_STAFFING_REOPEN` value is the printed agency name.

### Custody and WorldOS incident overview

On the same desktop an on-duty officer opened a field incident and referred a named fictional person to Intake Centre. The intake desk saw the pending authority check. A different facility saw no referral. The service denied admission with an unverified order and both the officer and intake desk reopened the refusal after a service restart. The facility's **Incident overview** showed its own custody decision and the referring desk. The separate custody database test used transaction-local source fixtures for verified admission, a revoked order, refused and accepted transfers, two deliveries of the same event, item return and release. Actual detention and release order verification and person transport remain unqualified. The installed Legal Case Management supports case editions and cargo decisions. Its record ordering table stores display positions. Fleet has delivery runs and cargo receipts.

Use `tests/public_safety_custody.py` with the same QA account and origin settings as the Shifts test. Set `PUBLIC_SAFETY_CUSTODY_REOPEN` to its printed agency after restarting. The custody repository contains the independent `tests/episode.py` run. During the store workflow, **Incident overview** in Dispatch showed the Registry event waiting for its linked report, and Police Records subsequently showed receipt of the lookup and publication of the reviewed resident outcome. The overview uses signed agency and facility permissions and reads the owning systems.

To create a fresh mapped store, run `tests/public_safety_store_fixture.py` with the same QA roster, origin and a unique `PUBLIC_SAFETY_STORE_TAG`. The manager creates the business and native stockroom, a second named user accepts the worker appointment, and the manager links the saved property and stockroom in EarthCraft. Its JSON result provides the business and place for the store-van browser run.

### Live store and scheduled relief on December 6, 2026

On ksu.codes the store-van and relief workflows both passed in newly provisioned training agencies. The published build was WebOS `8309f67bc52b195ad614949becea9e95074434e8`, manifest `3fbd8ef7bc2e2cc944f12ac0815d437d5adbf349081a2ddba4c6a846b6d3870c`. Its components were Dispatch `3a8f31c46a43`, Records `932a42524c16`, Portal `236047c5ef6f`, and Vehicle Registry `469965118902`. The parent component manifest pins all four full Git object IDs. The production upgrade preserved all 127 pre-existing rows across the 36 compared police and portal relations.

1. Set the origin to https://ksu.codes and use a roster of distinct training accounts as described above. Run the store fixture and use its business and mapped place for the desktop run. The manager registered a van, the registrar approved it, and the assigned officer consulted its plate during an incident. After plate replacement and correction, the officer reopened the original lookup. Records received the lookup, and the resident reopened the reviewed outcome with the private receipt.
2. Run the Shifts test with a fresh training employer and named workers. The scheduler published the roster. The outgoing dispatcher left a store check open. The replacement consented to a swap and the scheduler published it. Dispatch excluded the original relief worker. The outgoing dispatcher remained responsible until the replacement accepted and found the outstanding action.
3. Remove the temporary training-agency creation grant, restart the service and run both reopen commands above with the original private receipt file and printed coverage agency name. Fresh sessions reopened the resident outcome, original lookup and linked Records history. The replacement reopened incident ownership and the outstanding action in Dispatch and the WorldOS overview.

The custody mentioned in the store run is an evidence-handling step. Qualification of person admission, transport, transfer and release is tracked separately.

### Signed custody orders and person transport

The integrated staging desktop used separate WebOS accounts for the field officer, issuing desk, intake facility, receiving facility, transport coordinator and driver. Legal issued an admission order, the officer selected it on the originating incident, and Legal revoked it before intake. The intake desk's admission attempt failed. A second issued order authorized admission. Placement, held keys and a visit were recorded separately.

On the first trip the coordinator assigned a driver, the driver collected the person, and the receiving facility refused. The sending facility retained responsibility and waited for the driver's return confirmation. On the second trip, acceptance failed before arrival. The driver recorded arrival and the receiving facility accepted. Legal issued a release order specific to the admission. Unreturned keys blocked release until the receiving desk recorded the return receipt. After restart both facilities reopened the released episode and incident overview. Legal retained the revocation and Fleet retained both outcomes. The signed coordinator also repeated a dispatch command and submitted conflicting instructions with the same command ID. Fleet returned the original job on retry and rejected the conflict.

Use an agency provisioning account and a private roster with keys `admin`, `officer`, `supervisor`, `clerk`, `partner`, `dispatcher`, `relief`, `resident` and `outside`. The account used for Legal needs access to the Legal Case Management app. The coordinator and driver need access to Fleet. Set `WEBOS_VIEWER_ORIGIN` and `PUBLIC_SAFETY_QA_ACCOUNTS`, then run `python tests/public_safety_person_transport.py` with Playwright and Chromium. Save its printed agency name. After service restart, rerun with `PUBLIC_SAFETY_TRANSPORT_REOPEN` set to that name. This opens fresh signed sessions in all three receiving apps and verifies the recorded decisions without submitting new business events.

For the custody release the backend archive contains two entry points. Apply `upgrade.psql` and `custody-upgrade.psql` with `psql -X -1 -v ON_ERROR_STOP=1`, setting `files_role` to the native Files service role and `police_role` and `service_role` to the agency gateway role. Use a baseline with the police, portal, Legal, Fleet and Files schemas installed. The combined migrations ran twice on a copy of the upgraded Campus database. Comparison preserved 681 original rows across 56 police, portal and registry relations.

## Live custody release on December 6, 2026

Hosted manifest `5af51c54573efc25a6745a2c7b61ba7284a6ece189df984f10e16da555161d96` was built from WebOS `4ee4af7a6b7554d07dd7449e49f102ca958a5a9d`. All 157 changed hosted files passed the release checks, including 144 protected assets for Legal and Fleet. The PostgreSQL upgrade retained all 229 pre-existing rows across the 56 compared police, portal and registry relations.

| Owning repository | Tested revision |
| --- | --- |
| police-dispatch | `08630c915eafdb260e2aae67ac34af91ef00b88dcd4057453f7cfebe221e3558` |
| police-records | `932a42524c165caf94a661ebf017a44418a8b648ca1c3a46fb97335c5be4843a` |
| public-safety-portal | `236047c5ef6f23c5cdf9197a11ee76f2ba637ec61e8ab416edd78d6f96df0d4d` |
| vehicle-registry | `4699651189028a3158d357864842d2e2eda7640323020d26bc731fa02cd30fc0` |
| custody-management | `53989f03d81d6cd79d27c089816874a458c62a3b0d8b41b311c99be9856c9de8` |
| legal-case-management | `ebeb5b9b6d19b64755bf892ab4291361a0ff559c` |
| fleet | `313d6da68b96347c9661b10af3852c6e7be94ba1` |

Open **Public Safety → Police Dispatch** to provision distinct named desks in a training agency. The officer opens the originating incident. In **Management → Client Services → Legal Case Management → Custody orders**, the issuer selects the incident and issues the admission order. In **Public Safety → Custody Management**, the officer selects it for referral and the intake desk checks it at admission. The transport coordinator and driver work in **Management → Assets & Inventory → Fleet → Person transport**. The receiving facility records acceptance or refusal and the final release in Custody Management. The person in these runs has a registered WorldOS account.

In the isolated live training agency `Custody ca903646`, a revoked order failed at intake. A replacement order enabled admission. The first facility recorded placement, keys, and a visit. A refused trip required a confirmed return. The second trip transferred responsibility on acceptance. A job retry returned its original identifier and conflicting instructions were rejected. The receiving desk returned the keys and then released the person under a separate verified Legal order. Both facilities agreed on the final outcome.

After the temporary training provisioner was removed and the live service restarted, fresh sessions in Legal, Fleet and both facilities reopened the final decisions. The prior store agency reopened the original registry lookup, reviewed resident outcome and linked Records history. The replacement dispatcher in the prior coverage agency reopened the outstanding store check and confirmed ownership. The live service health check passed.

The next unverified handoff is relief within a facility while an episode is open. Use an incoming facility worker, a held item and an outstanding trip or return to test who acknowledges the handover and where the next action appears.
