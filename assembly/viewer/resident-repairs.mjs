function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function field(label, control) {
  const wrapper = element('div');
  wrapper.className = 'repair-field';
  const name = element('label', label);
  control.id = 'repair-' + crypto.randomUUID();
  name.htmlFor = control.id;
  wrapper.append(name, control);
  return wrapper;
}

function textInput(limit, multiline = false) {
  const control = element(multiline ? 'textarea' : 'input');
  control.required = true;
  control.maxLength = limit;
  if (multiline) control.rows = 4;
  return control;
}

function choice(items, label, value) {
  const control = element('select');
  control.required = true;
  control.add(new Option('Choose an option', ''));
  for (const [index,item] of items.entries()) control.add(new Option(label(item), value(item,index)));
  if (items.length === 1) control.selectedIndex = 1;
  return control;
}

export function installResidentRepairs(studio, context, signal, lane) {
  if (signal.aborted || !context.valid()) return;
  const launch = element('button', 'Resident repairs');
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click', open, {signal});

  function open() {
    const dialog = element('dialog');
    const body = element('section');
    const status = element('p');
    const close = element('button', 'Close');
    dialog.className = 'binary-studio-resident-repairs';
    dialog.setAttribute('aria-label', 'Resident repairs');
    status.setAttribute('role', 'status');
    close.type = 'button';
    close.onclick = () => dialog.close();
    dialog.append(element('h2', 'Resident repairs'), body, status, close);
    studio.element.append(dialog);
    dialog.showModal();
    const end = () => dialog.close();
    signal.addEventListener('abort', end, {once:true});
    dialog.addEventListener('close', () => {
      signal.removeEventListener('abort', end);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    }, {once:true});
    let busy = false;
    const requestIds = new Map();

    function check() {
      if (!dialog.open || signal.aborted || !context.valid()) throw new DOMException('Session ended.', 'AbortError');
    }
    async function request(operation, values = {}) {
      check();
      const data = await context.files.request('repair-' + operation, {resource:'help-desk', ...values});
      check();
      return data;
    }
    async function run(fn) {
      if (busy || !dialog.open) return;
      busy = body.inert = true;
      status.textContent = '';
      try { status.textContent = await fn() ?? ''; }
      catch (error) {
        if (dialog.open && !signal.aborted && error.name !== 'AbortError') status.textContent = error.message;
      } finally { busy = body.inert = false; }
    }
    function button(label, fn) {
      const control = element('button', label);
      control.type = 'button';
      control.onclick = () => void run(fn);
      return control;
    }
    function form(label, controls, fn) {
      const form = element('form');
      const submit = element('button', label);
      submit.type = 'submit';
      form.append(...controls, submit);
      form.onsubmit = event => { event.preventDefault(); void run(fn); };
      return form;
    }
    function operationId(key) {
      if (!requestIds.has(key)) requestIds.set(key, crypto.randomUUID());
      return requestIds.get(key);
    }
    function binding(project) {
      const file = studio.inspect();
      if (!file.project || !file.acceptedRevision || file.dirty || (project && file.project !== project)) {
        throw Error('Open the saved ' + (lane === 'property' ? 'Property Management' : 'Field Service') + ' project first.');
      }
      return {project:file.project, revision:file.acceptedRevision};
    }
    function submitTicket(addresses) {
      const address = choice(addresses, item => `${item.business} · ${item.label}`, item => item.id);
      const title = textInput(120);
      const description = textInput(4000, true);
      return form('Submit repair request', [field('Address', address), field('Repair title', title), field('What needs repairing?', description)], async () => {
        const fields = {address:address.value, title:title.value.trim(), description:description.value.trim()};
        const key = JSON.stringify(fields);
        await request('file', {...fields, ticket:operationId(key)});
        await overview();
        requestIds.delete(key);
        return 'Repair request submitted.';
      });
    }
    async function configure(teams) {
      const saved = binding();
      const {result:units} = await request('units', saved);
      if (!units.length) throw Error('Add a unit to this Property Management project first.');
      const business = choice(teams, team => team.name, team => team.id);
      const unit = choice(units, item => item.label, (_, index) => String(index));
      const resident = textInput(41);
      body.replaceChildren(element('h3', 'Enable repair requests'),
        element('p', 'Use the WebOS account ID of a resident who has accepted their invitation in Account Management.'),
        form('Enable resident requests', [field('Business', business), field('Unit', unit), field('Resident account ID', resident)], async () => {
          const {book, unit:unitId} = units[Number(unit.value)];
          await request('address', {...saved, business:business.value, book, unit:unitId, resident:resident.value.trim()});
          await overview();
          return 'Resident requests enabled.';
        }), button('Back to repair requests', overview));
    }
    async function assign(ticket) {
      const saved = binding();
      const {result:visits} = await request('visit-options', {ticket:ticket.id, ...saved});
      const scheduled = choice(visits, visit => [visit.title,visit.date,visit.start].filter(Boolean).join(' · '), (_, index) => String(index));
      const worker = textInput(41);
      const minutes = element('input');
      Object.assign(minutes, {type:'number', min:'1', max:'1440', value:'1440', required:true});
      body.replaceChildren(element('h3', 'Assign a visit for ' + ticket.title),
        visits.length ? form('Assign repair visit', [field('Scheduled visit', scheduled), field('Technician account ID', worker), field('Access minutes', minutes)], async () => {
          const {branch,job,visit} = visits[Number(scheduled.value)];
          const fields = {ticket:ticket.id, ...saved, branch, job, visit, worker:worker.value.trim(), minutes:Number(minutes.value)};
          await request('assign', {...fields, requestId:operationId(JSON.stringify(fields))});
          await overview();
          return 'Repair visit assigned.';
        }) : element('p', 'Schedule a visit in this project and save it before assigning the repair.'),
        button('Back to repair requests', overview));
    }
    async function propertyChange(ticket, accept) {
      const saved = binding(ticket.project);
      const {result} = await request(accept ? 'accept' : 'work-order', {ticket:ticket.id, revision:saved.revision});
      const accepted = accept ? result : result.revision;
      try { await studio.refreshSavedProject(saved.project, accepted); }
      catch (error) {
        check();
        await overview();
        return 'The change was saved. Reopen the Property Management project to see it.';
      }
      await overview();
      return accept ? 'Repair accepted and shared with the resident.' : `Work order WO-${result.number} opened.`;
    }
    function showTicket(ticket) {
      const card = element('article');
      card.append(element('h3', ticket.title), element('p', `${ticket.address} · ${ticket.status}`),
        element('p', ticket.description), element('small', 'Ticket ' + ticket.id));
      if (ticket.workOrder) card.append(element('p', 'Work order WO-' + ticket.workOrder));
      if (ticket.visit) card.append(element('p', [ticket.visit.title,ticket.visit.date,ticket.visit.start].filter(Boolean).join(' · ')));
      if (ticket.summary) card.append(element('h4', 'Repair result'), element('p', ticket.summary));
      if (ticket.reviewedAt) card.append(element('p', 'Accepted ' + new Date(ticket.reviewedAt).toLocaleDateString()));
      if (lane === 'property') {
        if (!ticket.workOrder) card.append(button('Open work order', () => propertyChange(ticket, false)));
        if (ticket.summary && !ticket.reviewedAt) card.append(button('Accept repair result', () => propertyChange(ticket, true)));
      }
      if (lane === 'field' && ticket.canAssign) card.append(button('Choose a scheduled visit', () => assign(ticket)));
      if (lane === 'field' && ticket.visit && !ticket.summary) {
        const summary = textInput(4000,true);
        const visit = ticket.visit;
        card.append(form('Submit repair result', [field('Result for the resident', summary)], async () => {
          await request('report', {ticket:ticket.id, assignment:visit.assignment, revision:visit.revision,
            requestId:operationId(visit.assignment), summary:summary.value.trim()});
          await overview();
          return 'Repair result sent for review.';
        }));
      }
      return card;
    }
    async function overview() {
      const page = await request('list', {lane, after:null});
      const tickets = element('section');
      tickets.setAttribute('aria-label', 'Repair requests');
      const more = button('Load more requests', async () => append(await request('list', {lane, after:next})));
      let next;
      function append(page) {
        tickets.append(...page.tickets.map(showTicket));
        next = page.next;
        more.hidden = !next;
      }
      append(page);
      body.replaceChildren();
      if (lane === 'resident') {
        body.append(page.addresses.length ? submitTicket(page.addresses) : element('p', 'Ask your property coordinator to enable repair requests for your address.'));
      } else if (lane === 'property' && page.teams.length) {
        body.append(button('Enable repair requests for a resident', () => configure(page.teams)));
      }
      body.append(button('Refresh requests', overview), element('h3', 'Repair requests'), tickets, more);
      if (!page.tickets.length) tickets.append(element('p', 'No repair requests yet.'));
    }
    void run(overview);
  }
}
