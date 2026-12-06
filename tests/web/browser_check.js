#!/usr/bin/env node
// Opens the exported web build in a real browser, the way GitHub Pages would serve it, and uses it.
//
//     node tests/web/browser_check.js <the folder with index.html> [a folder for the pictures]
//
// The folder is served from this computer under a path of its own (/buddies/, as a project's
// page is under /<repository>/ on GitHub Pages), with nothing a plain web host does not send.
// The build has to manage with that: the Web preset is exported without threads, which need
// headers that GitHub Pages cannot send.
//
// Checked, each with a picture kept:
//   - every file of the build arrives, and the app starts;
//   - the room fills the page, and a buddy stands on its floor;
//   - a right-click on the buddy opens its menu;
//   - the Settings button opens the Settings page, and Close brings the room back;
//   - the room follows the page when the browser's window changes size;
//   - a switch flipped on the Settings page is still flipped after the page is loaded again
//     (what the app saves is kept in the browser's own storage);
//   - nothing was reported as an error on the way.
//
// It needs Node and Playwright ("playwright", or "playwright-core" with a browser already on the
// computer: BROWSER_CHANNEL=chrome uses Google Chrome). The automatic build runs it after the
// Web export (.github/workflows/build.yml).
'use strict';
const fs = require('fs');
const http = require('http');
const path = require('path');

let chromium;
try {
  ({ chromium } = require('playwright'));
} catch (missing) {
  ({ chromium } = require('playwright-core'));
}

const FOLDER = path.resolve(process.argv[2] || 'build/web');
const PICTURES = path.resolve(process.argv[3] || 'web-check');
const UNDER = '/buddies/';
const START_SECONDS = Number(process.env.START_SECONDS || 180);
// The colours of MateRoom (ui/mate_room.gd): the wall at its top, and the floor.
const WALL = [0x1b, 0x1d, 0x3a];
const FLOOR = [0x3a, 0x35, 0x70];
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.wasm': 'application/wasm',
  '.pck': 'application/octet-stream', '.png': 'image/png', '.json': 'application/json', '.txt': 'text/plain; charset=utf-8',
};

let passed = 0;
let failed = 0;
function check(ok, what) {
  if (ok) passed += 1; else failed += 1;
  console.log(`${ok ? '  ok  ' : ' FAIL '} ${what}`);
}

// A plain web host: files, their types and their sizes, and nothing else.
function serve() {
  const server = http.createServer((request, answer) => {
    const asked = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
    if (!asked.startsWith(UNDER)) {
      answer.writeHead(404).end('Not found');
      return;
    }
    let file = path.join(FOLDER, asked.slice(UNDER.length) || 'index.html');
    if (!file.startsWith(FOLDER) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
      answer.writeHead(404).end('Not found');
      return;
    }
    answer.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream', 'Content-Length': fs.statSync(file).size });
    fs.createReadStream(file).pipe(answer);
  });
  return new Promise(done => server.listen(0, '127.0.0.1', () => done(server)));
}

function near(colour, wanted, slack = 10) {
  return colour.every((part, i) => Math.abs(part - wanted[i]) <= slack);
}

