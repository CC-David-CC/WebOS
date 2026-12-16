"""Offline Chromium smoke test through the actual chat wrappers and Desktop registry.

Set CALCULATOR_BUILD to a compiled graphing calculator directory. WEBOS_RUNTIME
can point at a separate checkout of platform/runtime.
"""
import os
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(os.environ.get('WEBOS_RUNTIME',ROOT/'platform/runtime'))
CALC = Path(os.environ.get('CALCULATOR_BUILD',ROOT/'plot-check'))
DESKTOP = 'https://desktop.invalid'
CHAT = 'https://chat.invalid'
THREAD = 'aaaa1111-2222-4333-8555-123456789abc'
TURN = 'a'*32
FRAME = """
<body><script>
const originForDesktop='https://desktop.invalid';
addEventListener('message',e=>{
  if(e.origin!==originForDesktop || e.source!==parent)return;
  if(e.data.ticket)window.launched=true;
  if(e.data==='webos:assistant-selection')e.ports[0].postMessage({thread:location.pathname.split('/').pop()});
});
window.rpc=(action,request)=>new Promise(resolve=>{
  const {port1,port2}=new MessageChannel();
  port1.onmessage=e=>{port1.close();resolve(e.data)};
  parent.postMessage({type:'webos:commands',thread:location.pathname.split('/').pop(),action,request},originForDesktop,[port2]);
});
parent.postMessage('open-webui-ready',originForDesktop);
</script>"""
HOST = """
const make=(tag,cls='',text='')=>Object.assign(document.createElement(tag),{className:cls,textContent:text});
const textButton=(s,onclick)=>Object.assign(make('button','',s),{onclick});
const enabledApp=id=>id==='calculator', windowHasChanges=()=>false;
window.WebSocket=class {
  constructor(url){
    this.thread=new URL(url).searchParams.get('thread');
    this.readyState=1;window.socket=this;
  }
  close(){this.readyState=3;}
  send(text){const {id,result}=JSON.parse(text);this.pending.get(id)(result);this.pending.delete(id);}
  pending=new Map();
  rpc(action,request){
    return new Promise(resolve=>{
      const id=crypto.randomUUID();
      this.pending.set(id,resolve);
      this.onmessage({data:JSON.stringify({id,action,thread:this.thread,revision:'r1',request})});
    });
  }
};
"""
MOUNT = """async app=>{
  const {createCommandRegistry}=await import('/registry.mjs');
  const {mount}=await import('/'+app+'.mjs');
  const owner='demo',session={public:{name:owner}},w={id:1,ownerSub:owner,app};
  const controller=new AbortController(),signal=controller.signal;
  const registry=window.codiDesktopCommands=createCommandRegistry({currentSubject:()=>owner,currentSession:()=>session});
  const storage={signedInSubject:()=>owner,accountFileContext:async()=>({
    valid:()=>!signal.aborted,files:{request:async(op,data)=>{
      if(op==='launch')return {ticket:'x'.repeat(43),origin:'https://chat.invalid'};
      if(op==='list-chat-files')return {files:[]};
      if(op==='assistant-tools'&&data.resource===app&&data.thread===window.thread)
        return {revision:'r1',calculator:true,applications:false};
      throw Error('Unexpected request '+op);
    }}
  })};
  const desktop=window.desktop={windows:[w],root:document.body,launch(app){
    if(app!=='calculator')throw Error('Unexpected app');
    const win={id:2,app,ownerSub:owner};
    this.windows.push(win);
    const commands=registry.scope({windowId:String(win.id),appId:app,owner,isOpen:()=>this.windows.includes(win)});
    import('/index.mjs').then(module=>{
      const view=module.mount({w:win,commands,signal,storage});
      view.element.dataset.window=String(win.id);
      view.element.style.cssText='position:fixed;inset:0;width:100%;height:100%;display:block';
      document.body.append(view.element);
    });
    return win;
  }};
  const view=mount({w,desktop,session:()=>session,storage,signal,assistantCommands,ui:{confirm:confirmDesktop}});
  document.body.append(view.element);
  await view.ready;
}"""


