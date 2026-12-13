import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';

const setup = readFileSync(new URL('../assembly/viewer/scoped-editor-storage.js', import.meta.url), 'utf8');
class Storage {
  getItem(key) { return this[key] ?? null; }
  setItem(key,value) { this[key] = String(value); }
  removeItem(key) { delete this[key]; }
}
function open({owner,id='1',guest=false,local,session,temporary}) {
  const window = {
    name:JSON.stringify({owner,guest,document:id}), parent:{}, frameElement:{webosGuestStorage:temporary},
    localStorage:local, sessionStorage:session, indexedDB:{cmp(){},open:name=>name},
  };
  vm.runInNewContext(setup,{window,crypto,Blob,atob,btoa,TextEncoder,TextDecoder,document:{documentElement:{dataset:{editor:'sewing-pattern-drafter'}}}});
  return window;
}

test('account vault is shared within the account and autosaves belong to individual windows', () => {
  const backing={local:new Storage(),session:new Storage()};
  const a=open({...backing,owner:'account-a'}), b=open({...backing,owner:'account-b'});
  const second=open({...backing,owner:'account-a',id:'2'});
  a.localStorage.setItem('library','sample'); a.localStorage.setItem('pdraft:autosave','private draft');
  assert.equal(second.localStorage.getItem('library'),'sample');
  assert.equal(second.localStorage.getItem('pdraft:autosave'),null);
  assert.equal(a.localStorage.length,2); assert.equal(b.localStorage.length,0);
  assert.notEqual(a.indexedDB.open('pdraft-autosave'),second.indexedDB.open('pdraft-autosave'));
  assert.equal(a.indexedDB.open('pdraft-library'),second.indexedDB.open('pdraft-library'));
  assert.notEqual(a.indexedDB.open('pdraft-library'),b.indexedDB.open('pdraft-library'));
  b.localStorage.clear(); assert.equal(a.localStorage.getItem('library'),'sample');
});
test('a guest can reopen a vault in the same session and leaves both browser stores empty', () => {
  const backing={local:new Storage(),session:new Storage()}, temporary={local:new Map(),session:new Map()};
  const options={...backing,owner:'guest-a',guest:true,temporary};
  const a=open(options);a.localStorage.setItem('novel','guest manuscript');
  assert.equal(open({...options,id:'2'}).localStorage.getItem('novel'),'guest manuscript');
  assert.equal(a.sessionStorage.getItem('novel'),null);assert.equal(a.indexedDB,undefined);
  assert.deepEqual(Object.keys(backing.local),[]);assert.deepEqual(Object.keys(backing.session),[]);
  assert.equal(open({...options,temporary:{local:new Map(),session:new Map()}}).localStorage.length,0);
  assert.equal(open({...backing,owner:'account-a'}).localStorage.getItem('novel'),null);
});

test('JSON project rejects bad imports before replacement and acknowledges the captured edit',async () => {
  const window=open({owner:'review',local:new Storage(),session:new Storage()});
  let change;
  window.mountJsonProject({app:'example',version:1,async prepare(doc) {
    if(doc && !Array.isArray(doc.rows)) throw Error('Invalid rows');
    return {activate(fn){change=fn;},snapshot(){return {rows:[]};}};
  }});
  const project=window.webosProject;
  await project.startSession({kind:'guest'});
  const first=project.project_identity();
  change();
  const snapshot=await project.project_snapshot();
  change();
  assert.equal(project.project_saved(snapshot.revision),false);
  for(const source of ['{}','{"app":"example","version":1}']) {
    await assert.rejects(project.open_project('example',new TextEncoder().encode(source)),/Invalid/);
    assert.equal(project.project_identity(),first);
    assert.equal(project.project_dirty(),true);
  }
  await project.open_project('example',snapshot.bytes);
  assert.equal(project.project_identity(),first);
  assert.equal(project.project_dirty(),false);
  await project.import_project(snapshot.bytes);
  assert.equal(project.project_identity(),first);
  assert.equal(project.project_dirty(),true);
  await project.new_project();
  assert.notEqual(project.project_identity(),first);
  assert.equal(project.project_dirty(),false);
});

