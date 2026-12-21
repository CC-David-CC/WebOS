import {describe,test} from 'node:test';
import assert from 'node:assert/strict';
import {bindCraftChat} from '../assembly/viewer/craft-chat.mjs';

// Run the same receipt and identity checks through each mounted writer.
for(const [app,ext,saveTool] of [
  ['wordcraft','docx','save_document'],
  ['gridcraft','xlsx','save_workbook'],
  ['deckcraft','pptx','save_presentation'],
  ['pdfcraft','pdf','doc_save_copy']
])describe(app,()=>{
  const original='Documents/Report.'+ext, copy='Documents/Final report.'+ext;
  const sourceId='11111111-1111-4111-8111-111111111111';
  const destId='22222222-2222-4222-8222-222222222222';
  const save=path=>({name:saveTool,arguments:path===undefined?{}:{path:'/workspace/'+path}});
  const stale=()=>{throw new DOMException('Document changed.','AbortError');};
  const abort={name:'AbortError'};
  const refusal={isError:true,content:[{type:'text',text:'The save was refused.'}]};

  // Exercise the host binding with the same one-use Desktop claim and native
  // authorization boundaries. No editor, account, filesystem or browser needed.
  async function fixture(t,path=original) {
    const previous=globalThis.window;
    const events=globalThis.window=new EventTarget();
    const mount=new AbortController(), link=new AbortController(), input=new EventTarget();
    const grants=new WeakMap(), invocations=new WeakMap();
    const w={app,ownerSub:'example'};
    const file={loaded:true,documentId:'7',path,revision:path&&'a'.repeat(64),acceptedRevision:path&&sourceId+'.1'};
    const version=()=>({sha256:file.revision,acceptedRevision:file.acceptedRevision});
    const f={w,file,link,mount,log:[],writes:0,checks:0,saved:0,finished:0,generation:0};
    const context={owner:w.ownerSub,valid:()=>!f.switched,files:{
      async version(name){
        assert.equal(name,file.path);
        f.checks++;
        const seen=version();
        await f.checking?.();
        return f.remote??seen;
      }
    }};
    const view={
      fileBinding:{snapshot:()=>({...file}),subscribe(fn){f.changed=fn;return ()=>delete f.changed;}},
      lifecycle:{snapshot:()=>({revision:f.generation,dirty:true})}
    };
    const host={w,signal:mount.signal,
      commands:{
        bindDocument(fn){f.document=fn;return ()=>delete f.document;},
        documentToken:()=>f.document()&&file.acceptedRevision||'blank'
      },
      connectCraft(value){f.bridge=value;return ()=>delete f.bridge;},
      claimCraftReview(signal,command,args){
        const grant=grants.get(signal);
        if(signal.aborted||command!==app+'-mcp'||grant?.encoded!==JSON.stringify(args))return;
        grants.delete(signal);
        return grant;
      }
    };
    f.touch=()=>{f.generation++;input.dispatchEvent(new Event('change'));};
    f.adopt=(dest,changes={})=>{
      Object.assign(file,{path:dest,revision:'b'.repeat(64),
        acceptedRevision:dest===original?sourceId+'.2':destId+'.1'},changes);
      w.launchContext={storage:'account',owner:context.owner,path:file.path,...version()};
      f.log.push('binding');
      f.changed();
    };
    const editor={
      commands:[],generation:()=>f.generation,
      capture:async()=>({stamp:'native',documentId:file.documentId,resourceId:file.path||'draft:'+file.documentId}),
      async openWriter(signal,attached,check){
        check();
        const target=await this.capture();
        return {async write(id,args,candidate,guard){
          f.candidate=candidate;
          const invocation=invocations.get(candidate);
          assert.ok(Object.isFrozen(candidate));
          assert.deepEqual(invocation.request,{command:id,documentId:target.documentId,resourceId:target.resourceId});
          if(f.claiming)await f.claiming();
          if(!f.unclaimed){
            assert.equal(invocations.delete(candidate),true);
            invocation.check();
          }
          f.log.push('native');
          const dest=args.arguments.path?.slice('/workspace/'.length)??file.path;
          const generation=f.generation;
          await f.held?.();
          guard();
          // The native writer checks its captured input generation at the
          // conditional write. A refused write must never count as saved.
          if(!attached()||signal.aborted||generation!==f.generation||f.refuse)return refusal;
          f.writes++;
          if(f.failure)throw f.failure;
          if(!f.skipAdoption)f.adopt(dest,f.changes);
          await f.beforeReceipt?.();
          f.log.push('receipt');
          if(app==='pdfcraft')return {isError:false,status:'copied',
            content:[{type:'text',text:JSON.stringify({savedCopy:true,bytes:120,doc:7,path:'/workspace/'+(f.receiptPath??dest)})}]};
          return {isError:!!f.contradiction,status:'saved',savedPath:f.receiptPath??dest,
            content:[{type:'text',text:JSON.stringify({saved:true,path:'/workspace/'+dest})}]};
        }};
      }
    };
    f.folders=[];
    f.dispose=bindCraftChat({editor,view,host,context,valid:()=>!f.closed,invocations,input,
      notifyFolder:path=>f.folders.push(path)});
    t.after(()=>{
      link.abort();f.dispose();
      if(previous===undefined)delete globalThis.window;
      else globalThis.window=previous;
    });
    const bridge=f.bridge, resource=bridge.resource();
    const writer={signal:link.signal,valid:()=>!link.signal.aborted&&!f.revoked&&bridge.resource()===resource};
    events.addEventListener('webos:craft-windows',()=>{
      if(bridge.resource()!==resource&&!link.signal.aborted){f.log.push('unlink');link.abort();}
    });
    f.resource=resource;
    f.offer=await bridge.capture();
    await bridge.openWriter(f.offer,writer,new AbortController().signal);
    f.issue=(args=save(copy))=>{
      const cancel=new AbortController();
      const signal=AbortSignal.any([link.signal,cancel.signal]);
      const check=()=>{if(signal.aborted||!writer.valid())stale();};
      grants.set(signal,{writer,check,encoded:JSON.stringify(args),
        saved(){check();f.saved++;f.log.push('saved');},
        finish(){check();f.finished++;f.log.push('finish');}});
      return {cancel:()=>cancel.abort(),run:(body=args)=>bridge.mcp(body,signal)};
    };
    f.pending=()=>invocations.has(f.candidate);
    return f;
  }

  if(app==='gridcraft'){
    for(const [label,args] of [
      ['cell edit',{name:'set_cell',arguments:{cell:'B2',input:'500'}}],
      ['screenshot',{name:'screenshot',arguments:{path:'/workspace/Documents/Chart.png'}}],
      ['save',save(copy)]
    ])test('human input during the Files check stops a pending '+label,async t=>{
      const f=await fixture(t), call=f.issue(args);
      const entered=Promise.withResolvers(), release=Promise.withResolvers();
      f.checking=()=>{entered.resolve();return release.promise;};
      const pending=call.run();
      await entered.promise;
      f.touch();
      release.resolve();
      assert.deepEqual(await pending,{applied:false,status:'document-changed'});
      assert.equal(f.writes,0);
      assert.equal(f.saved,0);
      assert.equal(f.finished,1);
      assert.deepEqual(f.log,['finish']);
      assert.equal(f.bridge.resource(),f.resource);
      assert.equal(f.link.signal.aborted,false);
      await assert.rejects(call.run(),abort);
      // Input before the next, separately authorized call is allowed.
      f.touch();
      assert.equal((await f.issue(save()).run()).status,'saved');
      assert.equal(f.writes,1);
    });

    test('input after the Files check still blocks the one-use claim',async t=>{
      const f=await fixture(t), call=f.issue();
      f.claiming=f.touch;
      await assert.rejects(call.run(),abort);
      assert.equal(f.writes+f.finished+f.saved,0);
      assert.deepEqual(f.log,[]);
      assert.equal(f.pending(),false);
      await assert.rejects(call.run(),abort);
    });

    test('a revoked writer takes precedence over simultaneous keyboard input',async t=>{
      const f=await fixture(t), call=f.issue();
      f.checking=async()=>{f.touch();call.cancel();};
      await assert.rejects(call.run(),abort);
      assert.equal(f.writes+f.finished+f.saved,0);
      assert.deepEqual(f.log,[]);
      await assert.rejects(call.run(),abort);
    });
  }


  if(app==='pdfcraft'){
    test('copying keeps the original file, version and connection',async t=>{
      const f=await fixture(t);
      f.skipAdoption=true;
      const before={...f.file}, call=f.issue();
      assert.equal((await call.run()).status,'copied');
      assert.deepEqual(f.folders,[copy]);
      assert.equal(f.finished,1);
      assert.equal(f.saved,0);
      assert.equal(f.writes,1);
      assert.deepEqual(f.file,before);
      assert.equal(f.bridge.resource(),f.resource);
      assert.equal(f.link.signal.aborted,false);
      await assert.rejects(call.run(),abort);
      assert.equal(f.writes,1);
    });
    test('a mismatched copy receipt cannot refresh Files',async t=>{
      const f=await fixture(t);
      f.skipAdoption=true;
      f.receiptPath='Documents/Another.pdf';
      await assert.rejects(f.issue().run(),abort);
      assert.deepEqual(f.folders,[]);
      assert.equal(f.saved+f.finished,0);
    });
    test('a copy cannot acknowledge a change of document',async t=>{
      const f=await fixture(t);
      await assert.rejects(f.issue().run(),abort);
      assert.equal(f.link.signal.aborted,true);
      assert.equal(f.saved+f.finished,0);
    });
    test('a changed source prevents the copy before native dispatch',async t=>{
      const f=await fixture(t);
      f.remote={sha256:f.file.revision,acceptedRevision:destId+'.1'};
      await assert.rejects(f.issue().run(),abort);
      assert.equal(f.writes,0);
      assert.equal(f.saved+f.finished,0);
    });
    return;
  }

  for(const [label,start,destination] of [
    ['blank to named',null,copy],['Save As',original,copy],
    ['same path',original,original],['implicit save',original,undefined]
  ]){
    test(label+' defers adoption until the verified receipt and retires only a changed resource',async t=>{
      const f=await fixture(t,start), call=f.issue(save(destination));
      const changed=destination===copy;
      f.beforeReceipt=async()=>{
        assert.equal(f.saved,0);
        assert.equal(f.offer.signal.aborted,false);
        assert.equal(f.bridge.resource(),f.resource);
        assert.equal(f.link.signal.aborted,false);
        assert.equal(await f.bridge.capture(),null);
        assert.equal(f.pending(),false);
      };
      const answer=await call.run();
      assert.equal(answer.status,'saved');
      assert.equal(answer.savedPath,destination??original);
      assert.equal(f.saved,1);
      assert.equal(f.finished,0);
      assert.equal(f.checks,start?2:0);
      assert.deepEqual(f.log,['native','binding','receipt','saved',...(changed?['unlink']:[])]);
      assert.equal(f.offer.signal.aborted,true);
      assert.equal(f.link.signal.aborted,changed);
      assert.equal(f.bridge.resource()===f.resource,!changed);
      assert.equal(f.bridge.resource().path,answer.savedPath);
      assert.equal((await f.bridge.capture()).resourceId,answer.savedPath);
      await assert.rejects(call.run(),abort);
      assert.equal(f.writes,1);
      assert.equal(f.saved,1);
    });
  }

  test('one exact claim and native authorization are required, including during a pending save',async t=>{
    const f=await fixture(t), call=f.issue();
    await assert.rejects(call.run(save(original)),abort);
    assert.equal(f.checks,1);
    f.held=async()=>{
      await assert.rejects(call.run(),abort);
      await assert.rejects(f.issue().run(),abort);
    };
    assert.equal((await call.run()).status,'saved');
    assert.equal(f.writes,1);
    assert.equal(f.saved,1);
  });

  test('an unconsumed native authorization cannot report a save',async t=>{
    const f=await fixture(t);
    f.unclaimed=true;f.skipAdoption=true;
    await assert.rejects(f.issue(save()).run(),abort);
    assert.equal(f.saved,0);
    assert.equal(f.pending(),false);
  });

  for(const [reason,change] of [
    ['Stop',f=>f.link.abort()],['request cancellation',(_,call)=>call.cancel()],
    ['revocation',f=>f.revoked=true],['workspace owner changed',f=>f.w.ownerSub='other'],
    ['signed session changed',f=>f.switched=true],['unmount',f=>f.mount.abort()]
  ]){
    for(const stage of ['checking','beforeReceipt']){
      test(reason+' during '+stage+' prevents a saved acknowledgement',async t=>{
        const f=await fixture(t), call=f.issue();
        f[stage]=()=>change(f,call);
        await assert.rejects(call.run(),abort);
        assert.equal(f.writes,stage==='checking'?0:1);
        assert.equal(f.saved,0);
        assert.equal(f.finished,0);
        assert.equal(f.pending(),false);
        if(stage==='beforeReceipt'&&f.bridge?.resource()){
          assert.notEqual(f.bridge.resource(),f.resource);
          assert.equal(f.bridge.resource().path,copy);
          assert.equal(f.offer.signal.aborted,true);
        }
        await assert.rejects(call.run(),abort);
      });
    }
  }

  for(const [reason,remote] of [
    ['replaced object',{sha256:'a'.repeat(64),acceptedRevision:destId+'.1'}],
    ['new version with identical bytes',{sha256:'a'.repeat(64),acceptedRevision:sourceId+'.2'}],
    ['changed digest',{sha256:'b'.repeat(64),acceptedRevision:sourceId+'.1'}]
  ]){
    test(reason+' blocks native dispatch',async t=>{
      const f=await fixture(t);
      f.remote=remote;
      await assert.rejects(f.issue().run(),abort);
      assert.deepEqual(f.log,[]);
      assert.equal(f.saved,0);
      assert.equal(f.writes,0);
    });
  }

  for(const [reason,setup] of [
    ['no adoption',{skipAdoption:true}],
    ['different destination',{changes:{path:'Documents/Other.'+ext},receiptPath:'Documents/Other.'+ext}],
    ['different receipt',{receiptPath:original}],
    ['different document',{changes:{documentId:'8'}}],
    ['unloaded file',{changes:{loaded:false}}],
    ['missing revision',{changes:{acceptedRevision:null}}],
    ['invalid digest',{changes:{revision:'broken'}}]
  ]){
    test(reason+' cannot confirm the requested Save As',async t=>{
      const f=await fixture(t);
      Object.assign(f,setup);
      await assert.rejects(f.issue().run(),abort);
      assert.equal(f.saved,0);
      assert.equal(f.finished,0);
      assert.equal(f.pending(),false);
      if(!f.skipAdoption)assert.equal(f.link.signal.aborted,true);
    });
  }

  test('a held save refused by the native human input guard returns the refusal once',async t=>{
    const f=await fixture(t), call=f.issue();
    const held=Promise.withResolvers(), release=Promise.withResolvers();
    f.held=()=>{held.resolve();return release.promise;};
    const answer=call.run();
    await held.promise;
    f.touch();
    release.resolve();
    assert.deepEqual(await answer,refusal);
    assert.equal(f.saved,0);
    assert.equal(f.finished,1);
    assert.equal(f.writes,0);
    assert.equal(f.bridge.resource(),f.resource);
    await assert.rejects(call.run(),abort);
  });

  test('an unknown write outcome is never acknowledged or automatically retried',async t=>{
    const f=await fixture(t), call=f.issue();
    f.failure=Error('Receipt lost');
    await assert.rejects(call.run(),f.failure);
    await assert.rejects(call.run(),abort);
    assert.equal(f.saved,0);
    assert.equal(f.finished,0);
    assert.equal(f.writes,1);
    assert.equal(f.pending(),false);
    assert.equal(f.bridge.resource(),f.resource);
  });

  test('a failure after a new binding still retires the original link',async t=>{
    const f=await fixture(t);
    f.beforeReceipt=()=>{throw Error('Unknown result');};
    await assert.rejects(f.issue().run(),/Unknown result/);
    assert.equal(f.saved,0);
    assert.equal(f.finished,0);
    assert.equal(f.link.signal.aborted,true);
    assert.equal(f.bridge.resource().path,copy);
    assert.equal(f.pending(),false);
  });

  test('a same-object save permits a fresh authorized save against the new revision',async t=>{
    const f=await fixture(t), first=f.issue(save());
    await first.run();
    await assert.rejects(first.run(),abort);
    const next=await f.bridge.capture();
    assert.equal(next.signal.aborted,false);
    f.changes={acceptedRevision:sourceId+'.3',revision:'b'.repeat(64)};
    assert.equal((await f.issue(save(original)).run()).savedPath,original);
    assert.equal(next.signal.aborted,true);
    assert.equal(f.checks,3);
    assert.equal(f.writes,2);
    assert.equal(f.saved,2);
    assert.equal(f.bridge.resource(),f.resource);
    assert.equal(f.link.signal.aborted,false);
  });

  test('an adopted destination cannot silently follow a different document and back',async t=>{
    const f=await fixture(t);
    f.beforeReceipt=()=>{
      f.adopt(copy,{documentId:'8'});
      f.adopt(copy,{documentId:'7'});
    };
    await assert.rejects(f.issue().run(),abort);
    assert.equal(f.saved,0);
    assert.equal(f.link.signal.aborted,true);
    assert.equal(f.pending(),false);
  });

  test('cancel after native admission but before writing prevents dispatch',async t=>{
    const f=await fixture(t), call=f.issue();
    f.held=()=>call.cancel();
    await assert.rejects(call.run(),abort);
    assert.equal(f.writes,0);
    assert.equal(f.saved,0);
    assert.equal(f.finished,0);
    assert.equal(f.pending(),false);
  });

  test('a write refusal never produces a saved receipt or a second attempt',async t=>{
    const f=await fixture(t), call=f.issue();
    f.refuse=true;
    assert.deepEqual(await call.run(),refusal);
    await assert.rejects(call.run(),abort);
    assert.deepEqual(f.log,['native','finish']);
    assert.equal(f.saved,0);
    assert.equal(f.offer.signal.aborted,false);
    assert.equal(f.pending(),false);
  });

  for(const [reason,destination,setup] of [
    ['contradictory error and saved status',copy,{contradiction:true}],
    ['replaced storage object at the original path',original,{changes:{acceptedRevision:destId+'.1'}}],
    ['changed bytes under the same ordinal',original,{changes:{acceptedRevision:sourceId+'.1'}}],
    ['malformed storage UUID',copy,{changes:{acceptedRevision:'broken.1'}}],
    ['missing revision ordinal',copy,{changes:{acceptedRevision:destId}}],
    ['zero revision ordinal',copy,{changes:{acceptedRevision:destId+'.0'}}],
    ['noncanonical revision ordinal',copy,{changes:{acceptedRevision:destId+'.01'}}],
    ['nonnumeric revision ordinal',copy,{changes:{acceptedRevision:destId+'.1x'}}],
    ['overlong revision ordinal',copy,{changes:{acceptedRevision:destId+'.12345678901234567890'}}]
  ]){
    test(reason+' cannot yield a saved receipt',async t=>{
      const f=await fixture(t);
      Object.assign(f,setup);
      const call=f.issue(save(destination));
      await assert.rejects(call.run(),abort);
      assert.equal(f.saved,0);
      assert.equal(f.finished,0);
      assert.equal(f.pending(),false);
      await assert.rejects(call.run(),abort);
      assert.equal(f.writes,1);
    });
  }

  for(const [label,destination,next] of [
    ['Save As',copy,destId+'.2'],['same path',original,sourceId+'.3']
  ]){
    test(label+' cannot acknowledge two different binding versions in a single save',async t=>{
      const f=await fixture(t);
      f.beforeReceipt=()=>f.adopt(destination,{acceptedRevision:next});
      await assert.rejects(f.issue(save(destination)).run(),abort);
      assert.equal(f.saved,0);
      assert.equal(f.finished,0);
      assert.equal(f.pending(),false);
      assert.equal(f.writes,1);
    });
  }

  test('repeating the same binding callback does not invalidate a single adoption',async t=>{
    const f=await fixture(t);
    f.beforeReceipt=()=>f.changed();
    assert.equal((await f.issue().run()).savedPath,copy);
    assert.equal(f.saved,1);
    assert.equal(f.writes,1);
    assert.equal(f.link.signal.aborted,true);
  });

  for(const notify of [false,true]){
    test('unchanged bytes and accepted revision permit a same-path no-op'+(notify?' with notification':''),async t=>{
      const f=await fixture(t), call=f.issue(save());
      f.skipAdoption=!notify;
      f.changes={revision:f.file.revision,acceptedRevision:f.file.acceptedRevision};
      assert.equal((await call.run()).savedPath,original);
      assert.equal(f.saved,1);
      assert.equal(f.link.signal.aborted,false);
      assert.equal(f.bridge.resource(),f.resource);
      await assert.rejects(call.run(),abort);
      assert.equal(f.writes,1);
    });
  }

  test('a notification of the original binding before a same-path write is not a second adoption',async t=>{
    const f=await fixture(t);
    f.held=()=>f.changed();
    assert.equal((await f.issue(save()).run()).savedPath,original);
    assert.equal(f.saved,1);
    assert.equal(f.writes,1);
    assert.equal(f.bridge.resource(),f.resource);
    assert.equal(f.link.signal.aborted,false);
    assert.equal(f.offer.signal.aborted,true);
  });

  test('a return to the original binding after a distinct adoption invalidates the receipt',async t=>{
    const f=await fixture(t), before={...f.file};
    f.beforeReceipt=()=>f.adopt(original,before);
    await assert.rejects(f.issue(save(original)).run(),abort);
    assert.equal(f.saved,0);
    assert.equal(f.finished,0);
    assert.equal(f.pending(),false);
    assert.equal(f.writes,1);
  });
});
