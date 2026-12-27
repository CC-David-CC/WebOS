/** Bind a public account application to the existing viewer's API2 host.
 * The app still owns its domain implementation, inspection and close decision.
 */
import {textRecovery} from './text-recovery.mjs';
import {wordcraftRecovery} from './wordcraft-recovery.mjs';
import {pdfcraftRecovery} from './pdfcraft-recovery.mjs';
import {bindCraftChat} from './craft-chat.mjs';
import {accountFileApp,accountFileOpenChoices,isPly,isFpgaSource,isMcraftPackage,isProjectJson,isSavedGamePath,isTextCraftSource} from './file-associations.mjs';

const restoredOfficeApps = new Set(['document-editor','spreadsheet','data-explorer']);
const checkpointEditors = new Set(['pocket-golf','memory-garden','gravity-pinball','kinetic-relay','lantern-leap','garden-defense','sky-courier','pocket-rally','sling-targets','stack-balance','physics-playground','tabletop-bot-arena']);
const mirrorFileEditors = new Set([
  ...restoredOfficeApps, 'audio-editor', 'pdf-viewer', 'pico-simulator', 'gcode-preview', 'calculator', 'jsketcher',
  'notebook', 'image-editor', 'svg-editor', 'excalidraw', 'diagrams-net', 'replicad', 'embroidery-studio',
  'stitch-converter', 'arduino-simulator', 'digital-logic', 'circuitjs', 'electronics-design', 'kiri-moto', 'mesh-tool',
  ...checkpointEditors
]);
const appSpecificFileOpeners = new Set(['motion-studio','analog-workbench','scene-viewer','splat-studio','robot-workbench','bimcraft','accounting','expenses','invoicing','contracts','help-desk','crm','inventory','time-tracking','point-of-sale','cap-table','field-service','legal-case-management','childcare','property-management','asset-register','fleet','shifts','hiring','workspace-wiki','surveys','records','honeydew','stitch-converter','firecraft','pixelcraft','lemon-studio','chromaforge','procraft','oxybrush','humanmotioncraft','align','mixstudio','retake','suhina','pro-wave','earthcraft','picasso-suite','lovecraft','freedawm','oxiguitar','guitarcraft','circuit-lab','pico-simulator','esp32sim','riscv-rust','projectcraft','metriccraft','gcode-preview','opencadstudio','sewing-pattern-drafter','prosecraft','chiralcraft','fashioncraft','clothcraft','fontcraft','diacraft']);

function gridCell(args, write) {
  return args && typeof args === 'object' && !Array.isArray(args) &&
    Object.keys(args).length === (write ? 3 : 2) &&
    typeof args.sheet === 'string' && args.sheet.length > 0 && args.sheet.length <= 31 &&
    typeof args.cell === 'string' && /^[A-Z]{1,3}[1-9]\d{0,6}$/.test(args.cell) &&
    (!write || typeof args.input === 'string' && args.input.length <= 32_767);
}

const gridCommands = Object.freeze({
  'document.inspect': args => args && typeof args === 'object' && !Array.isArray(args) && !Object.keys(args).length,
  'cell.get': args => gridCell(args, false),
  'cell.set': args => gridCell(args, true)
});

// Each bundle owns its app's launch and mount. The ID returned by New or an
// import must be the native view ID even while that view is still loading.
const pendingInstances = new WeakMap();

