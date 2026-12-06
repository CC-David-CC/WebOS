const title = 'Regional reports';
const metrics = {
  cash:'Bank balances', receivable:'Accounts receivable', payable:'Accounts payable',
  revenue:'Sales income', costOfSales:'Cost of goods sold', expenses:'Operating expenses',
  otherIncome:'Other income', otherExpenses:'Other expenses', inventoryAsset:'Inventory in Accounting',
  inventoryStockValue:'Stock value in Inventory',
};
const number = new Intl.NumberFormat();

function node(tag, text) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  return element;
}

function field(text, control) {
  const label = node('label', text);
  label.className = 'staff-field';
  label.append(control);
  return label;
}

function input(type, value = '', maxLength) {
  const element = node('input');
  element.type = type;
  element.value = value;
  element.required = true;
  if (maxLength) element.maxLength = maxLength;
  return element;
}

function facts(entries) {
  const list = node('dl');
  for (const [label, value] of entries) list.append(node('dt', label), node('dd', value));
  return list;
}

function money(value, currency) {
  const amount = BigInt(value), magnitude = amount < 0n ? -amount : amount;
  const fraction = magnitude % 100n;
  return (amount < 0n ? '−' : '') + number.format(magnitude / 100n)
    + (fraction ? '.' + String(fraction).padStart(2, '0') : '') + ' ' + (currency === 'XCC' ? 'CC' : currency);
}

function amounts(values, currency) {
  return facts(Object.entries(metrics).filter(([key]) => key in values)
    .map(([key, label]) => [label, money(values[key], currency)]));
}

function article(heading, ...contents) {
  const card = node('article');
  card.append(node('h4', heading), ...contents);
  return card;
}

function select(rows, label, placeholder) {
  const control = node('select');
  if (placeholder) control.add(new Option(placeholder, ''));
  rows.forEach((row, i) => control.add(new Option(label(row), String(i))));
  control.pick = () => control.value === '' ? null : rows[Number(control.value)];
  return control;
}

