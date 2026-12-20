import {test} from 'node:test';
import assert from 'node:assert/strict';
import {bindCraftChat} from '../assembly/viewer/craft-chat.mjs';

test('SolidCraft can stop one preflight without closing its terminal link',async()=>{
  const terminal=new AbortController(), link=new AbortController();
  const invocations=new WeakMap();
  const session={signal:link.signal,valid:()=>!link.signal.aborted};
  const noop=()=>{};
  let bridge,finished=0,issued=0;
  const host={
    w:{ownerSub:'member',app:'solidcraft'},signal:terminal.signal,
    commands:{documentToken:()=> 'draft',bindDocument:()=>noop},
    connectCraft(value){bridge=value;return noop;},
    claimCraftReview(){return {writer:session,check:noop,finish(){finished++;}};}
  };
  const context={owner:'member',valid:()=>true,files:{temporary:false}};
  const view={
    fileBinding:{snapshot:()=>({loaded:true,documentId:'7',path:null}),subscribe:()=>noop},
    lifecycle:{snapshot:()=>({revision:1})}
  };
  let call=new AbortController();
  const editor={
    commands:[],generation:()=>0,
    capture:async()=>({stamp:'native',documentId:'7',resourceId:'draft:7'}),
    async openWriter(lifetime){
      assert.equal(lifetime,link.signal);
      return {async write(method,args,candidate,check,command){
        assert.equal(method,'solidcraft-mcp');
        assert.equal(command,call.signal);
        assert.ok(invocations.delete(candidate));
        check();
        if(args.name==='execute'){
          call.abort();
          assert.throws(check);
          assert.equal(lifetime.aborted,false);
          return {applied:false};
        }
        issued++;
        return {inspected:true};
      }};
    }
  };
  const dispose=bindCraftChat({host,view,editor,context,invocations,valid:()=>true});
  try {
    await bridge.openWriter(await bridge.capture(),session,new AbortController().signal);
    await assert.rejects(bridge.mcp({name:'execute'},call.signal),{name:'AbortError'});
    assert.equal(call.signal.aborted,true);
    assert.equal(link.signal.aborted,false);
    assert.equal(finished,0);
    call=new AbortController();
    assert.deepEqual(await bridge.mcp({name:'inspect_design'},call.signal),{inspected:true});
    assert.equal(finished,1);
    link.abort();
    await assert.rejects(bridge.mcp({name:'inspect_design'},new AbortController().signal),{name:'AbortError'});
    assert.equal(issued,1);
    assert.equal(terminal.signal.aborted,false);
  } finally {
    dispose();
  }
});
