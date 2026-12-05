function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function input(type = 'text', length = 400) {
  const node = element('input');
  node.type = type;
  node.maxLength = length;
  node.required = type !== 'checkbox';
  return node;
}

function textarea(length = 1000) {
  const node = element('textarea');
  node.maxLength = length;
  node.required = true;
  return node;
}

function choose(items, label = row => row.name, key = row => row.id) {
  const node = element('select');
  node.add(new Option('Choose an option',''));
  for (const row of items) node.add(new Option(label(row),key(row)));
  if (items.length === 1) node.selectedIndex = 1;
  node.required = true;
  return node;
}

function selections(...names) {
  return choose(names.map(name => ({id:name,name})));
}

function field(caption, node) {
  const row = element('div');
  row.className = node.type === 'checkbox' ? 'works-check' : 'works-field';
  const label = element('label',caption);
  node.id = 'public-works-' + crypto.randomUUID();
  label.htmlFor = node.id;
  row.append(label,node);
  return row;
}

function summary(pairs) {
  const node = element('dl');
  for (const [label,value] of pairs) node.append(element('dt',label),element('dd',value));
  return node;
}

function article(title, ...children) {
  const node = element('article');
  node.append(element('h3',title),...children);
  return node;
}

const numbers = new Intl.NumberFormat();
function money(raw, currency) {
  const value = BigInt(raw);
  const absolute = value < 0n ? -value : value;
  return `${currency} ${value < 0n ? '−' : ''}${numbers.format(absolute/100n)}.${String(absolute%100n).padStart(2,'0')}`;
}

function recordAmount(node, allowsNegative = false) {
  const value = node.value.trim();
  const parts = /^(-?)(\d{1,14})(?:\.(\d{1,2}))?$/.exec(value);
  if (!parts || !allowsNegative && parts[1]) throw Error('Use a currency amount with up to two decimal places.');
  const amount = 100n*BigInt(parts[2])+BigInt((parts[3] ?? '').padEnd(2,'0'));
  if (amount > BigInt(Number.MAX_SAFE_INTEGER)) throw Error('Enter an amount within the supported range.');
  return Number(parts[1] ? -amount : amount);
}

function moneyInput(value = '') {
  const node = input('text',18);
  node.inputMode = 'decimal';
  node.value = value;
  return node;
}

