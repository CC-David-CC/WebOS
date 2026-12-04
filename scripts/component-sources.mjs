import {execFileSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

const reader = fileURLToPath(new URL('./component_sources.py', import.meta.url));
const selections = new Map();

export function componentCommit(root, path, revision = 'HEAD') {
  const key = JSON.stringify([root, revision]);
  if (!selections.has(key)) {
    const result = execFileSync('python3', [reader, 'list', '--root', root, '--revision', revision], {encoding: 'utf8'});
    selections.set(key, JSON.parse(result));
  }
  const pin = selections.get(key)[path];
  if (!pin) throw Error('Assembly has no source pin for ' + path);
  return pin.commit;
}

export function isGitObjectId(value, format) {
  const length = {sha1: 40, sha256: 64}[format];
  return typeof value === 'string' && value.length === length && /^[0-9a-f]+$/.test(value) && /[1-9a-f]/.test(value);
}
