/** Build the three affected app bundles without rebuilding the ARM64 guest. */
import {build,version} from 'esbuild';
import {createHash} from 'node:crypto';
import {execFileSync} from 'node:child_process';
import {readFile,writeFile,mkdir,readdir} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
import path from 'node:path';

if(process.argv.length!==4)throw Error('Use build_guitarcraft_edition.mjs SOURCE_TREE NEW_OUTPUT_DIRECTORY');
if(version!=='0.28.2')throw Error('Use the edition’s esbuild 0.28.2');
const root=path.resolve(process.argv[2]);
const output=path.resolve(process.argv[3]);
const sha=data=>createHash('sha256').update(data).digest('hex');
const inputs=new Map();
const record=async relative=>{
  if(relative.startsWith('<'))return;
  if(path.isAbsolute(relative)||relative.split('/').some(n=>n==='..'||!n))throw Error('Unexpected input '+relative);
  const digest=sha(await readFile(path.join(root,relative)));
  if(inputs.has(relative)&&inputs.get(relative)!==digest)throw Error('Changed build input '+relative);
  inputs.set(relative,digest);
};
await mkdir(output);
const dir='apps/guitarcraft/webos';
const here=path.join(root,dir);
const core=path.join(here,'generated');
execFileSync(process.execPath,[path.join(here,'native-catalog.mjs')],{cwd:root,stdio:'inherit'});
const {buildGuitarCraft}=await import(pathToFileURL(path.join(here,'build.mjs')));
const compiled=await buildGuitarCraft({build},core);
await mkdir(path.join(output,'guitarcraft'));
for(const {name,bytes} of compiled){
  if(!['NOTICE.txt','index.mjs','studio_bg.wasm'].includes(name))throw Error('Unexpected GuitarCraft file');
  await writeFile(path.join(output,'guitarcraft',name),bytes,{flag:'wx'});
}
for(const name of await readdir(here)){
  if(/\.(?:mjs|css|sh)$/.test(name)||name==='native-catalog.json')await record(dir+'/'+name);
}
const filesEntry="import {mount as appMount} from '@webos/files';import {mountAccountApp} from './assembly/viewer/account-app.mjs';export function mount(host){return mountAccountApp(options=>appMount({...options,commands:host.commands}),host,'files');}";
for(const id of ['files','qcodex']){
  const outdir=path.join(output,id);
  const runtime='platform/runtime/active-system/tools/app-builder/node_modules';
  const options=id==='files'?
    {stdin:{contents:filesEntry,resolveDir:root,sourcefile:'<viewer-files>',loader:'js'},
      nodePaths:[path.join(root,'node_modules')]}:
    {entryPoints:{index:'apps/qcodex/index.mjs'},nodePaths:[path.join(root,runtime)]};
  const result=await build({
    ...options,absWorkingDir:root,outdir,bundle:true,platform:'browser',format:'esm',target:'es2022',
    minify:false,legalComments:'eof',metafile:true,write:false,outExtension:{'.js':'.mjs'},
    loader:{'.woff':'file','.woff2':'file','.ttf':'file','.svg':'file','.png':'file'},
  });
  await mkdir(outdir);
  for(const f of result.outputFiles){
    const name=path.basename(f.path).replace(/^stdin\./,'index.');
    if(!['index.mjs','index.css'].includes(name))throw Error('Unexpected app file '+name);
    await writeFile(path.join(outdir,name),f.contents,{flag:'wx'});
  }
  for(const relative of Object.keys(result.metafile.inputs))await record(relative);
}
await writeFile(path.join(output,'sources.json'),JSON.stringify(Object.fromEntries([...inputs].sort()),null,2)+'\n');
console.log(inputs.size,'assembled inputs for GuitarCraft, Files and qcodex');
