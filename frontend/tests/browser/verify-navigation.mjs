// Exercises the real application shell in Edge/Chrome with isolated HTTP doubles.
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
const base = 'http://127.0.0.1:15176';
const debug = 'http://127.0.0.1:19230';
const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
async function available(url) {
  try {
    return (await fetch(url)).ok;
  } catch {
    return false;
  }
}
async function until(check, label) {
  for (let i = 0; i < 150; i++) {
    if (await check()) return;
    await sleep(100);
  }
  throw new Error('Timed out: ' + label);
}
if ((await available(base)) || (await available(debug + '/json/version')))
  throw new Error('Test ports already in use');
const profile = mkdtempSync(join(tmpdir(), 'rehaverse-navigation-browser-'));
let server, processBrowser, socket;
try {
  server = spawn(
    process.execPath,
    ['node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '15176', '--strictPort'],
    {
      cwd: root,
      windowsHide: true,
      stdio: 'ignore',
    },
  );
  await until(() => available(base), 'Vite');
  processBrowser = spawn(
    browser,
    [
      '--headless=new',
      '--disable-background-networking',
      '--disable-extensions',
      '--no-first-run',
      '--no-default-browser-check',
      '--remote-debugging-port=19230',
      '--remote-debugging-address=127.0.0.1',
      '--user-data-dir=' + profile,
      'about:blank',
    ],
    { windowsHide: true, stdio: 'ignore' },
  );
  await until(() => available(debug + '/json/version'), 'browser');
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
    if (result.exceptionDetails)
      throw new Error(result.exceptionDetails.exception?.description ?? result.exceptionDetails.text);
    return result.result.value;
  }
  async function waitFor(expression, label) {
    try {
      await until(async () => {
        try {
          return !!(await evaluate(expression));
        } catch {
          return false;
        }
      }, label);
    } catch (error) {
      throw new Error(
        error.message +
          ' at ' +
          (await evaluate('location.href + " " + document.body.innerText.slice(0, 1200)')),
      );
    }
  }
  const find = (selector, text) =>
    text === null
      ? `document.querySelector(${JSON.stringify(selector)})`
      : `Array.from(document.querySelectorAll(${JSON.stringify(selector)})).find(e => (e.getAttribute('aria-label') || e.textContent).trim() === ${JSON.stringify(text)})`;
  async function click(selector, text) {
    const expr = find(selector, text);
    await waitFor(`!!(${expr})`, text);
    const sidebar = selector === 'nav a' || text?.startsWith('Account menu');
    const position = `(() => { const e = ${expr}; e.scrollIntoView({block:'center'}); const r = e.getBoundingClientRect(); return {x:${sidebar ? 'r.x+Math.min(20,r.width/2)' : 'r.right-Math.min(8,r.width/2)'},y:r.y+r.height/2}; })()`;
    const point = await evaluate(position);
    await send('Input.dispatchMouseEvent', { type: 'mouseMoved', ...point });
    await sleep(300);
    const target = await evaluate(position);
    if (process.env.P4_BROWSER_DEBUG)
      console.log(
        text,
        target,
        await evaluate(`document.elementFromPoint(${target.x},${target.y})?.outerHTML.slice(0,300)`),
      );
    await send('Input.dispatchMouseEvent', {
      type: 'mousePressed',
      button: 'left',
      clickCount: 1,
      ...target,
    });
    await send('Input.dispatchMouseEvent', {
      type: 'mouseReleased',
      button: 'left',
      clickCount: 1,
      ...target,
    });
  }
  async function fill(selector, value) {
    await waitFor(`!!document.querySelector(${JSON.stringify(selector)})`, selector);
    await evaluate(
      `(() => { const e = document.querySelector(${JSON.stringify(selector)}); Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(e,${JSON.stringify(value)}); e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true})); })()`,
    );
  }
  async function signIn(email) {
    await fill('#signin-email', email);
    await fill('#signin-password', 'demo1234');
    await click('button', 'Sign in');
  }
  await send('Page.enable');
  await send('Runtime.enable');
  await send('Emulation.setDeviceMetricsOverride', {
    width: 1280,
    height: 900,
    deviceScaleFactor: 1,
    mobile: false,
  });
  // Only this browser's requests are intercepted. The application is unchanged.
  await send('Page.addScriptToEvaluateOnNewDocument', {
    source: `
    (() => {
      const original = window.fetch.bind(window);
      window.fetch = async (input, init) => {
        const url = new URL(typeof input === 'string' ? input : input.url, location.href);
        if (!url.pathname.startsWith('/api/v1/sessions') && url.pathname !== '/api/v1/exercises') return original(input, init);
        const { navigationResponse } = await import('/tests/browser/navigationFixtures.ts');
        return navigationResponse(url.pathname);
      };
    })();
  `,
  });
  await send('Page.navigate', { url: base + '/login' });
  await signIn('demo@rehaverse.local');
  await waitFor(`location.pathname === '/exercises'`, 'trainee capture');
  await click('button.rv-xcard__select', null);
  await click('button', 'Continue');
  await click('button.rv-rcard', null);
  await click('button', 'Continue');
  await waitFor(`!!document.querySelector('input[type=checkbox]')`, 'camera setup');
  await click('label.rv-capture__consent', null);
  await click('button', 'Continue');
  await waitFor(
    `!!document.querySelector('button[disabled]') && document.body.innerText.includes('MotionMirror becomes available')`,
    'capture unavailable action',
  );
  await click('nav a', 'My Sessions');
  await waitFor(
    `location.pathname === '/sessions' && document.body.innerText.includes('Session first')`,
    'saved sessions',
  );
  await click('a', 'View MotionMirror');
  await waitFor(
    `location.pathname === '/motion-mirror' && new URLSearchParams(location.search).get('sessionId') === 'first'`,
    'selected replay',
  );
  await waitFor(
    `document.body.innerText.includes('Approved display projection unavailable or incompatible.')`,
    'replay unavailable without approved projection',
  );
  await click('a', 'Back to previous view');
  await waitFor(`location.pathname === '/sessions'`, 'return to sessions');
  await click('nav a', 'Capture');
  await waitFor(`location.pathname === '/exercises'`, 'capture from sidebar');
  await click('nav a', 'My Sessions');
  await waitFor(`location.pathname === '/sessions'`, 'sessions from sidebar');
  await click('button', 'Account menu for Demo User');
  await click('[role=menuitem]', 'Sign out');
  await signIn('supervisor@rehaverse.local');
  await waitFor(
    `location.pathname === '/supervisor' && location.search.includes('tab=reviews')`,
    'supervisor landing',
  );
  await click('nav a', 'References');
  await waitFor(`location.search.includes('tab=references')`, 'reference tab');
  await click('nav a', 'Review Queue');
  await click('button', 'Forward arm raise · first');
  await waitFor(
    `location.search.includes('sessionId=first') && !!document.querySelector('[role=tab][id$="tab-replay"]')`,
    'selected review',
  );
  await click('[role=tab]', 'MotionMirror');
  await waitFor(
    `document.querySelector('[role=tab][id$="tab-replay"]')?.getAttribute('aria-selected') === 'true'`,
    'reused replay tab',
  );
  await waitFor(
    `document.body.innerText.includes('Approved display projection unavailable or incompatible.')`,
    'supervisor replay workspace',
  );
  await click('a', 'View MotionMirror');
  await waitFor(
    `location.pathname === '/motion-mirror' && location.search.includes('sessionId=first')`,
    'supervisor standalone replay',
  );
  await click('a', 'Back to previous view');
  await waitFor(
    `location.pathname === '/supervisor' && location.search.includes('sessionId=first')`,
    'return to selected review',
  );
  await send('Page.reload');
  await waitFor(`!!document.querySelector('[role=tab][id$="tab-replay"]')`, 'selected review reload');
  console.log(
    'PASS: capture unavailable state, sidebar sessions, selected replay, return navigation, Review Queue, supervisor replay and reload (isolated HTTP doubles).',
  );
} finally {
  socket?.close();
  processBrowser?.kill();
  server?.kill();
  await sleep(700);
  if (
    dirname(resolve(profile)) !== resolve(tmpdir()) ||
    !basename(profile).startsWith('rehaverse-navigation-browser-')
  )
    throw new Error('Unexpected temporary profile path');
  await rm(profile, { recursive: true, force: true, maxRetries: 8, retryDelay: 300 });
}
