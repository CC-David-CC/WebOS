const element = (tag, text) => {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
};

const label = (caption, control) => {
  const node = element('label', caption + ' ');
  control.setAttribute('aria-label', caption);
  node.append(control);
  return node;
};

function nativeBranches(doc) {
  return [doc.branch ?? {id:'root', name:'Default branch'}, ...(doc.branches ?? []).map(part => part.branch)];
}

async function confirmedBytes(edition) {
  const bytes = Uint8Array.from(atob(edition.data), character => character.charCodeAt(0));
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  const hex = Array.from(digest, value => value.toString(16).padStart(2, '0')).join('');
  if (bytes.length !== edition.bytes || hex !== edition.sha256) throw Error('The branch project differs from its recorded edition.');
  return bytes;
}

export async function installBranchWorkspace({app, context, signal, toolbar, inspect, openCopy, projectStore}) {
  const request = (operation, fields = {}) => {
    if (signal.aborted || !context.valid()) throw new DOMException('The account session ended.', 'AbortError');
    return context.files.request(operation, {resource:'branch-workspace', ...fields});
  };
  await request('locations', {app});
  if (signal.aborted || !context.valid()) return;

  let dialog;
  const launcher = element('button', 'Branch workspace');
  launcher.type = 'button';
  launcher.onclick = () => {
    if (dialog?.open) return;
    dialog = element('dialog');
    dialog.className = 'binary-studio-dialog';
    dialog.setAttribute('aria-label', 'Branch workspace');
    const body = element('section');
    const status = element('p');
    status.setAttribute('role', 'status');
    const close = element('button', 'Close');
    close.type = 'button';
    const end = () => { if (dialog.open) dialog.close(); };
    close.onclick = end;
    dialog.append(element('h2', 'Branch workspace'), status, body, close);
    toolbar.parentElement.append(dialog);
    signal.addEventListener('abort', end, {once:true});
    dialog.addEventListener('close', () => {
      signal.removeEventListener('abort', end);
      dialog.remove();
      launcher.focus();
    }, {once:true});
    dialog.showModal();

    const panel = dialog;
    let busy = false, branch;
    let pendingPublication, pendingOrder;
    async function run(action) {
      if (busy || !panel.open || signal.aborted) return;
      status.textContent = '';
      busy = true;
      body.inert = true;
      try { await action(); }
      catch (error) {
        if (panel.open && error.name !== 'AbortError') {
          status.textContent = error.status === 409 ? 'The branch record changed. Reopen the current edition before continuing.' : error.message;
        }
      } finally {
        body.inert = false;
        busy = false;
      }
    }

    const button = (caption, action) => {
      const node = element('button', caption);
      node.type = 'button';
      node.onclick = () => void run(action);
      return node;
    };
    const address = () => ({business:branch.business, scope:branch.scope});
    async function locations() {
      const {branches} = await request('locations', {app});
      body.replaceChildren();
      if (!branches.length) body.append(element('p', 'No branches are assigned to this account.'));
      for (const item of branches) body.append(button(item.company + ' · ' + item.name, async () => {
        branch = item;
        await showBranch();
      }));
    }

    async function read(edition) {
      const receipt = await request('read', {...address(), app, edition});
      if (edition !== receipt.id || receipt.scope !== branch.scope) throw Error('The saved edition belongs to another branch.');
      return confirmedBytes(receipt);
    }

    async function openEdition(row, edition = row.id) {
      const bytes = await read(edition);
      if (panel.open && await openCopy(row.title, bytes)) panel.close();
    }

    function older(container, rows, load, draw, id) {
      if (rows.length < 50) return;
      const more = button('Earlier entries', async () => {
        const page = await load(rows.at(-1)[id]);
        more.remove();
        page.forEach(row => container.append(draw(row)));
        older(container, page, load, draw, id);
      });
      container.append(more);
    }

    async function showBranch() {
      const loadEditions = async before => (await request('editions', {...address(), app, before})).editions;
      const editions = await loadEditions(null);
      const current = editions[0];
      body.replaceChildren(button('All branches', locations), element('h3', branch.name),
        element('p', 'Branch reference ' + branch.scope));
      const saved = inspect();
      if (branch.canPublish && saved.project && saved.acceptedRevision && !saved.dirty) {
        body.append(button('Publish saved project', () => reviewPublication(saved, current)));
      } else if (branch.canPublish) {
        body.append(element('p', 'Save the project in this app to publish it to this branch.'));
      }
      const history = element('section');
      history.append(element('h4', 'Published projects'));
      const drawEdition = row => button(row.title + ' · Edition ' + row.edition, () => openEdition(row));
      if (!editions.length) history.append(element('p', 'No published projects.'));
      editions.forEach(row => history.append(drawEdition(row)));
      older(history, editions, loadEditions, drawEdition, 'edition');
      body.append(history);
      if (app !== 'field-service') return;
      const loadOrders = async before => (await request('orders', {...address(), before})).orders;
      const orders = await loadOrders(null);
      const ledger = element('section');
      ledger.append(element('h4', 'Accepted orders'));
      const drawOrder = row => {
        const record = element('article');
        record.append(element('p', (row.number ? '#' + row.number + ' · ' : '') + row.title),
          element('p', 'Accepted ' + new Date(row.at).toLocaleString()),
          button('Open original order project', () => openEdition(row, row.projectEdition)));
        return record;
      };
      if (!orders.length) ledger.append(element('p', 'No orders accepted.'));
      orders.forEach(row => ledger.append(drawOrder(row)));
      older(ledger, orders, loadOrders, drawOrder, 'ordinal');
      if (current && branch.canPublish) body.append(button('Accept an order', () => reviewOrder(current)));
      body.append(ledger);
    }

    async function reviewPublication(saved, current) {
      const selection = element('select');
      if (app === 'field-service') {
        const original = await projectStore.open(context.files, saved.project, saved.acceptedRevision);
        const doc = JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(original.data));
        for (const part of nativeBranches(doc)) selection.add(new Option(part.name, part.id));
      }
      body.replaceChildren(button('Back to branch', showBranch), element('h3', 'Publish to ' + branch.name),
        element('p', saved.title), element('p', 'Branch managers can open the published project.'));
      if (app === 'field-service') body.append(label('Field Service branch', selection));
      body.append(button('Confirm publication', async () => {
        const live = inspect();
        if (live.dirty || live.project !== saved.project || live.acceptedRevision !== saved.acceptedRevision) {
          throw Error('Reopen the saved project before publishing.');
        }
        const fields = {...address(), app, project:saved.project, revision:saved.acceptedRevision,
          nativeBranch:selection.value, previous:current?.id ?? null};
        const key = JSON.stringify(fields);
        if (key !== pendingPublication?.key) pendingPublication = {key, reference:crypto.randomUUID()};
        await request('publish', {...fields, reference:pendingPublication.reference});
        pendingPublication = null;
        await showBranch();
        status.textContent = 'Branch project published.';
      }));
    }

    async function reviewOrder(current) {
      const data = await read(current.id);
      const doc = JSON.parse(new TextDecoder('utf-8', {fatal:true}).decode(data));
      const selection = element('select');
      for (const job of doc.backup.collections.jobs.filter(item => !item.archived)) {
        selection.add(new Option((job.number ? '#' + job.number + ' · ' : '') + job.title, job.id));
      }
      body.replaceChildren(button('Back to branch', showBranch), element('h3', 'Accept an order'));
      if (!selection.options.length) {
        body.append(element('p', 'No open orders in this project.'));
        return;
      }
      body.append(label('Order', selection), button('Confirm order', async () => {
        const fields = {...address(), edition:current.id, job:selection.value};
        const key = JSON.stringify(fields);
        if (key !== pendingOrder?.key) pendingOrder = {key, reference:crypto.randomUUID()};
        await request('accept-order', {...fields, reference:pendingOrder.reference});
        pendingOrder = null;
        await showBranch();
        status.textContent = 'Order accepted for ' + branch.name + '.';
      }));
    }
    void run(locations);
  };
  toolbar.append(launcher);
}
