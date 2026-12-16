"""Offline guest identity check. Set GUEST_VIEWER to a compiled viewer matching this tree.

The real Files and Text bundles share the checkout's in-memory storage. The
desktop host and session are synthetic. Playwright fulfills every route locally.
"""
from hashlib import sha256
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
VIEWER = Path(os.environ['GUEST_VIEWER'])
STORAGE = ROOT / 'platform/storage/active-system/storage/browser'
ORIGIN = 'https://guest.invalid'
TEMPLATE = 'Room booking at 9 am'
DRAFT = TEMPLATE + '. Bring the schedule.'


def exercise(browser, scenario):
    page = browser.new_page(service_workers='block', viewport={'width': 1366, 'height': 880})
    page.set_default_timeout(5000)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    modules = {'/' + key: STORAGE / key for key in
               ['temporary-files.mjs', 'mirror.mjs', 'verified-content.mjs', 'opfs/core.mjs', 'opfs/shared.mjs', 'opfs/store.mjs']}
    catalog = json.loads((VIEWER/'assets/desktop/apps.json').read_text())['apps']
    for app in ['files', 'text']:
        meta = next(item for item in catalog if item['id'] == app)
        code = VIEWER / meta['path']
        assert sha256(code.read_bytes()).hexdigest() == meta['sha256']
        modules['/' + app + '.mjs'] = code
        modules['/' + app + '.css'] = code.with_suffix('.css')

    def serve(route):
        path = route.request.url.removeprefix(ORIGIN)
        if path == '/':
            return route.fulfill(content_type='text/html', body="""
              <link rel="stylesheet" href="/files.css"><link rel="stylesheet" href="/text.css">
              <style>body {margin:0;display:flex} .window-content {height:100vh;width:50vw}</style><body></body>""")
        if path in modules and route.request.method == 'GET':
            return route.fulfill(path=modules[path], content_type='text/css' if path.endswith('.css') else 'text/javascript')
        print("Unexpected route", path)
        errors.append(path)
        return route.abort()

    page.route('**/*', serve)
    page.route_web_socket('**/*', lambda socket: socket.close())
    page.goto(ORIGIN)
    page.evaluate("""async template => {
      const {createTemporaryFiles} = await import('/temporary-files.mjs');
      const {files,mirror} = createTemporaryFiles(()=>true);
      const owner='guest', session={public:{sub:owner,kind:'anonymous',sid:crypto.randomUUID()}};
      const storage={workspaceOwner:()=>owner,
        workspaceFileContext:async()=>({owner,files,valid:()=>true}),
        workspaceMirrorContext:async()=>({owner,files:mirror,valid:()=>true,storage:'temporary'})};
      const desktop={windows:[],activateAccountFile:()=>false,appAvailable:id=>id==='text',
        updateAccountFileBinding(w,binding){window.binding=binding},
        openAccountFile(id,file){
          if(id!=='text'||file.acceptedRevision!==initial.acceptedRevision)throw Error('Wrong file binding');
          window.textReady=open(id,{...file,storage:'account'});
        }};
      async function open(app,launchContext) {
        const {mount}=await import('/'+app+'.mjs');
        const w={id:desktop.windows.length+1,title:app,app,launchContext,ownerSub:owner};
        desktop.windows.push(w);
        const view=mount({w,desktop,storage,session:()=>session,signal:new AbortController().signal});
        document.body.append(view.element);
        await view.ready;
        if(app==='text')window.editor=view;
      }
      window.files=files;
      window.bytes=async path=>new TextDecoder().decode((await files.read(path)).data);
      window.initial=await files.write('Plan.txt',template);
      await open('files');
    }""", TEMPLATE)
    page.get_by_text('Plan.txt', exact=True).first.dblclick()
    surface = page.locator('.cm-content')
    expect(surface).to_have_text(TEMPLATE)
    surface.click()
    page.keyboard.press('Control+End')
    page.keyboard.insert_text(DRAFT[len(TEMPLATE):])
    expect(surface).to_have_text(DRAFT)
    page.evaluate("""async scenario=>{
      const path='Plan.txt', original='Documents/Original.txt', previous={previousRevision:initial.acceptedRevision};
      const template=await bytes(path);
      if(scenario==='edit-back'){
        const v=await files.write(path,'different text',initial.sha256,previous);
        await files.write(path,template,v.sha256);
      }else if(scenario==='delete'){
        await files.remove(path,initial.sha256,previous);
        await files.write(path,template);
      }else{
        const v=await files.rename(path,original,initial.sha256,previous);
        if(scenario==='move-back')await files.rename(original,path,v.sha256);
        else await files.write(path,template);
      }
      window.replacement=await files.version(path);
    }""", scenario)
    save = page.get_by_role('button', name='Save', exact=True).first
    save.click()
    expect(page.locator('.webos-text-status')).to_contain_text('The saved file changed')
    expect(save).to_be_disabled()
    expect(surface).to_have_text(DRAFT)
    assert page.evaluate('async()=> (await editor.inspect()).dirty')
    copy = page.get_by_role('button', name='Save As', exact=True)
    dialog = page.get_by_role('dialog')
    copy.click()
    expect(dialog.get_by_role('textbox')).to_have_value('Plan - copy.txt')
    dialog.get_by_role('button', name='Cancel').click()
    expect(surface).to_have_text(DRAFT)
    assert page.evaluate("async()=> (await files.list('')).entries.every(x=>x.name!=='Plan - copy.txt')")
    copy.click()
    dialog.get_by_role('textbox').fill('Revision.txt')
    dialog.get_by_role('button', name='Save', exact=True).click()
    expect(page.locator('.webos-text-status')).to_contain_text('Saved to temporary Files')
    assert page.evaluate("bytes('Revision.txt')") == DRAFT
    assert page.evaluate("async()=> binding.acceptedRevision===(await files.version('Revision.txt')).acceptedRevision")
    surface.click()
    page.keyboard.press('Control+End')
    page.keyboard.insert_text(' Final.')
    save.click()
    expect(page.locator('.webos-text-status')).to_contain_text('Saved to temporary Files')
    assert page.evaluate("bytes('Revision.txt')") == DRAFT + ' Final.'
    assert page.evaluate("bytes('Plan.txt')") == TEMPLATE
    assert page.evaluate("files.version('Plan.txt')") == page.evaluate("replacement")
    if scenario == 'replace':
        assert page.evaluate("bytes('Documents/Original.txt')") == TEMPLATE
    assert not errors, errors
    page.close()
    print('PASS guest', scenario, 'conflict, cancelled copy, separate save, ordinary save')


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        for scenario in ('replace', 'move-back', 'delete', 'edit-back'):
            exercise(browser, scenario)
        browser.close()
