import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createCraftStorage} from '../assembly/viewer/craft-account-storage.mjs';
import {createCraftSession} from '../assembly/viewer/craft-account-session.mjs';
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

// Exercise the real host grant, editor, session and conditional storage. Only
// the CAD frame and the Files transport are simulated.
const path = 'Documents/Measured bracket.dxf';
const rectangle = {p1:[0,0],p2:[120,80]};
const hole = {center:[60,40],radius:12};
const polyline = {type:'Polyline',closed:true,points:[[0,0],[120,0],[120,80],[0,80]]};
const circle = {type:'Circle',...hole};
const read = result => {
  assert.equal(result.isError,false);
  assert.equal(result.content.length,1);
  return JSON.parse(result.content[0].text);
};
async function drawing({existing=false}={}) {
  const mount=new AbortController(), owner=new AbortController(), handlers=new Map(), events=new Map();
  const project={available:true,capturable:true,dirty:false,unfinishedEdit:false,operationPending:false,
    generation:'b'.repeat(32),documentId:'1',revision:'0'};
  const scope={ownerId:'one',workspaceId:'2',sessionId:'here',instanceId:'cad'};
  const w={app:'cadcraft',ownerSub:scope.ownerId};
  const panel=new Map();
  const frame={contentDocument:{},contentWindow:{addEventListener:(type,fn)=>events.set(type,fn)}};
  const f={mount,owner,handlers,scope,project,w,frame,steps:[],writes:[],captures:[],settled:[],completed:[],versions:[],
    panelInput(type){panel.get(type)({type,isTrusted:true});},
    input(type,trusted=true){events.get(type)({type,isTrusted:trusted});}};
  const session={signal:owner.signal,valid:()=>!owner.signal.aborted&&!f.revoked};
  const valid=()=>!mount.signal.aborted&&!f.closed;
  const file={path,sha256:'d'.repeat(64),acceptedRevision:crypto.randomUUID()+'.1'};
  const files={
    check(){assert.ok(valid());},
    read:async()=>({...file,data:Uint8Array.of(9)}),
    version:async destination=>{
      f.versions.push(destination);
      await f.checking?.();
      return {...file,...f.otherVersion};
    },
    async write(destination,blob,expected,{previousRevision}){
      f.writes.push({destination,expected,previousRevision});
      if (f.failWrite) throw Error('Private transport detail');
      const sha256=Buffer.from(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())).toString('hex');
      const id=expected ? file.acceptedRevision.split('.')[0] : crypto.randomUUID();
      Object.assign(file,{path:destination,sha256,acceptedRevision:id+(expected?'.2':'.1')},f.badReceipt);
      return {...file};
    }
  };
  const operations={begin:()=>({current:valid,claimDocument:()=>true,setDocument:()=>true,finish(){},signal:mount.signal})};
  const storage=createCraftStorage({name:'CADCraft',extension:'.dxf',files,operations,valid,trackRevision:true});
  function bind(binding){
    w.launchContext={storage:'account',owner:'one',...binding};
    f.connection?.bindingChanged();
  }
  if (existing) bind(await storage.open(file,async()=>({...project,path})));
  else storage.attachBlank({...project,path:null});
  const sessionState=createCraftSession({app:'cadcraft',appName:'CADCraft',storage,frame,signal:mount.signal,
    valid,loaded:()=>true});
  function publish(){sessionState.receive(project);}
  publish();
  f.edit=(delta=1)=>{project.dirty=true;project.revision=String(+project.revision+delta);publish();};
  const items=[], redo=[];
  const native={
    assertLive(){assert.ok(valid());},
    async liveDrawing(step,approve) {
      await f.before?.(step);
      publish();
      approve();
      f.steps.push(step);
      if (f.again) approve();
      const {command,args}=step;
      if (command==='cad-history') {
        if(args.direction==='undo') redo.push(items.pop());
        else items.push(redo.pop());
        f.edit();
      } else if(!['cad-inspect','cad-fit'].includes(command)){
        items.push({'cad-rectangle':polyline,'cad-circle':circle,
          'cad-line':{type:'Line',points:args.points},'cad-dimension':{type:'Dimension',p1:args.p1,p2:args.p2}}[command]);
        redo.length=0;
        // Each doc_mut and the final undo snapshot advance CADCraft's
        // revision. The real browser's rectangle goes from 1 to 4.
        f.edit(command==='cad-rectangle'?3:2);
      }
      const result={entityCount:items.length,topEntities:items.slice(-5).reverse(),dirty:project.dirty,
        canUndo:!!items.length,canRedo:!!redo.length};
      const revision=project.revision;
      await f.after?.(result);
      return {result,revision};
    },
    async captureSessionSave({documentId,revision,path}){
      const ticket={generation:project.generation,documentId,revision,reviewedRevision:revision,path,
        ticket:String(f.captures.length+1),outcome:'captured',bytes:Uint8Array.of(68,88,70,13,10).buffer};
      f.captures.push(ticket);
      project.operationPending=true;
      publish();
      await f.capturing?.(ticket);
      return ticket;
    },
    async acknowledge(request,{outcome}){
      f.settled.push(outcome);
      project.operationPending=false;
      const adopted=outcome==='written'&&!f.rejectSave;
      if(adopted) project.dirty=false;
      publish();
      return {...request,adopted};
    }
  };
  const host={w,signal:mount.signal,commands:{
    bindDocument(fn){f.document=fn;return ()=>{};},documentToken:()=>f.document?.()?'drawing':null,
    register({id},run){handlers.set(id,run);return ()=>handlers.delete(id);}
  },connectCraft(bridge){f.bridge=bridge;return ()=>{};},
  claimCraftReview(signal,id,args) {
    if(signal!==f.grant||id!==f.id||f.args!==JSON.stringify(args)||signal.aborted)return;
    f.grant=null;
    return {writer:session,check(){assert.ok(!f.stopped);},
      finish(){f.completed.push('done');},saved(){f.completed.push('saved');}};
  }};
  f.connection=connectDrawing({host,context:{files,valid,owner:'one'},storage,native,frame,
    element:{addEventListener:(type,fn)=>panel.set(type,fn)},accountSession:sessionState,signal:mount.signal,valid,identity:()=>scope,
    async save(ticket) {
      try {
        const binding=await storage.save(ticket,native.acknowledge);
        bind(binding);
        await f.adopting?.();
        return {binding};
      } catch(error) {return {error};}
    }});
  const opening=new AbortController();
  await f.bridge.openWriter(await f.bridge.capture(),session,opening.signal);
  f.call=(id,input)=>{
    f.pending=new AbortController();
    f.grant=f.pending.signal;
    f.id=id;
    f.args=JSON.stringify(input);
    return id==='cadcraft-mcp'?f.bridge.mcp(input,f.grant):handlers.get(id)(input,{signal:f.grant});
  };
  f.mcp=(name,args={})=>f.call('cadcraft-mcp',{name,arguments:args});
  f.execute=(command,params)=>f.mcp('execute',{command,...(params===undefined?{}:{params})});
  return f;
}

