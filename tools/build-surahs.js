/**
 * Builds data/quran/surahs.json, the surah index: each surah's names, ayah count and the pages it is printed on.
 *
 * The Arabic names come from alquran.cloud: vocalised with «سورة», as a running head shows them, and bare. The English
 * names and the counts come from api.quran.com, whose own Arabic names misplace four hamzas. The pages come from the
 * v4 layout itself, where the ayahs are printed: a surah's header can sit at the foot of the page before its first
 * ayah, and an API's own listing files Surah 80 on 585 though it ends on 586.
 *
 * Run with: node tools/build-surahs.js, then python tools/sync.py all
 */
'use strict';

const fs = require('fs');
const path = require('path');

const DATA = path.join(__dirname, '..', 'data');
const LAYOUT = path.join(DATA, 'mushaf', 'v4', 'app', 'layout.json');
const OUT = path.join(DATA, 'quran', 'surahs.json');

async function getJSON(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r.json();
}

/** Surah -> { from, to }: the first and last page an ayah line of it is on. */
function pageSpans(layout) {
  const spans = new Map();
  let s = 0;
  for (let p = 1; p <= 604; p++) {
    for (const l of layout.pages[p]) {
      if (l.t === 'surah') s = l.s;
      if (l.t !== 'ayah') continue;
      const sp = spans.get(s);
      if (!sp) spans.set(s, { from: p, to: p });
      else sp.to = p;
    }
  }
  return spans;
}

/** «سُورَةُ إِبۡرَاهِيمَ» -> «إبراهيم» */
const bare = (full) => full.normalize('NFC').replace(/ٱ/g, 'ا')
  .replace(/[\u064B-\u065F\u0670\u06D6-\u06ED\u0640]/g, '').replace(/^سورة /, '');

async function main() {
  const spans = pageSpans(JSON.parse(fs.readFileSync(LAYOUT, 'utf8')));
  const [chapters, cloud] = await Promise.all([
    getJSON('https://api.quran.com/api/v4/chapters'),
    getJSON('https://api.alquran.cloud/v1/surah'),
  ]);
  const vocalised = Object.fromEntries(cloud.data.map((c) => [c.number, c.name.trim()]));

  const index = chapters.chapters.map((c) => {
    const span = spans.get(c.id);
    if (!span) throw new Error(`surah ${c.id} has no ayah lines in the layout`);
    if (!vocalised[c.id]) throw new Error(`surah ${c.id} has no vocalised name`);
    return { id: c.id, name: bare(vocalised[c.id]), en: c.name_simple, v: c.verses_count, from: span.from, to: span.to,
      full: vocalised[c.id] };
  });
  if (index.length !== 114) throw new Error(`expected 114 surahs, got ${index.length}`);

  fs.writeFileSync(OUT, JSON.stringify(index), 'utf8');
  console.log(`114 surahs -> ${path.relative(process.cwd(), OUT)}`);
}

main().catch((e) => { console.error('ERROR:', e.message, '\nNothing was written.'); process.exit(1); });
