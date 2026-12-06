const title = 'Vendor bill review';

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

function facts(rows) {
  const el = node('dl');
  for (const [key,value] of rows) if (value!==null && value!==undefined) el.append(node('dt',key),node('dd',value));
  return el;
}

function saveOriginal(file) {
  const bytes = Uint8Array.from(atob(file.data.replace(/\s/g,'')),c => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes],{type:'application/octet-stream'})), a = node('a');
  a.href=url;
  a.download=file.name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
}

export function installVendorBillReview(studio,context,signal,app) {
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
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Vendor bill review closed.','AbortError');
      return context.files.request(operation,{resource:'field-service',...fields});
    }

    const call=(op,fields={}) => request('vendor-bill-'+op,fields);
    const from=(data,op,fields={}) => call(op,{bill:data.id,...fields});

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

    function saved(message) {
      const file=studio.inspect();
      if (!file.project || !file.acceptedRevision) throw Error(message);
      if (file.dirty) throw Error('Save the current project before continuing.');
      return {project:file.project,revision:file.acceptedRevision};
    }

    function showBody(...content) {
      body.replaceChildren(...content);
      dialog.scrollTop=0;
    }

    const coins = value => value == null ? null : BigInt(value).toLocaleString()+' CC';
    const all = () => button('All vendor bills',list);

    function pick(rows,label) {
      const control=select(rows,label);
      return {control, get value() { return rows[Number(control.value)]; }};
    }

    async function list() {
      const {bills,businesses}=await call('list');
      showBody(node('h3',title));
      if (app==='property-management' && businesses.length) {
        body.append(button('Start a vendor bill review',() => start(businesses)));
      }
      for (const row of bills) {
        const card=node('article');
        card.append(node('h4',row.name),row.number ? node('p',row.number) : '',
          button('Open vendor bill',async () => show(await from(row,'details'))));
        body.append(card);
      }
      if (!bills.length) body.append(node('p','No vendor bills addressed to this account.'));
    }

    async function start(businesses) {
      const current=saved('Open the saved Property Management project for this property.');
      const projects=[];
      let after=null;
      do {
        const page=await request('project-list',{after});
        projects.push(...page.projects);
        after=page.next;
      } while(after);
      const business=pick(businesses), fieldProject=pick(projects,row => row.title);
      showBody(all(),node('h3','Find assigned property visits'),
        form('Find visits',[field('Property organization',business.control),
          field('Saved Field Service project',fieldProject.control)],async () => {
          const source={business:business.value.id,propertyProject:current.project,propertyRevision:current.revision,
            fieldProject:fieldProject.value.id,fieldRevision:fieldProject.value.acceptedRevision};
          chooseVisits(source,await call('options',source));
        }));
    }

    function chooseVisits(source,{assignments,payers}) {
      const booked=assignments.filter(row => row.sites.length);
      const sites=[...new Map(booked.flatMap(a => a.sites).map(site => [JSON.stringify([site.book,site.property]),site])).values()];
      const site=pick(sites), payer=pick(payers), visitFields=node('fieldset');
      const available=[];
      function showVisits() {
        available.length=0;
        visitFields.replaceChildren(node('legend','Visits to be billed'));
        if (site.control.value==='') return;
        for (const row of booked) {
          if (!row.sites.some(s => s.book===site.value.book && s.property===site.value.property)) continue;
          const check=node('input');
          check.type='checkbox';
          check.style.width='auto';
          const caption=node('label',row.title);
          caption.prepend(check);
          const visit=node('div');
          visit.append(caption,node('p',row.date+' · '+row.vendor));
          visitFields.append(visit);
          available.push({check,row});
        }
      }
      showVisits();
      site.control.onchange=showVisits;
      showBody(all(),node('h3','Select the property and visits'),
        form('Start review',[field('Saved property',site.control),field('Appointed payer',payer.control),visitFields],
          async () => {
            const assignments=available.filter(v => v.check.checked).map(v => v.row.id);
            if (!assignments.length) throw Error('Select at least one assigned visit.');
            show(await call('start',{bill:crypto.randomUUID(),...source,book:site.value.book,property:site.value.property,
              payer:payer.value.id,assignments}));
          }));
    }

    async function terms(data) {
      const source=saved('Open the saved Contracts project with the original service agreement.');
      const [choices,{businesses}]=await Promise.all([from(data,'contracts',source),call('list')]);
      const agreement=pick(choices,row => row.title+' · '+row.name), business=pick(businesses);
      showBody(button('Back to vendor bill',() => show(data)),node('h3','Share service agreement'),
        form('Sign and send original agreement',[field('Vendor organization',business.control),field('Original service agreement',agreement.control)],
          async () => {
            const a=agreement.value;
            show(await from(data,'offer',{business:business.value.id,...source,contract:a.contract,document:a.document,proof:a.digest}));
          }));
    }

    function draft(data) {
      const source=saved('Open the vendor’s saved Invoicing project.');
      const prices=data.lines.map(line => {
        const control=input('number','1');
        control.max='90071992547409';
        return {id:line.id,label:field(line.title+' (CC)',control),control};
      });
      showBody(button('Back to vendor bill',() => show(data)),node('h3','Price assigned visits'),
        form('Create vendor invoice draft',prices.map(row => row.label),async () => {
          show(await from(data,'draft',{...source,prices:Object.fromEntries(prices.map(r => [r.id,Number(r.control.value)]))}));
          notice.textContent='Reopen the saved Invoicing project. Review the invoice, mark it as sent and save.';
        }));
    }

    function decide(data,line) {
      const decision=pick([{id:true,name:'Approve completed work'},{id:false,name:'Dispute this charge'}]);
      const reason=input();
      reason.maxLength=500;
      showBody(button('Back to vendor bill',() => show(data)),node('h3','Review '+line.title),
        facts([['Billed charge',coins(line.amount)],['Scheduled work',line.scope],
          ['Signed visit completion',line.completed??'Awaiting completion']]),
        form('Sign visit decision',[field('Decision',decision.control),field('Reason',reason)],async () => {
          show(await from(data,'decide',{assignment:line.id,accepted:decision.value.id,reason:reason.value.trim()}));
          notice.textContent='Visit decision saved.';
        }));
    }

    async function link(data) {
      const source=saved('Open the property organization’s saved XCC Accounting project.');
      const books=await from(data,'account-options',source);
      if (!books.length) throw Error('Open a saved Accounting book using XCC.');
      const book=pick(books);
      const coding=[
        ['expense','Repairs expense',['expense','otherExpense','cogs']],
        ['payable','Vendor payable',['ap']],['wallet','Regular CC wallet',['bank']],
        ['fee','Sending fee expense',['expense','otherExpense']],
      ];
      const accountFields=node('div');
      let accounts;
      function showAccounts() {
        const current=book.control.value==='' ? [] : book.value.accounts;
        accounts=coding.map(([key,name,types]) => [key,name,pick(current.filter(a => types.includes(a.type)))]);
        accountFields.replaceChildren(...accounts.map(([,name,a]) => field(name,a.control)));
      }
      showAccounts();
      book.control.onchange=showAccounts;
      showBody(button('Back to vendor bill',() => show(data)),node('h3','Link vendor bill accounts'),
        form('Sign and link Accounting book',[field('Native Accounting book',book.control),accountFields],async () => {
          const mapping=Object.fromEntries(accounts.map(([key,,a]) => [key,a.value.id]));
          show(await from(data,'bind',{...source,book:book.value.id,mapping}));
        }));
    }

    function settlement(data) {
      const ref=input();
      return form('Post signed vendor payment',[field('Posted Ledger reference',ref)],async () => {
        show(await from(data,'post',{reference:ref.value.trim()}));
        notice.textContent='Payment posted. Reopen the saved Accounting book to see both journals.';
      });
    }

    function visitCard(data,line) {
      const card=node('article');
      card.append(node('h4',line.title),facts([['Visit date',line.day],['Scope',line.scope],['Billed charge',coins(line.amount)],
          ['Signed completion',line.completed],['Decision',line.approved===true ? 'Approved' :
            line.approved===false ? 'Disputed' : 'Awaiting review'],['Review reason',line.reason]]));
      if (app==='property-management' && data.role==='manager' && data.invoice?.issued && line.approved==null) {
        card.append(button('Review visit',() => decide(data,line)));
      }
      return card;
    }

    function show(data) {
      showBody(all(),node('h3',data.site.name),
        facts([['Property address',data.site.addressText],['Property organization',data.funder],
          ['Vendor',data.payee??data.vendor],['Appointed payer',data.payer],['Service agreement',data.contract?.accepted?'Accepted':null],
          ['Vendor invoice',data.invoice?.number],['Invoice issued',data.invoice?.issued],['Original billed total',coins(data.invoice?.amount)],
          ['Approved principal',coins(data.approved)],['Disputed charges',coins(data.disputed)],['Awaiting review',coins(data.pending)],
          ['Paid principal',coins(data.payment?.amount)],['Payer sending fee',coins(data.payment?.fee)],
          ['Settlement reference',data.payment?.reference]]));
      if (data.contract) body.append(button('Download original service agreement',async () => saveOriginal(await from(data,'pdf'))));
      if (app==='contracts' && data.role==='vendor' && !data.contract) body.append(button('Share service agreement',() => terms(data)));
      if (app==='property-management' && data.role==='manager' && data.contract && !data.contract.accepted) {
        body.append(button('Sign and accept service agreement',async () => show(await from(data,'accept',{proof:data.contract.proof}))));
      }
      if (app==='invoicing' && data.role==='vendor' && data.contract?.accepted && !data.invoice) {
        body.append(button('Draft invoice for assigned visits',() => draft(data)));
      }
      if (app==='invoicing' && data.role==='vendor' && data.payment && !data.vendorRecorded) {
        body.append(button('Apply verified payment to invoice',async () => {
          await from(data,'receive');
          show(await from(data,'details'));
          notice.textContent='Ledger principal recorded. Reopen the original invoice to view its remaining balance.';
        }));
      }
      if (data.booked && !data.payment && ['payer','manager'].includes(data.role)) {
        body.append(facts([['Ledger payee organization reference',data.payeeId],['Ledger payment purpose',data.paymentPurpose]]));
      }
      if (app==='accounting' && data.role==='manager') {
        if (!data.bookLinked) body.append(button('Link vendor bill accounts',() => link(data)));
        else if (data.invoice?.issued && BigInt(data.pending)===0n && BigInt(data.approved)>0n) {
          if (!data.booked) body.append(button('Post approved visit costs',async () => {
            show(await from(data,'post',{reference:null}));
            notice.textContent='Approved costs posted in Accounting.';
          }));
          else if (!data.payment) body.append(settlement(data));
        }
      }
      for (const line of data.lines) body.append(visitCard(data,line));
    }

    void run(list);
  }
}
