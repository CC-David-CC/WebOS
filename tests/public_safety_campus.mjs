// Run only against the isolated Public Safety desktop and producer service.
import assert from 'node:assert/strict';
import {createHash, randomBytes, randomUUID} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync, statSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {pathToFileURL} from 'node:url';

const {browser, open, launch, button, files, file, origin} =
  await import(pathToFileURL(process.env.WEBOS_BROWSER_HELPERS));
const accounts = JSON.parse(readFileSync(process.env.PUBLIC_SAFETY_QA_ACCOUNTS));
const temporary = mkdtempSync(join(tmpdir(), 'public-safety-campus-'));
const photo = join(temporary, 'synthetic-campus-photo.png');
const png = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aYV4AAAAASUVORK5CYII=', 'base64');
writeFileSync(photo, png);
const phase = process.env.PUBLIC_SAFETY_QA_PHASE || 'all';
assert(['all','exercise','reopen'].includes(phase), 'Choose a supported qualification phase.');
const resumePath = process.env.PUBLIC_SAFETY_QA_RESUME;
assert(phase === 'all' || resumePath, 'A private resume path is required for a split run.');
let saved;
if (phase === 'reopen') {
  assert.equal(statSync(resumePath).mode & 0o777, 0o600);
  saved = JSON.parse(readFileSync(resumePath, 'utf8'));
}
const tag = saved?.tag ?? randomUUID().slice(0, 8);
assert.match(tag, /^[a-f0-9]{8}$/);
const agency = 'Campus qualification ' + tag;
const residentTitle = 'Resident key report ' + tag;
const kioskTitle = 'Kiosk key report ' + tag;
const publicText = 'A key was logged at the fictional campus service desk.';
const extract = publicText + ' [redacted]';
const privateText = 'Exercise locker code LOCKER-TEST-42';
const workspace = '.window.focused .police-workspace ';
const workspaceStatus = workspace.trim() + ' > output';
let b = await browser();

async function session(role, app) {
  const context = await b.createBrowserContext();
  const page = await context.newPage();
  await open(page);
  if (role) {
    const account = accounts[role];
    await page.click('button.account');
    await page.click('[data-account-action=signin]');
    await page.type('[aria-label="Username"]', account.username);
    await page.type('[aria-label="Password"]', account.password);
    await button(page, 'Sign in', '.account-form ');
    await page.waitForFunction(() => document.querySelector('button.account')?.ariaLabel?.startsWith('Session: qa'));
  }
  if (app) await launch(page, 'Public Safety', app);
  return page;
}

async function provision() {
  const page = await session('admin', 'Police Dispatch');
  await page.waitForSelector('summary::-p-text(Provision an agency)');
  await page.click('summary::-p-text(Provision an agency)');
  await page.$eval('details form:has([data-add])', (form, settings) => {
    form.querySelector('[name=name]').value = settings.agency;
    form.querySelector('[name=profile]').value = 'Campus';
    form.querySelector('[name=mode]').value = 'training';
    form.querySelector('[name=publicIntake]').checked = true;
    form.querySelector('[name=intakeLabel]').value = 'Campus resident ' + settings.tag;
    for (const [i, [actor, subject]] of settings.staff.entries()) {
      if (i) form.querySelector('[data-add=staff]').click();
      const row = form.querySelectorAll('[data-kind=staff]')[i];
      row.querySelector('[name=actor]').value = actor;
      row.querySelector('[name=role]').value = actor === 'partner' ? 'officer' : actor;
      row.querySelector('[name=subject]').value = subject;
    }
    form.querySelector('[data-add=units]').click();
    form.querySelector('[data-kind=units] [name=name]').value = 'Campus Unit 1';
    form.querySelector('[name=officer]').value = 'officer';
    form.requestSubmit();
  }, {
    agency, tag,
    staff: ['dispatcher','officer','partner','supervisor','clerk'].map(role => [role, accounts[role].subject])
  });
  await page.waitForFunction(() => document.querySelector('details form:has([data-add]) output')?.textContent.startsWith('Created agency'));
  const created = await page.$eval('details form:has([data-add]) output', node => node.textContent.split(' ').at(-1));
  assert.match(created, /^[a-f0-9-]{36}$/);
  return created;
}

