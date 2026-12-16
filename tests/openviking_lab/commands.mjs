import {createDocumentOperations,createDocumentOperationCoordinator} from '../../platform/runtime/active-system/assets/desktop/document-operations.mjs';
import {createCommandRegistry} from '../../platform/runtime/active-system/assets/desktop/command-registry.mjs';
import {mount as calculator} from '../../apps/calculator/apps/system/calculator/index.mjs';
import {mount as files} from '../../apps/files/apps/system/files/index.mjs';
const session={};
const registry=createCommandRegistry({currentSubject:()=>'test',currentSession:()=>session});
window.codiDesktopCommands=registry;
const ctx={valid:()=>true,path:x=>x,owner:'test',files:{list:async()=>({entries:[{name:'brief.md',path:'/Documents/brief.md',status:'synced',version:1}]}),sync:async()=>{},stat:async()=>({status:'synced',version:1,sha256:'a'.repeat(64)})}};
for(const [id,mount] of Object.entries({calculator,files})){
 const control=new AbortController();
 const view=mount({w:{},ui:{make,textButton,appInput:()=>make('input')},storage:{signedInSubject:()=>'test',mirrorFileContext:async()=>ctx},documentOperations:createDocumentOperations({coordinator:createDocumentOperationCoordinator(),signal:control.signal}),commands:registry.scope({windowId:id,appId:id,owner:'test',isOpen:()=>true}),onDispose:()=>{},signal:control.signal,desktop:{}});
 document.body.append(view.element);
}
