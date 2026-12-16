"""Offline Chromium check of assembled chat wrappers, Files, Text, registry and Desktop.

Run python -B tests/assistant_files_browser.py with Playwright installed.
FILES_VIEWER defaults to the files-viewer directory beside this checkout. The
FILES_DESKTOP_APPS override selects a candidate desktop-apps.js. The
renderer, in-memory account and chat transports are fixtures. All HTTP and
WebSocket traffic is intercepted. No account access or generation is needed.
"""
from hashlib import sha256
import json
import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright, expect
from browser_poll import wait_for_result
from assistant_calculator_browser import ROOT, DESKTOP, CHAT, THREAD, TURN, FRAME

VIEWER = Path(os.environ.get('FILES_VIEWER', ROOT.parent / 'files-viewer'))
OVERLAY = Path(os.environ.get('FILES_OVERLAY', VIEWER))
def asset(name):
    return OVERLAY/name if (OVERLAY/name).is_file() else VIEWER/name

DESKTOP_APPS = Path(os.environ.get('FILES_DESKTOP_APPS', asset('desktop-apps.js')))
SHELL = asset('app.js').read_text()
CLASS = SHELL.index('class Desktop {')
METHODS = SHELL[SHELL.index('function accountRevision('):SHELL.index('const reference =')] + \
          SHELL[CLASS:SHELL.index('\n}\n', CLASS)+2]
FIXTURE = Path(__file__).with_name('assistant_files') / 'host.js'
CATALOG = json.loads(asset('assets/desktop/apps.json').read_text())['apps']
PATH = 'Lantern-775.txt'
OTHER = 'dddd1111-2222-4333-8555-123456789abc'
HANDOFF = ('direct','delayed','wrong-id','wrong-thread','wrong-revision','denied','timeout',
           'unrelated','intervening','refresh','interrupted','revoke','expiry','stale','legacy','new-policy',
           'workspace','closed-files','pending-review','folder-refresh')


