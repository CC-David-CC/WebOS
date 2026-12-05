function element(tag, caption) {
  const node = document.createElement(tag);
  if (caption !== undefined && caption !== null) node.textContent = caption;
  return node;
}

function field(caption, node) {
  const row = element('div');
  row.className = 'community-field';
  const label = element('label',caption);
  node.id = 'community-' + crypto.randomUUID();
  label.htmlFor = node.id;
  row.append(label,node);
  return row;
}

function input(type = 'text', limit = 500) {
  const node = element('input');
  node.type = type;
  node.maxLength = limit;
  node.required = true;
  return node;
}

function textArea(limit = 500, required = true) {
  const node = element('textarea');
  node.maxLength = limit;
  node.required = required;
  return node;
}

function wholeNumber(min, max, initial) {
  const node = input('number');
  node.min = String(min);
  node.max = String(max);
  node.step = '1';
  if (initial !== undefined) node.value = String(initial);
  return node;
}

function choose(items, label = row => row.name, id = row => row.id) {
  const node = element('select');
  node.add(new Option('Choose an option',''));
  for (const row of items) node.add(new Option(label(row),id(row)));
  if (items.length === 1) node.selectedIndex = 1;
  node.required = true;
  return node;
}

function facts(pairs) {
  const node = element('dl');
  for (const [label,value] of pairs) node.append(element('dt',label),element('dd',value));
  return node;
}

function article(caption, ...children) {
  const node = element('article');
  node.append(element('h3',caption),...children);
  return node;
}

const kindLabels = {care:'School and care places',supplies:'Household supplies'};
const sourceApps = {care:'childcare',supplies:'inventory'};

