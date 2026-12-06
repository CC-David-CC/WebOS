import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { lstat, readFile, realpath } from 'node:fs/promises';
import path from 'node:path';
import { componentCommit } from './component-sources.mjs';

const prefix = 'assets/model-library/';
const assetPath = /^electronics\/kicad\/(?:[\w+-][\w.+-]*\/)+[\w+-][\w.+-]*\.glb$/;
const hash = bytes => createHash('sha256').update(bytes).digest('hex');

export async function assembleKiCadModels({ root, checkout, put }) {
  const source = 'assets/glbs';
  const pin = componentCommit(root, source);
  const git = (...args) => execFileSync('git', ['-C', checkout, ...args], {maxBuffer:8 * 1024 * 1024});
  if (git('rev-parse', 'HEAD').toString().trim() !== pin ||
      git('rev-parse', '--show-toplevel').toString().trim() !== await realpath(checkout)) {
    throw Error('The GLB library checkout must match the WebOS assets/glbs pin.');
  }
  const manifest = git('show', 'HEAD:manifests/kicad-3d-glb.json');
  const catalog = JSON.parse(manifest);
  if (catalog.schema !== 'webos-glb-catalog/1' || catalog.tier !== 'web' ||
      !/^[0-9a-f]{40,64}$/.test(catalog.revision) ||
      !Array.isArray(catalog.assets) || !catalog.assets.length || catalog.count !== catalog.assets.length) {
    throw Error('Invalid KiCad asset manifest.');
  }

  const base = await realpath(checkout);
  const names = new Set();
  let totalBytes = 0;
  for (const entry of catalog.assets) {
    if (typeof entry.path !== 'string' || !assetPath.test(entry.path) || names.has(entry.path) ||
        !/^[a-f0-9]{64}$/.test(entry.sha256) || !Number.isSafeInteger(entry.bytes) || entry.bytes < 12) {
      throw Error('Invalid KiCad model entry: ' + entry.path);
    }
    names.add(entry.path);
    const file = path.join(base, entry.path);
    if (!(await lstat(file)).isFile() || await realpath(file) !== file) throw Error('Invalid KiCad asset path: ' + entry.path);
    const bytes = await readFile(file);
    if (bytes.byteLength !== entry.bytes || hash(bytes) !== entry.sha256 || bytes.readUInt32LE(0) !== 0x46546c67 ||
        bytes.readUInt32LE(4) !== 2 || bytes.readUInt32LE(8) !== entry.bytes) {
      throw Error('KiCad model differs from the catalog, or Git LFS content is missing: ' + entry.path);
    }
    await put(prefix + catalog.revision + '/' + entry.path, bytes);
    totalBytes += bytes.length;
  }
  if (catalog.totalBytes !== totalBytes) throw Error('KiCad catalog byte count differs from the packaged models.');
  for (const name of ['LICENSES.md','CC-BY-SA-4.0.txt']) {
    await put(prefix + 'licenses/kicad/' + name, git('show', 'HEAD:licenses/kicad/' + name));
  }
  await put(prefix + 'kicad-3d-glb.json', manifest);
  return {sourceCommit:pin, revision:catalog.revision, catalogSHA256:hash(manifest), models:names.size, bytes:totalBytes};
}