export function installRegionalConsolidation(studio, context, signal) {
  const launch = node('button', title);
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click', open, {signal});

  function open() {
    if (!context.valid() || signal.aborted || studio.element.querySelector('dialog[open]')) return;
    const dialog = node('dialog'), header = node('header'), top = node('div'), body = node('section');
    const close = node('button', 'Close'), status = node('p');
    close.type = 'button';
    close.onclick = () => dialog.close();
    dialog.className = 'binary-studio-staff';
    dialog.setAttribute('aria-label', title);
    status.setAttribute('role', 'status');
    top.append(node('h2', title), close);
    header.append(top, status);
    dialog.append(header, body);
    studio.element.append(dialog);
    dialog.showModal();
    const stop = () => dialog.close();
    signal.addEventListener('abort', stop, {once:true});
    dialog.addEventListener('close', () => {
      signal.removeEventListener('abort', stop);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    }, {once:true});

    const request = (operation, fields = {}) =>
      context.files.request(operation, {resource:'accounting', ...fields});
    async function run(action) {
      if (!dialog.open || body.inert || signal.aborted || !context.valid()) return;
      body.inert = true;
      status.textContent = '';
      try { await action(); }
      catch (error) { if (dialog.open) status.textContent = error.message; }
      finally { body.inert = false; }
    }

    function button(text, action) {
      const control = node('button', text);
      control.type = 'button';
      control.onclick = () => void run(action);
      return control;
    }

    function form(text, controls, action) {
      const container = node('form'), submit = node('button', text);
      submit.type = 'submit';
      container.append(...controls, submit);
      container.onsubmit = event => {
        event.preventDefault();
        void run(action);
      };
      return container;
    }

    const back = () => button('All regional reports', dashboard);
    const openLocal = id => request('regional-local-open', {id}).then(showLocal);
    const openGroup = id => request('regional-group-open', {id}).then(showGroup);

    async function dashboard() {
      const data = await request('regional-dashboard');
      body.replaceChildren();
      if (data.scopes.length) body.append(button('New local report', () => chooseScope(data.scopes)));
      const owned = data.locals.filter(local => local.groupEligible);
      if (new Set(owned.map(local => local.business)).size >= 2)
        body.append(button('New group report', () => configureGroup(data, owned)));
      body.append(node('h3', 'Local reports'));
      if (!data.locals.length) body.append(node('p', 'No issued local reports for your locations.'));
      for (const row of data.locals) body.append(article(row.title, node('p', row.through+' · '+row.currency),
        button('Open local report', () => openLocal(row.id))));
      if (data.groups.length) body.append(node('h3', 'Group reports'));
      for (const row of data.groups) body.append(article(row.title, node('p', row.through),
        button('Open group report', () => openGroup(row.id))));
    }

    function chooseScope(scopes) {
      const selection = select(scopes, s => s.company+' · '+s.location);
      body.replaceChildren(back(), form('Choose source books', [field('Business and location', selection)],
        () => configureLocal(selection.pick())));
    }

    async function configureLocal({business, scope, company, location}) {
      const options = await request('regional-options', {business, scope});
      const edition = option => option.accepted+' · edition '+option.ordinal;
      const accounting = select(options.filter(o => o.kind === 'accounting'),
        o => [o.title, o.book_name, o.currency, edition(o)].filter(Boolean).join(' · '), 'Choose an Accounting book');
      accounting.required = true;
      const inventory = select(options.filter(o => o.kind === 'inventory'), o => o.title+' · '+edition(o), 'No Inventory snapshot');
      const today = new Date().toISOString().slice(0, 10);
      const caption = input('text', (company+' local report').slice(0, 120), 120);
      const starts = input('date', today.slice(0, 7)+'-01'), through = input('date', today);
      starts.max = through.max = today;
      const id = crypto.randomUUID();
      body.replaceChildren(back(), node('h3', company+' · '+location),
        form('Issue local report', [field('Report name', caption), field('Period starts (UTC)', starts),
          field('Closing date (UTC)', through), field('Accounting book', accounting), field('Inventory snapshot', inventory)],
        async () => {
          const book = accounting.pick(), stock = inventory.pick();
          showLocal(await request('regional-issue-local', {id, business, scope, title:caption.value.trim(),
            starts:starts.value, through:through.value,
            accounting:{project:book.id, revision:book.revision, book:book.book},
            inventory:stock && {project:stock.id, revision:stock.revision}}));
        }));
    }

    function checks(heading, rows, describe) {
      const group = node('fieldset');
      group.append(node('legend', heading));
      const controls = rows.map(row => {
        const checkbox = node('input');
        checkbox.type = 'checkbox';
        checkbox.style.width = 'auto';
        const label = field(describe(row), checkbox);
        label.prepend(checkbox);
        group.append(label);
        return {row, checkbox};
      });
      return {group, chosen: () => controls.filter(({checkbox}) => checkbox.checked).map(({row}) => row.id)};
    }

    function configureGroup(data, localRows) {
      const caption = input('text', 'Regional group report', 120);
      const currency = input('text', 'USD', 3);
      currency.pattern = '[A-Z]{3}';
      const locals = checks('Local reports', localRows, r => r.title+' · '+r.through+' · '+r.currency);
      const rates = checks('Approved closing rates', data.rates,
        r => r.basis+' · '+r.observed+' · '+r.quote+' '+r.counter+' per '+r.base);
      const trades = checks('Matched internal trades', data.trades, r =>
        r.title+' · '+r.number+' · '+r.through+' · Issued '+new Date(r.issued_at).toISOString().slice(11, 19)+' UTC');
      if (!data.rates.length) rates.group.append(node('p', 'No approved closing rates available.'));
      if (!data.trades.length) trades.group.append(node('p', 'No matched internal trades available.'));
      const id = crypto.randomUUID();
      body.replaceChildren(back(), form('Issue group report', [field('Report name', caption),
        field('Reporting currency', currency), locals.group, rates.group, trades.group], async () => {
        if (locals.chosen().length < 2) throw Error('Choose at least two local reports.');
        showGroup(await request('regional-issue-group', {id, title:caption.value.trim(), currency:currency.value,
          locals:locals.chosen(), rates:rates.chosen(), trades:trades.chosen()}));
      }));
    }

    function reportHeader(report) {
      body.replaceChildren(back(), node('h3', report.title),
        node('p', report.starts+' through '+report.through+' UTC'),
        button('Download report data', () => {
          const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)+'\n'], {type:'application/json'}));
          const link = node('a');
          link.href = url;
          link.download = 'regional-report-'+report.id+'.json';
          link.click();
          setTimeout(() => URL.revokeObjectURL(url), 1000);
        }));
    }

    function showLocal(report) {
      reportHeader(report);
      const {accounting, inventory} = report;
      body.append(node('p', report.company+' · '+report.location),
        article('Accounting · '+accounting.currency, facts([
          ['Source book', accounting.title], ['Accepted revision', accounting.revision], ['Reporting basis', 'Accrual'],
        ]), amounts(accounting.amounts, accounting.currency)));
      if (inventory) body.append(article('Inventory · '+inventory.currency, facts([
        ['Source book', inventory.title], ['Accepted revision', inventory.revision],
        ['Snapshot date (UTC)', inventory.acceptedOn], ['Stock value', money(inventory.stockValue, inventory.currency)],
      ]), ...inventory.items.map(item => node('p',
        [item.item,item.sku,item.location,item.quantity+' '+(item.unit ?? '')].filter(Boolean).join(' · ')))));
    }

    function showGroup(report) {
      reportHeader(report);
      body.append(article('Included companies', facts(report.ownership.map(row => [row.company,
        'Ownership from '+row.ownershipSince.slice(0, 10)]))),
        article('Translated totals · '+report.currency, Object.keys(report.translated).length
          ? amounts(report.translated, report.currency) : node('p', 'No totals available in the reporting currency.')));
      if (report.performancePending)
        body.append(node('p', 'Some internal profit adjustments require matching sales and inventory cost entries.'));
      for (const row of report.native) body.append(article(
        row.currency+(row.untranslated ? ' · No approved translation rate' : ' · Native totals'),
        amounts(row.amounts, row.currency)));
      if (report.rates.length) body.append(article('Closing rates', ...report.rates.map(rate => facts([
        ['Rate basis', rate.basis], ['Effective date', rate.observed],
        ['Approved quote', rate.quote+' '+rate.counter+' per '+rate.base],
        ['Source revision', rate.source], ['Report SHA-256', rate.digest],
      ]))));
      if (report.eliminations.length) body.append(article('Internal trade eliminations',
        ...report.eliminations.map(row => facts([
          ['Invoice', row.invoice], ['Selling company', row.seller], ['Buying company', row.buyer],
          ['Receivable removed', money(row.receivable, row.currency)], ['Payable removed', money(row.payable, row.currency)],
          ['Sales income removed', money(row.revenue, row.currency)],
          ['Cost of goods sold removed', money(row.costOfSales, row.currency)],
          ['External Treasury expense retained', money(row.externalFee, row.currency)],
          ...(row.performancePending ? [['Profit adjustment', 'Source journals need review']] : []),
        ]))));
      body.append(node('h3', 'Local sources'));
      for (const local of report.locations) body.append(article(local.title, node('p', local.company+' · '+local.location),
        button('Open local report', () => openLocal(local.id))));
    }

    void run(dashboard);
  }
}