test('private CAD writer reuses all seven controls, drawing geometry and bounded inspection',async()=>{
  const f=await drawing();
  assert.equal(f.handlers.size,7);
  assert.ok(!f.handlers.has('cadcraft-mcp'));
  assert.deepEqual(read(await f.execute('rectang',rectangle)).topEntities,[polyline]);
  assert.deepEqual(read(await f.execute('circle',hole)).topEntities,[circle,polyline]);
  assert.deepEqual(read(await f.mcp('inspect_drawing',{limit:1})).topEntities,[circle]);
  assert.ok(!Object.hasOwn(read(await f.mcp('inspect_drawing',{entities:false})),'topEntities'));
  assert.deepEqual(read(await f.mcp('inspect_drawing',{limit:0})).topEntities,[]);
  assert.equal(read(await f.execute('zoom',{mode:'extents'})).entityCount,2);
  assert.equal(read(await f.execute('u')).entityCount,1);
  assert.equal(read(await f.execute('redo',{})).entityCount,2);
  assert.equal(read(await f.execute('dimlinear',{...rectangle,at:[2,-10]})).entityCount,3);
  for(let i=0;i<4;i++)read(await f.execute('line',{points:[[i,0],[i,1]]}));
  const summary=read(await f.mcp('inspect_drawing',{entities:true,limit:30}));
  assert.equal(summary.entityCount,7);
  assert.equal(summary.topEntities.length,5);
  assert.deepEqual(new Set(f.steps.map(step=>step.command)),new Set(f.handlers.keys()));
  assert.equal(f.steps.length,f.completed.length);
  assert.deepEqual(f.steps[5].args,{});
});

