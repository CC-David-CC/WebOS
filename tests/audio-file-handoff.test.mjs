import assert from 'node:assert/strict';
import test from 'node:test';
import {mountAccountApp} from '../assembly/viewer/account-app.mjs';

for (const guest of [true,false]) {
  test((guest?'guest':'account')+' Files opens the selected editor revision only',async t=>{
    class Element extends EventTarget {style={};replaceChildren(){}remove(){}}
    globalThis.HTMLElement=Element;
    globalThis.document={baseURI:'https://desktop.invalid/',createElement:()=>new Element()};
    globalThis.window={CODI_VIEWER_PROFILE:{apps:['audio-editor','image-editor','replicad']}};
    t.after(()=>{delete globalThis.document;delete globalThis.HTMLElement;delete globalThis.window;});
    const owner='one', session={public:{kind:guest?'anonymous':'registered',sub:owner,sid:'tab'}};
    const sha256='a'.repeat(64),acceptedRevision=crypto.randomUUID()+'.1';
    const file={path:'Music/session.wav',sha256,acceptedRevision};
    const version=crypto.randomUUID();
    let api, current={sha256,acceptedRevision,version}, mirrorOwner=owner;
    const ctx={owner,valid:()=>true,files:{}};
    const w={id:1,title:'Files'},calls=[];
    const host={w,signal:new AbortController().signal,session:()=>session,desktop:{windows:[w],
      activateAccountFile:()=>assert.fail('path-only activation'),
      open:(...args)=>calls.push(args)},storage:{workspaceOwner:()=>owner,
        workspaceFileContext:async()=>ctx,workspaceMirrorContext:async()=>({
          ...ctx,owner:mirrorOwner,files:{stat:async()=>current,sync:async()=>{}}
        })}};
    const mounted=mountAccountApp(props=>{api=props;return {element:new Element(),dispose(){}};},host,'files');
    await mounted.ready;
    t.after(()=>mounted.dispose());
    assert.equal(await api.activateFile(file),false);
    await api.openFile(file);
    assert.deepEqual(calls.pop(),['audio-editor',{owner,path:'/'+file.path,sha256,version:1,
      ...(guest?{storage:'temporary',acceptedRevision}:{storage:'mirror',mirrorVersion:version})}]);
    if(guest) {
      await assert.rejects(api.openFile({...file,acceptedRevision:undefined}));
      await assert.rejects(api.openFile({...file,acceptedRevision:crypto.randomUUID()+'.1'}));
      for (const [app,path] of [['image-editor','Pictures/blue.png'],['replicad','Parts/model.replicad.json']]) {
        const selected={...file,path};
        assert.equal(await api.activateFile(selected),false);
        await api.openFile(selected);
        assert.deepEqual(calls.pop(),[app,{owner,path:'/'+path,sha256,version:1,
          storage:'temporary',acceptedRevision}]);
        await assert.rejects(api.openFile({...selected,acceptedRevision:undefined}),/Refresh Files/);
        await assert.rejects(api.openFile({...selected,acceptedRevision:crypto.randomUUID()+'.1'}),/changed/);
      }
    }
    mirrorOwner='other';
    await assert.rejects(api.openFile(file));
    mirrorOwner=owner;
    current={...current,status:'conflict'};
    await assert.rejects(api.openFile(file),/changed/);
    current={sha256:'b'.repeat(64),version,acceptedRevision};
    await assert.rejects(api.openFile(file),/changed/);
    assert.equal(calls.length,0);
  });
}
