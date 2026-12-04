# Property turnover on ksu.codes

Field Service owns the assigned visit. Property Management owns the unit. Turnover links the two, holds the photos and review history, and writes the approved report to the manager’s WebOS Files.

## Prepare the visit

1. In Field Service, open the saved project and assign the scheduled visit to the worker in **Team visits**.
2. In Turnover under **Apps → Management**, choose **Set up a turnover**. Select the assigned visit, the Property Management portfolio and its unit, then choose **Assign unit to visit**. The worker now sees the job title and unit on opening Turnover.

## Record the work on a phone

1. Open **Apps → Management → Turnover** and check the unit at the top. Choose a room and tap **Take before photo**. Use the camera shutter and confirm the picture. **Photo submitted** confirms receipt.
2. If the app shows **Queued on this phone**, return to Turnover on the same phone and account and tap **Retry photo**. The queue survives closing the window. A retry checks whether the server already holds the original.
3. On that item, tap **Take after photo**. Use **Edit item** to add a completion note and mark the work complete. For a separate outstanding issue, choose its room, describe it and tap **Add open issue**.
4. Tap **Submit for review**. If the manager returns an item, read the correction, edit the item and submit again. Room corrections carry through to existing photos.

## Review and save

Open the turnover as its manager. **View before photo** and **View after photo** show the original evidence. Use **Return item** to request a specific correction. Once satisfied, choose **Approve report**, then **Save PDF to Files**. Open Files, go to Documents and double-click the saved PDF. The report groups items by room and includes the worker, approver, timestamps, before and after labels, completion notes and outstanding issues.

## Measured on December 4, 2026

| Check | Observed on ksu.codes |
| --- | --- |
| Existing assigned visit | Four taps reached the visit in Field Service. Its available actions were Refresh assignments and Complete visit. The worker had no photo submission action there. |
| First submitted photo | Seven taps from the signed-in desktop on a physical Galaxy S10+. The camera test used Apps → Office → Turnover, followed by room → Take before photo → shutter → confirm. The current three-tap launch path is Apps → Management → Turnover. Sign-in and the manager’s one-time setup are outside that count. |
| Repeated data entry | The worker entered the job, property and unit zero times. The room carried to the after photo and the report. A deliberate wrong room was corrected once after the manager returned the item. |
| Upload recovery | An interrupted after photo stayed queued across closing and reopening the app. A subsequent upload reached the server and its acknowledgement was lost. Reopening and retrying confirmed the same original, sent zero additional photo bodies and left one after photo. |
| Manager to finished PDF | After opening the corrected submission, six actions covered viewing and closing each original, approving and saving. Approval and PDF export took two of those actions. |
| Saved result | Files reopened the one-page PDF in PdfCraft. It contained two upright photos under Kitchen, the completion note and one open Hallway issue. A separate unassigned account received HTTP 403 for both the report and original photo. The second unit had no turnover. |

The test used CompanyCam’s documented project-photo report as its benchmark. CompanyCam’s workflow lets the user add photos and sections to a report and export it. The tested WebOS workflow carries the approved room groupings and already submitted photos into the PDF without asking the manager to select them again. The tap counts above were measured on WebOS. [CompanyCam report workflow](https://help.companycam.com/en/articles/17339716-creating-a-report-using-documents)
