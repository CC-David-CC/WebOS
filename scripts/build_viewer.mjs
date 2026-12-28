/** Assemble the existing viewer and public account apps; never builds a replacement shell. */
import {build} from 'esbuild';
import {assembleKiCadModels} from './assemble_kicad_models.mjs';
import {load3DApp, threeDApps} from './package_3d_app.mjs';
import {componentCommit, isGitObjectId} from './component-sources.mjs';
import {createHash} from 'node:crypto';
import {readFile,writeFile,mkdir,readdir,lstat,mkdtemp,rm} from 'node:fs/promises';
import {fileURLToPath,pathToFileURL} from 'node:url';
import {assembleBimcraft} from './assemble_bimcraft.mjs';
import {assembleAcad} from './assemble_acad.mjs';
import path from 'node:path';
import {tmpdir} from 'node:os';
import {execFileSync} from 'node:child_process';
import {buildLinuxX11} from './build_linux_x11.mjs';
import {buildTerminal} from './build_terminal.mjs';
import {buildTerminalArm64, buildLinuxX11Arm64} from './build_terminal_arm64.mjs';
import {buildQcodex} from './build_qcodex.mjs';
import {packFreeDAWm, packLoveCraft} from './package_lovecraft.mjs';

const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const flags=Object.fromEntries(process.argv.slice(2).reduce((pairs,item,index,all)=>index%2?pairs:[...pairs,[item,all[index+1]]],[]));
const graphicsEngines = [
  {id:'vectorcraft', name:'VectorCraft', extension:'.vectorcraft', forceWebGL:true},
  {id:'figcraft', name:'FigCraft', extension:'.figcraft'},
  {id:'anicraft', name:'AniCraft', extension:'.anicraft', deviceImport:true},
  {id:'lightcraft', name:'LightCraft', extension:'.lightcraft'},
  {id:'designcraft', name:'DesignCraft', extension:'.designcraft'},
  {id:'soundcraft', name:'SoundCraft', extension:'.scraftz'},
  {id:'filmcraft', name:'FilmCraft', extension:'.fcproj'},
  {id:'effectcraft', name:'EffectCraft', extension:'.ecproj'},
  {id:'cadcraft', name:'CADCraft', extension:'.dxf'},
  {id:'texturecraft', name:'TextureCraft', extension:'.tcraft'},
  {id:'solidcraft', name:'SolidCraft', extension:'.sc', legacyExtensions:['.solidcraft','.solvecraft']},
  {id:'pcbcraft', name:'PCBCraft', extension:'.pc'},
  {id:'fieldcraft', name:'FieldCraft', extension:'.fieldcraft'},
  {id:'sketchcraft', name:'SketchCraft', extension:'.sketchcraft', externalModule:true},
  {id:'materialcraft', name:'MaterialCraft', extension:'.mcraft'},
].flatMap(engine => {
  const release = flags['--'+engine.id+'-site'];
  const review = flags['--test-'+engine.id+'-site'];
  if(release && review) throw Error(`Choose one ${engine.name} build input`);
  return release || review ? [{...engine,site:release??review,review:!!review}] : [];
});
const editorSilos = {
  'sewing-pattern-drafter':'gusset-pattern-drafter', prosecraft:'prosecraft',
  chiralcraft:'chiralcraft', fashioncraft:'fashioncraft', fontcraft:'fontcraft', diacraft:'diacraft',
};
const browserProjects = ['accounting','expenses','invoicing','contracts','help-desk','crm','inventory','time-tracking','point-of-sale','cap-table','field-service','legal-case-management','childcare','property-management','asset-register','fleet','shifts','hiring','workspace-wiki','surveys','records'];
const filesPreview = flags['--profile'] === 'files-preview';
const knownFlags = ['--cardboard-studio','--guitarcraft-core','--weather','--assistant','--motion-studio','--glbs-source','--moodle','--ai-chat','--open-webui',...threeDApps.map(id=>'--'+id+'-site'),'--analog-workbench-site','--town-clerk','--earthcraft-site','--turnover','--bimcraft-site','--profile', ...browserProjects.map(id => '--'+id+'-site'), ...Object.keys(editorSilos).map(id => '--' + id + '-site'), '--account-management','--ledger','--image-studio','--gpu-text','--freedawm-site','--lovecraft-site','--owner-monitor','--rustirc-demo','--webos-chat','--webos-chat-demo','--gpu-monitor','--hdl-workbench-site','--tracedraw-site','--scriobh-site','--mathcraft2-site','--subcraft-site','--transit-site','--matcraft-site','--wordcraft-latex-runtime','--cuepool-site','--clothcraft-site','--paintcraft-site','--paint-rs-site','--learning-games','--notebook-site','--notecraft-site','--i-success-site','--acad-site','--speech-inputs','--output','--wordcraft-site','--pdfcraft-site','--gridcraft-site','--deckcraft-site','--terminal','--terminal-x86-inputs','--terminal-arm64-inputs','--qcodex-inputs','--linux-x11-arm64-inputs','--linux-x11-packages','--linux-x11-chromium-inputs',
  '--photocraft-site','--test-photocraft-site',
  ...['vectorcraft','figcraft','anicraft','lightcraft','designcraft','soundcraft','filmcraft','effectcraft','cadcraft','texturecraft','materialcraft','sketchcraft','solidcraft','pcbcraft','fieldcraft'].flatMap(id=>['--'+id+'-site','--test-'+id+'-site'])];
if(!flags['--output']||(!flags['--wordcraft-site'] && !filesPreview)||(flags['--profile'] && !filesPreview)||Object.keys(flags).some(k=>!knownFlags.includes(k))) {
  throw Error('Use --output NEW_EXTERNAL_DIRECTORY --wordcraft-site VERIFIED_ENGINE_SITE with optional component site flags, --ai-chat enabled and --open-webui enabled');
}
if(flags['--photocraft-site']&&flags['--test-photocraft-site'])throw Error('Choose a single PhotoCraft build input');
if(flags['--terminal']!==undefined&&!['enabled','account-home'].includes(flags['--terminal']))throw Error('Use --terminal enabled or --terminal account-home to package Terminal');
const terminalEnabled=flags['--terminal']!==undefined;
const accountGuestHome=flags['--terminal']==='account-home';
const arm64Inputs=flags['--terminal-arm64-inputs'];
const qcodexInputs=flags['--qcodex-inputs'];
if(Object.hasOwn(flags,'--qcodex-inputs')&&(!qcodexInputs||!accountGuestHome))throw Error('qcodex requires --terminal account-home and --qcodex-inputs DIRECTORY');
const x11Arm64Inputs=flags['--linux-x11-arm64-inputs'];
if(x11Arm64Inputs&&!arm64Inputs)throw Error('Linux X11 (ARM64) requires --terminal-arm64-inputs');
if(arm64Inputs&&!accountGuestHome)throw Error('Terminal (ARM64) requires --terminal account-home');
if(flags['--terminal-x86-inputs']&&!terminalEnabled)throw Error('x86 inputs require --terminal');
const output=path.resolve(flags['--output']),wordcraft=flags['--wordcraft-site'] && path.resolve(flags['--wordcraft-site']);
if(output===root||output.startsWith(root+path.sep)||root.startsWith(output+path.sep))throw Error('Output must be outside source');
for(let p=output;path.dirname(p)!==p;p=path.dirname(p)){try{if((await lstat(p)).isSymbolicLink())throw Error('Direct output paths required');}catch(e){if(e.code!=='ENOENT')throw e;}}
try{await lstat(output);throw Error('Refusing existing output');}catch(e){if(e.code!=='ENOENT')throw e;}
const hash=bytes=>createHash('sha256').update(bytes).digest('hex');
const safe=name=>typeof name==='string'&&!path.isAbsolute(name)&&!name.split('/').some(p=>!p||p==='.'||p==='..');
const sourceInputs=new Map();
async function put(name,bytes){if(!safe(name))throw Error('Unsafe output');const target=path.join(output,name);await mkdir(path.dirname(target),{recursive:true});await writeFile(target,bytes);}
async function copySource(relative,name){const parts=relative.split('/'),owner=parts.slice(0,2).join('/');execFileSync('git',['--no-optional-locks','-C',path.join(root,owner),'ls-files','--error-unmatch','--',parts.slice(2).join('/')],{stdio:'pipe'});const bytes=await readFile(path.join(root,relative));sourceInputs.set(relative,hash(bytes));await put(name,bytes);}
async function tree(relative,prefix){for(const item of await readdir(path.join(root,relative),{withFileTypes:true})){if(item.isSymbolicLink())throw Error('Symlinked source input');const name=[prefix,item.name].filter(Boolean).join('/');if(item.isDirectory())await tree(relative+'/'+item.name,name);else if(item.isFile())await copySource(relative+'/'+item.name,name);}}
const latexRuntime = flags['--wordcraft-latex-runtime'] && path.resolve(flags['--wordcraft-latex-runtime']);
let latexReceipt;
if (latexRuntime) {
  latexReceipt = JSON.parse(await readFile(path.join(latexRuntime,'runtime-build.json'),'utf8'));
  if (latexReceipt.schema !== 'webos-wordcraft-latex-runtime/1' ||
      !Array.isArray(latexReceipt.files) || !latexReceipt.files.length) {
    throw Error('A pinned WordCraft LaTeX runtime build receipt is required');
  }
}
const engine=wordcraft && JSON.parse(await readFile(path.join(wordcraft,'component-build.json'),'utf8'));
if (wordcraft) {
if(engine.schema!=='webos-component-build/1'||engine.component!=='wordcraft'||!Array.isArray(engine.files)||!engine.files.length)throw Error('WordCraft build receipt required');
execFileSync('git',['-C',path.join(root,'apps/wordcraft'),'merge-base','--is-ancestor',engine.sourceCommit,'HEAD']);
}
let pdfcraft=null,pdfEngine=null;
if(flags['--pdfcraft-site']){
  pdfcraft=path.resolve(flags['--pdfcraft-site']);pdfEngine=JSON.parse(await readFile(path.join(pdfcraft,'component-build.json'),'utf8'));
  if(pdfEngine.schema!=='webos-component-build/1'||pdfEngine.component!=='pdfcraft'||!Array.isArray(pdfEngine.files)||!pdfEngine.files.length)throw Error('PdfCraft build receipt required');
  execFileSync('git',['-C',path.join(root,'apps/pdfcraft'),'merge-base','--is-ancestor',pdfEngine.sourceCommit,'HEAD']);
}
const additionalEngines=[];
for(const [id,name] of [['gridcraft','GridCraft'],['deckcraft','DeckCraft']])if(flags['--'+id+'-site']){
  const site=path.resolve(flags['--'+id+'-site']),receiptBytes=await readFile(path.join(site,'component-build.json'));
  const receipt=JSON.parse(receiptBytes);
  if(receipt.schema!=='webos-component-build/1'||receipt.component!==id||!Array.isArray(receipt.files)||!receipt.files.length)throw Error(id+' build receipt required');
  const selected=execFileSync('git',['-C',path.join(root,'apps',id),'rev-parse','HEAD'],{encoding:'utf8'}).trim();
  if(receipt.sourceCommit!==selected)throw Error(id+' native build must match the selected source exactly');
  additionalEngines.push({id,name,site,receipt,receiptBytes});
}
const officeEngines = [...additionalEngines];
const photoTest = flags['--test-photocraft-site'];
const photoSite = flags['--photocraft-site'] ?? photoTest;
if(photoSite){
  const site=path.resolve(photoSite);
  const receiptBytes=await readFile(path.join(site,'component-build.json'));
  const receipt=JSON.parse(receiptBytes);
  const id='photocraft', component=path.join(root,'apps',id);
  const git=(...args)=>execFileSync('git',['--no-optional-locks','-C',component,...args],{encoding:'utf8'}).trim();
  const format = git('rev-parse', '--show-object-format=storage');
  if(receipt.schema!=='webos-component-build/1'||receipt.component!==id||!isGitObjectId(receipt.sourceCommit, format)||
      !Array.isArray(receipt.files)||!receipt.files.some(file=>file.path==='index.html'))throw Error('Verified PhotoCraft package required');
  if(git('rev-parse',receipt.sourceCommit+'^{tree}')!==receipt.sourceTree)throw Error('PhotoCraft native source tree mismatch');
  if(!photoTest && (receipt.sourceCommit!==git('rev-parse','HEAD') || receipt.packagingSourceCommit)){
    throw Error('The PhotoCraft release requires a directly built package from its selected source');
  }
  if(receipt.packagingSourceCommit){
    if(!isGitObjectId(receipt.packagingSourceCommit, format)||receipt.compiledInputsUnchanged!==true||
        git('diff','--name-only',receipt.sourceCommit,receipt.packagingSourceCommit)!=='packaging/web/package.sh'){
      throw Error('PhotoCraft repack must preserve compiled source inputs');
    }
  }
  additionalEngines.push({id,site,receipt,receiptBytes});
}
for(const graphics of graphicsEngines) {
  const {id} = graphics;
  const site = path.resolve(graphics.site);
  const receiptBytes = await readFile(path.join(site,'component-build.json'));
  const receipt = JSON.parse(receiptBytes);
  const component = path.join(root,'apps',id);
  const git = (...args) => execFileSync('git',['--no-optional-locks','-C',component,...args],{encoding:'utf8'}).trim();
  const format = git('rev-parse', '--show-object-format=storage');
  if(receipt.schema!=='webos-component-build/1'||receipt.component!==id||!isGitObjectId(receipt.sourceTree, format)||
      !Array.isArray(receipt.files)||!receipt.files.some(file=>file.path==='index.html')) {
    throw Error(`Verified ${id} package required`);
  }
  if(!graphics.review && (receipt.localReview || receipt.packagingSourceCommit || receipt.sourceCommit !== git('rev-parse','HEAD'))) {
    throw Error(`${id} release requires a direct build from its selected component commit`);
  }
  if(graphics.review && receipt.localReview === true && receipt.sourceCommit === null) {
    if(!isGitObjectId(receipt.baseCommit, format)||git('rev-parse','HEAD')!==receipt.baseCommit||git('cat-file','-t',receipt.sourceTree)!=='tree') {
      throw Error(`${id} local review tree and selected base are required`);
    }
  } else if(!isGitObjectId(receipt.sourceCommit, format)||git('rev-parse',receipt.sourceCommit+'^{tree}')!==receipt.sourceTree) {
    throw Error(`${id} native build source tree mismatch`);
  }
  additionalEngines.push({...graphics,site,receipt,receiptBytes});
}
// The engine is a separately identified, previously built input. Its receipt is
// never relabeled as a fresh compilation of today's bridge/native source.
await mkdir(output);
await tree('platform/desktop/active-system','');
await copySource('apps/terminal/active-system/terminal.js','terminal.js');
for(const item of await readdir(path.join(root,'platform/runtime/active-system/assets/desktop'),{withFileTypes:true})){if(item.isFile()&&item.name.endsWith('.mjs'))await copySource('platform/runtime/active-system/assets/desktop/'+item.name,'assets/desktop/'+item.name);}
await copySource('apps/linux/assets/desktop/guest-network.mjs','assets/desktop/guest-network.mjs');
await copySource('platform/runtime/active-system/network/strict-json.mjs','network/strict-json.mjs');
await tree('platform/storage/src/webos_storage/vendor/js-sha256','assets/desktop/vendor/js-sha256');
const storageBrowser = 'platform/storage/active-system/storage/browser';
for (const file of ['temporary-files.mjs', 'account-context.mjs', 'mirror.mjs', 'verified-content.mjs',
  ...(accountGuestHome ? ['account-home.mjs'] : [])]) {
  await copySource(storageBrowser+'/'+file, 'storage/browser/'+file);
}
await tree(storageBrowser+'/opfs', 'storage/browser/opfs');
const common={absWorkingDir:root,bundle:true,platform:'browser',format:'esm',target:'es2022',minify:false,legalComments:'eof',metafile:true,write:false,
  nodePaths:[path.join(root,'node_modules')],loader:{'.woff':'file','.woff2':'file','.ttf':'file','.svg':'file','.png':'file'}};
