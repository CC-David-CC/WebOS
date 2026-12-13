import test from 'node:test';
import assert from 'node:assert/strict';
import {mountBinaryStudio} from '../assembly/viewer/binary-studio.mjs';

const data = new Uint8Array([1, 2, 3]);
const tick = () => new Promise(resolve => setImmediate(resolve));
function deferred() {
  let resolve;
  const promise = new Promise(done => { resolve = done; });
  return {resolve,promise};
}
function preview() {
  const outcome = deferred();
  return {
    reviewImport(check) { this.check = check; return outcome.promise; },
    cancelImport() { this.cancelled = true; outcome.resolve(false); },
    apply() { this.check(); outcome.resolve(true); },
  };
}

async function mount(t, importFile) {
  const session = {public:{kind:'registered',name:'QA',sub:'QA'}};
  let writer,valid = true;
  const ctx = {
    owner:'QA', valid:() => valid,
    registerFileWriter(fn) { writer = fn; },
    files:{read:async () => ({data,sha256:'a'.repeat(64)})},
  };
  const host = {
    w:{}, session:() => session,
    storage:{workspaceOwner:() => ctx.owner, workspaceFileContext:async () => ctx,
      pickWorkspaceFile:async () => 'sample.csv'},
  };
  const bridge = {
    workspace_ready:() => true, startSession:async () => {}, project_identity:() => 'synthetic',
    project_dirty:() => false, take_file_request:() => null, import_file:importFile,
  };
  const elements = [];
  globalThis.document = {createElement(tag) {
    const element = Object.assign(new EventTarget(), {tag,append(){},setAttribute(){}});
    if (tag === 'iframe') element.contentWindow = {webosProject:bridge};
    elements.push(element);
    return element;
  }};
  const studio = mountBinaryStudio(host,{name:'Records',extension:'.records',
    openExtensions:['.records'],imports:['.csv','.tsv'],browserSession:true});
  t.after(() => { studio.dispose(); delete globalThis.document; });
  await studio.ready;
  return {studio,writer,view:elements.find(e => e.tag === 'iframe'),
    status:elements.find(e => e.tag === 'p'), invalidate() { valid = false; },
    button:text => elements.find(e => e.tag === 'button' && e.textContent === text)};
}

test('a toolbar import keeps the dialog interactive while blocking other operations', async t => {
  const review = preview();
  const {studio,button,status,writer,view} = await mount(t,async () => review);
  button('Import').dispatchEvent(new Event('click'));
  await tick();
  assert.equal(view.inert,false);
  assert.equal(button('Save').disabled,true);
  assert.equal(status.textContent,'Review sample.csv in Records.');
  await assert.rejects(studio.importData('another.csv',data),/Wait/);
  await assert.rejects(writer(),/Finish or cancel/);
  review.apply();
  await tick();
  assert.equal(status.textContent,'Imported sample.csv');
  assert.equal(button('Save').disabled,false);
  assert.equal(view.inert,false);
});

test('cancelling a document exchange import never reports success', async t => {
  const review = preview();
  const {studio,button,status} = await mount(t,async () => review);
  const pending = studio.importData('sample.tsv',data);
  await tick();
  review.cancelImport();
  await pending;
  assert.equal(status.textContent,'Import cancelled.');
  assert.equal(button('Save').disabled,false);
});

for (const early of [true,false]) {
  test('closing the studio cancels the '+(early ? 'loading' : 'open')+' review', async t => {
    const ready = deferred(), review = preview();
    const {studio,status} = await mount(t,async () => ready.promise);
    const pending = studio.importData('sample.csv',data);
    if (!early) { ready.resolve(review); await tick(); }
    const closing = studio.requestClose();
    if (early) ready.resolve(review);
    await pending;
    assert.equal(await closing,true);
    assert.equal(review.cancelled,true);
    assert.doesNotMatch(status.textContent,/Imported/);
  });
}

test('stale workspace cannot apply a pending import', async t => {
  const review = preview();
  const {studio,status,invalidate} = await mount(t,async () => review);
  const pending = studio.importData('sample.csv',data);
  await tick();
  invalidate();
  assert.throws(() => review.apply(),{name:'AbortError'});
  review.cancelImport();
  await assert.rejects(pending,{name:'AbortError'});
  assert.doesNotMatch(status.textContent,/Imported/);
});

test('disposal cancels the native review', async t => {
  const review = preview();
  const {studio,status} = await mount(t,async () => review);
  const pending = studio.importData('sample.csv',data);
  await tick();
  studio.dispose();
  await assert.rejects(pending,{name:'AbortError'});
  assert.equal(review.cancelled,true);
  assert.doesNotMatch(status.textContent,/Imported/);
});

test('legacy true, false and failed imports retain existing handling', async t => {
  let reply = false;
  const {studio,status,button} = await mount(t,async () => {
    if (reply instanceof Error) throw reply;
    return reply;
  });
  await assert.rejects(studio.importData('bad.csv',data),/could not import this file/);
  reply = Error('That file has no rows.');
  button('Import').dispatchEvent(new Event('click'));
  await tick();
  assert.equal(status.textContent,'That file has no rows.');
  reply = true;
  await studio.importData('sample.csv',data);
  assert.equal(status.textContent,'Imported sample.csv');
});
