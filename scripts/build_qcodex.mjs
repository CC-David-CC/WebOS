import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {createReadStream} from 'node:fs';
import {gzipSync} from 'node:zlib';
import {copyFile, lstat, mkdir, mkdtemp, readFile, rename, rm, writeFile} from 'node:fs/promises';
import path from 'node:path';

const app = 'apps/qcodex';
const builder = 'platform/runtime/active-system/tools/app-builder';
const armLock = 'apps/terminal-arm64/runtime-lock.json';
const runtimeFiles = [
  'LICENSE', 'LICENSE-MIT', 'THIRD-PARTY.md', 'dist/web.mjs',
  'dist/_chunks/core.mjs', 'dist/_chunks/client.mjs', 'dist/unkernel.wasm',
];
const hash = data => createHash('sha256').update(data).digest('hex');
const digest = value => typeof value === 'string' && /^[a-f0-9]{64}$/.test(value);

// Browser caches often discard 206 responses. Supply independent, immutable
// full responses instead. Only the qcodex copy of the pinned worker is adapted.
async function publicParts(target, lock) {
  const {publicDisk} = await import('../apps/qcodex/guest/public-disk.mjs');
  const js = path.join(target,'dist/web.mjs');
  let web = await readFile(js,'utf8');
  if (hash(web) !== '525ee66c4c0126d8d8a4d075662e07b81b2a60f6b303c77833b1f0e30fdb8633') {
    throw Error('Review qcodex disk adapter before changing unkernel');
  }
  const disk = lock.disk.sha256, blockSize = 512*1024, parts = [];
  const directory = path.join(target,'parts');
  await mkdir(directory);
  const total = createHash('sha256');
  for await (const raw of createReadStream(path.join(target,'linux.erofs'),{highWaterMark:blockSize})) {
    if (raw.length !== Math.min(blockSize,lock.disk.bytes-parts.length*blockSize)) throw Error('Short qcodex disk read');
    total.update(raw);
    const zipped = gzipSync(raw,{level:6});
    const digest = hash(zipped);
    await writeFile(path.join(directory,digest),zipped);
    parts.push([digest,zipped.length,hash(raw)]);
  }
  if (total.digest('hex') !== disk) throw Error('Disk changed while packing qcodex');
  const manifest = {disk,bytes:lock.disk.bytes,blockSize,parts};
  const preamble = 'const __webosReadPublicDisk = ('+publicDisk.toString()+')('+JSON.stringify(manifest)+');\n';
  const substitutions = [
    ['function inlineWorkerUrl(code) {', 'function inlineWorkerUrl(code) {\n\tcode = '+JSON.stringify(preamble)+' + code;',1],
    ['fetch(t,{headers:{range:', '__webosReadPublicDisk(t,{headers:{range:',1],
    ['fetch(this.url,', '__webosReadPublicDisk(this.url,',3],
  ];
  for (const [from,to,count] of substitutions) {
    const segments = web.split(from);
    if (segments.length !== count+1) throw Error('Unexpected qcodex worker shape');
    web = segments.join(to);
  }
  await writeFile(js,'// WebOS qcodex public disk adapter, 2026-12-17. See guest/public-disk.mjs.\n'+web);
  await writeFile(path.join(target,'parts.json'),JSON.stringify(manifest)+'\n');
}

async function buildRuntime(root, inputs, target) {
  const source = await readFile(path.join(root, app, 'runtime-lock.json'));
  const lock = JSON.parse(source);
  const {runtime} = JSON.parse(await readFile(path.join(root, armLock)));
  const guestLock = await readFile(path.join(root, app, 'guest/guest-lock.json'));
  const guest = JSON.parse(guestLock);
  if (lock.runtime !== runtime.source || !digest(runtime.sha256) || !digest(lock.disk?.sha256) ||
      !Number.isSafeInteger(lock.disk.bytes) || lock.disk.bytes <= 0 ||
      guest.disk?.sha256 !== lock.disk.sha256 || guest.disk.bytes !== lock.disk.bytes ||
      !digest(guest.binary?.sha256) || guest.runtime?.sha256 !== runtime.sha256 ||
      !digest(lock.notices?.sha256) || !Number.isSafeInteger(lock.notices.bytes) || lock.notices.bytes <= 0) {
    throw Error('Inconsistent qcodex runtime locks');
  }
  // Extract only the browser runtime and its notices from the verified archive.
  // All inputs are local. The qcodex image has its own checksum and namespace.
  const archive = await readFile(path.resolve(inputs, 'unkernel.tgz'));
  if (hash(archive) !== runtime.sha256) throw Error('qcodex unkernel.tgz digest mismatch');
  await mkdir(target);
  execFileSync('tar', ['-xzf','-', '-C',target, '--strip-components=1',
    '--no-same-permissions','--no-same-owner', ...runtimeFiles.map(name => 'package/' + name)],
    {input:archive});
  for (const name of runtimeFiles) {
    const file = await lstat(path.join(target, name));
    if (!file.isFile() || !file.size) throw Error('Missing qcodex runtime file ' + name);
  }
  const image = path.join(target, 'linux.erofs');
  await copyFile(path.resolve(inputs, 'linux.erofs'), image);
  if ((await lstat(image)).size !== lock.disk.bytes) throw Error('qcodex linux.erofs size mismatch');
  const sha = createHash('sha256');
  for await (const chunk of createReadStream(image)) sha.update(chunk);
  if (sha.digest('hex') !== lock.disk.sha256) throw Error('qcodex linux.erofs digest mismatch');
  await publicParts(target,lock);
  for (const [name,expected] of [['QCODEX-NOTICES.txt',lock.notices],['QCODEX-NOTICES-SUPPLEMENT.txt',lock.supplement]]) {
    const notices = await readFile(path.resolve(inputs, name));
    if (!digest(expected?.sha256) || !notices.length || notices.length !== expected.bytes || hash(notices) !== expected.sha256) {
      throw Error('qcodex native notices mismatch for ' + name);
    }
    await writeFile(path.join(target, name), notices);
  }
  await writeFile(path.join(target, 'guest-lock.json'), guestLock);
  await writeFile(path.join(target, 'source.json'), source);
  return lock.disk.sha256;
}

