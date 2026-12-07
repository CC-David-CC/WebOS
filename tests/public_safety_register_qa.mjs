// Register disposable qualification accounts through the selected WebOS desktop.
import assert from 'node:assert/strict';
import {readFileSync, renameSync, writeFileSync} from 'node:fs';
import {pathToFileURL} from 'node:url';

const {browser, open, register, origin} =
  await import(pathToFileURL(process.env.WEBOS_BROWSER_HELPERS));
const output = process.env.PUBLIC_SAFETY_QA_ACCOUNTS;
assert(output, 'Set a private output path for the QA roster.');
const roles = ['admin','dispatcher','relief','officer','partner','supervisor','clerk','resident','outside'];
const existing = (() => {
  try { return JSON.parse(readFileSync(output, 'utf8')); }
  catch (error) { if (error.code === 'ENOENT') return {}; throw error; }
})();
const subjectPattern = /^user:[a-f0-9-]{36}$/;
function writePrivate(path, data) {
  const appended = path + '.partial';
  writeFileSync(appended, JSON.stringify(data), {mode:0o600, flag:'wx'});
  renameSync(appended, path);
}
const qa = await browser();
try {
  for (const role of roles) {
    if (existing[role]) continue;
    const context = await qa.createBrowserContext();
    try {
      const page = await context.newPage();
      await open(page);
      const response = page.waitForResponse(value => value.ok() &&
        new URL(value.url()).origin === origin &&
        new URL(value.url()).pathname.endsWith('/api/v1/auth'));
      const [account, issued] = await Promise.all([register(page), response]);
      const {identity} = await issued.json();
      assert.equal(identity?.kind, 'registered');
      assert.equal(identity.name, account.username);
      assert.match(identity.sub, subjectPattern);
      existing[role] = {...account, subject:identity.sub};
      writePrivate(output, existing);
      writePrivate(output + '.subjects', Object.fromEntries(
        Object.entries(existing).map(([key, record]) => [key, record.subject])
      ));
      console.log('Registered disposable QA role ' + role);
    } finally { await context.close(); }
  }
} finally { await qa.close(); }
