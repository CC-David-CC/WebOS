import {resolveObjectURL} from 'node:buffer';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import test from 'node:test';

// The component module is produced by wasm-bindgen during viewer packaging.
// Exercise the wrapper against a controllable document and a small fake DOM.
const wrapper = await readFile(new URL('../assembly/viewer/i-success.mjs', import.meta.url), 'utf8');
const source = wrapper.replace("import initialize, {PracticeWindow} from './i_success.js';", `
  const initialize = async () => {};
  class PracticeWindow {
    async start(canvas) { this.canvas = canvas; }
    document() { return this.canvas.content ?? ''; }
    close() {}
    free() {}
  }
`);
const {mount} = await import('data:text/javascript;base64,' + Buffer.from(source).toString('base64'));

async function fixture(t, kind = 'anonymous') {
  const downloads = [], writes = [], prompts = [], timers = [];
  class Element {
    constructor(tag) { this.tag = tag; this.children = []; }
    setAttribute(k,v) { this[k] = v; }
    append(...nodes) { this.children.push(...nodes); }
    focus() {}
    click() { downloads.push({name:this.download, url:this.href}); }
  }
  globalThis.document = {createElement: tag => new Element(tag)};
  t.after(() => { delete globalThis.document; });
  t.mock.method(globalThis, 'setTimeout', fn => timers.push(fn));
  const session = {public:{kind,sub:'learner'}};
  const host = {
    session:() => session, signal:new AbortController().signal, w:{},
    desktop:{updateAccountFileBinding() {}},
    ui:{
      async prompt(label, options) { prompts.push(options.title); return 'Shapes'; },
      async confirm() { return false; },
    },
    storage:{
      async pickWorkspaceFile() { return '/Lessons'; },
      async workspaceFileContext() {
        return {owner:'learner', valid:() => true, files:{
          async version() { return null; },
          async write(path, blob, expected) {
            writes.push({path,content:await blob.text(),expected});
            return {sha256:'a'.repeat(64)};
          },
        }};
      },
    },
  };
  const app = mount(host);
  await app.ready;
  t.after(() => { app.dispose(); for (const fn of timers) fn(); });
  const [tools, canvas] = app.element.children;
  const button = text => tools.children.find(el => el.textContent === text);
  async function press(label) {
    assert.equal(button(label).disabled,false);
    button(label).onclick();
    await new Promise(resolve => setImmediate(resolve));
  }
  return {tools,app,host,canvas,downloads,writes,prompts,button,press,status:tools.children.at(-1)};
}

test('guest download preserves unsaved work and exports the current practice bytes', async t => {
  const {tools,app,canvas,downloads,writes,prompts,press,status} = await fixture(t);
  assert.match(tools.children.find(el => el.tag === 'small').textContent,/reload or close this tab/);
  canvas.content = 'practice π';
  await press('Download');
  assert.equal(downloads[0].name,'Practice.isuccess');
  assert.equal(await resolveObjectURL(downloads[0].url).text(),canvas.content);
  assert.equal(writes.length,0);
  assert.equal(await app.requestClose(),false);
  await press('Save');
  assert.deepEqual(prompts,['Save temporary practice session']);
  assert.equal(status.textContent,'Saved temporarily: Shapes.isuccess');
  assert.equal(await app.requestClose(),true);
  canvas.content = 'new score';
  await press('Download');
  assert.equal(downloads[1].name,'Shapes.isuccess');
  assert.equal(await resolveObjectURL(downloads[1].url).text(),canvas.content);
  assert.equal(await app.requestClose(),false);
  await press('Save');
  assert.equal(writes[1].expected,'a'.repeat(64));
});

test('guest download enforces the size limit and session ownership', async t => {
  const {canvas,downloads,host,press,status} = await fixture(t);
  canvas.content = 'π'.repeat(65537);
  await press('Download');
  assert.match(status.textContent,/128 KiB/);
  canvas.content = 'practice';
  host.session = () => ({public:{kind:'anonymous',sub:'other'}});
  await press('Download');
  assert.match(status.textContent,/session closed/);
  assert.equal(downloads.length,0);
});

test('account saves retain the existing prompt and revision-based overwrite', async t => {
  const {button,tools,canvas,press,status,prompts,writes} = await fixture(t,'account');
  assert.equal(button('Download'),undefined);
  assert.ok(!tools.children.some(el => el.tag === 'small'));
  canvas.content = 'first';
  await press('Save');
  assert.deepEqual(prompts,['Save practice session']);
  assert.equal(status.textContent,'Saved Shapes.isuccess');
  canvas.content = 'updated';
  await press('Save');
  assert.deepEqual(writes,[
    {path:'Lessons/Shapes.isuccess',content:'first',expected:null},
    {path:'Lessons/Shapes.isuccess',content:'updated',expected:'a'.repeat(64)},
  ]);
});
