// Run against the development desktop with Files and Analog Workbench enabled.
// The test registers a disposable account and downloads the guest's real files.
import assert from 'node:assert/strict';
import {randomBytes} from 'node:crypto';
import {mkdtemp, readFile, rm} from 'node:fs/promises';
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
  await frame.waitForSelector('#workbench input');
  return frame;
}
async function run(frame, expected, pass) {
  await button(frame, '#workbench', 'Run sweep');
  await frame.waitForFunction(pass => document.querySelector('#workbench output')?.textContent.includes(
    pass ? 'Pass' : 'Outside target'), {}, pass);
  const hz = await frame.$eval('#workbench output', node => parseFloat(node.textContent));
  assert(Math.abs(hz - expected) < 1, 'Measured ' + hz + ' Hz');
  return hz;
}
async function nameFile(page, name) {
  const input = await page.waitForSelector('dialog[open] input');
  await input.evaluate(node => node.select());
  await input.type(name);
  await button(page, 'dialog[open]', 'Save');
  await page.waitForFunction(name => [...document.querySelectorAll('.window-content [role=status]')].some(
    node => node.textContent.includes('Saved /' + name + ' ')), {}, name);
}
async function filesItem(page, name) {
  return page.waitForSelector('.webos-files-browser [title="' + name + '"]');
}
async function reopen(page) {
  await (await filesItem(page, circuit)).click({count: 2});
  const frame = await editor(page);
  await frame.waitForFunction(() => Number(document.querySelector('#workbench input').value) === 200);
  return run(frame, 795.9, true);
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
          const [chooser] = await Promise.all([page.waitForFileChooser(), button(page, '.webos-files', 'Upload')]);
          await chooser.accept([path.join(downloads, circuit), path.join(downloads, sweep)]);
        }
        await filesItem(page, sweep);
        console.log(mode, 'reopened', await reopen(page), 'Hz');
        continue;
      }
      await launch(page, 'Electronics', 'Analog Workbench');
      const frame = await editor(page);
      assert.equal(Number(await frame.$eval('#workbench input', n => n.value)), 100);
      const baseline = await run(frame, 1591.5, false);
      const cap = await frame.$('#workbench input');
      await cap.click();
      await cap.evaluate(n => n.select());
      await cap.type('200');
      await cap.press('Enter');
      const cutoff = await run(frame, 795.9, true);

      await cap.focus();
      await page.keyboard.down('Control');
      await page.keyboard.press('s');
      await page.keyboard.up('Control');
      await nameFile(page, circuit);
      await button(frame, '#workbench', 'Export CSV');
      await nameFile(page, sweep);
      await button(frame, '#workbench', 'Save As');
      await nameFile(page, 'copy.bsc');
      await button(frame, '#workbench', 'Open');
      await (await page.waitForSelector('[aria-label="Choose file filter.bsc"]')).click();
      await frame.waitForFunction(() => document.querySelector('.doctabs')?.textContent.includes('filter.bsc'));
      await page.click(app + ' [aria-label="Close"]');
      await page.waitForFunction(selector => !document.querySelector(selector), {}, frameSelector);
      await launch(page, 'System Tools', 'Files');
      await filesItem(page, 'copy.bsc');
      if (mode === 'guest') {
        const doc = JSON.parse(await download(page, context, circuit));
        assert(Math.abs(doc.parts.find(part => part.id === 'C1').p.c - 200e-9) < 1e-18);
        const rows = (await download(page, context, sweep)).trim().split(/\r?\n/);
        assert.equal(rows.shift(), 'Frequency (Hz),V(OUT) gain (dB),V(OUT) phase (deg)');
        assert.equal(rows.length, 321);
        assert(rows.every(row => row.split(',').length === 3 && row.split(',').every(cell => Number.isFinite(Number(cell)))));
      }
      console.log(mode, baseline, '→', cutoff, 'Hz, reopened', await reopen(page), 'Hz');
    } finally {
      await context.close();
    }
  }
} finally {
  await browser.close();
  await rm(downloads, {recursive: true, force: true});
}
