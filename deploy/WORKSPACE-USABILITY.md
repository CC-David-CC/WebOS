# Workspace usability review

These are the workflows exercised in private Chromium previews on December 15, 2026. Use a fresh guest tab for the checks below. Guest files live in the tab. Download a copy from Files before leaving it.

| App | First task | What to look for |
| --- | --- | --- |
| PaintCraft | Draw a stroke, open Help and press Escape. Undo, redo and save a drawing. | Drawing works immediately. Help leaves the stroke intact. The reopened drawing matches the saved one. |
| AniCraft | Draw a shape, save and reopen the animation. | A confirmed save no longer claims that a guest project is stored in an account. Desktop reports where the file lives. |
| Analog Workbench | Tile the app, select a component and run an AC sweep. Export the CSV. | At 647 pixels wide the Library and Inspector share a column. Below 580 pixels the editor still scrolls horizontally. |
| Arduino Simulator | Switch from Blink to Serial Echo. Save firmware, example source and serial output, then reopen firmware. | The caption follows the example and file. Temporary saves explain how to keep a download. Maximize for more serial output. |
| Marble Works | Place a piece, save the board and guide the marble to the cup. | The cup fits within a 1366 × 810 desktop. Check it again after resizing. |

The guest previews passed on NVIDIA graphics and on explicitly enabled SwiftShader. These results cover the tasks above. Intel graphics, automatic fallback, real touchscreen devices and complete signed-in coverage still need verification. The Analog Workbench preview reused the installed engine with the new stylesheet. PaintCraft was refocused before the tiled check because tiling immediately after reopening had produced a blue tint.

## Open WebUI

The signed-in launch repair was verified separately on ksu.codes. At 1366, 820 and 390 pixels wide, Chromium restored an unsent draft on NVIDIA graphics and on SwiftShader. At 390 pixels an automated clear left text selected on one run. Select All and Backspace cleared it and a second reopen confirmed removal. The checks did not send a message or exercise billing. A missing settings version, the missing Ollama version response and a guest network status denial remain follow-ups.