// Same notices as the Terminal package. The serialize add-on omits its
// upstream LICENSE, so use the app builder's reviewed license supplement.
async function xtermNotices(root, recordSource) {
  const read = async name => {
    const relative = builder + '/' + name;
    await recordSource(relative);
    return readFile(path.join(root, relative));
  };
  const packages = JSON.parse(await read('package.json')).devDependencies;
  const supplements = JSON.parse(await read('dependency-notices.json'));
  const notices = [];
  for (const [name, expected] of [
    ['xterm', 'b569f629d00f2626a8100df2a1798210535621e42164dfd426a6fe5aac7b0ccd'],
    ['addon-fit', 'e256f01188af527e4d06d21d06fbf785ae9c50d4b328bf03cbe0ba7f0aa4228f'],
    ['addon-serialize', 'b569f629d00f2626a8100df2a1798210535621e42164dfd426a6fe5aac7b0ccd'],
  ]) {
    const id = '@xterm/' + name, version = packages[id];
    const modulePath = 'node_modules/' + id + '/';
    const pkg = JSON.parse(await read(modulePath + 'package.json'));
    if (pkg.name !== id || pkg.version !== version || pkg.license !== 'MIT') {
      throw Error('Unexpected qcodex dependency ' + id);
    }
    const prefix = 'licenses/@xterm-' + name + '-' + version + '/';
    let source = modulePath + 'LICENSE';
    if (name === 'addon-serialize') {
      const supplement = supplements[id + '@' + version];
      source = 'notices/xterm-addon-serialize-' + version + '.txt';
      if (supplement?.path !== source || supplement.sha256 !== expected || supplement.license !== pkg.license) {
        throw Error('Invalid qcodex xterm notice supplement');
      }
      notices.push({name:prefix + 'provenance.json',bytes:Buffer.from(JSON.stringify(supplement,null,2) + '\n')});
    }
    const bytes = await read(source);
    if (hash(bytes) !== expected) throw Error('Changed qcodex license for ' + id);
    notices.push({name:prefix + 'LICENSE.txt',bytes});
  }
  return notices;
}

export async function buildQcodex({root, output, inputs, recordSource, emitBuild, registerFiles}) {
  for (const item of [
    'scripts/build_qcodex.mjs', armLock, builder + '/package-lock.json',
    ...['guest-lock.json', 'install-apks.mjs', 'prepare-guest.py', 'public-disk.mjs', 'qcodex'].map(name => app + '/guest/' + name),
  ]) await recordSource(item);
  const notices = await xtermNotices(root, recordSource);
  const scratch = await mkdtemp(path.join(output, '.qcodex-build-'));
  try {
    const runtime = path.join(scratch, 'runtime');
    const disk = await buildRuntime(root, inputs, runtime);
    // The same viewer build path as ARM64 supports deferred kernel and
    // account-home imports. emitBuild records every bundled JS and CSS input.
    await emitBuild({
      entryPoints:{index:app + '/index.mjs'},
      outdir:path.join(scratch, 'app'),
      outExtension:{'.js':'.mjs'},
      nodePaths:[path.join(root, builder, 'node_modules')],
    }, async files => {
      for (const name of ['index.mjs', 'index.css']) {
        if (!files.some(file => file.name === name && file.bytes.length)) throw Error('Missing qcodex ' + name);
      }
      const directory = path.join(output, 'assets/qcodex');
      await mkdir(directory, {recursive:true});
      await rename(runtime, path.join(directory, disk));
      await registerFiles('qcodex', [...files, ...notices], ['index.css']);
    });
  } finally {
    await rm(scratch, {recursive:true, force:true});
  }
}
