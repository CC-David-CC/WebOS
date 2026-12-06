const title = 'Commercial loans';
const maximum = 90_071_992_547_409;

function node(tag,text) {
  const element=document.createElement(tag);
  if (text!==undefined) element.textContent=text;
  return element;
}

function field(caption,control) {
  const label=node('label',caption);
  label.className='staff-field';
  label.append(control);
  return label;
}

function input(type='text',min='0') {
  const control=node('input');
  control.type=type;
  control.required=true;
  if (type==='number') {
    control.min=min;
    control.max=String(maximum);
    control.step='1';
  }
  return control;
}

function pick(rows,caption=row=>row.name) {
  const control=node('select');
  control.required=true;
  control.add(new Option('Choose an option',''));
  for (const [index,row] of rows.entries()) control.add(new Option(caption(row),String(index)));
  if (rows.length===1) control.selectedIndex=1;
  return {control,get value(){return control.value==='' ? undefined : rows[Number(control.value)];}};
}

function facts(rows) {
  const list=node('dl');
  for (const [label,value] of rows) list.append(node('dt',label),node('dd',value));
  return list;
}

function cc(value) {
  return BigInt(value).toLocaleString()+' CC';
}

function savePdf(file) {
  const bytes=Uint8Array.from(atob(file.data.replace(/\s/g,'')),c=>c.charCodeAt(0));
  const url=URL.createObjectURL(new Blob([bytes],{type:'application/pdf'}));
  const link=node('a');
  link.href=url;
  link.download=file.name;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
}

