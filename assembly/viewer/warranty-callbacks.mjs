function element(tag, value) {
  const node = document.createElement(tag);
  if (value !== undefined) node.textContent = value;
  return node;
}

function field(caption, control) {
  const row = element('div');
  row.className = 'warranty-field';
  const label = element('label',caption);
  control.id = 'warranty-' + crypto.randomUUID();
  label.htmlFor = control.id;
  row.append(label,control);
  return row;
}

function select(items, label, value) {
  const control = element('select');
  control.add(new Option('Choose an option',''));
  for (const item of items) control.add(new Option(label(item),value(item)));
  if (items.length === 1) control.selectedIndex = 1;
  control.required = true;
  return control;
}

function text(max, multiline = false) {
  const control = element(multiline ? 'textarea' : 'input');
  control.maxLength = max;
  control.required = true;
  if (multiline) control.rows = 3;
  return control;
}

function moneyInput() {
  const control = text(18);
  control.inputMode = 'decimal';
  return control;
}

function minor(raw) {
  const amount = /^(\d+)(?:\.(\d{1,2}))?$/.exec(raw.trim());
  if (!amount) throw Error('Enter an amount with up to two decimal places.');
  const value = Number(BigInt(amount[1])*100n + BigInt((amount[2] ?? '').padEnd(2,'0')));
  if (!Number.isSafeInteger(value)) throw Error('The amount is too large.');
  return value;
}

const amount = (value,currency) => new Intl.NumberFormat(undefined,{style:'currency',currency,
  minimumFractionDigits:2,maximumFractionDigits:2}).format(value/100);
const equipment = row => [row.name,row.serial,row.location].filter(Boolean).join(' · ');
const visitName = row => [row.date,row.start,row.title,row.workerName ?? row.worker].filter(Boolean).join(' · ');

