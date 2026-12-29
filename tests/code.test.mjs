// Tests for the code inside the workflow. Run: node --test
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';

const load = (file) => readFileSync(new URL(`../code/${file}`, import.meta.url), 'utf8');
const items = (rows) => ({ all: () => rows.map((json) => ({ json })), first: () => (rows.length ? { json: rows[0] } : undefined) });

// n8n gives the code three things: $input, $now and $('name of a step').
function run(file, { today = '2026-12-29', input = [], steps = {} }) {
  const code = new Function('$input', '$now', '$', load(file));
  return code(items(input), { toFormat: () => today }, (name) => items(steps[name])).map((item) => item.json);
}

const doc = (expires, more = {}) => ({ document: 'رخصة', owner: 'أحمد', email: 'a@example.com', language: 'ar', expires, problem: '', ...more });
const remind = (rows, today, log = '') =>
  run('pick_reminders.js', { today, input: [{ data: log }], steps: { Settings: [{ remindDaysBefore: '30, 7' }], 'Row is complete?': rows } });

test('one reminder at 30 days, one at 7 days and one after the date', () => {
  let log = '';
  const days = [];
  for (let day = 0; day < 60; day += 1) {
    const today = new Date(Date.UTC(2027, 0, 1 + day)).toISOString().slice(0, 10);
    for (const r of remind([doc('2027-02-10')], today, log)) { days.push(r.days); log += `${r.key}\n`; }
  }
  assert.deepEqual(days, [30, 7, -1]);
});

test('a reminder that falls on a weekend goes out on the next work day', () => {
  assert.equal(remind([doc('2027-01-30')], '2027-01-03')[0].days, 27);
});

test('a renewed document starts again', () => {
  const log = remind([doc('2027-01-20')], '2026-12-29')[0].key;
  assert.equal(remind([doc('2027-01-20')], '2026-12-29', log).length, 0);
  assert.equal(remind([doc('2028-01-20')], '2026-12-29', log).length, 0);
  assert.equal(remind([doc('2028-01-20')], '2027-12-29', log).length, 1);
});

test('two people with the same document and date are remembered separately', () => {
  const rows = [doc('2027-01-20'), doc('2027-01-20', { email: 'b@example.com' })];
  const both = remind(rows, '2026-12-29');
  assert.equal(both.length, 2);
  assert.deepEqual(remind(rows, '2026-12-30', both[0].key).map((r) => r.to), ['b@example.com']);
});

test('the number of days is written correctly in Arabic and English', () => {
  const subject = (days, language) => remind([doc(new Date(Date.UTC(2026, 11, 29 + days)).toISOString().slice(0, 10), { language })], '2026-12-29')[0].subject;
  assert.equal(subject(0, 'ar'), 'تنتهي صلاحية رخصة اليوم');
  assert.equal(subject(1, 'ar'), 'تنتهي صلاحية رخصة بعد يوم واحد');
  assert.equal(subject(2, 'ar'), 'تنتهي صلاحية رخصة بعد يومين');
  assert.equal(subject(10, 'ar'), 'تنتهي صلاحية رخصة بعد 10 أيام');
  assert.equal(subject(11, 'ar'), 'تنتهي صلاحية رخصة بعد 11 يومًا');
  assert.equal(subject(-2, 'ar'), 'انتهت صلاحية رخصة قبل يومين');
  assert.equal(subject(1, 'en'), 'رخصة expires in 1 day');
  assert.equal(subject(-3, 'en'), 'رخصة expired 3 days ago');
});

test('text from the list cannot add HTML to an email', () => {
  assert.ok(!remind([doc('2027-01-01', { owner: '<img src=x>' })], '2026-12-29')[0].html.includes('<img'));
});

test('rows are cleaned, and a bad row says why', () => {
  const row = (more) => ({ Document: 'Lease', Owner: 'Faris', Email: 'f@example.com', Language: 'en', 'Expiry date': '2027-01-18', ...more });
  const out = run('clean_rows.js', { input: [row(), row({ 'Expiry date': 46405 }), row({ 'Expiry date': '2027-02-30' }), row({ Email: 'faris' }), {}] });
  assert.deepEqual(out.map((r) => r.problem), ['', '', 'no valid date', 'no valid email', 'no document name']);
  assert.deepEqual([out[0].row, out[1].expires, out[1].language], [2, '2027-01-18', 'en']);
});

test('a line break inside a cell becomes a space', () => {
  const [row] = run('clean_rows.js', { input: [{ Document: 'Shop\n lease ', Email: 'f@example.com', 'Expiry date': '2027-01-18' }] });
  assert.equal(row.document, 'Shop lease');
});

test('the weekly report lists 90 days, soonest first, and names bad rows', () => {
  const [report] = run('weekly_report.js', { input: [doc('2027-03-01', { document: 'B' }), doc('2026-12-01', { document: 'A' }), doc('2028-01-01', { document: 'C' }), { row: 9, problem: 'no valid date' }] });
  assert.equal(report.count, 2);
  assert.ok(report.html.indexOf('>A<') < report.html.indexOf('>B<') && !report.html.includes('>C<') && report.html.includes('القائمة: 9'));
});

test('workflow.json holds the same code as the code folder', () => {
  const inside = JSON.parse(readFileSync(new URL('../workflow.json', import.meta.url), 'utf8')).nodes.filter((n) => n.type.endsWith('.code')).map((n) => n.parameters.jsCode);
  for (const file of ['clean_rows.js', 'pick_reminders.js', 'weekly_report.js']) assert.ok(inside.includes(load(file)), file);
});
