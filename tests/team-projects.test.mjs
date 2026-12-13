import assert from 'node:assert/strict';
import test from 'node:test';
import {installTeamProjects} from '../assembly/viewer/team-projects.mjs';

test('a project toolbar is installed only after the owning app confirms current team access',async t=>{
  const buttons=[],requests=[];
  let valid=true,reply=async()=>({});
  globalThis.document={createElement:()=>({addEventListener(){}})};
  t.after(()=>delete globalThis.document);
  const studio={element:{querySelector:()=>({append:button=>buttons.push(button)})}};
  const context={valid:()=>valid,files:{request:async(op,payload)=>{
    requests.push([op,payload]);return reply();
  }}};
  const app={id:'records',extension:'.records'};
  const signal=new AbortController().signal;
  reply=async()=>{throw Object.assign(Error('Denied'),{status:403});};
  await assert.rejects(installTeamProjects(studio,context,signal,app),{status:403});
  reply=async()=>{valid=false;return {};};
  await assert.rejects(installTeamProjects(studio,context,signal,app),{name:'AbortError'});
  assert.deepEqual(buttons,[]);
  valid=true;reply=async()=>({});
  await installTeamProjects(studio,context,signal,app);
  assert.equal(buttons[0].textContent,'Team projects');
  assert.deepEqual(requests,Array.from({length:3},()=>['team-list',{resource:'records'}]));
});

// Only the controls used by the shared dialog. Events and all storage responses
// are local so the tests cannot exercise any real team membership or project.
class Control extends EventTarget {
  constructor(tag,text='') {
    super();
    Object.assign(this,{tag,text,children:[],style:{},inert:false,disabled:false,value:''});
  }
  get textContent() {return this.text+this.children.map(c=>c.textContent).join('');}
  set textContent(text) {this.replaceChildren();this.text=text;}
  append(...nodes) {
    for (const node of nodes) {
      if (this.tag==='select' && !this.children.length) this.value=node.value;
      this.children.push(node);node.parent=this;
    }
  }
  replaceChildren(...nodes) {
    for (const child of this.children) child.parent=null;
    this.children=[];this.text='';this.append(...nodes);
  }
  setAttribute(key,value) {this[key]=value;}
  nodes() {return [this,...this.children.flatMap(c=>c.nodes())];}
  contains(node) {return this.nodes().includes(node);}
  querySelector(selector) {return this.nodes().find(n=>'.'+n.className===selector);}
  showModal() {this.open=true;}
  close() {this.open=false;this.dispatchEvent(new Event('close'));}
  remove() {this.parent.children=this.parent.children.filter(c=>c!==this);this.parent=null;}
  focus() {}
  click() {
    for (let n=this;n;n=n.parent) assert(!n.disabled && !n.inert,'Control is unavailable');
    this.dispatchEvent(new Event('click'));this.onclick?.();
  }
}

const tick=()=>new Promise(resolve=>setImmediate(resolve));
const refresh='Refresh team projects', share='Share saved project', revoke='Revoke project access';
const worker='Worker account ID', add='Add worker to business', remove='Remove worker from business';
const companies=[{id:'A',name:'East',role:'manager'},{id:'B',name:'West',role:'manager'}];
const change=(select,id)=>{select.value=id;select.onchange();};

