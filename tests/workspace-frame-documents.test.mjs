import assert from 'node:assert/strict';
import {test} from 'node:test';
import {mountWorkspaceEditor} from '../assembly/viewer/trunk-file-app.mjs';

const origin = 'https://desktop.example';
const original = 'a'.repeat(64);
const updated = 'b'.repeat(64);
const path = 'Documents/Lighthouse.prosecraft';
const encoder = new TextEncoder();
const manuscript = encoder.encode('Original scene');

function fixture({touch = false, readVersion = original, conflict = false, backup = 'Backup.prosecraft'} = {}) {
  const window = new EventTarget();
  window.matchMedia = query => ({matches:touch && query === "(pointer: coarse)"});
  const frameWindow = {messages:[], postMessage(message) { this.messages.push(message); }};
  const nodes = [];
  const doc = {
    location:{origin}, defaultView:window,
    createElement(tag) {
      const element = Object.assign(new EventTarget(), {
        tag, style:{}, children:[], setAttribute() {},
        append(...items) { this.children.push(...items); },
        remove() {},
      });
      if (tag === 'iframe') element.contentWindow = frameWindow;
      nodes.push(element);
      return element;
    },
  };
  const writes = [], bindings = [];
  const files = {
    read:async () => ({data:manuscript, sha256:readVersion}),
    async write(name, bytes, expected) {
      writes.push({name, body:await bytes.text(), expected});
      if (conflict && name === path) throw Error('File changed on another desktop');
      return {sha256:updated};
    },
  };
  const session = {}, controller = new AbortController();
  const writers = new Set();
  const context = {valid:() => true, files, registerFileWriter(fn) {
    writers.add(fn);
    return () => writers.delete(fn);
  }};
  const host = {
    document:doc, signal:controller.signal, session:() => session,
    w:{launchContext:{storage:'account',owner:'alice',path,sha256:original}},
    storage:{workspaceOwner:() => 'alice', workspaceFileContext:async () => context,
      pickWorkspaceFile:async () => '/Documents'},
    desktop:{updateAccountFileBinding:(_window, resource) => bindings.push(resource)},
    ui:{confirm:async () => false, prompt:async () => backup},
  };
  const view = mountWorkspaceEditor(host, {
    id:'lovecraft',name:'LoveCraft',extension:'.prosecraft',prefix:'prosecraft-rs',title:'Editor',
  }, origin+'/apps/lovecraft/index.mjs');
  function receive(type, payload = {}, source = frameWindow, from = origin) {
    const event = Object.assign(new Event('message'), {source, origin:from, data:{type:'prosecraft-rs:'+type, ...payload}});
    window.dispatchEvent(event);
  }
  return {view, frameWindow, nodes, writes, bindings, receive, controller, writers, files};
}

const save = {name:'Lighthouse.prosecraft',id:'revision-1',bytes:encoder.encode('Revised scene').buffer};

test('only the bound editor can replace its selected version and receive the save receipt', async () => {
  const f = fixture();
  await f.view.ready;
  f.receive('ready');
  assert.equal(f.frameWindow.messages[0].type,'prosecraft-rs:open');
  f.receive('save',save,{});
  f.receive('save',save,f.frameWindow,'https://elsewhere.example');
  await f.view.requestClose();
  assert.deepEqual(f.writes,[]);
  f.receive('save',save);
  await f.view.requestClose();
  assert.deepEqual(f.writes,[{name:path,body:'Revised scene',expected:original}]);
  assert.equal(f.bindings.at(-1).sha256,updated);
  assert.deepEqual(f.frameWindow.messages.at(-1),{type:'prosecraft-rs:saved',id:'revision-1'});
  f.controller.abort();
  f.receive('save',save);
  assert.equal(f.writes.length,1);
});

test('an account conflict keeps a recoverable copy and the original binding', async () => {
  const f = fixture({conflict:true});
  await f.view.ready;
  f.receive('ready');
  f.receive('save',save);
  assert.equal(await f.view.requestClose(),false);
  assert.equal(f.nodes.find(node => node.textContent === 'Download unsaved copy').hidden,false);
  assert.equal(f.bindings.at(-1).sha256,original);
  assert.equal(f.frameWindow.messages.some(message => message.type === 'prosecraft-rs:saved'),false);
});

test('a stale Files selection or a native parse failure cannot replace the file', async () => {
  const stale = fixture({readVersion:updated});
  await assert.rejects(stale.view.ready,/changed/);
  assert.deepEqual(stale.bindings,[]);
  const f = fixture();
  await f.view.ready;
  f.receive('ready');
  f.receive('failed',{error:'Invalid manuscript'});
  f.receive('save',save);
  await f.view.requestClose();
  assert.deepEqual(f.writes,[]);
});

