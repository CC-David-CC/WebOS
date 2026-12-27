/** Parent-owned default routing; individual apps validate actual file contents. */
const spiceNetlist = /[.](?:cir|sp|spice)$/i;
const gcodeToolpath = /[.](?:gcode|gco|nc)$/i;
const stitchArtwork = /[.]stitch[.]svg$/i;
const stitchMachineFile = /[.](?:pes|dst|jef|exp|vp3|xxx)$/i;
export const isTextCraftSource = path => /[.](?:txt|md|markdown)$/i.test(path);
export const isMcraftPackage = path => /[.]mcraft$/i.test(path);
export const isSavedGamePath = path => /[.]game[.]json$/i.test(path);
export const isProjectJson = path => /[.]project[.]json$/i.test(path);
export const isFpgaSource = path => /[.](?:v|cst|pcf)$/i.test(path);
// MetricCraft and MaterialCraft share .mcraft. Inspect the ZIP directory without
// unpacking project data. Both editors still validate their own package contents.
function isMetricCraftPackage(data) {
  const bytes = data instanceof ArrayBuffer ? new Uint8Array(data) : data;
  if (!ArrayBuffer.isView(bytes) || bytes.byteLength < 22) return false;
  const zip = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  const u16 = offset => zip.getUint16(offset, true);
  const u32 = offset => zip.getUint32(offset, true);
  if (u32(0) !== 0x04034b50) return false;

  // The end record can follow up to 65,535 bytes of ZIP comment.
  const searchStart = Math.max(0, zip.byteLength - 22 - 0xffff);
  for (let end = zip.byteLength - 22; end >= searchStart; end--) {
    if (u32(end) !== 0x06054b50 || end + 22 + u16(end + 20) !== zip.byteLength) continue;
    if (u16(end + 4) !== 0 || u16(end + 6) !== 0) return false;
    let start = u32(end + 16), size = u32(end + 12), limit = end;
    if (start === 0xffffffff || size === 0xffffffff) {
      const locator = end - 20;
      if (locator < 0 || u32(locator) !== 0x07064b50 || u32(locator + 4) !== 0 || u32(locator + 16) !== 1) return false;
      const record = Number(zip.getBigUint64(locator + 8, true));
      if (record > locator - 56 || u32(record) !== 0x06064b50 || u32(record + 16) !== 0 || u32(record + 20) !== 0) return false;
      start = Number(zip.getBigUint64(record + 48, true));
      size = Number(zip.getBigUint64(record + 40, true));
      limit = record;
    }
    const stop = start + size;
    if (stop > limit || size < 46) return false;
    const decoder = new TextDecoder();
    let metricManifest = false;
    for (let entry = start; entry + 46 <= stop;) {
      if (u32(entry) !== 0x02014b50) return false;
      const nameStart = entry + 46, nameLength = u16(entry + 28);
      const next = nameStart + nameLength + u16(entry + 30) + u16(entry + 32);
      if (next > stop) return false;
      const name = decoder.decode(new Uint8Array(zip.buffer, zip.byteOffset + nameStart, nameLength));
      if (/^[^/]+[.]sbs$/i.test(name)) return false;
      metricManifest ||= name === 'project.mcraft.json';
      if (next === stop) return metricManifest;
      entry = next;
    }
    return false;
  }
  return false;
}

// The photo catalog exporter starts every ZIP with its uncompressed README.
// Read only that bounded prefix so ordinary archives keep their usual opener.
function isPhotoCatalogBackup(data) {
  const bytes = data instanceof ArrayBuffer ? new Uint8Array(data) : data;
  if (!ArrayBuffer.isView(bytes) || bytes.byteLength < 40) return false;
  const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (view.getUint32(0, true) !== 0x04034b50 || view.getUint16(8, true) !== 0 ||
      view.getUint16(26, true) !== 10) return false;
  const start = 40 + view.getUint16(28, true);
  const size = view.getUint32(18, true);
  if (size > bytes.byteLength - start || size < 96) return false;
  const decoder = new TextDecoder();
  if (decoder.decode(new Uint8Array(bytes.buffer, bytes.byteOffset + 30, 10)) !== 'README.txt') return false;
  const prefix = decoder.decode(new Uint8Array(bytes.buffer, bytes.byteOffset + start, Math.min(192, size)));
  return /^[^\r\n]{1,64} library backup \(browser version\)\r?\n\r?\nlibrary\/ +the catalog \(catalog[.]snap \+ catalog[.]log\),/.test(prefix);
}