test('attached files round trip exact binary content and reject missing, changed or extra bytes', async()=>{
  const {projectAttachments:codec}=open({owner:'owner',local:new Storage(),session:new Storage()});
  const refs=[{path:'docs/receipt',size:3,type:'text/plain'}];
  const blob=new Blob([new Uint8Array([0,200,255])]);
  const packed=await codec.pack(refs,()=>blob);
  assert.deepEqual(new Uint8Array(await codec.unpack(refs,packed).get(refs[0].path).arrayBuffer()),new Uint8Array([0,200,255]));
  assert.throws(()=>codec.unpack(refs,{}),/Invalid/);
  assert.throws(()=>codec.unpack(refs,{'docs/receipt':'YQ=='}),/Invalid/);
  assert.throws(()=>codec.unpack([],packed),/Invalid/);
  await assert.rejects(codec.pack(refs,()=>null),/Missing/);
});

test('candidate native frames isolate temporary storage and preserve the active document on import failure',async()=>{
  const frames=[];
  const window={name:'{"owner":"account","document":"1"}',parent:{},indexedDB:{cmp(){}},localStorage:new Storage(),sessionStorage:new Storage()};
  const document={documentElement:{dataset:{editor:'timer'}},createElement:()=>({dataset:{},contentWindow:{},remove(){this.removed=true;}}),
    body:{append(frame){frames.push(frame);if(frames.length!==3)frame.initializeProjectStorage(frame.contentWindow);
      frame.contentWindow.prepareWebOSProject=async(doc)=>{if(doc?.invalid)throw Error('Invalid file');return {activate(){},snapshot(){return {};} };};frame.onload();}}};
  vm.runInNewContext(setup,{window,document,crypto,Blob,TextEncoder,TextDecoder,atob,btoa});
  window.mountFramedJsonProject({app:'timer',version:1,url:'native.html'});
  await window.webosProject.startSession({owner:'account'});
  const active=frames[0];active.contentWindow.localStorage.setItem('work','hours');
  assert.equal(active.hidden,false);
  await assert.rejects(window.webosProject.open_project('other',new TextEncoder().encode('{"app":"timer","version":1,"invalid":true}')),/Invalid/);
  assert.equal(frames[1].removed,true);assert.equal(active.removed,undefined);
  assert.equal(frames[1].contentWindow.localStorage.getItem('work'),null);
  assert.equal(active.contentWindow.localStorage.getItem('work'),'hours');
  assert.equal(active.contentWindow.sessionStorage.length,0);
  await assert.rejects(window.webosProject.open_project('missing-setup',new TextEncoder().encode('{"app":"timer","version":1}')),/storage did not initialize/);
  assert.equal(frames[2].removed,true);
});


test('a discarded draft leaves untouched bytes and a committed edit stays dirty', async () => {
  const w=open({owner:'practice',local:new Storage(),session:new Storage()});
  let pending=false, change, committed='north';
  w.mountJsonProject({app:'practice',version:1,async prepare(){
    return {
      activate(fn,host){change=fn;assert.equal(host.tracksPendingEdits,true);},
      hasPendingEdits(){return pending;},
      snapshot(){if(pending)throw Error('Finish editing first');return {committed};},
    };
  }});
  const project=w.webosProject;
  await project.startSession({});
  const initial=await project.project_snapshot();
  pending=true;
  assert.equal(project.project_dirty(),true);
  await assert.rejects(project.project_snapshot(),/Finish editing first/);
  pending=false;
  assert.equal(project.project_dirty(),false);
  assert.deepEqual(await project.project_snapshot(),initial);
  committed='south';change();
  pending=true;pending=false;
  assert.equal(project.project_dirty(),true);
  const second=await project.project_snapshot();
  assert.notEqual(second.revision,initial.revision);
  assert.equal(project.project_saved(initial.revision),false);
  assert.equal(project.project_saved(second.revision),true);
});

