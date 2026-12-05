function node(tag, text) {
  const el = document.createElement(tag);
  if (text !== undefined && text !== null) el.textContent = text;
  return el;
}

function field(text, input) {
  const row = node('div');
  row.className = 'relief-field';
  const label = node('label',text);
  input.id = 'relief-' + crypto.randomUUID();
  label.htmlFor = input.id;
  row.append(label,input);
  return row;
}

function input(limit = 160) {
  const el = node('input');
  el.type = 'text';
  el.maxLength = limit;
  el.required = true;
  return el;
}

function textBox(limit = 500) {
  const el = node('textarea');
  el.maxLength = limit;
  el.required = true;
  return el;
}

function quantity(maximum = 10000) {
  const el = node('input');
  el.type = 'number';
  el.min = '1';
  el.max = String(maximum);
  el.step = '1';
  el.required = true;
  return el;
}

function pick(values, label = row => row.name, value = row => row.id) {
  const el = node('select');
  el.required = true;
  el.add(new Option('Choose an option',''));
  for (const row of values) el.add(new Option(label(row),value(row)));
  if (values.length === 1) el.selectedIndex = 1;
  return el;
}

function facts(pairs) {
  const dl = node('dl');
  for (const [label,value] of pairs) dl.append(node('dt',label),node('dd',value));
  return dl;
}

function article(title,...contents) {
  const el = node('article');
  el.append(node('h3',title),...contents);
  return el;
}

const formatNumber = new Intl.NumberFormat();
function money(minor, currency) {
  const cents = BigInt(minor);
  return `${currency} ${formatNumber.format(cents/100n)}.${String(cents%100n).padStart(2,'0')}`;
}

function amount(value) {
  const match = /^(\d{1,14})(?:\.(\d{1,2}))?$/.exec(value.trim());
  if (!match) throw Error('Enter the receipt amount with at most two decimal places.');
  const cents = BigInt(match[1])*100n + BigInt((match[2] ?? '').padEnd(2,'0'));
  if (cents <= 0n || cents > BigInt(Number.MAX_SAFE_INTEGER)) throw Error('Enter a supported positive receipt amount.');
  return Number(cents);
}

const kinds = [{id:'shelter',name:'Shelter'},{id:'supplies',name:'Supplies'}];
const phaseLabel = {planned:'Planned',departed:'In transit',delivered:'Delivered',returned:'Returned to warehouse'};

