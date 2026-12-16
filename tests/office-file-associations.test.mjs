import test from 'node:test';
import assert from 'node:assert/strict';
import {mountAccountApp} from '../assembly/viewer/account-app.mjs';
import {craftProjectPath} from '../assembly/viewer/craft-account-storage.mjs';
import {accountFileApp,accountFileOpenChoices} from '../assembly/viewer/file-associations.mjs';

test('Motion Studio keeps the normal JSON and text routes',()=>{
  assert.equal(accountFileApp('Documents/Ad.MOTION.JSON','files'),'motion-studio');
  assert.deepEqual(accountFileOpenChoices('Documents/Ad.motion.json').map(a=>a.id),['motion-studio','text']);
  assert.equal(accountFileApp('Documents/Ad.json','files'),'text');
  assert.equal(accountFileApp('Documents/Ad.motion.json.txt','files'),'text');
});
test('Files routes supported account formats and preserves Text/WordCraft defaults',()=>{
  for(const [app,extensions] of Object.entries({text:['txt','py'],wordcraft:['docx','dotx','odt','rtf'],pdfcraft:['pdf'],gridcraft:['xlsx'],deckcraft:['pptx','potx','ppsx','deckcraft'],photocraft:['pcraft'],vectorcraft:['vectorcraft'],figcraft:['figcraft'],anicraft:['anicraft'],lightcraft:['lightcraft'],designcraft:['designcraft'],soundcraft:['scraftz'],filmcraft:['fcproj'],effectcraft:['ecproj'],cadcraft:['dxf'],texturecraft:['tcraft'],materialcraft:['mcraft'],sketchcraft:['sketchcraft'],solidcraft:['sc','solidcraft','solvecraft'],pcbcraft:['pc'],fieldcraft:['fieldcraft']})) {
    for(const extension of extensions)assert.equal(accountFileApp('Documents/a.'+extension.toUpperCase(),'files'),app);
  }
  assert.equal(accountFileApp('Documents/name.xlsx.txt','files'),'text');
  assert.equal(accountFileApp('Documents/Take.PROWAVE','files'),'pro-wave');
  for (const name of ['Harbor.KML', 'Route.kmz']) assert.equal(accountFileApp('Places/'+name,'files'),'earthcraft');
  assert.equal(accountFileApp('Documents/Take.prowave.txt','files'),'text');
  for (const extension of ['GP','GPX','GP5','GP4','GP3']) {
    assert.equal(accountFileApp('Documents/Score.'+extension,'files'),'oxiguitar');
  }
  assert.equal(accountFileApp('Documents/Score.gp.txt','files'),'text');
});
test('native Open remains in its owning app',()=>{
  for(const app of ['wordcraft','pdfcraft','gridcraft','deckcraft','photocraft','vectorcraft','figcraft','anicraft','lightcraft','designcraft','soundcraft','filmcraft','effectcraft','cadcraft','texturecraft','materialcraft','sketchcraft','solidcraft','pcbcraft','fieldcraft'])assert.equal(accountFileApp('Documents/other.txt',app),app);
});
test('Files opens DWG drawings in OpenCADStudio and offers both DXF editors',()=>{
  assert.equal(accountFileApp('Documents/Plan.DWG','files'),'opencadstudio');
  assert.equal(accountFileApp('Documents/Plan.DXF','files'),'cadcraft');
  assert.deepEqual(accountFileOpenChoices('Documents/Plan.DXF').map(app=>app.id),['cadcraft','opencadstudio']);
  assert.equal(accountFileApp('Documents/Plan.dwg.txt','files'),'text');
});
test('SolidCraft accepts native and legacy account design suffixes without permitting traversal', () => {
  const legacy=['.solidcraft','.solvecraft'];
  for (const name of ['Plate.sc','Original.SOLIDCRAFT','Old.solvecraft']) {
    const path='Documents/'+name;
    assert.equal(craftProjectPath(path,'.sc',legacy),path);
  }
  assert.throws(()=>craftProjectPath('../Plate.sc','.sc',legacy));
  assert.throws(()=>craftProjectPath('Documents/Plate.sc.txt','.sc',legacy));
  assert.throws(()=>craftProjectPath('Documents/Old.solidcraft','.sc'));
});


test('Files opens the restored native Office formats using the legacy document marker',()=>{
  const document=new TextEncoder().encode('{"format":"codi-document/1","document":{"type":"doc"}}');
  assert.equal(accountFileApp('Project.CODISHEET','files'),'spreadsheet');
  assert.equal(accountFileApp('Analysis.CODI-DATA.JSON','files'),'data-explorer');
  assert.equal(accountFileApp('Report.codidoc','files'),'document-editor');
  assert.equal(accountFileApp('Report.DOC','files',document),'document-editor');
  assert.equal(accountFileApp('Report.doc','files',document.buffer),'document-editor');
  assert.equal(accountFileApp('Legacy Word.doc','files',new Uint8Array([208,207,17,224])),'text');
  assert.equal(accountFileApp('Report.doc','files',new TextEncoder().encode('example codi-document/1')),'text');
  assert.equal(accountFileApp('Report.doc.txt','files',document),'text');
  assert.equal(accountFileApp('table.csv','files'),'text');
  assert.equal(accountFileApp('Report.doc','wordcraft',document),'wordcraft');
});