export const isPly = path => /[.]ply$/i.test(path);

function isGaussianPly(data) {
  const bytes = data instanceof ArrayBuffer ? new Uint8Array(data) : data;
  if (!ArrayBuffer.isView(bytes)) return false;
  const header = new TextDecoder().decode(new Uint8Array(bytes.buffer, bytes.byteOffset, Math.min(bytes.byteLength, 65536)));
  const end = /^end_header\r?$/m.exec(header);
  if (!header.startsWith('ply') || !end) return false;
  const lines = header.slice(0, end.index).split(/\r?\n/);
  if (lines[0] !== 'ply' || !lines.includes('format binary_little_endian 1.0')) return false;
  const vertex = lines.findIndex(line => /^element vertex [0-9]+$/.test(line));
  if (vertex < 0) return false;
  const fields = new Set();
  for (const line of lines.slice(vertex + 1)) {
    if (line.startsWith('element ')) break;
    const field = /^property (?:float|float32|double|float64) (\w+)$/.exec(line);
    if (field) fields.add(field[1]);
  }
  return ['x','y','z','opacity','scale_0','scale_1','scale_2','rot_0','rot_1','rot_2','rot_3','f_dc_0','f_dc_1','f_dc_2']
    .every(name => fields.has(name));
}

const sceneViewer = {id:'scene-viewer',label:'Scene Viewer'};
const splatStudio = {id:'splat-studio',label:'Splat Studio'};
const robotWorkbench = {id:'robot-workbench',label:'Robot Workbench'};

/** Alternatives exposed by Files in their usual order. */
export function accountFileOpenChoices(path, data) {
  if (/[.](?:gp|gpx|gp[345])$/i.test(path))
    return [{id:'oxiguitar',label:'OxiGuitar'},{id:'guitarcraft',label:'GuitarCraft'}];
  if (/[.](?:musicxml|mxl)$/i.test(path))
    return [{id:'guitarcraft',label:'GuitarCraft'}];
  if (/[.]motion[.]json$/i.test(path)) return [{id:'motion-studio',label:'Motion Studio'},{id:'text',label:'Text Editor'}];
  if (/[.]glb$/i.test(path)) return [sceneViewer, robotWorkbench];
  if (/[.]gltf$/i.test(path)) return [sceneViewer, {id:'text',label:'Text Editor'}];
  if (isPly(path) && (data === undefined || isGaussianPly(data))) return [sceneViewer, splatStudio];
  if (/[.]ssproj$/i.test(path)) return [splatStudio];
  if (/[.]robotbench$/i.test(path)) return [robotWorkbench];
  if (/[.]clothcraft[.]json$/i.test(path)) return [{id:'clothcraft',label:'ClothCraft'},{id:'fashioncraft',label:'FashionCraft'}];
  if (/[.]obj$/i.test(path)) return [{id:'text',label:'Text Editor'},{id:'fashioncraft',label:'FashionCraft avatar'}];
  if (/[.](diacraft|vsdx|odg)$/i.test(path)) return [{id:'diacraft',label:'DiaCraft'}];
  if (isTextCraftSource(path)) return [{id:'text',label:'Text Editor'},{id:'textcraft',label:'TextCraft'}];
  if (/[.]svg$/i.test(path)) {
    const drawing = {id:'svg-editor',label:'Vector Editor (SVG-Edit)'};
    const stitches = {id:'stitch-converter',label:'Stitch Converter'};
    return stitchArtwork.test(path) ? [stitches, drawing] : [drawing, stitches];
  }
  if (/[.]prosecraft$/i.test(path)) return [{id:'prosecraft',label:'ProseCraft'},{id:'lovecraft',label:'LoveCraft'}];
  if (/[.]pdf$/i.test(path)) return [{id:'pdfcraft',label:'PdfCraft'},{id:'pdf-viewer',label:'PDF Viewer (PDF.js)'}];
  const workbench = {id:'analog-workbench',label:'Analog Workbench'};
  if (/[.]cir$/i.test(path)) return [{id:'circuit-lab',label:'Circuit Lab'},workbench,{id:'text',label:'Text Editor'}];
  if (/[.](asc|kicad_sch)$/i.test(path)) return [{id:'text',label:'Text Editor'},workbench];
  if (spiceNetlist.test(path)) return [{id:'circuit-lab',label:'Circuit Lab'},{id:'text',label:'Text Editor'}];
  if (gcodeToolpath.test(path)) return [{id:'gcode-preview',label:'G-code Preview'},{id:'text',label:'Text Editor'}];
  if (/[.]dxf$/i.test(path)) return [{id:'cadcraft',label:'CADCraft'},{id:'opencadstudio',label:'OpenCADStudio'}];
  if (isFpgaSource(path)) return [{id:'text',label:'Text Editor'},{id:'softfpga',label:'Virtual FPGA Board'}];
  if (isMcraftPackage(path)) return [{id:'materialcraft',label:'MaterialCraft'},{id:'metriccraft',label:'MetricCraft'}];
  if (/[.]csv$/i.test(path)) return [
    {id:'text',label:'Text Editor'},{id:'spreadsheet',label:'Spreadsheet'},{id:'data-explorer',label:'Data Explorer'}
  ];
  return [];
}

