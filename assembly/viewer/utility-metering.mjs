function element(tag, caption) {
  const node = document.createElement(tag);
  if (caption !== undefined) node.textContent = caption;
  return node;
}

function field(caption, input) {
  const row = element('div');
  row.className = 'utility-field';
  const label = element('label', caption);
  input.id = 'utility-' + crypto.randomUUID();
  label.htmlFor = input.id;
  row.append(label, input);
  return row;
}

function input(type = 'text', length = 400) {
  const node = element('input');
  node.type = type;
  node.maxLength = length;
  node.required = true;
  return node;
}

function decimal(length) {
  const node = input('text', length);
  node.inputMode = 'decimal';
  return node;
}

function choose(items, caption = row => row.name, value = row => row.id) {
  const node = element('select');
  node.add(new Option('Choose an option', ''));
  for (const item of items) node.add(new Option(caption(item), value(item)));
  if (items.length === 1) node.selectedIndex = 1;
  node.required = true;
  return node;
}

function cents(text) {
  const match = /^(\d{1,6})(?:\.(\d{1,2}))?$/.exec(text.trim());
  if (!match) throw Error('Enter a tariff with up to two decimal places.');
  const value = Number(match[1])*100 + Number((match[2] ?? '').padEnd(2,'0'));
  if (value < 1 || value > 10_000_000) throw Error('Enter a positive tariff within range.');
  return value;
}

const numbers = new Intl.NumberFormat();
function money(amount, currency) {
  const units = BigInt(amount);
  const abs = units < 0n ? -units : units;
  return `${currency} ${units < 0n ? '−' : ''}${numbers.format(abs/100n)}.${String(abs%100n).padStart(2,'0')}`;
}

function facts(pairs) {
  const node = element('dl');
  for (const [label,value] of pairs) node.append(element('dt', label), element('dd', value));
  return node;
}

function article(title, ...children) {
  const node = element('article');
  node.append(element('h3',title), ...children);
  return node;
}