test('Open With menus retain the PDF and CSV defaults and offer their alternate viewers',()=>{
  for (const path of ['Documents/book.PDF','Documents/grid.CSV']) {
    assert.equal(accountFileOpenChoices(path)[0].id,accountFileApp(path,'files'));
  }
  assert.deepEqual(accountFileOpenChoices('book.pdf').map(app=>app.id),['pdfcraft','pdf-viewer']);
  assert.deepEqual(accountFileOpenChoices('table.csv').map(app=>app.id),['text','spreadsheet','data-explorer']);
  assert.deepEqual(accountFileOpenChoices('book.pdf.txt').map(choice=>choice.id),['text','textcraft']);
});

test('Files opens SPICE netlists in Circuit Lab with Text Editor available',()=>{
  for(const extension of ['cir','sp','SPICE']){
    const path='Documents/divider.'+extension;
    assert.equal(accountFileApp(path,'files'),'circuit-lab');
    assert.deepEqual(accountFileOpenChoices(path).map(choice=>choice.id),extension==='cir'?['circuit-lab','analog-workbench','text']:['circuit-lab','text']);
  }
  assert.equal(accountFileApp('Documents/filter.BSC','files'),'analog-workbench');
  for (const ext of ['asc','kicad_sch']) assert.deepEqual(accountFileOpenChoices('filter.'+ext).map(c=>c.id),['text','analog-workbench']);
  assert.equal(accountFileApp('Documents/divider.cir.txt','files'),'text');
  assert.deepEqual(accountFileOpenChoices('Documents/divider.cir.txt').map(choice=>choice.id),['text','textcraft']);
  assert.equal(accountFileApp('Documents/divider.circuit','files'),'circuitjs');
});

test('Files opens standard toolpaths in G-code Preview with Text Editor available',()=>{
  for (const extension of ['gcode','gco','NC']) {
    const path='Documents/print.'+extension;
    assert.equal(accountFileApp(path,'files'),'gcode-preview');
    assert.deepEqual(accountFileOpenChoices(path).map(choice=>choice.id),['gcode-preview','text']);
  }
  assert.equal(accountFileApp('Documents/print.gcode.txt','files'),'text');
});

test('Files routes a Pico project to Pico Simulator',()=>{
  assert.equal(accountFileApp('Documents/Blink.PICO','files'),'pico-simulator');
  assert.equal(accountFileApp('Documents/Blink.pico.txt','files'),'text');
});

test('Files routes ESP32 and RISC-V lab projects without changing generic Python or JSON',()=>{
  assert.equal(accountFileApp('Documents/Blink.ESP32LAB.JSON','files'),'esp32sim');
  assert.equal(accountFileApp('Documents/Boot.riscvlab.json','files'),'riscv-rust');
  assert.equal(accountFileApp('Documents/Blink.py','files'),'text');
  assert.equal(accountFileApp('Documents/Boot.json','files'),'text');
});
test('Files opens native audio sessions and keeps ordinary JSON, text and WAV files with their editors', () => {
  for (const [name, app] of [
    ['Harbor.MIXSTUDIO.JSON', 'mixstudio'], ['session.ALTAUDIO', 'retake'], ['piano.suhina', 'suhina'],
    ['notes.json', 'text'], ['session.altaudio.txt', 'text'], ['mix.mixstudio.json.bak', 'text'],
    ['piano.suhina.wav', 'audio-editor'],
  ]) assert.equal(accountFileApp('Documents/' + name, 'files'), app);
});

test('portable DAW sessions open in FreeDAWm and both manuscript editors can open a backup', () => {
  assert.equal(accountFileApp('Music/Holiday.FDAWMZ', 'files'), 'freedawm');
  assert.equal(accountFileApp('Music/Holiday.fdawmz.txt', 'files'), 'text');
  assert.equal(accountFileApp('Documents/Harbor.prosecraft', 'files'), 'prosecraft');
  assert.deepEqual(accountFileOpenChoices('Documents/Harbor.PROSECRAFT'), [
    {id:'prosecraft',label:'ProseCraft'}, {id:'lovecraft',label:'LoveCraft'},
  ]);
});

test('Files opens Picasso Suite edits and preserves unrelated file associations', () => {
  assert.equal(accountFileApp('Documents/First cut.PCSP', 'files'), 'picasso-suite');
  assert.equal(accountFileApp('Documents/First cut.picasso', 'files'), 'picasso-suite');
  assert.equal(accountFileApp('Documents/First cut.pcsp.txt', 'files'), 'text');
});