def exercise(browser, app, phone=False, draft=False, final_race=False, takeover=False, interrupt=None, conflict=None,
             handoff=None, reload_case=None, document_check=None, audio_check=None):
    page = browser.new_page(service_workers='block', viewport={'width':390 if phone else 1450,'height':900},
                            has_touch=True)
    page.set_default_timeout(4500)
    errors, tickets = [], []
    page.on('pageerror', lambda error: errors.append(str(error)))
    modules = {'/registry.mjs': asset('assets/desktop/command-registry.mjs')}
    editors = ('document-editor','spreadsheet') if document_check else ()
    for name in ('files','text',app,*editors):
        meta=next(m for m in CATALOG if m['id']==name)
        code=asset(meta['path'])
        assert sha256(code.read_bytes()).hexdigest()==meta['sha256']
        modules['/'+name+'.mjs']=code
        if name in ('files','text',*editors):
            css=code.with_suffix('.css')
            assert sha256(css.read_bytes()).hexdigest()==meta['files']['index.css']['sha256']
        if name in editors:
            for filename,entry in meta['files'].items():
                if filename.startswith(('chunks/','workers/')) and filename.endswith('.mjs'):
                    dependency=code.parent/filename
                    assert sha256(dependency.read_bytes()).hexdigest()==entry['sha256']
                    modules['/'+filename]=dependency

    def serve(route):
        url = route.request.url
        if url == DESKTOP+'/':
            return route.fulfill(content_type='text/html',body='<body style="margin:0"></body>')
        if url == CHAT+'/webos/start':
            bridge=FRAME.replace("action,request},originForDesktop", "action,request,conversionRenderer:request.turn},originForDesktop") if audio_check else FRAME
            return route.fulfill(content_type='text/html',body=f"<script>history.replaceState(null,'','/c/{THREAD}')</script>"+bridge+'<textarea></textarea>')
        if reload_case and url == CHAT+'/c/'+THREAD:
            announce = ("<script>parent.postMessage('webos:thread-changed',originForDesktop)</script>"
                        if reload_case=='normal' else '')
            return route.fulfill(content_type='text/html',body=FRAME+announce+'<textarea></textarea>')
        path = url.removeprefix(DESKTOP)
        if path in modules:
            return route.fulfill(path=modules[path],content_type='text/javascript')
        if path == '/ai-chat/webos-session':
            return route.fulfill(headers={'X-WebOS-WordCraft':'2'},body='ok')
        if handoff and path == '/ai-chat/c/'+THREAD:
            return route.fulfill(content_type='text/html',body='<textarea data-testid="text-input"></textarea>')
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

    page.route('**/*', serve)
    page.route_web_socket('**/*',lambda socket:socket.close())
    evaluate=page.evaluate
    try:
        page.goto(DESKTOP+'/')
        for name in ('files','text',*editors):
            page.add_style_tag(path=modules['/'+name+'.mjs'].with_suffix('.css'))
        page.add_script_tag(path=DESKTOP_APPS)
        page.add_script_tag(content=METHODS)
        page.add_script_tag(path=FIXTURE)
        if editors:
            page.add_script_tag(path=FIXTURE.with_name('documents.js'))
        transition = dict(mode=handoff,saved=THREAD,other=OTHER) if handoff else None
        evaluate('args=>setup(...args)',[app,'default' if draft else THREAD,phone,transition])
        ai = app=='ai-chat'
        page.locator('iframe').wait_for()
        frame = page.frames[1]
        if draft:
            frame.evaluate("async()=>{await fetch('/ai-chat/api/agents/chat/Qwen',{method:'POST'})}")
            assert tickets and tickets[0]
        if ai:
            page.wait_for_function('window.socket?.readyState===1')
            if draft:
                assert evaluate('socket.thread')=='draft/'+tickets[0]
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
            channel.wait_for_function('window.reply',polling=50)
            result=channel.evaluate('window.reply.result')
            if not ai:
                evaluate('result=>state.replies.push(result)',result)
            assert evaluate('checkPrivacy()')
            return result

        def offers(turn=TURN):
            begin('list',turn=turn)
            listing=reply()
            assert listing
            review=[i for i,c in enumerate(listing['commands'])
                    if c['appId']=='files' and c['id']=='review-open']
            if review and ai:
                assert len(review)==1
                metadata=listing['reviewOffer']
                digest=sha256((listing['id']+'\0'+PATH).encode()).hexdigest()
                assert metadata['digest']==digest and metadata['index']==review[0]
                assert metadata['revision']==evaluate("async()=>(await view('files').inspect()).revision")
                assert digest not in str(listing['commands']) and PATH not in str(listing)
            else:
                assert 'reviewOffer' not in listing
            return {c['id']:dict(id=listing['id'],index=i,turn=turn)
                    for i,c in enumerate(listing['commands']) if c['appId']=='files'}

        def click(label):
            page.get_by_role('button',name=label,exact=True).last.click()

        if audio_check:
            evaluate('state.audio=true')
            audio_check(page,frame,begin,reply,click,ai)
            assert not errors and not evaluate('state.errors'),errors
            return
        if document_check:
            document_check(page,frame,begin,reply,click)
            assert not errors and not evaluate('state.errors'),errors
            return

        def inspect(focus=True):
            if focus:evaluate('focusChat()')
            begin('execute',**offers()['inspect-folder'],args={'query':'Lantern'})
            click('List files')
            data=reply()
            assert data and data['total']==2 and {e['path'] for e in data['entries']}=={PATH,'Lantern.xlsx'},data
            return {'revision':data['revision'],'path':PATH}

        def review(args, focus=True):
            if focus:evaluate('focusChat()')
            begin('execute',**offers('b'*32)['review-open'],args=args)
            click('Review in Files')
            expect(page.locator('dialog[open]')).to_contain_text(PATH)
            expect(page.locator('dialog[open]').get_by_role('button',name='Open',exact=True)).to_be_visible()

        if handoff:
            assert draft and ai and handoff in HANDOFF

            def navigate(thread):
                frame.evaluate("to=>history.replaceState(null,'','/ai-chat/c/'+to)",thread)
                page.wait_for_function("to=>socket.readyState===1&&socket.thread===to",arg=thread)

            def unavailable():
                assert 'review-open' not in offers('d'*32)
                assert evaluate('!state.reads.length&&!state.writes&&state.lists===state.initialLists')
                expect(page.locator('dialog[open]')).to_have_count(0)

            def recovery():
                notice=page.get_by_text(re.compile(r'list .*again',re.I)).last
                expect(notice).to_be_visible()

            if handoff in ('legacy','new-policy'):
                inspect()
                evaluate('state.initialLists=state.lists')
                if handoff=='new-policy':
                    evaluate("state.policyRevision='r2'")
                navigate(THREAD)
                unavailable()
                assert not evaluate('state.claims.length')
                recovery()
            elif handoff=='interrupted':
                begin('execute',**offers()['inspect-folder'],args={'query':'Lantern'})
                expect(page.get_by_role('button',name='List files',exact=True)).to_be_visible()
                evaluate('state.initialLists=state.lists')
                navigate(THREAD)
                expect(page.get_by_role('button',name='List files',exact=True)).to_have_count(0)
                assert evaluate('!state.claims.length&&!state.proof&&!state.lists')
                unavailable()
            else:
                args=inspect()
                old=offers()['review-open']
                proof=evaluate('state.initialLists=state.lists;state.proof')
                assert proof['draft']=='draft/'+tickets[0]
                if handoff=='pending-review':
                    review(args)
                if handoff=='expiry':
                    evaluate('clockOffset+=110000')
                target=OTHER if handoff=='unrelated' else THREAD
                navigate(target)
                page.wait_for_function('state.claims.length===1')
                assert evaluate('state.claims[0]')==dict(thread=target, first=True, message={
                    'type':'claim-listing','id':proof['id'],'draft':proof['draft']})
                assert evaluate('state.draftSocket.readyState===3')
                if handoff=='pending-review':
                    expect(page.locator('dialog[open]')).to_have_count(0)
                    unavailable()
                elif handoff=='folder-refresh':
                    page.locator('[data-app=files]').get_by_role('button',name='Refresh',exact=True).click()
                    wait_for_result(page, '''async revision=>{
                      const files=await view('files').inspect();
                      return !files.busy&&files.hasListing&&files.revision!==revision;
                    }''',arg=args['revision'])
                    assert evaluate('state.lists===state.initialLists+1')
                    evaluate('state.initialLists=state.lists;focusChat();state.deliver()')
                    recovery()
                    unavailable()
                elif handoff in ('workspace','closed-files'):
                    if handoff=='workspace':
                        evaluate('desktop.current++')
                    else:
                        evaluate("desktop.requestWindowClose(desktop.windows.find(w=>w.app==='files'))")
                    evaluate('state.deliver()')
                    recovery()
                    if handoff=='workspace':
                        evaluate('desktop.current--')
                    else:
                        assert evaluate('desktop.windows.length===1')
                    unavailable()
                elif handoff=='intervening':
                    navigate(OTHER)
                    navigate(THREAD)
                    evaluate('state.deliver()')
                    unavailable()
                elif handoff=='revoke':
                    evaluate('''()=>{
                      state.applications=false;
                      window.dispatchEvent(new Event('webos:assistant-tools-changed'));
                    }''')
                    page.wait_for_function('socket.readyState===3')
                    evaluate('''()=>{
                      state.deliver();
                      state.applications=true;
                      window.dispatchEvent(new Event('webos:assistant-tools-changed'));
                    }''')
                    page.wait_for_function('socket.readyState===1')
                    unavailable()
                elif handoff=='unrelated':
                    unavailable()
                    navigate(THREAD)
                    unavailable()
                elif handoff in ('wrong-id','wrong-thread','wrong-revision','denied','timeout'):
                    unavailable()
                    recovery()
                    if handoff=='timeout':
                        evaluate('state.deliver()')
                        unavailable()
                    if handoff=='denied':
                        # A fresh human-approved inspection remains available.
                        assert inspect()['path']==PATH
                        assert 'review-open' in offers()
                else:
                    if handoff=='delayed':
                        begin('list',turn='c'*32)
                        page.wait_for_timeout(75)
                        assert not evaluate('window.reply')
                        evaluate('state.deliver()')
                        listing=reply()
                        assert any(c['id']=='review-open' for c in listing['commands'])
                    fresh=offers('b'*32)['review-open']
                    assert fresh['id']!=old['id']
                    begin('execute',**old,args=args)
                    refused=reply()
                    assert refused is None or refused.get('error')
                    assert evaluate('state.lists===state.initialLists&&!state.reads.length')
                    if handoff=='expiry':
                        evaluate('clockOffset+=10001')
                        begin('execute',**fresh,args=args)
                        assert reply()['error']
                        unavailable()
                    elif handoff=='refresh':
                        evaluate('window.previousSocket=socket')
                        frame.evaluate('location.reload()')
                        page.wait_for_function('socket!==previousSocket&&socket.readyState===1')
                        unavailable()
                    else:
                        for invalid in [dict(args,path='Unlisted.txt'),dict(args,path='Lantern.xlsx'),
                                        dict(args,revision=args['revision']+1)]:
                            begin('execute',**offers()['review-open'],args=invalid)
                            assert reply()['error']
                        assert evaluate('!state.reads.length&&state.lists===state.initialLists')
                        review(args)
                        assert evaluate('!state.reads.length')
                        if handoff=='stale':
                            evaluate('state.replaceAt=1')
                        click('Open')
                        result=reply()
                        if handoff=='stale':
                            assert result is None and evaluate('desktop.windows.length===2')
                        else:
                            assert result==dict(status='opened',path=PATH)
                            assert evaluate('currentDocumentMatches()')
                            # A duplicate ack cannot recreate the consumed page.
                            evaluate('state.deliver();focusChat()')
                            assert 'review-open' not in offers()
                        assert evaluate('state.lists===state.initialLists')
                assert evaluate('state.claims.length===1')
            if handoff!='refresh':
                expect(frame.locator('textarea')).to_have_value('Keep this unsent draft')
            assert evaluate('checkPrivacy()&&!state.errors.length&&!state.writes')
            assert not errors,errors
            print('PASS',app,'phone' if phone else 'wide','draft listing transition',handoff)
            return

        assert list(offers())==['inspect-folder']
        begin('execute',**offers()['inspect-folder'],args={'path':'Lantern-775.txt'})
        assert reply()['error']
        assert evaluate('!state.lists&&desktop.windows.length===1')
        begin('execute',**offers()['inspect-folder'],args={})
        approve=page.get_by_role('button',name='List files',exact=True)
        approve.evaluate('b=>b.click()')
        assert evaluate('desktop.windows.length===1&&!state.lists')
        click('Cancel')
        assert reply()['error']
        if takeover:
            evaluate("state.holdList=true")
            begin('execute',**offers()['inspect-folder'],args={'query':'Lantern'})
            click('List files')
            page.wait_for_function("typeof state.listReady==='function'")
            page.locator('[data-app=files] .caption-text').click()
            evaluate("state.holdList=false;state.listReady()")
            response=reply()
            assert response is None or response.get("error")
            assert evaluate("desktop.windows.length===2&&desktop.active===2&&!state.reads.length")
            wait_for_result(page, "async()=>(await view('files').inspect()).hasListing")
            evaluate("focusChat()")
            assert 'review-open' not in offers()
            review(inspect())
            evaluate('clockOffset+=120001')
            assert reply() is None
            expect(page.locator('dialog[open]')).to_have_count(0)
            assert evaluate("!state.reads.length")
        evaluate('state.initialVersions=state.versions.length')
        args=inspect()
        assert evaluate('desktop.windows.length===2&&state.initialVersions===state.versions.length&&!state.reads.length')
        if not phone:
            assert evaluate("desktop.active===1&&desktop.windows[0].tileSide==='left'&&desktop.windows[1].tileSide==='right'")
        for wrong in ('Unlisted.txt','Lantern.xlsx','../Lantern-775.txt'):
            begin('execute',**offers()['review-open'],args={**args,'path':wrong})
            assert reply()['error']
        assert evaluate('state.initialVersions===state.versions.length&&!state.reads.length')
        assert not errors,errors
        stale=offers()['review-open']
        evaluate('clockOffset+=120001')
        begin('execute',**stale,args=args)
        assert reply()['error'] and 'review-open' not in offers()
        assert evaluate('state.initialVersions===state.versions.length&&!state.reads.length')
        # Files itself must reject a synthetic submit even after Desktop consent.
        review(inspect())
        dialog=page.locator('dialog[open]')
        dialog.get_by_role('button',name='Open',exact=True).evaluate('b=>{b.click();b.form.requestSubmit()}')
        assert evaluate('!state.reads.length&&desktop.windows.length===2')
        expect(dialog).to_be_visible()
        click('Cancel')
        assert reply()=={'status':'cancelled'}

        if not draft:
            # Leave while the app owns its confirmation, then revisit A.
            review(inspect())
            second='dddd1111-2222-4333-8555-123456789abc'
            def navigate(to):
                frame.evaluate("""([ai,to])=>{
                    history.replaceState(null,'',(ai?'/ai-chat':'')+'/c/'+to)
                    if(!ai)parent.postMessage('webos:thread-changed','https://desktop.invalid');
                }""",[ai,to])
            navigate(second)
            expect(page.locator('dialog[open]')).to_have_count(0)
            if ai:
                page.wait_for_function('socket.readyState===3')
                assert not evaluate('window.reply')
            else:
                assert reply() is None
            navigate(THREAD)
            if ai:page.wait_for_function('socket.readyState===1')
            assert 'review-open' not in offers()
            assert evaluate('!state.reads.length')
        evaluate("focusChat()")
        frame.evaluate("parent.postMessage({type:'webos:direct-command',text:'/files'},'https://desktop.invalid')")
        click('List files')
        expect(page.locator('.chat-assistant-bar')).to_contain_text(PATH)
        assert evaluate('!state.reads.length')
        assert 'review-open' not in offers()

        def revoke():
            evaluate('''()=>{
              state.count=state.replies.length;state.applications=false;
              window.dispatchEvent(new Event('webos:assistant-tools-changed'));
            }''')
            expect(page.locator('dialog[open]')).to_have_count(0)
            if ai:
                page.wait_for_function('socket.readyState===3')
                assert evaluate('state.count===state.replies.length&&!window.reply')
            else:
                assert reply() is None
                begin('list',turn=TURN)
                assert reply() is None
            evaluate('''()=>{
              state.applications=true;window.dispatchEvent(new Event('webos:assistant-tools-changed'));
            }''')
            if ai:page.wait_for_function('socket.readyState===1')
            assert 'review-open' not in offers()

        review(inspect())
        revoke()
        assert evaluate('!state.reads.length&&desktop.windows.length===2')
        review(inspect())
        evaluate('state.holdRead=true')
        click('Open')
        page.wait_for_function('typeof state.readReady==="function"')
        revoke()
        evaluate('state.holdRead=false;state.readReady()')
        wait_for_result(page, "async()=>!(await view('files').inspect()).busy")
        assert evaluate('desktop.windows.length===2')

        # Equal bytes with a newer accepted revision must fail the Files read.
        review(inspect())
        evaluate('state.replaceAt=state.reads.length+1')
        click('Open')
        assert reply() is None
        assert evaluate('desktop.windows.length===2')
        first_review=inspect()
        review(first_review)
        if final_race:
            evaluate('state.replaceAt=state.reads.length+2')
        if interrupt:
            evaluate('state.readReady=null;state.holdAt=state.reads.length+2')
        click('Open')
        if interrupt:
            page.wait_for_function("typeof state.readReady==='function'")
            assert evaluate("async()=>!(await view('text').inspect()).loaded")
            # The Text window has launched. Wait for a transport round trip
            # without releasing its final read. No success may be reported.
            channel.evaluate("()=>new Promise(resolve=>setTimeout(resolve,150))")
            assert not channel.evaluate("window.reply"), 'Reported success before the editor loaded'
            before=evaluate("state.replies.length")
            if interrupt=='pending':
                # Drop the original chat authority without releasing the held
                # Text read. Reapprove with a fresh independent request.
                revoke()
                wait_for_result(page, "async()=>!(await view('files').inspect()).busy")
                assert evaluate("async()=>(await view('text').inspect()).loading")
                review(inspect())
                click('Open')
                result=reply()
                assert result is None or (result.get('error') and not result.get('status')),result
                assert evaluate("async()=>desktop.windows.length===3&&(await view('text').inspect()).loading")
                evaluate('state.readReady()')
                page.wait_for_function("currentDocumentMatches()")
                assert evaluate("!state.writes&&checkPrivacy()")
                assert not errors,errors
                print('PASS',app,'retry while first editor load pending rejected')
                return
            if interrupt=='revoke':
                evaluate("state.applications=false;window.dispatchEvent(new Event('webos:assistant-tools-changed'))")
            else:
                navigate(second)
            if ai:
                page.wait_for_function('socket.readyState===3')
            else:
                assert reply() is None
            evaluate('state.readReady()')
            wait_for_result(page, "async()=>!view('text')||!(await view('text').inspect()).loading")
            if interrupt=='navigate':
                navigate(THREAD)
                if ai:page.wait_for_function('socket.readyState===1')
            channel.evaluate("()=>new Promise(resolve=>setTimeout(resolve,150))")
            if ai:
                assert not evaluate('window.reply') and evaluate("state.replies.length")==before
            else:
                assert channel.evaluate("window.reply.result") is None
            assert evaluate("desktop.windows.length<=3&&!state.writes&&checkPrivacy()")
            expect(frame.locator('textarea')).to_have_value('Keep this unsent draft')
            assert not errors,errors
            print('PASS',app,'held Text read',interrupt,'no early, late or stale success')
            return
        result=reply()
        if final_race:
            wait_for_result(page, "async()=>!!view('text')&&(await view('text').inspect()).loadError")
            assert not evaluate("document.querySelector('.cm-content')?.textContent===marker")
            assert result is None or (result.get('error') and not result.get('status')), result
            assert evaluate('!state.writes&&checkPrivacy()')
            # A writer has now supplied different current contents. The
            # failed empty editor must be reused with its exact geometry.
            evaluate('replaceSavedText()')
            evaluate('''()=>{
              const w=window.failedEditor=desktop.windows.find(w=>w.app==='text');
              desktop.activateWindow(w);
              delete w.restore;delete w.tileSide;delete w.tileSlot;
              Object.assign(w,{x:774,y:64,w:594,h:668});
              desktop.render();
              window.geometry=JSON.stringify(windowRect(w));
            }''')
            frame.locator('textarea').click()
            assert evaluate('desktop.active===1')
            fresh=inspect(focus=False)
            assert fresh['revision']!=first_review['revision']
            review(fresh,focus=False)
            click('Open')
            retried=reply()
            assert retried==dict(status='opened',path=PATH),retried
            assert evaluate("currentDocumentMatches()"),'Retry acknowledged before current bytes loaded'
            assert evaluate('''desktop.windows.length===3&&desktop.windows[2]===failedEditor&&
                JSON.stringify(windowRect(failedEditor))===geometry&&!failedEditor.tileSide&&
                !state.writes&&checkPrivacy()''')
            expect(frame.locator('textarea')).to_have_value('Keep this unsent draft')
            assert not errors,errors
            print('PASS',app,'stale final read rejected, fresh approved retry loaded current bytes in same window')
            return
        assert result==dict(status='opened',path=PATH),result
        page.wait_for_function("document.querySelector('.cm-content')?.textContent===marker")
        if takeover:
            close="app=>desktop.requestWindowClose(desktop.windows.find(w=>w.app===app))"
            first,second=('text','files') if phone or ai else ('files','text')
            evaluate(close,first)
            assert evaluate('desktop.windows.length===2')
            assert evaluate('desktop.active===2' if phone else "desktop.windows[0].tileSide==='left'")
            evaluate(close,second)
            assert evaluate('desktop.windows.length===1&&desktop.active===1&&!desktop.windows[0].tileSide')
            expect(frame.locator('textarea')).to_have_value('Keep this unsent draft')
            assert evaluate('!state.writes&&checkPrivacy()')
            assert not errors,errors
            print('PASS',app,'phone' if phone else 'wide','takeover, pending expiry and close order',first,second)
            return
        # Existing dirty Text must activate without another file read.
        assert evaluate("!desktop.windows[2].launchContext.commandSignal")
        if phone:
            assert evaluate("desktop.active===3&&desktop.windows[2].returnTo===2&&desktop.windows[1].returnTo===1")
        else:
            assert evaluate("desktop.active===1&&desktop.windows[2].tileSide==='right'")
        editor=page.locator('.cm-content')
        def stale_editor(dirty, same_bytes=False):
            evaluate("""async()=>{
              window.previousEditor=desktop.windows[2];
              window.previousView=view('text');
              window.previousDocument=(await previousView.inspect()).documentId;
              window.previousBuffer=document.querySelector('.cm-content').textContent;
              window.previousVersion=previousEditor.launchContext.acceptedRevision;
            }""")
            assert evaluate("async()=>(await view('text').inspect()).dirty") is dirty
            if same_bytes:
                evaluate('state.revision++')
            else:
                evaluate('replaceSavedText()')
            frame.locator('textarea').click()
            assert evaluate('desktop.active===1')
            review(inspect(focus=False),focus=False)
            click('Open')
            stale=reply()
            assert stale==dict(status='stale',path=PATH),stale
            assert evaluate("""async()=>{
              const state=await view('text').inspect();
              return desktop.windows.length===3&&desktop.windows[2]===previousEditor&&
                view('text')===previousView&&state.documentId===previousDocument&&state.loaded&&
                previousEditor.launchContext.acceptedRevision===previousVersion&&
                document.querySelector('.cm-content').textContent===previousBuffer;
            }""")
            assert evaluate("async()=>(await view('text').inspect()).dirty") is dirty
            text=page.locator('.webos-text')
            expect(text.locator('.webos-text-status')).to_be_visible()
            expect(text.locator('.webos-text-status')).to_contain_text(re.compile('saved file.*changed',re.I))
            expect(text.get_by_role('button',name='Save',exact=True)).to_be_disabled()
            copy=text.get_by_role('button',name='Save As',exact=True)
            expect(copy).to_be_visible()
            expect(copy).to_be_enabled()
            assert evaluate("!state.writes&&checkPrivacy()")
            expect(frame.locator('textarea')).to_have_value('Keep this unsent draft')
            assert not errors,errors
            print('PASS',app,'changed', 'revision' if same_bytes else 'bytes',
                  'stale and Save As offered, preserved', 'dirty' if dirty else 'clean','editor')
        editor.click()
        if conflict:
            stale_editor(False, same_bytes=conflict=='equal')
            return
        editor.press('Control+a')
        editor.press_sequentially('Unsaved local edits')
        wait_for_result(page, "async()=>(await view('text').inspect()).dirty")
        if reload_case:
            assert app=='open-webui' or reload_case=='copy'
            inspect()
            begin('list',turn=TURN)
            listing=reply()
            assert type(listing.get('documentConsent')) is int and listing['documentConsent']==1 and PATH not in str(listing) and 'documentToken' not in str(listing),listing.keys()
            if reload_case == "copy":
                from assistant_text_brokers import check_text_listing
                check_text_listing(listing, app)
            commands={c['id']:dict(id=listing['id'],index=i,turn=TURN)
                      for i,c in enumerate(listing['commands']) if c['appId']=='text'}
            assert not any(PATH in str(item) for item in listing['commands'])
            begin('execute',**commands['inspect-document'],args={})
            expect(page.locator('dialog[open]')).to_contain_text('Share document details?')
            expect(page.locator('dialog[open]')).to_contain_text(PATH)
            expect(page.locator('dialog[open]')).to_contain_text('Unsaved changes')
            click('Run')
            token=reply()['editToken']
            copy=commands['review-save-copy']
            begin('execute',**copy,args={'editToken':token})
            click('Run')
            dialog=page.locator('dialog.webos-text-dialog[open]')
            expect(dialog).to_contain_text('requested a copy')
            if reload_case=='copy':
                evaluate('state.allowCopy=true')
                dialog.locator('input').first.fill('Approved.txt')
                dialog.get_by_role('button',name='Save',exact=True).click()
                result=reply()
                assert result=={'committed':True},result
                assert evaluate('state.writes===1')
                begin('execute',**commands['inspect-document'],args={})
                denied=reply()
                assert denied is None or denied.get('error'),denied
                expect(page.locator('dialog[open]')).to_have_count(0)
                assert evaluate('checkPrivacy()')
                assert not errors,errors
                print('PASS Text actual app',app,'commit marker retained, stale list rejected')
                return
            evaluate("window.oldCopy=document.querySelector('dialog.webos-text-dialog[open] form')")
            with page.expect_event('framenavigated',predicate=lambda f:f==frame):
                frame.evaluate('location.reload()')
            frame.wait_for_load_state('load')
            expect(page.locator('dialog[open]')).to_have_count(0)
            assert evaluate('!oldCopy.isConnected')
            evaluate('oldCopy.requestSubmit()')
            if reload_case=='late':
                frame.evaluate("parent.postMessage('webos:thread-changed',originForDesktop)")
            begin('execute',**copy,args={'editToken':token})
            denied=reply()
            assert denied is None or denied.get('error'),denied
            assert 'review-open' not in offers()
            assert evaluate("!state.writes&&checkPrivacy()")
            expect(editor).to_have_text('Unsaved local edits')
            assert evaluate("async()=>(await view('text').inspect()).dirty")
            review(inspect())
            click('Cancel')
            assert reply()=={'status':'cancelled'}
            assert not errors,errors
            print('PASS',app,reload_case,'reload dismissed copy, cleared old list and kept unsaved Text')
            return
        count=evaluate('state.reads.length')
        if not phone:
            composer=frame.locator('textarea')
            assert evaluate('desktop.active===3')
            # A script can move DOM focus but cannot change Desktop activation.
            evaluate("window.dispatchEvent(new Event('blur'))")
            frame.evaluate("document.querySelector('textarea').focus()")
            assert evaluate("document.activeElement.tagName==='IFRAME'&&desktop.active===3")
            editor.click()
            composer.tap()
            assert evaluate("document.activeElement.tagName==='IFRAME'&&desktop.active===1")
            editor.click()
            # Tab directly into the chat through a parent tab stop.
            evaluate('''()=>{
              const frame=document.querySelector('iframe'),input=document.createElement('input');
              input.id='tab-start';frame.before(input);input.focus();
            }''')
            page.keyboard.press('Tab')
            assert evaluate("document.activeElement.tagName==='IFRAME'&&desktop.active===1")
            evaluate("document.getElementById('tab-start').remove()")
            editor.click()
            assert evaluate('desktop.active===3')
            composer.click()
            assert evaluate("document.activeElement.tagName==='IFRAME'&&desktop.active===1")
            assert evaluate("!document.querySelector('dialog[open]')&&desktop.windows.length===3")
        # No synthetic Desktop activation before re-inspection on wide screens.
        review(inspect(focus=phone))
        click('Open')
        assert reply()==dict(status='activated',path=PATH)
        assert evaluate("desktop.active===3&&desktop.windows.length===3")
        assert evaluate('state.reads.length')==count
        expect(editor).to_have_text('Unsaved local edits')
        assert evaluate("async()=>(await view('text').inspect()).dirty")
        expect(frame.locator('textarea')).to_have_value('Keep this unsent draft')
        assert evaluate("!state.writes&&!state.errors.length&&state.reads.every(p=>p===path)&&checkPrivacy()")
        assert not errors,errors
        assert evaluate("new TextDecoder().decode(bytes)===marker")
        if not phone and not draft:
            stale_editor(True)
        print('PASS',app,'phone' if phone else 'wide','draft' if draft else 'saved',
              'filtered disclosure, TTL, consent, revocation, revision, paired Text, unsaved editor, no writes')
    except Exception:
        print('ERROR',app,errors,evaluate('window.state && ({errors:state.errors,lists:state.lists,versions:state.versions,reads:state.reads,windows:desktop.windows.map(w=>w.app)})'))
        raise
    finally:
        page.close()