async function emitBuild(options, destination) {
  const result = await build({...common, ...options});
  for (const [input, metadata] of Object.entries(result.metafile.inputs)) {
    if (input.startsWith('<')) continue;
    // esbuild creates empty virtual modules for dependencies disabled by a browser mapping.
    if (input.startsWith('(disabled):') && metadata.bytes === 0) continue;
    const absolute = path.resolve(root, input);
    if (!absolute.startsWith(root + path.sep)) throw Error('Build dependency outside assembly');
    sourceInputs.set(input, hash(await readFile(absolute)));
  }
  const files = result.outputFiles.map(file => ({
    name: path.relative(options.outdir, file.path).split(path.sep).join('/'),
    bytes: file.contents,
  }));
  await destination(files);
}
const servicesSource = officeEngines.length || photoSite || graphicsEngines.length ? {
  stdin: {
    contents: [
      "export * from './assembly/viewer/account-services.mjs';",
      "import {createOfficeRecovery} from './assembly/viewer/office-recovery.mjs';",
      ...officeEngines.map(({id,name})=>`import * as ${id} from '@webos/${id}/recovery';export const restore${id[0].toUpperCase()+id.slice(1)}Recovery=createOfficeRecovery('${id}','${name}',${id}).restore;`),
      ...(photoSite ? ["import {photoRecovery} from './assembly/viewer/photocraft-app.mjs';export const restorePhotocraftRecovery=photoRecovery.restore;"] : []),
      ...(graphicsEngines.length ? ["import {createCraftRecovery} from './assembly/viewer/craft-account-recovery.mjs';"] : []),
      ...graphicsEngines.map(({id,name,extension,legacyExtensions})=>`export const restore${name[0]+id.slice(1)}Recovery=createCraftRecovery(${JSON.stringify({app:id,name,extension,legacyExtensions})}).restore;`),
    ].join('\n'),
    resolveDir: root, sourcefile: '<account-services>', loader: 'js',
  },
} : {entryPoints:{'account-services':'assembly/viewer/account-services.mjs'}};
await emitBuild({...servicesSource,outdir:path.join(output,'.virtual-services'),outExtension:{'.js':'.mjs'}},async files=>{
  for(const file of files)await put('assets/desktop/'+file.name.replace(/^stdin[.]/,'account-services.'),file.bytes);
});
const apps=[];
if(Object.hasOwn(flags,'--guitarcraft-core')){
  if(!flags['--guitarcraft-core'])throw Error('Use --guitarcraft-core DIRECTORY after building the Rust browser engine');
  const dir='apps/guitarcraft/webos';
  const {buildGuitarCraft}=await import(pathToFileURL(path.join(root,dir,'build.mjs')));
  const files=await buildGuitarCraft({build},path.resolve(flags['--guitarcraft-core']));
  for(const name of await readdir(path.join(root,dir))){
    if(!/\.(?:mjs|css|sh)$/.test(name)&&name!=='native-catalog.json')continue;
    sourceInputs.set(dir+'/'+name,hash(await readFile(path.join(root,dir,name))));
  }
  await registerFiles('guitarcraft',files);
}
for(const id of ['calculator','files','text',...(engine?['wordcraft']:[]),...(pdfEngine?['pdfcraft']:[]),...additionalEngines.map(engine=>engine.id),'help']){
  if (id === 'calculator') {
    const graphing = 'apps/calculator/graphing';
    const files = [];
    const outdir = path.join(output,'.virtual-calculator');
    for (const [name,format] of [['index','esm'],['engine-worker','iife']]) {
      await emitBuild({entryPoints:{[name]:graphing+'/src/'+name+'.mjs'}, format, outdir,
        outExtension:{'.js':'.mjs'}, loader:{'.css':'text'}, minify:true}, async built => files.push(...built));
    }
    const notices = ['THIRD_PARTY_NOTICES.txt', ...(await readdir(path.join(root,graphing,'licenses'))).sort().map(name => 'licenses/'+name)];
    for (const name of notices) {
      const source = graphing+'/'+name;
      execFileSync('git',['-C',path.join(root,'apps/calculator'),'ls-files','--error-unmatch','--','graphing/'+name],{stdio:'pipe'});
      const bytes = await readFile(path.join(root,source));
      sourceInputs.set(source,hash(bytes));
      files.push({name,bytes});
    }
    await registerFiles(id,files);
    continue;
  }
  const office=officeEngines.find(engine=>engine.id===id);
  const recovery=office
    ? `import * as drafts from '@webos/${id}/recovery';import {createOfficeRecovery} from './assembly/viewer/office-recovery.mjs';const officeRecovery=createOfficeRecovery('${id}','${office.name}',drafts);`
    : 'const officeRecovery=null;';
  const delegation=id==='deckcraft'?',delegatedCommands':'';
  const graphics = graphicsEngines.find(app => app.id===id);
  const graphicsProject = graphics && JSON.stringify({
    app:id,name:graphics.name,extension:graphics.extension,forceWebGL:graphics.forceWebGL,deviceImport:graphics.deviceImport
  });
  const contents=id==='help'?"export {mount} from './apps/help/apps/system/help/index.mjs';":
    id==='files'?"import {mount as appMount} from '@webos/files';import {mountAccountApp} from './assembly/viewer/account-app.mjs';export function mount(host){return mountAccountApp(options=>appMount({...options,commands:host.commands}),host,'files');}":
    id==='text'?"import {mount as appMount} from '@webos/text';import {mountAccountApp} from './assembly/viewer/account-app.mjs';export function mount(host){const temporary=host.session()?.public.kind==='anonymous';return mountAccountApp(options=>appMount({...options,temporary}),host,'text');}":
    id==='photocraft'?"export {mount} from './assembly/viewer/photocraft-app.mjs';":
    id==='lightcraft'?"export {mount} from './assembly/viewer/lightcraft-app.mjs';":
    id==='designcraft'?"export {mount} from './assembly/viewer/designcraft-app.mjs';":
    id==='soundcraft'?"export {mount} from './assembly/viewer/soundcraft-app.mjs';":
    id==='filmcraft'?"export {mount} from './assembly/viewer/filmcraft-app.mjs';":
    id==='effectcraft'?"export {mount} from './assembly/viewer/effectcraft-app.mjs';":
    id==='cadcraft'?"export {mount} from './assembly/viewer/cadcraft-app.mjs';":
    id==='solidcraft'?"export {mount} from './assembly/viewer/solidcraft-app.mjs';":
    id==='pcbcraft'||id==='fieldcraft'?`export {mount} from './assembly/viewer/${id}-app.mjs';`:
    id==='sketchcraft'?"export {mount} from './assembly/viewer/sketchcraft-app.mjs';":
    id==='materialcraft'?"export {mount} from './assembly/viewer/materialcraft-app.mjs';":
    id==='texturecraft'?"export {mount} from './assembly/viewer/texturecraft-app.mjs';":
    id==='wordcraft'&&latexRuntime?
      "import {mount as appMount} from '@webos/wordcraft';import {mountAccountApp} from './assembly/viewer/account-app.mjs';import {mountWordcraftLatex} from './assembly/viewer/wordcraft-latex-preview.mjs';export function mount(host){return mountAccountApp(options=>mountWordcraftLatex(appMount,options,host),host,'wordcraft');}":
    graphics?`import {mountCraftAccount} from './assembly/viewer/craft-account-app.mjs';import {createCraftRecovery} from './assembly/viewer/craft-account-recovery.mjs';const project=${graphicsProject};const recovery=createCraftRecovery(project);export function mount(host){return mountCraftAccount(host,{...project,recovery,reviewWindowClose:true});}`:
    `import {mount as appMount${delegation}} from '@webos/${id}';import {mountAccountApp} from './assembly/viewer/account-app.mjs';${recovery}export function mount(host){return mountAccountApp(appMount,host,${JSON.stringify(id)},officeRecovery${delegation});}`;
  await emitBuild({stdin:{contents,resolveDir:root,sourcefile:'<viewer-'+id+'>',loader:'js'},outdir:path.join(output,'.virtual-'+id),outExtension:{'.js':'.mjs'}},async files=>{
    // esbuild calls a stdin entry "stdin"; the loader's stable entry is index.
    for(const f of files)f.name=f.name.replace(/^stdin[.]/,'index.');
    if (id === 'wordcraft' && latexRuntime) {
      const seen = new Set();
      for (const record of latexReceipt.files) {
        if (!safe(record.path) || seen.has(record.path)) throw Error('Unsafe or repeated LaTeX runtime file');
        seen.add(record.path);
        const bytes = await readFile(path.join(latexRuntime,record.path));
        if (bytes.length !== record.bytes || hash(bytes) !== record.sha256) {
          throw Error('LaTeX runtime file differs from its receipt: '+record.path);
        }
        files.push({name:'latex/'+record.path,bytes});
      }
      files.push({name:'latex/runtime-build.json',bytes:await readFile(path.join(latexRuntime,'runtime-build.json'))});
    }
    await registerFiles(id,files,files.filter(f=>f.name.endsWith('.css')).map(f=>f.name));
  });
}
async function registerFiles(id,files,styles=[]){
    const inventory=Object.fromEntries(files.map(f=>[f.name,{bytes:f.bytes.length,sha256:hash(f.bytes)}]).sort(([a],[b])=>a.localeCompare(b)));
    const bundleSHA256=hash(JSON.stringify(inventory)),prefix='assets/desktop/apps/'+id+'/'+bundleSHA256;
    for(const f of files)await put(prefix+'/'+f.name,f.bytes);
    const entry=inventory['index.mjs'];if(!entry)throw Error('Missing app entry');
    apps.push({id,kind:'browser',path:prefix+'/index.mjs',sha256:entry.sha256,bytes:entry.bytes,bundleSHA256,files:inventory,styles});
}

