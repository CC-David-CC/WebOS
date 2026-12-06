const title = 'Cash forecast';
const number = new Intl.NumberFormat();
const sourceNames = {accounting:'Accounting', inventory:'Inventory', invoicing:'Invoicing', contracts:'Contracts'};
const items = {bill:'Supplier bill', invoice:'Customer invoice', invoicing:'Issued invoice', 'stock-on-order':'Stock on order',
  'stock-unbilled':'Received stock awaiting a bill', contract:'Contract commitment'};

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

function facts(entries) {
  const list = node('dl');
  for (const [key, value] of entries) list.append(node('dt', key), node('dd', value));
  return list;
}

function money(value, currency, whole = false) {
  const amount = BigInt(value), magnitude = amount < 0n ? -amount : amount;
  const divisor = whole ? 1n : 100n;
  const fraction = magnitude % divisor;
  return (amount < 0n ? '−' : '') + number.format(magnitude / divisor)
    + (fraction ? '.' + String(fraction).padStart(2, '0') : '') + ' ' + currency;
}

function walletFacts(wallet) {
  const cc = value => money(value, 'CC', true);
  return facts([
    ['Available regular CC', cc(wallet.regularAvailable)], ['Pending regular holds', cc(wallet.regularHeld)],
    ['Trial credit', cc(wallet.trialSettled)], ['Pending trial holds', cc(wallet.trialHeld)],
    ['Protected trial renewal credit', cc(wallet.trialProtected)], ['Available trial for services', cc(wallet.trialAvailable)],
  ]);
}

