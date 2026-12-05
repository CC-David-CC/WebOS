function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function field(label, control) {
  const wrapper = element('div');
  wrapper.className = 'vacant-field';
  const name = element('label', label);
  control.id = 'vacant-' + crypto.randomUUID();
  name.htmlFor = control.id;
  wrapper.append(name, control);
  return wrapper;
}

function choose(items, label, value, placeholder = 'Choose an option') {
  const select = element('select');
  select.add(new Option(placeholder, ''));
  for (const [index,item] of items.entries()) select.add(new Option(label(item), value(item,index)));
  if (items.length === 1) select.selectedIndex = 1;
  return select;
}

const conditions = {good:'Good', fair:'Fair', poor:'Poor', damaged:'Damaged'};
const areaKey = name => name.trim().toLowerCase();

export function installVacantProperty(studio, context, signal, manager) {
  const name = 'Vacant property checks';
  const launch = element('button', name);
  launch.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launch);
  launch.addEventListener('click', () => open(), {signal});
  const list = () => request('view', {manager});

  function request(operation, fields) {
    if (signal.aborted || !context.valid()) throw new DOMException('Session ended', 'AbortError');
    return context.files.request('vacant-' + operation, {resource:'property-management', ...fields})
      .then(response => response.result);
  }

  function open(visit) {
    if (signal.aborted || studio.element.querySelector('.binary-studio-vacant-checks')) return;
    const dialog = element('dialog');
    dialog.className = 'binary-studio-vacant-checks';
    dialog.setAttribute('aria-label', name);
    const body = element('section');
    const status = element('p');
    status.setAttribute('role', 'status');
    const close = element('button', 'Close');
    close.type = 'button';
    const end = () => dialog.close();
    close.onclick = end;
    dialog.append(element('h2', name), body, status, close);
    studio.element.append(dialog);
    dialog.showModal();
    signal.addEventListener('abort', end, {once:true});
    dialog.addEventListener('close', () => {
      signal.removeEventListener('abort', end);
      dialog.remove();
      if (!signal.aborted) launch.focus();
    }, {once:true});
    const drafts = new Map();

    async function query(operation, fields) {
      const response = await request(operation, fields);
      if (!dialog.open || signal.aborted) throw new DOMException('Session ended', 'AbortError');
      return response;
    }
    async function run(work) {
      if (!dialog.open || body.inert) return;
      body.inert = true;
      status.textContent = '';
      try { status.textContent = await work() ?? ''; }
      catch (error) {
        if (dialog.open && error.name !== 'AbortError') status.textContent = error.message;
      } finally { body.inert = false; }
    }
    function button(label, work) {
      const control = element('button', label);
      control.type = 'button';
      control.onclick = () => void run(work);
      return control;
    }
    function form(label, controls, work) {
      const node = element('form');
      const control = element('button', label);
      control.type = 'submit';
      node.append(...controls, control);
      node.onsubmit = event => { event.preventDefault(); void run(work); };
      return node;
    }

    async function overview() {
      const {businesses,checks} = await query('view', {manager});
      body.replaceChildren();
      if (manager && businesses.length) {
        const business = choose(businesses, row => row.name, row => row.id);
        business.required = true;
        body.append(form('Link a scheduled inspection', [field('Business', business)], () => configure(business.value)));
      }
      if (!checks.length) body.append(element('p', manager ? 'No vacant property checks have been linked.' : 'You have no assigned vacant property checks.'));
      for (const check of checks) {
        const entry = element('article');
        entry.append(element('h3', check.place), element('p', check.date + ' · ' + (check.propertyRevision ? 'Signed' : 'Scheduled')));
        if (!manager) entry.append(button(check.propertyRevision ? 'Review signed check' : 'Open check', () => inspect(check.id)));
        else {
          entry.append(element('p', 'Field worker: ' + check.worker), element('p', 'Owner: ' + check.recipient));
          if (check.assigned) entry.append(element('p', 'WO-' + check.assigned + ' assigned to ' + check.technician + '.'));
          if (check.offer) entry.append(element('p', 'Dated history sent. Delivery ' + check.offer));
          else if (check.propertyRevision) entry.append(button('Send dated history to owner', async () => {
            const result = await query('offer', {visit:check.id});
            await overview();
            return 'Sent through Records. Delivery ' + result.id + '.';
          }));
        }
        body.append(entry);
      }
    }

    async function configure(business) {
      const saved = studio.inspect();
      if (!saved.project || !saved.acceptedRevision || saved.dirty) throw Error('Save or open the Property Management project first.');
      const target = {business, project:saved.project, revision:saved.acceptedRevision};
      const {inspections,visits,technicians} = await query('options', target);
      const exit = button('Back to checks', overview);
      const dates = new Set(visits.map(row => row.date));
      const eligible = inspections.filter(row => dates.has(row.date));
      if (!eligible.length || !technicians.length) {
        body.replaceChildren(exit, element('p', 'Schedule a routine inspection with areas and assign a Field Service visit for the same date. Add a team member who can handle follow-up.'));
        return;
      }
      const inspection = choose(eligible, row => [row.date,row.place].join(' · '), (_,index) => String(index));
      inspection.required = true;
      const visitSelect = element('select');
      visitSelect.required = true;
      function showVisits() {
        const date = eligible[inspection.value]?.date;
        const linked = choose(visits.filter(row => row.date === date), row => row.title + ' · ' + row.workerName, row => row.id);
        const selected = linked.selectedIndex;
        visitSelect.replaceChildren(...linked.options);
        visitSelect.selectedIndex = selected;
      }
      inspection.onchange = showVisits;
      showVisits();
      const tech = choose(technicians, row => row.name, row => row.id);
      tech.required = true;
      const recipient = element('input');
      recipient.required = true;
      recipient.maxLength = 41;
      recipient.autocomplete = 'off';
      const controls = [field('Scheduled routine inspection', inspection), field('Assigned Field Service visit', visitSelect),
        field('Follow-up technician', tech), field('Property owner’s WebOS account ID', recipient)];
      body.replaceChildren(exit, form('Link this inspection', controls, async () => {
        const selected = eligible[inspection.value];
        await query('bind', {...target, book:selected.book, inspection:selected.id, visit:visitSelect.value,
          technician:tech.value, owner:recipient.value.trim()});
        await overview();
        return 'Inspection linked to the worker’s visit.';
      }));
    }

    async function inspect(id) {
      const check = await query('open', {visit:id});
      const date = check.previous?.date;
      body.replaceChildren(button('Back to checks', overview), element('h3', check.place), element('p', 'Visit on ' + check.date),
        element('p', date ? 'Compared with the visit on ' + date + '.' : 'No earlier completed inspection of this place.'));
      const prior = new Map((check.previous?.areas ?? []).map(row => [areaKey(row.name),row]));
      const inputs = check.current.map(area => {
        const card = element('article');
        const before = prior.get(areaKey(area.name));
        card.append(element('h4', area.name));
        if (date) card.append(element('p', 'Previous condition: ' + (conditions[before?.condition] ?? 'Unrated')));
        if (before?.notes) card.append(element('p', before.notes));
        if (check.completed) {
          card.append(element('p', 'Recorded condition: ' + conditions[area.condition]));
          if (area.notes) card.append(element('p', area.notes));
          body.append(card);
          return null;
        }
        const select = choose(Object.entries(conditions), ([,label]) => label, ([key]) => key, 'Choose a condition');
        select.required = true;
        select.value = area.condition ?? '';
        const notes = element('textarea');
        notes.rows = 2;
        notes.maxLength = 4000;
        notes.value = area.notes ?? '';
        card.append(field(area.name + ' condition', select), field(area.name + ' observation', notes));
        return {card, area, select, notes};
      });
      if (check.completed) {
        body.append(element('p', check.assigned ? 'WO-' + check.assigned + ' assigned to ' + check.technician + '.' : 'Signed. No follow-up assigned.'));
        return;
      }
      const follow = element('select');
      function followUpChoices() {
        const selected = follow.value;
        follow.replaceChildren(new Option('No follow-up needed', ''));
        for (const row of inputs) {
          if (['poor','damaged'].includes(row.select.value)) follow.add(new Option(row.area.name, row.area.name));
        }
        if ([...follow.options].some(option => option.value === selected)) follow.value = selected;
      }
      for (const row of inputs) row.select.onchange = followUpChoices;
      followUpChoices();
      const controls = [...inputs.map(row => row.card), field('Assign follow-up to ' + check.technician, follow)];
      body.append(form('Sign and finish visit', controls, async () => {
        const fields = {visit:id, revision:check.revision, fieldRevision:check.fieldRevision,
          areas:inputs.map(row => ({name:row.area.name, condition:row.select.value, notes:row.notes.value.trim()})),
          followUp:follow.value || null};
        const key = JSON.stringify(fields);
        if (!drafts.has(key)) drafts.set(key,crypto.randomUUID());
        const accepted = await query('submit', {...fields, requestId:drafts.get(key)});
        await inspect(id);
        return accepted.assigned ? 'Visit signed and WO-' + accepted.assigned + ' assigned.' : 'Visit signed.';
      }));
    }

    void run(() => visit ? inspect(visit) : overview());
  }

  return {open, list};
}