test('Files opens the selected diagram revision after upload or reports a stale or conflicting mirror', async t => {
  class Element extends EventTarget {
    style = {};
    replaceChildren() {}
    remove() {}
  }
  globalThis.HTMLElement = Element;
  const createElement = () => new Element();
  globalThis.document = {createElement};
  globalThis.window = {CODI_VIEWER_PROFILE: {apps: ['diagrams-net']}};
  t.after(() => { delete globalThis.document; delete globalThis.HTMLElement; delete globalThis.window; });
  const path = 'Documents/harbor.drawio', sha256 = 'a'.repeat(64);
  const edit = 'c'.repeat(64);
  for (const [kind, initial, refreshed, expectedSyncs, opens, pendingSave] of [
    ['account', null, {sha256}, 1, true],
    ['account', {sha256}, {sha256}, 0, true],
    ['account', null, {sha256: 'b'.repeat(64)}, 1, false],
    ['account', {sha256, status: 'conflict'}, {sha256, status: 'conflict'}, 1, false],
    ['anonymous', {sha256}, null, 0, true],
    ['anonymous', null, {sha256}, 0, false],
    ['account', {sha256: edit, status: 'pending'}, {sha256: edit, status: 'synced'}, 1, true, true],
  ]) {
    const owner = 'test-owner', win = {id: 1, title: 'Files'};
    const session = {public: {kind, sub: owner, sid: 'test-session'}};
    const context = {owner, valid: () => true, files: {}};
    let item = initial, accountRevision = sha256, syncs = 0, view;
    const opened = [];
    const host = {
      w: win, session: () => session, signal: new AbortController().signal,
      desktop: {windows: [win], activateAccountFile: () => false, open: (...args) => opened.push(args)},
      storage: {
        workspaceFileContext: async () => context, workspaceOwner: () => owner,
        workspaceMirrorContext: async () => ({...context, files: {
          stat: async key => { assert.equal(key, '/' + path); return item; },
          sync: async () => { syncs++; item = refreshed; if (pendingSave) accountRevision = edit; },
        }}),
      },
    };
    const files = mountAccountApp(props => {
      view = props;
      return {element: createElement(), dispose() {}};
    }, host, 'files');
    await files.ready;
    const titles = [];
    host.desktop.updateFilesDirectory = (w, directory) => titles.push([w.id, directory]);
    view.onDirectoryChange('Work/Assets');
    assert.deepEqual(titles, [[win.id, 'Work/Assets']]);
    context.valid = () => false;
    view.onDirectoryChange('Outdated');
    context.valid = () => true;
    assert.equal(titles.length, 1);
    // Files offers activation first and then reads the account. A just-saved
    // diagram must finish synchronizing before that read selects its revision.
    assert.equal(await view.activateFile({path}), false);
    if (opens) {
      await view.openFile({path, sha256: accountRevision});
      assert.deepEqual(opened, [['diagrams-net', {
        version: 1, storage: kind === 'anonymous' ? 'temporary' : 'mirror', path: '/' + path,
        sha256: pendingSave ? edit : sha256, owner,
      }]]);
    } else {
      await assert.rejects(view.openFile({path, sha256}), /changed or has a conflict/);
      assert.deepEqual(opened, []);
    }
    assert.equal(syncs, expectedSyncs);
    files.dispose();
    view.onDirectoryChange('Closed');
    assert.equal(titles.length, 1);
  }
});

test('Files opens saved Align projects without claiming other JSON or text',()=>{
  assert.equal(accountFileApp('Documents/Session.ALIGN.JSON','files'),'align');
  assert.equal(accountFileApp('Documents/Session.json','files'),'text');
  assert.equal(accountFileApp('Documents/Session.align.json.txt','files'),'text');
});
test('Virtual FPGA Board is an alternate opener for supported source and pin files',()=>{
  for(const extension of ['v','cst','PCF']){
    const path='Documents/Board.'+extension;
    assert.equal(accountFileApp(path,'files'),'text');
    assert.deepEqual(accountFileOpenChoices(path).map(choice=>choice.id),['text','softfpga']);
  }
  assert.deepEqual(accountFileOpenChoices('Documents/Board.v.txt').map(choice=>choice.id),['text','textcraft']);
});

function storedZip(names) {
  const files = [], directory = [];
  let offset = 0;
  for (const file of names) {
    const [name, contents = ''] = Array.isArray(file) ? file : [file];
    const bytes = Buffer.from(name), payload = Buffer.from(contents);
    const header = Buffer.alloc(30);
    header.writeUInt32LE(0x04034b50);
    header.writeUInt16LE(20, 4);
    header.writeUInt16LE(bytes.length, 26);
    header.writeUInt32LE(payload.length, 18);
    header.writeUInt32LE(payload.length, 22);
    files.push(header, bytes, payload);
    const entry = Buffer.alloc(46);
    entry.writeUInt32LE(0x02014b50);
    entry.writeUInt16LE(20, 4);
    entry.writeUInt16LE(20, 6);
    entry.writeUInt32LE(payload.length, 20);
    entry.writeUInt32LE(payload.length, 24);
    entry.writeUInt16LE(bytes.length, 28);
    entry.writeUInt32LE(offset, 42);
    directory.push(entry, bytes);
    offset += header.length + bytes.length + payload.length;
  }
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50);
  end.writeUInt16LE(names.length, 8);
  end.writeUInt16LE(names.length, 10);
  end.writeUInt32LE(Buffer.concat(directory).length, 12);
  end.writeUInt32LE(offset, 16);
  return Buffer.concat([...files, ...directory, end]);
}

test('Files opens standalone ProjectCraft and NoteCraft native files', () => {
  assert.equal(accountFileApp('Documents/Schedule.PROJECTCRAFT','files'),'projectcraft');
  assert.equal(accountFileApp('Documents/Notes.notecraft','files'),'notecraft');
  assert.equal(accountFileApp('Documents/Schedule.projectcraft.txt','files'),'text');
});