export function installCashForecast(studio, context, signal) {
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

    const request = (operation, fields = {}) => context.files.request('forecast-' + operation,
      {resource:'accounting', ...fields});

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

    const back = () => button('All forecasts', list);
    const day = offset => new Date(Date.now()+offset*86400000).toISOString().slice(0, 10);

    async function list() {
      const forecasts = await request('list');
      body.replaceChildren(button('New cash forecast', chooseScope), node('h3', 'Saved forecasts'));
      if (!forecasts.length) body.append(node('p', 'No forecasts for your businesses or locations.'));
      for (const forecast of forecasts) {
        const card = node('article');
        card.append(node('h4', forecast.title), node('p', forecast.company+' · '+forecast.location),
          button('Open forecast', () => show(forecast.id, day(30))));
        body.append(card);
      }
    }

    async function chooseScope() {
      const scopes = await request('scopes');
      body.replaceChildren(back(), node('h3', 'Choose the business and location'));
      if (!scopes.length) {
        body.append(node('p', 'A management or bookkeeping appointment is required.'));
        return;
      }
      const selection = node('select');
      scopes.forEach((s, i) => selection.add(new Option(s.company+' · '+s.location, String(i))));
      body.append(form('Choose source books', [field('Business and location', selection)], () => configure(scopes[Number(selection.value)])));
    }

    async function configure({business, scope, company, location}) {
      const options = await request('options', {business, scope});
      body.replaceChildren(back(), node('h3', company+' · '+location));
      const caption = node('input');
      caption.required = true;
      caption.maxLength = 120;
      caption.value = company+' cash forecast';
      const checks = [];
      const groups = Object.entries(sourceNames).map(([kind, name]) => {
        const group = node('fieldset');
        group.append(node('legend', name));
        for (const option of options.filter(row => row.kind === kind)) {
          const selected = {kind, project:option.id, revision:option.revision, book:option.book};
          const caption = option.title + (option.book_name ? ' · '+option.book_name+' · '+option.currency : '');
          const add = (text, choice) => {
            const control = node('input');
            control.type = 'checkbox';
            control.style.width = 'auto';
            control.style.marginInlineEnd = '.4rem';
            const label = node('label', text);
            label.style.display = 'block';
            label.prepend(control);
            checks.push({control, selected, choice});
            group.append(label);
          };
          if (kind === 'contracts') {
            for (const term of option.commitments) add(term.title+' · '+term.duty+' · '+term.due,
              {agreement:term.agreement, obligation:term.obligation});
          } else add(caption, null);
        }
        if (group.childElementCount === 1) group.append(node('p', 'No saved sources available.'));
        return group;
      });
      const id = crypto.randomUUID();
      body.append(form('Save forecast sources', [field('Forecast name', caption), ...groups], async () => {
        const byBook = new Map();
        for (const check of checks.filter(({control}) => control.checked)) {
          const base = byBook.get(check.selected) ?? {...check.selected};
          if (check.choice) (base.agreements ??= []).push(check.choice);
          byBook.set(check.selected, base);
        }
        const sources = [...byBook.values()];
        if (!sources.some(source => source.kind === 'accounting')) throw Error('Choose at least one Accounting book.');
        const saved = await request('register', {id, business, scope, title:caption.value.trim(), sources});
        await show(saved.id, day(30));
      }));
    }

    async function show(id, through) {
      const report = await request('open', {id, through});
      const until = node('input');
      until.type = 'date';
      until.required = true;
      until.min = report.observedDay;
      until.max = day(366);
      until.value = report.through;
      body.replaceChildren(back(), node('h3', report.title), node('p', report.company+' · '+report.location),
        form('Refresh forecast', [field('Through (UTC)', until)], () => show(id, until.value)));
      for (const amount of report.totals) {
        const card = node('article'), native = v => money(v, amount.currency);
        card.append(node('h4', amount.currency), facts([
          ['Operating cash', native(amount.opening)], ['Client and restricted funds', native(amount.clientFunds)],
          ['Dated receipts due', native(amount.incoming)], ['Dated payments due', native(amount.outgoing)],
          ['Projected operating cash', native(amount.projected)], ['Undated net amounts', native(amount.undated)],
        ]));
        body.append(card);
      }
      const cc = value => money(value, 'CC', true), plan = report.plannedTransfers;
      body.append(node('h3', 'Organization wallet'));
      if (report.wallet) body.append(walletFacts(report.wallet));
      const entries = [['Payer', report.company], ['Planned CC principal', cc(plan.principal)], ['Planned Treasury fees', cc(plan.fees)]];
      if (plan.projected !== null) entries.push(['Projected available regular CC', cc(plan.projected)]);
      body.append(facts(entries));
      for (const payment of plan.items) {
        const card = node('article');
        card.append(node('h4', payment.title), facts([
          ['Due', payment.due], ['Principal', cc(payment.principal)], ['Treasury fee', cc(payment.fee)],
          ['Recipient', payment.payee], ['Ledger payment purpose', payment.purpose],
        ]));
        if (payment.planned && report.canPlan) card.append(button('Cancel planned payment', () => cancel(report, payment)));
        body.append(card);
      }
      if (report.canPlan) body.append(button('Plan CC payment', () => paymentForm(report)));

      const commitments = node('details');
      commitments.append(node('summary', 'Outstanding commitments and receipts'));
      if (!report.items.length) commitments.append(node('p', 'No outstanding amounts through this date.'));
      for (const item of report.items) {
        const card = node('article');
        card.append(node('h4', item.title), facts([
          ['Source', items[item.kind]], ['Due', item.due ?? 'Needs a date'],
          ['Payer', item.charged_to === report.payer ? report.company : item.charged_to],
          ['Cash change', money(item.change, item.currency)], ['Reference', item.reference ?? item.id], ['Revision', item.revision],
        ]));
        commitments.append(card);
      }
      const originals = node('details');
      originals.append(node('summary', 'Source book revisions'), facts(report.sources.map(s=>[s.title, s.revision])));
      const personal = node('details');
      personal.append(node('summary', 'Your separate wallet'), walletFacts(report.personalWallet));
      body.append(commitments, originals, personal, button('Download forecast', () => {
        const {personalWallet, ...companyReport} = report;
        const url = URL.createObjectURL(new Blob([JSON.stringify(companyReport, null, 2)+'\n'], {type:'application/json'}));
        const link = node('a');
        link.href = url;
        link.download = 'cash-forecast-'+report.through+'.json';
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }));
    }

    function paymentForm(report) {
      const labelName = node('input'), due = node('input'), kind = node('select'), recipient = node('input'), principal = node('input');
      labelName.required = due.required = recipient.required = principal.required = true;
      labelName.maxLength = 120;
      due.type = 'date';
      due.min = report.observedDay;
      due.max = day(366);
      due.value = report.observedDay;
      kind.add(new Option('WebOS account', 'account'));
      kind.add(new Option('Organization', 'organization'));
      principal.inputMode = 'numeric';
      principal.pattern = '[1-9][0-9]{0,13}';
      const destination = field('Recipient username', recipient);
      kind.onchange = () => { destination.firstChild.textContent = kind.value === 'organization' ? 'Recipient organization reference' : 'Recipient username'; };
      const payment = crypto.randomUUID();
      body.replaceChildren(button('Back to forecast', () => show(report.id, report.through)), node('h3', 'Plan CC payment'),
        form('Save planned payment', [field('Payment description', labelName), field('Due (UTC)', due),
          field('Recipient type', kind), destination, field('Principal (CC)', principal)], async () => {
          await request('plan-payment', {id:report.id, payment, title:labelName.value.trim(), due:due.value,
            recipientType:kind.value, recipient:recipient.value.trim(), principal:principal.value.trim()});
          await show(report.id, report.through);
        }));
    }

    function cancel(report, payment) {
      body.replaceChildren(node('h3', 'Cancel '+payment.title+'?'), button('Keep planned payment', () => show(report.id, report.through)),
        button('Confirm cancellation', async () => {
          await request('cancel-payment', {id:report.id, payment:payment.id});
          await show(report.id, report.through);
        }));
    }

    void run(list);
  }
}
