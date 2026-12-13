const digest = /^[a-f0-9]{64}$/;
const projectId = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/;
const guestEditorStorage = new WeakMap();

function create(tag, properties) {
  return Object.assign(document.createElement(tag), properties);
}

export function browserProjectIdentity(session) {
  return Object.freeze({kind:session.kind, displayName:session.name, owner:session.sub});
}

export function suggestedProjectName(path, name, extension, saveExtensions, copy) {
  const suggested = path?.split('/').at(-1);
  const suffix = suggested && saveExtensions.find(ext => suggested.toLowerCase().endsWith(ext));
  const stem = suffix ? suggested.slice(0, -suffix.length) : suggested?.replace(/\.[^.]+$/, '') ?? name;
  return stem + (copy ? ' copy' : '') + (suffix ? suggested.slice(-suffix.length) : extension);
}

export function createAppProjectStore({resource, name, maxBytes}) {
  function confirm(record, expectedId = record?.id) {
    if (typeof expectedId !== 'string' || !projectId.test(expectedId) || record?.id !== expectedId ||
        typeof record.title !== 'string' || !record.title || typeof record.acceptedRevision !== 'string' ||
        !record.acceptedRevision.startsWith(expectedId + '.') ||
        !/^[1-9][0-9]{0,18}$/.test(record.acceptedRevision.slice(expectedId.length + 1)) ||
        typeof record.sha256 !== 'string' || !digest.test(record.sha256) ||
        !Number.isSafeInteger(record.bytes) || record.bytes <= 0 || record.bytes > maxBytes) {
      throw Error(name + ' could not confirm this project revision.');
    }
    const {id, title, acceptedRevision, sha256, bytes} = record;
    return {id, title, acceptedRevision, sha256, bytes};
  }

  const command = (files, operation, fields) => files.request(operation, {resource, ...fields});
  return {
    async list(files, after) {
      const {projects, next} = await command(files, 'project-list', {after});
      if (!Array.isArray(projects) || projects.length > 64 ||
          (next !== null && (typeof next !== 'string' || !projectId.test(next) ||
            next === after || next !== projects.at(-1)?.id))) {
        throw Error(name + ' could not verify the project list.');
      }
      return {projects:projects.map(record => confirm(record)), next};
    },
    async open(files, project, expectedRevision) {
      const result = await command(files, 'project-open', {project, expectedRevision});
      const receipt = confirm(result, project);
      if ((expectedRevision && receipt.acceptedRevision !== expectedRevision) ||
          typeof result.data !== 'string' || result.data.length !== 4 * Math.ceil(receipt.bytes / 3)) {
        throw Error(name + ' received a different project revision.');
      }
      const data = Uint8Array.from(atob(result.data), char => char.charCodeAt(0));
      const hash = new Uint8Array(await crypto.subtle.digest('SHA-256', data));
      const sha256 = Array.from(hash, byte => byte.toString(16).padStart(2, '0')).join('');
      if (data.length !== receipt.bytes || sha256 !== receipt.sha256) {
        throw Error(name + ' project bytes did not match the saved revision.');
      }
      return {...receipt, data};
    },
    async save(files, {id:project, title, expectedRevision, data}) {
      const bytes = new Uint8Array(data.buffer, data.byteOffset, data.byteLength);
      if (bytes.length === 0 || bytes.length > maxBytes) throw Error('Invalid ' + name + ' project size.');
      let raw = '';
      for (let index = 0; index < bytes.length; index += 8192) {
        raw += String.fromCharCode(...bytes.subarray(index, index + 8192));
      }
      try {
        return confirm(await command(files, 'project-save', {
          project, title, expectedRevision, data:btoa(raw),
        }), project);
      } catch (error) {
        if (error?.status == null || error.status >= 500) {
          throw Error(name + ' could not confirm the save. Your edits are still open.', {cause:error});
        }
        throw error;
      }
    },
  };
}

