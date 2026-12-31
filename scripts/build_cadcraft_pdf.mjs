// Reproduce both installed entries before replacing the code for the PDF workflow.
import {createHash} from 'node:crypto';
import {mkdir, readFile, writeFile} from 'node:fs/promises';
import path from 'node:path';
import {build, version} from 'esbuild';

const [previous, proposed, output] = process.argv.slice(2);
if (!previous || !proposed || !output || process.argv.length !== 5) {
  throw Error('Usage: build_cadcraft_pdf.mjs PREVIOUS PROPOSED OUTPUT');
}
if (version !== '0.28.2') throw Error('Use esbuild 0.28.2 to reproduce the installed entries');
const entries = {cadcraft:'assembly/viewer/cadcraft-app.mjs', qcodex:'apps/qcodex/index.mjs'};

async function compile(dir, label, app, entry) {
  const root = path.resolve(dir);
  const outdir = path.join(path.resolve(output), label, app);
  const result = await build({
    absWorkingDir:root, entryPoints:{index:entry}, bundle:true,
    nodePaths:[path.join(root,'platform/runtime/active-system/tools/app-builder/node_modules')],
    outdir, outExtension:{'.js':'.mjs'}, platform:'browser', format:'esm',
    target:'es2022', minify:false, legalComments:'eof', metafile:true, write:false,
    loader:{'.woff':'file','.woff2':'file','.ttf':'file','.svg':'file','.png':'file'},
  });
  const inputs = {};
  for (const name of Object.keys(result.metafile.inputs).sort()) {
    if (path.isAbsolute(name) || name.split('/').includes('..')) throw Error('Unexpected input ' + name);
    inputs[name] = createHash('sha256').update(await readFile(path.join(root,name))).digest('hex');
  }
  const pending = new Set(app === 'qcodex' ? ['index.mjs','index.css'] : ['index.mjs']);
  await mkdir(outdir, {recursive:true});
  for (const file of result.outputFiles) {
    const name = path.relative(outdir, file.path);
    if (!pending.delete(name)) throw Error('Unexpected output ' + name);
    await writeFile(file.path, file.contents, {flag:'wx'});
  }
  if (pending.size) throw Error('Incomplete ' + app + ' entry');
  await writeFile(path.join(outdir,'inputs.json'), JSON.stringify(inputs,null,2) + '\n', {flag:'wx'});
  console.log(label, app, Object.keys(inputs).length, 'sources');
}

for (const [label, source] of Object.entries({previous, proposed})) {
  for (const [app, entry] of Object.entries(entries)) await compile(source, label, app, entry);
}