test('a draft created during save remains guarded until cancelled or committed', async () => {
  const w=open({owner:'practice',local:new Storage(),session:new Storage()});
  let card;
  w.mountJsonProject({app:'practice',version:1,async prepare(){
    return card={pending:false,activate(fn){this.commit=fn;},
      hasPendingEdits(){return this.pending;},snapshot(){return {};}};
  }});
  const p=w.webosProject;
  await p.startSession({});
  card.commit();
  const inflight=await p.project_snapshot();
  card.pending=true;
  assert.equal(p.project_saved(inflight.revision),false);
  assert.equal(p.project_dirty(),true);
  card.pending=false;
  assert.equal(p.project_dirty(),false);
  card.pending=true;card.commit();card.pending=false;
  assert.equal(p.project_saved(inflight.revision),false);
  const old=card;
  await p.new_project();
  old.pending=true;old.commit();
  assert.equal(p.project_dirty(),false);
});

test('ordinary JSON editors keep their original activation and revision protocol', async () => {
  const w=open({owner:'practice',local:new Storage(),session:new Storage()});
  let change;
  w.mountJsonProject({app:'practice',version:1,async prepare(){
    return {activate(fn){assert.equal(arguments.length,1);change=fn;},snapshot(){return {};}};
  }});
  const p=w.webosProject;
  await p.startSession({});
  change();
  assert.equal(p.project_dirty(),true);
  assert.equal(p.project_saved((await p.project_snapshot()).revision),true);
  assert.equal(p.project_dirty(),false);
});

// A small document double for the parent host. Native browser rehearsals
// exercise the real controls and dialog transitions in each editor.
function formHarness(app = 'point-of-sale') {
  function page() {
    const listeners = new Map(), panels = [];
    return {
      panels, listeners, observer:null,
      documentElement:{dataset:{editor:app}},
      querySelectorAll:selector => panels.filter(p => selector.startsWith(p.kind)),
      addEventListener(type,fn,capture){ assert.equal(capture,true);listeners.set(type,fn); },
      removeEventListener(type,fn,capture){ assert.equal(capture,true);assert.equal(fn,listeners.get(type));listeners.delete(type); },
      show(kind = app === 'accounting' ? '.drawer' : '.modal-panel') {
        const fields = [];
        const dialog = {
          kind, nodeType:1,
          matches:()=>false,
          closest:selector => selector === '.modal-root.closing' ? dialog.closing : selector.startsWith(kind) ? dialog : null,
          querySelectorAll:() => fields,
          close:() => panels.splice(panels.indexOf(dialog),1),
          field(value = '',type = 'text') {
            const field = {
              nodeType:1, value, defaultValue:'', checked:false, type,
              matches:selector => selector==='button' ? type==='toggle'
                : selector.startsWith('input:is') ? selector.includes('[type="'+type+'"]') : true,
              closest:selector => selector.startsWith('input,') ? field : dialog.closest(selector),
              querySelectorAll:()=>[],
              getAttribute:()=>field.value,
              emit(type='input'){ listeners.get(type)?.({target:field,type}); },
            };
            fields.push(field);
            thisPage.observer?.([{addedNodes:[field]}]);
            return field;
          },
        };
        const thisPage=this;
        panels.push(dialog);
        return dialog;
      },
    };
  }
  const document=page(), frames=[];
  let commit, calls=0, reply=()=>({items:1});
  const model={activate(fn){commit=fn;},snapshot(){calls++;return reply();}};
  document.createElement=()=>({dataset:{},contentDocument:page(),contentWindow:{},remove(){this.removed=true;}});
  document.body={append(frame) {
    frames.push(frame);
    frame.initializeProjectStorage(frame.contentWindow);
    frame.contentWindow.prepareWebOSProject=async()=>model;
    frame.onload();
  }};
  class MutationObserver {
    constructor(fn){this.fn=fn;}
    observe(doc){this.doc=doc;doc.observer=this.fn;}
    disconnect(){this.doc.observer=null;}
  }
  const window={name:'{"owner":"test","document":"1"}',parent:{},indexedDB:{cmp(){}},localStorage:new Storage(),sessionStorage:new Storage()};
  vm.runInNewContext(setup,{window,document,MutationObserver,crypto,TextEncoder,TextDecoder,Blob,atob,btoa});
  if (app==='point-of-sale' || Object.hasOwn(personalForms, app)) window.mountJsonProject({app,version:1,prepare:async()=>model});
  else window.mountFramedJsonProject({app,version:1,url:'native.html'});
  return {p:window.webosProject,commit:()=>commit(),setReply:fn=>{reply=fn;},calls:()=>calls,
    doc:()=>frames.at(-1)?.contentDocument??document};
}

