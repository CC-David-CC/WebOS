// Loaded before the embedded editor. Each account owns its vault and each guest
// uses memory owned by its current Desktop session. Only the current editor window can recover its autosave.
(() => {
  const {owner, guest, document:windowId} = JSON.parse(window.name);
  if (window === window.parent || typeof owner !== 'string' || !owner || !windowId) {
    throw new Error('Launch this editor from the WebOS Desktop.');
  }
  const namespace = 'webos/' + [document.documentElement.dataset.editor, owner]
    .map(encodeURIComponent).join('/') + '/';
  function prefix(key) {
    const perWindow = /autosave|^pdraft:file$/i.test(key);
    return namespace + (perWindow ? 'windows/' + encodeURIComponent(windowId) + '/' : 'vault/') + key;
  }
  function memory(map) {
    return {
      keys:() => Array.from(map.keys()),
      getItem:key => map.get(key) ?? null,
      setItem:(key,value) => map.set(key,String(value)),
      removeItem:key => map.delete(key),
    };
  }
  function scoped(storage, inMemory = false) {
    function keys() {
      return (inMemory ? storage.keys() : Object.keys(storage)).flatMap(key => {
        if (!key.startsWith(namespace)) return [];
        const name = key.slice(key.indexOf('/', namespace.length) + 1);
        const candidate = name.startsWith(encodeURIComponent(windowId) + '/')
          ? name.slice(name.indexOf('/') + 1) : name;
        return key === prefix(candidate) ? [candidate] : [];
      });
    }
    return {
      get length() { return keys().length; },
      key: index => keys()[index] ?? null,
      getItem: key => storage.getItem(prefix(key)),
      setItem: (key, value) => storage.setItem(prefix(key), value),
      removeItem: key => storage.removeItem(prefix(key)),
      clear() { keys().forEach(key => storage.removeItem(prefix(key))); },
    };
  }
  const temporary = guest ? window.frameElement.webosGuestStorage : null;
  const local = guest ? memory(temporary.local) : window.localStorage;
  const session = guest ? memory(temporary.session) : window.sessionStorage;
  const databases = window.indexedDB;
  Object.defineProperties(window, {
    localStorage:{value:scoped(local,guest)},
    sessionStorage:{value:scoped(session,guest)},
    indexedDB:{value:guest ? undefined : {
      open:(name, ...args) => databases.open(prefix(name), ...args),
      deleteDatabase:name => databases.deleteDatabase(prefix(name)),
      cmp:databases.cmp.bind(databases),
    }},
  });
})();

// JSON projects use the same Files acknowledgement protocol as binary editors.
// Each app prepares and validates its own model before replacing the open one.
window.mountJsonProject = function ({app, version, prepare}) {
  let current, identity, session, revision = 0, saved = 0;
  function dirty() {
    return revision !== saved || current?.hasPendingEdits?.() === true;
  }
  async function open(bytes) {
    let payload = null;
    if (bytes) {
      try {
        payload = JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(bytes));
        if (payload?.app !== app || payload.version !== version) throw Error();
      } catch { throw Error('Invalid ' + app + ' project.'); }
    }
    const id = payload?.projectId ?? crypto.randomUUID();
    if (typeof id !== 'string' || !id) throw Error('Invalid project identifier.');
    const next = await prepare(payload, session);
    const changed = () => { if (current === next) revision++; };
    current?.dispose?.();
    current = next;
    identity = id;
    revision++;
    saved = revision;
    // A cancelled form is not an edit to the stored model. Keep its close
    // guard independent from accepted revisions while the form is open.
    if (typeof next.hasPendingEdits === 'function') next.activate(changed, {tracksPendingEdits:true});
    else next.activate(changed);
  }
  window.webosProject = {
    workspace_ready: () => true,
    async startSession(value) { session = value; await open(null); },
    async new_project() { await open(null); },
    async import_project(bytes) { await open(bytes); revision++; },
    async open_project(name, bytes) { await open(bytes); return true; },
    async open_record(record) { return await current?.openRecord?.(record) ?? false; },
    project_identity: () => identity,
    project_dirty: dirty,
    async project_snapshot() {
      const stamp = revision, projectId = identity;
      const data = await current.snapshot();
      return {revision:String(stamp), bytes:new TextEncoder().encode(JSON.stringify({...data, app, version, projectId}))};
    },
    project_saved(value) { saved = Number(value); return !dirty(); },
    take_file_request: () => null,
  };
};

// App models supply their own list of live attachment references. Named blobs
// travel in the project file and never enter a separate browser-wide vault.
window.projectAttachments = {
  async pack(refs, read) {
    const files=Object.create(null);
    for (const ref of refs) {
      if(Object.hasOwn(files,ref.path)) continue;
      const blob=await read(ref.path);
      if(!blob || blob.size!==ref.size) throw Error('Missing project attachment.');
      const bytes=new Uint8Array(await blob.arrayBuffer());
      let binary='';
      for(let i=0;i<bytes.length;i+=8192) binary+=String.fromCharCode(...bytes.subarray(i,i+8192));
      files[ref.path]=btoa(binary);
    }
    return files;
  },
  unpack(refs,files={}) {
    const blobs=new Map();
    for (const ref of refs) {
      if(typeof ref?.path!=='string' || !ref.path || !Object.hasOwn(files,ref.path) ||
          typeof files[ref.path]!=='string' || !Number.isSafeInteger(ref.size) || ref.size<0) {
        throw Error('Invalid project attachment reference.');
      }
      const encoded=files[ref.path],binary=atob(encoded);
      if(btoa(binary)!==encoded || binary.length!==ref.size) throw Error('Invalid project attachment bytes.');
      blobs.set(ref.path,new Blob([Uint8Array.from(binary,c=>c.charCodeAt(0))],{type:ref.type||''}));
    }
    if(blobs.size!==Object.keys(files).length) throw Error('Invalid unreferenced attachment.');
    return blobs;
  },
};

// Native editors with module-level stores get a fresh browsing context for
// each candidate file. A rejected import leaves the displayed frame alive.
window.mountFramedJsonProject = function({app,version,url}){
  function memoryStorage(){
    const items=new Map();
    return {get length(){return items.size;},key:i=>[...items.keys()][i]??null,
      getItem:k=>items.get(String(k))??null,setItem:(k,v)=>items.set(String(k),String(v)),
      removeItem:k=>items.delete(String(k)),clear:()=>items.clear()};
  }
  window.mountJsonProject({app,version,async prepare(doc,identity){
    const frame=document.createElement('iframe');
    frame.hidden=true;frame.title=app+' workspace';frame.dataset.nativeProject='';
    let initializedWindow;
    frame.initializeProjectStorage=child=>{
      if(child!==frame.contentWindow)throw Error('Invalid native frame.');
      Object.defineProperties(child,{localStorage:{value:memoryStorage()},sessionStorage:{value:memoryStorage()},indexedDB:{value:undefined}});
      initializedWindow=child;
    };
    const ready=new Promise((resolve,reject)=>{frame.onload=resolve;frame.onerror=()=>reject(Error('Could not load '+app));});
    frame.src=url;document.body.append(frame);
    try{
      await ready;
      if (initializedWindow !== frame.contentWindow) throw Error('Native project storage did not initialize.');
      const native=await frame.contentWindow.prepareWebOSProject(doc,identity,window.projectAttachments);
      return {activate(change){frame.hidden=false;native.activate(change);},
        snapshot:()=>native.snapshot(),dispose(){native.dispose?.();frame.remove();}};
    }catch(error){frame.remove();throw error;}
  }});
};
