import assert from 'node:assert/strict';
import test from 'node:test';
import {mountBinaryStudio} from '../assembly/viewer/binary-studio.mjs';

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
