import {componentCommit} from './component-sources.mjs';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {readFile, lstat} from 'node:fs/promises';
import path from 'node:path';

export async function assembleBimcraft({root, site, put, registerFiles, sourceInputs}) {
  const checkout = path.join(root, 'apps/bimcraft');
  const git = (dir, ...args) => execFileSync('git', ['-C',dir,...args], {encoding:'utf8'}).trim();
  const hash = bytes => createHash('sha256').update(bytes).digest('hex');
  const pin = componentCommit(root, 'apps/bimcraft');
  const manifest = await readFile(path.join(site,'component-build.json'));
  const receipt = JSON.parse(manifest);
  if (receipt.schema !== 'webos-component-build/1' || receipt.component !== 'bimcraft' ||
      pin !== receipt.sourceCommit || pin !== git(checkout,'rev-parse','HEAD') ||
      receipt.sourceTree !== git(checkout,'rev-parse','HEAD^{tree}') ||
      receipt.vendorSHA256 !== hash(await readFile(path.join(checkout,'devshell/vendor.json')))) {
    throw Error('Building Modeler source or vendor pin mismatch');
  }
  const names = new Set();
  let total = 0, entry;
  for (const record of receipt.files) {
    const name = record.path;
    if ((name !== 'index.mjs' && !name.startsWith('native/')) ||
        name.split('/').some(part => !part || part.startsWith('.') || /[\\\x00-\x1f]/.test(part)) ||
        names.has(name)) throw Error('Invalid Building Modeler artifact path');
    names.add(name);
    const file = path.join(site,name);
    if (!(await lstat(file)).isFile()) throw Error('Expected regular artifact ' + name);
    const bytes = await readFile(file);
    if (bytes.length !== record.bytes || hash(bytes) !== record.sha256) throw Error('Artifact mismatch: ' + name);
    if (name === 'index.mjs') entry = bytes;
    else {
      await put('bimcraft/' + name.slice(7),bytes);
      total += bytes.length;
    }
  }
  if (!['index.html','LICENSE','NOTICE','TRADEMARKS.md','THIRD_PARTY.md','release.json'].every(f=>names.has('native/'+f)) ||
      !entry?.equals(execFileSync('git',['-C',checkout,'show','HEAD:webos/app.mjs']))) {
    throw Error('Building Modeler entry or notices missing');
  }
  const mount = [{name:'index.mjs',bytes:entry}];
  for (const [file, name] of [['binary-studio.mjs','binary-studio.mjs'],['binary-studio.css','workspace.css'],
    ['scoped-editor-storage.js',null]]) {
    const relative = 'assembly/viewer/' + file;
    const bytes = await readFile(path.join(root,relative));
    sourceInputs.set(relative, hash(bytes));
    if (name) mount.push({name,bytes});
    else { await put('bimcraft/'+file,bytes); total += bytes.length; }
  }
  await put('bimcraft/component-build.json',manifest);
  await registerFiles('bimcraft',mount);
  return {sourceCommit:pin,bytes:total,receiptSHA256:hash(manifest)};
}
