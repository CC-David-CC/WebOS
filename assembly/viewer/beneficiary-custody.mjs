const title = 'Beneficiary custody';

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

export function installBeneficiaryCustody(studio,context,signal,app) {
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
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Beneficiary custody closed.','AbortError');
      return context.files.request(operation,{resource:'accounting',...fields});
    }

    const call=(op,fields={}) => request('custody-'+op,fields);
    const from=(data,op,fields={}) => call(op,{holding:data.id,...fields});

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
      if (!file.project || !file.acceptedRevision || file.dirty) throw Error(message);
      return {project:file.project,revision:file.acceptedRevision};
    }

    function showBody(...content) {
      body.replaceChildren(...content);
      dialog.scrollTop=0;
    }

    const all=() => button('All custody accounts and holdings',list);
    const kinds=[{id:'lease-deposit',name:'Lease deposit'},{id:'restricted-funds',name:'Earmarked funds'},
      {id:'client-funds',name:'Client funds held'}];
    const movements={deposit:'Deposit',release:'Release',refund:'Refund'};

    function pick(rows,label) {
      const control=select(rows,label);
      return {control,get value() { return rows[Number(control.value)]; }};
    }

    function money(raw,currency) {
      const n=BigInt(raw), cents=n<0n ? -n : n;
      return currency+' '+(n<0n?'−':'')+(cents/100n).toLocaleString()+'.'+String(cents%100n).padStart(2,'0');
    }

    function minor(control) {
      const parsed=/^([0-9]{1,12})(?:\.([0-9]{1,2}))?$/.exec(control.value);
      if (!parsed) throw Error('Enter a bank amount with up to two decimal places.');
      const value=Number(parsed[1])*100+Number((parsed[2]??'').padEnd(2,'0'));
      if (value<1 || value>90071992547409) throw Error('Choose an amount within the supported bank limits.');
      return value;
    }

    async function list() {
      const {pools,holdings,businesses}=await call('list');
      showBody(node('h3',title));
      if (app==='accounting' && businesses.length) body.append(button('Open a custody account',() => setup(businesses)));
      for (const p of pools) {
        const card=node('article');
        card.append(node('h4',p.title),button('Open custody account',() => openPool(p.id)));
        body.append(card);
      }
      for (const h of holdings) {
        const card=node('article');
        card.append(node('h4',h.title),button('Open holding',() => openHolding(h.id)));
        body.append(card);
      }
      if (!pools.length && !holdings.length) body.append(node('p','No custody accounts or holdings addressed to this account.'));
    }

    function setup(businesses) {
      const source=saved('Open and save the Accounting project for the dedicated custody bank.');
      const team=pick(businesses), name=input(), denomination=input();
      denomination.maxLength=3;
      denomination.pattern='[A-Za-z]{3}';
      showBody(all(),node('h3','Choose the custody bank and currency'),
        form('Find custody accounts',[field('Business',team.control),field('Custody account title',name),field('Bank currency',denomination)],async() => {
          const args={team:team.value.id,title:name.value.trim(),currency:denomination.value.toUpperCase(),...source};
          const {team:teamId,currency,project,revision}=args;
          chart(args,await call('books',{team:teamId,currency,project,revision}));
        }));
    }

    function chart(args,choices) {
      if (!choices.length) throw Error('Open a saved Accounting book in the custody currency.');
      const book=pick(choices), mapping=node('div');
      let bank,liability;
      function update() {
        const accounts=book.control.value==='' ? [] : book.value.accounts;
        bank=pick(accounts.filter(a => a.type==='bank'));
        liability=pick(accounts.filter(a => ['otherCurrentLiability','longTermLiability'].includes(a.type)));
        mapping.replaceChildren(field('Custody bank account',bank.control),field('Beneficiary liability account',liability.control));
      }
      update();
      book.control.onchange=update;
      showBody(all(),node('h3','Connect the native custody accounts'),
        form('Sign and open custody account',[field('Native Accounting book',book.control),mapping],async () => {
          pool(await call('start',{pool:crypto.randomUUID(),...args,book:book.value.id,bank:bank.value.id,liability:liability.value.id}));
        }));
    }

    async function openPool(id) { pool(await call('overview',{pool:id})); }
    async function openHolding(id) { show(await call('details',{holding:id})); }

    function pool(data) {
      showBody(all(),node('h3',data.title),facts([['Custody bank',money(data.bank,data.currency)],
        ['Beneficiary liability',money(data.liability,data.currency)],['Held for beneficiaries',money(data.held,data.currency)],
        ['Unallocated bank difference',money(data.difference,data.currency)],
        ['Reconciliation',data.reconciles?'Balanced':'Check unallocated or unmatched custody movements']]));
      if (app==='contracts') body.append(button('Offer custody terms',() => offer(data)));
      for (const h of data.holdings) {
        const card=node('article');
        card.append(node('h4',h.title),facts([['Beneficiary',h.beneficiary],['Funds held',money(h.held,data.currency)]]),
          button('Open holding',() => openHolding(h.id)));
        body.append(card);
      }
    }

    async function offer(data) {
      const source=saved('Open and save the Contracts project with the original custody agreements.');
      const {agreements,beneficiaries}=await call('options',{pool:data.id,...source});
      const terms=pick(agreements,row => row.title+' · '+row.filename), beneficiary=pick(beneficiaries), kind=pick(kinds);
      const refund=input(), recipient=input(), recipientField=field('Release payee',recipient);
      function showPayee() {
        const show=kind.control.value!=='' && kind.value.id!=='lease-deposit';
        recipientField.hidden=!show;
        recipient.required=show;
      }
      kind.control.onchange=showPayee;showPayee();
      showBody(button('Back to custody account',() => pool(data)),node('h3','Address the original custody agreement'),
        form('Sign and send custody terms',[
          field('Original custody agreement',terms.control),field('Beneficiary',beneficiary.control),
          field('Kind of holding',kind.control),field('Refund beneficiary name',refund),recipientField,
        ],async () => {
          const original=terms.value;
          show(await call('offer',{holding:crypto.randomUUID(),pool:data.id,...source,terms:{
            beneficiary:beneficiary.value.id,kind:kind.value.id,agreement:original.agreement,document:original.document,digest:original.digest,
            refundTo:refund.value.trim(),releaseTo:kind.value.id==='lease-deposit'?null:recipient.value.trim(),
          }}));
        }));
    }

    async function linkLease(data) {
      const source=saved('Open and save the Property Management project with the original signed agreement on the lease.');
      const lease=pick(await from(data,'leases',source));
      showBody(button('Back to holding',() => show(data)),node('h3','Connect the original lease deposit'),
        form('Sign lease link',[field('Saved lease',lease.control)],async () => {
          show(await from(data,'link-lease',{...source,book:lease.value.book,lease:lease.value.lease}));
        }));
    }

    async function attach(data) {
      const rows=await from(data,'native');
      const entry=pick(rows,r => movements[r.kind]+' · '+r.reference+' · '+money(r.amount,data.currency));
      showBody(button('Back to holding',() => show(data)),node('h3','Match an original property posting'),
        rows.length ? form('Match posted property movement',[field('Posted Property Management movement',entry.control)],async () => {
          show(await from(data,'attach',{requestId:crypto.randomUUID(),event:entry.value.event}));
        }) : node('p','No unallocated deposit or refund has posted to the custody account.'));
    }

    function propose(data) {
      const choices=data.releaseTo ? [{id:'release',name:'Release to '+data.releaseTo},{id:'refund',name:'Refund to '+data.refundTo}]
        : [{id:'refund',name:'Refund to '+data.refundTo}];
      const kind=pick(choices), amount=input('number','0.01','0.01'), reference=input(), description=input();
      description.maxLength=500;
      showBody(button('Back to holding',() => show(data)),node('h3','Request a beneficiary instruction'),
        form('Send for beneficiary signature',[field('Release or refund',kind.control),field('Requested amount',amount),
          field('Bank reference',reference),field('Purpose',description)],async () => {
          show(await from(data,'order-request',{orderId:crypto.randomUUID(),kind:kind.value.id,
            amount:minor(amount),reference:reference.value.trim(),scope:description.value.trim()}));
        }));
    }

    async function record(data,order=null) {
      const source=saved('Open and save the Records project containing the cleared bank receipt.');
      const document=pick(await from(data,'originals',source));
      const reference=input(), amount=input('number','0.01','0.01'), day=input('date');
      const fields=order ? [] : [field('Bank reference',reference),field('Deposited amount',amount)];
      showBody(button('Back to holding',() => show(data)),node('h3',order?'Record cleared '+order.kind:'Record cleared deposit'),
        order ? facts([['Approved amount',money(order.amount,data.currency)],['Approved payee',order.payee],
          ['Approved bank reference',order.reference]]) : '',
        form('Sign and post bank receipt',[field('Original cleared receipt',document.control),...fields,field('Bank posting date',day)],async () => {
          const evidence={kind:order?.kind??'deposit',amount:order?Number(order.amount):minor(amount),
            reference:order?.reference??reference.value.trim(),day:day.value,orderId:order?.id??null,
            original:document.value.key,digest:document.value.digest};
          show(await from(data,'record',{requestId:crypto.randomUUID(),...source,evidence}));
        }));
    }

    function orderCard(data,order) {
      const card=node('article');
      card.append(node('h4',movements[order.kind]+' · '+order.reference),facts([
        ['Amount',money(order.amount,data.currency)],['Payment destination',order.payee],['Purpose',order.scope],
        ['Status',order.paid?'Cleared':order.approved?'Authorized':'Awaiting beneficiary signature'],
      ]));
      if (app==='contracts' && !data.custodian && !order.approved) {
        card.append(button('Approve exact instruction',async () => show(await from(data,'authorize',{orderId:order.id,proof:order.proof}))));
      }
      if (app==='records' && data.custodian && data.kind!=='lease-deposit' && order.approved && !order.paid) {
        card.append(button('Post cleared bank movement',() => record(data,order)));
      }
      return card;
    }

    function show(data) {
      showBody(data.custodian?button('Back to custody account',() => openPool(data.pool)):all(),node('h3',data.title),
        facts([['Beneficiary',data.beneficiary],['Holding type',kinds.find(row => row.id===data.kind)?.name],
          ['Agreed limit',money(data.ceiling,data.currency)],['Funds held',money(data.held,data.currency)],
          ['Available before new instructions',money(data.available,data.currency)],['Agreement',data.accepted?'Accepted':'Awaiting beneficiary'],
          ['Refund beneficiary',data.refundTo],['Release payee',data.releaseTo]]),
        button('Download original custody agreement',async () => saveOriginal(await from(data,'pdf',{movementId:null}))));
      if (!data.accepted) {
        if (app==='contracts' && !data.custodian) body.append(button('Accept original custody agreement',
          async () => show(await from(data,'accept',{proof:data.proof}))));
        return;
      }
      if (data.custodian && app==='accounting' && BigInt(data.available)>0n) {
        body.append(button('Request release or refund',() => propose(data)));
      }
      if (data.custodian && app==='property-management' && data.kind==='lease-deposit') {
        if (data.leaseLinked) body.append(button('Match posted property movement',() => attach(data)));
        else body.append(facts([['Signed lease reference','Custody agreement '+data.original]]),button('Link saved lease',() => linkLease(data)));
      }
      if (data.custodian && app==='records' && data.kind!=='lease-deposit') body.append(button('Record cleared deposit',() => record(data)));
      for (const order of data.orders) body.append(orderCard(data,order));
      for (const m of data.movements) {
        const card=node('article');
        card.append(node('h4',m.reference),facts([['Movement',movements[m.kind]],['Amount',money(m.amount,data.currency)],
          ['Posted on',m.day],['Status',m.active?'Cleared':'Reversed'],['Accounting revision',m.accountingRevision]]));
        if (m.original) card.append(button('Download original bank receipt',async () => saveOriginal(await from(data,'pdf',{movementId:m.id}))));
        body.append(card);
      }
    }

    void run(list);
  }
}
