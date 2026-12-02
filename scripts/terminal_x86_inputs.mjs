import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';

export const x86Runtime = Object.freeze({
  'libv86.js':'1b41074f7a5604f528dac6842baf7afccd79d7370b97ea3241944c275b67bec1',
  'v86.wasm':'2f0c4150f266415b754a84a32e6f8e4c975a1d3abb94c78b047fa30027db1ef1',
  'seabios.bin':'73e3f359102e3a9982c35fce98eb7cd08f18303ac7f1ba6ebfbe6cdc1c244d98',
  'vgabios.bin':'a4bc0d80cc3ca028c73dafa8fee396b8d054ce87ebd8abfbd31b06b437607880',
  'vmlinuz':'3d0c734693b5614c665529413aeb339ededd54112c38c463602db932ec43ceae',
});

function verify(bytes, name, expected) {
  if (createHash('sha256').update(bytes).digest('hex') !== expected) {
    throw Error('x86 build input mismatch: ' + name);
  }
  return bytes;
}

export async function readX86Input(directory, name, sha256) {
  return verify(await readFile(path.join(directory, name)), name, sha256);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  if (process.argv.length !== 3) throw Error('Use node terminal_x86_inputs.mjs NEW_OUTPUT_DIRECTORY');
  const output = path.resolve(process.argv[2]);
  const metadata = JSON.parse(await readFile(new URL('../apps/linux/assets/terminal/v2/image.json',import.meta.url)));
  const base = 'https://ksu.codes/';
  const files = [[metadata.path, metadata.sha256], ...Object.entries(x86Runtime).map(
    ([name, hash]) => ['assets/terminal/v86/' + name, hash])];
  const verified = await Promise.all(files.map(async ([name, hash]) => {
    const response = await fetch(base + name);
    if (!response.ok) throw Error('x86 input unavailable: ' + name);
    return [path.basename(name), verify(Buffer.from(await response.arrayBuffer()), name, hash)];
  }));
  await mkdir(output);
  for (const [file, bytes] of verified) await writeFile(path.join(output,file), bytes);
}
