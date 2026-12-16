import assert from 'node:assert/strict';
import test from 'node:test';
import {mountAccountApp} from '../assembly/viewer/account-app.mjs';

for (const guest of [true, false]) {
  test((guest ? 'Guest' : 'Account') + ' Files loads its own converter only while mounted', async t => {
    class Element extends EventTarget {
      style = {};
      replaceChildren() {}
      remove() {}
    }
    globalThis.HTMLElement = Element;
    globalThis.document = {baseURI:'https://desktop.invalid/', createElement:() => new Element()};
    globalThis.window = {CODI_VIEWER_PROFILE:{apps:['files']}};
    t.after(() => {
      delete globalThis.document;
      delete globalThis.HTMLElement;
      delete globalThis.window;
    });
    const owner = 'files-test', w = {id:1, title:'Files'};
    let valid = true, disposed = 0, starts = 0, finish, api;
    const session = {public:{kind:guest ? 'anonymous' : 'registered', sub:owner, sid:'initial'}};
    const host = {
      w, signal:new AbortController().signal, session:() => session,
      desktop:{windows:[w]},
      storage:{workspaceOwner:() => owner,
        workspaceFileContext:async () => ({owner, valid:() => valid, files:{temporary:guest}})},
      tools:{
        createFFmpeg(...args) {
          assert.deepEqual(args, []);
          starts++;
          return new Promise(resolve => { finish = () => resolve({dispose() { disposed++; }}); });
        },
      },
    };
    const mounted = mountAccountApp(props => {
      api = props;
      return {element:new Element(), dispose() {}};
    }, host, 'files');
    await mounted.ready;
    t.after(() => mounted.dispose());
    assert.equal(starts, 0);
    const ok = api.createFFmpeg('ignored');
    finish();
    (await ok).dispose();
    assert.equal(disposed, 1);
    const pending = api.createFFmpeg();
    if (guest) host.desktop.windows = [];
    else valid = false;
    finish();
    await assert.rejects(pending, {name:'AbortError'});
    assert.equal(disposed, 2);
    await assert.rejects(api.createFFmpeg(), {name:'AbortError'});
    assert.equal(starts, 2);
  });
}
