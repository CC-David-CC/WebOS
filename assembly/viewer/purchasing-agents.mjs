const title = 'Purchasing advances';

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

function coins(amount) {
  return amount===null || amount===undefined ? null : BigInt(amount).toLocaleString()+' CC';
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

export function installPurchasingAgents(studio,context,signal,app) {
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
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Purchasing advances closed.','AbortError');
      return context.files.request(operation,{resource:'inventory',...fields});
    }

    const call=(op,fields={}) => request('agency-'+op,fields);
    const from=(data,op,fields={}) => call(op,{mission:data.id,...fields});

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

    const back=data => button('Back to authorization',() => show(data));

    function saved(message) {
      const file=studio.inspect();
      if (!file.project || !file.acceptedRevision || file.dirty) throw Error(message);
      return {project:file.project,revision:file.acceptedRevision};
    }

    const all = () => button('All purchasing advances',list);
    const stockLabel = item => [item.name,item.sku,item.location_name,item.unit].join(' · ');
    const stepNames = {advance:'Advance to agent',purchase:'Payment to supplier',return:'Return surplus'};

    async function stockrooms() {
      const projects=[];
      let after=null;
      do {
        const page=await request('project-list',{after});
        projects.push(...page.projects);
        after=page.next;
      } while (after);
      return projects;
    }

    async function list() {
      const {businesses,missions}=await call('list');
      body.replaceChildren();
      if (app==='contracts' && businesses.length)
        body.append(button('Create purchasing authorization',() => source(businesses)));
      if (!missions.length) body.append(node('p','No purchasing advances available.'));
      for (const row of missions) {
        const card=node('article');
        card.append(node('h3',row.title),node('p',row.market),button('Open authorization',async () => show(await from(row,'details'))));
        body.append(card);
      }
    }

    async function source(businesses) {
      const original=saved('Open and save the original pricing authorization in Contracts.');
      const books=await stockrooms(), team=select(businesses), book=select(books,row=>row.title);
      body.replaceChildren(all(),node('h3','Identify the principal and its receiving stockroom'));
      if (!books.length) {body.append(node('p','Save the principal’s receiving stockroom in Inventory.'));return;}
      body.append(form('Review authorization sources',[field('Principal organization',team),field('Principal stockroom',book)],async()=>{
        const picked=books[book.value], origin={...original,business:businesses[team.value].id,
          stockroom:picked.id,stockRevision:picked.acceptedRevision};
        offer(origin,await call('options',origin));
      }));
    }

    function offer(origin,{contracts,stock,agents,suppliers}) {
      body.replaceChildren(all(),node('h3','Sign the purchasing terms'));
      if (!contracts.length || !stock.length || !agents.length || !suppliers.length) {
        body.append(node('p','Save a regular CC agreement with its PDF, a receiving item, an appointed agent and an invited supplier.'));return;
      }
      const original=select(contracts,c=>c.title+' · '+coins(c.amount/100)), item=select(stock,stockLabel);
      const agent=select(agents), supplier=select(suppliers), market=input(), quantity=input('number','0.001','0.001');
      const cap=input('number','1'), fee=input('number'), commission=input('number'), mission=crypto.randomUUID();
      body.append(form('Sign and send authorization',[
        field('Agreement and advance',original),field('Authorized item and destination',item),
        field('Purchasing agent',agent),field('Remote supplier',supplier),field('Market',market),field('Authorized quantity',quantity),
        field('Purchase ceiling in CC',cap),field('Commission in CC',commission),field('Fee ceiling per delegated transfer',fee),
      ],async()=>{
        const c=contracts[original.value], p=stock[item.value];
        show(await call('offer',{mission,...origin,terms:{
          contract:c.contract,document:c.document,pdf:c.digest,product:p.product,location:p.location,
          agent:agents[agent.value].id,supplier:suppliers[supplier.value].id,market:market.value.trim(),quantity:quantity.valueAsNumber,
          purchaseCap:cap.valueAsNumber,commission:commission.valueAsNumber,feeCap:fee.valueAsNumber,
        }}));
      }));
    }

    async function accept(data) {
      const {businesses}=await call('list');
      const choices=businesses.filter(b=>b.id!==data.principalBusiness && b.id!==data.agentBusiness);
      const company=select(choices);
      body.replaceChildren(back(data),node('h3','Choose the organization for this agreement'));
      if (!choices.length) {body.append(node('p','Open your own organization in Account Management.'));return;}
      if (data.role==='agent') {
        body.append(form('Sign agent acceptance',[field('Agent organization',company)],async()=>{
          show(await from(data,'sign-agent',{business:choices[company.value].id,digest:data.digest}));
        }));
        return;
      }
      const books=await stockrooms(), book=select(books,row=>row.title);
      if (!books.length) {body.append(node('p','Save the supplying stockroom in Inventory.'));return;}
      body.append(form('Review local stock',[field('Supplying organization',company),field('Supplier stockroom',book)],async()=>{
        const selected=books[book.value];
        const original={business:choices[company.value].id,project:selected.id,revision:selected.acceptedRevision};
        const rows=await from(data,'supplier-options',original), item=select(rows,stockLabel);
        body.replaceChildren(back(data),node('h3','Confirm the authorized item and quantity'));
        if (!rows.length) {body.append(node('p','Use matching stock with enough of the authorized quantity.'));return;}
        body.append(form('Sign supply confirmation',[field('Supplying item and location',item)],async()=>{
          const picked=rows[item.value];
          show(await from(data,'sign-supplier',{...original,product:picked.product,location:picked.location,digest:data.digest}));
        }));
      }));
    }

    async function expense(data) {
      const original=saved('Save the supplier’s original receipt and authorization reference in the current Expenses project.');
      const rows=await from(data,'expense-options',original);
      body.replaceChildren(back(data),node('h3','Choose the saved supplier receipt'));
      if (!rows.length) {
        body.append(node('p','Use the named supplier, exact purchasing reference, original attachment and an amount within the authorized ceiling.'));
        return;
      }
      const receipt=select(rows,r=>r.vendor+' · '+coins(r.amount)+' · '+r.day);
      body.append(form('Sign and attach purchase proof',[field('Saved supplier receipt',receipt)],async()=>{
        show(await from(data,'attach-expense',{...original,expense:rows[receipt.value].expense}));
      }));
    }

    function record(data) {
      const p=data.nextPayment, receipt=input();
      body.replaceChildren(back(data),node('h3','Match the posted Ledger transfer'),
        form('Save verified Ledger receipt',[field('Ledger payment reference',receipt)],async()=>{
          show(await from(data,'record',{phase:p.stage,reference:receipt.value.trim()}));
        }));
    }

    function receive(data) {
      const qty=input('number','0.001','0.001'), note=node('textarea');
      note.required=true;
      note.maxLength=500;
      body.replaceChildren(back(data),node('h3','Receive the purchased goods'),facts([['Authorized quantity',data.quantity+' '+data.unit]]),
        form('Sign receipt and earn commission',[field('Observed quantity',qty),field('Receiving note',note)],async()=>{
          show(await from(data,'receive',{quantity:qty.valueAsNumber,note:note.value.trim()}));
        }));
    }

    async function setupLedger(data) {
      const original=saved('Open and save the principal’s original Accounting book.');
      const {books,kinds}=await from(data,'ledger-options',original), book=select(books);
      body.replaceChildren(back(data),node('h3','Select the principal’s original CC book'));
      if (!books.length) {body.append(node('p','Use an Accounting book in regular CC.'));return;}
      body.append(form('Choose advance accounts',[field('Accounting book',book)],()=>{
        const b=books[book.value];
        const fields=[['held','Cash held by agent'],['stock','Owned inventory'],['wallet','Regular CC wallet'],
          ['fee','Transfer fee expense'],['commission','Commission expense']].map(([key,caption])=>{
            const rows=b.accounts.filter(a=>kinds[key].includes(a.type));
            return {key,caption,rows,control:select(rows)};
        });
        body.replaceChildren(back(data),node('h3','Map cash, inventory, fees and commission'));
        if (fields.some(x=>!x.rows.length)) {body.append(node('p','Add the required accounts to the original book.'));return;}
        body.append(form('Save account mapping',fields.map(x=>field(x.caption,x.control)),async()=>{
          const mapping=Object.fromEntries(fields.map(x=>[x.key,x.rows[x.control.value].id]));
          show(await from(data,'bind',{...original,book:b.id,mapping}));
        }));
      }));
    }

    function show(data) {
      const principal=data.role==='principal', agent=data.role==='agent';
      body.replaceChildren(all(),node('h3',data.title),facts([
        ['Market',data.market],['Purchase reference',data.reference],['Principal',data.principal],
        ['Agent',data.agent],['Supplier',data.supplier],['Agent approval',data.agentSigned?'Signed':'Awaiting signature'],
        ['Supply confirmation',data.supplierSigned?'Signed':'Awaiting signature'],
        ['Authorized goods',data.quantity+' '+data.unit+' · '+data.product+' · '+data.sku],
        ['Purchase ceiling',coins(data.purchaseCap)],['Advance',coins(data.advance)],['Agreed commission',coins(data.commission)],
        ['Current cash held for principal',coins(data.cashHeld)],['Earned commission',coins(data.commissionEarned)],
        ['Transfer fees incurred',coins(data.feeTotal)],
        ['Goods position',data.receipt?'Received in principal’s stockroom':data.released?'Owned by principal · Released by supplier':null],
      ]));
      if (principal || agent) body.append(button('Download original authorization',async()=>download(await from(data,'pdf'),'application/pdf')));
      if (app==='contracts' && agent && !data.agentSigned)
        body.append(button('Review agent authorization',()=>accept(data)));
      if (app==='contracts' && data.role==='supplier' && !data.supplierSigned)
        body.append(button('Review supply authorization',()=>accept(data)));
      if (app==='expenses' && agent && data.payments.advance && !data.expense)
        body.append(button('Attach saved supplier receipt',()=>expense(data)));
      if (data.expense) body.append(node('h4','Signed supplier proof'),facts([
        ['Authorized purchase',coins(data.expense.amount)],['Expense revision',data.expense.revision],
      ]),button('Download original supplier receipt',async()=>download(await from(data,'expense-original'),'application/octet-stream')));
      if (app==='inventory' && data.role==='supplier' && data.payments.purchase && !data.released)
        body.append(button('Sign release of purchased goods',async()=>show(await from(data,'release'))));
      if (app==='inventory' && principal && data.released && !data.receipt)
        body.append(button('Receive purchased goods',()=>receive(data)));
      if (data.released) body.append(facts([['Supplier stock revision',data.released.stock],
        ['Principal stock revision',data.receipt?.stock],['Receiving note',data.receipt?.note]]));
      for (const [step,p] of Object.entries(data.payments)) {
        body.append(node('h4',stepNames[step]),facts([['Ledger receipt',p.reference],['Principal',coins(p.principal)],['Sending fee',coins(p.fee)]]));
      }
      if (data.nextPayment && (principal && app==='accounting' || agent && app==='expenses')) {
        const p=data.nextPayment;
        body.append(node('h4',stepNames[p.stage]),facts([
          ['Recipient organization reference',p.recipient],['Principal to send',coins(p.amount)],['Current sending fee',coins(p.fee)],
          ['Full wallet debit',coins(BigInt(p.amount)+BigInt(p.fee))],['Ledger payment purpose',p.purpose],
        ]),node('p','Send through Ledger using this purpose, then copy the posted reference.'),
          button('Record '+stepNames[p.stage].toLowerCase(),()=>record(data)));
      }
      if (app==='accounting' && principal) {
        if (!data.ledger) body.append(button('Set up advance accounts',()=>setupLedger(data)));
        if (data.ledger && data.payments.advance && !data.posted.advance)
          body.append(button('Post advance journal',async()=>show(await from(data,'post',{stage:'advance'}))));
        if (data.posted.advance && data.receipt && data.cashHeld===0 && !data.posted.settlement)
          body.append(button('Post final settlement',async()=>show(await from(data,'post',{stage:'settlement'}))));
        body.append(facts([['Advance journal revision',data.posted.advance],['Settlement journal revision',data.posted.settlement]]));
      }
    }

    void run(list);
  }
}
