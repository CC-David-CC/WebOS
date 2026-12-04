# Surveys local review

CC-David-CC/surveys imports src/survey and the MIT license from HeyPuter/everything at 4942b165249ac1bec4109063cee242824877309e. Use `git ls-tree HEAD apps/surveys platform/desktop` for the selected app and launcher pins. Its own manifest and build live in apps/surveys. The component packages the native form designer, preview and runtime answer validator. Its .survey project contains the editable design, embedded logo and local response history. Files routes that suffix to Surveys. The existing WebOS binary-studio document host supplies the picker, accepted-revision binding, conflict handling and guest lifetime. Its scoped editor storage script isolates the builder’s UI preferences. A live session check runs when accepting a response from the UI or app command.

## Build and test

Use the Records review's Node and loopback environment. From the root of the parent checkout run the following commands.

```bash
(cd apps/surveys && npm ci --no-audit --no-fund && npm test -- --maxWorkers=2 --testTimeout=30000)
node scripts/build_browser_project.mjs apps/surveys
node scripts/build_viewer.mjs --profile files-preview --surveys-site apps/surveys/dist --output ../surveys-review
node --test tests/{office-file-associations,editor-save-names,scoped-editor-storage}.test.mjs apps/files/tests/*.test.mjs platform/desktop/tests/{craft-menu,cad-file-launch,account-document-hosts}.test.mjs
```

The first command installs the independent lock and runs the app's tests. The packaging script invokes its npm build, checks the source revision, and inventories dist. The viewer also packages scoped-editor-storage.js for the classic script reference in the editor’s HTML. The browser project uses no public respondent page or collector. The external collector worker and its public links, QR distribution, email, and AI-assisted form generation are separate service candidates.

## Physical phone replay

1. Sign in on the tester's isolated desktop. Open Management → Records & Reporting → Surveys. Enter a title, tap Add question and select Short answer. Enter a question. Tap Preview, type an answer and finish the preview. Close Preview and check that the response count is zero.
2. Save as a new name without an extension. Close the window. Start a fresh session with the same account, open the .survey file in My files, tap Record response and complete the form. Inspect Responses (1). Try Save as using an occupied project name, check the conflict and then use Save. Reopen from a fresh sign-in and compare the response text.
3. Use a new guest tab. Design and preview another question. Verify that finishing the preview records nothing and that Record response is absent. Save as, close and reopen through My files. Confirm that the first owner's file is absent. Close the guest tab and verify that a fresh guest has no saved survey.
4. Record the portrait viewport, keyboard and picker reachability, browser version and screenshots. Desktop Chromium also invokes the response command as a guest and verifies rejection at the app and editor boundaries.
