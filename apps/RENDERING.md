# WebOS browser rendering checks

December 12, 2026 · [Launcher and source matrix](CATALOG.md) · [Active release](../deploy/ACTIVE-RELEASE.md)

We tested 180 launchers. The active menu now has 179 because the legacy Linux X11 launcher was retired after the test. Its ARM64 successor remains available. [Current release manifest](https://ksu.codes/viewer-release.json)

## What needs WebGPU

**HumanMotionCraft, OxyBrush, ProCraft and Splat Studio** reached a workspace with Intel UHD 620 and NVIDIA RTX PRO 6000 WebGPU in Chromium 159. All four reported graphics errors with SwiftShader and with the Intel WebGL configuration in Chromium 141. A working WebGL renderer alone was insufficient in these tests.

**SubCraft and Scene Viewer** timed out or stalled during local software checks. Both opened with SwiftShader in Chromium 159 on a second machine. MatCraft and MaterialCraft also needed a software follow-up to verify the workspace. **Weather Maps** rendered in both modes, but the software zoom interaction timed out.

## Reading the table

- The paired browser runs used Chromium 141 on Linux with a 1366 × 810 viewport. The Intel configuration used ANGLE with OpenGL. The software configuration used SwiftShader. The four WebGPU rows include additional Intel and NVIDIA checks with Chromium 159 and Vulkan.
- A window check covers menu launch, a first screen and a keyboard focus attempt. A control check exercises the named control. A command check also records a response from the desktop command registry. The two document read commands used separate sample files on Intel.
- A server retry used a second machine running Chromium 159 with its graphics renderer identified as SwiftShader. This changes both the CPU and the browser version. A local timeout alone cannot establish a GPU requirement.
- A role screen, empty editor or browser shell can open even when the underlying workflow is unavailable. No throughput, audience capacity or complete broadcast workflow has been certified. Backend compute requirements are separate from browser rendering.
- The browser checks covered the application assets carried forward into this release. The final deployment removed the legacy Linux X11 registration and refreshed metadata. The remaining app code did not change.

## 3D

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Robot Workbench](https://github.com/CC-David-CC/robot-workbench) | Window shown | Window shown | Open and press Tab | — |
| [Scene Viewer](https://github.com/CC-David-CC/scene-viewer) | Workspace shown | Server workspace shown | Open KiCad library on the server retry | — |
| [Splat Studio](https://github.com/CC-David-CC/splat-studio) | Intel and NVIDIA WebGPU ready | Graphics error with SwiftShader | Verify WebGPU readiness and canvas | — |

## 3D Printing

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [CAD Modeler (JSketcher inspired)](https://github.com/CC-David-CC/jsketcher) | Command answered | Command answered | Open and press Tab | `inspect` |
| [Fabrication Studio (Kiri:Moto)](https://github.com/CC-David-CC/grid-tools) | Window shown | Window shown | Open and press Tab | — |
| [G-code Viewer (G-code Preview)](https://github.com/CC-David-CC/gcode-preview) | Command answered | Command answered | Try example | `inspect` |
| [Mesh Editor (Mesh:Tool)](https://github.com/CC-David-CC/grid-tools) | Control tested | Control tested | View | — |
| [Primitive 3D Modeler (Replicad)](https://github.com/CC-David-CC/replicad) | Command answered | Command answered | Try a first model | `inspect` |

## Animation & Video

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Align](https://github.com/CC-David-CC/align) | Window shown | Window shown | Open and press Tab | — |
| [AniCraft](https://github.com/CC-David-CC/anicraft) | Window shown | Window shown | Open and press Tab | — |
| [EffectCraft](https://github.com/CC-David-CC/effectcraft) | Window shown | Window shown | Open and press Tab | — |
| [FilmCraft](https://github.com/CC-David-CC/filmcraft) | Window shown | Window shown | Open and press Tab | — |
| [Picasso Suite](https://github.com/CC-David-CC/Picasso-Suite) | Control tested | Control tested | Timeline | — |

## Audio Tools

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Audio Editor (AudioMass)](https://github.com/CC-David-CC/audio-editor) | Control tested | Control tested | Effects | — |
| [CuePool](https://github.com/CC-David-CC/cuePool) | Control tested | Control tested | Add text cue | — |
| [FreeDAWm](https://github.com/CC-David-CC/FreeDAWm-upstream) | Window shown | Window shown | Open and press Tab | — |
| [Honeydew](https://github.com/CC-David-CC/honeydew) | Window shown | Window shown | Open and press Tab | — |
| [Lemon Studio](https://github.com/CC-David-CC/Lemon-Studio) | Window shown | Window shown | Open and press Tab | — |
| [MixStudio](https://github.com/CC-David-CC/MixStudio) | Window shown | Window shown | Open and press Tab | — |
| [Narrator](https://github.com/CC-David-CC/webos-narrator) | Interface shown | Interface shown | Open and press Tab | — |
| [OxiGuitar](https://github.com/CC-David-CC/oxiguitar) | Window shown | Window shown | Open and press Tab | — |
| [Pro Wave](https://github.com/CC-David-CC/Pro-Wave) | Window shown | Window shown | Open and press Tab | — |
| [Retake](https://github.com/CC-David-CC/altered-audio-editor) | Window shown | Window shown | Open and press Tab | — |
| [SoundCraft](https://github.com/CC-David-CC/soundcraft) | Window shown | Window shown | Open and press Tab | — |
| [Suhina](https://github.com/CC-David-CC/suhina-daw) | Window shown | Window shown | Open and press Tab | — |
| [Transit](https://github.com/CC-David-CC/transit) | Window shown | Window shown | Open and press Tab | — |

## CAD

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [CADCraft](https://github.com/CC-David-CC/cadcraft) | Window shown | Window shown | Open and press Tab | — |
| [ChiralCraft](https://github.com/CC-David-CC/chiralcraft) | Window shown | Window shown | Open and press Tab | — |
| [FieldCraft](https://github.com/CC-David-CC/fieldcraft) | Window shown | Window shown | Open and press Tab | — |
| [OpenCADStudio](https://github.com/CC-David-CC/OpenCADStudio) | Window shown | Window shown | Open and press Tab | — |
| [SketchCraft](https://github.com/CC-David-CC/sketchcraft) | Control tested | Control tested | View | — |
| [SolidCraft](https://github.com/CC-David-CC/solidcraft) | Window shown | Window shown | Open and press Tab | — |

## Crafts

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Embroidery Studio (StitchFoundry)](https://github.com/CC-David-CC/embroidery-studio) | Control tested | Control tested | File | — |
| [FashionCraft](https://github.com/CC-David-CC/fashioncraft) | Window shown | Window shown | Open and press Tab | — |
| [Sewing Pattern Drafter](https://github.com/CC-David-CC/gusset-pattern-drafter) | Window shown | Window shown | Open and press Tab | — |
| [Stitch Converter (tsembroidery)](https://github.com/CC-David-CC/stitch-converter) | Control tested | Control tested | Heart example | — |

## Diagramming

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [DiaCraft](https://github.com/CC-David-CC/diacraft) | Window shown | Window shown | Open and press Tab | — |
| [Diagram Editor (diagrams.net)](https://github.com/CC-David-CC/diagrams-net) | Window shown | Window shown | Open and press Tab | — |
| [Image Editor (Filerobot)](https://github.com/CC-David-CC/image-editor) | Command answered | Command answered | New blank image | `inspect` |
| [Sketch Board (Excalidraw)](https://github.com/CC-David-CC/excalidraw) | Control tested | Control tested | Zoom in | — |
| [Vector Editor (SVG-Edit)](https://github.com/CC-David-CC/svg-editor) | Window shown | Window shown | Open and press Tab | — |

## Education

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Classes](https://github.com/CC-David-CC/moodle) | Interface shown | Interface shown | Classroom | — |

## Electronics

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Analog Workbench](https://github.com/CC-David-CC/BetterSPICE) | Command answered | Command answered | File | `inspect` |
| [Arduino Simulator (AVR8js)](https://github.com/CC-David-CC/arduino-simulator) | Command answered | Command answered | Run Blink example | `inspect` |
| [Circuit Lab](https://github.com/CC-David-CC/circuit-lab) | Control tested | Control tested | RC step | — |
| [Circuit Simulator (CircuitJS)](https://github.com/CC-David-CC/circuitjs) | Command answered | Command answered | Try the voltage divider | `inspect` |
| [Digital Logic Simulator (DigitalJS)](https://github.com/CC-David-CC/digital-logic) | Command answered | Command answered | Load example | `truth-table` |
| [Electronics Design (designElectronics)](https://github.com/CC-David-CC/electronics-design) | Window shown | Window shown | Open and press Tab | — |
| [ESP32 Firmware Lab](https://github.com/CC-David-CC/esp32sim) | Control tested | Control tested | Run Python | — |
| [HDL Workbench](https://github.com/CC-David-CC/verisim) | Window shown | Window shown | Open and press Tab | — |
| [PCBCraft](https://github.com/CC-David-CC/pcbcraft) | Window shown | Window shown | Open and press Tab | — |
| [Pico Simulator (RP2040js)](https://github.com/CC-David-CC/pico-simulator) | Command answered | Command answered | Run Blink | `inspect` |
| [Virtual FPGA Board](https://github.com/CC-David-CC/softfpga) | Window shown | Window shown | Open and press Tab | — |

## Games

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Chess Study (preview)](https://github.com/CC-David-CC/chess-study) | Control tested | Control tested | Hint | — |
| [Falling Blocks (preview)](https://github.com/CC-David-CC/falling-blocks) | Control tested | Control tested | New game | — |
| [Garden Defense (preview)](https://github.com/CC-David-CC/garden-defense) | Control tested | Control tested | Start wave | — |
| [Lantern Leap (preview)](https://github.com/CC-David-CC/lantern-leap) | Control tested | Control tested | Resume | — |
| [Pocket Rally (preview)](https://github.com/CC-David-CC/pocket-rally) | Control tested | Control tested | Resume | — |
| [Sky Courier (preview)](https://github.com/CC-David-CC/sky-courier) | Control tested | Control tested | Resume | — |
| [Snake Garden (preview)](https://github.com/CC-David-CC/snake-garden) | Control tested | Control tested | Start game | — |
| [Solitaire (preview)](https://github.com/CC-David-CC/solitaire) | Control tested | Control tested | Hint | — |
| [Expression Puppet (preview)](https://github.com/CC-David-CC/expression-puppet) | Control tested | Control tested | Resume | — |
| [Memory Garden (preview)](https://github.com/CC-David-CC/memory-garden) | Control tested | Control tested | New garden | — |
| [Owl Companion (preview)](https://github.com/CC-David-CC/owl-companion) | Control tested | Control tested | Start activity | — |
| [Reactive Control Desk (preview)](https://github.com/CC-David-CC/reactive-control-desk) | Control tested | Control tested | Resume | — |
| [Rhythm Garden (preview)](https://github.com/CC-David-CC/rhythm-garden) | Control tested | Control tested | Resume | — |
| [Story Cards (preview)](https://github.com/CC-David-CC/story-cards) | Control tested | Control tested | Resume | — |
| [Fraction Farm](https://github.com/CC-David-CC/fraction-farm) | Control tested | Control tested | Part 1 | — |
| [Market Math](https://github.com/CC-David-CC/market-math) | Window shown | Window shown | Open and press Tab | — |
| [Math Path](https://github.com/CC-David-CC/math-path) | Window shown | Window shown | Open and press Tab | — |
| [Pocket Conquest](https://github.com/CC-David-CC/pocket-conquest) | Window shown | Window shown | Open and press Tab | — |
| [Rule Detective](https://github.com/CC-David-CC/rule-detective) | Window shown | Window shown | Open and press Tab | — |
| [Tile Islands](https://github.com/CC-David-CC/tile-islands) | Window shown | Window shown | Open and press Tab | — |
| [Word Weaver](https://github.com/CC-David-CC/word-weaver) | Window shown | Window shown | Open and press Tab | — |
| [Gravity Pinball (preview)](https://github.com/CC-David-CC/gravity-pinball) | Control tested | Control tested | Start | — |
| [Kinetic Relay (preview)](https://github.com/CC-David-CC/kinetic-relay) | Control tested | Control tested | Launch marble | — |
| [Marble Works (preview)](https://github.com/CC-David-CC/marble-works) | Control tested | Control tested | Run | — |
| [Physics Playground (preview)](https://github.com/CC-David-CC/physics-playground) | Control tested | Control tested | Run | — |
| [Sling Targets (preview)](https://github.com/CC-David-CC/sling-targets) | Control tested | Control tested | Pause | — |
| [Stack & Balance (preview)](https://github.com/CC-David-CC/stack-balance) | Control tested | Control tested | Run | — |
| [Tabletop Bot Arena (preview)](https://github.com/CC-David-CC/tabletop-bot-arena) | Control tested | Control tested | Start | — |
| [Clockwork Quest (preview)](https://github.com/CC-David-CC/clockwork-quest) | Control tested | Control tested | Run | — |
| [Clockwork Room (preview)](https://github.com/CC-David-CC/clockwork-room) | Control tested | Control tested | Run | — |
| [Crystal Defense (preview)](https://github.com/CC-David-CC/crystal-defense) | Control tested | Control tested | Resume | — |
| [Drone Circuit (preview)](https://github.com/CC-David-CC/drone-circuit) | Control tested | Control tested | Run | — |
| [Orbital Courier (preview)](https://github.com/CC-David-CC/orbital-courier) | Control tested | Control tested | Resume | — |
| [Pocket Golf (preview)](https://github.com/CC-David-CC/pocket-golf) | Control tested | Control tested | Start / resume | — |
| [Target Garden (preview)](https://github.com/CC-David-CC/target-garden) | Control tested | Control tested | Start round | — |

## Graphics

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [ClothCraft](https://github.com/CC-David-CC/ClothCraft) | Window shown | Window shown | Open and press Tab | — |
| [FigCraft](https://github.com/CC-David-CC/figcraft) | Window shown | Window shown | Open and press Tab | — |
| [FireCraft](https://github.com/CC-David-CC/FireCraft) | Window shown | Window shown | Open and press Tab | — |
| [FontCraft](https://github.com/CC-David-CC/FontCraft) | Window shown | Window shown | Open and press Tab | — |
| [HumanMotionCraft](https://github.com/CC-David-CC/HumanMotionCraft) | Intel and NVIDIA WebGPU ready | Graphics error with SwiftShader | Verify WebGPU readiness and canvas | — |
| [Image Studio](https://github.com/CC-David-CC/image-studio) | Interface shown | Interface shown | Open and press Tab | — |
| [LightCraft](https://github.com/CC-David-CC/lightcraft) | Window shown | Window shown | Open and press Tab | — |
| [LightCraft Classic](https://github.com/CC-David-CC/chromaforge) | Window shown | Window shown | Open and press Tab | — |
| [OxyBrush](https://github.com/CC-David-CC/OxyBrush) | Intel and NVIDIA WebGPU ready | Graphics error with SwiftShader | Verify WebGPU readiness and canvas | — |
| [Paint.RS](https://github.com/CC-David-CC/paint.rs) | Window shown | Window shown | Open and press Tab | — |
| [PaintCraft](https://github.com/CC-David-CC/PaintCraft) | Window shown | Window shown | Open and press Tab | — |
| [PhotoCraft](https://github.com/CC-David-CC/photocraft) | Window shown | Window shown | Open and press Tab | — |
| [PixelCraft](https://github.com/CC-David-CC/PixelCraft) | Window shown | Window shown | Open and press Tab | — |
| [ProCraft](https://github.com/CC-David-CC/procraft) | Intel and NVIDIA WebGPU ready | Graphics error with SwiftShader | Verify WebGPU readiness and canvas | — |
| [SubCraft](https://github.com/CC-David-CC/subcraft) | Workspace shown | Server workspace shown | Wait for workspace | — |
| [TraceDraw](https://github.com/CC-David-CC/tracedraw) | Window shown | Window shown | Open and press Tab | — |
| [VectorCraft](https://github.com/CC-David-CC/vectorcraft) | Window shown | Window shown | Open and press Tab | — |

## Help

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Help](https://github.com/CC-David-CC/help) | Window shown | Window shown | Open and press Tab | — |

## Learning

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [I-SUCCESS](https://github.com/CC-David-CC/i-success) | Window shown | Window shown | Open and press Tab | — |

## Management

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Asset Register](https://github.com/CC-David-CC/asset-register) | Control tested | Control tested | Staff equipment | — |
| [Fleet](https://github.com/CC-David-CC/fleet) | Control tested | Control tested | Regional shipments | — |
| [Inventory](https://github.com/CC-David-CC/inventory) | Control tested | Control tested | Branch transfers | — |
| [Childcare](https://github.com/CC-David-CC/childcare) | Control tested | Control tested | Pickup decisions | — |
| [Contracts](https://github.com/CC-David-CC/contracts) | Control tested | Control tested | Market trades | — |
| [CRM](https://github.com/CC-David-CC/crm) | Control tested | Control tested | Delivery runs | — |
| [Help Desk](https://github.com/CC-David-CC/help-desk) | Control tested | Control tested | Incident reports | — |
| [Legal Case Management](https://github.com/CC-David-CC/legal-case-management) | Control tested | Control tested | Custody orders | — |
| [Field Service](https://github.com/CC-David-CC/field-service) | Control tested | Control tested | Procurement tenders | — |
| [Accounting](https://github.com/CC-David-CC/accounting) | Control tested | Control tested | Town budgets | — |
| [Cap Table](https://github.com/CC-David-CC/cap-table) | Control tested | Control tested | Issuer access | — |
| [Expenses](https://github.com/CC-David-CC/expenses) | Control tested | Control tested | Regional shipments | — |
| [Invoicing](https://github.com/CC-David-CC/invoicing) | Control tested | Control tested | Time billing | — |
| [Point of Sale](https://github.com/CC-David-CC/point-of-sale) | Control tested | Control tested | Till posting | — |
| [Hiring](https://github.com/CC-David-CC/hiring) | Control tested | Control tested | Staff placements | — |
| [ProjectCraft](https://github.com/CC-David-CC/projectcraft) | Window shown | Window shown | Open and press Tab | — |
| [Shifts](https://github.com/CC-David-CC/shifts) | Control tested | Control tested | Patrol log | — |
| [Time Tracking](https://github.com/CC-David-CC/time-tracking) | Control tested | Control tested | Team projects | — |
| [Property Management](https://github.com/CC-David-CC/property-management) | Control tested | Control tested | Town assessments | — |
| [Data Explorer (Perspective + DuckDB)](https://github.com/CC-David-CC/data-explorer) | Control tested | Control tested | Open sample from Files on Intel | `read-results` on Intel |
| [MetricCraft](https://github.com/CC-David-CC/metriccraft) | Window shown | Window shown | Open and press Tab | — |
| [Records](https://github.com/CC-David-CC/records) | Control tested | Control tested | Find in view | — |
| [Surveys](https://github.com/CC-David-CC/surveys) | Control tested | Control tested | Short answer | — |
| [Town Clerk](https://github.com/CC-David-CC/Town-Clerk) | Control tested | Control tested | Public accounts | — |
| [Workspace Wiki](https://github.com/CC-David-CC/workspace-wiki) | Control tested | Control tested | Settings | — |
| [Turnover](https://github.com/CC-David-CC/Turnover) | Control tested | Control tested | Restoration | — |

## Materials & Textures

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [MaterialCraft](https://github.com/CC-David-CC/materialcraft) | Workspace shown | Server workspace shown | Wait for workspace | — |
| [TextureCraft](https://github.com/CC-David-CC/texturecraft) | Workspace shown | Workspace shown | Open and press Tab | — |

## Office

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [AI Chat](https://github.com/CC-David-CC/LibreChat) | Interface shown | Interface shown | Files in this chat | — |
| [DeckCraft](https://github.com/CC-David-CC/deckcraft) | Window shown | Window shown | Open and press Tab | — |
| [DesignCraft](https://github.com/CC-David-CC/designcraft) | Window shown | Window shown | Open and press Tab | — |
| [Document Editor (Tiptap)](https://github.com/CC-David-CC/document-editor) | Command answered | Command answered | Heading | `inspect` |
| [GridCraft](https://github.com/CC-David-CC/gridcraft) | Window shown | Window shown | Open and press Tab | — |
| [LoveCraft](https://github.com/CC-David-CC/LoveCraft) | Window shown | Window shown | Open and press Tab | — |
| [MailCraft](https://github.com/CC-David-CC/mailcraft) | Interface shown | Interface shown | Open and press Tab | — |
| [MatCraft](https://github.com/CC-David-CC/matcraft) | Workspace shown | Server workspace shown | Wait for workspace | — |
| [NoteCraft](https://github.com/CC-David-CC/notecraft) | Window shown | Window shown | Open and press Tab | — |
| [PDF Viewer (PDF.js)](https://github.com/CC-David-CC/pdf-viewer) | Window shown | Window shown | Open sample from Files on Intel | `read-page` on Intel |
| [PdfCraft](https://github.com/CC-David-CC/pdfcraft) | Window shown | Window shown | Open and press Tab | — |
| [ProseCraft](https://github.com/CC-David-CC/ProseCraft) | Control tested | Control tested | Project settings | — |
| [Scríobh](https://github.com/CC-David-CC/scriobh) | Control tested | Control tested | Add chapter | — |
| [Spreadsheet (Jspreadsheet CE + SheetJS CE)](https://github.com/CC-David-CC/spreadsheet) | Command answered | Command answered | Try measurement example | `inspect` |
| [Text Editor (CodeMirror 6)](https://github.com/CC-David-CC/text) | Window shown | Window shown | Open and press Tab | — |
| [TextCraft](https://github.com/CC-David-CC/textcraft) | Window shown | Window shown | Open and press Tab | — |
| [WordCraft](https://github.com/CC-David-CC/wordcraft) | Window shown | Window shown | Open and press Tab | — |

## Programming

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [DRAKON Bash](https://github.com/CC-David-CC/drakon-bash) | Control tested | Control tested | File options | — |
| [DRAKON JavaScript](https://github.com/CC-David-CC/drakon-javascript) | Control tested | Control tested | File options | — |
| [DRAKON Python](https://github.com/CC-David-CC/drakon-python) | Control tested | Control tested | File options | — |
| [Linux X11 (deprecated)](https://github.com/CC-David-CC/linux-x11) | Booting at 52 s | Window opened | Disabled after the boot test | — |
| [Linux X11 (ARM64)](https://github.com/CC-David-CC/linux-x11-arm64) | Display at 38 s | Window opened | Observe boot | — |
| [MathCraft](https://github.com/CC-David-CC/mathcraft) | Window shown | Window shown | Open and press Tab | — |
| [MathCraft2](https://github.com/CC-David-CC/MathCraft-upstream) | Control tested | Control tested | Add cell | — |
| [Python Notebook (JupyterLite + Pyodide)](https://github.com/CC-David-CC/notebook) | Notebook UI | Notebook UI | Open and press Tab | — |
| [RISC-V Machine Lab](https://github.com/CC-David-CC/riscv-rust) | Window shown | Window shown | Open and press Tab | — |
| [Terminal](https://github.com/CC-David-CC/terminal) | Terminal UI | Terminal UI | Observe boot | — |
| [Terminal (ARM64)](https://github.com/CC-David-CC/terminal-arm64) | Prompt seen | Terminal UI | Observe boot | — |

## Public Safety

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Custody Management](https://github.com/CC-David-CC/Custody-Management) | Role screen | Role screen | Check role screen | — |
| [Police Dispatch](https://github.com/CC-David-CC/police-dispatch) | Role screen | Role screen | Check role screen | — |
| [Police Records](https://github.com/CC-David-CC/police-records) | Role screen | Role screen | Check role screen | — |
| [Public Safety Portal](https://github.com/CC-David-CC/Public-Safety-Portal) | Window shown | Window shown | Open and press Tab | — |
| [Vehicle Registry](https://github.com/CC-David-CC/Vehicle-Registry) | Role screen | Role screen | Check role screen | — |

## System Tools

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [Account Management](https://github.com/CC-David-CC/account-management) | Control tested | Control tested | My businesses | — |
| [Calculator](https://github.com/CC-David-CC/calculator) | Command answered | Command answered | Calculate 28 × 3 + 1 | `calculate` |
| [Files](https://github.com/CC-David-CC/files) | Control tested | Control tested | Filter | — |
| [GPU Monitor](https://github.com/CC-David-CC/gpu-monitor) | Interface shown | Interface shown | Open and press Tab | — |
| [GPU Text](https://github.com/CC-David-CC/gpu-text) | Interface shown | Interface shown | Open and press Tab | — |
| [Ledger](https://github.com/CC-David-CC/ledger) | Control tested | Control tested | Open the organization payment form | — |
| [Remote Desktop](https://github.com/CC-David-CC/noVNC) | Interface shown | Interface shown | Open and press Tab | — |
| [RustIRC](https://github.com/CC-David-CC/RustIRC) | Interface shown | Interface shown | Open and press Tab | — |
| [WebOS Chat](https://github.com/CC-David-CC/webos-chat) | Interface shown | Interface shown | Open and press Tab | — |

## Weather & Maps

| App and source | Intel | Software | Browser check | Desktop command |
| --- | --- | --- | --- | --- |
| [EarthCraft](https://github.com/CC-David-CC/EarthCraft) | Control tested | Control tested | Work sites | — |
| [Weather](https://github.com/CC-David-CC/pohoda) | Control tested | Control tested | 7 days | — |
| [Weather Maps](https://github.com/CC-David-CC/isobar) | Map rendered | Map rendered | Zoom tested on Intel. Software timed out. | — |
