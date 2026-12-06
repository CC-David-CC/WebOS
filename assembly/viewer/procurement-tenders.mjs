const title = 'Procurement tenders';

function el(tag,text) {
  const node = document.createElement(tag);
  if (text!==undefined) node.textContent = text;
  return node;
}

function field(name,control) {
  const label = el('label',name);
  label.className = 'staff-field';
  label.append(control);
  return label;
}

function select(rows,caption = row => row.name) {
  const control = el('select');
  control.required = true;
  control.add(new Option('Choose an option',''));
  for (const [index,row] of rows.entries()) control.add(new Option(caption(row),String(index)));
  if (rows.length===1) control.selectedIndex = 1;
  return control;
}

function input(type = 'text',max = 160) {
  const control = el(type==='paragraph' ? 'textarea' : 'input');
  if (type==='paragraph') control.rows = 3;
  else control.type = type;
  control.required = true;
  control.maxLength = max;
  return control;
}

function facts(entries) {
  const list = el('dl');
  for (const [label,value] of entries) if (value!==null && value!==undefined && value!=='') list.append(el('dt',label),el('dd',value));
  return list;
}

function money(code,minor) {
  return new Intl.NumberFormat(undefined,{style:'currency',currency:code}).format(Number(minor)/100);
}

function valueInHundredths(text) {
  if (!/^\d+(?:\.\d{1,2})?$/.test(text)) throw Error('Enter an amount with at most two decimal places.');
  const [whole,cents = ''] = text.split('.');
  const minor = Number(BigInt(whole)*100n + BigInt(cents.padEnd(2,'0')));
  if (!Number.isSafeInteger(minor)) throw Error('Enter an amount within the supported range.');
  return minor;
}

function savePdf(file) {
  const bytes = Uint8Array.from(atob(file.data),character => character.charCodeAt(0));
  const url = URL.createObjectURL(new Blob([bytes],{type:'application/pdf'}));
  const link = el('a');
  link.href = url;
  link.download = file.name;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url),1000);
}