test('shell and private calls share one undo boundary, never a generic dispatcher',async()=>{
  const f=await drawing();
  assert.deepEqual((await f.call('cad-rectangle',rectangle)).topEntities,[polyline]);
  assert.equal(read(await f.execute('u')).entityCount,0);
  assert.equal((await f.call('cad-history',{direction:'redo'})).entityCount,1);
  await f.call('cad-circle',hole);
  await f.call('cad-fit',{});
  await f.call('cad-line',{points:[[0,0],[1,2]]});
  await f.call('cad-dimension',{...rectangle,at:[20,10]});
  assert.equal((await f.call('cad-inspect',{})).entityCount,4);
  assert.equal((await f.call('cad-rectangle',{...rectangle,fillet:1})).applied,false);
  assert.equal(f.steps.length,8);
});

test('one-use Desktop proof is required and cannot be replayed under the same link',async()=>{
  const f=await drawing();
  const request={name:'execute',arguments:{command:'circle',params:hole}};
  await assert.rejects(f.bridge.mcp(request,new AbortController().signal));
  read(await f.call('cadcraft-mcp',request));
  await assert.rejects(f.bridge.mcp(request,f.pending.signal));
  assert.equal(f.steps.length,1);
});

test('unknown commands, paths, non-finite coordinates and extra geometry fields fail closed',async()=>{
  const f=await drawing();
  for(const params of [{command:'erase'},{command:'zoom',params:{}},{command:'zoom',params:{mode:'all'}},
    {command:'circle',params:{...hole,radius:Infinity}},{command:'circle',params:{...hole,radius:-1}},
    {command:'rectang',params:{...rectangle,rotation:45}},{command:'line',params:{points:[[1,0],[1,0]]}},
    {command:'rectang',params:{p1:[0,1],p2:[0,5]}},{command:'dimlinear',params:rectangle},
    {command:'u',params:{count:1}},{command:'redo',params:null},{command:'save'},{command:'inspect'}])
    assert.equal((await f.mcp('execute',params)).isError,true);
  for(const name of ['open','command_line','script','new_drawing','__proto__'])
    assert.equal((await f.mcp(name,{})).isError,true);
  for(const args of [{entities:0},{limit:-1},{limit:2.5},{limit:null},{path}])
    assert.equal((await f.mcp('inspect_drawing',args)).isError,true);
  for(const name of ['/workspace/'+path,'../doc.dxf','a//b.dxf','c:\\a.dxf','f.dwg','x\x00.dxf','http:abc.dxf',null])
    assert.equal((await f.mcp('save',{path:name})).isError,true);
  assert.equal((await f.mcp('save')).isError,true);
  assert.equal(f.steps.length+f.captures.length+f.writes.length,0);
});

test('only contiguous steps from this connection are eligible for undo or redo',async()=>{
  const f=await drawing();
  assert.equal((await f.execute('u')).isError,true);
  assert.equal((await f.execute('redo')).isError,true);
  read(await f.execute('rectang',rectangle));
  read(await f.execute('circle',hole));
  assert.equal(read(await f.execute('u')).entityCount,1);
  assert.equal(read(await f.execute('u')).entityCount,0);
  assert.equal((await f.execute('u')).isError,true);
  assert.equal(read(await f.execute('redo')).entityCount,1);
  read(await f.execute('circle',hole));
  assert.equal((await f.execute('redo')).isError,true);
  f.edit();
  assert.equal((await f.execute('u')).status,'document-changed');
  read(await f.mcp('inspect_drawing'));
  assert.equal((await f.execute('u')).isError,true);
  assert.equal((await f.call('cad-history',{direction:'undo'})).applied,false);
  assert.equal(f.steps.length,7);
  read(await f.execute('line',{points:[[1,2],[3,4]]}));
  read(await f.execute('u'));
  assert.equal((await f.execute('u')).isError,true);
});

