import {createCommandRegistry} from '/fixtures/command-registry.mjs';
import {mount as calculator} from '/fixtures/calculator/index.mjs';
import {mount as files} from '/fixtures/files/index.mjs';

const session={public:{sub:'test',kind:'registered',sid:'sid'}};
const registry=createCommandRegistry({currentSubject:()=>'test',currentSession:()=>session});
window.codiDesktopCommands=registry;
const ctx={valid:()=>true,owner:'test',files:{
  check(){},list:async()=>({entries:[{name:'brief.md',directory:false,bytes:120}]}),
  version:async()=>({sha256:'a'.repeat(64)})
}};
for(const [id,mount] of Object.entries({calculator,files})){
  const control=new AbortController();
  const w={id,title:id,ownerSub:'test'};
  const view=mount({w,session:()=>session,storage:{signedInSubject:()=>'test',accountFileContext:async()=>ctx},
    commands:registry.scope({windowId:id,appId:id,owner:'test',isOpen:()=>true}),
    askAIChat:(...args)=>window.asked=args,onDispose:()=>{},signal:control.signal,desktop:{windows:[w]}});
  view.element.style.cssText='position:relative;height:540px;width:960px';
  document.body.append(view.element);
  await view.ready;
}