if (flags['--analog-workbench-site']) {
  const site = path.resolve(flags['--analog-workbench-site']);
  const source = 'apps/betterspice', pin = componentCommit(root,source,filesPreview ? ':' : 'HEAD');
  const receipt = JSON.parse(await readFile(path.join(site,'component-build.json')));
  if (receipt.component !== 'analog-workbench' || receipt.sourceCommit !== pin) throw Error('Analog Workbench package differs from the selected source');
  const names = new Set(), bundle = [];
  for (const file of receipt.files) {
    if (!safe(file.path) || !/^[-a-zA-Z0-9_./]+$/.test(file.path) || names.has(file.path)) throw Error('Invalid Analog Workbench asset');
    const bytes = await readFile(path.join(site,file.path));
    if (bytes.length !== file.bytes || hash(bytes) !== file.sha256) throw Error('Changed Analog Workbench asset '+file.path);
    names.add(file.path);
    bundle.push({name:file.path,bytes});
  }
  if (!['index.mjs','native/workbench.html','native/LICENSE','native/source.html'].every(name=>names.has(name)) ||
      !bundle.some(f=>f.name.endsWith('.wasm') && f.bytes.subarray(0,4).equals(Buffer.from([0,97,115,109])))) throw Error('Incomplete Analog Workbench package');
  const entry = execFileSync('git',['-C',path.join(root,source),'show',pin+':webos/index.mjs']);
  if (!entry.equals(bundle.find(f=>f.name==='index.mjs').bytes)) throw Error('Analog Workbench mount differs from the source pin');
  sourceInputs.set(source+'/webos/index.mjs',hash(entry));
  await registerFiles('analog-workbench',bundle);
}

const kiCadModels = flags['--glbs-source'] &&
  await assembleKiCadModels({root, checkout:path.resolve(flags['--glbs-source']), put});
const threeDReceipts = {};
for (const id of threeDApps) {
  const site = flags['--'+id+'-site'];
  if (!site) continue;
  const pin = componentCommit(root, 'apps/'+id, filesPreview ? ':' : 'HEAD');
  const {receipt,bundle} = await load3DApp(id,path.join(root,'apps',id),path.resolve(site),pin);
  await registerFiles(id,bundle);
  threeDReceipts[id] = receipt;
}

