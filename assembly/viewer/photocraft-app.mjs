import {pngSize} from '../../apps/files/src/photo-copy.mjs';
import {bindCraftChat} from './craft-chat.mjs';
import {connectPhotoCraft} from '../../apps/photocraft/webos/chat-editor.mjs';
import {mountCraftAccount} from './craft-account-app.mjs';
import {createCraftRecovery} from './craft-account-recovery.mjs';

const project = {app:'photocraft', name:'PhotoCraft', extension:'.pcraft'};
export const photoRecovery = createCraftRecovery(project);

export function mount(host) {
  return mountCraftAccount(host, {...project,recovery:photoRecovery,deviceImport:true,
    connectEditor:options => connectPhotoCraft({...options,bindCraftChat,pngSize})});
}