async function duty(page) {
  const selector = workspace + '[data-op=named-desk]';
  const handle = await page.waitForFunction((target, name) => [...document.querySelectorAll(target)]
    .find(node => node.textContent.startsWith(name + ' ·')), {}, selector, agency);
  await handle.asElement().click();
  await handle.dispose();
  await page.waitForSelector(workspace + ':is([data-op=start-shift],[data-op=end-shift])');
  if (await page.$(workspace + '[data-op=start-shift]'))
    await page.click(workspace + '[data-op=start-shift]');
  await page.waitForSelector(workspace + '[data-op=end-shift]');
}

async function refresh(page) {
  const handle = await page.waitForSelector(workspace + '[data-op=refresh]');
  await handle.click();
  await page.waitForFunction(button => !button.isConnected, {}, handle);
  await handle.dispose();
}

async function submit(page, selector, values = {}) {
  await page.waitForSelector(selector);
  await page.$eval(selector, (form, data) => {
    const status = form.closest('.police-workspace').querySelector(':scope > output');
    status.textContent = '';
    for (const [name, value] of Object.entries(data)) form.elements[name].value = value;
    form.requestSubmit();
  }, values);
  await page.waitForFunction(target => {
    const status = document.querySelector(target);
    return status?.textContent && status.textContent !== 'Saving…';
  }, {timeout: 20000}, workspaceStatus);
  const status = await page.$eval(workspaceStatus, node => node.textContent);
  assert.match(status, /saved|confirmed|acknowledged|updated/i, status);
}

const action = name => workspace + 'form[data-action="' + name + '"]';
const review = (intake, outcome) => action('Review intake') +
  ':has(input[name=intake][value="' + intake + '"]):has(input[name=outcome][value="' + outcome + '"])';