export function installCommunityPrograms(studio, context, signal, host, lane = null) {
  const title = lane === 'care' ? 'Community care visits' : lane === 'supplies' ? 'Community supply issues' : 'Community programs';
  const launch = element('button',title);
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click',open,{signal});

  function current() {
    if (signal.aborted || !context.valid()) throw new DOMException('Account session ended.','AbortError');
  }

  function open() {
    if (signal.aborted || !context.valid() || studio.element.querySelector('dialog[open]')) return;
    const dialog = element('dialog');
    dialog.className = 'binary-studio-community';
    dialog.setAttribute('aria-label',title);
    const header = element('header'), heading = element('div'), body = element('section'), feedback = element('p');
    const close = element('button','Close');
    close.type = 'button';
    const dismiss = () => dialog.close();
    close.onclick = dismiss;
    feedback.setAttribute('role','status');
    heading.append(element('h2',title),close);
    header.append(heading,feedback);
    dialog.append(header,body);
    studio.element.append(dialog);
    dialog.showModal();
    signal.addEventListener('abort',dismiss,{once:true});
    dialog.addEventListener('close',() => {
      signal.removeEventListener('abort',dismiss);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    },{once:true});

    const pending = new Map();
    async function call(operation, fields = {}, sign = false) {
      current();
      if (sign) {
        const key = JSON.stringify([operation,fields]);
        if (!pending.has(key)) pending.set(key,crypto.randomUUID());
        fields = {...fields,target:pending.get(key)};
      }
      const result = await context.files.request('aid-' + operation,{resource:'records',...fields});
      current();
      if (!dialog.open) throw new DOMException('Closed community programs.','AbortError');
      return result;
    }

    async function run(action) {
      if (!dialog.open || body.inert) return;
      body.inert = true;
      feedback.textContent = '';
      try { feedback.textContent = await action() ?? ''; }
      catch (error) { if (dialog.open && error.name !== 'AbortError') feedback.textContent = error.message; }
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
      const save = element('button',label);
      save.type = 'submit';
      node.append(...fields,save);
      node.onsubmit = event => { event.preventDefault(); void run(action); };
      return node;
    }

    function show(...nodes) {
      body.replaceChildren(...nodes);
      dialog.scrollTop = 0;
    }

    function appButton(app,label) {
      return button(label,() => { dialog.close(); host.desktop.launch(app); });
    }

    async function books(resource) {
      const list = [];
      let after = null;
      do {
        const page = await context.files.request('project-list',{resource,after});
        current();
        if (!dialog.open) throw new DOMException('Closed community programs.','AbortError');
        list.push(...page.projects);
        after = page.next;
      } while (after);
      return list;
    }

    async function directory() {
      const data = await call('list');
      show();
      if (data.organizations.length) {
        const business = choose(data.organizations);
        const kinds = Object.entries(kindLabels).map(([id,name]) => ({id,name}));
        const kind = choose(kinds);
        body.append(form('Set up a program',[field('Organization',business),field('Program service',kind)],
          () => selectBook(business.value,kind.value)));
      }
      for (const program of data.programs) body.append(article(program.title,element('p',`${program.organization} · ${program.day} · ${kindLabels[program.kind]}`),
        button('Open program',() => programOpen(program.id))));
      if (!data.programs.length) body.append(element('p','No programs are available to your account.'));
    }

    async function selectBook(business,kind) {
      const projects = await books(sourceApps[kind]);
      show(button('Back to programs',directory));
      if (!projects.length) {
        body.append(element('p',kind === 'care' ? 'Save a Childcare register with the program room and its capacity.' : 'Save the original Inventory stockroom.'));
        if (host.desktop.appAvailable?.(sourceApps[kind])) body.append(appButton(sourceApps[kind],kind === 'care' ? 'Open Childcare' : 'Open Inventory'));
        return;
      }
      const project = choose(projects,row => row.title);
      body.append(form('Choose program source',[field(kind === 'care' ? 'Saved Childcare register' : 'Saved Inventory stockroom',project)],async () => {
        const selected = projects.find(row => row.id === project.value);
        const source = {business,kind,project:selected.id,revision:selected.acceptedRevision};
        await publishForm(source);
      }));
    }

    async function publishForm(source) {
      const data = await call('source-options',source);
      const care = source.kind === 'care';
      show(button('Back to programs',directory));
      if (care ? !data.rooms.length : !data.products.length || !data.locations.length) {
        body.append(element('p',care ? 'The register needs a room with a capacity.' : 'The stockroom needs an active product and a named location.'));
        return;
      }
      const name = input('text',160), day = input('date'), capacity = wholeNumber(1,10000);
      const guidance = textArea(1000);
      const first = care ? choose(data.rooms.map((room,index) => ({
        id:String(index),name:`${room.site} · ${room.name} · ${room.capacity} places`,
      }))) : choose(data.products);
      const second = care ? null : choose(data.locations);
      const fields = [field('Program title',name),field('Service date',day),field(care ? 'Program places' : 'Program supply capacity',capacity),
        field('Household instructions',guidance),field(care ? 'Childcare room' : 'Supply product',first)];
      if (second) fields.push(field('Stock location',second));
      body.append(form('Publish program',fields,async () => {
        const room = care ? data.rooms[Number(first.value)] : null;
        const receipt = await call('publish',{...source,title:name.value.trim(),day:day.value,capacity:capacity.valueAsNumber,
          instructions:guidance.value.trim(),first:care ? room.center : first.value,second:care ? room.room : second.value},true);
        await programOpen(receipt.id);
        return 'Program published.';
      }));
    }

    async function programOpen(program) {
      const data = await call('open',{program});
      const header = article(data.title,element('p',data.instructions),facts([
        ['Service date',data.day],['Location',data.source.location],['Program item',data.source.item],
      ]));
      if (data.manager) header.append(facts([['Program capacity',data.capacity],['Allocated',data.allocated],
        ['Served',data.supplied],['Available to allocate',data.remaining],['Original source revision',data.sourceRevision]]));
      show(button('Back to programs',directory),header);
      if (data.eligible) body.append(button('Request service',() => requestForm(data)));
      for (const record of data.cases) body.append(caseCard(data,record));
    }

    function requestForm(data) {
      const name = input('text',120), details = textArea(500,false);
      const amount = data.kind === 'care' ? null : wholeNumber(1,10000);
      const fields = [field(data.kind === 'care' ? 'Child’s name' : 'Household contact',name)];
      if (amount) fields.push(field('Requested quantity',amount));
      fields.push(field('Request details',details));
      show(button('Back to program',() => programOpen(data.id)),form('Submit request',fields,async () => {
        await call('request-service',{program:data.id,participant:name.value.trim(),quantity:amount?.valueAsNumber ?? 1,details:details.value.trim()},true);
        await programOpen(data.id);
        return 'Request submitted.';
      }));
    }

    function caseCard(program, record) {
      let state = 'Awaiting decision';
      if (record.canceled) state = 'Allocation canceled';
      else if (record.delivered) state = 'Service documented';
      else if (record.allocated) state = 'Allocated';
      else if (record.approved === 0) state = 'Declined';
      else if (record.approved !== null) state = 'Approved · awaiting allocation';
      const card = article(record.participant,element('p',state),facts([['Requested',record.wanted],['Approved',record.approved ?? 'Pending']]));
      if (record.household) card.append(element('p',record.household));
      if (record.requestNote) card.append(element('p',record.requestNote));
      if (record.decision) card.append(element('p',record.decision));
      if (record.provider) card.append(element('p','Provider '+record.provider));
      if (record.canceled) card.append(element('p',record.canceled));
      if (record.findings) card.append(element('p',record.findings));
      if (record.revision) card.append(facts([['Service revision',record.revision],['Approved shift revision',record.shiftRevision]]));
      if (program.manager && record.approved === null) card.append(button('Decide request',() => decide(program,record)));
      if (program.manager && record.approved > 0 && !record.allocated) card.append(button('Allocate service',() => allocate(program,record)));
      if (program.manager && record.allocated && !record.canceled && !record.delivered) card.append(button('Cancel allocation',() => cancel(program,record)));
      return card;
    }

    function reviewForm(program, record, caption, fields, action) {
      show(button('Back to program',() => programOpen(program.id)),element('h3',record.participant),form(caption,fields,async () => {
        const message = await action();
        await programOpen(program.id);
        return message;
      }));
    }

    function decide(program, record) {
      const count = wholeNumber(0,Math.min(program.capacity,record.wanted),Math.min(program.capacity,record.wanted));
      const reason = textArea();
      reviewForm(program,record,'Sign decision',[field('Quantity approved, enter zero to decline',count),field('Decision reason',reason)],async () => {
        await call('decide',{request:record.id,approved:count.valueAsNumber,reason:reason.value.trim()},true);
        return 'Decision signed.';
      });
    }

    async function allocate(program, record) {
      const options = await call('allocation-options',{request:record.id});
      const care = program.kind === 'care';
      if (!options.providers.length || care && !options.students.length) {
        show(button('Back to program',() => programOpen(program.id)),element('p',!options.providers.length ?
          'Assign a provider in Shifts for the program day.' : 'Enroll the child in the program room in Childcare.'));
        if (!options.providers.length && host.desktop.appAvailable?.('shifts')) body.append(appButton('shifts','Open Shifts'));
        return;
      }
      const shift = choose(options.providers,row => [row.person,row.site,row.role,row.start].filter(Boolean).join(' · '));
      const student = care ? choose(options.students) : null;
      const fields = [field('Provider shift',shift)];
      if (student) fields.push(field('Child on the room register',student));
      reviewForm(program,record,'Save allocation',fields,async () => {
        await call('allocate',{request:record.id,shift:shift.value,student:student?.value ?? null},true);
        return 'Service allocated.';
      });
    }

    function cancel(program, record) {
      const reason = textArea();
      reviewForm(program,record,'Sign cancellation',[field('Cancellation reason',reason)],async () => {
        await call('cancel',{request:record.id,reason:reason.value.trim()},true);
        return 'Allocation canceled and capacity released.';
      });
    }

    async function providerTasks() {
      const tasks = await call('tasks',{kind:lane});
      show();
      for (const task of tasks) body.append(article(task.title,element('p',`${task.participant} · ${task.day}`),
        button(task.signed ? 'Review signed service' : 'Open allocation',() => providerTask(task))));
      if (!tasks.length) body.append(element('p','No community service is assigned to your account.'));
    }

    function providerTask(task) {
      const care = task.kind === 'care';
      show(button('Back to assignments',providerTasks),article(task.title,element('p',task.instructions),facts([
        ['Participant',task.participant],['Service date',task.day],['Location',task.source.location],['Program item',task.source.item],['Quantity',task.quantity],
      ])));
      if (task.signed) {
        body.append(element('h3','Signed service'),element('p',task.findings),element('p','Accepted revision '+task.revision));
        return;
      }
      if (!task.shiftApproved) {
        body.append(element('p','Submit your attendance in Shifts and ask the coordinator to approve it.'));
        if (host.desktop.appAvailable?.('shifts')) body.append(appButton('shifts','Open Shifts'));
      }
      if (care && !task.pickupSaved) body.append(element('p','Record the completed pickup in Childcare and submit the accepted update to the original register.'));
      if (!task.shiftApproved || care && !task.pickupSaved) return;
      const note = textArea();
      body.append(form(care ? 'Sign care service' : 'Sign supply delivery',[field('Service completed',note)],async () => {
        await call('confirm',{request:task.id,kind:lane,findings:note.value.trim()},true);
        const updated = (await call('tasks',{kind:lane})).find(row => row.id === task.id);
        if (updated) providerTask(updated);
        return care ? 'Care service documented.' : 'Delivery documented and stock issued.';
      }));
    }

    void run(lane ? providerTasks : directory);
  }
}
