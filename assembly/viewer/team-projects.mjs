// Follow the binary-studio.css project picker and repair fields. Scope the
// rules to the shared dialog so older workspaces keep their original styles.
const dialogStyle=`
dialog.webos-team-projects {
  box-sizing: border-box;
  width: min(36rem, calc(100vw - 2rem));
  max-height: 85dvh;
  padding: 1rem;
  overflow: auto;
  overflow-wrap: anywhere;
  line-height: 1.35;
}
.webos-team-projects :is(h2,h3,p) { margin-block: .35rem; }
.webos-team-projects :is(section,label,.team-business-detail) {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: .5rem;
}
.webos-team-projects section { margin-block: .65rem; }
.webos-team-projects label { gap: .25rem; font-weight: 600; }
.webos-team-projects .team-business-detail { gap: 0; margin: 0 0 .35rem; }
.webos-team-projects :is(input,select,button) {
  box-sizing: border-box;
  min-height: 44px;
  min-width: 44px;
  max-width: 100%;
  padding: .4rem .55rem;
  font: inherit;
  font-weight: normal;
}
.webos-team-projects :is(input,select) { width: 100%; }
.webos-team-projects button {
  justify-self: start;
  white-space: normal;
  overflow-wrap: anywhere;
}
.webos-team-projects :is(div,p) button { display: block; margin-top: .35rem; }
@media (max-width: 36rem) {
  .webos-team-projects button { width: 100%; }
}
`;

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}
function field(label, input) {
  const node = element('label', label+' ');
  node.append(input);
  return node;
}

