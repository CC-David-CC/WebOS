import assert from 'node:assert/strict';
import test from 'node:test';
import {mountBinaryStudio} from '../assembly/viewer/binary-studio.mjs';

// Exercise the actual host against an in-memory project store. This DOM model
// tracks order and focus, including blur on disable/removal. Layout stays a
// separate browser check.
const settle = () => new Promise(resolve => setImmediate(resolve));
const normal = ['New','Open','Import','Open from My files','Save','Save as','Download','Save WAV'];
const phone = ['New','Open','Save','More','Import','Open from My files','Save as','Download','Save WAV'];
const reviewed = [
  'accounting','asset-register','cap-table','childcare','contracts','crm','expenses',
  'field-service','help-desk','hiring','invoicing','legal-case-management','point-of-sale',
  'property-management','shifts','surveys','time-tracking','workspace-wiki',
];

class Element extends EventTarget {
  constructor(tag) {
    super();
    this.tag = tag;
    this.children = [];
    this.attrs = {};
    this.style = {setProperty:(k,v) => {this.style[k]=v;}, removeProperty:k => {delete this.style[k];}};
    this.textContent = this.value = '';
    this.hidden = this.disabled = false;
  }
  set disabled(value) {
    this.blocked = value;
    if (value && document.activeElement === this) document.activeElement = document.body;
  }
  get disabled() { return this.blocked; }
  get isConnected() { return document.body.contains(this); }
  get childElementCount() { return this.children.length; }
  get nextElementSibling() { return this.parent.children[this.parent.children.indexOf(this)+1] ?? null; }
  setAttribute(k,v) { this.attrs[k]=v; }
  removeAttribute(k) { delete this.attrs[k]; }
  contains(node) { return this === node || this.children.some(n => n.contains(node)); }
  remove() {
    if (!this.parent) return;
    if (this.contains(document.activeElement)) document.activeElement = document.body;
    this.parent.children.splice(this.parent.children.indexOf(this),1);
    this.parent = null;
  }
  append(...nodes) {
    for (const node of nodes) {
      if (typeof node === 'string') this.textContent += node;
      else this.insertBefore(node,null);
    }
  }
  insertBefore(node, ref) {
    node.remove();
    const i = ref ? this.children.indexOf(ref) : this.children.length;
    assert(i>=0);
    this.children.splice(i,0,node);
    node.parent = this;
  }
  querySelector(selector) {
    assert.equal(selector,'dialog[open]');
    return this.children.find(c => c.tag==='dialog' && c.open) ?? null;
  }
  scrollIntoView(options) { this.scrolled=options.block; }
  focus() {
    if (this.disabled || this.hidden || this.inert || this === document.activeElement) return;
    document.activeElement = this;
    this.dispatchEvent(new Event('focus'));
  }
  async click() {
    assert(!this.disabled && !this.hidden);
    this.focus();
    this.dispatchEvent(new Event('click'));
    await settle();
  }
  showModal() {
    this.open=true;
    (this.children.find(n => n.autofocus) || this).focus();
  }
  close() {
    if (!this.open) return;
    this.open=false;
    if (this.contains(document.activeElement)) document.activeElement=document.body;
    this.dispatchEvent(new Event('close'));
  }
}

