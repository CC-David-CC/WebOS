// Synthetic account and window renderer. All launch, activation, pairing, binding
// and close decisions come from the assembled Desktop class.
const currentSession = {public:{name:'fixture',kind:'account',sub:'fixture',sid:crypto.randomUUID()}};
const owner = currentSession.public.sub, signedInSubject=()=>owner;
const make=(tag,cls='',text='')=>Object.assign(document.createElement(tag),{className:cls,textContent:text});
const textButton=(text,onclick)=>Object.assign(make('button','',text),{onclick});
const enabledApp=id=>['ai-chat','open-webui','files','text'].includes(id);
const integratedEditorNames={},drakonApps={},learningGames={},accountDocumentNames={text:'Text Editor'};
const accountWindow=w=>!w.ownerSub||w.ownerSub===owner,accountApp=()=>null,isAccountApp=()=>false;
const applicationName=id=>id,displayedWindowTitle=w=>w.title,windowHasChanges=()=>false;
const surfaces=new Map(),windowRect=({x,y,w,h})=>({x,y,w,h});
const state=window.state={applications:true,reads:[],versions:[],writes:0,lists:0,revision:1,replies:[],errors:[]};
const path='Lantern-775.txt',hidden='Unlisted.txt',book='Lantern.xlsx',stamp=crypto.randomUUID();
const marker='private-'+crypto.randomUUID(),bytes=new TextEncoder().encode(marker);
const now=performance.now.bind(performance);
let clockOffset=0;
performance.now=()=>now()+clockOffset;
const setup=async(app,thread,phone)=>{
  const {createCommandRegistry}=await import('/registry.mjs');
  const hash=async data=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',data)),
    n=>n.toString(16).padStart(2,'0')).join('');
  const originalDigest=await hash(bytes);
  let digest=originalDigest,saved=bytes;
  window.replaceSavedText=async()=>{
    window.latestMarker='current-'+crypto.randomUUID();
    saved=new TextEncoder().encode(latestMarker);
    digest=await hash(saved);
    state.revision++;
  };
  window.currentDocumentMatches=async()=>{
    const status=await view('text').inspect();
    const resource=desktop.windows.find(w=>w.app==='text').launchContext;
    return status.loaded&&!status.loading&&!status.loadError&&!status.dirty&&status.revision===digest&&
      resource.sha256===digest&&resource.acceptedRevision===stamp+'.'+state.revision&&
      document.querySelector('.cm-content')?.textContent===new TextDecoder().decode(saved);
  };
  const accountFile=()=>({sha256:digest,acceptedRevision:stamp+'.'+state.revision,bytes:saved.length});
  const files={
    check(){},
    async list(folder){
      if(folder!=='')throw Error('Unexpected folder');
      state.lists++;
      if(state.holdList)await new Promise(r=>state.listReady=r);
      return {entries:[path,hidden,book].map(name=>({name,directory:false,bytes:saved.length}))};
    },
    async version(name){
      state.versions.push(name);
      if(name!==path)throw Error('Unexpected path');
      return accountFile();
    },
    async read(name){
      state.reads.push(name);
      if(name!==path)throw Error('Unexpected path');
      if(state.holdRead||state.holdAt===state.reads.length)await new Promise(r=>state.readReady=r);
      if(state.replaceAt===state.reads.length)state.revision++;
      return {...accountFile(),data:saved.slice()};
    },
    async write(){state.writes++;throw Error('Unexpected write')},
    async request(op,data){
      if(op==='launch')return {ticket:'x'.repeat(43),origin:'https://chat.invalid'};
      if(op==='list-chat-files')return {files:[]};
      if(op==='assistant-tools'&&data.resource===app&&data.thread===thread)
        return {revision:'r1',calculator:false,applications:state.applications};
      throw Error('Unexpected request '+op);
    }
  };
  const storage={signedInSubject,accountFileContext:async()=>({owner,valid:()=>true,files})};
  const registry=window.codiDesktopCommands=createCommandRegistry({currentSubject:signedInSubject,currentSession:()=>currentSession});
  const mounted=new Map();
  const desktop=window.desktop=Object.assign(Object.create(Desktop.prototype),{
    windows:[],current:0,active:null,nextId:1,root:document.body,singleApp:phone,mobile:phone,
    config:{titleHeight:32},viewport:{clientHeight:innerHeight,clientWidth:innerWidth},workspaceFocus:new Map(),
    workWidth:()=>innerWidth,appAvailable:enabledApp,saveLayout:()=>true,closePopups(){},
    render(){
      for(const [w,node] of mounted)if(!this.windows.includes(w)){
        node.controller.abort();node.appView?.dispose();node.remove();mounted.delete(w);
      }
      for(const w of this.windows){
        this.fitWindow(w);
        if(!mounted.has(w)){
          const node=make('section','window');
          mounted.set(w,node);node.dataset.window=w.id;node.dataset.app=w.app;
          node.controller=new AbortController();
          node.append(make('span','caption-text',w.title));document.body.append(node);
          node.addEventListener('pointerdown',()=>{if(this.active!==w.id)this.activateWindow(w)});
          void (async()=>{
            const {mount}=await import('/'+w.app+'.mjs');
            if(!this.windows.includes(w))return;
            const commands=registry.scope({windowId:String(w.id),appId:w.app,owner,isOpen:()=>this.windows.includes(w)});
            const host={w,commands,desktop:this,session:()=>currentSession,storage,signal:node.controller.signal,
              assistantCommands,chatAssistantBar,ui:{confirm:confirmDesktop}};
            const view=node.appView=mount(host);
            view.element.style.cssText+=';min-height:0;flex:1;display:flex;flex-direction:column;overflow:hidden';
            node.append(view.element);
            await view.ready;
          })().catch(e=>state.errors.push(e.message));
        }
        const node=mounted.get(w);
        node.style.cssText='position:fixed;flex-direction:column;overflow:hidden;background:white;display:'+
          (phone&&w.id!==this.active?'none':'flex')+';z-index:'+(w.id===this.active?99:w.id)+
          ';left:'+w.x+'px;top:'+w.y+'px;width:'+w.w+'px;height:'+w.h+'px';
      }
    }
  });
  const chat=desktop.launch(app);
  window.focusChat=()=>desktop.activateWindow(chat);
  window.view=id=>[...mounted].find(([w])=>w.app===id)?.[1].appView;
  window.checkPrivacy=()=>!JSON.stringify(state.replies).includes(marker)&&
    !JSON.stringify(state.replies).includes(digest)&&!JSON.stringify(state.replies).includes(hidden)&&
    !JSON.stringify(state.replies).includes(originalDigest)&&!JSON.stringify(state.replies).includes('Unsaved local edits')&&
    (!window.latestMarker||!JSON.stringify(state.replies).includes(latestMarker));
};
window.WebSocket=class {
  constructor(url){
    const params=new URL(url).searchParams;
    this.thread=params.get('thread')||'draft/'+params.get('draft');
    this.readyState=1;window.socket=this;
  }
  close(){this.readyState=3}
  pending=new Map();
  send(text){
    const {id,result}=JSON.parse(text);state.replies.push(result);
    this.pending.get(id)(result);this.pending.delete(id);
  }
  rpc(action,request){
    return new Promise(resolve=>{
      const id=crypto.randomUUID();
      this.pending.set(id,resolve);
      this.onmessage({data:JSON.stringify({id,action,thread:this.thread,revision:'r1',request})});
    });
  }
};
