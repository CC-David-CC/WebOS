import {businessWorkspaces} from './businesses.mjs';

export function installBusinessBooks(studio, host, app) {
  if (host.session().public.kind !== 'registered') return studio;
  const controller = new AbortController();
  const {signal} = controller;
  const dispose = studio.dispose;
  studio.dispose = () => { controller.abort(); dispose(); };
  const doc = studio.element.ownerDocument;
  function create(tag, caption) {
    const node = doc.createElement(tag);
    if (caption !== undefined) node.textContent = caption;
    return node;
  }
  async function install() {
    const context = await host.storage.accountFileContext();
    const current = () => !signal.aborted && context.valid();
    async function request(operation, fields={}) {
      if (!current()) throw Error('Sign in again to open the company book.');
      const result = await context.files.request(operation,{resource:'account-management',...fields});
      if (!current()) throw Error('Your account session ended.');
      return result;
    }
    const profile = await request('self');
    if (!profile.businessWorkspaces || !current()) return;
    const catalog = host.w.launchContext ? null : await request('business-catalog');
    if (!current()) return;
    const stylesheet=create('link');
    stylesheet.rel='stylesheet';stylesheet.href=new URL('./business-books.css',import.meta.url);
    studio.element.append(stylesheet);
    const launcher = create('button',app==='accounting'?'Company books':'Company statements');
    launcher.type='button';
    studio.element.querySelector('.binary-studio-tools').append(launcher);
    let panel;
    function open() {
      if (panel || !current()) return;
      panel = create('dialog');
      panel.setAttribute('aria-label',launcher.textContent);
      panel.className='webos-company-book';
      const body=create('section'), feedback=create('p');
      feedback.setAttribute('role','status');
      const message = value => {feedback.textContent=value;};
      const personal = () => panel.close();
      const valid = () => current() && panel?.open && panel.contains(body);
      function button(text, action) {
        const btn=create('button',text);btn.type='button';
        btn.onclick=async () => {
          if (btn.disabled || !valid()) return;
          btn.disabled=true;message('');
          try {await action();} catch (error) {if (valid()) message(error.message);}
          finally {btn.disabled=false;}
        };
        return btn;
      }
      function field(caption,input) {
        const label=create('label',caption);input.setAttribute('aria-label',caption);label.append(input);return label;
      }
      const close=button('Close',personal);
      panel.append(body,feedback,close);studio.element.append(panel);panel.showModal();
      signal.addEventListener('abort',personal,{once:true});
      panel.addEventListener('close',() => {
        signal.removeEventListener('abort',personal);panel.remove();panel=null;launcher.focus();
      },{once:true});
      businessWorkspaces({body,create,button,field,request,message,valid,subject:host.storage.signedInSubject(),
        username:profile.username,destination:app,openPersonal:personal}).catch(error=>{if(valid()) message(error.message);});
    }
    launcher.addEventListener('click',open,{signal});
    if (catalog?.companies.some(c=>c.id===catalog.active && c.canKeepBooks)
        && !studio.element.querySelector('dialog[open]') && !studio.inspect().dirty) open();
  }
  studio.ready.then(install).catch(error=>{
    if (!signal.aborted && ![403,404].includes(error.status)) console.warn('Company books unavailable.',error.message);
  });
  return studio;
}
