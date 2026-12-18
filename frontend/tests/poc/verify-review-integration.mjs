// Browser verification of the isolated synthetic review story only.
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync, writeFileSync } from 'node:fs';
import { rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
const evidence = fileURLToPath(new URL('../../../docs/replay/evidence/', import.meta.url));
const browser =
  process.env.P4_BROWSER ||
  [
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
  ].find(existsSync);
if (!browser) throw new Error('Set P4_BROWSER to a Chrome or Edge executable');
const base = 'http://127.0.0.1:15175';
const debug = 'http://127.0.0.1:19229';
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
async function available(url) {
  try {
    return (await fetch(url)).ok;
  } catch {
    return false;
  }
}
async function waitFor(url) {
  for (let i = 0; i < 100; i++) {
    if (await available(url)) return;
    await sleep(150);
  }
  throw new Error('Timed out waiting for ' + url);
}
if ((await available(base)) || (await available(debug + '/json/version')))
  throw new Error('Test ports already in use');
const profile = mkdtempSync(join(tmpdir(), 'rehaverse-review-browser-'));
let server, processBrowser, socket;
try {
  server = spawn(
    process.execPath,
    ['node_modules/vite/bin/vite.js', '--config', 'tests/poc/vite.config.ts'],
    { cwd: root, windowsHide: true, stdio: 'ignore' },
  );
  await waitFor(base);
  processBrowser = spawn(
    browser,
    [
      '--headless=new',
      '--disable-background-networking',
      '--disable-extensions',
      '--no-first-run',
      '--no-default-browser-check',
      '--remote-debugging-port=19229',
      '--remote-debugging-address=127.0.0.1',
      '--user-data-dir=' + profile,
      'about:blank',
    ],
    { windowsHide: true, stdio: 'ignore' },
  );
  await waitFor(debug + '/json/version');
  const tabs = await (await fetch(debug + '/json/list')).json();
  socket = new WebSocket(tabs.find((tab) => tab.type === 'page').webSocketDebuggerUrl);
  await new Promise((done, fail) => {
    socket.onopen = done;
    socket.onerror = fail;
  });
  let id = 0;
  const pending = new Map();
  socket.onmessage = ({ data }) => {
    const message = JSON.parse(data);
    if (message.method === 'Runtime.exceptionThrown')
      console.error(message.params.exceptionDetails.exception?.description ?? 'Browser exception');
    if (!pending.has(message.id)) return;
    const { done, fail } = pending.get(message.id);
    pending.delete(message.id);
    if (message.error) fail(new Error(message.error.message));
    else done(message.result);
  };
  const send = (method, params = {}) =>
    new Promise((done, fail) => {
      const next = ++id;
      pending.set(next, { done, fail });
      socket.send(JSON.stringify({ id: next, method, params }));
    });
  async function evaluate(expression) {
    const result = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.text);
    return result.result.value;
  }
  await send('Runtime.enable');
  await send('Page.navigate', { url: base + '/?poc=review-integration' });
  let ready = false;
  for (let i = 0; i < 100 && !ready; i++) {
    await sleep(100);
    ready = await evaluate('!!document.querySelector("form[aria-label=\\"Feedback review\\"]")');
  }
  if (!ready)
    throw new Error(
      'Synthetic review story did not load: ' +
        (await evaluate('document.body.innerText')) +
        ' Fetch status: ' +
        (await evaluate(`fetch('/api/v1/sessions').then(r => r.status).catch(e => String(e))`)),
    );
  for (const [width, height] of [
    [1280, 900],
    [390, 844],
  ]) {
    await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false });
    await sleep(200);
    const layout = await evaluate(
      '({ pageWidth: document.documentElement.scrollWidth, viewport: innerWidth, height: document.documentElement.scrollHeight })',
    );
    if (layout.pageWidth > layout.viewport) throw new Error('Horizontal overflow at ' + width);
    const shot = await send('Page.captureScreenshot', {
      format: 'png',
      captureBeyondViewport: true,
      clip: { x: 0, y: 0, width, height: layout.height, scale: 1 },
    });
    writeFileSync(
      join(evidence, `P4_10_12C_REVIEW_SYNTHETIC_${width}.png`),
      Buffer.from(shot.data, 'base64'),
    );
    console.log('Synthetic review viewport', width, 'no horizontal overflow');
  }
  await evaluate('document.querySelector("[role=tab][id$=tab-references]").click()');
  await sleep(200);
  await evaluate('document.querySelector("[role=tab][id$=tab-references]").focus()');
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowRight', code: 'ArrowRight' });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'ArrowRight', code: 'ArrowRight' });
  await sleep(200);
  if (
    (await evaluate(
      'document.querySelector("[role=tab][id$=tab-reviews]").getAttribute("aria-selected")',
    )) !== 'true'
  )
    throw new Error('Keyboard navigation failed');
  console.log('Keyboard navigation passed');
} finally {
  socket?.close();
  processBrowser?.kill();
  server?.kill();
  await sleep(700);
  if (
    dirname(resolve(profile)) !== resolve(tmpdir()) ||
    !basename(profile).startsWith('rehaverse-review-browser-')
  )
    throw new Error('Unexpected temporary profile path');
  await rm(profile, { recursive: true, force: true, maxRetries: 8, retryDelay: 300 });
}
