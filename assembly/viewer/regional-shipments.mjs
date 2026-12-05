const title = 'Regional shipments';
const roles = {seller:'Seller',buyer:'Buyer',carrier:'Carrier',origin:'Origin office',destination:'Destination office',none:'None agreed'};
const kinds = {freight:'Freight',duty:'Duties',settlement:'Settlement charges'};

function el(tag, text) {
  const result = document.createElement(tag);
  if (text !== undefined) result.textContent = text;
  return result;
}

function field(name, control) {
  const label = el('label', name);
  label.className = 'staff-field';
  label.append(control);
  return label;
}

function select(rows, label = row => row.name) {
  const control = el('select');
  control.required = true;
  control.add(new Option('Choose an option', ''));
  for (const [index,row] of rows.entries()) control.add(new Option(label(row), String(index)));
  if (rows.length === 1) control.selectedIndex = 1;
  return control;
}

function choice(entries) {
  const control = el('select');
  control.required = true;
  for (const [key,value] of entries) control.add(new Option(value,key));
  return control;
}

function input(type = 'text') {
  const control = el('input');
  control.required = true;
  control.type = type;
  control.maxLength = 160;
  if (type==='number') {
    control.min = '0.001';
    control.step = '0.001';
  }
  return control;
}

function facts(entries) {
  const list = el('dl');
  for (const [caption,text] of entries) if (text !== null && text !== undefined) list.append(el('dt',caption),el('dd',text));
  return list;
}

function signedTime(value) {
  return value ? new Date(value).toLocaleString() : null;
}

function currency(data, amount) {
  return new Intl.NumberFormat(undefined,{style:'currency',currency:data.currency}).format(Number(amount)/100);
}

function status(data) {
  if (data.received) return 'Received';
  if (data.delivered) return 'Delivered';
  if (data.departed) return 'In transit';
  if (data.dispatched) return 'Released to carrier';
  if (data.accepted) return 'Buyer signed';
  return 'Offered';
}

function download(document) {
  const bytes = Uint8Array.from(atob(document.data), character => character.charCodeAt(0));
  const target = URL.createObjectURL(new Blob([bytes],{type:'application/pdf'}));
  const control = el('a');
  control.href = target;
  control.download = document.name;
  control.click();
  setTimeout(() => URL.revokeObjectURL(target),1000);
}