// Files only recognizes the checkpoint envelope. The game validates its payload.
function savedGameApp(data) {
  if (!(data instanceof ArrayBuffer) && !ArrayBuffer.isView(data)) return null;
  if (data.byteLength > 2 * 1024 * 1024) return null;
  try {
    const save = JSON.parse(new TextDecoder('utf-8', {fatal: true}).decode(data));
    if (!save || Array.isArray(save) || save.format !== 'ksu.game.save' || save.schemaVersion !== 1 ||
        !save.payload || typeof save.payload !== 'object' || Array.isArray(save.payload)) return null;
    if (save.contentVersion === '1' && Array.isArray(save.payload.worldSnapshot) && save.payload.worldSnapshot.length > 0) {
      if (save.appId === 'gravity-pinball' && save.kind === 'physics-checkpoint') return save.appId;
      if (save.appId === 'kinetic-relay' && save.kind === 'logical-snapshot') return save.appId;
    }
    if (save.contentVersion === '1') {
      const {payload} = save;
      if (save.appId === 'physics-playground' && save.kind === 'logical-snapshot' &&
          Number.isInteger(payload.tick) && Array.isArray(payload.records) && Array.isArray(payload.bodies) &&
          Array.isArray(payload.worldSnapshot) && payload.worldSnapshot.length > 0) return save.appId;
      if (save.appId === 'tabletop-bot-arena') {
        if (save.kind === 'match-snapshot' && Number.isInteger(payload.tick) &&
            Number.isInteger(payload.matchTicksLeft) && Array.isArray(payload.worldSnapshot) &&
            payload.worldSnapshot.length > 0) return save.appId;
        if (save.kind === 'cup-progress' && payload.paused === true && !('worldSnapshot' in payload) &&
            Number.isInteger(payload.cupRound) && Number.isInteger(payload.cupWins) &&
            Number.isInteger(payload.opponentIndex)) return save.appId;
      }
      if (save.appId === 'sling-targets' && save.kind === 'sling-targets-snapshot' &&
          Number.isInteger(payload.level) && Number.isInteger(payload.remainingShots) &&
          Array.isArray(payload.worldSnapshot) && payload.worldSnapshot.length > 0) return save.appId;
      if (save.appId === 'stack-balance' && save.kind === 'logical-snapshot' &&
          Number.isInteger(payload.challengeId) && Number.isInteger(payload.sequenceIndex) &&
          Array.isArray(payload.blocks)) return save.appId;
      if (save.kind === 'checkpoint' && save.gameBuild === 'unbound') {
        if (save.appId === 'sky-courier' && payload.kind === 'checkpoint' &&
            Number.isInteger(payload.stage) && Number.isFinite(payload.checkpointRoute) &&
            Number.isFinite(payload.route) && Array.isArray(payload.upgradeChoices)) return save.appId;
        if (save.appId === 'pocket-rally' && Number.isInteger(payload.trackId) &&
            [1, 2].includes(payload.handlingPreset) && Number.isInteger(payload.nextCheckpoint) &&
            payload.bestLaps && typeof payload.bestLaps === 'object' && !Array.isArray(payload.bestLaps)) return save.appId;
      }
      if (save.appId === 'lantern-leap' && save.kind === 'checkpoint' &&
          Number.isInteger(payload.levelId) && Number.isInteger(payload.checkpoint) &&
          Array.isArray(payload.collected)) return save.appId;
      if (save.appId === 'garden-defense' && save.kind === 'logical-snapshot' &&
          Number.isInteger(payload.mapId) && Number.isInteger(payload.wave) &&
          Array.isArray(payload.towers) && Array.isArray(payload.enemies)) return save.appId;
    }
    if (save.appId === 'pocket-golf' && save.kind === 'pocket-golf-checkpoint/1' && save.contentVersion === '1') {
      return 'pocket-golf';
    }
    if (save.appId === 'memory-garden' && save.kind === 'logical-snapshot' && data.byteLength <= 1024 * 1024) {
      return 'memory-garden';
    }
  } catch {
    // Unrecognized JSON remains available through the ordinary text action.
  }
  return null;
}

