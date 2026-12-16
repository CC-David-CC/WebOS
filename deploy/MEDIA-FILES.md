# Files, Audio Editor, Image Editor and Primitive 3D Modeler

In Files select one WAV or FLAC recording and choose **Convert**. Enter a new filename, then select **Convert** in the dialog. Review the result before choosing **Save new copy**. Use **Open copy** to continue editing or **Done** to return to Files. A held key or double click must never advance a second step.

Conversion runs in a browser worker using the existing FFmpeg installation. Files compares the decoded samples before offering a save. Supported inputs are mono or stereo 16-bit PCM WAV and 16-bit FLAC at the sample rates in `apps/files/src/audio-conversion.mjs`. Input and output files are limited to 16 MiB each. Decoded samples are limited to 15 MiB. The operation preserves the samples, sample rate and channels. Container metadata may change.

Only a new filename in the selected folder can be created. Choose another name on collision. Closing the dialog before saving discards the conversion. Once the write starts, wait for its result. If confirmation is interrupted, refresh Files and inspect the folder before retrying. Download temporary files before closing the guest tab.

Audio Editor checks that the file selected for opening or adding a track still matches the file after decoding. If the original was replaced, select the current file again. In a guest tab, replacing an image, recording or Replicad project with an identical upload creates a different file. An older draft must remain available for saving under a new name. Check the destination again before replacing an existing export.

WordCraft confirms an account save after the document engine applies its acknowledgement and the browser updates its recovery record. A separate recovery warning after a successful account write means local cleanup needs attention. Keep the tab open and verify the saved document in Files. If you made more edits while the save was pending, save those edits as well.

## Release checks

Use an isolated viewer copy with the selected FFmpeg assets and pinned components. Preserve the signed-in settings and temporary storage policy. The WordCraft change is confined to the web host. Reuse the verified native engine only when its source remains an ancestor and all later changes are under `webos/`.

For Chromium checks, point `AUDIO_VIEWER` and `FILES_VIEWER` to the assembled viewer. Set `AUDIO_OVERLAY` and `FILES_OVERLAY` to the matching sparse preview if used. Serve the same combined viewer over a private loopback origin with cross-origin isolation for the WordCraft test.

```sh
node --test tests/audio-file-handoff.test.mjs tests/files-conversion-host.test.mjs
node --test apps/files/tests/*.test.mjs apps/audio-editor/tests/reference/*.test.mjs
node --test apps/image-editor/tests/reference/*.test.mjs apps/replicad/tests/reference/*.test.mjs
WEBOS_TEMPORARY_FILES="$AUDIO_VIEWER/storage/browser/temporary-files.mjs" node --experimental-vm-modules --test apps/wordcraft/webos/tests/*.test.mjs
python3 -B tests/audio_file_browser.py
python3 -B tests/audio_conversion_browser.py
python3 -B tests/assistant_files_browser.py
python3 -B tests/wordcraft_first_line_browser.py
```

Repeat on a phone and a desktop. Check same-path replacement while the old draft is minimized, Save As and reopen, cancelled conversion, name collision and a held Enter key. Compare original file bytes and decoded audio. For WordCraft, type an accented first line rapidly and check the spaces in the downloaded DOCX. Confirm a clean save survives immediate reload without a recovery prompt and that an interrupted edit remains recoverable. Wait for actual resolved browser state in all asynchronous checks.
