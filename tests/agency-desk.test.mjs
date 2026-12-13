import assert from 'node:assert/strict';
import test from 'node:test';
import {installAgencyDesk} from '../assembly/viewer/agency-desk.mjs';

// A synthetic desk exercises the real shared controls. No browser, project,
// identities or service calls are required, including for save confirmations.
class NodeStub extends EventTarget {
  constructor(tag) {
    super();
    this.tag=tag;
    this.children=[];
    this.dataset={};
    this.value=this.textContent='';
    this.disabled=false;
  }
  setAttribute(key,value) {this[key]=value;}
  append(...nodes) {for(const n of nodes) n.parent=this;this.children.push(...nodes);}
  prepend(...nodes) {for(const n of nodes) n.parent=this;this.children.unshift(...nodes);}
  replaceChildren(...nodes) {this.children=[];this.append(...nodes);}
  remove() {this.parent.children=this.parent.children.filter(n=>n!==this);}
  showModal() {this.open=true;}
  close() {this.open=false;this.dispatchEvent(new Event('close'));}
  querySelector(selector) {
    const match=n=>selector.startsWith('.') ? n.className===selector.slice(1) :
      selector==='dialog[open]' ? n.tag==='dialog' && n.open : n.tag===selector;
    for (const child of this.children) {
      if (match(child)) return child;
      const result=child.querySelector(selector);
      if (result) return result;
    }
    return null;
  }
}
const agency=id=>({id,name:'Sample '+id,mode:'training'});
const submit=form=>form.onsubmit({preventDefault(){}});
function desk(t,replies) {
  const original={document:globalThis.document,Option:globalThis.Option,FormData:globalThis.FormData};
  t.after(()=>{
    for (const [key,value] of Object.entries(original)) {
      if (value===undefined) delete globalThis[key];
      else globalThis[key]=value;
    }
  });
  globalThis.document={createElement:tag=>new NodeStub(tag)};
  globalThis.Option=class extends NodeStub {
    constructor(text,value) {super('option');this.textContent=text;this.value=value;}
  };
  globalThis.FormData=class {
    constructor(form) {this.form=form;}
    *[Symbol.iterator]() {yield ['note',this.form.querySelector('input').value];}
  };
  const element=new NodeStub('main'),tools=new NodeStub('div');
  tools.className='binary-studio-tools';element.append(tools);
  const controller=new AbortController(),calls=[],renders=[];
  let valid=true;
  const context={valid:()=>valid,files:{async request(op,fields) {
    calls.push({op,...fields});
    const reply=replies.shift();
    if (reply===undefined) throw Error('Unexpected fixture request.');
    if (reply instanceof Error) throw reply;
    return reply;
  }}};
  installAgencyDesk({element},context,controller.signal,{
    title:'Sample desk',resource:'example',desks:'list',state:'read',
    render(body,state,{form,el,field}) {
      renders.push(state);
      body.append(el('p',state),form('Sample change','change',[field('Note','note')],data=>data));
    },
  });
  const find=tag=>element.querySelector(tag);
  return {
    calls,renders,open:()=>tools.querySelector('button').onclick(),
    expire:()=>{valid=false;},abort:()=>controller.abort(),
    get dialog(){return find('dialog');},
    get selector(){return find('select');},
    get status(){return find('output').textContent;},
    get refresh(){return find('nav').children.at(-1);},
    get body(){return find('section');},
    get form(){return find('form');},
    close:()=>find('nav').children.at(-2).onclick(),
    choose(id){const picker=find('select');picker.value=id;return picker.onchange();},
  };
}

test('list outage and empty access recover through fresh authorized discovery',async t=>{
  const d=desk(t,[Error('List unavailable'),[],[agency('A')],'First read']);
  await d.open();
  assert.equal(d.status,'List unavailable');
  assert.equal(d.refresh.textContent,'Try again');
  assert.equal(d.refresh.disabled,false);
  await d.refresh.onclick();
  assert.match(d.status,/No desk assigned/);
  assert.equal(d.refresh.textContent,'Check again');
  assert.equal(d.selector,null);
  await d.refresh.onclick();
  assert.equal(d.selector.value,'A');
  assert.equal(d.status,'');
  assert.equal(d.refresh.textContent,'Refresh');
  assert.deepEqual(d.calls,[...Array(3).fill({op:'list',resource:'example'}),{op:'read',resource:'example',agency:'A'}]);
  assert.deepEqual(d.renders,['First read']);
});