test('human input invalidates old drawing arguments until a fresh read, even before a revision arrives',async()=>{
  for(const event of ['keydown','beforeinput','compositionstart','paste','cut','drop']){
    const f=await drawing();
    f.input(event);
    assert.equal((await f.execute('circle',hole)).applied,false);
    assert.equal((await f.mcp('save',{path})).applied,false);
    assert.equal(f.steps.length+f.captures.length,0);
    read(await f.mcp('inspect_drawing'));
    assert.equal(read(await f.execute('circle',hole)).entityCount,1);
    f.input(event,false);
    assert.equal(read(await f.execute('u')).entityCount,0);
  }
});

test('an idle click never authorizes a queued operation and does not block a fresh shape',async()=>{
  for(const type of ['pointerdown','wheel']){
    const f=await drawing();
    f.before=()=>f.input(type);
    assert.equal((await f.execute('circle',hole)).applied,false);
    assert.equal(f.steps.length,0);
    f.before=null;
    assert.equal(read(await f.execute('circle',hole)).entityCount,1);
    f.input(type);
    assert.equal((await f.execute('u')).isError,true);
  }
});

test('native commit checks abort, active owner, workspace, frame identity and unfinished commands',async()=>{
  for(const change of [f=>f.revoked=true,f=>f.stopped=true,f=>f.pending.abort(),f=>f.owner.abort(),f=>f.mount.abort(),
    f=>f.scope.ownerId='two',f=>f.scope.workspaceId='9',f=>f.scope.sessionId='new',f=>f.scope.instanceId='new',
    f=>f.w.ownerSub='two',f=>f.frame.contentDocument={},f=>f.frame.contentWindow={},f=>f.frame.inert=true,
    f=>f.project.generation='a'.repeat(32),f=>f.project.documentId='2',f=>f.project.capturable=false,
    f=>f.project.operationPending=true,f=>f.project.unfinishedEdit=true,f=>f.edit(),f=>f.closed=true]){
    const f=await drawing();
    f.before=()=>change(f);
    const reply=await f.execute('circle',hole).catch(()=>null);
    assert.ok(!reply||reply.status==='document-changed');
    assert.equal(f.steps.length,0, String(change));
  }
});

test('original Files digest and storage identity are both checked before dispatch',async()=>{
  for(const updated of [{sha256:'f'.repeat(64)},{acceptedRevision:crypto.randomUUID()+'.1'}]){
    const f=await drawing({existing:true});
    f.otherVersion=updated;
    await assert.rejects(f.execute('circle',hole));
    await assert.rejects(f.mcp('save',{}));
    assert.equal(f.steps.length+f.captures.length,0);
  }
});

test('a second gate, late edit or malformed receipt never confirms or retries an edit',async()=>{
  for(const change of [f=>f.again=true,f=>f.after=()=>f.edit(),f=>f.after=()=>f.input('pointerdown'),
    f=>f.after=result=>delete result.canUndo,f=>f.after=result=>result.entityCount++,
    f=>f.after=()=>f.pending.abort()]){
    const f=await drawing();
    change(f);
    await assert.rejects(f.execute('circle',hole),{outcome:'unknown'});
    assert.equal(f.steps.length,1);
    assert.equal((await f.execute('circle',hole)).applied,false);
    assert.equal(f.steps.length,1);
  }
});