(async () => {
  check(fs.existsSync(path.join(FOLDER, 'index.html')), `there is a web build in ${FOLDER}`);
  if (failed) process.exit(1);
  fs.mkdirSync(PICTURES, { recursive: true });
  const server = await serve();
  const address = `http://127.0.0.1:${server.address().port}${UNDER}`;
  const browser = await chromium.launch({
    channel: process.env.BROWSER_CHANNEL || undefined,
    // (No graphics card where this runs by itself: the browser draws WebGL in software.)
    args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  const context = await browser.newContext({ viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  const reader = await context.newPage();  // reads the pictures (see look)
  const said = [];
  const errors = [];
  const fetched = [];
  page.on('console', message => {
    said.push(`[${message.type()}] ${message.text()}`);
    if (message.type() === 'error') errors.push(message.text());
  });
  page.on('pageerror', error => errors.push(`the page: ${error.message}`));
  page.on('requestfailed', request => errors.push(`not fetched: ${request.url()} (${request.failure() ? request.failure().errorText : '?'})`));
  page.on('response', response => {
    fetched.push(`${response.status()} ${new URL(response.url()).pathname}`);
    if (response.status() >= 400) errors.push(`HTTP ${response.status()}: ${response.url()}`);
  });

  // A picture of the page, and what is in it: the colour in two corners, and where the pixels
  // are that belong to neither the wall nor the floor, in the strip the buddies stand in.
  const look = async name => {
    const png = await page.screenshot({ path: path.join(PICTURES, `${name}.png`) });
    return reader.evaluate(async ({ data }) => {
      const picture = new Image();
      picture.src = `data:image/png;base64,${data}`;
      await picture.decode();
      const canvas = document.createElement('canvas');
      canvas.width = picture.width;
      canvas.height = picture.height;
      const pen = canvas.getContext('2d');
      pen.drawImage(picture, 0, 0);
      const pixels = pen.getImageData(0, 0, canvas.width, canvas.height).data;
      const at = (x, y) => Array.from(pixels.slice((y * canvas.width + x) * 4, (y * canvas.width + x) * 4 + 3));
      let count = 0, sum_x = 0, sum_y = 0, grey = 0, lit = 0, first_lit = null;
      for (let y = 0; y < canvas.height; y += 2) {
        for (let x = 0; x < canvas.width; x += 2) {
          const [r, g, b] = at(x, y);
          // (A menu's own colour: a dark grey, which nothing of the room is.)
          if (Math.abs(r - g) < 4 && Math.abs(g - b) < 4 && r > 40 && r < 90) grey += 1;
          // (A switch that is on, at the right of the Settings page: bright cyan.)
          if (x > canvas.width - 120 && y > 60 && r < 120 && g > 190 && b > 210) {
            lit += 1;
            if (first_lit === null) first_lit = { x: x + 6, y: y + 8 };
          }
          if (y > canvas.height - 360 && y < canvas.height - 40 && (r > 120 || g > 120)) {
            count += 1; sum_x += x; sum_y += y;
          }
        }
      }
      return {
        width: canvas.width, height: canvas.height,
        top: at(6, 6), bottom: at(6, canvas.height - 6),
        bright: count, x: count ? sum_x / count : 0, y: count ? sum_y / count : 0, grey, lit, first_lit,
      };
    }, { data: png.toString('base64') });
  };
  const room_is_up = seen => near(seen.top, WALL) && near(seen.bottom, FLOOR);
  // Looks until [wanted] says yes to what is seen, or for [seconds] at most (a slow computer
  // draws the page in software, and takes its time). Returns what was seen last.
  const look_until = async (name, wanted, seconds = 20) => {
    const until = Date.now() + seconds * 1000;
    let seen = null;
    do {
      await page.waitForTimeout(700);
      seen = await look(name);
    } while (!wanted(seen) && Date.now() < until);
    return seen;
  };

  // Godot's own page takes its "loading" bar away once the app has started; if it cannot start,
  // it says why in a notice instead.
  const wait_for_start = async () => {
    const began = Date.now();
    let notice = '';
    let started = false;
    while (!started && !notice && Date.now() - began < START_SECONDS * 1000) {
      await page.waitForTimeout(500);
      ({ started, notice } = await page.evaluate(() => {
        const status = document.getElementById('status');
        const note = document.getElementById('status-notice');
        const hidden = !status || getComputedStyle(status).display === 'none' || getComputedStyle(status).visibility === 'hidden';
        return { started: hidden, notice: !hidden && note && getComputedStyle(note).display !== 'none' ? note.textContent.trim() : '' };
      }));
    }
    return { started, notice, seconds: ((Date.now() - began) / 1000).toFixed(1) };
  };
  // The room, once a buddy is in it. (A buddy takes a moment to arrive, and may be walking.)
  const wait_for_room = name => look_until(name, seen => room_is_up(seen) && seen.bright > 300, 40);

  await page.goto(address, { waitUntil: 'load', timeout: 60000 });
  const { started, notice, seconds } = await wait_for_start();
  check(started, `the app starts on the page (${seconds} s)${notice ? `; the page says: ${notice}` : ''}`);
  for (const file of ['index.js', 'index.wasm', 'index.pck']) {
    check(fetched.includes(`200 ${UNDER}${file}`), `${file} arrives from under ${UNDER}`);
  }
  check(await page.evaluate(() => !window.crossOriginIsolated), 'with none of the headers that threads would need (GitHub Pages cannot send them)');
  if (!started) {
    await look('not-started');
    console.log(said.join('\n'));
    await browser.close();
    server.close();
    console.log(`\n${passed} passed, ${failed} failed`);
    process.exit(1);
  }

  const seen = await wait_for_room('1-room');
  check(seen.width === 1280 && seen.height === 800, `the page is filled: ${seen.width} x ${seen.height}`);
  check(room_is_up(seen), `the room is on it: wall ${seen.top}, floor ${seen.bottom}`);
  check(seen.bright > 300, `and a buddy stands in the room (at ${Math.round(seen.x)}, ${Math.round(seen.y)})`);

  // Its menu: a right-click, as on a computer. The buddy may walk on, so a few tries.
  const menu_is_up = now => now.grey > seen.grey + 5000;
  let menu = seen;
  for (let tries = 0; tries < 4 && !menu_is_up(menu); tries++) {
    const now = await look('2-before-menu');
    await page.mouse.click(now.x, now.y, { button: 'right' });
    menu = await look_until('2-menu', menu_is_up, 6);
  }
  check(menu_is_up(menu), 'a right-click on the buddy opens its menu');
  await page.keyboard.press('Escape');
  const closed = await look_until('3-menu-closed', now => !menu_is_up(now) && room_is_up(now));
  check(!menu_is_up(closed) && room_is_up(closed), 'and Escape closes it');

  // The Settings page covers the room; Close brings the room back.
  const settings_button = { x: 1280 - 53, y: 34 };
  const close_button = { x: 1238, y: 32 };
  await page.mouse.click(settings_button.x, settings_button.y);
  const settings = await look_until('4-settings', now => !near(now.bottom, FLOOR) && now.first_lit !== null);
  check(!near(settings.bottom, FLOOR) && settings.first_lit !== null, 'the Settings button opens the Settings page, over the room');
  await page.mouse.click(close_button.x, close_button.y);
  const back = await look_until('5-room-again', room_is_up);
  check(room_is_up(back), 'and Close brings the room back');

  // The browser's window made smaller, and as it was again.
  await page.setViewportSize({ width: 900, height: 600 });
  const fits = now => now.width === 900 && now.height === 600 && room_is_up(now) && now.bright > 300;
  const smaller = await look_until('6-smaller', fits);
  check(fits(smaller), `the room follows the page to another size: ${smaller.width} x ${smaller.height}, the buddy at ${Math.round(smaller.x)}, ${Math.round(smaller.y)}`);
  await page.setViewportSize({ width: 1280, height: 800 });
  await look_until('6-as-it-was', now => now.width === 1280 && room_is_up(now));

  // What the app saves is in the browser's own storage, for the next visit: the first switch of
  // the Settings page is turned off, the page loaded again, and the switch looked at.
  await page.mouse.click(settings_button.x, settings_button.y);
  const before = await look_until('7-settings-before', now => now.first_lit !== null);
  check(before.first_lit !== null, 'the Settings page has its switches, on');
  if (before.first_lit !== null) {
    const is_off = now => now.lit > 0 && now.lit < before.lit && now.first_lit.y > before.first_lit.y + 10;
    await page.mouse.click(before.first_lit.x, before.first_lit.y);
    const flipped = await look_until('8-switch-off', is_off);
    check(is_off(flipped), 'a click turns the first of them off');
    // (The app writes its settings as they change; the browser is given a moment to store them.)
    await page.waitForTimeout(2000);
    await page.reload({ waitUntil: 'load', timeout: 60000 });
    const again = await wait_for_start();
    check(again.started, `the page loads again (${again.seconds} s)${again.notice ? `; the page says: ${again.notice}` : ''}`);
    if (again.started) {
      await wait_for_room('9-room-after-loading-again');
      await page.mouse.click(settings_button.x, settings_button.y);
      const after = await look_until('10-settings-after', now => now.first_lit !== null);
      check(is_off(after) && after.lit === flipped.lit, 'and the switch is still off: the settings were kept in the browser');
    }
  }

  check(errors.length === 0, `nothing was reported as an error${errors.length ? `:\n        ${errors.slice(0, 12).join('\n        ')}` : ''}`);
  await browser.close();
  server.close();
  console.log(`\n${passed} passed, ${failed} failed (pictures in ${PICTURES})`);
  process.exit(failed ? 1 : 0);
})().catch(problem => {
  console.error('The check could not be finished:', problem);
  process.exit(1);
});
