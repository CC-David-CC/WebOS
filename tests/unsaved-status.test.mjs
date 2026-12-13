import assert from 'node:assert/strict';
import test from 'node:test';
import {mountBinaryStudio} from '../assembly/viewer/binary-studio.mjs';

const turn = () => new Promise(resolve => setImmediate(resolve));
class NodeStub extends EventTarget {
  constructor(tag) {
    super();
    this.tag = tag;
    this.nodes = [];
    this.value = this._text = '';
    this.writes = 0;
  }
  setAttribute(key, value) { this[key] = value; }
  append(...nodes) {
    for (const child of nodes) if (typeof child !== 'string') {
      this.nodes.push(child);
      child.parent = this;
    }
  }
  get textContent() { return this._text; }
  set textContent(value) { this._text = value; this.writes++; }
  async click() {
    assert(!this.disabled && !this.hidden);
    this.dispatchEvent(new Event('click'));
    await turn();
  }
  focus() {}
}

async function mount(t, options = {}) {
  const all = [];
  const session = {public:{kind:options.guest ? 'anonymous' : 'registered', name:'QA', sub:'local'}};
  const model = {edits:0, saved:0, valid:true, reads:0, records:[], confirm:[], names:[], poll:null};
  const bridge = {
    workspace_ready:() => true, startSession:async () => {},
    project_identity:() => 'practice-document',
    project_dirty() {
      model.reads++;
      if (model.failRead) throw Error('Unavailable');
      return model.edits !== model.saved;
    },
    project_snapshot:async () => ({revision:String(model.edits), bytes:new Uint8Array([model.edits])}),
    project_saved(revision) { model.saved = Number(revision); return model.edits === model.saved; },
    take_file_request:() => null,
  };
  const files = {};
  const context = {
    files, owner:'local', valid:() => model.valid,
    registerFileWriter(fn) { model.freeze = fn; return () => { model.unregistered = true; }; },
  };
  const host = {
    w:{id:'local'}, session:() => session,
    storage:{workspaceOwner:() => 'local', workspaceFileContext:async () => context},
    ui:{
      async prompt(label, {value}) { model.names.push(value); return model.cancel ? null : 'Practice'; },
      async confirm(label) { model.confirm.push(label); return false; },
    },
    desktop:{updateAccountFileBinding:(_, value) => model.records.push(value)},
  };
  const projectStore = {
    async save(source, request) {
      assert.equal(source,files);
      model.attempt = request;
      if (model.hold) await model.hold;
      if (model.problem) throw model.problem;
      const id = request.id;
      return {id, title:request.title, acceptedRevision:id+'.'+(model.records.length+1)};
    },
  };
  globalThis.document = {createElement(tag) {
    const node = new NodeStub(tag);
    if (tag === 'iframe') node.contentWindow = {webosProject:bridge};
    all.push(node);
    return node;
  }};
  t.mock.method(globalThis, 'setInterval', (fn, ms) => {
    assert.equal(ms,125);
    assert.equal(model.poll,null);
    model.poll = fn;
    return 1001;
  });
  t.mock.method(globalThis, 'clearInterval', id => {
    assert.equal(id,1001);
    model.cleared = true;
  });
  const view = mountBinaryStudio(host, {name:'Practice', extension:'.qa', browserSession:true,
    openExtensions:['.qa'],projectStore,multipleProjects:!!options.multi});
  t.after(() => {
    if (!model.cleared) view.dispose();
    delete globalThis.document;
  });
  await view.ready;
  const byClass = cls => all.find(n => n.className === 'binary-studio-' + cls);
  const button = label => all.find(n => n.tag === 'button' && n.textContent === label);
  return Object.assign(model,{view, bridge, status:byClass('status'), mark:byClass('unsaved'),
    row:byClass('feedback'), frame:byClass('native'), save:button('Save'), fresh:button('New')});
}

test('one inline row reports changes once, preserving the live operation message',async t => {
  const m = await mount(t);
  assert.deepEqual(m.row.nodes,[m.mark,m.status]);
  assert.match(m.row.style,/min-height:1[.]8rem/);
  assert.match(m.row.style,/font-size:max\(14px, 1em\)/);
  assert.match(m.mark.style,/font-size:inherit/);
  assert.match(m.status.style,/font-size:inherit/);
  assert.equal(m.mark.tag,'strong');
  assert.equal(m.mark.role,'status');
  assert.equal(m.mark['aria-live'],'polite');
  assert.equal(m.mark['aria-atomic'],'true');
  assert.equal(m.status.role,'status');
  assert.equal(m.status.textContent,'Practice is ready');
  assert.equal(m.mark.textContent,'');
  m.edits++;
  m.poll();
  assert.equal(m.mark.textContent,'Unsaved changes');
  assert.equal(m.view.inspect().dirty,true);
  const counts = [m.mark.writes,m.status.writes];
  for (let i=0;i<20;i++) m.poll();
  assert.deepEqual([m.mark.writes,m.status.writes],counts);
  assert.equal(m.records.length,0);
  assert.equal(await m.view.requestClose(),false);
  assert.deepEqual(m.confirm,['Discard unsaved changes to this project?']);
});