async function fixture(t,{app='crm',catalog=true,managed=companies}={}) {
  const root=new Control('section'), toolbar=new Control('div'), controller=new AbortController();
  toolbar.className='binary-studio-tools';root.append(toolbar);
  globalThis.document={createElement:tag=>new Control(tag)};
  globalThis.Option=class extends Control {
    constructor(text,value) {super('option',text);this.value=value;}
  };
  t.after(()=>{controller.abort();delete globalThis.document;delete globalThis.Option;});
  const one=(tag,text)=>{
    const matches=root.nodes().filter(n=>n.tag===tag && n.text===text);
    assert.equal(matches.length,1,tag+' '+text);
    return matches[0];
  };
  const state={
    valid:true,root,controller,requests:[],writes:[],handle:{},businesses:managed,projects:[],copy:null,
    binding:{...(catalog?{project:'original',title:'Book'}:{path:'Book.records'}),dirty:false,acceptedRevision:'original.1'},
    button:name=>one('button',name), field:name=>one('label',name+' ').children[0],
    click:async name=>{one('button',name).click();await tick();},
    change:async id=>{change(state.field('Business'),id);await tick();},
  };
  const context={owner:'local-owner',valid:()=>state.valid,files:{
    async request(operation,payload) {
      const call=[operation,structuredClone(payload)];
      state.requests.push(call);
      if (!['team-list','team-app-copy','team-copy','team-app-grants','team-grants'].includes(operation)) state.writes.push(call);
      if (state.handle[operation]) return state.handle[operation](payload);
      switch(operation) {
        case 'team-list':return {businesses:state.businesses,projects:state.projects};
        case 'team-copy':case 'team-app-copy':return {copy:state.copy};
        case 'team-grants':case 'team-app-grants':return {grants:[{worker:'grant-'+payload.business,permission:'edit'}]};
        case 'team-member':return {invited:true};
        case 'team-app-share':case 'team-share':return {project:'original'};
        default:throw Error('Unexpected test operation '+operation);
      }
    },
  }};
  const studio={element:root,inspect:()=>({...state.binding})};
  await installTeamProjects(studio,context,controller.signal,{id:app,extension:'.records'});
  await state.click('Team projects');
  return state;
}

function noManagement(state) {
  assert.doesNotMatch(state.root.textContent,/grant-|Worker account ID|Share saved project|Revoke project access|Confirm removal/);
}
function readOnlyRecovery(state) {
  noManagement(state);
  assert.deepEqual(state.root.nodes().filter(n=>n.tag==='button').map(n=>n.text),['Team projects',refresh,'Close']);
}

for (const [app,operation] of [['crm','team-list'],['accounting','team-app-copy'],['records','team-app-grants']]) {
  test(app+' clears previous fields before slow '+operation+', fails closed and reloads only the selected business',async t=>{
    const f=await fixture(t,{app});
    assert.equal(f.field('Business').value,'A');
    assert.match(f.root.textContent,/grant-A/);
    f.field(worker).value='typed-for-A';f.field('Permission').value='edit';
    const old=[add,remove,share,revoke].map(f.button), selector=f.field('Business');
    const slow=Promise.withResolvers();
    f.handle[operation]=()=>slow.promise;
    change(selector,'B');
    noManagement(f);
    await tick();
    assert.equal(f.requests.at(-1)[0],operation);
    assert.match(f.root.textContent,/Loading/);
    change(selector,'A'); // a detached selector cannot change the requested business
    slow.reject(Error('List temporarily unavailable'));await tick();
    readOnlyRecovery(f);
    assert.match(f.root.textContent,/List temporarily unavailable/);
    old.forEach(button=>button.onclick());await tick();
    assert.deepEqual(f.writes,[]);
    delete f.handle[operation];
    await f.click(refresh);
    assert.equal(f.field('Business').value,'B');
    assert.equal(f.field(worker).value,'');
    assert.equal(f.field('Permission').value,'read');
    assert.match(f.root.textContent,/grant-B/);
    assert.doesNotMatch(f.root.textContent,/grant-A/);
    old.forEach(button=>button.onclick());await tick();
    assert.deepEqual(f.writes,[]);
    f.field(worker).value=' typed-for-B ';
    await f.click(share);
    assert.deepEqual(f.writes,[['team-app-share',{resource:app,item:'original',business:'B',
      revision:'original.1',worker:'typed-for-B',permission:'read'}]]);
  });
}

test('an unprocessed selector change cannot redirect membership, share or revoke',async t=>{
  const f=await fixture(t);
  for (const label of [add,remove,share,revoke]) {
    f.field(worker).value='worker-A';
    f.field('Business').value='B';
    await f.click(label);
    readOnlyRecovery(f);
    assert.match(f.root.textContent,/Review the project permissions/);
    await f.click(refresh);
    assert.equal(f.field('Business').value,'A');
  }
  assert.deepEqual(f.writes,[]);
});

