const title = 'Consignments';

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

function input(type = 'text',minimum = '0.001',step = '0.001') {
  const el = node('input');
  el.type = type;
  el.required = true;
  el.maxLength = 160;
  if (type==='number') { el.min=minimum; el.step=step; }
  return el;
}

function amount(raw) {
  if (!/^\d+(?:\.\d{1,2})?$/.test(raw)) throw Error('Enter an amount with up to two decimal places.');
  const [whole,fraction = ''] = raw.split('.');
  const units = Number(BigInt(whole)*100n+BigInt(fraction.padEnd(2,'0')));
  if (!Number.isSafeInteger(units)) throw Error('Enter an amount within the supported range.');
  return units;
}

function money(currency,minor) {
  return new Intl.NumberFormat(undefined,{style:'currency',currency}).format(Number(minor)/100);
}

function facts(rows) {
  const el = node('dl');
  for (const [key,value] of rows) if (value!==null && value!==undefined) el.append(node('dt',key),node('dd',value));
  return el;
}

function savePdf(file) {
  const bytes = Uint8Array.from(atob(file.data),c => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes],{type:'application/pdf'})), a = node('a');
  a.href=url;
  a.download=file.name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
}

export function installConsignments(studio,context,signal,app) {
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
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Consignments closed.','AbortError');
      return context.files.request(operation,{resource:'inventory',...fields});
    }

    const call=(op,fields={}) => request('consign-'+op,fields);
    const from=(data,op,fields={}) => call(op,{consignment:data.id,...fields});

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

    const back=data => button('Back to consignment',() => show(data));

    function saved(message) {
      const file=studio.inspect();
      if (!file.project || !file.acceptedRevision || file.dirty) throw Error(message);
      return {project:file.project,revision:file.acceptedRevision};
    }

    async function stockrooms() {
      const books=[];
      let after=null;
      do {
        const page=await request('project-list',{after});
        books.push(...page.projects);
        after=page.next;
      } while(after);
      return books;
    }

    async function list() {
      const {businesses,consignments}=await call('list');
      body.replaceChildren();
      if (app==='contracts' && businesses.length)
        body.append(button('Offer goods on consignment',() => offerSources(businesses)));
      if (!consignments.length) body.append(node('p','No consignments available.'));
      for (const row of consignments) {
        const card=node('article');
        card.append(node('h3',row.title),node('p',row.owner+' · '+row.sku),
          button('Open consignment',async () => show(await from(row,'details'))));
        body.append(card);
      }
    }

    async function offerSources(businesses) {
      const agreement=saved('Open and save the Contracts project with its unit sale price and agreement PDF.');
      const books=await stockrooms(), business=select(businesses), book=select(books,row => row.title);
      body.replaceChildren(button('All consignments',list), node('h3','Select the supplying stockroom'));
      if (!books.length) { body.append(node('p','Save the owner’s stockroom in Inventory first.')); return; }
      body.append(form('Choose consignment terms',[field('Owning business',business),field('Owner’s saved stockroom',book)],async () => {
        const row=books[book.value], source={business:businesses[business.value].id,...agreement,
          stockroom:row.id,stockRevision:row.acceptedRevision};
        offer(source,await call('offer-options',source));
      }));
    }

    function offer(source,{agreements,stock,consignees}) {
      const agreement=select(agreements,row => row.title+' · '+money(row.currency,row.amount)+' per unit');
      const item=select(stock,row => row.sku+' · '+row.location_name+' · '+row.held+' '+row.unit);
      const consignee=select(consignees), qty=input('number'), pct=input('number','0','0.01'), id=crypto.randomUUID();
      pct.max='99.99';
      body.replaceChildren(button('All consignments',list),node('h3','Sign a consignment offer'));
      if (!agreements.length || !stock.length || !consignees.length) {
        body.append(node('p','Choose an agreement with a PDF, stock on hand and an invited supplier account.')); return;
      }
      body.append(form('Sign and offer goods',[
        field('Agreement and unit sale price',agreement),field('Owner SKU and location',item),
        field('Quantity offered',qty),field('Consignee account',consignee),field('Commission percent',pct),
      ],async () => {
        const a=agreements[agreement.value], p=stock[item.value];
        show(await call('offer',{consignment:id,...source,terms:{contract:a.contract,document:a.document,pdf:a.digest,
          location:p.location,product:p.product,quantity:qty.valueAsNumber,consignee:consignees[consignee.value].id,
          commissionBps:amount(pct.value)}}));
      }));
    }

    async function accept(data) {
      const {businesses}=await call('list'), books=await stockrooms();
      const companies=businesses.filter(row => row.id!==data.ownerBusiness);
      const business=select(companies), book=select(books,row => row.title);
      body.replaceChildren(back(data),node('h3','Name the warehouse and operator'));
      if (!companies.length || !books.length) {
        body.append(node('p','Open the consignee’s business and save its stockroom first.')); return;
      }
      body.append(form('Choose the custody arrangement',[field('Consignee business',business),field('Saved warehouse stockroom',book)],
        async () => {
          const source={business:companies[business.value].id,project:books[book.value].id,revision:books[book.value].acceptedRevision};
          const options=await from(data,'warehouse-options',source);
          const location=select(options.locations), operator=select(options.operators);
          body.replaceChildren(back(data),node('h3','Accept the original terms and physical custody'));
          if (!options.locations.length || !options.operators.length) {
            body.append(node('p','Choose an existing location and appoint a warehouse operator to the business.')); return;
          }
          body.append(form('Sign consignment terms',[field('Warehouse location',location),field('Warehouse operator',operator)],async () =>
            show(await from(data,'accept',{...source,digest:data.terms,location:options.locations[location.value].id,
              operator:options.operators[operator.value].id}))));
        }));
    }

    async function ledger(data) {
      const source=saved('Open and save the consignee’s Accounting book first.'), books=await from(data,'accounts',source);
      const chosen=select(books);
      body.replaceChildren(back(data),node('h3','Select the original Accounting book'));
      if (!books.length) { body.append(node('p','Use an Accounting book in the contract currency.')); return; }
      body.append(form('Choose consignment accounts',[field('Accounting location book',chosen)],() => {
        const b=books[chosen.value], bank=b.accounts.filter(x=>x.purpose==='bank'), income=b.accounts.filter(x=>x.purpose==='commission');
        const proceeds=b.accounts.filter(x=>x.purpose==='proceeds');
        const a=select(bank), c=select(income), d=select(proceeds);
        body.replaceChildren(back(data),node('h3','Choose the accounts for custody sales'));
        body.append(form('Save consignment accounts',[field('Bank account',a),field('Commission income account',c),
          field('Owner proceeds liability account',d)],async () =>
          show(await from(data,'bind-ledger',{...source,book:b.id,bank:bank[a.value].id,income:income[c.value].id,payable:proceeds[d.value].id}))));
      }));
    }

    function physical(data,kind,entry) {
      const count=kind==='count', receive=kind==='receive', acceptReturn=kind==='return';
      const qty=input('number',count?'0':'0.001'), note=input(), nonce=crypto.randomUUID();
      const caption=count?'Sign warehouse count':receive?'Sign physical custody':'Sign returned stock';
      const expected=count?data.available:receive?data.offered:entry.quantity;
      body.replaceChildren(back(data),node('h3',caption),facts([['Expected quantity',expected+' '+data.unit]]));
      const fields=[field('Observed quantity',qty)];
      if (count) fields.push(field('Count note',note));
      body.append(form(caption,fields,async () => {
        const args={quantity:qty.valueAsNumber};
        if (count) Object.assign(args,{entry:nonce,note:note.value});
        if (acceptReturn) args.entry=entry.id;
        show(await from(data,kind,args));
      }));
    }

    function move(data,kind) {
      const sale=kind==='sale', qty=input('number'), reference=input(), confirmed=input('text'), entry=crypto.randomUUID();
      confirmed.inputMode='decimal';
      const caption=sale?'Sign consignment sale':'Sign return dispatch';
      body.replaceChildren(back(data),node('h3',caption),facts([['Held for this owner',data.available+' '+data.unit],
        ['Contract unit price',sale?money(data.currency,data.unitMinor):null]]));
      const fields=[field('Quantity',qty),field(sale?'External sale reference':'Return package reference',reference)];
      if (sale) fields.push(field('Amount received',confirmed));
      body.append(form(caption,fields,async () =>
        show(await from(data,'move',{entry,kind,quantity:qty.valueAsNumber,reference:reference.value,amount:sale?amount(confirmed.value):null}))));
    }

    function remit(data) {
      const value=input('text'), reference=input(), entry=crypto.randomUUID();
      value.inputMode='decimal';
      body.replaceChildren(back(data),node('h3','Record an external payout'),
        facts([['Owner proceeds still due',money(data.currency,data.due)]]));
      body.append(form('Sign recorded payout',[field('Amount paid',value),field('External payout reference',reference)],async () =>
        show(await from(data,'remit',{entry,amount:amount(value.value),reference:reference.value}))));
    }

    function show(data) {
      const stage=data.receipt?'Custody signed':data.dispatch?'Dispatched to warehouse':data.signed?'Terms signed':'Offered';
      body.replaceChildren(button('All consignments',list),node('h3',data.title),node('p',stage),facts([
        ['Consignment reference',data.reference],['Owner',data.owner],['Consignee',data.consignee],
        ['Warehouse operator',data.operator],['Owning stockroom',data.source],['Custody location',data.warehouse],
        ['Goods',data.sku+' · '+data.product],['Offered',data.offered+' '+data.unit],['Held for owner',data.available+' '+data.unit],
        ['Sold',data.sold+' '+data.unit],['Return in transit',data.returning+' '+data.unit],['Returned to owner',data.returned+' '+data.unit],
        ['Contract edition',data.revisions.agreement],['Owner dispatch edition',data.revisions.dispatch],
      ]));
      if (data.lots.length) body.append(facts(data.lots.map(x => ['Expiry '+(x.date||'undated'),x.qty+' '+data.unit])));
      if (data.currency) {
        body.append(facts([['Unit sale price',money(data.currency,data.unitMinor)],['Commission rate',data.commissionBps/100+'%'],
          ['Gross sales',money(data.currency,data.gross)],['Consignee commission',money(data.currency,data.commission)],
          ['Paid to owner',money(data.currency,data.remitted)],['Owner proceeds due',money(data.currency,data.due)]]),
          button('Download agreement PDF',async () => savePdf(await from(data,'pdf'))));
      }
      for (const signed of data.counts) body.append(facts([['Warehouse count',signed.observed+' '+data.unit+' observed by '+signed.actor],
        ['Expected',signed.expected+' '+data.unit],['Variance',(signed.observed-signed.expected)+' '+data.unit],['Count note',signed.note]]));
      for (const movement of data.movements) {
        const card=node('article');
        card.append(node('h3',movement.kind==='sale'?'Sale '+movement.reference:'Return '+movement.reference),
          facts([['Quantity',movement.quantity+' '+data.unit],['Accounting edition',movement.journal],['Owner return edition',movement.returnRevision]]));
        if (movement.kind==='return' && !movement.received && data.role==='owner' && app==='inventory')
          card.append(button('Receive returned goods',() => physical(data,'return',movement)));
        body.append(card);
      }
      for (const payment of data.payments||[]) body.append(facts([['External payout',payment.reference],
        ['Amount',money(data.currency,payment.amount)],['Accounting edition',payment.journal]]));
      if (data.role==='consignee' && app==='contracts' && !data.signed)
        body.append(button('Review and accept consignment',() => accept(data)));
      if (data.role==='owner' && app==='inventory' && data.signed && !data.dispatch)
        body.append(button('Dispatch consigned goods',async () => show(await from(data,'dispatch'))));
      if (data.role==='warehouse' && app==='inventory') {
        if (data.dispatch && !data.receipt) body.append(button('Receive into custody',() => physical(data,'receive')));
        if (data.receipt) body.append(button('Count consigned stock',() => physical(data,'count')));
        if (data.available>0) body.append(button('Send goods back to owner',() => move(data,'return')));
      }
      if (data.role==='consignee' && app==='accounting' && data.signed) {
        if (!data.accounting) body.append(button('Connect consignment accounts',() => ledger(data)));
        if (data.due>0) body.append(button('Record owner payout',() => remit(data)));
      }
      if (data.role==='consignee' && app==='inventory' && data.accounting && data.available>0)
        body.append(button('Record consignment sale',() => move(data,'sale')));
    }

    void run(list);
  }
}