export function installProcurementTenders(studio,context,signal,app) {
  if (!context.valid() || signal.aborted) return;
  const launch = el('button',title);
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click',open,{signal});

  function open() {
    if (signal.aborted || !context.valid() || studio.element.querySelector('dialog[open]')) return;
    const dialog = el('dialog'), header = el('header'), top = el('div'), body = el('section'), notice = el('p');
    dialog.className = 'binary-studio-staff';
    dialog.setAttribute('aria-label',title);
    notice.setAttribute('role','status');
    const close = el('button','Close'), stop = () => dialog.close();
    close.type = 'button';
    close.onclick = stop;
    top.append(el('h2',title),close);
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
      body.inert = true;
      notice.textContent = '';
      try { await action(); }
      catch(error) { if (dialog.open) notice.textContent = error.message; }
      finally { body.inert = false; }
    }

    function request(operation,fields,resource) {
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Procurement tenders closed.','AbortError');
      return context.files.request(operation,{resource,...fields});
    }

    const call = (name,fields={}) => request('tender-'+name,fields,'accounting');

    function button(text,action) {
      const control = el('button',text);
      control.type = 'button';
      control.onclick = () => run(action);
      return control;
    }

    function form(text,fields,action) {
      const control = el('form'), submit = el('button',text);
      submit.type = 'submit';
      control.append(...fields,submit);
      control.onsubmit = event => { event.preventDefault(); void run(action); };
      return control;
    }

    function saved(message) {
      const project = studio.inspect();
      if (!project.project || !project.acceptedRevision || project.dirty) throw Error(message);
      return {project:project.project,revision:project.acceptedRevision};
    }

    async function records() {
      let after = null;
      const books = [];
      do {
        const list = await request('project-list',{after},'records');
        books.push(...list.projects);
        after = list.next;
      } while (after);
      return books;
    }

    async function directory() {
      const {businesses,tenders} = await call('list');
      body.replaceChildren();
      if (app==='contracts' && businesses.length) body.append(button('Publish a tender',() => prepare(businesses)));
      if (!tenders.length) body.append(el('p','No tenders available.'));
      for (const item of tenders) {
        const card = el('article');
        card.append(el('h3',item.title),el('p',item.buyer),
          button('Open tender',async () => show(await call('details',{tender:item.id}))));
        body.append(card);
      }
    }

    const goBack = data => button('Back to tender',() => show(data));
    const pdf = (text,tender,kind,entry=null) => button(text,async () => savePdf(await call('pdf',{tender,kind,entry})));

    async function prepare(businesses) {
      const books = await records();
      const company = select(businesses), book = select(books,r => r.title);
      body.replaceChildren(button('All tenders',directory),el('h3','Choose the original scope'));
      if (!books.length) {
        body.append(el('p','Save the original scope PDF in Records first.'));
        return;
      }
      body.append(form('Choose the invitation terms',[field('Buying business',company),field('Saved scope Records project',book)],async () => {
        const chosen = books[book.value], source = {team:businesses[company.value].id,project:chosen.id,revision:chosen.acceptedRevision};
        invitation(source,await call('prepare',source));
      }));
    }

    function invitation(source,{originals,bidders,reviewers,payers}) {
      body.replaceChildren(button('All tenders',directory),el('h3','Tender invitation'));
      if (!originals.length || bidders.length<2 || reviewers.length<2 || !payers.length) {
        body.append(el('p','Choose an original scope PDF, two supplier accounts, two appointed reviewers and a payer.'));
        return;
      }
      const original = select(originals), evaluator = select(reviewers), lead = select(reviewers), payer = select(payers);
      const name = input(), code = input('text',3), percent = input('number'), due = input('date');
      code.placeholder = 'EUR';
      percent.min = '0';
      percent.max = '99.99';
      percent.step = '0.01';
      const list = el('fieldset');
      list.append(el('legend','Invited bidders'));
      const choices = bidders.map(row => {
        const box = el('input');
        box.type = 'checkbox';
        box.value = row.id;
        list.append(field(row.name,box));
        return box;
      });
      const tender = crypto.randomUUID();
      body.append(form('Sign and publish invitation',[
        field('Tender title',name),field('Original scope PDF',original),field('Currency code',code),
        field('Retainage percent',percent),field('Bid deadline (UTC)',due),list,
        field('Independent evaluator',evaluator),field('Project lead',lead),field('Accounting payer',payer),
      ],async () => show(await call('publish',{tender,...source,original:originals[original.value].key,
        terms:{title:name.value,currency:code.value.trim().toUpperCase(),holdBps:valueInHundredths(percent.value),
          deadline:due.value,bidders:choices.filter(box => box.checked).map(box => box.value),
          evaluator:reviewers[evaluator.value].id,lead:reviewers[lead.value].id,payer:payers[payer.value].id}}))));
    }

    async function submitBid(data) {
      const source = {tender:data.id,...saved('Open and save the Records project with the original bid PDF.')};
      const docs = await call('records',source), original = select(docs), amount = input(), note = input('paragraph',1000);
      amount.inputMode = 'decimal';
      body.replaceChildren(goBack(data),el('h3','Sign a sealed bid'));
      if (!docs.length) {
        body.append(el('p','Add the original bid PDF to the saved Records project.'));
        return;
      }
      const entry = crypto.randomUUID();
      body.append(form('Sign and submit bid',[field('Original bid PDF',original),field('Bid amount in '+data.currency,amount),
        field('Bid qualification',note)],async () =>
        show(await call('submit',{...source,entry,original:docs[original.value].key,amount:valueInHundredths(amount.value),note:note.value}))));
    }

    function evaluate(data) {
      const bids = data.bids.filter(row => row.current), chosen = select(bids,row => row.name+' · '+money(data.currency,row.amount));
      const note = input('paragraph',1000);
      body.replaceChildren(goBack(data),el('h3','Independent evaluation'));
      if (!bids.length) {
        body.append(el('p','There are no eligible submitted bids.'));
        return;
      }
      body.append(form('Sign evaluation',[field('Recommended bid',chosen),field('Evaluation reason',note)],async () =>
        show(await call('select',{tender:data.id,entry:bids[chosen.value].id,note:note.value}))));
    }

    async function award(data) {
      const source = {tender:data.id,...saved('Open and save the executed Contracts project with its signed agreement PDF.')};
      const contracts = await call('contracts',source), chosen = select(contracts,row => row.title+' · '+row.name);
      const note = input('paragraph',1000);
      body.replaceChildren(goBack(data),el('h3','Award the evaluated bid'));
      if (!contracts.length) {
        body.append(el('p','Save the executed contract at the evaluated price and currency, then attach its original PDF.'));
        return;
      }
      body.append(form('Sign contract award',[field('Executed agreement and PDF',chosen),field('Award decision',note)],async () => {
        const match = contracts[chosen.value];
        show(await call('award',{...source,entry:data.evaluation.id,agreement:match.agreement,document:match.document,digest:match.digest,note:note.value}));
      }));
    }

    async function linkWorks(data) {
      const options = await call('works',{tender:data.id}), chosen = select(options,r => r.title);
      body.replaceChildren(goBack(data),el('h3','Connect the awarded works'));
      if (!options.length) {
        body.append(el('p','Start a capital project in Asset Register with this awarded agreement and its winning contractor.'));
        return;
      }
      body.append(form('Link accepted works project',[field('Public works project',chosen)],async () =>
        show(await call('link',{tender:data.id,works:options[chosen.value].id}))));
    }

    async function accounts(data) {
      const source = {tender:data.id,...saved('Open and save the buying business’s original Accounting project.')};
      const books = await call('accounts',source), chosen = select(books);
      body.replaceChildren(goBack(data),el('h3','Connect the payment accounts'));
      if (!books.length) {
        body.append(el('p','Save an Accounting book in the tender currency.'));
        return;
      }
      body.append(form('Choose ledger accounts',[field('Accounting location book',chosen)],() => accountsForm(data,source,books[chosen.value])));
    }

    function accountsForm(data,source,book) {
      const cost = book.accounts.filter(row => row.purpose==='cost');
      const cash = book.accounts.filter(row => row.purpose==='cash');
      const hold = book.accounts.filter(row => row.purpose==='hold');
      const a = select(cost), b = select(cash), c = select(hold);
      body.replaceChildren(goBack(data),el('h3','Map the native accounts'));
      body.append(form('Save payment accounts',[field('Works cost account',a),field('Bank account',b),field('Retainage liability account',c)],async () =>
        show(await call('bind-accounts',{...source,book:book.id,cost:cost[a.value].id,cash:cash[b.value].id,hold:hold[c.value].id}))));
    }

    async function chooseReceipt(data,milestone,stage) {
      const books = await records(), chosen = select(books,row => row.title);
      body.replaceChildren(goBack(data),el('h3','External payment receipt'));
      if (!books.length) {
        body.append(el('p','Save the original bank or Treasury payment receipt PDF in Records first.'));
        return;
      }
      body.append(form('Choose payment evidence',[field('Saved receipt Records project',chosen)],async () => {
        const row = books[chosen.value];
        const source = {tender:data.id,project:row.id,revision:row.acceptedRevision};
        paymentForm(data,milestone,stage,source,await call('records',source));
      }));
    }

    function paymentForm(data,milestone,stage,source,docs) {
      const original = select(docs), day = input('date'), amount = input(), reference = input();
      const expected = stage==='installment' ? milestone.net : milestone.payments.find(row => row.phase==='installment').held;
      const entry = crypto.randomUUID();
      amount.inputMode = 'decimal';
      const action = stage==='installment' ? 'Sign and record payment' : 'Sign and record retainage release';
      body.replaceChildren(goBack(data),el('h3',milestone.title),facts([['Expected external payment',money(data.currency,expected)]]));
      if (!docs.length) {
        body.append(el('p','Save the original payment receipt PDF in Records.'));
        return;
      }
      body.append(form(action,[field('Original payment receipt PDF',original),field('External payment reference',reference),
        field('Payment date',day),field('Amount on receipt',amount)],async () => show(await call('post',{
          ...source,entry,milestone:milestone.id,stage,reference:reference.value,day:day.value,
          amount:valueInHundredths(amount.value),original:docs[original.value].key,
        }))));
    }

    function showMilestones(data) {
      for (const row of data.milestones) {
        const card = el('article'), installment = row.payments.find(p => p.phase==='installment');
        const release = row.payments.find(p => p.phase==='release');
        card.append(el('h3',row.title),el('p',row.scope),facts([
          ['Completed work edition',row.work],['Project lead inspection',row.inspection],
          ['Approved changes',row.changes.join(', ')],
          [row.ready ? 'Accepted gross' : 'Scheduled gross',money(data.currency,row.gross)],
          [row.ready ? 'Installment due' : 'Expected installment',money(data.currency,row.net)],
          ['Contract retainage',money(data.currency,row.held)],
          ['Retainage outstanding',installment ? money(data.currency,release ? 0 : installment.held) : null],
        ]));
        for (const payment of row.payments) {
          card.append(facts([[payment.phase==='release' ? 'Retainage paid' : 'External payment recorded',money(data.currency,payment.paid)],
            ['External payment reference',payment.reference],['Accounting journal',payment.journal],['Accounting edition',payment.revision],
            ['Receipt SHA-256',payment.receipt]]));
          if (data.roles.includes('payer') || data.roles.includes('buyer') || data.bids.some(bid => bid.id===data.award?.bid))
            card.append(pdf(payment.phase==='release' ? 'Download retainage receipt' : 'Download installment receipt',data.id,'payment',payment.id));
        }
        if (app==='accounting' && data.roles.includes('payer') && row.ready && data.accounting) {
          if (!installment) card.append(button('Record milestone payment',() => chooseReceipt(data,row,'installment')));
          if (installment?.held && !release && data.award.returned)
            card.append(button('Record retainage release',() => chooseReceipt(data,row,'release')));
        }
        body.append(card);
      }
    }

    function show(data) {
      const has = role => data.roles.includes(role);
      body.replaceChildren(button('All tenders',directory),el('h3',data.title),facts([
        ['Buying business',data.buyer],['Bid deadline (UTC)',data.deadline],
        ['Invited bidders',data.invited],['Bids received',data.submitted],['Currency',data.currency],
        ['Retainage',data.holdBps/100+'%'],['Bidding',data.closed ? 'Closed' : 'Open until the deadline or all invited bids arrive'],
        ['Original scope',data.scope],['Scope SHA-256',data.scopeHash],
      ]),pdf('Download original scope',data.id,'scope'));
      for (const row of data.bids) {
        const card = el('article');
        card.append(el('h3',row.name+' · '+money(data.currency,row.amount)),el('p',row.note),
          el('p',(row.current ? 'Current bid' : 'Earlier bid')+' · Edition '+row.edition),pdf('Download bid original',data.id,'bid',row.id));
        body.append(card);
      }
      if (data.evaluation) body.append(facts([['Evaluator',data.evaluation.evaluator],['Signed evaluation',data.evaluation.reason]]));
      if (data.award) {
        const award = data.award;
        body.append(facts([['Awarded bidder',award.winner],['Awarded price',money(data.currency,award.price)],['Award decision',award.reason],
          ['Executed Contract edition',award.agreement],['Linked works project',award.project]]));
        if (!has('bidder') || data.bids.some(row => row.id===award.bid)) body.append(pdf('Download executed agreement',data.id,'award'));
      }
      showMilestones(data);
      if (app==='records' && has('bidder') && !data.closed)
        body.append(button(data.bids.length ? 'Revise my sealed bid' : 'Submit a sealed bid',() => submitBid(data)));
      if (app==='contracts' && has('buyer') && !data.closed)
        body.append(button('Close sealed bidding',async () => show(await call('seal',{tender:data.id}))));
      if (app==='records' && has('evaluator') && data.closed && !data.evaluation)
        body.append(button('Evaluate submitted bids',() => evaluate(data)));
      if (app==='contracts' && has('buyer') && data.evaluation && !data.award)
        body.append(button('Select executed agreement',() => award(data)));
      if (app==='contracts' && has('buyer') && data.award && !data.award.works)
        body.append(button('Connect public works project',() => linkWorks(data)));
      if (app==='accounting' && has('buyer') && data.award && !data.accounting)
        body.append(button('Connect payment accounts',() => accounts(data)));
    }

    void run(directory);
  }
}
