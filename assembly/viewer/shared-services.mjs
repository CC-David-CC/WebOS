const title = 'Shared services';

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

function input(type = 'text') {
  const el = node('input');
  el.type = type;
  el.required = true;
  el.maxLength = 160;
  if (type==='number') { el.min='1'; el.max='1000000'; el.step='1'; }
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

export function installSharedServices(studio,context,signal,app) {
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
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Shared services closed.','AbortError');
      return context.files.request(operation,{resource:'accounting',...fields});
    }

    const call=(op,fields={}) => request('shared-'+op,fields);
    const from=(data,op,fields={}) => call(op,{service:data.id,...fields});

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

    const back=data => button('Back to shared service',() => show(data));

    function saved(message) {
      const file=studio.inspect();
      if (!file.project || !file.acceptedRevision || file.dirty) throw Error(message);
      return {project:file.project,revision:file.acceptedRevision};
    }

    const all = () => button('All shared services',list);

    async function list() {
      const {businesses,services} = await call('list');
      body.replaceChildren();
      if (app==='contracts' && businesses.length) body.append(button('Offer a shared service',() => chooseHost(businesses)));
      if (!services.length) body.append(node('p','No shared services available.'));
      for (const row of services) {
        const card = node('article');
        card.append(node('h3',row.title),node('p',row.host),
          button('Open shared service',async () => show(await from(row,'details'))));
        body.append(card);
      }
    }

    function chooseHost(businesses) {
      const file = saved('Open and save the Contracts project with the priced agreement and original PDF.');
      const company = select(businesses);
      body.replaceChildren(all(),node('h3','Select the host town'),
        form('Choose the agreement terms',[field('Host town',company)],async () => {
          const source = {...file,team:businesses[company.value].id};
          offer(source,await call('options',source));
        }));
    }

    function offer(source,{contracts,partners,providers,treasurers,visits}) {
      const providerChoices = providers.filter(p => visits.filter(v => v.worker===p.actor).length>=2);
      body.replaceChildren(all(),node('h3','Sign a shared service agreement'));
      if (!contracts.length || !partners.length || !providerChoices.length || !treasurers.length) {
        body.append(node('p','Save a priced agreement PDF, invite the neighboring council, schedule two visits for one provider, and appoint a treasurer.'));
        return;
      }
      const agreement = select(contracts,r => r.title+' · '+money(r.currency,r.amount));
      const partner = select(partners), treasurer = select(treasurers);
      const provider = select(providerChoices,r => r.name+' · '+r.person);
      const unit = input(), rate = input('number'), service = crypto.randomUUID();
      unit.maxLength = 80;
      const hostVisitField = field('Host assigned visit',select([]));
      const partnerVisitField = field('Neighbor assigned visit',select([]));
      const visitLabel = v => [v.title,v.date,v.start].join(' · ');
      let eligible, hostVisit, partnerVisit;
      function pickVisits() {
        eligible = visits.filter(v => v.worker===providerChoices[provider.value]?.actor);
        hostVisit = select(eligible,visitLabel);
        partnerVisit = select(eligible,visitLabel);
        hostVisitField.lastElementChild.replaceWith(hostVisit);
        partnerVisitField.lastElementChild.replaceWith(partnerVisit);
      }
      provider.onchange = pickVisits;
      pickVisits();
      body.append(form('Sign and offer shared service',[
        field('Agreement and PDF',agreement),field('Neighboring council',partner),field('Service provider',provider),
        field('Host treasurer',treasurer),hostVisitField,partnerVisitField,field('Measured unit',unit),
        field('Regular CC per currency unit',rate),
      ],async () => {
        const a = contracts[agreement.value], p = providerChoices[provider.value];
        show(await call('offer',{service,...source,terms:{
          partner:partners[partner.value].id,enterprise:p.business,operator:p.actor,treasurer:treasurers[treasurer.value].id,
          rate:rate.valueAsNumber,hostVisit:eligible[hostVisit.value].id,partnerVisit:eligible[partnerVisit.value].id,
          contract:a.contract,document:a.document,pdf:a.digest,unit:unit.value.trim(),
        }}));
      }));
    }

    async function accept(data) {
      const {businesses} = await call('list');
      const companies = businesses.filter(r => ![data.hostBusiness,data.providerBusiness].includes(r.id));
      body.replaceChildren(back(data),node('h3','Choose the neighboring town'));
      if (!companies.length) { body.append(node('p','Open the neighboring town under its own council account.')); return; }
      const company = select(companies);
      body.append(form('Choose the neighboring treasurer',[field('Neighboring town',company)],async () => {
        const team = companies[company.value].id, treasurers = await from(data,'partner-options',{team});
        body.replaceChildren(back(data),node('h3','Sign the original service agreement'));
        if (!treasurers.length) { body.append(node('p','Appoint the neighboring town’s treasurer first.')); return; }
        const treasurer = select(treasurers);
        body.append(form('Sign neighboring agreement',[field('Neighbor treasurer',treasurer)],async () =>
          show(await from(data,'accept',{team,treasurer:treasurers[treasurer.value].id,digest:data.digest}))));
      }));
    }

    function report(data,visit) {
      const units = input('number'), note = node('textarea');
      note.required = true;
      note.maxLength = 1000;
      body.replaceChildren(back(data),node('h3',visit.title),
        form('Sign actual work',[field('Actual units',units),field('Operating evidence',note)],async () =>
          show(await from(data,'report',{assignment:visit.id,units:units.valueAsNumber,note:note.value.trim()}))));
    }

    async function ledger(data) {
      const source = saved('Open and save this town’s Accounting book in the agreement currency.');
      const books = await from(data,'accounts',source), book = select(books);
      body.replaceChildren(back(data),node('h3','Select this town’s Accounting book'));
      if (!books.length) { body.append(node('p','Use an original Accounting book in the agreement currency.')); return; }
      body.append(form('Choose settlement accounts',[field('Accounting book',book)],() => {
        const selected = books[book.value];
        const expenses = selected.accounts.filter(a => a.purpose==='expense'), assets = selected.accounts.filter(a => a.purpose==='wallet');
        const expense = select(expenses), fee = select(expenses), wallet = select(assets);
        body.replaceChildren(back(data),node('h3','Assign accounts for the settlement'));
        if (expenses.length<2 || !assets.length) {
          body.append(node('p','Add two separate expense accounts and one other current asset for the regular CC wallet.'));
          return;
        }
        body.append(form('Save settlement accounts',[
          field('Service expense account',expense),field('Transfer fee expense account',fee),field('Regular CC asset account',wallet),
        ],async () => show(await from(data,'bind-ledger',{...source,book:selected.id,expense:expenses[expense.value].id,
          fee:expenses[fee.value].id,wallet:assets[wallet.value].id}))));
      }));
    }

    function attach(data) {
      const reference = input();
      body.replaceChildren(back(data),node('h3','Record this town’s Ledger settlement'),
        form('Record settlement',[field('Ledger payment reference',reference)],async () =>
          show(await from(data,'attach',{reference:reference.value.trim()}))));
    }

    function show(data) {
      const council = data.role.endsWith('-council'), treasurer = data.role.endsWith('-treasurer');
      body.replaceChildren(all(),node('h3',data.title),facts([
        ['Agreement revision',data.agreement],['Provider',data.provider],
        ['Agreed service cost',money(data.currency,data.totalMinor)],
        ['Settlement rate',data.ccRate+' regular CC per '+data.currency],
        ['Host council',data.signed.host.council],['Neighboring council',data.signed.partner?.council || 'Awaiting signature'],
      ]),button('Download original agreement PDF',async () => savePdf(await from(data,'pdf'))));
      if (app==='contracts' && data.role==='partner-council' && !data.signed.partner)
        body.append(button('Sign for neighboring town',() => accept(data)));

      for (const visit of data.visits) {
        const card = node('article');
        card.append(node('h4',visit.title),facts([
          ['Town',visit.side==='host'?'Host town':'Neighboring town'],
          ['Visit date',visit.day],
          ['Field Service',visit.done?'Completed':'Awaiting completion'],
          ['Actual work',visit.report && visit.report.units+' '+data.unit],
          ['Operating evidence',visit.report?.note],['Field Service revision',visit.report?.edition],
        ]));
        if (app==='field-service' && data.role==='operator' && visit.done && !visit.report)
          card.append(button('Report actual work',() => report(data,visit)));
        body.append(card);
      }

      if (data.allocation) {
        body.append(node('h4','Cost allocation'));
        for (const [side,town] of Object.entries(data.towns)) {
          const allocation = data.allocation[side], card = node('article');
          card.append(node('h4',town.name),facts([
            ['Measured work',allocation.units+' '+data.unit],['Allocated cost',money(data.currency,allocation.minor)],
            ['Service principal',allocation.cc+' regular CC'],
            ['Council approval',data.approvals[side]?'Signed':'Awaiting approval'],
            ['Settlement',town.paymentRecorded?'Recorded':allocation.cc===0?'No payment due':'Awaiting payment'],
          ]));
          body.append(card);
        }
        if (app==='contracts' && council && !data.approvals[data.side])
          body.append(button('Approve cost allocation',async () => show(await from(data,'confirm',{digest:data.allocation.digest}))));
      }

      if (app==='accounting' && council && data.signed[data.side] && !data.ledger)
        body.append(button('Set up settlement accounts',() => ledger(data)));
      if (app==='accounting' && treasurer && data.ledger && data.confirmed && data.paymentPurpose && !data.payment) {
        const own = data.allocation[data.side];
        body.append(node('h4','Pay from this town’s regular wallet'),
          facts([['Recipient organization',data.provider],['Recipient wallet reference','party:'+data.providerBusiness],
            ['Amount',own.cc+' regular CC'],['Current sending fee',data.currentFee+' regular CC'],
            ['Current total debit',(own.cc+data.currentFee)+' regular CC'],['Ledger purpose',data.paymentPurpose]]),
          node('p','Send the amount in Ledger with this exact purpose. Copy the posted receipt reference here.'),
          button('Record Ledger settlement',() => attach(data)));
      }

      if (data.payment) {
        body.append(node('h4','This town’s recorded payment'),
          facts([['Ledger receipt',data.payment.reference],['Paid principal',data.payment.principal+' regular CC'],
            ['Actual sending fee',data.payment.fee+' regular CC'],['Total wallet debit',data.payment.totalDebit+' regular CC'],
            ['Fee booked at the agreed rate',money(data.currency,data.payment.nativeFee)],
            ['Posted by',data.payment.signer],['Accounting journal',data.payment.journal],
            ['Accounting revision',data.payment.revision]]));
      }
    }

    void run(list);
  }
}
