import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {cp, mkdir, readFile} from 'node:fs/promises';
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