export function installEmergencyRelief(studio, context, signal, host, lane = null) {
  const title = lane === 'shelter' ? 'Relief shift handover' : lane === 'supplies' ? 'Relief dispatch' : 'Emergency relief';
  const launch = node('button',title);
  launch.type = 'button';
  launch.addEventListener('click',open,{signal});
  studio.element.querySelector('.binary-studio-tools').append(launch);

  function alive() {
    if (signal.aborted || !context.valid()) throw new DOMException('Account session ended.','AbortError');
  }

  function open() {
    if (signal.aborted || !context.valid() || studio.element.querySelector('dialog[open]')) return;
    const dialog = node('dialog');
    dialog.className = 'binary-studio-relief';
    dialog.setAttribute('aria-label',title);
    const header = node('header'), top = node('div'), body = node('section'), status = node('p');
    status.setAttribute('role','status');
    const close = node('button','Close');
    close.type = 'button';
    const dismiss = () => dialog.close();
    close.onclick = dismiss;
    top.append(node('h2',title),close);
    header.append(top,status);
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
    function current() {
      alive();
      if (!dialog.open) throw new DOMException('Closed emergency relief panel.','AbortError');
    }

    async function call(operation, data = {}, sign = false) {
      current();
      if (sign) {
        const key = JSON.stringify([operation,data]);
        if (!requests.has(key)) requests.set(key,crypto.randomUUID());
        data = {...data,target:requests.get(key)};
      }
      const result = await context.files.request('relief-' + operation,{resource:'help-desk',...data});
      current();
      return result;
    }

    async function run(action) {
      if (!dialog.open || body.inert) return;
      body.inert = true;
      status.textContent = '';
      try { status.textContent = await action() ?? ''; }
      catch (error) { if (dialog.open && error.name !== 'AbortError') status.textContent = error.message; }
      finally { body.inert = false; }
    }

    function button(text, action) {
      const el = node('button',text);
      el.type = 'button';
      el.onclick = () => void run(action);
      return el;
    }

    function form(text, fields, action) {
      const el = node('form');
      const submit = node('button',text);
      submit.type = 'submit';
      el.append(...fields,submit);
      el.onsubmit = event => { event.preventDefault(); void run(action); };
      return el;
    }

    function show(...contents) {
      body.replaceChildren(...contents);
      dialog.scrollTop = 0;
    }

    function launchApp(app,label) {
      return button(label,() => { dialog.close(); host.desktop.launch(app); });
    }

    async function directory() {
      const {organizations,operations} = await call('list');
      show();
      if (organizations.length) {
        const business = pick(organizations);
        body.append(form('Set up relief operation',[field('Organization',business)],() => setup(business.value)));
      }
      for (const operation of operations) body.append(article(operation.title,node('p',operation.organization),
        button('Open relief operation',() => operationOpen(operation.id))));
      if (!operations.length) body.append(node('p','No relief operations are available to your account.'));
    }

    function setup(business) {
      const name = input(), guide = textBox(1000), currency = input(3);
      show(button('Back to operations',directory),form('Open operation',[
        field('Operation title',name),field('Resident instructions',guide),field('Currency',currency),
      ],async () => {
        const receipt = await call('open-operation',{business,title:name.value.trim(),instructions:guide.value.trim(),
          currency:currency.value.trim().toUpperCase()},true);
        await operationOpen(receipt.id);
        return 'Relief operation opened.';
      }));
    }

    async function operationOpen(operationId) {
      const record = await call('open',{operationId});
      show(button('Back to operations',directory),article(record.title,node('p',record.instructions)));
      if (record.resident) body.append(button('Request relief',() => intake(record)));
      if (record.manager) {
        body.append(article('Documented costs',facts([
          ['Supplies issued',money(record.costs.issued,record.currency)],
          ['Stock in transit',money(record.costs.transit,record.currency)],
          ['Other documented expenses',money(record.costs.expense,record.currency)],
        ]),...record.costs.receipts.map(receipt => node('p',`${receipt.title} · ${money(receipt.amount,record.currency)} · ${receipt.revision}`)),
        button('Record expense with receipt',() => expense(record))));
        body.append(button('Publish shift handover',() => publish(record)));
        for (const handover of record.handovers) body.append(article('Published handover',node('p',handover.recipient),
          node('p',handover.instruction),node('p',handover.receipt.files[0].name)));
      }
      for (const request of record.requests) body.append(deskCase(record,request));
    }

    function back(record) {
      return button('Back to operation',() => operationOpen(record.id));
    }

    function intake(record) {
      const name = input(), location = input(200), need = pick(kinds), total = quantity(), note = textBox();
      show(back(record),form('File relief request',[
        field('Request type',need),field('Request title',name),field('Service location',location),
        field('Quantity needed',total),field('Request details',note),
      ],async () => {
        await call('file-request',{operationId:record.id,kind:need.value,title:name.value.trim(),
          location:location.value.trim(),quantity:total.valueAsNumber,note:note.value.trim()},true);
        await operationOpen(record.id);
        return 'Relief request filed.';
      }));
    }

    function caseSummary(request) {
      const rows = [['Requested',request.quantity],['Fulfilled',request.fulfilled],['Outstanding',request.outstanding]];
      if (request.kind === 'supplies') rows.push(['Planned',request.planned],['In transit',request.transit],['Unallocated',request.unallocated]);
      const card = article(request.title,node('p',request.location),node('p',request.details),facts(rows));
      if (request.partner) card.append(node('p','Assigned partner '+request.partner),node('p',request.instructions));
      else card.append(node('p','Awaiting assignment'));
      for (const admission of request.admissions) card.append(node('p',`${admission.quantity} admitted at ${admission.location} · ${admission.note}`));
      return card;
    }

    function deskCase(record, request) {
      const card = caseSummary(request);
      for (const load of request.loads) card.append(node('p',`${load.order} · ${load.quantity} · ${phaseLabel[load.status]} · ${load.destination}`));
      if (record.manager && request.outstanding > 0) card.append(button(request.assignment ? 'Change partner shift' : 'Assign partner shift',
        () => assign(record,request)));
      if (record.manager && request.assignment && request.kind === 'supplies' && request.unallocated > 0)
        card.append(button('Plan Fleet load',() => booksForLoad(record,request)));
      return card;
    }

    function shiftChoice(record) {
      return pick(record.shifts,shift => [shift.person,shift.site,shift.role,new Date(shift.starts).toLocaleString()].filter(Boolean).join(' · '));
    }

    function assign(record, request) {
      show(back(record),node('h3',request.title));
      if (!record.shifts.length) {
        body.append(node('p','Save partner assignments in the operation’s Shifts roster.'));
        if (host.desktop.appAvailable?.('shifts')) body.append(launchApp('shifts','Open Shifts'));
        return;
      }
      const shift = shiftChoice(record), note = textBox();
      if (request.assignment) shift.value = request.assignment;
      show(back(record),node('h3',request.title),form('Save assignment',[field('Partner shift',shift),field('Instructions for partner',note)],async () => {
        await call('assign',{request:request.id,shift:shift.value,note:note.value.trim()},true);
        await operationOpen(record.id);
        return 'Request assigned.';
      }));
    }

    async function savedBooks(resource) {
      const projects = [];
      let after = null;
      do {
        const page = await context.files.request('project-list',{resource,after});
        current();
        projects.push(...page.projects);
        after = page.next;
      } while (after);
      return projects;
    }

    async function booksForLoad(record, request) {
      const [fleet,inventory] = await Promise.all([savedBooks('fleet'),savedBooks('inventory')]);
      show(back(record),node('h3',request.title));
      if (!fleet.length || !inventory.length) {
        body.append(node('p','Save a planned stop in Fleet and the source stockroom in Inventory.'));
        return;
      }
      const route = pick(fleet,row => row.title), store = pick(inventory,row => row.title);
      body.append(form('Choose load sources',[field('Saved Fleet project',route),field('Saved Inventory stockroom',store)],async () => {
        const f = fleet.find(row => row.id === route.value), i = inventory.find(row => row.id === store.value);
        const source = {request:request.id,fleetProject:f.id,fleetRevision:f.acceptedRevision,stockProject:i.id,stockRevision:i.acceptedRevision};
        await loadForm(record,request,source);
      }));
    }

    async function loadForm(record, request, source) {
      const {stops,stock} = await call('load-options',source);
      show(back(record),node('h3',request.title));
      if (!stops.length || !stock.length) {
        body.append(node('p','The selected projects need an unused planned stop and available supplies.'));
        return;
      }
      const stopsWithIndex = stops.map((stop,id) => ({...stop,id:String(id)}));
      const stockWithIndex = stock.map((line,id) => ({...line,id:String(id)}));
      const route = pick(stopsWithIndex,stop => `${stop.order} · ${stop.destination} · ${stop.date}`);
      const bins = pick(stockWithIndex,line => `${line.name} · ${line.warehouse} · ${line.available} available`);
      const total = quantity(request.unallocated);
      body.append(form('Schedule load',[field('Planned Fleet stop',route),field('Warehouse stock',bins),field('Load quantity',total)],async () => {
        const stop = stops[Number(route.value)], line = stock[Number(bins.value)];
        await call('plan-load',{...source,quantity:total.valueAsNumber,depot:stop.depot,stop:stop.stop,
          product:line.product,warehouse:line.location},true);
        await operationOpen(record.id);
        return 'Relief load scheduled.';
      }));
    }

    async function expense(record) {
      const chosen = await host.storage.pickWorkspaceFile({extensions:['.pdf','.txt','.csv','.jpg','.jpeg','.png','.webp'],signal});
      current();
      if (!chosen) return;
      const path = chosen.replace(/^\//,'');
      const version = await context.files.version(path,{signal});
      current();
      const name = input(), total = input(18);
      total.inputMode = 'decimal';
      show(back(record),node('p',path),form('Save documented expense',[
        field('Expense description',name),field(`Receipt amount in ${record.currency}`,total),
      ],async () => {
        await call('expense-add',{operationId:record.id,title:name.value.trim(),amount:amount(total.value),path,
          revision:version.acceptedRevision},true);
        await operationOpen(record.id);
        return 'Expense and original receipt recorded.';
      }));
    }

    function publish(record) {
      show(back(record));
      if (record.shifts.length < 2) {
        body.append(node('p','Assign separate outgoing and incoming workers in Shifts.'));
        return;
      }
      const previous = shiftChoice(record), next = shiftChoice(record), note = textBox();
      body.append(form('Sign and publish handover',[
        field('Outgoing shift',previous),field('Incoming shift',next),field('Instructions for the next shift',note),
      ],async () => {
        await call('publish',{operationId:record.id,outgoing:previous.value,incoming:next.value,note:note.value.trim()},true);
        await operationOpen(record.id);
        return 'Handover sent to the incoming shift.';
      }));
    }

    async function jobList() {
      const data = await call('worker',{kind:lane});
      show();
      for (const handover of data.handovers ?? []) body.append(handoverCard(handover));
      for (const request of data.requests) body.append(article(request.title,node('p',request.operation),
        button('Open assigned request',() => job(request))));
      if (!data.requests.length && !data.handovers?.length) body.append(node('p','No relief work is assigned to your account.'));
    }

    function handoverCard(handover) {
      const card = article(handover.operation,node('p',handover.instruction));
      const documents = [handover.receipt,...handover.expenses];
      for (const receipt of documents) for (const file of receipt.files) card.append(node('p',file.name));
      if (documents.every(item => item.acceptedAt)) card.append(node('p','Handover accepted in My files'),launchApp('files','Open My files'));
      else card.append(button('Accept handover into My files',async () => {
        const chosen = await host.storage.pickWorkspaceFile({foldersOnly:true,signal});
        current();
        if (chosen == null) return;
        await call('receive',{handover:handover.id,folder:chosen.replace(/^\//,'')});
        await jobList();
        return 'Handover and expense receipts saved in My files.';
      }));
      return card;
    }

    function job(request) {
      show(button('Back to assigned relief',jobList),caseSummary(request));
      if (lane === 'shelter' && request.outstanding > 0) body.append(button('Record shelter admission',() => admission(request)));
      for (const load of request.loads) {
        const card = article(load.order,node('p',`${load.quantity} · ${phaseLabel[load.status]} · ${load.destination}`));
        if (load.departure) card.append(facts([['Fleet departure',load.departure],['Inventory transfer',load.stockDeparture]]));
        if (load.arrival) card.append(facts([['Fleet result',load.arrival],['Inventory result',load.stockArrival]]));
        if (load.status === 'planned') card.append(button('Record departure',() => move(request,load,'departed')));
        if (load.status === 'departed') card.append(button('Record delivery',() => move(request,load,'delivered')),
          button('Record return to warehouse',() => move(request,load,'returned')));
        body.append(card);
      }
    }

    async function reloadJob(id) {
      const result = await call('worker',{kind:lane});
      const currentJob = result.requests.find(row => row.id === id);
      if (currentJob) job(currentJob);
      else await jobList();
    }

    function admission(request) {
      const location = input(200), count = quantity(request.outstanding), note = textBox();
      show(button('Back to request',() => job(request)),node('h3',request.title),form('Sign admission',[
        field('Shelter name',location),field('Residents admitted',count),field('Admission note',note),
      ],async () => {
        await call('admit',{request:request.id,location:location.value.trim(),quantity:count.valueAsNumber,note:note.value.trim()},true);
        await reloadJob(request.id);
        return 'Shelter admission recorded.';
      }));
    }

    function move(request,load,phase) {
      const note = textBox();
      const label = {departed:'Sign departure',delivered:'Sign delivery',returned:'Sign warehouse return'}[phase];
      show(button('Back to request',() => job(request)),node('h3',load.order),form(label,[field('Dispatch evidence',note)],async () => {
        await call('move',{load:load.id,phase,note:note.value.trim()},true);
        await reloadJob(request.id);
        return 'Fleet and Inventory receipts recorded.';
      }));
    }

    void run(lane ? jobList : directory);
  }
}