test('role loss never silently selects a different manager business',async t=>{
  const f=await fixture(t);
  f.businesses=[companies[0],{...companies[1],role:'worker'}];
  await f.change('B');
  noManagement(f);
  assert.match(f.root.textContent,/no longer manage/);
  assert.equal(f.field('Business').value,'');
  assert.equal(f.requests.filter(([op])=>op==='team-app-grants').length,1);
  await f.change('A');
  assert.equal(f.field('Business').value,'A');
  f.businesses=[];await f.click(refresh);
  noManagement(f);
  assert.doesNotMatch(f.root.textContent,/Manage access/);
  assert.deepEqual(f.writes,[]);
});

test('removal confirmation survives duplicate names, cancel drops the old intent',async t=>{
  const f=await fixture(t,{managed:companies.map(b=>({...b,name:'Same'}))});
  assert.deepEqual(f.field('Business').children.map(n=>n.text),['Same · A','Same · B']);
  f.field(worker).value='old-worker';await f.click(remove);
  assert.match(f.root.textContent,/Remove old-worker .* Same · A\?/);
  const confirm=f.button('Confirm removal');
  await f.click('Cancel');await f.change('B');
  confirm.onclick();await tick();
  assert.deepEqual(f.writes,[]);
  f.field(worker).value='new-worker';await f.click(remove);
  assert.match(f.root.textContent,/Remove new-worker .* Same · B\?/);
  await f.click('Confirm removal');
  assert.deepEqual(f.writes,[['team-member',{resource:'crm',business:'B',worker:'new-worker',active:false}]]);
});

test('busy membership changes pin the selector and block duplicate clicks',async t=>{
  const f=await fixture(t), pending=Promise.withResolvers();
  f.handle['team-member']=()=>pending.promise;
  const select=f.field('Business'),invite=f.button(add);
  f.field(worker).value='member-A';invite.click();
  assert.equal(select.disabled,true);
  change(select,'B');invite.onclick();f.button(share).onclick();
  assert.equal(select.value,'A');
  pending.resolve({invited:true});await tick();
  assert.equal(select.disabled,false);
  assert.equal(select.value,'A');
  assert.match(f.root.textContent,/Invitation sent/);
  assert.deepEqual(f.writes,[['team-member',{resource:'crm',business:'A',worker:'member-A',active:true}]]);
});

test('file-backed revoke succeeded but following list failed, refresh does not replay revoke',async t=>{
  const f=await fixture(t,{app:'records',catalog:false});
  await f.change('B');
  f.handle['team-list']=()=>{throw Error('Offline');};
  await f.click(revoke);
  readOnlyRecovery(f);
  assert.match(f.root.textContent,/Project access revoked.*Files.*Offline/);
  assert.doesNotMatch(f.root.textContent,/not confirmed/);
  delete f.handle['team-list'];await f.click(refresh);
  assert.equal(f.field('Business').value,'B');
  assert.deepEqual(f.writes,[['team-share',{resource:'records',path:'Book.records',business:'B',
    revision:'original.1',worker:'grant-B',permission:'none'}]]);
});

test('a failed write never becomes a retry button, including permission or revision failure',async t=>{
  const f=await fixture(t);
  for (const [code,message] of [[403,/Access refused/],[409,/revision changed/],[0,/Offline/]]) {
    f.field(worker).value='worker-A';
    f.handle['team-app-share']=()=>{throw Object.assign(Error('Offline'),{status:code});};
    const before=f.writes.length;
    await f.click(share);
    readOnlyRecovery(f);
    assert.match(f.root.textContent,message);assert.match(f.root.textContent,/not confirmed/);
    await f.click(refresh);
    assert.equal(f.writes.length,before+1);
    assert.equal(f.field(worker).value,'');
  }
});

test('a late read cannot update a replacement dialog or continue fetching for a closed one',async t=>{
  const f=await fixture(t), wait=Promise.withResolvers();
  f.handle['team-list']=()=>wait.promise;
  await f.change('B');await f.click('Close');
  delete f.handle['team-list'];await f.click('Team projects');
  const count=f.requests.length;
  wait.resolve({businesses:companies,projects:[]});await tick();
  assert.equal(f.requests.length,count);
  assert.equal(f.field('Business').value,'A');
  assert.match(f.root.textContent,/grant-A/);
  assert.deepEqual(f.writes,[]);
});

