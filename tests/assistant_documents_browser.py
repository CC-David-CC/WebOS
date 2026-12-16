"""Real mounted editors via both chat wrappers, with intercepted transports and a memory-only picker.

Set FILES_VIEWER to the assembled viewer root. FILES_OVERLAY may select a sparse candidate.
"""
import json
import os
from playwright.sync_api import expect, sync_playwright
from assistant_files_browser import exercise, TURN


def check(editor):
    sheet = editor == 'spreadsheet'
    extension = '.codisheet' if sheet else '.codidoc'
    command = 'read-cell' if sheet else 'inspect'
    args = dict(sheet=0,row=0,column=0) if sheet else {}

    def run(page, frame, begin, reply, click):
        evaluate = page.evaluate
        dialog = page.locator('.codi-confirm-dialog[open]')
        window = page.locator('[data-app="'+editor+'"]').last

        def listing():
            begin('list', turn=TURN)
            result = reply()
            assert result
            for private in ('documentToken','Budget','North','South','Costs'):
                assert private not in json.dumps(result)
            return result

        def execute(snapshot, name=command, fields=args):
            index, = (i for i,c in enumerate(snapshot['commands']) if c['appId']==editor and c['id']==name)
            begin('execute', id=snapshot['id'], index=index, args=fields, turn=TURN)

        def stale(snapshot, name=command, fields=args):
            execute(snapshot,name,fields)
            response = reply()
            assert response is None or set(response)=={'error'},response
            expect(dialog).to_have_count(0)

        def open_file(side, during=False):
            target = '/'+side+'/Budget'+extension
            # Test the real picker handler even while a modal confirmation owns focus.
            window.get_by_role('button',name='Open from My files',exact=True,include_hidden=True).evaluate('b=>b.click()')
            page.wait_for_function('typeof state.picker==="function"')
            if during:
                expect(dialog).to_have_count(0)
                result = reply()
                assert result is None or set(result)=={'error'}
            assert all(c['appId']!=editor for c in listing()['commands'])
            evaluate('p=>{const choose=state.picker;state.picker=null;choose(p)}',target)
            page.wait_for_function("""([app,path])=>{
              const win=desktop.windows.find(w=>w.app===app);
              const doc=win.documentEditor||win.spreadsheet;
              return doc.path===path && !view(app).lifecycle.snapshot().pending;
            }""",arg=[editor,target])
            page.wait_for_function('app=>codiDesktopCommands.list().some(c=>c.appId===app&&c.documentToken)',arg=editor)

        def current(side):
            snapshot = listing()
            assert type(snapshot.get('documentConsent')) is int and snapshot['documentConsent']==1
            execute(snapshot)
            expect(dialog).to_contain_text('/'+side+'/Budget'+extension)
            if sheet:
                expect(dialog).to_contain_text('A1')
                expect(dialog).to_contain_text('Costs')
            click('Run')
            result = reply()
            assert side in result['value' if sheet else 'text']
            return snapshot

        def date_validation():
            cell = dict(sheet=0, row=0, column=2)

            def approved(name, **fields):
                execute(listing(), name, {**cell, **fields})
                for label in ('Costs','C1','/South/Budget.codisheet'):
                    expect(dialog).to_contain_text(label)
                if 'value' in fields:
                    expect(dialog).to_contain_text(fields['value'])
                click('Run')
                return reply()

            before = approved('read-cell')
            assert (before['value'],before['display']) == ('46374','2026-12-18')
            revision = before['revision']
            rejected = approved('set-cell',value='2026-02-29',revision=revision)
            assert rejected == {
                'status':'rejected', 'code':'invalid_date', 'revision':revision,
                'error':'Cell unchanged. Use a real date in YYYY-MM-DD format.'
            }, rejected
            assert approved('read-cell',revision=revision) == before
            # A correction gets a separate listing and an independent trusted click.
            saved = approved('set-cell',value='2028-02-29',revision=revision)
            assert saved['revision'] == revision+1 and saved['dirty'] is True
            after = approved('read-cell',revision=revision+1)
            assert after['display']=='2028-02-29' and after['value']!=before['value']

        initial = listing()
        assert 'documentConsent' not in initial
        evaluate('app=>desktop.launch(app).id',editor)
        page.wait_for_function('app=>!!view(app)?.lifecycle && !view(app).lifecycle.snapshot().pending',arg=editor)
        open_file('North')
        first = current('North')
        open_file('South')
        stale(first)
        if sheet:
            stale(first,'inspect',{})
        south = current('South')
        open_file('North')
        stale(first)
        stale(south)
        same = current('North')
        open_file('North')
        stale(same)
        prior = listing()
        execute(prior)
        expect(dialog).to_contain_text('/North/Budget')
        open_file('South',during=True)
        current('South')
        if sheet:
            date_validation()
        assert evaluate('state.writes')==0
        expect(frame.locator('textarea')).to_have_value('Keep this unsent draft')

    return run


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
        for client in ('ai-chat','open-webui'):
            exercise(browser,client,reload_case='copy')
            for editor in ('document-editor','spreadsheet'):
                exercise(browser,client,document_check=check(editor))
                print('PASS',client,editor,'load, replacement, return, same file, pending approval and fresh read')
        browser.close()