test('Files distinguishes MetricCraft from MaterialCraft archives sharing .mcraft', () => {
  const path = 'Documents/Forecast.MCRAFT';
  const metric = storedZip(['.gitignore','project.mcraft.json','report/report.json']);
  const material = storedZip(['package.sbs','project.mcraft.json']);
  assert.equal(accountFileApp(path,'files',metric),'metriccraft');
  assert.equal(accountFileApp(path,'files',Uint8Array.from(metric).buffer),'metriccraft');
  assert.equal(accountFileApp(path,'files',material),'materialcraft');
  assert.equal(accountFileApp(path,'files',metric.subarray(0,-3)),'materialcraft');
  assert.equal(accountFileApp(path,'files',Buffer.from('project.mcraft.json')),'materialcraft');
  assert.equal(accountFileApp('Documents/Forecast.mcraft.txt','files',metric),'text');
  assert.deepEqual(accountFileOpenChoices(path).map(choice=>choice.id),['materialcraft','metriccraft']);
});

test('TextCraft is an alternate opener for plain text and Markdown files', () => {
  for (const path of ['Documents/Notes.TXT', 'Documents/Notes.md', 'Documents/Notes.MARKDOWN', 'Documents/Board.v.txt']) {
    assert.equal(accountFileApp(path, 'files'), 'text');
    assert.deepEqual(accountFileOpenChoices(path).map(app => app.id), ['text', 'textcraft']);
  }
  assert.deepEqual(accountFileOpenChoices('Documents/Notes.md.bak'), []);
  assert.deepEqual(accountFileOpenChoices('Documents/Notes.py'), []);
});

test('Files routes the six independent editors and preserves existing garment and drawing formats', () => {
  const samples = {
    'Pattern.PDRAFT':'sewing-pattern-drafter', 'Novel.prosecraft':'prosecraft',
    'Formula.CDXML':'chiralcraft', 'Dress.fashioncraft.json':'fashioncraft', 'Faces.fontcraft':'fontcraft',
    'Plan.diacraft':'diacraft', 'Plan.VSDX':'diacraft', 'Plan.ODG':'diacraft',
    'Dress.clothcraft.json':'clothcraft', 'Map.drawio':'diagrams-net', 'Sketch.excalidraw':'excalidraw',
  };
  for (const [file,app] of Object.entries(samples)) {
    assert.equal(accountFileApp('Documents/'+file,'files'),app);
    assert.equal(accountFileApp(file+'.txt','files'),'text');
  }
  assert.deepEqual(accountFileOpenChoices('old.CLOTHCRAFT.JSON').map(x=>x.id),['clothcraft','fashioncraft']);
  assert.deepEqual(accountFileOpenChoices('model.obj').map(x=>x.id),['text','fashioncraft']);
});

test('editable IFC has a distinct Files route alongside the existing CAD and diagram formats', () => {
  for (const [path, app] of [['Building.IFC','bimcraft'], ['Building.ifc.txt','text'],
    ['Building.step','text'], ['Building.dwg','opencadstudio'], ['Building.dxf','cadcraft'],
    ['Building.drawio','diagrams-net'], ['Building.diacraft','diacraft']]) {
    assert.equal(accountFileApp(path, 'files'), app);
  }
});

test('Records uses its own project extension in Files', () => {
  assert.equal(accountFileApp('Documents/Base.RECORDS','files'),'records');
  assert.equal(accountFileApp('Base.records.json','files'),'text');
  assert.equal(accountFileApp('table.csv','files'),'text');
});

test('Files reopens Honeydew songs in their editor', () => {
  assert.equal(accountFileApp('Documents/Arrangement.flm', 'files'), 'honeydew');
  assert.equal(accountFileApp('Documents/Arrangement.FLM', 'files'), 'honeydew');
  assert.equal(accountFileApp('Documents/Arrangement.flm.txt', 'files'), 'text');
});

test('Files opens native drawing, sculpt and animation projects in their editors', () => {
  assert.equal(accountFileApp('Documents/Check.PROCRAFT', 'files'), 'procraft');
  assert.equal(accountFileApp('Documents/Sphere.oxb', 'files'), 'oxybrush');
  assert.equal(accountFileApp('Documents/Sphere.oxb.txt', 'files'), 'text');
  const filename = 'Documents/Gesture.PROJECT.JSON';
  const motion = new TextEncoder().encode(JSON.stringify({format:'humanmotioncraft.project', version:1}));
  assert.equal(accountFileApp(filename, 'files', motion), 'humanmotioncraft');
  assert.equal(accountFileApp(filename, 'files', motion.buffer), 'humanmotioncraft');
  for (const data of [undefined, Buffer.from('{}'), Buffer.from('{'), Buffer.from('{"format":"other.project"}')]) {
    assert.equal(accountFileApp(filename, 'files', data), 'text');
  }
  assert.equal(accountFileApp(filename + '.bak', 'files', motion), 'text');
});

test('Surveys project routing', () => {
  assert.equal(accountFileApp('Document.SURVEY', 'files'), 'surveys');
  assert.equal(accountFileApp('Document.survey.txt', 'files'), 'text');
});