export function accountFileApp(path, sourceApp, data) {
  if (sourceApp==='files' && /[.]motion[.]json$/i.test(path)) return 'motion-studio';
  if(sourceApp==='files'){
    const game = isSavedGamePath(path) && savedGameApp(data);
    if (game) return game;
    if (/[.](glb|gltf)$/i.test(path) || (isPly(path) && isGaussianPly(data))) return 'scene-viewer';
    if (/[.]ssproj$/i.test(path)) return 'splat-studio';
    if (/[.]robotbench$/i.test(path)) return 'robot-workbench';
    if (/[.]ifc$/i.test(path)) return 'bimcraft';
    if (path.toLowerCase().endsWith('.accountingbook')) return 'accounting';
    if (path.toLowerCase().endsWith('.expensebook')) return 'expenses';
    if (path.toLowerCase().endsWith('.invoicebook')) return 'invoicing';
    if (path.toLowerCase().endsWith('.contractbook')) return 'contracts';
    if (path.toLowerCase().endsWith('.helpdesk')) return 'help-desk';
    if (path.toLowerCase().endsWith('.crmpipeline')) return 'crm';
    if (path.toLowerCase().endsWith('.stockroom')) return 'inventory';
    if (path.toLowerCase().endsWith('.timesheet')) return 'time-tracking';
    if (path.toLowerCase().endsWith('.posregister')) return 'point-of-sale';
    if (path.toLowerCase().endsWith('.captable')) return 'cap-table';
    if (path.toLowerCase().endsWith('.fieldservice')) return 'field-service';
    if (path.toLowerCase().endsWith('.legalcase')) return 'legal-case-management';
    if (path.toLowerCase().endsWith('.childcare')) return 'childcare';
    if (path.toLowerCase().endsWith('.propertymgmt')) return 'property-management';
    if (path.toLowerCase().endsWith('.assetregister')) return 'asset-register';
    if (path.toLowerCase().endsWith('.fleet')) return 'fleet';
    if (path.toLowerCase().endsWith('.shifts')) return 'shifts';
    if (path.toLowerCase().endsWith('.hiring')) return 'hiring';
    if (path.toLowerCase().endsWith('.workspacewiki')) return 'workspace-wiki';
    if (path.toLowerCase().endsWith('.survey')) return 'surveys';
    if (/[.]records$/i.test(path)) return 'records';
    if (/[.]projectcraft$/i.test(path)) return 'projectcraft';
    if (isMcraftPackage(path) && isMetricCraftPackage(data)) return 'metriccraft';
    if (spiceNetlist.test(path)) return 'circuit-lab';
    if (gcodeToolpath.test(path)) return 'gcode-preview';
    if (/[.]pico$/i.test(path)) return 'pico-simulator';
    if (/[.]esp32lab[.]json$/i.test(path)) return 'esp32sim';
    if (/[.]riscvlab[.]json$/i.test(path)) return 'riscv-rust';
    if (/[.]mixstudio[.]json$/i.test(path)) return 'mixstudio';
    if (/[.]altaudio$/i.test(path)) return 'retake';
    if (/[.]suhina$/i.test(path)) return 'suhina';
    if (/[.]prowave$/i.test(path)) return 'pro-wave';
    if (/[.](?:kml|kmz)$/i.test(path)) return 'earthcraft';
    if (/[.]fdawmz$/i.test(path)) return 'freedawm';
    if (/[.](?:pcsp|picasso)$/i.test(path)) return 'picasso-suite';
    if (/[.]flm$/i.test(path)) return 'honeydew';
    if (/[.]fw[.]png$/i.test(path)) return 'firecraft';
    if (/[.]pixel$/i.test(path)) return 'pixelcraft';
    if (/[.]lemon$/i.test(path)) return 'lemon-studio';
    if (/[.]zip$/i.test(path) && isPhotoCatalogBackup(data)) return 'chromaforge';
    if (/[.]procraft$/i.test(path)) return 'procraft';
    if (/[.]oxb$/i.test(path)) return 'oxybrush';
    if (isProjectJson(path) && (data instanceof ArrayBuffer || ArrayBuffer.isView(data))) {
      try {
        const project = JSON.parse(new TextDecoder().decode(data));
        if (project?.format === 'humanmotioncraft.project') return 'humanmotioncraft';
      } catch {
        // Files can still open other projects and malformed JSON in Text.
      }
    }
    if (/[.](?:gp|gpx|gp[345])$/i.test(path)) return 'oxiguitar';
    if (/[.](?:musicxml|mxl)$/i.test(path)) return 'guitarcraft';
    if (/[.]codisheet$/i.test(path)) return 'spreadsheet';
    if (/[.]codi-data[.]json$/i.test(path)) return 'data-explorer';
    if (/[.]codidoc$/i.test(path)) return 'document-editor';
    if (/[.]doc$/i.test(path) && data) {
      const bytes = data instanceof ArrayBuffer
        ? new Uint8Array(data,0,Math.min(data.byteLength,256))
        : new Uint8Array(data.buffer,data.byteOffset,Math.min(data.byteLength,256));
      const prefix = new TextDecoder().decode(bytes);
      if (/^\s*\{\s*"format"\s*:\s*"codi-document\/1"\s*,/.test(prefix)) return 'document-editor';
    }
  }
  if (/[.]hdl[.]json$/i.test(path)) return 'hdl-workbench';
  if (/[.]tdraw$/i.test(path)) return 'tracedraw';
  if (/[.]scriobh$/i.test(path)) return 'scriobh';
  if (/[.]subcraft$/i.test(path)) return 'subcraft';
  if (/[.]transitz?$/i.test(path)) return 'transit';
  if (/[.]mathcraft2$/i.test(path)) return 'mathcraft2';
  if (/[.]m$/i.test(path)) return 'matcraft';
  if (/[.]qproj$/i.test(path)) return 'cuepool';
  if (/[.]align[.]json$/i.test(path)) return 'align';
  if (/[.]pdraft$/i.test(path)) return 'sewing-pattern-drafter';
  if (/[.]prosecraft$/i.test(path)) return 'prosecraft';
  if (/[.]cdxml$/i.test(path)) return 'chiralcraft';
  if (/[.]fashioncraft[.]json$/i.test(path)) return 'fashioncraft';
  if (/[.]fontcraft$/i.test(path)) return 'fontcraft';
  if (/[.](diacraft|vsdx|odg)$/i.test(path)) return 'diacraft';
  if (/[.]clothcraft[.]json$/i.test(path)) return 'clothcraft';
  if (/[.]pdn$/i.test(path)) return 'paint-rs';
  if (stitchArtwork.test(path) || stitchMachineFile.test(path)) return 'stitch-converter';
  if (/[.]stitchfoundry$/i.test(path)) return 'embroidery-studio';
  if (/[.]replicad[.]json$/i.test(path)) return 'replicad';
  if (/[.]kiri$/i.test(path)) return 'kiri-moto';
  if (/[.]meshproj$/i.test(path)) return 'mesh-tool';
  if (/[.]hex$/i.test(path)) return 'arduino-simulator';
  if (/[.]logic[.]json$/i.test(path)) return 'digital-logic';
  if (/[.]bsc$/i.test(path)) return 'analog-workbench';
  if (/[.]circuit$/i.test(path)) return 'circuitjs';
  if (/[.]dez$/i.test(path)) return 'electronics-design';
  if (/[.]pcnd$/i.test(path)) return 'paintcraft';
  if (/[.]notecraft$/i.test(path)) return 'notecraft';
  const game = /[.](fraction-farm|market-math|math-path|pocket-conquest|rule-detective|tile-islands|word-weaver)[.]json$/i.exec(path);
  if (game) return game[1].toLowerCase();
  if (/[.](?:ipynb|(?:light|percent)[.]py)$/i.test(path)) return 'notebook';
  if (/[.]isuccess$/i.test(path)) return 'i-success';
  if (/[.]narration$/i.test(path)) return 'narrator';
  if (/[.]drakonpy$/i.test(path)) return 'drakon-python';
  if (/[.]drakonjs$/i.test(path)) return 'drakon-javascript';
  if (/[.]drakonsh$/i.test(path)) return 'drakon-bash';
  if (/[.]mathcraft$/i.test(path)) return 'mathcraft';
  if (/[.]calc[.]json$/i.test(path)) return 'calculator';
  if (['wordcraft','pdfcraft','gridcraft','deckcraft','photocraft','vectorcraft','figcraft','anicraft','lightcraft','designcraft','soundcraft','filmcraft','effectcraft','cadcraft','texturecraft','materialcraft','sketchcraft','solidcraft','pcbcraft','fieldcraft'].includes(sourceApp)) return sourceApp;
  if (/[.](docx|dotx|odt|rtf)$/i.test(path)) return 'wordcraft';
  if (/[.](png|jpe?g|webp)$/i.test(path)) return 'image-editor';
  if (/[.]svg$/i.test(path)) return 'svg-editor';
  if (/[.]excalidraw$/i.test(path)) return 'excalidraw';
  if (/[.]drawio$/i.test(path)) return 'diagrams-net';
  if (/[.]pdf$/i.test(path)) return 'pdfcraft';
  if (/[.]xlsx$/i.test(path)) return 'gridcraft';
  if (/[.](pptx|potx|ppsx|deckcraft)$/i.test(path)) return 'deckcraft';
  if (/[.]pcraft$/i.test(path)) return 'photocraft';
  if (/[.]vectorcraft$/i.test(path)) return 'vectorcraft';
  if (/[.]figcraft$/i.test(path)) return 'figcraft';
  if (/[.]anicraft$/i.test(path)) return 'anicraft';
  if (/[.]lightcraft$/i.test(path)) return 'lightcraft';
  if (/[.]designcraft$/i.test(path)) return 'designcraft';
  if (/[.]scraftz$/i.test(path)) return 'soundcraft';
  if (/[.]fcproj$/i.test(path)) return 'filmcraft';
  if (/[.]ecproj$/i.test(path)) return 'effectcraft';
  if (/[.]dwg$/i.test(path)) return 'opencadstudio';
  if (/[.]dxf$/i.test(path)) return 'cadcraft';
  if (/[.]tcraft$/i.test(path)) return 'texturecraft';
  if (/[.]mcraft$/i.test(path)) return 'materialcraft';
  if (/[.](sc|solidcraft|solvecraft)$/i.test(path)) return 'solidcraft';
  if (/[.]sketchcraft$/i.test(path)) return 'sketchcraft';
  if (/[.]pc$/i.test(path)) return 'pcbcraft';
  if (/[.]fieldcraft$/i.test(path)) return 'fieldcraft';
  if (/[.](cad|jsketcher[.]json)$/i.test(path)) return 'jsketcher';
  if (/[.](amss|wav|mp3|m4a|ogg|opus|webm|flac)$/i.test(path)) return 'audio-editor';
  return 'text';
}
