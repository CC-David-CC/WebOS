# LoveCraft on the WebOS desktop

Open a manuscript from Files. On a small screen, tap Chapters and choose a scene. Editable files save automatically after a pause in typing. Further writes may be spaced up to 15 seconds apart. With a keyboard, Ctrl+S requests an immediate save. Wait for Saved beside the filename before closing. Opening the library directly uses browser storage shared by people using that browser profile. Export backup saves a separate copy in Files. It leaves the open manuscript and any unsaved edits in place.

If saving fails, download the unsaved copy before closing. A backup needs a different filename from the open manuscript. Reopen the latest copy from Files before reconciling competing edits. Desktop checks for pending writes and late edits when preparing guest files for transfer.

## Desktop preview checks

Run `node --test tests/workspace-frame-documents.test.mjs` for the document bridge. The browser preview used Chromium on Linux with WebGL 2 on an NVIDIA RTX PRO 6000 and with SwiftShader. Guest tests opened a manuscript, edited a scene, saved, downloaded and reopened it in each configuration. Signed-in testing saved the edit on NVIDIA and recovered identical bytes in a new SwiftShader browser session. The preview replaced only the workspace module. Transfer conflict checks used simulated editor messages and temporary storage.

The native editor provides no affirmative open acknowledgement. The toolbar shows the filename with a shortcut or a touch hint. Editors can still reject a file. The browser library has no per-account isolation. These checks do not certify mobile, accessibility, a real account transfer or autonomous editing.

## Touch preview

Chromium with simulated touch at 390 × 844 and 820 × 1024 passed the guest Files workflow on both NVIDIA and SwiftShader. Each test imported a two-project manuscript, selected a scene, inserted a sentence, waited for autosave, closed both windows, downloaded the file and reopened the scene. The citation, emphasis, footnote reference and second project survived. The browser supplied text input. Physical mobile keyboards still need testing. The word counter can change on reopening even when the added sentence is present.