test('Workspace Wiki project routing', () => {
  assert.equal(accountFileApp('Document.WORKSPACEWIKI', 'files'), 'workspace-wiki');
  assert.equal(accountFileApp('Document.workspacewiki.txt', 'files'), 'text');
});

test('Hiring project routing', () => {
  assert.equal(accountFileApp('Document.HIRING', 'files'), 'hiring');
  assert.equal(accountFileApp('Document.hiring.txt', 'files'), 'text');
});

test('Shifts project routing', () => {
  assert.equal(accountFileApp('Document.SHIFTS', 'files'), 'shifts');
  assert.equal(accountFileApp('Document.shifts.txt', 'files'), 'text');
});

test('Fleet project routing', () => {
  assert.equal(accountFileApp('Document.FLEET', 'files'), 'fleet');
  assert.equal(accountFileApp('Document.fleet.txt', 'files'), 'text');
});

test('Asset Register project routing', () => {
  assert.equal(accountFileApp('Document.ASSETREGISTER', 'files'), 'asset-register');
  assert.equal(accountFileApp('Document.assetregister.txt', 'files'), 'text');
});

test('Property Management project routing', () => {
  assert.equal(accountFileApp('Document.PROPERTYMGMT', 'files'), 'property-management');
  assert.equal(accountFileApp('Document.propertymgmt.txt', 'files'), 'text');
});

test('Childcare project routing', () => {
  assert.equal(accountFileApp('Document.CHILDCARE', 'files'), 'childcare');
  assert.equal(accountFileApp('Document.childcare.txt', 'files'), 'text');
});

test('Legal Case Management project routing', () => {
  assert.equal(accountFileApp('Document.LEGALCASE', 'files'), 'legal-case-management');
  assert.equal(accountFileApp('Document.legalcase.txt', 'files'), 'text');
});

test('Field Service project routing', () => {
  assert.equal(accountFileApp('Document.FIELDSERVICE', 'files'), 'field-service');
  assert.equal(accountFileApp('Document.fieldservice.txt', 'files'), 'text');
});

test('Cap Table project routing', () => {
  assert.equal(accountFileApp('Document.CAPTABLE', 'files'), 'cap-table');
  assert.equal(accountFileApp('Document.captable.txt', 'files'), 'text');
});

test('Point of Sale project routing', () => {
  assert.equal(accountFileApp('Document.POSREGISTER', 'files'), 'point-of-sale');
  assert.equal(accountFileApp('Document.posregister.txt', 'files'), 'text');
});

test('Time Tracking project routing', () => {
  assert.equal(accountFileApp('Document.TIMESHEET', 'files'), 'time-tracking');
  assert.equal(accountFileApp('Document.timesheet.txt', 'files'), 'text');
});

test('Inventory project routing', () => {
  assert.equal(accountFileApp('Document.STOCKROOM', 'files'), 'inventory');
  assert.equal(accountFileApp('Document.stockroom.txt', 'files'), 'text');
});

test('CRM project routing', () => {
  assert.equal(accountFileApp('Document.CRMPIPELINE', 'files'), 'crm');
  assert.equal(accountFileApp('Document.crmpipeline.txt', 'files'), 'text');
});

test('Help Desk project routing', () => {
  assert.equal(accountFileApp('Document.HELPDESK', 'files'), 'help-desk');
  assert.equal(accountFileApp('Document.helpdesk.txt', 'files'), 'text');
});

test('Contracts project routing', () => {
  assert.equal(accountFileApp('Document.CONTRACTBOOK', 'files'), 'contracts');
  assert.equal(accountFileApp('Document.contractbook.txt', 'files'), 'text');
});

test('Invoicing project routing', () => {
  assert.equal(accountFileApp('Document.INVOICEBOOK', 'files'), 'invoicing');
  assert.equal(accountFileApp('Document.invoicebook.txt', 'files'), 'text');
});

test('Expenses project routing', () => {
  assert.equal(accountFileApp('Document.EXPENSEBOOK', 'files'), 'expenses');
  assert.equal(accountFileApp('Document.expensebook.txt', 'files'), 'text');
});

test('Accounting project routing', () => {
  assert.equal(accountFileApp('Document.ACCOUNTINGBOOK', 'files'), 'accounting');
  assert.equal(accountFileApp('Document.accountingbook.txt', 'files'), 'text');
});

test('Files opens native sprite, layered drawing and audio projects', () => {
  for (const [file, app] of [
    ['garden.PIXEL', 'pixelcraft'], ['drawing.FW.PNG', 'firecraft'], ['song.LEMON', 'lemon-studio'],
    ['preview.png', 'image-editor'], ['song.lemon.txt', 'text'],
  ]) assert.equal(accountFileApp(file, 'files'), app);
});

test('Files recognizes the photo library backup inside its ZIP', () => {
  const readme = 'Chromaforge library backup (browser version)\n\nlibrary/      the catalog (catalog.snap + catalog.log), presets, view state and preferences\n';
  const catalog = storedZip([['README.txt', readme], 'library/catalog.log']);
  assert.equal(accountFileApp('Library.ZIP', 'files', catalog), 'chromaforge');
  assert.equal(accountFileApp('Archive.zip', 'files', storedZip([['README.txt', 'Notes'], 'photo.png'])), 'text');
  assert.equal(accountFileApp('Archive.zip', 'files', catalog.subarray(0, 52)), 'text');
  assert.equal(accountFileApp('Archive.zip', 'files'), 'text');
});