const exportPacket = {name:'Backup.prosecraft',bytes:encoder.encode('A backup').buffer};

test('the selected filename replaces Opening, even without an opened packet', async () => {
  const f = fixture();
  await f.view.ready;
  const label = f.nodes.find(node => node.tag === 'span');
  assert.equal(label.textContent,'Opening '+path);
  f.receive('ready');
  assert.ok(label.textContent.startsWith(path));
  assert.match(label.textContent,/Ctrl\+S/);
  f.receive('failed',{error:'Invalid manuscript'});
  f.receive('ready');
  f.receive('opened');
  f.receive('save',save);
  await f.view.requestClose();
  assert.equal(label.textContent,'Invalid manuscript');
  assert.deepEqual(f.writes,[]);
});

for (const conflict of [false,true]) {
  test('export retains '+(conflict?'a failed save and its recovery copy':'unsaved manuscript edits'), async () => {
    const f = fixture({conflict});
    await f.view.ready;
    const [pause] = f.writers;
    f.receive('ready');
    f.receive('dirty',{dirty:true});
    if (conflict) f.receive('save',save);
    f.receive('save-as',exportPacket);
    assert.equal(f.view.lifecycle.snapshot().pending,true);
    assert.equal(await f.view.requestClose(),false);
    assert.deepEqual(f.writes.at(-1),{name:'Documents/Backup.prosecraft',body:'A backup',expected:null});
    assert.equal(f.nodes.find(node => node.textContent === 'Download unsaved copy').hidden,!conflict);
    assert.equal(f.view.lifecycle.snapshot().dirty,true);
    await assert.rejects(pause(),/Save your manuscript/);
    assert.ok(!f.view.element.inert);
    f.view.dispose();
    assert.equal(f.writers.size,0);
  });
}

test('export cannot replace the bound manuscript', async () => {
  const f = fixture({backup:'Lighthouse'});
  await f.view.ready;
  f.receive('ready');
  f.receive('save-as',exportPacket);
  assert.equal(await f.view.requestClose(),false);
  assert.deepEqual(f.writes,[]);
  assert.match(f.nodes.find(node => node.tag === 'span').textContent,/different name/);
});

test('a late save while guest Files are frozen remains recoverable and visible to the desktop', async () => {
  const f = fixture();
  await f.view.ready;
  f.receive('ready');
  const [pause] = f.writers;
  const before = f.view.lifecycle.snapshot();
  const resume = await pause();
  assert.ok(f.view.element.inert);
  f.files.write = async () => { throw Error('Files frozen'); };
  f.receive('save',save);
  assert.equal(await f.view.requestClose(),false);
  const after = f.view.lifecycle.snapshot();
  assert.ok(after.revision > before.revision && after.dirty && !after.pending);
  assert.equal(f.nodes.find(node => node.textContent === 'Download unsaved copy').hidden,false);
  resume();
  assert.ok(!f.view.element.inert);
});

test('touch users can find the scene picker and wait for autosave without a shortcut', async () => {
  const f = fixture({touch:true});
  await f.view.ready;
  const label = f.nodes.find(node => node.tag === 'span');
  f.receive('ready');
  const hint = label.textContent;
  assert.ok(hint.startsWith(path));
  assert.match(hint,/Chapters/);
  assert.match(hint,/autosave/);
  assert.doesNotMatch(hint,/Ctrl/);
  f.receive('dirty',{dirty:true});
  assert.match(label.textContent,/Unsaved/);
  assert.doesNotMatch(label.textContent,/Ctrl/);
  f.receive('dirty',{dirty:false});
  assert.equal(label.textContent,hint);
  f.receive('dirty',{dirty:true});
  f.receive('save',save);
  await f.view.requestClose();
  f.receive('dirty',{dirty:false});
  assert.equal(label.textContent,'Saved '+path);
});

test('a clean notification cannot hide an unsaved copy or conflict', async () => {
  const f = fixture({touch:true,conflict:true});
  await f.view.ready;
  f.receive('ready');
  f.receive('dirty',{dirty:true});
  f.receive('save',save);
  await f.view.requestClose();
  f.receive('dirty',{dirty:false});
  assert.match(f.nodes.find(node => node.tag === 'span').textContent,/changed on another desktop/);
  assert.equal(f.view.lifecycle.snapshot().dirty,true);
});