export function installCommercialLoans(studio,context,signal,app) {
  if (signal.aborted || !context.valid()) return;
  const launch=node('button',title);
  launch.type='button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click',open,{signal});

  function open() {
    if (!context.valid() || signal.aborted || studio.element.querySelector('dialog[open]')) return;
    const dialog=node('dialog'), header=node('header'), top=node('div'), body=node('section');
    const close=node('button','Close'), notice=node('p');
    dialog.className='binary-studio-staff';
    dialog.setAttribute('aria-label',title);
    notice.setAttribute('role','status');
    close.type='button';
    const stop=()=>dialog.close();
    close.onclick=stop;
    top.append(node('h2',title),close);
    header.append(top,notice);
    dialog.append(header,body);
    studio.element.append(dialog);
    dialog.showModal();
    signal.addEventListener('abort',stop,{once:true});
    dialog.addEventListener('close',()=>{
      signal.removeEventListener('abort',stop);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    },{once:true});

    async function run(action) {
      if (body.inert || !dialog.open || !context.valid() || signal.aborted) return;
      body.inert=true;
      notice.textContent='';
      try { await action(); }
      catch(error) { if (dialog.open) notice.textContent=error.message; }
      finally { body.inert=false; }
    }

    function button(caption,action) {
      const control=node('button',caption);
      control.type='button';
      control.onclick=()=>void run(action);
      return control;
    }

    function form(caption,fields,action) {
      const container=node('form'), submit=node('button',caption);
      submit.type='submit';
      container.append(...fields,submit);
      container.onsubmit=event=>{event.preventDefault();void run(action);};
      return container;
    }

    function saved(message) {
      const file=studio.inspect();
      if (!file.project || !file.acceptedRevision || file.dirty) throw Error(message);
      return {project:file.project,revision:file.acceptedRevision};
    }

    function call(operation,fields={}) {
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Commercial loans closed.','AbortError');
      return context.files.request('commercial-loan-'+operation,{resource:'accounting',...fields});
    }

    const forLoan=(data,operation,fields={})=>call(operation,{loan:data.id,...fields});
    const all=()=>button('All commercial loans',list);

    function render(...content) {
      body.replaceChildren(...content);
      dialog.scrollTop=0;
    }

    async function list() {
      const {loans,businesses}=await call('list');
      render(node('h3',title));
      if (app==='contracts' && businesses.length) body.append(button('Offer a loan',()=>start(businesses)));
      for (const row of loans) {
        const card=node('article');
        card.append(node('h4',row.title),button('Open loan',async()=>show(await forLoan(row,'details'))));
        body.append(card);
      }
      if (!loans.length) body.append(node('p','No loans addressed to this account.'));
    }

    function start(businesses) {
      const organization=pick(businesses);
      render(all(),node('h3','Choose the lender'),
        form('Find original loan agreement',[field('Lender organization',organization.control)],async()=>{
          const source=saved('Open and save the Contracts project with the original dated regular CC agreement.');
          const team=organization.value.id;
          offer(team,source,await call('options',{team,...source}));
        }));
    }

    function offer(team,source,{originals,borrowers,bookkeepers}) {
      if (!originals.length) throw Error('The saved Contracts project needs a dated regular CC agreement with an original PDF.');
      if (!borrowers.length) throw Error('Connect the borrower as a customer in Account Management first.');
      const original=pick(originals,row=>row.title+' · '+row.name);
      const borrower=pick(borrowers,row=>row.name+' · '+row.username);
      const bookkeeper=pick(bookkeepers);
      const schedule=node('section'), summary=node('p'), rows=[];
      const add=button('Add installment',()=>addInstallment());
      function renumber() {
        for (const [index,row] of rows.entries()) {
          const number=index+1;
          row.item.replaceChildren(field('Due date '+number,row.day),field('Principal CC '+number,row.principal),
            field('Interest CC '+number,row.interest));
          if (rows.length>1) row.item.append(button('Remove installment '+number,()=>{
            rows.splice(index,1);
            row.item.remove();
            renumber();
          }));
        }
        add.disabled=rows.length===60;
      }

      function addInstallment() {
        const day=input('date'), principal=input('number','1'), interest=input('number'), item=node('fieldset');
        day.min=original.value?.starts??'';
        day.max=original.value?.maturity??'';
        interest.value='0';
        rows.push({day,principal,interest,item});
        schedule.append(item);
        renumber();
      }

      function selectOriginal() {
        const file=original.value;
        summary.textContent=file ? cc(file.principal)+' · '+file.starts+' to '+file.maturity : '';
        for (const row of rows) {
          row.day.min=file?.starts??'';
          row.day.max=file?.maturity??'';
        }
        if (file && rows.length===1) {
          rows[0].day.value=file.maturity;
          rows[0].principal.value=String(file.principal);
        }
      }

      addInstallment();
      original.control.onchange=selectOriginal;
      selectOriginal();
      render(all(),node('h3','Create the repayment schedule'),
        form('Sign and send loan offer',[field('Original dated agreement',original.control),summary,
          field('Borrower organization',borrower.control),field('Lender bookkeeper',bookkeeper.control),
          schedule,add,node('p','Partial payments apply to the installment’s interest before principal.')],async()=>{
          const selected=original.value;
          const data=await call('offer',{loan:crypto.randomUUID(),team,...source,terms:{
            borrower:borrower.value.id,borrowerSigner:borrower.value.signer,bookkeeper:bookkeeper.value.id,
            agreement:selected.agreement,document:selected.document,digest:selected.digest,
            schedule:rows.map(row=>({dueOn:row.day.value,principal:row.principal.valueAsNumber,interest:row.interest.valueAsNumber})),
          }});
          show(data);
          notice.textContent='Signed loan offer sent.';
        }));
    }

    function show(data) {
      const accepted=Boolean(data.accepted);
      const lender=data.roles.includes('lender-manager'), borrower=data.roles.includes('borrower-manager');
      const schedule=node('section');
      render(all(),node('h3',data.title),facts([
        ['Lender',data.lender.name],['Borrower',data.borrower.name],['Agreement',data.original],
        ['Effective date',data.starts],['Maturity date',data.maturity],
        ['Agreed principal',cc(data.principal)],['Advanced principal',cc(data.advanced)],
        ['Repaid principal',cc(data.repaidPrincipal)],['Paid interest',cc(data.paidInterest)],['Outstanding principal',cc(data.outstanding)],
        ['Status',accepted ? 'Signed by lender and borrower' : 'Awaiting borrower signature'],
      ]),button('Download original loan agreement',async()=>savePdf(await forLoan(data,'pdf'))));
      if (app==='contracts' && borrower && !accepted) {
        const bookkeeper=pick(data.bookkeepers);
        body.append(form('Accept and sign loan agreement',[field('Borrower bookkeeper',bookkeeper.control)],async()=>{
          show(await forLoan(data,'accept',{proof:data.proof,bookkeeper:bookkeeper.value.id}));
          notice.textContent='Both signatures recorded.';
        }));
      }
      body.append(node('h3','Repayment schedule'),schedule);
      for (const row of data.schedule) {
        const card=node('article'), principal=BigInt(row.principal)-BigInt(row.paidPrincipal);
        const interest=BigInt(row.interest)-BigInt(row.paidInterest);
        card.append(node('h4','Installment '+row.position+' · '+row.dueOn),facts([
          ['Agreed principal',cc(row.principal)],['Agreed interest',cc(row.interest)],
          ['Principal remaining',cc(principal)],['Interest remaining',cc(interest)],
        ]));
        if (app==='invoicing' && accepted && borrower && data.advanced!=='0' && principal+interest>0n) {
          card.append(button('Match installment '+row.position+' receipt',()=>match(data,row)));
        }
        schedule.append(card);
      }
      if (app==='invoicing' && accepted && lender && data.advanced==='0') {
        body.append(button('Match advance receipt',()=>match(data)));
      }
      if (app==='accounting' && accepted) {
        for (const side of ['lender','borrower']) {
          if (data.roles.includes(side+'-manager') && !data.bindings[side]) {
            body.append(button('Connect '+side+' Accounting book',()=>link(data,side)));
          }
        }
      }
      if (!data.payments.length) return;
      body.append(node('h3','Posted Ledger receipts'));
      for (const payment of data.payments) {
        const card=node('article');
        card.append(node('h4',payment.installment===null ? 'Advance · '+payment.date : 'Installment '+payment.installment+' payment · '+payment.date),
          facts([['Principal',cc(payment.principal)],['Interest',cc(payment.interest)],['Sending fee',cc(payment.fee)],
            ['Ledger reference',payment.reference]]));
        if (app==='accounting') showPosting(data,payment,card);
        body.append(card);
      }
    }

    function showPosting(data,payment,card) {
      for (const side of ['lender','borrower']) {
        if (!data.bindings[side]) continue;
        if (payment.journals[side]) {
          card.append(node('p','Posted to '+side+' Accounting book · '+payment.journals[side]));
        } else if (data.roles.includes(side+'-books')) {
          card.append(button('Post to '+side+' book',async()=>{
            show(await forLoan(data,'post',{side,reference:payment.reference}));
            notice.textContent='Signed receipt posted to the Accounting book.';
          }));
        }
      }
    }

    function match(data,installment=null) {
      const reference=input(), purpose=input(), payee=input();
      const recipient=installment ? data.lender : data.borrower;
      purpose.value=installment ? installment.purpose : data.advancePurpose;
      payee.value=recipient.id;
      purpose.readOnly=payee.readOnly=true;
      for (const control of [purpose,payee]) control.onclick=()=>control.select();
      const due=installment
        ? BigInt(installment.principal)+BigInt(installment.interest)-BigInt(installment.paidPrincipal)-BigInt(installment.paidInterest)
        : BigInt(data.principal);
      render(button('Back to loan',()=>show(data)),node('h3',installment ? 'Match installment '+installment.position : 'Match advance'),
        node('p','Pay '+recipient.name+' from your organization’s regular wallet in Ledger using this purpose. Review the sending fee there.'),
        facts([[installment ? 'Up to the amount still due' : 'Advance to send',cc(due)]]),
        form('Match posted Ledger receipt',[field('Recipient organization reference',payee),
          field('Shared payment purpose',purpose),field('Posted Ledger transfer reference',reference)],async()=>{
          show(await forLoan(data,'attach',{installment:installment?.position??null,reference:reference.value.trim()}));
          notice.textContent='Posted Ledger receipt matched.';
        }));
    }

    async function link(data,side) {
      const source=saved('Open and save the original XCC Accounting project for this organization.');
      const choices=await forLoan(data,'books',{side,...source});
      if (!choices.length) throw Error('Open the original Accounting project with an XCC book.');
      const book=pick(choices), group=node('div');
      const names={wallet:'Regular CC wallet account',principal:'Loan principal account',interest:'Interest account',fee:'Sending fee account'};
      let accounts={};
      function showAccounts() {
        const rows=book.value?.accounts??[];
        accounts=Object.fromEntries(Object.keys(names).map(purpose=>[purpose,pick(rows.filter(a=>a.purpose===purpose))]));
        group.replaceChildren(...Object.entries(accounts).map(([purpose,choice])=>field(names[purpose],choice.control)));
      }
      book.control.onchange=showAccounts;
      showAccounts();
      render(button('Back to loan',()=>show(data)),node('h3','Connect '+side+' Accounting book'),
        form('Save loan account mapping',[field('XCC Accounting book',book.control),group],async()=>{
          const mapping=Object.fromEntries(Object.entries(accounts).map(([purpose,choice])=>[purpose,choice.value.id]));
          show(await forLoan(data,'bind',{side,...source,book:book.value.id,mapping}));
          notice.textContent='Loan account mapping saved.';
        }));
    }

    void run(list);
  }
}