for (const app of ['accounting','invoicing','contracts','point-of-sale','cap-table']) {
  test(app+' protects a changed form, and reversion or Cancel clears only the form guard',async()=>{
    const {p,doc,calls,commit}=formHarness(app);
    await p.startSession({});
    const original=await p.project_snapshot();
    const form=doc().show(), field=form.field('original');
    assert.equal(p.project_dirty(),false);
    field.emit('focusin');
    field.value='pending';field.emit();
    assert.equal(p.project_dirty(),true);
    await assert.rejects(p.project_snapshot(),/Finish or cancel the open form/);
    assert.equal(calls(),1);
    field.value='original';field.emit();
    assert.equal(p.project_dirty(),false);
    assert.deepEqual(await p.project_snapshot(),original);
    field.value='pending';field.emit('change');
    form.close();
    assert.equal(p.project_dirty(),false);
    commit();
    const changed=await p.project_snapshot();
    assert.notEqual(changed.revision,original.revision);
    const other=doc().show(), next=other.field();
    next.value='unfinished';next.emit();
    await assert.rejects(p.project_snapshot(),/Finish or cancel/);
    assert.equal(calls(),3);
    other.close();
    assert.equal(p.project_dirty(),true);
    assert.deepEqual(await p.project_snapshot(),changed);
    assert.equal(p.project_saved(changed.revision),true);
  });
}

test('a nested confirmation keeps the edited underlying form guarded until native dismissal',async()=>{
  const {p,doc}=formHarness();
  await p.startSession({});
  const modal=doc().show(), field=modal.field('', 'checkbox');
  field.checked=true;field.emit('change');
  const confirmation=doc().show();
  assert.equal(p.project_dirty(),true);
  confirmation.closing=true;
  assert.equal(p.project_dirty(),true);
  field.checked=false;field.emit('change');
  assert.equal(p.project_dirty(),false);
  const toggle=modal.field('true','toggle');
  toggle.value='false';toggle.emit('click');
  assert.equal(p.project_dirty(),true);
  modal.closing=true;
  assert.equal(p.project_dirty(),false);
});

test('unrelated dialogs, search fields, untouched inputs and other apps never enable a guard',async()=>{
  for (const app of ['accounting','point-of-sale','other']) {
    const {p,doc}=formHarness(app);
    await p.startSession({});
    const modal=doc().show();
    modal.field('unchanged').emit('focusin');
    const search=modal.field('','search');
    search.value='query';search.emit();
    const external=doc().show('.filters').field();
    external.value='active';external.emit();
    assert.equal(p.project_dirty(),false);
    if (app==='other') assert.equal(doc().listeners.size,0);
  }
});