for(const mode of ['new','same','copy'])test('confirmed '+mode+' DXF save follows the conditional receipt, rechecks Files and retires',async()=>{
  const f=await drawing({existing:mode!=='new'});
  const destination=mode==='copy'?'Documents/Drawing copy.dxf':path;
  const old=f.w.launchContext;
  read(await f.execute('rectang',rectangle));
  const result=await f.mcp('save',mode==='same'?{}:{path:destination});
  assert.deepEqual(read(result),{path:destination});
  assert.equal(result.status,'saved');
  assert.equal(result.savedPath,destination);
  assert.equal(f.captures.length,1);
  assert.deepEqual(f.writes,[{destination,expected:mode==='same'?old.sha256:null,
    previousRevision:mode==='same'?old.acceptedRevision:undefined}]);
  assert.deepEqual(f.settled,['written']);
  assert.equal(f.completed.at(-1),'saved');
  assert.equal(f.versions.at(-1),destination);
  assert.equal(f.project.dirty,false);
  const next=await f.mcp('save',{path:destination}).catch(()=>null);
  assert.ok(!next||next.applied===false);
  assert.equal(f.writes.length,1);
});

test('a cancelled or changed native capture releases its ticket without starting storage',async()=>{
  for(const change of [f=>f.edit(),f=>f.input('keydown'),f=>f.scope.workspaceId='3',f=>f.revoked=true,
    f=>f.pending.abort(),f=>f.owner.abort(),f=>f.stopped=true,(_f,t)=>t.revision='33',
    (_f,t)=>t.reviewedRevision='33',(_f,t)=>t.path='Wrong.dxf',(_f,t)=>t.bytes=new ArrayBuffer(0)]){
    const f=await drawing();
    f.capturing=ticket=>change(f,ticket);
    const result=await f.mcp('save',{path}).catch(()=>null);
    assert.ok(!result||result.applied===false);
    assert.deepEqual(f.settled,['failed']);
    assert.equal(f.project.operationPending,false);
    assert.equal(f.writes.length,0);
  }
});

test('failed write, stale adoption, missing version and changed final bytes never produce a save receipt',async()=>{
  for(const change of [f=>f.failWrite=true,f=>f.rejectSave=true,f=>f.badReceipt={acceptedRevision:''},
    f=>f.badReceipt={sha256:'e'.repeat(64)},f=>f.otherVersion={sha256:'d'.repeat(64)},
    f=>f.otherVersion={acceptedRevision:crypto.randomUUID()+'.8'},f=>f.adopting=()=>f.edit(),
    f=>f.adopting=()=>f.input('keydown'),f=>f.adopting=()=>f.pending.abort(),
    f=>f.checking=()=>f.edit(),f=>f.checking=()=>f.owner.abort()]){
    const f=await drawing();
    change(f);
    await assert.rejects(f.mcp('save',{path}),error=>error.outcome==='unknown'&&!/Private/.test(error.message));
    assert.equal(f.completed.includes('saved'),false);
    assert.equal(f.writes.length,1);
  }
});

test('typing or a click during Save As leaves the original binding, dirty changes and window intact',async()=>{
  for(const type of ['keydown','pointerdown']){
    const f=await drawing({existing:true});
    const original=f.w.launchContext;
    read(await f.execute('circle',hole));
    f.capturing=()=>f.input(type);
    assert.equal((await f.mcp('save',{path:'Documents/Copy.dxf'})).applied,false);
    assert.equal(f.w.launchContext,original);
    assert.equal(f.project.operationPending,false);
    assert.equal(f.writes.length,0);
    assert.deepEqual(f.settled,['failed']);
    assert.deepEqual(read(await f.mcp('inspect_drawing')).topEntities,[circle]);
    assert.equal(f.project.dirty,true);
    assert.equal((await f.execute('u')).isError,true);
  }
});

test('stale source during capture blocks Save As even if the creation path is available',async()=>{
  const f=await drawing({existing:true});
  const original=f.w.launchContext;
  read(await f.execute('rectang',rectangle));
  f.capturing=()=>{f.otherVersion={acceptedRevision:crypto.randomUUID()+'.2'};};
  assert.equal((await f.mcp('save',{path:'Documents/New copy.dxf'})).applied,false);
  assert.equal(f.writes.length,0);
  assert.deepEqual(f.settled,['failed']);
  assert.equal(f.w.launchContext,original);
});

