import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import test from 'node:test';
import {createAppProjectStore,mountBinaryStudio} from '../assembly/viewer/binary-studio.mjs';

test('catalog transport verifies accepted bytes and keeps server conflicts distinguishable', async () => {
  const resource = 'property-management';
  const store = createAppProjectStore({resource, name:'Property Management', maxBytes:64});
  const id = 'e5d2fb72-dce5-46ff-a141-27e42708f427';
  const payload = Buffer.from('signed export bytes');
  const receipt = {id, title:'Vale Homes', acceptedRevision:id+'.2',
    sha256:createHash('sha256').update(payload).digest('hex'), bytes:payload.length};
  const encoded = payload.toString('base64');
  let response;
  const requests = [];
  const files = {async request(operation, fields) {
    requests.push({operation, ...fields});
    if (response instanceof Error) throw response;
    return response;
  }};

  response = {projects:[receipt], next:null};
  assert.deepEqual(await store.list(files,null),response);
  response = {...receipt, data:encoded};
  const opened = await store.open(files,id,receipt.acceptedRevision);
  assert.deepEqual(Buffer.from(opened.data),payload);
  await assert.rejects(store.open(files,id,id+'.1'),/different project revision/);
  response.sha256 = '0'.repeat(64);
  await assert.rejects(store.open(files,id,receipt.acceptedRevision),/did not match/);

  response = receipt;
  const draft = {id, title:receipt.title, expectedRevision:id+'.1', data:payload};
  assert.deepEqual(await store.save(files,draft),receipt);
  assert.deepEqual(requests.at(-1),{operation:'project-save', resource, project:id,
    title:receipt.title, expectedRevision:id+'.1', data:encoded});
  response = Object.assign(Error('Revision changed'),{status:409});
  await assert.rejects(store.save(files,draft),error=>error===response);
  response = Object.assign(Error('Response lost'),{status:503});
  await assert.rejects(store.save(files,draft),/Your edits are still open/);
});

test('a signed document command uses its bound edition, serializes requests and retains a dirty draft', async t => {
  const path='June.book', owner='test-owner', sha256='c'.repeat(64);
  let frame, dirty=false, edition='file.1', reads=0, release;
  const bridge={workspace_ready:()=>true, startSession:()=>{}, project_identity:()=>1, project_dirty:()=>dirty,
    open_project:()=>true, take_file_request:()=>null};
  t.mock.method(globalThis,'setInterval',()=>0);
  globalThis.document={createElement(tag) {
    const node={append(){},setAttribute(){},addEventListener(){},focus(){}};
    if(tag==='iframe') {
      frame=node;
      node.contentWindow={webosProject:bridge};
      node.contentDocument={querySelector:()=>null};
    }
    return node;
  }};
  t.after(()=>delete globalThis.document);
  const session={public:{kind:'registered',sub:owner}};
  const context={owner,valid:()=>true,files:{read:async()=>{ reads++;return {data:[1],sha256,acceptedRevision:edition}; }}};
  const host={w:{id:1,launchContext:{storage:'account',owner,path,sha256,acceptedRevision:edition}},session:()=>session,
    storage:{workspaceOwner:()=>owner,workspaceFileContext:async()=>context},desktop:{updateAccountFileBinding(){}}};
  const seen=[];
  const studio=mountBinaryStudio(host,{name:'Test',extension:'.book',openExtensions:['.book'], browserSession:true,
    savedProjectCommand:async ({path,acceptedRevision,dirty}, action)=>{
      seen.push([path,acceptedRevision,dirty]);
      if(action==='local')return null;
      if(action==='hold') await new Promise(resolve=>{ release=resolve; });
      if(action==='stale')throw Object.assign(Error('Stale edition'),{status:409});
      edition='file.2';
      return edition;
    }});
  t.after(()=>studio.dispose());
  await studio.ready;
  assert.equal(await frame.runSavedProjectCommand('local'),false);
  const held=frame.runSavedProjectCommand('hold');
  await Promise.resolve();
  await assert.rejects(frame.runSavedProjectCommand('other'),/Wait/);
  dirty=true; release();
  await assert.rejects(held,/edits are still here/);
  assert.equal(studio.inspect().acceptedRevision,'file.1');
  assert.equal(reads,1);
  await assert.rejects(frame.runSavedProjectCommand('stale'),/Stale edition/);
  assert.equal(reads,1);
  assert.deepEqual(seen.at(-1),[path,'file.1',true]);
  dirty=false;
  assert.equal(await frame.runSavedProjectCommand('accepted'),true);
  assert.equal(studio.inspect().acceptedRevision,'file.2');
  assert.equal(reads,2);
});
