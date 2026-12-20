import {mountCraftAccount} from './craft-account-app.mjs';
import {createCraftRecovery} from './craft-account-recovery.mjs';
import {prepareVectorInput} from '../../apps/files/src/vector-artwork.mjs';

const project = {app:'vectorcraft', name:'VectorCraft', extension:'.vectorcraft'};
const recovery = createCraftRecovery(project);
export function mount(host) {
  return mountCraftAccount(host, {...project,recovery,reviewWindowClose:true,
    forceWebGL:true,deviceImport:true,prepareVectorInput});
}
