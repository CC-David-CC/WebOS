const title = 'Market trades';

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

function savePdf(file) {
  const bytes = Uint8Array.from(atob(file.data),c => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes],{type:'application/pdf'})), a = node('a');
  a.href=url;
  a.download=file.name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
}

export function installMarketTrades(studio,context,signal,app) {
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
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Market trades closed.','AbortError');
      return context.files.request(operation,{resource:'inventory',...fields});
    }

    const call=(op,fields={}) => request('market-'+op,fields);
    const from=(data,op,fields={}) => call(op,{trade:data.id,...fields});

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

    const back=data => button('Back to trade',() => show(data));

    function saved(message) {
      const file=studio.inspect();
      if (!file.project || !file.acceptedRevision || file.dirty) throw Error(message);
      return {project:file.project,revision:file.acceptedRevision};
    }

    const all = () => button('All market trades',list);
    const stockLabel = item => [item.name,item.sku,item.location_name,item.unit].join(' · ');

    async function inventoryBooks() {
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
      const {businesses,trades} = await call('list');
      body.replaceChildren();
      if (app==='contracts' && businesses.length) body.append(button('Offer a market trade',() => producerSource(businesses)));
      if (!trades.length) body.append(node('p','No market trades available.'));
      for (const trade of trades) {
        const card = node('article');
        card.append(node('h3',trade.title),node('p',trade.sku),
          button('Open trade',async () => show(await from(trade,'details'))));
        body.append(card);
      }
    }

    async function producerSource(businesses) {
      const contract = saved('Open and save the priced Contracts agreement with its original PDF.');
      const books = await inventoryBooks(), company = select(businesses), book = select(books,r => r.title);
      body.replaceChildren(all(),node('h3','Select the producing stockroom'));
      if (!books.length) { body.append(node('p','Save the producing stockroom in Inventory.')); return; }
      body.append(form('Review the stock and agreement',[field('Producing business',company),field('Producing stockroom',book)],async () => {
        const selected = books[book.value];
        const source = {...contract,business:businesses[company.value].id,stockroom:selected.id,stockRevision:selected.acceptedRevision};
        offer(source,await call('options',source));
      }));
    }

    function offer(source,{contracts,stock,buyers,clerks}) {
      body.replaceChildren(all(),node('h3','Offer the grade, conversion and price'));
      if (!contracts.length || !stock.length || !buyers.length || !clerks.length) {
        body.append(node('p','Save a priced agreement PDF and stock on hand. Invite the buyer and appoint an independent reviewer.'));
        return;
      }
      const agreement = select(contracts,r => r.title+' · '+money(r.currency,r.amount)+' per pack');
      const item = select(stock,stockLabel), buyer = select(buyers), clerk = select(clerks);
      const pack = input(), size = input('number','0.001','0.001'), packs = input('number','1'), grade = input();
      pack.maxLength = 32;
      grade.maxLength = 80;
      packs.max = '1000000';
      const trade = crypto.randomUUID();
      body.append(form('Sign and offer trade',[
        field('Agreement and price per pack',agreement),field('Source item and location',item),field('Buyer account',buyer),
        field('Market clerk',clerk),field('Pack unit',pack),field('Base units per pack',size),
        field('Offered packs',packs),field('Accepted grade',grade),
      ],async () => {
        const a = contracts[agreement.value], p = stock[item.value];
        show(await call('offer',{trade,...source,terms:{
          contract:a.contract,document:a.document,pdf:a.digest,product:p.product,location:p.location,
          buyer:buyers[buyer.value].id,clerk:clerks[clerk.value].id,pack:pack.value.trim(),
          packSize:size.valueAsNumber,packs:packs.valueAsNumber,grade:grade.value.trim(),
        }}));
      }));
    }

    async function buyerSource(data) {
      const {businesses} = await call('list');
      const choices = businesses.filter(b => b.id!==data.sellerBusiness), books = await inventoryBooks();
      body.replaceChildren(back(data),node('h3','Select the buyer’s receiving stockroom'));
      if (!choices.length || !books.length) {
        body.append(node('p','Save this buying business’s receiving stockroom in Inventory.')); return;
      }
      const company = select(choices), book = select(books,r => r.title);
      body.append(form('Review receiving locations',[field('Buying business',company),field('Receiving stockroom',book)],async () => {
        const b = books[book.value];
        const source = {business:choices[company.value].id,project:b.id,revision:b.acceptedRevision};
        const options = await from(data,'buyer-options',source);
        body.replaceChildren(back(data),node('h3','Sign the original market terms'));
        if (!options.length) {
          body.append(node('p','Use a receiving item with the same SKU, unit, expiry tracking and currency.')); return;
        }
        const location = select(options,stockLabel);
        body.append(form('Accept agreed market terms',[field('Receiving item and location',location)],async () => {
          const selected = options[location.value];
          show(await from(data,'accept',{...source,digest:data.digest,product:selected.product,location:selected.location}));
        }));
      }));
    }

    function inspect(data) {
      const accepted = input('number'), rejected = input('number');
      accepted.max = rejected.max = String(data.offeredPacks);
      rejected.value = '0';
      const measured = input('number','0','0.001');
      const condition = node('textarea'), other = input();
      other.maxLength = 80;
      condition.required = true;
      condition.maxLength = 500;
      const gradeField = field('Rejected grade or condition',other);
      function showRejected() {
        gradeField.hidden = !(rejected.valueAsNumber>0);
        other.required = !gradeField.hidden;
      }
      rejected.oninput = showRejected;
      showRejected();
      body.replaceChildren(back(data),node('h3','Inspect the market delivery'),facts([
        ['Accepted grade',data.grade],['Offered packs',data.offeredPacks],['Agreed conversion',data.packSize+' '+data.unit+' per '+data.pack],
      ]),form('Sign inspection and receipt',[
        field('Accepted packs',accepted),field('Rejected packs',rejected),gradeField,
        field('Measured accepted '+data.unit,measured),field('Observed condition',condition),
      ],async () => show(await from(data,'inspect',{
        accepted:accepted.valueAsNumber,rejected:rejected.valueAsNumber,measured:measured.valueAsNumber,
        rejectedGrade:other.required?other.value.trim():null,note:condition.value.trim(),
      }))));
    }

    async function draft(data) {
      const source = saved('Open and save the producer’s original Invoicing project.');
      const changed = await from(data,'draft',source);
      show(changed);
      await studio.refreshSavedProject(source.project,changed.invoice.draft);
    }

    function show(data) {
      body.replaceChildren(all(),node('h3',data.title),facts([
        ['Trade reference',data.reference],['Producer',data.producer],['Buyer',data.buyerName || data.buyer],['Market clerk',data.clerk],
        ['Agreement revision',data.agreement],['Product',data.product+' · '+data.sku],['Accepted grade',data.grade],
        ['Offered packs',data.offeredPacks+' × '+data.pack],['Agreed conversion',data.packSize+' '+data.unit+' per '+data.pack],
        ['Price per pack',money(data.currency,data.price)],['Buyer approval',data.acceptedAt?'Signed':'Awaiting signature'],
      ]),button('Download original agreement PDF',async () => savePdf(await from(data,'pdf'))));
      if (app==='contracts' && data.role==='buyer' && !data.acceptedAt)
        body.append(button('Review and accept terms',() => buyerSource(data)));
      if (app==='inventory' && data.role==='clerk' && data.acceptedAt && !data.receipt)
        body.append(button('Inspect market delivery',() => inspect(data)));
      const receipt = data.receipt;
      if (!receipt) return;
      body.append(node('h4','Signed market receipt'),facts([
        ['Accepted packs',receipt.accepted],['Accepted weight or count',receipt.measured+' '+data.unit],
        ['Rejected packs',receipt.rejected],['Rejected grade or condition',receipt.rejectedGrade],
        ['Missing packs',receipt.missing],['Observed condition',receipt.note],
        ['Accepted total',money(data.currency,receipt.total)],['Receipt revision',receipt.original],
        ['Producer stock revision',receipt.producerStock],['Buyer stock revision',receipt.buyerStock],
      ]));
      if (receipt.delivery) body.append(node('p','The signed receipt is addressed to you in Document exchange in Records.'));
      if (app==='invoicing' && data.role==='producer' && receipt.accepted>0 && !data.invoice)
        body.append(button('Create invoice draft from receipt',() => draft(data)));
      if (data.invoice) body.append(node('h4','Invoice '+data.invoice.number),facts([
        ['Status',data.invoice.voided?'Void':data.invoice.issued?'Issued':'Draft'],
        ['Issued invoice revision',data.invoice.issued],['Invoice total',money(data.currency,receipt.total)],
      ]));
    }

    void run(list);
  }
}
