const laneTitle = {
  hiring: 'Staff placements',
  contracts: 'Employment terms',
  'asset-register': 'Staff equipment',
  shifts: 'Staff assignments',
};

function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function button(text, action) {
  const el = element('button', text);
  el.type = 'button';
  el.onclick = action;
  return el;
}

function field(text, control) {
  const label = element('label', text);
  label.className = 'staff-field';
  label.append(control);
  return label;
}

function choices(items) {
  const select = element('select');
  select.required = true;
  replaceChoices(select, items);
  return select;
}

function replaceChoices(select, items) {
  select.replaceChildren(new Option('Choose an option', ''));
  for (const item of items) {
    select.add(new Option(item.label, Array.isArray(item.id) ? JSON.stringify(item.id) : item.id));
  }
}

function form(title, controls, action) {
  const el = element('form');
  el.append(...controls);
  const submit = element('button', title);
  submit.type = 'submit';
  el.append(submit);
  el.onsubmit = event => {
    event.preventDefault();
    action();
  };
  return el;
}

function panel(title, ...children) {
  const article = element('article');
  article.append(element('h3', title), ...children);
  return article;
}

function note(prompt) {
  const input = element('textarea');
  input.required = true;
  input.maxLength = 500;
  return [input, field(prompt, input)];
}

function facts(pairs) {
  const list = element('dl');
  for (const [term, value] of pairs) list.append(element('dt', term), element('dd', value));
  return list;
}

