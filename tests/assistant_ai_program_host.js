// Real app loader, command registry, controls and wrappers in an in-memory desktop.
const owner = '00000000-1111-4222-8333-123456789abc';
const currentSession = {public:{sub:owner, sid:crypto.randomUUID(), kind:'registered', name:'Fixture'}};
const previewApps = new Set(), desktopAgentOperations = null, desktopMenu = [];
const visibleMenuEntries = menu => menu;
const enabledApp = id => ['ai-chat', 'terminal-arm64', 'terminal', 'notebook'].includes(id);
const signedInSubject = () => owner, windowHasChanges = () => false;
const make = (tag, className='', textContent='') =>
  Object.assign(document.createElement(tag), {className, textContent});
const textButton = (label, onclick, cls) => Object.assign(make('button', cls, label), {onclick});
const state = window.state = {ready:[], errors:[], notices:[], ordinaryWrites:0};
const feedback = message => state.notices.push(message), applyScreenKeyboardPolicy = () => {};
// The ordinary Terminal is mounted with a disconnected test PTY.
const terminalSession = () => ({cols:80, rows:20});
const sendTerminalBytes = () => state.ordinaryWrites++, sendTerminal = sendTerminalBytes;
const attachTerminalRenderer = () => () => {}, resizeTerminal = () => {}, useAccountGuestHome = () => false;
const unexpected = op => {
  state.errors.push(op);
  throw Error('Unexpected account operation ' + op);
};
let policy = {applications:true, calculator:false, revision:'1'};
const files = {
  check() {},
  list:async () => ({entries:[]}),
  write:() => unexpected('write'),
  async request(op) {
    if (op === 'launch') return {ticket:'T'.repeat(43)};
    if (op === 'assistant-options') return {preferences:false, search:false};
    if (op === 'assistant-tools') return {...policy};
    if (op === 'list-chat-files') return {files:[]};
    unexpected(op);
  }
};
const context = async () => ({owner,files,valid:() => true});
serverFileContext = workspaceFileContext = context;
mirrorFileContext = workspaceMirrorContext = context;
const desktop = {
  root:document.body, windows:[], current:0, active:1, appAvailable:enabledApp,
  singleApp:innerWidth < 500, mobile:innerWidth < 500,
  activateWindow(w) { this.active=w.id; this.render(); },
  render() {
    for (const w of this.windows) {
      document.querySelector('[data-window="'+w.id+'"]').hidden=this.singleApp && this.active!==w.id;
      recordReviewVisibility(this,w);
    }
  }
};
function mountFixture(app, id) {
  const w = {app,id,title:app,workspace:0};
  if (app==='ai-chat') w.ownerSub=owner;
  const win = make('section','window');
  Object.assign(win.dataset,{window:id,appId:app,app});
  const caption = make('div','window-caption');
  caption.append(make('div','window-controls'));
  win.append(caption);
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
mountFixture('ai-chat',1);
mountFixture('terminal-arm64',2);
mountFixture('notebook',3);
mountFixture('terminal',4);