test('closing during a write blocks reopen until settlement and avoids a late refresh',async t=>{
  const f=await fixture(t), pending=Promise.withResolvers();
  f.handle['team-app-share']=()=>pending.promise;
  f.field(worker).value='member-A';await f.click(share);
  const count=f.requests.length;
  await f.click('Close');
  assert.equal(f.button('Team projects').disabled,true);
  pending.resolve({});await tick();
  assert.equal(f.requests.length,count);
  await f.click('Team projects');
  assert.equal(f.writes.length,1);
});

test('expired context clears private controls and late responses cannot restore them',async t=>{
  const f=await fixture(t), wait=Promise.withResolvers();
  f.handle['team-app-grants']=()=>wait.promise;
  await f.change('B');f.valid=false;
  wait.resolve({grants:[{worker:'private-worker',permission:'edit'}]});await tick();
  assert.equal(f.root.textContent,'Team projects');
  assert.equal(f.button('Team projects').disabled,true);
  assert.deepEqual(f.writes,[]);
});

test('abort cancels the dialog even during pending confirmation',async t=>{
  const f=await fixture(t);
  f.field(worker).value='member-A';await f.click(remove);
  const confirm=f.button('Confirm removal');
  f.controller.abort();confirm.onclick();await tick();
  assert.equal(f.root.textContent,'Team projects');assert.deepEqual(f.writes,[]);
});

test('dirty projects and a late binding change cannot authorize a grant',async t=>{
  const f=await fixture(t);
  f.binding.dirty=true;await f.click(share);
  assert.match(f.root.textContent,/Save or reopen/);
  await f.click(refresh);assert.match(f.root.textContent,/Open a saved project/);
  f.binding.dirty=false;
  const wait=Promise.withResolvers();
  f.handle['team-app-grants']=()=>wait.promise;
  await f.click(refresh);
  f.binding.acceptedRevision='original.2';wait.resolve({grants:[]});await tick();
  readOnlyRecovery(f);assert.match(f.root.textContent,/Save or reopen/);
  assert.deepEqual(f.writes,[]);
});

test('401 removes the account ID and grants, and recovery reads the new list only',async t=>{
  const f=await fixture(t);
  assert.match(f.root.textContent,/local-owner/);
  f.handle['team-list']=()=>{throw Object.assign(Error('Expired'),{status:401});};
  await f.change('B');
  readOnlyRecovery(f);
  assert.match(f.root.textContent,/Sign in again/);assert.doesNotMatch(f.root.textContent,/local-owner/);
  delete f.handle['team-list'];await f.click(refresh);
  assert.match(f.root.textContent,/local-owner/);assert.match(f.root.textContent,/grant-B/);
  assert.deepEqual(f.writes,[]);
});

test('loss of session at the point of confirmation prevents sending',async t=>{
  const f=await fixture(t);
  f.field(worker).value='member-A';await f.click(remove);
  f.valid=false;await f.click('Confirm removal');
  assert.equal(f.root.textContent,'Team projects');
  assert.deepEqual(f.writes,[]);
});

test('failed first dialog read offers a fresh read with no business preselected by stale input',async t=>{
  const f=await fixture(t);
  await f.change('B');await f.click('Close');
  f.handle['team-list']=()=>{throw Error('Offline');};
  await f.click('Team projects');readOnlyRecovery(f);
  delete f.handle['team-list'];f.businesses=[companies[1]];
  await f.click(refresh);
  assert.equal(f.field('Business').value,'B');
  assert.equal(f.field(worker).value,'');assert.deepEqual(f.writes,[]);
});

test('business creation resets the worker and loads the returned company scope',async t=>{
  const f=await fixture(t);
  f.handle['team-create']=({business,name})=>{
    f.businesses=[...companies,{id:business,name,role:'manager'}];
    return {business};
  };
  f.field(worker).value='worker-A';f.field('Business name').value=' New ';
  await f.click('Create business');
  assert.equal(f.writes.length,1);
  const [op,fields]=f.writes[0];
  assert.equal(op,'team-create');assert.equal(fields.name,'New');assert.equal(fields.resource,'crm');
  assert.equal(f.field('Business').value,fields.business);
  assert.equal(f.field(worker).value,'');
  assert.equal(f.requests.at(-1)[1].business,fields.business);
});

