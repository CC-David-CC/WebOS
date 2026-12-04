import assert from 'node:assert/strict';
import {test} from 'node:test';
import {mountWorkspaceEditor} from '../assembly/viewer/trunk-file-app.mjs';

const origin = 'https://desktop.example';
const original = 'a'.repeat(64);
const updated = 'b'.repeat(64);
const path = 'Documents/Lighthouse.prosecraft';
const encoder = new TextEncoder();
const manuscript = encoder.encode('Original scene');

function fixture({readVersion = original, conflict = false} = {}) {
  const window = new EventTarget();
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
      if (conflict) throw Error('File changed on another desktop');
      return {sha256:updated};
    },
  };
  const session = {}, controller = new AbortController();
  const host = {
    document:doc, signal:controller.signal, session:() => session,
    w:{launchContext:{storage:'account',owner:'alice',path,sha256:original}},
    storage:{workspaceOwner:() => 'alice', workspaceFileContext:async () => ({valid:() => true, files})},
    desktop:{updateAccountFileBinding:(_window, resource) => bindings.push(resource)},
    ui:{confirm:async () => false},
  };
  const view = mountWorkspaceEditor(host, {
    id:'lovecraft',name:'LoveCraft',extension:'.prosecraft',prefix:'prosecraft-rs',title:'Editor',
  }, origin+'/apps/lovecraft/index.mjs');
  function receive(type, payload = {}, source = frameWindow, from = origin) {
    const event = Object.assign(new Event('message'), {source, origin:from, data:{type:'prosecraft-rs:'+type, ...payload}});
    window.dispatchEvent(event);
  }
  return {view, frameWindow, nodes, writes, bindings, receive, controller};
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