export function mountAccountApp(mount, host, kind, officeRecovery = null, appAgentCommands = null) {
  const element = document.createElement('div');
  element.className = 'window-content';
  element.textContent = 'Opening ' + host.w.title + '…';
  let view, disposed = false, offLifecycle, offBinding, offAgentView, chatEditor, offChat;
  const listeners = new Set();
  const authority = Object.freeze({});
  const commands = kind === 'gridcraft' ? gridCommands : appAgentCommands;
  const workspace = host.storage.workspaceFileContext;
  const guest = !!workspace && host.session()?.public.kind === 'anonymous';
  const craft = ['wordcraft','gridcraft','deckcraft','pdfcraft'].includes(kind);
  const tracksFileRevision = kind === 'text' || craft;
  const chat = craft && !guest && host.session()?.public.kind === 'registered' && host.commands &&
    typeof host.connectCraft === 'function' && typeof host.claimCraftReview === 'function';
  const input = chat ? new EventTarget() : null;
  const delegated = !guest && commands && typeof host.registerAgentView === 'function';
  const invocations = delegated || chat ? new WeakMap() : null;
  const instanceId = delegated ? pendingInstances.get(host.w) ?? crypto.randomUUID() : String(host.w.id);
  if (delegated) pendingInstances.delete(host.w);
  const launched = w => {
    if (!delegated) return {status:'opened',instanceId:String(w.id)};
    const id = crypto.randomUUID();
    pendingInstances.set(w,id);
    return {status:'opened',instanceId:id};
  };
  const session = host.session(), sessionId = session.public.sid;
  const mounted = () => !disposed && !host.signal.aborted && host.session() === session
    && host.desktop.windows.includes(host.w);
  const valid = () => mounted() && (workspace ? host.storage.workspaceOwner() : host.storage.signedInSubject()) === session.public.sub;
  const authorize = async (candidate, target) => {
    if (!valid() || target.instanceId !== instanceId || target.sessionId !== sessionId) return false;
    if (candidate === authority) return true;
    const grant = invocations?.get(candidate);
    if (!grant) return false;
    invocations.delete(candidate);
    const request = grant.request;
    if (request.documentId !== target.documentId || request.resourceId !== target.resourceId ||
        request.command !== target.operation) return false;
    grant.check();
    return true;
  };
  let bindingKey, bindingId;
  const ready = (async () => {
    const context = await (workspace || host.storage.accountFileContext)();
    if (!valid() || !context.valid()) throw new DOMException('Account view closed.', 'AbortError');
    let resource = null;
    const launch = host.w.launchContext;
    if (launch) {
      if (launch.storage !== 'account' || launch.owner !== context.owner) throw Error('An account file launch is required.');
      const restore = ['text','wordcraft','pdfcraft','gridcraft','deckcraft'].includes(kind) && launch.restore === true;
      resource = {path: launch.path, ...(restore ? {restore: true} : launch.sha256 ? {sha256: launch.sha256} : {})};
      if (tracksFileRevision && !restore && launch.acceptedRevision) resource.acceptedRevision = launch.acceptedRevision;
      if (!restore && !resource.sha256) {
        const current = await context.files.version(resource.path);
        resource.sha256 = current.sha256;
        if (tracksFileRevision && !resource.acceptedRevision && current.acceptedRevision) resource.acceptedRevision = current.acceptedRevision;
      }
    }
    if (!valid()) throw new DOMException('Account view closed.', 'AbortError');
    const activateFile = file => {
      if (!valid()) throw new DOMException('Account view closed.', 'AbortError');
      // Resolve the owning app before activating a window for one of these paths.
      if (kind==='files') {
        if (isTextCraftSource(file.path)) {
          return !!host.desktop.activateAccountFile({path: file.path, owner: context.owner}, 'text');
        }
        const target = accountFileApp(file.path, kind);
        // The pre-read activation carries a path only. A draft may still
        // belong to a previous file at that path, even with identical bytes.
        if (target === 'audio-editor' || (guest && (target === 'wordcraft' || target === 'image-editor' || target === 'replicad'))) return false;
        if (isSavedGamePath(file.path) || /[.]doc$/i.test(file.path) || isPly(file.path) || isProjectJson(file.path) || isFpgaSource(file.path) || isMcraftPackage(file.path) || appSpecificFileOpeners.has(target) || restoredOfficeApps.has(target)) return false;
      }
      return !!host.desktop.activateAccountFile({path: file.path, owner: context.owner});
    };
    const appAvailable = id => !(guest && id==='motion-studio') && (host.desktop.appAvailable?.(id) ?? window.CODI_VIEWER_PROFILE?.apps.includes(id));
    const openChoices = (path, data) => accountFileOpenChoices(path, data).filter(app=>appAvailable(app.id));
    const resolveOpenChoices = async item => {
      if (!isPly(item.path)) return openChoices(item.path);
      const file = await context.files.read(item.path, {signal:host.signal});
      if (!valid()) throw new DOMException('Account view closed.', 'AbortError');
      if (item.sha256 !== file.sha256 || (item.acceptedRevision && item.acceptedRevision !== file.acceptedRevision)) {
        throw Error('This file changed. Select it again before opening.');
      }
      const choices = openChoices(item.path, file.data);
      if (!choices.length) throw Error('No installed viewer supports this PLY format.');
      return choices;
    };
    // A chat can request activation only through the original Files review.
    // Keep the command signal transient. It must never enter window storage.
    const reviewedText = async (file, launch) => {
      const live = () => valid() && context.valid() && !file.commandSignal.aborted;
      if (!live() || guest || kind !== 'files' || file.openWith !== undefined ||
          typeof file.path !== 'string' || !/\.txt$/i.test(file.path) || !appAvailable('text')) {
        throw new DOMException('File review expired.', 'AbortError');
      }
      const {path, sha256, acceptedRevision, commandSignal} = file;
      const window = await host.desktop.reviewTextFile({path, sha256, acceptedRevision, commandSignal}, context.owner, launch);
      if (!live() || (launch && !window)) throw new DOMException('File review expired.', 'AbortError');
      return !!window;
    };
    const activateBeforeRead = async file => {
      if (file.commandSignal) return reviewedText(file, false);
      if (activateFile(file)) return true;
      const checkpoint = kind === 'files' && isSavedGamePath(file.path);
      if (guest || (!checkpoint && !mirrorFileEditors.has(accountFileApp(file.path, kind)))) return false;
      // A mirror editor can close as soon as its local save is durable. Let that
      // save reach the account before Files selects the revision to reopen.
      const mirror = await host.storage.workspaceMirrorContext().catch(error => {
        if (!checkpoint || !valid() || !context.valid()) throw error;
        return null;
      });
      if (!mirror) return false;
      const check = () => {
        if (!valid() || !context.valid() || !mirror.valid() || mirror.owner !== context.owner) {
          throw new DOMException('Account view closed.', 'AbortError');
        }
      };
      check();
      const item = await mirror.files.stat('/' + file.path).catch(() => null);
      check();
      if (item?.status === 'pending') {
        await mirror.files.sync();
        check();
      }
      return false;
    };
    const openFile = async file => {
      if (!valid()) throw new DOMException('Account view closed.', 'AbortError');
      if (file.commandSignal) {
        await reviewedText(file, true);
        return {status:'opened'};
      }
      // A second Files instance may have opened it while this read waited.
      if (file.openWith===undefined && activateFile(file)) return {status: 'activated'};
      if (file.openWith!==undefined && (kind!=='files' || !openChoices(file.path, file.data).some(app=>app.id===file.openWith))) {
        throw Error('That app is unavailable for this file.');
      }
      let target = file.openWith ?? accountFileApp(file.path,kind,file.data);
      if (target==='motion-studio' && !appAvailable(target)) target='text';
      if (window.CODI_VIEWER_PROFILE?.accountCanaries?.includes(target) && !appAvailable(target)) {
        throw Error('This app preview is unavailable for your account. Use Download to keep a copy.');
      }
      if (isPly(file.path) && target === 'text') throw Error('No installed viewer supports this PLY format.');
      if (['scene-viewer','splat-studio','robot-workbench'].includes(target) && !appAvailable(target)) {
        throw Error('The app for this file is unavailable. Use Download to keep a copy.');
      }
      if (target === 'bimcraft' && !window.CODI_VIEWER_PROFILE?.apps.includes(target)) target = 'text';
      if (!file.openWith && target === 'clothcraft' && !window.CODI_VIEWER_PROFILE?.apps.includes(target) &&
          openChoices(file.path).some(choice => choice.id === 'fashioncraft')) target = 'fashioncraft';
      if (['records','accounting','expenses','invoicing','contracts','help-desk','crm','inventory','time-tracking','point-of-sale','cap-table','field-service','legal-case-management','childcare','property-management','asset-register','fleet','shifts','hiring','workspace-wiki','surveys','sewing-pattern-drafter','prosecraft','chiralcraft','fashioncraft','fontcraft','diacraft'].includes(target) &&
          !window.CODI_VIEWER_PROFILE?.apps.includes(target)) throw Error('The editor for this file is unavailable. Use Download to keep a copy.');
      if (['calculator','jsketcher','notebook'].includes(target) && !window.CODI_VIEWER_PROFILE?.apps.includes(target)) target = 'text';
      if (target === 'analog-workbench') {
        if (!appAvailable(target)) throw Error('Analog Workbench is unavailable in this desktop.');
        host.desktop.open(target,{version:1,storage:guest?'temporary':'mirror',path:'/'+file.path,sha256:file.sha256,owner:context.owner});
        return {status:'opened'};
      }
      if (mirrorFileEditors.has(target)) {
        const available = checkpointEditors.has(target) ? appAvailable(target) : window.CODI_VIEWER_PROFILE?.apps.includes(target);
        if (!available) throw Error('The editor for this file is unavailable. Use Download to keep a copy.');
        const path = '/' + file.path;
        const mirror = await host.storage.workspaceMirrorContext();
        // A copy can have the same path and bytes as the selected temporary file.
        const audio = target === 'audio-editor';
        const selected = guest && (audio || target === 'document-editor' || target === 'spreadsheet' || target === 'image-editor' || target === 'replicad') && file.acceptedRevision;
        if (audio && guest && !selected) throw Error('Refresh Files and select the audio file again.');
        if (target === 'image-editor' && guest && !selected) throw Error('Refresh Files and select the image again.');
        if (target === 'replicad' && guest && !selected) throw Error('Refresh Files and select the project again.');
        let mirrorVersion;
        const current = async () => {
          const item = await mirror.files.stat(path).catch(() => null);
          if (audio && !guest) mirrorVersion = item?.version;
          return item?.sha256 === file.sha256 && item.status !== 'conflict' &&
            (!selected || item.acceptedRevision === selected);
        };
        let matched = await current();
        if (!matched && !guest && valid() && mirror.valid()) {
          await mirror.files.sync();
          matched = await current();
        }
        if (!valid() || !mirror.valid() || mirror.owner !== context.owner) throw new DOMException('Account view closed.', 'AbortError');
        if (!matched) throw Error('The selected file changed or has a conflict. Refresh Files and select it again.');
        host.desktop.open(target,{version:1,storage:guest ? 'temporary' : 'mirror',path,sha256:file.sha256,
          ...(selected && {acceptedRevision:selected}), ...(audio && !guest && {mirrorVersion}),owner:context.owner});
        return {status:'opened'};
      }
      host.desktop.openAccountFile(target, {path: file.path, sha256: file.sha256, ...(file.acceptedRevision && {acceptedRevision:file.acceptedRevision}), owner: context.owner},
        {matchAppOnly: file.openWith!==undefined || (kind==='files' && (isTextCraftSource(file.path) || isSavedGamePath(file.path))) || isFpgaSource(file.path) || isMcraftPackage(file.path) || appSpecificFileOpeners.has(target)});
      return {status: 'opened'};
    };
    view = mount({instanceId, sessionId, resource, files: context.files, authority, authorize,
      ...(chat && !context.files.temporary ? {manualInput:()=>input.dispatchEvent(new Event('change')),registerChatEditor(editor) {
        if(chatEditor)throw Error('This window already has a chat editor.');
        chatEditor=editor;
      }} : {}),
      ...(kind === 'files' ? {
        openChoices, resolveOpenChoices,
        audioReview: !guest && typeof host.audioReview === 'function' ? signal =>
          valid() && context.valid() && !signal?.aborted ? host.audioReview(signal) : undefined : undefined,
        createFFmpeg: typeof host.tools?.createFFmpeg === 'function' ? async () => {
          if (!valid() || !context.valid()) throw new DOMException('File view closed.', 'AbortError');
          const instance = await host.tools.createFFmpeg();
          if (!valid() || !context.valid()) {
            instance.dispose();
            throw new DOMException('File view closed.', 'AbortError');
          }
          return instance;
        } : undefined,
        askAIChat: !guest && host.askAIChat ? (path, digest) =>
          valid() && context.valid() && host.askAIChat(context.owner, '/' + path, digest) : undefined,
        onDirectoryChange(directory) {
          if (valid() && context.valid()) host.desktop.updateFilesDirectory?.(host.w, directory);
        },
        // A guest can observe changes only in this tab's workspace. Folder
        // commands still require authorization against the original context.
        openTemporaryListing: guest && host.storage.workspaceMirrorContext ? async () => {
          const mirror = await host.storage.workspaceMirrorContext();
          const check = () => {
            if (!valid() || !context.valid() || !mirror.valid() || mirror.owner !== context.owner ||
                mirror.storage !== 'temporary' || !context.files.temporary || !mirror.files.temporary) {
              throw new DOMException('Temporary workspace closed.', 'AbortError');
            }
          };
          check();
          return {
            async list(path) {
              check();
              const listing = await mirror.files.list(path);
              check();
              return listing;
            },
            subscribe(listener) { check(); return mirror.files.subscribe(listener); }
          };
        } : undefined,
        openConflictMirror: !guest && host.storage.mirrorFileContext ? async () => {
          const mirror = await host.storage.mirrorFileContext();
          if (!valid() || !context.valid() || !mirror.valid() || mirror.owner !== context.owner) {
            throw new DOMException('Files workspace closed.', 'AbortError');
          }
          return mirror.files;
        } : undefined,
        pickMoveFolder: host.storage.pickWorkspaceFile && (async signal => {
          if (!valid() || !context.valid()) throw new DOMException('Files workspace closed.', 'AbortError');
          return host.storage.pickWorkspaceFile({foldersOnly: true, signal});
        })
      } : {}),
      ...(kind === 'files' && host.refreshPanelPins ? {onRefresh() {
        if (valid() && context.valid()) return host.refreshPanelPins();
      }} : {}),
      ...(kind === 'text' ? {
        recovery: guest ? null : textRecovery(host, context, valid),
        commands: guest ? undefined : host.commands,
        pickFolder: host.storage.pickWorkspaceFile && (async signal => {
          if (!valid() || !context.valid()) throw new DOMException('Text workspace closed.', 'AbortError');
          const folder = await host.storage.pickWorkspaceFile({foldersOnly:true, signal});
          if (!valid() || !context.valid()) throw new DOMException('Text workspace closed.', 'AbortError');
          return folder;
        })
      } : {}),
      ...(kind === 'wordcraft' ? {
        recovery: guest ? null : wordcraftRecovery(host,context,valid), profileId: context.owner,
        imported: host.w.wordcraftImport || null, template: host.w.wordcraftTemplate || 'blank', recoveryAsCopy: !!host.w.wordcraftRecoveryAsCopy,
        newDocument(params={}) {if(!valid())throw new DOMException('Account view closed.','AbortError');const w=host.desktop.launch('wordcraft');w.wordcraftTemplate=params.template||'blank';return {status:'opened',instanceId:String(w.id)};},
        importDocument(input) {if(!valid())throw new DOMException('Account view closed.','AbortError');const w=host.desktop.launch('wordcraft',input.name+' — WordCraft');w.wordcraftImport=Object.freeze({...input});return {status:'opened',instanceId:String(w.id)};},
        closeView: () => host.desktop.requestWindowClose(host.w)
      } : {}),
      ...(kind === 'pdfcraft' ? {
        recovery: guest ? null : pdfcraftRecovery(host,context,valid), profileId: context.owner,
        imported: host.w.pdfcraftImport || null, recoveryAsCopy: !!host.w.pdfcraftRecoveryAsCopy,
        newDocument() {if(!valid())throw new DOMException('Account view closed.','AbortError');const w=host.desktop.launch('pdfcraft');return {status:'opened',instanceId:String(w.id)};},
        importDocument(input) {if(!valid())throw new DOMException('Account view closed.','AbortError');const w=host.desktop.launch('pdfcraft',input.name+' — PdfCraft');w.pdfcraftImport=Object.freeze({...input});return {status:'opened',instanceId:String(w.id)};},
        closeView: () => host.desktop.requestWindowClose(host.w)
      } : {}),
      ...(officeRecovery ? {
        recovery: guest ? null : officeRecovery.journal(host,context,valid), profileId:context.owner,
        imported:host.w[kind+'Import']||null, recoveryAsCopy:!!host.w[kind+'RecoveryAsCopy'],
        template:host.w[kind+'Template']||(kind==='deckcraft'?{}:'blank'),
        newDocument(params={}) {
          if(!valid())throw new DOMException('Account view closed.','AbortError');
          const w=host.desktop.launch(kind);if(!w)throw Error('This application is unavailable.');
          // DeckCraft's native New parameters include theme/template settings;
          // pass the whole bounded native request, not a string-only template.
          w[kind+'Template']=structuredClone(kind==='deckcraft'?params:params.template||'blank');
          return launched(w);
        },
        importDocument(input) {
          if(!valid())throw new DOMException('Account view closed.','AbortError');
          const w=host.desktop.launch(kind,input.name+' — '+officeRecovery.name);if(!w)throw Error('This application is unavailable.');
          w[kind+'Import']=Object.freeze({...input});return launched(w);
        },
        closeView:()=>host.desktop.requestWindowClose(host.w)
      }:{}),
      signal: host.signal, openFile, activateFile: kind === 'files' ? activateBeforeRead : activateFile,
      displayName: session.public.name,
      ...(['wordcraft','pdfcraft','gridcraft','deckcraft'].includes(kind) ? {url: new URL(kind+'/index.html', document.baseURI).href} : {})});
    if (!view || typeof view.dispose !== 'function' || !(view.element instanceof HTMLElement)) throw Error('Invalid account app view.');
    if (kind === 'text' && !guest && view.reviewVersion) {
      host.desktop.registerTextReview?.(host.w, file => {
        if (!valid() || !context.valid() || context.owner !== host.w.ownerSub) {
          throw new DOMException('Text review expired.', 'AbortError');
        }
        return view.reviewVersion(file, authority);
      }, host.signal);
    }
    if (kind === 'files' && !guest) {
      element.addEventListener('webos-account-folder-changed', event => {
        if (valid() && context.valid() && event.detail?.owner === context.owner) {
          view?.accountFolderChanged?.(event.detail.directory);
        }
      }, {signal:host.signal});
    }
    const notifyFolder = path => {
      if (guest || !valid() || !context.valid()) return;
      // A confirmed save or copy can bypass the device mirror. Send
      // only the parent directory to current Files views. Each view
      // authorizes its own listing against its original session.
      const folder = path.split('/').slice(0, -1).join('/');
      for (const other of host.desktop.windows) {
        if (other.app !== 'files' || (other.ownerSub && other.ownerSub !== context.owner)) continue;
        const node = host.desktop.root?.querySelector('[data-window="' + other.id + '"]');
        node?.appView?.element?.dispatchEvent(new CustomEvent('webos-account-folder-changed', {
          detail:{directory:folder, owner:context.owner}
        }));
      }
    };
    // The app owns the transient import until parsing succeeds or Retry needs
    // it. Layout/window metadata must not retain another full base64 payload.
    if(kind==='wordcraft')delete host.w.wordcraftImport;
    if(kind==='pdfcraft')delete host.w.pdfcraftImport;
    if(officeRecovery)delete host.w[kind+'Import'];
    if (['text','wordcraft','pdfcraft','gridcraft','deckcraft'].includes(kind)) {
      let lastPath = resource?.path ?? null, lastRevision = resource?.sha256 ?? null, lastAccepted = resource?.acceptedRevision;
      const synchronize = binding => {
        if (delegated) {
          const key = JSON.stringify([binding.loaded, binding.documentId, binding.path]);
          if (key !== bindingKey) { bindingKey = key; bindingId = crypto.randomUUID(); }
        }
        if (!valid() || !binding.loaded) return;
        if(kind==='wordcraft'&&binding.path!==null)delete host.w.wordcraftRecoveryAsCopy;
        if(kind==='pdfcraft'&&binding.path!==null)delete host.w.pdfcraftRecoveryAsCopy;
        if(officeRecovery&&binding.path!==null)delete host.w[kind+'RecoveryAsCopy'];
        const acceptedRevision = tracksFileRevision ? binding.acceptedRevision : undefined;
        host.desktop.updateAccountFileBinding(host.w, {owner: context.owner, path: binding.path, sha256: binding.revision,
          ...(acceptedRevision && {acceptedRevision})});
        const changed = binding.path !== lastPath || binding.revision !== lastRevision || acceptedRevision !== lastAccepted;
        lastAccepted = acceptedRevision;
        lastPath = binding.path;
        lastRevision = binding.revision;
        if (!changed || guest || !binding.path || !binding.revision || !valid() || !context.valid()) return;
        notifyFolder(binding.path);
      };
      offBinding = view.fileBinding.subscribe(synchronize); synchronize(view.fileBinding.snapshot());
    }
    if (view.lifecycle) { offLifecycle = view.lifecycle.subscribe(() => { for (const listener of [...listeners]) listener(); }); for (const listener of [...listeners]) listener(); }
    view.element.style.flex = '1'; view.element.style.minHeight = '0';
    element.style.display = 'flex'; element.style.flexDirection = 'column';
    element.replaceChildren(view.element);
    if (delegated) offAgentView = host.registerAgentView({
      windowId:host.w.id, name:officeRecovery.name, signal:host.signal, instanceId, sessionId, accountId:context.owner,
      commands, bindingId:() => bindingId,
      async snapshot() {
        if (!valid()) return null;
        const state = await view.inspect();
        return valid() && state.phase === 'ready' ? {...state, bindingId} : null;
      },
      async execute(request, check) {
        if (kind === 'gridcraft' && request.command === 'cell.set') {
          const state = await view.inspect();
          if (!state.documents.find(doc => doc.id === request.documentId)?.autosaveEligible) {
            throw Error('Finish the active GridCraft edit or operation first.');
          }
        }
        check();
        const candidate = Object.freeze({});
        invocations.set(candidate, {request, check});
        try { return await view.execute(request, candidate); }
        finally { invocations.delete(candidate); }
      }
    });
    await view.ready;
    if (!valid()) throw new DOMException('Account view closed.', 'AbortError');
    if(chatEditor && context.valid()){
      try{offChat=bindCraftChat({editor:chatEditor,view,host,context,valid,invocations,input,notifyFolder});}
      catch{console.warn('Chat controls are unavailable for this window.');}
    }
  })();
  ready.catch(error => { if (mounted() && !view?.retry) element.textContent = 'Could not open this app: ' + error.message; });
  return {
    element, ready,
    focus() {
      if (!valid()) return false;
      if (view?.focus?.()) return true;
      // Never steal focus if the user selects a different window while loading.
      void ready.then(() => { if (valid() && host.desktop.active === host.w.id && host.desktop.current === host.w.workspace) view?.focus?.(); }).catch(() => {});
      return false;
    },
    ...(['text','wordcraft','pdfcraft','gridcraft','deckcraft'].includes(kind) ? {lifecycle: Object.freeze({
      snapshot: () => view?.lifecycle.snapshot() ?? {revision: 0, dirty: false, pending: true},
      subscribe(listener) { listeners.add(listener); return () => listeners.delete(listener); },
      async quiesce(options) { if (!view) await ready; return view.lifecycle.quiesce(options); },
      async commitClose() { return view?.lifecycle.commitClose(); }
    })} : {}),
    inspect: async () => { if (!view) await ready; return view.inspect?.(); },
    execute: async (request, candidate) => { if (!view) await ready; return view.execute(request, candidate); },
    async requestClose() { if (!view) return true; return typeof view.requestClose === 'function' ? await view.requestClose() : true; },
    dispose() { if (disposed) return; disposed = true; offChat?.(); offAgentView?.(); offLifecycle?.(); offBinding?.(); listeners.clear(); view?.dispose(); element.remove(); }
  };
}