export async function installTeamProjects(studio, context, signal, {id,extension,teamProjectHint}) {
  function current() {
    if (signal.aborted || !context.valid()) throw new DOMException('The account session ended.','AbortError');
  }
  async function request(operation, fields={}) {
    current();
    const result = await context.files.request(operation,{resource:id,...fields});
    current();
    return result;
  }
  await request('team-list');
  const launch=element('button','Team projects');
  launch.type='button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click',open,{signal});
  function open() {
    if (launch.disabled || signal.aborted || !context.valid() || studio.element.querySelector('.webos-team-projects')) return;
    const dialog=element('dialog'), body=element('section'), status=element('p'), close=element('button','Close');
    dialog.className='webos-team-projects';
    dialog.setAttribute('aria-label','Team projects');
    status.setAttribute('role','status');
    const identity=element('p');
    dialog.append(element('style',dialogStyle),element('h2','Team projects'),status,identity,body,close);
    if (teamProjectHint) body.before(element('p',teamProjectHint));
    studio.element.append(dialog);dialog.showModal();
    let busy=false, selectedBusiness, picker, saved, unconfirmed;
    function end() {dialog.close();}
    close.onclick=end;
    signal.addEventListener('abort',end,{once:true});
    dialog.addEventListener('close',()=>{signal.removeEventListener('abort',end);dialog.remove();launch.focus();},{once:true});
    function active() {
      current();
      if (!dialog.open) throw new DOMException('Team projects closed.','AbortError');
    }
    async function read(operation,fields) {
      active();
      const result=await request(operation,fields);
      active();
      return result;
    }
    async function write(operation,fields) {
      active();
      // Closing the dialog must not allow another change while the first is pending.
      launch.disabled=true;
      unconfirmed=true;
      status.textContent='Saving changes…';
      try {
        const result=await request(operation,fields);
        active();
        unconfirmed=false;
        return result;
      } finally {launch.disabled=signal.aborted || !context.valid();}
    }
    async function run(work) {
      if (busy || !dialog.open) return;
      busy=true;body.inert=true;saved='';unconfirmed=false;status.textContent='';
      if (picker) picker.select.disabled=true;
      try {active();await work();active();}
      catch(error) {
        if (!dialog.open) return;
        if (signal.aborted || !context.valid()) {launch.disabled=true;end();return;}
        if (error?.status===401) identity.textContent='';
        const message=error?.status===409
          ? 'A revision changed or the selected name is taken. Keep your saved working copy and take a new one to compare changes.'
          : error?.status===403 ? 'Access refused. Refresh to see your current permissions.'
          : error?.status===401 ? 'Your session ended. Sign in again to continue.'
          : error?.message || 'Could not load team projects.';
        // A failed read, including one after a successful write, can only be retried as a read.
        picker=null;
        body.replaceChildren(button('Refresh team projects',show));
        status.textContent=(saved ? saved+' ' : '')+message+
          (unconfirmed ? ' The change was not confirmed. Check before trying again.' : '');
      } finally {
        if (picker) {picker.select.value=picker.business;picker.select.disabled=false;}
        busy=false;body.inert=false;
      }
    }
    function button(label,work) {
      const node=element('button',label);node.type='button';
      node.onclick=()=>{if (body.contains(node)) void run(work);};
      return node;
    }
    function sameBinding(expected) {
      const actual=studio.inspect();
      if (actual.dirty || actual.path!==expected.path || actual.project!==expected.project ||
          actual.acceptedRevision!==expected.acceptedRevision)
        throw Error('Save or reopen your project before continuing.');
    }
    async function show(message='') {
      active();
      // Invalidate all worker fields, grants and confirmation handlers before the first await.
      picker=null;
      body.replaceChildren();
      dialog.scrollTop=0;
      saved=message;
      status.textContent=(message ? message+' ' : '')+'Loading team projects…';
      const {businesses,projects}=await read('team-list');
      const managed=businesses.filter(b=>b.role==='manager');
      const requested=selectedBusiness ?? managed[0]?.id;
      const business=managed.find(b=>b.id===requested)?.id;
      const byId=new Map(), names=new Set(), repeated=new Set();
      for (const b of businesses) {
        if (names.has(b.name)) repeated.add(b.name);
        names.add(b.name);byId.set(b.id,b.name);
      }
      const businessNameFor=id=>repeated.has(byId.get(id)) ? byId.get(id)+' · '+id : byId.get(id) ?? id;
      const binding=studio.inspect(), catalog=Boolean(binding.project);
      const clean=(binding.path || catalog) && !binding.dirty && binding.acceptedRevision;
      const selector=catalog ? {item:binding.project} : {path:binding.path};
      const teamCommand=(send,action,fields)=>send('team-'+(catalog?'app-':'')+action,{...selector,...fields});
      const working=clean ? (await teamCommand(read,'copy',{})).copy : null;
      const grants=business && clean && !working ? (await teamCommand(read,'grants',{business})).grants : [];
      active();
      if (clean) sameBinding(binding);
      // Losing management access must not silently select a different company.
      if (business) selectedBusiness=business;
      status.textContent=message;
      identity.textContent='Your WebOS account ID is '+context.owner;
      if (requested && !business) body.append(element('p','You no longer manage the selected business.'));
      if (working) {
        body.append(element('h3',businessNameFor(working.business)+' · '+working.name),element('p','This working copy is based on shared revision '+working.baseRevision+'.'));
        if (working.permission==='edit') body.append(button('Submit saved changes',async()=>{
          sameBinding(binding);
          const result=await teamCommand(write,'submit',{business:working.business,project:working.project,
            revision:binding.acceptedRevision,baseRevision:working.baseRevision});
          await show('Shared project accepted revision '+result.acceptedRevision+'.');
        }));
        else body.append(element('p','You have read access. Your edits stay in your personal copy.'));
      }
      if (projects.length) {
        body.append(element('h3','Projects shared with you'));
        for (const p of projects) {
          const entry=element('div'), name=element('input'), key=crypto.randomUUID();
          name.value=(p.name.toLowerCase().endsWith(extension)?p.name.slice(0,-extension.length):p.name)+' working copy'+(p.catalog?'':extension);
          const business=businessNameFor(p.business);
          entry.append(element('p',[business,p.name,p.permission==='edit'?'Can edit':'Can read'].filter(Boolean).join(' · ')),
            field(p.catalog?'Working copy name':'Working copy filename',name),button('Save working copy',async()=>{
              const filename=name.value.trim();
              const result=await write(p.catalog?'team-app-take':'team-take',{business:p.business,project:p.project,name:filename,requestId:key});
              if (p.catalog) {
                status.textContent='Saved '+filename+'. Choose it from Open to work on your copy.';
                return;
              }
              saved='Working copy saved.';
              const version=await context.files.version(filename);
              active();
              if (!version.acceptedRevision?.startsWith(result.item+'.')) throw Error('Open My files to locate the previously saved working copy.');
              status.textContent='Saved '+filename+' to My files. Open it there to work on the project.';
            }));
          body.append(entry);
        }
      }
      const select=element('select');
      if (managed.length) {
        if (!business) select.append(new Option('Choose a business',''));
        for (const b of managed) {
          const option=new Option(businessNameFor(b.id),b.id);
          // Only abbreviate a duplicate name's reference if the suffix is unique.
          const suffix=b.id.slice(-8);
          if (repeated.has(b.name) && b.id.length>8 &&
              !managed.some(other=>other.id!==b.id && other.name===b.name && other.id.endsWith(suffix))) {
            option.label='…'+suffix+' · '+b.name;
          }
          select.append(option);
        }
        select.value=business ?? '';
        picker={select,business:select.value};
        select.onchange=()=>{
          if (!body.contains(select)) return;
          if (busy || !managed.some(b=>b.id===select.value)) {select.value=business ?? '';return;}
          selectedBusiness=select.value;
          void run(show);
        };
        body.append(element('h3','Manage access'),field('Business',select));
      }
      if (business) {
        // Every action is bound to the same immutable ID as the loaded grants.
        function checkBusiness() {
          if (select.value!==business) throw Error('Review the project permissions for the selected business.');
        }
        const detail=element('p');
        detail.id='team-business-'+crypto.randomUUID();
        detail.className='team-business-detail';
        detail.append(element('span',byId.get(business)),element('span','Business reference '+business));
        select.setAttribute('aria-describedby',detail.id);
        const worker=element('input');
        worker.autocomplete='off';
        body.append(detail,field('Worker account ID',worker));
        body.append(button('Add worker to business',async()=>{
          checkBusiness();
          const membership=await write('team-member',{business,worker:worker.value.trim(),active:true});
          status.textContent=membership.invited?'Invitation sent. The worker can accept in My businesses.':'Worker membership confirmed.';
        }),button('Remove worker from business',async()=>{
          checkBusiness();
          const member=worker.value.trim(), name=byId.get(business)+' · '+business;
          picker=null;
          body.replaceChildren(element('p','Remove '+member+' and their project permissions from '+name+'?'),
            button('Cancel',show),button('Confirm removal',async()=>{
              await write('team-member',{business,worker:member,active:false});await show('Business membership removed.');
            }));
        }));
        if (clean && !working) {
          const choices=element('select');
          choices.append(new Option('Read and keep a copy','read'),new Option('Edit and submit changes','edit'));
          body.append(element('p','Sharing '+(binding.title ?? binding.path)+' gives this worker the full project, including its attachments.'),
            field('Permission',choices),button('Share saved project',async()=>{
              sameBinding(binding);
              checkBusiness();
              await teamCommand(write,'share',{business,revision:binding.acceptedRevision,
                worker:worker.value.trim(),permission:choices.value});
              await show('Project permission saved.');
            }));
          for (const g of grants) {
            const line=element('p',g.worker+' · '+g.permission+' ');
            line.append(button('Revoke project access',async()=>{
              sameBinding(binding);
              checkBusiness();
              await teamCommand(write,'share',{business,revision:binding.acceptedRevision,worker:g.worker,permission:'none'});
              await show(catalog?'Project access revoked. Copies already delivered stay with the worker.':
                'Project access revoked. Copies already delivered stay in the worker’s Files.');
            }));body.append(line);
          }
        } else if (!working) body.append(element('p','Open a saved project to share it.'));
      }
      const businessName=element('input'), newBusiness=crypto.randomUUID();businessName.maxLength=120;
      body.append(element('h3','Create a business'),field('Business name',businessName),button('Create business',async()=>{
        await write('team-create',{business:newBusiness,name:businessName.value.trim()});selectedBusiness=newBusiness;
        await show('Business created.');
      }),button('Refresh team projects',show));
    }
    void run(show);
  }
}