test('a pending save shows dirty immediately and a failed attempt keeps the actionable error through retry',async t => {
  const m = await mount(t);
  m.edits++;
  let release;
  m.hold = new Promise(resolve => { release = resolve; });
  m.problem = Error('Save could not be confirmed. Try again.');
  await m.save.click();
  assert(m.save.disabled && m.frame.inert);
  assert.equal(m.mark.textContent,'Unsaved changes');
  const reads = m.reads;
  m.poll();
  assert.equal(m.reads,reads);
  const id = m.attempt.id;
  release();
  await turn();
  assert(!m.save.disabled && !m.frame.inert);
  m.poll();
  assert.equal(m.status.textContent,m.problem.message);
  assert.equal(m.mark.textContent,'Unsaved changes');
  assert.equal(m.records.length,0);
  m.problem = null;
  await m.save.click();
  assert.equal(m.attempt.id,id);
  assert.equal(m.mark.textContent,'');
  assert.equal(m.status.textContent,'Saved Practice');
  assert.equal(m.view.inspect().dirty,false);
  m.edits++;
  m.poll();
  assert.equal(m.mark.textContent,'Unsaved changes');
  assert.equal(m.status.textContent,'');
  await m.fresh.click();
  assert.equal(m.confirm.length,1);
  assert.equal(m.mark.textContent,'Unsaved changes');
});

test('a conflict is preserved even when the action text starts with Saved',async t => {
  const m = await mount(t);
  m.edits++;
  await m.save.click();
  const accepted = m.view.inspect().acceptedRevision;
  m.edits++;
  m.problem = Object.assign(Error('Server conflict'),{status:409});
  await m.save.click();
  assert.match(m.status.textContent,/project changed.*Save as/);
  assert.equal(m.view.inspect().acceptedRevision,accepted);
  assert.equal(m.attempt.expectedRevision,accepted);
  m.problem = Error('Saved version unavailable. Check Files.');
  await m.save.click();
  m.edits++;
  m.poll();
  assert.equal(m.status.textContent,m.problem.message);
  assert.equal(m.mark.textContent,'Unsaved changes');
});

test('edits made after the snapshot remain dirty until the next matching acknowledgement',async t => {
  const m = await mount(t);
  m.edits++;
  let release;
  m.hold = new Promise(resolve => { release = resolve; });
  await m.save.click();
  m.edits++;
  release();
  await turn();
  assert.equal(m.saved,1);
  assert.match(m.status.textContent,/New edits are unsaved/);
  assert.equal(m.mark.textContent,'Unsaved changes');
  await m.save.click();
  assert.equal(m.saved,2);
  assert.equal(m.mark.textContent,'');
  assert.equal(m.status.textContent,'Saved Practice');
});

test('cancel, transfer, invalid session and disposal do not fabricate saves or keep polling',async t => {
  const m = await mount(t);
  const resume = await m.freeze();
  m.edits++;
  const before = m.reads;
  m.poll();
  assert.equal(m.reads,before);
  resume();
  assert.equal(m.mark.textContent,'Unsaved changes');
  await assert.rejects(m.freeze(),/before transferring Files/);
  m.cancel = true;
  await m.save.click();
  assert(!m.attempt && m.records.length===0);
  m.valid = false;
  const after = m.reads;
  m.poll();
  assert.equal(m.reads,after);
  m.view.dispose();
  assert(m.cleared && m.unregistered);
  m.poll();
  assert.equal(m.reads,after);
});

test('an unreadable dirty state never leaves a false clean acknowledgement',async t => {
  const m = await mount(t);
  await m.save.click();
  m.failRead = true;
  m.poll();
  assert.equal(m.mark.textContent,'Save status unavailable');
  assert.equal(m.status.textContent,'');
  m.failRead = false;
  m.poll();
  assert.equal(m.mark.textContent,'');
});

for (const scope of ['guest','multi']) {
  test(scope+' sessions retain their existing single status and controls',async t => {
    const m = await mount(t,{[scope]:true});
    assert(!m.mark && !m.row);
    assert.equal(m.status.textContent,'Practice is ready');
    m.poll();
    assert.equal(m.reads,0);
  });
}

test('an unavailable file stops the signed snapshot before storage and gives recovery instructions',async t => {
  const m = await mount(t);
  await m.save.click();
  const snapshot = m.bridge.project_snapshot;
  const accepted = m.view.inspect().acceptedRevision;
  m.edits++;
  for (const name of ['NotFoundError','NotReadableError']) {
    m.bridge.project_snapshot = async () => { throw new DOMException('Browser error',name); };
    await m.save.click();
    m.poll();
    assert.equal(m.status.textContent,'A file is unavailable. Replace or reattach it, then save again.');
    assert.equal(m.mark.textContent,'Unsaved changes');
    assert.equal(m.records.length,1);
    assert.equal(m.view.inspect().acceptedRevision,accepted);
    assert(m.view.inspect().dirty && !m.save.disabled && !m.frame.inert);
  }
  m.bridge.project_snapshot = snapshot;
  await m.save.click();
  assert.equal(m.mark.textContent,'');
  assert.equal(m.status.textContent,'Saved Practice');
  assert.equal(m.records.length,2);
  assert(!m.view.inspect().dirty);
});

test('validation, permissions and service errors keep their own messages',async t => {
  const m = await mount(t);
  m.edits++;
  const errors = [
    Error('Review the required reference.'),
    new DOMException('Check project access.','NotAllowedError'),
    Object.assign(Error('Reopen this project.'),{name:'NotFoundError',status:404}),
  ];
  for (const error of errors) {
    m.bridge.project_snapshot = async () => { throw error; };
    await m.save.click();
    m.poll();
    assert.equal(m.mark.textContent,'Unsaved changes');
    assert.equal(m.status.textContent,error.message);
    assert.equal(m.records.length,0);
    assert(!m.attempt && m.view.inspect().dirty);
  }
});
