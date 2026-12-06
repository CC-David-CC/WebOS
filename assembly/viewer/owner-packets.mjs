const title = 'Owner packets';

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

function input(type, value) {
  const control = node('input');
  control.type = type;
  control.value = value;
  control.required = true;
  return control;
}

function selector(items, label, prompt) {
  const control = node('select');
  if (prompt) control.add(new Option(prompt, ''));
  items.forEach((item, index) => control.add(new Option(label(item), String(index))));
  return {control, current: () => control.value === '' ? null : items[Number(control.value)]};
}

export function installOwnerPackets(studio, context, signal) {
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
      context.files.request('owner-packet-'+operation, {resource:'accounting', ...fields});

    async function run(action) {
      if (!dialog.open || body.inert || signal.aborted || !context.valid()) return;
      body.inert = true;
      status.textContent = '';
      try { await action(); }
      catch (error) { if (dialog.open) status.textContent = error.message; }
      finally { body.inert = false; }
    }

    function action(text, callback) {
      const control = node('button', text);
      control.type = 'button';
      control.onclick = () => void run(callback);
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

    const back = () => action('All owner packets', list);

    async function list() {
      const [published, books] = await Promise.all([request('list'), request('options')]);
      const eligible = books.filter(book => book.owners.length);
      body.replaceChildren(node('h3', 'Issued packets'));
      if (!published.length) body.append(node('p', 'No issued owner packets.'));
      for (const packet of published) {
        const row = node('article');
        row.append(node('h4', packet.title), node('p', packet.company+' · '+packet.starts+' through '+packet.through),
          action('Open packet', async () => show(await request('read', {id:packet.id}))));
        body.append(row);
      }
      if (eligible.length) body.prepend(action('New owner packet', () => chooseBook(eligible)));
      else body.append(node('p', 'To issue a packet, close the books in Accounting Settings and save the shared original.'));
    }

    function chooseBook(books) {
      const {control,current} = selector(books, book =>
        [book.company, book.title, ...(book.book === '@primary' ? [] : [book.book_name]),
          book.currency, 'Closed through '+book.closed].join(' · '));
      body.replaceChildren(back(), form('Choose closed book', [field('Closed company book', control)],
        () => configure(current())));
    }

    function configure(book) {
      const owner = selector(book.owners, owner => owner.name);
      const property = selector(book.properties, property => property.name, 'All properties in this book');
      const caption = input('text', (book.company+' · Owner packet').slice(0, 120));
      caption.maxLength = 120;
      const start = input('date', book.closed.slice(0, 7)+'-01'), cutoff = input('date', book.closed);
      start.max = cutoff.max = book.closed;
      const id = crypto.randomUUID();
      body.replaceChildren(back(), node('h3', book.title), node('p', 'Accepted revision '+book.revision),
        form('Issue owner packet', [field('Packet name', caption), field('Company owner', owner.control),
          field('Period starts (UTC)', start), field('Period ends (UTC)', cutoff),
          field('Property', property.control)], async () => {
          const packet = await request('issue', {id, business:book.business, project:book.project,
            revision:book.revision, book:book.book, owner:owner.current().subject, title:caption.value.trim(),
            starts:start.value, through:cutoff.value, property:property.current()?.id ?? null});
          await show(packet);
        }));
    }

    async function show(packet) {
      const file = await request('content', {id:packet.id});
      if (!dialog.open || !context.valid()) return;
      const bytes = Uint8Array.from(atob(file.data), character => character.charCodeAt(0));
      const text = new TextDecoder().decode(bytes);
      const preview = node('pre', text);
      preview.style.whiteSpace = 'pre-wrap';
      preview.style.overflowWrap = 'anywhere';
      body.replaceChildren(back(), node('h3', packet.title));
      if (packet.delivery) body.append(node('p', 'Addressed to '+packet.owner+' in Records → Document exchange.'));
      body.append(action('Download packet', () => {
        const url = URL.createObjectURL(new Blob([bytes], {type:'text/plain;charset=utf-8'}));
        const link = node('a');
        link.href = url;
        link.download = file.name;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }), preview);
    }

    void run(list);
  }
}
