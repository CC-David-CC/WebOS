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
    page.on('pageerror', lambda error:print(error))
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
    page.add_script_tag(path=str(ROOT/'platform/desktop/active-system/desktop-apps.js'))
    page.evaluate("""() => {
        const host={signal:new AbortController().signal,desktop:{launch:id=>launches.push(id)}};
        const thread=crypto.randomUUID();
        for(const app of ['ai-chat','open-webui']){
          document.body.append(chatAssistantBar(host,{files:{request:accountRequest}},()=>active,app,
            ()=>({thread,selection:'Scale 1:100'})));
        }
    }""")
    page.set_default_timeout(4000)
    for index in (0,1):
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
    browser.close()
    print('PASS Chromium launch confirmation, cancellation, profile, remember and forget')
