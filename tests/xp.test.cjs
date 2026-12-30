'use strict';
// Run from the site root with node --test tests/xp.test.cjs. No dependencies.
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const root = process.env.SITE_ROOT || process.cwd();
const read = file => fs.readFileSync(path.resolve(root, file), 'utf8');
const html = read('xp/index.html');
const script = process.env.LOOKUP_FILE ? fs.readFileSync(process.env.LOOKUP_FILE, 'utf8') : read('xp/lookup.js');
const roles = { 3:'Apple Seed', 10:'Apple Fan', 25:'Apple Enthusiast', 50:'Apple Genius',
                75:'Apple President', 100:'Apple CEO', 125:'Apple Chairman' };
const format = n => n.toLocaleString('en-US');
const totalXP = n => (10*n**3 + 135*n**2 + 455*n) / 6;

// Extract the public table and milestone links, including nested labels.
const text = s => s.replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim();
const tbody = html.match(/<tbody\b[^>]*>([\s\S]*?)<\/tbody>/)[1];
const rows = Array.from(tbody.matchAll(/<tr\b([^>]*)>([\s\S]*?)<\/tr>/g), ([, attrs, body]) => ({
  id: attrs.match(/\bid="([^"]+)"/)?.[1],
  cells: Array.from(body.matchAll(/<t[hd]\b[^>]*>([\s\S]*?)<\/t[hd]>/g), m => ({ textContent: text(m[1]) }))
}));
function links(page) {
  return Array.from(page.matchAll(/<a\b[^>]*\bhref="([^"]*#level-\d+)"[^>]*>([\s\S]*?)<\/a>/g),
    ([, href, body]) => ({ href, label: text(body), src: body.match(/\bsrc="([^"]+)"/)?.[1] }))
    .filter(link => link.src);
}
const milestones = links(html);

// Run the real event handlers with small stand-ins for layout and the browser clock.
// These tests check values and actions. Visual layout still needs a browser.
function lookup(hash = '') {
  const timers = new Set();
  const location = { hash };
  const window = new EventTarget();
  class Element extends EventTarget {
    textContent = '';
    style = { setProperty() {} };
    classList = { toggle() {} };
    firstChild = {};
    get hash() { return this.href; }
    get valueAsNumber() { return this.value === '' ? NaN : Number(this.value); }
    get validity() { const n = this.valueAsNumber; return { valid: Number.isInteger(n) && n >= 1 && n <= 125 }; }
    setAttribute(name, value) { this[name] = value; }
    removeAttribute(name) { delete this[name]; }
    focus() { document.activeElement = this; }
    select() {}
    querySelector() { return new Element(); }
    getBoundingClientRect() { return { width: 550, height: 50 }; }
    getComputedTextLength() { return 60; }
    emit(type, props = {}) { this.dispatchEvent(Object.assign(new Event(type), props)); }
  }
  const ids = new Map(Array.from(html.matchAll(/\bid="([^"]+)"/g), m => [m[1], new Element()]));
  const $ = id => ids.get(id);
  $('level').value = html.match(/<input\b[^>]*\bid="level"[^>]*\bvalue="(\d+)"/)[1];
  const anchors = milestones.map(({ href }) => Object.assign(new Element(), { href }));
  const selectors = { 'tbody tr': rows, '.roles a': anchors, '#jump': [$('jump')] };
  const document = {
    getElementById: $, querySelector: () => new Element(),
    querySelectorAll: selector => selector.split(',').flatMap(part => {
      assert.ok(Object.hasOwn(selectors, part.trim()), 'Unsupported selector ' + part);
      return selectors[part.trim()];
    })
  };
  vm.runInNewContext(script, {
    document, location, window,
    setTimeout: fn => { timers.add(fn); return fn; }, clearTimeout: fn => timers.delete(fn)
  }, { filename:'xp/lookup.js', timeout: 2000 });
  return {
    $, document, anchors,
    input(value) { $('level').value = String(value); $('level').emit('input'); },
    navigate(hash) { location.hash = hash; window.dispatchEvent(new Event('hashchange')); },
    flush() { for (const fn of timers) fn(); timers.clear(); }
  };
}

test('125 table rows, text download, chart and interactive results match the XP formula', () => {
  const { $, input } = lookup();
  const lines = read('assets/data/xp-by-level.txt').split(/\r?\n/).filter(line => line.startsWith('Level '));
  const curve = html.match(/<path\b[^>]*stroke="url\(#line\)"[^>]*\bd="M([^"]+)"/)[1];
  const points = curve.split(/\s+/).map(p => p.split(',').map(Number));
  assert.equal(rows.length, 125);
  assert.equal(lines.length, 125);
  assert.equal(points.length, 126);
  let sum = 0;
  for (const [i, row] of rows.entries()) {
    const n = i + 1, gain = 5*i**2 + 50*i + 100, role = roles[n] || '';
    sum += gain;
    assert.equal(sum, totalXP(n));
    assert.equal(row.id, 'level-' + n);
    assert.deepEqual(row.cells.map(c => c.textContent), [String(n), format(sum), format(gain), role], row.id);
    const extra = format(gain) + ' XP from level ' + i;
    assert.equal(lines[i], 'Level ' + n + (role ? ' (' + role + ')' : '') + ' — ' + format(sum) + ' XP total. ' + extra + '.');
    const [x, y] = points[n];
    assert.ok(Math.abs(x - (44 + 3.92*n)) < .001 && Math.abs(y - (187 - sum*168/4e6)) < .001, 'Chart ' + row.id);
    input(n);
    assert.equal($('total').textContent, format(sum));
    assert.equal($('gain').textContent, extra);
    assert.equal($('earned').textContent, role ? ' · ' + role : '');
    assert.equal($('jump').hash, '#' + row.id);
    const next = Object.keys(roles).find(level => Number(level) > n);
    assert.equal($('next').textContent, next ? 'Next role · ' + roles[next] + ' at level ' + next : 'Apple Chairman is the final XP milestone.');
  }
});

test('seven role links, icons and README totals agree across Information and XP', () => {
  const info = links(read('index.html')), readme = read('README.md');
  assert.equal(info.length, 7);
  assert.equal(milestones.length, 7);
  for (const [n, role] of Object.entries(roles)) {
    const icon = 'assets/images/roles/' + role.toLowerCase().replace(' ', '-') + '.png';
    assert.ok(fs.existsSync(path.join(root, icon)), icon);
    for (const [items, prefix, base] of [[milestones, '', '../'], [info, './xp/', './']]) {
      const link = items.find(a => a.href === prefix + '#level-' + n);
      assert.equal(link?.label, role + ' Level ' + n);
      assert.equal(link.src, base + icon);
    }
    assert.ok(readme.includes('| ' + n + ' | ' + role + ' | ' + format(totalXP(Number(n))) + ' |'), role);
  }
});

test('steppers stop at the endpoints and Escape restores the last valid level', () => {
  const { $, input } = lookup();
  for (const [n, id] of [[1, 'lower'], [125, 'higher']]) {
    input(n);
    $(id).emit('click');
    assert.equal($('level').valueAsNumber, n);
    assert.equal($(id)['aria-disabled'], 'true');
  }
  for (const invalid of ['', -1, 0, 126, 3.5]) {
    input(invalid);
    assert.equal($('error').hidden, false);
    assert.equal($('readout').hidden, true);
    $('level').emit('keydown', { key:'Escape' });
    assert.equal($('level').valueAsNumber, 125);
    assert.equal($('readout').hidden, false);
  }
});

test('selecting the same milestone again restores its result without a hashchange', () => {
  const { $, document, anchors, input } = lookup('#level-3');
  const seed = anchors.find(a => a.hash === '#level-3');
  for (const value of [50, 126]) {
    input(value);
    seed.emit('click', { button:0 });
    assert.equal($('level').valueAsNumber, 3);
    assert.equal($('total').textContent, '475');
    assert.equal($('error').hidden, true);
    assert.equal(document.activeElement, $('level-3'));
  }
});

test('opening a milestone in another tab leaves this lookup unchanged', () => {
  const { $, anchors, input } = lookup('#level-3');
  input(50);
  anchors.find(a => a.hash === '#level-3').emit('click', { button:0, ctrlKey:true });
  assert.equal($('level').valueAsNumber, 50);
});

test('navigation cancels the queued speech for an earlier level', () => {
  const { $, input, navigate, flush } = lookup();
  input(100);
  flush();
  assert.match($('announcement').textContent, /Level 100/);
  input(75);
  navigate('#level-3');
  flush();
  assert.equal($('level').valueAsNumber, 3);
  assert.doesNotMatch($('announcement').textContent, /Level (100|75)/);
});
