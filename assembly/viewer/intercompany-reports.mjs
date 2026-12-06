const title = 'Intercompany reports';
const number = new Intl.NumberFormat();

function node(tag, text) {
  const element = document.createElement(tag);
  if (text !== undefined) element.textContent = text;
  return element;
}

function field(text, control) {
  const label = node('label', text);
  label.className = 'staff-field';
  label.append(control);
  return label;
}

function facts(entries) {
  const list = node('dl');
  for (const [key, value] of entries) list.append(node('dt', key), node('dd', value));
  return list;
}

function cc(minorUnits) {
  const stored = BigInt(minorUnits);
  const magnitude = stored < 0n ? -stored : stored;
  const fraction = magnitude % 100n;
  return (stored < 0n ? '−' : '') + number.format(magnitude / 100n)
    + (fraction ? '.' + String(fraction).padStart(2, '0') : '') + ' CC';
}

function bookPicker(books) {
  const select = node('select');
  select.required = true;
  select.add(new Option('Choose a saved book', ''));
  books.forEach((book, index) => select.add(new Option(book.title + ' · ' + book.book_name, String(index))));
  if (books.length === 1) select.selectedIndex = 1;
  return select;
}

export function installIntercompanyReports(studio, context, signal) {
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
    status.setAttribute('role', 'status');
    dialog.className = 'binary-studio-staff';
    dialog.setAttribute('aria-label', title);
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

    const request = (operation, fields = {}) => context.files.request('intercompany-' + operation,
      {resource:'accounting', ...fields});
    const back = () => button('All intercompany reports', list);

    async function list() {
      const {trades, reports} = await request('list');
      body.replaceChildren(node('h3', 'Issued reports'));
      if (!reports.length) body.append(node('p', 'No issued reports for your shared books.'));
      for (const report of reports) {
        const card = node('article');
        card.append(node('h4', report.title), node('p', report.number + ' · Through ' + report.through),
          node('p', new Date(report.issued_at).toLocaleString()),
          button('Open issued report', async () => show(await request('open', {report:report.id}))));
        body.append(card);
      }
      body.append(node('h3', 'Trades ready to report'));
      if (!trades.length) body.append(node('p', 'No issued trades between companies whose books you can reconcile.'));
      for (const trade of trades) {
        const card = node('article');
        card.append(node('h4', trade.title), node('p', trade.number),
          button('Prepare group report', async () => prepare(await request('choices', {trade:trade.id}))));
        body.append(card);
      }
    }

    function prepare(trade) {
      const {sellerBooks, buyerBooks} = trade;
      body.replaceChildren(back(), node('h3', trade.title), node('p', trade.number));
      if (!sellerBooks.length || !buyerBooks.length) {
        body.append(node('p', 'Both companies need to share an Accounting book in CC. Ask the company manager to share it in Team projects.'));
        return;
      }
      const seller = bookPicker(sellerBooks), buyer = bookPicker(buyerBooks), through = node('input');
      through.type = 'date';
      through.required = true;
      through.max = through.value = new Date().toISOString().slice(0, 10);
      const form = node('form'), submit = node('button', 'Issue group report');
      const report = crypto.randomUUID();
      submit.type = 'submit';
      form.append(field(trade.seller + ' book', seller), field(trade.buyer + ' book', buyer), field('Through (UTC)', through), submit);
      form.addEventListener('submit', event => {
        event.preventDefault();
        const source = sellerBooks[Number(seller.value)], destination = buyerBooks[Number(buyer.value)];
        void run(async () => show(await request('publish', {
          trade:trade.id, report, through:through.value,
          sellerProject:source.project, sellerBook:source.member_book, sellerRevision:source.revision,
          buyerProject:destination.project, buyerBook:destination.member_book, buyerRevision:destination.revision,
        })));
      });
      body.append(node('p', 'Use the invoice number for the paired invoice journals and the Ledger transfer reference for the paired settlement journals.'), form);
    }

    function show(report) {
      const v = report.minorUnits;
      const settlement = node('section');
      settlement.append(node('h3', 'Ledger settlements'));
      if (!report.settlements.length) settlement.append(node('p', 'No matched payments through this cutoff.'));
      for (const payment of report.settlements) {
        const receipt = payment.receipt;
        settlement.append(facts([
          ['Ledger reference', receipt.reference], ['Principal', cc(BigInt(receipt.amount)*100n)],
          ['Fee paid to Treasury', cc(BigInt(receipt.fee)*100n)],
          ['Seller journal', payment.sellerJournal.id], ['Buyer journal', payment.buyerJournal.id],
        ]));
      }
      body.replaceChildren(back(), node('h3', report.title), node('p', 'Through ' + report.through + ' (UTC)'), facts([
        ['Issued invoice', report.invoice], ['Original amount', cc(v.invoice)], ['Matched principal', cc(v.paid)],
        [report.seller + ' receivable', cc(v.receivable)], [report.buyer + ' payable', cc(v.payable)],
        ['Receivable elimination (debit positive)', cc(v.eliminateReceivable)],
        ['Payable elimination (debit positive)', cc(v.eliminatePayable)],
        ['Group receivable', cc(v.groupReceivable)], ['Group payable', cc(v.groupPayable)],
        ['Treasury fee expense', cc(v.treasuryFee)],
      ]), settlement, node('h3', 'Original records'), facts([
        ['Item', report.sku], ['Received', report.acceptedQuantity + ' ' + report.stockUnit],
        ['Agreement revision', report.sources.agreement], ['Inspection revision', report.sources.inspection],
        ['Invoice revision', report.sources.invoice], ['Seller stock revision', report.sources.sellerStock],
        ['Buyer stock revision', report.sources.buyerStock], ['Seller book revision', report.sellerBook.revision],
        ['Buyer book revision', report.buyerBook.revision],
      ]), button('Download report with source references', () => {
        const url = URL.createObjectURL(new Blob([JSON.stringify(report, null, 2)+'\n'], {type:'application/json'}));
        const link = node('a');
        link.href = url;
        link.download = report.invoice + '-' + report.id + '.json';
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }));
    }

    void run(list);
  }
}
