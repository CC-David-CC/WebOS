// The same desk opens inside both editors, including older workspace styles.
const deskStyle = `
dialog.binary-studio-staff[data-agency-desk] {
  line-height: 1.4;
  scroll-padding-top: 1rem;
}
dialog[data-agency-desk] > header {
  padding: .85rem 1rem;
  position: static;
}
dialog[data-agency-desk] nav {
  display: flex;
  align-items: end;
  flex-wrap: wrap;
  gap: .55rem;
  margin-top: .65rem;
}
dialog[data-agency-desk] label {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: .25rem;
  min-width: 0;
}
dialog[data-agency-desk] nav label { flex: 1 1 15rem; }
dialog[data-agency-desk] :is(button, select, input, textarea) {
  box-sizing: border-box;
  font: inherit;
  padding: .45rem .65rem;
  min-height: 44px;
  min-width: min(44px, 100%);
  max-width: 100%;
  overflow-wrap: anywhere;
}
dialog[data-agency-desk] output:not(:empty) {
  display: block;
  margin-top: .65rem;
}
dialog[data-agency-desk] :is(button, select, input, textarea):focus-visible {
  outline: 2px solid currentColor;
  outline-offset: 2px;
}
@media (max-width: 35rem) {
  dialog[data-agency-desk] nav label { flex-basis: 100%; }
  dialog[data-agency-desk] nav button { flex: 1 1 auto; }
}
`;

function el(tag,text) {
  const node=document.createElement(tag);
  if (text!==undefined) node.textContent=text;
  return node;
}
export function field(label,name,options) {
  let control;
  if (Array.isArray(options)) {
    control=el('select');
    control.append(new Option('Choose…',''));
    for (const [value,title] of options) control.append(new Option(title,value));
    if (options.length===1) control.value=options[0][0];
  } else {
    control=el('input');
    control.type=options||'text';
    control.maxLength=1000;
  }
  control.required=true;control.name=name;
  const labelEl=el('label',label);
  labelEl.append(control);
  return labelEl;
}
export function installAgencyDesk(view,context,signal,spec) {
  if (signal.aborted || !context.valid()) return;
  const open=el('button',spec.title);
  open.type='button';
  view.element.querySelector('.binary-studio-tools').append(open);
  open.onclick=async()=>{
    if (signal.aborted || !context.valid() || view.element.querySelector('dialog[open]')) return;
    const dialog=el('dialog'), body=el('section'), status=el('output'), top=el('nav');
    dialog.setAttribute('aria-label',spec.title);dialog.className='binary-studio-staff';
    const close=el('button','Close'),refresh=el('button','Refresh');
    close.onclick=()=>dialog.close();
    const header=el('header');
    dialog.setAttribute('data-agency-desk','');
    top.append(close,refresh);
    header.append(el('h2',spec.title),top,status);
    dialog.append(el('style',deskStyle),header,body);
    view.element.append(dialog);dialog.showModal();
    const dispose=()=>{if(dialog.open) dialog.close();};
    signal.addEventListener('abort',dispose,{once:true});
    dialog.addEventListener('close',()=>{dialog.remove();signal.removeEventListener('abort',dispose);},{once:true});
    let select,agency='',busy=false,edition=0;
    function active() {
      if (dialog.open && !signal.aborted && context.valid()) return true;
      dispose();
      return false;
    }
    function controls() {
      body.inert=busy;
      if (select) select.disabled=busy;
      refresh.disabled=busy || Boolean(select && !agency);
    }
    async function request(op,data={}) {
      if (!active()) throw Error('Reopen this desk in your signed session.');
      const result=await context.files.request(op,{resource:spec.resource,...data});
      if (!active()) throw Error('The signed session changed.');
      return result;
    }
    async function run(work) {
      if (busy || !active()) return;
      busy=true;controls();
      try { await work(); }
      catch(error) {
        if (active()) status.textContent=error?.message || 'This desk could not complete the request.';
      } finally {
        busy=false;
        if (active()) controls();
      }
    }
    function form(label,operation,controls,payload) {
      const f=el('form'),submit=el('button',label);
      f.dataset.command=operation;f.append(...controls,submit);
      const renderedAt=edition,selected=agency;
      let previous,nonce;
      f.onsubmit=e=>{
        e.preventDefault();
        // A form belongs only to the state that produced it, even after A → B → A.
        if (renderedAt!==edition || selected!==agency || select.value!==selected) return;
        return run(async()=>{
          const fields=payload(Object.fromEntries(new FormData(f)));
          const signature=JSON.stringify(fields);
          if (previous!==signature) {nonce=crypto.randomUUID();previous=signature;}
          await request(operation,{agency:selected,target:nonce,...fields});
          if (active()) await load(label+' saved.');
        });
      };
      return f;
    }
    async function load(saved='') {
      const selected=agency;
      edition++;
      body.replaceChildren();
      if (!selected) {
        status.textContent='Choose an agency to view this desk.';
        return;
      }
      status.textContent=saved ? saved+' Refreshing…' : 'Loading desk…';
      try {
        const state=await request(spec.state,{agency:selected});
        if (!active()) return;
        // Only one read or submission runs at a time. A queued change event
        // must never leave the picker displaying another agency's records.
        select.value=selected;
        spec.render(body,state,{form,el,field});
        status.textContent=saved;
      } catch(error) {
        if (!active()) return;
        edition++;
        body.replaceChildren();
        if (!saved) throw error;
        status.textContent=saved+' The latest records could not be loaded. Choose Refresh to try again.';
      }
    }
    async function discover() {
      status.textContent='Checking desk access…';
      refresh.textContent='Try again';
      const desks=await request(spec.desks);
      if (!active()) return;
      if (!desks.length) {
        status.textContent='No desk assigned to this account.';
        refresh.textContent='Check again';
        return;
      }
      const picker=field('Agency','agency',desks.map(d=>[d.id,d.name+' · '+d.mode]));
      select=picker.querySelector('select');
      top.prepend(picker);
      agency=select.value;
      refresh.textContent='Refresh';
      select.onchange=()=>{
        if (!active()) return;
        if (busy) {select.value=agency;return;}
        if (select.value===agency) return;
        agency=select.value;
        return run(load);
      };
      controls();
      await load();
    }
    refresh.onclick=()=>run(select ? load : discover);
    await run(discover);
  };
}