export function installPublicWorks(studio, context, signal, host, desk) {
  const title = desk ? 'Public works' : 'Public works visits';
  const launch = element('button',title);
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click',() => open(),{signal});
  return {list:() => call('reader-list'),open};

  function current() {
    if (signal.aborted || !context.valid()) throw new DOMException('Account session ended.','AbortError');
  }

  async function call(operation, fields = {}) {
    current();
    const result = await context.files.request('works-' + operation,{resource:'asset-register',...fields});
    current();
    return result;
  }

  function open(assignment = null) {
    if (signal.aborted || !context.valid() || studio.element.querySelector('dialog[open]')) return;
    const dialog = element('dialog');
    dialog.className = 'binary-studio-public-works';
    dialog.setAttribute('aria-label',title);
    const header = element('header'), heading = element('div'), body = element('section'), status = element('p');
    status.setAttribute('role','status');
    const close = element('button','Close');
    close.type = 'button';
    const dismiss = () => dialog.close();
    close.onclick = dismiss;
    heading.append(element('h2',title),close);
    header.append(heading,status);
    dialog.append(header,body);
    studio.element.append(dialog);
    dialog.showModal();
    signal.addEventListener('abort',dismiss,{once:true});
    dialog.addEventListener('close',() => {
      signal.removeEventListener('abort',dismiss);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    },{once:true});

    const requestIds = new Map();
    function show(...nodes) {
      body.replaceChildren(...nodes);
      dialog.scrollTop = 0;
    }

    async function query(operation, fields = {}, signed = false) {
      if (signed) {
        const key = JSON.stringify([operation,fields]);
        if (!requestIds.has(key)) requestIds.set(key,crypto.randomUUID());
        fields = {...fields,target:requestIds.get(key)};
      }
      const result = await call(operation,fields);
      if (!dialog.open) throw new DOMException('Closed public works panel.','AbortError');
      return result;
    }

    async function run(action) {
      if (body.inert || !dialog.open) return;
      body.inert = true;
      status.textContent = '';
      try { status.textContent = await action() ?? ''; }
      catch (error) { if (dialog.open && error.name !== 'AbortError') status.textContent = error.message; }
      finally { body.inert = false; }
    }

    function button(label, action) {
      const node = element('button',label);
      node.type = 'button';
      node.onclick = () => void run(action);
      return node;
    }

    function form(label, fields, action) {
      const node = element('form');
      const submit = element('button',label);
      submit.type = 'submit';
      node.append(...fields,submit);
      node.onsubmit = event => { event.preventDefault(); void run(action); };
      return node;
    }

    function nativeApp(app,label) {
      return button(label,() => { dialog.close(); host.desktop.launch(app); });
    }

    async function books(resource) {
      const projects = [];
      let after = null;
      do {
        const page = await context.files.request('project-list',{resource,after});
        current();
        if (!dialog.open) throw new DOMException('Closed public works panel.','AbortError');
        projects.push(...page.projects);
        after = page.next;
      } while (after);
      return projects;
    }

    async function refreshAsset(item, revision, message) {
      if (studio.inspect().project === item) {
        try {
          await studio.refreshSavedProject(item,revision);
          return message;
        } catch (error) {
          if (error.name === 'AbortError') throw error;
        }
      }
      return message + ' Reopen the saved register to see the accepted revision.';
    }

    async function deskList() {
      const {towns,projects} = await query('list');
      show();
      if (towns.length) {
        const town = choose(towns);
        if (host.desktop.appAvailable?.('contracts')) body.append(nativeApp('contracts','Open Contracts'));
        body.append(form('Start a capital project',[field('Works organization',town)],() => chooseContract(town.value)));
      }
      for (const project of projects) body.append(article(project.title,element('p',`${project.town} · ${project.returned ? 'In service' : 'Out of service'}`),
        button('Open capital project',() => projectOpen(project.id))));
      if (!projects.length) body.append(element('p','No capital projects are available to your account.'));
    }

    async function chooseContract(town) {
      const saved = studio.inspect();
      if (!saved.project || !saved.acceptedRevision || saved.dirty) throw Error('Open the original Asset Register project and save pending edits.');
      const contracts = await books('contracts');
      show(button('Back to public works',deskList));
      if (!contracts.length) {
        body.append(element('p','Save a Contracts project with the active capital agreement.'),nativeApp('contracts','Open Contracts'));
        return;
      }
      const book = choose(contracts,row => row.title);
      body.append(form('Choose capital agreement',[field('Saved Contracts project',book)],async () => {
        const selected = contracts.find(row => row.id === book.value);
        const source = {town,assetProject:saved.project,revision:saved.acceptedRevision,contractBook:selected.id,contractRevision:selected.acceptedRevision};
        const options = await query('choices',source);
        show(button('Back to public works',deskList));
        if (!options.assets.length || !options.contracts.length || !options.contractors.length) {
          body.append(element('p','An available asset, an active agreement with a value, and a registered supplier in My businesses are required.'));
          return;
        }
        const equipment = choose(options.assets,row => [row.name,row.location,row.serial].filter(Boolean).join(' · '));
        const agreement = choose(options.contracts,row => [row.title,row.contact,`${row.currency} ${row.value}`].filter(Boolean).join(' · '));
        const contractor = choose(options.contractors);
        const caption = input('text',160), reason = textarea(400);
        body.append(form('Take infrastructure out of service',[
          field('Infrastructure',equipment),field('Active agreement',agreement),field('Appointed contractor',contractor),
          field('Capital project title',caption),field('Reason for closure',reason),
        ],async () => {
          const receipt = await query('start',{...source,equipment:equipment.value,agreement:agreement.value,contractor:contractor.value,
            title:caption.value.trim(),reason:reason.value.trim()},true);
          await projectOpen(receipt.id);
          return refreshAsset(saved.project,receipt.assetRevision,'Infrastructure recorded as out of service in Asset Register.');
        }));
      }));
    }

    async function projectOpen(project) {
      const doc = await query('open',{project});
      const manage = doc.role === 'superintendent' && !doc.return;
      const heading = article(doc.title,summary([
        ['Infrastructure',[doc.asset,doc.location].filter(Boolean).join(' · ')],['Agreement',doc.agreement],['Contractor',doc.contractor],
        ['Original contract value',money(doc.contractMinor,doc.currency)],['Asset Register closure',doc.closedRevision],
        ['Contracts revision',doc.agreementRevision],['Status',doc.return ? 'Returned to service' : 'Out of service'],
      ]),element('p',doc.closureReason));
      if (doc.return) heading.append(summary([['Signed return',doc.return.by],['Condition',doc.return.condition],['Asset Register return',doc.return.revision]]),
        element('p',doc.return.note));
      show(button('Back to public works',deskList),heading);
      if (manage) body.append(button('Add milestone',() => addMilestone(doc)));
      for (const milestone of doc.milestones) body.append(milestoneCard(doc,milestone,manage));
      if (manage && doc.ready) body.append(button('Return to service',() => returnAsset(doc)));
    }

    function milestoneCard(doc, step, manage) {
      let state = 'Awaiting work';
      if (step.pending) state = 'Change awaiting contractor decision';
      else if (step.activeVisit) state = 'Visit scheduled';
      else if (step.passed === false) state = 'Inspection failed · rework needed';
      else if (step.passed) state = step.needsHaul && !step.hauls.length ? 'Inspection passed · Fleet delivery needed' : 'Inspection passed';
      else if (step.work) state = 'Awaiting inspection';
      const node = article(step.title,element('p',state),element('p',step.scope),summary([
        ['Milestone due',step.due],['Approved allocation',money(step.amount,doc.currency)],
      ]));
      for (const change of step.changes) {
        const decision = change.accepted === null ? 'Pending change' : change.accepted ? 'Accepted change' : 'Declined change';
        node.append(element('h4',decision),element('p',`${change.scope} · ${change.due} · ${money(change.delta,doc.currency)} · ${change.proposer}`),
          element('p',change.reason));
        if (change.signer) node.append(element('p',`${change.signer} · ${change.decision}`));
        if (doc.role === 'contractor' && !doc.return && change.accepted === null) node.append(button('Decide change',() => decide(doc,step,change)));
      }
      for (const visit of step.visits) {
        const label = visit.kind === 'work' ? 'Work visit' : visit.passed === null ? 'Inspection' : visit.passed ? 'Passed inspection' : 'Failed inspection';
        node.append(element('h4',label),element('p',[visit.worker,visit.date,visit.revision ?? (visit.active ? 'Assigned' : 'Inactive')].join(' · ')));
        if (visit.note) node.append(element('p',visit.note));
      }
      for (const haul of step.hauls) node.append(element('h4','Fleet delivery'),element('p',`${haul.order} · ${haul.destination} · ${haul.revision}`),
        element('p',haul.note),element('p',haul.purpose));
      if (manage && !step.pending && !step.activeVisit && !step.passed) {
        node.append(button('Propose change',() => propose(doc,step)));
        if (!step.work || step.inspection) node.append(button('Link work visit',() => linkVisit(doc,step,'work')));
        else node.append(button('Link inspection',() => linkVisit(doc,step,'inspection')));
      }
      if (manage && step.needsHaul && !step.hauls.length) node.append(button('Link Fleet delivery',() => chooseFleet(doc,step)));
      return node;
    }

    function back(doc) {
      return button('Back to project',() => projectOpen(doc.id));
    }

    function addMilestone(doc) {
      const titleInput = input('text',120), scope = textarea(), due = input('date'), allocation = moneyInput();
      const haul = input('checkbox');
      due.min = doc.starts;
      if (doc.ends) due.max = doc.ends;
      show(back(doc),form('Save milestone',[
        field('Milestone title',titleInput),field('Agreed work scope',scope),field('Due date',due),
        field(`Original allocation in ${doc.currency}`,allocation),field('Requires a Fleet delivery receipt',haul),
      ],async () => {
        await query('add-milestone',{project:doc.id,title:titleInput.value.trim(),scope:scope.value.trim(),due:due.value,
          allocation:recordAmount(allocation),needsHaul:haul.checked},true);
        await projectOpen(doc.id);
        return 'Milestone saved.';
      }));
    }

    function propose(doc, step) {
      const scope = textarea(), reason = textarea(400), due = input('date'), delta = moneyInput('0');
      scope.value = step.scope;
      due.value = step.due;
      due.min = doc.starts;
      show(back(doc),element('h3',step.title),form('Send change to contractor',[
        field('Revised work scope',scope),field('Reason for change',reason),field('Revised due date',due),field(`Amount change in ${doc.currency}`,delta),
      ],async () => {
        await query('propose',{milestone:step.id,scope:scope.value.trim(),reason:reason.value.trim(),due:due.value,delta:recordAmount(delta,true)},true);
        await projectOpen(doc.id);
        return 'Change sent for the contractor’s decision.';
      }));
    }

    function decide(doc, step, change) {
      const outcome = selections('Accept','Decline'), note = textarea(400);
      outcome.selectedIndex = 0;
      show(back(doc),article(step.title,element('p',change.scope),element('p',change.reason)),form('Sign contractor decision',[
        field('Decision',outcome),field('Contractor statement',note),
      ],async () => {
        await query('decide',{change:change.id,approved:outcome.value === 'Accept',note:note.value.trim()},true);
        await projectOpen(doc.id);
        return 'Contractor decision signed.';
      }));
    }

    async function linkVisit(doc, step, kind) {
      const candidates = await query('visit-choices',{milestone:step.id,kind});
      show(back(doc),element('h3',step.title));
      if (!candidates.length) {
        body.append(element('p',kind === 'work' ? 'Schedule a Field Service visit for the appointed contractor.' :
          'Schedule a Field Service visit for a qualified inspector separate from the contractor.'));
        if (host.desktop.appAvailable?.('field-service')) body.append(nativeApp('field-service','Open Field Service'));
        return;
      }
      const visit = choose(candidates,row => [row.title,row.workerName,row.date,row.start].filter(Boolean).join(' · '));
      body.append(form('Link scheduled visit',[field(kind === 'work' ? 'Contractor work visit' : 'Independent inspection visit',visit)],async () => {
        await query('assign',{milestone:step.id,assignment:visit.value,kind});
        await projectOpen(doc.id);
        return 'Field Service visit linked.';
      }));
    }

    async function chooseFleet(doc, step) {
      const projects = await books('fleet');
      show(back(doc),element('h3',step.title));
      if (host.desktop.appAvailable?.('fleet')) body.append(nativeApp('fleet','Open Fleet'));
      if (!projects.length) {
        body.append(element('p','Save the completed delivery in Fleet.'));
        return;
      }
      const book = choose(projects,row => row.title);
      body.append(form('Find delivered stops',[field('Saved Fleet project',book)],async () => {
        const selected = projects.find(row => row.id === book.value);
        const source = {milestone:step.id,fleetProject:selected.id,revision:selected.acceptedRevision};
        const stops = await query('fleet-options',source);
        show(back(doc),element('h3',step.title));
        if (!stops.length) {
          body.append(element('p','This Fleet project has no delivered stops.'));
          return;
        }
        const options = stops.map((stop,index) => ({...stop,id:String(index)}));
        const choice = choose(options,row => `${row.order} · ${row.destination} · ${row.date}`);
        const reason = textarea(400);
        body.append(form('Save Fleet delivery evidence',[field('Delivered stop',choice),field('Material hauled or delivered',reason)],async () => {
          const stop = options[Number(choice.value)];
          await query('link-haul',{...source,depot:stop.depot,stop:stop.identity,reason:reason.value.trim()},true);
          await projectOpen(doc.id);
          return 'Fleet delivery evidence saved.';
        }));
      }));
    }

    function returnAsset(doc) {
      const condition = selections('Good','Fair'), note = textarea(400);
      show(back(doc),element('h3',doc.asset),form('Sign return to service',[field('Return condition',condition),field('Reopening note',note)],async () => {
        if (!doc.assetRevision) throw Error('The original Asset Register project is unavailable.');
        const saved = studio.inspect();
        if (saved.project === doc.assetItem && saved.dirty) throw Error('Save or discard your pending Asset Register edits first.');
        const receipt = await query('return-to-service',{project:doc.id,revision:doc.assetRevision,condition:condition.value,note:note.value.trim()},true);
        await projectOpen(doc.id);
        return refreshAsset(doc.assetItem,receipt.assetRevision,'Asset Register records the infrastructure in service.');
      }));
    }

    async function workerList() {
      const visits = await query('reader-list');
      show();
      for (const visit of visits) body.append(article(visit.milestone,element('p',`${visit.title} · ${visit.date}`),
        button(visit.acceptedRevision ? 'Review signed public works visit' : visit.kind === 'inspection' ? 'Open inspection' : 'Open work visit',
          () => workerVisit(visit.assignment))));
      if (!visits.length) body.append(element('p','No public works visits are assigned to your account.'));
    }

    async function workerVisit(id) {
      const task = await query('reader-open',{assignment:id});
      show(button('Back to public works visits',workerList),article(task.milestone,element('p',task.title),
        summary([['Infrastructure',task.equipment],['Location',task.location],['Scheduled visit',task.date],['Approved work due',task.due]]),
        element('p',task.scope)));
      if (task.workNote) body.append(element('h3','Contractor findings'),element('p',task.workNote));
      if (task.signed) {
        body.append(element('h3',task.kind === 'work' ? 'Signed work' : task.passed ? 'Inspection passed' : 'Inspection failed'),
          element('p',task.note),element('p',`Field Service revision ${task.acceptedRevision}`));
        return;
      }
      const findings = textarea(), inspection = task.kind === 'inspection';
      const outcome = selections('Pass','Fail');
      const fields = [field(inspection ? 'Inspection findings' : 'Work completed',findings)];
      if (inspection) fields.push(field('Inspection decision',outcome));
      body.append(form(inspection ? 'Sign inspection' : 'Sign work visit',fields,async () => {
        await query('sign',{assignment:id,revision:task.revision,findings:findings.value.trim(),passed:inspection ? outcome.value === 'Pass' : null},true);
        await workerVisit(id);
        return 'Visit signed and saved in Field Service.';
      }));
    }

    void run(desk ? deskList : assignment ? () => workerVisit(assignment) : workerList);
  }
}
