"""Local Chromium test of chat wrappers, Desktop launch and compiled Weather.

Run with python -B tests/assistant_weather_browser.py after npm run build:webos
in apps/pohoda. Only fixtures respond to browser requests.
"""
import os
from playwright.sync_api import sync_playwright, expect
from assistant_calculator_browser import ROOT, RUNTIME, DESKTOP, CHAT, THREAD, TURN, FRAME

SYSTEM = ROOT / 'platform/desktop/active-system'
WEATHER = ROOT / 'apps/pohoda'
SHELL = (SYSTEM / 'app.js').read_text()
# Use the actual Desktop launch/companion logic with an isolated window renderer.
METHODS = SHELL[SHELL.index('  placeCompanion('):SHELL.index('  cancelPendingAppFocus(')]
HOST = """
const make=(tag,cls='',text='')=>Object.assign(document.createElement(tag),{className:cls,textContent:text});
const textButton=(s,onclick)=>Object.assign(make('button','',s),{onclick});
const enabledApp=id=>id==='weather', windowHasChanges=()=>false;
const integratedEditorNames={}, drakonApps={}, learningGames={};
const signedInSubject=()=>'demo',accountWindow=w=>w.ownerSub===signedInSubject();
const accountApp=()=>null,isAccountApp=()=>false;
const windowRect=w=>({x:w.x,y:w.y,w:w.w,h:w.h});
class Shell {
  workWidth(){return innerWidth}
  toggleMaximize(){}
  closePopups(){}
""" + METHODS + """
}
const state=window.state={queries:[],visits:[],reads:[],writes:0,device:0,replies:[],applications:true};
const device=()=>{state.device++;throw Error('Unexpected device request')};
navigator.geolocation.getCurrentPosition=navigator.geolocation.watchPosition=device;
window.WebSocket=class {
  constructor(url) {
    const params=new URL(url).searchParams;
    this.thread=params.get('thread')||'draft/'+params.get('draft');
    this.readyState=1; window.socket=this;
  }
  close(){this.readyState=3}
  pending=new Map();
  send(text) {
    const {id,result}=JSON.parse(text);
    state.replies.push(result);
    this.pending.get(id)(result);
    this.pending.delete(id);
  }
  rpc(action,request) {
    return new Promise(resolve=>{
      const id=crypto.randomUUID();
      this.pending.set(id,resolve);
      this.onmessage({data:JSON.stringify({id,action,thread:this.thread,revision:'r1',request})});
    });
  }
};
"""
MOUNT = """async ([app,thread])=>{
  const {createCommandRegistry}=await import('/registry.mjs');
  const {mount}=await import('/'+app+'.mjs');
  const {createApp}=await import('/dist/pohoda.mjs');
  const owner=signedInSubject(),session={public:{name:owner}};
  const w={id:1,ownerSub:owner,app,workspace:0,x:0,y:0,w:640,h:700};
  const {signal}=new AbortController();
  const registry=window.codiDesktopCommands=createCommandRegistry({currentSubject:()=>owner,currentSession:()=>session});
  const saved=new TextEncoder().encode(JSON.stringify({schema:'webos-weather-places/1',hiddenIds:[],
    places:[{id:'home',name:'Oslo',countryCode:'NO',lat:59,lon:10}],homeId:'home'}));
  const read=async path=>{
    state.reads.push(path);
    return {data:saved,bytes:saved.length,sha256:'a'.repeat(64),acceptedRevision:1};
  };
  const storage={signedInSubject,accountFileContext:async()=>({owner,valid:()=>!signal.aborted,
    files:{version:read,read,write(){state.writes++;throw Error('Unexpected write')},
      async request(op,data){
        if(op==='launch')return {ticket:'x'.repeat(43),origin:'https://chat.invalid'};
        if(op==='list-chat-files')return {files:[]};
        if(op==='assistant-tools' && data.resource===app && data.thread===thread)
          return {revision:'r1',calculator:false,applications:state.applications};
        throw Error('Unexpected request '+op);
      }}
  })};
  const weather=createApp({initialPrefs:{motion:'off',locale:'en'},services:{
    async places(city,locale,signal) {
      state.queries.push(city);
      if(city==='Slow') {
        signal.addEventListener('abort',()=>state.stopped=true);
        await new Promise(resolve=>state.release=resolve);
        return [{name:'Slow',id:'slow',lat:43,lon:-70}];
      }
      return ['OR','ME','TX'].map((admin1,i)=>({name:'Portland',id:'place'+i,
        lat:45-i,lon:-120+i,admin1,countryCode:'US'}));
    },
    async weather({place}) {
      state.visits.push(place.id);
      const now=new Date().toISOString(),current={time:now,temperature:18,kind:'clear',isDay:true,feelsLike:18,
        humidity:50,precipitationProbability:10,windSpeed:10,windGust:15,windDirection:135,pressure:1012,
        cloudCover:0,precipitation:0,visibility:24000,uvIndex:3,dewPoint:8};
      return {place,provider:'nws',fetchedAt:now,timezone:'UTC',utcOffsetSeconds:0,current,hourly:[current],
        daily:[{date:now.slice(0,10),kind:'clear',max:21,min:9,source:'forecast',sunrise:null,sunset:null,
        precipitation:0}],climateDays:0,forecastDays:1,notes:[]};
    },async history(){return []}
  }});
  const desktop=window.desktop=Object.assign(new Shell(),{windows:[w],current:0,active:1,nextId:2,
    root:document.body,viewport:{clientHeight:innerHeight},render(){
      const win=this.windows[1];
      if(win.app!=='weather'||!win.recordContext?.assistantForecast)throw Error('Wrong launch');
      const commands=registry.scope({appId:win.app,windowId:String(win.id),owner,isOpen:()=>this.windows.includes(win)});
      const result=weather({w:win,commands,storage,signal,location:{watch:device,requestOnce:device},
        setTitle:label=>state.title=label});
      result.element.dataset.window=String(win.id);
      result.element.style.cssText='position:fixed;left:50%;top:0;width:50%;height:100%;display:block';
      document.body.append(result.element);
    }});
  const view=mount({w,desktop,session:()=>session,storage,signal,assistantCommands,chatAssistantBar,ui:{confirm:confirmDesktop}});
  view.element.style.cssText+=';width:50vw;height:90vh';
  document.body.append(view.element);
  await view.ready;
}"""


