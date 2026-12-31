// Rebuild only the QCodex browser entry. Both roots must contain the
// dependencies of the deployed entry at their original relative paths.
import {createHash} from 'node:crypto';
import {mkdir,readFile,writeFile} from 'node:fs/promises';
import path from 'node:path';
import {build,version} from 'esbuild';

const [previous,proposed,output]=process.argv.slice(2);
if(!previous||!proposed||!output||process.argv.length!==5) {
  throw Error('Usage: build_solidcraft_drafts.mjs PREVIOUS PROPOSED OUTPUT');
}
if(version!=='0.28.2')throw Error('Use esbuild 0.28.2 for this bundle');
const builder='platform/runtime/active-system/tools/app-builder';
const allowed=new Set(['index.mjs','index.css']);
async function compile(source,label) {
  const root=path.resolve(source);
  const outdir=path.join(path.resolve(output),label);
  const response=await build({
    absWorkingDir:root,entryPoints:{index:'apps/qcodex/index.mjs'},
    nodePaths:[path.join(root,builder,'node_modules')],
    outdir,outExtension:{'.js':'.mjs'},bundle:true,platform:'browser',
    format:'esm',target:'es2022',minify:false,legalComments:'eof',
    metafile:true,write:false,
    loader:{'.woff':'file','.woff2':'file','.ttf':'file','.svg':'file','.png':'file'},
  });
  const entries=Object.keys(response.metafile.inputs);
  const inputs={};
  for(const name of entries) {
    if(path.isAbsolute(name)||name.split('/').includes('..'))throw Error('Unexpected source '+name);
    const data=await readFile(path.join(root,name));
    inputs[name]=createHash('sha256').update(data).digest('hex');
  }
  const pending=new Set(allowed);
  await mkdir(outdir,{recursive:true});
  for(const file of response.outputFiles) {
    const name=path.relative(outdir,file.path);
    if(!pending.delete(name))throw Error('Unexpected bundle output '+name);
    await writeFile(file.path,file.contents);
  }
  if(pending.size)throw Error('Incomplete browser entry');
  await writeFile(path.join(outdir,'sources.json'),JSON.stringify(inputs,null,2)+'\n');
  console.log(label,entries.length,'source files');
}
await compile(previous,'previous');
await compile(proposed,'proposed');
