# Game recovery and window controls

The three browser packages below follow the guest save release. The release preserves Desktop, account permissions, the guest tab lifetime and all server code.

| App | What changed | Desktop preview on NVIDIA and SwiftShader |
| --- | --- | --- |
| Crystal Defense | Show Start wave and pause at wave end. Recover fractional tower cooldowns and expired spawn timers. Improve status contrast. | Cleared all eight waves, compared checkpoints before and after wave one and reopened the winning file. |
| Expression Puppet | Keep the canvas stable after maximizing a tiled window. Improve button contrast. | Matched two poses, reopened the checkpoint and checked the face remained visible after resizing. |
| Owl Companion | Restore the activity and difficulty controls from the saved game. | Reopened level 3 matching and continued from 15 to 30 points. |

These were automated guest sessions in Chromium at 1366 × 810 on an RTX PRO 6000 and on SwiftShader. The tests use a WebGL probe to identify the renderer. This does not establish phone, XR, signed-in or frame-rate compatibility. A guest must download the save before closing the browser tab.

## Reviewed browser bundles

- crystal-defense `0c706bb0195b4fa62fe97c4844b3a2b272bad8b32e3017fee7c3a94dc33dfef7`
- expression-puppet `021a3d617bd4e0ce4d5b74bcdfcd12e70e5179120027145f485e6150313a3dbb`
- owl-companion `96fe8654128939ad336ef60d519dca1cd76ff4b4ab696d535f2d151cb4b76742`