export function installWarrantyCallbacks(studio, context, signal, lane) {
  const title = 'Warranty callbacks';
  const launcher = element('button',title);
  launcher.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launcher);
  launcher.addEventListener('click',() => open(),{signal});
  function request(operation, details) {
    if (signal.aborted || !context.valid()) throw new DOMException('Account session ended.','AbortError');
    return context.files.request('warranty-' + operation,{resource:'asset-register',...details});
  }

  function open(target) {
    if (signal.aborted || studio.element.querySelector('.binary-studio-warranty')) return;
    const dialog = element('dialog');
    dialog.className = 'binary-studio-warranty';
    dialog.setAttribute('aria-label',title);
    const content = element('section');
    const message = element('p');
    message.setAttribute('role','status');
    const close = element('button','Close');
    close.type = 'button';
    const dispose = () => dialog.close();
    close.onclick = dispose;
    dialog.append(element('h2',title),content,message,close);
    studio.element.append(dialog);
    dialog.showModal();
    signal.addEventListener('abort',dispose,{once:true});
    dialog.addEventListener('close',() => {
      signal.removeEventListener('abort',dispose);
      dialog.remove();
      if (!signal.aborted) launcher.focus();
    },{once:true});

    const transactionIds = new Map();
    function nonce(fields) {
      const key = JSON.stringify(fields);
      if (!transactionIds.has(key)) transactionIds.set(key,crypto.randomUUID());
      return transactionIds.get(key);
    }
    async function query(operation, fields) {
      const result = await request(operation,fields);
      if (!dialog.open || signal.aborted || !context.valid()) throw new DOMException('Account session ended.','AbortError');
      return result;
    }
    async function run(action) {
      if (content.inert || !dialog.open) return;
      content.inert = true;
      message.textContent = '';
      try { message.textContent = await action() ?? ''; }
      catch (error) { if (dialog.open && error.name!=='AbortError') message.textContent = error.message; }
      finally { content.inert = false; }
    }
    function button(text, action) {
      const node = element('button',text);
      node.type = 'button';
      node.onclick = () => void run(action);
      return node;
    }
    function form(text, children, action) {
      const node = element('form');
      const submit = element('button',text);
      submit.type = 'submit';
      node.append(...children,submit);
      node.onsubmit = event => {
        event.preventDefault();
        void run(action);
      };
      return node;
    }

    function savedProject(message) {
      const saved = studio.inspect();
      if (!saved.project || !saved.acceptedRevision || saved.dirty) throw Error(message);
      return {project:saved.project,revision:saved.acceptedRevision};
    }

    async function list() {
      const result = await query('list',{lane});
      content.replaceChildren();
      if (result.businesses.length) {
        const business = select(result.businesses,b => b.name,b => b.id);
        content.append(form('Register installation warranty',[field('Business',business)],() => install(business.value)));
      }
      for (const row of result.installations) {
        const article = element('article');
        article.append(element('h3',row.name),element('p',row.serial),
          element('p','Installed ' + row.installedOn + ' · Coverage through ' + row.expires),
          element('p','Installation revision ' + row.revision),
          button('Assign a warranty callback',() => dispatch(row)));
        content.append(article);
      }
      for (const row of result.callbacks) {
        const article = element('article');
        article.append(element('h3',row.name),element('p',row.serial),
          element('p',row.scheduled + ' · ' + row.status),button('Open callback',() => show(row.id)));
        content.append(article);
      }
      if (!result.installations.length && !result.callbacks.length) {
        content.append(element('p',lane==='billing'?'No callbacks have been reviewed.':'No warranty callbacks are assigned to you.'));
      }
    }

    async function install(business) {
      const source = savedProject('Open and save the Asset Register project for the installed equipment.');
      const choices = await query('install-options',{business,...source});
      const back = button('Back to warranties',list);
      if (!choices.equipment.length || !choices.visits.length || !choices.suppliers.length || !choices.customers.length) {
        content.replaceChildren(back,element('p','Register the equipment, complete the Field Service installation visit, and confirm the supplier and customer in My businesses.'));
        return;
      }
      const asset = select(choices.equipment,equipment,a => a.id);
      const visit = select(choices.visits,visitName,v => v.id);
      const supplier = select(choices.suppliers,a => a.name,a => a.id);
      const customer = select(choices.customers,a => a.name,a => a.id);
      const expiry = element('input');
      expiry.type = 'date';
      expiry.required = true;
      const currency = text(3);
      currency.autocomplete = 'off';
      const terms = text(2000,true);
      content.replaceChildren(back,form('Save installation warranty',[
        field('Installed equipment',asset),field('Signed installation visit',visit),field('Warranty expires',expiry),
        field('Warranty terms',terms),field('Supplier',supplier),field('Customer',customer),field('Currency',currency)
      ],async () => {
        const details = {...source,business,equipment:asset.value,visit:visit.value,expires:expiry.value,
          terms:terms.value.trim(),supplier:supplier.value,customer:customer.value,currency:currency.value.trim().toUpperCase()};
        await query('install',{...details,record:nonce(details)});
        await list();
        return 'Installation warranty saved.';
      }));
    }

    async function dispatch(installation) {
      const choices = await query('callback-choices',{installation:installation.id});
      const back = button('Back to warranties',list);
      if (!choices.length) {
        content.replaceChildren(back,element('p','Assign a callback visit in Field Service for this business first.'));
        return;
      }
      const visit = select(choices,visitName,row => row.id);
      const cost = moneyInput();
      const issue = text(2000,true);
      content.replaceChildren(back,element('h3',installation.name),element('p',installation.serial),
        form('Link callback visit',[
          field('Assigned Field Service visit',visit),field('Repeat failure reported',issue),field('Callback estimate',cost)
        ],async () => {
          const result = await query('open-case',{installation:installation.id,visit:visit.value,estimate:minor(cost.value),issue:issue.value.trim()});
          await show(result.id);
          return 'Callback linked to the original installation.';
        }));
    }

    function diagnosis(result) {
      const fault = text(2000,true);
      const repair = text(4000,true);
      return form('Sign warranty diagnosis',[field('Repeat fault found',fault),field('Repair performed',repair)],async () => {
        const values = {case:result.id,revision:result.fieldRevision,fault:fault.value.trim(),repair:repair.value.trim()};
        await query('diagnose',{...values,requestId:nonce(values)});
        await show(result.id);
        return 'Callback diagnosis signed.';
      });
    }

    function supplierReply(result) {
      const covered = moneyInput();
      const statement = text(2000,true);
      return form('Sign supplier responsibility',[field('Amount the supplier covers',covered),field('Supplier responsibility',statement)],async () => {
        const values = {case:result.id,covered:minor(covered.value),statement:statement.value.trim()};
        await query('supplier-reply',{...values,requestId:nonce(values)});
        await show(result.id);
        return 'Supplier responsibility signed.';
      });
    }

    function review(result) {
      const classification = select([['full','Fully covered'],['partial','Partially covered'],['declined','Coverage declined']],
        ([,label]) => label,([value]) => value);
      classification.value = result.responsibility.covered===result.estimate ? 'full'
        : result.responsibility.covered>0 ? 'partial' : 'declined';
      const customer = moneyInput();
      customer.value = '0.00';
      const reason = text(2000,true);
      return form('Sign warranty decision',[
        field('Warranty coverage',classification),field('Approved customer charge',customer),field('Review decision',reason)
      ],async () => {
        const values = {case:result.id,coverage:classification.value,customerDue:minor(customer.value),reason:reason.value.trim()};
        await query('review',{...values,requestId:nonce(values)});
        await show(result.id);
        return 'Warranty decision signed.';
      });
    }

    async function createInvoice(result) {
      const source = savedProject('Open and save the customer’s Invoicing project first.');
      const accounts = await query('invoice-options',{case:result.id,...source});
      if (!accounts.length) throw Error('Add the customer to this saved Invoicing project.');
      const client = select(accounts,a => a.name,a => a.id);
      content.replaceChildren(button('Back to callback',() => show(result.id)),element('h3','Customer invoice draft'),
        element('p',result.customer + ' · ' + amount(result.decision.customerDue,result.currency)),
        form('Save warranty invoice draft',[field('Billing client',client)],async () => {
          const saved = await query('make-invoice',{case:result.id,...source,client:client.value});
          await studio.refreshSavedProject(source.project,saved.invoice.draftRevision);
          await show(result.id);
          return 'Draft saved. Open the invoice in Invoicing to issue it.';
        }));
    }

    async function show(id) {
      const result = await query('open',{case:id});
      const format = value => amount(value,result.currency);
      const source = element('article');
      source.append(element('h3','Original installation'),element('p','Installed ' + result.installedOn + ' · Coverage through ' + result.expires),
        element('p',result.terms),element('p','Field Service revision ' + result.installationRevision));
      const reported = element('article');
      reported.append(element('h3','Callback on ' + result.scheduled),element('p',result.complaint),
        element('p','Estimate ' + format(result.estimate)),element('p',result.withinTerm?'Within the recorded warranty term.':'After the recorded warranty term.'));
      content.replaceChildren(button('Back to warranties',list),element('h3',result.equipment),
        element('p',[result.serial,result.location].filter(Boolean).join(' · ')),source,reported);
      if (result.fieldRevision) content.append(diagnosis(result));
      if (result.diagnosis) {
        const report = element('article');
        report.append(element('h3','Signed diagnosis'),element('p',result.diagnosis.fault),element('p',result.diagnosis.repair),
          element('p',result.diagnosis.by + ' · ' + result.diagnosis.revision));
        content.append(report);
      }
      if (result.role==='supplier' && result.diagnosis && !result.responsibility) content.append(supplierReply(result));
      if (result.responsibility) {
        const reply = element('article');
        reply.append(element('h3','Supplier responsibility'),element('p',result.responsibility.note),
          element('p',result.supplier + ' covers ' + format(result.responsibility.covered)));
        content.append(reply);
      }
      if (result.role==='dispatcher' && result.responsibility && !result.decision) content.append(review(result));
      if (result.decision) {
        const decision = element('article');
        const names = {full:'Fully covered',partial:'Partially covered',declined:'Coverage declined'};
        decision.append(element('h3',names[result.decision.coverage]),element('p',result.decision.reason));
        if (result.role==='dispatcher') {
          decision.append(element('p','Customer charge ' + format(result.decision.customerDue)),
            element('p','Business absorbs ' + format(result.decision.absorbed)));
          if (result.invoice) {
            decision.append(element('p',(result.invoice.voidedRevision?'Voided invoice ':result.invoice.issuedRevision?'Issued invoice ':'Invoice draft ') + result.invoice.number));
          } else if (result.decision.customerDue && lane==='billing') {
            decision.append(button('Create warranty invoice draft',() => createInvoice(result)));
          } else if (!result.decision.customerDue) {
            decision.append(element('p','No customer invoice needed.'));
          }
        }
        content.append(decision);
      }
    }

    void run(() => target ? show(target) : list());
  }

  return {open,list:() => request('list',{lane})};
}
