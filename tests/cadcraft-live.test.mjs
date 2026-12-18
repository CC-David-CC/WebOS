import {test} from 'node:test';
import assert from 'node:assert/strict';
import {connectDrawing} from '../assembly/viewer/cadcraft-live.mjs';

function fixture() {
  const request=new AbortController(), mount=new AbortController();
  const project={generation:'a'.repeat(32),documentId:'1',revision:'1',dirty:false,available:true,capturable:true};
  const f={request,mount,project,called:0,handlers:new Map()};
  const binding={path:'Documents/Drawing.dxf',sha256:'f'.repeat(64),acceptedRevision:crypto.randomUUID()+'.1'};
  const w={ownerSub:'person',launchContext:{storage:'account',owner:'person',...binding}};
  const context={owner:'person',valid:()=>!f.switched,files:{version:async()=>f.remote??binding}};
  const host={w,signal:mount.signal,
    commands:{
      bindDocument(read){f.read=read;return ()=>delete f.read;},
      documentToken:()=>f.read?.()?'window-2':null,
      register({id},run){f.handlers.set(id,run);return ()=>f.handlers.delete(id);}
    },
    connectCraft(bridge){f.bridge=bridge;return ()=>delete f.bridge;},
    claimCraftReview(signal,id){
      if(!f.offer||signal!==request.signal||id!==f.id)return;
      const offer=f.offer;
      f.offer=null;
      return {offer,check(){assert.ok(!f.stopped);},verified:async()=>!f.revoked,
        finish(key,next){assert.equal(key,next.key);f.next=next;}};
    }
  };
  const accountSession={currentProject:()=>({...project}),
    snapshot:()=>({revision:Number(project.revision),dirty:project.dirty,pending:!!f.pending})};
  const storage={inspect:()=>({identity:{generation:project.generation,documentId:'1'},binding})};
  const native={assertLive(){assert.ok(!f.closed);},
    async liveDrawing(step,approve){
      assert.equal(step.documentId,project.documentId);
      assert.equal(step.path,binding.path);
      assert.equal(step.revision,project.revision);
      await f.before?.();
      approve();
      f.called++;
      if(step.command!=='cad-inspect'){
        project.revision=String(Number(project.revision)+1);
        project.dirty=true;
      }
      return {revision:project.revision,result:{entityCount:1}};
    }};
  const connection=connectDrawing({host,storage,context,accountSession,native,
    element:new EventTarget(),frame:{contentWindow:new EventTarget()},signal:mount.signal,valid:()=>!mount.signal.aborted});
  f.run=async(id,args)=>{
    f.id=id;
    f.offer=await f.bridge.capture();
    await f.bridge.review(f.offer,id,args);
    return f.handlers.get(id)(args,{signal:request.signal});
  };
  return Object.assign(f,{connection,binding,w});
}
const args={p1:[-4,0],p2:[8,5]};
test('one scoped drawing edit advances the native revision and can be inspected or undone',async()=>{
  const f=fixture();
  assert.equal(f.handlers.size,7);
  await assert.rejects(f.handlers.get('cad-inspect')({},{signal:f.request.signal}));
  assert.deepEqual(await f.run('cad-rectangle',args),{entityCount:1});
  assert.equal(f.next.key,f.bridge.stamp());
  await f.run('cad-inspect',{});
  await f.bridge.history('undo',{valid:()=>true,permitted:async()=>true,signal:f.request.signal});
  assert.equal(f.called,3);
  f.connection.dispose();
  assert.equal(f.handlers.size,0);
  assert.ok(f.next.signal.aborted);
});
test('Stop, navigation, sign out and a new revision cancel a queued native drawing request',async()=>{
  for(const change of [f=>f.request.abort(),f=>f.mount.abort(),f=>f.stopped=true,
    f=>f.switched=true,f=>f.closed=true,f=>f.project.revision='3',f=>f.project.documentId='2',
    f=>f.project.unfinishedEdit=true,f=>f.pending=true,f=>f.w.launchContext.path='other.dxf',
    f=>f.project.operationPending=true,f=>f.w.ownerSub='someone']) {
    const f=fixture();
    f.before=()=>change(f);
    await assert.rejects(f.run('cad-rectangle',args));
    assert.equal(f.called,0);
    f.connection.dispose();
  }
});
test('a replaced Files item, unsupported fields or invalid geometry do not reach the editor',async()=>{
  const f=fixture();
  for(const [id,input] of [['cad-inspect',{path:'anything'}],['cad-rectangle',{...args,p1:[8,0]}],
    ['cad-line',{points:[[2,1],[2,1]]}],['cad-circle',{center:[0,0],radius:0}],
    ['cad-dimension',{...args,at:[NaN,0]}],['cad-history',{direction:'save'}],['save',{}]]){
    await assert.rejects(f.run(id,input));
  }
  f.remote={...f.binding,acceptedRevision:crypto.randomUUID()+'.1'};
  await assert.rejects(f.run('cad-rectangle',args));
  assert.equal(f.called,0);
  f.connection.dispose();
});
