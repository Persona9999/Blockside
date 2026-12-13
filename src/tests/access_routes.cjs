// TASK-1542. From Blockside run node src/tests/access_routes.cjs [ship ids].
// Needs local Chrome and playwright-core. Exercise a disposable copy of the built game.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright-core');

// Compiled into the page's existing shipCheck scope. Each case owns its ship,
// so advancing the clock and simulating damage cannot affect a saved game.
async function measure(id) {
  await loadHull(id);
  const t = HULLT[id];
  const s = makeShip(0, 'blue', 0, 0, t, 0);
  const out = { id, fixed: !!t.fixed, stairs: 0, errors: [], geometryErrors: [], warnings: [] };
  if (out.fixed) return out;
  const n = s.nav;
  for (const d of s.ladDrop || []) if (!d.rope) out.errors.push([d.name, d.why]);
  for (const issue of deckLink(s).issues) out.errors.push([issue.where, issue.msg]);
  for (const ladder of ladCheck(s)) {
    for (const issue of ladder.issues) {
      (issue.lv === 'error' ? out.geometryErrors : out.warnings).push([ladder.name, issue.what, issue.msg]);
    }
  }
  if (!n) {
    if (shipLadders(t).some(l => !l.rope)) out.errors.push(['no navigation']);
    return out;
  }
  const rigid = new Set(shipLadders(t).filter(l => !l.rope).map(l => l.name));
  function travel(k, up) {
    const l = n.ladders[k];
    const [from, to, ia, ib] = up ? [l.lo, l.hi, l.ia, l.ib] : [l.hi, l.lo, l.ib, l.ia];
    const a = n.levels[from].N, b = n.levels[to].N;
    const pos = navPos(a, ia), end = navPos(b, ib);
    const route = () => handRoute(s, from, to, pos[0], end[0], a.reg[ia], b.reg[ib]);
    if (!route()) throw Error('no route');
    // Select this exact stair even if the planner has a shorter alternative.
    const h = { lv: from, wait: 1, legs: [{c:k, up}] };
    const c = { pos, hand: h };
    for (let i = 0; i < 3600 && (h.legs.length || h.climb); i++) {
      SIMT += 1 / 30;
      stepHand(s, c, 1 / 30);
    }
    if (h.lv !== to || h.climb || handReg(s, c) !== b.reg[ib]) throw Error('failed landing');
    l.broken = true;
    try {
      if (route()?.some(leg => leg.c === k)) throw Error('broken stair still routed');
    } finally { l.broken = false; }
  }
  for (const [i, l] of n.ladders.entries()) {
    if (!rigid.has(l.name)) continue;
    out.stairs++;
    try {
      travel(i, true);
      travel(i, false);
    } catch (e) { out.errors.push([l.name, String(e)]); }
  }
  return out;
}

async function run() {
  const ids = process.argv.slice(2);
  if (!ids.length) ids.push(...fs.readdirSync('src/config/ships').filter(f => f.endsWith('.json')).map(f => f.slice(0,-5)));
  const file = path.resolve('access-test-' + process.pid + '.html');
  const source = fs.readFileSync('index.html','utf8');
  const token = 'function shipCheck(id) {';
  if (!source.includes(token)) throw Error('Missing shipCheck in index.html');
  let created = false;
  const browser = await chromium.launch({channel:'chrome', args:['--enable-unsafe-swiftshader','--allow-file-access-from-files']});
  try {
    fs.writeFileSync(file, source.replace(token, () => token + 'window.measure=' + measure.toString() + ';return;'), {flag:'wx'});
    created = true;
    for (let i=0; i<ids.length; i+=10) {
      const page = await browser.newPage();
      await page.goto(pathToFileURL(file) + '?shipcheck=jong&anc=0', {waitUntil:'domcontentloaded',timeout:120000});
      await page.waitForFunction(() => typeof window.measure === 'function', null, {timeout:120000});
      for (const id of ids.slice(i,i+10)) {
        const report = await page.evaluate(key => window.measure(key), id);
        console.log(JSON.stringify(report));
        if (report.errors.length || report.geometryErrors.length) process.exitCode=1;
      }
      await page.close();
    }
  } finally {
    await browser.close();
    if (created) fs.unlinkSync(file);
  }
}
run().catch(e => { console.error(e); process.exitCode=1; });