export function installStaffPlacement(studio, context, signal, lane, pdfTools = null) {
  const title = laneTitle[lane];
  const launch = button(title, open);
  studio.element.querySelector('.binary-studio-tools').append(launch);

  function open() {
    if (signal.aborted || !context.valid() || studio.element.querySelector('dialog[open]')) return;
    const dialog = element('dialog');
    dialog.className = 'binary-studio-staff';
    dialog.setAttribute('aria-label', title);
    const header = element('header'), top = element('div'), body = element('section'), status = element('p');
    const dismiss = () => { if (dialog.open) dialog.close(); };
    top.append(element('h2', title), button('Close', dismiss));
    status.setAttribute('role', 'status');
    header.append(top, status);
    dialog.append(header, body);
    studio.element.append(dialog);
    dialog.showModal();

    let pdf, busy = false;
    const targets = new Map();
    signal.addEventListener('abort', dismiss, {once:true});
    dialog.addEventListener('close', () => {
      signal.removeEventListener('abort', dismiss);
      if (pdf) void pdfTools.closePdf(pdf);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    }, {once:true});

    function check() {
      if (!dialog.open || signal.aborted || !context.valid()) throw new DOMException('Staff panel closed.', 'AbortError');
    }
    async function request(resource, operation, data) {
      check();
      const result = await context.files.request(operation, {resource, ...data});
      check();
      return result;
    }
    function tell(error) {
      if (error.name !== 'AbortError') status.textContent = error.message;
    }
    const get = (operation, data = {}) => request('hiring', 'staff-' + operation, data);
    async function write(operation, data) {
      const key = JSON.stringify([operation, data]);
      if (!targets.has(key)) targets.set(key, crypto.randomUUID());
      return get(operation, {...data, target:targets.get(key)});
    }
    async function show(action) {
      if (busy) return;
      busy = true;
      body.inert = true;
      status.textContent = '';
      try { await action(); }
      catch (error) { tell(error); }
      finally { busy = false; body.inert = false; }
    }

    async function list() {
      if (pdf) { await pdfTools.closePdf(pdf); pdf = null; }
      const [placements, businesses] = await Promise.all([
        get('list'), lane === 'hiring' ? get('catalog') : [],
      ]);
      body.replaceChildren();
      if (businesses.length) body.append(button('New staff placement', () => show(() => setup(businesses))));
      if (!placements.length) body.append(element('p', 'No staff placements yet.'));
      for (const row of placements) {
        body.append(panel(row.person, element('p', [row.site, row.title, row.released ? 'Released' : ''].filter(Boolean).join(' · ')),
          button('Open ' + row.title, () => show(() => detail(row.id)))));
      }
    }

    async function projects(source) {
      const items = [];
      let after = null;
      do {
        const response = await request(source, 'project-list', {after});
        items.push(...response.projects);
        after = response.next;
      } while (after);
      return items;
    }

    async function sourceField(source, projectLabel, selectionLabel) {
      const saved = await projects(source);
      const project = choices(saved.map(p => ({id:p.id, label:p.title})));
      const selection = choices([]);
      selection.disabled = true;
      project.onchange = () => {
        const id = project.value;
        const selected = saved.find(p => p.id === id);
        replaceChoices(selection, []);
        selection.disabled = true;
        if (!selected) return;
        get('options', {source, project:id, revision:selected.acceptedRevision}).then(rows => {
          if (project.value === id) {
            replaceChoices(selection, rows);
            selection.disabled = false;
          }
        }).catch(tell);
      };
      return {
        fields:[field(projectLabel, project), field(selectionLabel, selection)],
        selected() {
          const row = saved.find(p => p.id === project.value);
          if (!row || !selection.value) throw Error('Choose the saved record in each application.');
          return [row.id, row.acceptedRevision, selection.value];
        },
      };
    }

    async function setup(businesses) {
      const business = choices(businesses);
      const site = choices([]), worker = choices([]);
      business.onchange = () => {
        const company = businesses.find(b => b.id === business.value);
        replaceChoices(site, company?.sites ?? []);
        replaceChoices(worker, company?.workers ?? []);
      };
      const [hiring, contracts, assets, shifts] = await Promise.all([
        sourceField('hiring', 'Hiring project', 'Candidate'),
        sourceField('contracts', 'Contracts project', 'Employment PDF'),
        sourceField('asset-register', 'Asset Register project', 'Registered equipment site'),
        sourceField('shifts', 'Shifts roster', 'Roster site and employee'),
      ]);
      body.replaceChildren(button('Back', () => show(list)),
        form('Prepare employment terms', [
          field('Business', business), field('Business site', site), field('Worker account', worker),
          ...hiring.fields, ...contracts.fields, ...assets.fields, ...shifts.fields,
        ], () => show(async () => {
          const [hiringProject, hiringRevision, candidate] = hiring.selected();
          const [contractsProject, contractsRevision, contractAttachment] = contracts.selected();
          const [contract, document] = JSON.parse(contractAttachment);
          const [assetProject, assetRevision, assetSite] = assets.selected();
          const [shiftsProject, shiftsRevision, siteAndWorker] = shifts.selected();
          const [rosterSite, employee] = JSON.parse(siteAndWorker);
          const result = await write('create', {business:business.value, site:site.value, worker:worker.value,
            hiringProject, hiringRevision, candidate, contractsProject, contractsRevision, contract, document,
            assetProject, assetRevision, assetSite, shiftsProject, shiftsRevision, rosterSite, employee});
          await detail(result.id);
          status.textContent = 'The employer and worker can review the exact PDF in Contracts.';
        })));
    }

    async function detail(placement) {
      if (pdf) { await pdfTools.closePdf(pdf); pdf = null; }
      const row = await get('open', {placement});
      const state = row.releasedAt ? 'Released' : row.departureAt ? 'Departure open'
        : row.signed ? 'Terms accepted by both parties' : 'Awaiting employment signatures';
      body.replaceChildren(button('Back', () => show(list)),
        panel(row.title, facts([['Worker', row.person], ['Role', row.job], ['Site', row.site], ['Placement', state],
          ['Site access', row.departureAt ? 'Revoked' : row.access ? 'Active' : 'Awaiting issue']])));
      if (lane === 'contracts' && row.terms && pdfTools) terms(row);
      if (lane === 'asset-register') equipment(row);
      if (lane === 'shifts' || lane === 'hiring') assignment(row);
      if (lane === 'hiring' && row.role !== 'worker') departure(row);
    }

    function terms(row) {
      const terms = row.terms;
      const block = panel('Employment PDF', facts([['Accepted project revision', terms.revision], ['PDF SHA-256', terms.sha256]]));
      if (terms.myDecision) block.append(element('p', 'Your decision was recorded.'));
      if (terms.declined) block.append(element('p', 'The terms were declined.'));
      block.append(button('Review employment PDF', () => show(async () => {
        const reply = await get('pdf', {placement:row.id, sha256:terms.sha256});
        const bytes = Uint8Array.from(atob(reply.data), char => char.charCodeAt(0));
        const hashed = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
        const digest = Array.from(hashed, byte => byte.toString(16).padStart(2, '0')).join('');
        if (digest !== terms.sha256) throw Error('The PDF bytes differ from the accepted edition.');
        if (pdf) await pdfTools.closePdf(pdf);
        const blob = new Blob([bytes], {type:'application/pdf'});
        const recorded = await pdfTools.openPdf(blob, pdfTools.baseURL);
        try { check(); } catch (error) { await pdfTools.closePdf(recorded); throw error; }
        pdf = recorded;
        const canvas = element('canvas'), label = element('p');
        const preview = element('div');
        preview.className = 'staff-preview';
        let page = 1;
        const prior = button('Previous page', () => show(async () => { page--; await render(); }));
        const next = button('Next page', () => show(async () => { page++; await render(); }));
        async function render() {
          await pdfTools.renderPdfPage(pdf, page, {canvas});
          label.textContent = 'Page ' + page + ' of ' + pdf.numPages;
          prior.disabled = page === 1;
          next.disabled = page === pdf.numPages;
        }
        await render();
        preview.append(label, canvas, prior, next, button('Download PDF', () => {
          const url = URL.createObjectURL(blob);
          const link = element('a');
          link.href = url;
          link.download = row.title.replaceAll(/[\\/:*?"<>|]/g, '-') + '.pdf';
          link.click();
          setTimeout(() => URL.revokeObjectURL(url), 1000);
        }));
        if (!terms.myDecision && !terms.declined && !row.departureAt) {
          for (const [caption, decision] of [['Accept these exact terms', 'accept'], ['Decline these terms', 'decline']]) {
            preview.append(button(caption, () => show(async () => {
              await get('sign', {placement:row.id, revision:terms.revision, sha256:terms.sha256, decision});
              await detail(row.id);
              status.textContent = 'Employment decision saved.';
            })));
          }
        }
        block.querySelector('.staff-preview')?.remove();
        block.append(preview);
      })));
      body.append(block);
    }

    function equipment(row) {
      const block = panel('Site access item and equipment');
      for (const item of row.assets) {
        const summary = [item.label, item.serial, item.returned ? 'Returned' : 'Issued'].filter(Boolean).join(' · ');
        block.append(element('p', summary));
        if (row.role !== 'worker' && row.departureAt && !item.returned && row.assetRevision) {
          const condition = choices(['Good', 'Fair', 'Damaged'].map(value => ({id:value, label:value})));
          const [input, caption] = note('Return receipt note for ' + item.label);
          block.append(form('Record return of ' + item.label, [field('Condition of ' + item.label, condition), caption],
            () => show(async () => {
              await write('return', {placement:row.id, revision:row.assetRevision, purpose:item.purpose,
                condition:condition.value, note:input.value});
              await detail(row.id);
              status.textContent = 'Return saved in Asset Register.';
            })));
        }
      }
      if (row.role !== 'worker' && row.available.length) {
        const items = row.available.map(item => ({id:item.id, label:[item.label, item.serial].filter(Boolean).join(' · ')}));
        const access = choices(items), equipment = choices(items);
        block.append(form('Issue site access and equipment', [field('Site key or badge', access), field('Equipment', equipment)],
          () => show(async () => {
            await write('issue', {placement:row.id, revision:row.assetRevision, access:access.value, equipment:equipment.value});
            await detail(row.id);
            status.textContent = 'Site access and equipment issued in Asset Register.';
          })));
      }
      body.append(block);
    }

    function assignment(row) {
      const list = element('ul');
      for (const shift of row.shifts) {
        list.append(element('li', [shift.day, shift.start + '–' + shift.end, shift.zone, shift.outcome].filter(Boolean).join(' · ')));
      }
      body.append(panel('Shifts', row.shifts.length ? list : element('p', 'No assignments to show.')));
    }

    function departure(row) {
      const history = element('ul');
      for (const entry of row.history) {
        history.append(element('li', [entry.action, entry.note, entry.revision].filter(Boolean).join(' · ')));
      }
      const block = panel('Departure');
      if (row.history.length) block.append(history);
      if (!row.departureAt && row.rosterRevision) {
        const [input, caption] = note('Departure reason');
        block.append(form('Revoke access and reconcile shifts', [caption], () => show(async () => {
          await write('depart', {placement:row.id, revision:row.rosterRevision, note:input.value});
          await detail(row.id);
          status.textContent = 'Site access revoked. Open shifts are ready for reassignment.';
        })));
      } else if (!row.releasedAt) {
        const outstanding = row.assets.filter(item => !item.returned);
        if (outstanding.length) {
          block.append(element('p', 'Outstanding property · ' + outstanding.map(item => item.label).join(', ')));
        } else {
          const [input, caption] = note('Release note');
          block.append(form('Sign staff release', [caption], () => show(async () => {
            await write('release', {placement:row.id, note:input.value});
            await detail(row.id);
            status.textContent = 'Staff release signed.';
          })));
        }
      }
      body.append(block);
    }

    void show(list);
  }
}
