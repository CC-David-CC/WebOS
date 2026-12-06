const title = 'Van stock';
const statusNames = {
  planned: 'Ready to issue', issued: 'Issued to van', return: 'Unused parts awaiting return',
  reconciled: 'Stock reconciled', canceled: 'Canceled',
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

function setOptions(control, rows, caption) {
  control.replaceChildren(new Option('Choose an option', ''));
  for (const [index, row] of rows.entries()) control.add(new Option(caption(row), String(index)));
  if (rows.length === 1) control.selectedIndex = 1;
}

function select(rows, caption) {
  const control = node('select');
  control.required = true;
  setOptions(control, rows, caption);
  return control;
}

function number(unit, min, max) {
  const input = node('input');
  input.type = 'number';
  input.required = true;
  input.min = min;
  input.max = max;
  input.step = unit === 'each' ? '1' : '.001';
  return input;
}

function facts(rows) {
  const dl = node('dl');
  for (const [caption, value] of rows) dl.append(node('dt', caption), node('dd', value));
  return dl;
}

function money(value, currency) {
  return new Intl.NumberFormat(undefined, {style:'currency', currency}).format(value);
}

export function installVanStock(studio, context, signal, canPlan) {
  const launch = node('button', title);
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click', open, {signal});

  function open() {
    if (!context.valid() || signal.aborted || studio.element.querySelector('dialog[open]')) return;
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
      status.textContent = '';
      body.inert = true;
      try { await action(); }
      catch (error) { if (dialog.open) status.textContent = error.message; }
      finally { body.inert = false; }
    }

    function request(operation, fields, resource = 'field-service') {
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Van stock closed.', 'AbortError');
      return context.files.request(operation, {resource, ...fields});
    }
    const call = (op, fields = {}) => request('van-stock-' + op, fields);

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

    const back = () => button('All van stock', directory);

    async function projects(resource) {
      const result = [];
      let after = null;
      do {
        const page = await request('project-list', {after}, resource);
        result.push(...page.projects);
        after = page.next;
      } while (after);
      return result;
    }

    async function directory() {
      const data = await call('list');
      body.replaceChildren();
      if (canPlan && data.businesses.length) body.append(button('Plan job parts', () => pickSources(data.businesses)));
      if (!data.kits.length) body.append(node('p', 'No assigned parts handoffs.'));
      for (const kit of data.kits) {
        const card = node('article');
        card.append(node('h3', kit.title), node('p', kit.van + ' · ' + kit.day + ' · ' + statusNames[kit.state]),
          button('Open parts handoff', async () => show(await call('details', {kit:kit.id}))));
        body.append(card);
      }
    }

    async function pickSources(businesses) {
      const saved = studio.inspect();
      if (!saved.project || !saved.acceptedRevision || saved.dirty) {
        throw Error('Open and save the Field Service project containing the assigned visit first.');
      }
      const stockrooms = await projects('inventory');
      body.replaceChildren(back(), node('h3', saved.title));
      if (!stockrooms.length) {
        body.append(node('p', 'Save the warehouse and van locations together in Inventory first.'));
        return;
      }
      const business = select(businesses, row => row.name), stock = select(stockrooms, row => row.title);
      body.append(form('Choose job and stockroom', [field('Business', business), field('Saved stockroom', stock)], async () => {
        const source = {business:businesses[business.value].id, fieldProject:saved.project, fieldRevision:saved.acceptedRevision,
          stockProject:stockrooms[stock.value].id, stockRevision:stockrooms[stock.value].acceptedRevision};
        plan(source, await call('options', source));
      }));
    }

    function plan(source, {assignments, locations, workers, products}) {
      body.replaceChildren(back(), node('h3', 'Plan a warehouse issue'));
      if (!assignments.length || locations.length < 2 || !workers.length || !products.length) {
        body.append(node('p', 'Choose a saved assignment with priced job items and a stockroom with the warehouse, van and parts.'));
        return;
      }
      const visit = select(assignments, row => row.title + ' · ' + row.service_day + ' · ' + row.worker_name);
      const warehouse = select(locations, row => row.name), van = select(locations, row => row.name);
      const keeper = select(workers, row => row.name);
      const lines = node('div'), controls = [];
      const kit = crypto.randomUUID();
      let lineNumber = 0;

      const available = () => products.filter(row => Number(row.stock[locations[warehouse.value]?.id]) > 0);
      const add = button('Add part', () => addLine());

      function addLine() {
        const job = assignments[visit.value], stocked = available(), line = ++lineNumber;
        const product = select(stocked, row => row.name + ' · ' + row.sku);
        const jobItem = select(job.items, row => row.name + ' · ' + money(row.rate, job.currency));
        const quantity = number('each', '1', '');
        const control = {product, jobItem, quantity};
        const row = node('div');
        const remove = button('Remove part ' + line, () => {
          controls.splice(controls.indexOf(control), 1);
          row.remove();
          add.disabled = false;
          if (!controls.length) addLine();
        });
        product.onchange = jobItem.onchange = () => {
          const item = stocked[product.value], jobLine = job.items[jobItem.value];
          if (!item || !jobLine) return;
          quantity.min = quantity.step = item.unit === 'each' ? '1' : '.001';
          quantity.max = Math.min(item.stock[locations[warehouse.value].id], jobLine.quantity);
        };
        product.onchange();
        row.append(field('Stock part ' + line, product), field('Priced job line ' + line, jobItem),
          field('Quantity to issue ' + line, quantity), remove);
        lines.append(row);
        controls.push(control);
        add.disabled = controls.length >= Math.min(100, stocked.length, job.items.length);
      }

      function reset() {
        controls.length = 0;
        lineNumber = 0;
        lines.replaceChildren();
        add.disabled = !assignments[visit.value] || !available().length;
        if (!add.disabled) addLine();
      }
      function pickVisit() {
        setOptions(keeper, workers.filter(w => w.id !== assignments[visit.value]?.worker), row => row.name);
        reset();
      }
      visit.onchange = pickVisit;
      warehouse.onchange = reset;
      pickVisit();
      body.append(form('Save parts plan', [field('Assigned visit', visit), field('Warehouse', warehouse), field('Van', van),
        field('Warehouse storekeeper', keeper), lines, add], async () => {
        if (warehouse.value === van.value) throw Error('Choose a separate warehouse and van.');
        if (!controls.length) throw Error('Choose at least one stocked part.');
        const job = assignments[visit.value], stocked = available();
        const picked = controls.map(({product, jobItem, quantity}) => ({
          product:stocked[product.value].id, jobLine:job.items[jobItem.value].id, quantity:Number(quantity.value),
        }));
        if (new Set(picked.map(l => l.product)).size !== picked.length ||
          new Set(picked.map(l => l.jobLine)).size !== picked.length) throw Error('Select each part and priced line once.');
        const keepers = workers.filter(w => w.id !== job.worker);
        show(await call('plan', {...source, kit, assignment:job.assignment, keeper:keepers[keeper.value].id,
          warehouse:locations[warehouse.value].id, van:locations[van.value].id, lines:picked}));
      }));
    }

    function show(data) {
      const kit = data.id;
      const revisions = [['issued','Warehouse issue edition'], ['installed','Installation stock edition'],
        ['returned','Warehouse return edition']];
      body.replaceChildren(back(), node('h3', data.title), node('p', statusNames[data.state]),
        facts([['Visit date', data.day], ['Warehouse', data.warehouse], ['Van', data.van],
          ['Warehouse storekeeper', data.warehouseWorker], ['Technician', data.technician],
          ...(data.customer ? [['Customer', data.customer]] : []),
          ...revisions.filter(([phase]) => data.revisions[phase]).map(([phase, caption]) => [caption, data.revisions[phase]]),
          ...(data.completion ? [['Visit completion',data.completion]] : [])]));
      const list = node('ul');
      for (const line of data.lines) {
        const item = node('li', line.name + ' · ' + line.sku);
        const quantities = data.state === 'planned' || data.state === 'canceled'
          ? [line.allocated + ' ' + line.unit + ' planned']
          : [line.allocated + ' issued', line.inVan + ' in van',
            ...(line.installed === null ? [] : [line.installed + ' installed']),
            ...(line.installed === null && !line.returned ? [] : [line.returned + ' returned']),
          ].map(text => text.replace(/^([\d.]+) /, '$1 ' + line.unit + ' '));
        if (line.rate !== null) quantities.push(money(line.rate, data.currency) + ' per ' + line.unit);
        item.append(node('div', quantities.join(' · ')));
        list.append(item);
      }
      body.append(list);
      if (data.state === 'planned') {
        if (data.roles.includes('warehouse')) body.append(button('Sign warehouse issue', async () => show(await call('issue', {kit}))));
        if (data.roles.includes('manager')) body.append(button('Cancel parts plan', async () => show(await call('cancel', {kit}))));
      }
      if (data.state === 'issued' && !data.recoverable && data.roles.includes('technician')) {
        const controls = data.lines.map(line => number(line.unit, 0, line.allocated));
        body.append(form('Sign installed parts', data.lines.map((line, i) => field('Installed ' + line.name, controls[i])),
          async () => show(await call('install', {kit, amounts:controls.map(input => Number(input.value))}))));
      }
      if ((data.state === 'return' || data.recoverable) && data.roles.includes('warehouse')) {
        body.append(button(data.recoverable ? 'Sign recovery of all issued parts' : 'Sign warehouse return',
          async () => show(await call('return', {kit}))));
      }
      if (data.roles.includes('manager') && data.state === 'reconciled' && data.completion && !data.invoice) {
        body.append(button('Draft parts invoice', () => billing(data)),
          node('p', 'Bill the installed parts here. Keep labor and other charges on their own lines.'));
      }
      if (data.invoice) body.append(facts([['Parts invoice',data.invoice.number],
        ['Price before tax and discounts', money(data.invoice.partsSubtotal, data.currency)],
        ['Invoice edition',data.invoice.issued || data.invoice.draft]]),
        node('p', data.invoice.status === 'void' ? 'Voided in Invoicing'
          : data.invoice.issued ? 'Issued in Invoicing' : 'Review and issue in Invoicing'));
    }

    async function billing(data) {
      const books = await projects('invoicing');
      body.replaceChildren(button('Back to parts handoff', () => show(data)), node('h3', 'Create the parts invoice'));
      if (!books.length) {
        body.append(node('p', 'Save an Invoicing project for the business first.'));
        return;
      }
      const book = select(books, row => row.title);
      body.append(form('Create parts invoice draft', [field('Saved Invoicing project', book)], async () => {
        const selected = books[book.value];
        show(await call('invoice', {kit:data.id, project:selected.id, revision:selected.acceptedRevision}));
      }));
    }

    void run(directory);
  }
}