test('Files keeps stitch artwork and machine patterns with their converter', () => {
  for (const suffix of ['STITCH.SVG', 'pes', 'DST', 'jef', 'exp', 'vp3', 'xxx']) {
    assert.equal(accountFileApp('Documents/Sail.' + suffix, 'files'), 'stitch-converter');
  }
  assert.equal(accountFileApp('Documents/Sail.svg', 'files'), 'svg-editor');
  assert.equal(accountFileApp('Documents/Sail.stitch.svg.txt', 'files'), 'text');
  assert.deepEqual(accountFileOpenChoices('Sail.stitch.svg').map(app => app.id), ['stitch-converter', 'svg-editor']);
  assert.deepEqual(accountFileOpenChoices('Sail.svg').map(app => app.id), ['svg-editor', 'stitch-converter']);
});

test('Files opens 3D models and projects while restricting splat choices to Gaussian PLY', () => {
  assert.equal(accountFileApp('Board.GLB','files'),'scene-viewer');
  assert.equal(accountFileApp('Board.gltf','files'),'scene-viewer');
  assert.deepEqual(accountFileOpenChoices('Board.GLB').map(app=>app.id),['scene-viewer','robot-workbench']);
  assert.equal(accountFileApp('Room.ssproj','files'),'splat-studio');
  assert.equal(accountFileApp('Board.robotbench','files'),'robot-workbench');
  const header = fields => new TextEncoder().encode([
    'ply','format binary_little_endian 1.0','element vertex 1',
    ...fields.map(name=>'property float '+name),'end_header',''
  ].join('\n'));
  const ordinary = header(['x','y','z']);
  const gaussian = header(['x','y','z','opacity','scale_0','scale_1','scale_2','rot_0','rot_1','rot_2','rot_3','f_dc_0','f_dc_1','f_dc_2']);
  assert.equal(accountFileApp('Room.ply','files',gaussian),'scene-viewer');
  assert.deepEqual(accountFileOpenChoices('Room.ply',gaussian).map(app=>app.id),['scene-viewer','splat-studio']);
  assert.equal(accountFileApp('Mesh.ply','files',ordinary),'text');
  assert.deepEqual(accountFileOpenChoices('Mesh.ply',ordinary),[]);
});

const pocketGolfSave = {
  format: 'ksu.game.save',
  schemaVersion: 1,
  appId: 'pocket-golf',
  kind: 'pocket-golf-checkpoint/1',
  gameBuild: 'babylon-havok-9.33.1',
  contentVersion: '1',
  payload: {
    mode: 'holes',
    holeIndex: 0,
    strokes: [2, 0, 0, 0, 0, 0],
    completed: [null, null, null, null, null, null],
    ball: {x: 0, z: 0},
    lastSafe: {x: 0, z: 0},
    paused: true,
    finished: false,
    settings: {sound: true, volume: 0.5, reducedMotion: false, highContrast: false},
  },
};
const bytes = value => new TextEncoder().encode(JSON.stringify(value));

test('Files matches only a bounded Pocket Golf save envelope on the compound extension', () => {
  const path = 'Documents/Pocket Golf.GAME.JSON';
  assert.equal(accountFileApp(path, 'files', bytes(pocketGolfSave)), 'pocket-golf');
  assert.equal(accountFileApp(path, 'files', bytes(pocketGolfSave).buffer), 'pocket-golf');
  for (const data of [
    bytes({hello: 'world'}), bytes([pocketGolfSave]), bytes({...pocketGolfSave, appId: 'snake-garden'}),
    bytes({...pocketGolfSave, schemaVersion: 2}), bytes({...pocketGolfSave, kind: 'other'}),
    bytes({...pocketGolfSave, contentVersion: '2'}), bytes({...pocketGolfSave, payload: []}),
    Uint8Array.of(255), bytes(pocketGolfSave).subarray(1), new Uint8Array(2 * 1024 * 1024 + 1),
  ]) {
    assert.equal(accountFileApp(path, 'files', data), 'text');
  }
  assert.equal(accountFileApp('Documents/Pocket Golf.json', 'files', bytes(pocketGolfSave)), 'text');
  assert.equal(accountFileApp('Documents/Math Run.fraction-farm.json', 'files'), 'fraction-farm');
});

const memoryGardenSave = {
  format: 'ksu.game.save',
  schemaVersion: 1,
  appId: 'memory-garden',
  kind: 'logical-snapshot',
  gameBuild: 'rules-1',
  contentVersion: '1',
  payload: {size: 'practice', moves: 2},
};

test('Files recognizes Memory Garden checkpoints and leaves other JSON in Text Editor', () => {
  const path = 'Documents/Garden.GAME.JSON';
  assert.equal(accountFileApp(path, 'files', bytes(memoryGardenSave)), 'memory-garden');
  assert.equal(accountFileApp(path, 'files', bytes(memoryGardenSave).buffer), 'memory-garden');
  for (const input of [
    bytes({ordinary: true}), bytes({...memoryGardenSave, appId: 'chess-study'}),
    bytes({...memoryGardenSave, schemaVersion: 2}), bytes({...memoryGardenSave, kind: 'other'}),
    bytes({...memoryGardenSave, payload: null}), bytes({...memoryGardenSave, payload: []}),
    Uint8Array.of(255), new Uint8Array(1024 * 1024 + 1),
  ]) assert.equal(accountFileApp(path, 'files', input), 'text');
  assert.equal(accountFileApp('Documents/Garden.json', 'files', bytes(memoryGardenSave)), 'text');
});

