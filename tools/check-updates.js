/**
 * Checks every source we take data from for updates to what we use and for what is new, and prints the report;
 * changes nothing in data/. Run it before an app release or a website change; the admin page's button runs the same.
 *
 *   node tools/check-updates.js              the report
 *   node tools/check-updates.js --json       the report as JSON
 *   node tools/check-updates.js --took <id>  after taking an update from a source, record what it has now as ours
 */
'use strict';

const fs = require('fs');
const path = require('path');
const { check, took } = require('./updates/check');

const FILE = path.join(__dirname, '..', 'sources.json');
const MARK = { current: '✓ current', update: '⬆ update', new: '✚ new', error: '✗ error', unchecked: '· unchecked' };

function print(report) {
  console.log(`Data sources, checked ${report.checked.slice(0, 16).replace('T', ' ')} UTC\n`);
  for (const s of report.sources) {
    console.log(`${MARK[s.status].padEnd(13)} ${s.name}`);
    for (const u of s.updates) console.log(`      ⬆ ${u.item}: ours ${u.have}, now ${u.latest}${u.detail ? ` (${u.detail})` : ''}`);
    for (const n of s.news) console.log(`      ✚ ${n.item}${n.detail ? `  ${n.detail}` : ''}`);
    for (const e of s.errors) console.log(`      ✗ ${e}`);
    if (s.undated.length) console.log(`      · no date to compare for ${s.undated.length}: ${s.undated.join(', ')}`);
    if (s.note && s.status === 'unchecked') console.log(`      ${s.note}`);
    if (s.updates.length || s.news.length) console.log(`      to take: ${s.take}`);
  }
  const count = (k) => report.sources.filter((s) => s.status === k).length;
  console.log(`\n${count('update')} with updates, ${count('new')} with something new, ${count('error')} not reached.`);
}

(async () => {
  const args = process.argv.slice(2);
  const sources = JSON.parse(fs.readFileSync(FILE, 'utf8'));
  if (args[0] === '--took') {
    const id = args[1];
    const one = { ...sources, sources: sources.sources.filter((s) => s.id === id) };
    const [entry] = (await check(one)).sources;
    if (!entry) throw new Error(`no source "${id}"; the ids are: ${sources.sources.map((s) => s.id).join(', ')}`);
    if (entry.status === 'error') throw new Error(`${id} could not be reached: ${entry.errors.join('; ')}`);
    fs.writeFileSync(FILE, JSON.stringify(took(sources, id, entry), null, 2) + '\n');
    console.log(`${id}: recorded as taken; run python tools/sync.py web so the admin page knows`);
    return;
  }
  const report = await check(sources);
  if (args.includes('--json')) console.log(JSON.stringify(report, null, 2));
  else print(report);
})().catch((e) => { console.error(e.message); process.exit(1); });
