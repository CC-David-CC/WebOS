const title = 'Restricted grants';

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

export function installRestrictedGrants(studio,context,signal,app) {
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
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Restricted grants closed.','AbortError');
      return context.files.request(operation,{resource:'accounting',...fields});
    }

    const call=(op,fields={}) => request('restricted-'+op,fields);
    const from=(data,op,fields={}) => call(op,{award:data.id,...fields});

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

    const coins = value => value == null ? null : BigInt(value).toLocaleString()+' CC';
    const all = () => button('All grants',list);
    const choices = control => control.rows[Number(control.input.value)];

    function pick(rows,label) {
      return {rows,input:select(rows,label)};
    }

    async function list() {
      const {awards,businesses} = await call('list');
      showBody(node('h3',title));
      if (app==='contracts' && businesses.length) {
        body.append(button('Issue a grant award',() => chooseFunder(businesses)));
      }
      for (const row of awards) {
        const card=node('article');
        card.append(node('h4',row.title),button('Open grant',async () => show(await from(row,'details'))));
        body.append(card);
      }
      if (!awards.length) body.append(node('p','No grants addressed to this account.'));
    }

    function chooseFunder(businesses) {
      const source=saved('Open the saved Contracts project with the original award PDF.');
      const team=pick(businesses);
      showBody(all(),node('h3','Issue a grant award'),
        form('Find original award',[field('Funding organization',team.input)],async () => {
          const id=choices(team).id;
          await offer(id,source,await call('options',{team:id,...source}));
        }));
    }

    function offer(team,source,{agreements,recipients}) {
      const agreement=pick(agreements,row => row.title+' · '+row.name), recipient=pick(recipients);
      const lead=input(), categories=node('fieldset'), rows=[];
      categories.append(node('legend','Eligible expense categories'));
      function addCategory() {
        const category=input(), cap=input('number','1');
        category.maxLength=100;
        cap.max='90071992547409';
        rows.push({category,cap});
        categories.append(field('Expense category',category),field('Ceiling in regular CC',cap));
        add.disabled=rows.length>=25;
      }
      const add=button('Add eligible category',addCategory);
      addCategory();
      showBody(all(),node('h3','Specify eligible uses'),
        form('Sign and issue award',[
          field('Original award PDF',agreement.input),field('Award recipient',recipient.input),
          field('Program lead account reference',lead),categories,add,
        ],async () => {
          const original=choices(agreement);
          const uses=Object.fromEntries(rows.map(r => [r.category.value.trim(),Number(r.cap.value)]));
          if (Object.keys(uses).length!==rows.length) throw Error('Enter each eligible expense category once.');
          const data=await call('offer',{award:crypto.randomUUID(),team,...source,terms:{
            agreement:original.agreement,document:original.document,pdf:original.digest,
            recipient:choices(recipient).id,lead:lead.value.trim(),categories:uses,
          }});
          show(data);
          notice.textContent='Award issued.';
        }));
    }

    async function accept(data) {
      const {businesses}=await call('list');
      const team=pick(businesses);
      body.append(form('Sign and accept original award',[field('Recipient organization',team.input)],
        async () => show(await from(data,'accept',{team:choices(team).id,digest:data.digest}))));
    }

    async function submit(data) {
      const source=saved('Open and save the Expenses project containing the supplier receipt and grant reference.');
      const {expenses,vendors}=await from(data,'expense-options',source);
      const expense=pick(expenses,row => row.category+' · '+row.merchant+' · '+coins(row.amount));
      const vendor=pick(vendors);
      showBody(button('Back to grant',() => show(data)),node('h3','Submit original expense'),
        form('Sign and submit expense',[field('Saved expense receipt',expense.input),field('Supplier organization',vendor.input)],async () => {
          const updated=await from(data,'submit',{expenseId:crypto.randomUUID(),...source,entry:choices(expense).entry,vendor:choices(vendor).id});
          show(updated);
          notice.textContent='Expense submitted.';
        }));
    }

    function decision(data,expense) {
      const state=pick([{id:true,name:'Approve as eligible'},{id:false,name:'Reject'}]);
      const note=input();
      note.maxLength=500;
      showBody(button('Back to grant',() => show(data)),node('h3','Review '+expense.category),
        facts([['Supplier',expense.merchant],['Requested principal',coins(expense.amount)],
          ['Category ceiling',coins(data.categories[expense.category])],['Original receipt SHA-256',expense.receipt]]),
        button('Download original expense receipt',async () => saveOriginal(await from(data,'original',{expenseId:expense.id}))),
        form('Sign expense decision',[field('Decision',state.input),field('Reason',note)],async () => {
          show(await from(data,'decide',{expenseId:expense.id,approve:choices(state).id,note:note.value.trim()}));
          notice.textContent='Expense decision saved.';
        }));
    }

    async function link(data) {
      const source=saved('Open the recipient organization’s saved XCC Accounting project.');
      const books=await from(data,'account-options',source);
      if (!books.length) throw Error('Open a saved Accounting book using XCC.');
      const book=pick(books);
      const coding=[
        ['wallet','Regular CC wallet',['bank']],
        ['restricted','Unspent restricted award',['otherCurrentLiability','longTermLiability']],
        ['program','Program expense',['expense','otherExpense','cogs']],
        ['income','Earned grant revenue',['income','otherIncome']],
        ['fees','Ordinary sending fees',['expense','otherExpense']],
      ];
      const accountFields=node('div');
      let accounts;
      function showAccounts() {
        const selected=book.input.value==='' ? [] : choices(book).accounts;
        accounts=coding.map(([key,name,types]) => [key,name,pick(selected.filter(a => types.includes(a.type)))]);
        accountFields.replaceChildren(...accounts.map(([,name,a]) => field(name,a.input)));
      }
      showAccounts();
      book.input.onchange=showAccounts;
      showBody(button('Back to grant',() => show(data)),node('h3','Link grant accounts'),
        form('Sign and link Accounting book',[field('Native Accounting book',book.input),accountFields],async () => {
          const mapping=Object.fromEntries(accounts.map(([key,,a]) => [key,choices(a).id]));
          show(await from(data,'bind',{...source,book:choices(book).id,mapping}));
        }));
    }

    function posting(data,expense) {
      const ref=input();
      return form(expense ? 'Post eligible expense transfer' : 'Post award transfer',[
        field('Posted Ledger reference',ref),
      ],async () => {
        show(await from(data,'post',{expenseId:expense?.id??null,reference:ref.value.trim()}));
        notice.textContent='Signed Ledger transfer posted in Accounting. Reopen the saved book to see the journal.';
      });
    }

    function expenseCard(data,e) {
      const card=node('article');
      card.append(node('h4',e.category),facts([['Supplier',e.merchant],['Expense principal',coins(e.amount)],
        ['Decision',e.approved==null ? 'Awaiting review' : e.approved ? 'Approved' : 'Rejected'],
        ['Reason',e.note],['Payment purpose',e.approved ? e.purpose : null],['Posted Ledger reference',e.paid],
        ['Ordinary sending fee',coins(e.fee)],['Original expense revision',e.revision]]),
        button('Download original expense receipt',async () => saveOriginal(await from(data,'original',{expenseId:e.id}))));
      if (app==='expenses' && data.role==='recipient' && e.approved==null) card.append(button('Review expense',() => decision(data,e)));
      if (app==='accounting' && data.role==='recipient' && data.bookLinked && e.approved && !e.paid) card.append(posting(data,e));
      return card;
    }

    async function publish(data) {
      await from(data,'publish',{requestId:crypto.randomUUID()});
      show(await from(data,'details'));
      notice.textContent='Report delivered to the original funder in Records.';
    }

    function show(data) {
      showBody(all(),node('h3',data.title),
        facts([['Funding organization',data.funder],['Recipient organization',data.recipient],
          ['Signed award',coins(data.amount)],['Grant term',data.starts+' to '+data.ends],
          ['Acceptance',data.accepted?'Signed':'Awaiting recipient'],
          ['Award payment purpose',data.accepted?data.awardPurpose:null],['Received regular CC',coins(data.funding?.amount)],
          ['Funder sending fee',coins(data.funding?.payerFee)],['Paid eligible expenses',coins(data.spent)],
          ['Approved, awaiting payment',coins(data.reserved)],['Ordinary recipient sending fees',coins(data.fees)],
          ['Unspent restricted award',coins(data.remaining)]]),
        node('h4','Eligible uses'),
        facts(Object.entries(data.categories).map(([name,amount]) => [name,coins(amount)])),
        button('Download original grant award PDF',async () => saveOriginal(await from(data,'original',{expenseId:null}))));
      if (app==='contracts' && data.role==='recipient' && !data.accepted) {
        body.append(button('Accept grant award',() => accept(data)));
      }
      if (app==='expenses' && data.role==='lead' && data.accepted) {
        body.append(facts([['Grant reference for expense notes',data.id]]),
          button('Submit an expense',() => submit(data)));
      }
      if (app==='accounting' && data.role==='recipient' && data.accepted) {
        if (!data.bookLinked) body.append(button('Link grant accounts',() => link(data)));
        else if (!data.funding) body.append(posting(data,null));
      }
      for (const expense of data.expenses) body.append(expenseCard(data,expense));
      if (app==='records') {
        if (data.role==='recipient' && data.funding) body.append(button('Sign and send grant report',() => publish(data)));
        for (const report of data.reports) {
          const card=node('article');
          card.append(node('h4',report.label),facts([['Report SHA-256',report.files[0].sha256],
            ['Delivery',report.acceptedAt?'Accepted in Records':'Open Document exchange to accept']]));
          body.append(card);
        }
      }
    }

    void run(list);
  }
}