if __name__=='__main__':
    for name in ('desktop-apps.js','app.js','assets/desktop/apps.json','assets/desktop/command-registry.mjs'):
        source=DESKTOP_APPS if name=='desktop-apps.js' else asset(name)
        print(name,sha256(source.read_bytes()).hexdigest())
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
        for mode in HANDOFF:
            exercise(browser,'ai-chat',draft=True,handoff=mode)
        exercise(browser,'ai-chat',draft=True,handoff='direct',phone=True)
        exercise(browser,'ai-chat')
        exercise(browser,'open-webui')
        exercise(browser,'ai-chat',draft=True)
        exercise(browser,'open-webui',phone=True)
        exercise(browser,'ai-chat',conflict='clean')
        exercise(browser,'open-webui',conflict='clean')
        exercise(browser,'ai-chat',conflict='equal')
        exercise(browser,'open-webui',conflict='equal')
        exercise(browser,'ai-chat',final_race=True)
        exercise(browser,'open-webui',final_race=True)
        exercise(browser,'ai-chat',interrupt='pending')
        exercise(browser,'open-webui',interrupt='pending')
        exercise(browser,'ai-chat',interrupt='revoke')
        exercise(browser,'open-webui',interrupt='navigate')
        exercise(browser,'open-webui',takeover=True)
        exercise(browser,'ai-chat',takeover=True)
        exercise(browser,'ai-chat',phone=True,takeover=True)
        for mode in ('silent','late','normal'):
            exercise(browser,'open-webui',reload_case=mode)
        browser.close()
