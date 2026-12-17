// Browser checks against the isolated synthetic PoC only. Requires Edge or
// Chrome. Set P4_BROWSER to override the executable path.
import { spawn } from 'node:child_process';
import { existsSync, mkdtempSync } from 'node:fs';
import { rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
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
  throw new Error('PoC or debug port already in use');
const profile = mkdtempSync(join(tmpdir(), 'rehaverse-p4-browser-'));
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
    if (!message.id || !pending.has(message.id)) return;
    const { done, fail } = pending.get(message.id);
    pending.delete(message.id);
    if (message.error) fail(new Error(message.error.message));
    else done(message.result);
  };
  function send(method, params = {}) {
    return new Promise((done, fail) => {
      const next = ++id;
      pending.set(next, { done, fail });
      socket.send(JSON.stringify({ id: next, method, params }));
    });
  }
  async function evaluate(expression) {
    const result = await send('Runtime.evaluate', { expression, returnByValue: true });
    if (result.exceptionDetails) throw new Error(result.exceptionDetails.text);
    return result.result.value;
  }
  await send('Page.navigate', { url: base });
  let ready = false;
  for (let i = 0; i < 100 && !ready; i++) {
    await sleep(100);
    ready = await evaluate('!!document.querySelector(".rv-replay-stage__views")');
  }
  if (!ready) throw new Error('Synthetic PoC did not load');
  for (const [width, columns] of [
    [1280, 2],
    [390, 1],
  ]) {
    await send('Emulation.setDeviceMetricsOverride', {
      width,
      height: 900,
      deviceScaleFactor: 1,
      mobile: false,
    });
    const layout = await evaluate(`(() => {
      const grid = document.querySelector('.rv-replay-stage__views');
      return { columns: getComputedStyle(grid).gridTemplateColumns.split(' ').length,
        pageWidth: document.documentElement.scrollWidth, viewport: innerWidth };
    })()`);
    if (layout.columns !== columns || layout.pageWidth > layout.viewport)
      throw new Error('Unexpected layout at ' + width + ': ' + JSON.stringify(layout));
    console.log('Viewport', width, 'columns', layout.columns, 'no horizontal overflow');
  }
  await evaluate('document.querySelector("[role=tab][id$=tab-original]").focus()');
  await send('Input.dispatchKeyEvent', { type: 'keyDown', key: 'ArrowRight', code: 'ArrowRight' });
  await send('Input.dispatchKeyEvent', { type: 'keyUp', key: 'ArrowRight', code: 'ArrowRight' });
  const aligned = await evaluate(
    'document.querySelector("[role=tab][id$=tab-aligned]").getAttribute("aria-selected")',
  );
  if (aligned !== 'true') throw new Error('Keyboard tab navigation failed');
  console.log('Keyboard ArrowRight selected aligned playback');
} finally {
  socket?.close();
  processBrowser?.kill();
  server?.kill();
  await sleep(700);
  // Only remove the temporary profile created above in the OS temp directory.
  if (
    dirname(resolve(profile)) !== resolve(tmpdir()) ||
    !basename(profile).startsWith('rehaverse-p4-browser-')
  )
    throw new Error('Unexpected temporary profile path');
  await rm(profile, { recursive: true, force: true, maxRetries: 8, retryDelay: 300 });
}
