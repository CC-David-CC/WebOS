import {test} from 'node:test';
import assert from 'node:assert/strict';
import {bindCraftChat} from '../assembly/viewer/craft-chat.mjs';

function workbook(){
  const invocations=new WeakMap(), input=new EventTarget();
  const mount=new AbortController(), request=new AbortController();
  const state={owner:'example',generation:0,token:1,dirty:true,revision:4,actions:[],checks:0};
  const doc={loaded:true,documentId:'12',path:'Day.xlsx',revision:'a'.repeat(64),acceptedRevision:'same.1'};
  const version=()=>({sha256:doc.revision,acceptedRevision:doc.acceptedRevision});
  const launch=()=>Object.freeze({storage:'account',owner:state.owner,path:doc.path,...version()});
  const w={ownerSub:state.owner,launchContext:launch()};
  const host={w,signal:mount.signal,
    commands:{
      bindDocument(fn){state.document=fn;return ()=>delete state.document;},
      documentToken:()=>state.document()&&String(state.token),
      register(metadata,run){state.run=run;return ()=>delete state.run;}
    },
    connectCraft(bridge){state.bridge=bridge;return ()=>delete state.bridge;},
    claimCraftReview(signal){
      if(!state.allowed||signal!==request.signal||request.signal.aborted)return;
      state.allowed=false;
      return {
        offer:state.offer,check(){assert.ok(!state.stopped);},
        verified:async()=>{await state.verifying?.();return !state.revoked;},
        finish(key,offer){assert.equal(key,offer.key);state.success=offer;}
      };
    }};
  const context={owner:state.owner,valid:()=>!state.switched,files:{
    async version(path){
      assert.equal(path,doc.path);state.checks++;
      await state.checking?.();
      return state.remote??version();
    }
  }};
  const view={
    fileBinding:{snapshot:()=>({...doc}),subscribe(fn){state.changed=fn;return ()=>delete state.changed;}},
    lifecycle:{snapshot:()=>({revision:state.revision,dirty:state.dirty,pending:!!state.pending})}
  };
  const editor={
    commands:[{id:'grid-set-cell'}],generation:()=>state.generation,
    capture:async()=>({stamp:'native',documentId:doc.documentId,resourceId:doc.path}),
    async afterAutosave(stamp,from,to){
      assert.equal(stamp,'native');assert.deepEqual([from,to],[4,11]);
      assert.ok(state.verifiedSave);
      await state.refreshing?.();
      return {...await this.capture(),stamp:'saved'};
    },
    async execute(id,args,stamp,candidate,check){
      assert.ok(invocations.delete(candidate));
      await check.refresh();
      check();
      state.actions.push(id);
      state.revision++;
      return {stamp:'changed',result:{status:'edited'}};
    }
  };
  state.dispose=bindCraftChat({editor,view,host,context,valid:()=>!state.closed,invocations,input});
  state.prepare=async()=>{state.offer=await state.bridge.capture();state.allowed=true;};
  state.execute=()=>state.run({cell:'A1',input:'27'},{signal:request.signal});
  state.cancel=()=>request.abort();
  state.save=(changes={})=>{
    Object.assign(doc,{revision:'b'.repeat(64),acceptedRevision:'same.2'},changes);
    w.launchContext=launch();
    Object.assign(state,{revision:11,dirty:false,token:state.token+1});
    state.changed();
  };
  state.touch=()=>{state.generation++;input.dispatchEvent(new Event('change'));};
  return Object.assign(state,{w,mount});
}

test('a signed in action uses one native handoff and reads the exact accepted file version',async()=>{
  const f=workbook();
  await assert.rejects(f.execute());assert.equal(f.checks,0);
  await f.prepare();
  assert.deepEqual(await f.execute(),{status:'edited'});
  assert.equal(f.success.stamp,'changed');
  assert.equal(f.success.key,f.bridge.stamp());
  await assert.rejects(f.execute());
  assert.deepEqual(f.actions,['grid-set-cell']);
  assert.equal(f.checks,1);
  f.mount.abort();
  assert.equal(f.run,undefined);
  assert.equal(f.success.signal.aborted,true);
});

test('input, Stop, switch, revoke or a different saved version during a check each block dispatch',async()=>{
  for(const change of [f=>f.touch(),f=>f.cancel(),f=>f.save(),f=>f.switched=true,f=>f.closed=true,
      f=>f.pending=true,f=>f.stopped=true,f=>f.w.ownerSub='other',f=>f.revoked=true,
      f=>f.remote={sha256:'a'.repeat(64),acceptedRevision:'different.1'},
      f=>f.remote={sha256:'b'.repeat(64),acceptedRevision:'same.1'}]){
    const f=workbook();await f.prepare();
    f.checking=()=>change(f);
    await assert.rejects(f.execute());
    assert.deepEqual(f.actions,[]);
    f.dispose();
  }
  for(const change of [f=>f.touch(),f=>f.cancel(),f=>f.save(),f=>f.revoked=true]){
    const f=workbook();await f.prepare();
    f.verifying=()=>change(f);
    await assert.rejects(f.execute());
    assert.deepEqual(f.actions,[]);
    f.dispose();
  }
});

test('a verified AutoSave rotates the document token without changing the selected file',async()=>{
  const f=workbook();await f.prepare();
  const selected=f.bridge.resource();
  f.save();
  assert.equal(f.offer.signal.aborted,true);
  assert.equal(f.bridge.resource(),selected);
  await assert.rejects(f.bridge.afterAutosave(f.offer));
  f.verifiedSave=true;
  const next=await f.bridge.afterAutosave(f.offer);
  assert.equal(next.stamp,'saved');
  assert.equal(next.documentToken,'2');
  assert.notEqual(next.signal,f.offer.signal);
  await assert.rejects(f.execute());
  assert.equal(f.checks,0);
  f.offer=next;f.allowed=true;
  f.remote={sha256:'b'.repeat(64),acceptedRevision:'same.3'};
  await assert.rejects(f.execute());
  assert.equal(f.checks,1);assert.deepEqual(f.actions,[]);
  f.dispose();
});

test('replacing, moving or cycling a file and intervening input never continue a previous edit',async()=>{
  for(const change of [
    f=>f.save({acceptedRevision:'different.1'}),f=>f.save({path:'other.xlsx'}),
    f=>{f.save();f.save({acceptedRevision:'same.3'});},f=>{f.save();f.touch();},
    f=>{f.save();f.refreshing=()=>f.touch();},f=>{f.save();f.refreshing=()=>f.save({acceptedRevision:'same.3'});},
    f=>{f.save();f.w.launchContext={...f.w.launchContext};},
    f=>{f.save();f.refreshing=()=>{f.switched=true;};}
  ]){
    const f=workbook();await f.prepare();
    f.verifiedSave=true;change(f);
    await assert.rejects(f.bridge.afterAutosave(f.offer));
    assert.deepEqual(f.actions,[]);
    f.dispose();
  }
});
