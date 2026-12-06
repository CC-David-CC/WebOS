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
    if (studio.element.querySelector('.webos-team-projects')) return;
    const dialog=element('dialog'), body=element('section'), status=element('p'), close=element('button','Close');
    dialog.className='webos-team-projects';
    dialog.setAttribute('aria-label','Team projects');
    dialog.style.cssText='width:min(36rem,90vw);max-height:85dvh;overflow:auto;overflow-wrap:anywhere';
    status.setAttribute('role','status');
    dialog.append(element('h2','Team projects'),element('p','Your WebOS account ID is '+context.owner),body,status,close);
    if (teamProjectHint) body.before(element('p',teamProjectHint));
    studio.element.append(dialog);dialog.showModal();
    let busy=false, selectedBusiness;
    function end() {dialog.close();}
    close.onclick=end;
    signal.addEventListener('abort',end,{once:true});
    dialog.addEventListener('close',()=>{signal.removeEventListener('abort',end);dialog.remove();launch.focus();},{once:true});
    async function run(work) {
      if (busy || !dialog.open) return;
      busy=true;body.inert=true;status.textContent='';
      try {current();await work();}
      catch(error) {
        if (dialog.open && error.name!=='AbortError') status.textContent=error.status===409
          ? 'A revision changed or the selected name is taken. Keep your saved working copy and take a new one to compare changes.'
          : error.status===403 ? 'Access refused. Refresh to see your current permissions.' : error.message;
      } finally {busy=false;body.inert=false;}
    }
    function button(label,work) {
      const node=element('button',label);node.type='button';node.onclick=()=>void run(work);return node;
    }
    function sameBinding(expected) {
      const actual=studio.inspect();
      if (actual.dirty || actual.path!==expected.path || actual.project!==expected.project ||
          actual.acceptedRevision!==expected.acceptedRevision)
        throw Error('Save or reopen your project before continuing.');
    }
    async function show() {
      const {businesses,projects}=await request('team-list');
      const binding=studio.inspect(), catalog=Boolean(binding.project);
      const clean=(binding.path || catalog) && !binding.dirty && binding.acceptedRevision;
      const selector=catalog ? {item:binding.project} : {path:binding.path};
      const teamCommand=(action,fields)=>request('team-'+(catalog?'app-':'')+action,{...selector,...fields});
      const working=clean ? (await teamCommand('copy',{})).copy : null;
      body.replaceChildren();
      if (working) {
        body.append(element('h3',working.name),element('p','This working copy is based on shared revision '+working.baseRevision+'.'));
        if (working.permission==='edit') body.append(button('Submit saved changes',async()=>{
          sameBinding(binding);
          const result=await teamCommand('submit',{business:working.business,project:working.project,
            revision:binding.acceptedRevision,baseRevision:working.baseRevision});
          await show();status.textContent='Shared project accepted revision '+result.acceptedRevision+'.';
        }));
        else body.append(element('p','You have read access. Your edits stay in your personal copy.'));
      }
      if (projects.length) {
        body.append(element('h3','Projects shared with you'));
        for (const p of projects) {
          const entry=element('div'), name=element('input'), key=crypto.randomUUID();
          name.value=(p.name.toLowerCase().endsWith(extension)?p.name.slice(0,-extension.length):p.name)+' working copy'+(p.catalog?'':extension);
          const business=businesses.find(b=>b.id===p.business)?.name;
          entry.append(element('p',[business,p.name,p.permission==='edit'?'Can edit':'Can read'].filter(Boolean).join(' · ')),
            field(p.catalog?'Working copy name':'Working copy filename',name),button('Save working copy',async()=>{
              const filename=name.value.trim();
              const result=await request(p.catalog?'team-app-take':'team-take',{business:p.business,project:p.project,name:filename,requestId:key});
              if (p.catalog) {
                status.textContent='Saved '+filename+'. Choose it from Open to work on your copy.';
                return;
              }
              const version=await context.files.version(filename);
              if (!version.acceptedRevision?.startsWith(result.item+'.')) throw Error('Open My files to locate the previously saved working copy.');
              status.textContent='Saved '+filename+' to My files. Open it there to work on the project.';
            }));
          body.append(entry);
        }
      }
      const managed=businesses.filter(b=>b.role==='manager');
      if (managed.length) {
        if (!managed.some(b=>b.id===selectedBusiness)) selectedBusiness=managed[0].id;
        const grantsBusiness=selectedBusiness;
        const select=element('select'), worker=element('input');
        select.append(...managed.map(b=>new Option(b.name,b.id)));select.value=selectedBusiness;
        select.onchange=()=>{
          selectedBusiness=select.value;
          void run(show);
        };
        worker.autocomplete='off';
        body.append(element('h3','Manage access'),field('Business',select),field('Worker account ID',worker));
        body.append(button('Add worker to business',async()=>{
          const membership=await request('team-member',{business:select.value,worker:worker.value.trim(),active:true});
          status.textContent=membership.invited?'Invitation sent. The worker can accept in My businesses.':'Worker membership confirmed.';
        }),button('Remove worker from business',async()=>{
          const member=worker.value.trim(), business=select.value;
          const name=managed.find(item=>item.id===business).name;
          body.replaceChildren(element('p','Remove '+member+' and their project permissions from '+name+'?'),
            button('Cancel',show),button('Confirm removal',async()=>{
              await request('team-member',{business,worker:member,active:false});await show();status.textContent='Business membership removed.';
            }));
        }));
        if (clean && !working) {
          const choices=element('select');
          choices.append(new Option('Read and keep a copy','read'),new Option('Edit and submit changes','edit'));
          body.append(element('p','Sharing '+(binding.title ?? binding.path)+' gives this worker the full project, including its attachments.'),
            field('Permission',choices),button('Share saved project',async()=>{
              sameBinding(binding);
              await teamCommand('share',{business:select.value,revision:binding.acceptedRevision,
                worker:worker.value.trim(),permission:choices.value});
              await show();status.textContent='Project permission saved.';
            }));
          const {grants}=await teamCommand('grants',{business:grantsBusiness});
          for (const g of grants) {
            if (select.value!==grantsBusiness) break;
            const line=element('p',g.worker+' · '+g.permission+' ');
            line.append(button('Revoke project access',async()=>{
              sameBinding(binding);
              if (select.value!==grantsBusiness) {
                await show();
                throw Error('Review the project permissions for the selected business.');
              }
              await teamCommand('share',{business:grantsBusiness,revision:binding.acceptedRevision,worker:g.worker,permission:'none'});
              await show();status.textContent=catalog?'Project access revoked. Copies already delivered stay with the worker.':
                'Project access revoked. Copies already delivered stay in the worker’s Files.';
            }));body.append(line);
          }
        } else if (!working) body.append(element('p','Open a saved project to share it.'));
      }
      const businessName=element('input'), newBusiness=crypto.randomUUID();businessName.maxLength=120;
      body.append(element('h3','Create a business'),field('Business name',businessName),button('Create business',async()=>{
        await request('team-create',{business:newBusiness,name:businessName.value.trim()});selectedBusiness=newBusiness;
        await show();status.textContent='Business created.';
      }),button('Refresh team projects',show));
    }
    void run(show);
  }
}
