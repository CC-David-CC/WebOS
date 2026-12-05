import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {copyFile, mkdir, readFile, readdir, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {fileURLToPath} from 'node:url';

export const threeDApps = ['scene-viewer', 'splat-studio', 'robot-workbench'];
const digest = data => createHash('sha256').update(data).digest('hex');
const schema = 'webos-component-build/1';
const receiptName = 'component-build.json';
const npmLock = id => id === 'scene-viewer' ? 'upstream/package-lock.json' : 'package-lock.json';

function source(checkout) {
  const git = (...args) => execFileSync('git', ['-C', checkout, ...args], {encoding:'utf8'}).trim();
  return {sourceCommit:git('rev-parse','HEAD'),sourceTree:git('rev-parse','HEAD^{tree}')};
}

function packagePath(name) {
  return typeof name === 'string' && /^[-A-Za-z0-9_./]+$/.test(name)
    && name.split('/').every(part => part && !part.startsWith('.')) && name !== receiptName;
}

export async function load3DApp(id, checkout, site, pin) {
  const receipt = JSON.parse(await readFile(path.join(site,receiptName),'utf8'));
  const {sourceCommit,sourceTree} = source(checkout);
  if (receipt.schema !== schema || receipt.component !== id || receipt.sourceCommit !== pin || sourceCommit !== pin ||
      receipt.sourceTree !== sourceTree || receipt.lockSHA256 !== digest(await readFile(path.join(checkout,npmLock(id)))) ||
      !Array.isArray(receipt.files)) throw Error('Invalid '+id+' build receipt');
  const names = new Set();
  const bundle = [];
  for (const record of receipt.files) {
    const name = record.path;
    if (!packagePath(name) || names.has(name)) throw Error('Invalid '+id+' artifact path');
    names.add(name);
    const bytes = await readFile(path.join(site,name));
    if (bytes.length !== record.bytes || digest(bytes) !== record.sha256) throw Error('Changed '+id+' artifact '+name);
    bundle.push({name,bytes});
  }
  if (!names.has('index.mjs')) throw Error('Missing '+id+' mount');
  return {receipt,bundle};
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const [id, checkoutArg, outputArg] = process.argv.slice(2);
  if (!checkoutArg || !outputArg || !threeDApps.includes(id)) {
    throw Error('Usage: node scripts/package_3d_app.mjs APP CHECKOUT NEW_OUTPUT_DIRECTORY');
  }
  const checkout = path.resolve(checkoutArg);
  const output = path.resolve(outputArg);
  if (output === checkout || output.startsWith(checkout+path.sep)) throw Error('Package output must be outside app source');
  const workingChanges = () => execFileSync('git',['-C',checkout,'status','--porcelain'],{encoding:'utf8'});
  if (workingChanges()) throw Error('Commit app source before packaging');
  const revision = source(checkout);
  const runNpm = args => execFileSync('npm',args,{cwd:checkout,stdio:'inherit'});
  if (id !== 'scene-viewer') runNpm(['ci','--no-audit','--no-fund']);
  runNpm(['run','build']);
  if (workingChanges() || source(checkout).sourceCommit !== revision.sourceCommit) throw Error('Build changed the app source');

  const files = [];
  const dist = path.join(checkout,'dist');
  async function collect(directory = '') {
    for (const entry of await readdir(path.join(dist,directory),{withFileTypes:true})) {
      const name = directory + entry.name;
      if (!packagePath(name)) throw Error('Invalid build output path '+name);
      if (entry.isDirectory()) {
        await collect(name+'/');
      } else {
        if (!entry.isFile()) throw Error('Invalid build output '+name);
        const data = await readFile(path.join(dist,name));
        files.push({path:name,bytes:data.byteLength,sha256:digest(data)});
      }
    }
  }
  await collect();
  if (!files.some(file => file.path === 'index.mjs')) throw Error('Missing dist/index.mjs');
  files.sort((a,b) => a.path.localeCompare(b.path));
  await mkdir(output);
  for (const file of files) {
    const target = path.join(output,file.path);
    await mkdir(path.dirname(target),{recursive:true});
    await copyFile(path.join(dist,file.path),target);
  }
  const receipt = {schema,component:id,...revision,lockSHA256:digest(await readFile(path.join(checkout,npmLock(id)))),files};
  await writeFile(path.join(output,receiptName), JSON.stringify(receipt,null,2)+'\n');
}
