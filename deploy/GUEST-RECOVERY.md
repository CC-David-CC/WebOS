# Guest recovery and first-minute checks

This review updates 14 browser packages against the December 15 WebOS
release at 65d658a. The preview used existing Desktop storage and command
permissions. It introduces no account, server or billing changes.

## Temporary Files

Guests can save a game in the current tab, close its window and use the
game's Open control to choose the file again. Download the save from
Files before closing the tab. Opening the document by double-clicking it
in Files is outside the tested path. Account files remain separate.

Chromium previews at 1366 × 810 on an NVIDIA RTX PRO 6000 and SwiftShader
saved the initial state, reopened it through the game's picker, saved it
again and compared the two downloaded files. All 24 comparisons matched.
The browser renderer was measured with a WebGL probe. These checks cover
storage. Gameplay performance and signed-in browser recovery need their
own checks.

| Group | Applications |
| --- | --- |
| Arcade | Snake Garden |
| Interactive | Expression Puppet, Owl Companion, Reactive Control Desk, Rhythm Garden |
| Physics | Marble Works |
| World | Clockwork Quest, Clockwork Room, Crystal Defense, Drone Circuit, Orbital Courier, Target Garden |

Snake Garden now opens in a valid anonymous workspace. Changing sessions
invalidates a pending guest file operation. To exercise the storage tests,
run `node --test tests/game-workspace.test.mjs` inside each app with Node 24.

## Solitaire and Pico Simulator

On each renderer the preview used widths of 390, 820 and 1366 CSS pixels.
Solitaire kept all 15 controls and the board accessible. Each test used a
hint, moved a card, tried an invalid move, drew and undid a draw, cancelled
a new deal and reopened the saved table. Repeat saves matched. Start,
Pause and Resume now share one control.

Pico Simulator follows the selected example with a matching board label
and lesson. Both examples ran in every preview and GPIO input changed the
visible LED. Board inspection and serial commands remain signed-in only.
Physical phones, physical boards and custom firmware were outside this run.
