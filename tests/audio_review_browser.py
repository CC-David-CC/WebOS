"""Run the packaged Files and chat bridges in the offline assistant_files_browser fixture."""
from hashlib import sha256
from playwright.sync_api import expect, sync_playwright
from assistant_files_browser import exercise, THREAD, TURN


def scenario(mode):
    def run(page, frame, begin, reply, click, ai):
        def catalog(turn):
            page.evaluate('focusChat()')
            begin('list', turn=turn)
            data=reply()
            assert data and 'Private.flac' not in str(data) and 'Lantern.wav' not in str(data)
            commands={cmd['id']:dict(turn=turn,id=data['id'],index=i)
                      for i,cmd in enumerate(data['commands']) if cmd['appId']=='files'}
            return data,commands

        first,commands=catalog(TURN)
        assert set(commands)=={'inspect-folder'} and 'convertOffers' not in first
        begin('execute',**commands['inspect-folder'],args={'query':'Lantern'})
        click('List files')
        listing=reply()
        assert listing['total']==3 and set(listing)=={'revision','directory','entries','total'}
        assert all(set(row)=={'path','directory','name'} for row in listing['entries'])
        assert page.evaluate('state.versions')==['Lantern.wav']
        assert not page.evaluate('state.reads')
        if mode=='expired':
            page.evaluate('clockOffset+=120001')
        elif mode=='refresh':
            page.evaluate("view('files').execute('list')")
        if ai:
            # Model a fresh saved turn through the wrapper's real start observer.
            page.route('**/ai-chat/api/agents/chat/Qwen', lambda route: route.fulfill(json={
                'status':'started', 'conversationId':THREAD, 'streamId':THREAD, 'generationCreatedAt':101}))
            frame.evaluate("""async()=>{const response=await fetch('/ai-chat/api/agents/chat/Qwen',{method:'POST'});
                             await response.json();}""")
            page.evaluate("""()=>{
              const receive=socket.onmessage;
              socket.onmessage=({data})=>receive({data:JSON.stringify({conversionGeneration:101,...JSON.parse(data)})});
            }""")
        data,commands=catalog('b'*32)
        if mode in ('refresh','expired'):
            assert set(commands)=={'inspect-folder'} and 'convertOffers' not in data
            return
        assert set(commands)=={'inspect-folder','review-open','review-convert'}
        assert data['conversionConsent']==data['conversionWrapper']==1
        if ai:assert data['reviewOffer']['index']==commands['review-open']['index']
        call=commands['review-convert']
        path='Lantern.wav'
        digest=sha256((call['id']+'\0'+path).encode()).hexdigest()
        assert data['convertOffers']==[dict(index=call['index'],revision=listing['revision'],digest=digest)]
        args=dict(path=path,revision=listing['revision'],format='flac')
        if mode=='wrong':args['path']='Private.flac'
        if mode=='options':args['argv']=['-i','file']
        if mode=='same-bytes':page.evaluate('state.revision++')
        begin('execute',**call,args=args)
        approve=page.get_by_role('button',name='Review in Files',exact=True)
        dialog=page.get_by_role('dialog',name='Convert audio')
        if mode in ('wrong','options'):
            assert not reply()
            expect(approve).to_have_count(0)
        else:
            expect(approve).to_be_visible()
            expect(page.get_by_role('dialog').last).to_contain_text('Lantern.wav')
            expect(page.get_by_role('dialog').last).to_contain_text('FLAC')
            if mode in ('stop','user-stop'):
                if mode=='user-stop':
                    page.route('**/ai-chat/api/agents/chat/abort', lambda route: route.fulfill(json={'status':'stopped'}))
                    frame.evaluate("""conversationId=>fetch('/ai-chat/api/agents/chat/abort',{method:'POST',
                        body:JSON.stringify({conversationId,generationCreatedAt:101})}).then(r=>r.json())""",THREAD)
                elif ai:
                    page.evaluate("""socket.onmessage({data:JSON.stringify({type:'cancel-convert',
                        id:[...socket.pending.keys()].at(-1),thread:socket.thread,revision:socket.revision})})""")
                else:
                    frame.evaluate("call=>rpc('cancel-convert',call)",call)
                expect(approve).to_have_count(0)
            else:
                if mode=='late':page.evaluate('state.holdVersion=true')
                click('Review in Files')
                if mode=='late':
                    page.wait_for_function('!!state.releaseVersion')
                    page.evaluate("""state.applications=false;
                        window.dispatchEvent(new Event('webos:assistant-tools-changed'));
                        state.releaseVersion();""")
                    page.wait_for_function("async()=>!(await view('files').inspect()).busy")
                elif mode=='same-bytes':
                    assert not reply()
                else:
                    assert reply()=={'status':'prepared'}
                    expect(dialog).to_be_visible()
                    expect(dialog.get_by_label('New filename')).to_have_value('Lantern.flac')
                    # User owns the prepared workflow. Chat withdrawal no longer closes it.
                    page.evaluate("window.dispatchEvent(new Event('webos:assistant-tools-changed'))")
                    expect(dialog).to_be_visible()
                    click('Cancel')
        expect(dialog).to_have_count(0)
        assert page.evaluate("state.writes===0 && !state.reads.length && !state.versions.includes('Private.flac')")
        expect(frame.locator('textarea')).to_have_value('Keep this unsent draft')
    return run


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        for app in ('ai-chat','open-webui'):
            if app=='ai-chat':
                exercise(browser,app,audio_check=scenario('user-stop'))
                print('PASS',app,'user-stop',flush=True)
            for name in ('handoff','same-bytes','expired','refresh','wrong','options','stop','late','phone'):
                exercise(browser,app,phone=name=='phone',audio_check=scenario(name))
                print('PASS',app,name,flush=True)
        browser.close()