async function verifyFilesRelease(page) {
  await page.click(workspace + '[data-op=export]');
  await button(page, 'Use this folder', '.codi-file-picker ');
  await page.waitForFunction(() => document.querySelector('.window.focused .police-workspace > output')?.textContent.startsWith('Saved '));
  const path = await page.$eval(workspaceStatus, node => node.textContent.slice(6).replace(/^\//, ''));
  const id = await files(page);
  const version = await file(page, id, 'snapshot', {path});
  const result = await page.$eval('.window[data-window="'+id+'"]', async (node, request) => {
    const value = await node.appView.execute('download', request);
    return new TextDecoder().decode(value.data instanceof Blob ? await value.data.arrayBuffer() : value.data);
  }, {path, expectedRevision: version.sha256, acceptedRevision: version.acceptedRevision});
  assert.equal(result, extract);
  return {path, sha256:version.sha256};
}

async function runRecords(dispatcher) {
  await dispatcher.select(workspace + '[name=tab]', 'board');
  await submit(dispatcher, action('Assign'), {unit: 'Campus Unit 1'});
  const officer = await session('officer', 'Police Dispatch');
  await duty(officer);
  await submit(officer, action('Unit status'), {state: 'Acknowledged'});
  await submit(officer, action('Field update'), {detail: 'Inventory inspection at the service desk'});
  await officer.click(workspace + '[data-app=police-records][data-field=call]');
  await submit(officer, action('Start report'), {title: 'Campus case ' + tag});
  await submit(officer, action('Register evidence'), {label: 'KEY-01', description: 'Fictional key'});
  await submit(officer, action('Transfer evidence'), {custodian: 'partner', note: 'Sealed item received'});
  const partner = await session('partner', 'Police Records');
  await duty(partner);
  await submit(partner, action('Transfer evidence'), {custodian: 'officer', note: 'Sealed item returned'});
  await refresh(officer);
  await submit(officer, action('Submitted'), {body: 'Private witness detail. ' + privateText});
  const supervisor = await session('supervisor', 'Police Records');
  await duty(supervisor);
  await submit(supervisor, action('Returned'), {body: 'Specify the service desk location'});
  await refresh(officer);
  await submit(officer, action('Submitted'), {body: publicText + ' ' + privateText});
  await refresh(supervisor);
  await submit(supervisor, action('Approved'), {body: 'Fictional case reviewed and approved'});
  return officer;
}

async function reviewRelease(intake, officer, beforePublish) {
  const clerk = await session('clerk', 'Police Records');
  await duty(clerk);
  const prepare = action('Prepare resident release');
  await clerk.waitForSelector(prepare);
  await clerk.click(prepare + ' [data-op=copy-narrative]');
  const textarea = prepare + ' [name=public_text]';
  await clerk.$eval(textarea, (node, secret) => {
    const start = node.value.indexOf(secret);
    if (start < 0) throw Error('Expected the submitted narrative in the extract editor.');
    node.setSelectionRange(start, start + secret.length);
  }, privateText);
  await clerk.click(prepare + ' [data-op=redact]');
  assert.equal(await clerk.$eval(textarea, node => node.value), extract);
  await submit(clerk, prepare, {intake});
  const publish = action('Publish resident release');
  await clerk.waitForSelector(publish);
  const reviewText = await clerk.$$eval(workspace + 'pre', nodes => nodes.map(node => node.textContent));
  assert(reviewText.includes(extract));
  assert(reviewText.every(text => !text.includes(privateText)));
  await beforePublish();
  await submit(clerk, publish);
  await refresh(officer);
  await submit(officer, action('Supplement'), {body: 'Internal amendment entered after issue.'});
  return verifyFilesRelease(clerk);
}

async function indexIntakes(page) {
  await page.select(workspace + '[name=tab]', 'intake');
  await page.waitForFunction((scope, first, second) => {
    const titles = [...document.querySelectorAll(scope + '.police-card h3')].map(node => node.textContent);
    return titles.includes(first) && titles.includes(second);
  }, {}, workspace, residentTitle, kioskTitle);
  const entries = await page.$$eval(workspace + '.police-card', cards => cards.map(card => ({
    title: card.querySelector('h3')?.textContent,
    intake: card.querySelector('input[name=intake]')?.value,
    text: card.innerText,
  })));
  const residentCard = entries.find(card => card.title === residentTitle);
  assert(residentCard.text.includes('synthetic-campus-photo.png'));
  assert(residentCard.text.includes(createHash('sha256').update(png).digest('hex')));
  const resident = residentCard.intake;
  const kiosk = entries.filter(card => card.title === kioskTitle);
  assert.equal(kiosk.length, 1, 'A signed retry must produce exactly one kiosk intake');
  await submit(page, review(resident, 'accepted'), {resolution: 'Accepted campus photo report'});
  const call = await page.$eval(review(kiosk[0].intake, 'duplicate') + ' [name=call]', node => node.options[0].value);
  await submit(page, review(kiosk[0].intake, 'duplicate'), {call, resolution: 'Same incident as the resident photo report'});
  const states = await page.$$eval(workspace + '.police-card', cards => cards.map(card => ({
    title: card.querySelector('h3')?.textContent, text: card.innerText,
  })));
  assert(states.find(card => card.title === residentTitle).text.includes('accepted · Call #' + call));
  assert(states.find(card => card.title === kioskTitle).text.includes('duplicate · Call #' + call));
  return resident;
}

const destination = 'resident';

function enrollProducer(exercise) {
  const enroll = process.env.PUBLIC_SAFETY_QA_ENROLL_PRODUCER;
  assert(enroll, 'Configure the source-backed producer enrollment command.');
  const result = spawnSync(enroll, [exercise, 'kiosk', 'Campus kiosk ' + tag], {encoding:'utf8'});
  assert.equal(result.status, 0, 'Producer enrollment failed.');
  const credential = result.stdout.match(/^Producer bearer \(shown once\): ([a-zA-Z0-9_-]{40,64})$/m)?.[1];
  assert(credential, 'Producer enrollment did not return a bound bearer credential.');
  return credential;
}

async function sendKiosk(credential) {
  const destination = new URL('/producer/intake', process.env.PUBLIC_SAFETY_QA_PRODUCER_URL);
  assert(['127.0.0.1','localhost','[::1]'].includes(destination.hostname));
  const event = {
    source: 'kiosk',
    event_key: randomUUID(),
    title: kioskTitle,
    location: 'Campus service desk',
    statement: 'Kiosk observation for the same fictional recovered key.',
  };
  const send = body => fetch(destination, {
    method: 'POST',
    headers: {authorization: 'Bearer ' + credential, 'content-type': 'application/json'},
    body: JSON.stringify(body),
  });

  const first = await send(event);
  assert(first.ok, 'Authenticated producer returned ' + first.status);
  const result = await first.json();
  const retry = await send(event);
  assert(retry.ok, 'Signed replay returned ' + retry.status);
  const replayed = await retry.json();
  assert.match(result.id, /^[a-f0-9-]{36}$/);
  assert.equal(replayed.id, result.id);
  assert.equal(replayed.replayed, true);
  assert.equal((await send({...event,title:'Changed signed event'})).status, 409);
}

async function receiptResponse(page, exercise, intake, code) {
  return page.evaluate(async fields => {
    const response = await fetch('/gateway/public-safety-portal', {
      method: 'POST',
      headers: {'content-type': 'application/json'},
      body: JSON.stringify({operation:'receipt', ...fields}),
    });
    return {status:response.status, data:await response.json()};
  }, {exercise, intake, receipt_code:code});
}

async function selectCampusDestination(page, exercise) {
  const chooser = '.window.focused select[name=destination]';
  const value = exercise + '|' + destination;
  await page.waitForFunction((selector, selected) => [...(document.querySelector(selector)?.options ?? [])]
    .some(option => option.value === selected), {}, chooser, value);
  await page.select(chooser, value);
}

async function residentReport(page, exercise) {
  const form = '.window.focused form[data-action=submit-intake]';
  await selectCampusDestination(page, exercise);
  await page.type(form + ' [name=title]', residentTitle);
  await page.type(form + ' [name=location]', 'Campus service desk');
  await page.type(form + ' [name=statement]', 'Fictional recovered key. Synthetic photo attached.');
  const label = await page.$(form + ' [name=display_label]');
  if (label) await label.type('Campus resident');
  const file = await page.waitForSelector(form + ' input[type=file]');
  await file.uploadFile(photo);
  await page.$eval(form, node => node.requestSubmit());
  const code = await page.waitForSelector('.window.focused [data-role=receipt-code]');
  const identifier = await page.waitForSelector('.window.focused [data-role=intake-id]');
  const receiptCode = await code.evaluate(node => (node.value || node.textContent).trim());
  const intake = await identifier.evaluate(node => (node.value || node.textContent).trim());
  assert.match(receiptCode, /^[a-zA-Z0-9_-]{32,}$/);
  assert.match(intake, /^[a-f0-9-]{36}$/);
  const initial = await receiptResponse(page, exercise, intake, receiptCode);
  assert.equal(initial.status,200);
  assert.equal(initial.data.state,'received');
  assert.equal(initial.data.release,null);
  const ungranted = await receiptResponse(page, exercise, intake, randomBytes(32).toString('base64url'));
  assert([400,403,404].includes(ungranted.status));
  assert(!Object.hasOwn(ungranted.data, 'release'));
  return {intake, receiptCode};
}

async function openVisibleReceipt(page, exercise, intake, receiptCode) {
  const form = '.window.focused form[data-action=lookup]';
  await selectCampusDestination(page, exercise);
  await page.waitForSelector(form);
  await page.$eval(form, (node, fields) => {
    for (const [name,value] of Object.entries(fields)) {
      if (node.elements[name]) node.elements[name].value = value;
    }
    node.requestSubmit();
  }, {exercise, intake, receipt_code:receiptCode});
  await page.waitForFunction(text => {
    const node = document.querySelector('.window.focused [data-role=public-release]');
    return node?.textContent.includes(text);
  }, {timeout:15000}, extract);
}

async function bundleIdentity() {
  const response = await fetch(new URL('/assets/desktop/apps.json', origin));
  assert(response.ok);
  const {apps} = await response.json();
  const ids = ['police-dispatch','police-records','public-safety-portal'];
  return Object.fromEntries(ids.map(id => {
    const app = apps.find(entry => entry.id === id);
    assert.match(app?.bundleSHA256 ?? '', /^[a-f0-9]{64}$/);
    return [id, app.bundleSHA256];
  }));
}

async function caseDigest(page) {
  const current = await page.$eval(workspace.trim(), root => {
    const caseSelect = root.querySelector('select[name=report]');
    const history = [...root.querySelectorAll('table')].filter(table =>
      ['Revision','Time'].includes(table.querySelector('th')?.textContent) &&
      table.querySelector('tbody tr')
    );
    return {
      case: caseSelect.value,
      title: caseSelect.selectedOptions[0].textContent,
      history: history.map(table => [...table.querySelectorAll('tbody tr')].map(row =>
        [...row.cells].map(cell => cell.textContent))),
    };
  });
  assert(current.title.includes('Campus case ' + tag));
  assert.equal(current.history[0].at(-1)[1], 'Supplement');
  assert.equal(current.history[1].length, 3);
  return {id:current.case, checksum:createHash('sha256').update(JSON.stringify(current)).digest('hex')};
}

async function exerciseCampus(bundles) {
  const exercise = await provision();
  const dispatcher = await session('dispatcher', 'Police Dispatch');
  await duty(dispatcher);
  assert.match(await dispatcher.$eval(workspace.trim(), node => node.innerText), /No calls to show/);
  await dispatcher.select(workspace + '[name=tab]', 'intake');
  assert.match(await dispatcher.$eval(workspace.trim(), node => node.innerText), /No resident submissions/);
  await sendKiosk(enrollProducer(exercise));
  const resident = await session(null, 'Public Safety Portal');
  const {intake,receiptCode} = await residentReport(resident, exercise);
  await refresh(dispatcher);
  assert.equal(await indexIntakes(dispatcher), intake);
  const officer = await runRecords(dispatcher);
  const exported = await reviewRelease(intake, officer, async () => {
    const current = await receiptResponse(resident, exercise, intake, receiptCode);
    assert.equal(current.status, 200);
    assert.equal(current.data.state, 'accepted');
    assert.equal(current.data.release, null);
  });
  const after = await receiptResponse(resident, exercise, intake, receiptCode);
  assert.equal(after.status, 200);
  assert.equal(after.data.release.public_text, extract);
  assert.equal(after.data.release.revision, 5);
  assert(!JSON.stringify(after.data).includes(privateText));
  const denied = await receiptResponse(resident, exercise, intake, randomBytes(32).toString('base64url'));
  assert([400,403,404].includes(denied.status));
  assert(!JSON.stringify(denied.data).includes(extract));
  console.log('PASS campus photo receipt, authenticated kiosk retry, linked dispositions, custody, correction, redacted release, and exact Files export.');
  return {
    origin, bundles, tag, exercise, intake, receiptCode, exported,
    caseBinding:await caseDigest(officer), releaseId:after.data.release.id,
  };
}

async function reopenCampus(proof, bundles) {
  assert.equal(proof.origin, origin);
  assert.deepEqual(proof.bundles, bundles);
  const resident = await session(null, 'Public Safety Portal');
  await openVisibleReceipt(resident, proof.exercise, proof.intake, proof.receiptCode);
  const receipt = await receiptResponse(resident, proof.exercise, proof.intake, proof.receiptCode);
  assert.equal(receipt.data.release.id, proof.releaseId);
  assert.equal(receipt.data.release.revision, 5);
  const officer = await session('officer', 'Police Records');
  await duty(officer);
  await officer.select(workspace + 'select[name=report]', proof.caseBinding.id);
  assert.deepEqual(await caseDigest(officer), proof.caseBinding);
  const clerk = await session('clerk');
  const filesId = await files(clerk);
  const version = await file(clerk, filesId, 'snapshot', {path:proof.exported.path});
  assert.equal(version.sha256, proof.exported.sha256);
  console.log('PASS fresh browser reopened the exact private receipt, officer case revisions and custody, and clerk Files revision on the same app build.');
}

try {
  const bundles = await bundleIdentity();
  if (phase !== 'reopen') {
    saved = await exerciseCampus(bundles);
    if (resumePath) writeFileSync(resumePath, JSON.stringify(saved), {mode:0o600, flag:'wx'});
  }
  if (phase === 'all') {
    await b.close();
    b = await browser();
  }
  if (phase !== 'exercise') await reopenCampus(saved, bundles);
} finally {
  await b.close();
  rmSync(temporary, {recursive:true,force:true});
}
