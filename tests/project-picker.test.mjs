import assert from 'node:assert/strict';
import test from 'node:test';
import {mountBinaryStudio} from '../assembly/viewer/binary-studio.mjs';

// Test the actual picker against a local, read-only project store.
const tick = () => new Promise(resolve => setImmediate(resolve));
const first = '11111111-0001-4000-8000-0000deadbeef';
const second = '11111111-0002-4000-8000-0000deadbeef';
const plain = '11111111-0003-4000-8000-0000cafebabe';
const item = (id, title = 'Practice') => ({
  id, title, acceptedRevision:id + '.3', bytes:12, sha256:'0'.repeat(64),
});
const page = {projects:[item(first)], next:first};
const remainder = {projects:[item(second), item(plain, 'Other')], next:null};

class Element extends EventTarget {
  constructor(tag) {
    super();
    this.tag = tag;
    this.children = [];
    this.textContent = this.value = '';
    this.disabled = this.hidden = false;
  }
  get childElementCount() { return this.children.length; }
  setAttribute(key,value) { this[key] = value; }
  append(...nodes) {
    for (const node of nodes) {
      if (typeof node === 'string') this.textContent += node;
      else { this.children.push(node); node.parent = this; }
    }
  }
  remove() { this.parent.children = this.parent.children.filter(n => n !== this); }
  focus() { document.activeElement = this; }
  showModal() {
    this.open = true;
    this.children.find(n => n.autofocus)?.focus();
  }
  close() {
    if (!this.open) return;
    this.open = false;
    this.dispatchEvent(new Event('close'));
  }
  async click() {
    assert(!this.disabled && !this.hidden);
    this.focus();
    this.dispatchEvent(new Event('click'));
    await tick();
  }
  enter(value) {
    this.focus();
    this.value = value;
    this.dispatchEvent(new Event('input'));
  }
  key(key, isComposing = false) {
    return this.dispatchEvent(Object.assign(new Event('keydown', {cancelable:true}), {key,isComposing}));
  }
}

async function mount(t, list = after => after ? remainder : page) {
  const session = {public:{kind:'registered',name:'QA',sub:'local'}};
  const context = {owner:'local', valid:() => true, files:{}};
  const pages = [], requests = [], opened = [], bindings = [];
  const store = {
    async list(files, after) {
      assert.equal(files,context.files);
      pages.push(after);
      return list(after);
    },
    async open(files,id,expected) {
      assert.equal(files,context.files);
      requests.push({id,expected});
      return {...item(id),acceptedRevision:id + '.4',data:new Uint8Array(12)};
    },
  };
  const bridge = {
    workspace_ready:() => true, startSession:async () => {}, project_identity:() => opened.length,
    project_dirty:() => false, take_file_request:() => null,
    open_project:async title => { opened.push(title); return true; },
  };
  const host = {
    w:{}, session:() => session,
    storage:{workspaceOwner:() => context.owner, workspaceFileContext:async () => context},
    desktop:{updateAccountFileBinding:(_,data) => bindings.push(data.catalogTitle)},
    ui:{confirm:async () => false},
  };
  const all = [];
  globalThis.document = {body:new Element('body'), createElement(tag) {
    const node = new Element(tag);
    if (tag === 'iframe') node.contentWindow = {webosProject:bridge};
    all.push(node);
    return node;
  }};
  const view = mountBinaryStudio(host, {name:'Practice',extension:'.sample',openExtensions:['.sample'],
    browserSession:true,projectStore:store});
  t.after(() => { view.dispose(); delete globalThis.document; });
  await view.ready;
  const button = title => all.findLast(n => n.tag === 'button' && n.textContent === title);
  const byTag = tag => all.findLast(n => n.tag === tag);
  const show = async () => {
    await button('Open').click();
    const dialog = byTag('dialog');
    assert(dialog.open);
    const rows = all.findLast(n => n.className === 'binary-studio-project-list').children;
    return {dialog, rows, filter:byTag('input'), message:byTag('p'),
      cancel:button('Cancel'), more:button('Load more')};
  };
  return {show, view, context, bridge, pages, requests, opened, bindings};
}

test('project dialogs set a readable floor and retain larger inherited text', async t => {
  const s = await mount(t);
  const {dialog,cancel} = await s.show();
  const style = dialog.children.find(node => node.tag === 'style').textContent;
  const selector = 'dialog[data-project-choices][open]';
  assert(style.includes(selector));
  const scoped = style.split(selector)[1].split('}')[0];
  assert(scoped.includes('font-size: max(14px, 1em);'));
  assert(style.split('dialog[data-project-choices] :is(button, input)')[1].split('}')[0].includes('font: inherit;'));
  await cancel.click();
  assert.deepEqual(s.requests,[]);
});

