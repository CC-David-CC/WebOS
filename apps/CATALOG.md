# Component and launcher matrix

## December 5, 2026 release

The deployed WebOS revision pins 223 components. The release manifest lists 172 distinct launcher IDs. The desktop profile contains those 172 plus Turnover. The bundle registry contains 172 entries because one Grid Tools bundle supplies both Kiri:Moto and Mesh Tool. Account permissions and service availability determine which apps a user can open. [Deployed source](https://github.com/CC-David-CC/WebOS/tree/e459e2b66aa48124efe878058b9c2d8502261af1) · [Live release manifest](https://ksu.codes/viewer-release.json) · [Desktop profile](https://ksu.codes/viewer-profile.json) · [Bundle registry](https://ksu.codes/assets/desktop/apps.json)

### App repositories

Each source link opens the revision selected by the deployed parent. A dash means the release manifest lists no separate launcher ID for that repository. Some repositories supply packaging or services used by another app. [App and server ownership](README.md)

| App source at deployed revision | Launcher IDs in the release manifest |
| --- | --- |
| [apps/acad](https://github.com/CC-David-CC/acad/tree/71ee2f30d6e13496b90e9e2affda413ca381b0fb) | — |
| [apps/account-management](https://github.com/CC-David-CC/account-management/tree/caad45e502ca13174d89e742d4b8a19f5e3532ef) | `account-management` |
| [apps/accounting](https://github.com/CC-David-CC/accounting/tree/dff3e981e7368bc5ed94839b6dee83d5f02924fa) | `accounting` |
| [apps/align](https://github.com/CC-David-CC/align/tree/24bf4ace3bc690261bff0d89a37ee9408d602764) | `align` |
| [apps/anicraft](https://github.com/CC-David-CC/anicraft/tree/d73710958f9d2dea93177c393106885c33d93a4a) | `anicraft` |
| [apps/arduino-simulator](https://github.com/CC-David-CC/arduino-simulator/tree/a8d5f92b46e989e2ae52dac2f7b8902fb5093c3c) | `arduino-simulator` |
| [apps/asset-register](https://github.com/CC-David-CC/asset-register/tree/4def0687e4096285a1673081cb1e8f76ec89fbc0) | `asset-register` |
| [apps/audio-editor](https://github.com/CC-David-CC/audio-editor/tree/e0eb35acbc35f3a150289638491e207a06afbe04) | `audio-editor` |
| [apps/betterspice](https://github.com/CC-David-CC/BetterSPICE/tree/65faca9872f28773e94da023aff77851d1f6ed78) | `analog-workbench` |
| [apps/bimcraft](https://github.com/CC-David-CC/bimcraft/tree/975d0d54a9c89dbb41c30349b7811951f3656764) | — |
| [apps/browser](https://github.com/CC-David-CC/browser/tree/09a4d57fde2ae5d4ecf9c4d62a7764994546a994) | — |
| [apps/cadcraft](https://github.com/CC-David-CC/cadcraft/tree/8fe3d15a07b9dc9d6a5ead2238fc6b60d8d25d73) | `cadcraft` |
| [apps/calculator](https://github.com/CC-David-CC/calculator/tree/4a73da461e51315c65cb1f3a22d77b4af64010fe) | `calculator` |
| [apps/cap-table](https://github.com/CC-David-CC/cap-table/tree/11c3dc20b78241449a69e0b2499282141793876d) | `cap-table` |
| [apps/chess-study](https://github.com/CC-David-CC/chess-study/tree/6de033ec21aa9a9c4ee0aaf1349f8c01d6eb6526) | `chess-study` |
| [apps/childcare](https://github.com/CC-David-CC/childcare/tree/d1ce3a7962b090473e94091ff43c3de671b67883) | `childcare` |
| [apps/chiralcraft](https://github.com/CC-David-CC/chiralcraft/tree/347db2231a78489fdf0869eb60d34b72390b6d01) | `chiralcraft` |
| [apps/chromaforge](https://github.com/CC-David-CC/chromaforge/tree/d342e64c79bed7f658bf27c70ec98e5b6497d586) | `chromaforge` |
| [apps/circuit-lab](https://github.com/CC-David-CC/circuit-lab/tree/1a1671bc2795bcab627d5420bf5dbbf326501254) | `circuit-lab` |
| [apps/circuitjs](https://github.com/CC-David-CC/circuitjs/tree/357845ec9db6d1682fc2ca7afe8dbf8482be3ab5) | `circuitjs` |
| [apps/clockwork-quest](https://github.com/CC-David-CC/clockwork-quest/tree/6ecb1a4e6a4df03ee3edd40b168dc5da371a9825) | `clockwork-quest` |
| [apps/clockwork-room](https://github.com/CC-David-CC/clockwork-room/tree/73c29d3f5477e563b22d6ef5469077322ddc4b53) | `clockwork-room` |
| [apps/clothcraft](https://github.com/CC-David-CC/ClothCraft/tree/a0f883f733db0308caa1fa957206482213b6b77d) | `clothcraft` |
| [apps/contracts](https://github.com/CC-David-CC/contracts/tree/24abd1951613096395a01a82d14596b67944ba95) | `contracts` |
| [apps/crm](https://github.com/CC-David-CC/crm/tree/dbe37bee63d30d5587da1543db3a61c797248160) | `crm` |
| [apps/crystal-defense](https://github.com/CC-David-CC/crystal-defense/tree/03d6d2eb9fc9a7905d47688a5b382d9a2e414cc1) | `crystal-defense` |
| [apps/cuepool](https://github.com/CC-David-CC/cuePool/tree/9aedf027b73a15a83e6309762dcfd1efce2bf90a) | `cuepool` |
| [apps/data-explorer](https://github.com/CC-David-CC/data-explorer/tree/b0eab1a80bf2146bf540a337c39e5c6f28f1d3dd) | `data-explorer` |
| [apps/deckcraft](https://github.com/CC-David-CC/deckcraft/tree/f04adfcf5511d9c1927ac2d56aba8ebd0c2041a8) | `deckcraft` |
| [apps/designcraft](https://github.com/CC-David-CC/designcraft/tree/9e62ee3783db1e46a1615b36c490fcf83d5e4f12) | `designcraft` |
| [apps/diacraft](https://github.com/CC-David-CC/diacraft/tree/964f8be7e34a65c37b757a3d3622f50d9f0868a9) | `diacraft` |
| [apps/diagrams-net](https://github.com/CC-David-CC/diagrams-net/tree/40536f4047f6ce16494daf4a67ea752b85c9e7ba) | `diagrams-net` |
| [apps/digital-logic](https://github.com/CC-David-CC/digital-logic/tree/ee5340f81bff7dd4895ed0664273bdf78f17842d) | `digital-logic` |
| [apps/document-editor](https://github.com/CC-David-CC/document-editor/tree/4cff1aa8306263d98aecb16afe6ece351b75a9f4) | `document-editor` |
| [apps/drakon-bash](https://github.com/CC-David-CC/drakon-bash/tree/cf02726c613ede13b2924a4cb7614a6b1bad277d) | `drakon-bash` |
| [apps/drakon-javascript](https://github.com/CC-David-CC/drakon-javascript/tree/556bdf98757ffb7fbf9af48b873a8fc142b41ff9) | `drakon-javascript` |
| [apps/drakon-python](https://github.com/CC-David-CC/drakon-python/tree/77c1f11c40abeba9de071b2228387350e4f53660) | `drakon-python` |
| [apps/drone-circuit](https://github.com/CC-David-CC/drone-circuit/tree/653f3e3fab933313e7fe0ef0bd3cee4da972dc1a) | `drone-circuit` |
| [apps/earthcraft](https://github.com/CC-David-CC/EarthCraft/tree/25a7add69726ff0cc3a3bfa8df376c5910236c71) | `earthcraft` |
| [apps/effectcraft](https://github.com/CC-David-CC/effectcraft/tree/06dd904fb1e9720eb83afdd811a2eb706a81bded) | `effectcraft` |
| [apps/electronics-design](https://github.com/CC-David-CC/electronics-design/tree/1240d817db549235df279814ba81b5fac94af058) | `electronics-design` |
| [apps/embroidery-studio](https://github.com/CC-David-CC/embroidery-studio/tree/d09260c0c682d6c6997d47d022384d4034548bc9) | `embroidery-studio` |
| [apps/esp32sim](https://github.com/CC-David-CC/esp32sim/tree/48e5a41b779c8666fd2f47165c7e61053279f4d6) | `esp32sim` |
| [apps/excalidraw](https://github.com/CC-David-CC/excalidraw/tree/107b7b0038c47efe76df3d27b71aecdfbf67e9b7) | `excalidraw` |
| [apps/expenses](https://github.com/CC-David-CC/expenses/tree/6b0e1222a6836b3185f9edb6fc4685f72a7b2a18) | `expenses` |
| [apps/expression-puppet](https://github.com/CC-David-CC/expression-puppet/tree/9b42fa4cde8c315bc53f6c22e0d612bd9d99db18) | `expression-puppet` |
| [apps/falling-blocks](https://github.com/CC-David-CC/falling-blocks/tree/7d5446b82c607c46e84ef2ddf4df03caf0836e74) | `falling-blocks` |
| [apps/fashioncraft](https://github.com/CC-David-CC/fashioncraft/tree/5c61c75c408f52be8bb2f491f1729dd0e6c77258) | `fashioncraft` |
| [apps/field-service](https://github.com/CC-David-CC/field-service/tree/c322318b2ece57c6bb748adff7e86b2a547ff516) | `field-service` |
| [apps/fieldcraft](https://github.com/CC-David-CC/fieldcraft/tree/ce934357ef0537e397021e3d31e7cbf115a51ed9) | `fieldcraft` |
| [apps/figcraft](https://github.com/CC-David-CC/figcraft/tree/01c201a77a74a49e1a9ee341bd7918cc43e38e37) | `figcraft` |
| [apps/files](https://github.com/CC-David-CC/files/tree/02c5f8c8979bdfa215e3f797666872c21e0f1013) | `files` |
| [apps/filmcraft](https://github.com/CC-David-CC/filmcraft/tree/510cd5a812627f9ece4b3a844152c9b54981b8c2) | `filmcraft` |
| [apps/firecraft](https://github.com/CC-David-CC/FireCraft/tree/99281000dc407f5372be56a28e9399e205cfa30e) | `firecraft` |
| [apps/fleet](https://github.com/CC-David-CC/fleet/tree/474b5c453185a7d8e3aad4f76599386c31e7c960) | `fleet` |
| [apps/fontcraft](https://github.com/CC-David-CC/FontCraft/tree/3f2d9b676205528762cce96d3dc2e5ffa11c498e) | `fontcraft` |
| [apps/fraction-farm](https://github.com/CC-David-CC/fraction-farm/tree/5558c9adcdbc8eb3ce2cd67669a9bb3859610a6a) | `fraction-farm` |
| [apps/freedawm](https://github.com/CC-David-CC/FreeDAWm-upstream/tree/620824baf16ad143a60bf70513f21caf1fa1d6eb) | `freedawm` |
| [apps/garden-defense](https://github.com/CC-David-CC/garden-defense/tree/81969906dd731c1d23b0f515440e6816ae838e29) | `garden-defense` |
| [apps/gcode-preview](https://github.com/CC-David-CC/gcode-preview/tree/eaccff83f30da5ec2497a18249d39bf023dd8e8e) | `gcode-preview` |
| [apps/gpu-monitor](https://github.com/CC-David-CC/gpu-monitor/tree/7359c89f50079ab85bd8867791a383d0be6fd3cb) | `gpu-monitor` |
| [apps/gpu-text](https://github.com/CC-David-CC/gpu-text/tree/86cfe019336abf9ee8e6642f24244e5762544583) | `gpu-text` |
| [apps/gravity-pinball](https://github.com/CC-David-CC/gravity-pinball/tree/2120206d67fd73e306118201ed4dc555d22bf117) | `gravity-pinball` |
| [apps/grid-tools](https://github.com/CC-David-CC/grid-tools/tree/af09e8e210a32540b3e51521a44ec48d482cca1a) | `kiri-moto`, `mesh-tool` |
| [apps/gridcraft](https://github.com/CC-David-CC/gridcraft/tree/b47f28a789af39687456f3ddae281a7ebd54dd7c) | `gridcraft` |
| [apps/gusset-pattern-drafter](https://github.com/CC-David-CC/gusset-pattern-drafter/tree/c0b0b94abbc2572d181953d08244b406b105dd0e) | `sewing-pattern-drafter` |
| [apps/hdl-workbench](https://github.com/CC-David-CC/verisim/tree/8748c81bfb2f679c8dd08ea8267e42b37f5397f8) | `hdl-workbench` |
| [apps/help](https://github.com/CC-David-CC/help/tree/0da176cf96ff1a3805fc25b3a879b34e33fbc19b) | `help` |
| [apps/help-desk](https://github.com/CC-David-CC/help-desk/tree/dab96887c960ae0149dfd3bb07a663da33de3305) | `help-desk` |
| [apps/hiring](https://github.com/CC-David-CC/hiring/tree/f4c0871b41882fd1ccf1d464f340c7d09cbaf061) | `hiring` |
| [apps/honeydew](https://github.com/CC-David-CC/honeydew/tree/8ca302f644457ca909574384340f05bca9b32603) | `honeydew` |
| [apps/humanmotioncraft](https://github.com/CC-David-CC/HumanMotionCraft/tree/734c0dd99bf0a23445cbbd6dd9315079a20b6f1a) | `humanmotioncraft` |
| [apps/i-success](https://github.com/CC-David-CC/i-success/tree/a2cc1582f55c33d642dbe8d7fec8b8d23678221b) | `i-success` |
| [apps/image-editor](https://github.com/CC-David-CC/image-editor/tree/5124a05c49b6b984677469513fa4e058ee1420a5) | `image-editor` |
| [apps/image-studio](https://github.com/CC-David-CC/image-studio/tree/5977e009b4d60dadc3d09283becde2e5e83bb548) | `image-studio` |
| [apps/inventory](https://github.com/CC-David-CC/inventory/tree/521019838faedd0406113d67918f7606878ee8b7) | `inventory` |
| [apps/invoicing](https://github.com/CC-David-CC/invoicing/tree/aa99571c9881f4982003e86411106972d0c957e6) | `invoicing` |
| [apps/isobar](https://github.com/CC-David-CC/isobar/tree/9944806d8b31fd9f6e6993c7141dadc510ec55de) | `weather-maps` |
| [apps/jsketcher](https://github.com/CC-David-CC/jsketcher/tree/518a4666cfc5c94acb153f0cd315a2ca1625eb2f) | `jsketcher` |
| [apps/kinetic-relay](https://github.com/CC-David-CC/kinetic-relay/tree/dfa58d3032fcc7332b861da9d05f263990c883e0) | `kinetic-relay` |
| [apps/lantern-leap](https://github.com/CC-David-CC/lantern-leap/tree/f40eb80b910af2d4eeb456164762d413bca632e9) | `lantern-leap` |
| [apps/ledger](https://github.com/CC-David-CC/ledger/tree/44396fe27918e956547de3b0554740eb7ca4db8f) | `ledger` |
| [apps/legal-case-management](https://github.com/CC-David-CC/legal-case-management/tree/8ab3f42f3d21c176d58e21cd9ba5af9d45d47923) | `legal-case-management` |
| [apps/lemon-studio](https://github.com/CC-David-CC/Lemon-Studio/tree/53d734362494414e38756b50e8a0c139fb04d38a) | `lemon-studio` |
| [apps/lightcraft](https://github.com/CC-David-CC/lightcraft/tree/5798822d5e9b86b456cd6b2575dfd14cd494c6ff) | `lightcraft` |
| [apps/linux](https://github.com/CC-David-CC/linux/tree/92bf0373616ca018b2adcf2cd5755d9f3e6ca620) | — |
| [apps/linux-x11](https://github.com/CC-David-CC/linux-x11/tree/f76c5e19c0b53a689ecb9668c25a1e6923ec0c54) | `linux-x11` |
| [apps/linux-x11-arm64](https://github.com/CC-David-CC/linux-x11-arm64/tree/2ea0a52b5fe5d16db9da07e92df9107c05e134a7) | `linux-x11-arm64` |
| [apps/lovecraft](https://github.com/CC-David-CC/LoveCraft/tree/be16cea0d94d143b3cccd0651a5dc985f1f8321e) | `lovecraft` |
| [apps/mailcraft](https://github.com/CC-David-CC/mailcraft/tree/4f4670c18623934a8ea08504d14a951b8ac40739) | `mailcraft` |
| [apps/marble-works](https://github.com/CC-David-CC/marble-works/tree/ecba334c74e55b8f7440a73232666be2d091ee22) | `marble-works` |
| [apps/market-math](https://github.com/CC-David-CC/market-math/tree/2c2e56476c604c99f546e9c8f264fe42fd879882) | `market-math` |
| [apps/matcraft](https://github.com/CC-David-CC/matcraft/tree/f91d07b74a58b17a02850bbafde6fdaefe9072e6) | `matcraft` |
| [apps/materialcraft](https://github.com/CC-David-CC/materialcraft/tree/a13a40b2ea31a319348f09afc8a616a5bc05f4a2) | `materialcraft` |
| [apps/math-path](https://github.com/CC-David-CC/math-path/tree/bae89640abef45d0a7d65d704d754ed9d40e1a68) | `math-path` |
| [apps/mathcraft](https://github.com/CC-David-CC/mathcraft/tree/f983f10c2a95d61b8efa0b02ef94fdb083a4d742) | `mathcraft` |
| [apps/mathcraft2](https://github.com/CC-David-CC/MathCraft-upstream/tree/06ce75d2c9712169cb2a801becb2945eb135b45c) | `mathcraft2` |
| [apps/memory-garden](https://github.com/CC-David-CC/memory-garden/tree/3e44eb02768f22bd1b9b309408abd70c169fa7f7) | `memory-garden` |
| [apps/metriccraft](https://github.com/CC-David-CC/metriccraft/tree/0fa962194bd99bdcd44dc6ba29ef290d597bc2f8) | `metriccraft` |
| [apps/microduck](https://github.com/CC-David-CC/microduck/tree/daabd956b96fe93a1bead77cdf23b1f7c770c417) | — |
| [apps/mixstudio](https://github.com/CC-David-CC/MixStudio/tree/e2b2cb7a4924de41b7b6f526770fe16821ca6feb) | `mixstudio` |
| [apps/narrator](https://github.com/CC-David-CC/webos-narrator/tree/6d35e7adf773d654a9281a44d2b141259f39ed4e) | `narrator` |
| [apps/notebook](https://github.com/CC-David-CC/notebook/tree/ea0c9700bfdddbaab0ddfd538fc5f9037dbd5616) | `notebook` |
| [apps/notecraft](https://github.com/CC-David-CC/notecraft/tree/3c8df29af5c9fac6515dcf874dd796de5b50ea3a) | `notecraft` |
| [apps/opencadstudio](https://github.com/CC-David-CC/OpenCADStudio/tree/eed6c826dcc4ff29720ed75ac921176507eaeae1) | `opencadstudio` |
| [apps/opencharts](https://github.com/dylanpersonguy/OpenCharts/tree/399e27538d8150796571dbdecbe920a54b771de4) | — |
| [apps/orbital-courier](https://github.com/CC-David-CC/orbital-courier/tree/1f0ea71f0606b2221f5969b77af9759914d631e6) | `orbital-courier` |
| [apps/owl-companion](https://github.com/CC-David-CC/owl-companion/tree/b24e1743d16e9c0f9927a009dd3b0b86aa742857) | `owl-companion` |
| [apps/oxiguitar](https://github.com/CC-David-CC/oxiguitar/tree/4ee1dbeeedbae58f72d7ba7684abb8d5bbe0a616) | `oxiguitar` |
| [apps/oxybrush](https://github.com/CC-David-CC/OxyBrush/tree/50e5061bcb9be92a742fd45a7c5b6e95bdae9583) | `oxybrush` |
| [apps/paint-rs](https://github.com/CC-David-CC/paint.rs/tree/c2b43a3148e21b7e078a2288e0f151685d24c78d) | `paint-rs` |
| [apps/paintcraft](https://github.com/CC-David-CC/PaintCraft/tree/36d805a3f44099f69121e13b4d05cb1c40266a7d) | `paintcraft` |
| [apps/pcb-design](https://github.com/CC-David-CC/pcb-design/tree/1dee68bb31ae678c395fce3a4e2dc56fd773dc01) | — |
| [apps/pcbcraft](https://github.com/CC-David-CC/pcbcraft/tree/63fc53ad7a94e6163213fa9828f837cc2d85fcac) | `pcbcraft` |
| [apps/pcbcraft-app](https://github.com/tangency-labs/pcbcraft-app/tree/35e03184c9e7e9673e0f832980a24b269a42749e) | — |
| [apps/pdf-viewer](https://github.com/CC-David-CC/pdf-viewer/tree/1d21e3390907e283ee2772067041a9c16366b0fe) | `pdf-viewer` |
| [apps/pdfcraft](https://github.com/CC-David-CC/pdfcraft/tree/cc096755d6d5d07974863166d4f6d5d35000b2e5) | `pdfcraft` |
| [apps/personal-template](https://github.com/CC-David-CC/personal-template/tree/b7c5259e4f0d34242cace8cc9f1fef23982ea3af) | — |
| [apps/photocraft](https://github.com/CC-David-CC/photocraft/tree/ccb875f54bcc7bd5a049ec5aa5d867e85085077e) | `photocraft` |
| [apps/physics-playground](https://github.com/CC-David-CC/physics-playground/tree/286858922b296dc9f704d8bc039ce9d52081d9ed) | `physics-playground` |
| [apps/picasso-suite](https://github.com/CC-David-CC/Picasso-Suite/tree/57362a8ee5df59aef2ef91aea42eb7bc5727b743) | `picasso-suite` |
| [apps/pico-simulator](https://github.com/CC-David-CC/pico-simulator/tree/cc83d67b755f95e2886460ba7ac3f2c31ee7d0a7) | `pico-simulator` |
| [apps/pixelcraft](https://github.com/CC-David-CC/PixelCraft/tree/705c39a740717b23655e653f99de94e4ba4dfb41) | `pixelcraft` |
| [apps/pocket-conquest](https://github.com/CC-David-CC/pocket-conquest/tree/823a51dbe62121f39c2af2f09cb052acb3b85abd) | `pocket-conquest` |
| [apps/pocket-golf](https://github.com/CC-David-CC/pocket-golf/tree/737912f43fa5b2c7cdf12f9b938a53ebf34ee9ad) | `pocket-golf` |
| [apps/pocket-rally](https://github.com/CC-David-CC/pocket-rally/tree/1c45238deac00386df16819438e18cde9735b88f) | `pocket-rally` |
| [apps/pohoda](https://github.com/CC-David-CC/pohoda/tree/aefd8199c641a6f9260691e3e09b0f056444bb4e) | `weather` |
| [apps/point-of-sale](https://github.com/CC-David-CC/point-of-sale/tree/4d0397968f5c3662ba93afa91f426688513d1cbe) | `point-of-sale` |
| [apps/pro-wave](https://github.com/CC-David-CC/Pro-Wave/tree/49bac4be9d55325bb4fed62a0e743f634e54fb0a) | `pro-wave` |
| [apps/procraft](https://github.com/CC-David-CC/procraft/tree/a04369d6648a6cf281b8e0b19ccf6c3115111812) | `procraft` |
| [apps/projectcraft](https://github.com/CC-David-CC/projectcraft/tree/d2f29aed7d378988f88fcbce4d6a897b610a44cf) | `projectcraft` |
| [apps/property-management](https://github.com/CC-David-CC/property-management/tree/0165ddf112c33fe09db015527c819e22cbe1225a) | `property-management` |
| [apps/prosecraft](https://github.com/CC-David-CC/ProseCraft/tree/9f8faf662ad9db31da110268c9f4a084dbef9ed5) | `prosecraft` |
| [apps/reactive-control-desk](https://github.com/CC-David-CC/reactive-control-desk/tree/9f3561bb23dbb42278c3dbbb5850ed28259c8325) | `reactive-control-desk` |
| [apps/records](https://github.com/CC-David-CC/records/tree/055369de5f728c9610523b4cd4cf189be855f824) | `records` |
| [apps/remote-desktop](https://github.com/CC-David-CC/noVNC/tree/7f330ed45ea189da7bf4452e50e6fbfc5d5eccb1) | `remote-desktop` |
| [apps/replicad](https://github.com/CC-David-CC/replicad/tree/ac2f0290fe0870cf479dc1d8208dd6b62353eb4a) | `replicad` |
| [apps/retake](https://github.com/CC-David-CC/altered-audio-editor/tree/10cc7ec471b1a99cfaea3590cf16afdad7685c21) | `retake` |
| [apps/rhythm-garden](https://github.com/CC-David-CC/rhythm-garden/tree/eaaf7bef069969cf703d9302bc57a24b160b1c25) | `rhythm-garden` |
| [apps/riscv-rust](https://github.com/CC-David-CC/riscv-rust/tree/7d23dfa90b56f03aa43a479793e9cb83d2707919) | `riscv-rust` |
| [apps/robot-workbench](https://github.com/CC-David-CC/robot-workbench/tree/e2716bc3f64cbbd4dcae590fc6ee1f76ad45abb0) | `robot-workbench` |
| [apps/rule-detective](https://github.com/CC-David-CC/rule-detective/tree/0a6c3dde341e48e7c9e82116d86d810d96c8dac9) | `rule-detective` |
| [apps/rustirc](https://github.com/CC-David-CC/RustIRC/tree/6bd17f67febf9e8e852ed6fd84f90a8952abf74a) | `rustirc` |
| [apps/scene-viewer](https://github.com/CC-David-CC/scene-viewer/tree/78c066181a883a49894ad624376ba87903ca1f7c10a2b5163cb5227c799d8c0f) | `scene-viewer` |
| [apps/scriobh](https://github.com/CC-David-CC/scriobh/tree/afc3feb3038781dc723d9342459d813d44fbf2eb) | `scriobh` |
| [apps/shifts](https://github.com/CC-David-CC/shifts/tree/2770a21b8f05ab07cb5b46faf0660ef53be01087) | `shifts` |
| [apps/sketchcraft](https://github.com/CC-David-CC/sketchcraft/tree/6f89605086774ff2dd11565d067fc463a6048fa8) | `sketchcraft` |
| [apps/sky-courier](https://github.com/CC-David-CC/sky-courier/tree/5612cfd20310f4950f48b400ed64ac6a89cb11b7) | `sky-courier` |
| [apps/sling-targets](https://github.com/CC-David-CC/sling-targets/tree/4f576d2bc1f0ed71d7515ea04da6be0662758306) | `sling-targets` |
| [apps/snake-garden](https://github.com/CC-David-CC/snake-garden/tree/9c8a57b0208f682361759801c67c9bd5b7666f79) | `snake-garden` |
| [apps/softfpga](https://github.com/CC-David-CC/softfpga/tree/e96347a3f6338468abe773632111d6d7903bf251) | `softfpga` |
| [apps/solidcraft](https://github.com/CC-David-CC/solidcraft/tree/3d0584e96cef56ba127ed9eb05cc7e44916d414e) | `solidcraft` |
| [apps/solitaire](https://github.com/CC-David-CC/solitaire/tree/fdd6c008f6b3e17e01688421603168efbd6f17c0) | `solitaire` |
| [apps/soundcraft](https://github.com/CC-David-CC/soundcraft/tree/ad2c1255ba3beb621137e641e4d37f3781442771) | `soundcraft` |
| [apps/splat-studio](https://github.com/CC-David-CC/splat-studio/tree/7622eb659b9176031f797ea150960e309322ef68aab907c661bb6f5d31864057) | `splat-studio` |
| [apps/spreadsheet](https://github.com/CC-David-CC/spreadsheet/tree/82c7f28962f990a18d54a87cb0cc606a3abad9c8) | `spreadsheet` |
| [apps/stack-balance](https://github.com/CC-David-CC/stack-balance/tree/75849862dcc4cbd06e7f56250b2d0c4d9b74af16) | `stack-balance` |
| [apps/stitch-converter](https://github.com/CC-David-CC/stitch-converter/tree/bdbc3b954c25b94bb5a2f3cfc9840a6c4ecf4679) | `stitch-converter` |
| [apps/story-cards](https://github.com/CC-David-CC/story-cards/tree/e7fae3146a1bf95a380533306cfd5c183a1e474f) | `story-cards` |
| [apps/subcraft](https://github.com/CC-David-CC/subcraft/tree/7b814def71b8bf142d0a4654efa9a834513dbf99) | `subcraft` |
| [apps/suhina](https://github.com/CC-David-CC/suhina-daw/tree/9aa407a2f3a09bc17d152974c4ac54138d7c617e) | `suhina` |
| [apps/surveys](https://github.com/CC-David-CC/surveys/tree/abfb1e22cf2c98103cb416318c5a3049844b85d1) | `surveys` |
| [apps/svg-editor](https://github.com/CC-David-CC/svg-editor/tree/87e867972b31d617f8e11fc5fdfb21c045d04935) | `svg-editor` |
| [apps/tabletop-bot-arena](https://github.com/CC-David-CC/tabletop-bot-arena/tree/87807ed19e3aea3f33146b2e1d57f4a1e4206e39) | `tabletop-bot-arena` |
| [apps/target-garden](https://github.com/CC-David-CC/target-garden/tree/e56eba10aab829c788374b5a25d1aa6f5ef7c5b6) | `target-garden` |
| [apps/terminal](https://github.com/CC-David-CC/terminal/tree/4273361c3707a084b3690a38ceddfdc79731f406) | `terminal` |
| [apps/terminal-arm64](https://github.com/CC-David-CC/terminal-arm64/tree/805b2804cd12e0a25643cb5c4327a8361d9473c9) | `terminal-arm64` |
| [apps/text](https://github.com/CC-David-CC/text/tree/5a4b0bbd0a0b02a3a434d754d6ab03c87a36def2) | `text` |
| [apps/textcraft](https://github.com/CC-David-CC/textcraft/tree/5013ab7dfde6ed14f10bfcf55499576b21ad1226) | `textcraft` |
| [apps/texturecraft](https://github.com/CC-David-CC/texturecraft/tree/aa1983ec62ff99fbebfb04762046c7d0015c465a) | `texturecraft` |
| [apps/tile-islands](https://github.com/CC-David-CC/tile-islands/tree/c297890852dfcd77b412d6a8e92549d1ae3a4592) | `tile-islands` |
| [apps/time-tracking](https://github.com/CC-David-CC/time-tracking/tree/bb560c7e4ac0a80c1a18bd03010ec690cd775934) | `time-tracking` |
| [apps/town-clerk](https://github.com/CC-David-CC/Town-Clerk/tree/ba374d91577f48e14d239d3a3d5e53f0e1ef6c60201f74a4ba1b27433e932e6a) | `town-clerk` |
| [apps/tracedraw](https://github.com/CC-David-CC/tracedraw/tree/b4c6ccc2836701d07fca1fac04cfd14b3906d0a0) | `tracedraw` |
| [apps/transit](https://github.com/CC-David-CC/transit/tree/221a227533a4501117b12446167777751dc4db58) | `transit` |
| [apps/turnover](https://github.com/CC-David-CC/Turnover/tree/6aac8c628f499ca5eddcfde87d73ddc0ba279a6392cd75345af4435be066bb37) | — (Turnover appears in the desktop profile and bundle registry) |
| [apps/vectorcraft](https://github.com/CC-David-CC/vectorcraft/tree/2eebff98d8c8d88de03ae8adc88354db1f8fcb17) | `vectorcraft` |
| [apps/webos-chat](https://github.com/CC-David-CC/webos-chat/tree/85a2c71a2870da42788c577291bc322934139c25) | `webos-chat` |
| [apps/word-weaver](https://github.com/CC-David-CC/word-weaver/tree/c3fc00c1e8eec75a7ab0ca20a172b806e70caf8d) | `word-weaver` |
| [apps/wordcraft](https://github.com/CC-David-CC/wordcraft/tree/7f6a774fccf0d2defb61cf5cd9e827aa25915213) | `wordcraft` |
| [apps/workspace-wiki](https://github.com/CC-David-CC/workspace-wiki/tree/2da5ceb819408d3a1fa54f0593ce68034e10aeeb) | `workspace-wiki` |

### Platform and shared components

| Category | Sources at deployed revision |
| --- | --- |
| Platform (9) | [platform/accounts](https://github.com/CC-David-CC/accounts/tree/cce8ac4fb21d3a0260529655e7fa824072525329), [platform/desktop](https://github.com/CC-David-CC/desktop/tree/3eeca1bb357a6250698d22f156f38f6f27d1ca02), [platform/ledger](https://github.com/CC-David-CC/ledger-service/tree/64799888620c0229d7930083f416b968e048ef7e), [platform/login](https://github.com/CC-David-CC/login/tree/444e9e62e0bfa014ab3a3eedd5f339b42acdb312), [platform/publication](https://github.com/CC-David-CC/publication/tree/d16fbb2fb4e7df64ec4813b1491f79bdb86c592d), [platform/rendezvous](https://github.com/CC-David-CC/rendezvous/tree/ffdc50e680d57a637ec32f2d2e3a5a6e86623716), [platform/runtime](https://github.com/CC-David-CC/runtime/tree/ee1f68623ba0be2fa7e1d2a33576496337d3806e), [platform/services](https://github.com/CC-David-CC/webos-services/tree/f20ed485d90034a06c72aff2e1077201316e28dc), [platform/storage](https://github.com/CC-David-CC/storage/tree/c5bf9eeb2e499cbacbe435ce081a6792c79131d2) |
| Engines (9) | [engines/ffmpeg](https://github.com/CC-David-CC/engine-ffmpeg/tree/f076ef7e2a765721c9e858bf6c737f0d0c5391bb), [engines/manifold](https://github.com/CC-David-CC/engine-manifold/tree/4f7e212191d0756428a44927ef82828243a2f23c), [engines/occt-interpreter](https://github.com/CC-David-CC/engine-opencascade/tree/1a3fe7de54bd1449f99682bdcce7588be91a38a2), [engines/onnx-runtime](https://github.com/CC-David-CC/engine-onnx-runtime/tree/2152e0412e8152bb75cc71a86aaef7d4293045a8), [engines/opencascade-js](https://github.com/CC-David-CC/engine-opencascade-js/tree/3adbbc6691b9ff5a40132e36522d335abe84ecd9), [engines/smlib-wasm](https://github.com/CC-David-CC/engine-smlib-wasm/tree/1ffd5708dd19bc10525dc3c99e6cf0019f41ff77), [engines/speech](https://github.com/CC-David-CC/engine-speech/tree/5e65c9a22b8de9865dedd96a00505e07bc917601), [engines/usd-brep](https://github.com/CC-David-CC/engine-usd-brep/tree/3fd5b9548d19aa8c12c29bc9637a96d42a06f8a5), [engines/v86](https://github.com/CC-David-CC/engine-v86/tree/9019aa65bf60578fb342830b36315e466d39fb51) |
| Libraries (20) | [libraries/codemirror](https://github.com/CC-David-CC/codemirror/tree/04feb7de7695fbed4dfc145e657b7fc288927d97), [libraries/craft-libs](https://github.com/CC-David-CC/craft-libs/tree/94981849457596b032355f74144cdd91c04d5df5), [libraries/echarts](https://github.com/CC-David-CC/echarts/tree/00073db60a098c5b567c2de788e52c71cb481dea), [libraries/egui](https://github.com/CC-David-CC/egui/tree/2d0ae4b4270e76c431fd62d3512237579ed6c26f), [libraries/gltf-transform](https://github.com/CC-David-CC/gltf-transform/tree/eacdc40c223175a275b534d58d59e3de7e356945), [libraries/learning-game-core](https://github.com/CC-David-CC/learning-game-core/tree/a1f3db3987fa0a89aad6eab359d90c9f49f24454), [libraries/maplibre](https://github.com/CC-David-CC/maplibre/tree/66a2fc39deb2fd45d813cfa69f4bf3421c9dae59), [libraries/mermaid](https://github.com/CC-David-CC/mermaid/tree/21d0736b0fe7d266649ef3f951c688602ab37e9b), [libraries/network-policy](https://github.com/CC-David-CC/network-policy/tree/5bba00d90a8aea770e2ffb73299c241a73812519), [libraries/pdfme](https://github.com/CC-David-CC/pdfme/tree/d92b28b8c14477c483c429feff1f55693ccc71b4), [libraries/plotly](https://github.com/CC-David-CC/plotly/tree/ec47dcd4db61d2a3dde87e431ff9c38545cb9965), [libraries/tanstack-virtual](https://github.com/CC-David-CC/tanstack-virtual/tree/2d36b30045bc258da1cb5caced35cfaca40850c5), [libraries/tone](https://github.com/CC-David-CC/tone/tree/db31ef6db34249c0f61d0a592b692340f4da62d8), [libraries/transformers](https://github.com/CC-David-CC/transformers/tree/b122b539a116b63964c95a7fee69914a3ea41067), [libraries/trystero](https://github.com/CC-David-CC/trystero/tree/7bac5673e32a6bf1665d30a9aee494ced8cdea82), [libraries/wavesurfer](https://github.com/CC-David-CC/wavesurfer/tree/1554e70ffebfc9060bf0c73c2a054d24a6d80c71), [libraries/webtorrent](https://github.com/CC-David-CC/webtorrent/tree/a53c2caf06b694ffbd550abf57c9a7a2df86a1dd), [libraries/winit](https://github.com/UCS-Care-Group/winit/tree/758a50e35a928dbf72bf05ae91f12fee7a540a83), [libraries/yjs](https://github.com/CC-David-CC/yjs/tree/8cb9c3b76b539ad5c8489bed4b572dabc63eb23e), [libraries/zip](https://github.com/CC-David-CC/zip/tree/c55e2e4ad840a055c61fb2c5ea328bb7723483f0) |
| Assets (2) | [assets/craft-fonts](https://github.com/CC-David-CC/craft-fonts/tree/9ffb3a717e081a817470c5efe68fe314ca16c987), [assets/craft-i18n](https://github.com/CC-David-CC/craft-i18n/tree/e56d26244bbac099bfd42e23fb12f78a4be418a7) |
| Tooling (1) | [tooling/craft-common-actions](https://github.com/storytold/craft-common-actions/tree/c8f4b6ec2a894285213c341611b6b023b0b3e469) |
| Legacy (1) | [legacy/rooms](https://github.com/CC-David-CC/rooms/tree/23228947bf72f166937327ccd9faa8f0ba3eab30) |

## Historical build and integration notes

The following tables began with the November 24 source catalog and include later component notes. Their status column records observations from those releases. Use the December 5 tables above for the deployed source revisions and launcher list.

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
| P3 | [apps/pcbcraft](https://github.com/CC-David-CC/pcbcraft/tree/407944c8cc33b063cde24fcf48cc9ade8cfe5621) | Board editor and command-line interface with a Rust/WASM browser target | `apps/pcbcraft-web/Cargo.toml` · cargo | Live · pcbcraft |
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
| P2 | [apps/metriccraft](https://github.com/CC-David-CC/metriccraft/tree/0fa962194bd99bdcd44dc6ba29ef290d597bc2f8) | Report editor, data imports and editable report files. | `Cargo.toml` | Live · metriccraft · [Galaxy S10+ evidence](https://github.com/CC-David-CC/desktop/blob/webos/metriccraft-status-layout/active-system/webos-app-bridges/metriccraft/docs/webos-qa/PHONE.md) |
| P2 | [apps/notecraft](https://github.com/CC-David-CC/notecraft/tree/8a72dae6838966a21b7351804947d1d5aac53e05) | Notebook and note editing. | `app.mjs` | Live · notecraft |
| P2 | [apps/pdf-viewer](https://github.com/CC-David-CC/pdf-viewer/tree/dbf0ddebd75323e7f00311d5f7dfe7bcefb3ff9c) | Account files · browser rendering · PDF.js dependency · existing browser host | `index.mjs` · js | Source. No separate launcher in this manifest. |
| P2 | [apps/pdfcraft](https://github.com/CC-David-CC/pdfcraft/tree/1eab1a0327a9c37372b970ebbd09c7b0c8ae56d8) | Native browser PDF engine · shared account Storage · Desktop document activation · account-scoped recovery/preferences | `webos/build.py` · craft-web | Live · pdfcraft |
| P2 | [apps/projectcraft](https://github.com/CC-David-CC/projectcraft/tree/251f396e341b370068efad5e723ed6f2f38a545f) | Project planning and editable project files. | `Cargo.toml` | Live · projectcraft · [Galaxy S10+ evidence](https://github.com/CC-David-CC/desktop/blob/webos/projectcraft-phone-files/active-system/webos-app-bridges/projectcraft/docs/webos-qa/PHONE.md) |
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
