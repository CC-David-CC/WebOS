const title = 'Insured cargo claims';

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

function savePdf(file) {
  const bytes = Uint8Array.from(atob(file.data.replace(/\s/g,'')),c => c.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes],{type:'application/pdf'})), a = node('a');
  a.href=url;
  a.download=file.name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
}

export function installCargoClaims(studio,context,signal,app) {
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
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Insured cargo claims closed.','AbortError');
      return context.files.request(operation,{resource:'legal-case-management',...fields});
    }

    const call=(op,fields={}) => request('cargo-'+op,fields);
    const from=(data,op,fields={}) => call(op,{claim:data.id,...fields});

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

    const coins = value => value == null ? null : BigInt(value).toLocaleString()+' CC';
    const all = () => button('All cargo claims',list);
    const back = data => button('Back to claim',() => show(data));
    const shownDate = value => new Date(value).toLocaleString();

    async function list() {
      const {businesses,claims}=await call('list');
      body.replaceChildren();
      if (app==='contracts' && businesses.length) body.append(button('Register insured cargo',() => source(businesses)));
      if (!claims.length) body.append(node('p','No cargo claims available.'));
      for (const item of claims) {
        const card=node('article');
        card.append(node('h3',item.title),node('p',item.cargo),
          button('Open cargo claim',async () => show(await from(item,'details'))));
        body.append(card);
      }
    }

    function source(businesses) {
      const original=saved('Open and save the dated cargo policy with its original PDF in Contracts.');
      const team=select(businesses);
      body.replaceChildren(all(),form('Review policy sources',[field('Insured organization',team)],async () => {
        const origin={...original,business:businesses[team.value].id};
        offer(origin,await call('options',origin));
      }));
    }

    function offer(origin,{policies,suppliers}) {
      body.replaceChildren(all(),node('h3','Publish the original cargo policy'));
      if (!policies.length || suppliers.length<2) {
        body.append(node('p','Save an active dated CC policy and PDF. Invite the carrier and insurer as suppliers.'));
        return;
      }
      const policy=select(policies,p=>p.title+' · '+p.name+' · '+coins(p.coverage));
      const carrier=select(suppliers), insurer=select(suppliers), handler=input(), cargo=input(), destination=input();
      const deductible=input('number','0'), claim=crypto.randomUUID();
      handler.maxLength=41;
      cargo.maxLength=120;
      destination.maxLength=120;
      body.append(form('Sign and offer cargo policy',[
        field('Policy PDF and coverage limit',policy),field('Carrier account',carrier),field('Insurer account',insurer),
        field('Appointed case handler WebOS ID',handler),field('Insured cargo',cargo),field('Agreed destination',destination),
        field('Deductible in CC',deductible),
      ],async () => {
        const p=policies[policy.value];
        show(await call('offer',{claim,...origin,terms:{
          policy:p.policy,document:p.document,pdf:p.digest,carrier:suppliers[carrier.value].id,insurer:suppliers[insurer.value].id,
          handler:handler.value.trim(),cargo:cargo.value.trim(),destination:destination.value.trim(),deductible:deductible.valueAsNumber,
        }}));
      }));
    }

    async function accept(data) {
      const {businesses}=await call('list');
      const choices=businesses.filter(b=>b.id!==data.business);
      body.replaceChildren(back(data),node('h3','Accept the original insured terms'),facts([
        ['Cargo',data.cargo],['Coverage limit',coins(data.coverage)],['Deductible',coins(data.deductible)],
      ]),button('Download original policy PDF',async () => savePdf(await from(data,'original',{original:'policy'}))));
      if (!choices.length) {
        body.append(node('p','Create your company in Account Management first.'));
        return;
      }
      const organization=select(choices);
      body.append(form('Sign for my organization',[field('Signing organization',organization)],async () => {
        show(await from(data,'accept',{business:choices[organization.value].id,digest:data.digest}));
      }));
    }

    async function loss(data) {
      const original=saved('Save the failed stop for this cargo reference and destination in Fleet first.');
      show(await from(data,'attach-loss',original));
    }

    function filing(data) {
      const amount=input('number','1'), note=input();
      note.maxLength=600;
      body.replaceChildren(back(data),node('h3','File the carrying loss'),
        facts([['Carrier’s original report',data.loss.note],['Policy deductible',coins(data.deductible)]]),
        form('Sign and file loss',[field('Cargo carrying loss in CC',amount),field('Loss and carrying value basis',note)],async () => {
          show(await from(data,'file',{amount:amount.valueAsNumber,note:note.value.trim()}));
        }));
    }

    async function evidence(data) {
      const original=saved('Save the original inspection PDF in the matching Legal Case Management matter.');
      const files=await from(data,'legal-options',original);
      body.replaceChildren(back(data),node('h3','Sign the independent inspection'));
      if (!files.length) {
        body.append(node('p','Save a matter described as Insured cargo '+data.reference+' and attach its original inspection PDF.'));
        return;
      }
      const pdf=select(files), report=input();
      report.maxLength=600;
      body.append(form('Sign and attach case evidence',[field('Original case evidence',pdf),field('Inspection finding',report)],async () => {
        const {office,matter,document,digest}=files[pdf.value];
        show(await from(data,'evidence-attach',{...original,proof:{office,matter,document,digest},report:report.value.trim()}));
      }));
    }

    function decide(data) {
      const amount=input('number','0'), reason=input();
      reason.maxLength=600;
      amount.max=String(data.filing.claimable);
      body.replaceChildren(back(data),node('h3','Sign the insurer’s decision'),facts([
        ['Original carrying loss',coins(data.filing.amount)],['Policy deductible',coins(data.deductible)],
        ['Maximum eligible after deductible and limit',coins(data.filing.claimable)],['Independent finding',data.evidence.finding],
      ]),button('Download original inspection PDF',async () => savePdf(await from(data,'original',{original:'evidence'}))),
        form('Sign coverage decision',[field('Approved recovery in CC',amount),field('Decision and exclusions',reason)],async () => {
          show(await from(data,'decide',{amount:amount.valueAsNumber,reason:reason.value.trim()}));
        }));
    }

    async function accounts(data) {
      const source=saved('Open and save the insured owner’s CC Accounting book.');
      const books=await from(data,'account-options',source);
      body.replaceChildren(back(data),node('h3','Connect the original Accounting book'));
      if (!books.length) {
        body.append(node('p','Save the owner’s Accounting book in CodiCoin.'));
        return;
      }
      const book=select(books), controls=node('div');
      body.append(field('Cargo Accounting book',book),controls);
      const roles=[
        ['asset','Original cargo asset',['otherCurrentAsset','otherAsset','inventory','fixedAsset']],
        ['loss','Cargo loss expense',['expense','otherExpense','cogs']],
        ['receivable','Insurer receivable',['ar','otherCurrentAsset','otherAsset']],
        ['recovery','Insurance recovery income',['income','otherIncome']],
        ['wallet','Owner CC wallet',['bank','otherCurrentAsset']],
      ];
      function setup() {
        const b=books[book.value];
        controls.replaceChildren();
        if (!b) return;
        const fields=roles.map(([key,label,types])=> {
          const rows=b.accounts.filter(r=>types.includes(r.type));
          return {key,label,rows,control:select(rows)};
        });
        controls.append(form('Link cargo accounts',fields.map(f=>field(f.label,f.control)),async () => {
          const mapping=Object.fromEntries(fields.map(f=>[f.key,f.rows[f.control.value].id]));
          show(await from(data,'link-accounts',{...source,book:b.id,mapping}));
        }));
      }
      book.onchange=setup;
      setup();
    }

    async function accountingAction(data,opcode,values) {
      const file=saved('Open the connected owner’s Accounting book.');
      if (file.project!==data.accounts.item) throw Error('Use the connected Accounting book.');
      const changed=await from(data,opcode,values);
      show(changed);
      await studio.refreshSavedProject(file.project,changed.accounts.current);
    }

    function receipt(data) {
      const ref=input();
      body.replaceChildren(back(data),node('h3','Apply the actual insurer recovery'),
        facts([['Approved balance still due',coins(data.decision.receivable)]]),
        form('Apply signed insurer payment',[field('Ledger transfer reference',ref)],() =>
          accountingAction(data,'collect',{reference:ref.value.trim()})));
    }

    function show(data) {
      const active=data.acceptance.carrier && data.acceptance.insurer;
      body.replaceChildren(all(),node('h3',data.title),facts([
        ['Cargo reference',data.reference],['Insured cargo',data.cargo],['Agreed destination',data.destination],['Insured organization',data.owner],
        ['Carrier',data.acceptance.carrier?.name||data.carrier],['Insurer',data.acceptance.insurer?.name||data.insurer],
        ['Appointed case handler',data.handler],['Effective dates',data.starts+' to '+data.ends],
        ['Coverage limit',coins(data.coverage)],['Deductible',coins(data.deductible)],['Policy revision',data.policyRevision],
        ['Policy signatures',active?'Owner, carrier and insurer signed':'Awaiting carrier or insurer acceptance'],
      ]),button('Download original policy PDF',async () => savePdf(await from(data,'original',{original:'policy'}))));
      if (app==='contracts' && ['carrier','insurer'].includes(data.role) && !data.acceptance[data.role])
        body.append(button('Review and accept cargo policy',() => accept(data)));
      if (app==='fleet' && data.role==='carrier' && active && !data.loss)
        body.append(button('Link signed Fleet loss',() => loss(data)));
      if (data.loss) body.append(node('h4','Original loss'),facts([
        ['Fleet departure',shownDate(data.loss.departure)],['Loss reported',shownDate(data.loss.at)],
        ['Carrier’s original report',data.loss.note],['Fleet revision',data.loss.fleet],
      ]));
      if (app==='legal-case-management' && data.role==='owner' && data.loss && !data.filing)
        body.append(button('File carrying loss',() => filing(data)));
      if (data.filing) body.append(facts([
        ['Original carrying loss',coins(data.filing.amount)],['Loss basis',data.filing.note],
        ['Maximum eligible after deductible and limit',coins(data.filing.claimable)],
      ]));
      if (app==='legal-case-management' && data.role==='handler' && data.filing && !data.evidence)
        body.append(button('Link original legal evidence',() => evidence(data)));
      if (data.evidence) {
        body.append(node('h4','Independent inspection'),facts([
          ['Case finding',data.evidence.finding],['Legal case revision',data.evidence.revision],
        ]));
        if (data.role!=='carrier') body.append(button('Download original inspection PDF',async () =>
          savePdf(await from(data,'original',{original:'evidence'}))));
      }
      if (app==='legal-case-management' && data.role==='insurer' && data.evidence && !data.decision)
        body.append(button('Decide claim recovery',() => decide(data)));
      if (data.decision) body.append(node('h4','Insurer decision and recovery'),facts([
        ['Insurer approved',coins(data.decision.amount)],['Decision and exclusions',data.decision.reason],
        ['Paid principal',coins(data.paid)],['Insurer receivable',coins(data.decision.receivable)],
        ['Retained loss after approval',coins(data.decision.retained)],['Loss still unrecovered in cash',coins(data.unrecovered)],
        ['Ledger recipient',data.paymentPurpose?'party:'+data.business:null],['Ledger payout purpose',data.paymentPurpose],
        ['Insurer sending fee',coins(data.sendingFee)],
      ]));
      for (const r of data.receipts) body.append(facts([
        ['Ledger transfer',r.reference],['Paid principal on receipt',coins(r.amount)],['Sender fee on receipt',coins(r.fee)],
        ['Accounting revision',r.journal],
      ]));
      if (app!=='accounting' || data.role!=='owner') return;
      if (data.filing && !data.accounts) body.append(button('Connect Accounting book',() => accounts(data)));
      if (data.accounts && data.filing && !data.journals.loss)
        body.append(button('Post cargo carrying loss',() => accountingAction(data,'post',{stage:'loss'})));
      if (data.journals.loss && data.decision?.amount>0 && !data.journals.decision)
        body.append(button('Post approved insurer receivable',() => accountingAction(data,'post',{stage:'decision'})));
      if (data.journals.decision && data.decision.receivable>0)
        body.append(button('Record insurer payment',() => receipt(data)));
    }

    void run(list);
  }
}
