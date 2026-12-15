# FreeDAWm on WebOS

Open FreeDAWm, start a blank session and import a WAV. Use Save to Files, then reopen the .fdawmz session from Files. Guests should download the project before leaving the desktop.

## When the editor warns about unsaved changes

Playback, locating the playhead and ordinary selection changes leave the saved audio intact. Adding a clip marks the project as edited. Undoing that edit returns it to the saved state. Changing the loop range still counts as an edit. A successful response from Files confirms exactly the revision that was sent. Edits made while saving remain protected.

When a tempo change shortens a MIDI clip, its fades stay within the shortened clip. A regression test applies a fade, changes tempo, then checks both undo and redo.

## Tested browser behavior

Native timing varies by processor. On an Intel Xeon E5-2697 v3, eleven tests exceeded the allowed processing time during silence. The same test binary passed all nineteen silence checks on an AMD Ryzen 9 7950X. The older processor remains a performance concern. On the Ryzen system, a synthesizer sample hash also varied with the math library. The same binary passed its original reference test with Ubuntu 24.04 libraries. The complete workspace suite passed in an isolated Ubuntu 24.04 environment using Mesa llvmpipe for native graphics checks. The newer Ubuntu 26.04 runtime remains unverified for sample-exact output. These results do not establish browser performance on either processor.

Guest previews in Chromium used an NVIDIA RTX PRO 6000 and SwiftShader. Both played audio, reopened the saved session, retained audio after undo and saved again. The imported fixture contained 96,000 samples. A signed-in preview also reopened the project in a fresh software-rendered browser. Graphics checks used the browser renderer probe. These runs cover desktop playback and document recovery. Recording, physical touch devices, MIDI hardware and large sessions need separate tests.

The shared document host also updates LoveCraft guidance on touchscreens. See [the manuscript workflow](MANUSCRIPT-RECOVERY.md).

## Browser bundles

- freedawm `bc83cc6d27644d710417a1b13004ae33cee0be6d4178c9795805fd665230a994`
- lovecraft `09985d2f3ad592e29065557dff79139975b7dbf285ba883515208ea4283acdd4`
