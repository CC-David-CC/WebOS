// The native canvas cannot summon a decimal keypad for coordinates.
// Keep numeric entry on this window, using the same drawing commit as the canvas.
export function drawingDimensions({host,appBar,signal,valid},editor) {
  const {desktop,w}=host;
  const button=(label,action)=>{
    const control=document.createElement('button');
    control.type='button';
    control.textContent=label;
    control.style.cssText='font:inherit;padding:6px 10px;min-height:36px;white-space:nowrap';
    if(action)control.addEventListener('click',event=>{if(event.isTrusted)action();});
    return control;
  };
  const launch=button('Draw to size',open);
  launch.title='Draw a rectangle or circle using exact coordinates';
  appBar.append(launch);
  let panel;
  signal.addEventListener('abort',()=>{launch.remove();panel?.close();},{once:true});

  function active(){
    return !signal.aborted && valid() && desktop.active===w.id && desktop.current===w.workspace &&
      !w.minimized && !w.rolled && !document.hidden;
  }
  function open(){
    if(panel||!active())return;
    const dialog=document.createElement('dialog');
    panel=dialog;
    dialog.setAttribute('aria-label','Draw to size');
    dialog.style.cssText='box-sizing:border-box;inline-size:min(360px,94vw);max-height:92dvh;overflow:auto;padding:16px;border:1px solid GrayText;border-radius:8px;background:Canvas;color:CanvasText;font:16px/1.35 system-ui';
    const workspace=w.workspace;
    const current=()=>panel===dialog&&dialog.isConnected&&dialog.open&&workspace===w.workspace&&active();
    const heading=document.createElement('strong');
    heading.textContent='Draw to size';
    const info=document.createElement('div');
    info.textContent=w.title||'CADCraft';
    info.style.cssText='font-size:14px;overflow-wrap:anywhere;margin:4px 0 12px';
    const types=document.createElement('div');
    types.style.cssText='display:flex;gap:8px';
    const rect=button('Rectangle',()=>choose(false)),circle=button('Circle',()=>choose(true));
    types.append(rect,circle);
    const form=document.createElement('form');
    const grid=document.createElement('div');
    grid.style.cssText='display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:12px 0 8px';
    const setting=document.createElement('label');
    setting.style.cssText='display:flex;align-items:center;gap:6px;min-height:36px';
    const fit=document.createElement('input');
    fit.type='checkbox';
    fit.checked=true;
    fit.style.cssText='height:20px;width:20px';
    setting.append(fit,'Fit drawing');
    const note=document.createElement('div');
    note.setAttribute('role','status');
    note.style.cssText='font-size:14px;margin-bottom:12px';
    const actions=document.createElement('div');
    actions.style.cssText='display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap';
    const cancel=button('Cancel',()=>dialog.close());
    const add=button('Draw');
    add.type='submit';
    add.style.cssText+=';background:Highlight;color:HighlightText;padding-inline:18px';
    const metric=button('New mm drawing',()=>{
      if(!current()||busy)return;
      dialog.close();
      const next=desktop.launch('cadcraft');
      if(next&&next!==w)next.cadcraftNewSettings=JSON.stringify({metric:true});
    });
    metric.title='Start a separate drawing in millimetres and keep this window open';
    metric.style.cssText+=';font-size:14px;padding-inline:5px;margin-right:auto';
    for(const button of [cancel,add])button.style.paddingInline='9px';
    actions.append(metric,cancel,add);
    form.append(grid,setting,note,actions);
    dialog.append(heading,info,types,form);
    let stamp,round=false,fields=[],busy=false;
    const inactive='Finish the current command in CADCraft, then reopen Draw to size.';
    function choose(isCircle){
      if(busy||add.disabled)return;
      round=isCircle;
      rect.setAttribute('aria-pressed',String(!round));
      circle.setAttribute('aria-pressed',String(round));
      for(const control of [rect,circle]){
        control.style.flex='1';
        control.style.minHeight='40px';
        const selected=control.getAttribute('aria-pressed')==='true';
        control.style.background=selected?'Highlight':'';
        control.style.color=selected?'HighlightText':'';
      }
      grid.replaceChildren();
      fields=(round?['Center X','Center Y','Radius']:['Lower left X','Lower left Y','Width','Height']).map((name,index)=>{
        const label=document.createElement('label');
        label.textContent=name;
        const input=document.createElement('input');
        input.required=true;
        input.inputMode='decimal';
        input.autocomplete='off';
        input.maxLength=30;
        input.style.cssText='display:block;box-sizing:border-box;width:100%;min-width:0;padding:7px 6px;font:inherit';
        if(index<2)input.value='0';
        input.addEventListener('focus',()=>input.select());
        label.append(input);
        grid.append(label);
        return input;
      });
      note.textContent='Use the current drawing units. New mm drawing opens a separate window.';
    }
    form.addEventListener('submit',async event=>{
      event.preventDefault();
      if(!event.isTrusted||busy||!current()||add.disabled)return;
      const values=fields.map(f=>{
        const raw=f.value.trim().replace(',','.');
        return /^[+-]?(?:\d+\.?\d*|\.\d+)$/u.test(raw)?Number(raw):NaN;
      });
      const invalid=values.findIndex((v,i)=>!Number.isFinite(v)||Math.abs(v)>1e9||(i>1&&v<1e-12));
      const [x,y,width,height]=values;
      if(invalid>=0||(!round&&(x+width>1e9||y+height>1e9||x+width===x||y+height===y))){
        note.textContent='Check the numbers. Sizes must be positive and coordinates within ±1,000,000,000.';
        fields[Math.max(0,invalid)].focus();
        return;
      }
      busy=true;
      add.disabled=rect.disabled=circle.disabled=metric.disabled=fit.disabled=true;
      fields.forEach(field=>{field.readOnly=true;});
      note.textContent='Drawing…';
      try{
        const args=round?{center:[x,y],radius:width}:{p1:[x,y],p2:[x+width,y+height]};
        const result=await editor.applyShape(round?'cad-circle':'cad-rectangle',args,stamp,current,fit.checked);
        if(current()){
          if(fit.checked&&result.fitted!==true){
            note.textContent='Shape drawn. Use Zoom Extents in CADCraft to see the whole drawing.';
            cancel.textContent='Close';
          }else dialog.close();
        }
      }catch{
        if(current()){
          cancel.textContent='Close';
          note.textContent='Check the drawing before trying again. Close this form and reopen it to use the latest version.';
        }
      }
    });
    dialog.addEventListener('close',()=>{
      if(panel===dialog)panel=null;
      dialog.remove();
    },{once:true});
    dialog.addEventListener('keydown',event=>event.stopPropagation());
    document.body.append(dialog);
    choose(false);
    dialog.showModal();
    stamp=editor.captureShape();
    if(!stamp){
      add.disabled=rect.disabled=circle.disabled=fit.disabled=true;
      note.textContent=inactive;
    }
  }
}
