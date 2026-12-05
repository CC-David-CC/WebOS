// Run against the development desktop with Files and Analog Workbench enabled.
// The test registers a disposable account and downloads the guest's real files.
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {mkdir, mkdtemp, readFile, rm, writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import path from 'node:path';
import puppeteer from 'puppeteer-core';

const origin = process.env.WEBOS_VIEWER_ORIGIN;
assert(origin, 'Set WEBOS_VIEWER_ORIGIN to your disposable development desktop.');
const downloads = await mkdtemp(path.join(tmpdir(), 'analog-workbench-'));
const browser = await puppeteer.launch({
  executablePath: process.env.WEBOS_TEST_CHROMIUM || '/snap/chromium/current/usr/lib/chromium-browser/chrome',
  headless: true,
  args: ['--disable-dev-shm-usage', '--enable-unsafe-swiftshader', '--use-angle=swiftshader']
});
const username = 'analog' + randomBytes(6).toString('hex');
const password = randomBytes(16).toString('hex');
const circuit = 'filter.bsc', sweep = 'sweep.csv';
const seedFiles = path.join(downloads, 'seed');
await mkdir(seedFiles);
const filter = JSON.parse(await readFile(new URL('../apps/betterspice/examples/filters/rc-low-pass.bsc', import.meta.url), 'utf8'));
filter.sim.ac = {source: 'V1', fStart: 10, fStop: 100000, ppd: 80};
await writeFile(path.join(seedFiles, circuit), JSON.stringify(filter));
const app = '.window[data-app-id="analog-workbench"]';
const frameSelector = app + ' iframe[title="Analog Workbench schematic editor"]';

async function button(view, scope, label) {
  const handle = await view.waitForFunction((scope, label) =>
    [...document.querySelectorAll(scope + ' button')].find(node => node.offsetWidth &&
      (node.querySelector('.row-text') || node).textContent.trim() === label), {}, scope, label);
  await handle.asElement().click();
}
async function launch(page, group, name) {
  await page.click('.app-menu-button');
  await button(page, '.menu-pane', group);
  await button(page, '.menu-pane', name);
}
async function editor(page) {
  const frame = await (await page.waitForSelector(frameSelector)).contentFrame();
  await frame.waitForSelector('.app .menu [data-menu="File"]', {visible: true});
  return frame;
}
async function menuCommand(frame, menu, id) {
  await frame.click(`.menu [data-menu="${menu}"]`);
  await (await frame.waitForSelector(`.menu [data-cmd="${id}"]`, {visible: true})).click();
}
async function chooseCircuit(page, name) {
  await (await page.waitForSelector(`[aria-label="Choose file ${name}"]`)).click();
}
async function run(frame) {
  await menuCommand(frame, 'Analysis', 'analysis.ac');
  await frame.waitForSelector('.analysis [aria-label="Export CSV"]:enabled', {visible: true});
  assert.equal(await frame.evaluate(() => window.__bs.analysis().kind), 'ac');
}
async function capacitance(frame) {
  await frame.evaluate(() => window.__bs.select(['C1']));
  return frame.waitForSelector('#f-c', {visible: true});
}
async function upload(page, ...paths) {
  const [chooser] = await Promise.all([page.waitForFileChooser(), button(page, '.webos-files', 'Upload')]);
  await chooser.accept(paths);
}
async function nameFile(page, name) {
  const input = await page.waitForSelector('dialog[open] input');
  await input.evaluate(node => node.select());
  await input.type(name);
  await button(page, 'dialog[open]', 'Save');
  await savedFile(page, name);
}
async function savedFile(page, name) {
  await page.waitForFunction(name => [...document.querySelectorAll('.window-content [role=status]')].some(
    node => node.textContent.includes('Saved /' + name + ' ')), {}, name);
}
async function filesItem(page, name) {
  return page.waitForSelector('.webos-files-browser [title="' + name + '"]');
}
async function reopen(page) {
  await (await filesItem(page, circuit)).click({count: 2});
  const frame = await editor(page);
  const cap = await capacitance(frame);
  assert.match(await cap.evaluate(n => n.value), /^200[\s\u2060]*nF$/);
  await run(frame);
}
async function account(page, register) {
  await page.click('.account');
  await page.click('[data-account-action="' + (register ? 'register' : 'signin') + '"]');
  await page.type('form [aria-label="Username"]', username);
  await page.type('form [aria-label="Password"]', password);
  if (register) await page.type('form [aria-label="Confirm password"]', password);
  await button(page, 'form', register ? 'Register' : 'Sign in');
  await page.waitForFunction(name => document.querySelector('.account')?.textContent.includes(name), {}, username);
}
async function download(page, context, name) {
  const session = await page.createCDPSession();
  try {
    await session.send('Browser.setDownloadBehavior', {behavior: 'allow', downloadPath: downloads,
      browserContextId: context.id, eventsEnabled: true});
    const completed = new Promise((resolve, reject) => {
      const timeout = setTimeout(() => reject(Error('Download timed out: ' + name)), 20000);
      session.on('Browser.downloadProgress', event => {
        if (event.state !== 'inProgress') {
          clearTimeout(timeout);
          if (event.state === 'completed') resolve();
          else reject(Error('Download ' + event.state));
        }
      });
    });
    await (await filesItem(page, name)).click();
    await Promise.all([completed, button(page, '.webos-files', 'Download')]);
    return await readFile(path.join(downloads, name), 'utf8');
  } finally {
    await session.detach();
  }
}
try {
  for (const mode of ['guest', 'fresh guest', 'registered', 'fresh sign-in']) {
    const context = await browser.createBrowserContext();
    try {
      const page = await context.newPage();
      await page.setViewport({width: 1400, height: 920});
      await page.goto(origin);
      await page.waitForFunction(() => !!window.desktopLab?.session && !!document.querySelector('.account'));
      if (mode === 'registered' || mode === 'fresh sign-in') await account(page, mode === 'registered');
      if (mode.startsWith('fresh')) {
        await launch(page, 'System Tools', 'Files');
        if (mode === 'fresh guest') {
          await upload(page, path.join(downloads, circuit), path.join(downloads, sweep));
        }
        await filesItem(page, sweep);
        await reopen(page);
        console.log(mode, 'reopened the edited circuit and ran AC analysis');
        continue;
      }
      await launch(page, 'Electronics', 'Analog Workbench');
      const frame = await editor(page);
      assert.equal(await frame.$('#workbench'), null);
      assert.match(await frame.$eval('.doctabs', n => n.textContent), /untitled/i);
      assert.equal(await frame.evaluate(() => window.__bs.firstPartOfType(['cap'])), null);
      await frame.click('.menu [data-menu="View"]');
      assert.equal(await frame.$('.menu [data-cmd="view.filterExercise"]'), null);
      await frame.click('.menu [data-menu="View"]');
      if (mode === 'guest') {
        await launch(page, 'System Tools', 'Files');
        await upload(page, path.join(seedFiles, circuit));
        await filesItem(page, circuit);
        await page.click('.window[data-app-id="files"] [aria-label="Close"]');
      } else {
        await page.evaluate(async (name, source) => {
          const {files} = await window.workspaceFileContext();
          await files.write(name, new TextEncoder().encode(source), null);
        }, circuit, JSON.stringify(filter));
      }
      await menuCommand(frame, 'File', 'file.open');
      await chooseCircuit(page, circuit);
      await frame.waitForFunction(() => document.querySelector('.doctabs')?.textContent.includes('filter.bsc'));
      const simulate = await frame.waitForSelector('.simbtn:enabled', {visible: true});
      assert.equal(await simulate.evaluate(button => button.textContent.trim()), 'Simulate');
      assert.match(await simulate.evaluate(button => button.title), /Ctrl\+Alt\+Enter/);
      const cap = await capacitance(frame);
      assert.match(await cap.evaluate(n => n.value), /^100[\s\u2060]*nF$/);
      await cap.click();
      await cap.evaluate(n => n.select());
      await cap.type('200n');
      await cap.press('Enter');

      if (mode === 'guest') {
        await cap.focus();
        await page.keyboard.down('Control');
        await page.keyboard.press('s');
        await page.keyboard.up('Control');
      } else {
        await menuCommand(frame, 'File', 'file.save');
      }
      await savedFile(page, circuit);
      if (mode === 'guest') {
        await frame.focus('.menu [data-menu="Simulate"]');
        await page.keyboard.down('Control');
        await page.keyboard.down('Alt');
        await page.keyboard.press('Enter');
        await page.keyboard.up('Alt');
        await page.keyboard.up('Control');
        await frame.waitForFunction(() => window.__bs.analysis().kind === 'tran');
      }
      await run(frame);
      await frame.click('.analysis [aria-label="Export CSV"]');
      await nameFile(page, sweep);
      await menuCommand(frame, 'File', 'file.saveAs');
      await nameFile(page, 'copy.bsc');
      await menuCommand(frame, 'File', 'file.open');
      await chooseCircuit(page, circuit);
      await frame.waitForFunction(() => document.querySelector('.doctabs')?.textContent.includes('filter.bsc'));
      await page.click(app + ' [aria-label="Close"]');
      await page.waitForFunction(selector => !document.querySelector(selector), {}, frameSelector);
      await launch(page, 'System Tools', 'Files');
      await filesItem(page, 'copy.bsc');
      if (mode === 'guest') {
        const doc = JSON.parse(await download(page, context, circuit));
        assert(Math.abs(doc.parts.find(part => part.id === 'C1').p.c - 200e-9) < 1e-18);
        const rows = (await download(page, context, sweep)).trim().split(/\r?\n/);
        const columns = rows.shift().split(',');
        const out = columns.findIndex(name => /v\s*\(?out\)?.*db/i.test(name));
        assert(out > 0, columns.join(','));
        assert.equal(rows.length, 321);
        const samples = rows.map(row => row.split(',').map(Number));
        assert(samples.every(row => row.length === columns.length && row.every(Number.isFinite)));
        const target = samples[0][out] - 10 * Math.log10(2);
        const crossing = samples.findIndex(row => row[out] < target);
        assert(crossing > 0);
        const lo = samples[crossing - 1], hi = samples[crossing];
        const cutoff = lo[0] * (hi[0] / lo[0]) ** ((target - lo[out]) / (hi[out] - lo[out]));
        assert(Math.abs(cutoff - 795.9) < 1, 'Measured ' + cutoff + ' Hz');
      }
      await reopen(page);
      console.log(mode, 'saved, exported and reopened the edited circuit');
    } finally {
      await context.close();
    }
  }
  const phone = await browser.createBrowserContext();
  try {
    const page = await phone.newPage();
    await page.setViewport({width: 390, height: 844, isMobile: true, hasTouch: true});
    await page.goto(origin);
    await page.waitForFunction(() => !!window.desktopLab?.session);
    await launch(page, 'Electronics', 'Analog Workbench');
    const frame = await editor(page);
    assert.equal(await frame.$('#workbench'), null);
    await menuCommand(frame, 'File', 'file.save');
    await nameFile(page, 'phone-circuit.bsc');
    await menuCommand(frame, 'File', 'file.open');
    await chooseCircuit(page, 'phone-circuit.bsc');
    await frame.waitForFunction(() => document.querySelector('.doctabs')?.textContent.includes('phone-circuit.bsc'));
    console.log('phone', 'saved and opened a blank circuit through File');
  } finally {
    await phone.close();
  }
} finally {
  await browser.close();
  await rm(downloads, {recursive: true, force: true});
}