test('an edit during snapshot or after sending is protected, and a replaced frame cannot affect its successor',async()=>{
  const {p,doc,commit,setReply}=formHarness('contracts');
  await p.startSession({});
  const old=doc(), form=old.show(), field=form.field();
  commit();
  const sent=await p.project_snapshot();
  let finish;
  setReply(()=>new Promise(resolve=>{finish=resolve;}));
  const saving=p.project_snapshot();
  field.value='now pending';field.emit();
  finish({});
  await assert.rejects(saving,/Finish or cancel/);
  assert.equal(p.project_saved(sent.revision),false);
  field.value='';field.emit();
  assert.equal(p.project_dirty(),false);
  field.value='later';field.emit();
  commit();
  form.close();
  assert.equal(p.project_saved(sent.revision),false);
  await p.new_project();
  assert.notEqual(doc(),old);
  assert.equal(old.listeners.size,0);
  assert.equal(old.observer,null);
  old.show().field().emit();
  assert.equal(p.project_dirty(),false);
});

const personalForms = {
  'field-service':'form.doc-form:has(.client-name-grid)',
  'property-management':'form.rn-form:has(input[name="parcelReference"])',
  childcare:'dialog.dialog[open]:has(.color-pick[role="radiogroup"])',
  hiring:'.modal[role="dialog"]:has(#job-title)',
};

for (const [app, panel] of Object.entries(personalForms)) {
  test(app + ' protects the active form and ignores a search, Cancel or reverted value', async () => {
    const {p,doc,calls,commit}=formHarness(app);
    await p.startSession({});
    const initial=await p.project_snapshot();
    const filter=doc().show('.filters').field();
    filter.value='search outside a form'; filter.emit();
    const form=doc().show(panel);
    const search=form.field('', 'search');
    search.value='search inside the form'; search.emit();
    const field=form.field('original');
    field.emit('focusin');
    assert.equal(p.project_dirty(),false);
    field.value='unsubmitted'; field.emit();
    assert.equal(p.project_dirty(),true);
    await assert.rejects(p.project_snapshot(),/Finish or cancel the open form/);
    assert.equal(calls(),1);
    const confirmation=doc().show('.confirmation');
    assert.equal(p.project_dirty(),true);
    confirmation.close();
    field.value='original'; field.emit();
    assert.equal(p.project_dirty(),false);
    assert.deepEqual(await p.project_snapshot(),initial);
    const choice=form.field('true','toggle');
    choice.value='false'; choice.emit('click');
    assert.equal(p.project_dirty(),true);
    choice.value='true'; choice.emit('click');
    assert.equal(p.project_dirty(),false);
    field.value='unfinished'; field.emit('change');
    form.close();
    assert.equal(p.project_dirty(),false);
    commit();
    const applied=await p.project_snapshot();
    const other=doc().show(panel), second=other.field();
    second.value='pending'; second.emit();
    await assert.rejects(p.project_snapshot(),/Finish or cancel/);
    other.close();
    assert.equal(p.project_dirty(),true);
    assert.deepEqual(await p.project_snapshot(),applied);
    assert.equal(p.project_saved(applied.revision),true);
  });
  test(app + ' refuses a concurrent draft and never clears a later edit on acknowledgment', async () => {
    const {p,doc,commit,setReply}=formHarness(app);
    await p.startSession({});
    commit();
    const first=await p.project_snapshot(), form=doc().show(panel), field=form.field('');
    let finish;
    setReply(()=>new Promise(accept=>{finish=accept;}));
    const preparing=p.project_snapshot();
    field.value='new draft'; field.emit();
    finish({items:1});
    await assert.rejects(preparing,/Finish or cancel/);
    assert.equal(p.project_saved(first.revision),false);
    assert.equal(p.project_dirty(),true);
    field.value=''; field.emit();
    assert.equal(p.project_dirty(),false);
    commit();
    form.close();
    assert.equal(p.project_saved(first.revision),false);
    assert.equal(p.project_dirty(),true);
  });
}

test('Workspace Wiki uses its native pending edit checks without the shared form watcher', async () => {
  const {p,doc}=formHarness('workspace-wiki');
  await p.startSession({});
  assert.equal(doc().listeners.size,0);
  assert.equal(doc().observer,null);
});
