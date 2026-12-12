# Active ksu.codes release

## December 12, 2026 launcher inventory and Linux X11 deprecation

**179 launchers on [ksu.codes](https://ksu.codes/)** on December 12, 2026. The signed-in menu showed all 179 and the guest menu showed 151. Turnover is included under Management. The 178 browser packages include one Grid Tools package for both Fabrication Studio and Mesh Editor.

Linux X11 (ARM64) is the active graphical Linux launcher under Programming. The slower [Linux X11](https://github.com/CC-David-CC/linux-x11) launcher is deprecated and disabled on ksu.codes. Both Terminal launchers remain available.

[GPU and software results for all 180 tested launchers](../apps/RENDERING.md)

The current release removes only the legacy launcher ID and its package registration, then refreshes the cache identifier. Keep the optional legacy Linux X11 package inputs out of active deployments. Source pins and previously installed assets remain available for rollback. Removing this launcher does not migrate or delete account files.

Earlier on December 12, the public manifest omitted Turnover while the profile, build, bundle registry and signed-in menu already included it. That inventory correction changed only the two metadata files. The desktop, apps, backend package and component selections stay the same. The previous 17 editor integrations remain installed. For source history, the top-level parent records the base assembly and the last entry in the overlay history identifies the latest change.

The [application assembly](https://github.com/CC-David-CC/WebOS/tree/290f35ee4f0a2718156deffe8839b946ce501b09) selects 231 components across 188 app repositories, nine platform components and 34 other sources. Git submodules select 221 revisions and the source lock selects ten. A launcher can depend on several components. [Launcher matrix and source differences](../apps/CATALOG.md)

[Release manifest](https://ksu.codes/viewer-release.json) · [Build](https://ksu.codes/viewer-build.json) · [Desktop profile](https://ksu.codes/viewer-profile.json) · [Bundle registry](https://ksu.codes/assets/desktop/apps.json)

To check a release, keep the four files above at their original paths under one folder. Run the verifier from the repository root. It compares IDs, checks the three input digests and accounts for the shared Grid Tools bundle. Capture guest and signed-in menus separately whenever visibility or labels change.

    python3 scripts/verify_viewer_apps.py /path/to/site --catalog apps/launchers.json
    python3 -m unittest discover -s tests -p test_viewer_apps.py

## December 5, 2026 regional workflows

All 93 household, town and regional workflows passed in rehearsal. After deployment, a signed-in user opened Town Clerk from the Apps menu and viewed Public Accounts at 1280 × 850 and 411 × 724. Production checks verified the assets and access rules for 25 updated apps and confirmed all 94 migration records. Checksums matched before and after migration for 985 ledger receipts and 3,168 file revisions. [Deployed source](https://github.com/CC-David-CC/WebOS/tree/e459e2b66aa48124efe878058b9c2d8502261af1) · [Live release manifest](https://ksu.codes/viewer-release.json)

## Service sponsorships

Open **Account Management → Sponsorships** to offer a capped agreement from a regular wallet for a four-hour renewal, an eligible company opening statement, or both. The beneficiary accepts the offer and selects the renewal payer. If the selected sponsor cannot pay, the charge pauses until an authorized payer is available. The beneficiary can choose self-payment. Ledger identifies both parties on the receipt and returns a reversal to the original wallet.

The funded rehearsal posted a 200 CC renewal and a 1 CC company opening statement. The beneficiary's trial balance stayed intact, a retry kept one renewal receipt, and a second funded sponsor could not charge the same period. The live test offered, accepted and ended an agreement at 411 × 724 and 1280 × 850. Both account statements matched before and after. Activation preserved 808 earlier Ledger receipts and the public four-hour signup term with a 24-hour recovery period. [Deployed WebOS revision](https://github.com/CC-David-CC/WebOS/commit/b52dfa9051e07c3d40aa0ef5dadd35f5a7217fb2) · [Viewer manifest](https://ksu.codes/viewer-release.json)

## Include supplier prices on Inventory order sheets

Inventory includes agreed unit prices, line totals and the currency in supplier order exports. A quoted line with ten sacks at EUR 12.00 exported as EUR 120.00. The live browser reproduced the same CSV and print sheet as rehearsal. Existing unpriced order lists keep their original columns. All 665 native Inventory tests passed. [Deployed WebOS revision](https://github.com/CC-David-CC/WebOS/commit/658a759a7b8dabe4127c3e6b0780d37692b1ece7) · [Inventory source](https://github.com/CC-David-CC/inventory/commit/fe0628665b81744cf3e662dcb28d751ee46fbbaa)

## Apply CodiCoin receipts to invoices

Open a saved Invoicing book, choose **CodiCoin settlements**, and review the Ledger transfer reference. The receiving account chooses the invoice, the CC principal to apply, and the agreed amount in the invoice currency. The settlement clears that portion of the balance. The receipt identifies the payer and shows the fee on the original transfer. Bookkeepers record the consideration in Accounting using the verified receipt and their chosen journal account. Bank and cash exports continue to show conventional receipts.

The funded rehearsal cleared the €80 repair with 5,000 CC and one 10,000 CC fee. Both parties also reconciled four installments across three transfers. Visible Chromium on ksu.codes reopened the prior invoice at 411 × 724 and 1280 × 850 and exported the identical PDF. The settlement controls refused a reference with no authorized incoming transfer. The migration preserved 808 prior Ledger receipts. [Deployed WebOS revision](https://github.com/CC-David-CC/WebOS/commit/0a800d4cdfbae6e283a322d1747d490cec14755b) · [Invoicing source](https://github.com/CC-David-CC/invoicing/commit/a7b47c9ef651607d1939c2fd24e9d2b4d287facf)

## Share an editable Accounting book

Records can deliver a saved Accounting book to an addressed recipient. The recipient can save the original in My files and open it in Accounting. On ksu.codes, a supplier sent a 16,338-byte book containing its issued €80 repair invoice. The recipient saved it at 411 × 724, repeated the save and recovered the same file revision. On a 1280 × 850 desktop, the recipient reopened the journal and exported the original bytes, including the invoice PDF. A third account received HTTP 403 for the saved reference. All 36 earlier document deliveries retained their receipts. [Deployed WebOS revision](https://github.com/CC-David-CC/WebOS/commit/22f2741874e4cffcc1976db29c170d07e54a0e2c) · [Records component](https://github.com/CC-David-CC/records/commit/47fee747f9038a7689e5abe685186bfe120dd5c4)

## Save an accepted invoice in Files

In **Records → Document exchange**, accept the delivery and choose **Save to My files** beside its original. Choose a folder. A repeat save keeps the same file revision when the bytes match. If another document occupies that name, Records leaves it in place and asks for a different folder. Both parties can reopen the delivery receipt, which identifies the sender’s original and the buyer’s acknowledged project revision.

On ksu.codes, an independent supplier issued a €80 repair invoice. The buyer accepted it at 411 × 724 and recovered the same 3,361 bytes from Files after signing back in. A different same-name draft kept its original revision. An unrelated account received HTTP 403 for the saved delivery reference. Three separate accounts completed 20 signed app sessions across Invoicing, Records, CRM, Files and Account Management. An ordinary Chromium PDF viewer opened the invoice offline. [Deployed WebOS revision](https://github.com/CC-David-CC/WebOS/commit/bd804aca7505b9003758288492512519fb63a59d) · [Records change](https://github.com/CC-David-CC/records/commit/bd0a887a007101cdf5c7c8eeb7eb617cdfa7cbf0) · [Viewer manifest](https://ksu.codes/viewer-release.json)

## Organization wallets and transfer mandates

An owner invites a whole-organization payer in **Account Management → My businesses**. After the person accepts, **Ledger → Organization wallets** lets the owner set a total transfer limit and expiry. Each payment consumes the principal and the 10,000 CC Treasury fee from that limit and the organization’s available regular CC. **Records → People and affiliations** shows the dated authority. **Accounting → Company books** shows the organization’s regular balance, pending regular holds, available regular CC and trial balance. The signed payment and fee appear in the wallet statements and CSV export.

In the funded rehearsal, a town with 30,000 regular CC paid a contractor 5,000 CC. A 14,999 CC mandate was too small. A 15,000 CC mandate authorized the payment and fee. It left the town with 15,000 CC, the contractor gained 5,000 CC, Treasury received 10,000 CC and the signer’s personal balance stayed steady. The owner and bookkeeper reopened the town balance in Accounting. Replaying a lost confirmation recovered one receipt. Two competing requests against a second 15,000 CC mandate produced one transfer. Rejoining as payer required a new spending mandate.

On ksu.codes, 11 signed sessions used an unfunded test household. The registrar accepted a payer appointment and reviewed a 5,000 CC payment at 411 × 724. The desktop showed the 15,000 CC debit and disabled confirmation because zero regular CC were available. Records and Accounting reopened the grant and balances. The owner ended the mandate and appointment. The household’s final statement contained zero entries. Deployment preserved all 633 earlier Ledger receipts. WebOS `dd04d52b7df0a4d71c07cfae8a75d309b412419b`, viewer `4da8f90664db96cfe582da79c025de9c5edcdb69dbe625001a8427e1eaa13ff9`, gateway `6c794bbe226e19bc0250798479c8564c35d4d0e300bd9433f6700627bb57171b`. [Release source](https://github.com/CC-David-CC/WebOS/commit/dd04d52b7df0a4d71c07cfae8a75d309b412419b) · [Running viewer manifest](https://ksu.codes/viewer-release.json)

## People and affiliations

In **Records → People and affiliations**, a registrar can reopen the dated relationships for their household or organization. **CRM → Customers and suppliers** shows trading relationships. **Hiring → Staff register** shows employment and operating appointments. Owners and authorized whole-organization managers offer relationships in **Account Management → My businesses**. The invited person accepts with their own login.

WebOS `e402a7502bc721cc9dcfbfc621a060d15996d577` passed 13 signed sessions across five test accounts on ksu.codes at 411 × 724 and 1280 × 850. A resident also worked for a separate employer, bought from it and supplied it. The employer ended the supplier relationship, recovered the same receipt after a lost confirmation, and invited the person back. CRM displayed both supplier periods. The employment, customer relationship, residence and worker appointment stayed current. A coworker saw their own record, and a registrar opening the other organization by reference was refused. The viewer digest is `e7595b9a7db89cf85646bd17547b440fd7a77128042f0c2c01aa21e99eb8adbe` and the gateway archive digest is `5876e4d630f28e16c1af11619bde9c44f411177a72a7453f7dc8018cbad91bb4`. [Release source](https://github.com/CC-David-CC/WebOS/commit/e402a7502bc721cc9dcfbfc621a060d15996d577) · [Running viewer manifest](https://ksu.codes/viewer-release.json)

## Contractor revisits and leasing

WebOS `a24db1e8328821981da7a46a34394792dbf5b738` links a returned room item to a second assigned Field Service visit. Each identified leasing hold names the outstanding issue. A leasing reviewer can release the unit after inspection approval and recorded clearance. Both pre-existing inspections survived rollout, and the earlier approved report and its original photo reopened afterward. [Release source](https://github.com/CC-David-CC/WebOS/commit/a24db1e8328821981da7a46a34394792dbf5b738) · [Worker, contractor and leasing instructions](TURNOVER-WORKFLOW.md)

On ksu.codes a Galaxy S10+ submitted a previously captured test photo from the phone file picker and documented two rooms. A different contractor corrected the kitchen sink. An interrupted confirmation and retry produced one accepted Field Service revision. The reviewer at 411 × 724 saw the hallway exit light preventing release. The approved PDF preserved that open hold. After the manager recorded the lighting repair, the leasing reviewer signed the release, and the manager reopened it at 1280 × 850. The public viewer digest is `4185a5c37325685c98a43d4b1ed6874f86bd6e1ec42dffa7bd5152690f62eb2a` and the gateway archive digest is `0d7be365f131533eda2d7f169ff54eea6b99df32eb0b17cbf05a7a2f9ccfa380`. [Running viewer manifest](https://ksu.codes/viewer-release.json)

## Company books and appointments

An owner can create a business in **System Tools → Account Management → My businesses**. The company starts with its own book and a zero-balance regular wallet. The owner invites a bookkeeper by username. Accounting accepts balanced opening entries, shows who pays the 1 CC service charge and records the signed receipt. Records reopens the same company statement. A person can keep a separate personal Accounting project.

On ksu.codes, a bookkeeper accepted an invitation at 411 × 724 and posted €125.50 in cash against opening equity. A fresh Ledger session found one 1 trial CC debit. The owner reopened both entries and the original signer's receipt in Records at 1280 × 850. Before acceptance and after the owner ended the appointment, the saved business reference returned HTTP 403. The rollout preserved all 56 existing teams and their memberships. Signed launches of 21 restricted apps verified 46 files against the released SHA-256 digests.

The company books release used WebOS revision `df76017bbad608615100aa756a577fddb6c7fbc4`. The viewer manifest digest is `28596e860db806d83f2054248cb60d89ae7bf2a7a1940f9904090c0686f3b6a6` and the gateway archive digest is `7024b0e97a5250643e063186ee07dfcc250f3e7ad9496e130ac177535380e2b9`. [Release source](https://github.com/CC-David-CC/WebOS/commit/df76017bbad608615100aa756a577fddb6c7fbc4) · [Running viewer manifest](https://ksu.codes/viewer-release.json)

## Signup and recovery

WebOS `50fb4cb89a36bc8c7d9d494ea1689854c003cdb6` publishes the terms before registration. The live offer gives a person 10,000 trial CC, four guaranteed hours and 24 hours to recharge or export their work after an unfunded renewal. Each four-hour renewal costs 200 CC. A new account on the 411 × 724 desktop showed one signup grant, 10,000 spendable trial CC and zero regular CC. [Release source](https://github.com/CC-David-CC/WebOS/commit/50fb4cb89a36bc8c7d9d494ea1689854c003cdb6) · [Published signup terms](https://ksu.codes/config.json)

Separate rehearsals covered the four-hour and seven-day offers with the same 24-hour recovery window. Students exported the original Python file during recovery, renewed for 200 CC, reopened the file under the same login and edited it. The seven-day student spent the 1,800 CC available for services and received all 41 promised renewals from the remaining 8,200 CC. At the exact recovery deadline, a new export was refused. A refill received one second earlier still renewed the account when the timer ran late.

The signup release used viewer manifest `9a6154c5ab9614ccafa6ae57d64802ea77ecbd41c1f2504398bd36a377dde5a2`. The signup release used gateway archive `a5a521631dd9245849d64b4dbe3c2e4113adf5abfc0107f337042004f7ca7e35`. The gateway and renewal timer use the same release packages. [Running viewer manifest](https://ksu.codes/viewer-release.json)

## Personal Ledger

WebOS `f4927c3125b54f93d758ee97f79ab5e3d35b3800` enabled regular-wallet payments and sponsored trial refills. Ledger shows the recipient, the amount they receive, the 10,000 CC Treasury fee and the sender's total before confirmation. Only available regular CC can fund a payment. A Treasury operator can grant trial CC with a recorded beneficiary and purpose. [Release source](https://github.com/CC-David-CC/WebOS/commit/f4927c3125b54f93d758ee97f79ab5e3d35b3800)

Before deployment, the signed-in desktop had no payment form. After deployment, the same account reviewed a 1 CC payment at 411 × 724, saw the 10,001 CC total and had confirmation disabled at zero regular CC. In rehearsal, independent logins reopened one 5,000 CC payment, its 10,000 CC fee and the resulting 15,000 CC sender balance. Reopening an interrupted Treasury refill also recovered one receipt.

The payment release used viewer manifest `cfd967ec6539846331371144bffc45cc75f008d49a4d6aa82aed862c51199f6d` and gateway archive `b452da9b4bbca1f4e750ab7b3938c5b462cbbf0e8381340421bac4c9780fcbb3`. The gateway retained its instance and signing issuer.

## Management menu

Signed-in accounts have 25 launchers under Apps → Management. Turnover, Field Service and Property Management open directly from that menu. Office contains 16 document, spreadsheet, presentation and mail apps in alphabetical order.

| Management submenu | Apps |
| --- | --- |
| Assets & Inventory | Asset Register, Fleet, Inventory |
| Client Services | Childcare, Contracts, CRM, Help Desk, Legal Case Management |
| Finance & Sales | Accounting, Cap Table, Expenses, Invoicing, Point of Sale |
| People & Projects | Hiring, ProjectCraft, Shifts, Time Tracking |
| Records & Reporting | Data Explorer, MetricCraft, Records, Surveys, Workspace Wiki |

Guests can open Data Explorer, MetricCraft and ProjectCraft from Management. A submenu appears when it contains a launcher visible to the current account.

## Property turnover

The signed-in Management menu includes Turnover. The live workflow linked a Field Service assignment to a Property Management unit, accepted two original phone photos and reopened the approved report from Files. [Measured workflow and controls](TURNOVER-WORKFLOW.md)

## Git source formats

WebOS accepts SHA-1 Git links and independently locked SHA-256 sources. The public viewer manifest identifies the format of each packaged source. Turnover ships from its independently locked SHA-256 repository. [Checkout, release verification and future retirement](GIT-SOURCE-FORMATS.md)

## December 4, 2026 desktop workflows

The Apps menu contained 142 guest launchers and 167 signed-in launchers. The guest set was a subset of the signed-in set. In visible Chromium, 165 distinct apps completed a basic workflow, including Remote Desktop with an assigned workspace. Editors were checked with saved content, including reopened drawings, notebooks, audio projects and Office files. Other checks included calculations, shell output, media playback and game actions. Each app was closed before the next launch. The live viewer manifest records the deployed WebOS revision in `parentCommit` and the component revisions in `components`. [Live viewer manifest](https://ksu.codes/viewer-release.json)

| Remaining blocker | Observed result | Requirement for a retest |
| --- | --- | --- |
| Image Studio and GPU Text | Both displayed the intentional pause on new GPU requests. | Resume the generation service when the owner chooses. |

Remote Desktop connects the owner to the shared llm-49 monitor. A separate registered test account can edit a file in a private llm-79 XFCE workspace, disconnect and reconnect to its saved work. The default **Native pixels** setting uses the browser’s display density. The private workspace adjusts to the window, and the shared monitor keeps its physical resolution. **Fit window** is available in the toolbar. [Remote Desktop component](https://github.com/CC-David-CC/noVNC/blob/7f330ed45ea189da7bf4452e50e6fbfc5d5eccb1/WEBOS.md)

New resizable windows use the desktop's Maximize action and retain a normal rectangle for Restore. Saved placement takes precedence. Files and Calculator both produced the bounds below. In all four runs the 72 px panel opened, the restored window moved and resized, the new placement survived a signed-in reload, and clicking Maximize reproduced the launch bounds.

| Chromium viewport | Previous launch | Fixed launch and manual Maximize |
| --- | --- | --- |
| 1280 × 800 | 604 × 800 | 1208 × 800 |
| 2560 × 1440 | 1244 × 720 | 2488 × 1440 |

PhotoCraft loaded its font catalog and rendered editable text. Help Desk aligned its ticket workspace with the navigation rail. ProCraft, OxyBrush and HumanMotionCraft saved and reopened edits using the Intel Gen9 hardware WebGPU adapter. Hosted project, donation and community controls were removed from the affected components. Their bundled guides, licenses, contributor credits and user-authored links remain available where applicable.

## December 2, 2026 WebOS PostgreSQL release

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `caa9ca2b46c53136b2f13c7c30097a0c258f07ccbdfd20859542cd44754f9df2` | `004546ace73770f68d986e2c164ef7b2f4cc0b35` |
| Backend | `d2136eafbc35f5fbb997300ee7fc2eed5907c00471e34dde95f06d70b706dfcb` | `004546ace73770f68d986e2c164ef7b2f4cc0b35` |

All 21 business apps are available to registered users. The four-hour PostgreSQL renewal worker is active, starts at boot, and catches up after downtime. A fresh registration in Chromium received the signup grant, opened all 21 apps, and reopened an ordinary file and a saved PostgreSQL project after signing in again. [Account Management and renewal runbook](test-maintenance/managed-accounts.md) · [4NF review plan for all apps and WebOS-owned stores](4NF-REVIEW-PLAN.md)

## Align result files open directly from My files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `a9d43121fe1b451b8cbab0c5b6748a63c6085f7e2cde15c714e9412349ca3400` | `5e8e3080cc4fcd7182e9b5458965e9b57c3037a1` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Files opens `.align.json` projects in Align `24bf4ace3bc690261bff0d89a37ee9408d602764` and checks the app when matching an already-open window. All 15 Files association tests passed. Hosted desktop Chromium and the S10+ solved two synthetic WAVs at 2.000001 seconds, saved, exported editor timelines, and reopened the exact saved result in Align. Desktop scoped coverage is 11 of 11. A fresh isolated phone sign-in also reopened the same account file and both linked recording revisions.

The release verifier matched six changed HTTPS paths and confirmed the running backend and issuer. On box-webhost, `sudo python3 -I -B /var/backups/webos-align-association-a9d43121fe1b/deploy-viewer.py rollback` restores viewer `33310551cfdd54e4fa7d10bb770f555e2866f34d4c091beb3fd117e321c9727b`.

## I Success Close and file recovery

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `33310551cfdd54e4fa7d10bb770f555e2866f34d4c091beb3fd117e321c9727b` | `a87f1a5651e58bd9f096df7d4e0a9e158358d78a` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

I Success keeps its Close button visible and uses the desktop palette for the file toolbar. The browser wrapper displays errors returned by the native practice loader. The isolated desktop test opened malformed TOML, kept the current lesson and saved byte-identical content to the original file. Scoped desktop coverage is eight of eight. The hosted S10+ and Chromium answered a counting problem and reopened the same `.isuccess` bytes through My files after closing. Isolated signed-in Chromium, S10+ and touch tablet also reopened the same server file. The published curriculum is `a2cc1582f55c33d642dbe8d7fec8b8d23678221b`.

The release verifier matched all 13 changed HTTPS paths and confirmed the running backend and account issuer. On box-webhost, `sudo python3 -I -B /var/backups/webos-i-success-close-33310551cfdd/deploy-viewer.py rollback` restores viewer `b3d7562df2dc94f19abbd24d0c001d9fd04592b628ed847dfd16eb7c820ae9e6`.

## SketchCraft browser STL and desktop qualification

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `b3d7562df2dc94f19abbd24d0c001d9fd04592b628ed847dfd16eb7c820ae9e6` | `b87032b9dc41f941c6b1d94cd072908dfd2ef920` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

SketchCraft `30c85a691c54f6906a947d36e130fb7d3ea8e89e` downloads binary STL in millimetres from **File → Export → Download STL (mm)**. The hosted Galaxy S10+ and Chromium downloaded a 12-triangle solid with a 200 mm height and the same bounds as the editable source. Both verified the project revision stayed byte-identical through export and checked the empty-model message. The Rust 1.99.1 build passed 94 native modeling tests, including STL byte parity and the output size limit. The 282 app tests also passed.

SketchCraft passed six of eighteen phone workflows plus Fit and fifteen of eighteen desktop workflows. Desktop verification added face grouping, a saved paint material and Blueprint appearance, and an A3 drawing sheet with a 1:50 model view. External CAD import, native backup restore, and desktop plugins belong to standalone SketchCraft. Other export formats remain standalone. [Phone workflow, tests and screenshots](https://github.com/CC-David-CC/sketchcraft/blob/6d3b684ab7e3edfc09fbf56d48ca45c24c73ee17/docs/webos-qa/PHONE.md)

The release verifier matched all seven changed HTTPS paths and confirmed the running backend identity. On box-webhost, `sudo python3 -I -B /var/backups/webos-sketchcraft-stl-b3d7562df2dc/deploy-viewer.py rollback` restores viewer `bdeb4cb0b66ceba720067066f84dc38af97ed612290e969a42ed2d8921aaa426`.

## SketchCraft portrait camera fit

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `bdeb4cb0b66ceba720067066f84dc38af97ed612290e969a42ed2d8921aaa426` | `79ab45e09b358e32598c889ab2c38ec8a5070beb` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

SketchCraft `b752e9d03967bca49cfe9417297942f6b9a101bf` fits models to both viewport dimensions. The hosted Galaxy S10+ and desktop Chromium drew a rectangular face, saved and reopened it from My files, pulled it into a six-face solid, and saved the new revision in place. The S10+ reopened the whole face and could reach Save with the software keyboard open. The exact isolated 820 × 1050 touch tablet passed the editing and file cycle. A new signed-in Chromium session reopened the byte-identical second save. Desktop passed eleven of eighteen documented workflows. External CAD import, model export, plugins and native backup restoration remain standalone SketchCraft workflows. [Phone screenshots and workflow coverage](https://github.com/CC-David-CC/sketchcraft/blob/531c5f6122cda72ccc214e70649cf76d3eacde0f/docs/webos-qa/PHONE.md)

The release verifier matched all five changed HTTPS paths and confirmed the running backend identity. On box-webhost, `sudo python3 -I -B /var/backups/webos-sketchcraft-phone-bdeb4cb0b66c/deploy-viewer.py rollback` restores viewer `b9b705bdfd4543d7ce0fcbcb8da2498773cc4ae34df62ec5085f0d11cdcd76c3`.

## Replicad filenames and dark file status

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `b9b705bdfd4543d7ce0fcbcb8da2498773cc4ae34df62ec5085f0d11cdcd76c3` | `fd162ab9b0bc01d9c6473947682dd87dc6bb8096` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Replicad `ac2f0290fe0870cf479dc1d8208dd6b62353eb4a` adds the correct extension to a bare project or export name and uses the desktop palette for readable file status. The hosted portrait Galaxy S10+ and desktop Chromium built a 40 × 40 × 20 mm box with a 10 mm hole, rotated and zoomed it, saved a second project revision, exported STL and STEP, and reopened the editable model through My files. The STL contained 908 triangles and matched the expected dimensions. An isolated signed-in check on the S10+ and desktop Chromium recovered the same project bytes after signing in again. The phone passed 8 of 15 documented workflows. Desktop passed 12 of 15. The touch-tablet emulation kept the app bar available at 820 × 1050. The file status measured 13.32:1 on all three layouts. [Physical-phone screenshots and complete test matrix](https://github.com/CC-David-CC/replicad/blob/06d8439fd78a0f027f50d7a7ee6c8739e7afd72a/docs/webos-qa/PHONE.md)

The release verifier matched all 13 changed HTTPS paths and confirmed the running backend identity. On box-webhost, `sudo python3 -I -B /var/backups/webos-replicad-phone-b9b705bdfd45/deploy-viewer.py rollback` restores the initial Replicad filename update `754d5f2fd41bdd6c7ba424a7b9cee99415053720917cbc3e05b1b4d514a04669`. Its own rollback script at `/var/backups/webos-replicad-phone-754d5f2fd41b/deploy-viewer.py` restores the PCBCraft viewer `7b60d3f1cbf85dd49e5e5c2420e7a1c3319ef905de2de811d24cbde31ade9570`.

## PCBCraft board framing and compact inspector

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `7b60d3f1cbf85dd49e5e5c2420e7a1c3319ef905de2de811d24cbde31ade9570` | `8c3c83cce1a9f927602bbac3d6ccb1e734de1a97` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

PCBCraft `407944c8cc33b063cde24fcf48cc9ade8cfe5621` fits a newly opened board, collapses the panels on a phone, and makes the expanded Properties card wide enough for position and side controls. On the Galaxy S10+ at 411 CSS pixels, the hosted schematic passed touch placement, an automatically suffixed `.pc` save and direct My Files reopen. On the exact isolated viewer, the phone moved C1 through the touch ribbon, saved the server-backed board, and reopened the identical revision after signing in again. All 82 tracks stayed in the saved board. [Physical-phone screenshots and reproducible fixture](https://github.com/CC-David-CC/pcbcraft/blob/516c426a29c6eaac1cf1536a29192aab798ab22e/docs/webos-qa/PHONE.md)

Desktop Chromium passed nine of eleven documented workflows, including an explicit `.pc` Save As, schematic editing, footprint movement, Undo and Redo, DRC for the sample board and fabrication export. The hosted desktop ZIP contained ten verified outputs. Touch-tablet emulation at 820 × 1050 opened the board and kept the app bar available. Authoring a new library definition and a new routed connection remain open in the parity checklist.

The release verifier matched all 13 changed HTTPS paths and confirmed the running backend identity. On box-webhost, `sudo python3 -I -B /var/backups/webos-pcbcraft-phone-7b60d3f1cbf8/deploy-viewer.py rollback` restores viewer `5946993ae026a9e4f6de7bf82fe47dc5977373f63a927d2cf6606e98663c3074`.

## OpenCADStudio compact drawing tools and Files routing

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `5946993ae026a9e4f6de7bf82fe47dc5977373f63a927d2cf6606e98663c3074` | `740cac29899de74b8042b48cc58a799549f513ef` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

OpenCADStudio `860481708ca81e1631a712a04802f589b1ac2d46` makes the Draw menu, tabs and command form reachable on a phone, including with the Android keyboard open. The hosted Galaxy S10+ and desktop Chromium both drew a line, cancelled and retried Save, reopened through Files, added a second line and confirmed both saved revisions. Fresh guest sessions have separate temporary Files. A fresh sign-in on the isolated release reopened server-backed Files and saved the second revision. DWG opens directly in OpenCADStudio. DXF opens in CADCraft by default and offers OpenCADStudio under Open With. [Phone screenshots, setup and desktop workflows](https://github.com/CC-David-CC/OpenCADStudio/blob/0c24ec3261ecbd927a97dd8616574077e5e6c280/docs/webos-qa/PHONE.md)

Desktop passed nine of ten documented workflows on the exact candidate, including DWG round trip, layer, dimension, paper layout, PDF export and the 3D solid DXF round trip. A malformed DWG showed a usable recovery report. Browser Xref Attach still needs a WebOS Files reader. An emulated 820 × 1050 touch tablet kept the app bar available and reached Measurement. The assembly passed 21 Files association and activation checks.

The release verifier matched all 47 hosted overlay paths and confirmed the running backend identity. On box-webhost, `sudo python3 -I -B /var/backups/webos-opencadstudio-phone-5946993ae026/deploy-viewer.py rollback` restores viewer `56f8d568effe543f4efa74d0d95092b365519dbb6af3c4eea2c8445a384989c1`.

## Mesh:Tool touch menus and editable workspaces

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `56f8d568effe543f4efa74d0d95092b365519dbb6af3c4eea2c8445a384989c1` | `a2a5d87131bd0eb706bde22961380f79d112573f` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Grid.Space wrapper `cb3a5aefa1450c222ca4c8c5f4a583aa426a5012` fits Mesh:Tool's menus inside the phone window and lets people open them by tapping. The exact hosted viewer passed on the Galaxy S10+ and desktop Chromium. Guests duplicated a mesh, exported a binary STL with 12 triangles and 20-unit dimensions on all axes, reopened the editable `.meshproj` from Files, saved in place and reimported the STL. Desktop verified the camera change, OBJ, 3MF and STEP export and a fresh signed-in Files reopen in isolation. The Moto G 5G and touch tablet repeated the core workflow in isolation. Kiri:Moto still sliced the example into 81 layers and passed its editable workspace and G-code cycle on the updated shared bundle. [Phone screenshots and desktop workflow coverage](https://github.com/CC-David-CC/grid-tools/blob/1b892db9ccd158d647951a03b98a56599f5b346d/docs/webos-qa/MESH-TOOL.md)

All 54 overlay paths matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-mesh-tool-phone-56f8d568effe/deploy-viewer.py rollback` restores viewer `8d25f92969abc49ee272bf182602a207031d5b19030d9222651eff9d4629ca92`.

## MathCraft2 notebook on phones and desktops

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `8d25f92969abc49ee272bf182602a207031d5b19030d9222651eff9d4629ca92` | `b20040445c1857db7e9b110bd5faf08b701261a7` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

The MathCraft2 notebook pinned at `06ce75d2c9712169cb2a801becb2945eb135b45c` shows a touch Run hint, a single copy of numeric output and higher-contrast errors. The exact hosted viewer passed on the Galaxy S10+ and desktop Chromium. The two-cell example returned 50, saved with the `.mathcraft2` extension and reopened with editable source. The phone app bar returned when the notebook was minimized. Desktop also passed variable reset, shortcut execution, another save and syntax-error recovery. Moto landscape and emulated touch tablet passed the same editable workflow in isolation. A fresh disposable signed-in desktop context reopened the server-backed notebook in isolated WebOS. Rust formatting, Clippy, workspace tests, dependency policy and the deployed engine tests passed. [Phone screenshots and coverage](https://github.com/CC-David-CC/MathCraft-upstream/blob/06ce75d2c9712169cb2a801becb2945eb135b45c/docs/webos-qa/PHONE.md)

All 14 overlay paths matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-mathcraft2-phone-8d25f92969ab/deploy-viewer.py rollback` restores viewer `3c7c0b2981c4b68ad7e6db20b398662cfe46be24dac7785af308318b02a55914`.

## MatCraft numerical consistency and MathCraft verification

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `3c7c0b2981c4b68ad7e6db20b398662cfe46be24dac7785af308318b02a55914` | `c99491bd7c49f024bfb39c407c47c50bed74b1b7` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

The MatCraft engine is pinned at `f91d07b74a58b17a02850bbafde6fdaefe9072e6`. Bode and the complex frequency response now use the same overflow-safe magnitude operation. `cargo xtask ci` passed formatting, Clippy, workspace tests, layer checks and the WASM target. The exact browser build passed the numerical comparison, syntax recovery and editable Files workflow on the Galaxy S10+ and desktop Chromium. [MatCraft screenshots and desktop coverage](https://github.com/CC-David-CC/matcraft/blob/fbc48ea0be66eec4d71010b38760bbd8480fb011/docs/webos-qa/PHONE.md)

MathCraft `f983f10c2a95d61b8efa0b02ef94fdb083a4d742` passed the existing hosted rotor experiment and editable worksheet workflow on the S10+, Moto G, touch tablet emulation and desktop Chromium. The desktop fit returned approximately 7.9982% damping, and a fresh signed-in session in the isolated viewer reopened and replayed a saved worksheet. [MathCraft screenshots and desktop coverage](https://github.com/CC-David-CC/mathcraft/blob/778c6daa8191f23e2932d36a2ea58c4cb5af1519/docs/webos-qa/PHONE.md)

All 18 overlay paths matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-matcraft-bode-3c7c0b2981c4/deploy-viewer.py rollback` restores the touch-workspace viewer `7f2ef5f0e62b1db0ac50341b6e8c7243a6af722fb4f25716e236b4e4eaf5351f`.

## MatCraft touch scripting and editable M files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `7f2ef5f0e62b1db0ac50341b6e8c7243a6af722fb4f25716e236b4e4eaf5351f` | `574193485e8027452701c252d96f489e4629a658` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

MatCraft's WebOS wrapper gives narrow windows a script editor, visible results and the same Files toolbar as Studio. The WASM engine is pinned at `9e0f03ba304b9fcd941bb63bf9d671762b8e3d59`. On ksu.codes the Galaxy S10+ and desktop Chromium calculated matrix determinants, recovered from invalid syntax, saved a bare filename with the `.m` extension, reopened the editable script through Files and saved another revision. The Moto G 5G and emulated touch tablet repeated the guest workflow in isolated WebOS. Desktop also reopened server-backed work from a fresh disposable session and passed the app's Open picker, draft preservation on cancellation, resizing between editing views and a 2D plot in Studio. MatCraft passed 8 of 10 documented desktop workflows.

All 18 overlay paths matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-matcraft-phone-7f2ef5f0e62b/deploy-viewer.py rollback` restores viewer `6676a3842adb988f7d75b32d9d4470914ca5ac5362a1f25876452c6922b0b23d`.

## Kiri:Moto touch menus and editable file cycle

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `6676a3842adb988f7d75b32d9d4470914ca5ac5362a1f25876452c6922b0b23d` | `10525098a86384491db948ac46ccf398c5d2a97c` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Grid.Space wrapper `f36e83dfafb6dd9f532596cdefeec93934e8cc43` gives the File menu a usable width, refreshes the account picker after uploads, and supplies the expected extension for bare filenames. The Galaxy S10+ and desktop Chromium replayed the hosted cube slicing, native workspace reopen, in-place save, and G-code Preview handoff. The test cube yielded 81 slices. Isolated desktop testing verified signed-in STL import from a real Files upload, fresh server-backed reopen, and a 24 mm, 12-facet STL export. The Moto G 5G repeated the core workflow in landscape. The shared Mesh:Tool wrapper passed a native file regression on the S10+. [Screenshots and workflow coverage](https://github.com/CC-David-CC/grid-tools/blob/2f6f3fc6bf782f54f98a8f0a5b8cfaa9541889d5/docs/webos-qa/PHONE.md)

All 54 overlay paths matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-kiri-moto-phone-6676a3842adb/deploy-viewer.py rollback` restores viewer `ec3deccd50677eda9ff2ab8e2b7181061c3ad6d68b42634e91ea87daf1ace736`.

## CAD Modeler phone menus and editable project files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `ec3deccd50677eda9ff2ab8e2b7181061c3ad6d68b42634e91ea87daf1ace736` | `1403ba2cbc64cb477b4e6c48bf06cad0e0e34a53` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

The CAD Modeler launcher uses ACAD editor `71ee2f30d6e13496b90e9e2affda413ca381b0fb` and the source-built OpenCascade worker. On the Galaxy S10+, the menu wraps, status text follows the dark palette, and a bare Save As name takes the current project format. The hosted guest reopened a native project from My Files, edited the rectangle, and saved again. Hosted desktop Chromium created and reopened a six-faced 20 mm extrusion. In the isolated install, the Galaxy S10+, Moto G 5G, emulated touch tablet and desktop also passed the native file cycle. Desktop verified signed-in server reopen for both `.cad` and `.jsketcher.json`. [Phone workflow and screenshots](https://github.com/CC-David-CC/acad/blob/0c8d2aaee47ba262f150aa3d6901f6d5630373b3/docs/webos-qa/PHONE.md)

All 153 overlay paths matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-cad-modeler-phone-ec3deccd5067/deploy-viewer.py rollback` restores viewer `118de96a1ce34be8046cec094e74570868e95f8ddd0e33ef828c2e24e2377627`.

## DRAKON Python touch and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `51ee63af95a5ee14d1326eaadbc69fe00a6f7bdb499bf294377f86d26cdc2641` | `af2694f8213bbe5f5da25ea55ce95b6576e27522` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

DRAKON Python runtime `77c1f11c40abeba9de071b2228387350e4f53660` uses the responsive DRAKON studio and Python's teal accent. Both physical phones passed the hosted guest edit, script export, and Files reopen workflow. Disposable signed-in sessions verified the same-path second save and fresh-session reopening. Python 3 compiled and ran the exported script. It returned `weak` for 12 and 69, and `webos_ok` for 70 and 71. The S10+ in portrait passed four of ten workflows. Desktop Chromium passed eight of ten, including Undo and Redo and importing a legacy Python DRAKON diagram. Touch emulation passed the 1024 × 768 Files cycle and opened Source in a 474 CSS-pixel split window. The Moto diagram area remains short in landscape.

All 21 changed paths matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-drakon-python-portrait-51ee63af95a5/deploy-viewer.py rollback` restores viewer `bf0df3442489`. [Phone screenshots](https://github.com/CC-David-CC/drakon-python/blob/f112027384924525cac853c0ca4498b42a8a0b88/docs/webos-qa/PHONE.md)

## DRAKON JavaScript touch and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `bf0df34424896616c7f119d347d0f61ee3cf8d5f31981d3a51dc9d57dc0965fe` | `469170ea182f0a95b824481d39b0e8181ed88699` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

DRAKON JavaScript runtime `556bdf98757ffb7fbf9af48b873a8fc142b41ff9` reuses the DRAKON phone and tablet layout fix with JavaScript's own colors. Both physical phones completed the hosted guest edit, module export, and Files reopen workflow. Disposable signed-in sessions verified a second save under the same project name and fresh-session reopening. The exported module passed Node's syntax check and returned `webos_ok` for 71 and `weak` for 12. The S10+ in portrait passed four of ten workflows. Desktop Chromium passed eight of ten, including Undo and Redo and legacy DRAKON import. Touch emulation passed the Files cycle at 1024 × 768 CSS pixels and opened Source at 474 CSS pixels in a split window. The Moto canvas remains short in landscape.

All 21 changed paths matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-drakon-javascript-portrait-bf0df3442489/deploy-viewer.py rollback` restores viewer `c3ac341ebf80`. [Phone screenshots](https://github.com/CC-David-CC/drakon-javascript/blob/f14b0877ef3bd045ee18c3f0c3b48d945b46eeb6/docs/webos-qa/PHONE.md)

## DRAKON Bash touch and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `c3ac341ebf800563a58f9eb96d564ae43d7380971a11fd6f8af3161148f67288` | `33b39cf3c198c44856e68d4c16909d28324e1aef` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

DRAKON Bash runtime `cf02726c613ede13b2924a4cb7614a6b1bad277d` fixes contrast and makes toolbar controls fit on phones and in a 474 CSS-pixel tablet split. Galaxy S10+ portrait and Moto G landscape passed the hosted guest edit, export and Files reopen. Disposable signed-in replay verified a second save and fresh-session persistence. The exported script returned `webos_ok` for 71 and `weak` for 12. On the Moto the keyboard left about 118 CSS pixels, and Apply stayed reachable. The diagram canvas remains cramped in phone landscape. Touch at an emulated 1024 × 768 CSS pixels passed the file cycle and the Source tab in the split window. Desktop Chromium passed eight of ten workflows.

All 21 changed paths matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-drakon-bash-portrait-c3ac341ebf80/deploy-viewer.py rollback` restores viewer `ed31e1b4f1c6`. [Phone and tablet screenshots](https://github.com/CC-David-CC/drakon-bash/blob/285d9c8fa321511eeb16ece37ec671c1c52943c4/docs/webos-qa/PHONE.md)

## CADCraft portrait menu and DXF files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `ed31e1b4f1c6ba81136ed5cea3740977b9b73abed675da6c408cf173496facac` | `d90166ba8af9eba3afd2599c952e87b37e07cc3f` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

CADCraft runtime `e44d26945579273e3406eea8d4488c1e160de138` wraps menu categories in compact windows. On the S10+ at 411 CSS pixels, **Window** and **Help** opened by touch and **Help → About CADCraft** displayed the dialog. Hosted guest drawing, cancel and retry, save and reopen passed. The isolated signed-in phone verified a second edit under the same DXF name, native Open and three exact drawing entities after a fresh sign-in. Desktop Chromium passed DXF reopen and PDF download at 1300 CSS pixels. The tablet layout at 820 CSS pixels displayed every menu category and the WebOS app bar. Native tests reported 328 passes and one ignored check.

All seven changed paths matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-cadcraft-phone-menu-ed31e1b4f1c6/deploy-viewer.py rollback` restores viewer `60e3e542c4f9`. [Galaxy S10+ screenshots](https://github.com/CC-David-CC/cadcraft/blob/bc898737a7acdaad80eb9f0efad2ddbf1d7fc448/docs/webos-qa/PHONE.md)

## Linux X11 phone fit and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `60e3e542c4f9a101ee16265ff57045f8a54ab3770192b01f645cfeee7caf93d9` | `05fd4e3b4c1d6633af23032e1694914ff5c17c5d` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Linux X11 runtime `d64d9a87947bf5ee3c4c2abdfe9ad84ae5af4ffc` applies the Zoom menu in CSS pixels. S10+ Fit grew from 157 to 411 CSS pixels. The hosted guest booted xterm and xclock, used 100% zoom and touch panning, and opened the xterm-written file in Text Editor from temporary My files. A separate signed-in phone replay reopened the exact file after a fresh sign-in. Chromium passed native xterm input, 1300 and 820 CSS-pixel fit, and a fresh signed-in Files reopen. Five of eight phone workflows and four of eight desktop workflows passed. Broader desktop and guest Chromium work remain stretch goals.

All 14 changed paths matched over HTTPS. The Linux image, v86, Chromium disk and notices reused their verified bytes. On box-webhost, run `sudo python3 -I -B /var/backups/webos-linux-x11-phone-fit-60e3e542c4f9/deploy-viewer.py rollback` to restore Terminal viewer `0d6e25894d6c`. [S10+ screenshots at source revision `f76c5e19c0b5`](https://github.com/CC-David-CC/linux-x11/blob/webos/phone-x11-fit/docs/webos-qa/PHONE.md)

## Terminal phone shell and Linux files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `0d6e25894d6c740ba41ef51035d930fa8c0587f75d2d2cca28fd86f67b69214e` | `604364f660052dd3543e17bffeb4d3a49f6e60a2` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Terminal runtime `d8c2271dbbc5658c3ddcdc79a3b148271bfacf63` labels the guest Linux home as temporary and identifies the account workspace for signed-in users. The dark guide opens Files. The S10+ booted the real v86 Linux image, ran commands, wrote and reopened a signed-in Linux home file in Text Editor from a fresh browser, and scrolled with touch. Its 44 CSS-pixel Enter control remained above the keyboard. Chromium at 820 and 1300 tested the shell. Desktop also passed independent PTYs, `stty size` after resize, nano, interrupt and clear, exact guest Downloads and temporary home reset on reload. Phone passed five of twelve documented workflows and desktop passed ten of twelve. Clipboard and dictation remain open.

All 12 changed paths matched over HTTPS. The hosted S10+ verified the guest storage guide and a RAM file write and read. On box-webhost, run `sudo python3 -I -B /var/backups/webos-terminal-phone-files-0d6e25894d6c/deploy-viewer.py rollback` to restore Digital Logic viewer `651878ead137`. [S10+ screenshots at source revision `ab5dfe145b68`](https://github.com/CC-David-CC/terminal/blob/webos/phone-terminal-files/docs/webos-qa/PHONE.md)

## Digital Logic phone truth table and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `651878ead1378ac2357ce062f982978ef1ac09474f7424096e55b64e0d578a73` | `9d3469dc78bb16a66603018c27999ae03aae5549` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Digital Logic runtime `89b5f22e5f39f753d80493fb3c0dfcbe78f7c691` adds Save As, completes editable and CSV filenames, and gives the dark truth table 13.32:1 contrast. The physical S10+ and Chromium at 820 and 1300 toggled the four half-adder input pairs, exported the exact truth table and reopened a signed-in editable project. The latest label edit saved to the original path. An invalid draft left the simulation and the saved revision intact. Desktop passed ten of twelve workflow groups, including all basic and advanced examples and a two-bit input. The S10+ passed six of twelve.

All 18 changed paths matched over HTTPS. The hosted S10+ guest verified the editable and CSV save flows and ran the revised circuit. On box-webhost, run `sudo python3 -I -B /var/backups/webos-digital-logic-phone-files-651878ead137/deploy-viewer.py rollback` to restore Circuit Simulator viewer `bf112eb8a951`. [S10+ screenshots at source revision `ee5340f81bff`](https://github.com/CC-David-CC/digital-logic/blob/webos/phone-logic-files/docs/webos-qa/PHONE.md)

## Circuit Simulator phone editing and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `bf112eb8a95190ee4c13ce4b3530e570d53ea5571dfc95b35e083e1e97a58948` | `30c1477c48865fe62daab8d354fca004933343d8` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Circuit Simulator runtime `452a11543aab08bcd321cfed5e42bc82d1e031e9` adds bare-name completion, a compact Save As button and dark native menus. The S10+ and Chromium at 820 and 1300 CSS pixels used the real resistor editor and verified 5 V, 6.66667 V and 7.5 V. They saved an editable circuit, reopened it from My files in a fresh signed-in session and saved a later revision. The phone and 1300 CSS-pixel Chromium saved probe CSV, PNG and SVG. WebOS Keep editing preserves a pending change. Discard changes preserves the saved revision and closes the simulator. Desktop and phone each passed six of ten documented workflows.

All 418 changed paths matched over HTTPS and the guest S10+ replay passed the editable and export workflows. On box-webhost, run `sudo python3 -I -B /var/backups/webos-circuitjs-phone-files-bf112eb8a951/deploy-viewer.py rollback` to restore Circuit Lab viewer `8a8be0c8cf3b`. [S10+ screenshots at source revision `0098960ad719`](https://github.com/CC-David-CC/circuitjs/blob/webos/phone-circuit-files/docs/webos-qa/PHONE.md)

## Circuit Lab phone plot and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `8a8be0c8cf3b1914d14fb1d3b5229e2dc59a95156c11d2527bdee5eeb655a705` | `4756dbfcd0971d0323b34170280504404d6c6569` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Circuit Lab runtime `23c0d64e8d1b986f73e502928097aba97f538675` uses the desktop color scheme, renders output-voltage plots at the current width and completes bare filenames with `.cir`. The physical S10+ and Chromium at 820 and 1300 CSS pixels verified the 5 V divider, 4.96632 V RC transient and editable Files reopen and same-path save. Desktop also passed supported suffixes, native import, AC and DC sweeps, MOSFET, Stop, and a two-session revision conflict, reaching ten of ten documented groups. The released solver wrapper passed the app's native circuit tests. Eight audit tests and twelve Files association checks passed. The refreshed browser source archive matches the UI source, existing worker, vetted binary and notices.

All 11 changed paths matched over HTTPS. The hosted guest S10+ reopened a temporary circuit and reran the revised 7.5 V result. On box-webhost, run `sudo python3 -I -B /var/backups/webos-circuit-phone-files-8a8be0c8cf3b/deploy-viewer.py rollback` to restore Virtual FPGA viewer `6cf99fdb3286`. [S10+ screenshots at source revision `b48366786843`](https://github.com/CC-David-CC/circuit-lab/blob/webos/phone-spice-files/docs/webos-qa/PHONE.md)

## Virtual FPGA Board phone controls and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `6cf99fdb32864e042400c0a0ff5a6a91a4ff1098062b763253771ab1509933eb` | `c3f89122bae095dea09a336890494f568f5748bf` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Virtual FPGA runtime `0fc6de7ef384d294e75b4375a709f0aa649c6217` adds Board and Editor navigation, 36 × 44 CSS pixel switch targets, and dark Files status contrast of 13.32:1. The S10+ and Chromium at 820 and 1300 CSS pixels synthesized and routed the Yosys half-adder, verified all four switch inputs, saved both source files and reopened and resaved them in a fresh browser session. My files used Text Editor by default for Verilog and offered Virtual FPGA Board through Open With. Desktop also ran Blink, captured a logic analyzer trace and marker, exported the Verilog netlist, and saved and reopened iCEBreaker PCF. Desktop coverage reached eight of ten workflows.

All 45 changed paths matched over HTTPS. Hosted S10+ replay passed the half-adder and guest file cycle. On box-webhost, run `sudo python3 -I -B /var/backups/webos-fpga-phone-files-6cf99fdb3286/deploy-viewer.py rollback` to restore FPGA viewer `0dea144bcb26`. Then run `sudo python3 -I -B /var/backups/webos-fpga-phone-files-0dea144bcb26/deploy-viewer.py rollback` to restore HDL viewer `a898c954da9c`. [S10+ screenshots at source revision `eaf3f6ecc722`](https://github.com/CC-David-CC/softfpga/blob/webos/phone-fpga-files/docs/webos-qa/PHONE.md)

## HDL Workbench phone waveforms and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `a898c954da9c31a40fe1c2f0936918bbe7cdbecf2d8a6821dd00515652cc3608` | `2935de5e851d2467e674b9c7347a9ff35975393b` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

HDL runtime `919db9a45464d8029764c9560cec56aac54f85cc` fits Run and the waveform to the phone width, raises the keyboard-open editor from 63 to 114 CSS pixels, and follows the WebOS color scheme. The binary studio wrapper suggests the compound `.hdl.json` suffix once. The S10+ and Chromium at 820 and 1300 CSS pixels verified Icarus half-adder results, signal selection, editable save, exact copy, fresh sign-in reopen and same-path resave. Desktop also downloaded VCD, rendered the Gates schematic and saved an exported Digital Logic circuit. Desktop covers seven of ten workflow groups.

The first hosted candidate was rolled back after two quick signal taps triggered Android page zoom. The touch fix kept browser scale steady, and the final viewer spaced the time labels by plot width. All 40 changed paths matched over HTTPS and the hosted guest repeated the project cycle. On box-webhost, run `sudo python3 -I -B /var/backups/webos-hdl-phone-projects-a898c954da9c/deploy-viewer.py rollback` to restore HDL viewer `ee80c48ee9ca`. Then run `sudo python3 -I -B /var/backups/webos-hdl-phone-projects-ee80c48ee9ca/deploy-viewer.py rollback` to restore the RISC-V viewer `f9c8cf22f559`. [S10+ screenshots at source revision `396ed7a9c12c`](https://github.com/CC-David-CC/verisim/blob/webos/phone-hdl-projects/docs/webos-qa/PHONE.md)

## RISC-V Machine Lab phone console and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `f9c8cf22f5593ed315f4a0ab8ca8ea77c65ac1b324f3aa8d212519decc58cc87` | `7b059ea939ede65c23c596ebba2b1c166813e5da` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

RISC-V runtime `9a52b700071c2b0f5bb7db99075dbfab1b79b9a7` gives phone commands 44 CSS pixel targets, adds a direct Console button and completes bare project names with `.riscvlab.json`. The S10+ and Chromium at 820 and 1300 CSS pixels booted the real xv6 image, typed directly in the shell, ran an edited two-line script, saved a project and a copy, and reopened and revised the project at the same path in a fresh signed-in session. A cancelled picker and an invalid suffix preserved the script. The desktop covers four of seven workflow groups. Command limits, project round trips and 12 Files association checks passed.

All 27 changed paths matched over HTTPS. The hosted S10+ verified editable guest projects and the revised script in the real xv6 console. On box-webhost, run `sudo python3 -I -B /var/backups/webos-riscv-phone-projects-f9c8cf22f559/deploy-viewer.py rollback` to restore ESP32 viewer `0bdf8d505ab3`. [S10+ screenshots at source revision `7d23dfa90b56`](https://github.com/CC-David-CC/riscv-rust/blob/webos/phone-xv6-projects/docs/webos-qa/PHONE.md)

## ESP32 Firmware Lab phone startup and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `0bdf8d505ab31aaed5349cf08f8d5162ff206044de4f316657dd36be4f198fc5` | `03e5bbbf7d87022dafb2454e2a40f17b2dc52132` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

ESP32 runtime `d72c20b54526d56ca203b8e9f38d0a4025bf322e` waits for the MicroPython prompt, makes UART output reachable with one tap, and uses the desktop color scheme in its program editor. The S10+ and Chromium at 820 and 1300 CSS pixels ran real MicroPython, saved and reopened `.esp32lab.json` and `.py` files in fresh signed-in sessions, and resaved changed code to the same project path. Generic Python opened in Text Editor after the bound Lab window was closed. The phone and desktop cover four of eight workflow groups. Twelve Files association checks passed. The WebAssembly engine, ROM and MicroPython inputs matched the previous package.

All 81 changed paths matched over HTTPS. The hosted S10+ ran the stock GPIO example and saved, reopened and reran an edited program as a guest. On box-webhost, run `sudo python3 -I -B /var/backups/webos-esp32-phone-programs-0bdf8d505ab3/deploy-viewer.py rollback` to restore Arduino viewer `a204a6b266d4`. [S10+ screenshots at source revision `e03de7f5813a`](https://github.com/CC-David-CC/esp32sim/blob/webos/phone-esp32-programs/docs/webos-qa/PHONE.md)

## Arduino Simulator phone controls and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `a204a6b266d44028661852afd9b0d66ccee981b2df5bd139604e2eba7ae99547` | `860fbb52b9b392944896697e04ebda7cbde6f0d0` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Arduino runtime `48e47f1b528ff5a76855724d3d1ee932791fab23` completes bare HEX, C and TXT filenames, shows save progress, and keeps the board and D13 label clear of the phone controls. The S10+ and Chromium at 820 and 1300 CSS pixels ran the ATmega328P Blink, D2, AND and Unicode serial examples, recovered from an invalid HEX, and saved and reopened all three formats in a fresh signed-in session. The desktop also passed independent worker state in two windows. Two reference tests and the retained worker and chunk comparisons passed.

All 24 changed paths matched over HTTPS. The hosted guest S10+ ran Blink, saved a bare HEX name in temporary My files and reopened it in Arduino. On box-webhost, run `sudo python3 -I -B /var/backups/webos-arduino-phone-files-a204a6b266d4/deploy-viewer.py rollback` to restore Pico viewer `b0d6980862c3`. [S10+ screenshots at source revision `65853479b501`](https://github.com/CC-David-CC/arduino-simulator/blob/webos/phone-uno-files/docs/webos-qa/PHONE.md)

## Pico Simulator phone Blink and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `b0d6980862c325379f81cc3b3dc58de87f441dfd63b44e91a81917e617eb00a3` | `8a6c55cf7d15f0706398c3f5722bdc73d4805c80` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Pico runtime `32afc75ad8f118342e9c8952ccf16bb328c6282a` keeps the board status visible, reports Blink stopping, and completes bare project and serial filenames. The S10+ ran actual RP2040 Blink instructions and observed GPIO 25 on and off. On the isolated account server, the phone and Chromium at 820 and 1300 CSS pixels booted MicroPython, exercised serial I/O, synchronized a `.pico` from a bare name, and reopened it through My files in a fresh sign-in. The physical phone resaved the same project with changed flash. All three layouts opened the serial snapshot in Text Editor. The Pico baseline, reference, MicroPython and 12 Files association checks passed.

The hosted S10+ confirmed Blink, its Stop status and launcher return. All eight changed paths matched over HTTPS. The ROM and MicroPython fixtures stayed in the private installation. Run `sudo python3 -I -B /var/backups/webos-pico-phone-files-b0d6980862c3/deploy-viewer.py rollback` on box-webhost to restore RustIRC viewer `2af400c3519e`. [S10+ screenshots at source revision `82b281687dd5`](https://github.com/CC-David-CC/pico-simulator/blob/webos/phone-blink-and-files/docs/webos-qa/PHONE.md)

## RustIRC phone simulator and dark transcript

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `2af400c3519e6cbecafa5ed6bd22586d27825dbb946eb1b214a05756fa52eaa7` | `0d56b76ba162c3da96e8fb33fff93b2d7862cce4` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

RustIRC runtime `a192061447538e0bd525d0eee3713dab32673a39` follows the desktop color scheme, gives phone controls 44 CSS pixels and describes the expected server response as a simulated reply. Its dark transcript measured 14.59:1 contrast. The S10+ and Chromium at 820 and 1300 CSS pixels connected, recovered from invalid names, exchanged exact messages in two simulated channels, disconnected, reconnected and minimized. The loopback browser test passed registration, PING/PONG, JOIN, message transport and cleanup. The current launcher hosts the browser simulation.

All eight changed assets matched over HTTPS. The hosted S10+ replay kept Send above the keyboard and confirmed the simulator's reply status. The viewer cutover preserved the backend process and issuer. On box-webhost, run `sudo python3 -I -B /var/backups/webos-rustirc-phone-simulation-2af400c3519e/deploy-viewer.py rollback` to restore the Chat viewer `fb0e264a3489`. [Hosted S10+ screenshots at source revision `6bd17f67febf`](https://github.com/CC-David-CC/RustIRC/blob/webos/phone-irc-simulation/docs/webos-qa/PHONE.md)

## WebOS Chat phone conversations and dark controls

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `fb0e264a3489529f206b664e518d0aeda76b9ee556387f975a83e370c4b9b468` | `4fb187e4b3b2528c84ca81beb00c7f477f69dd79` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Chat `d1cad10bada81b5b4e8df9414d7e850b514c039a` gives narrow conversations a separate reading view with Back, preserves the wider sidebar, and applies the system dark scheme to the directory and messages. The Galaxy S10+ searched for the second account, exchanged exact messages and reopened both after refresh. History space with the keyboard open increased from 68 to 173 CSS pixels. Back and Send are 44 CSS pixels high. Conversation text measured 13.32:1 contrast. Chromium at 820 and 1300 CSS pixels passed the exchange and retained the app bar and conversation sidebar. All six Chat service tests passed, including expiry archives and username reuse.

All eight changed paths matched over HTTPS. The hosted S10+ found its disposable peer, sent and received matching messages, reopened the thread after refresh and minimized to the launcher. Box-webhost verified the existing backend process and issuer throughout the viewer deployment. Run `sudo python3 -I -B /var/backups/webos-chat-phone-workflow-fb0e264a3489/deploy-viewer.py rollback` to restore MailCraft viewer `20d3656b91f1`. [Galaxy S10+ evidence](https://github.com/CC-David-CC/webos-chat/blob/webos/phone-chat-workflow/docs/webos-qa/PHONE.md)

## MailCraft phone startup and compose

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `20d3656b91f1267ffbcd6e4e4a749bfeabac80fab85f1cce181561df0b1b5108` | `550a7915f04924ea8c32582e25ae6811d2f519a9` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

MailCraft `061ef3e20940` uses the WebGL adapter's supported texture size, fits the composer above the phone keyboard and keeps delivery status readable. The Galaxy S10+ restored both test inboxes after refresh, composed and delivered an exact message with the keyboard open, and verified that a receive-only reply was denied. Chromium at 820 and 1300 CSS pixels delivered the expected test subjects and bodies. Rapid scripted focus changes in headless Chromium remain a follow-up. All 14 repository checks, including 10,552 passing native tests, and three JMAP gateway tests passed.

All 18 changed paths matched over HTTPS. The hosted S10+ opened MailCraft for a disposable registered account, refreshed into the same JMAP mailbox and returned to the WebOS launcher on minimize. On box-webhost, `sudo python3 -I -B /var/backups/webos-mailcraft-phone-compose-20d3656b91f1/deploy-viewer.py rollback` restores viewer `8069281f64e8`. [Galaxy S10+ evidence](https://github.com/CC-David-CC/mailcraft/blob/webos/phone-mailbox-workflow/docs/webos-qa/PHONE.md)

## Scríobh manuscript files and picker contrast

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `8069281f64e82d68861f8df8f7b079ba240883afe0dc8afbe572395107984a44` | `113ab0e3d702f40748f98e8a226f1913b84918ca` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Desktop `5def3aef9e819` gives the shared Files picker hint 8.08:1 contrast in dark mode. Scríobh `afc3feb30387` records three of ten workflow groups. The Galaxy S10+ and Chromium at 820 and 1300 CSS pixels edited two ordered chapters in rich text and Markdown, cancelled and retried Save as, saved a bare filename with `.scriobh`, reopened it directly from My files, and updated the same path. A fresh registered session matched the saved project bytes. Two SQLite store tests and 24 Desktop tests passed. The 18 rebuilt Scríobh assets matched the retained runtime.

All three changed assets matched over HTTPS. The hosted guest S10+ replay repeated the manuscript and file cycle. On box-webhost, `sudo python3 -I -B /var/backups/webos-scriobh-picker-contrast-8069281f64e8/deploy-viewer.py rollback` restores viewer `c2acfe055fdc`. [Galaxy S10+ evidence](https://github.com/CC-David-CC/scriobh/blob/webos/phone-manuscript-files/docs/webos-qa/PHONE.md)

## LoveCraft phone writing and backups

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `c2acfe055fdcdc1dbb74f50ca8de657542112cb6300454d89ca0571c47717870` | `b1e42313c656cd27e3f43b1174a79d9264f95931` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

LoveCraft `47d45201b1d0` fits the project dialogs and chapter outline into phone windows. The S10+ wrote a scene with the keyboard open, reopened it after refresh and restored an editable `.prosecraft` backup through the Android picker. Cancelling a second picker preserved the manuscript. Minimizing restored the WebOS launcher. Chromium at 820 and 1300 CSS pixels passed the edit, reopen and backup cycle. Desktop Chromium also exported the manuscript as plain text and reopened an edited outline summary in the preceding optimized preview. All five repository checks passed with 608 native tests passing and 7 existing ignored tests.

The hosted S10+ guest replay passed the manuscript and backup cycle. A desktop guest profile created on the previous viewer reopened the same browser library after the release. All 17 changed assets matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-lovecraft-compact-writing-c2acfe055fdc/deploy-viewer.py rollback` restores viewer `e91a7ae19ef0`. [Galaxy S10+ evidence](https://github.com/CC-David-CC/lovecraft/blob/webos/compact-writing/docs/webos-qa/PHONE.md)

## TextCraft phone status and editable files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `e91a7ae19ef02da5c0eb6157e928b6bb838c8da1d575f7f895a7936a63141129` | `d1eb8e3ecc530b3b1826a21e4e399030aa28330a` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Desktop adapter `d1f4259` fits the TextCraft editor and file status inside the app window. The Galaxy S10+ and 820- and 1300-CSS-pixel Chromium sessions created TXT and Markdown documents, cancelled and retried Save, reopened both through My files → Open With → TextCraft in fresh sign-ins, and saved a second edit to the same path. A UTF-16 LE fixture retained its byte-order mark and CRLF. The phone switched to Formatted view and displayed the revised Markdown. The editor runtime source is TextCraft `aee7b37`. Twenty-four Desktop tests passed.

Sixteen asset paths matched over HTTPS. Hosted guest Chromium saved TXT and Markdown, reopened Markdown through My files, and saved another edit. Reload cleared the guest's two files. On box-webhost, `sudo python3 -I -B /var/backups/webos-textcraft-phone-files-e91a7ae19ef0/deploy-viewer.py rollback` restores viewer `ee39f4de7bb8`. [Galaxy S10+ evidence](https://github.com/CC-David-CC/textcraft/blob/webos/phone-files-evidence/docs/webos-qa/PHONE.md)

## ProjectCraft phone scheduling and Files

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `ee39f4de7bb845dee1837b7fd460303921d34b66e317b9c429d31ed9312b8fd9` | `03ad63a6943bd2e84862833118c119b81681da69` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

ProjectCraft `251f396` and Desktop adapter `77daaa6` passed the Galaxy S10+ task, Gantt and editable Files workflow. The two-day draft ran November 26–27 and the dependency moved the review to November 30. CSV and Microsoft Project XML showed those dates and the same dependency. The phone reopened both exports through ProjectCraft. Phone and Chromium at 820 and 1300 CSS pixels reopened the native `.projectcraft` file in fresh signed-in sessions and saved a second edit. Status text measured 11.25:1 in dark mode, and the ready footer took about 22 CSS pixels. Twenty-four Desktop tests passed.

Eighteen asset paths matched over HTTPS. Hosted guest Chromium repeated task scheduling, both exports, native save, reopen and resave. Reload cleared the temporary project. On box-webhost, `sudo python3 -I -B /var/backups/webos-projectcraft-phone-files-ee39f4de7bb8/deploy-viewer.py rollback` restores viewer `0901c5fd1940`. [Galaxy S10+ evidence](https://github.com/CC-David-CC/desktop/blob/webos/projectcraft-phone-files/active-system/webos-app-bridges/projectcraft/docs/webos-qa/PHONE.md)

## MetricCraft report files and dark status

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `0901c5fd19402eaf4f4c1292a88b6b9060ea07b83296e677d442b75e6ecf73f7` | `ba23aef0af077746703e62e98f79ac1cf3df4f74` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

The Desktop adapter `29eb23b` gives MetricCraft status messages 11.25:1 contrast and removes the inherited footer margins. The app runtime is MetricCraft `0fa9621`. A Galaxy S10+ and Chromium at 820 and 1300 CSS pixels imported CSV, Excel and Parquet, saved a one-page report under a bare filename, opened it from My files after a fresh sign-in, added a second page and saved again. All three embedded source digests matched before and after the edit. **Insert → New page** works at tablet width where the page-tab plus overlaps the zoom controls. Twenty-four Desktop tests passed.

Nineteen asset paths matched over HTTPS. Hosted guest Chromium repeated the three imports, edit, save, reopen and resave. Reload cleared the temporary guest report. On box-webhost, `sudo python3 -I -B /var/backups/webos-metriccraft-status-layout-0901c5fd1940/deploy-viewer.py rollback` restores viewer `8ba9fd0bb526`. [Galaxy S10+ evidence](https://github.com/CC-David-CC/desktop/blob/webos/metriccraft-status-layout/active-system/webos-app-bridges/metriccraft/docs/webos-qa/PHONE.md)

## Data Explorer analysis files and dark results

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `8ba9fd0bb526a917173c23e403931dfcaa62a93289adc0022a9c23cd0d0dfa17` | `04e926cbb84686c6dd48f6a2615b94487d20c02d` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Data Explorer `da85284` accepts relative and bare output names for CSV and analysis projects. The phone source options start collapsed, and the save panel, status and grid follow the dark palette. The Galaxy S10+ and Chromium at 820 and 1300 CSS pixels opened the real Spreadsheet CSV, filtered it to trial 2 at 10.40, exported the row, and reopened the analysis in fresh sessions. The source digest matched and reopening rebuilt the result. Nine reference checks passed.

Twenty-four asset paths matched over HTTPS. Hosted guest Chromium repeated the source, query, export and project reopen before confirming temporary storage cleared on reload. On box-webhost, `sudo python3 -I -B /var/backups/webos-data-explorer-phone-analysis-files-8ba9fd0bb526/deploy-viewer.py rollback` restores viewer `8c65e86b901e`. [Data Explorer phone evidence](https://github.com/CC-David-CC/data-explorer/blob/webos/phone-analysis-files/docs/webos-qa/PHONE.md)

## Spreadsheet filenames, dark grid and phone tools

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `8c65e86b901ed000dfc5747b0b695a493c06e3688401aacdb7ed64672e224947` | `b26f7b875cc83e6bb559f3d46e0cc304424f58e7` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Spreadsheet `0d7e606` gives the filename field keyboard focus, adds `.codisheet` to bare names, and follows the WebOS palette. The S10+ and Chromium at 820 and 1300 CSS pixels edited the measurement workbook, recalculated its average, saved twice and opened it from My files in a fresh account session. The same sessions exported and imported CSV and XLSX. CSV carried the calculated value and XLSX carried the formula. Thirteen reference checks passed.

Fourteen asset paths matched over HTTPS. Hosted guest Chromium saved, exported and reopened the workbook and verified temporary Files cleared on reload. On box-webhost, `sudo python3 -I -B /var/backups/webos-spreadsheet-phone-workbook-files-8c65e86b901e/deploy-viewer.py rollback` restores viewer `0a387a0bf300`. [Spreadsheet phone evidence](https://github.com/CC-David-CC/spreadsheet/blob/webos/phone-workbook-files/docs/webos-qa/PHONE.md)

## Document Editor report filenames and dark controls

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `0a387a0bf300b06cb4bbcfcd71dd0a61f02d7ec6a1b88c15760a0f275c5b82e2` | `b3a63fbefcf05f4678d09d84bbb960bbbc8aaf42` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Document Editor `40b3c11` accepts names such as `Documents/Tide report` and adds `.codidoc` when the filename has no extension. The file controls follow the WebOS palette. The S10+ and Chromium at 820 and 1300 CSS pixels formatted a report, saved it twice, exported a separate PDF, previewed the text and reopened the editable report from My files. Desktop Chromium also reopened an explicit legacy `.doc` file. Six reference checks passed, and a malformed report retained its bytes while opening a separate recovery copy.

Fifty-one asset paths matched over HTTPS. Hosted guest Chromium replayed the report and PDF workflow and verified that the temporary report cleared on reload. On box-webhost, `sudo python3 -I -B /var/backups/webos-document-editor-phone-report-files-0a387a0bf300/deploy-viewer.py rollback` restores viewer `0c76681810b6`. [Document Editor phone evidence](https://github.com/CC-David-CC/document-editor/blob/webos/phone-report-files/docs/webos-qa/PHONE.md)

## PDF Viewer reading contrast

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `0c76681810b69cbde9b20a70cc5359dab9f72d6f5c76189cfc010d60f3c08a3f` | `a735c45d9f1ca71459f32efdd239a0c852d7c811` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

PDF Viewer `67b8304` follows the WebOS palette for the toolbar, reading surface, search and file status. The toolbar, search and status text measured 10.1:1 contrast against their dark backgrounds. The Galaxy S10+, Chromium at 820 and 1300 CSS pixels, and hosted guest Chromium opened the edited PDF using **Files → Open With → PDF Viewer**, zoomed, restored fit width, and found the text added in PdfCraft. The source PDF digest matched before and after reading.

All eight changed assets matched over HTTPS. On box-webhost, `sudo python3 -I -B /var/backups/webos-pdf-viewer-phone-contrast-0c76681810b6/deploy-viewer.py rollback` restores viewer `66dcd85df4ad`. Physical-device tests for multi-page navigation, password entry and picker cancellation remain open. [PDF Viewer phone evidence](https://github.com/CC-David-CC/pdf-viewer/blob/webos/phone-reading-contrast/docs/webos-qa/PHONE.md)

## PdfCraft filenames and status footer

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `66dcd85df4ada4b3a50394167475c474ac29f00bf3e9f4646d0b1ca0d3912ccd` | `e2eb2722bbff20ddce374b7d3a2a12593302804f` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

PdfCraft `c3f655e9` adds `.pdf` to bare save names and removes the margins around the dark file status footer. The Galaxy S10+ and Chromium at 820 and 1300 CSS pixels opened the DeckCraft PDF from My files, zoomed, added text, saved a copy, and reopened it. The exact text appears in each saved PDF. The phone also canceled Save As and confirmed the edit remained. Eleven wrapper checks passed.

Six changed assets matched over HTTPS. Hosted Chromium opened the edited PDF from guest My files. On box-webhost, `sudo python3 -I -B /var/backups/webos-pdfcraft-phone-files-66dcd85df4ad/deploy-viewer.py rollback` restores viewer `1899c82ed7a8`. The native tool search palette still clips at phone width. [PdfCraft phone evidence](https://github.com/CC-David-CC/pdfcraft/blob/webos/phone-pdf-files/docs/webos-qa/PHONE.md)

## NoteCraft resize warning and notebook save

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `1899c82ed7a896a16bdd68786859268e564e2724486a1b17cd51917a1bd3aa0a` | `bb2f2d765aa687a6f178969bce1f64ec4158e48e` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

NoteCraft `4b751a8` keeps deferred resize notifications out of the notebook failure banner. The retained native editor on the S10+ completed the welcome wizard, accepted a page title edit with the Android keyboard, saved a bare name as `.notecraft`, and reopened the editable page from My files. Tablet and desktop Chromium reopened the HTML page and saved copies. An injected error event with an error object still displayed a failure.

All 27 changed asset paths matched over HTTPS. Hosted guest Chromium opened the edited notebook archive from My files. On box-webhost, `sudo python3 -I -B /var/backups/webos-notecraft-resize-status-1899c82ed7a8/deploy-viewer.py rollback` restores viewer `07803e135d2f`. [NoteCraft phone evidence](https://github.com/CC-David-CC/notecraft/blob/webos/phone-resize-status/docs/webos-qa/PHONE.md)

## DeckCraft presentation filenames and save footer

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `07803e135d2f51e17599a671a9af93ae92cd3b64aacf2bbd41d5427961b17118` | `b863136c09ad0a851a216501cd692c0d5e952226` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

DeckCraft `cb717c1d` adds the suggested extension to a bare name and removes the 14-pixel margins above and below the WebOS save footer. The retained native engine and shared host inputs at `8c120b55` reproduced the prior bundle. The S10+ typed a slide title with the Android keyboard, canceled Save As, saved the editable PPTX and reopened it from My files. Reading View displayed the saved slide, the Android document picker imported it, and File → Print saved a one-page PDF copy. Tablet and desktop Chromium passed the editable file cycle. The stored PPTX contained the title at all three widths.

Five changed assets matched over HTTPS. Hosted Chromium replayed the guest Files workflow. On box-webhost, `sudo python3 -I -B /var/backups/webos-deckcraft-phone-presentation-07803e135d2f/deploy-viewer.py rollback` restores viewer `227df9c7785b`. [DeckCraft phone evidence](https://github.com/CC-David-CC/deckcraft/blob/webos/phone-presentation-files/docs/webos-qa/PHONE.md)

## GridCraft workbook filenames and status layout

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `227df9c7785bae5d750ad0349b3cd0f0d9268aba17247b18451a09e0b1d76ee3` | `25e94a7d9feb1ddc32a5320e0e7b8253bce72c50` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

GridCraft `446a7df6` adds `.xlsx` to bare names and removes the light spacing around the document status bar. The assembly rebuilt the WebOS wrapper using the shared host inputs at `8c120b55` that reproduced the preceding bundle byte for byte. It retained the installed native Rust/WASM engine. The Galaxy S10+ and Chromium at 820 and 1300 CSS pixels saved and reopened an editable workbook through My files. All three saved archives had formula `=2+3*4` and result `14` in A1. Twenty-seven adapter checks passed.

All six changed assets matched over HTTPS, and hosted Chromium repeated the temporary Files workflow in a guest session. On box-webhost, `sudo python3 -I -B /var/backups/webos-gridcraft-phone-workbook-227df9c7785b/deploy-viewer.py rollback` restores viewer `8d95a743e8ae`. [GridCraft source and Galaxy S10+ screenshot](https://github.com/CC-David-CC/gridcraft/blob/webos/phone-workbook-files/docs/webos-qa/PHONE.md)

## Ledger compact statements

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `8d95a743e8ae45aa3f9c85265453d96e85e8449c50c4ac7ff83a39bcade6c427` | `d16e285ea170ada1859e8b0b32164fb44a831906` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Ledger `3f3d326` uses transaction cards in narrow windows and a table in wide windows. Export CSV sits beside the Transactions heading. The exact client passed signed-in tests on the Galaxy S10+ and Chromium at 820 and 1300 CSS pixels. The actual CSV contained a 10,000 CC grant and a pending 1 CC hold. Separate sessions verified statement isolation and the operator's exact Treasury supply.

All six changed files matched over HTTPS. Hosted Chromium loaded the exact Ledger module and verified the sign-in requirement. On box-webhost, `sudo python3 -I -B /var/backups/webos-ledger-compact-statements-8d95a743e8ae/deploy-viewer.py rollback` restores viewer `149d4467877c`. GPU charging and scheduled renewals remain paused. The app source and synthetic phone evidence are published at `43de3cced0ad`. The separately published service pin `24a6a6ee2e3d` contains the account transfer pilot. [Ledger Galaxy S10+ screenshots](https://github.com/CC-David-CC/ledger/blob/43de3cced0ada380ff7a545abc12d3e94badbe3c/docs/webos-qa/PHONE.md) · [Ledger service source](https://github.com/CC-David-CC/ledger-service/tree/24a6a6ee2e3d31adf86d78c05b5f5f2af7437e42)

## Calculator session filenames

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `149d4467877cdde78c087a71fcc89446d9d280058e9301b637efce6b60a14cc4` | `ae216c5a18a53cd770be832955732123eb7712b7` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Calculator `e5db161` accepts bare session names and shows the saved path with `.calc.json`. The Galaxy S10+ and desktop Chromium computed `9.5`, traced a parabola at `f(2) = 2` with slope `4`, and reopened the editable session through My files. Both downloaded a session JSON and a graph PNG. Desktop Chromium also rejected invalid JSON without discarding the session, then imported the valid file.

All 20 changed files matched over HTTPS. Hosted Chromium repeated the calculation, graph and My files workflow and confirmed the guest file cleared on reload. The backend process and account issuer retained their identity. On box-webhost, `sudo python3 -I -B /var/backups/webos-calculator-filenames-149d4467877c/deploy-viewer.py rollback` restores viewer `568dc73168cc`. [Calculator source and Galaxy S10+ screenshot](https://github.com/CC-David-CC/calculator/blob/webos/session-filenames/docs/webos-qa/PHONE.md)

## Text Editor appearance and save names

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `568dc73168ccc75487de4acc7a3a31bd1069cc1a814ef18b5d4fb37101d05c6f` | `b1922cb1144af3355c16bf319b41acae60d81af3` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Text `2ead172` uses CodeMirror `04feb7d` to follow the desktop's appearance in the editor, gutter and syntax. New bare save names get `.txt`, and a bare copy of a named file keeps its current extension. The Galaxy S10+ and Chromium at 820 and 1300 CSS pixels passed the signed-in save, undo, redo, copy and reopen workflows with plain text and Python files. Desktop and tablet Chromium also passed Unicode keyboard copy and paste. Fifteen Text unit checks passed.

All six changed assets matched over HTTPS. A guest Chromium replay on ksu.codes passed the temporary file cycle, confirmed the edit and Python copy, and confirmed that temporary files cleared on reload. The backend and account issuer remained the same. On box-webhost, `sudo python3 -I -B /var/backups/webos-text-theme-filenames-568dc73168cc/deploy-viewer.py rollback` restores viewer `6a15db8b719e`. [Text source and phone screenshot](https://github.com/CC-David-CC/text/blob/webos/phone-theme-and-filenames/docs/webos-qa/PHONE.md)

## Python Notebook phone and standard File controls

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `6a15db8b719eae49425585db340d6829a59fdf3cc7bb30eee2f86f22174936f2` | `c38369f8478c33a0fb0ab0968778d081e0c54a65` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Notebook source `25dd759` puts Open, Save and Data files on phones, uses `.ipynb` for bare names, and preserves the standard Jupyter File menu at larger widths. The exact package ran real Pyodide on the S10+, saved an editable notebook, reopened it through My files, imported a CSV and exported a file containing `12`. Chromium repeated the save and reopen flow at 1400 CSS pixels and kept the standard File menu and current filename at 820 CSS pixels. All nine Notebook reference checks passed.

The rollout verified 598 assets over HTTPS and applied the existing Notebook-specific browser policy to the new runtime path. Hosted Chromium opened a guest notebook and ran the real Python example. The backend process and account issuer retained their existing identity. On box-webhost, `sudo python3 -I -B /var/backups/webos-notebook-phone-files-6a15db8b719e/deploy-viewer.py rollback` restores viewer `42da3a24b9fe`. [Notebook source](https://github.com/CC-David-CC/notebook/tree/webos/notebook-phone-files) · [Galaxy S10+ screenshot](https://github.com/CC-David-CC/notebook/blob/webos/qa-phone/docs/qa/PHONE.md)

## WordCraft phone File, Tools and Save As

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `42da3a24b9fe5107d40235aa450338103d6773aa46132bd521c37c17dea4e61b` | `68a316fbde0a8058c34ac560f7eabfe7460f5e4b` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

The `7c4dcedf` WordCraft engine adds a compact File panel and fixes the Tools tap. Save As adds the suggested extension when the entered name has none. The Galaxy S10+ ran Undo, opened and canceled the file picker, saved a DOCX, and reopened the editable document from My files. File opened with the keyboard visible and dismissed. Chromium at 820 and 1300 CSS pixels passed the wide File, Open and Save As flow. The native Backstage suite passed 30 checks and the Node wrapper passed 43.

The rollout verified 221 assets over HTTPS. Hosted Chromium replayed Tools, Undo and File Open and verified that the save footer takes no space when empty. The backend process and account issuer retained their existing identity. On box-webhost, `sudo python3 -I -B /var/backups/webos-wordcraft-phone-file-42da3a24b9fe/deploy-viewer.py rollback` restores viewer `baadc037b6c6`. [WordCraft source](https://github.com/CC-David-CC/wordcraft/tree/webos/compact-tools-touch) · [Galaxy S10+ screenshots](https://github.com/CC-David-CC/wordcraft/blob/webos/qa-phone/docs/webos-qa/PHONE.md)

## WordCraft Android spacing and fallback

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `baadc037b6c63446f14e7a4e79537c82e12d8874d97ede66a4e964d299557eb1` | `08767d2e851dc17ef33a4fc39554e912acf7c1d2` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

WordCraft wrapper source `4124e3f3` removes unused spacing and collapses the save-status area when empty. The renderer from `84522b41` requests a texture dimension supported by the adapter. It opened an editable document in Chromium under a simulated 4,096-pixel WebGL2 limit. Hosted Chromium verified the footer on phone-width and desktop-width views. The owner confirmed the update after reloading on Android. The root page loads the scoped stylesheet alongside the existing LaTeX-enabled bundle.

The rollout verified nine changed files over HTTPS and preserved the backend process and account issuer. The rollback on box-webhost is `sudo python3 -I -B /var/backups/webos-wordcraft-android-baadc037b6c6/deploy-viewer.py rollback`.

## Previous renewal timing rollout

Ledger and Account Management now show **Paused** when scheduled renewals and cleanup are disabled. Both still show the confirmed paid-through date. The rollout used the existing CodiCoin Treasury, account issuer and state. GPU requests and the four-hour renewal timer remain paused.

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `03bb9396ed1bd006be710d32edb2fb46b8f1aea493d8f329daf18e6833f1d28b` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |
| Backend | `ad91cba3b6b4c2e14a63e76fcf2ddbf9d7ae1b67b7338286c362744695586d14` | `ccda1a3f893e2bfd941a89ebe1fc9f05c5ec93da` |

Hosted Chromium verified both status displays, an exact one-time 10,000 CC grant, and a paused GPU submission without a hold or charge. All seven changed hosted assets matched their packaged hashes. Ledger `facf148`, Account Management `cae0991`, and Accounts `dd8ebbf` are included.

The immediate rollback for this paused rollout is `sudo python3 -I -B /var/backups/webos-renewal-timing-03bb9396ed1b/stage-renewal-timing.py rollback` on box-webhost. It restores the prior CodiCoin viewer and backend, keeps the same account and credit databases, and preserves the pause.

## Initial CodiCoin staging

CodiCoin staged on ksu.codes on November 26, 2026 Eastern. Ledger and the Account Management timing view are live. New accounts receive 10,000 CC once. GPU admission is paused and the four-hour timer is disabled. Neither scheduled renewal nor scheduled account cleanup runs during staging.

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `f84568d3724d89480005fea2c0540e6e751458cae94e88b6b31fbea7663eaf93` | `a991bf3ca3d9f8328eae5d311c9c7099f04f1531` |
| Backend | `d10e50c14bd6ea18193becb3d88d47fe3fab980d5a6b6b1e095b5ddc8a19de93` | `a991bf3ca3d9f8328eae5d311c9c7099f04f1531` |

Hosted Chromium verified signup, the 10,000 CC balance, paid-through and cleanup timing, and a second sign-in without another grant. Both GPU quotes show 1 CC and report paused admission. A real hosted submission was refused without a hold or charge. All 89 changed hosted assets matched the packaged hashes. The existing issuer and backend instance ID were preserved. The read-only cleanup preview completed.

To restore the previous viewer while retaining the compatible paused backend and ledger, use `sudo python3 -I -B /var/backups/webos-codicoin-f84568d3724d/stage-codicoin.py rollback-viewer` on box-webhost. The backup directory contains the pre-release database snapshots and a paired Caddy record. Keep the timer disabled until renewal is approved. The [operator steps](test-maintenance/managed-accounts.md#codicoin-renewal-release) describe renewal activation and pausing new charges.

## Release before CodiCoin

The November 25, 2026 viewer release fixes WordCraft's browser Copy Image path and includes site-wide zoom shortcut handling. Fresh WordCraft web preferences start with the Mini Toolbar off.

| Deployment | Release digest | Source assembly |
| --- | --- | --- |
| Viewer | `f15326569efd81b40d829c85cab632ecbd1dbae1ce919fb3c428e3eb6a9ea043` | `3088471fa3c58df0a570564296969cefe857283d` |
| Backend | `13193818d7f70b10e01934b3e2ca4c2efdbdd2ede46bda671c1171cbfd87abcd` | `32abd64fcdf494a62ab874799b753d580b4933c2` |

The public viewer contains 135 launcher entries. Desktop and compact Chromium on ksu.codes verified Files recovery and retry in Document Editor, SheetJS Spreadsheet, Data Explorer and PDF.js. Anonymous and registered workflows preserved the original file bytes. The paired HTTPS cutover retained the account issuer and backend instance. Safari and physical-device checks are open.

Desktop source `81eee38a6d9686e9baa3b3a1c2718efbae2ef9e3` is on `webos/browser-zoom-shortcuts`. WordCraft source `68b4545416e75d5f6c88d1673e01a56ffab8a2e4` is on `webos/browser-copy-image`. Hosted Chromium checked the main Desktop, a nested same-origin frame and WordCraft. Ctrl+Minus still inserts an optional hyphen in WordCraft. A private signed-in Chromium replay restored the saved Mini Toolbar choice after reload in the same browser. Hosted Chromium pasted the Wikimedia flag using the browser's Copy Image menu and from a PNG-only clipboard. Plain and formatted text, Undo and Redo, and editable DOCX save and reopen passed. The viewer cutover verified 7 changed files over HTTPS and retained the active backend process and issuer.

The viewer and backend have independent source assemblies. The backend build uses the exact retained production Accounts and Runtime sources recorded in its manifest. GitHub carries the backend input assembly on `release/ksu-backend-20261125`. The build checkout on `main` includes the password reset validation change and the public source pins below.

## Public source pins for retained Craft inputs

| App | Packaged source | Public build checkout |
| --- | --- | --- |
| figcraft | `2837cfdc32e3f2ec9746e7c047189c7f09f540f6` | `db8862f37ffaaebe51bcdbd1ea042751a2ec1720` |
| lightcraft | `fab135fc4ffb5db1354e95a094b19b4cdaf1f872` | `b3eea00a67affbcb1141ac835be4da46420bb053` |
| vectorcraft | `c54691a43f7ab304f083121064bcbab8b7b33a7b` | `70b4dab5687d8923434240f32a5f1c797f7dee4a` |

FigCraft is tree-identical at both commits. LightCraft and VectorCraft use the same runtime source, with public-source documentation and branding differences. The packaged binaries and exact source are retained with the release.

Use the pinned source and the verified prepared app inputs for incremental builds. The commands in [README.md](../README.md#build-the-core-viewer-from-a-checkout) build the core viewer. The clean-checkout packaging check uses the published WordCraft component build and retains the notices for both transitive math dependencies. A full cold rebuild of all hosted apps remains open.

The immediate viewer rollback restores `9bcdfbee40dbaf3ecae3d75856d6d1c90272611d318313d4842aad097e1a5bce` through `/var/backups/webos-wordcraft-copy-image-f15326569efd` on box-webhost. Run that directory's `deploy-viewer.py rollback` as root. The preceding zoom and preferences release rolls back through `/var/backups/webos-site-zoom-9bcdfbee40db`.

[Live release manifest](https://ksu.codes/viewer-release.json)