test('the project copy shows its own business and preserves the revision and permission checks',async t=>{
  const f=await fixture(t);
  f.copy={business:'B',project:'copy-source',name:'Project copy',baseRevision:'base.3',permission:'read'};
  await f.click(refresh);
  assert.match(f.root.textContent,/West · Project copy/);
  assert.doesNotMatch(f.root.textContent,/Share saved project|Submit saved changes|grant-/);
  f.copy.permission='edit';await f.click(refresh);
  f.handle['team-app-submit']=()=>({acceptedRevision:'base.4'});
  await f.click('Submit saved changes');
  assert.deepEqual(f.writes,[['team-app-submit',{resource:'crm',item:'original',business:'B',
    project:'copy-source',revision:'original.1',baseRevision:'base.3'}]]);
  assert.match(f.root.textContent,/accepted revision base.4/);
});

test('saving a shared copy preserves the project business and the same request ID on a repeated click',async t=>{
  const f=await fixture(t);
  f.projects=[{business:'B',name:'Shared',permission:'read',project:'source',catalog:true}];
  await f.click(refresh);
  assert.match(f.root.textContent,/West · Shared · Can read/);
  f.handle['team-app-take']=()=>({item:'copy'});
  await f.click('Save working copy');
  assert.match(f.root.textContent,/Saved Shared working copy/);
  assert.equal(f.writes.length,1);
  const [op,fields]=f.writes[0];
  assert.equal(op,'team-app-take');assert.equal(fields.business,'B');assert.equal(fields.project,'source');
  assert.ok(fields.requestId);
  await f.click('Save working copy');
  assert.deepEqual(f.writes[0],f.writes[1]);
});

test('similar company names display distinct choices and a full selected reference beside the worker field',async t=>{
  const a='00000000-0000-4000-8000-00000000000a', b='00000000-0000-4000-8000-00000000000b';
  const f=await fixture(t,{managed:[a,b].map(id=>({id,name:'Workshop',role:'manager'}))});
  function selected(id) {
    const select=f.field('Business'),detail=f.root.querySelector('.team-business-detail');
    assert.equal(select.value,id);
    assert.equal(select['aria-describedby'],detail.id);
    assert.deepEqual(detail.children.map(x=>x.textContent),['Workshop','Business reference '+id]);
    assert.equal(detail.parent.children.indexOf(detail)+1,detail.parent.children.indexOf(f.field(worker).parent));
    assert.deepEqual(select.children.map(n=>n.value),[a,b]);
    assert.deepEqual(select.children.map(n=>n.label),['…0000000a · Workshop','…0000000b · Workshop']);
  }
  selected(a);
  await f.change(b);
  selected(b);
  f.field(worker).value='user:'+a;
  await f.click(remove);
  assert(f.root.textContent.includes('Remove user:'+a+' and their project permissions from Workshop · '+b+'?'));
  assert.deepEqual(f.writes,[]);
});

test('matching suffixes retain full choices and unique names still have explicit confirmation terms',async t=>{
  const ids=['10000000-0000-4000-8000-00000000000a','20000000-0000-4000-8000-00000000000a','company-C'];
  const f=await fixture(t,{managed:ids.map((id,i)=>({id,name:i===2?'Other':'Office',role:'manager'}))});
  assert.deepEqual(f.field('Business').children.map(option=>option.label??option.textContent),
                   ['Office · '+ids[0],'Office · '+ids[1],'Other']);
  await f.change('company-C');
  f.field(worker).value='worker-C';await f.click(remove);
  assert(f.root.textContent.includes('Remove worker-C and their project permissions from Other · company-C?'));
  assert.deepEqual(f.writes,[]);
});

test('the modal owns its touch layout and removes it when closed',async t=>{
  const f=await fixture(t);
  const css=f.root.nodes().filter(n=>n.tag==='style');
  assert.equal(css.length,1);
  assert.equal(css[0].parent.className,'webos-team-projects');
  assert.match(css[0].textContent,/\.webos-team-projects :is\(input,select,button\)\s*\{[^}]*min-height: 44px/);
  assert.match(css[0].textContent,/grid-template-columns: minmax\(0, 1fr\)/);
  assert.match(css[0].textContent,/overflow-wrap: anywhere/);
  await f.click('Close');
  assert(!f.root.contains(css[0]));
});
