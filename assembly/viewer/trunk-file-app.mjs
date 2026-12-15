// WebOS bridge for the frame-based manuscript editor and audio workstation.
export function mountWorkspaceEditor(host, config, moduleUrl) {
  const {id, name, extension, prefix, title} = config;
  const doc = host.document ?? document;
  const element = doc.createElement('div');
  element.className = 'window-content ' + id;
  Object.assign(element.style, {display:'flex',flexDirection:'column'});
  const tools = doc.createElement('div');
  const status = doc.createElement('span');
  status.setAttribute('role','status');
  const frame = doc.createElement('iframe');
  frame.title = title;
  frame.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-downloads');
  Object.assign(frame.style, {border:'0',display:'block',width:'100%',flex:'1',minHeight:'0'});
  const session = host.session();
  const owner = host.storage.workspaceOwner();
  const source = host.w.launchContext;
  const origin = doc.location.origin;
  let files, path, version, initial, dirty = false, busy = false, readyForWrites = !source;
  let pending = Promise.resolve();
  let stopped = false;
  let failedCopy;
  let unregisterWriter;
  const manuscript = id === 'lovecraft';
  if (manuscript) {
    Object.assign(tools.style, {display:'flex', alignItems:'center', flexWrap:'wrap', gap:'8px', padding:'4px 8px'});
    Object.assign(status.style, {flex:'1 1 220px', minWidth:'0', overflowWrap:'anywhere'});
    if (!source) status.textContent = 'Choose Export backup in the library to save a copy in Files.';
  }

  async function pauseWriter() {
    check();
    const wasInert = element.inert;
    element.inert = true;
    const resume = () => { element.inert = wasInert; };
    try {
      await pending;
      check();
      if (failedCopy || dirty) throw Error('Save your manuscript in LoveCraft before transferring your files.');
      return resume;
    } catch (error) {
      resume();
      throw error;
    }
  }

  function check() {
    if (stopped || host.signal.aborted || host.session() !== session || host.storage.workspaceOwner() !== owner || !files?.valid())
      throw new DOMException('The WebOS workspace changed.', 'AbortError');
  }
  function report(error) {
    if (!stopped && !host.signal.aborted) status.textContent = error?.message ?? String(error);
  }
  function button(label, action) {
    const b = doc.createElement('button');
    b.type = 'button';
    if (manuscript) b.style.minHeight = '44px';
    b.textContent = label;
    b.onclick = () => void Promise.resolve().then(action).catch(report);
    tools.append(b);
    return b;
  }
  function bind(target, hash) {
    host.desktop.updateAccountFileBinding(host.w, {owner,path:target,sha256:hash});
    path = target;
    version = hash;
  }
  const open = button('Open from Files', async () => {
    check();
    const selected = await host.storage.pickWorkspaceFile({extensions:[extension],signal:host.signal});
    if (!selected) return;
    check();
    const target = selected.replace(/^\//,'');
    const latest = await files.files.version(target);
    check();
    host.desktop.openAccountFile(id, {owner,path:target,sha256:latest.sha256}, {matchAppOnly:true});
  });
  const save = id === 'freedawm' ? button('Save to Files', () => {
    check();
    if (typeof frame.contentWindow?.wasmBindings?.saveWorkspaceSession !== 'function') throw Error('The editor is still opening.');
    frame.contentWindow.wasmBindings.saveWorkspaceSession();
  }) : null;
  const download = button('Download unsaved copy', () => {
    check();
    if (!failedCopy) return;
    const url = URL.createObjectURL(failedCopy.body);
    const a = doc.createElement('a');
    a.href = url;
    a.download = failedCopy.name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  });
  download.hidden = true;
  function dismissRecovery() {
    failedCopy = undefined;
    download.hidden = true;
  }
  function controls() {
    open.disabled = !files || busy;
    if (save) save.disabled = !files || busy || !readyForWrites;
  }
  tools.append(status);
  element.append(tools,frame);
  controls();

  async function choose(filename) {
    const folder = await host.storage.pickWorkspaceFile({foldersOnly:true,signal:host.signal});
    if (!folder) return;
    check();
    const base = await host.ui.prompt('File name', {title:'Save '+name+' file',value:filename,confirmLabel:'Save',signal:host.signal});
    if (base === null) return;
    check();
    const clean = base.trim();
    if (!clean || clean === '.' || clean === '..' || /[\/\\\x00-\x1f]/.test(clean)) throw Error('Choose a file name without a folder.');
    const leaf = clean.toLowerCase().endsWith(extension) ? clean : clean + extension;
    return [folder.replace(/^\/+|\/+$/g,''), leaf].filter(Boolean).join('/');
  }
  async function write(packet, copy) {
    check();
    if (!readyForWrites) throw Error('The selected file could not be opened.');
    if (!(packet.bytes instanceof ArrayBuffer) || packet.bytes.byteLength === 0 || packet.bytes.byteLength > 128*1024*1024)
      throw Error('The file is empty or exceeds the WebOS file size limit.');
    const filename = String(packet.name ?? '').split(/[\\/]/).pop();
    if (!filename?.toLowerCase().endsWith(extension)) throw Error('Unexpected document type.');
    const body = new Blob([packet.bytes]);
    dirty = true;
    try {
      const target = copy || !path ? await choose(filename) : path;
      check();
      if (!target) throw Error('Save canceled. Your work is still open.');
      // A backup of a browser library is an independent file. The native
      // library keeps its own autosave until the person reopens that backup.
      const savingBound = !copy || Boolean(source && target === path);
      const expected = target === path ? version : null;
      status.textContent = 'Saving '+target+'…';
      const receipt = await files.files.write(target, body, expected, {signal:host.signal});
      check();
      if (savingBound) bind(target, receipt.sha256);
      if (packet.id && id === 'lovecraft') frame.contentWindow.postMessage({type:prefix+':saved',id:packet.id},origin);
      if (packet.id && id === 'freedawm') frame.contentWindow.wasmBindings.confirmWorkspaceSave(packet.id);
      if (copy) dirty = false;
      dismissRecovery();
      status.textContent = 'Saved '+target;
    } catch (error) {
      failedCopy = {name:filename,body};
      download.hidden = false;
      throw error;
    }
  }
  function receive(event) {
    if (event.source !== frame.contentWindow || event.origin !== origin || stopped || host.signal.aborted) return;
    const msg = event.data;
    if (!msg || typeof msg.type !== 'string' || !msg.type.startsWith(prefix+':')) return;
    try { check(); } catch { return; }
    const action = msg.type.slice(prefix.length+1);
    if (action === 'ready' && initial && id === 'lovecraft') {
      frame.contentWindow.postMessage({type:prefix+':open',name:path.split('/').pop(),bytes:initial},origin,[initial]);
      initial = undefined;
      // LoveCraft sends failures and dirty state, but no opened acknowledgement.
      status.textContent = path+' · Ctrl+S to save changes';
      readyForWrites = true;
    } else if (action === 'opened') {
      readyForWrites = true;
      status.textContent = 'Opened '+path;
    } else if (action === 'dirty') {
      dirty = Boolean(msg.dirty) || Boolean(failedCopy);
      if (manuscript && dirty && path && !busy && !failedCopy && readyForWrites)
        status.textContent = 'Unsaved changes in '+path+' · Ctrl+S to save';
    } else if (action === 'failed') {
      if (!msg.id) readyForWrites = false;
      report(msg.error ?? 'The editor could not open the file.');
    } else if (action === 'save' || action === 'save-as') {
      busy = true;
      controls();
      const operation = pending.then(() => write(msg, action === 'save-as' || msg.saveAs === true));
      pending = operation.catch(report);
      const current = pending;
      void current.then(() => {
        if (current === pending) {busy=false; controls();}
      });
    }
    controls();
  }
  doc.defaultView.addEventListener('message',receive,{signal:host.signal});
  const ready = (async () => {
    files = await host.storage.workspaceFileContext();
    check();
    const url = new URL('./native/index.html',moduleUrl);
    // Rust's browser options accept bare flags.
    url.search = id === 'freedawm' ? (source ? '?webgl&webos-file&empty' : '?webgl&webos') : (source ? '?host=parent&webos' : '?webos');
    if (source) {
      if (source.storage !== 'account' || source.owner !== owner || typeof source.path !== 'string' || !source.path.toLowerCase().endsWith(extension)) throw Error('Choose a document from your Files.');
      const item = await files.files.read(source.path, {signal:host.signal});
      check();
      if (item.sha256 !== source.sha256) throw Error('This file changed. Open the current version from Files.');
      initial = item.data instanceof Blob ? await item.data.arrayBuffer() : new Uint8Array(item.data).slice().buffer;
      check();
      bind(source.path,item.sha256);
      status.textContent = 'Opening '+path;
    }
    frame.addEventListener('load', () => {
      if (id !== 'freedawm' || !source || !initial) return;
      const window = frame.contentWindow;
      const deliver = () => {
        try {
          check();
          if (!initial) return;
          window.wasmBindings.openWorkspaceSession(path.split('/').pop(),new Uint8Array(initial));
          initial = undefined;
        } catch (e) { report(e); }
      };
      if (window.wasmBindings) deliver();
      else window.addEventListener('TrunkApplicationStarted',deliver,{once:true,signal:host.signal});
    },{signal:host.signal});
    if (manuscript) unregisterWriter = files.registerFileWriter?.(pauseWriter);
    frame.src = url.href;
    controls();
  })().catch(error => { report(error); throw error; });
  return {
    element, ready, focus:() => frame.focus(),
    async requestClose() {
      await pending;
      if (!dirty) return true;
      return host.ui.confirm('Close '+name+' with unsaved changes?', {confirmLabel:'Close',signal:host.signal});
    },
    dispose() { stopped = true; unregisterWriter?.(); frame.remove(); },
  };
}
