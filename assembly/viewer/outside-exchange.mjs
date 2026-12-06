const title = 'Outside currency exchange';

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

export function installOutsideExchange(studio,context,signal,app) {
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
      if (!dialog.open || !context.valid() || signal.aborted) throw new DOMException('Outside currency exchange closed.','AbortError');
      return context.files.request(operation,{resource:'accounting',...fields});
    }

    const call=(op,fields={}) => request('external-fx-'+op,fields);
    const from=(data,op,fields={}) => call(op,{exchange:data.id,...fields});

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

    const all = () => button('All outside exchanges',list);

    function pick(rows,label) {
      const control=select(rows,label);
      return {control, get value() { return rows[Number(control.value)]; }};
    }

    function money(value,currency) {
      const cents=BigInt(value);
      return currency+' '+(cents/100n).toLocaleString()+'.'+String(cents%100n).padStart(2,'0');
    }

    function minor(control) {
      const parsed=/^([0-9]{1,12})(?:\.([0-9]{1,2}))?$/.exec(control.value);
      if (!parsed) throw Error('Enter a bank amount with up to two decimal places.');
      const cents=Number(parsed[1])*100+Number((parsed[2]??'').padEnd(2,'0'));
      if (cents>90071992547409) throw Error('This bank amount exceeds the supported limit.');
      return cents;
    }

    async function list() {
      const {cases,businesses}=await call('list');
      showBody(node('h3',title));
      if (app==='accounting' && businesses.length) {
        body.append(button('Record an outside exchange',() => start(businesses)));
      }
      for (const row of cases) {
        const card=node('article');
        card.append(node('h4',row.title),button('Open exchange',async () => show(await from(row,'details'))));
        body.append(card);
      }
      if (!cases.length) body.append(node('p','No outside exchanges addressed to this account.'));
    }

    function start(businesses) {
      const organization=pick(businesses);
      showBody(all(),node('h3','Choose the exchanging organization'),
        form('Find exchange participants',[field('Organization',organization.control)],async () => {
          const team=organization.value.id;
          const {processors,bookkeepers}=await call('people',{team});
          participants(team,processors,bookkeepers);
        }));
    }

    function participants(team,processors,bookkeepers) {
      const name=input(), provider=pick(processors), clerk=pick(bookkeepers);
      showBody(all(),node('h3','Name the exchange and its participants'),
        form('Open exchange record',[field('Exchange title',name),field('Outside processor',provider.control),
          field('Bookkeeper',clerk.control)],async () => {
          show(await call('start',{exchange:crypto.randomUUID(),team,title:name.value.trim(),
            processor:provider.value.id,bookkeeper:clerk.value.id}));
        }));
    }

    function currency() {
      const control=input();
      control.maxLength=3;
      control.pattern='[A-Za-z]{3}';
      control.autocomplete='off';
      return control;
    }

    async function submit(data) {
      const source=saved('Open and save the Records project containing the original bank receipt.');
      const original=pick(await from(data,'originals',source));
      const reference=input(), day=input('date'), sent=currency(), received=currency();
      const principal=input('number','0.01','0.01'), proceeds=input('number','0.01','0.01');
      const sentFee=input('number','0','0.01'), receivedFee=input('number','0','0.01');
      sentFee.value=receivedFee.value='0.00';
      showBody(button('Back to exchange',() => show(data)),node('h3','Match the executed bank receipt'),
        form('Sign completed exchange',[
          field('Original bank receipt',original.control),field('Outside receipt reference',reference),field('Execution date',day),
          field('Sent currency',sent),field('Principal sent',principal),field('Fee in sent currency',sentFee),
          field('Received currency',received),field('Actual credited proceeds',proceeds),field('Fee in received currency',receivedFee),
        ],async () => {
          show(await from(data,'submit',{...source,original:original.value.key,digest:original.value.digest,facts:{
            reference:reference.value.trim(),date:day.value,sentCurrency:sent.value.toUpperCase(),receivedCurrency:received.value.toUpperCase(),
            sentMinor:minor(principal),receivedMinor:minor(proceeds),sentFeeMinor:minor(sentFee),receivedFeeMinor:minor(receivedFee),
          }}));
          notice.textContent='Signed original receipt recorded.';
        }));
    }

    async function link(data,side) {
      const source=saved('Open and save the Accounting project in the original receipt currency.');
      const code=data.receipt[side+'Currency'], fee=BigInt(data.receipt[side+'FeeMinor']);
      const choices=await from(data,'books',{side,...source});
      if (!choices.length) throw Error('Open the saved '+code+' Accounting book for this exchange.');
      const book=pick(choices);
      const coding=[['bank','Bank account',['bank']],
        ['clearing','Exchange clearing',['otherCurrentAsset','otherCurrentLiability','equity']]];
      if (fee>0n) coding.push(['fee','Processor fee expense',['expense','otherExpense']]);
      const accountFields=node('div');
      let accounts;
      function showAccounts() {
        const rows=book.control.value==='' ? [] : book.value.accounts;
        accounts=coding.map(([key,name,types]) => [key,name,pick(rows.filter(a => types.includes(a.type)))]);
        accountFields.replaceChildren(...accounts.map(([,name,a]) => field(name,a.control)));
      }
      showAccounts();
      book.control.onchange=showAccounts;
      showBody(button('Back to exchange',() => show(data)),node('h3','Connect the '+code+' accounts'),
        form('Sign account mapping',[field('Native Accounting book',book.control),accountFields],async () => {
          const mapping={fee:null,...Object.fromEntries(accounts.map(([key,,a]) => [key,a.value.id]))};
          show(await from(data,'bind',{side,...source,book:book.value.id,mapping}));
        }));
    }

    function rateForm(data) {
      const date=input('date'), quote=input('number','0.00000001','0.00000001'), basis=input();
      date.min=data.receipt.date;
      basis.maxLength=500;
      showBody(button('Back to exchange',() => show(data)),node('h3','Save a reporting rate'),
        form('Sign reporting rate',[
          field('Reporting date',date),
          field('Rate in '+data.receipt.receivedCurrency+' per '+data.receipt.sentCurrency,quote),
          field('Rate basis',basis),
        ],async () => {
          show(await from(data,'rate-save',{rateId:crypto.randomUUID(),date:date.value,quote:quote.value,basis:basis.value.trim()}));
          notice.textContent='Reporting rate saved.';
        }));
    }

    function rateCard(data,rate) {
      const card=node('article');
      const chart=node('h4',rate.date+' · '+String(Number(rate.quote)));
      card.append(chart,facts([['Reference rate',rate.quote+' '+data.receipt.receivedCurrency+' per '+data.receipt.sentCurrency],
        ['Rate basis',rate.basis],['Translated credited proceeds',money(rate.translatedMinor,data.receipt.sentCurrency)],
        ['Published report SHA-256',rate.report?.digest]]));
      if (app==='records' && data.role==='owner' && !rate.report) {
        card.append(button('Publish translated report',async () => {
          show(await from(data,'publish',{rateId:rate.id,requestId:crypto.randomUUID()}));
          notice.textContent='Translated report published.';
        }));
      }
      if (rate.report) card.append(button('Download translated report',async () => saveOriginal(await from(data,'download',{rateId:rate.id}))));
      return card;
    }

    function show(data) {
      const r=data.receipt;
      showBody(all(),node('h3',data.title),facts([['Outside processor',data.processor],['Bookkeeper',data.bookkeeper],
        ['Posting',data.posted?'Posted in both currency books':'Awaiting posting']]));
      if (!r) {
        if (app==='records' && data.role==='processor') body.append(button('Attach executed bank receipt',() => submit(data)));
        return;
      }
      body.append(facts([['Outside receipt reference',r.reference],['Executed on',r.date],
        ['Executed principal sent',money(r.sentMinor,r.sentCurrency)],['Fee in sent currency',money(r.sentFeeMinor,r.sentCurrency)],
        ['Total bank debit',money(BigInt(r.sentMinor)+BigInt(r.sentFeeMinor),r.sentCurrency)],
        ['Actual credited proceeds',money(r.receivedMinor,r.receivedCurrency)],['Fee in received currency',money(r.receivedFeeMinor,r.receivedCurrency)],
        ['Executed gross rate',r.executionRate+' '+r.receivedCurrency+' per '+r.sentCurrency]]),
        button('Download original bank receipt',async () => saveOriginal(await from(data,'download',{rateId:null}))));
      if (app==='accounting' && data.role==='owner' && !data.posted) {
        for (const side of ['sent','received']) {
          if (!data.links[side]) body.append(button('Connect '+r[side+'Currency']+' book',() => link(data,side)));
        }
      }
      if (app==='accounting' && data.canPost && !data.posted && data.links.sent && data.links.received) {
        body.append(button('Sign and post both currency journals',async () => {
          show(await from(data,'post',{proof:r.proof}));
          notice.textContent='Both signed currency journals have posted.';
        }));
      }
      if (data.posted && data.role==='owner') body.append(button('Add reporting rate',() => rateForm(data)));
      if (data.rates.length) body.append(node('h4','Reporting rates'),...data.rates.map(rate => rateCard(data,rate)));
    }

    void run(list);
  }
}