async function mount(t,{app='crm', guest=false, multi=false, coarse=true, hasObserver=true}={}) {
  const all=[];
  const state={edits:0, saved:0, records:[], prompts:[], attempts:[], reads:[], confirmations:[], newCount:0, valid:true};
  const session = {public:{kind:guest?'anonymous':'registered',name:'Trial',sub:'fixture'}};
  const context = {owner:'fixture', valid:()=>state.valid, files:{}};
  const media = Object.assign(new EventTarget(),{matches:coarse});
  const bridge = {
    workspace_ready:()=>true, startSession:async()=>{}, project_identity:()=>state.newCount,
    project_dirty:()=>state.edits!==state.saved,
    project_snapshot:async()=>({revision:String(state.edits), bytes:new Uint8Array([state.edits])}),
    project_saved:revision=>{state.saved=Number(revision);return !bridge.project_dirty();},
    take_file_request:()=>null,
    new_project:()=>{state.newCount++;},
  };
  const store = {
    async list(files,after) {
      assert.equal(files,context.files);
      state.reads.push(after);
      return {projects:[],next:null};
    },
    async save(files,req) {
      assert.equal(files,context.files);
      state.attempts.push(req);
      if (state.holdSave) await state.holdSave;
      if (state.failSave) throw Object.assign(Error('Conflict'),{status:409});
      return {id:req.id,title:req.title,acceptedRevision:req.id+'.1'};
    },
  };
  const host = {
    w:{id:1,app}, session:()=>session,
    storage:{workspaceOwner:()=>context.owner, workspaceFileContext:async()=>context,
      pickWorkspaceFile:async()=>state.pick ?? null},
    ui:{
      confirm:async label=>{state.confirmations.push(label);return false;},
      prompt:async label=>{state.prompts.push(label);return state.answer ?? null;},
    },
    desktop:{updateAccountFileBinding:(w,value)=>{assert.equal(w,host.w);state.records.push(value);}},
  };
  globalThis.document={createElement:tag=>{
    const node=new Element(tag);
    if (tag==='iframe') node.contentWindow={webosProject:bridge};
    all.push(node);
    return node;
  }};
  document.body=document.activeElement=new Element('body');
  globalThis.matchMedia = q=>{assert.equal(q,'(pointer:coarse)');return media;};
  globalThis.ResizeObserver = hasObserver ? class {
    constructor(callback) { this.callback=callback; }
    observe(el) { state.observed=el;state.resize=(width,height=800)=>this.callback([{contentRect:{width,height}}]); }
    disconnect() { state.stopped=true; }
  } : undefined;
  let view;
  t.after(()=>{
    view?.dispose();
    delete globalThis.document;
    delete globalThis.matchMedia;
    delete globalThis.ResizeObserver;
  });
  view = mountBinaryStudio(host,{name:'Trial',extension:'.qa',openExtensions:['.qa'],projectStore:store,
    browserSession:true,multipleProjects:multi,scopedStorage:true});
  document.body.append(view.element);
  await view.ready;
  const byClass = name=>all.find(n=>n.className==='binary-studio-'+name);
  const tools=byClass('tools');
  const button=label=>all.findLast(n=>n.tag==='button' && n.textContent===label);
  const key=(value,ime=false)=>tools.dispatchEvent(Object.assign(new Event('keydown',{cancelable:true}),{key:value,isComposing:ime}));
  return Object.assign(state,{view,tools,button,key,media,frame:byClass('native'),row:byClass('feedback'),
    dirty:byClass('unsaved'),status:byClass('status'),labels:()=>tools.children.map(n=>n.textContent)});
}

test('each reviewed signed editor opts in by app ID, preserving all original actions', async t=>{
  for (const app of reviewed) await t.test(app,async t=>{
    const m=await mount(t,{app});
    const original=m.tools.children.slice();
    m.resize(390);
    assert.deepEqual(m.labels(),phone);
    const more=m.button('More');
    assert.equal(more.attrs['aria-label'],'More project tools');
    assert.equal(more.attrs['aria-expanded'],'false');
    assert.equal(m.tools.attrs['data-project-tools'],'closed');
    assert.deepEqual(m.tools.children.filter(b=>'data-project-primary' in b.attrs),m.tools.children.slice(0,4));
    assert.equal(m.button('Save WAV').hidden,true);
    await more.click();
    assert.equal(m.tools.attrs['data-project-tools'],'open');
    assert.equal(more.attrs['aria-expanded'],'true');
    assert.equal(m.button('Save WAV').hidden,true);
    assert.deepEqual(m.reads,[]);
    assert.deepEqual(m.attempts,[]);
    assert.deepEqual(m.prompts,[]);
    m.resize(1366);
    assert.deepEqual(m.labels(),normal);
    assert(original.every((b,i)=>m.tools.children[i]===b));
    assert.equal(m.tools.attrs['data-project-tools'],undefined);
    assert.equal(m.status.textContent,'Trial is ready');
  });
});

test('specialist, unlisted, guest and multi-project editors and older browsers keep their toolbar', async t=>{
  for (const options of [{app:'records'},{app:'fleet'},{app:'inventory'},{app:'other'},{guest:true},{multi:true},{hasObserver:false}]) {
    await t.test(JSON.stringify(options),async t=>{
      const m=await mount(t,options);
      assert(!m.observed && !m.button('More'));
      assert.deepEqual(m.labels(),options.guest?['Open','Save','Save as','Save WAV']:normal);
      assert.equal(Boolean(m.row),!options.guest && !options.multi);
    });
  }
});

