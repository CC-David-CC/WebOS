const title = 'In-kind settlements';

function node(tag,text) {
  const el = document.createElement(tag);
  if (text!==undefined) el.textContent = text;
  return el;
}

function field(name,control) {
  const label = node('label',name);
  label.className = 'staff-field';
  label.append(control);
  return label;
}

function select(rows,label = row => row.name) {
  const control = node('select');
  control.required = true;
  control.add(new Option('Choose an option',''));
  for (const [index,row] of rows.entries()) control.add(new Option(label(row),String(index)));
  if (rows.length===1) control.selectedIndex = 1;
  return control;
}

function input(type = 'text',minimum = '0',step = '1') {
  const el = node('input');
  el.type = type;
  el.required = true;
  el.maxLength = 160;
  if (type==='number') { el.min=minimum; el.step=step; }
  return el;
}

function money(currency,minor) {
  return new Intl.NumberFormat(undefined,{style:'currency',currency}).format(Number(minor)/100);
}

function facts(rows) {
  const el = node('dl');
  for (const [key,value] of rows) if (value!==null && value!==undefined) el.append(node('dt',key),node('dd',value));
  return el;
}

function download(file,type) {
  const bytes = Uint8Array.from(atob(file.data),c => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes],{type})), a = node('a');
  a.href=url;
  a.download=file.name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
}

function minorUnits(value) {
  if (!/^\d+(?:\.\d{1,2})?$/.test(value)) throw Error('Enter a price with up to two decimal places.');
  const [whole,cents=''] = value.split('.');
  const amount = Number(BigInt(whole)*100n+BigInt(cents.padEnd(2,'0')));
  if (!Number.isSafeInteger(amount) || amount<=0) throw Error('Enter an agreed value greater than zero.');
  return amount;
}