test('a human history step ends the chain even after a successful inspection',async()=>{
  const f=await drawing();
  read(await f.execute('circle',hole));
  await f.bridge.history('undo',{valid:()=>true,permitted:async()=>true,signal:f.owner.signal});
  assert.equal((await f.execute('redo')).status,'document-changed');
  assert.equal(read(await f.mcp('inspect_drawing')).entityCount,0);
  assert.equal((await f.execute('redo')).isError,true);
  assert.equal(f.steps.filter(item=>item.command==='cad-history').length,1);
});

test('local dimensions survive editing the form but never become a registered command or remote history',async()=>{
  const f=await drawing();
  const {captureShape,applyShape}=f.connection;
  assert.equal(f.handlers.size,7);
  assert.equal(f.bridge.applyShape,undefined);
  assert.equal(f.bridge.captureShape,undefined);
  read(await f.execute('line',{points:[[0,0],[1,2]]}));
  for (const [id,args,entity] of [['cad-rectangle',rectangle,polyline],['cad-circle',hole,circle]]){
    const token=captureShape();
    assert.ok(Object.isFrozen(token));
    f.panelInput('keydown');
    f.panelInput('beforeinput');
    f.panelInput('pointerdown');
    const summary=await applyShape(id,args,token,()=>true);
    assert.deepEqual(summary.topEntities[0],entity);
    await assert.rejects(applyShape(id,args,token,()=>true));
    assert.equal((await f.execute('u')).status,'document-changed');
    assert.equal(read(await f.mcp('inspect_drawing')).entityCount,summary.entityCount);
    assert.equal((await f.execute('u')).isError,true);
  }
  assert.deepEqual(f.steps.map(step=>step.command),['cad-line','cad-rectangle','cad-inspect','cad-circle','cad-inspect']);
});

test('shape approval belongs to one exact visible editor and can only create two kinds of entity',async()=>{
  const f=await drawing();
  const {captureShape,applyShape}=f.connection;
  for (const [id,args] of [['cad-history',{direction:'undo'}],['cad-line',{points:[[0,0],[1,2]]}],
    ['cad-circle',{center:[0,0],radius:0}],['cad-rectangle',{p1:[1,2],p2:[1,7]}],
    ['cad-rectangle',{...rectangle,width:5}],['cad-circle',{...hole,extra:true}]]){
    await assert.rejects(applyShape(id,args,captureShape(),()=>true));
  }
  const old=captureShape(), current=captureShape();
  await assert.rejects(applyShape('cad-circle',hole,old,()=>true));
  await assert.rejects(applyShape('cad-circle',hole,structuredClone(current),()=>true));
  await assert.rejects(applyShape('cad-circle',hole,current,()=>false));
  await assert.rejects(applyShape('cad-circle',hole,captureShape(),async()=>true));
  const other=await drawing();
  await assert.rejects(applyShape('cad-circle',hole,other.connection.captureShape(),()=>true));
  assert.equal(f.steps.length,0);
});

test('the dimensions panel refuses editor typing, stale captures and any last-moment takeover',async()=>{
  for (const change of [f=>f.edit(),f=>f.input('keydown'),f=>f.input('paste'),f=>f.input('pointerdown'),
    f=>f.frame.contentDocument={},f=>f.frame.inert=true,f=>f.scope.sessionId='other',
    f=>f.scope.workspaceId='other',f=>f.w.ownerSub='other',f=>f.mount.abort(),f=>f.closed=true,f=>f.hidden=true]){
    const f=await drawing();
    const {captureShape,applyShape}=f.connection;
    const token=captureShape();
    f.before=()=>change(f);
    await assert.rejects(applyShape('cad-circle',hole,token,()=>!f.hidden));
    assert.equal(f.steps.length,0);
  }
  const f=await drawing();
  const {captureShape,applyShape}=f.connection;
  const token=captureShape();
  f.input('keydown');
  await assert.rejects(applyShape('cad-circle',hole,token,()=>true));
  assert.equal(f.steps.length,0);
  f.closed=true;
  assert.equal(captureShape(),null);
});