const platformSaves = [
  {...memoryGardenSave, appId:'physics-playground',kind:'logical-snapshot',payload:{tick:3,records:[],bodies:[],worldSnapshot:[1,2]}},
  {...memoryGardenSave, appId:'tabletop-bot-arena',kind:'match-snapshot',payload:{tick:2,matchTicksLeft:100,worldSnapshot:[1,2]}},
  {...memoryGardenSave, appId:'tabletop-bot-arena',kind:'cup-progress',payload:{cupRound:1,cupWins:0,opponentIndex:0,paused:true}},
  {...memoryGardenSave, appId:'sling-targets',kind:'sling-targets-snapshot',payload:{level:1,remainingShots:2,worldSnapshot:[1,2]}},
  {...memoryGardenSave, appId:'stack-balance',kind:'logical-snapshot',payload:{challengeId:1,sequenceIndex:1,blocks:[]}},
  {...memoryGardenSave, appId:'sky-courier', kind:'checkpoint', gameBuild:'unbound', payload:{kind:'checkpoint', stage:1, checkpointRoute:300, route:350, upgradeChoices:[]}},
  {...memoryGardenSave, appId:'pocket-rally', kind:'checkpoint', gameBuild:'unbound', payload:{trackId:1, handlingPreset:1, nextCheckpoint:2, bestLaps:{}}},
  {...memoryGardenSave, appId:'lantern-leap', kind:'checkpoint', gameBuild:'unbound', payload:{levelId:1, checkpoint:0, collected:[]}},
  {...memoryGardenSave, appId:'garden-defense', payload:{mapId:1, wave:1, towers:[], enemies:[]}},
];

test('Files distinguishes Sky Courier, Pocket Rally, Lantern Leap and Garden Defense from unrelated JSON', () => {
  for (const save of platformSaves) {
    const path = 'Session.GAME.JSON';
    assert.equal(accountFileApp(path,'files',bytes(save)),save.appId);
    assert.equal(accountFileApp('Session.json','files',bytes(save)),'text');
    for (const changes of [
      {kind:'other'}, {contentVersion:'2'}, {payload:{}}, {format:'other'}, {schemaVersion:2},
      ...platformSaves.filter(other => other !== save).map(other => ({payload:other.payload})),
      ...Object.keys(save.payload).map(key => ({payload:{...save.payload,[key]:null}})),
    ]) assert.equal(accountFileApp(path,'files',bytes({...save,...changes})),'text');
  }
});

const physicsSaves = [
  {...memoryGardenSave, appId:'gravity-pinball', kind:'physics-checkpoint'},
  {...memoryGardenSave, appId:'kinetic-relay', kind:'logical-snapshot'},
].map(save => ({...save, payload:{tick:1, paused:true, worldSnapshot:[1,2,3]}}));

test('Files only dispatches supported game envelopes with a physics snapshot', () => {
  for (const save of physicsSaves) {
    const path = 'Table.GAME.JSON';
    assert.equal(accountFileApp(path,'files',bytes(save)),save.appId);
    assert.equal(accountFileApp('Table.json','files',bytes(save)),'text');
    for (const changes of [
      {appId:'text'}, {kind:'other'}, {contentVersion:'2'}, {payload:{}},
      {schemaVersion:2}, {payload:{worldSnapshot:[]}}, {format:'other'},
    ]) assert.equal(accountFileApp(path,'files',bytes({...save,...changes})),'text');
  }
});

