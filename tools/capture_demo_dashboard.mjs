/** Exercise the actual UI export beside Grafana, or capture a named dashboard stage.
 * Credentials are read from private local files and never included in output/state.
 */
import { createRequire } from 'node:module';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { resolve } from 'node:path';
import { createHash, randomUUID } from 'node:crypto';

const require = createRequire(new URL('../frontend/package.json', import.meta.url));
const { chromium } = require('playwright');
const args = Object.fromEntries(process.argv.slice(2).map((value, index, all) => value.startsWith('--') ? [value.slice(2), all[index+1]] : []).filter(row => row.length));
const folder = resolve(args.output || 'artifacts/gate5-20261203');
await mkdir(folder, { recursive: true });
const grafanaURL = args.grafana || 'http://127.0.0.1:43000';
const applicationURL = args.application || 'http://127.0.0.1:48081';
const controlURL = args.control || 'http://127.0.0.1:49010';
const secret = (await readFile(resolve(args['grafana-password-file'] || 'artifacts/gate5-20261203/grafana-admin.password'), 'utf8')).trim();
const browser = await chromium.launch({ headless: true, channel: process.platform === 'win32' ? 'msedge' : undefined });
const context = await browser.newContext({ viewport: { width: 1600, height: 1050 }, timezoneId: 'America/Chicago' });
const page = await context.newPage();
const errors = [];
const observedStages = [];
let windowFrom = args.from;
page.on('pageerror', error => errors.push(error.message));
try {
  await page.goto(grafanaURL+'/login');
  await page.locator('input[name="user"]').fill('admin');
  await page.locator('input[name="password"]').fill(secret);
  await page.getByRole('button', { name: /log in|sign in/i }).click();
  await page.waitForURL(url => !url.pathname.includes('/login'), { timeout: 30000 });
  const dashboard = async (name, navigate=true, expectedStage=args.stage) => {
    const range = windowFrom ? `&from=${windowFrom}&to=${args.to || 'now'}` : '';
    await page.bringToFront();
    const paintedStage = expectedStage ? page.waitForResponse(async response => {
      if (!response.ok() || !response.url().includes('/api/ds/query')) return false;
      let payload;
      try { payload = await response.json(); }
      catch { return false; } // Navigation can cancel an older Grafana refresh.
      return Object.values(payload.results || {}).some(result => (result.frames || []).some(frame =>
        frame.schema.fields.some((field, index) => field.labels?.stage === expectedStage && frame.data.values[index].at(-1) === 1)
      ));
    }, { timeout: 20000 }) : null;
    if (navigate) await page.goto(grafanaURL+'/d/timesheet-demo/?orgId=1&kiosk&refresh=2s'+range);
    await page.getByText('Follow the export', { exact: true }).waitFor({ timeout: 30000 });
    await page.locator('canvas').first().waitFor({ timeout: 30000 });
    if (paintedStage) {
      await paintedStage;
      observedStages.push({ stage: expectedStage, receivedAt: Date.now() });
      // Query completion precedes React/canvas paint; wait for foreground frames.
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      await page.waitForTimeout(500);
    } else if (navigate) await page.waitForTimeout(1500);
    await page.screenshot({ path: resolve(folder, name+'.png') });
    if (navigate) {
      await page.mouse.wheel(0, 900);
      await page.waitForTimeout(1500);
      await page.screenshot({ path: resolve(folder, name+'-detail.png') });
    }
  };
  if (args.mode === 'ui') {
    const fixture = JSON.parse(await readFile(resolve(args['fixture-file'] || 'artifacts/gate2-20261203/fixture-private.json'), 'utf8'));
    const owner = fixture.personas.alice;
    const operator = (await readFile(resolve(args['operator-token-file'] || 'artifacts/gate3-20261203/operator.token'), 'utf8')).trim();
    const headers = { Authorization: 'Bearer '+operator, 'Content-Type': 'application/json' };
    const window = async () => {
      for (let attempt=0; attempt<15; attempt++) {
        const current = await (await fetch(controlURL+'/v1/status', { headers })).json();
        const response = await fetch(controlURL+'/v1/window', { method: 'POST', headers, body: JSON.stringify({ command_id: randomUUID(), expected_revision: current.revision, duration_seconds: 600 }) });
        if (response.ok) {
          // Compare metrics with the controller's own boundary. Client/network
          // latency must not exclude the just-accepted observation window.
          const confirmed = await (await fetch(controlURL+'/v1/status', { headers })).json();
          if (confirmed.view?.kind !== 'ui') throw new Error('UI window acknowledgement has no observed boundary');
          return Math.round(confirmed.view.started_at * 1000);
        }
        if (response.status !== 409 || current.operation) throw new Error('Unable to begin a scoped UI window: HTTP '+response.status);
        await new Promise(resolve => setTimeout(resolve, 500));
      }
      throw new Error('Publisher has not observed the idle boundary yet');
    };
    const completed = async (response, body) => {
      const authorization = (await response.request().allHeaders()).authorization;
      for (let attempt=0; attempt<90; attempt++) {
        const current = await (await fetch(applicationURL+'/api/exports/'+body.id, { headers: { Authorization: authorization } })).json();
        if (current.status === 'completed') return current;
        if (current.status === 'failed') throw new Error('UI export failed');
        await new Promise(resolve => setTimeout(resolve, 500));
      }
      throw new Error('UI export completion timed out');
    };
    const app = await context.newPage();
    await app.goto(applicationURL);
    await app.getByLabel('Username').fill(owner.username);
    await app.getByLabel('Password').fill(owner.password);
    await app.getByRole('button', { name: /Sign in/ }).click();
    await app.getByRole('link', { name: /Timesheets/ }).click();
    await app.getByLabel('From', { exact: true }).fill('2026-11-01');
    await app.getByLabel('Through', { exact: true }).fill('2026-11-30');
    await app.getByRole('checkbox').first().check();
    await window();
    let accepted = app.waitForResponse(response => response.url().endsWith('/api/exports') && response.request().method() === 'POST');
    await app.getByRole('button', { name: /Generate timesheets/ }).click();
    const firstResponse = await accepted;
    const first = await completed(firstResponse, await firstResponse.json());
    await app.locator('.export-card').first().getByRole('button', { name: /Download/ }).first().waitFor({ timeout: 30000 });
    await app.screenshot({ path: resolve(folder, 'ui-happy-path.png') });
    for (const check of await app.getByRole('checkbox').all()) await check.check();
    await app.getByRole('radio', { name: /Consolidated timesheet/ }).check();
    await app.getByLabel('From', { exact: true }).fill('2025-12-01');
    await app.getByLabel('Through', { exact: true }).fill('2026-11-30');
    await page.goto(grafanaURL+'/d/timesheet-demo/?orgId=1&kiosk&refresh=2s');
    await page.locator('canvas').first().waitFor({ timeout: 30000 });
    const started = await window();
    windowFrom = String(started);
    accepted = app.waitForResponse(response => response.url().endsWith('/api/exports') && response.request().method() === 'POST');
    await app.getByRole('button', { name: /Generate timesheets/ }).click();
    const secondResponse = await accepted;
    const second = await secondResponse.json();
    await page.bringToFront();
    // First establish the live stage, then make Grafana fetch and paint it.
    let processingObserved = false;
    for (let attempt=0; attempt<30; attempt++) {
      const query = `(lab_demo_stage{stage="Generating export"} == 1) and on() (max(lab_demo_view_started_seconds) >= ${started/1000-.5})`;
      const result = await (await fetch((args.prometheus || 'http://127.0.0.1:49090')+'/api/v1/query?query='+encodeURIComponent(query))).json();
      if (result.data?.result?.length) { processingObserved = true; break; }
      await new Promise(resolve => setTimeout(resolve, 400));
    }
    if (!processingObserved) throw new Error('Processing stage was not sampled in this UI window');
    await dashboard('ui-export-processing', true, 'Generating export');
    const secondCompleted = await completed(secondResponse, second);
    await app.locator('.export-card').first().getByRole('button', { name: /Download/ }).first().waitFor({ timeout: 45000 });
    const downloadEvent = app.waitForEvent('download');
    const fileRequest = app.waitForRequest(request => request.url().includes('/exports/'+second.id+'/files/'+second.tasks[0].id));
    await app.locator('.export-card').first().getByRole('button', { name: /Download/ }).first().click();
    await fileRequest;
    const download = await downloadEvent;
    await download.saveAs(resolve(folder, 'ui-annual.csv'));
    const checksum = createHash('sha256').update(await readFile(resolve(folder, 'ui-annual.csv'))).digest('hex');
    if (checksum !== secondCompleted.tasks[0].checksum) throw new Error('UI download checksum mismatch');
    await page.waitForTimeout(6500);
    await dashboard('ui-export-completed', true, 'Export complete');
    await writeFile(resolve(folder, 'ui-browser-evidence.json'), JSON.stringify({ first, second: secondCompleted, checksum, started, finished: Date.now(), consoleErrors: errors, observedStages }, null, 2));
    console.log(JSON.stringify({ passed: errors.length === 0, requests: [first.id, second.id], output: folder }));
  } else {
    await dashboard(args.name || 'dashboard');
    console.log(JSON.stringify({ captured: true, output: folder, name: args.name || 'dashboard', consoleErrors: errors }));
  }
  if (errors.length) process.exitCode = 1;
} catch (error) {
  await writeFile(resolve(folder, 'browser-capture-failure.json'), JSON.stringify({ at: Date.now(), message: error.message, consoleErrors: errors, url: page.url(), visibleHeadings: await page.getByRole('heading').allTextContents() }, null, 2));
  throw error;
} finally { await browser.close(); }