export function installInKindSettlements(studio,context,signal,app) {
  if (!context.valid() || signal.aborted) return;
  const launch = node('button',title);
  launch.type='button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click',open,{signal});

  function open() {
    if (signal.aborted || !context.valid() || studio.element.querySelector('dialog[open]')) return;
    const dialog=node('dialog'), header=node('header'), top=node('div'), body=node('section'), notice=node('p');
    dialog.className='binary-studio-staff';
    dialog.setAttribute('aria-label',title);
    notice.setAttribute('role','status');
    const close=node('button','Close'), stop=() => dialog.close();
    close.type='button';
    close.onclick=stop;
    top.append(node('h2',title),close);
    header.append(top,notice);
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
      body.inert=true;
      notice.textContent='';
      try { await action(); }
      catch(error) { if (dialog.open) notice.textContent=error.message; }
      finally { body.inert=false; }
    }

    function request(operation,fields) {
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('In-kind settlements closed.','AbortError');
      return context.files.request(operation,{resource:'inventory',...fields});
    }

    const call=(op,fields={}) => request('barter-'+op,fields);
    const from=(data,op,fields={}) => call(op,{settlement:data.id,...fields});

    function button(caption,action) {
      const control=node('button',caption);
      control.type='button';
      control.onclick=() => run(action);
      return control;
    }

    function form(caption,fields,action) {
      const f=node('form'), submit=node('button',caption);
      submit.type='submit';
      f.append(...fields,submit);
      f.onsubmit=event => { event.preventDefault(); void run(action); };
      return f;
    }

    const back=data => button('Back to settlement',() => show(data));

    function saved(message) {
      const file=studio.inspect();
      if (!file.project || !file.acceptedRevision || file.dirty) throw Error(message);
      return {project:file.project,revision:file.acceptedRevision};
    }

    const all = () => button('All in-kind settlements',list);
    const itemLabel = item => [item.name,item.sku,item.location_name,item.unit].join(' · ');

    async function stockrooms() {
      const projects = [];
      let after = null;
      do {
        const page = await request('project-list',{after});
        projects.push(...page.projects);
        after = page.next;
      } while (after);
      return projects;
    }

    async function list() {
      const {businesses,settlements} = await call('list');
      body.replaceChildren();
      if (app==='contracts' && businesses.length) body.append(button('Offer an in-kind settlement',() => source(businesses)));
      if (!settlements.length) body.append(node('p','No in-kind settlements available.'));
      for (const row of settlements) {
        const card = node('article');
        card.append(node('h3',row.title),button('Open settlement',async () => show(await from(row,'details'))));
        body.append(card);
      }
    }

    async function source(businesses) {
      const contract = saved('Open and save the original agreement and PDF in Contracts.');
      const books = await stockrooms(), company = select(businesses), book = select(books,row => row.title);
      body.replaceChildren(all(),node('h3','Select the stockroom that will send the goods'));
      if (!books.length) { body.append(node('p','Save the sending stockroom in Inventory.')); return; }
      body.append(form('Review the settlement sources',[field('Sending business',company),field('Sending stockroom',book)],async () => {
        const stock = books[book.value];
        const selected = {...contract,business:businesses[company.value].id,stockroom:stock.id,stockRevision:stock.acceptedRevision};
        offer(selected,await call('options',selected));
      }));
    }

    function offer(source,{contracts,stock,landlords,bookkeepers}) {
      body.replaceChildren(all(),node('h3','Agree how much the goods will settle'));
      if (!contracts.length || !stock.length || !landlords.length || !bookkeepers.length) {
        body.append(node('p','Save the agreement PDF and available stock. Invite the counterparty and appoint a bookkeeper.'));
        return;
      }
      const original = select(contracts,r => r.title+' · '+money(r.currency,r.amount));
      const item = select(stock,itemLabel), landlord = select(landlords), keeper = select(bookkeepers);
      const quantity = input('number','0.001','0.001'), credit = input('number','0.01','0.01'), rate = input('number','1');
      const settlement = crypto.randomUUID();
      rate.required = false;
      rate.max = '1000000';
      body.append(form('Sign and offer settlement',[
        field('Agreement and total obligation',original),field('Source item and location',item),
        field('Receiving party',landlord),field('Sending bookkeeper',keeper),field('Quantity of goods',quantity),
        field('Agreed value of all goods',credit),field('Regular CC per currency unit',rate),
      ],async () => {
        const a = contracts[original.value], p = stock[item.value];
        show(await call('offer',{settlement,...source,terms:{
          contract:a.contract,document:a.document,pdf:a.digest,product:p.product,location:p.location,
          landlord:landlords[landlord.value].id,bookkeeper:bookkeepers[keeper.value].id,quantity:quantity.valueAsNumber,
          credit:minorUnits(credit.value),rate:rate.value===''?null:rate.valueAsNumber,
        }}));
      }));
    }

    async function accept(data) {
      const {businesses} = await call('list');
      const choices = businesses.filter(b => b.id!==data.tenantBusiness), books = await stockrooms();
      body.replaceChildren(back(data),node('h3','Select where the goods will be received'));
      if (!choices.length || !books.length) { body.append(node('p','Save the receiving business and its stockroom.')); return; }
      const company = select(choices), book = select(books,row => row.title);
      body.append(form('Review receiving stock and bookkeeper',[field('Receiving business',company),field('Receiving stockroom',book)],async () => {
        const selected = books[book.value];
        const source = {business:choices[company.value].id,project:selected.id,revision:selected.acceptedRevision};
        const {stock,bookkeepers} = await from(data,'receive-options',source);
        body.replaceChildren(back(data),node('h3','Sign the original in-kind terms'));
        if (!stock.length || !bookkeepers.length) {
          body.append(node('p','Use the same stock SKU, unit, expiry tracking and currency. Appoint a receiving bookkeeper.'));
          return;
        }
        const item = select(stock,itemLabel), keeper = select(bookkeepers);
        body.append(form('Accept agreed settlement',[field('Receiving item and location',item),field('Receiving bookkeeper',keeper)],async () => {
          const p = stock[item.value];
          show(await from(data,'accept',{...source,product:p.product,location:p.location,
            bookkeeper:bookkeepers[keeper.value].id,digest:data.digest}));
        }));
      }));
    }

    function receive(data) {
      const quantity = input('number','0.001','0.001'), note = node('textarea');
      note.required = true;
      note.maxLength = 500;
      body.replaceChildren(back(data),node('h3','Receive the agreed goods'),facts([
        ['Expected quantity',data.quantity+' '+data.unit],['Agreed value',money(data.currency,data.credit)],
      ]),form('Sign receipt and apply goods credit',[field('Observed quantity',quantity),field('Receiving note',note)],async () =>
        show(await from(data,'receive',{quantity:quantity.valueAsNumber,note:note.value.trim()}))));
    }

    async function route(data) {
      const source = saved('Open and save the original Accounting book for this business.');
      const {books,kinds} = await from(data,'route-options',source), book = select(books);
      body.replaceChildren(back(data),node('h3','Choose the original Accounting book'));
      if (!books.length) { body.append(node('p','Use a book in the agreement currency.')); return; }
      body.append(form('Choose settlement accounts',[field('Accounting book',book)],() => {
        const selected = books[book.value];
        const fields = [
          ['obligation','Obligation expense or income'],['balance','Outstanding payable or receivable'],
          ['stock','Inventory asset'],['valuation','Goods consideration income'],['cost','Carrying cost expense'],
          ['wallet','Regular CC asset'],['fee','Sending fee expense'],
        ].filter(([key]) => kinds[key]).map(([key,caption]) => {
          const rows = selected.accounts.filter(a => kinds[key].includes(a.type));
          return {key,caption,rows,control:select(rows)};
        });
        body.replaceChildren(back(data),node('h3','Map the settlement entries'));
        if (fields.some(choice => !choice.rows.length)) {
          body.append(node('p','Add the required expense, income, balance and asset accounts to the original book.'));
          return;
        }
        body.append(form('Save settlement accounts',fields.map(x => field(x.caption,x.control)),async () => {
          const mapping = Object.fromEntries(fields.map(x => [x.key,x.rows[x.control.value].id]));
          show(await from(data,'bind',{...source,book:selected.id,mapping}));
        }));
      }));
    }

    function recordPayment(data) {
      const reference = input();
      body.replaceChildren(back(data),node('h3','Match the posted Ledger transfer'),
        form('Record payment',[field('Ledger payment reference',reference)],async () => {
          show(await from(data,'record-transfer',{reference:reference.value.trim()}));
        }));
    }

    function show(data) {
      const owner = data.role.endsWith('-owner'), tenant = data.role.startsWith('tenant-');
      body.replaceChildren(all(),node('h3',data.title),facts([
        ['Reference',data.reference],['Sending business',data.tenant],['Receiving business',data.landlord],
        ['Agreement revision',data.agreement],['Goods',data.product+' · '+data.sku],['Agreed quantity',data.quantity+' '+data.unit],
        ['Original obligation',money(data.currency,data.total)],['Agreed value of goods',money(data.currency,data.credit)],
        ['Cash balance after goods',money(data.currency,data.agreedCash)],['Current outstanding balance',money(data.currency,data.cashBalance)],
        ['Wallet conversion',data.rate===null?null:data.rate+' regular CC per '+data.currency],
      ]),button('Download original agreement PDF',async () => download(await from(data,'pdf'),'application/pdf')));
      if (app==='contracts' && data.role==='landlord-owner' && !data.acceptedAt)
        body.append(button('Review and accept settlement',() => accept(data)));
      if (app==='inventory' && data.role==='tenant-owner' && data.acceptedAt && !data.dispatch)
        body.append(button('Sign goods dispatch',async () => show(await from(data,'dispatch'))));
      if (app==='inventory' && data.role==='landlord-owner' && data.dispatch && !data.receipt)
        body.append(button('Receive the goods',() => receive(data)));

      if (data.dispatch) body.append(node('h4','Signed dispatch'),facts([
        ['Dispatch revision',data.dispatch.stock],['Carrying cost',data.dispatch.carrying===null?null:money(data.currency,data.dispatch.carrying)],
      ]));
      if (data.receipt) body.append(node('h4','Signed receipt'),facts([
        ['Received quantity',data.quantity+' '+data.unit],['Receiving note',data.receipt.note],['Received',data.receipt.signedAt],
        ['Receipt revision',data.receipt.stock],['Credit applied',money(data.currency,data.credit)],
      ]),button('Download signed receipt CSV',async () => download(await from(data,'receipt-csv'),'text/csv')));

      if (app==='accounting' && owner && data.acceptedAt && !data.accounts)
        body.append(button('Set up settlement accounts',() => route(data)));
      if (app==='accounting' && !owner && data.accounts && data.receipt && !data.posted.goods)
        body.append(button('Post agreement and goods',async () => show(await from(data,'post',{phase:'goods'}))));
      if (app==='accounting' && tenant && data.receipt && data.principal && !data.payment) {
        if (data.sendFee!==null) body.append(node('h4','Pay the balance in Ledger'),facts([
          ['Recipient organization reference','party:'+data.landlordBusiness],
          ['Principal',data.principal+' regular CC'],['Current sending fee',data.sendFee+' regular CC'],
          ['Ledger payment purpose',data.reference],
        ]));
        body.append(button('Record Ledger payment',() => recordPayment(data)));
      }
      if (data.payment) {
        body.append(node('h4','Posted wallet payment'),facts([
          ['Ledger receipt',data.payment.reference],['Principal',data.payment.principal+' regular CC'],
          ['Actual sending fee',data.payment.fee===null?null:data.payment.fee+' regular CC'],
          ['Full wallet debit',data.payment.totalDebit===null?null:data.payment.totalDebit+' regular CC'],
        ]));
        if (app==='accounting' && !owner && data.posted.goods && !data.posted.wallet)
          body.append(button('Post verified wallet payment',async () => show(await from(data,'post',{phase:'wallet'}))));
      }
      for (const [phase,journal] of Object.entries(data.journals)) {
        const details = node('details');
        details.append(node('summary',phase==='goods'?'Goods journal':'Wallet journal'),
          facts([['Journal number',journal.num],['Date',journal.date],['Revision',data.posted[phase]]]));
        const entries = node('ul');
        for (const line of journal.lines) {
          entries.append(node('li',line.description+' · '+(line.debit?'Debit ':'Credit ')+
              money(data.currency,line.debit||line.credit)));
        }
        details.append(entries);
        body.append(details);
      }
    }

    void run(list);
  }
}
