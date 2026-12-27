/**
 * Join one native editor and its existing signed-in Desktop command scope.
 * The editor's credentials, binding, selections and review snapshots never
 * enter a command list. Only Desktop can supply a confirmed, one-use request.
 */
export function bindCraftChat({editor,view,host,context,valid,invocations,input,notifyFolder}) {
  const stale = () => { throw new DOMException('Review the current document again.', 'AbortError'); };
  const binding = () => view.fileBinding.snapshot();
  let token, identity, resourceKey, resource, previous, working=false, disposed=false;
  const removers=[];
  const live=()=>!disposed && valid() && context.valid() && !host.signal.aborted &&
    !context.files.temporary && context.owner===host.w.ownerSub;
  function changed() {
    const file=binding();
    const key=JSON.stringify([file.loaded,file.documentId,file.path,file.revision,file.acceptedRevision]);
    if(key===identity)return;
    // Per-action snapshots always expire on save. A live editing session can
    // follow an ordinary save to the same storage object, never Save As.
    const resourceId=JSON.stringify([file.loaded,file.documentId,file.path,
      file.acceptedRevision?.split('.')[0]??file.revision]);
    previous=token&&resourceId===resourceKey?{signal:token.signal,binding:host.w.launchContext}:null;
    if(resourceId!==resourceKey){
      resourceKey=resourceId;
      resource=file.loaded&&file.documentId?Object.freeze({path:file.path}):null;
    }
    token?.abort();
    identity=key;
    token=file.loaded && file.documentId ? new AbortController() : null;
    if(typeof window!=='undefined')window.dispatchEvent(new Event('webos:craft-windows'));
  }
  function state() {
    if(!live()||!token||token.signal.aborted)stale();
    const generation=editor.generation(), life=view.lifecycle.snapshot();
    const documentToken=host.commands.documentToken();
    if(!Number.isSafeInteger(generation)||generation<0||!Number.isSafeInteger(life.revision)||
       life.pending||life.quiesced||!documentToken)stale();
    return {key:JSON.stringify([documentToken,generation,life.revision,life.dirty]),
      signal:token.signal,generation,dirty:life.dirty,revision:life.revision,documentToken};
  }
  function stamp() {
    try{return state().key;}catch{return null;}
  }
  function current(offer) {
    const file=binding();
    if(!offer||offer.signal.aborted||token?.signal!==offer.signal||stamp()!==offer.key||
       file.documentId!==offer.documentId||(file.path||'draft:'+file.documentId)!==offer.resourceId)stale();
    return file;
  }
  // Only the mounted editor determines the scope of this private call.
  const saveTools={wordcraft:'save_document',gridcraft:'save_workbook',deckcraft:'save_presentation',pdfcraft:null,solidcraft:'save',photocraft:'doc_save',cadcraft:'save',opencadstudio:'save'};
  const writerMethod=Object.hasOwn(saveTools,host.w.app)?host.w.app+'-mcp':null;
  const saveTool=writerMethod&&saveTools[host.w.app];
  let writer, adopting;
  // Only Desktop holds the private bridge. This writer is never listed as a
  // command and cannot be selected by a chat argument or an untrusted event.
  async function openWriter(offer,session,signal) {
    if(working || writer || !session.valid() || signal.aborted)stale();
    const file=current(offer), target=resource;
    const attached=()=>live()&&!session.signal.aborted&&resource===target&&session.valid();
    const check=()=>{
      if(!attached()||signal.aborted||offer.signal!==token?.signal)stale();
    };
    working=true;
    try {
      await verifyFile(file,signal,check);
      const native=await editor.openWriter(session.signal,attached,check);
      check();
      writer={native,attached,session};
      session.signal.addEventListener('abort',()=>{if(writer?.session===session)writer=null;},{once:true});
    } finally {working=false;}
  }
  const bridge=Object.freeze({
    stamp,
    ...(typeof editor.openWriter==='function'?{
      openWriter,
      // Only the terminal writer has this endpoint. A guest argument cannot
      // select it in the generic Desktop action registry.
      ...(writerMethod?{mcp:(args,signal)=>perform(writerMethod,args,signal)}:{})
    }:{}),
    holdStep:()=>editor.holdStep?.(),
    async afterAutosave(offer) {
      const saved=previous, before=state();
      if(working||!editor.afterAutosave||!offer?.dirty||before.dirty||!offer.signal.aborted||
         saved?.signal!==offer.signal||saved.binding!==host.w.launchContext||offer.generation!==before.generation)stale();
      const native=await editor.afterAutosave(offer.stamp,offer.revision,before.revision);
      if(working||previous!==saved||saved.binding!==host.w.launchContext||!native?.stamp||
         native.documentId!==offer.documentId||native.resourceId!==offer.resourceId)stale();
      const next=Object.freeze({...offer,...before,stamp:native.stamp});
      const file=current(next), launch=saved.binding;
      if(!launch||launch.owner!==context.owner||launch.storage!=='account'||launch.path!==file.path||
         launch.sha256!==file.revision||!file.acceptedRevision||launch.acceptedRevision!==file.acceptedRevision)stale();
      return next;
    },
    onInput:(fn,signal)=>input?.addEventListener('change',fn,{signal}),
    resource:()=>live()?resource:null,
    async capture() {
      if(working)return null;
      const initial=state();
      const native=await editor.capture();
      if(!native || !native.stamp || working)return null;
      const offer=Object.freeze({...initial,stamp:native.stamp,
        documentId:native.documentId,resourceId:native.resourceId});
      current(offer);
      return offer;
    },
    async review(offer,id,args) {
      current(offer);
      if(working)stale();
      const review=await editor.review(id,args,offer.stamp);
      const file=current(offer);
      if(!review||working)stale();
      return {review,path:file.path,dirty:offer.dirty};
    },
    async history(direction,session){
      // A trusted click operates on the editor's current history. Never
      // restore an older buffer or borrow an outstanding model request.
      if(!['undo','redo'].includes(direction)||!session.valid()||working)stale();
      const offer=await bridge.capture();
      if(working||!offer)stale();
      const check=()=>{
        if(!session.valid()||session.signal.aborted)stale();
        return current(offer);
      };
      const file=check();
      working=true;
      try{
        const lifetime=AbortSignal.any([host.signal,offer.signal,session.signal]);
        await verifyFile(file,lifetime,check);
        check.refresh=async()=>{
          if(!await session.permitted())stale();
          check();
        };
        check();
        if(!await editor.history(direction,offer.stamp,check))stale();
      }finally{working=false;}
    }
  });

  async function verifyFile(file,signal,check){
    if(file.path){
      const latest=await context.files.version(file.path,{signal});
      if(latest.sha256!==file.revision || latest.acceptedRevision!==file.acceptedRevision)stale();
    }
    check();
  }

  async function performWriter(id,args,signal,grant) {
    const active=writer, proof=token;
    if(!active||active.session!==grant.writer||!active.attached()||!proof)stale();
    const check=()=>{
      if(signal.aborted||!active.attached()||proof!==token||proof.signal.aborted||writer!==active)stale();
      grant.check();
    };
    check();
    const file=binding(), candidate=Object.freeze({});
    // GridCraft takes its native input snapshot after the asynchronous Files
    // check. Include the time spent waiting for that check in this call only.
    const gridInput=writerMethod==='gridcraft-mcp'?input:null;
    let interrupted=false;
    const interrupt=()=>{interrupted=true;};
    gridInput?.addEventListener('change',interrupt);
    working=true;
    try {
      await verifyFile(file,signal,check);
      if(interrupted){
        grant.finish();
        return {applied:false,status:'document-changed'};
      }
      const request={command:id,documentId:file.documentId,resourceId:file.path||'draft:'+file.documentId};
      // Keep the same proof function for other writers. GridCraft also
      // checks input at the one-use claim, just before native dispatch.
      const authorize=gridInput?()=>{check();if(interrupted)stale();}:check;
      invocations.set(candidate,{request,check:authorize});
      // A PDF copy never replaces the resource in the connected window.
      const save=!!saveTool&&id===writerMethod&&args.name===saveTool;
      if(save){
        const destination=args.arguments?.path;
        const path=typeof destination==='string'?destination.replace(/^\/workspace\//,''):file.path;
        adopting={candidate,original:file,path};
      }
      // Pass the individual operation lifetime through to cancellable Files
      // requests. Cancelling a call does not close the shared editor.
      const result=['opencadstudio-mcp','solidcraft-mcp','photocraft-mcp'].includes(writerMethod)?
        await active.native.write(id,args,candidate,check,signal):
        await active.native.write(id,args,candidate,check);
      // The acknowledged save rotates the file token. Save As also retires
      // the link. Never transfer a pending action to the new resource.
      if(save&&result?.status==='saved'){
        const now=binding();
        check();
        if(result.isError!==false||!adopted(now)||now.path!==result.savedPath)stale();
        grant.saved();
        return result;
      }
      check();
      if(invocations.has(candidate)||!result)stale();
      if(writerMethod==='pdfcraft-mcp'&&id===writerMethod&&args.name==='doc_save_copy'&&
         !result.isError&&result.applied!==false){
        // A create-only copy leaves fileBinding untouched. Verify the receipt
        // before notifying Files. Never adopt the copy or switch the writer.
        const path=args.arguments?.path, block=result.content?.[0];
        if(result.isError!==false||result.status!=='copied'||result.content?.length!==1||
           block?.type!=='text'||typeof block.text!=='string'||typeof path!=='string'||
           !path.startsWith('/workspace/')||path.slice(11)===file.path)stale();
        const receipt=JSON.parse(block.text);
        if(receipt?.savedCopy!==true||receipt.path!==path||receipt.doc!==Number(file.documentId)||
           !Number.isSafeInteger(receipt.bytes)||receipt.bytes<=0)stale();
        grant.finish();
        notifyFolder?.(path.slice(11));
        return result;
      }
      grant.finish();
      return result;
    } finally {
      gridInput?.removeEventListener('change',interrupt);
      invocations.delete(candidate);
      if(adopting?.candidate===candidate){
        adopting=null;
        if(!disposed)changed();
      }
      working=false;
    }
  }

  // The storage callback can precede the native receipt. Defer only the
  // exact destination of this in-flight save, never a different document
  // or a session change. Refresh the binding even on rejection or Stop.
  function adopted(file){
    if(!adopting||!working||invocations.has(adopting.candidate))return false;
    const {original,path,observed}=adopting;
    const pin=file.acceptedRevision;
    if(!file.loaded||file.documentId!==original.documentId||!path||file.path!==path||
       typeof pin!=='string'||!/^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}\.[1-9][0-9]{0,18}$/.test(pin)||
       !/^[a-f0-9]{64}$/.test(file.revision))return false;
    // A no-op may retain the current revision. A new version cannot
    // replace the storage object or change bytes under the old revision.
    if(original.path===path){
      const [id,ordinal]=pin.split('.');
      const [previous,before]=original.acceptedRevision?.split('.')??[];
      if(id!==previous||!before||BigInt(ordinal)<BigInt(before)||
         ordinal===before&&file.revision!==original.revision)return false;
    }
    // A second adoption during a save must not confirm the first file.
    if(observed)return observed.pin===pin&&observed.revision===file.revision;
    // An unchanged notification may precede the first actual write.
    if(original.path===path&&pin===original.acceptedRevision)return true;
    adopting.observed={pin,revision:file.revision};
    return true;
  }

  async function perform(id,args,signal) {
    const grant=host.claimCraftReview(signal,id,args);
    if(!grant||working)stale();
    if(id.endsWith('-mcp')&&(!grant.writer||id!==writerMethod))stale();
    if(grant.writer)return performWriter(id,args,signal,grant);
    const {offer}=grant;
    const check=()=>{
      if(signal.aborted)stale();
      grant.check();
      return current(offer);
    };
    const file=check();
    const candidate=Object.freeze({});
    check.refresh=async()=>{
      if(!await grant.verified())stale();
      check();
    };
    working=true;
    try {
      // Do not even request a file version until the user accepts. Native
      // saves separately enforce their original digest and revision.
      await verifyFile(file,signal,check);
      check();
      const request={command:id,documentId:offer.documentId,resourceId:offer.resourceId};
      invocations.set(candidate,{request,check});
      const outcome=await editor.execute(id,args,offer.stamp,candidate,check);
      if(invocations.has(candidate)||!outcome?.stamp||!outcome.result||signal.aborted)stale();
      // A successful edit can change the lifecycle revision. Only its
      // originating offer can advance to the editor-verified new state.
      const after=state();
      if(after.signal!==offer.signal||offer.signal.aborted||after.generation!==offer.generation)stale();
      grant.finish(after.key,Object.freeze({...offer,...after,stamp:outcome.stamp}));
      return outcome.result;
    } finally {
      invocations.delete(candidate);
      working=false;
    }
  }
  function dispose(){
    if(disposed)return;
    disposed=true;
    token?.abort();
    for(const remove of removers.reverse())remove();
  }
  try {
    changed();
    removers.push(view.fileBinding.subscribe(()=>{
      if(!adopted(binding()))changed();
    }));
    removers.push(host.commands.bindDocument(()=>live()?token?.signal:null));
    for(const descriptor of editor.commands) {
      removers.push(host.commands.register(descriptor,(args,{signal})=>perform(descriptor.id,args,signal)));
    }
    removers.push(host.connectCraft(bridge,host.signal));
    host.signal.addEventListener('abort',dispose,{once:true});
    return dispose;
  } catch(error) {
    dispose();
    throw error;
  }
}
