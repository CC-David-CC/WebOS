/** Build an independent, committed app with its own npm recipe and inventory its native assets. */
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFile,writeFile,readdir} from 'node:fs/promises';
import path from 'node:path';

const checkout = path.resolve(process.argv[2]);
const git = (...args) => execFileSync('git',args,{cwd:checkout,encoding:'utf8'}).trim();
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const manifest = JSON.parse(await readFile(path.join(checkout,'webos/app.json')));
const sourceCommit = git('rev-parse','HEAD');
if (git('status','--porcelain')) throw Error('Build the committed application in a clean checkout.');
execFileSync('npm',['run','build'],{cwd:checkout,stdio:'inherit'});
const dist = path.join(checkout,'dist');
const files = [];
async function collect(folder) {
  for (const dirent of await readdir(path.join(dist,folder),{withFileTypes:true})) {
    const relative = path.join(folder,dirent.name);
    if (dirent.isDirectory()) await collect(relative);
    else if (dirent.isFile() && relative !== 'component-build.json') {
      const bytes = await readFile(path.join(dist,relative));
      files.push({path:relative,bytes:bytes.length,sha256:sha(bytes)});
    } else if (!dirent.isFile()) throw Error('Unsupported build output '+relative);
  }
}
await collect('');
if (git('status','--porcelain') || git('rev-parse','HEAD') !== sourceCommit) throw Error('Source changed during build.');
await writeFile(path.join(dist,'component-build.json'),JSON.stringify({component:manifest.id,sourceCommit,
  sourceTree:git('rev-parse','HEAD^{tree}'),lockSHA256:sha(await readFile(path.join(checkout,'package-lock.json'))),files},null,2));
