"""Run offline blank turns through both brokers, production wrappers and compiled editors.

Use FILES_VIEWER for the assembled site, FILES_DESKTOP_APPS to preview a host.
Only the model response, account and chat transports are simulated.
"""
import asyncio
import os
from concurrent.futures import Future, ThreadPoolExecutor
from queue import Queue, Empty
from playwright.sync_api import sync_playwright, expect
from assistant_files_browser import exercise
from test_blank_editors import ROOT, PROMPTS, render_ai, render_ui, origin, uid
from assistant_calculator_browser import THREAD


def scenario(client, app, *, draft=False, lost=False):
    kind = 'document' if app=='document-editor' else 'workbook'
    prompt = PROMPTS[app]

    def run(page, frame, begin, reply, click):
        dialog = page.locator('.codi-confirm-dialog[open]')
        events = Queue()
        sent = []
        credentials = {}
        if client=='open-webui':
            helper = (ROOT/'apps/open-webui/src/lib/utils/webosBlank.js').read_text()
            frame.add_script_tag(type='module', content=helper+"""
                sessionStorage.webosParent='https://desktop.invalid';
                const socket={id:'test-session',connected:true};
                const current=()=>({chat:location.pathname.split('/').pop(),user:'test-user',socket});
                window.blankRpc=async (data)=>{
                    const event={chat_id:current().chat,message_id:data.blank.message,
                      data:{type:'webos:commands',data}};
                    if (data.action==='list' && !await awaitBlankThread(event,current)) throw Error('thread');
                    return new Promise(resolve=>receiveBlank(event,resolve,current));
                };
            """)
            frame.wait_for_function('!!window.blankRpc')

        def wire(event):
            future = Future()
            data=event['data']
            events.put((data['action'], data['request'], future, data))
            return future.result(timeout=12)

        def rpc(action, request):
            future = Future()
            events.put((action, request, future, None))
            return future.result(timeout=12)

        def render(turn):
            if client=='ai-chat':
                return render_ai(rpc,prompt,draft=draft,turn=turn)
            return asyncio.run(render_ui(rpc,prompt,credentials=credentials[turn],wire=wire))

        def submit(turn, decision=None, lose=False):
            credentials.setdefault(turn, origin(prompt))
            credentials[turn][0].update(chat_id=THREAD,session_id='test-session',user_id='test-user')
            start = len(sent)
            with ThreadPoolExecutor(1) as pool:
                result = pool.submit(render,turn)
                while not result.done():
                    try:
                        action, request, pending, packet = events.get(timeout=.04)
                    except Empty:
                        continue
                    try:
                        sent.append((action,request))
                        assert request['explicitBlank']==app
                        if packet:
                            frame.evaluate("""data=>{
                                window.reply=undefined;
                                blankRpc(data).then(result=>window.reply={result});
                            }""",packet)
                        else:
                            begin(action,**request)
                        if action=='execute':
                            assert request['args']=={} and request['index']==0 and decision
                            assert request['turn']==sent[-2][1]['turn']
                            expect(dialog).to_contain_text('Blank and unsaved')
                            click(decision)
                        response=reply()
                        if action=='execute' and lose:
                            response=None
                        pending.set_result(response)
                    except BaseException as error:
                        pending.set_exception(error)
                        raise
                text=result.result()
            expected=['list','execute'] if decision else []
            if client=='open-webui' and lose:
                expected.append('cancel-blank')
            assert [k for k,_ in sent[start:]]==expected
            return text

        cancelled = uid()
        assert 'cancelled' in submit(cancelled,'Cancel')
        assert 'No blank editor' in submit(cancelled)
        assert page.evaluate('app=>!desktop.windows.some(w=>w.app===app)', app)
        launched = uid()
        answer = submit(launched,'Open blank '+kind,lost)
        assert ('could not be confirmed' if lost else 'Nothing was saved.') in answer,answer
        assert 'No blank editor' in submit(launched)
        expect(dialog).to_have_count(0)
        assert page.evaluate("""app=>{
            const wins = desktop.windows.filter(w=>w.app===app);
            const state=wins[0]?.documentEditor || wins[0]?.spreadsheet;
            return wins.length===1 && state?.loaded && state.edits===0 && !state.dirty;
        }""",app)
        assert page.evaluate('state.writes')==0
        expect(frame.locator('textarea')).to_have_value('Keep this unsent draft')
        print('PASS', client, 'draft' if draft else 'saved', app,
              'lost reply' if lost else 'confirmed', 'no replay or save')

    return run


if __name__=='__main__':
    os.environ['WEBOS_BLANK_EDITORS']='1'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
        for client,draft in [('ai-chat',False), ('ai-chat',True), ('open-webui',False)]:
            for app in PROMPTS:
                for lost in [False,True]:
                    exercise(browser,client,draft=draft,document_check=scenario(client,app,draft=draft,lost=lost))
        browser.close()
