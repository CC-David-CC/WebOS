# Component and launcher matrix

## Cardboard Studio

Sign in and choose **Apps → CAD → Cardboard Studio** to create and reopen private designs. The [workshop guide](../deploy/CARDBOARD.md) covers printing, Illustrator sheets, and the four-app Cardboard desktop. This edition has 185 launchers, including 152 visible to guests.

## GuitarCraft

The [GuitarCraft edition](../deploy/GUITARCRAFT.md) adds the **Audio Tools → GuitarCraft** launcher with temporary guest Files, signed-in project saves and seven signed QCodex functions. It brings the catalog to 184 launchers. Guests see 152 of them.

## Signed-in qcodex launcher

Signed-in users can open **qcodex** under **Programming** next to Terminal (ARM64). The dated observations below describe earlier releases.

Sign in and choose **qcodex**. Read the Files and credit notice, then choose **Open terminal**. Bash opens in `/workspace`, where commands can read, replace or delete files in your WebOS account. While Python and qcodex load, you can run shell commands. Change to your project folder. When qcodex is ready, type `qcodex` for a new conversation or `qcodex resume` to choose a saved one. The assistant can open apps and connect one editor automatically. Choose **×** on the link bar to disconnect the editor. Model calls use WebOS credits. Wait for the saved message before closing.

