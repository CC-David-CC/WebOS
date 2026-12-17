// Synthetic account and two fixed windows. Use Desktop's real app loader,
// command registry and consent controls. No persistent account operations.
const owner = '00000000-1111-4222-8333-123456789abc';
const currentSession = {public:{sub:owner, sid:crypto.randomUUID(), kind:'registered', name:'Fixture'}};
const previewApps = new Set(), desktopAgentOperations = null, desktopMenu = [];
const visibleMenuEntries = menu => menu;
const enabledApp = id => ['open-webui', state.program].includes(id);
const signedInSubject = () => owner, windowHasChanges = () => false;
const make = (tag, className='', textContent='') =>
  Object.assign(document.createElement(tag), {className, textContent});
const textButton = (label, onclick, cls) => Object.assign(make('button', cls, label), {onclick});
const feedback = console.log, applyScreenKeyboardPolicy = () => {};
const terminalSession = () => {}, sendTerminalBytes = () => {};
const attachTerminalRenderer = () => {}, resizeTerminal = () => {}, useAccountGuestHome = () => {};
const state = window.state = {ready:[], errors:[], program:window.fixtureProgram};
const unexpected = op => {
  state.errors.push(op);
  throw Error('Unexpected account operation ' + op);
};
const files = {
  check() {},
  list:async () => ({entries:[]}),
  write:() => unexpected('write'),
  async request(op) {
    if (op === 'launch') return {ticket:'T'.repeat(43), origin:'https://chat.invalid'};
    if (op === 'assistant-options') return {preferences:false, search:false};
    if (op === 'assistant-tools') {
      if (state.holdPolicy) {
        state.holdPolicy = false;
        await new Promise(resolve => { state.resumePolicy = resolve; });
      }
      return {applications:true, calculator:false, revision:'1'};
    }
    if (op === 'list-chat-files') return {files:[]};
    unexpected(op);
  }
};
const context = async () => ({owner,files,valid:() => true});
serverFileContext = workspaceFileContext = context;
mirrorFileContext = workspaceMirrorContext = context;
const desktop = {
  root:document.body, windows:[], current:0, active:1, mobile:innerWidth<600, appAvailable:enabledApp,
  updateAccountFileBinding() {}, activateWindow(w){this.active=w.id;this.render()},
  render() { for (const w of this.windows) recordReviewVisibility(this,w); }
};
function mountFixture(app, id) {
  const w = {app,id,title:app,workspace:0,ownerSub:owner};
  const win = make('section','window');
  Object.assign(win.dataset,{window:id,appId:app,app});
  document.body.append(win);
  desktop.windows.push(w);
  const observer = new MutationObserver(() => {
    if (!win.appView) return;
    observer.disconnect();
    Promise.resolve(win.appView.ready).then(() => state.ready.push(app),e => state.errors.push(String(e)));
  });
  observer.observe(win,{childList:true, subtree:true});
  win.append(publicAppContent(app,desktop,w));
  desktop.render();
}
mountFixture('open-webui',1);
mountFixture(state.program,2);