export function mountBinaryStudio(host, {name, extension, openExtensions, imports, projectImportLabel = 'Import', mime = 'application/octet-stream', openInNewWindow, multipleProjects = false, fileExport, sourceArchive, savedProjectCommand, projectStore, branchApp, managedRecord, showProjectReference = false, scopedStorage = false, browserSession = false, nativeURL = "./native/index.html?webos", saveExtensions = [extension]}) {
  const session = host.session();
  const owner = host.storage.workspaceOwner();
  const appProjects = session.public.kind === 'registered' ? projectStore : null;
  const controller = new AbortController();
  const {signal} = controller;
  const element = create('section', {className:'window-content binary-studio'});
  const styles = create('link', {rel:'stylesheet', href:new URL('./workspace.css', import.meta.url).href});
  const tools = create('div', {className:'binary-studio-tools'});
  const view = create('iframe', {
    className:'binary-studio-native', title:name,
    src:new URL(nativeURL, import.meta.url).href,
  });
  if (scopedStorage) {
    if (session.public.kind === 'anonymous') {
      if (!guestEditorStorage.has(session)) {
        guestEditorStorage.set(session, {local:new Map(), session:new Map()});
      }
      Object.defineProperty(view, 'webosGuestStorage', {value:guestEditorStorage.get(session)});
    }
    view.name = JSON.stringify({
      owner, guest:session.public.kind === 'anonymous', document:String(host.w.id),
    });
  }
  const status = create('p', {className:'binary-studio-status', textContent:'Starting ' + name + '…'});
  status.setAttribute('role', 'status');
  element.append(styles, tools, view, status);
  const buttons = [];
  let bridge, context, binding, pending, unregister, poll, project;
  let pendingExport, createAttempt, importReview, closingOperation;
  const exportSpec = fileExport ?? {
    label:'Save WAV', title:'Save WAV export', extension:'.wav', mime:'audio/wav',
    take:'take_audio_export',
  };
  const projectBindings = multipleProjects ? new Map() : null;
  let initialized = false;
  let paused = false;

  function check() {
    if (signal.aborted || session !== host.session() || owner !== host.storage.workspaceOwner() ||
        (context && !context.valid())) throw new DOMException('This Files session ended.', 'AbortError');
    if (paused) throw Error('Files are being transferred.');
  }

  function controls() {
    const blocked = !initialized || Boolean(pending) || paused;
    for (const button of buttons) button.disabled = blocked;
    view.inert = blocked;
  }

  function notify(message) {
    status.textContent = message;
    bridge?.workspace_status?.(message);
  }

  function invoke(action) {
    if (!initialized || pending || paused || signal.aborted) return;
    pending = Promise.resolve().then(action);
    controls();
    pending.catch(error => {
      if (signal.aborted || error?.name === 'AbortError') return;
      notify(error?.status === 409
        ? 'The project changed in Files. Use Save as to keep your edits.'
        : error?.message || String(error));
    }).finally(() => {
      bridge?.cancel_file_request?.();
      pending = null;
      controls();
    });
  }

  for (const [label, action] of [
    ...(appProjects ? [
      ['New', newProject],
      ['Open', openProject],
      [projectImportLabel, importProject],
      ['Open from My files', open],
    ] : [
      ['Open', open],
    ]),
    ...(imports ? [['Import', importFile]] : []),
    ['Save', () => save(false, false)],
    ['Save as', () => save(true, false)],
    ...(appProjects ? [['Download', downloadProject]] : []),
    ...(appProjects && showProjectReference ? [['Copy project reference', copyProjectReference]] : []),
  ]) {
    const button = create('button', {type:'button', textContent:label, disabled:true});
    button.addEventListener('click', () => invoke(action), {signal});
    buttons.push(button);
    tools.append(button);
  }
  const exportButton = create('button', {type:'button', textContent:exportSpec.label, hidden:!exportSpec.direct});
  exportButton.addEventListener('click', () => invoke(saveExport), {signal});
  buttons.push(exportButton);
  tools.append(exportButton);
  if (sourceArchive) tools.append(create('a', {textContent:'Source',download:'',href:new URL(sourceArchive,import.meta.url).href}));
  controls();

  function workspacePath(value, allowed) {
    const path = String(value).replace(/^\//, '');
    if (!allowed.some(suffix => path.toLowerCase().endsWith(suffix)) ||
        path.split('/').some(part => !part || part === '.' || part === '..' || /[\\\x00-\x1f]/.test(part))) {
      throw Error('Choose a supported file in your workspace.');
    }
    return path;
  }

  function bind(path, sha256, acceptedRevision = null) {
    if (path !== null && !digest.test(sha256)) throw Error('Files did not confirm the project revision.');
    setBinding(path === null ? null : {path, sha256, acceptedRevision});
  }

  function setBinding(value) {
    binding = value;
    createAttempt = null;
    if (projectBindings) {
      if (binding) projectBindings.set(project, binding);
      else projectBindings.delete(project);
    }
    const file = binding?.path ? binding : null;
    host.desktop.updateAccountFileBinding(host.w, {
      owner, path:file?.path ?? null, sha256:file?.sha256 ?? null,
      acceptedRevision:file?.acceptedRevision ?? null,
      ...(binding?.id ? {catalogTitle:binding.title} : {}),
    });
  }

  function currentProject() {
    const next = bridge.project_identity();
    if (next !== project) {
      project = next;
      const restored = projectBindings?.get(project);
      if (binding || restored || createAttempt) setBinding(restored ?? null);
    }
    return next;
  }

  async function copyProjectReference() {
    check();
    currentProject();
    if (!binding?.acceptedRevision) throw Error('Save the project to copy its accepted revision.');
    const revision = binding.acceptedRevision;
    const reminder = bridge.project_dirty() ? ' · Save to include your current edits.' : '';
    notify('Accepted revision '+revision+reminder);
    await navigator.clipboard?.writeText(revision).catch(() => {});
  }

  if (appProjects && showProjectReference) {
    view.savedProjectReference = () => initialized && !pending && !paused && !signal.aborted &&
      bridge.project_identity() === project && !bridge.project_dirty() ? binding?.acceptedRevision ?? null : null;
  }

  function acceptDiscard(all = false) {
    const dirty = all && bridge?.workspace_dirty ? bridge.workspace_dirty() : bridge?.project_dirty();
    return !dirty ||
      host.ui.confirm('Discard unsaved changes to this project?', {confirmLabel:'Discard', signal});
  }

  async function read(path) {
    check();
    const file = await context.files.read(path, {signal});
    check();
    if (!digest.test(file.sha256)) throw Error('Files did not confirm the project revision.');
    return file;
  }

  function focusEditor() {
    const canvas = view.contentDocument?.querySelector('body > canvas[tabindex], main > canvas[tabindex]');
    (canvas || view).focus({preventScroll:true});
  }

  async function load(path, expected = null, acceptedRevision = null) {
    const file = await read(path);
    if ((expected && file.sha256 !== expected) || (acceptedRevision && file.acceptedRevision !== acceptedRevision)) throw Error('The project changed in Files. Open its current revision.');
    const fileName = path.split('/').at(-1);
    const bytes = new Uint8Array(file.data);
    if (bridge.would_replace_dirty?.(fileName, bytes) &&
        !await host.ui.confirm('Replace the edited manuscript with the copy in Files?', {confirmLabel:'Replace', signal})) return;
    if (!(await bridge.open_project(fileName, bytes))) {
      throw Error(name + ' could not open this project.');
    }
    check();
    project = bridge.project_identity();
    bind(path, file.sha256, file.acceptedRevision);
    notify('Opened ' + fileName);
    focusEditor();
  }

  async function open() {
    check();
    if (!multipleProjects && !(await acceptDiscard())) return;
    const picked = await host.storage.pickWorkspaceFile({extensions:openExtensions, signal});
    if (!picked) return;
    const path = workspacePath(picked, openExtensions);
    check();
    if (openInNewWindow && (currentProject() || bridge.workspace_dirty?.())) {
      // Native IFC loading can fail after parsing geometry. Keep the edited
      // document mounted until a separate window has opened the other file.
      const {sha256, acceptedRevision} = await context.files.version(path, {signal});
      check();
      host.desktop.openAccountFile(openInNewWindow, {owner, path, sha256, acceptedRevision}, {matchAppOnly:true});
      return;
    }
    await load(path);
  }

  async function newProject() {
    check();
    if (!await acceptDiscard()) return;
    check();
    await bridge.new_project();
    check();
    project = bridge.project_identity();
    setBinding(null);
    notify('New ' + name + ' project');
    focusEditor();
  }

  async function pickProject() {
    let page = await appProjects.list(context.files, null);
    check();
    const dialog = create('dialog', {className:'binary-studio-project-picker', ariaLabel:'Open ' + name + ' project'});
    const heading = create('h2', {textContent:'Open ' + name + ' project'});
    const entries = create('div', {className:'binary-studio-project-list'});
    const feedback = create('p', {role:'status'});
    const more = create('button', {type:'button', textContent:'Load more'});
    const cancel = create('button', {type:'button', textContent:'Cancel'});
    dialog.append(heading, entries, feedback, more, cancel);
    element.append(dialog);
    let picked;
    const closed = new Promise(resolve => dialog.addEventListener('close', resolve, {once:true}));
    const close = () => dialog.close();
    const append = () => {
      for (const entry of page.projects) {
        const option = create('button', {type:'button', textContent:entry.title});
        option.addEventListener('click', () => { picked = entry; close(); });
        entries.append(option);
      }
      more.hidden = page.next === null;
      feedback.textContent = entries.childElementCount ? '' : 'No saved projects yet.';
    };
    more.addEventListener('click', async () => {
      more.disabled = true;
      try {
        page = await appProjects.list(context.files, page.next);
        check();
        if (dialog.open) append();
      } catch (error) {
        if (dialog.open) feedback.textContent = error.message;
      } finally {
        more.disabled = false;
      }
    });
    cancel.addEventListener('click', close);
    signal.addEventListener('abort', close, {once:true});
    try {
      append();
      dialog.showModal();
      await closed;
      return picked;
    } finally {
      signal.removeEventListener('abort', close);
      dialog.remove();
    }
  }

  async function openProject() {
    check();
    const picked = await pickProject();
    if (!picked || !await acceptDiscard()) return;
    await loadProject(picked.id);
  }

  async function loadProject(id, expectedRevision = null) {
    check();
    const {data, ...receipt} = await appProjects.open(context.files, id, expectedRevision);
    check();
    if (expectedRevision && bridge.project_dirty()) {
      throw Error('Reopen the project to see the accepted change. Your current edits are still here.');
    }
    if (!await bridge.open_project(receipt.title, data)) throw Error(name + ' could not open this project.');
    check();
    project = bridge.project_identity();
    setBinding(receipt);
    notify('Opened ' + receipt.title);
    focusEditor();
  }

  async function importProject() {
    check();
    const input = create('input', {type:'file', accept:openExtensions.join(','), hidden:true});
    element.append(input);
    let finish;
    const selected = new Promise(resolve => { finish = resolve; });
    const cancel = () => finish(null);
    input.addEventListener('change', () => finish(input.files[0]), {once:true});
    input.addEventListener('cancel', cancel, {once:true});
    signal.addEventListener('abort', cancel, {once:true});
    let file;
    try {
      input.click();
      file = await selected;
    } finally {
      signal.removeEventListener('abort', cancel);
      input.remove();
    }
    if (!file || !await acceptDiscard()) return;
    check();
    const suffix = openExtensions.find(ext => file.name.toLowerCase().endsWith(ext));
    if (!suffix) throw Error('Choose a supported ' + name + ' project file.');
    const data = new Uint8Array(await file.arrayBuffer());
    check();
    await bridge.import_project(data);
    check();
    project = bridge.project_identity();
    setBinding(null);
    createAttempt = {id:crypto.randomUUID(), title:file.name.slice(0, -suffix.length).trim() || name};
    notify('Imported ' + file.name + ' · Save to add it to ' + name);
    focusEditor();
  }

  async function downloadProject() {
    check();
    currentProject();
    const saved = binding;
    if (!saved?.acceptedRevision) throw Error('Save the project before downloading it.');
    const file = saved.path ? await read(saved.path)
      : await appProjects.open(context.files, saved.id, saved.acceptedRevision);
    check();
    if (file.sha256 !== saved.sha256 || file.acceptedRevision !== saved.acceptedRevision) {
      throw Error('Reopen the project to download its current revision.');
    }
    const fileName = saved.path?.split('/').at(-1) ?? (saved.title.replace(/[\/\\\x00-\x1f]/g, '_') + extension);
    const url = URL.createObjectURL(new Blob([file.data], {type:mime}));
    const link = create('a', {href:url, download:fileName, hidden:true});
    element.append(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 60000);
    notify('Downloaded the saved revision of ' + fileName);
  }

  async function importFile() {
    check();
    const picked = await host.storage.pickWorkspaceFile({extensions:imports, signal});
    if (!picked) return;
    const path = workspacePath(picked, imports);
    const file = await read(path);
    await importBytes(path.split('/').at(-1), new Uint8Array(file.data));
  }

  async function importBytes(fileName, data) {
    check();
    if (typeof fileName !== 'string' || !fileName || /[/\\\x00-\x1f]/.test(fileName) ||
        !imports?.some(suffix => fileName.toLowerCase().endsWith(suffix)) || !ArrayBuffer.isView(data)) {
      throw Error('Choose a supported ' + name + ' import.');
    }
    const result = await bridge.import_file(fileName, data);
    if (result === false) throw Error(name + ' could not import this file.');
    if (typeof result?.reviewImport === 'function' && typeof result.cancelImport === 'function') {
      // Keep other project operations blocked, but let the native dialog take input.
      importReview = result;
      try {
        if (signal.aborted || closingOperation === pending) {
          result.cancelImport();
          return;
        }
        check();
        view.inert = false;
        notify('Review ' + fileName + ' in ' + name + '.');
        const applied = await result.reviewImport(check);
        check();
        if (applied !== true) {
          notify('Import cancelled.');
          return;
        }
      } catch (error) {
        result.cancelImport();
        throw error;
      } finally {
        importReview = null;
        view.inert = true;
      }
    }
    check();
    notify('Imported ' + fileName);
  }

  async function saveExport() {
    check();
    const output = pendingExport ?? (exportSpec.direct ? await bridge[exportSpec.take]() : null);
    if (!output) return;
    const folder = await host.storage.pickWorkspaceFile({foldersOnly:true, signal});
    if (!folder) return;
    const chosen = await host.ui.prompt('File name', {
      title:exportSpec.title, value:output.name, confirmLabel:'Save', signal,
    });
    if (chosen == null) return;
    let fileName = chosen.trim();
    if (!fileName || /[/\\\x00-\x1f]/.test(fileName)) throw Error('Enter one export file name.');
    if (!fileName.toLowerCase().endsWith(exportSpec.extension)) fileName += exportSpec.extension;
    const path = workspacePath((folder === '/' ? '' : folder + '/') + fileName, [exportSpec.extension]);
    check();
    try {
      const receipt = await context.files.write(path, new Blob([output.bytes], {type:exportSpec.mime}), null, {signal});
      if (exportSpec.refreshMirror) {
        check();
        const mirror = await host.storage.workspaceMirrorContext();
        try {
          await mirror.files.sync();
          check();
          const visible = await mirror.files.stat('/' + path, {signal});
          if (visible.sha256 !== receipt.sha256 || visible.status === 'conflict') {
            throw Error('The browser mirror has a different revision.');
          }
        } catch (error) {
          check();
          notify('Saved ' + fileName + ' in Files. Digital Logic will see it after the browser mirror syncs.');
          return;
        }
      }
    } catch (error) {
      if (error?.status === 409) throw Error('A file with that name already exists. Choose another name.');
      throw error;
    }
    check();
    pendingExport = undefined;
    exportButton.hidden = !exportSpec.direct;
    notify('Exported ' + fileName);
  }

  async function snapshotProject(path) {
    const snapshot = await bridge.project_snapshot(path);
    check();
    if (!ArrayBuffer.isView(snapshot.bytes) || typeof snapshot.revision !== 'string' ||
        snapshot.bytes.byteLength === 0) throw Error(name + ' could not prepare a project to save.');
    return snapshot;
  }

  async function saveProject(saveAs, copy) {
    const savedProject = currentProject();
    const previous = saveAs ? null : binding;
    let title = previous?.title;
    if (!title) {
      const chosen = await host.ui.prompt('Project name', {
        title:'Save ' + name + ' project',
        value:createAttempt?.title ?? (binding ? binding.title + ' copy' : name),
        confirmLabel:'Save', signal,
      });
      if (chosen == null) return;
      title = chosen.trim();
      if (!title || [...title].length > 120 || /[\x00-\x1f]/.test(title)) {
        throw Error('Enter a project name up to 120 characters.');
      }
    }
    check();
    if (savedProject !== currentProject()) throw Error('The open project changed. Save the current project again.');
    if (!previous && createAttempt?.title !== title) createAttempt = {id:crypto.randomUUID(), title};
    const id = previous?.id ?? createAttempt.id;
    const snapshot = await snapshotProject(title);
    let receipt;
    try {
      receipt = await appProjects.save(context.files, {
        id, title, expectedRevision:previous?.acceptedRevision ?? null, data:snapshot.bytes,
      });
    } catch (error) {
      if (error?.status === 409) {
        throw Error(previous
          ? 'The project changed. Use Save as to keep your edits in a separate project.'
          : 'The first save could not be confirmed. Save under a different name to keep these edits.');
      }
      throw error;
    }
    check();
    if (copy || savedProject !== currentProject()) {
      createAttempt = null;
      notify('Saved ' + title);
      return;
    }
    setBinding(receipt);
    const clean = bridge.project_saved(snapshot.revision, title);
    notify('Saved ' + title + (clean ? '' : ' · New edits are unsaved'));
  }

  async function save(saveAs, copy) {
    check();
    const savedProject = currentProject();
    if (appProjects && !binding?.path) return saveProject(saveAs, copy);
    let path = binding?.path;
    if (saveAs || !path || !saveExtensions.some(suffix => path.toLowerCase().endsWith(suffix))) {
      const folder = await host.storage.pickWorkspaceFile({foldersOnly:true, signal});
      if (!folder) return;
      const defaultName = suggestedProjectName(path, name, extension, saveExtensions, copy);
      const chosen = await host.ui.prompt('File name', {
        title:'Save ' + name + ' project', value:defaultName, confirmLabel:'Save', signal,
      });
      if (chosen == null) return;
      let fileName = chosen.trim();
      if (!fileName || /[/\\\x00-\x1f]/.test(fileName)) throw Error('Enter one project name.');
      if (!saveExtensions.some(suffix => fileName.toLowerCase().endsWith(suffix))) fileName += extension;
      path = workspacePath((folder === '/' ? '' : folder + '/') + fileName, saveExtensions);
    }
    check();
    if (savedProject !== currentProject()) throw Error('The open project changed. Save the current project again.');
    if (copy && path === binding?.path) throw Error('Choose a different file name for the copy.');
    const snapshot = await snapshotProject(path);
    const data = new Blob([snapshot.bytes], {type:mime});
    const previous = path === binding?.path ? binding : null;
    const receipt = await context.files.write(path, data, previous?.sha256 ?? null, {
      signal, previousRevision:previous?.acceptedRevision ?? null
    });
    check();
    const fileName = path.split('/').at(-1);
    if (copy || savedProject !== currentProject()) {
      notify('Saved ' + fileName);
      return;
    }
    bind(path, receipt.sha256, receipt.acceptedRevision);
    const clean = bridge.project_saved(snapshot.revision, fileName);
    notify('Saved ' + fileName + (clean ? '' : ' · New edits are unsaved'));
  }

  if (savedProjectCommand && session.public.kind === 'registered') {
    view.runSavedProjectCommand = async values => {
      check();
      if (!initialized || pending) throw Error('Wait for the current Files operation.');
      currentProject();
      if (!binding?.acceptedRevision) return false;
      const saved = binding;
      pending = Promise.resolve().then(async () => {
        check();
        const receipt = await savedProjectCommand({files:context.files,
          ...(saved.id ? {project:saved.id} : {path:saved.path}),
          acceptedRevision:saved.acceptedRevision, dirty:bridge.project_dirty(), signal}, values);
        check();
        if (receipt === null) return false;
        if (typeof receipt !== 'string' || !receipt || binding !== saved || bridge.project_dirty()) {
          throw Error('Reopen the project to see the accepted change. Your current edits are still here.');
        }
        if (saved.id) await loadProject(saved.id, receipt);
        else await load(saved.path, null, receipt);
        return true;
      });
      controls();
      try {
        return await pending;
      } finally {
        pending = null;
        controls();
      }
    };
  }

  const ready = (async () => {
    context = await host.storage.workspaceFileContext();
    check();
    if (context.owner !== owner) throw Error('This editor belongs to another Files workspace.');
    const deadline = performance.now() + 90000;
    while (performance.now() < deadline) {
      check();
      bridge = browserSession ? view.contentWindow?.webosProject : view.contentWindow?.wasmBindings;
      if (bridge?.workspace_ready()) break;
      const error = view.contentDocument?.querySelector('[data-start-error]');
      if (error) throw Error(error.textContent);
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    if (!bridge?.workspace_ready()) throw Error(name + ' took too long to start.');
    if (browserSession) {
      await bridge.startSession(browserProjectIdentity(session.public),check);
      check();
    }
    project = bridge.project_identity();
    unregister = context.registerFileWriter?.(async () => {
      if (importReview) throw Error('Finish or cancel the import before transferring Files.');
      if (pending) await pending;
      if ((bridge.workspace_dirty ?? bridge.project_dirty)()) throw Error('Save your ' + name + ' project before transferring Files.');
      paused = true;
      controls();
      return () => { paused = false; controls(); };
    });
    const file = host.w.launchContext;
    if (file) {
      if (file.storage !== 'account' || file.owner !== owner) throw Error('Open a project from your Files.');
      try {
        await load(workspacePath(file.path, openExtensions), file.restore ? null : file.sha256, file.restore ? null : file.acceptedRevision);
      } catch (error) {
        check();
        bind(null, null);
        notify(error?.message || String(error));
      }
    } else if (managedRecord && appProjects) {
      await loadProject(managedRecord.project, managedRecord.revision ?? null);
      if (!await bridge.open_record?.(managedRecord)) throw Error('This record is unavailable in the saved project.');
    } else notify(name + ' is ready');
    initialized = true;
    controls();
    poll = setInterval(() => {
      if (signal.aborted || pending || paused) return;
      try {
        check();
        currentProject();
        const request = bridge.take_file_request();
        if (request === 'open') invoke(appProjects ? openProject : open);
        if (request === 'import' && imports) invoke(importFile);
        else if (request === 'import' && appProjects) invoke(importProject);
        if (request === 'save') invoke(() => save(false, false));
        if (request === 'save-as') invoke(() => save(true, false));
        if (request === 'save-copy') invoke(() => save(true, true));
        if (request === 'export') {
          const output = bridge[exportSpec.take]?.();
          if (!ArrayBuffer.isView(output?.bytes) || !output.bytes.byteLength) {
            throw Error(name + ' did not produce an export.');
          }
          pendingExport = output;
          exportButton.hidden = false;
          invoke(saveExport);
        }
      } catch (error) {
        if (error?.name !== 'AbortError') notify(error?.message || String(error));
      }
    }, 125);
  })();
  ready.catch(error => { if (!signal.aborted) notify(error?.message || String(error)); });

  const inspect = () => ({
    path:binding?.path ?? null, acceptedRevision:binding?.acceptedRevision ?? null, dirty:initialized && bridge.project_dirty(),
    ...(binding?.id ? {project:binding.id, title:binding.title} : {}),
  });
  if (branchApp && appProjects) {
    ready.then(async () => {
      const {installBranchWorkspace} = await import('./branch-workspace.mjs');
      await installBranchWorkspace({app:branchApp, context, signal, toolbar:tools, inspect, projectStore:appProjects,
        openCopy:async (title, data) => {
          check();
          if (pending || paused) throw Error('Wait for the current project operation.');
          pending = Promise.resolve().then(async () => {
            if (!await acceptDiscard()) return false;
            check();
            if (!await bridge.open_project(title, data)) throw Error(name + ' could not open this branch project.');
            check();
            project = bridge.project_identity();
            setBinding(null);
            notify('Opened branch copy of ' + title);
            focusEditor();
            return true;
          });
          controls();
          try { return await pending; }
          finally { pending = null; controls(); }
        },
      });
    }).catch(error => {
      if (!signal.aborted && error.name !== 'AbortError' && ![403,404].includes(error.status)) {
        console.warn('Branch workspace unavailable.', error.message);
      }
    });
  }

  return {
    element,
    ready,
    focus:focusEditor,
    inspect,
    ...(appProjects && (showProjectReference || savedProjectCommand) ? {async refreshSavedProject(id, expectedRevision) {
      check();
      const current = inspect();
      if (!initialized || pending || current.project !== id || current.dirty) {
        throw Error('Reopen the saved project to see the accepted change.');
      }
      pending = Promise.resolve().then(() => loadProject(id, expectedRevision));
      controls();
      try { await pending; }
      finally { pending = null; controls(); }
    }} : {}),
    ...(imports ? {async importData(fileName, data) {
      check();
      if (!initialized || pending) throw Error('Wait for the current project operation.');
      pending=Promise.resolve().then(()=>importBytes(fileName,data));
      controls();
      try { await pending; }
      finally { pending=null; controls(); }
    }} : {}),
    async requestClose() {
      if (pending) {
        closingOperation = pending;
        try {
          importReview?.cancelImport();
          await pending.catch(() => {});
        } finally { closingOperation = null; }
      }
      return acceptDiscard(true);
    },
    dispose() {
      controller.abort();
      importReview?.cancelImport();
      clearInterval(poll);
      unregister?.();
    },
  };
}
