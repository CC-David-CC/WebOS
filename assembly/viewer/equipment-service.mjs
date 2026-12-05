function element(tag, text) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  return node;
}

function field(title, input) {
  const wrapper = element('div');
  wrapper.className = 'equipment-service-field';
  const label = element('label', title);
  input.id = 'service-' + crypto.randomUUID();
  label.htmlFor = input.id;
  wrapper.append(label,input);
  return wrapper;
}

function choose(items, title, value) {
  const input = element('select');
  input.add(new Option('Choose an option',''));
  for (const item of items) input.add(new Option(title(item), value(item)));
  if (items.length === 1) input.selectedIndex = 1;
  input.required = true;
  return input;
}

function text(max, required = false, multiline = false) {
  const input = element(multiline ? 'textarea' : 'input');
  input.maxLength = max;
  input.required = required;
  if (multiline) input.rows = 3;
  return input;
}

function date() {
  const input = element('input');
  input.type = 'date';
  input.required = true;
  return input;
}

const equipmentLabel = equipment => [equipment.name,equipment.serial,equipment.location].filter(Boolean).join(' · ');

export function installEquipmentService(studio, context, signal, manager) {
  const name = 'Equipment service';
  const launcher = element('button', name);
  launcher.type = 'button';
  studio.element.querySelector('.binary-studio-tools').append(launcher);
  launcher.addEventListener('click', () => open(), {signal});

  async function request(operation, data) {
    if (signal.aborted || !context.valid()) throw new DOMException('Account session ended.', 'AbortError');
    return context.files.request('service-' + operation, {resource:'asset-register', ...data});
  }

  function open(plan) {
    if (signal.aborted || studio.element.querySelector('.binary-studio-equipment-service')) return;
    const modal = element('dialog');
    const body = element('section');
    const status = element('p');
    const close = element('button', 'Close');
    status.setAttribute('role','status');
    modal.className = 'binary-studio-equipment-service';
    modal.setAttribute('aria-label', name);
    close.type = 'button';
    const end = () => modal.close();
    close.onclick = end;
    modal.append(element('h2',name),body,status,close);
    studio.element.append(modal);
    modal.showModal();
    signal.addEventListener('abort',end,{once:true});
    modal.addEventListener('close',() => {
      signal.removeEventListener('abort',end);
      modal.remove();
      if (!signal.aborted) launcher.focus();
    },{once:true});

    const pending = new Map();
    function nonce(payload) {
      const signature = JSON.stringify(payload);
      if (!pending.has(signature)) pending.set(signature,crypto.randomUUID());
      return pending.get(signature);
    }
    async function query(operation, data) {
      const result = await request(operation,data);
      if (!modal.open || signal.aborted || !context.valid()) throw new DOMException('Account session ended.', 'AbortError');
      return result;
    }
    async function run(work) {
      if (body.inert || !modal.open) return;
      body.inert = true;
      status.textContent = '';
      try { status.textContent = await work() ?? ''; }
      catch (error) {
        if (modal.open && error.name !== 'AbortError') status.textContent = error.message;
      } finally { body.inert = false; }
    }
    function button(label, work) {
      const input = element('button',label);
      input.type = 'button';
      input.onclick = () => void run(work);
      return input;
    }
    function form(label, children, work) {
      const view = element('form');
      const submit = element('button',label);
      submit.type = 'submit';
      view.append(...children,submit);
      view.onsubmit = event => {
        event.preventDefault();
        void run(work);
      };
      return view;
    }

    async function overview() {
      const {canManage,schedules} = await query('list',{manager});
      body.replaceChildren();
      if (canManage) body.append(button('Schedule equipment service',setup));
      if (!schedules.length) body.append(element('p',manager ? 'No service schedules have been created.' : 'You have no current equipment service assignments.'));
      for (const row of schedules) {
        const card = element('article');
        card.append(element('h3',row.name),element('p',[row.serial,row.site,row.location].filter(Boolean).join(' · ')),
          element('p',(row.overdue ? 'Overdue since ' : 'Next service due ') + row.nextDue),
          button('Open service history',() => show(row.id)));
        body.append(card);
      }
    }

    async function setup() {
      const saved = studio.inspect();
      if (!saved.project || !saved.acceptedRevision || saved.dirty) throw Error('Open and save the Asset Register project containing this equipment.');
      const source = {project:saved.project,revision:saved.acceptedRevision};
      const choices = await query('options',source);
      const back = button('Back to schedules',overview);
      if (!choices.equipment.length || !choices.teams.length) {
        body.replaceChildren(back,element('p','Choose a register with active equipment and a business you manage.'));
        return;
      }
      const team = choose(choices.teams,item => item.name,item => item.id);
      const equipment = choose(choices.equipment,equipmentLabel,item => item.id);
      const first = date();
      body.replaceChildren(back,form('Save service schedule',[
        field('Business',team),field('Equipment',equipment),field('First service due',first)
      ],async () => {
        const values = {...source,business:team.value,equipment:equipment.value,due:first.value};
        const result = await query('start',{...values,plan:nonce(values)});
        await show(result.id);
        return 'Service schedule saved.';
      }));
    }

    async function assign(schedule) {
      const choices = await query('visit-choices',{plan:schedule.id});
      const back = button('Back to service history',() => show(schedule.id));
      if (!choices.length) {
        body.replaceChildren(back,element('p','Schedule and assign a visit to a technician in Field Service first.'));
        return;
      }
      const visit = choose(choices,row => [row.date,row.start,row.title,row.workerName].filter(Boolean).join(' · '),row => row.id);
      const scope = text(200,true);
      body.replaceChildren(back,form('Link service visit',[
        field('Assigned Field Service visit',visit),field('Scheduled service work',scope)
      ],async () => {
        await query('assign',{plan:schedule.id,visit:visit.value,scope:scope.value.trim()});
        await show(schedule.id);
        return 'Service visit linked.';
      }));
    }

    async function show(id) {
      const schedule = await query('open',{plan:id});
      const asset = schedule.equipment;
      body.replaceChildren(button('Back to schedules',overview),element('h3',asset.name),
        element('p',[asset.serial,asset.site,asset.location].filter(Boolean).join(' · ')),
        element('p',(schedule.overdue ? 'Overdue since ' : 'Next service due ') + schedule.nextDue));
      if (!schedule.active) body.append(element('p','This equipment is no longer active in the register.'));
      const visit = schedule.current;
      if (visit) {
        const stage = visit.signed ? 'Signed' : visit.retired ? 'Assignment ended' : 'Assigned';
        body.append(element('p',stage + ' · ' + visit.day + ' · ' + visit.worker),element('p',visit.scope));
      }
      if (schedule.active && schedule.role==='custodian' && (!visit || visit.signed || visit.retired)) {
        body.append(button('Assign a Field Service visit',() => assign(schedule)));
      }
      if (schedule.active && visit?.fieldRevision) body.append(button('Record service visit',() => report(schedule)));
      const defects = element('article');
      defects.append(element('h3','Deferred defects'));
      if (!schedule.defects.length) defects.append(element('p','No deferred defects.'));
      for (const defect of schedule.defects) defects.append(element('p',(defect.resolved ? 'Resolved: ' : '') + defect.description));
      body.append(defects,element('h3','Service history'));
      if (!schedule.history.length) body.append(element('p','No service visits have been signed.'));
      for (const record of schedule.history) {
        const entry = element('article');
        entry.append(element('h4',record.day + ' · ' + record.worker),element('p',record.performed),
          element('p','Next service due ' + record.nextDue),element('p','Field Service revision ' + record.fieldRevision));
        const parts = element('ul');
        for (const part of record.parts) parts.append(element('li',part.name + ' · ' + part.quantity + ' ' + part.unit));
        if (parts.childElementCount) entry.append(parts);
        body.append(entry);
      }
    }

    function report(schedule) {
      const visit = schedule.current;
      const work = text(4000,true,true);
      const deferred = text(12000,false,true);
      const next = date();
      const parts = [];
      const material = element('section');
      function addPart() {
        const group = element('article');
        const name = text(120,true);
        const qty = element('input');
        qty.type='number';qty.min='0.001';qty.max='100000';qty.step='any';qty.required=true;qty.inputMode='decimal';
        const unit = text(30,true);
        unit.value = 'each';
        const row = {name,qty,unit};
        parts.push(row);
        group.append(field('Part',name),field('Quantity',qty),field('Unit',unit),button('Remove part',() => {
          parts.splice(parts.indexOf(row),1);
          group.remove();
        }));
        material.append(group);
        name.focus();
      }
      const pendingDefects = schedule.defects.filter(row => !row.resolved).map(row => {
        const input = element('input');
        input.type = 'checkbox';
        return {id:row.id,input,field:field('Resolved: ' + row.description,input)};
      });
      body.replaceChildren(button('Back to service history',() => show(schedule.id)),
        element('h3','Record service visit'),element('p',equipmentLabel(schedule.equipment)),element('p',visit.scope),
        form('Sign equipment service',[
          field('Work completed',work),element('h4','Parts used'),material,button('Add a part',addPart),
          ...pendingDefects.map(row => row.field),field('New deferred defects',deferred),
          element('p','Enter one deferred defect per line.'),field('Next service due',next)
        ],async () => {
          if (next.value<=visit.day) throw Error('Choose a next due date after the service visit.');
          const values = {plan:schedule.id,visit:visit.id,revision:visit.fieldRevision,work:work.value.trim(),
            parts:parts.map(row => ({name:row.name.value.trim(),quantity:row.qty.valueAsNumber,unit:row.unit.value.trim()})),
            deferred:deferred.value.split('\n').map(line => line.trim()).filter(Boolean),
            resolved:pendingDefects.filter(row => row.input.checked).map(row => row.id),nextDue:next.value};
          await query('submit',{...values,requestId:nonce(values)});
          await show(schedule.id);
          return 'Equipment service signed.';
        }));
    }

    void run(() => plan ? show(plan) : overview());
  }

  return {open, list:() => request('list',{manager})};
}
