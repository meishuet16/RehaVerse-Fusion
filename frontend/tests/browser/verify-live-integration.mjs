// Real HTTP/SQLite browser test. All data and provenance attestations are test-only.
import { spawn, spawnSync } from 'node:child_process';
import { existsSync, mkdtempSync, readFileSync } from 'node:fs';
import { rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const frontend = fileURLToPath(new URL('../../', import.meta.url));
const backend = resolve(frontend, '../backend');
const python = process.env.P4_PYTHON || join(backend, '.venv/Scripts/python.exe');
const browser =
  process.env.P4_BROWSER ||
  [
    'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',
    'C:/Program Files/Google/Chrome/Application/chrome.exe',
  ].find(existsSync);
if (!browser || !existsSync(python)) throw new Error('Set P4_BROWSER and P4_PYTHON');
const base = 'http://127.0.0.1:15177';
const api = 'http://127.0.0.1:18091';
const debug = 'http://127.0.0.1:19231';
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
async function until(check, label) {
  for (let i = 0; i < 200; i++) {
    try {
      if (await check()) return;
    } catch {
      /* wait for startup */
    }
    await sleep(100);
  }
  throw new Error('Timed out: ' + label);
}
async function available(url) {
  return (await fetch(url)).ok;
}
for (const url of [base, api + '/api/v1/exercises', debug + '/json/version']) {
  try {
    await fetch(url);
    throw new Error('Port in use: ' + url);
  } catch (error) {
    if (error.message.startsWith('Port in use')) throw error;
  }
}
const temp = mkdtempSync(join(tmpdir(), 'rehaverse-p4-live-browser-'));
const profile = join(temp, 'profile');
const env = {
  ...process.env,
  P4_TEST_DB: join(temp, 'test.db'),
  P4_TEST_ATTESTATION: join(temp, 'attestation.json'),
  P4_TEST_SEED: join(temp, 'seed.json'),
};
let apiProcess, vite, chrome, socket;
try {
  const seed = spawnSync(python, ['-m', 'tests.p4_browser_seed'], {
    cwd: backend,
    env,
    windowsHide: true,
    encoding: 'utf8',
  });
  if (seed.status !== 0) throw new Error(seed.stderr || seed.stdout);
  const sid = JSON.parse(readFileSync(env.P4_TEST_SEED, 'utf8')).session_id;
  apiProcess = spawn(
    python,
    [
      '-m',
      'uvicorn',
      'tests.p4_live_app:app',
      '--host',
      '127.0.0.1',
      '--port',
      '18091',
      '--log-level',
      'error',
    ],
    { cwd: backend, env, windowsHide: true, stdio: 'ignore' },
  );
  await until(() => available(api + '/api/v1/exercises'), 'backend');
  vite = spawn(
    process.execPath,
    ['node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '15177', '--strictPort'],
    { cwd: frontend, env: { ...env, VITE_BACKEND_URL: api }, windowsHide: true, stdio: 'ignore' },
  );
  await until(() => available(base), 'Vite');
  chrome = spawn(
    browser,
    [
      '--headless=new',
      '--disable-background-networking',
      '--disable-extensions',
      '--no-first-run',
      '--remote-debugging-port=19231',
      '--remote-debugging-address=127.0.0.1',
      '--user-data-dir=' + profile,
      'about:blank',
    ],
    { windowsHide: true, stdio: 'ignore' },
  );
  await until(() => available(debug + '/json/version'), 'browser');
  const tabs = await (await fetch(debug + '/json/list')).json();
  socket = new WebSocket(tabs.find((tab) => tab.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.onopen = resolve;
    socket.onerror = reject;
  });
  let id = 0;
  const pending = new Map();
  socket.onmessage = ({ data }) => {
    const msg = JSON.parse(data);
    if (!pending.has(msg.id)) return;
    const [resolve, reject] = pending.get(msg.id);
    pending.delete(msg.id);
    if (msg.error) reject(new Error(msg.error.message));
    else resolve(msg.result);
  };
  const send = (method, params = {}) =>
    new Promise((resolve, reject) => {
      pending.set(++id, [resolve, reject]);
      socket.send(JSON.stringify({ id, method, params }));
    });
  const evaluate = async (expression) => {
    const r = await send('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    if (r.exceptionDetails) throw new Error(r.exceptionDetails.text);
    return r.result.value;
  };
  const wait = (expression, label) => until(() => evaluate(expression), label);
  const click = async (selector, text) => {
    const expr = `Array.from(document.querySelectorAll(${JSON.stringify(selector)})).find(e =>
      (e.getAttribute('aria-label') || e.textContent).trim() === ${JSON.stringify(text)})`;
    await wait(`!!(${expr})`, text);
    await evaluate(`(${expr}).click()`);
  };
  const fill = async (selector, value) => {
    await wait(`!!document.querySelector(${JSON.stringify(selector)})`, selector);
    await evaluate(`(() => { const e = document.querySelector(${JSON.stringify(selector)});
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(e,${JSON.stringify(value)});
      e.dispatchEvent(new Event('input',{bubbles:true})); })()`);
  };
  const serverLogin = async (name) => {
    const status =
      await evaluate(`fetch('/api/v1/auth/login', {method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({login:${JSON.stringify(name + '@example.test')},password:'synthetic-test-password'})}).then(r=>r.status)`);
    if (status !== 200) throw new Error('Server login: ' + status);
  };
  const demoLogin = async (email) => {
    await fill('#signin-email', email);
    await fill('#signin-password', 'demo1234');
    await click('button', 'Sign in');
  };
  await send('Page.enable');
  await send('Runtime.enable');
  await send('Page.navigate', { url: base + '/login' });
  await wait('!!document.querySelector("#signin-email")', 'login');
  await serverLogin('trainee');
  await demoLogin('demo@rehaverse.local');
  await click('nav a', 'My Sessions');
  await wait(`document.body.innerText.includes(${JSON.stringify(sid)})`, 'real session list');
  await click('a', 'View MotionMirror');
  await wait(
    `location.pathname === '/motion-mirror' && location.search.includes(${JSON.stringify(sid)})`,
    'replay route',
  );
  await wait(
    "document.body.innerText.includes('Approved display projection unavailable or incompatible.')",
    'projection withheld',
  );
  await send('Page.reload');
  await wait(
    "document.body.innerText.includes('Approved display projection unavailable or incompatible.')",
    'replay reload',
  );
  await click('button', 'Account menu for Demo User');
  await click('[role=menuitem]', 'Sign out');
  await serverLogin('supervisor');
  await demoLogin('supervisor@rehaverse.local');
  await wait("location.pathname === '/supervisor'", 'supervisor workspace');
  await wait(`document.body.innerText.includes(${JSON.stringify(sid)})`, 'authorized queue');
  await click('button', 'Forward arm raise \u00b7 ' + sid);
  await wait(
    `location.search.includes(${JSON.stringify(sid)}) && !!document.querySelector('[role=tab][id$="tab-replay"]')`,
    'selected review',
  );
  await click('[role=tab]', 'MotionMirror');
  await wait(
    "document.body.innerText.includes('Approved display projection unavailable or incompatible.')",
    'review replay',
  );
  await send('Page.reload');
  await wait(
    `location.search.includes(${JSON.stringify(sid)}) && !!document.querySelector('[role=tab][id$="tab-replay"]')`,
    'review reload',
  );
  console.log(
    'PASS: real HTTP/SQLite session list, authorized replay, supervisor queue and reload; projection unavailable as expected.',
  );
} finally {
  socket?.close();
  for (const process of [chrome, vite, apiProcess]) process?.kill();
  await sleep(900);
  if (dirname(temp) !== tmpdir() || !temp.includes('rehaverse-p4-live-browser-'))
    throw new Error('Unexpected temp path');
  await rm(temp, { recursive: true, force: true, maxRetries: 10, retryDelay: 300 });
}