test('width and pointer changes move Save without hidden focus and restore desktop order',async t=>{
  const m=await mount(t,{coarse:false});
  const save=m.button('Save'), more=m.button('More'), extra=m.button('Download');
  assert.equal(m.observed,m.view.element);
  m.resize(820);
  assert.deepEqual(m.labels(),normal);
  extra.focus();
  m.media.matches=true;
  m.media.dispatchEvent(new Event('change'));
  assert.equal(more.attrs['aria-expanded'],'true');
  assert.equal(document.activeElement,extra);
  assert.equal(extra.scrolled,'nearest');
  m.resize(0);
  assert.deepEqual(m.labels(),phone);
  assert(m.key('Escape',true));
  assert(m.key('Tab'));
  assert(!m.key('Escape'));
  assert.equal(document.activeElement,more);
  assert(m.key('Escape'));
  m.resize(1024);
  assert.equal(document.activeElement,save);
  assert.deepEqual(m.labels(),normal);
  m.media.matches=false;
  m.resize(720,250);
  assert.equal(document.activeElement,save);
  assert.equal(m.tools.style['--project-tools-limit'],'125px');
  m.resize(721);
  assert.equal(document.activeElement,save);
  assert.deepEqual(m.labels(),normal);
  m.view.dispose();
  assert(m.stopped);
  m.resize(390);
  assert.deepEqual(m.labels(),normal);
});

test('a late team tool keeps its listener and receives focus when its own dialog closes',async t=>{
  const m=await mount(t);
  m.resize(390);
  const launch=document.createElement('button'), modal=document.createElement('dialog');
  launch.textContent='Team projects';
  m.tools.append(launch);
  let opens=0;
  launch.addEventListener('click',()=>{opens++;m.view.element.append(modal);modal.showModal();});
  modal.addEventListener('close',()=>{modal.remove();launch.focus();});
  const more=m.button('More');
  await more.click();
  await launch.click();
  assert.equal(more.attrs['aria-expanded'],'true');
  m.resize(1366);
  m.resize(390);
  assert.equal(document.activeElement,modal);
  modal.close();
  assert.equal(document.activeElement,launch);
  assert.equal(more.attrs['aria-expanded'],'true');
  assert.equal(opens,1);
  assert(!m.key('Escape'));
  assert.equal(document.activeElement,more);
  await more.click();
  m.frame.focus();
  assert.equal(more.attrs['aria-expanded'],'false');
  assert.equal(document.activeElement,m.frame);
  assert.deepEqual(m.reads,[]);
  assert.deepEqual(m.attempts,[]);
});

test('the genuine project picker cancels cleanly and pending controls keep their lock', async t=>{
  const m=await mount(t);
  m.resize(390);
  const open=m.button('Open'), save=m.button('Save');
  await open.click();
  assert.deepEqual(m.reads,[null]);
  assert(open.disabled && save.disabled && m.frame.inert);
  assert.equal(document.activeElement.tag,'h2');
  await m.button('Cancel').click();
  assert(!open.disabled && !save.disabled && !m.frame.inert);
  assert.equal(document.activeElement,open);
  assert.deepEqual(m.attempts,[]);
  assert.deepEqual(m.records,[]);
});

test('invalid names, decline and stale revisions keep the draft, title and Save as recovery', async t=>{
  const m=await mount(t);
  m.resize(390);
  const save=m.button('Save'), more=m.button('More'), copy=m.button('Save as');
  m.edits=1;
  m.answer='  ';
  await save.click();
  assert.equal(document.activeElement,save);
  assert.match(m.status.textContent,/Enter a project name/);
  assert.equal(m.dirty.textContent,'Unsaved changes');
  assert.deepEqual(m.attempts,[]);
  await m.button('New').click();
  assert.equal(m.confirmations.length,1);
  assert.equal(m.newCount,0);
  m.answer='Practice';
  await save.click();
  assert.equal(m.records.at(-1).catalogTitle,'Practice');
  assert.equal(m.dirty.textContent,'');
  m.edits=2;
  m.failSave=true;
  await save.click();
  assert.equal(m.attempts.length,2);
  assert.equal(m.attempts[1].expectedRevision,m.attempts[0].id+'.1');
  assert.match(m.status.textContent,/Use Save as/);
  assert.equal(m.dirty.textContent,'Unsaved changes');
  await more.click();
  m.answer=null;
  await copy.click();
  assert.equal(document.activeElement,copy);
  assert.equal(more.attrs['aria-expanded'],'true');
  assert.equal(m.records.length,1);
  assert.equal(m.attempts.length,2);
  assert.match(m.status.textContent,/Use Save as/);
  m.failSave=false;
  m.answer='Practice copy';
  await copy.click();
  assert.equal(m.attempts.length,3);
  assert.equal(m.attempts[2].expectedRevision,null);
  assert.notEqual(m.attempts[2].id,m.attempts[0].id);
  assert.equal(m.records.at(-1).catalogTitle,'Practice copy');
  assert.equal(m.dirty.textContent,'');
});