test('an empty catalog has no filter and cancel never opens a project', async t => {
  const s = await mount(t, () => ({projects:[],next:null}));
  const {dialog,message,cancel,more} = await s.show();
  assert(!dialog.children.some(x => x.tag === 'label'));
  assert.equal(message.textContent,'No saved projects yet.');
  assert(more.hidden);
  await cancel.click();
  assert(!dialog.open);
  assert.deepEqual(s.requests,[]);
});

test('loaded names are searchable without extra reads, Enter reviews and Escape clears', async t => {
  const s = await mount(t);
  const {dialog,filter,rows,message} = await s.show();
  assert.notEqual(document.activeElement,filter);
  assert.equal(filter.parent.textContent,'Filter loaded projects');
  filter.enter('  PrAcTICe ');
  assert.equal(rows[0].hidden,false);
  assert.equal(message.textContent,'1 of 1 loaded project');
  filter.enter('unlikely');
  assert(rows[0].hidden);
  assert.match(message.textContent,/choose Load more/);
  filter.key('Enter');
  assert.equal(document.activeElement,filter);
  filter.key('Escape');
  assert.equal(filter.value,'');
  assert(dialog.open && !rows[0].hidden);
  filter.key('Enter',true);
  assert.equal(document.activeElement,filter);
  filter.key('Enter');
  assert.equal(document.activeElement,rows[0]);
  assert.deepEqual(s.pages,[null]);
  assert.deepEqual(s.requests,[]);
  filter.focus();
  filter.key('Escape');
  await tick();
  assert(!dialog.open);
});

test('a later suffix collision expands both choices and selects the right current project', async t => {
  const s = await mount(t);
  const {filter,more,rows,message} = await s.show();
  const reference = row => row.children.find(x => x.tag === 'span').children[0].textContent;
  const old = rows[0];
  assert.equal(reference(old),'…deadbeef');
  filter.enter('DEADBEEF');
  await more.click();
  assert.equal(rows[0],old);
  assert.equal(reference(rows[0]),first);
  assert.equal(reference(rows[1]),second);
  assert.equal(reference(rows[2]),'…cafebabe');
  assert.equal(message.textContent,'2 of 3 loaded projects');
  assert.equal(document.activeElement,rows[1]);
  filter.enter(second.toUpperCase());
  assert.deepEqual(rows.map(r => r.hidden),[true,false,true]);
  filter.key('Enter');
  assert.deepEqual(s.requests,[]);
  await rows[1].click();
  assert.deepEqual(s.requests,[{id:second,expected:null}]);
  assert.deepEqual(s.opened,['Practice']);
  assert.deepEqual(s.bindings,['Practice']);
  assert.equal(s.view.inspect().acceptedRevision,second + '.4');
});

test('a failed page remains retryable and honors the filter on retry', async t => {
  let fail = true;
  const s = await mount(t, after => {
    if (!after) return page;
    if (fail) { fail = false; throw Error('Read stopped'); }
    return remainder;
  });
  const {filter,rows,more,message,cancel} = await s.show();
  filter.enter('other');
  await more.click();
  assert.equal(message.textContent,'Read stopped');
  assert.equal(document.activeElement,more);
  assert(!more.disabled && !more.hidden);
  assert.equal(rows.length,1);
  assert.equal(filter.value,'other');
  await more.click();
  assert.deepEqual(s.pages,[null,first,first]);
  assert.equal(document.activeElement,rows[2]);
  assert.deepEqual(rows.map(r => r.hidden),[true,true,false]);
  filter.enter('missing');
  assert.match(message.textContent,/clear the filter/);
  assert(more.hidden);
  await cancel.click();
  assert.deepEqual(s.requests,[]);
});

test('a delayed page cannot change a replacement picker or open a project', async t => {
  let finish;
  const s = await mount(t, after => after ? new Promise(resolve => { finish = resolve; }) : page);
  const old = await s.show();
  await old.more.click();
  assert(old.more.disabled && !old.cancel.disabled);
  await old.cancel.click();
  const current = await s.show();
  current.filter.enter('other');
  finish(remainder);
  await tick();
  assert(current.dialog.open);
  assert.equal(current.rows.length,1);
  assert.equal(document.activeElement,current.filter);
  assert.deepEqual(s.requests,[]);
});

test('cannot bypass unsaved work or an expired session by filtering', async t => {
  const s = await mount(t);
  s.bridge.project_dirty = () => true;
  for (const valid of [true,false]) {
    const p = await s.show();
    p.filter.enter('deadbeef');
    s.context.valid = () => valid;
    await p.rows[0].click();
    s.bridge.project_dirty = () => false;
    assert.deepEqual(s.requests,[]);
    assert.deepEqual(s.bindings,[]);
  }
});