For assembly, add `--terminal account-home --qcodex-inputs DIRECTORY` to the viewer build. The directory supplies `unkernel.tgz` from the [Terminal (ARM64) runtime lock](terminal-arm64/runtime-lock.json), plus `linux.erofs`, `QCODEX-NOTICES.txt` and `QCODEX-NOTICES-SUPPLEMENT.txt` from the [qcodex runtime lock](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-warm/runtime-lock.json). The [viewer builder](../scripts/build_qcodex.mjs) checks these local inputs and packages the terminal display, runtime and notices. The [guest build guide](https://github.com/CC-David-CC/webos-qcodex/blob/webos/qcodex-warm/guest/GUEST.md) covers image preparation. The regular ARM64 launcher has its own build flag and disk.

## December 13, 2026

**179 launchers on [ksu.codes](https://ksu.codes/)** on December 12, 2026. The signed-in menu showed all 179 and the guest menu showed 151. Turnover is included under Management. The 178 browser packages include one Grid Tools package for both Fabrication Studio and Mesh Editor.

Linux X11 (ARM64) is the active graphical Linux launcher under Programming. The slower [Linux X11](https://github.com/CC-David-CC/linux-x11) launcher is deprecated and disabled on ksu.codes. Both Terminal launchers remain available.

The [base application assembly](https://github.com/CC-David-CC/WebOS/tree/ef8ee768b65e7108ecd40efad9856ac495151a98) selects 231 components across 188 app repositories, nine platform components and 34 other sources. Git submodules select 221 revisions and the source lock selects ten. A launcher can depend on several components.

[Release manifest](https://ksu.codes/viewer-release.json) · [Build](https://ksu.codes/viewer-build.json) · [Desktop profile](https://ksu.codes/viewer-profile.json) · [Bundle registry](https://ksu.codes/assets/desktop/apps.json) · [Machine-readable menu snapshot](launchers.json)

The tables below record visibility in two sessions. A guest may see a launcher and still need to sign in or obtain a role to use a feature. Visibility alone does not establish workflow or broadcast readiness. The launcher table links to the selected app revisions including later overlays. The historical reconciliation tables record the base assembly. The manifest column compares the corresponding component field with the source selection. Historical overlays can carry additional provenance.

## Save and reopen a plan or report

Under **Management → People & Projects**, open [ProjectCraft](https://github.com/CC-David-CC/projectcraft/blob/d09ff92f21bdbdcf33e4f461c3f036faacb97313/WEBOS.md). Choose **New Task**, double-click or double-tap the task name, then type a name and press **Enter**. Choose **Save** at the bottom. Use **Save As** for a second copy.

Under **Management → Records & Reporting**, open [MetricCraft](https://github.com/CC-David-CC/metriccraft/blob/01184010d6f6a78404a36bb4142e61b597206089/WEBOS.md). Choose **Home → Get Data** and select a CSV file. Choose **Table** to inspect the imported rows even when the report page is blank. **File → Save** includes the imported data in the report.

Both editors open directly. Choose **Help** for instructions. After a failed save, keep the window open, check Files and retry. Use **Keep editing** if you close a window by accident. Guest files are temporary.

The [Desktop integration](https://github.com/CC-David-CC/desktop/tree/cbbcc36fe92f4808bd6c2a48408103d617cebe6c/active-system/webos-app-bridges) and both rebuilt browser editors passed the small sample workflows in Chromium 141 on Intel UHD Graphics 620 and SwiftShader. The recovery checks used simulated storage and touch emulation. Physical keyboards on phones, large files and transfers between accounts still need review.

## Record an issue during an assigned visit

Sign in and open [Turnover](https://github.com/CC-David-CC/Turnover/blob/f34889379ea2fc236df3a4103518ae69a6312e7877e17eaff4401b81ad867323/README.md) in Management. Open an assigned visit and choose a room. Add an issue or correct an existing item with **Edit item**. Use **Save item** to keep a change or **Cancel** to leave the original intact. The app asks before discarding edits.

If the list is empty, ask your manager to check the Field Service assignment and unit, then choose **Refresh**. If a photo is queued, keep the same account, device and browser profile and choose **Retry photo** when connected.

The app passed isolated Chromium 141 workflow checks with simulated assignments and storage. The browser used Intel UHD Graphics 620 at widths of 390 and 1366 CSS pixels and SwiftShader at 390, 820 and 1366. Camera capture, real assignments and review by a manager still need verification.

## Check a generation request

Open [GPU Text](https://github.com/CC-David-CC/gpu-text/blob/db1ceec79bbf1fff2b8137fb2523b8e31caa064e/README.md) in System Tools or [Image Studio](https://github.com/CC-David-CC/image-studio/blob/49e847d479edbfa793c79af04a6b6394b031f6bb/README.md) in Graphics. Both launchers are visible to guests and ask you to sign in before opening. In Image Studio you can preview a local image and download a PNG without requesting generation. Check the price before generating. If the server pauses requests, keep your prompt in the open window and choose **Recheck service** to refresh availability.

If a reply is lost, use **Check last request** in the same account and browser tab. This reads the existing job through the [WebOS runtime](https://github.com/CC-David-CC/runtime/blob/9226c283a74fc5f3182cfcaf164640ff93d014c8/README.md). It cannot submit a new generation request. If no job is found, check Ledger before deciding whether to generate again.

The interface passed synthetic Chromium 141 workflows on Intel UHD Graphics 620 at 390 and 1366 CSS pixels and on SwiftShader at 390, 820 and 1366. The tests used simulated replies. The browser’s graphics adapter controls local display. Generation also needs a worker and billing on the server. Real paid generation remains unverified.

## Save a room, client, job or property

Finish the open form before saving the whole project. If the desktop warns you about an unfinished entry, choose **Cancel** to return to your work. Apply the entry in the app, then use **Save** in the top project toolbar. After an unsuccessful save, keep the project open and retry. A page refresh can still lose fields that have not been applied.

| App | First task | Check after saving and reopening |
|---|---|---|
| [Childcare](https://github.com/CC-David-CC/childcare/blob/b591ee34e363a43ded8159de4ddf47803e4d7a76/WEBOS.md) | Create a room and change its age range in Room settings. | Verify the ages on the room card and open Today. |
| [Field Service](https://github.com/CC-David-CC/field-service/blob/dd17df432bbb0aab6ca5ea2ca6a1e1ff42a2539e/WEBOS.md) | Add a company as a client, then edit its internal notes. | Find the company by part of its name and read the revised notes. |
| [Hiring](https://github.com/CC-David-CC/hiring/blob/63fcf751c16191a63b04059a573f876528d387f3/WEBOS.md) | Start a draft job and change its location. | Filter Reports by the draft job and return to Pipeline. |
| [Property Management](https://github.com/CC-David-CC/property-management/blob/1a4903916b46f1993c3c6d584d383994093e4947/WEBOS.md) | Create a property and update the description. | Search by part of the street name and check your change. |

The form’s own Cancel button can discard work immediately in Childcare and Hiring. A warning about an unfinished form can stay visible after you cancel. No form fields are backed up until you apply the entry and save the project.

The four guides cover Chromium 141 with simulated storage on Intel UHD Graphics 620 at widths of 390 and 1366 CSS pixels and on SwiftShader at 390, 820 and 1366. A fifth check verified Workspace Wiki editing and reopening with its existing code. Touch was emulated. Live edits, screen readers and physical devices still need testing. Only the WebOS storage helper changed in the four packages.

## Keep a form edit when switching projects

If a form is still open when you close an editor, choose **Cancel** in the WebOS warning to return to the form. Apply your change in the app, then choose **Save** in the top row to save the project. Cancelling just the current form keeps earlier applied changes. The warning cannot recover a draft after a crash.

| Signed-in editor | First task | Check after reopening |
| --- | --- | --- |
| [Accounting](https://github.com/CC-David-CC/accounting/blob/0be46a26cd26ecbe9ae913bac2534f6f1cb9823a/WEBOS.md) | Add a service in **Products & services**. Edit the SKU. | Find the updated SKU. Both buttons in a discard confirmation should be visible above the drawer and any recent save notice. |
| [Invoicing](https://github.com/CC-David-CC/invoicing/blob/8929df4b1b6ca2604e54bf56b2f6e05b62fa93e9/WEBOS.md) | Add a reusable item under **Saved items**. | Check the revised rate and unit. Search appears at eight items. |
| [Contracts](https://github.com/CC-David-CC/contracts/blob/84d96632f6f876d06a305d0473fab2a0ac752b5d/WEBOS.md) | Add an unsigned draft and correct its dates. | Select **Drafts** and verify the edited notes. |
| [Point of Sale](https://github.com/CC-David-CC/point-of-sale/blob/f60cee40c7750f1af3d09dc57f2ed4e7d004b9a8/WEBOS.md) | Add an untracked product, then change its price. | Find the product by SKU and check its price. |
| [Cap Table](https://github.com/CC-David-CC/cap-table/blob/c990bd64b213a8fe6e55026742e5bbfc579bf80f/WEBOS.md) | Add a stakeholder as an advisor and correct the email address. | Open the profile and confirm the new address and role. |

These five paths were exercised in Chromium 141 with synthetic entries and simulated storage, including a save failure and retry. Intel UHD Graphics 620 covered 390 and 1366 CSS pixels. SwiftShader covered 390, 820 and 1366. No payments, stock movements, signatures, shares or outbound messages were involved. Real transactions, physical touch devices and screen readers remain unverified here. The app guides link to the reviewed instructions. Only Accounting needed a new native build. The other four apps keep their prior source revisions and use the revised WebOS storage helper.

## Finding project tools on a phone

Use **New**, **Open** or **Save** in the top row. Choose **More** beside **Save** to import a project, open one from My files, save a copy or download it. Scroll inside the expanded tools to find app-specific actions. With focus in the toolbar, **Escape** folds the extra rows. Cancelling the project picker returns keyboard focus to **Open** if you stayed in the same editor and left focus in the picker.

The compact row appears in narrow windows and on smaller touch displays. The desktop layout keeps its existing controls. These signed-in editors use the row.

| Work | Editors |
| --- | --- |
| Finance and sales | Accounting, Cap Table, Expenses, Invoicing, Point of Sale |
| Operations | Asset Register, Contracts, Field Service, Legal Case Management, Property Management |
| People and schedules | Childcare, Hiring, Shifts, Time Tracking |
| Customers and collaboration | CRM, Help Desk, Surveys, Workspace Wiki |

In isolated Chromium 141 tests, all 18 editors opened and cancelled the empty project picker on Intel UHD Graphics 620 at 390 and 1366 CSS pixels and on SwiftShader at 390, 820 and 1366. The 390-pixel layout kept the first row 52 pixels tall with 44-pixel touch targets. These checks cover the project controls with simulated access. Each editor still needs its own review of data entry, saving and reopening. Physical touch devices and screen readers remain unverified.

## Finishing a ticket or cancelling an equipment edit

Open [Help Desk](https://github.com/CC-David-CC/help-desk/blob/48d7d6bf52ea28a47f30a0404762dcec2f4984d1/WEBOS.md) after signing in with access. **New ticket** starts in Conversation. If the requester is missing, submitting opens Details and focuses the customer search. A missing subject or description returns you to Conversation. Submit before saving the desk. Unsubmitted notes can still live only in the current tab.

In [Asset Register](https://github.com/CC-David-CC/asset-register/blob/f33c2b68246148841b875c10547436cd1421a365/WEBOS.md), **Cancel** drops an unfinished equipment or site edit. Cancelling the only edit clears the discard warning. If you already applied another change, save the register before closing.

The isolated review compared both versions of these apps, Inventory, CRM, Shifts and Time Tracking. Chromium 141 used Intel UHD Graphics 620 at widths of 390 and 1366 CSS pixels and SwiftShader at 390, 820 and 1366. All six workflows exercised save recovery and reopening. Narrow layouts used touch emulation. Small targets, individual role coverage and physical devices remain open. Inventory also exercised its read-only transfer search on empty synthetic records. No operational transfer was performed.

## Creating and checking a survey

Signed-in users with access can open **Surveys** under **Management → Records & Reporting**. Title the survey, add a **Short answer** question and turn on **Required**. Choose **Preview** to test the question without collecting answers. Use **Record response** to enter a real answer. Choose **Save** to keep the questionnaire and its responses together. Finish or close any open dialog before switching projects.

The [Surveys update](https://github.com/CC-David-CC/surveys/tree/371ccb8a63d160447f5f1478c74d3de7b3f72226) restores **New**, keeps preview settings separate and protects unfinished responses when you change surveys. Check the submission label and redirect in older designs that were saved after previewing.

In isolated Chromium checks, a person and the app's response command each entered a valid answer. Both answers were still present after saving and reopening. These tests used Intel UHD Graphics 620 and SwiftShader with simulated project storage. Some controls remain small on phones. Live response collection, sharing and physical phone use still need separate verification.

## Saving and recovering an edited project

**Unsaved changes** appears below the editor after you apply a change to the project. Choose **Save** in the toolbar. The indicator clears when the saved revision includes all your changes. If you edit again, the earlier save confirmation disappears. Finish any open form first. The indicator tracks edits accepted by the project and cannot protect text you are still typing into a form.

If a receipt is unavailable, replace or reattach it and try **Save** again. If someone else saved a newer revision, choose **Save as** to keep your edits separately. Use **Open** to check the two copies.

In isolated Chromium tests on Intel UHD Graphics 620 and SwiftShader, Expenses recovered a missing attachment and reopened two conflicting edits independently. Fleet and Legal Case Management retained their project search, retry and cancellation behavior. These tests used a simulated project store. The other 18 signed editors share the host change and still need their own workflow checks.

## Expenses manual entry

Choose **Manual entry**, check the currency and enter the merchant and amount. Correct any highlighted value before adding the expense. Use **Save** in the app toolbar to keep the whole project. **Open** lets you check the saved revision. The [Expenses review](https://github.com/CC-David-CC/expenses/tree/1faf249e3fcdeba91c60244d46dcb1d0a5770191) covers the distinction between adding an entry and saving a book.

The editor now rejects malformed manual amounts and tax, including pasted currency labels that disagree with the selected currency. Isolated Chromium checks passed on Intel UHD Graphics 620 and SwiftShader at phone and desktop sizes. An unfinished form can still be dismissed by accident. Some controls are small, and the close button can extend past the right edge on phones. Imported statement parsing and reimbursement behavior are unchanged.

## Opening a saved project

Choose **Open** in the app toolbar, then type part of a title or visible reference in **Filter loaded projects**. Check the revision and size when names repeat. If two short references match, the picker shows both full references. **Load more** keeps your filter and searches the next page too.

Press **Enter** in the filter to focus the first match. Use the arrow keys to review nearby choices and press **Enter** on a choice to open it. **Escape** in a filled filter clears it. **Cancel** leaves the current project alone.

The desktop and phone use different text sizes. The picker keeps at least 14 px for controls and respects larger settings. The initial release was rolled back after a live desktop check found 13.33 px text on Cancel. This revision includes the fix and a test for the smaller desktop setting.

This change applies to 21 signed-in project pickers. The [regression tests](../tests/project-picker.test.mjs) cover duplicate names, paging, retries, cancellation, pending reads, unsaved work and session expiry. Run them with `node --test tests/project-picker.test.mjs` from the repository root.

In isolated Chromium sessions, Fleet, Legal Case Management and Expenses opened the selected project with Intel UHD Graphics 620 and SwiftShader at phone and desktop sizes. The other 18 packages have a build comparison only for this change. The Expenses trial also exposed incorrect handling of mistyped amounts and a save notice that can appear before the project is saved. The later manual entry update addresses both issues in the form. A separate host message can still show the previous save. No payments or live account changes were part of these rehearsals.

## Fleet search

In **Management → Assets & Inventory → Fleet**, use **Search** or
**Ctrl+K**. Search for **Vehicles**, then press **Enter** or select the
result to open the vehicle list. A partial name also finds matching
records in the active depot. **Escape** leaves the current page in place.

The earlier editor reused the first depot’s search index after a switch.
Search now uses the active store, including after a different project
opens. The [Fleet regression tests](https://github.com/CC-David-CC/fleet/blob/45b637ec519b72f11d9df045e500d18ff15e7d3b/tests/search-jumps.test.js)
cover switching stores, driver permissions, empty results and keyboard
selection. The WebOS inventory and transport controls are unchanged.

## Legal and Fleet agency desks

Enrolled users can open **Management → Client Services → Legal Case
Management** and choose **Custody orders**. In **Management → Assets &
Inventory → Fleet**, choose **Person transport** from the toolbar or
**Fleet tools**. Each desk has separate assignment requirements.

Choose **Try again** after a list error or **Check again** after a new
assignment. The picker stays on the requested agency until its records
arrive. Changing agencies clears earlier results. If a save succeeds
and refreshing the records fails, use **Refresh** to read the latest
state without submitting the change again.

On December 13 the two packaged editors ran with fictional projects
and desk replies on Intel UHD 620 and SwiftShader in Chromium 141.
The controls in both dialogs measured at least 44 CSS pixels high.
A comparison with the previous builds reproduced missed retries and
a mismatch between the selected agency and the records shown.
Real assignments and durable staff changes still need separate tests.

The shared implementation is in `assembly/viewer/agency-desk.mjs`.
Run `node --test tests/agency-desk.test.mjs` for recovery and
confirmation checks. The package overlay preserves the native editors
and Team projects. Each application keeps its own source revision.

## Public Safety desk access

In **Apps → Public Safety**, Police Dispatch, Police Records, Custody
Management and Vehicle Registry now offer **Account options** and the
**Public Safety Portal** to guests. Only an assigned account can open
a named staff desk. **Retry** recovers from a failed lookup. **Check
again** refreshes a successful lookup that returned no assignments.
Police Records also protects unsaved notes when changing the search
or refreshing a report.

The four packages passed desktop access and recovery checks on Chromium
141 with Intel UHD 620 and SwiftShader, including 390-pixel layouts.
Each component README lists the exact coverage. Case search and changes
between jurisdictions used fictional records and simulated services.
Multi-user staff work, durable changes and agent commands remain open.

## Records import checks

In **Management → Records & Reporting → Records**, choose **Import**.
Review a CSV or TSV and confirm the table and field mapping. An empty file
reports the problem. Cancel leaves the table unchanged. Close the preview
before transferring files. Use **Save as** to keep edited rows separately
if a newer revision blocks saving. **More** reveals team, business and
backup actions in narrow windows.

The [Records editor and compatibility notes](https://github.com/CC-David-CC/records/blob/b685d4cce558152c7449db9bb8e5c04089965d88/README.md)
cover five packaged editor rehearsals on December 13. Chromium 141 with
Intel UHD 620 and SwiftShader passed import, edit, save, reopen, append
and conflict recovery using simulated project storage. Desktop prompts
and touch were simulated. Live persistence and physical phones remain open.

Run `node --test tests/records-import.test.mjs` for the host checks.
The Records package applies the reviewed import changes to its previously
shipped host. The release manifest records the shared source and the
distinct file hash for each consuming package in `recordsImport`.

## Team projects access checks

Open a saved project and choose **Team projects → Manage access**. Check the
business name and full reference before changing permissions. When a business
switch fails, the previous worker and project actions disappear. Use
**Refresh team projects** to load current permissions. If a change succeeded
before a refresh failed, check the new list before trying again.

On December 13, 2026 we tested this dialog separately in all 15 packages.
The same simulated roles and saved project were used in Accounting, Asset
Register, Childcare, CRM, Expenses, Fleet, Help Desk, Inventory, Invoicing,
Legal Case Management, Point of Sale, Records, Surveys, Time Tracking and
Workspace Wiki. The original controls could reuse a worker after an
interrupted switch. The corrected controls rejected stale actions, kept
the removal confirmation tied to one business and refreshed without
repeating a grant. The selected business reference and touch controls
fit the narrow layout.

All 75 dialog rehearsals passed in Chromium 141. Intel UHD 620 was tested
at 390 and 1366 CSS pixels and SwiftShader at 390, 820 and 1366. Touch was
emulated. The test used the packaged module with simulated membership and
authorization responses. The primary editors, real sharing, physical phones,
screen readers and worker lookup still need separate checks. Run
`node --test tests/team-projects.test.mjs` for the shared controls.

## Launchers by menu category

### 3D (3)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Robot Workbench | `robot-workbench` | Shown | [apps/robot-workbench](https://github.com/CC-David-CC/robot-workbench/tree/e2716bc3f64cbbd4dcae590fc6ee1f76ad45abb0) | Matches |
| Scene Viewer | `scene-viewer` | Shown | [apps/scene-viewer](https://github.com/CC-David-CC/scene-viewer/tree/1a19f39458ad7ca0c7f0d282945d2458c88608a6587fd163559afc7ef1dafdc9) | Matches |
| Splat Studio | `splat-studio` | Shown | [apps/splat-studio](https://github.com/CC-David-CC/splat-studio/tree/7622eb659b9176031f797ea150960e309322ef68aab907c661bb6f5d31864057) | Matches |

### 3D Printing (5)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| CAD Modeler (JSketcher inspired) | `jsketcher` | Shown | [apps/acad](https://github.com/CC-David-CC/acad/tree/71ee2f30d6e13496b90e9e2affda413ca381b0fb) | Matches |
| Fabrication Studio (Kiri:Moto) | `kiri-moto` | Shown | [apps/grid-tools](https://github.com/CC-David-CC/grid-tools/tree/af09e8e210a32540b3e51521a44ec48d482cca1a) | Matches |
| G-code Viewer (G-code Preview) | `gcode-preview` | Shown | [apps/gcode-preview](https://github.com/CC-David-CC/gcode-preview/tree/eaccff83f30da5ec2497a18249d39bf023dd8e8e) | Matches |
| Mesh Editor (Mesh:Tool) | `mesh-tool` | Shown | [apps/grid-tools](https://github.com/CC-David-CC/grid-tools/tree/af09e8e210a32540b3e51521a44ec48d482cca1a) | Matches |
| Primitive 3D Modeler (Replicad) | `replicad` | Shown | [apps/replicad](https://github.com/CC-David-CC/replicad/tree/ac2f0290fe0870cf479dc1d8208dd6b62353eb4a) | Matches |

### Animation & Video (5)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Align | `align` | Shown | [apps/align](https://github.com/CC-David-CC/align/tree/24bf4ace3bc690261bff0d89a37ee9408d602764) | Matches |
| AniCraft | `anicraft` | Shown | [apps/anicraft](https://github.com/CC-David-CC/anicraft/tree/6a1dc3de126f1f341995d253c6d403cbeb308a0c) | Matches |
| EffectCraft | `effectcraft` | Shown | [apps/effectcraft](https://github.com/CC-David-CC/effectcraft/tree/00f07c7ab95545598eed34d895f44fe617bb5d9d) | Matches |
| FilmCraft | `filmcraft` | Shown | [apps/filmcraft](https://github.com/CC-David-CC/filmcraft/tree/d126cd9704879adf46a39a17f4b2ba41e25bf1ae) | Matches |
| Picasso Suite | `picasso-suite` | Shown | [apps/picasso-suite](https://github.com/CC-David-CC/Picasso-Suite/tree/57362a8ee5df59aef2ef91aea42eb7bc5727b743) | Matches |

### Audio Tools (13)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Audio Editor (AudioMass) | `audio-editor` | Shown | [apps/audio-editor](https://github.com/CC-David-CC/audio-editor/tree/e0eb35acbc35f3a150289638491e207a06afbe04) | Matches |
| CuePool | `cuepool` | Shown | [apps/cuepool](https://github.com/CC-David-CC/cuePool/tree/9aedf027b73a15a83e6309762dcfd1efce2bf90a) | Matches |
| FreeDAWm | `freedawm` | Shown | [apps/freedawm](https://github.com/CC-David-CC/FreeDAWm-upstream/tree/620824baf16ad143a60bf70513f21caf1fa1d6eb) | Matches |
| Honeydew | `honeydew` | Shown | [apps/honeydew](https://github.com/CC-David-CC/honeydew/tree/8ca302f644457ca909574384340f05bca9b32603) | Matches |
| Lemon Studio | `lemon-studio` | Shown | [apps/lemon-studio](https://github.com/CC-David-CC/Lemon-Studio/tree/53d734362494414e38756b50e8a0c139fb04d38a) | Matches |
| MixStudio | `mixstudio` | Shown | [apps/mixstudio](https://github.com/CC-David-CC/MixStudio/tree/e2b2cb7a4924de41b7b6f526770fe16821ca6feb) | Matches |
| Narrator | `narrator` | Shown | [apps/narrator](https://github.com/CC-David-CC/webos-narrator/tree/6d35e7adf773d654a9281a44d2b141259f39ed4e) | Matches |
| GuitarCraft | `guitarcraft` | Shown | [apps/guitarcraft](https://github.com/CC-David-CC/GuitarCraft/tree/06cb97e49c80744351ec9e8576a99abfe8e1c71f) | WebAssembly score editor with Files and browser QCodex |
| OxiGuitar | `oxiguitar` | Shown | [apps/oxiguitar](https://github.com/CC-David-CC/oxiguitar/tree/4ee1dbeeedbae58f72d7ba7684abb8d5bbe0a616) | Matches |
| Pro Wave | `pro-wave` | Shown | [apps/pro-wave](https://github.com/CC-David-CC/Pro-Wave/tree/49bac4be9d55325bb4fed62a0e743f634e54fb0a) | Matches |
| Retake | `retake` | Shown | [apps/retake](https://github.com/CC-David-CC/altered-audio-editor/tree/10cc7ec471b1a99cfaea3590cf16afdad7685c21) | Matches |
| SoundCraft | `soundcraft` | Shown | [apps/soundcraft](https://github.com/CC-David-CC/soundcraft/tree/88d8f094ed037b13d4b4d7d3b80768023dc40419) | Matches |
| Suhina | `suhina` | Shown | [apps/suhina](https://github.com/CC-David-CC/suhina-daw/tree/9aa407a2f3a09bc17d152974c4ac54138d7c617e) | Matches |
| Transit | `transit` | Shown | [apps/transit](https://github.com/CC-David-CC/transit/tree/221a227533a4501117b12446167777751dc4db58) | Matches |

### CAD (6)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| CADCraft | `cadcraft` | Shown | [apps/cadcraft](https://github.com/CC-David-CC/cadcraft/tree/cec28429999a1dd6ef60b9844382626eca143cef) | Matches |
| ChiralCraft | `chiralcraft` | Shown | [apps/chiralcraft](https://github.com/CC-David-CC/chiralcraft/tree/347db2231a78489fdf0869eb60d34b72390b6d01) | Matches |
| FieldCraft | `fieldcraft` | Shown | [apps/fieldcraft](https://github.com/CC-David-CC/fieldcraft/tree/ce934357ef0537e397021e3d31e7cbf115a51ed9) | Matches |
| OpenCADStudio | `opencadstudio` | Shown | [apps/opencadstudio](https://github.com/CC-David-CC/OpenCADStudio/tree/eed6c826dcc4ff29720ed75ac921176507eaeae1) | Matches |
| SketchCraft | `sketchcraft` | Shown | [apps/sketchcraft](https://github.com/CC-David-CC/sketchcraft/tree/05700c916606d0f13a6cab3c04155b76eac7064e) | Matches |
| SolidCraft | `solidcraft` | Shown | [apps/solidcraft](https://github.com/CC-David-CC/solidcraft/tree/3d0584e96cef56ba127ed9eb05cc7e44916d414e) | Matches |

### Crafts (4)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Embroidery Studio (StitchFoundry) | `embroidery-studio` | Shown | [apps/embroidery-studio](https://github.com/CC-David-CC/embroidery-studio/tree/d09260c0c682d6c6997d47d022384d4034548bc9) | Matches |
| FashionCraft | `fashioncraft` | Shown | [apps/fashioncraft](https://github.com/CC-David-CC/fashioncraft/tree/5c61c75c408f52be8bb2f491f1729dd0e6c77258) | Matches |
| Sewing Pattern Drafter | `sewing-pattern-drafter` | Shown | [apps/gusset-pattern-drafter](https://github.com/CC-David-CC/gusset-pattern-drafter/tree/c0b0b94abbc2572d181953d08244b406b105dd0e) | Matches |
| Stitch Converter (tsembroidery) | `stitch-converter` | Shown | [apps/stitch-converter](https://github.com/CC-David-CC/stitch-converter/tree/6deeba9565d59a8cfdce35ff6b00c05550a10594) | Matches |

### Diagramming (5)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| DiaCraft | `diacraft` | Shown | [apps/diacraft](https://github.com/CC-David-CC/diacraft/tree/964f8be7e34a65c37b757a3d3622f50d9f0868a9) | Matches |
| Diagram Editor (diagrams.net) | `diagrams-net` | Shown | [apps/diagrams-net](https://github.com/CC-David-CC/diagrams-net/tree/40536f4047f6ce16494daf4a67ea752b85c9e7ba) | Matches |
| Image Editor (Filerobot) | `image-editor` | Shown | [apps/image-editor](https://github.com/CC-David-CC/image-editor/tree/f9230d3678cad90689f104a748aa24b786e61f7d) | Matches |
| Sketch Board (Excalidraw) | `excalidraw` | Shown | [apps/excalidraw](https://github.com/CC-David-CC/excalidraw/tree/107b7b0038c47efe76df3d27b71aecdfbf67e9b7) | Matches |
| Vector Editor (SVG-Edit) | `svg-editor` | Shown | [apps/svg-editor](https://github.com/CC-David-CC/svg-editor/tree/87e867972b31d617f8e11fc5fdfb21c045d04935) | Matches |

### Education (1)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Classes | `moodle` | Hidden | [apps/moodle](https://github.com/CC-David-CC/moodle/tree/85358636fa218d4d3822505b30f117d805475224) | Matches |

### Electronics (11)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Analog Workbench | `analog-workbench` | Shown | [apps/betterspice](https://github.com/CC-David-CC/BetterSPICE/tree/65faca9872f28773e94da023aff77851d1f6ed78) | Matches |
| Arduino Simulator (AVR8js) | `arduino-simulator` | Shown | [apps/arduino-simulator](https://github.com/CC-David-CC/arduino-simulator/tree/a8d5f92b46e989e2ae52dac2f7b8902fb5093c3c) | Matches |
| Circuit Lab | `circuit-lab` | Shown | [apps/circuit-lab](https://github.com/CC-David-CC/circuit-lab/tree/1a1671bc2795bcab627d5420bf5dbbf326501254) | Matches |
| Circuit Simulator (CircuitJS) | `circuitjs` | Shown | [apps/circuitjs](https://github.com/CC-David-CC/circuitjs/tree/357845ec9db6d1682fc2ca7afe8dbf8482be3ab5) | Matches |
| Digital Logic Simulator (DigitalJS) | `digital-logic` | Shown | [apps/digital-logic](https://github.com/CC-David-CC/digital-logic/tree/ee5340f81bff7dd4895ed0664273bdf78f17842d) | Matches |
| Electronics Design (designElectronics) | `electronics-design` | Shown | [apps/electronics-design](https://github.com/CC-David-CC/electronics-design/tree/1240d817db549235df279814ba81b5fac94af058) | Matches |
| ESP32 Firmware Lab | `esp32sim` | Shown | [apps/esp32sim](https://github.com/CC-David-CC/esp32sim/tree/48e5a41b779c8666fd2f47165c7e61053279f4d6) | Matches |
| HDL Workbench | `hdl-workbench` | Shown | [apps/hdl-workbench](https://github.com/CC-David-CC/verisim/tree/8748c81bfb2f679c8dd08ea8267e42b37f5397f8) | Matches |
| PCBCraft | `pcbcraft` | Shown | [apps/pcbcraft](https://github.com/CC-David-CC/pcbcraft/tree/87ca7acae9d43d9272bfe8f157a0d8aa6782296b) | Matches |
| Pico Simulator (RP2040js) | `pico-simulator` | Shown | [apps/pico-simulator](https://github.com/CC-David-CC/pico-simulator/tree/cc83d67b755f95e2886460ba7ac3f2c31ee7d0a7) | Matches |
| Virtual FPGA Board | `softfpga` | Shown | [apps/softfpga](https://github.com/CC-David-CC/softfpga/tree/e96347a3f6338468abe773632111d6d7903bf251) | Matches |

### Games (35)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Arcade games → Chess Study (preview) | `chess-study` | Shown | [apps/chess-study](https://github.com/CC-David-CC/chess-study/tree/6de033ec21aa9a9c4ee0aaf1349f8c01d6eb6526) | Matches |
| Arcade games → Falling Blocks (preview) | `falling-blocks` | Shown | [apps/falling-blocks](https://github.com/CC-David-CC/falling-blocks/tree/7d5446b82c607c46e84ef2ddf4df03caf0836e74) | Matches |
| Arcade games → Garden Defense (preview) | `garden-defense` | Shown | [apps/garden-defense](https://github.com/CC-David-CC/garden-defense/tree/81969906dd731c1d23b0f515440e6816ae838e29) | Matches |
| Arcade games → Lantern Leap (preview) | `lantern-leap` | Shown | [apps/lantern-leap](https://github.com/CC-David-CC/lantern-leap/tree/f40eb80b910af2d4eeb456164762d413bca632e9) | Matches |
| Arcade games → Pocket Rally (preview) | `pocket-rally` | Shown | [apps/pocket-rally](https://github.com/CC-David-CC/pocket-rally/tree/1c45238deac00386df16819438e18cde9735b88f) | Matches |
| Arcade games → Sky Courier (preview) | `sky-courier` | Shown | [apps/sky-courier](https://github.com/CC-David-CC/sky-courier/tree/5612cfd20310f4950f48b400ed64ac6a89cb11b7) | Matches |
| Arcade games → Snake Garden (preview) | `snake-garden` | Shown | [apps/snake-garden](https://github.com/CC-David-CC/snake-garden/tree/9c8a57b0208f682361759801c67c9bd5b7666f79) | Matches |
| Arcade games → Solitaire (preview) | `solitaire` | Shown | [apps/solitaire](https://github.com/CC-David-CC/solitaire/tree/fdd6c008f6b3e17e01688421603168efbd6f17c0) | Matches |
| Interactive games → Expression Puppet (preview) | `expression-puppet` | Shown | [apps/expression-puppet](https://github.com/CC-David-CC/expression-puppet/tree/9b42fa4cde8c315bc53f6c22e0d612bd9d99db18) | Matches |
| Interactive games → Memory Garden (preview) | `memory-garden` | Shown | [apps/memory-garden](https://github.com/CC-David-CC/memory-garden/tree/3e44eb02768f22bd1b9b309408abd70c169fa7f7) | Matches |
| Interactive games → Owl Companion (preview) | `owl-companion` | Shown | [apps/owl-companion](https://github.com/CC-David-CC/owl-companion/tree/b24e1743d16e9c0f9927a009dd3b0b86aa742857) | Matches |
| Interactive games → Reactive Control Desk (preview) | `reactive-control-desk` | Shown | [apps/reactive-control-desk](https://github.com/CC-David-CC/reactive-control-desk/tree/9f3561bb23dbb42278c3dbbb5850ed28259c8325) | Matches |
| Interactive games → Rhythm Garden (preview) | `rhythm-garden` | Shown | [apps/rhythm-garden](https://github.com/CC-David-CC/rhythm-garden/tree/eaaf7bef069969cf703d9302bc57a24b160b1c25) | Matches |
| Interactive games → Story Cards (preview) | `story-cards` | Shown | [apps/story-cards](https://github.com/CC-David-CC/story-cards/tree/e7fae3146a1bf95a380533306cfd5c183a1e474f) | Matches |
| Learning & Strategy → Fraction Farm | `fraction-farm` | Shown | [apps/fraction-farm](https://github.com/CC-David-CC/fraction-farm/tree/5558c9adcdbc8eb3ce2cd67669a9bb3859610a6a) | Matches |
| Learning & Strategy → Market Math | `market-math` | Shown | [apps/market-math](https://github.com/CC-David-CC/market-math/tree/2c2e56476c604c99f546e9c8f264fe42fd879882) | Matches |
| Learning & Strategy → Math Path | `math-path` | Shown | [apps/math-path](https://github.com/CC-David-CC/math-path/tree/bae89640abef45d0a7d65d704d754ed9d40e1a68) | Matches |
| Learning & Strategy → Pocket Conquest | `pocket-conquest` | Shown | [apps/pocket-conquest](https://github.com/CC-David-CC/pocket-conquest/tree/823a51dbe62121f39c2af2f09cb052acb3b85abd) | Matches |
| Learning & Strategy → Rule Detective | `rule-detective` | Shown | [apps/rule-detective](https://github.com/CC-David-CC/rule-detective/tree/0a6c3dde341e48e7c9e82116d86d810d96c8dac9) | Matches |
| Learning & Strategy → Tile Islands | `tile-islands` | Shown | [apps/tile-islands](https://github.com/CC-David-CC/tile-islands/tree/c297890852dfcd77b412d6a8e92549d1ae3a4592) | Matches |
| Learning & Strategy → Word Weaver | `word-weaver` | Shown | [apps/word-weaver](https://github.com/CC-David-CC/word-weaver/tree/c3fc00c1e8eec75a7ab0ca20a172b806e70caf8d) | Matches |
| Physics games (XR planned) → Gravity Pinball (preview) | `gravity-pinball` | Shown | [apps/gravity-pinball](https://github.com/CC-David-CC/gravity-pinball/tree/2120206d67fd73e306118201ed4dc555d22bf117) | Matches |
| Physics games (XR planned) → Kinetic Relay (preview) | `kinetic-relay` | Shown | [apps/kinetic-relay](https://github.com/CC-David-CC/kinetic-relay/tree/dfa58d3032fcc7332b861da9d05f263990c883e0) | Matches |
| Physics games (XR planned) → Marble Works (preview) | `marble-works` | Shown | [apps/marble-works](https://github.com/CC-David-CC/marble-works/tree/ecba334c74e55b8f7440a73232666be2d091ee22) | Matches |
| Physics games (XR planned) → Physics Playground (preview) | `physics-playground` | Shown | [apps/physics-playground](https://github.com/CC-David-CC/physics-playground/tree/286858922b296dc9f704d8bc039ce9d52081d9ed) | Matches |
| Physics games (XR planned) → Sling Targets (preview) | `sling-targets` | Shown | [apps/sling-targets](https://github.com/CC-David-CC/sling-targets/tree/4f576d2bc1f0ed71d7515ea04da6be0662758306) | Matches |
| Physics games (XR planned) → Stack & Balance (preview) | `stack-balance` | Shown | [apps/stack-balance](https://github.com/CC-David-CC/stack-balance/tree/75849862dcc4cbd06e7f56250b2d0c4d9b74af16) | Matches |
| Physics games (XR planned) → Tabletop Bot Arena (preview) | `tabletop-bot-arena` | Shown | [apps/tabletop-bot-arena](https://github.com/CC-David-CC/tabletop-bot-arena/tree/87807ed19e3aea3f33146b2e1d57f4a1e4206e39) | Matches |
| World games (XR planned) → Clockwork Quest (preview) | `clockwork-quest` | Shown | [apps/clockwork-quest](https://github.com/CC-David-CC/clockwork-quest/tree/6ecb1a4e6a4df03ee3edd40b168dc5da371a9825) | Matches |
| World games (XR planned) → Clockwork Room (preview) | `clockwork-room` | Shown | [apps/clockwork-room](https://github.com/CC-David-CC/clockwork-room/tree/73c29d3f5477e563b22d6ef5469077322ddc4b53) | Matches |
| World games (XR planned) → Crystal Defense (preview) | `crystal-defense` | Shown | [apps/crystal-defense](https://github.com/CC-David-CC/crystal-defense/tree/03d6d2eb9fc9a7905d47688a5b382d9a2e414cc1) | Matches |
| World games (XR planned) → Drone Circuit (preview) | `drone-circuit` | Shown | [apps/drone-circuit](https://github.com/CC-David-CC/drone-circuit/tree/653f3e3fab933313e7fe0ef0bd3cee4da972dc1a) | Matches |
| World games (XR planned) → Orbital Courier (preview) | `orbital-courier` | Shown | [apps/orbital-courier](https://github.com/CC-David-CC/orbital-courier/tree/1f0ea71f0606b2221f5969b77af9759914d631e6) | Matches |
| World games (XR planned) → Pocket Golf (preview) | `pocket-golf` | Shown | [apps/pocket-golf](https://github.com/CC-David-CC/pocket-golf/tree/737912f43fa5b2c7cdf12f9b938a53ebf34ee9ad) | Matches |
| World games (XR planned) → Target Garden (preview) | `target-garden` | Shown | [apps/target-garden](https://github.com/CC-David-CC/target-garden/tree/e56eba10aab829c788374b5a25d1aa6f5ef7c5b6) | Matches |

### Graphics (17)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| ClothCraft | `clothcraft` | Shown | [apps/clothcraft](https://github.com/CC-David-CC/ClothCraft/tree/a0f883f733db0308caa1fa957206482213b6b77d) | Matches |
| FigCraft | `figcraft` | Shown | [apps/figcraft](https://github.com/CC-David-CC/figcraft/tree/879a66481f80850ea979954f8b268d4ff5e65495) | Matches |
| FireCraft | `firecraft` | Shown | [apps/firecraft](https://github.com/CC-David-CC/FireCraft/tree/99281000dc407f5372be56a28e9399e205cfa30e) | Matches |
| FontCraft | `fontcraft` | Shown | [apps/fontcraft](https://github.com/CC-David-CC/FontCraft/tree/3f2d9b676205528762cce96d3dc2e5ffa11c498e) | Matches |
| HumanMotionCraft | `humanmotioncraft` | Shown | [apps/humanmotioncraft](https://github.com/CC-David-CC/HumanMotionCraft/tree/734c0dd99bf0a23445cbbd6dd9315079a20b6f1a) | Matches |
| Image Studio | `image-studio` | Shown | [apps/image-studio](https://github.com/CC-David-CC/image-studio/tree/49e847d479edbfa793c79af04a6b6394b031f6bb) | Matches |
| LightCraft | `lightcraft` | Shown | [apps/lightcraft](https://github.com/CC-David-CC/lightcraft/tree/23f62fb2818bed48aab56d7c5a7941305c8cb96a) | Matches |
| LightCraft Classic | `chromaforge` | Shown | [apps/chromaforge](https://github.com/CC-David-CC/chromaforge/tree/d342e64c79bed7f658bf27c70ec98e5b6497d586) | Matches |
| OxyBrush | `oxybrush` | Shown | [apps/oxybrush](https://github.com/CC-David-CC/OxyBrush/tree/50e5061bcb9be92a742fd45a7c5b6e95bdae9583) | Matches |
| Paint.RS | `paint-rs` | Shown | [apps/paint-rs](https://github.com/CC-David-CC/paint.rs/tree/c2b43a3148e21b7e078a2288e0f151685d24c78d) | Matches |
| PaintCraft | `paintcraft` | Shown | [apps/paintcraft](https://github.com/CC-David-CC/PaintCraft/tree/36d805a3f44099f69121e13b4d05cb1c40266a7d) | Matches |
| PhotoCraft | `photocraft` | Shown | [apps/photocraft](https://github.com/CC-David-CC/photocraft/tree/d5cd0ca5c9e114388449e28ca791776e1d79e76c) | Matches |
| PixelCraft | `pixelcraft` | Shown | [apps/pixelcraft](https://github.com/CC-David-CC/PixelCraft/tree/705c39a740717b23655e653f99de94e4ba4dfb41) | Matches |
| ProCraft | `procraft` | Shown | [apps/procraft](https://github.com/CC-David-CC/procraft/tree/a04369d6648a6cf281b8e0b19ccf6c3115111812) | Matches |
| SubCraft | `subcraft` | Shown | [apps/subcraft](https://github.com/CC-David-CC/subcraft/tree/7b814def71b8bf142d0a4654efa9a834513dbf99) | Matches |
| TraceDraw | `tracedraw` | Shown | [apps/tracedraw](https://github.com/CC-David-CC/tracedraw/tree/b4c6ccc2836701d07fca1fac04cfd14b3906d0a0) | Matches |
| VectorCraft | `vectorcraft` | Shown | [apps/vectorcraft](https://github.com/CC-David-CC/vectorcraft/tree/1ce9b120a4816672d4d46cf5fadb705b9d67a475) | Matches |

### Help (1)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Help | `help` | Shown | [apps/help](https://github.com/CC-David-CC/help/tree/9f2db7121e2e51a25d9eb2588da31a3bf6d3752c) | Matches |

### Learning (1)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| I-SUCCESS | `i-success` | Shown | [apps/i-success](https://github.com/CC-David-CC/i-success/tree/a2cc1582f55c33d642dbe8d7fec8b8d23678221b) | Matches |

### Management (26)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Assets & Inventory → Asset Register | `asset-register` | Hidden | [apps/asset-register](https://github.com/CC-David-CC/asset-register/tree/f33c2b68246148841b875c10547436cd1421a365) | Matches |
| Assets & Inventory → Fleet | `fleet` | Hidden | [apps/fleet](https://github.com/CC-David-CC/fleet/tree/45b637ec519b72f11d9df045e500d18ff15e7d3b) | Matches |
| Assets & Inventory → Inventory | `inventory` | Hidden | [apps/inventory](https://github.com/CC-David-CC/inventory/tree/f23bb3f2f34915424344689ea5e0c46e1d498b5d) | Matches |
| Client Services → Childcare | `childcare` | Hidden | [apps/childcare](https://github.com/CC-David-CC/childcare/tree/d1ce3a7962b090473e94091ff43c3de671b67883) | Matches |
| Client Services → Contracts | `contracts` | Hidden | [apps/contracts](https://github.com/CC-David-CC/contracts/tree/24abd1951613096395a01a82d14596b67944ba95) | Matches |
| Client Services → CRM | `crm` | Hidden | [apps/crm](https://github.com/CC-David-CC/crm/tree/dbe37bee63d30d5587da1543db3a61c797248160) | Matches |
| Client Services → Help Desk | `help-desk` | Hidden | [apps/help-desk](https://github.com/CC-David-CC/help-desk/tree/48d7d6bf52ea28a47f30a0404762dcec2f4984d1) | Matches |
| Client Services → Legal Case Management | `legal-case-management` | Hidden | [apps/legal-case-management](https://github.com/CC-David-CC/legal-case-management/tree/ebeb5b9b6d19b64755bf892ab4291361a0ff559c) | Matches |
| Field Service | `field-service` | Hidden | [apps/field-service](https://github.com/CC-David-CC/field-service/tree/c322318b2ece57c6bb748adff7e86b2a547ff516) | Matches |
| Finance & Sales → Accounting | `accounting` | Hidden | [apps/accounting](https://github.com/CC-David-CC/accounting/tree/0be46a26cd26ecbe9ae913bac2534f6f1cb9823a) | Matches |
| Finance & Sales → Cap Table | `cap-table` | Hidden | [apps/cap-table](https://github.com/CC-David-CC/cap-table/tree/11c3dc20b78241449a69e0b2499282141793876d) | Matches |
| Finance & Sales → Expenses | `expenses` | Hidden | [apps/expenses](https://github.com/CC-David-CC/expenses/tree/1faf249e3fcdeba91c60244d46dcb1d0a5770191) | Matches |
| Finance & Sales → Invoicing | `invoicing` | Hidden | [apps/invoicing](https://github.com/CC-David-CC/invoicing/tree/aa99571c9881f4982003e86411106972d0c957e6) | Matches |
| Finance & Sales → Point of Sale | `point-of-sale` | Hidden | [apps/point-of-sale](https://github.com/CC-David-CC/point-of-sale/tree/4d0397968f5c3662ba93afa91f426688513d1cbe) | Matches |
| People & Projects → Hiring | `hiring` | Hidden | [apps/hiring](https://github.com/CC-David-CC/hiring/tree/12c162c9d0bc37d91e8e75494b26103fd229b060) | Matches |
| People & Projects → ProjectCraft | `projectcraft` | Shown | [apps/projectcraft](https://github.com/CC-David-CC/projectcraft/tree/d09ff92f21bdbdcf33e4f461c3f036faacb97313) | Matches |
| People & Projects → Shifts | `shifts` | Hidden | [apps/shifts](https://github.com/CC-David-CC/shifts/tree/2770a21b8f05ab07cb5b46faf0660ef53be01087) | Matches |
| People & Projects → Time Tracking | `time-tracking` | Hidden | [apps/time-tracking](https://github.com/CC-David-CC/time-tracking/tree/bb560c7e4ac0a80c1a18bd03010ec690cd775934) | Matches |
| Property Management | `property-management` | Hidden | [apps/property-management](https://github.com/CC-David-CC/property-management/tree/0165ddf112c33fe09db015527c819e22cbe1225a) | Matches |
| Records & Reporting → Data Explorer (Perspective + DuckDB) | `data-explorer` | Shown | [apps/data-explorer](https://github.com/CC-David-CC/data-explorer/tree/519023295802041e7f3b3e6ffc78323be81b9109) | Matches |
| Records & Reporting → MetricCraft | `metriccraft` | Shown | [apps/metriccraft](https://github.com/CC-David-CC/metriccraft/tree/01184010d6f6a78404a36bb4142e61b597206089) | Matches |
| Records & Reporting → Records | `records` | Hidden | [apps/records](https://github.com/CC-David-CC/records/tree/b685d4cce558152c7449db9bb8e5c04089965d88) | Matches |
| Records & Reporting → Surveys | `surveys` | Hidden | [apps/surveys](https://github.com/CC-David-CC/surveys/tree/371ccb8a63d160447f5f1478c74d3de7b3f72226) | Matches |
| Records & Reporting → Town Clerk | `town-clerk` | Shown | [apps/town-clerk](https://github.com/CC-David-CC/Town-Clerk/tree/a43939070b2d71c8b7698c9d84cfe6558f3dc3e81caeaa4fb00a9901e33aa438) | Matches |
| Records & Reporting → Workspace Wiki | `workspace-wiki` | Hidden | [apps/workspace-wiki](https://github.com/CC-David-CC/workspace-wiki/tree/2da5ceb819408d3a1fa54f0593ce68034e10aeeb) | Matches |
| Turnover | `turnover` | Hidden | [apps/turnover](https://github.com/CC-David-CC/Turnover/tree/f34889379ea2fc236df3a4103518ae69a6312e7877e17eaff4401b81ad867323) | Matches |

### Materials & Textures (2)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| MaterialCraft | `materialcraft` | Shown | [apps/materialcraft](https://github.com/CC-David-CC/materialcraft/tree/003f406131a8529356d39802cf7c1f8621d2747e) | Matches |
| TextureCraft | `texturecraft` | Shown | [apps/texturecraft](https://github.com/CC-David-CC/texturecraft/tree/e524d640d286632705ad43250ade2d9709e1b383) | Matches |

### Office (17)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| AI Chat | `ai-chat` | Hidden | [apps/ai-chat](https://github.com/CC-David-CC/LibreChat/tree/d7af756566079efe1bd6255ec50ae5bc484d3890) | Matches |
| DeckCraft | `deckcraft` | Shown | [apps/deckcraft](https://github.com/CC-David-CC/deckcraft/tree/9b74847117b25fb02305ffc474fe6f6352fbc47e) | Matches |
| DesignCraft | `designcraft` | Shown | [apps/designcraft](https://github.com/CC-David-CC/designcraft/tree/7079c7d98446293f63551db82b052d7dd9e7e3a8) | Matches |
| Document Editor (Tiptap) | `document-editor` | Shown | [apps/document-editor](https://github.com/CC-David-CC/document-editor/tree/5ae776fcaeb04a99a9afec07f203fec3ce9521fa) | Matches |
| GridCraft | `gridcraft` | Shown | [apps/gridcraft](https://github.com/CC-David-CC/gridcraft/tree/5c409607c0b4a296dcd52c9f3ab1b7b524abda2e) | Matches |
| LoveCraft | `lovecraft` | Shown | [apps/lovecraft](https://github.com/CC-David-CC/LoveCraft/tree/be16cea0d94d143b3cccd0651a5dc985f1f8321e) | Matches |
| MailCraft | `mailcraft` | Hidden | [apps/mailcraft](https://github.com/CC-David-CC/mailcraft/tree/4f4670c18623934a8ea08504d14a951b8ac40739) | Matches |
| MatCraft | `matcraft` | Shown | [apps/matcraft](https://github.com/CC-David-CC/matcraft/tree/f91d07b74a58b17a02850bbafde6fdaefe9072e6) | Matches |
| NoteCraft | `notecraft` | Shown | [apps/notecraft](https://github.com/CC-David-CC/notecraft/tree/3c8df29af5c9fac6515dcf874dd796de5b50ea3a) | Matches |
| PDF Viewer (PDF.js) | `pdf-viewer` | Shown | [apps/pdf-viewer](https://github.com/CC-David-CC/pdf-viewer/tree/18e8fec3762b9f75a34ab7c4ad12cecaa0d212e2) | Matches |
| PdfCraft | `pdfcraft` | Shown | [apps/pdfcraft](https://github.com/CC-David-CC/pdfcraft/tree/b8958bd092fdb7014763af2a13620308ca655f65) | Matches |
| ProseCraft | `prosecraft` | Shown | [apps/prosecraft](https://github.com/CC-David-CC/ProseCraft/tree/9f8faf662ad9db31da110268c9f4a084dbef9ed5) | Matches |
| Scríobh | `scriobh` | Shown | [apps/scriobh](https://github.com/CC-David-CC/scriobh/tree/afc3feb3038781dc723d9342459d813d44fbf2eb) | Matches |
| Spreadsheet (Jspreadsheet CE + SheetJS CE) | `spreadsheet` | Shown | [apps/spreadsheet](https://github.com/CC-David-CC/spreadsheet/tree/c233e758e989739f4b95a6a62c18b86e2c5feee5) | Matches |
| Text Editor (CodeMirror 6) | `text` | Shown | [apps/text](https://github.com/CC-David-CC/text/tree/cd8e6811709ac50b0e9f7ae955b661035a87a01a) | Matches |
| TextCraft | `textcraft` | Shown | [apps/textcraft](https://github.com/CC-David-CC/textcraft/tree/5013ab7dfde6ed14f10bfcf55499576b21ad1226) | Matches |
| WordCraft | `wordcraft` | Shown | [apps/wordcraft](https://github.com/CC-David-CC/wordcraft/tree/ff5edad3f0f57a8109a3efd14587c6cae9f7e85b) | Matches |

### Programming (11)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| DRAKON Bash | `drakon-bash` | Shown | [apps/drakon-bash](https://github.com/CC-David-CC/drakon-bash/tree/cf02726c613ede13b2924a4cb7614a6b1bad277d) | Matches |
| DRAKON JavaScript | `drakon-javascript` | Shown | [apps/drakon-javascript](https://github.com/CC-David-CC/drakon-javascript/tree/556bdf98757ffb7fbf9af48b873a8fc142b41ff9) | Matches |
| DRAKON Python | `drakon-python` | Shown | [apps/drakon-python](https://github.com/CC-David-CC/drakon-python/tree/77c1f11c40abeba9de071b2228387350e4f53660) | Matches |
| Linux X11 (ARM64) | `linux-x11-arm64` | Shown | [apps/linux-x11-arm64](https://github.com/CC-David-CC/linux-x11-arm64/tree/53b60faaa5e11310570d995f6fed3298c5468720) | Matches |
| MathCraft | `mathcraft` | Shown | [apps/mathcraft](https://github.com/CC-David-CC/mathcraft/tree/35851381ac2f90f812759dc3cb9ac4621aaad5e9) | Matches |
| MathCraft2 | `mathcraft2` | Shown | [apps/mathcraft2](https://github.com/CC-David-CC/MathCraft-upstream/tree/06ce75d2c9712169cb2a801becb2945eb135b45c) | Matches |
| Python Notebook (JupyterLite + Pyodide) | `notebook` | Shown | [apps/notebook](https://github.com/CC-David-CC/notebook/tree/ea0c9700bfdddbaab0ddfd538fc5f9037dbd5616) | Matches |
| RISC-V Machine Lab | `riscv-rust` | Shown | [apps/riscv-rust](https://github.com/CC-David-CC/riscv-rust/tree/7d23dfa90b56f03aa43a479793e9cb83d2707919) | Matches |
| Terminal | `terminal` | Shown | [apps/terminal](https://github.com/CC-David-CC/terminal/tree/4a0be4e4ace4d8196007d36a15014b5ac46e80ad) | Matches |
| Terminal (ARM64) | `terminal-arm64` | Shown | [apps/terminal-arm64](https://github.com/CC-David-CC/terminal-arm64/tree/0d8250362108464bd3331f31695302001dfc4a89) | Matches |
| qcodex | `qcodex` | Hidden | [apps/qcodex](qcodex/) | Signed-in browser terminal |

### Public Safety (5)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Custody Management | `custody-management` | Shown | [apps/custody-management](https://github.com/CC-David-CC/Custody-Management/tree/43ec8d45c65bcdf2de6bf6306d31e2989726961b5c501c71b031c9916ca3e0ac) | Matches |
| Police Dispatch | `police-dispatch` | Shown | [apps/police-dispatch](https://github.com/CC-David-CC/police-dispatch/tree/50b2f0b13350bdf9339ab334b388daab2bfecbc02857c43604a293398be3a667) | Matches |
| Police Records | `police-records` | Shown | [apps/police-records](https://github.com/CC-David-CC/police-records/tree/d488048244fbd250acdbf17e5e8e2b631d6967308944974f37b02aa7ec796636) | Matches |
| Public Safety Portal | `public-safety-portal` | Shown | [apps/public-safety-portal](https://github.com/CC-David-CC/Public-Safety-Portal/tree/8a028c793e2b5dcea7f8d0480c5ab99b13dcc72f8d2e5144816c8cc40f38ea22) | Matches |
| Vehicle Registry | `vehicle-registry` | Shown | [apps/vehicle-registry](https://github.com/CC-David-CC/Vehicle-Registry/tree/63511eeec403b52624a5838a403f66b806bbc23f1e78f172b28b2c55e799ac4a) | Matches |

### System Tools (9)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| Account Management | `account-management` | Hidden | [apps/account-management](https://github.com/CC-David-CC/account-management/tree/735b5a8668cdfe931f7635b4d8ab27e235c62b04) | Matches |
| Calculator | `calculator` | Shown | [apps/calculator](https://github.com/CC-David-CC/calculator/tree/4d52d280d2ad3692b9512a2ac9f25194abeb07b2) | Matches |
| Files | `files` | Shown | [apps/files](https://github.com/CC-David-CC/files/tree/8d808615652a88d4d4ab69af34b597478f5e1f00) | Matches |
| GPU Monitor | `gpu-monitor` | Shown | [apps/gpu-monitor](https://github.com/CC-David-CC/gpu-monitor/tree/7a3fabfeeec515a41a28cc2c1614672c11e662c7) | Matches |
| GPU Text | `gpu-text` | Shown | [apps/gpu-text](https://github.com/CC-David-CC/gpu-text/tree/db1ceec79bbf1fff2b8137fb2523b8e31caa064e) | Matches |
| Ledger | `ledger` | Shown | [apps/ledger](https://github.com/CC-David-CC/ledger/tree/1a7bd18d04f7d175e4ef75aa6ae2c735b4fd91ac) | Matches |
| Remote Desktop | `remote-desktop` | Hidden | [apps/remote-desktop](https://github.com/CC-David-CC/noVNC/tree/ec50837f462cc3fbbd0036a99ab768f61348ac4e) | Matches |
| RustIRC | `rustirc` | Shown | [apps/rustirc](https://github.com/CC-David-CC/RustIRC/tree/3b96f4d072e0c45699f9a61caf54e20afa1fe723) | Matches |
| WebOS Chat | `webos-chat` | Hidden | [apps/webos-chat](https://github.com/CC-David-CC/webos-chat/tree/e8a120235b817e47f03989b8d861454541f1f72c) | Matches |

### Weather & Maps (3)

| Menu item | Launcher ID | Guest menu | App source | Manifest component |
| --- | --- | --- | --- | --- |
| EarthCraft | `earthcraft` | Shown | [apps/earthcraft](https://github.com/CC-David-CC/EarthCraft/tree/25a7add69726ff0cc3a3bfa8df376c5910236c71) | Matches |
| Weather | `weather` | Shown | [apps/pohoda](https://github.com/CC-David-CC/pohoda/tree/124ea50d8e88c170a535654e20203a6d5a8ebe5f) | Matches |
| Weather Maps | `weather-maps` | Shown | [apps/isobar](https://github.com/CC-David-CC/isobar/tree/f9732308cf1e43df3b5966dc0ea0f8379d4ee4d5) | Matches |

## Reconciled sources

The thirteen earlier differences were reconciled in the [readiness release](https://github.com/CC-David-CC/WebOS/tree/webos/readiness-20261212). The package revisions in this table follow this branch's release inputs. The public manifest above identifies the version currently served.

### Human workflow checks

| App | A practical first task | Checks and limits |
| --- | --- | --- |
| Files | Upload a document, select Share a copy, review it and download it for another person to upload. | The person confirms command requests. A changed file stops the operation. Copies cannot be recalled. Refresh retries an interrupted folder listing and keeps the search text. A phone notification leaves space for the status line in portrait orientation. Device sharing used a simulation. Check the full selected name and sync status before sending a copy. Downloads use the account version. |
| WebOS Chat | Check your profile, find a person and review the username before requesting contact. | Two isolated users tested messages, draft recovery and cancellations. The summary command returns counts only. |
| Remote Desktop | Check access, refresh the assignment list and read what sharing a monitor means. | Synthetic destinations exercised interrupted requests and retry. No live connections or control sessions were opened. |
| GPU Monitor | Run Check again and inspect Renderer details. | A guest can draw a WebGL test pixel. Server readings need sign-in. The browser and server can use different GPUs. |
| Inventory | Choose stock, select two branches and review the proposed transfer. | Cancellation, invalid quantity and saved movement history used isolated data. |
| Fleet | Find an Inventory dispatch for an assigned driver and review the reference and destination. | The compact toolbar fits tablet windows. Rehearsals covered duplicate routes, lost access, failed delivery, retry and reopening. Stock, signing and delivery receipts were simulated. |
| Weather | Open Manage places, add a city, choose Default and save. Visit another city. | A fresh login restored the default. The current city stays visible on narrow screens. Guest edits last until close. |
| Weather Maps | Choose Saved places, show a hidden city and choose Set as Home. | Weather opens at that city on the next launch. External layers can fail independently. |
| Accounting | Choose Company books, check the reference and review opening balances. | Intel UHD 620 and SwiftShader rehearsals rejected a late quote after amounts changed. Only the revised statement reached the simulated service after confirmation. Live financial operations remain untested. |
| Hiring | Save a project, open Onboarding assignments and select a worker. | Intel UHD 620 and SwiftShader rehearsals covered duplicate names, cancellation, access changes and failed refreshes with simulated roles. Real assignments and full editor persistence remain untested. |
| Account Management | Open My account and check which sections the account can use. | An interrupted profile load can be retried. My account returns without changing the active business. Use personal account clears the selection. Filter My businesses by name or reference. Duplicate names show distinct references. Isolated accounts exercised role revocation. Sponsorship and API key checks used simulated data. |
| AI Chat | Open Chat and wait for the composer. Retry a failed opening page. | An isolated browser rehearsal on Intel UHD 620 and SwiftShader used simulated chat and file services. Live inference and charging remain unverified. |
| Public Safety Portal | Choose a destination and attach one file. Keep the intake ID and private code for future updates. | Intel and software rehearsals covered attachment replacement, retry, cancellation, hidden receipt codes and clearing the old result. Reports and updates were simulated. |
| Town Clerk | Open Public accounts. Choose a period and read its totals. Sign in for filing. | Intel and software rehearsals covered unavailable data, retry, older statements and canceling a draft. The statements were simulated. |
| Terminal | Wait for Shell ready. Try `echo hello`. Retry Linux restores startup after a missing or invalid guest image. | Guest and signed-in browser tests verified input guards, typo correction, cancellation and a note reopened from Files. Intel UHD 620 and SwiftShader passed. |
| Terminal (ARM64) | Use Linux files for storage help. Try a command and save a note under `/workspace`. | Both account modes passed first-command, scrollback, download and reopen tests on Intel UHD 620 and SwiftShader. |
| Linux X11 (ARM64) | Choose xterm, then Keyboard to type on touch. Choose Actual size to pan and Fit screen to restore the desktop view. | Intel UHD 620 and SwiftShader both ran xterm and xclock. Reopened notes matched Files. The emulated touch check used the on-screen keys. |
| RustIRC | Try a nickname and join a simulated room. Edit the proposed destination, then choose Stay or press Escape to cancel. | The local simulator kept drafts separate by room and nickname within one window. No external messages were sent. Intel UHD 620 and SwiftShader passed these guest and signed-in checks. |
| Ledger | Look up an organization by name or reference, review a payment and cancel. | Treasury and personal tests used isolated wallets. Organization tests used simulated roles. Confirmations remain interactive. |
| Desktop | Start as a guest and choose Apps. Open Weather Maps from Weather & Maps when needed. | On phones, tablets and desktop, the menu is available without dismissing a window. Closing an editor opened from Files on a phone returns to that folder. Saved account layouts remain available. A guest leaving files in a tab can open Files to rescue copies before ending the session. Signing in checks duplicate names first. Keep the same guest tab open after an interruption. Sign in to the same account to recheck earlier copies. Project links can still refer to the old names. |
| Help | Search for weather default. Find the guide and open Weather. | The launcher respects the current menu. The find-help command uses the visible search. Try Manage users or business reference and return to the same search. |
| Text Editor | Write a note and use Save As to make a separate revision. Check the asterisk after typing again. | Tests kept the original intact when the same name was entered without its extension. |
| PdfCraft | Open a PDF in Files, rotate page two, save a copy and reopen it. | Guest and account copies were checked on Intel UHD 620 and SwiftShader. Narrow windows have labelled page and rotation controls. Some labels in the native menu still clip. The native canvas has limited accessibility and no registered desktop commands in this configuration. |
| PDF Viewer | In Files, select a PDF and choose Open With → PDF Viewer. Find a word and go to the next page. | Generated documents exercised paging, search and reopening. Scanned text needs a text layer. |
| Spreadsheet | Enter two numbers, tap a third cell and use Edit cell to add a formula. Save and reopen from Files. | Wait for the account acknowledgement before switching devices. Isolated tests covered formulas, CSV and XLSX export. Check advanced Excel compatibility before sharing. |
| Document Editor | Import a text file, format a line, save the report and preview a PDF. | Closing the preview brings back the report on a phone. The title tracks the saved filename. Text import preserves the original. |
| Image Editor | Open an image from Files, resize it and choose File → Save As. | The keyboard shortcut in Save As creates the named copy. The original and saved dimensions were checked separately. The save message follows the account acknowledgement. |
| Data Explorer | Import a CSV or TSV and search for matching rows. Save the analysis and reopen it in Files. | Test data included identifiers with leading zeros. Keep the source alongside the analysis. New views start as Results. Renamed views keep their names. |
| Stitch Converter | Preview the heart, export PES and reopen the editable artwork. | The sample stitch coordinates matched after rounding. Physical equipment was outside this review. |

These checks used Chromium 141 on Intel UHD 620 and SwiftShader, including emulated touch. They cover individual tasks, with hardware, permissions and test scope documented in the component repositories.

## Other selected sources

These components have no separate entry in the menu snapshot. Some supply multiple launchers, run on the server or provide packaging and build inputs.

| Category | Sources |
| --- | --- |
| apps (10) | [apps/linux-x11](https://github.com/CC-David-CC/linux-x11/tree/f76c5e19c0b53a689ecb9668c25a1e6923ec0c54), [apps/jsketcher](https://github.com/CC-David-CC/jsketcher/tree/518a4666cfc5c94acb153f0cd315a2ca1625eb2f), [apps/bimcraft](https://github.com/CC-David-CC/bimcraft/tree/975d0d54a9c89dbb41c30349b7811951f3656764), [apps/browser](https://github.com/CC-David-CC/browser/tree/09a4d57fde2ae5d4ecf9c4d62a7764994546a994), [apps/linux](https://github.com/CC-David-CC/linux/tree/92bf0373616ca018b2adcf2cd5755d9f3e6ca620), [apps/microduck](https://github.com/CC-David-CC/microduck/tree/daabd956b96fe93a1bead77cdf23b1f7c770c417), [apps/opencharts](https://github.com/dylanpersonguy/OpenCharts/tree/399e27538d8150796571dbdecbe920a54b771de4), [apps/pcb-design](https://github.com/CC-David-CC/pcb-design/tree/1dee68bb31ae678c395fce3a4e2dc56fd773dc01), [apps/pcbcraft-app](https://github.com/tangency-labs/pcbcraft-app/tree/35e03184c9e7e9673e0f832980a24b269a42749e), [apps/personal-template](https://github.com/CC-David-CC/personal-template/tree/b7c5259e4f0d34242cace8cc9f1fef23982ea3af) |
| platform (9) | [platform/accounts](https://github.com/CC-David-CC/accounts/tree/cce8ac4fb21d3a0260529655e7fa824072525329), [platform/desktop](https://github.com/CC-David-CC/desktop/tree/23317d3d424df87263fbab81c0861b96368e1cd3), [platform/ledger](https://github.com/CC-David-CC/ledger-service/tree/64799888620c0229d7930083f416b968e048ef7e), [platform/login](https://github.com/CC-David-CC/login/tree/444e9e62e0bfa014ab3a3eedd5f339b42acdb312), [platform/publication](https://github.com/CC-David-CC/publication/tree/d16fbb2fb4e7df64ec4813b1491f79bdb86c592d), [platform/rendezvous](https://github.com/CC-David-CC/rendezvous/tree/ffdc50e680d57a637ec32f2d2e3a5a6e86623716), [platform/runtime](https://github.com/CC-David-CC/runtime/tree/ee1f68623ba0be2fa7e1d2a33576496337d3806e), [platform/services](https://github.com/CC-David-CC/webos-services/tree/f20ed485d90034a06c72aff2e1077201316e28dc), [platform/storage](https://github.com/CC-David-CC/storage/tree/077d6aac0146f0cdf6304946480d781a6bf83220) |
| engines (9) | [engines/ffmpeg](https://github.com/CC-David-CC/engine-ffmpeg/tree/f076ef7e2a765721c9e858bf6c737f0d0c5391bb), [engines/manifold](https://github.com/CC-David-CC/engine-manifold/tree/4f7e212191d0756428a44927ef82828243a2f23c), [engines/occt-interpreter](https://github.com/CC-David-CC/engine-opencascade/tree/1a3fe7de54bd1449f99682bdcce7588be91a38a2), [engines/onnx-runtime](https://github.com/CC-David-CC/engine-onnx-runtime/tree/2152e0412e8152bb75cc71a86aaef7d4293045a8), [engines/opencascade-js](https://github.com/CC-David-CC/engine-opencascade-js/tree/3adbbc6691b9ff5a40132e36522d335abe84ecd9), [engines/smlib-wasm](https://github.com/CC-David-CC/engine-smlib-wasm/tree/1ffd5708dd19bc10525dc3c99e6cf0019f41ff77), [engines/speech](https://github.com/CC-David-CC/engine-speech/tree/5e65c9a22b8de9865dedd96a00505e07bc917601), [engines/usd-brep](https://github.com/CC-David-CC/engine-usd-brep/tree/3fd5b9548d19aa8c12c29bc9637a96d42a06f8a5), [engines/v86](https://github.com/CC-David-CC/engine-v86/tree/9019aa65bf60578fb342830b36315e466d39fb51) |
| libraries (20) | [libraries/codemirror](https://github.com/CC-David-CC/codemirror/tree/04feb7de7695fbed4dfc145e657b7fc288927d97), [libraries/craft-libs](https://github.com/CC-David-CC/craft-libs/tree/94981849457596b032355f74144cdd91c04d5df5), [libraries/echarts](https://github.com/CC-David-CC/echarts/tree/00073db60a098c5b567c2de788e52c71cb481dea), [libraries/egui](https://github.com/CC-David-CC/egui/tree/2d0ae4b4270e76c431fd62d3512237579ed6c26f), [libraries/gltf-transform](https://github.com/CC-David-CC/gltf-transform/tree/eacdc40c223175a275b534d58d59e3de7e356945), [libraries/learning-game-core](https://github.com/CC-David-CC/learning-game-core/tree/a1f3db3987fa0a89aad6eab359d90c9f49f24454), [libraries/maplibre](https://github.com/CC-David-CC/maplibre/tree/66a2fc39deb2fd45d813cfa69f4bf3421c9dae59), [libraries/mermaid](https://github.com/CC-David-CC/mermaid/tree/21d0736b0fe7d266649ef3f951c688602ab37e9b), [libraries/network-policy](https://github.com/CC-David-CC/network-policy/tree/5bba00d90a8aea770e2ffb73299c241a73812519), [libraries/pdfme](https://github.com/CC-David-CC/pdfme/tree/d92b28b8c14477c483c429feff1f55693ccc71b4), [libraries/plotly](https://github.com/CC-David-CC/plotly/tree/ec47dcd4db61d2a3dde87e431ff9c38545cb9965), [libraries/tanstack-virtual](https://github.com/CC-David-CC/tanstack-virtual/tree/2d36b30045bc258da1cb5caced35cfaca40850c5), [libraries/tone](https://github.com/CC-David-CC/tone/tree/db31ef6db34249c0f61d0a592b692340f4da62d8), [libraries/transformers](https://github.com/CC-David-CC/transformers/tree/b122b539a116b63964c95a7fee69914a3ea41067), [libraries/trystero](https://github.com/CC-David-CC/trystero/tree/7bac5673e32a6bf1665d30a9aee494ced8cdea82), [libraries/wavesurfer](https://github.com/CC-David-CC/wavesurfer/tree/1554e70ffebfc9060bf0c73c2a054d24a6d80c71), [libraries/webtorrent](https://github.com/CC-David-CC/webtorrent/tree/a53c2caf06b694ffbd550abf57c9a7a2df86a1dd), [libraries/winit](https://github.com/UCS-Care-Group/winit/tree/758a50e35a928dbf72bf05ae91f12fee7a540a83), [libraries/yjs](https://github.com/CC-David-CC/yjs/tree/8cb9c3b76b539ad5c8489bed4b572dabc63eb23e), [libraries/zip](https://github.com/CC-David-CC/zip/tree/c55e2e4ad840a055c61fb2c5ea328bb7723483f0) |
| assets (3) | [assets/craft-fonts](https://github.com/CC-David-CC/craft-fonts/tree/9ffb3a717e081a817470c5efe68fe314ca16c987), [assets/craft-i18n](https://github.com/CC-David-CC/craft-i18n/tree/e56d26244bbac099bfd42e23fb12f78a4be418a7), [assets/glbs](https://github.com/CC-David-CC/glbs/tree/2bcce174c88ae716e28f528d82123e9fc166ebaa67f3c443777fdac281a71cbf) |
| tooling (1) | [tooling/craft-common-actions](https://github.com/storytold/craft-common-actions/tree/c8f4b6ec2a894285213c341611b6b023b0b3e469) |
| legacy (1) | [legacy/rooms](https://github.com/CC-David-CC/rooms/tree/23228947bf72f166937327ccd9faa8f0ba3eab30) |

## Historical build and integration notes

The tables below preserve earlier build recipes, interfaces, priorities and observations beginning November 24. Use the December 12 tables above for the menu and selected source revisions.

Priority P0 covers platform foundations, P1 essential desktop workflows, P2 productivity, P3 specialized tools, P4 games and P5 historical source.

## WebOS core

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P0 | [apps/account-management](./account-management) | Signed-in My account and permission-scoped Manage users. | `app.mjs` and `style.css`, WebOS viewer option `--account-management enabled` | Chromium qualified with three account roles on staging. Mail settings record operator requests. Public activation pending. Source `91b3de0cfa87`. |
| P0 | [apps/ledger](./ledger) | Signed-in CodiCoin statements, CSV export and permission-scoped Treasury controls. | `app.mjs` and `style.css`, WebOS viewer option `--ledger enabled` | The isolated pilot passed signup, statement isolation, Treasury actions, and matching one-CC charges from real GPU image and text requests in Chromium and physical Chrome on Android. |
| P0 | [libraries/network-policy](https://github.com/CC-David-CC/network-policy/tree/5bba00d90a8aea770e2ffb73299c241a73812519) | Accounts/login and Browser relay policy · library only, installing starts no firewall or service | `pyproject.toml` · python | Component source |
| P0 | [platform/accounts](../platform/accounts) | Server authority · browser client · Runtime protocol · Storage grants | `src/webos_accounts/service.py` · python-js | Component source |
| P0 | [platform/ledger](../platform/ledger) | Server-only CodiCoin accounting · Accounts and compute dependency · exact fixed supply and settlement. | Initialize with `python3 -m webos_ledger`, then enable `WEBOS_LEDGER=1` in the viewer backend. | Passed local accounting checks. Signed Ledger and account renewal exercised on disposable state. |
| P0 | [platform/runtime](../platform/runtime) | Desktop · app hosting · shared human/agent operation primitives · browser cache · account-file wire protocol | `active-system/assets/desktop/app-instance.mjs` · python-js | Component source |
| P0 | [platform/services](https://github.com/CC-David-CC/webos-services/tree/cf5cd77ae583ba3be61b48189cc189523ee693ff) | Worker installation, GPU and rendering services. | `install.py` | Worker service source. See the server index for ownership. |
| P0 | [platform/storage](https://github.com/CC-David-CC/storage/tree/d5d876894c890c1ee04667806079b8163d72b4b6) | Server filesystem/SQLite · Accounts proofs · browser file client · app file access | `src/webos_storage/__init__.py` · python-js | Component source |

## WebOS desktop and essential apps

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P0 | [apps/files](https://github.com/CC-David-CC/files/tree/10f30df75a8b0b7fa8c1bb678e6899e731605903) | Human file UI · Storage · upload/download/browser APIs · file associations · ZIP tool | `apps/system/files/index.mjs` · js | Live · files |
| P0 | [platform/desktop](../platform/desktop) | Human workspace/window controls · Runtime app launcher · account and file hooks · original optional guest bootstrap | `active-system/index.html` · js | Component source |
| P1 | [apps/calculator](https://github.com/CC-David-CC/calculator/tree/552d3b0767f309aaffc5ee4d06b176c922f90869) | Human mouse/keyboard input · Runtime window lifecycle · old source also has file hooks | `apps/system/calculator/index.mjs` · js | Live · calculator |
| P1 | [apps/gpu-monitor](https://github.com/CC-David-CC/gpu-monitor/tree/7359c89f50079ab85bd8867791a383d0be6fd3cb) | Browser display and server-side fleet probes. | `app.mjs` | Live · gpu-monitor |
| P1 | [apps/help](https://github.com/CC-David-CC/help/tree/5d51ef88ca4dcf8341d5c2f0452934f5d08750ad) | Human guide and contextual buttons · Runtime view lifecycle | `apps/system/help/index.mjs` · js | Live · help |
| P1 | [apps/remote-desktop](https://github.com/CC-David-CC/noVNC/tree/5bf4a8315e0346447cb8cacf66f120fb782f08ad) | Owner-authorized browser monitor and remote session relay. | `WEBOS.md` | Live for the owner |
| P1 | [apps/text](https://github.com/CC-David-CC/text/tree/0c34b0e1c36881963d4bdf98e282dab1df56785f) | Files open/save · Storage · CodeMirror · document/lifecycle hooks | `index.mjs` · js | Live · text |
| P1 | [apps/webos-chat](https://github.com/CC-David-CC/webos-chat/tree/d1cad10bada81b5b4e8df9414d7e850b514c039a) | Signed-in conversations, membership, read positions and live updates. | `registered.mjs` | Live for registered users. [Galaxy S10+ workflow](https://github.com/CC-David-CC/webos-chat/blob/webos/phone-chat-workflow/docs/webos-qa/PHONE.md). |
| P1 | [platform/login](https://github.com/CC-David-CC/login/tree/444e9e62e0bfa014ab3a3eedd5f339b42acdb312) | Human credential entry · Accounts client · public session result | `src/index.mjs` · js | Component source |

## App templates

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P3 | [apps/personal-template](https://github.com/CC-David-CC/personal-template/tree/b7c5259e4f0d34242cace8cc9f1fef23982ea3af) | Human-facing template with file hooks · starting material, not a completed end-user product | `index.mjs` · js | Source. No separate launcher in this manifest. |

## Communications

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P2 | [apps/rustirc](https://github.com/CC-David-CC/RustIRC/tree/a192061447538e0bd525d0eee3713dab32673a39) | Simulated IRC conversations in the browser. | `webos-demo.mjs` | Live browser simulation. [Galaxy S10+ workflow](https://github.com/CC-David-CC/RustIRC/blob/webos/phone-irc-simulation/docs/webos-qa/PHONE.md). |

## Craft shared source, assets and build tools

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P2 | [assets/craft-fonts](https://github.com/CC-David-CC/craft-fonts/tree/9ffb3a717e081a817470c5efe68fe314ca16c987) | Multiple Craft builds · explicit CRAFT_FONTS_DIR points here | `Cargo.toml` · cargo | Component source |
| P2 | [assets/craft-i18n](https://github.com/CC-David-CC/craft-i18n/tree/e56d26244bbac099bfd42e23fb12f78a4be418a7) | Multiple Craft builds · localization assets/source | `Cargo.toml` · cargo | Component source |
| P2 | [libraries/craft-libs](https://github.com/CC-David-CC/craft-libs/tree/94981849457596b032355f74144cdd91c04d5df5) | Used by multiple Craft apps · platform/atomic/doc/media/fonts/web-host and other crates · not just WordCraft | `Cargo.toml` · cargo | Component source |
| P2 | [libraries/egui](https://github.com/CC-David-CC/egui/tree/2d0ae4b4270e76c431fd62d3512237579ed6c26f) | Craft app rendering/UI dependency · browser/native targets | `Cargo.toml` · cargo | Component source |
| P2 | [tooling/craft-common-actions](https://github.com/storytold/craft-common-actions/tree/c8f4b6ec2a894285213c341611b6b023b0b3e469) | Build-time tooling · preserved workflow source does not authorize running publication jobs | `README.md` · cargo | Component source |
| P3 | [apps/pcbcraft-app](https://github.com/tangency-labs/pcbcraft-app/tree/35e03184c9e7e9673e0f832980a24b269a42749e) | Assembles the PCBCraft browser app and publishes the upstream Pages site | `assemble.sh` · pcb-web-package | Source. No separate launcher in this manifest. |

## Creative and media apps

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P3 | [apps/align](https://github.com/CC-David-CC/align/tree/24bf4ace3bc690261bff0d89a37ee9408d602764) | Measures video and audio sync offsets and exports timeline files. | `Cargo.toml` | Live · align |
| P3 | [apps/anicraft](https://github.com/CC-David-CC/anicraft/tree/b7549429a69e10521fdf078233a4e64b8829bc47) | Browser WASM · shared Craft formats/media/UI · file/host integration to qualify | `Cargo.toml` · craft-web | Live · anicraft |
| P3 | [apps/audio-editor](https://github.com/CC-David-CC/audio-editor/tree/6cec6674a0a1d442e44af076b2682b404074aa49) | Account WAV files · per-window frame · audio decode/export worker | `index.mjs` · js | Live · audio-editor |
| P3 | [apps/chromaforge](https://github.com/CC-David-CC/chromaforge/tree/a6d35a3777e2f01003144013be47f17b60f75676) | Edits and reopens photo catalogs. | `packaging/web/package.sh` | Live · chromaforge |
| P3 | [apps/chiralcraft](https://github.com/CC-David-CC/chiralcraft/tree/0a40e2edb5b8356fdfd4944e95d038f69f2e19c9) | Chemical structure editor · native Rust eframe workspace · WebOS browser and Files integration queued | `crates/chiralcraft-app/src/main.rs` · native | Source prepared · last in the integration queue. [Build and qualification scope](https://github.com/CC-David-CC/chiralcraft/blob/0a40e2edb5b8356fdfd4944e95d038f69f2e19c9/docs/webos-qa/INTEGRATION.md) |
| P3 | [apps/clothcraft](https://github.com/CC-David-CC/ClothCraft/tree/b82869da0358eae16a82b31c717a424327f268e6) | Browser garment and cloth design. | `Cargo.toml` | Live · clothcraft |
| P3 | [apps/cuepool](https://github.com/CC-David-CC/cuePool/tree/0379002fea037f1e7ae0b624b2191bb78daf24cd) | Show cue editing, preview and project files. | `Cargo.toml` | Live · cuepool |
| P3 | [apps/designcraft](https://github.com/CC-David-CC/designcraft/tree/cc32dbacb36278c0283538366db8d5a2dc522c16) | Browser WASM · shared Craft code/fonts · file/host integration to qualify | `apps/designcraft-web/Cargo.toml` · craft-web | Live · designcraft |
| P3 | [apps/diagrams-net](https://github.com/CC-David-CC/diagrams-net/tree/019db807059aeb1ed5d8ac0b4b12fb46aa891f49) | Account drawio files · per-window editor frame and file bridge | `index.mjs` · js | Live · diagrams-net |
| P3 | [apps/effectcraft](https://github.com/CC-David-CC/effectcraft/tree/5dd98eceb02b0c2557a4cbcf850342986799a0ca) | Browser WASM · shared Craft media/rendering code · file/host integration to qualify | `apps/effectcraft-web/Cargo.toml` · craft-web | Live · effectcraft |
| P3 | [apps/embroidery-studio](https://github.com/CC-David-CC/embroidery-studio/tree/c7476a36ea4e073317507cc7f5cfc60db060fc20) | Account project/machine files · local WASM editor build and frame/file bridge | `index.mjs` · js | Live · embroidery-studio |
| P3 | [apps/excalidraw](https://github.com/CC-David-CC/excalidraw/tree/c7a504dea1cc4529fcf71f982a9da3fbd9ab608f) | Account drawing files · browser React editor | `index.mjs` · js | Live · excalidraw |
| P3 | [apps/figcraft](https://github.com/CC-David-CC/figcraft/tree/db8862f37ffaaebe51bcdbd1ea042751a2ec1720) | Browser WASM · shared Craft code/fonts · file/host integration to qualify | `apps/figcraft-web/Cargo.toml` · craft-web | Live · figcraft |
| P3 | [apps/filmcraft](https://github.com/CC-David-CC/filmcraft/tree/b8bec7e92f1b85b6ffb6a6d84568d836e40fc4e7) | Browser WASM · shared Craft media code · file/host integration to qualify | `apps/filmcraft-web/Cargo.toml` · craft-web | Live · filmcraft |
| P3 | [apps/firecraft](https://github.com/CC-David-CC/FireCraft/tree/566cb826e6c16741145e419a37043f7e1604457c) | Browser editing for raster and vector graphics. | `Cargo.toml` | Live · firecraft |
| P3 | [apps/freedawm](https://github.com/CC-David-CC/FreeDAWm-upstream/tree/a469f3462ef72c16e6c5fbb6ffee2bb04cf70a6b) | Browser audio playback and editable project files. | `packaging/web/package.sh` | Live · freedawm |
| P3 | [apps/gusset-pattern-drafter](https://github.com/CC-David-CC/gusset-pattern-drafter/tree/6dd027ff5ff15038357c24e69fe981507e162982) | Sewing Pattern Drafter candidate · browser 2D drafting, 3D cloth preview and print exports · native .pdraft project | `drafter/pattern-drafter.html` · static JS and Three.js | Source prepared · WebOS packaging, account Files and phone layout queued. Standalone desktop passed. [Integration and device checks](https://github.com/CC-David-CC/gusset-pattern-drafter/blob/webos/integration/docs/webos-qa/INTEGRATION.md) |
| P3 | [apps/honeydew](https://github.com/CC-David-CC/honeydew/tree/25a83a3bf0cadbe966c94775bd596b85f2c2dbba) | Music sequencing with mobile-compatible project files. | `Trunk.toml` | Live · honeydew |
| P3 | [apps/humanmotioncraft](https://github.com/CC-David-CC/HumanMotionCraft/tree/f56aec8681eae9e764cd216b8c4eecbce443eff4) | Browser character posing and motion projects. | `Cargo.toml` | Live · humanmotioncraft |
| P3 | [apps/image-editor](https://github.com/CC-David-CC/image-editor/tree/5124a05c49b6b984677469513fa4e058ee1420a5) | Account image files · browser-local React/canvas processing | `index.mjs` · js | Live · image-editor |
| P3 | [apps/gpu-text](./gpu-text) | Signed launcher · one-CC prompt · private text worker through the shared coordinator. | `app.mjs`, WebOS viewer option `--gpu-text enabled` | The isolated pilot returned real GPU text and matched the charge in Ledger on desktop Chromium and Chrome on Android. |
| P3 | [apps/image-studio](./image-studio) | Signed launcher · one-CC image generation · private GPU worker through the shared coordinator. | `app.mjs`, WebOS viewer option `--image-studio enabled` | The isolated pilot returned a 512 px PNG and matched the charge in Ledger on desktop Chromium and Chrome on Android. The hosted manifest has the server adapter. |
| P3 | [apps/lemon-studio](https://github.com/CC-David-CC/Lemon-Studio/tree/5b0943d5eeaf88094413814d5f0257f77206a5a6) | Browser sequencer, audio samples and project files. | `package.json` | Live · lemon-studio |
| P3 | [apps/lightcraft](https://github.com/CC-David-CC/lightcraft/tree/585054909ef7cdcf4b8b93cb4878cf7b85da424e) | Browser WASM · shared Craft image code · file/host integration to qualify | `apps/lightcraft-web/Cargo.toml` · craft-web | Live · lightcraft |
| P3 | [apps/materialcraft](https://github.com/CC-David-CC/materialcraft/tree/1f712a9504ea8d6ac1f313b5507130a7512c21d5) | Browser WASM, native material graph editing, account storage and recovery | `apps/materialcraft-web/Cargo.toml` · craft-web | Live · materialcraft |
| P3 | [apps/mixstudio](https://github.com/CC-David-CC/MixStudio/tree/e2b2cb7a4924de41b7b6f526770fe16821ca6feb) | DJ mix timelines, linked audio and WAV export. | `Trunk.toml` | Live · mixstudio |
| P3 | [apps/narrator](https://github.com/CC-David-CC/webos-narrator/tree/6d35e7adf773d654a9281a44d2b141259f39ed4e) | Browser narration workspace. | `app.mjs` | Live · narrator |
| P3 | [apps/oxiguitar](https://github.com/CC-David-CC/oxiguitar/tree/5956d5dc7b33c2647769bca1ba15b882ff9aaea0) | Guitar score editing, playback and Guitar Pro files. | `Trunk.toml` | Live · oxiguitar |
| P3 | [apps/oxybrush](https://github.com/CC-David-CC/OxyBrush/tree/5a82df164adae0409136e4a3b5814a194bb6ed30) | Sculpting and editable 3D projects. | `index.html` | Live · oxybrush |
| P3 | [apps/paint-rs](https://github.com/CC-David-CC/paint.rs/tree/6cd0e8f241340c0108ac510d2a7bceb4b356de00) | Layered raster editing. | `app.mjs` | Live · paint-rs |
| P3 | [apps/paintcraft](https://github.com/CC-David-CC/PaintCraft/tree/f7da925856406b8c27d9c634661ad6500e6aa700) | Browser drawing and painting. | `app.mjs` | Live · paintcraft |
| P3 | [apps/photocraft](https://github.com/CC-David-CC/photocraft/tree/3c2f04c5e7b6fc55349b478f62c8f90d942c9011) | Browser WASM · shared Craft image/fonts · file/host integration to qualify | `apps/photocraft-web/Cargo.toml` · craft-web | Live · photocraft |
| P3 | [apps/picasso-suite](https://github.com/CC-David-CC/Picasso-Suite/tree/57362a8ee5df59aef2ef91aea42eb7bc5727b743) | Video editing and timeline projects. | `Trunk.toml` | Live · picasso-suite |
| P3 | [apps/pixelcraft](https://github.com/CC-David-CC/PixelCraft/tree/2a2915c75f8aba9a5d34032bc6343447ac1c8fbf) | Sprite editing, animation playback and PNG export. | `index.html` | Live · pixelcraft |
| P3 | [apps/pro-wave](https://github.com/CC-David-CC/Pro-Wave/tree/75073d2481e8cd3381005481fc10192f830bc379) | Music timelines, WAV assets and project files. | `Trunk.toml` | Live · pro-wave |
| P3 | [apps/procraft](https://github.com/CC-David-CC/procraft/tree/0f7ab249f09a1598c26ab7bf982da99937d44c60) | Layered browser painting and PNG export. | `index.html` | Live · procraft |
| P3 | [apps/retake](https://github.com/CC-David-CC/altered-audio-editor/tree/28bb2c83b061be4350997bf07dd2dd95fbeacd8a) | Audio editing and WAV export. | `package.json` | Live · retake |
| P3 | [apps/soundcraft](https://github.com/CC-David-CC/soundcraft/tree/92ded9fdd09337864d219b49823efcbfb7659d98) | Browser WASM · shared Craft audio/media code · file/host integration to qualify | `apps/soundcraft-web/Cargo.toml` · craft-web | Live · soundcraft |
| P3 | [apps/stitch-converter](https://github.com/CC-David-CC/stitch-converter/tree/a82ed8a1278039f0e10dd4519a57342b8ecd5c26) | Account SVG and stitch files · local conversion · separate SVG-editor workflow | `index.mjs` · js | Live · stitch-converter |
| P3 | [apps/subcraft](https://github.com/CC-David-CC/subcraft/tree/05723060bb4bc9727d74002f0f8f62be26170cbc) | 3D surface painting and project files. | `Cargo.toml` | Live · subcraft |
| P3 | [apps/suhina](https://github.com/CC-David-CC/suhina-daw/tree/da1dd3f33e98768c72a97a7e8f354c905d98c494) | Browser audio sequencing and project files. | `Cargo.toml` | Live · suhina |
| P3 | [apps/svg-editor](https://github.com/CC-David-CC/svg-editor/tree/420bd0e32977eb6824f2aa8b7f915a463c94f80b) | Account SVG files · per-window SVG-edit frame and file bridge | `index.mjs` · js | Live · svg-editor |
| P3 | [apps/texturecraft](https://github.com/CC-David-CC/texturecraft/tree/9ad00bf8220175ae203afb033fc34527a45f050e) | Browser WASM · painting/baking/rendering source · file/host integration to qualify | `apps/texturecraft-web/Cargo.toml` · craft-web | Live · texturecraft |
| P3 | [apps/tracedraw](https://github.com/CC-David-CC/tracedraw/tree/2157436781bd9cebfa457cbb30c1ba0e8d4e5b50) | Vector illustration and native drawing files. | `Cargo.toml` | Live · tracedraw |
| P3 | [apps/transit](https://github.com/CC-David-CC/transit/tree/436d3ed7116aad87f430479544d56275cbb7e097) | Audio import, session editing and WAV export. | `Cargo.toml` | Live · transit |
| P3 | [apps/vectorcraft](https://github.com/CC-David-CC/vectorcraft/tree/480d7edb9c56b8527f8ce3515fcbf32c6fc0de3d) | Browser WASM · shared Craft format/fonts · file/host integration to qualify | `apps/vectorcraft-web/Cargo.toml` · craft-web | Live · vectorcraft |

## Engineering and developer apps

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P3 | [apps/acad](https://github.com/CC-David-CC/acad/tree/71ee2f30d6e13496b90e9e2affda413ca381b0fb) | CAD Modeler · source-built OpenCascade rectangle workbench · guest and account projects | `npm run build:webos-source` · `webos/prepare-source-package.py` | Live · jsketcher · [Phone and desktop workflow](https://github.com/CC-David-CC/acad/blob/0c8d2aaee47ba262f150aa3d6901f6d5630373b3/docs/webos-qa/PHONE.md) |
| P3 | [apps/arduino-simulator](https://github.com/CC-David-CC/arduino-simulator/tree/48e47f1b528ff5a76855724d3d1ee932791fab23) | Account HEX files · AVR8js worker · pin/serial display | `index.mjs` · js | Live · arduino-simulator · [Galaxy S10+ workflow](https://github.com/CC-David-CC/arduino-simulator/blob/webos/phone-uno-files/docs/webos-qa/PHONE.md) |
| P3 | [apps/cadcraft](https://github.com/CC-David-CC/cadcraft/tree/e44d26945579273e3406eea8d4488c1e160de138) | Browser WASM · CAD drafting · account DXF files | `apps/cadcraft-web/Cargo.toml` · craft-web | Live · cadcraft · [Galaxy S10+ workflow](https://github.com/CC-David-CC/cadcraft/blob/bc898737a7acdaad80eb9f0efad2ddbf1d7fc448/docs/webos-qa/PHONE.md) |
| P3 | [apps/circuit-lab](https://github.com/CC-David-CC/circuit-lab/tree/b483667868437194257be78c411205846455efdd) | Account netlists · bounded local worker · retained restricted research runtime | `index.mjs` · js | Live · circuit-lab |
| P3 | [apps/circuitjs](https://github.com/CC-David-CC/circuitjs/tree/0098960ad7198fb729efb65d72ef72a483ac35bc) | Account circuit files · per-window CircuitJS frame | `index.mjs` · js | Live · circuitjs |
| P3 | [apps/data-explorer](https://github.com/CC-David-CC/data-explorer/tree/ef5fe15a0d15483cc9ac5c9ead96c0366244f9fd) | Account data/results files · browser DuckDB-WASM and Perspective workers · no separate DB server | `index.mjs` · js | Source. No separate launcher in this manifest. |
| P3 | [apps/digital-logic](https://github.com/CC-David-CC/digital-logic/tree/ee5340f81bff7dd4895ed0664273bdf78f17842d) | Account logic JSON files · browser DigitalJS graph/editor | `index.mjs` · js | Live · digital-logic |
| P3 | [apps/drakon-bash](https://github.com/CC-David-CC/drakon-bash/tree/cf02726c613ede13b2924a4cb7614a6b1bad277d) | DRAKON diagrams · generated Bash · account files | `app.mjs` · `webos-files.json` | Live · drakon-bash · [Phone and tablet workflow](https://github.com/CC-David-CC/drakon-bash/blob/285d9c8fa321511eeb16ece37ec671c1c52943c4/docs/webos-qa/PHONE.md) |
| P3 | [apps/drakon-javascript](https://github.com/CC-David-CC/drakon-javascript/tree/556bdf98757ffb7fbf9af48b873a8fc142b41ff9) | DRAKON diagrams · JavaScript modules · account files | `app.mjs` · `webos-files.json` | Live · drakon-javascript · [Phone and desktop workflow](https://github.com/CC-David-CC/drakon-javascript/blob/f14b0877ef3bd045ee18c3f0c3b48d945b46eeb6/docs/webos-qa/PHONE.md) |
| P3 | [apps/drakon-python](https://github.com/CC-David-CC/drakon-python/tree/77c1f11c40abeba9de071b2228387350e4f53660) | DRAKON diagrams · Python scripts · account files | `app.mjs` · `webos-files.json` | Live · drakon-python · [Phone and desktop workflow](https://github.com/CC-David-CC/drakon-python/blob/f112027384924525cac853c0ca4498b42a8a0b88/docs/webos-qa/PHONE.md) |
| P3 | [apps/electronics-design](https://github.com/CC-David-CC/electronics-design/tree/b71de8ea7407a30c71ba37a96b254c57abd7ad06) | Account design files · per-window upstream editor frame | `index.mjs` · js | Live · electronics-design |
| P3 | [apps/esp32sim](https://github.com/CC-David-CC/esp32sim/tree/e03de7f5813a9d820be90da9393438d64f2bab26) | Browser firmware simulator and project files. | `webos/README.md` | Live · esp32sim |
| P3 | [apps/fieldcraft](https://github.com/tangency-labs/fieldcraft/tree/b89311fca381752d871c2cd874128e79228b7e6b) | Modeler and solver with a Rust/WASM browser target | `apps/fieldcraft-web/Cargo.toml` · cargo | Live · fieldcraft |
| P3 | [apps/gcode-preview](https://github.com/CC-David-CC/gcode-preview/tree/703c2b44a106810b3e297a3a420b05e1d7c15b2c) | Account G-code files · browser worker/rendering | `index.mjs` · js | Live · gcode-preview |
| P3 | [apps/grid-tools](https://github.com/CC-David-CC/grid-tools/tree/cb3a5aefa1450c222ca4c8c5f4a583aa426a5012) | Grid.Space slicing and mesh editing · browser workers · guest and account project files | `index.mjs` · `prepare.py` | Live · kiri-moto, mesh-tool · [Kiri:Moto workflow](https://github.com/CC-David-CC/grid-tools/blob/2f6f3fc6bf782f54f98a8f0a5b8cfaa9541889d5/docs/webos-qa/PHONE.md) · [Mesh:Tool workflow](https://github.com/CC-David-CC/grid-tools/blob/1b892db9ccd158d647951a03b98a56599f5b346d/docs/webos-qa/MESH-TOOL.md) |
| P3 | [apps/hdl-workbench](https://github.com/CC-David-CC/verisim/tree/396ed7a9c12c5aea016988b1e51aa9859080e724) | Browser HDL design and simulation. | `index.html` | Live · hdl-workbench |
| P3 | [apps/jsketcher](https://github.com/CC-David-CC/jsketcher/tree/518a4666cfc5c94acb153f0cd315a2ca1625eb2f) | Standalone CAD browser build · OCCT interpreter dependency · integration separate from ACAD | `package.json` · cad | Standalone source |
| P3 | [apps/matcraft](https://github.com/CC-David-CC/matcraft/tree/f91d07b74a58b17a02850bbafde6fdaefe9072e6) | Edits and runs MATLAB-style scripts · account and guest M files · touch editor and full Studio | `Cargo.toml` · Rust/WASM | Live · matcraft · [Phone workflow](https://github.com/CC-David-CC/matcraft/blob/fbc48ea0be66eec4d71010b38760bbd8480fb011/docs/webos-qa/PHONE.md) |
| P3 | [apps/mathcraft](https://github.com/CC-David-CC/mathcraft/tree/f983f10c2a95d61b8efa0b02ef94fdb083a4d742) | Octave lab and editable workspace files. | `app.mjs` | Live · mathcraft · [Phone workflow](https://github.com/CC-David-CC/mathcraft/blob/778c6daa8191f23e2932d36a2ea58c4cb5af1519/docs/webos-qa/PHONE.md) |
| P3 | [apps/mathcraft2](https://github.com/CC-David-CC/MathCraft-upstream/tree/06ce75d2c9712169cb2a801becb2945eb135b45c) | Computational notebook editing and execution. | `Cargo.toml` | Live · mathcraft2 · [Phone workflow](https://github.com/CC-David-CC/MathCraft-upstream/blob/06ce75d2c9712169cb2a801becb2945eb135b45c/docs/webos-qa/PHONE.md) |
| P3 | [apps/microduck](https://github.com/CC-David-CC/microduck/tree/daabd956b96fe93a1bead77cdf23b1f7c770c417) | Account project files · MuJoCo/ONNX inputs · browser worker/rendering | `index.mjs` · microduck | Source. No separate launcher in this manifest. |
| P3 | [apps/notebook](https://github.com/CC-David-CC/notebook/tree/8d4b8a873d401411a61514a57fd04107375c4867) | Account notebook/text files · browser Python kernel/worker · optional guest terminal is separate | `index.mjs` · notebook | Live · notebook |
| P3 | [apps/opencadstudio](https://github.com/CC-David-CC/OpenCADStudio/tree/860481708ca81e1631a712a04802f589b1ac2d46) | Browser CAD editing. | `WebOS.Trunk.toml` | Live · opencadstudio |
| P3 | [apps/opencharts](https://github.com/dylanpersonguy/OpenCharts/tree/399e27538d8150796571dbdecbe920a54b771de4) | Independent charting application source. | `package.json` | Source. No separate launcher in this manifest. |
| P3 | [apps/pcb-design](https://github.com/CC-David-CC/pcb-design/tree/1dee68bb31ae678c395fce3a4e2dc56fd773dc01) | Node prototype only · browser app and complete dependency notices absent | `package.json` · prototype | Source. No separate launcher in this manifest. |
| P3 | [apps/pcbcraft](https://github.com/CC-David-CC/pcbcraft/tree/63fc53ad7a94e6163213fa9828f837cc2d85fcac) | Board editor and command-line interface with a Rust/WASM browser target | `apps/pcbcraft-web/Cargo.toml` · cargo | Candidate · pcbcraft |
| P3 | [apps/scene-viewer](https://github.com/CC-David-CC/scene-viewer/tree/78c066181a883a49894ad624376ba87903ca1f7c10a2b5163cb5227c799d8c0f) | PlayCanvas viewer for GLB, glTF and Gaussian PLY in Files | `npm run build` · `--scene-viewer-site` | Candidate · scene-viewer |
| P3 | [apps/splat-studio](https://github.com/CC-David-CC/splat-studio/tree/7622eb659b9176031f797ea150960e309322ef68aab907c661bb6f5d31864057) | SuperSplat editing, .ssproj persistence and clean PLY export | `npm run build` · `--splat-studio-site` | Candidate · splat-studio |
| P3 | [apps/robot-workbench](https://github.com/CC-David-CC/robot-workbench/tree/e2716bc3f64cbbd4dcae590fc6ee1f76ad45abb0) | Simulated SO-ARM102 posing alongside a board GLB | `npm run build` · `--robot-workbench-site` | Candidate · robot-workbench |
| P3 | [apps/pico-simulator](https://github.com/CC-David-CC/pico-simulator/tree/32afc75ad8f118342e9c8952ccf16bb328c6282a) | Account firmware files · browser worker · simulated hardware/serial | `index.mjs` · js | Live · pico-simulator · [Galaxy S10+ workflow](https://github.com/CC-David-CC/pico-simulator/blob/webos/phone-blink-and-files/docs/webos-qa/PHONE.md) |
| P3 | [apps/replicad](https://github.com/CC-David-CC/replicad/tree/ac2f0290fe0870cf479dc1d8208dd6b62353eb4a) | Account source/model files · app-owned worker and independent kernel | `index.mjs` · js | Live · replicad |
| P3 | [apps/riscv-rust](https://github.com/CC-David-CC/riscv-rust/tree/7d23dfa90b56f03aa43a479793e9cb83d2707919) | Browser RISC-V machine simulator and image files. | `webos/README.md` | Live · riscv-rust |
| P3 | [apps/sketchcraft](https://github.com/CC-David-CC/sketchcraft/tree/30c85a691c54f6906a947d36e130fb7d3ea8e89e) | React/Vite and Rust/WASM modeling, account storage and scoped operations | `app/index.html` · native | Live · sketchcraft |
| P3 | [apps/softfpga](https://github.com/CC-David-CC/softfpga/tree/eaf3f6ecc72286617ab6a4344ab27f2e1b54fdef) | Browser FPGA simulation. | `index.html` | Live · softfpga |
| P3 | [apps/solidcraft](https://github.com/CC-David-CC/solidcraft/tree/789fce1bf17145b4086a175f552ce268c846f784) | Browser WASM, native parametric modeling, account storage and scoped operations | `apps/solidcraft-web/Cargo.toml` · craft-web | Live · solidcraft |

## Games and interactive activities

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P4 | [apps/chess-study](https://github.com/CC-David-CC/chess-study/tree/6de033ec21aa9a9c4ee0aaf1349f8c01d6eb6526) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · chess-study |
| P4 | [apps/clockwork-quest](https://github.com/CC-David-CC/clockwork-quest/tree/6ecb1a4e6a4df03ee3edd40b168dc5da371a9825) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · clockwork-quest |
| P4 | [apps/clockwork-room](https://github.com/CC-David-CC/clockwork-room/tree/73c29d3f5477e563b22d6ef5469077322ddc4b53) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · clockwork-room |
| P4 | [apps/crystal-defense](https://github.com/CC-David-CC/crystal-defense/tree/03d6d2eb9fc9a7905d47688a5b382d9a2e414cc1) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · crystal-defense |
| P4 | [apps/drone-circuit](https://github.com/CC-David-CC/drone-circuit/tree/653f3e3fab933313e7fe0ef0bd3cee4da972dc1a) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · drone-circuit |
| P4 | [apps/expression-puppet](https://github.com/CC-David-CC/expression-puppet/tree/9b42fa4cde8c315bc53f6c22e0d612bd9d99db18) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · expression-puppet |
| P4 | [apps/falling-blocks](https://github.com/CC-David-CC/falling-blocks/tree/7d5446b82c607c46e84ef2ddf4df03caf0836e74) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · falling-blocks |
| P4 | [apps/garden-defense](https://github.com/CC-David-CC/garden-defense/tree/81969906dd731c1d23b0f515440e6816ae838e29) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · garden-defense |
| P4 | [apps/gravity-pinball](https://github.com/CC-David-CC/gravity-pinball/tree/2120206d67fd73e306118201ed4dc555d22bf117) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · gravity-pinball |
| P4 | [apps/kinetic-relay](https://github.com/CC-David-CC/kinetic-relay/tree/dfa58d3032fcc7332b861da9d05f263990c883e0) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · kinetic-relay |
| P4 | [apps/lantern-leap](https://github.com/CC-David-CC/lantern-leap/tree/f40eb80b910af2d4eeb456164762d413bca632e9) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · lantern-leap |
| P4 | [apps/marble-works](https://github.com/CC-David-CC/marble-works/tree/ecba334c74e55b8f7440a73232666be2d091ee22) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · marble-works |
| P4 | [apps/memory-garden](https://github.com/CC-David-CC/memory-garden/tree/3e44eb02768f22bd1b9b309408abd70c169fa7f7) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · memory-garden |
| P4 | [apps/orbital-courier](https://github.com/CC-David-CC/orbital-courier/tree/1f0ea71f0606b2221f5969b77af9759914d631e6) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · orbital-courier |
| P4 | [apps/owl-companion](https://github.com/CC-David-CC/owl-companion/tree/b24e1743d16e9c0f9927a009dd3b0b86aa742857) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · owl-companion |
| P4 | [apps/physics-playground](https://github.com/CC-David-CC/physics-playground/tree/286858922b296dc9f704d8bc039ce9d52081d9ed) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · physics-playground |
| P4 | [apps/pocket-golf](https://github.com/CC-David-CC/pocket-golf/tree/737912f43fa5b2c7cdf12f9b938a53ebf34ee9ad) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · pocket-golf |
| P4 | [apps/pocket-rally](https://github.com/CC-David-CC/pocket-rally/tree/1c45238deac00386df16819438e18cde9735b88f) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · pocket-rally |
| P4 | [apps/reactive-control-desk](https://github.com/CC-David-CC/reactive-control-desk/tree/9f3561bb23dbb42278c3dbbb5850ed28259c8325) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · reactive-control-desk |
| P4 | [apps/rhythm-garden](https://github.com/CC-David-CC/rhythm-garden/tree/eaaf7bef069969cf703d9302bc57a24b160b1c25) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · rhythm-garden |
| P4 | [apps/sky-courier](https://github.com/CC-David-CC/sky-courier/tree/5612cfd20310f4950f48b400ed64ac6a89cb11b7) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · sky-courier |
| P4 | [apps/sling-targets](https://github.com/CC-David-CC/sling-targets/tree/4f576d2bc1f0ed71d7515ea04da6be0662758306) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · sling-targets |
| P4 | [apps/snake-garden](https://github.com/CC-David-CC/snake-garden/tree/9c8a57b0208f682361759801c67c9bd5b7666f79) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · snake-garden |
| P4 | [apps/solitaire](https://github.com/CC-David-CC/solitaire/tree/fdd6c008f6b3e17e01688421603168efbd6f17c0) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · solitaire |
| P4 | [apps/stack-balance](https://github.com/CC-David-CC/stack-balance/tree/75849862dcc4cbd06e7f56250b2d0c4d9b74af16) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · stack-balance |
| P4 | [apps/story-cards](https://github.com/CC-David-CC/story-cards/tree/e7fae3146a1bf95a380533306cfd5c183a1e474f) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · story-cards |
| P4 | [apps/tabletop-bot-arena](https://github.com/CC-David-CC/tabletop-bot-arena/tree/87807ed19e3aea3f33146b2e1d57f4a1e4206e39) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · tabletop-bot-arena |
| P4 | [apps/target-garden](https://github.com/CC-David-CC/target-garden/tree/e56eba10aab829c788374b5a25d1aa6f5ef7c5b6) | Human browser activity · Runtime lifecycle · existing account-file save/progress hooks | `index.mjs` · js | Live · target-garden |

## Games shared code

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P4 | [libraries/learning-game-core](https://github.com/CC-David-CC/learning-game-core/tree/a1f3db3987fa0a89aad6eab359d90c9f49f24454) | Source dependency of planned game cores · no user window | `core.mjs` · model | Component source |

## Learning and practice

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P2 | [apps/i-success](https://github.com/CC-David-CC/i-success/tree/a2cc1582f55c33d642dbe8d7fec8b8d23678221b) | Browser practice activities. | `Cargo.toml` | Live · i-success |

## Office and document apps

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P2 | [apps/deckcraft](https://github.com/CC-David-CC/deckcraft/tree/5a3c26a37576ce08b7d8943eb652b284c011c2ac) | Browser WASM app · shared Craft host crate/fonts · explicit file and document-operation integration on our branch | `apps/deckcraft-web/Cargo.toml` · craft-web | Live · deckcraft |
| P2 | [apps/document-editor](https://github.com/CC-David-CC/document-editor/tree/152a8acbe9074c924a3dd23abedaa509ca1bb2b6) | Account file JSON documents · PDF export and PDF Viewer launch · existing browser host | `index.mjs` · js | Source. No separate launcher in this manifest. |
| P2 | [apps/gridcraft](https://github.com/CC-David-CC/gridcraft/tree/757b11dce199db8b953363ad847cf45a36cd2687) | Browser WASM app · shared Craft code/fonts · host/account-file integration still to qualify | `apps/gridcraft-web/Cargo.toml` · craft-web | Live · gridcraft |
| P2 | [apps/lovecraft](https://github.com/CC-David-CC/LoveCraft/tree/47d45201b1d07c225c28a287d91806866b09c090) | Browser-local writing workspace. | `packaging/web/package.sh` | Live · lovecraft |
| P2 | [apps/mailcraft](https://github.com/CC-David-CC/mailcraft/tree/061ef3e20940622f04c749d082f71bdc7223ab9a) | WebOS sign-in, JMAP mailbox and server-enforced mail grants. | `packaging/web/package.sh` | Live for approved mailboxes |
| P2 | [apps/metriccraft](https://github.com/CC-David-CC/metriccraft/tree/01184010d6f6a78404a36bb4142e61b597206089) | Report editor, data imports and editable report files. | `Cargo.toml` | Live · metriccraft · [Galaxy S10+ evidence](https://github.com/CC-David-CC/desktop/blob/webos/metriccraft-status-layout/active-system/webos-app-bridges/metriccraft/docs/webos-qa/PHONE.md) |
| P2 | [apps/notecraft](https://github.com/CC-David-CC/notecraft/tree/8a72dae6838966a21b7351804947d1d5aac53e05) | Notebook and note editing. | `app.mjs` | Live · notecraft |
| P2 | [apps/pdf-viewer](https://github.com/CC-David-CC/pdf-viewer/tree/dbf0ddebd75323e7f00311d5f7dfe7bcefb3ff9c) | Account files · browser rendering · PDF.js dependency · existing browser host | `index.mjs` · js | Source. No separate launcher in this manifest. |
| P2 | [apps/pdfcraft](https://github.com/CC-David-CC/pdfcraft/tree/1eab1a0327a9c37372b970ebbd09c7b0c8ae56d8) | Native browser PDF engine · shared account Storage · Desktop document activation · account-scoped recovery/preferences | `webos/build.py` · craft-web | Live · pdfcraft |
| P2 | [apps/projectcraft](https://github.com/CC-David-CC/projectcraft/tree/d09ff92f21bdbdcf33e4f461c3f036faacb97313) | Project planning and editable project files. | `Cargo.toml` | Live · projectcraft · [Galaxy S10+ evidence](https://github.com/CC-David-CC/desktop/blob/webos/projectcraft-phone-files/active-system/webos-app-bridges/projectcraft/docs/webos-qa/PHONE.md) |
| P2 | [apps/scriobh](https://github.com/CC-David-CC/scriobh/tree/afc3feb3038781dc723d9342459d813d44fbf2eb) | Ordered Markdown writing projects with browser SQLite. | `Makefile` | Live · scriobh |
| P2 | [apps/spreadsheet](https://github.com/CC-David-CC/spreadsheet/tree/10f7c5b7ea2863fe4b4bdbafd8b9c60fcf6aab80) | Account files · XLSX worker · CSV import/export · existing browser host | `index.mjs` · js | Source. No separate launcher in this manifest. |
| P2 | [apps/textcraft](https://github.com/CC-David-CC/textcraft/tree/aee7b371daa2320d7026d1216c7c50a06ddaf1b9) | Plain-text and Markdown editing and encoding-preserving saves. | `Cargo.toml` | Live · textcraft · [Galaxy S10+ evidence](https://github.com/CC-David-CC/textcraft/blob/webos/phone-files-evidence/docs/webos-qa/PHONE.md) |
| P2 | [apps/wordcraft](https://github.com/CC-David-CC/wordcraft/tree/ddbef623161c88e1e6aa575d8684f9643fbef39d) | Browser WASM app · shared Craft crates/fonts · WebOS file/operation integration on our branch | `webos/build.py` · craft-web | Live · wordcraft |
| P3 | [apps/prosecraft](https://github.com/CC-David-CC/ProseCraft/tree/f33335573c63509b9f22de22ade87a02d588bac6) | Novel-writing editor · outlines, chapters, scenes and publishing · browser vault and project backups | `src/routes/+page.svelte` · SvelteKit static build | Source prepared · queued at the end for scoped My files and phone checks. [Standalone browser baseline](https://github.com/CC-David-CC/ProseCraft/blob/webos/integration/docs/webos-qa/INTEGRATION.md) |

## Optional execution environments

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P3 | [apps/browser](https://github.com/CC-David-CC/browser/tree/09a4d57fde2ae5d4ecf9c4d62a7764994546a994) | Worker engine · guest downloads to account files · separately owned authenticated network relay and policy | `index.mjs` · gecko | Source. No separate launcher in this manifest. |
| P3 | [apps/linux](https://github.com/CC-David-CC/linux/tree/27b01eb5c4a66e559d6c90da82cd4def2770b5b4) | v86 worker · temporary guest filesystem · optional guest networking server · distinct from account storage | `assets/desktop/guest-worker-client.mjs` · guest | Source. No separate launcher in this manifest. |
| P3 | [apps/linux-x11](https://github.com/CC-David-CC/linux-x11/tree/f76c5e19c0b53a689ecb9668c25a1e6923ec0c54) | Browser Linux X11 guest. | `app.mjs` | Live · linux-x11 |
| P3 | [apps/terminal](https://github.com/CC-David-CC/terminal/tree/ab5dfe145b6882f804beb939bfc110fce550262b) | Browser xterm.js · host-provided guest PTY · explicit file copies · no server shell | `index.mjs` · js | Live · terminal |

## Optional platform services and policy

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P3 | [platform/publication](https://github.com/CC-David-CC/publication/tree/d16fbb2fb4e7df64ec4813b1491f79bdb86c592d) | Chat/Chess history and registry source · separate from signaling · interface port pending | `src/webos_publication/__init__.py` · python | Component source |
| P3 | [platform/rendezvous](https://github.com/CC-David-CC/rendezvous/tree/ffdc50e680d57a637ec32f2d2e3a5a6e86623716) | Lease registry · signed protocol · optional WebSocket/TURN support · not required for files/desktop | `src/steward/__init__.py` · python | Component source |

## Planned game cores

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P4 | [apps/fraction-farm](https://github.com/CC-David-CC/fraction-farm/tree/5558c9adcdbc8eb3ce2cd67669a9bb3859610a6a) | Shared learning-game-core dependency · no desktop view | `model.mjs` · model | Live · fraction-farm |
| P4 | [apps/market-math](https://github.com/CC-David-CC/market-math/tree/2c2e56476c604c99f546e9c8f264fe42fd879882) | Shared learning-game-core dependency · no desktop view | `model.mjs` · model | Live · market-math |
| P4 | [apps/math-path](https://github.com/CC-David-CC/math-path/tree/bae89640abef45d0a7d65d704d754ed9d40e1a68) | Shared learning-game-core dependency · no desktop view | `model.mjs` · model | Live · math-path |
| P4 | [apps/pocket-conquest](https://github.com/CC-David-CC/pocket-conquest/tree/823a51dbe62121f39c2af2f09cb052acb3b85abd) | Shared learning-game-core dependency · no desktop view | `model.mjs` · model | Live · pocket-conquest |
| P4 | [apps/rule-detective](https://github.com/CC-David-CC/rule-detective/tree/0a6c3dde341e48e7c9e82116d86d810d96c8dac9) | Shared learning-game-core dependency · no desktop view | `model.mjs` · model | Live · rule-detective |
| P4 | [apps/tile-islands](https://github.com/CC-David-CC/tile-islands/tree/c297890852dfcd77b412d6a8e92549d1ae3a4592) | Shared learning-game-core dependency · no desktop view | `model.mjs` · model | Live · tile-islands |
| P4 | [apps/word-weaver](https://github.com/CC-David-CC/word-weaver/tree/c3fc00c1e8eec75a7ab0ca20a172b806e70caf8d) | Shared learning-game-core dependency · no desktop view | `model.mjs` · model | Live · word-weaver |

## Shared browser tools and engines

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P1 | [libraries/codemirror](https://github.com/CC-David-CC/codemirror/tree/1ad4f9a2176e62a1c3e26e05bbab0daaddbf57a0) | Lazy host tool · browser editor instances · no standalone window | `index.mjs` · js | Component source |
| P1 | [libraries/zip](https://github.com/CC-David-CC/zip/tree/c55e2e4ad840a055c61fb2c5ea328bb7723483f0) | Host tool · bounded browser ZIP create/extract · no standalone window | `index.mjs` · js | Component source |
| P2 | [engines/ffmpeg](https://github.com/CC-David-CC/engine-ffmpeg/tree/f076ef7e2a765721c9e858bf6c737f0d0c5391bb) | On-demand host tool · caller-owned browser WASM worker · no standalone app or server service | `index.mjs` · js | Component source |
| P2 | [libraries/echarts](https://github.com/CC-David-CC/echarts/tree/00073db60a098c5b567c2de788e52c71cb481dea) | Lazy library · consuming app owns data and view | `index.mjs` · js | Component source |
| P2 | [libraries/mermaid](https://github.com/CC-David-CC/mermaid/tree/21d0736b0fe7d266649ef3f951c688602ab37e9b) | Lazy library · browser caller-owned rendering · no standalone window | `index.mjs` · js | Component source |
| P2 | [libraries/pdfme](https://github.com/CC-David-CC/pdfme/tree/d92b28b8c14477c483c429feff1f55693ccc71b4) | Lazy library · consuming app supplies document data and output | `index.mjs` · js | Component source |
| P2 | [libraries/plotly](https://github.com/CC-David-CC/plotly/tree/ec47dcd4db61d2a3dde87e431ff9c38545cb9965) | Lazy library · consuming app owns data and view | `index.mjs` · js | Component source |
| P2 | [libraries/tone](https://github.com/CC-David-CC/tone/tree/db31ef6db34249c0f61d0a592b692340f4da62d8) | Lazy host tool · browser user-gesture audio context · consuming app owns nodes | `index.mjs` · js | Component source |
| P2 | [libraries/wavesurfer](https://github.com/CC-David-CC/wavesurfer/tree/1554e70ffebfc9060bf0c73c2a054d24a6d80c71) | Lazy host tool · consuming app owns view/lifecycle · no standalone window | `index.mjs` · js | Component source |
| P3 | [engines/onnx-runtime](https://github.com/CC-David-CC/engine-onnx-runtime/tree/2152e0412e8152bb75cc71a86aaef7d4293045a8) | Optional lazy engine · model supplied by consumer · no shared-copy consumer integrated | `index.mjs` · js | Component source |
| P3 | [engines/opencascade-js](https://github.com/CC-David-CC/engine-opencascade-js/tree/3adbbc6691b9ff5a40132e36522d335abe84ecd9) | Lazy host tool · browser WASM/worker module · Replicad and JSketcher use separate kernels | `index.mjs` · js | Component source |
| P3 | [engines/speech](https://github.com/CC-David-CC/engine-speech/tree/5e65c9a22b8de9865dedd96a00505e07bc917601) | Microphone/browser worker · pinned local models · user permission · current desktop integration not enabled | `client.mjs` · speech | Component source |
| P3 | [libraries/gltf-transform](https://github.com/CC-David-CC/gltf-transform/tree/eacdc40c223175a275b534d58d59e3de7e356945) | Lazy host tool · caller-owned documents · external resources must use authorized files | `index.mjs` · js | Component source |
| P3 | [libraries/maplibre](https://github.com/CC-David-CC/maplibre/tree/66a2fc39deb2fd45d813cfa69f4bf3421c9dae59) | Optional lazy library · consumer supplies map/data policy · no standalone app | `index.mjs` · js | Component source |
| P3 | [libraries/tanstack-virtual](https://github.com/CC-David-CC/tanstack-virtual/tree/2d36b30045bc258da1cb5caced35cfaca40850c5) | Optional lazy library · no shared-copy consumer integrated · no standalone app | `index.mjs` · js | Component source |
| P3 | [libraries/transformers](https://github.com/CC-David-CC/transformers/tree/b122b539a116b63964c95a7fee69914a3ea41067) | Optional lazy library · consumer must provide local models · remote model fallback disabled | `index.mjs` · js | Component source |
| P3 | [libraries/trystero](https://github.com/CC-David-CC/trystero/tree/7bac5673e32a6bf1665d30a9aee494ced8cdea82) | Explicit consumer signaling/connection policy required · no app uses shared copy by default | `index.mjs` · js | Component source |
| P3 | [libraries/webtorrent](https://github.com/CC-David-CC/webtorrent/tree/a53c2caf06b694ffbd550abf57c9a7a2df86a1dd) | Explicit trackers/authorization/transport required · no default peer transfer | `index.mjs` · js | Component source |
| P3 | [libraries/yjs](https://github.com/CC-David-CC/yjs/tree/8cb9c3b76b539ad5c8489bed4b572dabc63eb23e) | No transport, persistence or authorization provided by this copy · no current shared-copy consumer | `index.mjs` · js | Component source |

## Shared native and guest engines

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P3 | [engines/manifold](https://github.com/CC-David-CC/engine-manifold/tree/4f7e212191d0756428a44927ef82828243a2f23c) | C++/Python/JS-WASM build · CAD dependency · no user window | `CMakeLists.txt` · native | Component source |
| P3 | [engines/occt-interpreter](https://github.com/CC-David-CC/engine-opencascade/tree/1a3fe7de54bd1449f99682bdcce7588be91a38a2) | Container/OCCT source input and JS wrapper · separate from generic OpenCascade.js | `Dockerfile` · native | Component source |
| P3 | [engines/smlib-wasm](https://github.com/CC-David-CC/engine-smlib-wasm/tree/1ffd5708dd19bc10525dc3c99e6cf0019f41ff77) | Emscripten build of USD-BRep/SMLib · CAD worker boundary | `src/api.mjs` · native | Component source |
| P3 | [engines/usd-brep](https://github.com/CC-David-CC/engine-usd-brep/tree/3fd5b9548d19aa8c12c29bc9637a96d42a06f8a5) | Native build/toolchain · optional CAD engine dependency | `BUILDING.md` · native | Component source |
| P3 | [engines/v86](https://github.com/CC-David-CC/engine-v86/tree/9019aa65bf60578fb342830b36315e466d39fb51) | Browser WASM/JIT plus firmware · optional Linux dependency only | `Makefile` · native | Component source |
| P3 | [libraries/winit](https://github.com/UCS-Care-Group/winit/tree/758a50e35a928dbf72bf05ae91f12fee7a540a83) | Native and browser windowing dependency. | `Cargo.toml` | Component source |

## Unused legacy source

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P5 | [legacy/rooms](https://github.com/CC-David-CC/rooms/tree/23228947bf72f166937327ccd9faa8f0ba3eab30) | User-confirmed old code · no current service, listener or app dependency | `README.md` · historical | Component source |

## Weather and maps

| Priority | Source at selected commit | Interface or dependency | Entry or build input | Release status |
| --- | --- | --- | --- | --- |
| P2 | [apps/earthcraft](https://github.com/CC-David-CC/EarthCraft/tree/2cc8cc68ba478c6387c7892439f671cf3b343d68) | Globe viewer, geographic annotation and KML/KMZ files. | `Trunk.toml` | Live · earthcraft |
| P2 | [apps/isobar](https://github.com/CC-David-CC/isobar/tree/f208f1128f3997d43cb751a96fe259e7bef8a36c) | Browser weather maps. | `WEBOS.md` | Live · weather-maps |
| P2 | [apps/pohoda](https://github.com/CC-David-CC/pohoda/tree/f76f997926c330a2c5bf6065896d33cf1cdf2033) | Browser forecast UI and Weather service. | `WEBOS.md` | Live · weather |
