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
  const open=el('button',spec.title);
  open.type='button';
  view.element.querySelector('.binary-studio-tools').append(open);
  open.onclick=async()=>{
    if (signal.aborted || !context.valid() || view.element.querySelector('dialog[open]')) return;
    const dialog=el('dialog'), body=el('section'), status=el('output'), top=el('nav');
    dialog.setAttribute('aria-label',spec.title);dialog.className='binary-studio-staff';
    const close=el('button','Close'),refresh=el('button','Refresh');
    close.onclick=()=>dialog.close();
    top.append(close,refresh);dialog.append(el('h2',spec.title),top,status,body);
    view.element.append(dialog);dialog.showModal();
    const dispose=()=>{if(dialog.open) dialog.close();};
    signal.addEventListener('abort',dispose,{once:true});
    dialog.addEventListener('close',()=>{dialog.remove();signal.removeEventListener('abort',dispose);},{once:true});
    let agency='',busy=false;
    async function request(op,data={}) {
      if (!context.valid() || !dialog.open) throw Error('Reopen this desk in your signed session.');
      const result=await context.files.request(op,{resource:spec.resource,...data});
      if (!context.valid() || !dialog.open) throw Error('The signed session changed.');
      return result;
    }
    async function run(work) {
      if (busy) return;
      busy=true;body.inert=true;refresh.disabled=true;
      try { await work(); } catch(error) {status.textContent=error.message;}
      finally {busy=false;body.inert=false;refresh.disabled=false;}
    }
    function form(label,operation,controls,payload) {
      const f=el('form'),submit=el('button',label);
      f.dataset.command=operation;f.append(...controls,submit);
      let previous,nonce;
      f.onsubmit=e=>{
        e.preventDefault();
        run(async()=>{
          const fields=payload(Object.fromEntries(new FormData(f)));
          const signature=JSON.stringify(fields);
          if (previous!==signature) {nonce=crypto.randomUUID();previous=signature;}
          await request(operation,{agency,target:nonce,...fields});
          await load();
          status.textContent=label+' saved.';
        });
      };
      return f;
    }
    async function load() {
      body.replaceChildren();
      if (agency) spec.render(body,await request(spec.state,{agency}),{form,el,field});
    }
    refresh.onclick=()=>run(load);
    await run(async()=>{
      const desks=await request(spec.desks);
      if (!desks.length) {status.textContent='No desk assigned to this account.';return;}
      const picker=field('Agency','agency',desks.map(d=>[d.id,d.name+' · '+d.mode]));
      const select=picker.querySelector('select');
      top.prepend(picker);agency=select.value;
      select.onchange=()=>run(async()=>{agency=select.value;status.textContent='';await load();});
      await load();
    });
  };
}
