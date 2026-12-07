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

The independent Dispatch test `rehearsal/coverage-source.py` exercises two published Shifts editions in a rolled-back database transaction. It covers shift end, a relief dispatcher arriving while the outgoing desk is still signed in, a changed recipient, ambiguous coverage, a no-show and duplicate acceptance. The named desktop run above used an explicit dispatcher handover. The next scheduling check is to publish a swap in the Shifts UI and observe the incoming Dispatch desk on the same desktop. The live Campus evidence above predates these changes.
