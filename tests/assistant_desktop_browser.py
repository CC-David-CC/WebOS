"""Local Chromium exercise for the common toolbar, using a disposable WebOS subject."""
from pathlib import Path
from types import SimpleNamespace
import os
import uuid

from playwright.sync_api import sync_playwright
from webos_compute.assistant import Assistant

ROOT = Path(__file__).resolve().parents[1]
account = Assistant(os.environ['TEST_CHAT_FILES_SERVICE'])
member = SimpleNamespace(sub=str(uuid.uuid4()), kind='registered')


def request(operation, params):
    return account.dispatch(member, dict(operation=operation, **params))


with sync_playwright() as playwright:
    browser = playwright.chromium.launch()
    page = browser.new_page()
    errors=[]
    page.on('pageerror', lambda error:errors.append(str(error)))
    page.expose_function('accountRequest', request)
    page.route('http://127.0.0.1:5189/',lambda route:route.fulfill(content_type='text/html',body='<body></body>'))
    page.goto('http://127.0.0.1:5189/')
    page.add_script_tag(content="""
        const make=(tag,cls,text)=>{const el=document.createElement(tag);if(cls)el.className=cls;
            if(text)el.textContent=text;return el;};
        const textButton=(text,click)=>{const b=make('button','',text);b.onclick=click;return b;};
        const desktopMenu=[{name:'Calculator'},{name:'Disabled'}];
        const applicationIds={Calculator:'calculator',Disabled:'disabled'};
        const enabledApp=id=>id==='calculator',visibleMenuEntries=e=>e,menuDisabledTitle=()=>'',applicationName=(id,n)=>n;
        let active=true, launches=[];
    """)
    desktop = Path(os.environ.get('WEBOS_TEST_VIEWER', ROOT/'platform/desktop/active-system'))
    page.add_script_tag(path=str(desktop/'desktop-apps.js'))
    page.evaluate("""() => {
        const host={signal:new AbortController().signal,desktop:{launch:id=>launches.push(id)}};
        const thread=crypto.randomUUID();
        for(const app of ['ai-chat','open-webui']){
          document.body.append(chatAssistantBar(host,{files:{request:(op,data)=>{
            if(window.delayRead && op==='assistant-read')return new Promise(resolve=>{
              window.resumeRead=async()=>resolve(await accountRequest(op,data));
            });
            return accountRequest(op,data);
          }}},()=>active,app,
            ()=>({thread,selection:'Scale 1:100'})));
        }
    }""")
    page.set_default_timeout(4000)
    if os.environ.get('WEBOS_TEST_VIEWER'):
        viewer = Path(os.environ['WEBOS_TEST_VIEWER']).resolve()
        assert not (viewer / 'assistant.mjs').exists()

        def assets(route):
            path = (viewer / route.request.url.split('5189/',1)[1]).resolve()
            assert path.is_relative_to(viewer)
            route.fulfill(path=path)

        page.route('http://127.0.0.1:5189/**', assets)
        page.set_viewport_size({'width':360,'height':720})
        page.evaluate("""async () => {
          const loader=await import('/assets/desktop/apps.mjs');
          const module=await loader.loadApp('assistant');
          window.failRead=false;
          const session={}, host={browserTools,ui:{make,textButton},session:()=>session,w:{ownerSub:'member'},
            assistantEditor,storage:{signedInSubject:()=>null,
              accountFileContext:async()=>({valid:()=>true,files:{request:(op,args)=>{
                if(window.failRead && op==='assistant-read')throw Error('Offline');
                return accountRequest(op,args);
              }}})}};
          let denied=false;
          try{loader.mountApp(module,host);}catch(e){denied=e.message.includes('Sign in');}
          if(!denied)throw Error('Guest admitted');
          host.storage.signedInSubject=()=>'member';
          window.view=loader.mountApp(module,host);
          document.body.append(view.element);
          await view.ready;
        }""")
        panel=page.locator('.window-content')
        assert panel.evaluate('el=>el.scrollWidth<=el.clientWidth')
        page.evaluate('window.failRead=true')
        panel.get_by_text('Reload saved settings').click()
        panel.get_by_text('Offline',exact=True).wait_for()
        page.evaluate('window.failRead=false')
        panel.get_by_label('Assistant name').fill('Robin')
        panel.get_by_text('Save profile').click()
        panel.get_by_text('Saved for both chats.').wait_for()
        panel.get_by_label('New command').fill('/brief')
        panel.get_by_label('Prompt',exact=True).fill('Summarize in three lines.')
        panel.get_by_text('Create command').click()
        panel.get_by_label('/brief',exact=True).wait_for()
        panel.get_by_label('New memory').fill('Use metric units.')
        panel.get_by_text('Remember',exact=True).click()
        page.locator('dialog[open]').get_by_text('Remember',exact=True).click()
        panel.get_by_label('Memory 1').wait_for()
        panel.get_by_role('group',name='AI Chat').get_by_label('Search attachments').uncheck()
        panel.get_by_text('AI Chat defaults saved.').wait_for()
        assert panel.get_by_role('group',name='Open WebUI').get_by_label('Search attachments').is_checked()
        for index in (0,1):
            page.locator('.chat-assistant-bar').nth(index).get_by_text('Assistant',exact=True).click()
            dialog=page.locator('dialog[open]')
            assert dialog.get_by_label('Assistant name').input_value()=='Robin'
            assert dialog.get_by_label('/brief',exact=True).input_value()=='Summarize in three lines.'
            assert dialog.get_by_label('Memory 1').input_value()=='Use metric units.'
            assert dialog.get_by_label('Search attached').is_checked()==bool(index)
            if index:
                dialog.get_by_text('Forget',exact=True).click()
                dialog.get_by_text('Forget',exact=True).wait_for(state='detached')
            dialog.get_by_text('Close',exact=True).click()
        panel.get_by_text('Reload saved settings').click()
        panel.get_by_label('Memory 1').wait_for(state='detached')
        assert not panel.get_by_role('group',name='AI Chat').get_by_label('Search attachments').is_checked()
        page.evaluate('view.dispose()')
        assert panel.inner_text()==''
        print('PASS packaged Assistant, guest denial, shared controls, independent defaults and disposal')
    for index in (0,1):
        toolbar=page.locator('.chat-assistant-bar').nth(index)
        toolbar.get_by_text('Assistant',exact=True).click()
        page.locator('dialog[open]').wait_for()
        toolbar.evaluate('el=>el.clearContext()')
        assert not page.locator('dialog[open]').count()
        page.evaluate('window.delayRead=true;window.resumeRead=null')
        toolbar.get_by_text('Assistant',exact=True).click()
        page.wait_for_function("typeof window.resumeRead==='function'")
        toolbar.evaluate('el=>el.clearContext()')
        page.evaluate('async()=>{window.delayRead=false;await window.resumeRead()}')
        page.wait_for_timeout(80)
        assert not page.locator('dialog[open]').count()
        bar=page.locator('.chat-assistant-bar').nth(index)
        bar.get_by_label('App name').fill('open Calculator')
        bar.get_by_text('Open', exact=True).click()
        page.locator('dialog[open]').get_by_text('Cancel').click()
        assert page.evaluate('launches.length') == index
        bar.get_by_text('Open', exact=True).click()
        page.locator('dialog[open]').get_by_text('Open',exact=True).click()
        assert page.evaluate('launches.length') == index+1
        bar.get_by_text('Assistant',exact=True).click()
        dialog=page.locator('dialog[open]')
        if not index:
            dialog.get_by_label('Assistant name').fill('Finch')
            old_field=dialog.get_by_label('Assistant name').element_handle()
            dialog.get_by_text('Save profile').click()
            old_field.wait_for_element_state('hidden')
            page.wait_for_function("document.querySelector('dialog[open] input:not([type])')?.value === 'Finch'")
            dialog.get_by_text('Remember',exact=True).click()
            page.locator('dialog[open]').last.get_by_text('Remember',exact=True).click()
            dialog.get_by_text('Forget', exact=True).wait_for()
        else:
            assert dialog.get_by_label('Assistant name').input_value()=='Finch'
            assert dialog.get_by_label('Memory 1').input_value()=='Scale 1:100'
            dialog.get_by_text('Forget',exact=True).click()
            dialog.get_by_text('Forget',exact=True).wait_for(state='detached')
        dialog.get_by_text('Close',exact=True).click()
    assert account.read(member.sub)['memories']==[]
    assert not errors, errors
    browser.close()
    print('PASS Chromium launch confirmation, cancellation, profile, remember and forget')
