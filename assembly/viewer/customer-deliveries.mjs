const title = 'Delivery runs';
const states = {
  planned:'Ready for departure', departed:'En route', failed:'Failed attempt',
  delivered:'Delivery recorded', received:'Proof acknowledged', claimed:'Claim linked',
};

function node(tag, text) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  return el;
}

function field(caption, input) {
  const label = node('label', caption);
  label.className = 'staff-field';
  label.append(input);
  return label;
}

function select(rows, caption) {
  const control = node('select');
  control.required = true;
  control.add(new Option('Choose an option', ''));
  for (const [index,row] of rows.entries()) control.add(new Option(caption(row), String(index)));
  if (rows.length === 1) control.selectedIndex = 1;
  return control;
}

function textInput(tag, length, required = true) {
  const control = node(tag);
  control.required = required;
  control.maxLength = length;
  if (tag === 'textarea') control.rows = 3;
  return control;
}

function facts(rows) {
  const dl = node('dl');
  for (const [key,value] of rows) dl.append(node('dt', key), node('dd', value));
  return dl;
}

export function installCustomerDeliveries(studio, context, signal, app) {
  const launch = node('button', title);
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click', open, {signal});

  function open() {
    if (signal.aborted || !context.valid() || studio.element.querySelector('dialog[open]')) return;
    const dialog = node('dialog'), header = node('header'), top = node('div'), body = node('section'), status = node('p');
    dialog.className = 'binary-studio-staff';
    dialog.setAttribute('aria-label', title);
    status.setAttribute('role', 'status');
    const close = node('button', 'Close'), stop = () => dialog.close();
    close.type = 'button';
    close.onclick = stop;
    top.append(node('h2', title), close);
    header.append(top, status);
    dialog.append(header, body);
    studio.element.append(dialog);
    dialog.showModal();
    signal.addEventListener('abort', stop, {once:true});
    dialog.addEventListener('close', () => {
      signal.removeEventListener('abort', stop);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    }, {once:true});

    async function run(action) {
      if (!dialog.open || body.inert || !context.valid() || signal.aborted) return;
      body.inert = true;
      status.textContent = '';
      try { await action(); }
      catch (error) { if (dialog.open) status.textContent = error.message; }
      finally { body.inert = false; }
    }

    function request(op, fields, resource = 'fleet') {
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Delivery runs closed.', 'AbortError');
      return context.files.request(op, {resource, ...fields});
    }
    const call = (op, fields = {}) => request('delivery-run-' + op, fields);

    function button(caption, action) {
      const control = node('button', caption);
      control.type = 'button';
      control.onclick = () => run(action);
      return control;
    }

    function form(caption, fields, action) {
      const control = node('form'), submit = node('button', caption);
      submit.type = 'submit';
      control.append(...fields, submit);
      control.onsubmit = event => {
        event.preventDefault();
        void run(action);
      };
      return control;
    }

    const back = () => button('All delivery runs', directory);

    function savedProject(message) {
      const saved = studio.inspect();
      if (!saved.project || !saved.acceptedRevision || saved.dirty) throw Error(message);
      return {project:saved.project, revision:saved.acceptedRevision};
    }

    async function directory() {
      const data = await call('list');
      body.replaceChildren();
      if (app === 'crm' && data.businesses.length) body.append(button('Plan delivery', () => sources(data.businesses)));
      if (!data.runs.length) body.append(node('p', 'No assigned deliveries.'));
      for (const delivery of data.runs) {
        const card = node('article');
        card.append(node('h3', delivery.title), node('p', delivery.customer + ' · ' + states[delivery.state]),
          node('p', delivery.reference), button('Open delivery', async () => show(await call('details', {run:delivery.id}))));
        body.append(card);
      }
    }

    async function sources(businesses) {
      const saved = savedProject('Open and save the CRM project containing the won deal first.');
      const books = [];
      let after = null;
      do {
        const res = await request('project-list', {after});
        books.push(...res.projects);
        after = res.next;
      } while (after);
      body.replaceChildren(back(), node('h3', 'Choose the dispatch project'));
      if (!books.length) {
        body.append(node('p', 'Save the Fleet project with its vehicle and operator assignment first.'));
        return;
      }
      const company = select(businesses, row => row.name), fleet = select(books, row => row.title);
      body.append(form('Choose deal and vehicle', [field('Business', company), field('Saved Fleet project', fleet)], async () => {
        const source = {business:businesses[company.value].id, crm:saved.project, crmRevision:saved.revision,
          fleet:books[fleet.value].id, fleetRevision:books[fleet.value].acceptedRevision};
        plan(source, await call('options', source));
      }));
    }

    function plan(source, {deals, vehicles, drivers, receivers}) {
      body.replaceChildren(back(), node('h3', 'Assign the load'));
      if (!deals.length || !vehicles.length || !drivers.length || !receivers.length) {
        body.append(node('p', 'Save a won CRM deal and vehicle assignment, then appoint a driver and a customer receiver.'));
        return;
      }
      const deal = select(deals, row => row.title + ' · ' + row.customer);
      const vehicle = select(vehicles, row => row.vehicle_name + ' · ' + row.operator_name + ' · ' + row.depot_name);
      const driver = select(drivers, row => row.name), receiver = select(receivers, row => row.name);
      const day = node('input');
      day.type = 'date';
      day.required = true;
      vehicle.onchange = () => {
        day.min = vehicles[vehicle.value]?.starts || '';
        day.max = vehicles[vehicle.value]?.ends || '';
      };
      vehicle.onchange();
      const destination = textInput('input', 180), load = textInput('textarea', 600), runId = crypto.randomUUID();
      body.append(form('Save and assign delivery', [field('Won CRM deal', deal), field('Vehicle and operator', vehicle),
        field('Driver account', driver), field('Receiver account', receiver), field('Planned day', day),
        field('Delivery destination', destination), field('Assigned load', load)], async () => {
        const target = deals[deal.value], assigned = vehicles[vehicle.value];
        show(await call('plan', {...source, run:runId, pipeline:target.pipeline, deal:target.deal,
          depot:assigned.depot, assignment:assigned.assignment, driver:drivers[driver.value].id,
          receiver:receivers[receiver.value].id, day:day.value, destination:destination.value, load:load.value}));
      }));
    }

    function show(data) {
      const runId = data.id, subject = 'Delivery claim ' + data.reference;
      body.replaceChildren(back(), node('h3', data.title), node('p', states[data.state]),
        facts([['Delivery reference',data.reference],['Customer',data.customer],['Destination',data.destination],
          ['Assigned load',data.load],['Vehicle and operator',data.vehicle + ' · ' + data.operator],
          ['Driver account',data.driver],['Receiver account',data.receiver],['Planned day',data.day],
          ['CRM edition',data.crm],['Planned Fleet edition',data.planned]]));
      const list = node('ol');
      let departed = 0;
      for (const event of data.events) {
        const caption = event.kind === 'departed' ? (++departed === 1 ? 'Departed' : 'Retry departure') : states[event.kind];
        const li = node('li');
        li.append(node('strong', caption), node('div', new Date(event.at).toLocaleString() + ' · ' + event.actor),
          node('div', event.note), node('small', event.revision));
        list.append(li);
      }
      if (data.events.length) body.append(list);
      if (data.receipt) body.append(facts([['Acknowledged by',data.receipt.actor],
        ['Acknowledged at',new Date(data.receipt.signedAt).toLocaleString()]]));
      if (data.claim) body.append(facts([['Help Desk ticket', '#' + data.claim.ticket],
        ['Claim subject',data.claim.subject],['Help Desk edition',data.claim.revision]]));
      if (app === 'fleet' && data.roles.includes('driver')) {
        if (data.state === 'planned' || data.state === 'failed') {
          const caption = data.state === 'planned' ? 'Record departure' : 'Record retry departure';
          body.append(button(caption, () => eventForm(data, 'departed', caption, 'Departure note')));
        }
        if (data.state === 'departed') body.append(
          button('Record failed attempt', () => eventForm(data, 'failed', 'Record failed attempt', 'Failure reason')),
          button('Record delivery proof', () => eventForm(data, 'delivered', 'Record delivery proof', 'Delivery receipt reference')));
      }
      if (data.state === 'delivered' && data.roles.includes('receiver')) {
        body.append(button('Acknowledge delivery proof', async () => show(await call('receive', {run:runId}))));
      }
      if (data.state === 'received' && app === 'help-desk' && data.roles.includes('receiver')) {
        body.append(facts([['Subject for a Help Desk claim',subject]]),
          button('Attach saved Help Desk claim', async () => show(await call('attach-claim', {run:runId,
            ...savedProject('Save your Help Desk ticket with the displayed claim subject first.')}))));
      }
    }

    function eventForm(data, kind, caption, prompt) {
      const note = textInput('textarea', 300, kind !== 'departed'), eventId = crypto.randomUUID();
      body.replaceChildren(button('Back to delivery', () => show(data)), node('h3', caption),
        facts([['Delivery reference',data.reference],['Destination',data.destination]]),
        form('Sign ' + caption.toLowerCase(), [field(prompt, note)], async () =>
          show(await call('event', {run:data.id, event:eventId, kind, note:note.value}))));
    }

    void run(directory);
  }
}