test('wait for an agency, hold the selection through a delayed read, then switch safely',async t=>{
  const slow=Promise.withResolvers();
  const d=desk(t,[[agency('A'),agency('B')],slow.promise,'B records','B refreshed','A refreshed']);
  await d.open();
  assert.equal(d.selector.value,'');
  assert.equal(d.refresh.disabled,true);
  assert.match(d.status,/Choose an agency/);
  assert.equal(d.calls.length,1);
  const loading=d.choose('A');
  assert.equal(d.selector.disabled,true);
  assert.equal(d.refresh.disabled,true);
  assert.equal(d.body.inert,true);
  await d.choose('B'); // queued event despite the disabled selector
  await d.refresh.onclick();
  assert.equal(d.selector.value,'A');
  assert.equal(d.calls.length,2);
  slow.resolve('A records');
  await loading;
  assert.equal(d.selector.disabled,false);
  const retired=d.form;
  const next=d.choose('B');
  assert.equal(d.form,null);
  await next;
  await d.refresh.onclick();
  assert.equal(d.selector.value,'B');
  assert.equal(d.body.querySelector('p').textContent,'B refreshed');
  await submit(retired);
  await d.choose('A');
  await submit(retired);
  assert.deepEqual(d.calls.map(c=>c.agency),[undefined,'A','B','B','A']);
  assert.ok(!d.calls.some(c=>c.op==='change'));
  await d.choose('');
  assert.equal(d.refresh.disabled,true);
  assert.equal(d.form,null);
  assert.equal(d.calls.length,5);
});

test('losing the session before a submission closes the desk and discards the request',async t=>{
  const d=desk(t,[[agency('A')],'Original']);
  await d.open();
  await d.choose('A');
  assert.equal(d.calls.length,2);
  d.expire();
  await submit(d.form);
  assert.equal(d.dialog,null);
  assert.equal(d.calls.length,2);
});

test('state retry clears the previous error without stale controls',async t=>{
  const d=desk(t,[[agency('A')],'Initial',Error('Read unavailable'),'Recovered']);
  await d.open();
  await d.refresh.onclick();
  assert.equal(d.form,null);
  assert.equal(d.status,'Read unavailable');
  assert.equal(d.refresh.disabled,false);
  await d.refresh.onclick();
  assert.equal(d.status,'');
  assert.equal(d.body.querySelector('p').textContent,'Recovered');
  assert.deepEqual(d.calls.slice(1).map(c=>c.agency),['A','A','A']);
});

test('confirmed save remains clear if its follow-up fails, retry reads only',async t=>{
  const saved=Promise.withResolvers();
  const d=desk(t,[[agency('A'),agency('B')],'Initial',saved.promise,Error('Read failed'),'Updated']);
  await d.open();
  await d.choose('A');
  const form=d.form;
  const note=form.querySelector('input');
  assert.equal(note.required,true);
  assert.equal(note.maxLength,1000);
  note.value='Synthetic note';
  const saving=submit(form);
  assert.equal(d.selector.disabled,true);
  await d.choose('B');
  await submit(form);
  assert.equal(d.calls.length,3);
  const sent=d.calls.at(-1);
  assert.equal(sent.agency,'A');
  assert.equal(sent.note,'Synthetic note');
  assert.equal(sent.resource,'example');
  assert.match(sent.target,/^[a-f0-9-]{36}$/);
  saved.resolve({ok:true});
  await saving;
  assert.match(d.status,/Sample change saved.*Refresh/);
  assert.equal(d.form,null);
  await submit(form);
  await d.refresh.onclick();
  assert.equal(d.status,'');
  assert.equal(d.body.querySelector('p').textContent,'Updated');
  assert.deepEqual(d.calls.map(c=>c.op),['list','read','change','read','read']);
  assert.equal(d.calls.at(-1).agency,'A');
});

test('failed submission retains the draft and reuses the nonce only for unchanged fields',async t=>{
  const d=desk(t,[[agency('A')],'Initial',Error('Retry later'),Error('Retry later'),{ok:true},'Final']);
  await d.open();
  const form=d.form;
  const note=form.querySelector('input');
  note.value='Original';
  await submit(form);
  assert.equal(d.status,'Retry later');
  assert.equal(d.form,form);
  assert.equal(note.value,'Original');
  await submit(form);
  note.value='Revised';
  await submit(form);
  assert.equal(d.calls[2].target,d.calls[3].target);
  assert.notEqual(d.calls[3].target,d.calls[4].target);
  assert.equal(d.status,'Sample change saved.');
  assert.deepEqual(d.calls.map(c=>c.op),['list','read','change','change','change','read']);
});

for(const action of ['close','abort','expire']) {
  test(action+' during discovery or read discards late results and any detached refresh',async t=>{
    for (const step of ['list','read']) {
      await t.test(step,async st=>{
        const slow=Promise.withResolvers();
        const d=desk(st,step==='list'?[slow.promise]:[[agency('A'),agency('B')],slow.promise]);
        let pending=d.open();
        if(step==='read'){await pending;pending=d.choose('A');}
        const refresh=d.refresh;
        d[action]();
        slow.resolve(step==='list'?[agency('A')]:'Late');
        await pending;
        await refresh.onclick();
        assert.equal(d.dialog,null);
        assert.deepEqual(d.renders,[]);
        assert.equal(d.calls.length,step==='list'?1:2);
      });
    }
  });
  test(action+' while saving prevents a late follow-up read or stale form replay',async t=>{
    const slow=Promise.withResolvers();
    const d=desk(t,[[agency('A')],'Original',slow.promise]);
    await d.open();
    const form=d.form;
    const pending=submit(form);
    d[action]();
    slow.resolve({ok:true});
    await pending;
    await submit(form);
    assert.equal(d.dialog,null);
    assert.deepEqual(d.renders,['Original']);
    assert.deepEqual(d.calls.map(c=>c.op),['list','read','change']);
  });
}