test('dimensions reject replaced Files records and pending native operations',async()=>{
  const f=await drawing({existing:true});
  const {captureShape,applyShape}=f.connection;
  const token=captureShape();
  f.otherVersion={acceptedRevision:crypto.randomUUID()+'.2'};
  await assert.rejects(applyShape('cad-rectangle',rectangle,token,()=>true));
  assert.equal(f.steps.length,0);
  f.otherVersion=null;
  f.before=()=>{f.project.operationPending=true;};
  await assert.rejects(applyShape('cad-circle',hole,captureShape(),()=>true));
  assert.equal(f.steps.length,0);
  assert.equal(captureShape(),null);
});

test('optional fit uses the exact new revision, after the shape committed and in the same document',async()=>{
  const f=await drawing({existing:true});
  const {captureShape,applyShape}=f.connection;
  const result=await applyShape('cad-rectangle',rectangle,captureShape(),()=>true,true);
  assert.equal(result.fitted,true);
  assert.equal(result.entityCount,1);
  assert.deepEqual(result.topEntities,[polyline]);
  assert.deepEqual(f.steps.map(({command,revision,path})=>[command,revision,path]),
    [['cad-rectangle','0',path],['cad-fit','3',path]]);
  assert.deepEqual(f.steps[1].args,{});
  assert.equal(f.project.revision,'3');
  assert.equal(f.project.dirty,true);
  const other=await applyShape('cad-circle',hole,captureShape(),()=>true,false);
  assert.ok(!Object.hasOwn(other,'fitted'));
  assert.equal(f.steps.length,3);
  await assert.rejects(applyShape('cad-circle',hole,captureShape(),()=>true,'false'));
  assert.equal(f.steps.length,3);
});

test('a failed fit reports the verified shape once, without retry or undo',async()=>{
  const f=await drawing();
  const {captureShape,applyShape}=f.connection;
  f.after=()=>{if(f.steps.length===2)throw Error('No view confirmation');};
  const result=await applyShape('cad-circle',hole,captureShape(),()=>true,true);
  assert.equal(result.fitted,false);
  assert.equal(result.entityCount,1);
  assert.deepEqual(result.topEntities,[circle]);
  assert.deepEqual(f.steps.map(step=>step.command),['cad-circle','cad-fit']);
  assert.equal(f.project.dirty,true);
  assert.equal(f.project.revision,'2');
});

test('an intervening edit, navigation or file replacement cancels only the optional fit',async()=>{
  for(const between of [f=>f.edit(),f=>f.input('pointerdown'),f=>f.hidden=true,f=>f.scope.workspaceId='3',
    f=>f.w.ownerSub='other',f=>f.frame.contentDocument={},f=>f.mount.abort(),
    f=>f.otherVersion={acceptedRevision:crypto.randomUUID()+'.9'}]){
    const f=await drawing({existing:true});
    f.checking=()=>{if(f.steps.length===1)between(f);};
    const {captureShape,applyShape}=f.connection;
    const result=await applyShape('cad-rectangle',rectangle,captureShape(),()=>!f.hidden,true);
    assert.equal(result.fitted,false);
    assert.deepEqual(result.topEntities,[polyline]);
    assert.deepEqual(f.steps.map(step=>step.command),['cad-rectangle']);
  }
});

test('the optional fit also checks the modal at synchronous native dispatch',async()=>{
  const f=await drawing();
  f.before=step=>{if(step.command==='cad-fit')f.hidden=true;};
  const {captureShape,applyShape}=f.connection;
  const result=await applyShape('cad-circle',hole,captureShape(),()=>!f.hidden,true);
  assert.equal(result.fitted,false);
  assert.deepEqual(result.topEntities,[circle]);
  assert.deepEqual(f.steps.map(step=>step.command),['cad-circle']);
});
