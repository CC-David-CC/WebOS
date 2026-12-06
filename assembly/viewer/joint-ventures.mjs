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

export function installJointVentures(studio,context,signal,app) {
  installOwnership(studio,context,signal,app,false);
  installOwnership(studio,context,signal,app,true);
}

function installOwnership(studio,context,signal,app,company) {
  if (!context.valid() || signal.aborted) return;
  const title=company?'Company capital':'Joint ventures';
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

    function request(operation,fields,resource = 'cap-table') {
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException(title+' closed.','AbortError');
      return context.files.request(operation,{resource,...fields});
    }

    const call=(op,fields={}) => request('joint-'+op,fields);
    const from=(data,op,fields={}) => call(op,{venture:data.id,...fields});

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
    const all = () => button(company?'All company capital records':'All ventures',list);
    const back = data => button(company?'Back to capital record':'Back to venture',() => show(data));
    const selectAccounts = (rows,types,exclude = null) => select(rows.filter(r => types.includes(r.type) && r.id!==exclude));

    async function list() {
      const {businesses,ventures}=await call('list');
      const records=ventures.filter(row=>Boolean(row.companyCapital)===company);
      body.replaceChildren();
      if (app==='cap-table' && businesses.length)
        body.append(button(company?'Register a share issue':'Register a joint venture',() => source(businesses)));
      if (!records.length) body.append(node('p',company?'No company capital records available.':'No joint ventures available.'));
      for (const item of records) {
        const card=node('article');
        card.append(node('h3',item.title),node('p',item.business),
          button(company?'Open capital record':'Open venture',async () => show(await from(item,'details'))));
        body.append(card);
      }
    }

    async function source(businesses) {
      const file=saved('Open and save the original Cap Table with the issued share certificates.');
      const team=select(businesses), projects=[];
      let after=null;
      do {
        const result=await request('project-list',{after},'contracts');
        projects.push(...result.projects);
        after=result.next;
      } while (after);
      body.replaceChildren(all(),node('h3',company?'Choose the company’s original records':'Choose the venture’s original records'));
      if (!projects.length) {
        body.append(node('p',company?'Save the original subscription terms and attached PDF in Contracts.':'Save the active charter and its attached PDF in Contracts.'));
        return;
      }
      const contract=select(projects,r=>r.title);
      body.append(form(company?'Choose company issuer':'Choose venture issuer',[
        field(company?'Company organization':'Venture organization',team),field(company?'Saved subscription project':'Saved charter project',contract),
      ],async () => {
        const {id:business}=businesses[team.value], original=projects[contract.value];
        const {issuers}=await request('issuer-options',{business,item:file.project,revision:file.revision});
        const choices=issuers.filter(issuer=>issuer.currency==='XCC');
        body.replaceChildren(all(),node('h3','Choose the connected CC issuer'));
        if (!choices.length) {
          body.append(node('p','Set the issuer’s currency to CodiCoin and connect its Accounting book in Issuer access.'));
          return;
        }
        const issuer=select(choices,r=>r.name||r.id);
        body.append(form(company?'Review share issue and subscriptions':'Review charter and subscriptions',[
          field(company?'Company issuer':'Venture issuer',issuer)],async () => {
          const origin={business,capItem:file.project,capRevision:file.revision,contractItem:original.id,
            contractRevision:original.acceptedRevision,issuer:choices[issuer.value].id};
          const options=await call('options',origin);
          const history=company ? await request('company-capital-history',{business,capItem:origin.capItem,
            capRevision:origin.capRevision,issuer:origin.issuer}) : [];
          offer(origin,options,history);
        }));
      }));
    }

    function offer(origin,{contracts,subscriptions,owners,accounts,equity},history) {
      body.replaceChildren(all(),node('h3',company?'Address the original share subscriptions':'Publish the signed charter and ownership terms'));
      if (!contracts.length || (company ? subscriptions.length<2 || !history.length : owners.length<2 || subscriptions.length!==owners.length)) {
        body.append(node('p',company?'Save the original subscription PDF and the Cap Table editions before and after issuing common shares.'
          :'Save an active charter PDF and one original issued share certificate for each named co-owner.'));
        return;
      }
      const charter=select(contracts,c=>c.title+' · '+c.name);
      const threshold=input('number','1');
      threshold.max='100';
      threshold.value='100';
      const distribution=selectAccounts(accounts,['equity'],equity);
      const expense=selectAccounts(accounts,['expense','otherExpense']);
      const previous=select(history,r=>'Edition '+r.edition+' · '+BigInt(r.shares).toLocaleString()+' issued shares');
      const fields=[field(company?'Original subscription PDF':'Original charter PDF',charter),field('Required approval percent',threshold),
        field(company?'Company dividend equity account':'Venture distributions equity account',distribution),
        field(company?'Company sending fee account':'Venture sending fee account',expense)];
      if (company) fields.unshift(field('Cap Table before issuance',previous));
      const rows=subscriptions.map(subscription=>{
        const holder=company?input():select(owners), votes=input('number','1');
        if (company) {
          holder.pattern='[a-z][a-z0-9]{2,27}';
          holder.autocapitalize='none';
          holder.maxLength=28;
        }
        votes.value='1';
        votes.max='1000000';
        fields.push(node('h4',subscription.name),facts([
          ['Original certificate',subscription.certificate],['Shares',subscription.shares],['Capital contribution',coins(subscription.principal)],
        ]),field((company?'WebOS username for ':'Co-owner for ')+subscription.name,holder),field('Votes for '+subscription.name,votes));
        return {subscription,holder,votes};
      });
      if (distribution.options.length<2 || expense.options.length<2) {
        body.append(node('p','Add a distribution equity account and an expense account for Ledger sending fees in Accounting.'));
        return;
      }
      const venture=crypto.randomUUID();
      body.append(form(company?'Send subscriptions for signatures':'Publish charter for signatures',fields,async () => {
        const c=contracts[charter.value];
        show(await call('offer',{...origin,venture,terms:{
          ...(company?{companyBefore:history[previous.value].revision}:{}),
          contract:c.contract,document:c.document,pdf:c.digest,approvalPercent:threshold.valueAsNumber,
          distributionAccount:accounts.filter(r=>r.type==='equity'&&r.id!==equity)[distribution.value].id,
          expenseAccount:accounts.filter(r=>['expense','otherExpense'].includes(r.type))[expense.value].id,
          owners:rows.map(({subscription,holder,votes})=>({certificate:subscription.certificate,
            ...(company?{username:holder.value}:{person:owners[holder.value].id}),
            votes:votes.valueAsNumber})),
        }}));
      }));
    }

    function resolution(data) {
      const name=input(), amount=input('number','1'), distribution=crypto.randomUUID();
      name.maxLength=120;
      body.replaceChildren(back(data),node('h3',company?'Propose a dividend':'Propose a distribution'),
        form(company?'Submit for shareholder votes':'Submit for co-owner votes',[
          field('Resolution title',name),field('Total principal in CC',amount)],async () => {
          show(await from(data,'resolution',{distribution,title:name.value.trim(),amount:amount.valueAsNumber}));
        }));
    }

    function attach(data,h,row = null) {
      const ref=input(), caption=row?'Record distribution receipt':'Record contribution receipt';
      body.replaceChildren(back(data),node('h3',caption),facts([
        [company?'Shareholder':'Co-owner',h.name],['Expected principal',coins(row?.allocation.amount??h.contribution)],
      ]),form('Attach signed Ledger receipt',[field('Ledger transfer reference',ref)],async () => {
        show(await from(data,'attach',{holder:h.holder,distribution:row?.id??null,reference:ref.value.trim()}));
      }));
    }

    async function ownerBooks(data) {
      const source=saved('Open and save your own CC Accounting book.');
      const books=await from(data,'owner-options',source);
      const book=select(books), details=node('div');
      body.replaceChildren(back(data),node('h3','Connect your own Accounting book'));
      if (!books.length) { body.append(node('p','Save your personal book in CodiCoin before connecting it.')); return; }
      body.append(field('Personal Accounting book',book),details);
      function setup() {
        details.replaceChildren();
        const b=books[book.value];
        if (!b) return;
        const roles=[
          ['wallet','Personal CC wallet',['bank','otherCurrentAsset']],
          ['investment','Investment asset account',['otherAsset','otherCurrentAsset','fixedAsset']],
          ['income','Distributions received account',['income','otherIncome']],
          ['expense','Personal sending fee account',['expense','otherExpense']],
        ].map(([key,label,types])=> {
          const rows=b.accounts.filter(r=>types.includes(r.type));
          return {key,label,rows,control:select(rows)};
        });
        details.append(form('Link personal investment journal',roles.map(r=>field(r.label,r.control)),async () => {
          const mapping={book:b.id};
          for (const role of roles) mapping[role.key]=role.rows[role.control.value].id;
          show(await from(data,'owner-link',{...source,mapping}));
        }));
      }
      book.onchange=setup;
      setup();
    }

    async function ownerPost(data,receipt) {
      const current=saved('Open your saved personal Accounting book.');
      if (current.project!==data.ownerBook.item) throw Error('Open the connected personal Accounting book.');
      const updated=await from(data,'owner-post',{reference:receipt.reference});
      const own=updated.holders.find(h=>h.holder===updated.myHolder);
      const recorded=own.reference===receipt.reference?own:updated.distributions.flatMap(row=>row.allocations)
        .find(row=>row.reference===receipt.reference);
      show(updated);
      await studio.refreshSavedProject?.(current.project,recorded.ownerEdition);
    }

    function distribution(data,row) {
      const card=node('article');
      card.append(node('h4',row.title),facts([
        [company?'Dividend principal':'Proposed distribution',coins(row.amount)],['Vote status',row.approvedAt?'Approved':'Awaiting required approval'],
        ['Declared',company&&row.approvedAt?row.approvedAt.slice(0,10):null],
        ['Recorded company earnings',coins(row.earningsBasis?.netEarnings)],
        ['Quoted sending fees',coins(row.earningsBasis?.quotedFees)],
      ]));
      const vote=row.votes.find(v=>v.holder===data.myHolder);
      if (vote) card.append(facts([['Your signed vote',vote.approved?'Approve':'Reject']]));
      if (app==='cap-table' && data.myHolder && !vote) card.append(
        button('Sign vote to approve',async () => show(await from(data,'vote',{distribution:row.id,approve:true}))),
        button('Sign vote to reject',async () => show(await from(data,'vote',{distribution:row.id,approve:false}))));
      for (const a of row.allocations) {
        const h=data.holders.find(r=>r.holder===a.holder), owns=a.holder===data.myHolder;
        const signed=row.votes.find(v=>v.holder===a.holder);
        const allocation=node('section');
        allocation.append(node('h5',h.name),facts([
          ['Signed vote',signed?(signed.approved?'Approve':'Reject'):'Awaiting vote'],['Agreed distribution',coins(a.amount)],
          [owns?'Actual funds received':'Paid principal',coins(a.received)],
          ['Ledger recipient',a.purpose?h.username:null],['Ledger payment purpose',a.purpose],['Ledger receipt',a.reference],
          [company?'Company sending fee':'Venture sending fee',coins(a.fee)],
          [company?'Company journal':'Venture journal',a.journal],['Personal Accounting revision',a.ownerEdition],
        ]));
        if (app==='cap-table' && a.purpose)
          allocation.append(button('Record distribution receipt',() => attach(data,h,{id:row.id,allocation:a})));
        if (app==='accounting' && owns && data.ownerBook && a.reference && !a.ownerEdition)
          allocation.append(button('Post distribution in my book',() => ownerPost(data,a)));
        card.append(allocation);
      }
      return card;
    }

    function show(data) {
      const own=data.holders.find(h=>h.holder===data.myHolder);
      const allSigned=data.subscriptionsSigned??data.holders.every(h=>h.signedAt);
      const total=BigInt(data.totalShares??data.holders.reduce((n,h)=>n+BigInt(h.shares),0n));
      const percent=(shares,issued)=>new Intl.NumberFormat(undefined,{style:'percent',maximumFractionDigits:4}).format(Number(shares)/Number(issued));
      const owned=h=>percent(h.shares,total);
      body.replaceChildren(all(),node('h3',data.title),facts([
        [company?'Company':'Venture',data.company],[company?'Appointed treasurer':'Appointed manager',data.manager],
        [company?'Subscription revision':'Charter revision',data.contract],
        ['Cap Table before issuance',data.previousRevision],
        ['Cap Table revision',data.capRevision],['Required approval',data.approvalPercent+'% of voting weight'],
        ['Shares before issuance',data.previousTotal==null?null:BigInt(data.previousTotal).toLocaleString()],
        [company?'Issued shares after round':'Subscribed shares',total.toLocaleString()],
        ['Your interest',own?owned(own):null],
        ['Distributions you received',own?coins(data.distributions.reduce((n,r)=>n+BigInt(r.allocations.find(a=>a.holder===own.holder).received),0n)):null],
      ]),button(company?'Download original subscription PDF':'Download original charter PDF',async () => savePdf(await from(data,'pdf'))));
      if (own && !own.signedAt && ['cap-table','contracts'].includes(app))
        body.append(button(company?'Sign subscription as shareholder':'Sign charter as co-owner',
          async () => show(await from(data,'sign',{digest:data.digest}))));
      if (app==='cap-table' && data.canManage && data.ready)
        body.append(button(company?'Propose a dividend':'Propose a distribution',() => resolution(data)));
      if (app==='accounting' && own?.signedAt && !data.ownerBook)
        body.append(button('Connect my Accounting book',() => ownerBooks(data)));
      for (const h of data.holders) {
        const card=node('article'), isMine=h.holder===data.myHolder;
        card.append(node('h4',h.name),facts([
          ['Interest before issuance',h.previousShares==null?null:percent(h.previousShares,data.previousTotal)],
          ['Economic interest',owned(h)],['Shares',h.shares.toLocaleString()],['Voting weight',h.votes.toLocaleString()],
          [company?'Subscription signature':'Charter signature',h.signedAt?'Signed':company?'Awaiting shareholder':'Awaiting co-owner'],
          ['Agreed contribution',coins(h.contribution)],
          ['Capital received',coins(h.funded?h.contribution:0)],
          ['Ledger recipient',isMine&&allSigned&&!h.funded?'party:'+data.business:null],
          ['Ledger subscription purpose',isMine&&allSigned&&!h.funded?h.purpose:null],
          ['Current sending fee',isMine&&allSigned&&!h.funded?coins(data.fee):null],['Ledger receipt',h.reference],
          [company?'Shareholder sending fee':'Owner-paid sending fee',coins(h.fee)],
          [company?'Company journal':'Venture journal',h.journal],['Personal Accounting revision',h.ownerEdition],
        ]));
        if (app==='cap-table' && data.canManage && allSigned && !h.funded)
          card.append(button('Record contribution receipt',() => attach(data,h)));
        if (app==='accounting' && isMine && data.ownerBook && h.funded && !h.ownerEdition)
          card.append(button('Post contribution in my book',() => ownerPost(data,h)));
        body.append(card);
      }
      for (const row of data.distributions) body.append(distribution(data,row));
    }

    void run(list);
  }
}