export function installRegionalShipments(studio, context, signal, app) {
  const launch = el('button', title);
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click', open, {signal});

  function open() {
    if (signal.aborted || !context.valid() || studio.element.querySelector('dialog[open]')) return;
    const dialog = el('dialog'), header = el('header'), top = el('div'), body = el('section'), warning = el('p');
    dialog.className = 'binary-studio-staff';
    dialog.setAttribute('aria-label', title);
    warning.setAttribute('role','status');
    const close = el('button','Close'), stop = () => dialog.close();
    close.type = 'button';
    close.onclick = stop;
    top.append(el('h2',title),close);
    header.append(top,warning);
    dialog.append(header,body);
    studio.element.append(dialog);
    dialog.showModal();
    signal.addEventListener('abort',stop,{once:true});
    dialog.addEventListener('close',() => {
      signal.removeEventListener('abort',stop);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    },{once:true});

    async function run(action) {
      if (!dialog.open || body.inert || !context.valid() || signal.aborted) return;
      body.inert = true;
      warning.textContent = '';
      try { await action(); }
      catch (error) { if (dialog.open) warning.textContent = error.message; }
      finally { body.inert = false; }
    }

    function request(operation, fields, resource) {
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Regional shipments closed.','AbortError');
      return context.files.request(operation, {resource,...fields});
    }

    const call = (operation, fields = {}) => request('regional-' + operation,fields,'inventory');

    function button(text, action) {
      const control = el('button',text);
      control.type = 'button';
      control.onclick = () => run(action);
      return control;
    }

    function form(text, fields, action) {
      const result = el('form'), commit = el('button',text);
      commit.type = 'submit';
      result.append(...fields,commit);
      result.onsubmit = event => {
        event.preventDefault();
        void run(action);
      };
      return result;
    }

    function savedProject(message) {
      const file = studio.inspect();
      if (!file.project || !file.acceptedRevision || file.dirty) throw Error(message);
      return {project:file.project,revision:file.acceptedRevision};
    }

    async function listStockrooms() {
      const books = [];
      let after = null;
      do {
        const page = await request('project-list',{after},'inventory');
        books.push(...page.projects);
        after = page.next;
      } while (after);
      return books;
    }

    async function directory() {
      const {shipments,businesses} = await call('directory');
      body.replaceChildren();
      if (app==='contracts' && businesses.length) body.append(button('Offer a shipment',() => offerSources(businesses)));
      if (!shipments.length) body.append(el('p','No regional shipments.'));
      for (const data of shipments) {
        const card = el('article');
        card.append(el('h3',data.title),el('p',data.origin + ' → ' + data.destination),el('p',data.reference),
          button('Open shipment',async () => show(await call('details',{shipment:data.id}))));
        body.append(card);
      }
    }

    const back = () => button('All shipments',directory);

    async function offerSources(businesses) {
      const saved = savedProject('Open and save the Contracts project with the priced agreement and attached PDF.');
      const books = await listStockrooms();
      const business = select(businesses), book = select(books,row => row.title);
      body.replaceChildren(back(),el('h3','Choose the selling business and stockroom'));
      if (!books.length) {
        body.append(el('p','Save the sending stockroom in Inventory first.'));
        return;
      }
      body.append(form('Choose shipment terms',[field('Selling business',business),field('Sending stockroom',book)],async () => {
        const source = {business:businesses[business.value].id,...saved,stockroom:books[book.value].id,
          stockRevision:books[book.value].acceptedRevision};
        offer(source,await call('offer-options',source));
      }));
    }

    function offer(source, {contracts,stock,buyers,carriers,offices}) {
      body.replaceChildren(back(),el('h3','Shipment terms'));
      if (!contracts.length || !stock.length || !buyers.length || !carriers.length || offices.length<2) {
        body.append(el('p','Choose a priced agreement with its PDF, available stock, a buyer, a carrier and two appointed reviewers.'));
        return;
      }
      const agreement = select(contracts,row => row.title + ' · ' + row.name);
      const item = select(stock,row => row.sku + ' · ' + row.name + ' · ' + row.location_name + ' · ' + row.held + ' ' + row.unit);
      const quantity = input('number'), originRegion = input(), destinationRegion = input(), destination = input();
      const buyer = select(buyers), carrier = select(carriers), originOffice = select(offices), destinationOffice = select(offices);
      const ownership = choice([['','Choose when ownership changes'],['departure','At signed Fleet departure'],['receipt','At signed buyer receipt']]);
      const payers = [['','Choose a payer'],['seller','Seller'],['buyer','Buyer']];
      const freight = choice(payers), duty = choice(payers), settlement = choice([...payers,['none','None agreed']]);
      const shipment = crypto.randomUUID();
      body.append(form('Sign and offer shipment',[
        field('Agreement and PDF',agreement),field('Sending SKU and location',item),field('Quantity',quantity),
        field('Origin region',originRegion),field('Destination region',destinationRegion),field('Receiving location name',destination),
        field('Buyer account',buyer),field('Carrier account',carrier),field('Origin reviewer',originOffice),
        field('Destination reviewer',destinationOffice),field('Buyer takes ownership',ownership),field('Freight payer',freight),
        field('Duty payer',duty),field('Settlement charge payer',settlement),
      ],async () => {
        const c = contracts[agreement.value], p = stock[item.value];
        const terms = {contract:c.contract,document:c.document,pdf:c.digest,origin:p.location,product:p.product,
          quantity:quantity.valueAsNumber,originRegion:originRegion.value,destinationRegion:destinationRegion.value,
          destination:destination.value,buyer:buyers[buyer.value].id,carrier:carriers[carrier.value].id,
          originOffice:offices[originOffice.value].id,destinationOffice:offices[destinationOffice.value].id,
          ownershipAt:ownership.value,freightBy:freight.value,dutyBy:duty.value,settlementBy:settlement.value};
        show(await call('offer',{shipment,...source,terms}));
      }));
    }

    async function buyerSources(data) {
      const {businesses} = await call('directory'), books = await listStockrooms();
      const business = select(businesses), book = select(books,row => row.title);
      const shipment = data.id;
      body.replaceChildren(button('Back to shipment',() => show(data)),el('h3','Buying business stockroom'));
      if (!businesses.length || !books.length) {
        body.append(el('p','Create the buying business and save its receiving stockroom with the agreed SKU.'));
        return;
      }
      body.append(form('Choose receiving location',[field('Buying business',business),field('Receiving stockroom',book)],async () => {
        const picked = books[book.value], source = {shipment,business:businesses[business.value].id,project:picked.id,
          revision:picked.acceptedRevision};
        const options = await call('receive-options',source);
        body.replaceChildren(button('Back to shipment',() => show(data)),el('h3','Sign the agreement and destination'));
        if (!options.length) {
          body.append(el('p','The exact receiving location and agreement SKU are required.'));
          return;
        }
        const location = select(options,row => row.location_name + ' · ' + row.name + ' · ' + row.sku);
        body.append(facts([['Terms receipt',data.terms],['Original PDF',data.pdf]]),form('Sign shipment terms',
          [field('Receiving SKU and location',location)],async () => {
            const row = options[location.value];
            show(await call('accept',{...source,digest:data.terms,location:row.location,product:row.product}));
          }));
      }));
    }

    async function expenseForm(data,kind) {
      const saved = savedProject('Open and save the Expenses project that contains this shipment receipt.');
      const shipment = data.id;
      const receipts = await call('charge-options',{shipment,...saved});
      body.replaceChildren(button('Back to shipment',() => show(data)),el('h3','Attach ' + kinds[kind].toLowerCase()));
      if (!receipts.length) {
        body.append(el('p','Save an expense with the original receipt and put this shipment reference in its notes.'),el('p',data.reference));
        return;
      }
      const expense = select(receipts,row => row.vendor + ' · ' + currency(data,row.minor));
      body.append(form('Sign and attach receipt',[field('Saved expense receipt',expense)],async () =>
        show(await call('attach-charge',{shipment,kind,...saved,expense:receipts[expense.value].expense}))));
    }

    function clearanceForm(data) {
      const signed = input();
      body.replaceChildren(button('Back to shipment',() => show(data)),el('h3',roles[data.role]+' clearance'),
        form('Sign office clearance',[field('Office clearance reference',signed)],async () =>
          show(await call('clear',{shipment:data.id,side:data.role,clearance:signed.value}))));
    }

    function receiptForm(data) {
      const quantity = input('number');
      body.replaceChildren(button('Back to shipment',() => show(data)),el('h3','Confirm stock receipt'),
        facts([['Expected quantity',data.quantity + ' ' + data.unit],['Buyer landed cost',currency(data,data.cost.buyerLanded)]]),
        form('Sign receipt',[field('Received quantity',quantity)],async () =>
          show(await call('receive',{shipment:data.id,quantity:quantity.valueAsNumber}))));
    }

    function finance(data) {
      const cost = data.cost;
      body.append(facts([
        ['Purchase value',currency(data,cost.goods)],
        ['Freight payer',roles[data.payers.freight]],['Duty payer',roles[data.payers.duty]],
        ['Settlement charge payer',roles[data.payers.settlement]],
        [cost.complete ? 'Buyer landed cost' : 'Buyer landed cost so far',currency(data,cost.buyerLanded)],
        [cost.complete ? 'Shipment landed cost across both parties' : 'Combined landed cost so far',currency(data,cost.allLanded)],
        ['Separate settlement charges',currency(data,cost.settlement)],
        ['Buyer total including settlement',currency(data,cost.buyerTotal)],
        ['Combined total including settlement',currency(data,cost.allTotal)],
      ]));
      for (const [kind,receipt] of Object.entries(data.charges)) {
        body.append(facts([[kinds[kind],currency(data,receipt.minor)+' · '+roles[receipt.payer]+' · '+receipt.vendor],
          ['Expense edition',receipt.revision],['Receipt SHA-256',receipt.digest]]));
      }
    }

    function show(data) {
      const shipment = data.id;
      body.replaceChildren(back(),el('h3',data.title),el('p',status(data)),facts([
        ['Shipment reference',data.reference],['Route',data.origin+' → '+data.destination],
        ['Pickup',data.originName],['Receiving location',data.destinationName],
        ['Cargo',data.quantity+' '+data.unit+' · '+data.sku+' · '+data.product],
        ['Seller',data.names.seller],['Buyer',data.names.buyer],['Carrier',data.names.carrier],
        ['Current owner',roles[data.owner]+' · '+data.names[data.owner]],
        ['Ownership changes',data.ownershipAt === 'departure' ? 'At signed Fleet departure' : 'At signed buyer receipt'],
        ['Buyer signed',signedTime(data.accepted)],['Seller released stock',signedTime(data.dispatched)],
        ['Fleet departed',signedTime(data.departed)],['Fleet delivered',signedTime(data.delivered)],
        ['Buyer accepted stock',signedTime(data.received)],
        ['Origin clearance',data.clearances.origin?.reference],['Destination clearance',data.clearances.destination?.reference],
        ['Contract edition',data.revisions.contract],['Signed departure edition',data.revisions.departure],
        ['Signed delivery edition',data.revisions.delivery],['Inventory receipt edition',data.revisions.receipt],
      ]));
      if (data.cost) {
        finance(data);
        body.append(button('Download agreement PDF',async () => download(await call('pdf',{shipment}))));
      }
      if (app==='contracts' && data.role==='buyer' && !data.accepted)
        body.append(button('Review and sign terms',() => buyerSources(data)));
      if (app==='contracts' && (data.role==='origin' || data.role==='destination') && data.accepted
          && !data.clearances[data.role] && (data.role==='origin' || data.delivered))
        body.append(button('Record '+data.role+' clearance',() => clearanceForm(data)));
      if (app==='inventory' && data.role==='seller' && data.clearances.origin && !data.dispatched)
        body.append(button('Release signed stock',async () => show(await call('dispatch',{shipment}))));
      if (app==='fleet' && data.role==='carrier' && data.dispatched && !data.delivered) {
        const phase = data.departed ? 'delivered' : 'departed';
        body.append(el('p','Save the Fleet stop with the shipment reference and receiving location shown above.'));
        body.append(button(phase==='departed' ? 'Link saved Fleet departure' : 'Link saved Fleet delivery',async () =>
          show(await call('fleet',{shipment,phase,...savedProject('Save the Fleet project with the matching signed stop first.')}))));
      }
      if (app==='expenses' && data.accepted && data.payers) {
        for (const [kind,payer] of Object.entries(data.payers)) {
          if (payer===data.role && !data.charges[kind])
            body.append(button('Attach '+kinds[kind].toLowerCase(),() => expenseForm(data,kind)));
        }
      }
      if (app==='inventory' && data.role==='buyer' && data.clearances.destination && data.cost.complete && !data.received)
        body.append(button('Receive in Inventory',() => receiptForm(data)));
    }

    void run(directory);
  }
}