export function installUtilityMetering(studio, context, signal, host, desk) {
  const title = desk ? 'Utility meters and billing' : 'Meter readings';
  const launch = element('button', title);
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click',() => open(),{signal});
  return {list:() => call('reader-list'), open};

  async function call(operation, fields = {}) {
    if (signal.aborted || !context.valid()) throw new DOMException('Account session ended.','AbortError');
    const result = await context.files.request('utility-' + operation,{resource:'asset-register',...fields});
    if (signal.aborted || !context.valid()) throw new DOMException('Account session ended.','AbortError');
    return result;
  }

  function open(assignment = null) {
    if (signal.aborted || !context.valid() || studio.element.querySelector('dialog[open]')) return;
    const dialog = element('dialog');
    dialog.className = 'binary-studio-utility';
    dialog.setAttribute('aria-label',title);
    const header = element('header'), top = element('div'), body = element('section'), feedback = element('p');
    feedback.setAttribute('role','status');
    const close = element('button','Close');
    close.type = 'button';
    const dismiss = () => dialog.close();
    close.onclick = dismiss;
    top.append(element('h2',title),close);
    header.append(top,feedback);
    dialog.append(header,body);
    studio.element.append(dialog);
    dialog.showModal();
    signal.addEventListener('abort',dismiss,{once:true});
    dialog.addEventListener('close',() => {
      signal.removeEventListener('abort',dismiss);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    },{once:true});

    const requests = new Map();
    async function query(operation, fields = {}, withId = false) {
      const key = JSON.stringify([operation, fields]);
      if (withId) {
        if (!requests.has(key)) requests.set(key,crypto.randomUUID());
        fields = {...fields,target:requests.get(key)};
      }
      const result = await call(operation,fields);
      if (!dialog.open) throw new DOMException('Closed utility panel.','AbortError');
      if (withId) requests.delete(key);
      return result;
    }
    async function run(work) {
      if (body.inert || !dialog.open) return;
      body.inert = true;
      feedback.textContent = '';
      try { feedback.textContent = await work() ?? ''; }
      catch (error) { if (dialog.open && error.name !== 'AbortError') feedback.textContent = error.message; }
      finally { body.inert = false; }
    }
    function button(caption, work) {
      const node = element('button',caption);
      node.type = 'button';
      node.onclick = () => void run(work);
      return node;
    }
    function form(caption, children, work) {
      const node = element('form'), submit = element('button', caption);
      submit.type = 'submit';
      node.append(...children,submit);
      node.onsubmit = event => { event.preventDefault(); void run(work); };
      return node;
    }
    function replace(...nodes) {
      body.replaceChildren(...nodes);
      dialog.scrollTop = 0;
    }

    async function deskList() {
      const data = await query('list');
      replace();
      if (data.towns.length) {
        const town = choose(data.towns);
        body.append(form('Register a service meter',[field('Utility organization',town)],() => register(town.value)));
      }
      for (const row of data.meters) body.append(article(row.address,element('p',`${row.town} · Meter ${row.serial}`),
        button('Open meter history',() => meter(row.id))));
      if (!data.meters.length) body.append(element('p','No utility histories are available to your account.'));
    }

    async function register(town) {
      const saved = studio.inspect();
      if (!saved.project || !saved.acceptedRevision || saved.dirty) throw Error('Open the original Asset Register project and save any pending edits.');
      const source = {town,project:saved.project,revision:saved.acceptedRevision};
      const data = await query('options',source);
      replace(button('Back to meters',deskList));
      if (!data.equipment.length || !data.customers.length) {
        body.append(element('p','Save an active serialized meter and confirm its customer in My businesses.'));
        return;
      }
      const equipment = choose(data.equipment,row => `${row.name} · ${row.serial}`);
      const customer = choose(data.customers);
      const address = input('text',300), unit = input('text',24), currency = input('text',3);
      const suggestAddress = () => { if (!address.value) address.value = data.equipment.find(row => row.id === equipment.value)?.address ?? ''; };
      equipment.onchange = suggestAddress;
      suggestAddress();
      body.append(form('Save service meter',[field('Meter equipment',equipment),field('Utility customer',customer),field('Service address',address),
        field('Meter unit',unit),field('Tariff currency',currency)],async () => {
        const receipt = await query('register',{...source,equipment:equipment.value,customer:customer.value,address:address.value.trim(),
          unit:unit.value.trim(),currency:currency.value.trim().toUpperCase()},true);
        await meter(receipt.id);
        return 'Service meter registered.';
      }));
    }

    function openPeriod(doc) {
      const starts = input('date'), ends = input('date'), opening = decimal(17), tariff = decimal(10), basis = input();
      const previous = doc.cycles[0]?.readings.find(row => row.kind === 'actual');
      if (previous) {
        starts.value = previous.date;
        opening.value = previous.index;
      }
      replace(button('Back to meter history',() => meter(doc.id)),form('Open billing period',[
        field('Opening reading date',starts),field('Scheduled closing date',ends),field('Opening meter index',opening),
        field(`Tariff per ${doc.unit} in ${doc.currency}`,tariff),field('Tariff basis',basis)
      ],async () => {
        await query('period',{meter:doc.id,starts:starts.value,ends:ends.value,opening:opening.value.trim(),
          tariff:cents(tariff.value),basis:basis.value.trim()},true);
        await meter(doc.id);
        return 'Billing period saved.';
      }));
    }

    function estimate(doc, cycle) {
      const index = decimal(17), note = input();
      replace(button('Back to meter history',() => meter(doc.id)),element('h3',doc.address),form('Save estimate',[
        field('Estimated closing index',index),field('Estimate reason',note)
      ],async () => {
        await query('estimate',{cycle:cycle.id,index:index.value.trim(),note:note.value.trim()},true);
        await meter(doc.id);
        return 'Estimate saved in the meter history.';
      }));
    }

    async function assign(doc, cycle) {
      const visits = await query('visit-options',{cycle:cycle.id});
      replace(button('Back to meter history',() => meter(doc.id)));
      if (!visits.length) {
        body.append(element('p','Assign a visit in Field Service for the closing date or later.'));
        return;
      }
      const picker = choose(visits,row => `${row.date} · ${row.start} · ${row.workerName} · ${row.title}`);
      body.append(form('Link meter visit',[field('Assigned Field Service visit',picker)],async () => {
        await query('assign-visit',{cycle:cycle.id,assignment:picker.value});
        await meter(doc.id);
        return 'The meter reader can open the request from their assigned visits.';
      }));
    }

    function draft(doc, reading) {
      const book = choose(doc.books), due = input('date');
      replace(button('Back to meter history',() => meter(doc.id)),element('h3','Utility invoice'),
        facts([['Usage',`${reading.usage} ${doc.unit}`],['Charge',money(reading.amount,doc.currency)]]),
        form('Create utility invoice draft',[field('Utility invoice book linked to Accounting',book),field('Invoice due date',due)],async () => {
          const choice = doc.books.find(row => row.id === book.value);
          const receipt = await query('bill',{reading:reading.id,project:choice.id,revision:choice.revision,due:due.value});
          await meter(doc.id);
          return `Draft ${receipt.number} saved. Open Invoicing to issue and save it.`;
        }));
    }

    function readingCard(doc, cycle, reading, actual) {
      const tag = reading.kind === 'estimate' ? 'Estimated reading' : 'Field reading';
      const card = article(tag, facts([['Reading date',reading.date],['Closing index',`${reading.index} ${doc.unit}`],
        ['Usage since opening',`${reading.usage} ${doc.unit}`],['Charge',money(reading.amount,doc.currency)],['Recorded by',reading.by ?? 'Utility staff']]),
        element('p',reading.note));
      if (reading.fieldRevision && doc.staff) card.append(element('p','Signed Field Service revision ' + reading.fieldRevision));
      const bill = reading.bill;
      if (bill) {
        const state = {draft:'Draft',sent:'Issued',void:'Voided'}[bill.status] ?? bill.status;
        card.append(element('h4',`${bill.number} · ${state}`),facts([['Invoice total',money(bill.total,doc.currency)],
          ['Remaining on this invoice',money(bill.remaining,doc.currency)],['Due',bill.due]]));
        for (const item of bill.payments) {
          card.append(element('h4',`${BigInt(item.amount) > 0n ? 'Installment' : 'Refund'} · ${item.date}`),
            facts([['Amount',money(item.amount,doc.currency)],['Receipt',item.number],['Method',item.method],
              ...(item.reference ? [['Payment reference',item.reference]] : []),
              ...(item.accountingRevision ? [['Accounting revision',item.accountingRevision]] : [])]));
        }
      } else if (doc.staff && BigInt(reading.amount)>0n && (reading.kind === 'actual' || !actual)) {
        const earlier = cycle.readings.find(row => row.kind === 'estimate')?.bill;
        if (reading.kind === 'actual' && earlier?.status === 'sent') {
          card.append(element('p',`Void issued estimate ${earlier.number} in its original Invoicing book before creating the corrected bill.`));
        } else if (doc.books.length) card.append(button('Prepare utility invoice',() => draft(doc,reading)));
        else card.append(element('p','Connect an invoice book to Accounting in the tariff currency.'));
      }
      return card;
    }

    async function meter(id) {
      const doc = await query('open',{target:id});
      replace(button('Back to meters',deskList),element('h3',doc.address),element('p',`Meter ${doc.serial} · ${doc.customer ?? 'Utility customer'}`));
      if (doc.staff && host.desktop?.appAvailable?.('invoicing')) body.append(button('Open Invoicing',() => { dismiss(); host.desktop.launch('invoicing'); }));
      if (doc.active && (!doc.cycles.length || doc.cycles[0].readings.some(row => row.kind === 'actual'))) {
        body.append(button('Start billing period',() => openPeriod(doc)));
      }
      for (const cycle of doc.cycles) {
        const actual = cycle.readings.some(row => row.kind === 'actual');
        body.append(element('h3',`${cycle.starts} to ${cycle.ends}`),facts([['Opening meter index',`${cycle.opening} ${doc.unit}`],
          ['Tariff',`${money(cycle.tariff,doc.currency)} per ${doc.unit}`],['Basis',cycle.basis]]));
        if (cycle.assigned && doc.staff) body.append(element('p',`Visit ${cycle.assigned.date} · ${cycle.assigned.worker}`));
        if (!actual && doc.active) {
          if (!cycle.readings.length) body.append(button('Record estimated reading',() => estimate(doc,cycle)));
          if (!cycle.assigned?.current) body.append(button('Assign meter reading visit',() => assign(doc,cycle)));
        }
        for (const row of cycle.readings) body.append(readingCard(doc,cycle,row,actual));
      }
      body.append(button('Refresh meter history',() => meter(id)));
    }

    async function readerList() {
      const visits = await query('reader-list');
      replace();
      for (const row of visits) body.append(article(row.address,element('p',`Meter ${row.serial} · ${row.date}`),
        button(row.acceptedRevision ? 'Review signed reading' : 'Open reading visit',() => readerVisit(row.assignment))));
      if (!visits.length) body.append(element('p','No meter reading visits are assigned to you.'));
    }

    async function readerVisit(id) {
      const doc = await query('reader-open',{assignment:id});
      replace(button('Back to assigned readings',readerList),element('h3',doc.address),
        facts([['Meter serial',doc.serial],['Visit date',doc.date],['Opening meter index',`${doc.opening} ${doc.unit}`]]));
      for (const row of doc.readings) body.append(article(row.kind === 'estimate' ? 'Estimate' : 'Signed field reading',
        element('p',`${row.index} ${doc.unit} · ${row.date}`),element('p',row.note)));
      if (!doc.acceptedRevision) {
        const index = decimal(17), note = input();
        body.append(form('Sign meter reading',[field('Actual closing index',index),field('Meter observation',note)],async () => {
          const result = await query('sign',{cycle:doc.cycle,assignment:id,revision:doc.revision,index:index.value.trim(),note:note.value.trim()},true);
          await readerVisit(id);
          return 'Field Service accepted revision ' + result.fieldRevision + '.';
        }));
      }
    }

    void run(desk ? deskList : assignment ? () => readerVisit(assignment) : readerList);
  }
}