def exercise(browser, app, draft=False):
    page = browser.new_page(service_workers='block', viewport={'width':1450,'height':900})
    page.set_default_timeout(6500)
    errors, tickets = [], []
    page.on('pageerror', lambda e: errors.append(str(e)))
    modules = {'/registry.mjs': RUNTIME/'active-system/assets/desktop/command-registry.mjs',
               '/'+app+'.mjs': ROOT/'apps'/app/'webos/app.mjs',
               '/dist/pohoda.mjs': WEATHER/'dist/pohoda.mjs',
               '/weather-locations.mjs': ROOT/'assembly/viewer/weather-locations.mjs'}

    def serve(route):
        url = route.request.url
        if url == DESKTOP+'/':
            return route.fulfill(content_type='text/html',body='<body></body>')
        if url == CHAT+'/webos/start':
            return route.fulfill(content_type='text/html',body=f"<script>history.replaceState(null,'','/c/{THREAD}')</script>"+FRAME+'<textarea></textarea>')
        path = url.removeprefix(DESKTOP)
        if path in modules:
            return route.fulfill(path=modules[path],content_type='text/javascript')
        if path == '/ai-chat/webos-session':
            return route.fulfill(headers={'X-WebOS-WordCraft':'2'},body='ok')
        if path == '/ai-chat/c/new':
            history = '' if draft else f"<script>history.replaceState(null,'','/ai-chat/c/{THREAD}')</script>"
            return route.fulfill(content_type='text/html',body=history+'<textarea data-testid="text-input"></textarea>')
        if path == '/ai-chat/api/agents/chat/Qwen' and draft:
            tickets.append(route.request.headers.get('x-webos-tool-draft'))
            return route.fulfill(body='offline fixture')
        if path in ['/ai-chat/webos-document-ticket','/ai-chat/webos-rates']:
            return route.fulfill(status=401)
        errors.append(url)
        return route.abort()

    page.route('**/*',serve)
    page.route_web_socket('**/*',lambda socket:socket.close())
    try:
        page.goto(DESKTOP+'/')
        page.add_script_tag(path=SYSTEM/'desktop-apps.js')
        page.add_script_tag(content=HOST)
        page.evaluate(MOUNT,[app,'default' if draft else THREAD])
        ai = app=='ai-chat'
        page.locator('iframe').wait_for()
        frame = page.frames[1]
        if draft:
            frame.evaluate("async()=>{await fetch('/ai-chat/api/agents/chat/Qwen',{method:'POST'})}")
            assert tickets and tickets[0]
        if ai:
            page.wait_for_function('window.socket?.readyState===1')
            if draft:
                assert page.evaluate('socket.thread')=='draft/'+tickets[0]
        else:
            frame.wait_for_function('window.launched')
        frame.locator('textarea').fill('Keep this unsent draft')
        channel = page if ai else frame

        def begin(action,**request):
            channel.evaluate("""([action,request])=>{
              window.reply=undefined;
              const pending=window.socket?socket.rpc(action,request):rpc(action,request);
              pending.then(result=>window.reply={result});
            }""",[action,request])

        def reply():
            channel.wait_for_function('window.reply')
            return channel.evaluate('window.reply.result')

        def offer(city,window_id):
            begin('list',turn=TURN)
            listing=reply()
            index=next(i for i,c in enumerate(listing['commands']) if c['id']=='forecast' and c['appId']=='weather')
            assert listing['commands'][index]['windowId']==window_id
            return dict(id=listing['id'],index=index,args={'city':city})

        approve=page.get_by_role('button',name='Get forecast',exact=True)
        begin('list')
        assert reply() is None
        args=offer('Portland','new')
        begin('execute',turn='b'*32,**args)
        assert reply() is None
        begin('execute',turn=TURN,**args)
        expect(approve).to_be_visible()
        approve.evaluate('button=>button.click()')
        expect(approve).to_be_visible()
        page.get_by_role('button',name='Cancel',exact=True).last.click()
        assert reply()=={'error':'Weather request was not approved.'}
        assert page.evaluate('desktop.windows.length===1&&!state.queries.length&&!state.reads.length')
        begin('execute',turn=TURN,**offer('Portland','new'))
        approve.click()
        assert reply()=={'choices':['Portland, OR, US','Portland, ME, US','Portland, TX, US']}
        assert page.evaluate("""desktop.windows.length===2 && desktop.active===1 &&
          desktop.windows[0].tileSide==='left' && desktop.windows[1].tileSide==='right' &&
          !state.visits.length && !state.device && state.queries.length===1""")
        begin('execute',turn=TURN,**offer('Portland, Maine, United States','2'))
        approve.click()
        result=reply()
        assert result['place']=='Portland, ME, US' and result['current']['temperatureC']==18,result
        assert "'lat'" not in str(result) and "'lon'" not in str(result)
        pill=page.locator('.place-pill .place-name')
        expect(pill).to_have_text('Portland, ME')
        page.locator('.hero').wait_for()
        assert page.evaluate("state.title==='Portland, ME, US' && state.visits.join()==='place1'")
        begin('execute',turn=TURN,**offer('Slow','2'))
        approve.click()
        page.wait_for_function("typeof state.release==='function'")
        page.evaluate("""()=>{
          state.count=state.replies.length;state.applications=false;
          window.dispatchEvent(new Event('webos:assistant-tools-changed'));
          state.release();
        }""")
        page.wait_for_function('state.stopped')
        if ai:
            page.wait_for_function('socket.readyState===3')
            assert page.evaluate('state.count===state.replies.length && !window.reply')
        else:
            assert reply() is None
            begin('list',turn=TURN)
            assert reply() is None
        expect(pill).to_have_text('Portland, ME')
        expect(frame.locator('textarea')).to_have_value('Keep this unsent draft')
        assert page.evaluate("""!state.device && !state.writes && state.visits.join()==='place1' &&
          state.reads.join()==='Weather Places.json,Weather Places.json'""")
        assert not errors,errors
        print('PASS',app,'draft' if draft else 'saved','approval, pairing, visible selection, revocation and no device access')
    except Exception:
        print(errors,page.evaluate('window.state'))
        raise
    finally:
        page.close()


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
        exercise(browser,'ai-chat')
        exercise(browser,'open-webui')
        exercise(browser,'ai-chat',draft=True)
        browser.close()
