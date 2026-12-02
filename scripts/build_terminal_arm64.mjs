import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {createReadStream} from 'node:fs';
import {cp, mkdir, readFile, stat} from 'node:fs/promises';
import path from 'node:path';

const id = 'terminal-arm64';
const component = 'apps/' + id;
const builder = 'platform/runtime/active-system/tools/app-builder';
const runtimeFiles = [
  'LICENSE', 'LICENSE-MIT', 'THIRD-PARTY.md', 'dist/web.mjs', 'dist/_chunks/core.mjs',
  'dist/_chunks/client.mjs', 'dist/unkernel.wasm',
];

export async function buildTerminalArm64({root, output, inputs, recordSource, emitBuild, registerFiles}) {
  for (const name of ['index.mjs','workspace.mjs','runtime-lock.json','prepare-runtime.mjs']) {
    await recordSource(component + '/' + name);
  }
  await recordSource('scripts/build_terminal_arm64.mjs');
  const lock = JSON.parse(await readFile(path.join(root, component, 'runtime-lock.json')));
  const archive = path.resolve(inputs, 'unkernel.tgz');
  const disk = path.resolve(inputs, 'linux.erofs');
  const verified = async (file, sha256, size) => {
    const bytes = await readFile(file);
    if ((size !== undefined && size !== bytes.length) ||
        createHash('sha256').update(bytes).digest('hex') !== sha256) {
      throw Error('ARM64 build input mismatch: ' + file);
    }
  };
  await verified(archive, lock.runtime.sha256);
  await verified(disk, lock.disk.sha256, lock.disk.bytes);

  const runtime = path.join(output, 'assets/terminal/arm64', lock.disk.sha256);
  await mkdir(runtime, {recursive:true});
  execFileSync('tar', ['-xzf', archive, '-C', runtime, '--strip-components=1',
    ...runtimeFiles.map(file => 'package/' + file)]);
  await cp(disk, path.join(runtime, 'linux.erofs'));
  await cp(path.join(root, component, 'runtime-lock.json'), path.join(runtime, 'source.json'));

  await emitBuild({
    entryPoints:{index:component + '/index.mjs'},
    outdir:path.join(output, '.virtual-terminal-arm64'),
    outExtension:{'.js':'.mjs'},
    nodePaths:[path.join(root, builder, 'node_modules')],
  }, files => registerFiles(id, files, ['index.css']));
}

export async function buildLinuxX11Arm64({root, output, inputs, recordSource, emitBuild, registerFiles}) {
  const id = 'linux-x11-arm64';
  const component = 'apps/' + id;
  for (const name of ['index.mjs','screen.css','disk-lock.json','packages-lock.json','prepare-runtime.mjs','guest/session.sh']) {
    await recordSource(component + '/' + name);
  }
  const lockPath = path.join(root, component, 'disk-lock.json');
  const lock = JSON.parse(await readFile(lockPath));
  const disk = path.resolve(inputs, 'linux-x11.erofs');
  const hash = createHash('sha256');
  for await (const chunk of createReadStream(disk)) hash.update(chunk);
  if (hash.digest('hex') !== lock.sha256 || (await stat(disk)).size !== lock.bytes) {
    throw Error('Linux X11 (ARM64) image does not match its lock');
  }
  const directory = path.join(output, 'assets', id, lock.sha256);
  await mkdir(directory, {recursive:true});
  await cp(disk, path.join(directory, 'linux-x11.erofs'));
  await cp(lockPath, path.join(directory, 'source.json'));
  await cp(path.join(root, component, 'packages-lock.json'), path.join(directory,'packages-lock.json'));
  await emitBuild({
    entryPoints:{index:component + '/index.mjs'},
    outdir:path.join(output, '.virtual-linux-x11-arm64'),
    outExtension:{'.js':'.mjs'},
  }, files => registerFiles(id, files, ['index.css']));
}