test('invalid Files selection and cancellation preserve both status messages',async t=>{
  const m=await mount(t);
  m.resize(390);
  const opener=m.button('Open from My files');
  await m.button('More').click();
  m.pick='/invalid.txt';
  await opener.click();
  assert.match(m.status.textContent,/supported file/);
  assert.equal(document.activeElement,opener);
  m.pick=null;
  await opener.click();
  assert.match(m.status.textContent,/supported file/);
  assert.equal(document.activeElement,opener);
  assert.deepEqual(m.attempts,[]);
  assert.deepEqual(m.records,[]);
});

test('resize during save keeps keyboard focus in the toolbar and sends only one request',async t=>{
  const m=await mount(t);
  m.resize(390);
  const save=m.button('Save');
  m.answer='Slow save';
  let release;
  m.holdSave=new Promise(resolve=>{release=resolve;});
  await save.click();
  assert(save.disabled && m.frame.inert);
  await m.button('More').click();
  m.resize(1366);
  assert.equal(document.activeElement,m.tools);
  assert.deepEqual(m.labels(),normal);
  release();
  await settle();
  assert.equal(m.attempts.length,1);
  assert.equal(m.records.length,1);
  assert(!save.disabled && !m.frame.inert);
  assert.equal(document.activeElement,m.tools);
});

test('no extra permissions, bindings or writes when the current session expires',async t=>{
  const m=await mount(t);
  m.resize(390);
  m.valid=false;
  await m.button('More').click();
  await m.button('Open from My files').click();
  assert.deepEqual(m.attempts,[]);
  assert.deepEqual(m.reads,[]);
  assert.deepEqual(m.records,[]);
  assert.deepEqual(m.prompts,[]);
  assert.equal(m.status.textContent,'Trial is ready');
});

test('desktop Cancel returns focus to Open and preserves the original wide toolbar',async t=>{
  const m=await mount(t,{coarse:false});
  m.resize(1366);
  const open=m.button('Open');
  await open.click();
  assert.equal(document.activeElement.tag,'h2');
  assert(open.disabled);
  await m.button('Cancel').click();
  assert.equal(document.activeElement,open);
  assert(!open.disabled && open.isConnected);
  assert.deepEqual(m.labels(),normal);
  assert.deepEqual(m.reads,[null]);
  assert.deepEqual(m.records,[]);
  assert.deepEqual(m.attempts,[]);
});

test('a dialog or user that already moved focus keeps it after Cancel',async t=>{
  const m=await mount(t,{coarse:false});
  m.resize(1366);
  const elsewhere=document.createElement('button');
  document.body.append(elsewhere);
  await m.button('Open').click();
  const dialog=m.view.element.querySelector('dialog[open]');
  dialog.addEventListener('close',()=>elsewhere.focus());
  await m.button('Cancel').click();
  assert.equal(document.activeElement,elsewhere);
  assert(!m.button('Open').disabled);
  assert.deepEqual(m.attempts,[]);
});

test('a cancelled secondary action crossing into a collapsed layout restores More',async t=>{
  const m=await mount(t,{coarse:false});
  m.resize(1366);
  let release;
  m.answer=new Promise(resolve=>{release=resolve;});
  await m.button('Save as').click();
  assert.equal(document.activeElement,document.body);
  assert(m.button('Save as').disabled);
  m.resize(390);
  assert.equal(m.button('More').attrs['aria-expanded'],'false');
  release(null);
  await settle();
  assert.equal(document.activeElement,m.button('More'));
  assert.deepEqual(m.attempts,[]);
  assert.deepEqual(m.records,[]);
});

test('an expired session or detached toolbar never reclaims focus after cancelling',async t=>{
  for (const change of ['session','detached']) await t.test(change,async t=>{
    const m=await mount(t,{coarse:false});
    m.resize(1366);
    await m.button('Open').click();
    if (change==='session') m.valid=false;
    else m.tools.remove();
    await m.button('Cancel').click();
    assert.equal(document.activeElement,document.body);
    assert.deepEqual(m.attempts,[]);
    assert.deepEqual(m.records,[]);
  });
});