test('Files inspects game bytes before window activation and opens the selected current revision', async t => {
  class Element extends EventTarget {
    style = {};
    replaceChildren() {}
    remove() {}
  }
  globalThis.HTMLElement = Element;
  globalThis.document = {createElement: () => new Element()};
  globalThis.window = {CODI_VIEWER_PROFILE: {apps: ['pocket-golf', 'memory-garden', 'text']}};
  t.after(() => { delete globalThis.document; delete globalThis.HTMLElement; delete globalThis.window; });
  const path = 'Documents/Project.game.json';
  const sha256 = 'a'.repeat(64);
  const scenarios = [pocketGolfSave, memoryGardenSave, ...physicsSaves, ...platformSaves].flatMap(save => ['account', 'anonymous'].map(kind => ({save, kind})));
  for (const {save, kind} of scenarios) {
    const owner = 'test-owner';
    const session = {public: {kind, sub: owner, sid: 'test-session'}};
    const ctx = {owner, valid: () => true, files: {}};
    const win = {id: 1, title: 'Files'};
    const calls = [];
    let item = {sha256, status: kind === 'account' ? 'pending' : 'synced'};
    let available = true;
    let view;
    const host = {
      w: win, session: () => session, signal: new AbortController().signal,
      desktop: {
        windows: [win], activateAccountFile() { assert.fail('Premature window activation'); },
        appAvailable: () => available,
        open: (...args) => calls.push(['game', ...args]),
        openAccountFile: (...args) => calls.push(['text', ...args]),
      },
      storage: {
        workspaceFileContext: async () => ctx, workspaceOwner: () => owner,
        workspaceMirrorContext: async () => ({...ctx, files: {
          stat: async key => { assert.equal(key, '/' + path); return item; },
          sync: async () => { calls.push(['sync']); if (item.status === 'pending') item = {...item, status: 'synced'}; },
        }}),
      },
    };
    const mounted = mountAccountApp(props => {
      view = props;
      return {element: new Element(), dispose() {}};
    }, host, 'files');
    await mounted.ready;
    assert.equal(await view.activateFile({path}), false);
    assert.deepEqual(calls.splice(0), kind === 'account' ? [['sync']] : []);
    const selection = {path, sha256, data: bytes(save)};
    await view.openFile(selection);
    assert.deepEqual(calls.splice(0), [['game', save.appId, {
      version: 1, storage: kind === 'anonymous' ? 'temporary' : 'mirror', path: '/' + path, sha256, owner,
    }]]);
    await view.openFile({...selection, data: bytes({hello: 'world'})});
    assert.deepEqual(calls.splice(0), [['text', 'text', {path, sha256, owner}, {matchAppOnly: true}]]);
    item = {...item, sha256: 'b'.repeat(64)};
    await assert.rejects(view.openFile(selection), /changed or has a conflict/);
    assert.deepEqual(calls.splice(0), kind === 'account' ? [['sync']] : []);
    item = {sha256, status: 'conflict'};
    await assert.rejects(view.openFile(selection), /changed or has a conflict/);
    assert.deepEqual(calls.splice(0), kind === 'account' ? [['sync']] : []);
    available = false;
    await assert.rejects(view.openFile(selection), /unavailable/);
    assert.deepEqual(calls, []);
    mounted.dispose();
  }
});

test('Files pins guest office launches through stat, mount and document saves',async t=>{
  class Element extends EventTarget {style={};replaceChildren(){}remove(){}}
  globalThis.HTMLElement=Element;
  globalThis.document={baseURI:"https://desktop.invalid/",createElement:()=>new Element()};
  globalThis.window={CODI_VIEWER_PROFILE:{apps:['document-editor','spreadsheet','wordcraft']}};
  t.after(()=>{delete globalThis.document;delete globalThis.HTMLElement;delete globalThis.window;});
  const owner='tab-one',session={public:{kind:'anonymous',sub:owner,sid:'session'}};
  const sha256='a'.repeat(64),first=crypto.randomUUID()+'.1',replacement=crypto.randomUUID()+'.1';
  let acceptedRevision=first,files;
  const ctx={owner,valid:()=>true,files:{version:async()=>({sha256,acceptedRevision})}};
  const w={id:1,title:'Files'},calls=[],updates=[];
  const host={w,signal:new AbortController().signal,session:()=>session,desktop:{windows:[w],
    activateAccountFile:()=>assert.fail('Path-only guest activation'),
    open:(...args)=>calls.push(args),openAccountFile:(...args)=>calls.push(args),
    updateAccountFileBinding:(_,binding)=>updates.push(binding)},
    storage:{workspaceOwner:()=>owner,workspaceFileContext:async()=>ctx,
      workspaceMirrorContext:async()=>({...ctx,files:{stat:async()=>({sha256,acceptedRevision})}})}};
  const mounted=mountAccountApp(props=>{files=props;return {element:new Element(),dispose(){}};},host,'files');
  await mounted.ready;
  for(const [app,ext] of [['document-editor','codidoc'],['spreadsheet','codisheet']]){
    const path='Morning.'+ext,file={path,sha256,acceptedRevision:first};
    assert.equal(await files.activateFile({path}),false);
    acceptedRevision=replacement;
    await assert.rejects(files.openFile(file),/changed/);
    assert.equal(calls.length,0);
    acceptedRevision=first;
    await files.openFile(file);
    assert.deepEqual(calls.pop(),[app,{version:1,storage:'temporary',owner,path:'/'+path,sha256,acceptedRevision:first}]);
  }
  const path='Morning.docx';
  assert.equal(await files.activateFile({path}),false);
  await files.openFile({path,sha256,acceptedRevision:first});
  const [target,selected]=calls.pop();
  assert.equal(target,'wordcraft');
  assert.deepEqual(selected,{path,sha256,acceptedRevision:first,owner});
  mounted.dispose();
  for(const provided of [selected,{path,owner}]){
    w.launchContext={storage:'account',...provided};
    let bound;
    const doc=mountAccountApp(props=>{
      assert.deepEqual(props.resource,{path,sha256,acceptedRevision:first});
      return {element:new Element(),dispose(){},fileBinding:{
        subscribe:fn=>{bound=fn;return ()=>{};},snapshot:()=>({loaded:true,path,revision:sha256,acceptedRevision:first})}};
    },host,'wordcraft');
    await doc.ready;
    assert.deepEqual(updates.pop(),selected);
    bound({loaded:true,path,revision:sha256,acceptedRevision:replacement});
    assert.deepEqual(updates.pop(),{...selected,acceptedRevision:replacement});
    doc.dispose();
  }
});
