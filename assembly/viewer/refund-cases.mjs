const title = 'Refund cases';
const number = new Intl.NumberFormat();
const cc = value => number.format(BigInt(value))+' CC';

function node(tag, text) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  return element;
}

function input(maxLength, value = '') {
  const control = node('input');
  control.maxLength = maxLength;
  control.value = value;
  control.required = true;
  return control;
}

function area(maxLength) {
  const control = node('textarea');
  control.maxLength = maxLength;
  control.required = true;
  control.rows = 3;
  return control;
}

function field(text, control) {
  const label = node('label', text);
  label.className = 'staff-field';
  label.append(control);
  return label;
}

function facts(rows) {
  const list = node('dl');
  for (const [key, value] of rows) list.append(node('dt', key), node('dd', value));
  return list;
}

export function installRefundCases(studio, context, signal, app) {
  const launch = node('button', title);
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click', open, {signal});

  function open() {
    if (!context.valid() || signal.aborted || studio.element.querySelector('dialog[open]')) return;
    const dialog = node('dialog'), header = node('header'), top = node('div'), body = node('section');
    const close = node('button', 'Close'), status = node('p');
    close.type = 'button';
    close.onclick = () => dialog.close();
    dialog.className = 'binary-studio-staff';
    dialog.setAttribute('aria-label', title);
    status.setAttribute('role', 'status');
    top.append(node('h2', title), close);
    header.append(top, status);
    dialog.append(header, body);
    studio.element.append(dialog);
    dialog.showModal();
    const stop = () => dialog.close();
    signal.addEventListener('abort', stop, {once:true});
    dialog.addEventListener('close', () => {
      signal.removeEventListener('abort', stop);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    }, {once:true});

    const request = (operation, fields = {}) =>
      context.files.request('refund-'+operation, {resource:'invoicing', ...fields});

    async function run(action) {
      if (!dialog.open || body.inert || signal.aborted || !context.valid()) return;
      body.inert = true;
      status.textContent = '';
      try { await action(); }
      catch (error) { if (dialog.open) status.textContent = error.message; }
      finally { body.inert = false; }
    }

    function button(text, action) {
      const control = node('button', text);
      control.type = 'button';
      control.onclick = () => void run(action);
      return control;
    }

    function form(text, fields, submit) {
      const container = node('form'), confirm = node('button', text);
      confirm.type = 'submit';
      container.append(...fields, confirm);
      container.onsubmit = event => {
        event.preventDefault();
        void run(submit);
      };
      return container;
    }

    const back = () => button('All refund cases', list);

    async function list() {
      const rows = await request('list');
      body.replaceChildren();
      if (app === 'help-desk') body.append(button('New refund case', find));
      if (app === 'accounting') body.append(button('Trace a Treasury correction', correction));
      body.append(node('h3', 'Cases'));
      if (!rows.length) body.append(node('p', 'No refund cases for your account.'));
      for (const row of rows) {
        const card = node('article');
        card.append(node('h4', row.title), node('p', row.invoice),
          button('Open case', async () => show(await request('details',{id:row.id}))));
        body.append(card);
      }
    }

    function find() {
      const ref = input(73);
      body.replaceChildren(back(), form('Find original payment', [field('Original Ledger transfer reference', ref)], async () => {
        const allocations = await request('choices', {reference:ref.value.trim()});
        if (!allocations.length) throw Error('This transfer has no confirmed invoice allocation.');
        const eligible = allocations.filter(a => BigInt(a.remaining) > 0n);
        if (!eligible.length) throw Error('This payment has no remaining refundable principal.');
        const choice = node('select');
        for (const row of eligible)
          choice.add(new Option(row.invoice+' · '+row.currency+' · '+cc(row.remaining)+' refundable', row.id));
        const caption = input(120), reason = area(2000), id = crypto.randomUUID();
        body.replaceChildren(back(), form('File refund case', [field('Paid invoice',choice),
          field('Case title',caption),field('What went wrong',reason)], async () =>
          show(await request('file', {id,allocation:choice.value,title:caption.value.trim(),reason:reason.value.trim()}))));
      }));
    }

    function correction() {
      const reference = input(180);
      body.replaceChildren(back(),form('Find correction', [field('Original charge reference',reference)], async () => {
        const data = await request('correction',{reference:reference.value.trim()});
        body.replaceChildren(back(), node('h3','Treasury correction'),facts([
          ['Original charge',data.original.reference],['Original payer',data.payer],
          ['Service beneficiary',data.beneficiary],['Original recipient','WebOS Treasury'],
          ['Original amount',cc(data.original.amount)],['Original fee',cc(data.originalFee)],
          ['Correction reference',data.correction?.reference ?? 'Pending'],
          ...(data.correction ? [['Amount restored',cc(data.correction.amount)]] : []),
        ]));
        for (const row of data.funding) body.append(facts([
          ['Original funding source',row.source],['Paid from this source',cc(row.paid)],
          ['Restored to this source',cc(row.restored)],
        ]));
      }));
    }

    function show(c) {
      body.replaceChildren(back(), node('h3', c.title), node('p', c.reason),
        facts([['Case reference',c.id],['Invoice',c.invoice],['Original invoice edition',c.invoiceSource],
          ['Customer',c.customer],['Merchant',c.merchant],['Filed by',c.filedBy],
          ['Original transfer',c.originalReceipt.reference],['Original allocated principal',cc(c.allocatedPrincipal)],
          ['Original sending fee',cc(c.originalReceipt.fee)],['Uncommitted refund principal',cc(c.availablePrincipal)]]));
      if (c.notice) body.append(node('p', 'The merchant’s case notice is in Records → Document exchange.'));
      if (c.originalVoided) {
        body.append(node('p','The original transfer has a Treasury reversal.'));
        return;
      }
      if (c.offer) {
        body.append(node('h3','Resolution'),node('p',c.offer.terms),facts([
          ['Refund principal',cc(c.offer.principal)],['Proposed by',c.offer.actor],
          ['Customer decision',c.decision ? (c.decision.accepted ? 'Accepted' : 'Declined') : 'Awaiting decision'],
          ...(c.decision ? [['Signed by',c.decision.actor]] : []),
        ]));
      }
      if (c.refund) {
        body.append(node('h3','Cleared refund'),facts([
          ['New transfer',c.refund.reference],['Refund principal',cc(c.refund.amount)],
          ['Merchant sending fee',cc(c.refund.fee)],['Total merchant debit',cc(c.refund.totalDebit)],
          ['Refund applied to invoice',c.refund.invoiceValue+' '+c.currency],
          ['Invoice balance',c.refund.invoiceBalance+' '+c.currency],['Updated invoice edition',c.refund.revision],
        ]));
        for (const row of c.books) body.append(node('h4',row.party === 'merchant' ? 'Merchant Accounting' : 'Customer Accounting'),
          facts([['Original journal',row.originalEntry],['Closed edition',row.originalRevision],
            ['Correction journal',row.entry],['Corrected edition',row.revision]]));
      }
      if (app === 'help-desk' && !c.offer && c.canReview) {
        const units = input(19), terms = area(600);
        units.inputMode = 'numeric';
        body.append(form('Propose refund', [field('Refund principal (CC)',units),field('Resolution terms',terms)],
          async () => show(await request('propose',{id:c.id,principal:units.value.trim(),terms:terms.value.trim()}))));
      }
      if (app === 'help-desk' && c.offer && !c.decision && c.canRespond) {
        body.append(button('Accept proposed refund', async () => show(await request('decide',{id:c.id,accepted:true}))),
          button('Decline proposed refund', async () => show(await request('decide',{id:c.id,accepted:false}))));
      }
      if (c.decision?.accepted && !c.refund && c.canReview) {
        body.append(facts([['Ledger transfer purpose',c.purpose]]),
          node('p','Send the agreed principal to '+c.customer+' in Ledger, then apply the cleared transfer to this invoice.'));
        if (app === 'invoicing') applyForm(c);
      }
      if (app === 'accounting' && c.refund && !c.books.some(row => row.party === c.role)) journalForm(c);
    }

    function applyForm(c) {
      const reference = input(73);
      body.append(form('Apply Ledger refund', [field('New Ledger transfer reference',reference)], async () => {
        const file = studio.inspect();
        if (file.project!==c.invoiceProject || file.dirty || !file.acceptedRevision)
          throw Error('Open the original saved invoice book first.');
        const saved = await studio.element.querySelector('iframe').runSavedProjectCommand({
          refundCase:c.id,reference:reference.value.trim(),
        });
        if (!saved) throw Error('Save the original invoice book first.');
        show(await request('details',{id:c.id}));
      }));
    }

    function journalForm(c) {
      const book = input(160,'@primary'), entry = input(160);
      body.append(form('Post correction journal', [field('Accounting book',book),field('Original payment journal number',entry)], async () => {
        const file = studio.inspect();
        if (!file.project || file.dirty || !file.acceptedRevision) throw Error('Open the saved, closed Accounting book first.');
        const saved = await request('journal',{id:c.id,party:c.role,project:file.project,
          revision:file.acceptedRevision,book:book.value.trim(),entry:entry.value.trim()});
        show(saved);
      }));
    }

    void run(list);
  }
}
