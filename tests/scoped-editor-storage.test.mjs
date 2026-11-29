import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';

const setup = readFileSync(new URL('../assembly/viewer/scoped-editor-storage.js', import.meta.url), 'utf8');
class Storage {
  getItem(key) { return this[key] ?? null; }
  setItem(key,value) { this[key] = String(value); }
  removeItem(key) { delete this[key]; }
}
function open({owner,id='1',guest=false,local,session,temporary}) {
  const window = {
    name:JSON.stringify({owner,guest,document:id}), parent:{}, frameElement:{webosGuestStorage:temporary},
    localStorage:local, sessionStorage:session, indexedDB:{cmp(){},open:name=>name},
  };
  vm.runInNewContext(setup,{window,crypto,Blob,atob,btoa,TextEncoder,TextDecoder,document:{documentElement:{dataset:{editor:'sewing-pattern-drafter'}}}});
  return window;
}

test('account vault is shared within the account and autosaves belong to individual windows', () => {
  const backing={local:new Storage(),session:new Storage()};
  const a=open({...backing,owner:'account-a'}), b=open({...backing,owner:'account-b'});
  const second=open({...backing,owner:'account-a',id:'2'});
  a.localStorage.setItem('library','sample'); a.localStorage.setItem('pdraft:autosave','private draft');
  assert.equal(second.localStorage.getItem('library'),'sample');
  assert.equal(second.localStorage.getItem('pdraft:autosave'),null);
  assert.equal(a.localStorage.length,2); assert.equal(b.localStorage.length,0);
  assert.notEqual(a.indexedDB.open('pdraft-autosave'),second.indexedDB.open('pdraft-autosave'));
  assert.equal(a.indexedDB.open('pdraft-library'),second.indexedDB.open('pdraft-library'));
  assert.notEqual(a.indexedDB.open('pdraft-library'),b.indexedDB.open('pdraft-library'));
  b.localStorage.clear(); assert.equal(a.localStorage.getItem('library'),'sample');
});
test('a guest can reopen a vault in the same session and leaves both browser stores empty', () => {
  const backing={local:new Storage(),session:new Storage()}, temporary={local:new Map(),session:new Map()};
  const options={...backing,owner:'guest-a',guest:true,temporary};
  const a=open(options);a.localStorage.setItem('novel','guest manuscript');
  assert.equal(open({...options,id:'2'}).localStorage.getItem('novel'),'guest manuscript');
  assert.equal(a.sessionStorage.getItem('novel'),null);assert.equal(a.indexedDB,undefined);
  assert.deepEqual(Object.keys(backing.local),[]);assert.deepEqual(Object.keys(backing.session),[]);
  assert.equal(open({...options,temporary:{local:new Map(),session:new Map()}}).localStorage.length,0);
  assert.equal(open({...backing,owner:'account-a'}).localStorage.getItem('novel'),null);
});

test('JSON project rejects bad imports before replacement and acknowledges the captured edit',async () => {
  const window=open({owner:'review',local:new Storage(),session:new Storage()});
  let change;
  window.mountJsonProject({app:'example',version:1,async prepare(doc) {
    if(doc && !Array.isArray(doc.rows)) throw Error('Invalid rows');
    return {activate(fn){change=fn;},snapshot(){return {rows:[]};}};
  }});
  const project=window.webosProject;
  await project.startSession({kind:'guest'});
  const first=project.project_identity();
  change();
  const snapshot=await project.project_snapshot();
  change();
  assert.equal(project.project_saved(snapshot.revision),false);
  for(const source of ['{}','{"app":"example","version":1}']) {
    await assert.rejects(project.open_project('example',new TextEncoder().encode(source)),/Invalid/);
    assert.equal(project.project_identity(),first);
    assert.equal(project.project_dirty(),true);
  }
  await project.open_project('example',snapshot.bytes);
  assert.equal(project.project_identity(),first);
  assert.equal(project.project_dirty(),false);
});

test('attached files round trip exact binary content and reject missing, changed or extra bytes', async()=>{
  const {projectAttachments:codec}=open({owner:'owner',local:new Storage(),session:new Storage()});
  const refs=[{path:'docs/receipt',size:3,type:'text/plain'}];
  const blob=new Blob([new Uint8Array([0,200,255])]);
  const packed=await codec.pack(refs,()=>blob);
  assert.deepEqual(new Uint8Array(await codec.unpack(refs,packed).get(refs[0].path).arrayBuffer()),new Uint8Array([0,200,255]));
  assert.throws(()=>codec.unpack(refs,{}),/Invalid/);
  assert.throws(()=>codec.unpack(refs,{'docs/receipt':'YQ=='}),/Invalid/);
  assert.throws(()=>codec.unpack([],packed),/Invalid/);
  await assert.rejects(codec.pack(refs,()=>null),/Missing/);
});