// Included by the WebOS viewer builder at the point where registerFiles is available.
const launcherIds=()=>apps.map(a=>a.id).filter(id=>!motionStudio || id!=='ffmpeg');
const background=()=>motionStudio?{backgroundTools:['ffmpeg']}:{};
let motionStudio;
if (flags['--motion-studio'] !== undefined) {
  if (flags['--motion-studio'] !== 'signed-in') throw Error('Expected a signed-in release.');
  const component = 'apps/motion-studio', engine = 'engines/ffmpeg';
  const repo = path.join(root, component), tool = path.join(root, engine);
  const git = (cwd,...args) => execFileSync('git', ['--no-optional-locks','-C',cwd,...args], {maxBuffer:32*1024*1024});
  function pinned(key,folder) {
    const pin = componentCommit(root,key,filesPreview ? ':' : 'HEAD');
    if (git(folder,'rev-parse','HEAD').toString().trim() !== pin ||
        git(folder,'status','--porcelain').length) throw Error('Review source checkout for '+key);
    return pin;
  }
  const pin = pinned(component,repo), toolPin = pinned(engine,tool);
  const source = (folder,key,pin,file) => {
    const data = git(folder,'show',pin+':'+file);
    sourceInputs.set(key+'/'+file,hash(data));
    return data;
  };
  // Record every committed editor build input along with the dependency lock.
  const entries = git(repo,'ls-tree','-r','--name-only','-z',pin,'--',
    'src','scripts/build.mjs','package.json','legal/NOTICE.txt','legal/GPL-2.txt').toString().split('\0');
  for (const file of entries.filter(Boolean)) source(repo,component,pin,file);
  const lock = source(repo,component,pin,'package-lock.json');
  const upstream = JSON.parse(source(tool,engine,toolPin,'package-lock.json')).packages['node_modules/@ffmpeg/core'];
  const local = JSON.parse(lock).packages['node_modules/@ffmpeg/core'];
  if (!local.integrity || local.integrity !== upstream.integrity) throw Error('FFmpeg engine version mismatch.');
  execFileSync(process.execPath,['scripts/build.mjs'],{cwd:repo});
  const appFiles = await Promise.all(['index.mjs','OFL.txt','fflate-LICENSE.txt'].map(async name =>
    ({name,bytes:await readFile(path.join(repo,'dist/app',name))})));
  await registerFiles('motion-studio',appFiles);

  // Reuse the host-owned FFmpeg implementation. Resolve the two package imports to
  // files in its hashed inventory. A desktop with a registered tool needs only one.
  if (!apps.some(app=>app.id==='ffmpeg')) {
    const entry = source(tool,engine,toolPin,'index.mjs');
    const worker = source(tool,engine,toolPin,'workers/engine.mjs').toString();
    const imports = "import createCore from '@ffmpeg/core';\nimport wasmURL from '@ffmpeg/core/wasm';";
    if (!worker.startsWith(imports)) throw Error('Review FFmpeg worker imports.');
    const resolved = "import createCore from '../ffmpeg-core.js';\nconst wasmURL=new URL('../ffmpeg-core.wasm',import.meta.url).href;";
    const files = [{name:'index.mjs',bytes:entry},
      {name:'workers/engine.mjs',bytes:Buffer.from(resolved+worker.slice(imports.length))}];
    for (const name of ['ffmpeg-core.js','ffmpeg-core.wasm','GPL-2.txt','NOTICE.txt']) {
      files.push({name,bytes:await readFile(path.join(repo,'dist/ffmpeg',name))});
    }
    await registerFiles('ffmpeg',files);
  }
  motionStudio = {sourceCommit:pin, lockSHA256:hash(lock), toolCommit:toolPin,
    editorBundle:apps.find(app=>app.id==='motion-studio').bundleSHA256,
    toolBundle:apps.find(app=>app.id==='ffmpeg').bundleSHA256};
}
if (flags['--cardboard-studio'] !== undefined) {
  if (flags['--cardboard-studio'] !== 'enabled') throw Error('Use --cardboard-studio enabled');
  const owner = 'apps/cardboard-studio';
  const pin = componentCommit(root, owner, filesPreview ? ':' : 'HEAD');
  const git = (...args) => execFileSync('git', ['-C',path.join(root,owner),...args], {maxBuffer:8*1024*1024});
  if (git('rev-parse','HEAD').toString().trim() !== pin) throw Error('Cardboard pin mismatch');
  const files = [];
  for (const relative of git('ls-tree','-r','--name-only',pin,'--','webos','app/static/vendor',
      'app/static/geometry.js','app/static/pieces.js','app/static/canvas-preview.js','app/static/preview-renderer.js',
      'app/static/tiled-viewer.js','app/static/viewer.js','LICENSE')
      .toString().trim().split('\n')) {
    const bytes = git('show',pin+':'+relative);
    if (!safe(relative) || !bytes.equals(await readFile(path.join(root,owner,relative)))) {
      throw Error('Changed Cardboard asset '+relative);
    }
    sourceInputs.set(owner+'/'+relative,hash(bytes));
    files.push({name:relative.replace(/^webos\//,'').replace(/^app\/static\//,'workshop/'),bytes});
  }
  const bridge = 'assembly/viewer/binary-studio.mjs';
  const bytes = await readFile(path.join(root,bridge));
  sourceInputs.set(bridge,hash(bytes));
  files.push({name:'binary-studio.mjs',bytes});
  await registerFiles('cardboard-studio', files);
}

for (const id of browserProjects) {
  const site = flags['--'+id+'-site'];
  if (!site) continue;
  const checkout = path.join(root,'apps',id);
  const git = (cwd,...args) => execFileSync('git',['-C',cwd,...args],{encoding:'utf8'}).trim();
  const receipt = JSON.parse(await readFile(path.join(site,'component-build.json')));
  const pin = componentCommit(root, 'apps/'+id, filesPreview ? ':' : 'HEAD');
  if (receipt.component !== id || receipt.sourceCommit !== pin || git(checkout,'rev-parse','HEAD') !== pin ||
      receipt.sourceTree !== git(checkout,'rev-parse','HEAD^{tree}') ||
      receipt.lockSHA256 !== hash(await readFile(path.join(checkout,'package-lock.json')))) throw Error('Invalid '+id+' source receipt');
  if (id === 'asset-register' && receipt.cargoLockSHA256 !== hash(await readFile(path.join(checkout,'craft/Cargo.lock')))) {
    throw Error('Invalid Asset Register Cargo.lock receipt');
  }
  const names = new Set(), bundle = [];
  for (const file of receipt.files) {
    if (!safe(file.path) || !/^[-A-Za-z0-9_./]+$/.test(file.path) || names.has(file.path)) throw Error('Invalid package path');
    names.add(file.path);
    const bytes = await readFile(path.join(site,file.path));
    if (bytes.length !== file.bytes || hash(bytes) !== file.sha256) throw Error('Changed package asset '+file.path);
    let packaged = bytes;
    if (file.path.endsWith('.html')) {
      const html = bytes.toString('utf8');
      const head = /<head(?:\s[^>]*)?>/i;
      if (!head.test(html)) throw Error('Missing document head in '+id+'/'+file.path);
      // Keep browser project assets and service requests on the WebOS origin.
      const policy = "default-src 'self'; connect-src 'self' blob: data:; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; font-src 'self' data:; media-src 'self' blob: data:; worker-src 'self' blob:; frame-src 'self' blob:; form-action 'self'; object-src 'none'; base-uri 'none'";
      packaged = Buffer.from(html.replace(head, tag => tag+'<meta http-equiv="Content-Security-Policy" content="'+policy+'">'));
    }
    bundle.push({name:'native/'+file.path,bytes:packaged});
  }
  if (!names.has('index.html') || !names.has('legal/LICENSE')) throw Error('Incomplete '+id+' package');
  const manifest = JSON.parse(git(checkout,'show','HEAD:webos/app.json'));
  for (const [name,relative] of Object.entries({
    ...(['accounting','records','crm','hiring'].includes(id) ? {'business-books.mjs':'assembly/viewer/business-books.mjs',
      'businesses.mjs':'apps/account-management/businesses.mjs','business-books.css':'assembly/viewer/business-books.css'} : {}),
    ...(manifest.teamProjects === true ? {'team-projects.mjs':'assembly/viewer/team-projects.mjs'} : {}),
    ...(['help-desk','property-management','field-service'].includes(id) ? {'resident-repairs.mjs':'assembly/viewer/resident-repairs.mjs'} : {}),
    ...(['property-management','field-service'].includes(id) ? {'vacant-property.mjs':'assembly/viewer/vacant-property.mjs'} : {}),
    ...(['asset-register','field-service'].includes(id) ? {'equipment-service.mjs':'assembly/viewer/equipment-service.mjs'} : {}),
    ...(['asset-register','field-service','invoicing'].includes(id) ? {'warranty-callbacks.mjs':'assembly/viewer/warranty-callbacks.mjs'} : {}),
    ...(['asset-register','field-service'].includes(id) ? {
      'utility-metering.mjs':'assembly/viewer/utility-metering.mjs',
      'public-works.mjs':'assembly/viewer/public-works.mjs',
    } : {}),
    ...(['records','childcare','inventory'].includes(id) ? {'community-programs.mjs':'assembly/viewer/community-programs.mjs'} : {}),
    ...(['field-service','inventory'].includes(id) ? {'van-stock.mjs':'assembly/viewer/van-stock.mjs'} : {}),
    ...(['legal-case-management','fleet'].includes(id) ? {'agency-desk.mjs':'assembly/viewer/agency-desk.mjs'} : {}),
    ...(id === 'legal-case-management' ? {'custody-orders.mjs':'apps/legal-case-management/webos/custody-orders.mjs'} : {}),
    ...(id === 'fleet' ? {'person-transport.mjs':'apps/fleet/webos/person-transport.mjs'} : {}),
    ...(id === 'inventory' ? {'indoor-stockroom.mjs':'apps/inventory/webos/indoor-stockroom.mjs',
      'inventory-tools.css':'apps/inventory/webos/inventory-tools.css'} : {}),
    ...(['crm','fleet','help-desk'].includes(id) ? {'customer-deliveries.mjs':'assembly/viewer/customer-deliveries.mjs'} : {}),
    ...(['contracts','inventory','fleet','expenses'].includes(id) ? {'regional-shipments.mjs':'assembly/viewer/regional-shipments.mjs'} : {}),
    ...(['contracts','records','field-service','accounting'].includes(id) ? {'procurement-tenders.mjs':'assembly/viewer/procurement-tenders.mjs'} : {}),
    ...(['contracts','inventory','accounting'].includes(id) ? {'consignments.mjs':'assembly/viewer/consignments.mjs'} : {}),
    ...(['contracts','field-service','accounting'].includes(id) ? {'shared-services.mjs':'assembly/viewer/shared-services.mjs'} : {}),
    ...(['contracts','inventory','records','invoicing'].includes(id) ? {'market-trades.mjs':'assembly/viewer/market-trades.mjs'} : {}),
    ...(['contracts','inventory','accounting'].includes(id) ? {'in-kind-settlements.mjs':'assembly/viewer/in-kind-settlements.mjs'} : {}),
    ...(['contracts','inventory','expenses','accounting'].includes(id) ? {'purchasing-agents.mjs':'assembly/viewer/purchasing-agents.mjs'} : {}),
    ...(['contracts','records','invoicing','accounting'].includes(id) ? {'concession-royalties.mjs':'assembly/viewer/concession-royalties.mjs'} : {}),
    ...(['cap-table','contracts','accounting'].includes(id) ? {'joint-ventures.mjs':'assembly/viewer/joint-ventures.mjs'} : {}),
    ...(['contracts','fleet','legal-case-management','accounting'].includes(id) ? {'cargo-claims.mjs':'assembly/viewer/cargo-claims.mjs'} : {}),
    ...(['contracts','records','expenses','accounting'].includes(id) ? {'restricted-grants.mjs':'assembly/viewer/restricted-grants.mjs'} : {}),
    ...(['accounting','records'].includes(id) ? {'outside-exchange.mjs':'assembly/viewer/outside-exchange.mjs'} : {}),
    ...(['accounting','contracts','property-management','records'].includes(id) ? {'beneficiary-custody.mjs':'assembly/viewer/beneficiary-custody.mjs'} : {}),
    ...(['accounting','contracts','invoicing'].includes(id) ? {'commercial-loans.mjs':'assembly/viewer/commercial-loans.mjs'} : {}),
    ...(id==='accounting' ? {'intercompany-reports.mjs':'assembly/viewer/intercompany-reports.mjs',
                              'cash-forecast.mjs':'assembly/viewer/cash-forecast.mjs',
                              'regional-consolidation.mjs':'assembly/viewer/regional-consolidation.mjs',
                              'owner-packets.mjs':'assembly/viewer/owner-packets.mjs'} : {}),
    ...(['contracts','field-service','property-management','invoicing','accounting'].includes(id) ? {'vendor-bill-review.mjs':'assembly/viewer/vendor-bill-review.mjs'} : {}),
    ...(['help-desk','invoicing','accounting'].includes(id) ? {'refund-cases.mjs':'assembly/viewer/refund-cases.mjs'} : {}),
    ...(['help-desk','shifts','fleet'].includes(id) ? {'emergency-relief.mjs':'assembly/viewer/emergency-relief.mjs'} : {}),
    ...(['hiring','contracts','asset-register','shifts'].includes(id) ? {'staff-placement.mjs':'assembly/viewer/staff-placement.mjs'} : {}),
    ...(id === 'accounting' ? {'public-budget.mjs':'apps/accounting/webos/public-budget.mjs',
                              'town-accounts-summary.mjs':'assembly/viewer/town-accounts-summary.mjs'} : {}),
    ...(id === 'property-management' ? {'assessments.mjs':'apps/property-management/webos/assessments.mjs'} : {}),
    ...(['accounting','property-management','field-service'].includes(id) ? {'branch-workspace.mjs':'assembly/viewer/branch-workspace.mjs'} : {}),
    'index.mjs':'apps/'+id+'/webos/index.mjs','app.json':'apps/'+id+'/webos/app.json',
    'binary-studio.mjs':'assembly/viewer/binary-studio.mjs','workspace.css':'assembly/viewer/binary-studio.css',
    ...(names.has('native.html') ? {'project-frame-storage.js':'assembly/viewer/project-frame-storage.js'} : {}),
    ...(id !== 'records' ? {'scoped-editor-storage.js':'assembly/viewer/scoped-editor-storage.js'} : {}),
  })) {
    const bytes = await readFile(path.join(root,relative));
    if (relative.startsWith('apps/'+id+'/') && hash(bytes) !== hash(execFileSync('git',['-C',checkout,'show','HEAD:webos/'+name]))) throw Error('Changed app entry '+name);
    sourceInputs.set(relative,hash(bytes));
    bundle.push({name,bytes});
  }
  await registerFiles(id,bundle);
}

for (const [id, pack] of [['lovecraft', packLoveCraft], ['freedawm', packFreeDAWm]]) {
  const site = flags['--' + id + '-site'];
  if (site === undefined) continue;
  const source = 'scripts/package_lovecraft.mjs';
  const app = 'apps/' + id;
  const commit = componentCommit(root, app);
  const files = await pack(path.resolve(site), path.join(root, app), commit);
  const bridge = 'assembly/viewer/trunk-file-app.mjs';
  sourceInputs.set(bridge, hash(await readFile(path.join(root, bridge))));
  sourceInputs.set(source, hash(await readFile(path.join(root, source))));
  await registerFiles(id, files);
}

for (const id of ['account-management', 'ledger', 'image-studio', 'gpu-text', 'town-clerk']) {
  const option = '--' + id;
  if (flags[option] === undefined) continue;
  if (flags[option] !== 'enabled') throw Error('Use ' + option + ' enabled');
  const files = [];
  const inputs = [['app.mjs', 'index.mjs'], ['style.css', 'style.css']];
  if (id === 'account-management') inputs.push(['businesses.mjs', 'businesses.mjs'], ['api-keys.mjs', 'api-keys.mjs'], ['billing-review.mjs', 'billing-review.mjs']);
  if (id === 'ledger') inputs.push(['organizations.mjs', 'organizations.mjs']);
  for (const [input, name] of inputs) {
    const source = 'apps/' + id + '/' + input;
    const bytes = await readFile(path.join(root, source));
    sourceInputs.set(source, hash(bytes));
    files.push({name, bytes});
  }
  if (id === 'town-clerk') {
    const name = 'town-accounts-summary.mjs';
    const source = 'assembly/viewer/' + name;
    const bytes = await readFile(path.join(root, source));
    sourceInputs.set(source, hash(bytes));
    files.push({name, bytes});
  }
  await registerFiles(id, files);
}
if (flags['--moodle'] !== undefined) {
  if (flags['--moodle'] !== 'enabled') throw Error('Use --moodle enabled');
  const source = 'apps/moodle/webos/app.mjs';
  const bytes = await readFile(path.join(root, source));
  sourceInputs.set(source, hash(bytes));
  await registerFiles('moodle', [{name: 'index.mjs', bytes}]);
}
if (flags['--assistant'] !== undefined) {
  if (flags['--assistant'] !== 'signed-in' || flags['--ai-chat'] !== 'enabled' || flags['--open-webui'] !== 'enabled') {
    throw Error('Assistant requires --assistant signed-in --ai-chat enabled --open-webui enabled');
  }
  const source = 'platform/desktop/assistant.mjs';
  const bytes = await readFile(path.join(root, source));
  sourceInputs.set(source, hash(bytes));
  await registerFiles('assistant', [{name: 'index.mjs', bytes}]);
}
if (flags['--ai-chat'] !== undefined) {
  if (flags['--ai-chat'] !== 'enabled') throw Error('Use --ai-chat enabled');
  const source = 'apps/ai-chat/webos/app.mjs';
  const bytes = await readFile(path.join(root, source));
  sourceInputs.set(source, hash(bytes));
  await registerFiles('ai-chat', [{name: 'index.mjs', bytes}]);
}
if (flags['--webos-chat'] !== undefined) {
  if (flags['--webos-chat'] !== 'enabled' || flags['--webos-chat-demo'] !== undefined) {
    throw Error('Use --webos-chat enabled for registered Chat, or --webos-chat-demo enabled for the demo.');
  }
  const files = [];
  for (const [sourceName, name] of [
    ['registered.mjs', 'index.mjs'], ['transport.mjs', 'transport.mjs'],
    ['registered.css', 'registered.css'], ['style.css', 'style.css'],
  ]) {
    const source = 'apps/webos-chat/' + sourceName;
    const bytes = await readFile(path.join(root, source));
    sourceInputs.set(source, hash(bytes));
    files.push({name, bytes});
  }
  await registerFiles('webos-chat', files);
} else if (flags['--webos-chat-demo'] !== undefined) {
  if (flags['--webos-chat-demo'] !== 'enabled') throw Error('Use --webos-chat-demo enabled to package WebOS Chat.');
  const files = [];
  for (const [sourceName, name] of [
    ['mount.mjs', 'index.mjs'], ['index.html', 'view.html'],
    ['app.mjs', 'app.mjs'], ['store.mjs', 'store.mjs'], ['style.css', 'style.css'],
  ]) {
    const source = 'apps/webos-chat/' + sourceName;
    const bytes = await readFile(path.join(root, source));
    sourceInputs.set(source, hash(bytes));
    const output = name === 'view.html'
      ? Buffer.from(bytes.toString('utf8').replace('  <script type="module" src="./start.mjs"></script>\n', ''))
      : bytes;
    files.push({name, bytes: output});
  }
  await registerFiles('webos-chat', files);
}

if (flags['--rustirc-demo'] !== undefined) {
  if (flags['--rustirc-demo'] !== 'enabled') throw Error('Use --rustirc-demo enabled to package RustIRC.');
  const files = [];
  for (const [sourceName, name] of [
    ['webos-demo.mjs', 'index.mjs'], ['app.mjs', 'app.mjs'],
    ['webos.css', 'webos.css'], ['demo/transport.mjs', 'demo/transport.mjs'],
  ]) {
    const source = 'apps/rustirc/' + sourceName;
    const bytes = await readFile(path.join(root, source));
    sourceInputs.set(source, hash(bytes));
    files.push({name, bytes});
  }
  await registerFiles('rustirc', files);
}

if (flags['--turnover'] !== undefined) {
  if (flags['--turnover'] !== 'enabled') throw Error('Use --turnover enabled to package Turnover.');
  const component = 'apps/turnover';
  const files = [];
  const sources = ['index.mjs','queue.mjs','report.mjs','move-in.mjs','cleaning.mjs','restoration.mjs','style.css','package-lock.json',
    'node_modules/pdfmake/build/pdfmake.min.js','node_modules/pdfmake/build/vfs_fonts.js',
    'node_modules/pdfmake/LICENSE'];
  for (const name of sources) {
    const source = component + '/' + name;
    const bytes = await readFile(path.join(root,source));
    sourceInputs.set(source, hash(bytes));
    if (name !== 'package-lock.json') files.push({name:path.basename(name),bytes});
  }
  await registerFiles('turnover',files,['style.css']);
}

if (flags['--owner-monitor'] !== undefined) {
  if (flags['--owner-monitor'] !== 'enabled') throw Error('Use --owner-monitor enabled to package Remote Desktop.');
  const sourceRoot = 'apps/remote-desktop';
  const names = execFileSync('git', ['-C', path.join(root, sourceRoot), 'ls-files', '--', 'core', 'vendor'], {encoding:'utf8'})
    .split('\n').filter(name => name.endsWith('.js') || name.endsWith('LICENSE'));
  const files = [];
  for (const [sourceName, name] of [
    ['desktop.mjs', 'index.mjs'], ['app.mjs', 'app.mjs'], ['webos.css', 'webos.css'],
    ['LICENSE.txt', 'LICENSE.txt'], ...names.map(name => [name, name]),
  ]) {
    const source = sourceRoot + '/' + sourceName;
    const bytes = await readFile(path.join(root, source));
    sourceInputs.set(source, hash(bytes));
    files.push({name, bytes});
  }
  await registerFiles('remote-desktop', files);
}

const gpuMonitor = 'apps/gpu-monitor';
if (flags['--gpu-monitor'] !== undefined) {
  if (flags['--gpu-monitor'] !== 'enabled') throw Error('Use --gpu-monitor enabled to package GPU Monitor.');
  const files = [];
  for (const [sourceName, name] of [['app.mjs', 'index.mjs'], ['style.css', 'style.css']]) {
    const source = gpuMonitor + '/' + sourceName;
    const bytes = await readFile(path.join(root, source));
    sourceInputs.set(source, hash(bytes));
    files.push({name, bytes});
  }
  await registerFiles('gpu-monitor', files);
}

if (flags['--learning-games'] !== undefined) {
  if (flags['--learning-games'] !== 'enabled') throw Error('Use --learning-games enabled to bundle the seven learning games.');
  const ids = ['fraction-farm','market-math','math-path','pocket-conquest','rule-detective','tile-islands','word-weaver'];
  for (const id of ids) {
    const entry = 'apps/' + id + '/index.mjs';
    const style = 'apps/' + id + '/index.css';
    const css = await readFile(path.join(root, style));
    sourceInputs.set(style, hash(css));
    await emitBuild({entryPoints: {index: entry}, outdir: path.join(output,'.virtual-'+id), outExtension: {'.js':'.mjs'}}, async files => {
      files.push({name: 'index.css', bytes: css});
      await registerFiles(id, files, ['index.css']);
    });
  }
}

// These native mounts own their Shadow DOM styles. Keep the Isobar worker, ES
// modules and tile assets at their original relative URLs in the hashed bundle.
await copySource('apps/pohoda/app/icon.svg','assets/desktop/weather.svg');
if (flags['--weather'] !== undefined && flags['--weather'] !== 'enabled') throw Error('Use --weather enabled to include Weather and Maps in a preview.');
if (!filesPreview || flags['--weather'] === 'enabled') {
const mapsRoot='apps/isobar';
const mapFiles=execFileSync('git',['-C',path.join(root,mapsRoot),'ls-files','-z','--','app.mjs','js','css','vendor','favicon.svg','LICENSE'],{encoding:'utf8'}).split('\0').filter(Boolean);
const weatherPlacesPath='assembly/viewer/weather-locations.mjs';
const weatherPlaces={name:'weather-locations.mjs',bytes:await readFile(path.join(root,weatherPlacesPath))};
sourceInputs.set(weatherPlacesPath,hash(weatherPlaces.bytes));
const mapBundle=[weatherPlaces];
for(const name of mapFiles){
  const relative=mapsRoot+'/'+name, bytes=await readFile(path.join(root,relative));
  sourceInputs.set(relative,hash(bytes));
  mapBundle.push({name:name==='app.mjs'?'index.mjs':name,bytes});
}
await registerFiles('weather-maps',mapBundle);
await copySource('apps/isobar/favicon.svg','assets/desktop/weather-maps.svg');
const weatherDist=await mkdtemp(path.join(tmpdir(),'webos-weather-dist-'));
try {
  execFileSync(process.execPath,['scripts/build-webos.mjs','--outdir',weatherDist],{cwd:path.join(root,'apps/pohoda'),stdio:['ignore','inherit','inherit']});
  const inputs=JSON.parse(await readFile(path.join(weatherDist,'build-inputs.json'),'utf8'));
  for(const item of inputs){
    if(!safe(item.path))throw Error('Unsafe Weather build input');
    const relative='apps/pohoda/'+item.path;
    if(hash(await readFile(path.join(root,relative)))!==item.sha256)throw Error('Weather source changed during build');
    sourceInputs.set(relative,item.sha256);
  }
  const files=[weatherPlaces,{name:'index.mjs',bytes:await readFile(path.join(root,'apps/pohoda/app.mjs'))},
    {name:'LICENSE',bytes:await readFile(path.join(root,'apps/pohoda/LICENSE'))}];
  for(const name of ['pohoda.mjs','pohoda.mjs.LEGAL.txt','THIRD_PARTY_LICENSES.txt']){
    files.push({name:'dist/'+name,bytes:await readFile(path.join(weatherDist,name))});
  }
  await registerFiles('weather',files);
} finally {
  await rm(weatherDist,{recursive:true,force:true});
}
}
const recordSource=async relative=>sourceInputs.set(relative,hash(await readFile(path.join(root,relative))));
if(terminalEnabled)apps.push(await buildTerminal({root,output,copySource,accountHome:accountGuestHome,
  inputs:flags['--terminal-x86-inputs'],workspaceAlias:!!arm64Inputs,recordSource}));
if(arm64Inputs)await buildTerminalArm64({root,output,inputs:arm64Inputs,recordSource,emitBuild,registerFiles});
if(qcodexInputs)await buildQcodex({root,output,inputs:qcodexInputs,recordSource,emitBuild,registerFiles});
if(x11Arm64Inputs)await buildLinuxX11Arm64({root,output,inputs:x11Arm64Inputs,recordSource,emitBuild,registerFiles});
if (flags['--acad-site']) {
  const sourceCommit=componentCommit(root, 'apps/acad');
  const checkout=path.join(root,'apps/acad');
  const head=execFileSync('git',['-C',checkout,'rev-parse','HEAD'],{encoding:'utf8'}).trim();
  if (head!==sourceCommit) throw Error('ACAD checkout must match the assembly pin');
  const pins='modules/engine/source-occt/pins.mjs';
  const committed=execFileSync('git',['-C',checkout,'show',sourceCommit+':'+pins]);
  if (!committed.equals(await readFile(path.join(checkout,pins)))) throw Error('Modified ACAD engine pins');
  const {sourceEngine}=await import(pathToFileURL(path.join(checkout,pins)));
  apps.push(await assembleAcad({site:flags['--acad-site'],sourceCommit,sourceEngine,put}));
  sourceInputs.set('apps/acad/'+pins,hash(committed));
  const mount=execFileSync('git',['-C',checkout,'show',sourceCommit+':webos/index.mjs']);
  if (!mount.equals(await readFile(path.join(checkout,'webos/index.mjs')))) throw Error('Modified ACAD editor mount');
  sourceInputs.set('apps/acad/webos/index.mjs',hash(mount));
}
// MathCraft has an independent app checkout and a browser-local Octave runtime.
{
  const id = 'mathcraft', appRoot = 'apps/' + id;
  const manifest = appRoot + '/webos-files.json';
  let inventory;
  try { inventory = await readFile(path.join(root, manifest)); }
  catch (e) { if (e.code !== 'ENOENT') throw e; }
  if (inventory) {
    sourceInputs.set(manifest, hash(inventory));
    const names = JSON.parse(inventory);
    if (!Array.isArray(names) || new Set(names).size !== names.length ||
        !['app.mjs','icon.svg','vendor/octave/octave.wasm'].every(n => names.includes(n)) ||
        names.some(n => typeof n !== 'string' || !safe(n) || n.split('/').some(s => !s || s === '.' || s === '..') ||
          !/^(app[.]mjs|icon[.]svg|(?:src|lab|examples|vendor[/]octave)[/][a-zA-Z0-9._-]+)$/.test(n)))
      throw Error('Invalid MathCraft app inventory');
    const bundle = [];
    for (const name of names) {
      const source = appRoot + '/' + name, bytes = await readFile(path.join(root, source));
      sourceInputs.set(source, hash(bytes));
      bundle.push({name: name === 'app.mjs' ? 'index.mjs' : name, bytes});
      if (name === 'icon.svg') await put('assets/desktop/mathcraft.svg', bytes);
    }
    await registerFiles(id, bundle);
    // The corresponding source is available separately from the startup payload.
    for (const name of ['source-3996ed4.tar.xz', 'PROVENANCE.md','GNU-GPL-3.txt','WASM-wrapper.LICENSE','EMSCRIPTEN.LICENSE','prepare-no-eval.mjs','SHA256SUMS']) {
      const source = appRoot + '/vendor/octave/' + name, bytes = await readFile(path.join(root, source));
      sourceInputs.set(source, hash(bytes));
      await put('assets/legal/mathcraft/' + name, bytes);
    }
  }
}
if (flags['--linux-x11-chromium-inputs'] && !flags['--linux-x11-packages']) {
  throw Error('Chromium inputs require the locked Linux X11 packages');
}
if (flags['--linux-x11-packages']) {
  if (!accountGuestHome) throw Error('The X11 release requires the account-home runtime');
  const files = await buildLinuxX11(root,flags['--linux-x11-packages'],sourceInputs,flags['--linux-x11-chromium-inputs']);
  await registerFiles('linux-x11',files);
  await copySource('apps/linux-x11/docs/debian-sources.json','assets/legal/linux-x11/debian-sources.json');
  if (flags['--linux-x11-chromium-inputs']) {
    await copySource('apps/linux-x11/docs/chromium-source-packages.json','assets/legal/linux-x11/chromium-source-packages.json');
    await copySource('apps/linux-x11/docs/ncurses-copyright.txt','assets/legal/linux-x11/ncurses-copyright.txt');
  }
}
if (flags['--paint-rs-site']) {
  const appRoot = 'apps/paint-rs';
  const checkout = path.join(root, appRoot);
  const site = path.resolve(flags['--paint-rs-site']);
  const git = (cwd, ...args) => execFileSync('git', ['-C', cwd, ...args], {encoding:'utf8'}).trim();
  const receipt = JSON.parse(await readFile(path.join(site, 'component-build.json'), 'utf8'));
  const pin = componentCommit(root, appRoot);
  if (receipt.schema !== 'webos-component-build/1' || receipt.component !== 'paint-rs' ||
      receipt.sourceCommit !== pin || git(checkout, 'rev-parse', 'HEAD') !== pin ||
      receipt.sourceTree !== git(checkout, 'rev-parse', 'HEAD^{tree}') ||
      receipt.cargoLockSHA256 !== hash(await readFile(path.join(checkout, 'Cargo.lock'))) ||
      !Array.isArray(receipt.files)) {
    throw Error('Invalid Paint.RS build receipt');
  }
  const bundle = [];
  const names = new Set();
  for (const item of receipt.files) {
    const name = item.path;
    if (typeof name !== 'string' || names.has(name) ||
        !name.split('/').every(part => /^[A-Za-z0-9_@+-][A-Za-z0-9_@+.\-]*$/.test(part))) {
      throw Error('Invalid Paint.RS package path');
    }
    names.add(name);
    const bytes = await readFile(path.join(site, name));
    if (bytes.length !== item.bytes || hash(bytes) !== item.sha256) {
      throw Error('Invalid Paint.RS artifact ' + name);
    }
    bundle.push({name:'webos/native/' + name, bytes});
  }
  if (!names.has('index.html') || !names.has('notices/LICENSE') ||
      !names.has('sam_worker_bg.wasm') ||
      ![...names].some(name => /^paintrs-.+_bg[.]wasm[.]gz$/.test(name))) {
    throw Error('Incomplete Paint.RS package');
  }
  const entries = new Map([
    ['app.mjs', 'index.mjs'],
    ['webos/app.css', 'webos/app.css'],
    ['LICENSE', 'LICENSE'],
    ['LICENSE.md', 'LICENSE.md'],
    ['NOTICE.md', 'NOTICE.md'],
  ]);
  for (const [source, name] of entries) {
    const relative = appRoot + '/' + source;
    const bytes = await readFile(path.join(root, relative));
    const committed = execFileSync('git', ['-C', checkout, 'show', 'HEAD:' + source]);
    if (!bytes.equals(committed)) throw Error('Paint.RS input differs from its pin: ' + source);
    sourceInputs.set(relative, hash(bytes));
    bundle.push({name, bytes});
  }
  await registerFiles('paint-rs', bundle);
}
if (flags['--paintcraft-site']) {
  const appRoot = 'apps/paintcraft', checkout = path.join(root,appRoot);
  const site = path.resolve(flags['--paintcraft-site']);
  const git = (cwd,...args) => execFileSync('git',['-C',cwd,...args],{encoding:'utf8'}).trim();
  const receipt = JSON.parse(await readFile(path.join(site,'component-build.json'),'utf8'));
  const pin = componentCommit(root, appRoot);
  if (receipt.schema !== 'webos-component-build/1' || receipt.component !== 'paintcraft' ||
      receipt.sourceCommit !== pin || git(checkout,'rev-parse','HEAD') !== pin ||
      receipt.sourceTree !== git(checkout,'rev-parse','HEAD^{tree}') ||
      receipt.cargoLockSHA256 !== hash(await readFile(path.join(checkout,'Cargo.lock'))) ||
      receipt.pnpmLockSHA256 !== hash(await readFile(path.join(checkout,'apps/paintcraft-web/pnpm-lock.yaml'))) ||
      !Array.isArray(receipt.files)) throw Error('Invalid PaintCraft build receipt');
  const bundle = [], names = new Set();
  for (const item of receipt.files) {
    const name = item.path;
    if (typeof name !== 'string' || !/^(runtime|legal)\//.test(name) ||
        name.split('/').some(part=>!part || part==='.' || part==='..' || part.includes('\\')) || names.has(name)) {
      throw Error('Invalid PaintCraft package path');
    }
    names.add(name);
    const bytes = await readFile(path.join(site,name));
    if (bytes.length !== item.bytes || hash(bytes) !== item.sha256) throw Error('Invalid PaintCraft artifact '+name);
    bundle.push({name,bytes});
  }
  if (!names.has('runtime/index.html') || !names.has('runtime/fonts/manifest.json') ||
      !names.has('legal/LICENSE') || ![...names].some(n=>n.endsWith('.wasm'))) throw Error('Incomplete PaintCraft package');
  for (const name of ['app.mjs','webos/workspace.css']) {
    const source = appRoot+'/'+name;
    const bytes = await readFile(path.join(root,source));
    if (hash(bytes) !== hash(execFileSync('git',['-C',checkout,'show','HEAD:'+name]))) throw Error('PaintCraft wrapper differs from its pin');
    sourceInputs.set(source,hash(bytes)); bundle.push({name:name==='app.mjs'?'index.mjs':name,bytes});
  }
  await registerFiles('paintcraft',bundle);
}
for (const id of ['subcraft','transit','mathcraft2','scriobh','tracedraw','hdl-workbench','earthcraft']) {
  const siteFlag = flags['--'+id+'-site'];
  if (!siteFlag) continue;
  const site = path.resolve(siteFlag);
  const checkout = path.join(root, 'apps', id);
  const git = (cwd, ...args) => execFileSync('git', ['-C', cwd, ...args], {encoding:'utf8'}).trim();
  const pin = componentCommit(root, 'apps/'+id);
  const receipt = JSON.parse(await readFile(path.join(site,'component-build.json'), 'utf8'));
  const lockFile = ({scriobh:'web/webos/package-lock.json','hdl-workbench':'webos/package-lock.json'})[id] ?? 'Cargo.lock';
  const lockHash = lockFile.endsWith('package-lock.json') ? receipt.packageLockSHA256 : receipt.cargoLockSHA256;
  const licensePaths = ({
    scriobh:['legal/LICENSE','native/sqlite/LICENSE'],
    'hdl-workbench':['legal/LICENSE','native/notices/NOTICE.md'],
    earthcraft:['legal/LICENSE'],
  })[id] ?? ['legal/LICENSE-MIT','legal/LICENSE-APACHE'];
  if (receipt.schema !== 'webos-component-build/1' || receipt.component !== id ||
      receipt.sourceCommit !== pin || git(checkout, 'rev-parse', 'HEAD') !== pin ||
      receipt.sourceTree !== git(checkout, 'rev-parse', 'HEAD^{tree}') ||
      lockHash !== hash(await readFile(path.join(checkout, lockFile))) ||
      !Array.isArray(receipt.files)) throw Error('Invalid '+id+' build receipt');

  const bundle = [];
  const names = new Set();
  for (const record of receipt.files) {
    const name = record.path;
    if (typeof name !== 'string' || !/^(native|legal)\/[-a-zA-Z0-9_./]+$/.test(name) ||
        name.split('/').some(part => !part || part === '.' || part === '..') || names.has(name)) {
      throw Error('Invalid '+id+' artifact path');
    }
    const bytes = await readFile(path.join(site, name));
    if (bytes.length !== record.bytes || hash(bytes) !== record.sha256) {
      throw Error(id+' artifact hash mismatch: '+name);
    }
    names.add(name);
    bundle.push({name, bytes});
  }
  if (!names.has('native/index.html') || ![...names].some(name => name.startsWith('native/') && name.endsWith('.wasm')) ||
      licensePaths.some(name => !names.has(name))) {
    throw Error('Incomplete '+id+' package');
  }
  const wrapper = id === 'earthcraft' ? {
    'index.mjs':'apps/earthcraft/web/mount.mjs',
    'workspace.css':'apps/earthcraft/web/workspace.css',
    'managed-sites.mjs':'apps/earthcraft/web/managed-sites.mjs',
  } : {
    'index.mjs':id+'-app.mjs',
    'binary-studio.mjs':'binary-studio.mjs',
    'workspace.css':'binary-studio.css',
  };
  for (const [name, filename] of Object.entries(wrapper)) {
    const source = id === 'earthcraft' ? filename : 'assembly/viewer/'+filename;
    const bytes = await readFile(path.join(root, source));
    if (id === 'earthcraft' &&
        !bytes.equals(execFileSync('git',['-C',checkout,'show',pin+':'+filename.slice('apps/earthcraft/'.length)]))) {
      throw Error('EarthCraft workspace file differs from its source pin');
    }
    sourceInputs.set(source, hash(bytes));
    bundle.push({name, bytes});
  }
  await registerFiles(id, bundle);
}

if (flags['--matcraft-site']) {
  const appRoot = 'apps/matcraft';
  const checkout = path.join(root, appRoot);
  const site = path.resolve(flags['--matcraft-site']);
  const git = (dir, ...args) => execFileSync('git', ['-C', dir, ...args], {encoding:'utf8'}).trim();
  const receipt = JSON.parse(await readFile(path.join(site, 'component-build.json'), 'utf8'));
  const pin = componentCommit(root, appRoot);
  const names = new Set(['native/engine.js','native/engine_bg.wasm','legal/matcraft-NOTICE']);
  for (const repo of ['matcraft','craft-libs','simcraft']) {
    names.add('legal/'+repo+'-LICENSE-MIT');
    names.add('legal/'+repo+'-LICENSE-APACHE');
  }
  if (receipt.schema !== 'webos-component-build/1' || receipt.component !== 'matcraft' ||
      receipt.sourceCommit !== pin || receipt.sources?.matcraft !== pin ||
      receipt.sources?.['craft-libs'] !== 'c4599af4b074cbd48f93723612513ab4067f1a5b' ||
      receipt.sources?.simcraft !== 'ed8c09a7a16f77ca6e59f1079aec083c72d32564' ||
      git(checkout, 'rev-parse', 'HEAD') !== pin ||
      receipt.sourceTree !== git(checkout, 'rev-parse', 'HEAD^{tree}') ||
      receipt.cargoLockSHA256 !== hash(await readFile(path.join(checkout, 'Cargo.lock'))) ||
      receipt.wasmBindgen !== '0.2.129' || !Array.isArray(receipt.files) || receipt.files.length !== names.size) {
    throw Error('Invalid MatCraft build receipt');
  }
  const bundle = [];
  for (const record of receipt.files) {
    if (!names.delete(record.path)) throw Error('Invalid MatCraft artifact path');
    const bytes = await readFile(path.join(site, record.path));
    if (bytes.length !== record.bytes || hash(bytes) !== record.sha256) {
      throw Error('MatCraft artifact hash mismatch: '+record.path);
    }
    if (record.path.startsWith('legal/matcraft-')) {
      const name = record.path.slice('legal/matcraft-'.length);
      if (!bytes.equals(execFileSync('git', ['-C', checkout, 'show', 'HEAD:'+name]))) {
        throw Error('MatCraft notice differs from its pin: '+name);
      }
    }
    bundle.push({name:record.path, bytes});
  }
  for (const [name, relative] of Object.entries({
    'index.mjs':'matcraft-app.mjs',
    'workspace.css':'matcraft-workspace.css',
    'native/index.html':'matcraft-studio.html',
    'native/studio.css':'matcraft-studio.css',
    'native/loader.mjs':'matcraft-loader.mjs',
  })) {
    const source = 'assembly/viewer/'+relative;
    const bytes = await readFile(path.join(root, source));
    sourceInputs.set(source, hash(bytes));
    bundle.push({name, bytes});
  }
  await registerFiles('matcraft', bundle);
}
if (flags['--cuepool-site']) {
  const appRoot = 'apps/cuepool';
  const checkout = path.join(root, appRoot);
  const site = path.resolve(flags['--cuepool-site']);
  const git = (cwd, ...args) => execFileSync('git', ['-C', cwd, ...args], {encoding:'utf8'}).trim();
  const receipt = JSON.parse(await readFile(path.join(site,'component-build.json'),'utf8'));
  const pin = componentCommit(root, appRoot);
  const required = new Map([
    ['index.mjs','webos/app.mjs'],
    ['webos/workspace.css','webos/workspace.css'],
    ['legal/LICENSE-MIT','LICENSE-MIT'],
    ['legal/LICENSE-APACHE','LICENSE-APACHE'],
    ['legal/THIRD_PARTY.md','webos/THIRD_PARTY.md'],
    ['webos/native/cuepool.js',null],
    ['webos/native/cuepool_bg.wasm',null],
  ]);
  if (receipt.schema !== 'webos-component-build/1' || receipt.component !== 'cuepool' ||
      receipt.sourceCommit !== pin || git(checkout,'rev-parse','HEAD') !== pin ||
      receipt.sourceTree !== git(checkout,'rev-parse','HEAD^{tree}') ||
      receipt.cargoLockSHA256 !== hash(await readFile(path.join(checkout,'webos/engine/Cargo.lock'))) ||
      receipt.wasmBindgen !== '0.2.129' || !Array.isArray(receipt.files) ||
      receipt.files.length !== required.size) {
    throw Error('Invalid CuePool build receipt');
  }
  const bundle = [];
  for (const record of receipt.files) {
    const name = record.path;
    if (!required.has(name)) throw Error('Invalid CuePool artifact path: '+name);
    const tracked = required.get(name);
    required.delete(name);
    const bytes = await readFile(path.join(site,name));
    if (bytes.length !== record.bytes || hash(bytes) !== record.sha256) {
      throw Error('CuePool artifact hash mismatch: '+name);
    }
    if (tracked) {
      const committed = execFileSync('git',['-C',checkout,'show','HEAD:'+tracked]);
      if (!bytes.equals(committed)) throw Error('CuePool file differs from its pin: '+tracked);
      sourceInputs.set(appRoot+'/'+tracked,hash(bytes));
    }
    bundle.push({name,bytes});
  }
  await registerFiles('cuepool',bundle);
}
for (const [id, silo] of Object.entries(editorSilos)) {
  const site = flags['--' + id + '-site'];
  if (!site) continue;
  const checkout = path.join(root, 'apps', silo);
  const git = (dir, ...args) => execFileSync('git', ['-C', dir, ...args], {encoding:'utf8'}).trim();
  const pin = componentCommit(root, 'apps/' + silo);
  const receipt = JSON.parse(await readFile(path.join(site, 'component-build.json')));
  if (receipt.schema !== 'webos-component-build/1' || receipt.component !== id ||
      pin !== receipt.sourceCommit || pin !== git(checkout, 'rev-parse', 'HEAD') ||
      receipt.sourceTree !== git(checkout, 'rev-parse', 'HEAD^{tree}') || !Array.isArray(receipt.files)) {
    throw Error('Invalid ' + id + ' component receipt');
  }
  const files = [], names = new Set();
  for (const record of receipt.files) {
    const name = record.path;
    if (!safe(name) || !/^[a-zA-Z0-9_@+./-]+$/.test(name) || names.has(name)) throw Error('Invalid ' + id + ' artifact path');
    names.add(name);
    if (!(await lstat(path.join(site, name))).isFile()) throw Error('Expected regular artifact ' + name);
    const bytes = await readFile(path.join(site, name));
    if (bytes.length !== record.bytes || hash(bytes) !== record.sha256) throw Error('Artifact mismatch: ' + name);
    files.push({name, bytes});
  }
  if (!names.has('index.mjs') || ![...names].some(n => n.startsWith('legal/')) ||
      !files.find(f => f.name === 'index.mjs').bytes.equals(execFileSync('git', ['-C', checkout, 'show', 'HEAD:webos/app.mjs']))) {
    throw Error('Missing or unpinned editor mount or notices: ' + id);
  }
  if (id !== 'fashioncraft') {
    for (const [name, source] of [['binary-studio.mjs','binary-studio.mjs'], ['workspace.css','binary-studio.css'],
        ...(['sewing-pattern-drafter','prosecraft'].includes(id) ? [['native/scoped-editor-storage.js','scoped-editor-storage.js']] : [])]) {
      if (names.has(name)) throw Error('Conflicting host file: ' + name);
      const relative = 'assembly/viewer/' + source;
      const bytes = await readFile(path.join(root, relative));
      sourceInputs.set(relative, hash(bytes));
      files.push({name, bytes});
    }
  }
  if (id === 'prosecraft') {
    const mount = [];
    for (const file of files) {
      if (file.name.startsWith('native/')) await put('prosecraft/' + file.name.slice(7), file.bytes);
      else mount.push(file);
    }
    await put('prosecraft/component-build.json', JSON.stringify(receipt));
    await registerFiles(id, mount);
  } else await registerFiles(id, files);
}

if (flags['--clothcraft-site']) {
  const appRoot = 'apps/clothcraft';
  const checkout = path.join(root, appRoot);
  const site = path.resolve(flags['--clothcraft-site']);
  const git = (cwd, ...args) => execFileSync('git', ['-C', cwd, ...args], {encoding:'utf8'}).trim();
  const receipt = JSON.parse(await readFile(path.join(site,'component-build.json'),'utf8'));
  const pin = componentCommit(root, appRoot);
  const required = new Map([
    ['index.mjs','webos/app.mjs'],
    ['webos/view.mjs','webos/view.mjs'],
    ['webos/worker.mjs','webos/worker.mjs'],
    ['webos/workspace.css','webos/workspace.css'],
    ['legal/LICENSE','LICENSE'],
    ['legal/THIRD_PARTY_NOTICES.md','THIRD_PARTY_NOTICES.md'],
    ['legal/MAKEHUMAN.md','assets/makehuman/LICENSE.ASSETS.md'],
    ['webos/native/clothcraft.js',null],
    ['webos/native/clothcraft_bg.wasm',null],
  ]);
  if (receipt.schema !== 'webos-component-build/1' || receipt.component !== 'clothcraft' ||
      receipt.sourceCommit !== pin || git(checkout,'rev-parse','HEAD') !== pin ||
      receipt.sourceTree !== git(checkout,'rev-parse','HEAD^{tree}') ||
      receipt.cargoLockSHA256 !== hash(await readFile(path.join(checkout,'Cargo.lock'))) ||
      receipt.wasmBindgen !== '0.2.129' || !Array.isArray(receipt.files) ||
      receipt.files.length !== required.size) {
    throw Error('Invalid ClothCraft build receipt');
  }
  const bundle = [];
  for (const record of receipt.files) {
    const name = record.path;
    if (!required.has(name)) throw Error('Invalid ClothCraft artifact path: '+name);
    const tracked = required.get(name);
    required.delete(name);
    const bytes = await readFile(path.join(site,name));
    if (bytes.length !== record.bytes || hash(bytes) !== record.sha256) {
      throw Error('ClothCraft artifact hash mismatch: '+name);
    }
    if (tracked) {
      const committed = execFileSync('git',['-C',checkout,'show','HEAD:'+tracked]);
      if (!bytes.equals(committed)) throw Error('ClothCraft file differs from its pin: '+tracked);
      sourceInputs.set(appRoot+'/'+tracked,hash(bytes));
    }
    bundle.push({name,bytes});
  }
  await registerFiles('clothcraft',bundle);
}
if (flags['--notecraft-site']) {
  const appRoot = 'apps/notecraft';
  const site = path.resolve(flags['--notecraft-site']);
  const checkout = path.join(root,appRoot);
  const git = (cwd,...args) => execFileSync('git',['-C',cwd,...args],{encoding:'utf8'}).trim();
  const pin = componentCommit(root, appRoot);
  const receipt = JSON.parse(await readFile(path.join(site,'component-build.json'),'utf8'));
  const nativeNames = ['NotoSansCJKsc-Regular.otf','OFL-NotoSansCJKsc.txt','notecraft.js','notecraft_bg.wasm','welcome.zip'];
  if (receipt.schema !== 'webos-component-build/1' || receipt.component !== 'notecraft' ||
      receipt.sourceCommit !== pin || pin !== git(checkout,'rev-parse','HEAD') ||
      receipt.sourceTree !== git(checkout,'rev-parse','HEAD^{tree}') ||
      receipt.cargoLockSHA256 !== hash(await readFile(path.join(checkout,'Cargo.lock'))) ||
      receipt.wasmBindgen !== 'wasm-bindgen 0.2.129' || !Array.isArray(receipt.files) ||
      receipt.files.map(item=>item.path).sort().join(',') !== nativeNames.join(',')) throw Error('Invalid NoteCraft build receipt');
  const bundle = [];
  for (const item of receipt.files) {
    const bytes = await readFile(path.join(site,item.path));
    if (bytes.length !== item.bytes || hash(bytes) !== item.sha256) throw Error('Invalid NoteCraft artifact '+item.path);
    bundle.push({name:'webos/native/'+item.path,bytes});
  }
  const names = ['app.mjs','webos/app.css','webos/index.html','webos/native.css','webos/frame.mjs',
    'webos/notebook.mjs','webos/archive-worker.mjs','webos/vendor/fflate.mjs','webos/vendor/fflate-LICENSE',
    'LICENSE-MIT','LICENSE-APACHE','NOTICE','ATTRIBUTION.md',
    ...git(checkout,'ls-files','assets/fonts/*OFL*.txt').split('\n').filter(Boolean)];
  for (const name of names) {
    const source = appRoot+'/'+name;
    const bytes = await readFile(path.join(root,source));
    sourceInputs.set(source,hash(bytes));
    bundle.push({name:name === 'app.mjs' ? 'index.mjs' : name,bytes});
  }
  await registerFiles('notecraft',bundle);
}
if (flags['--notebook-site']) {
  const id = 'notebook';
  const component = path.join(root,'apps',id);
  const site = path.resolve(flags['--notebook-site']);
  const receipt = JSON.parse(await readFile(path.join(site,'component-build.json'),'utf8'));
  const inventory = await readFile(path.join(component,'app.json'));
  const assets = JSON.parse(inventory).assets;
  const git = (cwd,...args) => execFileSync('git',['-C',cwd,...args],{encoding:'utf8'}).trim();
  const pin = componentCommit(root, 'apps/notebook');
  if (receipt.schema !== 'webos-component-build/1' || receipt.component !== id ||
      receipt.sourceCommit !== pin || pin !== git(component,'rev-parse','HEAD') ||
      receipt.sourceTree !== git(component,'rev-parse','HEAD^{tree}') ||
      receipt.inventorySHA256 !== hash(inventory) || !Array.isArray(receipt.files) ||
      receipt.files.length !== assets.length || new Set(assets).size !== assets.length) {
    throw Error('Notebook requires the exact JupyterLite package of the selected component');
  }
  sourceInputs.set('apps/notebook/app.json',hash(inventory));
  const files = [];
  for (const [index,artifact] of receipt.files.entries()) {
    if (artifact.path !== assets[index] || !safe(artifact.path)) throw Error('Invalid Notebook inventory');
    const bytes = await readFile(path.join(site,artifact.path));
    if (bytes.length !== artifact.bytes || hash(bytes) !== artifact.sha256) throw Error('Invalid Notebook asset '+artifact.path);
    files.push({name:artifact.path,bytes});
  }
  await emitBuild({
    entryPoints:{index:'apps/notebook/index.mjs'},outdir:path.join(output,'.virtual-notebook'),outExtension:{'.js':'.mjs'}
  },async built=>files.push(...built));
  await registerFiles(id,files,['index.css']);
}
if (flags['--i-success-site']) {
  const id = 'i-success';
  const appRoot = 'apps/' + id;
  const site = path.resolve(flags['--i-success-site']);
  const native = JSON.parse(await readFile(path.join(site,'component-build.json'),'utf8'));
  const git = (cwd,...args) => execFileSync('git',['-C',cwd,...args],{encoding:'utf8'}).trim();
  const checkout = path.join(root,appRoot);
  const pin = componentCommit(root, appRoot);
  if (native.schema !== 'webos-component-build/1' || native.component !== id ||
      native.sourceCommit !== pin || git(checkout,'rev-parse','HEAD') !== pin ||
      native.sourceTree !== git(checkout,'rev-parse','HEAD^{tree}') ||
      native.cargoLockSHA256 !== hash(await readFile(path.join(checkout,'Cargo.lock'))) ||
      native.wasmBindgen !== 'wasm-bindgen 0.2.130' || !Array.isArray(native.files) ||
      native.files.map(f => f.path).sort().join(',') !== 'THIRD-PARTY-NOTICES.txt,i_success.js,i_success_bg.wasm') {
    throw Error('I-SUCCESS requires the exact browser build of the selected component');
  }
  const bundle = [];
  for (const artifact of native.files) {
    const bytes = await readFile(path.join(site,artifact.path));
    if (bytes.length !== artifact.bytes || hash(bytes) !== artifact.sha256) throw Error('Invalid I-SUCCESS artifact '+artifact.path);
    bundle.push({name:artifact.path,bytes});
  }
  for (const [name,relative] of [
    ['index.mjs','assembly/viewer/i-success.mjs'],['index.css','assembly/viewer/i-success.css'],
    ...['LICENSE-MIT','LICENSE-APACHE','NOTICE','ATTRIBUTION.md'].map(name => [name,appRoot+'/'+name])
  ]) {
    const bytes = await readFile(path.join(root,relative));
    sourceInputs.set(relative,hash(bytes));
    bundle.push({name,bytes});
  }
  await registerFiles(id,bundle,['index.css']);
}
// The three DRAKON generators are independently installable browser apps.
for (const id of ['drakon-python','drakon-javascript','drakon-bash']) {
  const appRoot = 'apps/'+id;
  const manifest = appRoot+'/webos-files.json';
  let bytes;
  try { bytes = await readFile(path.join(root,manifest)); }
  catch (error) { if (error.code === 'ENOENT') continue; throw error; }
  sourceInputs.set(manifest,hash(bytes));
  const names = JSON.parse(bytes);
  if (!Array.isArray(names) || new Set(names).size !== names.length ||
      names.some(name => !safe(name) || !/^(app[.]mjs|language[.]mjs|icon[.]svg|runtime\/[a-zA-Z0-9./_-]+)$/.test(name)) ||
      !['app.mjs','language.mjs','icon.svg'].every(name=>names.includes(name))) throw Error('Invalid '+id+' inventory');
  const bundle = [];
  for (const name of names) {
    const relative = appRoot+'/'+name;
    const content = await readFile(path.join(root,relative));
    sourceInputs.set(relative,hash(content));
    bundle.push({name:name === 'app.mjs' ? 'index.mjs' : name,bytes:content});
    if (name === 'icon.svg') await put('assets/desktop/'+id+'.svg',content);
  }
  await registerFiles(id,bundle);
}
// One independently pinned Narrator repository supplies the window and speech API.
if (!filesPreview) {
  const appRoot = 'apps/narrator';
  execFileSync(process.execPath, ['scripts/inventory.mjs', '--check'], { cwd: path.join(root, appRoot) });
  const manifest = appRoot + '/webos-files.json';
  const bytes = await readFile(path.join(root, manifest));
  sourceInputs.set(manifest, hash(bytes));
  const names = JSON.parse(bytes);
  if (!Array.isArray(names) || !names.includes('app.mjs') || !names.includes('index.html') ||
      new Set(names).size !== names.length || names.includes('index.mjs') ||
      names.some(n => !safe(n) || !/^[a-zA-Z0-9_./-]+$/.test(n))) throw Error('Invalid Narrator inventory');
  const bundle = [{ name: 'index.mjs', bytes: Buffer.from("export * from './app.mjs';\n") }];
  for (const name of names) {
    const relative = appRoot + '/' + name;
    const content = await readFile(path.join(root, relative));
    sourceInputs.set(relative, hash(content));
    bundle.push({ name, bytes: content });
    if (name === 'icon.svg') await put('assets/desktop/narrator.svg', content);
  }
  await registerFiles('narrator', bundle);
}
const bimcraftEngine = flags['--bimcraft-site'] && await assembleBimcraft({
  root, site:path.resolve(flags['--bimcraft-site']), put, registerFiles, sourceInputs,
});
// Append the optional signed-in launcher last, matching the deployed registry and profile.
if (flags['--open-webui'] !== undefined) {
  if (flags['--open-webui'] !== 'enabled') throw Error('Use --open-webui enabled');
  const source = 'apps/open-webui/webos/app.mjs';
  const bytes = await readFile(path.join(root, source));
  sourceInputs.set(source, hash(bytes));
  await registerFiles('open-webui', [{name: 'index.mjs', bytes}]);
}
await put('assets/desktop/apps.json',JSON.stringify({version:'codi-public-apps/2',hostAPI:2,apps}));
const speechInputs=flags['--speech-inputs'];
let speechReceipt;
if(speechInputs){
  const engineRoot=path.join(root,'engines/speech');
  const pin=componentCommit(root, 'engines/speech');
  const checkedOut=execFileSync('git',['-C',engineRoot,'rev-parse','HEAD'],{encoding:'utf8'}).trim();
  if(checkedOut!==pin)throw Error('Speech engine must match the assembly pin');
  const destination=path.join(output,'assets/speech');
  execFileSync(process.execPath,[path.join(engineRoot,'scripts/build.mjs'),'--inputs',path.resolve(speechInputs),'--output',destination]);
  const receipt=await readFile(path.join(destination,'component-build.json'));
  speechReceipt={sourceCommit:pin,receiptSHA256:hash(receipt)};
}
await put('viewer-profile.json',JSON.stringify({version:'webos-existing-viewer/1',apps:launcherIds(),...background(),guest:terminalEnabled,...(accountGuestHome?{accountGuestHome:true}:{}),speech:!!speechReceipt,offlineCache:false}));
// The offline service worker stays retired. Long-lived public HTTP assets
// are independent of this small release check for already-open desktops.
const release=execFileSync('git',['--no-optional-locks','-C',root,'rev-parse','HEAD'],{encoding:'utf8'}).trim();
await put('assets/desktop/cache-manifest.json',JSON.stringify({version:'webos-viewer-cache-disabled/1',release,id:hash(Buffer.concat([await readFile(path.join(output,'bootstrap.js')),await readFile(path.join(output,'viewer-profile.json')),await readFile(path.join(output,'assets/desktop/apps.json'))]))}));
let engineBytes=0;
if (engine) {
for(const file of engine.files){if(!safe(file.path)||!Number.isSafeInteger(file.bytes)||file.bytes<0)throw Error('Invalid engine path/size');const bytes=await readFile(path.join(wordcraft,file.path));if(bytes.length!==file.bytes||hash(bytes)!==file.sha256)throw Error('Engine input hash mismatch');await put('wordcraft/'+file.path,bytes);engineBytes+=bytes.length;}
await put('wordcraft/component-build.json',JSON.stringify(engine,null,2)+'\n');
}
let pdfEngineBytes=0;
if(pdfEngine){
  for(const file of pdfEngine.files){if(!safe(file.path)||!Number.isSafeInteger(file.bytes)||file.bytes<0)throw Error('Invalid PdfCraft engine path/size');const bytes=await readFile(path.join(pdfcraft,file.path));if(bytes.length!==file.bytes||hash(bytes)!==file.sha256)throw Error('PdfCraft engine input hash mismatch');await put('pdfcraft/'+file.path,bytes);pdfEngineBytes+=bytes.length;}
  await put('pdfcraft/component-build.json',JSON.stringify(pdfEngine,null,2)+'\n');
}
const additionalReceipts=bimcraftEngine ? {bimcraftEngine} : {};
for(const {id,site,receipt,receiptBytes} of additionalEngines){
  const trunkSite = id==='photocraft'||graphicsEngines.some(app=>app.id===id && !app.externalModule);
  let total=0;const seen=new Set();
  for(const file of receipt.files){
    if(!safe(file.path)||seen.has(file.path)||file.path==='component-build.json'||!Number.isSafeInteger(file.bytes)||file.bytes<0)throw Error('Invalid '+id+' engine path/size');
    seen.add(file.path);const bytes=await readFile(path.join(site,file.path));
    if(bytes.length!==file.bytes||hash(bytes)!==file.sha256)throw Error(id+' engine input hash mismatch');
    if(trunkSite&&file.path==='.htaccess')continue;
    if(trunkSite&&file.path==='index.html'){
      const html=bytes.toString('utf8');
      const scripts=[...html.matchAll(/<script type="module">([\s\S]*?)<\/script>/g)];
      if(scripts.length!==1)throw Error(`Expected one generated ${id} module bootstrap`);
      const [inline,bootstrap]=scripts[0];
      const name='webos-boot-'+hash(bootstrap).slice(0,16)+'.mjs';
      if(receipt.files.some(file=>file.path===name))throw Error(`${id} bootstrap path collision`);
      const transformed=html.replace(inline,'<script type="module" src="./'+name+'"></script>');
      await put(id+'/'+name,bootstrap);
      await put(id+'/index.html',transformed);
      total+=Buffer.byteLength(transformed)+Buffer.byteLength(bootstrap);
      continue;
    }
    await put(id+'/'+file.path,bytes);total+=bytes.length;
  }
  await put(id+'/component-build.json',receiptBytes);
  additionalReceipts[id+'Engine']={sourceCommit:receipt.sourceCommit,bytes:total,receiptSHA256:hash(receiptBytes),
    ...(graphicsEngines.some(app=>app.id===id)?{sourceTree:receipt.sourceTree}:{})};
}
// No backend/package/credential state is included in public output.
const receipt={schema:'webos-existing-viewer-build/1',engine:engine ? {sourceCommit:engine.sourceCommit,bytes:engineBytes,receiptSHA256:hash(await readFile(path.join(wordcraft,'component-build.json')))} : null,
  ...(filesPreview ? {developmentOnly:true,profile:'files-preview'} : {}),
  ...(photoTest||graphicsEngines.some(app=>app.review)?{developmentOnly:true}:{}),
  ...(pdfEngine?{pdfcraftEngine:{sourceCommit:pdfEngine.sourceCommit,bytes:pdfEngineBytes,receiptSHA256:hash(await readFile(path.join(pdfcraft,'component-build.json')))}}:{}),
  ...(speechReceipt?{speechEngine:speechReceipt}:{}),...(kiCadModels?{kiCadModels}:{}),...additionalReceipts,...(motionStudio?{motionStudio}:{}),...(Object.keys(threeDReceipts).length ? {threeDApps:threeDReceipts} : {}),sourceInputs:[...sourceInputs].map(([path,sha256])=>({path,sha256})),apps:launcherIds(),...background(),qualification:filesPreview ? 'Isolated Files workflow candidate.' : 'Source-assembled candidate. Real viewer/browser/account acceptance remains separate; WordCraft engine is a verified prebuilt input.'};
await put('viewer-build.json',JSON.stringify(receipt,null,2)+'\n');
console.log(JSON.stringify({output,apps:receipt.apps,sourceInputs:sourceInputs.size,engineBytes,engineSourceCommit:engine?.sourceCommit,guest:terminalEnabled,sourceAssembled:true}));
