import {test} from 'node:test';
import assert from 'node:assert/strict';
import path from 'node:path';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import vm from 'node:vm';

// Exercise the builder without requiring unrelated engine or deployment inputs.
const source = await readFile(new URL('../scripts/build_viewer.mjs', import.meta.url), 'utf8');
function block(start) {
  const a = source.indexOf(start);
  const b = source.indexOf('\n}', a);
  assert.ok(a >= 0 && b > a);
  return source.slice(a, b + 2);
}
const registration = block("if (flags['--open-webui']");
const script = new vm.Script(`(async () => {
  ${block('async function registerFiles')}
  ${registration}
})()`);
const hash = bytes => createHash('sha256').update(bytes).digest('hex');
const wrapper = Buffer.from('export const title = "Open WebUI";');
const input = 'apps/open-webui/webos/app.mjs';
async function assemble(flag) {
  const apps = [{id: 'ai-chat'}], sourceInputs = new Map(), output = new Map();
  await script.runInNewContext({
    flags: {'--open-webui': flag}, root: '.', path: path.posix, apps, sourceInputs, hash,
    readFile: async name => { assert.equal(name, input); return wrapper; },
    put: async (name, bytes) => output.set(name, bytes),
  });
  return {apps, sourceInputs, output};
}

test('omitting Open WebUI preserves the existing registry', async () => {
  const {apps, sourceInputs, output} = await assemble(undefined);
  assert.deepEqual(apps, [{id: 'ai-chat'}]);
  assert.equal(sourceInputs.size + output.size, 0);
});
test('reject unsupported Open WebUI values', async () => {
  await assert.rejects(assemble('yes'), /Use --open-webui enabled/);
});
test('append the signed-in launcher and record its source and bundle hashes', async () => {
  assert.match(source, /const knownFlags = \[.*'--open-webui'/);
  assert.ok(source.indexOf(registration) > source.lastIndexOf('await assembleBimcraft('));
  assert.ok(source.indexOf(registration) < source.indexOf("await put('assets/desktop/apps.json'"));
  const {apps, sourceInputs, output} = await assemble('enabled');
  assert.deepEqual(apps.map(app => app.id), ['ai-chat', 'open-webui']);
  const entry = apps[1];
  const digest = hash(wrapper);
  assert.equal(sourceInputs.get(input), digest);
  assert.equal(entry.sha256, digest);
  const bundle = hash(JSON.stringify({'index.mjs': {bytes: wrapper.length, sha256: digest}}));
  assert.equal(entry.path, 'assets/desktop/apps/open-webui/' + bundle + '/index.mjs');
  assert.deepEqual([...output], [[entry.path, wrapper]]);
});