def exercise(browser, app, first):
    page=browser.new_page(service_workers='block',viewport={'width':1400,'height':900})
    page.set_default_timeout(8500)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    modules={'/registry.mjs':RUNTIME/'active-system/assets/desktop/command-registry.mjs',
             '/'+app+'.mjs':ROOT/'apps'/app/'webos/app.mjs',
             **{'/'+name:CALC/name for name in ['index.mjs','engine-worker.mjs','math.mjs']}}
    def serve(route):
        url=route.request.url
        if url==DESKTOP+'/':
            return route.fulfill(content_type='text/html',body='<body></body>')
        if url==CHAT+'/webos/start':
            return route.fulfill(content_type='text/html',body=f"<script>history.replaceState(null,'','/c/{THREAD}')</script>"+FRAME)
        path=url.removeprefix(DESKTOP)
        if path in modules:
            return route.fulfill(path=modules[path],content_type='text/javascript')
        if path=='/ai-chat/webos-session':
            return route.fulfill(headers={'X-WebOS-WordCraft':'2'},body='ok')
        if path=='/ai-chat/c/new':
            return route.fulfill(content_type='text/html',body=f"""<script>history.replaceState(null,'','/ai-chat/c/{THREAD}')</script>
                <textarea data-testid="text-input"></textarea>""")
        if path in ['/ai-chat/webos-document-ticket','/ai-chat/webos-rates']:
            return route.fulfill(status=401)
        errors.append(url)
        return route.abort()
    page.route('**/*',serve)
    page.route_web_socket('**/*',lambda socket:socket.close())
    page.goto(DESKTOP+'/')
    page.add_script_tag(path=ROOT/'platform/desktop/active-system/desktop-apps.js')
    page.add_script_tag(content=HOST)
    page.evaluate('id=>window.thread=id',THREAD)
    page.evaluate(MOUNT,app)
    ai=app=='ai-chat'
    page.wait_for_function('window.socket?.readyState===1' if ai else 'document.querySelector("iframe")')
    channel=page if ai else page.frames[1]
    if not ai:
        channel.wait_for_function('window.launched')
    def rpc(action, *, approve=False, **args):
        channel.evaluate("""([action,request])=>{
          window.reply=undefined;
          const pending=window.socket?socket.rpc(action,request):rpc(action,request);
          pending.then(result=>window.reply={result});
        }""",[action,args])
        if approve:
            page.get_by_role('button',name='Run',exact=True).click()
        channel.wait_for_function('window.reply')
        return channel.evaluate('window.reply.result')
    assert rpc('list') is None
    for i,command in enumerate([first,'plot' if first=='calculate' else 'calculate']):
        listing=rpc('list',turn=TURN)
        assert listing,errors
        index=next(j for j,c in enumerate(listing['commands']) if c['id']==command)
        assert listing['commands'][index]['windowId']==('new' if i==0 else '2')
        args=dict(id=listing['id'],index=index,args={'expression':'2+2' if command=='calculate' else 'sin(x)'})
        assert rpc('execute',turn='b'*32,**args) is None
        result=rpc('execute',turn=TURN,approve=command=='plot',**args)
        assert result,(command,errors)
        if command=='calculate':
            assert result['result']==4,result
        else:
            assert result=={'status':'plotted','expression':'sin(x)'},result
            assert page.locator('.js-plotly-plot').evaluate('el=>el.data.some(t=>t.y?.length>20)')
        assert page.evaluate('desktop.windows.length')==2
        print('PASS',app,'lazy' if not i else 'mounted',command,result)
    assert not errors,errors
    page.close()


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
        for app in ['ai-chat','open-webui']:
            for command in ['calculate','plot']:
                exercise(browser,app,command)
        browser.close()
