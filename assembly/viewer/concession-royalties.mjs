const title = 'Concession royalties';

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

export function installConcessionRoyalties(studio,context,signal,app) {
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
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Concession royalties closed.','AbortError');
      return context.files.request(operation,{resource:'invoicing',...fields});
    }

    const call=(op,fields={}) => request('royalty-'+op,fields);
    const from=(data,op,fields={}) => call(op,{grant:data.id,...fields});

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

    const all = () => button('All concessions',list);
    const back = data => button('Back to concession',() => show(data));
    const amount = value => value === null || value === undefined ? null : new Intl.NumberFormat().format(BigInt(value))+' CC';
    const measured = (value,data) => new Intl.NumberFormat(undefined,{maximumFractionDigits:3}).format(value)+' '+data.unit;

    async function list() {
      const {businesses,grants} = await call('list');
      body.replaceChildren();
      if (app==='contracts' && businesses.length) body.append(button('Create royalty concession',() => source(businesses)));
      if (!grants.length) body.append(node('p','No concessions available.'));
      for (const row of grants) {
        const card=node('article');
        card.append(node('h3',row.title),node('p',row.site),
          button('Open concession',async () => show(await from(row,'details'))));
        body.append(card);
      }
    }

    function source(businesses) {
      const original=saved('Open and save the dated concession with its original PDF in Contracts.');
      const team=select(businesses);
      body.replaceChildren(all(),form('Review concession sources',[field('Granting organization',team)],async () => {
        const origin={...original,business:businesses[team.value].id};
        offer(origin,await call('grant-options',origin));
      }));
    }

    function offer(origin,{contracts,operators,reviewers}) {
      body.replaceChildren(all(),node('h3','Sign the concession terms'));
      if (!contracts.length || !operators.length || !reviewers.length) {
        body.append(node('p','Save an active dated CC agreement with its signed PDF. Invite the operator as a customer and appoint a reviewer.'));
        return;
      }
      const original=select(contracts,c=>c.title+' · '+c.name+' · '+amount(c.rate)+' per measured unit');
      const operator=select(operators), reviewer=select(reviewers), site=input(), unit=input();
      site.maxLength=120;
      unit.maxLength=24;
      const grant=crypto.randomUUID();
      body.append(form('Sign and offer concession',[
        field('Agreement and rate',original),field('Operator account',operator),field('Independent reviewer',reviewer),
        field('Concession site',site),field('Measured unit',unit),
      ],async () => {
        const c=contracts[original.value];
        show(await call('offer',{grant,...origin,terms:{
          operator:operators[operator.value].id,reviewer:reviewers[reviewer.value].id,site:site.value.trim(),unit:unit.value.trim(),
          contract:c.contract,document:c.document,pdf:c.digest,
        }}));
      }));
    }

    async function accept(data) {
      const {businesses}=await call('list');
      const choices=businesses.filter(b=>b.id!==data.townBusiness);
      body.replaceChildren(back(data),node('h3','Accept the original concession'),
        facts([['Signed rate',amount(data.rate)+' per '+data.unit],['Agreement dates',data.starts+' to '+data.ends]]));
      if (!choices.length) {
        body.append(node('p','Create your operating organization in Account Management first.'));
        return;
      }
      const company=select(choices);
      body.append(button('Download original concession PDF',async () => savePdf(await from(data,'original',{report:null}))),
        form('Sign as operator',[field('Operating organization',company)],async () => {
          show(await from(data,'accept',{business:choices[company.value].id,digest:data.digest}));
        }));
    }

    async function submit(data) {
      const source=saved('Open and save the activity evidence in its original Records project.');
      const originals=await from(data,'sources',source);
      body.replaceChildren(back(data),node('h3','Submit monthly activity'));
      if (!originals.length) {
        body.append(node('p','Attach the original measured-activity PDF in Records and save the project.'));
        return;
      }
      const report=crypto.randomUUID(), period=input('month'), units=input('number','0.001','0.001'), file=select(originals);
      period.min=data.starts.slice(0,7);
      period.max=data.ends.slice(0,7);
      body.append(form('Sign and submit activity',[
        field('Measured month',period),field('Measured quantity in '+data.unit,units),field('Original activity PDF',file),
      ],async () => show(await from(data,'submit',{...source,report,period:period.value,quantity:units.value,file:originals[file.value].key}))));
    }

    function review(data,row,decision) {
      const units=input('number','0.001','0.001'), note=input();
      note.maxLength=600;
      const approved=decision==='accepted';
      const fields=approved?[field('Independently checked quantity in '+data.unit,units)]:[];
      fields.push(field(approved?'Review note':'Reason for return',note));
      body.replaceChildren(back(data),node('h3',approved?'Approve measured activity':'Return report for correction'),
        facts([['Measured month',row.period],['Reported quantity',measured(row.units,data)],['Proposed royalty',amount(row.amount)]]),
        button('Download original activity PDF',async () => savePdf(await from(data,'original',{report:row.id}))),
        form(approved?'Sign approved activity':'Sign returned report',fields,async () => {
          show(await from(data,'review',{report:row.id,decision,quantity:approved?units.value:null,note:note.value.trim()}));
        }));
    }

    async function draft(data,row) {
      const source=saved('Open the town’s saved Invoicing book connected to its CC Accounting book.');
      const changed=await from(data,'draft',{report:row.id,...source});
      show(changed);
      await studio.refreshSavedProject(source.project,changed.reports.find(r=>r.id===row.id).bill.current);
    }

    function collect(data,row) {
      const ref=input();
      body.replaceChildren(back(data),node('h3','Apply a signed Ledger payment'),
        facts([['Invoice',row.bill.number],['Open balance',amount(row.bill.balance)]]),
        form('Apply royalty payment',[field('Ledger transfer reference',ref)],async () => {
          const fresh=await from(data,'collect',{report:row.id,reference:ref.value.trim()});
          show(fresh);
          const changed=fresh.reports.find(r=>r.id===row.id).bill, file=studio.inspect();
          if (!file.dirty && file.project===changed.book)
            await studio.refreshSavedProject(changed.book,changed.current);
        }));
    }

    function show(data) {
      body.replaceChildren(all(),node('h3',data.title),facts([
        ['Concession site',data.site],['Granting organization',data.town],['Operator',data.operator],['Independent reviewer',data.reviewer],
        ['Effective dates',data.starts+' to '+data.ends],['Signed rate',amount(data.rate)+' per '+data.unit],
        ['Agreement revision',data.agreement],['Operator acceptance',data.signedAt?'Signed':'Awaiting signature'],
        ['Total unpaid royalties',amount(data.unpaid)],
      ]),button('Download original concession PDF',async () => savePdf(await from(data,'original',{report:null}))));
      if (app==='contracts' && data.role==='operator' && !data.signedAt)
        body.append(button('Review and accept concession',() => accept(data)));
      if (app==='records' && data.role==='operator' && data.signedAt)
        body.append(button('Submit monthly activity',() => submit(data)));
      for (const row of data.reports) {
        const card=node('article'), bill=row.bill;
        card.append(node('h4',row.period+' activity'),facts([
          ['Activity period',row.start+' to '+row.end],['Measured quantity',measured(row.units,data)],
          ['Original Records revision',row.original],['Review decision',row.decision==='accepted'?'Approved':row.decision==='returned'?'Returned':'Awaiting review'],
          ['Review note',row.reviewNote],['Calculated royalty',amount(row.amount)],
          ['Invoice',bill?.number],['Status',bill&&(bill.void?'Void':!bill.issued?'Draft':bill.balance>0?'Issued':'Paid')],
          ['Paid principal',bill?.issued&&!bill.void?amount(bill.paid):null],
          ['Open balance',bill?.issued&&!bill.void?amount(bill.balance):null],
          ['Ledger recipient',bill?.fee!=null?'party:'+data.townBusiness:null],
          ['Ledger payment purpose',bill?.fee!=null?bill.purpose:null],
          ['Current sender fee',amount(bill?.fee)],
        ]),button('Download original activity PDF',async () => savePdf(await from(data,'original',{report:row.id}))));
        if (app==='records' && data.role==='reviewer' && !row.decision)
          card.append(button('Review measurements',() => review(data,row,'accepted')),
            button('Return for correction',() => review(data,row,'returned')));
        if (app==='invoicing' && data.role==='town' && row.decision==='accepted' && !bill)
          card.append(button('Create royalty invoice draft',() => draft(data,row)));
        if (app==='invoicing' && data.role==='town' && bill?.issued && !bill.void && bill.balance>0)
          card.append(button('Record Ledger payment',() => collect(data,row)));
        for (const receipt of bill?.receipts || []) card.append(facts([
          ['Ledger receipt',receipt.reference],['Collected principal',amount(receipt.principal)],
          ['Sender fee on receipt',amount(receipt.fee)],['Accounting journal',receipt.journal],
        ]));
        body.append(card);
      }
    }

    void run(list);
  }
}
